#!/usr/bin/env python3
"""Replay selector-0 name residency from saved audit records at stated camera poses.

This is a conditional spatial reconstruction. It does not simulate the player,
claim every pose is reachable, or include scripted name-table overwrites.
"""
import argparse
from functools import lru_cache
import json

import audit_r3s1_layer_a as base

FIRST = 46
LAST = 61


def ring_owner(physical_column, publications):
    """Last writer of this physical column after the seed and N publications."""
    logical_end = 63 + publications
    logical = logical_end - ((logical_end - physical_column) & 63)
    return FIRST + logical // 64, logical & 63


def sample(maps, pixels, palette, publications, x, y):
    # Original MAME PC080SN: Layer A scroll X/Y negates the retained register
    # value. Fixed X displacement is -16 and the screen starts at Y=8.
    left, top = x + 16, y + 8
    by_bank = {}
    columns = []
    for column in range(left // 8, (left + 319) // 8 + 1):
        owner, source_x = ring_owner(column & 63, publications)
        x0 = max(0, left - column * 8)
        x1 = min(8, left + 320 - column * 8)
        columns.append([column & 63, owner, source_x, x0, x1])
        for row in range(top // 8, (top + 239) // 8 + 1):
            code, attr = maps[owner][source_x, row & 63]
            y0 = max(0, top - row * 8)
            y1 = min(8, top + 240 - row * 8)
            mask = pixels(code, attr >> 14, x0, x1, y0, y1)
            if mask:
                bank = attr & 0x1FF
                by_bank[bank] = by_bank.get(bank, 0) | mask

    entries = {bank: [i for i in range(1, 16) if mask & (1 << i)]
               for bank, mask in sorted(by_bank.items())}
    cursor = FIRST + 1 + publications // 64
    group, subcolumn = divmod(publications % 64, 4)
    live_entries = [palette[bank, index] for bank, indexes in entries.items() for index in indexes]

    def colors(phase=None):
        words = []
        for entry in live_entries:
            track = next((t for t in entry["animation"] if t["mode"] == 9), None)
            words.append(track["phases"][phase] if track and phase is not None else entry)
        return {"arcade": len({c["arcade_xbgr555"] for c in words}),
                "genesis": len({c["genesis_cram"] for c in words})}

    mode_possible = (cursor, group) >= (51, 9)
    return {"cursor": cursor, "group": group, "subcolumn": subcolumn,
            "published_after_seed": publications, "camera_x": x, "camera_y": y,
            "viewport_origin": [left & 511, top & 511],
            "visible_column_owners": columns, "used_bank_indexes": entries,
            "base_color_counts": colors(),
            "mode9_phase_or_retained_counts": [colors(i) for i in range(4)] if mode_possible else [],
            "mode9_state": (
                "before_arm" if not mode_possible else
                "phase_or_unarmed" if cursor < 54 else "phase_retained_or_unarmed_pending_gate"
            )}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", type=int, nargs="*")
    args = parser.parse_args()
    records = args.records or range(FIRST, LAST + 1)
    if any(r < FIRST or r > LAST for r in records):
        parser.error("expected records 46–61")
    saved = {r: json.loads((base.OUT / f"record_{r}.json").read_text())
             for r in range(FIRST, LAST + 1)}
    maps = {r: {(x, y): (code, attr) for x, y, code, attr, _ in d["backing_map_cells"]}
            for r, d in saved.items()}
    palette = {(int(bank), entry["index"]): entry
               for d in saved.values() for bank, data in d["banks"].items()
               for entry in data["entries"]}
    assert all(d["selector"] == 0 for d in saved.values())
    assert all(len(m) == 4096 for m in maps.values())
    gfx = (base.ROOT / "build/regions/pc080sn.bin").read_bytes()
    mc = (base.ROOT / "build/regions/maincpu.bin").read_bytes()
    assert all(d["pc080sn_sha256"] == base.graphics.sha(gfx)
               and d["maincpu_sha256"] == base.graphics.sha(mc) for d in saved.values())
    # Independently check the saved map against the ROM operands used by
    # $0502CC (descriptor start) and $0559B4/$0559FC (attr/cell).
    for r, mapping in maps.items():
        for (x, y), (code, attr) in mapping.items():
            descriptor = 0x1691C + (y // 4) * 0x22C0 + r * 0x40 + (x // 4) * 4
            metatile = base.u16(mc, descriptor + 2)
            assert attr == base.u16(mc, descriptor)
            assert code == base.u16(mc, metatile + (y % 4) * 8 + (x % 4) * 2) & 0x3FFF

    @lru_cache(maxsize=None)
    def pixels(code, flip, x0, x1, y0, y1):
        data = base.graphics.pixels8(gfx[code * 32:(code + 1) * 32])
        mask = 0
        for y in range(y0, y1):
            for x in range(x0, x1):
                index = data[(7 - y if flip & 2 else y) * 8 + (7 - x if flip & 1 else x)]
                mask |= 1 << index
        return mask & ~1

    seed = [base.u16(mc, 0x50850 + 47 * 12 + i * 2) for i in range(6)]
    assert seed[:4] == [0, 0, 0, 256]
    assert ring_owner(0, 0) == (46, 0)
    assert ring_owner(0, 1) == (47, 0)
    assert ring_owner(1, 1) == (46, 1)
    assert ring_owner(63, 64) == (47, 63)
    assert ring_owner(0, 65) == (48, 0)

    for r in records:
        samples = []
        if r == FIRST:
            poses = [(0, x, 0) for x in (0, 80, 160)]
        else:
            poses = []
            for step in (0, 1, 32, 35, 36, 37, 48, 63):
                n = (r - FIRST - 1) * 64 + step
                # Unit-step reference path. Init subpixel is 8, so the
                # first publication is at x=161 and the second at x=168.
                x = 160 if n == 0 else (161 if n == 1 else 160 + 8 * (n - 1))
                for retreat in (0, 80, 160):
                    # Sample the mechanical Y envelope more closely at the
                    # mode-9 arm and the first disable cursor.
                    ys = (0, 64, 128, 192, 248) if (
                        (r == 51 and step >= 35) or r in (52, 53) or (r, step) == (54, 0)
                    ) else (0,)
                    poses.extend((n, x - retreat, y) for y in ys)
        for n, x, y in poses:
            samples.append(sample(maps, pixels, palette, n, x, y))
        result = saved[r]
        result["live_layer_a"] = {
            "status": "conditional_spatial_reconstruction",
            "size": [320, 240],
            "seed_record": 46, "seed_cursor": 47, "seed_camera_tuple": seed,
            "column_fields": ["physical_column", "record", "record_column", "clip_x0", "clip_x1_exclusive"],
            "viewport_note": "Original arcade full-resolution pixel clips at selected camera coordinates. "
                             "Horizontal reversal leaves the publication frontier unchanged. "
                             "No scripted overwrites, reachability proof, or full camera envelope.",
            "samples": samples,
        }
        base.atomic_write(base.OUT / f"record_{r}.json",
                          json.dumps(result, separators=(",", ":")) + "\n")
        base.atomic_write(base.OUT / "swatches.html", base.html_report(list(saved.values())))
        print(f"{r}: {len(samples)} Layer A viewport witnesses saved", flush=True)


if __name__ == "__main__":
    main()
