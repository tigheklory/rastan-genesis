#!/usr/bin/env python3
"""Exhaustively verify production selector-0 native-strip assets.

The visual oracle is the current production final-native record map.  Collision
is decoded independently from original arcade descriptor/metatile data through
the established clean-room decoder.  No analysis/prototype output is consumed.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RECORDS = 46
CELLS = 64
MAP_BYTES = CELLS * CELLS * 2
RECORD_MAP_TABLE_BYTES = RECORDS * 12


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    assert spec.loader
    spec.loader.exec_module(module)
    return module


def u16(data: bytes, offset: int) -> int:
    return int.from_bytes(data[offset:offset + 2], "big")


def u32(data: bytes, offset: int) -> int:
    return int.from_bytes(data[offset:offset + 4], "big")


def collision_word(maincpu: bytes, cell) -> int:
    subcell = (cell.descriptor_offset - cell.descriptor) // 2
    marker = u16(maincpu, cell.descriptor + 0x20)
    if marker == 0x00FF:
        return u16(maincpu, cell.descriptor + 0x22)
    return u16(maincpu, cell.descriptor + 0x20 + subcell * 2)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--maincpu", type=Path, required=True)
    ap.add_argument("--pc080sn", type=Path, required=True)
    ap.add_argument("--record-maps", type=Path, required=True)
    ap.add_argument("--metadata", type=Path, required=True)
    ap.add_argument("--visual-ids", type=Path, required=True)
    ap.add_argument("--visual-pool", type=Path, required=True)
    ap.add_argument("--collision-ids", type=Path, required=True)
    ap.add_argument("--collision-pool", type=Path, required=True)
    ap.add_argument("--report", type=Path, required=True)
    args = ap.parse_args()

    compiler = load_module(ROOT / "tools/translation/compile_pc080sn_genesis.py",
                           "selector0_verify_compiler")
    decoder = load_module(ROOT / "tools/audit_round1_phase1_plane_a.py",
                          "selector0_verify_decoder")
    maincpu = args.maincpu.read_bytes()
    pc080sn = args.pc080sn.read_bytes()
    old_maps = args.record_maps.read_bytes()
    metadata = args.metadata.read_bytes()
    visual_ids = args.visual_ids.read_bytes()
    visual_pool = args.visual_pool.read_bytes()
    collision_ids = args.collision_ids.read_bytes()
    collision_pool = args.collision_pool.read_bytes()
    report = json.loads(args.report.read_text())

    if len(metadata) != RECORDS * 12:
        raise SystemExit(f"metadata size {len(metadata)} != {RECORDS * 12}")
    for name, path in (("selector0_native_strip_metadata.bin", args.metadata),
                       ("selector0_native_visual_column_ids.bin", args.visual_ids),
                       ("selector0_native_visual_column_pool.bin", args.visual_pool),
                       ("selector0_native_collision_column_ids.bin", args.collision_ids),
                       ("selector0_native_collision_column_pool.bin", args.collision_pool)):
        payload = path.read_bytes()
        expected = report["outputs"][name]
        if len(payload) != expected["bytes"]:
            raise SystemExit(f"{name}: size mismatch")
        if hashlib.sha256(payload).hexdigest() != expected["sha256"]:
            raise SystemExit(f"{name}: hash mismatch")

    visual_columns = collision_columns = transition_maps = selector0_records = 0
    for record in range(RECORDS):
        selector = compiler.decode_record_selector(maincpu, record)
        meta = record * 12
        stable_new = u16(metadata, meta)
        alt_package_new = u16(metadata, meta + 2)
        alternate_new = u16(metadata, meta + 4)
        collision_map = u16(metadata, meta + 6)
        old = record * 12
        stable_old = u32(old_maps, old) // MAP_BYTES
        alt_package_old = u16(old_maps, old + 4)
        alternate_offset = u32(old_maps, old + 8)
        if selector != 0:
            if (stable_new, alt_package_new, alternate_new, collision_map) != (
                    0xFFFF, 0xFFFF, 0xFFFF, 0xFFFF):
                raise SystemExit(f"record {record}: non-selector-0 metadata is live")
            continue

        selector0_records += 1
        expected_maps = [(stable_new, stable_old)]
        if alternate_offset != 0xFFFFFFFF:
            if alt_package_new != alt_package_old or alternate_new == 0xFFFF:
                raise SystemExit(f"record {record}: overlap metadata mismatch")
            expected_maps.append((alternate_new, alternate_offset // MAP_BYTES))
            transition_maps += 1
        elif alternate_new != 0xFFFF or alt_package_new != 0xFFFF:
            raise SystemExit(f"record {record}: unexpected alternate map")

        for new_map, old_map in expected_maps:
            image = old_maps[RECORD_MAP_TABLE_BYTES + old_map * MAP_BYTES:
                             RECORD_MAP_TABLE_BYTES + (old_map + 1) * MAP_BYTES]
            for column in range(CELLS):
                strip_id = u16(visual_ids, (new_map * CELLS + column) * 2)
                actual = visual_pool[strip_id * 128:(strip_id + 1) * 128]
                expected = b"".join(
                    image[row * 128 + column * 2:row * 128 + column * 2 + 2]
                    for row in range(CELLS))
                if actual != expected:
                    raise SystemExit(f"visual mismatch record={record} map={new_map} "
                                     f"column={column}")
                visual_columns += 1

        cells = decoder.reconstruct_segment(maincpu, pc080sn, record,
                                            "selector0-production-verify",
                                            selector=selector)
        by_position = {(cell.world_row, cell.segment_column): cell for cell in cells}
        for column in range(CELLS):
            strip_id = u16(collision_ids, (collision_map * CELLS + column) * 2)
            actual = collision_pool[strip_id * 128:(strip_id + 1) * 128]
            expected = b"".join(
                collision_word(maincpu, by_position[(row, column)]).to_bytes(2, "big")
                if (row, column) in by_position else b"\0\0"
                for row in range(CELLS))
            if actual != expected:
                raise SystemExit(f"collision mismatch record={record} column={column}")
            collision_columns += 1

    expected_eq = report["equivalence"]
    if visual_columns != expected_eq["visual_columns_checked_linked"]:
        raise SystemExit("visual equivalence count disagrees with compiler report")
    if collision_columns != expected_eq["collision_columns_checked_linked"]:
        raise SystemExit("collision equivalence count disagrees with compiler report")
    if transition_maps != expected_eq["transition_maps_checked"]:
        raise SystemExit("transition equivalence count disagrees with compiler report")
    if report.get("status") != "PASS":
        raise SystemExit("compiler report is not PASS")
    print(json.dumps({
        "status": "PASS", "selector0_records": selector0_records,
        "visual_columns": visual_columns, "collision_columns": collision_columns,
        "transition_maps": transition_maps,
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
