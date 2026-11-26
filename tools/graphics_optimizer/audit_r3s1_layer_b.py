#!/usr/bin/env python3
"""Audit original arcade R3-S1 Layer B descriptors, CLCS colors, and visibility."""
import argparse
from collections import Counter, defaultdict
from functools import cache
from html import escape
import json
from struct import unpack_from

import audit_r3s1_layer_a as base
from audit_r3s1_layer_a_bounds import merge_power_of_two

FIRST, LAST = 46, 61
OUT = base.ROOT / "analysis/graphics_optimizer/r3s1_layer_b_color_audit"
DESC = 0x3951C
CURSOR_PHASE = 0x5E24E
ENTRY_PHASE = "base"


def save(name, data):
    base.atomic_write(OUT / name, json.dumps(data, separators=(",", ":")) + "\n")


def palette(mc):
    round_index = 2
    start, = unpack_from(">I", mc, 0x59C9A + round_index * 4)
    animation, = unpack_from(">I", mc, 0x59EC8 + round_index * 4)
    bank = base.u16(mc, 0x59E8C + round_index * 8)
    assert (start, animation, bank) == (0x4F15A, 0x5DD4E, 9)
    assert base.u16(mc, 0x59EBC + round_index * 2) == 1
    colors = {}
    for b in (9, 10):
        for i in range(16):
            address = start + 32 * b + 2 * i
            words = [base.color(base.u16(mc, address), address)]
            if b == bank:
                for p in range(8):
                    address = animation + 32 * p + 2 * i
                    word = base.u16(mc, address)
                    assert word != 0xFFFF
                    words.append(base.color(word, address))
            colors[b, i] = words
    return colors


def color_at(colors, bank, index, phase):
    track = colors[bank, index]
    return track[0 if phase == ENTRY_PHASE or len(track) == 1 else phase + 1]


def entries(mask):
    return [(n // 16, n % 16) for n in range(9 * 16, 11 * 16) if mask & (1 << n)]


def census(mask, colors, phase):
    groups = [defaultdict(list), defaultdict(list)]
    for b, i in entries(mask):
        c = color_at(colors, b, i, phase)
        for group, key in zip(groups, ("arcade_xbgr555", "genesis_cram")):
            group[c[key]].append([b, i])
    return {"arcade": len(groups[0]), "genesis": len(groups[1]),
            "exact_duplicates": {k: v for k, v in groups[0].items() if len(v) > 1},
            "quantization_equivalents": {k: v for k, v in groups[1].items()
                                         if len({color_at(colors, b, i, phase)["arcade_xbgr555"]
                                                 for b, i in v}) > 1}}


def progression(mc, seed_cursor, initial_half=0):
    # $055650 runs before $055AD6. The fill advances A's cursor once,
    # and $0504FA selects scroll and frontier state using that live cursor.
    active = seed_cursor + 1
    x_word, _, frontier_x, _, _, _ = unpack_from(">6H", mc, 0x50850 + active * 12)
    origin = -x_word & 511
    a_acc, b_acc, half = 8, 8, initial_half
    a_columns = b_columns = 0
    camera_b = origin
    phase = mc[CURSOR_PHASE + active]
    yield active, origin, camera_b, 0, ENTRY_PHASE, False
    for x in range(1, 10000):
        if frontier_x >= 160:
            a_acc += 1
            if a_acc & 8:
                a_acc &= ~8
                a_columns += 1
        else:
            frontier_x += 1
        cursor = active + a_columns // 64
        step, half = divmod(1 + half, 2)
        camera_b += step
        previous = b_columns
        if frontier_x >= 160:
            b_acc += step
            if b_acc & 8:
                b_acc &= ~8
                b_columns += 1
        if cursor > LAST:
            return
        reload = b_columns != previous and b_columns % 64 == 0
        if reload:
            phase = mc[CURSOR_PHASE + cursor]
        yield cursor, origin + x, camera_b, b_columns, phase, reload
    raise ValueError("reference path did not reach end of S1")


def per_record(mc, gfx, selected):
    compiler = base.graphics.compiler
    schedule = {r["segment"]: r for r in compiler.decode_plane_b_progression(mc, FIRST)
                if FIRST <= r["segment"] <= LAST}
    assert all(row["selector"] == 0 for row in schedule.values())
    assert all(not schedule[r]["events"] for r in range(FIRST, LAST))
    colors = palette(mc)
    frames = defaultdict(list)
    for record, x, scroll, count, phase, reload in progression(mc, FIRST):
        reference_record = FIRST if x < 161 else record
        frames[reference_record].append((x, scroll, count, phase, reload))
    ref_ctxs = json.loads((base.PRIOR.parent / "plane_b_residency.json").read_text())["contexts"]
    for ctx in ref_ctxs:
        address = int(ctx["descriptor"], 16)
        assert address == DESC + 12 * ctx["scene_index"]
        for n in range(2):
            assert unpack_from(">HI", mc, address + 6 * n) == (
                int(ctx[f"attr{n}"], 16), int(ctx[f"src{n}"], 16))

    @cache
    def pixels(code):
        return tuple(base.graphics.pixels8(gfx[code * 32:(code + 1) * 32]))

    @cache
    def strip(source):
        return tuple(tuple(base.u16(mc, source + y * 32 + x * 2) for y in range(64))
                     for x in range(16))

    @cache
    def pattern_mask(code):
        return sum(1 << p for p in set(pixels(code)))

    @cache
    def descriptor(index):
        address = DESC + 6 * index
        attr, source = unpack_from(">HI", mc, address)
        bank = attr & 0x1FF
        assert bank in {9, 10}
        words = strip(source)
        codes = {word & 0x3FFF for column in words for word in column}
        mask = 0
        for code in codes:
            mask |= pattern_mask(code) << (bank * 16)
        return attr, source, mask, codes

    @cache
    def ring(publications):
        end = 63 + publications
        return tuple(divmod(end - ((end - x) & 63), 16) for x in range(64))

    def resolve(index, source_x, y):
        attr, source, _, _ = descriptor(index)
        return strip(source)[source_x][y] & 0x3FFF, attr

    @cache
    def source_vertical(index, x):
        column = []
        for y in range(64):
            code, attr = resolve(index, x, y)
            column.append(pattern_mask(code) << ((attr & 0x1FF) * 16))
        half = merge_power_of_two(column, 16)
        return [half[y] | half[(y + 15) & 63] for y in range(64)]

    start_descriptor = schedule[FIRST]["descriptor_before"]

    @cache
    def windows(publications):
        columns = [source_vertical(start_descriptor + offset, x)
                   for offset, x in ring(publications)]
        masks = set()
        for y in range(64):
            span32 = merge_power_of_two([column[y] for column in columns], 32)
            masks.update(span32[x] | span32[(x + 9) & 63] for x in range(64))
        return frozenset(masks)

    @cache
    def clipped_mask(code, attr, x0, x1, y0, y1):
        data = pixels(code)
        used = {data[(7 - y if attr & 0x8000 else y) * 8 +
                     (7 - x if attr & 0x4000 else x)]
                for y in range(y0, y1) for x in range(x0, x1)}
        return sum(1 << p for p in used) << ((attr & 0x1FF) * 16)

    def sample(frame, camera_y):
        x, bx, n, phase, _ = frame
        left, top = bx + 16, camera_y + 8
        mask = 0
        for col in range(left // 8, (left + 319) // 8 + 1):
            offset, col_in_strip = ring(n)[col & 63]
            for row in range(top // 8, (top + 239) // 8 + 1):
                code, attr = resolve(start_descriptor + offset, col_in_strip, row & 63)
                mask |= clipped_mask(code, attr, max(0, left - col * 8),
                                     min(8, left + 320 - col * 8), max(0, top - row * 8),
                                     min(8, top + 240 - row * 8))
        assert any(mask & bound == mask for bound in windows(n))
        return {"camera_a_x": x, "camera_b_xy": [bx, camera_y], "publication_count": n,
                "bank_9_phase": phase, "origin": [left & 511, top & 511],
                "used_entries": entries(mask), "counts": census(mask, colors, phase)}

    def inventory(descriptors):
        mask, codes = 0, set()
        for index in descriptors:
            _, _, used, patterns = descriptor(index)
            mask |= used
            codes.update(patterns)
        return mask, codes

    # Keep seed contexts and physical ring references reusable without
    # emitting graphics. Whole-tile bounds never consider two palette rows at once.
    first = min(r["descriptor_before"] for r in schedule.values())
    last = max(schedule[LAST]["descriptor_after"] + 1,
               max(mc[0x507C5 + r] * 2 + 4 for r in schedule))
    descriptors_out, sources, all_codes = {}, {}, set()
    for index in range(first, last):
        attr, source, _, codes = descriptor(index)
        descriptors_out[index] = {"address": DESC + 6 * index, "attr": attr,
                                  "bank": attr & 0x1FF, "strip_address": source}
        sources[source] = strip(source)
        all_codes.update(codes)
    save("source_strips.json", {"schema": "arcade_color_audit_v1",
                               "maincpu_sha256": base.graphics.sha(mc),
                               "pc080sn_sha256": base.graphics.sha(gfx),
                               "layout": "source_address -> column -> row -> raw tile word",
                               "descriptors": descriptors_out, "strips": sources,
                               "pattern_storage": "packed MSB-first 4bpp at code * 32 in pc080sn.bin",
                               "patterns": {code: {"region_byte_offset": code * 32,
                                                  "index_pixel_counts": dict(sorted(Counter(pixels(code)).items()))}
                                            for code in sorted(all_codes)}})

    phase_events = [{"a_x": p[0], "b_x": p[1],
                     "published_columns": p[2], "phase": p[3], "arcade_cursor": r}
                    for r, poses in frames.items() for p in poses if p[-1]]
    visible_transitions = []
    previous = None
    for r, poses in frames.items():
        for x, bx, n, phase, _ in poses:
            banks = sorted({descriptor(start_descriptor + ring(n)[col & 63][0])[0] & 0x1FF
                            for col in range((bx + 16) // 8, (bx + 335) // 8 + 1)})
            if banks != previous:
                visible_transitions.append({"record_label": r, "camera_a_x": x, "camera_b_x": bx,
                                            "published_columns": n, "phase": phase, "banks": banks})
                previous = banks
    checkpoint_traversals = []
    for seed_cursor in sorted({mc[0x5073A + r] for r in schedule} - {FIRST}):
        checkpoint_start = mc[0x507C5 + seed_cursor] * 2
        for initial_half in (-1, 0, 1):
            # A5+$10F0 is retained by the seed initializer. Enumerate its
            # signed carries while keeping this a right-only reference.
            runs = defaultdict(list)
            for cursor, x, bx, n, phase, reload in progression(mc, seed_cursor, initial_half):
                if phase == ENTRY_PHASE:
                    phase = "before_first_progression_write"
                runs[cursor].append([x, bx, n, phase, reload])
            checkpoint_traversals.append({
                "seed_cursor": seed_cursor, "first_descriptor": checkpoint_start,
                "initial_half_carry": initial_half,
                "by_active_cursor": {r: {"first": poses[0], "last": poses[-1],
                                         "reloads": [p for p in poses if p[-1]]}
                                     for r, poses in runs.items()},
                "fields": ["camera_a_x", "camera_b_x", "b_publications", "bank_9_phase", "reload"],
            })
    save("progression.json", {"schema": "arcade_color_audit_v1",
                              "first_seed_descriptor": start_descriptor,
                              "last_reference_descriptor": schedule[LAST]["descriptor_after"] - 1,
                              "cursor_phase_rows": {r: mc[CURSOR_PHASE + r] for r in range(FIRST, LAST + 2)},
                              "initial_phase_row": mc[CURSOR_PHASE + FIRST + 1],
                              "checkpoint_to_seed_cursor": {r: mc[0x5073A + r] for r in schedule},
                              "checkpoint_reference_traversals": checkpoint_traversals,
                              "bank_colors": {bank: [{"index": i, "base": colors[bank, i][0],
                                                      "progression_rows": colors[bank, i][1:]}
                                                     for i in range(16)] for bank in (9, 10)},
                              "palette_timing": {
                                  "base_initializer": "0x059D20",
                                  "base_publisher": "0x045D7C (four banks per call)",
                                  "reload_arm": ["0x055C22 (each 64 publications, including full seed)",
                                                 "0x045D90 (end of low bank publication)"],
                                  "writer": "0x059DE8 -> 0x059AD4",
                                  "phase_source": "0x05DD4E", "phase_selector": "0x05E24E + live cursor",
                                  "continued_holding": "selected phase persists until overwritten",
                                  "clocked_color_cycle": False},
                              "phase_events_unit_step_reference": phase_events,
                              "visible_bank_changes_unit_step_reference": visible_transitions,
                              "source_coordinates": "visible X = (B travel X + 16) mod 512 and "
                                                    "Y = (B camera Y + 8) mod 512",
                              "resident_column_rule": "end=63+N; logical=end-((end-physical)&63); "
                                                      "descriptor=seed_descriptor+logical//16; source_x=logical%16",
                              "frontier_limit": "The unit-step frontiers are conditional. A larger "
                                                "reversal/re-crossing can add publications."})

    for record in sorted(selected):
        poses = frames[record]
        frontiers = sorted({p[2] for p in poses})
        # Exact ring census for the reference path. To bound one current
        # ring's viewport, range over every origin with whole edge tiles.
        live_descriptors = sorted({start_descriptor + offset for n in frontiers for offset, _ in ring(n)})
        seed = mc[0x507C5 + record] * 2
        cursor_seed_descriptors = list(range(seed, seed + 4))
        checkpoint_cursor = mc[0x5073A + record]
        checkpoint_seed = mc[0x507C5 + checkpoint_cursor] * 2
        checkpoint_descriptors = list(range(checkpoint_seed, checkpoint_seed + 4))
        descriptors = sorted(set(live_descriptors + checkpoint_descriptors + cursor_seed_descriptors))
        backing_mask, codes = inventory(live_descriptors)
        checkpoint_mask, _ = inventory(checkpoint_descriptors)
        phases = [ENTRY_PHASE, *range(8)]
        bounds = []
        live_masks = set().union(*(windows(n) for n in frontiers))
        for phase in phases:
            counts = [census(mask, colors, phase) for mask in live_masks]
            bounds.append({"phase": phase, **{k: max(c[k] for c in counts) for k in ("arcade", "genesis")}})
        # Keep every write event, plus the extent and several clipped examples.
        representative = {poses[0], poses[len(poses) // 2], poses[-1]}
        representative.update(p for p in poses if p[-1])
        item = {
            "schema": "arcade_color_audit_v1", "layer": "B", "round": 3, "subround": 1,
            "record": record, "maincpu_sha256": base.graphics.sha(mc),
            "pc080sn_sha256": base.graphics.sha(gfx),
            "source": {"descriptor_table": "0x03951C", "cursor_seed_table": "0x0507C5",
                       "name_writer": "0x055C7A", "progression_writer": "0x059DE8",
                       "base_palette_pointer_table": "0x059C9A",
                       "clcs_address": "0x200000", "cells_and_patterns": "source_strips.json"},
            "nominal_stream": schedule[record],
            "backing_map_cells_reference": descriptors, "resident_descriptor_union": live_descriptors,
            "patterns": sorted(codes), "used_entries": entries(backing_mask),
            "background_contexts": [{"bank": b, "strip_addresses": sorted({
                descriptor(d)[1] for d in live_descriptors if descriptor(d)[0] & 0x1FF == b})}
                for b in sorted({bank for bank, _ in entries(backing_mask)})],
            "full_resident_union_census_by_phase": [{"phase": p, **census(backing_mask, colors, p)}
                                                    for p in phases],
            "individual_cursor_seed": {"descriptor_indexes": cursor_seed_descriptors,
                                       "camera_tuple_after_fill": unpack_from(">6H", mc, 0x50850 + 12 * (record + 1))},
            "checkpoint_seed": {"checkpoint_request": record, "seed_cursor": checkpoint_cursor,
                                       "active_cursor_after_fill": checkpoint_cursor + 1,
                                       "descriptor_indexes": checkpoint_descriptors,
                                       "used_entries": entries(checkpoint_mask),
                                       "census_by_phase": [{"phase": p, **census(checkpoint_mask, colors, p)}
                                                           for p in phases],
                                       "camera_tuple": unpack_from(">6H", mc, 0x50850 + 12 * (checkpoint_cursor + 1)),
                                       "first_active_time_of_day_row": mc[CURSOR_PHASE + checkpoint_cursor + 1]},
            "banks": {
                str(b): {"unused_in_resident_union": [i for i in range(16)
                                                      if not backing_mask & (1 << (b * 16 + i))],
                         "entries": [{"index": i, **colors[b, i][0],
                                      "animated": len({v["arcade_xbgr555"] for v in colors[b, i][1:]}) > 1,
                                      "time_of_day_rows": colors[b, i][1:]}
                                     for i in range(16)]}
                for b in sorted({b for b, _ in entries(backing_mask | checkpoint_mask)})},
            "simultaneous_counts": {"all_camera_origins_whole_41x31_tiles": bounds,
                                    "scope": "All camera origins at modeled unit-step ring frontiers",
                                    "frontier_span": [frontiers[0], frontiers[-1]],
                                    "witness_frontier_span": [frontiers[0], frontiers[-1]],
                                    "reference_bank_9_phases": list(dict.fromkeys(p[3] for p in poses)),
                                    "reload_events": [{"a_x": p[0], "b_x": p[1],
                                                       "published_columns": p[2], "phase": p[3]}
                                                      for p in poses if p[-1]],
                                    "witnesses": [sample(p, y) for p in sorted(representative)
                                                  for y in (0, 64, 128, 192, 248)]},
        }
        save(f"record_{record}.json", item)
        print(f"record {record}: {len(codes)} resident patterns, {len(entries(backing_mask))} indexes, "
              f"columns {frontiers[0]}–{frontiers[-1]}", flush=True)
        swatch_report(colors)


def swatch_report(colors):
    rows = []
    for record in range(FIRST, LAST + 1):
        path = OUT / f"record_{record}.json"
        if not path.exists():
            continue
        data = json.loads(path.read_text())
        bounds = {row["phase"]: row for row in data["simultaneous_counts"]["all_camera_origins_whole_41x31_tiles"]}
        full = {row["phase"]: row for row in data["full_resident_union_census_by_phase"]}
        for phase in data["simultaneous_counts"]["reference_bank_9_phases"]:
            swatches = []
            for bank, i in data["used_entries"]:
                c = color_at(colors, bank, i, phase)
                rgb = "#{:02x}{:02x}{:02x}".format(*c["arcade_rgb8"])
                g = "#{:02x}{:02x}{:02x}".format(*c["genesis_rgb8"])
                label = escape(f"{bank}:{i} {rgb} / {g}")
                swatches.append(f'<span title="{label}" style="background:linear-gradient(90deg,{rgb} 50%,{g} 50%)"></span>')
            rows.append(f'<tr><th scope="row">{record}</th><td>{phase}</td>'
                        f'<td>{full[phase]["arcade"]} / {full[phase]["genesis"]}</td>'
                        f'<td>{bounds[phase]["arcade"]} / {bounds[phase]["genesis"]}</td>'
                        f'<td>{"".join(swatches)}</td></tr>')
    base.atomic_write(OUT / "swatches.html", """<!doctype html>
<html lang="en"><meta charset="utf-8"><title>R3-S1 Layer B color audit</title>
<style>body{font:16px system-ui;margin:2rem}table{border-collapse:collapse}td,th{padding:.4rem;text-align:left;border-bottom:1px solid #ccc}
span{display:inline-block;width:1.2rem;height:1.2rem;border:1px solid #bbb;vertical-align:middle}</style>
<h1>R3-S1 Layer B color audit</h1>
<p>Each swatch shows arcade RGB on the left and Genesis quantization on the right.
Rows show phases on the unit-step camera reference path. The viewport column uses whole edge tiles
and all screen origins in each modeled residency window.</p>
<table><thead><tr><th>Record</th><th>Bank 9 phase</th><th>Resident union arcade / Genesis</th>
<th>Viewport bound arcade / Genesis</th><th>Swatches by bank and index</th></tr></thead><tbody>
""" + "\n".join(rows) + "</tbody></table></html>\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", type=int, nargs="*")
    args = parser.parse_args()
    selected = args.records or range(FIRST, LAST + 1)
    if any(not FIRST <= r <= LAST for r in selected):
        parser.error("expected records 46–61")
    OUT.mkdir(parents=True, exist_ok=True)
    regions = base.ROOT / "build/regions"
    per_record((regions / "maincpu.bin").read_bytes(), (regions / "pc080sn.bin").read_bytes(), selected)


if __name__ == "__main__":
    main()
