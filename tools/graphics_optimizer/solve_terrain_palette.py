#!/usr/bin/env python3
"""Bounded static terrain packing with one fully protected and one writable line."""
import argparse
from collections import Counter
from functools import cache
from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path

from analyze_graphics import delta_e_2000, rgb_from_arcade, rgb_from_genesis, rgb_lab
from audit_r3s1_layer_a import atomic_write
from check_terrain_palette import check

CLUSTER_BEAM = 24
ASSIGNMENT_BEAM = 48
WORD_CHOICES = 16
MERGE_LIMITS = (15.0, 16.0)
SUBSTITUTION_LIMIT = 22.0
CRAM_WORDS = tuple((r << 1) | (g << 5) | (b << 9)
                   for b, g, r in product(range(8), repeat=3))


def hexword(word):
    return f"0x{word:04X}"


@cache
def lab(word, genesis):
    return rgb_lab((rgb_from_genesis if genesis else rgb_from_arcade)(word))


@cache
def distance(source, target, target_is_genesis):
    return delta_e_2000(lab(source, False), lab(target, target_is_genesis))


def source_pairs(tile):
    pens = tile["arcade_by_pen"]
    return {tuple(sorted((int(pens[i], 16), int(pens[j], 16))))
            for i, j in (map(str, pair) for pair in tile["distinct_source_pen_pairs"])}


def tile_indices(tile, color_map, palette):
    if tile["source_to_fixed_destination_index"]:
        indices = dict(tile["source_to_fixed_destination_index"])
    else:
        indices = {pen: palette.index(word, 1) for pen, word in color_map.items()}
    if tile["transparent_pen"] is not None:
        indices[str(tile["transparent_pen"])] = 0
    return indices


def classify_exact(tiles, fixed):
    protected = {}
    writable = {}
    failures = []
    for name, tile in tiles.items():
        words = {p: int(w, 16) for p, w in tile["exact_cram_by_pen"].items()}
        expected = tile["required_opaque_color_count"]
        pins = tile["source_to_fixed_destination_index"]
        can_use_fixed = (2 in tile["allowed_lines"] and all(w in fixed[1:] for w in words.values())
                         and all(fixed[index] == words[pen] for pen, index in pins.items()))
        if can_use_fixed and len(set(words.values())) == expected:
            protected[name] = words
        elif 3 in tile["allowed_lines"] and not pins:
            writable[name] = words
        else:
            pinned_words = {pen: fixed[i] for pen, i in pins.items()}
            possible_count = len(set(pinned_words.values())) if pins else len(set(words.values()))
            failures.append({"tile": name, "reason": "fixed_line_cannot_preserve_distinctions_or_exact_words",
                             "required": expected, "distinct_protected_words": possible_count})
            if pins:
                protected[name] = pinned_words
    collisions = [name for name, m in writable.items()
                  if len(set(m.values())) != tiles[name]["required_opaque_color_count"]]
    needed = sorted({word for m in writable.values() for word in m.values()})
    exact = {"status": "infeasible" if failures or collisions or len(needed) > 15 else "feasible",
             "protected_conflicts": failures, "unprotected_exact_collision_tiles": collisions,
             "exact_l3_distinct_words": len(needed)}
    return protected, writable, exact


def make_candidate(tiles, fixed, protected, writable):
    words = sorted({word for m in writable.values() for word in m.values()})
    assert len(words) <= 15
    free = [0, *words, *([0] * (15 - len(words)))]
    return {"palettes": {"2": list(map(hexword, fixed)), "3": list(map(hexword, free))},
            "assignments": {name: {"line": line, "pen_to_index": tile_indices(tiles[name], words, palette)}
                            for line, mappings, palette in ((2, protected, fixed), (3, writable, free))
                            for name, words in mappings.items()}}


def search_writable(tiles, subset, merge_limit, *, fixed_words=None, reversal_weight=0.35,
                    allowed_words=CRAM_WORDS, slot_limit=15, extra_distinct_colors=(),
                    preserve_luminance_order=False):
    weights = Counter()
    normalized = {}
    edges = set(extra_distinct_colors)
    for name, exact in subset.items():
        tile = tiles[name]
        edges.update(source_pairs(tile))
        for pen, arcade in tile["arcade_by_pen"].items():
            raw = int(arcade, 16)
            weights[raw] += max(1, tile["visible_pixel_weights"].get(pen, 0))
            assert normalized.setdefault(raw, exact[pen]) == exact[pen]
    total = sum(weights.values()) or 1

    @cache
    def options(group):
        rows = []
        pins = {fixed_words[raw] for raw in group if fixed_words and raw in fixed_words}
        if len(pins) > 1:
            return ()
        for word in sorted(pins.intersection(allowed_words)) if pins else allowed_words:
            if 0 in group and word:
                continue
            errors = [distance(raw, word, True) for raw in group]
            if max(errors) > SUBSTITUTION_LIMIT:
                continue
            cost = sum(weights[raw] * (error ** 2 + (word != normalized[raw]))
                       for raw, error in zip(group, errors)) / total
            rows.append((cost, word))
        return tuple(sorted(rows)[:WORD_CHOICES])

    def compatible(a, b):
        return 0 not in (*a, *b) and all(
            tuple(sorted((i, j))) not in edges and distance(i, j, False) <= merge_limit
            for i in a for j in b)

    groups = tuple((raw,) for raw in sorted(weights))
    beam = [groups]
    evaluated = 0
    while beam and len(beam[0]) > slot_limit:
        next_partitions = set()
        for partition in beam:
            for a, b in combinations(partition, 2):
                if compatible(a, b):
                    merged = tuple(sorted((*a, *b)))
                    if options(merged):
                        remaining = [g for g in partition if g not in (a, b)]
                        next_partitions.add(tuple(sorted((*remaining, merged))))
        evaluated += len(next_partitions)
        beam = sorted(next_partitions, key=lambda p: (
            sum(options(g)[0][0] if options(g) else float("inf") for g in p), p))[:CLUSTER_BEAM]

    def shade_cost(left, right, dest_left, dest_right):
        source_gap = lab(left, False)[0] - lab(right, False)[0]
        dest_gap = lab(dest_left, True)[0] - lab(dest_right, True)[0]
        # Small lightness gaps are ambiguous. Prefer the order of clear shading steps.
        if abs(source_gap) < 3 or source_gap * dest_gap > 0:
            return 0.0
        return 0.05 * abs(source_gap) if not dest_gap else reversal_weight * abs(source_gap)

    best = None
    attempted = 0
    for partition in beam:
        ordered = sorted(partition, key=lambda g: (len(options(g)), -sum(weights[raw] for raw in g), g))
        states = [(0.0, ())]
        for index, group in enumerate(ordered):
            shade_edges = [(left, right, prior_index)
                           for prior_index, prior in enumerate(ordered[:index])
                           for left in group for right in prior if tuple(sorted((left, right))) in edges]
            new_states = []
            for score, words in states:
                for cost, word in options(group):
                    if word in words:
                        continue
                    if preserve_luminance_order and any(
                        abs(lab(left, False)[0] - lab(right, False)[0]) >= 3
                        and ((lab(left, False)[0] - lab(right, False)[0])
                             * (lab(word, True)[0] - lab(words[prior], True)[0])) <= 0
                        for left, right, prior in shade_edges
                    ):
                        continue
                    shading = sum(shade_cost(left, right, word, words[prior])
                                  for left, right, prior in shade_edges)
                    new_states.append((score + cost + shading, (*words, word)))
            attempted += len(new_states)
            states = sorted(new_states)[:ASSIGNMENT_BEAM]
            if not states:
                break
        if states:
            cost, words = states[0]
            packed = tuple(sorted((raw, word) for group, word in zip(ordered, words) for raw in group))
            if best is None or (cost, packed) < best:
                best = cost, packed
    diagnostics = {"cluster_beam": CLUSTER_BEAM, "assignment_beam": ASSIGNMENT_BEAM,
                   "choices_per_cluster": WORD_CHOICES, "max_merge_delta_e": merge_limit,
                   "max_substitution_delta_e": SUBSTITUTION_LIMIT,
                   "partitions_considered": evaluated, "word_assignments_considered": attempted,
                   "l2_policy": "exact reuse only, always read-only"}
    if best is None:
        return None, diagnostics
    cost, packed = best
    diagnostics["objective"] = round(cost, 6)
    return dict(packed), diagnostics


def perceptual_metrics(tiles, candidate):
    layers = {}
    for layer in ("A", "B"):
        baseline_sum = actual_sum = weight_total = 0
        substitutions = []
        pairs = set()
        collapsed = set()
        reversals = set()
        max_error = 0
        for name, t in tiles.items():
            if t["layer"] != layer or name not in candidate["assignments"]:
                continue
            assigned = candidate["assignments"][name]
            line = candidate["palettes"][str(assigned["line"])]
            colors = {}
            for pen, word in t["arcade_by_pen"].items():
                raw, target = int(word, 16), int(line[assigned["pen_to_index"][pen]], 16)
                colors[raw] = target
                exact = int(t["exact_cram_by_pen"][pen], 16)
                weight = t["visible_pixel_weights"].get(pen, 0)
                error = distance(raw, target, True)
                max_error = max(max_error, error)
                baseline_sum += weight * distance(raw, exact, True)
                actual_sum += weight * error
                weight_total += weight
                if target != exact:
                    substitutions.append((raw, exact, target, round(error, 3)))
            for a, b in source_pairs(t):
                pairs.add((a, b))
                source_gap = lab(a, False)[0] - lab(b, False)[0]
                target_gap = lab(colors[a], True)[0] - lab(colors[b], True)[0]
                if abs(source_gap) >= 3:
                    if not target_gap:
                        collapsed.add((a, b))
                    elif source_gap * target_gap < 0:
                        reversals.add((a, b))
        layers[layer] = {"visible_pixel_weighted_mean_exact_delta_e": round(baseline_sum / max(weight_total, 1), 3),
                         "visible_pixel_weighted_mean_candidate_delta_e": round(actual_sum / max(weight_total, 1), 3),
                         "peak_candidate_delta_e_over_all_tile_pens": round(max_error, 3),
                         "source_pairs_with_luminance_order_reversal": [[hexword(a), hexword(b)] for a, b in sorted(reversals)],
                         "source_pairs_with_luminance_collapse": [[hexword(a), hexword(b)] for a, b in sorted(collapsed)],
                         "compared_cooccurring_source_pairs": len(pairs),
                         "substitutions": [[hexword(raw), hexword(exact), hexword(target), error]
                                           for raw, exact, target, error in sorted(set(substitutions))]}
    return layers


def solve(fixture):
    if fixture.get("applicable_animation_constraints"):
        raise ValueError("this initial solver requires a static fixture")
    if set(fixture["protected_lines"]) != {"2"} or set(fixture["protected_lines"]["2"]) != set(map(str, range(16))):
        raise ValueError("initial solver requires fully protected L2 and writable L3")
    tiles = fixture["tiles"]
    for tile in tiles.values():
        pins = tile["source_to_fixed_destination_index"]
        if pins and (tile["allowed_lines"] != [2] or set(pins) != set(tile["arcade_by_pen"])):
            raise ValueError("protected uses require complete pen pins on L2")
    fixed = [int(fixture["protected_lines"]["2"][str(i)], 16) for i in range(16)]
    protected, writable, exact = classify_exact(tiles, fixed)
    protected_conflicts = exact["protected_conflicts"]
    candidate = None
    if exact["status"] == "feasible":
        candidate = make_candidate(tiles, fixed, protected, writable)
        search = {"status": "exact_pass_succeeded"}
    else:
        attempts = []
        for merge_limit in MERGE_LIMITS:
            packed, search = search_writable(tiles, writable, merge_limit)
            attempts.append({"merge_limit": merge_limit, "candidate_found": packed is not None,
                             "partitions_considered": search["partitions_considered"],
                             "word_assignments_considered": search["word_assignments_considered"]})
            if packed is not None:
                break
        search["attempts"] = attempts
        if packed is not None:
            remapped = {name: {p: packed[int(v, 16)] for p, v in tiles[name]["arcade_by_pen"].items()}
                        for name in writable}
            candidate = make_candidate(tiles, fixed, protected, remapped)
            search["status"] = "foreground_candidate_found"
        else:
            search["status"] = "bounded_search_exhausted"
            if exact["exact_l3_distinct_words"] <= 15:
                candidate = make_candidate(tiles, fixed, protected, writable)
                search["fallback"] = "exact word diagnostic with unresolved constraints"
    evidence = check(fixture, candidate) if candidate is not None else None
    pinned_contradictions = [f for f in protected_conflicts if f["distinct_protected_words"] < f["required"]
                             and tiles[f["tile"]]["source_to_fixed_destination_index"]]
    outcome = ("verified_feasible" if evidence and evidence["status"] == "accepted"
               else "proven_infeasible_under_protection" if pinned_contradictions
               else "unresolved_after_bounded_search")
    return {"schema": "terrain_palette_result_v1", "status": outcome, "exact": exact,
            "perceptual_provisional": "Project RGB conversions and CIEDE2000, pixel weighted squared error "
                                        "with small normalized-word and CIE L* ordering penalties.",
            "search": search, "candidate": candidate, "checker": evidence,
            "metrics": perceptual_metrics(tiles, candidate) if candidate is not None else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    source = args.fixture.read_bytes()
    result = solve(json.loads(source))
    result["fixture_sha256"] = sha256(source).hexdigest()
    atomic_write(args.output, json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(result["status"], result["search"]["status"])
    if result["checker"]:
        print(result["checker"]["tile_checks_passed_by_layer"], result["checker"]["errors_by_code"])


if __name__ == "__main__":
    main()
