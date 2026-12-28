#!/usr/bin/env python3
"""PROMT-ID-0342 real-browser verification: ONE source-qualified palette consumer accounting for Layer A (terrain)
and sprite authoring in R3-S2 (Palette Composer v0.16.0).

Disposable copy of editor_policy/, a branched copy of Test 3.0, headless Windows Chrome (same harness as 0326/0341).

  1  Both tabs agree on R3-S2 Line 1: sprite accounting 15 available; the Layer-A Derive -> Line 1 proposal
     reserves no entry for sprites (all Line-1 sprite readers are PROVEN ABSENT), shows the same ownership, and the
     two reservation lists are identical (Lines 1 and 3).
  2  Green Sword Knight Auto-fill -> Line 1 (sprite tab), then Layer A Derive -> Line 1: the knight's entries are
     reserved, never written (exact-colour reuse allowed), knight words unchanged after Apply.
  3  Layer A Derive -> Line 3: the current runtime fallback on Line 3 does not block intentional authoring.
  4  Sprite operations cannot overwrite authored terrain colours: knight Derive -> Line 1 / Line 3 never writes an
     authored-terrain entry; the sprite accounting names them "Terrain — authored mapping".
  5  Undo / Redo / Save / Reload keep the ownership relationships.
  6  Other subrounds (R2-S2 Layer-A plan keeps the game-wide reservation, no ownership block), other contexts, game
     mappings and production profiles unchanged.

    python3 tools/graphics_editor/verify_unified_palette_accounting_0342.py
        -> analysis/graphics_optimizer/unified_palette_accounting_0342/*.png + results.json
"""
from __future__ import annotations

import argparse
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
from verify_subround_sprite_mapping import CANON, sha  # noqa: E402

PROFILE = "Test_3_0"
COPY = "acc0342_disposable"
OUTDIR = ROOT / "analysis/graphics_optimizer/unified_palette_accounting_0342"
R3S2 = "PAL-R3-S2-PLANEA-CASTLE"
R2S2 = "PAL-R2-S2-PLANEA-CASTLE"
KNIGHT = "object:castle.green_sword_knight.r3.n3"
JS_CTX = "JSON.stringify((POL.context_policies||{})['%s']||null)" % R3S2
JS_CTXC = "%s((POL.context_policies||{})['%s'])" % (CANON, R3S2)
JS_EFF = "JSON.stringify((()=>{const s=SCOPE;SCOPE='%s';try{return [0,1,2,3].map(l=>[...Array(16)].map((_,i)=>effCramAt(l,i)))}finally{SCOPE=s}})())"
JS_LPROP = ("JSON.stringify((()=>{const p=LAUTH.proposal;if(!p)return null;const r=p.res;return {line:p.line,summary:r.summary,written:r.written,"
            "before:r.line_before,after:r.line_after,others:r.entries_read_by_others,sprite_entries:r.sprite_entries,producer:r.producer,"
            "banks:r.banks.map(b=>[b.bank,b.status,b.reused||0]),own:r.ownership?{reserved:r.ownership.terrain_ops.sprite_reserved,"
            "absent:r.ownership.terrain_ops.absent_only,authored:r.ownership.terrain_ops.authored,runtime:r.ownership.terrain_ops.runtime_fallback,"
            "owners:r.ownership.terrain_ops.owners,game:r.ownership.game_wide_sprite_entries,avail:r.ownership.sprite_ops_available}:null}})())")


def driver(args):
    import socket
    import urllib.request
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    udd = tempfile.mkdtemp(prefix="p0342_chrome_")
    s = socket.socket(); s.bind(("127.0.0.1", 0)); dport = s.getsockname()[1]; s.close()
    proc = subprocess.Popen([args.chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
                             f"--user-data-dir={udd}", f"--remote-debugging-port={dport}", "--remote-debugging-address=127.0.0.1",
                             "--window-size=1920,1080", "about:blank"])
    checks, log, facts = [], [], {}

    def check(name, ok, detail=""):
        checks.append({"check": name, "pass": bool(ok), "detail": detail})
        log.append(("PASS " if ok else "FAIL ") + name + (" — " + json.dumps(detail, ensure_ascii=False)[:700] if detail != "" else ""))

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

        # ---- sprite tab (0341 harness)
        def stage(sr, scene):
            c.js(f"window.srpSelect('{sr}');true")
            c.wait(f"ACTIVE_SCENE==='{scene}'", 90, sr); settle(1.5)

        def sprites(sr, scene):
            tab("objects"); stage(sr, scene)
            c.wait("!!document.querySelector('#list .row.sprow')", 60, "sprite rows")

        def pick(key):
            ok = c.js(f"""(()=>{{const rows=[...document.querySelectorAll('#list .row.sprow')];
              for(const r of rows){{r.click();if(U&&MK(U)==='{key}')return true;}}return false}})()""")
            settle(1.0)
            c.wait("!!document.querySelector('#uscope') && !!document.querySelector('#previews img.pimg')", 60, "family panel")
            settle(1.0)
            c.js("document.querySelector('#uscope button[data-uscope=local]').click();true"); settle(0.8)
            return ok

        def explain():
            c.js("document.querySelector('#uscope button[data-act=uexplain]').click();true")
            c.wait("!!document.querySelector('#lpexplain')", 180, "accounting panel"); settle(1.0)
            return J("JSON.stringify(LPOP.accounting)")

        def sproposal(sel):
            c.js(f"document.querySelector('{sel}').click();true")
            c.wait("!!(window.LPOP && LPOP.proposal) || /Not possible/.test(document.querySelector('#status').textContent)", 180, "proposal")
            settle(1.2)
            return J("JSON.stringify(LPOP.proposal?(({res})=>({line:res.line,fits:res.fits,written:res.written,mapping:res.mapping||null,"
                     "available:res.accounting.available,protected:res.accounting.protected,candidates:res.candidates||null,conflict:res.conflict||null,"
                     "producer:res.producer}))(LPOP.proposal):null)")

        # ---- Layer A tab (0326 harness)
        def bar_ready():
            c.wait("!!(TAB==='layera' && document.querySelector('#linebar') && LA && LA_SCENE===ACTIVE_SCENE)", 120, "line bar")
            settle(0.6)

        def layera(sr, scene, line):
            tab("layera"); stage(sr, scene); bar_ready()
            set_sel("#lalinesel", line); bar_ready()

        def run_op(op):
            c.js("(()=>{const r=document.querySelector('#lareplace');if(r&&r.checked){r.checked=false;r.dispatchEvent(new Event('change'));}return true})()")
            c.js(f"document.querySelector('#linebar button[data-op={op}]').click();true")
            c.wait("!!(LAUTH.proposal || document.querySelector('#lapropbox .vitem.ERROR'))", 180, f"proposal {op}")
            settle(0.6)
            return J(JS_LPROP)

        def lapply():
            c.js("document.querySelector('#laapply').click();true")
            c.wait("!LAUTH.proposal && !!document.querySelector('#lapropbox .vitem.PASS')", 60, "apply")
            settle(0.8)

        def open_details():
            c.js("document.querySelectorAll('#lapropbox details, #lpexplain details').forEach(d=>d.open=true);true"); settle(0.4)

        def own_view(acc, ln):
            return acc["lines"][str(ln)]["terrain_ops"]

        def classes_of(acc, ln, e):
            return {r["class"] for r in acc["lines"][str(ln)]["entries"][e]["readers"]}

        c.call("Emulation.setDeviceMetricsOverride", width=1920, height=1080, deviceScaleFactor=1, mobile=False)
        c.call("Page.navigate", url=args.url)
        c.wait("document.readyState==='complete' && typeof POL!=='undefined' && POL && O && window.WS && window.LAUTH && window.LPOP", 180, "boot")
        c.js("window._errs=[];window.addEventListener('error',e=>_errs.push(e.message+' @ '+((e.error&&e.error.stack)||'').slice(0,300)));window.addEventListener('unhandledrejection',e=>_errs.push(String(e.reason)));"
             "window.alert=m=>{(window._alerts=window._alerts||[]).push(String(m))};window.confirm=()=>true;try{localStorage.clear()}catch(e){};true")
        c.wait(f"[...document.querySelectorAll('#profile option')].some(o=>o.value==='{PROFILE}')", 60, "profiles")
        set_sel("#profile", PROFILE)
        c.wait(f"POL && POL.profile_id==='{PROFILE}' && isV2()", 120, "Test 3.0 load")
        c.js(f"(()=>{{document.querySelector('#newprofile').value='{COPY}';document.querySelector('#branch').click();return true}})()")
        c.wait(f"POL && POL.profile_id==='{COPY}' && isV2() && !(POL._v2&&POL._v2.read_only)", 120, "editable copy")
        c.wait("document.querySelectorAll('.srp-cell').length>0", 60, "stage cells")
        c.js("document.documentElement.style.setProperty('--left-w','470px');true")
        check("editor is v0.16.0 or later", c.js("document.querySelector('#appver').textContent") in ("v0.16.0", "v0.17.0", "v0.18.0", "v0.19.0", "v0.19.1", "v0.19.2", "v0.19.3", "v0.20.0", "v0.21.0", "v0.22.0"))
        others0 = c.js(f"{CANON}(Object.fromEntries(Object.entries(POL.context_policies||{{}}).filter(([k])=>k!=='{R3S2}')))")
        root0 = c.js(f"{CANON}([POL.usage_palette_mappings,POL.target_palette_lines,POL.progressive])")
        eff0 = {sc: J(JS_EFF % sc) for sc in (R2S2, "PAL-R3-S3-PLANEA-BOSS", "PAL-R3-S1-PLANEA-OUTDOOR", "context:gameplay.r01.p01")}

        # ======================================== 1. both tabs agree on initial Line 1 (and Line 3) ownership
        sprites("R3-S2", R3S2); pick(KNIGHT)
        acc0 = explain(); open_details()
        laops0 = c.js("document.querySelectorAll('#lpexplain .laops').length")
        shot("01_sprite_tab_explain_r3s2")
        layera("R3-S2", R3S2, 1)
        p1 = run_op("derive"); open_details()
        own_shown = c.js("!!document.querySelector('#laownership')")
        shot("02_layera_derive_line1_ownership")
        c.js("document.querySelector('#lacancel').click();true"); settle(0.5)
        set_sel("#lalinesel", 3); bar_ready()
        p3 = run_op("derive")
        c.js("document.querySelector('#lacancel').click();true"); settle(0.5)
        o1, o3 = own_view(acc0, 1), own_view(acc0, 3)
        facts["initial"] = {"sprite_L1_available": acc0["lines"]["1"]["available"], "layera_L1": p1["own"], "layera_L3_reserved": p3["own"]["reserved"] if p3["own"] else None}
        check("1. both authoring systems agree on initial R3-S2 Line 1: sprite tab 15 available; Layer-A Derive → Line 1 reserves no entry for sprites (all 15 game-wide readers proven absent) — identical reservation lists on Lines 1 and 3",
              acc0["lines"]["1"]["available"] == list(range(1, 16)) and p1["own"] and p1["own"]["reserved"] == [] == o1["sprite_reserved"]
              and p1["own"]["absent"] == o1["absent_only"] == list(range(1, 16)) and len(p1["own"]["game"]) == 15 and p1["sprite_entries"] == []
              and p1["own"]["avail"] == acc0["lines"]["1"]["available"] and p3["own"]["reserved"] == o3["sprite_reserved"]
              and laops0 == 3 and own_shown,
              facts["initial"])
        check("1b. the Line-1 Layer-A Derive now proposes colours (was: 0 written, all 15 kept for game-wide sprites) and the build producer accepts it",
              p1["summary"]["colours_written"] > 0 and p1["producer"]["ok"], p1["summary"])
        check("1c. Line 3: the current runtime fallback (pens 1-15) is reported as a fallback, not a sprite reservation; the sprite tab still keeps Line 3 protected (0 available)",
              p3["own"]["runtime"] == list(range(1, 16)) and all(v == "runtime_fallback" for v in p3["own"]["owners"].values())
              and acc0["lines"]["3"]["available"] == [], {"layera_L3": p3["own"]["runtime"], "sprite_L3_available": acc0["lines"]["3"]["available"]})

        # ======================================== 4 (terrain first). sprite operations cannot overwrite authored terrain
        layera("R3-S2", R3S2, 1)
        pt = run_op("derive"); lapply()
        stt = J(JS_CTX)
        t1 = sorted({int(ix) for m in stt["plane_usage_palette_mappings"].values() if m["line"] == 1 for ix in m["index_map"].values()} - {0})
        tw1 = [J(JS_EFF % R3S2)[1][e] for e in t1]
        sprites("R3-S2", R3S2); pick(KNIGHT)
        acc4 = explain(); open_details()
        shot("03_sprite_explain_after_line1_terrain")
        q1 = sproposal('#uscope button[data-act=uderive][data-line="1"]')
        shot("04_knight_derive_line1_terrain_protected")
        c.js("document.querySelector('#lpcancel').click();true"); settle(0.5)
        w1 = {int(e) for e in (q1["written"] or {})}
        check("4. terrain authored on Line 1 (%d entries) is protected from sprite operations: classed 'terrain_authored', not available to sprites; knight Derive → Line 1 writes none of them (only exact-colour reuse); words unchanged" % len(t1),
              t1 and all("terrain_authored" in classes_of(acc4, 1, e) for e in t1) and not set(t1) & set(acc4["lines"]["1"]["available"])
              and own_view(acc4, 1)["authored"] == t1 and not w1 & set(t1) and not set(int(e) for e in (q1["available"] or [])) & set(t1)
              and [J(JS_EFF % R3S2)[1][e] for e in t1] == tw1,
              {"terrain_line1": t1, "sprite_available_line1": acc4["lines"]["1"]["available"], "knight_derive_l1_fits": q1["fits"], "written": sorted(w1)})
        c.js("document.querySelector('#undo').click();true"); settle(1.0)
        u4 = J(JS_CTX) or {}
        check("4b. Undo removes the Line-1 terrain step in one step (R3-S2 back to its initial state)",
              not any(m["line"] == 1 for m in (u4.get("plane_usage_palette_mappings") or {}).values()), u4.get("tpl"))

        # ======================================== 2. knight on Line 1 protects its entries from terrain operations
        sprites("R3-S2", R3S2); pick(KNIGHT)
        pa = sproposal("#uscope button[data-act=uauto]")
        c.js("document.querySelector('#lpapply').click();true"); settle(1.5)
        km = ((J(JS_CTX) or {}).get("usage_palette_mappings") or {}).get(KNIGHT) or {}
        k1 = sorted({int(v) for v in (km.get("index_map") or {}).values()} - {0})
        kwords = [J(JS_EFF % R3S2)[1][e] for e in k1]
        layera("R3-S2", R3S2, 1)
        p2 = run_op("derive"); open_details()
        shot("05_layera_derive_line1_after_knight")
        check("2. knight Auto-fill → Line 1 (%d entries), then Layer-A Derive → Line 1: exactly the knight's entries are reserved for sprites and none is written (Apply disabled when nothing is free)" % len(k1),
              pa["fits"] and pa["line"] == 1 and km.get("line") == 1 and p2["own"]["reserved"] == k1 and sorted(p2["sprite_entries"]) == k1
              and not set(int(e) for e in p2["written"]) & set(k1) and all(p2["after"][e] == p2["before"][e] for e in k1)
              and all(p2["own"]["owners"][str(e)] == "sprite" for e in k1)
              and (p2["written"] or not c.js("!!document.querySelector('#laapply') && !document.querySelector('#laapply').disabled")),
              {"knight_entries": k1, "written": sorted(int(e) for e in p2["written"]), "summary": p2["summary"]})
        c.js("document.querySelector('#lacancel').click();true"); settle(0.5)
        # ======================================== 3. Layer A can derive its own palette on Line 3
        set_sel("#lalinesel", 3); bar_ready()
        p3b = run_op("derive"); open_details()
        shot("06_layera_derive_line3_authoring")
        check("3. Layer-A Derive → Line 3: the current runtime fallback does not block intentional authoring — colours written, tiles mapped, producer accepts",
              p3b["summary"]["colours_written"] > 0 and p3b["summary"]["tiles_mapped"] > 0 and p3b["producer"]["ok"] and p3b["own"]["reserved"] == [],
              p3b["summary"])
        lapply()
        st3 = J(JS_CTX)
        t3 = sorted({int(ix) for m in st3["plane_usage_palette_mappings"].values() if m["line"] == 3 for ix in m["index_map"].values()} - {0})
        words3 = J(JS_EFF % R3S2)
        sprites("R3-S2", R3S2); pick(KNIGHT)
        acc3 = explain()
        q3 = sproposal('#uscope button[data-act=uderive][data-line="3"]')
        c.js("document.querySelector('#lpcancel').click();true"); settle(0.5)
        w3 = {int(e) for e in (q3["written"] or {})}
        check("3b. the authored Line-3 terrain entries are protected from sprite operations (terrain_authored) and knight Derive → Line 3 writes none of them",
              t3 and all("terrain_authored" in classes_of(acc3, 3, e) for e in t3) and own_view(acc3, 3)["authored"] == t3 and not w3 & set(t3),
              {"terrain_line3": t3, "derive_l3_fits": q3["fits"]})
        layera("R3-S2", R3S2, 1)
        p2b = run_op("automap")
        shot("07_layera_automap_line1_reuses_knight_colours")
        if p2b["summary"]["new_mappings"]:
            lapply()
        st2 = J(JS_CTX)
        t1b = sorted({int(ix) for m in st2["plane_usage_palette_mappings"].values() if m["line"] == 1 for ix in m["index_map"].values()} - {0})
        check("2b. existing-colour reuse stays possible: Auto-map → Line 1 maps %d tiles onto the knight's existing colours, writes no word; knight words and mapping unchanged" % p2b["summary"]["new_mappings"],
              p2b["written"] == {} and p2b["before"] == p2b["after"] and p2b["producer"]["ok"] and p2b["summary"]["new_mappings"] > 0
              and [J(JS_EFF % R3S2)[1][e] for e in k1] == kwords and (st2.get("usage_palette_mappings") or {}).get(KNIGHT) == km and set(t1b) <= set(k1),
              {"summary": p2b["summary"], "terrain_entries_reusing_knight": t1b})

        t1 = t1b

        # ======================================== 5. Undo / Redo / Save / Reload keep ownership
        full = c.js(JS_CTXC)
        c.js("document.querySelector('#undo').click();true"); settle(1.0)
        u = J(JS_CTX)
        c.js("document.querySelector('#redo').click();true"); settle(1.0)
        undo_ok = (not any(m["line"] == 1 for m in u["plane_usage_palette_mappings"].values()) and any(m["line"] == 3 for m in u["plane_usage_palette_mappings"].values())
                   and (u.get("usage_palette_mappings") or {}).get(KNIGHT) == km and c.js(JS_CTXC) == full)
        c.js("document.querySelector('#save').click();true")
        c.wait("!DIRTY && /saved/.test(document.querySelector('#dirty').textContent)", 120, "save")
        c.js("document.querySelector('#reload').click();true"); settle(2.0)
        c.wait(f"POL && POL.profile_id==='{COPY}' && !DIRTY", 120, "reload"); settle(1.5)
        persisted = c.js(JS_CTXC) == full
        sprites("R3-S2", R3S2); pick(KNIGHT)
        acc5 = explain()
        layera("R3-S2", R3S2, 1)
        p5 = run_op("derive")
        c.js("document.querySelector('#lacancel').click();true"); settle(0.5)
        shot("08_after_reload_ownership")
        check("5. Undo removes only the last step (the Line-1 Auto-map; knight + Line-3 terrain stay), Redo restores; Save → Reload persists; after reload both tabs still agree (knight entries reserved for sprites, terrain entries protected from sprites)",
              undo_ok and persisted and p5["own"]["reserved"] == k1 == own_view(acc5, 1)["sprite_reserved"]
              and own_view(acc5, 1)["authored"] == t1 and own_view(acc5, 3)["authored"] == t3
              and not set(t1) & set(acc5["lines"]["1"]["available"]),
              {"undo_ok": undo_ok, "persisted": persisted, "reserved_after_reload": p5["own"]["reserved"]})

        # ======================================== 6. other subrounds / production unchanged
        layera("R2-S2", R2S2, 1)
        r2 = run_op("derive")
        c.js("document.querySelector('#lacancel')&&document.querySelector('#lacancel').click();true"); settle(0.5)
        shot("09_r2s2_layera_unchanged_rules")
        check("6. R2-S2 (outside scope): the Layer-A plan keeps the existing game-wide sprite reservation — no source-qualified ownership block is applied",
              r2 is None or r2["own"] is None, {"r2_own": None if r2 is None else r2["own"], "r2_sprite_entries": None if r2 is None else r2["sprite_entries"]})
        check("6b. other stages unchanged: R1 phase, R2-S2, R3-S1, R3-S3 effective palettes identical; every other context, game mappings, root lines and R3-S1 progressive bindings byte-identical",
              {sc: J(JS_EFF % sc) for sc in eff0} == eff0
              and c.js(f"{CANON}(Object.fromEntries(Object.entries(POL.context_policies||{{}}).filter(([k])=>k!=='{R3S2}')))") == others0
              and c.js(f"{CANON}([POL.usage_palette_mappings,POL.target_palette_lines,POL.progressive])") == root0)
        facts["words_r3s2_final"] = words3
        facts["js_errors"] = c.js("_errs"); facts["alerts"] = c.js("window._alerts||[]")
        check("no JavaScript errors or alerts", not facts["js_errors"] and not facts["alerts"], {"errors": facts["js_errors"], "alerts": facts["alerts"]})
    except Exception as e:  # noqa: BLE001
        log.append("ERROR " + repr(e))
        try:
            c.shot(str(out / "1920x1080_99_error.png"))
            facts["js_errors"] = c.js("_errs"); facts["status"] = c.js("document.querySelector('#status').textContent")
        except Exception:
            pass
    finally:
        proc.terminate()
    Path(args.result).write_text(json.dumps({"checks": checks, "log": log, "facts": facts}, indent=1), encoding="utf-8")


def offline(policy):
    out = []
    saved = policy / (COPY + ".json")
    if not saved.exists():
        return [{"check": "offline: saved disposable profile exists", "pass": False, "detail": str(saved)}]
    prof = json.loads(saved.read_text())
    import profile_resolution as pr
    import scene_line_authoring as sla
    try:
        pr.validate_v2(prof, purpose="authoring", colors=pr.ArcadeColorSource()); v, err = True, ""
    except pr.ProfileError as e:
        v, err = False, str(e)
    out.append({"check": "offline: saved profile passes the shared v2 validation", "pass": v, "detail": err})
    pc = sla.producer_check(pr.strip_decoration(prof))
    out.append({"check": "offline: the production PC080SN compiler accepts the authored profile (R3-S2 Layer A stays pending — not a producer scene)",
                "pass": bool(pc.get("ok")) and R3S2 not in sla.producer_layera_scenes(), "detail": pc.get("error")})
    return out


def orchestrate(args):
    from verify_progressive_editor_roundtrip import Client, free_port
    out = Path(args.outdir).resolve() if args.outdir else OUTDIR.resolve()
    out.mkdir(parents=True, exist_ok=True)
    prod_dir = ROOT / "analysis/graphics_optimizer/editor_policy"
    guarded = [ROOT / "specs/palette_decisions.json", ROOT / "analysis/graphics_optimizer/pc090oj_gameplay_workload_manifest.json"]
    shas0 = {p.name: sha(p) for p in list(prod_dir.glob("*.json")) + guarded}
    work = Path(tempfile.mkdtemp(prefix="p0342_ui_")); policy = work / "editor_policy"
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
        try:
            extra += offline(policy)
        except Exception as e:  # noqa: BLE001
            extra.append({"check": "offline checks ran", "pass": False, "detail": repr(e)})
        srv_log.flush()
        data.setdefault("facts", {})["server_errors"] = [l for l in (work / "server.log").read_text(errors="replace").splitlines() if "Traceback" in l][-6:]
        extra.append({"check": "production editor profiles, specs/palette_decisions.json and the workload manifest are byte-identical before and after the run",
                      "pass": {p.name: sha(p) for p in list(prod_dir.glob("*.json")) + guarded} == shas0, "detail": len(shas0)})
    finally:
        srv.terminate()
        try:
            srv.wait(10)
        except subprocess.TimeoutExpired:
            srv.kill()
        shutil.rmtree(work, ignore_errors=True)
    data["checks"] = data["checks"] + extra
    npass = sum(c["pass"] for c in data["checks"])
    data.update({"tool": "verify_unified_palette_accounting_0342.py", "promt": "PROMT-ID-0342", "profile": PROFILE,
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
