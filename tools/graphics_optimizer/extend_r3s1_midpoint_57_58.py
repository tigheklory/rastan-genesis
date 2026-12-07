#!/usr/bin/env python3
"""Extend the inherited R3-S1 palette through midpoint 58 and audit old masonry slots."""
from collections import defaultdict
from hashlib import sha256

import numpy as np

from extend_r3s1_midpoint_56_57 import (
    Audit, CONSTRAINTS, FIRE, FIRST, OUT as PREVIOUS, PREVIOUS as BASELINE, REGIONS,
    candidate, interval, label, locate_usage, packed, panel, pixel_uses, pose, read, save, visible,
)

OUT = PREVIOUS.parent / "midpoint_57_58"
LEFT, RIGHT = 5888, 6400


def slots_for(tiles, model):
    slots = defaultdict(list)
    for name, tile in tiles.items():
        ass = model["assignments"][name]
        # Approved flames have a separate two-color pen domain in the model.
        for index in set(ass["pen_to_index"].values()) - {0}:
            slots[f"{ass['line']}/{index}"].append(name)
    return slots


def slot_release(previous_tiles, a, b, inherited, model):
    old = slots_for({n: t for n, t in previous_tiles.items() if t["source_palette_bank"] == 1},
                    inherited)
    remaining = slots_for(a | b, model)
    return {slot: {"former_masonry": names, "current_uses": remaining[slot],
                   "writer": model["animated_destinations"].get(slot),
                   "available_in_audited_ordinary_interval":
                       not remaining[slot] and slot not in model["animated_destinations"],
                   "unchanged_cram_word": model["palettes"][slot.split("/")[0]][int(slot.split("/")[1])]}
            for slot, names in sorted(old.items())}


def verify_patterns(audit, corpus, incoming, stable, models, inherited, additions, shared, a):
    assert len(shared) == 64
    assert all(stable[h][p] != stable[h][q] for h, pairs in shared.items() for p, q in pairs)
    for row, config in models.items():
        original = inherited[str(row)]
        assert all(config[key] == value for key, value in original.items() if key != "assignments")
        assert all(config["assignments"][n] == ass for n, ass in original["assignments"].items())
    for n, tile in a.items():
        if tile["source_palette_bank"] == 22:
            continue
        assignment = models[5]["assignments"][n]
        assert assignment["pen_to_index"] == stable[tile["indexed_pattern"]]
        line = str(assignment["line"])
        for model in models.values():
            assert model["assignments"][n] == assignment
            assert all(model["palettes"][line][i] == models[5]["palettes"][line][i]
                       for i in assignment["pen_to_index"].values())
    proof = {}
    for n, tile in incoming.items():
        raw = audit.patterns[corpus["uses"][n]["arcade_tile_code"]]
        mapping = additions[5][n]["pen_to_index"]
        assert sha256(packed(raw)).hexdigest() == tile["indexed_pattern"]
        lut = np.array([mapping.get(str(i), 0) for i in range(16)], np.uint8)
        assert np.array_equal(raw == 0, lut[raw] == 0)
        proof[n] = {"source_hash": tile["indexed_pattern"], "retained_map": mapping,
                    "packed_4bpp_sha256": sha256(packed(lut[raw])).hexdigest()}
    return proof


def representative_artwork(audit, grids, rows, incoming):
    wanted = [i for i, name in grids[0].items() if name in incoming]
    picked = (0, None)
    for x in list(rows)[::8] + [max(rows)]:
        for y in range(0, 512, 32):
            camera = pose(audit, FIRST, rows[x], y)
            a, _, ax, ay, bx, by = visible(audit, camera)
            _, uses = pixel_uses(audit, grids, camera, a, ax, ay, bx, by)
            count = int(np.count_nonzero(np.isin(uses, wanted)))
            if count > picked[0]:
                picked = count, camera
    assert picked[1] is not None
    return picked[1]


def main():
    audit = Audit()
    corpus = read(CONSTRAINTS)
    reference = read(PREVIOUS / "result.json")
    prior_req = read(PREVIOUS / "requirements.json")
    inherited = reference["configurations_by_sunset_row"]
    _, ids, ga, gb = locate_usage(audit, read(REGIONS))
    grids = ({i: label(k) for k, i in ids.items()}, ga, gb)
    a, b, paths, columns, rows = interval(audit, corpus, ga, grids[0], left=LEFT, right=RIGHT)
    old = inherited["5"]["assignments"]
    incoming = {n: t for n, t in a.items() if n not in old}
    opaque = {n for n, t in incoming.items() if t["arcade_by_pen"]}
    overlap = {}
    for seed, path in paths.items():
        first, last = path["a_samples"][0], path["a_samples"][-1]
        previous = prior_req["seed_paths"][seed]["a_samples"][-1]
        assert first["a_publication"] == previous["a_publication"] + 1
        assert not incoming.keys() & set(previous["a_uses"])
        assert reference["static_handoff_proof"][seed]["flame_bank_still_in_final_aperture"]
        assert all(1 not in s["banks"] for s in path["a_samples"])
        overlap[seed] = {
            "retained_entry_uses": sorted(set(previous["a_uses"]) & set(first["a_uses"])),
            "incoming_first_exposure": {n: min(s["a_publication"] for s in path["a_samples"] if n in s["a_uses"])
                                         for n in incoming if any(n in s["a_uses"] for s in path["a_samples"])},
            "final_aperture_banks": last["banks"],
            "last_mode8_aperture": max(s["a_publication"] for s in path["a_samples"] if 22 in s["banks"]),
        }
    OUT.mkdir(parents=True, exist_ok=True)
    save(OUT / "requirements.json", {
        "midpoint_center_x_half_open": [LEFT, RIGHT],
        "0264_sha256": sha256((PREVIOUS / "result.json").read_bytes()).hexdigest(),
        "seed_paths": paths, "layer_a_conservative_source_columns": {r: sorted(c) for r, c in columns.items()},
        "layer_a_uses": a, "layer_b_bank9_descriptor_union": b,
        "incoming_unassigned": incoming, "handoff_by_seed": overlap,
    })
    print("Buffered inventories", len(a), len(b), "incoming opaque", sorted(opaque))
    stable = read(BASELINE / "index_trial.json")["physical_mappings"]
    shared = read(OUT.parent / "midpoint_51_52_requirements.json")["shared_pattern_pens_to_keep_separate"]
    flame = read(FIRE)
    models, additions, checks, shades, fire_maps = candidate(audit, inherited, a, b, stable, shared, flame)
    proof = verify_patterns(audit, corpus, incoming, stable, models, inherited, additions, shared, a)
    releases = slot_release(prior_req["layer_a_uses"], a, b, inherited["5"], models[5])
    for slot, evidence in releases.items():
        if not evidence["available_in_audited_ordinary_interval"]:
            continue
        consumers = set(slots_for(prior_req["layer_a_uses"] | a | b, models[5])[slot])
        last_used = {}
        for seed, path in paths.items():
            samples = prior_req["seed_paths"][seed]["a_samples"] + path["a_samples"]
            last_used[seed] = max(s["a_publication"] for s in samples if consumers.intersection(s["a_uses"]))
            assert last_used[seed] < path["first"]["a_publications"]
        evidence["last_consumer_frontier_by_seed"] = last_used
    states = {row: model["assignments"] for row, model in models.items()}
    assert states[3] == states[4] == states[5]
    preview_poses = {
        "entry_overlap.png": pose(audit, FIRST, rows[min(rows)], 248),
        "incoming_rock.png": representative_artwork(audit, grids, rows, opaque),
        "exterior_at_midpoint58.png": pose(audit, FIRST, rows[max(rows)], 248),
    }
    images = {name: panel(audit, grids, camera, models[camera["bank9_row"]], flame,
                          fire_maps, opaque, name, output_dir=OUT) for name, camera in preview_poses.items()}
    last = {seed: path["last"]["a_publications"] for seed, path in paths.items()}
    save(OUT / "result.json", {
        "status": "ordinary_path_offline_pass",
        "checked_through_publication": last,
        "changed_geographical_cram_words": {}, "additional_physical_encodings": 0,
        "added_assignments_by_sunset_row": additions,
        "configurations_by_sunset_row": models,
        "checker_by_sunset_row": checks, "exterior_shading_by_sunset_row": shades,
        "incoming_pattern_proof": proof,
        "former_masonry_slot_ownership": releases,
        "preview_witnesses": images,
    })
    print("Verified through", last, "with released slots",
          [slot for slot, owners in releases.items() if owners["available_in_audited_ordinary_interval"]])
    print("Former masonry slots with other consumers",
          [slot for slot, owners in releases.items() if owners["current_uses"] or owners["writer"]])


if __name__ == "__main__":
    main()
