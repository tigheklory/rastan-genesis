#!/usr/bin/env python3
"""Verify the Round-3 scene-tagged Composer integration (PROMT-ID-0190).

Locks the invariants of the Round-3 Palette Composer integration:
  - server.py r3_field_usages() / r3_castle_usages() / r3_boss_usages() rosters (membership anchored to the
    proven field schedule 0x4A104 + round3_* dynamic capture + scripted-enemy PROMT-ID-0188 evidence);
  - the R3 Layer-A authoring corpus (arcade-source geometry + per-round colors);
  - the R3 Plane-B (Layer B) residency contexts on the PROTECTED Line 2;
  - no duplication of the shared Green Knight object; honest provisional/PENDING/incomplete flags;
  - the R3 subround map SPRITES environments.
Read-only; no ROM/build/counter/Test-2.0 change.

Run:  python3 tools/graphics_editor/verify_r3_rosters.py
"""
from __future__ import annotations
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "analysis/graphics_optimizer/subround_corpus"
COV = ROOT / "build/palette_export/scene_sprite_coverage.json"
MAP = ROOT / "specs/palette_subround_map.json"

_passed = 0
_failed = 0


def ck(name: str, cond: bool, detail: str = "") -> None:
    global _passed, _failed
    if cond:
        _passed += 1
        print(f"PASS {name}")
    else:
        _failed += 1
        print(f"FAIL {name}" + (f" — {detail}" if detail else ""))


def _load_server():
    spec = importlib.util.spec_from_file_location("srv_verify3", str(Path(__file__).with_name("server.py")))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main() -> int:
    srv = _load_server()
    us = srv.build_usages(srv.sprite_bank_colors())
    by_scene: dict[str, list[dict]] = {}
    for u in us:
        sk = u.get("scene_key")
        if sk:
            by_scene.setdefault(sk, []).append(u)

    s1 = by_scene.get("PAL-R3-S1-PLANEA-OUTDOOR", [])
    s2 = by_scene.get("PAL-R3-S2-PLANEA-CASTLE", [])
    s3 = by_scene.get("PAL-R3-S3-PLANEA-BOSS", [])

    # 1-3. Each R3 subround scene has a roster and every usage is tagged to its own subround.
    ck("1. R3-S1 OUTDOOR has a roster", len(s1) > 0, f"{len(s1)} usages")
    ck("2. R3-S2 CASTLE has a roster", len(s2) > 0, f"{len(s2)} usages")
    ck("3. R3-S3 BOSS has a roster", len(s3) > 0, f"{len(s3)} usages")
    ck("4. R3 usages are scene-pure (no cross-scene leak)",
       all(u["scene_key"] == "PAL-R3-S1-PLANEA-OUTDOOR" for u in s1)
       and all(u["scene_key"] == "PAL-R3-S2-PLANEA-CASTLE" for u in s2)
       and all(u["scene_key"] == "PAL-R3-S3-PLANEA-BOSS" for u in s3))

    # 5. R3-S1 field bases == proven schedule/capture families + comp2 special + scripted enemies.
    s1_bases = {u.get("base") for u in s1}
    want = {"0x004B", "0x00D0", "0x02E8", "0x0420", "0x03B3", "0x0241", "0x0400", "0x019D",  # field schedule
            "0x0A73",                                                                        # comp2 special
            "0x0129", "0x03F6", "0x0268"}                                                    # scripted (0188)
    ck("5. R3-S1 bases == proven schedule/capture/scripted set", s1_bases == want, f"got {sorted(s1_bases)}")

    # 6. Family-6 base $03B3 (first scheduled in Round 3) is present.
    ck("6. R3 introduces family-6 base $03B3", "0x03B3" in s1_bases)

    # 7. Dynamically-captured R3 field bases expose a capture-tagged frame.
    cap = {u.get("base") for u in s1 if u.get("dynamic_captured_frame")}
    ck("7. dynamic-captured frames for $02E8/$0420/$019D", {"0x02E8", "0x0420", "0x019D"} <= cap,
       f"got {sorted(cap)}")

    # 8. Scripted enemies (0188) are present, membership=scripted, identity proven; Flying Demon = $0129.
    scripted = [u for u in s1 if u.get("membership") == "scripted"]
    sbases = {u.get("base") for u in scripted}
    ck("8. scripted enemies present (Flying Demon $0129 + bats $0268/$03F6)",
       sbases == {"0x0129", "0x0268", "0x03F6"} and all(u.get("human_identity_status") == "proven" for u in scripted),
       f"got {sorted(sbases)}")

    # 9. Compositor-2 specials are honest incomplete nodes (no fabricated pieces), scene-unique.
    comp2 = [u for u in s1 + s2 if u.get("incomplete") and "compositor-2" in (u.get("frame_label") or "")]
    ck("9. comp2 specials are incomplete with no pieces and unique ids",
       bool(comp2) and all(u["n_pieces"] == 0 for u in comp2)
       and len({u["usage_id"] for u in comp2}) == len(comp2))

    # 10. The Green Knight ($033E) in R3-S2 is the SHARED green_knight object, NOT duplicated by r3field.
    s2_objs = {u.get("object_id") for u in s2}
    knight = [u for u in s2 if u.get("base") == "0x033E"]
    ck("10a. R3-S2 knight is the shared green_knight object",
       bool(knight) and all(u["object_id"] == "object:castle.green_sword_knight.r3.n3" for u in knight))
    ck("10b. no duplicate r3field knight object at base $033E",
       not any(o.startswith("object:r3field") and o.endswith("0x033E") for o in s2_objs))

    # 11. R3 boss body is the PROVEN per-round body $082C (not the degenerate dynamic-map $061D/$0275).
    body = next((u for u in s3 if u["object_id"] == "object:boss.r3.body"), None)
    bbases = {u.get("base") for u in s3}
    ck("11a. R3 boss body base is the proven $082C", bool(body) and body.get("base") == "0x082C")
    ck("11b. R3 boss roster excludes the degenerate $061D/$0275",
       "0x061D" not in bbases and "0x0275" not in bbases, f"bases {sorted(bbases)}")
    ck("11c. R3 boss body is a proven composite", bool(body) and body["composite_proven"] and body["n_pieces"] >= 2)
    ck("12. R3 boss palette PENDING + not authorable",
       bool(body) and body.get("authorable") is False
       and "PENDING" in (body.get("palette_status", {}) or {}).get("rgb_status", ""))
    wings = next((u for u in s3 if u["object_id"] == "object:boss.r3.wings"), None)
    ck("13. R3 boss wings reuse shared flying-demon $0129 (not authorable)",
       bool(wings) and wings.get("base") == "0x0129" and wings.get("authorable") is False)

    # 14. No R3 roster usage auto-claims authorable (Tighe authors the Genesis colors).
    ck("14. no R3 usage auto-claims authorable", all(u.get("authorable") is not True for u in s1 + s2 + s3))

    # 15. R3 Layer-A corpus exists (arcade-source geometry + per-round colors).
    for sk in ("PAL-R3-S1-PLANEA-OUTDOOR", "PAL-R3-S2-PLANEA-CASTLE", "PAL-R3-S3-PLANEA-BOSS"):
        ck(f"15. Layer-A corpus for {sk}",
           (CORPUS / sk / "plane_a_uses.json").is_file() and (CORPUS / sk / "plane_palette_banks.json").is_file())

    # 16. R3 Plane-B residency on PROTECTED Line 2; R3-S1 has >1 residency context (mid-round bank change).
    resid1 = json.loads((CORPUS / "PAL-R3-S1-PLANEA-OUTDOOR" / "plane_b_residency.json").read_text())
    ck("16a. R3-S1 Plane-B is on protected Line 2", resid1.get("reserved_genesis_line") == 2)
    ck("16b. R3-S1 has multiple Plane-B residency contexts", resid1.get("residency_context_count", 0) >= 2,
       f"{resid1.get('residency_context_count')} contexts")
    own = srv.scene_line_ownership("PAL-R3-S1-PLANEA-OUTDOOR")["2"]
    ck("16c. Line 2 stays non-editable for R3", own.get("editable") is False and "layer_b_residency" in own)

    # 17. scene_sprite_coverage discloses an R3 roster (ROSTER_CAPTURED), not a silent R1/P1 substitution.
    cov = json.loads(COV.read_text()).get("scenes", {})
    ck("17. R3 scenes are ROSTER_CAPTURED in scene_sprite_coverage",
       all(cov.get(sk, {}).get("coverage_status") == "ROSTER_CAPTURED"
           for sk in ("PAL-R3-S1-PLANEA-OUTDOOR", "PAL-R3-S2-PLANEA-CASTLE", "PAL-R3-S3-PLANEA-BOSS")))

    # 18. Subround map exposes the R3 SPRITES (PC090OJ) authoring environments and native_converted status.
    smap = {sr["key"]: sr for sr in json.loads(MAP.read_text())["subrounds"]}
    r3_ok = all("SPRITES" in {e["env"] for e in smap[k]["environments"]} and smap[k]["native"] == "native_converted"
                for k in ("R3-S1", "R3-S2", "R3-S3"))
    ck("18. R3 subrounds have SPRITES env + native_converted", r3_ok)

    print(f"\nR3_ROSTERS {'PASS' if _failed == 0 else 'FAIL'}  (pass={_passed}, fail={_failed})")
    return 1 if _failed else 0


if __name__ == "__main__":
    sys.exit(main())
