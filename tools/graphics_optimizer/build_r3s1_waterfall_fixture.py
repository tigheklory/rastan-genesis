#!/usr/bin/env python3
"""Build the representative R3-S1 mode-9 trajectory fixture."""
from collections import Counter

import numpy as np

from audit_r3s1_combined import Audit, OUT as COMBINED
from build_r3s1_cave_palette_fixture import crop
from build_r3s1_cave_progressive_fixtures import save
from extend_initial_cave_palette import REQUIREMENTS as BASE_REQUIREMENTS, RESULT as BASE_RESULT
from extract_r3s1_tile_constraints import OUTPUT as CONSTRAINTS, REGIONS, label, locate_usage, read

OUTPUT = CONSTRAINTS.with_name("waterfall_trajectory_fixture.json")
RESULT = CONSTRAINTS.with_name("waterfall_trajectory_result.json")
SELECTED = ("A/0289/01B", "A/0270/01D")
CASE = 111
DOMAIN = "r3s1-mode9"


def color_values(record):
    return {name: record[name] for name in ("arcade_xbgr555", "genesis_cram", "rom_address")}


def fixture():
    audit = Audit()
    corpus = read(CONSTRAINTS)
    prior = read(BASE_RESULT)
    baseline = prior["configurations"]["49-50"]
    prior_tiles = read(BASE_REQUIREMENTS)["configurations"]["49-50"]["tiles"]
    case = read(COMBINED / "record_52.json")["cases"][CASE]
    pose = case["first_pose"]
    seed, publication = pose["seed_cursor"], pose["a_publications"]
    assert seed == 46 and case["mode9"] != "base"
    _, ids, grid_a, _ = locate_usage(audit, read(REGIONS))
    inverse = {v: label(k) for k, v in ids.items()}
    pixels, xs, ys = crop(audit.a_ring(seed, publication), pose["a_scroll"])
    owners, local = np.divmod(audit.logical(xs // 8, publication), 64)
    cells = np.column_stack([grid_a[seed + owner][ys // 8, col] for owner, col in zip(owners, local)])
    assert np.unique(pixels[pixels != 0]).tolist() == case["a"]
    visible = Counter(inverse[k] for k in cells[pixels != 0].tolist())
    assert set(SELECTED) <= visible.keys()

    retained = {name: ass for name, ass in baseline["assignments"].items()
                if name in visible and prior_tiles[name]["layer"] == "A"}
    locked = {"2": dict(enumerate(baseline["palettes"]["2"])), "3": {}}
    for ass in retained.values():
        for i in ass["pen_to_index"].values():
            locked[str(ass["line"])][i] = baseline["palettes"][str(ass["line"])][i]
    tracks, consumers, tiles = {}, {}, {}
    domains = {}
    palette = read(COMBINED / "palette_trajectories.json")["a_base_and_animation"]
    for name in SELECTED:
        use = corpus["uses"][name]
        base = corpus["palette_constraints"][use["palette_constraint"]]["states"]["base_initializer"]
        bank = use["source_palette_bank"]
        tiles[name] = {"layer": "A", "allowed_lines": [2, 3],
                       "indexed_pattern": use["native_indexed_8x8_sha256"],
                       "source_to_fixed_destination_index": {}, "transparent_pen": use["transparent_pen"],
                       "arcade_by_pen": base["arcade_by_pen"], "exact_cram_by_pen": base["genesis_by_pen"],
                       "required_opaque_color_count": base["arcade_count"],
                       "distinct_source_pen_pairs": base["distinct_source_pen_pairs"]}
        consumers[name] = {}
        for pen in use["mode9_written_pens"]:
            source_key = str(16 * bank + pen)
            entry = palette[source_key]
            track, = [m for m in entry["animation"] if m["mode"] == 9]
            # Mode 9 supplies actual values for all four writes at these pens.
            assert all(row["action"] == "write" for row in track["phases"])
            tracks[source_key] = {"domain": DOMAIN, "bank": bank, "pen": pen,
                                  "initial": color_values(entry),
                                  "phases": [{"action": "write", **color_values(row)} for row in track["phases"]]}
            domain = {"writer_arcade_pc": track["writer_arcade_pc"], "phase_ticks": track["phase_ticks"],
                      "phase_order": list(range(4)), "activation": track["gate"],
                      "dispatcher_gate": "R3 and A5+$10B8 >= 160; cursor 51 arm also requires clear A5+$0260 latch",
                      "stop_action": track["disable_action"], "reset_source": "arcade Round-3 initializer"}
            assert domain["stop_action"] == "retain_last_written_color"
            assert domains.setdefault(DOMAIN, domain) == domain
            consumers[name][str(pen)] = source_key

    older_uses_by_slot = {line: {i: [] for i in (14, 15)} for line in ("2", "3")}
    for name, cfg in prior["configurations"].items():
        for tile, ass in cfg["assignments"].items():
            line = str(ass["line"])
            for i in set(ass["pen_to_index"].values()).intersection((14, 15)):
                older_uses_by_slot[line][i].append([name, tile])
    assert all(older_uses_by_slot[line][i] for line in ("2", "3") for i in (14, 15))
    return {
        "schema": "terrain_trajectory_fixture_v1",
        "witness": {"reference": f"{COMBINED.name}/record_52.json#/cases/{CASE}", "pose": pose,
                    "selected_visible_pixels": {name: visible[name] for name in SELECTED},
                    "excluded_new_visible_source_uses": len(visible.keys() - set(retained) - set(SELECTED))},
        "baseline_palettes": baseline["palettes"],
        "background_scope": "Preserve the complete 0228 L2 row including its L2:14 black.",
        "protected_lines": locked,
        "tiles": tiles | {name: prior_tiles[name] for name in retained},
        "retained_tile_assignments": retained,
        "shared_pattern_pens_to_keep_separate": read(BASE_REQUIREMENTS)["shared_pattern_pens_to_keep_separate"],
        "trajectory_consumers": consumers, "trajectories": tracks,
        "animation_domains": domains,
        "animation_value_policy": "exact_normalized_source",
        "prior_slot_consumers": older_uses_by_slot,
        "limits": "Representative pose subset. This does not establish a geographical release or full waterfall packing.",
    }


if __name__ == "__main__":
    save(OUTPUT, fixture())
    print(OUTPUT.name)
