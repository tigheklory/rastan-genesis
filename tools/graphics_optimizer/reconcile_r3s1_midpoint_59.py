#!/usr/bin/env python3
"""Check midpoint 59 with the existing cliff mappings and palette words pinned."""
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
from itertools import combinations

import numpy as np

from audit_r3s1_layer_b import palette as arcade_palette
from check_terrain_palette import check
from extend_r3s1_midpoint_52_53 import pixel_uses
from extend_r3s1_midpoint_58_59 import (
    Audit, BASELINE, FIRST, OUT as PRIOR, REGIONS, SEEDS, a_frontier, contrast,
    encode, indexed_roles, lab, label, locate_usage, packed, pose, progression,
    read, recount, save, terrain_pixels, visible, write_sheet,
)
from mockup_r3s1_flame_highlights import APPROVED

OUT = PRIOR.parent / "midpoint_59_completion"
TERRAIN_LINES = (0, 2, 3)
INCOMING_BANKS = (8, 26)


def use_slots(names, assignments):
    slots = defaultdict(set)
    for name in set(names) & assignments.keys():
        ass = assignments[name]
        for index in set(ass["pen_to_index"].values()) - {0}:
            slots[f"{ass['line']}/{index}"].add(name)
    return {slot: sorted(uses) for slot, uses in sorted(slots.items())}


def check_static(tiles, assignments, palettes):
    """Check one line at a time, with an equivalent checker slot for authored L0."""
    results = {}
    for line in TERRAIN_LINES:
        mapped = {name: ass for name, ass in assignments.items() if ass["line"] == line}
        if mapped:
            # The terrain checker supports L2/L3. L0 has the same pixel/index rules.
            checker_line = line or 3
            words = {"2": palettes["2"], "3": palettes[str(line or 3)]}
            if line == 2:
                words["3"] = palettes["3"]
            results[line] = check(
                {"tiles": {name: {**tiles[name], "allowed_lines": [checker_line]} for name in mapped},
                 "protected_lines": {}},
                {"assignments": {name: {**ass, "line": checker_line} for name, ass in mapped.items()},
                 "palettes": words},
            )
    return results


def shade_pairs(tile, mapping, words):
    opaque = tile["arcade_by_pen"]
    pairs = []
    for p, q in combinations(opaque, 2):
        source = lab(int(opaque[p], 16), False)[0] - lab(int(opaque[q], 16), False)[0]
        a, b = words[mapping[p]], words[mapping[q]]
        native = lab(int(a, 16), True)[0] - lab(int(b, 16), True)[0]
        if abs(source) >= 3 and source * native <= 0:
            pairs.append({"pens": [p, q], "indices": [mapping[p], mapping[q]],
                          "arcade_words": [opaque[p], opaque[q]], "cram_words": [a, b],
                          "arcade_delta_Lstar": round(float(source), 3),
                          "genesis_delta_Lstar": round(float(native), 3)})
    return pairs


def retained_rows(audit, tiles, backgrounds, configs, fields):
    all_checks = {}
    raw = arcade_palette(audit.maincpu)
    for row, model in configs.items():
        palettes = model["palettes"]
        b_assign, _, _, _ = indexed_roles(backgrounds, model)
        b_colors = {p: int(v[int(row)+1]["arcade_xbgr555"], 16)
                    for (bank, p), v in raw.items() if bank == 9}
        a_subset = {n: tiles[n] for n in fields if n in model["assignments"]}
        all_checks[row] = {
            "retained_A": check_static(a_subset, {n: model["assignments"][n] for n in a_subset}, palettes),
            "bank_09_B": check_static(dict(recount(backgrounds, b_colors, model)), b_assign, palettes),
            "B_entry_consumers": use_slots(backgrounds, b_assign),
        }
        assert all(c["status"] == "accepted" for k in ("retained_A", "bank_09_B")
                   for c in all_checks[row][k].values())
    return all_checks


def exact_pixels(audit, grids, camera, bank):
    a, _, ax, ay, bx, by = visible(audit, camera)
    names, uses = pixel_uses(audit, grids, camera, a, ax, ay, bx, by)
    return {names[int(k)]: int(v) for k, v in zip(*np.unique(uses[a >> 4 == bank], return_counts=True))}


def matched_preview(audit, grids, camera, model, flame, maps, filename, title, diagnostic=None):
    context = deepcopy(model)
    a, _, ax, ay, bx, by = visible(audit, camera)
    names, uses = pixel_uses(audit, grids, camera, a, ax, ay, bx, by)
    missing = {int(k): names[int(k)] for k in np.unique(uses)
               if names[int(k)] not in context["assignments"]}
    context["assignments"].update({n: {"line": 3, "pen_to_index": {}} for n in missing.values()})
    original, native, _, _, _ = terrain_pixels(audit, grids, camera, context, flame, maps)
    native[np.isin(uses, list(missing))] = (234, 28, 167)
    panels = [("Original arcade", "Matched source terrain", original),
              ("Genesis · verified allocation", "Magenta marks unresolved uses" if missing else "Retained words", native)]
    if diagnostic:
        context["assignments"].update(diagnostic)
        _, trial, _, _, _ = terrain_pixels(audit, grids, camera, context, flame, maps)
        trial[np.isin(uses, [k for k, n in missing.items() if n not in diagnostic])] = (234, 28, 167)
        panels.append(("Genesis · diagnostic variants", "Shared re-encodings under review", trial))
    write_sheet(OUT / filename, panels, title, camera, 1)
    return {"pose": camera, "unqualified_uses_in_view": sorted(missing.values()),
            "unqualified_pixel_count": int(np.count_nonzero(np.isin(uses, list(missing))))}


def first_with_bank(audit, rows, bank):
    for row in rows:
        frontier = a_frontier(row[1])
        columns = audit.window_columns(audit.a_ring(FIRST, frontier), row[1])
        mask = columns >> 4 == bank
        if np.any(mask):
            # Pick a non-wrapping 240-row crop with the most target pixels.
            vertical = np.concatenate(([0], np.cumsum(mask.sum(axis=1))))
            start = int(np.argmax(vertical[240:] - vertical[:-240]))
            return pose(audit, FIRST, row, (start - 8) & 511)
    raise ValueError(f"No forward witness for bank {bank}")


def main():
    audit = Audit()
    requirements, previous = (read(PRIOR / n) for n in ("requirements.json", "result.json"))
    tiles, backgrounds = (requirements[k] for k in ("terrain_uses", "background_bank09_union"))
    paths = requirements["seed_paths"]
    configs = deepcopy(previous["adopted_interval_configurations"])
    cliff = previous["violet_face_assignments_for_later_unverified_apertures"]
    for model in configs.values():
        model["assignments"].update(cliff)
    row6 = configs["6"]
    assignments, palettes = row6["assignments"], row6["palettes"]

    stable = read(BASELINE / "index_trial.json")["physical_mappings"]
    shared = read(OUT.parent / "midpoint_51_52_requirements.json")["shared_pattern_pens_to_keep_separate"]
    assert len(shared) == 64
    assert all(stable[h][p] != stable[h][q] for h, pairs in shared.items() for p, q in pairs)
    current_pattern_maps = {}
    for name in assignments.keys() & tiles.keys():
        tile = tiles[name]
        if tile["arcade_by_pen"]:
            mapping = assignments[name]["pen_to_index"]
            assert current_pattern_maps.setdefault(tile["indexed_pattern"], mapping) == mapping

    stable = stable | current_pattern_maps
    incoming = {n: t for n, t in tiles.items() if t["source_palette_bank"] in INCOMING_BANKS and t["arcade_by_pen"]}
    existing = {n: stable[t["indexed_pattern"]] for n, t in incoming.items()
                if t["indexed_pattern"] in stable}
    failures = {}
    for line in TERRAIN_LINES:
        part = {n: {"line": line, "pen_to_index": m} for n, m in existing.items()}
        failures[line] = {
            "hardware_check": check_static(incoming, part, palettes)[line],
            "inversions": {n: shade_pairs(incoming[n], m, palettes[str(line)]) for n, m in existing.items()},
            "quality_by_bank": {
                bank: contrast(incoming, {n: ass for n, ass in part.items()
                                          if incoming[n]["source_palette_bank"] == bank}, palettes)
                for bank in INCOMING_BANKS
            },
        }

    frontiers, sky_rows, source_rings, first_uses, first_overlap, retained = {}, {}, set(), {}, {}, set()
    for seed in SEEDS:
        path = paths[str(seed)]
        stop = previous["checked_through_publication"][str(seed)]
        end = path["last"]["a_publications"]
        samples = [s for s in path["a_samples"] if stop <= s["a_publication"] <= end]
        first_uses[seed] = next(s for s in samples if set(s["a_uses"]) & incoming.keys())
        first_overlap[seed] = next(s["a_publication"] for s in samples
                                   if any(n.endswith("/01A") for n in s["a_uses"]))
        frontiers[seed] = []
        for sample in samples:
            names = sample["a_uses"]
            frontier = sample["a_publication"]
            frontier_sources = {(seed + (frontier+i)//64, (frontier+i)%64) for i in range(64)}
            source_rings.update(frontier_sources)
            assert not any(tiles[n]["source_palette_bank"] == 22 and tiles[n]["arcade_by_pen"] for n in names)
            retained.update(names)
            frontiers[seed].append({
                "publication": frontier,
                "incoming_by_bank": {bank: [n for n in names if n in incoming and
                                            incoming[n]["source_palette_bank"] == bank] for bank in INCOMING_BANKS},
                "retained_slots": use_slots(names, assignments), "A_entire_aperture_opaque": sample["opaque"],
            })
        sky_rows[seed] = {carry: [list(r) for r in progression(audit.maincpu, seed, carry)
                                 if stop <= a_frontier(r[1]) <= end and (r[4] != 6 or r[-1])]
                          for carry in (-1, 0, 1)}
        assert all(not events for events in sky_rows[seed].values())

    marker_data = read(OUT.parent.parent / "r3s1_pc090oj_color_audit" / "marker_corpus.json")
    mode8_markers = (0x67, 0x4C, 0x55)
    source_matches = [entry for record, col in sorted(source_rings)
                      for entry in marker_data["backing_records"][str(record)]
                      if entry["source_tile_xy"][0] == col and entry["marker"] in mode8_markers]
    assert not source_matches
    assert all(slot not in sample["retained_slots"] for path in frontiers.values()
               for sample in path for slot in ("3/14", "3/15"))
    assert sha256(audit.maincpu).hexdigest() == marker_data["maincpu_sha256"]
    assert [i for i in range(len(audit.maincpu)) if
            audit.maincpu.startswith(bytes.fromhex("3b7c 0008 12ee"), i)] == [0x415a4, 0x4190c, 0x4ac38]

    first = {n: incoming[n] for n in first_uses[FIRST]["a_uses"] if n in incoming}
    rejected = {n: {line: failures[line]["inversions"][n] for line in TERRAIN_LINES}
                for n in first.keys() & existing.keys()
                if all(failures[line]["inversions"][n] for line in TERRAIN_LINES)}
    assert len(first) == 11 and len(rejected) == 7
    first_names = set(first_uses[FIRST]["a_uses"])
    conflict = {}
    for n in sorted(rejected):
        aliases = [k for k in first_names & assignments.keys() if
                   tiles[k]["indexed_pattern"] == incoming[n]["indexed_pattern"]]
        assert aliases and all(assignments[k]["line"] == 3 for k in aliases)
        assert all(not {14, 15}.intersection(i for pair in pairs for i in pair["indices"])
                   for pairs in rejected[n].values())
        conflict[n] = {"retained_aliases": sorted(aliases), "by_line": rejected[n]}

    # Best simple bounded fallback for the first strip only. A separate payload
    # is required wherever the unchanged bank-$07 alias still shares the source.
    variant = {}
    shared_variants = set()
    for n, t in first.items():
        mapping = existing.get(n, {p: int(p) for p in t["arcade_by_pen"]} | (
            {"0": 0} if t["transparent_pen"] is not None else {}))
        changed = {p: {"7": 8, "8": 7}.get(p, i) for p, i in mapping.items()}
        if changed != mapping and n in existing:
            shared_variants.add(n)
        variant[n] = {"line": 3, "pen_to_index": changed}
    variant_checks = check_static(first, variant, palettes)
    quality = contrast(first, variant, palettes)
    assert variant_checks[3]["status"] == "accepted" and quality["clear_order_inversions"] == 0
    assert set(rejected) <= shared_variants
    digests = {}
    for n, ass in variant.items():
        raw = audit.patterns[int(n.split("/")[1], 16)]
        assert sha256(packed(raw)).hexdigest() == first[n]["indexed_pattern"]
        indexed = encode(raw, ass["pen_to_index"])
        assert np.array_equal(raw == 0, indexed == 0)
        digests[n] = sha256(packed(indexed)).hexdigest()
    old_digests = set(previous["graphics_payload"]["new_payload_offsets"])
    old_digests.update(read(OUT.parent / "preferred_exterior_l0" / "indexed_mappings.json")["payload_byte_offset"])
    tested_payloads = set(digests.values()) - old_digests

    checks = retained_rows(audit, tiles, backgrounds, configs, retained)
    OUT.mkdir(parents=True, exist_ok=True)
    save(OUT / "inventory.json", {
        "source_requirements_sha256": sha256((PRIOR / "requirements.json").read_bytes()).hexdigest(),
        "terrain": {n: tiles[n] for n in sorted(retained)},
        "B_scope": "inherited full bank-$09 descriptor union",
        "frontiers": frontiers, "first_overlap": first_overlap, "B_row6_nonsteady_events": sky_rows,
        "mode8_backing_ring_marker_matches": source_matches,
        "mode8_backing_ring_records": sorted({r for r, c in source_rings}),
        "mode8_retirement": {
            "disable": {"arcade_pc": "0x04ACC6", "arcade_mode_word": "A5+0x12EE",
                        "live_cursor": 58, "minimum_A_group": 12, "latch": "A5+0x025A",
                        "minimum_reversible_camera_accumulator": 160},
            "clock_and_mode_reset_arcade_pc": "0x05057A–0x050582",
            "last_arcade_palette_word_held_on_disable": True,
            "L3_14_release_prerequisite": "mode-8 writer no longer targets fire for this residency, even if source mode/hold state is retained",
            "L3_15_release_prerequisite": "no fire consumers in permitted retreat aperture",
            "selected_release_writes": {},
        },
        "mode8_existing_writer_proof": marker_data["mode8_handoff"],
    })
    save(OUT / "result.json", {
        "status": "pinned_allocation_blocked", "continuous_through": previous["checked_through_publication"],
        "palettes_by_sunset_row": {row: model["palettes"] for row, model in configs.items()},
        "retained_assignments": {n: assignments[n] for n in sorted(retained & assignments.keys())},
        "unqualified_uses": sorted(incoming), "fixed_incoming_pen_maps": existing,
        "fixed_map_checks_and_shading": failures, "first_strip_all_line_conflicts": conflict,
        "first_strip_only_diagnostic": {"assignments": variant, "checker": variant_checks,
                                        "quality": quality, "shared_source_variants": sorted(shared_variants),
                                        "payload_digest_by_use": digests, "distinct_tested_payloads": len(tested_payloads),
                                        "candidate_bytes_relative_to_0266_and_0270_payloads": 32 * len(tested_payloads)},
        "retained_and_sunset_checks": checks, "shared_cave_exterior_separations": len(shared),
        "adopted_cram_changes": {}, "adopted_new_encodings": 0,
    })
    print("Saved fixed-allocation conflicts at", {s: v["a_publication"] for s, v in first_uses.items()}, flush=True)

    _, ids, ga, gb = locate_usage(audit, read(REGIONS))
    grids = ({i: label(k) for k, i in ids.items()}, ga, gb)
    flame = read(APPROVED / "flame_candidate.json")
    maps = read(OUT.parent / "first_sunset_overlap" / "result.json")["fire_source_to_cram_slot"]
    series = [r for r in progression(audit.maincpu, FIRST, 0)
              if previous["checked_through_publication"][str(FIRST)] <= a_frontier(r[1]) <=
              paths[str(FIRST)]["last"]["a_publications"]]
    first_b8 = first_with_bank(audit, series, 8)
    overlap = first_with_bank(audit, series, 26)
    row_before = next(r for r in reversed(series) if r[1] < first_b8["a_scroll"][0])
    requests = (
        ("before_bank08.png", "Before first visible bank-$08 pixels", pose(audit, FIRST, row_before, first_b8["a_scroll"][1])),
        ("first_bank08.png", "First forward bank-$08 exposure", first_b8),
        ("bank08_bank1a_overlap.png", "First forward bank-$08/$1A overlap", overlap),
        ("midpoint59_partial.png", "Midpoint 59 · unresolved allocation", pose(audit, FIRST, series[-1], overlap["a_scroll"][1])),
    )
    snapshots = {filename: matched_preview(audit, grids, camera, row6, flame, maps, filename, caption,
                                           variant if filename == "first_bank08.png" else None)
                 | {"visible_bank08": exact_pixels(audit, grids, camera, 8),
                    "visible_bank1a": exact_pixels(audit, grids, camera, 26)}
                 for filename, caption, camera in requests}
    save(OUT / "preview_witnesses.json", snapshots)
    print("Matched forward preview frontiers:",
          {name: item["pose"]["a_publications"] for name, item in snapshots.items()}, flush=True)


if __name__ == "__main__":
    main()
