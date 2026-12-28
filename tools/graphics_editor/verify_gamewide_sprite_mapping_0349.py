#!/usr/bin/env python3
"""PROMT-ID-0349: game-wide ("Entire game") sprite mapping on palette-profile/v2 (Test 3.0) profiles.

Reproduces Tighe's case in a real browser on a DISPOSABLE copy of Test 3.0:
  R1-S2 · Suspended spike plate $0235 · cap component (arcade bank $43) · scope "Entire game"
  i1 -> L0:1, i2 -> L0:4, i12 -> L0:3, i13 -> L0:2
through EVERY mapping execution path (entry click, drag-and-drop, the explicit Map button, Auto-fill Object,
Recommend Line -> Auto-fill, the game-wide "Map family -> closest colours on Line 0" row) and records which ones
raise the obsolete v2 "Automatic palette operations are disabled" alert. Derive Palette (destructive whole-line
replacement) must STAY refused. Checks palette words untouched, component independence (body), R1-S2 override
precedence + intactness, inheritance in R2-S2 without duplication, Undo/Redo/Save/Reload, and the 0348 case.

    python3 tools/graphics_editor/verify_gamewide_sprite_mapping_0349.py [--outdir DIR] [--editor-dir DIR]
        --editor-dir serves another copy of the editor (e.g. the pre-change backup) for before/after evidence.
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
from verify_subround_sprite_mapping import JS_PREVIEW, CANON, sha  # noqa: E402

PROFILE = "Test_3_0"
COPY = "gamewide0349_disposable"
OUTDIR = ROOT / "analysis/graphics_optimizer/gamewide_sprite_mapping_0349"
CAP = "object:env.spike_plate_0235.r1s2.cap"
BODY = "object:env.spike_plate_0235.r1s2.body"
WATER = "object:env.falling_water.r1s2"
R1S2 = "PAL-R1-S2-PLANEA-CASTLE"
R2S2 = "PAL-R2-S2-PLANEA-CASTLE"
WANT = {"1": 1, "2": 4, "12": 3, "13": 2}
V2MSG = "Automatic palette operations are disabled"
SNAP = "JSON.stringify({root:POL.usage_palette_mappings,lines:POL.target_palette_lines,ctx:POL.context_policies||{},prog:POL.progressive})"


def tpls(snap):
    return {k: (v or {}).get("tpl") for k, v in snap["ctx"].items()}


def driver(args):
    import socket
    import urllib.request
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    udd = tempfile.mkdtemp(prefix="p0349_chrome_")
    s = socket.socket(); s.bind(("127.0.0.1", 0)); dport = s.getsockname()[1]; s.close()
    proc = subprocess.Popen([args.chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
                             f"--user-data-dir={udd}", f"--remote-debugging-port={dport}", "--remote-debugging-address=127.0.0.1",
                             "--window-size=1920,1080", "about:blank"])
    checks, log, facts = [], [], {"paths": {}}
    tag = args.tag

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
        shot = lambda name: c.shot(str(out / f"{tag}1920x1080_{name}.png"))
        J = lambda e: json.loads(c.js(e))
        alerts = lambda: c.js("(window._alerts||[]).slice()")
        clear = lambda: c.js("window._alerts=[];true")

        def pick_usage(key, name_part):
            ok = c.js(f"""(()=>{{for(const r of document.querySelectorAll('#list .row.sprow')){{const vs=r.querySelector('select.varsel');
                if(vs&&[...vs.options].some(o=>o.value==='{key}')){{vs.value='{key}';vs.dispatchEvent(new Event('change'));return true;}}}}
              const r=[...document.querySelectorAll('#list .row.sprow')].find(r=>r.textContent.includes({json.dumps(name_part)}));if(r){{r.click();return true}}return false}})()""")
            settle(1.2)
            if not ok or not c.js(f"!!U && MK(U)==='{key}'"):
                c.js(f"(()=>{{const u=O.usages.find(x=>MK(x)==='{key}');if(u){{selectUsage(u);return true}}return false}})()"); settle(1.2)
            c.wait(f"U && MK(U)==='{key}' && !!document.querySelector('#previews img.pimg')", 60, "usage " + key); settle(0.8)

        def scope(id_):
            c.js(f"document.querySelector('#uscope button[data-uscope={id_}]').click();true"); settle(0.8)

        def pick_src(idx):
            c.js(f"(()=>{{const sw=[...document.querySelectorAll('#srccolors .ccell div')].find(d=>(d.title||'').startsWith('src idx {idx} '));sw.click();return true}})()")
            settle(0.5)

        def swatch(line, i):
            return f"[...document.querySelectorAll('#genlines .sw')].find(s=>(s.title||'').startsWith('L{line}:{i} '))"

        def click_entry(line, i):
            c.js(f"(()=>{{const s={swatch(line, i)};s.click();return true}})()"); settle(0.9)

        def drag_entry(src, line, i):
            c.js(f"""(()=>{{const sw=[...document.querySelectorAll('#srccolors .ccell div')].find(d=>(d.title||'').startsWith('src idx {src} '));
              const dt=new DataTransfer();sw.dispatchEvent(new DragEvent('dragstart',{{dataTransfer:dt,bubbles:true}}));
              const s={swatch(line, i)};s.dispatchEvent(new DragEvent('dragover',{{dataTransfer:dt,bubbles:true,cancelable:true}}));
              s.dispatchEvent(new DragEvent('drop',{{dataTransfer:dt,bubbles:true,cancelable:true}}));return true}})()""")
            settle(0.9)

        def map_button(src, line, i):
            pick_src(src)
            c.js(f"TGT={{line:{line},index:{i}}};ACTIVE={line};showTarget();true"); settle(0.4)
            return c.js("""(()=>{const b=[...document.querySelectorAll('#props button')].find(b=>b.textContent.startsWith('Map "'));if(!b)return false;b.click();return true})()""")

        def btn(sel_js):
            return c.js(f"(()=>{{const b={sel_js};if(!b)return false;b.click();return true}})()")

        root_map = lambda key=CAP: J(f"JSON.stringify((POL.usage_palette_mappings||{{}})['{key}']||null)")
        ctx_map = lambda cid, key=CAP: J(f"JSON.stringify((((POL.context_policies||{{}})['{cid}']||{{}}).usage_palette_mappings||{{}})['{key}']||null)")

        def reset_game():
            """Reset Mapping in the game-wide scope (deletes only the root mapping of the selected family)."""
            btn("[...document.querySelectorAll('#srccolors button')].find(b=>b.textContent==='Reset Mapping')"); settle(0.9)

        def maptable():
            return c.js("[...document.querySelectorAll('#maptable .maprow')].slice(1).map(r=>r.textContent).join(' | ')")

        def run_path(name, body_fn):
            """Reset the game-wide cap mapping, run one execution path, record alerts / result / side effects."""
            reset_game(); clear()
            pre = J(SNAP)
            extra = body_fn()
            al = alerts(); post = J(SNAP)
            rm = root_map()
            res = {"alerts": al, "v2_alert": any(V2MSG in a for a in al), "root": rm,
                   "palette_words_unchanged": post["lines"] == pre["lines"] and tpls(post) == tpls(pre),
                   "override_intact": ctx_map(R1S2) == ov0, "body_unchanged": root_map(BODY) == pre["root"].get(BODY)
                   and ctx_map(R1S2, BODY) == (((pre["ctx"].get(R1S2) or {}).get("usage_palette_mappings") or {}).get(BODY)),
                   "extra": extra}
            facts["paths"][name] = res
            return res

        c.call("Emulation.setDeviceMetricsOverride", width=1920, height=1080, deviceScaleFactor=1, mobile=False)
        c.call("Page.navigate", url=args.url)
        c.wait("document.readyState==='complete' && typeof POL!=='undefined' && POL && O && window.WS", 180, "boot")
        c.js("window._errs=[];window.addEventListener('error',e=>_errs.push(e.message));window.addEventListener('unhandledrejection',e=>_errs.push(String(e.reason)));"
             "window.alert=m=>{(window._alerts=window._alerts||[]).push(String(m))};window.confirm=()=>true;try{localStorage.clear()}catch(e){};true")
        c.wait(f"[...document.querySelectorAll('#profile option')].some(o=>o.value==='{PROFILE}')", 60, "profiles")
        c.js(f"(()=>{{const s=document.querySelector('#profile');s.value='{PROFILE}';s.dispatchEvent(new Event('change'));return true}})()")
        c.wait(f"POL && POL.profile_id==='{PROFILE}' && isV2()", 120, "Test 3.0 load")
        c.js(f"(()=>{{document.querySelector('#newprofile').value='{COPY}';document.querySelector('#branch').click();return true}})()")
        c.wait(f"POL && POL.profile_id==='{COPY}' && isV2() && !(POL._v2&&POL._v2.read_only)", 120, "editable copy")
        c.js("document.documentElement.style.setProperty('--left-w','470px');true")
        facts["version"] = c.js("document.querySelector('#appver').textContent")
        snap0 = J(SNAP)

        c.js("window._research=false;window.srpSelect('R1-S2');true")
        c.wait("!!ACTIVE_SCENE && ACTIVE_SCENE.startsWith('PAL-R1-S2-') && !WS.active()", 60, "R1-S2"); settle(1.5)
        c.js("document.querySelector('.tabs button[data-t=objects]')&&document.querySelector('.tabs button[data-t=objects]').click();true"); settle(1.0)
        c.wait("!!document.querySelector('#list .row.sprow')", 90, "rows")
        pick_usage(CAP, "Suspended spike plate")
        scope("game")
        ov0 = ctx_map(R1S2)
        setup = J("JSON.stringify({pens:U.used_colors.map(c=>c.src_index),bank:U.sprite_bank,pal:[...new Set(U.used_colors.map(c=>c.palette))],"
                  "words:[1,2,3,4].map(i=>effCramAt(0,i)),uscope:USCOPE,ctx:uscopeCtx(),note:(document.querySelector('#uscopenote')||{}).textContent||''})")
        facts["setup"] = dict(setup, r1s2_override=ov0, root_before=root_map())
        check("setup: R1-S2 · Suspended spike plate $0235 cap (arcade bank $43, pens 1/2/12/13) · scope Entire game; L0:1..4 hold colours; "
              "Tighe's existing R1-S2-only override is present",
              set(map(str, setup["pens"])) >= set(WANT) and "43" in json.dumps(setup["pal"] + [setup["bank"]]).upper()
              and setup["uscope"] == "game" and setup["ctx"] is None and all(setup["words"]) and ov0, facts["setup"])

        # ------------------------------------------------------------ A. manual entry clicks
        def p_click():
            for p, i in WANT.items():
                pick_src(int(p)); click_entry(0, i)
            return {"maptable": maptable(), "preview": J(JS_PREVIEW)}
        r = run_path("click", p_click); shot("01_gamewide_click_four_pens")
        click_ok = not r["alerts"] and r["root"] and r["root"]["line"] == 0 and r["root"]["index_map"] == WANT
        check("CLICK (Entire game): i1→L0:1, i2→L0:4, i12→L0:3, i13→L0:2 written to the game-wide mapping, no alert; palette words, "
              "the R1-S2 override and the body component unchanged; table + preview updated",
              click_ok and r["palette_words_unchanged"] and r["override_intact"] and r["body_unchanged"]
              and all(f"L0:{i}" in r["extra"]["maptable"].replace(" ", "") for i in WANT.values()) and r["extra"]["preview"] and r["extra"]["preview"]["match"], r)
        # Undo x4 / Redo x4
        st = c.js(f"{CANON}({{root:POL.usage_palette_mappings,ctx:POL.context_policies}})")
        for _ in range(4):
            c.js("document.querySelector('#undo').click();true"); settle(0.6)
        undone = not (root_map() or {}).get("index_map")
        for _ in range(4):
            c.js("document.querySelector('#redo').click();true"); settle(0.6)
        redone = c.js(f"{CANON}({{root:POL.usage_palette_mappings,ctx:POL.context_policies}})") == st
        check("Undo ×4 removes the four game-wide pen mappings; Redo ×4 restores them exactly", click_ok and undone and redone, {"undone": undone, "redone": redone})

        # ------------------------------------------------------------ B. drag-and-drop
        def p_drag():
            for p, i in WANT.items():
                drag_entry(int(p), 0, i)
            return None
        r = run_path("drag", p_drag); shot("02_gamewide_drag_four_pens")
        check("DRAG (Entire game): the same four pens dropped on L0:1/4/3/2 map game-wide, no alert, palette words + override unchanged",
              not r["alerts"] and r["root"] and r["root"]["index_map"] == WANT and r["palette_words_unchanged"] and r["override_intact"], r)

        # ------------------------------------------------------------ C. explicit Map button
        def p_mapbtn():
            return [map_button(int(p), 0, i) for p, i in WANT.items()]
        r = run_path("map_button", p_mapbtn)
        check("MAP BUTTON (Entire game): 'Map \"…\" src iN → L0:x' for the four pens maps game-wide, no alert, no palette word written",
              all(r["extra"]) and not r["alerts"] and r["root"] and r["root"]["index_map"] == WANT and r["palette_words_unchanged"] and r["override_intact"], r)

        # ------------------------------------------------------------ D. Auto-fill Object (action bar)
        def p_auto():
            return btn("[...document.querySelectorAll('#srccolors button')].find(b=>b.textContent==='Auto-fill Object')")
        r = run_path("autofill_object", p_auto); shot("03_gamewide_autofill_object")
        am = r["root"] or {}
        auto_legal = bool(am.get("index_map")) and set(am["index_map"]) == {p for p in map(str, setup["pens"]) if p != "0"} \
            and len(set(am["index_map"].values())) == len(am["index_map"]) and 0 not in am["index_map"].values() \
            and c.js(f"[{','.join(str(v) for v in (am.get('index_map') or {}).values()) or '-1'}].every(i=>effCramAt({am.get('line', 0)},i)!=null)")
        # precedence: R1-S2 still resolves the override (distinct from the auto-fill result) in the stage-only view
        scope("local"); prec = J(f"JSON.stringify({{um:UM()['{CAP}'],note:(document.querySelector('#uscopenote')||{{}}).textContent||''}})"); scope("game")
        facts["precedence_after_autofill"] = prec
        check("AUTO-FILL OBJECT (Entire game): maps every cap pen onto distinct EXISTING colours (no alert, no palette word written); "
              "the R1-S2 override still takes precedence in R1-S2 and is untouched",
              not r["alerts"] and auto_legal and r["palette_words_unchanged"] and r["override_intact"]
              and prec["um"] and prec["um"].get("index_map") == (ov0 or {}).get("index_map") and "override" in prec["note"], {"path": r, "precedence": prec})

        # ------------------------------------------------------------ E. Recommend Line -> Auto-fill on Line 0
        def p_recommend():
            btn("[...document.querySelectorAll('#srccolors button')].find(b=>b.textContent==='Recommend Line')"); settle(0.6)
            offered = c.js("[...document.querySelectorAll('#props button')].map(b=>b.textContent)")
            clicked = btn("[...document.querySelectorAll('#props button')].find(b=>/^Auto-fill on Line 0/.test(b.textContent))")
            return {"offered": offered, "clicked_line0": clicked}
        r = run_path("recommend_autofill_line0", p_recommend)
        rm = r["root"] or {}
        check("RECOMMEND LINE → 'Auto-fill on Line 0' (Entire game): maps the cap onto existing Line 0 colours, no alert, no palette word written",
              r["extra"]["clicked_line0"] and not r["alerts"] and rm.get("line") == 0 and len(rm.get("index_map") or {}) == len(WANT)
              and r["palette_words_unchanged"] and r["override_intact"], r)

        # ------------------------------------------------------------ F. game-wide 'Map family → closest colours on Line 0'
        def p_row():
            return btn("document.querySelector('#uscope button[data-act=gclosest][data-line=\"0\"]')")
        r = run_path("closest_row_line0", p_row)
        rm = r["root"] or {}
        check("game-wide 'Map family → closest colours on Line 0' maps every pen onto distinct existing Line 0 colours, nothing else changes",
              r["extra"] and not r["alerts"] and rm.get("line") == 0 and len(set((rm.get("index_map") or {}).values())) == len(WANT)
              and r["palette_words_unchanged"] and r["override_intact"], r)

        # ------------------------------------------------------------ G. Derive Palette -> Line 0 must STAY refused (destructive)
        def p_derive():
            c.js("ACTIVE=0;renderSource();true"); settle(0.5)
            return btn("[...document.querySelectorAll('#srccolors button')].find(b=>/^Derive Palette → Line 0/.test(b.textContent))")
        r = run_path("derive_line0", p_derive)
        check("DERIVE PALETTE → Line 0 (whole-line colour replacement) stays refused with an explanation that names the mapping-only alternatives; nothing changes",
              r["extra"] and r["alerts"] and not r["root"] and r["palette_words_unchanged"] and r["override_intact"]
              and any("Auto-fill Object" in a for a in r["alerts"]), r)

        # ------------------------------------------------------------ final state = Tighe's four-pen mapping, by click
        reset_game(); clear()
        for p, i in WANT.items():
            pick_src(int(p)); click_entry(0, i)
        gnote = c.js("(document.querySelector('#uscopenote')||{}).textContent||''")
        shot("04_final_gamewide_cap_mapping")
        check("editor distinguishes game-wide from stage override: the Entire-game note names the game-wide mapping and says R1-S2's own override takes precedence",
              "Game-wide mapping" in gnote and "override" in gnote and "precedence" in gnote, gnote)

        # ------------------------------------------------------------ inheritance in R2-S2 (another stage where $0235 appears)
        c.js("window.srpSelect('R2-S2');true")
        c.wait("!!ACTIVE_SCENE && ACTIVE_SCENE.startsWith('PAL-R2-S2-') && !WS.active()", 60, "R2-S2"); settle(1.5)
        pick_usage(CAP, "Suspended spike plate")
        scope("local")
        inh = J(f"JSON.stringify({{ctx:uscopeCtx(),um:UM()['{CAP}'],note:(document.querySelector('#uscopenote')||{{}}).textContent||'',"
                f"own:!!((((POL.context_policies||{{}})['{R2S2}']||{{}}).usage_palette_mappings||{{}})['{CAP}']),pv:null}})")
        inh["preview"] = J(JS_PREVIEW)
        shot("05_r2s2_inherits_gamewide")
        facts["r2s2"] = inh
        check("R2-S2 (another stage where base $0235 appears) inherits the game-wide cap mapping: same Line 0 map, labelled 'Inherits the game mapping', "
              "and NO R2-S2 copy is created",
              inh["ctx"] == R2S2 and inh["um"] and inh["um"].get("line") == 0 and inh["um"].get("index_map") == WANT
              and inh["note"].startswith("Inherits the game mapping") and not inh["own"], inh)
        scope("game")

        # ------------------------------------------------------------ 0348 regression: R1-S2-only falling water i4 -> L1:14
        c.js("window.srpSelect('R1-S2');true")
        c.wait("!!ACTIVE_SCENE && ACTIVE_SCENE.startsWith('PAL-R1-S2-') && !WS.active()", 60, "R1-S2 again"); settle(1.5)
        pick_usage(WATER, "Falling water"); scope("local"); clear()
        pre = J(SNAP); pick_src(4); click_entry(1, 14); a48 = alerts(); post = J(SNAP)
        w48 = ctx_map(R1S2, WATER)
        check("0348 regression: R1-S2-only Falling water i4 (#318484) → L1:14 still maps by click with no alert and no palette word change",
              not a48 and w48 and w48["line"] == 1 and w48["index_map"].get("4") == 14 and post["lines"] == pre["lines"] and tpls(post) == tpls(pre),
              {"alerts": a48, "mapping": w48})
        # subround-specific manual mapping still works on the cap's override too (scope respected, root untouched)
        pick_usage(CAP, "Suspended spike plate"); scope("local"); clear()
        root_before = root_map(); ov_before = ctx_map(R1S2)
        pick_src(1); click_entry(0, 1); a_loc = alerts()
        check("R1-S2-only manual mapping on the cap still writes only the R1-S2 override (re-mapping i1 → L0:1 leaves it valid) and never the game-wide mapping",
              not a_loc and ctx_map(R1S2) and ctx_map(R1S2)["index_map"].get("1") == 1 and root_map() == root_before, {"alerts": a_loc, "before": ov_before, "after": ctx_map(R1S2)})
        scope("game")

        # ------------------------------------------------------------ Save / Reload + unrelated data
        st = c.js(f"{CANON}({{root:POL.usage_palette_mappings,ctx:POL.context_policies,lines:POL.target_palette_lines}})")
        c.js("document.querySelector('#save').click();true")
        c.wait("!DIRTY && /saved/.test(document.querySelector('#dirty').textContent)", 120, "save")
        c.js("document.querySelector('#reload').click();true"); settle(2.0)
        c.wait(f"POL && POL.profile_id==='{COPY}' && !DIRTY", 120, "reload"); settle(1.5)
        persisted = c.js(f"{CANON}({{root:POL.usage_palette_mappings,ctx:POL.context_policies,lines:POL.target_palette_lines}})") == st
        fin = J(SNAP)
        check("Save → Reload persists the game-wide cap mapping exactly once (root) and keeps the R1-S2 override",
              persisted and (fin["root"].get(CAP) or {}).get("index_map") == WANT and (fin["root"].get(CAP) or {}).get("line") == 0
              and ((fin["ctx"].get(R1S2) or {}).get("usage_palette_mappings") or {}).get(CAP) == ov0
              and CAP not in (((fin["ctx"].get(R2S2) or {}).get("usage_palette_mappings")) or {}), {"persisted": persisted, "root": fin["root"].get(CAP)})
        changed_root = [k for k, v in snap0["root"].items() if fin["root"].get(k) != v and k != CAP]
        new_root = [k for k in fin["root"] if k not in snap0["root"] and k != CAP]
        ctx_changed = []
        for cid in set(snap0["ctx"]) | set(fin["ctx"]):
            a0, f2 = snap0["ctx"].get(cid) or {}, fin["ctx"].get(cid) or {}
            for kk in set(a0) | set(f2):
                if kk == "usage_palette_mappings":
                    ua, ub = a0.get(kk) or {}, f2.get(kk) or {}
                    ctx_changed += ["%s:%s" % (cid, k) for k in set(ua) | set(ub) if ua.get(k) != ub.get(k) and not (cid == R1S2 and k == WATER)]
                elif a0.get(kk) != f2.get(kk):
                    ctx_changed.append("%s:%s" % (cid, kk))
        check("unrelated data unchanged: no other game-wide mapping changed or added, every palette line and context template identical, "
              "no other stage mapping changed (only the 0348 water regression added its R1-S2 key), Test 3.0 progressive block identical",
              not changed_root and not new_root and fin["lines"] == snap0["lines"] and not ctx_changed and fin["prog"] == snap0["prog"],
              {"changed_root": changed_root, "new_root": new_root, "ctx_changed": ctx_changed})
        facts["js_errors"] = c.js("_errs")
        check("no JavaScript errors", not facts["js_errors"], facts["js_errors"])
    except Exception as e:  # noqa: BLE001
        log.append("ERROR " + repr(e))
        try:
            c.shot(str(out / f"{tag}1920x1080_99_error.png")); facts["js_errors"] = c.js("_errs"); facts["alerts"] = c.js("window._alerts||[]")
        except Exception:
            pass
    finally:
        proc.terminate()
    Path(args.result).write_text(json.dumps({"checks": checks, "log": log, "facts": facts}, indent=1), encoding="utf-8")


def orchestrate(args):
    from verify_progressive_editor_roundtrip import Client, free_port
    out = Path(args.outdir).resolve() if args.outdir else OUTDIR.resolve()
    out.mkdir(parents=True, exist_ok=True)
    editor = Path(args.editor_dir).resolve() if args.editor_dir else HERE
    prod_dir = ROOT / "analysis/graphics_optimizer/editor_policy"
    guarded = [ROOT / "specs/palette_decisions.json", ROOT / "analysis/graphics_optimizer/pc090oj_gameplay_workload_manifest.json",
               ROOT / "analysis/graphics_optimizer/cody_pc090oj_census/census.json"]
    shas0 = {str(p): sha(p) for p in list(prod_dir.glob("*.json")) + guarded}
    work = Path(tempfile.mkdtemp(prefix="p0349_ui_")); policy = work / "editor_policy"
    shutil.copytree(prod_dir, policy)
    port = free_port()
    srv_log = open(work / "server.log", "w")
    srv = subprocess.Popen([sys.executable, str(editor / "server.py"), str(port)], cwd=str(editor),
                           env=dict(os.environ, RASTAN_PALETTE_POLICY_DIR=str(policy)), stdout=srv_log, stderr=subprocess.STDOUT)
    cl = Client(port)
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
                        "--result", win(res), "--chrome", args.chrome, "--tag", args.tag], text=True,
                       env=dict(os.environ, PYTHONIOENCODING="utf-8", WSLENV="PYTHONIOENCODING"))
        data = json.loads(res.read_text(encoding="utf-8")) if res.exists() else {"checks": [], "log": ["driver produced no result"], "facts": {}}
        saved = policy / (COPY + ".json")
        if saved.exists():
            import profile_resolution as pr
            try:
                prof = json.loads(saved.read_text())
                pr.validate_v2(prof, purpose="authoring", colors=pr.ArcadeColorSource()); ok, err = True, ""
                _, _, m2 = pr.legacy_effective(prof, [R2S2]); _, _, m1 = pr.legacy_effective(prof, [R1S2])
                data["facts"]["resolver"] = {"R2-S2": m2["usage_palette_mappings"].get(CAP), "R1-S2": m1["usage_palette_mappings"].get(CAP)}
            except pr.ProfileError as e:
                ok, err = False, str(e)
            data["checks"].append({"check": "saved disposable profile passes the shared v2 validation", "pass": ok, "detail": err})
            rv = data["facts"].get("resolver") or {}
            data["checks"].append({"check": "shared resolver (profile_resolution.legacy_effective): R2-S2 resolves the game-wide cap mapping; R1-S2 resolves its own override",
                                   "pass": bool(rv) and (rv.get("R2-S2") or {}).get("index_map") == WANT and (rv.get("R1-S2") or {}).get("status") == "authored_pending_native_producer",
                                   "detail": rv})
        data["checks"].append({"check": "production editor profiles, palette registry, workload manifest and census byte-identical before/after",
                               "pass": {str(p): sha(p) for p in list(prod_dir.glob("*.json")) + guarded} == shas0, "detail": len(shas0)})
    finally:
        srv.terminate()
        try:
            srv.wait(10)
        except subprocess.TimeoutExpired:
            srv.kill()
        shutil.rmtree(work, ignore_errors=True)
    npass = sum(c["pass"] for c in data["checks"])
    data.update({"tool": "verify_gamewide_sprite_mapping_0349.py", "promt": "PROMT-ID-0349", "editor_dir": str(editor),
                 "summary": f"{npass}/{len(data['checks'])} checks pass"})
    (out / f"{args.tag}results.json").write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    print("\n".join(data["log"]))
    for c in data["checks"][-3:]:
        print(("PASS " if c["pass"] else "FAIL ") + c["check"])
    print(data["summary"])
    return 0 if data["checks"] and npass == len(data["checks"]) and not any(l.startswith("ERROR") for l in data["log"]) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--driver", action="store_true")
    ap.add_argument("--url"); ap.add_argument("--out"); ap.add_argument("--result")
    ap.add_argument("--outdir", default=None)
    ap.add_argument("--editor-dir", default=None, help="serve this editor copy instead (before/after evidence)")
    ap.add_argument("--tag", default="", help="filename prefix for screenshots/results (e.g. 'before_')")
    ap.add_argument("--chrome", default=CHROME_DEFAULT)
    a = ap.parse_args()
    return driver(a) if a.driver else orchestrate(a)


if __name__ == "__main__":
    sys.exit(main())
