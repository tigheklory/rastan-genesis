#!/usr/bin/env python3
"""PROMT-ID-0348: manual source-pen -> destination-entry mapping on palette-profile/v2 (Test 3.0) profiles.

Reproduces Tighe's exact case in a real browser on a DISPOSABLE copy of Test 3.0:
  R1-S2 · Falling water $01FC · scope "R1-S2 only" · bank $4F pen i4 (#318484) -> L1:14
and checks the shared manual mapping mechanism (click AND drag), scope, palette words untouched, preview and
mapping table, Undo/Redo/Save/Reload, another newly integrated sprite (spike plate body) and an existing sprite,
plus the guards that must stay (empty entry = automatic colour creation, index 0 transparency, protected Line 2).

    python3 tools/graphics_editor/verify_manual_mapping_v2_0348.py [--outdir DIR]
        -> analysis/graphics_optimizer/manual_mapping_v2_0348/*.png + results.json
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
COPY = "manual0348_disposable"
OUTDIR = ROOT / "analysis/graphics_optimizer/manual_mapping_v2_0348"
WATER = "object:env.falling_water.r1s2"
BODY = "object:env.spike_plate_0235.r1s2.body"
V2MSG = "Automatic palette operations are disabled"
SNAP = "JSON.stringify({root:POL.usage_palette_mappings,lines:POL.target_palette_lines,ctx:POL.context_policies||{},prog:POL.progressive})"


def driver(args):
    import socket
    import urllib.request
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    udd = tempfile.mkdtemp(prefix="p0348_chrome_")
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
        alerts = lambda: c.js("(window._alerts||[]).slice()")
        clear = lambda: c.js("window._alerts=[];true")

        def pick_usage(key, name_part):
            c.js(f"""(()=>{{for(const r of document.querySelectorAll('#list .row.sprow')){{const vs=r.querySelector('select.varsel');
                if(vs&&[...vs.options].some(o=>o.value==='{key}')){{vs.value='{key}';vs.dispatchEvent(new Event('change'));return true;}}}}
              const r=[...document.querySelectorAll('#list .row.sprow')].find(r=>r.textContent.includes({json.dumps(name_part)}));if(r){{r.click();return true}}return false}})()""")
            settle(1.2)
            c.wait(f"U && MK(U)==='{key}' && !!document.querySelector('#previews img.pimg')", 60, "usage " + key); settle(0.8)

        def scope(id_):
            c.js(f"document.querySelector('#uscope button[data-uscope={id_}]').click();true"); settle(0.8)

        def pick_src(idx):
            c.js(f"(()=>{{const sw=[...document.querySelectorAll('#srccolors .ccell div')].find(d=>(d.title||'').startsWith('src idx {idx} '));sw.click();return true}})()")
            settle(0.6)
            return J("JSON.stringify(SRC?{i:SRC.src_index,hex:SRC.hex,bank:SRC.palette}:null)")

        def swatch(line, i):
            return f"[...document.querySelectorAll('#genlines .sw')].find(s=>(s.title||'').startsWith('L{line}:{i} '))"

        def click_entry(line, i):
            clear(); c.js(f"(()=>{{const s={swatch(line, i)};s.click();return true}})()"); settle(1.2)

        def drag_entry(src, line, i):
            clear()
            c.js(f"""(()=>{{const sw=[...document.querySelectorAll('#srccolors .ccell div')].find(d=>(d.title||'').startsWith('src idx {src} '));
              const dt=new DataTransfer();sw.dispatchEvent(new DragEvent('dragstart',{{dataTransfer:dt,bubbles:true}}));
              const s={swatch(line, i)};s.dispatchEvent(new DragEvent('dragover',{{dataTransfer:dt,bubbles:true,cancelable:true}}));
              s.dispatchEvent(new DragEvent('drop',{{dataTransfer:dt,bubbles:true,cancelable:true}}));return true}})()""")
            settle(1.2)

        def mapping(key):
            return J(f"JSON.stringify(UM()['{key}']?{{line:UM()['{key}'].line,map:UM()['{key}'].index_map,local:!!(((POL.context_policies||{{}})[uscopeCtx()]||{{}}).usage_palette_mappings||{{}})['{key}']}}:null)")

        def maprow(src):
            return c.js(f"(()=>{{const r=[...document.querySelectorAll('#maptable .maprow')].find(r=>r.textContent.trim().startsWith('i{src}')||r.firstChild&&r.firstChild.textContent.trim()==='i{src}');return r?r.textContent:''}})()")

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

        # ---------------------------------------------------------------- Tighe's exact case: click
        c.js("window._research=false;window.srpSelect('R1-S2');true")
        c.wait("!!ACTIVE_SCENE && ACTIVE_SCENE.startsWith('PAL-R1-S2-') && !WS.active()", 60, "R1-S2"); settle(1.5)
        c.js("document.querySelector('.tabs button[data-t=objects]')&&document.querySelector('.tabs button[data-t=objects]').click();true"); settle(1.0)
        c.wait("!!document.querySelector('#list .row.sprow')", 90, "rows")
        pick_usage(WATER, "Falling water")
        scope("local")
        sc = c.js("uscopeCtx()") ; sclabel = c.js("localSpriteCtx().label")
        src = pick_src(4)
        word = c.js("effCramAt(1,14)")
        facts["case"] = {"scope_ctx": sc, "scope_label": sclabel, "src": src, "L1:14": word}
        check("setup: Falling water $01FC in R1-S2, scope 'R1-S2 only', source bank $4F pen i4 #318484; L1:14 already holds a colour",
              sc and src and src["i"] == 4 and src["hex"].upper() == "#318484" and src["bank"] == "0x4F" and word, facts["case"])
        pre = J(SNAP)
        click_entry(1, 14)
        a1 = alerts(); m1 = mapping(WATER); pv1 = J(JS_PREVIEW); row1 = maprow(4); post = J(SNAP)
        shot("01_click_i4_to_L1_14")
        facts["click"] = {"alerts": a1, "mapping": m1, "row": row1}
        check("CLICK i4 -> L1:14 maps in the R1-S2-only scope (no v2 automatic-operation alert): local index_map[4]=14 on Line 1",
              not any(V2MSG in x for x in a1) and not a1 and m1 and m1["line"] == 1 and m1["map"].get("4") == 14 and m1["local"], facts["click"])
        check("palette words unchanged by mapping (every line, every context template); the game-wide (root) mapping of the falling water unchanged",
              post["lines"] == pre["lines"] and all((post["ctx"].get(k) or {}).get("tpl") == (v or {}).get("tpl") for k, v in pre["ctx"].items())
              and post["root"].get(WATER) == pre["root"].get(WATER) and c.js("effCramAt(1,14)") == word, "")
        check("preview and mapping table update immediately: the Genesis preview requests L1:14's colour for i4, and the table row for i4 names L1:14",
              pv1 and pv1["match"] and pv1["line"] == 1 and "L1:14" in (row1 or "").replace(" ", ""), {"row": row1, "preview_line": pv1 and pv1["line"]})
        # Undo / Redo
        st1 = c.js(f"{CANON}({{root:POL.usage_palette_mappings,ctx:POL.context_policies}})")
        c.js("document.querySelector('#undo').click();true"); settle(1.2)
        undone = (mapping(WATER) or {}).get("map", {}).get("4") != 14
        c.js("document.querySelector('#redo').click();true"); settle(1.2)
        redone = c.js(f"{CANON}({{root:POL.usage_palette_mappings,ctx:POL.context_policies}})") == st1
        check("Undo removes the i4 -> L1:14 mapping; Redo restores it", undone and redone, {"undone": undone, "redone": redone})

        # ---------------------------------------------------------------- the same case by DRAG
        c.js("document.querySelector('#undo').click();true"); settle(1.2)
        gone = (mapping(WATER) or {}).get("map", {}).get("4") != 14
        drag_entry(4, 1, 14)
        a2 = alerts(); m2 = mapping(WATER); pv2 = J(JS_PREVIEW)
        shot("02_drag_i4_to_L1_14")
        check("DRAG i4 onto L1:14 maps it in the R1-S2-only scope (after undoing the click mapping)",
              gone and not a2 and m2 and m2["map"].get("4") == 14 and m2["line"] == 1 and m2["local"] and pv2 and pv2["match"], {"alerts": a2, "mapping": m2})

        # ---------------------------------------------------------------- guards that must stay
        empty = c.js("(()=>{for(const l of [0,1,3])for(let i=1;i<16;i++)if(!isProtected(l)&&effCramAt(l,i)==null)return [l,i];return null})()")
        if empty:
            before = J(SNAP); click_entry(empty[0], empty[1]); ga = alerts(); after = J(SNAP)
            g_empty = bool(ga) and after == before
        else:
            g_empty, ga = None, "no empty entry on lines 0/1/3"
        before = J(SNAP); click_entry(1, 0); g0 = alerts(); after0 = J(SNAP)
        prot2 = c.js("isProtected(2)")
        l2e = c.js("(()=>{for(let i=1;i<16;i++)if(effCramAt(2,i)==null)return i;return null})()")
        if prot2 and l2e is not None:
            b2 = J(SNAP); click_entry(2, l2e); gp = alerts(); a2s = J(SNAP); g_prot = bool(gp) and a2s == b2
        else:
            g_prot, gp = None, {"protected": prot2, "empty": l2e}
        facts["guards"] = {"empty": [empty, ga], "index0": g0, "protected": gp}
        check("guards preserved: an EMPTY entry is refused (filling it would create a colour automatically); index 0 (transparent) is refused; an empty protected Line-2 entry is refused — none changes anything",
              g_empty is not False and bool(g0) and after0 == before and g_prot is not False, facts["guards"])

        # ---------------------------------------------------------------- another newly integrated sprite + an existing sprite
        pick_usage(BODY, "Suspended spike plate")
        scope("local")
        bsrc = J("JSON.stringify(U.used_colors.map(c=>c.src_index))")
        mm = UM_used = J(f"JSON.stringify((UM()['{BODY}']||{{index_map:{{}}}}).index_map)")
        tgt_b = c.js("(()=>{const used=new Set(Object.values((UM()[MK(U)]||{index_map:{}}).index_map));for(let i=1;i<16;i++)if(effCramAt(1,i)!=null&&!used.has(i))return i;return null})()")
        bb = J(SNAP)
        pick_src(bsrc[0]); click_entry(1, tgt_b); ab = alerts(); mb = mapping(BODY); pvb = J(JS_PREVIEW); ba = J(SNAP)
        shot("03_spike_plate_body_click")
        # PROMT-ID-0349: once a game-wide body mapping exists (Tighe saved one 2026-12-14 that shares entries), the first
        # stage-only edit copies it; if that copy breaks the stage-only rules the 0348 precheck must refuse it up front.
        bvals = [v for k, v in (mm or {}).items() if k not in ("0", str(bsrc[0]))]
        binvalid = (0 in bvals) or len(bvals) != len(set(bvals))
        check("newly integrated sprite (0343 spike plate body, R1-S2 only): click i%s -> L1:%s maps, preview == mapping "
              "(or, when the inherited game-wide mapping is unsaveable stage-only, is refused up front with nothing changed)" % (bsrc[0], tgt_b),
              (bool(ab) and "stage-only rules" in ab[0] and ba == bb) if binvalid else
              (not ab and mb and mb["map"].get(str(bsrc[0])) == tgt_b and mb["local"] and pvb and pvb["match"]),
              {"alerts": ab, "mapping": mb, "before": mm, "inherited_invalid_as_stage_only": binvalid})
        legacy = c.js("""(()=>{for(const r of document.querySelectorAll('#list .row.sprow')){r.click();
            if(U&&!U.env0343&&!U.env0345&&U.authorable!==false&&U.used_colors&&U.used_colors.length&&!/spike plate|Falling water/i.test(U.display_name)&&!/^object:(player|weapon)\\./.test(MK(U)))return MK(U);}return null})()""")
        settle(1.2)
        el_ok = False; le = {}; ref_ok = False; ref = {}
        if legacy:
            c.wait(f"U && MK(U)==={json.dumps(legacy)} && !!document.querySelector('#previews img.pimg')", 60, "existing sprite"); settle(0.8)
            lsrc = c.js("U.used_colors.find(c=>c.src_index>0).src_index")
            pick_src(lsrc)
            # (a) stage-only: if the inherited game-wide mapping breaks the stage-only rules, the edit is refused up front
            if c.js("!!document.querySelector('#uscope button[data-uscope=local]') && !document.querySelector('#uscope button[data-uscope=local]').disabled"):
                scope("local")
                lt = c.js("(()=>{const m=UM()[MK(U)]||{index_map:{}};const l=m.line!=null?m.line:1;const used=new Set(Object.values(m.index_map));for(let i=1;i<16;i++)if(effCramAt(l,i)!=null&&!used.has(i))return [l,i];return null})()")
                inh = J("JSON.stringify((UM()[MK(U)]||{index_map:{}}).index_map)")
                b0 = J(SNAP); click_entry(lt[0], lt[1]); al = alerts(); a0 = J(SNAP)
                vals = [v for k, v in inh.items() if k != "0" and k != str(lsrc)]
                invalid = (0 in vals) or len(vals) != len(set(vals))
                ref = {"inherited": inh, "invalid_as_stage_only": invalid, "alerts": al}
                ref_ok = (bool(al) and "stage-only rules" in al[0] and a0 == b0) if invalid else (not al)
            # (b) game-wide: the same click path maps onto an existing colour without touching palette words
            scope("game")
            m0 = J("JSON.stringify(UM()[MK(U)]||null)") or {"line": 0, "index_map": {}}
            gl = m0.get("line") if m0.get("line") is not None else 0
            gi = c.js(f"(()=>{{const used=new Set(Object.values((UM()[MK(U)]||{{index_map:{{}}}}).index_map));for(let i=1;i<16;i++)if(effCramAt({gl},i)!=null&&!used.has(i))return i;return null}})()")
            before_l = J(SNAP); click_entry(gl, gi); al2 = alerts(); ml = J("JSON.stringify(UM()[MK(U)])"); pvl = J(JS_PREVIEW); after_l = J(SNAP)
            shot("04_existing_sprite_click_game_wide")
            le = {"key": legacy, "src": lsrc, "target": [gl, gi], "alerts": al2, "mapping_pen": (ml or {}).get("index_map", {}).get(str(lsrc))}
            el_ok = not al2 and ml and ml["index_map"].get(str(lsrc)) == gi and pvl and pvl["match"] and after_l["lines"] == before_l["lines"]
        check("existing sprite (R1 green sword knight): a stage-only edit whose inherited game-wide mapping would be unsaveable is refused up front with nothing changed", ref_ok, ref)
        check("existing sprite through the same manual click path (game-wide): maps onto an existing colour, palette words unchanged, preview == mapping", el_ok, le)

        # ---------------------------------------------------------------- Save / Reload
        st = c.js(f"{CANON}({{root:POL.usage_palette_mappings,ctx:POL.context_policies,lines:POL.target_palette_lines}})")
        c.js("document.querySelector('#save').click();true")
        c.wait("!DIRTY && /saved/.test(document.querySelector('#dirty').textContent)", 120, "save")
        c.js("document.querySelector('#reload').click();true"); settle(2.0)
        c.wait(f"POL && POL.profile_id==='{COPY}' && !DIRTY", 120, "reload"); settle(1.5)
        persisted = c.js(f"{CANON}({{root:POL.usage_palette_mappings,ctx:POL.context_policies,lines:POL.target_palette_lines}})") == st
        fin = J(SNAP)
        r1s2 = sc
        wm = (((fin["ctx"].get(r1s2) or {}).get("usage_palette_mappings") or {}).get(WATER) or {})
        check("Save -> Reload persists i4 -> L1:14 (R1-S2 only) and the other test mappings", persisted and wm.get("line") == 1 and wm.get("index_map", {}).get("4") == 14, wm)
        # unrelated unchanged
        changed_root = [k for k, v in snap0["root"].items() if fin["root"].get(k) != v and k != legacy]
        ctx_changed = []
        for cid, cp in snap0["ctx"].items():
            f2 = fin["ctx"].get(cid) or {}
            for kk, vv in cp.items():
                if kk == "usage_palette_mappings":
                    ctx_changed += ["%s:%s" % (cid, k) for k, v in (vv or {}).items() if (f2.get(kk) or {}).get(k) != v and k not in (WATER, BODY, legacy)]
                elif f2.get(kk) != vv:
                    ctx_changed.append("%s:%s" % (cid, kk))
        new_ctx_keys = sorted({k for cid, cp in fin["ctx"].items() for k in ((cp or {}).get("usage_palette_mappings") or {})
                               if k not in (((snap0["ctx"].get(cid) or {}).get("usage_palette_mappings")) or {})})
        check("unrelated mappings and palette words unchanged: no game-wide mapping changed, every palette line identical, no other context entry changed, Test 3.0 progressive block identical; only the three tested keys gained R1-S2-only mappings",
              not changed_root and fin["lines"] == snap0["lines"] and not ctx_changed and fin["prog"] == snap0["prog"]
              and set(new_ctx_keys) <= {WATER, BODY, legacy}, {"changed_root": changed_root, "ctx_changed": ctx_changed, "new_ctx": new_ctx_keys})
        facts["js_errors"] = c.js("_errs")
        check("no JavaScript errors", not facts["js_errors"], facts["js_errors"])
    except Exception as e:  # noqa: BLE001
        log.append("ERROR " + repr(e))
        try:
            c.shot(str(out / "1920x1080_99_error.png")); facts["js_errors"] = c.js("_errs"); facts["alerts"] = c.js("window._alerts||[]")
        except Exception:
            pass
    finally:
        proc.terminate()
    Path(args.result).write_text(json.dumps({"checks": checks, "log": log, "facts": facts}, indent=1), encoding="utf-8")


def orchestrate(args):
    from verify_progressive_editor_roundtrip import Client, free_port
    out = Path(args.outdir).resolve() if args.outdir else OUTDIR.resolve()
    out.mkdir(parents=True, exist_ok=True)
    prod_dir = ROOT / "analysis/graphics_optimizer/editor_policy"
    guarded = [ROOT / "specs/palette_decisions.json", ROOT / "analysis/graphics_optimizer/pc090oj_gameplay_workload_manifest.json",
               ROOT / "analysis/graphics_optimizer/cody_pc090oj_census/census.json"]
    shas0 = {str(p): sha(p) for p in list(prod_dir.glob("*.json")) + guarded}
    work = Path(tempfile.mkdtemp(prefix="p0348_ui_")); policy = work / "editor_policy"
    shutil.copytree(prod_dir, policy)
    port = free_port()
    srv_log = open(work / "server.log", "w")
    srv = subprocess.Popen([sys.executable, str(HERE / "server.py"), str(port)], cwd=str(HERE),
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
                        "--result", win(res), "--chrome", args.chrome], text=True,
                       env=dict(os.environ, PYTHONIOENCODING="utf-8", WSLENV="PYTHONIOENCODING"))
        data = json.loads(res.read_text(encoding="utf-8")) if res.exists() else {"checks": [], "log": ["driver produced no result"], "facts": {}}
        saved = policy / (COPY + ".json")
        if saved.exists():
            import profile_resolution as pr
            try:
                pr.validate_v2(json.loads(saved.read_text()), purpose="authoring", colors=pr.ArcadeColorSource()); ok, err = True, ""
            except pr.ProfileError as e:
                ok, err = False, str(e)
            data["checks"].append({"check": "saved disposable profile passes the shared v2 validation", "pass": ok, "detail": err})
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
    data.update({"tool": "verify_manual_mapping_v2_0348.py", "promt": "PROMT-ID-0348", "summary": f"{npass}/{len(data['checks'])} checks pass"})
    (out / "results.json").write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    print("\n".join(data["log"]))
    for c in data["checks"][-2:]:
        print(("PASS " if c["pass"] else "FAIL ") + c["check"])
    print(data["summary"])
    return 0 if data["checks"] and npass == len(data["checks"]) and not any(l.startswith("ERROR") for l in data["log"]) else 1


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
