#!/usr/bin/env python3
"""Read-only comparison of the scripted decompile with the existing AI-assisted decompile.

Existing work (never modified by this script):
  analysis/ghidra/rastan_arcade/exports/function_inventory.tsv   334 Ghidra functions
  analysis/ghidra/rastan_arcade/exports/full_listing.tsv         its instruction listing
  analysis/ghidra/rastan_arcade/exports/coverage_report.md       its recorded totals
  analysis/decompilation/c/function_coverage.csv                 hand-written C entries (68000)
  analysis/decompilation/c/z80/z80_function_coverage.csv          Z80 entries
Scripted run: artifacts/decomp-scripted/{maincpu,audiocpu}/.
Writes artifacts/decomp-scripted/comparison.md and comparison_functions.tsv.
"""

import bisect
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXISTING = ROOT / "analysis/ghidra/rastan_arcade/exports"
HAND_C = ROOT / "analysis/decompilation/c/function_coverage.csv"
HAND_Z80 = ROOT / "analysis/decompilation/c/z80/z80_function_coverage.csv"
OUT = ROOT / "artifacts/decomp-scripted"


def read_tsv(path):
    with path.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def read_csv(path):
    with path.open(encoding="utf-8") as handle:
        return list(csv.DictReader(line for line in handle if not line.startswith("#")))


class Ranges:
    def __init__(self, ranges):
        self.ranges = sorted(ranges)
        self.starts = [r[0] for r in self.ranges]

    def find(self, address):
        i = bisect.bisect_right(self.starts, address) - 1
        if i >= 0 and self.ranges[i][0] <= address <= self.ranges[i][1]:
            return self.ranges[i]
        return None

    def byte_set(self):
        result = set()
        for start, end, *_ in self.ranges:
            result.update(range(start, end + 1))
        return result


def scripted(cpu):
    base = OUT / cpu
    functions = {}
    bodies = []
    for row in csv.DictReader((base / "functions.csv").open(encoding="utf-8")):
        if "::" in row["entry"]:
            continue
        entry = int(row["entry"], 16)
        functions[entry] = row
        for part in row["body_ranges"].split(";"):
            if part and "::" not in part:
                a, b = part.split("-")
                bodies.append((int(a, 16), int(b, 16), entry))
    code = Ranges([(int(r["start"], 16), int(r["end"], 16)) for r in read_tsv(base / "code_ranges.tsv")
                   if "::" not in r["start"]])
    gaps = Ranges([(int(r["start"], 16), int(r["end"], 16), r["reason"]) for r in
                   read_tsv(base / "unclassified.tsv") if "::" not in r["start"]])
    return functions, Ranges(bodies), code, gaps


def classify(address, functions, bodies, code, gaps):
    if address in functions:
        return "entry in both"
    body = bodies.find(address)
    if body:
        return "inside scripted function %06X" % body[2]
    if code.find(address):
        return "scripted instruction, no function entry"
    gap = gaps.find(address)
    if gap:
        return "scripted unclassified (%s)" % gap[2]
    return "scripted defined data"


def main():
    rows = []
    lines = ["# Scripted vs existing AI-assisted decompile (read-only comparison)", "",
             "The existing decompile was not modified. Platform: original arcade program, MAME set",
             "`rastan` (World Rev 1); no emulator was run.", ""]

    # ---- 68000
    functions, bodies, code, gaps = scripted("maincpu")
    existing = read_tsv(EXISTING / "function_inventory.tsv")
    existing_entries = {int(r["entry"], 16): r for r in existing}
    listing = read_tsv(EXISTING / "full_listing.tsv")
    existing_bytes = set()
    for r in listing:
        start = int(r["arcade_pc"], 16)
        existing_bytes.update(range(start, start + len(r["bytes"]) // 2))
    scripted_bytes = code.byte_set()
    hand = read_csv(HAND_C)
    hand_entries = {int(r["arcade_pc"], 16): r for r in hand}

    only_existing = {}
    for entry, r in sorted(existing_entries.items()):
        status = classify(entry, functions, bodies, code, gaps)
        if status != "entry in both":
            only_existing[entry] = status
        rows.append(("maincpu", "%06X" % entry, r["name"], r["instruction_count"], status))
    only_scripted = sorted(set(functions) - set(existing_entries))
    hand_status = {e: classify(e, functions, bodies, code, gaps) for e in hand_entries}

    summary = {}
    for status in only_existing.values():
        key = status.split(" (")[0] if status.startswith("scripted unclassified") else (
            "inside a scripted function" if status.startswith("inside") else status)
        summary[key] = summary.get(key, 0) + 1
    zero = [e for e, r in existing_entries.items() if r["instruction_count"] in ("0", "")]

    lines += ["## 68000 main CPU", "",
              "| measure | existing AI-assisted | scripted |", "|---|---:|---:|",
              "| Ghidra functions | %d | %d |" % (len(existing_entries), len(functions)),
              "| instruction bytes | %d | %d |" % (len(existing_bytes), len(scripted_bytes)),
              "| instruction coverage of 0x60000 | %.2f%% | %.2f%% |" % (
                  100 * len(existing_bytes) / 0x60000, 100 * len(scripted_bytes) / 0x60000),
              "| hand-written C function entries | %d | n/a (generated pseudocode only) |" % len(hand_entries),
              "",
              "Instruction bytes in both: %d. Only existing: %d. Only scripted: %d." % (
                  len(existing_bytes & scripted_bytes), len(existing_bytes - scripted_bytes),
                  len(scripted_bytes - existing_bytes)), "",
              "Function entries in both: %d. Only scripted: %d. Existing entries that are not a scripted"
              " entry: %d, classified as:" % (len(set(functions) & set(existing_entries)),
                                               len(only_scripted), len(only_existing)), ""]
    lines += ["- %s: %d" % (k, v) for k, v in sorted(summary.items(), key=lambda kv: -kv[1])]
    lines += ["", "Existing inventory entries with zero recorded instructions: %d (%s)." % (
        len(zero), ", ".join("%06X %s" % (e, existing_entries[e]["name"]) for e in sorted(zero))), ""]
    lines += ["Existing entries that the scripted run does not reach (no scripted instruction at the entry):", ""]
    lines += ["| entry | existing name | existing instructions | scripted status |", "|---|---|---:|---|"]
    lines += ["| %06X | %s | %s | %s |" % (e, existing_entries[e]["name"], existing_entries[e]["instruction_count"], s)
              for e, s in sorted(only_existing.items()) if s.startswith("scripted unclassified")
              or s == "scripted defined data"]
    hand_missing = {e: s for e, s in hand_status.items() if s.startswith("scripted unclassified")
                    or s == "scripted defined data"}
    lines += ["", "Hand-written C entries (analysis/decompilation/c/function_coverage.csv): %d; at a scripted"
              " function entry: %d; inside a scripted function: %d; not reached by the scripted run: %d." % (
                  len(hand_status), sum(1 for s in hand_status.values() if s == "entry in both"),
                  sum(1 for s in hand_status.values() if s.startswith("inside")), len(hand_missing))]
    if hand_missing:
        lines += [""] + ["- %06X (%s): %s" % (e, hand_entries[e]["semantic_file"], s)
                         for e, s in sorted(hand_missing.items())]

    # ---- Z80
    z_functions, z_bodies, z_code, z_gaps = scripted("audiocpu")
    z_rows = read_csv(HAND_Z80)
    z_entries = {}
    for r in z_rows:
        try:
            z_entries[int(r["z80_addr"], 16)] = r
        except (ValueError, KeyError):
            continue
    z_status = {e: classify(e, z_functions, z_bodies, z_code, z_gaps) for e in z_entries}
    lines += ["", "## Z80 sound CPU", "",
              "The existing Z80 work has no Ghidra export to compare; its address list is",
              "analysis/decompilation/c/z80/z80_function_coverage.csv (%d entries)." % len(z_entries), "",
              "| measure | value |", "|---|---:|",
              "| scripted Ghidra functions (all banks) | %d |" % sum(1 for _ in csv.DictReader(
                  (OUT / "audiocpu/functions.csv").open(encoding="utf-8"))),
              "| existing Z80 entries at a scripted entry | %d |" % sum(
                  1 for s in z_status.values() if s == "entry in both"),
              "| existing Z80 entries inside a scripted function | %d |" % sum(
                  1 for s in z_status.values() if s.startswith("inside")),
              "| existing Z80 entries not reached | %d |" % sum(
                  1 for s in z_status.values() if not (s == "entry in both" or s.startswith("inside"))), ""]
    lines += ["| entry | existing name | scripted status |", "|---|---|---|"]
    lines += ["| %04X | %s | %s |" % (e, z_entries[e]["name"], s) for e, s in sorted(z_status.items())]
    for e, s in sorted(z_status.items()):
        rows.append(("audiocpu", "%04X" % e, z_entries[e]["name"], "", s))

    (OUT / "comparison.md").write_text("\n".join(lines) + "\n")
    with (OUT / "comparison_functions.tsv").open("w", encoding="utf-8") as handle:
        handle.write("cpu\tentry\texisting_name\texisting_instructions\tscripted_status\n")
        for row in rows:
            handle.write("\t".join(row) + "\n")
    print("comparison written: %s" % (OUT / "comparison.md"))


if __name__ == "__main__":
    main()
