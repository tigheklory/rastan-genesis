#!/usr/bin/env python3
"""Decode jump tables consumed by verified computed-flow instructions (68000).

This is not a code finder. It starts only from computed JMP/JSR instructions that
Ghidra has already disassembled from vectors, seeded entries or earlier verified
tables (artifacts/decomp-scripted/maincpu/indirect_flow.tsv), recognises a small set of
exact 68000 dispatch idioms from their instruction bytes, decodes the table those
instructions read, and proposes a byte-verifiable seed row. A table is proposed only
when its length is bounded by evidence:

  guard   a CMPI.W #N,Dx + BCC/BHI on the index register before the dispatch
  inline  a PC-relative table placed directly before its case code: entries stop at
          the lowest case target (the first case begins where the table ends)
  vector  MOVEA.L $4.W,An ; JMP (An): the destination is the ROM reset vector

Sites that match no idiom, or whose bound cannot be proven, are listed for review
and never seeded. With --apply, new rows are appended to
analysis/decomp_scripted/maincpu_tables.tsv (the authored evidence record).
"""

import argparse
import csv
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROM_END = 0x60000


def s16(value: int) -> int:
    return value - 0x10000 if value & 0x8000 else value


def s8(value: int) -> int:
    return value - 0x100 if value & 0x80 else value


class Image:
    def __init__(self, data: bytes):
        self.data = data

    def word(self, address: int) -> int:
        return struct.unpack(">H", self.data[address:address + 2])[0]

    def long(self, address: int) -> int:
        return struct.unpack(">I", self.data[address:address + 4])[0]


def parse_context(text: str) -> list[tuple[int, bytes]]:
    items = []
    for item in text.split(" ;; "):
        if not item:
            continue
        address, raw, _ = item.split("|", 2)
        if "::" in address or raw == "?":
            return []
        items.append((int(address, 16), bytes.fromhex(raw)))
    return items


def contiguous_tail(context: list[tuple[int, bytes]], site: int) -> list[tuple[int, bytes]]:
    """Instructions that run straight into the site, nearest last."""
    tail = []
    expected = site
    for address, raw in reversed(context):
        if address + len(raw) != expected:
            break
        tail.insert(0, (address, raw))
        expected = address
    return tail


def word_at(raw: bytes, index: int = 0) -> int:
    return struct.unpack(">H", raw[2 * index:2 * index + 2])[0]


def find_guard(tail: list[tuple[int, bytes]], data_reg: int):
    """CMPI.W #N,Dx followed by BCC/BHI (short or word) -> number of valid indices."""
    for i in range(len(tail) - 1):
        address, raw = tail[i]
        if len(raw) == 4 and word_at(raw) == 0x0C40 | data_reg:
            limit = word_at(raw, 1)
            branch = word_at(tail[i + 1][1]) >> 8
            if branch == 0x64:       # BCC: index >= N leaves
                return limit, "guard CMPI.W #$%X,D%d / BCC at %06X" % (limit, data_reg, address)
            if branch == 0x62:       # BHI: index > N leaves
                return limit + 1, "guard CMPI.W #$%X,D%d / BHI at %06X" % (limit, data_reg, address)
    return None, None


def valid_target(address: int) -> bool:
    return 0 <= address < ROM_END and address % 2 == 0


def pushed_returns(tail: list[tuple[int, bytes]]) -> list[int]:
    """PEA (d16,PC) return addresses pushed before the dispatch (code that follows the table)."""
    return [a + 2 + s16(word_at(r, 1)) for a, r in tail if len(r) == 4 and word_at(r) == 0x487A]


def decode_rel16(image: Image, table: int, base: int, count, stops=()):
    """Return (targets, rule). Offset-0 slots (target == base) are null cases: they are
    kept in the count but give no destination. Bound rules, strongest first:
    guard count; inline end (lowest case target or PEA return); terminated (the next
    word is not an even in-ROM, outside-the-table offset)."""
    if count is not None:
        targets = [(base + s16(image.word(table + 2 * i))) & 0xFFFFFFFF for i in range(count)]
        if not all(valid_target(t) for t in targets):
            return None, None
        return targets, "guard"
    lowest = min([s for s in stops if s > table], default=None)
    targets = []
    for i in range(256):
        slot = table + 2 * i
        if lowest is not None and slot >= lowest:
            break
        target = (base + s16(image.word(slot))) & 0xFFFFFFFF
        null = target == base
        inside = table <= target < slot + 2 and not null
        if not valid_target(target) or inside:
            break
        targets.append(target)
        if target > table and not null:
            lowest = target if lowest is None else min(lowest, target)
    if not targets:
        return None, None
    end = table + 2 * len(targets)
    if lowest is not None and end == lowest:
        return targets, "inline"
    return targets, "terminated"


def match_indexed(image: Image, site: int, reg: int, tail):
    """LEA (d16,PC),An ; MOVE.W (0,An,Dx),Dx ; JMP (0,An,Dx): rel16 table based at the LEA target."""
    if len(tail) < 2:
        return None
    (a2, r2), (a1, r1) = tail[-2:]
    jump_ext = image.word(site + 2)
    if len(r2) != 4 or word_at(r2) != (0x41FA | reg << 9) or len(r1) != 4:
        return None
    x = (jump_ext >> 12) & 7
    if jump_ext & 0x80FF or (word_at(r1) != (0x3030 | x << 9 | reg)) or word_at(r1, 1) != jump_ext:
        return None
    table = a2 + 2 + s16(word_at(r2, 1))
    count, guard = find_guard(tail[:-2], x)
    targets, bound = decode_rel16(image, table, table, count, pushed_returns(tail[:-2]))
    if targets is None:
        return {"review": "indexed rel16 table at %06X: no valid entries" % table}
    end = table + 2 * len(targets)
    rule = guard if bound == "guard" else (
        "inline: table ends at $%06X, the first case target" % end if bound == "inline"
        else "WEAK-BOUND terminated: word at $%06X is not a valid case offset" % end)
    nulls = [i for i, t in enumerate(targets) if t == table]
    if nulls:
        rule += "; null (offset 0) slots %s give no destination" % ",".join(map(str, nulls))
    return {"address": "%06X" % table, "kind": "rel16", "count": len(targets), "base": "%06X" % table,
            "from": "%06X" % site, "targets": ["%06X" % t for t in targets],
            "evidence": "LEA $%06X(PC),A%d at %06X, MOVE.W (0,A%d,D%d) at %06X, JMP (0,A%d,D%d) at %06X; %s"
                        % (table, reg, a2, reg, x, a1, reg, x, site, rule)}


def match_absolute_ptr32(image: Image, site: int, reg: int, kind: str, tail):
    """MOVEA.L #abs,Ak or LEA abs.L,Ak ; ... ; MOVEA.L (0,Ak,Dx),An ; JSR (An): absolute
    longword table of call targets. Only JSR sites (targets become functions)."""
    if kind != "JSR" or not tail:
        return None
    a1, r1 = tail[-1]
    if (len(r1) != 4 or (word_at(r1) & 0xF1F8) != 0x2070 or (word_at(r1) >> 9) & 7 != reg
            or word_at(r1, 1) & 0x80FF):
        return None
    k = word_at(r1) & 7
    table = None
    for address, raw in reversed(tail[:-1]):
        w = word_at(raw)
        if len(raw) == 6 and w in (0x207C | k << 9, 0x41F9 | k << 9):
            table = struct.unpack(">I", raw[2:6])[0]
            source = address
            break
        if (w >> 9) & 7 == k and (w & 0xC000) == 0 and (w >> 6) & 7 in (1, 7):
            return None      # Ak overwritten by another move before the dispatch
    if table is None or not (0 <= table < ROM_END):
        return None
    targets = []
    lowest = None
    while len(targets) < 256:
        slot = table + 4 * len(targets)
        if lowest is not None and slot >= lowest:
            break
        target = image.long(slot)
        if not valid_target(target) or table <= target < slot + 4:
            break
        targets.append(target)
        if target > table:
            lowest = target if lowest is None else min(lowest, target)
    if not targets:
        return {"review": "absolute ptr32 table at %06X: no valid entries" % table}
    end = table + 4 * len(targets)
    rule = ("inline: table ends at $%06X, the lowest call target" % end if end == lowest
            else "WEAK-BOUND terminated: longword at $%06X is not a valid in-ROM call target" % end)
    return {"address": "%06X" % table, "kind": "ptr32", "count": len(targets), "base": "",
            "from": "%06X" % site, "targets": ["%06X" % t for t in targets],
            "evidence": "table address $%06X loaded at %06X, MOVEA.L (0,A%d,D%d) at %06X, JSR (A%d) at %06X; %s"
                        % (table, source, k, (word_at(r1, 1) >> 12) & 7, a1, reg, site, rule)}


def match_site(image: Image, site: int, raw_site: bytes, context) -> dict | None:
    opcode = word_at(raw_site)
    if opcode & 0xFFF8 == 0x4EF0 and len(context) >= 2:   # JMP (0,An,Dx)
        result = match_indexed(image, site, opcode & 7, contiguous_tail(context, site))
        if result:
            return result
    if opcode & 0xFFF8 not in (0x4ED0, 0x4E90):   # JMP (An) / JSR (An)
        return None
    reg = opcode & 7
    kind = "JMP" if opcode & 0xFFF8 == 0x4ED0 else "JSR"
    tail = contiguous_tail(context, site)
    if not tail:
        return None

    # vector: MOVEA.L $4.W,An ; JMP (An)
    address, raw = tail[-1]
    if raw == bytes.fromhex("%04X0004" % (0x2078 | reg << 9)):
        target = image.long(4)
        return {"address": "%06X" % site, "kind": "jump", "count": 1, "base": "",
                "from": "%06X" % site, "targets": ["%06X" % target],
                "evidence": "MOVEA.L $4.W,A%d at %06X then %s (A%d): reset vector longword = $%06X"
                            % (reg, address, kind, reg, target)}

    # rel16: LEA (d16,PC),Ak ; ADDA.W Dx,Ak ; MOVE.W (Ak),Dm ; LEA (d16,PC),An ; ADDA.W Dm,An ; JMP (An)
    if len(tail) >= 5:
        (a5, r5), (a4, r4), (a3, r3), (a2, r2), (a1, r1) = tail[-5:]
        w1, w2, w3, w4, w5 = (word_at(r) for r in (r1, r2, r3, r4, r5))
        if (w1 & 0xFFF8) == (0xD0C0 | reg << 9) and w2 == (0x41FA | reg << 9) and len(r2) == 4:
            m = w1 & 7
            if (w3 & 0xF1F8) == (0x3010 | m << 9):
                k = w3 & 7
                if (w4 & 0xFFF8) == (0xD0C0 | k << 9) and w5 == (0x41FA | k << 9) and len(r5) == 4:
                    x = w4 & 7
                    table = a5 + 2 + s16(word_at(r5, 1))
                    base = a2 + 2 + s16(word_at(r2, 1))
                    count, guard = find_guard(tail[:-5], x)
                    returns = pushed_returns(tail[:-5])
                    targets, bound = decode_rel16(image, table, base, count, returns)
                    if targets is None:
                        return {"review": "rel16 table at %06X: no valid entries" % table}
                    end = table + 2 * len(targets)
                    if bound == "guard":
                        rule = guard
                    elif bound == "inline":
                        rule = "inline: table ends at $%06X, %s" % (end,
                            "the PEA-pushed return address" if end in returns else "the first case target")
                    else:
                        rule = ("WEAK-BOUND terminated: word at $%06X is not a valid case offset"
                                % end)
                    nulls = [i for i, t in enumerate(targets) if t == base]
                    if nulls:
                        rule += "; null (offset 0) slots %s give no destination" % ",".join(map(str, nulls))
                    return {"address": "%06X" % table, "kind": "rel16", "count": len(targets),
                            "base": "%06X" % base, "from": "%06X" % site,
                            "targets": ["%06X" % t for t in targets],
                            "evidence": "LEA $%06X(PC) at %06X, MOVE.W (A%d), LEA $%06X(PC) at %06X, "
                                        "%s (A%d); index D%d; %s"
                                        % (table, a5, k, base, a2, kind, reg, x, rule)}

    absolute = match_absolute_ptr32(image, site, reg, kind, tail)
    if absolute:
        return absolute

    # ptr32: MOVEA.L (d8,PC,Dx.W),An ; JMP/JSR (An)
    w = word_at(raw)
    if w == (0x207B | reg << 9) and len(raw) == 4:
        extension = word_at(raw, 1)
        if extension & 0x8F00 == 0:      # data register, word index, scale 1
            x = (extension >> 12) & 7
            table = address + 2 + s8(extension & 0xFF)
            count, guard = find_guard(tail[:-1], x)
            if count is None:
                return {"review": "ptr32 table at %06X: no guard bound" % table}
            targets = [image.long(table + 4 * i) for i in range(count)]
            if not all(valid_target(t) for t in targets):
                return {"review": "ptr32 table at %06X: entry outside ROM" % table}
            return {"address": "%06X" % table, "kind": "ptr32", "count": count, "base": "",
                    "from": "", "targets": ["%06X" % t for t in targets],
                    "evidence": "MOVEA.L $%06X(PC,D%d.W),A%d at %06X then %s (A%d); %s"
                                % (table, x, reg, address, kind, reg, guard)}
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--export", type=Path, default=ROOT / "artifacts/decomp-scripted/maincpu")
    parser.add_argument("--tables", type=Path, default=ROOT / "analysis/decomp_scripted/maincpu_tables.tsv")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    image = Image(args.image.read_bytes())
    existing = set()
    for line in args.tables.read_text().splitlines():
        if line and not line.startswith("#"):
            existing.add(line.split("\t")[0])

    proposals, reviews, unmatched = [], [], []
    with (args.export / "indirect_flow.tsv").open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            if row["status"] != "unresolved" or "::" in row["address"]:
                continue
            site = int(row["address"], 16)
            raw = image.data[site:site + 2]
            result = match_site(image, site, raw, parse_context(row["context"]))
            if result is None:
                unmatched.append(row)
            elif "review" in result:
                reviews.append((row["address"], result["review"]))
            elif result["address"] not in existing:
                existing.add(result["address"])
                proposals.append(result)

    for p in proposals:
        print("PROPOSE %s %s x%d -> %s" % (p["address"], p["kind"], p["count"], ",".join(p["targets"][:6])))
    for address, note in reviews:
        print("REVIEW  %s %s" % (address, note))
    for row in unmatched:
        print("NOMATCH %s %s" % (row["address"], row["instruction"]))
    if args.apply and proposals:
        with args.tables.open("a", encoding="utf-8") as handle:
            for p in proposals:
                handle.write("\t".join([p["address"], p["kind"], str(p["count"]), p["base"], p["from"],
                                        ",".join(p["targets"]), p["evidence"]]) + "\n")
    print("proposals=%d review=%d unmatched=%d" % (len(proposals), len(reviews), len(unmatched)))
    sys.exit(0)


if __name__ == "__main__":
    main()
