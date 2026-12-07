#!/usr/bin/env python3
"""Audit the ordinary-path R3-S1 terrain between midpoints 56 and 57."""
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256

import numpy as np
from PIL import Image, ImageDraw

from check_terrain_palette import check_trajectory
from extend_r3s1_midpoint_55_56 import (
    Audit, B_STATES, CONSTRAINTS, DISPLAY_X, FIRE, FIRST, OFFSET, REGIONS, SEEDS, WIDTH,
    a_frontier, contrast, label, locate_usage, pose, progression, read,
    rgb_from_arcade, rgb_from_genesis, save, visible,
)
from extend_r3s1_midpoint_52_53 import pixel_uses, tiles_for
from optimize_r3s1_flames import packed
from pack_r3s1_midpoint_53_54_fire import fit_fire
from reconcile_r3s1_masonry_staging import OUT as PREVIOUS
from resolve_r3s1_exterior_continuity import recount

OUT = PREVIOUS.parent / "midpoint_56_57"
LEFT, RIGHT = 5376, 5888


def interval(audit, corpus, grid_a, use_names, *, left=LEFT, right=RIGHT, include_bank10=False,
             seeds=SEEDS, forward_rows=progression):
    a_columns = defaultdict(set)
    b_columns = set()
    paths = {}
    previews = {}
    for seed in seeds:
        bias = (seed - FIRST) * 64
        forward = {carry: [row for row in forward_rows(audit.maincpu, seed, carry)
                           if left <= bias * 8 + row[1] + OFFSET < right]
                   for carry in (-1, 0, 1)}
        lo, hi = (a_frontier(forward[0][i][1]) for i in (0, -1))
        assert lo + bias == a_frontier(left - OFFSET)
        part = []
        for n in range(lo, hi + 1):
            # Same latched-lock aperture and full Y coverage as 0258.
            xs = (np.arange(8 * n - 16, 8 * n + 166 + WIDTH) + DISPLAY_X) & 511
            ring = audit.a_ring(seed, n)
            visible_a = ring[:, xs]
            logical = audit.logical(np.unique(xs // 8), n)
            uses = set()
            for column in logical:
                record, local = divmod(int(column), 64)
                a_columns[seed + record].add(local)
                uses.update(use_names[int(i)] for i in grid_a[seed + record][:, local])
            part.append({"a_publication": n,
                         "banks": sorted(map(int, np.unique(visible_a >> 4))),
                         "opaque": bool(np.all(visible_a)), "a_uses": sorted(uses)})
        desc = 2 * audit.maincpu[0x507C5 + seed]
        b_reference = set()
        b_full_rings = set()
        for rows in forward.values():
            for row in rows:
                b_full_rings.update(range(16 * desc + row[3], 16 * desc + row[3] + 64))
                if np.all(audit.window_columns(audit.a_ring(seed, a_frontier(row[1])), row[1])):
                    continue
                bx = ((np.arange(WIDTH) + row[2] + DISPLAY_X) & 511) // 8
                b_reference.update(map(int, 16 * desc + audit.logical(np.unique(bx), row[3])))
        # The existing ordinary-path descriptor union already covers all bank 9,
        # including parallax reversal and the seam of the forward witnesses.
        b_columns.update(b_full_rings)
        paths[str(seed)] = {"a_samples": part, "reference_B_columns": sorted(b_reference),
                            "guarded_B_ring_columns": sorted(b_full_rings),
                            "reference_sky_rows": sorted({row[4] for rows in forward.values() for row in rows}),
                            "first": pose(audit, seed, forward[0][0], 192),
                            "last": pose(audit, seed, forward[0][-1], 192)}
        if seed == FIRST:
            previews = {row[1]: row for row in forward[0]}
    b_banks = {audit.b_data["descriptors"][str(c // 16)]["bank"] for c in b_columns}
    assert b_banks == {9} or (include_bank10 and b_banks == {9, 10}), b_banks
    all_sunset = {16 * int(d) + x for d, v in audit.b_data["descriptors"].items() if v["bank"] == 9
                  for x in range(16)}
    a_tiles, _, _ = tiles_for(audit, corpus, a_columns, set())
    b_tiles, _, _ = tiles_for(audit, corpus, {}, all_sunset | (b_columns if include_bank10 else set()))
    return a_tiles, b_tiles, paths, a_columns, previews


def candidate(audit, inherited, a, b, stable, shared, flame):
    checks, models, deltas, shades = {}, {}, {}, {}
    for row in B_STATES:
        original = inherited[str(row)]
        model = deepcopy(original)
        additions = {}
        for n, tile in a.items():
            if n in model["assignments"]:
                continue
            mapping = stable[tile["indexed_pattern"]]
            assert tile["source_palette_bank"] == 7 or not tile["arcade_by_pen"]
            additions[n] = {"line": 3, "pen_to_index": mapping}
        model["assignments"].update(additions)
        assert model["palettes"] == original["palettes"]
        assert all(model["assignments"][n] == ass for n, ass in original["assignments"].items())
        sky = {p: int(audit.color(144+p, "base", row)["arcade_xbgr555"], 16) for p in range(1, 16)}
        tiles = dict(recount(a | b, sky, model))
        live = {"palettes": deepcopy(model["palettes"]), "assignments": {
            n: model["assignments"][n] for n in tiles if not n.endswith("/016") or
            not tiles[n]["arcade_by_pen"]}}
        _, source_maps, _, fixture = fit_fire(audit, live, tiles, flame)
        fixture["shared_pattern_pens_to_keep_separate"] = shared
        assert live["palettes"] == original["palettes"]
        for key in ("animation_domains", "animated_destinations", "geographical_writes"):
            assert live[key] == original[key]
        assert all(ass == model["assignments"][n] for n, ass in live["assignments"].items())
        checks[row] = check_trajectory(fixture, live)
        assert checks[row]["status"] == "accepted", checks[row]["trajectory_errors"]
        rocks = {n: t for n, t in a.items() if t["source_palette_bank"] == 7 and t["arcade_by_pen"]}
        shades[row] = contrast(rocks, {n: model["assignments"][n] for n in rocks}, model["palettes"])
        assert shades[row]["clear_order_inversions"] == 0
        models[row], deltas[row] = model, additions
    return models, deltas, checks, shades, source_maps


def terrain_pixels(audit, grids, camera, model, flame, fire_maps):
    a, b, ax, ay, bx, by = visible(audit, camera)
    entries = np.where(a != 0, a, b)
    names, uses = pixel_uses(audit, grids, camera, a, ax, ay, bx, by)
    arcade, genesis = (np.zeros((*a.shape, 3), np.uint8) for _ in range(2))
    for entry in np.unique(entries):
        k = int(entry)
        color = (flame["terrain"]["source_rows"][2][k & 15] if k >> 4 == 22
                 else audit.color(k, "base", camera["bank9_row"]))
        arcade[entries == entry] = rgb_from_arcade(int(color["arcade_xbgr555"], 16))
    palettes = deepcopy(model["palettes"])
    palettes["3"][14] = model["animated_destinations"]["3/14"]["active_words"][1]
    counts = {}
    for use in np.unique(uses):
        name = names[int(use)]
        mask = uses == use
        ass = model["assignments"][name]
        words = palettes[str(ass["line"])]
        mapping = fire_maps.get(name, ass["pen_to_index"])
        lut = np.zeros((16, 3), np.uint8)
        for p, index in mapping.items():
            lut[int(p)] = rgb_from_genesis(int(words[index], 16))
        genesis[mask] = lut[entries[mask] & 15]
        counts[name] = int(mask.sum())
    return arcade, genesis, counts, entries, uses


def panel(audit, grids, camera, model, flame, fire_maps, new_uses, filename, *, output_dir=OUT):
    arcade, genesis, counts, _, _ = terrain_pixels(audit, grids, camera, model, flame, fire_maps)
    w, h = arcade.shape[1], arcade.shape[0]
    sheet = Image.new("RGB", (2*w, h+40), "#171e27")
    draw = ImageDraw.Draw(sheet)
    draw.text((8, 5), f"R3-S1 · native pixels · camera {tuple(camera['a_scroll'])} · sunset row {camera['bank9_row']}",
              fill="white")
    for i, (caption, pixels) in enumerate((("Original arcade", arcade), ("Genesis · 0258 palette extended", genesis))):
        draw.text((i*w+8, 22), caption, fill="white")
        sheet.paste(Image.fromarray(pixels), (i*w, 40))
    sheet.save(output_dir / filename)
    return {"pose": camera, "visible_incoming_opaque_pixels": {n: counts[n] for n in counts.keys() & new_uses}}


def main():
    audit = Audit()
    corpus = read(CONSTRAINTS)
    baseline = read(PREVIOUS / "result.json")
    _, ids, ga, gb = locate_usage(audit, read(REGIONS))
    grids = ({i: label(k) for k, i in ids.items()}, ga, gb)
    a, b, paths, columns, previews = interval(audit, corpus, ga, grids[0])
    late = baseline["verified_exterior_configurations"]["4"]["configuration"]["assignments"]
    incoming = {n: t for n, t in a.items() if n not in late and t["arcade_by_pen"]}
    OUT.mkdir(parents=True, exist_ok=True)
    save(OUT / "requirements.json", {
        "midpoint_center_x_half_open": [LEFT, RIGHT],
        "baseline_sha256": sha256((PREVIOUS / "result.json").read_bytes()).hexdigest(),
        "seed_paths": paths, "layer_a_conservative_source_columns": {r: sorted(c) for r, c in columns.items()},
        "layer_a_uses": a, "layer_b_bank9_descriptor_union": b, "incoming_unassigned_opaque": incoming,
    })
    print("Last frontiers", {s: p["last"]["a_publications"] for s, p in paths.items()})
    print("A/B uses:", len(a), len(b), "Incoming opaque:", list(incoming))
    print("A banks across seeds", sorted({bank for p in paths.values() for s in p["a_samples"] for bank in s["banks"]}))
    stable = read(PREVIOUS / "index_trial.json")["physical_mappings"]
    shared = read(OUT.parent / "midpoint_51_52_requirements.json")["shared_pattern_pens_to_keep_separate"]
    assert len(shared) == 64 and all(stable[h][p] != stable[h][q] for h, pairs in shared.items() for p, q in pairs)
    flame = read(FIRE)
    inherited = {row: value["configuration"] for row, value in baseline["verified_exterior_configurations"].items()}
    models, additions, checks, shade, fire_maps = candidate(audit, inherited, a, b, stable, shared, flame)
    assert all(a == additions[4] for a in additions.values())
    assert all(model["palettes"]["3"] == models[4]["palettes"]["3"] for model in models.values())
    for name, tile in a.items():
        if tile["source_palette_bank"] == 22:
            continue
        assignments = [model["assignments"][name] for model in models.values()]
        assert all(ass == assignments[0] for ass in assignments)
        assert assignments[0]["pen_to_index"] == stable[tile["indexed_pattern"]]
        line = str(assignments[0]["line"])
        for index in assignments[0]["pen_to_index"].values():
            assert all(model["palettes"][line][index] == models[4]["palettes"][line][index]
                       for model in models.values())
    pattern_proof = {}
    for name, tile in incoming.items():
        raw = audit.patterns[corpus["uses"][name]["arcade_tile_code"]]
        mapping = additions[4][name]["pen_to_index"]
        lut = np.array([mapping.get(str(i), 0) for i in range(16)], np.uint8)
        assert sha256(packed(raw)).hexdigest() == tile["indexed_pattern"]
        assert np.array_equal(raw == 0, lut[raw] == 0)
        pattern_proof[name] = {"hash": tile["indexed_pattern"],
                               "existing_map": mapping, "packed_4bpp_sha256": sha256(packed(lut[raw])).hexdigest()}
    timing = {}
    for seed, p in paths.items():
        samples = p["a_samples"]
        prior_frontier = samples[0]["a_publication"] - 1
        xs = (np.arange(8 * prior_frontier - 16, 8 * prior_frontier + 166 + WIDTH) + DISPLAY_X) & 511
        previous_names = set()
        for col in audit.logical(np.unique(xs // 8), prior_frontier):
            record, local = divmod(int(col), 64)
            previous_names.update(grids[0][int(i)] for i in ga[int(seed) + record][:, local])
        assert not incoming.keys() & previous_names
        timing[seed] = {
            "first_incoming_by_use": {n: min(s["a_publication"] for s in samples if n in s["a_uses"])
                                      for n in incoming if any(n in s["a_uses"] for s in samples)},
            "retained_opaque_in_first_aperture": sorted(n for n in previous_names & set(samples[0]["a_uses"])
                                                        if n in a and a[n]["arcade_by_pen"]),
            "first_bank1_inaccessible": max(s["a_publication"] for s in samples if 1 in s["banks"]) + 1,
            "flame_bank_still_in_final_aperture": 22 in samples[-1]["banks"],
        }
    images = {}
    last = paths[str(FIRST)]["last"]["a_scroll"][0]
    sky_reload, = [x for x, row in previews.items() if row[-1]]
    for name, x, y in (("entry_overlap.png", min(previews), 248),
                       ("before_arcade_sunset_reload.png", sky_reload - 1, 248),
                       ("after_arcade_sunset_reload.png", sky_reload, 248),
                       ("exterior_at_midpoint57.png", last, 248)):
        cam = pose(audit, FIRST, previews[x], y)
        images[name] = panel(audit, grids, cam, models[cam["bank9_row"]], flame, fire_maps, incoming, name)
    if not images["exterior_at_midpoint57.png"]["visible_incoming_opaque_pixels"]:
        raise ValueError("The representative ending pose must show incoming artwork")
    save(OUT / "result.json", {
        "status": "ordinary_path_offline_pass",
        "checked_through_publication": {s: p["last"]["a_publications"] for s, p in paths.items()},
        "changed_geographical_cram_words": {},
        "additional_physical_encodings": 0,
        "added_assignments_by_sunset_row": additions,
        "configurations_by_sunset_row": models,
        "checker_by_sunset_row": checks,
        "exterior_shading_by_sunset_row": shade,
        "incoming_pattern_proof": pattern_proof, "static_handoff_proof": timing,
        "preview_witnesses": images,
    })
    print("Verified all 21 sunset/fire cases. No CRAM word changes or new encodings.")


if __name__ == "__main__":
    main()
