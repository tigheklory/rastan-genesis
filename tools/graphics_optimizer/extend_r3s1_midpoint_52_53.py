#!/usr/bin/env python3
"""Extend the R3-S1 terrain candidate and test the independent B frontier."""
from collections import Counter, defaultdict
from hashlib import sha256

import numpy as np
from PIL import Image, ImageDraw

from analyze_graphics import rgb_from_arcade, rgb_from_genesis
from audit_r3s1_combined import DISPLAY_Y, HEIGHT
from audit_r3s1_first_waterfall_palette import CONSTRAINTS, layer_a_column_owners, tracks_for_tiles, use_inventory
from audit_r3s1_midpoint_51_52 import color_form, fit_family, occupied, phase_words
from check_terrain_palette import check, check_progressive, check_trajectory
from optimize_r3s1_brick_transition import (
    Audit, CAVE, DISPLAY_X, FIRST, OUTPUT as BRICK, PRIOR, REGIONS, REQUIREMENTS as PRECEDING,
    WATER, WIDTH, animation_fixture, collect_old, crop, encoding_counts, forms, label,
    locate_usage, progression, read, save,
)

LEFT, RIGHT = 3328, 3840
REQUIREMENTS = REGIONS.with_name("midpoint_52_53_requirements.json")
RESULT = REGIONS.with_name("midpoint_52_53_progressive_result.json")
PREVIEW = REGIONS.with_name("midpoint_52_53_terrain_preview.png")
SEEDS = (46, 50, 52)
LEASE_SLOTS = {"3/14", "3/15"}


def a_frontier(x):
    return 0 if x <= 160 else 1 + (x - 160) // 8


def pose(audit, seed, row, y):
    live, ax, bx, bn, sky_row, _ = row
    return {"seed_cursor": seed, "live_cursor": live, "a_scroll": [ax, y], "b_scroll": [bx, y],
            "a_publications": a_frontier(ax), "b_publications": bn, "bank9_row": sky_row,
            "b_seed_descriptor": 2 * audit.maincpu[0x507C5 + seed]}


def tiles_for(audit, corpus, a, b):
    cave = {column for column in b if audit.b_data["descriptors"][str(column // 16)]["bank"] == 10}
    counts, active, sources = use_inventory(audit, a, a, cave)
    for column in b - cave:
        descriptor, local = divmod(column, 16)
        desc = audit.b_data["descriptors"][str(descriptor)]
        assert desc["bank"] == 9
        for word in audit.b_data["strips"][str(desc["strip_address"])][local]:
            name = label(("B", word & 0x3fff, 9))
            counts[name] += 1
            sources[name].add(descriptor)
    return tracks_for_tiles(corpus, counts, active, sources)[:3]


def ring_columns(audit, seed, frontiers, sky=False):
    columns = set()
    for frontier in frontiers:
        columns.update(map(int, audit.logical(np.arange(64), frontier)))
    if sky:
        return {16 * seed + col for col in columns}
    owned = defaultdict(set)
    for column in columns:
        page, local = divmod(column, 64)
        owned[seed + page].add(local)
    return owned


def visible(audit, p):
    """Exact original pixels at one matched A/B pose."""
    seed, an, desc, bn = (p[k] for k in ("seed_cursor", "a_publications", "b_seed_descriptor", "b_publications"))
    a, ax, ay = crop(audit.a_ring(seed, an), p["a_scroll"])
    b, bx, by = crop(audit.b_ring(desc, bn), p["b_scroll"])
    return a, b, ax, ay, bx, by


def exposures(audit, p):
    a, b, *_ = visible(audit, p)
    keys, counts = np.unique(b[a == 0], return_counts=True)
    return {str(int(k)): int(n) for k, n in zip(keys, counts)}


def pixel_uses(audit, grids, p, a, ax, ay, bx, by):
    names, grid_a, grid_b = grids
    seed, an, desc, bn = (p[k] for k in ("seed_cursor", "a_publications", "b_seed_descriptor", "b_publications"))
    page, col = np.divmod(audit.logical(ax//8, an), 64)
    au = np.column_stack([grid_a[seed+r][ay//8, c] for r, c in zip(page, col)])
    bu = np.column_stack([grid_b[c][by//8] for c in 16*desc + audit.logical(bx//8, bn)])
    return names, np.where(a != 0, au, bu)


def scope(audit, water, corpus):
    ref = [row for row in progression(audit.maincpu, FIRST)
           if LEFT <= row[1] + DISPLAY_X + WIDTH // 2 < RIGHT]
    desc = audit.b_prog["first_seed_descriptor"]
    a_columns, b_columns = defaultdict(set), set()
    for _, ax, bx, bn, _, _ in ref:
        for page, column in zip(*layer_a_column_owners(audit, ax, a_frontier(ax))):
            a_columns[FIRST + int(page)].add(int(column))
        b_columns.update(map(int, 16 * desc + audit.logical(((np.arange(WIDTH) + bx + DISPLAY_X) & 511)//8, bn)))

    first, last = (pose(audit, FIRST, row, 192) for row in (ref[0], ref[-1]))
    # 0194/0198 source camera envelope with one latched 4-pixel step.
    # A camera inside the requested interval can retain a frontier past
    # the ordinary midpoint. Include its columns, but only as overlap.
    min_x, max_x = LEFT-DISPLAY_X-WIDTH//2, RIGHT-DISPLAY_X-WIDTH//2-1
    an0, an1 = (min_x-166+7)//8, (max_x+16)//8
    release = {}
    a_retained, a_after = defaultdict(set), defaultdict(set)
    b_retained = set()
    for seed in SEEDS:
        offset = (seed - FIRST)*64
        before = range(max(0, an0-offset), an1-offset+1)
        leased = set(water["waterfall_residency"]["frontiers_by_seed"][str(seed)]["full_ring"])
        free = max(leased)+1
        assert min(before) in leased and free in before and not leased.intersection(range(free, max(before)+1))
        for target, ns in ((a_retained, before), (a_after, range(free, max(before)+1))):
            for record, cols in ring_columns(audit, seed, ns).items():
                target[record].update(cols)
        # Include seed 52 initialization and independent forward B carries for continuations.
        # The full A seed-52 record is already present in a_retained.
        b_seed = 2 * audit.maincpu[0x507C5 + seed]
        for carry in ((0,) if seed == FIRST else (-1, 0, 1)):
            frontiers = []
            for row in progression(audit.maincpu, seed, carry):
                n = a_frontier(row[1])
                if n > max(before):
                    break
                if n >= min(before) or seed == 52:
                    frontiers.append(row[3])
            b_retained.update(ring_columns(audit, b_seed, frontiers, sky=True))
        release[seed] = {"last_waterfall_owning_frontier": free-1, "release_at": free,
                         "in_scope_frontiers": [min(before), max(before)]}
    raw, _, _ = tiles_for(audit, corpus, a_columns, b_columns)
    whole, consumers, tracks = tiles_for(audit, corpus, a_retained, b_retained)
    post, post_consumers, _ = tiles_for(audit, corpus, a_after, b_retained)
    assert not post_consumers
    assert not any(corpus["uses"][name]["fire_exception_eligible"] for name in whole)
    return {"center_x_half_open": [LEFT, RIGHT], "first_reference": first, "last_reference": last,
            "a_frontier_overlap_envelope_seed46": [an0, an1],
            "a_frontier_overlap_evidence": "0194 (arcade_pc $0557BA/$055854) and 0198 latched scroll. "
                                           "All rows of retained or newly published columns; no change "
                                           "to interval limits or optimization of the next region.",
            "a_aperture_columns": {r: sorted(c) for r, c in a_columns.items()},
            "b_aperture_columns": sorted(b_columns), "a_full_ring_columns": {r: sorted(c) for r, c in a_retained.items()},
            "b_reference_full_ring_columns": sorted(b_retained), "waterfall_release_by_seed": release,
            "bank9_writer_reference_events": [pose(audit, FIRST, row, 192) for row in ref if row[-1]],
            "reference_aperture_uses": sorted(raw), "tiles": whole,
            "waterfall_consumers": consumers, "original_waterfall_trajectories": tracks,
            "post_waterfall_ring_uses": sorted(post), "applicable_pc080sn_fire_uses": []}, raw


def paired_camera_bound(audit, requirements):
    """All-Y test for the saved B frontiers, with paired scroll lag and retreat."""
    offsets = np.arange(-4, 165)[:, None]
    x_pixels = np.arange(WIDTH)
    proof = {}
    for seed in SEEDS:
        desc = 2 * audit.maincpu[0x507C5 + seed]
        low, high = requirements["waterfall_release_by_seed"][seed]["in_scope_frontiers"]
        holes_by_frontier = {}
        rows = proof[seed] = []
        for carry in ((0,) if seed == FIRST else (-1, 0, 1)):
            checked = 0
            sky_exposure = None
            for row in progression(audit.maincpu, seed, carry):
                _, ax, bx, bn, _, _ = row
                n = a_frontier(ax)
                if n > high:
                    break
                if n < low and seed != 52:
                    continue
                if desc * 16 + bn + 63 < 128*16:
                    continue
                if n not in holes_by_frontier:
                    holes_by_frontier[n] = np.any(audit.a_ring(seed, n) == 0, axis=0)
                holes = holes_by_frontier[n][(x_pixels+ax+DISPLAY_X-offsets) & 511]
                for skew in range(-2, 3):
                    b_phys = ((x_pixels+bx+DISPLAY_X-offsets//2+skew) & 511)//8
                    b_cols = 16*desc + audit.logical(b_phys, bn)
                    # In this reference range every descriptor >=128 is bank 9.
                    assert int(b_cols.max()) < 145*16
                    checked += holes.size
                    if np.any(holes & (b_cols >= 128*16)):
                        sky_exposure = {"a_x": ax, "a_frontier": n, "b_frontier": bn}
                        break
                if sky_exposure:
                    break
            rows.append({"initial_half_carry": carry, "all_y_column_checks": checked,
                         "exposed_bank9": sky_exposure})
    return proof


def independent_frontier_witness(audit):
    # Ghidra $0557BA checks the threshold before adding to A5+$10B8;
    # $055B3C checks it afterwards. With reverse allowed ($020C != 1),
    # 160 -> 158 -> 160 leaves A stream and both scrolls unchanged, but
    # counts one B half-pixel. Eight cycles therefore publish one B column.
    reference = next(row for row in progression(audit.maincpu, FIRST) if row[1] == 3340)
    p = pose(audit, FIRST, reference, 192)
    first = p["b_publications"]
    initial = exposures(audit, p)
    assert not any(144 <= int(key) < 160 for key in initial)
    for extra in range(1, 17):
        p["b_publications"] = first + extra
        actual = exposures(audit, p)
        if any(144 <= int(key) < 160 for key in actual):
            break
    else:
        raise ValueError("Expected independent-frontier exposure witness")
    pens_b9 = {int(key) & 15 for key in actual if 144 <= int(key) < 160}
    pens_b10 = {int(key) & 15 for key in actual if 160 <= int(key) < 176}
    conflict = {i: {"bank9_row3": audit.color(144+i, "base", 3)["genesis_cram"],
                    "bank10_original": audit.color(160+i, "base", "base")["genesis_cram"]}
                for i in pens_b9 & pens_b10}
    # Bank 10 must continue using the verified 0240 realization, which can
    # differ from its original quantized CRAM at the four cave extension slots.
    return {"pose": p, "reference_b_publications": first, "extra_b_publications": extra,
            "cycles_of_left2_right2": 8*extra, "source_qualification": "Worker-state witness. "
            "Requires the movement producer to admit repeated two-pixel reversals with A5+$020C != 1. "
            "No gameplay reachability is claimed.",
            "source_routines": ["0x051096", "0x0557BA", "0x055854", "0x05109C", "0x055BB6", "0x055B3C"],
            "exposed_b_pixels_by_source_entry": actual,
            "shared_numeric_index_conflicts": {str(i): v for i, v in sorted(conflict.items())
                                               if v["bank9_row3"] != v["bank10_original"]}}


def bounded_candidate(audit, req, preceding, earlier, brick, cave, water):
    old = collect_old(earlier) | brick["candidate"]["assignments"]
    kept_palette = brick["candidate"]["palettes"]
    owners = brick["candidate"]["animated_destinations"]
    stable = brick["stable_indexed_mappings"].copy()
    tracks = water["effective_tracks"]
    tiles = {name: tile for name, tile in req["tiles"].items() if not name.endswith("/009") or tile["layer"] != "B"}
    consumers = req["waterfall_consumers"]
    shared = preceding["shared_pattern_pens_to_keep_separate"]
    states = {ln: phase_words(kept_palette, owners, ln) for ln in (2, 3)}
    forms_by_use = {name: color_form(tile, consumers.get(name, {}), tracks) for name, tile in tiles.items()}
    families = defaultdict(list)
    for name, tile in tiles.items():
        families[tile["indexed_pattern"]].append(name)
    mapped, unresolved = {}, {}
    for pattern, names in sorted(families.items()):
        found, diagnostics = fit_family(names, tiles, consumers, forms_by_use, stable.get(pattern), old,
                                      set(map(tuple, shared.get(pattern, []))), states, owners, cap=True)
        if found is None:
            unresolved[pattern] = {"uses": names, "diagnostics": diagnostics}
            continue
        mapped.update(found)
        for assignment in found.values():
            assert stable.setdefault(pattern, assignment["pen_to_index"]) == assignment["pen_to_index"]
    if unresolved:
        return {"status": "unresolved_static_fit", "unresolved": unresolved}
    assert len(shared) == 64 and all(stable[h][p] != stable[h][q] for h, pairs in shared.items() for p, q in pairs)
    assert all(mapped[n] == old[n] for n in mapped.keys() & old.keys())

    candidate = {**brick["candidate"], "assignments": mapped, "geographical_writes": {}}
    fixture = animation_fixture({"tiles": tiles, "trajectory_consumers": consumers,
                                 "animation_domains": water["animation_domains"],
                                 "shared_pattern_pens_to_keep_separate": shared}, tracks)
    fixture["retained_tile_assignments"] = {n: old[n] for n in mapped.keys() & old.keys()}
    lease_check = check_trajectory(fixture, candidate)
    # Revalidate both archived candidates from their actual fixtures.
    previous_cave = check_progressive(cave, earlier["cave"])
    previous_water = check_trajectory(animation_fixture(water, tracks), earlier["waterfall"])
    before_fixture = animation_fixture({**preceding, "trajectory_consumers":
                                        preceding["original_trajectory_consumers"]}, tracks)
    previous_brick = check_trajectory(before_fixture, brick["candidate"])

    after = {n: mapped[n] for n in req["post_waterfall_ring_uses"] if n in mapped}
    assert not LEASE_SLOTS & occupied(after).keys()
    release_candidate = {**candidate, "assignments": after, "animated_destinations": {}}
    # These words are now free. Keep the last mode-9 values until a later
    # configuration actually acquires them for an ordinary consumer.
    phase_checks = {}
    for index, state in enumerate(("initializer", "hold0", "hold1", "hold2", "hold3")):
        words = {str(line): [f"0x{w:04X}" for w in states[line][index]] for line in states}
        post_fixture = {"tiles": {n: tiles[n] for n in after}, "protected_lines": {}}
        phase_checks[state] = check(post_fixture, {**release_candidate, "palettes": words})
    checks = {"preceding_cave": previous_cave, "midpoint50_51": previous_water, "midpoint51_52": previous_brick,
              "midpoint52_53_while_leased": lease_check, "midpoint52_53_after_release": phase_checks}
    assert all(c["status"] == "accepted" for c in (previous_cave, previous_water, previous_brick, lease_check,
                                                  *phase_checks.values()))
    old_slots, new_slots = occupied(brick["candidate"]["assignments"]), occupied(mapped)
    return {"status": "verified_for_qualified_bank10_exposure", "candidate": candidate,
            "released_destinations": sorted(LEASE_SLOTS), "post_release_static_writes": {},
            "stable_indexed_mappings": stable, "all_64_exterior_separations_preserved": True,
            "physical_pattern_inventory": encoding_counts(audit, forms(cave, water) | preceding["tiles"] | tiles,
                                                          {"stable_indexed_mappings": stable}),
            "cram_ownership": {slot: {"retained": sorted(old_slots[slot] & new_slots[slot]),
                                     "incoming": sorted(new_slots[slot] - old_slots[slot]),
                                     "outgoing": sorted(old_slots[slot] - new_slots[slot])}
                               for slot in sorted(old_slots.keys() | new_slots.keys())},
            "checks": checks}


def witness_capacity(audit, grids, candidate, witness):
    """Give a necessary exact-color bound even if incoming B9 can use either line."""
    a, b, ax, ay, bx, by = visible(audit, witness["pose"])
    names, usages = pixel_uses(audit, grids, witness["pose"], a, ax, ay, bx, by)
    pixels = np.where(a != 0, a, b)
    retained = defaultdict(set)
    new_uses = {}
    for i in np.unique(usages):
        name = names[i]
        pens = np.unique(pixels[usages == i] & 15)
        assignment = candidate["assignments"].get(name)
        if assignment is None:
            assert name.endswith("/009") and name.startswith("B/")
            new_uses[name] = pens.tolist()
            continue
        for pen in pens:
            retained[assignment["line"]].add(assignment["pen_to_index"][str(pen)])

    b9_keys = np.unique(b[(a == 0) & (b >> 4 == 9)])
    row = witness["pose"]["bank9_row"]
    wanted = {int(audit.color(int(key), "base", row)["genesis_cram"], 16) for key in b9_keys}
    phases, totals = {}, {}
    for phase in range(5):
        rendered = {phase_words(candidate["palettes"], candidate["animated_destinations"], line)[phase][i]
                    for line, indices in retained.items() for i in indices}
        phases[phase-1] = [f"0x{w:04X}" for w in sorted(wanted - rendered)]
        totals[phase-1] = len(wanted | rendered)
    return {"exposed_bank9_uses_and_pens": new_uses, "retained_visible_slots": {
                str(line): sorted(indices) for line, indices in retained.items()},
            "free_opaque_slots": 30-sum(map(len, retained.values())),
            "additional_exact_words_required_by_waterfall_phase": phases,
            "distinct_exact_words_required_by_waterfall_phase": totals,
            "qualification": "Necessary bound for exact sky words with the visible land and bank-10 tiles "
                             "keeping their current rendered colors. The distinct-word bound holds even "
                             "if all line, index and tile-packing constraints are discarded."}


def preview(audit, grids, candidate, req, witness):
    reference = {row[1]: row for row in progression(audit.maincpu, FIRST)}
    scenes = [
        ("Cave / green brick, waterfall leased", pose(audit, FIRST, reference[3340], 192), 1),
        ("Waterfall slots released", pose(audit, FIRST, reference[3512], 192), 1),
        ("Green brick, background occluded", req["last_reference"], "base"),
        ("Conditional B-frontier lead", witness["pose"], 1),
    ]
    sheet = Image.new("RGB", (1320, 36+len(scenes)*520), "#171e27")
    draw = ImageDraw.Draw(sheet)
    draw.text((12, 10), "R3-S1 midpoint 52–53   |   matched terrain, 2×   |   actors omitted", fill="white")
    details = []
    for row, (title, p, phase) in enumerate(scenes):
        a, b, ax, ay, bx, by = visible(audit, p)
        pixels = np.where(a != 0, a, b)
        an, bn = p["a_publications"], p["b_publications"]
        names, usages = pixel_uses(audit, grids, p, a, ax, ay, bx, by)
        orig = np.zeros((*a.shape, 3), np.uint8)
        gen = np.zeros_like(orig)
        words = {line: phase_words(candidate["palettes"], candidate["animated_destinations"], line)[
            0 if phase == "base" else phase+1] for line in (2, 3)}
        for entry in np.unique(pixels):
            data = audit.color(int(entry), phase, p["bank9_row"])
            orig[pixels == entry] = rgb_from_arcade(int(data["arcade_xbgr555"], 16))
        unmapped = np.zeros(a.shape, dtype=bool)
        for idx in np.unique(usages):
            mask = usages == idx
            ass = candidate["assignments"].get(names[idx])
            if ass is None:
                unmapped |= mask
                continue
            table = np.zeros((16, 3), np.uint8)
            for pen, index in ass["pen_to_index"].items():
                table[int(pen)] = rgb_from_genesis(words[ass["line"]][index])
            gen[mask] = table[pixels[mask] & 15]
        # In the conditional comparison only, mark missing coverage clearly.
        yy, xx = np.indices(a.shape)
        gen[unmapped & (((xx//4) ^ (yy//4)) & 1 == 0)] = (210, 36, 174)
        visible_b = Counter(map(int, b[a == 0] >> 4))
        y = 34 + row*520
        draw.text((12, y), f"{title} | A X {p['a_scroll'][0]} Y {p['a_scroll'][1]} | "
                  f"A/B columns {an}/{bn}", fill="white")
        for col, (label_, image) in enumerate((("Original arcade", orig),
                                             ("Genesis candidate" if not unmapped.any() else
                                              "Genesis candidate, magenta = unresolved bank 9", gen))):
            x = 12 + col*652
            draw.text((x, y+17), label_, fill="white")
            sheet.paste(Image.fromarray(image).resize((640, 480), Image.Resampling.NEAREST), (x, y+34))
        details.append({"title": title, "pose": p, "mode9": phase, "visible_b_pixels_by_bank": dict(visible_b),
                        "unmapped_candidate_pixels": int(unmapped.sum())})
    sheet.save(PREVIEW)
    return details


def main():
    audit = Audit()
    preceding, earlier, brick, cave, water, corpus = map(read, (PRECEDING, PRIOR, BRICK, CAVE, WATER, CONSTRAINTS))
    req, raw = scope(audit, water, corpus)
    prev = preceding["tiles"]
    req.update({"schema": "r3s1_midpoint_52_53_requirements_v1",
                "uses_retained_from_51_52": sorted(raw.keys() & prev.keys()),
                "uses_incoming_since_51_52": sorted(raw.keys() - prev.keys()),
                "uses_outgoing_since_51_52": sorted(prev.keys() - raw.keys()),
                "layer_b_source_palette": audit.b_prog["bank_colors"],
                "layer_b_palette_timing": audit.b_prog["palette_timing"],
                "source_sha256": {path.name: sha256(path.read_bytes()).hexdigest()
                                  for path in (PRECEDING, PRIOR, BRICK, CAVE, WATER, CONSTRAINTS, REGIONS)}})
    save(REQUIREMENTS, req)
    result = bounded_candidate(audit, req, preceding, earlier["candidate"], brick["verification"], cave, water)
    save(RESULT, result)
    result["paired_scroll_and_reference_frontiers"] = paired_camera_bound(audit, req)
    result["conditional_independent_b_frontier"] = witness = independent_frontier_witness(audit)
    if "candidate" in result:
        _, ids, grid_a, grid_b = locate_usage(audit, read(REGIONS))
        grids = ({i: label(key) for key, i in ids.items()}, grid_a, grid_b)
        palette = result["candidate"]["palettes"]
        demand = witness["exposed_b_pixels_by_source_entry"]
        witness["bank9_words_missing_from_frozen_l2"] = {
            key: audit.color(int(key), "base", witness["pose"]["bank9_row"])["genesis_cram"]
            for key in demand if int(key)//16 == 9 and
            audit.color(int(key), "base", witness["pose"]["bank9_row"])["genesis_cram"] not in palette["2"]}
        witness["capacity_with_retained_words"] = witness_capacity(audit, grids, result["candidate"], witness)
        result["terrain_previews"] = preview(audit, grids, result["candidate"], req, witness)
        result["status"] = "partial_independent_bank9_exposure_unallocated"
    result["requirements_sha256"] = sha256(REQUIREMENTS.read_bytes()).hexdigest()
    save(RESULT, result)
    print(result["status"], "reference aperture uses", len(raw),
          "candidate uses", len(result.get("candidate", {}).get("assignments", {})),
          "extra B publications for witness", witness["extra_b_publications"])


if __name__ == "__main__":
    main()
