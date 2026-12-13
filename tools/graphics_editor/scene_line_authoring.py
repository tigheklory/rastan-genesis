#!/usr/bin/env python3
"""PROMT-ID-0326: line-level scene palette authoring for the Palette Composer (offline only).

Three batch operations, each planned on a deep copy, validated, checked with the real production
PC080SN consumer and returned as ONE proposal the editor applies atomically (one Undo):

  derive    Derive Scene Palette -> Line N.  Each arcade bank's distinct source colours are quantized to
            their nearest legal Genesis CRAM (distinct within the bank, so no source colours merge).  An
            exact existing colour on the line is reused; the rest go into AVAILABLE entries only (empty, or
            holding a colour no tile/sprite in scope reads, never a protected/animated entry), preferring
            the original arcade pen index.  A bank that does not fit is reported and left as it is.
  automap   Auto-map Current Scene -> Line N.  Maps graphics onto the line's EXISTING colours (pixel-
            weighted CIEDE2000 assignment, injective per tile so distinct colours stay distinct; opaque
            black only onto black).  Palette words never change.
  move      Move Arcade Bank -> Line N = derive or automap restricted to one bank, replacing that bank's
            current mappings (it is the explicit request to move it).

Two authoring models, never mixed:
  * legacy stages (R1/R2 and the stages without a Test 3.0 configuration): the existing per-stage context
    (context_policies[scene].tpl / plane_usage_palette_mappings).  ``place_banks``/``assign_existing`` are
    the shared algorithms; the client measures the stage's effective line and consumers exactly as the
    rest of the legacy editor does and this module returns the placement.
  * progressive stages (Test 3.0 scenes in profile["progressive"]): ``plan_progressive`` works on the
    selected configuration.  Colours are written to every configuration that currently shows the same
    words on that line (the configurations sharing that palette line), only where the entry is not leased
    to a runtime writer (sunset/waterfall/fire).  A tile's new mapping is applied in every one of those
    configurations whose current encoding equals the selected one and whose colours match, so a shared
    (code, bank) keeps one encoding.  Lines the scene policy protects from automatic operations (R3-S1:
    the Round-1-linked Lines 0/1 that carry Rastan and the sprites) are refused.

Never runs on the Genesis; never changes the producers.
"""
from __future__ import annotations

import copy
import json
import os
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

import profile_resolution as _pr

ROOT = Path(__file__).resolve().parents[2]
COMPILER_DIR = ROOT / "tools/translation"
PC080SN = ROOT / "build/regions/pc080sn.bin"
LV3 = [0, 36, 73, 109, 146, 182, 219, 255]
# Stages whose Layer-A authoring a build producer reads today (compile_pc080sn_genesis.AuthoredLayerA.SCENES
# plus the Test 3.0 progressive scene).  Read from the producer itself so this never drifts.


class LineError(ValueError):
    pass


# ------------------------------------------------------------------------------------------ colour math
def _lab(rgb):
    def f(c):
        c /= 255.0
        return ((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92
    r, g, b = (f(float(v)) for v in rgb)
    X = (r * 0.4124 + g * 0.3576 + b * 0.1805) / 0.95047
    Y = r * 0.2126 + g * 0.7152 + b * 0.0722
    Z = (r * 0.0193 + g * 0.1192 + b * 0.9505) / 1.08883
    g2 = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    fx, fy, fz = g2(X), g2(Y), g2(Z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def de00(a, b):
    import math
    L1, a1, b1 = _lab(a)
    L2, a2, b2 = _lab(b)
    C1, C2 = math.hypot(a1, b1), math.hypot(a2, b2)
    Cb = (C1 + C2) / 2
    G = 0.5 * (1 - math.sqrt(Cb ** 7 / (Cb ** 7 + 25 ** 7)))
    a1p, a2p = a1 * (1 + G), a2 * (1 + G)
    C1p, C2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
    h = lambda x, y: (math.degrees(math.atan2(y, x)) + 360) % 360
    h1, h2 = h(a1p, b1), h(a2p, b2)
    dLp, dCp = L2 - L1, C2p - C1p
    dhp = 0.0
    if C1p * C2p:
        dhp = h2 - h1
        dhp = dhp - 360 if dhp > 180 else dhp + 360 if dhp < -180 else dhp
    dHp = 2 * math.sqrt(C1p * C2p) * math.sin(math.radians(dhp / 2))
    Lbp, Cbp = (L1 + L2) / 2, (C1p + C2p) / 2
    hbp = h1 + h2
    if C1p * C2p and abs(h1 - h2) > 180:
        hbp += 360 if h1 + h2 < 360 else -360
    hbp /= 2
    T = (1 - 0.17 * math.cos(math.radians(hbp - 30)) + 0.24 * math.cos(math.radians(2 * hbp))
         + 0.32 * math.cos(math.radians(3 * hbp + 6)) - 0.20 * math.cos(math.radians(4 * hbp - 63)))
    dTh = 30 * math.exp(-(((hbp - 275) / 25) ** 2))
    Rc = 2 * math.sqrt(Cbp ** 7 / (Cbp ** 7 + 25 ** 7))
    Sl = 1 + (0.015 * (Lbp - 50) ** 2) / math.sqrt(20 + (Lbp - 50) ** 2)
    Sc, Sh = 1 + 0.045 * Cbp, 1 + 0.015 * Cbp * T
    Rt = -math.sin(math.radians(2 * dTh)) * Rc
    return math.sqrt((dLp / Sl) ** 2 + (dCp / Sc) ** 2 + (dHp / Sh) ** 2 + Rt * (dCp / Sc) * (dHp / Sh))


def cram_rgb(word):
    w = int(word, 16) if isinstance(word, str) else int(word)
    return [LV3[(w >> 1) & 7], LV3[(w >> 5) & 7], LV3[(w >> 9) & 7]]


def xbgr_rgb(word):
    w = int(word, 16) if isinstance(word, str) else int(word)
    return [((v << 3) | (v >> 2)) for v in (w & 31, (w >> 5) & 31, (w >> 10) & 31)]


@lru_cache(maxsize=4096)
def _ranked_crams(rgb):
    out = []
    for B in range(8):
        for G in range(8):
            for R in range(8):
                out.append((de00(rgb, (LV3[R], LV3[G], LV3[B])), "0x%04X" % ((B << 9) | (G << 5) | (R << 1))))
    out.sort()
    return tuple(out)


def nearest_cram(rgb, taken=()):
    """Closest legal Genesis CRAM by CIEDE2000, skipping ``taken`` (keeps a bank's distinct colours distinct)."""
    for _, c in _ranked_crams(tuple(int(v) for v in rgb)):
        if c not in taken:
            return c
    return "0x0000"


def hungarian(cost):
    """Square min-cost assignment (rows -> columns).  n <= 15 here."""
    n = len(cost)
    INF = float("inf")
    u, v, p, way = [0.0] * (n + 1), [0.0] * (n + 1), [0] * (n + 1), [0] * (n + 1)
    for i in range(1, n + 1):
        p[0], j0 = i, 0
        minv, used = [INF] * (n + 1), [False] * (n + 1)
        while True:
            used[j0] = True
            i0, delta, j1 = p[j0], INF, 0
            for j in range(1, n + 1):
                if not used[j]:
                    cur = cost[i0 - 1][j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j], way[j] = cur, j0
                    if minv[j] < delta:
                        delta, j1 = minv[j], j
            for j in range(n + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if not j0:
                break
    out = [0] * n
    for j in range(1, n + 1):
        if p[j]:
            out[p[j] - 1] = j - 1
    return out


# ------------------------------------------------------------------------------------------ shared algorithms
def place_banks(banks, words, available, *, exclusive=None, forbid=()):
    """Line-aware colour placement (the Derive algorithm, used by both authoring models).

    banks      ordered [(bank_key, {pen: rgb})] — priority order (most screen coverage first)
    words      16 current words of the destination line (None = empty); entry 0 is never a target
    available  entries the operation may (re)write: empty or unread by anything in scope
    exclusive  {bank_key: set(entries)} entries read ONLY by that bank's re-planned graphics (released to it)
    forbid     entries never used at all (animated/leased to a runtime writer)
    An entry already showing exactly the quantized colour is reused (its word does not change, so every
    other reader is unaffected).  Returns (placements, new_words, written); placements[bank] =
    {status, map{pen:entry}, reused, added, reason}; ``written`` = {entry: cram} this pass sets.
    """
    words = list(words)
    forbid = set(forbid) | {0}
    free = {e for e in available if 1 <= e <= 15 and e not in forbid}
    exclusive = {k: set(v) - forbid for k, v in (exclusive or {}).items()}
    written, out, locked = {}, {}, set()      # locked = entries read by a bank already placed this pass
    for bank, pens in banks:
        taken, crams = set(), {}
        for pen in sorted(pens):
            c = nearest_cram(pens[pen], taken)
            taken.add(c)
            crams[pen] = c
        pool = sorted((free | (exclusive.get(bank, set()) - locked)) - locked)
        mp, used = {}, set()
        for pen in sorted(crams):             # 1. exact reuse of a colour already on the line
            hit = sorted((e for e in range(1, 16) if e not in forbid and e not in used and words[e] == crams[pen]),
                         key=lambda e: (e != pen, e))
            if hit:
                mp[pen] = hit[0]
                used.add(hit[0])
        need = [p for p in sorted(crams) if p not in mp]
        cand = [e for e in pool if e not in used]
        if len(need) > len(cand):
            out[bank] = {"status": "blocked", "map": {}, "reused": 0, "added": {},
                         "needs_new": len(need), "available": len(cand),
                         "reason": "needs %d new entr%s, %d available on this line" %
                                   (len(need), "y" if len(need) == 1 else "ies", len(cand))}
            continue
        for pen in list(need):                # 2. keep the original arcade pen index where possible
            if pen in cand:
                mp[pen] = pen
                cand.remove(pen)
                need.remove(pen)
        for pen in need:                      # 3. remaining available entries, lowest first
            mp[pen] = cand.pop(0)
        added = {}
        for pen, e in mp.items():
            if words[e] != crams[pen]:
                added[e] = words[e] = written[e] = crams[pen]
            locked.add(e)
            free.discard(e)
        out[bank] = {"status": "placed", "map": {str(p): e for p, e in sorted(mp.items())},
                     "reused": len(mp) - len(added), "added": {str(e): c for e, c in sorted(added.items())}}
    return out, words, written


def assign_existing(pens, words, targets, black_pens=()):
    """Auto-map one tile onto existing colours.  pens = [(pen, rgb, pixels)].  Injective; an opaque-black
    pen may only use a black entry.  Returns (index_map, mean_de, worst_de) or (None, reason)."""
    tg = [(e, cram_rgb(words[e]), words[e]) for e in sorted(targets) if 1 <= e <= 15 and words[e]]
    if len(pens) > len(tg):
        return None, "needs %d colours, the line has %d usable" % (len(pens), len(tg))
    black = set(black_pens)
    if black and sum(1 for _, _, w in tg if w == "0x0000") < len(black):
        return None, "opaque-black pen(s) %s need a black entry on this line" % sorted(black)
    n = len(tg)
    BIG = 1e9
    cost = []
    for r in range(n):
        row = []
        for c in range(n):
            if r >= len(pens):
                row.append(0.0)
                continue
            pen, rgb, px = pens[r]
            if pen in black and tg[c][2] != "0x0000":
                row.append(BIG)
            else:
                row.append(max(1, px) * de00(rgb, tg[c][1]))
        cost.append(row)
    asg = hungarian(cost)
    im, des = {}, []
    for r in range(len(pens)):
        if cost[r][asg[r]] >= BIG:
            return None, "opaque-black pen %d has no free black entry" % pens[r][0]
        im[str(pens[r][0])] = tg[asg[r]][0]
        des.append(de00(pens[r][1], tg[asg[r]][1]))
    return im, (round(sum(des) / len(des), 2) if des else 0.0), (round(max(des), 2) if des else 0.0)


# ------------------------------------------------------------------------------------------ producer check
def _compiler():
    if str(COMPILER_DIR) not in sys.path:
        sys.path.insert(0, str(COMPILER_DIR))
    import compile_pc080sn_genesis as c   # noqa: E402
    return c


def producer_layera_scenes():
    """Stages whose Layer-A authoring the production compiler reads (its own SCENES table)."""
    return [ctx for ctx, _, _ in _compiler().AuthoredLayerA.SCENES]


def producer_check(profile):
    """Run the real production Layer-A consumer (compile_pc080sn_genesis.AuthoredLayerA, the class the Makefile's
    --authoring-profile build uses) on this working copy in a temporary folder.  A Test 3.0 copy is checked under
    the production identity so the progressive (R3-S1) consumer runs too.  Never touches the live profiles."""
    comp = _compiler()
    prof = _pr.strip_decoration(copy.deepcopy(profile))
    if prof.get("progressive"):
        prof["profile_id"] = _pr.PRODUCTION_PROFILE_ID
    with tempfile.TemporaryDirectory(prefix="p0326_consumer_") as td:
        path = Path(td) / (prof.get("profile_id", "profile") + ".json")
        path.write_bytes(_pr.canonical_bytes(prof))
        try:
            model = comp.AuthoredLayerA(path, PC080SN.read_bytes())
        except SystemExit as e:
            return {"ok": False, "error": str(e), "consumer": "compile_pc080sn_genesis.AuthoredLayerA"}
        except Exception as e:      # noqa: BLE001 — report, never crash the editor
            return {"ok": False, "error": "%s: %s" % (type(e).__name__, e), "consumer": "compile_pc080sn_genesis.AuthoredLayerA"}
    return {"ok": True, "consumer": "compile_pc080sn_genesis.AuthoredLayerA",
            "mapped_legacy_uses": model.mapped, "unmapped_legacy_uses": model.unmapped,
            "authored_patterns": len(model.synthetic_patterns), "progressive_cave_bindings": len(model.cave_a),
            "progressive_checked": bool(prof.get("progressive"))}


# ------------------------------------------------------------------------------------------ progressive model
def _rows(geo):
    return sorted(geo["sunset"], key=int) if geo["sunset"] else [None]


def _configs_of(scene, gid):
    geo = scene["geographies"][gid]
    return [(row, st) for row in _rows(geo) for st in _pr.geography_states(geo)]


def _use_bank(use):
    parts = use.split("/")
    return parts[2] if len(parts) >= 3 else None


def _tile_pens(gfx, colors, b):
    """[(pen, rgb, pixels)] of a terrain binding's opaque pens from the immutable source + arcade colours."""
    px = gfx.tile_pixels(b["source_code"])
    out, black = [], []
    for pen in sorted(b["opaque_pens"]):
        w = colors.terrain_color(b["source_bank"], pen)
        if w is None:
            raise LineError("no original arcade colour evidence for bank 0x%03X pen %d" % (b["source_bank"], pen))
        out.append((pen, xbgr_rgb(w), px.count(pen)))
        if int(w, 16) == 0:
            black.append(pen)
    return out, black


def plan_progressive(profile, sid, gid, row, state, line, op, *, bank=None, replace=False,
                     existing_only=False, colors=None, gfx=None, family="A"):
    colors = colors or _pr.ArcadeColorSource()
    gfx = gfx or _pr.SourceGraphics()
    ext = profile["progressive"]
    if sid not in ext["scenes"]:
        raise LineError("unknown progressive stage %s" % sid)
    scene = ext["scenes"][sid]
    if gid not in scene["geographies"]:
        raise LineError("unknown configuration %s" % gid)
    pol = scene["policy"]
    if line in pol["auto_protected_lines"] or str(line) in scene["inherit_lines"]:
        raise LineError("Line %d is protected from automatic operations in this stage (%s). Map onto it "
                        "manually, or choose Line %s." % (line, "linked to Round 1; carries Rastan and the sprites"
                                                          if str(line) in scene["inherit_lines"] else "scene policy",
                                                          " or ".join(str(l) for l in range(4) if l not in
                                                                      pol["auto_protected_lines"] and str(l) not in scene["inherit_lines"])))
    if op not in ("derive", "automap", "move"):
        raise LineError("unknown operation %r" % op)
    if op == "move" and not bank:
        raise LineError("choose the arcade bank to move")
    B = ext["bindings"]
    sel = _pr.resolve(profile, sid, gid, row, state)
    sel_words = sel.line(line)
    sel_leased = {int(s.split("/")[1]) for s in sel.leases if s.startswith("%d/" % line)}

    # configurations sharing this palette line: same words on every entry neither side leases
    res = {}
    for g in scene["geographies"]:
        res[g] = [_pr.resolve(profile, sid, g, r, s) for r, s in _configs_of(scene, g)]
    group, outside = [], []
    for g, rs in res.items():
        r0 = rs[0]
        lg = {int(s.split("/")[1]) for s in r0.leases if s.startswith("%d/" % line)}
        common = [i for i in range(1, 16) if i not in lg and i not in sel_leased]
        if g == gid or (common and all(r0.line(line)[i] == sel_words[i] for i in common)):
            group.append(g)
        else:
            outside.append(g)
    leased_in = {g: {int(s.split("/")[1]) for s in res[g][0].leases if s.startswith("%d/" % line)} for g in group}
    # an entry animated (leased to a runtime writer) in ANY configuration sharing this line is never a target:
    # a tile mapped onto it would change colour with the sunset / waterfall / fire there.
    animated = set(sel_leased).union(*leased_in.values())

    # graphics in scope = the selected configuration's tiles of the family (optionally one bank)
    want = sorted(u for u, bid in sel.assignments.items()
                  if B[bid]["family"] == family and (bank is None or _use_bank(u) == bank))
    if not want:
        raise LineError("no %s graphics%s in this configuration" % ("Layer-A" if family == "A" else family,
                                                                   " on bank " + bank if bank else ""))
    protected_now = [u for u in want if B[sel.assignments[u]]["line"] in pol["auto_protected_lines"]]
    want = [u for u in want if u not in protected_now]
    on_line = [u for u in want if B[sel.assignments[u]]["line"] == line]
    if op == "move":
        plan = [u for u in want if B[sel.assignments[u]]["line"] != line] if not replace else list(want)
    elif replace:
        plan = list(want)
    else:
        plan = []                    # every graphic of a progressive configuration is mapped; nothing new
    # A tile keeps ONE encoding wherever it is drawn with that encoding (the production compiler requires a
    # stable (code, bank) encoding across the configurations it packages together).  So a tile is movable only
    # if every configuration using its current encoding shares this line's colours.
    split = {}
    for u in plan:
        cur = B[sel.assignments[u]]
        subs = sorted({g for g, rs in res.items() for r in rs
                       if r.assignments.get(u) and B[r.assignments[u]]["line"] == cur["line"]
                       and B[r.assignments[u]]["index_map"] == cur["index_map"]})
        out_subs = [g for g in subs if g not in group]
        if out_subs:
            split[u] = out_subs
    plan = [u for u in plan if u not in split]
    plan_set = set(plan)

    # who reads each entry of this line in the configurations sharing it
    readers = {i: set() for i in range(16)}
    for g in group:
        for r in res[g]:
            for u, bid in r.assignments.items():
                b = B[bid]
                if b["line"] != line:
                    continue
                for ix in b["index_map"].values():
                    if ix:
                        readers[int(ix)].add((g, u, bid))
        for key, bids in (scene.get("sprite_assignments") or {}).items():
            for bid in (bids if isinstance(bids, list) else [bids]):
                bid = bid.get("binding") if isinstance(bid, dict) else bid
                b = B.get(bid) if isinstance(bid, str) else None
                if b and b["line"] == line:
                    for ix in b["index_map"].values():
                        if ix:
                            readers[int(ix)].add((g, "sprite:" + key, bid))
    sel_bid = {u: sel.assignments[u] for u in plan}
    def replanned(reader):
        g, u, bid = reader
        return u in plan_set and B[bid]["line"] == B[sel_bid[u]]["line"] and B[bid]["index_map"] == B[sel_bid[u]]["index_map"]
    free = {i for i in range(1, 16) if i not in animated and not readers[i]}
    by_bank = {}
    for u in plan:
        by_bank.setdefault(_use_bank(u), []).append(u)
    exclusive = {}
    for bk, us in by_bank.items():
        us_set = set(us)
        exclusive[bk] = {i for i in range(1, 16) if i not in animated and readers[i]
                         and all(replanned(rd) and rd[1] in us_set for rd in readers[i])}

    # per-tile source colours
    pens_of, black_of = {}, {}
    for u in plan:
        pens_of[u], black_of[u] = _tile_pens(gfx, colors, B[sel_bid[u]])

    new_maps, banks_out, written = {}, [], {}
    words_after = list(sel_words)
    if op == "automap" or (op == "move" and existing_only):
        targets = [i for i in range(1, 16) if i not in animated and sel_words[i]]
        for bk in sorted(by_bank):
            ok = blk = 0
            reasons = []
            for u in by_bank[bk]:
                r = assign_existing(pens_of[u], sel_words, targets, black_of[u])
                if r[0] is None:
                    blk += 1
                    reasons.append(r[1])
                    continue
                new_maps[u] = {"line": line, "index_map": r[0], "mean_de": r[1], "worst_de": r[2]}
                ok += 1
            banks_out.append({"bank": bk, "status": "placed" if ok and not blk else "partial" if ok else "blocked",
                              "tiles": len(by_bank[bk]), "mapped": ok, "blocked": blk,
                              "reason": sorted(set(reasons))[0] if reasons else None})
    else:
        bank_pens = {}
        for bk, us in by_bank.items():
            d = {}
            for u in us:
                for pen, rgb, _ in pens_of[u]:
                    d.setdefault(pen, rgb)
            bank_pens[bk] = d
        order = sorted(bank_pens, key=lambda k: (-len(by_bank[k]), len(bank_pens[k]), k))
        placements, words_after, written = place_banks([(k, bank_pens[k]) for k in order], sel_words, free,
                                                       exclusive=exclusive, forbid=animated)
        for bk in order:
            pl = placements[bk]
            if pl["status"] == "placed":
                for u in by_bank[bk]:
                    im = {str(p): pl["map"][str(p)] for p, _, _ in pens_of[u]}
                    new_maps[u] = {"line": line, "index_map": im}
            banks_out.append({"bank": bk, "status": pl["status"], "tiles": len(by_bank[bk]),
                              "mapped": len(by_bank[bk]) if pl["status"] == "placed" else 0,
                              "blocked": 0 if pl["status"] == "placed" else len(by_bank[bk]),
                              "reused": pl.get("reused", 0), "added": pl.get("added", {}), "reason": pl.get("reason"),
                              "map": pl.get("map", {})})
        # opaque black must stay black (never transparency, never a colour)
        for u in list(new_maps):
            bad = [p for p in black_of[u] if words_after[new_maps[u]["index_map"][str(p)]] != "0x0000"]
            if bad:
                raise LineError("internal: opaque-black pen %s of %s would not be black" % (bad, u))

    # ---- apply to a deep copy
    after = copy.deepcopy(profile)
    aext = after["progressive"]
    ascene = aext["scenes"][sid]
    colour_geos = {}
    for e, w in sorted(written.items()):
        slot = "%d/%d" % (line, e)
        for g in group:
            if e in leased_in[g]:
                continue
            ascene["geographies"][g]["tpl"][slot] = w
            colour_geos.setdefault(g, []).append(e)
    # resolved words after the colour writes (to decide where each new mapping renders identically)
    after_words = {g: [_pr.resolve(after, sid, g, r, s).line(line) for r, s in _configs_of(ascene, g)] for g in group}
    tiles_changed, replaced, new_ids, kept_elsewhere = 0, 0, {}, []
    for u, nm in sorted(new_maps.items()):
        old_bid = sel_bid[u]
        old = B[old_bid]
        nb = copy.deepcopy(old)
        im = {str(k): int(v) for k, v in old["index_map"].items() if int(k) in old["transparent_pens"] or int(v) == 0}
        im.update({str(k): int(v) for k, v in nm["index_map"].items()})
        nb["index_map"] = dict(sorted(im.items(), key=lambda kv: int(kv[0])))
        nb["line"] = line
        nb.pop("source_decision", None)
        nb["status"] = "provisional"
        data = gfx.compile(nb)
        nb["payload"] = _pr.sha256(data)
        if nb["index_map"] == old["index_map"] and nb["line"] == old["line"]:
            continue
        nid = "%s/L%d/%s" % (nb["use"], line, nb["payload"][:12])
        if nid in aext["bindings"] and aext["bindings"][nid] != nb:
            nid = "%s/%s" % (nid, gid)
        aext["bindings"][nid] = nb
        aext["graphics"][nb["payload"]] = {"bytes": len(data), "layout": _pr.FAMILY_LAYOUT[nb["family"]]}
        used = sorted({int(v) for v in nb["index_map"].values() if int(v)})
        for g in group:
            geo = ascene["geographies"][g]
            cur = geo["assignments"].get(u)
            if cur is None:
                continue
            cb = B.get(cur) or aext["bindings"].get(cur)
            same_enc = cb and cb["line"] == old["line"] and cb["index_map"] == old["index_map"]
            renders = all(all(w[i] == words_after[i] for i in used) for w in after_words[g])
            if not same_enc or not renders:
                if same_enc:
                    kept_elsewhere.append({"configuration": g, "tile": u})
                continue
            geo["assignments"][u] = nid
            for sets in geo["residency"]["sets"].values():
                for k, m in enumerate(sets):
                    if m == cur:
                        sets[k] = nid
            for st in geo["sunset"].values():
                if st.get("assignments", {}).get(u) == cur:
                    st["assignments"][u] = nid
        new_ids[u] = nid
        tiles_changed += 1
        replaced += 1                 # every graphic of a progressive configuration already had a mapping
    _pr._prune_graphics(after)

    # ---- validate exactly like a save, then protect every other reader of a changed colour
    _pr.validate_v2(after, purpose="authoring", colors=colors)
    changes = _pr.write_set(profile, after)
    bch = _pr.binding_changes(profile, after)
    _pr.check_write_set(aext["scenes"], changes, bch, "auto", profile)
    for c in bch:
        if c["after"]:
            _pr.verify_binding_payload(c["after"], gfx)
    broken = []
    for c in changes:
        if "slot" not in c or c["scene"] != sid:
            continue
        ln, ix = _pr.slot_parts(c["slot"])
        ra = _pr.resolve(after, sid, c["geography"], c["sunset"], c["state"])
        for u, bid in ra.assignments.items():
            b = aext["bindings"][bid]
            if b["line"] == ln and ix in {int(v) for v in b["index_map"].values()} and bid not in new_ids.values():
                broken.append("%s %s reads changed entry %s" % (c["geography"], u, c["slot"]))
    if broken:
        raise LineError("the proposal would change colours other graphics still read: " + "; ".join(sorted(set(broken))[:6]))
    notes = []
    touched = {(c["scene"], c["geography"], c["sunset"], c["state"]) for c in changes if "slot" in c}
    for s2, g2, r2, st2 in sorted(touched, key=str):
        notes += _pr.check_black(after, _pr.resolve(after, s2, g2, r2, st2), colors)
    prod = producer_check(after)
    final_words = _pr.resolve(after, sid, gid, row, state).line(line)
    n_tiles = len(plan) + len(split)
    return {
        "model": "progressive", "operation": op, "scene": sid, "configuration": gid, "sunset": row, "state": state,
        "line": line, "bank": bank, "replace": bool(replace), "existing_only": bool(existing_only),
        "scope": {"kind": "bank" if bank else "configuration", "selected_configuration": gid,
                  "colour_configurations": group, "other_configurations": sorted(outside),
                  "note": "colours are written in every configuration that shows the same Line %d words; "
                          "mappings follow wherever the tile has the same current encoding and renders identically" % line},
        "line_before": sel_words, "line_after": final_words,
        "written": {str(e): w for e, w in sorted(written.items())},
        "protected_entries": sorted(animated),
        "protected_reason": {str(i): next((res[g][0].leases.get("%d/%d" % (line, i)) for g in group
                                            if "%d/%d" % (line, i) in res[g][0].leases), None) for i in sorted(animated)},
        "entries_read_by_others": sorted(i for i in range(1, 16) if readers[i] and i not in free),
        "banks": banks_out,
        "summary": {"tiles_considered": len(want), "tiles_planned": n_tiles, "tiles_mapped": len(new_maps),
                    "tiles_changed": tiles_changed, "replaced": replaced,
                    "tiles_unmapped": n_tiles - len(new_maps), "already_on_line": len(on_line),
                    "protected_line_tiles": len(protected_now), "colours_written": len(written),
                    "configurations_recoloured": len(colour_geos), "kept_elsewhere": len(kept_elsewhere),
                    "encoding_blocked": len(split)},
        "kept_elsewhere": kept_elsewhere[:40],
        "encoding_blocked": [{"tile": u, "also_in": v} for u, v in sorted(split.items())][:60], "write_set_size": len(changes), "binding_changes": len(bch),
        "notes": notes, "producer": prod, "profile": after,
    }


# ------------------------------------------------------------------------------------------ legacy stages
def plan_legacy(profile, la, tile_pixels, *, dest, scene, line, op, bank=None, replace=False, existing_only=False,
                words, effective_maps, sprite_entries=(), forbid=(), reuse_only=False, consumed=False,
                validate=None):
    """Plan one operation for a stage on the existing per-stage legacy model (context_policies[dest]).

    The editor supplies what its own resolver shows for the destination stage (identical to every other legacy
    panel): ``words`` = the 16 effective words of the line, ``effective_maps`` = the stage's effective Layer-A
    mappings {usage_id: {line, index_map}}, ``sprite_entries`` = entries of this line read by sprite mappings
    (Rastan, enemies; always protected), ``forbid`` = animated entries.  ``reuse_only`` = the line is
    arcade-controlled (Layer B): map onto its existing colours, never author.  Returns the proposal with the
    resulting profile; nothing is written here."""
    if op not in ("derive", "automap", "move"):
        raise LineError("unknown operation %r" % op)
    if op == "move" and not bank:
        raise LineError("choose the arcade bank to move")
    if reuse_only and op == "derive":
        raise LineError("Line %d is arcade-controlled here: its colours cannot be authored, only reused "
                        "(use Auto-map or Move Bank with existing colours)" % line)
    if reuse_only:
        existing_only = True
    usages = [u for u in la["usages"] if bank is None or u["palette_bank"] == bank]
    if not usages:
        raise LineError("no Layer-A graphics%s in %s" % (" on bank " + bank if bank else "", scene or "this stage"))
    eff = effective_maps or {}
    if op == "move" or replace:
        plan = list(usages)                  # explicit move / reorganization: these tiles are re-planned
    elif op == "derive":
        placed = {u["palette_bank"] for u in la["usages"] if u["usage_id"] in eff}
        plan = [u for u in usages if u["palette_bank"] not in placed]      # remaining banks only
    else:
        plan = [u for u in usages if u["usage_id"] not in eff]               # unmapped only
    plan_ids = {u["usage_id"] for u in plan}
    words = [None if (w in (None, "") ) else w for w in (list(words) + [None] * 16)[:16]]
    forbid = {int(e) for e in forbid} | {0}
    readers = {i: set() for i in range(16)}
    for uid, m in eff.items():
        if m and int(m.get("line", -1)) == line:
            for ix in (m.get("index_map") or {}).values():
                readers[int(ix)].add(uid)
    for e in sprite_entries:
        readers[int(e)].add("sprite")
    free = {i for i in range(1, 16) if i not in forbid and not readers[i]} if not reuse_only else set()
    by_bank = {}
    for u in plan:
        by_bank.setdefault(u["palette_bank"], []).append(u)
    exclusive = {bk: {i for i in range(1, 16) if i not in forbid and readers[i] and
                      readers[i] <= {u["usage_id"] for u in us}} for bk, us in by_bank.items()} if not reuse_only else {}
    pal = la["banks"]

    def pens(u):
        px = tile_pixels(u["tile_code"])
        bp = pal.get(u["palette_bank"]) or [[0, 0, 0]] * 16
        out = [(si, list(bp[si]) if si < len(bp) else [0, 0, 0], px.count(si)) for si in u["used_indices"]]
        return out, [si for si, rgb, _ in out if list(rgb) == [0, 0, 0]]

    new_maps, banks_out, written = {}, [], {}
    words_after = list(words)
    if existing_only or op == "automap":
        targets = [i for i in range(1, 16) if i not in forbid and words[i]]
        for bk in sorted(by_bank, key=lambda x: int(x, 16)):
            ok, reasons = 0, []
            for u in by_bank[bk]:
                pp, bl = pens(u)
                r = assign_existing(pp, words, targets, bl)
                if r[0] is None:
                    reasons.append(r[1])
                    continue
                new_maps[u["usage_id"]] = {"line": line, "index_map": r[0], "mean_de": r[1], "worst_de": r[2]}
                ok += 1
            banks_out.append({"bank": bk, "status": "placed" if ok == len(by_bank[bk]) else "partial" if ok else "blocked",
                              "tiles": len(by_bank[bk]), "mapped": ok, "blocked": len(by_bank[bk]) - ok,
                              "reason": sorted(set(reasons))[0] if reasons else None})
    else:
        area = {bk: sum(u.get("map_cell_count") or 1 for u in us) for bk, us in by_bank.items()}
        bank_pens = {}
        for bk, us in by_bank.items():
            d = {}
            for u in us:
                for si in u["used_indices"]:
                    bp = pal.get(bk) or [[0, 0, 0]] * 16
                    d.setdefault(si, list(bp[si]) if si < len(bp) else [0, 0, 0])
            bank_pens[bk] = d
        order = sorted(bank_pens, key=lambda k: (-area[k], len(bank_pens[k]), k))
        placements, words_after, written = place_banks([(k, bank_pens[k]) for k in order], words, free,
                                                       exclusive=exclusive, forbid=forbid)
        for bk in order:
            pl = placements[bk]
            if pl["status"] == "placed":
                for u in by_bank[bk]:
                    new_maps[u["usage_id"]] = {"line": line, "index_map": {str(si): pl["map"][str(si)] for si in u["used_indices"]}}
            banks_out.append({"bank": bk, "status": pl["status"], "tiles": len(by_bank[bk]),
                              "mapped": len(by_bank[bk]) if pl["status"] == "placed" else 0,
                              "blocked": 0 if pl["status"] == "placed" else len(by_bank[bk]),
                              "reused": pl.get("reused", 0), "added": pl.get("added", {}), "reason": pl.get("reason"),
                              "map": pl.get("map", {}), "screen_cells": area[bk]})
    # a re-planned tile that stays (blocked bank) keeps its entries: never overwrite them
    staying = {uid for uid in plan_ids if uid not in new_maps}
    clobbered = sorted({e for e in written if readers[e] & staying})
    if clobbered:
        raise LineError("internal: entries %s would change under tiles that keep their mapping" % clobbered)
    after = copy.deepcopy(profile)
    cp = after.setdefault("context_policies", {}).setdefault(dest, {})
    for e, w in sorted(written.items()):
        cp.setdefault("tpl", {}).setdefault(str(line), {})[str(e)] = w
    pm = cp.setdefault("plane_usage_palette_mappings", {})
    new_n = rep_n = same_n = 0
    for uid, nm in sorted(new_maps.items()):
        m = {"line": line, "index_map": {str(k): int(v) for k, v in sorted(nm["index_map"].items(), key=lambda kv: int(kv[0]))}}
        prev = eff.get(uid)
        if prev and int(prev.get("line", -1)) == line and {str(k): int(v) for k, v in (prev.get("index_map") or {}).items()} == m["index_map"]:
            same_n += 1
            continue
        if prev:
            rep_n += 1
        else:
            new_n += 1
        pm[uid] = m
    if validate:
        validate(after)
    prod = producer_check(after)
    return {
        "model": "legacy", "operation": op, "scene": scene, "dest": dest, "line": line, "bank": bank,
        "replace": bool(replace), "existing_only": bool(existing_only), "reuse_only": bool(reuse_only),
        "consumed_by_build": bool(consumed),
        "scope": {"kind": "bank" if bank else "stage", "stage_context": dest,
                  "note": "colours and mappings are written to this stage's own context only; other stages keep theirs"},
        "line_before": words, "line_after": words_after, "written": {str(e): w for e, w in sorted(written.items())},
        "protected_entries": sorted(e for e in forbid if e), "entries_read_by_others": sorted(i for i in range(1, 16) if readers[i] - plan_ids),
        "sprite_entries": sorted(int(e) for e in sprite_entries),
        "banks": banks_out,
        "summary": {"tiles_considered": len(usages), "tiles_planned": len(plan), "tiles_mapped": len(new_maps),
                    "new_mappings": new_n, "replaced": rep_n, "unchanged": same_n,
                    "tiles_unmapped": len(plan) - len(new_maps), "colours_written": len(written),
                    "already_mapped_skipped": len(usages) - len(plan)},
        "producer": prod, "profile": after,
    }
