#!/usr/bin/env python3
"""Check the approved mode-9 carrier and bounded first-waterfall palette allocations."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations
from struct import unpack_from

import numpy as np
from PIL import Image, ImageDraw

from analyze_graphics import rgb_from_arcade, rgb_from_genesis
from audit_r3s1_combined import Audit, DISPLAY_X, DISPLAY_Y, HEIGHT, WIDTH
from audit_r3s1_first_waterfall_palette import REQUIREMENTS as SOURCE, PATTERN
from audit_r3s1_layer_b import OUT as LAYER_B
from build_r3s1_cave_progressive_fixtures import save
from check_terrain_palette import check_pattern_line_conflict, check_progressive, check_trajectory
from extend_initial_cave_palette import REQUIREMENTS as PREVIOUS, RESULT as PREVIOUS_RESULT, fit_l2
from extract_r3s1_tile_constraints import read
from solve_progressive_terrain_palette import assign_slots, index_stats
from solve_terrain_palette import CRAM_WORDS, distance, hexword, search_writable, source_pairs

REQUIREMENTS = SOURCE.with_name("first_waterfall_two_entry_requirements.json")
RESULT = SOURCE.with_name("first_waterfall_two_entry_result.json")
IMAGE = SOURCE.with_name("first_waterfall_two_entry_comparison.png")


def residency(audit, input_tracks):
    keys = [int(key) for key in input_tracks]
    columns = {record: np.any(np.isin(pixels, keys), axis=0).reshape(64, 8).any(axis=1)
               for record, pixels in audit.a_maps.items()}
    source = {r: np.flatnonzero(cols).tolist() for r, cols in columns.items() if cols.any()}
    physical = np.arange(64)
    bounds = {}
    seeds = {}

    def visible_count(mask, x, y):
        columns = (np.arange(WIDTH) + x + DISPLAY_X) & 511
        rows = (np.arange(HEIGHT) + y + DISPLAY_Y) & 511
        return int(np.count_nonzero(mask[np.ix_(rows, columns)]))

    for seed in (46, 50, 52):
        intervals = {}
        for n in range(64 * (56 - seed)):
            pages, local = np.divmod(audit.logical(physical, n), 64)
            resident = np.array([columns[seed + page][col] for page, col in zip(pages, local)])
            if not resident.any():
                continue
            intervals.setdefault("full_ring", []).append(n)
            if seed != 46:
                continue
            lo, hi = (-4, 163) if n == 0 else (8 * n - 12, 8 * n + 162)
            x = (np.arange(lo + DISPLAY_X, hi + DISPLAY_X + WIDTH) & 511) // 8
            if resident[x].any():
                intervals.setdefault("ordinary_camera_all_y", []).append(n)
        bounds[seed] = {name: values for name, values in intervals.items()}
        raw_x, raw_y, *_ = read(LAYER_B / f"record_{seed}.json")["checkpoint_seed"]["camera_tuple"]
        x, y = -raw_x & 511, -raw_y & 511
        seeds[seed] = {"a_scroll": [x, y],
                       "affected_pixels_initial_viewport": visible_count(np.isin(audit.a_maps[seed], keys), x, y)}
    witnesses = {}
    ordinary = bounds[46]["ordinary_camera_all_y"]
    for n in (ordinary[0], ordinary[-1]):
        mask = np.isin(audit.a_ring(46, n), keys)
        for x in range(8 * n - 12, 8 * n + 163):
            witness = next(((y, count) for y in (-3, 64, 128, 192, 252)
                            if (count := visible_count(mask, x, y))), None)
            if witness:
                witnesses[n] = {"a_scroll": [x, witness[0]], "affected_pixels": witness[1]}
                break
    assert len(witnesses) == 2
    return {"affected_backing_columns": source, "frontiers_by_seed": bounds,
            "seed_initial_viewports": seeds, "ordinary_boundary_pixel_witnesses": witnesses,
            "bounds_method": "Full ring for checkpoint/retreat safety. Ordinary seed 46 also tests the "
                             "0194 independent X envelope and all physical Y (conservative).",
            "release": "Once no qualifying pixel can enter the viewport from any retained column. "
                       "Use the full-ring frontier for reversal-safe ownership.",
            "acquire": "Restore latest effective writer pair before any qualifying names can become visible. "
                       "Re-evaluate on complete seed fills and each publication frontier.",
            "writer_while_unleased": "Original mode, frame counter and gates continue; remember the latest "
                                      "effective pair without staging it to reassigned L3 destinations.",
            "restore": "Use the latest effective original callback pair, or the Round 3 initializer if the "
                       "applicable palette epoch has had no mode-9 write. A camera reversal alone resets neither.",
            "checkpoint_note": "Use seed and full-ring residency at restoration, not live cursor alone. "
                               "The offline bounds do not establish cross-death palette epoch retention."}


def without_dynamic(name, tile, consumers):
    paid = set(consumers.get(name, {}))
    raw = {pen: word for pen, word in tile["arcade_by_pen"].items() if pen not in paid}
    return {**tile, "arcade_by_pen": raw,
            "exact_cram_by_pen": {p: w for p, w in tile["exact_cram_by_pen"].items() if p in raw},
            "distinct_source_pen_pairs": [pair for pair in tile["distinct_source_pen_pairs"]
                                          if paid.isdisjoint(map(str, pair))],
            "visible_pixel_weights": tile.get("placement_pixel_weights", tile.get("visible_pixel_weights", {})),
            "required_opaque_color_count": len(set(raw.values()))}


def render(audit, source, tracks, model):
    headers = ["Initializer", "Phase 0", "Phase 1", "Phase 2", "Phase 3"]
    canvas = Image.new("RGB", (862, 393), "#161c24")
    draw = ImageDraw.Draw(canvas)
    draw.text((12, 10), "First waterfall   |   Tile $0318 in four source banks", fill="white")
    draw.text((12, 27), "Each pair: original arcade at left, Genesis two-entry projection at right", fill="white")
    for col, header in enumerate(headers):
        draw.text((80 + col * 155, 49), header, fill="white")
    for row, bank in enumerate((5, 27, 28, 29)):
        name = f"A/{PATTERN:04X}/{bank:03X}"
        draw.text((12, 85 + row * 77), f"Bank ${bank:02X}", fill="white")
        tile = source["tiles"][name]
        for col in range(5):
            for native in (False, True):
                for y, pens in enumerate(audit.patterns[PATTERN]):
                    for x, pen in enumerate(map(int, pens)):
                        key = str(pen)
                        pos_x, pos_y = 76 + col * 155 + native * 70 + x * 8, 68 + row * 77 + y * 8
                        if pen:
                            if native:
                                index = model["assignments"][name]["pen_to_index"][key]
                                word = model["palettes"]["3"][index]
                            else:
                                word = tile["arcade_by_pen"][key]
                            if key in source["trajectory_consumers"][name]:
                                track = tracks[key] if native else source["trajectories"][str(16 * bank + pen)]
                                word = (track["initial"] if col == 0 else track["phases"][col-1])[
                                    "genesis_cram" if native else "arcade_xbgr555"]
                            rgb = tuple((rgb_from_genesis if native else rgb_from_arcade)(int(word, 16)))
                        else:
                            rgb = "#27333e" if (x+y) % 2 else "#33434f"
                        draw.rectangle((pos_x, pos_y, pos_x+7, pos_y+7), fill=rgb)
    draw.text((12, 376), "After stop: hold the last phase. Genesis uses the checked waterfall-only fit. Isolated Layer A tile.",
              fill="white")
    canvas.save(IMAGE)


def animation_fixture(source, tracks):
    aliases = {name: {p: p for p in pens} for name, pens in source["trajectory_consumers"].items()}
    return {**source, "trajectory_consumers": aliases, "trajectories": tracks, "protected_lines": {},
            "retained_tile_assignments": {}, "animation_value_policy": "exact_normalized_source"}


def lower_bound(tiles, retained_edges, pins, capacity):
    """Find a small, verifiable set of pairwise-incompatible static shades."""
    uses = {}
    witnesses = {}
    for name, tile in tiles.items():
        for word in tile["arcade_by_pen"].values():
            uses.setdefault(int(word, 16), name)
        for pair in source_pairs(tile):
            witnesses.setdefault(pair, name)
    conflicts = {}
    adjacent = defaultdict(set)
    for left, right in combinations(sorted(uses), 2):
        pair = left, right
        if pair in witnesses:
            cause = {"cooccurring_use": witnesses[pair]}
        elif pair in retained_edges:
            cause = {"preceding_tile_pair": True}
        elif left in pins and right in pins and pins[left] != pins[right]:
            cause = {"incompatible_trial_cram_pins": [hexword(pins[w]) for w in pair]}
        elif distance(left, right, False) > 16 or left == 0:
            cause = {"source_delta_e": round(distance(left, right, False), 5), "opaque_black": left == 0}
        else:
            continue
        conflicts[pair] = cause
        adjacent[left].add(right)

    def find(group, remaining):
        if len(group) == capacity + 1:
            return group
        while len(group) + len(remaining) > capacity:
            word = min(remaining)
            remaining.remove(word)
            answer = find([*group, word], remaining & adjacent[word])
            if answer is not None:
                return answer
        return None

    group = find([], set(uses))
    if group is None:
        return None
    return {"available_slots": capacity, "required_distinct_slots_at_least": len(group),
            "source_word_uses": {hexword(w): uses[w] for w in group},
            "distinct_pair_evidence": [
                {"source_words": [hexword(w) for w in pair], **conflicts[pair]}
                for pair in combinations(group, 2)]}


def waterfall_only(source, tracks):
    names = source["trajectory_consumers"]
    shapes = {n: source["tiles"][n] for n in names}
    fixture = animation_fixture({**source, "tiles": shapes}, tracks)
    static = {n: without_dynamic(n, t, names) for n, t in shapes.items()}
    exact = {n: {p: int(w, 16) for p, w in t["exact_cram_by_pen"].items()} for n, t in static.items()}
    reserved = {int(row["genesis_cram"], 16) for t in tracks.values() for row in [t["initial"], *t["phases"]]}
    packed, search = search_writable(static, exact, 16, slot_limit=13,
                                     allowed_words=tuple(w for w in CRAM_WORDS if w not in reserved))
    assert packed is not None
    votes = defaultdict(Counter)
    for t in static.values():
        for pen, raw in t["arcade_by_pen"].items():
            votes[packed[int(raw, 16)]][int(pen)] += t["visible_pixel_weights"][pen]
    slots = assign_slots(votes, {w: set(range(1, 14)) for w in votes})
    palette = [hexword(0)] * 16
    for word, index in slots.items():
        palette[index] = hexword(word)
    for pen, track in tracks.items():
        palette[int(pen)] = track["initial"]["genesis_cram"]
    assigned = {}
    for name, tile in static.items():
        mapping = {p: slots[packed[int(raw, 16)]] for p, raw in tile["arcade_by_pen"].items()}
        mapping.update({p: int(p) for p in names[name]})
        if tile["transparent_pen"] is not None:
            mapping[str(tile["transparent_pen"])] = 0
        assigned[name] = {"line": 3, "pen_to_index": mapping}
    candidate = {"palettes": {"2": [hexword(0)] * 16, "3": palette}, "assignments": assigned,
                 "animation_domains": source["animation_domains"], "geographical_writes": {},
                 "animated_destinations": {
                     f"3/{p}": {"track_ids": [p], "writer_domain": t["domain"],
                                "active_words": [row["genesis_cram"] for row in t["phases"]]}
                     for p, t in tracks.items()}}
    check = check_trajectory(fixture, candidate)
    for state in check["states"].values():
        words = {**{f"3/{i}": word for i, word in enumerate(palette)}, **state["animated_words"]}
        state["resulting_opaque_counts"] = {
            name: len({words[f"3/{i}"] for i in a["pen_to_index"].values() if i})
            for name, a in assigned.items()}
    return {"scope": "171 animated Layer A uses only", "candidate": candidate,
            "checker": check, "search": search, "index_preservation": index_stats({n: {**t, "visible_pixel_weights": t["placement_pixel_weights"]} for n, t in shapes.items()}, candidate),
            "unique_source_indexed_patterns": len({t["indexed_pattern"] for t in shapes.values()})}


def packing_trials(source, previous, previous_result, tracks):
    tiles = source["tiles"]
    consumers = source["trajectory_consumers"]
    old = previous_result["configurations"]["49-50"]
    all_forms = {k: v for case in [*previous["configurations"].values(), previous["regression"]]
                 for k, v in case["tiles"].items()}
    combined = all_forms | tiles
    old_assignments = {k: v for case in [*previous_result["configurations"].values(), previous_result["regression"]]
                       for k, v in case["assignments"].items()}
    inherited_l2 = {name: a for name, a in old_assignments.items() if a["line"] == 2}
    forced_l2 = {combined[n]["indexed_pattern"] for n in inherited_l2}
    assert not any(combined[n]["indexed_pattern"] in forced_l2 for n in consumers)
    fixed_slots = {i for name, ass in inherited_l2.items() if combined[name]["layer"] == "B"
                   for i in ass["pen_to_index"].values() if i}
    static = {name: without_dynamic(name, t, consumers) for name, t in combined.items()}
    words = {name: {p: int(w, 16) for p, w in t["exact_cram_by_pen"].items()} for name, t in static.items()}
    reserved = {int(row["genesis_cram"], 16) for t in tracks.values() for row in [t["initial"], *t["phases"]]}
    attempts = []
    moves = [(None, None), (6, None), (11, None), *(
        (11, word) for word in ("0x0086", "0x30C6", "0x3106", "0x3948", "0x518A"))]
    for bank, shade in moves:
        # Move an ordinary cave bank as a unit where possible. Include all
        # aliases of a physical pattern in the move, including earlier uses.
        moved = {t["indexed_pattern"] for n, t in combined.items() if n in tiles
                 and bank is not None and t["layer"] == "A" and t["source_palette_bank"] == bank
                 and t["arcade_by_pen"] and (shade is None or shade in t["arcade_by_pen"].values())}
        moved -= {combined[n]["indexed_pattern"] for n in consumers}
        l2_members = forced_l2 | moved
        l3 = {n: t for n, t in static.items() if t["indexed_pattern"] not in l2_members}
        assert all(t["layer"] == "A" for t in l3.values())
        attempt = {"ordinary_bank_reclassified": bank, "selected_source_shade": shade,
                   "moved_pattern_hashes": len(moved - forced_l2),
                   "l3_raw_static_words": len({w for t in l3.values() for w in t["arcade_by_pen"].values()})}
        attempts.append(attempt)
        lease_tiles = {n: t for n, t in l3.items() if n in tiles}
        early_tiles = {n: t for n, t in l3.items() if n in all_forms}
        early_edges = set().union(*(source_pairs(t) for t in early_tiles.values()))
        late_pack, stats = search_writable(lease_tiles, {n: words[n] for n in lease_tiles}, 16, slot_limit=13,
                                          extra_distinct_colors=early_edges,
                                          allowed_words=tuple(w for w in CRAM_WORDS if w not in reserved))
        attempt["leased_l3_search"] = stats
        if late_pack is None:
            attempt["static_lower_bound"] = lower_bound(lease_tiles, early_edges, {}, 13)
            attempt["status"] = "bounded_l3_fit_failed"
            continue
        early_pack, stats = search_writable(early_tiles, {n: words[n] for n in early_tiles}, 16,
                                           fixed_words=late_pack)
        attempt["preceding_l3_search"] = stats
        if early_pack is None:
            attempt["static_lower_bound"] = lower_bound(early_tiles, set(), late_pack, 15)
            attempt["trial_late_source_to_cram"] = {hexword(k): hexword(w) for k, w in late_pack.items()}
            attempt["status"] = "bounded_preceding_l3_fit_failed"
            continue
        packed = early_pack | late_pack
        l2_palette, l2_assignments = old["palettes"]["2"], inherited_l2
        if moved - forced_l2:
            affected = {n: {**t, "layer": "A"} for n, t in static.items()
                        if t["indexed_pattern"] in l2_members and t["layer"] == "A"}
            best, trials = fit_l2(affected, previous["shared_pattern_pens_to_keep_separate"],
                                  l2_palette, fixed_slots, {})
            attempt["l2_search"] = trials
            if best is None:
                attempt["status"] = "bounded_l2_fit_failed"
                continue
            _, l2_palette, mapped = best
            l2_assignments = inherited_l2 | mapped
        votes = defaultdict(Counter)
        for n, t in l3.items():
            for p, w in t["arcade_by_pen"].items():
                votes[packed[int(w, 16)]][int(p)] += max(1, t["visible_pixel_weights"].get(p, 0))
        late_words = set(late_pack.values())
        early_words = set(early_pack.values())
        slots = assign_slots({w: votes[w] for w in late_words}, {w: set(range(1, 14)) for w in late_words})
        assert slots is not None
        # Geographical palettes can use the same numeric index for disjoint
        # words. An index serving a retained word stays put across the cut.
        early_only = early_words - late_words
        free_early = set(range(1, 16)) - {slots[w] for w in early_words & late_words}
        slots.update(assign_slots({w: votes[w] for w in early_only}, {w: free_early for w in early_only}))
        l3_palette = [hexword(0)] * 16
        late_l3 = [hexword(0)] * 16
        for w, i in slots.items():
            if w in early_words:
                l3_palette[i] = hexword(w)
            if w in late_words:
                late_l3[i] = hexword(w)
        l3_assignments = {}
        for n, t in l3.items():
            indices = {p: slots[packed[int(w, 16)]] for p, w in t["arcade_by_pen"].items()}
            indices.update({p: int(p) for p in consumers.get(n, {})})
            if t["transparent_pen"] is not None:
                indices[str(t["transparent_pen"])] = 0
            l3_assignments[n] = {"line": 3, "pen_to_index": indices}
        assignments = l2_assignments | l3_assignments
        palettes = {"2": l2_palette, "3": l3_palette}
        prior_plan = {"configurations": {n: {"palettes": palettes, "assignments": {
            k: assignments[k] for k in case["tiles"]}} for n, case in previous["configurations"].items()},
            "regression": {"palettes": palettes, "assignments": {k: assignments[k] for k in previous["regression"]["tiles"]}}}
        prior_check = check_progressive(previous, prior_plan)
        leased = {"2": l2_palette, "3": late_l3}
        for p, track in tracks.items():
            leased["3"][int(p)] = track["initial"]["genesis_cram"]
        fixture = animation_fixture(source, tracks)
        fixture["retained_tile_assignments"] = {n: assignments[n] for n in old["assignments"].keys() & tiles.keys()}
        candidate = {"palettes": leased, "assignments": {n: assignments[n] for n in tiles},
                     "animation_domains": source["animation_domains"], "geographical_writes": {},
                     "animated_destinations": {
                         f"3/{p}": {"track_ids": [p], "writer_domain": t["domain"],
                                    "active_words": [row["genesis_cram"] for row in t["phases"]]}
                         for p, t in tracks.items()}}
        animation_check = check_trajectory(fixture, candidate)
        stable = defaultdict(set)
        for n, ass in assignments.items():
            stable[combined[n]["indexed_pattern"]].add(tuple(sorted(ass["pen_to_index"].items())))
        mismatch = sorted(k for k, mappings in stable.items() if len(mappings) != 1)
        attempt.update({"preceding_check": prior_check, "trajectory_check": animation_check,
                        "cross_interval_encoding_mismatches": mismatch})
        if prior_check["status"] == animation_check["status"] == "accepted" and not mismatch:
            attempt["status"] = "verified"
            return {"palette": candidate, "preceding_reallocation": prior_plan,
                    "stable_mappings": {h: dict(next(iter(m))) for h, m in stable.items()},
                    "index_preservation": index_stats({
                        n: {**t, "visible_pixel_weights": t["placement_pixel_weights"]} for n, t in tiles.items()
                    }, candidate),
                    "physical_pattern_hashes": len(stable), "added_encoding_copies": 0}, attempts
        attempt["status"] = "candidate_rejected"
    return None, attempts


def main():
    source = read(SOURCE)
    previous, previous_result = read(PREVIOUS), read(PREVIOUS_RESULT)
    tracks = {str(p): source["trajectories"][str(16 * 29 + p)] for p in (14, 15)}
    assert [[tracks[str(p)]["phases"][i]["genesis_cram"] for p in (14, 15)] for i in range(4)] == [
        ["0x0AA6", "0x0AA6"], ["0x0884", "0x0CC8"], ["0x0AA6", "0x0AA6"], ["0x0CC8", "0x0884"]]
    audit = Audit()
    expected_banks = {"round_1": (26, 27, 28, 29), "round_3": (5, 27, 28, 29)}
    assert unpack_from(">4H", audit.maincpu, 0x59AA4) == expected_banks["round_1"]
    assert unpack_from(">4H", audit.maincpu, 0x59AB4) == expected_banks["round_3"]
    raw_rows = [unpack_from(">2H", audit.maincpu, 0x59B7A + 32 * i + 28) for i in range(4)]
    assert raw_rows == [(0x08CC, 0x0488), (0x06AA, 0x06AA), (0x0488, 0x08CC), (0x06AA, 0x06AA)]
    ownership = residency(audit, source["trajectories"])
    requirements = {**source, "schema": "first_waterfall_two_entry_requirements_v1",
                    "source_0231_requirements_sha256": sha256(SOURCE.read_bytes()).hexdigest(),
                    "effective_tracks": tracks, "waterfall_residency": ownership,
                    "callback_order": {"banks": expected_banks, "phase_offsets": [0, 3, 2, 1],
                                       "raw_rows_0rgb444": [[hexword(w) for w in row] for row in raw_rows],
                                       "effective_bank": 29},
                    "waterfall_destinations": {"14": "3/14", "15": "3/15"},
                    "sky_ownership": {"terrain_fixture_layer_b_active_bank": 10,
                                      "bank9_writer_rows": source["scope"]["bank9_writer_rows_while_bank10_resident"],
                                      "writer": "$059DE8 → $059AD4", "policy": "Keep original writes and cadence. "
                                      "Where bank 9 is visible, protect its active destination from static staging."},
                    "deferred_fire": "Try direct red/orange-red and yellow remap first for actual A-0462–A-0477 "
                                     "in 54–56 and $0224 applicable flames. Reconcile source codes and indexed hashes "
                                     "first. Compare two-color dither and 3/4 colors if needed."}
    save(REQUIREMENTS, requirements)
    partial = waterfall_only(source, tracks)
    assert partial["checker"]["status"] == "accepted"
    render(audit, source, tracks, partial["candidate"])
    print("Saved requirements and verified waterfall-only comparison.", flush=True)
    candidate, attempts = packing_trials(source, previous, previous_result, tracks)
    historical = read(SOURCE.with_name("first_waterfall_50_51_result.json"))
    result = {"schema": "first_waterfall_two_entry_result_v1",
              "fixture_sha256": sha256(REQUIREMENTS.read_bytes()).hexdigest(),
              "status": "bounded_candidate_verified" if candidate else "bounded_joint_search_no_candidate",
              "candidate": candidate, "trials": attempts,
              "waterfall_only": partial,
              "original_preceding_check": check_progressive(previous, previous_result),
              "historical_0231_check": check_pattern_line_conflict(source, historical["packing_certificate"]),
              "original_source_color_counts": historical["source_state_census"],
              "released_retained_and_incoming": source["previous_palette_impact"],
              "new_graphics_bytes_emitted": 0}
    save(RESULT, result)
    print(result["status"], [(a["ordinary_bank_reclassified"], a["status"]) for a in attempts])


if __name__ == "__main__":
    main()
