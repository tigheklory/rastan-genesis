#!/usr/bin/env python3
"""Extend the verified 0227 cave encoding through the initial seed and two intervals."""
from collections import Counter
from hashlib import sha256
from itertools import combinations

from build_r3s1_cave_progressive_fixtures import (
    Audit, CONSTRAINTS, FIRST, OUTPUT as PRIOR_REQUIREMENTS, REGIONS, SHARED,
    pair_fixture, progression, read, save,
)
from check_terrain_palette import check_progressive
from solve_progressive_terrain_palette import (
    REVERSAL_WEIGHT, assign_slots, index_stats, joint_tile_requirements,
)
from solve_terrain_palette import distance, hexword, perceptual_metrics, search_writable

PRIOR_RESULT = PRIOR_REQUIREMENTS.with_name("progressive_cave_result.json")
REQUIREMENTS = PRIOR_REQUIREMENTS.with_name("initial_cave_requirements.json")
RESULT = PRIOR_REQUIREMENTS.with_name("initial_cave_result.json")
EARLY = [("entry-46", [46], [0, 256]), ("46-47", [46, 47], [256, 768]),
         ("47-48", [47, 48], [768, 1280])]


def new_fixture(audit, corpus, geo, previous, outside):
    reference = list(progression(audit.maincpu, FIRST))
    early = {name: pair_fixture(audit, corpus, records, reference, geo["regions"]["cave"],
                                interval=interval, include_initial_seed=name == "entry-46")
             for name, records, interval in EARLY}
    return {**previous, "configurations": early | previous["configurations"],
            "configuration_order": [*early, *previous["configuration_order"]],
            "shared_pattern_pens_to_keep_separate": {key: sorted(pairs) for key, pairs in outside.items()},
            "scope": "Ordinary seed-46 forward reference and disjoint midpoint scopes. Whole A backing owners. "
                     "Independent half-rate B columns, all rows before A occlusion. Entry includes the complete B seed.",
            "source_0227": {"requirements": PRIOR_REQUIREMENTS.name, "result": PRIOR_RESULT.name,
                            "shared_patterns": SHARED.name}}


def exterior_requirements(corpus, shared):
    return {row["hash"]: {tuple(map(str, pair)) for name in row["exterior_uses"]
                         for pair in corpus["palette_constraints"][corpus["uses"][name]["palette_constraint"]]
                         ["states"]["base_initializer"]["distinct_source_pen_pairs"]}
            for row in shared["shared_patterns"]}


def snapshot(joint, previous):
    assignments = {key: val for conf in previous["configurations"].values()
                   for key, val in conf["assignments"].items()}
    palettes = next(iter(previous["configurations"].values()))["palettes"]
    a_words, a_slots = {}, {}
    for key, assignment in assignments.items():
        tile = joint[key]
        if tile["layer"] == "A":
            for pen, raw in tile["arcade_by_pen"].items():
                word = int(raw, 16)
                slot = assignment["pen_to_index"][pen]
                assert a_slots.setdefault(word, slot) == slot and assignment["line"] == 3
                a_words[word] = int(palettes["3"][slot], 16)
    return assignments, palettes, a_slots, a_words


def encoding(tiles, baseline, a_slots):
    out = {}
    for name, tile in tiles.items():
        if name in baseline:
            out[name] = baseline[name]
            continue
        if tile["layer"] == "B":
            out[name] = {"line": 2, "pen_to_index": tile["source_to_fixed_destination_index"]}
            continue
        pens = {pen: a_slots.get(int(raw, 16)) for pen, raw in tile["arcade_by_pen"].items()}
        if tile["transparent_pen"] is not None:
            pens[str(tile["transparent_pen"])] = 0
        out[name] = {"line": 3, "pen_to_index": pens}
    return out


def split_required(tile, outside, mapping):
    pairs = outside.get(tile["indexed_pattern"], ())
    return {pair for pair in pairs if mapping.get(pair[0]) == mapping.get(pair[1])}


def group_votes(tiles, outside):
    # Same cave word may require distinct indices for the exterior encoding.
    splits = set()
    for t in tiles.values():
        for left, right in outside.get(t["indexed_pattern"], ()):
            if t["arcade_by_pen"][left] == t["arcade_by_pen"][right]:
                splits.update((int(t["arcade_by_pen"][left], 16), pen) for pen in (left, right))
    assigned = {}
    votes = {}
    for name, tile in tiles.items():
        assigned[name] = {}
        for pen, word in tile["arcade_by_pen"].items():
            raw = int(word, 16)
            group = (raw, pen if (raw, pen) in splits else "")
            assigned[name][pen] = group
            votes.setdefault(group, Counter())[int(pen)] += tile["visible_pixel_weights"][pen]
    return assigned, votes


def fit_l2(tiles, outside, palette, used, a_words):
    fixed = {index: int(palette[index], 16) for index in used}
    words = set(fixed.values())
    free = set(range(1, 16)) - fixed.keys()
    exact = {name: {pen: int(word, 16) for pen, word in tile["exact_cram_by_pen"].items()}
             for name, tile in tiles.items()}
    per_use, votes = group_votes(tiles, outside)
    per_color = {raw for raw, _ in votes}
    aliases = len(votes) - len(per_color)
    anchors = sorted((raw, a_words[raw]) for raw in per_color if raw in a_words and a_words[raw] not in words)
    best = None
    trials = []
    # Keep the active L2 slots fixed and fill only the unreferenced slots.
    # Use the existing bounded fitter on candidate subsets of retained A shades.
    for keep in combinations(anchors, min(len(anchors), len(free) - aliases)):
        allowed = tuple(sorted(words | set(dict(keep).values())))
        packed, stats = search_writable(tiles, exact, 16, fixed_words=dict(keep),
                                        reversal_weight=REVERSAL_WEIGHT, allowed_words=allowed)
        trials.append({"anchored_colors": dict(keep), "bounded_search": stats, "fit_found": packed is not None})
        if packed is None:
            continue
        choices = {group: free | {i for i, word in fixed.items() if word == packed[group[0]]}
                   for group in votes}
        slots = assign_slots(votes, choices)
        if slots is None:
            trials[-1]["fit_found"] = False
            continue
        ordering = (stats["objective"], sorted(slots.items()))
        if best is None or ordering < best[0]:
            mapped = {}
            out = list(palette)
            for group, index in slots.items():
                out[index] = hexword(packed[group[0]])
            for name, pens in per_use.items():
                indices = {pen: slots[group] for pen, group in pens.items()}
                if tiles[name]["transparent_pen"] is not None:
                    indices[str(tiles[name]["transparent_pen"])] = 0
                mapped[name] = {"line": 2, "pen_to_index": indices}
            best = ordering, out, mapped
    return best, trials


def solve(requirements, previous):
    joint = joint_tile_requirements(requirements["configurations"].values())
    outside = requirements["shared_pattern_pens_to_keep_separate"]
    baseline, old_palette, a_slots, a_words = snapshot(joint, previous)
    assignments = encoding(joint, baseline, a_slots)
    impacted = set()
    black = []
    legacy_shared_conflicts = []
    for name, tile in joint.items():
        if tile["layer"] != "A":
            continue
        mapping = assignments[name]["pen_to_index"]
        if "0x0000" in tile["arcade_by_pen"].values():
            black.append(name)
            impacted.add(tile["indexed_pattern"])
        if split_required(tile, outside, mapping):
            impacted.add(tile["indexed_pattern"])
            if name in baseline:
                legacy_shared_conflicts.append(name)
    moved = {name: tile for name, tile in joint.items() if tile["indexed_pattern"] in impacted}
    used = {i for name, ass in assignments.items() if joint[name]["layer"] == "B"
            for i in ass["pen_to_index"].values() if i}
    prototype = {"unchanged_palette": {
        "black_tile_uses": sorted(black), "0227_shared_uses_with_exterior_alias_conflict": sorted(legacy_shared_conflicts),
        "black_l3_nonzero_slot_present": "0x0000" in old_palette["3"][1:],
        "min_l2_error_for_0x6B0E": min(round(distance(0x6B0E, int(v, 16), True), 3)
                                      for v in old_palette["2"][1:])}}
    fit, trials = fit_l2(moved, outside, old_palette["2"], used, a_words)
    prototype["bounded_l2_fits"] = trials
    if fit is None:
        return {**prototype, "status": "bounded_search_exhausted"}
    _, l2, revised = fit
    assignments.update(revised)
    assert all(None not in a["pen_to_index"].values() for a in assignments.values())
    palette = {"2": l2, "3": old_palette["3"]}

    def candidate(scope):
        return {"palettes": palette, "assignments": {name: assignments[name] for name in scope["tiles"]}}

    result = {**prototype, "schema": "initial_cave_palette_result_v1",
              "configurations": {name: candidate(scope) for name, scope in requirements["configurations"].items()},
              "regression": candidate(requirements["regression"])}
    checked = check_progressive(requirements, result)
    stable = {}
    exterior_failures = []
    for name, ass in assignments.items():
        pattern = joint[name]["indexed_pattern"]
        mapping = ass["pen_to_index"]
        stable.setdefault(pattern, mapping)
        if split_required(joint[name], outside, mapping):
            exterior_failures.append(name)
    midpoint_changes = {}
    names = requirements["configuration_order"]
    for mid, before, after in zip((46, 47, 48, 49), names, names[1:]):
        old, new = (result["configurations"][key]["palettes"] for key in (before, after))
        midpoint_changes[mid] = [[line, index, value, other] for line in old
                                 for index, (value, other) in enumerate(zip(old[line], new[line]))
                                 if value != other]
    result.update({
        "status": "verified_feasible" if checked["status"] == "accepted" and not exterior_failures else "candidate_rejected",
        "checker": checked, "exterior_split_conflicts": sorted(exterior_failures),
        "palette_configurations": {"initial-cave-v1": palette},
        "configuration_palette_identity": {name: "initial-cave-v1" for name in result["configurations"]},
        "animated_entry_ownership": requirements["future_animation"],
        "midpoint_cram_changes": midpoint_changes,
        "revised_0227_tile_assignments": sorted(name for name, a in baseline.items() if assignments[name] != a),
        "l2_previously_unreferenced_word_changes": [[i, old_palette["2"][i], w] for i,w in enumerate(l2)
                                                     if old_palette["2"][i] != w],
        "physical_patterns": {"stable_index_mapping_by_source_pattern": stable,
                              "adds_encoding_copies": len({(joint[n]["indexed_pattern"],
                                                           tuple(sorted(a["pen_to_index"].items())))
                                                          for n, a in assignments.items()}) - len(stable),
                              "shared_cave_exterior_patterns_with_mapping": len(stable.keys() & outside.keys())},
        "metrics": {name: {"index_preservation": index_stats(cfg["tiles"], result["configurations"][name]),
                           "perceptual": perceptual_metrics(cfg["tiles"], result["configurations"][name])}
                    for name, cfg in requirements["configurations"].items()},
    })
    assert all(l2[index] == old_palette["2"][index] for index in used)
    return result


def main():
    audit = Audit()
    corpus = read(CONSTRAINTS)
    outside = exterior_requirements(corpus, read(SHARED))
    fixture = new_fixture(audit, corpus, read(REGIONS), read(PRIOR_REQUIREMENTS), outside)
    save(REQUIREMENTS, fixture)
    result = solve(fixture, read(PRIOR_RESULT))
    result["fixture_sha256"] = sha256(REQUIREMENTS.read_bytes()).hexdigest()
    save(RESULT, result)
    print(result["status"])
    for name, checked in result.get("checker", {}).get("configurations", {}).items():
        print(name, checked["status"], checked["tile_checks_passed_by_layer"])


if __name__ == "__main__":
    main()
