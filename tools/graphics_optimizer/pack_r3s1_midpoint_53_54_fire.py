#!/usr/bin/env python3
"""Pack the approved flame art with the complete 53–54 terrain inventory."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product

import numpy as np
from PIL import Image

from audit_r3s1_midpoint_53_54 import (
    Audit, BASELINE, CONSTRAINTS, FIRST, LOCK, MID_51, MID_52, REGIONS, REQ, SEEDS, WATER,
    WIDTH, DISPLAY_X, a_frontier, animation_fixture, cases, check, contrast, label, locate_usage,
    occupied, pixel_uses, pose, preceding_checks, read, rgb_from_arcade,
    rgb_from_genesis, save, tiles_for, visible,
)
from check_terrain_palette import check_trajectory
from correct_r3s1_masonry import RESULT as MASONRY, changed_words, check_lease
from optimize_r3s1_cave_waterfall import encoding_counts
from optimize_r3s1_flames import OUT as FLAMES, indexed_remap, packed

OUT = REQ.parent / "midpoint_53_54_fire"
FIRE = FLAMES / "flame_candidate.json"
WARM, YELLOW = 14, 15


def scope(audit, requirements, corpus):
    """Apply the published reversal envelope independently of the B camera."""
    columns, boundaries = defaultdict(set), {}
    for seed in SEEDS:
        rows = cases(audit, seed)
        bound = requirements["ring_and_lock_boundaries_by_seed"][str(seed)]
        first = bound["opaque_from_publication"]
        last = a_frontier(rows[-1][1])
        assert np.all(audit.a_ring(seed, first) >> 4 == 1)
        earliest_fire, earliest_bank4 = None, None
        for front in range(first, last + 1):
            ring = audit.a_ring(seed, front)
            assert np.all(ring), (seed, front)
            assert not np.any(ring >> 4 == 21), (seed, front)
            # Inclusive camera range at the fixed frontier, all 512 Y rows.
            xs = (np.arange(8 * front - 16, 8 * front + 166 + WIDTH) + DISPLAY_X) & 511
            exposed = ring[:, xs] >> 4
            if earliest_fire is None and np.any(exposed == 22):
                earliest_fire = front
            if earliest_bank4 is None and np.any(exposed == 4):
                earliest_bank4 = front
            for logical in audit.logical(np.unique(xs // 8), front):
                page, col = divmod(int(logical), 64)
                columns[seed + page].add(col)
        first_reference = next(row for row in rows if np.any(
            audit.window_columns(audit.a_ring(seed, a_frontier(row[1])), row[1]) >> 4 == 22))
        assert earliest_fire == bound["first_possible_fire_publication_with_latch_allowance"]
        assert earliest_bank4 == bound["latest_conservative_switch_publication"]
        boundaries[str(seed)] = {
            "switch_at_full_ring_opacity": first,
            "last_old_palette_frontier": first - 1,
            "latest_switch_before_masonry": earliest_bank4,
            "first_conservative_fire_frontier": earliest_fire,
            "first_reference_fire": pose(audit, seed, first_reference, 192),
            "last_checked_frontier": last,
            "whole_ring_columns_checked": 64 * (last - first + 1),
        }
    tiles, water, _ = tiles_for(audit, corpus, columns, set())
    assert not water
    return tiles, boundaries, {record: sorted(cols) for record, cols in columns.items()}


def pack_masonry(tiles, approved, indices):
    """Keep one encoding per pattern and the same visible shade per bank and pen."""
    aliases = {t["indexed_pattern"] for t in tiles.values()
               if t["source_palette_bank"] == 2 and "6" in t["arcade_by_pen"]}
    assignments = {}
    for name, tile in tiles.items():
        bank = tile["source_palette_bank"]
        alias = tile["indexed_pattern"] in aliases
        mapping = {pen: indices[pen] for pen in tile["arcade_by_pen"]}
        if tile["transparent_pen"] is not None:
            assert tile["transparent_pen"] == 0
            mapping["0"] = 0
        if alias:
            mapping["6"] = 1
        assignments[name] = {"line": 3 if bank == 1 or (alias and bank != 2) else 2,
                             "pen_to_index": mapping}

    shared_pens = ("3", "4", "5", "6", "11")
    old_words = approved["palettes"]
    choices = [sorted({words[indices[pen]] for words in old_words.values()}) for pen in shared_pens]
    approved_assignments = {n: assignments[n] for n in approved["assignments"]}
    candidates = []
    for words in product(*choices):
        palette = {line: entries.copy() for line, entries in old_words.items()}
        for pen, word in zip(shared_pens, words):
            palette["2"][indices[pen]] = palette["3"][indices[pen]] = word
        palette["2"][1] = palette["2"][indices["5"]]
        palette["3"][1] = palette["3"][indices["6"]]
        model = {"palettes": palette, "assignments": assignments}
        if check({"tiles": tiles, "protected_lines": {}}, model)["status"] != "accepted":
            continue
        all_quality = contrast(tiles, assignments, palette)
        retained_quality = contrast(tiles, approved_assignments, palette)
        # Preserve the approved masonry's contrast first among fits with no
        # additional shade inversions. Every candidate uses its existing shades.
        rank = (all_quality["clear_order_inversions"],
                retained_quality["mean_absolute_log_luminance_ratio_error"],
                all_quality["mean_absolute_log_luminance_ratio_error"], words)
        candidates.append((rank, model, all_quality, retained_quality))
    _, candidate, quality, retained_quality = min(candidates, key=lambda c: c[0])
    assert not quality["clear_order_inversions"]
    target_by_bank_pen = {}
    for name, ass in assignments.items():
        for pen in tiles[name]["arcade_by_pen"]:
            word = candidate["palettes"][str(ass["line"])][ass["pen_to_index"][pen]]
            key = (tiles[name]["source_palette_bank"], pen)
            assert target_by_bank_pen.setdefault(key, word) == word, (name, key)
    evidence = {
        "fits": len(candidates), "trials": int(np.prod([len(c) for c in choices])),
        "shared_masonry_pens": list(shared_pens), "reindexed_aliases": sorted(aliases),
        "all_masonry_quality": quality, "previously_approved_uses_quality": retained_quality,
        "approved_quality": contrast(tiles, approved["assignments"], old_words),
        "rendered_words_by_bank_and_pen": {
            str(bank): {p: w for (b, p), w in target_by_bank_pen.items() if b == bank}
            for bank in range(1, 5)},
    }
    return candidate, evidence


def fit_fire(audit, candidate, tiles, flame):
    # The checker sees the accepted local artwork indices, with independent
    # comparison below against its bytes and the original source transparency.
    parts = flame["terrain"]["patterns"]
    tracks = flame["terrain"]["candidate_trajectories"]
    init = tracks["initializer"]["candidate_palette_words"]
    warm = [tracks[f"mode8_row_{i}"]["candidate_palette_words"][0] for i in range(3)]
    assert all(tracks[f"mode8_row_{i}"]["candidate_palette_words"][1] == init[1] for i in range(3))
    assert all(tracks[f"held_after_row_{i}"]["candidate_palette_words"] ==
               tracks[f"mode8_row_{i}"]["candidate_palette_words"] for i in range(3))
    assert warm[0] == init[0]
    assert not occupied(candidate["assignments"]).keys() & {f"3/{WARM}", f"3/{YELLOW}"}
    candidate["palettes"]["3"][WARM], candidate["palettes"]["3"][YELLOW] = init
    fire_fixture, consumers, physical, source_maps = {}, {}, {}, {}
    data = (FLAMES / "terrain_two_color_4bpp.bin").read_bytes()
    original_map = flame["terrain"]["source_pen_to_index"]
    for code, part in parts.items():
        n = label(("A", int(code, 16), 22))
        raw = audit.patterns[int(code, 16)]
        assert sha256(packed(raw)).hexdigest() == part["source_sha256"] == tiles[n]["indexed_pattern"]
        local = indexed_remap(raw, {int(p): i for p, i in original_map.items()})
        offset = part["candidate_byte_offset"]
        block = data[offset:offset + 32]
        assert packed(local) == block and sha256(block).hexdigest() == part["candidate_sha256"]
        dest = {0: 0, 1: WARM, 2: YELLOW}
        encoded = packed(np.take(np.array([0, WARM, YELLOW], dtype=np.uint8), local))
        physical[part["source_sha256"]] = {
            "local_sha256": part["candidate_sha256"],
            "native_sha256": sha256(encoded).hexdigest(), "native_4bpp_hex": encoded.hex(),
        }
        opaque = {str(int(i)): init[i - 1] for i in np.unique(local) if i}
        clear = 0 if np.any(local == 0) else None
        ass = {i: dest[int(i)] for i in opaque}
        if clear is not None:
            ass["0"] = 0
        candidate["assignments"][n] = {"line": 3, "pen_to_index": ass}
        source_maps[n] = {p: dest[original_map[p]] for p in tiles[n]["arcade_by_pen"]}
        if clear is not None:
            source_maps[n]["0"] = 0
        fire_fixture[n] = {**tiles[n], "arcade_by_pen": opaque,
                           "transparent_pen": clear, "required_opaque_color_count": len(opaque)}
        if "1" in opaque:
            consumers[n] = {"1": "0246_reduced_warm"}
    assert len(physical) == 16 and len({p["native_sha256"] for p in physical.values()}) == 15
    domain = {"phase_order": [0, 1, 2], "row_period_ticks": 8, "clock_period_ticks": 24,
              "stop_action": "retain_last_written_color", "arcade_writer": flame["terrain"]["source_writer"]}
    def value(word):
        # Synthetic target-domain inputs for the approved reduction.
        return {"arcade_xbgr555": word, "genesis_cram": word}
    fixture = {
        "tiles": {**tiles, **fire_fixture}, "protected_lines": {},
        "animation_domains": {"arcade_mode_8": domain},
        "animation_value_policy": "exact_normalized_source",
        "trajectories": {"0246_reduced_warm": {"domain": "arcade_mode_8", "initial": value(init[0]),
            "phases": [{"action": "write", **value(word)} for word in warm]}},
        "trajectory_consumers": consumers, "retained_tile_assignments": {},
        "shared_pattern_pens_to_keep_separate": {},
    }
    candidate.update(animation_domains=fixture["animation_domains"],
                     animated_destinations={f"3/{WARM}": {"track_ids": ["0246_reduced_warm"],
                         "writer_domain": "arcade_mode_8", "active_words": warm}},
                     geographical_writes={})
    verified = check_trajectory(fixture, candidate)
    assert verified["status"] == "accepted", verified
    return physical, source_maps, verified, fixture


def previews(audit, candidate, source_maps, flame):
    _, ids, grid_a, grid_b = locate_usage(audit, read(REGIONS))
    grids = ({i: label(key) for key, i in ids.items()}, grid_a, grid_b)
    rows = {row[1]: row for row in cases(audit, FIRST)}
    states = flame["terrain"]["source_rows"]
    info = {}
    for name, x, frame in (
        ("prefire", 3920, 0), ("first_fire", 3921, 0),
        ("fire_initializer", 4080, 0), ("fire_active_0", 4080, 1),
        ("fire_active_1", 4080, 2), ("fire_active_2", 4080, 3),
        ("fire_held_1", 4080, 2),
    ):
        p = pose(audit, FIRST, rows[x], 192)
        a, _, ax, ay, bx, by = visible(audit, p)
        assert np.all(a)
        names, uses = pixel_uses(audit, grids, p, a, ax, ay, bx, by)
        orig = np.zeros((*a.shape, 3), dtype=np.uint8)
        native = np.zeros_like(orig)
        for pixel in np.unique(a):
            key = int(pixel)
            entry = states[frame][key & 15] if key >> 4 == 22 else audit.color(key, "base", p["bank9_row"])
            orig[a == key] = rgb_from_arcade(int(entry["arcade_xbgr555"], 16))
        lines = {line: values.copy() for line, values in candidate["palettes"].items()}
        if frame:
            lines["3"][WARM] = candidate["animated_destinations"][f"3/{WARM}"]["active_words"][frame - 1]
        for usage in np.unique(uses):
            key = names[usage]
            mask = uses == usage
            ass = candidate["assignments"][key]
            pens = source_maps.get(key, ass["pen_to_index"])
            colors = np.zeros((16, 3), dtype=np.uint8)
            for pen, slot in pens.items():
                colors[int(pen)] = rgb_from_genesis(int(lines[str(ass["line"])][slot], 16))
            native[mask] = colors[a[mask] & 15]
        pair = Image.fromarray(np.concatenate((orig, native), axis=1))
        pair.resize((1280, 480), Image.Resampling.NEAREST).save(OUT / f"{name}.png")
        info[name] = {"pose": p, "left": "original arcade", "right": "Genesis candidate",
                      "scale": 2, "source_state": flame["terrain"]["source_state_order"][frame],
                      "held_after_row": 1 if name == "fire_held_1" else None,
                      "flame_pixels": int(np.count_nonzero(a >> 4 == 22))}
    assert info["prefire"]["flame_pixels"] == 0 and info["first_fire"]["flame_pixels"] > 0
    assert info["fire_initializer"]["flame_pixels"] > info["first_fire"]["flame_pixels"]
    return info


def check_earlier_aliases(audit, corpus, bounds, old, prior, old_tiles, shared, water, aliases):
    """Measure the conflict with the earlier stable mapping and slot lifetime."""
    old_slot = occupied(old["assignments"])["3/1"]
    trial = {**old, "palettes": {k: v.copy() for k, v in old["palettes"].items()},
             "assignments": old["assignments"].copy()}
    trial["palettes"]["3"][1] = old["palettes"]["3"][8]
    affected = []
    for name, tile in old_tiles.items():
        if tile["indexed_pattern"] in aliases:
            ass = old["assignments"][name]
            assert ass["line"] == 3 and ass["pen_to_index"]["6"] == 8
            trial["assignments"][name] = {**ass, "pen_to_index": {**ass["pen_to_index"], "6": 1}}
            affected.append(name)
    fixture = animation_fixture({
        "tiles": old_tiles,
        "trajectory_consumers": prior["waterfall_consumers"],
        "animation_domains": water["animation_domains"],
        "shared_pattern_pens_to_keep_separate": shared,
    }, water["effective_tracks"])
    checked = check_trajectory(fixture, trial)
    assert checked["status"] == "rejected"
    columns = defaultdict(set)
    for record, data in audit.a_data.items():
        for x, _, code, attr, _ in data["backing_map_cells"]:
            columns[record, x].add(label(("A", code, attr & 511)))
    witnesses = {}
    for seed, boundary in bounds.items():
        first_alias = first_overlap = last_old = None
        for front in range(boundary["switch_at_full_ring_opacity"]):
            xs = (np.arange(8 * front - 16, 8 * front + 166 + WIDTH) + DISPLAY_X) & 511
            uses = set()
            for logical in audit.logical(np.unique(xs // 8), front):
                page, col = divmod(int(logical), 64)
                uses.update(columns[int(seed) + page, col])
            incoming = {n for n in uses if n in corpus["uses"]
                        and corpus["uses"][n]["native_indexed_8x8_sha256"] in aliases}
            outgoing = uses & old_slot
            if incoming and first_alias is None:
                first_alias = front
            if outgoing:
                last_old = front
            if incoming and outgoing and first_overlap is None:
                first_overlap = {"publication": front, "alias_uses": sorted(incoming),
                                 "earlier_slot_consumers": sorted(outgoing)}
        assert first_overlap
        witnesses[seed] = {"first_conservative_alias": first_alias,
                           "last_possible_earlier_3_1_consumer": last_old,
                           "first_envelope_overlap": first_overlap}
    return {"affected_52_53_uses": sorted(affected), "early_pen_6_slot": 8, "partial_fit_slot": 1,
            "earlier_slot_1_word": old["palettes"]["3"][1],
            "required_word_to_keep_old_appearance": old["palettes"]["3"][8],
            "early_fixture_trial": checked, "seed_witnesses": witnesses}


def main():
    audit = Audit()
    req, masonry, flame, corpus = map(read, (REQ, MASONRY, FIRE, CONSTRAINTS))
    earlier = masonry["models"]
    old = earlier["52_53_qualified"]
    prefire = earlier["53_54_prefire"]
    tiles, bounds, columns = scope(audit, req, corpus)
    ordinary = {n: t for n, t in tiles.items() if t["source_palette_bank"] != 22}
    fire = {n: t for n, t in tiles.items() if t["source_palette_bank"] == 22}
    assert set(fire) == set(req["fire"]["uses"])
    assert ordinary.keys() >= prefire["assignments"].keys()
    candidate, masonry_evidence = pack_masonry(ordinary, prefire, masonry["same_index_by_source_pen"])
    physical, fire_maps, checks, fixture = fit_fire(audit, candidate, tiles, flame)
    old51, old52, water = map(read, (MID_51, MID_52, WATER))
    shared = old51["shared_pattern_pens_to_keep_separate"]
    stable = masonry["stable_indexed_mappings"].copy()
    previous_hashes = set()
    preceding = preceding_checks(read(BASELINE)["candidate"], water)
    for model_key, source, key in (("51_52", old51, "original_trajectory_consumers"),
                                    ("52_53_qualified", old52, "waterfall_consumers")):
        model = earlier[model_key]
        uses = {n: source["tiles"][n] for n in model["assignments"]}
        previous_hashes.update(t["indexed_pattern"] for t in uses.values())
        preceding[model_key] = check_lease(source[key], model, uses, water, shared)["status"]
    aliases = set(masonry_evidence["reindexed_aliases"])
    assert previous_hashes & aliases
    earlier_conflict = check_earlier_aliases(
        audit, corpus, bounds, old, old52, {n: old52["tiles"][n] for n in old["assignments"]},
        shared, water, aliases)
    mappings = {}
    for n, tile in tiles.items():
        digest = tile["indexed_pattern"]
        mapping = fire_maps.get(n, candidate["assignments"][n]["pen_to_index"])
        assert mappings.setdefault(digest, mapping) == mapping
    assert {h for h in mappings if h in stable and mappings[h] != stable[h]} == set(
        masonry_evidence["reindexed_aliases"])
    stable.update(mappings)
    assert len(shared) == 64 and all(stable[h][p] != stable[h][q] for h, pairs in shared.items() for p, q in pairs)
    ordinary_hashes = {tile["indexed_pattern"] for tile in ordinary.values()}
    ordinary_patterns = encoding_counts(audit, ordinary, {
        "stable_indexed_mappings": {h: mappings[h] for h in ordinary_hashes},
    })
    old_slots, new_slots = occupied(old["assignments"]), occupied(candidate["assignments"])
    owners = {}
    for line in (2, 3):
        for index in range(1, 16):
            slot = f"{line}/{index}"
            owners[slot] = {
                "outgoing": sorted(old_slots[slot] - new_slots[slot]),
                "retained": sorted(old_slots[slot] & new_slots[slot]),
                "incoming": sorted(new_slots[slot] - old_slots[slot]),
                "owner": "arcade_mode_8" if slot in candidate["animated_destinations"]
                         else "static" if new_slots[slot] else "unused",
            }
    changes = changed_words(old, candidate)
    static_writes = {slot: pair[1] for slot, pair in changes.items()
                     if slot not in candidate["animated_destinations"]}

    OUT.mkdir(parents=True, exist_ok=True)
    save(OUT / "requirements.json", {
        "source_sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in (REQ, MASONRY, FIRE, LOCK)},
        "center_x_half_open": req["center_x_half_open"], "boundaries_by_seed": bounds,
        "conservative_columns_by_record": columns, "tiles": tiles,
        "checker_fixture_with_approved_local_fire_indices": fixture,
        "pre_switch_model": "0245 corrected 52_53_qualified remains in force until the opacity boundary",
        "b_aperture_columns_0244": req["b_aperture_columns"],
        "b_reference_writes": req["b_reference_row_writes"],
        "b_visible_after_switch": False,
        "conditional_pre_switch_mixed_banks": "0241/0243 unresolved",
        "sprite_flames": {"actor": "0x0224", "source_bank": "0x30",
            "static_words": flame["sprite"]["candidate_palette_words"], "alternatives": len(flame["sprite"]["frames"]),
            "terrain_warm_sharing": "incompatible with active or held rows 1/2; no slots allocated"},
    })
    save(OUT / "result.json", {
        "status": "local_hardware_fit_progressive_stability_unresolved", "local_candidate": candidate,
        "masonry": masonry_evidence, "ordinary_opaque_colors": {n:t["required_opaque_color_count"] for n,t in ordinary.items()},
        "slot_consumers": owners, "changed_words_vs_entrance": changes,
        "changed_words_vs_0245_prefire": changed_words(prefire, candidate),
        "static_words_to_stage_at_opacity": static_writes,
        "animated_destination_handoff": "Stage the current arcade-produced reduced word before exposing the art. "
             "Use initializer only on original initialization. If already active or held, transfer that state "
             "without changing its timer. Earlier waterfall and B writers keep their source state.",
        "preceding_checks": preceding, "animation_checks": checks, "ordinary_patterns": ordinary_patterns,
        "preceding_stability_conflict": earlier_conflict,
        "flame_patterns": {"source": 16, "unique_native": 15},
        "counts_by_source_bank": dict(Counter(t["source_palette_bank"] for t in tiles.values())),
        "all_64_shared_separations_pass": True,
    })
    save(OUT / "mappings.json", {
        "local_candidate_source_pen_mappings": mappings,
        "earlier_mapping_conflict_hashes": sorted(previous_hashes & aliases),
        "local_flame_index_to_cram_slot": {0: 0, 1: WARM, 2: YELLOW},
        "flame_source_to_cram_slot": fire_maps, "flame_indexed_patterns": physical,
    })
    save(OUT / "preview_poses.json", previews(audit, candidate, fire_maps, flame))
    print("LOCAL PASS", len(ordinary), "ordinary uses,", len(fire), "flame uses,", preceding)
    print("PROGRESSIVE BLOCKED", len(earlier_conflict["affected_52_53_uses"]),
          "earlier uses need an incompatible L3 index")
    print("Masonry", masonry_evidence["all_masonry_quality"], "preview output", OUT)


if __name__ == "__main__":
    main()
