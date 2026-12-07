#!/usr/bin/env python3
"""Verify the approved R3-S1 terrain mappings through source event 4."""
from hashlib import sha256

import numpy as np

from audit_round1_phase1_plane_a import reconstruct_segment
from verify_selector0_native_strips import collision_word
from compile_pc080sn_genesis import STREAM, decode_stage_records
from extend_r3s1_midpoint_60_61 import (
    Audit, BASELINE, CONSTRAINTS, OUT as PRIOR, REGIONS, a_frontier, arcade_palette,
    archived_background, background_palette, check_preceding_artifacts, check_static,
    contrast, encoded_payload, interval, label, locate_usage, pose, progression, read,
    render, save, use_slots, verify_payload, visible, write_sheet,
)
from extend_r3s1_midpoint_56_57 import OFFSET
from fit_r3s1_midpoint_59_materials import adopted_payloads, assignments

OUT = PRIOR.parent / "midpoint_61_to_exit"
FIRST, LAST = 46, 61
SEEDS = (46, 50, 52, 57)


def terminal_rows(mc, seed, carry=0):
    """Keep the event-4 crossing tick with A committed and B frozen."""
    for row in progression(mc, seed, carry):
        yield row
    live, ax, bx, bn, sky, _ = row
    assert live == LAST and a_frontier(ax + 1) == (LAST - seed) * 64
    yield live + 1, ax + 1, bx, bn, sky, False


def endpoint_evidence(audit):
    mc = audit.maincpu
    records = {r["segment"]: r for r in decode_stage_records(mc, FIRST)}
    last, incoming = records[LAST], records[LAST + 1]
    assert mc[STREAM + last["stream_offset"]:STREAM + incoming["stream_offset"]] == b"\x00\x04"
    assert all(records[r]["selector"] == 0 and not records[r]["events"] for r in range(FIRST, LAST))
    assert mc[0x5073A + LAST + 1] == LAST + 1
    for pc, opcodes in {
        0x3A7D2: "0c6d000710e866203b6d013e1242",
        0x501FA: "6100004c610000ba610000c8610001d4610002ee6100032a",
        0x51096: "4eb9000556504eb900055ad64eb900059de8",
        0x52C20: "00052c40",
        0x52C40: "fff70000",
        0x53F0C: "3b7c000710e8",
        0x558F8: "33c00010d0a8526d013e",
        0x55B46: "0c6d000010a866000066",
        0x55854: "0c6d0001020c670c",
        0x5128E: "0c6d00d810be6530",
    }.items():
        want = bytes.fromhex(opcodes)
        assert mc[pc:pc+len(want)] == want, (hex(pc), mc[pc:pc+len(want)].hex())
    assert all(mc[0x5073A+s] == s for s in SEEDS)
    exit_cells = []
    for cell in reconstruct_segment(mc, audit.pixels.tobytes(), LAST, "A"):
        word = collision_word(mc, cell)
        if word & 0x7f == 0x7e:
            exit_cells.append({"column": cell.segment_column, "row": cell.world_row,
                               "collision_word": f"0x{word:04X}",
                               "descriptor": f"0x{cell.descriptor:04X}"})
    assert {(c["column"], c["row"]) for c in exit_cells} == {(x,y) for x in range(60,64) for y in range(28,32)}
    paths = {}
    for seed in SEEDS:
        paths[seed] = {}
        for carry in (-1, 0, 1):
            rows = list(terminal_rows(mc, seed, carry))
            prior, final = rows[-2:]
            assert prior[2:5] == final[2:5] and final[4] == 7
            cameras = [pose(audit, seed, row, 112) for row in (prior, final)]
            for camera in cameras:
                end = camera["b_seed_descriptor"] * 16 + camera["b_publications"] + 63
                assert end == 2335
                camera["B_last_resident_source_column"] = end
            paths[seed][carry] = dict(zip(("before_event", "event_hold"), cameras))
    return {"arcade_maincpu_sha256": sha256(mc).hexdigest(),
            "last_backing_record": last | {"descriptor_rom_address": STREAM + last["stream_offset"],
                                            "event_rom_address": STREAM + last["stream_offset"] + 1},
            "next_initializer": incoming | {"descriptor_rom_address": STREAM + incoming["stream_offset"],
                                               "seed_table_rom_address": 0x5073A + LAST + 1},
            "exit_collision_cells": exit_cells, "reference_final_cameras": paths,
            "consumer_paths": {
                "scroll_update": ["0x051096", "0x05109C", "0x0510A2"],
                "event_4_input_and_collision": ["0x05126E", "0x052B4A", "0x052C40", "0x053E22", "0x053F0C"],
                "subround_reentry": ["0x03A7D2", "0x03A7DA", "0x03A62A", "0x04527E", "0x045316", "0x0501E2"],
                "seed_and_initial_publication": ["0x050248", "0x0502BA", "0x0502CC", "0x0503DC", "0x0504FA", "0x05053A"],
            }}


def capture(audit, grids, camera, palettes, mapping, stem, title):
    source, native = render(audit, grids, camera, palettes, mapping)
    assert not np.any(np.all(native == (236, 28, 165), axis=2))
    info = [("Original arcade", f"Source sunset row {camera['bank9_row']}", source),
            ("Genesis · offline candidate", "Adopted 0275 CRAM words and indexed art", native)]
    for scale in (1, 2):
        write_sheet(OUT / f"{stem}_{scale}x.png", info, title, camera, scale)
    a, b, *_ = visible(audit, camera)
    return {"pose": camera, "fortress_pixels": int(np.count_nonzero(a >> 4 == 19)),
            "visible_B_bank09_pixels": int(np.count_nonzero((a == 0) & (b >> 4 == 9))),
            "visible_B_bank0A_pixels": int(np.count_nonzero((a == 0) & (b >> 4 == 10)))}


def exposure(audit, camera):
    a, b, *_ = visible(audit, camera)
    sky = int(np.count_nonzero((a == 0) & (b >> 4 == 9)))
    cave = int(np.count_nonzero((a == 0) & (b >> 4 == 10)))
    return sky, cave, int(np.count_nonzero(a >> 4 == 19))


def main():
    audit = Audit()
    OUT.mkdir(parents=True, exist_ok=True)
    sources = {name: sha256((PRIOR / name).read_bytes()).hexdigest()
               for name in ("result.json", "requirements.json", "fortress_additional_4bpp.bin")}
    approved = read(PRIOR / "result.json")
    adopted_path = PRIOR.parent / "midpoint_59_60" / "adopted_midpoint59.json"
    adopted = read(adopted_path)
    previous = check_preceding_artifacts()
    assert previous == adopted["preceding_preservation"]
    verify_payload((PRIOR / "fortress_additional_4bpp.bin").read_bytes(),
                   approved["payload"]["new_payload_offsets"])
    assert len(approved["new_fortress_assignments"]) == 39
    assert len(approved["returning_B_assignments"]) == 562
    save(OUT / "adoption.json", {"human_visual_approval": "0276 explicitly approves 0275 fortress colors",
         "approved_source_files_sha256": sources, "continuous_through_midpoint61": approved["continuous_through"],
         "configurations": approved["configurations"], "A_assignments": approved["A_assignments"],
         "sky_B_assignments": approved["sky_B_assignments"], "returning_B_assignments": approved["returning_B_assignments"],
         "fortress_payload": approved["payload"], "returning_B_payloads": approved["reused_cave_B_payloads"],
         "writers": approved["writers"], "preceding_preservation": previous})
    end = endpoint_evidence(audit)
    save(OUT / "endpoint_evidence.json", end)
    print("Adopted 0275 and saved event-4 A/B frontiers.", flush=True)
    _, ids, ga, gb = locate_usage(audit, read(REGIONS))
    grids = ({i: label(k) for k, i in ids.items()}, ga, gb)
    final_x = list(terminal_rows(audit.maincpu, FIRST))[-1][1]
    terrain, background, paths, columns, _ = interval(
        audit, read(CONSTRAINTS), ga, grids[0], left=7936, right=final_x + OFFSET + 1,
        include_bank10=True, seeds=SEEDS, forward_rows=terminal_rows)
    sky = {name: t for name, t in background.items() if t["source_palette_bank"] == 9}
    cave = {name: t for name, t in background.items() if t["source_palette_bank"] == 10}
    for seed, last in approved["continuous_through"].items():
        assert paths[seed]["first"]["a_publications"] == last + 1
    new_a = sorted(terrain.keys() - approved["A_assignments"].keys())
    new_b = sorted(cave.keys() - approved["returning_B_assignments"].keys())
    save(OUT / "requirements.json", {"seeds": paths, "A_source_columns": {r: sorted(c) for r,c in columns.items()},
         "terrain": terrain, "B_sunset": sky, "B_returning_cave": cave,
         "additional_A_uses": new_a, "additional_B_uses": new_b})
    print(f"Saved {len(terrain)} A, {len(sky)} sunset and {len(cave)} returning cave uses. "
          f"Beyond 0275: {len(new_a)} A, {len(new_b)} B.", flush=True)
    baseline = read(BASELINE / "result.json")["early_trial_configurations"]["entry-46"]
    index = read(BASELINE / "index_trial.json")["physical_mappings"]
    shared = read(OUT.parent / "midpoint_51_52_requirements.json")["shared_pattern_pens_to_keep_separate"]
    assert len(shared) == 64 and all(index[h][p] != index[h][q] for h, pairs in shared.items() for p, q in pairs)
    cave_map, cave_cases, _ = archived_background(cave, index, baseline)
    old_a = adopted["assignments"] | approved["A_assignments"]
    a_map = {n: old_a[n] for n in terrain.keys() & old_a.keys()}
    for n in terrain.keys() - a_map.keys():
        if not terrain[n]["arcade_by_pen"]:
            a_map[n] = {"line": 0, "pen_to_index": {"0": 0}}
    fortress_roles = {}
    for ass in approved["new_fortress_assignments"].values():
        for pen, slot in ass["pen_to_index"].items():
            assert fortress_roles.setdefault(pen, slot) == slot
    new_fortress = {n: terrain[n] for n in terrain.keys() - a_map.keys()}
    assert all(t["source_palette_bank"] == 19 for t in new_fortress.values())
    a_map.update(assignments(new_fortress, fortress_roles, 3))
    assert a_map.keys() == terrain.keys()
    sky_map = approved["sky_B_assignments"]
    assert sky.keys() == sky_map.keys()
    sky_slots = {int(p): i for ass in sky_map.values() for p, i in ass["pen_to_index"].items() if int(p)}
    for n, ass in cave_map.items():
        if n in approved["returning_B_assignments"]:
            assert ass == approved["returning_B_assignments"][n]
    # Re-encode every covered tile as a transparency and payload-identity check.
    mapping = a_map | sky_map | cave_map
    hashes = {n: sha256(encoded_payload(audit, int(n.split("/")[1],16), ass["pen_to_index"])).hexdigest()
              for n, ass in mapping.items()}
    baseline_b_hashes = {n: sha256(encoded_payload(audit, int(n.split("/")[1],16),
                                                 ass["pen_to_index"])).hexdigest()
                         for n, ass in baseline["assignments"].items() if n in cave}
    assert all(hashes[n] == h for n,h in baseline_b_hashes.items())
    for n, digest in approved["payload"]["use_to_payload_sha256"].items():
        if n in hashes:
            assert hashes[n] == digest
    known = set(approved["payload"]["use_to_payload_sha256"].values()) | set(baseline_b_hashes.values())
    known.update(read(OUT.parent / "preferred_exterior_l0" / "indexed_mappings.json")["payload_byte_offset"])
    known.update(read(OUT.parent / "midpoint_58_59" / "result.json")["graphics_payload"]["new_payload_offsets"])
    known.update(read(OUT.parent / "midpoint_59_joint_materials" / "joint.json")["payload"]["use_to_payload_sha256"].values())
    known = adopted_payloads(audit, {}, known)
    extra_payloads = {}
    for n in new_fortress:
        if hashes[n] not in known:
            extra_payloads[hashes[n]] = encoded_payload(audit, int(n.split("/")[1], 16), a_map[n]["pen_to_index"])
    offsets = {h: 32 * i for i, h in enumerate(sorted(extra_payloads))}
    binary = b"".join(extra_payloads[h] for h in offsets)
    verify_payload(binary, offsets)
    (OUT / "additional_4bpp.bin").write_bytes(binary)
    checks = {}
    for row in (6, 7):
        palette = approved["configurations"][str(row)]
        modeled, sky_check = background_palette(arcade_palette(audit.maincpu), sky, sky_map, sky_slots, palette, row)
        assert modeled == palette
        foreground_depth = check_static(terrain, a_map, palette)
        cave_depth = check_static(cave_cases, cave_map, palette)
        fortress = {n: t for n, t in terrain.items() if t["source_palette_bank"] == 19}
        fortress_shades = contrast(fortress, {n: a_map[n] for n in fortress}, palette)
        foreground_shades = contrast(terrain, a_map, palette)
        cave_shades = contrast(cave_cases, cave_map, palette)
        assert all(c["status"] == "accepted" for c in (*foreground_depth.values(), *cave_depth.values()))
        assert fortress_shades["clear_order_inversions"] == cave_shades["clear_order_inversions"] == 0
        checks[row] = {"fortress_shade_order": fortress_shades, "A_depth": foreground_depth, "B_0A_depth": cave_depth, "B_09": sky_check,
                       "A_shade_order": foreground_shades, "B_0A_shade_order": cave_shades}
    save(OUT / "result.json", {"configurations": approved["configurations"], "assignments": mapping,
         "payload_sha256_by_use": hashes, "new_payload_offsets": offsets, "new_graphics_bytes": len(binary),
         "continuous_through": {s: p["last"]["a_publications"] for s,p in paths.items() if int(s) != 57},
         "terminal_checkpoint_57_only": [paths["57"][where]["a_publications"] for where in ("first", "last")],
         "additional_assignments": {n: mapping[n] for n in new_a + new_b},
         "checks": checks, "palette_word_changes": {}, "conservative_entry_consumers": use_slots(mapping, mapping),
         "writers": approved["writers"], "shared_cave_exterior_patterns_verified": len(shared)})
    print("Saved unchanged palettes, provenance and checked final assignment results.", flush=True)
    stored = read(PRIOR / "preview_witnesses.json")
    previews = {"midpoint61_continuity": (stored["midpoint61"]["pose"], "Approved midpoint 61 · continuity")}
    choices = []
    for seed in SEEDS:
        final = end["reference_final_cameras"][seed][0]["event_hold"]
        for y in range(0, 216, 8):
            view = final | {"a_scroll": [final["a_scroll"][0], y], "b_scroll": [final["b_scroll"][0], y]}
            choices.append((exposure(audit, view), view))
    mix = [c for c in choices if c[0][0] and c[0][1]]
    if mix:
        previews["last_mixed_background"] = (max(mix, key=lambda c: min(c[0][:2]))[1],
                                             "Final retained B · bank $09 and $0A")
    if "last_mixed_background" not in previews:
        previews["checkpoint_background_overlap"] = (stored["checkpoint_background_overlap"]["pose"],
                                                      "Approved checkpoint overlap · banks $09 and $0A")
    final = end["reference_final_cameras"][FIRST][0]["event_hold"]
    previews["last_terrain"] = (final, "Event 4 · last eligible terrain, representative vertical pose")
    fort = max((c for c in choices if c[1]["seed_cursor"] == FIRST), key=lambda c: c[0][2])
    previews["final_fortress"] = (fort[1], "Fortress · terminal aperture")
    witnesses = {n: capture(audit, grids, cam, approved["configurations"][str(cam["bank9_row"])],
                            mapping | approved["A_assignments"] | approved["returning_B_assignments"], n, title)
                 for n, (cam, title) in previews.items()}
    save(OUT / "preview_witnesses.json", witnesses)
    assert witnesses["last_terrain"]["visible_B_bank09_pixels"] > 0
    assert any(v["visible_B_bank09_pixels"] and v["visible_B_bank0A_pixels"] for v in witnesses.values())
    terminal_slots = use_slots(mapping, mapping)
    assert "3/13" not in terminal_slots and "3/14" in terminal_slots
    assert all(all(not set(sample["banks"]) & {22, 26} for sample in p["a_samples"]) for p in paths.values())
    assert [paths[str(s)]["reference_sky_rows"] for s in SEEDS] == [[7], [7], [7], [6, 7]]
    assert all(any(f"2/{i}" in terminal_slots for i in indices) for indices in ([1, 2, 3], [13, 14, 15]))
    sunset_events = {}
    for seed in SEEDS:
        sunset_events[seed] = {}
        for carry in (-1, 0, 1):
            sunset_events[seed][carry] = [
                pose(audit, seed, row, 112) for row in terminal_rows(audit.maincpu, seed, carry)
                if row[-1] and a_frontier(row[1]) >= paths[str(seed)]["first"]["a_publications"]
            ]
            assert [p["bank9_row"] for p in sunset_events[seed][carry]] == ([7] if seed == 57 else [])
    save(OUT / "ownership.json", {
        "terminal_geographical_palette_writes": {},
        "L0": "authored Test 2.0 exterior ground",
        "L1": "reserved for sprites",
        "L2": "bank-$09 original sunset owner; no release before exit",
        "L3": "approved fortress and returning bank-$0A; index 13 remains unused",
        "fire_destination_guard": approved["writers"]["fire_L3_14"],
        "atomic_commit": approved["writers"]["owner_commit"],
        "checkpoint_contract": approved["writers"]["checkpoint"],
        "checkpoint_preservation": previous,
        "sky_events_in_terminal_span": sunset_events,
        "R3S2": "Select record 62 owner and its palette, seed A and B independently, and commit their native "
                "graphics, names, scroll and writer ownership before first presentation. Expire pending R3-S1 writes at reentry.",
        "deferred": "exceptional mixed-background reversal and accumulated independent B publication skew",
    })


if __name__ == "__main__":
    main()
