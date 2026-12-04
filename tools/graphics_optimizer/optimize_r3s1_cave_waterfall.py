#!/usr/bin/env python3
"""Joint offline palette fitting for the cave and first waterfall."""
from collections import Counter, defaultdict
from functools import cache
from hashlib import sha256
from itertools import combinations

import numpy as np
from PIL import Image, ImageDraw

from analyze_graphics import rgb_from_arcade, rgb_from_genesis
from audit_r3s1_combined import Audit, DISPLAY_X, FIRST
from audit_r3s1_layer_b import progression
from audit_r3s1_waterfall_two_entry import (
    PREVIOUS, PREVIOUS_RESULT, REQUIREMENTS as WATER, RESULT as WATER_RESULT,
    animation_fixture, lower_bound, without_dynamic,
)
from build_r3s1_cave_palette_fixture import crop
from build_r3s1_cave_progressive_fixtures import save
from check_terrain_palette import check_progressive, check_trajectory
from extract_r3s1_tile_constraints import REGIONS, label, locate_usage, read
from solve_progressive_terrain_palette import assign_slots, index_stats
from solve_terrain_palette import CRAM_WORDS, distance, hexword, lab, perceptual_metrics, search_writable

OUTPUT = WATER.with_name("joint_cave_waterfall_result.json")
REQUIREMENTS = WATER.with_name("joint_cave_waterfall_requirements.json")
CAVE_IMAGE = WATER.with_name("joint_cave_waterfall_cave_view.png")
WATER_IMAGE = WATER.with_name("joint_cave_waterfall_waterfall_view.png")


def forms(previous, water):
    tiles = {}
    for scene in (*previous["configurations"].values(), previous["regression"], water):
        for name, tile in scene["tiles"].items():
            weights = tile.get("placement_pixel_weights", tile.get("visible_pixel_weights"))
            normalized = {**tile, "visible_pixel_weights": weights}
            if name in tiles:
                assert tiles[name]["arcade_by_pen"] == tile["arcade_by_pen"]
                normalized["visible_pixel_weights"] = Counter(tiles[name]["visible_pixel_weights"]) + Counter(weights)
            tiles[name] = normalized
    return tiles


@cache
def line2_fit(form, exterior, palette, limit):
    """Find the nearest admissible assignment for one static physical pattern."""
    by_shade = defaultdict(list)
    for p, raw in form:
        by_shade[raw].append(p)
    options = {}
    for raw, pens in by_shade.items():
        choices = {}
        pairs = [(p, q) for p, q in exterior if p in pens and q in pens]
        for word in set(palette[1:]):
            error = distance(raw, word, True)
            if (raw == 0 and word != 0) or error > limit:
                continue
            slots = [i for i in range(1, 16) if palette[i] == word]
            # Only the known outdoor separation pairs can require two
            # independently indexed entries for the same current shade.
            if pairs and len(slots) < 2:
                continue
            mapping = {p: p if p in slots else slots[0] for p in pens}
            if pairs:
                for p, q in pairs:
                    if mapping[p] == mapping[q]:
                        mapping[q] = next(i for i in slots if i != mapping[p])
            if any(mapping[p] == mapping[q] for p, q in pairs):
                continue
            choices[word] = (error, mapping)
        if not choices:
            return None
        options[raw] = choices
    ordered = sorted(options, key=lambda raw: (len(options[raw]), raw))
    pair_gaps = {(i, j): lab(raw, False)[0] - lab(previous, False)[0]
                 for i, raw in enumerate(ordered) for j, previous in enumerate(ordered[:i])}
    # Beam is bounded and deterministic. Reject clear shading reversals in
    # strict trials rather than masking them in a weighted mean.
    beam = [(0.0, ())]
    for i, raw in enumerate(ordered):
        new = []
        for cost, occupied in beam:
            for word, (error, mapping) in options[raw].items():
                if word in occupied:
                    continue
                if any(abs(gap) >= 3 and gap * (lab(word, True)[0] - lab(w, True)[0]) <= 0
                       for j, w in enumerate(occupied) if (gap := pair_gaps[i, j])):
                    continue
                index_churn = sum(p != j for p, j in mapping.items())
                new.append((cost + error * error + index_churn, (*occupied, word)))
        beam = sorted(new)[:64]
        if not beam:
            return None
    _, selected = beam[0]
    return {str(p): i for raw, word in zip(ordered, selected)
            for p, i in options[raw][word][1].items()}


def pattern_families(tiles, dynamics):
    families = defaultdict(list)
    for name, tile in tiles.items():
        families[tile["indexed_pattern"]].append(name)
    for names in families.values():
        variants = {tuple(sorted(tiles[n]["arcade_by_pen"].items())) for n in names
                    if n not in dynamics}
        assert len(variants) <= 1
        assert all(n in dynamics for n in names) or all(n not in dynamics for n in names)
    return families


def solve_trial(tiles, water, previous, limit, palette, merge_limit=16,
                strict=False, reversal_weight=0.35):
    dynamics = water["trajectory_consumers"]
    shared = previous["shared_pattern_pens_to_keep_separate"]
    families = pattern_families(tiles, dynamics)
    assignments = {}
    static = {n: without_dynamic(n, t, dynamics) for n, t in tiles.items()}
    targets = {n: {p: int(w, 16) for p, w in t["exact_cram_by_pen"].items()} for n, t in static.items()}
    for pattern, names in families.items():
        first = names[0]
        tile = tiles[first]
        if first in dynamics:
            continue
        if tile["layer"] == "B":
            mapping = tile["source_to_fixed_destination_index"]
        else:
            form = tuple(sorted((int(p), int(w, 16)) for p, w in tile["arcade_by_pen"].items()))
            pairs = tuple(sorted(tuple(map(int, pair)) for pair in shared.get(pattern, ())))
            mapping = line2_fit(form, pairs, palette, limit)
            if mapping is None:
                continue
        if tile["transparent_pen"] is not None:
            mapping = {**mapping, str(tile["transparent_pen"]): 0}
        assignments.update({n: {"line": 2, "pen_to_index": mapping} for n in names})
    l3 = {n: t for n, t in static.items() if n not in assignments}
    assert all(t["layer"] == "A" for t in l3.values())
    # Equal cave pens that must stay separate outdoors require an explicit
    # L2 alias or a duplicated palette word on L3. This trial uses the alias.
    alias_failures = [(n, p, q) for n, t in l3.items()
                      for p, q in shared.get(t["indexed_pattern"], ())
                      if t["arcade_by_pen"][p] == t["arcade_by_pen"][q]]
    status = {"l2_max_delta_e": limit, "l3_merge_max_delta_e": merge_limit,
              "strict_luminance_order": strict, "l2_palette": list(map(hexword, palette)),
              "reversal_weight": reversal_weight,
              "l2_a_uses": len([n for n in assignments if tiles[n]["layer"] == "A"]),
              "l2_a_patterns": sorted({tiles[n]["indexed_pattern"] for n in assignments if tiles[n]["layer"] == "A"}),
              "l3_static_source_words": sorted({w for t in l3.values() for w in t["arcade_by_pen"].values()}),
              "same_shade_aliases_without_l2_placement": alias_failures}
    if alias_failures:
        return None, status
    tracks = water["effective_tracks"]
    dynamic_words = {int(row["genesis_cram"], 16) for track in tracks.values()
                     for row in [track["initial"], *track["phases"]]}
    packed, stats = search_writable(l3, {n: targets[n] for n in l3}, merge_limit, slot_limit=13,
                                    allowed_words=tuple(w for w in CRAM_WORDS if w not in dynamic_words),
                                    preserve_luminance_order=strict, reversal_weight=reversal_weight)
    status["fit"] = stats
    if packed is None:
        if merge_limit == 16:
            status["lower_bound"] = lower_bound(l3, set(), {}, 13)
        return None, status
    votes = defaultdict(Counter)
    for n, t in l3.items():
        for p, w in t["arcade_by_pen"].items():
            weight = max(1, t["visible_pixel_weights"].get(p, 0))
            # Keep the several cave-map placements from outweighing the
            # separately measured waterfall pen votes at every shared slot.
            votes[packed[int(w, 16)]][int(p)] += weight * (256 if n in dynamics else 1)
    slots = assign_slots(votes, {word: set(range(1, 14)) for word in votes})
    l3_words = [hexword(0)] * 16
    for word, index in slots.items():
        l3_words[index] = hexword(word)
    for n, t in l3.items():
        pen_map = {p: slots[packed[int(w, 16)]] for p, w in t["arcade_by_pen"].items()}
        pen_map.update({p: int(p) for p in dynamics.get(n, {})})
        if t["transparent_pen"] is not None:
            pen_map[str(t["transparent_pen"])] = 0
        assignments[n] = {"line": 3, "pen_to_index": pen_map}
    # Let patterns with an already available L3 match choose the better
    # rendition. This decision operates on entire shared physical patterns.
    for pattern, names in families.items():
        name = names[0]
        tile = static[name]
        if assignments[name]["line"] != 2 or tile["layer"] != "A":
            continue
        raw = {p: int(w, 16) for p, w in tile["arcade_by_pen"].items()}
        if not set(raw.values()) <= packed.keys():
            continue
        mapping = {p: slots[packed[w]] for p, w in raw.items()}
        if any(mapping[str(p)] == mapping[str(q)]
               for p, q in [*tile["distinct_source_pen_pairs"], *shared.get(pattern, ())]):
            continue
        incumbent = assignments[name]["pen_to_index"]
        if strict and any(abs(gap) >= 3 and gap * (
            lab(packed[raw[str(p)]], True)[0] - lab(packed[raw[str(q)]], True)[0]) <= 0
            for p, q in tile["distinct_source_pen_pairs"]
            if (gap := lab(raw[str(p)], False)[0] - lab(raw[str(q)], False)[0])):
            continue
        weights = Counter()
        for alias in names:
            weights.update(tiles[alias]["visible_pixel_weights"])
        def score(indices, words):
            return sum(max(1, weights[p]) * (distance(w, words[p], True) ** 2 + (int(p) != indices[p]))
                       for p, w in raw.items())
        if score(mapping, {p: packed[w] for p, w in raw.items()}) >= score(
                incumbent, {p: palette[incumbent[p]] for p in raw}):
            continue
        if tile["transparent_pen"] is not None:
            mapping[str(tile["transparent_pen"])] = 0
        assignments.update({n: {"line": 3, "pen_to_index": mapping} for n in names})
    status["l3_merged_source_color_pairs"] = [
        {"source_words": [hexword(a), hexword(b)], "target": hexword(packed[a]),
         "source_delta_e": round(distance(a, b, False), 3)}
        for a, b in combinations(sorted(packed), 2) if packed[a] == packed[b]]
    return ({"2": list(map(hexword, palette)), "3": l3_words}, assignments), status


def test_candidate(tiles, previous, water, palettes, assignments):
    def scope(case):
        return {"palettes": palettes, "assignments": {n: assignments[n] for n in case["tiles"]}}

    cave = {"configurations": {key: scope(case) for key, case in previous["configurations"].items()},
            "regression": scope(previous["regression"])}
    cave_check = check_progressive(previous, cave)
    preceding = cave["configurations"]["49-50"]
    late = scope(water)
    late["palettes"] = {**palettes, "3": palettes["3"].copy()}
    tracks = water["effective_tracks"]
    for pen, track in tracks.items():
        late["palettes"]["3"][int(pen)] = track["initial"]["genesis_cram"]
    late.update({"animation_domains": water["animation_domains"], "geographical_writes": {},
                 "animated_destinations": {
                     f"3/{p}": {"track_ids": [p], "writer_domain": t["domain"],
                                "active_words": [row["genesis_cram"] for row in t["phases"]]}
                     for p, t in tracks.items()}})
    fixture = animation_fixture(water, tracks)
    common = sorted(preceding["assignments"].keys() & late["assignments"].keys())
    fixture["retained_tile_assignments"] = {n: preceding["assignments"][n] for n in common}
    waterfall_check = check_trajectory(fixture, late)
    retained = defaultdict(set)
    for name in common:
        assignment = preceding["assignments"][name]
        line = str(assignment["line"])
        for index in set(assignment["pen_to_index"].values()) - {0}:
            retained[f"{line}/{index}"].add(name)
            assert palettes[line][index] == late["palettes"][line][index]
    families = pattern_families(tiles, water["trajectory_consumers"])
    stable = {}
    exterior = {}
    for pattern, names in families.items():
        stable[pattern] = assignments[names[0]]["pen_to_index"]
        assert all(assignments[n]["pen_to_index"] == stable[pattern] for n in names)
        if pattern in previous["shared_pattern_pens_to_keep_separate"]:
            pairs = previous["shared_pattern_pens_to_keep_separate"][pattern]
            assert all(stable[pattern][p] != stable[pattern][q] for p, q in pairs)
            exterior[pattern] = {"all_pairs_separate": True, "pairs": pairs}
    assert len(exterior) == 64

    def occupied(candidate):
        by_slot = defaultdict(set)
        for name, a in candidate["assignments"].items():
            for i in set(a["pen_to_index"].values()) - {0}:
                by_slot[f"{a['line']}/{i}"].add(name)
        return {slot: sorted(names) for slot, names in by_slot.items()}

    old, new = occupied(preceding), occupied(late)
    old_count = {key: {n: t["required_opaque_color_count"] for n, t in case["tiles"].items()}
                 for key, case in {**previous["configurations"], "live-49": previous["regression"]}.items()}
    early_counts = {key: {n: len({case["palettes"][str(a["line"])][i]
                                   for i in a["pen_to_index"].values() if i})
                          for n, a in case["assignments"].items()}
                    for key, case in {**cave["configurations"], "live-49": cave["regression"]}.items()}
    assert early_counts == old_count
    for phase in waterfall_check["states"].values():
        phase["resulting_opaque_counts"] = {}
        for name, a in late["assignments"].items():
            line = str(a["line"])
            phase["resulting_opaque_counts"][name] = len({
                phase["animated_words"].get(f"{line}/{i}", late["palettes"][line][i])
                for i in a["pen_to_index"].values() if i})
    return {
        "status": "verified_offline" if cave_check["status"] == waterfall_check["status"] == "accepted" else "rejected",
        "cave": cave, "waterfall": late, "cave_check": cave_check, "waterfall_check": waterfall_check,
        "preceding_per_tile_counts": early_counts,
        "occupied_slots": {"by_configuration": {k: sorted(occupied(c)) for k, c in cave["configurations"].items()},
                           "waterfall": sorted(new), "retained": {k: sorted(v) for k, v in retained.items()},
                           "released_at_midpoint50": sorted(old.keys()-new.keys()),
                           "newly_occupied_at_midpoint50": sorted(new.keys()-old.keys())},
        "midpoint50_word_changes": [[line, i, word, late["palettes"][line][i]]
                                    for line in palettes for i, word in enumerate(palettes[line])
                                    if word != late["palettes"][line][i]],
        "stable_indexed_mappings": stable, "exterior_separability_check": exterior,
    }


def encoding_counts(audit, tiles, candidate):
    stable = candidate["stable_indexed_mappings"]
    examples = {t["indexed_pattern"]: int(n.split("/")[1], 16) for n, t in tiles.items()}
    encoded = set()
    changed = 0
    for digest, mapping in stable.items():
        code = examples[digest]
        assert sha256(audit.pixels[code*32:code*32+32].tobytes()).hexdigest() == digest
        lut = np.zeros(16, dtype=np.uint8)
        for p, i in mapping.items():
            lut[int(p)] = i
        pens = lut[audit.patterns[code].reshape(-1)]
        final = ((pens[::2] << 4) | pens[1::2]).tobytes()
        encoded.add(final)
        changed += (sha256(final).hexdigest() != digest)
    return {"source_indexed_hashes": len(stable), "resulting_distinct_exact_encoded_patterns": len(encoded),
            "reindexed_source_patterns": changed, "additional_encodings_per_source": 0,
            "additional_graphics_bytes_from_duplicate_encodings": 0,
            "exact_indexed_payload_bytes_before": 32 * len(stable),
            "exact_indexed_payload_bytes_after": 32 * len(encoded)}


def terrain_views(audit, previous, prior, candidate, water):
    _, ids, grid_a, grid_b = locate_usage(audit, read(REGIONS))
    names = {index: label(usage) for usage, index in ids.items()}
    visible_dynamic_keys = [int(key) for key in water["trajectories"]]

    def view(pose):
        seed, an, bn, desc = (pose[k] for k in ("seed_cursor", "a_publications", "b_publications",
                                               "b_seed_descriptor"))
        a, ax, ay = crop(audit.a_ring(seed, an), pose["a_scroll"])
        b, bx, by = crop(audit.b_ring(desc, bn), pose["b_scroll"])
        owner, columns = np.divmod(audit.logical(ax // 8, an), 64)
        a_ids = np.column_stack([grid_a[seed + page][ay // 8, loc] for page, loc in zip(owner, columns)])
        b_ids = np.column_stack([grid_b[c][by // 8] for c in 16 * desc + audit.logical(bx // 8, bn)])
        return np.where(a != 0, a, b), np.where(a != 0, a_ids, b_ids), int(np.count_nonzero(a == 0))

    def image(frame, phase, model=None):
        pixels, usage, _ = frame
        rgb = np.zeros((*pixels.shape, 3), np.uint8)
        if model is None:
            for entry in np.unique(pixels):
                color = audit.color(int(entry), phase, "base")["arcade_xbgr555"]
                rgb[pixels == entry] = rgb_from_arcade(int(color, 16))
        else:
            palette = {l: list(words) for l, words in model["palettes"].items()}
            if phase != "base":
                for slot, data in model["animated_destinations"].items():
                    ln, index = slot.split("/")
                    palette[ln][int(index)] = data["active_words"][phase]
            for index in np.unique(usage):
                mask = usage == index
                a = model["assignments"][names[index]]
                colors = np.zeros((16, 3), np.uint8)
                for pen, destination in a["pen_to_index"].items():
                    colors[int(pen)] = rgb_from_genesis(int(palette[str(a["line"])][destination], 16))
                rgb[mask] = colors[pixels[mask] & 15]
        return Image.fromarray(rgb)

    def sheet(path, heading, poses):
        w, h = (3 * 320 + 4 * 12, 34 + len(poses) * 275)
        canvas = Image.new("RGB", (w, h), "#171e27")
        draw = ImageDraw.Draw(canvas)
        draw.text((12, 10), heading, fill="white")
        for row, panels in enumerate(poses):
            for col, (title, panel) in enumerate(panels):
                x, y = 12 + col * 332, 34 + row * 275
                draw.text((x, y), title, fill="white")
                canvas.paste(panel, (x, y+21))
        canvas.save(path)

    cave_pose = previous["regression"]["witness"]["pose"]
    cave = view(cave_pose)
    sheet(CAVE_IMAGE, "Live-49 cave witness | original Plane A + independently scrolled Plane B",
          [[("Arcade initializer", image(cave, "base")),
            ("0228 verified reference", image(cave, "base", prior["regression"])),
            ("0234 joint candidate", image(cave, "base", candidate["cave"]["regression"]))]])
    # Same seed-46 motion sequence as the 50–51 fixture. Select a readable
    # waterfall view with independently exposed background. No actor renders.
    samples = []
    for cursor, ax, bx, bn, _, _ in progression(audit.maincpu, FIRST):
        if ax not in range(2550, 2640, 8):
            continue
        an = 1 + (ax - 160) // 8
        for y in (128, 176, 192, 208, 224):
            pose = {"a_scroll": [ax, y], "b_scroll": [bx, y], "live_cursor": cursor, "seed_cursor": FIRST,
                    "b_seed_descriptor": audit.b_prog["first_seed_descriptor"],
                    "a_publications": an, "b_publications": bn}
            frame = view(pose)
            animated = int(np.count_nonzero(np.isin(frame[0], visible_dynamic_keys)))
            if animated and frame[2] >= 1000:
                samples.append((animated, frame[2], pose, frame))
        if ax >= 2638:
            break
    animated, backdrop, waterfall_pose, frame = max(samples, key=lambda row: row[:2])
    late = candidate["waterfall"]
    panels = [
        [("Arcade phase 1", image(frame, 1)),
         ("Genesis phase 1", image(frame, 1, late)), ("Genesis phase 3", image(frame, 3, late))],
        [("Arcade phase 3", image(frame, 3)),
         ("Genesis initializer / phase 0", image(frame, "base", late)),
         ("Genesis phase 2", image(frame, 2, late))],
    ]
    sheet(WATER_IMAGE, f"First waterfall | fixed A/B pose, {animated} animated A pixels, {backdrop} visible B pixels", panels)
    return {"cave": {"pose": cave_pose, "visible_b_pixels": cave[2], "image": CAVE_IMAGE.name},
            "waterfall": {"pose": waterfall_pose, "visible_b_pixels": backdrop,
                          "visible_dynamic_a_pixels": animated, "image": WATER_IMAGE.name,
                          "qualification": "Saved forward progression X/frontiers with admissible coupled Y witness. Terrain only."}}


def main():
    prior, previous = read(PREVIOUS_RESULT), read(PREVIOUS)
    water, established = read(WATER), read(WATER_RESULT)
    tiles = forms(previous, water)
    previous_assignments = {n: a for scope in prior["configurations"].values()
                            for n, a in scope["assignments"].items()}
    base = tuple(int(w, 16) for w in prior["configurations"]["49-50"]["palettes"]["2"])
    static = {n: without_dynamic(n, tile, water["trajectory_consumers"]) for n, tile in tiles.items()}
    requirements = {
        "schema": "r3s1_joint_cave_waterfall_requirements_v1",
        "source_artifacts": {p.name: sha256(p.read_bytes()).hexdigest()
                             for p in (PREVIOUS, PREVIOUS_RESULT, WATER, WATER_RESULT)},
        "configuration_order": [*previous["configuration_order"], "50-51"],
        "configurations": {
            **{name: {"source": PREVIOUS.name, "pointer": f"/configurations/{name}", "tile_uses": sorted(scope["tiles"])}
               for name, scope in previous["configurations"].items()},
            "50-51": {"source": WATER.name, "pointer": "", "tile_uses": sorted(water["tiles"])},
        },
        "regression": {"source": PREVIOUS.name, "pointer": "/regression",
                       "tile_uses": sorted(previous["regression"]["tiles"])},
        "shared_pattern_pens_to_keep_separate": previous["shared_pattern_pens_to_keep_separate"],
        "waterfall_animation": {"destinations": water["waterfall_destinations"],
                                "effective_tracks": water["effective_tracks"],
                                "lease": water["waterfall_residency"]},
        "layer_b_progression": water["sky_ownership"],
        "scope": "0228/0233 inventory, conservative independent layers along ordinary seed-46 progression. "
                 "0233 checkpoint/reversal lease preserved. Runtime switch sequencing still requires validation.",
        "optimization_choices": {"layer_b_identity_preservation": "Preferred and tested first.",
                                 "line_constraint": "Animated tiles on L3. Ordinary A may use either line.",
                                 "candidate_invariant": "Single static 13-entry L3 palette and one L2 palette across "
                                                        "the modeled cave and first waterfall. L3:14/15 remain "
                                                        "available and currently unused by ordinary tiles."},
    }
    save(REQUIREMENTS, requirements)
    trials = []
    candidates = []
    alternatives = [
        (18, 16, True, 0.35, {}),
        (20, 16, False, 0.35, {}),
        (20, 16, True, 0.35, {}),
        (20, 16, False, 10.0, {}),
        (20, 18, True, 0.35, {}),
        (21, 18, False, 3.0, {}),
        (20, 18, True, 0.35, {11: 0x0AA8}),
        (20, 18, True, 0.35, {13: 0x0424}),
    ]
    for limit, merge, strict, reversal, changes in alternatives:
        palette = tuple(changes.get(i, word) for i, word in enumerate(base))
        fit, trial = solve_trial(tiles, water, previous, limit, palette,
                                 merge_limit=merge, strict=strict, reversal_weight=reversal)
        trials.append(trial)
        if fit is None:
            trial["status"] = "no_bounded_fit"
            continue
        palettes, assignments = fit
        candidate = test_candidate(tiles, previous, water, palettes, assignments)
        trial["status"] = candidate["status"]
        if candidate["status"] != "verified_offline":
            trial["checker_status"] = [candidate[k]["status"] for k in ("cave_check", "waterfall_check")]
            continue
        metrics = perceptual_metrics(static, {"palettes": palettes, "assignments": assignments})
        indexes = index_stats(tiles, {"assignments": assignments})
        anim_indexes = index_stats({n: tiles[n] for n in water["trajectory_consumers"]},
                                   {"assignments": assignments})
        trial.update({"perceptual": metrics, "index_retention": indexes,
                      "waveform_index_retention": anim_indexes, "static_palettes": palettes})
        earlier_index = established["waterfall_only"]["index_preservation"]["A"]["weighted_source_pixels_kept"]
        a = metrics["A"]
        rank = (
            len(a["source_pairs_with_luminance_order_reversal"]) + len(a["source_pairs_with_luminance_collapse"]),
            max(0, earlier_index - anim_indexes["A"]["weighted_source_pixels_kept"]),
            a["peak_candidate_delta_e_over_all_tile_pens"],
            a["visible_pixel_weighted_mean_candidate_delta_e"],
            -indexes["A"]["weighted_source_pixels_kept"],
            len(trials),
        )
        candidates.append((rank, candidate, palettes, assignments))
    result = {"schema": "r3s1_joint_cave_waterfall_result_v1", "trials": trials,
              "status": "no_bounded_fit",
              "requirements_sha256": sha256(REQUIREMENTS.read_bytes()).hexdigest()}
    if candidates:
        rank, candidate, palettes, assignments = min(candidates, key=lambda row: row[0])
        audit = Audit()
        result.update({
            "status": candidate["status"], "selected_trial_zero_based": rank[-1] - 1,
            "candidate": candidate, "physical_patterns": encoding_counts(audit, tiles, candidate),
            "ownership": water["waterfall_residency"], "layer_b_progression": water["sky_ownership"],
            "changed_previous_assignments": {
                n: {"before": old, "after": assignments[n]} for n, old in sorted(previous_assignments.items())
                if old != assignments[n]},
            "l2_transfers_from_previous_l3": sorted(n for n, old in previous_assignments.items()
                                                    if old["line"] == 3 and assignments[n]["line"] == 2),
            "cave_reference_perceptual_by_interval": {
                key: perceptual_metrics(case["tiles"], prior["configurations"][key])
                for key, case in previous["configurations"].items()},
            "cave_candidate_perceptual_by_interval": {
                key: perceptual_metrics(case["tiles"], candidate["cave"]["configurations"][key])
                for key, case in previous["configurations"].items()},
        })
        save(OUTPUT, result)
        result["views"] = terrain_views(audit, previous, prior, candidate, water)
    save(OUTPUT, result)
    print(result["status"], len(candidates), "verified trials of", len(trials), flush=True)


if __name__ == "__main__":
    main()
