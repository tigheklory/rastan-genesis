#!/usr/bin/env python3
"""PROMT-ID-0190: enumerate the arcade Plane-B (Layer B) residency contexts per subround, statically.

WHY
  Round 3 (and R5/R6) change their Plane-B BACKGROUND package mid-round (project_scene_background_bank_map).
  The Palette Composer must ACCOUNT FOR those multiple residency contexts when it shows Layer B, and it
  must NOT silently present Round-1's captured Line-2 palette as if it were a later round's. Layer B stays
  on the PROTECTED Genesis palette Line 2 for every round (RESERVED_LINES=[2]); this tool only establishes
  WHICH arcade background packages are resident, from the authoritative arcade program - it never authors
  colors and never frees Line 2.

SOURCE CHAIN (analysis/decompilation/c/rastan_world_progression.c, PROVEN):
  A5+0x013E progression -> 0x507C5[prog] = scene-descriptor index -> 0x3951C + idx*12 (12-byte descriptor:
  two {attr16, src32} pairs). The descriptor's attr low-2-bits are the arcade palette-select; the src32 is
  the background layout source block. gen_pc080sn_plane_b_visual_records.py forces the native Genesis
  palette line to 2 for every descriptor, so each context renders on protected Line 2 regardless of attr.

OUTPUT (deterministic, read-only against build/regions/maincpu.bin):
  analysis/graphics_optimizer/subround_corpus/<scene_key>/plane_b_residency.json
  analysis/graphics_optimizer/subround_corpus/plane_b_residency_index.json
"""
from __future__ import annotations
import json, struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MC = (ROOT / "build/regions/maincpu.bin").read_bytes()
MAP = ROOT / "specs/palette_subround_map.json"
OUT = ROOT / "analysis/graphics_optimizer/subround_corpus"

SCENE_TABLE = 0x507C5          # byte table: progression -> scene-descriptor index
DESC = 0x3951C                 # 12-byte scene descriptors (two {attr16, src32} pairs)
ROUND_ENDS = [0x16, 0x2d, 0x44, 0x5b, 0x72, 0x89]   # 0x013E progression round boundaries (0x452A8 chain)
RESERVED_PLANE_B_LINE = 2      # Genesis CRAM line forced for all Plane-B descriptors (production invariant)


def u8(a): return MC[a]
def u16(a): return struct.unpack(">H", MC[a:a + 2])[0]
def u32(a): return struct.unpack(">I", MC[a:a + 4])[0]


def round_of(prog: int) -> int:
    for i, e in enumerate(ROUND_ENDS):
        if prog <= e:
            return i + 1
    return 6


def prog_band(rnd: int) -> range:
    lo = 1 if rnd == 1 else ROUND_ENDS[rnd - 2] + 1
    return range(lo, ROUND_ENDS[rnd - 1] + 1)


def descriptors_for_round(rnd: int):
    """Distinct Plane-B residency contexts across a round's progression band. A context is one distinct
    (attr0, src0, src1) descriptor payload: that is one resident background package. Deduped by payload so
    the count is the true number of distinct Plane-B backgrounds the round can hold (mid-round bank changes
    appear as >1 context). Each row keeps the attr palette-select nibble and the background-source block."""
    rows = []
    seen = set()
    for prog in prog_band(rnd):
        sidx = u8(SCENE_TABLE + prog)
        doff = DESC + sidx * 12
        attr0, src0 = u16(doff), u32(doff + 2)
        attr1, src1 = u16(doff + 6), u32(doff + 8)
        key = (attr0, src0, src1)
        if key in seen:
            continue
        seen.add(key)
        rows.append({"first_progression": "0x%02X" % prog, "scene_index": sidx,
                     "descriptor": "0x%05X" % doff,
                     "attr0": "0x%04X" % attr0, "src0": "0x%06X" % src0,
                     "attr1": "0x%04X" % attr1, "src1": "0x%06X" % src1,
                     "arcade_palette_select": attr0 & 0x3,
                     "bg_source_block": "0x%03X" % (src0 >> 12)})
    return rows


def env_filter(rnd_rows, env: str):
    """Split the round's contexts by arcade palette-select nibble so each subround scene shows the
    backgrounds that belong to its environment, when the round cleanly separates them (e.g. Round 3:
    OUTDOOR select-2 vs CASTLE/BOSS select-1). If the round does not separate by select, show all contexts
    (round-level) rather than mislabel - honest over-inclusion, never a fabricated split."""
    selects = {r["arcade_palette_select"] for r in rnd_rows}
    if len(selects) < 2:
        return rnd_rows, "round-level (environment not separable by arcade palette-select)"
    outdoor = {2} & selects
    castle = selects - {2}
    if env == "OUTDOOR" and outdoor:
        return [r for r in rnd_rows if r["arcade_palette_select"] in outdoor], "OUTDOOR (arcade palette-select 2)"
    if env in ("CASTLE", "BOSS-ROOM") and castle:
        return [r for r in rnd_rows if r["arcade_palette_select"] in castle], \
               "CASTLE/BOSS (arcade palette-select %s)" % sorted(castle)
    return rnd_rows, "round-level"


def main() -> int:
    smap = json.loads(MAP.read_text())
    index = {}
    for sr in smap["subrounds"]:
        rnd = sr["round"]
        rnd_rows = descriptors_for_round(rnd)
        for env in sr["environments"]:
            if env["family"] != "PLANEA":
                continue
            sk = env["scene_key"]
            rows, split_note = env_filter(rnd_rows, env["env"])
            families = sorted({r["bg_source_block"] for r in rows})
            selects = sorted({r["arcade_palette_select"] for r in rows})
            doc = {
                "scene_key": sk, "round": rnd, "env": env["env"], "records": env.get("records"),
                "reserved_genesis_line": RESERVED_PLANE_B_LINE,
                "line2_policy": ("LAYER B - ARCADE CONTROLLED - PROTECTED. Line 2 is never editable or part "
                                 "of the ordinary editable allocation; mappings may REUSE Line-2 colors only."),
                "residency_context_count": len(rows),
                "environment_split": split_note,
                "background_source_blocks": families,
                "arcade_palette_selects": selects,
                "contexts": rows,
                "live_color_capture": ("R1-S1 has a captured arcade Line-2 time-of-day palette "
                                       "(round1_phase1_corpus/layer_b_display_palette.json). This round has NO "
                                       "captured Line-2 palette; its live colors are arcade-runtime/time-of-day "
                                       "and are NOT derived from an incorrect Genesis or Round-1 palette." if rnd != 1
                                       else "R1-S1 captured arcade Line-2 time-of-day palette is authoritative."),
                "source": "0x013E -> 0x507C5 -> 0x3951C scene descriptors (rastan_world_progression.c, PROMT-ID-0190)",
            }
            d = OUT / sk
            d.mkdir(parents=True, exist_ok=True)
            (d / "plane_b_residency.json").write_text(json.dumps(doc, indent=1) + "\n")
            index[sk] = {"round": rnd, "env": env["env"], "residency_contexts": len(rows),
                         "bg_source_blocks": families}
            print(f"{sk:28} round {rnd} {env['env']:10} -> {len(rows):2d} Plane-B residency context(s) "
                  f"blocks={families} [{split_note}]")
    (OUT / "plane_b_residency_index.json").write_text(json.dumps(index, indent=1) + "\n")
    print(f"PLANE_B_RESIDENCY_OK scenes={len(index)} -> {OUT.relative_to(ROOT)} (Line {RESERVED_PLANE_B_LINE} protected)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
