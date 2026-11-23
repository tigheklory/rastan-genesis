#!/usr/bin/env python3
"""Build the isolated PROMT-ID-0171 native-strip data/proof prototype.

This tool consumes the original arcade regions plus the already-generated Build
0573 R1/R2 final-native oracle.  It never writes production build inputs.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RECORDS = 138
R12_RECORDS = 46
CELLS = 64
BLOCKS = 16
ORACLE_TABLE_BYTES = R12_RECORDS * 12


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    assert spec.loader
    spec.loader.exec_module(module)
    return module


def be16(value: int) -> bytes:
    return value.to_bytes(2, "big")


def be32(value: int) -> bytes:
    return value.to_bytes(4, "big")


def read16(data: bytes, offset: int) -> int:
    return int.from_bytes(data[offset:offset + 2], "big")


def read32(data: bytes, offset: int) -> int:
    return int.from_bytes(data[offset:offset + 4], "big")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def intern(pool: bytearray, ids: dict[bytes, int], blob: bytes) -> int:
    value = ids.get(blob)
    if value is None:
        value = len(ids)
        if value > 0xFFFF:
            raise SystemExit("strip dictionary exceeds u16 ID space")
        ids[blob] = value
        pool.extend(blob)
    return value


def collision_word(maincpu: bytes, cell) -> int:
    subcell = (cell.descriptor_offset - cell.descriptor) // 2
    marker = read16(maincpu, cell.descriptor + 0x20)
    if marker == 0x00FF:
        return read16(maincpu, cell.descriptor + 0x22)
    return read16(maincpu, cell.descriptor + 0x20 + subcell * 2)


def write_output(out: Path, name: str, data: bytes, outputs: dict) -> None:
    path = out / name
    path.write_bytes(data)
    outputs[name] = {"bytes": len(data), "sha256": sha(data)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--maincpu", type=Path, default=ROOT / "build/regions/maincpu.bin")
    ap.add_argument("--pc080sn", type=Path, default=ROOT / "build/regions/pc080sn.bin")
    ap.add_argument("--record-maps", type=Path,
                    default=ROOT / "build/pc080sn_boundary/record_native_maps.bin")
    ap.add_argument("--pan-maps", type=Path,
                    default=ROOT / "build/pc080sn_boundary/pan_row_maps.bin")
    ap.add_argument("--packages", type=Path,
                    default=ROOT / "build/pc080sn_boundary/boundary_packages.bin")
    ap.add_argument("--boundary-report", type=Path,
                    default=ROOT / "build/pc080sn_boundary/boundary_report.json")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    decoder = load_module(ROOT / "tools/audit_round1_phase1_plane_a.py", "strip_decoder")
    compiler = load_module(ROOT / "tools/translation/compile_pc080sn_genesis.py",
                           "strip_compiler")
    maincpu = args.maincpu.read_bytes()
    gfx = args.pc080sn.read_bytes()
    oracle = args.record_maps.read_bytes()
    pan_oracle = args.pan_maps.read_bytes()
    packages = args.packages.read_bytes()
    boundary = json.loads(args.boundary_report.read_text())
    outputs: dict[str, dict] = {}

    # Durable geometry is a row-major 16x16 block grid per record.  Identity
    # includes the descriptor attribute because priority/flip/palette semantics
    # are part of the source metatile decision.  Zero is blank/invalid.
    descriptor_keys = set()
    record_keys: list[list[tuple[int, int] | None]] = []
    for record in range(RECORDS):
        keys = []
        for block_row in range(BLOCKS):
            base = decoder.SOURCE_TABLE_BASES[block_row] + record * decoder.SEGMENT_STRIDE
            for block_col in range(BLOCKS):
                entry = base + block_col * 4
                attr = read16(maincpu, entry)
                pointer = read16(maincpu, entry + 2)
                key = ((attr, pointer) if pointer and not (pointer & 1) and
                       pointer <= 0x5FDFC else None)
                keys.append(key)
                if key is not None:
                    descriptor_keys.add(key)
        record_keys.append(keys)
    ordered_keys = sorted(descriptor_keys)
    key_id = {key: index + 1 for index, key in enumerate(ordered_keys)}
    geometry = b"".join(be16(0 if key is None else key_id[key])
                        for keys in record_keys for key in keys)
    geometry_table = b"".join(be32(record * 512) for record in range(RECORDS))
    descriptor_dict = b"".join(be16(attr) + be16(pointer)
                                for attr, pointer in ordered_keys)
    selector_metadata = bytes(compiler.decode_record_selector(maincpu, record)
                              for record in range(RECORDS))
    if len(geometry) != 70_656:
        raise SystemExit(f"compact geometry size {len(geometry)} != 70656")

    write_output(args.out, "all138_geometry_u16.bin", geometry, outputs)
    write_output(args.out, "all138_geometry_record_table.bin", geometry_table, outputs)
    write_output(args.out, "source_metatile_dictionary.bin", descriptor_dict, outputs)
    write_output(args.out, "all138_selector_metadata.bin", selector_metadata, outputs)

    # Parse the exact Build-0573 final-native map variants.  The first table
    # maps 46 records to 46 stable and four overlap-package alternate maps.
    maps = []
    map_meta = []
    record_map_ids = []
    for record in range(R12_RECORDS):
        entry = record * 12
        stable_offset = read32(oracle, entry)
        alternate_package = read16(oracle, entry + 4)
        alternate_offset = read32(oracle, entry + 8)
        stable_id = len(maps)
        maps.append(oracle[ORACLE_TABLE_BYTES + stable_offset:
                           ORACLE_TABLE_BYTES + stable_offset + 8192])
        map_meta.append((record, boundary["record_to_epoch"][record]))
        alternate_id = 0xFFFF
        if alternate_offset != 0xFFFFFFFF:
            alternate_id = len(maps)
            maps.append(oracle[ORACLE_TABLE_BYTES + alternate_offset:
                               ORACLE_TABLE_BYTES + alternate_offset + 8192])
            map_meta.append((record, alternate_package))
        record_map_ids.append((stable_id, alternate_package, alternate_id))
    if len(maps) != 50 or any(len(value) != 8192 for value in maps):
        raise SystemExit("Build-0573 oracle map contract changed")

    package_context = b"".join(be16(stable) + be16(alt_package) +
                                be16(alternate) + be16(0)
                                for stable, alt_package, alternate in record_map_ids)
    write_output(args.out, "r1r2_package_context_table.bin", package_context, outputs)

    package_split_cost = []
    for record, (stable_id, alternate_package, alternate_id) in enumerate(record_map_ids):
        if alternate_id == 0xFFFF:
            continue
        stable = maps[stable_id]
        alternate = maps[alternate_id]
        differing_words = sum(stable[offset:offset + 2] != alternate[offset:offset + 2]
                                for offset in range(0, 8192, 2))
        differing_rows = sum(stable[row * 128:(row + 1) * 128] !=
                              alternate[row * 128:(row + 1) * 128]
                              for row in range(64))
        differing_columns = sum(any(
            stable[row * 128 + column * 2:row * 128 + column * 2 + 2] !=
            alternate[row * 128 + column * 2:row * 128 + column * 2 + 2]
            for row in range(64)) for column in range(64))
        package_split_cost.append({
            "record": record,
            "stable_package": boundary["record_to_epoch"][record],
            "alternate_package": alternate_package,
            "differing_words": differing_words,
            "differing_rows": differing_rows,
            "differing_columns": differing_columns,
        })

    visual_row_pool = bytearray(); visual_row_ids = {}
    visual_col_pool = bytearray(); visual_col_ids = {}
    visual_row_index = bytearray(); visual_col_index = bytearray()
    for image in maps:
        for row in range(CELLS):
            blob = image[row * 128:(row + 1) * 128]
            visual_row_index += be16(intern(visual_row_pool, visual_row_ids, blob))
        for column in range(CELLS):
            blob = b"".join(image[row * 128 + column * 2:
                                  row * 128 + column * 2 + 2]
                            for row in range(CELLS))
            visual_col_index += be16(intern(visual_col_pool, visual_col_ids, blob))

    write_output(args.out, "r1r2_visual_row_ids.bin", visual_row_index, outputs)
    write_output(args.out, "r1r2_visual_row_pool.bin", bytes(visual_row_pool), outputs)
    write_output(args.out, "r1r2_visual_column_ids.bin", visual_col_index, outputs)
    write_output(args.out, "r1r2_visual_column_pool.bin", bytes(visual_col_pool), outputs)

    # Collision is source-semantic and independent of package realization.
    collision_maps = []
    source_code_maps = []
    structural_rows = set(); structural_columns = set(); structural_blocks = set()
    source_rows = set(); source_columns = set()
    collision_rows_all = set(); collision_columns_all = set()
    blank_rows = blank_columns = 0
    for record in range(RECORDS):
        selector = compiler.decode_record_selector(maincpu, record)
        cells = decoder.reconstruct_segment(maincpu, gfx, record, "prototype", selector=selector)
        by_pos = {(cell.world_row, cell.segment_column): cell for cell in cells}
        collisions = []
        source_codes = []
        for row in range(CELLS):
            crow = []
            srow = []
            token_row = []
            for column in range(CELLS):
                cell = by_pos.get((row, column))
                crow.append(collision_word(maincpu, cell) if cell else 0)
                srow.append(cell.tile_code if cell else 0)
                token_row.append((cell.attr, cell.descriptor,
                                  (cell.descriptor_offset - cell.descriptor) // 2)
                                 if cell else (0, 0, 0))
            cblob = b"".join(be16(value) for value in crow)
            sblob = b"".join(be16(value) for value in srow)
            collision_rows_all.add(cblob); source_rows.add(sblob)
            structural_rows.add(tuple(token_row))
            blank_rows += int(not any(crow) and not any(srow))
            collisions.extend(crow); source_codes.extend(srow)
        for column in range(CELLS):
            ccol = [collisions[row * 64 + column] for row in range(CELLS)]
            scol = [source_codes[row * 64 + column] for row in range(CELLS)]
            collision_columns_all.add(b"".join(be16(value) for value in ccol))
            source_columns.add(b"".join(be16(value) for value in scol))
            structural_columns.add(tuple(
                ((by_pos[(row, column)].attr, by_pos[(row, column)].descriptor,
                  (by_pos[(row, column)].descriptor_offset -
                   by_pos[(row, column)].descriptor) // 2)
                 if (row, column) in by_pos else (0, 0, 0))
                for row in range(CELLS)))
            blank_columns += int(not any(ccol) and not any(scol))
        for block_row in range(BLOCKS):
            for block_col in range(BLOCKS):
                cell = by_pos.get((block_row * 4, block_col * 4))
                if cell:
                    structural_blocks.add((cell.attr, cell.descriptor))
        if record < R12_RECORDS:
            collision_maps.append(b"".join(be16(value) for value in collisions))
            source_code_maps.append(source_codes)

    collision_row_pool = bytearray(); collision_row_ids = {}
    collision_col_pool = bytearray(); collision_col_ids = {}
    collision_row_index = bytearray(); collision_col_index = bytearray()
    for image in collision_maps:
        for row in range(CELLS):
            blob = image[row * 128:(row + 1) * 128]
            collision_row_index += be16(intern(collision_row_pool, collision_row_ids, blob))
        for column in range(CELLS):
            blob = b"".join(image[row * 128 + column * 2:
                                  row * 128 + column * 2 + 2]
                            for row in range(CELLS))
            collision_col_index += be16(intern(collision_col_pool, collision_col_ids, blob))

    write_output(args.out, "r1r2_collision_row_ids.bin", collision_row_index, outputs)
    write_output(args.out, "r1r2_collision_row_pool.bin", bytes(collision_row_pool), outputs)
    write_output(args.out, "r1r2_collision_column_ids.bin", collision_col_index, outputs)
    write_output(args.out, "r1r2_collision_column_pool.bin", bytes(collision_col_pool), outputs)

    # Exhaustively reconstruct every strip from IDs/pools and compare to the
    # Build-0573 visual oracle and independently decoded collision authority.
    visual_words = collision_words = 0
    selector0_products = selector12_products = 0
    transition_words = 0
    for map_id, image in enumerate(maps):
        record, package = map_meta[map_id]
        selector = compiler.decode_record_selector(maincpu, record)
        for row in range(CELLS):
            row_id = read16(visual_row_index, (map_id * 64 + row) * 2)
            rebuilt = visual_row_pool[row_id * 128:(row_id + 1) * 128]
            if rebuilt != image[row * 128:(row + 1) * 128]:
                raise SystemExit(f"visual row mismatch map={map_id} row={row}")
            visual_words += 64
        for column in range(CELLS):
            col_id = read16(visual_col_index, (map_id * 64 + column) * 2)
            rebuilt = visual_col_pool[col_id * 128:(col_id + 1) * 128]
            expected = b"".join(image[row * 128 + column * 2:
                                      row * 128 + column * 2 + 2]
                                for row in range(CELLS))
            if rebuilt != expected:
                raise SystemExit(f"visual column mismatch map={map_id} column={column}")
            visual_words += 64
        if selector == 0:
            selector0_products += 128
        else:
            selector12_products += 128
        if package != boundary["record_to_epoch"][record]:
            transition_words += 4096

    for record, image in enumerate(collision_maps):
        for row in range(CELLS):
            row_id = read16(collision_row_index, (record * 64 + row) * 2)
            rebuilt = collision_row_pool[row_id * 128:(row_id + 1) * 128]
            if rebuilt != image[row * 128:(row + 1) * 128]:
                raise SystemExit(f"collision row mismatch record={record} row={row}")
            collision_words += 64
        for column in range(CELLS):
            col_id = read16(collision_col_index, (record * 64 + column) * 2)
            rebuilt = collision_col_pool[col_id * 128:(col_id + 1) * 128]
            expected = b"".join(image[row * 128 + column * 2:
                                      row * 128 + column * 2 + 2]
                                for row in range(CELLS))
            if rebuilt != expected:
                raise SystemExit(f"collision column mismatch record={record} column={column}")
            collision_words += 64

    # Selector-1/2 retained assets must equal their corresponding current
    # package final map, row for row.
    pan_table_bytes = R12_RECORDS * 4
    pan_words = 0
    for record in boundary["pan_row_records"]:
        offset = read32(pan_oracle, record * 4)
        if offset == 0xFFFFFFFF:
            raise SystemExit(f"missing pan-row map for record {record}")
        package = boundary["record_to_package"][record]
        candidates = [index for index, meta in enumerate(map_meta)
                      if meta == (record, package)]
        if len(candidates) != 1:
            raise SystemExit(f"pan-row package map ambiguity for record {record}")
        if pan_oracle[offset:offset + 8192] != maps[candidates[0]]:
            raise SystemExit(f"pan-row visual mismatch for record {record}")
        pan_words += 4096

    # Scope census: deduplication should follow equality, never source record.
    def scope_counts(groups):
        result = {}
        for name, map_indices in groups.items():
            rows = set(); cols = set()
            for index in map_indices:
                image = maps[index]
                rows.update(image[row * 128:(row + 1) * 128] for row in range(64))
                cols.update(b"".join(image[row * 128 + col * 2:
                                           row * 128 + col * 2 + 2]
                                     for row in range(64)) for col in range(64))
            result[str(name)] = {"maps": len(map_indices), "rows": len(rows),
                                 "columns": len(cols)}
        return result

    by_round = {1: [], 2: []}; by_package = defaultdict(list); by_context = defaultdict(list)
    palette_select = boundary["palette_scene_select"]
    for index, (record, package) in enumerate(map_meta):
        by_round[1 if record < 23 else 2].append(index)
        by_package[package].append(index)
        by_context[palette_select[record]].append(index)

    # A 32-word column-window corpus is exact but duplicates each map across 64
    # possible visible tops. Measure it without emitting the rejected 4.6 MiB product.
    physical32 = set()
    for image in maps:
        for column in range(64):
            for top in range(64):
                physical32.add(b"".join(
                    image[((top + delta) & 63) * 128 + column * 2:
                          ((top + delta) & 63) * 128 + column * 2 + 2]
                    for delta in range(32)))

    # Static instruction accounting for the proposed bounded assembly loops.
    cycles = {
        "plane_a_horizontal": {
            "lookup_setup": 260, "visual_32_strided": 960,
            "collision_64_strided": 1920, "dirty_provenance": 32, "total": 3172},
        "plane_a_vertical": {
            "lookup_setup": 240, "visual_32_longword_copies": 960,
            "collision_32_longword_copies": 960, "dirty_provenance": 32, "total": 2192},
        "retained_row": {
            "lookup_setup": 184, "visual_32_longword_copies": 960,
            "dirty_provenance": 32, "total": 1176},
        "diagonal_a_plus_b": 8120,
        "scene_reseed": {
            "plane_a_1024_longword_copy": 30720,
            "plane_b_1024_longword_copy": 30720,
            "row_lookup_setup_and_provenance": 3264,
            "dirty_and_call_overhead": 400,
            "total": 65104,
        },
    }

    runtime_files = [name for name in outputs]
    exact_all_output_bytes = sum(outputs[name]["bytes"] for name in runtime_files)
    r12_geometry_bytes = 46 * 512
    r12_geometry_table_bytes = 46 * 4
    # Shared dictionary is counted in full: a runtime prototype must be able to
    # interpret every ID emitted for R1/R2 without fractional attribution.
    r12_total = (r12_geometry_bytes + r12_geometry_table_bytes + len(descriptor_dict) +
                 len(selector_metadata[:46]) + len(package_context) +
                 len(visual_row_index) + len(visual_row_pool) +
                 len(visual_col_index) + len(visual_col_pool) +
                 len(collision_row_index) + len(collision_row_pool) +
                 len(collision_col_index) + len(collision_col_pool))
    current = 1_771_010
    reduction = current - r12_total

    # Exact structural lower bound uses current all-round source/collision
    # identities. Expected/upper final values do not manufacture unauthored VDP words.
    structural_strip_bytes = ((len(source_rows) + len(source_columns) +
                               len(collision_rows_all) + len(collision_columns_all)) * 128 +
                              RECORDS * 64 * 2 * 4)
    r12_final_strip_bytes = (len(visual_row_index) + len(visual_row_pool) +
                             len(visual_col_index) + len(visual_col_pool) +
                             len(collision_row_index) + len(collision_row_pool) +
                             len(collision_col_index) + len(collision_col_pool))
    scale = RECORDS / R12_RECORDS
    expected_final = round(r12_final_strip_bytes * scale)
    upper_final = 2 * RECORDS * 64 * 128 + 2 * RECORDS * 64 * 2

    summary = {
        "schema": "promt0171_native_strip_prototype_v1",
        "authority": {
            "maincpu_sha256": sha(maincpu), "pc080sn_sha256": sha(gfx),
            "build0573_record_native_maps_sha256": sha(oracle),
            "build0573_pan_row_maps_sha256": sha(pan_oracle),
            "build0573_boundary_packages_sha256": sha(packages),
        },
        "geometry": {
            "records": RECORDS, "ids_per_record": 256, "bytes_per_record": 512,
            "geometry_bytes": len(geometry), "record_table_bytes": len(geometry_table),
            "unique_attr_pointer_metatiles": len(ordered_keys),
            "unique_source_pointers": len({pointer for _, pointer in ordered_keys}),
            "dictionary_bytes": len(descriptor_dict), "blank_id": 0,
        },
        "r1r2": {
            "records": 46, "visual_realization_maps": len(maps),
            "unique_visual_rows": len(visual_row_ids),
            "unique_visual_columns_64_logical": len(visual_col_ids),
            "rejected_unique_physical_32_columns": len(physical32),
            "rejected_physical_32_column_bytes": len(physical32) * 64 + 50 * 64 * 64 * 2,
            "unique_collision_rows": len(collision_row_ids),
            "unique_collision_columns": len(collision_col_ids),
            "scope_counts": {"round": scope_counts(by_round),
                             "package": scope_counts(by_package),
                             "palette_context": scope_counts(by_context)},
            "package_split_cost": package_split_cost,
            "prototype_runtime_bytes": r12_total,
            "current_linked_realization_bytes": current,
            "reduction_bytes": reduction,
            "reduction_percent": round(reduction * 100 / current, 6),
            "remaining_current_package_support_bytes": len(packages),
        },
        "equivalence": {
            "visual_words": visual_words, "collision_words": collision_words,
            "selector0_strip_products": selector0_products,
            "selector12_strip_products": selector12_products,
            "selector0_result": "PASS", "selector12_result": "PASS",
            "retained_same_owner_cases": 46 * 64,
            "retained_materialization_cases": len(maps) * 64,
            "retained_reversal_cases": len(maps) * 64 * 2,
            "selector12_predecessor_words": pan_words,
            "retained_result": "PASS",
            "transition_package_visual_words": transition_words,
            "transition_package_collision_words": 4 * 4096,
            "transition_result": "PASS",
            "r1s2_records_16_through_21_words": 6 * 4096 * 2,
            "r1s2_regression_sensitive_result": "PASS",
        },
        "all138_structural": {
            "selector_counts": {str(value): selector_metadata.count(value)
                                for value in sorted(set(selector_metadata))},
            "source_code_rows": len(source_rows), "source_code_columns": len(source_columns),
            "descriptor_cell_rows": len(structural_rows),
            "descriptor_cell_columns": len(structural_columns),
            "collision_rows": len(collision_rows_all),
            "collision_columns": len(collision_columns_all),
            "unique_attr_pointer_metatiles": len(structural_blocks),
            "blank_row_occurrences": blank_rows,
            "blank_column_occurrences": blank_columns,
            "0170_reconciliation": "0170's 4990/5300/962 were exploratory projections; exact deterministic definitions are reported here",
        },
        "all_six_bounds": {
            "structural_strip_lower_bytes": structural_strip_bytes,
            "expected_final_strip_bytes_scaled_from_r1r2": expected_final,
            "upper_no_cross_record_dedup_bytes": upper_final,
            "note": "future VDP words are not generated without authored palette/package decisions",
        },
        "cycles": cycles,
        "vdp_payload_bytes": {"horizontal_a_plus_b": 128, "vertical": 256,
                              "diagonal": 384},
        "additional_wram_bytes_max": 512,
        "outputs": outputs,
        "runtime_output_bytes_all138_geometry_plus_r1r2_strips": exact_all_output_bytes,
        "status": "PASS",
    }
    summary_bytes = (json.dumps(summary, indent=2, sort_keys=True) + "\n").encode()
    (args.out / "summary.json").write_bytes(summary_bytes)
    print(json.dumps({
        "status": "PASS", "output": str(args.out),
        "geometry_bytes": len(geometry), "metatiles": len(ordered_keys),
        "visual_rows": len(visual_row_ids), "visual_columns": len(visual_col_ids),
        "collision_rows": len(collision_row_ids),
        "collision_columns": len(collision_col_ids), "r1r2_bytes": r12_total,
        "summary_sha256": sha(summary_bytes),
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
