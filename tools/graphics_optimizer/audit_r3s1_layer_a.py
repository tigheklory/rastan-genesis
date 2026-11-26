#!/usr/bin/env python3
"""Produce incremental Layer A audit records without modifying the editor corpus."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

import analyze_graphics as graphics

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "analysis/graphics_optimizer/r3s1_layer_a_color_audit"
PRIOR = (ROOT / "analysis/graphics_optimizer/subround_corpus"
         / "PAL-R3-S1-PLANEA-OUTDOOR/plane_a_uses.json")


def atomic_write(path, data):
    pending = path.with_suffix(path.suffix + ".pending")
    pending.write_text(data)
    pending.replace(path)


def u16(data, offset):
    return int.from_bytes(data[offset:offset + 2], "big")


def color(word, address):
    hardware = ((word & 0xF00) >> 7) | ((word & 0x0F0) << 2) | ((word & 0x00F) << 11)
    cram = graphics.compiler.arcade_xbgr555_to_genesis(hardware)
    return {
        "rom_address": f"0x{address:06X}", "rom_0rgb": f"0x{word:04X}",
        "arcade_xbgr555": f"0x{hardware:04X}", "arcade_rgb8": graphics.rgb_from_arcade(hardware),
        "genesis_rgb9": [(hardware >> shift & 31) >> 2 for shift in (0, 5, 10)],
        "genesis_cram": f"0x{cram:04X}", "genesis_rgb8": graphics.rgb_from_genesis(cram),
    }


def animation_rows(mc, bank, index):
    specs = []
    if bank == u16(mc, 0x59A98 + 2 * 2):
        specs.append((8, 0x59B1A, [0, 1, 2], "0x059962"))
    for lane, offset in enumerate((0, 3, 2, 1)):
        if bank == u16(mc, 0x59AA4 + 2 * 8 + lane * 2):
            specs.append((9, 0x59B7A, [(p + offset) & 3 for p in range(4)], "0x0599B2"))
    result = []
    for mode, base, rows, writer in specs:
        phases = []
        for row in rows:
            address = base + row * 32 + index * 2
            word = u16(mc, address)
            if word == 0xFFFF:
                phases.append({"action": "retain", "rom_address": f"0x{address:06X}",
                               "rom_0rgb": "0xFFFF"})
            else:
                phases.append({"action": "write", **color(word, address)})
        if any(p["action"] == "write" for p in phases):
            gate = ({"status": "outside_subround_on_proven_route", "cursor": 64,
                     "activation_pc": "0x04AC38", "minimum_scroll_step": 6}
                    if mode == 8 else
                    {"status": "reachable_in_subround", "cursor": 51,
                     "activation_pc": "0x04ADC8", "minimum_scroll_step": 9,
                     "disable_paths": [{"cursor": 54, "pc": "0x04AD68"},
                                       {"cursor": 58, "pc": "0x04ACC6",
                                        "minimum_scroll_step": 12}]})
            result.append({"mode": mode, "phase_ticks": 8, "writer_arcade_pc": writer,
                           "gate": gate, "disable_action": "retain_last_written_color",
                           "phases": phases})
    return result


def mode9_counts(banks):
    entries = [entry for data in banks.values() for entry in data["entries"]
               if entry["pixel_count"]]
    tracks = [next((t["phases"] for t in entry["animation"] if t["mode"] == 9), None)
              for entry in entries]
    if not any(tracks):
        return []
    rows = []
    for phase in range(4):
        colors = [track[phase] if track else entry for entry, track in zip(entries, tracks)]
        rows.append({"phase": phase,
                     "unique_arcade": len({c["arcade_xbgr555"] for c in colors}),
                     "unique_genesis": len({c["genesis_cram"] for c in colors})})
    return rows


def record_data(mc, gfx, record, prior, base):
    cells, usages = graphics.decode_plane_a(mc, gfx, [record])
    keys = ("tile_code", "palette_bank", "flip", "physical_pattern")
    actual = {tuple(u[k] for k in keys) for u in usages}
    expected = {tuple(u[k] for k in keys) for u in prior if record in u["records"]}
    assert actual == expected, (record, actual ^ expected)
    patterns = {}
    banks = defaultdict(Counter)
    placement = []
    for cell in cells:
        bank = cell.attr & 0x1FF
        code = cell.tile_code
        if code not in patterns:
            raw = gfx[code * 32:(code + 1) * 32]
            counts = Counter(graphics.pixels8(raw))
            counts.pop(0, None)
            patterns[code] = {"sha256": cell.exact_hash, "region_offset": code * 32,
                              "nonzero_index_pixel_counts": dict(sorted(counts.items()))}
        banks[bank].update(patterns[code]["nonzero_index_pixel_counts"])
        placement.append([cell.segment_column, cell.world_row, code, cell.attr,
                          cell.descriptor_offset])
    bank_results, exact, quantized = {}, defaultdict(list), defaultdict(list)
    for bank, counts in sorted(banks.items()):
        entries = []
        for index in range(16):
            address = base + bank * 32 + index * 2
            word = u16(mc, address)
            assert word < 0x1000, (record, bank, index, word)
            value = {"index": index, "pixel_count": counts[index], **color(word, address),
                     "animation": animation_rows(mc, bank, index)}
            entries.append(value)
            if counts[index]:
                exact[value["arcade_xbgr555"]].append([bank, index])
                quantized[value["genesis_cram"]].append([bank, index])
        bank_results[bank] = {"used_indexes": sorted(counts),
                              "unused_indexes": [i for i in range(16) if i not in counts],
                              "entries": entries}
    return {
        "schema": "arcade_color_audit_v1", "layer": "PC080SN_A", "record": record,
        "status": "backing_map_and_base_complete_writer_reachability_pending",
        "palette_base": f"0x{base:06X}", "palette_source": "0x059D20 via 0x059CA2",
        "maincpu_sha256": graphics.sha(mc), "pc080sn_sha256": graphics.sha(gfx),
        "selector": graphics.compiler.decode_record_selector(mc, record),
        "viewport_status": "positions_saved_camera_and_resident_window_pending",
        "placement_columns": ["record_column", "logical_row", "tile_code",
                              "pc080sn_attr", "maincpu_descriptor_cell_word_address"],
        "backing_map_cells": placement, "patterns": patterns, "banks": bank_results,
        "unique_base_arcade_colors": len(exact), "unique_base_genesis_colors": len(quantized),
        "mode9_backing_map_counts_by_phase": mode9_counts(bank_results),
        "exact_duplicates": {k: v for k, v in exact.items() if len(v) > 1},
        "quantized_only_equivalences": {
            k: v for k, v in quantized.items()
            if len({bank_results[b]["entries"][i]["arcade_xbgr555"] for b, i in v}) > 1
        },
    }


def html_report(results):
    def swatch(entry):
        a = "#%02x%02x%02x" % tuple(entry["arcade_rgb8"])
        g = "#%02x%02x%02x" % tuple(entry["genesis_rgb8"])
        return (f'<span title="index {entry["index"]} arcade {a}, Genesis {g}">'
                f'{entry["index"]:X}<i style="background:{a}"></i>'
                f'<i style="background:{g}"></i></span> ')

    lines = ['<!doctype html><html lang="en"><meta charset="utf-8">',
             '<title>R3-S1 arcade Layer A base colors</title>',
             '<style>body{font:16px system-ui}td,th{padding:5px;text-align:left}'
             'i{display:inline-block;width:14px;height:14px;border:1px solid #777}'
             'span{display:inline-block;white-space:nowrap}</style>',
             '<h1>R3-S1 arcade Layer A base colors</h1>',
             '<p>Swatch pairs show arcade RGB and Genesis quantization. Totals cover the '
             'backing map in its base palette. Conditional phase data is in JSON.</p>',
             '<table><tr><th>Record<th>Unique arcade<th>Unique Genesis<th>Bank<th>Used indexes']
    for r in results:
        for i, (bank, row) in enumerate(r["banks"].items()):
            totals = [r["record"], r["unique_base_arcade_colors"],
                      r["unique_base_genesis_colors"]] if i == 0 else ["", "", ""]
            lines.append("<tr>" + "".join(f"<td>{n}" for n in totals)
                         + f"<td>0x{int(bank):02X}<td>"
                         + "".join(swatch(c) for c in row["entries"] if c["pixel_count"]))
    lines.extend(["</table>", "<h2>Simultaneous Layer A viewport witnesses</h2>",
                  "<p>Sampled conditional camera states. These ranges are not gameplay maxima "
                  "and exclude scripted overwrites. Each mode-9 phase is counted separately.</p>",
                  "<table><tr><th>Record/cursor<th>Samples<th>Arcade base range"
                  "<th>Genesis base range<th>Genesis phase range"])
    for r in results:
        samples = r.get("live_layer_a", {}).get("samples", [])
        if not samples:
            continue
        arcade = [s["base_color_counts"]["arcade"] for s in samples]
        genesis = [s["base_color_counts"]["genesis"] for s in samples]
        phases = [p["genesis"] for s in samples for p in s["mode9_phase_or_retained_counts"]]
        phase_range = f"{min(phases)}–{max(phases)}" if phases else "—"
        lines.append(f'<tr><td>{r["record"]}<td>{len(samples)}<td>{min(arcade)}–{max(arcade)}'
                     f'<td>{min(genesis)}–{max(genesis)}<td>{phase_range}')
    lines.extend(["</table>", "<h2>Conservative simultaneous Layer A terrain bounds</h2>",
                  "<p>Whole intersected tiles and independent camera axes. Each value is the "
                  "largest count in any single base or mode-9 phase, including retained phases. "
                  "Scripted additions are reported separately in the record JSON.</p>",
                  "<table><tr><th>Record/cursor<th>Ordinary Arcade<th>Ordinary Genesis"
                  "<th>All-origin Arcade<th>All-origin Genesis"])
    for r in results:
        bound = r.get("simultaneous_layer_a_bounds")
        if not bound:
            continue
        ordinary = bound["ordinary_46_seed_camera_envelope"]["upper_bound_by_palette_state"]
        fallback = bound["all_camera_origins_upper_bound_by_palette_state"]
        maxima = [max(row[key] for row in rows)
                  for rows in (ordinary, fallback) for key in ("arcade", "genesis")]
        lines.append(f'<tr><td>{r["record"]}' + "".join(f"<td>{n}" for n in maxima))
    return "\n".join(lines + ["</table></html>", ""])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", nargs="*", type=int)
    args = parser.parse_args()
    records = args.records or range(46, 62)
    if any(record not in range(46, 62) for record in records):
        parser.error("records must be in 46–61")
    mc = (ROOT / "build/regions/maincpu.bin").read_bytes()
    gfx = (ROOT / "build/regions/pc080sn.bin").read_bytes()
    base = int.from_bytes(mc[0x59CA2:0x59CA6], "big")
    assert base == 0x4F15A and u16(mc, base + 480 * 2) == 0xFFFF
    prior = json.loads(PRIOR.read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    for record in records:
        value = record_data(mc, gfx, record, prior, base)
        destination = OUT / f"record_{record}.json"
        if destination.exists():
            prior_result = json.loads(destination.read_text())
            if all(value.get(k) == prior_result.get(k)
                   for k in ("maincpu_sha256", "pc080sn_sha256")):
                for key in ("live_layer_a", "simultaneous_layer_a_bounds",
                            "additional_scripted_tiles"):
                    if key in prior_result:
                        value[key] = prior_result[key]
        atomic_write(destination, json.dumps(value, separators=(",", ":")) + "\n")
        print(f"{record}: {value['unique_base_arcade_colors']} arcade / "
              f"{value['unique_base_genesis_colors']} Genesis backing-map base colors", flush=True)
        results = [json.loads(p.read_text()) for p in sorted(OUT.glob("record_*.json"))]
        atomic_write(OUT / "swatches.html", html_report(results))


if __name__ == "__main__":
    main()
