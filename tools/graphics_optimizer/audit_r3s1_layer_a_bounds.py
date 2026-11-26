#!/usr/bin/env python3
"""Bound simultaneous R3-S1 Layer A terrain colors from saved arcade products."""
import argparse
from functools import lru_cache
import json

import audit_r3s1_layer_a as base
from audit_r3s1_layer_a_viewports import FIRST, LAST


def merge_power_of_two(values, span):
    """Circular OR of every starting interval with a power-of-two length."""
    offset = 1
    while offset < span:
        values = [value | values[(i + offset) & 63] for i, value in enumerate(values)]
        offset *= 2
    return values


def tile_masks(record):
    columns = [[0] * 64 for _ in range(64)]
    for x, y, code, attr, _ in record["backing_map_cells"]:
        bank = attr & 0x1FF
        columns[x][y] = sum(1 << (bank * 16 + int(index))
                            for index in record["patterns"][str(code)]["nonzero_index_pixel_counts"])
    # A 240px view can intersect 31 rows when it is not tile-aligned.
    result = []
    for column in columns:
        group16 = merge_power_of_two(column, 16)
        result.append([group16[y] | group16[(y + 15) & 63] for y in range(64)])
    return result


def origins(publications):
    """Ordinary seed path. Return inclusive tile-origin ranges (unwrapped X)."""
    if publications == 0:
        x_low, x_high = -4, 163
    else:
        # travel X = horizontal accumulator + total travel applied to subpixel
        # counter. Accumulator -4..163, subpixel 0..7, initial subpixel 8.
        x_low = 8 * publications - 12
        x_high = 8 * publications + 162
    # The vertical accumulator lies in 4..259 with 1..4px steps. Its seed is
    # 256 so the logical camera Y is -3..252. Visible top adds 8.
    return range((x_low + 16) // 8, (x_high + 16) // 8 + 1), range(0, 33)


def build_counts(saved):
    entries = {int(bank) * 16 + entry["index"]: entry
               for record in saved.values() for bank, bank_data in record["banks"].items()
               for entry in bank_data["entries"]}
    phases = {}
    for key, entry in entries.items():
        track = next((a for a in entry["animation"] if a["mode"] == 9), None)
        phases[key] = [entry] + (track["phases"] if track else [entry] * 4)

    @lru_cache(maxsize=None)
    def color_counts(mask):
        arcade = [set() for _ in range(5)]
        genesis = [set() for _ in range(5)]
        while mask:
            index = (mask & -mask).bit_length() - 1
            mask &= mask - 1
            for phase, entry in enumerate(phases[index]):
                arcade[phase].add(entry["arcade_xbgr555"])
                genesis[phase].add(entry["genesis_cram"])
        return [(len(a), len(g)) for a, g in zip(arcade, genesis)]

    return color_counts


def record_bounds(record, maps, counts):
    normal = [[0, 0] for _ in range(5)]
    fallback = [[0, 0] for _ in range(5)]
    states = [(FIRST, FIRST, 64, 0)] if record == FIRST else [
        (record - 1, record, step, (record - FIRST - 1) * 64 + step)
        for step in range(64)
    ]
    # Include the just-completed page before a following record's first strip.
    if record != FIRST:
        states.append((record, record, 64, (record - FIRST) * 64))
    # A checkpoint may seed the whole record before activity resumes.
    fallback_masks = set()
    ordinary_masks = set()
    for old, new, frontier, n in states:
        ring = maps[new][:frontier] + maps[old][frontier:]
        valid_x, valid_y = origins(n)
        for y in range(64):
            columns = [column[y] for column in ring]
            span32 = merge_power_of_two(columns, 32)
            # Wide end clips are conservatively replaced by whole tiles.
            windows = [span32[x] | span32[(x + 9) & 63] for x in range(64)]
            fallback_masks.update(windows)
            if y in valid_y:
                ordinary_masks.update(windows[x & 63] for x in valid_x)

    def finish(result, masks):
        for mask in masks:
            for phase, pair in enumerate(counts(mask)):
                for channel in range(2):
                    result[phase][channel] = max(result[phase][channel], pair[channel])
        return [{"state": "base" if i == 0 else f"mode9_phase_{i - 1}_or_retained",
                 "arcade": pair[0], "genesis": pair[1]} for i, pair in enumerate(result)]

    return {
        "schema": "layer_a_simultaneous_upper_bound_v1",
        "status": "terrain_with_record_residency",
        "full_tile_window": [41, 31],
        "ordinary_46_seed_camera_envelope": {
            "x_initial": [-4, 163], "x_min_per_publication": "8*N-12",
            "x_max_per_publication": "8*N+162", "y": [-3, 252],
            "upper_bound_by_palette_state": finish(normal, ordinary_masks),
        },
        "all_camera_origins_upper_bound_by_palette_state": finish(fallback, fallback_masks),
        "overestimate": ["whole edge tiles", "independent axes", "all strip frontiers",
                         "all four global phase alternatives", "ignores foreground occlusion"],
        "scripted_tiles_included": False,
    }


def scripted_inventory():
    return {
        "status": "no_additions_identified_in_audited_r3_script_routes",
        "tile_codes": [], "palette_banks": [], "palette_indexes": [],
        "root_arcade_pc": "0x04AE62",
        "evidence": [
            {"pcs": ["0x041180", "0x040BAA", "0x040E74", "0x04415A"],
             "sink": "record fields and collision-marker reads"},
            {"pcs": ["0x04B106", "0x04B14E", "0x0461B4", "0x045418"],
             "sink": "actor fields and WRAM marker pointers 0x10FB70/0x10F302"},
            {"pcs": ["0x04B06C", "0x043F52", "0x0447F0", "0x0448B2"],
             "sink": "actor-slot activation and state changes"},
            {"pcs": ["0x04B160", "0x041BEE", "0x040EDE", "0x0513A8"],
             "sink": "light registration, object-state animation and player contact"},
            {"pcs": ["0x041DAE", "0x045DFA", "0x03D054"],
             "sink": "object display path, outside Layer A name RAM"},
        ],
        "limitation": "Static audit of selected R3-S1 script paths. No claim about unrelated "
                      "frontend, boss, or transition writers or unclassified indirect paths.",
    }


def verify_saved_witnesses(record):
    bound = record["simultaneous_layer_a_bounds"]
    fallback = bound["all_camera_origins_upper_bound_by_palette_state"]
    ordinary = bound["ordinary_46_seed_camera_envelope"]["upper_bound_by_palette_state"]
    for key in ("arcade", "genesis"):
        assert all(a[key] <= b[key] for a, b in zip(ordinary, fallback))
    for sample in record.get("live_layer_a", {}).get("samples", []):
        observed = [sample["base_color_counts"]] + sample["mode9_phase_or_retained_counts"]
        for measured, limit in zip(observed, fallback):
            assert all(measured[key] <= limit[key] for key in ("arcade", "genesis"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", nargs="*", type=int)
    args = parser.parse_args()
    saved = {i: json.loads((base.OUT / f"record_{i}.json").read_text())
             for i in range(FIRST, LAST + 1)}
    if any(i not in saved for i in args.records):
        parser.error("records must be in 46–61")
    maps = {i: tile_masks(record) for i, record in saved.items()}
    counts = build_counts(saved)
    for i in args.records or saved:
        prior = saved[i]
        prior["simultaneous_layer_a_bounds"] = record_bounds(i, maps, counts)
        prior["additional_scripted_tiles"] = scripted_inventory()
        verify_saved_witnesses(prior)
        base.atomic_write(base.OUT / f"record_{i}.json",
                          json.dumps(prior, separators=(",", ":")) + "\n")
        bound = prior["simultaneous_layer_a_bounds"]["all_camera_origins_upper_bound_by_palette_state"]
        print(f"{i}: conservative Genesis terrain upper bound {max(x['genesis'] for x in bound)}",
              flush=True)
        base.atomic_write(base.OUT / "swatches.html", base.html_report(list(saved.values())))


if __name__ == "__main__":
    main()
