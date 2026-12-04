#!/usr/bin/env python3
"""Test sunset handoffs against source visibility and preserve visible colors."""
from collections import defaultdict
from copy import deepcopy

import numpy as np

from check_terrain_palette import check_trajectory
from correct_r3s1_masonry import ordered_fit, word_cost, words_near
from extend_r3s1_midpoint_52_53 import a_frontier
from fit_r3s1_exterior_sunset import (
    Audit, B_STATES, BRIDGES, FIRE, FIRST, OUT as STUDY, PRIOR, REGIONS, contrast, label,
    locate_usage, pose, read, rows_for, save, visible,
)
from solve_terrain_palette import hexword

OUT = STUDY.parent / "exterior_rock_continuity"
DEFERRED_PENS = {10, 11}


def retained_pixel_counts(audit, seed, y):
    bias = (seed - FIRST) * 64
    rows = rows_for(audit, seed)
    before = next(r for r in reversed(rows) if a_frontier(r[1]) == 591 - bias)
    after = next(r for r in rows if a_frontier(r[1]) == 592 - bias)
    p, q = (pose(audit, seed, r, y) for r in (before, after))
    a0, b0, _, _, bx0, _ = visible(audit, p)
    a1, b1, _, _, bx1, _ = visible(audit, q)
    indices = {ind: j for j, ind in enumerate(bx1)}
    assert p["bank9_row"] == q["bank9_row"] == 4
    assert p["b_publications"] == q["b_publications"]
    counts = defaultdict(int)
    for i, ind in enumerate(bx0):
        j = indices.get(ind)
        if j is not None:
            common = (a0[:, i] == 0) & (a1[:, j] == 0)
            assert np.all(b0[common, i] == b1[common, j])
            for entry in b0[common, i]:
                assert entry >> 4 == 9
                counts[int(entry) & 15] += 1
    assert counts
    return {"before": p, "after": q, "retained_bank9_pixels_by_source_pen": dict(counts)}


def fit_continuous(audit, mapping, prior, warm, early):
    protected_slots = {int(s.split("/")[1]) for s in early["retained_prefix_and_overlap_consumers"]
                       if s.startswith("2/")}
    assert protected_slots == {1, 2, 3, 9, 10, 12}
    assert {mapping[p] for p in DEFERRED_PENS} == {9, 10}
    fixed = {p: int(prior["sunset_configurations_by_arcade_row"]["4"]["palettes"]["2"][i], 16)
             for p, i in mapping.items() if i in protected_slots and p not in DEFERRED_PENS}
    source = {row: {p: int(audit.color(144 + p, "base", row)["arcade_xbgr555"], 16)
                    for p in mapping} for row in B_STATES}
    preferred = {p: int(warm["configurations_by_bank9_row"]["4"]["palettes"]["2"][mapping[p]], 16)
                 for p in BRIDGES if p not in fixed}
    # Hold shared rock shades to one value. Try the 0253 words first. A
    # protected earlier shade may require the adjacent darker candidate.
    plans = []
    for p4 in (preferred[4], 0x0448, 0x0646, 0x0644):
        for p6 in (preferred[6], 0x0424, 0x0224, 0x0204):
            pins = {**fixed, **preferred, 4: p4, 6: p6}
            all_words = {}
            for row, words in source.items():
                groups = defaultdict(list)
                for p, raw in words.items():
                    groups[raw].append(p)
                representatives = {str(ps[0]): raw for raw, ps in groups.items()}
                options = {}
                for p, raw in representatives.items():
                    locked = {pins[i] for i in groups[raw] if i in pins}
                    assert len(locked) <= 1
                    options[p] = [(None, w) for w in (locked or words_near(raw))]
                selected = ordered_fit(representatives, options)
                if selected is None:
                    break
                all_words[row] = {p: selected[str(ps[0])][1] for ps in groups.values() for p in ps}
            if len(all_words) == len(B_STATES):
                cost = sum(word_cost(source[row][p], w) for row in B_STATES for p, w in all_words[row].items())
                plans.append((cost, all_words))
    if not plans:
        # Try the approved initial fit unchanged and add only the two
        # originally absent sky colors on released indexes.
        all_words = {}
        for row, words in source.items():
            old = prior["sunset_configurations_by_arcade_row"][str(row)]["palettes"]["2"]
            groups = defaultdict(list)
            for pen, raw in words.items():
                groups[raw].append(pen)
            options = {}
            for raw, ps in groups.items():
                locked = {int(old[mapping[p]], 16) for p in ps if p not in DEFERRED_PENS}
                assert len(locked) <= 1
                options[str(ps[0])] = [(None, word) for word in (locked or words_near(raw))]
            fit = ordered_fit({str(ps[0]): raw for raw, ps in groups.items()}, options)
            if fit is None:
                raise ValueError(f"No continuous ordered fit for bank-9 row {row}")
            all_words[row] = {p: fit[str(ps[0])][1] for ps in groups.values() for p in ps}
        return source, all_words, "existing early colors with two deferred destinations"
    return source, min(plans, key=lambda x: x[0])[1], "warmer assignment staged before first exposure"


def recount(tiles, source, model):
    for name, t in tiles.items():
        if t["layer"] == "B":
            colors = {p: hexword(source[int(p)]) for p in t["arcade_by_pen"]}
            yield name, {**t, "arcade_by_pen": colors, "required_opaque_color_count": len(set(colors.values())),
                         "source_to_fixed_destination_index": model["assignments"][name]["pen_to_index"]}
        else:
            yield name, t


def main():
    from hashlib import sha256

    from check_terrain_palette import check
    from extend_r3s1_midpoint_55_56 import OUT as INVENTORY
    from fit_r3s1_exterior_sunset import preview, terrain_model

    audit = Audit()
    paths = {
        "0251_requirements": INVENTORY / "requirements.json",
        "0252_requirements": PRIOR / "requirements.json", "0252_result": PRIOR / "result.json",
        "0253_result": STUDY / "result.json", "flame_artwork": FIRE, "regional_evidence": REGIONS,
    }
    data = {name: read(path) for name, path in paths.items()}
    inventory, early, prior, warm = (
        data[name] for name in ("0251_requirements", "0252_requirements", "0252_result", "0253_result"))
    mapping = {int(p): i for p, i in prior["bank9_writer"]["source_pen_to_fixed_L2_index"].items()}
    visible_early = set(early["layer_b_full_tile_pen_union"])
    assert visible_early == set(mapping) - DEFERRED_PENS
    source, words, method = fit_continuous(audit, mapping, prior, warm, early)
    assert set(visible_early) | DEFERRED_PENS == set(range(1, 16))

    witnesses = {}
    for seed in (46, 50, 52):
        sample = retained_pixel_counts(audit, seed, 96)
        old = prior["sunset_configurations_by_arcade_row"]["4"]["palettes"]["2"]
        new = warm["configurations_by_bank9_row"]["4"]["palettes"]["2"]
        changed = {p: {"pixels": count, "old": old[mapping[p]], "new": new[mapping[p]]}
                   for p, count in sample["retained_bank9_pixels_by_source_pen"].items()
                   if old[mapping[p]] != new[mapping[p]]}
        witnesses[seed] = {**sample, "0253_changed_retained_pens": changed,
                           "0253_changed_retained_pixels": sum(v["pixels"] for v in changed.values())}
    assert witnesses[46]["0253_changed_retained_pixels"] > 0

    bands = inventory["layer_a_tiles_by_band"]
    late_tiles = {name: t for n in ("sunset_and_bank1_masonry", "exterior_without_fire", "exterior_with_fire")
                  for name, t in bands[n].items() if t["source_palette_bank"] != 7}
    late_tiles |= {n: t for n, t in bands["first_sunset_overlap"].items() if t["source_palette_bank"] == 22}
    stable = warm["stable_source_pen_mappings"]
    latest = warm["configurations_by_bank9_row"]["4"]
    flame = data["flame_artwork"]
    base, fixture, physical, fire_maps = terrain_model(
        audit, late_tiles, latest, stable, flame, latest["palettes"]["3"])
    assert physical == prior["fire_indexed_patterns"]
    assert all(a["line"] == 3 or not any(a["pen_to_index"].values()) for a in base["assignments"].values())
    assert all(stable[h] == m for h, m in prior["stable_source_pen_mappings"].items())
    shared = read(PRIOR.parent / "midpoint_51_52_requirements.json")["shared_pattern_pens_to_keep_separate"]
    assert len(shared) == 64 and all(stable[h][a] != stable[h][b] for h, pairs in shared.items() for a, b in pairs)

    sky = inventory["layer_b_bank9_conservative_descriptor_union"]
    rocks = {n: t for n, t in bands["exterior_with_fire"].items() if t["source_palette_bank"] == 7}
    carried_rocks = {n: rocks[n] for n in warm["accepted_new_rock_uses"]}
    models, checks, color_quality, write_sets = {}, {}, {}, {}
    blocked = defaultdict(dict)
    retained = {int(s.split("/")[1]) for s in early["retained_prefix_and_overlap_consumers"] if s.startswith("2/")}
    for row in B_STATES:
        key = str(row)
        old = prior["sunset_configurations_by_arcade_row"][key]
        bound = early["checker_fixtures_by_bank9_row"][key]
        initial = deepcopy(old)
        first = initial["palettes"]["2"]
        for pen in visible_early:
            first[mapping[pen]] = hexword(words[row][pen])
        assert all(first[i] == old["palettes"]["2"][i] for i in retained)
        earlier_fixture = {**bound, "tiles": dict(recount(bound["tiles"], source[row], initial))}
        early_check = check_trajectory(earlier_fixture, initial)
        assert early_check["status"] == "accepted"

        later = first.copy()
        for pen in DEFERRED_PENS:
            later[mapping[pen]] = hexword(words[row][pen])
        writes = {i: [a, b] for i, (a, b) in enumerate(zip(first, later, strict=True)) if a != b}
        assert set(writes) == {9, 10}
        assert all(first[mapping[p]] == later[mapping[p]] for p in visible_early)
        assert initial["palettes"]["3"] == base["palettes"]["3"]
        write_sets[row] = {
            "first_sunset_pre_exposure": {i: [a, b] for i, (a, b) in enumerate(zip(
                prior["opaque_prefix_configuration"]["palettes"]["2"], first, strict=True)) if a != b},
            "deferred_sky_after_masonry_release": writes,
            "retained_background_changes": [],
        }
        assert not set(write_sets[row]["first_sunset_pre_exposure"]) & retained

        active_assignments = {n: latest["assignments"][n] for n in sky.keys() | carried_rocks.keys()}
        final = {**base, "palettes": {"2": later, "3": base["palettes"]["3"]},
                 "assignments": base["assignments"] | active_assignments}
        complete_fixture = {**fixture, "tiles": dict(recount(fixture["tiles"] | sky | carried_rocks,
                                                             source[row], final))}
        late_check = check_trajectory(complete_fixture, final)
        assert late_check["status"] == "accepted", {
            state: x["checker"]["errors_by_code"] for state, x in late_check["states"].items()}
        checks[row] = {"first_exposure": early_check, "later_subset": late_check}
        models[row] = {"first_exposure": initial, "later_subset": final}
        color_quality[row] = {
            "sunset": contrast({n: complete_fixture["tiles"][n] for n in sky},
                                               {n: active_assignments[n] for n in sky}, final["palettes"]),
            "rock_subset": contrast(carried_rocks, {n: active_assignments[n] for n in carried_rocks},
                                    final["palettes"]),
        }
        for name in warm["unresolved_rock_uses"]:
            rock = rocks[name]
            indices = stable[rock["indexed_pattern"]]
            for line in (2, 3):
                candidate = {"line": line, "pen_to_index": indices}
                verified = check({"tiles": {name: rock}, "protected_lines": {}},
                                 {"assignments": {name: candidate}, "palettes": final["palettes"]})
                blocked[name].setdefault(row, {})[line] = {
                    "depth": verified, "shade": contrast({name: rock}, {name: candidate}, final["palettes"]),
                    "word_by_pen": {p: final["palettes"][str(line)][i] for p, i in indices.items()},
                }
    for pen in BRIDGES:
        assert len({words[row][pen] for row in B_STATES}) == 1
    assert all(not analysis["clear_order_inversions"]
               for metrics in color_quality.values() for analysis in metrics.values())
    for witness in witnesses.values():
        left = models[4]["first_exposure"]["palettes"]["2"]
        right = models[4]["later_subset"]["palettes"]["2"]
        witness["0254_changed_retained_pixels"] = sum(
            n for pen, n in witness["retained_bank9_pixels_by_source_pen"].items()
            if left[mapping[pen]] != right[mapping[pen]])
        assert witness["0254_changed_retained_pixels"] == 0
    static_or_dynamic_masonry = sorted({i for a in base["assignments"].values() if a["line"] == 3
                                        for i in a["pen_to_index"].values() if i})
    assert set(range(1, 16)) - set(static_or_dynamic_masonry) == {6}
    dynamic = {i for i in range(1, 16)
               if len({models[row]["later_subset"]["palettes"]["2"][i] for row in B_STATES}) > 1}
    for n, t in carried_rocks.items():
        assert not dynamic & set(stable[t["indexed_pattern"]].values())
    assert "A/00BD/007" in blocked and len(blocked) == 49
    assert all(
        stable[rocks[n]["indexed_pattern"]]["14"] == 11 and 11 in dynamic
        for n in ("A/0435/007", "A/0436/007", "A/0437/007"))
    # Saved preceding models are byte-identical to the 0252 input. This
    # replays the last affected joint fixtures with their revised words.
    assert all(c["status"] == "accepted" for c in prior["revised_preceding_checks"].values())

    OUT.mkdir(parents=True, exist_ok=True)
    _, ids, ga, gb = locate_usage(audit, data["regional_evidence"])
    grids = ({i: label(k) for k, i in ids.items()}, ga, gb)
    rows = {r[1]: r for r in rows_for(audit, FIRST)}
    previews = {}
    for x, y, name, stage in (
        (4887, 96, "continuity_before.png", "first_exposure"),
        (4888, 96, "continuity_after.png", "later_subset"),
        (4935, 96, "sunset_and_masonry.png", "later_subset"),
        (5104, 248, "returning_flame_partial.png", "later_subset"),
        (5104, 96, "all_sunset_pens_partial.png", "later_subset"),
    ):
        previews[name] = preview(audit, grids, rows[x], y, "Continuous sunset allocation",
                                 models[rows[x][-2]][stage], flame, fire_maps, OUT / name)
    assert previews["all_sunset_pens_partial.png"]["visible_b_pens"] == list(range(1, 16))
    assert previews["returning_flame_partial.png"]["visible_flame"]
    save(OUT / "transition_verification.json", {
        "input_sha256": {n: sha256(p.read_bytes()).hexdigest() for n, p in paths.items()},
        "0253_recolor_witnesses": witnesses, "safe_writes_by_arcade_sky_row": write_sets,
        "retained_static_rock_pens_before_late_handoff": sorted(visible_early),
        "deferred_sky_pens": sorted(DEFERRED_PENS),
        "pre_exposure_publish_at": {46: 585, 50: 329, 52: 201},
        "release_of_outgoing_masonry_at": {46: 592, 50: 336, 52: 208},
        "old_consumer_evidence": {s: names for s, names in early["retained_prefix_and_overlap_consumers"].items()
                                  if s in ("2/9", "2/10")},
        "opacity_and_y_envelope": early["seed_frontiers"],
        "original_B_owner": prior["bank9_writer"]["arcade_owner"],
        "deferred_conditional_background": early["prior_mixed_background_requirement"],
    })
    save(OUT / "result.json", {
        "status": "safe_sunset_transition_verified_exterior_allocation_partial",
        "coverage_last_normalized_publication": 597, "selected_fit": method,
        "configurations": models, "stable_source_pen_mappings": stable,
        "checks": checks, "shade_checks": color_quality, "unresolved_rock_fixed_line_checks": blocked,
        "accepted_exterior_rock_subset": sorted(carried_rocks), "all_64_separations_pass": True,
        "dynamic_L2_indices_in_checked_rows": sorted(dynamic),
        "approved_fire_patterns": physical, "previews": previews,
        "rock_constraint_summary": {
            "00BD_pen9": stable[rocks["A/00BD/007"]["indexed_pattern"]]["9"],
            "00CD_pen13": stable[rocks["A/00CD/007"]["indexed_pattern"]]["13"],
            "00CD_pen9": stable[rocks["A/00CD/007"]["indexed_pattern"]]["9"],
            "0435_0436_0437_pen14": 11,
            "free_L3_opaque_during_fire": [6],
            "all_L2_opaque_indices_have_B_consumers": sorted(mapping.values()),
            "cave_exterior_aliases": 64,
        },
    })
    print("Safe 592 transition verified for all seeds and three arcade rows")
    print("0253 same-row natural witness recolors", witnesses[46]["0253_changed_retained_pixels"], "retained pixels")
    print("Continuous coverage through 597 | 11 exterior uses tested | 49 remain unresolved")


if __name__ == "__main__":
    main()
