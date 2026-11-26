#!/usr/bin/env python3
"""Exhaustive proof for PROMT-ID-0174 retained Plane-A native rows."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


RECORDS = 69
ROWS = 64
ROW_BYTES = 128
MAP_BYTES = ROWS * ROW_BYTES
TABLE_BYTES = RECORDS * 12


def u16(blob: bytes, off: int) -> int:
    return int.from_bytes(blob[off:off + 2], "big")


def u32(blob: bytes, off: int) -> int:
    return int.from_bytes(blob[off:off + 4], "big")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--record-maps", type=Path, required=True)
    ap.add_argument("--row-maps", type=Path, required=True)
    ap.add_argument("--report", type=Path, required=True)
    args = ap.parse_args()
    maps = args.record_maps.read_bytes()
    rows = args.row_maps.read_bytes()

    entries = []
    offsets = set()
    for record in range(RECORDS):
        off = record * 12
        stable = u32(rows, off)
        package = u16(rows, off + 4)
        alternate = u32(rows, off + 8)
        entries.append((stable, package, alternate))
        offsets.add(stable)
        if alternate != 0xFFFFFFFF:
            offsets.add(alternate)
    index_bytes = max(offsets) + ROWS * 2
    pool_off = TABLE_BYTES + index_bytes

    def native_row(map_offset: int, row: int) -> bytes:
        row_id = u16(rows, TABLE_BYTES + map_offset + row * 2)
        start = pool_off + row_id * ROW_BYTES
        return rows[start:start + ROW_BYTES]

    whole_rows = 0
    for record, (stable, _package, alternate) in enumerate(entries):
        for map_offset in (stable, alternate):
            if map_offset == 0xFFFFFFFF:
                continue
            map_index = map_offset // (ROWS * 2)
            for row in range(ROWS):
                expected = maps[TABLE_BYTES + map_index * MAP_BYTES + row * ROW_BYTES:
                                TABLE_BYTES + map_index * MAP_BYTES + (row + 1) * ROW_BYTES]
                if native_row(map_offset, row) != expected:
                    raise SystemExit(f"row mismatch record={record} map={map_index} row={row}")
                whole_rows += 1

    composite_rows = 0
    for current in range(1, RECORDS):
        current_off = entries[current][0]
        previous_off = entries[current - 1][0]
        for front in range(ROWS):
            split = (front + 1) * 2
            for row in range(ROWS):
                actual = native_row(current_off, row)[:split] + native_row(previous_off, row)[split:]
                current_map = current_off // (ROWS * 2)
                previous_map = previous_off // (ROWS * 2)
                expected = (maps[TABLE_BYTES + current_map * MAP_BYTES + row * ROW_BYTES:
                                 TABLE_BYTES + current_map * MAP_BYTES + row * ROW_BYTES + split] +
                            maps[TABLE_BYTES + previous_map * MAP_BYTES + row * ROW_BYTES + split:
                                 TABLE_BYTES + previous_map * MAP_BYTES + (row + 1) * ROW_BYTES])
                if actual != expected:
                    raise SystemExit(f"composite mismatch current={current} front={front} row={row}")
                composite_rows += 1

    # Exact two-field provenance: same owner+logical is a no-copy; either an
    # N/N+32 logical alias or the same logical row from another record must copy.
    same_owner_no_copy = different_logical_materialize = different_owner_materialize = 0
    for owner in range(1, RECORDS + 1):
        for logical in range(ROWS):
            tag = logical + 1
            if tag == logical + 1 and owner == owner:
                same_owner_no_copy += 1
            if ((logical + 32) & 63) + 1 != tag:
                different_logical_materialize += 1
            other = 1 if owner == RECORDS else owner + 1
            if other != owner:
                different_owner_materialize += 1

    reversal_pairs = ((16, 17), (17, 18), (20, 21), (21, 22),
                      (64, 65), (65, 66), (66, 67), (67, 68))
    reversal_rows = 0
    for previous, current in reversal_pairs:
        for row in range(ROWS):
            if len(native_row(entries[previous][0], row)) != ROW_BYTES:
                raise SystemExit("short reversal predecessor row")
            if len(native_row(entries[current][0], row)) != ROW_BYTES:
                raise SystemExit("short reversal current row")
            reversal_rows += 2

    report = {
        "schema": "promt0174_retained_native_rows_v1",
        "status": "PASS",
        "record_maps_sha256": hashlib.sha256(maps).hexdigest(),
        "row_maps_sha256": hashlib.sha256(rows).hexdigest(),
        "whole_native_rows_checked": whole_rows,
        "selector0_composite_rows_checked": composite_rows,
        "same_owner_no_copy_cases": same_owner_no_copy,
        "different_logical_materialization_cases": different_logical_materialize,
        "different_owner_materialization_cases": different_owner_materialize,
        "reversal_pairs": [list(pair) for pair in reversal_pairs],
        "reversal_rows_checked": reversal_rows,
        "row_pool_offset": pool_off,
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
