#!/usr/bin/env python3
"""Inventory the fire-to-sunset overlap and verify bounded partial fits."""
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256

import numpy as np
from PIL import Image, ImageDraw

from check_terrain_palette import check, check_trajectory
from correct_r3s1_masonry import ordered_fit, words_near
from extend_r3s1_midpoint_54_55 import (
    Audit, CONSTRAINTS, DISPLAY_X, FIRE, FIRST, OFFSET, OUT as PREVIOUS, PRIOR,
    PRIOR_LOCAL, REGIONS, SEEDS, WIDTH, a_frontier, contrast, fit_fire, label,
    locate_usage, pixel_uses, pose, progression, read, rgb_from_arcade,
    rgb_from_genesis, save, verify_preceding, visible,
)
from solve_terrain_palette import hexword
from extend_r3s1_midpoint_52_53 import tiles_for

OUT = PREVIOUS.parent / "midpoint_55_56"
LEFT, RIGHT = 4864, 5376
B_STATES = (3, 4, 5)
BANDS = {
    "opaque_prefix": (567, 585),
    "first_sunset_overlap": (586, 591),
    "sunset_and_bank1_masonry": (592, 597),
    "exterior_without_fire": (598, 613),
    "exterior_with_fire": (614, 630),
}


def rows_for(audit, seed, carry=0):
    return [row for row in progression(audit.maincpu, seed, carry)
            if LEFT <= (seed - FIRST) * 512 + row[1] + OFFSET < RIGHT]


def source_inventory(audit, corpus, previous):
    columns = defaultdict(lambda: defaultdict(set))
    evidence, previews = {}, {}
    for seed in SEEDS:
        bias = (seed - FIRST) * 64
        rows = rows_for(audit, seed)
        first, last = (a_frontier(rows[i][1]) for i in (0, -1))
        assert first == previous["seed_evidence"][str(seed)]["samples"][-1]["frontier"] + 1
        samples = []
        for frontier in range(first, last + 1):
            band = next(n for n, (lo, hi) in BANDS.items() if lo <= frontier + bias <= hi)
            ring = audit.a_ring(seed, frontier)
            xs = (np.arange(8 * frontier - 16, 8 * frontier + 166 + WIDTH) + DISPLAY_X) & 511
            sampled = ring[:, xs]
            logical = audit.logical(np.unique(xs // 8), frontier) + bias
            for absolute in logical:
                record, column = divmod(int(absolute), 64)
                columns[band][FIRST + record].add(column)
            counts = np.bincount((sampled >> 4).flatten(), minlength=1)
            histogram = {int(i): int(counts[i]) for i in np.flatnonzero(counts)}
            assert (0 not in histogram) == (band == "opaque_prefix")
            samples.append({"a_publications": frontier, "band": band, "oldest_column": int(logical.min()),
                            "first_resident_column": frontier + bias, "last_resident_column": frontier + bias + 63,
                            "aperture_pixels_by_bank": dict(histogram)})
        assert all(a["oldest_column"] <= b["oldest_column"] for a, b in zip(samples, samples[1:]))
        variants = {}
        for carry in (-1, 0, 1):
            refs = rows_for(audit, seed, carry)
            desc = 2 * audit.maincpu[0x507C5 + seed]
            bank9_columns = set()
            first_exposure = None
            for r in refs:
                an = a_frontier(r[1])
                if not np.any(audit.window_columns(audit.a_ring(seed, an), r[1]) == 0):
                    continue
                if first_exposure is None:
                    first_exposure = pose(audit, seed, r, 192)
                bcols = ((np.arange(WIDTH) + r[2] + DISPLAY_X) & 511) // 8
                bank9_columns.update(map(int, 16 * desc + audit.logical(np.unique(bcols), r[3])))
            assert first_exposure and all(audit.b_data["descriptors"][str(c // 16)]["bank"] == 9
                                          for c in bank9_columns)
            variants[carry] = {"first_exposure_reference_any_y": first_exposure,
                               "first": pose(audit, seed, refs[0], 192), "last": pose(audit, seed, refs[-1], 192),
                               "phase_reloads": [pose(audit, seed, r, 192) for r in refs if r[-1]],
                               "background_source_columns_before_occlusion": sorted(bank9_columns)}
        evidence[str(seed)] = {"samples": samples, "b_reference_by_half_carry": variants}
        if seed == FIRST:
            previews = {r[1]: r for r in rows}
    inventories = {name: tiles_for(audit, corpus, by_record, set())[0]
                   for name, by_record in columns.items()}
    all_b9 = {16 * int(d) + x for d, v in audit.b_data["descriptors"].items() if v["bank"] == 9
              for x in range(16)}
    sky = tiles_for(audit, corpus, {}, all_b9)[0]
    return inventories, evidence, columns, sky, previews


def sky_palette(audit, sky, old_l3):
    """One bank-9 realization, with a common identity map for all tested rows."""
    assignments = {n: {"line": 2, "pen_to_index": t["source_to_fixed_destination_index"]}
                   for n, t in sky.items()}
    planned, phase_fixtures = {}, {}
    for phase in B_STATES:
        entries = {str(i): audit.color(9 * 16 + i, "base", phase) for i in range(16)}
        raw = {p: int(x["arcade_xbgr555"], 16) for p, x in entries.items() if p != "0"}
        representative = {word: p for p, word in raw.items()}
        # Preserve black and the limited invariants in this phase family.
        locked = {"3": 0x024A, "6": 0x0404, "8": 0}
        choices = {p: [(None, target) for target in ([locked[p]] if p in locked else words_near(word))]
                   for word, p in representative.items()}
        result = ordered_fit({p: word for word, p in representative.items()}, choices)
        assert result is not None
        words = ["0x0000", *(hexword(result[representative[raw[str(i)]]][1]) for i in range(1, 16))]
        fixture = {}
        for name, tile in sky.items():
            colors = {p: entries[p]["arcade_xbgr555"] for p in tile["arcade_by_pen"]}
            fixture[name] = {**tile, "arcade_by_pen": colors,
                             "required_opaque_color_count": len(set(colors.values()))}
        palette = {"2": words, "3": old_l3}
        verified = check({"tiles": fixture, "protected_lines": {}},
                         {"palettes": palette, "assignments": assignments})
        quality = contrast(fixture, assignments, palette)
        assert verified["status"] == "accepted" and quality["clear_order_inversions"] == 0
        planned[phase] = {"words": words, "arcade_entries": entries, "checker": verified, "shade_quality": quality}
        phase_fixtures[phase] = fixture
    return planned, phase_fixtures, assignments


def ordinary_tiles(tiles):
    return {n: t for n, t in tiles.items() if t["source_palette_bank"] != 22 or not t["arcade_by_pen"]}


def fit_masonry_sky(inventory, stable, previous, states, sky, sky_assignments):
    trial = {}
    mappings, results = {}, {}
    for name, tile in inventory.items():
        assert tile["source_palette_bank"] == 1 or not tile["arcade_by_pen"]
        mapping = stable[tile["indexed_pattern"]]
        trial[name] = {"line": 3, "pen_to_index": mapping}
    for phase in B_STATES:
        palette = {"2": states[phase]["words"], "3": previous["palettes"]["3"]}
        model = {"palettes": palette, "assignments": trial | sky_assignments}
        checked = check({"tiles": inventory | sky[phase], "protected_lines": {}}, model)
        assert checked["status"] == "accepted"
        assert contrast(inventory, trial, palette)["clear_order_inversions"] == 0
        mappings[phase] = model
        results[phase] = checked
    return mappings, results


def obstruction(inventories, stable, previous, sky):
    exterior = inventories["exterior_with_fire"]
    rocks = {n: t for n, t in exterior.items() if t["source_palette_bank"] == 7}
    old_hashes = {t["indexed_pattern"] for t in rocks.values()} & stable.keys()
    assert len(rocks) == 60 and len(old_hashes) == 49
    # On a single line, slot 13 cannot have one value for pen 9 in BD
    # and a different value for pen 13 in CD. CD needs both in its pixels.
    bd, cd = ("A/00BD/007", "A/00CD/007")
    a, b = (stable[rocks[n]["indexed_pattern"]] for n in (bd, cd))
    assert a["9"] == b["13"] == 13 and b["9"] == 11
    assert rocks[cd]["arcade_by_pen"]["9"] != rocks[cd]["arcade_by_pen"]["13"]
    rock_fire = []
    for n, use in rocks.items():
        mapping = stable.get(use["indexed_pattern"], {})
        if mapping.get("14") == 14:
            rock_fire.append({"use": n, "rock_pen": 14, "stable_index": 14,
                              "arcade_word": use["arcade_by_pen"]["14"]})
    assert len(rock_fire) == 3
    fixed = {"2": sky[4]["words"], "3": previous["palettes"]["3"]}
    early = inventories["first_sunset_overlap"]
    failures = {}
    for name, tile in ordinary_tiles(early).items():
        mapping = stable[tile["indexed_pattern"]]
        line_checks = {}
        for line in (2, 3):
            model = {"palettes": fixed, "assignments": {name: {"line": line, "pen_to_index": mapping}}}
            check_ = check({"tiles": {name: tile}, "protected_lines": {}}, model)
            if check_["status"] == "rejected":
                line_checks[line] = check_["errors"]
        if len(line_checks) == 2:
            failures[name] = line_checks
    assert failures
    return {
        "first_overlap_frozen_palette_blocked_on_both_lines": failures,
        "early_trial_row4_palettes": fixed,
        "exterior_one_line_coherence_conflict": {"uses": [bd, cd], "fixed_slot": 13,
            "pen9_indices": [a["9"], b["9"]], "pen13_index_in_00CD": b["13"],
            "different_source_colors_in_00CD": {p: rocks[cd]["arcade_by_pen"][p] for p in ("9", "13")}},
        "rock_static_14_vs_fire_animated_14": rock_fire,
        "rock_uses": len(rocks), "already_encoded_rock_hashes": len(old_hashes),
        "unmapped_exterior_hashes": sorted({t["indexed_pattern"] for t in rocks.values()} - stable.keys()),
        "sky_word_invariant_slots_for_checked_rows": [i for i in range(1, 16)
                  if len({s["words"][i] for s in sky.values()}) == 1],
    }


def render(audit, rows, flame, prefix, middle, source_maps):
    _, ids, ga, gb = locate_usage(audit, read(REGIONS))
    grids = ({i: label(key) for key, i in ids.items()}, ga, gb)
    cases = (
        ("retained_fire", 4688, 248, 1, prefix,
         "Verified prefix | retained fire | mode 8 row 1"),
        ("sunset_and_masonry", 4935, 96, None, middle[4],
         "Verified isolated band | sunset row 4 and retained masonry"),
        ("first_sunset_source", 4849, 192, None, None,
         "Arcade evidence | first forward-reference exposure"),
        ("exterior_fire_sunset_source", 5104, 248, 1, None,
         "Arcade evidence | unresolved shared rocks, fire and sunset"),
        ("all_sunset_pens_source", 5104, 96, None, None,
         "Arcade evidence | all 15 sunset pens visible at this pose"),
    )
    evidence = {}
    for name, x, y, phase, model, title in cases:
        p = pose(audit, FIRST, rows[x], y)
        a, b, ax, ay, bx, by = visible(audit, p)
        names, uses = pixel_uses(audit, grids, p, a, ax, ay, bx, by)
        entries = np.where(a != 0, a, b)
        source_fire = flame["terrain"]["source_rows"][0 if phase is None else 1 + phase]
        arcade = np.zeros((*a.shape, 3), np.uint8)
        for k in np.unique(entries):
            k = int(k)
            info = source_fire[k & 15] if k >> 4 == 22 else audit.color(k, "base", p["bank9_row"])
            arcade[entries == k] = rgb_from_arcade(int(info["arcade_xbgr555"], 16))
        images = [("Original arcade", arcade)]
        b_pens = sorted(map(int, np.unique(b[a == 0] & 15)))
        rock_slot_14_pixels = {
            names[i]: int(np.count_nonzero((a == 0x7E) & (uses == i)))
            for i in np.unique(uses) if names[i].endswith("/007") and np.any((a == 0x7E) & (uses == i))}
        fire_pixels = int(np.count_nonzero(a >> 4 == 22))
        if model:
            native = np.zeros_like(arcade)
            palette = {line: values.copy() for line, values in model["palettes"].items()}
            if phase is not None:
                palette["3"][14] = model["animated_destinations"]["3/14"]["active_words"][phase]
            for usage in np.unique(uses):
                key = names[usage]
                ass = model["assignments"][key]
                rgb = np.zeros((16, 3), np.uint8)
                for pen, slot in source_maps.get(key, ass["pen_to_index"]).items():
                    rgb[int(pen)] = rgb_from_genesis(int(palette[str(ass["line"])][slot], 16))
                mask = uses == usage
                native[mask] = rgb[entries[mask] & 15]
            images.append(("Genesis offline candidate", native))
        canvas = Image.new("RGB", (640 * len(images), 524), "#171e27")
        draw = ImageDraw.Draw(canvas)
        draw.text((8, 6), f"{title} | A X/Y {x}/{y}", fill="white")
        for col, (heading, pixels) in enumerate(images):
            draw.text((640 * col + 8, 24), heading, fill="white")
            canvas.paste(Image.fromarray(pixels).resize((640, 480), Image.Resampling.NEAREST),
                         (640 * col, 44))
        canvas.save(OUT / f"{name}.png")
        evidence[name] = {"pose": p, "mode8_active_row_sample": phase, "sunset_pens": b_pens,
                          "sunset_pixels": int(np.count_nonzero(a == 0)), "fire_pixels": fire_pixels,
                          "rock_coherence_witness_pixels": {n: int(np.count_nonzero(uses == ids[
                              ("A", int(n.split("/")[1], 16), 7)])) for n in ("A/00BD/007", "A/00CD/007")},
                          "visible_rock_source_pen14_pixels": rock_slot_14_pixels,
                          "verified_genesis_comparison": model is not None}
    assert evidence["sunset_and_masonry"]["sunset_pixels"] > 0
    assert evidence["retained_fire"]["fire_pixels"] > 0
    late = evidence["exterior_fire_sunset_source"]
    assert late["sunset_pixels"] and late["fire_pixels"] and late["visible_rock_source_pen14_pixels"]
    assert all(late["rock_coherence_witness_pixels"].values())
    assert evidence["all_sunset_pens_source"]["sunset_pens"] == list(range(1, 16))
    return evidence


def main():
    audit = Audit()
    inherited, req55, old, req54, corpus, flame = map(read, (
        PRIOR / "result.json", PREVIOUS / "requirements.json", PREVIOUS / "result.json",
        PRIOR_LOCAL / "requirements.json", CONSTRAINTS, FIRE))
    previous = old["configuration"]
    mapping = old["stable_source_pen_mappings"]
    assert inherited["stable_source_pen_mappings"] == mapping
    assert previous == inherited["configurations"]["53_54_fire"]
    inventories, evidence, columns, b9, rows = source_inventory(audit, corpus, req55)
    stable = mapping.copy()
    for t in b9.values():
        indices = t["source_to_fixed_destination_index"]
        assert stable.setdefault(t["indexed_pattern"], indices) == indices
    states, b_fixtures, b_assignments = sky_palette(audit, b9, previous["palettes"]["3"])
    prefix_inventory = inventories["opaque_prefix"]
    prefix = {"palettes": deepcopy(previous["palettes"]), "assignments": {
        n: deepcopy(previous["assignments"][n]) for n in ordinary_tiles(prefix_inventory)}}
    fire_bytes, source_maps, prefix_check, fixture = fit_fire(audit, prefix, prefix_inventory, flame)
    assert all(previous["assignments"][n] == a for n, a in prefix["assignments"].items())
    assert fire_bytes == inherited["fire_indexed_patterns"]
    middle, middle_checks = fit_masonry_sky(inventories["sunset_and_bank1_masonry"], stable, previous,
                                             states, b_fixtures, b_assignments)
    earlier, shared = verify_preceding(inherited["configurations"], req54)
    earlier["54_55"] = check_trajectory(req55["checker_fixture"], previous)
    assert all(check_["status"] == "accepted" for check_ in earlier.values())
    assert len(shared) == 64 and all(stable[h][p] != stable[h][q] for h, pairs in shared.items()
                                     for p, q in pairs)
    assert all(stable[h] == m for h, m in mapping.items())
    conflicts = obstruction(inventories, stable, previous, states)
    OUT.mkdir(parents=True, exist_ok=True)
    union = set().union(*(set(uses) for uses in inventories.values()))
    prior_uses = previous["assignments"].keys()
    save(OUT / "requirements.json", {
        "center_x_half_open": [LEFT, RIGHT], "normalized_seed46_frontier_ranges": BANDS,
        "layer_a_frontier_and_b_reference_evidence": evidence,
        "layer_a_backing_columns": {band: {r: sorted(c) for r, c in selection.items()}
                                    for band, selection in columns.items()},
        "layer_a_tiles_by_band": inventories, "layer_b_bank9_conservative_descriptor_union": b9,
        "layer_a_use_change": {"retained": sorted(union & prior_uses), "incoming": sorted(union - prior_uses),
                               "no_longer_exposable": sorted(prior_uses - union)},
        "background_state_scope": "Row 4 on all unit-step references. Rows 3 and 5 check hold/lead "
                                  "alternatives. Independent reverse lead/lag reachability is unresolved.",
        "prior_mixed_background_requirement": inherited["conditional_mixed_b_exposure"],
        "source_sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in (
            PRIOR / "result.json", PREVIOUS / "requirements.json", PREVIOUS / "result.json",
            CONSTRAINTS, FIRE)},
        "opaque_prefix_checker_fixture": fixture,
    })
    previews = render(audit, rows, flame, prefix, middle, source_maps)
    save(OUT / "result.json", {
        "status": "verified_opaque_prefix_and_isolated_sunset_band_exterior_overlap_open",
        "opaque_prefix_palette": prefix, "opaque_prefix_animation_check": prefix_check,
        "isolated_masonry_sky_models_by_sunset_row": middle, "sky_rows": states,
        "isolated_masonry_sky_checks": middle_checks,
        "isolated_masonry_sky_cram_changes_from_0250": {
            phase: {f"2/{i}": [old, new] for i, (old, new)
                    in enumerate(zip(previous["palettes"]["2"], row["words"])) if old != new}
            for phase, row in states.items()
        },
        "bank9_ownership": {"owner": "arcade_$055C22_$059DE8", "mapping": "identity",
                            "row_change": "stall retains last row, no independent clock",
                            "opacity_deadline_normalized": 586},
        "stable_source_pen_mappings": stable,
        "sky_new_hashes": len(stable) - len(mapping),
        "all_64_cave_exterior_separations_pass": True,
        "earlier_configurations": earlier, "obstructions": conflicts,
        "preview_poses": previews,
    })
    print("PASS prefix 567–585 and isolated sunset band 592–597 on seed 46")
    print("OPEN 586–591 and 598–630", len(conflicts["first_overlap_frozen_palette_blocked_on_both_lines"]),
          "early masonry failures with frozen words, rock count", conflicts["rock_uses"])


if __name__ == "__main__":
    main()
