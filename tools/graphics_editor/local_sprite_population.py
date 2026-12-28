#!/usr/bin/env python3
"""PROMT-ID-0338: automatic colour population for stage-local sprite family mappings (offline editor only).

Extends the PROMT-ID-0333 stage-local mapping (context_policies[<stage>].usage_palette_mappings, authored,
pending native producer support) with Derive / Auto-fill at the stage scope:

  derive    Derive family palette -> Line N (this stage only).  The family's distinct opaque arcade colours
            are quantized to legal Genesis CRAM (distinct, shade order kept), an identical colour already on
            the line is reused, the rest go into entries the consumer accounting proves AVAILABLE in this
            stage, keeping the original arcade pen index where possible.  Colours are written to the stage's
            own context (context_policies[<stage>].tpl) and the family gets ONE stage-local mapping that every
            frame / facing / piece shares (one map key).  All or nothing: a family that does not fit changes
            nothing and the proposal lists the conflict and the remaining colours.
  autofill  The same, on the best line of 0/1/3 (fits, fewest new colours, smallest colour error).

Consumer accounting (who reads each entry of the line IN THIS STAGE), built on the existing authorities:
  * sprite readers = every effective sprite mapping at the stage (game mappings + this stage's local
    overrides, profile_resolution.legacy_effective), classified with the joined model's appearance
    legality for the stage's subround (joined_model, PROMT-ID-0158):
        Rastan / carried weapons        -> protected (persistent player colours)
        PROVEN_APPEARS / CONDITIONAL    -> protected (applicable sprite consumer)
        UNRESOLVED / no schedule / not governed by the manifest -> protected (unresolved consumer)
        PROVEN_ABSENT                   -> not a consumer in this stage (its entry may be reclaimed)
  * terrain readers = this stage's own Layer-A mappings (context_policies[<stage>].plane_usage_palette_mappings,
    the mappings the PC080SN producer reads for a stage — same rule as PROMT-ID-0326) -> protected
  * animated entries (line_owners[line].animated_indices), entry 0 (transparent / backdrop) -> protected
  * Line 2 (arcade Layer B) is never a destination.
  * PROMT-ID-0341: original-arcade source evidence (r3s2_consumer_evidence.py) replaces a manifest UNRESOLVED
    status for R3-S2 (Flying Demon PROVEN_ABSENT, bats CONDITIONAL_PROVEN); HUD/game-over presentation is a
    persistent consumer; the CURRENT runtime terrain (unauthored stage -> raw arcade pens on Line 3, the
    compile_pc080sn_genesis record_map default) protects its entries — missing authored terrain is never "free".
An entry is AVAILABLE only if it is empty or every reader is proven absent from the stage.

Never writes a profile, never runs on the Genesis, never changes a producer.
"""
from __future__ import annotations

import copy
import re

import profile_resolution as _pr
import scene_line_authoring as _sla

LINES = (0, 1, 3)
STATUS = _pr.LOCAL_SPRITE_STATUS
PLAYER_RE = re.compile(r"^(object:player\.|object:weapon\.|usage:rastan_)")
EPS_L = 0.5            # Lab L* difference treated as the same shade


class PopulationError(ValueError):
    pass


def subround_of(ctx):
    m = re.match(r"^PAL-(R\d+-S\d+)-", ctx or "")
    return m.group(1) if m else None


def _lstar(rgb):
    return _sla._lab(rgb)[0]


# ------------------------------------------------------------------------------------------ quantization
def quantize_family(pens):
    """pens {pen: rgb} -> ({pen: cram}, inversions).  Nearest legal CRAM by CIEDE2000, distinct for distinct
    pens (no colours merge), and shade order kept: a pen whose arcade colour is lighter never gets a darker
    Genesis colour than a darker pen.  Falls back to the nearest distinct colour only if no ordered choice
    exists (reported as an inversion)."""
    L = {p: _lstar(rgb) for p, rgb in pens.items()}
    out, taken, inv = {}, set(), []
    for p in sorted(pens, key=lambda q: (L[q], q)):
        lo = max([_lstar(_sla.cram_rgb(out[q])) for q in out if L[q] < L[p] - EPS_L] or [-1.0])
        pick = None
        for _, c in _sla._ranked_crams(tuple(int(v) for v in pens[p])):
            if c in taken:
                continue
            if _lstar(_sla.cram_rgb(c)) + 1e-9 >= lo:
                pick = c
                break
        if pick is None:
            pick = _sla.nearest_cram(pens[p], taken)
            inv.append(p)
        out[p] = pick
        taken.add(pick)
    return out, inv


def shade_inversions(pens, crams):
    L = {p: _lstar(pens[p]) for p in pens}
    G = {p: _lstar(_sla.cram_rgb(crams[p])) for p in crams}
    bad = []
    ps = sorted(crams)
    for i, a in enumerate(ps):
        for b in ps[i + 1:]:
            if (L[a] - L[b] > EPS_L and G[a] < G[b] - 1e-9) or (L[b] - L[a] > EPS_L and G[b] < G[a] - 1e-9):
                bad.append([a, b])
    return bad


# ------------------------------------------------------------------------------------------ accounting
def classify_reader(key, subround, model, evidence=None):
    """-> (class, why, manifest_status, corrected_status).  Classes: player, presentation, present, conditional,
    absent, unresolved.  `evidence` = PROMT-ID-0341 source evidence for this subround {stable_id: {status,...}};
    it only replaces a manifest UNRESOLVED / NO_SCHEDULE status (never weakens a manifest PROVEN status)."""
    if PLAYER_RE.match(key):
        return "player", "persistent player / carried weapon", None, None
    sid = model.resolve(map_key=key, object_id=key) if model else None
    if not sid:
        return "unresolved", "not governed by the appearance manifest (unresolved consumer)", None, None
    leg = model.legality(sid, subround)
    corrected = leg
    ev = (evidence or {}).get(sid)
    if ev and ev.get("status") and leg not in ("PROVEN_APPEARS", "CONDITIONAL_PROVEN", "PROVEN_ABSENT"):
        corrected = ev["status"]
    elif ev and ev.get("supersedes_manifest_absence") and leg == "PROVEN_ABSENT" and ev.get("status") in ("PROVEN_APPEARS", "CONDITIONAL_PROVEN", "UNRESOLVED"):
        corrected = ev["status"]        # PROMT-ID-0343: ROM evidence of presence keeps the entries protected
        #                                 PROMT-ID-0345: a census PROVISIONAL placement only reopens the absence (UNRESOLVED)
    src = "" if corrected == leg else " (original arcade source; manifest says %s)" % leg
    if sid.startswith("presentation."):
        return "presentation", "persistent presentation (HUD / game-over) — drawn over gameplay", leg, corrected
    if corrected == "PROVEN_ABSENT":
        return "absent", "proven absent from " + subround + src, leg, corrected
    if corrected == "PROVEN_APPEARS":
        return "present", "appears in " + subround + src, leg, corrected
    if corrected == "CONDITIONAL_PROVEN":
        return "conditional", "conditionally appears in " + subround + src, leg, corrected
    return "unresolved", "appearance in %s %s (unresolved consumer)" % (subround, leg), leg, corrected


def consumer_accounting(profile, ctx, line, *, exclude_key=None, model=None, names=None, evidence=None,
                        runtime_terrain=None, terrain_requirement=None):
    """Per-entry readers of `line` in stage context `ctx`.  Returns {words, entries[16], available, protected, ...}.

    evidence          PROMT-ID-0341 source evidence {stable_id: {...}} for the stage's subround (or None)
    runtime_terrain   {line: {pen: {"cells": n, "banks": [...]}}} — terrain the CURRENT runtime draws on this
                      stage's lines when no producer consumes its authored Layer A (compile_pc080sn record_map
                      default: raw arcade pens on Line 3).  Missing authored terrain is never treated as free.
    terrain_requirement  summary of the stage's terrain palette requirement (banks / colours not yet authored)."""
    if line not in (0, 1, 2, 3):
        raise PopulationError("line must be 0-3")
    sr = subround_of(ctx)
    palette, _origin, maps = _pr.legacy_effective(profile, ["context:gameplay", ctx])
    words = [palette.get(_pr.slot_key(line, i)) for i in range(16)]
    names = names or {}
    local = ((profile.get("context_policies") or {}).get(ctx) or {}).get("usage_palette_mappings") or {}
    ent = [{"entry": i, "word": words[i], "readers": [], "protect": []} for i in range(16)]
    for key, m in sorted((maps.get("usage_palette_mappings") or {}).items()):
        if key == exclude_key or not isinstance(m, dict) or m.get("line") != line:
            continue
        cls, why, mst, cst = classify_reader(key, sr, model, evidence)
        for pen, ix in (m.get("index_map") or {}).items():
            ix = int(ix)
            if ix == 0 or not 0 <= ix <= 15:
                continue
            r = {"kind": "sprite", "key": key, "name": names.get(key) or key, "class": cls, "why": why,
                 "scope": "stage" if key in local else "game", "manifest_status": mst, "status": cst}
            if r not in ent[ix]["readers"]:
                ent[ix]["readers"].append(r)
    own_terrain = ((profile.get("context_policies") or {}).get(ctx) or {}).get("plane_usage_palette_mappings") or {}
    terr = {}
    for uid, m in own_terrain.items():
        if isinstance(m, dict) and m.get("line") == line:
            for ix in (m.get("index_map") or {}).values():
                terr[int(ix)] = terr.get(int(ix), 0) + 1
    for ix, n in terr.items():
        if 0 < ix <= 15:
            ent[ix]["readers"].append({"kind": "terrain", "key": "layer_a_authored", "name": "%d authored Layer-A tile mapping(s)" % n,
                                       "class": "terrain_authored", "why": "this stage's authored terrain (Layer A)", "scope": "stage"})
    rt = ((runtime_terrain or {}).get(line)) or {}
    for pen, info in sorted(rt.items(), key=lambda kv: int(kv[0])):
        ix = int(pen)
        if 0 < ix <= 15:
            ent[ix]["readers"].append({"kind": "terrain", "key": "layer_a_runtime", "class": "terrain_runtime",
                                       "name": "%d terrain cells, arcade bank%s %s" % (info.get("cells", 0), "s" if len(info.get("banks", [])) > 1 else "", "/".join(info.get("banks", []))),
                                       "why": "current runtime terrain (unauthored: raw arcade pen %d on Line %d)" % (ix, line), "scope": "runtime"})
    anim = set(int(x) for x in (((profile.get("line_owners") or {}).get(str(line)) or {}).get("animated_indices") or []))
    available, protected = [], []
    for e in ent:
        i = e["entry"]
        if i == 0:
            e["protect"].append("transparent / backdrop entry")
        if i in anim:
            e["protect"].append("animated (changes during play)")
        if line == 2:
            e["protect"].append("Line 2 is the arcade Layer B")
        for r in e["readers"]:
            if r["class"] != "absent":
                e["protect"].append(r["why"] + ": " + r["name"])
        if e["protect"]:
            e["state"] = "protected"
            protected.append(i)
        elif e["word"] is None:
            e["state"] = "empty"
            available.append(i)
        else:
            e["state"] = "reclaimable" if e["readers"] else "unused"
            available.append(i)
    classes = {}
    for e in ent[1:]:
        for c in sorted({r["class"] for r in e["readers"]}):
            classes.setdefault(c, []).append(e["entry"])
    tnote = []
    if terr:
        tnote.append("%d authored Layer-A mapping(s) of this stage read this line" % sum(terr.values()))
    if rt:
        tnote.append("the current runtime draws this stage's unauthored terrain on this line (pens %s)" % sorted(int(p) for p in rt))
    if not tnote:
        tnote.append("no terrain of this stage reads this line" + (" (runtime terrain accounted)" if runtime_terrain is not None
                                                                   else " in the profile (runtime terrain not accounted)"))
    out = {"words": words, "entries": ent, "available": available, "protected": protected,
           "animated": sorted(anim), "subround": sr, "line": line, "classes": classes,
           "terrain_mappings": sum(terr.values()), "runtime_terrain_pens": sorted(int(p) for p in rt),
           "terrain_note": "; ".join(tnote), "terrain_requirement": terrain_requirement,
           "evidence_applied": sorted({r["key"] for e in ent for r in e["readers"]
                                       if r.get("status") and r.get("manifest_status") and r["status"] != r["manifest_status"]})}
    out["terrain_ops"] = terrain_ops_view(out)
    return out


def terrain_ops_view(acc):
    """PROMT-ID-0342: the SAME accounting as seen by a Layer-A (terrain) operation on this line.

    sprite_reserved   entries read by a sprite that can appear here (player/weapon, HUD, confirmed, conditional,
                      unresolved, or this stage's own authored sprite mapping) — never written by terrain
                      operations (exact-colour reuse leaves the word unchanged and stays possible)
    absent_only       entries whose only sprite readers are PROVEN ABSENT in this stage — not reserved
    authored          entries read by this stage's authored Layer-A mappings (the terrain operation's own
                      tiles: plan_legacy keeps or re-plans them)
    runtime_fallback  pens the current runtime draws unauthored terrain with (record_map default).  NOT a
                      reservation for Layer-A authoring — authoring is what replaces the fallback — but it IS
                      for sprite operations (consumer_accounting protects it)
    Sprite operations use consumer_accounting's ``available``/``protected`` (terrain_authored and
    terrain_runtime both protect)."""
    view = {"sprite_reserved": [], "absent_only": [], "authored": [], "runtime_fallback": [], "owners": {}}
    for e in acc["entries"][1:]:
        i, rd = e["entry"], e["readers"]
        spr = [r for r in rd if r["kind"] == "sprite"]
        keep = [r for r in spr if r["class"] != "absent"]
        if keep:
            view["sprite_reserved"].append(i)
        elif spr:
            view["absent_only"].append(i)
        if any(r["class"] == "terrain_authored" for r in rd):
            view["authored"].append(i)
        if any(r["class"] == "terrain_runtime" for r in rd):
            view["runtime_fallback"].append(i)
        if i in acc["animated"]:
            owner = "animated"
        elif keep:
            owner = "sprite"
        elif any(r["class"] == "terrain_authored" for r in rd):
            owner = "terrain_authored"
        elif any(r["class"] == "terrain_runtime" for r in rd):
            owner = "runtime_fallback"
        elif spr:
            owner = "absent_only"
        else:
            owner = "free"
        view["owners"][str(i)] = owner
    return view


# ------------------------------------------------------------------------------------------ planning
def _check_target(profile, ctx, key):
    if not ctx or not ctx.startswith("PAL-R") or ctx == "PAL-R1-S1-PLANEA-OUTDOOR":
        raise PopulationError("stage-local population needs a single static stage context (PAL-R#-S#-...); "
                              "R1-S1 authors on the shared Round-1 phase context")
    if ctx in (((profile.get("progressive") or {}).get("scenes")) or {}):
        raise PopulationError("%s uses Test 3.0 sprite bindings: use the family editor scopes" % ctx)
    if not key or PLAYER_RE.match(key):
        raise PopulationError("Rastan and his carried weapons keep their game-wide mapping")


def plan_line(profile, ctx, key, pens, line, *, model=None, names=None, evidence=None, runtime_terrain=None,
              terrain_requirement=None):
    """One destination line.  pens = [{src_index, rgb, pixels}] (the family's colours over every frame)."""
    _check_target(profile, ctx, key)
    if line == 2:
        raise PopulationError("Line 2 is the arcade Layer B (protected); choose Line 0, 1 or 3")
    if line not in LINES:
        raise PopulationError("line must be 0, 1 or 3")
    src = {}
    for p in pens:
        si = int(p["src_index"])
        if 1 <= si <= 15:
            src[si] = [int(v) for v in p["rgb"]]
    if not src:
        raise PopulationError("this family has no opaque source colours")
    acc = consumer_accounting(profile, ctx, line, exclude_key=key, model=model, names=names, evidence=evidence,
                              runtime_terrain=runtime_terrain, terrain_requirement=terrain_requirement)
    words = acc["words"]
    crams, inv = quantize_family(src)
    forbid = set(acc["animated"]) | {0}
    placements, words_after, written = _sla.place_banks([(key, {p: _sla.cram_rgb(c) for p, c in crams.items()})],
                                                         words, acc["available"], forbid=forbid)
    pl = placements[key]
    pen_rows = []
    for p in sorted(src):
        row = {"pen": p, "arcade_rgb": src[p], "cram": crams[p], "de": round(_sla.de00(src[p], _sla.cram_rgb(crams[p])), 2)}
        if pl["status"] == "placed":
            e = pl["map"][str(p)]
            row.update(entry=e, how="reused" if str(e) not in pl["added"] else "added",
                       same_index=(e == p))
        pen_rows.append(row)
    base = {"model": "stage_local_sprite", "ctx": ctx, "subround": acc["subround"], "key": key, "line": line,
            "status_label": STATUS, "accounting": acc, "pens": pen_rows,
            "shade_order": {"preserved": not shade_inversions(src, crams), "inversions": shade_inversions(src, crams),
                            "fallback_pens": inv},
            "line_before": words}
    if pl["status"] != "placed":
        # all or nothing: show the real conflict and what is left over
        reuse = {p for p in src if any(words[e] == crams[p] for e in range(1, 16) if e not in forbid)}
        need = [r for r in pen_rows if r["pen"] not in reuse]
        base.update(fits=False, line_after=words, written={},
                    conflict={"needs_new": len(need), "available": len(acc["available"]),
                              "available_entries": acc["available"],
                              "reusable_pens": sorted(reuse), "remaining_colours": need,
                              "protected": [{"entry": e["entry"], "word": e["word"], "why": e["protect"]}
                                            for e in acc["entries"] if e["entry"] and e["protect"]],
                              "reason": "%s needs %d new entr%s on Line %d in %s; only %d %s available (protected entries are never overwritten)" %
                                        (names.get(key, key) if names else key, len(need), "y" if len(need) == 1 else "ies",
                                         line, acc["subround"], len(acc["available"]),
                                         "is" if len(acc["available"]) == 1 else "are")},
                    summary={"pens": len(src), "reused": 0, "added": 0, "kept_index": 0})
        return base
    after = copy.deepcopy(profile)
    cp = after.setdefault("context_policies", {}).setdefault(ctx, {})
    for e, w in sorted(written.items()):
        cp.setdefault("tpl", {}).setdefault(str(line), {})[str(e)] = w
    m = {"line": line, "index_map": {str(p): int(pl["map"][str(p)]) for p in sorted(src)}, "status": STATUS}
    cp.setdefault("usage_palette_mappings", {})[key] = m
    reused = sum(1 for r in pen_rows if r["how"] == "reused")
    base.update(fits=True, line_after=words_after, written={str(e): w for e, w in sorted(written.items())},
                mapping=m, profile=after,
                reclaimed=[e for e in map(int, pl["added"]) if acc["entries"][e]["word"] is not None],
                summary={"pens": len(src), "reused": reused, "added": len(src) - reused,
                         "kept_index": sum(1 for r in pen_rows if r.get("same_index")),
                         "mean_de": round(sum(r["de"] for r in pen_rows) / len(pen_rows), 2),
                         "worst_de": max(r["de"] for r in pen_rows)})
    return base


def plan(profile, ctx, key, pens, line, *, model=None, names=None, validate=None, producer=None, evidence=None,
         runtime_terrain=None, terrain_requirement=None):
    """derive (line = 0/1/3) or autofill (line = 'auto').  Returns one proposal; nothing is written."""
    if line == "auto":
        tries = []
        for ln in LINES:
            try:
                tries.append(plan_line(profile, ctx, key, pens, ln, model=model, names=names, evidence=evidence,
                                       runtime_terrain=runtime_terrain, terrain_requirement=terrain_requirement))
            except PopulationError as e:
                tries.append({"line": ln, "fits": False, "conflict": {"reason": str(e)}})
        fit = [t for t in tries if t.get("fits")]
        if fit:
            best = min(fit, key=lambda t: (t["summary"]["added"], t["summary"]["mean_de"], t["line"]))
        else:
            best = min(tries, key=lambda t: ((t.get("conflict") or {}).get("needs_new", 99) - (t.get("conflict") or {}).get("available", 0), t["line"]))
        best["op"] = "autofill"
        best["candidates"] = [{"line": t["line"], "fits": bool(t.get("fits")),
                               "added": (t.get("summary") or {}).get("added"), "reused": (t.get("summary") or {}).get("reused"),
                               "mean_de": (t.get("summary") or {}).get("mean_de"),
                               "reason": (t.get("conflict") or {}).get("reason")} for t in tries]
        res = best
    else:
        res = plan_line(profile, ctx, key, pens, int(line), model=model, names=names, evidence=evidence,
                        runtime_terrain=runtime_terrain, terrain_requirement=terrain_requirement)
        res["op"] = "derive"
    if res.get("fits"):
        if validate:
            validate(res["profile"])
        res["producer"] = producer(res["profile"]) if producer else None
    return res
