"""PROMT-ID-0313 — family-level sprite palette authoring with scope inheritance, resolved OFFLINE into the
existing production data (no new profile format, no runtime inheritance).

The two existing build consumers already form the inheritance chain; this module only makes it explicit
and authorable:

  Entire game  = the legacy root ``usage_palette_mappings[<game key>]`` (one pen->index map + line per
                 family/bank).  gen_reindexed_pc090oj.resolve()/build_layout() bakes it into the
                 code-indexed base/variant cells that every stage uses.
  Subround     = the Test 3.0 scene's sprite bindings for that family + arcade bank
                 (PAL-R3-S1 only: gen_reindexed_pc090oj.append_scoped_sprites).  A piece whose compiled
                 bytes/line equal the game cell is omitted from the overlay ("inherited exact match"), so a
                 subround map equal to the game map IS inheritance in the ROM, not a copy.
  Component    = individual pieces (source code) of the family whose map differs from the family's
                 subround consensus (frame exceptions are the pieces of one frame).

  Round / Area = NOT consumable: no producer reads a per-round sprite decision (R1/R2 use the game map,
                 only R3-S1 has an overlay) and the 0607 overlay holds ONE mapping per (code, bank) for the
                 whole scene, so a per-area map would need runtime remapping or duplicate payloads.  These
                 scopes are reported unavailable with that reason; nothing stores them.

Family identity = the Test 3.0 ``use`` (e.g. ``enemy.field.family1``) joined to its game key through the
table the R3-S1 sprite bindings were originally inherited from (tools/graphics_optimizer/
evaluate_r3s1_inherited_sprite_palettes.py ACTORS), restricted to keys the game producer really consumes
(gen_reindexed_pc090oj.USAGE_UID) at that key's own bank (USAGE_BANK).  Pen semantics are never assumed
equal across banks: every decision is per (family, arcade bank).
"""
from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import profile_resolution as _pr          # noqa: E402
import gen_reindexed_pc090oj as _gen      # noqa: E402  (constants only; main() is guarded)

# Scenes whose sprite bindings a build producer consumes (gen_reindexed_pc090oj.append_scoped_sprites).
CONSUMED_SCENES = {"PAL-R3-S1-PLANEA-OUTDOOR": {"round": 3, "subround": "R3-S1", "sprite_lines": (0, 1)}}

# Test 3.0 use -> legacy usage key it inherits from (evaluate_r3s1_inherited_sprite_palettes.ACTORS).
_INHERITED_FROM = {
    "player.rastan": "object:player.rastan", "effect.player_hit_aux": "object:player.rastan",
    "weapon.sword": "object:weapon.sword", "weapon.axe": "object:weapon.axe",
    "weapon.hammer": "object:weapon.hammer", "weapon.fire_sword": "object:weapon.fire_sword",
    "enemy.field.family0": "usage:lizardman:bank0x36", "enemy.field.family1": "usage:chimera:bank0x34",
    "effect.family1.attack_child": "usage:chimera:bank0x34", "reward.kind11": "object:item.reward.kind11",
    "enemy.large_bat": "usage:large_bat:bank0x3E", "enemy.small_bat": "usage:small_bat:bank0x3E",
    "effect.bat_death": "object:effect.bat_death",
}
# Game keys the production sprite generator consumes, with the arcade bank it applies them to.
GAME_KEY_BANK = {_gen.USAGE_UID[k]: _gen.USAGE_BANK[k] for k in _gen.USAGE_UID}
GAME_KEY_NAME = {"object:player.rastan": "Rastan", "object:weapon.sword": "Sword", "object:weapon.axe": "Axe",
                 "object:weapon.hammer": "Hammer", "object:weapon.fire_sword": "Fire sword",
                 "usage:lizardman:bank0x36": "Lizardman", "usage:chimera:bank0x34": "Chimera",
                 "usage:large_bat:bank0x3E": "Large bat", "usage:small_bat:bank0x3E": "Small bat"}

ROUND_REASON = ("No build consumer reads a per-round sprite decision: Rounds 1-2 draw every sprite from the "
                "game mapping, and only R3-S1 has a Test 3.0 sprite overlay. A Round 3 decision would be "
                "ignored outside R3-S1, so this scope is not offered yet.")
AREA_REASON = ("Build 0607 compiles one mapping per piece (code, bank) for the whole R3-S1 scene. A per-area "
               "sprite mapping would need runtime remapping or duplicate graphics, which the producer does "
               "not support. Use an area-specific palette colour instead, or a frame/piece exception.")


class FamilyError(_pr.ProfileError):
    pass


def game_key_for(use: str, bank: int):
    """(key, consumed, reason) for the game-level mapping this family/bank inherits."""
    key = _INHERITED_FROM.get(use)
    if key is None:
        return None, False, "no game-wide mapping exists for this family"
    if key not in GAME_KEY_BANK:
        return key, False, ("%s exists in the profile but no build producer applies it to sprites" % key)
    if GAME_KEY_BANK[key] != bank:
        return key, False, ("the game mapping %s is defined for arcade bank 0x%02X, not 0x%02X — pen meanings "
                            "may differ between banks" % (key, GAME_KEY_BANK[key], bank))
    return key, True, None


def _scene_bindings(profile, sid):
    """{bid: [facing keys]} for the bindings the scene's sprite assignments use."""
    scene = profile["progressive"]["scenes"][sid]
    out = defaultdict(list)
    for fk, pieces in (scene.get("sprite_assignments") or {}).items():
        for pc in pieces:
            out[pc["binding"]].append(fk)
    return out


def _family_bids(profile, sid, use, bank, used=None):
    used = used if used is not None else _scene_bindings(profile, sid)
    B = profile["progressive"]["bindings"]
    return sorted(bid for bid in used if B[bid]["use"] == use and B[bid]["source_bank"] == bank)


def _consensus(bs, game_map):
    """Per-pen family map shared by most pieces (ties -> the game value, then the lowest index)."""
    votes = defaultdict(Counter)
    for b in bs:
        for pen in b["opaque_pens"]:
            if str(pen) in b["index_map"]:
                votes[pen][b["index_map"][str(pen)]] += 1
    cons = {}
    for pen, c in votes.items():
        top = max(c.values())
        tied = sorted(ix for ix, n in c.items() if n == top)
        g = (game_map or {}).get(str(pen))
        cons[pen] = g if g in tied else tied[0]
    lines = Counter(b["line"] for b in bs)
    top = max(lines.values())
    line = sorted(l for l, n in lines.items() if n == top)[0]
    return cons, line


def family_model(profile, sid, use, arcade_palette=None):
    """Everything the editor shows for one family: per-bank inheritance, per-pen source, exceptions, scopes."""
    ext = profile["progressive"]
    if sid not in ext["scenes"]:
        raise FamilyError("unknown scene %s" % sid)
    B = ext["bindings"]
    used = _scene_bindings(profile, sid)
    banks = sorted({B[bid]["source_bank"] for bid in used if B[bid]["use"] == use})
    if not banks:
        raise FamilyError("family %s has no sprite pieces in %s" % (use, sid))
    info = CONSUMED_SCENES.get(sid)
    facings = sorted({fk for bid in used if B[bid]["use"] == use for fk in used[bid]})
    out = {"scene": sid, "use": use, "subround": info["subround"] if info else None,
           "scene_consumed": bool(info), "facings": len(facings), "banks": []}
    for bank in banks:
        bids = _family_bids(profile, sid, use, bank, used)
        bs = [B[b] for b in bids]
        key, consumed, why = game_key_for(use, bank)
        g = profile.get("usage_palette_mappings", {}).get(key) if consumed else None
        gmap = (g or {}).get("index_map") or {}
        gline = (g or {}).get("line")
        cons, line = _consensus(bs, gmap if consumed else None)
        sprite_lines = info["sprite_lines"] if info else (0, 1, 2, 3)
        pens = []
        for pen in sorted(cons):
            exc = [{"code": b["source_code"], "binding": bid, "index": b["index_map"].get(str(pen))}
                   for bid, b in zip(bids, bs) if str(pen) in b["index_map"] and pen in b["opaque_pens"]
                   and b["index_map"][str(pen)] != cons[pen]]
            n = sum(1 for b in bs if pen in b["opaque_pens"])
            if not consumed:
                src = "subround_only"
            elif str(pen) not in gmap:
                src = "subround_fills"
            elif gmap[str(pen)] == cons[pen] and gline == line:
                src = "inherited"
            else:
                src = "override"
            pens.append({"pen": pen, "index": cons[pen], "game_index": gmap.get(str(pen)) if consumed else None,
                         "source": src, "pieces": n, "exceptions": exc,
                         "rgb": (arcade_palette(bank)[pen] if arcade_palette else None)})
        if consumed:   # a revert that would merge two source colours is impossible (Test 3.0 keeps pens distinct)
            cur = {p["pen"]: p["index"] for p in pens}
            full = {pen: (gmap[str(pen)] if str(pen) in gmap else ix) for pen, ix in cur.items()}
            for p in pens:
                if p["source"] != "override":
                    continue
                clash = sorted(q for q, ix in cur.items() if q != p["pen"] and ix == p["game_index"])
                if clash:
                    p["revert_blocked"] = ("the game mapping puts pen %d on entry %d, which pen %s uses here; Test 3.0 keeps "
                                           "arcade colours distinct, so this override is required" % (p["pen"], p["game_index"], clash[0]))
            dup = sorted({pen for pen, ix in full.items() if list(full.values()).count(ix) > 1})
            full_block = ("the game mapping gives pens %s the same entry; Test 3.0 keeps arcade colours distinct, so %s must "
                          "keep its override on them" % (", ".join(map(str, dup)), info["subround"] if info else "this scene")) if dup else None
        else:
            full_block = None
        line_exc = sorted({b["source_code"] for b in bs if b["line"] != line})
        codes = sorted({b["source_code"] for b in bs})
        siblings = sorted({u for u, k in _INHERITED_FROM.items() if k == key and u != use}) if consumed else []
        override = consumed and (gline != line or any(p["source"] == "override" for p in pens))
        exc_codes = sorted({e["code"] for p in pens for e in p["exceptions"]} | set(line_exc))
        out["banks"].append({
            "bank": bank, "line": line, "pieces": len(bids), "codes": codes,
            "provisional": sum(1 for b in bs if b["status"] in ("provisional", "unknown")),
            "game": {"key": key, "name": GAME_KEY_NAME.get(key), "consumed": consumed, "reason": why,
                     "line": gline if consumed else None, "shares_with": siblings,
                     "line_usable_here": (gline in sprite_lines) if consumed else None},
            "pens": pens, "has_override": bool(override),
            "line_source": ("inherited" if consumed and gline == line else "override" if consumed else "subround_only"),
            "revert_blocked": full_block,
            "exception_codes": exc_codes,
            "scopes": _scopes(info, consumed, why, key)})
    return out


def _scopes(info, consumed, why, key):
    sub = info["subround"] if info else None
    return [
        {"id": "game", "label": "Entire game", "available": consumed,
         "reason": None if consumed else why,
         "reaches": ("game-wide sprite cells through %s (every stage), and %s pieces that inherit it" % (key, sub))
                    if consumed else None},
        {"id": "round", "label": "Round %d" % info["round"] if info else "Round", "available": False,
         "reason": ROUND_REASON},
        {"id": "subround", "label": sub or "Subround", "available": bool(info),
         "reason": None if info else "no build producer consumes this scene's sprite bindings",
         "reaches": ("the %s sprite overlay (Build 0607 producer)" % sub) if info else None},
        {"id": "area", "label": "Current area", "available": False, "reason": AREA_REASON},
        {"id": "component", "label": "Selected pieces only", "available": bool(info),
         "reason": None if info else "no build producer consumes this scene's sprite bindings",
         "reaches": ("the selected pieces in the %s overlay" % sub) if info else None},
    ]


# ------------------------------------------------------------------------------------------- planning
def _recompile(after, changed, gfx):
    ext = after["progressive"]
    for bid in changed:
        b = ext["bindings"][bid]
        data = gfx.compile(b)
        b["payload"] = _pr.sha256(data)
        ext["graphics"][b["payload"]] = {"bytes": len(data), "layout": _pr.FAMILY_LAYOUT[b["family"]]}
    _pr._prune_graphics(after)


def _set(b, pen, ix):
    if b["index_map"].get(str(pen)) != ix:
        b["index_map"][str(pen)] = ix
        return True
    return False


def _sync_shared_pieces(after, sid, changed, used):
    """The 0607 overlay holds one mapping per (code, bank): pieces of OTHER families drawn from the same
    (code, bank) follow the edit (reported), instead of failing the build later."""
    B = after["progressive"]["bindings"]
    by_cb = defaultdict(list)
    for bid in used:
        by_cb[(B[bid]["source_code"], B[bid]["source_bank"])].append(bid)
    follow = set()
    for bid in list(changed):
        b = B[bid]
        for other in by_cb[(b["source_code"], b["source_bank"])]:
            o = B[other]
            if other not in changed and (o["index_map"] != b["index_map"] or o["line"] != b["line"]):
                o["index_map"] = dict(b["index_map"])
                o["line"] = b["line"]
                follow.add(other)
    return follow


def propagate_game_change(before, after, key, bank, only_scenes=None):
    """Make every consumed-scene piece that INHERITED the old game mapping follow the new one.

    A piece inherits pen p when its value equals the old game value; its line inherits when equal to the
    old game line and the new line is usable by sprites in that scene.  Returns {sid: set(bids)}."""
    old = (before.get("usage_palette_mappings") or {}).get(key) or {}
    new = (after.get("usage_palette_mappings") or {}).get(key) or {}
    om, nm = old.get("index_map") or {}, new.get("index_map") or {}
    uses = {u for u, k in _INHERITED_FROM.items() if k == key}
    B = after["progressive"]["bindings"]
    out = {}
    for sid, info in CONSUMED_SCENES.items():
        if sid not in after["progressive"]["scenes"] or (only_scenes and sid not in only_scenes):
            continue
        used = _scene_bindings(after, sid)
        changed = set()
        for bid in used:
            b = B[bid]
            if b["use"] not in uses or b["source_bank"] != bank:
                continue
            hit = False
            for pen in b["opaque_pens"]:
                p = str(pen)
                if p in om and p in nm and om[p] != nm[p] and b["index_map"].get(p) == om[p]:
                    hit |= _set(b, pen, nm[p])
            if (old.get("line") != new.get("line") and b["line"] == old.get("line")
                    and new.get("line") in info["sprite_lines"]):
                b["line"] = new["line"]
                hit = True
            if hit:
                changed.add(bid)
        changed |= _sync_shared_pieces(after, sid, changed, used)
        if changed:
            out[sid] = changed
    return out


def plan_family_edit(profile, req, colors=None, gfx=None):
    """Apply one family-level operation to a deep copy, recompile the touched payloads offline and
    validate the whole profile.  req = {scene, use, bank, scope: game|subround|component,
    action: set|revert, map: {pen: index}, line?, codes? (component), pens? (revert subset)}."""
    gfx = gfx or _pr.SourceGraphics()
    sid, use, bank = req.get("scene"), req.get("use"), int(req.get("bank"))
    scope, action = req.get("scope"), req.get("action", "set")
    if scope in ("round", "area"):
        raise FamilyError(ROUND_REASON if scope == "round" else AREA_REASON)
    if scope not in ("game", "subround", "component"):
        raise FamilyError("unknown authoring scope %r" % scope)
    info = CONSUMED_SCENES.get(sid)
    if info is None:
        raise FamilyError("no build producer consumes sprite bindings of %s" % sid)
    before = profile
    after = copy.deepcopy(profile)
    B = after["progressive"]["bindings"]
    used = _scene_bindings(after, sid)
    bids = _family_bids(after, sid, use, bank, used)
    if not bids:
        raise FamilyError("%s has no pieces on arcade bank 0x%02X in %s" % (use, bank, sid))
    key, consumed, why = game_key_for(use, bank)
    gm = ((after.get("usage_palette_mappings") or {}).get(key) or {}) if consumed else {}
    cons, cline = _consensus([B[b] for b in bids], gm.get("index_map") if consumed else None)
    mp = {int(k): int(v) for k, v in (req.get("map") or {}).items()}
    line = req.get("line")
    line = int(line) if line is not None else None
    if any(v == 0 for v in mp.values()):
        raise FamilyError("index 0 is transparent — map opaque pens to entries 1-15")
    if line is not None and line not in info["sprite_lines"]:
        raise FamilyError("Line %d is not available to sprites in %s (Build 0607 sprite lines: %s)"
                          % (line, info["subround"], "/".join(map(str, info["sprite_lines"]))))
    changed, game_changed, propagated = set(), False, {}
    codes = {int(c) for c in (req.get("codes") or [])}

    if action == "approve":
        if scope != "subround":
            raise FamilyError("approve applies to the family's %s mapping" % info["subround"])
        for bid in bids:
            b = B[bid]
            if b["status"] in ("provisional", "unknown") and "source_decision" not in b:
                b["status"] = "decided"
                changed.add(bid)
        if not changed:
            raise FamilyError("nothing to approve: every piece of this family is already decided")
        _pr.validate_v2(after, purpose="authoring", colors=colors)
        return {"profile": after, "summary": summarize(before, after, sid, use, bank, changed, False, key)}
    if scope == "game":
        if not consumed:
            raise FamilyError("Entire-game scope is unavailable: " + why)
        if action == "revert":
            raise FamilyError("the game mapping is the top of the inheritance chain; there is nothing to revert to")
        U = after["usage_palette_mappings"][key]
        for pen, ix in mp.items():
            if str(pen) not in U["index_map"] and pen not in cons:
                raise FamilyError("pen %d is not used by this family" % pen)
            if U["index_map"].get(str(pen)) != ix:
                U["index_map"][str(pen)] = ix
                game_changed = True
        if line is not None and U.get("line") != line:
            U["line"] = line
            game_changed = True
        propagated = propagate_game_change(before, after, key, bank)
        changed = set().union(*propagated.values()) if propagated else set()
    elif scope == "subround":
        if action == "set":
            for bid in bids:
                b = B[bid]
                for pen, ix in mp.items():
                    if pen in b["opaque_pens"] and b["index_map"].get(str(pen)) == cons.get(pen):
                        if _set(b, pen, ix):
                            changed.add(bid)
                if line is not None and b["line"] == cline and b["line"] != line:
                    b["line"] = line
                    changed.add(bid)
        else:   # revert the subround override to the inherited game mapping
            if not consumed:
                raise FamilyError("nothing to revert to: " + why)
            gmap, gline = gm.get("index_map") or {}, gm.get("line")
            pens = {int(p) for p in (req.get("pens") or cons)}
            after_map = {p: (gmap[str(p)] if p in pens and str(p) in gmap else ix) for p, ix in cons.items()}
            dup = sorted(p for p, ix in after_map.items() if list(after_map.values()).count(ix) > 1)
            if dup:
                raise FamilyError("cannot revert: the game mapping would put pens %s on the same entry; Test 3.0 keeps "
                                  "arcade colours distinct, so %s must keep this override" % (", ".join(map(str, dup)), info["subround"]))
            for bid in bids:
                b = B[bid]
                for pen in pens:
                    if pen in b["opaque_pens"] and str(pen) in gmap and b["index_map"].get(str(pen)) == cons.get(pen):
                        if _set(b, pen, gmap[str(pen)]):
                            changed.add(bid)
                if req.get("pens") is None and b["line"] == cline and b["line"] != gline:
                    if gline not in info["sprite_lines"]:
                        raise FamilyError("the game mapping uses Line %s, which sprites cannot use in %s — this "
                                          "family must keep its %s line override" % (gline, info["subround"], info["subround"]))
                    b["line"] = gline
                    changed.add(bid)
    else:   # component exception
        if not codes:
            raise FamilyError("select the pieces for the exception")
        targets = [bid for bid in bids if B[bid]["source_code"] in codes]
        if not targets:
            raise FamilyError("the selected pieces are not part of this family on bank 0x%02X" % bank)
        others = [B[b] for b in bids if B[b]["source_code"] not in codes]
        base, bline = _consensus(others, gm.get("index_map") if consumed else None) if others else (cons, cline)
        for bid in targets:
            b = B[bid]
            if action == "set":
                for pen, ix in mp.items():
                    if pen in b["opaque_pens"] and _set(b, pen, ix):
                        changed.add(bid)
                if line is not None and b["line"] != line:
                    b["line"] = line
                    changed.add(bid)
            else:
                for pen in b["opaque_pens"]:
                    if pen in base and _set(b, pen, base[pen]):
                        changed.add(bid)
                if b["line"] != bline:
                    b["line"] = bline
                    changed.add(bid)
    if scope != "game":
        follow = _sync_shared_pieces(after, sid, changed, used)
        changed |= follow
        propagated = {sid: changed} if changed else {}
    if not changed and not game_changed:
        raise FamilyError("no change: the selected scope already has this mapping")
    _recompile(after, changed, gfx)
    _pr.validate_v2(after, purpose="authoring", colors=colors)
    for u in sorted({B[b]["use"] for b in changed}):      # never introduce an opaque-black violation
        new_err = set(family_black_errors(after, sid, u)) - set(family_black_errors(before, sid, u))
        if new_err:
            raise FamilyError(sorted(new_err)[:6])
    bch = _pr.binding_changes(before, after)
    _pr.check_write_set(after["progressive"]["scenes"], [], bch, "manual", before)
    for c in bch:
        if c["after"]:
            _pr.verify_binding_payload(c["after"], gfx)
    return {"profile": after, "summary": summarize(before, after, sid, use, bank, changed, game_changed, key)}


def summarize(before, after, sid, use, bank, changed, game_changed, key):
    B0, B1 = before["progressive"]["bindings"], after["progressive"]["bindings"]
    used = _scene_bindings(after, sid)
    frames = sorted({fk for bid in changed for fk in used.get(bid, [])})
    fams = Counter(B1[bid]["use"] for bid in changed)
    new_payloads = {B1[b]["payload"] for b in changed} - {B0[b]["payload"] for b in B0}
    return {"pieces_changed": len(changed), "frames_affected": len(frames), "frames": frames[:400],
            "families": dict(fams), "other_families": sorted(u for u in fams if u != use),
            "game_key_changed": key if game_changed else None,
            "new_unique_payloads": len(new_payloads),
            "reused_payloads": len({B1[b]["payload"] for b in changed}) - len(new_payloads),
            "codes": sorted({B1[b]["source_code"] for b in changed})}


def propagate_on_save(old, new, skip_keys=()):
    """Save-time guard: a game mapping edited through the legacy panels must not silently turn inheriting
    Test 3.0 pieces into overrides.  Applies propagate_game_change for every consumed game key whose
    mapping changed (except keys the family planner already propagated), recompiles payloads.
    Returns the list of {key, scene, pieces}."""
    if "progressive" not in new or "progressive" not in old:
        return []
    report, gfx = [], None
    for key, bank in GAME_KEY_BANK.items():
        if key in skip_keys:
            continue
        o = (old.get("usage_palette_mappings") or {}).get(key)
        n = (new.get("usage_palette_mappings") or {}).get(key)
        if not o or not n or o == n:
            continue
        res = propagate_game_change(old, new, key, bank)
        for sid, bids in res.items():
            gfx = gfx or _pr.SourceGraphics()
            _recompile(new, bids, gfx)
            report.append({"key": key, "scene": sid, "pieces": len(bids)})
    return report


# ------------------------------------------------------------------------------------- producer check
def producer_check(profile, focus=None):
    """Run the REAL production sprite generator (gen_reindexed_pc090oj.py, as the Makefile invokes it)
    on this profile in a temporary directory and report its R3-S1 overlay and game-level decisions.
    Nothing under build/ or apps/ is written."""
    with tempfile.TemporaryDirectory(prefix="family_producer_") as td:
        pp = os.path.join(td, "profile.json")
        with open(pp, "wb") as f:
            f.write(_pr.canonical_bytes(_pr.strip_decoration(profile)))
        cmd = [sys.executable, os.path.join(HERE, "gen_reindexed_pc090oj.py"), "--profile", pp,
               "--out", os.path.join(td, "ed.bin"), "--manifest", os.path.join(td, "man.json"),
               "--variants-inc", os.path.join(td, "v.inc"), "--variants-index", os.path.join(td, "vi.json")]
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=120)
        if r.returncode != 0:
            return {"ok": False, "error": (r.stderr or r.stdout).strip()[-800:]}
        man = json.load(open(os.path.join(td, "man.json")))
        import hashlib
        region = hashlib.sha256(open(os.path.join(td, "ed.bin"), "rb").read()).hexdigest()
        inc = hashlib.sha256(open(os.path.join(td, "v.inc"), "rb").read()).hexdigest()
    r3 = man.get("r3s1") or {}
    out = {"ok": True, "region_sha256": region, "variants_inc_sha256": inc,
           "summary": r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "",
           "r3s1": {k: v for k, v in r3.items() if k != "keys"},
           "usage_decisions": man.get("usage_decisions", {})}
    if focus:
        sid, use, bank = focus
        B = profile["progressive"]["bindings"]
        bids = _family_bids(profile, sid, use, bank)
        keyed = {(k["bank"], k["code"]): k for k in r3.get("keys", [])}
        fam = []
        for bid in bids:
            b = B[bid]
            k = keyed.get((b["source_bank"], b["source_code"]))
            fam.append({"code": b["source_code"], "line": b["line"], "payload": b["payload"],
                        "rom": ("overlay line %d" % k["line"]) if k else "inherits the game cell (no overlay entry)"})
        out["family"] = {"pieces": len(fam), "overlay": sum(1 for f in fam if f["rom"].startswith("overlay")),
                         "inherited": sum(1 for f in fam if not f["rom"].startswith("overlay")), "detail": fam}
    return out


# ============================================================================================ PROMT-ID-0315
# Unmapped families: a confirmed sprite family that has source-decoded frames in the scene's arcade audit
# (Cody's 0314 source-qualified inventory, same stable entity IDs as Test 3.0) but no Test 3.0 assignment.
# add_family() creates production-compatible bindings + assignments for EVERY decoded frame/facing/piece/bank
# in one operation; afterwards the family is an ordinary mapped family (same panel, same scopes, same tools).
import ast as _ast
import math as _math
import re as _re

AUDIT_SOURCES = {"PAL-R3-S1-PLANEA-OUTDOOR": {
    "entities": os.path.join(ROOT, "analysis/graphics_optimizer/r3s1_pc090oj_color_audit/entities"),
    "coverage": os.path.join(ROOT, "analysis/graphics_optimizer/r3s1_sprite_coverage_0314/coverage.tsv"),
    "kind": "audit"}}
_ATLAS = os.path.join(ROOT, "tools/graphics_optimizer/build_r3s1_color_atlas.py")
# Names Cody's 0314 report gives entities the atlas table does not name.
_NAMES_0314 = {"hazard.r3.01fc": "Falling water · $01FC", "hazard.r3.09ea": "Rising/falling firepit rocks · $09EA",
               "hazard.r3.00f4": "Swinging rope · $00F4", "enemy.field.family6": "Skeleton (family 6)",
               "enemy.field.family11": "Serpent (family 11)", "enemy.field.family4": "Horned Warrior (family 4)",
               "enemy.flying_demon.type9": "Flying Demon · type 9 (exterior winged enemy)"}
_CACHE = {}


def _cached_json(path):
    st = os.stat(path)
    hit = _CACHE.get(path)
    if hit and hit[0] == st.st_mtime_ns:
        return hit[1]
    data = json.load(open(path))
    _CACHE[path] = (st.st_mtime_ns, data)
    return data


def entity_names():
    """Display names from the existing atlas table (parsed, not imported) + Cody 0314 names."""
    names = {}
    try:
        tree = _ast.parse(open(_ATLAS).read())
        for node in tree.body:
            if isinstance(node, _ast.Assign) and any(getattr(t, "id", None) == "ENTITY_NAMES" for t in node.targets):
                names.update(_ast.literal_eval(node.value))
    except (OSError, SyntaxError, ValueError):
        pass
    names.update(_NAMES_0314)
    for kind in range(1, 18):     # PROMT-ID-0321: the 17 established kinds use the joined canonical name
        names["reward.kind%02d" % kind] = "Gameplay Reward Kind %02d" % kind
    for kind in range(18, 32):    # individual pickup identities stay individual (one family per kind)
        names.setdefault("reward.kind%02d" % kind, "Reward item — kind %d" % kind)
    return names


def _audit(sid):
    src = AUDIT_SOURCES.get(sid)
    if not src:
        raise FamilyError("no source-decoded sprite inventory for %s" % sid)
    return src


def audit_entity(sid, use):
    if not _re.fullmatch(r"[a-z0-9_.]+", use or ""):
        raise FamilyError("invalid family id %r" % use)
    path = os.path.join(_audit(sid)["entities"], use + ".json")
    if not os.path.isfile(path):
        raise FamilyError("%s has no source-decoded frames in the %s inventory" % (use, sid))
    return _cached_json(path)


def audit_facings(ent):
    """[(frame number, facing, pieces)] for every decoded frame; pieces without opaque pixels are dropped."""
    out = []
    for n, f in enumerate(ent["frames"]):
        if f.get("decode_status") != "decoded" or not f.get("pieces"):
            continue
        for facing, pieces in (("decoded", f["pieces"]), ("opposite", f.get("opposite_facing_pieces"))):
            if not pieces:
                continue
            keep = [p for p in pieces if p.get("nonzero_pixel_counts") and int(p["tile"]) > 0]
            if keep:
                out.append((n, facing, keep))
    return out


def _coverage(sid):
    rows = {}
    try:
        lines = open(_audit(sid)["coverage"]).read().splitlines()
        head = lines[0].split("\t")
        for ln in lines[1:]:
            r = dict(zip(head, ln.split("\t")))
            rows[r["entity"]] = r
    except (OSError, IndexError, KeyError):
        pass
    return rows


def unmapped_families(profile, sid):
    """Confirmed (source-decoded) families of the scene inventory that have no Test 3.0 assignment yet."""
    src = _audit(sid)
    scene = profile["progressive"]["scenes"][sid]
    mapped = {k.split(":")[1] for k in (scene.get("sprite_assignments") or {})}
    names, cov, out = entity_names(), _coverage(sid), []
    for fn in sorted(os.listdir(src["entities"])):
        if not fn.endswith(".json"):
            continue
        use = fn[:-5]
        if use in mapped:
            continue
        ent = audit_entity(sid, use)
        fac = audit_facings(ent)
        if not fac:
            continue
        banks = sorted({p["bank"] for _, _, ps in fac for p in ps})
        codes = {(p["tile"], p["bank"]) for _, _, ps in fac for p in ps}
        name = names.get(use)
        if name is None:      # the legacy usage Cody's 0314 coverage links it to, else the entity id
            m = _re.match(r"(?:usage|object):([a-z0-9_.]+?)(?::bank0x[0-9A-Fa-f]{2})?(?:/|$)", (cov.get(use) or {}).get("inherited_legacy_usage_hits") or "")
            name = (m.group(1).split(".")[-1].replace("_", " ").capitalize() + " (" + use.split(".")[-1] + ")") if m else use
        out.append({"use": use, "name": name, "category": use.split(".")[0],
                    "frames": len({n for n, _, _ in fac}), "facings": len(fac), "banks": banks,
                    "pieces": len(codes), "first_key": "%s:%s:%d:%s" % (src["kind"], use, fac[0][0], fac[0][1]),
                    "keys": ["%s:%s:%d:%s" % (src["kind"], use, n, f) for n, f, _ in fac],
                    "coverage_0314": cov.get(use), "origin": ent.get("origin"), "occupancy": ent.get("occupancy")})
    return out


def unmapped_frame(sid, key, pal):
    """Frame geometry for an unmapped facing key (same structure as server._sprite_frame, no binding)."""
    kind, use, n, facing = key.split(":")
    ent = audit_entity(sid, use)
    match = [ps for m, f, ps in audit_facings(ent) if m == int(n) and f == facing]
    if not match:
        raise FamilyError("unknown frame %s" % key)
    pieces = match[0]
    gfx = _gfx()
    minx = min(p["x"] for p in pieces); miny = min(p["y"] for p in pieces)
    W = max(p["x"] for p in pieces) + 16 - minx
    H = max(p["y"] for p in pieces) + 16 - miny
    owner = [0] * (W * H); pen = [0] * (W * H)
    out = []
    for i, p in enumerate(pieces):
        px = gfx.sprite_pixels(p["tile"])
        out.append({"binding": None, "use": use, "line": None, "index_map": {}, "source_code": p["tile"],
                    "source_bank": p["bank"], "opaque_pens": sorted({v for v in px if v}), "transparent_pens": [0],
                    "arcade_palette": pal(p["bank"]), "x": p["x"] - minx, "y": p["y"] - miny,
                    "flip_x": p["flip_x"], "flip_y": p["flip_y"]})
    for i in range(len(pieces) - 1, -1, -1):          # first piece on top (same rule as the native SAT order)
        p, q = pieces[i], out[i]
        px = gfx.sprite_pixels(p["tile"])
        for y in range(16):
            sy = 15 - y if p["flip_y"] else y
            for x in range(16):
                sx = 15 - x if p["flip_x"] else x
                v = px[sy * 16 + sx]
                if v:
                    k = (q["y"] + y) * W + q["x"] + x
                    owner[k] = i + 1; pen[k] = v
    return {"w": W, "h": H, "owner": owner, "pen": pen, "pieces": out, "round": 3, "unmapped": True}


_GFXI = None


def _gfx():
    global _GFXI
    if _GFXI is None:
        _GFXI = _pr.SourceGraphics()
    return _GFXI


# --- colour math (same formulas as app.js: sRGB -> Lab, CIEDE2000, OKLab lightness)
def _lab(c):
    def f(v):
        v /= 255
        return ((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92
    r, g, b = (f(v) for v in c)
    X = (r * 0.4124 + g * 0.3576 + b * 0.1805) / 0.95047
    Y = r * 0.2126 + g * 0.7152 + b * 0.0722
    Z = (r * 0.0193 + g * 0.1192 + b * 0.9505) / 1.08883
    g2 = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    fx, fy, fz = g2(X), g2(Y), g2(Z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def delta_e00(c1, c2):
    L1, a1, b1 = _lab(c1); L2, a2, b2 = _lab(c2)
    C1, C2 = _math.hypot(a1, b1), _math.hypot(a2, b2); Cb = (C1 + C2) / 2
    G = 0.5 * (1 - _math.sqrt(Cb ** 7 / (Cb ** 7 + 25 ** 7)))
    a1p, a2p = a1 * (1 + G), a2 * (1 + G)
    C1p, C2p = _math.hypot(a1p, b1), _math.hypot(a2p, b2)
    h = lambda x, y: (_math.degrees(_math.atan2(y, x)) + 360) % 360
    h1, h2 = h(a1p, b1), h(a2p, b2)
    dLp, dCp = L2 - L1, C2p - C1p
    dhp = 0
    if C1p * C2p:
        dhp = h2 - h1
        dhp = dhp - 360 if dhp > 180 else dhp + 360 if dhp < -180 else dhp
    dHp = 2 * _math.sqrt(C1p * C2p) * _math.sin(_math.radians(dhp / 2))
    Lbp, Cbp = (L1 + L2) / 2, (C1p + C2p) / 2
    hbp = h1 + h2
    if C1p * C2p and abs(h1 - h2) > 180:
        hbp += 360 if h1 + h2 < 360 else -360
    hbp /= 2
    T = (1 - 0.17 * _math.cos(_math.radians(hbp - 30)) + 0.24 * _math.cos(_math.radians(2 * hbp))
         + 0.32 * _math.cos(_math.radians(3 * hbp + 6)) - 0.20 * _math.cos(_math.radians(4 * hbp - 63)))
    dTh = 30 * _math.exp(-(((hbp - 275) / 25) ** 2)); Rc = 2 * _math.sqrt(Cbp ** 7 / (Cbp ** 7 + 25 ** 7))
    Sl = 1 + 0.015 * (Lbp - 50) ** 2 / _math.sqrt(20 + (Lbp - 50) ** 2); Sc = 1 + 0.045 * Cbp; Sh = 1 + 0.015 * Cbp * T
    Rt = -_math.sin(_math.radians(2 * dTh)) * Rc
    return _math.sqrt((dLp / Sl) ** 2 + (dCp / Sc) ** 2 + (dHp / Sh) ** 2 + Rt * (dCp / Sc) * (dHp / Sh))


_LV = [0, 36, 73, 109, 146, 182, 219, 255]


def _cram_rgb(word):
    w = int(word, 16)
    return [_LV[(w >> 1) & 7], _LV[(w >> 5) & 7], _LV[(w >> 9) & 7]]


def arcade_palette(bank, rnd=3):
    """Arcade per-round sprite line (0x3BA88 -> 0x4FD02), as rgb8 — the server/Bestiary decode."""
    mc = _pr.ArcadeColorSource.MAINCPU.read_bytes()
    nib = bank - 0x30
    if not 0 <= nib < 16:
        return None
    b = 0x4FD02 + mc[0x3BA88 + (rnd - 1) * 32 + nib] * 32
    p5 = lambda n: ((n * 2) << 3) | ((n * 2) >> 2)
    return [[p5((int.from_bytes(mc[b + i * 2:b + i * 2 + 2], "big") >> s) & 0xF) for s in (8, 4, 0)] for i in range(16)]


def scene_line_words(profile, sid):
    """Sprite-line words the scene resolves to.  Lines 0/1 are inherited (identical in every area); refuse
    to propose against a line whose words differ between areas."""
    scene = profile["progressive"]["scenes"][sid]
    out = {}
    for line in CONSUMED_SCENES[sid]["sprite_lines"]:
        seen = set()
        for gid, row, state in _pr.enumerate_configurations(profile, sid):
            seen.add(tuple(_pr.resolve(profile, sid, gid, row, state).line(line)))
        out[line] = list(next(iter(seen))) if len(seen) == 1 else None
    return out


def _source_pens(use_pieces):
    """{bank: sorted opaque pens} and {(code,bank)} for the family, from the immutable source pixels."""
    gfx, pens, cb = _gfx(), defaultdict(set), set()
    for p in use_pieces:
        cb.add((p["tile"], p["bank"]))
    for code, bank in cb:
        pens[bank] |= {v for v in gfx.sprite_pixels(code) if v}
    return {b: sorted(v) for b, v in pens.items()}, sorted(cb)


def _black_pens(bank, pens, colors):
    return [p for p in pens if colors.sprite_word(bank, p, 3) == "0x0000"]


def propose_closest(rgbs, pens, words, black):
    """Distinct-entry closest-colour proposal (greedy by global ΔE00).  Opaque black pens go to black entries.
    A PROPOSAL only: the bindings it creates are marked provisional until Tighe approves them."""
    if len(pens) > 15:
        raise FamilyError("%d opaque source pens cannot fit one 15-entry line without merging colours" % len(pens))
    free = {i for i in range(1, 16) if words[i]}
    out = {}
    blacks = [i for i in sorted(free) if words[i] == "0x0000"]
    if len(black) > len(blacks):
        raise FamilyError("%d opaque-black pens need %d black entries on this line (it has %d)" % (len(black), len(black), len(blacks)))
    for p, i in zip(black, blacks):
        out[p] = i; free.discard(i)
    rest = [p for p in pens if p not in out]
    cand = sorted((delta_e00(rgbs[p], _cram_rgb(words[i])), p, i) for p in rest for i in free if words[i] != "0x0000")
    for d, p, i in cand:
        if p not in out and i in free:
            out[p] = i; free.discard(i)
    missing = [p for p in rest if p not in out]
    if missing:
        raise FamilyError("not enough distinct non-black entries for pens %s" % missing)
    return out


def start_options(profile, sid, use, colors=None):
    """Per bank: pens, arcade colours, black pens and the starting mappings Tighe may choose from."""
    colors = colors or _pr.ArcadeColorSource()
    ent = audit_entity(sid, use)
    pieces = [p for _, _, ps in audit_facings(ent) for p in ps]
    pens, cb = _source_pens(pieces)
    words = scene_line_words(profile, sid)
    B = profile["progressive"]["bindings"]
    used = _scene_bindings(profile, sid)
    existing = defaultdict(dict)              # (code,bank) already bound by another family -> its map
    for bid in used:
        b = B[bid]
        existing[(b["source_code"], b["source_bank"])][b["use"]] = (b["line"], b["index_map"])
    out = []
    for bank in sorted(pens):
        rgbs = arcade_palette(bank)
        black = _black_pens(bank, pens[bank], colors)
        opts = []
        # Existing mapped families on the same bank whose family map covers every pen (explicit inheritance).
        for other in sorted({B[b]["use"] for b in used if B[b]["source_bank"] == bank}):
            bs = [B[b] for b in _family_bids(profile, sid, other, bank, used)]
            cons, line = _consensus(bs, None)
            if line in words and all(p in cons for p in pens[bank]):
                opts.append({"id": "family:" + other, "kind": "inherit", "line": line,
                             "map": {p: cons[p] for p in pens[bank]}, "source": other})
        # Legacy game mappings defined for this exact bank (pen meaning is bank-specific).
        for key, m in sorted((profile.get("usage_palette_mappings") or {}).items()):
            kb = GAME_KEY_BANK.get(key)
            mb = _re.search(r"bank0x([0-9A-Fa-f]{2})$", key)
            kb = kb if kb is not None else (int(mb.group(1), 16) if mb else None)
            im = m.get("index_map") or {}
            if kb == bank and m.get("line") in words and all(str(p) in im for p in pens[bank]):
                opts.append({"id": "game:" + key, "kind": "inherit", "line": m["line"],
                             "map": {p: im[str(p)] for p in pens[bank]}, "source": key})
        for line in words:
            if words[line] is None:
                continue
            try:
                opts.append({"id": "closest:%d" % line, "kind": "proposal", "line": line,
                             "map": propose_closest(rgbs, pens[bank], words[line], black)})
            except FamilyError as e:
                opts.append({"id": "closest:%d" % line, "kind": "proposal", "line": line, "map": None, "reason": str(e)})
        for o in opts:          # an inherited start must obey the same rules as any mapping
            if o["kind"] != "inherit" or o["map"] is None:
                continue
            vals = [o["map"][p] for p in pens[bank]]
            dup = sorted(p for p in pens[bank] if vals.count(o["map"][p]) > 1)
            bad_black = [p for p in black if words[o["line"]][o["map"][p]] != "0x0000"]
            zero = [p for p in pens[bank] if not o["map"][p]]
            if dup or bad_black or zero:
                o["reason"] = ("merges pens %s onto one entry" % ", ".join(map(str, dup)) if dup else
                               "puts opaque-black pen %s on a non-black entry" % bad_black[0] if bad_black else
                               "maps opaque pen %s to transparent entry 0" % zero[0])
                o["map"] = None
        shared = sorted({u for (c, b2), m in existing.items() if b2 == bank and c in {c for c, bb in cb if bb == bank} for u in m})
        out.append({"bank": bank, "pens": pens[bank], "black_pens": black, "arcade": [rgbs[p] for p in pens[bank]],
                    "pieces": sum(1 for c, b2 in cb if b2 == bank), "options": opts, "shares_pieces_with": shared})
    info = CONSUMED_SCENES.get(sid)
    scopes = _scopes(info, False, "this family has no game-wide mapping a build producer reads", None)
    for sc in scopes:
        if sc["id"] == "component":
            sc.update(available=False, reason="piece exceptions become available once the family is in Test 3.0")
    return {"use": use, "name": entity_names().get(use, use), "banks": out, "scopes": scopes,
            "frames": len({n for n, _, _ in audit_facings(ent)}), "facings": len(audit_facings(ent)),
            "words": {str(k): v for k, v in words.items()}}


def add_family(profile, req, colors=None, gfx=None):
    """Create Test 3.0 bindings + assignments for EVERY decoded frame/facing/piece of an unmapped family.

    req = {scene, use, banks: {bank: option id}} — one explicitly chosen start per arcade bank.  Inherited
    starts are 'decided' (Tighe chose an existing decision); closest-colour proposals are 'provisional' until
    approved.  A (code, bank) already bound by another family keeps that family's mapping (one native identity).
    """
    colors = colors or _pr.ArcadeColorSource()
    gfx = gfx or _gfx()
    sid, use = req.get("scene"), req.get("use")
    if sid not in CONSUMED_SCENES:
        raise FamilyError("no build producer consumes sprite bindings of %s" % sid)
    scene0 = profile["progressive"]["scenes"][sid]
    if any(k.split(":")[1] == use for k in scene0.get("sprite_assignments") or {}):
        raise FamilyError("%s is already mapped in %s — edit it instead (existing mappings are never overwritten)" % (use, sid))
    opts = start_options(profile, sid, use, colors)
    choice = {int(k): v for k, v in (req.get("banks") or {}).items()}
    after = copy.deepcopy(profile)
    ext = after["progressive"]
    scene = ext["scenes"][sid]
    B = ext["bindings"]
    used = _scene_bindings(after, sid)
    by_cb = {}
    for bid in used:
        b = B[bid]
        by_cb.setdefault((b["source_code"], b["source_bank"]), bid)
    plan = {}
    for bo in opts["banks"]:
        ch = choice.get(bo["bank"])
        oid = ch.get("from") if isinstance(ch, dict) else ch
        opt = next((o for o in bo["options"] if o["id"] == oid), None)
        if opt is None or opt["map"] is None:
            raise FamilyError("choose a starting mapping for arcade bank 0x%02X (%s)" % (bo["bank"], oid or "none chosen"))
        if isinstance(ch, dict) and ch.get("map") is not None:     # Tighe's edited draft of that start
            m = {int(k): int(v) for k, v in ch["map"].items()}
            line = int(ch.get("line", opt["line"]))
            if sorted(m) != list(bo["pens"]) or line not in CONSUMED_SCENES[sid]["sprite_lines"]:
                raise FamilyError("the mapping for arcade bank 0x%02X must cover pens %s on Line 0 or 1" % (bo["bank"], bo["pens"]))
            if m != opt["map"] or line != opt["line"]:
                opt = dict(opt, map=m, line=line, kind="edited", id=oid + "+edited")
        plan[bo["bank"]] = opt
    ent = audit_entity(sid, use)
    created, followed, payloads = {}, set(), set()
    kind = _audit(sid)["kind"]
    for n, facing, pieces in audit_facings(ent):
        ordered = []
        for p in pieces:
            code, bank = int(p["tile"]), int(p["bank"])
            opt = plan[bank]
            if (code, bank) in created:
                bid = created[(code, bank)]
            else:
                px = gfx.sprite_pixels(code)
                opq = sorted({v for v in px if v})
                if (code, bank) in by_cb:             # one mapping per native identity (0607 producer rule)
                    o = B[by_cb[(code, bank)]]
                    line, im = o["line"], dict(o["index_map"])
                    followed.add(o["use"])
                else:
                    line, im = opt["line"], {"0": 0} | {str(q): int(opt["map"][q]) for q in opq}
                b = {"family": "sprite", "source_code": code, "source_bank": bank,
                     "source_sha256": gfx.sprite_source_sha(code), "line": line, "index_map": im,
                     "payload": "", "use": use, "status": "decided" if opt["kind"] == "inherit" or (code, bank) in by_cb else "provisional",
                     "transparent_pens": [0], "opaque_pens": opq}
                data = gfx.compile(b)
                b["payload"] = _pr.sha256(data)
                payloads.add(b["payload"])
                ext["graphics"][b["payload"]] = {"bytes": len(data), "layout": "cell16-column"}
                bid = "%s/%02X/%04X/L%d/%s" % (use, bank, code, line, b["payload"][:12])
                if bid in B and B[bid] != b:
                    raise FamilyError("binding id collision %s" % bid)
                B[bid] = b
                created[(code, bank)] = bid
            ordered.append({"binding": bid, "x": int(p["x"]), "y": int(p["y"]),
                            "flip_x": bool(p["flip_x"]), "flip_y": bool(p["flip_y"])})
        scene["sprite_assignments"]["%s:%s:%d:%s" % (kind, use, n, facing)] = ordered
    _pr.validate_v2(after, purpose="authoring", colors=colors)
    for bid in created.values():
        _pr.verify_binding_payload(B[bid], gfx)
    errs = family_black_errors(after, sid, use)
    if errs:
        raise FamilyError(errs)
    before_payloads = {b["payload"] for b in profile["progressive"]["bindings"].values()}
    return {"profile": after, "summary": {
        "use": use, "facings": len(scene["sprite_assignments"]) - len(scene0.get("sprite_assignments") or {}),
        "pieces": len(created), "banks": {"0x%02X" % k: v["id"] for k, v in plan.items()},
        "provisional": sum(1 for b in created.values() if B[b]["status"] == "provisional"),
        "new_unique_payloads": len(payloads - before_payloads), "reused_payloads": len(payloads & before_payloads),
        "follows_existing_pieces_of": sorted(followed)}}


def family_black_errors(profile, sid, use):
    """Opaque-black preservation for one family's sprite bindings against the scene's sprite lines."""
    colors = _pr.ArcadeColorSource()
    words = scene_line_words(profile, sid)
    B = profile["progressive"]["bindings"]
    errs = []
    for bid in _scene_bindings(profile, sid):
        b = B[bid]
        if b["use"] != use or words.get(b["line"]) is None:
            continue
        black = colors.black_pens(b, round_no=3)
        try:
            _pr.validate_black(b["index_map"], words[b["line"]], black or [], where=bid)
        except _pr.ProfileError as e:
            errs.extend(e.errors)
    return errs


def closest_family_map(profile, sid, use, line, colors=None):
    """PROMT-ID-0326: whole-family 'Map family -> Line N' proposal.  For every arcade bank of the family, the
    distinct-entry closest-colour map (``propose_closest``, the same algorithm as the unmapped-family start) onto
    the EXISTING colours of a sprite line the scene's producer supports.  Line colours never change here: the
    R3-S1 sprite lines 0/1 are inherited from Round 1 (changing them would recolour every linked stage), so
    populating them is not offered.  Returns {bank: {pen: index}} plus per-bank reasons; the editor applies it
    through ``plan_family_edit`` (action set, line, map) at the chosen scope."""
    colors = colors or _pr.ArcadeColorSource()
    info = CONSUMED_SCENES.get(sid)
    if info is None:
        raise FamilyError("no build producer consumes sprite bindings of %s" % sid)
    line = int(line)
    if line not in info["sprite_lines"]:
        raise FamilyError("Line %d is not available to sprites in %s (Build 0607 sprite lines: %s)"
                          % (line, info["subround"], "/".join(map(str, info["sprite_lines"]))))
    if use.startswith(_pr.PLAYER_PREFIXES) and line != 0:
        raise FamilyError("Rastan and his carried equipment stay on Line 0")
    words = scene_line_words(profile, sid).get(line)
    if words is None:
        raise FamilyError("Line %d's colours differ between areas of %s; map pens individually" % (line, info["subround"]))
    B = profile["progressive"]["bindings"]
    used = _scene_bindings(profile, sid)
    banks = sorted({B[b]["source_bank"] for b in used if B[b]["use"] == use})
    if not banks:
        raise FamilyError("%s has no pieces in %s" % (use, sid))
    out = []
    for bank in banks:
        bs = [B[b] for b in _family_bids(profile, sid, use, bank, used)]
        pens = sorted({p for b in bs for p in b["opaque_pens"]})
        rgbs = arcade_palette(bank, info["round"])
        black = _black_pens(bank, pens, colors)
        cons, cur_line = _consensus(bs, None)
        try:
            mp = propose_closest(rgbs, pens, words, black)
            des = [round(delta_e00(rgbs[p], _cram_rgb(words[mp[p]])), 2) for p in pens]
            out.append({"bank": bank, "pens": pens, "map": {str(p): mp[p] for p in pens}, "current_line": cur_line,
                        "current_map": {str(p): cons.get(p) for p in pens}, "black_pens": black,
                        "mean_de": round(sum(des) / len(des), 2) if des else 0.0, "worst_de": max(des) if des else 0.0,
                        "changes": sum(1 for p in pens if cons.get(p) != mp[p]) + (0 if cur_line == line else len(pens))})
        except FamilyError as e:
            out.append({"bank": bank, "pens": pens, "map": None, "reason": str(e), "current_line": cur_line})
    return {"scene": sid, "use": use, "line": line, "words": words, "banks": out}
