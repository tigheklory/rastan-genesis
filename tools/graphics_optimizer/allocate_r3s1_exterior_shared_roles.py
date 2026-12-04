#!/usr/bin/env python3
"""Fit coherent rock/masonry roles and a neutral first-sunset bridge."""
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256

from check_terrain_palette import check_trajectory
from correct_r3s1_masonry import ordered_fit, word_cost, words_near
from extend_r3s1_midpoint_55_56 import OUT as INVENTORY
from fit_r3s1_exterior_sunset import (
    Audit, B_STATES, FIRE, FIRST, REGIONS, contrast, label, locate_usage, pixel_uses, pose, preview,
    read, rows_for, save, terrain_model, visible,
)
from reindex_r3s1_shared_rocks import (
    CAVE_ARCHIVE, CONSTRAINTS, OUT as COHERENT, PRIOR, cave_scene, pack_patterns,
)
from resolve_r3s1_exterior_continuity import OUT as CONTINUITY, recount, retained_pixel_counts
from resolve_r3s1_first_sunset_overlap import PREVIOUS, PRIOR_LOCAL, permute_cave
from solve_terrain_palette import CRAM_WORDS, hexword, lab

OUT = COHERENT.parent / "intelligent_exterior_allocation"
# In the local combined fit, the bank-1 pen-6 aliases share index 1.
# The freed index 8 and already vacant index 6 supply two rock shadows.
ROCK_INDEX = {0: 0, 7: 6, 8: 3, 9: 13, 10: 11, 11: 1, 12: 8, 13: 12, 14: 2, 15: 9}
SHADE_ORDER = (3, 12, 6, 8, 2, 4, 9, 1, 10, 7, 11, 5, 13)


def b_rows(audit, index, fixed_words):
    results = {}
    for row in B_STATES:
        raw = {p: int(audit.color(144 + p, "base", row)["arcade_xbgr555"], 16) for p in index}
        groups = defaultdict(list)
        for pen, word in raw.items():
            groups[word].append(pen)
        options = {}
        for word, ps in groups.items():
            pinned = {fixed_words[p] for p in ps if p in fixed_words}
            assert len(pinned) <= 1
            close = words_near(word)
            if ps[0] in (1, 3, 4, 5, 6):
                # Exclude saturated cool substitutes for warm mountain
                # highlights when an ordered nearby alternative exists.
                warm = [w for w in close if (w & 14) >= ((w >> 8) & 14)]
                close = warm or close
            options[str(ps[0])] = [(None, w) for w in (pinned or close)]
        fit = ordered_fit({str(ps[0]): w for w, ps in groups.items()}, options)
        if fit is None:
            return None
        palette = ["0x0000"] * 16
        for ps in groups.values():
            for p in ps:
                palette[index[p]] = hexword(fit[str(ps[0])][1])
        results[row] = (raw, palette)
    return results


def retune_outgoing_masonry(model, tiles, entries):
    for n, assignment in model["assignments"].items():
        if assignment["line"] == 2 and tiles[n]["source_palette_bank"] in (3, 4):
            if set(assignment["pen_to_index"].values()) & entries.keys():
                assignment["line"] = 3
    for index, word in entries.items():
        model["palettes"]["2"][index] = hexword(word)


def neutral_bridge(audit, revised, earlier, terrain_fixture, sky, prefix_cases):
    index = {int(p): i for p, i in revised["bank9_pen_map"].items()}
    hidden = {10, 11}
    first = revised["integrated_sunset_trial"]["4"]["first"]
    frozen = {1, 2, 3, 9, 10, 12}
    assert {index[p] for p in hidden} == {2, 9}
    pinned = {p: int(first["palettes"]["2"][i], 16) for p, i in index.items()
              if i in frozen and p not in hidden}
    # Test a small ordered range of dull olive and warm neutral words.
    # The choice applies from the original opaque handoff, before B opens.
    plans = []
    for bridge, shadow, midtone in (
        (0x0468, 0x0246, 0x0466), (0x0468, 0x0244, 0x0466),
        (0x0668, 0x0246, 0x0466), (0x0488, 0x0246, 0x0466),
        (0x0468, 0x0446, 0x0666), (0x0468, 0x0640, 0x0666),
    ):
        entries = {1: midtone, 9: midtone, 10: bridge, 12: shadow}
        new_rows = b_rows(audit, index, {**pinned, 2: bridge, 3: midtone, 5: shadow})
        if new_rows is None:
            continue
        checked_prefixes = {}
        for name, (old, old_fixture) in prefix_cases.items():
            updated = deepcopy(old)
            retune_outgoing_masonry(updated, old_fixture["tiles"], entries)
            checked = check_trajectory(old_fixture, updated)
            if checked["status"] != "accepted":
                break
            checked_prefixes[name] = {"candidate": updated, "check": checked}
        if len(checked_prefixes) != len(prefix_cases):
            continue
        configurations = {}
        for row, (raw, late_words) in new_rows.items():
            trial = revised["integrated_sunset_trial"][str(row)]
            first_model = deepcopy(trial["first"])
            late_model = deepcopy(trial["later_without_rock"])
            early_words = first_model["palettes"]["2"]
            for p in index.keys() - hidden:
                early_words[index[p]] = late_words[index[p]]
            assert all(early_words[i] == trial["first"]["palettes"]["2"][i]
                       for i in frozen - entries.keys())
            late_model["palettes"]["2"] = late_words
            old_fixture = earlier["checker_fixtures_by_bank9_row"][str(row)]
            retune_outgoing_masonry(first_model, old_fixture["tiles"], entries)
            early_case = {**old_fixture, "tiles": dict(recount(old_fixture["tiles"], raw, first_model))}
            late_case = {**terrain_fixture, "tiles": dict(recount(terrain_fixture["tiles"] | sky, raw, late_model))}
            checks = [check_trajectory(early_case, first_model), check_trajectory(late_case, late_model)]
            if any(c["status"] != "accepted" for c in checks):
                break
            early_a = {n: t for n, t in old_fixture["tiles"].items() if t["layer"] == "A"
                       and t["source_palette_bank"] != 22}
            masonry_check = contrast(early_a, {n: first_model["assignments"][n] for n in early_a},
                                     first_model["palettes"])
            b_shades = contrast({n: late_case["tiles"][n] for n in sky},
                                {n: late_model["assignments"][n] for n in sky}, late_model["palettes"])
            if masonry_check["clear_order_inversions"] or b_shades["clear_order_inversions"]:
                break
            boundary = {i: [a, b] for i, (a, b) in enumerate(zip(early_words, late_words, strict=True)) if a != b}
            assert set(boundary) <= {2, 9}
            configurations[row] = {"first": first_model, "after_without_rock": late_model,
                                   "no_visible_recolor_writes": boundary, "checks": checks,
                                   "background_shades": b_shades, "masonry_shades": masonry_check}
        if len(configurations) == 3:
            score = sum(c["background_shades"]["mean_delta_e00"] +
                        c["masonry_shades"]["mean_delta_e00"] for c in configurations.values())
            plans.append((score, entries, configurations, checked_prefixes))
    if not plans:
        raise ValueError("No visually ordered neutral bridge fit")
    _, entries, configs, prefixes = min(plans, key=lambda t: t[0])
    return index, {i: hexword(w) for i, w in entries.items()}, configs, prefixes


def fit_joint_words(tiles, assignments):
    roles = defaultdict(set)
    for name, t in tiles.items():
        for p, raw in t["arcade_by_pen"].items():
            i = assignments[name]["pen_to_index"][p]
            roles[i].add((t["source_palette_bank"], int(raw, 16)))
    assert set(roles) == set(SHADE_ORDER)
    # Read the order from the source roles of both materials. The column
    # positions are fixed by the index-sharing plan, so use their order
    # with a beam over valid hardware words.
    states = [(0.0, ())]
    for i in SHADE_ORDER:
        shades = roles[i]
        green = i in (4, 5, 10)
        if any(raw == 0 for _, raw in shades):
            assert i == 3
            options = [0]
        else:
            options = [w for w in CRAM_WORDS if w]
            if green:
                options = [w for w in options if (w >> 4 & 14) > max(w & 14, w >> 8 & 14)]
            if i in (11, 13):
                # These are the dominant rock highlights. Keep a warm
                # channel relationship, even when sharing with masonry.
                options = [w for w in options if 0 <= (w & 14) - (w >> 4 & 14) <= 2 and
                           2 <= (w & 14) - (w >> 8 & 14) <= 4]
            if i == 12:
                # The joint dark mortar/ground shade must stay subdued.
                options = [w for w in options if (w & 14) >= (w >> 8 & 14) and
                           max(w & 14, w >> 4 & 14, w >> 8 & 14) -
                           min(w & 14, w >> 4 & 14, w >> 8 & 14) <= 4]
            if i == 1:
                options = [w for w in options if 0 <= (w & 14) - (w >> 8 & 14) <= 2 and
                           abs((w & 14) - (w >> 4 & 14)) <= 2]
            options = sorted(options, key=lambda w: (
                sum((2 if bank == 7 else 1) * word_cost(raw, w) for bank, raw in shades), w))[:48]
        updated = []
        for score, placed in states:
            for word in options:
                if placed and lab(placed[-1], True)[0] >= lab(word, True)[0]:
                    continue
                cost = sum((2 if bank == 7 else 1) * word_cost(raw, word) for bank, raw in shades)
                updated.append((score + cost, (*placed, word)))
        states = sorted(updated)[:160]
        if not states:
            raise ValueError(f"No ordered joint shade at L3:{i}")
    return dict(zip(SHADE_ORDER, states[0][1], strict=True)), roles


def main():
    audit = Audit()
    paths = {
        "0251_requirements": INVENTORY / "requirements.json",
        "0252_requirements": PRIOR / "requirements.json",
        "0254_result": CONTINUITY / "result.json",
        "0255_result": COHERENT / "result.json",
        "0255_patterns": COHERENT / "indexed_patterns.json",
        "regional_audit": REGIONS, "tile_corpus": CONSTRAINTS, "flame": FIRE,
        "shared": COHERENT.parent / "midpoint_51_52_requirements.json",
        "53_54_requirements": PRIOR_LOCAL / "requirements.json",
        "54_55_requirements": PREVIOUS / "requirements.json",
        "0252_configurations": PRIOR / "result.json",
        "0249_cave_archive": CAVE_ARCHIVE / "result.json",
    }
    data = {k: read(v) for k, v in paths.items()}
    revised = data["0255_result"]
    old_stable = data["0255_patterns"]["stable_source_pen_mappings"]
    swap = {i: {11: 14, 14: 11}.get(i, i) for i in range(16)}
    old_permutation = revised["earlier_cave_L2_index_permutation"]
    archive = data["0249_cave_archive"]
    composed = {int(p): swap[old_permutation[str(i)]] for p, i in
                data["0252_configurations"]["bank9_writer"]["source_pen_to_fixed_L2_index"].items()}
    cave, cave_changed, cave_recheck = permute_cave(
        archive["configurations"], archive["stable_source_pen_mappings"], composed)
    stable = old_stable.copy()
    cave_maps = {}
    corpus = data["tile_corpus"]["uses"]
    for name, model in cave.items():
        old = revised["cave_configs"][name]
        for n, a in model["assignments"].items():
            legacy = old["assignments"][n]
            if name != "53_54_fire":
                h = corpus[n]["native_indexed_8x8_sha256"]
                assert cave_maps.setdefault(h, a["pen_to_index"]) == a["pen_to_index"]
            line = str(a["line"])
            assert all(model["palettes"][line][i] == old["palettes"][line][legacy["pen_to_index"][p]]
                       for p, i in a["pen_to_index"].items())
        assert model.get("animated_destinations") == old.get("animated_destinations")
    stable.update(cave_maps)
    assert all(stable[h] == m for h, m in cave_changed.items())
    revised["bank9_pen_map"] = {p: swap[i] for p, i in revised["bank9_pen_map"].items()}
    for triple in revised["integrated_sunset_trial"].values():
        for label_ in ("first", "later_without_rock"):
            model = triple[label_]
            words = model["palettes"]["2"]
            words[11], words[14] = words[14], words[11]
            for n, a in model["assignments"].items():
                if n.startswith("B/"):
                    a["pen_to_index"] = {p: swap[i] for p, i in a["pen_to_index"].items()}
                    h = corpus[n]["native_indexed_8x8_sha256"]
                    if h in cave_maps:
                        assert stable[h] == a["pen_to_index"]
                    stable[h] = a["pen_to_index"]
    evidence = data["0251_requirements"]
    sky = evidence["layer_b_bank9_conservative_descriptor_union"]
    bands = evidence["layer_a_tiles_by_band"]
    terrain = {n: t for band in ("sunset_and_bank1_masonry", "exterior_without_fire", "exterior_with_fire")
               for n, t in bands[band].items() if t["source_palette_bank"] != 7}
    terrain |= {n: t for n, t in bands["first_sunset_overlap"].items() if t["source_palette_bank"] == 22}
    flame = data["flame"]
    current = revised["integrated_sunset_trial"]["4"]["later_without_rock"]
    _, fixture, fire, fire_maps = terrain_model(audit, terrain, current, stable, flame, current["palettes"]["3"])
    prefix_cases = {
        "53_54": (revised["cave_configs"]["53_54_fire"],
                  data["53_54_requirements"]["checker_fixture_with_approved_local_fire_indices"]),
        "54_55": (revised["cave_configs"]["53_54_fire"], data["54_55_requirements"]["checker_fixture"]),
    }
    # Reuse the certified opaque prefix, whose B is entirely covered.
    from_0252 = data["0252_configurations"]
    prefix_cases["567_585"] = (from_0252["opaque_prefix_configuration"],
                               evidence["opaque_prefix_checker_fixture"])
    index, bridge, configs, prefixes = neutral_bridge(
        audit, revised, data["0252_requirements"], fixture, sky, prefix_cases)
    for conf in configs.values():
        assert all(
            conf["first"]["palettes"]["2"][int(i)] ==
            prefixes["567_585"]["candidate"]["palettes"]["2"][int(i)] for i in (1, 2, 3, 9, 10, 12))
    source_masonry = {n: t for n, t in terrain.items() if t["source_palette_bank"] == 1 and t["arcade_by_pen"]}
    rocks = {n: t for n, t in bands["exterior_with_fire"].items() if t["source_palette_bank"] == 7}

    joint_assignments = {}
    for n in source_masonry:
        mapping = dict(current["assignments"][n]["pen_to_index"])
        if mapping.get("6") == 8:
            mapping["6"] = 1
        joint_assignments[n] = {"line": 3, "pen_to_index": mapping}
    for n, t in rocks.items():
        mapped = {p: ROCK_INDEX[int(p)] for p in t["arcade_by_pen"]}
        if t["transparent_pen"] is not None:
            mapped[str(t["transparent_pen"])] = 0
        joint_assignments[n] = {"line": 3, "pen_to_index": mapped}
    shared_words, roles = fit_joint_words(source_masonry | rocks, joint_assignments)
    rock_target = {int(p): i for p, i in revised["coherent_rock_map"].items()}
    rock_target[14] = 11
    # The local search used conceptual slot numbers. Restore the existing
    # 0255 rock indexes (apart from the one pen moved off flame index 14).
    physical = {i: rock_target[p] for p, i in ROCK_INDEX.items()} | {14: 14, 15: 15}
    for i in range(16):
        if i not in physical and i not in physical.values():
            physical[i] = i
    physical.update(zip(sorted(set(range(16)) - physical.keys()),
                        sorted(set(range(16)) - set(physical.values())), strict=True))
    assert len(set(physical.values())) == 16
    for a in joint_assignments.values():
        a["pen_to_index"] = {p: physical[i] for p, i in a["pen_to_index"].items()}
    shared_words = {physical[i]: w for i, w in shared_words.items()}
    roles = {physical[i]: r for i, r in roles.items()}

    complete = {}
    for row, config in configs.items():
        model = deepcopy(config["after_without_rock"])
        model["assignments"].update(joint_assignments)
        for i, w in shared_words.items():
            model["palettes"]["3"][i] = hexword(w)
        source_b = {p: int(audit.color(144 + p, "base", row)["arcade_xbgr555"], 16) for p in index}
        tiles = dict(recount(fixture["tiles"] | rocks | sky, source_b, model))
        checked = check_trajectory({**fixture, "tiles": tiles}, model)
        if checked["status"] != "accepted":
            raise ValueError({s: v["checker"]["errors_by_code"] for s, v in checked["states"].items()})
        shade = contrast(source_masonry | rocks, joint_assignments, model["palettes"])
        assert shade["clear_order_inversions"] == 0
        complete[row] = {"configuration": model, "verification": checked, "masonry_rock_shading": shade}

    # Keep one physical map for every hash in this local proposal. Include
    # all cave aliases of the same rock hashes in the reindexing inventory.
    shared = data["shared"]["shared_pattern_pens_to_keep_separate"]
    local_stable = stable.copy()
    remap = {}
    for h in shared:
        remap[h] = {p: rock_target[int(p)] for p in stable[h]}
        assert stable[h] == remap[h], (h, stable[h], remap[h])
    for n, a in joint_assignments.items():
        t = (source_masonry | rocks)[n]
        assert remap.setdefault(t["indexed_pattern"], a["pen_to_index"]) == a["pen_to_index"]
    local_stable.update(remap)
    assert all(local_stable[h][a] != local_stable[h][b] for h, pairs in shared.items() for a, b in pairs)
    failures = defaultdict(dict)
    for stage, m in cave.items():
        for n, a in m["assignments"].items():
            if n not in corpus:
                continue
            h = corpus[n]["native_indexed_8x8_sha256"]
            if h not in remap:
                continue
            mismatch = {p: [i, remap[h][p]] for p, i in a["pen_to_index"].items() if remap[h][p] != i}
            if mismatch:
                failures[stage][n] = {"line": a["line"], "needs_reallocation": mismatch}

    witnesses = {}
    for seed in (46, 50, 52):
        witness = retained_pixel_counts(audit, seed, 96)
        one = configs[4]["first"]["palettes"]["2"]
        two = configs[4]["after_without_rock"]["palettes"]["2"]
        assert all(one[index[p]] == two[index[p]] for p in witness["retained_bank9_pixels_by_source_pen"])
        witnesses[seed] = {**witness, "recolored_retained_pixels": 0}

    OUT.mkdir(parents=True, exist_ok=True)
    _, ids, ga, gb = locate_usage(audit, data["regional_audit"])
    grids = ({i: label(k) for k, i in ids.items()}, ga, gb)
    cave_pose = cave_scene(audit, grids, cave["entry-46"],
                           revised["cave_configs"]["entry-46"], OUT / "cave_after_0255.png")
    rows = {r[1]: r for r in rows_for(audit, FIRST)}
    # Test whether the joint palette can replace the overlap palette
    # while the last pre-exterior masonry aperture is still visible.
    camera = pose(audit, FIRST, rows[4935], 96)
    a, _, ax, ay, bx, by = visible(audit, camera)
    names, use_grid = pixel_uses(audit, grids, camera, a, ax, ay, bx, by)
    outgoing = configs[4]["after_without_rock"]
    incoming = complete[4]["configuration"]
    recolored = {}
    for i in set(use_grid.ravel()):
        name = names[i]
        if name not in source_masonry:
            continue
        before = outgoing["assignments"][name]
        after = incoming["assignments"][name]
        for pen, index_before in before["pen_to_index"].items():
            if not int(pen):
                continue
            w0 = outgoing["palettes"][str(before["line"])][index_before]
            w1 = incoming["palettes"][str(after["line"])][after["pen_to_index"][pen]]
            count = int(((a & 15 == int(pen)) & (use_grid == i)).sum())
            if w0 != w1 and count:
                recolored.setdefault(name, {})[pen] = {"pixels": count, "from": w0, "to": w1}
    assert recolored
    views = {}
    for x, y, label_, name, local in (
        (4887, 96, "Neutral first sunset | overlap fit", "neutral_first_sunset.png", False),
        (5024, 96, "Joint local fit | masonry, ground and sunset", "joint_local_masonry_rock.png", True),
        (5104, 248, "Joint local fit | returning flames", "joint_local_returning_flames.png", True),
        (5104, 96, "Joint local fit | all sunset pens", "joint_local_all_sunset_pens.png", True),
    ):
        palette = complete[4]["configuration"] if local else configs[4]["first"]
        views[name] = preview(audit, grids, rows[x], y, label_, palette, flame, fire_maps, OUT / name)
    changed = {h: m for h, m in stable.items() if old_stable[h] != m}
    payload = pack_patterns(audit, data["tile_corpus"]["patterns"], local_stable, remap.keys() | changed.keys())
    save(OUT / "local_index_proposal.json", {"revised_pattern_mappings": remap, "packed_pattern_candidates": payload,
                                                                         "all_64_separations_pass": True, "rock_mapping": rock_target,
                            "stable_changed_early_L2_and_B": changed})
    save(OUT / "result.json", {
        "status": "joint_local_fit_with_unresolved_earlier_staging",
        "evidence_sha256": {n: sha256(path.read_bytes()).hexdigest() for n, path in paths.items()},
        "lookahead": {"source_report": "0216", "brown_bank7_retained_into_fortress": True,
                      "purple_banks_8_26_exterior_only": True, "fortress_bank_19_is_additional": True,
                      "allocation_stop_A_publication": 630},
        "neutral_earlier_L2_words": bridge, "bank9_map": index, "neutral_overlap_configurations": configs,
        "restaged_opaque_prefix_checks": prefixes,
        "earlier_cave_configuration_pen14_swap": cave,
        "earlier_cave_permutation_checks": cave_recheck,
        "rock_pen14_verified_cave_and_local_exterior_index": 11,
        "no_recolor_witnesses": witnesses, "local_joint_configurations": complete,
        "l3_shared_roles": {i: [{"source_bank": b, "arcade_word": hexword(w)} for b, w in sorted(v)]
                            for i, v in roles.items()},
        "earlier_candidate_reallocations_required": failures,
        "unsafe_direct_exterior_handoff_witness": {
            "pose": camera, "masonry_recolors_by_use_and_pen": recolored,
            "masonry_pixels_that_would_recolor": sum(v["pixels"] for t in recolored.values() for v in t.values())
        },
        "unchanged_continuous_reference": {"id": "0254", "last_normalized_A_publication": 597},
        "held_fire_and_sunset_owners": ["arcade_mode_8", "0x055C22", "0x059DE8"],
        "cave_preview_pose": cave_pose, "preview_poses": views, "approved_fire_graphics": fire,
    })
    print(f"Neutral overlap L2:10={bridge[10]} | combined local fit: {len(rocks)} rock uses, {len(sky)} bank-9 uses")
    print("No-recolor handoff preserved in all three reference seeds | earlier shared-index reallocation remains")


if __name__ == "__main__":
    main()
