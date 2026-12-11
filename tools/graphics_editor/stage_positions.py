#!/usr/bin/env python3
"""PROMT-ID-0317 - stage position -> palette configuration resolution for the Palette Composer.

The Composer browses by Round / Subround / backing record.  For a progressive (palette-profile/v2) scene
this module answers "which Test 3.0 geography applies at backing record N" from the original arcade data,
not from geography-name ranges:

* the original R3 scroll progression (seed 46) from audit_r3s1_layer_b.progression via the established
  comparison tool (tools/graphics_optimizer/compare_arcade_genesis.py): every camera row gives its Layer-A
  publication frontier and its original bank-9 sunset row;
* the comparison tool's PRESETS table (backing record -> applicable terrain owner at a representative
  seed-46 scroll position) for the default configuration of each record;
* the consolidated terrain package (terrain_configurations.json): configuration predecessor chain and its
  'through publication N' bounds, which give every further configuration reachable inside the record.

A backing record is the compare tool's definition: camera x in [(N-46)*512, (N-45)*512).
Only scenes with this source data are supported; every other scene reports why automatic resolution is
unavailable instead of guessing.  Read-only: nothing here writes profiles or builds a ROM.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OPT = ROOT / "tools/graphics_optimizer"
PACKAGE = ROOT / "analysis/graphics_optimizer/r3s1_regional_color_analysis/consolidated_terrain"
R3S1 = "PAL-R3-S1-PLANEA-OUTDOOR"
SEED = 46
RECORD_PX = 512
SOURCE = ("original seed-46 scroll progression (audit_r3s1_layer_b.progression) + compare_arcade_genesis.PRESETS "
          "+ consolidated_terrain/terrain_configurations.json bounds")

# Display names only (one consistent vocabulary: region, then the record span it covers).  Which geography
# applies where is computed below from the source data, never from these strings.
LABELS = {
    "entry-46": "Cave entrance",
    "46-47": "Cave", "47-48": "Cave", "48-49": "Cave", "49-50": "Cave before the waterfall",
    "waterfall": "Waterfall",
    "51_52": "Waterfall to masonry",
    "52_53_qualified": "Masonry approach (restored checkpoint form)",
    "53_54": "Masonry passage", "54_55": "Masonry passage",
    "55_56_opaque_prefix": "Masonry before the gap",
    "55_56-handoff": "Masonry / exterior handoff",
    "exterior": "Exterior (sunset begins)",
    "56_57": "Exterior", "57_58": "Exterior",
    "58_59-prefix": "Exterior to fortress staging",
    "58_59-joint": "Fortress joint",
    "59_60": "Fortress ground", "60_61": "Fortress",
    "61_exit": "Fortress exit",
}


def _span(geo: str) -> str:
    nums = [int(x) for x in re.findall(r"\d+", geo)]
    if not nums:
        return ""
    return f"records {nums[0]}–{nums[1]}" if len(nums) > 1 else f"record {nums[0]}"


def label(geo: str) -> str:
    base = LABELS.get(geo) or geo.replace("_", " ").replace("-", " ").capitalize()
    sp = _span(geo)
    return f"{base} · {sp}" if sp else base


def _geo_of(cfg: dict) -> str:
    """terrain_configurations scope -> Test 3.0 geography id ('55_56 handoff' -> '55_56-handoff')."""
    scope = cfg["scope"]
    return scope.replace(" ", "-") if " " in scope else scope


def _a_frontier(x: int) -> int:          # same as extend_r3s1_midpoint_52_53.a_frontier
    return 0 if x <= 160 else 1 + (x - 160) // 8


@lru_cache(maxsize=1)
def _progression():
    sys.path.insert(0, str(OPT))
    from audit_r3s1_combined import Audit                 # noqa: E402  (established tooling)
    from audit_r3s1_layer_b import progression           # noqa: E402
    from compare_arcade_genesis import PRESETS           # noqa: E402
    audit = Audit()
    rows = [tuple(r) for r in progression(audit.maincpu, SEED)]
    return rows, dict(PRESETS)


def _intervals(configs: dict, order: list[str]) -> dict[str, tuple[int, int | None]]:
    """Publication interval (start, end] of every configuration with a scalar 'through' bound."""
    through = {}
    for cid in order:
        b = configs[cid].get("bounds")
        if isinstance(b, dict) and isinstance(b.get(str(SEED)), int):
            through[cid] = b[str(SEED)]
        elif isinstance(b, dict) and isinstance(b.get(str(SEED)), dict) and "both_hidden_x_range" in b[str(SEED)]:
            lo, hi = b[str(SEED)]["both_hidden_x_range"]
            through[cid] = (_a_frontier(lo) - 1, _a_frontier(hi))      # explicit x range
    out = {}
    last = max((v for v in through.values() if isinstance(v, int)), default=None)
    for cid, v in through.items():
        if isinstance(v, tuple):
            out[cid] = v
            continue
        pred = configs[cid].get("predecessor")
        start = None
        while pred:
            pv = through.get(pred)
            if isinstance(pv, int):
                start = pv
                break
            if isinstance(pv, tuple):
                start = pv[1]
                break
            pred = configs.get(pred, {}).get("predecessor")
        out[cid] = (start if start is not None else v - 1, None if v == last else v)
    return out


def _r3s1(geographies: dict) -> dict:
    rows, presets = _progression()
    tc = json.loads((PACKAGE / "terrain_configurations.json").read_text())
    configs, order = tc["configurations"], tc["configuration_display_order"]
    ivals = _intervals(configs, order)
    geo_order = []
    for cid in order:
        g = _geo_of(configs[cid])
        if g not in geo_order:
            geo_order.append(g)
    unknown = [g for g in geo_order if g not in geographies]
    if unknown:
        raise ValueError(f"terrain configurations name geographies missing from the profile: {unknown}")
    records = []
    for rec in sorted(presets):
        x0, x1 = (rec - SEED) * RECORD_PX, (rec - SEED + 1) * RECORD_PX - 1
        inrec = [r for r in rows if x0 <= r[1] <= x1]
        pubs = [_a_frontier(r[1]) for r in inrec]
        p0, p1 = min(pubs), max(pubs)
        sky = sorted({str(r[4]) for r in inrec if isinstance(r[4], int)})
        px, _py, owner = presets[rec]
        prow = next(r for r in rows if r[1] == px)
        default_row = str(prow[4]) if isinstance(prow[4], int) else None
        default_cfg = owner.format(row=default_row)
        default_geo = _geo_of(configs[default_cfg])
        cands = {default_geo: "arcade preset position of this record"}
        for cid, (s, e) in ivals.items():
            if s < p1 and (e is None or e >= p0):
                cands.setdefault(_geo_of(configs[cid]), f"publications {s + 1}–{e if e is not None else 'end'}")
        for cid in order:            # configurations without bounds: the record their scope starts at
            if configs[cid].get("bounds") is None or cid not in ivals:
                g = _geo_of(configs[cid])
                lead = re.match(r"(?:entry-)?(\d+)", g)
                if lead and int(lead.group(1)) == rec and configs[cid].get("bounds") is None:
                    cands.setdefault(g, "configuration scope starts in this record")
        opts = []
        for g in sorted(cands, key=geo_order.index):
            geo = geographies[g]
            rows_here = [r for r in geo["sunset_rows"] if r in sky] or list(geo["sunset_rows"])
            opts.append({"geo": g, "label": label(g), "why": cands[g], "rows": rows_here,
                         "states": geo["states"], "default": g == default_geo})
        records.append({"record": rec, "default": default_geo,
                        "default_row": default_row if default_row in geographies[default_geo]["sunset_rows"] else None,
                        "publications": [p0, p1], "sky_rows": sky, "options": opts})
    covered = {o["geo"] for r in records for o in r["options"]}
    return {"supported": True, "records": records, "labels": {g: label(g) for g in geographies},
            "order": [g for g in geo_order if g in geographies] + sorted(set(geographies) - set(geo_order)),
            "manual_only": sorted(set(geographies) - covered), "source": SOURCE}


def positions(profile: dict, scene: str, summary_geographies: dict) -> dict:
    """Per-record configuration choices for `scene`, or {supported: False, reason}."""
    if scene != R3S1:
        return {"supported": False, "labels": {g: label(g) for g in summary_geographies},
                "reason": f"No source-qualified record table exists for {scene}; choose its configuration manually."}
    key = hashlib.sha256(json.dumps(sorted((g, v["sunset_rows"], v["states"]) for g, v in summary_geographies.items()),
                                    sort_keys=True).encode()).hexdigest()
    return _cached(key, json.dumps(summary_geographies, sort_keys=True))


@lru_cache(maxsize=8)
def _cached(_key: str, geos_json: str) -> dict:
    return _r3s1(json.loads(geos_json))


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).parent))
    import profile_resolution as pr  # noqa: E402
    prof = json.loads((ROOT / "analysis/graphics_optimizer/editor_policy/Test_3_0.json").read_text())
    geos = {g: {"sunset_rows": sorted(v["sunset"], key=int), "states": pr.geography_states(v)}
            for g, v in prof["progressive"]["scenes"][R3S1]["geographies"].items()}
    out = positions(prof, R3S1, geos)
    for r in out["records"]:
        print(r["record"], "default", r["default"], "row", r["default_row"], "sky", r["sky_rows"], "pubs", r["publications"],
              "|", ", ".join(o["geo"] + ("*" if o["default"] else "") + (" rows " + "/".join(o["rows"]) if o["rows"] else "")
                             for o in r["options"]))
    print("manual only:", out["manual_only"])
