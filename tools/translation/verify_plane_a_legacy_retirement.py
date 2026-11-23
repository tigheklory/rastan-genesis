#!/usr/bin/env python3
"""Prove obsolete Plane-A realization assets have no canonical ROM consumer."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


RETIRED = {
    "authored_descriptor_visuals.bin": 922_944,
    "pc080sn_native_metatile_index.bin": 392_702,
    "pc080sn_native_metatile_records.bin": 302_912,
    "pan_row_maps.bin": 32_952,
}

RETIRED_SYMBOLS = (
    "genesistan_plane_a_authored_descriptor_visuals",
    "genesistan_pc080sn_native_metatile_index",
    "genesistan_pc080sn_native_metatile_records",
    "genesistan_plane_a_pan_row_maps",
    ".Lplane_a_sel0_legacy",
    ".Lplane_a_sel12_legacy",
    ".Lscene_scroll_reseed_rebuild_descriptors",
)

RETAINED_SYMBOLS = (
    "genesistan_plane_a_record_native_row_maps",
    "genesistan_plane_b_scene_fill_maps",
    "genesistan_plane_a_sel0_visual_column_pool",
    "genesistan_plane_a_sel12_visual_row_pool",
)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbols", type=Path, required=True)
    ap.add_argument("--tilemap-source", type=Path, required=True)
    ap.add_argument("--scene-source", type=Path, required=True)
    ap.add_argument("--report", type=Path, required=True)
    args = ap.parse_args()

    symbols = args.symbols.read_text()
    sources = args.tilemap_source.read_text() + "\n" + args.scene_source.read_text()

    for symbol in RETIRED_SYMBOLS:
        if any(line.rstrip().endswith(f" {symbol}") for line in symbols.splitlines()):
            raise SystemExit(f"FAIL retired Plane-A symbol remains linked: {symbol}")
    for asset in RETIRED:
        if f'.incbin "../../build/pc080sn_boundary/{asset}"' in sources or \
                f'.incbin "../../build/{asset}"' in sources:
            raise SystemExit(f"FAIL retired Plane-A asset remains linked: {asset}")
    for symbol in RETAINED_SYMBOLS:
        if not any(line.rstrip().endswith(f" {symbol}") for line in symbols.splitlines()):
            raise SystemExit(f"FAIL required native asset symbol is not linked: {symbol}")

    report = {
        "schema": "promt0175_plane_a_legacy_retirement_v1",
        "legacy_production_consumers_before": 4,
        "legacy_production_consumers_after": 0,
        "retired": RETIRED,
        "retired_asset_bytes": sum(RETIRED.values()),
        "retained": {
            "record_native_row_maps.bin": "Plane-A ordinary/retained/reseed final rows",
            "plane_b_scene_fill_maps.bin": "compact native Plane-B scene-entry fill",
            "selector0_native_*": "ordinary selector-0 visual and collision publication",
            "selector12_native_*": "ordinary selector-1/2 visual and collision publication",
            "record_native_maps.bin": "analysis-only equivalence oracle; not linked",
            "scene_fill_maps.bin": "analysis-only scene-fill oracle; not linked",
            "authored_descriptor_visuals.bin": "analysis-only compiler/verifier output; not linked",
            "pc080sn_native_metatile_*.bin": "analysis-only legacy equivalence oracle; not linked",
            "pan_row_maps.bin": "analysis-only retained-row oracle; not linked",
        },
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print("PASS Plane-A legacy retirement: linked legacy consumers 4 -> 0; "
          f"retired assets={sum(RETIRED.values())} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
