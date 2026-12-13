#!/usr/bin/env python3
"""PROMT-ID-0341: original-arcade source evidence for R3-S2 palette consumer accounting (offline, read-only).

Re-derives, from the original arcade program bytes (build/regions/maincpu.bin) and the existing Ghidra linear
disassembly export, the facts the R3-S2 consumer accounting needs where the PROMT-ID-0158 workload manifest
still says UNRESOLVED.  Nothing here is hand-asserted: every status is the result of checks that must all pass;
if any check fails the identity keeps the manifest status (and therefore its protection).

  enemy.flying_demon   R3-S2 PROVEN_ABSENT when
     (a) the ONLY creator of Flying Demon types 8/9 is 0x45342 (paired fixed slots A5+0x508/0x548) and its
         complete static call-site set is the 17 jsr sites (byte scan of the whole program: jsr/jmp abs.l,
         bsr/bra .w/.b; no absolute-long pointer to 0x45342);
     (b) the Round-3 scripted gate 0x4AB54 (reached from the R3 wrapper 0x4AE62) dispatches on the progress
         record A5+0x013E; intraprocedural reachability over the Ghidra listing shows which records reach a
         0x45342 call: none of R3-S2's records 62-67 do (record 65's handler 0x4ABFA only sets a latch);
     (c) a demon created earlier (R3-S1) cannot survive into R3-S2: the R3-S1 exit (0x3A7DA, player state 7)
         sets main state A5+2=2 / sub-state A5+4=2; main table 0x3A17C[2] = 0x3A5BC, sub table 0x3A5D2[2] =
         0x3A67A, which zero-fills A5+0x2C8..0xF07 (clr + 0x3A2D0 forward word copy, count 1567) — the
         demon slots 0x508/0x548 lie inside it.  Demon retirement otherwise needs screen X in 432..447
         (0x427C4), so (c) is required, not optional.
  enemy.large_bat / enemy.small_bat   R3-S2 CONDITIONAL_PROVEN when record 64's handler reaches the bat
     creator 0x45B18, which writes type 0x0A at slot A5+0x6C8 (not round 2, KF-108) and type 0x0B at A5+0x9C8.

    python3 tools/graphics_editor/r3s2_consumer_evidence.py   -> prints and writes
        analysis/graphics_optimizer/r3s2_consumer_accounting/source_evidence.json
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAINCPU = ROOT / "build/regions/maincpu.bin"
LISTING = ROOT / "analysis/ghidra/rastan_arcade/exports/linear_disassembly.tsv"
OUT = ROOT / "analysis/graphics_optimizer/r3s2_consumer_accounting/source_evidence.json"
SUBROUND = "R3-S2"
RECORDS = range(62, 68)          # specs/palette_subround_map.json record_band R3-S2
CREATOR = 0x45342
BAT_CREATOR = 0x45B18
R3_WRAPPER, R3_GATE = 0x4AE62, 0x4AB54
GATE_LO, GATE_HI = 0x4AB54, 0x4AE62


def _u16(rom, a, signed=False):
    return int.from_bytes(rom[a:a + 2], "big", signed=signed)


@lru_cache(maxsize=1)
def _listing():
    out = {}
    for line in LISTING.read_text().splitlines():
        f = line.split("\t")
        if len(f) < 4:
            continue
        try:
            out[int(f[1], 16)] = f[3].strip()
        except ValueError:
            continue
    return out


def creator_call_sites(rom, target):
    sites = []
    for op in (b"\x4e\xb9", b"\x4e\xf9"):
        pat = op + target.to_bytes(4, "big")
        i = rom.find(pat)
        while i != -1:
            sites.append(i)
            i = rom.find(pat, i + 1)
    for a in range(0, len(rom) - 4, 2):
        w = _u16(rom, a)
        if w in (0x6100, 0x6000) and a + 2 + _u16(rom, a + 2, True) == target:
            sites.append(a)
        elif (w >> 8) in (0x60, 0x61) and (w & 0xFF) not in (0, 0xFF):
            d = w & 0xFF
            if a + 2 + (d - 256 if d > 127 else d) == target:
                sites.append(a)
    pointer = rom.find(target.to_bytes(4, "big"))
    pointers = []
    while pointer != -1:
        if pointer < 2 or rom[pointer - 2:pointer] not in (b"\x4e\xb9", b"\x4e\xf9"):
            pointers.append(pointer)
        pointer = rom.find(target.to_bytes(4, "big"), pointer + 1)
    return sorted(set(sites)), pointers


_BR = re.compile(r"^(b(?:ra|sr|eq|ne|cs|cc|hi|ls|ge|lt|gt|le|mi|pl|vs|vc)[sw]?|jmp|jsr|bsrw|braw)\s+0x([0-9a-f]+)$")


def _succ(a, text, addrs):
    """Successors of one instruction inside the listing (intraprocedural; calls are not followed but recorded)."""
    nxt = next((b for b in addrs if b > a), None)
    m = _BR.match(text)
    if text in ("rts", "rte"):
        return [], None
    if m:
        op, tgt = m.group(1), int(m.group(2), 16)
        if op.startswith("jsr") or op.startswith("bsr"):
            return [nxt], tgt
        if op in ("jmp",) or op.startswith("bra"):
            return [tgt], (tgt if op == "jmp" else None)
        return [nxt, tgt], None
    if text.startswith("jmp "):
        return [], None
    return [nxt], None


def reach(entry, lo, hi):
    """Addresses reachable from `entry` inside [lo, hi) plus the set of call/jump targets leaving it."""
    lst = _listing()
    addrs = sorted(a for a in lst if lo <= a < hi)
    seen, calls, todo = set(), set(), [entry]
    while todo:
        a = todo.pop()
        if a is None or a in seen or not (lo <= a < hi) or a not in lst:
            continue
        seen.add(a)
        nx, call = _succ(a, lst[a], addrs)
        if call is not None:
            calls.add(call)
        todo.extend(n for n in nx if n is not None)
    return seen, calls


def gate_record_handlers():
    """Decode the compare chain of 0x4AB54: movew A5@(318),d0; cmpiw #N,d0; bcss out; beqw handler."""
    lst = _listing()
    out, a = {}, R3_GATE
    addrs = sorted(x for x in lst if GATE_LO <= x < GATE_HI)
    pending = None
    for x in addrs:
        t = lst[x]
        m = re.match(r"^cmpiw #(\d+),%d0$", t)
        if m:
            pending = int(m.group(1))
            continue
        m = re.match(r"^beqw 0x([0-9a-f]+)$", t)
        if m and pending is not None:
            out[pending] = int(m.group(1), 16)
            pending = None
        if t == "rts" and out:
            break
    return out


def derive():
    rom = MAINCPU.read_bytes()
    lst = _listing()
    checks, ev = [], {}

    def chk(name, ok, detail=None):
        checks.append({"check": name, "pass": bool(ok), "detail": detail})
        return bool(ok)

    sites, ptrs = creator_call_sites(rom, CREATOR)
    chk("0x45342 complete static call-site set = 17 jsr sites, no absolute pointer", len(sites) == 17 and not ptrs,
        {"sites": [hex(s) for s in sites], "pointers": [hex(p) for p in ptrs]})
    creator_text = [lst.get(a, "") for a in (0x45342, 0x45348, 0x4534C)]
    chk("0x45342 initializes the paired demon slots A5+0x508 / A5+0x548",
        "tstb %a5@(1352)" in creator_text[0] and "%a5@(1288)" in creator_text[1] and "%a5@(1352)" in creator_text[2], creator_text)
    wrapper = [lst.get(a, "") for a in (0x4AE62, 0x4AE66, 0x4AE6A, 0x4AE6E)]
    chk("R3 wrapper 0x4AE62 calls the scripted gate 0x4AB54 (and 0x4AFAE/0x4AF1A/0x4AE74)", wrapper[0] == "bsrw 0x4ab54", wrapper)
    r3_sites = [s for s in sites if GATE_LO <= s < 0x4B0B0]
    _, wcalls = reach(0x4AE74, 0x4AE74, 0x4B0B0)
    _, wcalls2 = reach(0x4AF1A, 0x4AE74, 0x4B0B0)
    _, wcalls3 = reach(0x4AFAE, 0x4AE74, 0x4B0B0)
    chk("the R3 wrapper's other callees do not call 0x45342", CREATOR not in (wcalls | wcalls2 | wcalls3))
    handlers = gate_record_handlers()
    chk("gate 0x4AB54 dispatches on the progress record (records → handlers decoded)", 64 in handlers and 65 in handlers and 47 in handlers,
        {str(k): hex(v) for k, v in sorted(handlers.items())})
    demon_records, bat_records = {}, {}
    for rec, h in sorted(handlers.items()):
        seen, calls = reach(h, GATE_LO, GATE_HI)
        hits = sorted(s for s in r3_sites if s in seen)
        if hits:
            demon_records[rec] = [hex(x) for x in hits]
        if BAT_CREATOR in calls:
            bat_records[rec] = hex(h)
    in_stage = {r: v for r, v in demon_records.items() if r in RECORDS}
    chk("records reaching a 0x45342 call in the R3 gate (all R3-S1); none of R3-S2 records 62-67", demon_records and not in_stage,
        {"demon_routes_by_record": demon_records})
    chk("every R3-range 0x45342 site is accounted for by a record route", sorted({h for v in demon_records.values() for h in v}) == sorted(hex(s) for s in r3_sites),
        [hex(s) for s in r3_sites])
    # (c) R3-S1 exit -> scene setup sub-state 2 -> actor work-RAM clear
    exit_t = [lst.get(a, "") for a in (0x3A7D2, 0x3A7DA, 0x3A7E6, 0x3A7F2)]
    main2 = 0x3A17C + _u16(rom, 0x3A17C + 4, True)
    sub2 = 0x3A5D2 + _u16(rom, 0x3A5D2 + 4, True)
    clear_t = [lst.get(a, "") for a in (0x3A67A, 0x3A67E, 0x3A682, 0x3A686, 0x3A68A)]
    loop_t = [lst.get(a, "") for a in (0x3A2D0, 0x3A2D2, 0x3A2D4)]
    count = int(re.search(r"#(\d+)", clear_t[3]).group(1)) if re.search(r"#(\d+)", clear_t[3] or "") else 0
    lo, hi = 0x2C8, 0x2CA + 2 * count - 1
    chk("R3-S1 exit (player state 7) enters scene setup at sub-state 2", exit_t[0] == "cmpiw #7,%a5@(4328)" and "%a5@(4674)" in exit_t[1]
        and exit_t[2] == "movew #2,%a5@(4)" and exit_t[3] == "movew #2,%a5@(2)", exit_t)
    chk("main state table 0x3A17C[2] = 0x3A5BC (dispatch on A5+4); sub table 0x3A5D2[2] = 0x3A67A",
        main2 == 0x3A5BC and sub2 == 0x3A67A and lst.get(0x3A5BC) == "movew %a5@(4),%d0", {"main2": hex(main2), "sub2": hex(sub2)})
    chk("0x3A67A zero-fills A5+0x2C8..0xF07 (forward word copy 0x3A2D0), covering demon slots 0x508/0x548",
        clear_t[0] == "clrw %a5@(712)" and clear_t[1] == "lea %a5@(712),%a0" and clear_t[2] == "lea %a5@(714),%a1"
        and clear_t[4] == "bsrw 0x3a2d0" and loop_t == ["movew %a0@+,%a1@+", "subqw #1,%d0", "bnes 0x3a2d0"]
        and lo <= 0x508 and 0x548 + 0x3F <= hi, {"range": [hex(lo), hex(hi)], "count": count})
    retire = [lst.get(a, "") for a in (0x42784, 0x4278C, 0x427C4, 0x427CC, 0x427D2)]
    chk("demon types 8/9 otherwise retire only at screen X 432..447 (0x427C4) — boundary clear is required",
        retire[0] == "cmpib #8,%a4@(6)" and retire[1] == "cmpib #9,%a4@(6)" and retire[3] == "cmpiw #448,%d3" and retire[4] == "cmpiw #432,%d3", retire)
    demon_ok = all(c["pass"] for c in checks)
    ev["enemy.flying_demon"] = {
        "status": "PROVEN_ABSENT" if demon_ok else None, "confidence": "STRONG (static, original arcade program)",
        "evidence": ["17 static call sites of the only creator 0x45342; R3 gate 0x4AB54 reaches it only from records %s (R3-S1)" % sorted(demon_records),
                     "record 65 handler 0x4ABFA sets latch A5+0x266 only; records 62-67 reach no creator",
                     "R3-S1 exit 0x3A7DA -> 0x3A17C[2]=0x3A5BC -> 0x3A5D2[2]=0x3A67A zero-fills A5+0x2C8..0xF07 (demon slots 0x508/0x548) before R3-S2",
                     "corrects the 0188 route row {3,0x4ABDA,0x4ABEC,65}: that route is record 47 (via 0x4AE28/0x4AE2E)"],
        "manifest_status": "UNRESOLVED"}
    bat_t = [lst.get(a, "") for a in (0x45B2A, 0x45B46, 0x45B4A, 0x45B60, 0x45B72, 0x45B3E)]
    bats_ok = chk("bat creator 0x45B18: type 0x0A at A5+0x6C8 (type 0x112 only in round 2, KF-108) and type 0x0B at A5+0x9C8",
                  bat_t[0] == "lea %a5@(1736),%a4" and bat_t[1] == "movew #10,%d0" and bat_t[3] == "lea %a5@(2504),%a4"
                  and bat_t[4] == "moveb #11,%a4@(6)" and bat_t[5] == "cmpib #2,%a5@(280)", bat_t)
    bats_in = {r: h for r, h in bat_records.items() if r in RECORDS}
    bats_ok = chk("R3-S2 record 64 handler reaches the bat creator 0x45B18 (gated: A5+0x10CC >= 6, latch A5+0x264, readiness 0x45D10)",
                  bats_ok and 64 in bats_in, {"bat_routes_by_record": bat_records}) and bats_ok
    for sid, typ in (("enemy.large_bat", "0x0A"), ("enemy.small_bat", "0x0B")):
        ev[sid] = {"status": "CONDITIONAL_PROVEN" if bats_ok else None, "confidence": "STRONG (static, original arcade program)",
                   "records": sorted(bats_in), "evidence": ["record 64 handler %s -> 0x4AC90 -> 0x45B18 creates type %s" % (bats_in.get(64), typ)],
                   "manifest_status": "UNRESOLVED"}
    return {"schema": "r3s2-consumer-evidence/1", "promt": "PROMT-ID-0341", "subround": SUBROUND,
            "records": [RECORDS.start, RECORDS.stop - 1], "sources": [str(MAINCPU.relative_to(ROOT)), str(LISTING.relative_to(ROOT))],
            "identities": {k: v for k, v in ev.items() if v["status"]}, "checks": checks,
            "note": "Applied only by the R3-S2 palette consumer accounting (local_sprite_population). Supplements the "
                    "PROMT-ID-0158 workload manifest where it says UNRESOLVED; never weakens a manifest PROVEN status. "
                    "Promotion into the workload manifest / Bestiary is a separate task."}


@lru_cache(maxsize=1)
def evidence():
    try:
        return derive()
    except Exception as e:      # noqa: BLE001 — evidence unavailable -> nothing is relaxed
        return {"subround": SUBROUND, "identities": {}, "checks": [{"check": "derivation ran", "pass": False, "detail": repr(e)}]}


if __name__ == "__main__":
    d = derive()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(d, indent=1) + "\n")
    for c in d["checks"]:
        print(("PASS " if c["pass"] else "FAIL ") + c["check"])
    print(json.dumps(d["identities"], indent=1))
    print("wrote", OUT.relative_to(ROOT))
