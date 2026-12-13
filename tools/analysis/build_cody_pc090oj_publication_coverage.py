#!/usr/bin/env python3
"""Supplement the Ghidra function-head count with traced 68000 code intervals."""
import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INVENTORY = ROOT / "analysis/decompilation/gamewide_function_inventory.csv"
OUTPUT_DIR = ROOT / "analysis/graphics_optimizer/cody_pc090oj_census"

# End addresses are exclusive. Skip jump/pose table bytes between blocks.
# Ghidra status applies only when a head is present in its original inventory.
# Status here is independent and pertains to the exact range in each row.
SCOPES = {
    "ENEMY_AI_BEHAVIORS": [
        (0x41362, 0x41414, "identified", "marker classification dispatch"),
        (0x41A48, 0x41B32, "raw", "floor spear match and initial placement"),
        (0x42ABC, 0x42AE2, "identified", "retirement type dispatch, wider cases open"),
        (0x42B7C, 0x42BB8, "behavior", "type 05 retirement phase and selector"),
        (0x42CE8, 0x42D02, "behavior", "three-pose projectile clock"),
        (0x42D02, 0x42D20, "raw", "type 05 expiry and retirement flag"),
        (0x4415A, 0x442BA, "raw", "state 1D marker loss and replacement"),
        (0x442BA, 0x443D4, "behavior", "spear countdown and geometry row"),
        (0x448B2, 0x448D8, "raw", "common retirement initialization"),
        (0x4AFAE, 0x4B014, "identified", "scripted encounter dispatch and entry guard"),
        (0x4B0B4, 0x4B118, "identified", "encounter floor spear installation"),
    ],
    "BOSS_LOGIC": [
        (0x422DE, 0x42380, "identified", "placement and fade arming"),
        (0x42380, 0x42422, "behavior", "R5 and R6 component initialization"),
        (0x46BE0, 0x46C1C, "identified", "phase and live dispatch"),
        (0x46EAC, 0x46F1E, "behavior", "entry phase cadence"),
        (0x47004, 0x4708C, "behavior", "boss palette writer and component lookup"),
        (0x4E29C, 0x4E2B4, "raw", "R6 dispatch head"),
        (0x4E2BC, 0x4E36A, "identified", "R6 wrappers, motion and state dispatch"),
        (0x4E37E, 0x4E4DE, "identified", "R6 state handlers, action eligibility"),
        (0x4E4F2, 0x4E526, "behavior", "head program table advance and shared phase"),
        (0x4E526, 0x4E5C8, "identified", "alternate head timing and body dispatcher"),
        (0x4E5DC, 0x4E65C, "identified", "body phase branches"),
        (0x4E65C, 0x4E676, "raw", "wing phase dispatch"),
        (0x4E68A, 0x4E69C, "identified", "additional wing cycle guards"),
        (0x4E69C, 0x4E6EC, "behavior", "tail anchor and phase selection"),
        (0x4E6EC, 0x4E7B6, "identified", "tail attack and palette override path"),
        (0x4E7B6, 0x4E7E0, "behavior", "head table reset and child anchor copy"),
        (0x4E94E, 0x4E9A2, "behavior", "wing clock and shared phase bucket"),
    ],
    "PC090OJ_SPRITE_COMPOSITOR": [
        (0x3C830, 0x3C89A, "identified", "position publication, common and mode-specific"),
        (0x3C89A, 0x3C8BE, "behavior", "Round 3 cap writes before position update"),
        (0x41E30, 0x41E74, "identified", "field slot dispatch and piece budgets"),
        (0x45DFA, 0x45EFA, "identified", "boss slot publication and parked-Y tails"),
    ],
}

ENVIRONMENTAL_SCOPES = {
    "ENEMY_AI_BEHAVIORS": [
        (0x40E0E, 0x40E48, "behavior", "environmental retirement clock and selector"),
        (0x40E88, 0x40EAA, "raw", "marker recheck and early replacement"),
        (0x41792, 0x417D2, "raw", "pulsing column activation"),
        (0x417D2, 0x41834, "raw", "sliding hazard activation"),
        (0x41834, 0x418A2, "raw", "spike plate activation and round-dependent anchor"),
        (0x41A14, 0x41A48, "behavior", "ceiling press activation"),
        (0x41B32, 0x41B6C, "behavior", "brick overlay fixed-slot transfer"),
        (0x41B6C, 0x41BCA, "behavior", "breakable rock activation and round-dependent anchor"),
        (0x44018, 0x44082, "behavior", "sliding hazard position clock"),
        (0x43B14, 0x43B32, "behavior", "pulsing column live selector"),
        (0x440F8, 0x4415A, "identified", "spike plate and ceiling press position clock"),
    ],
    "PC090OJ_SPRITE_COMPOSITOR": [
        (0x3C550, 0x3C586, "behavior", "sliding hazard positions and slot advance"),
        (0x3C742, 0x3C830, "behavior", "spike plate and ceiling press positions and helpers"),
        (0x41DBC, 0x41DE8, "identified", "fixed-slot publisher and 13-piece budget"),
        (0x3EFBE, 0x3EFE6, "identified", "field sliding hazard publication gate"),
    ],
}

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--environment", action="store_true",
                    help="also count the 0328 environmental intervals in a separate result")
args = parser.parse_args()
output = OUTPUT_DIR / ("environmental_coverage.json" if args.environment else "publication_coverage.json")


def span(first, end):
    return set(range(first, end))


with INVENTORY.open() as stream:
    functions = list(csv.DictReader(stream))
report = {}
for subsystem, original_scopes in SCOPES.items():
    added_scopes = ENVIRONMENTAL_SCOPES.get(subsystem, []) if args.environment else []
    scopes = original_scopes + added_scopes
    original, legacy_complete, known, reconstructed, raw_only = set(), set(), set(), set(), set()
    for function in functions:
        if function["subsystem"] != subsystem:
            continue
        block = span(int(function["body_min"],16), int(function["body_max"],16))
        original.update(block)
        if function["status"] == "COMPLETE":
            legacy_complete.update(block)
    for first, end, status, label in scopes:
        block = span(first, end)
        known.update(block)
        if status == "behavior":
            reconstructed.update(block)
        elif status == "raw":
            raw_only.update(block)
    total = original | known
    verified = legacy_complete | reconstructed
    report[subsystem] = {
        "ghidra_classified_unique_bytes": len(original),
        "additional_code_bytes": len(known - original),
        "identified_total_bytes": len(total),
        "reconstructed_or_legacy_complete_bytes": len(verified),
        "raw_examined_only_bytes": len(raw_only - verified),
        "other_identified_unresolved_bytes": len(total - verified - raw_only),
        "total_subsystem_coverage": None,
        "reviewed_intervals": [{"start": hex(first), "end_exclusive": hex(end), "status": status,
                                "evidence": label} for first,end,status,label in scopes],
    }
    if args.environment:
        old = set().union(*(span(first, end) for first, end, _, _ in original_scopes))
        old_verified = set().union(*(span(first, end) for first, end, status, _ in original_scopes
                                      if status == "behavior"))
        report[subsystem].update(
            preceding_identified_bytes=len(original | old),
            preceding_reconstructed_bytes=len(legacy_complete | old_verified),
        )
output.write_text(json.dumps(report, indent=2) + "\n")
for name, row in report.items():
    print(name, row["reconstructed_or_legacy_complete_bytes"], "/", row["identified_total_bytes"],
          "identified bytes, total subsystem denominator unknown")
