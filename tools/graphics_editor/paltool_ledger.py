#!/usr/bin/env python3
"""PROMT-ID-0158 — deterministic PALTOOL-001..031 repair-status ledger.

For every defect in the PROMT-ID-0157 ledger this emits a status:
  FIXED                  — the required repair is done AND its regression class passes.
  UNRESOLVED_SOURCE_BLOCK— the arcade source cannot close the identity/legality; the tool now
                           represents it HONESTLY as unresolved and makes no unsafe inference
                           (the repair is the honest unresolved constraint, not a positive closure).
  HISTORICAL_ONLY        — a historical claim retained but clearly labelled historical.

No missing IDs. A FIXED row's regression(s) are actually executed here; if any fail, the emit fails.
Read-only; no build, no ROM, no Test-2.0 write.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)

import test_joined_model as T  # noqa: E402

DEFECTS = os.path.join(ROOT, "analysis/graphics_optimizer/palette_composer_post0156_defects.json")
OUT = os.path.join(ROOT, "analysis/graphics_optimizer/paltool_repair_status.json")

# status + regression mapping per PALTOOL id
STATUS = {
    "PALTOOL-001": ("FIXED", ["R12_no_false_single_manifest_claim", "R04_bestiary_facts_reconcile"],
                    "Header rewritten to name each fact domain/source; single-manifest claim removed."),
    "PALTOOL-002": ("FIXED", ["R04_bestiary_facts_reconcile", "R19_rendered_html_contradiction_gate"],
                    "ONE joined model generates current claims; stale/contradictory prose removed; HTML gate enforces it."),
    "PALTOOL-003": ("FIXED", ["R01_family8_r1s2_rejected"],
                    "Family-8 R1-S2 membership removed (PROVEN_ABSENT); rope key quarantined; pose kept as visual-only."),
    "PALTOOL-004": ("FIXED", ["R01_family8_r1s2_rejected", "R08_one_stable_identity_per_key"],
                    "Stale rope live asset quarantined (loads, not authorable); not an R1-S2 scene actor."),
    "PALTOOL-005": ("UNRESOLVED_SOURCE_BLOCK", ["R02_r1s2_fire_pc080sn_only", "R19_rendered_html_contradiction_gate"],
                    "False $09EA R1-S2 spike promotion removed; spike identity returned to SOURCE_UNRESOLVED "
                    "(source cannot close the producer/base). Tool blocks authoring; no unsafe inference."),
    "PALTOOL-006": ("UNRESOLVED_SOURCE_BLOCK", ["R02_r1s2_fire_pc080sn_only", "R19_rendered_html_contradiction_gate"],
                    "Falling-water hardware/base returned to UNRESOLVED (mode-9 != sprite hardware); kept "
                    "separate from the proven PC080SN pool. Source cannot close the stream identity."),
    "PALTOOL-007": ("FIXED", ["R02_r1s2_fire_pc080sn_only", "R03_0224_only_proven_contexts"],
                    "$0224 (PC090OJ R2/R4, PROVEN_ABSENT in R1) and the R1-S2 PC080SN fire have disjoint keys."),
    "PALTOOL-008": ("FIXED", ["R13_handler_bases_in_census", "R03_0224_only_proven_contexts"],
                    "Census expanded with $0224/$09EA/$00F4/R6 $0179 marker products from source membership."),
    "PALTOOL-009": ("FIXED", ["R11_duplicate_identity_needs_shared_resource"],
                    "$0179 split into R1 cave block vs R6 marker materialization (shared graphics, distinct identity)."),
    "PALTOOL-010": ("FIXED", ["R13_handler_bases_in_census"],
                    "$0DAB retained as an INCLUDED_UNRESOLVED technical identity (not dropped)."),
    "PALTOOL-011": ("FIXED", ["R13_handler_bases_in_census"],
                    "$01FC/$0235/$0236/$0266/$0546/$05E9/$09F6 retained as INCLUDED_UNRESOLVED identities."),
    "PALTOOL-012": ("FIXED", ["R04_bestiary_facts_reconcile", "R19_rendered_html_contradiction_gate"],
                    "Stale 'no item cards' Items narrative removed; reward transform cross-referenced."),
    "PALTOOL-013": ("FIXED", ["R05_alias_keeps_canonical_and_provenance", "R19_rendered_html_contradiction_gate"],
                    "Blue Crystal alias shown consistently on Kind 01 with provenance; canonical identity retained."),
    "PALTOOL-014": ("FIXED", ["R15_occupancy_from_loaded_profile", "R06_authored_vs_consumption_independent"],
                    "Occupancy derives the authored line from the LIVE loaded profile; snapshot is audit-only."),
    "PALTOOL-015": ("FIXED", ["R15_occupancy_from_loaded_profile", "R07_unresolved_lifetime_never_absence"],
                    "Occupancy built from the complete consumer set (markers + presentation), not the old 57."),
    "PALTOOL-016": ("FIXED", ["R16_line_release_feasibility"],
                    "Line-release returns per-destination feasibility verdicts, not bare alternate line numbers."),
    "PALTOOL-017": ("FIXED", ["R09_pc_identities_have_graphics_or_justification", "R10_metadata_only_requires_graphics_proof"],
                    "Metadata-only derives from a real graphics-resource join; later bosses are not mislabelled."),
    "PALTOOL-018": ("FIXED", ["R04_bestiary_facts_reconcile"],
                    "Round/gallery cards carry a 'GRAPHICS RESOURCE · appearance NOT implied' authority reference."),
    "PALTOOL-019": ("FIXED", ["R04_bestiary_facts_reconcile", "R19_rendered_html_contradiction_gate"],
                    "R1-S2 hazard box replaced with ONE current status per object (fire/water proven; spike/stream unresolved)."),
    "PALTOOL-020": ("FIXED", ["R12_no_false_single_manifest_claim"],
                    "Generator docstring/footer declare the joined inputs; sole-source claim removed."),
    "PALTOOL-021": ("FIXED", ["R19_rendered_html_contradiction_gate", "R04_bestiary_facts_reconcile"],
                    "html_contradiction_guard parses the emitted HTML and fails generation on contradictions."),
    "PALTOOL-022": ("FIXED", ["R18_profile_schema_versions"],
                    "Client branch() creates new profiles with palette-profile/v1."),
    "PALTOOL-023": ("FIXED", ["R18_profile_schema_versions"],
                    "Server default_profile() creates palette-profile/v1; legacy v0.4 still loads unchanged."),
    "PALTOOL-024": ("FIXED", ["R18_profile_schema_versions"],
                    "Stale server 'V0.2'/'Build 313' module title removed; version is joined_model.APP_VERSION (0.5.1)."),
    "PALTOOL-025": ("FIXED", ["R05_alias_keeps_canonical_and_provenance"],
                    "Rows lead with the canonical technical identity; alias is a secondary human/Tighe badge."),
    "PALTOOL-026": ("FIXED", ["R17_legacy_l2_roundtrip_and_move", "R16_line_release_feasibility"],
                    "Legacy L2 objects load unchanged, stay policy conflicts, and the solver evaluates moving them off L2."),
    "PALTOOL-027": ("FIXED", ["R06_authored_vs_consumption_independent"],
                    "Build-0573 consumption derived LIVE from generator keys; mutating keys changes status, not appearance."),
    "PALTOOL-028": ("FIXED", ["R14_rewards_089_17_not_proven_absent"],
                    "Rewards 08/09/17 are NO_SCHEDULE_OCCURRENCE_CONSTRUCTORS_UNRESOLVED, not globally PROVEN_ABSENT."),
    "PALTOOL-029": ("FIXED", ["R15_occupancy_from_loaded_profile"],
                    "Live Test-2.0 vs 0154 snapshot reconciliation preserved as a passing case after live joins."),
    "PALTOOL-030": ("UNRESOLVED_SOURCE_BLOCK", ["R07_unresolved_lifetime_never_absence", "R16_line_release_feasibility"],
                    "R1-S2 allocation gate now fails while source-unresolved candidates (spike/stream/death/scripted) "
                    "and unresolved lifetimes remain; completeness cannot be claimed. Tool blocks unsafe allocation."),
    "PALTOOL-031": ("FIXED", ["R04_bestiary_facts_reconcile"],
                    "Every contextual card carries a machine-checkable graphics-resource authority reference."),
}


def main():
    defects = json.load(open(DEFECTS))
    meta = {d["id"]: d for d in defects["defects"]}
    reg = T.REGRESSIONS

    # execute every mapped regression once
    results = {}
    for name, fn in reg.items():
        try:
            fn()
            results[name] = True
        except Exception as e:  # noqa: BLE001
            results[name] = str(e)

    rows = []
    errors = []
    for pid in sorted(meta):
        if pid not in STATUS:
            errors.append("missing status mapping for %s" % pid)
            continue
    for pid in sorted(STATUS):
        status, regs, note = STATUS[pid]
        d = meta.get(pid, {})
        reg_status = {r: (results.get(r) is True) for r in regs}
        if status == "FIXED" and not all(reg_status.values()):
            errors.append("%s marked FIXED but regression(s) failed: %s"
                          % (pid, [r for r, ok in reg_status.items() if not ok]))
        rows.append({"id": pid, "severity": d.get("severity"), "surface": d.get("affected_surface"),
                     "status": status, "regressions": regs, "regressions_pass": reg_status,
                     "repair_summary": note})

    present = {r["id"] for r in rows}
    expected = {"PALTOOL-%03d" % i for i in range(1, 32)}
    missing = expected - present
    if missing:
        errors.append("missing PALTOOL ids: %s" % sorted(missing))

    tally = {}
    for r in rows:
        tally[r["status"]] = tally.get(r["status"], 0) + 1
    blockers = [r for r in rows if r["severity"] == "BLOCKER"]
    blocker_open = [r for r in blockers if r["status"] not in ("FIXED", "UNRESOLVED_SOURCE_BLOCK")]
    major_open = [r for r in rows if r["severity"] == "MAJOR" and r["status"] not in
                  ("FIXED", "HISTORICAL_ONLY")]

    doc = {
        "prompt_id": "TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0158",
        "source_defects": os.path.relpath(DEFECTS, ROOT),
        "status_tally": tally,
        "total": len(rows),
        "blocker_count": len(blockers),
        "blocker_fixed_or_constrained": len(blockers) - len(blocker_open),
        "blocker_still_open": len(blocker_open),
        "major_still_open": len(major_open),
        "rows": rows,
    }
    with open(OUT, "w") as f:
        json.dump(doc, f, indent=1, sort_keys=True)
        f.write("\n")

    print("PALTOOL repair ledger -> %s" % os.path.relpath(OUT, ROOT))
    for r in rows:
        print("  %-12s %-11s %-9s %s" % (r["id"], r["severity"], r["status"],
                                         "OK" if r["status"] != "FIXED" or all(r["regressions_pass"].values()) else "REGRESSION-FAIL"))
    print("tally:", json.dumps(tally, sort_keys=True))
    print("blockers: %d (fixed/constrained %d, still-open %d) · majors still open: %d"
          % (len(blockers), len(blockers) - len(blocker_open), len(blocker_open), len(major_open)))
    if errors:
        print("LEDGER ERRORS:")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    print("ledger: OK (all FIXED rows have passing regressions; all 31 ids present)")


if __name__ == "__main__":
    main()
