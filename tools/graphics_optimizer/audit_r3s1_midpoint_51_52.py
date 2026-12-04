#!/usr/bin/env python3
"""Check the frozen 0234 palette against the next midpoint interval."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations, product

import numpy as np

from audit_r3s1_first_waterfall_palette import (
    Audit, CONSTRAINTS, DISPLAY_X, FIRST, REGIONS, WIDTH, layer_a_column_owners, progression,
    save, tracks_for_tiles, use_inventory,
)
from audit_r3s1_waterfall_two_entry import REQUIREMENTS as WATER, animation_fixture
from build_r3s1_cave_palette_fixture import crop
from check_terrain_palette import check_trajectory
from extract_r3s1_tile_constraints import label, locate_usage, read
from optimize_r3s1_cave_waterfall import OUTPUT as PRIOR
from solve_terrain_palette import distance, lab

LEFT, RIGHT = 2816, 3328
REQUIREMENTS = REGIONS.with_name("midpoint_51_52_requirements.json")
RESULT = REGIONS.with_name("midpoint_51_52_compatibility.json")
LIMIT = {2: 20, 3: 22}


def collect(audit, water, geo):
    a_columns = defaultdict(set)
    b_columns = set()
    reference = []
    seed_b = audit.b_prog["first_seed_descriptor"]
    for live, ax, bx, bn, row, _ in progression(audit.maincpu, FIRST):
        center = ax + DISPLAY_X + WIDTH // 2
        if not LEFT <= center < RIGHT:
            continue
        an = 1 + (ax - 160) // 8
        assert live == FIRST + 1 + an // 64
        owners, local = layer_a_column_owners(audit, ax, an)
        for owner, col in zip(owners.tolist(), local.tolist()):
            a_columns[FIRST + owner].add(col)
        physical_b = ((np.arange(WIDTH) + bx + DISPLAY_X) & 511) // 8
        b_columns.update((16 * seed_b + audit.logical(physical_b, bn)).tolist())
        reference.append([live, ax, bx, an, bn, row])

    frontiers = [p[3] for p in reference]
    lease = water["waterfall_residency"]
    assert set(frontiers) <= set(lease["frontiers_by_seed"][str(FIRST)]["full_ring"])

    # Whole columns remain in the requirements. This independent pixel crop
    # shows where brick and waterfall can actually coexist on a shared pose.
    first_possible_brick_x = None
    witness = None
    waterfall_keys = list(map(int, water["trajectories"]))
    for live, ax, bx, an, bn, _ in reference:
        cols = (np.arange(WIDTH) + ax + DISPLAY_X) & 511
        # Before the brick backing coordinate reaches the right edge, the
        # whole-column inventory must still retain earlier art.
        if ax + DISPLAY_X + WIDTH <= geo["regions"]["green_brick"]["source_x_half_open"][0]:
            continue
        a_ring = audit.a_ring(FIRST, an)
        camera_columns = a_ring[:, cols]
        if not np.any(camera_columns >> 4 == 1):
            continue
        if first_possible_brick_x is None:
            first_possible_brick_x = ax
        for y in (96, 128, 160, 192, 208, 224, 240, 252):
            a, _, _ = crop(a_ring, (ax, y))
            brick = int(np.count_nonzero(a >> 4 == 1))
            animated = int(np.count_nonzero(np.isin(a, waterfall_keys)))
            if brick and animated:
                b, _, _ = crop(audit.b_ring(seed_b, bn), (bx, y))
                b_visible = b[a == 0]
                assert len(b_visible) and np.all(b_visible >> 4 == 10)
                view = {"live_cursor": live, "seed_cursor": FIRST, "a_scroll": [ax, y], "b_scroll": [bx, y],
                        "a_publications": an, "b_publications": bn, "b_seed_descriptor": seed_b,
                        "bank1_pixels": brick, "waterfall_owned_pixels": animated,
                        "visible_bank10_pixels": int(len(b_visible))}
                if witness is None or brick > witness["bank1_pixels"]:
                    witness = view
    if witness is not None:
        _, ids, grid_a, _ = locate_usage(audit, geo)
        names = {i: label(key) for key, i in ids.items()}
        an = witness["a_publications"]
        a, ax, ay = crop(audit.a_ring(FIRST, an), witness["a_scroll"])
        owner, local = np.divmod(audit.logical(ax // 8, an), 64)
        usage = np.column_stack([grid_a[FIRST + record][ay // 8, column]
                                 for record, column in zip(owner, local)])
        brick = a >> 4 == 1
        witness["bank1_visible_pens_by_tile_use"] = {
            names[i]: np.unique(a[brick & (usage == i)] & 15).tolist() for i in np.unique(usage[brick])
        }
    counts, active, sources = use_inventory(audit, a_columns, a_columns, b_columns)
    tiles, consumers, tracks, animated = tracks_for_tiles(read(CONSTRAINTS), counts, active, sources)
    return {
        "viewport_center_half_open": [LEFT, RIGHT],
        "viewport_footprint_half_open": [LEFT-WIDTH//2, RIGHT+WIDTH//2-1],
        "layer_a_columns_by_owner": {r: sorted(c) for r, c in sorted(a_columns.items())},
        "b_seed_descriptor": seed_b, "b_logical_columns": sorted(b_columns),
        "b_descriptors": sorted({c//16 for c in b_columns}),
        "b_publications_inclusive": [min(p[4] for p in reference), max(p[4] for p in reference)],
        "bank9_writer_rows_while_bank10_resident": sorted({p[-1] for p in reference}),
        "reference_tuple_fields": ["live_cursor", "a_scroll_x", "b_scroll_x", "a_publications",
                                   "b_publications", "bank9_row"],
        "first_reference": reference[0], "last_reference": reference[-1],
        "first_bank1_horizontal_exposure_ax_all_y": first_possible_brick_x,
        "cave_green_brick_waterfall_witness": witness,
        "scope": "All rows in the published columns of the ordinary seed-46 forward reference. "
                 "Pixel witness uses an admitted Y sample, with both layers tested at the same pose. "
                 "Reverse and checkpoint lease safety is inherited separately from 0233.",
    }, tiles, consumers, tracks, animated


def phase_words(palettes, owners, line):
    initial = tuple(int(w, 16) for w in palettes[str(line)])
    phases = [initial]
    for phase in range(4):
        active = list(initial)
        for slot, owner in owners.items():
            l, index = map(int, slot.split("/"))
            if l == line:
                active[index] = int(owner["active_words"][phase], 16)
        phases.append(tuple(active))
    return phases


def color_form(tile, dynamic, tracks):
    states = []
    for phase in range(-1, 4):
        colors = {p: int(w, 16) for p, w in tile["arcade_by_pen"].items()}
        for p in dynamic:
            track = tracks[p]
            word = track["initial"] if phase == -1 else track["phases"][phase]
            colors[p] = int(word["arcade_xbgr555"], 16)
        states.append(colors)
    return states


def line_choices(tile, dynamic, line, words, form, fixed, cap, owners):
    """Filter candidate indices using ownership, opaque black and visual distance."""
    slots = {}
    near = {}
    reserved = {int(slot.split("/")[1]) for slot in owners if slot.startswith(f"{line}/")}
    for pen, raw in form[0].items():
        if pen in dynamic:
            legal = [int(pen)] if line == 3 else []
        else:
            legal = [i for i in range(1, 16) if i not in reserved and (raw != 0 or words[0][i] == 0)]
            if legal:
                d, i = min((distance(raw, words[0][i], True), i) for i in legal)
                near[pen] = {"source": f"0x{raw:04X}", "nearest_index": i,
                             "nearest_cram": f"0x{words[0][i]:04X}", "delta_e_00": round(d, 4)}
            if cap:
                legal = [i for i in legal if distance(raw, words[0][i], True) <= LIMIT[line]]
        pinned = tile["source_to_fixed_destination_index"].get(pen)
        if fixed is not None:
            pinned = fixed[pen]
        slots[pen] = tuple(i for i in legal if pinned is None or i == pinned)
    return slots, near


def fit_family(names, tiles, consumers, forms, fixed, old, shared, palettes, owners, cap):
    choices = {}
    diagnostics = {}
    for name in names:
        tile = tiles[name]
        lines = [old[name]["line"]] if name in old else tile["allowed_lines"]
        if name in consumers:
            lines = [line for line in lines if line == 3]
        choices[name] = {}
        diagnostics[name] = {}
        for line in lines:
            palette = palettes[line]
            allowed, near = line_choices(tile, consumers.get(name, {}), line, palette, forms[name],
                                         fixed, cap, owners)
            diagnostics[name][str(line)] = {
                "candidate_indices_by_pen": allowed, "nearest_unpinned_legal_entry_by_pen": near}
            if all(allowed.values()):
                choices[name][line] = allowed

    # One mapping per exact packed pattern. There are only two lines to
    # enumerate for each palette variant. Empty domains fail before recursion.
    for lines in product(*(choices[name] for name in names)):
        uses = list(zip(names, lines))
        pens = sorted(forms[names[0]][0], key=int)
        assert all(set(forms[n][0]) == set(pens) for n in names)
        domains = {p: set.intersection(*(set(choices[n][line][p]) for n, line in uses)) for p in pens}

        def compatible(assigned, pen, index):
            for other, slot in assigned.items():
                if index == slot and ((pen, other) in shared or (other, pen) in shared):
                    return False
                for n, ln in uses:
                    for source, palette in zip(forms[n], palettes[ln]):
                        a, b = source[pen], source[other]
                        x, y = palette[index], palette[slot]
                        if (a == b) != (x == y):
                            return False
                        # Approved owner phases replace the clocked pairs;
                        # the ordinary static shades retain clear lightness ordering.
                        if cap and pen not in consumers.get(n, {}) and other not in consumers.get(n, {}):
                            gap = lab(a, False)[0] - lab(b, False)[0]
                            if abs(gap) >= 3 and gap * (lab(x, True)[0] - lab(y, True)[0]) <= 0:
                                # Frozen, independently accepted 0234 assignments are unchanged.
                                if n not in old:
                                    return False
            return True

        def preference(pen, i):
            return (sum(distance(forms[n][0][pen], palettes[line][0][i], True)
                        for n, line in uses if pen not in consumers.get(n, {})),
                    i != int(pen), i)

        def search(assigned, remaining):
            if not remaining:
                return assigned
            pen = min(remaining, key=lambda p: (len(remaining[p]), int(p)))
            other_pens = {p: slots for p, slots in remaining.items() if p != pen}
            for index in sorted(remaining[pen], key=lambda i: preference(pen, i)):
                mapped = assigned | {pen: index}
                possible = {p: tuple(i for i in slots if compatible({pen: index}, p, i))
                            for p, slots in other_pens.items()}
                if all(possible.values()):
                    answer = search(mapped, possible)
                    if answer is not None:
                        return answer
            return None

        mapping = search({}, domains)
        if mapping is None:
            continue
        if tiles[names[0]]["transparent_pen"] is not None:
            mapping["0"] = 0
        return {name: {"line": line, "pen_to_index": mapping} for name, line in uses}, diagnostics
    return None, diagnostics


def occupied(assignments):
    slots = defaultdict(set)
    for name, assignment in assignments.items():
        line = assignment["line"]
        for i in set(assignment["pen_to_index"].values()) - {0}:
            slots[f"{line}/{i}"].add(name)
    return slots


def brick_capacity(tile, words, reserved, limit):
    """Prove the closest feasible color-depth assignment on a frozen line."""
    sources = {p: int(v, 16) for p, v in tile["arcade_by_pen"].items()}
    assert len(set(sources.values())) == len(sources)
    palette = {words[i] for i in range(1, 16) if i not in reserved}
    costs = {p: {w: distance(arcade, w, True) for w in sorted(palette) if arcade != 0 or w == 0}
             for p, arcade in sources.items()}

    def deficient_at(threshold):
        allowed = {p: {w for w, d in choices.items() if d <= threshold} for p, choices in costs.items()}
        for size in range(1, len(allowed) + 1):
            for pens in combinations(allowed, size):
                union = set.union(*(allowed[p] for p in pens))
                if len(union) < size:
                    return {"source_pens": list(pens),
                            "source_words": [f"0x{sources[p]:04X}" for p in pens],
                            "available_distinct_cram_words": [f"0x{w:04X}" for w in sorted(union)]}
        return None

    # Hall's matching criterion is exact for this one-use pattern family:
    # every distinct source pen needs a different word, and all destination
    # words are already fixed. Color ordering is omitted from this lower bound.
    thresholds = sorted({value for row in costs.values() for value in row.values()})
    first_fit = next((x for x in thresholds if deficient_at(x) is None), None)
    return {"source_distinct_opaque_colors": len(sources),
            "depth_only_minimum_possible_peak_delta_e_00": round(first_fit, 4) if first_fit is not None else None,
            "deficiency_at_0234_line_limit": deficient_at(limit),
            "deficiency_at_delta_e_22": deficient_at(22)}


def main():
    water, previous = read(WATER), read(PRIOR)
    prior = previous["candidate"]
    old = {name: ass for interval in [*prior["cave"]["configurations"].values(), prior["cave"]["regression"],
                                     prior["waterfall"]] for name, ass in interval["assignments"].items()}
    prior_active = prior["waterfall"]["assignments"]
    stable = prior["stable_indexed_mappings"]
    shared = prior["exterior_separability_check"]
    palette = prior["waterfall"]["palettes"]
    owners = prior["waterfall"]["animated_destinations"]
    tracks = water["effective_tracks"]
    geometry, tiles, consumers, original_tracks, active = collect(Audit(), water, read(REGIONS))
    new_names = tiles.keys() - prior_active.keys()
    outgoing = prior_active.keys() - tiles.keys()
    retained_names = tiles.keys() & prior_active.keys()
    requirements = {
        "schema": "r3s1_midpoint_51_52_requirements_v1", "scope": geometry, "tiles": tiles,
        "retained_uses": sorted(retained_names), "incoming_uses": sorted(new_names),
        "outgoing_uses": sorted(outgoing), "waterfall_active_uses": active,
        "original_trajectory_consumers": consumers, "original_source_trajectories": original_tracks,
        "effective_tracks": tracks, "animation_domains": water["animation_domains"],
        "waterfall_lease": water["waterfall_residency"], "layer_b_progression": water["sky_ownership"],
        "shared_pattern_pens_to_keep_separate": {h: v["pairs"] for h, v in shared.items()},
        "source_sha256": {file.name: sha256(file.read_bytes()).hexdigest()
                          for file in (CONSTRAINTS, REGIONS, WATER, PRIOR)},
    }
    save(REQUIREMENTS, requirements)

    variants = defaultdict(list)
    for name, t in tiles.items():
        variants[t["indexed_pattern"]].append(name)
    palettes = {ln: phase_words(palette, owners, ln) for ln in (2, 3)}
    forms = {n: color_form(tile, consumers.get(n, {}), tracks) for n, tile in tiles.items()}
    assigned, unfit = {}, {}
    for pattern, names in sorted(variants.items()):
        fixed = stable.get(pattern)
        pairs = {tuple(pair) for pair in shared.get(pattern, {}).get("pairs", [])}
        fitted, details = fit_family(names, tiles, consumers, forms, fixed, old,
                                     pairs, palettes, owners, cap=True)
        if fitted is None:
            depth_fit, depth_details = fit_family(names, tiles, consumers, forms, fixed, old,
                                                   pairs, palettes, owners, cap=False)
            unfit[pattern] = {"uses": names, "frozen_indices": fixed,
                              "fits_hardware_color_depth_only": depth_fit is not None,
                              "hardware_depth_only_example": depth_fit,
                              "bounded_domains": details, "depth_only_domains": depth_details}
            if len(names) == 1 and tiles[names[0]]["source_palette_bank"] == 1:
                tile = tiles[names[0]]
                unfit[pattern]["frozen_line_color_matching_proof"] = {
                    str(line): brick_capacity(tile, palettes[line][0], {14, 15} if line == 3 else set(), LIMIT[line])
                    for line in tile["allowed_lines"]
                }
        else:
            assigned.update(fitted)
    assert all(assigned.get(n) == old[n] for n in tiles.keys() & old.keys())
    accepted_tiles = {n: tiles[n] for n in assigned}
    fixture = animation_fixture({**requirements, "tiles": accepted_tiles,
                                 "trajectory_consumers": {n: d for n, d in consumers.items() if n in assigned}},
                                tracks)
    fixture["retained_tile_assignments"] = {n: old[n] for n in assigned.keys() & old.keys()}
    model = {"palettes": palette, "assignments": assigned, "animation_domains": water["animation_domains"],
             "animated_destinations": owners, "geographical_writes": {}}
    checked = check_trajectory(fixture, model)
    assert checked["status"] == "accepted"
    depth_only = None
    if unfit and all(case["fits_hardware_color_depth_only"] for case in unfit.values()):
        full_assignments = assigned | {
            n: a for case in unfit.values() for n, a in case["hardware_depth_only_example"].items()
        }
        complete = animation_fixture({**requirements, "trajectory_consumers": consumers}, tracks)
        complete["retained_tile_assignments"] = fixture["retained_tile_assignments"]
        depth_check = check_trajectory(complete, {**model, "assignments": full_assignments})
        depth_only = {"status": depth_check["status"], "checked_uses": len(full_assignments),
                      "reason_excluded": "This fit exceeds the accepted static color limits.",
                      "state_checks": {s: row["checker"]["status"] for s, row in depth_check["states"].items()}}
    before, after = occupied(prior_active), occupied(assigned)
    retained_slots = occupied({n: prior_active[n] for n in retained_names})
    incoming_slots = occupied({n: assigned[n] for n in new_names & assigned.keys()})
    incoming_colors = Counter((tiles[n]["source_palette_bank"], raw, tiles[n]["exact_cram_by_pen"][p])
                              for n in new_names for p, raw in tiles[n]["arcade_by_pen"].items()
                              if p not in consumers.get(n, {}))
    ordinary_frozen_words = {word for ln, values in palette.items() for i, word in enumerate(values)
                             if i and f"{ln}/{i}" not in owners}
    payload = {
        "schema": "r3s1_midpoint_51_52_compatibility_v1",
        "status": "frozen_palette_compatible" if not unfit else "frozen_palette_conflicts",
        "requirements_sha256": sha256(REQUIREMENTS.read_bytes()).hexdigest(),
        "palette_and_verified_mappings": model, "complete_extension_verified": not unfit,
        "per_line_max_static_delta_e_00": LIMIT,
        "unchanged_prior_palettes": {"unleased": prior["cave"]["regression"]["palettes"], "leased": palette},
        "all_64_exterior_checks_preserved": all(
            stable[h][p] != stable[h][q] for h, row in shared.items() for p, q in row["pairs"]),
        "frozen_slot_ownership": {
            "retained_consumers": {s: sorted(v) for s, v in retained_slots.items()},
            "incoming_compatible_consumers": {s: sorted(v) for s, v in incoming_slots.items()},
            "outgoing_consumers": {s: sorted(set(v) & outgoing) for s, v in before.items() if set(v) & outgoing},
            "released_by_outgoing_consumers": sorted(before.keys() - retained_slots.keys() - owners.keys()),
            "unreferenced_after_compatible_assignments": sorted({f"{ln}/{i}" for ln in (2,3) for i in range(1,16)}
                                                                - after.keys() - owners.keys()),
            "animation_destinations": owners,
        },
        "incoming_static_source_colors": [
            {"bank": bank, "arcade": raw, "exact_cram": exact, "pen_uses": count,
             "exact_word_has_static_slot": exact in ordinary_frozen_words}
            for (bank, raw, exact), count in sorted(incoming_colors.items())],
        "unresolved_patterns": unfit, "independent_check_for_assigned_uses": checked,
        "hardware_color_depth_only_crosscheck": depth_only,
        "counts": {"by_layer": dict(Counter(t["layer"] for t in tiles.values())),
                   "incoming": len(new_names), "retained": len(retained_names), "outgoing": len(outgoing),
                   "animated": len(consumers), "incoming_animated": len(new_names & consumers.keys()),
                   "unresolved_uses": sum(len(row["uses"]) for row in unfit.values()),
                   "new_source_hashes": len(variants.keys() - stable.keys())},
    }
    save(RESULT, payload)
    print(payload["status"], payload["counts"], flush=True)


if __name__ == "__main__":
    main()
