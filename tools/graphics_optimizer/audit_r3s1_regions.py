#!/usr/bin/env python3
"""Join saved R3-S1 viewport and sprite audits by geographical region."""
from collections import defaultdict
from functools import cache
import argparse
import json

import numpy as np

from audit_r3s1_combined import Audit, DISPLAY_X, DISPLAY_Y, FIRST, HEIGHT, LAST, WIDTH, OUT as TILES
from audit_r3s1_layer_a import ROOT, atomic_write

BASE = ROOT / "analysis/graphics_optimizer"
SPRITES = BASE / "r3s1_pc090oj_color_audit"
OUTPUT = BASE / "r3s1_regional_color_analysis/region_requirements.json"

REGIONS = [
    ("cave", "Blue-gray rocks and teal cavern", 0, 3520),
    ("green_brick", "Green masonry, fire pits, ropes and mechanical hazards", 3456, 5280),
    ("exterior", "Brown terrain, purple rock and sunset pillars", 5280, 7968),
    ("fortress", "Blue-gray fortress above brown exterior ground", 7968, 8192),
]
EDGES = [
    ("cave_to_green_brick", 3456, 3520, "Bank 1 begins at backing 52 x384. Cave banks persist until x448."),
    ("green_brick_to_exterior", 5280, 5280, "Backing 56 x160 first brown exterior terrain, bank 7."),
    ("exterior_to_fortress", 7968, 7968, "Backing 61 x288 first fortress masonry, bank 19."),
]


def read(path):
    return json.loads(path.read_text())


def write(data):
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(OUTPUT, json.dumps(data, indent=2, sort_keys=True) + "\n")


def geography():
    regions = {}
    for name, description, start, stop in REGIONS:
        regions[name] = {"description": description, "source_x_half_open": [start, stop],
                         "backing_records": list(range(FIRST + start // 512,
                                                       FIRST + (stop - 1) // 512 + 1))}
    edges = {}
    for name, start, stop, evidence in EDGES:
        edges[name] = {"source_x_boundary": [start, stop],
                       "contiguous_viewport_x_left_envelope_inclusive": [start - 319, stop - 1],
                       "evidence": evidence}
    return {"schema": "arcade_color_audit_v1", "extension": "r3s1_regional_color_requirements_v1",
            "coordinates": "Audit source-art X, zero at backing record 46, 512 pixels per record. "
                           "Half-open geographical ranges. Viewport origins include the +16 display bias. "
                           "Resident ownership maps camera columns back to source-art X independently for each seed.",
            "regions": regions, "transitions": edges}


def sunset(audit):
    progression = audit.b_prog
    by_index = progression["bank_colors"]["9"]
    assert all(len(entry["progression_rows"]) == 8 for entry in by_index)
    invariant = [e["index"] for e in by_index if len({p["rom_0rgb"] for p in e["progression_rows"]}) == 1]
    assert invariant == [0, 8]
    assert all(not e["progression_rows"] for e in progression["bank_colors"]["10"])
    return {
        "palette_timing": progression["palette_timing"],
        "bank9_progression": {"base_initialization_separate": True, "rows": 8, "words_per_row": 16,
                              "stable_indexes_across_written_rows": invariant,
                              "varying_indexes_across_written_rows": [i for i in range(16) if i not in invariant],
                              "row_cram_words_by_index": [[e["progression_rows"][r]["genesis_cram"]
                                                          for e in by_index] for r in range(8)]},
        "bank10_holds_round_3_base_during_gameplay": True,
        "reference_progression_writes": progression["phase_events_unit_step_reference"],
        "reference_background_changes_before_a_occlusion": progression["visible_bank_changes_unit_step_reference"],
        "checkpoint_seed_map": progression["checkpoint_to_seed_cursor"],
        "reversal": "$055854/$055BB6 change scroll without restoring old ring contents or rolling back bank 9.",
        "elevation": "$055B28/$055B32 copy accepted A Y to B. A viewport can expose different source pens at an unchanged bank-9 row.",
        "line2_owner": "Protected. The Layer B writer and residency continue at live 54–55 while A fully covers B. "
                       "A checkpoint request there restores seed 52, active cursor 53, and can re-expose B.",
        "opacity_proven_live_cursors": [54, 55],
        "source": "r3s1_layer_b_color_audit/progression.json",
    }

def union(groups):
    return set().union(*groups)


def summarize(entries, words):
    return {"entries": sorted(entries), "banks_and_indexes": {
        str(bank): sorted(k % 16 for k in entries if k // 16 == bank)
        for bank in sorted({k // 16 for k in entries})
    }, "genesis_cram_words": sorted(words), "genesis_color_count": len(words)}


def witness_stream(record):
    data = read(TILES / f"record_{record}.json")
    reference = f"r3s1_combined_tile_color_audit/record_{record}.json"
    for index, case in enumerate(data["cases"]):
        yield (f"{reference}#/cases/{index}", case["first_pose"], case["a"], case["b"],
               (case["mode9"], case["bank9"], None), case["counts"]["genesis_combined"])
    for category in ("combined_genesis_by_path", "mixed_b_genesis_by_path", "sample_peaks"):
        for name, witness in data[category].items():
            if "pose" not in witness:
                continue
            phase = (witness["mode9"], witness["pose"]["b_phase"], None)
            total = (len(witness["colors"]["genesis"]["combined"]) if category == "sample_peaks"
                     else witness["count"] if category == "combined_genesis_by_path" else None)
            yield (f"{reference}#/{category}/{name}", witness["pose"], witness["a_entries"],
                   witness["b_entries"], phase, total)
    mode8_path = TILES / f"mode8_record_{record}.json"
    if mode8_path.exists():
        relative = f"r3s1_combined_tile_color_audit/{mode8_path.name}"
        for index, case in enumerate(read(mode8_path)["first_pose_alternatives"]):
            phase = (case["mode9_retained"], case["bank9"], case["bank22_last_written_row"])
            yield (f"{relative}#/first_pose_alternatives/{index}", case["pose"], case["a_entries"],
                   case["b_entries"], phase, case["counts"]["genesis_combined"])


@cache
def viewport_geography(seed, frontier, scroll_x):
    # Lookup the source owner of each physical A column, including wraps.
    xs = (np.arange(WIDTH) + scroll_x + DISPLAY_X) & 511
    end = 63 + frontier
    logical = end - ((end - xs // 8) & 63)
    world = (seed - FIRST) * 512 + 8 * logical + xs % 8
    memberships = {name for name, _, start, stop in REGIONS if np.any((world >= start) & (world < stop))}
    for index, (edge, _, _, _) in enumerate(EDGES):
        if REGIONS[index][0] in memberships and REGIONS[index + 1][0] in memberships:
            memberships.add(edge)
    # Compress in screen-column order so wrapped/discontinuous footprints remain visible.
    joins = np.r_[0, np.flatnonzero(np.diff(world) != 1) + 1, world.size]
    runs = [[int(l), int(r), int(world[l])] for l, r in zip(joins[:-1], joins[1:])]
    return sorted(memberships), runs


def broad_source_bound(name, group):
    if name in {edge[0] for edge in EDGES}:
        start, stop = group["source_x_boundary"]
        # Both sides can contribute. A zero-width boundary still has two sides.
        candidates = [r for r in range(FIRST + 1, LAST + 1)
                      if (r - FIRST - 1) * 512 < start and stop < (r - FIRST + 1) * 512]
    else:
        start, stop = group["source_x_half_open"]
        candidates = [r for r in range(FIRST, LAST + 1)
                      if max(0, r - FIRST - 1) * 512 < stop and start < (r - FIRST + 1) * 512]
    maxima = {}
    for r in candidates:
        bound = read(TILES / f"record_{r}.json")["conservative_audited_sources_bound"]
        states = bound["states"]
        mode8 = TILES / f"mode8_record_{r}.json"
        if mode8.exists():
            states += read(mode8)["conservative_retained_state_bounds"]
        maxima[str(r)] = max(row["counts"]["genesis_combined"] for row in states)
    return {"scope": "Full adjacent A owners and audited B descriptor universe under one global color valuation. "
                     "Broad bounds include off-region cells and independently variable frontiers.",
            "genesis_terrain_bound_by_combined_record_label": maxima}


def backing_entries(audit, start, stop):
    return {int(k) for record, cells in audit.a_maps.items()
            for origin in [(record - FIRST) * 512]
            if origin < stop and start < origin + 512
            for k in np.unique(cells[:, max(0, start - origin):min(512, stop - origin)]) if k}


def fixed_palette_elevation(audit, poses):
    by_geometry = defaultdict(dict)
    for ref, pose in poses:
        if not isinstance(pose["b_phase"], int) or not pose["b_pixels"]:
            continue
        if pose["live_cursor"] not in (57, 58, 59, 60):
            continue
        key = (pose["b_seed_descriptor"], pose["b_publications"], pose["b_scroll"][0],
               pose["b_phase"], pose["seed_cursor"], pose["a_publications"], pose["a_scroll"][0])
        by_geometry[key].setdefault(pose["b_scroll"][1], (ref, pose))
    for (desc, frontier, bx, phase, *_), ys in sorted(by_geometry.items()):
        if len(ys) < 2:
            continue
        columns = audit.window_columns(audit.b_ring(desc, frontier), bx)
        first, last = min(ys), max(ys)
        pens = []
        for y in (first, last):
            window = columns[(np.arange(HEIGHT) + y + DISPLAY_Y) & 511]
            pens.append({int(k) for k in np.unique(window) if int(k) // 16 == 9})
        if all(pens) and pens[0] != pens[1]:
            return {"same_b_bank9_row": phase, "same_b_publications": frontier, "same_b_scroll_x": bx,
                    "before_a_occlusion": True, "witness_refs": [ys[y][0] for y in (first, last)],
                    "poses": [ys[y][1] for y in (first, last)],
                    "bank9_entries": [sorted(p) for p in pens],
                    "genesis_words": [sorted({audit.color(k, "base", phase)["genesis_cram"] for k in p})
                                      for p in pens]}
    raise AssertionError("No fixed-row elevation witness")


def analyze(result, audit):
    mode8 = read(TILES / "mode8_supplement.json")
    sprites = {r: read(SPRITES / f"record_{r}.json") for r in range(FIRST, LAST + 1)}
    sprite_pens = read(SPRITES / "palette.json")["pens"]
    sprite_word = {int(k): v["genesis_cram"] for k, v in sprite_pens.items()}
    assert all(s["maincpu_sha256"] == audit.a_data[FIRST]["maincpu_sha256"] for s in sprites.values())
    by_live = {s["schedule_live_cursor"]: r for r, s in sprites.items()}
    persistent = ("player.rastan", "weapon.sword", "weapon.axe", "weapon.hammer",
                  "weapon.fire_sword", "effect.player_fire_shots", "effect.player_hit_aux")
    travel = {}
    for name in persistent:
        entry = read(SPRITES / "entities" / f"{name}.json")
        keys = entry["used_entries_across_decoded_frames"]
        travel[name] = summarize(keys, {sprite_word[k] for k in keys})
    result["persistent_player_and_equipment"] = {
        "scope": "Player body and possible equipped weapons/effects. One weapon at a time. "
                 "Reward, temporary effect timing and non-player carry remain conditional.",
        "entities": travel,
    }

    @cache
    def tile_word(k, phase, layer):
        a, b, fire = phase
        if layer == "A" and k // 16 == mode8["bank"] and fire is not None:
            return mode8["mode8_rows"][fire]["entries"][k % 16]["genesis_cram"]
        return audit.color(k, a, b)["genesis_cram"]

    by_group = defaultdict(list)
    core_by_region = defaultdict(list)
    poses = []
    result["viewport_membership"] = {}
    global_max = 0
    for r in range(FIRST, LAST + 1):
        rows = {}
        for ref, pose, ak, bk, state, expected in witness_stream(r):
            word_a = {tile_word(k, state, "A") for k in ak}
            word_b = {tile_word(k, state, "B") for k in bk}
            total = len(word_a | word_b)
            assert expected is None or total == expected, (ref, total, expected)
            global_max = max(global_max, total)
            x = pose["a_scroll"][0]
            labels, runs = viewport_geography(pose["seed_cursor"], pose["a_publications"], x)
            live = pose["live_cursor"]
            assert labels and live in by_live
            for label in labels:
                by_group[label].append((ref, pose, ak, bk, word_a, word_b))
            if len(labels) == 1:
                core_by_region[labels[0]].append((word_a, word_b))
            rows[ref.split("#/", 1)[1] if "/mode8_" not in ref else "mode8/" + ref.split("#/", 1)[1]] = {
                "membership": labels, "source_x_runs": runs, "live_cursor": live,
                "seed_cursor": pose["seed_cursor"], "sprite_backing_workload": by_live[live],
                "state": list(state), "terrain_counts": [len(word_a), len(word_b), total],
            }
            poses.append((ref, pose))
        result["viewport_membership"][str(r)] = rows
    result["layer_b"]["fixed_row_elevation_witness"] = fixed_palette_elevation(audit, poses)
    result["maximum_saved_matched_terrain_genesis_colors"] = global_max

    for name, group in (result["regions"] | result["transitions"]).items():
        rows = by_group[name]
        assert rows, name
        live = sorted({pose["live_cursor"] for _, pose, *_ in rows})
        work = sorted({by_live[v] for v in live} | set(group.get("backing_records", [])))
        workloads = [sprites[r] for r in work]
        a_keys = union(row[2] for row in rows)
        b_keys = union(row[3] for row in rows)
        a_words = union(row[4] for row in rows)
        b_words = union(row[5] for row in rows)
        scope = group.get("source_x_half_open")
        if scope is not None:
            keys = backing_entries(audit, *scope)
            group["geographical_a_backing_base"] = summarize(keys, {audit.colors[k]["genesis_cram"] for k in keys})
        else:
            start, stop = group["source_x_boundary"]
            group["backing_records_at_boundary"] = list(range(FIRST + start // 512, FIRST + stop // 512 + 1))
        carry_key = "through_current_record_including_possible_carry"
        schedule_key = "current_triggers_and_player_only"
        carry = union(s["eligible_decoded_entry_union"][carry_key] for s in workloads)
        schedule = union(s["eligible_decoded_entry_union"][schedule_key] for s in workloads)
        combined = a_words | b_words
        carry_words = {sprite_word[k] for k in carry}
        peak = max(rows, key=lambda row: len(row[4] | row[5]))
        groups = ("field_families", "adjacent_possible_survivors", "farther_carryover_without_lifetime_proof",
                  "conditional_rewards", "scripted_trigger_candidates", "scripted_possible_survivors",
                  "effect_candidates", "unplaced_pending")
        group.update({
            "broad_source_bound": broad_source_bound(name, group),
            "saved_geographical_witness_live_cursors": live,
            "saved_geographical_witness_seed_cursors": sorted({p["seed_cursor"] for _, p, *_ in rows}),
            "matched_first_poses_and_other_saved_witnesses": len(rows),
            "matched_visible_layer_a_vocabulary": summarize(a_keys, a_words),
            "matched_visible_layer_b_vocabulary": summarize(b_keys, b_words),
            "matched_terrain_genesis_words": sorted(combined),
            "matched_terrain_vocabulary_count": len(combined),
            "matched_cross_layer_cram_equalities_any_state": sorted(union(a & b for *_, a, b in rows)),
            "matched_peak_terrain": {"reference": peak[0], "pose": peak[1],
                                     "layer_a_words": sorted(peak[4]), "layer_b_words": sorted(peak[5]),
                                     "genesis_combined_count": len(peak[4] | peak[5])},
            "matched_max_visible_b": max(len(row[5]) for row in rows),
            "workload_backing_records": work,
            "workload_actual_schedule_live_cursors": sorted({s["schedule_live_cursor"] for s in workloads}),
            "sprite_candidates": {key: sorted(union(s[key] for s in workloads)) for key in groups},
            "hazards_by_class": {key: sorted(union(s["hazards"][key] for s in workloads)) for key in
                                 ("conditional_current_neighborhood", "conditional_possible_retention", "parked_reference")},
            "sprite_current_schedule": summarize(schedule, {sprite_word[k] for k in schedule}),
            "sprite_eligible_with_carryover": summarize(carry, carry_words),
            "combined_vocabulary_with_sprite_carry_words": sorted(combined | carry_words),
            "combined_vocabulary_with_sprite_carry_count": len(combined | carry_words),
        })
        if scope is not None:
            core = core_by_region[name]
            group["single_region_witnesses"] = {
                "count": len(core), "terrain_vocabulary_count": len(union(a | b for a, b in core)),
                "peak_single_state_terrain_count": max((len(a | b) for a, b in core), default=None),
                "peak_visible_b_count": max((len(b) for _, b in core), default=None),
            }

    keys_by_region = {r: set(g["geographical_a_backing_base"]["entries"]) for r, g in result["regions"].items()}
    for name, keys in keys_by_region.items():
        other = union(k for r, k in keys_by_region.items() if r != name)
        exclusive = keys - other
        result["regions"][name]["geographically_exclusive_a_backing_entries"] = summarize(
            exclusive, {audit.colors[k]["genesis_cram"] for k in exclusive})
    qualified = defaultdict(int)
    for entity in ("hazard.r3.00f4", "hazard.r3.0266", "hazard.r3.0224"):
        for frame in read(SPRITES / "entities" / f"{entity}.json")["frames"]:
            if "visual_qualification" in frame:
                qualified[frame["visual_qualification"]] += 1
    assert dict(qualified) == {"recognizable_gameplay": 45, "visual_identity_unresolved": 33,
                               "conditional_generic_retirement": 12}
    result["constraints"] = {
        "actor_lifetimes": "r3s1_pc090oj_color_audit/hazard_lifetimes.json",
        "retained_actor_scope": "Uses original decoded workload unions, including farther candidate carry. "
                                "No lifetime exclusion follows from geography or spawn membership alone.",
        "artwork_qualification_counts": dict(qualified),
        "exclusions": ["$6D/$91 superseded before ordinary publication.",
                       "$6C travel removed starting at live 58. Generic retirement has separate bounds.",
                       "$0D06/$29 is parked/reference only in R3-S1.",
                       "Layer B completely covered by A at live 54–55 on the live ring. "
                       "Checkpoint seed 52 resumes at live 53 and can expose B."],
        "animation": {"mode9_stage1": "Bank 5/27/28/29 pens 14–15, cursor-51 arm, cursor-54 stop and retained row.",
                      "mode8_stage4": "Conditional sparse bank-22 rows with last-row retention. "
                                      "Modes 8 and 9 cannot be active together.",
                      "sprite_phases": "Use per-entity alternatives and per-slot lifecycle exclusivity. "
                                       "No common phase or occupancy was reconstructed."},
        "geographical_exclusions_scope": "Exclusive CLCS entries refer to A backing geography only. "
                                         "Identical Genesis words can occur elsewhere. Viewport transitions can expose both.",
        "statistics_scope": "Witnesses contain one matched A/B pose and applicable palette valuation. "
                            "Sprite and regional/transition vocabulary unions combine alternatives. "
                            "These are not feasible CRAM assignments or simultaneous sprite counts.",
        "unresolved_pose_scope": "Multiple paths can share one deduplicated case. Only saved representative "
                                 "poses and peaks receive geographical membership. Motion and frontier "
                                 "bounds remain in the source files, including seeds, Y and reversal.",
    }
    result["provenance"] = {
        "maincpu_sha256": audit.a_data[FIRST]["maincpu_sha256"],
        "pc080sn_sha256": audit.a_data[FIRST]["pc080sn_sha256"],
        "pc090oj_sha256": sprites[FIRST]["pc090oj_sha256"],
        "trajectory_and_source_entry_tables": [
            "r3s1_combined_tile_color_audit/palette_trajectories.json",
            "r3s1_combined_tile_color_audit/mode8_supplement.json",
            "r3s1_pc090oj_color_audit/palette.json"],
        "source_pose_schema": "viewport_membership keys are combined audit record labels plus local JSON "
                              "pointer fragments. mode8 prefix locates a supplement file. "
                              "source_x_runs store [screen_x_start, screen_x_stop_exclusive, source_art_x_start]. "
                              "state is [mode9 phase, bank9 row, last bank22 mode8 row or null].",
        "conservative_a_b_bounds": "combined audit record_N.json#/conservative_audited_sources_bound "
                                   "and mode8_record_N.json#/conservative_retained_state_bounds",
        "sprite_evidence": "r3s1_pc090oj_color_audit/record_N.json and entities/*.json",
    }



if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geography-only", action="store_true", help="write the initial checkpoint")
    args = parser.parse_args()
    result = geography()
    if args.geography_only:
        write(result)
    else:
        audit = Audit()
        result["layer_b"] = sunset(audit)
        analyze(result, audit)
        write(result)
