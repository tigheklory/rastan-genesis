#!/usr/bin/env python3
"""PROMT-ID-0345 real-browser verification: the remaining recovered environmental actors from Cody's census
(read-only) in the Palette Composer (v0.18.0), through the 0343 adapter/mechanism.

Disposable copy of editor_policy/, a branched copy of Test 3.0, headless Windows Chrome (0341-0343 harness).

  Targets   rock block $0179 (completes the existing cave-block family + marker-$48 variants), ceiling press
            $0236, sliding hazard $0546, pulsing column $05E9, brick column $0DAB, plus the 0315 add-family path of
            the pooled R3-S1 audit entity hazard.r3.0266.  PROMT-ID-0346 CORRECTION: hazard.r3.0266 is NOT the
            floor spears (it pools every base-$0266 route); the real spears are verify_floor_spears_0346.py.
  Checks    inventory / no duplicate identities; appearance (source-qualified vs PROVISIONAL, All sprites only);
            arcade composite == census colours; frames; Genesis preview == mapping; full multi-component
            composite (0343 plate cap + body together, unmapped component named); authoring at the available
            scope; Undo/Redo/Save/Reload; existing R1/R2/R3-S1 decisions unchanged; generator byte-identical
            for the census keys; census / manifest / registry / production profiles untouched.

    python3 tools/graphics_editor/verify_census_environmental_actors_0345.py
        -> analysis/graphics_optimizer/census_environmental_actors_0345/*.png + results.json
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
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
from verify_progressive_browser import CDP, CHROME_DEFAULT  # noqa: E402
from verify_subround_sprite_mapping import JS_PREVIEW, CANON, sha  # noqa: E402

PROFILE = "Test_3_0"
COPY = "env0345_disposable"
OUTDIR = ROOT / "analysis/graphics_optimizer/census_environmental_actors_0345"
CAVE = "usage:cave_block:bank0x3C"
ROCK = "object:env.rock_block_0179.marker48"
PRESS = "object:env.ceiling_press_0236"
SLIDE = "object:env.sliding_hazard_0546"
PULSE = "object:env.pulsing_column_05e9"
BRICK = "object:env.brick_column_0dab"
CAP = "object:env.spike_plate_0235.r1s2.cap"
BODY = "object:env.spike_plate_0235.r1s2.body"
SPEARS = "hazard.r3.0266"
NEWKEYS = (ROCK, PRESS, SLIDE, PULSE, BRICK)
STABLE = {CAVE: "env.cave_block.r1", ROCK: "marker.0x0179.r6", PRESS: "marker.0x0236", SLIDE: "marker.0x0546",
          PULSE: "marker.0x05E9", BRICK: "marker.0x0DAB"}
# (map_key, section) -> (frames, provisional)
EXPECT = {(CAVE, "R1-S1"): (4, False), (ROCK, "R2-S2"): (4, True), (ROCK, "R4-S1"): (4, True), (ROCK, "R6-S1"): (4, True),
          (PRESS, "R1-S2"): (41, True), (PRESS, "R4-S2"): (41, True), (SLIDE, "R2-S1"): (25, True), (SLIDE, "R5-S1"): (25, True),
          (PULSE, "R2-S1"): (4, True), (PULSE, "R5-S1"): (4, True), (BRICK, "R1-S1"): (1, False)}
STATUS = "authored_pending_native_producer"
BACKDROP = (30, 30, 38)
JS_ROWS = ("JSON.stringify([...document.querySelectorAll('#list .row.sprow')].map(r=>({t:r.textContent.slice(0,220),"
           "v:[...r.querySelectorAll('select.varsel option')].map(o=>[o.value,o.textContent])})))")
# game-wide mapping through the editor's own mapSrcToTarget: every pen of the family (all frames) -> the closest
# distinct entry that ALREADY has a root colour on line L (so no root palette colour is ever written)
JS_GAMEMAP = r"""(L=>{const k=MK(U);const pens=new Map();O.usages.filter(u=>MK(u)===k).forEach(u=>u.used_colors.forEach(c=>{if(c.src_index>0&&!pens.has(c.src_index))pens.set(c.src_index,c);}));
 const used=new Set();let n=0;for(const c of [...pens.values()].sort((a,b)=>a.src_index-b.src_index)){let best=null;
  for(let pass=0;pass<2&&!best;pass++)for(let i=1;i<16;i++){if(pass===0&&used.has(i))continue;const w=POL.target_palette_lines[L][i];if(w==null)continue;const g=cramToRGB(w);if(!g)continue;
   const d=(g[0]-c.arcade_rgb8[0])**2+(g[1]-c.arcade_rgb8[1])**2+(g[2]-c.arcade_rgb8[2])**2;if(!best||d<best.d)best={i,d};}
  if(!best)return -1;used.add(best.i);SRC=c;TGT={line:L,index:best.i};mapSrcToTarget();n++;}return n})"""


def driver(args):
    import socket
    import urllib.request
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    udd = tempfile.mkdtemp(prefix="p0345_chrome_")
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
        offered = {}

        def stage(sr):
            c.js(f"window._research=false;window.srpSelect('{sr}');true")
            c.wait(f"!!ACTIVE_SCENE && ACTIVE_SCENE.startsWith('PAL-{sr}-')", 60, sr); settle(1.5)
            c.js("document.querySelector('.tabs button[data-t=objects]')&&document.querySelector('.tabs button[data-t=objects]').click();true"); settle(1.0)
            c.wait("!!document.querySelector('#list .row.sprow')", 90, "sprite rows")

        def try_stage(sr):
            if sr not in offered:
                try:
                    stage(sr); offered[sr] = True
                except Exception:  # noqa: BLE001
                    offered[sr] = False
            elif offered[sr]:
                stage(sr)
            return offered[sr]

        def research(on):
            c.js(f"window._research={'true' if on else 'false'};renderList();true"); settle(1.2)

        def rows():
            return J(JS_ROWS)

        def pick(oid, key, name):
            ok = c.js(f"""(()=>{{const rows=[...document.querySelectorAll('#list .row.sprow')];
              for(const r of rows){{const vs=r.querySelector('select.varsel');
                if(vs&&[...vs.options].some(o=>o.value==='{oid}')){{if(vs.value!=='{oid}'){{vs.value='{oid}';vs.dispatchEvent(new Event('change'));}}else r.click();return true;}}}}
              const r=rows.find(r=>r.textContent.includes({json.dumps(name)}));if(r){{r.click();return true}}return false}})()""")
            settle(1.2)
            c.wait(f"U && U.object_id==='{oid}' && MK(U)==='{key}' && !!document.querySelector('#previews img.pimg')", 60, "family " + oid)
            settle(1.0)
            return ok

        def scope(id_):
            c.js(f"document.querySelector('#uscope button[data-uscope={id_}]').click();true"); settle(0.8)

        def local_ok():
            return c.js("!!document.querySelector('#uscope button[data-uscope=local]') && !document.querySelector('#uscope button[data-uscope=local]').disabled")

        def imgs_loaded():
            c.wait("[...document.querySelectorAll('#previews img.pimg')].length>=2 && [...document.querySelectorAll('#previews img.pimg')].every(i=>i.complete&&i.naturalWidth>0)", 60, "previews")
            return J("JSON.stringify([...document.querySelectorAll('#previews img.pimg')].map(i=>({src:i.src.slice(i.src.indexOf('/api')),w:i.naturalWidth,h:i.naturalHeight})))")

        def frames_n():
            return c.js("document.querySelectorAll('.framebrowser select.fbsel option').length")

        def frame(label_part):
            n = c.js(f"""(()=>{{const s=document.querySelector('.framebrowser select.fbsel');if(!s)return -1;
              const i=[...s.options].findIndex(o=>o.textContent.includes({json.dumps(label_part)}));if(i<0)return -2;s.value=String(i);s.dispatchEvent(new Event('change'));return i}})()""")
            settle(1.2)
            return n

        def banner():
            return c.js("(document.querySelector('#previews .envapp')||{}).textContent||''")

        def compstat():
            return J("JSON.stringify([...document.querySelectorAll('#previews .compstat .comp')].map(s=>[s.dataset.key,s.classList.contains('mapped'),s.textContent]))")

        def local_closest(lines, key):
            tried = []
            for ln in lines:
                c.js("window._alerts=[];true")
                c.js(f"document.querySelector('#uscope button[data-act=uclosest][data-line=\"{ln}\"]').click();true"); settle(1.5)
                tried.append([ln, c.js("(window._alerts||[]).slice(-1)[0]||null")])
                m = (J(JS_LOCAL()) or {}).get(key) or {}
                if m.get("line") == ln:
                    break
            c.js("window._alerts=[];true")
            return ((J(JS_LOCAL()) or {}).get(key) or {}), tried

        def JS_LOCAL():
            return "JSON.stringify(((POL.context_policies||{})[ACTIVE_SCENE]||{}).usage_palette_mappings||null)"

        def game_map(line):
            scope("game")
            n = c.js(f"{JS_GAMEMAP}({line})"); settle(1.2)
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
        check("editor is v0.18.0 or later", c.js("document.querySelector('#appver').textContent") in ("v0.18.0", "v0.19.0", "v0.19.1", "v0.19.2", "v0.19.3", "v0.20.0", "v0.21.0", "v0.22.0"))
        snap0 = J("JSON.stringify({root:POL.usage_palette_mappings,lines:POL.target_palette_lines,ctx:POL.context_policies||{},prog:POL.progressive})")

        # ---------------------------------------------------------------- inventory + identities + appearance
        inv = J("JSON.stringify(O.usages.filter(u=>u.env0345&&['rock_block_0179','ceiling_press_0236','sliding_hazard_0546','pulsing_column_05e9','brick_column_0dab'].includes(u.env0345.family)).map(u=>({id:u.usage_id,k:MK(u),o:u.object_id,sr:u.subround,view:u.view,"
                "sid:(u.appearance_authority||{}).stable_id,st:(u.appearance_authority||{}).appearance_status,lab:(u.appearance_authority||{}).appearance_label,"
                "prov:(u.appearance_authority||{}).provisional_placement,mst:(u.appearance_authority||{}).manifest_appearance_status,"
                "frame:u.env0345.census_frame,flab:u.frame_label,uc:u.used_colors.map(x=>[x.src_index,x.arcade_rgb8,x.palette]),"
                "comps:(u.env_components||[]).map(x=>x.key)})))")
        got = {}
        for u in inv:
            got.setdefault((u["k"], u["sr"]), []).append(u)
        facts["inventory"] = {"%s@%s" % k: len(v) for k, v in got.items()}
        facts["inv"] = inv
        check("inventory: every census section of the five families present with its recovered frames (157 usages); every usage id unique",
              {k: len(v) for k, v in got.items()} == {k: v[0] for k, v in EXPECT.items()}
              and c.js("new Set(O.usages.map(u=>u.usage_id)).size===O.usages.length"), facts["inventory"])
        claim = J("JSON.stringify(O.usages.filter(u=>%s.includes(MK(u))&&!u.env0345).map(u=>[u.usage_id,MK(u),u.object_id]))" % json.dumps(list(NEWKEYS)))
        cave_existing = J(f"JSON.stringify(O.usages.filter(u=>MK(u)==='{CAVE}').map(u=>[u.usage_id,u.object_id,!!u.env0345]))")
        check("no duplicate identities: each key resolves to its EXISTING manifest identity; the R1-S1 rock-block frames join the existing cave-block family (same object + key, its original frame kept); no other usage claims the new keys",
              all(u["sid"] == STABLE[u["k"]] for u in inv) and not claim
              and all(o == "object:hazard.cave_block" for _, o, _e in cave_existing) and sum(1 for x in cave_existing if not x[2]) == 1,
              {"claim": claim, "cave": cave_existing[:3], "stable": sorted({(u["k"], u["sid"]) for u in inv})})
        bad_app = [(u["k"], u["sr"], u["st"], u["view"]) for u in inv
                   if (EXPECT[(u["k"], u["sr"])][1] and not (u["st"] == "UNRESOLVED" and u["prov"] and u["view"] == "research" and "PROVISIONAL" in (u["lab"] or "")))
                   or (not EXPECT[(u["k"], u["sr"])][1] and not (u["st"] == "CONDITIONAL_PROVEN" and not u["prov"] and u["view"] == "authoring"))]
        facts["manifest_status"] = sorted({(u["k"], u["sr"], u["mst"]) for u in inv})
        check("appearance: source-qualified placements (rock block R1-S1 rec 1, brick column R1-S1 rec 15) CONDITIONAL in their stage; every other placement UNRESOLVED + PROVISIONAL label, All sprites only — none promoted",
              not bad_app, bad_app[:6])

        # ---------------------------------------------------------------- R1-S1: rock block (existing family) + brick column
        stage("R1-S1"); offered["R1-S1"] = True
        rr = rows()
        check("R1-S1 This stage: the existing cave-block row carries the census rock-block frames, the brick column is listed; provisional families are not",
              any("Brick column overlay · $0DAB" in r["t"] for r in rr)
              and not any(("ceiling press" in r["t"].lower() or "Sliding four-piece" in r["t"] or "Pulsing contact" in r["t"] or "marker $48 materialization" in r["t"]) for r in rr),
              [r["t"][:70] for r in rr if "$0DAB" in r["t"] or "ave" in r["t"]][:4])
        pick("object:hazard.cave_block", CAVE, "cave-entrance block")
        c.js("[...document.querySelectorAll('.framebrowser .fbcat button')].find(b=>/^Frames/.test(b.textContent)).click();true"); settle(1.5)
        c.wait(f"U && U.env0345 && MK(U)==='{CAVE}'", 30, "census rock frame")
        n_rock = frames_n(); p0 = imgs_loaded(); frame("breakup step 2"); p1 = imgs_loaded(); pv = J(JS_PREVIEW)
        root_cave = J(f"JSON.stringify((POL.usage_palette_mappings||{{}})['{CAVE}']||null)")
        shot("01_r1s1_rock_block_existing_family")
        check("rock block: 4 census frames (seed + breakup 1-3) inside the existing family; arcade + Genesis previews render and follow the frame; the Genesis preview applies the EXISTING game mapping (key unchanged)",
              n_rock == 4 and p1[0]["src"] != p0[0]["src"] and pv and pv["match"] and pv["key"] == CAVE
              and (root_cave is None or pv["line"] == root_cave.get("line")) and "existing family" in banner(),
              {"frames": n_rock, "label": c.js("U.frame_label"), "game_line": (root_cave or {}).get("line")})
        pick(BRICK + "@R1-S1", BRICK, "Brick column overlay")
        pb = imgs_loaded()
        lo = local_ok()
        n = game_map(1)
        gm = J(f"JSON.stringify((POL.usage_palette_mappings||{{}})['{BRICK}']||null)") or {}
        pv = J(JS_PREVIEW)
        shot("02_r1s1_brick_column_mapped_game")
        check("brick column: 13-piece composite renders; R1-S1 authors on the shared Round-1 context (stage-only scope unavailable) so the family is mapped game-wide on Line 1 with existing colours; Genesis preview == mapping",
              all(i["w"] > 0 for i in pb) and c.js("U.n_pieces") == 13 and not lo and n > 0 and gm.get("line") == 1 and pv and pv["match"],
              {"pens": n, "line": gm.get("line"), "pieces": c.js("U.n_pieces")})

        # ---------------------------------------------------------------- R1-S2: ceiling press (provisional) + plate composite
        stage("R1-S2"); offered["R1-S2"] = True
        rr = rows()
        absent_here = not any("Telescoping ceiling press" in r["t"] for r in rr)
        research(True)
        rr2 = rows()
        prow = [r for r in rr2 if "Telescoping ceiling press · $0236" in r["t"]]
        check("ceiling press: NOT in the R1-S2 authoring list (placement provisional); in All sprites it is one row labelled PROVISIONAL whose variants are its census stages R1-S2 / R4-S2, each marked provisional",
              absent_here and len(prow) == 1 and "PROVISIONAL" in prow[0]["t"]
              and {v[0] for v in prow[0]["v"]} == {PRESS + "@R1-S2", PRESS + "@R4-S2"} and all("provisional" in v[1] for v in prow[0]["v"]),
              [(r["t"][:100], r["v"]) for r in prow])
        pick(PRESS + "@R1-S2", PRESS, "Telescoping ceiling press")
        n_press = frames_n(); q0 = imgs_loaded(); frame("extend step 20 "); q1 = imgs_loaded()
        bn = banner()
        shot("03_press_provisional_all_sprites")
        check("ceiling press: 41 states (seed + extend 1-40 = retract 80-41); selecting extend 20 changes both previews; the preview states the PROVISIONAL R1-S2 placement",
              n_press == 41 and "extend step 20 " in c.js("U.frame_label") and q1[0]["src"] != q0[0]["src"] and q1[1]["src"] != q0[1]["src"]
              and "PROVISIONAL" in bn and "R1-S2" in bn, {"label": c.js("U.frame_label"), "banner": bn[:160]})
        scope("local")
        pm, tried = local_closest((1, 0, 3), PRESS)
        pv = J(JS_PREVIEW)
        shot("04_press_mapped_r1s2_only")
        check("ceiling press authorable from All sprites: R1-S2-only closest-existing mapping (%s); Genesis preview == mapping" % STATUS,
              pm.get("status") == STATUS and pm.get("line") in (0, 1, 3) and pv and pv["match"] and pv["key"] == PRESS, {"line": pm.get("line"), "tried": tried})
        # full Genesis composite: plate cap + body together
        research(False)
        pick(CAP, CAP, "Suspended spike plate · $0235"); scope("local")
        cs0 = compstat()
        cm, _ = local_closest((0, 1, 3), CAP)
        pick(BODY, BODY, "Suspended spike plate · $0235"); scope("local")
        imgs_loaded(); cs1 = compstat()
        url_b1 = J("JSON.stringify([...document.querySelectorAll('#previews img.pimg')].map(i=>i.src.slice(i.src.indexOf('/api'))))")[1]
        bm, tried_b = local_closest((0, 1, 3), BODY)
        pick(CAP, CAP, "Suspended spike plate · $0235"); scope("local"); frame("extend step 20 ")
        imgs_loaded(); cs2 = compstat()
        url_c2 = J("JSON.stringify([...document.querySelectorAll('#previews img.pimg')].map(i=>i.src.slice(i.src.indexOf('/api'))))")[1]
        shot("05_plate_full_genesis_composite")
        facts["composite_url"] = url_c2
        tq = parse_qs(urlparse(url_c2).query)
        check("full Genesis composite: before mapping both plate components are named NOT MAPPED; with only the cap mapped the body view sends the cap mapping and names the body unmapped; with both mapped the cap view applies the body mapping too",
              all(not m for _, m, _t in cs0) and len(cs0) == 2
              and dict((k, m) for k, m, _t in cs1) == {CAP: True, BODY: False} and "targets=" in url_b1
              and dict((k, m) for k, m, _t in cs2) == {CAP: True, BODY: True} and BODY in json.loads(tq["targets"][0])
              and cm.get("line") is not None and bm.get("line") is not None,
              {"before": cs0, "cap_only": cs1, "both": cs2, "body_tried": tried_b})

        # ---------------------------------------------------------------- R2-S1: sliding hazard + pulsing column (provisional)
        sr2 = "R2-S1" if try_stage("R2-S1") else ("R5-S1" if try_stage("R5-S1") else None)
        facts["r2_stage"] = sr2
        if sr2:
            rr = rows()
            absent_here = not any(("Sliding four-piece" in r["t"] or "Pulsing contact" in r["t"]) for r in rr)
            research(True)
            pick(SLIDE + "@" + sr2, SLIDE, "Sliding four-piece hazard")
            n_sl = frames_n(); s0 = imgs_loaded(); frame("advance step 12 "); s1 = imgs_loaded()
            shot("06_sliding_hazard")
            if local_ok():
                scope("local"); sm, _ = local_closest((1, 0, 3), SLIDE); sm_scope = "stage"
            else:
                game_map(1); sm = J(f"JSON.stringify((POL.usage_palette_mappings||{{}})['{SLIDE}']||null)") or {}; sm_scope = "game"
            pv = J(JS_PREVIEW)
            check("sliding hazard ($0546): absent from the %s authoring list, available in All sprites; 25 states (seed + advance 1-24 = return 48-25) render and follow the selection; mapped (%s scope), Genesis preview == mapping" % (sr2, sm_scope),
                  absent_here and n_sl == 25 and s1[0]["src"] != s0[0]["src"] and sm.get("line") is not None and pv and pv["match"],
                  {"frames": n_sl, "scope": sm_scope, "line": sm.get("line")})
            pick(PULSE + "@" + sr2, PULSE, "Pulsing contact column")
            n_pu = frames_n(); imgs_loaded(); frame("pose 2"); imgs_loaded()
            n = game_map(0)
            gm = J(f"JSON.stringify((POL.usage_palette_mappings||{{}})['{PULSE}']||null)") or {}
            pv = J(JS_PREVIEW)
            shot("07_pulsing_column_mapped_game")
            check("pulsing column ($05E9): 4 live poses; mapped game-wide on Line 0 (existing colours only); Genesis preview == mapping",
                  n_pu == 4 and "pose 2" in c.js("U.frame_label") and n > 0 and gm.get("line") == 0 and pv and pv["match"],
                  {"frames": n_pu, "pens": n})
        else:
            check("an R2-S1 or R5-S1 stage is offered for the sliding hazard / pulsing column", False, offered)

        # ---------------------------------------------------------------- rock block marker-$48 variants (provisional)
        research(True)
        pick(ROCK + "@R2-S2", ROCK, "marker $48 materialization")
        rrow = [r for r in rows() if "marker $48 materialization" in r["t"]]
        n_rk = frames_n(); imgs_loaded()
        n = game_map(1)
        gm = J(f"JSON.stringify((POL.usage_palette_mappings||{{}})['{ROCK}']||null)") or {}
        pv = J(JS_PREVIEW)
        shot("08_rock_block_marker48_variants")
        check("rock block marker-$48 materialization (marker.0x0179.r6): one All-sprites row with provisional R2-S2 / R4-S1 / R6-S1 variants; 4 frames; mapped game-wide (Line 1); Genesis preview == mapping",
              len(rrow) == 1 and {v[0] for v in rrow[0]["v"]} == {ROCK + "@R2-S2", ROCK + "@R4-S1", ROCK + "@R6-S1"}
              and n_rk == 4 and n > 0 and gm.get("line") == 1 and pv and pv["match"], {"variants": rrow[0]["v"] if rrow else None})
        research(False)

        # ---------------------------------------------------------------- pooled base-$0266 audit entity (0346: NOT the floor spears)
        c.js("window.srpSelect('R3-S1')")
        c.wait("ACTIVE_SCENE==='PAL-R3-S1-PLANEA-OUTDOOR' && WS.active() && WS.ready() && document.querySelectorAll('#list .row.sprow[data-use]').length>0", 180, "R3-S1"); settle(2)
        prog0 = c.js(f"{CANON}(POL.progressive.bindings)")
        c.wait(f"!!document.querySelector('#list .row.unmapped[data-use=\"{SPEARS}\"]')", 90, "spears row")
        c.js(f"document.querySelector('#list .row.unmapped[data-use=\"{SPEARS}\"]').click();true")
        c.wait(f"!!(WS.selected && WS.selected.split(':')[1]==='{SPEARS}' && document.querySelectorAll('#previews canvas').length===2 && WS.family && WS.family.model && WS.family.model.unmapped && document.querySelector('#maptable .famstart'))", 90, "spears panel")
        settle(1.2)
        sp = J("JSON.stringify({banks:WS.family.model.banks.map(b=>b.bank),facings:WS.family.model.facings,frames:(document.querySelector('#list .framebrowser .fbsel')||{options:[]}).options.length})")
        shot("09_pooled_0266_audit_entity_unmapped")
        chosen = []
        for bank in sp["banks"]:
            c.js(f"(()=>{{const s=document.querySelector('#maptable select.fambank');if(s&&+s.value!=={bank}){{s.value='{bank}';s.dispatchEvent(new Event('change'));}}return true}})()"); settle(0.8)
            oid = c.js("(()=>{const s=document.querySelector('#maptable .famstart');const o=[...s.options].find(o=>o.value&&!o.disabled&&o.value.startsWith('closest:'))||[...s.options].find(o=>o.value&&!o.disabled);if(!o)return null;s.value=o.value;s.dispatchEvent(new Event('change'));return o.value})()")
            chosen.append([bank, oid]); settle(0.8)
        c.js("window._famStamp=POL;document.querySelector('#maptable button[data-act=\"add\"]').click();true")
        c.wait(f"!!(POL!==window._famStamp && WS.family && WS.family.pol===POL && WS.family.model && !WS.family.model.unmapped && WS.family.use==='{SPEARS}')", 120, "spears added")
        c.wait("WS.ready() && document.querySelectorAll('#previews canvas').length===2", 60, "re-resolve"); settle(1.5)
        spb = J(f"JSON.stringify((()=>{{const B=POL.progressive.bindings;const sc=POL.progressive.scenes['PAL-R3-S1-PLANEA-OUTDOOR'];const s={{}};"
                f"Object.entries(sc.sprite_assignments).filter(([k])=>k.split(':')[1]==='{SPEARS}').forEach(([k,ps])=>ps.forEach(p=>{{const b=B[p.binding];s[b.source_bank]=(s[b.source_bank]||0)+1;}}));return s}})())")
        shot("10_pooled_0266_audit_entity_added")
        check("pooled base-$0266 R3-S1 audit entity hazard.r3.0266 (0346: not the floor spears — spears $75/$76 + unresolved $91/$92 + shared $70-$73): 70 decoded frames, three arcade banks each with its own mapping ($33/$3C/$3D); added through the existing family flow; every bank bound",
              sp["banks"] == [0x33, 0x3C, 0x3D] and sp["facings"] == 70 and all(o for _, o in chosen)
              and sorted(int(k) for k in spb) == [0x33, 0x3C, 0x3D], {"model": sp, "chosen": chosen, "bound": spb})
        prog_old = json.loads(prog0)
        prog_new = J("JSON.stringify(POL.progressive.bindings)")
        check("R3-S1: every pre-existing Test 3.0 binding is unchanged by the spears addition (only new bindings added)",
              all(prog_new.get(k) == v for k, v in prog_old.items()), len(prog_new) - len(prog_old))

        # ---------------------------------------------------------------- Undo / Redo / Save / Reload
        st1 = c.js(f"{CANON}({{root:POL.usage_palette_mappings,ctx:POL.context_policies,prog:POL.progressive}})")
        c.js("document.querySelector('#undo').click();true"); settle(1.5)
        undone = c.js(f"!Object.keys(POL.progressive.scenes['PAL-R3-S1-PLANEA-OUTDOOR'].sprite_assignments).some(k=>k.split(':')[1]==='{SPEARS}')")
        c.js("document.querySelector('#redo').click();true"); settle(1.5)
        redone = c.js(f"{CANON}({{root:POL.usage_palette_mappings,ctx:POL.context_policies,prog:POL.progressive}})") == st1
        c.js("document.querySelector('#save').click();true")
        c.wait("!DIRTY && /saved/.test(document.querySelector('#dirty').textContent)", 120, "save")
        c.js("document.querySelector('#reload').click();true"); settle(2.0)
        c.wait(f"POL && POL.profile_id==='{COPY}' && !DIRTY", 120, "reload"); settle(1.5)
        persisted = c.js(f"{CANON}({{root:POL.usage_palette_mappings,ctx:POL.context_policies,prog:POL.progressive}})") == st1
        fin = J("JSON.stringify({root:POL.usage_palette_mappings,lines:POL.target_palette_lines,ctx:POL.context_policies||{},prog:POL.progressive})")
        new_root = sorted(set(fin["root"]) - set(snap0["root"]))
        check("Undo removes the last edit (spears), Redo restores it; Save → Reload persists every mapping (game-wide, stage-only and Test 3.0)",
              undone and redone and persisted, {"undone": undone, "redone": redone, "persisted": persisted, "new_root_keys": new_root})

        # ---------------------------------------------------------------- existing decisions unchanged
        changed_root = [k for k, v in snap0["root"].items() if fin["root"].get(k) != v]
        ctx_changed = []
        for cid, cp in snap0["ctx"].items():
            f2 = fin["ctx"].get(cid) or {}
            for kk, vv in cp.items():
                if kk == "usage_palette_mappings":
                    ctx_changed += ["%s:%s" % (cid, k) for k, v in (vv or {}).items() if (f2.get(kk) or {}).get(k) != v]
                elif f2.get(kk) != vv:
                    ctx_changed.append("%s:%s" % (cid, kk))
        new_local = sorted("%s:%s" % (cid, k) for cid, cp in fin["ctx"].items() for k in ((cp or {}).get("usage_palette_mappings") or {})
                           if k not in (((snap0["ctx"].get(cid) or {}).get("usage_palette_mappings")) or {}))
        check("existing decisions unchanged: every pre-existing game mapping, root palette line, stage context entry (R1/R2/R3 …) and Test 3.0 binding is byte-identical; only the new census keys / spears bindings were added",
              not changed_root and fin["lines"] == snap0["lines"] and not ctx_changed
              and set(new_root) <= set(NEWKEYS) and all(k.split(":", 1)[1] in (PRESS, CAP, BODY, SLIDE) for k in new_local)
              and all(fin["prog"]["bindings"].get(k) == v for k, v in snap0["prog"]["bindings"].items()),
              {"changed_root": changed_root, "ctx_changed": ctx_changed[:6], "new_root": new_root, "new_local": new_local})

        # ---------------------------------------------------------------- not promoted
        bad = {}
        for sr, names in (("R2-S2", ["marker $48 materialization"]), ("R4-S1", ["marker $48 materialization"]), ("R6-S1", ["marker $48 materialization"]),
                          ("R4-S2", ["Telescoping ceiling press"]), ("R5-S1", ["Sliding four-piece", "Pulsing contact"]), ("R3-S2", ["Telescoping", "Sliding four", "Pulsing", "marker $48", "Brick column"])):
            if not try_stage(sr):
                continue
            hit = [r["t"][:60] for r in rows() if any(n in r["t"] for n in names)]
            if hit:
                bad[sr] = hit
        facts["stages_offered"] = offered
        check("no provisional placement promoted: the families are absent from the authoring list of every offered stage where their placement is provisional (or not in the census)",
              not bad, {"hits": bad, "offered": offered})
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
    import urllib.request
    from PIL import Image
    import r1s2_environmental_actors as R
    out = []
    d = R.census()
    inv = facts.get("inv") or []

    def census_pal(frame):
        v = d["variants"][frame]
        g = d["graphics"][v["graphics"]]
        comps = json.loads(g["components"]) if isinstance(g["components"], str) else g["components"]
        return [(cp, d["palettes"][ph]) for cp, ph in zip(comps, v["component_palettes"])]

    bad = []
    for u in inv:
        pal = {}
        for cp, p in census_pal(u["frame"]):
            for pen in cp["opaque_pens"]:
                pal[pen] = (p["rgb"][pen], "0x%02X" % p["bank"])
        if {x[0]: (x[1], x[2]) for x in u["uc"]} != pal:
            bad.append(u["id"])
    out.append({"check": "offline: every usage's source colours == the census palette at each opaque pen (%d usages)" % len(inv),
                "pass": bool(inv) and not bad, "detail": bad[:5]})

    def colours(url):
        png = urllib.request.urlopen(f"http://127.0.0.1:{port}{url}", timeout=60).read()
        im = Image.open(io.BytesIO(png)).convert("RGBA")
        px = [p[:3] for p in im.getdata() if p[3] == 255]
        return png, px

    rbad, first = [], {}
    for u in inv:
        first.setdefault((u["k"], u["sr"]), u)
    for u in first.values():
        _, px = colours("/api/render?usage=" + urllib.request.quote(u["id"]))
        allowed = {tuple(p["rgb"][pen]) for cp, p in census_pal(u["frame"]) for pen in cp["opaque_pens"]}
        cols = set(px)
        bg = BACKDROP                                   # render_composite's fixed backdrop (not the most frequent colour:
        extra = cols - allowed - {bg}                   # a block/column composite can fill most of the image)
        if not cols or extra or not (allowed & cols):
            rbad.append((u["id"], len(extra)))
    out.append({"check": "offline: the assembled arcade composite of every family section paints only census colours (%d sections)" % len(first),
                "pass": not rbad, "detail": rbad})
    url = facts.get("composite_url")
    if url:
        q = parse_qs(urlparse(url).query)
        tgt = json.loads(q["target"][0]); others = json.loads(q["targets"][0])
        base = url.split("&targets=")[0]
        png_a, px_a = colours(url)
        png_b, _ = colours(base)
        allowed = {tuple(c) for c in tgt} | {tuple(c) for p in others.values() for c in p}
        cols = set(px_a)
        bg = max(cols, key=px_a.count) if cols else None
        out.append({"check": "offline: full Genesis composite — the cap view paints the body with ITS mapping (image differs from the cap-only render; every colour comes from the cap or body mapping)",
                    "pass": png_a != png_b and not (cols - allowed - {bg}), "detail": len(cols - allowed - {bg})})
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
    prod = json.loads((ROOT / "analysis/graphics_optimizer/editor_policy/Test_3_0.json").read_text())
    census_only = json.loads(json.dumps(pr.strip_decoration(prof)))
    census_only["progressive"] = prod["progressive"]          # isolate the census-key mappings from the spears bindings
    gen = {}
    for name, src in (("production", (ROOT / "analysis/graphics_optimizer/editor_policy/Test_3_0.json").read_bytes()),
                      ("census_keys", pr.canonical_bytes(census_only)), ("with_spears", pr.canonical_bytes(pr.strip_decoration(prof)))):
        dd = work / ("gen_" + name); dd.mkdir()
        (dd / "profile.json").write_bytes(src)
        r = subprocess.run([sys.executable, str(HERE / "gen_reindexed_pc090oj.py"), "--profile", str(dd / "profile.json"),
                            "--out", str(dd / "ed.bin"), "--manifest", str(dd / "man.json"), "--variants-inc", str(dd / "v.inc"),
                            "--variants-index", str(dd / "vi.json")], cwd=str(ROOT), capture_output=True, text=True, timeout=300)
        inc = [l for l in (dd / "v.inc").read_text().splitlines() if "profile_sha256=" not in l] if r.returncode == 0 else None
        gen[name] = {"rc": r.returncode, "region": sha(dd / "ed.bin") if r.returncode == 0 else None, "inc": inc, "err": r.stderr[-300:]}
    a, b, s2 = gen["production"], gen["census_keys"], gen["with_spears"]
    out.append({"check": "offline producer: production sprite generator output byte-identical with every census-key mapping authored (NOT consumed by a native producer)",
                "pass": a["rc"] == 0 and b["rc"] == 0 and a["region"] == b["region"] and a["inc"] == b["inc"], "detail": b["err"]})
    facts["spears_consumed_by_r3s1_producer"] = {"rc": s2["rc"], "output_changed": s2["region"] != a["region"] or s2["inc"] != a["inc"]}
    out.append({"check": "offline producer: the profile with the spears added still generates (the existing R3-S1 Test 3.0 producer consumes its bindings)",
                "pass": s2["rc"] == 0, "detail": facts["spears_consumed_by_r3s1_producer"]})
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
    work = Path(tempfile.mkdtemp(prefix="p0345_ui_")); policy = work / "editor_policy"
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
    data.update({"tool": "verify_census_environmental_actors_0345.py", "promt": "PROMT-ID-0345", "profile": PROFILE,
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
