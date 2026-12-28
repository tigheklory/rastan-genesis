#!/usr/bin/env python3
"""PROMT-ID-0326 real-browser verification: restored line-level scene palette authoring (Palette Composer v0.12.0).

Tests (a disposable copy of editor_policy/, a branched copy of Test 3.0, headless Windows Chrome — same harness
as 0312-0321).  Production profiles must be byte-identical afterwards.

  A  Derive Scene Palette -> Line 3 on a stage whose Layer A still needs authoring (R3-S2 castle)
  B  incremental: Derive -> Line 1 for the remaining banks; Line 3 and its mappings preserved
  C  Auto-map Current Scene -> Line 3 onto existing colours: mappings change, palette words do not
  D  Move Arcade Bank -> Line 1: only that bank's tiles move; unrelated banks unchanged
  E  sprite family: Map family -> Line 0 (closest existing colours), every frame/facing/piece consistent
  F  R3-S1 progressive: animated (waterfall) entries protected, shared-encoding rule, production compiler
  G  Undo / Redo / Save / Reload of a progressive operation, then the offline producers on the saved profile
  H  regression spot checks: Position navigation, family editor, manual pen mapping, reward objects, Clear Line

    python3 tools/graphics_editor/verify_scene_line_authoring.py
        -> analysis/graphics_optimizer/palette_composer_line_authoring_0326/*.png + results.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
from verify_progressive_browser import CDP, CHROME_DEFAULT  # noqa: E402

PROFILE = "Test_3_0"
COPY = "la0326_disposable"
OUTDIR = ROOT / "analysis/graphics_optimizer/palette_composer_line_authoring_0326"
R3S2 = "PAL-R3-S2-PLANEA-CASTLE"
R3S1 = "PAL-R3-S1-PLANEA-OUTDOOR"

JS_PROP = "JSON.stringify((()=>{const p=LAUTH.proposal;if(!p)return null;const r=p.res;return {op:p.op,line:p.line,bank:p.bank,model:r.model,summary:r.summary,written:r.written,before:r.line_before,after:r.line_after,prot:r.protected_entries,others:r.entries_read_by_others,banks:r.banks.map(b=>[b.bank,b.status,b.mapped,b.tiles,b.reason]),producer:r.producer,scope:r.scope,enc:(r.encoding_blocked||[]).length,own:r.ownership?{reserved:r.ownership.terrain_ops.sprite_reserved,absent:r.ownership.terrain_ops.absent_only,runtime:r.ownership.terrain_ops.runtime_fallback,game:r.ownership.game_wide_sprite_entries,sub:r.ownership.subround}:null}})())"
JS_LEG = "JSON.stringify((()=>{const cp=(POL.context_policies||{})['%s']||{};return {maps:cp.plane_usage_palette_mappings||{},tpl:cp.tpl||{}}})())"
CANON = "(function canon(v){if(Array.isArray(v))return '['+v.map(canon).join(',')+']';if(v&&typeof v==='object')return '{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canon(v[k])).join(',')+'}';return JSON.stringify(v)})(POL.progressive)"
JS_CANVAS = r"""(()=>{const cv=document.querySelector('#center canvas.segcanvas');if(!cv)return null;const d=cv.getContext('2d').getImageData(0,0,cv.width,cv.height).data;
 let h=0,grey=0,n=0;for(let i=0;i<d.length;i+=4){h=(h*31+d[i]+d[i+1]*7+d[i+2]*13)>>>0;if(d[i]===60&&d[i+1]===60&&d[i+2]===72)grey++;n++;}return {hash:h,grey,n}})()"""


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def driver(args):
    import socket
    import urllib.request
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    udd = tempfile.mkdtemp(prefix="p0326_chrome_")
    s = socket.socket(); s.bind(("127.0.0.1", 0)); dport = s.getsockname()[1]; s.close()
    proc = subprocess.Popen([args.chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
                             f"--user-data-dir={udd}", f"--remote-debugging-port={dport}", "--remote-debugging-address=127.0.0.1",
                             "--window-size=1920,1080", "about:blank"])
    checks, log, facts = [], [], {}

    def check(name, ok, detail=""):
        checks.append({"check": name, "pass": bool(ok), "detail": detail})
        log.append(("PASS " if ok else "FAIL ") + name + (" — " + json.dumps(detail, ensure_ascii=False)[:600] if detail != "" else ""))

    try:
        tgt = None
        for _ in range(120):
            try:
                tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{dport}/json/list", timeout=2).read())
                tgt = next(t for t in tabs if t.get("type") == "page"); break
            except Exception:
                time.sleep(0.25)
        c = CDP(tgt["webSocketDebuggerUrl"]); c.call("Page.enable"); c.call("Runtime.enable")
        settle = lambda t=0.8: time.sleep(t)
        shot = lambda name: c.shot(str(out / f"1920x1080_{name}.png"))
        J = lambda e: json.loads(c.js(e))

        def set_sel(sel, value):
            c.js(f"(()=>{{const s=document.querySelector('{sel}');s.value='{value}';s.dispatchEvent(new Event('change'));return true}})()")

        def tab(t):
            c.js(f"document.querySelector('.tabs button[data-t={t}]').click();true"); settle(1.2)

        def bar_ready():
            c.wait("!!(TAB==='layera' && document.querySelector('#linebar') && LA && LA_SCENE===ACTIVE_SCENE)", 120, "line bar")
            settle(0.6)

        def set_line(l):
            set_sel("#lalinesel", l); bar_ready()

        def run_op(op, replace=False, bank=None, existing=False):
            c.js(f"(()=>{{const r=document.querySelector('#lareplace');if(r.checked!=={str(replace).lower()}){{r.checked={str(replace).lower()};r.dispatchEvent(new Event('change'));}}return true}})()")
            if bank:
                set_sel("#labanksel", bank)
                set_sel("#lamovemode", "existing" if existing else "add")
            c.js(f"document.querySelector('#linebar button[data-op={op}]').click();true")
            c.wait("!!(LAUTH.proposal || document.querySelector('#lapropbox .vitem.ERROR'))", 180, f"proposal {op}")
            settle(0.6)
            return J(JS_PROP)

        def apply():
            c.js("document.querySelector('#laapply').click();true")
            c.wait("!LAUTH.proposal && !!document.querySelector('#lapropbox .vitem.PASS')", 60, "apply")
            settle(0.8)

        def genesis_map():
            c.js("LAVIEW='map';LAMAPMODE='genesis';LAMAP=null;renderLayerA($('#list'));true")
            c.wait("!!(LAMAP && LAMAP._scene===ACTIVE_SCENE && document.querySelector('#center canvas.segcanvas'))", 120, "map")
            settle(1.0)
            return c.js(JS_CANVAS)

        c.call("Emulation.setDeviceMetricsOverride", width=1920, height=1080, deviceScaleFactor=1, mobile=False)
        c.call("Page.navigate", url=args.url)
        c.wait("document.readyState==='complete' && typeof POL!=='undefined' && POL && O && window.WS && window.LAUTH", 180, "boot")
        c.js("window._errs=[];window.addEventListener('error',e=>_errs.push(e.message+' @ '+((e.error&&e.error.stack)||'').slice(0,300)));window.addEventListener('unhandledrejection',e=>_errs.push(String(e.reason)+' @ '+((e.reason&&e.reason.stack)||'').slice(0,400)));"
             "window.alert=m=>{(window._alerts=window._alerts||[]).push(String(m))};window.confirm=()=>true;try{localStorage.clear()}catch(e){};true")
        c.wait(f"[...document.querySelectorAll('#profile option')].some(o=>o.value==='{PROFILE}')", 60, "profiles")
        set_sel("#profile", PROFILE)
        c.wait(f"POL && POL.profile_id==='{PROFILE}' && isV2()", 120, "Test 3.0 load")
        c.js(f"(()=>{{document.querySelector('#newprofile').value='{COPY}';document.querySelector('#branch').click();return true}})()")
        c.wait(f"POL && POL.profile_id==='{COPY}' && isV2() && !(POL._v2&&POL._v2.read_only)", 120, "editable copy")
        c.wait("document.querySelectorAll('.srp-cell').length>0", 60, "stage cells")
        c.js("document.documentElement.style.setProperty('--left-w','470px');true")
        check("editor is v0.12.0 or later and loads the line-authoring module", c.js("document.querySelector('#appver').textContent") in ("v0.12.0", "v0.13.0", "v0.14.0", "v0.15.0", "v0.16.0", "v0.17.0", "v0.18.0", "v0.19.0", "v0.19.1", "v0.19.2", "v0.19.3", "v0.20.0", "v0.21.0", "v0.22.0") and c.js("!!window.LAUTH"))

        # ================================================= A: Derive Scene Palette -> Line 3 (R3-S2, legacy stage)
        c.js("window.srpSelect('R3-S2')")
        c.wait(f"ACTIVE_SCENE==='{R3S2}' && !WS.active()", 90, "R3-S2")
        tab("layera"); bar_ready()
        g0 = genesis_map(); bar_ready()
        set_line(3)
        before = J(JS_LEG % R3S2)
        shot("01_r3s2_line_bar")
        pa = run_op("derive")
        shot("02_r3s2_derive_line3_proposal")
        check("Test A proposal: Derive Scene Palette → Line 3 on R3-S2 proposes new Genesis colours and mappings, lists banks that do not fit, and the build producer accepts it",
              pa and pa["model"] == "legacy" and pa["summary"]["colours_written"] > 0 and pa["summary"]["tiles_mapped"] > 0
              and any(b[1] == "blocked" for b in pa["banks"]) and pa["producer"]["ok"],
              {k: pa[k] for k in ("summary", "written", "banks", "producer")} if pa else None)
        check("Test A cancel leaves the profile unchanged", (c.js("document.querySelector('#lacancel').click();true") and
              J(JS_LEG % R3S2) == before and not c.js("!!LAUTH.proposal")))
        pa = run_op("derive"); apply()
        a_state = J(JS_LEG % R3S2)
        a_maps = {u: m for u, m in a_state["maps"].items() if m["line"] == 3}
        g1 = genesis_map()
        shot("03_r3s2_derive_line3_applied_genesis_map")
        check("Test A applied: Line 3 colours written to R3-S2's own context only, tiles mapped, the Genesis-colour stage map repaints, blocked banks left unmapped",
              len(a_maps) == pa["summary"]["tiles_mapped"] and {k: v for k, v in a_state["tpl"].get("3", {}).items()} == pa["written"]
              and g1["hash"] != g0["hash"] and pa["summary"]["tiles_unmapped"] > 0,
              {"mapped": len(a_maps), "unmapped": pa["summary"]["tiles_unmapped"], "map_hash_before": g0["hash"], "map_hash_after": g1["hash"]})
        others_unchanged = J("JSON.stringify(Object.keys(POL.context_policies).filter(k=>k!=='%s'))" % R3S2)
        # ================================================= B: incremental — the next line (Line 1)
        bar_ready(); set_line(1)
        pb0 = run_op("derive")
        shot("04_r3s2_derive_line1_source_qualified_ownership")
        # PROMT-ID-0342 (supersedes the 0326 expectation "all 15 Line-1 entries protected by game-wide sprite
        # mappings"): R3-S2 uses the 0341 source-qualified accounting — every Line-1 sprite reader is PROVEN ABSENT
        # from R3-S2 (flying demon etc.), so none reserves; the proposal may author Line 1, and says why.
        check("Test B (ownership, 0342): Derive → Line 1 uses the same source-qualified accounting as sprite authoring — the 15 entries game-wide sprite mappings read are all read only by sprites proven absent from R3-S2, none is reserved, and Derive proposes new Line-1 colours",
              pb0 and pb0["own"] and pb0["own"]["reserved"] == [] and len(pb0["own"]["game"]) == 15 and pb0["own"]["absent"] == list(range(1, 16))
              and pb0["summary"]["colours_written"] > 0 and pb0["producer"]["ok"] and c.js("!!document.querySelector('#laownership')"),
              {"ownership": pb0["own"] if pb0 else None, "summary": pb0["summary"] if pb0 else None})
        c.js("document.querySelector('#lacancel').click();true")
        pb = run_op("automap")
        shot("05_r3s2_automap_line1_incremental_proposal")
        apply()
        b_state = J(JS_LEG % R3S2)
        b_l1 = {u: m for u, m in b_state["maps"].items() if m["line"] == 1}
        check("Test B: continuing on Line 1 (its existing colours) maps the remaining tiles; every Line 3 colour and mapping from Test A is preserved; Line 1 words unchanged",
              pb and pb["producer"]["ok"] and len(b_l1) == pb["summary"]["new_mappings"] > 0 and pb["written"] == {} and pb["before"] == pb["after"] and
              all(b_state["maps"][u] == m for u, m in a_maps.items()) and b_state["tpl"]["3"] == a_state["tpl"]["3"],
              {"line1_mapped": len(b_l1), "still_unmapped": pb["summary"]["tiles_unmapped"] if pb else None})
        genesis_map(); shot("06_r3s2_after_line1_genesis_map")
        # ================================================= C: Auto-map Current Scene -> Line 3 (populated), replace
        bar_ready(); set_line(3)
        pc = run_op("automap", replace=True)
        shot("07_r3s2_automap_line3_replace_proposal")
        apply()
        c_state = J(JS_LEG % R3S2)
        changed = {u for u, m in c_state["maps"].items() if b_state["maps"].get(u) != m}
        check("Test C: Auto-map Current Scene → populated Line 3 (Replace ticked) re-maps tiles onto Line 3's existing colours — new and replaced mappings are reported separately, palette words unchanged",
              pc and pc["written"] == {} and pc["before"] == pc["after"] and c_state["tpl"] == b_state["tpl"] and pc["producer"]["ok"] and
              len(changed) == pc["summary"]["new_mappings"] + pc["summary"]["replaced"] and pc["summary"]["replaced"] > 0 and
              all(c_state["maps"][u]["line"] == 3 for u in changed),
              {"changed": len(changed), "new": pc["summary"]["new_mappings"] if pc else None, "replaced": pc["summary"]["replaced"] if pc else None,
               "unchanged": pc["summary"]["unchanged"] if pc else None, "blocked": pc["summary"]["tiles_unmapped"] if pc else None})
        # ================================================= D: Move Arcade Bank -> Line 1
        placed = sorted((b for b in pa["banks"] if b[1] == "placed"), key=lambda b: b[3])
        bank_d = placed[0][0]                       # the smallest bank Derive put on Line 3
        bar_ready(); set_line(1)
        pd = run_op("move", bank=bank_d, existing=True)
        shot("08_r3s2_move_bank_line1_proposal")
        apply()
        d_state = J(JS_LEG % R3S2)
        moved = {u for u, m in d_state["maps"].items() if m != c_state["maps"].get(u)}
        check("Test D: Move bank %s → Line 1 changes only that bank's tiles (now all on Line 1); every other bank's mappings are unchanged; producer accepts" % bank_d,
              pd and pd["producer"]["ok"] and moved and all(d_state["maps"][u]["line"] == 1 for u in moved)
              and len(moved) == pd["summary"]["replaced"] + pd["summary"]["new_mappings"]
              and all(d_state["maps"][u] == m for u, m in c_state["maps"].items() if u not in moved),
              {"bank": bank_d, "moved": len(moved), "summary": pd["summary"] if pd else None, "banks": pd["banks"] if pd else None})
        genesis_map(); shot("09_r3s2_after_move_bank_genesis_map")
        # Clear Line (existing behaviour) on the same stage, then Undo it
        bar_ready(); set_line(1)
        c.js("document.querySelector('#laclear').click();true"); settle(1.0)
        cl = J(JS_LEG % R3S2)
        cleared = not any(m["line"] == 1 for m in cl["maps"].values()) and all(v is None for v in cl["tpl"].get("1", {}).values())
        c.js("undo();true"); settle(1.0)
        un = J(JS_LEG % R3S2)
        check("Clear Line 1 (existing behaviour) empties Line 1 colours + mappings at R3-S2 only, and Undo restores them",
              cleared and un == d_state and J("JSON.stringify(Object.keys(POL.context_policies).filter(k=>k!=='%s'))" % R3S2) == others_unchanged,
              {"cleared": cleared, "l1_maps_after_clear": sum(1 for m in cl["maps"].values() if m["line"] == 1), "tpl1_after_clear": cl["tpl"].get("1"),
               "undo_equal": un == d_state, "scope": c.js("SCOPE"), "status": c.js("document.querySelector('#status').textContent"),
               "alerts": c.js("(window._alerts||[]).slice(-2)")})

        # ================================================= E: sprite family -> Line N (R3-S1 family editor)
        c.js("window.srpSelect('R3-S1')")
        c.wait(f"ACTIVE_SCENE==='{R3S1}' && WS.active() && WS.ready()", 120, "R3-S1")
        tab("objects")
        fam = "enemy.field.family1"
        key = c.js(f"(WS.families().get('{fam}')||[])[0]")
        c.js(f"WS.selectSprite({json.dumps(key)});true")
        c.wait(f"!!(WS.family && WS.family.use==='{fam}' && WS.family.model && document.querySelector('[data-act=famlinemap]'))", 120, "family editor")
        c.js("WS.setScope('subround');true"); settle(1.0)
        c.wait("!!document.querySelector('[data-act=famlinemap]')", 60, "family buttons")
        set_sel("#famautoline", 0)
        c.js("document.querySelector('[data-act=famlinemap]').click();true")
        c.wait("!!document.querySelector('[data-act=famlineapply]')", 120, "family proposal")
        settle(0.8); shot("10_r3s1_family_line0_proposal")
        c.js("document.querySelector('[data-act=famlineapply]').click();true")
        c.wait(f"!!(WS.family && WS.family.model && WS.family.use==='{fam}') && !document.querySelector('[data-act=famlineapply]') && /Mapped/.test(document.querySelector('#status').textContent)", 120, "family apply")
        settle(1.5); shot("11_r3s1_family_line0_applied")
        fe = J(f"""JSON.stringify((()=>{{const sc=POL.progressive.scenes['{R3S1}'],B=POL.progressive.bindings,ids=new Set();
            Object.values(sc.sprite_assignments).forEach(ps=>ps.forEach(p=>{{const b=B[p.binding];if(b&&b.use==='{fam}')ids.add(p.binding);}}));
            const bs=[...ids].map(i=>B[i]);const per={{}};bs.forEach(b=>b.opaque_pens.forEach(p=>{{(per[p]=per[p]||new Set()).add(b.line+':'+b.index_map[p]);}}));
            return {{n:bs.length,lines:[...new Set(bs.map(b=>b.line))],inconsistent:Object.entries(per).filter(([p,s])=>s.size>1).map(([p])=>p)}}}})())""")
        check("Test E: Map family → Line 0 (closest existing colours) applies to every piece of %s in every frame/facing consistently (one line, one entry per pen)" % fam,
              fe["n"] > 0 and fe["lines"] == [0] and not fe["inconsistent"], fe)
        pcheck = J(f"(async()=>JSON.stringify(await (await fetch('/api/sprite_family/producer',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{profile_id:POL.profile_id,scene:'{R3S1}',working:POL,use:'{fam}',bank:52}})}})).json()))()")
        check("Test E producer: the production sprite generator (gen_reindexed_pc090oj.py) accepts the family line mapping", pcheck.get("ok"), {k: pcheck.get(k) for k in ("ok", "error", "summary")})
        c.js("undo();true"); settle(1.0)

        # ================================================= F: R3-S1 progressive — waterfall (animated L3) + masonry derive
        tab("layera")
        c.wait("!!WS.positions", 120, "positions")
        pos = J("JSON.stringify(WS.positions)")
        facts["positions_sample"] = json.dumps(pos)[:600]
        plist = pos["records"]
        wrec = next((p["record"] for p in plist if p["default"] == "waterfall"), None) or \
            next(p["record"] for p in plist if any(o["geo"] == "waterfall" for o in p["options"]))
        mrec = next(p["record"] for p in plist if p.get("default") == "53_54")
        c.js(f"WS.setRecord({wrec});true")
        c.wait(f"!!(WS.record==={wrec} && WS.ready())", 120, "waterfall record")
        if c.js("PROG.state.geo") != "waterfall":
            c.js("WS.setChoice('waterfall');true"); c.wait("PROG.state.geo==='waterfall' && WS.ready()", 60, "waterfall state")
        bar_ready()
        l0_ok = c.js("(()=>{const o=[...document.querySelectorAll('#lalinesel option')];return o[0].disabled&&o[1].disabled&&!o[3].disabled})()")
        set_line(3)
        pf = run_op("move", bank="006", existing=True)
        shot("12_r3s1_waterfall_move_bank006_line3_proposal")
        prog_before = c.js(CANON)
        c.js(f"""(()=>{{const sc=POL.progressive.scenes['{R3S1}'],g=sc.geographies,B=POL.progressive.bindings,w=g.waterfall.assignments,out=[];
            Object.keys(w).filter(u=>u.split('/')[2]==='006'&&B[w[u]].family==='A'&&B[w[u]].line!==3).forEach(u=>{{const ref=B[w[u]],per={{}};
              Object.entries(g).forEach(([gid,geo])=>{{const bid=geo.assignments[u];if(!bid)return;const b=B[bid];per[gid]={{same:b.line===ref.line&&JSON.stringify(b.index_map)===JSON.stringify(ref.index_map)}};}});out.push([u,per]);}});
            window._moved0326=out;return true}})()""")
        apply()
        wf = J(f"""JSON.stringify((()=>{{const g=POL.progressive.scenes['{R3S1}'].geographies,B=POL.progressive.bindings,out={{}};
            Object.entries(g).forEach(([gid,geo])=>{{Object.entries(geo.assignments).forEach(([u,bid])=>{{if(u.split('/')[2]!=='006')return;const b=B[bid];
              (out[gid]=out[gid]||{{l2:0,l3:0,anim:0}});out[gid]['l'+b.line]++;if(b.line===3&&Object.values(b.index_map).some(i=>i===14||i===15))out[gid].anim++;}});}});return out}})())""")
        check("Test F: R3-S1 Lines 0/1 (Round-1 linked, Rastan) are not offered; Move bank 006 → Line 3 in the waterfall configuration keeps the animated entries 14/15 protected, changes no palette words, and the production compiler accepts it",
              l0_ok and pf and pf["model"] == "progressive" and set(pf["prot"]) >= {14, 15} and pf["written"] == {} and pf["before"] == pf["after"]
              and pf["producer"]["ok"] and pf["summary"]["tiles_mapped"] > 0 and all(v["anim"] == 0 for v in wf.values()),
              {"summary": pf["summary"] if pf else None, "protected": pf["prot"] if pf else None, "per_configuration": wf,
               "colour_configurations": pf["scope"]["colour_configurations"] if pf else None})
        enc = J(f"""JSON.stringify((()=>{{const sc=POL.progressive.scenes['{R3S1}'],g=sc.geographies,B=POL.progressive.bindings,moved=window._moved0326||[],bad=[],geos=new Set();
            moved.forEach(([u,old])=>{{const want=B[g.waterfall.assignments[u]];Object.entries(g).forEach(([gid,geo])=>{{const bid=geo.assignments[u];if(!bid)return;const b=B[bid];
              const was=old[gid];if(was===undefined)return;geos.add(gid);if(was.same&&(b.line!==want.line||JSON.stringify(b.index_map)!==JSON.stringify(want.index_map)))bad.push(gid+':'+u);}});}});
            return {{tiles:moved.length,configurations:[...geos].sort(),split:bad.slice(0,8)}}}})())""")
        check("Test F shared encoding: every configuration that drew a moved waterfall tile with the same old encoding now uses the new one (no split encodings)",
              pf["enc"] == 0 and pf["summary"]["kept_elsewhere"] == 0 and enc["tiles"] == pf["summary"]["tiles_mapped"] and not enc["split"], enc)
        prog_after = c.js(CANON)
        # ================================================= G: Undo / Redo / Save / Reload
        c.js("undo();true"); settle(1.0)
        u_ok = c.js(CANON) == prog_before
        c.js("redo();true"); settle(1.0)
        r_ok = c.js(CANON) == prog_after
        c.js("document.querySelector('#save').click();true")
        c.wait("!DIRTY && /saved/.test(document.querySelector('#dirty').textContent)", 120, "save")
        c.js("document.querySelector('#reload').click();true")
        c.wait(f"POL && POL.profile_id==='{COPY}' && !DIRTY && WS.ready()", 120, "reload")
        settle(1.5)
        rl_ok = c.js(CANON) == prog_after
        check("Test G: the progressive operation is ONE Undo step (Undo restores the exact previous profile, Redo the result), and Save + Reload persist it",
              u_ok and r_ok and rl_ok, {"undo": u_ok, "redo": r_ok, "reload": rl_ok})
        # masonry derive (colours written to every configuration sharing Line 2), stale-result guard
        c.js(f"WS.setRecord({mrec});true")
        c.wait(f"!!(WS.record==={mrec} && WS.ready() && PROG.state.geo==='53_54')", 120, "masonry")
        tab("layera"); bar_ready(); set_line(2)
        pm = run_op("derive", replace=True)
        shot("13_r3s1_masonry_derive_line2_proposal")
        # stale guard: change the position before applying -> must be discarded
        c.js(f"WS.setRecord({mrec + 1});true"); c.wait(f"WS.record==={mrec + 1} && WS.ready()", 120, "moved")
        c.js("(()=>{const b=document.querySelector('#laapply');if(b)b.click();return true})()"); settle(0.8)
        stale = c.js("!LAUTH.proposal") and c.js("!DIRTY")
        check("stale proposal guard: changing the position before Apply discards the proposal and changes nothing", stale)
        c.js(f"WS.setRecord({mrec});true"); c.wait(f"!!(WS.record==={mrec} && WS.ready() && PROG.state.geo==='53_54')", 120, "masonry again")
        bar_ready(); set_line(2)
        pm = run_op("derive", replace=True)
        apply()
        mw = J(f"""JSON.stringify((()=>{{const g=POL.progressive.scenes['{R3S1}'].geographies;return Object.fromEntries(Object.entries(g).map(([k,v])=>[k,Object.fromEntries(Object.entries(v.tpl).filter(([s])=>s.startsWith('2/')))]))}})())""")
        wr = pm["written"]
        got = {g: all(mw[g].get("2/" + e) == w for e, w in wr.items()) for g in pm["scope"]["colour_configurations"]}
        check("Test F masonry: Derive → Line 2 (replace) adds colours to free Line-2 entries in every configuration that shares Line 2 (%d), maps the fitting banks, keeps shared-encoding tiles, and the production compiler accepts it" % len(pm["scope"]["colour_configurations"]),
              pm and pm["producer"]["ok"] and wr and all(got.values()) and pm["summary"]["tiles_mapped"] > 0,
              {"written": wr, "configurations": got, "summary": pm["summary"], "banks": pm["banks"]})
        genesis_map(); shot("14_r3s1_masonry_after_derive_genesis_map")
        c.js("document.querySelector('#save').click();true")
        c.wait("!DIRTY && /saved/.test(document.querySelector('#dirty').textContent)", 120, "save 2")
        facts["saved_profile"] = COPY

        # ================================================= H: regression spot checks
        tab("objects")
        c.js("window.srpSelect('R1-S1')")
        c.wait("ACTIVE_SCENE==='PAL-R1-S1-PLANEA-OUTDOOR' && !WS.active()", 90, "R1-S1")
        settle(1.5)
        c.wait("[...document.querySelectorAll('#list .groupbar button')].some(b=>b.textContent==='All sprites')", 60, "All sprites")
        c.js("[...document.querySelectorAll('#list .groupbar button')].find(b=>b.textContent==='All sprites').click();true"); settle(1.0)
        rw = c.js("[...document.querySelectorAll('#list .row.sprow .nm')].filter(n=>/^Gameplay Reward Kind \\d\\d/.test(n.textContent)).length")
        tab("layera"); bar_ready()
        lb = c.js("(()=>{const o=[...document.querySelectorAll('#lalinesel option')];return o.map(x=>x.textContent)})()")
        shot("15_r1s1_line_bar")
        check("Test H: R1-S1 (legacy, consumed by the build) shows the line bar with Line 2 as reuse-only Layer B; the 17 individual reward objects are still listed",
              rw == 17 and "reuse only" in lb[2], {"rewards": rw, "lines": lb})
        facts["js_errors"] = c.js("_errs"); facts["alerts"] = c.js("window._alerts||[]")
        check("no JavaScript errors during the run", not facts["js_errors"], facts["js_errors"])
    except Exception as e:  # noqa: BLE001
        log.append("ERROR " + repr(e))
        try:
            c.shot(str(out / "1920x1080_99_error.png"))
            facts["js_errors"] = c.js("_errs"); facts["alerts"] = c.js("window._alerts||[]"); facts["status"] = c.js("document.querySelector('#status').textContent")
        except Exception:
            pass
    finally:
        proc.terminate()
    Path(args.result).write_text(json.dumps({"checks": checks, "log": log, "facts": facts}, indent=1), encoding="utf-8")


def offline_producers(policy, work):
    """Run the real offline producers on the saved disposable profile (as the production identity, in scratch)."""
    out = []
    saved = policy / (COPY + ".json")
    if not saved.exists():
        return [{"check": "offline producers: saved disposable profile exists", "pass": False, "detail": str(saved)}]
    prof = json.loads(saved.read_text())
    prof["profile_id"] = PROFILE
    tmpd = work / "producer_profile"; tmpd.mkdir()
    tp = tmpd / "Test_3_0.json"; tp.write_text(json.dumps(prof))
    res = {}
    for name, p in (("production", ROOT / "analysis/graphics_optimizer/editor_policy/Test_3_0.json"), ("authored", tp)):
        od = work / ("pc080sn_" + name)
        r = subprocess.run([sys.executable, str(ROOT / "tools/translation/compile_pc080sn_genesis.py"), "--out", str(od),
                            "--boundary-experiment", "--authoring-profile", str(p)], cwd=str(ROOT), capture_output=True, text=True)
        res[name] = (r.returncode, od, (r.stdout + r.stderr)[-400:])
    ok = res["production"][0] == 0 and res["authored"][0] == 0
    diff = sorted(f.name for f in res["production"][1].iterdir()
                  if f.is_file() and (res["authored"][1] / f.name).exists() and sha(f) != sha(res["authored"][1] / f.name)) if ok else []
    out.append({"check": "offline producer: compile_pc080sn_genesis.py --boundary-experiment (the Makefile Layer-A compile) accepts the saved authored profile in a scratch folder (exit 0) and regenerates the native terrain outputs — the R3 cave CRAM and packages differ from the production-profile compile",
                "pass": ok and "r3_cave_cram.bin" in diff, "detail": {"exit": {k: v[0] for k, v in res.items()}, "changed_outputs": diff,
                                                                     "tail": res["authored"][2] if res["authored"][0] else ""}})
    sys.path.insert(0, str(HERE))
    import profile_resolution as pr
    try:
        pr.validate_v2(prof, purpose="authoring", colors=pr.ArcadeColorSource())
        v = True; err = ""
    except pr.ProfileError as e:
        v = False; err = str(e)
    out.append({"check": "offline: saved profile passes the shared v2 resolver validation (profile_resolution.validate_v2)", "pass": v, "detail": err})
    return out


def orchestrate(args):
    from verify_progressive_editor_roundtrip import Client, free_port
    out = Path(args.outdir).resolve() if args.outdir else OUTDIR.resolve()
    out.mkdir(parents=True, exist_ok=True)
    prod_dir = ROOT / "analysis/graphics_optimizer/editor_policy"
    shas0 = {p.name: sha(p) for p in prod_dir.glob("*.json")}
    reg0 = sha(ROOT / "specs/palette_decisions.json")
    work = Path(tempfile.mkdtemp(prefix="p0326_ui_")); policy = work / "editor_policy"
    shutil.copytree(prod_dir, policy)
    port = free_port()
    srv_log = open(work / "server.log", "w")
    srv = subprocess.Popen([sys.executable, str(HERE / "server.py"), str(port)], cwd=str(HERE),
                           env=dict(os.environ, RASTAN_PALETTE_POLICY_DIR=str(policy)), stdout=srv_log, stderr=subprocess.STDOUT)
    cl = Client(port)
    extra = []
    try:
        for _ in range(240):
            try:
                if cl.get("/api/profiles")[0] == 200:
                    break
            except Exception:
                pass
            time.sleep(0.25)
        res = work / "driver_result.json"
        win = lambda p: subprocess.check_output(["wslpath", "-w", str(p)], text=True).strip()
        subprocess.run(["py.exe", "-3", win(Path(__file__)), "--driver", "--url", f"http://localhost:{port}/", "--out", win(out),
                        "--result", win(res), "--chrome", args.chrome], text=True,
                       env=dict(os.environ, PYTHONIOENCODING="utf-8", WSLENV="PYTHONIOENCODING"))
        data = json.loads(res.read_text(encoding="utf-8")) if res.exists() else {"checks": [], "log": ["driver produced no result"], "facts": {}}
        extra += offline_producers(policy, work)
        srv_log.flush()
        tb = [l for l in (work / "server.log").read_text(errors="replace").splitlines() if "Traceback" in l or "Error" in l or "error" in l.lower()]
        data.setdefault("facts", {})["server_errors"] = tb[-12:]
        extra.append({"check": "production editor profiles and specs/palette_decisions.json are byte-identical before and after the run",
                      "pass": {p.name: sha(p) for p in prod_dir.glob("*.json")} == shas0 and sha(ROOT / "specs/palette_decisions.json") == reg0,
                      "detail": len(shas0)})
    finally:
        srv.terminate()
        try:
            srv.wait(10)
        except subprocess.TimeoutExpired:
            srv.kill()
        shutil.rmtree(work, ignore_errors=True)
    data["checks"] = data["checks"] + extra
    npass = sum(c["pass"] for c in data["checks"])
    data.update({"tool": "verify_scene_line_authoring.py", "promt": "PROMT-ID-0326", "profile": PROFILE,
                 "policy": "disposable copy of analysis/graphics_optimizer/editor_policy (deleted after the run)",
                 "summary": f"{npass}/{len(data['checks'])} checks pass"})
    (out / "results.json").write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    print("\n".join(data["log"]))
    for c in extra:
        print(("PASS " if c["pass"] else "FAIL ") + c["check"] + (" — " + json.dumps(c["detail"])[:400] if not c["pass"] else ""))
    print(data["summary"]); print("screenshots:", out)
    ok = data["checks"] and npass == len(data["checks"]) and not any(l.startswith("ERROR") for l in data["log"])
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--driver", action="store_true")
    ap.add_argument("--url"); ap.add_argument("--out"); ap.add_argument("--result")
    ap.add_argument("--outdir", default=None)
    ap.add_argument("--chrome", default=CHROME_DEFAULT)
    a = ap.parse_args()
    return driver(a) if a.driver else orchestrate(a)


if __name__ == "__main__":
    sys.exit(main())
