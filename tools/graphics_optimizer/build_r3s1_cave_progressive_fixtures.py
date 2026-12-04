#!/usr/bin/env python3
"""Build two midpoint-pair cave scopes and the corrected live-49 regression."""
from collections import Counter
import json

import numpy as np

from audit_r3s1_combined import Audit, DISPLAY_X, FIRST, WIDTH
from audit_r3s1_layer_a import atomic_write
from audit_r3s1_layer_b import progression
from build_r3s1_cave_palette_fixture import OUTPUT as OLD_FIXTURE
from extract_r3s1_tile_constraints import OUTPUT as CONSTRAINTS, REGIONS, label, read

OUTPUT = CONSTRAINTS.with_name("progressive_cave_requirements.json")
SHARED = CONSTRAINTS.with_name("shared_cave_exterior_rock_patterns.json")
PAIRS = [(48, 49), (49, 50)]


def save(path, value):
    atomic_write(path, json.dumps(value, indent=2, sort_keys=True) + "\n")


def shared_rock_patterns(corpus):
    def uses(banks, records):
        return {k: u for k, u in corpus["uses"].items()
                if u["layer"] == "A" and u["used_opaque_pens"] and u["source_palette_bank"] in banks
                and set(records).intersection(u["geography"]["source_ids"])}

    cave, exterior = uses({6, 11}, range(46, 53)), uses({7}, range(56, 62))

    def group(uses):
        by_hash = {}
        for key, usage in uses.items():
            by_hash.setdefault(usage["native_indexed_8x8_sha256"], []).append(key)
        return by_hash

    ch, eh = group(cave), group(exterior)
    codes = lambda uses: {u["arcade_tile_code"] for u in uses.values()}
    shared = [{"hash": digest, "cave_uses": ch[digest], "exterior_uses": eh[digest]}
              for digest in sorted(ch.keys() & eh.keys())]
    return {"source": CONSTRAINTS.name, "selection": {"cave_banks": [6, 11], "cave_records": [46, 52],
             "exterior_bank": 7, "exterior_records": [56, 61], "excludes_blank": True},
            "shared_arcade_tile_codes": sorted(codes(cave) & codes(exterior)),
            "shared_patterns": shared,
            "bank6_only_shared_patterns": sum(any(k.endswith("/006") for k in p["cave_uses"]) for p in shared)}


def make_tile(corpus, name, weights):
    usage = corpus["uses"][name]
    plane = usage["layer"]
    states = corpus["palette_constraints"][usage["palette_constraint"]]["states"]
    if usage["used_opaque_pens"] and set(states) != {"base_initializer"}:
        raise ValueError(f"{name}: animated or progression-dependent entry needs a trajectory fixture")
    state = states["base_initializer"]
    return {"layer": plane, "source_palette_bank": usage["source_palette_bank"],
            "indexed_pattern": usage["native_indexed_8x8_sha256"],
            "allowed_lines": [2] if plane == "B" else [2, 3],
            "source_to_fixed_destination_index": {str(p): p for p in usage["used_opaque_pens"] if plane == "B"},
            "transparent_pen": usage["transparent_pen"],
            "arcade_by_pen": state["arcade_by_pen"], "exact_cram_by_pen": state["genesis_by_pen"],
            "required_opaque_color_count": state["arcade_count"],
            "distinct_source_pen_pairs": state["distinct_source_pen_pairs"],
            "visible_pixel_weights": weights}


def pair_fixture(audit, corpus, records, reference, cave, *, interval=None, include_initial_seed=False):
    start, stop = interval if interval is not None else [(r - FIRST) * 512 + 256 for r in records]
    assert include_initial_seed or cave["source_x_half_open"][0] <= start - WIDTH // 2
    assert stop + WIDTH // 2 <= cave["source_x_half_open"][1]
    weights = Counter()
    for record in records:
        for _, _, code, attr, _ in audit.a_data[record]["backing_map_cells"]:
            weights[label(("A", code, attr & 511))] += 1
    bcols, frontiers, owners, rows = set(), set(), set(), set()
    b_descriptor_seed = audit.b_prog["first_seed_descriptor"]
    for live, ax, bx, bn, phase, _ in reference:
        # Use the unwrapped source-art coordinate at viewport center as the analysis anchor.
        if not start <= ax + DISPLAY_X + WIDTH // 2 < stop:
            continue
        an = 0 if ax <= 160 else 1 + (ax - 160) // 8  # Ordinary seed-46 unit-step recurrence (0194/0198).
        assert live == FIRST + 1 + an // 64
        a_physical = (np.arange(WIDTH) + ax + DISPLAY_X) & 511
        b_physical = (np.arange(WIDTH) + bx + DISPLAY_X) & 511
        owners.update((FIRST + audit.logical(a_physical // 8, an) // 64).tolist())
        bcols.update((16 * b_descriptor_seed + audit.logical(b_physical // 8, bn)).tolist())
        frontiers.add((live, an, bn))
        rows.add(phase)
    assert owners == set(records)
    if include_initial_seed:
        assert records == [FIRST] and all(an == bn == 0 for _, an, bn in frontiers)
        seed_start = 16 * b_descriptor_seed
        bcols.update(range(seed_start, seed_start + 64))
    descriptors = sorted({column // 16 for column in bcols})
    for column in bcols:
        descriptor, local = divmod(column, 16)
        desc = audit.b_data["descriptors"][str(descriptor)]
        assert desc["bank"] == 10
        for word in audit.b_data["strips"][str(desc["strip_address"])][local]:
            weights[label(("B", word & 0x3FFF, 10))] += 1
    tiles = {}
    for name, count in sorted(weights.items()):
        usage = corpus["uses"][name]
        histogram = corpus["patterns"][usage["native_indexed_8x8_sha256"]]["pen_histogram"]
        tile = make_tile(corpus, name, {str(p): count * histogram[p] for p in usage["used_opaque_pens"]})
        tiles[name] = tile
    return {"tiles": tiles, "protected_lines": {}, "applicable_animation_constraints": [],
            "source_records": records, "viewport_center_source_x_half_open": [start, stop],
            "reference_scope": {"live_cursors": sorted({live for live, _, _ in frontiers}),
                                "a_ring_owners": sorted(owners), "b_descriptor_seed": b_descriptor_seed,
                                "b_descriptors": descriptors, "b_logical_columns": sorted(bcols),
                                "progression_rows_for_nonresident_bank9": sorted(rows, key=lambda row: -1 if row == "base" else row),
                                "b_publications_inclusive": [min(v[2] for v in frontiers),
                                                             max(v[2] for v in frontiers)]}}


def main():
    corpus, geography = read(CONSTRAINTS), read(REGIONS)
    audit = Audit()
    reference = list(progression(audit.maincpu, FIRST))
    configurations = {f"{a}-{b}": pair_fixture(audit, corpus, [a, b], reference, geography["regions"]["cave"])
                      for a, b in PAIRS}
    original = read(OLD_FIXTURE)
    legacy = {"tiles": original["tiles"], "protected_lines": {},
              "applicable_animation_constraints": original["applicable_animation_constraints"],
              "source": OLD_FIXTURE.name, "witness": original["witness"]}
    data = {"schema": "progressive_terrain_fixture_v1", "configurations": configurations,
            "regression": legacy, "configuration_order": list(configurations),
            "terrain_lines": [2, 3], "plane_b_owner_line": 2,
            "background_normalized_reference": [v["base"]["genesis_cram"] for v in audit.b_prog["bank_colors"]["10"]],
            "scope": "Whole A backing record pairs. All rows in B columns touched by the forward source viewport "
                     "over the corresponding half-open midpoint interval, before A occlusion. The phase counter "
                     "continues on bank 9; all sampled B columns here use stable bank 10.",
            "not_qualified": "Reverse, checkpoint, VBlank publication and live switch safety are outside the prototype.",
            "future_animation": {"r3s1_mode9": {"banks": [5, 27, 28, 29], "pens": [14, 15],
                                               "authority": "r3s1_combined_tile_color_audit/palette_trajectories.json"},
                                 "r3s1_mode8": "r3s1_combined_tile_color_audit/mode8_supplement.json",
                                 "r3s1_b_progression": "r3s1_layer_b_color_audit/progression.json",
                                 "r1s1_tested_effective": "Build 0417 hardware CRAM Line 3 pens 14/15",
                                 "rule": "Preserve writer, timing, gating and retained state; equal single-phase words do not imply sharing."}}
    save(OUTPUT, data)
    save(SHARED, shared_rock_patterns(corpus))
    for name, cfg in configurations.items():
        print(name, Counter(t["layer"] for t in cfg["tiles"].values()), cfg["reference_scope"])


if __name__ == "__main__":
    main()
