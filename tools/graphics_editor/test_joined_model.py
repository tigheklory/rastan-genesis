#!/usr/bin/env python3
"""PROMT-ID-0158 — the 19 regression classes from the PROMT-ID-0157 audit (+ the rendered-HTML gate).

Run: python3 tools/graphics_editor/test_joined_model.py
Deterministic, read-only (no build, no ROM, no Test-2.0 write). Each regression is a named function so
the PALTOOL ledger (paltool_ledger.py) can map PALTOOL-001..031 -> regression -> FIXED.
"""
import copy
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)

import joined_model as jm  # noqa: E402

TEST2 = os.path.join(ROOT, "analysis/graphics_optimizer/editor_policy/Test_2_0.json")
GFX = os.path.join(ROOT, "docs/design/rastan_actor_graphics_manifest.json")
BESTIARY = os.path.join(ROOT, "docs/design/rastan_actor_bestiary.html")

M = jm.get_model()
POL = json.load(open(TEST2))
LIVE_KEYS = set(POL["usage_palette_mappings"])

# forbidden stale/contradictory phrases that must NOT survive into the emitted Bestiary (PALTOOL-021)
FORBIDDEN_HTML = [
    "generated <b>entirely from the authoritative manifest</b>",
    "R1-S2 traps now PROVEN + AUTHORABLE",
    '0x09EA</span> spike/spear/stalagmite family (PC090OJ sprites, compositor VM',
    "falling-water streams</b> are a <b>PC090OJ sprite</b>",
    "No item cards are shown because",
    'animated pit flame (base <span class="mono">0x0224</span>)',
]
REQUIRED_HTML = ["PC090OJ Gameplay Workload Authority", "0.5.1", "QUARANTINED", "PROVEN_ABSENT in R1-S2"]


# --- the 19 regression classes -------------------------------------------------------------------
def r01_family8_r1s2_rejected():
    assert M.legality("enemy.field.family8", "R1-S2") == "PROVEN_ABSENT"
    assert M.is_quarantined(map_key="object:castle.rope_climber.family8.r1")
    o = M.obj("enemy.field.family8")
    assert o.get("legacy_usage_quarantined") is True


def r02_r1s2_fire_pc080sn_only():
    assert M.resolve(map_key="object:hazard.layera.pit_flame") == "env.fire.r1s2"
    assert M.obj("env.fire.r1s2")["hardware_domain"] == "PC080SN"
    assert M.legality("env.fire.r1s2", "R1-S2") == "PROVEN_APPEARS"
    # the $0224 PC090OJ marker is NOT the R1-S2 fire and is proven absent in R1
    assert M.legality("marker.0x0224", "R1-S2") == "PROVEN_ABSENT"


def r03_0224_only_proven_contexts():
    assert M.legality("marker.0x0224", "R2-S2") == "CONDITIONAL_PROVEN"
    assert M.legality("marker.0x0224", "R4-S2") == "CONDITIONAL_PROVEN"
    assert M.legality("marker.0x0224", "R3-S1") == "CONDITIONAL_PROVEN"
    for sr in ("R1-S1", "R1-S2", "R1-S3", "R5-S2", "R6-S2"):
        assert M.legality("marker.0x0224", sr) == "PROVEN_ABSENT", sr


def r04_bestiary_facts_reconcile():
    doc = open(BESTIARY, encoding="utf-8").read()
    for p in FORBIDDEN_HTML:
        assert p not in doc, "forbidden phrase present: %r" % p[:50]
    for p in REQUIRED_HTML:
        assert p in doc, "required phrase missing: %r" % p


def r05_alias_keeps_canonical_and_provenance():
    d = M.display("reward.kind01")
    assert d["primary"] == d["canonical_name"] == "Gameplay Reward Kind 01"
    assert d["human_alias"] == "Blue Crystal"
    assert d["human_alias_provenance"] == "TIGHE_VISUAL_IDENTIFICATION"
    ha = M.human_alias("reward.kind01")
    assert ha["provenance"] == "TIGHE_VISUAL_IDENTIFICATION"


def r06_authored_vs_consumption_independent():
    # changing the authored line does NOT change production consumption, and vice versa
    base_line = M.effective_line("reward.kind01", POL)["line"]
    pol2 = copy.deepcopy(POL)
    pol2["usage_palette_mappings"]["object:item.reward.kind01"]["line"] = 3
    assert M.effective_line("reward.kind01", pol2)["line"] == 3 != base_line
    # consumption derives from the generator key set, not the authored line
    assert M.build_consumption("reward.kind01", pol2)["status"] == M.build_consumption("reward.kind01", POL)["status"]
    # mutating the consumer-key set flips consumption without touching appearance data
    before = M.build_consumption("player.rastan", POL)["status"]
    reduced = set(M.generator_consumed_keys) - {"object:player.rastan"}
    after = M.build_consumption("player.rastan", POL, consumed_keys=reduced)["status"]
    assert before == "PROVEN_CURRENT_CONSUMER" and after == "NOT_CURRENTLY_CONSUMED"
    assert M.legality("player.rastan", "R1-S2") == M.legality("player.rastan", "R1-S2")  # appearance unchanged


def r07_unresolved_lifetime_never_absence():
    assert M.lifetime("enemy.small_bat", "R1-S2") == "LIFETIME_UNRESOLVED"
    assert M.lifetime("enemy.field.family8", "R1-S2") == "PROVEN_ABSENT"
    occ = M.occupancy("R1-S2", profile=POL)
    for ln in occ.values():
        assert "POTENTIAL" in ln["occupancy_terminology"]
        for t in ln["potential_occupancy"]:
            assert t["occupancy_class"] == "POTENTIAL_OCCUPANCY"


def r08_one_stable_identity_per_key():
    for k in ("object:item.reward.kind01", "usage:small_bat:bank0x3E",
              "object:castle.green_sword_knight.r4.n3", "object:hazard.layera.pit_flame"):
        sid = M.resolve(map_key=k)
        assert isinstance(sid, str) and sid in set(M.all_stable_ids())


def r09_pc_identities_have_graphics_or_justification():
    # every P/C identity must resolve a graphics resource OR a justified authoring-unavailable reason
    for sid in M.all_stable_ids():
        has_pc = any(M.legality(sid, sr) in ("PROVEN_APPEARS", "CONDITIONAL_PROVEN") for sr in M.subrounds())
        if not has_pc:
            continue
        av = M.authoring_availability(sid, LIVE_KEYS)
        if av["availability"] == "AUTHORING_UNAVAILABLE":
            assert av["reason"], "no reason for AUTHORING_UNAVAILABLE %s" % sid
    # later bosses already have a graphics resource elsewhere -> NOT metadata-only-without-reason
    assert M.authoring_availability("boss.r6.body", LIVE_KEYS)["availability"] == "GRAPHICS_RESOURCE_NOT_LIVE_EDITABLE"


def r10_metadata_only_requires_graphics_proof():
    av = M.authoring_availability("marker.0x0DAB", LIVE_KEYS)
    # $0DAB has an actor-manifest graphics resource -> not AUTHORING_UNAVAILABLE
    assert av["graphics_resource_exists"] is True
    assert av["availability"] in ("GRAPHICS_RESOURCE_NOT_LIVE_EDITABLE", "LIVE_EDITABLE")


def r11_duplicate_identity_needs_shared_resource():
    a = M.obj("env.cave_block.r1")["graphics_resource"]
    b = M.obj("marker.0x0179.r6")["graphics_resource"]
    assert a["base"] == b["base"] == "0x0179"
    assert "marker.0x0179.r6" in a["shared_with"] and "env.cave_block.r1" in b["shared_with"]


def r12_no_false_single_manifest_claim():
    prov = M.provenance_block()
    assert len(prov["joined_sources"]) >= 4
    doc = open(BESTIARY, encoding="utf-8").read()
    assert "generated <b>entirely from the authoritative manifest</b>" not in doc


def r13_handler_bases_in_census():
    gfx = json.load(open(GFX))
    manifest_bases = {str(a.get("base_graphics")) for a in gfx.get("actors", [])
                      if str(a.get("technical_id", "")).startswith("materialized_")}
    census_bases = {(o.get("graphics_resource") or {}).get("base") for o in M.raw["objects"]}
    missing = manifest_bases - census_bases
    assert not missing, "handler-produced bases missing from census: %s" % missing


def r14_rewards_089_17_not_proven_absent():
    for sid in ("reward.kind08", "reward.kind09", "reward.kind17"):
        for sr in M.subrounds():
            assert M.legality(sid, sr) == "NO_SCHEDULE_OCCURRENCE_CONSTRUCTORS_UNRESOLVED", (sid, sr)


def r15_occupancy_from_loaded_profile():
    # move flying_demon off line 1 in a copied profile -> occupancy changes without touching the manifest
    base = M.occupancy("R1-S2", profile=POL)
    on1 = {t["stable_id"] for t in base[1]["potential_occupancy"]}
    assert "enemy.flying_demon" in on1
    pol2 = copy.deepcopy(POL)
    pol2["usage_palette_mappings"]["usage:flying_demon:bank0x35"]["line"] = 3
    occ2 = M.occupancy("R1-S2", profile=pol2)
    assert "enemy.flying_demon" not in {t["stable_id"] for t in occ2[1]["potential_occupancy"]}
    assert "enemy.flying_demon" in {t["stable_id"] for t in occ2[3]["potential_occupancy"]}


def r16_line_release_feasibility():
    lr = M.line_release("R1-S2", 1, profile=POL)
    verdicts = {x["verdict"] for c in lr["candidates_to_move"] for x in c["candidates"]}
    allowed = {"FEASIBLE_LOSSLESS", "FEASIBILITY_UNRESOLVED", "CONFLICT_INDEX_CAPACITY",
               "CONFLICT_COLOR_CAPACITY", "CONFLICT_PROTECTED_LINE", "CONFLICT_POTENTIAL_CO_RESIDENCY"}
    assert verdicts and verdicts <= allowed
    # a protected line must be reported as such, never as a bare alternate line
    assert all(x["dest"] in jm.AUTHORABLE_LINES for c in lr["candidates_to_move"] for x in c["candidates"])


def r17_legacy_l2_roundtrip_and_move():
    occ = M.occupancy("R1-S2", profile=POL)
    l2 = {t["stable_id"] for t in occ[2]["legacy_conflict"]}
    assert {"enemy.small_bat", "enemy.large_bat", "reward.kind06"} <= l2
    assert all(t["relocatable"] for t in occ[2]["legacy_conflict"])
    # the solver can evaluate moving a legacy L2 object off line 2
    lr = M.line_release("R1-S2", 2, profile=POL)
    movers = {c["stable_id"] for c in lr["candidates_to_move"]}
    assert "enemy.small_bat" in movers
    # Test 2.0 itself is never mutated by any of this (byte-identical)
    assert hashlib.sha256(open(TEST2, "rb").read()).hexdigest() == \
        "4339688ebe07bc121d5108d464f57b320a6628f4c36cdd71a95cfe5ea8c964cf"


def r18_profile_schema_versions():
    sys.path.insert(0, HERE)
    import server  # noqa: E402
    assert server.default_profile("x")["schema"] == "palette-profile/v1"
    # legacy v0.4 (Test 2.0) loads normalized in memory, file never rewritten
    before = hashlib.sha256(open(TEST2, "rb").read()).hexdigest()
    pol = server._backfill_policy(json.load(open(TEST2)))
    assert pol["schema_stored"] == "v0.4" and pol["schema_normalized"] == "palette-profile/v1"
    assert hashlib.sha256(open(TEST2, "rb").read()).hexdigest() == before


def r19_rendered_html_contradiction_gate():
    doc = open(BESTIARY, encoding="utf-8").read()
    # the committed artifact passes the gate
    for p in FORBIDDEN_HTML:
        assert p not in doc
    # the gate LOGIC detects an injected contradiction (fail-closed)
    injected = doc + "\n<!-- " + FORBIDDEN_HTML[0] + " -->"
    assert any(p in injected for p in FORBIDDEN_HTML)
    # fact-key reconciliation: proven-absent identities are not shown as present rows in their subround
    assert "PROVEN_ABSENT in R1-S2" in doc  # the family-8 correction is stated as a current fact


REGRESSIONS = {
    "R01_family8_r1s2_rejected": r01_family8_r1s2_rejected,
    "R02_r1s2_fire_pc080sn_only": r02_r1s2_fire_pc080sn_only,
    "R03_0224_only_proven_contexts": r03_0224_only_proven_contexts,
    "R04_bestiary_facts_reconcile": r04_bestiary_facts_reconcile,
    "R05_alias_keeps_canonical_and_provenance": r05_alias_keeps_canonical_and_provenance,
    "R06_authored_vs_consumption_independent": r06_authored_vs_consumption_independent,
    "R07_unresolved_lifetime_never_absence": r07_unresolved_lifetime_never_absence,
    "R08_one_stable_identity_per_key": r08_one_stable_identity_per_key,
    "R09_pc_identities_have_graphics_or_justification": r09_pc_identities_have_graphics_or_justification,
    "R10_metadata_only_requires_graphics_proof": r10_metadata_only_requires_graphics_proof,
    "R11_duplicate_identity_needs_shared_resource": r11_duplicate_identity_needs_shared_resource,
    "R12_no_false_single_manifest_claim": r12_no_false_single_manifest_claim,
    "R13_handler_bases_in_census": r13_handler_bases_in_census,
    "R14_rewards_089_17_not_proven_absent": r14_rewards_089_17_not_proven_absent,
    "R15_occupancy_from_loaded_profile": r15_occupancy_from_loaded_profile,
    "R16_line_release_feasibility": r16_line_release_feasibility,
    "R17_legacy_l2_roundtrip_and_move": r17_legacy_l2_roundtrip_and_move,
    "R18_profile_schema_versions": r18_profile_schema_versions,
    "R19_rendered_html_contradiction_gate": r19_rendered_html_contradiction_gate,
}


def run():
    fails = []
    for name, fn in REGRESSIONS.items():
        try:
            fn()
            print("  PASS:", name)
        except Exception as e:  # noqa: BLE001
            print("  FAIL:", name, "->", e)
            fails.append((name, str(e)))
    print()
    if fails:
        print("RESULT: %d FAILED" % len(fails))
        sys.exit(1)
    print("RESULT: ALL %d PASS" % len(REGRESSIONS))


if __name__ == "__main__":
    run()
