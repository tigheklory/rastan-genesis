#!/usr/bin/env python3
"""Probe 0257's first-use palette with retained cave and sunset consumers."""
from collections import Counter, defaultdict
from copy import deepcopy
from functools import lru_cache
from itertools import combinations
from hashlib import sha256

import numpy as np

from allocate_r3s1_exterior_shared_roles import OUT as EXTERIOR
from check_terrain_palette import check, check_progressive, check_trajectory
from correct_r3s1_masonry import ordered_fit, word_cost, words_near
from extend_r3s1_midpoint_52_53 import progression
from extend_r3s1_midpoint_55_56 import DISPLAY_X, OUT as INVENTORY, SEEDS, WIDTH
from fit_r3s1_exterior_sunset import (
    Audit, B_STATES, FIRE, FIRST, REGIONS, contrast, label, locate_usage, pixel_uses, pose,
    read, rgb_from_arcade, rgb_from_genesis, save, terrain_model, visible,
)
from reindex_r3s1_shared_rocks import CONSTRAINTS, pack_patterns
from resolve_r3s1_first_sunset_overlap import (
    CAVE, JOINT, MASONRY, MID_51, MID_52, PREVIOUS, PRIOR_LOCAL, WATER, animation_fixture, earlier_models,
)
from resolve_r3s1_fire_transition import save_preview_pair
from resolve_r3s1_exterior_continuity import recount, retained_pixel_counts
from solve_terrain_palette import hexword, lab

OUT = EXTERIOR.parent / "earlier_masonry_reconciliation"
EARLY = ("waterfall", "51_52", "52_53_qualified")


def fixtures(shared):
    approved, joint, cave, waterfall, req51, req52 = map(read, (MASONRY, JOINT, CAVE, WATER, MID_51, MID_52))
    result = {}
    for name, (base, _) in earlier_models(approved, joint["candidate"], cave, waterfall, req51, req52).items():
        if name in EARLY:
            base = animation_fixture({**base, "animation_domains": waterfall["animation_domains"],
                                      "shared_pattern_pens_to_keep_separate": shared}, waterfall["effective_tracks"])
        result[name] = base
    return cave, result


def slot_permutation(uses, words, order):
    destinations = sorted(range(1, 14), key=lambda j: (lab(int(words[j], 16), True)[0], j))
    costs = {i: {j: sum(count * word_cost(raw, int(words[j], 16))
                        for raw, count in uses[i].items())
                 for j in destinations if not uses[i].get(0) or int(words[j], 16) == 0}
             for i in range(1, 14)}

    @lru_cache(None)
    def best(mask):
        if mask.bit_count() == 13:
            return 0, 0.0, ()
        j = destinations[mask.bit_count()]
        candidates = []
        for i in costs:
            bit = 1 << (i - 1)
            if j not in costs[i] or mask & bit:
                continue
            errors = sum(order[i, k] for k in costs if mask & (1 << (k - 1)))
            later_errors, later_cost, remainder = best(mask | bit)
            candidates.append((errors + later_errors, costs[i][j] + later_cost, (i, *remainder)))
        return min(candidates, default=(float("inf"), float("inf"), ()))

    inversions, _, order_by_target = best(0)
    assert len(order_by_target) == 13
    return {0: 0, 14: 14, 15: 15, **dict(zip(order_by_target, destinations, strict=True))}, inversions


def fit_early(models, checks_input, stable, final_indices, rock_shared, final_words, cave_cases):
    roles, owner_lines, darker = defaultdict(Counter), defaultdict(set), Counter()
    for stage, fixture in checks_input.items():
        for n, assignment in models[stage]["assignments"].items():
            tile = fixture["tiles"][n]
            h = tile["indexed_pattern"]
            owner_lines[h].add(assignment["line"])
            if assignment["line"] != 3 or h in final_indices or h in rock_shared:
                continue
            pem = assignment["pen_to_index"]
            static = [(pem[p], int(w, 16)) for p, w in tile["arcade_by_pen"].items() if 1 <= pem[p] < 14]
            for (i, w), (j, v) in combinations(static, 2):
                l, r = lab(w, False)[0], lab(v, False)[0]
                if abs(l - r) >= 3:
                    darker[(i, j) if l < r else (j, i)] += 1
            for p, raw in tile["arcade_by_pen"].items():
                i = assignment["pen_to_index"][p]
                roles[i][int(raw, 16)] += max(1, min(tile.get("placement_pixel_weights", {}).get(p, 1), 64))
    cave_words = final_words.copy()
    cave_words[8], cave_words[12] = "0x0862", "0x0880"
    permutation, directional_inversions = slot_permutation(roles, cave_words, darker)
    result, stable_out, fitted_checks, shade = {}, stable.copy(), {}, {}
    lock_conflicts = {}
    for stage, fixture in checks_input.items():
        orig = models[stage]
        model = deepcopy(orig)
        model["palettes"]["3"][:14] = cave_words[:14]
        for n, mapping in model["assignments"].items():
            t = fixture["tiles"][n]
            h = t["indexed_pattern"]
            if h in final_indices:
                mapping["pen_to_index"] = final_indices[h]
                if h in rock_shared:
                    mapping["line"] = 2
            elif mapping["line"] == 3 and h not in rock_shared:
                if owner_lines[h] != {3}:
                    lock_conflicts[h] = sorted(owner_lines[h])
                    continue
                mapping["pen_to_index"] = {p: permutation[i] for p, i in mapping["pen_to_index"].items()}
            stable_out[h] = mapping["pen_to_index"]
        changed_tiles = {n: t for n, t in fixture["tiles"].items()
                         if orig["assignments"][n]["line"] == 3 or
                         t["indexed_pattern"] in rock_shared}
        static_tiles = {}
        for n, t in changed_tiles.items():
            # A separate check below evaluates the animated subsets across
            # all valuations. Shade scoring here concerns static pens.
            active = fixture.get("trajectory_consumers", {}).get(n, {})
            static_tiles[n] = {**t, "arcade_by_pen": {p: w for p, w in t["arcade_by_pen"].items() if p not in active}}
        shade[stage] = {
            "trial_L3_static": contrast(static_tiles, {n: model["assignments"][n] for n in static_tiles},
                                        model["palettes"]),
            "previous_L3_static": contrast(static_tiles, {n: orig["assignments"][n] for n in static_tiles},
                                           orig["palettes"]),
        }
        # The already verified cave L2 permute only changes protected
        # indexes, which remain intact in this experiment.
        adapted = deepcopy(fixture)
        if "2" in adapted["protected_lines"]:
            adapted["protected_lines"]["2"] = {
                str(i): orig["palettes"]["2"][i] for i in {
                    slot for n, a in orig["assignments"].items() if n.startswith("B/")
                    for slot in a["pen_to_index"].values() if slot}}
        for n, t in adapted["tiles"].items():
            if n.startswith("B/"):
                t["source_to_fixed_destination_index"] = orig["assignments"][n]["pen_to_index"]
        result[stage] = model
        checks_input[stage] = adapted
        if stage in EARLY:
            fitted_checks[stage] = check_trajectory(adapted, model)
    fitted_checks["cave"] = check_progressive({
        **cave_cases, "configurations": {k: checks_input[k] for k in cave_cases["configurations"]},
        "regression": checks_input["regression"],
    }, {"configurations": {k: result[k] for k in cave_cases["configurations"]},
        "regression": result["regression"]})
    return result, stable_out, fitted_checks, shade, permutation, lock_conflicts, directional_inversions


def image_at(audit, grids, camera, configuration, flame, fire_source_mapping, filename, title):
    a, b, ax, ay, bx, by = visible(audit, camera)
    source = np.where(a != 0, a, b)
    names, uses = pixel_uses(audit, grids, camera, a, ax, ay, bx, by)
    arcade, genesis = (np.zeros((*a.shape, 3), np.uint8) for _ in range(2))
    for i in np.unique(source):
        k = int(i)
        info = flame["terrain"]["source_rows"][2][k & 15] if k >> 4 == 22 else audit.color(k, "base", camera["bank9_row"])
        arcade[source == i] = rgb_from_arcade(int(info["arcade_xbgr555"], 16))
    words = deepcopy(configuration["palettes"])
    for slot, owner in configuration.get("animated_destinations", {}).items():
        line, i = slot.split("/")
        if len(owner["active_words"]) == 3:
            words[line][int(i)] = owner["active_words"][1]
    missing = {}
    for u in np.unique(uses):
        name = names[int(u)]
        mask = uses == u
        assignment = configuration["assignments"].get(name)
        if assignment is None:
            missing[name] = int(mask.sum())
            genesis[mask] = (231, 113, 46)
            continue
        lookup = np.zeros((16, 3), np.uint8)
        for pen, i in fire_source_mapping.get(name, assignment["pen_to_index"]).items():
            lookup[int(pen)] = rgb_from_genesis(int(words[str(assignment["line"])][i], 16))
        genesis[mask] = lookup[source[mask] & 15]
    save_preview_pair(filename.with_suffix(""), arcade, genesis, title)
    return {"pose": camera, "unmapped_source_uses": missing}


def disjoint_apertures(audit):
    """Use all Y rows and the saved scroll-lock/latch X bound per frontier."""
    records = {}
    for seed in SEEDS:
        bias = (seed - FIRST) * 64
        maxima, minima, samples = [], [], []
        for n in range(444 - bias, 631 - bias):
            ring = audit.a_ring(seed, n)
            starts = np.arange(8 * n - 16, 8 * n + 167)
            x = (starts + DISPLAY_X) & 511
            visible = []
            for columns in (np.any(ring >> 4 == 2, axis=0), np.any(ring == 0, axis=0)):
                edges = np.r_[0, np.cumsum(np.tile(columns, 2))]
                visible.append(starts[edges[x + WIDTH] != edges[x]])
            walls, sky = visible
            if walls.size:
                maxima.append(int(walls.max()))
            if sky.size:
                minima.append(int(sky.min()))
            samples.append({"publication": n, "x_bounds": [int(starts[0]), int(starts[-1])],
                            "last_bank2_x": int(walls.max()) if walls.size else None,
                            "first_any_layer_b_x": int(sky.min()) if sky.size else None})
        left, right = max(maxima), min(minima)
        assert right - left == 130
        records[seed] = {"last_bank2_x": left, "first_layer_b_x": right,
                         "both_hidden_x_range": [left + 1, right - 1],
                         "suggested_palette_select_x": (left + right) // 2,
                         "frontiers": samples}
    return records


def prepare_opaque(prior, final_mappings, sources):
    """Render all banks except bank 2 on the final masonry L3."""
    late = prior["local_joint_configurations"]["4"]["configuration"]
    palette = late["palettes"]["3"]
    tiles = sources["53_54"][1]["tiles"]
    masonry_slots = {}
    for n, a in late["assignments"].items():
        if n.startswith("A/") and n.endswith("/001"):
            for p, i in a["pen_to_index"].items():
                assert masonry_slots.setdefault(p, i) == i
    def mapping_for(t, previous):
        if t["source_palette_bank"] in (1, 2, 3, 4):
            return {p: masonry_slots[p] for p in previous}
        return final_mappings.get(t["indexed_pattern"], previous)

    bank2 = {n: t for n, t in tiles.items() if t["source_palette_bank"] == 2}
    by_pen = {}
    indices = {}
    for n, t in bank2.items():
        for p, word in t["arcade_by_pen"].items():
            i = masonry_slots[p]
            assert by_pen.setdefault(p, int(word, 16)) == int(word, 16)
            assert indices.setdefault(p, i) == i
    families = defaultdict(list)
    for p, w in by_pen.items():
        families[w].append(p)
    src = {g[0]: w for w, g in families.items()}
    fitted = ordered_fit(src, {p: [(None, word) for word in words_near(w)] for p, w in src.items()})
    assert fitted is not None
    opaque_l2 = late["palettes"]["2"].copy()
    for w, pens in families.items():
        for p in pens:
            opaque_l2[indices[p]] = hexword(fitted[pens[0]][1])

    models, index_maps = {}, {}
    for stage, (old, fixture) in sources.items():
        model = deepcopy(old)
        model["palettes"] = {"2": opaque_l2.copy(), "3": palette.copy()}
        opaque = {}
        for n, t in fixture["tiles"].items():
            if t["layer"] != "A" or t["source_palette_bank"] == 22:
                continue
            current = model["assignments"][n]
            current["line"] = 2 if t["source_palette_bank"] == 2 else 3
            current["pen_to_index"] = mapping_for(t, current["pen_to_index"])
            assert index_maps.setdefault(t["indexed_pattern"], current["pen_to_index"]) == current["pen_to_index"]
            opaque[n] = t
        checked = check_trajectory(fixture, model)
        assert checked["status"] == "accepted", {
            "stage": stage, "states": {k: v["checker"]["errors_by_code"] for k, v in checked["states"].items()},
            "animation": checked["trajectory_errors"][:3],
        }
        shade = contrast(opaque, {n: model["assignments"][n] for n in opaque}, model["palettes"])
        models[stage] = {"model": model, "checker": checked, "shade": shade}
    return models, {i: opaque_l2[i] for i in sorted(set(indices.values()))}, index_maps


def main():
    audit = Audit()
    inputs = {
        "0257_result": EXTERIOR / "result.json", "0257_indices": EXTERIOR / "local_index_proposal.json",
        "tile_corpus": CONSTRAINTS, "exposure_fixture": EXTERIOR.parent / "first_sunset_overlap" / "requirements.json",
        "regional_source": REGIONS, "waterfall_fixture": WATER, "cave_fixture": CAVE,
        "transition_51_52": MID_51, "transition_52_53": MID_52, "fire": FIRE,
        "0251_inventory": INVENTORY / "requirements.json",
        "53_54_inventory": PRIOR_LOCAL / "requirements.json",
        "54_55_inventory": PREVIOUS / "requirements.json",
    }
    data = {n: read(path) for n, path in inputs.items()}
    prior = data["0257_result"]
    proposal = data["0257_indices"]
    # Two bank variants reverse the same midtone pair in arcade. The
    # native shared rendition keeps the two colors distinct, but close.
    for result in prior["local_joint_configurations"].values():
        words = result["configuration"]["palettes"]["3"]
        words[1], words[3], words[10] = "0x0040", "0x0684", "0x0084"
    frozen = prior["local_joint_configurations"]["4"]["configuration"]
    final_mappings = proposal["revised_pattern_mappings"]
    shared = data["transition_51_52"]["shared_pattern_pens_to_keep_separate"]
    old_stable = read(EXTERIOR.parent / "coherent_shared_rocks" / "indexed_patterns.json")["stable_source_pen_mappings"]
    stable = {**old_stable, **proposal["stable_changed_early_L2_and_B"], **final_mappings}
    cave_cases, cases = fixtures(shared)
    models = prior["earlier_cave_configuration_pen14_swap"]
    early, trial_stable, early_checks, quality, relabel, conflicts, directional_inversions = fit_early(
        models, cases, stable, final_mappings, shared, frozen["palettes"]["3"], cave_cases)
    assert len(shared) == 64
    assert all(trial_stable[h][p] != trial_stable[h][q] for h, pairs in shared.items() for p, q in pairs)
    assert all(r["status"] == "accepted" for r in early_checks.values())
    assert all(q["trial_L3_static"]["clear_order_inversions"] == 0 for q in quality.values())
    apertures = disjoint_apertures(audit)
    cave_release = {}
    for seed in SEEDS:
        frontier = 444 - (seed - FIRST) * 64
        ring = audit.a_ring(seed, frontier)
        assert np.all(ring)
        xs = (np.arange(8 * frontier - 16, 8 * frontier + 166 + WIDTH) + DISPLAY_X) & 511
        assert set(np.unique(ring[:, xs] >> 4)) == {1}
        cave_release[seed] = {"publication": frontier, "all_visible_layer_a_banks": [1],
                              "layer_b_completely_occluded": True}
    masonry_indices = {i for n, a in early["52_53_qualified"]["assignments"].items()
                       if n.startswith("A/") and n.endswith("/001") and a["line"] == 3
                       for i in a["pen_to_index"].values()}
    assert not masonry_indices & {8, 12, 14, 15}
    pfx = prior["restaged_opaque_prefix_checks"]
    opaque, bank2_words, opaque_indices = prepare_opaque(prior, final_mappings, {
        "53_54": (pfx["53_54"]["candidate"], data["53_54_inventory"]["checker_fixture_with_approved_local_fire_indices"]),
        "54_55": (pfx["54_55"]["candidate"], data["54_55_inventory"]["checker_fixture"]),
        "55_56_opaque_prefix": (pfx["567_585"]["candidate"], data["0251_inventory"]["opaque_prefix_checker_fixture"]),
    })
    late_source = data["0251_inventory"]
    bands = late_source["layer_a_tiles_by_band"]
    sky = late_source["layer_b_bank9_conservative_descriptor_union"]
    a_uses = {n: t for band in ("sunset_and_bank1_masonry", "exterior_without_fire", "exterior_with_fire")
              for n, t in bands[band].items() if t["source_palette_bank"] != 7}
    a_uses |= {n: t for n, t in bands["first_sunset_overlap"].items() if t["source_palette_bank"] == 22}
    _, late_fixture, approved_fire, _ = terrain_model(
        audit, a_uses, frozen, stable, data["fire"], frozen["palettes"]["3"])
    assert approved_fire == prior["approved_fire_graphics"]
    late_rocks = {n: t for n, t in bands["exterior_with_fire"].items() if t["source_palette_bank"] == 7}
    late = {}
    for row in B_STATES:
        model = prior["local_joint_configurations"][str(row)]["configuration"]
        b = {pen: int(audit.color(144 + pen, "base", row)["arcade_xbgr555"], 16) for pen in range(1, 16)}
        case = {**late_fixture, "tiles": dict(recount(late_fixture["tiles"] | late_rocks | sky, b, model))}
        tested = check_trajectory(case, model)
        assert tested["status"] == "accepted"
        static = {n: t for n, t in case["tiles"].items() if t["source_palette_bank"] != 22}
        quality_result = contrast(static, {n: model["assignments"][n] for n in static}, model["palettes"])
        assert not quality_result["clear_order_inversions"]
        late[row] = {"configuration": model, "checker": tested, "shade": quality_result}
    opaque_palette = opaque["53_54"]["model"]["palettes"]
    transition_changes = {}
    for row in B_STATES:
        combined = prior["local_joint_configurations"][str(row)]["configuration"]
        assert opaque_palette["3"] == combined["palettes"]["3"]
        transition_changes[row] = {i: [a, b] for i, (a, b) in enumerate(zip(
            opaque_palette["2"], combined["palettes"]["2"], strict=True)) if a != b}

    # The conservative source inventory contains the bank-2 uses up to
    # frontier 591 even when the viewport is far enough right for sunset.
    # Check those exact indexes once with their opaque words. The sunset
    # model is separately independently verified and all bank-1 words
    # and indices agree between the two views.
    overlap_source = data["exposure_fixture"]["checker_fixtures_by_bank9_row"]["4"]
    overlap_tiles = {n: t for n, t in overlap_source["tiles"].items() if t["layer"] == "A"}
    overlap_model = deepcopy(opaque["53_54"]["model"])
    overlap_model["assignments"] = {
        n: overlap_model["assignments"].get(n, frozen["assignments"].get(n)) for n in overlap_tiles}
    for n, t in overlap_tiles.items():
        if overlap_model["assignments"][n] is None:
            assert not t["arcade_by_pen"]
            overlap_model["assignments"][n] = {"line": 3, "pen_to_index": stable[t["indexed_pattern"]]}
    assert all(a["line"] != 2 or overlap_tiles[n]["source_palette_bank"] == 2
               for n, a in overlap_model["assignments"].items())
    for n, a in overlap_model["assignments"].items():
        if n in frozen["assignments"]:
            assert a == frozen["assignments"][n], n
    overlap_check = check_trajectory({**overlap_source, "tiles": overlap_tiles}, overlap_model)
    assert overlap_check["status"] == "accepted"
    initial_visible = {n: t for n, t in overlap_tiles.items() if t["source_palette_bank"] != 2}
    first_sunset_joint = {}
    for row, record in late.items():
        model = record["configuration"]
        raw_b = {p: int(audit.color(144 + p, "base", row)["arcade_xbgr555"], 16) for p in range(1, 16)}
        tiles = dict(recount(initial_visible | sky, raw_b, {
            "assignments": overlap_model["assignments"] | model["assignments"]}))
        assignments = {n: (model["assignments"][n] if n in model["assignments"]
                           else overlap_model["assignments"][n]) for n in tiles}
        candidate = {**model, "assignments": assignments}
        first_sunset_joint[row] = check_trajectory({**overlap_source, "tiles": tiles}, candidate)
        assert first_sunset_joint[row]["status"] == "accepted"
    waits_at_592 = {}
    for seed in SEEDS:
        comparison = retained_pixel_counts(audit, seed, 96)
        event = apertures[seed]["suggested_palette_select_x"]
        assert comparison["before"]["a_scroll"][0] > event and comparison["after"]["a_scroll"][0] > event
        waits_at_592[seed] = {**comparison, "geography_words_written": 0, "retained_pixels_recolored": 0}
    for n, new_ass in opaque["53_54"]["model"]["assignments"].items():
        if n in early["52_53_qualified"]["assignments"] and n.endswith("/001"):
            old_ass = early["52_53_qualified"]["assignments"][n]
            assert old_ass == new_ass
            assert all(early["52_53_qualified"]["palettes"]["3"][i] ==
                       opaque_palette["3"][i] for i in old_ass["pen_to_index"].values())

    OUT.mkdir(parents=True, exist_ok=True)
    _, ids, ga, gb = locate_usage(audit, data["regional_source"])
    grids = ({i: label(k) for k, i in ids.items()}, ga, gb)
    progression_rows = {r[1]: r for r in progression(audit.maincpu, FIRST)}
    fire_mapping = read(EXTERIOR.parent / "first_sunset_overlap" / "result.json")["fire_source_to_cram_slot"]
    view_specs = (
        (3160, 192, early["51_52"], "cave_to_masonry_trial.png",
         "Progressive allocation | cave-to-masonry"),
        (4080, 192, opaque["53_54"]["model"],
         "masonry_firepit_reference.png", "Progressive allocation | green masonry and firepit"),
        (5104, 248, frozen, "masonry_to_exterior_local.png",
         "Progressive allocation | returning flames"),
    )
    views = {}
    for x, y, model, name, title in view_specs:
        camera = pose(audit, FIRST, progression_rows[x], y)
        views[name] = image_at(audit, grids, camera, model, data["fire"], fire_mapping, OUT / name, title)
    for name, m in early.items():
        for use, ass in m["assignments"].items():
            h = cases[name]["tiles"][use]["indexed_pattern"]
            if h in opaque_indices:
                assert ass["pen_to_index"] == opaque_indices[h]
    trial_stable.update(opaque_indices)
    corpus = data["tile_corpus"]["uses"]
    for model in ([m for m in early.values()] +
                  [m["model"] for m in opaque.values()] +
                  [m["configuration"] for m in late.values()] + [overlap_model]):
        for n, a in model["assignments"].items():
            if n.endswith("/016"):
                continue  # Approved fire uses their separate two-color source mapping.
            if n not in corpus:
                assert not any(a["pen_to_index"].values())
                continue
            h = corpus[n]["native_indexed_8x8_sha256"]
            assert a["pen_to_index"] == trial_stable[h], (n, h)
    changes = {h for h in trial_stable if trial_stable[h] != old_stable[h]}
    save(OUT / "index_trial.json", {
        "physical_mappings": trial_stable,
        "packed_changed_patterns": pack_patterns(audit, data["tile_corpus"]["patterns"], trial_stable, changes),
        "all_64_separations_pass": True,
        "cave_L3_permutation": relabel,
        "minimum_inversions_of_cave_nonrock_role_permutation": directional_inversions,
        "cross_line_aliases_held": conflicts,
    })
    save(OUT / "result.json", {
        "status": "continuous_ordinary_path_depth_and_staging_pass",
        "source_sha256": {n: sha256(p.read_bytes()).hexdigest() for n, p in inputs.items()},
        "early_trial_configurations": early, "early_trial_checks": early_checks, "early_trial_shade": quality,
        "opaque_masonry_configurations": opaque, "first_sunset_opaque_side_check": overlap_check,
        "all_y_disjoint_apertures": apertures, "bank2_only_L2_words": bank2_words,
        "L2_words_changed_inside_occlusion_gap": transition_changes,
        "no_additional_write_at_592": True,
        "0258_592_no_recolor_witnesses": waits_at_592,
        "first_sunset_joint_check_without_occluded_bank2": first_sunset_joint,
        "verified_exterior_configurations": late,
        "whole_ring_opaque_cave_release": cave_release,
        "checked_through_publication": {46: 630, 50: 374, 52: 246},
        "preserved_592_no_recolor_witnesses": prior["no_recolor_witnesses"],

        "unsafe_0257_direct_handoff": prior["unsafe_direct_exterior_handoff_witness"],
        "previews": views,
    })
    print("First-use L3 trial", {k: v["status"] for k, v in early_checks.items()})
    print("All 12 bank-2 aliases fit on the opaque side of the verified 129-pixel gap")
    print("Continuous ordinary-path staging and depth pass through 630/374/246")


if __name__ == "__main__":
    main()
