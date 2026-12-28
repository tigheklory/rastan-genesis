#!/usr/bin/env python3
"""PROMT-ID-0343: R1-S2 falling water (base $01FC, backing record 20) and suspended spike plate (base $0235,
backing record 21) for the Palette Composer — a READ-ONLY adapter over Cody's independent census.

Source evidence (never modified here):
  analysis/graphics_optimizer/cody_pc090oj_census/census.json            (0336, corrected by 0337/0339)
  docs/design/Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0336_record21_environmental_installer.md

What is taken from the census, per family, restricted to frames whose `sections` include R1-S2:
  graphics      variants[frame].graphics -> graphics[...].components (code, x, y, flips, opaque pens)
  palette       variants[frame].component_palettes -> palettes[...] (bank, ROM source address, 16 RGB)
  states        frame selectors (water: selectors $87-$8F relative to the stream head; plate: seed $91 and
                $92 extend/retract position steps)
  appearance    actors[...].appearances["R1-S2"] + record21_environmental_join (records 20 -> 21 handoff)

Identity (no new stable IDs; existing workload-manifest identities):
  falling water -> env.falling_water.r1s2   (manifest: UNRESOLVED in R1-S2)
  spike plate   -> marker.0x0235            (manifest: PROVEN_ABSENT in R1-S2 — contradicted by the 0336 ROM
                                             evidence; the Composer applies the census as an R1-S2-only
                                             supplement; the manifest/Bestiary are NOT changed here)
The census actor key for the water is `r3-01fc` (one base-$01FC actor, two stage routes); only its R1-S2
frames are used.  The R3-S1 water stays the separate Test 3.0 family `hazard.r3.01fc`.

    python3 tools/graphics_editor/r1s2_environmental_actors.py   -> summary on stdout
"""
from __future__ import annotations

import json
import os
from functools import lru_cache

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CENSUS = os.path.join(ROOT, "analysis/graphics_optimizer/cody_pc090oj_census/census.json")
REPORT_0336 = "docs/design/Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0336_record21_environmental_installer.md"
SUBROUND = "R1-S2"
SCENE = "PAL-R1-S2-PLANEA-CASTLE"

WATER_KEY = "object:env.falling_water.r1s2"
PLATE_CAP_KEY = "object:env.spike_plate_0235.r1s2.cap"
PLATE_BODY_KEY = "object:env.spike_plate_0235.r1s2.body"
STABLE = {WATER_KEY: "env.falling_water.r1s2", PLATE_CAP_KEY: "marker.0x0235", PLATE_BODY_KEY: "marker.0x0235"}
FAMILIES = {
    "water": {"census_actor": "r3-01fc", "base": 0x01FC, "stable_id": "env.falling_water.r1s2",
              "name": "Falling water · $01FC", "record": 20},
    "plate": {"census_actor": "environment-0235", "base": 0x0235, "stable_id": "marker.0x0235",
              "name": "Suspended spike plate · $0235", "record": 21},
}


class CensusError(Exception):
    pass


def _h(v):
    return "$%06X" % v if isinstance(v, int) else str(v)


@lru_cache(maxsize=2)
def _census(mtime_ns):
    with open(CENSUS) as f:
        return json.load(f)


def census():
    try:
        return _census(os.stat(CENSUS).st_mtime_ns)
    except OSError as e:
        raise CensusError("census not available: %s" % e)


def _components(d, frame_hash):
    v = d["variants"][frame_hash]
    g = d["graphics"][v["graphics"]]
    comps = json.loads(g["components"]) if isinstance(g["components"], str) else g["components"]
    pals = v["component_palettes"]
    if len(pals) != len(comps):
        raise CensusError("variant %s: %d components, %d palettes" % (frame_hash[:12], len(comps), len(pals)))
    out = []
    for c, ph, nib in zip(comps, pals, v["component_color_nibbles"]):
        p = d["palettes"][ph]
        out.append({"code": int(c["code"]), "x": int(c["x"]), "y": int(c["y"]), "fx": bool(c["hflip"]),
                    "fy": bool(c["vflip"]), "opaque_pens": list(c["opaque_pens"]), "bank": int(p["bank"]),
                    "nibble": int(nib), "rgb": [list(x) for x in p["rgb"]], "palette_source": int(p["source_address"]),
                    "palette_state": p.get("state")})
    return out


def _water_label(sel):
    s = sel["selector"]
    if sel.get("seed_selector") is not None:
        return ("selector $%02X · position step %d (graphics from $%02X)" % (s, sel.get("position_step", 0), sel["seed_selector"]),
                (sel["seed_selector"], s, sel.get("position_step", 0)))
    return "selector $%02X" % s, (s, s, -1)


def _plate_label(sels):
    s0 = sels[0]
    if s0.get("phase") == "seed":
        return "seed · selector $%02X (full composition)" % s0["selector"], (0, 0)
    ext = [s for s in sels if s.get("phase") == "extend"]
    ret = [s for s in sels if s.get("phase") == "retract"]
    lab = "selector $%02X · extend step %s" % (s0["selector"], "/".join(str(s["step"]) for s in ext))
    if ret:
        lab += " = retract step %s" % "/".join(str(s["step"]) for s in ret)
    return lab, (1, ext[0]["step"] if ext else 99)


@lru_cache(maxsize=2)
def _frames_cached(mtime_ns):
    d = _census(mtime_ns)
    out = {}
    for fam, spec in FAMILIES.items():
        act = d["actors"].get(spec["census_actor"])
        if not act or SUBROUND not in (act.get("appearances") or {}):
            raise CensusError("census actor %s has no %s appearance" % (spec["census_actor"], SUBROUND))
        rows = []
        for h, f in act["frames"].items():
            if SUBROUND not in (f.get("sections") or []):
                continue
            sels = [s for s in f["selectors"] if SUBROUND in (s.get("sections") or [])]
            if not sels or any(int(s.get("base", spec["base"])) != spec["base"] for s in sels):
                raise CensusError("%s frame %s: selector base is not $%04X" % (fam, h[:12], spec["base"]))
            label, order = _water_label(sels[0]) if fam == "water" else _plate_label(sels)
            rows.append({"frame": h, "label": label, "order": order, "selectors": sels,
                         "status": f.get("status") or [], "components": _components(d, h)})
        rows.sort(key=lambda r: (r["order"], r["frame"]))
        out[fam] = rows
    return out


def frames():
    """{"water": [frame...], "plate": [frame...]} — R1-S2 frames only, ordered by selector / movement step."""
    try:
        return _frames_cached(os.stat(CENSUS).st_mtime_ns)
    except OSError as e:
        raise CensusError("census not available: %s" % e)


@lru_cache(maxsize=2)
def _evidence_cached(mtime_ns):
    d = _census(mtime_ns)
    j = d.get("record21_environmental_join") or {}
    if j.get("stage") != SUBROUND or j.get("predecessor_record") != 20 or j.get("target_record") != 21:
        raise CensusError("record21_environmental_join is not the R1-S2 record 20 -> 21 join")
    w = d["actors"]["r3-01fc"]["appearances"][SUBROUND]
    p = d["actors"]["environment-0235"]["appearances"][SUBROUND]
    fr = _frames_cached(mtime_ns)
    water = {"status": "CONDITIONAL_PROVEN", "records": sorted({r for a in w for r in a.get("backing_records", [])}),
             "confidence": "CONFIRMED by original ROM (Cody 0336 census; offline proof — live lifetime frames not captured)",
             "manifest_note": "workload manifest says UNRESOLVED for env.falling_water.r1s2 (PALTOOL-006)",
             "evidence": ["markers %s in slots %s (constructor %s; carried slots %s)" % (
                              "/".join("$%02X" % a["marker"] for a in w), "/".join("A5+$%04X" % a["slot"] for a in w),
                              "/".join(_h(a["constructor_operand"]) for a in w), "/".join("A5+$%04X" % a["alternate_slot"] for a in w)),
                          w[0]["guard"], "%d R1-S2 poses, bank $%02X (palette %s)" % (
                              len(fr["water"]), fr["water"][0]["components"][0]["bank"], _h(fr["water"][0]["components"][0]["palette_source"]))],
             "source": REPORT_0336}
    plate = {"status": "CONDITIONAL_PROVEN", "records": sorted({r for a in p for r in a.get("backing_records", [])}),
             "confidence": "CONFIRMED by original ROM (Cody 0336 census; offline proof — live lifetime frames not captured)",
             "supersedes_manifest_absence": True,
             "manifest_note": "workload manifest says PROVEN_ABSENT for marker.0x0235 in R1-S2 (PALTOOL-010/011 "
                              "'round-1 marker chain materializes only the M burst') — contradicted by $043984 "
                              "(Round-1 branch writes base $0235); manifest/Bestiary update needs Tighe approval",
             "evidence": ["installer %s rearms the record-20 water slots %s as marker-$%02X hunters (base $%04X)" % (
                              _h(j["installer"]), "/".join("A5+$%04X" % x["slot"] for x in j["waters"]), p[0]["marker"], p[0]["base"]),
                          p[0]["guard"], "same-row ordinal scan %s; witness columns %s" % (
                              _h(j["scanner"]), j["scan_witness"]["latched_marker_columns"]),
                          "%d R1-S2 compositions (seed + %d extend/retract position steps), banks %s" % (
                              len(fr["plate"]), len(fr["plate"]) - 1,
                              "/".join("$%02X" % b for b in sorted({c["bank"] for r in fr["plate"] for c in r["components"]})))],
             "source": REPORT_0336}
    return {"subround": SUBROUND, "scene": SCENE, "census": os.path.relpath(CENSUS, ROOT), "census_status": d.get("status"),
            "identities": {"env.falling_water.r1s2": water, "marker.0x0235": plate},
            "not_promoted": "only the R1-S2 appearances are applied; the census's R2-S2 / R3-S2 / R4-S2 plate "
                            "placements (needs_requalification) and the R3-S1 water are NOT promoted here"}


def evidence():
    """R1-S2 source evidence {subround, identities{stable_id: {...}}}; raises CensusError when unavailable."""
    try:
        return _evidence_cached(os.stat(CENSUS).st_mtime_ns)
    except OSError as e:
        raise CensusError("census not available: %s" % e)


# ======================================================================================================
# PROMT-ID-0345: the remaining recovered environmental actors (same census, same read-only contract).
#
# Each family is split into one or more MAPPING GROUPS.  A group is one palette-mapping key (map_key) that
# resolves to ONE existing workload-manifest identity (no new stable IDs).  A group covers a set of census
# sections (subrounds); every section is a variant (object_id) of the family row so its frames stay
# separate.  If a frame genuinely uses several arcade banks whose colours differ at shared pens, each bank
# becomes its own component key `<map_key>.bank0xNN` (same rule as the 0343 plate cap/body).
#
# Appearance per section comes from the census appearance entries (corrected 0337/0339 associations):
#   live_qualified_records non-empty                 -> CONDITIONAL_PROVEN   ("source-qualified")
#   anything else (needs_requalification, unjoined)   -> UNRESOLVED + PROVISIONAL label (graphics proven,
#                                                       placement not qualified; never promoted)
# ======================================================================================================
CENSUS_FAMILIES = {
    "rock_block_0179": {
        "census_actor": "environment-0179", "base": 0x0179, "name": "Breakable rock block · $0179",
        "groups": [
            # COMPLETES the existing Composer family (generator-consumed key; manifest env.cave_block.r1)
            {"map_key": "usage:cave_block:bank0x3C", "object_id": "object:hazard.cave_block",
             "stable_id": "env.cave_block.r1", "sections": ["R1-S1"], "existing": True},
            # PALTOOL-009 keeps the marker-materialized $0179 a distinct identity (marker.0x0179.r6)
            {"map_key": "object:env.rock_block_0179.marker48", "stable_id": "marker.0x0179.r6",
             "sections": ["R2-S2", "R4-S1", "R6-S1"],
             "name": "Breakable rock block · $0179 (marker $48 materialization)"}]},
    "ceiling_press_0236": {
        "census_actor": "environment-0236", "base": 0x0236, "name": "Telescoping ceiling press · $0236",
        "groups": [{"map_key": "object:env.ceiling_press_0236", "stable_id": "marker.0x0236",
                    "sections": ["R1-S2", "R4-S2"]}]},
    "sliding_hazard_0546": {
        "census_actor": "environment-0546", "base": 0x0546, "name": "Sliding four-piece hazard · $0546",
        "groups": [{"map_key": "object:env.sliding_hazard_0546", "stable_id": "marker.0x0546",
                    "sections": ["R2-S1", "R5-S1"]}]},
    "pulsing_column_05e9": {
        "census_actor": "environment-05e9", "base": 0x05E9, "name": "Pulsing contact column · $05E9",
        "groups": [{"map_key": "object:env.pulsing_column_05e9", "stable_id": "marker.0x05E9",
                    "sections": ["R2-S1", "R5-S1"]}]},
    # PROMT-ID-0355: the suspended spike plate's OTHER census sections (R1-S2 stays the 0343 source family above).
    # Same identity, same two palette components ($43 cap / $4C body) on the SAME 0343 mapping keys that Cody's
    # 0351 producer resolves game-wide, so a stage needing its own colours uses a stage-only override.  Statuses
    # come from the census rule unchanged: R2-S2 scripted live-marker installers and the R3-S2/R4-S2 marker
    # placements are not live-qualified -> UNRESOLVED (provisional placement), authorable, never promoted.
    "spike_plate_0235": {
        "census_actor": "environment-0235", "base": 0x0235, "name": "Suspended spike plate · $0235",
        "bank_labels": {0x43: "cap · bank $43", 0x4C: "plate body · bank $4C"},
        "native_note": "authorable mapping — the 0343 cap/body keys are resolved by Cody's native plate producer "
                       "(0351) for its marker/state-qualified stages; other stages have no native producer yet",
        "groups": [{"map_key": "object:env.spike_plate_0235", "stable_id": "marker.0x0235",
                    "bank_keys": {0x43: PLATE_CAP_KEY, 0x4C: PLATE_BODY_KEY},
                    "sections": ["R2-S2", "R3-S2", "R4-S2"]}]},
    # PROMT-ID-0355: type-$0C weapon pickups (record type $0C, base $050B, mode 0, bank $33 — Cody 0281/0314/0353).
    # Three graphical identities (Fire Sword $BC-$BE, Axe $BF-$C1, Hammer $C2-$C4) selected by the pickup offset at
    # $042A46-$042A66; NOT Rastan's equipped weapons (separate producer and palette, 0353).  R3-S1 is the census
    # bat-encounter route (cursor 48 group 2, $04ADDC; manifest scripted.type0c CONDITIONAL); the R1-S1 Axe is the
    # cursor-2 route $045ADE / marker $3A / $045B18 (0353, natural Original Arcade MAME, identical bank-$33 words).
    "weapon_pickup_0c": {
        "census_actor": "type-0c", "base": 0x050B, "name": "Weapon pickup · type $0C",
        "bank_labels": {0x33: "bank $33"},
        "native_note": "authorable mapping only — Cody's 0353 native pickup lookup reuses the R3-S1 Test 3.0 "
                       "scripted.bat_leader pickup pieces; this key is not consumed by a native producer yet. Shares the "
                       "arcade palette bank $33 with Rastan and his equipped weapons (one palette, separate graphics: "
                       "pickup codes $050B-$0518, separate producer)",
        "groups": [
            {"map_key": "object:pickup.axe", "stable_id": "scripted.type0c", "frame_filter": "Axe pickup",
             "name": "Axe pickup", "sections": ["R1-S1", "R3-S1", "R6-S2"],
             "extra_sections": {"R1-S1": {"frames_from": "R3-S1", "status": "CONDITIONAL_PROVEN", "records": [2, 7],
                                          "label": "source-qualified: cursor-2 route $045ADE (Cody 0353, natural Original "
                                                   "Arcade MAME) and cursor-7 route $045998 (static, PROMT-ID-0357 follow-up), "
                                                   "marker $3A, offset 3, constructor $045B18, selectors $BF-$C1"}},
             "section_status": {"R3-S1": {"status": "CONDITIONAL_PROVEN",
                                          "label": "source-qualified: cursor-48 group-2 route $04ADDC, marker $34 "
                                                   "(Cody 0314/0353, natural Original Arcade MAME)"}}},
            {"map_key": "object:pickup.hammer", "stable_id": "scripted.type0c", "frame_filter": "Hammer pickup",
             "name": "Hammer pickup", "sections": ["R1-S1", "R1-S2", "R3-S1", "R6-S1"],
             # PROMT-ID-0357 follow-up: R1 dispatch $04580C stores pickup offset 6 (A5+$0254 -> +$25, selector $BC+6 = $C2)
             "extra_sections": {"R1-S1": {"frames_from": "R3-S1", "status": "CONDITIONAL_PROVEN", "records": [13],
                                          "label": "source-qualified (static, original arcade program): cursor-13 route "
                                                   "$0458F4 -> $0458AA when A5+$10CC == 6, marker $34, offset 6, "
                                                   "constructor $045B18, selectors $C2-$C4"},
                                "R1-S2": {"frames_from": "R3-S1", "status": "CONDITIONAL_PROVEN", "records": [17],
                                          "label": "source-qualified (static, original arcade program): cursor-17 route "
                                                   "$04586C when A5+$10CC >= 6, offset 6, constructor $045B18, "
                                                   "selectors $C2-$C4"}},
             "section_status": {"R3-S1": {"status": "CONDITIONAL_PROVEN",
                                          "label": "source-qualified: R3-S1 bat-encounter pickup route (census type $0C, "
                                                   "selectors $C2-$C4; manifest scripted.type0c CONDITIONAL)"}}},
            {"map_key": "object:pickup.fire_sword", "stable_id": "scripted.type0c", "frame_filter": "Fire Sword pickup",
             "name": "Fire Sword pickup", "sections": ["R1-S1", "R3-S1"],
             # PROMT-ID-0357 follow-up: R1 dispatch $04580C stores pickup offset 0 (selector $BC+0 = $BC)
             "extra_sections": {"R1-S1": {"frames_from": "R3-S1", "status": "CONDITIONAL_PROVEN", "records": [5],
                                          "label": "source-qualified (static, original arcade program): cursor-5 route "
                                                   "$0459E2 when A5+$10CC >= 11, marker $3A, offset 0, constructor "
                                                   "$045B18, selectors $BC-$BE"}},
             "section_status": {"R3-S1": {"status": "CONDITIONAL_PROVEN",
                                          "label": "source-qualified: R3-S1 bat-encounter pickup route (census type $0C, "
                                                   "selectors $BC-$BE; manifest scripted.type0c CONDITIONAL)"}}}]},
    # PROMT-ID-0363: census-qualified actors that Build 0612 rendered with raw pens because no Composer key
    # existed.  Exposed as authorable families so a saved mapping reaches the native producer automatically
    # (gen_reindexed_pc090oj game-wide overlay keyed by the census pieces' (code, effective bank)).
    #   R3-S1 falling water: census r3-01fc R3-S1 frames, effective bank $3F (Cody 0353: arcade control $0063,
    #   object nibble $F) — a DIFFERENT arcade palette from the R1-S2 bank-$4F water, so it needs its own map.
    #   Pit flame $0224 and the parent-linked fire projectile $0D5C: census R3-S1 frames, effective bank $30.
    "falling_water_r3s1": {
        "census_actor": "r3-01fc", "base": 0x01FC, "name": "Falling water · $01FC (R3-S1, bank $3F)",
        "groups": [{"map_key": "object:env.falling_water.r3s1", "stable_id": "marker.0x01FC",
                    "sections": ["R3-S1"]}]},
    "pit_flame_0224": {
        "census_actor": "r3-0224", "base": 0x0224, "name": "Pit flame · $0224",
        "groups": [{"map_key": "object:env.pit_flame_0224", "stable_id": "marker.0x0224",
                    "sections": ["R3-S1"]}]},
    "parent_fire_0d5c": {
        "census_actor": "r3-0d5c", "base": 0x0D5C, "name": "Parent-linked fire projectile · $0D5C",
        "groups": [{"map_key": "object:env.parent_fire_0d5c", "stable_id": "marker.0x0D5C",
                    "sections": ["R3-S1"]}]},
    "brick_column_0dab": {
        "census_actor": "environment-0dab", "base": 0x0DAB, "name": "Brick column overlay · $0DAB",
        "groups": [{"map_key": "object:env.brick_column_0dab", "stable_id": "marker.0x0DAB",
                    "sections": ["R1-S1"]}]},
}
# PROMT-ID-0346 CORRECTION of 0345: the R3-S1 Test 3.0 audit entity hazard.r3.0266 ("Scripted hazard · $0266",
# 0314/0315 path) is NOT the floor-spear actor.  It pools every base-$0266 route of the 0314 audit: 33 spear
# frames ($75 seed + 32 $76 rows), 33 frames of the census-UNRESOLVED marker-$6C/$6D resource ($91/$92, the
# only source of its bank $33) and 4 shared $70-$73 retirement frames (also attributed to the rope/pit flame).
# Its default frame is the unpositioned $75 seed (16x18 stack).  It is preserved untouched (Test 3.0 bindings);
# the real floor spears are the separate family FLOOR_SPEARS below.
NOT_FLOOR_SPEARS = {"hazard.r3.0266": "pooled base-$0266 audit entity (spears + unresolved $91/$92 + shared $70-$73)"}
CENSUS_ALIASES = {g["map_key"]: g["stable_id"] for f in CENSUS_FAMILIES.values() for g in f["groups"] if not g.get("existing")}
_PHASE_ORDER = {"seed": 0, "live": 1, "breakup": 2, "extend": 3, "advance": 3, "retract": 4, "return": 4}


def _generic_label(sels):
    s0 = sels[0].get("selector", sels[0].get("animation"))   # PROMT-ID-0355: R3 scripted frames name it "animation"
    if all(x.get("phase") is None for x in sels) and sels[0].get("source_sequence"):
        fc = sels[0].get("facing")
        return ("%s · selector $%02X%s" % (sels[0]["source_sequence"], s0,
                                          "" if fc is None else (" · facing %s" % ("right" if fc else "left"))),
                (1, s0, 0 if fc is None else fc))
    ph = sorted(sels, key=lambda x: (_PHASE_ORDER.get(x.get("phase"), 9), x.get("step", 0)))
    first = ph[0]
    if first.get("phase") == "seed":
        lab = "seed · selector $%02X (full composition)" % s0
        rest = [x for x in ph[1:]]
        if rest:
            lab += " + " + ", ".join("%s step %d" % (x.get("phase"), x.get("step", 0)) for x in rest)
        return lab, (0, 0, s0)
    if first.get("phase") == "live":
        return "selector $%02X · pose %d" % (s0, first.get("step", 0)), (1, first.get("step", 0), s0)
    return ("selector $%02X · " % s0 + " = ".join("%s step %d" % (x.get("phase"), x.get("step", 0)) for x in ph),
            (_PHASE_ORDER.get(first.get("phase"), 9), first.get("step", 0), s0))


def _section_status(app_entries):
    """Census appearance entries for one section -> (status, provisional, label, records)."""
    qual = sorted({r for a in app_entries for r in (a.get("live_qualified_records") or [])})
    recs = sorted({r for a in app_entries for r in (a.get("backing_records") or [])})
    if qual:
        return "CONDITIONAL_PROVEN", False, "source-qualified placement (records %s)" % qual, qual
    why = sorted({a.get("placement_status") or a.get("kind") or "unqualified" for a in app_entries})
    return "UNRESOLVED", True, "PROVISIONAL placement — graphics proven; census placement %s" % "/".join(w.replace("_", " ") for w in why), recs


@lru_cache(maxsize=2)
def _census_families_cached(mtime_ns):
    d = _census(mtime_ns)
    out = {}
    for fam, spec in CENSUS_FAMILIES.items():
        act = d["actors"].get(spec["census_actor"])
        if not act:
            raise CensusError("census actor %s missing" % spec["census_actor"])
        apps = act.get("appearances") or {}
        groups = []
        for g in spec["groups"]:
            secs = []
            for sec in g["sections"]:
                extra = (g.get("extra_sections") or {}).get(sec)   # PROMT-ID-0355: a section the census actor
                fsec = extra["frames_from"] if extra else sec       # lacks, proven by a cited report, same frames
                if not extra and sec not in apps:
                    raise CensusError("%s: census has no %s appearance" % (fam, sec))
                if extra:
                    status, prov, label, recs = extra["status"], False, extra["label"], list(extra["records"])
                else:
                    status, prov, label, recs = _section_status(apps[sec])
                ovr = (g.get("section_status") or {}).get(sec)      # PROMT-ID-0355: cited source qualification
                if ovr:
                    status, prov, label = ovr["status"], False, ovr["label"]
                    recs = list(ovr.get("records") or recs)
                rows = []
                for h, f in act["frames"].items():
                    if fsec not in (f.get("sections") or []):
                        continue
                    sels = [s for s in f["selectors"] if fsec in (s.get("sections") or [])] or f["selectors"]
                    if g.get("frame_filter") and not any(s.get("source_sequence") == g["frame_filter"] for s in sels):
                        continue
                    if any(int(s.get("base", spec["base"])) != spec["base"] for s in sels):
                        raise CensusError("%s frame %s: selector base is not $%04X" % (fam, h[:12], spec["base"]))
                    lab, order = _generic_label(sels)
                    rows.append({"frame": h, "label": lab, "order": order, "selectors": sels,
                                 "status": f.get("status") or [], "components": _components(d, h)})
                if not rows:
                    raise CensusError("%s: no %s frames" % (fam, sec))
                rows.sort(key=lambda r: (r["order"], r["frame"]))
                secs.append({"section": sec, "status": status, "provisional": prov, "label": label,
                             "records": recs, "guards": [a.get("guard") for a in apps.get(sec, []) if a.get("guard")],
                             "frames": rows})
            groups.append({**g, "sections_data": secs})
        out[fam] = {**spec, "groups": groups, "unresolved": act.get("unresolved") or [],
                    "census_evidence": act.get("evidence"), "census_name": act.get("name")}
    out[SPEAR_FAMILY] = _floor_spear_family(d)
    return out


# ======================================================================================================
# PROMT-ID-0346: floor spears · marker $46 · base $0266 (census actor r3-0266), checked against the ROM.
#
#   seed      selector $75 (program $03E239): 10 resident pieces, two columns of cap + tip + 3 shafts, all at
#             relative (0,0)/(0,-2) — the compositor seed, NOT a displayed pose (it is what 0345 showed).
#   movement  selector $76 (program $03E262, handler $03C830): table $03CE30 holds 32 rows of four signed
#             byte offsets.  Columns X=-8 and X=-24 (handler $03C848/$03C854) reuse the same row; a zero
#             offset parks the piece at Y=$180.  $0442BA steps the row 0->31 (extend) and 31->0 (retract).
#   cap tile  $03C89A (round 3 only): D7=$0A0D; +1 when column X == -8 ($03C8A6); +7 when record
#             A5+$013E >= $3F ($03C8AE).  -> R3 records < $3F: X=-24 $0A0D, X=-8 $0A0E; >= $3F: $0A14/$0A15.
#             The census sequence (cody_pc090oj_0325_publication.floor_spear_sequence) assigns $0A0D to X=-8
#             — swapped; the census is read-only, so the ROM order is applied here and reported.
#   priority  the first PC090OJ entry is the highest priority (MAME pc090oj.cpp, Build 0249 note), so each
#             piece carries rec = its SAT index and the composite draws the cap over the rising tip.
#   banks     tips/shafts bank $3C (ROM $050162), cap bank $3D (ROM $0501C2): different colours -> two
#             mapping components.
# ======================================================================================================
SPEAR_FAMILY = "floor_spears_0266"
SPEAR_KEY = "object:env.floor_spears_0266"
SPEAR_STABLE = "marker.0x0266"
MAINCPU = os.path.join(ROOT, "build/regions/maincpu.bin")
SPEAR_TABLE = 0x3CE30
SPEAR_ROM_CHECKS = {   # address -> exact original bytes the reading above depends on
    0x3E262: bytes.fromhex("1000 0003ce30"),                        # $76 program: position control, table $03CE30
    0x3C846: bytes.fromhex("7605 343cfff8 61000010 5988 7605 343cffe8"),  # columns X=-8 then X=-24, same row
    0x3C874: bytes.fromhex("337c01800002"),                         # zero offset -> Y=$180 (parked)
    0x3C89A: bytes.fromhex("0c2d00030118 661a 3e3c0a0d 0c0200f8 6602 5247 0c6d003f013e 6502 5e47 33470004"),
}


def _cap_code(x, record):
    return 0x0A0D + (1 if x == -8 else 0) + (7 if record >= 0x3F else 0)


@lru_cache(maxsize=1)
def _maincpu(mtime_ns):
    with open(MAINCPU, "rb") as f:
        return f.read()


def _spear_rom():
    try:
        rom = _maincpu(os.stat(MAINCPU).st_mtime_ns)
    except OSError as e:
        raise CensusError("original maincpu ROM not available: %s" % e)
    for addr, want in SPEAR_ROM_CHECKS.items():
        if rom[addr:addr + len(want)] != want:
            raise CensusError("floor spears: ROM bytes at $%06X differ from the verified reading" % addr)
    rows = []
    for r in range(32):
        rows.append([b - 256 if b > 127 else b for b in rom[SPEAR_TABLE + 4 * r:SPEAR_TABLE + 4 * r + 4]])
    return rows


def _floor_spear_family(d):
    act = d["actors"].get("r3-0266")
    if not act:
        raise CensusError("census actor r3-0266 missing")
    rows = _spear_rom()
    app = (act.get("appearances") or {}).get("R3-S1") or []
    if not any(a.get("marker") == 0x46 and a.get("slot") == 0x448 for a in app):
        raise CensusError("floor spears: census R3-S1 appearance is not marker $46 / slot A5+$0448")
    cells = {sec: sorted(int(r) for r, cs in d["subrounds"][sec]["marker_cells"].items()
                         if any(c.get("marker") == 0x46 for c in cs)) for sec in ("R3-S1", "R3-S2")}
    seed, moves, swapped = None, {}, 0
    for h, f in act["frames"].items():
        sel = f["selectors"]
        comps = _components(d, h)
        if sel[0]["animation"] == 0x75:
            if len(comps) != 10:
                raise CensusError("floor spears: seed has %d pieces" % len(comps))
            seed = (h, f, comps)
            continue
        if any(s["animation"] != 0x76 for s in sel):
            raise CensusError("floor spears: unexpected selector in frame %s" % h[:12])
        row = sel[0]["publication"]["table_row"]
        want = [o for o in rows[row] if o]
        for x in (-8, -24):
            col = [c for c in comps if c["x"] == x]
            if [c["y"] for c in col] != [0] + want or col[0]["code"] not in (0x0A0D, 0x0A0E):
                raise CensusError("floor spears: census row %d column X=%d disagrees with ROM table $%06X" % (row, x, SPEAR_TABLE))
            swapped += col[0]["code"] != _cap_code(x, 0)
        steps = sorted(s["publication"]["sequence_step"] for s in sel)
        moves[row] = (h, f, comps, steps)
    if seed is None or sorted(moves) != list(range(32)):
        raise CensusError("floor spears: census does not hold the seed + 32 movement rows")

    def frames_for(record):
        out = []
        for row in range(32):
            h, f, comps, steps = moves[row]
            cs = []
            for i, c in enumerate(comps):
                c = dict(c, rec=i)
                if c["code"] in (0x0A0D, 0x0A0E):
                    c["code"] = _cap_code(c["x"], record)
                cs.append(c)
            rise = -rows[row][0]
            out.append({"frame": h, "order": (row,),
                         "label": "movement %02d/32 · spears up %d px (extend step %d; retract step %d)"
                                  % (row + 1, rise, steps[0], steps[-1]),
                         "selectors": f["selectors"], "status": ["selector $76 row %d (table $%06X)" % (row, SPEAR_TABLE)],
                         "components": cs})
        h, f, comps = seed
        out.append({"frame": h, "order": (99,),
                    "label": "seed · selector $75 — compositor seed before the movement loop (pieces not yet "
                             "positioned; NOT a displayed pose)",
                    "selectors": f["selectors"], "status": f.get("status") or [],
                    "components": [dict(c, rec=i) for i, c in enumerate(comps)]})
        return out

    r3s2_lo = [r for r in cells["R3-S2"] if r < 0x3F]
    r3s2_hi = [r for r in cells["R3-S2"] if r >= 0x3F]
    secs = [{"section": "R3-S1", "variant": None, "status": "CONDITIONAL_PROVEN", "provisional": False,
             "label": "source-qualified placement — marker $46 cells in record %s; constructor call $04B0E0 "
                      "materializes base $0266 in slot A5+$0448 (census; KF-105 CONFIRMED)" % "/".join(map(str, cells["R3-S1"])),
             "records": cells["R3-S1"], "guards": ["conditional scripted marker $46 (marker cell $10FB70)"],
             "frames": frames_for(min(cells["R3-S1"]))}]
    if r3s2_lo:
        secs.append({"section": "R3-S2", "variant": "rec%s" % "-".join(map(str, r3s2_lo)), "status": "UNRESOLVED",
                     "provisional": True,
                     "label": "PROVISIONAL placement — marker $46 cells in record %s; no census-qualified constructor "
                              "join for R3-S2 (caps $0A0D/$0A0E, record < $3F)" % "/".join(map(str, r3s2_lo)),
                     "records": r3s2_lo, "guards": [], "frames": frames_for(min(r3s2_lo))})
    if r3s2_hi:
        secs.append({"section": "R3-S2", "variant": "rec%s" % "-".join(map(str, r3s2_hi)), "status": "UNRESOLVED",
                     "provisional": True,
                     "label": "PROVISIONAL placement — marker $46 cells in records %s; no census-qualified constructor "
                              "join for R3-S2 (ROM $03C8AE: record >= $3F selects caps $0A14/$0A15)" % "/".join(map(str, r3s2_hi)),
                     "records": r3s2_hi, "guards": [], "frames": frames_for(min(r3s2_hi))})
    return {"census_actor": "r3-0266", "base": 0x0266, "name": "Floor spears · marker $46 · $0266",
            "bank_labels": {0x3C: "spear tips + shafts · bank $3C", 0x3D: "floor cap · bank $3D"},
            "groups": [{"map_key": SPEAR_KEY, "stable_id": SPEAR_STABLE, "sections": [s["section"] for s in secs],
                        "sections_data": secs}],
            "unresolved": [], "census_evidence": act.get("evidence"), "census_name": act.get("name"),
            "census_corrections": ["census floor_spear_sequence swaps the two cap codes in %d of 64 cap pieces (32 rows x 2 columns); ROM "
                                   "$03C8A2-$03C8AC gives X=-8 $0A0E (applied here; census unchanged)" % swapped],
            "not_floor_spears": NOT_FLOOR_SPEARS,
            "native_note": ("authorable mapping only — NOT consumed by any native producer.  The live R3-S1 SAT path "
                            "colours base $0266 from the Test 3.0 bindings of the pooled audit entity hazard.r3.0266 "
                            "(unchanged); this key is pending a native producer")}


def census_families():
    """PROMT-ID-0345 families: {fam: {..., groups: [{map_key, stable_id, sections_data: [{section, status,
    provisional, label, frames: [...]}]}]}} (read-only; raises CensusError)."""
    try:
        return _census_families_cached(os.stat(CENSUS).st_mtime_ns)
    except OSError as e:
        raise CensusError("census not available: %s" % e)


def census_evidence(subround):
    """{stable_id: evidence} for the PROMT-ID-0345 families in `subround` (stage accounting supplement).
    A provisional placement contributes UNRESOLVED (never CONDITIONAL/PROVEN); either kind marks that the
    census contradicts a manifest PROVEN_ABSENT, so an authored stage mapping is never treated as free."""
    out = {}
    for fam, f in census_families().items():
        for g in f["groups"]:
            for s in g["sections_data"]:
                if s["section"] != subround:
                    continue
                prev = out.get(g["stable_id"])
                if prev:   # PROMT-ID-0346: several variants of one identity in one stage (R3-S2 spear caps)
                    prev["records"] = sorted(set(prev["records"]) | set(s["records"]))
                    prev["evidence"].append(s["label"])
                    continue
                out[g["stable_id"]] = {
                    "status": s["status"], "records": s["records"], "provisional": s["provisional"],
                    "supersedes_manifest_absence": True,
                    "confidence": ("CONFIRMED graphics + source-qualified placement (Cody census)" if not s["provisional"]
                                   else "graphics CONFIRMED; placement PROVISIONAL (census needs requalification)"),
                    "evidence": [s["label"]] + s["guards"],
                    "source": os.path.relpath(CENSUS, ROOT)}
    return out


if __name__ == "__main__":
    ev = evidence()
    fr = frames()
    print(json.dumps({k: {"status": v["status"], "records": v["records"]} for k, v in ev["identities"].items()}, indent=1))
    for fam, rows in fr.items():
        print(fam, len(rows), "frames;", rows[0]["label"], "...", rows[-1]["label"])
