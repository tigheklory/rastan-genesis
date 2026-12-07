#!/usr/bin/env python3
"""Adopt the approved midpoint-59 candidate and qualify the next terrain interval."""
from hashlib import sha256

import numpy as np

from audit_r3s1_layer_b import palette as arcade_palette
from extend_r3s1_midpoint_58_59 import (
    Audit, BASELINE, CONSTRAINTS, FIRST, REGIONS, a_frontier, interval, label, locate_usage,
    pixel_uses, pose, progression, read, recount, save, visible, write_sheet,
)
from fit_r3s1_midpoint_59_materials import (
    EDGE, OUT as JOINT, PRIOR as CHECK59, check_preceding_artifacts, encoded_payload, render,
)
from reconcile_r3s1_midpoint_59 import PRIOR as MID59, check_static, contrast, indexed_roles, use_slots

OUT = JOINT.parent / "midpoint_59_60"
LEFT, RIGHT = 6912, 7424
APPROVED_L3 = "0000 0A8A 0A68 0868 0846 0646 0826 0424 0202 0040 0240 0242 0462 0404 0480 0684"


def verify_payload(data, offsets):
    assert len(data) == 32 * len(offsets)
    assert set(offsets.values()) == set(range(0, len(data), 32))
    for digest, offset in offsets.items():
        assert sha256(data[offset:offset+32]).hexdigest() == digest


def adopt(audit):
    joint_path = JOINT / "joint.json"
    joint = read(joint_path)
    prior = read(CHECK59 / "result.json")
    provisional = read(MID59 / "result.json")
    assert joint["palettes"]["3"] == [f"0x{word}" for word in APPROVED_L3.split()]
    assert all(joint["palettes"][line] == prior["palettes_by_sunset_row"]["6"][line] for line in ("0", "2"))
    assert len(joint["assignment_delta"]) == 77
    for bank, line, count in (("008", 3, 59), ("01A", 2, 16)):
        uses = [a for name, a in joint["assignment_delta"].items() if name.endswith("/" + bank)]
        assert len(uses) == count and all(a["line"] == line for a in uses)
    assert all(joint["assignment_delta"][name]["line"] == 0 for name in EDGE)

    payload = joint["payload"]
    blob = (JOINT / "joint_additional_4bpp.bin").read_bytes()
    verify_payload(blob, payload["new_payload_offsets"])
    for name, assignment in joint["assignment_delta"].items():
        data = encoded_payload(audit, int(name.split("/")[1], 16), assignment["pen_to_index"])
        assert sha256(data).hexdigest() == payload["use_to_payload_sha256"][name]
    assignments = provisional["adopted_interval_configurations"]["6"]["assignments"] | (
        provisional["violet_face_assignments_for_later_unverified_apertures"]) | joint["assignment_delta"]
    # Keep every approved use selected. Merge the already stored later terrain
    # mappings without adding a new encoding just because an aperture enters it.
    check59 = read(CHECK59 / "inventory.json")
    assert all(assignments[name] == assignment for name, assignment in joint["assignment_delta"].items())
    depth59 = check_static(check59["terrain"], {n: assignments[n] for n in check59["terrain"]}, joint["palettes"])
    assert {str(line): result for line, result in depth59.items()} == joint["checker"]
    shared = read(OUT.parent / "midpoint_51_52_requirements.json")["shared_pattern_pens_to_keep_separate"]
    prior_maps = read(BASELINE / "index_trial.json")["physical_mappings"]
    assert joint["all_64_shared_separations"] and len(shared) == 64
    assert all(prior_maps[h][p] != prior_maps[h][q] for h, pairs in shared.items() for p,q in pairs)
    preceding = check_preceding_artifacts()
    assert preceding == joint["preceding_preservation"]
    result = {
        "status": "adopted_offline_by_Tighe_visual_approval_0274",
        "source_joint_sha256": sha256(joint_path.read_bytes()).hexdigest(),
        "approved_checked_through": joint["checked_through"],
        "palettes": joint["palettes"], "assignments": assignments,
        "adopted_assignment_delta": joint["assignment_delta"],
        "staging": joint["staging"], "adopted_payload": payload,
        "adopted_payload_path": str((JOINT / "joint_additional_4bpp.bin").relative_to(OUT.parents[3])),
        "adopted_payload_sha256": sha256(blob).hexdigest(),
        "preceding_preservation": preceding, "midpoint59_independent_depth": depth59,
    }
    save(OUT / "adopted_midpoint59.json", result)
    return result, check59, provisional


def usage_coverage(audit, old, incoming):
    exterior = OUT.parent / "preferred_exterior_l0"
    adopted = read(exterior / "indexed_mappings.json")
    blob = (exterior / "exterior_4bpp.bin").read_bytes()
    offsets = adopted["payload_byte_offset"]
    verify_payload(blob, offsets)
    cost = {}
    for name, tile in incoming.items():
        assumption = old["assignments"][name]
        assert assumption["line"] == 0 and tile["source_palette_bank"] == 7
        assert tile["source_placements"] == [60]
        source_code = int(name.split("/")[1], 16)
        digest = sha256(encoded_payload(audit, source_code, assumption["pen_to_index"])).hexdigest()
        offset = offsets[digest]
        cost[name] = {"mapping": assumption, "payload_sha256": digest, "existing_0266_byte_offset": offset}
    return cost


def summarize_path(audit, seed, path, old, bg):
    end = path["last"]["a_publications"]
    before = old["approved_checked_through"][str(seed)]
    assert path["first"]["a_publications"] == before + 1
    owners = {}
    for sample in path["a_samples"]:
        assert 22 not in sample["banks"]
        owners[sample["a_publication"]] = use_slots(sample["a_uses"], old["assignments"])
    last = {f"3/{i}": max(n for n, row in owners.items() if f"3/{i}" in row) for i in range(1,16)}
    b_owners = use_slots(bg, bg)
    assert len(b_owners) == 15 and all(i.startswith("2/") for i in b_owners)
    epochs = {}
    for carry in (-1, 0, 1):
        steps = [r for r in progression(audit.maincpu, seed, carry) if before < a_frontier(r[1]) <= end]
        assert steps and all(r[4] == 6 and not r[-1] for r in steps)
        epochs[carry] = {"a_and_b_start": [a_frontier(steps[0][1]), steps[0][3]],
                         "a_and_b_end": [a_frontier(steps[-1][1]), steps[-1][3]],
                         "active_sunset_rows": [6], "reloads": []}
    bank1a = [s["a_publication"] for s in path["a_samples"] if 26 in s["banks"]]
    assert bank1a and max(bank1a) < end
    assert not any(key.startswith("3/") for key in owners[end])
    return {"last_L3_consumer": last, "consumer_free_after": {i: n + 1 for i,n in last.items()},
            "endpoint_A_owners": owners[end], "B_owners_protected": b_owners,
            "last_bank1a": max(bank1a), "sunset_carry_paths": epochs,
            "L3_14_owner": "late terrain only; retain 0273 native destination-owner gate",
            "L3_reassignments": {}}


def pixel_mask(audit, grids, camera, population):
    a, _, ax, ay, bx, by = visible(audit, camera)
    names, uses = pixel_uses(audit, grids, camera, a, ax, ay, bx, by)
    return np.isin(uses, [i for i, name in names.items() if name in population])


def previews(audit, grids, rows, model, population, bg, path):
    view = model["assignments"] | bg
    picks = {}
    for x in sorted(rows)[::8]:
        row = rows[x]
        for y in (96, 144, 192, 240, 272):
            camera = pose(audit, FIRST, row, y)
            pixels = int(pixel_mask(audit, grids, camera, population).sum())
            if pixels:
                picks[(x,y)] = pixels, camera
    best_count, best = max(picks.values(), key=lambda v: v[0])
    assert best_count > 0
    end = dict(path["last"])
    end["a_scroll"] = [end["a_scroll"][0], 256]
    end["b_scroll"] = [end["b_scroll"][0], 256]
    last_before = path["a_samples"][0]["a_publication"]
    before = pose(audit, FIRST, rows[min(rows)], 240)
    assert before["a_publications"] == last_before
    details = {}
    for key, camera, title in (
        ("continuity", before, "Midpoint 59 continuity · inherited palette"),
        ("incoming_ground", best, "Incoming bank-$07 ground · existing L0 payloads"),
        ("midpoint60", end, "Midpoint 60 · same late-exterior palette"),
    ):
        source, native = render(audit, grids, camera, model["palettes"], view)
        assert not np.any(np.all(native == (236, 28, 165), axis=2))
        info = [("Original arcade", "Matched source terrain", source),
                ("Genesis · adopted allocation", "Row 6 · unchanged CRAM words", native)]
        for scale in (1, 2):
            write_sheet(OUT / f"{key}_{scale}x.png", info, title, camera, scale)
        details[key] = {"pose": camera, "incoming_pixels": int(pixel_mask(audit, grids, camera, population).sum())}
    return details


def main():
    audit = Audit()
    OUT.mkdir(parents=True, exist_ok=True)
    old, check59, source59 = adopt(audit)
    print("Adopted Tighe's complete approved 0273 candidate.", flush=True)
    _, ids, ga, gb = locate_usage(audit, read(REGIONS))
    grids = ({i: label(k) for k, i in ids.items()}, ga, gb)
    terrain, backgrounds, paths, columns, rows = interval(
        audit, read(CONSTRAINTS), ga, grids[0], left=LEFT, right=RIGHT)
    bg, _, _, _ = indexed_roles(backgrounds, source59["adopted_interval_configurations"]["6"])
    preceding = set(check59["terrain"])
    incoming = {n:t for n,t in terrain.items() if n not in preceding and t["arcade_by_pen"]}
    assert len(incoming) == 11
    assert terrain.keys() <= old["assignments"].keys()
    added = usage_coverage(audit, old, incoming)
    checks = {s: summarize_path(audit, int(s), path, old, bg) for s,path in paths.items()}
    markers = read(OUT.parent.parent / "r3s1_pc090oj_color_audit" / "marker_corpus.json")
    ring_records = {int(seed) + (sample["a_publication"] + local) // 64
                    for seed, path in paths.items() for sample in path["a_samples"] for local in range(64)}
    arm_markers = {0x67, 0x4C, 0x55}
    assert sha256(audit.maincpu).hexdigest() == markers["maincpu_sha256"]
    assert all(entry["marker"] not in arm_markers for r in sorted(ring_records)
               for entry in markers["backing_records"][str(r)])
    save(OUT / "requirements.json", {"normalized_center_x": [LEFT, RIGHT], "source_columns": {
         r:sorted(c) for r,c in columns.items()}, "terrain": terrain, "seeds": paths,
         "incoming": incoming, "full_bank09_background": backgrounds,
         "full_retained_ring_backing_records": sorted(ring_records),
         "mode8_arm_marker_matches": []})
    print("Saved three independent seed inventories and bank-$07 payload proof.", flush=True)

    palettes = old["palettes"]
    assigned = {name:old["assignments"][name] for name in terrain}
    depth = check_static(terrain, assigned, palettes)
    source_words = {p:int(rows[7]["arcade_xbgr555"], 16)
                    for (bank,p), rows in arcade_palette(audit.maincpu).items() if bank == 9}
    background_depth = check_static(dict(recount(backgrounds, source_words, {"assignments": bg})), bg, palettes)
    assert all(result["status"] == "accepted" for result in (*depth.values(), *background_depth.values()))
    new_quality = contrast(incoming, {n:assigned[n] for n in incoming}, palettes)
    assert new_quality["clear_order_inversions"] == 0
    revised = read(JOINT / "joint.json")
    joint_survivors = {n:assigned[n] for n in terrain if n in revised["assignment_delta"]}
    shade = {bank:contrast(terrain, {n:a for n,a in joint_survivors.items() if
            terrain[n]["source_palette_bank"] == bank}, palettes) for bank in (7,8,26)}
    assert all(q["clear_order_inversions"] == 0 for q in shade.values())
    stop = {s:p["last"]["a_publications"] for s,p in paths.items()}
    comparison = previews(audit, grids, rows, old, incoming, bg, paths[str(FIRST)])
    result = {
        "status": "verified_offline_ordinary_path", "continuous_through": stop,
        "palettes": palettes, "incoming_use_payloads": added, "retained_assignments_changed": {},
        "new_physical_encodings": 0, "new_graphics_bytes": 0, "palette_word_changes": {},
        "independent_depth": {"A": depth, "B": background_depth}, "incoming_shade_order": new_quality,
        "retained_joint_shade_order": shade, "shared_cave_exterior_separations": 64,
        "ownership_by_seed": checks, "checkpoint_initialization": old["staging"]["checkpoint"],
        "preview_witnesses": comparison,
        "deferred": ["exceptional mixed bank-$09/$0A reversal", "arbitrarily accumulated Layer B skew",
                     "runtime native destination-owner integration and gameplay confirmation"],
    }
    save(OUT / "result.json", result)
    print("Verified through", stop, flush=True)


if __name__ == "__main__":
    main()
