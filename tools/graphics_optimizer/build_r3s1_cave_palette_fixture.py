#!/usr/bin/env python3
"""Recover palette-qualified tiles from the saved R3-S1 live-49 cave witness."""
from collections import Counter
import json

import numpy as np

from audit_r3s1_combined import Audit, DISPLAY_X, DISPLAY_Y, HEIGHT, WIDTH, OUT as COMBINED
from audit_r3s1_layer_a import atomic_write
from extract_r3s1_tile_constraints import OUTPUT as CONSTRAINTS, REGIONS, label, locate_usage, read

OUTPUT = CONSTRAINTS.with_name("cave_palette_fixture.json")
RECORD = 49
POINTER = "sample_peaks/genesis_combined"


def crop(ring, scroll):
    x = (np.arange(WIDTH) + scroll[0] + DISPLAY_X) & 511
    y = (np.arange(HEIGHT) + scroll[1] + DISPLAY_Y) & 511
    return ring[np.ix_(y, x)], x, y


def fixture():
    audit = Audit()
    regions = read(REGIONS)
    corpus = read(CONSTRAINTS)
    ref = COMBINED / f"record_{RECORD}.json"
    witness = read(ref)["sample_peaks"]["genesis_combined"]
    regional = regions["viewport_membership"][str(RECORD)][POINTER]
    pose = witness["pose"]
    assert regional["membership"] == ["cave"] and pose["live_cursor"] < 51
    assert regional["state"] == ["base", pose["b_phase"], None]
    _, ids, grid_a, grid_b = locate_usage(audit, regions)
    by_id = {v: k for k, v in ids.items()}
    seed, an, bn, desc = (pose[k] for k in ("seed_cursor", "a_publications",
                                           "b_publications", "b_seed_descriptor"))
    a, ax, ay = crop(audit.a_ring(seed, an), pose["a_scroll"])
    b, bx, by = crop(audit.b_ring(desc, bn), pose["b_scroll"])
    a_opaque = a != 0
    assert np.count_nonzero(~a_opaque) == pose["b_pixels"]
    assert np.unique(a[a_opaque]).tolist() == witness["a_entries"]
    assert np.unique(b[~a_opaque]).tolist() == witness["b_entries"]
    assert np.all(b >> 4 == 10), "Fixture has a single protected B source bank"
    owner, col = np.divmod(audit.logical(ax // 8, an), 64)
    a_ids = np.column_stack([grid_a[seed + page][ay // 8, local] for page, local in zip(owner, col)])
    b_ids = np.column_stack([grid_b[column][by // 8] for column in 16 * desc + audit.logical(bx // 8, bn)])

    tiles = {}
    for plane, id_grid, palette_grid, mask in (("A", a_ids, a, a_opaque), ("B", b_ids, b, ~a_opaque)):
        observations = Counter(zip(id_grid[mask].tolist(), (palette_grid[mask] % 16).tolist()))
        for usage_id in np.unique(id_grid[mask]):
            usage = by_id[usage_id]
            name = label(usage)
            use = corpus["uses"][name]
            assert usage[0] == plane and not use["mode9_written_pens"] and not use["fire_exception_eligible"]
            states = corpus["palette_constraints"][use["palette_constraint"]]["states"]
            assert list(states) == ["base_initializer"], (name, "Unexpected animated source pens")
            state = states["base_initializer"]
            bins = {pen: observations[usage_id, pen] for pen in use["used_opaque_pens"]}
            tiles[name] = {
                "layer": plane, "source_palette_bank": usage[2], "indexed_pattern": use["native_indexed_8x8_sha256"],
                "allowed_lines": [2] if plane == "B" else [2, 3],
                "source_to_fixed_destination_index": {pen: pen for pen in use["used_opaque_pens"]}
                if plane == "B" else {},
                "transparent_pen": use["transparent_pen"],
                "arcade_by_pen": state["arcade_by_pen"],
                "exact_cram_by_pen": state["genesis_by_pen"],
                "required_opaque_color_count": state["arcade_count"],
                "distinct_source_pen_pairs": state["distinct_source_pen_pairs"],
                "visible_pixel_weights": bins,
            }
    protected = {p["index"]: p["base"]["genesis_cram"] for p in audit.b_prog["bank_colors"]["10"]}
    assert len(protected) == 16
    return {
        "schema": "terrain_palette_fixture_v1",
        "witness": {"source": f"{ref.parent.name}/{ref.name}#/{POINTER}", "pose": pose,
                    "geography": regional["membership"], "state": regional["state"],
                    "visible_original_and_quantized_color_counts": [
                        len(witness["colors"][encoding]["combined"])
                        for encoding in ("arcade", "genesis")]},
        "constraints_source": CONSTRAINTS.name,
        "viewport": [WIDTH, HEIGHT],
        "tiles": tiles,
        "protected_lines": {2: protected},
        "protected_owner": "Layer B with its source bank-10 normalized row and identity pen indices. "
                           "This is the arcade-authoritative offline fixture row, not a Build 0583 CRAM capture. "
                           "A can reference unchanged matching words on L2. It cannot write any L2 slot.",
        "tile_scope": "At least one opaque pixel visible at this pose. Reindexing must preserve every full-tile "
                      "opaque pen even if hidden or clipped in this particular view.",
        "applicable_animation_constraints": [],
    }


if __name__ == "__main__":
    data = fixture()
    atomic_write(OUTPUT, json.dumps(data, indent=2, sort_keys=True) + "\n")
    print(f"{OUTPUT.name}: {Counter(t['layer'] for t in data['tiles'].values())}")
