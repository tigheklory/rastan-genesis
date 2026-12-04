#!/usr/bin/env python3
"""Verify the 0249 palette and pattern mappings through midpoint 55."""
from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import sha256

import numpy as np

from audit_r3s1_midpoint_53_54 import CAVE
from check_terrain_palette import check_progressive, check_trajectory
from extend_r3s1_midpoint_52_53 import (
    DISPLAY_X, FIRST, REGIONS, SEEDS, WIDTH, a_frontier, pixel_uses, pose, progression,
    tiles_for, visible,
)
from pack_r3s1_midpoint_53_54_fire import (
    CONSTRAINTS, FIRE, MASONRY, MID_51, MID_52, OUT as PRIOR_LOCAL, WATER, fit_fire,
)
from resolve_r3s1_fire_transition import (
    Audit, JOINT, OUT as PRIOR, animation_fixture, contrast, earlier_models, label,
    locate_usage, occupied, read, rgb_from_arcade, rgb_from_genesis, save, save_preview_pair,
)
import resolve_r3s1_fire_transition as rendering

OUT = PRIOR.parent / "midpoint_54_55"
LEFT, RIGHT = 4352, 4864
OFFSET = DISPLAY_X + WIDTH // 2


def cases(audit, seed, carry=0):
    bias = (seed - FIRST) * 512
    return [r for r in progression(audit.maincpu, seed, carry)
            if LEFT <= bias + r[1] + OFFSET < RIGHT]


def source_inventory(audit, corpus, previous):
    aperture = defaultdict(set)
    b_references = {}
    checks = {}
    for seed in SEEDS:
        rows = cases(audit, seed)
        first, last = (a_frontier(rows[i][1]) for i in (0, -1))
        assert first == previous["boundaries_by_seed"][str(seed)]["last_checked_frontier"] + 1
        samples = []
        for frontier in range(first, last + 1):
            ring = audit.a_ring(seed, frontier)
            # Full-ring opacity covers independently phased B and every A reversal.
            assert np.all(ring), (seed, frontier)
            xs = (np.arange(8 * frontier - 16, 8 * frontier + 166 + WIDTH) + DISPLAY_X) & 511
            columns = audit.logical(np.unique(xs // 8), frontier) + (seed - FIRST) * 64
            for absolute_column in columns:
                record, column = divmod(int(absolute_column), 64)
                aperture[FIRST + record].add(column)
            cropped = ring[:, xs]
            fire_pixels = int(np.count_nonzero(cropped >> 4 == 22))
            assert fire_pixels, (seed, frontier)
            samples.append({"frontier": frontier,
                            "oldest_aperture_column": int(columns.min()),
                            "latest_aperture_column": int(columns.max()),
                            "oldest_resident_column": (seed - FIRST) * 64 + frontier,
                            "fire_pixels_in_conservative_aperture": fire_pixels})
        assert all(b["oldest_aperture_column"] >= a["oldest_aperture_column"]
                   for a, b in zip(samples, samples[1:]))
        checks[str(seed)] = {
            "first_reference": pose(audit, seed, rows[0], 192),
            "last_reference": pose(audit, seed, rows[-1], 192),
            "all_vertical_rows_and_all_physical_columns_opaque": True,
            "fire_reachable_by_envelope_at_every_frontier": True,
            "samples": samples,
        }
        for carry in (-1, 0, 1):
            b_rows = cases(audit, seed, carry)
            initial = 2 * audit.maincpu[0x507C5 + seed]
            background = set()
            for _, _, bx, bn, _, _ in b_rows:
                xs = (np.arange(WIDTH) + bx + DISPLAY_X) & 511
                background.update(map(int, 16 * initial + audit.logical(np.unique(xs // 8), bn)))
            b_references[f"{seed}/{carry}"] = {
                "first_reference": pose(audit, seed, b_rows[0], 192),
                "last_reference": pose(audit, seed, b_rows[-1], 192),
                "palette_reloads": [pose(audit, seed, r, 192) for r in b_rows if r[-1]],
                "source_columns": sorted(background),
                "palette_banks": sorted({audit.b_data["descriptors"][str(c // 16)]["bank"]
                                         for c in background}),
                "visible_pixels": 0,
            }
    tiles, waterfall, _ = tiles_for(audit, corpus, aperture, set())
    assert not waterfall
    old = {int(k): set(v) for k, v in previous["conservative_columns_by_record"].items()}
    owners = {
        str(record): {"incoming": sorted(aperture[record] - old.get(record, set())),
                      "retained": sorted(aperture[record] & old.get(record, set())),
                      "no_longer_exposable": sorted(old.get(record, set()) - aperture[record])}
        for record in sorted(list(old.keys() | aperture.keys()))
    }
    cutoff = min(series["samples"][0]["oldest_aperture_column"] for series in checks.values())
    assert all((int(record) - FIRST) * 64 + col < cutoff
               for record, entry in owners.items() for col in entry["no_longer_exposable"])
    return tiles, checks, b_references, owners


def render(audit, baseline, flame, source_maps):
    _, ids, grid_a, grid_b = locate_usage(audit, read(REGIONS))
    grids = ({i: label(key) for key, i in ids.items()}, grid_a, grid_b)
    seeds = {row[1]: row for row in cases(audit, FIRST)}
    poses = {}
    for name, x, y, phase, title in (
        ("interval_entry", 4176, 192, None, "Midpoint 54 | initializer"),
        ("active_fire", 4456, 248, 1, "Live 55 | mode 8 row 1"),
        ("row_2_at_interval_end", 4687, 248, 2, "Before midpoint 55 | representative mode 8 row 2"),
    ):
        camera = pose(audit, FIRST, seeds[x], y)
        a, _, ax, ay, bx, by = visible(audit, camera)
        assert np.all(a) and np.any(a >> 4 == 22)
        names, uses = pixel_uses(audit, grids, camera, a, ax, ay, bx, by)
        source_row = flame["terrain"]["source_rows"][0 if phase is None else phase + 1]
        arcade = np.zeros((*a.shape, 3), np.uint8)
        native = np.zeros_like(arcade)
        palette = {line: values.copy() for line, values in baseline["palettes"].items()}
        if phase is not None:
            palette["3"][14] = baseline["animated_destinations"]["3/14"]["active_words"][phase]
        for entry in np.unique(a):
            bank, pen = divmod(int(entry), 16)
            info = source_row[pen] if bank == 22 else audit.color(int(entry), "base", "base")
            arcade[a == entry] = rgb_from_arcade(int(info["arcade_xbgr555"], 16))
        for usage in np.unique(uses):
            key = names[usage]
            assignment = baseline["assignments"][key]
            colors = np.zeros((16, 3), np.uint8)
            words = palette[str(assignment["line"])]
            for pen, slot in source_maps.get(key, assignment["pen_to_index"]).items():
                colors[int(pen)] = rgb_from_genesis(int(words[slot], 16))
            mask = uses == usage
            native[mask] = colors[a[mask] & 15]
        save_preview_pair(name, arcade, native, f"{title} | A X/Y {x}/{y}")
        poses[name] = {"pose": camera, "source_mode8_row": phase,
                       "phase_is_conditional": True, "y_is_audit_sample": True,
                       "flame_pixels": int(np.count_nonzero(a >> 4 == 22))}
    return poses


def verify_preceding(configurations, prior_requirements):
    approved, joint, cave, waterfall, req51, req52 = map(
        read, (MASONRY, JOINT, CAVE, WATER, MID_51, MID_52))
    models = earlier_models(approved, joint["candidate"], cave, waterfall, req51, req52)
    checks = {"cave": check_progressive(cave, {
        "configurations": {n: configurations[n] for n in cave["configurations"]},
        "regression": configurations["regression"],
    })}
    for name in ("waterfall", "51_52", "52_53_qualified"):
        fixture = animation_fixture({**models[name][0], "animation_domains": waterfall["animation_domains"],
            "shared_pattern_pens_to_keep_separate": req51["shared_pattern_pens_to_keep_separate"]},
            waterfall["effective_tracks"])
        checks[name] = check_trajectory(fixture, configurations[name])
    checks["53_54"] = check_trajectory(prior_requirements["checker_fixture_with_approved_local_fire_indices"],
                                       configurations["53_54_fire"])
    assert all(check["status"] == "accepted" for check in checks.values())
    return checks, req51["shared_pattern_pens_to_keep_separate"]


def main():
    audit = Audit()
    previous, prior_requirements, corpus, flame = map(
        read, (PRIOR / "result.json", PRIOR_LOCAL / "requirements.json", CONSTRAINTS, FIRE))
    configurations = previous["configurations"]
    baseline = configurations["53_54_fire"]
    stable = previous["stable_source_pen_mappings"]
    tiles, seeds, b_reference, columns = source_inventory(audit, corpus, prior_requirements)
    assert tiles.keys() == baseline["assignments"].keys()
    ordinary = {n: t for n, t in tiles.items() if t["source_palette_bank"] != 22}
    masonry = {n: baseline["assignments"][n] for n in ordinary}
    candidate = {"palettes": deepcopy(baseline["palettes"]), "assignments": deepcopy(masonry)}
    fire, source_maps, phase_check, fixture = fit_fire(audit, candidate, tiles, flame)
    assert candidate == baseline
    assert fire == previous["fire_indexed_patterns"]
    assert source_maps == previous["fire_source_to_cram_slot"]
    prior_checks, shared = verify_preceding(configurations, prior_requirements)
    assert len(stable) == 1471 and len(shared) == 64
    assert all(stable[h][p] != stable[h][q] for h, pairs in shared.items() for p, q in pairs)
    assert all(stable[t["indexed_pattern"]] == source_maps.get(n, candidate["assignments"][n]["pen_to_index"])
               for n, t in tiles.items())
    quality = contrast(ordinary, masonry, baseline["palettes"])
    assert quality["clear_order_inversions"] == 0
    group_words = {}
    for name, tile in ordinary.items():
        ass = masonry[name]
        for pen in tile["arcade_by_pen"]:
            key = f"{tile['source_palette_bank']}/{pen}"
            word = candidate["palettes"][str(ass["line"])][ass["pen_to_index"][pen]]
            assert group_words.setdefault(key, word) == word
    OUT.mkdir(parents=True, exist_ok=True)
    rendering.OUT = OUT
    save(OUT / "requirements.json", {
        "center_x_half_open": [LEFT, RIGHT], "seed_evidence": seeds,
        "layer_a_columns_by_backing_record": columns, "layer_b_independent_reference": b_reference,
        "checkpoint_to_seed_cursor": {str(r): audit.b_prog["checkpoint_to_seed_cursor"][str(r)]
                                      for r in (54, 55, 56)},
        "conditional_mixed_background": previous["conditional_mixed_b_exposure"],
        "tiles": tiles, "checker_fixture": fixture,
        "source_sha256": {p.name: sha256(p.read_bytes()).hexdigest()
                          for p in (PRIOR / "result.json", PRIOR_LOCAL / "requirements.json", CONSTRAINTS, FIRE)},
    })
    save(OUT / "result.json", {
        "status": "verified_offline_ordinary_path",
        "configuration": candidate,
        "transition_cram_changes": {},
        "transition_assignment_changes": {},
        "still_owned_by_flames": ["3/14", "3/15"],
        "new_palette_configurations": 0,
        "new_physical_encodings": 0,
        "stable_source_pen_mappings": stable,
        "flame_indexed_patterns": fire,
        "per_slot_tile_consumers": {k: sorted(v) for k, v in occupied(candidate["assignments"]).items()},
        "counts_by_source_bank": dict(Counter(t["source_palette_bank"] for t in tiles.values())),
        "ordinary_opaque_colors_by_use": {n: t["required_opaque_color_count"] for n, t in ordinary.items()},
        "ordinary_shading": quality, "preserved_group_words": group_words,
        "all_64_cave_exterior_pairs_pass": True,
        "preceding_checks": prior_checks, "mode8_checks": phase_check,
    })
    save(OUT / "preview_poses.json", render(audit, baseline, flame, source_maps))
    print("PASS", len(ordinary), "ordinary and", len(source_maps), "flame uses with unchanged 0249 palette")


if __name__ == "__main__":
    main()
