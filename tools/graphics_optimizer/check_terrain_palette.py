#!/usr/bin/env python3
"""Independent hardware and color-distinction checker for a terrain fixture."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

VALID_CRAM_MASK = 0x0EEE


def cram_word(value):
    try:
        word = int(value, 16)
    except (TypeError, ValueError):
        return None
    return word if word >= 0 and word & ~VALID_CRAM_MASK == 0 else None


def check(fixture, result):
    tiles = fixture["tiles"]
    assignments = result.get("assignments", {})
    palettes = result.get("palettes", {})
    problems = []
    terrain_lines = {"2", "3"}

    def flag(code, **context):
        problems.append({"code": code, **context})

    if set(palettes) != terrain_lines:
        flag("wrong_palette_lines")
    words_by_line = {}
    for line, values in palettes.items():
        if not isinstance(values, list) or len(values) != 16:
            flag("wrong_line_size", line=line)
            continue
        words_by_line[line] = [cram_word(v) for v in values]
        if None in words_by_line[line]:
            flag("invalid_cram_word", line=line)
    for line, locks in fixture["protected_lines"].items():
        for index, value in locks.items():
            words = words_by_line.get(line)
            if words is None or words[int(index)] != cram_word(value):
                flag("protected_entry_changed", line=line, index=int(index))
    if fixture.get("applicable_animation_constraints"):
        flag("animated_fixture_not_supported")

    for tile_id in sorted(set(tiles) | set(assignments)):
        if tile_id not in tiles or tile_id not in assignments:
            flag("unexpected_or_missing_tile", tile=tile_id)
            continue
        required, actual = tiles[tile_id], assignments[tile_id]
        line = str(actual.get("line"))
        if line not in terrain_lines or int(line) not in required["allowed_lines"]:
            flag("invalid_tile_line", tile=tile_id)
            continue
        words = words_by_line.get(line)
        if words is None:
            continue
        indices = actual.get("pen_to_index", {})
        opaque = required["arcade_by_pen"]
        clear = required["transparent_pen"]
        if set(indices) != (set(opaque) | ({str(clear)} if clear is not None else set())):
            flag("source_pen_mapping_incomplete", tile=tile_id)
        if clear is not None and indices.get(str(clear)) != 0:
            flag("transparency_changed", tile=tile_id)
        colors = {}
        for pen, source in opaque.items():
            target = indices.get(pen)
            if type(target) is not int or not 1 <= target <= 15:
                flag("invalid_opaque_index", tile=tile_id, pen=pen)
                continue
            fixed = required["source_to_fixed_destination_index"].get(pen)
            if fixed is not None and target != fixed:
                flag("protected_pen_index_changed", tile=tile_id, pen=pen)
            if words[target] is None:
                flag("invalid_opaque_word", tile=tile_id, pen=pen)
                continue
            colors[pen] = words[target]
            if int(source, 16) == 0 and words[target] != 0:
                flag("opaque_black_changed", tile=tile_id, pen=pen)
        collisions = [[i, j] for index, i in enumerate(colors) for j in list(colors)[index + 1:]
                      if int(opaque[i], 16) != int(opaque[j], 16) and colors[i] == colors[j]]
        if len(set(colors.values())) != required["required_opaque_color_count"] or collisions:
            flag("ordinary_tile_distinction_failed", tile=tile_id, colliding_pen_pairs=collisions,
                 required=required["required_opaque_color_count"], actual=len(set(colors.values())))
    failed_tiles = {p["tile"] for p in problems if "tile" in p}
    qualified = sorted(set(tiles) - failed_tiles)
    return {"status": "rejected" if problems else "accepted",
            "tile_checks_passed_by_layer": dict(Counter(tiles[k]["layer"] for k in qualified)),
            "errors_by_code": dict(Counter(p["code"] for p in problems)),
            "errors": problems}


def check_progressive(fixture, result):
    order = fixture["configuration_order"]
    cases = fixture["configurations"]
    candidates = result["configurations"]
    if set(order) != set(cases) or set(order) != set(candidates):
        raise ValueError("configuration keys differ")
    checks = {name: check(cases[name], candidates[name]) for name in order}
    regression = check(fixture["regression"], result["regression"])
    errors = []
    patterns = {}
    outside_pairs = fixture.get("shared_pattern_pens_to_keep_separate", {})
    for name in order:
        for tile, assignment in candidates[name]["assignments"].items():
            pattern = cases[name]["tiles"][tile]["indexed_pattern"]
            mapping = assignment["pen_to_index"]
            if patterns.setdefault(pattern, mapping) != mapping:
                errors.append({"code": "shared_pattern_would_need_an_extra_encoding",
                               "configuration": name, "tile": tile})
            for left, right in outside_pairs.get(pattern, ()):
                if left not in mapping or right not in mapping or mapping[left] == mapping[right]:
                    errors.append({"code": "shared_source_pens_collapsed", "configuration": name,
                                   "tile": tile, "source_pens": [left, right]})
    for left, right in zip(order, order[1:]):
        old, new = candidates[left], candidates[right]
        common = old["assignments"].keys() & new["assignments"].keys()
        for tile in sorted(common):
            previous, following = old["assignments"][tile], new["assignments"][tile]
            if previous != following:
                errors.append({"code": "retained_tile_assignment_changed", "tile": tile})
            line = str(previous["line"])
            if any(old["palettes"][line][i] != new["palettes"][line][i]
                   for i in previous["pen_to_index"].values() if i):
                errors.append({"code": "retained_color_changed", "tile": tile})
    okay = (not errors and regression["status"] == "accepted"
            and all(value["status"] == "accepted" for value in checks.values()))
    return {"status": "accepted" if okay else "rejected", "configurations": checks,
            "regression": regression, "stability_errors": errors}


def trajectory_signature(track):
    fields = ("arcade_xbgr555", "genesis_cram")
    return (track["domain"], tuple(track["initial"][key] for key in fields),
            tuple((row["action"], *(row[key] for key in fields)) for row in track["phases"]))


def check_trajectory(fixture, candidate):
    """Check initialization, clocked writes and every possible last-written hold."""
    errors = []
    domains, tracks = fixture["animation_domains"], fixture["trajectories"]
    owners = candidate["animated_destinations"]
    assignments = candidate["assignments"]
    if candidate["animation_domains"] != domains:
        errors.append({"code": "writer_contract_changed"})
    if len(domains) != 1:
        raise ValueError("representative checker requires one synchronized clock domain")
    domain_id, domain = next(iter(domains.items()))
    phases = domain["phase_order"]
    if domain["stop_action"] != "retain_last_written_color":
        raise ValueError("unsupported stop behavior")
    slot_tracks, static_slots, patterns = {}, set(), {}
    for name, ass in assignments.items():
        tile = fixture["tiles"][name]
        mapping = ass["pen_to_index"]
        if patterns.setdefault(tile["indexed_pattern"], mapping) != mapping:
            errors.append({"code": "shared_pattern_would_need_an_extra_encoding", "tile": name})
        for left, right in fixture["shared_pattern_pens_to_keep_separate"].get(tile["indexed_pattern"], ()):
            if left not in mapping or right not in mapping or mapping[left] == mapping[right]:
                errors.append({"code": "shared_source_pens_collapsed", "tile": name})
        if name in fixture["retained_tile_assignments"] and fixture["retained_tile_assignments"][name] != ass:
            errors.append({"code": "retained_tile_assignment_changed", "tile": name})
        for pen in tile["arcade_by_pen"].keys() & mapping.keys():
            slot = f"{ass['line']}/{mapping[pen]}"
            track = fixture["trajectory_consumers"].get(name, {}).get(pen)
            if track is None:
                static_slots.add(slot)
            else:
                slot_tracks.setdefault(slot, set()).add(track)
    for slot in sorted(static_slots & (slot_tracks.keys() | owners.keys())):
        errors.append({"code": "static_consumer_on_animated_slot", "slot": slot})
    for slot in sorted(slot_tracks.keys() | owners.keys()):
        inputs = slot_tracks.get(slot, set())
        line, index = slot.split("/")
        if line not in ("2", "3") or index not in set(map(str, range(1, 16))):
            errors.append({"code": "invalid_animated_destination", "slot": slot})
            continue
        if index in fixture.get("protected_lines", {}).get(line, {}):
            errors.append({"code": "animated_slot_claims_protected_static_word", "slot": slot})
        if len({trajectory_signature(tracks[t]) for t in inputs}) > 1:
            errors.append({"code": "incompatible_trajectories_share_slot", "slot": slot})
        plan = owners.get(slot)
        if not plan or set(plan["track_ids"]) != inputs or plan["writer_domain"] != domain_id:
            errors.append({"code": "animated_slot_ownership_mismatch", "slot": slot})
            continue
        if len(plan["active_words"]) != len(phases) or any(cram_word(w) is None for w in plan["active_words"]):
            errors.append({"code": "invalid_animation_phase_words", "slot": slot})
        if fixture.get("animation_value_policy") == "exact_normalized_source":
            for track in sorted(inputs):
                source = tracks[track]
                expected = [row["genesis_cram"] for row in source["phases"]]
                if (expected != plan["active_words"]
                        or candidate["palettes"][line][int(index)] != source["initial"]["genesis_cram"]):
                    errors.append({"code": "animation_words_differ_from_source", "slot": slot, "track": track})
    for state, writes in candidate["geographical_writes"].items():
        for slot in writes.keys() & owners.keys():
            errors.append({"code": "geography_overwrites_writer_state", "state": state, "slot": slot})
    for phase, mapping in candidate.get("phase_assignment_overrides", {}).items():
        if mapping != assignments:
            errors.append({"code": "indexed_mapping_changed_by_phase", "phase": phase})

    states = {}
    for name, phase in [("initialize", None), *((f"active_{p}", p) for p in phases),
                        *((f"hold_after_{p}", p) for p in phases)]:
        palettes = {line: words.copy() for line, words in candidate["palettes"].items()}
        if phase is not None:
            for slot, plan in owners.items():
                line, i = slot.split("/")
                if line in palettes and i in set(map(str, range(1, 16))) and phase < len(plan["active_words"]):
                    palettes[line][int(i)] = plan["active_words"][phase]
            event = "while_holding" if name.startswith("hold") else "while_active"
            for slot, word in candidate["geographical_writes"].get(event, {}).items():
                line, i = slot.split("/")
                palettes[line][int(i)] = word
        tiles = {}
        for key, tile in fixture["tiles"].items():
            words = tile["arcade_by_pen"].copy()
            for pen, track in fixture["trajectory_consumers"].get(key, {}).items():
                source = tracks[track]["initial"] if phase is None else tracks[track]["phases"][phase]
                if source.get("action") == "retain":
                    raise ValueError("current checker needs source-resolved phase writes")
                words[pen] = source["arcade_xbgr555"]
            tiles[key] = {**tile, "arcade_by_pen": words,
                          "required_opaque_color_count": len(set(words.values()))}
        checked = check({**fixture, "tiles": tiles}, {"palettes": palettes, "assignments": assignments})
        states[name] = {"checker": checked, "animated_words": {
            slot: palettes[line][int(index)] for slot in sorted(owners)
            for line, index in [slot.split("/")] if line in palettes and index in set(map(str, range(1, 16)))},
            "required_opaque_counts": {key: tiles[key]["required_opaque_color_count"]
                                      for key in fixture["trajectory_consumers"]}}
    return {"status": "rejected" if errors or any(
        state["checker"]["status"] != "accepted" for state in states.values()) else "accepted",
        "trajectory_errors": errors, "states": states}


def check_pattern_line_conflict(fixture, certificate):
    """Verify a lower bound using the original high/low phase roles."""
    names = certificate["tile_uses"]
    visible = fixture["source_pattern_witness"]["visible_pen_14_pixels"]
    patterns, roles, domains = set(), {}, set()
    for name in names:
        if not visible.get(name) or name not in fixture["animated_uses_projected_after_arm"]:
            raise ValueError(f"{name}: no applicable visible source witness")
        tile = fixture["tiles"][name]
        patterns.add(tile["indexed_pattern"])
        if sorted(tile["allowed_lines"]) != [2, 3]:
            raise ValueError("certificate expects the two approved terrain lines")
        lookup = fixture["trajectory_consumers"][name]
        a, b = (fixture["trajectories"][lookup[p]] for p in ("14", "15"))
        if a["domain"] != b["domain"]:
            raise ValueError("pen roles must share a clock")
        domains.add(a["domain"])
        if (len(a["phases"]) != 4 or len(b["phases"]) != 4
                or fixture["animation_domains"][a["domain"]]["phase_order"] != [0, 1, 2, 3]):
            raise ValueError("certificate requires the audited four-phase clock order")
        direction = []
        for left, right in zip(a["phases"], b["phases"], strict=True):
            if left["action"] != "write" or right["action"] != "write":
                raise ValueError("certificate requires four full-write phases")
            left, right = int(left["arcade_xbgr555"], 16), int(right["arcade_xbgr555"], 16)
            steps = [(left >> shift & 31) - (right >> shift & 31) for shift in (0, 5, 10)]
            if min(steps) < 0 < max(steps):
                raise ValueError("source pens are not ordered component-wise")
            direction.append("equal" if left == right else "higher" if max(steps) > 0 else "lower")
        roles[name] = direction
    if patterns != {certificate["physical_pattern"]} or len(domains) != 1:
        raise ValueError("certificate needs one shared encoding and synchronized clock")
    count = len({tuple(phases) for phases in roles.values()})
    return {"status": "verified_infeasible" if count > 2 else "inconclusive",
            "opaque_pen_14_relative_to_15_at_each_phase": roles,
            "distinct_phase_roles": count, "available_independent_line_roles": 2}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path, nargs="?")
    parser.add_argument("result", type=Path, nargs="?")
    parser.add_argument("--regression", type=Path)
    parser.add_argument("--progressive", action="store_true")
    parser.add_argument("--trajectory", action="store_true")
    parser.add_argument("--pattern-line-conflict", action="store_true")
    args = parser.parse_args()
    if args.regression:
        data = json.loads(args.regression.read_text())
        checked = check(data["fixture"], data["result"])
        assert checked["errors_by_code"] == data["expected_errors_by_code"], checked
        # The control differs only in one palette word, leaving the two indices unchanged.
        data["result"]["palettes"]["3"][2] = "0x0004"
        assert check(data["fixture"], data["result"])["status"] == "accepted"
        print("PASS: identical CRAM words at different indices rejected; distinct words accepted")
        return
    if not args.fixture or not args.result:
        parser.error("provide fixture and result files, or --regression")
    fixture_bytes = args.fixture.read_bytes()
    result = json.loads(args.result.read_text())
    if result.get("fixture_sha256") != sha256(fixture_bytes).hexdigest():
        parser.error("result references a different fixture")
    fixture = json.loads(fixture_bytes)
    if args.pattern_line_conflict:
        checked = check_pattern_line_conflict(fixture, result["packing_certificate"])
        print(json.dumps(checked, indent=2))
        raise SystemExit(checked["status"] != "verified_infeasible")
    if args.trajectory:
        checked = check_trajectory(fixture, result["candidate"])
    elif args.progressive:
        checked = check_progressive(fixture, result)
    else:
        checked = check(fixture, result["candidate"])
    print(json.dumps({k: v for k, v in checked.items() if k != "errors"}, indent=2))
    raise SystemExit(checked["status"] != "accepted")


if __name__ == "__main__":
    main()
