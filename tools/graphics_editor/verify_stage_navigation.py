#!/usr/bin/env python3
"""PROMT-ID-0317 real-browser verification: unified Stage / Position navigation with automatic palette resolution.

Disposable copy of editor_policy/ + headless Windows Chrome (same harness as 0312/0313/0315).  Demonstrates:
  * R1-S1 (legacy): Position bar instead of Area buttons; outdoor record 3 -> cave record 5 on one palette context.
  * R3-S1 (Test 3.0): every record 46..61 forward, then backward, resolves the source-qualified configuration
    (stage_positions.py: original scroll progression + terrain bounds); the Layer-A map has no grey "not in this
    configuration" tiles where the old entry-stuck behaviour had them; screenshots at the entry cave, waterfall,
    masonry, exterior and fortress.
  * Valid transition-state choice (record 55), sky row (58), animation phase (50), manual override + return.
  * Rapid selection changes: only the final record's palette is shown.
  * Pending / failed resolution: no "no conflicts" claim, actionable Retry.
  * R1 <-> R3 switching without stale palette, checks, filters or map selection.
  * Mapped family edit after navigation, Undo (palette re-resolves, never stale), unmapped family add, Save/Reload.
Production Test_3_0.json must be byte-identical after the run.

    python3 tools/graphics_editor/verify_stage_navigation.py
        -> analysis/graphics_optimizer/palette_composer_navigation_0317/*.png + results.json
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
COPY = "nav0317_disposable"
R3 = "PAL-R3-S1-PLANEA-OUTDOOR"
OUTDIR = ROOT / "analysis/graphics_optimizer/palette_composer_navigation_0317"

JS_GREY = """(()=>{if(!LAMAP||!LAMAP.cells)return null;const N=[96,96,104];let n=0,g=0;
  LAMAP.cells.forEach(c=>{if(!c.uid||!LAMAP.tiles[c.code+''])return;n++;const p=WS.tilePal(c.code,c.bank);if(p.every(x=>x[0]===N[0]&&x[1]===N[1]&&x[2]===N[2]))g++;});
  return {cells:n,grey:g}})()"""
JS_STATE = """JSON.stringify({rec:WS.record,geo:PROG.state.geo,row:PROG.state.row,state:PROG.state.state,ready:WS.ready(),err:PROG.state.err,
  scene:PROG.state.scene,active:ACTIVE_SCENE,override:WS.override,valid:document.querySelector('#valid').innerText,
  pal:document.querySelector('#genlines').innerText.slice(0,160),chip:(document.querySelector('#palstat')||{}).textContent||null})"""


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def driver(args):
    import socket
    import urllib.request
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    udd = tempfile.mkdtemp(prefix="p0317_chrome_")
    s = socket.socket(); s.bind(("127.0.0.1", 0)); dport = s.getsockname()[1]; s.close()
    proc = subprocess.Popen([args.chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
                             f"--user-data-dir={udd}", f"--remote-debugging-port={dport}", "--remote-debugging-address=127.0.0.1",
                             "--window-size=1920,1080", "about:blank"])
    checks, log, facts = [], [], {}

    def check(name, ok, detail=""):
        checks.append({"check": name, "pass": bool(ok), "detail": detail})
        log.append(("PASS " if ok else "FAIL ") + name + (" — " + json.dumps(detail, ensure_ascii=False)[:420] if detail != "" else ""))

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
        st = lambda: json.loads(c.js(JS_STATE))

        def shot(name):
            c.shot(str(out / f"1920x1080_{name}.png"))

        def set_sel(sel, value):
            c.js(f"(()=>{{const s=document.querySelector('{sel}');s.value='{value}';s.dispatchEvent(new Event('change'));return true}})()")

        def goto(rec, extra="true"):
            set_sel("#recsel", rec)
            c.wait(f"!!(WS.record==={rec} && (WS.ready() || !WS.active()) && ({extra}))", 90, f"record {rec}")
            settle(0.6)

        def tab(t):
            c.js(f"document.querySelector('.tabs button[data-t={t}]').click();true"); settle(1.2)

        def map_ready(rec):
            c.wait(f"!!(TAB==='layera' && LAMAP && LAMAP.seg==={rec} && LAMAP._scene===ACTIVE_SCENE && document.querySelector('#center canvas.segcanvas'))", 90, f"map {rec}")
            settle(0.8)

        c.call("Emulation.setDeviceMetricsOverride", width=1920, height=1080, deviceScaleFactor=1, mobile=False)
        c.call("Page.navigate", url=args.url)
        c.wait("document.readyState==='complete' && typeof POL!=='undefined' && POL && O && window.WS", 180, "boot")
        c.js("window._errs=[];window.addEventListener('error',e=>_errs.push(e.message));window.addEventListener('unhandledrejection',e=>_errs.push(String(e.reason)));"
             "window.alert=()=>{};window.confirm=()=>true;try{localStorage.clear()}catch(e){};true")
        c.wait(f"[...document.querySelectorAll('#profile option')].some(o=>o.value==='{PROFILE}')", 60, "profiles")
        set_sel("#profile", PROFILE)
        c.wait(f"POL && POL.profile_id==='{PROFILE}' && isV2()", 120, "Test 3.0 load")
        c.js(f"(()=>{{document.querySelector('#newprofile').value='{COPY}';document.querySelector('#branch').click();return true}})()")
        c.wait(f"POL && POL.profile_id==='{COPY}' && isV2() && !(POL._v2&&POL._v2.read_only)", 120, "editable copy")
        c.wait("document.querySelectorAll('.srp-cell').length>0", 60, "stage cells")
        c.js("document.documentElement.style.setProperty('--left-w','420px');true")

        # ------------------------------------------------ R1-S1 legacy: outdoor -> cave
        c.js("window.srpSelect('R1-S1')")
        c.wait("ACTIVE_SCENE==='PAL-R1-S1-PLANEA-OUTDOOR' && !!document.querySelector('#recsel')", 90, "R1-S1")
        tab("layera")
        recs = c.js("[...document.querySelectorAll('#recsel option')].map(o=>o.textContent)")
        vis_area_btns = c.js("[...document.querySelectorAll('#srp-envs button')].filter(b=>b.offsetParent&&!b.closest('.tech')&&!['posprev','posnext'].includes(b.id)).map(b=>b.textContent)")
        check("R1-S1: one Position control (records 0–15, caves named by record); no separate Area buttons in normal browsing",
              len(recs) == 16 and recs[5] == "Record 5 · Cave S4" and recs[0] == "Record 0 · Outdoor" and not vis_area_btns,
              {"records": recs[:6] + ["…"], "visible_area_buttons": vis_area_btns})
        goto(3, "LAMAPSEG===3"); map_ready(3)
        c.js("(()=>{const b=[...document.querySelectorAll('#list .zoombar button')].find(b=>b.textContent==='Genesis');b&&b.click();return true})()"); settle(2)
        shot("01_r1s1_record3_outdoor")
        c.js("document.querySelector('#posnext').click();true"); c.wait("WS.record===4", 30); settle(0.5)
        c.js("document.querySelector('#posnext').click();true"); c.wait("WS.record===5", 30); map_ready(5)
        r1 = st()
        hdr = c.js("document.querySelector('#center .labar b').textContent")
        palbar = c.js("document.querySelector('#palauto').textContent")
        check("R1-S1 ▶▶ outdoor record 3 -> cave record 5: map follows (record 5), palette stays the stage's one Round 1 context and says so",
              r1["rec"] == 5 and "record 5" in hdr and "one palette for every record" in palbar and c.js("SCOPE") == "context:gameplay.r01.p01",
              {"header": hdr, "palette": palbar, "scope": c.js("SCOPE")})
        shot("02_r1s1_record5_cave")

        # ------------------------------------------------ R3-S1: automatic configuration per record
        c.js("window.srpSelect('R3-S1')")
        c.wait(f"ACTIVE_SCENE==='{R3}' && WS.active() && WS.ready() && WS.positions && WS.positions.supported", 180, "R3-S1")
        settle(1.5)
        s0 = st()
        check("switching R1 -> R3 starts at record 46 with the entry-46 configuration, resolved (no R1 palette or checks carried over)",
              s0["rec"] == 46 and s0["geo"] == "entry-46" and s0["ready"] and "record 46" in s0["valid"] and "Round 1" not in s0["valid"], s0)
        pos = c.js("WS.positions.records")
        facts["positions"] = [{"record": p["record"], "default": p["default"], "row": p["default_row"],
                               "options": [o["geo"] for o in p["options"]]} for p in pos]
        tab("layera")
        c.js("(()=>{const b=[...document.querySelectorAll('#list .zoombar button')].find(b=>b.textContent==='Genesis');b&&b.click();return true})()")
        map_ready(46)
        fwd, greys = [], {}
        names = {46: "03_r3s1_entry_cave", 50: "04_r3s1_waterfall", 53: "05_r3s1_masonry", 56: "06_r3s1_exterior", 60: "07_r3s1_fortress"}
        for p in pos:
            r = p["record"]
            if r != 46:
                c.js("document.querySelector('#posnext').click();true")
                c.wait(f"!!(WS.record==={r} && WS.ready())", 90, f"next {r}")
                map_ready(r)
            s1 = st(); g = c.js(JS_GREY); greys[r] = g
            fwd.append({"record": r, "geo": s1["geo"], "row": s1["row"], "expect": p["default"], "grey": g})
            if r in names:
                shot(names[r])
        check("▶ forward through every R3-S1 record 46→61: each resolves its source-qualified default configuration (and sky row)",
              all(f["geo"] == f["expect"] for f in fwd) and all(f["row"] == p["default_row"] or p["default_row"] is None for f, p in zip(fwd, pos)),
              [(f["record"], f["geo"], f["row"]) for f in fwd])
        check("Layer-A map at every record: no grey 'not in this configuration' terrain under the automatic configuration",
              all(g and g["grey"] == 0 for g in greys.values()), {r: g["grey"] for r, g in greys.items()})
        # the old behaviour: configuration stuck at entry-46 while browsing later records
        c.js("document.querySelector('#techtoggle').click();true"); settle(0.5)
        goto(58); map_ready(58)
        set_sel("#mansel", "entry-46")
        c.wait("!!(WS.override==='entry-46' && PROG.state.geo==='entry-46' && WS.ready() && document.querySelector('#overridenote'))", 60, "override")
        settle(1.2); stale_grey = c.js(JS_GREY)
        shot("08_r3s1_record58_manual_override_entry46")
        check("manual configuration override (Technical details) still allows the old 'entry palette at record 58' investigation, clearly labelled — it is what produced grey terrain",
              stale_grey["grey"] > 0 and "Manual configuration" in c.js("document.querySelector('#overridenote').textContent"),
              {"grey_cells_with_entry46_at_58": stale_grey, "automatic": greys[58]})
        c.js("document.querySelector('#posauto').click();true")
        c.wait("!!(!WS.override && PROG.state.geo==='58_59-prefix' && WS.ready())", 60, "auto again")
        check("'Return to automatic' restores the record's configuration", st()["geo"] == "58_59-prefix", st()["geo"])
        c.js("document.querySelector('#techtoggle').click();true"); settle(0.3)
        # backward
        back = []
        goto(61)
        for r in (60, 59, 58, 57, 56, 55):
            c.js("document.querySelector('#posprev').click();true")
            c.wait(f"!!(WS.record==={r} && WS.ready())", 90, f"prev {r}")
            back.append((r, st()["geo"]))
        exp = {p["record"]: p["default"] for p in pos}
        check("◀ backward 61→55 re-resolves each record (no configuration left over from the later record)",
              all(g == exp[r] for r, g in back), back)
        # transition states at record 55 + sky + animation
        opts55 = c.js("[...document.querySelectorAll('#possel option')].map(o=>[o.value,o.textContent])")
        set_sel("#possel", "55_56-handoff")
        c.wait("!!(PROG.state.geo==='55_56-handoff' && WS.ready())", 60, "handoff")
        settle(0.8); shot("09_r3s1_record55_state_selector")
        lah = c.js("(document.querySelector('#lahead')||{}).textContent||''")
        check("Layer-A note describes the current record and configuration (not the previous one)",
              "record 55" in lah and "handoff" in lah, lah)
        c.js("document.querySelector('#posnext').click();true"); c.wait("WS.record===56 && WS.ready()", 60)
        c.js("document.querySelector('#posprev').click();true"); c.wait("WS.record===55 && WS.ready()", 60)
        check("record 55 offers its valid palette states (labelled, default marked); the chosen state applies and is remembered for that record",
              [o[0] for o in opts55] == ["55_56_opaque_prefix", "55_56-handoff", "exterior"] and "(default here)" in opts55[0][1]
              and st()["geo"] == "55_56-handoff", {"options": opts55, "after_revisit": st()["geo"]})
        goto(58)
        rows58 = c.js("[...document.querySelectorAll('#skysel option')].map(o=>o.value)")
        set_sel("#skysel", "6"); c.wait("!!(PROG.state.row==='6' && WS.ready())", 60, "row 6")
        check("sky rows appear only where the arcade shows them (record 58: rows 5/6) and select the resolved row",
              rows58 == ["5", "6"] and st()["row"] == "6" and not c.js("!!document.querySelector('#animsel')"), {"rows": rows58})
        goto(47)
        no_ctl47 = c.js("!document.querySelector('#skysel') && !document.querySelector('#animsel') && !document.querySelector('#possel')")
        goto(50)
        set_sel("#animsel", "active_1"); c.wait("!!(PROG.state.state==='active_1' && WS.ready())", 60, "anim")
        check("animation phase only where applicable (none at 47; waterfall phases at 50), resolved per phase",
              no_ctl47 and st()["state"] == "active_1", st()["state"])
        # rapid changes: only the last selection may be displayed
        c.js("(()=>{const s=document.querySelector('#recsel');for(const v of ['47','52','58','53']){s.value=v;s.dispatchEvent(new Event('change'));}return true})()")
        c.wait("!!(WS.record===53 && WS.ready())", 90, "rapid")
        settle(2.5)
        check("rapid record changes (47→52→58→53): the palette shown is the final record's, never an earlier response",
              st()["geo"] == "53_54" and st()["ready"], st())
        # pending + failed resolution
        c.js("window._f0=window.fetch;window.fetch=(u,o)=>String(u).includes('/api/progressive/resolve')?new Promise(r=>setTimeout(()=>r(window._f0(u,o)),2500)):window._f0(u,o);true")
        set_sel("#recsel", "54"); settle(0.4)
        pend = st()
        check("while the palette is resolving, the checks never claim 'no conflicts' and the bar says resolving",
              not pend["ready"] and "No palette conflicts" not in pend["valid"] and pend["chip"] == "resolving…", pend)
        c.wait("!!(WS.record===54 && WS.ready())", 60, "slow resolve")
        c.js("window.fetch=(u,o)=>String(u).includes('/api/progressive/resolve')?Promise.resolve(new Response(JSON.stringify({error:'resolver unavailable (simulated)'}),{status:500})):window._f0(u,o);true")
        set_sel("#recsel", "57"); c.wait("!!PROG.state.err", 30, "error"); settle(0.6)
        fail = st()
        retry = c.js("[...document.querySelectorAll('#srp-envs button,#genlines button')].some(b=>b.textContent==='Retry')")
        shot("10_r3s1_resolution_failure_retry")
        c.js("window.fetch=window._f0;true")
        c.js("[...document.querySelectorAll('#srp-envs button')].find(b=>b.textContent==='Retry').click();true")
        c.wait("!!(WS.record===57 && WS.ready())", 60, "retry")
        check("a failed resolution shows an actionable message with Retry (no indefinite 'Resolving', no conflict claim); Retry resolves",
              fail["err"] and "could not be resolved" in fail["pal"] and "No palette conflicts" not in fail["valid"] and retry and st()["geo"] == "57_58",
              {"palette_panel": fail["pal"], "checks": fail["valid"]})

        # ------------------------------------------------ stale state across stage switches
        tab("layera")
        c.js("(()=>{const s=[...document.querySelectorAll('#list .fline')].find(f=>f.querySelector('.lbl')&&f.querySelector('.lbl').textContent==='Bank').querySelector('select');s.selectedIndex=1;s.dispatchEvent(new Event('change'));LAMAPSEL={c:1,r:1,pid:'x'};return true})()")
        settle(0.5)
        bank_set = c.js("LAFILT.bank")
        c.js("window.srpSelect('R1-S1')")
        c.wait("ACTIVE_SCENE==='PAL-R1-S1-PLANEA-OUTDOOR' && !!document.querySelector('#recsel') && !WS.active()", 60, "back to R1")
        settle(1.5)
        r1b = st()
        check("R3 → R1: progressive palette released, checks re-run for R1, Layer-A filters and the map selection cleared",
              r1b["scene"] is None and "record 5" not in r1b["valid"] and "Exterior" not in r1b["valid"] and c.js("LAFILT.bank") == ""
              and c.js("LAMAPSEL===null") and bank_set != "", {"valid": r1b["valid"], "bank_filter_before": bank_set})
        c.js("window.srpSelect('R3-S1')")
        c.wait(f"ACTIVE_SCENE==='{R3}' && WS.ready() && WS.record===46", 120, "R3 again")
        check("R1 → R3 again: fresh at record 46 / entry-46 (no remembered override or record from before)",
              st()["geo"] == "entry-46" and not st()["override"], st())

        # ------------------------------------------------ sprite family edit after navigation, Undo, unmapped add
        goto(57)
        tab("objects")
        c.wait("document.querySelectorAll('#list .row.sprow[data-use]:not(.unmapped)').length>0", 60, "sprite rows")
        use = c.js("document.querySelector('#list .row.sprow[data-use=\"enemy.field.family0\"]')?'enemy.field.family0':document.querySelector('#list .row.sprow[data-use]:not(.unmapped)').dataset.use")
        c.js(f"document.querySelector('#list .row.sprow[data-use=\"{use}\"]').click();true")
        c.wait("!!(WS.family && WS.family.model && document.querySelectorAll('#previews canvas').length===2 && document.querySelector('#maptable .famtr[data-pen]'))", 90, "family")
        settle(1.2)
        pen, line, cur = c.js("(()=>{const f=WS.family,b=f.model.banks.find(x=>x.bank===f.bank);const p=b.pens.find(p=>p.index!=null);return [p.pen,b.line,p.index]})()")
        free = c.js(f"(()=>{{const f=WS.family,b=f.model.banks.find(x=>x.bank===f.bank);const used=new Set(b.pens.map(p=>p.index));for(let i=1;i<16;i++)if(!used.has(i))return i;return null}})()")
        c.js(f"document.querySelector('#maptable .famtr[data-pen=\"{pen}\"]').click();true")
        c.wait(f"!!(WS.source && WS.source.pen==={pen})", 20, "pen")
        c.js("window._p0=POL;true")
        c.js(f"document.querySelector('#genlines .sw[data-slot=\"{line}/{free}\"]').click();true")
        c.wait("!!(POL!==window._p0 && WS.family && WS.family.pol===POL)", 90, "family edit")
        c.wait("WS.ready()", 60, "re-resolve after edit"); settle(1.0)
        new_ix = c.js(f"(()=>{{const f=WS.family,b=f.model.banks.find(x=>x.bank===f.bank);return b.pens.find(p=>p.pen==={pen}).index}})()")
        shot("11_r3s1_record57_family_edit_after_navigation")
        check(f"sprite family selection and family-level edit work after navigating to record 57 ({use}: pen {pen} → Line {line} entry {free})",
              new_ix == free and st()["rec"] == 57 and st()["geo"] == "57_58", {"use": use, "before": cur, "after": new_ix})
        c.js("window._p1=POL;document.querySelector('#undo').click();true")
        c.wait("!!(POL!==window._p1)", 30, "undo")
        stale_after_undo = c.js("PROG.state.resPol!==POL ? 'stale-detected' : 'same'")
        c.wait("WS.ready()", 60, "re-resolve after undo"); settle(0.8)
        check("Undo replaces the working copy and the palette re-resolves for it (no stale palette, no stuck 'Resolving')",
              st()["ready"] and st()["geo"] == "57_58", {"immediately_after_undo": stale_after_undo})
        # unmapped family (0315 workflow) still works at a navigated position
        c.wait("!!document.querySelector('#list .row.unmapped[data-use=\"hazard.r3.01fc\"]')", 90, "unmapped row")
        c.js("document.querySelector('#list .row.unmapped[data-use=\"hazard.r3.01fc\"]').click();true")
        c.wait("!!(WS.family && WS.family.model && WS.family.model.unmapped && document.querySelector('#maptable .famstart'))", 90, "unmapped panel")
        settle(1.0)
        set_sel("#maptable .famstart", "closest:0")
        c.wait("!!document.querySelector('#maptable button[data-act=\"add\"]:not([disabled])')", 20, "start")
        c.js("window._p2=POL;document.querySelector('#maptable button[data-act=\"add\"]').click();true")
        c.wait("!!(POL!==window._p2 && WS.family && WS.family.model && !WS.family.model.unmapped && WS.family.use==='hazard.r3.01fc')", 120, "added")
        c.wait("WS.ready()", 60); settle(1.5)
        n_added = c.js(f"Object.keys(POL.progressive.scenes['{R3}'].sprite_assignments).filter(k=>k.split(':')[1]==='hazard.r3.01fc').length")
        shot("12_r3s1_unmapped_family_added")
        check("unmapped sprite workflow (0315) still adds a whole family after navigation (falling water, provisional)",
              n_added == 23 and st()["ready"], {"assignments": n_added})
        c.js("document.querySelector('#save').click();true")
        c.wait("!DIRTY", 60, "save"); settle(1.5)
        c.js("document.querySelector('#reload').click();true")
        c.wait(f"POL && POL.profile_id==='{COPY}' && WS.ready()", 120, "reload"); settle(1.5)
        goto(60)
        check("after Save + Reload, position navigation still resolves (record 60 → Fortress)", st()["geo"] == "60_61", st())
        shot("13_r3s1_after_save_reload_record60")
        facts["js_errors"] = c.js("_errs")
        check("no JavaScript errors during the run", not facts["js_errors"], facts["js_errors"])
        facts["saved_copy"] = COPY
    except Exception as e:  # noqa: BLE001
        log.append("ERROR " + repr(e))
        try:
            c.shot(str(out / "1920x1080_99_error.png"))
            log.append("state at error: " + c.js(JS_STATE))
        except Exception:
            pass
    finally:
        proc.terminate()
    Path(args.result).write_text(json.dumps({"checks": checks, "log": log, "facts": facts}, indent=1), encoding="utf-8")


def orchestrate(args):
    from verify_progressive_editor_roundtrip import Client, free_port
    out = (Path(args.outdir) if getattr(args, 'outdir', None) else OUTDIR).resolve(); out.mkdir(parents=True, exist_ok=True)
    prod = ROOT / "analysis/graphics_optimizer/editor_policy" / (PROFILE + ".json")
    prod_sha0 = sha(prod)
    work = Path(tempfile.mkdtemp(prefix="p0317_ui_")); policy = work / "editor_policy"
    shutil.copytree(ROOT / "analysis/graphics_optimizer/editor_policy", policy)
    port = free_port()
    srv = subprocess.Popen([sys.executable, str(HERE / "server.py"), str(port)], cwd=str(HERE),
                           env=dict(os.environ, RASTAN_PALETTE_POLICY_DIR=str(policy)), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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
        saved = policy / (COPY + ".json")
        if saved.exists():
            p = json.loads(saved.read_text()); base = json.loads(prod.read_text())
            same_geos = p["progressive"]["scenes"][R3]["geographies"] == base["progressive"]["scenes"][R3]["geographies"]
            extra.append({"check": "saved copy: browsing changed no configuration data (geographies identical to production; only the authored sprite edits differ)",
                          "pass": same_geos and p.get("usage_palette_mappings") == base.get("usage_palette_mappings"), "detail": ""})
        extra.append({"check": "production Test_3_0.json is byte-identical before and after the run", "pass": sha(prod) == prod_sha0, "detail": prod_sha0[:16]})
    finally:
        srv.terminate()
        try:
            srv.wait(10)
        except subprocess.TimeoutExpired:
            srv.kill()
        shutil.rmtree(work, ignore_errors=True)
    data["checks"] = data["checks"] + extra
    npass = sum(c["pass"] for c in data["checks"])
    data.update({"tool": "verify_stage_navigation.py", "promt": "PROMT-ID-0317", "profile": PROFILE,
                 "production_profile_sha256": prod_sha0,
                 "policy": "disposable copy of analysis/graphics_optimizer/editor_policy (deleted after the run)",
                 "summary": f"{npass}/{len(data['checks'])} checks pass"})
    (out / "results.json").write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    print("\n".join(data["log"]))
    for c in extra:
        print(("PASS " if c["pass"] else "FAIL ") + c["check"])
    print(data["summary"]); print("screenshots:", out)
    ok = data["checks"] and npass == len(data["checks"]) and not any(l.startswith("ERROR") for l in data["log"])
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--driver", action="store_true")
    ap.add_argument("--url"); ap.add_argument("--out"); ap.add_argument("--result")
    ap.add_argument("--chrome", default=CHROME_DEFAULT)
    ap.add_argument("--outdir", help="evidence folder (default: the 0317 folder; use another to keep its evidence)")
    a = ap.parse_args()
    return driver(a) if a.driver else orchestrate(a)


if __name__ == "__main__":
    sys.exit(main())
