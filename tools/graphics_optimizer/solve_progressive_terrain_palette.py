#!/usr/bin/env python3
"""Jointly solve two static cave intervals with stable tile encodings."""
import argparse
from collections import Counter
from functools import cache
from hashlib import sha256
import json
from pathlib import Path

from audit_r3s1_layer_a import atomic_write
from check_terrain_palette import check_progressive, check_trajectory, trajectory_signature
from solve_terrain_palette import hexword, perceptual_metrics, search_writable

MERGE_LIMITS = (15.0, 16.0, 18.0)
REVERSAL_WEIGHT = 16.0


def joint_tile_requirements(cases):
    joint = {}
    for case in cases:
        if case.get("applicable_animation_constraints"):
            raise ValueError("animated fixtures require a trajectory-aware solver")
        for name, tile in case["tiles"].items():
            key = "visible_pixel_weights"
            constraints = {k: v for k, v in tile.items() if k != key}
            saved = joint.setdefault(name, {**constraints, key: Counter()})
            if {k: v for k, v in saved.items() if k != key} != constraints:
                raise ValueError(f"{name}: tile or palette source changes between fixtures")
            saved[key].update(tile[key])
    return joint


def by_line(tiles):
    lines = {"2": {}, "3": {}}
    for name, tile in tiles.items():
        line = "2" if tile["layer"] == "B" else "3"
        if int(line) not in tile["allowed_lines"]:
            raise ValueError(f"{name}: candidate line disallowed")
        lines[line][name] = {p: int(w, 16) for p, w in tile["exact_cram_by_pen"].items()}
    return lines


def fit(tiles, exact, *, fixed_words=None):
    attempts = []
    for limit in MERGE_LIMITS:
        packed, stats = search_writable(tiles, exact, limit, fixed_words=fixed_words,
                                        reversal_weight=REVERSAL_WEIGHT)
        attempts.append(stats)
        if packed is not None:
            return packed, attempts
    return None, attempts


def preserve_slots(words, tiles, exact):
    """Maximize the weighted pixel count keeping its original source pen."""
    votes = {word: Counter() for word in set(words.values())}
    for name in exact:
        tile = tiles[name]
        for pen, arcade in tile["arcade_by_pen"].items():
            votes[words[int(arcade, 16)]][int(pen)] += tile["visible_pixel_weights"].get(pen, 0)
    return assign_slots(votes, {word: set(range(1, 16)) for word in votes})


def assign_slots(votes, allowed_slots):
    """Select distinct slots with maximum source-index preservation."""
    order = sorted(votes, key=lambda group: (-sum(votes[group].values()), group))
    masks = {group: sum(1 << (i - 1) for i in indices)
             for group, indices in allowed_slots.items()}

    @cache
    def best(pos, available):
        if pos == len(order):
            return (0, ())
        word = order[pos]
        choices = []
        remaining = available & masks[word]
        while remaining:
            bit = remaining & -remaining
            slot = bit.bit_length()
            result = best(pos + 1, available ^ bit)
            if result is not None:
                score, rest = result
                choices.append((score - votes[word][slot], (slot, *rest)))
            remaining ^= bit
        return min(choices, default=None)

    solution = best(0, (1 << 15) - 1)
    if solution is None:
        return None
    _, indices = solution
    return dict(zip(order, indices))


def solve_trajectory_fixture(fixture):
    """Place a small set of clocked uses on a common permissible terrain line."""
    domains = fixture["animation_domains"]
    tracks = fixture["trajectories"]
    if len(domains) != 1 or any(row["action"] != "write" for track in tracks.values() for row in track["phases"]):
        raise ValueError("representative solver requires one synchronized full-write domain")
    consumers = fixture["trajectory_consumers"]
    tiles = fixture["tiles"]
    votes, requirements = {}, {}
    pens = {}
    for name, dynamic in consumers.items():
        pens[name] = {}
        for pen, arcade in tiles[name]["arcade_by_pen"].items():
            track_id = dynamic.get(pen)
            if track_id:
                track = tracks[track_id]
                group = ("track", trajectory_signature(track))
                word = track["initial"]["genesis_cram"]
            else:
                group = ("static", arcade)
                word = tiles[name]["exact_cram_by_pen"][pen]
            requirements.setdefault(group, (word, set()))
            if track_id:
                requirements[group][1].add(track_id)
            votes.setdefault(group, Counter())[int(pen)] += 1
            pens[name][pen] = group
    possible = set.intersection(*(set(tiles[name]["allowed_lines"]) for name in consumers))
    attempts = []
    for line in sorted(possible):
        key = str(line)
        protected = fixture["protected_lines"].get(key, {})
        free = set(range(1, 16)) - {int(i) for i in protected}
        allowed = {group: free | ({int(i) for i, w in protected.items() if w == word and int(i)}
                                 if not track_ids else set())
                   for group, (word, track_ids) in requirements.items()}
        slots = assign_slots(votes, allowed)
        attempts.append({"line": line, "unprotected_opaque_slots": sorted(free), "fit_found": slots is not None})
        if slots is None:
            continue
        palettes = {line: words.copy() for line, words in fixture["baseline_palettes"].items()}
        owners = {}
        for group, (word, track_ids) in requirements.items():
            i = slots[group]
            palettes[key][i] = word
            if track_ids:
                canonical = tracks[min(track_ids)]
                owners[f"{line}/{i}"] = {"writer_domain": canonical["domain"],
                                         "track_ids": sorted(track_ids),
                                         "active_words": [row["genesis_cram"] for row in canonical["phases"]]}
        assignments = fixture["retained_tile_assignments"].copy()
        for name, groups in pens.items():
            mapping = {p: slots[g] for p, g in groups.items()}
            clear = tiles[name]["transparent_pen"]
            if clear is not None:
                mapping[str(clear)] = 0
            assignments[name] = {"line": line, "pen_to_index": mapping}
        candidate = {"palettes": palettes, "assignments": assignments, "animated_destinations": owners,
                     "animation_domains": domains, "geographical_writes": {"while_active": {}, "while_holding": {}}}
        checked = check_trajectory(fixture, candidate)
        if checked["status"] == "accepted":
            return {"status": "verified_feasible", "candidate": candidate, "checker": checked, "attempts": attempts}
        attempts[-1]["checker"] = checked
    return {"status": "unresolved_in_bounded_search", "attempts": attempts}


def propose(tiles, background):
    exact = by_line(tiles)
    b_normalized = {}
    for name in exact["2"]:
        tile = tiles[name]
        for pen, arcade in tile["arcade_by_pen"].items():
            b_normalized[int(arcade, 16)] = exact["2"][name][pen]
    count = Counter(b_normalized.values())
    # Keep normalized values that are already distinct. Slot identity remains
    # fixed even for the collision group whose values can now change.
    keep = {source: word for source, word in b_normalized.items() if count[word] == 1}
    b_words, b_search = fit(tiles, exact["2"], fixed_words=keep)
    a_words, a_search = fit(tiles, exact["3"])
    search = {"2": b_search, "3": a_search}
    if a_words is None or b_words is None:
        return None, search
    slots = preserve_slots(a_words, tiles, exact["3"])
    l2, l3 = list(background), ["0x0000"] * 16
    for word, slot in slots.items():
        l3[slot] = hexword(word)
    assignments = {}
    for name, tile in sorted(tiles.items()):
        if tile["layer"] == "B":
            indices = tile["source_to_fixed_destination_index"].copy()
            assert set(indices) == set(tile["arcade_by_pen"])
            for pen, raw in tile["arcade_by_pen"].items():
                l2[indices[pen]] = hexword(b_words[int(raw, 16)])
            line = 2
        else:
            indices = {pen: slots[a_words[int(raw, 16)]] for pen, raw in tile["arcade_by_pen"].items()}
            line = 3
        if tile["transparent_pen"] is not None:
            indices[str(tile["transparent_pen"])] = 0
        assignments[name] = {"line": line, "pen_to_index": indices}
    return {"palettes": {"2": l2, "3": l3}, "assignments": assignments}, search


def index_stats(tiles, candidate):
    counts = {"A": Counter(), "B": Counter()}
    for name, tile in tiles.items():
        target = candidate["assignments"][name]["pen_to_index"]
        scope = counts[tile["layer"]]
        scope["uses"] += 1
        scope["uses_all_opaque_indices_kept"] += all(int(pen) == target[pen] for pen in tile["arcade_by_pen"])
        for pen in tile["arcade_by_pen"]:
            weight = tile["visible_pixel_weights"].get(pen, 0)
            scope["source_pen_uses"] += 1
            scope["weighted_source_pixels"] += weight
            if int(pen) == target[pen]:
                scope["source_pen_uses_kept"] += 1
                scope["weighted_source_pixels_kept"] += weight
    return counts


def midpoint(fixture, result):
    left, right = fixture["configuration_order"]
    old, new = (result["configurations"][key] for key in (left, right))

    def entries(candidate):
        return {(str(tile["line"]), i) for tile in candidate["assignments"].values()
                for i in tile["pen_to_index"].values() if i}

    before, after = entries(old), entries(new)
    pinned = sorted(before & after)
    changes = [(line, index, old["palettes"][line][index], new["palettes"][line][index])
               for line in ("2", "3") for index in range(16)
               if old["palettes"][line][index] != new["palettes"][line][index]]
    return {"retained_used_slots": [[line, i, new["palettes"][line][i]] for line, i in pinned],
            "released_used_slots": sorted(before - after), "introduced_used_slots": sorted(after - before),
            "changed_cram_words": changes, "reuse_identical_palette": not changes,
            "retained_tile_uses": sorted(old["assignments"].keys() & new["assignments"].keys()),
            "outgoing_only_tile_uses": sorted(old["assignments"].keys() - new["assignments"].keys()),
            "incoming_only_tile_uses": sorted(new["assignments"].keys() - old["assignments"].keys())}


def solve(data):
    cases = data["configurations"]
    joint = joint_tile_requirements(cases.values())
    # Equal per-line source domains are required for this single-palette
    # strategy. Check the pair scopes independently before combining tile-local
    # conflict edges. No three-record viewport is supplied to the optimizer.
    domains = {}
    for key, cfg in cases.items():
        lines = by_line(cfg["tiles"])
        domains[key] = {line: sorted({cfg["tiles"][name]["arcade_by_pen"][pen]
                                     for name, colors in uses.items() for pen in colors})
                        for line, uses in lines.items()}
    if any(domain != next(iter(domains.values())) for domain in domains.values()):
        raise ValueError("different color domains require slot reassignment across intervals")
    candidate, search = propose(joint, data["background_normalized_reference"])
    result = {"schema": "progressive_terrain_result_v1", "paired_color_domains": domains, "search": search}
    if candidate is None:
        return {**result, "status": "bounded_search_exhausted"}
    result["configurations"] = {
        key: {"palettes": candidate["palettes"],
              "assignments": {name: candidate["assignments"][name] for name in scope["tiles"]}}
        for key, scope in cases.items()}
    regression_scope = data["regression"]["tiles"]
    if not regression_scope.keys() <= joint.keys():
        raise ValueError("regression fixture contains uses outside the selected scopes")
    regression = {"palettes": candidate["palettes"],
                  "assignments": {name: candidate["assignments"][name] for name in regression_scope}}
    result["regression"] = regression
    result["midpoint_49"] = midpoint(data, result)
    checked = check_progressive(data, result)
    result["checker"] = checked
    result["status"] = "verified_feasible" if checked["status"] == "accepted" else "candidate_rejected"
    result["metrics"] = {key: {"perceptual": perceptual_metrics(scope["tiles"], result["configurations"][key]),
                               "index_preservation": index_stats(scope["tiles"], result["configurations"][key])}
                         for key, scope in cases.items()}
    result["metrics"]["regression"] = {"perceptual": perceptual_metrics(data["regression"]["tiles"], regression),
                                      "index_preservation": index_stats(data["regression"]["tiles"], regression)}
    mappings = {}
    for name, tile in joint.items():
        digest = tile["indexed_pattern"]
        mapping = tuple(sorted(candidate["assignments"][name]["pen_to_index"].items()))
        mappings.setdefault(digest, set()).add(mapping)
    result["physical_patterns"] = {
        "source_patterns": len(mappings), "additional_encoding_copies": sum(len(v) - 1 for v in mappings.values()),
        "stable_index_mapping_by_source_pattern": {digest: dict(next(iter(m)))
                                                    for digest, m in mappings.items() if len(m) == 1}}
    result["error_metric"] = (
        "Provisional CIEDE2000 with existing project RGB conversions and a strong CIE L* reversal penalty. "
        "Pair weights are source placement pixel counts in each fixture envelope, not viewport frequencies."
    )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    source = args.fixture.read_bytes()
    result = solve(json.loads(source))
    result["fixture_sha256"] = sha256(source).hexdigest()
    atomic_write(args.output, json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(result["status"])
    for name, check_result in result.get("checker", {}).get("configurations", {}).items():
        print(name, check_result["status"], check_result["tile_checks_passed_by_layer"])


if __name__ == "__main__":
    main()
