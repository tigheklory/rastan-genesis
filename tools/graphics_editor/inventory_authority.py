#!/usr/bin/env python3
"""PROMT-ID-0355: the ONE reconciled authority behind the Palette Composer object inventory (offline editor only).

Before 0355 the inventory, the "not editable here yet" roster and the palette consumer accounting each answered
"is X in this stage?" from a different table:
  * the sprite list used the appearance status attached to each usage for the usage's OWN home subround
    (server.build_oracle enrich(subround=u.subround)), so a boss/knight/fire row proven in its own stage was
    shown as present in EVERY stage;
  * the consumer accounting merged the manifest with the 0341 R3-S2 source evidence, the 0343 R1-S2 census
    evidence and the 0345 census sections — but only inside one endpoint, so the inventory never saw it
    (Flying Demon PROVEN_ABSENT in R3-S2 for accounting, UNRESOLVED in the list);
  * per-round scene captures (R2/R3 field rosters, castle marker chains, R3 scripted, R3 boss) were not joined
    to their identity at all, so the same identity showed twice (capture row + "not editable here yet").

This module is the single rule.  joined_model.JoinedModel.set_appearance_overlay(overlay) makes the model's
roster / occupancy / line release use it, the server attaches overlay-reconciled per-subround appearance to every
usage, and the consumer accounting takes its stage evidence from stage_evidence() below.  Nothing here edits the
manifest, Cody's census, a profile or a producer.

Precedence (unchanged from local_sprite_population.classify_reader, now applied everywhere):
  original-arcade source evidence replaces a manifest UNRESOLVED / NO_SCHEDULE status; census evidence of
  presence (or a provisional placement -> UNRESOLVED) reopens a manifest PROVEN_ABSENT; a manifest PROVEN /
  CONDITIONAL status is never weakened.
"""
from __future__ import annotations

import os
import re

import r1s2_environmental_actors as _r1env
import r3s2_consumer_evidence as _r3ev

SUBROUNDS = ["R%d-S%d" % (r, s) for r in range(1, 7) for s in range(1, 4)]
PRESENT = ("PROVEN_APPEARS", "CONDITIONAL_PROVEN")
STRONG = ("PROVEN_APPEARS", "CONDITIONAL_PROVEN", "PROVEN_ABSENT")

# ------------------------------------------------------------------------------------------ appearance
_EV_CACHE = {}


def _census_mtime():
    try:
        return os.stat(_r1env.CENSUS).st_mtime_ns
    except OSError:
        return None


def stage_evidence(subround, full_stage_only=False):
    """{stable_id: {status, records, evidence, source, ...}} for one subround — the SAME merge the consumer
    accounting used since 0341/0343/0345 (R3-S2 source evidence wins over the census supplement)."""
    key = (subround, full_stage_only, _census_mtime())
    if key in _EV_CACHE:
        return _EV_CACHE[key]
    ev = _r3ev.evidence()
    evidence = dict(ev.get("identities") or {}) if subround == ev.get("subround") else None
    if evidence is None and not full_stage_only and subround == _r1env.SUBROUND:
        try:
            evidence = dict(_r1env.evidence()["identities"])
        except _r1env.CensusError:
            evidence = None
    if not full_stage_only:
        try:
            extra = _r1env.census_evidence(subround)
        except _r1env.CensusError:
            extra = {}
        if extra:
            evidence = {**extra, **(evidence or {})}
        demon = _r3s1_demon_routes(ev) if subround == "R3-S1" else None
        if demon:
            evidence = {**(evidence or {}), "enemy.flying_demon": demon}
    _EV_CACHE[key] = evidence
    return evidence


def _record_band(subround):
    try:
        import json
        m = json.load(open(os.path.join(_r1env.ROOT, "specs/palette_subround_map.json")))
        for s in m.get("subrounds", []):
            if s.get("key") == subround:
                return tuple(s["record_band"])
    except (OSError, ValueError, KeyError):
        pass
    return None


def _r3s1_demon_routes(ev):
    """PROMT-ID-0355: the R3-S1 side of the 0341 proof.  The same passed check that makes the Flying Demon
    PROVEN_ABSENT in R3-S2 enumerates the progress records whose gate-$04AB54 handler reaches the only creator
    $045342; when every such record lies in R3-S1's record band the demon is CONDITIONAL_PROVEN there."""
    if not (ev.get("identities") or {}).get("enemy.flying_demon"):
        return None                                    # the 0341 derivation did not pass -> nothing is promoted
    band = _record_band("R3-S1")
    for c in ev.get("checks") or []:
        d = c.get("detail") or {}
        if c.get("pass") and isinstance(d, dict) and d.get("demon_routes_by_record"):
            recs = sorted(int(r) for r in d["demon_routes_by_record"])
            if band and recs and all(band[0] <= r <= band[1] for r in recs):
                return {"status": "CONDITIONAL_PROVEN", "records": recs, "confidence": "STRONG (static, original arcade program)",
                        "evidence": ["R3 gate $04AB54 reaches the only Flying Demon creator $045342 from records %s "
                                     "(R3-S1 band %d-%d), sites %s (PROMT-ID-0341 derivation)"
                                     % (recs, band[0], band[1], sorted({s for v in d["demon_routes_by_record"].values() for s in v}))],
                        "source": "tools/graphics_editor/r3s2_consumer_evidence.py (PROMT-ID-0341 derivation, R3-S1 routes)"}
    return None


def overlay(stable_id, subround, manifest_status):
    """joined_model overlay: reconciled status or None (= the manifest cell stands)."""
    evidence = stage_evidence(subround) or {}
    e = evidence.get(stable_id)
    if not e or not e.get("status"):
        return None
    st = e["status"]
    if manifest_status not in STRONG:
        corrected = st
    elif manifest_status == "PROVEN_ABSENT" and e.get("supersedes_manifest_absence") and st in PRESENT + ("UNRESOLVED",):
        corrected = st
    else:
        return None
    if corrected == manifest_status:
        return None
    src = e.get("source") or ("analysis/graphics_optimizer/r3s2_consumer_accounting/source_evidence.json"
                              if subround == "R3-S2" else "Cody census")
    return {"status": corrected, "source": src, "records": list(e.get("records") or []),
            "evidence": [x for x in (e.get("evidence") or []) if isinstance(x, str)][:6],
            "confidence": e.get("confidence"), "provisional": bool(e.get("provisional")),
            "absence_basis": e.get("absence_basis") or (e.get("checks") if corrected == "PROVEN_ABSENT" else None)}


# Identified since the 0158 manifest was written (Cody census 0322-0339, KF-107): the manifest name is kept as
# manifest_canonical_name; the inventory shows the identified one.  Names match the census-family rows.
DISPLAY_NAMES = {
    "marker.0x0235": "Suspended spike plate · $0235",
    "marker.0x0236": "Telescoping ceiling press · $0236",
    "marker.0x0546": "Sliding four-piece hazard · $0546",
    "marker.0x05E9": "Pulsing contact column · $05E9",
    "marker.0x0DAB": "Brick column overlay · $0DAB",
    "marker.0x0266": "Floor spears · marker $46 · $0266",
    "env.falling_water.r1s2": "Falling water · $01FC",
    "marker.0x01FC": "Falling water · $01FC (R3 marker pair $4B/$57)",
    "marker.0x00F4": "Swinging rope · $00F4 (marker-chain actor)",
    "marker.0x09EA": "Moving shaft / rock and rising spike · $09EA",
}


def install(model):
    model.set_appearance_overlay(overlay)
    model.set_display_names(DISPLAY_NAMES)
    return model


# ------------------------------------------------------------------------------------------ classification
CATEGORIES = [
    ("player", "Player and equipment"),
    ("enemy", "Enemies"),
    ("pickup", "Weapon pickups"),
    ("reward", "Gameplay rewards"),
    ("environment", "Environmental hazards"),
    ("boss", "Bosses and components"),
    ("effect", "Projectiles and effects"),
    ("presentation", "HUD and presentation"),
]
_GAMEPLAY_CAT = {"PLAYER": "player", "PLAYER_WEAPON": "player", "ENEMY": "enemy", "GAMEPLAY_REWARD": "reward",
                 "ENVIRONMENT": "environment", "MARKER_ACTOR": "environment", "HAZARD": "environment",
                 "DESTRUCTIBLE": "environment", "DESTRUCTIBLE_ENVIRONMENT": "environment",
                 "BOSS": "boss", "BOSS_PROJECTILE": "boss", "BOSS_PROJECTILE_COMPONENT": "boss",
                 "DEATH_EFFECT": "effect", "SCRIPTED_ACTOR": "effect", "PRESENTATION": "presentation"}

# Conclusively superseded legacy placeholders: their authoring-list representation is retired (research view),
# the record and any saved key stay loadable.  Each names the canonical owner and the source of the join.
SUPERSEDED_USAGES = {
    "object:r2field.base_0x0A5A.incomplete": ("reward.kind01..17", "Gameplay reward kinds 01–17 (base $0A5A, mode 2)",
        "base $0A5A mode-2 is the reward-pickup resource (census reward-01..17 base $0A5A); the 17 kinds are already "
        "individual authorable objects. This compositor-2 placeholder had no decode and no palette."),
    "object:r3field.r3s2.base_0x0A5A.incomplete": ("reward.kind01..17", "Gameplay reward kinds 01–17 (base $0A5A, mode 2)",
        "as above (R3-S2 capture of the same reward resource)"),
    "object:r2field.base_0x0A73.incomplete": ("effect.ordinary_death", "Ordinary enemy death / item-drop transition (base $0A73)",
        "base $0A73 is the manifest effect.ordinary_death base (census enemy-death base $0A73); placeholder had no decode"),
    "object:r3field.r3s1.base_0x0A73.incomplete": ("effect.ordinary_death", "Ordinary enemy death / item-drop transition (base $0A73)",
        "as above (R3-S1 capture)"),
    "object:r3field.r3s2.base_0x0A73.incomplete": ("effect.ordinary_death", "Ordinary enemy death / item-drop transition (base $0A73)",
        "as above (R3-S2 capture)"),
}
# PROMT-ID-0357: the R2/R3 scene-roster VM captures of field / scripted actors.  Each piece took the compositor
# program's EMBEDDED attribute nibble (anim $6E of base $004B -> nibble 8 -> the round's bank $38 colours) instead of
# the actor's palette OVERRIDE nibble (family 0 -> 6 -> bank $36), compositors 0 AND 1 were enumerated over anim
# $00-$7F, and pens were per-frame composite slots.  The canonical family now carries the census frames with the
# effective bank; these captures are superseded (no saved mapping used their keys).
_CAPTURE_DEFECT = ("corrupted arcade preview: pieces coloured with the compositor program's embedded nibble (round bank "
                   "$3x of that nibble) instead of the actor's palette override; compositor/anim enumerated, not the "
                   "actor's own mode — replaced by the canonical family's census frames (effective bank, same ROM "
                   "palette row in R1-R3)")
for _oid, _sid, _nm in [
        ("object:r2field.base_0x004B", "enemy.field.family0", "Lizardman"), ("object:r3field.base_0x004B", "enemy.field.family0", "Lizardman"),
        ("object:r2field.base_0x00D0", "enemy.field.family1", "Chimera"), ("object:r3field.base_0x00D0", "enemy.field.family1", "Chimera"),
        ("object:r2field.base_0x02E8", "enemy.field.family3", "Four-Armed Insect"), ("object:r3field.base_0x02E8", "enemy.field.family3", "Four-Armed Insect"),
        ("object:r2field.base_0x0420", "enemy.field.family4", "Horned field family"), ("object:r3field.base_0x0420", "enemy.field.family4", "Horned field family"),
        ("object:r2field.base_0x0241", "enemy.field.family8", "Valkyrie"), ("object:r3field.base_0x0241", "enemy.field.family8", "Valkyrie"),
        ("object:r2field.base_0x0400", "enemy.field.family11", "Serpent field family"), ("object:r3field.base_0x0400", "enemy.field.family11", "Serpent field family"),
        ("object:r3field.base_0x03B3", "enemy.field.family6", "Skeleton field family"), ("object:r3field.base_0x01CB", "enemy.field.family5", "Field family 5"),
        ("object:r3scr.base_0x0129", "enemy.flying_demon", "Flying Demon"), ("object:r3scr.base_0x03F6", "enemy.large_bat", "Large Bat"),
        ("object:r3scr.base_0x0268", "enemy.small_bat", "Small Bat")]:
    SUPERSEDED_USAGES[_oid] = (_sid, _nm + " (canonical family, census frames)", _CAPTURE_DEFECT)

# PC080SN Layer-A resources that were listed as sprites: authored in the Layer A tab (R1-S2 banks $014/$01F).
LAYER_A_USAGES = {
    "object:hazard.layera.pit_flame": "R1-S2 Layer A bank $014 (fire block tiles $093A-$0949, mode-8 palette cycle)",
    "object:hazard.layera.water_pit": "R1-S2 Layer A bank $01F (standing-water pool tiles, mode-9 palette cycle)",
}
# Research records (not authoring rows): retained, with disposition and the exact missing qualification.
RESEARCH_RECORDS = {
    "object:hazard.spike.floor_spike": {
        "disposition": "unresolved",
        "canonical_candidate": "marker.0x0266 floor spears (marker $46)",
        "note": "Tighe-visual R1-S2 floor spike. The row showed $09EA graphics, which are not the R1-S2 producer "
                "(PALTOOL-005). R1-S2 has eight corrected marker-$46 backing cells and the old R1/P1 corpus saw "
                "producer $0266 at section $11, but the census joins floor-spear placement only in R3-S1.",
        "missing": "an R1-S2 marker-$46 → constructor $046790 (base $0266) live join (Cody census placement)"},
    "object:hazard.spike.ceiling_spike": {
        "disposition": "unresolved",
        "canonical_candidate": "marker.0x0236 telescoping ceiling press (marker $47)",
        "note": "Tighe-visual R1-S2 ceiling spike / crusher. Its preview used $09EA graphics (not R1-S2). The census "
                "R1-S2 ceiling actor is the telescoping press $0236 (record 16 via $0467F8, provisional), which is "
                "an authorable R1-S2 row. Not merged without Tighe's confirmation that this is what he saw.",
        "missing": "Tighe visual confirmation, plus the census requalification of the record-16 press placement"},
    "object:castle.rope_climber.family8.r1": {
        "disposition": "unresolved", "canonical_candidate": "enemy.field.family8",
        "note": "PALTOOL-003/004 quarantined family-8 R1-S2 rope state; the manifest has family 8 PROVEN_ABSENT in R1-S2.",
        "missing": "a source route for a family-8 actor in R1-S2"},
}
# PROMT-ID-0357: the two unjoined captures share the VM-capture palette defect and have no census replacement
RESEARCH_RECORDS["object:r3field.base_0x019D"] = {
    "disposition": "unresolved", "canonical_candidate": "effect.special019d (base $019D)",
    "note": "R3-S1 VM capture of base $019D with the embedded-nibble palette defect (" + _CAPTURE_DEFECT.split(":")[1].split(";")[0].strip() + ").",
    "missing": "the actor's effective palette (override nibble / sprite control) and a source-qualified R3-S1 publication"}
RESEARCH_RECORDS["object:r3field.base_0x0275"] = {
    "disposition": "unresolved", "canonical_candidate": "effect.bat_death / effect.generic_burst (shared base $0275)",
    "note": "R3-S2 VM capture of base $0275 with the embedded-nibble palette defect; base shared by two identities (KF-108).",
    "missing": "the record type / caller that owns this R3-S2 publication and its effective palette"}

RESEARCH_OBJECTS = {   # analysis/graphics_optimizer/arcade_graphics_oracle/objects.json "Not yet identified" rows
    "object:unresolved.slot0_state_0dab": {
        "disposition": "superseded", "superseded_by": "marker.0x0DAB",
        "label": "actor_2c8 slot-0 dormant state (base $0DAB) — superseded",
        "note": "Non-rendering dormant slot record. Base $0DAB is now the brick column overlay (census environment-0dab, "
                "marker $49, $041B32 fixed-slot transfer), authorable in R1-S1."},
    "object:oos.0236": {
        "disposition": "superseded", "superseded_by": "marker.0x0236",
        "label": "producer $0236 — superseded by the telescoping ceiling press",
        "note": "Base $0236 is the telescoping ceiling press (census environment-0236, marker $47, $041A14); authorable "
                "R1-S2/R4-S2 rows. The old 'Phase-3 boss area' note was R1/P1 corpus section $11 = R1-S2 record 17."},
    "object:oos.0266": {
        "disposition": "superseded", "superseded_by": "marker.0x0266",
        "label": "producer $0266 — superseded by the floor spears (marker $46) + one unresolved resource",
        "note": "Base $0266 marker $46 = floor spears (census r3-0266, authorable R3-S1/R3-S2 rows). The same base also "
                "drives the census-unresolved marker-$6C/$6D resource (selectors $91/$92, bank $33)."},
    "object:oos.0234": {
        "disposition": "unresolved", "superseded_by": None,
        "label": "producer $0234 — identity unresolved (marker $4D candidate)",
        "note": "Census installer candidate only: constructor $045248 with base $0234 / marker $4D ($04665C area, pc "
                "$046654). R1-S2 has two corrected marker-$4D backing cells. No census actor, frames or palette.",
        "missing": "control-flow and live-marker qualification of the $046654 base-$0234 installer (Cody census)"},
}
# Scene-local captures that are NOT joined to an identity (shared base only, KF-108): stay stage-scoped.
UNJOINED_NOTES = {
    "object:boss.r1.effect.death": ("boss", None),
    "object:castle.marker_M_burst.r1": ("environment", None),
}


def category(u):
    oid = u.get("object_id") or ""
    ab = u.get("appearance_authority") or {}
    if oid.startswith("object:pickup."):
        return "pickup"
    if oid.startswith("object:boss.") or (u.get("group_label") or "").startswith("Round "):
        return "boss"
    if oid in UNJOINED_NOTES:
        return UNJOINED_NOTES[oid][0]
    gc = ab.get("gameplay_category")
    if gc in _GAMEPLAY_CAT:
        return _GAMEPLAY_CAT[gc]
    if oid.startswith(("object:player.", "object:weapon.")):
        return "player"
    if oid.startswith(("object:hud.", "object:attract.")):
        return "presentation"
    if oid.startswith(("object:env.", "object:hazard.", "object:castle.base_")):
        return "environment"
    if oid.startswith("object:effect."):
        return "effect"
    if oid.startswith(("object:item.reward",)):
        return "reward"
    return "enemy"


def classify(u):
    """-> {category, view, disposition, superseded_by, layer, note}; view in authoring|research|layer."""
    oid = u.get("object_id") or ""
    mk = u.get("map_key") or oid
    out = {"category": category(u), "view": "research" if u.get("view") == "research" else "authoring",
           "disposition": "retained", "superseded_by": None, "note": None, "layer": None}
    if oid in LAYER_A_USAGES or mk in LAYER_A_USAGES:
        out.update(view="layer", disposition="reclassified", layer=LAYER_A_USAGES.get(oid) or LAYER_A_USAGES[mk],
                   note="PC080SN Layer-A terrain, not PC090OJ sprite artwork — authored in the Layer A tab")
    elif oid in SUPERSEDED_USAGES:
        sid, name, why = SUPERSEDED_USAGES[oid]
        out.update(view="research", disposition="superseded", superseded_by=sid, note="superseded by %s — %s" % (name, why))
    elif oid in RESEARCH_RECORDS:
        r = RESEARCH_RECORDS[oid]
        out.update(view="research", disposition=r["disposition"], note=r["note"],
                   superseded_by=None, candidate=r.get("canonical_candidate"), missing=r.get("missing"))
    elif oid in UNJOINED_NOTES and UNJOINED_NOTES[oid][1]:
        out["note"] = UNJOINED_NOTES[oid][1]
    return out


# ------------------------------------------------------------------------------------------ per-stage appearance
def usage_appearance(u, model):
    """{subround: {status, source, provisional}} for every subround — the usage's OWN eligibility:
       * census-section usages (0343/0345/0355) are eligible only in their section, with the section status;
       * other stage-specific captures (subround set) are eligible only in that subround, with the reconciled
         identity status there (an unjoined capture is shown as the stage's own capture);
       * stage-independent objects follow their identity's reconciled status in every subround;
       * ungoverned stage-independent objects (presentation without a cell, etc.) are UNRESOLVED everywhere."""
    sid = (u.get("appearance_authority") or {}).get("stable_id")
    own = u.get("subround")
    env = u.get("env0345") or u.get("env0343")
    out = {}
    secs = u.get("applicable_sections")   # PROMT-ID-0357: census palette group (artwork + effective palette) sections
    for sr in SUBROUNDS:
        if secs and sr not in secs:
            continue
        if env:
            if sr != own:
                continue
            if u.get("env0345"):
                e = u["env0345"]
                out[sr] = {"status": e["appearance_status"], "provisional": bool(e["provisional"]),
                           "source": "census section (%s)" % e["appearance_label"]}
            else:
                ap = model.appearance(sid, sr) if sid else {"status": "CONDITIONAL_PROVEN", "source": "0343 census"}
                out[sr] = {"status": ap["status"], "provisional": False, "source": ap.get("source")}
            continue
        if own and sr != own:
            continue
        if sid:
            ap = model.appearance(sid, sr)
            if ap["status"] is None:
                continue
            out[sr] = {"status": ap["status"], "provisional": bool(ap.get("provisional")), "source": ap.get("source"),
                       "manifest_status": ap.get("manifest_status")}
        elif own:
            out[sr] = {"status": "PROVEN_APPEARS" if u.get("authorable", True) else "UNRESOLVED", "provisional": False,
                       "source": "stage capture (%s)" % (u.get("scene_key") or own)}
    return out


# ------------------------------------------------------------------------------------------ source pens
def union_pens(usages, quantize=None):
    """PROMT-ID-0355 §8: every usage of one mapping key lists the UNION of the key's opaque source pens (all frames,
    facings, components of that key, every stage variant), so the selected preview frame never hides a pen the
    mapping must cover.  Applied only where the key is a real pen domain: every frame agrees on each pen's colour
    and bank.  Multi-palette scene captures whose src_index is a per-frame composite slot are left unchanged
    (reported).  Returns {map_key: {"pens": n, "added": n, "skipped": reason}}."""
    by = {}
    for u in usages:
        if u.get("layera_tiles"):
            continue
        by.setdefault(u.get("map_key") or u.get("usage_id"), []).append(u)
    report = {}
    for k, us in by.items():
        if len(us) < 2:
            continue
        # pen -> {stage: colour}; a conflict WITHIN one stage means src_index is a per-frame composite slot
        pens, conflict = {}, False
        for u in us:
            st = u.get("subround") or u.get("pal_partition") or "*"
            for c in u.get("used_colors") or []:
                sig = (str(c.get("palette")), c.get("hex"))
                e = pens.setdefault(c["src_index"], {"by_stage": {}, "pixels": 0, "stages": set()})
                prev = e["by_stage"].get(st)
                # same pen = same colour; the bank only counts when both frames record it (legacy captures do not)
                if prev is not None and (prev[0][1] != sig[1] or (prev[0][0] not in ("None", None) and sig[0] not in ("None", None) and prev[0][0] != sig[0])):
                    conflict = True
                    break
                e["by_stage"].setdefault(st, (sig, dict(c)))
                e["pixels"] += int(c.get("pixel_count") or 0)
                if u.get("subround"):
                    e["stages"].add(u["subround"])
            if conflict:
                break
        if conflict:
            report[k] = {"skipped": "per-frame composite slots (multi-palette capture): pen numbers differ per frame"}
            continue
        allp = sorted(pens)
        added = 0
        for u in us:
            mine = {c["src_index"] for c in u.get("used_colors") or []}
            if mine == set(allp):
                continue
            st = u.get("subround") or u.get("pal_partition") or "*"
            u["frame_used_colors"] = u.get("used_colors")
            have = {c["src_index"]: c for c in u.get("used_colors") or []}
            new = []
            for p in allp:
                if p in have:
                    c = dict(have[p])
                else:
                    bs = pens[p]["by_stage"]
                    c = dict((bs.get(st) or bs.get("*") or next(iter(bs.values())))[1])
                    own = next((pc for pc in (u.get("pieces") or []) if pc.get("own", True) and pc.get("census_pal")), None)
                    if own and quantize:   # census frames: the pen's colour in THIS usage's own arcade bank palette
                        rgb = list(own["census_pal"][p])
                        disp, cram, _ = quantize(rgb)
                        c.update({"arcade_rgb8": rgb, "hex": "#%02X%02X%02X" % tuple(rgb), "palette": "0x%02X" % own["bank"],
                                  "genesis_rgb8": disp, "genesis_cram": cram})
                    c["other_frames_only"] = True
                    c["pixel_count"] = 0
                    if st not in bs and "*" not in bs:
                        c["colour_from_stage"] = sorted(x for x in bs if x != "*")[0]
                c["family_pixel_count"] = pens[p]["pixels"]
                c["family_stages"] = sorted(pens[p]["stages"])
                new.append(c)
            added += len(allp) - len(mine)
            u["used_colors"] = new
            u["n_used"] = len(new)
            u["family_pen_union"] = True
        report[k] = {"pens": len(allp), "added": added}
    return report
