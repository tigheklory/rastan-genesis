#!/usr/bin/env python3
"""Palette / Tile-Line Assignment Editor — interactive palette composer server (TOOLING ONLY).

Read-only arcade oracle + editable per-profile Genesis policy. Adds real per-USAGE used-color decode,
pixel-based must-remain-distinct (MRD), palette-accurate source/target rendering, and legal Genesis CRAM.
Oracle never written; baseline immutable; bad_item_images_quarantine art never previewed.

Application version is tracked ONLY by joined_model.APP_VERSION (0.5.1 as of PROMT-ID-0158); the old
"V0.2"/"Build 313" module-title strings were stale documentation (PALTOOL-024) and were removed.
"""
import json, os, struct, zlib, hashlib, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

# PROMT-ID-0158: ONE joined semantic model (workload v2 + graphics + aliases + live profile + live
# generator consumption) feeds the Composer AND the Bestiary. `appearance_authority` is retained ONLY
# as the HISTORICAL PROMT-ID-0154 view (reproducibility); the CURRENT authority is joined_model.
import sys as _sys
_sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import appearance_authority as _aa   # HISTORICAL 0154 view (do not use for current facts)
import joined_model as _jm           # CURRENT joined authority (PROMT-ID-0158)
import r1s2_environmental_actors as _r1env  # PROMT-ID-0343: read-only adapter over Cody's census

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
HERE = os.path.dirname(__file__)
CORP = os.path.join(ROOT, "analysis/graphics_optimizer/round1_phase1_corpus")
ORACLE = os.path.join(ROOT, "analysis/graphics_optimizer/arcade_graphics_oracle")
ANALYZER = os.path.join(ROOT, "analysis/graphics_optimizer/round1_phase1")
# PROMT-ID-0287: RASTAN_PALETTE_POLICY_DIR points a server at a DISPOSABLE profile directory for
# write tests.  The canonical directory is the default; nothing else changes.
CANONICAL_POLICY_DIR = os.path.join(ROOT, "analysis/graphics_optimizer/editor_policy")
POLICY_DIR = os.environ.get("RASTAN_PALETTE_POLICY_DIR") or CANONICAL_POLICY_DIR
os.makedirs(POLICY_DIR, exist_ok=True)
import threading as _threading
import profile_resolution as _pr     # PROMT-ID-0287: the ONE shared palette-profile/v2 resolver
import sprite_family_authoring as _sfa   # PROMT-ID-0313: family-level sprite authoring + inheritance
import scene_line_authoring as _sla      # PROMT-ID-0326: line-level scene palette authoring (offline)
import local_sprite_population as _lsp   # PROMT-ID-0338: stage-local sprite family colour population (offline)
import r3s2_consumer_evidence as _r3ev   # PROMT-ID-0341: original-arcade evidence for R3-S2 consumer accounting
import inventory_authority as _inv          # PROMT-ID-0355: ONE reconciled inventory / appearance authority
import stage_positions as _stage_positions   # PROMT-ID-0317: record -> palette configuration
_SAVE_LOCK = _threading.Lock()
_COLORS = _pr.ArcadeColorSource()
_GFX = _pr.SourceGraphics()
LV3 = [0, 36, 73, 109, 146, 182, 219, 255]
_SPR = None

# ---- CRAM line ownership (Build-0313 capture evidence): Line 2 = accepted Layer-B time-of-day, PROTECTED ----
RESERVED_LINES = [2]
EDITABLE_LINES = [0, 1, 3]
# PROMPT-ID-0091 (Cody PROMPT-ID-0090 §Black Backdrop): CRAM Line 0 / index 0 is the BLACK backdrop invariant
# (VDP reg 7 selects it). It is a project-level production invariant (value 0x0000), NOT a Tighe color choice
# needing reapproval. The Composer SHOWS it; it never rewrites Test.json to enforce it (that fix is Cody's).
BACKDROP_INVARIANT = {"line": 0, "index": 0, "required_cram": "0x0000", "label": "Backdrop: Line 0 / Index 0 — BLACK invariant",
                      "note": "Project-level production invariant (VDP reg 7). Cody owns the scene-package fix."}
LINE_OWNERS = {
    "0": {"owner": "editable", "control": "editor", "editable": True, "optimizer_available": True,
          "backdrop_invariant": BACKDROP_INVARIANT},
    "1": {"owner": "editable", "control": "editor", "editable": True, "optimizer_available": True},
    "2": {"owner": "layer_b", "control": "arcade", "editable": False, "optimizer_available": False,
          "label": "LINE 2 — LAYER B — ARCADE CONTROLLED — PROTECTED",
          "animated_indices": [1],  # index 1 = time-of-day sky; verified animated across arcade frames 360/460/700/1000
          "note": "Owned by the accepted Layer-B time-of-day palette path in Build 0313; excluded from editor optimization. Colors are read-only but REUSABLE; index 1 is the animated sky — avoid."},
    "3": {"owner": "editable", "control": "editor", "editable": True, "optimizer_available": True}}


def scene_line_ownership(scene=None):
    """PROMPT-ID-0091 (§Palette line ownership panel / §R1-S3 conditional Line-2): per-scene CRAM line
    ownership. Global LINE_OWNERS with the Line-0 BLACK backdrop invariant, plus the R1-S3 scene-local
    Line-2 status: CONDITIONAL (Plane B still has nonblank data + active publication; visual occlusion not
    proven). Line 2 stays locked/protected globally; this NEVER frees it globally, and only Cody evidence of
    a safe interval would promote it to 'FREE IN THIS SCENE ONLY'."""
    import copy
    owners = copy.deepcopy(LINE_OWNERS)
    # PROMT-ID-0190: attach the per-scene Plane-B (Layer B) residency contexts to the protected Line-2
    # ownership badge so the Composer ACCOUNTS FOR mid-round background-package changes (R3/R5/R6) without
    # ever freeing Line 2 or fabricating colors. Round !=1 has no captured Line-2 palette, so the badge
    # states its live colors are arcade-runtime/time-of-day and are NOT the Round-1 captured palette.
    if scene:
        resid = loadj(os.path.join(SUBROUND_CORPUS, scene, "plane_b_residency.json"), None)
        if resid:
            owners["2"] = dict(owners["2"])
            owners["2"]["layer_b_residency"] = {
                "residency_context_count": resid.get("residency_context_count"),
                "environment_split": resid.get("environment_split"),
                "background_source_blocks": resid.get("background_source_blocks"),
                "arcade_palette_selects": resid.get("arcade_palette_selects"),
                "live_color_capture": resid.get("live_color_capture"),
                "source": resid.get("source"),
                "note": ("Multiple Plane-B residency contexts (mid-round background-package changes) render on "
                         "this same PROTECTED Line 2; see plane_b_residency.json. Line 2 is never editable."),
            }
    if scene == "PAL-R1-S3-PLANEA-BOSS":
        owners["2"] = dict(owners["2"])
        owners["2"].update({
            "owner": "layer_b", "control": "arcade", "editable": False, "optimizer_available": False,
            "scene_local_status": "CONDITIONAL",
            "label": "LINE 2 — LAYER B — CONDITIONAL (R1-S3): visual occlusion NOT proven — locked",
            "note": ("R1-S3 Plane B still has nonblank scene data, active publication, and active scroll "
                     "paths (Cody PROMPT-ID-0090). Tighe observed Layer B visually unused, but occlusion is "
                     "NOT proven, so Line 2 stays locked/protected for R1-S3. If Cody later proves a safe "
                     "scene-local interval the UI can show 'FREE IN THIS SCENE ONLY' with start/end ownership. "
                     "Global Line-2 protection is never changed from this scene badge."),
            "conditional": True, "free_in_scene": False})
    return owners


def loadj(p, d=None):
    try:
        return json.load(open(p))
    except Exception:
        return d


def spr():
    global _SPR
    if _SPR is None:
        _SPR = open(os.path.join(ROOT, "build/regions/pc090oj.bin"), "rb").read()
    return _SPR


def cell_indices(code):
    s = code * 128
    c = spr()[s:s + 128]
    px = []
    for y in range(16):
        for b in c[y * 8:(y + 1) * 8]:
            px.append((b >> 4) & 0xF)
            px.append(b & 0xF)
    return px  # 256 4-bit indices


def gen_quant(rgb):
    lv = [max(0, min(7, round(c / 255 * 7))) for c in rgb]
    disp = [LV3[n] for n in lv]
    cram = (lv[2] << 9) | (lv[1] << 5) | (lv[0] << 1)
    return disp, "0x%04X" % cram, lv


# ---- sprite bank colors: enemy_palettes (0x32/34/35/3A/3E...) + palette_states (0x33 Rastan, 0x30, 0x36) ----
def sprite_bank_colors():
    banks = {}
    ep = loadj(os.path.join(CORP, "enemy_palettes.json"), {"banks": {}})
    for sid, sb in ep.get("banks", {}).items():
        b = sb.get("effective_sprite_bank")
        rgbs = sb.get("mame_display_rgb8", [])
        if b and rgbs:
            banks[int(b, 16)] = [[int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)] for h in rgbs]
    pstates = loadj(os.path.join(ANALYZER, "palette_states.json"), {"palettes": []})
    for p in pstates.get("palettes", []):
        banks.setdefault(p["bank"], [e["arcade_rgb"] for e in p["entries"]])
    return banks


# ---- arcade per-round palette decode (maincpu.bin), matching the Bestiary rom_field_palette ----
_MAINCPU = None
def _maincpu():
    global _MAINCPU
    if _MAINCPU is None:
        _MAINCPU = open(os.path.join(ROOT, "build/regions/maincpu.bin"), "rb").read()
    return _MAINCPU


def _pal5(n):
    v = n * 2
    return (v << 3) | (v >> 2)


def _arcade_round_palette(rnd, nibble):
    """The arcade per-round line palette (0x3BA88 round table -> 0x4FD02 pool). Same math as the Bestiary."""
    mc = _maincpu()
    pidx = mc[0x3BA88 + (rnd - 1) * 32 + nibble]
    b = 0x4FD02 + pidx * 32
    return [[_pal5((int.from_bytes(mc[b + i * 2:b + i * 2 + 2], "big") >> 8) & 0xF),
             _pal5((int.from_bytes(mc[b + i * 2:b + i * 2 + 2], "big") >> 4) & 0xF),
             _pal5(int.from_bytes(mc[b + i * 2:b + i * 2 + 2], "big") & 0xF)] for i in range(16)]


def _rom_boss_target_palette(addr=0x4708C, count=15):
    """Boss-specific ROM 0RGB target table (R1 = 0x4708C). The `count` source words become live palette
    entries 1..count; index 0 is retained black. Decoded from maincpu.bin every call (no RGB stored in the
    tool). Each 0RGB nibble is expanded with _pal5 — the SAME nibble-doubling convention every other arcade
    palette in this tool uses — so entry 0xF -> 0xF7, not 0x7B. This reproduces the arcade's actual
    full-illumination live CRAM at 0x2009E0-0x2009FF (Cody PROMT-ID-0095 final_live_words) exactly. The
    earlier pal5bit-of-nibble decode was ~half luminance and rendered the boss a fade step early."""
    mc = _maincpu()
    cols = [[0, 0, 0]]
    for i in range(count):
        w = int.from_bytes(mc[addr + i * 2:addr + i * 2 + 2], "big")
        cols.append([_pal5((w >> 8) & 0xF), _pal5((w >> 4) & 0xF), _pal5(w & 0xF)])
    while len(cols) < 16:
        cols.append([0, 0, 0])
    return cols


def _manifest_vm_pieces(base, anim, table):
    """Compositor-VM (decompilation) pieces for a manifest render spec -> anchor-relative {code,x,y,fx,fy}.
    Uses the SAME 0x3D054 route the Bestiary renders with, so the Composer and Bestiary share one source of
    truth (not a gameplay trace). Empty on a special/unsupported program."""
    import sys
    p = os.path.join(ROOT, "tools/graphics_optimizer")
    if p not in sys.path:
        sys.path.insert(0, p)
    try:
        from compositor_vm import ActorRenderState, visible_pieces
        sat = visible_pieces(ActorRenderState(base, anim, table))
    except Exception:
        return []
    if not sat:
        return []
    def s9(v):
        v &= 0x1FF
        return v - 0x200 if v & 0x100 else v
    # PROMPT-ID-0028: preserve EACH piece's own arcade palette bank (the compositor-VM `palette` nibble),
    # so a sprite whose pieces use different banks can be coloured per piece (base 0x0224 anim 0x91 uses
    # nibbles 3 and 12). Single-bank sprites simply have one nibble across all pieces.
    raw = [{"code": q.tile & 0x1FFF, "x": s9(q.x), "y": s9(q.y),
            "fx": bool(q.hflip), "fy": bool(q.vflip), "palette": int(q.palette) & 0xF} for q in sat]
    ox = min(q["x"] for q in raw); oy = min(q["y"] for q in raw)
    return [{"code": q["code"], "x": q["x"] - ox, "y": q["y"] - oy, "fx": q["fx"], "fy": q["fy"],
             "palette": q["palette"]} for q in raw]


def attach_arcade_piece_palettes(pieces, rnd):
    """PROMPT-ID-0028: resolve EACH piece's OWN arcade colours from its `palette` nibble via the per-round
    line palette (same 0x3BA88->0x4FD02 math as the Bestiary). Returns NEW piece dicts each carrying a
    resolved 16-colour `pal`; pieces without a `palette` key are returned unchanged so single-bank callers
    keep the shared-palette path in render_composite. The input list is not mutated."""
    out, cache = [], {}
    for p in pieces:
        q = dict(p)
        nib = p.get("palette")
        if nib is not None:
            if nib not in cache:
                cache[nib] = _arcade_round_palette(rnd, nib)
            q["pal"] = cache[nib]
        out.append(q)
    return out


def _castle_used_colors(pieces, rnd):
    """Distinct source colours painted across a (possibly multi-bank) castle frame, for the SOURCE chips.
    Keyed by (palette nibble, pixel index) so BOTH banks' colours show; synthetic `src_index` keeps the UI
    list unique and `arcade_index`/`palette` preserve provenance. Display only (mapping is PROMPT-ID-0030)."""
    cache, agg = {}, {}
    for p in pieces:
        nib = p.get("palette", 0)
        for v in cell_indices(p["code"]):
            if v:
                agg[(nib, v)] = agg.get((nib, v), 0) + 1
    out = []
    for si, ((nib, v), cnt) in enumerate(sorted(agg.items())):
        if nib not in cache:
            cache[nib] = _arcade_round_palette(rnd, nib)
        pal = cache[nib]
        rgb = pal[v] if v < len(pal) else [0, 0, 0]
        disp, cram, _ = gen_quant(rgb)
        out.append({"src_index": si, "arcade_index": v, "palette": "0x%X" % nib,
                    "arcade_rgb8": rgb, "hex": "#%02X%02X%02X" % tuple(rgb),
                    "pixel_count": cnt, "genesis_rgb8": disp, "genesis_cram": cram})
    return out


_CASTLE_USAGES_CACHE = None
_CASTLE_FRAMES_CACHE = {}

def _castle_frames(base):
    """Distinct static compositor frames for a castle sprite base, deduped by piece signature, ranked so
    route-documented anims (h6/h5) and multi-bank frames surface first. Round-independent geometry (only
    the palette differs per round). Cached per base."""
    if base in _CASTLE_FRAMES_CACHE:
        return _CASTLE_FRAMES_CACHE[base]
    PREFERRED = {0x0224: [0x91, 0x27], 0x00F4: [0x70], 0x033E: [0x93, 0x94, 0x95]}
    distinct = {}
    for anim in range(0x100):
        pcs = _manifest_vm_pieces(base, anim, 0)
        if len(pcs) < 2:
            continue
        sig = tuple((p["code"], p["x"], p["y"], p["fx"], p["fy"], p["palette"]) for p in pcs)
        if sig not in distinct:
            distinct[sig] = (anim, pcs)
    pref = PREFERRED.get(base, [])
    def _rank(item):
        an, pc = item
        nibs = {p["palette"] for p in pc}
        return (0 if an in pref else 1, 0 if len(nibs) > 1 else 1, -len(pc), an)
    ranked = sorted(distinct.values(), key=_rank)
    _CASTLE_FRAMES_CACHE[base] = (ranked, len(distinct))
    return _CASTLE_FRAMES_CACHE[base]


def r1s2_castle_usages():
    """PROMPT-ID-0029 (CORRECTED under PROMPT-ID-0038): the castle marker-driven actors as browsable sprite
    usages, decoded STATICALLY via the compositor VM with PER-PIECE arcade palettes (PROMPT-ID-0028). No
    trace, no fabricated frames; provisional source-derived labels only.

    ROUND ATTRIBUTION reconciled against the source (handler progress guards) and the Bestiary H14:
      - base 0x0224 materializes ONLY in R2 and R4. In R1 the 'E' marker RETIRES — handler 0x44082 has
        `if (progress_13e < 0x18) arcade_4092e()`, and R1-S2 progress is 0x11..0x16 (< 0x18). (My original
        0029 R1-S2 tag was WRONG; corrected.)
      - base 0x00F4 materializes in R4, R5, R6 (absent R1).
      - marker 'M' (0x4d, state 0x1B/0x43ECC) burst IS an R1 actor (H14 R1 prog 0x11) — a 5-child spawner
        whose child identity/graphics are PENDING (coordinate-only), kept INCOMPLETE with no fabricated art.
    Each (base, round) is a separate browsable object so its per-round palette is correct. `scene_key` tags
    each instance for that subround only. Cached module-level (idempotent, additive)."""
    global _CASTLE_USAGES_CACHE
    if _CASTLE_USAGES_CACHE is not None:
        return _CASTLE_USAGES_CACHE
    MAXF = 24
    # (base, round, scene_key, label, provenance) — rounds proven by H14 marker-chain base writes.
    INSTANCES = [
        (0x0224, 2, "PAL-R2-S2-PLANEA-CASTLE", "Castle actor · base $0224 (R2)",
         "marker 'G'(0x47)->state 0x1C / 'E'(0x45)->state 0x18 -> base 0x0224; H14: present in R2"),
        (0x0224, 4, "PAL-R4-S2-PLANEA-CASTLE", "Castle actor · base $0224 (R4)",
         "state 0x18 (high prog) -> base 0x0224; H14: present in R4"),
        (0x00F4, 4, "PAL-R4-S2-PLANEA-CASTLE", "Castle actor · base $00F4 (R4)",
         "state 0x1D -> base 0x00F4; H14: present in R4"),
        (0x00F4, 5, "PAL-R5-S2-PLANEA-CASTLE", "Castle actor · base $00F4 (R5)",
         "state 0x1A/0x1D -> base 0x00F4; H14: present in R5"),
        (0x00F4, 6, "PAL-R6-S2-PLANEA-CASTLE", "Castle actor · base $00F4 (R6)",
         "state 0x21 -> base 0x00F4; H14: present in R6"),
        # PROMPT-ID-0091 (Section 17): preserve $09EA spike/spear/stalagmite in its PROVEN R5 scene (NOT R1).
        (0x09EA, 5, "PAL-R5-S2-PLANEA-CASTLE", "Castle hazard · base $09EA spike/spear/stalagmite (R5)",
         "rec-type 0x1B template + marker-chain 0x43840 (state 0x15)/0x40EDE (state 0x20) -> base 0x09EA; "
         "H14/H21: R5. Floor-spear/wall-spear/stalagmite FORM is marker+band+compositor selected. Tighe "
         "HUMAN IDENTITY (PROMPT-ID-0086)."),
    ]
    out = []
    for base, rnd, scene, name, note in INSTANCES:
        frames, total = _castle_frames(base)
        obj_id = "object:castle.base_0x%04X.r%d" % (base, rnd)
        for order, (anim, pcs) in enumerate(frames[:MAXF]):
            nibs = sorted({p["palette"] for p in pcs})
            xs = [p["x"] for p in pcs]; ys = [p["y"] for p in pcs]
            out.append({
                "usage_id": "usage:castle_0x%04X_r%d:anim0x%02X" % (base, rnd, anim),
                "object_id": obj_id, "map_key": obj_id,
                "frame_category": None, "frame_label": "anim 0x%02X" % anim, "frame_order": order,
                "player_counts": None, "weapon_counts": None,
                "display_name": name, "sprite_bank": "0x%02X" % nibs[0],
                "sprite_banks": ["0x%X" % n for n in nibs], "multi_bank": len(nibs) > 1,
                "scene_key": scene, "round": rnd, "base": "0x%04X" % base,
                "provisional": True, "identity_note": note,
                "pieces": pcs, "n_pieces": len(pcs),
                "bounds": [max(xs) - min(xs) + 16, max(ys) - min(ys) + 16],
                "composite_proven": True, "preview_type": "TRUE ARCADE COMPOSITE",
                "used_colors": _castle_used_colors(pcs, rnd), "mrd_pairs": [],
                "n_used": len({(p["palette"], v) for p in pcs for v in cell_indices(p["code"]) if v}),
                "frames_total_distinct": total,
            })
    # marker 'M' burst: R1-S2 (H14 R1 prog 0x11). Coordinate-only child presentation -> NOT statically
    # decodable as one composite; represented honestly with NO fabricated frames.
    out.append({
        "usage_id": "usage:castle_mburst_r1:info", "object_id": "object:castle.marker_M_burst.r1",
        "map_key": "object:castle.marker_M_burst.r1",
        "frame_category": None, "frame_label": "burst (coordinate-only)", "frame_order": 0,
        "player_counts": None, "weapon_counts": None,
        "display_name": "R1-S2 Castle marker 'M' burst (5-child spawner)",
        "sprite_bank": "0x00", "sprite_banks": [], "multi_bank": False,
        "scene_key": "PAL-R1-S2-PLANEA-CASTLE", "round": 1, "base": None,
        "provisional": True, "incomplete": True,
        "identity_note": ("marker 'M' (0x4d) -> state 0x1B (0x43ECC) burst (arcade_43f4e_burst, 5 children, "
                          "parent anim 0x7a); H14: present in R1 (prog 0x11). Child identity/graphics are "
                          "PENDING (coordinate-only / seeded SAT) — NOT statically decodable; no fabricated art."),
        "pieces": [], "n_pieces": 0, "bounds": [16, 16], "composite_proven": False,
        "preview_type": "INCOMPLETE — coordinate-only burst (no static composite)",
        "used_colors": [], "mrd_pairs": [], "n_used": 0,
    })
    _CASTLE_USAGES_CACHE = out
    return out


# PROMPT-ID-0069: the castle "Green Sword Knight" (family-2 base 0x033E, anim 0x93) across ALL castle
# sections R1-S2..R6-S2. It is the ONLY scheduled R1-S2 enemy (decode_field_schedule, table 0x4A104) and is
# DIRECTLY-SCHEDULED (not marker-transformed), so its +0x27 palette line (set by creation 0x45684, bit6)
# survives and 0x3C9E8 uses it as the DISPLAY palette (NOT the compositor control-byte nibble, which only
# governs transformed actors). Display line = creation nibble = pal_nib_456ec[variant*18+(round-1)*3+comp_adj]
# -> 0x3BA88[round][nibble] -> pool -> 0x4FD02. Most variants are green (armor); the c4/default is red/blue.
_KNIGHT_SECTIONS_CACHE = None
def _green_knight_sections():
    """Per castle round: list of (variant, creation_nibble, [comps]) palette-distinct knight variants."""
    global _KNIGHT_SECTIONS_CACHE
    if _KNIGHT_SECTIONS_CACHE is not None:
        return _KNIGHT_SECTIONS_CACHE
    mc = _maincpu()
    tbl = [mc[0x456EC + i] for i in range(72)]  # family-2 nibble table (0x45684)
    def nib(rnd, v, c):
        ca = c - 2 if c >= 3 else c
        return tbl[v * 18 + (rnd - 1) * 3 + ca]
    # family-2 0x033E schedule variants/comps per round (decode_field_schedule.py)
    APPEAR = {1: [(0, 0), (0, 3), (0, 4)], 2: [(0, 0), (0, 3), (0, 4), (1, 0)],
              3: [(0, 3), (0, 4), (1, 0), (1, 4)], 4: [(1, 0), (1, 3), (1, 4), (2, 0)],
              5: [(1, 3), (1, 4), (2, 0), (2, 3), (2, 4)], 6: [(1, 3), (2, 0), (2, 3), (2, 4)]}
    out = {}
    for rnd, vcs in APPEAR.items():
        seen = {}
        for (v, c) in vcs:
            n = nib(rnd, v, c)
            seen.setdefault((v, n), []).append(c)
        out[rnd] = [(v, n, cs) for (v, n), cs in seen.items()]
    _KNIGHT_SECTIONS_CACHE = out
    return out


_KNIGHT_USAGES_CACHE = None
def green_knight_usages():
    """Scene-tagged browsable Green Sword Knight objects for every castle section, each palette-distinct
    variant carrying its CREATION-route arcade palette reference (16 pool colors). Cached, additive."""
    global _KNIGHT_USAGES_CACHE
    if _KNIGHT_USAGES_CACHE is not None:
        return _KNIGHT_USAGES_CACHE
    frames, total = _castle_frames(0x033E)
    # COMPLETE same-actor base-$033E animation domain, resolved from the actor state machine, CORRECTED under
    # PROMPT-ID-0091 from Cody PROMPT-ID-0090's independent $4D/$56-$5A re-audit. The "29 programs / 109 codes"
    # claim (PROMPT-ID-0084) COMBINED UNRELATED (base,program) identities and is REMOVED: Cody source-proved
    # $4D->base $0234, $56->base $0241 (family 8), $57/$58->base $01FC, $59/$5A->base $0241(fam8)/$0546. The
    # $4684E family-8 branch selects $56,$59,$5A for the LIVE ACTOR BASE $0241 (the rope climber), never from
    # the $033E sheet. The corrected proven base-$033E domain is 23 PROGRAMS / 97 CODES. The field schedule
    # (0x4A104) spawns the knight family-2 (+$3E == 2). Engines reached via the state dispatcher (0x40BAA)
    # render, from the warrior's own $033E sheet:
    #   * NORMAL      $93-$96 : ground engine 0x47140 (states 3-0C,12) + state-0x11 0x4684E (+$3E==2).
    #   * SHORT REACTION $71-$73 : state-0x0F alt path 0x40E0E (+$03!=0, sfx 0x17, BASE-PRESERVING); a short
    #              mode-driven reaction/effect. NOT proven to be the "crouch/duck" pose Tighe observed -- label
    #              stays "short reaction/effect (crouch visual pending)". $74 EXCLUDED (state-0x20 torch $0DAB).
    #   * AIRBORNE    $20-$23 : airborne engine 0x473B8 (states 0D/0E, fam2) -> $20+tbl[0x47562]; passive/
    #              turning airborne domain (human pose name strongly supported, not individually pinned).
    #   * LOW/WEAPON ACTION A $A1-$A6 : state-$1F engine 0x42EF8, family 2, actor+$21 bit2 == 0; table 0x42FBC
    #              -> $93,$A1-$A6 (+reflect). PROVEN DISPLAYED by the arcade sweep; exact human name unproven.
    #   * LOW/WEAPON ACTION B $97-$9C : state-$1F engine 0x42EF8, family 2, actor+$21 bit2 != 0 (writes +$37=$61);
    #              table 0x42FD4 -> $97-$9C (+reflect). PROVEN DISPLAYED by the arcade sweep; name unproven.
    # The family-8 rope climber ($56,$59,$5A on base $0241) is the SEPARATE object:castle.rope_climber.family8.r1
    # (rope_climber_usages); $4D/$57/$58 ($0234/$01FC) are research-view producers. The embedded sword is an
    # attached piece of these 23 programs (upright $93 = 26B,26C; the state-$1F programs rotate the weapon
    # through the sword artwork 26D-274). It is a warrior sub-context, NOT a separate actor; ZERO pattern-code
    # overlap with Rastan's player weapon tables. Every pose is ONE semantic actor inheriting the SINGLE
    # authored mapping (same object_id per round). See the PROMPT-ID-0091 report for palette provenance.
    KNIGHT_ANIM_STATE = dict(
        [(a, "normal") for a in (0x93, 0x94, 0x95, 0x96)]
        + [(a, "short_reaction") for a in (0x71, 0x72, 0x73)]
        + [(a, "airborne") for a in (0x20, 0x21, 0x22, 0x23)]
        + [(a, "low_action_a") for a in (0xA1, 0xA2, 0xA3, 0xA4, 0xA5, 0xA6)]
        + [(a, "low_action_b") for a in (0x97, 0x98, 0x99, 0x9A, 0x9B, 0x9C)])
    # Honest, non-overclaiming UI pose-group headers: the state-$1F and short-reaction names stay provisional
    # until a runtime capture proves the human gameplay meaning. The family-8 "rope" programs $4D,$56-$5A are
    # NOT in this domain (PROMPT-ID-0091): Cody proved they belong to other bases; the rope climber is the
    # separate object:castle.rope_climber.family8.r1 (base $0241).
    POSE_LABEL = {
        "normal": "Normal walk/idle ($93-$96)",
        "short_reaction": "Short reaction/effect — crouch visual pending ($71-$73)",
        "airborne": "Airborne / low pose ($20-$23)",
        "low_action_a": "Low / weapon action A — state $1F ($A1-$A6)",
        "low_action_b": "Low / weapon action B — state $1F ($97-$9C)",
    }
    # Sword sub-context (Cody 0080): attached-piece weapon artwork inside the warrior's own programs.
    SWORD_SUBCONTEXT = "object:castle.green_sword_knight.weapon.sword"
    SWORD_CODES = tuple(range(0x26B, 0x275))                     # complete moving-weapon artwork 26B-274
    SWORD_REPRESENTATIVE_ANIMS = {0x93, 0xA3, 0xA6, 0x99, 0x9C}  # representatives; all codes still covered
    knight_anim_domain = set(KNIGHT_ANIM_STATE)
    knight_frames = [frame for frame in frames if frame[0] in knight_anim_domain]
    if {frame[0] for frame in knight_frames} != knight_anim_domain:
        raise RuntimeError("Green Sword Knight arcade animation domain is incomplete")
    mc = _maincpu()
    # ARMOR palette = the knight program's green control-byte line (line 3 -> pool 0x0C), which renders the
    # green-armored sword knight matching the arcade across all rounds (verified). The creation-table route
    # (0x45684 -> nibbles 4/2/1 -> pools 0x12/0x0F/0x0B) renders flesh/red and does NOT match; and the
    # per-piece body line (line 7) is blue in R1 (pool 0x0B) vs green on screen -> an unresolved castle-CRAM
    # nuance (see the 0069 report). Line 3 (pool 0x0C) is the authorable green-armor reference.
    ARMOR_LINE = 3
    out = []
    for rnd in sorted(_green_knight_sections().keys()):
        scene = "PAL-R%d-S2-PLANEA-CASTLE" % rnd
        for _ignore in (True,):
            nib = ARMOR_LINE
            pal = _arcade_round_palette(rnd, nib)                      # green armor line (pool 0x0C)
            pool = mc[0x3BA88 + (rnd - 1) * 32 + nib]
            ref = []
            for idx, c in enumerate(pal):
                disp, cram, _ = gen_quant(c)
                ref.append({"src_index": idx, "arcade_index": idx, "palette": "0x%X" % nib,
                            "arcade_rgb8": c, "hex": "#%02X%02X%02X" % tuple(c),
                            "pixel_count": 1, "genesis_rgb8": disp, "genesis_cram": cram})
            v = 0
            vlabel = "R%d green armor · line 0x%X pool 0x%02X" % (rnd, nib, pool)
            note = ("family-2 base 0x033E. Green-armor palette = the knight program's line 0x%X control byte "
                    "-> 0x3BA88[R%d] -> pool 0x%02X -> 0x4FD02 (matches the arcade green). Body line 7 is blue "
                    "in R1 per the field table -> an unresolved castle-CRAM nuance; line 3 is the authorable "
                    "green-armor reference." % (nib, rnd, pool))
            # PROMPT-ID-0084 (Cody 0080 requirement #5): preserve BOTH provenance layers, do NOT flatten to one
            # bank. (1) embedded bit-6-clear per-piece program defaults; (2) the preserved R1 arcade sweep's
            # actor creation attribute (+$27) with bit 6 set, which makes 0x3C9E8/0x3C902 override every
            # piece's low byte uniformly. Surface the registry-bank-$33 vs observed-$34/$31 conflict for Tighe.
            palette_provenance = {
                "embedded_defaults": {
                    "note": "bit-6-clear per-piece program control nibbles; effective bank = 0x30 + nibble",
                    "normal_and_state_1F": {"sword_piece": "nibble 3 / bank 0x33", "body_piece": "nibble 7 / bank 0x37"},
                    "airborne_$20_$23": "nibble 7 / bank 0x37",
                    "short_reaction_$71_$73": "nibble C / bank 0x3C",
                },
                "actor_override": {
                    "note": "preserved R1 sweep: every $033E record has creation attr +$27 = 0x44 (960 obs) or "
                            "0x41 (326 obs), bit 6 set; 0x3C9E8/0x3C902 overrides all piece low bytes to one line",
                    "effective_line": "4 (bank 0x34) or 1 (bank 0x31) under the 0x30 colbank",
                },
                "registry_conflict": {
                    "decision_id": "PAL-PC090OJ-R1S2-GREEN-SWORD-KNIGHT-001",
                    "registry_records": "authoring reference R1 line 3 -> pool 0x0C, runtime bank 0x33",
                    "observed_in_sweep": "actor attribute selects line 4/bank 0x34 or line 1/bank 0x31",
                    "status": "UNRESOLVED field-CRAM relationship (see 0069); surfaced, not silently redefined",
                },
            }
            for order, (anim, pcs) in enumerate(knight_frames):
                # SINGLE creation-line palette (not per-piece): strip the per-piece "palette" nibble so the
                # render path uses the one pool palette (via used_colors overlay) and honors the authored
                # target mapping, instead of the multi-bank per-piece branch (which showed nibble-7 blue and
                # ignored the mapping). See /api/render usage branch.
                pp = [{k: v for k, v in p.items() if k != "palette"} for p in pcs]
                xs = [p["x"] for p in pp]; ys = [p["y"] for p in pp]
                state = KNIGHT_ANIM_STATE[anim]
                frame_sword_codes = sorted(c for c in (p["code"] for p in pp) if c in SWORD_CODES)
                out.append({
                    "usage_id": "usage:knight_r%d_v%d_n%x:anim0x%02X" % (rnd, v, nib, anim),
                    "object_id": "object:castle.green_sword_knight.r%d.n%x" % (rnd, nib),
                    "map_key": "object:castle.green_sword_knight.r%d.n%x" % (rnd, nib),
                    # The pose-group is the honest UI header (app.js groups by frame_category); the round's
                    # green-armor line label is kept in variant_label.
                    "frame_category": POSE_LABEL[state], "frame_label": "anim 0x%02X" % anim, "frame_order": anim,
                    "anim_state": state, "pose_label": POSE_LABEL[state],
                    "player_counts": None, "weapon_counts": None,
                    "display_name": "Green Sword Knight", "variant_label": vlabel,
                    "sprite_bank": "0x3%X" % nib, "sprite_banks": ["0x3%X" % nib], "multi_bank": False,
                    "scene_key": scene, "round": rnd, "base": "0x033E", "provisional": True,
                    "identity_note": note, "pieces": pp, "n_pieces": len(pp),
                    "bounds": [max(xs) - min(xs) + 16, max(ys) - min(ys) + 16],
                    "composite_proven": True, "preview_type": "ARCADE GREEN-ARMOR (line 3 / pool 0x0C)",
                    "used_colors": ref, "mrd_pairs": [], "n_used": 16, "frames_total_distinct": total,
                    "palette_provenance": palette_provenance,
                    # Sword sub-context evidence (Cody 0080 #6): the attached-piece weapon lives in the SAME
                    # programs and inherits the SAME warrior mapping -- NOT a separate palette identity.
                    "weapon_subcontext": SWORD_SUBCONTEXT,
                    "weapon_sword_codes": ["0x%03X" % c for c in SWORD_CODES],
                    "frame_sword_codes": ["0x%03X" % c for c in frame_sword_codes],
                    "sword_representative": anim in SWORD_REPRESENTATIVE_ANIMS,
                })
    _KNIGHT_USAGES_CACHE = out
    return out


_CSVROWS = None
def _trace_rows():
    """Real emitted PC090OJ records from the accepted capture (code + x/y + flip) — TRUE composition."""
    global _CSVROWS
    if _CSVROWS is None:
        import csv
        p = os.path.join(CORP, "flying_demon_trace/observations.csv")
        _CSVROWS = list(csv.DictReader(open(p))) if os.path.exists(p) else []
    return _CSVROWS


def _pieces(field):
    out = []
    for p in (field.split("|") if field else []):
        rec, w0, y, code, x = p.split(":")
        w0 = int(w0, 16); y = int(y, 16); code = int(code, 16); x = int(x, 16)
        if code == 0 or x >= 0x180 or y >= 0x180:
            continue
        out.append({"rec": int(rec), "code": code, "x": x, "y": y,
                    "fx": bool(w0 & 0x4000), "fy": bool(w0 & 0x8000)})
    return out


def _best_frame(block, base, m=None, index=None, minp=4):
    best = None
    for r in _trace_rows():
        if r["block"] != block or r["base_code"] != base:
            continue
        if m is not None and r["mode3e"] != m:
            continue
        if index is not None and r["actor_index"] != index:
            continue
        ps = _pieces(r["piece_records"])
        if len(ps) >= minp and (best is None or len(ps) > len(best)):
            best = ps
    return best or []


def _rel_pieces(pieces):
    """Anchor-relative (unwrap PC090OJ 9-bit coords) so a screen-edge actor isn't split; sort high-rec first."""
    if not pieces:
        return []
    pieces = sorted(pieces, key=lambda p: -p["rec"])
    ax, ay = pieces[0]["x"], pieces[0]["y"]
    rel = lambda v, a: ((v - a + 0x100) & 0x1FF) - 0x100
    out = []
    for p in pieces:
        out.append({"code": p["code"], "x": rel(p["x"], ax), "y": rel(p["y"], ay), "fx": p["fx"], "fy": p["fy"]})
    return out


_CAP = None
def _capture_player_pieces(frame):
    """Real Rastan body pieces at a frame from the accepted full capture (records 120-131, bank 0x33)."""
    global _CAP
    if _CAP is None:
        import csv
        p = os.path.join(CORP, "full_capture/full_observations.csv")
        _CAP = list(csv.DictReader(open(p))) if os.path.exists(p) else []
    out = []
    for r in _CAP:
        if int(r["frame"]) != frame:
            continue
        rec = int(r["record"])
        if not (120 <= rec <= 131):
            continue
        w0 = int(r["w0"], 16); y = int(r["y"], 16); code = int(r["code"], 16); x = int(r["x"], 16)
        if code == 0 or x >= 0x180 or y >= 0x180 or (w0 & 0xF) != 3:
            continue
        out.append({"rec": rec, "code": code, "x": x, "y": y, "fx": bool(w0 & 0x4000), "fy": bool(w0 & 0x8000)})
    return out


def _h24_player_tsv(name):
    """Read a generated H24 player-frame cell TSV (authoritative static source, not a hand list)."""
    import csv
    p = os.path.join(ROOT, "analysis/actor_decompilation", name)
    if not os.path.exists(p):
        return []
    rows = []
    for r in csv.DictReader(open(p), delimiter="\t"):
        cells = [c for c in (r.get("cells") or "").split(";") if c]
        if not cells:
            continue
        xs = (r.get("x_offsets") or "").split(";"); ys = (r.get("y_offsets") or "").split(";")
        pieces = [{"code": int(c, 16), "x": int(xs[i]), "y": int(ys[i]), "fx": False, "fy": False}
                  for i, c in enumerate(cells)]
        rows.append({"slot": int(r["slot"]), "pieces": pieces})
    return rows


def enemy_complete_usages():
    """Complete R1/P1 enemy corpus from the authoritative census (r1p1_enemy_semantic_corpus.tsv):
    every proven cell code per enemy under its effective bank. Returns one complete-coverage usage per
    enemy (all cells -> the full source palette) so mapping the enemy ONCE covers its entire animation
    vocabulary, not just a representative frame. Returns (out, counts). Each enemy keeps ONE object_id
    /map_key so it stays a single semantic palette object."""
    import csv
    p = os.path.join(ROOT, "analysis/actor_decompilation", "r1p1_enemy_semantic_corpus.tsv")
    if not os.path.exists(p):
        return [], {}
    by = {}   # object -> (bank, set(codes))
    for r in csv.DictReader(open(p), delimiter="\t"):
        obj = r["object"]; bank = int(r["effective_bank"], 16); code = int(r["cell_code"], 16)
        d = by.setdefault(obj, [bank, set()]); d[1].add(code)
    NAMES = {"lizardman": "Lizardman", "valkyrie": "Valkyrie", "four_armed_insect": "Four-Armed Insect",
             "chimera": "Chimera", "flying_demon": "Flying Demon", "small_bat": "Small Bat",
             "large_bat": "Large Bat"}
    out = []; counts = {}
    for obj, (bank, codes) in by.items():
        cs = sorted(codes); counts[obj] = len(cs)
        pieces = [{"code": c, "x": (i % 12) * 16, "y": (i // 12) * 16, "fx": False, "fy": False}
                  for i, c in enumerate(cs)]
        disp = NAMES.get(obj, obj)
        out.append(("enemyfull_%s" % obj, "%s - complete corpus (%d cells)" % (disp, len(cs)),
                    pieces, bank, "object:enemy.%s" % obj))
    return out, counts


def h24_weapon_frames():
    """The 4 equipped weapons as first-class Palette Composer objects (SWORD/AXE/HAMMER/FIRE SWORD).
    Each is a separate PC090OJ overlay (0x5CD8A/0x5D346/0x5D666/0x5D068), 42 genuine frames (the frame-69
    decode artefact is excluded), its own shared map_key object:weapon.<name>. Source: generated
    h24_player_weapon_cells.tsv. Rendered in the sprite
    palette space (bank 0x33) from the arcade pc090oj.bin; Tighe authors each weapon's target mapping.
    Returns (out, counts) where out items = (key, label, pieces, category, order, map_key)."""
    import csv
    p = os.path.join(ROOT, "analysis/actor_decompilation", "h24_player_weapon_cells.tsv")
    if not os.path.exists(p):
        return [], {}
    # group cells by (weapon_id, frame) preserving x/y. Frame 69 is a weapon-table decode artefact
    # (player-slot overrun; HAMMER frame 69 = 0x0003x3; aliases body/enemy codes) — excluded to match the
    # Build-0383 generator and the Bestiary weapon section (single source of truth).
    WEAPON_ARTIFACT_FRAME = 69
    frames = {}
    for r in csv.DictReader(open(p), delimiter="\t"):
        if r.get("valid_code") != "Y":
            continue
        if int(r["frame_index"]) == WEAPON_ARTIFACT_FRAME:
            continue
        wid = r["weapon_id"]; fi = int(r["frame_index"])
        frames.setdefault((wid, fi), []).append(
            {"code": int(r["cell_code"], 16), "x": int(r["x_off"]), "y": int(r["y_off"]),
             "fx": r.get("flip") == "H", "fy": False})
    names = {"object:weapon.sword": "Sword", "object:weapon.axe": "Axe",
             "object:weapon.hammer": "Hammer", "object:weapon.fire_sword": "Fire Sword"}
    out = []; counts = {}
    for wid, disp in names.items():
        wf = sorted((fi for (w, fi) in frames if w == wid))
        counts[wid] = len(wf)
        for n, fi in enumerate(wf):
            key = "%s_f%02d" % (wid.split(":")[1].replace(".", "_"), fi)
            out.append((key, "%s frame %d" % (disp, fi), frames[(wid, fi)], "weapon", n, wid))
    return out, counts


def _h24_reference_map():
    """torso slot -> provenance label (normal / weapon-variant / attack / weapon-swing companion)."""
    import csv
    p = os.path.join(ROOT, "analysis/actor_decompilation", "h24_player_frame_reference_map.tsv")
    out = {}
    if os.path.exists(p):
        for r in csv.DictReader(open(p), delimiter="\t"):
            out[int(r["torso_slot"])] = (r.get("referencing_tables") or "").replace(";", ", ")
    return out


def _h24_fullbody_pairings():
    """Authoritative valid full-body pairings (torso_slot, leg_slot) — generated artifact, NOT a hand
    list. See tools/analysis/gen_player_fullbody_pairings.py."""
    import csv
    p = os.path.join(ROOT, "analysis/actor_decompilation", "h24_player_fullbody_pairings.tsv")
    out = []
    if os.path.exists(p):
        for r in csv.DictReader(open(p), delimiter="\t"):
            out.append((int(r["torso_slot"]), int(r["leg_slot"])))
    return out


def h24_player_frames():
    """The complete H24 static player inventory as ONE shared-palette object with a browsable frame set.
    Rastan is two independent tracks: torso 0x5BD40 (75 slots) + legs 0x5C466 (52 slots), both on
    palette line 3 -> sprite bank 0x33. Returns browsable reps (each with category + frame label +
    shared map_key) plus one internal complete-coverage aggregate diagnostic. Source: generated
    h24_player_frame_cells.tsv / h24_player_leg_cells.tsv / h24_player_fullbody_pairings.tsv /
    h24_player_frame_reference_map.tsv. Every rep of the Rastan object shares map_key
    'object:player.rastan', so mapping the player palette ONCE covers every torso/leg frame."""
    torso = _h24_player_tsv("h24_player_frame_cells.tsv")
    legs = _h24_player_tsv("h24_player_leg_cells.tsv")
    tmap = {r["slot"]: r["pieces"] for r in torso}
    lmap = {r["slot"]: r["pieces"] for r in legs}
    refmap = _h24_reference_map()
    MAPKEY = "object:player.rastan"
    out = []  # (key, label, pieces, category, order, map_key)
    # 1) valid full-body pairings (torso over legs at shared origin) — the animation-proven combinations.
    #    A few pair with the blank leg slot / an effect half; those render the non-blank half (still a
    #    valid frame in the vocabulary), so all pairings are browsable.
    for pi, (u, l) in enumerate(_h24_fullbody_pairings()):
        pcs = tmap.get(u, []) + lmap.get(l, [])
        if pcs:
            out.append(("rastan_fb_%02d" % pi, "Full Body %02d (torso %d + legs %d)" % (pi, u, l),
                        pcs, "fullbody", pi, MAPKEY))
    # 2) every torso frame (0x5BD40), annotated with its positive provenance
    for s in range(75):
        if s in tmap:
            prov = refmap.get(s, "referenced")
            out.append(("rastan_torso_%02d" % s, "Torso %d/75 (%s)" % (s, prov),
                        tmap[s], "torso", s, MAPKEY))
    # 3) every leg frame (0x5C466); blank slots (e.g. 34) carry no cells and are noted, not rendered
    for s in range(52):
        if s in lmap:
            out.append(("rastan_leg_%02d" % s, "Legs %d/52" % s, lmap[s], "legs", s, MAPKEY))
    # 4) internal complete-coverage aggregate (diagnostic): every distinct cell across all frames, so a
    #    single palette mapping over the Rastan object provably covers the whole player vocabulary.
    seen = {}; agg = []
    for src in (tmap, lmap):
        for pieces in src.values():
            for p in pieces:
                if p["code"] not in seen:
                    seen[p["code"]] = 1
                    agg.append({"code": p["code"], "x": (len(agg) % 8) * 16, "y": (len(agg) // 8) * 16,
                                "fx": False, "fy": False})
    out.append(("rastan_body_complete", "Rastan palette coverage (all %d torso + %d leg cells)" %
                (len(tmap), len(lmap)), agg, "diagnostic", 999, MAPKEY))
    counts = {"fullbody": len(_h24_fullbody_pairings()), "torso": len(tmap), "legs": 52,
              "legs_nonblank": len(lmap)}
    return out, counts


# ---------- shared-palette solver ----------
def _de00(a, b):
    def lab(rgb):
        r, g, bl = [c / 255 for c in rgb]
        f = lambda c: ((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92
        r, g, bl = f(r), f(g), f(bl)
        X = (r * .4124 + g * .3576 + bl * .1805) / .95047
        Y = r * .2126 + g * .7152 + bl * .0722
        Z = (r * .0193 + g * .1192 + bl * .9505) / 1.08883
        import math
        gg = lambda t: t ** (1 / 3) if t > .008856 else 7.787 * t + 16 / 116
        fx, fy, fz = gg(X), gg(Y), gg(Z)
        return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))
    import math
    L1, a1, b1 = lab(a); L2, a2, b2 = lab(b)
    C1 = math.hypot(a1, b1); C2 = math.hypot(a2, b2); Cb = (C1 + C2) / 2
    G = .5 * (1 - math.sqrt(Cb ** 7 / (Cb ** 7 + 25 ** 7))) if Cb else 0
    a1p, a2p = a1 * (1 + G), a2 * (1 + G)
    C1p, C2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
    h = lambda x, y: (math.degrees(math.atan2(y, x)) + 360) % 360
    h1, h2 = h(a1p, b1), h(a2p, b2)
    dLp = L2 - L1; dCp = C2p - C1p
    dhp = 0
    if C1p * C2p:
        dhp = h2 - h1
        dhp -= 360 if dhp > 180 else (-360 if dhp < -180 else 0)
    dHp = 2 * math.sqrt(C1p * C2p) * math.sin(math.radians(dhp) / 2)
    Lbp = (L1 + L2) / 2; Cbp = (C1p + C2p) / 2
    hbp = h1 + h2
    if C1p * C2p and abs(h1 - h2) > 180:
        hbp += 360 if h1 + h2 < 360 else -360
    hbp /= 2
    T = 1 - .17 * math.cos(math.radians(hbp - 30)) + .24 * math.cos(math.radians(2 * hbp)) + .32 * math.cos(math.radians(3 * hbp + 6)) - .20 * math.cos(math.radians(4 * hbp - 63))
    Sl = 1 + (.015 * (Lbp - 50) ** 2) / math.sqrt(20 + (Lbp - 50) ** 2)
    Sc = 1 + .045 * Cbp; Sh = 1 + .015 * Cbp * T
    Rt = -math.sin(math.radians(2 * 30 * math.exp(-(((hbp - 275) / 25) ** 2)))) * 2 * math.sqrt(Cbp ** 7 / (Cbp ** 7 + 25 ** 7))
    return math.sqrt((dLp / Sl) ** 2 + (dCp / Sc) ** 2 + (dHp / Sh) ** 2 + Rt * (dCp / Sc) * (dHp / Sh))


import math
def _oklab(rgb):
    r, g, b = [c / 255 for c in rgb]
    f = lambda c: ((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92
    r, g, b = f(r), f(g), f(b)
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
    A = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    B = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    return L, A, B


def _oklch(rgb):
    L, A, B = _oklab(rgb)
    C = math.hypot(A, B)
    h = (math.degrees(math.atan2(B, A)) + 360) % 360
    return L, C, h


_NEUTRAL_C = 0.02   # OKLCH chroma below this = neutral; its hue is ignored in midpoints
def _hue_center(rgbs):
    """Chroma-weighted circular hue mean (shortest-arc); returns (hue_or_None, spread_deg)."""
    xs = ys = 0.0
    hs = []
    for rgb in rgbs:
        L, C, h = _oklch(rgb)
        if C >= _NEUTRAL_C:
            xs += C * math.cos(math.radians(h)); ys += C * math.sin(math.radians(h)); hs.append(h)
    if not hs:
        return None, 0.0
    center = (math.degrees(math.atan2(ys, xs)) + 360) % 360
    def diff(a, b):
        d = abs(a - b) % 360
        return min(d, 360 - d)
    spread = max((diff(a, b) for a in hs for b in hs), default=0.0)
    return center, spread


def _ang(a, b):
    d = abs(a - b) % 360
    return min(d, 360 - d)


_LEGAL = [[LV3[R], LV3[G], LV3[B]] for R in range(8) for G in range(8) for B in range(8)]
def _best_cram(members):
    """target minimizing (max ΔE, then pixel-weighted mean) over legal Genesis colors."""
    best = None
    for rgb in _LEGAL:
        des = [_de00(m[0], rgb) for m in members]
        worst = max(des)
        wmean = sum(d * m[1] for d, m in zip(des, members)) / max(1, sum(m[1] for m in members))
        key = (round(worst, 4), round(wmean, 4))
        if best is None or key < best[0]:
            R = rgb[0] and LV3.index(rgb[0]) or 0
            r = LV3.index(rgb[0]); g = LV3.index(rgb[1]); b = LV3.index(rgb[2])
            best = (key, "0x%04X" % ((b << 9) | (g << 5) | (r << 1)), worst, wmean, rgb)
    return best


def solve_group(usages):
    """Cluster used colors across usages (never two from one usage) into <=15 target entries; best legal CRAM each."""
    nodes = []  # (usage_key, src_index, rgb, pixels, natcram)
    for u in usages:
        for c in u["used_colors"]:
            nodes.append([u["usage_id"], c["src_index"], c["arcade_rgb8"], c["pixel_count"], c["genesis_cram"]])
    # each node its own cluster; greedily merge cross-usage pairs (exact -> natural -> low ΔE), never same-usage in a cluster
    clusters = [[n] for n in nodes]
    def usages_in(cl):
        return set(m[0] for m in cl)

    def try_merge(threshold, only_exact=False, only_nat=False):
        merged = True
        while merged:
            merged = False
            best = None
            for i in range(len(clusters)):
                for jx in range(i + 1, len(clusters)):
                    if usages_in(clusters[i]) & usages_in(clusters[jx]):
                        continue
                    # candidate merge cost = max pairwise ΔE among all members
                    d = max(_de00(a[2], b[2]) for a in clusters[i] for b in clusters[jx])
                    if only_exact and any(a[2] != b[2] for a in clusters[i] for b in clusters[jx]):
                        continue
                    if only_nat and any(a[4] != b[4] for a in clusters[i] for b in clusters[jx]):
                        continue
                    if d <= threshold and (best is None or d < best[0]):
                        best = (d, i, jx)
            if best:
                _, i, jx = best
                clusters[i] += clusters[jx]
                del clusters[jx]
                merged = True

    try_merge(0.01, only_exact=True)
    try_merge(0.01, only_nat=True)
    # if still >15, merge closest cross-usage pairs regardless (perceptual) until <=15
    perceptual = 0.0
    while len(clusters) > 15:
        best = None
        for i in range(len(clusters)):
            for jx in range(i + 1, len(clusters)):
                if usages_in(clusters[i]) & usages_in(clusters[jx]):
                    continue
                d = max(_de00(a[2], b[2]) for a in clusters[i] for b in clusters[jx])
                if best is None or d < best[0]:
                    best = (d, i, jx)
        if best is None:
            break  # cannot merge further without violating MRD
        perceptual = max(perceptual, best[0])
        _, i, jx = best
        clusters[i] += clusters[jx]
        del clusters[jx]
    feasible = len(clusters) <= 15
    entries = []
    for ci, cl in enumerate(clusters):
        members = [(m[2], m[3]) for m in cl]
        _, cram, worst, wmean, rgb = _best_cram(members)
        entries.append({"target_index": ci + 1, "cram": cram, "rgb": rgb, "worst_de": round(worst, 2),
                        "wmean_de": round(wmean, 2), "members": [{"usage_id": m[0], "src_index": m[1],
                        "rgb": m[2], "pixels": m[3], "de": round(_de00(m[2], rgb), 2)} for m in cl]})
    # per-object metrics
    per = {}
    for u in usages:
        des = []
        for e in entries:
            for m in e["members"]:
                if m["usage_id"] == u["usage_id"]:
                    des.append((m["de"], m["pixels"]))
        if des:
            per[u["usage_id"]] = {"worst_de": round(max(d for d, _ in des), 2),
                                  "wmean_de": round(sum(d * p for d, p in des) / max(1, sum(p for _, p in des)), 2)}
    return {"feasible": feasible, "entries_used": len(clusters), "entries": entries, "per_object": per,
            "worst_perceptual_merge": round(perceptual, 2),
            "method": "greedy constrained clustering (exact->natural->nearest cross-usage); BEST SOLUTION FOUND (not proven global optimum)"}


_CHROMA_TOL = 0.10   # target chroma may differ from median source chroma by at most this (OKLCH)
def _natural_cram(rgb):
    r = min(range(8), key=lambda k: abs(LV3[k] - rgb[0]))
    g = min(range(8), key=lambda k: abs(LV3[k] - rgb[1]))
    b = min(range(8), key=lambda k: abs(LV3[k] - rgb[2]))
    return "0x%04X" % ((b << 9) | (g << 5) | (r << 1)), [LV3[r], LV3[g], LV3[b]]


def _best_cram_lh(members, de_limit=20.0, hue_tol=10.0):
    """HUE-SAFE luminance-first target. ADMISSIBILITY FIRST (ΔE<=limit, target hue inside source arc±tol,
    chroma sane), THEN lightness-first ranking. Returns None (NO VALID TARGET) if nothing is admissible.
    A single source always falls back to its own natural quantization (hue-safe by construction)."""
    rgbs = [m[0] for m in members]
    Ls = [_oklch(r)[0] for r in rgbs]
    Cs = sorted(_oklch(r)[1] for r in rgbs)
    desiredC = Cs[len(Cs) // 2]
    chrom = [_oklch(r)[2] for r in rgbs if _oklch(r)[1] >= _NEUTRAL_C]  # hues of chromatic members
    hueC, spread = _hue_center(rgbs)
    best = None
    for rgb in _LEGAL:
        tL, tC, tH = _oklch(rgb)
        des = [_de00(m[0], rgb) for m in members]
        if max(des) > de_limit:                                  # (1) catastrophic ΔE backstop
            continue
        if chrom and not _hue_in_arc(tH, chrom, hue_tol):        # (2) target hue must stay in source family
            continue
        if chrom and abs(tC - desiredC) > _CHROMA_TOL:           # (3) chroma sanity
            continue
        dLs = [abs(l - tL) for l in Ls]
        worstL = max(dLs); meanL = sum(dLs) / len(dLs)
        hueErr = _ang(hueC, tH) if hueC is not None else 0.0
        key = (round(worstL, 4), round(meanL, 4), round(hueErr, 1), round(abs(desiredC - tC), 3),
               round(max(des), 3), round(sum(des) / len(des), 3))   # lightness-first among ADMISSIBLE
        if best is None or key < best[0]:
            best = (key, _natural_cram(rgb)[0], max(des), sum(des) / len(des), rgb, worstL, meanL, hueC, spread, tH)
    if best is None:
        if len(members) == 1:                                     # guaranteed-safe self quantization
            cram, rgb = _natural_cram(rgbs[0])
            tL, tC, tH = _oklch(rgb)
            return ((0, 0, 0, 0, _de00(rgbs[0], rgb), _de00(rgbs[0], rgb)), cram, _de00(rgbs[0], rgb),
                    _de00(rgbs[0], rgb), rgb, abs(Ls[0] - tL), abs(Ls[0] - tL), hueC, spread, tH)
        return None                                               # NO VALID TARGET -> cluster inadmissible
    return best


def _min_hue_arc(hues):
    """Smallest circular arc (deg) covering all hues (correct wrap: 350,5,15 -> 25 not 345)."""
    if len(hues) < 2:
        return 0.0
    hs = sorted(hues)
    gaps = [(hs[(i + 1) % len(hs)] - hs[i]) % 360 for i in range(len(hs))]
    return 360 - max(gaps)


def _cluster(usages, rank, fit_entries=15, legal=None):
    """Constrained clustering: never 2 colors from one domain; merge by `rank` ascending until <=fit.
    `legal(clusterA, clusterB)` may veto a perceptual merge (hue-safety for the luminance/hue solver)."""
    nodes = []
    for u in usages:
        for c in u["used_colors"]:
            nodes.append([u["usage_id"], c["src_index"], c["arcade_rgb8"], c["pixel_count"], c["genesis_cram"]])
    clusters = [[n] for n in nodes]
    usin = lambda cl: set(m[0] for m in cl)
    # exact-RGB + natural first (lossless), then rank-driven merges only as needed to fit (Fidelity)
    def merge_pass(pred):
        changed = True
        while changed:
            changed = False
            best = None
            for i in range(len(clusters)):
                for jx in range(i + 1, len(clusters)):
                    if usin(clusters[i]) & usin(clusters[jx]):
                        continue
                    ok, cost = pred(clusters[i], clusters[jx])
                    if ok and (best is None or cost < best[0]):
                        best = (cost, i, jx)
            if best:
                _, i, jx = best; clusters[i] += clusters[jx]; del clusters[jx]; changed = True
    merge_pass(lambda a, b: (all(x[2] == y[2] for x in a for y in b), 0))
    merge_pass(lambda a, b: (all(x[4] == y[4] for x in a for y in b), 0))
    worst_merge = 0.0
    while len(clusters) > fit_entries:
        best = None
        for i in range(len(clusters)):
            for jx in range(i + 1, len(clusters)):
                if usin(clusters[i]) & usin(clusters[jx]):
                    continue
                if legal and not legal(clusters[i], clusters[jx]):
                    continue
                cost = max(rank(x[2], y[2]) for x in a2(clusters, i) for y in a2(clusters, jx))
                if best is None or cost < best[0]:
                    best = (cost, i, jx)
        if best is None:
            break  # cannot merge further without violating MRD or hue-safety
        worst_merge = max(worst_merge, best[0]); _, i, jx = best; clusters[i] += clusters[jx]; del clusters[jx]
    return clusters, worst_merge


def a2(clusters, i):
    return clusters[i]


def _hue_in_arc(h, hues, tol):
    if not hues:
        return True
    hs = sorted(hues)
    gaps = [(hs[(i + 1) % len(hs)] - hs[i]) % 360 for i in range(len(hs))]
    start = hs[(gaps.index(max(gaps)) + 1) % len(hs)]  # arc begins after the largest gap
    span = 360 - max(gaps)
    off = (h - start) % 360
    return off <= span + tol or off >= 360 - tol


def _collapse_domains(usages):
    """Collapse multiple preview representations of one semantic object (same object_id) into ONE palette domain:
    union used colors (max pixels) + union MRD. Preview frames must not multiply a domain's palette participation."""
    by = {}
    for u in usages:
        d = by.setdefault(u["object_id"], {"usage_id": "domain:" + u["object_id"], "object_id": u["object_id"],
                                           "display_name": u["display_name"].split(" (")[0], "cols": {}, "reps": [],
                                           "sprite_bank": u["sprite_bank"], "pieces": u["pieces"], "bounds": u["bounds"]})
        d["reps"].append(u["usage_id"])
        for c in u["used_colors"]:
            k = tuple(c["arcade_rgb8"])
            if k not in d["cols"] or c["pixel_count"] > d["cols"][k]["pixel_count"]:
                d["cols"][k] = c
    out = []
    for d in by.values():
        uc = list(d["cols"].values())
        # union MRD: every pair of the domain's distinct colors co-occurs somewhere in its representations
        idxs = [c["src_index"] for c in uc]
        mrd = [[a, b] for i, a in enumerate(idxs) for b in idxs[i + 1:]]
        out.append({"usage_id": d["usage_id"], "object_id": d["object_id"], "display_name": d["display_name"],
                    "used_colors": uc, "mrd_pairs": mrd, "n_used": len(uc), "sprite_bank": d["sprite_bank"],
                    "pieces": d["pieces"], "bounds": d["bounds"], "representations": d["reps"]})
    return out


def solve_group(usages, mode="delta_e", fit_entries=15, hue_limit=45.0, de_limit=20.0, hue_tol=10.0):
    """mode='delta_e' (perceptual) or 'luminance_hue' (lightness-first, HUE-SAFE). Collapses preview reps to domains."""
    usages = _collapse_domains(usages)
    if mode == "luminance_hue":
        rank = lambda a, b: abs(_oklch(a)[0] - _oklch(b)[0])
        def legal(ca, cb):
            rgbs = [m[2] for m in (ca + cb)]
            ch = [_oklch(r)[2] for r in rgbs if _oklch(r)[1] >= _NEUTRAL_C]
            if len(ch) >= 2 and _min_hue_arc(ch) > hue_limit:    # cluster hue-span gate
                return False
            best = _best_cram_lh([(m[2], m[3]) for m in (ca + cb)], de_limit, hue_tol)
            return best is not None                              # a hue-safe legal target must exist
    else:
        rank = lambda a, b: _de00(a, b)
        legal = None
    clusters, worst_merge = _cluster(usages, rank, fit_entries, legal)
    feasible = len(clusters) <= fit_entries
    entries = []
    for ci, cl in enumerate(clusters):
        members = [(m[2], m[3]) for m in cl]
        if mode == "luminance_hue":
            res = _best_cram_lh(members, de_limit, hue_tol)
            if res is None:                       # no hue-safe target: keep members as separate safe singletons
                for m in cl:
                    r2 = _best_cram_lh([(m[2], m[3])], de_limit, hue_tol)
                    _, cram, worst, wmean, rgb, worstL, meanL, hueC, spread, tH = r2
                    entries.append(dict(target_index=len(entries) + 1, cram=cram, rgb=rgb, worst_de=round(worst, 2),
                                        wmean_de=round(wmean, 2), worst_dL=round(worstL, 4), mean_dL=round(meanL, 4),
                                        target_hue=round(tH, 1), hue_spread=0.0, src_hue_center=None,
                                        members=[{"usage_id": m[0], "src_index": m[1], "rgb": m[2], "pixels": m[3],
                                                  "de": round(_de00(m[2], rgb), 2),
                                                  "dL": round(abs(_oklch(m[2])[0] - _oklch(rgb)[0]), 4),
                                                  "src_hue": round(_oklch(m[2])[2], 1)}]))
                continue
            _, cram, worst, wmean, rgb, worstL, meanL, hueC, spread, tH = res
            extra = {"worst_dL": round(worstL, 4), "mean_dL": round(meanL, 4),
                     "target_hue": round(tH, 1), "hue_spread": round(spread, 1),
                     "src_hue_center": (round(hueC, 1) if hueC is not None else None)}
        else:
            key, cram, worst, wmean, rgb = _best_cram(members)
            worstL = max(abs(_oklch(m[0])[0] - _oklch(rgb)[0]) for m in members)
            extra = {"worst_dL": round(worstL, 4)}
        entries.append(dict(target_index=ci + 1, cram=cram, rgb=rgb, worst_de=round(worst, 2), wmean_de=round(wmean, 2),
                            members=[{"usage_id": m[0], "src_index": m[1], "rgb": m[2], "pixels": m[3],
                                      "de": round(_de00(m[2], rgb), 2), "dL": round(abs(_oklch(m[2])[0] - _oklch(rgb)[0]), 4),
                                      "src_hue": round(_oklch(m[2])[2], 1)} for m in cl], **extra))
    per = {}
    for u in usages:
        des = []; dls = []
        for e in entries:
            for m in e["members"]:
                if m["usage_id"] == u["usage_id"]:
                    des.append((m["de"], m["pixels"])); dls.append(m["dL"])
        if des:
            per[u["usage_id"]] = {"worst_de": round(max(d for d, _ in des), 2),
                                  "wmean_de": round(sum(d * p for d, p in des) / max(1, sum(p for _, p in des)), 2),
                                  "worst_dL": round(max(dls), 4)}
    feasible = len(entries) <= fit_entries        # recompute: safe splits may raise the entry count
    return {"solver": mode, "feasible": feasible, "entries_used": len(entries), "safe_entries_required": len(entries),
            "one_line_capacity": fit_entries, "entries": entries, "per_object": per,
            "worst_perceptual_merge": round(worst_merge, 2),
            "settings": {"hue_limit": hue_limit, "de_limit": de_limit, "hue_tol": hue_tol, "neutral_c": _NEUTRAL_C},
            "method": ("luminance-first (OKLab ΔL) HUE-SAFE clustering + admissibility-gated legal CRAM" if mode == "luminance_hue"
                       else "perceptual ΔE00 clustering + best-legal CRAM") + "; BEST SOLUTION FOUND"}


def _comp_pieces(base, anim, comp, minp=1):
    """Compositor-VM pieces for a (base, anim, compositor_selector), anchored to (0,0), keeping each piece's
    own palette nibble. Like _manifest_vm_pieces but with an explicit compositor selector and a configurable
    minimum piece count (rewards are a single authentic tile). Empty if fewer than `minp` pieces."""
    import sys
    p = os.path.join(ROOT, "tools/graphics_optimizer")
    if p not in sys.path:
        sys.path.insert(0, p)
    try:
        from compositor_vm import ActorRenderState, visible_pieces
        sat = visible_pieces(ActorRenderState(base, anim, comp))
    except Exception:
        return []
    if len(sat) < minp:
        return []
    def s9(v):
        v &= 0x1FF
        return v - 0x200 if v & 0x100 else v
    raw = [{"code": q.tile & 0x1FFF, "x": s9(q.x), "y": s9(q.y),
            "fx": bool(q.hflip), "fy": bool(q.vflip), "palette": int(q.palette) & 0xF} for q in sat]
    ox = min(q["x"] for q in raw); oy = min(q["y"] for q in raw)
    return [{"code": q["code"], "x": q["x"] - ox, "y": q["y"] - oy, "fx": q["fx"], "fy": q["fy"],
            "palette": q["palette"]} for q in raw]


_ROPE_USAGES_CACHE = None
def rope_climber_usages():
    """PROMPT-ID-0091 (Cody PROMPT-ID-0090): the family-8 ROPE CLIMBER, split OUT of the Green Sword Knight.
    Cody source-proved base $0241, family 8, state $11 (handler $4684E family-8 branch), programs $56,$59,$5A
    (comp 0). This is a DISTINCT (base, program) identity -- NOT the $033E knight. Human visual label is only
    Tighe-visual (PARTIAL); the technical actor identity is PROVEN. Its mapping is INDEPENDENT of the knight
    (the current $033E-generated mapping does not apply). R1-S2 scene usage; per-piece arcade palettes."""
    global _ROPE_USAGES_CACHE
    if _ROPE_USAGES_CACHE is not None:
        return _ROPE_USAGES_CACHE
    out = []
    obj = "object:castle.rope_climber.family8.r1"
    note = ("base $0241, family 8, state $11; handler $4684E family-8 branch selects $56,$59,$5A for the LIVE "
            "actor base $0241 (Cody PROMPT-ID-0090). SEPARATE from the $033E Green Sword Knight; a program "
            "number is not a global sprite identity. Human identity 'Rope Climber' is Tighe-visual (PARTIAL).")
    for order, anim in enumerate((0x56, 0x59, 0x5A)):
        pcs = _comp_pieces(0x0241, anim, 0, minp=2)
        if not pcs:
            continue
        xs = [p["x"] for p in pcs]; ys = [p["y"] for p in pcs]
        nibs = sorted({p["palette"] for p in pcs})
        out.append({
            "usage_id": "usage:rope_climber_r1:anim0x%02X" % anim, "object_id": obj, "map_key": obj,
            "frame_category": "Rope climb (family 8)", "frame_label": "program 0x%02X" % anim, "frame_order": order,
            "player_counts": None, "weapon_counts": None,
            "display_name": "Rope Climber", "variant_label": "family-8 base $0241 (R1-S2)",
            "sprite_bank": "0x3%X" % nibs[0], "sprite_banks": ["0x3%X" % n for n in nibs], "multi_bank": len(nibs) > 1,
            "scene_key": "PAL-R1-S2-PLANEA-CASTLE", "round": 1, "subround": "R1-S2", "base": "0x0241",
            "family": 8, "provisional": True, "identity_note": note,
            # PALTOOL-003/004: QUARANTINED. 0154/workload v2 prove family-8 PROVEN_ABSENT in R1-S2
            # (schedule places $0241 in R1 records 6-7, not castle 16-21). This stale key is a
            # legacy/migration row only: it still LOADS (Test 2.0 unchanged) but is NOT a live
            # authorable R1-S2 actor. The rope pose is an unresolved visual question.
            "view": "research", "authorable": False, "membership": "legacy_quarantine",
            "quarantined_legacy_key": True,
            "quarantine_reason": "PALTOOL-003/004: family-8 R1-S2 membership not source-proven; "
                                 "0154/v2 prove PROVEN_ABSENT in R1-S2. Rope pose is visual-only.",
            "hardware_class": "PC090OJ sprite", "human_identity_status": "partial",
            "human_identity_label": "Rope pose (Tighe visual; family UNRESOLVED for R1-S2)",
            "mapping_scope": "legacy", "confidence": "R1-S2 membership NOT PROVEN (quarantined)",
            "pieces": pcs, "n_pieces": len(pcs),
            "bounds": [max(xs) - min(xs) + 16, max(ys) - min(ys) + 16],
            "composite_proven": True, "preview_type": "ARCADE COMPOSITE (family-8 $0241)",
            "used_colors": _castle_used_colors(pcs, 1), "mrd_pairs": [],
            "n_used": len({(p["palette"], v) for p in pcs for v in cell_indices(p["code"]) if v}),
        })
    _ROPE_USAGES_CACHE = out
    return out


# Cody PROMPT-ID-0090 exact reward census: kind -> (anim, code, identity_byte, value, embedded_line).
# All 17 are family-12 base $0A5A under compositor 2 (one authentic tile per kind); +$27 override is clear.
# kinds 1-13 -> embedded palette line 0; kinds 14-17 -> embedded palette line 3. Exact human item names are
# PENDING (do NOT guess axe/hammer/etc from silhouette). Reward identity table 0x40C2E, score table 0x40C40.
_REWARD_TABLE = [
    (1, 0x13, 0xA5A, 0x17, 0x0010, 0), (2, 0x14, 0xA5B, 0x18, 0x0020, 0), (3, 0x15, 0xA5C, 0x19, 0x0030, 0),
    (4, 0x16, 0xA5D, 0x12, 0x0100, 0), (5, 0x17, 0xA5E, 0x13, 0x0200, 0), (6, 0x18, 0xA5F, 0x14, 0x0010, 0),
    (7, 0x19, 0xA60, 0x15, 0x0020, 0), (8, 0x1A, 0xA61, 0x1D, 0x0020, 0), (9, 0x1B, 0xA62, 0x1C, 0x0020, 0),
    (10, 0x1C, 0xA63, 0x16, 0x0010, 0), (11, 0x1D, 0xA65, 0x1B, 0x0010, 0), (12, 0x1E, 0xA67, 0x1A, 0x0050, 0),
    (13, 0x1F, 0xA69, 0x11, 0x0030, 0), (14, 0x20, 0xA6E, 0x0D, 0x0010, 3), (15, 0x21, 0xA6F, 0x0E, 0x0015, 3),
    (16, 0x22, 0xA70, 0x0F, 0x0020, 3), (17, 0x23, 0xA71, 0x10, 0x0025, 3),
]
_REWARD_USAGES_CACHE = None
def gameplay_reward_usages():
    """PROMT-ID-0321: the 17 gameplay reward kinds are 17 INDIVIDUAL sprite objects (object_id = map_key =
    object:item.reward.kindNN). They were previously one parent object whose 17 "frames" were in fact different
    gameplay items; each kind is one source record = one authentic tile and has no animation alternatives.
    History (PROMPT-ID-0091 / Cody PROMPT-ID-0090): 17 individual children. The false three-bank model ($30/$31/$37) is removed. Source path: schedule +$36 ->
    $40CCC/$40D32 -> family 12, base $0A5A -> compositor 2 -> anim $13-$23 -> embedded palette line 0 (kinds
    1-13) or 3 (kinds 14-17). One reward child = ONE source record = ONE authentic tile. NOTHING is
    auto-mapped to a Genesis line (Tighe authors targets)."""
    global _REWARD_USAGES_CACHE
    if _REWARD_USAGES_CACHE is not None:
        return _REWARD_USAGES_CACHE
    import appearance_authority as _aa
    out = []
    for kind, anim, code, ident, value, line in _REWARD_TABLE:
        pcs = _comp_pieces(0x0A5A, anim, 2, minp=1)
        # Fall back to the exact source tile code if the single-piece composite is empty.
        if not pcs:
            pcs = [{"code": code, "x": 0, "y": 0, "fx": False, "fy": False, "palette": line}]
        pal = _arcade_round_palette(1, line)
        used = {}
        for p in pcs:
            for v in cell_indices(p["code"]):
                if v:
                    used[v] = used.get(v, 0) + 1
        used_colors = []
        for idx in sorted(used):
            rgb = pal[idx] if idx < len(pal) else [0, 0, 0]
            disp, cram, _ = gen_quant(rgb)
            used_colors.append({"src_index": idx, "arcade_rgb8": rgb, "hex": "#%02X%02X%02X" % tuple(rgb),
                                "pixel_count": used[idx], "genesis_rgb8": disp, "genesis_cram": cram})
        xs = [p["x"] for p in pcs]; ys = [p["y"] for p in pcs]
        child = "object:item.reward.kind%02d" % kind
        alias = (_aa.HUMAN_ALIASES.get("reward.kind%02d" % kind) or {}).get("alias")
        out.append({
            "usage_id": "usage:reward_kind%02d:anim0x%02X" % (kind, anim),
            "object_id": child, "map_key": child, "child_id": child,
            "group_label": "Gameplay Rewards",
            "frame_category": "fullbody",
            "frame_label": "Kind %02d · code $%03X" % (kind, code), "frame_order": 0,
            "player_counts": None, "weapon_counts": None,
            "display_name": "Gameplay Reward Kind %02d" % kind, "variant_label": "Kind %d (identity $%02X)" % (kind, ident),
            "sprite_bank": "0x3%X" % line, "sprite_banks": ["0x3%X" % line], "multi_bank": False,
            "scene_key": None, "round": None, "subround": None, "base": "0x0A5A", "family": 12,
            "provisional": True, "membership": "shared", "view": "authoring", "authorable": True,
            "hardware_class": "PC090OJ sprite", "human_identity_status": "alias" if alias else "pending",
            "human_identity_label": ("%s (Tighe visual alias) — Reward kind %d" % (alias, kind)) if alias
                                    else "Reward kind %d — item name not established" % kind,
            "human_alias": alias,
            "mapping_scope": "shared", "confidence": "source PROVEN · human name PENDING",
            "reward_meta": {"kind": kind, "identity_byte": "0x%02X" % ident, "value": "0x%04X" % value,
                            "anim": "0x%02X" % anim, "code": "0x%03X" % code, "compositor": 2,
                            "embedded_line": line},
            "identity_note": ("family-12 base $0A5A, compositor 2, anim $%02X, code $%03X; embedded palette "
                              "line %d; +$27 override clear. Human item name PENDING (no silhouette guessing)."
                              % (anim, code, line)),
            "pieces": pcs, "n_pieces": len(pcs),
            "bounds": [max(xs) - min(xs) + 16, max(ys) - min(ys) + 16],
            "composite_proven": True, "preview_type": "ARCADE REWARD (comp 2 · line %d)" % line,
            "used_colors": used_colors, "mrd_pairs": [], "n_used": len(used_colors),
        })
    _REWARD_USAGES_CACHE = out
    return out


_BOSS_USAGES_CACHE = None
def r1_boss_usages():
    """PROMPT-ID-0091 (Cody PROMPT-ID-0090): the Round 1 boss as a scene-local GROUP under R1-S3 / Sub-Round
    3, NOT a field enemy. Body: base $061D, rec type $0E, slot A5+$0708, compositor 1, anim $00, program
    $47908, embedded line F, +$27=0. Auxiliary (type-15): base $061D, rec type $0F, creator $457B2/$457D0,
    compositor 1, anim $14, program $47E54, embedded line F, +$27=0 (role/count/lifetime PARTIAL). Death/
    effect: PARTIAL until the phase inventory is complete. Palette: SOURCE LINE F is PROVEN; the exact staged
    RGB content is PARTIAL -- do NOT apply ordinary family-2 field-palette logic or invent colors, so these
    groups are NOT authorable yet."""
    global _BOSS_USAGES_CACHE
    if _BOSS_USAGES_CACHE is not None:
        return _BOSS_USAGES_CACHE
    scene = "PAL-R1-S3-PLANEA-BOSS"
    # NORMAL-STATE boss palette is PROVEN (Cody PROMT-ID-0095): the boss-specific ROM target table at
    # 0x4708C (15 words -> live physical line 0x4F) faded in by 0x47004. This is the body+dagger source
    # palette and is decoded from the ROM here, NOT the field pool 0x3BA88->0x4FD02 (0x4FE62 is rejected).
    BOSS_ROM_ADDR = 0x4708C
    palF = _rom_boss_target_palette(BOSS_ROM_ADDR, 15)
    DAGGER_INDICES = [0, 3, 4, 5, 6, 8, 10, 11, 13]   # dagger pixel-index subset (Cody PROMT-ID-0095)
    def _used(pcs, restrict=None):
        used = {}
        for p in pcs:
            for v in cell_indices(p["code"]):
                if v:
                    used[v] = used.get(v, 0) + 1
        uc = []
        for idx in sorted(used):
            if restrict is not None and idx not in restrict:
                continue
            rgb = palF[idx] if idx < len(palF) else [0, 0, 0]
            disp, cram, _ = gen_quant(rgb)
            uc.append({"src_index": idx, "arcade_rgb8": rgb, "hex": "#%02X%02X%02X" % tuple(rgb),
                       "pixel_count": used[idx], "genesis_rgb8": disp, "genesis_cram": cram,
                       "arcade_palette_line": "0x4F", "rom_source": "0x%05X" % BOSS_ROM_ADDR})
        return uc
    # Body uses the full source domain; the Flying Daggers share the SAME source palette (index subset).
    SPECS = [
        ("object:boss.r1.body", "Round 1 Boss — Body", 0x00, 0x47908, 0x0E,
         "slot A5+$0708, rec type $0E, base $061D, comp 1, anim $00, program $47908, +$27=0; embedded line F "
         "-> physical line $4F; normal-state palette PROVEN (ROM $4708C, Cody PROMT-ID-0095).",
         "proven", None),
        ("object:boss.r1.flying_daggers", "Round 1 Boss — Flying Daggers", 0x14, 0x47E54, 0x0F,
         "rec type $0F via $457B2/$457D0, base $061D, comp 1, anim $14 (flight $1A-$1F), programs "
         "$47E54/$47E7A/$47E7F/$47E84/$47E8D/$47E92/$47E97, pattern $67B,$67C,$683-$689, +$27=0; embedded "
         "line F -> physical line $4F. SHARES R1 BOSS PALETTE (Cody PROMT-ID-0095).", "proven", DAGGER_INDICES),
    ]
    out = []
    for order, (obj, name, anim, prog, rectype, note, idstat, restrict) in enumerate(SPECS):
        pcs = _comp_pieces(0x061D, anim, 1, minp=1)
        if not pcs:
            continue
        xs = [p["x"] for p in pcs]; ys = [p["y"] for p in pcs]
        is_dagger = restrict is not None
        out.append({
            "usage_id": "usage:boss_r1_%s:anim0x%02X" % (obj.split(".")[-1], anim),
            "object_id": obj, "map_key": obj, "group_label": "Round 1 Boss",
            "frame_category": "Round 1 Boss", "frame_label": name, "frame_order": order,
            "player_counts": None, "weapon_counts": None,
            "display_name": name, "variant_label": "R1-S3 · program $%05X · physical line $4F" % prog,
            "sprite_bank": "0x3F", "sprite_banks": ["0x3F"], "multi_bank": False,
            "scene_key": scene, "round": 1, "subround": "R1-S3", "base": "0x061D",
            "record_type": "0x%02X" % rectype, "compositor": 1, "program": "0x%05X" % prog,
            # Palette RGB is PROVEN (ROM-sourced). Authoring stays gated on Tighe's final Genesis line
            # mapping (one shared context for body + daggers); the tool never auto-assigns a Genesis line.
            "provisional": False, "membership": "scene", "view": "authoring", "authorable": False,
            "hardware_class": "PC090OJ sprite", "human_identity_status": idstat,
            "human_identity_label": name,
            "flying_daggers": is_dagger,
            "shares_boss_palette": True,
            "shared_palette_context": "R1 Boss + Flying Daggers",
            "palette_line_requirement": "1 line (normal body+dagger presentation)",
            "mapping_scope": "scene", "confidence": "normal-state palette ROM-source PROVEN (Cody PROMT-ID-0095)",
            "palette_status": {"source_line": "F", "source_line_proven": True,
                               "physical_line": "0x4F",
                               "rgb_status": "PROVEN — ROM 0x4708C boss target table (Cody PROMT-ID-0095)",
                               "rom_source": "0x4708C-0x470A9", "count": 15, "index0": "black",
                               "fade_writer": "0x47004", "fade_lut": "0x46F84",
                               "note": "Boss-specific ROM target faded to physical line 0x4F; NOT the field pool "
                                       "0x3BA88->0x4FD02 (0x4FE62 and master line 0x4EE16 both rejected)."},
            "identity_note": note,
            "pieces": pcs, "n_pieces": len(pcs),
            "bounds": [max(xs) - min(xs) + 16, max(ys) - min(ys) + 16],
            "composite_proven": True,
            "preview_type": "R1 BOSS — ROM $4708C palette PROVEN (physical line $4F)",
            # Render the composite with the PROVEN ROM boss palette (palF), NOT the per-piece embedded
            # nibble-F field pool (_arcade_round_palette(1,0xF), which is the blue the old path showed).
            # The /api/render handler honors render_palette and skips the per-piece field-pool branch.
            "render_palette": [list(c) for c in palF],
            "used_colors": _used(pcs, restrict), "mrd_pairs": [], "n_used": 0,
        })
    # Death / post-boss effect group: PARTIAL phase inventory, no fabricated art, not authorable.
    out.append({
        "usage_id": "usage:boss_r1_effect_death:info", "object_id": "object:boss.r1.effect.death",
        "map_key": "object:boss.r1.effect.death", "group_label": "Round 1 Boss",
        "frame_category": "Round 1 Boss", "frame_label": "Death / post-boss effect", "frame_order": 90,
        "player_counts": None, "weapon_counts": None,
        "display_name": "Round 1 Boss — Death / Effect", "variant_label": "R1-S3 · phase inventory PARTIAL",
        "sprite_bank": "0x00", "sprite_banks": [], "multi_bank": False,
        "scene_key": scene, "round": 1, "subround": "R1-S3", "base": "0x061D",
        "provisional": True, "incomplete": True, "membership": "scene", "view": "authoring",
        "authorable": False, "hardware_class": "PC090OJ sprite", "human_identity_status": "partial",
        "human_identity_label": "Boss death/effect (phase inventory PARTIAL)",
        "mapping_scope": "scene", "confidence": "PARTIAL — full phase sequence not enumerated",
        "identity_note": ("boss behavior later activates death/effect records; the exact R1 phase sequence is "
                          "NOT enumerated. No fabricated art; disabled for authoring until proven."),
        "pieces": [], "n_pieces": 0, "bounds": [16, 16], "composite_proven": False,
        "preview_type": "PARTIAL — phase inventory pending (no static composite)",
        "used_colors": [], "mrd_pairs": [], "n_used": 0,
    })
    _BOSS_USAGES_CACHE = out
    return out


# ===== ROUND 2 scene-tagged rosters (same method as the Round-1 castle/boss rosters) ======================
# Membership is anchored to PROVEN evidence, NOT fabricated:
#   * analysis/enemy_sprite_lexicon/dynamic_signature_map.json -> the captured (round|subround|slot|base|anim)
#     signatures (round2_phase1 / round2_boss). This is the authoritative dynamic capture already in the repo.
#   * field schedule table 0x4A104 (installer 0x4A086), block=(0x13E-round)>>1, decoded by
#     tools/analysis/decode_field_schedule.py, cross-checked against the family base tables 0x45502 (var0) /
#     0x45562 (varN). The R2-S1 OUTDOOR band (0x13E 0x18..0x27) schedules families 0/1/3/4/8/11; the castle
#     band (0x28..0x2d) schedules family 2 (knight, covered by green_knight_usages) + family 5 -> NOT S1.
# Frames are rendered by the SAME compositor VM (0x3D054) the Bestiary and the R1 castle/boss browsers use;
# each base renders its OWN tiles (0x004B->~$4D, 0x0420->~$422, 0x0400->~$402 ...), so the frames are
# base-faithful. Labels are provisional source-derived; nothing is authored and no art is fabricated.
_R2_FRAMES_CACHE = {}
def _r2_field_frames(base, captured=None):
    """Distinct compositor frames for an R2 field base, ranked for a COHERENT single-enemy preview (tight
    bounding box + rich tile count) rather than the busiest multi-instance frame. Unlike _castle_frames this
    enumerates compositors 0 and 1 over the real animation range and prefers the dynamically-captured
    (comp, anim) when known. Returns (ranked list of (comp, anim, pcs, is_captured), distinct_count)."""
    key = (base, captured)
    if key in _R2_FRAMES_CACHE:
        return _R2_FRAMES_CACHE[key]
    distinct = {}
    for comp in (0, 1):
        for anim in range(0x80):                     # real animation range (high indices wrap/garble)
            pcs = _comp_pieces(base, anim, comp, minp=2)
            if not pcs:
                continue
            sig = tuple((p["code"], p["x"], p["y"], p["fx"], p["fy"], p["palette"]) for p in pcs)
            if sig not in distinct:
                distinct[sig] = (comp, anim, pcs)
    def _rank(item):
        comp, anim, pcs = item
        xs = [p["x"] for p in pcs]; ys = [p["y"] for p in pcs]
        w = max(xs) - min(xs) + 16; h = max(ys) - min(ys) + 16
        tight = 0 if (w <= 48 and h <= 48) else (1 if (w <= 80 and h <= 80) else 2)
        cap = 0 if (captured and comp == captured[0] and anim == captured[1]) else 1
        return (tight, cap, -len(pcs), anim)
    ranked = [(c, a, p, bool(captured and c == captured[0] and a == captured[1]))
              for (c, a, p) in sorted(distinct.values(), key=_rank)]
    _R2_FRAMES_CACHE[key] = (ranked, len(distinct))
    return _R2_FRAMES_CACHE[key]


_R2_FIELD_USAGES_CACHE = None
def r2_field_usages():
    """R2-S1 OUTDOOR field roster (mirrors r1s2_castle_usages): one browsable multi-frame object per PROVEN
    R2-S1 scheduled/captured actor base, scene-tagged PAL-R2-S1-PLANEA-OUTDOOR with the Round-2 per-round
    palette. Compositor-2 specials that do not statically decode are kept as honest INCOMPLETE nodes."""
    global _R2_FIELD_USAGES_CACHE
    if _R2_FIELD_USAGES_CACHE is not None:
        return _R2_FIELD_USAGES_CACHE
    SCENE = "PAL-R2-S1-PLANEA-OUTDOOR"
    MAXF = 10
    # (base, family, captured, note) — families from the R2-S1 schedule band. `captured` is the dynamic
    # signature map's (compositor, anim) when round2_phase1 recorded this base, else None (schedule-only).
    BASES = [
        (0x004B, 0, (0, 0x00), "family 0 base $004B; DYNAMIC CAPTURE round2_phase1 actor_2c8 comp0 anim $00; "
                               "field schedule 0x4A104 (R2-S1 band, blocks 11-18)"),
        (0x00D0, 1, None, "family 1 base $00D0; field schedule 0x4A104 (R2-S1 band, blocks 14-16). No R2 dynamic "
                          "anim captured — representative frames via the compositor VM, provisional."),
        (0x02E8, 3, None, "family 3 base $02E8; field schedule 0x4A104 (R2-S1 band, blocks 12-18). Representative "
                          "frames via the compositor VM — provisional."),
        (0x0420, 4, None, "family 4 base $0420 (introduced in Round 2); field schedule 0x4A104 (R2-S1 band, "
                          "blocks 13/17). Representative frames via the compositor VM — provisional."),
        (0x0241, 8, None, "family 8 base $0241 (the rope-climber family base, also R1-S2); field schedule "
                          "0x4A104 (R2-S1 band, blocks 14/16). Representative frames via the compositor VM — "
                          "provisional."),
        (0x0400, 11, (1, 0x01), "family 11 base $0400 (introduced in Round 2); DYNAMIC CAPTURE round2_phase1 "
                                "actor_2c8 comp1 anim $01; field schedule 0x4A104 (R2-S1 band, blocks 11-17)"),
    ]
    out = []
    for base, fam, captured, note in BASES:
        frames, total = _r2_field_frames(base, captured)
        obj_id = "object:r2field.base_0x%04X" % base
        name = "R2-S1 field actor · base $%04X (family %d)" % (base, fam)
        shown = list(frames[:MAXF])
        # Guarantee the PROVEN dynamically-captured frame is always browsable (even if the coherence
        # ranking placed it beyond MAXF), so the capture provenance is never dropped from the UI.
        if captured and not any(f[3] for f in shown):
            cap_frame = next((f for f in frames if f[3]), None)
            if cap_frame is not None:
                shown.append(cap_frame)
        for order, (comp, anim, pcs, is_cap) in enumerate(shown):
            nibs = sorted({p["palette"] for p in pcs})
            xs = [p["x"] for p in pcs]; ys = [p["y"] for p in pcs]
            out.append({
                "usage_id": "usage:r2field_0x%04X:c%d_anim0x%02X" % (base, comp, anim),
                "object_id": obj_id, "map_key": obj_id,
                "frame_category": None,
                "frame_label": ("anim 0x%02X (dynamic capture)" % anim) if is_cap else "anim 0x%02X" % anim,
                "frame_order": order,
                "player_counts": None, "weapon_counts": None,
                "display_name": name, "sprite_bank": "0x%02X" % nibs[0],
                "sprite_banks": ["0x%X" % n for n in nibs], "multi_bank": len(nibs) > 1,
                "scene_key": SCENE, "round": 2, "subround": "R2-S1", "base": "0x%04X" % base,
                "compositor": comp, "dynamic_captured_frame": is_cap,
                "provisional": True, "membership": "scene", "view": "authoring",
                "human_identity_status": ("proven" if captured else "scheduled"),
                "human_identity_label": name,
                "identity_note": note, "mapping_scope": "scene",
                "confidence": ("dynamic-captured + scheduled" if captured else "scheduled (static table 0x4A104)"),
                "pieces": pcs, "n_pieces": len(pcs),
                "bounds": [max(xs) - min(xs) + 16, max(ys) - min(ys) + 16],
                "composite_proven": True, "preview_type": "TRUE ARCADE COMPOSITE (provisional frame)",
                "used_colors": _castle_used_colors(pcs, 2), "mrd_pairs": [],
                "n_used": len({(p["palette"], v) for p in pcs for v in cell_indices(p["code"]) if v}),
                "frames_total_distinct": total,
            })
    # Compositor-2 specials captured in round2_phase1 (0x0A5A / 0x0A73): the compositor-2 program is not
    # statically decodable by the VM (0 pieces), so they are honest INCOMPLETE nodes — no fabricated art.
    for base in (0x0A5A, 0x0A73):
        out.append({
            "usage_id": "usage:r2field_0x%04X:info" % base,
            "object_id": "object:r2field.base_0x%04X.incomplete" % base,
            "map_key": "object:r2field.base_0x%04X.incomplete" % base,
            "frame_category": None, "frame_label": "compositor-2 (not statically decodable)", "frame_order": 0,
            "player_counts": None, "weapon_counts": None,
            "display_name": "R2-S1 field actor · base $%04X (compositor-2)" % base,
            "sprite_bank": "0x00", "sprite_banks": [], "multi_bank": False,
            "scene_key": SCENE, "round": 2, "subround": "R2-S1", "base": "0x%04X" % base,
            "provisional": True, "incomplete": True, "membership": "scene", "view": "authoring",
            "authorable": False, "hardware_class": "PC090OJ sprite", "human_identity_status": "partial",
            "human_identity_label": "R2-S1 compositor-2 actor (graphics pending)",
            "mapping_scope": "scene", "confidence": "dynamic-captured membership; compositor-2 art not decodable",
            "identity_note": ("DYNAMIC CAPTURE round2_phase1 actor_2c8 base $%04X comp2 anim $02 "
                              "(dynamic_signature_map.json); the compositor-2 program does not statically "
                              "decode to pieces, so no frame is fabricated." % base),
            "pieces": [], "n_pieces": 0, "bounds": [16, 16], "composite_proven": False,
            "preview_type": "INCOMPLETE — compositor-2 program not statically decodable (no composite)",
            "used_colors": [], "mrd_pairs": [], "n_used": 0,
        })
    _R2_FIELD_USAGES_CACHE = out
    return out


_R2_BOSS_USAGES_CACHE = None
def r2_boss_usages():
    """R2-S3 boss roster (mirrors r1_boss_usages). CORRECTED (Tighe, 2026-11-08): the R2 boss BODY is a
    SEPARATE body at base $0753 — NOT $061D. $061D is the ROUND-1 boss body; the earlier roster used it
    because dynamic_signature_map.json captured the SAME degenerate signature ($061D/$0275) for all six
    rounds' bosses (it does not discriminate the per-round boss at all). The real per-round boss bodies are
    statically PROVEN (Andy_per_round_boss_actor_map.md / manifest per_round_boss_body_map): trigger
    0x45330->0x4449E, table 0x444E0[round-1]={0E,13,14,15,10,17} -> loader 0x4543E/table 0x45592 -> bodies
    R1 $061D, R2 $0753, R3 $082C, R4 $07BF, R5 $0988, R6 $0B35. When the R2 boss deploys its WINGS, those
    reuse the FLYING-DEMON wing sprites (base $0129, bank $35) with a different R2-boss palette (Tighe
    visual ground truth) — a separate shared-sprite component, not part of the body. PALETTE IS PENDING:
    the R2 boss fade is not independently proven (0x45684 boss branch / table 0x456EC, live-variant
    dependent), so nothing is authorable and no colors are invented."""
    global _R2_BOSS_USAGES_CACHE
    if _R2_BOSS_USAGES_CACHE is not None:
        return _R2_BOSS_USAGES_CACHE
    SCENE = "PAL-R2-S3-PLANEA-BOSS"
    # (object, name, base, anim, comp, idstat, note). Body = the proven R2 body base $0753 (rendered via
    # the shared boss compositor program rebased onto the R2 tile region $07xx; per-R2-frame capture still
    # PENDING). Wings = the shared flying-demon sprites ($0129) the R2 boss deploys, recolored.
    SPECS = [
        ("object:boss.r2.body", "Round 2 Boss — Body", 0x0753, 0x01, 1, "proven",
         "PROVEN per-round boss body base $0753 (R2): trigger 0x45330->0x4449E, table 0x444E0[1]=0x13 -> "
         "loader 0x4543E / table 0x45592 -> base $0753, comp1 @A5+0x708 (Andy_per_round_boss_actor_map.md; "
         "manifest per_round_boss_body_map). SUPERSEDES the degenerate dynamic_signature_map.json capture "
         "that reported $061D (the Round-1 body) for every round. Geometry shown via the shared boss "
         "compositor program rebased to the R2 tile region ($07xx); the per-R2-frame capture and the R2 "
         "body-update dispatch are still PENDING."),
        ("object:boss.r2.wings", "Round 2 Boss — Wings (shared flying-demon sprites $0129)", 0x0129, 0x01, 1, "partial",
         "The R2 boss is a SEPARATE body ($0753); when its wings deploy they reuse the FLYING-DEMON wing "
         "sprites (base $0129, palette bank $35) with a different R2-boss palette — Tighe visual ground "
         "truth (R2 boss screenshots). The static component-spawn link is UNRESOLVED (the R2 body "
         "positioning state 0x42318 spawns no captured child; doc 'components PENDING'), so the wing colors "
         "are NOT asserted and this is not authorable. Shown as the flying-demon winged composite to "
         "identify the shared wing sprites."),
    ]
    out = []
    for order, (obj, name, base, anim, comp, idstat, note) in enumerate(SPECS):
        pcs = _comp_pieces(base, anim, comp, minp=1)
        if not pcs:
            continue
        xs = [p["x"] for p in pcs]; ys = [p["y"] for p in pcs]
        out.append({
            "usage_id": "usage:boss_r2_%s:anim0x%02X" % (obj.split(".")[-1], anim),
            "object_id": obj, "map_key": obj, "group_label": "Round 2 Boss",
            "frame_category": "Round 2 Boss", "frame_label": name, "frame_order": order,
            "player_counts": None, "weapon_counts": None,
            "display_name": name, "variant_label": "R2-S3 · base $%04X · comp %d · anim $%02X" % (base, comp, anim),
            "sprite_bank": "0x%02X" % (sorted({p["palette"] for p in pcs})[0]),
            "sprite_banks": ["0x%X" % n for n in sorted({p["palette"] for p in pcs})],
            "multi_bank": len({p["palette"] for p in pcs}) > 1,
            "scene_key": SCENE, "round": 2, "subround": "R2-S3", "base": "0x%04X" % base,
            "compositor": comp, "provisional": True, "membership": "scene", "view": "authoring",
            "incomplete": (idstat == "partial"),
            "authorable": False, "hardware_class": "PC090OJ sprite", "human_identity_status": idstat,
            "human_identity_label": name, "mapping_scope": "scene",
            "confidence": "composite PROVEN (dynamic capture); palette PENDING (R2 boss fade not proven)",
            "palette_status": {"rgb_status": "PENDING — R2 boss palette not independently proven. The R2 boss "
                               "body base is $0753 (proven) but its per-round fade is not verified here (boss "
                               "palette via the 0x45684 branch / table 0x456EC, live-variant dependent). The "
                               "deployed wings reuse the flying-demon sprites ($0129) recolored. No colors are "
                               "asserted and the group is not authorable."},
            "identity_note": note,
            "pieces": pcs, "n_pieces": len(pcs),
            "bounds": [max(xs) - min(xs) + 16, max(ys) - min(ys) + 16],
            "composite_proven": True,
            "preview_type": "R2 BOSS composite (provisional Round-2 palette — fade PENDING)",
            "used_colors": _castle_used_colors(pcs, 2), "mrd_pairs": [], "n_used": 0,
        })
    _R2_BOSS_USAGES_CACHE = out
    return out


# ===== ROUND 3 scene-tagged rosters (PROMT-ID-0190) ======================================================
# Same provenance-anchored method as the Round-1/Round-2 rosters (nothing fabricated):
#   * field schedule table 0x4A104 (installer 0x4A086), block=(0x13E-round)>>1, decoded by
#     tools/analysis/decode_field_schedule.py. The R3 progression band (0x13E 0x2E..0x44) schedules
#     OUTDOOR families 0/1/3/4/6/8/11 and CASTLE family 2 (knight)+5, cross-checked against the family
#     base tables 0x45502 (var0)/0x45562 (varN). Family 6 base $03B3 is first scheduled in Round 3.
#   * analysis/enemy_sprite_lexicon/dynamic_signature_map.json -> round3_phase1 / round3_castle /
#     round3_boss captured (base, compositor) signatures (the authoritative dynamic capture in the repo).
#   * scripted-enemy control flow (PROMT-ID-0188): the Flying Demon ($0129) has 3 scripted creation
#     routes in Round 3 (flying_demon_scripted_routes[] R3 rows) and the Small/Large bats ($0268/$03F6)
#     are scripted via 0x45B18; these are SCRIPTED enemies (dispatcher 0x450D8 wrapper 0x4AE62), a
#     distinct creation class from the field-schedule actors — tagged membership "scripted".
#   * per-round boss body map (Andy_per_round_boss_actor_map.md / manifest per_round_boss_body_map):
#     trigger 0x45330->0x4449E, table 0x444E0[round-1]={0E,13,14,15,10,17} -> loader 0x4543E/0x45592;
#     the Round-3 boss body base is $082C. Its wings reuse the shared flying-demon sprites ($0129).
# Frames render through the SAME compositor VM (_r2_field_frames / _comp_pieces) the R1/R2 rosters use;
# each base renders its OWN tiles. Labels are provisional/source-derived; no art and no colors invented.
# Round-3 PALETTE is unauthored (no PAL-R3-* decision in palette_decisions.json yet) -> entries are
# provisional and NOT auto-authored; Tighe authors the Genesis colors via the normal profile workflow.

def _field_entry(scene, rnd, subround, base, fam, captured, note, membership="scene",
                 idstat=None, idlabel=None, maxf=10):
    """One browsable multi-frame field/scripted roster object (shared emitter for the R3 rosters;
    mirrors the R2 r2_field_usages entry schema exactly). Returns a list of per-frame usage dicts."""
    frames, total = _r2_field_frames(base, captured)
    obj_id = "object:r3%s.base_0x%04X" % ("scr" if membership == "scripted" else "field", base)
    famlabel = (" (family %d)" % fam) if fam is not None else ""
    name = idlabel or ("%s %s actor * base $%04X%s" % (subround, membership, base, famlabel))
    shown = list(frames[:maxf])
    if captured and not any(f[3] for f in shown):
        cf = next((f for f in frames if f[3]), None)
        if cf is not None:
            shown.append(cf)
    rows = []
    for order, (comp, anim, pcs, is_cap) in enumerate(shown):
        nibs = sorted({p["palette"] for p in pcs})
        xs = [p["x"] for p in pcs]; ys = [p["y"] for p in pcs]
        rows.append({
            "usage_id": "usage:r3%s_0x%04X:c%d_anim0x%02X" % (membership[:3], base, comp, anim),
            "object_id": obj_id, "map_key": obj_id, "frame_category": None,
            "frame_label": ("anim 0x%02X (dynamic capture)" % anim) if is_cap else "anim 0x%02X" % anim,
            "frame_order": order, "player_counts": None, "weapon_counts": None,
            "display_name": name, "sprite_bank": "0x%02X" % nibs[0],
            "sprite_banks": ["0x%X" % n for n in nibs], "multi_bank": len(nibs) > 1,
            "scene_key": scene, "round": rnd, "subround": subround, "base": "0x%04X" % base,
            "compositor": comp, "dynamic_captured_frame": is_cap, "provisional": True,
            "membership": membership, "view": "authoring",
            "human_identity_status": idstat or ("proven" if captured else "scheduled"),
            "human_identity_label": name, "identity_note": note, "mapping_scope": "scene",
            "confidence": ("dynamic-captured + scheduled" if captured else "scheduled (static table 0x4A104)"),
            "pieces": pcs, "n_pieces": len(pcs),
            "bounds": [max(xs) - min(xs) + 16, max(ys) - min(ys) + 16],
            "composite_proven": True, "preview_type": "TRUE ARCADE COMPOSITE (provisional frame)",
            "used_colors": _castle_used_colors(pcs, rnd), "mrd_pairs": [],
            "n_used": len({(p["palette"], v) for p in pcs for v in cell_indices(p["code"]) if v}),
            "frames_total_distinct": total})
    return rows


def _comp2_incomplete(scene, rnd, subround, base, grp):
    """Honest INCOMPLETE node for a compositor-2 special (its program does not statically decode).
    Keyed by subround so the same shared comp2 base in two R3 scenes stays a distinct node."""
    tag = subround.replace("-", "").lower()
    return {
        "usage_id": "usage:r3field_%s_0x%04X:info" % (tag, base),
        "object_id": "object:r3field.%s.base_0x%04X.incomplete" % (tag, base),
        "map_key": "object:r3field.%s.base_0x%04X.incomplete" % (tag, base),
        "frame_category": None, "frame_label": "compositor-2 (not statically decodable)", "frame_order": 0,
        "player_counts": None, "weapon_counts": None,
        "display_name": "%s field actor * base $%04X (compositor-2)" % (subround, base),
        "sprite_bank": "0x00", "sprite_banks": [], "multi_bank": False,
        "scene_key": scene, "round": rnd, "subround": subround, "base": "0x%04X" % base,
        "provisional": True, "incomplete": True, "membership": "scene", "view": "authoring",
        "authorable": False, "hardware_class": "PC090OJ sprite", "human_identity_status": "partial",
        "human_identity_label": "%s compositor-2 actor (graphics pending)" % subround, "mapping_scope": "scene",
        "confidence": "dynamic-captured membership; compositor-2 art not decodable",
        "identity_note": ("DYNAMIC CAPTURE %s actor_2c8 base $%04X comp2 (dynamic_signature_map.json); the "
                          "compositor-2 program does not statically decode to pieces, so no frame is fabricated." % (grp, base)),
        "pieces": [], "n_pieces": 0, "bounds": [16, 16], "composite_proven": False,
        "preview_type": "INCOMPLETE - compositor-2 program not statically decodable (no composite)",
        "used_colors": [], "mrd_pairs": [], "n_used": 0}


_R3_FIELD_USAGES_CACHE = None
def r3_field_usages():
    """R3-S1 OUTDOOR roster: field-schedule actors + scripted enemies (Flying Demon + bats, PROMT-ID-0188)."""
    global _R3_FIELD_USAGES_CACHE
    if _R3_FIELD_USAGES_CACHE is not None:
        return _R3_FIELD_USAGES_CACHE
    SCENE = "PAL-R3-S1-PLANEA-OUTDOOR"
    # (base, family, captured(comp,anim)|None, note) — families from the R3 OUTDOOR schedule band.
    FIELD = [
        (0x004B, 0, None, "family 0 base $004B; field schedule 0x4A104 (R3 band, blocks 22/26). Representative "
                          "frames via the compositor VM - provisional."),
        (0x00D0, 1, None, "family 1 base $00D0; field schedule 0x4A104 (R3 band, blocks 22/25/27). Representative "
                          "frames - provisional."),
        (0x02E8, 3, (0, 0x00), "family 3 base $02E8; DYNAMIC CAPTURE round3_phase1 actor_2c8 comp0 (also aux_748); "
                               "field schedule 0x4A104 (R3 band, blocks 23/24/27/29)."),
        (0x0420, 4, (0, 0x00), "family 4 base $0420; DYNAMIC CAPTURE round3_phase1 actor_2c8 comp0; field schedule "
                               "0x4A104 (R3 band, blocks 23-25)."),
        (0x03B3, 6, None, "family 6 base $03B3 - FIRST scheduled in Round 3; field schedule 0x4A104 (R3 band, "
                          "blocks 24/25/28). Representative frames - provisional."),
        (0x0241, 8, None, "family 8 base $0241 (rope-climber family base); field schedule 0x4A104 (R3 band, blocks "
                          "27/29). Representative frames - provisional."),
        (0x0400, 11, None, "family 11 base $0400; field schedule 0x4A104 (R3 band, blocks 24-28). Captured in R2 "
                           "(round2_phase1) - R3 membership is schedule-anchored; representative frames."),
        (0x019D, None, (0, 0x00), "aux actor base $019D; DYNAMIC CAPTURE round3_phase1 actor_748 comp0 (the "
                                  "specialized-death/aux slot, 0x42ABC type<8)."),
    ]
    out = []
    for base, fam, cap, note in FIELD:
        out += _field_entry(SCENE, 3, "R3-S1", base, fam, cap, note, membership="scene")
    out.append(_comp2_incomplete(SCENE, 3, "R3-S1", 0x0A73, "round3_phase1"))
    # Scripted enemies (PROMT-ID-0188): distinct creation class (dispatcher 0x450D8 -> R3 wrapper 0x4AE62).
    SCRIPTED = [
        (0x0129, "Flying Demon (scripted) - base $0129",
         "SCRIPTED ENEMY (PROMT-ID-0188): Flying Demon base $0129 has 3 statically-closed scripted creation "
         "routes in Round 3 (flying_demon_scripted_routes[] R3 rows: gates 0x4ABDA/0x4ACDA/0x4ADAA via "
         "0x45342). Behavior PROVEN (airborne engine 0x473B8, death 0x42ABC 9D-A0). The $0129 sprites are a "
         "SHARED graphics resource also used by the Round-2 boss wings - a shared resource, NOT the same "
         "semantic object. Identity/palette are owned elsewhere and unchanged."),
        (0x03F6, "Large Bat (scripted) - base $03F6",
         "SCRIPTED ENEMY (PROMT-ID-0188): Large Bat base $03F6, created by the scripted bat group 0x45B18 "
         "(make_bat -> 0x4543E -> activate 0x45CFC), airborne AI 0x473B8; behavior PROVEN."),
        (0x0268, "Small Bat (scripted) - base $0268",
         "SCRIPTED ENEMY (PROMT-ID-0188): Small Bat base $0268, scripted bat group 0x45B18; behavior PROVEN."),
    ]
    for base, label, note in SCRIPTED:
        out += _field_entry(SCENE, 3, "R3-S1", base, None, None, note, membership="scripted",
                            idstat="proven", idlabel=label)
    _R3_FIELD_USAGES_CACHE = out
    return out


_R3_CASTLE_USAGES_CACHE = None
def r3_castle_usages():
    """R3-S2 CASTLE roster: family-2 knight + family-5 + captured castle actors."""
    global _R3_CASTLE_USAGES_CACHE
    if _R3_CASTLE_USAGES_CACHE is not None:
        return _R3_CASTLE_USAGES_CACHE
    SCENE = "PAL-R3-S2-PLANEA-CASTLE"
    # NOTE: family-2 base $033E (the Green Sword Knight) is NOT added here - it is already produced for
    # PAL-R3-S2-PLANEA-CASTLE by the round-general green_knight_usages() roster (object
    # object:castle.green_sword_knight.r3), so adding it again would duplicate the shared object. R3-S2
    # only needs the castle actors green_knight_usages does not cover.
    CASTLE = [
        (0x01CB, 5, None, "family 5 base $01CB; field schedule 0x4A104 (R3 castle band, blocks 21/32). "
                          "Representative frames - provisional."),
        (0x0275, None, (0, 0x00), "aux/effect base $0275; DYNAMIC CAPTURE round3_castle actor_2c8 comp0 (the "
                                  "shared bat-death / aux sprite base)."),
    ]
    out = []
    for base, fam, cap, note in CASTLE:
        out += _field_entry(SCENE, 3, "R3-S2", base, fam, cap, note, membership="scene")
    out.append(_comp2_incomplete(SCENE, 3, "R3-S2", 0x0A5A, "round3_castle"))
    out.append(_comp2_incomplete(SCENE, 3, "R3-S2", 0x0A73, "round3_castle"))
    _R3_CASTLE_USAGES_CACHE = out
    return out


_R3_BOSS_USAGES_CACHE = None
def r3_boss_usages():
    """R3-S3 boss roster (mirrors r2_boss_usages). PER-ROUND boss BODY is $082C (proven), NOT $061D (the
    degenerate dynamic_signature_map capture that reports $061D for every round). Wings reuse the shared
    flying-demon sprites ($0129). PALETTE PENDING - the per-round boss fade is not independently proven
    here, so nothing is authorable and no colors are invented (same honesty as the R2 boss)."""
    global _R3_BOSS_USAGES_CACHE
    if _R3_BOSS_USAGES_CACHE is not None:
        return _R3_BOSS_USAGES_CACHE
    SCENE = "PAL-R3-S3-PLANEA-BOSS"
    SPECS = [
        ("object:boss.r3.body", "Round 3 Boss - Body", 0x082C, 0x01, 1, "proven",
         "PROVEN per-round boss body base $082C (R3): trigger 0x45330->0x4449E, table 0x444E0[2]=0x14 -> "
         "loader 0x4543E / table 0x45592 -> base $082C (Andy_per_round_boss_actor_map.md; manifest "
         "per_round_boss_body_map). SUPERSEDES the degenerate dynamic_signature_map.json capture that "
         "reported $061D (the Round-1 body) for every round. Geometry via the shared boss compositor "
         "program rebased to the R3 tile region ($08xx); per-R3-frame capture still PENDING."),
        ("object:boss.r3.wings", "Round 3 Boss - Wings (shared flying-demon sprites $0129)", 0x0129, 0x01, 1, "partial",
         "The R3 boss body is $082C; when its wings deploy they reuse the FLYING-DEMON wing sprites "
         "(base $0129) with a different boss palette - a SHARED graphics resource, not the same semantic "
         "object. The static component-spawn link and the R3 boss palette are UNRESOLVED, so wing colors "
         "are NOT asserted and this is not authorable."),
    ]
    out = []
    for order, (obj, name, base, anim, comp, idstat, note) in enumerate(SPECS):
        pcs = _comp_pieces(base, anim, comp, minp=1)
        if not pcs:
            continue
        xs = [p["x"] for p in pcs]; ys = [p["y"] for p in pcs]
        out.append({
            "usage_id": "usage:boss_r3_%s:anim0x%02X" % (obj.split(".")[-1], anim),
            "object_id": obj, "map_key": obj, "group_label": "Round 3 Boss",
            "frame_category": "Round 3 Boss", "frame_label": name, "frame_order": order,
            "player_counts": None, "weapon_counts": None, "display_name": name,
            "variant_label": "R3-S3 * base $%04X * comp %d * anim $%02X" % (base, comp, anim),
            "sprite_bank": "0x%02X" % (sorted({p["palette"] for p in pcs})[0]),
            "sprite_banks": ["0x%X" % n for n in sorted({p["palette"] for p in pcs})],
            "multi_bank": len({p["palette"] for p in pcs}) > 1,
            "scene_key": SCENE, "round": 3, "subround": "R3-S3", "base": "0x%04X" % base,
            "compositor": comp, "provisional": True, "membership": "scene", "view": "authoring",
            "incomplete": (idstat == "partial"), "authorable": False, "hardware_class": "PC090OJ sprite",
            "human_identity_status": idstat, "human_identity_label": name, "mapping_scope": "scene",
            "confidence": "composite PROVEN (static per-round body map); palette PENDING (R3 boss fade not proven)",
            "palette_status": {"rgb_status": "PENDING - R3 boss palette not independently proven; body base "
                               "$082C is proven but its per-round fade is not verified here. No colors asserted."},
            "identity_note": note, "pieces": pcs, "n_pieces": len(pcs),
            "bounds": [max(xs) - min(xs) + 16, max(ys) - min(ys) + 16], "composite_proven": True,
            "preview_type": "R3 BOSS composite (provisional - palette PENDING)",
            "used_colors": _castle_used_colors(pcs, 3), "mrd_pairs": [], "n_used": 0})
    _R3_BOSS_USAGES_CACHE = out
    return out


# ---- PROVEN TRAP/HAZARD objects (replaces the old disabled "SOURCE SUBSET PENDING" placeholders) --------
# Every trap below is authored against a PROVEN arcade source, not a fabricated code:
#   * Floor Spike + Ceiling/Suspended Spike -> PC090OJ graphics base $09EA (the spike/spear/stalagmite family,
#     Tighe HUMAN IDENTITY, PROMPT-0086). The two are distinct forms of the shared animation program table
#     (geometry selected by marker/band at runtime) that render against DIFFERENT arcade palette lines, so
#     they are separately authorable. Rendered by the SAME compositor VM (0x3D054) the Bestiary/castle browser
#     use; per-piece arcade palette via the proven R5 per-round instance.
#   * Pit Flame + Falling Water -> the arcade LIQUID/FIRE palette-animation system. The scene cycler
#     (0x59882 -> mode 8 at 0x59962 / mode 9 at 0x599B2) drives the per-line palette loader $59AD4, which
#     converts 0RGB source rows into live CRAM. Mode 8 (table $59B1A) is the warm fire/torch cycle; mode 9
#     (table $59B7A) is the 4-line blue/cyan water shimmer (indices 14-15). These are palette-only objects
#     (no sprite pieces) whose authorable colours ARE the decoded ROM animation rows. The dest CRAM line is
#     per-stage (A5+0x118): R1 flame -> line 0x14; R1 water -> lines 0x1A-0x1D. The colour tables themselves
#     are stage-independent, so the authored palette is correct for every round the effect appears in.

# NOTE: fire/water are NOT palette-only objects — their tiles are real PC080SN Layer-A graphics decoded by
# _layera_trap_tiles() below. The mode-8/mode-9 colour tables ($59B1A/$59B7A) are the RUNTIME animation that
# cycles those tiles' colours; authoring maps the static tile bank (0x014 fire / 0x01F water).


# (key, name, base, representative anim, geometry note) for the two PC090OJ spike forms of base $09EA.
_SPIKE_FORMS = [
    ("floor_spike", "Floor Spike", 0x09EA, 0x79,
     "Up-pointing floor-spike / spear column form of the $09EA family (compositor anim 0x79)."),
    ("ceiling_spike", "Ceiling Spike / Crusher", 0x09EA, 0xD8,
     "Overhead chain + spiked-head form of the $09EA family (compositor anim 0xD8) — the suspended block that "
     "descends on its chain to crush the player (the chained 'trap-door' crusher in the R1-S2 castle)."),
]

# (key, name, bank_hex, period_cols, row_lo, row_hi, anim_mode, note) for the two Layer-A animated-tile
# traps. These are REAL PC080SN background tiles decoded from the scene character ROM (build/regions/
# pc080sn.bin) via the scene corpus — NOT palette-only objects. The palette ANIMATION (mode 8/9, loader
# $59AD4) cycles the colours of these fixed tiles; the tile pixels are authored graphics.
_LAYERA_TRAPS = [
    ("pit_flame", "Pit Flame", "0x014", 4, 28, 31, 8,
     "PC080SN Layer-A animated FIRE block: tiles $093A-$0949 (a 4x4 unit) at screen rows 28-31, palette bank "
     "0x014 (warm orange->yellow->white). The TILES are fixed background graphics; the flicker is the mode-8 "
     "palette cycle (cycler 0x59962 -> loader $59AD4, colour table $59B1A) on CRAM line 0x14. NOT a sprite "
     "(the separate PC090OJ base $0224 pit-flame actor is an R2/R4 marker-chain actor, retired in R1-S2)."),
    ("water_pit", "Water Pit", "0x01F", 12, 52, 63, 9,
     "PC080SN Layer-A WATER PIT (the standing-water pool in the floor): bank 0x01F teal/cyan tiles "
     "(pool surface $24BB-$24C2 + the submerged channel $24C3-$24CA) at rows 52-63 of record 20. The TILES are "
     "fixed background graphics. This is the POOL, NOT the falling-water streams: the falling water is a "
     "PC090OJ sprite animated by the mode-9 palette cycle on CRAM lines 0x1A-0x1D (table $59AA4 stage 1); its "
     "sprite base is source-pending and is NOT authored here. Decoded from the character ROM."),
]


def _layera_trap_tiles(scene, bank_hex, period, row_lo, row_hi):
    """Decode ONE repetition unit of a Layer-A animated-hazard tile block from the scene's PC080SN corpus.

    Faithful to the arcade tilemap: each tile is placed from its coordinate_samples (col,row), not a guessed
    order. gx = col % period (the block repeats every `period` cols across the screen), gy = row - row_lo.
    Returns (tiles, bank_palette16, used_colors, bounds_px). tiles: [{code,gx,gy,fx,fy}] (8px grid)."""
    d = _scene_corpus_dir(scene)
    uses = loadj(os.path.join(d, "plane_a_uses.json"), []) if d else []
    bankj = loadj(os.path.join(d, "plane_palette_banks.json"), {"banks": {}}) if d else {"banks": {}}
    pal = [list(c) for c in bankj.get("banks", {}).get(bank_hex, {}).get("arcade_rgb8", [[0, 0, 0]] * 16)]
    cells = {}                                             # (gx,gy) -> (tile_code, flip)
    for u in uses:
        if u.get("palette_bank_hex") != bank_hex:
            continue
        for (col, row) in u.get("coordinate_samples", []):
            if row_lo <= row <= row_hi:
                cells.setdefault((col % period, row - row_lo), (u["tile_code"], u.get("flip", 0)))
    tiles = [{"code": code, "gx": gx, "gy": gy, "fx": bool(flip & 1), "fy": bool(flip & 2)}
             for (gx, gy), (code, flip) in sorted(cells.items())]
    counts = {}
    for t in tiles:
        for v in tile_indices8(t["code"]):
            if v:
                counts[v] = counts.get(v, 0) + 1
    used_colors = []
    for si in sorted(counts):
        rgb = pal[si] if si < len(pal) else [0, 0, 0]
        disp, cram, _ = gen_quant(rgb)
        used_colors.append({"src_index": si, "arcade_rgb8": rgb, "hex": "#%02X%02X%02X" % tuple(rgb),
                            "pixel_count": counts[si], "genesis_rgb8": disp, "genesis_cram": cram})
    gxmax = max((t["gx"] for t in tiles), default=0)
    gymax = max((t["gy"] for t in tiles), default=0)
    return tiles, pal, used_colors, [(gxmax + 1) * 8, (gymax + 1) * 8]


_R1ENV_USAGES_CACHE = None


def r1s2_environmental_usages():
    """PROMT-ID-0343: R1-S2 falling water (base $01FC, record 20, 23 poses) and suspended spike plate (base $0235,
    record 21, seed + 32 extend/retract steps) from Cody's census (read-only, r1s2_environmental_actors).

    Every piece keeps its own census palette (bank + 16 RGB from the original ROM source address), so the arcade
    preview is exact.  The plate's cap (bank $43) and body (bank $4C) read DIFFERENT colours at shared pens 1/2/12,
    so one raw-pen mapping cannot reproduce both: they are two palette components (two map keys) of the ONE
    plate identity (marker.0x0235); each component usage carries the whole assembled frame, its own pens only.
    Authorable through the established family mapping (game root or R1-S2 stage-local); NOT consumed by any
    native producer (gen_reindexed_pc090oj reads only the generator-consumed root keys)."""
    global _R1ENV_USAGES_CACHE
    if _R1ENV_USAGES_CACHE is not None:
        return _R1ENV_USAGES_CACHE
    try:
        fams = _r1env.frames()
    except (_r1env.CensusError, KeyError, ValueError) as e:
        print("[0343] R1-S2 environmental actors unavailable: %s" % e)
        _R1ENV_USAGES_CACHE = []
        return _R1ENV_USAGES_CACHE
    specs = [("water", "stream", _r1env.WATER_KEY, "Falling water · $01FC (R1-S2 record 20)", "stream · bank $4F", None),
             ("plate", "cap", _r1env.PLATE_CAP_KEY, "Suspended spike plate · $0235 — cap (bank $43)", "cap · bank $43", 0x43),
             ("plate", "body", _r1env.PLATE_BODY_KEY, "Suspended spike plate · $0235 — plate body (bank $4C)", "plate body · bank $4C", 0x4C)]
    out = []
    for fam, comp, key, name, vlabel, only_bank in specs:
        spec = _r1env.FAMILIES[fam]
        for order, fr in enumerate(fams[fam]):
            cs = fr["components"]
            ox = min(c["x"] for c in cs); oy = min(c["y"] for c in cs)
            pcs, agg = [], {}
            for c in cs:
                own = only_bank is None or c["bank"] == only_bank
                ck = key if only_bank is None else (_r1env.PLATE_CAP_KEY if c["bank"] == 0x43 else _r1env.PLATE_BODY_KEY)
                pcs.append({"code": c["code"], "x": c["x"] - ox, "y": c["y"] - oy, "fx": c["fx"], "fy": c["fy"],
                            "palette": c["nibble"], "bank": c["bank"], "census_pal": c["rgb"], "own": own,
                            "comp_key": ck})
                if own:
                    for v in cell_indices(c["code"]):
                        if v:
                            a = agg.setdefault(v, [0, c["rgb"][v], c["bank"]])
                            a[0] += 1
            banks = sorted({c["bank"] for c in cs})
            own_bank = only_bank or banks[0]
            used = []
            for v, (cnt, rgb, bk) in sorted(agg.items()):
                disp, cram, _ = gen_quant(list(rgb))
                used.append({"src_index": v, "arcade_index": v, "palette": "0x%02X" % bk, "arcade_rgb8": list(rgb),
                             "hex": "#%02X%02X%02X" % tuple(rgb), "pixel_count": cnt, "genesis_rgb8": disp, "genesis_cram": cram})
            xs = [p["x"] for p in pcs]; ys = [p["y"] for p in pcs]
            src = cs[0]["palette_source"] if only_bank is None else next(c["palette_source"] for c in cs if c["bank"] == only_bank)
            out.append({
                "usage_id": "usage:env_%s_r1s2:%s:f%02d" % ("falling_water" if fam == "water" else "spike_plate_0235", comp, order),
                "object_id": key, "map_key": key, "group_label": "R1-S2 environmental actors",
                "frame_category": "frames", "frame_label": fr["label"], "frame_order": order,
                "player_counts": None, "weapon_counts": None, "display_name": name, "variant_label": vlabel,
                "sprite_bank": "0x%02X" % own_bank, "sprite_banks": ["0x%02X" % b for b in banks], "multi_bank": len(banks) > 1,
                "scene_key": _r1env.SCENE, "round": 1, "subround": _r1env.SUBROUND, "base": "0x%04X" % spec["base"],
                "compositor": 0, "provisional": False, "membership": "scene", "view": "authoring", "authorable": True,
                "hardware_class": "PC090OJ sprite", "human_identity_status": "source", "human_identity_label": name,
                "mapping_scope": "scene", "env0343": {"family": fam, "component": comp, "census_frame": fr["frame"],
                                                      "selectors": fr["selectors"], "census_status": fr["status"]},
                "confidence": "source-qualified graphics, states and palette from Cody's census (0336, original ROM); "
                              "appearance CONDITIONAL in R1-S2 (record %d)" % spec["record"],
                "palette_status": {"rgb_status": "ARCADE SOURCE — bank $%02X from ROM %s (census)" % (own_bank, "$%06X" % src)},
                "native_producer": "authorable mapping only — NOT consumed by any native producer (no native R1-S2 "
                                   "$%04X producer; gen_reindexed_pc090oj reads only the generator-consumed root keys)" % spec["base"],
                "identity_note": "%s. %s" % (spec["name"], "; ".join(fr["status"])),
                "pieces": pcs, "n_pieces": len(pcs), "bounds": [max(xs) - min(xs) + 16, max(ys) - min(ys) + 16],
                "composite_proven": True, "preview_type": "TRUE ARCADE COMPOSITE (census pieces + per-piece arcade palette)",
                "env_components": _env_components(pcs, {_r1env.PLATE_CAP_KEY: "cap · bank $43",
                                                        _r1env.PLATE_BODY_KEY: "plate body · bank $4C",
                                                        _r1env.WATER_KEY: "stream · bank $4F"}),
                "used_colors": used, "mrd_pairs": [], "n_used": len(used)})
    _R1ENV_USAGES_CACHE = out
    return out


def _env_components(pcs, labels):
    """PROMT-ID-0345: per-component summary of one census frame (every palette component, own or sibling):
    {key, label, bank, pens[], natural{pen: genesis_rgb8}} — lets the Genesis preview apply EVERY authored
    component mapping together and name the components that are still unmapped."""
    comps = {}
    for pc in pcs:
        c = comps.setdefault(pc["comp_key"], {"key": pc["comp_key"], "label": labels.get(pc["comp_key"], pc["comp_key"]),
                                              "bank": "0x%02X" % pc["bank"], "pens": set(), "rgb": pc["census_pal"]})
        c["pens"].update(v for v in cell_indices(pc["code"]) if v)
    out = []
    for c in comps.values():
        pens = sorted(c.pop("pens"))
        rgb = c.pop("rgb")
        c["pens"] = pens
        c["natural"] = {str(v): gen_quant(list(rgb[v]))[0] for v in pens}
        out.append(c)
    return sorted(out, key=lambda c: c["key"])


_CENSUS_ENV_CACHE = None


def _scene_for_subround(sr):
    smap = loadj(os.path.join(ROOT, "specs/palette_subround_map.json"), {"subrounds": []})
    for e in smap.get("subrounds", []):
        if e.get("key") == sr:
            for env in e.get("environments", []):
                if env.get("family") == "PLANEA":
                    return env["scene_key"]
    return None


def census_environmental_usages():
    """PROMT-ID-0345: the remaining recovered environmental actors from Cody's census (read-only), through the
    SAME mechanism as 0343: census pieces with their own arcade palette (exact arcade composite), one mapping
    key per (identity, palette component), every census section a variant with its own frames.
      * the R1 cave block's R1-S1 frames COMPLETE the existing family (object:hazard.cave_block /
        usage:cave_block:bank0x3C) instead of creating a second rock-block identity;
      * source-qualified sections are ordinary authoring rows (CONDITIONAL in that stage);
      * PROVISIONAL sections (census placement needs requalification) are listed under All sprites only
        (view 'research'), labelled PROVISIONAL, and stay fully authorable — never promoted.
    No native producer consumes the new keys (gen_reindexed_pc090oj reads only generator-consumed root keys;
    usage:cave_block:bank0x3C was already consumed and its mapping is untouched)."""
    global _CENSUS_ENV_CACHE
    if _CENSUS_ENV_CACHE is not None:
        return _CENSUS_ENV_CACHE
    try:
        fams = _r1env.census_families()
    except (_r1env.CensusError, KeyError, ValueError) as e:
        print("[0345] census environmental actors unavailable: %s" % e)
        _CENSUS_ENV_CACHE = []
        return _CENSUS_ENV_CACHE
    out = []
    for fam, f in fams.items():
        for g in f["groups"]:
            gname = g.get("name") or f["name"]
            for sd in g["sections_data"]:
                sec = sd["section"]
                rnd = int(sec[1])
                var = sd.get("variant")      # PROMT-ID-0346: several variants of one stage (R3-S2 spear caps)
                secv = sec + ("." + var if var else "")
                oid = g.get("object_id") or "%s@%s" % (g["map_key"], secv)
                for order, fr in enumerate(sd["frames"]):
                    cs = fr["components"]
                    banks = sorted({c["bank"] for c in cs})
                    # split per bank only when the banks genuinely differ in colour (same rule as the 0343 plate)
                    split = len({tuple(map(tuple, c["rgb"])) for c in cs}) > 1
                    keyof = (lambda b: "%s.bank0x%02X" % (g["map_key"], b)) if split else (lambda b: g["map_key"])
                    if g.get("bank_keys"):   # PROMT-ID-0355: explicit existing per-component keys (0343 plate cap/body)
                        split = True
                        keyof = (lambda bk: (lambda b: bk[b]))(g["bank_keys"])
                    labels = {keyof(b): (f.get("bank_labels") or {}).get(b, "bank $%02X" % b) for b in banks}
                    for own_bank in (banks if split else [banks[0]]):
                        own_key = keyof(own_bank)
                        # PROMT-ID-0346: a genuinely multi-bank family gets one variant per palette component
                        # (same pattern as the 0343 plate cap/body), so each component has its own frame list
                        oidc = ("%s@%s" % (own_key, secv)) if (split and not g.get("object_id")) else oid
                        ox = min(c["x"] for c in cs); oy = min(c["y"] for c in cs)
                        pcs, agg = [], {}
                        for c in cs:
                            own = keyof(c["bank"]) == own_key
                            pcs.append({"code": c["code"], "x": c["x"] - ox, "y": c["y"] - oy, "fx": c["fx"], "fy": c["fy"],
                                        "palette": c["nibble"], "bank": c["bank"], "census_pal": c["rgb"], "own": own,
                                        "comp_key": keyof(c["bank"])})
                            if "rec" in c:   # PROMT-ID-0346: SAT order (first entry = highest PC090OJ priority)
                                pcs[-1]["rec"] = c["rec"]
                            if own:
                                for v in cell_indices(c["code"]):
                                    if v:
                                        a = agg.setdefault(v, [0, c["rgb"][v], c["bank"]])
                                        a[0] += 1
                        used = []
                        for v, (cnt, rgb, bk) in sorted(agg.items()):
                            disp, cram, _ = gen_quant(list(rgb))
                            used.append({"src_index": v, "arcade_index": v, "palette": "0x%02X" % bk, "arcade_rgb8": list(rgb),
                                         "hex": "#%02X%02X%02X" % tuple(rgb), "pixel_count": cnt, "genesis_rgb8": disp,
                                         "genesis_cram": cram})
                        xs = [p["x"] for p in pcs]; ys = [p["y"] for p in pcs]
                        src = next(c["palette_source"] for c in cs if keyof(c["bank"]) == own_key)
                        vlabel = (sec + (" · records %s" % "/".join(map(str, sd["records"])) if var else "")
                                  + (" · PROVISIONAL" if sd["provisional"] else "") + (" · " + labels[own_key] if split else ""))
                        out.append({
                            # PROMT-ID-0355: groups that share a section (the three pickups) need their own id
                            "usage_id": "usage:env0345_%s:%s:%s:f%02d" % (fam, secv, own_key.rsplit(".", 1)[-1] if (split or g.get("frame_filter")) else "all", order),
                            "object_id": oidc, "map_key": own_key, "group_label": "Census environmental actors",
                            "frame_category": "frames", "frame_label": fr["label"], "frame_order": 1000 + order,
                            "player_counts": None, "weapon_counts": None,
                            "display_name": "%s (%s%s)" % (gname, sec, ", provisional" if sd["provisional"] else ""),
                            "variant_label": vlabel,
                            "sprite_bank": "0x%02X" % own_bank, "sprite_banks": ["0x%02X" % b for b in banks],
                            "multi_bank": len(banks) > 1, "scene_key": _scene_for_subround(sec), "round": rnd,
                            "subround": sec, "base": "0x%04X" % f["base"], "compositor": 0, "provisional": sd["provisional"],
                            # PROMT-ID-0355: a provisional placement is still an authorable row of ITS stage
                            # (listed under "Unconfirmed in <stage>", never as confirmed) — not research-only
                            "membership": "scene", "view": "authoring",
                            "authorable": True, "hardware_class": "PC090OJ sprite", "human_identity_status": "source",
                            "human_identity_label": gname, "mapping_scope": "scene",
                            "env0345": {"family": fam, "name": gname, "map_key": g["map_key"], "stable_id": g["stable_id"],
                                        "existing_entry": bool(g.get("existing")), "section": sec, "variant": var,
                                        "appearance_status": sd["status"], "provisional": sd["provisional"],
                                        "appearance_label": sd["label"], "records": sd["records"], "guards": sd["guards"],
                                        "census_actor": f["census_actor"], "census_name": f["census_name"],
                                        "census_frame": fr["frame"], "selectors": fr["selectors"], "census_status": fr["status"]},
                            "confidence": "graphics, frames and palette from Cody's census (original ROM); appearance in %s: %s"
                                          % (sec, sd["label"]),
                            "palette_status": {"rgb_status": "ARCADE SOURCE — bank $%02X from ROM $%06X (census)" % (own_bank, src)},
                            "native_producer": f.get("native_note") or ("authorable mapping — this existing key is consumed by the native generator; the census "
                                                "frames only add previews" if g.get("existing") else
                                                "authorable mapping only — NOT consumed by any native producer (no native $%04X producer)"
                                                % f["base"]),
                            "identity_note": "%s. %s" % (gname, "; ".join(fr["status"])),
                            "pieces": pcs, "n_pieces": len(pcs), "bounds": [max(xs) - min(xs) + 16, max(ys) - min(ys) + 16],
                            "composite_proven": True,
                            "preview_type": "TRUE ARCADE COMPOSITE (census pieces + per-piece arcade palette)",
                            "env_components": _env_components(pcs, labels),
                            "used_colors": used, "mrd_pairs": [], "n_used": len(used)})
    _CENSUS_ENV_CACHE = out
    return out


# ===== PROMT-ID-0357: canonical field / scripted actor families from Cody's census (read-only) =================
# The R2/R3 scene rosters above render each piece with the compositor program's EMBEDDED attribute nibble
# (r2field/r3field anim $6E for base $004B -> nibble 8 -> the round's bank $38 colours) and enumerate compositors
# 0 AND 1 over anim $00-$7F.  A field actor is displayed with its template's palette OVERRIDE nibble instead
# (census palette_override_nibbles: family 0 -> 6 -> bank $36, ROM row $04FEA2 in R1-R3), in its own mode.  The
# census decodes every published selector with that effective bank.  One canonical object per identity: its frames
# are the census frames of every section, merged where the artwork AND the effective palette (bank + ROM source)
# are identical; a section group whose palette source differs (e.g. R4-R6 $04FEC2) is a genuine palette variant.
# Mapping keys are the existing canonical keys (generator-consumed legacy keys where they exist).
CENSUS_ACTOR_FAMILIES = [
    # (census actor, stable id, object id, map key, display name)
    ("field-00", "enemy.field.family0", "object:enemy.lizardman", "usage:lizardman:bank0x36", "Lizardman"),
    ("field-01", "enemy.field.family1", "object:enemy.chimera", "usage:chimera:bank0x34", "Chimera"),
    ("field-03", "enemy.field.family3", "object:enemy.four_armed_insect", "usage:four_armed_insect:bank0x3A", "Four-Armed Insect"),
    ("field-08", "enemy.field.family8", "object:enemy.valkyrie", "usage:valkyrie:bank0x32", "Valkyrie"),
    ("field-04", "enemy.field.family4", "object:enemy.field.family4", "object:enemy.field.family4", "Horned field family"),
    ("field-0b", "enemy.field.family11", "object:enemy.field.family11", "object:enemy.field.family11", "Serpent field family"),
    ("field-06", "enemy.field.family6", "object:enemy.field.family6", "object:enemy.field.family6", "Skeleton field family"),
    ("field-05", "enemy.field.family5", "object:enemy.field.family5", "object:enemy.field.family5", "Field family 5"),
    ("type-08", "enemy.flying_demon", "object:enemy.flying_demon", "usage:flying_demon:bank0x35", "Flying Demon"),
    ("type-09", "enemy.flying_demon", "object:enemy.flying_demon.type09", "object:enemy.flying_demon.type09", "Flying Demon · type $09 (exterior winged)"),
    ("type-0a", "enemy.large_bat", "object:enemy.large_bat", "usage:large_bat:bank0x3E", "Large Bat"),
    ("type-0b", "enemy.small_bat", "object:enemy.small_bat", "usage:small_bat:bank0x3E", "Small Bat"),
]
_CENSUS_ACTOR_CACHE = None


def _census_frame_label(sels):
    s0 = sels[0]
    sel = s0.get("selector", s0.get("animation"))
    fc = s0.get("facing")
    states = sorted(set(k for x in sels if isinstance(x.get("source"), dict) for k in x["source"]))
    return ("selector $%02X" % sel) + ("" if fc is None else (" · facing %s" % ("right" if fc else "left"))) + \
        ((" · " + "/".join(states)) if states else ""), (sel if sel is not None else 999, fc or 0)


def census_actor_family_usages():
    global _CENSUS_ACTOR_CACHE
    if _CENSUS_ACTOR_CACHE is not None:
        return _CENSUS_ACTOR_CACHE
    try:
        d = _r1env.census()
    except (_r1env.CensusError, KeyError, ValueError) as e:
        print("[0357] census actor families unavailable: %s" % e)
        _CENSUS_ACTOR_CACHE = []
        return _CENSUS_ACTOR_CACHE
    out = []
    for actor, sid, oid, key, name in CENSUS_ACTOR_FAMILIES:
        act = d["actors"].get(actor)
        if not act:
            continue
        # section -> {frame signature: (frame hash, selectors, components)}; palette signature per section
        by_sec, pal_of = {}, {}
        for h, f in act["frames"].items():
            try:
                cs = _r1env._components(d, h)
            except _r1env.CensusError:
                continue
            sig = tuple(sorted((c["code"], c["x"], c["y"], c["fx"], c["fy"], c["bank"]) for c in cs))
            psig = tuple(sorted({(c["bank"], c["palette_source"]) for c in cs}))
            for sec in f.get("sections") or []:
                by_sec.setdefault(sec, {})[sig] = (h, f["selectors"], cs)
                pal_of.setdefault(sec, set()).update(psig)
        # group sections whose artwork set AND effective palettes are identical
        groups = {}
        for sec in sorted(by_sec):
            gk = (frozenset(by_sec[sec]), tuple(sorted(pal_of[sec])))
            groups.setdefault(gk, []).append(sec)
        ordered = sorted(groups.items(), key=lambda kv: min(kv[1]))
        # the census sections only SEPARATE palette groups; they never narrow the identity's appearance (the census
        # leaves non-R3 scripted applicability open): the primary group owns every subround no other group claims
        others = {sec for _, ss in ordered[1:] for sec in ss}
        all_sr = ["R%d-S%d" % (r, q) for r in range(1, 7) for q in range(1, 4)]
        for gi, ((_, psig), secs) in enumerate(ordered):
            app_secs = None if len(ordered) == 1 else ([x for x in all_sr if x not in others] if gi == 0 else list(secs))
            frames = by_sec[secs[0]]
            primary = gi == 0
            vobj = oid if primary else "%s@pal%s" % (oid, "-".join("%02X.%06X" % p for p in psig))
            # PROMT-ID-0363 follow-up (Tighe): a genuine arcade palette variant (different ROM palette row, e.g.
            # Lizardman R4-R6 $04FEC2) gets its OWN mapping key so it can be mapped independently (any line).
            # Unmapped, production falls back to the family's game-wide mapping (unchanged behaviour).
            vkey = key if primary else "%s@pal%s" % (key, "-".join("%02X.%06X" % p for p in psig))
            plabel = ", ".join("bank $%02X ROM $%06X" % p for p in psig)
            rows = sorted(frames.values(), key=lambda r: _census_frame_label(r[1])[1])
            for order, (h, sels, cs) in enumerate(rows):
                ox = min(c["x"] for c in cs); oy = min(c["y"] for c in cs)
                pcs, agg = [], {}
                for c in cs:
                    pcs.append({"code": c["code"], "x": c["x"] - ox, "y": c["y"] - oy, "fx": c["fx"], "fy": c["fy"],
                                "palette": c["nibble"], "bank": c["bank"], "census_pal": c["rgb"], "own": True, "comp_key": vkey})
                    for v in cell_indices(c["code"]):
                        if v:
                            a = agg.setdefault(v, [0, c["rgb"][v], c["bank"]])
                            a[0] += 1
                used = []
                for v, (cnt, rgb, bk) in sorted(agg.items()):
                    disp, cram, _ = gen_quant(list(rgb))
                    used.append({"src_index": v, "arcade_index": v, "palette": "0x%02X" % bk, "arcade_rgb8": list(rgb),
                                 "hex": "#%02X%02X%02X" % tuple(rgb), "pixel_count": cnt, "genesis_rgb8": disp, "genesis_cram": cram})
                xs = [p["x"] for p in pcs]; ys = [p["y"] for p in pcs]
                banks = sorted({c["bank"] for c in cs})
                lab, _ = _census_frame_label(sels)
                out.append({
                    "usage_id": "usage:census0357_%s:g%d:f%03d" % (actor, gi, order),
                    "object_id": vobj, "map_key": vkey, "variant_of": None if primary else key,
                    "frame_category": "census", "frame_label": lab, "frame_order": 2000 + order,
                    "player_counts": None, "weapon_counts": None, "display_name": name,
                    "variant_label": ("arcade palette %s · %s" % (plabel, "/".join(secs))),
                    "sprite_bank": "0x%02X" % banks[0], "sprite_banks": ["0x%02X" % b for b in banks], "multi_bank": len(banks) > 1,
                    "scene_key": None, "round": None, "subround": None, "base": ("0x%04X" % int(sels[0]["base"])) if sels and sels[0].get("base") is not None else None,
                    "applicable_sections": app_secs, "pal_partition": None if primary else plabel,
                    "variant_name": ("%s (%s)" % (plabel, "/".join(secs))) if len(ordered) > 1 else None,
                    "provisional": False, "membership": "shared", "view": "authoring", "authorable": True,
                    "hardware_class": "PC090OJ sprite", "human_identity_status": "source", "human_identity_label": name,
                    "mapping_scope": "shared", "census0357": {"actor": actor, "frame": h, "sections": secs, "palette": plabel},
                    "confidence": "census frame (original ROM program, effective palette %s; sections %s)" % (plabel, "/".join(secs)),
                    "palette_status": {"rgb_status": "ARCADE SOURCE — %s (census, effective override bank)" % plabel},
                    "identity_note": "%s — census %s, %s" % (name, actor, lab),
                    "pieces": pcs, "n_pieces": len(pcs), "bounds": [max(xs) - min(xs) + 16, max(ys) - min(ys) + 16],
                    "composite_proven": True, "preview_type": "TRUE ARCADE COMPOSITE (census pieces + effective arcade palette)",
                    "used_colors": used, "mrd_pairs": [], "n_used": len(used)})
    _CENSUS_ACTOR_CACHE = out
    return out


def hazard_trap_usages():
    """PROVEN, AUTHORABLE trap/hazard objects (replaces the former disabled PENDING placeholders).

    Two kinds, both proven from the arcade program:
      - PC090OJ spike forms (base $09EA): real compositor-VM composites + per-piece R5 arcade palette.
      - Layer-A animated-tile traps (fire bank 0x014 / water bank 0x01F): REAL PC080SN background tiles
        decoded from the scene character ROM (build/regions/pc080sn.bin via the scene corpus), assembled into
        their arcade tile unit and rendered as a true composite. The palette ANIMATION (mode 8/9, loader
        $59AD4) cycles the colours of those fixed tiles. used_colors key on the real tile nibble index so
        Derive/Recommend/the map table operate exactly as for a sprite object."""
    out = []
    SCENE = "PAL-R1-S2-PLANEA-CASTLE"
    # --- PC090OJ spike forms (base $09EA). R5 is the base's proven materialization round (castle browser). ---
    RND = 5
    for order, (key, name, base, anim, geo) in enumerate(_SPIKE_FORMS):
        pcs = _manifest_vm_pieces(base, anim, 0)
        if not pcs:
            continue
        nibs = sorted({p["palette"] for p in pcs})
        xs = [p["x"] for p in pcs]; ys = [p["y"] for p in pcs]
        obj = "object:hazard.spike.%s" % key
        out.append({
            "usage_id": "usage:hazard_%s:anim0x%02X" % (key, anim), "object_id": obj, "map_key": obj,
            "frame_category": "Hazards / Traps", "frame_label": name, "frame_order": order,
            "player_counts": None, "weapon_counts": None,
            "display_name": "%s (R1-S2 identity UNRESOLVED)" % name,
            "variant_label": "R1-S2 trap visual — hardware/base UNRESOLVED",
            "sprite_bank": "0x%02X" % nibs[0], "sprite_banks": ["0x%X" % n for n in nibs],
            "multi_bank": len(nibs) > 1,
            "scene_key": SCENE, "round": 1, "subround": "R1-S2", "base": None,
            # PALTOOL-005: the R1-S2 floor/ceiling spike rows were promoted to PC090OJ $09EA without a
            # source constructor. $09EA is proven in R5, NOT R1-S2 (round-1 marker chain materializes
            # only the 'M' burst). Return these to UNRESOLVED: the trap visual stays as a Tighe visual
            # observation, but it is NOT authorable until its actual producer/base is source-proven.
            "provisional": True, "authorable": False,
            "membership": "research", "view": "research", "hardware_class": "UNRESOLVED (candidate)",
            "quarantined_legacy_key": True,
            "quarantine_reason": "PALTOOL-005: R1-S2 spike/crusher identity not source-proven; "
                                 "not $09EA in R1-S2. Hardware/base UNRESOLVED.",
            "human_identity_status": "partial",
            "human_identity_label": "%s (Tighe visual; R1-S2 identity UNRESOLVED)" % name,
            "mapping_scope": "research",
            "confidence": "R1-S2 trap IDENTITY UNRESOLVED (PALTOOL-005); visual observation only",
            "identity_note": ("%s %s R1-S2 producer/base UNRESOLVED (NOT $09EA here); $09EA is the "
                              "R5 marker materialization. Returned to unresolved per PROMT-ID-0157." % (name, geo)),
            "pieces": pcs, "n_pieces": len(pcs),
            "bounds": [max(xs) - min(xs) + 16, max(ys) - min(ys) + 16],
            "composite_proven": True, "preview_type": "TRUE ARCADE COMPOSITE",
            "used_colors": _castle_used_colors(pcs, RND), "mrd_pairs": [],
            "n_used": len({(p["palette"], v) for p in pcs for v in cell_indices(p["code"]) if v}),
        })
    # --- Layer-A animated-tile traps (fire / water): REAL PC080SN tiles, assembled + composited -----------
    for order, (key, name, bank_hex, period, row_lo, row_hi, mode, note) in enumerate(_LAYERA_TRAPS):
        tiles, bank_pal, uc, bounds = _layera_trap_tiles(SCENE, bank_hex, period, row_lo, row_hi)
        if not tiles:
            continue
        sidx = [c["src_index"] for c in uc]
        obj = "object:hazard.layera.%s" % key
        out.append({
            "usage_id": "usage:hazard_%s:layera" % key, "object_id": obj, "map_key": obj,
            "frame_category": "Hazards / Traps", "frame_label": name, "frame_order": 10 + order,
            "player_counts": None, "weapon_counts": None,
            "display_name": name, "variant_label": "Layer-A tiles · bank %s · mode-%d palette anim" % (bank_hex, mode),
            "sprite_bank": bank_hex, "sprite_banks": [bank_hex], "multi_bank": False,
            "scene_key": SCENE, "round": 1, "subround": "R1-S2", "base": None,
            "provisional": False, "authorable": True,
            "membership": "scene", "view": "authoring", "hardware_class": "PC080SN plane (Layer A)",
            "human_identity_status": "proven", "human_identity_label": name,
            "mapping_scope": "scene",
            "confidence": "PROVEN Layer-A tile block (pc080sn.bin + scene corpus) animated by palette mode %d" % mode,
            "identity_note": note,
            "plane_tiles": tiles, "bank_palette": bank_pal, "layera_tiles": True,
            "pieces": [], "n_pieces": len(tiles), "bounds": bounds,
            "composite_proven": True, "preview_type": "TRUE ARCADE COMPOSITE (Layer A)",
            "used_colors": uc, "n_used": len(uc),
            "mrd_pairs": [[a, b] for i, a in enumerate(sidx) for b in sidx[i + 1:]],
        })
    return out


def build_usages(banks):
    """One usage per enemy/Rastan: REAL composite pieces (from the accepted trace) + used colors + pixel MRD."""
    BANK = {"LIZARDMAN": 0x36, "FOUR_ARMED_INSECT": 0x3A, "VALKYRIE": 0x32, "CHIMERA": 0x34,
            "FLYING_DEMON": 0x35, "SMALL_BAT": 0x3E, "LARGE_BAT": 0x3E}
    # (key, name, bank, composite pieces, proven)
    defs = []
    defs.append(("lizardman", "Lizardman", 0x36, _rel_pieces(_best_frame("actor_2c8", "004B", "00")), True))
    defs.append(("four_armed_insect", "Four-Armed Insect", 0x3A, _rel_pieces(_best_frame("actor_2c8", "02E8", "03")), True))
    defs.append(("valkyrie", "Valkyrie", 0x32, _rel_pieces(_best_frame("actor_2c8", "0241", "08")), True))
    defs.append(("chimera", "Chimera", 0x34, _rel_pieces(_best_frame("actor_2c8", "00D0", "01")), True))
    defs.append(("small_bat", "Small Bat", 0x3E, _rel_pieces(_best_frame("actor_748", "0268", None, minp=1)), True))
    defs.append(("large_bat", "Large Bat", 0x3E, _rel_pieces(_best_frame("actor_5c8", "03F6", None, minp=3)), True))
    # Flying Demon: two components (body idx0 + wings idx1) from one shared frame
    fd = {}
    for r in _trace_rows():
        if r["block"] == "actor_508" and r["base_code"] == "0129":
            ps = _pieces(r["piece_records"])
            if len(ps) >= 6:
                fd.setdefault(r["frame"], {})[r["actor_index"]] = ps
    shared = {f: d for f, d in fd.items() if "0" in d and "1" in d}
    fd_pieces = []
    if shared:
        frame = max(shared, key=lambda f: len(shared[f]["0"]) + len(shared[f]["1"]))
        fd_pieces = _rel_pieces(shared[frame]["0"] + shared[frame]["1"])
    defs.append(("flying_demon", "Flying Demon (body+wings)", 0x35, fd_pieces, True))
    # Rastan BODY: complete H24 static player inventory (two-half torso 0x5BD40 + legs 0x5C466, all on
    # palette line 3 -> bank 0x33). Consumes generated authoritative H24 data, NOT a hand-written frame
    # list, so mapping the player palette ONCE covers every torso/leg frame that uses it.
    h24_frames, _h24_counts = h24_player_frames()
    _player_meta = {}
    for key, label, pieces, category, order, map_key in h24_frames:
        if pieces:   # H24 pieces are already anchor-relative {code,x,y,fx,fy}
            _player_meta[key] = {"category": category, "order": order, "map_key": map_key,
                                 "frame_label": label.split(" (")[0]}
            defs.append((key, label, 0x33, pieces, True))
    # Equipped weapons (SWORD/AXE/HAMMER/FIRE SWORD) as first-class authorable overlay objects.
    weap_frames, _weap_counts = h24_weapon_frames()
    for key, label, pieces, category, order, map_key in weap_frames:
        if pieces:
            _player_meta[key] = {"category": category, "order": order, "map_key": map_key,
                                 "frame_label": label, "object_id": map_key, "counts": _weap_counts}
            defs.append((key, label, 0x33, pieces, True))
    # Complete enemy corpora: one complete-coverage usage per enemy (full census cell set / effective
    # bank) so authoring the enemy once covers its ENTIRE animation vocabulary, not just a representative
    # frame. Shares the enemy's object_id, so it collapses into the same palette domain as the
    # representative composite. Marked a cell-sheet (not a shaped composite).
    enemy_full, _enemy_counts = enemy_complete_usages()
    for key, label, pieces, ebank, obj_id in enemy_full:
        if pieces:
            ename = obj_id.split(".")[-1]
            # share the SAME map_key as the existing representative usage (usage:<name>:bank0x<bank>)
            # so the enemy's already-authored Test.json mapping applies to the complete corpus too.
            _player_meta[key] = {"category": "complete", "order": 900,
                                 "map_key": "usage:%s:bank0x%02X" % (ename, ebank),
                                 "frame_label": label, "object_id": obj_id, "counts": _enemy_counts,
                                 "cellsheet": True}
            defs.append((key, label, ebank, pieces, False))

    # Decompilation-proven non-enemy objects, rendered via the SAME compositor VM the Bestiary uses (manifest
    # render specs), so identity is static/decompiled — never trace-derived. Local banks copy so injecting the
    # arcade source palettes never mutates the caller's dict.
    banks = dict(banks)
    # (a) Destroyable cave-entrance block (H17, hazard). Reuses the EXISTING authored Test mapping
    #     usage:cave_block:bank0x3C (control 0xC -> line 0xC -> bank 0x3C; arcade R1 pool-35 palette).
    banks.setdefault(0x3C, _arcade_round_palette(1, 12))
    cave_pieces = _manifest_vm_pieces(0x0179, 0x70, 0)
    if cave_pieces:
        _player_meta["cave_block"] = {"category": "hazard", "order": 950,
                                      "map_key": "usage:cave_block:bank0x3C",
                                      "frame_label": "Cave Entrance Block",
                                      "object_id": "object:hazard.cave_block"}
        defs.append(("cave_block", "Cave Entrance Block", 0x3C, cave_pieces, True))
    # (b) Burst / impact effect (H16, base 0x0275): three proven forms 0x9E/0x9F/0xA0 that SHARE one palette
    #     identity (compositor control nibble 0 -> arcade R1 line 0 -> bank 0x30). No Test.json mapping exists
    #     -> naturally shown UNAUTHORED; this task never authors/saves it.
    banks[0x30] = _arcade_round_palette(1, 0)
    for aid, lbl in ((0x9E, "0x9E (8 pieces)"), (0x9F, "0x9F (9 pieces)"), (0xA0, "0xA0 (10 pieces)")):
        bp = _manifest_vm_pieces(0x0275, aid, 0)
        if bp:
            k = "burst_%02x" % aid
            _player_meta[k] = {"category": "effect", "order": 960 + aid,
                               "map_key": "usage:burst:bank0x30",
                               "frame_label": "Burst / Impact %s" % lbl,
                               "object_id": "object:effect.burst"}
            defs.append((k, "Burst / Impact Effect frame %s" % lbl, 0x30, bp, True))
    # (c) GAMEPLAY HUD + ATTRACT GAME OVER PC090OJ sprite families (Cody provenance
    #     docs/design/Cody_gameover_1up_palette_provenance.md). All three share effective bank 0x30
    #     with the burst effect (round-1 nibble-0 pool entry 11 -> arcade palette 0x4FE62), but they are
    #     DIFFERENT semantic graphic/pattern families and must be independently authorable. They are keyed
    #     by their own object_id (NOT usage:...:bank0x30), so the bank-keyed palette-line LUT generator
    #     (gen_pc090oj_palsel_lut.py, regex :bank0xNN) does not collapse them into usage:burst:bank0x30;
    #     their per-object index_map is the color-ownership route (gen_reindexed_pc090oj.py, keyed by uid).
    #     Raw PC090OJ pattern codes laid out as a left-to-right row for authoring preview.
    def _raw_row(codes):
        return [{"code": c, "x": i * 16, "y": 0, "fx": 0, "fy": 0} for i, c in enumerate(codes)]
    banks[0x30] = _arcade_round_palette(1, 0)
    _hud_gameover = [
        ("attract_game_over", "Attract GAME OVER (large flashing)",
         [0x37, 0x38, 0x3F, 0x40, 0x41, 0x42, 0x43, 0x44],
         "object:attract.game_over", "attract", 980),
        ("hud_p1_label", "Gameplay P1 / 1UP label",
         [0x39, 0x46, 0x48],
         "object:hud.p1_label", "hud", 981),
        ("hud_score_digits", "Gameplay SCORE digits",
         [0x2A, 0x2B, 0x2C, 0x2D, 0x2E, 0x2F, 0x30, 0x31, 0x32, 0x33],
         "object:hud.score_digits", "hud", 982),
    ]
    for key, label, codes, obj_id, cat, order in _hud_gameover:
        pieces = _raw_row(codes)
        _player_meta[key] = {"category": cat, "order": order, "map_key": obj_id,
                             "frame_label": label, "object_id": obj_id}
        defs.append((key, label, 0x30, pieces, True))
    # (d) DEATH / EFFECT families (H25 taxonomy; rastan_actor_behavior.c + raw/00040ccc + raw/00042abc;
    #     palette nibbles from the compositor VM control byte, H15 rule). Effective bank = 0x30 | control.
    #     - bat_death: base 0x0275 anim 0xA8 (0x42ABC A8 branch) = ONE frame, Small(0x0268)+Large(0x03F6)
    #       bats share it; distinct pattern cell from the burst 0x9D-0xA0; shares burst palette (bank 0x30).
    #     - specialized_death_019d: base 0x019D (0x42ABC type<8), bank 0x34; reachable (actor 0x019D
    #       rec_type 0/3). specialized_death_09dc: base 0x09DC (0x42ABC type5, +0x3D bit7), bank 0x33.
    #   GAMEPLAY REWARDS are NOT here any more: the false three-bank model (kinds 1-4 -> 0x30, 5-13 -> 0x31,
    #   14-17 -> 0x37) is DISPROVEN (Cody PROMPT-ID-0090). All 17 reward kinds are one family-12 base $0A5A
    #   actor under compositor 2; embedded palette line = 0 (kinds 1-13) / 3 (kinds 14-17); modeled below as
    #   one parent object + 17 individual children (gameplay_reward_usages).
    banks.setdefault(0x31, _arcade_round_palette(1, 1))
    banks.setdefault(0x33, _arcade_round_palette(1, 3))
    banks.setdefault(0x34, _arcade_round_palette(1, 4))
    banks.setdefault(0x37, _arcade_round_palette(1, 7))
    _death_families = [
        ("bat_death", "Bat death (one-frame, Small+Large)", 0x0275, 0xA8, 0x30, "object:effect.bat_death", "death", 990),
        ("specialized_death_019d", "Specialized enemy death (base 0x019D, rec_type<8)", 0x019D, 0x2A, 0x34,
         "object:effect.specialized_death_019d", "death", 994),
        ("specialized_death_09dc", "Specialized enemy death (base 0x09DC, type5)", 0x09DC, 0xC2, 0x33,
         "object:effect.specialized_death_09dc", "death", 995),
    ]
    for key, label, base, anim, bank, obj_id, cat, order in _death_families:
        pieces = _manifest_vm_pieces(base, anim, 0)
        if pieces:
            _player_meta[key] = {"category": cat, "order": order, "map_key": obj_id,
                                 "frame_label": label, "object_id": obj_id}
            defs.append((key, label, bank, pieces, True))

    usages = list(green_knight_usages())  # PROMPT-ID-0069: Green Sword Knight, all castle sections (cached)
    usages += list(r1s2_castle_usages())  # PROMPT-ID-0029: scene-tagged R1-S2 castle actors (cached)
    usages += list(rope_climber_usages())        # PROMPT-ID-0091: family-8 base $0241 rope climber (split)
    usages += list(gameplay_reward_usages())     # PROMPT-ID-0091: 17 reward children (comp 2; lines 0/3)
    usages += list(r1_boss_usages())             # PROMPT-ID-0091: R1-S3 boss body + type-15 aux + death
    usages += list(r2_field_usages())            # Round 2: R2-S1 OUTDOOR field roster (dynamic capture + schedule)
    usages += list(r2_boss_usages())             # Round 2: R2-S3 boss body + aux (dynamic capture; palette PENDING)
    usages += list(r3_field_usages())            # Round 3: R3-S1 OUTDOOR field + scripted enemies (PROMT-ID-0190)
    usages += list(r3_castle_usages())           # Round 3: R3-S2 CASTLE roster (knight/family-5 + captured)
    usages += list(r3_boss_usages())             # Round 3: R3-S3 boss body $082C + shared wings (palette PENDING)
    usages += list(hazard_trap_usages())         # PROVEN authorable traps: $09EA spikes + fire/water palette anim
    usages += list(r1s2_environmental_usages())  # PROMT-ID-0343: R1-S2 falling water $01FC + spike plate $0235 (census)
    for key, name, bank, pieces, proven in defs:
        pal = banks.get(bank)
        if not pal or not pieces:
            continue
        used = {}
        for p in pieces:
            for v in cell_indices(p["code"]):
                if v:
                    used[v] = used.get(v, 0) + 1
        used_colors = []
        for idx in sorted(used):
            rgb = pal[idx] if idx < len(pal) else [0, 0, 0]
            disp, cram, _ = gen_quant(rgb)
            used_colors.append({"src_index": idx, "arcade_rgb8": rgb, "hex": "#%02X%02X%02X" % tuple(rgb),
                                "pixel_count": used[idx], "genesis_rgb8": disp, "genesis_cram": cram})
        idxs = [u["src_index"] for u in used_colors]
        mrd_pairs = [[a, b] for i, a in enumerate(idxs) for b in idxs[i + 1:]]
        xs = [p["x"] for p in pieces]; ys = [p["y"] for p in pieces]
        bounds = [max(xs) - min(xs) + 16, max(ys) - min(ys) + 16]
        meta = _player_meta.get(key)
        # All frames of one object share ONE palette-mapping key (map_key) so a single mapping covers
        # every frame; enemies key by their own usage_id.
        map_key = meta["map_key"] if meta else ("usage:%s:bank0x%02X" % (key, bank))
        if meta and meta.get("object_id"):
            obj_id = meta["object_id"]                       # weapon objects
        elif key.startswith("rastan"):
            obj_id = "object:player.rastan"
        else:
            obj_id = "object:enemy.%s" % key
        usages.append({"usage_id": "usage:%s:bank0x%02X" % (key, bank),
                       "object_id": obj_id,
                       "map_key": map_key,
                       "frame_category": (meta["category"] if meta else None),
                       "frame_label": (meta["frame_label"] if meta else name),
                       "frame_order": (meta["order"] if meta else 0),
                       "player_counts": (_h24_counts if key.startswith("rastan") else None),
                       "weapon_counts": (meta.get("counts") if meta and meta.get("object_id") else None),
                       "display_name": name, "sprite_bank": "0x%02X" % bank,
                       "pieces": pieces, "n_pieces": len(pieces), "bounds": bounds,
                       "composite_proven": proven,
                       "preview_type": "TRUE ARCADE COMPOSITE" if proven else "PROVEN CELL SHEET",
                       # PROMPT-ID-0038 §10: scene-membership class so the editor does not show field
                       # enemies in the castle. Enemies are FIELD (Phase-1/S1) actors (field schedule
                       # 0x4A02A -> family table); player/weapons/items/effects/hazards are SHARED.
                       "membership": "field_phase1" if obj_id.startswith("object:enemy.") else "shared",
                       "used_colors": used_colors, "mrd_pairs": mrd_pairs, "n_used": len(used_colors)})
    usages += list(census_environmental_usages())  # PROMT-ID-0345: remaining census environmental actors
    usages += list(census_actor_family_usages())   # PROMT-ID-0357: field / scripted families from the census (effective bank)
    return usages


# ---------- Layer A (PC080SN plane) complete corpus ----------
_PC080 = None
def pc080():
    global _PC080
    if _PC080 is None:
        _PC080 = open(os.path.join(ROOT, "build/regions/pc080sn.bin"), "rb").read()
    return _PC080


def tile_indices8(code):
    """Decode one 8x8 4bpp PC080SN tile (32 bytes @ code*32) -> 64 nibble indices, high-nibble-first.
    Matches the authoritative decoder in tools/audit_round1_phase1_plane_a.py."""
    s = code * 32
    c = pc080()[s:s + 32]
    px = []
    for b in c:
        px.append((b >> 4) & 0xF)
        px.append(b & 0xF)
    return px


SUBROUND_CORPUS = os.path.join(ROOT, "analysis/graphics_optimizer/subround_corpus")
def _scene_corpus_dir(scene):
    """Return the per-subround corpus dir for a PLANEA scene_key, or None (-> R1-P1 default)."""
    if not scene:
        return None
    d = os.path.join(SUBROUND_CORPUS, scene)
    return d if os.path.isfile(os.path.join(d, "plane_a_uses.json")) else None


def plane_bank_colors(scene=None):
    """Layer-A source palette banks (arcade RGB8), keyed by hex id. For a subround scene with its
    own corpus, load that scene's arcade banks (records 16-45 castle/boss/R2); else Round-1 P1."""
    sd = _scene_corpus_dir(scene)
    if sd:
        p = loadj(os.path.join(sd, "plane_palette_banks.json"), {"banks": {}})
        return {bid: bb["arcade_rgb8"] for bid, bb in p.get("banks", {}).items() if bb.get("arcade_rgb8")}
    return _plane_bank_colors_r1p1()


def _plane_bank_colors_r1p1():
    """11 Layer-A source palette banks (arcade RGB8), keyed by hex id (0x003..0x01D).

    AUTHORITY: original-arcade palette RAM 0x200000 captured at R1/P1 gameplay
    (plane_a_palette_ram_arcade.json), validated byte-exact (16/16) against KF-788's arcade-runtime
    bank-3 evidence. This SUPERSEDES plane_palette_banks.json, whose Layer-A RGB contents were proven
    wrong (bank 0x003 matched the runtime only 1/16 — green/gray instead of the true purple cave rock)."""
    p = loadj(os.path.join(CORP, "plane_a_palette_ram_arcade.json"), None)
    if p and p.get("banks"):
        return {bid: bb["arcade_rgb8"] for bid, bb in p["banks"].items()}
    # fallback only if the arcade-RAM capture is unavailable
    p = loadj(os.path.join(CORP, "plane_palette_banks.json"), {"banks": {}})
    return {bid: [e["arcade_rgb8"] for e in bb["entries"]] for bid, bb in p.get("banks", {}).items()}


_LAYERA = {}
def build_layera(scene=None):
    """Layer-A corpus for a scene: every physical pattern + every logical usage.  Default (scene=None)
    is the frozen Round-1 Phase-1 census; a subround scene_key loads its per-subround arcade corpus
    (RG-022).  physical_pattern (sha256 of the 32 raw tile bytes) is authoritative identity."""
    key = scene or "__r1p1__"
    if key in _LAYERA:
        return _LAYERA[key]
    sd = _scene_corpus_dir(scene)
    pa = loadj(os.path.join(sd, "plane_a_uses.json") if sd else os.path.join(ANALYZER, "plane_a_uses.json"), [])
    all_banks = plane_bank_colors(scene)
    used_bank_ids = sorted({u["palette_bank_hex"] for u in pa},
                           key=lambda h: int(h, 16))                       # 11 banks actually used by Layer A
    byhash = {}
    for i, u in enumerate(pa):
        byhash.setdefault(u["physical_pattern"], []).append((i, u))
    order = sorted(byhash.items(), key=lambda kv: min(u["tile_code"] for _, u in kv[1]))
    hash2pid = {}
    patterns = []
    for pidx, (h, us) in enumerate(order):
        pid = "A-%04d" % pidx
        hash2pid[h] = pid
        rep = min(u["tile_code"] for _, u in us)
        idx = tile_indices8(rep)
        used_idx = sorted(set(v for v in idx if v))
        pbanks = sorted({u["palette_bank_hex"] for _, u in us}, key=lambda x: int(x, 16))
        segs = sorted({r for _, u in us for r in u.get("records", [])})
        flips = sorted({u.get("flip", 0) for _, u in us})
        codes = sorted({u["tile_code"] for _, u in us})
        patterns.append({
            "pattern_id": pid, "pattern_hash": h, "rep_tile_code": rep, "tile_codes": codes,
            "usage_ids": ["LA-%04d" % i for i, _ in us], "n_uses": len(us),
            "palette_banks": pbanks, "n_palettes": len(pbanks), "multi_palette": len(pbanks) > 1,
            "segments": segs, "flips": flips, "used_indices": used_idx, "n_colors": len(used_idx),
            "animation_status": ("MULTI-PALETTE" if len(pbanks) > 1 else "STATIC")})
    usages = []
    for i, u in enumerate(pa):
        uid = "LA-%04d" % i
        idx = tile_indices8(u["tile_code"])
        used_idx = sorted(set(v for v in idx if v))
        usages.append({
            "usage_id": uid, "pattern_id": hash2pid[u["physical_pattern"]],
            "pattern_hash": u["physical_pattern"], "tile_code": u["tile_code"],
            "tile_code_hex": u["tile_code_hex"], "palette_bank": u["palette_bank_hex"],
            "flip": u.get("flip", 0), "priority_bits": u.get("priority_bits"),
            "segments": u.get("records", []), "map_cell_count": u.get("map_cell_count"),
            "coordinate_samples": u.get("coordinate_samples", [])[:8],
            "source_address": u.get("source_address"),
            "used_indices": used_idx, "n_colors": len(used_idx)})
    _LAYERA[key] = {"patterns": patterns, "usages": usages, "hash2pid": hash2pid,
               "banks": {b: all_banks[b] for b in used_bank_ids if b in all_banks},
               "bank_ids": used_bank_ids, "scene": scene,
               "counts": {"physical_patterns": len(patterns), "logical_usages": len(usages),
                          "palette_banks": len(used_bank_ids),
                          "multi_palette_patterns": sum(1 for p in patterns if p["multi_palette"])}}
    return _LAYERA[key]


def layera_pattern_detail(pid, scene=None):
    """Full detail for one physical pattern: pixels, every logical usage, and every palette variant."""
    la = build_layera(scene)
    pat = next((p for p in la["patterns"] if p["pattern_id"] == pid), None)
    if pat is None:
        return None
    idx = tile_indices8(pat["rep_tile_code"])
    uses = [u for u in la["usages"] if u["pattern_id"] == pid]

    def used_colors_for(bank_id):
        pal = la["banks"].get(bank_id, [[0, 0, 0]] * 16)
        cols = []
        for si in pat["used_indices"]:
            rgb = pal[si] if si < len(pal) else [0, 0, 0]
            disp, cram, _ = gen_quant(rgb)
            cols.append({"src_index": si, "arcade_rgb8": rgb, "hex": "#%02X%02X%02X" % tuple(rgb),
                         "genesis_rgb8": disp, "genesis_cram": cram})
        return cols

    variants = [{"palette_bank": b, "colors": used_colors_for(b),
                 "full_bank": [{"index": k, "arcade_rgb8": (la["banks"].get(b, [[0, 0, 0]] * 16)[k]),
                                "used": k in pat["used_indices"]} for k in range(16)]}
                for b in pat["palette_banks"]]
    # per-usage: used colors (under that usage's bank) + pixel MRD pairs
    detailed_uses = []
    for u in uses:
        cols = used_colors_for(u["palette_bank"])
        ui = u["used_indices"]
        mrd = [[a, b] for j, a in enumerate(ui) for b in ui[j + 1:]]
        detailed_uses.append({**u, "used_colors": cols, "mrd_pairs": mrd})
    return {"pattern": pat, "pixels": idx, "usages": detailed_uses, "palette_variants": variants}


# ---- authoritative R1/P1 Layer-A segment map (reconstructed from arcade maincpu tables, NOT screenshots) ----
_MAP_BASES = (0x1691C, 0x18BDC, 0x1AE9C, 0x1D15C, 0x1F41C, 0x216DC, 0x2399C, 0x25C5C,
              0x27F1C, 0x2A1DC, 0x2C49C, 0x2E75C, 0x30A1C, 0x32CDC, 0x34F9C, 0x3725C)
_MAP_STRIDE = 0x40
_MAP_ROWS, _MAP_COLS = 64, 64          # COMPLETE PC080SN backing tilemap domain per segment (64x64)
_MAP_VIS_ROW0, _MAP_VIS_NROWS = 1, 30  # normal fixed Phase-1 visible viewport (rows 1..30), highlight only
_MAINCPU = None
_MAPCACHE = {}
def _maincpu():
    global _MAINCPU
    if _MAINCPU is None:
        _MAINCPU = open(os.path.join(ROOT, "build/regions/maincpu.bin"), "rb").read()
    return _MAINCPU


_PC080SN = None
_PA_DEC = None
_PA_COMP = None
def _pc080sn():
    global _PC080SN
    if _PC080SN is None:
        _PC080SN = open(os.path.join(ROOT, "build/regions/pc080sn.bin"), "rb").read()
    return _PC080SN
def _plane_a_modules():
    """Cody's canonical, selector-aware arcade Plane-A decoder + the record-selector lookup.
    Reused verbatim so the editor's map display matches the native Genesis assembly (never a JS rotation)."""
    global _PA_DEC, _PA_COMP
    if _PA_DEC is None:
        import importlib.util, sys as _sys
        def _ld(rel, name):
            sp = importlib.util.spec_from_file_location(name, os.path.join(ROOT, rel))
            m = importlib.util.module_from_spec(sp); _sys.modules[name] = m
            sp.loader.exec_module(m); return m
        _PA_DEC = _ld("tools/audit_round1_phase1_plane_a.py", "pa_dec")
        _PA_COMP = _ld("tools/translation/compile_pc080sn_genesis.py", "pa_comp")
    return _PA_DEC, _PA_COMP


def layera_map(seg, scene=None):
    """Reconstruct one Layer-A record's COMPLETE 64x64 backing tilemap from the arcade tables using
    Cody's SELECTOR-AWARE canonical decoder (reconstruct_segment): selector-0 records keep source
    coordinates; selector-1 (vertical) records apply the arcade block-coordinate transpose, so the
    editor map matches the real arcade orientation (records 17/21/43/44). Every nonblank cell resolves
    to its logical usage (tile_code + palette_bank)."""
    _ckey = (seg, scene)
    if _ckey in _MAPCACHE:
        return _MAPCACHE[_ckey]
    la = build_layera(scene)
    bybank = {}
    for u in la["usages"]:
        bybank.setdefault((u["tile_code"], u["palette_bank"]), u)
    dec, comp = _plane_a_modules()
    mc = _maincpu(); gfx = _pc080sn()
    selector = comp.decode_record_selector(mc, seg)
    src = dec.reconstruct_segment(mc, gfx, seg, "visible", selector=selector)
    cells = []
    codes = set()
    descriptor_cells = len(src)
    blank_cells = 0
    for cell in src:
        code = cell.tile_code
        if not any(tile_indices8(code)):     # fully-transparent (blank) tile — counted, not emitted
            blank_cells += 1
            continue
        attr = cell.attr
        bank = "0x%03X" % (attr & 0x1FF)
        u = bybank.get((code, bank))
        cells.append({"c": cell.segment_column, "r": cell.world_row, "code": code, "bank": bank,
                      "hf": 1 if attr & 0x4000 else 0, "vf": 1 if attr & 0x8000 else 0,
                      "attr": "0x%04X" % attr, "entry": "0x%06X" % 0,
                      "descr": "0x%06X" % cell.descriptor_offset,
                      "uid": (u["usage_id"] if u else None), "pid": (u["pattern_id"] if u else None)})
        codes.add(code)
    tiles = {str(c): tile_indices8(c) for c in codes}
    out = {"seg": seg, "selector": selector, "cols": _MAP_COLS, "rows": _MAP_ROWS, "row0": 0, "nrows": _MAP_ROWS,
           "visible_viewport": {"row0": _MAP_VIS_ROW0, "nrows": _MAP_VIS_NROWS},
           "total_cells": _MAP_ROWS * _MAP_COLS, "descriptor_cells": descriptor_cells,
           "blank_cells": blank_cells, "nonblank_cells": len(cells),
           "resolved": sum(1 for c in cells if c["uid"]),
           "unresolved": sum(1 for c in cells if not c["uid"]),
           "tiles": tiles, "cells": cells}
    _MAPCACHE[_ckey] = out
    return out


def composite_hitmap(pieces):
    """Source-index buffer for a sprite composite using the SAME painter's order/geometry as render_composite.
    Returns (W, H, flat[list]) where each pixel is the topmost visible source index (0 = transparent)."""
    if not pieces:
        return 2, 2, [0, 0, 0, 0]
    minx = min(p["x"] for p in pieces); miny = min(p["y"] for p in pieces)
    W = max(p["x"] for p in pieces) + 16 - minx + 2
    H = max(p["y"] for p in pieces) + 16 - miny + 2
    buf = [0] * (W * H)
    for p in sorted(pieces, key=lambda q: -q.get("rec", 0)):   # high rec first, low rec paints on top
        idx = cell_indices(p["code"])
        ox = p["x"] - minx + 1; oy = p["y"] - miny + 1
        for y in range(16):
            sy = 15 - y if p["fy"] else y
            for x in range(16):
                sx = 15 - x if p["fx"] else x
                v = idx[sy * 16 + sx]
                if v:
                    buf[(oy + y) * W + (ox + x)] = v
    return W, H, buf


def _hungarian(cost):
    """Min-cost perfect assignment on a square matrix (O(n^3)); returns row->col. stdlib only."""
    n = len(cost)
    if n == 0:
        return []
    INF = float("inf")
    u = [0.0] * (n + 1); v = [0.0] * (n + 1); p = [0] * (n + 1); way = [0] * (n + 1)
    for i in range(1, n + 1):
        p[0] = i; j0 = 0
        minv = [INF] * (n + 1); used = [False] * (n + 1)
        while True:
            used[j0] = True; i0 = p[j0]; delta = INF; j1 = -1
            for j in range(1, n + 1):
                if not used[j]:
                    cur = cost[i0 - 1][j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j] = cur; way[j] = j0
                    if minv[j] < delta:
                        delta = minv[j]; j1 = j
            for j in range(n + 1):
                if used[j]:
                    u[p[j]] += delta; v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while j0:
            j1 = way[j0]; p[j0] = p[j1]; j0 = j1
    assign = [0] * n
    for j in range(1, n + 1):
        if p[j] > 0:
            assign[p[j] - 1] = j - 1
    return assign


def phase_layera_automap(line, target_colors, scene=None):
    """Map EVERY Layer-A logical usage OF THE REQUESTED SCENE onto the fixed populated entries of one
    Genesis line.  scene=None uses the R1/P1 phase corpus; a PAL-* scene_key uses that subround's own
    per-scene corpus (PROMPT-ID-0009).  Per usage: injective (MRD=0) min-cost assignment of its used
    arcade colors -> populated target entries, cost = pixel-weighted CIEDE2000.  Target colors are NOT
    changed.  Usages needing more distinct colors than the line has populated entries are BLOCKED.
    The response echoes the scene identity so the client can verify before applying."""
    la = build_layera(scene)
    banks = la["banks"]
    # populated nontransparent target entries (index 1..15) with their RGB
    tgt = []
    for i in range(1, 16):
        c = target_colors[i] if i < len(target_colors) else None
        if c:
            rgb = list(_cram_rgb(c))
            tgt.append((i, rgb))
    proposals = []
    summary = {"considered": 0, "mapped": 0, "blocked": 0, "populated_targets": len(tgt),
               "worst_de": 0.0, "sum_de": 0.0, "de_count": 0}
    worst_list = []
    for u in la["usages"]:
        summary["considered"] += 1
        pal = banks.get(u["palette_bank"], [[0, 0, 0]] * 16)
        idx = tile_indices8(u["tile_code"])
        counts = {}
        for v in idx:
            if v:
                counts[v] = counts.get(v, 0) + 1
        srcs = [(si, pal[si] if si < len(pal) else [0, 0, 0], counts[si]) for si in sorted(counts)]
        if not srcs:
            continue
        if len(srcs) > len(tgt):
            summary["blocked"] += 1
            proposals.append({"usage_id": u["usage_id"], "blocked": True,
                              "reason": "needs %d colors, line has %d" % (len(srcs), len(tgt))})
            continue
        n = len(tgt)
        cost = [[0.0] * n for _ in range(n)]
        for r in range(n):
            for cc in range(n):
                if r < len(srcs):
                    cost[r][cc] = srcs[r][2] * _de00(srcs[r][1], tgt[cc][1])  # pixel-weighted ΔE00
                else:
                    cost[r][cc] = 0.0                                          # dummy source rows
        assign = _hungarian(cost)
        index_map = {}
        des = []
        for r in range(len(srcs)):
            ti, trgb = tgt[assign[r]]
            index_map[srcs[r][0]] = ti
            de = _de00(srcs[r][1], trgb)
            des.append(de)
        worst = max(des); mean = sum(des) / len(des)
        summary["mapped"] += 1
        summary["sum_de"] += mean; summary["de_count"] += 1
        summary["worst_de"] = max(summary["worst_de"], worst)
        proposals.append({"usage_id": u["usage_id"], "line": line, "index_map": index_map,
                          "worst_de": round(worst, 2), "mean_de": round(mean, 2)})
        worst_list.append((worst, u["usage_id"], u["pattern_id"], round(mean, 2)))
    worst_list.sort(reverse=True)
    summary["mean_de"] = round(summary["sum_de"] / max(1, summary["de_count"]), 2)
    summary["worst_de"] = round(summary["worst_de"], 2)
    return {"line": line, "scene": scene, "proposals": proposals, "summary": summary,
            "worst": [{"worst_de": round(w, 2), "usage_id": uid, "pattern_id": pid, "mean_de": m}
                      for w, uid, pid, m in worst_list[:20]]}


def _cram_rgb(cram):
    w = int(cram, 16) if isinstance(cram, str) else int(cram)
    R = (w >> 1) & 7; G = (w >> 5) & 7; B = (w >> 9) & 7
    return LV3[R], LV3[G], LV3[B]


def _nearest_cram(rgb, taken=None):
    """Closest legal Genesis CRAM to rgb by CIEDE2000; if `taken` (a set of cram strings) is given,
    skip those so a tile's distinct source colors stay distinct (MRD=0)."""
    best = None
    for B in range(8):
        for G in range(8):
            for R in range(8):
                cram = "0x%04X" % ((B << 9) | (G << 5) | (R << 1))
                if taken is not None and cram in taken:
                    continue
                d = _de00(rgb, [LV3[R], LV3[G], LV3[B]])
                if best is None or d < best[1]:
                    best = (cram, d)
    return best[0] if best else "0x0000"


def derive_scene_palette(scene, lines=(0, 1, 3), skip_usages=(), only_bank=None):
    """Derive the scene's closest-possible Genesis palette and per-usage mappings onto the CHOSEN target
    line(s), honoring Plane-A semantics (each tile/usage draws from exactly ONE palette line).

    Method:
      - Each Layer-A usage uses one arcade bank; collect, per bank, the distinct arcade colors its
        usages actually use, each quantized to its nearest legal CRAM (distinct within the bank, so a
        bank never self-merges -> MRD 0).
      - Pack the banks into the requested line(s), each line holding <=15 CRAMs, merging banks that share
        colors; a bank that cannot fit is BLOCKED (its usages are reported, never dropped/substituted).
      - Emit each line's palette (index 1..15) and, per usage, line + index_map onto those entries.
    `skip_usages` enables ONE-LINE-AT-A-TIME use: any bank that already has a mapped usage is treated as
    already placed and excluded, so running again on another line fills the REMAINING banks instead of
    re-deriving everything. Target CRAM colors are proposed, not written, until the client applies.
    Line 2 is never a target.
    """
    la = build_layera(scene)
    banks = la["banks"]
    usages = la["usages"]
    lines = [l for l in lines if l not in RESERVED_LINES]
    skip = set(skip_usages)
    # banks already placed on another line (any of their usages already mapped) -> excluded this pass.
    # With only_bank (remap a single bank), ignore prior placements and consider just that bank.
    placed_banks = set() if only_bank is not None else {u["palette_bank"] for u in usages if u["usage_id"] in skip}

    # bank -> {src_index: nearest distinct CRAM} (distinct within the bank); skip already-placed banks
    bank_used = {}
    for u in usages:
        if only_bank is not None and u["palette_bank"] != only_bank:
            continue
        if u["palette_bank"] in placed_banks:
            continue
        bank_used.setdefault(u["palette_bank"], set()).update(u.get("used_indices", []))
    bank_colors = {}
    for b, idxs in bank_used.items():
        pal = banks.get(b, [[0, 0, 0]] * 16)
        taken, cmap = set(), {}
        for si in sorted(idxs):
            rgb = pal[si] if si < len(pal) else [0, 0, 0]
            c = _nearest_cram(rgb, taken)
            taken.add(c); cmap[si] = c
        bank_colors[b] = cmap
    bank_cramset = {b: set(cmap.values()) for b, cmap in bank_colors.items()}

    # PROMPT-ID-0010 fix: prioritize banks by how much of the scene they actually COVER (summed
    # map_cell_count = screen area), so ubiquitous structure (grey stone, green) wins the limited 15
    # slots and localized accents (flames) are the ones blocked — not the reverse. Tie-break: fewer
    # colors (easier to fit).
    bank_area = {}
    for u in usages:
        b = u["palette_bank"]
        if b in placed_banks:
            continue
        bank_area[b] = bank_area.get(b, 0) + (u.get("map_cell_count") or 1)

    # greedy pack banks (most-covering first) into line-bins of capacity 15, preferring the least growth
    bins = [{"line": ln, "crams": set(), "banks": []} for ln in lines]
    blocked_banks = []
    for b in sorted(bank_cramset, key=lambda x: (-bank_area.get(x, 0), len(bank_cramset[x]))):
        cs = bank_cramset[b]
        if len(cs) > 15:
            blocked_banks.append(b); continue
        best = None
        for bn in bins:
            union = bn["crams"] | cs
            if len(union) <= 15:
                growth = len(union) - len(bn["crams"])
                if best is None or growth < best[1]:
                    best = (bn, growth, union)
        if best is None:
            blocked_banks.append(b)
        else:
            bn, _, union = best
            bn["crams"] = union; bn["banks"].append(b)

    # stable ordered line palettes + index lookup
    line_pal, cram_index, bank_line = {}, {}, {}
    for bn in bins:
        arr = [None] * 16
        for i, c in enumerate(sorted(bn["crams"]), start=1):
            arr[i] = c; cram_index[(bn["line"], c)] = i
        line_pal[bn["line"]] = arr
        for b in bn["banks"]:
            bank_line[b] = bn["line"]

    mappings, blocked_usages = {}, []
    for u in usages:
        b = u["palette_bank"]
        if only_bank is not None and b != only_bank:
            continue
        if b in placed_banks:
            continue                       # already mapped on another line (prior pass) — leave as-is
        if b not in bank_line:
            blocked_usages.append(u["usage_id"]); continue
        ln, cmap, im = bank_line[b], bank_colors[b], {}
        for si in u.get("used_indices", []):
            c = cmap.get(si)
            if c is None:
                continue
            idx = cram_index.get((ln, c))
            if idx is not None:
                im[str(si)] = idx
        if im:
            mappings[u["usage_id"]] = {"line": ln, "index_map": im}
    return {
        "scene": scene,
        "lines": {str(ln): line_pal.get(ln, [None] * 16) for ln in lines},
        "mappings": mappings,
        "blocked_banks": sorted(blocked_banks, key=lambda x: int(x, 16)),
        "blocked_usages": blocked_usages,
        "summary": {
            "banks_total": len(bank_cramset), "banks_placed": len(bank_line),
            "banks_blocked": len(blocked_banks), "banks_already_placed": len(placed_banks),
            "usages_total": len(usages), "usages_mapped": len(mappings),
            "usages_blocked": len(blocked_usages),
            "line_fill": {str(ln): sum(1 for x in line_pal.get(ln, []) if x) for ln in lines},
        },
    }


def reuse_line2_mapping(scene, skip_usages=(), only_bank=None):
    """Bulk-map Plane-A tiles onto Line 2's EXISTING arcade Layer-B colors (reuse, never author).
    Per usage: injective (MRD=0) min-cost ΔE assignment of its used arcade colors onto the populated
    Line-2 entries. Default: the scene's REMAINING banks (skip_usages' banks left as-is). With
    `only_bank` (a bank hex like "0x014"): remap ONLY that bank's usages, ignoring skip — used to MOVE
    one bank (e.g. the flame bank) from whatever line it is on to Line 2. A usage needing more distinct
    colors than Line 2 has populated is BLOCKED. No colors are created/changed — only line==2 mappings."""
    la = build_layera(scene)
    banks = la["banks"]
    usages = la["usages"]
    skip = set(skip_usages)
    placed_banks = set() if only_bank is not None else {u["palette_bank"] for u in usages if u["usage_id"] in skip}
    lb = _layer_b_display() or {}
    lb_cram = lb.get("cram") or []
    tgt = [(i, list(_cram_rgb(lb_cram[i]))) for i in range(1, 16)
           if i < len(lb_cram) and lb_cram[i] and lb_cram[i] != "0x0000"]
    mappings, blocked_usages, mapped_banks = {}, [], set()
    considered_banks = ({only_bank} if only_bank is not None
                        else {u["palette_bank"] for u in usages if u["palette_bank"] not in placed_banks})
    for u in usages:
        b = u["palette_bank"]
        if only_bank is not None and b != only_bank:
            continue
        if b in placed_banks:
            continue
        pal = banks.get(b, [[0, 0, 0]] * 16)
        counts = {}
        for v in tile_indices8(u["tile_code"]):
            if v:
                counts[v] = counts.get(v, 0) + 1
        srcs = [(si, pal[si] if si < len(pal) else [0, 0, 0], counts[si]) for si in sorted(counts)]
        if not srcs:
            continue
        if len(srcs) > len(tgt):
            blocked_usages.append(u["usage_id"]); continue
        n = len(tgt)
        cost = [[(srcs[r][2] * _de00(srcs[r][1], tgt[cc][1]) if r < len(srcs) else 0.0)
                 for cc in range(n)] for r in range(n)]
        assign = _hungarian(cost)
        mappings[u["usage_id"]] = {"line": 2, "index_map": {str(srcs[r][0]): tgt[assign[r]][0]
                                                            for r in range(len(srcs))}}
        mapped_banks.add(b)
    return {
        "scene": scene, "reuse_line2": True, "lines": {}, "mappings": mappings,
        "blocked_banks": [], "blocked_usages": blocked_usages,
        "summary": {
            "banks_total": len(considered_banks), "banks_placed": len(mapped_banks), "banks_blocked": 0,
            "banks_already_placed": len(placed_banks), "usages_total": len(usages),
            "usages_mapped": len(mappings), "usages_blocked": len(blocked_usages),
            "line_fill": {"2": len(tgt)},
        },
    }


def layera_solver_usages(ids, scene=None):
    """Build solve_group-shaped usage dicts for selected Layer-A logical usages (LA-NNNN).
    Each logical usage is its own palette domain; used_colors + pixel MRD come from the real tile pixels.
    PROMPT-ID-0009: LA-NNNN ids are scene-relative, so the SOURCE corpus must be the SAME scene the
    client is viewing — never the R1/P1 default for a subround scene."""
    la = build_layera(scene)
    want = set(ids)
    byid = {u["usage_id"]: u for u in la["usages"]}
    out = []
    for uid in ids:
        u = byid.get(uid)
        if not u:
            continue
        pal = la["banks"].get(u["palette_bank"], [[0, 0, 0]] * 16)
        idx = tile_indices8(u["tile_code"])
        counts = {}
        for v in idx:
            if v:
                counts[v] = counts.get(v, 0) + 1
        used_colors = []
        for si in sorted(counts):
            rgb = pal[si] if si < len(pal) else [0, 0, 0]
            disp, cram, _ = gen_quant(rgb)
            used_colors.append({"src_index": si, "arcade_rgb8": rgb, "hex": "#%02X%02X%02X" % tuple(rgb),
                                "pixel_count": counts[si], "genesis_rgb8": disp, "genesis_cram": cram})
        sidx = [c["src_index"] for c in used_colors]
        mrd = [[a, b] for i, a in enumerate(sidx) for b in sidx[i + 1:]]
        out.append({"usage_id": uid, "object_id": "plane:" + uid, "display_name": "%s %s (bank %s)" %
                    (u["pattern_id"], u["tile_code_hex"], u["palette_bank"]), "sprite_bank": u["palette_bank"],
                    "pieces": [{"code": u["tile_code"], "x": 0, "y": 0, "fx": False, "fy": False}],
                    "bounds": [8, 8], "used_colors": used_colors, "mrd_pairs": mrd, "n_used": len(used_colors)})
    return out


def render_tile8(code, pal, zoom=8):
    """Render one 8x8 tile at integer nearest-neighbor zoom through the supplied 16-color palette."""
    idx = tile_indices8(code)
    W = H = 8 * zoom
    rows = []
    for y in range(8):
        row = []
        for x in range(8):
            v = idx[y * 8 + x]
            c = [30, 30, 38] if v == 0 else (pal[v] if v < len(pal) else [255, 0, 255])
            row.extend(c * zoom)
        for _ in range(zoom):
            rows.append(list(row))
    return png(W, H, rows)


import re as _re
_SCENE_RE = _re.compile(r"PAL-R(\d)-S(\d)-")
def _normalize_usages(usages):
    """PROMPT-ID-0091: give every usage the human-oriented UI fields (view/authorable/scope/identity/round/
    sub-round/hardware) with safe defaults, without disturbing usages that already set them. This is the
    single place that distinguishes AUTHORING assets from RESEARCH/diagnostic objects and controllers."""
    for u in usages:
        oid = u.get("object_id") or ""
        sk = u.get("scene_key")
        if sk and (u.get("round") is None or not u.get("subround")):
            m = _SCENE_RE.search(sk)
            if m:
                u.setdefault("round", int(m.group(1)))
                u["subround"] = u.get("subround") or ("R%s-S%s" % (m.group(1), m.group(2)))
        is_controller = oid.startswith("controller:")
        is_research_producer = oid.startswith("usage:") and ":" in oid  # raw producer keys, not object:*
        u.setdefault("hardware_class", "controller" if is_controller else "PC090OJ sprite")
        if "view" not in u:
            u["view"] = "research" if (is_controller or is_research_producer) else "authoring"
        if "authorable" not in u:
            u["authorable"] = not (is_controller or u.get("hazard_pending") or u.get("incomplete"))
        u.setdefault("human_identity_status", "proven")
        u.setdefault("human_identity_label", u.get("display_name"))
        u.setdefault("mapping_scope", "scene" if sk else "shared")
        u.setdefault("group_label", None)
        u.setdefault("confidence", None)
    return usages


def _round_nav(usages):
    """Round -> Sub-Round navigation derived from the subround map + the scene-tagged usages, so the UI can
    present Round 1 -> {Sub-Round 1, Sub-Round 2, Sub-Round 3 / Boss} instead of a flat environment list."""
    smap = loadj(os.path.join(ROOT, "specs/palette_subround_map.json"), {"subrounds": []})
    nav = {}
    for sr in smap.get("subrounds", []):
        key = sr.get("key", "")
        m = _re.match(r"R(\d)-S(\d)", key)
        if not m:
            continue
        rnd = int(m.group(1))
        envs = [{"scene_key": e.get("scene_key"), "env": e.get("env"), "family": e.get("family")}
                for e in sr.get("environments", [])]
        boss = key in ("R1-S3",) or any("BOSS" in (e.get("scene_key") or "") for e in sr.get("environments", []))
        nav.setdefault(rnd, []).append({"subround": key, "label": key + (" / Boss" if boss else ""),
                                        "boss": boss, "environments": envs})
    return [{"round": r, "subrounds": nav[r]} for r in sorted(nav)]


def build_oracle():
    banks = sprite_bank_colors()
    plane = loadj(os.path.join(CORP, "plane_palette_banks.json"), {"banks": {}})
    contexts = loadj(os.path.join(ORACLE, "contexts.json"), {"contexts": [], "context_types": []})
    # RG-022/PROMPT-0006: register each subround PLANEA environment as a genuine, independent editing
    # context so Genesis Lines 0/1/3 can be authored per subround (context_policies[scene_key].tpl).
    # Parent = context:gameplay (a neutral node with no overrides) so scenes are independent siblings;
    # R1-S1 outdoor keeps the existing context:gameplay.r01.p01 (preserving approved work), and the
    # R1-S1 caves nest under it.
    ctx_ids = {c["id"] for c in contexts.get("contexts", [])}
    smap = loadj(os.path.join(ROOT, "specs/palette_subround_map.json"), {"subrounds": []})
    added = []
    for sr in smap.get("subrounds", []):
        for env in sr.get("environments", []):
            if env.get("family") != "PLANEA":
                continue
            sk = env["scene_key"]
            if sk == "PAL-R1-S1-PLANEA-OUTDOOR" or sk in ctx_ids:
                continue  # outdoor R1-S1 == existing r01.p01; don't duplicate
            parent = "context:gameplay.r01.p01" if sr["key"] == "R1-S1" else "context:gameplay"
            disp = f"{sr['key']} {env['env']} (Plane A)"
            added.append({"id": sk, "display": disp, "parent": parent, "type": "GAMEPLAY_SUBROUND",
                          "subround": sr["key"], "env": env["env"], "records": env.get("records"),
                          "native": sr["native"]})
    contexts["contexts"] = contexts.get("contexts", []) + added
    objects = loadj(os.path.join(ORACLE, "objects.json"), {"objects": []})
    coex = loadj(os.path.join(ORACLE, "coexistence.json"), {})
    usages = _normalize_usages(build_usages(banks))
    # PROMT-ID-0158: attach the ONE joined semantic model to each live usage it governs. The joined
    # model (workload v2 + graphics registry + aliases + LIVE profile + LIVE generator consumption)
    # replaces the post-0156 "old model + appended 57-object table" architecture. The legacy
    # `membership`/scene fields are KEPT but are NOT_GAMEPLAY_APPEARANCE_AUTHORITY.
    MODEL = _inv.install(_jm.get_model())     # PROMT-ID-0355: roster/occupancy/inventory share one appearance rule
    POL = _active_profile()
    live_keys = set()
    for u in usages:
        for k in (u.get("map_key"), u.get("object_id"), u.get("usage_id")):
            if k:
                live_keys.add(k)
    for u in usages:
        sub = u.get("subround") or _jm._scene_to_subround(u.get("scene_key"))
        blk = MODEL.enrich(map_key=u.get("map_key"), object_id=u.get("object_id"), subround=sub,
                           profile=POL, live_usage_keys=live_keys)
        if blk and u.get("env0343") and sub == _r1env.SUBROUND:
            # PROMT-ID-0343: R1-S2-only source supplement from Cody's census (manifest left unchanged)
            try:
                ev = _r1env.evidence()["identities"].get(blk.get("stable_id"))
            except _r1env.CensusError:
                ev = None
            if ev:
                blk = dict(blk)
                blk["manifest_appearance_status"] = blk.get("appearance_status")
                blk["manifest_canonical_name"] = blk.get("canonical_name")
                blk["appearance_status"] = ev["status"]
                blk["canonical_name"] = _r1env.FAMILIES[u["env0343"]["family"]]["name"]
                blk["source_evidence"] = ev
                blk["record_evidence"] = {"records": ev["records"], "evidence": ev["evidence"],
                                          "record_role": "SPAWN_OR_SCHEDULE_EVIDENCE", "absence_basis": None}
        if blk and u.get("env0345"):
            # PROMT-ID-0345: census appearance for THIS section (manifest status kept alongside). Provisional
            # placements stay UNRESOLVED with an explicit PROVISIONAL label — never promoted.
            e = u["env0345"]
            blk = dict(blk)
            blk["manifest_appearance_status"] = blk.get("appearance_status")
            blk["manifest_canonical_name"] = blk.get("canonical_name")
            blk["appearance_status"] = e["appearance_status"]
            blk["appearance_label"] = e["appearance_label"]
            blk["provisional_placement"] = e["provisional"]
            if not e["existing_entry"]:
                blk["canonical_name"] = e["name"]
            blk["source_evidence"] = {"status": e["appearance_status"], "records": e["records"],
                                      "evidence": [e["appearance_label"]] + e["guards"],
                                      "source": "analysis/graphics_optimizer/cody_pc090oj_census/census.json (%s)" % e["census_actor"]}
            blk["record_evidence"] = {"records": e["records"], "evidence": [e["appearance_label"]] + e["guards"],
                                      "record_role": "SPAWN_OR_SCHEDULE_EVIDENCE", "absence_basis": None}
        if blk:
            u["appearance_authority"] = blk           # back-compat key (now joined-model block)
            u["joined_model"] = blk
            # a quarantined legacy key must never render as a live authorable actor (PALTOOL-004)
            if blk.get("quarantined_legacy_key"):
                u["authorable"] = False
                u["view"] = "research"
        if "membership" in u:
            u["membership_authority"] = "NOT_GAMEPLAY_APPEARANCE_AUTHORITY"
        # PROMT-ID-0355: classification + per-subround eligibility from the ONE reconciled authority.  The block above
        # describes the usage's home subround; the inventory reads appearance_by_sr[<selected stage>] instead.
        inv = _inv.classify(u)
        u["inventory"] = inv
        if inv["view"] in ("layer", "research"):
            u["view"] = inv["view"]
            if inv["view"] == "layer":
                u["authorable"] = False
        u["appearance_by_sr"] = _inv.usage_appearance(u, MODEL)
    prim = {u["object_id"]: (u["applicable_sections"], u.get("variant_name")) for u in usages
            if u.get("census0357") and not u.get("pal_partition") and u.get("applicable_sections")}
    for u in usages:     # PROMT-ID-0357: the legacy capture frames of a census family share its primary palette group
        if u["object_id"] in prim and not u.get("census0357"):
            u["applicable_sections"], u["variant_name"] = prim[u["object_id"]]
            u["appearance_by_sr"] = _inv.usage_appearance(u, MODEL)
    pen_union = _inv.union_pens(usages, quantize=gen_quant)
    # palette resources (sprite banks + plane banks) with content hashes
    palettes = []
    groups = {}
    def add_pal(pid, selector, domain, colors, source=None):
        entries = []
        for i, rgb in enumerate(colors):
            disp, cram, _ = gen_quant(rgb)
            entries.append({"index": i, "arcade_rgb8": rgb, "hex": "#%02X%02X%02X" % tuple(rgb),
                            "genesis_rgb8": disp, "genesis_cram": cram})
        ch = hashlib.sha1(json.dumps(colors).encode()).hexdigest()[:12]
        groups.setdefault(ch, []).append(pid)
        palettes.append({"palette_id": pid, "arcade_selector": selector, "domain": domain,
                         "content_id": ch, "source": source, "entries": entries})
    for b, cols in sorted(banks.items()):
        add_pal("palette:sprite.bank_0x%02X" % b, "0x%02X" % b, "sprite", cols)
    # Layer-A (11 banks) RGB authority = corrected arcade palette RAM; other plane banks (e.g. Layer-B 0x002)
    # keep plane_palette_banks.json metadata. Never re-expose the superseded Layer-A RGB here.
    layera = plane_bank_colors()
    for bid, cols in sorted(layera.items()):
        add_pal("palette:plane.bank_%s" % bid, bid, "plane", cols, "ORIGINAL ARCADE palette RAM 0x200000 (plane_a_palette_ram_arcade.json)")
    for bid, bb in plane.get("banks", {}).items():
        if bid in layera:
            continue
        add_pal("palette:plane.bank_%s" % bid, bid, "plane", [e["arcade_rgb8"] for e in bb["entries"]], bb.get("source"))
    # PROMT-ID-0158: ONE joined-model summary (version separation + per-subround rosters + LIVE
    # occupancy from the active profile + allocation-readiness gate). Occupancy/line-release are
    # also served LIVE by /api/appearance & /api/line_release with an explicit profile.
    subkeys = MODEL.subrounds()
    workload_summary = {
        **MODEL.version_block(),
        "provenance": MODEL.provenance_block(),
        "subrounds": subkeys,
        "active_profile": POL.get("profile_id") if POL else None,
        "rosters": {sk: MODEL.roster(sk, profile=POL, live_usage_keys=live_keys) for sk in subkeys},
        "rosters_full": {sk: MODEL.roster(sk, profile=POL, include_absent=True, live_usage_keys=live_keys)
                         for sk in subkeys},
        "manifest_identity_counts": {sk: MODEL.manifest_identity_count(sk) for sk in subkeys},
        "occupancy": {sk: MODEL.occupancy(sk, profile=POL, live_usage_keys=live_keys) for sk in subkeys},
        "allocation_ready": {sk: MODEL.allocation_ready(sk, profile=POL) for sk in subkeys},
        "census_tally": MODEL.raw.get("census_tally", {}),
        "occupancy_basis": "LIVE active profile (%s); POTENTIAL only — lifetimes unresolved"
                           % (POL.get("profile_id") if POL else "baseline"),
    }
    return {"meta": {"authority": "ORIGINAL ARCADE (read-only)",
                     "editor": "Palette Composer",
                     "application_version": _jm.APP_VERSION,
                     "profile_schema": _jm.PROFILE_SCHEMA,
                     "workload_manifest_schema": _jm.WORKLOAD_SCHEMA,
                     "historical_appearance_schema": _jm.HISTORICAL_APPEARANCE_SCHEMA},
            "appearance_authority": workload_summary,   # back-compat key (now the joined-model summary)
            "workload_authority": workload_summary,
            "round_nav": _round_nav(usages), "backdrop_invariant": BACKDROP_INVARIANT,
            "scene_group_order": ["Scene/ownership summary", "Layer A", "Layer B", "Player", "Player Weapons",
                                  "Scene Enemies", "Boss", "Hazards / Traps", "Rewards / Pickups",
                                  "Projectiles", "Effects / Deaths", "HUD / Truly Shared"],
            "contexts": contexts.get("contexts", []), "context_types": contexts.get("context_types", []),
            "objects": [dict(o, research=_inv.RESEARCH_OBJECTS.get(o.get("id"))) for o in objects.get("objects", [])],
            "usages": usages, "palettes": palettes,
            # PROMT-ID-0355: inventory organisation + the pen-union report (what the source panels now list)
            "inventory": {"categories": _inv.CATEGORIES, "pen_union": pen_union, "subrounds": _inv.SUBROUNDS},
            "exact_duplicate_palette_groups": {h: g for h, g in groups.items() if len(g) > 1},
            "coexistence": {"layer_a_active_banks_per_segment": coex.get("layer_a_active_banks_per_segment", {}),
                            "layer_a_legal_banks_union": coex.get("layer_a_legal_banks_union")},
            "genesis_model": {"palette_lines": 4, "entries_per_line": 16, "transparent_index": 0, "levels": LV3}}


# ---------- rendering ----------
def png(w, h, rows):
    def ch(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    raw = b"".join(b"\x00" + bytes(r) for r in rows)
    return (b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) +
            ch(b"IDAT", zlib.compress(raw, 9)) + ch(b"IEND", b""))


def render_composite(pieces, pal, boundaries=False):
    """TRUE composite: place each 16x16 cell at its relative (x,y) with flips; bbox-normalize + 1px pad.
    PROMPT-ID-0028: each piece may carry its OWN resolved 16-colour `pal` (per-piece arcade palette bank);
    pieces without one fall back to the shared `pal`, preserving single-bank behaviour."""
    if not pieces:
        return png(2, 2, [[30, 30, 38] * 2 for _ in range(2)])
    minx = min(p["x"] for p in pieces); miny = min(p["y"] for p in pieces)
    W = max(p["x"] for p in pieces) + 16 - minx + 2
    H = max(p["y"] for p in pieces) + 16 - miny + 2
    rows = [[30, 30, 38] * W for _ in range(H)]
    for p in sorted(pieces, key=lambda q: -q.get("rec", 0)):  # painter's: high rec first, low on top
        idx = cell_indices(p["code"])
        ppal = p.get("pal") or pal                            # per-piece palette, else shared
        ox = p["x"] - minx + 1; oy = p["y"] - miny + 1
        for y in range(16):
            sy = 15 - y if p["fy"] else y
            for x in range(16):
                sx = 15 - x if p["fx"] else x
                v = idx[sy * 16 + sx]
                if v:
                    c = ppal[v] if v < len(ppal) else [255, 0, 255]
                    px = (ox + x) * 3
                    rows[oy + y][px:px + 3] = list(c)
        if boundaries:
            for x in range(16):
                for yy in (0, 15):
                    r = rows[oy + yy]; r[(ox + x) * 3:(ox + x) * 3 + 3] = [90, 90, 110]
    return png(W, H, rows)


def render_layera_block(tiles, pal, boundaries=False):
    """TRUE composite of an assembled Layer-A (PC080SN) 8x8-tile unit — the 8px analogue of render_composite.
    Each tile is decoded 4bpp (tile_indices8) and drawn at its 8px grid slot with H/V flips; the pixel nibble
    indexes the supplied 16-colour `pal` (arcade bank for the source preview, or the mapped Genesis palette)."""
    if not tiles:
        return png(2, 2, [[30, 30, 38] * 2 for _ in range(2)])
    gxmax = max(t["gx"] for t in tiles); gymax = max(t["gy"] for t in tiles)
    W = (gxmax + 1) * 8 + 2; H = (gymax + 1) * 8 + 2
    rows = [[30, 30, 38] * W for _ in range(H)]
    for t in tiles:
        idx = tile_indices8(t["code"])
        ox = t["gx"] * 8 + 1; oy = t["gy"] * 8 + 1
        for y in range(8):
            sy = 7 - y if t.get("fy") else y
            for x in range(8):
                sx = 7 - x if t.get("fx") else x
                v = idx[sy * 8 + sx]
                if v:
                    c = pal[v] if v < len(pal) else [255, 0, 255]
                    px = (ox + x) * 3
                    rows[oy + y][px:px + 3] = list(c)
        if boundaries:
            for x in range(8):
                for yy in (0, 7):
                    r = rows[oy + yy]; r[(ox + x) * 3:(ox + x) * 3 + 3] = [90, 90, 110]
    return png(W, H, rows)


def layera_block_hitmap(tiles):
    """Source-index buffer for a Layer-A tile unit, SAME geometry as render_layera_block (for pixel-pick)."""
    if not tiles:
        return 2, 2, [0, 0, 0, 0]
    gxmax = max(t["gx"] for t in tiles); gymax = max(t["gy"] for t in tiles)
    W = (gxmax + 1) * 8 + 2; H = (gymax + 1) * 8 + 2
    buf = [0] * (W * H)
    for t in tiles:
        idx = tile_indices8(t["code"])
        ox = t["gx"] * 8 + 1; oy = t["gy"] * 8 + 1
        for y in range(8):
            sy = 7 - y if t.get("fy") else y
            for x in range(8):
                sx = 7 - x if t.get("fx") else x
                v = idx[sy * 8 + sx]
                if v:
                    buf[(oy + y) * W + (ox + x)] = v
    return W, H, buf


class Hd(BaseHTTPRequestHandler):
    def _s(self, code, body, ct="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ct)
        self.send_header("Content-Length", str(len(body)))
        # app.js/style.css are read fresh from disk every request, but without this the browser
        # may serve a stale cached app.js after the file changes — which looks like "the sliders /
        # +,- buttons do nothing" because the live page is running old code. Never cache this tool.
        self.send_header("Cache-Control", "no-store, must-revalidate")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if u.path in ("/", "/index.html"):
            return self._s(200, open(os.path.join(HERE, "index.html"), "rb").read(), "text/html")
        if u.path == "/progressive.js":
            return self._s(200, open(os.path.join(HERE, "progressive.js"), "rb").read(), "application/javascript")
        if u.path == "/workspace.js":   # PROMT-ID-0312 unified Stage/Area workspace
            return self._s(200, open(os.path.join(HERE, "workspace.js"), "rb").read(), "application/javascript")
        if u.path == "/line_authoring.js":   # PROMT-ID-0326 palette line authoring bar
            return self._s(200, open(os.path.join(HERE, "line_authoring.js"), "rb").read(), "application/javascript")
        if u.path == "/local_population.js":   # PROMT-ID-0338 stage-local sprite Derive / Auto-fill
            return self._s(200, open(os.path.join(HERE, "local_population.js"), "rb").read(), "application/javascript")
        if u.path.endswith(".js"):
            return self._s(200, open(os.path.join(HERE, "app.js"), "rb").read(), "application/javascript")
        if u.path.startswith("/api/progressive/"):
            return self._progressive_get(u.path, q)
        if u.path.endswith(".css"):
            return self._s(200, open(os.path.join(HERE, "style.css"), "rb").read(), "text/css")
        if u.path == "/api/oracle":
            return self._s(200, json.dumps(build_oracle()).encode())
        if u.path == "/api/layera":
            scene = (q.get("scene", [""])[0] or None)
            la = build_layera(scene)
            return self._s(200, json.dumps({
                "counts": la["counts"], "bank_ids": la["bank_ids"], "banks": la["banks"],
                "reserved_lines": RESERVED_LINES, "editable_lines": EDITABLE_LINES,
                "line_owners": scene_line_ownership(scene), "backdrop_invariant": BACKDROP_INVARIANT,
                "patterns": la["patterns"], "scene": scene}).encode())
        if u.path == "/api/layera_pattern":
            scene = (q.get("scene", [""])[0] or None)
            d = layera_pattern_detail(q.get("pid", [""])[0], scene)
            return self._s(200 if d else 404, json.dumps(d or {"error": "pattern not found"}).encode())
        if u.path == "/api/layera_map":
            try:
                scene = (q.get("scene", [""])[0] or None)
                seg = max(0, min(138, int(q.get("seg", ["0"])[0])))   # records 0-138 (castle/boss/R2)
                return self._s(200, json.dumps(layera_map(seg, scene)).encode())
            except Exception as e:
                return self._s(500, json.dumps({"error": str(e)}).encode())
        if u.path == "/api/hitmap":
            uid = q.get("usage", [None])[0]
            usage = next((x for x in build_usages(sprite_bank_colors()) if x["usage_id"] == uid), None) if uid else None
            if usage is None:
                return self._s(404, b'{"error":"usage not found"}')
            if usage.get("plane_tiles"):
                W, H, buf = layera_block_hitmap(usage["plane_tiles"])
            else:
                W, H, buf = composite_hitmap(usage["pieces"])
            return self._s(200, json.dumps({"w": W, "h": H, "idx": buf}).encode())
        if u.path == "/api/render_tile":
            try:
                code = int(q["code"][0])
                if "pal" in q:
                    pal = json.loads(q["pal"][0])
                else:
                    # scene-aware bank palette: a subround scene's bank ids live in ITS corpus, not R1/P1,
                    # so without the scene they fall back to all-black (the "black Tile Library" bug).
                    scene = (q.get("scene", [""])[0] or None)
                    pal = build_layera(scene)["banks"].get(q.get("bank", ["0x003"])[0], [[0, 0, 0]] * 16)
                z = max(1, min(32, int(q.get("z", ["8"])[0])))
                return self._s(200, render_tile8(code, pal, z), "image/png")
            except Exception as e:
                return self._s(500, json.dumps({"error": str(e)}).encode())
        if u.path == "/api/profiles":
            return self._s(200, json.dumps(loadj(os.path.join(POLICY_DIR, "profile_manifest.json"), {"profiles": []})).encode())
        if u.path == "/api/subrounds":
            # RG-022: the 18-subround / per-environment palette model + authentic scene keys,
            # enriched with per-scene palette status from the canonical registry. Read-only.
            smap = loadj(os.path.join(ROOT, "specs/palette_subround_map.json"), {"subrounds": [], "families": {}})
            reg = loadj(os.path.join(ROOT, "specs/palette_decisions.json"), {"decisions": []})
            by_scene = {}
            for dec in reg.get("decisions", []):
                for sk in (dec.get("scene_applicability", {}) or {}).get("scene_keys", []):
                    by_scene.setdefault(sk, []).append({"id": dec["id"], "status": dec.get("status"),
                        "cross_scene_candidate": (dec.get("scene_applicability", {}) or {}).get("cross_scene_candidate", False)})
            def pstatus(sk):
                decs = by_scene.get(sk, [])
                if not decs:
                    return "missing", []
                st = {d["status"] for d in decs}
                if st <= {"approved", "proven", "decided"}:
                    return "approved", decs
                if st <= {"provisional", "unknown"}:
                    return "provisional", decs
                return "mixed", decs
            for sr in smap.get("subrounds", []):
                for env in sr.get("environments", []):
                    env["palette_status"], env["decisions"] = pstatus(env.get("scene_key"))
                    env["authorable"] = bool(smap.get("families", {}).get(env.get("family"), {}).get("authorable"))
            return self._s(200, json.dumps(smap).encode())
        if u.path == "/api/appearance":
            # PROMT-ID-0158: joined-model roster + LIVE occupancy from the chosen profile (PALTOOL-014/015).
            MODEL = _jm.get_model()
            POL = _profile_for(q)
            lk = _live_usage_keys()
            sr = (q.get("subround", [""])[0] or _jm._scene_to_subround(q.get("scene", [""])[0]) or None)
            research = q.get("research", ["0"])[0] in ("1", "true", "yes")
            if sr:
                return self._s(200, json.dumps({
                    "subround": sr, "profile": POL.get("profile_id") if POL else None,
                    "roster": MODEL.roster(sr, profile=POL, include_absent=research, live_usage_keys=lk),
                    "manifest_identity_count": MODEL.manifest_identity_count(sr),
                    "occupancy": MODEL.occupancy(sr, profile=POL, live_usage_keys=lk),
                    "allocation_ready": MODEL.allocation_ready(sr, profile=POL),
                    "provenance": MODEL.provenance_block(),
                    "version": MODEL.version_block()}).encode())
            return self._s(200, json.dumps({
                "subrounds": MODEL.subrounds(), "profile": POL.get("profile_id") if POL else None,
                "rosters": {sk: MODEL.roster(sk, profile=POL, include_absent=research, live_usage_keys=lk)
                            for sk in MODEL.subrounds()},
                "provenance": MODEL.provenance_block(),
                "version": MODEL.version_block()}).encode())
        if u.path == "/api/line_release":
            # PROMT-ID-0158 §line-release: per-candidate FEASIBILITY (not bare line numbers) from the
            # LIVE profile (PALTOOL-016/026). Non-destructive; the tool never auto-moves a mapping.
            MODEL = _jm.get_model()
            POL = _profile_for(q)
            lk = _live_usage_keys()
            sr = (q.get("subround", [""])[0] or None)
            try:
                line = int(q.get("line", ["0"])[0])
            except ValueError:
                line = 0
            if not sr:
                return self._s(400, b'{"error":"subround required"}')
            res = MODEL.line_release(sr, line, profile=POL, live_usage_keys=lk)
            res["profile"] = POL.get("profile_id") if POL else None
            res["note"] = "decision-support only; the tool never auto-moves a mapping"
            return self._s(200, json.dumps(res).encode())
        if u.path == "/api/per_round_evidence":
            # PROMPT-ID-0006 Req 1: honest disclosure of the per-round arcade palette derivation so
            # the UI never claims a "verified" R2+ palette it could not capture. Read-only; the file
            # is produced by tools/graphics_editor/derive_per_round_palette.py.
            ev = loadj(os.path.join(ROOT, "analysis/graphics_optimizer/per_round_palette_evidence.json"),
                       {"status": "unavailable"})
            return self._s(200, json.dumps(ev).encode())
        if u.path == "/api/scene_sprite_coverage":
            # PROMPT-ID-0006 Req 4: honest per-scene sprite/enemy coverage so the Objects tab never
            # silently presents the R1/Phase-1 corpus as another scene's roster. Read-only; produced
            # by tools/graphics_editor/scene_sprite_coverage.py.
            cov = loadj(os.path.join(ROOT, "build/palette_export/scene_sprite_coverage.json"),
                        {"scenes": {}})
            sk = (q.get("scene", [""])[0] or None)
            if sk:
                return self._s(200, json.dumps(cov.get("scenes", {}).get(sk, {"coverage_status": "unknown"})).encode())
            return self._s(200, json.dumps(cov).encode())
        if u.path == "/api/policy":
            pid = q.get("p", ["baseline_current"])[0]
            if not _pr.PROFILE_ID_RE.fullmatch(pid or ""):
                return self._s(400, json.dumps({"error": "invalid profile id %r" % pid}).encode())
            path = os.path.join(POLICY_DIR, pid + ".json")
            if not os.path.isfile(path):
                if pid == "baseline_current":
                    return self._s(200, json.dumps(_backfill_policy(default_profile(pid))).encode())
                # PROMT-ID-0287: an explicitly selected missing profile is an error, never a default.
                return self._s(404, json.dumps({"error": "profile %s does not exist" % pid}).encode())
            pol = loadj(path, None)
            if not isinstance(pol, dict) or _pr.schema_kind(pol) != "legacy":
                try:
                    lp = _pr.load_profile(path)     # v2 / unknown: strict (duplicate keys rejected)
                except _pr.ProfileError as e:
                    return self._s(422, json.dumps({"error": "profile %s cannot be read: %s" % (pid, e)}).encode())
                return self._s(200, json.dumps(_v2_view(lp)).encode())
            # legacy v0.2 / v0.4 / palette-profile/v1: unchanged legacy behavior (never rewritten)
            return self._s(200, json.dumps(_backfill_policy(pol)).encode())
        if u.path == "/api/render":
            try:
                banks = sprite_bank_colors()
                # PROMPT-ID-0028: direct per-piece arcade render of a base/anim — EACH piece keeps its own
                # arcade palette bank (resolved from its `palette` nibble via the per-round line palette).
                # `round` selects the per-round palette (default R1). `target` (a 16-colour array) overrides
                # to a single mapped palette for all pieces (single-bank preview path).
                if "base" in q:
                    base = int(str(q["base"][0]), 16)
                    anim = int(str(q.get("anim", ["0"])[0]), 16)
                    rnd = int(q.get("round", ["1"])[0])
                    bnd = q.get("boundaries", ["0"])[0] == "1"
                    pieces = _manifest_vm_pieces(base, anim, 0)
                    if "target" in q:
                        return self._s(200, render_composite(pieces, json.loads(q["target"][0]), bnd), "image/png")
                    pieces = attach_arcade_piece_palettes(pieces, rnd)
                    return self._s(200, render_composite(pieces, [[0, 0, 0]] * 16, bnd), "image/png")
                uid = q.get("usage", [None])[0]
                usage = next((x for x in build_usages(banks) if x["usage_id"] == uid), None) if uid else None
                if usage is None:
                    return self._s(404, b'{"error":"usage not found"}')
                # Layer-A animated-tile trap (fire/water): render the assembled PC080SN tile unit. Source
                # preview uses the arcade bank palette; `target` (a 16-colour array keyed by tile nibble)
                # renders the mapped Genesis colours — exactly the same two-image contract as a sprite.
                if usage.get("plane_tiles"):
                    bnd = q.get("boundaries", ["0"])[0] == "1"
                    tpal = (json.loads(q["target"][0]) if "target" in q
                            else usage.get("bank_palette") or [[0, 0, 0]] * 16)
                    return self._s(200, render_layera_block(usage["plane_tiles"], tpal, bnd), "image/png")
                # PROMT-ID-0343: census pieces carry their own arcade palette; the Genesis (target) preview recolours
                # only this component's pieces (the other plate component keeps its arcade colours).
                # PROMT-ID-0345: `targets` = {component map_key: 16 colours} for the OTHER components that are
                # authored, so the full Genesis composite shows every authored component mapping together;
                # a component with no mapping keeps its arcade colours (the editor labels it unmapped).
                if usage.get("env0343") or usage.get("env0345") or usage.get("census0357"):   # PROMT-ID-0357: census actor frames
                    bnd = q.get("boundaries", ["0"])[0] == "1"
                    tgt = json.loads(q["target"][0]) if "target" in q else None
                    others = json.loads(q["targets"][0]) if ("targets" in q and tgt is not None) else {}
                    pp = []
                    for pc in usage["pieces"]:
                        r = {k: pc[k] for k in ("code", "x", "y", "fx", "fy", "rec") if k in pc}
                        if tgt is None:
                            r["pal"] = pc["census_pal"]
                        elif not pc["own"]:
                            r["pal"] = others.get(pc.get("comp_key")) or pc["census_pal"]
                        pp.append(r)
                    return self._s(200, render_composite(pp, tgt or [[0, 0, 0]] * 16, bnd), "image/png")
                pal = [list(x) for x in banks.get(int(usage["sprite_bank"], 16), [[0, 0, 0]] * 16)]
                # Overlay the usage's OWN resolved arcade colors so the composite is never all-black when
                # its bank is absent from sprite_bank_colors() (e.g. reward/pickup banks 0x31/0x37): these
                # per-index arcade_rgb8 values are the authoritative colors the editor already shows.
                for c in usage.get("used_colors", []):
                    si = c.get("src_index")
                    if isinstance(si, int) and 0 <= si < len(pal) and c.get("arcade_rgb8"):
                        pal[si] = list(c["arcade_rgb8"])
                # A usage that owns a proven, non-field palette (e.g. the R1 boss ROM target table) renders
                # the WHOLE composite with it, overriding the per-piece embedded-nibble field-pool path.
                if usage.get("render_palette"):
                    pal = [list(x) for x in usage["render_palette"]]
                if "target" in q:
                    pal = json.loads(q["target"][0])
                bnd = q.get("boundaries", ["0"])[0] == "1"
                pieces = usage["pieces"]
                if q.get("mode", [""])[0] == "cells":  # CELL SHEET debug (grid)
                    pieces = [{"code": p["code"], "x": (i % 6) * 18, "y": (i // 6) * 18, "fx": False, "fy": False}
                              for i, p in enumerate(pieces)]
                # PROMPT-ID-0029: R1-S2 castle actors are (possibly) multi-bank — render EACH piece with its
                # own arcade palette (PROMPT-ID-0028). Authored Genesis mapping is PROMPT-ID-0030, so the
                # unmapped target preview also shows the per-piece arcade source.
                elif usage.get("round") is not None and any("palette" in p for p in pieces) \
                        and not usage.get("render_palette"):
                    pp = attach_arcade_piece_palettes(pieces, usage["round"])
                    return self._s(200, render_composite(pp, [[0, 0, 0]] * 16, bnd), "image/png")
                return self._s(200, render_composite(pieces, pal, bnd), "image/png")
            except Exception as e:
                return self._s(500, json.dumps({"error": str(e)}).encode())
        return self._s(404, b'{"error":"nf"}')

    def do_POST(self):
        u = urlparse(self.path)
        raw_body = self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}"
        try:
            body = _pr.loads_strict(raw_body)
        except _pr.ProfileError as e:
            return self._s(400, json.dumps({"error": str(e)}).encode())
        if u.path in ("/api/phase_automap", "/api/scene_palette", "/api/solve"):
            # PROMT-ID-0287 minimum release: automatic mutation of a palette-profile/v2 profile is
            # disabled server-side until it can enforce the full protected-role contract.  Legacy
            # automation is unchanged.
            ppid = body.get("profile")
            if ppid and _pr.PROFILE_ID_RE.fullmatch(str(ppid)):
                ppath = os.path.join(POLICY_DIR, ppid + ".json")
                if os.path.isfile(ppath) and _pr.schema_kind(loadj(ppath, {}) or {}) != "legacy":
                    return self._s(409, json.dumps({"error": "automatic operations are disabled for "
                                   "palette-profile/v2 profile %s; use manual progressive edits" % ppid,
                                   "disabled_v2_automatic_operation": u.path}).encode())
        if u.path in ("/api/progressive/resolve", "/api/progressive/render", "/api/progressive/subscribers",
                      "/api/progressive/scenes", "/api/progressive/sprite", "/api/progressive/positions"):
            params = {k: [str(v)] for k, v in (body.get("params") or {}).items() if v is not None}
            params["p"] = [str(body.get("profile_id") or "")]
            return self._progressive_get(u.path, params, body.get("working"), via_post=True)
        if u.path == "/api/progressive/edit":
            return self._progressive_edit(body)
        if u.path in ("/api/sprite_family/model", "/api/sprite_family/plan", "/api/sprite_family/producer",
                      "/api/sprite_family/unmapped", "/api/sprite_family/start", "/api/sprite_family/add",
                      "/api/sprite_family/closest"):
            return self._sprite_family(u.path, body)
        if u.path == "/api/scene_line/plan":          # PROMT-ID-0326: line-level scene palette authoring
            return self._scene_line_plan(body)
        if u.path == "/api/local_sprite/plan":        # PROMT-ID-0338: stage-local sprite Derive / Auto-fill
            return self._local_sprite_plan(body)
        if u.path == "/api/local_sprite/accounting":  # PROMT-ID-0341: per-line consumer accounting for a stage
            return self._local_sprite_accounting(body)
        if u.path == "/api/profile/branch":
            return self._branch_v2(body)
        if u.path == "/api/phase_automap":
            line = int(body.get("line", -1))
            if line in RESERVED_LINES or line not in (0, 1, 2, 3):
                return self._s(403, json.dumps({"error": "LINE %d is not an editable target (Line 2 is "
                               "protected)" % line}).encode())
            tcs = body.get("target_colors") or []
            if not any(tcs[1:] if len(tcs) > 1 else []):
                return self._s(400, json.dumps({"error": "selected line has no populated colors"}).encode())
            # PROMPT-ID-0009: a scene-specific request MUST resolve to that scene's own corpus. An
            # unknown or corpus-less scene FAILS SAFE (never falls back to the R1/P1 corpus).
            scene = body.get("scene") or None
            if scene is not None:
                if not isinstance(scene, str) or not scene.startswith("PAL-"):
                    return self._s(400, json.dumps({"error": "invalid scene key: %r" % scene}).encode())
                if _scene_corpus_dir(scene) is None:
                    return self._s(404, json.dumps({"error": "no Layer-A corpus for scene %s — auto-map "
                                   "disabled for this scene (R1/P1 is NOT substituted)" % scene}).encode())
            return self._s(200, json.dumps(phase_layera_automap(line, tcs, scene)).encode())
        if u.path == "/api/scene_palette":
            # PROMPT-ID-0010: derive the whole scene's closest Genesis palette + per-usage mappings in
            # one pass. Same fail-safe scene rule as auto-map (unknown/corpus-less -> error, no R1/P1).
            scene = body.get("scene") or None
            if scene is not None:
                if not isinstance(scene, str) or not scene.startswith("PAL-"):
                    return self._s(400, json.dumps({"error": "invalid scene key: %r" % scene}).encode())
                if _scene_corpus_dir(scene) is None:
                    return self._s(404, json.dumps({"error": "no Layer-A corpus for scene %s — derive "
                                   "disabled for this scene (R1/P1 is NOT substituted)" % scene}).encode())
            req_lines = [int(x) for x in (body.get("lines") or [0, 1, 3])]
            skip = body.get("skip_usages") or []
            only_bank = body.get("only_bank") or None   # remap ONLY this bank (move it to the line)
            # Line 2 request = REUSE mode: map banks onto existing Layer-B colors (never author).
            if req_lines == [2]:
                return self._s(200, json.dumps(reuse_line2_mapping(scene, skip, only_bank)).encode())
            lines = [x for x in req_lines if x not in RESERVED_LINES and x in (0, 1, 3)]
            if not lines:
                return self._s(400, json.dumps({"error": "no editable target lines (0/1/3)"}).encode())
            return self._s(200, json.dumps(derive_scene_palette(scene, tuple(lines), skip, only_bank)).encode())
        if u.path == "/api/solve":
            idlist = body.get("usage_ids", [])
            ids = set(idlist)
            plane_ids = [i for i in idlist if i.startswith("LA-")]
            scene = body.get("scene") or None                 # LA source corpus scene (PROMPT-ID-0009)
            if scene is not None and (not isinstance(scene, str) or not scene.startswith("PAL-")):
                return self._s(400, json.dumps({"error": "invalid scene key: %r" % scene}).encode())
            us = [x for x in build_usages(sprite_bank_colors()) if x["usage_id"] in ids]
            us += layera_solver_usages(plane_ids, scene)   # Layer-A logical usages participate too
            if len(us) < 1:
                return self._s(400, b'{"error":"select 1+ usages"}')
            mode = body.get("mode", "delta_e")
            sol = solve_group(us, mode, hue_limit=float(body.get("hue_limit", 45)),
                              de_limit=float(body.get("de_limit", 20)), hue_tol=float(body.get("hue_tol", 10)))
            sol["palette_domains"] = sorted(set(x["object_id"] for x in us))
            sol["preview_representations"] = [x["usage_id"] for x in us]
            return self._s(200, json.dumps(sol).encode())
        if u.path == "/api/policy":
            pid = (body.get("profile_id") or "").strip()
            if not pid or pid == "baseline_current":
                return self._s(400, b'{"error":"immutable baseline cannot be overwritten"}')
            if not _pr.PROFILE_ID_RE.fullmatch(pid):
                return self._s(400, json.dumps({"error": "profile file names are limited to profile IDs "
                               "(letters, digits, _ and -): %r" % pid}).encode())
            ppath = os.path.join(POLICY_DIR, pid + ".json")
            stored = loadj(ppath, None) if os.path.isfile(ppath) else None
            if body.get("schema") == _pr.SCHEMA_V2 or (isinstance(stored, dict)
                                                     and _pr.schema_kind(stored) != "legacy"):
                return self._save_v2(pid, body)
            if body.get("schema") not in (None,) + _pr.LEGACY_SCHEMAS:
                return self._s(400, json.dumps({"error": "unsupported profile schema %r" % body.get("schema")}).encode())
            # LINE-2 PROTECTION (server-authoritative): a mapping may REUSE an existing arcade Layer-B
            # color (reference an occupied Line-2 index) but may NEVER author/overwrite a Line-2 color.
            # So reserved-line mappings are allowed only when every target index is a populated Layer-B
            # entry; the Line-2 colors themselves are still forced empty (never serialized over Layer B).
            lb = _layer_b_display() or {}
            lb_cram = lb.get("cram") or []
            l2_pop = {i for i in range(1, 16) if i < len(lb_cram) and lb_cram[i] and lb_cram[i] != "0x0000"}
            def _bad_reuse(mp):
                if not mp or mp.get("line") not in RESERVED_LINES:
                    return None
                tgts = [int(v) for v in (mp.get("index_map") or {}).values()]
                bad = [t for t in tgts if t not in l2_pop]
                return (sorted(set(bad)) or ["(none)"]) if (bad or not tgts) else None
            for coll in ("usage_palette_mappings", "plane_usage_palette_mappings"):
                for k, mp in (body.get(coll) or {}).items():
                    bad = _bad_reuse(mp)
                    if bad is not None:
                        return self._s(403, json.dumps({"error": "LINE 2 (Layer B) is read-only: mapping %s may only "
                                        "REUSE existing Layer-B colors (indices %s), not target empty/created indices %s"
                                        % (k, sorted(l2_pop), bad)}).encode())
            tpl = body.get("target_palette_lines")
            if isinstance(tpl, list):
                for ln in RESERVED_LINES:
                    if ln < len(tpl):
                        tpl[ln] = [None] * 16      # Line 2 is never editable/serialized as a replacement palette
            # context overrides may never AUTHOR a reserved line; context mappings may REUSE it.
            for cid, cp in (body.get("context_policies") or {}).items():
                for ln in list((cp.get("tpl") or {}).keys()):
                    if int(ln) in RESERVED_LINES:
                        return self._s(403, json.dumps({"error": "LINE 2 is protected; context %s may not override a "
                                        "reserved line" % cid}).encode())
                for k, mp in (cp.get("plane_usage_palette_mappings") or {}).items():
                    bad = _bad_reuse(mp)
                    if bad is not None:
                        return self._s(403, json.dumps({"error": "LINE 2 (Layer B) is read-only: context %s plane mapping "
                                        "%s may only REUSE existing Layer-B colors, not target empty indices %s"
                                        % (cid, k, bad)}).encode())
            body["reserved_lines"] = list(RESERVED_LINES)
            body["line_owners"] = LINE_OWNERS
            json.dump(body, open(os.path.join(POLICY_DIR, pid + ".json"), "w"), indent=1)
            man = loadj(os.path.join(POLICY_DIR, "profile_manifest.json"), {"profiles": []})
            m = {p["profile_id"]: p for p in man["profiles"]}
            m[pid] = {"profile_id": pid, "display_name": body.get("display_name", pid),
                      "parent": body.get("parent", "baseline_current"),
                      "modified": time.strftime("%Y-%m-%dT%H:%M:%SZ"), "revision": m.get(pid, {}).get("revision", 0) + 1}
            man["profiles"] = list(m.values())
            json.dump(man, open(os.path.join(POLICY_DIR, "profile_manifest.json"), "w"), indent=1)
            return self._s(200, json.dumps({"ok": True, "profile_id": pid}).encode())
        return self._s(404, b'{"error":"nf"}')

    # ---------------------------------------------------------------- PROMT-ID-0287 v2 endpoints
    def _png(self, data, as_json):
        if as_json:
            import base64
            return self._s(200, json.dumps({"png_base64": base64.b64encode(data).decode()}).encode())
        return self._s(200, data, "image/png")

    def _err(self, code, message, **extra):
        return self._s(code, json.dumps({"error": message, **extra}).encode())

    def _load_v2_for(self, pid):
        if not pid or not _pr.PROFILE_ID_RE.fullmatch(pid):
            raise _pr.ProfileError("invalid profile id %r" % pid)
        lp = _cached_profile(os.path.join(POLICY_DIR, pid + ".json"))
        if lp.kind != "v2":
            raise _pr.ProfileError("profile %s is not palette-profile/v2 (schema %r)" % (pid, lp.schema))
        return lp

    def _save_v2(self, pid, body):
        meta = body.get("_save") or {}
        new = _pr.strip_decoration(body)
        with _SAVE_LOCK:
            path = os.path.join(POLICY_DIR, pid + ".json")
            if not os.path.isfile(path):
                return self._err(409, "create a palette-profile/v2 profile by branching an existing v2 "
                                      "profile (POST /api/profile/branch)")
            try:
                old = _pr.load_profile(path)
            except _pr.ProfileError as e:
                return self._err(422, "stored profile cannot be read: %s" % e)
            if old.kind != "v2" or old.read_only:
                return self._err(403, "profile %s is read-only (schema %r)" % (pid, old.schema))
            if meta.get("base_sha256") != old.sha256:
                return self._err(409, "stale save rejected: profile %s changed since it was loaded" % pid,
                                 stale=True, current_sha256=old.sha256)
            if new.get("profile_id") != pid or new.get("schema") != _pr.SCHEMA_V2:
                return self._err(400, "a v2 save must keep profile_id %s and schema %s" % (pid, _pr.SCHEMA_V2))
            for k in ("purpose", "inheritance", "parent_sha256"):
                if (new.get("progressive") or {}).get(k) != old.profile["progressive"].get(k):
                    return self._err(400, "progressive.%s is profile identity and cannot be changed by a save" % k)
            op = meta.get("operation", "manual")
            if op != "manual":
                return self._err(403, "automatic palette-profile/v2 mutation is disabled (minimum release); "
                                      "operation %r rejected" % op)
            try:
                # PROMT-ID-0313: a game mapping changed through the legacy panels must carry its Test 3.0
                # inheritors with it (pieces that inherited the old value follow; overrides stay).
                propagated = _sfa.propagate_on_save(old.profile, new, set(meta.get("planned_game_keys") or ()))
                _pr.validate_v2(new, purpose="authoring", colors=_COLORS)
                changes = _pr.write_set(old.profile, new)
                bch = _pr.binding_changes(old.profile, new)
                _pr.check_write_set(new["progressive"]["scenes"], changes, bch, op, old.profile)
                for c in bch:
                    if c["after"]:
                        _pr.verify_binding_payload(c["after"], _GFX)
                touched = {(c["scene"], c["geography"], c["sunset"], c["state"]) for c in changes}
                for sid, gid, row, st in sorted(touched, key=str):
                    _pr.check_black(new, _pr.resolve(new, sid, gid, row, st), _COLORS)
            except _pr.ProfileError as e:
                return self._err(422, "v2 save rejected: %s" % e, errors=e.errors)
            sha = _publish_profile(pid, new)
        out = {"ok": True, "profile_id": pid, "sha256": sha, "write_set_size": len(changes),
               "binding_changes": len(bch), "propagated": propagated}
        if propagated:
            out["profile"] = new        # the client adopts what was actually saved
        return self._s(200, json.dumps(out).encode())

    def _sprite_family(self, path, body):
        """PROMT-ID-0313: family-level sprite authoring (sprite_family_authoring.py).  Plans run against the
        editor's unsaved working copy and are returned (never written); Save publishes them as usual."""
        pid = body.get("profile_id")
        try:
            lp = self._load_v2_for(pid)
            prof = lp.profile
            working = body.get("working")
            if working is not None:
                prof = _pr.strip_decoration(working)
                if prof.get("profile_id") != pid or prof.get("schema") != _pr.SCHEMA_V2:
                    raise _pr.ProfileError("working copy does not match profile %s" % pid)
            sid = body.get("scene")
            m = _re.match(r"PAL-R(\d+)-", sid or "")
            rnd = int(m.group(1)) if m else 3
            pal = lambda bank: _arcade_round_palette(rnd, bank & 0xF) if 0x30 <= bank <= 0x3F else None
            if path == "/api/sprite_family/model":
                return self._s(200, json.dumps(_sfa.family_model(prof, sid, body.get("use"), pal)).encode())
            if path == "/api/sprite_family/unmapped":     # PROMT-ID-0315
                return self._s(200, json.dumps({"scene": sid, "families": _sfa.unmapped_families(prof, sid)}).encode())
            if path == "/api/sprite_family/start":
                return self._s(200, json.dumps(_sfa.start_options(prof, sid, body.get("use"), _COLORS)).encode())
            if path == "/api/sprite_family/closest":     # PROMT-ID-0326: whole-family line mapping proposal
                return self._s(200, json.dumps(_sfa.closest_family_map(prof, sid, body.get("use"), body.get("line"), _COLORS)).encode())
            if path == "/api/sprite_family/add":
                if lp.read_only:
                    raise _pr.ProfileError("profile %s is read-only" % pid)
                if working is not None:
                    _pr.validate_v2(prof, purpose="authoring", colors=_COLORS)
                res = _sfa.add_family(prof, {"scene": sid, "use": body.get("use"), "banks": body.get("banks")}, _COLORS, _GFX)
                return self._s(200, json.dumps({"ok": True, "profile": res["profile"], "summary": res["summary"],
                                                "model": _sfa.family_model(res["profile"], sid, body.get("use"), pal)}).encode())
            if path == "/api/sprite_family/producer":
                return self._s(200, json.dumps(_sfa.producer_check(
                    prof, (sid, body.get("use"), int(body.get("bank"))) if body.get("use") else None)).encode())
            if lp.read_only:
                raise _pr.ProfileError("profile %s is read-only" % pid)
            if working is not None:
                _pr.validate_v2(prof, purpose="authoring", colors=_COLORS)
            edit = dict(body.get("edit") or {}, scene=sid)
            plan = _sfa.plan_family_edit(prof, edit, _COLORS, _GFX)
            return self._s(200, json.dumps({"ok": True, "profile": plan["profile"], "summary": plan["summary"],
                                            "model": _sfa.family_model(plan["profile"], sid, edit.get("use"), pal)}).encode())
        except _pr.ProfileError as e:
            return self._err(422, str(e), errors=getattr(e, "errors", None))
        except (KeyError, ValueError, TypeError) as e:
            return self._err(400, "bad request: %s" % e)

    def _scene_line_plan(self, body):
        """PROMT-ID-0326: plan Derive Scene Palette / Auto-map Current Scene / Move Arcade Bank -> Line N.
        Returns ONE proposal (with the resulting working profile) validated like a save and checked with the
        production PC080SN consumer.  Never writes a profile; the editor applies it as one Undo step."""
        pid = body.get("profile_id")
        try:
            lp = self._load_v2_for(pid)
            prof = lp.profile
            working = body.get("working")
            if working is not None:
                prof = _pr.strip_decoration(working)
                if prof.get("profile_id") != pid or prof.get("schema") != _pr.SCHEMA_V2:
                    raise _pr.ProfileError("working copy does not match profile %s" % pid)
                _pr.validate_v2(prof, purpose="authoring", colors=_COLORS)
            if lp.read_only:
                raise _pr.ProfileError("profile %s is read-only" % pid)
            line, op = int(body.get("line")), body.get("op")
            if line not in (0, 1, 2, 3):
                raise _sla.LineError("line must be 0-3")
            bank = body.get("bank") or None
            if body.get("model") == "progressive":
                pg = body.get("progressive") or {}
                out = _sla.plan_progressive(prof, body.get("scene"), pg.get("configuration"), pg.get("sunset"),
                                            pg.get("state") or "initializer", line, op, bank=bank,
                                            replace=bool(body.get("replace")), existing_only=bool(body.get("existing_only")),
                                            colors=_COLORS, gfx=_GFX)
            else:
                lg = body.get("legacy") or {}
                scene = body.get("scene") or None
                if scene is not None and (not isinstance(scene, str) or not scene.startswith("PAL-")):
                    raise _sla.LineError("invalid scene key %r" % scene)
                if scene is not None and scene in ((prof.get("progressive") or {}).get("scenes") or {}):
                    raise _sla.LineError("%s uses its Test 3.0 configuration palette; plan it as a progressive stage" % scene)
                if scene is not None and _scene_corpus_dir(scene) is None:
                    raise _sla.LineError("no Layer-A corpus for %s (R1/P1 is NOT substituted)" % scene)
                dest = lg.get("dest")
                if not dest:
                    raise _sla.LineError("no destination stage context")
                # PROMT-ID-0342: on a stage with source evidence (R3-S2) the sprite readers that reserve entries
                # against terrain operations come from the SAME 0341 consumer accounting the sprite tab uses
                # (proven-absent sprites do not reserve; unresolved/persistent/stage-authored sprites do).
                # Other stages keep the editor's game-wide sprite reservation unchanged.
                sprite_entries = lg.get("sprite_entries") or []
                ownership = None
                evidence, rt, req = self._local_sprite_ctx_inputs(dest, full_stage_only=True)
                if evidence is not None:
                    acc = _lsp.consumer_accounting(prof, dest, line, model=_jm.get_model(), names=self._sprite_names(),
                                                   evidence=evidence, runtime_terrain=rt, terrain_requirement=req)
                    ownership = {"accounting": "PROMT-ID-0341 source-qualified consumer accounting",
                                 "subround": acc["subround"], "line": line, "terrain_ops": acc["terrain_ops"],
                                 "sprite_ops_available": acc["available"], "entries": acc["entries"],
                                 "game_wide_sprite_entries": sorted({int(e) for e in sprite_entries})}
                    sprite_entries = acc["terrain_ops"]["sprite_reserved"]
                out = _sla.plan_legacy(prof, build_layera(scene), tile_indices8, dest=dest, scene=scene, line=line, op=op,
                                       bank=bank, replace=bool(body.get("replace")),
                                       existing_only=bool(body.get("existing_only")), words=lg.get("words") or [],
                                       effective_maps=lg.get("effective_maps") or {},
                                       sprite_entries=sprite_entries, forbid=lg.get("forbid") or [],
                                       reuse_only=bool(lg.get("reuse_only")),
                                       consumed=dest in _sla.producer_layera_scenes(),
                                       validate=lambda p: _pr.validate_v2(p, purpose="authoring", colors=_COLORS))
                out["ownership"] = ownership
            return self._s(200, json.dumps(out).encode())
        except (_pr.ProfileError, _sla.LineError) as e:
            return self._err(422, str(e), errors=getattr(e, "errors", None))
        except (KeyError, ValueError, TypeError) as e:
            return self._err(400, "bad request: %s" % e)

    @staticmethod
    def _stage_terrain(ctx):
        """PROMT-ID-0341: (runtime_terrain, terrain_requirement) for a stage context.  A stage whose Layer A no build
        producer reads is drawn by the current runtime with raw arcade pens on Line 3 (compile_pc080sn_genesis
        record_map / AuthoredLayerA.resolve default), so those entries are occupied whatever the profile says."""
        sub = _lsp.subround_of(ctx)
        if not sub or _scene_corpus_dir(ctx) is None:
            return None, None
        la = build_layera(ctx)
        consumed = ctx in _sla.producer_layera_scenes()
        pens, banks, cells, colours = {}, {}, 0, set()
        for u in la["usages"]:
            n = int(u.get("map_cell_count") or 0)
            cells += n
            bk = u["palette_bank"]
            banks.setdefault(bk, {"usages": 0, "cells": 0})
            banks[bk]["usages"] += 1
            banks[bk]["cells"] += n
            pal = la["banks"].get(bk) or []
            for p in u["used_indices"]:
                if p:
                    d = pens.setdefault(p, {"cells": 0, "banks": []})
                    d["cells"] += n
                    if bk not in d["banks"]:
                        d["banks"].append(bk)
                    if p < len(pal):
                        colours.add((bk, p, tuple(pal[p])))
        req = {"stage": ctx, "usages": len(la["usages"]), "cells": cells, "banks": banks,
               "distinct_bank_colours": len(colours), "distinct_rgb": len({c[2] for c in colours}),
               "producer_consumes_authoring": consumed,
               "runtime_assignment": ("authored Layer-A mappings (producer scene)" if consumed else
                                      "unauthored: every terrain cell on Line 3 with its raw arcade pen (compile_pc080sn_genesis default)"),
               "status": "authored palette consumed by the producer" if consumed else
                         "UNASSIGNED: no authored terrain palette is consumed for this stage yet"}
        return ({} if consumed else {3: pens}), req

    @staticmethod
    def _sprite_names():
        names = {}
        for x in _normalize_usages(build_usages(sprite_bank_colors())):
            names.setdefault(x.get("map_key") or x.get("usage_id"), x.get("display_name"))
        return names

    def _local_sprite_ctx_inputs(self, ctx, full_stage_only=False):
        """(evidence, runtime_terrain, terrain_requirement).  R3-S2 (0341) = full-stage source accounting;
        R1-S2 (0343) = a supplement for its two census-qualified environmental actors only, applied to sprite
        accounting (never switches Layer A to the source-qualified model: full_stage_only)."""
        sub = _lsp.subround_of(ctx)
        # PROMT-ID-0355: the SAME stage evidence the inventory and the joined-model roster/occupancy use
        evidence = _inv.stage_evidence(sub, full_stage_only=full_stage_only)
        rt, req = self._stage_terrain(ctx)
        return evidence, rt, req

    def _local_sprite_accounting(self, body):
        """PROMT-ID-0341: per-line consumer accounting of a stage (Lines 0-3), corrected and as 0338 counted it."""
        pid = body.get("profile_id")
        try:
            lp = self._load_v2_for(pid)
            prof = lp.profile
            if body.get("working") is not None:
                prof = _pr.strip_decoration(body["working"])
            ctx = body.get("ctx")
            if not ctx or not str(ctx).startswith("PAL-R"):
                raise _lsp.PopulationError("choose a stage")
            names = self._sprite_names()
            model = _jm.get_model()
            evidence, rt, req = self._local_sprite_ctx_inputs(ctx)
            lines = {}
            for ln in (0, 1, 2, 3):
                cur = _lsp.consumer_accounting(prof, ctx, ln, model=model, names=names, evidence=evidence,
                                               runtime_terrain=rt, terrain_requirement=req)
                old = _lsp.consumer_accounting(prof, ctx, ln, model=model, names=names)
                cur["accounting_0338_available"] = old["available"]
                lines[str(ln)] = cur
            ev = _r3ev.evidence()
            return self._s(200, json.dumps({"ctx": ctx, "subround": _lsp.subround_of(ctx), "lines": lines,
                                            "terrain_requirement": req,
                                            "evidence": ev if ev.get("subround") == _lsp.subround_of(ctx) else None}).encode())
        except (_pr.ProfileError, _lsp.PopulationError) as e:
            return self._err(422, str(e))
        except (KeyError, ValueError, TypeError) as e:
            return self._err(400, "bad request: %s" % e)

    def _local_sprite_plan(self, body):
        """PROMT-ID-0338: plan Derive family palette -> Line N / Auto-fill for ONE sprite family at a stage-local
        scope (PROMT-ID-0333 mapping).  The family's colours are the union over EVERY frame of the family (one
        map key), the consumer accounting is local_sprite_population.consumer_accounting (joined-model appearance
        legality for the stage's subround).  Returns ONE proposal validated like a save and checked with the
        production PC080SN consumer; never writes a profile (the editor applies it as one Undo step)."""
        pid = body.get("profile_id")
        try:
            lp = self._load_v2_for(pid)
            prof = lp.profile
            working = body.get("working")
            if working is not None:
                prof = _pr.strip_decoration(working)
                if prof.get("profile_id") != pid or prof.get("schema") != _pr.SCHEMA_V2:
                    raise _pr.ProfileError("working copy does not match profile %s" % pid)
                _pr.validate_v2(prof, purpose="authoring", colors=_COLORS)
            if lp.read_only:
                raise _pr.ProfileError("profile %s is read-only" % pid)
            ctx, key, line = body.get("ctx"), body.get("key"), body.get("line")
            if line != "auto":
                line = int(line)
            us = [x for x in _normalize_usages(build_usages(sprite_bank_colors())) if (x.get("map_key") or x.get("usage_id")) == key]
            if not us:
                raise _lsp.PopulationError("no sprite family %r" % key)
            if any(x.get("authorable") is False for x in us):
                raise _lsp.PopulationError("this family is not authorable yet (palette or source pending)")
            pens = {}
            for x in us:
                for c in x.get("used_colors") or []:
                    p = pens.setdefault(int(c["src_index"]), {"src_index": int(c["src_index"]), "rgb": list(c["arcade_rgb8"]), "pixels": 0})
                    if list(c["arcade_rgb8"]) != p["rgb"]:
                        raise _lsp.PopulationError("pen %d has different arcade colours in different frames; "
                                                   "one family mapping cannot serve both" % p["src_index"])
                    p["pixels"] += int(c.get("pixel_count") or 0)
            names = {}
            for x in _normalize_usages(build_usages(sprite_bank_colors())):
                names.setdefault(x.get("map_key") or x.get("usage_id"), x.get("display_name"))
            evidence, rt, req = self._local_sprite_ctx_inputs(ctx)
            out = _lsp.plan(prof, ctx, key, list(pens.values()), line, model=_jm.get_model(), names=names,
                            validate=lambda p: _pr.validate_v2(p, purpose="authoring", colors=_COLORS),
                            producer=_sla.producer_check, evidence=evidence, runtime_terrain=rt, terrain_requirement=req)
            out["frames"] = len(us)
            out["family"] = us[0].get("display_name")
            return self._s(200, json.dumps(out).encode())
        except (_pr.ProfileError, _lsp.PopulationError, _sla.LineError) as e:
            return self._err(422, str(e), errors=getattr(e, "errors", None))
        except (KeyError, ValueError, TypeError) as e:
            return self._err(400, "bad request: %s" % e)

    def _progressive_edit(self, body):
        pid = body.get("profile_id")
        edit = body.get("edit") or {}
        commit = bool(body.get("commit"))
        with _SAVE_LOCK:
            try:
                lp = self._load_v2_for(pid)
            except _pr.ProfileError as e:
                return self._err(404, str(e))
            if commit and body.get("base_sha256") != lp.sha256:
                return self._err(409, "stale edit rejected: profile %s changed since it was loaded" % pid,
                                 stale=True, current_sha256=lp.sha256)
            if lp.read_only:
                return self._err(403, "profile %s is read-only" % pid)
            before = lp.profile
            working = body.get("working")
            if working is not None and not commit:
                # Plan against the editor's unsaved working copy (undo/redo stays client-side); the
                # later Save re-validates the whole document against the stored revision.
                before = _pr.strip_decoration(working)
                if before.get("profile_id") != pid or before.get("schema") != _pr.SCHEMA_V2:
                    return self._err(400, "working copy does not match profile %s" % pid)
            try:
                if before is not lp.profile:
                    _pr.validate_v2(before, purpose="authoring", colors=_COLORS)
                plan = _pr.plan_edit(before, edit, _COLORS)
            except _pr.ProfileError as e:
                return self._err(422, "edit rejected: %s" % e, errors=e.errors)
            sha = _publish_profile(pid, plan["profile"]) if commit else None
        out = {k: plan[k] for k in ("write_set", "binding_changes", "subscribers", "consumers", "notes",
                                    "visible_duplicates")}
        out.update(ok=True, committed=commit, sha256=sha, write_set_size=len(plan["write_set"]))
        out["write_set"] = plan["write_set"][:400]
        if not commit:
            out["profile"] = plan["profile"]
        return self._s(200, json.dumps(out).encode())

    def _branch_v2(self, body):
        src, new_id = body.get("source"), (body.get("profile_id") or "").strip()
        with _SAVE_LOCK:
            try:
                lp = self._load_v2_for(src)
                if not _pr.PROFILE_ID_RE.fullmatch(new_id):
                    raise _pr.ProfileError("invalid profile id %r" % new_id)
                if os.path.exists(os.path.join(POLICY_DIR, new_id + ".json")):
                    raise _pr.ProfileError("profile %s already exists" % new_id)
                child = _pr.branch_v2(lp, new_id, body.get("display_name"))
                if new_id == _pr.PRODUCTION_PROFILE_ID and child["progressive"]["purpose"] != "production":
                    raise _pr.ProfileError("a %s profile cannot take the production identity %s"
                                           % (child["progressive"]["purpose"], new_id))
                _pr.validate_v2(child, purpose="authoring", colors=_COLORS)
            except _pr.ProfileError as e:
                return self._err(422, "branch rejected: %s" % e)
            sha = _publish_profile(new_id, child)
        return self._s(200, json.dumps({"ok": True, "profile_id": new_id, "sha256": sha,
                                        "parent": src, "parent_sha256": lp.sha256}).encode())

    def _progressive_get(self, path, q, working=None, via_post=False):
        pid = q.get("p", [""])[0]
        as_json = via_post
        try:
            lp = self._load_v2_for(pid)
            prof = lp.profile
            if working is not None:
                # Unsaved editor working copy (validated, never written): previews follow live edits.
                prof = _pr.strip_decoration(working)
                if prof.get("profile_id") != pid or prof.get("schema") != _pr.SCHEMA_V2:
                    raise _pr.ProfileError("working copy does not match profile %s" % pid)
                _pr.validate_v2(prof, purpose="authoring", colors=_COLORS)
            ext = prof["progressive"]
            if path == "/api/progressive/scenes":
                return self._s(200, json.dumps({"profile_id": pid, "sha256": lp.sha256,
                                                "purpose": ext["purpose"],
                                                "scenes": {sid: _scene_summary(sc) for sid, sc in ext["scenes"].items()}}).encode())
            sid = q.get("scene", [""])[0]
            if path == "/api/progressive/positions":
                # PROMT-ID-0317: backing record -> applicable geography (source-qualified, read-only).
                if sid not in ext["scenes"]:
                    raise _pr.ProfileError("unknown scene %s" % sid)
                geos = _scene_summary(ext["scenes"][sid])["geographies"]
                slim = {g: {"sunset_rows": v["sunset_rows"], "states": v["states"]} for g, v in geos.items()}
                try:
                    out = _stage_positions.positions(prof, sid, slim)
                except Exception as e:      # source data unavailable/inconsistent: say so, never guess
                    out = {"supported": False, "reason": "automatic record resolution unavailable: %s" % e,
                           "labels": {g: _stage_positions.label(g) for g in slim}}
                out.update({"profile_id": pid, "scene": sid})
                return self._s(200, json.dumps(out).encode())
            gid = q.get("geo", [""])[0]
            sunset = q.get("sunset", [""])[0] or None
            state = q.get("state", ["initializer"])[0] or "initializer"
            if path == "/api/progressive/resolve":
                res = _pr.resolve(prof, sid, gid, sunset, state)
                scene = ext["scenes"][sid]
                bind = ext["bindings"]
                consumers = {}
                for use, bid in sorted(res.assignments.items()):
                    b = bind[bid]
                    for pen, idx in b["index_map"].items():
                        if idx:
                            consumers.setdefault(_pr.slot_key(b["line"], idx), []).append(
                                {"use": use, "binding": bid, "family": b["family"], "pen": int(pen)})
                for s, v in res.slots.items():
                    v["rgb8"] = _cram_rgb(v["word"])
                    v["consumers"] = consumers.get(s, [])
                    line = int(s.split("/")[0])
                    v["auto_protected"] = line in scene["policy"]["auto_protected_lines"]
                    v["manual_editable"] = _pr.authorize(scene, s, "manual", res.leases,
                                                         "event" if s in res.leases else "static") is None
                    v["inherited_line"] = str(line) in scene["inherit_lines"]
                dup = _pr.visible_duplicates(prof, sid, gid, {"sunset": sunset, "state": state})
                notes = []
                try:
                    notes = _pr.check_black(prof, res, _COLORS)
                except _pr.ProfileError as e:
                    notes = ["OPAQUE-BLACK VIOLATION: " + m for m in e.errors]
                bindings = {bid: {k: bind[bid][k] for k in ("family", "use", "line", "index_map", "status",
                                                             "source_code", "source_bank", "opaque_pens",
                                                             "transparent_pens", "payload")}
                                 | {k: bind[bid][k] for k in ("exception", "equivalence", "source_decision") if k in bind[bid]}
                            for bid in sorted(set(res.assignments.values()))}
                return self._s(200, json.dumps({
                    "scene": sid, "geography": gid, "sunset": res.sunset, "state": state,
                    "words": res.words, "cram_sha256": res.cram_sha256, "slots": res.slots,
                    "assignments": res.assignments, "leases": res.leases, "bindings": bindings,
                    "visible_duplicates": dup, "notes": notes, "sha256": lp.sha256}).encode())
            if path == "/api/progressive/subscribers":
                slot = q.get("slot", [""])[0]
                geo = ext["scenes"][sid]["geographies"][gid]
                val = geo["tpl"].get(slot)
                if sunset and slot in (geo["sunset"].get(sunset) or {}).get("tpl", {}):
                    val = geo["sunset"][sunset]["tpl"][slot]
                if state in geo["animation"] and slot in geo["animation"][state]:
                    val = geo["animation"][state][slot]
                shared_id = val[1:] if isinstance(val, str) and val.startswith("@") else None
                subs = _pr.shared_subscribers(prof, shared_id) if shared_id else []
                line = int(slot.split("/")[0])
                donor = ext["scenes"][sid]["inherit_lines"].get(str(line))
                return self._s(200, json.dumps({
                    "slot": slot, "value": val, "shared_id": shared_id, "subscribers": subs,
                    "geographies": sorted({s["geography"] for s in subs}),
                    "donor_chain": donor, "donor_subscribers": _pr.donor_subscribers(prof, donor[-1], line) if donor else [],
                    "consumers": _pr.slot_consumers(prof, sid, gid, slot, sunset, state),
                    "owner": geo["leases"].get(slot, "static")}).encode())
            if path == "/api/progressive/render":
                res = _pr.resolve(prof, sid, gid, sunset, state)
                z = max(1, min(16, int(q.get("z", ["4"])[0])))
                if "binding" in q:
                    b = ext["bindings"][q["binding"][0]]
                    return self._png(_render_binding(b, res, z), as_json)
                scene = ext["scenes"][sid]
                uid = q.get("usage", [""])[0]
                entry = (scene.get("sprite_assignments") or {}).get(uid)
                if entry is None and uid in (scene.get("sprite_samples") or {}):
                    entry = scene["sprite_samples"][uid]["pieces"]
                if entry is None:
                    return self._err(404, "unknown sprite usage %s" % uid)
                return self._png(_render_pieces(entry, ext["bindings"], res, z), as_json)
            if path == "/api/progressive/sprite":
                # PROMT-ID-0312: one assembled sprite facing as raw source pens + per-piece binding and the
                # arcade bank colours, so the unified sprite workspace draws arcade AND Genesis views from
                # the same geometry and can pixel-pick a source pen -> Test 3.0 line/index exactly.
                scene = ext["scenes"][sid]
                uid = q.get("usage", [""])[0]
                entry = (scene.get("sprite_assignments") or {}).get(uid)
                if entry is None and uid.startswith("audit:"):    # PROMT-ID-0315: not mapped in Test 3.0 yet
                    m = _re.match(r"PAL-R(\d+)-", sid)
                    rnd = int(m.group(1)) if m else 3
                    try:
                        fd = _sfa.unmapped_frame(sid, uid, lambda bank: _arcade_round_palette(rnd, bank & 0xF) if 0x30 <= bank <= 0x3F else None)
                    except _pr.ProfileError as e:
                        return self._err(404, str(e))
                    return self._s(200, json.dumps(fd).encode())
                if entry is None:
                    return self._err(404, "unknown sprite usage %s" % uid)
                m = _re.match(r"PAL-R(\d+)-", sid)
                return self._s(200, json.dumps(_sprite_frame(entry, ext["bindings"], int(m.group(1)) if m else 1)).encode())
            return self._err(404, "nf")
        except _pr.ProfileError as e:
            return self._err(422, str(e), errors=e.errors)
        except (KeyError, ValueError) as e:
            return self._err(400, "bad request: %s" % e)

    def log_message(self, *a):
        pass


_LV = [0, 36, 73, 109, 146, 182, 219, 255]   # same Genesis level table as app.js
_PROFILE_CACHE = {}
_PIXEL_CACHE = {}


def _cached_profile(path):
    """Strictly-loaded profile, re-read whenever the file's identity (mtime/size/inode) changes.
    Callers that mutate must deep-copy (plan_edit and branch_v2 already do)."""
    st = os.stat(path)
    key = (st.st_mtime_ns, st.st_size, st.st_ino)
    hit = _PROFILE_CACHE.get(path)
    if hit and hit[0] == key:
        return hit[1]
    lp = _pr.load_profile(path)
    _PROFILE_CACHE[path] = (key, lp)
    return lp


def _indexed_pixels(b):
    key = (b["family"], b["source_code"], b["payload"])
    px = _PIXEL_CACHE.get(key)
    if px is None:
        px = _PIXEL_CACHE[key] = _GFX.indexed_pixels(b)
    return px


def _cram_rgb(word):
    w = int(word, 16)
    return [_LV[(w >> 1) & 7], _LV[(w >> 5) & 7], _LV[(w >> 9) & 7]]


def _publish_profile(pid, profile):
    """Atomically publish a validated v2 profile, then its manifest entry (sha/schema/revision)."""
    data = _pr.canonical_bytes(_pr.strip_decoration(profile))
    _pr.atomic_write_bytes(os.path.join(POLICY_DIR, pid + ".json"), data)
    sha = _pr.sha256(data)
    mpath = os.path.join(POLICY_DIR, "profile_manifest.json")
    man = loadj(mpath, {"profiles": []})
    entries = {p["profile_id"]: p for p in man.get("profiles", [])}
    prev = entries.get(pid, {})
    entries[pid] = {"profile_id": pid, "display_name": profile.get("display_name", pid),
                    "parent": profile.get("parent"), "schema": profile.get("schema"),
                    "purpose": (profile.get("progressive") or {}).get("purpose"),
                    "sha256": sha, "modified": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "revision": prev.get("revision", 0) + 1}
    man["profiles"] = list(entries.values())
    _pr.atomic_write_bytes(mpath, (json.dumps(man, indent=1) + "\n").encode())
    return sha


def _v2_view(lp):
    """GET view: the STORED profile bytes' content plus clearly separated decoration (never saved)."""
    view = dict(lp.profile)
    view["schema_stored"] = lp.schema
    view["schema_normalized"] = lp.schema if lp.kind == "v2" else None
    view["_v2"] = {"base_sha256": lp.sha256, "kind": lp.kind, "read_only": lp.read_only, "notes": lp.notes,
                   "purpose": (lp.profile.get("progressive") or {}).get("purpose"),
                   "automatic_operations": "disabled for palette-profile/v2 (minimum release)",
                   "decoration_keys": sorted(_pr.DECORATION_KEYS)}
    return view


def _scene_summary(scene):
    geos = {}
    for gid, geo in sorted(scene["geographies"].items()):
        geos[gid] = {"sunset_rows": sorted(geo["sunset"], key=int), "states": _pr.geography_states(geo),
                     "leases": geo["leases"], "activation": geo["activation"],
                     "assignments": len(geo["assignments"]),
                     "residency": {k: geo["residency"][k] for k in ("preload", "retain", "release")}}
    return {"geographies": geos, "policy": scene["policy"], "original_events": scene["original_events"],
            "inherit_lines": scene["inherit_lines"], "context_chain": scene["context_chain"],
            "lifecycle": scene["lifecycle"], "coverage": scene["coverage"],
            "pending_allocations": scene["pending_allocations"],
            "provisional_bindings": scene["provisional_bindings"],
            "sprite_usages": sorted(scene.get("sprite_assignments") or {}) or sorted(scene.get("sprite_samples") or {}),
            "sprite_usage_kind": "sprite_assignments" if scene.get("sprite_assignments") else "sprite_samples (reference)"}


def _render_binding(b, res, z):
    """Effective preview of one binding: offline indexed pixels coloured by the RESOLVED line words."""
    px = _indexed_pixels(b)
    n = 16 if b["family"] == "sprite" else 8
    line = res.line(b["line"])
    W = H = n * z + 2
    rows = [[30, 30, 38] * W for _ in range(H)]
    for y in range(n):
        for x in range(n):
            v = px[y * n + x]
            if v:
                c = _cram_rgb(line[v])
                for dy in range(z):
                    r = rows[1 + y * z + dy]
                    for dx in range(z):
                        r[(1 + x * z + dx) * 3:(1 + x * z + dx) * 3 + 3] = c
    return png(W, H, rows)


def _render_pieces(pieces, bindings, res, z):
    """Effective sprite composite: existing piece order/geometry/flips, each piece on its binding's
    line through its index map.  The first piece is drawn last (highest SAT priority on top)."""
    if not pieces:
        return png(2, 2, [[30, 30, 38] * 2 for _ in range(2)])
    minx = min(p["x"] for p in pieces); miny = min(p["y"] for p in pieces)
    W = (max(p["x"] for p in pieces) + 16 - minx) * z + 2
    H = (max(p["y"] for p in pieces) + 16 - miny) * z + 2
    rows = [[30, 30, 38] * W for _ in range(H)]
    for p in reversed(pieces):
        b = bindings[p["binding"]]
        px = _indexed_pixels(b)
        line = res.line(b["line"])
        ox = (p["x"] - minx) * z + 1; oy = (p["y"] - miny) * z + 1
        for y in range(16):
            sy = 15 - y if p["flip_y"] else y
            for x in range(16):
                sx = 15 - x if p["flip_x"] else x
                v = px[sy * 16 + sx]
                if v:
                    c = _cram_rgb(line[v])
                    for dy in range(z):
                        r = rows[oy + y * z + dy]
                        for dx in range(z):
                            r[(ox + x * z + dx) * 3:(ox + x * z + dx) * 3 + 3] = c
    return png(W, H, rows)


def _sprite_frame(pieces, bindings, rnd):
    """PROMT-ID-0312: geometry of one Test 3.0 sprite facing at 1x.  `owner[y*w+x]` = 1 + piece index of the
    topmost opaque piece (0 = empty), `pen[...]` = its raw source pen.  Each piece carries its binding's
    Genesis line/index map and its ARCADE bank colours (per-round 0x3BA88 -> 0x4FD02 table, effective bank
    0x30 + nibble - the same decode the Bestiary and the R1-R3 rosters use).  No colour is invented here."""
    if not pieces:
        return {"w": 0, "h": 0, "owner": [], "pen": [], "pieces": []}
    minx = min(p["x"] for p in pieces); miny = min(p["y"] for p in pieces)
    W = max(p["x"] for p in pieces) + 16 - minx
    H = max(p["y"] for p in pieces) + 16 - miny
    owner = [0] * (W * H); pen = [0] * (W * H)
    out, pal_cache = [], {}
    for n, p in enumerate(pieces):
        b = bindings[p["binding"]]
        bank = int(b["source_bank"])
        if 0x30 <= bank <= 0x3F:
            if bank not in pal_cache:
                pal_cache[bank] = _arcade_round_palette(rnd, bank & 0xF)
            apal = pal_cache[bank]
        else:
            apal = None
        out.append({"binding": p["binding"], "use": b["use"], "line": b["line"], "index_map": b["index_map"],
                    "opaque_pens": b["opaque_pens"], "transparent_pens": b["transparent_pens"],
                    "status": b["status"], "source_code": b["source_code"], "source_bank": bank,
                    "arcade_palette": apal, "x": p["x"] - minx, "y": p["y"] - miny,
                    "flip_x": p["flip_x"], "flip_y": p["flip_y"]})
    for n in range(len(pieces) - 1, -1, -1):          # first piece drawn last (highest SAT priority on top)
        p, b = pieces[n], bindings[pieces[n]["binding"]]
        src = _GFX.source_pixels(b)
        opaque = set(b["opaque_pens"])
        ox = p["x"] - minx; oy = p["y"] - miny
        for y in range(16):
            sy = 15 - y if p["flip_y"] else y
            for x in range(16):
                sx = 15 - x if p["flip_x"] else x
                v = src[sy * 16 + sx]
                if v and v in opaque:
                    k = (oy + y) * W + ox + x
                    owner[k] = n + 1; pen[k] = v
    return {"w": W, "h": H, "round": rnd, "owner": owner, "pen": pen, "pieces": out}


def _active_profile():
    """Load the profile currently marked active (PROMT-ID-0158): occupancy/consumption derive from the
    LIVE loaded profile, not a frozen manifest snapshot (PALTOOL-014/027)."""
    man = loadj(os.path.join(POLICY_DIR, "profile_manifest.json"), {"active": "baseline_current"})
    pid = man.get("active", "baseline_current")
    pol = loadj(os.path.join(POLICY_DIR, pid + ".json"), default_profile(pid))
    return _backfill_policy(pol)


def _profile_for(q):
    """Load the profile named by the `p` query param, else the active profile. This is what makes
    occupancy/line-release reflect the CURRENTLY LOADED/EDITED profile (PALTOOL-014)."""
    pid = (q.get("p", [None])[0] or q.get("profile", [None])[0])
    if not pid:
        return _active_profile()
    return _backfill_policy(loadj(os.path.join(POLICY_DIR, pid + ".json"), default_profile(pid)))


_LIVE_KEYS_CACHE = None
def _live_usage_keys():
    """Set of live Composer usage keys (map_key/object_id/usage_id) for the graphics-resource join
    (PALTOOL-017). Cached; the usage set is static for a server run."""
    global _LIVE_KEYS_CACHE
    if _LIVE_KEYS_CACHE is None:
        keys = set()
        for u in build_usages(sprite_bank_colors()):
            for k in (u.get("map_key"), u.get("object_id"), u.get("usage_id")):
                if k:
                    keys.add(k)
        _LIVE_KEYS_CACHE = keys
    return _LIVE_KEYS_CACHE


def default_profile(pid):
    # NEW profiles use the independent profile schema palette-profile/v1 (PALTOOL-023). Legacy v0.4
    # profiles still LOAD unchanged (normalized in memory by _backfill_policy); only newly created
    # defaults/fallbacks carry the current schema. 4 target lines; Line 2 reserved for Layer B.
    return {"profile_id": pid, "display_name": pid if pid != "baseline_current" else "Baseline (immutable)",
            "parent": None if pid == "baseline_current" else "baseline_current",
            "immutable": pid == "baseline_current", "schema": _jm.PROFILE_SCHEMA,
            "target_palette_lines": [[None] * 16 for _ in range(4)],  # each entry = "0xNNN" CRAM or None
            "usage_palette_mappings": {},  # sprite usage_id -> {line, index_map:{src_index: target_index}}
            "plane_usage_palette_mappings": {},  # Layer-A usage_id (LA-NNNN) -> {line, index_map}
            "context_palette_packages": {},  # segment/context -> package metadata
            "context_policies": {},  # stable context id -> {tpl:{line:{index:cram}}} context-scoped color overrides
            "reserved_lines": list(RESERVED_LINES),  # editor-protected CRAM lines
            "line_owners": LINE_OWNERS,             # ownership/protection (NOT a replacement Layer-B palette)
            "object_labels": {}}


def _backfill_policy(pol):
    """Backward-compatible load: inject V0.4 protection/plane fields into an older saved profile in memory only
    (never rewrites the stored file). Preserves all existing sprite work (Line 0, usage_palette_mappings)."""
    pol.setdefault("plane_usage_palette_mappings", {})
    pol.setdefault("context_palette_packages", {})
    pol.setdefault("context_policies", {})
    pol["reserved_lines"] = list(RESERVED_LINES)   # protection is server-authoritative, always enforced
    pol["line_owners"] = LINE_OWNERS
    pol["line2_display"] = _layer_b_display()      # read-only arcade Layer-B colors for Line 2 display
    # PROMT-ID-0156 §21/§22: normalize the schema label IN MEMORY ONLY. A legacy `v0.4` profile keeps
    # its stored schema untouched (the file is never rewritten just by loading); we surface the new
    # independent profile-schema identifier alongside it so the UI can version correctly.
    pol["schema_stored"] = pol.get("schema", _aa.LEGACY_PROFILE_SCHEMA)
    pol["schema_normalized"] = _aa.PROFILE_SCHEMA
    return pol


_LB_DISPLAY = None
def _layer_b_display():
    """Read-only arcade Layer-B (Line 2) colors for DISPLAY only (the profile stores Line 2 as null because
    it is arcade-runtime/time-of-day). Captured arcade palette RAM 0x200000 bank 0x001 via
    tools/mame/scripts/arcade_layera_palette_dump.lua. Returns {cram:[16], animated_indices:[...]} or None."""
    global _LB_DISPLAY
    if _LB_DISPLAY is None:
        d = loadj(os.path.join(CORP, "layer_b_display_palette.json"), None)
        _LB_DISPLAY = ({"cram": d.get("cram"), "rgb8": d.get("rgb8"),
                        "animated_indices": d.get("animated_indices", []),
                        "frames": d.get("frames"), "cram_by_frame": d.get("cram_by_frame")}
                       if d and d.get("cram") else False)
    return _LB_DISPLAY or None


def ensure_baseline():
    p = os.path.join(POLICY_DIR, "profile_manifest.json")
    if not os.path.exists(p):
        json.dump({"active": "baseline_current",
                   "profiles": [{"profile_id": "baseline_current", "display_name": "Baseline (immutable)",
                                 "parent": None, "immutable": True, "revision": 0}]}, open(p, "w"), indent=1)


if __name__ == "__main__":
    import sys
    ensure_baseline()
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8770
    print("Palette Composer %s -> http://localhost:%d  (oracle READ-ONLY; appearance=%s)"
          % (_aa.APP_VERSION, port, _aa.APPEARANCE_MANIFEST_SCHEMA))
    ThreadingHTTPServer(("127.0.0.1", port), Hd).serve_forever()
