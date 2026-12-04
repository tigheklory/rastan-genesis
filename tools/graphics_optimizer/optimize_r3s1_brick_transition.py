#!/usr/bin/env python3
"""Fit the green-brick entrance with only the three released static slots."""
from collections import defaultdict
from hashlib import sha256
from itertools import product

import numpy as np
from PIL import Image, ImageDraw

from analyze_graphics import rgb_from_arcade, rgb_from_genesis
from audit_r3s1_midpoint_51_52 import (
    Audit, DISPLAY_X, FIRST, REGIONS, REQUIREMENTS, RESULT, WATER, WIDTH,
    color_form, crop, fit_family, occupied, phase_words, progression, read, save,
)
from audit_r3s1_waterfall_two_entry import animation_fixture
from check_terrain_palette import check_progressive, check_trajectory
from extend_initial_cave_palette import REQUIREMENTS as CAVE
from extract_r3s1_tile_constraints import label, locate_usage
from optimize_r3s1_cave_waterfall import OUTPUT as PRIOR, encoding_counts, forms
from solve_terrain_palette import CRAM_WORDS, distance, hexword, lab

OUTPUT = REQUIREMENTS.with_name("cave_green_brick_transition_result.json")
PREVIEW = REQUIREMENTS.with_name("cave_green_brick_transition_preview.png")
SLOTS = (3, 4, 5)
CHANGING = {f"3/{i}" for i in SLOTS}


def collect_old(prior):
    return {n: a for case in [*prior["cave"]["configurations"].values(), prior["cave"]["regression"],
                             prior["waterfall"]] for n, a in case["assignments"].items()}


def fit_palette(requirements, prior, frozen):
    tiles = requirements["tiles"]
    consumers = requirements["original_trajectory_consumers"]
    tracks = requirements["effective_tracks"]
    forms_by_use = {n: color_form(tile, consumers.get(n, {}), tracks) for n, tile in tiles.items()}
    old = collect_old(prior)
    prior_model = prior["waterfall"]
    animated = prior_model["animated_destinations"]
    stable = prior["stable_indexed_mappings"]
    exterior = requirements["shared_pattern_pens_to_keep_separate"]
    families = defaultdict(list)
    for name, tile in tiles.items():
        families[tile["indexed_pattern"]].append(name)
    safe = {}
    brick = {}
    before = frozen["palette_and_verified_mappings"]["assignments"]
    trial_base = {k: words.copy() for k, words in prior_model["palettes"].items()}
    trial_words = {ln: phase_words(trial_base, animated, ln) for ln in (2, 3)}
    for digest, names in sorted(families.items()):
        separate = {tuple(pair) for pair in exterior.get(digest, [])}
        if any(tiles[n]["source_palette_bank"] == 1 for n in names):
            assert all(tiles[n]["source_palette_bank"] == 1 for n in names)
            brick[digest] = names
            continue
        if all(n in before and (before[n]["line"] != 3 or
                                not set(before[n]["pen_to_index"].values()).intersection(SLOTS))
               for n in names):
            safe.update({n: before[n] for n in names})
            continue
        # These families can enter before the brick switch. Keep all their
        # indices away from static entries whose colors change at the switch.
        reserved = animated | {slot: None for slot in CHANGING}
        result, diagnostic = fit_family(names, tiles, consumers, forms_by_use, stable.get(digest), old,
                                        separate, trial_words, reserved, cap=True)
        if result is None:
            return None, {"stage": "preswitch_terrain", "blocked_pattern": digest,
                          "uses": names, "diagnostic": diagnostic}
        safe.update(result)
    assert len(safe) + sum(map(len, brick.values())) == len(tiles)
    assert all(safe[n] == old[n] for n in old.keys() & tiles.keys())

    # Candidate greens remain close to the arcade sources ($0180/$0280).
    # Test a bounded neighborhood and the exact-quantization hypothesis.
    # Reuse the bridge's constraint checker for one representative per source
    # pen form, then expand its decision to every exact matching form.
    common_forms = defaultdict(list)
    for names in brick.values():
        assert len(names) == 1
        n = names[0]
        assert tiles[n]["indexed_pattern"] not in stable and n not in old
        common_forms[tuple(sorted(tiles[n]["arcade_by_pen"].items()))].append(n)
    sorted_forms = sorted(common_forms.values(), key=lambda ns: (-len(tiles[ns[0]]["arcade_by_pen"]), ns[0]))
    greens = [[w for w in CRAM_WORDS if distance(raw, w, True) <= bound]
              for raw, bound in ((0x0180, 9), (0x0280, 12))]
    stats = {"candidates_by_green": list(map(len, greens)), "strict_fits": 0, "trials": []}
    best = None
    strongest_partial = None
    for green_a, green_b in product(*greens):
        if green_a == green_b:
            continue
        palette = {k: words.copy() for k, words in trial_base.items()}
        palette["3"][3:6] = [hexword(w) for w in (0, green_a, green_b)]
        phases = {ln: phase_words(palette, animated, ln) for ln in (2, 3)}
        mapped = {}
        errors = []
        for names in sorted_forms:
            n = names[0]
            choice, _ = fit_family([n], tiles, consumers, forms_by_use, None, old, set(),
                                   phases, animated, cap=True)
            if choice is None:
                errors.extend(names)
                continue
            model = choice[n]
            assert model["line"] == 3
            # Black and both green source indices use their chosen dedicated
            # shade whenever present; enforce this independently of fit order.
            desired = {"2": 3, "10": 4, "12": 5}
            if any(model["pen_to_index"][p] != i for p, i in desired.items()
                   if p in model["pen_to_index"]):
                errors.extend(names)
            else:
                mapped.update({name: model for name in names})
        row = {"changed_l3_words": palette["3"][3:6], "blocked_brick_uses": sorted(errors)}
        stats["trials"].append(row)
        if errors:
            if strongest_partial is None or len(mapped) > len(strongest_partial[1]):
                strongest_partial = (palette, mapped, errors)
            continue
        metrics = brick_metrics(tiles, mapped, palette)
        row["brick_color_metrics"] = metrics
        stats["strict_fits"] += 1
        score = (metrics["peak_delta_e_00"], metrics["placement_weighted_mean_delta_e_00"],
                 distance(0x0180, green_a, True) + distance(0x0280, green_b, True), green_a, green_b)
        if best is None or score < best[0]:
            best = (score, palette, safe | mapped, metrics)
    if best is None:
        palette, mapped, blocked = strongest_partial
        stats["strongest_partial"] = {"palettes": palette, "assignments": safe | mapped,
                                      "blocked_brick_uses": sorted(blocked)}
    return best, stats


def brick_metrics(tiles, assignments, palette):
    total = weighted = 0
    peak = 0
    used = {}
    for n, assignment in assignments.items():
        tile = tiles[n]
        words = palette[str(assignment["line"])]
        colors = {p: (int(raw, 16), int(words[assignment["pen_to_index"][p]], 16))
                  for p, raw in tile["arcade_by_pen"].items()}
        for p, (raw, target) in colors.items():
            d = distance(raw, target, True)
            weight = tile["placement_pixel_weights"][p]
            weighted += weight * d
            total += weight
            peak = max(peak, d)
            used[p] = {"arcade": hexword(raw), "genesis": hexword(target), "delta_e_00": round(d, 4)}
        for p, q in tile["distinct_source_pen_pairs"]:
            a, b = colors[str(p)], colors[str(q)]
            gap = lab(a[0], False)[0] - lab(b[0], False)[0]
            if abs(gap) >= 3:
                assert gap * (lab(a[1], True)[0] - lab(b[1], True)[0]) > 0
    return {"placement_weighted_mean_delta_e_00": round(weighted/total, 4),
            "peak_delta_e_00": round(peak, 4),
            "pen_color_examples": used, "compared_clear_luminance_pairs_preserved": True}


def transition_proof(audit, prior, requirements, assignments):
    old = collect_old(prior)
    old_users = {n for n, a in old.items() if a["line"] == 3 and set(a["pen_to_index"].values()).intersection(SLOTS)}
    new_users = {n for n, a in assignments.items() if a["line"] == 3 and set(a["pen_to_index"].values()).intersection(SLOTS)}
    assert all(n.endswith("/001") for n in new_users)
    scope = requirements["scope"]
    max_frontier = scope["last_reference"][3]
    end_record = FIRST + max_frontier // 64 + 1
    record_columns = {}
    for record in range(FIRST, end_record + 1):
        pairs = [set(), set()]
        for col, _, code, attr, _ in audit.a_data[record]["backing_map_cells"]:
            name = label(("A", code, attr & 511))
            if name in old_users:
                pairs[0].add(col)
            if name in new_users:
                pairs[1].add(col)
        record_columns[record] = pairs
    seed_proofs = {}
    for seed in (46, 50, 52):
        old_frontiers, new_frontiers, possible_overlaps = [], [], []
        # Compare equivalent source progress, up to the task's last frontier.
        for n in range(max(0, max_frontier - (seed - FIRST)*64) + 1):
            owners = [divmod(int(x), 64) for x in audit.logical(np.arange(64), n)]
            flags = [any(col in record_columns[seed+page][i] for page, col in owners) for i in (0, 1)]
            if flags[0]:
                old_frontiers.append(n)
            if flags[1]:
                new_frontiers.append(n)
            if all(flags):
                possible_overlaps.append(n)
        seed_proofs[seed] = {
            "last_old_slot_consumer_publication": max(old_frontiers, default=None),
            "first_new_slot_consumer_publication": min(new_frontiers, default=None),
            "possible_full_ring_overlaps": possible_overlaps,
        }
    assert all(not proof["possible_full_ring_overlaps"] for proof in seed_proofs.values())
    first = seed_proofs[46]
    switch = scope["first_reference"][3]
    assert first["last_old_slot_consumer_publication"] < switch < first["first_new_slot_consumer_publication"]
    return {
        "source_columns": {r: {"old": sorted(p[0]), "new": sorted(p[1])} for r, p in record_columns.items()},
        "whole_ring_proofs_by_seed": seed_proofs,
        "ordinary_reference_switch": {"publication": switch, "viewport_center_x": scope["viewport_center_half_open"][0],
                                      "live_cursor": scope["first_reference"][0]},
        "first_reference_brick_exposure_a_x": scope["first_bank1_horizontal_exposure_ax_all_y"],
        "safe_publication_window_seed46_inclusive": [first["last_old_slot_consumer_publication"]+1,
                                                    first["first_new_slot_consumer_publication"]],
        "timing_rule": "Apply once after the last old columns disappear, no later than the commit of the first "
                       "new owning column. Reversal alone does not undo the published frontier. Keep the new "
                       "words on reversal after the switch, and select the appropriate words before presenting "
                       "a rebuilt checkpoint ring. A coordinate crossing alone cannot select CRAM.",
        "checkpoint_limit": "Proof covers ownership of the changed slots by audited uses. It does not certify "
                            "all tile colors on a seed-52 viewport extending beyond midpoint 52.",
    }


def verify(requirements, cave, water, prior, palette, assignments, audit):
    tracks = requirements["effective_tracks"]
    old = collect_old(prior)
    consumers = requirements["original_trajectory_consumers"]
    earlier = check_progressive(cave, prior["cave"])
    first_waterfall = animation_fixture(water, tracks)
    first_check = check_trajectory(first_waterfall, prior["waterfall"])
    fixture = animation_fixture({**requirements, "trajectory_consumers": consumers}, tracks)
    fixture["retained_tile_assignments"] = {n: old[n] for n in old.keys() & assignments.keys()}
    candidate = {"palettes": palette, "assignments": assignments,
                 "animation_domains": prior["waterfall"]["animation_domains"],
                 "animated_destinations": prior["waterfall"]["animated_destinations"],
                 "geographical_writes": {"brick_transition": {slot: palette["3"][int(slot.split("/")[1])]
                                                             for slot in sorted(CHANGING)}}}
    new = check_trajectory(fixture, candidate)
    assert earlier["status"] == first_check["status"] == new["status"] == "accepted"
    # New non-brick tile mappings are valid on both sides, including during
    # a reversal in the overlap window before any brick has to use new CRAM.
    preswitch = {n: a for n, a in assignments.items() if requirements["tiles"][n]["source_palette_bank"] != 1}
    overlap = {**fixture, "tiles": {n: requirements["tiles"][n] for n in preswitch}}
    old_palette = prior["waterfall"]["palettes"]
    preswitch_check = check_trajectory(overlap, {**candidate, "palettes": old_palette,
                                                 "assignments": preswitch, "geographical_writes": {}})
    assert preswitch_check["status"] == "accepted"

    stable = prior["stable_indexed_mappings"].copy()
    tiles = forms(cave, water) | requirements["tiles"]
    for n, a in assignments.items():
        digest = tiles[n]["indexed_pattern"]
        assert stable.setdefault(digest, a["pen_to_index"]) == a["pen_to_index"]
    exterior = requirements["shared_pattern_pens_to_keep_separate"]
    assert len(exterior) == 64
    assert all(stable[h][p] != stable[h][q] for h, pairs in exterior.items() for p, q in pairs)
    assert all(palette[str(ln)][i] == old_palette[str(ln)][i]
               for n in assignments.keys() & old.keys()
               for ln in (old[n]["line"],) for i in old[n]["pen_to_index"].values())
    old_users, new_users = occupied(old), occupied(assignments)
    transitions = {f"3/{i}": {"before": old_palette["3"][i], "after": palette["3"][i],
                              "prior_consumers": sorted(old_users[f"3/{i}"]),
                              "incoming_consumers": sorted(new_users[f"3/{i}"])} for i in SLOTS}
    counts = encoding_counts(audit, tiles, {"stable_indexed_mappings": stable})
    return {"candidate": candidate, "stable_indexed_mappings": stable,
            "old_consumer_words_preserved": True, "64_exterior_separability_checks_passed": True,
            "physical_pattern_inventory": counts, "changed_cram_entries": transitions,
            "checks": {"preceding_configurations_and_live49": earlier, "midpoint50_51": first_check,
                       "midpoint51_52": new, "preswitch_nonbrick_uses_on_old_palette": preswitch_check}}


def preview(audit, scope, candidate):
    _, ids, grid_a, grid_b = locate_usage(audit, read(REGIONS))
    names = {i: label(key) for key, i in ids.items()}
    late = scope["cave_green_brick_waterfall_witness"]
    before = next({"a_scroll": [ax, late["a_scroll"][1]], "b_scroll": [bx, late["b_scroll"][1]],
                   "a_publications": 1 + (ax-160)//8, "b_publications": bn,
                   "b_seed_descriptor": scope["b_seed_descriptor"]}
                  for _, ax, bx, bn, _, _ in progression(audit.maincpu, FIRST) if ax == 3088)
    scale = 2
    rows = []
    for heading, pose in (("Cave approach", before), ("Mixed cave and green brick", late)):
        an, bn, desc = (pose[k] for k in ("a_publications", "b_publications", "b_seed_descriptor"))
        a, ax, ay = crop(audit.a_ring(FIRST, an), pose["a_scroll"])
        b, bx, by = crop(audit.b_ring(desc, bn), pose["b_scroll"])
        owner, local = np.divmod(audit.logical(ax // 8, an), 64)
        a_uses = np.column_stack([grid_a[FIRST + record][ay // 8, col] for record, col in zip(owner, local)])
        b_uses = np.column_stack([grid_b[i][by // 8] for i in 16*desc + audit.logical(bx // 8, bn)])
        canvas = np.where(a != 0, a, b)
        usage = np.where(a != 0, a_uses, b_uses)
        colors = {int(pen): rgb_from_arcade(int(audit.color(int(pen), 1, "base")["arcade_xbgr555"], 16))
                  for pen in np.unique(canvas)}
        arcade = np.zeros((*canvas.shape, 3), dtype=np.uint8)
        genesis = np.zeros_like(arcade)
        for pen, rgb in colors.items():
            arcade[canvas == pen] = rgb
        palette = {ln: phase_words(candidate["palettes"], candidate["animated_destinations"], ln)[2]
                   for ln in (2, 3)}
        for idx in np.unique(usage):
            mask = usage == idx
            assigned = candidate["assignments"][names[idx]]
            indices = assigned["pen_to_index"]
            samples = np.zeros((16, 3), dtype=np.uint8)
            for pen, index in indices.items():
                samples[int(pen)] = rgb_from_genesis(palette[assigned["line"]][index])
            genesis[mask] = samples[canvas[mask] & 15]
        rows.append((heading, pose, arcade, genesis, int(np.count_nonzero(a == 0))))
    w, h = rows[0][2].shape[1], rows[0][2].shape[0]
    sheet = Image.new("RGB", (w*4+36, 32+2*(h*2+44)), "#171e27")
    draw = ImageDraw.Draw(sheet)
    draw.text((12, 9), "R3-S1 | Plane A over independently scrolled Plane B | mode-9 phase 1 | terrain only", fill="white")
    for row, (heading, pose, arcade, genesis, _) in enumerate(rows):
        y = 32 + row*(h*2+44)
        draw.text((12, y), f"{heading} · A X/Y {pose['a_scroll'][0]}/{pose['a_scroll'][1]}", fill="white")
        for idx, (title, pixels) in enumerate((("Original arcade", arcade), ("Genesis candidate", genesis))):
            x = 12 + idx*(w*scale+12)
            draw.text((x, y+17), title, fill="white")
            sheet.paste(Image.fromarray(pixels).resize((w*scale, h*scale), Image.Resampling.NEAREST), (x, y+32))
    sheet.save(PREVIEW)
    return [{"label": heading, "pose": pose, "visible_b_pixels": visible}
            for heading, pose, _, _, visible in rows]


def main():
    requirements, cave, water, previous, frozen = map(read, (REQUIREMENTS, CAVE, WATER, PRIOR, RESULT))
    prior = previous["candidate"]
    solution, stats = fit_palette(requirements, prior, frozen)
    product = {"schema": "r3s1_cave_green_brick_transition_v1", "status": "bounded_partial",
               "source_sha256": {str(p.name): sha256(p.read_bytes()).hexdigest()
                                 for p in (REQUIREMENTS, CAVE, WATER, PRIOR, RESULT)}, "search": stats}
    if solution is None:
        save(OUTPUT, product)
        return
    _, palette, assignments, metrics = solution
    audit = Audit()
    proof = transition_proof(audit, prior, requirements, assignments)
    verification = verify(requirements, cave, water, prior, palette, assignments, audit)
    product.update({"status": "verified_offline", "green_brick_metrics": metrics, "verification": verification,
                    "transition_proof": proof, "waterfall_lease": requirements["waterfall_lease"],
                    "layer_b_progression": requirements["layer_b_progression"],
                    "remapped_0239_compatible_uses": sorted(n for n, a in
                        frozen["palette_and_verified_mappings"]["assignments"].items() if assignments[n] != a)})
    save(OUTPUT, product)
    product["terrain_preview"] = {"path": PREVIEW.name,
                                  "witnesses": preview(audit, requirements["scope"], verification["candidate"])}
    save(OUTPUT, product)
    print(product["status"], len(assignments), palette["3"][3:6],
          stats["strict_fits"], "fits of", len(stats["trials"]), metrics["peak_delta_e_00"])


if __name__ == "__main__":
    main()
