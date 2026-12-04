#!/usr/bin/env python3
"""Extract R3-S1 terrain color constraints from the saved arcade audits."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations
import json

import numpy as np

from audit_r3s1_combined import Audit, DISPLAY_X, DISPLAY_Y, FIRST, HEIGHT, WIDTH, OUT as COMBINED
from audit_r3s1_layer_a import atomic_write
from audit_r3s1_layer_b import OUT as LAYER_B
from audit_r3s1_regions import OUTPUT as REGIONS

OUTPUT = REGIONS.with_name("tile_color_constraints.json")
WATERFALL_BANKS = {5, 27, 28, 29}
# The contiguous PC080SN pattern block used by the bank-22 pit placements.
# Bank 22 also uses blank $0020, which has no opaque fire art.
FIRE_CODES = set(range(2362, 2378))


def read(path):
    return json.loads(path.read_text())


def label(usage):
    layer, code, bank = usage
    return f"{layer}/{code:04X}/{bank:03X}"


def locate_usage(audit, regions):
    placements = defaultdict(lambda: defaultdict(set))
    grid_a, grid_b, ids = {}, {}, {}

    def save(layer, code, attr, source, x, y, offset):
        usage = layer, code, attr & 511
        if usage not in ids:
            ids[usage] = len(ids)
        placement = placements[usage]
        placement["source_ids"].add(int(source))
        placement["flips"].add(attr >> 14)
        if not placement["examples"]:
            placement["examples"].add((int(source), x, y, offset))
        return ids[usage]

    for record, data in sorted(audit.a_data.items()):
        grid = np.empty((64, 64), np.int32)
        for x, y, code, attr, address in data["backing_map_cells"]:
            world_x = (record - FIRST) * 512 + x * 8
            usage = "A", code, attr & 511
            grid[y, x] = save("A", code, attr, record, x, y, address)
            for name, region in regions["regions"].items():
                left, right = region["source_x_half_open"]
                if left < world_x + 8 and world_x < right:
                    placements[usage]["source_regions"].add(name)
            for name, edge in regions["transitions"].items():
                left, right = edge["contiguous_viewport_x_left_envelope_inclusive"]
                if left < world_x + 8 and world_x <= right + WIDTH - 1:
                    placements[usage]["source_transition_candidate"].add(name)
            assert data["patterns"][str(code)]["region_offset"] == code * 32
        grid_a[record] = grid
    for source, desc in audit.b_data["descriptors"].items():
        for x, column in enumerate(audit.b_data["strips"][str(desc["strip_address"])]):
            grid_b[int(source) * 16 + x] = np.array([
                save("B", word & 0x3fff, desc["attr"], source, x, y,
                     desc["strip_address"] + y * 32 + 2 * x)
                for y, word in enumerate(column)
            ])
    return placements, ids, grid_a, grid_b


def observed_visibility(audit, regions, grid_a, grid_b):
    # Join saved representative poses once per geometry and group membership.
    # Pens decide opacity. Usage-ID grids independently retain source identities.
    geometries = defaultdict(set)
    for record, rows in regions["viewport_membership"].items():
        baseline = read(COMBINED / f"record_{record}.json")
        mode8_path = COMBINED / f"mode8_record_{record}.json"
        mode8 = read(mode8_path) if mode8_path.exists() else {}
        for pointer, row in rows.items():
            fields = pointer.split("/")
            if fields[0] == "mode8":
                pose = mode8[fields[1]][int(fields[2])]["pose"]
            elif fields[0] == "cases":
                pose = baseline["cases"][int(fields[1])]["first_pose"]
            else:
                pose = baseline[fields[0]][fields[1]]["pose"]
            geometry = (pose["seed_cursor"], pose["a_publications"], *pose["a_scroll"],
                        pose["b_seed_descriptor"], pose["b_publications"], *pose["b_scroll"])
            geometries[geometry].add((pose["live_cursor"], tuple(row["membership"]),
                                      bool(pose["b_pixels"])))

    seen = defaultdict(lambda: defaultdict(set))
    cols = np.arange(WIDTH)
    rows = np.arange(HEIGHT)
    a_pixels = {record: cells.reshape(512, 64, 8) for record, cells in audit.a_maps.items()}
    for (seed, an, ax, ay, desc, bn, bx, by), contexts in geometries.items():
        xs, ys = (cols + ax + DISPLAY_X) & 511, (rows + ay + DISPLAY_Y) & 511
        logical_a = audit.logical(xs // 8, an)
        owner, local = np.divmod(logical_a, 64)
        opaque = np.empty((HEIGHT, WIDTH), bool)
        a_ids = np.empty((HEIGHT, WIDTH), np.int32)
        for page in np.unique(owner):
            use = owner == page
            record = seed + page
            opaque[:, use] = a_pixels[record][ys[:, None], local[use], xs[use] & 7] != 0
            a_ids[:, use] = grid_a[record][ys[:, None] // 8, local[use]]
        a_set = np.unique(a_ids[opaque])
        exposed = bool(np.any(~opaque))
        assert all(b_visible == exposed for _, _, b_visible in contexts)
        if exposed:
            xs, ys = (cols + bx + DISPLAY_X) & 511, (rows + by + DISPLAY_Y) & 511
            source = 16 * desc + audit.logical(xs // 8, bn)
            b_ids = np.column_stack([grid_b[column][ys // 8] for column in source])
            active = np.concatenate((a_set, np.unique(b_ids[~opaque])))
        else:
            active = a_set
        for usage_id in active.tolist():
            for cursor, memberships, _ in contexts:
                seen[usage_id]["saved_witness_groups"].update(memberships)
                seen[usage_id]["saved_witness_live_cursors"].add(cursor)
    return seen, len(geometries)


def palette_states(audit, mode8, layer, bank, pens):
    base_values = {i: audit.colors[bank * 16 + i] for i in pens}
    states = {"base_initializer": base_values}
    if layer == "B" and bank == 9:
        for row in range(8):
            states[f"bank9_row_{row}"] = {i: audit.b_colors[bank * 16 + i]["progression_rows"][row] for i in pens}
    if layer == "A" and bank == mode8["bank"]:
        for row, payload in enumerate(mode8["mode8_rows"]):
            states[f"mode8_written_or_retained_{row}"] = {i: payload["entries"][i] for i in pens}
    if layer == "A" and bank in WATERFALL_BANKS:
        for row in range(4):
            states[f"mode9_written_or_retained_{row}"] = {
                i: audit.color(bank * 16 + i, row, "base") for i in pens}
    return states


def state_constraint(values):
    buckets = defaultdict(set)
    arcade = {i: v["arcade_xbgr555"] for i, v in values.items()}
    genesis = {i: v["genesis_cram"] for i, v in values.items()}
    for i, color in genesis.items():
        buckets[color].add(arcade[i])
    pairs = [[i, j] for i, j in combinations(values, 2) if arcade[i] != arcade[j]]
    return {"arcade_by_pen": arcade, "genesis_by_pen": genesis,
            "arcade_count": len(set(arcade.values())), "genesis_count": len(buckets),
            "opaque_black_arcade_pens": [i for i, word in arcade.items() if word == "0x0000"],
            "opaque_black_genesis_pens": [i for i, word in genesis.items() if word == "0x0000"],
            "distinct_source_pen_pairs": pairs,
            "quantization_collisions": {word: sorted(colors) for word, colors in sorted(buckets.items())
                                       if len(colors) > 1}}


def extract():
    audit = Audit()
    regions, mode8 = read(REGIONS), read(COMBINED / "mode8_supplement.json")
    placements, ids, grid_a, grid_b = locate_usage(audit, regions)
    seen, geometries = observed_visibility(audit, regions, grid_a, grid_b)
    patterns, uses, palette_groups = {}, {}, {}
    native = set()
    stats = defaultdict(Counter)
    b_regions = {source: set() for source in audit.b_data["descriptors"]}
    for r in audit.a_data:
        groups = {name for name, group in (regions["regions"] | regions["transitions"]).items()
                  if str(r) in group["broad_source_bound"]["genesis_terrain_bound_by_combined_record_label"]}
        for source in read(LAYER_B / f"record_{r}.json")["resident_descriptor_union"]:
            b_regions[str(source)].update(groups)
    for usage, placement in sorted(placements.items()):
        layer, code, bank = usage
        raw = audit.pixels[code * 32:code * 32 + 32].tobytes()
        digest = sha256(raw).hexdigest()
        histogram = np.bincount(audit.patterns[code].reshape(-1), minlength=16)
        pattern = patterns.setdefault(digest, {"arcade_tile_codes": set(), "pen_histogram": histogram.tolist()})
        pattern["arcade_tile_codes"].add(code)
        for source in placement["source_ids"]:
            if layer == "A":
                evidence = audit.a_data[source]["patterns"][str(code)]
                expected = {str(i): int(n) for i, n in enumerate(histogram) if i and n}
                assert evidence["sha256"] == digest and evidence["nonzero_index_pixel_counts"] == expected
            else:
                evidence = audit.b_data["patterns"][str(code)]
                expected = {str(i): int(n) for i, n in enumerate(histogram) if n}
                assert evidence["index_pixel_counts"] == expected
        pens = tuple(i for i, n in enumerate(histogram) if n and (layer == "B" or i))
        palette_key = f"{layer}/{bank:03X}/" + "".join(f"{i:X}" for i in pens)
        if palette_key not in palette_groups:
            states = palette_states(audit, mode8, layer, bank, pens)
            state_rows = {name: state_constraint(values) for name, values in states.items()}
            pairs = {tuple(pair) for row in state_rows.values() for pair in row["distinct_source_pen_pairs"]}
            palette_groups[palette_key] = {
                "entry_keys": [bank * 16 + i for i in pens],
                "states": state_rows,
                "forbidden_pen_pairs_if_one_mapping_is_retained_across_all_states": sorted(pairs),
            }
        state_rows = palette_groups[palette_key]["states"]
        base = state_rows["base_initializer"]
        fire = layer == "A" and bank == 22 and code in FIRE_CODES
        waterfall = layer == "A" and bank in WATERFALL_BANKS and any(
            r in (51, 52) for r in placement["source_ids"])
        animated_pens = [i for i in pens if i in (14, 15)] if layer == "A" and bank in WATERFALL_BANKS else []
        if layer == "B":
            placement["conservative_descriptor_groups"].update(
                set().union(*(b_regions[str(source)] for source in placement["source_ids"])))
        placement.update(seen[ids[usage]])
        uses[label(usage)] = {
            "layer": layer, "arcade_tile_code": code, "pc080sn_rom_byte_offset": code * 32,
            "native_indexed_8x8_sha256": digest, "source_palette_bank": bank,
            "palette_constraint": palette_key, "used_opaque_pens": pens,
            "transparent_pen": 0 if layer == "A" and histogram[0] else None,
            "transparent_pixel_count": int(histogram[0]) if layer == "A" else 0,
            "requires_opaque_native_nonzero_index_for_arcade_pen0": layer == "B" and 0 in pens,
            "geography": {key: sorted(values) for key, values in sorted(placement.items())},
            "fire_exception_eligible": fire,
            "waterfall_related_backing_use": waterfall,
            "mode9_written_pens": animated_pens,
        }
        native.add((layer, digest, bank))
        for prefix in ("all", layer):
            stats[prefix + "_arcade_base_counts"][base["arcade_count"]] += 1
            stats[prefix + "_genesis_base_counts"][base["genesis_count"]] += 1
        if pens:
            stats["qualified_uses"]["with_opaque_pixels"] += 1
        if seen[ids[usage]]:
            stats["qualified_uses"]["visible_in_saved_viewports"] += 1
        for phase, row in state_rows.items():
            if phase == "base_initializer":
                continue
            stats[phase + "_arcade_counts"][row["arcade_count"]] += 1
            stats[phase + "_genesis_counts"][row["genesis_count"]] += 1
            if row["quantization_collisions"]:
                stats[phase + "_collision_uses"]["with_collision"] += 1
        if fire:
            stats["qualified_uses"]["fire"] += 1
        if animated_pens and waterfall:
            stats["qualified_uses"]["waterfall_with_mode9_pens"] += 1
        if any(row["quantization_collisions"] for row in state_rows.values()):
            stats["qualified_uses"]["any_state_quantization_collision"] += 1
        if base["quantization_collisions"]:
            stats["qualified_uses"]["base_quantization_collision"] += 1
    for pattern in patterns.values():
        pattern["arcade_tile_codes"] = sorted(pattern["arcade_tile_codes"])
    return {
        "schema": "arcade_color_audit_v1", "extension": "r3s1_tile_palette_constraints_v1",
        "round": 3, "subround": 1, "backing_records": sorted(audit.a_data),
        "source": {"maincpu_sha256": audit.a_data[FIRST]["maincpu_sha256"],
                   "pc080sn_sha256": audit.a_data[FIRST]["pc080sn_sha256"],
                   "regional_geography": REGIONS.name,
                   "palette_sources": ["r3s1_combined_tile_color_audit/palette_trajectories.json",
                                       "r3s1_combined_tile_color_audit/mode8_supplement.json",
                                       "r3s1_layer_b_color_audit/progression.json"]},
        "rules": {
            "one_line_per_native_tile": True,
            "opaque_arcade_distinct_count_is_ordinary_floor": True,
            "quantized_collisions_may_need_distinct_assigned_words": True,
            "fire_exception_target_opaque_colors": 4,
            "target_terrain_pool": [2, 3],
            "existing_layer_b_line2_ownership": "protected; no reassignment or release implied",
            "layer_b_bank9_progression": "Triggered by stream progression. Rows 0–7 are actual writes; "
                                         "the initializer is separately recorded. Bank 10 retains base.",
            "layer_a_mode9": "Banks 5, 27, 28, 29 pens 14/15. Four phases with last-write retention. "
                             "An affected reused palette entry follows that track even outside waterfall art.",
            "r1s1_waterfall": {
                "scope": "External compatibility requirement from the prompt. No R1-S1 uses or allocations in this corpus.",
                "requested_line": 2,
                "preserve_animated_indices": True,
                "observed_source_qualification": "palette_hooks.s .L59_water writes staged Line 3 pens 14/15. "
                                                 "The live R1-S1 mapping is outside this extraction.",
            },
            "layer_a_mode8": "Conditional sparse bank-22 writer. Resolved rows include retained words. "
                             "The mode-8 supplement defines gates, clock and actual write masks.",
            "opaque_black": "An opaque pen yielding black needs a nonzero Genesis tile index. A pen 0 is transparent.",
            "visibility_scope": "Observed per tile by opaque source pixels after foreground occlusion in saved representative poses. "
                                "Source records, A backing geography and B descriptor bounds provide conservative scope.",
            "new_scripted_terrain": "No additional reachable R3-S1 Layer A tile uses in completed writer inventory.",
        },
        "statistics": {"unique_physical_patterns": len(patterns), "source_palette_qualified_usages": len(uses),
                       "native_layer_pattern_bank_usages": len(native),
                       "source_usage_flip_variants": sum(len(p["flips"]) for p in placements.values()),
                       "joined_saved_geometry_count": geometries, "distributions": dict(stats)},
        "patterns": patterns, "uses": uses, "palette_constraints": palette_groups,
    }


if __name__ == "__main__":
    result = extract()
    atomic_write(OUTPUT, json.dumps(result, separators=(",", ":"), sort_keys=True) + "\n")
    print(json.dumps(result["statistics"], indent=2))
