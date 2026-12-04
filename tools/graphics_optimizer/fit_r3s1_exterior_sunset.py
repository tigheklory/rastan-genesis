#!/usr/bin/env python3
"""Bound the warm sunset and exterior rock allocation through midpoint 56."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from statistics import mean

import numpy as np
from PIL import Image, ImageDraw

from check_terrain_palette import check, check_trajectory
from correct_r3s1_masonry import ordered_fit, word_cost, words_near
from extend_r3s1_midpoint_52_53 import a_frontier, progression
from extend_r3s1_midpoint_55_56 import (
    Audit, B_STATES, FIRE, FIRST, OUT as STUDY, REGIONS, contrast, fit_fire, label,
    locate_usage, pixel_uses, pose, read, rgb_from_arcade, rgb_from_genesis, rows_for, save, visible,
)
from resolve_r3s1_first_sunset_overlap import OUT as PRIOR
from solve_terrain_palette import hexword

OUT = STUDY.parent / "joint_exterior_sunset"
# Source pens with compatible static roles in the two rock ramps. The word
# search balances the exterior target against all applicable sunset rows.
BRIDGES = {1: 9, 2: 10, 4: 11, 5: 14, 6: 12, 8: 13}


def warm_fit(audit, mapping):
    source = {
        row: {p: int(audit.color(9 * 16 + p, "base", row)["arcade_xbgr555"], 16)
              for p in range(1, 16)} for row in B_STATES
    }
    rock = {p: int(audit.color(7 * 16 + p, "base", 4)["arcade_xbgr555"], 16)
            for p in range(7, 16)}
    options = {}
    for p, rock_pen in BRIDGES.items():
        choices = set.union(*(set(words_near(w)) for w in
                              [rock[rock_pen], *(source[row][p] for row in B_STATES)]))
        choices = {w for w in choices if (w & 0xE) >= (w >> 8 & 0xE)}
        options[p] = sorted(choices, key=lambda w: (
            word_cost(rock[rock_pen], w) + mean(word_cost(source[row][p], w) for row in B_STATES), w))
    for alternative in range(12):
        pins = {p: choices[alternative if p == 5 else 0] for p, choices in options.items()}
        palettes = {}
        for row, words in source.items():
            aliases = defaultdict(list)
            for p, w in words.items():
                aliases[w].append(p)
            representatives = {str(ps[0]): raw for raw, ps in aliases.items()}
            choices = {}
            for pen, raw in representatives.items():
                pinned = {pins[p] for p in aliases[raw] if p in pins}
                if pinned:
                    assert len(pinned) == 1
                    candidates = pinned
                else:
                    candidates = words_near(raw)
                    if int(pen) in (3, 6):
                        warm = [w for w in candidates if (w & 0xE) >= (w >> 8 & 0xE)]
                        candidates = warm or candidates
                choices[pen] = [(None, w) for w in candidates]
            solved = ordered_fit(representatives, choices)
            if solved is None:
                break
            line = [hexword(0)] * 16
            for raw, ps in aliases.items():
                for p in ps:
                    line[mapping[p]] = hexword(solved[str(ps[0])][1])
            palettes[row] = line
        if len(palettes) == len(B_STATES):
            return source, rock, palettes, pins
    raise ValueError("No warm phase family found with the shared shade anchors")


def terrain_model(audit, tiles, old, stable, art, l3):
    assignments = {}
    for name, t in tiles.items():
        if t["source_palette_bank"] == 22 and t["arcade_by_pen"]:
            continue
        if name in old["assignments"]:
            assignments[name] = old["assignments"][name]
        else:
            assert not t["arcade_by_pen"]
            assignments[name] = {"line": 3, "pen_to_index": stable[t["indexed_pattern"]]}
    model = {"palettes": {"2": old["palettes"]["2"].copy(), "3": l3.copy()}, "assignments": assignments}
    physical, source_maps, verified, fixture = fit_fire(audit, model, tiles, art)
    assert verified["status"] == "accepted"
    return model, fixture, physical, source_maps


def preview(audit, grids, row, y, title, current, flame, mappings, filename):
    p = pose(audit, FIRST, row, y)
    a, b, ax, ay, bx, by = visible(audit, p)
    entries = np.where(a != 0, a, b)
    names, usages = pixel_uses(audit, grids, p, a, ax, ay, bx, by)
    arcade = np.zeros((*a.shape, 3), np.uint8)
    genesis = np.zeros_like(arcade)
    source_fire = flame["terrain"]["source_rows"][2]
    for n in np.unique(entries):
        raw = source_fire[int(n) & 15] if n >> 4 == 22 else audit.color(int(n), "base", p["bank9_row"])
        arcade[entries == n] = rgb_from_arcade(int(raw["arcade_xbgr555"], 16))
    unresolved = {}
    pictures = [("Original arcade source", arcade)]
    if current is not None:
        yy, xx = np.indices(a.shape)
        colors = {line: words.copy() for line, words in current["palettes"].items()}
        colors["3"][14] = current["animated_destinations"]["3/14"]["active_words"][1]
        for n in np.unique(usages):
            name = names[n]
            mask = usages == n
            assignment = current["assignments"].get(name)
            if assignment is None:
                assert name.endswith("/007") and name.startswith("A/"), name
                unresolved[name] = int(mask.sum())
                genesis[mask] = np.where((((xx[mask] + yy[mask]) // 3) & 1)[:, None],
                                         [217, 151, 94], [48, 37, 55])
                continue
            lookup = np.zeros((16, 3), np.uint8)
            for source_pen, index in mappings.get(name, assignment["pen_to_index"]).items():
                lookup[int(source_pen)] = rgb_from_genesis(int(colors[str(assignment["line"])][index], 16))
            genesis[mask] = lookup[entries[mask] & 15]
        legend = "Genesis candidate | hatching marks unresolved rock tiles" if unresolved else "Genesis candidate"
        pictures.append((legend, genesis))
    canvas = Image.new("RGB", (640 * len(pictures), 524), "#171e27")
    draw = ImageDraw.Draw(canvas)
    draw.text((8, 6), f"{title} | A X/Y {row[1]}/{y} | A publication {p['a_publications']}", fill="white")
    for i, (heading, pixels) in enumerate(pictures):
        draw.text((i * 640 + 8, 24), heading, fill="white")
        canvas.paste(Image.fromarray(pixels).resize((640, 480), Image.Resampling.NEAREST), (i * 640, 44))
    canvas.save(OUT / filename)
    return {"pose": p, "unresolved_rock_pixels": unresolved,
            "visible_b_pens": sorted(map(int, np.unique(b[a == 0] & 15))),
            "visible_rock": int(np.count_nonzero(a >> 4 == 7)),
            "visible_flame": int(np.count_nonzero(a >> 4 == 22))}


def main():
    audit = Audit()
    paths = [STUDY / "requirements.json", STUDY / "result.json", PRIOR / "requirements.json",
             PRIOR / "result.json", REGIONS, FIRE]
    req, study, prior_req, prior, regional, flame = map(read, paths)
    bands = req["layer_a_tiles_by_band"]
    palette_4 = prior["sunset_configurations_by_arcade_row"]["4"]
    stable = prior["stable_source_pen_mappings"].copy()
    mapping = {int(p): i for p, i in prior["bank9_writer"]["source_pen_to_fixed_L2_index"].items()}
    source, rock_source, palettes, pins = warm_fit(audit, mapping)
    assert all(check["status"] == "accepted" for check in prior["revised_preceding_checks"].values())
    for row in B_STATES:
        old_check = check_trajectory(prior_req["checker_fixtures_by_bank9_row"][str(row)],
                                     prior["sunset_configurations_by_arcade_row"][str(row)])
        assert old_check == prior["joint_checks_by_bank9_row"][str(row)]

    # Keep the complete fire inventory for phase checks even in the opaque
    # cross-section after outgoing fire leaves and before returning fire.
    masonry = {name: t for n in ("sunset_and_bank1_masonry", "exterior_without_fire", "exterior_with_fire")
               for name, t in bands[n].items() if t["source_palette_bank"] != 7}
    early_flame = bands["first_sunset_overlap"]
    masonry |= {name: t for name, t in early_flame.items() if t["source_palette_bank"] == 22}
    base, fixture, fire_patterns, fire_maps = terrain_model(
        audit, masonry, palette_4, stable, flame, palette_4["palettes"]["3"])
    assert fire_patterns == prior["fire_indexed_patterns"]
    assert base["animated_destinations"] == palette_4["animated_destinations"]
    retained = {slot for a in base["assignments"].values() if a["line"] == 2
                for slot in a["pen_to_index"].values() if slot}
    assert not retained, retained
    outgoing_masonry = prior_req["retained_prefix_and_overlap_consumers"]
    alias_slots = ("2/1", "2/9")
    assert all(set(prior_req["masonry_equal_pen_uses"]) <= set(outgoing_masonry[s]) for s in alias_slots)
    l3_static_consumers = sorted({i for a in base["assignments"].values() if a["line"] == 3
                                  for i in a["pen_to_index"].values() if i} - {14, 15})
    assert set(range(1, 14)) - set(l3_static_consumers) == {6}
    sky = req["layer_b_bank9_conservative_descriptor_union"]
    sky_assignments = {n: {"line": 2, "pen_to_index": stable[t["indexed_pattern"]]} for n, t in sky.items()}
    assert all(a["pen_to_index"] == {p: mapping[int(p)] for p in sky[n]["arcade_by_pen"]}
               for n, a in sky_assignments.items())
    rocks = {n: t for n, t in bands["exterior_with_fire"].items() if t["source_palette_bank"] == 7}
    shared_indices = {a: mapping[b] for b, a in BRIDGES.items()}
    choices = {p: hexword(pins[b]) for b, p in BRIDGES.items()}
    new_rock = {}
    blocked = {}
    for n, t in rocks.items():
        h = t["indexed_pattern"]
        wanted = {p: shared_indices[int(p)] for p in t["arcade_by_pen"] if int(p) in shared_indices}
        previous = stable.get(h)
        if previous is None and wanted.keys() == t["arcade_by_pen"].keys():
            if t["transparent_pen"] is not None:
                wanted[str(t["transparent_pen"])] = 0
            new_rock[n] = {"line": 2, "pen_to_index": wanted}
            stable[h] = wanted
        else:
            reason = []
            if wanted.keys() != t["arcade_by_pen"].keys():
                reason.append("no_shared_static_shade_for_all_pens")
            if previous != wanted:
                reason.append("existing_indexed_encoding_needs_joint_reallocation")
            assert reason
            blocked[n] = {"physical_hash": h, "stable_mapping": previous,
                          "static_L2_bridge_slots": wanted, "reason": reason,
                          "unassigned_source_pens": sorted(t["arcade_by_pen"].keys() - wanted.keys())}
    assert len(new_rock) + len(blocked) == len(rocks)
    models, checks, metrics, changes = {}, {}, {}, {}
    for row in B_STATES:
        b_tiles = {}
        for n, t in sky.items():
            words = {p: hexword(source[row][int(p)]) for p in t["arcade_by_pen"]}
            b_tiles[n] = {**t, "arcade_by_pen": words, "required_opaque_color_count": len(set(words.values())),
                          "source_to_fixed_destination_index": sky_assignments[n]["pen_to_index"]}
        subset = {n: rocks[n] for n in new_rock}
        model = {**base, "palettes": {"2": palettes[row], "3": base["palettes"]["3"]},
                 "assignments": base["assignments"] | sky_assignments | new_rock}
        case = {**fixture, "tiles": fixture["tiles"] | b_tiles | subset}
        checks[row] = check_trajectory(case, model)
        assert checks[row]["status"] == "accepted", (
            checks[row]["trajectory_errors"],
            {state: v["checker"]["errors_by_code"] for state, v in checks[row]["states"].items()})
        metrics[row] = {"sunset": contrast(b_tiles, sky_assignments, model["palettes"]),
                        "accepted_rock_subset": contrast(subset, new_rock, model["palettes"])}
        assert not metrics[row]["sunset"]["clear_order_inversions"]
        assert not metrics[row]["accepted_rock_subset"]["clear_order_inversions"]
        for n, obstruction in blocked.items():
            prior_slots = obstruction["stable_mapping"]
            if prior_slots is None:
                continue
            t = rocks[n]
            trials = {}
            for line in (2, 3):
                assignment = {"line": line, "pen_to_index": prior_slots}
                colors = model["palettes"][str(line)]
                dynamic_indices = {
                    i for i in range(1, 16) if len({palettes[b][i] for b in B_STATES}) > 1
                } if line == 2 else {14}
                trials[line] = {
                    "depth": check({"tiles": {n: t}, "protected_lines": {}},
                                   {"assignments": {n: assignment}, "palettes": model["palettes"]}),
                    "dynamic_static_collisions": sorted(set(prior_slots.values()) & dynamic_indices),
                    "bridge_shade_disagreements": {
                        p: {"current": colors[i], "intended": choices[int(p)]}
                        for p, i in prior_slots.items() if int(p) in choices and colors[i] != choices[int(p)]},
                    "shade": contrast({n: t}, {n: assignment}, model["palettes"]),
                }
            obstruction.setdefault("fixed_encoding_checks", {})[row] = trials
        models[row] = model
        old = prior["sunset_configurations_by_arcade_row"][str(row)]["palettes"]["2"]
        changes[row] = {i: [a, b] for i, (a, b) in enumerate(zip(old, palettes[row], strict=True)) if a != b}
    for n, ass in new_rock.items():
        assert stable[rocks[n]["indexed_pattern"]] == ass["pen_to_index"]
    for h, slots in prior["stable_source_pen_mappings"].items():
        assert stable[h] == slots
    shared = read(PRIOR.parent / "midpoint_51_52_requirements.json")["shared_pattern_pens_to_keep_separate"]
    assert len(shared) == 64 and all(stable[h][a] != stable[h][b] for h, pairs in shared.items() for a, b in pairs)
    assert all(any(all(t["dynamic_static_collisions"] or t["bridge_shade_disagreements"] or
                       t["depth"]["status"] != "accepted" for t in row.values())
                   for row in failure["fixed_encoding_checks"].values())
               for failure in blocked.values() if "fixed_encoding_checks" in failure)

    OUT.mkdir(parents=True, exist_ok=True)
    save(OUT / "requirements.json", {
        "source_sha256": {str(path.relative_to(Path.cwd())): sha256(path.read_bytes()).hexdigest() for path in paths},
        "source_bands": req["normalized_seed46_frontier_ranges"],
        "adopted_B_forward_references": req["layer_a_frontier_and_b_reference_evidence"],
        "layer_a_rock": rocks, "qualified_bank9_full_uses": sky, "bank9_rows": source,
        "preserved_conditional_background": req["prior_mixed_background_requirement"],
        "first_warm_stage_publications": {46: 592, 50: 336, 52: 208},
        "end_of_scope_publications": {46: 630, 50: 374, 52: 246},
        "rock_source_words": {p: hexword(w) for p, w in rock_source.items()},
    })

    _, ids, ga, gb = locate_usage(audit, regional)
    grids = ({i: label(k) for k, i in ids.items()}, ga, gb)
    rows = {r[1]: r for r in rows_for(audit, FIRST)}
    first_x = next(x for x, r in rows.items() if a_frontier(x) >= 598 and
                   np.any(audit.window_columns(audit.a_ring(FIRST, a_frontier(x)), x) >> 4 == 7))
    first_pixels = np.flatnonzero(np.any(
        audit.window_columns(audit.a_ring(FIRST, a_frontier(first_x)), first_x) >> 4 == 7, axis=1))
    # Align the first rock strip vertically with the larger overlap views
    # while retaining every pixel of the one-column leading edge.
    first_y = max(0, (int(first_pixels[0]) - 112) & ~7)
    far = next(r for r in progression(audit.maincpu, FIRST) if r[1] == 5664)
    cases = [
        (rows[4935], 96, "Warm sunset before exterior", "warm_sunset_verified.png"),
        (rows[first_x], first_y, "First forward exterior rock exposure", "first_exterior.png"),
        (rows[5024], 96, "Masonry, exterior rock and sunset", "masonry_rock_sunset.png"),
        (rows[5104], 248, "Returning flames and exterior rock", "returning_flame.png"),
        (rows[5104], 96, "All fifteen sunset pens", "full_sunset.png"),
        (far, 128, "Farther exterior source reference", "farther_exterior_arcade.png"),
    ]
    images = {}
    for row, y, title, filename in cases:
        images[filename] = preview(audit, grids, row, y, title,
                                   None if row == far else models[row[-2]], flame, fire_maps, filename)
    assert images["full_sunset.png"]["visible_b_pens"] == list(range(1, 16))
    assert images["returning_flame.png"]["visible_rock"] and images["returning_flame.png"]["visible_flame"]
    assert images["first_exterior.png"]["visible_rock"]
    assert images["masonry_rock_sunset.png"]["visible_rock"]
    assert not images["warm_sunset_verified.png"]["unresolved_rock_pixels"]
    save(OUT / "result.json", {
        "status": "partial_warm_sunset_and_static_rock_subset_verified",
        "last_continuously_verified_seed46_publication": 597,
        "configurations_by_bank9_row": models, "checks": checks, "shade_checks": metrics,
        "stable_source_pen_mappings": stable, "fire_artwork": fire_patterns,
        "cross_plane_static_shares": {p: {"bank9_pen": b, "L2_index": mapping[b], "word": choices[p]}
                                      for b, p in BRIDGES.items()},
        "warm_transition_writes": changes,
        "accepted_new_rock_uses": sorted(new_rock), "unresolved_rock_uses": blocked,
        "all_64_separations_pass": True, "previews": images,
        "bank9_owner": prior["bank9_writer"]["arcade_owner"],
        "bank9_source_pen_to_L2_index": mapping,
        "bank9_hold": "retain last arcade row on unarmed ticks",
        "l3_occupied_masonry_indices": l3_static_consumers,
        "l3_free_static_indices_with_fire": [6],
        "invariant_bank9_destinations": sorted(mapping[p] for p in pins),
        "inherited_0251_conflicts": study["obstructions"]["exterior_one_line_coherence_conflict"],
        "inherited_0252_last_checked_early_rock_indices": {
            n: blocked[n]["stable_mapping"] for n in
            ("A/00BD/007", "A/00CD/007", "A/0435/007", "A/0436/007", "A/0437/007")},
        "hypothetical_bank9_indices_preserving_00BD_for_bridge": {
            b: blocked["A/00BD/007"]["stable_mapping"][str(p)]
            for b, p in BRIDGES.items() if str(p) in blocked["A/00BD/007"]["stable_mapping"]},
        "preserved_early_masonry_equal_indices": [1, 9],
    })
    print(f"Warm sunset accepted in 3 rows and 7 fire states each | "
          f"{len(new_rock)} additional rock uses verified | {len(blocked)} rock uses unresolved")


if __name__ == "__main__":
    main()
