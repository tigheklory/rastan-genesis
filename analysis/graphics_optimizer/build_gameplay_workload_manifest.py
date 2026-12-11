#!/usr/bin/env python3
"""PROMT-ID-0158 — build the SUCCESSOR PC090OJ gameplay-workload manifest (schema v2).

Ancestry
--------
This successor incorporates the PROMT-ID-0157 (Cody) audit corrections on top of the historical
PROMT-ID-0154 appearance manifest. The 0154 file is HISTORICAL EVIDENCE and is **never** modified
(its SHA must stay reproducible); this generator only READS it and emits a new, separate file:

    analysis/graphics_optimizer/pc090oj_subround_appearance_manifest.json   (0154, read-only input)
    docs/design/rastan_actor_graphics_manifest.json                         (graphics/source input)
        -> analysis/graphics_optimizer/pc090oj_gameplay_workload_manifest.json  (v2 output)

What the successor adds/corrects (every item is source-grounded or marked unresolved):
  * expands the census with the active marker-chain products the 57-object census omitted
    ($0224, $09EA, $00F4, R6 $0179) using the actor manifest's source-authoritative
    phase2_marker_round_membership (authority H14 + handler 0x44082 + schedule 0x4A02A);
  * splits base $0179 into the R1 destroyable cave-entrance block vs the R6 marker materialization
    (shared graphics resource, distinct gameplay identity) — PALTOOL-009;
  * retains the remaining handler-product bases ($0DAB/$01FC/$0235/$0236/$0266/$0546/$05E9/$09F6)
    as INCLUDED_UNRESOLVED technical identities rather than dropping them — PALTOOL-010/011;
  * returns the R1-S2 falling-water stream and the R1-S2 floor/ceiling spike visuals to
    SOURCE_UNRESOLVED (hardware/base not source-closed) — PALTOOL-005/006;
  * records the R1-S2 fire and standing-water pool as the PC080SN Plane-A identities they actually
    are (EXCLUDED_NOT_PC090OJ), disjoint from the PC090OJ $0224 marker actor — PALTOOL-007;
  * quarantines the family-8 ($0241) R1-S2 "Rope Climber" membership (0154 already proves R1-S2
    PROVEN_ABSENT; the rope pose remains an unresolved visual question) — PALTOOL-003/004;
  * narrows reward kinds 08/09/17 from global PROVEN_ABSENT to
    NO_SCHEDULE_OCCURRENCE_CONSTRUCTORS_UNRESOLVED (schedule absence != all-constructor absence)
    and tags every reward PROVEN_ABSENT cell with absence_basis=SCHEDULE_ONLY — PALTOOL-028;
  * carries the 0154 Test-2.0 line + Build-0573 values only as HISTORICAL SNAPSHOTS; the live tool
    derives the current authored line and current production consumption at request time —
    PALTOOL-014/027.

No arcade semantic decision is invented here. Where source does not close an identity, the cell is
UNRESOLVED / the census class is SOURCE_UNRESOLVED, and the tool must treat it as a blocking
unresolved constraint (never as absence, never as a safe/free line).
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))

SRC_0154 = os.path.join(ROOT, "analysis/graphics_optimizer/pc090oj_subround_appearance_manifest.json")
SRC_GFX = os.path.join(ROOT, "docs/design/rastan_actor_graphics_manifest.json")
SRC_0157_REPORT = os.path.join(
    ROOT, "docs/design/Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0157_"
          "palette_composer_bestiary_post0156_full_audit.md")
SRC_0157_JSON = os.path.join(ROOT, "analysis/graphics_optimizer/palette_composer_post0156_defects.json")
OUT = os.path.join(ROOT, "analysis/graphics_optimizer/pc090oj_gameplay_workload_manifest.json")

SCHEMA = "pc090oj-gameplay-workload/v2"
SUBROUNDS = ["R1-S1", "R1-S2", "R1-S3", "R2-S1", "R2-S2", "R2-S3",
             "R3-S1", "R3-S2", "R3-S3", "R4-S1", "R4-S2", "R4-S3",
             "R5-S1", "R5-S2", "R5-S3", "R6-S1", "R6-S2", "R6-S3"]

# appearance cell statuses (the four 0154 statuses + the narrowed reward status)
PROVEN_APPEARS = "PROVEN_APPEARS"
CONDITIONAL_PROVEN = "CONDITIONAL_PROVEN"
PROVEN_ABSENT = "PROVEN_ABSENT"
UNRESOLVED = "UNRESOLVED"
NO_SCHEDULE = "NO_SCHEDULE_OCCURRENCE_CONSTRUCTORS_UNRESOLVED"
STATUS_VOCAB = [PROVEN_APPEARS, CONDITIONAL_PROVEN, PROVEN_ABSENT, UNRESOLVED, NO_SCHEDULE]
PRESENT_FOR_AUTHORING = [PROVEN_APPEARS, CONDITIONAL_PROVEN, UNRESOLVED, NO_SCHEDULE]

CENSUS_CLASS_VOCAB = {
    "INCLUDED_PROVEN": "PC090OJ workload identity with >=1 proven/conditional subround cell.",
    "INCLUDED_UNRESOLVED": "PC090OJ workload identity that is source-known but whose subround "
                           "legality is not yet closed (retained, never dropped).",
    "EXCLUDED_PRESENTATION": "Presentation-only sprite family (HUD / attract); not gameplay workload.",
    "EXCLUDED_NOT_PC090OJ": "Real gameplay element but not a PC090OJ sprite (PC080SN Plane-A tiles).",
    "MERGED_SHARED_RESOURCE": "Folded into another identity that owns the shared graphics resource.",
    "SOURCE_UNRESOLVED": "Observed (often visually) but hardware domain / base / constructor not "
                         "source-closed; blocks safe allocation until proven.",
}
HARDWARE_DOMAINS = ["PC090OJ", "PC080SN", "UNRESOLVED"]


def sha256(path):
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except OSError:
        return None


def appearance(default=UNRESOLVED, present=None, absent=None, evidence=None,
               record_role="SPAWN_OR_SCHEDULE_EVIDENCE", absence_basis=None):
    """Build an 18-subround appearance dict. `present`={sr:status}, `absent`=[sr,...]."""
    present = present or {}
    absent = set(absent or [])
    out = {}
    for sr in SUBROUNDS:
        if sr in present:
            st = present[sr]
        elif sr in absent:
            st = PROVEN_ABSENT
        else:
            st = default
        cell = {"status": st, "records": [], "record_role": record_role,
                "evidence": list(evidence or [])}
        if st == PROVEN_ABSENT and absence_basis:
            cell["absence_basis"] = absence_basis
        out[sr] = cell
    return out


def load():
    m0154 = json.load(open(SRC_0154))
    gfx = json.load(open(SRC_GFX))
    return m0154, gfx


def carry_0154(m0154, gfx):
    """Carry every 0154 object forward into the v2 fact model (one record per identity)."""
    base_graphics = {}
    for a in gfx.get("actors", []):
        base_graphics.setdefault(str(a.get("base_graphics")), []).append(
            {"technical_id": a.get("technical_id"), "semantic_name": a.get("semantic_name"),
             "render": a.get("render"), "frame_status": a.get("frame_status"),
             "palette_status": a.get("palette_status")})
    out = []
    for o in m0154["objects"]:
        sid = o["stable_id"]
        cg = o.get("current_genesis") or {}
        appr = {}
        has_proven = False
        for sr in SUBROUNDS:
            cell = dict(o["appearance"].get(sr, {"status": UNRESOLVED, "records": [], "evidence": []}))
            cell.setdefault("record_role", "SPAWN_OR_SCHEDULE_EVIDENCE")
            st = cell.get("status", UNRESOLVED)
            # PALTOOL-028: rewards 08/09/17 -> narrow global PROVEN_ABSENT to schedule-only unresolved.
            if o.get("category") == "GAMEPLAY_REWARD" and sid in (
                    "reward.kind08", "reward.kind09", "reward.kind17") and st == PROVEN_ABSENT:
                cell["status"] = NO_SCHEDULE
                cell["evidence"] = list(cell.get("evidence") or []) + [
                    "PALTOOL-028: no schedule (+$36) occurrence found; non-schedule grant paths "
                    "unresolved — schedule absence is not all-constructor absence."]
                st = NO_SCHEDULE
            # PALTOOL-028: narrow every reward PROVEN_ABSENT to schedule-only basis.
            elif o.get("category") == "GAMEPLAY_REWARD" and st == PROVEN_ABSENT:
                cell["absence_basis"] = "SCHEDULE_ONLY"
            if st in (PROVEN_APPEARS, CONDITIONAL_PROVEN):
                has_proven = True
            appr[sr] = cell
        census = "INCLUDED_PROVEN" if has_proven else "INCLUDED_UNRESOLVED"
        bg = (o.get("graphics") or {}).get("base")
        rec = {
            "stable_id": sid,
            "canonical_name": o.get("canonical_name"),
            "gameplay_category": o.get("category"),
            "census_class": census,
            "hardware_domain": "PC090OJ",
            "hardware_domain_provenance": "0154 PC090OJ actor/compositor identity",
            "arcade_identity": o.get("arcade_identity"),
            "graphics_resource": {
                "id": "gfx:%s" % bg, "base": bg,
                "actor_manifest_entries": base_graphics.get(str(bg), []),
                "provenance": "PC090OJ decode + actor graphics manifest (base_graphics=%s)" % bg,
                "shared_with": [],
            },
            "human_alias": None,
            "aliases": list(o.get("aliases") or []),
            "palette_source": o.get("palette_source"),
            "spawn_source": o.get("spawn_source"),
            "appearance": appr,
            "visibility_lifetime": "LIFETIME_UNRESOLVED",
            "current_genesis_usage_id": cg.get("usage_id"),
            "test2_authored_snapshot": {
                "line": cg.get("line"),
                "mapping_present": cg.get("mapping_present_in_test_2_0"),
                "usage_id": cg.get("usage_id"),
                "provenance": "HISTORICAL 0154 SNAPSHOT — live tool derives the current authored line",
            },
            "build_0573_snapshot": {
                "value": cg.get("build_0573_consumption"),
                "provenance": "HISTORICAL 0154 SNAPSHOT — live tool derives current consumption",
            },
            "legacy_metadata": {
                "current_metadata": o.get("current_metadata"),
                "authority": "NOT_GAMEPLAY_APPEARANCE_AUTHORITY",
            },
            "supersedes": ["0154:%s" % sid],
            "notes": [],
        }
        # Blue Crystal human alias on reward Kind 01 (Tighe visual; NOT technical identity / legality).
        if sid == "reward.kind01":
            rec["human_alias"] = {"alias": "Blue Crystal",
                                  "provenance": "TIGHE_VISUAL_IDENTIFICATION",
                                  "technical_id": "reward.kind01",
                                  "note": "Human visual label only; does NOT add R1-S2 legality."}
        # family-8 ($0241) R1-S2 quarantine (0154 already proves R1-S2 PROVEN_ABSENT).
        if sid == "enemy.field.family8":
            rec["legacy_usage_quarantined"] = True
            rec["legacy_usage_id"] = "object:castle.rope_climber.family8.r1"
            rec["notes"].append(
                "PALTOOL-003/004: the live 'Rope Climber' R1-S2 row is a QUARANTINED legacy/migration "
                "key, NOT a proven R1-S2 member. 0154 proves family-8 PROVEN_ABSENT in R1-S2 (schedule "
                "places $0241 in R1 records 6-7, not castle records 16-21). The rope-climbing pose is "
                "an unresolved visual question inside the legal family-2/state domain; do not assign a "
                "technical family to it until source closes it.")
            rec["visual_pose_question"] = {
                "observation": "rope-climbing pose (Tighe visual)",
                "resolution": "UNRESOLVED within legal family-2/state domain",
                "provenance": "TIGHE_VISUAL_IDENTIFICATION"}
        out.append(rec)
    return out, base_graphics


def added_identities(base_graphics, membership):
    """Source-grounded census additions, splits, and unresolved candidates (PALTOOL-005..011)."""
    def gfx(base, prov):
        return {"id": "gfx:%s" % base, "base": base,
                "actor_manifest_entries": base_graphics.get(str(base), []),
                "provenance": prov, "shared_with": []}

    def marker_cells(member_rounds, conditional=None):
        """Marker actor: PROVEN_ABSENT in non-member rounds (authoritative round membership),
        UNRESOLVED within member rounds, CONDITIONAL_PROVEN where 0157 pinned a subround."""
        conditional = conditional or {}
        present, absent = {}, []
        for sr in SUBROUNDS:
            rnd = int(sr.split("-")[0][1:])
            if sr in conditional:
                present[sr] = CONDITIONAL_PROVEN
            elif rnd in member_rounds:
                present[sr] = UNRESOLVED
            else:
                absent.append(sr)
        return present, absent

    items = []

    # --- $0224 PC090OJ marker-chain pit-flame-type actor (R2/R4); PROVEN_ABSENT in R1 -------------
    p, a = marker_cells({2, 4}, conditional={"R2-S2": CONDITIONAL_PROVEN, "R4-S2": CONDITIONAL_PROVEN})
    items.append({
        "stable_id": "marker.0x0224", "canonical_name": "Marker actor base $0224 (pit-flame-type)",
        "gameplay_category": "MARKER_ACTOR", "census_class": "INCLUDED_PROVEN",
        "hardware_domain": "PC090OJ",
        "hardware_domain_provenance": "actor manifest materialized_0x0224 (PC090OJ marker chain)",
        "arcade_identity": {"base": "0x0224", "record_type": "marker-chain"},
        "graphics_resource": gfx("0x0224", "actor manifest materialized_0x0224 render spec"),
        "human_alias": None, "aliases": [],
        "palette_source": "marker-chain / compositor (exact path pending)",
        "spawn_source": "H14 marker chain (+0x1E); schedule 0x4A02A; handler 0x44082",
        "appearance": appearance(present=p, absent=a, evidence=[
            "phase2_marker_round_membership: rounds {2,4}",
            "excluded_bases_r1 proves $0224 cannot materialize in R1 (marker chain + field schedule)",
            "PALTOOL-007: NOT the R1-S2 Plane-A fire ($093A-$0949 is PC080SN)"]),
        "visibility_lifetime": "LIFETIME_UNRESOLVED",
        "current_genesis_usage_id": None,
        "test2_authored_snapshot": {"line": None, "mapping_present": False, "usage_id": None,
                                    "provenance": "no live mapping"},
        "build_0573_snapshot": {"value": "NOT_PROVEN_BY_CURRENT_GENERATOR",
                                "provenance": "no live generator key"},
        "legacy_metadata": {"authority": "NOT_GAMEPLAY_APPEARANCE_AUTHORITY"},
        "supersedes": [], "notes": [
            "PALTOOL-008: active marker product omitted from the 0154 57-object census.",
            "PALTOOL-007: disjoint from the R1-S2 PC080SN fire; exact frame/timer/collision/palette pending."],
    })

    # --- $09EA PC090OJ spike/marker-chain actor (R5); PROVEN_ABSENT in R1 ------------------------
    p, a = marker_cells({5}, conditional={"R5-S2": CONDITIONAL_PROVEN})
    items.append({
        "stable_id": "marker.0x09EA", "canonical_name": "Marker actor base $09EA (spike/marker-chain)",
        "gameplay_category": "MARKER_ACTOR", "census_class": "INCLUDED_PROVEN",
        "hardware_domain": "PC090OJ",
        "hardware_domain_provenance": "actor manifest materialized_0x09EA (marker-chain transform)",
        "arcade_identity": {"base": "0x09EA", "record_type": "marker-chain / rec-type $1B"},
        "graphics_resource": gfx("0x09EA", "actor manifest materialized_0x09EA render spec"),
        "human_alias": None, "aliases": [],
        "palette_source": "per-round $09EA instance (0x3BA88->0x4FD02)",
        "spawn_source": "marker chain 0x43840 (state 0x15)/0x40EDE (state 0x20); rec-type $1B template",
        "appearance": appearance(present=p, absent=a, evidence=[
            "phase2_marker_round_membership: round {5}; 0157 pins R5-S2",
            "R1 marker chain materializes only the 'M' burst (0x44082 round1_note) — $09EA NOT R1",
            "PALTOOL-005: rec-type $1B is a round-agnostic projectile class, not proof of R1-S2 traps"]),
        "visibility_lifetime": "LIFETIME_UNRESOLVED",
        "current_genesis_usage_id": None,
        "test2_authored_snapshot": {"line": None, "mapping_present": False, "usage_id": None,
                                    "provenance": "no live mapping"},
        "build_0573_snapshot": {"value": "NOT_PROVEN_BY_CURRENT_GENERATOR", "provenance": "n/a"},
        "legacy_metadata": {"authority": "NOT_GAMEPLAY_APPEARANCE_AUTHORITY"},
        "supersedes": [], "notes": [
            "PALTOOL-005/008: $09EA is proven in R5, NOT in R1-S2; the R1-S2 spike visuals are a "
            "separate SOURCE_UNRESOLVED candidate and must not be identified as $09EA."],
    })

    # --- $00F4 PC090OJ marker actor (R4/R5/R6); PROVEN_ABSENT in R1/R2/R3 ------------------------
    p, a = marker_cells({4, 5, 6})
    items.append({
        "stable_id": "marker.0x00F4", "canonical_name": "Marker actor base $00F4 (state $1E chain)",
        "gameplay_category": "MARKER_ACTOR", "census_class": "INCLUDED_UNRESOLVED",
        "hardware_domain": "PC090OJ",
        "hardware_domain_provenance": "actor manifest materialized_0x00F4 (state 0x1E chain)",
        "arcade_identity": {"base": "0x00F4", "record_type": "marker-chain state $1E"},
        "graphics_resource": gfx("0x00F4", "actor manifest materialized_0x00F4 render spec"),
        "human_alias": None, "aliases": [],
        "palette_source": "marker-chain / compositor (pending)",
        "spawn_source": "H14 marker chain; schedule 0x4A02A; handler 0x44082",
        "appearance": appearance(present=p, absent=a, evidence=[
            "phase2_marker_round_membership: rounds {4,5,6}",
            "excluded_bases_r1 proves $00F4 absent from R1 creation paths"]),
        "visibility_lifetime": "LIFETIME_UNRESOLVED",
        "current_genesis_usage_id": None,
        "test2_authored_snapshot": {"line": None, "mapping_present": False, "usage_id": None,
                                    "provenance": "no live mapping"},
        "build_0573_snapshot": {"value": "NOT_PROVEN_BY_CURRENT_GENERATOR", "provenance": "n/a"},
        "legacy_metadata": {"authority": "NOT_GAMEPLAY_APPEARANCE_AUTHORITY"},
        "supersedes": [], "notes": ["PALTOOL-008: active marker product omitted from the 0154 census."],
    })

    # --- $0179 split: R1 cave-entrance block vs R6 marker materialization (shared graphics) ------
    cave_res = gfx("0x0179", "actor manifest hazard_r1_cave_block_0x0179 render spec")
    cave_res["shared_with"] = ["marker.0x0179.r6"]
    p = {"R1-S1": CONDITIONAL_PROVEN, "R1-S2": UNRESOLVED, "R1-S3": UNRESOLVED}
    a = [sr for sr in SUBROUNDS if sr[:2] != "R1"]
    items.append({
        "stable_id": "env.cave_block.r1", "canonical_name": "Destroyable cave-entrance block (R1)",
        "gameplay_category": "DESTRUCTIBLE", "census_class": "INCLUDED_PROVEN",
        "hardware_domain": "PC090OJ",
        "hardware_domain_provenance": "actor manifest hazard_r1_cave_block_0x0179 (compositor VM)",
        "arcade_identity": {"base": "0x0179", "record_type": "R1 destructible (control 0xC)"},
        "graphics_resource": cave_res, "human_alias": None, "aliases": [],
        "palette_source": "arcade R1 pool-35 palette (bank 0x3C)",
        "spawn_source": "R1 cave-entrance object (control 0xC -> line 0xC)",
        "appearance": appearance(present=p, absent=a, evidence=[
            "PALTOOL-009: shares graphics base $0179 with the R6 marker materialization but is a "
            "DISTINCT gameplay identity (R1 destructible block, different constructor/behavior)."]),
        "visibility_lifetime": "LIFETIME_UNRESOLVED",
        "current_genesis_usage_id": "usage:cave_block:bank0x3C",
        "test2_authored_snapshot": {"line": None, "mapping_present": None, "usage_id": "usage:cave_block:bank0x3C",
                                    "provenance": "live join by usage_id"},
        "build_0573_snapshot": {"value": "UNRESOLVED", "provenance": "derive live"},
        "legacy_metadata": {"authority": "NOT_GAMEPLAY_APPEARANCE_AUTHORITY"},
        "supersedes": [], "notes": ["PALTOOL-009: $0179 split (R1 cave block vs R6 marker)."],
    })
    r6_res = gfx("0x0179", "actor manifest materialized_0x0179 render spec")
    r6_res["shared_with"] = ["env.cave_block.r1"]
    p, a = marker_cells({6}, conditional={"R6-S2": CONDITIONAL_PROVEN})
    items.append({
        "stable_id": "marker.0x0179.r6", "canonical_name": "Marker materialization base $0179 (R6, state $15)",
        "gameplay_category": "MARKER_ACTOR", "census_class": "INCLUDED_PROVEN",
        "hardware_domain": "PC090OJ",
        "hardware_domain_provenance": "actor manifest materialized_0x0179 (state 0x15)",
        "arcade_identity": {"base": "0x0179", "record_type": "marker materialization state $15"},
        "graphics_resource": r6_res, "human_alias": None, "aliases": [],
        "palette_source": "marker-chain / compositor (pending)",
        "spawn_source": "H14 marker chain; round 6 membership",
        "appearance": appearance(present=p, absent=a, evidence=[
            "phase2_marker_round_membership: round {6}; 0157 pins R6-S2",
            "PALTOOL-009: distinct gameplay identity from the R1 cave block (shared graphics only)."]),
        "visibility_lifetime": "LIFETIME_UNRESOLVED",
        "current_genesis_usage_id": None,
        "test2_authored_snapshot": {"line": None, "mapping_present": False, "usage_id": None, "provenance": "n/a"},
        "build_0573_snapshot": {"value": "NOT_PROVEN_BY_CURRENT_GENERATOR", "provenance": "n/a"},
        "legacy_metadata": {"authority": "NOT_GAMEPLAY_APPEARANCE_AUTHORITY"},
        "supersedes": [], "notes": ["PALTOOL-008/009."],
    })

    # --- remaining handler-product bases: source-known, legality unresolved (PALTOOL-010/011) -----
    other_markers = [
        ("marker.0x0DAB", "0x0DAB", "Materialized base $0DAB (state $20 chain; torch program $74)",
         "actor manifest materialized_0x0DAB; Bestiary identifies program $74 as the torch"),
        ("marker.0x01FC", "0x01FC", "Materialized base $01FC", "actor manifest materialized_0x01FC"),
        ("marker.0x0235", "0x0235", "Materialized base $0235", "actor manifest materialized_0x0235"),
        ("marker.0x0236", "0x0236", "Materialized base $0236", "actor manifest materialized_0x0236"),
        ("marker.0x0266", "0x0266", "Materialized base $0266", "actor manifest materialized_0x0266"),
        ("marker.0x0546", "0x0546", "Materialized base $0546", "actor manifest materialized_0x0546"),
        ("marker.0x05E9", "0x05E9", "Materialized base $05E9", "actor manifest materialized_0x05E9"),
        ("marker.0x09F6", "0x09F6", "Materialized base $09F6", "actor manifest materialized_0x09F6"),
    ]
    for sid, base, name, prov in other_markers:
        items.append({
            "stable_id": sid, "canonical_name": name, "gameplay_category": "MARKER_ACTOR",
            "census_class": "INCLUDED_UNRESOLVED", "hardware_domain": "PC090OJ",
            "hardware_domain_provenance": prov,
            "arcade_identity": {"base": base, "record_type": "marker-chain"},
            "graphics_resource": gfx(base, prov), "human_alias": None, "aliases": [],
            "palette_source": "pending", "spawn_source": "H14 marker chain (legality unresolved)",
            # R1 phase-2 materializes ONLY the 'M' burst (actor manifest round1_note / handler 0x44082);
            # these bases are therefore PROVEN_ABSENT in R1, UNRESOLVED in R2-R6 (no round membership yet).
            "appearance": appearance(default=UNRESOLVED,
                                     absent=["R1-S1", "R1-S2", "R1-S3"], evidence=[
                "PALTOOL-010/011: source-known renderable base; R2-R6 subround legality unresolved "
                "(retained as an unresolved technical identity, never dropped). R1 absent: round-1 "
                "phase-2 marker chain materializes only the 'M' burst (round1_note / 0x44082)."]),
            "visibility_lifetime": "LIFETIME_UNRESOLVED", "current_genesis_usage_id": None,
            "test2_authored_snapshot": {"line": None, "mapping_present": False, "usage_id": None, "provenance": "n/a"},
            "build_0573_snapshot": {"value": "NOT_PROVEN_BY_CURRENT_GENERATOR", "provenance": "n/a"},
            "legacy_metadata": {"authority": "NOT_GAMEPLAY_APPEARANCE_AUTHORITY"},
            "supersedes": [], "notes": ["PALTOOL-010/011."],
        })

    # --- R1-S2 PC080SN Plane-A environmental identities (disjoint from PC090OJ $0224) ------------
    items.append({
        "stable_id": "env.fire.r1s2", "canonical_name": "R1-S2 fire (PC080SN Plane-A)",
        "gameplay_category": "ENVIRONMENT", "census_class": "EXCLUDED_NOT_PC090OJ",
        "hardware_domain": "PC080SN",
        "hardware_domain_provenance": "PC080SN Plane-A tiles $093A-$0949, bank $014, mode-8 palette anim",
        "arcade_identity": {"base": None, "record_type": "PC080SN Plane-A tiles"},
        "graphics_resource": {"id": "gfx:plane:0x014", "base": None,
                              "actor_manifest_entries": [], "shared_with": [],
                              "provenance": "PC080SN pc080sn.bin tiles $093A-$0949 bank 0x014"},
        "human_alias": {"alias": "Fire / pit flame", "provenance": "TIGHE_VISUAL_IDENTIFICATION",
                        "technical_id": "env.fire.r1s2"},
        "aliases": [], "palette_source": "mode-8 palette cycle (table $59B1A, CRAM line 0x14)",
        "spawn_source": "Plane-A tilemap (record 20)",
        "appearance": appearance(present={"R1-S2": PROVEN_APPEARS},
                                 absent=[sr for sr in SUBROUNDS if sr != "R1-S2"], evidence=[
            "PALTOOL-007: this is the R1-S2 Layer-A fire, NOT the PC090OJ $0224 marker actor."]),
        "visibility_lifetime": "LIFETIME_UNRESOLVED",
        "current_genesis_usage_id": "usage:hazard_pit_flame:layera",
        "test2_authored_snapshot": {"line": None, "mapping_present": None,
                                    "usage_id": "object:hazard.layera.pit_flame", "provenance": "live join"},
        "build_0573_snapshot": {"value": "PC080SN package path", "provenance": "derive live"},
        "legacy_metadata": {"authority": "NOT_GAMEPLAY_APPEARANCE_AUTHORITY"},
        "supersedes": [], "notes": ["PALTOOL-007: PC080SN Plane-A, disjoint hardware/subround from $0224."],
    })
    items.append({
        "stable_id": "env.water_pool.r1s2", "canonical_name": "R1-S2 standing water pool (PC080SN Plane-A)",
        "gameplay_category": "ENVIRONMENT", "census_class": "EXCLUDED_NOT_PC090OJ",
        "hardware_domain": "PC080SN",
        "hardware_domain_provenance": "PC080SN Plane-A tiles bank $01F, mode-9 palette domain",
        "arcade_identity": {"base": None, "record_type": "PC080SN Plane-A tiles"},
        "graphics_resource": {"id": "gfx:plane:0x01F", "base": None,
                              "actor_manifest_entries": [], "shared_with": [],
                              "provenance": "PC080SN pc080sn.bin tiles bank 0x01F (pool $24BB-$24CA)"},
        "human_alias": {"alias": "Standing water pool", "provenance": "TIGHE_VISUAL_IDENTIFICATION",
                        "technical_id": "env.water_pool.r1s2"},
        "aliases": [], "palette_source": "mode-9 palette cycle (table $59B7A)",
        "spawn_source": "Plane-A tilemap (record 20)",
        "appearance": appearance(present={"R1-S2": PROVEN_APPEARS},
                                 absent=[sr for sr in SUBROUNDS if sr != "R1-S2"], evidence=[
            "PALTOOL-006: the PROVEN standing pool (PC080SN); kept DISTINCT from the unresolved "
            "falling-water stream candidate."]),
        "visibility_lifetime": "LIFETIME_UNRESOLVED",
        "current_genesis_usage_id": "usage:hazard_water_pit:layera",
        "test2_authored_snapshot": {"line": None, "mapping_present": None,
                                    "usage_id": "object:hazard.layera.water_pit", "provenance": "live join"},
        "build_0573_snapshot": {"value": "PC080SN package path", "provenance": "derive live"},
        "legacy_metadata": {"authority": "NOT_GAMEPLAY_APPEARANCE_AUTHORITY"},
        "supersedes": [], "notes": ["PALTOOL-006: standing pool is PC080SN Plane-A."],
    })

    # --- R1-S2 SOURCE_UNRESOLVED candidates (falling water + spike visuals) ----------------------
    items.append({
        "stable_id": "env.falling_water.r1s2", "canonical_name": "R1-S2 falling-water stream (UNRESOLVED)",
        "gameplay_category": "ENVIRONMENT", "census_class": "SOURCE_UNRESOLVED",
        "hardware_domain": "UNRESOLVED",
        "hardware_domain_provenance": "PALTOOL-006: mode-9 palette behavior proves palette animation, "
                                      "NOT sprite hardware; no closed stream base/constructor/renderer",
        "arcade_identity": {"base": None, "record_type": None},
        "graphics_resource": {"id": "gfx:unresolved:falling_water", "base": None,
                              "actor_manifest_entries": [], "shared_with": [],
                              "provenance": "UNRESOLVED — no closed base"},
        "human_alias": {"alias": "Falling-water stream", "provenance": "TIGHE_VISUAL_IDENTIFICATION",
                        "technical_id": "env.falling_water.r1s2"},
        "aliases": [], "palette_source": "mode-9 cycle (palette only)", "spawn_source": "UNRESOLVED",
        "appearance": appearance(present={"R1-S2": UNRESOLVED}, evidence=[
            "PALTOOL-006: hardware domain, base, constructor and legal subrounds all unresolved; "
            "must NOT be counted as PC090OJ or merged into the standing pool."]),
        "visibility_lifetime": "LIFETIME_UNRESOLVED", "current_genesis_usage_id": None,
        "test2_authored_snapshot": {"line": None, "mapping_present": False, "usage_id": None, "provenance": "n/a"},
        "build_0573_snapshot": {"value": "NOT_ESTABLISHED", "provenance": "n/a"},
        "legacy_metadata": {"authority": "NOT_GAMEPLAY_APPEARANCE_AUTHORITY"},
        "supersedes": [], "notes": ["PALTOOL-006: unresolved environmental/technical candidate."],
    })
    for sid, nm in [("hazard.r1s2_trap_floor", "R1-S2 floor spike visual (UNRESOLVED identity)"),
                    ("hazard.r1s2_trap_ceiling", "R1-S2 ceiling spike / crusher visual (UNRESOLVED identity)")]:
        items.append({
            "stable_id": sid, "canonical_name": nm, "gameplay_category": "HAZARD",
            "census_class": "SOURCE_UNRESOLVED", "hardware_domain": "UNRESOLVED",
            "hardware_domain_provenance": "PALTOOL-005: human visual similarity + available compositor "
                                          "frames are not a source creation path; producer/base unresolved",
            "arcade_identity": {"base": None, "record_type": None},
            "graphics_resource": {"id": "gfx:unresolved:%s" % sid, "base": None,
                                  "actor_manifest_entries": [], "shared_with": [],
                                  "provenance": "UNRESOLVED — not $09EA in R1-S2"},
            "human_alias": {"alias": nm.split(" visual")[0], "provenance": "TIGHE_VISUAL_IDENTIFICATION",
                            "technical_id": sid},
            "aliases": [], "palette_source": "UNRESOLVED", "spawn_source": "UNRESOLVED",
            "appearance": appearance(present={"R1-S2": UNRESOLVED}, evidence=[
                "PALTOOL-005: returned to unresolved; NOT identified as PC090OJ $09EA in R1-S2 until "
                "its actual producer/base is proven."]),
            "visibility_lifetime": "LIFETIME_UNRESOLVED", "current_genesis_usage_id": None,
            "test2_authored_snapshot": {"line": None, "mapping_present": False, "usage_id": None, "provenance": "n/a"},
            "build_0573_snapshot": {"value": "NOT_ESTABLISHED", "provenance": "n/a"},
            "legacy_metadata": {"authority": "NOT_GAMEPLAY_APPEARANCE_AUTHORITY"},
            "supersedes": [], "notes": ["PALTOOL-005: unresolved R1-S2 trap identity."],
        })

    # --- presentation-only sprite families (HUD / attract): EXCLUDED_PRESENTATION ----------------
    for sid, nm, uid in [
            ("presentation.attract_game_over", "Attract GAME OVER (presentation)", "object:attract.game_over"),
            ("presentation.hud_p1_label", "Gameplay P1 / 1UP label (presentation)", "object:hud.p1_label"),
            ("presentation.hud_score_digits", "Gameplay SCORE digits (presentation)", "object:hud.score_digits")]:
        items.append({
            "stable_id": sid, "canonical_name": nm, "gameplay_category": "PRESENTATION",
            "census_class": "EXCLUDED_PRESENTATION", "hardware_domain": "PC090OJ",
            "hardware_domain_provenance": "PC090OJ presentation sprite family (HUD/attract)",
            "arcade_identity": {"base": None, "record_type": "presentation"},
            "graphics_resource": {"id": "gfx:presentation:%s" % sid, "base": None,
                                  "actor_manifest_entries": [], "shared_with": [],
                                  "provenance": "Composer HUD/attract raw pattern row"},
            "human_alias": None, "aliases": [], "palette_source": "round-1 nibble-0 pool",
            "spawn_source": "HUD / attract (not gameplay schedule)",
            "appearance": appearance(default=UNRESOLVED, evidence=[
                "EXCLUDED_PRESENTATION: HUD/attract family, not a gameplay-schedule workload identity; "
                "retained for occupancy (it still consumes a palette line)."]),
            "visibility_lifetime": "PRESENTATION", "current_genesis_usage_id": uid,
            "test2_authored_snapshot": {"line": None, "mapping_present": None, "usage_id": uid, "provenance": "live join"},
            "build_0573_snapshot": {"value": "UNRESOLVED", "provenance": "derive live"},
            "legacy_metadata": {"authority": "NOT_GAMEPLAY_APPEARANCE_AUTHORITY"},
            "supersedes": [], "notes": ["PALTOOL-015: presentation consumer included in occupancy."],
        })
    return items


def reconcile_creation_routes(objects):
    """Attach proven route discoveries to the existing workload identities."""
    sys.path.insert(0, os.path.join(ROOT, "tools/analysis"))
    sys.path.insert(0, os.path.join(ROOT, "tools/graphics_optimizer"))
    from enumerate_arcade_actor_routes import enumerate_routes, template, TEMPLATE_START
    from compositor_vm import ActorRenderState, decode_tile, visible_pieces

    by_id = {row["stable_id"]: row for row in objects}

    def qualify(row, subround, records, source):
        row["census_class"] = "INCLUDED_PROVEN"
        row["appearance"][subround] = {
            "status": CONDITIONAL_PROVEN, "records": records,
            "record_role": "SPAWN_OR_SCHEDULE_EVIDENCE", "evidence": [source],
        }

    def new(stable_id, name, base, record_type, source):
        row = {
            "stable_id": stable_id, "canonical_name": name, "aliases": [],
            "gameplay_category": "SCRIPTED_ACTOR", "census_class": "INCLUDED_UNRESOLVED",
            "hardware_domain": "PC090OJ", "hardware_domain_provenance": source,
            "arcade_identity": {"base": f"0x{base:04X}", "record_type": record_type},
            "graphics_resource": {"id": f"gfx:0x{base:04X}", "base": f"0x{base:04X}",
                                  "actor_manifest_entries": [], "shared_with": [],
                                  "provenance": source + " with frame or template evidence in the route audit."},
            "spawn_source": source, "appearance": appearance(evidence=[source]),
            "current_genesis_usage_id": None, "visibility_lifetime": "LIFETIME_UNRESOLVED",
            "palette_source": "Original compositor attributes. Live variants remain under audit.",
            "unresolved_reason": "The route audit provides source evidence. The generic authoring "
                                 "workflow has no Composer usage key for this identity yet.",
        }
        objects.append(row)
        return row

    def initial_frame(base, selector, mode):
        return {
            "selector": selector, "compositor": mode, "scope": "source initial pose",
            "components": [
                dict(source_code=p.tile, x=((p.x+256)&511)-256, y=((p.y+256)&511)-256,
                     flip_x=p.hflip, flip_y=p.vflip, palette_nibble=p.palette,
                     opaque_pens=sorted({pen for row in decode_tile(p.tile) for pen in row} - {0}))
                for p in visible_pieces(ActorRenderState(base, selector, mode, facing_02=1))
            ],
        }

    def qualified_frames(row, base, mode, selectors, rounds, scope):
        row["source_preview"] = {
            "rounds": rounds, "scope": scope, "palette_kind": "arcade_field_pool",
            "frames": [initial_frame(base, selector, mode) for selector in selectors],
        }

    row = new("scripted.type1c", "Leaping fish (provisional, type $1C)", 0x0547, "0x1C",
              "$045EFC / $04B9C4 → $04BBCA → $04543E/$045CFC")
    qualify(row, "R2-S1", [33,36,37], "Live cursors $22/$25/$26 → $04BBCA shared tail.")
    qualify(row, "R5-S1", [102], "Live cursor $67, strip group ≥4 → $04BBA6/$04BBCA.")
    row["frame_evidence"] = initial_frame(0x0547, 0xBA, 1)
    row["palette_source"] = "Initial nibble $F, field bank $3F under control $0060."
    row["notes"] = ["$0422D0 selects state $13 and $04213A dispatches to $042422. "
                    "Phase +$052F and counter +$0E select $BA/$BC/$BE/$C0/$C2. "
                    "$0530 selects the motion duration for phases 0 and 2, and $0531 alternates facing. "
                    "$042494 clears the actor when the guarded +$34 range is reached."]
    qualified_frames(row, 0x0547, 1, range(0xBA, 0xC3, 2), [2, 5],
                     "Record type $1C, initial and state-$13 selector writes. "
                     "Fish poses $BA/$BC/$BE use bank $3F. $C0/$C2 use bank $30 and draw "
                     "fragmentary artwork. The exact on-screen timing of those phases is open.")

    row = new("scripted.type1d", "Rotating rock (provisional, type $1D)", 0x0D5F, "0x1D",
              "$04B9C4 → $04BA56/$04BA8E → $04543E/$045CFC")
    qualify(row, "R5-S2", [112], "Live cursor $71, strip groups 3 and 6 seed slots $0708/$06C8.")
    row["graphics_resource"]["shared_with"] = ["scripted.type0d"]
    row["notes"] = ["Both slots clear via $04092E before template load, leaving compositor 0. "
                    "$0422C2 sets state $0E, which dispatches to $0424C8 and selects movement row 9. "
                    "$0424EC retires the slot when masked X is $150–$15F. Otherwise $042698 "
                    "selects $C5–$C8/$F8–$FB. The type-$1B same-base transient uses a separate mode."]
    row["palette_source"] = "Embedded bank $3C under field control $0060."
    qualified_frames(row, 0x0D5F, 0, (*range(0xC5, 0xC9), *range(0xF8, 0xFC)), [5],
                     "Record type $1D, state-$0E pose cycle.")

    row = new("scripted.type12", "Striped flying insect (provisional, type $12)", 0x0400, "0x12",
              "$045EFC → $045B18/$04543E; Round 2 selects this type in the large-bat slot")
    qualify(row, "R2-S1", [25,29,32,34,36,37], "R2 bat-group gates in the 0154 census.")
    qualify(row, "R2-S2", [41], "R2 bat-group gate in the 0154 census.")
    row["graphics_resource"]["shared_with"] = ["enemy.field.family11"]
    row["notes"] = ["Shares a base with field family 11. Resolve the scripted motion and palette "
                    "domain separately from both serpent and large bat."]
    qualified_frames(row, 0x0400, 1, [0xB1], [2],
                     "Type $12 constructor pose. Later scripted selectors are open.")

    for eid, name, base, source in (
        ("effect.parent_linked_fire", "Parent-linked fire", 0x0D5C, "$04354E"),
        ("effect.player_fire_shots", "Fire Sword shots", 0x09D9, "$051DAE/$05164A/$05474E"),
    ):
        row = new(eid, name, base, None, source)
        qualify(row, "R3-S1", [], source + " is covered by the existing R3-S1 source audit.")
        resource = {"effect.parent_linked_fire": "hazard.r3.fire_child"}.get(eid, eid)
        row["frame_evidence"] = {"existing_audit_entity": resource}
        row["palette_source"] = "Bank $30 in the qualified R3-S1 decoded frames."

    row = new("marker.0x0D06", "Blue wave hazard (provisional, base $0D06)", 0x0D06, "marker-chain",
              "$04AF0A/$04BEB4/$04C384/$04CA20 → $046790")
    row["notes"] = ["$04145A requires an exact marker match before setting state $22/selector $29. "
                    "The $043636 same-marker path selects $25/$26 and $29–$2F. On marker loss, "
                    "R5 $73 re-arms as $0224/$67, while R6 clears the slot. "
                    "The route audit records guard and stored marker witnesses."]
    row["appearance"]["R3-S1"]["evidence"].append("0208/0213 source exclusion is route-specific.")
    for subround, records in (("R5-S2", [109,110,112]), ("R6-S2", [132,135])):
        qualify(row, subround, records, "Source-seeded hunters and matching backing markers. "
                "Live ring publication and actor survival are conditional.")
    row["frame_evidence"] = {"route_paths_ref": "#/creation_route_audit/base_0D06_paths"}
    row["palette_source"] = "Embedded bank $30 under field control $0060, including the initial $29."
    qualified_frames(row, 0x0D06, 2, (0x25,0x26,*range(0x29,0x30)), [3,5,6],
                     "State-$22 graphical resource. R3 cells are an S2 reference. "
                     "R5/R6 appearance remains conditional on original marker publication.")

    demon = by_id["enemy.flying_demon"]
    qualify(demon, "R6-S1", [116,121], "$04C6A4/$04C3BE reaches $04C440 and $04C610.")
    qualify(demon, "R6-S2", [131], "$04C6A4/$04C3BE reaches $04C4EA.")
    demon.setdefault("notes", []).append(
        "R6 caller wrapper corrects older round annotations. All three callers write spawn "
        "selector 1, choosing type $09 at $04C440/$04C4EA/$04C610.")

    for eid, frame_id, records, source in (
        ("marker.0x01FC", "hazard.r3.01fc", [49], "$0465B2 and both $4B/$57 marker matches at cursor 50"),
        ("marker.0x0224", "hazard.r3.0224", [], "$04AF1A/$04AFAE and linked pit-flame routes"),
        ("marker.0x00F4", "hazard.r3.00f4", [55], "$04B118/$041BCA swinging rope"),
        ("marker.0x09EA", "hazard.r3.09ea", [], "$041752/$041774 → $04AF1A, firepit rock creation"),
        ("enemy.large_bat", "enemy.large_bat", [], "$04AE62 scripted encounter and type-$0A publication"),
        ("enemy.small_bat", "enemy.small_bat", [], "$04AE62 scripted encounter and type-$0B publication"),
        ("scripted.type0c", "scripted.bat_leader", [], "Type $0C displays pickup art at three original selector offsets"),
    ):
        row = by_id[eid]
        qualify(row, "R3-S1", records, source)
        row["frame_evidence"] = {"R3-S1": {"existing_audit_entity": frame_id}}
    by_id["scripted.type0c"]["canonical_name"] = "Scripted weapon pickup (type $0C)"
    by_id["scripted.type0c"].setdefault("notes", []).append(
        "R3-S1 offsets 0/3/6 select Fire Sword, Axe and Hammer respectively. One linked slot "
        "with three graphical variants. The older 'bat leader' is a source audit ID.")
    by_id["marker.0x01FC"]["palette_source"] = "R3-S1 falling water uses effective bank $3F (0314 paired MAME)."

    # Reuse the structural component records. Keep them tied to the boss
    # group, with separate source graphics and independent palette authority.
    parts = []
    for record_type in range(0x18, 0x1B):
        info = template(TEMPLATE_START + (record_type-8)*8)
        pose = initial_frame(info["base"], info["initial_selector"], 2)
        parts.append(dict(record_type=record_type, base=info["base"], frame=pose))
    by_id["boss.r6.auxiliary"]["frame_evidence"] = {
        "R6-S3": {"components": parts, "reference": "analysis/actor_decompilation/boss_structural_components.tsv",
                  "palette": "Compositor nibbles only. Field palette pool is not boss colour authority."}}
    return enumerate_routes(objects)


def main():
    m0154, gfx = load()
    membership = gfx.get("phase2_marker_round_membership", {}).get("by_round", {})
    carried, base_graphics = carry_0154(m0154, gfx)
    added = added_identities(base_graphics, membership)
    objects = carried + added
    creation_audit = reconcile_creation_routes(objects)
    objects.sort(key=lambda o: o["stable_id"])

    # census tallies
    tally = {}
    for o in objects:
        tally[o["census_class"]] = tally.get(o["census_class"], 0) + 1

    doc = {
        "schema": SCHEMA,
        "prompt_id": "TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0158",
        "ancestry": {
            "supersedes_schema": "pc090oj-subround-appearance/v1",
            "parent_manifest": {
                "path": os.path.relpath(SRC_0154, ROOT),
                "sha256": sha256(SRC_0154),
                "status": "HISTORICAL — unchanged and reproducible",
            },
            "audit_report": {"path": os.path.relpath(SRC_0157_REPORT, ROOT), "sha256": sha256(SRC_0157_REPORT)},
            "audit_defects": {"path": os.path.relpath(SRC_0157_JSON, ROOT), "sha256": sha256(SRC_0157_JSON)},
            "graphics_manifest": {"path": os.path.relpath(SRC_GFX, ROOT), "sha256": sha256(SRC_GFX)},
        },
        "authority": {
            "ultimate": "ORIGINAL ARCADE PROGRAM (gameplay appearance)",
            "note": "This successor is the machine-readable gameplay-WORKLOAD authority joining the 0154 "
                    "appearance matrix with the 0157 census corrections and the actor graphics registry. "
                    "Test-2.0 authored line and Build-0573 consumption are DERIVED LIVE; the snapshots here "
                    "are historical evidence only.",
        },
        "status_vocabulary": STATUS_VOCAB,
        "present_for_authoring": PRESENT_FOR_AUTHORING,
        "census_class_vocabulary": CENSUS_CLASS_VOCAB,
        "hardware_domains": HARDWARE_DOMAINS,
        "subrounds": SUBROUNDS,
        "census_tally": tally,
        "object_count": len(objects),
        "objects": objects,
        "creation_route_audit": creation_audit,
    }
    with open(OUT, "w") as f:
        json.dump(doc, f, indent=1, sort_keys=True)
        f.write("\n")
    print("wrote %s" % os.path.relpath(OUT, ROOT))
    print("objects:", len(objects))
    print("census tally:", json.dumps(tally, sort_keys=True))
    print("sha256:", sha256(OUT))


if __name__ == "__main__":
    main()
