#!/usr/bin/env python3
"""Original arcade R3-S1 sprite census from source-selected components."""
from collections import Counter, defaultdict
from functools import cache
from html import escape
from struct import unpack_from
import csv
import json
import sys

import audit_r3s1_layer_a as prior
import compositor_vm as vm

ROOT = prior.ROOT
OUT = ROOT / "analysis/graphics_optimizer/r3s1_pc090oj_color_audit"
ACTORS = ROOT / "analysis/actor_decompilation"
COMBINED = OUT.parent / "r3s1_combined_tile_color_audit"
WORKLOAD = OUT.parent / "pc090oj_gameplay_workload_manifest.json"
ROM = vm.MAINCPU
FIRST, LAST = 46, 61
FIRE_ROWS = {0x46E: 0x54688, 0x46F: 0x54690, 0x47B: 0x54698, 0x47C: 0x546A0}
FINGERPRINTS = {"maincpu_sha256": prior.graphics.sha(ROM),
                "pc090oj_sha256": prior.graphics.sha(vm.PC090OJ)}


def save(path, value):
    target = OUT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    prior.atomic_write(target, json.dumps(value, separators=(",", ":")) + "\n")


def read(path):
    return json.loads(path.read_text())


def tsv(name):
    with (ACTORS / name).open() as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def number(value):
    return int(value, 0)


def word(addr):
    return vm.be16(addr)


@cache
def palette(nibble, index):
    pool_address = 0x03BA88 + 2 * 32 + nibble
    slot = ROM[pool_address]
    address = 0x04FD02 + slot * 32 + index * 2
    return {"bank": 0x30 + nibble, "index": index,
            "clcs_byte_address": 0x200000 + (0x30 + nibble) * 32 + index * 2,
            "pool_selector_address": pool_address, "pool_index": slot,
            **prior.color(word(address), address)}


@cache
def used_indexes(code):
    assert 0 <= code < len(vm.PC090OJ) // 128
    return {p: n for p, n in sorted(Counter(p for line in vm.decode_tile(code) for p in line).items())
            if p != 0}


def piece(code, x, y, flip_x, flip_y, nibble, component):
    return {"tile": code, "rom_byte_offset": code * 128, "x": x, "y": y,
            "flip_x": flip_x, "flip_y": flip_y, "bank": 0x30 + nibble,
            "component": component, "nonzero_pixel_counts": used_indexes(code)}


def signed9(v):
    v &= 511
    return v if v <= 0x140 else v - 512


def program_frame(base, selector, animation, evidence, nibble=None, budget=20, facing=1):
    address = vm.program_address(animation, selector)
    meta = {"base": base, "compositor": selector, "animation": animation,
            "program_rom_address": address, "evidence": evidence,
            "override_nibble": nibble}
    try:
        # The color vocabulary is invariant under actor-facing reflection.
        state = vm.ActorRenderState(base, animation, selector,
                                    palette_attr_27=0 if nibble is None else 0x40 | nibble,
                                    facing_02=facing, piece_budget=budget)
        components = vm.visible_pieces(state)
        pieces = [piece(p.tile & 0x1FFF, signed9(p.x), signed9(p.y), p.hflip, p.vflip,
                        p.palette, f"piece_{i}") for i, p in enumerate(components)]
    except (vm.SpecialCompositorProgram, ValueError, IndexError) as exc:
        return {**meta, "decode_status": "unresolved_program", "reason": str(exc)}
    return frame(meta, pieces)


def frame(meta, pieces):
    entries = sorted({p["bank"] * 16 + i for p in pieces for i in p["nonzero_pixel_counts"]})
    counts = {which: len({entry_color(k)[which] for k in entries})
              for which in ("arcade_xbgr555", "genesis_cram")}
    return {**meta, "decode_status": "decoded", "pieces": pieces, "entries": entries,
            "unique_colors_before_overlap_clip": counts}


def entry_color(k):
    return palette((k // 16) & 15, k & 15)


def split_numbers(value):
    return [number(n) for n in value.split(";") if n]


def body_table(name, component):
    rows = {}
    for row in tsv(name):
        pcs = []
        start = number(row["record_start"])
        for i in range(4):
            code, x, y, control = unpack_from(">HbbH", ROM, start + 6 * i)
            # A zero word emits a blank and leaves the source pointer in place.
            if not code:
                break
            pcs.append(piece(code & 0x1FFF, x, y, bool(control & 0x4000),
                             bool(control & 0x8000), control & 15, component))
        assert [q["tile"] for q in pcs] == split_numbers(row["cells"]), row
        rows[int(row["slot"])] = (row, pcs)
    return rows


def player_frames():
    torso = body_table("h24_player_frame_cells.tsv", "torso")
    legs = body_table("h24_player_leg_cells.tsv", "legs")
    for row in tsv("h24_player_fullbody_pairings.tsv"):
        upper, lower = int(row["torso_slot"]), int(row["leg_slot"])
        u, up = torso[upper]
        l, low = legs[lower]
        yield frame({"pair_index": int(row["pair_index"]), "torso_slot": upper, "leg_slot": lower,
                     "pose_table": number(row["pose_table_a3"]), "animation": int(row["anim_index"]),
                     "component_record_starts": [number(r["record_start"]) for r in (u, l)],
                     "evidence": "H24 source-selected full body pairing"}, up + low)


def weapons():
    frames = defaultdict(list)
    for row in tsv("h24_player_weapon_cells.tsv"):
        if row["valid_code"] != "Y" or row["frame_index"] == "69":
            continue
        key = (row["weapon_id"].split(":")[-1], int(row["frame_index"]),
               number(row["selector_a12fa"]), number(row["source_table"]))
        frames[key].append(piece(number(row["cell_code"]), int(row["x_off"]), int(row["y_off"]),
                                 row["flip"] == "H", row["flip"] == "V",
                                 int(row["palette_nibble"]), "equipped"))
    for (weapon, animation, state, table), parts in sorted(frames.items()):
        timed = any(p["tile"] in FIRE_ROWS for p in parts)
        for phase in (range(4) if timed else (None,)):
            remapped = []
            for p in parts:
                address = FIRE_ROWS.get(p["tile"])
                if address is None:
                    remapped.append(p)
                else:
                    selected = word(address + 2 * phase)
                    remapped.append({**piece(selected, p["x"], p["y"], p["flip_x"], p["flip_y"],
                                            p["bank"] & 15, p["component"]),
                                     "source_tile_before_phasing": p["tile"],
                                     "phase_rom_address": address + 2 * phase})
            yield weapon, frame({"animation": animation, "torso_slot": animation, "source_table": table,
                                 "weapon_state": state, "fire_phase": phase,
                                 "phase_ticks": 2 if timed else None,
                                 "evidence": "$054598 selects adjusted torso slot; $054602 cycles fire tiles"},
                                remapped)


def schedule(record):
    cursor = record + 1
    block = (cursor - 3) >> 1
    start = 0x04A104 + block * 40
    slots = []
    for slot in range(5):
        address = start + slot * 8
        kind, family, cv, reward, timer, marker = unpack_from(">BBBBHH", ROM, address)
        variant, comp = cv >> 4, cv & 15
        assert family != 2
        template = (0x045562 if variant else 0x045502) + family * 8
        nibble = ROM[0x04573A + family]
        assert nibble == ROM[0x045782 + family]
        slots.append({"slot": slot, "schedule_address": address, "family": family,
                      "class": kind, "compositor": comp, "variant": variant, "reward": reward,
                      "timer": timer & ~1, "timer_option_bit": timer & 1, "marker_word": marker,
                      "template": template, "base": word(template), "animation": ROM[template + 3],
                      "nibble": nibble})
    return slots


# Ground, airborne, authored attack branches, and independent parent/child lifecycles.
FIELD_GROUND = {
    0: (0x47160, (26, 27)), 1: (0x47182, tuple(range(38, 42))),
    3: (0x471E8, (95, 97, 104, 181)), 4: (0x47218, (0xC9, 0xCB)),
    6: (0x4723C, (0xDF, 0xE2)), 8: (0x47260, (0x55, 0x56)),
    11: (0x4733E, (0xB5, 0xB8)),
}
FIELD_AIR = {
    0: (0x474EE, 4, 23), 1: (0x47530, 6, 35), 3: (0x475AC, 10, 95),
    4: (0x475BA, 0, 0xC9), 6: (0x475E2, 0, 0xDD),
    8: (0x475FA, 0, 0x4D), 11: (0x4765C, 0, 0xB5),
}
FIELD_ATTACK = {
    0: [(0x42FB0, 6, 23, "default")],
    1: [(0x430B8, 8, 35, "default")],
    3: [(0x43044, 16, 95, "four directions at +0B, four steps each")],
    4: [(0x430F0, 6, 0xC9, "default")],
    6: [(0x43122, 6, 0xDD, "+21 & 6 == 0"),
        (0x431EE, 6, 0xDD, "+21 & 6 == 4, wind-up"),
        (0x431F4, 6, 0xDD, "+21 & 6 == 4, return")],
    8: [(0x432B6, 10, 0x4D, "+21 bit 2 clear"), (0x432CA, 10, 0x4D, "+21 bit 2 set")],
    11: [(0x4338A, 5, 0xB5, "default")],
}
CONTACT_FAMILIES = {0, 4, 6, 8, 11}
DEATH_SELECTORS = tuple(11 + value for value in ROM[0x40DCE:0x40DD8])
BURST_SELECTORS = tuple(range(0x9D, 0xA1))


def exact_slot_frame(base, comp, selector, evidence, nibble=None, budgets=(10, 19)):
    frame_data = program_frame(base, comp, selector, evidence, nibble, budget=budgets[0])
    assert frame_data["decode_status"] == "decoded", frame_data
    for budget in budgets[1:]:
        wider = program_frame(base, comp, selector, evidence, nibble, budget=budget)
        assert wider.get("pieces") == frame_data["pieces"], (frame_data, wider)
    return {**frame_data, "physical_slot_piece_budgets": list(budgets)}


def field_frames(slot):
    family = slot["family"]
    sources = defaultdict(lambda: defaultdict(list))

    def add(state, pc, values, condition):
        for value in values:
            route = {"address": pc, "condition": condition}
            if route not in sources[value][state]:
                sources[value][state].append(route)

    # Field constructor selectors are parked by $041E38. When materialized,
    # $041332 dispatches immediately and the live path supplies a selector.
    if family == 1:
        add("initial", 0x04751E, [ROM[0x047531] + 35],
            "First airborne update via $0473D4/$0474F8 starts at table index 1")
    addr, selectors = FIELD_GROUND[family]
    add("ground", addr, selectors, "Ground movement states at $047140")
    addr, count, base = FIELD_AIR[family]
    if family == 3:
        for phase in range(4):
            offset = phase * 2
            add("airborne", addr + offset, (base + v for v in ROM[addr + offset:addr + offset + 4]),
                f"+0B={phase}; clock bits 3–4; later phases require retained attack direction")
    else:
        values = ROM[addr:addr + count] if count else range(3 if family == 11 else 4)
        add("airborne", addr, (base + v for v in values), "Airborne clock/counter selector")
    if family == 8:
        add("special_motion", 0x468C8, (0x4D + v for v in ROM[0x468C8:0x468CF]),
            "$040928 enters state 17; initial +0E=$1A, subsequent counter indexes 0–6 by +0E >> 2")
    for address, length, bias, condition in FIELD_ATTACK[family]:
        add("attack", address, (v + bias for v in ROM[address:address + length]), condition)
    if family == 6:
        add("attack", 0x4313A, [0xE1], "+21 & 6 == 2")
        # Holding phase at $0431A2 keeps the last wind-up selector.
        add("attack", 0x431A2, [0xE3], "+21 & 6 == 4, fixed hold")
        add("attack", 0x431FA, range(0xE8, 0xEB),
            "+21 & 6 == 6; global bit 1 overrides global bit 2")
    for selector, routes in sorted(sources.items()):
        yield {**exact_slot_frame(slot["base"], slot["compositor"], selector,
                                  "$041E30/$03D054 with template palette override", slot["nibble"]),
               "source_routes_by_state": routes}
    for selector in BURST_SELECTORS:
        yield {**exact_slot_frame(0x0275, 0, selector, "$04736A → $0447F0 → $040DD8",
                                  slot["nibble"]),
               "source_routes_by_state": {"environmental_burst": [
                   {"address": 0x040DD8, "condition": "+39 set by third empty floor read"}]}}


def field_effect_frames(routes):
    for state, base, selectors, pc in routes:
        for selector in selectors:
            yield {**exact_slot_frame(base, 0, selector, pc, budgets=(1,)), "lifecycle_state": state}


def entity(eid, frames, origin, coverage, **extra):
    fs = list(frames)
    keys = sorted({k for f in fs for k in f.get("entries", [])})
    duplicates = {}
    for encoding in ("arcade_xbgr555", "genesis_cram"):
        by_word = defaultdict(list)
        for key in keys:
            by_word[entry_color(key)[encoding]].append(key)
        duplicates[encoding] = {word: group for word, group in by_word.items() if len(group) > 1}
    data = {"schema": "arcade_color_audit_v1", "entity": eid, **FINGERPRINTS,
            "origin": origin, "frame_coverage": coverage, "frames": fs,
            "used_entries_across_decoded_frames": keys,
            "entries": {k: entry_color(k) for k in keys},
            "exact_word_sharing": duplicates,
            "frame_count": sum(f["decode_status"] == "decoded" for f in fs),
            "per_frame_max": max((f["unique_colors_before_overlap_clip"]["genesis_cram"]
                                  for f in fs if f["decode_status"] == "decoded"), default=0),
            "palette_state": "Round 3 full gameplay pool; per-piece or actor override as recorded",
            **extra}
    save(f"entities/{eid}.json", data)
    print(f"{eid}: {data['frame_count']}/{len(fs)} decoded frames, {len(keys)} CLCS entries", flush=True)
    return data


def hazard_frames(base, comp, selectors, sequence, evidence, cursors, *, budget=10,
                  visual_qualification=None):
    for selector in selectors:
        result = exact_slot_frame(base, comp, selector, evidence, budgets=(budget,))
        if visual_qualification:
            result["visual_qualification"] = visual_qualification
        yield {**result, "hazard_sequence": sequence, "candidate_live_cursors": cursors}


def hazard_positions(base, comp, seed_selector, selector, steps, sequence, evidence, cursors):
    seed = vm.visible_pieces(vm.ActorRenderState(base, seed_selector, comp, facing_02=1,
                                                piece_budget=10))
    state = vm.ActorRenderState(base, selector, comp)
    for step in steps:
        components = vm.reposition_round3_hazard(state, seed, step, cursors[0])
        pieces = [piece(p.tile & 0x1FFF, signed9(p.x), signed9(p.y), p.hflip, p.vflip,
                        p.palette, f"sat_{i}") for i, p in enumerate(components) if not p.hidden]
        result = frame({"base": base, "compositor": comp, "animation": selector,
                        "program_rom_address": vm.program_address(selector, comp),
                        "seed_selector": seed_selector, "position_step": step, "evidence": evidence,
                        "physical_slot_piece_budgets": [10], "candidate_live_cursors": cursors,
                        "hazard_sequence": sequence}, pieces)
        if not pieces:
            result["decode_status"] = "no_known_visible_pieces"
        yield result


def hazard_frame_is_retained(frame, cursor):
    starts = frame.get("candidate_live_cursors")
    return bool(starts and starts[0] < cursor <= frame.get("retained_through_live_cursor", LAST + 1))


def falling_water_frames():
    # Reuse the production decoder for the original 03C4D2 position programs.
    sys.path.insert(0, str(ROOT / "tools/translation"))
    from precompute_pc090oj_frame_table import decode_universal_special

    base = 0x01FC
    evidence = "$0465B2/$046790 → $0418A2/$04396A → $03D054"
    for selector in range(0x87, 0x90):
        meta = {"base": base, "compositor": 0, "animation": selector,
                "program_rom_address": vm.program_address(selector, 0),
                "hazard_sequence": "Falling-water stream · markers $4B/$57",
                "candidate_live_cursors": [50], "evidence": evidence,
                "visual_qualification": "recognizable_gameplay"}
        if selector not in (0x8A, 0x8C):
            yield {**program_frame(base, 0, selector, evidence, budget=10), **meta}
            continue
        for step in (*range(8), 0x20):
            records = decode_universal_special(ROM, 0, selector, False, step)
            assert records is not None, (selector, step)
            pieces = [piece((base + delta) & 0x1FFF, x, y, bool(attr & 0x4000),
                            bool(attr & 0x8000), attr & 15, f"sat_{i}")
                      for i, (x, y, delta, attr, _, _) in enumerate(records)]
            result = frame({**meta, "position_step": step, "seed_selector": selector - 1,
                            "applies_actor_y_adjustment": True}, pieces)
            if not pieces:
                result["decode_status"] = "no_known_visible_pieces"
            yield result


def scripted_hazard_entities():
    # Cursor lists identify supported activation/placement neighborhoods. Later
    # retention is separately admitted as a conservative possibility in workloads.
    flame = 0x0224
    shaft = 0x09EA
    column = 0x0266
    torch = 0x00F4
    early = [54, 55, 56]
    gate = [56, 57]
    late = [59, 60, 61]
    kill_selectors = range(0x70, 0x74)
    retirement = "conditional_generic_retirement"
    yield entity("hazard.r3.01fc", falling_water_frames(), "$0465B2/$046790",
                 "source_decoded_visible_routes", base=0x01FC,
                 occupancy="Marker match required. Backing record 49 contains $4B/$57; "
                           "both actors were observed at cursor 50. Retention remains conservative.")
    kill_route = ("$043F52/$0448B2 → $040E0E; +08 starts at $FF, then wraps to zero. "
                  "One materialized slot until clear or replacement.")
    pairs = [
        (flame, 0, range(0x7B, 0x7F), "Pit flame · standard cycle",
         "$041940/$043E8E: $4C/$53; initial $7B also precedes the $52/$54/$55 cycles", early + [57]),
        (flame, 0, range(0x7F, 0x83), "Pit flame · markers $52/$54",
         "$04AFAE/$04AF48 → $041940/$043EC0; four clock phases after activation", [55, *gate]),
        (flame, 0, range(0x83, 0x87), "Pit flame · marker $55",
         "$04AF90/$041940/$043EB6; phase 3 of the encounter requires the $6F slot state", gate),
        (flame, 2, range(7, 11), "Pit flame · markers $67–$69",
         "$04AFAE/$0437A4 → $041602/$043EA4; mode 2, four clock phases", early),
    ]
    flame_frames = [f for route in pairs for f in hazard_frames(*route)]
    flame_frames.extend(hazard_frames(flame, 2, kill_selectors, "Base $0224 · markers $67/$68",
                                      "$041854 or $041752 → " + kill_route, [55, *gate],
                                      visual_qualification=retirement))
    yield entity("hazard.r3.0224", flame_frames,
                 "$04AF1A/$04AFAE and linked marker chains", "source_decoded_visible_routes", base=flame)

    shaft_routes = [
        (0, 0xF7, 0xF6, range(17), "Marker $6E–$70 seed and travel",
         "$04174A/$04391A → $03C674; $F7 seeds and $F6 moves exactly four entries in R3-S1", gate),
        (2, 0x27, 0x28, range(32), "Rising spike · markers $71/$72",
         "$04660A/$04661E or $043D44 → $0414FA/$04430C → $03C8BE", late),
    ]
    yield entity("hazard.r3.09ea", (f for comp, seed, selector, steps, seq, pc, cursors in shaft_routes
                                    for f in (*hazard_frames(shaft, comp, [seed], seq, pc, cursors),
                                              *hazard_positions(shaft, comp, seed, selector, steps, seq, pc, cursors))),
                 "$04AF1A and $04660A checkpoint branch", "source_decoded_visible_routes",
                 base=shaft, sat_residency={
                     "seed_full_entries": [0, 1, 2, 3], "position_entries": [0, 1, 2, 3],
                     "unmodified_parked_entries": [4, 5, 6, 7, 8, 9], "parked_y": 0x180,
                     "long_branch": "Round 2 or live cursor $62/$63; outside R3-S1",
                 },
                 occupancy="Conditional on marker match. $F6 never exposes the prior contents of entries 4 and 5 in R3-S1.")

    column_routes = [
        (0x75, 0x76, "Floor spears · marker $46", "$041A66/$04AFAE → $04430C/$03C830", early),
        (0x91, 0x92, "Marker $6C · $91 graphics and $92 position updates",
         "$043C6E → $041846/$044114/$03C75C; $0408 survives $041854. "
         "$03C8/$6D self-retires on this pair route.", [55, 56]),
    ]
    column_frames = [f for seed, selector, seq, pc, cursors in column_routes
                     for f in (*hazard_frames(column, 0, [seed], seq, pc, cursors),
                               *hazard_positions(column, 0, seed, selector, range(32), seq, pc, cursors))]
    # The backing-55 marker disappears when record 56 fully replaces the ring.
    # Allow one publication carrying the preceding update at live cursor 57.
    for pose in column_frames:
        if pose["animation"] in (0x91, 0x92):
            pose["retained_through_live_cursor"] = 57
            pose["visual_qualification"] = "visual_identity_unresolved"
    column_frames.extend(hazard_frames(column, 0, kill_selectors, "Base $0266 · markers $6C/$6D",
                                       "$041854 or $041752 → " + kill_route, [55, *gate],
                                       visual_qualification=retirement))
    yield entity("hazard.r3.0266", column_frames,
                 "$04AFAE and $043C6A/$043C82", "source_decoded_visible_routes", base=column)

    table = ROM[0x040FE0:0x04103A]
    torch_frames = [{**f, "schedule_table_steps": [i for i, value in enumerate(table) if value == selector]}
                    for selector in sorted(set(table))
                    for f in hazard_frames(torch, 0, [selector], "Swinging rope animation",
                                           "$04B118/$041BCA → $040F3C, 90-byte table at $040FE0", [55, 56],
                                           visual_qualification="recognizable_gameplay")]
    torch_frames.extend(hazard_frames(torch, 0, kill_selectors, "Outgoing slot with base $00F4",
                                      "$041854 or $041752 → " + kill_route, [55, *gate],
                                      visual_qualification=retirement))
    yield entity("hazard.r3.00f4", torch_frames, "$04B118/$041BCA → $041BEE",
                 "source_decoded_visible_routes", base=torch, selector_table_rom_address=0x040FE0,
                 selector_table_steps=len(table))

    child = 0x0D5C
    yield entity("hazard.r3.fire_child",
                 hazard_frames(child, 1, range(0xF0, 0xF3), "Parent-linked fire",
                               "$04160C/$0419A2 → $04354E → $042162/$042CE8", early + [57], budget=1),
                 "$04354E", "source_decoded_visible_routes", base=child,
                 occupancy="Free auxiliary slot required. Parent marker byte must still match and the child visibility byte must be clear.")

    yield entity("hazard.r3.0d06",
                 [program_frame(0x0D06, 2, 0x29, "$041484; reference for the record-63 markers")],
                 "$04AF0A", "reference_excluded_from_r3s1", base=0x0D06,
                 appearance_scope="r3s2_reference",
                 s1_state="The $73 hunter can be installed but remains parked.",
                 first_matching_backing_record=63)


def attack_frames():
    for selector in (*range(3), *range(4, 9)):
        address = 0x05DA5E + 24 * selector
        parts = []
        for i in range(4):
            code, x, y, control = unpack_from(">HbbH", ROM, address + 6 * i)
            if code:
                parts.append(piece(code & 0x1FFF, x, y, bool(control & 0x4000),
                                   bool(control & 0x8000), control & 15, "player_hit"))
        yield frame({"animation": selector, "program_rom_address": address,
                     "effect_mode": "short" if selector < 3 else "long",
                     "evidence": "$0547C0/$054810, activated by contact event type 0 at $05506C"}, parts)


def source_enemies():
    # Live-cursor gates in the original 04AB54 dispatch. The same actor
    # slots can remain occupied as the next strip arrives.
    return [
        ("enemy.flying_demon", [51], 0x04ADAA, 9, "latch $0260 and selector 0"),
        ("enemy.flying_demon.type9", [59], 0x04ACDA, None, "latch $0268 and selector 1"),
        ("enemy.large_bat", [48, 52, 56, 60], 0x045B18, None, "type 10 follower"),
        ("enemy.small_bat", [48, 52, 56, 60], 0x045B18, None, "type 11 follower"),
        ("scripted.bat_leader", [48, 52, 56, 60], 0x045CE0, None, "type 12 visible weapon pickup; offset selected by R3 gate"),
        ("scripted.type13", [47, 58, 61], 0x045AA0, None, "conditional perch/prop; live cursor and position gates"),
    ]


def record_type(rtype):
    address = 0x045592 + (rtype - 8) * 8
    return word(address), ROM[address + 3]



# Immediate values written to A5+$0254 by the four R3-S1 encounter gates.
BAT_GATE_OFFSETS = {cursor: word(pc + 2) for cursor, pc in (
    (48, 0x04AE00), (52, 0x04ADA0), (56, 0x04AD52), (60, 0x04AC90),
)}
BAT_PICKUP_NAMES = {0: "Fire Sword pickup", 3: "Axe pickup", 6: "Hammer pickup"}
BAT_FIXED_SLOTS = {10: (0x06C8, 4, 0x041DF6), 11: (0x09C8, 1, 0x041E84),
                   12: (0x0708, 4, 0x041DF6)}
BAT_PHASE_OFFSETS = tuple(ROM[0x042A2C:0x042A30])


def bat_fixed_frames(rtype):
    """Decode the fixed-slot constructor and its live selector tail."""
    base, initial = record_type(rtype)
    slot, budget, publisher = BAT_FIXED_SLOTS[rtype]
    options = BAT_PICKUP_NAMES if rtype == 12 else {0: "Wing cycle"}
    reader = {10: 0x0429F6, 11: 0x042A36, 12: 0x042A46}[rtype]
    for offset, name in options.items():
        phases = defaultdict(list)
        for phase, delta in enumerate(BAT_PHASE_OFFSETS):
            phases[initial + offset + delta].append(phase)
        for selector, clocks in sorted(phases.items()):
            proof = f"${reader:06X} → ${publisher:06X} → $03D054"
            f = exact_slot_frame(base, 0, selector, proof, budgets=(budget,))
            opposite = program_frame(base, 0, selector, proof, budget=budget, facing=0)
            assert opposite["entries"] == f["entries"]
            assert any(p["nonzero_pixel_counts"] for p in f["pieces"])
            assert {p["bank"] for p in f["pieces"]} == {0x33 if rtype == 12 else 0x3E}
            yield {**f, "source_sequence": name, "clock_phases": clocks,
                   "clock_mask": 0x18 if rtype == 10 else 0x0C,
                   "constructor_selector": selector == initial + offset,
                   "publisher": publisher, "fixed_slot": slot, "pickup_offset": offset if rtype == 12 else None,
                   "trigger_live_cursors": [c for c, variant in BAT_GATE_OFFSETS.items()
                                            if rtype != 12 or variant == offset],
                   "opposite_facing_pieces": [
                       {**p, "x": p["x"] + 16 - word(0x10)} for p in opposite["pieces"]
                   ]}


def demon_frames(rtype):
    base, initial = record_type(rtype)
    far, close, contacts = {
        8: (0x42932, 0x4298E, 0x4299E),
        9: (0x429C8, 0x429D0, 0x429E0),
    }[rtype]
    sources = [
        ("initial", initial, 0x045592 + (rtype - 8) * 8 + 3),
        *[("partner_cycle", initial + ROM[far + j], far + j) for j in range(8)],
        *[("lead_close", initial + ROM[close + j], close + j) for j in range(16)],
        ("lead_far", initial + ROM[close], close),
        ("partner_hold", initial + 3, 0x4294A),
    ]
    groups = defaultdict(list)
    for name, selector, address in sources:
        groups[selector].append({"role": name, "selector_rom_address": address})
    for selector, routes in sorted(groups.items()):
        f = program_frame(base, 0, selector, "$042838 fixed-slot type 8/9", budget=13)
        opposite = program_frame(base, 0, selector, "$042838 fixed-slot type 8/9", budget=13, facing=0)
        assert f["decode_status"] == opposite["decode_status"] == "decoded"
        assert f["entries"] == opposite["entries"]
        # $03C9D8 subtracts the low-memory word at $10 ($0011 in world_rev1).
        # The shared VM's ordinary mirrored estimate subtracts 16.
        mirrored_pieces = [{**p, "x": p["x"] + 16 - word(0x10)} for p in opposite["pieces"]]
        yield {**f, "piece_budget": 13, "source_routes": routes,
               "opposite_facing_pieces": mirrored_pieces,
               "lead_contact_bytes_by_clock_index": list(ROM[contacts:contacts + 16])}


def demon_pair_data(entities):
    paths = {}
    for name, trigger in (("enemy.flying_demon", 51), ("enemy.flying_demon.type9", 59)):
        frames = entities[name]["frames"]
        by_role = defaultdict(set)
        by_selector = {f["animation"]: f for f in frames}
        for f in frames:
            for route in f["source_routes"]:
                by_role[route["role"]].add(f["animation"])
        options = []
        for lead in sorted(by_role["initial"] | by_role["lead_close"] | by_role["lead_far"]):
            for partner in sorted(by_role["initial"] | by_role["partner_cycle"] | by_role["partner_hold"]):
                entries = sorted(set(by_selector[lead]["entries"]) | set(by_selector[partner]["entries"]))
                options.append({"lead": lead, "partner": partner, "entries": entries,
                                "unique_colors_before_overlap_clip": {
                                    encoding: distinct(entries, encoding)
                                    for encoding in ("arcade_xbgr555", "genesis_cram")}})
        paths[name] = {"spawn_live_cursor": trigger, "spawn_schedule_record": trigger - 1,
                       "body_slots_a5": [0x508, 0x548], "sat_starts": [0xD001C8, 0xD00230],
                       "piece_budget_per_slot": 13,
                       "role_selectors": {k: sorted(v) for k, v in by_role.items()},
                       "conditional_pair_color_options": options}
    effect = [program_frame(0x275, 0, selector, "$042B52 fixed-slot death", budget=13)
              for selector in range(0x9D, 0xA1)]
    assert all(f["decode_status"] == "decoded" for f in effect)
    save("flying_demon_pairs.json", {"schema": "arcade_color_audit_v1", **FINGERPRINTS,
                                    "templates": paths,
                                    "joint_eligibility": "Two fixed slots. A new encounter tests slot $0548 free; "
                                                         "pair choices are safe color cases over independently "
                                                         "clocked partner motion and lead distance, before clipping.",
                                    "death_frames_common_to_both_templates": effect})

def main():
    entities = {}
    for r in range(FIRST, LAST + 1):
        if not (OUT / f"record_{r}.json").exists():
            save(f"record_{r}.json", {"schema": "arcade_color_audit_v1", "record": r,
                                      "schedule_live_cursor": r + 1, "field_schedule": schedule(r),
                                      "status": "schedule_saved_entity_census_pending"})
    entities["player.rastan"] = entity("player.rastan", player_frames(), "H24 body-pairing tables",
                                        "source_selected_pairs", mutually_exclusive_frames=True)
    by_weapon = defaultdict(list)
    for name, f in weapons():
        by_weapon[name].append(f)
    for name, fs in by_weapon.items():
        entities[name] = entity(name, fs, "H24 weapon source tables", "source_selected_overlays",
                                mutually_exclusive_group="equipped_weapon",
                                grant_or_reset_writers={
                                    "weapon.sword": [0x0504B6, 0x054E74],
                                    "weapon.axe": [0x054EDC],
                                    "weapon.hammer": [0x054EC6],
                                    "weapon.fire_sword": [0x054EF2],
                                }[name],
                                occupancy=("initial and timeout default" if name == "weapon.sword"
                                           else "conditional on grant event and equipment lifetime"))
    entities["effect.player_fire_shots"] = entity(
        "effect.player_fire_shots",
        (frame({"animation": phase, "phase_a5_offset": 0x1364,
                "evidence": "$05474E fixed attribute $0010 and tile $09D9 plus phase"},
               [piece(0x09D9 + phase, 0, 0, False, False, 0, "fire_shot")])
         for phase in range(3)),
        "$051DAE/$05164A/$05474E", "source_selected_effect_sequence",
        max_simultaneous_slots=3, active_slots_share_phase=True,
        occupancy="conditional on a live Fire Sword projectile; $10D338 status word differs from $00FF")
    entities["effect.player_hit_aux"] = entity(
        "effect.player_hit_aux", attack_frames(), "$05506C/$051A74/$0547C0",
        "source_selected_effect_sequence", mutually_exclusive_modes=True,
        occupancy="conditional on contact event type 0 and A5+$1296 == 1")
    schedules = {r: schedule(r) for r in range(FIRST, LAST + 1)}
    family_contexts = defaultdict(dict)
    reward_contexts = defaultdict(list)
    for r, slots in schedules.items():
        for s in slots:
            family_contexts[s["family"]][s["template"], s["compositor"], s["nibble"]] = s
            if s["reward"]:
                reward_contexts[s["reward"]].append([r, r + 1, s["slot"], s["family"]])
    for family, contexts in sorted(family_contexts.items()):
        eid = f"enemy.field.family{family}"
        entities[eid] = entity(eid, (f for s in contexts.values() for f in field_frames(s)),
                               "$04A104 → $04A086 → $04544E/$045684",
                               "source_decoded_field_selector_domain",
                               physical_slot_piece_budgets=[10, 19],
                               damage_visibility={
                                   "cooldown_write": 0x044804, "countdown": 0x040B52,
                                   "nonlethal_reaction": 0x04744E, "palette_or_blink": False,
                                   "ordinary_death_entity": "effect.ordinary_death",
                                   "normal_palette_table_rows": [0x04573A, 0x045782],
                                   "settled_source_palette": "See palette.json for excluded write ranges",
                                   "environmental_burst_keeps_override": True,
                               },
                               scheduled_records=[r for r, ss in schedules.items()
                                                  if any(s["family"] == family for s in ss)])
    for kind, contexts in sorted(reward_contexts.items()):
        eid = f"reward.kind{kind:02d}"
        assert 1 <= kind <= 17
        f = program_frame(0x0A5A, 2, kind + 0x12, "$040CCC/$040D32/$040C0E")
        assert f["decode_status"] == "decoded" and len(f["pieces"]) == 1
        entities[eid] = entity(eid, [f], "scheduled death-to-reward transformation",
                               "source_selected_reward_frame", spawn_contexts=contexts,
                               lifetime="replaces the dying actor in its own slot",
                               identity=ROM[0x40C2E + kind - 1],
                               score_word=word(0x40C40 + 2 * (kind - 1)))
    for eid, rtype in (("enemy.flying_demon", 8), ("enemy.flying_demon.type9", 9),
                       ("enemy.large_bat", 10), ("enemy.small_bat", 11),
                       ("scripted.bat_leader", 12), ("scripted.type13", 13)):
        base, initial = record_type(rtype)
        options = [initial]
        if rtype in (8, 9):
            entities[eid] = entity(eid, demon_frames(rtype), "$045342 → $042102 → $042838",
                                   "source_closed_live_selector_domain",
                                   record_type=rtype, piece_budget_per_slot=13,
                                   death_frames_pointer="flying_demon_pairs.json")
            continue
        if rtype in BAT_FIXED_SLOTS:
            slot, budget, _ = BAT_FIXED_SLOTS[rtype]
            entities[eid] = entity(eid, bat_fixed_frames(rtype),
                                   "$045B18 → $042102/$042838 → $041DAE",
                                   "source_closed_fixed_slot_selector_domain",
                                   record_type=rtype, fixed_slot=slot, piece_budget_per_slot=budget,
                                   death_frames_entity="effect.bat_death")
            continue
        entities[eid] = entity(eid, (program_frame(base, 0, a, "$04543E and scripted motion selector")
                                      for a in options),
                               "$04AE62 scripted wrapper", "partial_initial_and_selected_motion",
                               record_type=rtype)
    demon_pair_data(entities)
    effects = [
        ("effect.ordinary_death", 0x0A73, 2,
         sorted(set(DEATH_SELECTORS)), "$040CE4/$040D20 clears override"),
        ("effect.bat_death", 0x0275, 0, [0xA8], "$042ABC/$042B68 bat death and type-12 pickup retirement effect"),
        ("effect.generic_burst", 0x0275, 0, range(0x9D, 0xA1), "$040DD8/$042ABC burst route"),
        ("effect.special019d", 0x019D, 0, (0x2A, 0x2B, 0x2C, 0x2D, 0x2E, 0x2F),
         "$042ABC type<8, including type-3 odd selectors"),
    ]
    for eid, base, comp, anims, proof in effects:
        decode = exact_slot_frame if eid == "effect.ordinary_death" else program_frame
        entities[eid] = entity(eid, (decode(base, comp, a, proof) for a in anims), proof,
                               "source_selected_effect_sequence",
                               occupancy="conditional transform; does not coexist with prior state in its slot",
                               **({"selector_sequence": DEATH_SELECTORS, "ticks_per_step": 3}
                                  if eid == "effect.ordinary_death" else {}))
    field_effects = [
        ("effect.family1.attack_child", [1], [
            ("live", 0x019D, range(0x2A, 0x30), "$0430AC → $0435E2 → $042C4E/$042C86"),
            ("destroyed", 0x019D, range(0x2A, 0x2F, 2), "$042ABC, type 0"),
        ]),
        ("effect.family3.attack_child", [3], [
            ("live", 0x02E8, range(0xAA, 0xB2), "$042FFC → $0435AC → $042CB8"),
            ("destroyed", 0x019D, range(0x2B, 0x30, 2), "$042ABC, type 3"),
        ]),
        ("effect.field_attack_contact", sorted(CONTACT_FAMILIES), [
            ("impact", 0x0275, range(0xA7, 0xAA), "$044B88 → $0433AC → $042BC8"),
        ]),
    ]
    for eid, families, routes in field_effects:
        entities[eid] = entity(eid, field_effect_frames(routes), "field attack auxiliary pool",
                               "source_decoded_field_effect_selector_domain",
                               parent_families=families, pool_a5_offset=0x0748, pool_capacity=11,
                               occupancy="conditional on trigger and free slot; independent of parent slot")
    for hazard in scripted_hazard_entities():
        entities[hazard["entity"]] = hazard
    write_workloads(entities, schedules)



def marker_cells(record):
    # The Stage 1 selector-0 layout and the existing $0559B2 collision
    # decoder agree on these descriptor coordinates and word offsets.
    for mx in range(16):
        for my in range(16):
            d = 0x1691C + my * 0x22C0 + record * 0x40 + mx * 4
            col = word(d + 2)
            uniform = word(col + 0x20) == 0xFF
            for sx in range(4):
                for sy in range(4):
                    address = col + (0x22 if uniform else 20 + sx * 2 + sy * 8)
                    marker = ROM[address]
                    if 0x41 <= marker <= 0x7B:
                        yield {"marker": marker, "source_tile_xy": [mx * 4 + sx, my * 4 + sy],
                               "descriptor_rom_address": d, "marker_rom_address": address}

def entry_sets(data):
    return {tuple(f["entries"]) for f in data["frames"] if "entries" in f}


def distinct(keys, encoding):
    return len({entry_color(k)[encoding] for k in keys})


def tile_handoff(record, entities):
    targets = {53: ["genesis_combined"], 54: ["genesis_combined"], 55: ["genesis_combined"],
               56: ["genesis_combined"], 60: ["genesis_combined"], 61: ["genesis_b"]}
    if record not in targets:
        return []
    saved = read(COMBINED / f"record_{record}.json")
    body_by_slot = defaultdict(set)
    for f in entities["player.rastan"]["frames"]:
        body_by_slot[f["torso_slot"]].add(tuple(f["entries"]))
    overlays = {}
    for key, d in entities.items():
        if not key.startswith("weapon."):
            continue
        by_slot = defaultdict(set)
        for f in d["frames"]:
            by_slot[f["torso_slot"]].add(tuple(f["entries"]))
        overlays[key] = by_slot
    results = []
    for metric in targets[record]:
        witness = saved["sample_peaks"][metric]
        tile_words = set(witness["colors"]["genesis"]["combined"])
        cases = []
        for weapon, by_slot in [("body_only", {slot: {()} for slot in body_by_slot}),
                                *overlays.items()]:
            best = (-1, (), (), -1, ())
            for slot, bodies in body_by_slot.items():
                for body in bodies:
                    for overlay in by_slot.get(slot, ()):
                        words = {entry_color(k)["genesis_cram"] for k in (*body, *overlay)}
                        best = max(best, (len(tile_words | words), body, overlay, slot,
                                          tuple(sorted(tile_words & words))))
            if best[0] >= 0:
                cases.append({"one_weapon_choice": weapon, "genesis_color_union": best[0],
                              "body_entries": best[1], "weapon_entries": best[2],
                              "shared_torso_slot": best[3], "shared_genesis_words": best[4]})
        results.append({"tile_pose_key": f"record_{record}/sample_peaks/{metric}",
                        "tile_pose": witness["pose"], "tile_mode9": witness["mode9"],
                        "tile_genesis_words": sorted(tile_words),
                        "sprite_schedule_record_at_pose": witness["pose"]["live_cursor"] - 1,
                        "sprite_workload_pointer": f"record_{witness['pose']['live_cursor'] - 1}.json",
                        "mode8_variant_pending": record >= 53,
                        "scope": "Conditional player-only exact set union at fixed tile colors. "
                                 "Body/overlay torso slot is shared. Body pose, fire tick and projected visibility remain conditional.",
                        "player_only_alternatives": cases})
    return results


def write_workloads(entities, schedules):
    manifest = read(WORKLOAD)
    by_id = {e["stable_id"]: e for e in manifest["objects"]}
    unresolved = [o["stable_id"] for o in manifest["objects"]
                  if o["appearance"]["R3-S1"]["status"] in
                  ("UNRESOLVED", "NO_SCHEDULE_OCCURRENCE_CONSTRUCTORS_UNRESOLVED")
                  and o["stable_id"] not in entities and o["hardware_domain"] in ("PC090OJ", "UNRESOLVED")]
    save("palette.json", {"schema": "arcade_color_audit_v1", **FINGERPRINTS,
                          "plane": "PC090OJ", "round": 3,
                          "entry_key": "16*physical CLCS bank + pen",
                          "base_state": "round3_s1_full_gameplay",
                          "pens": {bank * 16 + i: palette(bank & 15, i)
                                   for bank in range(0x30, 0x40) for i in range(16)},
                          "transparent_pen": 0,
                          "authority": {
                              "sprite_control": [0x0452DA, 0x045306],
                              "round_pool_loader": [0x03BA20, 0x03BA56],
                              "physical_publisher": 0x045DC4,
                              "physical_words_per_published_chunk": 64,
                              "live_layer_a_palette_writers_outside_sprite_banks": [0x059962, 0x0599B2],
                          },
                          "field_palette_behavior": {
                              "ordinary_death_clears_override_at": 0x040CE4,
                              "environmental_burst_retains_override_at": 0x040DD8,
                              "damage_changes_palette_or_blinks": False,
                              "adjacent_live_palette_writer": 0x05988C,
                              "adjacent_live_palette_writer_destination_table": 0x059950,
                              "adjacent_live_palette_writer_banks": sorted({
                                  word(0x059950 + 2 * i) for i in range(4)
                              }),
                              "adjacent_live_palette_writer_sparse_rows": [
                                  {"changed_pen": 3, **prior.color(word(0x059916), 0x059916)},
                                  {"changed_pen": 3, **prior.color(word(0x059936), 0x059936)},
                              ],
                              "scoped_pens_affected": [],
                              "boss_fade_destination_bank": 0x4F,
                          },
                          "pending": "Other actors and equipment selector timelines"})
    field_scope = [e for name, e in entities.items()
                   if name.startswith(("enemy.field.", "reward."))
                   or "parent_families" in e or name in ("effect.ordinary_death", "scripted.bat_leader")]
    affected_pen = 0x33 * 16 + 3
    assert all(affected_pen not in e["used_entries_across_decoded_frames"] for e in field_scope)
    scripts = source_enemies()
    save("scripted_routes.json", {"routes": [{"entity": a, "live_cursors": b, "routine": c,
                                              "minimum_group": d, "condition": e}
                                             for a, b, c, d, e in scripts],
                                  "bat_gate_alternatives": [
                                      {"live_cursor": c, "routine": pc, "minimum_group": g,
                                       "latch_a5_offset": latch, "readiness_marker": mark,
                                       "lead_pose_offset": pose}
                                      for c, pc, g, latch, mark, pose in (
                                          (48, 0x04ADDC, 2, 0x0252, 52, 3),
                                          (52, 0x04AD7C, 5, 0x025E, 49, 6),
                                          (56, 0x04AD2E, 13, 0x0262, 112, 0),
                                          (60, 0x04AC6A, 4, 0x025C, 58, 3))],
                                  "hazard_set_56": {"live_cursor": 56,
                                                    "arm": "$041752, parameter $6E → $041774",
                                                    "consumer": "$04AF1A, group >= 11",
                                                    "first_install": {"$0348": "$0224/$54", "$03C8": "$09EA/$6F"},
                                                    "second_gate": "A5+$03CD nonzero",
                                                    "second_install": {"$0408": "$09EA/$70", "$0388": "$0224/$55"},
                                                    "publisher": "$041E30/$03EFBE → $03D054",
                                                    "entities": ["hazard.r3.0224", "hazard.r3.09ea"]},
                                  "hazard_0d06_placement": {
                                      "arm": "$041854 while materializing $6C/$6D",
                                      "phase_2": "$04AEC8 can install a parked $73 hunter in S1",
                                      "phase_3_gate": "$04AEE6 tests the state byte at A5+$038D",
                                      "first_marker_backing_record": 63,
                                      "dynamic_s1_collision_marker_bytes": [0x46, 0x4f],
                                      "checkpoint_hunter_dispatch": "$04533C → $04650E → $0465B2",
                                  }})
    markers = {r: list(marker_cells(r)) for r in schedules}
    assert {0x66} <= {m["marker"] for m in markers[53]}
    assert {0x67, 0x68} <= {m["marker"] for m in markers[54]}
    assert {0x6E} <= {m["marker"] for m in markers[56]}
    assert any(m["marker"] == 0x6c for m in markers[55])
    assert all(m["marker"] != 0x6c for m in markers[56])
    save("hazard_lifetimes.json", {
        "schema": "arcade_color_audit_v1", **FINGERPRINTS,
        "scope_live_cursors": [55, 56],
        "publish_then_update": ["$03A03A/$041F30/$041DAE", "$041F0E/$040B66",
                                "$0450D8/$04AE62"],
        "batch_order": [
            {"pc": "$041854", "slots": [0x0308, 0x0348, 0x0388, 0x03c8],
             "note": "$03C8/$6D is inside its own batch and $0408/$6C is outside"},
            {"pc": "$041752", "slots": [0x0348, 0x0388, 0x03c8, 0x0408],
             "note": "Trigger $6E at $0488 runs after all four updates"},
        ],
        "exclusive_replacements": [
            {"pc": "$04AF48", "condition": "phase 2 after group >= 11",
             "hunters": {"$0348": "$0224/$54", "$03C8": "$09EA/$6F"}},
            {"pc": "$04AF76", "condition": "phase 3 and A5+$03CD != 0",
             "hunters": {"$0388": "$0224/$55", "$0408": "$09EA/$70"}},
        ],
        "retirement": {"selectors": [0x70, 0x71, 0x72, 0x73], "selector_update_calls": [1, 7, 13, 19],
                       "normal_clear_update_call": 25, "qualifier": "Uninterrupted state 15. Re-arming resets counter."},
        "marker_6c": {"live_slot": 0x0408, "last_marker_backing_record": 55,
                      "last_retained_live_cursor": 57,
                      "last_use": "Marker mismatch at $044082 or earlier forced retirement/replacement"},
        "checkpoint": {"clear": "$03A582/$03A592", "reseed": "$04533C/$0465B2",
                       "old_slot_carry": False},
        "cross_controller_gate": {
            "status": "mechanism_resolved_gameplay_overlap_conditional",
            "gate": "$04AEE6 tests A5+$038D when $028A is still phase 3",
            "install_pass": "$04AF90 clears $0388 through $04092E and leaves +05 zero",
            "later_pass": "$55 marker match at $0418F4/$04191A sets +05 to $1A",
            "replacement": {"$0308": "$0D06/$75", "$0348": "$0D06/$74"},
            "constructor": "$04AF0A/$046790/$045248 replaces base and mode, sets Y=$0180, preserves +01/+05",
            "publication": "Zero state parks all entries. Nonzero state can keep the old selector with the new base and mode. Tested outgoing programs project outside the viewport.",
            "normal_0d06_activation_in_r3s1": False,
        },
        "superseded_output": {"$03C8/$6D": "$91 superseded before ordinary publication"},
    })
    later_markers = {r: Counter(m["marker"] for m in marker_cells(r)) for r in (62, 63)}
    d06_markers = {0x73, 0x74, 0x75}
    assert all(d06_markers.isdisjoint(m["marker"] for m in cells) for cells in markers.values())
    assert d06_markers.isdisjoint(later_markers[62])
    assert all(later_markers[63][m] == 2 for m in d06_markers)
    save("marker_corpus.json", {"schema": "arcade_color_audit_v1", **FINGERPRINTS,
                                "backing_records": markers,
                                "mode8_handoff": {"arm_chain": ["0x041662", "0x04AFAE", "0x0415A4"],
                                                  "initial_backing_markers": [53, 54],
                                                  "certainty": "source-enabled conditional encounter",
                                                  "alternate_writers": [
                                                      {"marker": 0x4C, "constructor": 0x04B0B8,
                                                       "writer": 0x04190C},
                                                      {"marker": 0x55, "constructor": 0x04AF9A,
                                                       "writer": 0x04190C}],
                                                  "one_shot_mode_disable_writers": [
                                                      {"live_cursor": 54, "writer": 0x04AD68,
                                                       "latch_a5_offset": 0x026A},
                                                      {"live_cursor": 58, "minimum_group": 12,
                                                       "writer": 0x04ACC6, "latch_a5_offset": 0x025A}],
                                                  "stage3_recompute": True}})
    rows = []
    for r, slots in schedules.items():
        cursor = r + 1
        field = {f"enemy.field.family{s['family']}" for s in slots}
        rewards = {f"reward.kind{s['reward']:02d}" for s in slots if s["reward"]}
        for name in field | rewards:
            assert r in by_id[name]["appearance"]["R3-S1"]["records"], (name, r)
        previous = {f"enemy.field.family{s['family']}" for s in schedules.get(r - 1, [])}
        previous |= {f"reward.kind{s['reward']:02d}" for s in schedules.get(r - 1, []) if s["reward"]}
        prior_field = {f"enemy.field.family{s['family']}" for q, ss in schedules.items()
                       if q < r - 1 for s in ss}
        prior_rewards = {f"reward.kind{s['reward']:02d}" for q, ss in schedules.items()
                         if q < r - 1 for s in ss if s["reward"]}
        created = {e for e, gates, *_ in scripts if cursor in gates}
        carried = {e for e, gates, *_ in scripts if any(c < cursor for c in gates)}
        effects = {"effect.ordinary_death", "effect.generic_burst", "effect.player_hit_aux",
                   "effect.player_fire_shots"}
        field_aux = {}
        for name, data in entities.items():
            if "parent_families" not in data:
                continue
            parents = {f"enemy.field.family{family}" for family in data["parent_families"]}
            if parents & (field | previous | prior_field):
                effects.add(name)
                field_aux[name] = {
                    "current_parent_candidates": sorted(parents & field),
                    "carryover_parent_candidates": sorted(parents & (previous | prior_field)),
                    "choose_one_state_per_auxiliary_slot": {
                        state: sorted({tuple(f["entries"]) for f in data["frames"]
                                       if f["lifecycle_state"] == state})
                        for state in sorted({f["lifecycle_state"] for f in data["frames"]})
                    },
                }
        hazard_current = {name for name, e in entities.items() if name.startswith("hazard.")
                          and any(cursor in f.get("candidate_live_cursors", []) for f in e["frames"])}
        hazard_retained_entries = {
            name: sorted({key for f in e["frames"] if hazard_frame_is_retained(f, cursor)
                          for key in f.get("entries", [])})
            for name, e in entities.items() if name.startswith("hazard.")
        }
        hazard_retained_entries = {name: keys for name, keys in hazard_retained_entries.items() if keys}
        hazard_retained = set(hazard_retained_entries)
        hazard_candidates = hazard_current | hazard_retained
        if (created | carried) & {"enemy.large_bat", "enemy.small_bat", "scripted.bat_leader"}:
            effects.add("effect.bat_death")
        names = field | rewards | previous | prior_field | prior_rewards | created | carried | effects | hazard_candidates
        player = {"player.rastan", *(k for k in entities if k.startswith("weapon."))}
        names |= player
        pickup = "scripted.bat_leader"
        bat_current = [cursor] if cursor in BAT_GATE_OFFSETS else []
        bat_retained = [c for c in BAT_GATE_OFFSETS if c < cursor]

        def eligible_frames(name, current_only=False):
            frames = entities[name]["frames"]
            if name in hazard_candidates:
                if current_only:
                    return [f for f in frames if cursor in f["candidate_live_cursors"]]
                return [f for f in frames if cursor in f["candidate_live_cursors"]
                        or hazard_frame_is_retained(f, cursor)]
            if name != pickup:
                return frames
            allowed = set(bat_current if current_only else bat_current + bat_retained)
            return [f for f in frames if allowed.intersection(f["trigger_live_cursors"])]

        keys = sorted({key for name in names for f in eligible_frames(name) for key in f.get("entries", [])})
        current_effects = effects - {name for name, data in field_aux.items()
                                     if not data["current_parent_candidates"]}
        if not bat_current:
            current_effects.discard("effect.bat_death")
        current = sorted({key for name in field | rewards | created | current_effects | player | hazard_current
                          for f in eligible_frames(name, True) for key in f.get("entries", [])})
        broad = [bank * 16 + pen for bank in range(0x30, 0x40) for pen in range(1, 16)]
        observed_frame_groups = {name: sorted({tuple(f["entries"]) for f in eligible_frames(name) if "entries" in f})
                                 for name in sorted(names)}
        lifecycles = []
        for slot in slots:
            family = f"enemy.field.family{slot['family']}"
            frames = entities[family]["frames"]
            states = {"absent": [[]],
                      "ordinary_death": sorted(entry_sets(entities["effect.ordinary_death"]))}
            for state in ("initial", "ground", "airborne", "special_motion", "attack",
                          "environmental_burst"):
                options = {tuple(f["entries"]) for f in frames
                           if state in f["source_routes_by_state"]
                           and f["override_nibble"] == slot["nibble"]}
                if options:
                    states[state] = sorted(options)
            states["nonlethal_recovery"] = states["airborne"]
            states["hit_pending_previous_pose"] = sorted({
                option for key, options in states.items()
                if key in ("initial", "ground", "airborne", "attack", "special_motion")
                for option in options
            })
            if slot["reward"]:
                states["reward"] = sorted(entry_sets(entities[f"reward.kind{slot['reward']:02d}"]))
            lifecycles.append({"schedule_slot": slot["slot"], "entity": family,
                               "choose_one_state": states,
                               "retained_pose": "Pause and hit entry can retain the preceding live pose"})
        data = {"schema": "arcade_color_audit_v1", "record": r, "schedule_live_cursor": cursor,
                "status": "partial_entity_coverage", **FINGERPRINTS, "field_schedule": slots,
                "field_families": sorted(field), "conditional_rewards": sorted(rewards),
                "adjacent_possible_survivors": sorted(previous - field - rewards),
                "farther_carryover_without_lifetime_proof": sorted((prior_field | prior_rewards) - previous),
                "scripted_trigger_candidates": sorted(created), "scripted_possible_survivors": sorted(carried),
                "bat_encounter": {
                    "current_trigger_cursors": bat_current,
                    "possible_retained_trigger_cursors": bat_retained,
                    "weapon_pickup_slot": BAT_FIXED_SLOTS[12][0],
                    "weapon_pickup_one_variant_per_slot": True,
                    "possible_pickup_offsets": sorted({BAT_GATE_OFFSETS[c] for c in bat_current + bat_retained}),
                },
                "flying_demon_pair_state": {
                    "source": "flying_demon_pairs.json",
                    "trigger_templates": sorted(e for e in created if e.startswith("enemy.flying_demon")),
                    "possible_retained_templates": sorted(e for e in carried if e.startswith("enemy.flying_demon")),
                    "templates_share_fixed_slots": [0x508, 0x548],
                },
                "effect_candidates": sorted(effects), "field_auxiliary_alternatives": field_aux, "player": "player.rastan",
                "equipment_exclusive_options": ["no_overlay", *sorted(player - {"player.rastan"})],
                "hazards": {"confirmed_branch_arm_cursor56": cursor == 56,
                            "conditional_current_neighborhood": sorted(hazard_current),
                            "conditional_possible_retention": sorted(hazard_retained),
                            "retained_entries_by_entity": hazard_retained_entries,
                            "slot_lifetime_evidence": "hazard_lifetimes.json",
                            "conditional_including_possible_retention": sorted(hazard_candidates),
                            "unplaced": [],
                            "parked_reference": ["hazard.r3.0d06"]},
                "backing_source_markers": markers[r],
                "cursor_source_markers": markers.get(cursor, []),
                "unplaced_pending": unresolved,
                "eligible_decoded_entry_union": {
                    "through_current_record_including_possible_carry": keys,
                    "current_triggers_and_player_only": current,
                    "palette_pens_unreferenced_by_decoded_candidates": sorted(set(broad) - set(keys)),
                    "unique_colors_through_current_including_carry": {
                        q: distinct(keys, q) for q in ("arcade_xbgr555", "genesis_cram")
                    },
                },
                "decoded_frame_alternatives_by_entity": observed_frame_groups,
                "exclusive_decoded_lifecycle_choices_by_schedule_slot": lifecycles,
                "occupancy_constraints": [
                    "$04A02A selects one field slot per call, with nine candidate actor records",
                    "Rewards replace the corresponding enemy death state in place",
                    "One body pairing and at most one equipped weapon; actor damage may change selector",
                    "Actor survival is conditional on state/position, and the checkpoint resets actors",
                    "Decoded-frame entry unions include mutually exclusive states and do not measure a frame",
                    "No all-actor simultaneous census follows from the schedule alone",
                ],
                "normal_full_palette_sprite_color_ceiling": {q: distinct(broad, q)
                    for q in ("arcade_xbgr555", "genesis_cram")},
                "ceiling_scope": "All nonzero pens in the R3-S1 sprite pool, conditional on that pool "
                                 "remaining loaded. This is a physical palette ceiling.",
                "combined_tile_links": tile_handoff(r, entities)}
        save(f"record_{r}.json", data)
        rows.append((r, len(field), len(rewards), distinct(keys, "arcade_xbgr555"),
                     distinct(keys, "genesis_cram"), current))
        print(f"record {r}: {len(field)} scheduled families, {len(rewards)} options for drops", flush=True)
    save("index.json", {"schema": "arcade_color_audit_v1", **FINGERPRINTS,
                        "entities": {n: {k: d[k] for k in ("frame_count", "frame_coverage", "per_frame_max")}
                                     for n, d in entities.items()},
                        "records": list(schedules), "unplaced_source_candidates": unresolved})
    write_swatches(rows)


def write_swatches(rows):
    out = []
    for r, field, drops, ac, gc, keys in rows:
        words = {entry_color(k)["genesis_cram"]: entry_color(k)["genesis_rgb8"] for k in keys}
        chips = "".join(f'<span title="{escape(word)}" style="background:#{bytes(rgb).hex()}"></span>'
                        for word, rgb in sorted(words.items()))
        out.append(f"<tr><th>{r}</th><td>{field}</td><td>{drops}</td><td>{ac} / {gc}</td><td>{chips}</td></tr>")
    prior.atomic_write(OUT / "swatches.html", """<!doctype html>
<html lang="en"><meta charset="utf-8"><title>R3-S1 PC090OJ color audit</title>
<style>body{font:16px system-ui;margin:2rem}td,th{padding:.4rem;text-align:left}
span{display:inline-block;width:1.2rem;height:1.2rem;border:1px solid #aaa}</style>
<h1>R3-S1 PC090OJ color audit</h1>
<p>Partial decoded vocabulary. Counts include possible carryover and frame alternatives.
Swatches show the current-trigger and player union in Genesis colors.</p>
<table><thead><tr><th>Record</th><th>Scheduled field families</th><th>Conditional drops</th>
<th>Eligible arcade / Genesis colors</th><th>Swatches</th></tr></thead><tbody>
""" + "\n".join(out) + "</tbody></table></html>\n")


if __name__ == "__main__":
    main()
