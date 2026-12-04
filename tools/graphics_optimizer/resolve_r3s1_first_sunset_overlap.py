#!/usr/bin/env python3
"""Fit the first bank-9 exposure without changing the verified masonry encoding."""
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
from itertools import permutations

import numpy as np
from PIL import Image, ImageDraw

from check_terrain_palette import check_progressive, check_trajectory
from correct_r3s1_masonry import ordered_fit, words_near
from extend_r3s1_midpoint_54_55 import (
    CAVE, CONSTRAINTS, JOINT, MASONRY, MID_51, MID_52, WATER, animation_fixture, earlier_models, occupied,
)
from extend_r3s1_midpoint_55_56 import (
    Audit, B_STATES, DISPLAY_X, FIRE, FIRST, OUT as STUDY, PREVIOUS, PRIOR, PRIOR_LOCAL,
    REGIONS, SEEDS, WIDTH, contrast, fit_fire, label, locate_usage,
    pixel_uses, pose, read, rgb_from_arcade, rgb_from_genesis, rows_for, save,
    verify_preceding, visible,
)
from solve_terrain_palette import distance, hexword, lab

OUT = STUDY.parent / "first_sunset_overlap"
ROCK_WORD = 0x290A
FIRST_SUNSET = 586
LAST_FRONTIER = 597


def exposure(audit, grids, sky):
    """Bound B horizontal residency independently using holes and shared Y.

    Each bank-9 source column can appear at any X in the envelope. A and B
    share Y ($055B28/$055B32), so an opaque A row excludes that B source row.
    """
    names, _, grid_b = grids
    bands, union_y = {}, set()
    for seed in SEEDS:
        bias = (seed - FIRST) * 64
        samples = {}
        for frontier in range(FIRST_SUNSET - bias - 1, LAST_FRONTIER - bias + 1):
            xs = (np.arange(8 * frontier - 16, 8 * frontier + 166 + WIDTH) + DISPLAY_X) & 511
            holes = np.flatnonzero(np.any(audit.a_ring(seed, frontier)[:, xs] == 0, axis=1))
            assert bool(len(holes)) == (frontier + bias >= FIRST_SUNSET)
            samples[frontier] = list(map(int, holes))
            union_y.update(samples[frontier])
        bands[seed] = {"last_opaque_publication": FIRST_SUNSET - bias - 1,
                       "first_possible_exposure": FIRST_SUNSET - bias,
                       "last_checked_publication": LAST_FRONTIER - bias,
                       "hole_y_by_publication": samples}
    visible_sky = defaultdict(set)
    palette_rows = np.array(sorted(union_y))
    for col, pixels in audit.b_columns.items():
        if audit.b_data["descriptors"][str(col // 16)]["bank"] != 9:
            continue
        for row in palette_rows:
            name = names[grid_b[col][row // 8]]
            visible_sky[name].update(map(int, pixels[row] & 15))
    pens = set().union(*visible_sky.values())
    # Check the entire opaque pen set of each eligible tile, including parts
    # that might be masked. No eligible tile needs the two deferred pens.
    whole_tile_pens = {int(p) for name in visible_sky for p in sky[name]["arcade_by_pen"]}
    assert pens == whole_tile_pens == set(range(1, 16)) - {10, 11}
    return set(visible_sky), visible_sky, pens, bands


def choose_permutation(visible_pens, pinned, free):
    mapping = pinned.copy()
    free = set(free)
    for pen in sorted(visible_pens - mapping.keys()):
        if pen in free:
            mapping[pen] = pen
            free.remove(pen)
    for pen, index in zip(sorted(visible_pens - mapping.keys()), sorted(free), strict=True):
        mapping[pen] = index
    for pen, index in zip(sorted(set(range(1, 16)) - visible_pens),
                          sorted(set(range(1, 16)) - set(mapping.values())), strict=True):
        mapping[pen] = index
    assert set(mapping.values()) == set(range(1, 16))
    return mapping


def fit_sunset(audit, sky, visible_pens, baseline, protected):
    # Preserve the old shades where the adjoining brick and mountain artwork
    # overlap. L2:14 is given a rock-compatible static shade as lookahead;
    # the later exterior line assignment is outside this fit.
    l2 = baseline["palettes"]["2"]
    protected_indices = {int(slot.split("/")[1]) for slot in protected if slot.startswith("2/")}
    assert protected_indices == {1, 2, 3, 9, 10, 12}
    free = set(range(1, 16)) - protected_indices
    rock_options = [w for w in words_near(ROCK_WORD)
                    if lab(int(l2[12], 16), True)[0] < lab(w, True)[0] < lab(int(l2[2], 16), True)[0]][:4]
    source = {row: {str(p): audit.color(144 + p, "base", row) for p in range(16)}
              for row in B_STATES}
    def assignments_for(mapping):
        return {name: {"line": 2, "pen_to_index": {p: mapping[int(p)] for p in t["arcade_by_pen"]}}
                for name, t in sky.items()}
    plans = []
    # L2:10 is masonry green and creates false mountain highlights. Try
    # sharing the two neutral grays while retaining all of the masonry words.
    for pen2, pen3 in permutations((1, 2, 9), 2):
        if l2[pen2] == l2[pen3]:
            continue
        for rock_word in rock_options:
            pinned = {2: pen2, 3: pen3, 4: 14, 5: 12, 8: 3}
            mapping = choose_permutation(visible_pens, pinned, free - {14})
            locked = {str(p): int(l2[i], 16) for p, i in pinned.items() if i in protected_indices}
            locked["4"] = rock_word
            planned, fixtures, metrics = {}, {}, {}
            assignments = assignments_for(mapping)
            for row in B_STATES:
                colors = {str(p): int(source[row][str(p)]["arcade_xbgr555"], 16) for p in visible_pens}
                representatives = {w: p for p, w in colors.items()}
                words = ordered_fit(
                    {p: w for w, p in representatives.items()},
                    {p: [(None, value) for value in ([locked[p]] if p in locked else words_near(w))]
                        for w, p in representatives.items()})
                if words is None:
                    break
                fitted = l2.copy()
                for p, raw in colors.items():
                    fitted[mapping[int(p)]] = hexword(words[representatives[raw]][1])
                assert all(fitted[i] == l2[i] for i in protected_indices)
                palettes = {"2": fitted, "3": baseline["palettes"]["3"]}
                tiles = {}
                for name, t in sky.items():
                    arcade = {p: source[row][p]["arcade_xbgr555"] for p in t["arcade_by_pen"]}
                    tiles[name] = {**t, "arcade_by_pen": arcade, "allowed_lines": [2, 3],
                        "required_opaque_color_count": len(set(arcade.values())),
                        "source_to_fixed_destination_index": assignments[name]["pen_to_index"]}
                quality = contrast(tiles, assignments, palettes)
                if quality["clear_order_inversions"]:
                    break
                planned[row], fixtures[row], metrics[row] = palettes, tiles, quality
            if len(planned) != len(B_STATES):
                continue
            score = (sum(m["mean_absolute_log_luminance_ratio_error"] for m in metrics.values()) / len(metrics)
                     + 0.002 * distance(ROCK_WORD, rock_word, True),
                     max(m["mean_delta_e00"] for m in metrics.values()),
                     -sum(p == i for p, i in mapping.items()))
            plans.append((score, mapping, planned, fixtures, metrics, rock_word))
    if not plans:
        raise ValueError("No joint sunset allocation preserves the retained masonry and tile contrast")
    score, mapping, palettes, fixtures, metrics, rock_word = min(plans, key=lambda t: t[0])
    return mapping, palettes, fixtures, metrics, assignments_for(mapping), {
        "valid_joint_trials": len(plans), "chosen_rank": score,
        "rock_lookahead_word_at_L2_14": hexword(rock_word),
        "shared_no_write_slots": sorted(protected_indices & {mapping[p] for p in visible_pens}),
        "sunset_source_rows": source,
    }


def preview(audit, grids, rows, model, art, source_maps):
    data = {}
    for x, y, phase, filename in (
        (4849, 192, 0, "sunset_first_exposure"),
        (4880, 96, 1, "sunset_overlap"),
        (4935, 96, 2, "before_exterior"),
    ):
        p = pose(audit, FIRST, rows[x], y)
        a, b, ax, ay, bx, by = visible(audit, p)
        entries = np.where(a != 0, a, b)
        names, usages = pixel_uses(audit, grids, p, a, ax, ay, bx, by)
        assert np.any(a == 0) and p["bank9_row"] == 4
        arcade = np.zeros((*a.shape, 3), np.uint8)
        genesis = np.zeros_like(arcade)
        fire_colors = art["terrain"]["source_rows"][phase + 1]
        for i in np.unique(entries):
            source = fire_colors[int(i) & 15] if i >> 4 == 22 else audit.color(int(i), "base", 4)
            arcade[entries == i] = rgb_from_arcade(int(source["arcade_xbgr555"], 16))
        palettes = deepcopy(model["palettes"])
        palettes["3"][14] = model["animated_destinations"]["3/14"]["active_words"][phase]
        for i in np.unique(usages):
            name = names[i]
            ass = model["assignments"][name]
            table = np.zeros((16, 3), np.uint8)
            for p_, index in source_maps.get(name, ass["pen_to_index"]).items():
                table[int(p_)] = rgb_from_genesis(int(palettes[str(ass["line"])][index], 16))
            mask = usages == i
            genesis[mask] = table[entries[mask] & 15]
        sheet = Image.new("RGB", (1280, 524), "#171e27")
        draw = ImageDraw.Draw(sheet)
        draw.text((8, 6), f"First sunset | A X/Y {x}/{y} | row 4 | mode-8 sample {phase}", fill="white")
        for col, (heading, pic) in enumerate((("Original arcade", arcade), ("Genesis candidate", genesis))):
            draw.text((col * 640 + 8, 24), heading, fill="white")
            sheet.paste(Image.fromarray(pic).resize((640, 480), Image.Resampling.NEAREST), (col * 640, 44))
        sheet.save(OUT / f"{filename}.png")
        data[filename] = {"pose": p, "fire_mode8_valuation": phase, "sunset_pixels": int(np.sum(a == 0))}
    return data


def permute_cave(configurations, stable, mapping):
    """Reindex early L2 and its CRAM together, retaining every rendered word."""
    approved, joint, cave, waterfall, req51, req52 = map(
        read, (MASONRY, JOINT, CAVE, WATER, MID_51, MID_52))
    base_fixtures = earlier_models(approved, joint["candidate"], cave, waterfall, req51, req52)
    for name in ("waterfall", "51_52", "52_53_qualified"):
        source = base_fixtures[name][0]
        base_fixtures[name] = (animation_fixture({
            **source, "animation_domains": waterfall["animation_domains"],
            "shared_pattern_pens_to_keep_separate": req51["shared_pattern_pens_to_keep_separate"],
        }, waterfall["effective_tracks"]), None)
    remapped = deepcopy(configurations)
    fixtures, reindexed = {}, {}
    for name, (fixture, _) in base_fixtures.items():
        original = configurations[name]
        model = remapped[name]
        fixtures[name] = deepcopy(fixture)
        destination = fixtures[name]
        permute = {0: 0, **mapping}
        for i, word in enumerate(original["palettes"]["2"]):
            model["palettes"]["2"][permute[i]] = word
        locks = fixture.get("protected_lines", {}).get("2", {})
        if locks:
            destination["protected_lines"]["2"] = {str(permute[int(i)]): w for i, w in locks.items()}
        for tile_name, old in original["assignments"].items():
            tile = destination["tiles"][tile_name]
            if old["line"] == 2:
                slots = {pen: permute[i] for pen, i in old["pen_to_index"].items()}
                model["assignments"][tile_name]["pen_to_index"] = slots
                tile["source_to_fixed_destination_index"] = {
                    pen: permute[i] for pen, i in tile["source_to_fixed_destination_index"].items()}
                assert all(model["palettes"]["2"][i] == original["palettes"]["2"][old["pen_to_index"][pen]]
                           for pen, i in slots.items())
                digest = tile["indexed_pattern"]
                assert stable[digest] == old["pen_to_index"]
                assert reindexed.setdefault(digest, slots) == slots
        assert not any(slot.startswith("2/") for slot in model.get("animated_destinations", {}))
        assert not any(slot.startswith("2/") for writes in model.get("geographical_writes", {}).values()
                       for slot in writes)
    checks = {"cave": check_progressive({
        **cave, "configurations": {name: fixtures[name] for name in cave["configurations"]},
        "regression": fixtures["regression"],
    }, {"configurations": {name: remapped[name] for name in cave["configurations"]},
        "regression": remapped["regression"]})}
    for name in ("waterfall", "51_52", "52_53_qualified"):
        checks[name] = check_trajectory(fixtures[name], remapped[name])
    assert all(check["status"] == "accepted" for check in checks.values()), checks.keys()
    changed = {h: slots for h, slots in reindexed.items() if stable[h] != slots}
    return remapped, changed, checks


def main():
    audit = Audit()
    inputs = {
        "0249_result": PRIOR / "result.json",
        "0248_local_requirements": PRIOR_LOCAL / "requirements.json",
        "0250_result": PREVIOUS / "result.json",
        "0250_requirements": PREVIOUS / "requirements.json",
        "0251_result": STUDY / "result.json",
        "0251_requirements": STUDY / "requirements.json",
        "regional_audit": REGIONS,
        "tile_constraints": CONSTRAINTS,
        "0246_flame": FIRE,
        "cave_fixtures": CAVE,
        "waterfall_fixture": WATER,
        "joint_cave_waterfall": JOINT,
        "approved_masonry": MASONRY,
        "midpoint_51_52": MID_51,
        "midpoint_52_53": MID_52,
    }
    data = {name: read(path) for name, path in inputs.items()}
    inherited, previous, study, req = (data[k] for k in (
        "0249_result", "0250_result", "0251_result", "0251_requirements"))
    stable = deepcopy(previous["stable_source_pen_mappings"])
    assert stable == inherited["stable_source_pen_mappings"]
    baseline = previous["configuration"]
    prefix = study["opaque_prefix_palette"]
    assert prefix["palettes"] == baseline["palettes"]
    prefix_check = check_trajectory(req["opaque_prefix_checker_fixture"], prefix)
    assert prefix_check["status"] == "accepted"

    bands = req["layer_a_tiles_by_band"]
    overlap = bands["first_sunset_overlap"] | bands["sunset_and_bank1_masonry"]
    ordinary = {name: t for name, t in overlap.items()
                if t["source_palette_bank"] != 22 or not t["arcade_by_pen"]}
    a_model = {"palettes": deepcopy(baseline["palettes"]), "assignments": {}}
    for name, t in ordinary.items():
        old = baseline["assignments"].get(name)
        if old is None:
            assert not t["arcade_by_pen"]
            old = {"line": 3, "pen_to_index": stable[t["indexed_pattern"]]}
        a_model["assignments"][name] = old
    flame = data["0246_flame"]
    fire_patterns, source_maps, fire_check, a_fixture = fit_fire(audit, a_model, overlap, flame)
    assert fire_check["status"] == "accepted"
    assert fire_patterns == inherited["fire_indexed_patterns"]
    assert a_model["animated_destinations"] == baseline["animated_destinations"]
    protected = occupied(prefix["assignments"] | a_model["assignments"])

    _, ids, a_grid, b_grid = locate_usage(audit, data["regional_audit"])
    grids = ({i: label(key) for key, i in ids.items()}, a_grid, b_grid)
    sky = req["layer_b_bank9_conservative_descriptor_union"]
    sky_names, pixel_pens, visible_pens, frontiers = exposure(audit, grids, sky)
    visible_sky = {name: sky[name] for name in sorted(sky_names)}
    mapping, palettes, b_fixtures, b_quality, b_assignments, search = fit_sunset(
        audit, visible_sky, visible_pens, baseline, protected)

    ordinary_assignments = {name: a_model["assignments"][name] for name in ordinary}
    a_quality = contrast(ordinary, ordinary_assignments, baseline["palettes"])
    fixtures, models, checks, writes = {}, {}, {}, {}
    aliases = {name for name, t in ordinary.items()
               if t["source_palette_bank"] == 2 and {"5", "6"} <= t["arcade_by_pen"].keys()
               and t["arcade_by_pen"]["5"] == t["arcade_by_pen"]["6"]
               and a_model["assignments"][name]["line"] == 2}
    assert len(aliases) == 12
    for row in B_STATES:
        model = {**a_model, "palettes": palettes[row],
                 "assignments": a_model["assignments"] | b_assignments}
        assert contrast(ordinary, ordinary_assignments, model["palettes"]) == a_quality
        fixture = {**a_fixture, "tiles": a_fixture["tiles"] | b_fixtures[row]}
        checks[row] = check_trajectory(fixture, model)
        assert checks[row]["status"] == "accepted", checks[row]
        fixtures[row], models[row] = fixture, model
        writes[row] = {f"2/{i}": [old, new] for i, (old, new)
                       in enumerate(zip(baseline["palettes"]["2"], palettes[row]["2"], strict=True))
                       if old != new}
        assert not writes[row].keys() & protected.keys()

    earlier, shared = verify_preceding(inherited["configurations"], data["0248_local_requirements"])
    earlier["54_55"] = check_trajectory(data["0250_requirements"]["checker_fixture"], baseline)
    earlier["55_56_opaque_prefix_567_585"] = prefix_check
    assert all(check["status"] == "accepted" for check in earlier.values())
    revised, updated, revised_checks = permute_cave(inherited["configurations"], stable, mapping)
    corpus = data["tile_constraints"]["uses"]
    for configuration in (*revised.values(), prefix, a_model):
        for name, ass in configuration["assignments"].items():
            if name in overlap and overlap[name]["source_palette_bank"] == 22 and name in source_maps:
                continue
            if name not in corpus and name.startswith("A/"):
                assert not ass["pen_to_index"] or set(ass["pen_to_index"].values()) <= {0}
                continue
            digest = corpus[name]["native_indexed_8x8_sha256"]
            assert updated.get(digest, stable[digest]) == ass["pen_to_index"], name
    stable.update(updated)
    for name, t in sky.items():
        encoded = {p: mapping[int(p)] for p in t["arcade_by_pen"]}
        assert stable.setdefault(t["indexed_pattern"], encoded) == encoded, name
    assert len(shared) == 64 and all(
        stable[h][p] != stable[h][q] for h, pairs in shared.items() for p, q in pairs)

    OUT.mkdir(parents=True, exist_ok=True)
    save(OUT / "requirements.json", {
        "source_sha256": {name: sha256(path.read_bytes()).hexdigest() for name, path in inputs.items()},
        "scope": "ordinary path only, through seed-46 publication 597 inclusive",
        "seed_frontiers": frontiers,
        "layer_a_overlap_and_trailing_masonry": overlap,
        "masonry_equal_pen_uses": sorted(aliases),
        "layer_b_possible_visible_tile_uses": {n: sorted(pixel_pens[n]) for n in sorted(sky_names)},
        "layer_b_full_tile_pen_union": sorted(visible_pens),
        "layer_b_deferred_pens": sorted(set(range(1, 16)) - visible_pens),
        "retained_prefix_and_overlap_consumers": {s: sorted(n) for s, n in protected.items()},
        "prior_mixed_background_requirement": req["prior_mixed_background_requirement"],
        "deferred_exterior_lookahead": {"seed46_first_exterior": 598, "seed46_fire_return": 614,
            "bank_07_coherence_pair": ["A/00BD/007", "A/00CD/007"],
            "source_pen14_rock_uses": ["A/0435/007", "A/0436/007", "A/0437/007"]},
        "checker_fixtures_by_bank9_row": fixtures,
    })
    # Recompute the handoff's destination words with the new early L2 order.
    # The same original ownership and full-ring opacity boundary apply.
    old_palette = revised["52_53_qualified"]["palettes"]
    prefire_writes = {
        f"{line}/{i}": [old, new]
        for line, values in baseline["palettes"].items()
        for i, (old, new) in enumerate(zip(old_palette[line], values, strict=True)) if old != new
    }
    owned_sunset = sorted({mapping[p] for p in visible_pens} - set(search["shared_no_write_slots"]))
    row_writes = {
        f"{a}_to_{b}": {f"2/{i}": palettes[b]["2"][i] for i in owned_sunset
                         if palettes[a]["2"][i] != palettes[b]["2"][i]}
        for a in B_STATES for b in B_STATES
    }
    rows = {r[1]: r for r in rows_for(audit, FIRST)}
    previews = preview(audit, grids, rows, models[4], flame, source_maps)
    save(OUT / "result.json", {
        "status": "verified_ordinary_path_through_seed46_publication_597",
        "preceding_configurations": revised,
        "reindexed_early_L2_hashes": sorted(updated),
        "revised_preceding_checks": revised_checks,
        "revised_prefire_handoff": {"boundaries": inherited["53_54_boundaries"],
                                   "logical_palette_delta": prefire_writes},
        "opaque_prefix_configuration": prefix,
        "sunset_configurations_by_arcade_row": models,
        "transition_writes_from_opaque_prefix": writes,
        "bank9_writer": {
            "arcade_owner": ["0x055C22", "0x059DE8"],
            "behavior": "stage the applicable arcade row before opening, update from original progression only",
            "same_row_or_stall": "hold",
            "source_pen_to_fixed_L2_index": mapping,
            "owned_slots": owned_sunset,
            "changed_words_on_arcade_row_selection": row_writes,
            "shared_invariant_slots": search["shared_no_write_slots"],
            "deferred_slots": [mapping[10], mapping[11]],
        },
        "search": search, "stable_source_pen_mappings": stable,
        "sky_new_hashes": len(stable) - len(previous["stable_source_pen_mappings"]),
        "fire_indexed_patterns": fire_patterns, "fire_source_to_cram_slot": source_maps,
        "earlier_checks": earlier, "joint_checks_by_bank9_row": checks,
        "shade_checks": {"retained_masonry": a_quality, "sunset": b_quality},
        "all_64_cave_exterior_separations_pass": True, "preview_poses": previews,
    })
    print(f"PASS through publication {LAST_FRONTIER} | {len(aliases)} resolved masonry uses | "
          f"{len(visible_sky)} eligible sunset uses | {len(stable)} stable hashes")


if __name__ == "__main__":
    main()
