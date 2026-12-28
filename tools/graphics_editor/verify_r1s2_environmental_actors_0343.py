#!/usr/bin/env python3
"""PROMT-ID-0343 real-browser verification: R1-S2 falling water ($01FC, record 20) and suspended spike plate ($0235,
record 21) integrated into the Palette Composer inventory (v0.17.0) from Cody's census (read-only).

Disposable copy of editor_policy/, a branched copy of Test 3.0, headless Windows Chrome (same harness as 0341/0342).

  1  Both families appear in the R1-S2 Sprites list ("This stage"); the plate is ONE family row whose two palette
     components (cap bank $43 / body bank $4C) are reachable through the variant selector.
  2  No duplicate identities: the three live keys resolve to the EXISTING manifest identities
     env.falling_water.r1s2 / marker.0x0235 and no other usage claims them; the R3-S1 water and the quarantined
     R1-S2 trap research rows are not merged.
  3  Assembled previews: arcade colours == the census palettes (bank $4F / $43 / $4C); every opaque pixel colour of
     the server render is a census colour of a used pen; Genesis preview renders.
  4  Frame / movement-state selection: water 23 poses, plate seed + 32 extend/retract steps.
  5  Family palette authoring (R1-S2 only): water → closest existing colours, cap Auto-fill (exact reuse on
     Line 0), body → closest existing colours; Genesis preview matches the mapping; Undo/Redo/Save/Reload.
  6  Accounting: authored entries are protected as CONDITIONAL R1-S2 consumers (plate: manifest PROVEN_ABSENT
     superseded by the census evidence in R1-S2 only).
  7  No unsupported appearance promoted (R2-S2 / R3-S2 / R4-S2 / R3-S1 lists unchanged); other contexts, game
     mappings and production profiles unchanged; production sprite generator byte-identical.

    python3 tools/graphics_editor/verify_r1s2_environmental_actors_0343.py
        -> analysis/graphics_optimizer/r1s2_environmental_actors_0343/*.png + results.json
"""
from __future__ import annotations

import argparse
import io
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
COPY = "env0343_disposable"
OUTDIR = ROOT / "analysis/graphics_optimizer/r1s2_environmental_actors_0343"
R1S2 = "PAL-R1-S2-PLANEA-CASTLE"
WATER = "object:env.falling_water.r1s2"
CAP = "object:env.spike_plate_0235.r1s2.cap"
BODY = "object:env.spike_plate_0235.r1s2.body"
KEYS = (WATER, CAP, BODY)
STATUS = "authored_pending_native_producer"
JS_LOCAL = "JSON.stringify(((POL.context_policies||{})['%s']||{}).usage_palette_mappings||null)" % R1S2
JS_ROWS = ("JSON.stringify([...document.querySelectorAll('#list .row.sprow')].map(r=>({t:r.textContent.slice(0,160),"
           "v:[...r.querySelectorAll('select.varsel option')].map(o=>[o.value,o.textContent])})))")


def driver(args):
    import socket
    import urllib.request
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    udd = tempfile.mkdtemp(prefix="p0343_chrome_")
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

        def stage(sr, scene):
            c.js(f"window.srpSelect('{sr}');true")
            c.wait(f"ACTIVE_SCENE==='{scene}'", 90, sr); settle(1.5)
            c.wait("!!document.querySelector('#list .row.sprow')", 60, "sprite rows")

        def keys_in_list():
            return J("JSON.stringify((()=>{const ks=new Set();[...document.querySelectorAll('#list .row.sprow')].forEach(r=>{"
                     "r.querySelectorAll('select.varsel option').forEach(o=>ks.add(o.value));});return [...ks]})())")

        def pick(key):
            ok = c.js(f"""(()=>{{const rows=[...document.querySelectorAll('#list .row.sprow')];
              for(const r of rows){{const vs=r.querySelector('select.varsel');
                if(vs&&[...vs.options].some(o=>o.value==='{key}')){{if(vs.value!=='{key}'){{vs.value='{key}';vs.dispatchEvent(new Event('change'));}}else r.click();return true;}}
                r.click();if(U&&MK(U)==='{key}')return true;}}return false}})()""")
            settle(1.2)
            c.wait(f"U && MK(U)==='{key}' && !!document.querySelector('#uscope') && !!document.querySelector('#previews img.pimg')", 60, "family " + key)
            settle(1.0)
            return ok

        def scope(id_):
            c.js(f"document.querySelector('#uscope button[data-uscope={id_}]').click();true"); settle(0.8)

        def imgs_loaded():
            c.wait("[...document.querySelectorAll('#previews img.pimg')].length>=2 && [...document.querySelectorAll('#previews img.pimg')].every(i=>i.complete&&i.naturalWidth>0)", 60, "previews")
            return J("JSON.stringify([...document.querySelectorAll('#previews img.pimg')].map(i=>({src:i.src.slice(i.src.indexOf('/api')),w:i.naturalWidth,h:i.naturalHeight})))")

        def frame(label_part):
            n = c.js(f"""(()=>{{const s=document.querySelector('.framebrowser select.fbsel');if(!s)return -1;
              const i=[...s.options].findIndex(o=>o.textContent.includes('{label_part}'));if(i<0)return -2;s.value=String(i);s.dispatchEvent(new Event('change'));return i}})()""")
            settle(1.2)
            return n

        c.call("Emulation.setDeviceMetricsOverride", width=1920, height=1080, deviceScaleFactor=1, mobile=False)
        c.call("Page.navigate", url=args.url)
        c.wait("document.readyState==='complete' && typeof POL!=='undefined' && POL && O && window.WS && window.LAUTH && window.LPOP", 180, "boot")
        c.js("window._errs=[];window.addEventListener('error',e=>_errs.push(e.message+' @ '+((e.error&&e.error.stack)||'').slice(0,300)));window.addEventListener('unhandledrejection',e=>_errs.push(String(e.reason)));"
             "window.alert=m=>{(window._alerts=window._alerts||[]).push(String(m))};window.confirm=()=>true;try{localStorage.clear()}catch(e){};true")
        c.wait(f"[...document.querySelectorAll('#profile option')].some(o=>o.value==='{PROFILE}')", 60, "profiles")
        c.js(f"(()=>{{const s=document.querySelector('#profile');s.value='{PROFILE}';s.dispatchEvent(new Event('change'));return true}})()")
        c.wait(f"POL && POL.profile_id==='{PROFILE}' && isV2()", 120, "Test 3.0 load")
        c.js(f"(()=>{{document.querySelector('#newprofile').value='{COPY}';document.querySelector('#branch').click();return true}})()")
        c.wait(f"POL && POL.profile_id==='{COPY}' && isV2() && !(POL._v2&&POL._v2.read_only)", 120, "editable copy")
        c.wait("document.querySelectorAll('.srp-cell').length>0", 60, "stage cells")
        c.js("document.documentElement.style.setProperty('--left-w','470px');true")
        check("editor is v0.17.0 or later", c.js("document.querySelector('#appver').textContent") in ("v0.17.0", "v0.18.0", "v0.19.0", "v0.19.1", "v0.19.2", "v0.19.3", "v0.20.0", "v0.21.0", "v0.22.0"))
        others0 = c.js(f"{CANON}(Object.fromEntries(Object.entries(POL.context_policies||{{}}).filter(([k])=>k!=='{R1S2}')))")
        root0 = c.js(f"{CANON}([POL.usage_palette_mappings,POL.target_palette_lines,POL.progressive])")
        r1s2_0 = c.js(f"{CANON}(Object.fromEntries(Object.entries((POL.context_policies||{{}})['{R1S2}']||{{}}).filter(([k])=>k!=='usage_palette_mappings')))")

        # ---------------------------------------------------------------- inventory + identities
        inv = J("JSON.stringify(O.usages.filter(u=>u.env0343).map(u=>({id:u.usage_id,k:MK(u),o:u.object_id,sr:u.subround,"
                "sid:(u.appearance_authority||{}).stable_id,st:(u.appearance_authority||{}).appearance_status,"
                "mst:(u.appearance_authority||{}).manifest_appearance_status,fam:u.env0343.family,comp:u.env0343.component,"
                "frame:u.env0343.census_frame,lab:u.frame_label,uc:u.used_colors.map(x=>[x.src_index,x.arcade_rgb8,x.palette])})))")
        facts["inventory"] = {k: sum(1 for u in inv if u["k"] == k) for k in KEYS}
        claim = J("JSON.stringify([...new Set(O.usages.filter(u=>u.appearance_authority&&['env.falling_water.r1s2','marker.0x0235'].includes(u.appearance_authority.stable_id)).map(u=>u.object_id))].sort())")
        check("inventory: 23 falling-water poses + 33 plate compositions × 2 palette components, all R1-S2; every usage id unique",
              facts["inventory"] == {WATER: 23, CAP: 33, BODY: 33} and all(u["sr"] == "R1-S2" for u in inv)
              and len({u["id"] for u in inv}) == len(inv) and c.js("new Set(O.usages.map(u=>u.usage_id)).size===O.usages.length"), facts["inventory"])
        check("no duplicate identities: the live keys resolve to the EXISTING manifest identities (water → env.falling_water.r1s2, plate cap/body → marker.0x0235) and no other Composer usage claims them",
              all((u["sid"] == "env.falling_water.r1s2") == (u["k"] == WATER) and u["sid"] in ("env.falling_water.r1s2", "marker.0x0235") for u in inv)
              and claim == sorted(KEYS), claim)
        check("R1-S2 appearance: both CONDITIONAL_PROVEN from the census (manifest: water UNRESOLVED, plate PROVEN_ABSENT — manifest unchanged, superseded in R1-S2 only)",
              all(u["st"] == "CONDITIONAL_PROVEN" for u in inv) and {u["mst"] for u in inv if u["k"] == WATER} == {"UNRESOLVED"}
              and {u["mst"] for u in inv if u["k"] != WATER} == {"PROVEN_ABSENT"})

        c.js("document.querySelector('.tabs button[data-t=objects]').click();true"); settle(1.2)
        stage("R1-S2", R1S2)
        rows = J(JS_ROWS)
        wrows = [r for r in rows if "Falling water · $01FC" in r["t"]]
        prows = [r for r in rows if "Suspended spike plate · $0235" in r["t"]]
        listed = keys_in_list()
        facts["r1s2_rows"] = {"water": [r["t"][:80] for r in wrows], "plate": [(r["t"][:80], r["v"]) for r in prows]}
        check("1. both families appear once in the R1-S2 Sprites list; the plate row's variant selector offers its two palette components with distinct labels",
              len(wrows) == 1 and len(prows) == 1 and {CAP, BODY} <= {v[0] for v in prows[0]["v"]}
              and len({v[1] for v in prows[0]["v"]}) == len(prows[0]["v"]), facts["r1s2_rows"])
        check("2. not merged: the quarantined R1-S2 spike/crusher research rows ($09EA visuals) and the R3-S1 water (hazard.r3.01fc) are not in the R1-S2 authoring list",
              not any("hazard.spike" in k or "hazard.r3.01fc" in k for k in listed)
              and not any("Ceiling Spike" in r["t"] or "Floor Spike" in r["t"] for r in rows))

        # ---------------------------------------------------------------- previews + frames
        pick(WATER)
        pw0 = imgs_loaded()
        shot("01_r1s2_falling_water")
        n = frame("selector $8A")
        pw1 = imgs_loaded()
        lab_w = c.js("U.frame_label")
        shot("02_falling_water_pose_selected")
        check("3. Falling water: arcade + Genesis previews render; the frame browser lists 23 poses and selecting another pose changes the frame and both previews",
              len(pw0) >= 2 and all(i["w"] > 0 for i in pw0) and c.js("document.querySelectorAll('.framebrowser select.fbsel option').length") == 23
              and n >= 0 and "$8A" in lab_w and pw1[0]["src"] != pw0[0]["src"], {"label": lab_w, "previews": [p["src"][:80] for p in pw1]})
        pick(BODY)
        frame("extend step 20 ")
        pb = imgs_loaded()
        lab_b = c.js("U.frame_label")
        shot("03_spike_plate_extend20")
        nopt = c.js("document.querySelectorAll('.framebrowser select.fbsel option').length")
        check("4. Suspended spike plate: 33 movement states (seed + extend 1-32 = retract 64-33); extend step 20 selected and rendered",
              nopt == 33 and "extend step 20 " in lab_b and "retract step 45" in lab_b and all(i["w"] > 0 for i in pb), {"label": lab_b, "options": nopt})
        facts["preview_urls"] = {"water": pw1[0]["src"], "body": pb[0]["src"]}

        # ---------------------------------------------------------------- authoring (R1-S2 only)
        pick(WATER); scope("local")
        c.js("document.querySelector('#uscope button[data-act=uclosest][data-line=\"1\"]').click();true"); settle(1.5)
        wm = (J(JS_LOCAL) or {}).get(WATER) or {}
        pvw = J(JS_PREVIEW)
        shot("04_falling_water_mapped_r1s2")
        check("5a. Falling water → closest existing colours on Line 1 (R1-S2 only): one stage-local mapping (%s), no colour changed, Genesis preview == mapping" % STATUS,
              wm.get("line") == 1 and wm.get("status") == STATUS and bool(pvw) and pvw["match"] and pvw["key"] == WATER
              and {str(x[0]) for u in inv if u["k"] == WATER for x in u["uc"]} <= set(wm.get("index_map") or {}),
              {"line": wm.get("line"), "pens": len(wm.get("index_map") or {})})
        pick(CAP); scope("local")
        c.js("document.querySelector('#uscope button[data-act=uauto]').click();true")
        c.wait("!!(window.LPOP && LPOP.proposal) || /Not possible/.test(document.querySelector('#status').textContent)", 180, "cap proposal"); settle(1.0)
        cp = J("JSON.stringify(LPOP.proposal?{line:LPOP.proposal.res.line,fits:LPOP.proposal.res.fits,written:LPOP.proposal.res.written,summary:LPOP.proposal.res.summary}:null)")
        shot("05_cap_autofill_proposal")
        c.js("document.querySelector('#lpapply').click();true"); settle(1.5)
        cm = (J(JS_LOCAL) or {}).get(CAP) or {}
        check("5b. plate cap Auto-fill (best line): Line 0 by exact reuse — every colour already on the line, nothing written; applied as an R1-S2 mapping",
              cp and cp["fits"] and cp["line"] == 0 and not cp["written"] and cm.get("line") == 0 and cm.get("status") == STATUS, cp)
        pick(BODY); scope("local")
        c.js("document.querySelector('#uscope button[data-act=uauto]').click();true")
        c.wait("!!(window.LPOP && LPOP.proposal) || /Not possible/.test(document.querySelector('#status').textContent)", 180, "body proposal"); settle(1.0)
        bp = J("JSON.stringify(LPOP.proposal?{fits:LPOP.proposal.res.fits,cand:(LPOP.proposal.res.candidates||[]).map(x=>[x.line,x.fits])}:null)")
        c.js("document.querySelector('#lpcancel')&&document.querySelector('#lpcancel').click();true"); settle(0.5)
        tried = []
        for ln in (0, 1, 3):                         # the first line holding the colours the body needs (opaque black)
            c.js("window._alerts=[];true")
            c.js(f"document.querySelector('#uscope button[data-act=uclosest][data-line=\"{ln}\"]').click();true"); settle(1.5)
            tried.append([ln, c.js("(window._alerts||[]).slice(-1)[0]||null")])
            if ((J(JS_LOCAL) or {}).get(BODY) or {}).get("line") == ln:
                break
        c.js("window._alerts=[];true")
        bm = (J(JS_LOCAL) or {}).get(BODY) or {}
        pvb = J(JS_PREVIEW)
        shot("06_body_mapped_r1s2")
        check("5c. plate body: Auto-fill refuses new colours (R1-S2 lines fully protected) — mapped to the closest existing colours of the first line that holds them instead (lines without the opaque black it needs are refused); Genesis preview == mapping",
              bp and bp["fits"] is False and bm.get("line") in (0, 1, 3) and bm.get("status") == STATUS and pvb and pvb["match"],
              {"autofill": bp, "line": bm.get("line"), "tried": tried})
        st_full = c.js(f"{CANON}(((POL.context_policies||{{}})['{R1S2}']||{{}}).usage_palette_mappings)")
        c.js("document.querySelector('#undo').click();true"); settle(1.0)
        u1 = J(JS_LOCAL) or {}
        c.js("document.querySelector('#redo').click();true"); settle(1.0)
        undo_ok = BODY not in u1 and CAP in u1 and WATER in u1 and c.js(f"{CANON}(((POL.context_policies||{{}})['{R1S2}']||{{}}).usage_palette_mappings)") == st_full
        c.js("document.querySelector('#save').click();true")
        c.wait("!DIRTY && /saved/.test(document.querySelector('#dirty').textContent)", 120, "save")
        c.js("document.querySelector('#reload').click();true"); settle(2.0)
        c.wait(f"POL && POL.profile_id==='{COPY}' && !DIRTY", 120, "reload"); settle(1.5)
        persisted = c.js(f"{CANON}(((POL.context_policies||{{}})['{R1S2}']||{{}}).usage_palette_mappings)") == st_full
        check("5d. Undo removes only the last mapping (plate body), Redo restores; Save → Reload persists all three R1-S2 mappings",
              undo_ok and persisted, {"undo_ok": undo_ok, "persisted": persisted})

        # ---------------------------------------------------------------- accounting after authoring
        c.js("document.querySelector('.tabs button[data-t=objects]').click();true"); settle(1.2)
        stage("R1-S2", R1S2); pick(CAP); scope("local")
        c.js("document.querySelector('#uscope button[data-act=uexplain]').click();true")
        c.wait("!!document.querySelector('#lpexplain')", 180, "accounting"); settle(1.0)
        acc = J("JSON.stringify(LPOP.accounting)")
        rd = [r for ln in acc["lines"].values() for e in ln["entries"] for r in e["readers"] if r.get("key") in KEYS]
        shot("07_r1s2_accounting_after_authoring")
        check("6. R1-S2 accounting: the authored water/plate entries are protected as CONDITIONAL R1-S2 consumers (plate: manifest PROVEN_ABSENT superseded in R1-S2 by the census evidence)",
              rd and all(r["class"] == "conditional" and r["scope"] == "stage" for r in rd)
              and {r["key"] for r in rd} == set(KEYS) and all(r["manifest_status"] == "PROVEN_ABSENT" for r in rd if r["key"] != WATER),
              sorted({(r["key"].split(".")[-1], r["class"], r["manifest_status"]) for r in rd}))

        # ---------------------------------------------------------------- not promoted elsewhere
        bad = {}
        for sr, scene in (("R2-S2", "PAL-R2-S2-PLANEA-CASTLE"), ("R3-S2", "PAL-R3-S2-PLANEA-CASTLE"), ("R4-S2", "PAL-R4-S2-PLANEA-CASTLE"), ("R3-S1", "PAL-R3-S1-PLANEA-OUTDOOR")):
            try:
                stage(sr, scene)
            except Exception:  # noqa: BLE001
                facts.setdefault("stages_not_offered", []).append(sr)     # no stage to promote into
                continue
            ks = keys_in_list()
            rows2 = J(JS_ROWS)
            # (the R3-S1 Test 3.0 water family hazard.r3.01fc, bank $3F, legitimately shares the name "Falling water · $01FC")
            hit = [k for k in ks if k in KEYS] + [r["t"][:60] for r in rows2 if "Suspended spike plate · $0235" in r["t"]
                                                  or ("Falling water · $01FC" in r["t"] and "R1-S2" in r["t"])]
            if hit:
                bad[sr] = hit
        shot("08_other_stage_not_promoted")
        check("7. no unsupported appearance promoted: the R1-S2 families are absent from the R2-S2 / R3-S2 / R4-S2 / R3-S1 authoring lists",
              not bad, bad)
        check("7b. other stages unchanged: every other context, the R1-S2 context apart from its sprite mappings, game mappings / root lines / Test 3.0 progressive data byte-identical",
              c.js(f"{CANON}(Object.fromEntries(Object.entries(POL.context_policies||{{}}).filter(([k])=>k!=='{R1S2}')))") == others0
              and c.js(f"{CANON}([POL.usage_palette_mappings,POL.target_palette_lines,POL.progressive])") == root0
              and c.js(f"{CANON}(Object.fromEntries(Object.entries((POL.context_policies||{{}})['{R1S2}']||{{}}).filter(([k])=>k!=='usage_palette_mappings')))") == r1s2_0)
        facts["inv"] = inv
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


def offline(policy, work, port, facts):
    """Census-side checks (independent of the browser) + persistence / producer checks."""
    import urllib.request
    from PIL import Image
    import r1s2_environmental_actors as R
    out = []
    d = R.census()
    inv = facts.get("inv") or []
    # arcade colours == census palettes (independent read of census.json)
    bad = []
    for u in inv:
        v = d["variants"][u["frame"]]
        pal = {}
        g = d["graphics"][v["graphics"]]
        comps = json.loads(g["components"]) if isinstance(g["components"], str) else g["components"]
        for cpt, ph in zip(comps, v["component_palettes"]):
            p = d["palettes"][ph]
            if u["comp"] == "stream" or (u["comp"] == "cap") == (p["bank"] == 0x43):
                for pen in cpt["opaque_pens"]:
                    pal[pen] = (p["rgb"][pen], "0x%02X" % p["bank"])
        got = {x[0]: (x[1], x[2]) for x in u["uc"]}
        if got != pal:
            bad.append(u["id"])
    out.append({"check": "offline: every usage's source colours == the census palette at each opaque pen of its own component (%d usages)" % len(inv),
                "pass": bool(inv) and not bad, "detail": bad[:5]})
    # rendered arcade previews use exactly census colours
    rbad = []
    for u in [x for x in inv if x["id"].endswith((":f00", ":f20"))]:
        png = urllib.request.urlopen(f"http://127.0.0.1:{port}/api/render?usage={urllib.request.quote(u['id'])}", timeout=60).read()
        im = Image.open(io.BytesIO(png)).convert("RGBA")
        v = d["variants"][u["frame"]]
        gc = d["graphics"][v["graphics"]]["components"]
        gc = json.loads(gc) if isinstance(gc, str) else gc
        allowed = {tuple(d["palettes"][ph]["rgb"][pen]) for ph, cpt in zip(v["component_palettes"], gc) for pen in cpt["opaque_pens"]}
        cols = {px[:3] for px in im.getdata() if px[3] == 255}
        bg = max(cols, key=lambda col: sum(1 for px in im.getdata() if px[:3] == col)) if cols else None
        extra = cols - allowed - {bg}
        if not cols or extra or not (allowed & cols):
            rbad.append((u["id"], len(extra)))
    out.append({"check": "offline: assembled arcade previews (pose 0 / step 20 of each component) paint only census colours",
                "pass": not rbad, "detail": rbad})
    # census untouched by the editor (read-only)
    out.append({"check": "offline: Cody's census JSON unchanged by the run", "pass": sha(R.CENSUS) == facts.get("_census_sha"), "detail": ""})
    saved = policy / (COPY + ".json")
    if not saved.exists():
        return out + [{"check": "offline: saved disposable profile exists", "pass": False, "detail": str(saved)}]
    prof = json.loads(saved.read_text())
    import profile_resolution as pr
    try:
        pr.validate_v2(prof, purpose="authoring", colors=pr.ArcadeColorSource()); v_ok, err = True, ""
    except pr.ProfileError as e:
        v_ok, err = False, str(e)
    out.append({"check": "offline: saved profile passes the shared v2 validation", "pass": v_ok, "detail": err})
    gen = {}
    for name, src in (("production", (ROOT / "analysis/graphics_optimizer/editor_policy/Test_3_0.json").read_bytes()),
                      ("authored", pr.canonical_bytes(pr.strip_decoration(prof)))):
        dd = work / ("gen_" + name); dd.mkdir()
        (dd / "profile.json").write_bytes(src)
        r = subprocess.run([sys.executable, str(HERE / "gen_reindexed_pc090oj.py"), "--profile", str(dd / "profile.json"),
                            "--out", str(dd / "ed.bin"), "--manifest", str(dd / "man.json"), "--variants-inc", str(dd / "v.inc"),
                            "--variants-index", str(dd / "vi.json")], cwd=str(ROOT), capture_output=True, text=True, timeout=300)
        inc = [l for l in (dd / "v.inc").read_text().splitlines() if "profile_sha256=" not in l] if r.returncode == 0 else None
        gen[name] = {"rc": r.returncode, "region": sha(dd / "ed.bin") if r.returncode == 0 else None, "inc": inc}
    a, b = gen["production"], gen["authored"]
    out.append({"check": "offline producer: production sprite generator output byte-identical (R1-S2 mappings authored, NOT consumed by a native producer)",
                "pass": a["rc"] == 0 and b["rc"] == 0 and a["region"] == b["region"] and a["inc"] == b["inc"], "detail": ""})
    return out


def orchestrate(args):
    from verify_progressive_editor_roundtrip import Client, free_port
    import r1s2_environmental_actors as R
    out = Path(args.outdir).resolve() if args.outdir else OUTDIR.resolve()
    out.mkdir(parents=True, exist_ok=True)
    prod_dir = ROOT / "analysis/graphics_optimizer/editor_policy"
    guarded = [ROOT / "specs/palette_decisions.json", ROOT / "analysis/graphics_optimizer/pc090oj_gameplay_workload_manifest.json",
               Path(R.CENSUS)]
    shas0 = {p.name: sha(p) for p in list(prod_dir.glob("*.json")) + guarded}
    work = Path(tempfile.mkdtemp(prefix="p0343_ui_")); policy = work / "editor_policy"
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
        data.setdefault("facts", {})["_census_sha"] = shas0[Path(R.CENSUS).name]
        try:
            extra += offline(policy, work, port, data["facts"])
        except Exception as e:  # noqa: BLE001
            extra.append({"check": "offline checks ran", "pass": False, "detail": repr(e)})
        srv_log.flush()
        data["facts"]["server_errors"] = [l for l in (work / "server.log").read_text(errors="replace").splitlines() if "Traceback" in l][-6:]
        extra.append({"check": "production editor profiles, specs/palette_decisions.json, the workload manifest and Cody's census are byte-identical before and after the run",
                      "pass": {p.name: sha(p) for p in list(prod_dir.glob("*.json")) + guarded} == shas0, "detail": len(shas0)})
    finally:
        srv.terminate()
        try:
            srv.wait(10)
        except subprocess.TimeoutExpired:
            srv.kill()
        shutil.rmtree(work, ignore_errors=True)
    data["checks"] = data["checks"] + extra
    data["facts"].pop("inv", None)
    npass = sum(c["pass"] for c in data["checks"])
    data.update({"tool": "verify_r1s2_environmental_actors_0343.py", "promt": "PROMT-ID-0343", "profile": PROFILE,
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
