#!/usr/bin/env python3
"""Scope midpoint 50–51 and test its shared-pattern trajectory constraint."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product

import numpy as np

from audit_r3s1_combined import Audit, DISPLAY_X, FIRST, OUT as COMBINED, WIDTH
from audit_r3s1_layer_b import progression
from build_r3s1_cave_palette_fixture import crop
from build_r3s1_cave_progressive_fixtures import save
from build_r3s1_waterfall_fixture import DOMAIN, OUTPUT as REPRESENTATIVE, color_values
from check_terrain_palette import check_pattern_line_conflict, check_progressive, trajectory_signature
from extend_initial_cave_palette import REQUIREMENTS as PREVIOUS, RESULT as PREVIOUS_RESULT
from extract_r3s1_tile_constraints import OUTPUT as CONSTRAINTS, REGIONS, label, locate_usage, read

REQUIREMENTS = REGIONS.with_name("first_waterfall_50_51_requirements.json")
RESULT = REGIONS.with_name("first_waterfall_50_51_result.json")
LEFT, RIGHT = 2304, 2816
PATTERN = 0x0318
BANKS = (5, 27, 28, 29)


def layer_a_column_owners(audit, x, publication):
    physical = (np.arange(WIDTH) + x + DISPLAY_X) & 511
    return np.divmod(audit.logical(physical // 8, publication), 64)


def terrain_scope(audit):
    by_record = defaultdict(set)
    active_columns = defaultdict(set)
    b_columns, b_publications, observed_b_rows = set(), set(), set()
    b_seed = audit.b_prog["first_seed_descriptor"]
    progression_inputs = []
    for live, ax, bx, bn, row, _ in progression(audit.maincpu, FIRST):
        if not LEFT <= ax + DISPLAY_X + WIDTH // 2 < RIGHT:
            continue
        an = 1 + (ax - 160) // 8
        assert live == FIRST + 1 + an // 64
        pages, columns = layer_a_column_owners(audit, ax, an)
        for page, x in set(zip(pages.tolist(), columns.tolist())):
            record = FIRST + page
            by_record[record].add(x)
            # Cursor 51 / group 9 is the proven first arm (0194). Publish
            # entries independently of the specific subsequent phase tick.
            if live == 51 and an % 64 >= 36:
                active_columns[record].add(x)
        b_physical = (np.arange(WIDTH) + bx + DISPLAY_X) & 511
        b_columns.update((16 * b_seed + audit.logical(b_physical // 8, bn)).tolist())
        b_publications.add(bn)
        observed_b_rows.add(row)
        progression_inputs.append([live, ax, bx, an, bn, row])
    return by_record, active_columns, b_columns, {
        "viewport_center_half_open": [LEFT, RIGHT],
        "layer_a_columns_by_owner": {r: sorted(v) for r, v in sorted(by_record.items())},
        "layer_a_active_mode9_columns_by_owner": {r: sorted(v) for r, v in sorted(active_columns.items())},
        "b_seed_descriptor": b_seed, "b_descriptors": sorted({c // 16 for c in b_columns}),
        "b_logical_columns": sorted(b_columns),
        "b_publications_inclusive": [min(b_publications), max(b_publications)],
        "bank9_writer_rows_while_bank10_resident": sorted(observed_b_rows),
        "first_reference": progression_inputs[0], "last_reference": progression_inputs[-1],
        "reference_tuple_fields": ["live_cursor", "a_x", "b_x", "a_publications", "b_publications", "bank9_row"],
        "envelope": "Ordinary forward horizontal reference. Include all rows for its actual ring columns "
                    "prior to clipping and occlusion. Independent Y witness is inside the 0194 envelope. "
                    "No reversal, checkpoint or live switch safety assertion.",
    }


def use_inventory(audit, by_record, active, b_columns):
    keys = Counter()
    active_names = set()
    sources = defaultdict(set)
    for record, columns in by_record.items():
        for x, _, code, attr, _ in audit.a_data[record]["backing_map_cells"]:
            if x not in columns:
                continue
            key = label(("A", code, attr & 511))
            keys[key] += 1
            sources[key].add(record)
            if x in active[record]:
                active_names.add(key)
    for column in b_columns:
        descriptor, cell_column = divmod(column, 16)
        desc = audit.b_data["descriptors"][str(descriptor)]
        assert desc["bank"] == 10
        for word in audit.b_data["strips"][str(desc["strip_address"])][cell_column]:
            key = label(("B", word & 0x3fff, 10))
            keys[key] += 1
            sources[key].add(descriptor)
    return keys, active_names, sources


def tracks_for_tiles(corpus, counts, active_names, sources):
    palette = read(COMBINED / "palette_trajectories.json")["a_base_and_animation"]
    tiles, consumers, tracks = {}, {}, {}
    for key, count in sorted(counts.items()):
        use = corpus["uses"][key]
        state = corpus["palette_constraints"][use["palette_constraint"]]["states"]["base_initializer"]
        bank = use["source_palette_bank"]
        histogram = corpus["patterns"][use["native_indexed_8x8_sha256"]]["pen_histogram"]
        tiles[key] = {
            "layer": use["layer"], "source_palette_bank": bank, "indexed_pattern": use["native_indexed_8x8_sha256"],
            "allowed_lines": [2] if use["layer"] == "B" else [2, 3],
            "source_to_fixed_destination_index": {str(p): p for p in use["used_opaque_pens"] if use["layer"] == "B"},
            "transparent_pen": use["transparent_pen"], "arcade_by_pen": state["arcade_by_pen"],
            "exact_cram_by_pen": state["genesis_by_pen"], "required_opaque_color_count": state["arcade_count"],
            "distinct_source_pen_pairs": state["distinct_source_pen_pairs"],
            "source_placements": sorted(sources[key]),
            "placement_pixel_weights": {str(p): count * histogram[p] for p in use["used_opaque_pens"]},
        }
        for pen in use["mode9_written_pens"]:
            source_id = str(16 * bank + pen)
            entry = palette[source_id]
            track, = [row for row in entry["animation"] if row["mode"] == 9]
            assert all(row["action"] == "write" for row in track["phases"])
            tracks[source_id] = {"domain": DOMAIN, "bank": bank, "pen": pen, "initial": color_values(entry),
                                 "phases": [{"action": "write", **color_values(row)} for row in track["phases"]]}
            consumers.setdefault(key, {})[str(pen)] = source_id
    # An animated pen is retained as a complete track even if a particular
    # pose only intersects its tile before the arm. Report that distinction.
    return tiles, consumers, tracks, sorted(consumers.keys() & active_names)


def pattern_witness(audit, geo):
    # X is from the reference and Y is admitted by the 0194 bound.
    x, y, an = 2609, 237, 307
    assert LEFT <= x + DISPLAY_X + WIDTH // 2 < RIGHT and -3 <= y <= 252
    assert an == 1 + (x - 160) // 8 and FIRST + 1 + an // 64 == 51
    assert an % 64 >= 36
    _, ids, grid_a, _ = locate_usage(audit, geo)
    pixels, _, ys = crop(audit.a_ring(FIRST, an), (x, y))
    owner, col = layer_a_column_owners(audit, x, an)
    grid = np.column_stack([grid_a[FIRST + page][ys // 8, loc] for page, loc in zip(owner, col)])
    visible_p14_counts = {}
    for bank in BANKS:
        code = ids[("A", PATTERN, bank)]
        pixels14 = np.count_nonzero((grid == code) & (pixels == 16 * bank + 14))
        assert pixels14
        visible_p14_counts[label(("A", PATTERN, bank))] = int(pixels14)
    return {"seed_cursor": FIRST, "live_cursor": 51, "a_scroll": [x, y], "a_publications": an,
            "visible_pen_14_pixels": visible_p14_counts,
            "qualification": "Forward reference X and frontier with admitted independent Y. Exact input reachability unmeasured."}


def prior_entry_impact(prior, tiles):
    def slots(uses):
        result = defaultdict(set)
        for name, ass in uses.items():
            for index in set(ass["pen_to_index"].values()) - {0}:
                result[f"{ass['line']}/{index}"].add(name)
        return result

    previous = prior["configurations"]["49-50"]
    pinned = previous["assignments"]
    before = slots(pinned)
    retained = slots({name: a for name, a in pinned.items() if name in tiles})
    return {"preceding_palette": previous["palettes"],
            "preceding_occupied_slots": sorted(before),
            "retained_slots_with_tile_consumers": {slot: sorted(names) for slot, names in retained.items()},
            "released_slots_by_tile_ownership": sorted(before.keys() - retained.keys()),
            "unreferenced_opaque_slots_in_preceding_palette": [
                f"{l}/{p}" for l in (2, 3) for p in range(1, 16) if f"{l}/{p}" not in before],
            "retained_tile_uses": sorted(pinned.keys() & tiles.keys()),
            "outgoing_only_tile_uses": sorted(pinned.keys() - tiles.keys()),
            "incoming_only_tile_uses": sorted(tiles.keys() - pinned.keys())}


def count_states(tiles, consumers, trajectories):
    census = {}
    for phase in (None, 0, 1, 2, 3):
        layers = {"A": [set(), set()], "B": [set(), set()]}
        counts = {}
        for name, tile in tiles.items():
            raw, quantized = tile["arcade_by_pen"].copy(), tile["exact_cram_by_pen"].copy()
            for pen, source_id in consumers.get(name, {}).items():
                track = trajectories[source_id]
                source = track["initial"] if phase is None else track["phases"][phase]
                raw[pen], quantized[pen] = source["arcade_xbgr555"], source["genesis_cram"]
            a, g = set(raw.values()), set(quantized.values())
            counts[name] = [len(a), len(g)]
            layers[tile["layer"]][0].update(a)
            layers[tile["layer"]][1].update(g)
        row = {"color_counts_by_use": counts,
               "layer_vocabulary_counts": {name: list(map(len, words)) for name, words in layers.items()},
               "normal_quantization_collisions": sorted(name for name, (a, g) in counts.items() if a > g)}
        census["initialize" if phase is None else f"active_{phase}"] = row
    return census


def bounded_bindings(tiles, consumers, tracks, witness):
    names = sorted(witness["visible_pen_14_pixels"])
    assert len({tiles[name]["indexed_pattern"] for name in names}) == 1
    signatures = [trajectory_signature(tracks[consumers[name]["14"]]) for name in names]
    trials = []
    for lines in product(*(tiles[name]["allowed_lines"] for name in names)):
        collisions = [[names[i], names[j]] for i in range(len(names)) for j in range(i + 1, len(names))
                      if lines[i] == lines[j] and signatures[i] != signatures[j]]
        trials.append({"line_by_use": dict(zip(names, lines)), "incompatible_pairs": collisions})
    assert all(t["incompatible_pairs"] for t in trials)
    return {"type": "one_stable_pattern_too_many_animation_owners", "tile_uses": names, "source_pen": 14,
            "physical_pattern": tiles[names[0]]["indexed_pattern"],
            "distinct_complete_tracks": len(set(signatures)), "possible_lines": [2, 3],
            "tested_bindings": trials,
            "reason": "One indexed pattern maps pen 14 to one destination index. A palette-line choice "
                      "offers two independently owned slots for that index, while four phase roles are required."}


def main():
    audit = Audit()
    corpus, geo = read(CONSTRAINTS), read(REGIONS)
    prior, saved_result = read(PREVIOUS), read(PREVIOUS_RESULT)
    columns, active, b, scope = terrain_scope(audit)
    keys, active_names, sources = use_inventory(audit, columns, active, b)
    tiles, consumers, tracks, active_uses = tracks_for_tiles(corpus, keys, active_names, sources)
    witness = pattern_witness(audit, geo)
    representative = read(REPRESENTATIVE)
    req = {"schema": "terrain_trajectory_fixture_v1", "configuration": "50-51", "scope": scope,
           "tiles": tiles, "trajectory_consumers": consumers, "trajectories": tracks,
           "animated_uses_projected_after_arm": active_uses,
           "animation_domains": representative["animation_domains"],
           "layer_b_applicable_palette": {"bank": 10, "state": "base_initializer",
                                          "source": "r3s1_layer_b_color_audit/progression.json"},
           "previous_palette_impact": prior_entry_impact(saved_result, tiles),
           "shared_pattern_pens_to_keep_separate": prior["shared_pattern_pens_to_keep_separate"],
           "source_pattern_witness": witness,
           "deferred_fire": "Before green-brick packing, reduce and offline-dither actual terrain firepit "
                            "and flame sprite art to four opaque colors, excluding transparency. Align their ramps "
                            "and share entries where residency, line and writer allow. Preserve fire animation. "
                            "Waterfall, masonry and unrelated sprites remain ordinary art."}
    save(REQUIREMENTS, req)
    certificate = bounded_bindings(tiles, consumers, tracks, witness)
    verified = check_pattern_line_conflict(req, certificate)
    assert verified["status"] == "verified_infeasible"
    result = {"schema": "terrain_trajectory_result_v1", "status": "infeasible_under_stable_pattern_and_two_line_contract",
              "fixture_sha256": sha256(REQUIREMENTS.read_bytes()).hexdigest(),
              "packing_certificate": certificate, "certificate_check": verified,
              "source_state_census": count_states(tiles, consumers, tracks),
              "hold_state_rule": "Holding after phase n retains that phase's values and counts for pens still visible.",
              "hold_state_census_references": {f"hold_after_{phase}": f"active_{phase}" for phase in range(4)},
              "candidate": None, "candidate_note": "No admissible new palette or shared mapping. "
                                                   "The preceding verified five palettes remain the only verified palette artifact.",
              "preceding_check": check_progressive(prior, saved_result),
              "preceding_palette": req["previous_palette_impact"]["preceding_palette"],
              "midpoint50_status": "No new configuration accepted. No candidate writes or encodings emitted."}
    save(RESULT, result)
    print(result["status"], Counter(t["layer"] for t in tiles.values()),
          len(consumers), "animated uses,", len(result["packing_certificate"]["tested_bindings"]), "line bindings")


if __name__ == "__main__":
    main()
