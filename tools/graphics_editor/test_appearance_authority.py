#!/usr/bin/env python3
"""PROMT-ID-0156 deterministic tests for the PC090OJ subround appearance-authority integration.

Run: python3 tools/graphics_editor/test_appearance_authority.py
Covers the §26 required assertions. No network, no build, read-only.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)

import appearance_authority as aa  # noqa: E402

FAILS = []


def check(cond, msg):
    if cond:
        print("  PASS:", msg)
    else:
        print("  FAIL:", msg)
        FAILS.append(msg)


def main():
    A = aa.get_authority()

    print("[manifest load + version separation]")
    check(A.ok, "manifest loaded")
    check(A.sha_matches, "manifest sha256 matches the PROMT-ID-0154 authority")
    check(A.schema == aa.APPEARANCE_MANIFEST_SCHEMA == "pc090oj-subround-appearance/v1",
          "appearance-manifest schema == pc090oj-subround-appearance/v1")
    check(aa.APP_VERSION == "0.5.0", "application version == 0.5.0")
    check(aa.PROFILE_SCHEMA == "palette-profile/v1", "profile schema == palette-profile/v1")
    check(len({aa.APP_VERSION, aa.PROFILE_SCHEMA, aa.APPEARANCE_MANIFEST_SCHEMA}) == 3,
          "application / profile / appearance versions are three independent identifiers")

    print("[57 identities + 18 subrounds]")
    ids = A.all_stable_ids()
    check(len(ids) == 57, "all 57 canonical gameplay identities present (got %d)" % len(ids))
    srs = A.subround_keys()
    check(len(srs) == 18, "all 18 subrounds present (got %d)" % len(srs))

    print("[status vocabulary P/C/A/? preserved; UNRESOLVED is never absence]")
    seen = set()
    for sid in ids:
        for sr in srs:
            st = A.legality(sid, sr)
            if st:
                seen.add(st)
    check(seen <= set(aa.STATUS_VOCAB), "only the 4 manifest statuses appear")
    check({aa.PROVEN_APPEARS, aa.CONDITIONAL_PROVEN, aa.PROVEN_ABSENT, aa.UNRESOLVED} <= seen,
          "all four statuses are exercised across the manifest")
    # UNRESOLVED is kept in the present roster (never filtered as absent)
    r_r1s2 = A.roster("R1-S2")
    unresolved_shown = [e for e in r_r1s2 if e["appearance_status"] == aa.UNRESOLVED]
    check(len(unresolved_shown) > 0, "UNRESOLVED identities remain in the R1-S2 roster (not treated as absent)")
    absent_shown = [e for e in r_r1s2 if e["appearance_status"] == aa.PROVEN_ABSENT]
    check(len(absent_shown) == 0, "PROVEN_ABSENT excluded from the default (authoring) roster")
    check(any(e["appearance_status"] == aa.PROVEN_ABSENT
              for e in A.roster("R1-S2", include_absent=True)),
          "PROVEN_ABSENT visible in research/diagnostic roster")

    print("[R1-S2 16 manifest identities + required members]")
    check(A.manifest_identity_count("R1-S2") == 16, "R1-S2 == 16 manifest identities (P+C)")
    names = {e["canonical_name"] for e in r_r1s2}
    for req in ["Small Bat", "Large Bat", "Green Sword Knight family",
                "Gameplay Reward Kind 03", "Gameplay Reward Kind 04", "Gameplay Reward Kind 06",
                "Gameplay Reward Kind 11", "Gameplay Reward Kind 13",
                "Ordinary enemy death / item-drop transition", "Generic burst / impact", "Bat death"]:
        check(req in names, "R1-S2 roster includes %r" % req)

    print("[family-8 R1-S2 membership NOT treated as proven]")
    check(A.legality("enemy.field.family8", "R1-S2") == aa.PROVEN_ABSENT,
          "family-8 (Valkyrie/rope-state) is PROVEN_ABSENT in R1-S2")
    check(A.obj("enemy.field.family8")["current_metadata"]["composer"] == "CONFLATED_IDENTITY",
          "family-8 is marked CONFLATED_IDENTITY")

    print("[Blue Crystal alias preserved separately from appearance authority]")
    ha = A.human_alias("reward.kind01")
    check(ha and ha["alias"] == "Blue Crystal", "Blue Crystal human alias preserved")
    check(ha["provenance"] == "TIGHE_VISUAL_IDENTIFICATION",
          "Blue Crystal provenance == TIGHE_VISUAL_IDENTIFICATION (not executable identity)")
    check(A.legality("reward.kind01", "R1-S2") == aa.PROVEN_ABSENT,
          "reward.kind01 (Blue Crystal) is PROVEN_ABSENT in R1-S2 per the manifest (alias does NOT add R1-S2 legality)")
    check(A.obj("reward.kind01")["canonical_name"] == "Gameplay Reward Kind 01",
          "manifest canonical identity is unchanged by the human alias")

    print("[record/spawn evidence distinguished from visibility lifetime]")
    ev = A.record_evidence("enemy.small_bat", "R1-S2")
    check(ev["record_role"] == "SPAWN_OR_SCHEDULE_EVIDENCE", "records labeled as spawn/schedule evidence")
    check(A.lifetime("enemy.small_bat", "R1-S2") == "LIFETIME_UNRESOLVED",
          "visibility lifetime is conservatively UNRESOLVED (present object stays potentially resident)")
    check(A.lifetime("enemy.field.family8", "R1-S2") == "PROVEN_ABSENT",
          "a proven-absent object reports PROVEN_ABSENT lifetime")

    print("[authored target separate from Build-0573 consumption]")
    k11 = A.enrich(map_key="object:item.reward.kind11", subround="R1-S2")
    check(k11["manifest_authored_line"] == 1, "Reward Kind 11 authored to Line 1 (Test 2.0 snapshot)")
    check(k11["build_0573_consumption"] == "NOT_PROVEN_BY_CURRENT_GENERATOR",
          "Reward Kind 11 Build-0573 consumption is NOT_PROVEN (distinct from authored mapping)")
    rastan = A.enrich(map_key="object:player.rastan", subround="R1-S2")
    check(rastan["build_0573_consumption"] == "PROVEN_GENERATOR_KEY",
          "Rastan Build-0573 consumption is PROVEN (column is independent, not inferred from authored line)")

    print("[Line-2 protection + preserved legacy assignments]")
    check(aa.PROTECTED_LINES == (2,), "Line 2 is the protected (Layer-B) line")
    check(2 not in aa.AUTHORABLE_LINES, "Line 2 is unavailable for new sprite authoring")
    occ = A.occupancy("R1-S2")
    check(len(occ[2]["legacy_conflict"]) >= 1,
          "R1-S2 Line 2 surfaces preserved legacy sprite assignments as policy conflicts")
    l2names = {t["display_name"] for t in occ[2]["authored"]}
    check("Small Bat" in l2names and "Large Bat" in l2names,
          "Small/Large Bat preserved on Line 2 (not deleted/remapped/hidden)")

    print("[resolver: live Composer keys -> manifest identities]")
    cases = {
        "object:item.reward.kind01": "reward.kind01",
        "usage:small_bat:bank0x3E": "enemy.small_bat",
        "object:castle.green_sword_knight.r1.n3": "enemy.field.family2",
        "object:castle.green_sword_knight.r4.n3": "enemy.field.family2",
        "object:castle.rope_climber.family8.r1": "enemy.field.family8",
        "object:enemy.valkyrie": "enemy.field.family8",
        "object:effect.specialized_death_019d": "effect.special019d",
        "object:effect.burst": "effect.generic_burst",
        "object:boss.r2.body": "boss.r2.body",
    }
    for key, expect in cases.items():
        check(A.resolve(map_key=key) == expect, "resolve %s -> %s" % (key, expect))
    # presentation objects are NOT governed by the gameplay manifest
    for key in ("object:hud.score_digits", "object:attract.game_over", "object:hazard.cave_block"):
        check(A.resolve(object_id=key, map_key=key) is None,
              "presentation/hazard object %s is not gameplay-manifest-governed" % key)

    print("[legacy metadata deprecated-but-retained]")
    check(aa.LEGACY_APPEARANCE_FIELDS.get("membership") == "NOT_GAMEPLAY_APPEARANCE_AUTHORITY",
          "membership marked NOT_GAMEPLAY_APPEARANCE_AUTHORITY (retained, not deleted)")
    check(aa.LEGACY_APPEARANCE_FIELDS.get("field_phase1") == "NOT_GAMEPLAY_APPEARANCE_AUTHORITY",
          "field_phase1 marked NOT_GAMEPLAY_APPEARANCE_AUTHORITY")
    check(aa.LEGACY_APPEARANCE_FIELDS.get("shared") == "NOT_GAMEPLAY_APPEARANCE_AUTHORITY",
          "shared marked NOT_GAMEPLAY_APPEARANCE_AUTHORITY")

    print("[server wiring: oracle + v0.4 profiles load + no rewrite + Test 2.0 byte-identical]")
    import server  # noqa: E402
    O = server.build_oracle()
    # PROMT-ID-0158: the live app bumped to 0.5.1 and the oracle now exposes the JOINED workload summary
    # (the historical 0154 appearance_authority view below is unchanged: 57 identities, R1-S2 == 16).
    check(O["meta"]["application_version"] == "0.5.1", "oracle meta exposes app 0.5.1 (0158 bugfix release)")
    check(O["meta"]["profile_schema"] == "palette-profile/v1", "oracle meta exposes profile schema v1")
    check("appearance_authority" in O, "oracle carries the (joined) appearance_authority summary (back-compat key)")
    check(O["appearance_authority"]["manifest_identity_counts"]["R1-S2"] == 18,
          "oracle R1-S2 workload identity count == 18 (v2 adds the R1-S2 PC080SN fire + water pool)")
    check(A.manifest_identity_count("R1-S2") == 16,
          "HISTORICAL 0154 appearance_authority view still reports R1-S2 == 16 (reproducible)")
    # a usage governed by the manifest carries the authority block + membership deprecation marker
    us = {u.get("map_key"): u for u in O["usages"]}
    bat = us.get("usage:small_bat:bank0x3E")
    check(bat and bat.get("appearance_authority", {}).get("stable_id") == "enemy.small_bat",
          "small_bat usage carries its appearance_authority block")
    check(bat.get("membership_authority") == "NOT_GAMEPLAY_APPEARANCE_AUTHORITY",
          "legacy membership marked deprecated on the usage")
    # v0.4 profile (Test 2.0) loads via _backfill_policy; schema normalized in memory, file untouched
    t20_path = os.path.join(ROOT, "analysis/graphics_optimizer/editor_policy/Test_2_0.json")
    before = hashlib.sha256(open(t20_path, "rb").read()).hexdigest()
    pol = server._backfill_policy(json.load(open(t20_path)))
    check(pol.get("schema_stored") == "v0.4", "stored v0.4 schema label preserved on load")
    check(pol.get("schema_normalized") == "palette-profile/v1", "schema normalized to palette-profile/v1 in memory")
    after = hashlib.sha256(open(t20_path, "rb").read()).hexdigest()
    check(before == after, "loading Test 2.0 did NOT rewrite the file (byte-identical)")

    print("[presentation objects remain accessible]")
    present_oids = {u.get("object_id") for u in O["usages"]}
    for pid in ("object:attract.game_over", "object:hud.score_digits", "object:hud.p1_label"):
        check(pid in present_oids, "presentation object still in roster: %s" % pid)

    print("[deterministic output]")
    r1 = json.dumps(A.roster("R2-S1"), sort_keys=True)
    r2 = json.dumps(aa.AppearanceAuthority().roster("R2-S1"), sort_keys=True)
    check(r1 == r2, "roster output is deterministic across instances")

    print()
    if FAILS:
        print("RESULT: %d FAILED" % len(FAILS))
        for m in FAILS:
            print("   -", m)
        sys.exit(1)
    print("RESULT: ALL PASS")


if __name__ == "__main__":
    main()
