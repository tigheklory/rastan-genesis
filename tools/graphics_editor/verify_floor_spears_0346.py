#!/usr/bin/env python3
"""PROMT-ID-0346 focused verification: the floor spears (marker $46, base $0266) in the Palette Composer v0.19.0.

0345 wrongly took the pooled R3-S1 audit entity hazard.r3.0266 for the floor spears; its default frame is the
unpositioned $75 seed (the incoherent 16x18 composite).  This verifier checks the separate, corrected family
object:env.floor_spears_0266 (adapter r1s2_environmental_actors._floor_spear_family) — VISUALLY first:

  * every R3-S1 movement state is rendered by the editor and compared pixel-for-pixel with an INDEPENDENT
    offline assembly of Cody's census components (ROM cap order + SAT priority), and a side-by-side sheet
    census-as-recorded | editor is written for human inspection;
  * representative movement states are screenshotted in the real editor (arcade + Genesis previews);
  * bank selection ($3C tips/shafts, $3D cap), manual mapping of both components, the full Genesis composite,
    Undo/Redo/Save/Reload, provisional R3-S2 variants, the preserved audit entity, existing decisions and
    production profiles byte-identical.

Disposable copy of editor_policy/ + branched copy of Test 3.0, headless Windows Chrome (0341-0345 harness).

    python3 tools/graphics_editor/verify_floor_spears_0346.py
        -> analysis/graphics_optimizer/floor_spear_inventory_0346/*.png + results.json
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
from verify_census_environmental_actors_0345 import JS_GAMEMAP, JS_ROWS, BACKDROP  # noqa: E402

PROFILE = "Test_3_0"
COPY = "spears0346_disposable"
OUTDIR = ROOT / "analysis/graphics_optimizer/floor_spear_inventory_0346"
KEY = "object:env.floor_spears_0266"
K3C, K3D = KEY + ".bank0x3C", KEY + ".bank0x3D"
AUDIT = "hazard.r3.0266"
STABLE = "marker.0x0266"
VARIANTS = {K3C + "@R3-S1", K3D + "@R3-S1", K3C + "@R3-S2.rec62", K3D + "@R3-S2.rec62",
            K3C + "@R3-S2.rec63-64", K3D + "@R3-S2.rec63-64"}
SHOTS = (("movement 01/32", "02"), ("movement 08/32", "03"), ("movement 16/32", "04"), ("movement 24/32", "05"),
         ("movement 32/32", "06"))


def driver(args):
    import socket
    import urllib.request
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    udd = tempfile.mkdtemp(prefix="p0346_chrome_")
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

        def rows():
            return J(JS_ROWS)

        def research(on):
            c.js(f"window._research={'true' if on else 'false'};renderList();true"); settle(1.2)

        def pick(oid, key):
            c.js(f"""(()=>{{for(const r of document.querySelectorAll('#list .row.sprow')){{const vs=r.querySelector('select.varsel');
                if(vs&&[...vs.options].some(o=>o.value==='{oid}')){{if(vs.value!=='{oid}'){{vs.value='{oid}';vs.dispatchEvent(new Event('change'));}}else r.click();return true;}}}}
              const r=[...document.querySelectorAll('#list .row.sprow')].find(r=>r.textContent.includes('Floor spears'));if(r){{r.click();return true}}return false}})()""")
            settle(1.2)
            c.wait(f"U && U.object_id==='{oid}' && MK(U)==='{key}' && !!document.querySelector('#previews img.pimg')", 60, "variant " + oid)
            settle(1.0)

        def imgs():
            c.wait("[...document.querySelectorAll('#previews img.pimg')].length>=2 && [...document.querySelectorAll('#previews img.pimg')].every(i=>i.complete&&i.naturalWidth>0)", 60, "previews")
            return J("JSON.stringify([...document.querySelectorAll('#previews img.pimg')].map(i=>({src:i.src.slice(i.src.indexOf('/api')),w:i.naturalWidth,h:i.naturalHeight})))")

        def frames_n():
            return c.js("document.querySelectorAll('.framebrowser select.fbsel option').length")

        def frame(label_part):
            n = c.js(f"""(()=>{{const s=document.querySelector('.framebrowser select.fbsel');if(!s)return -1;
              const i=[...s.options].findIndex(o=>o.textContent.includes({json.dumps(label_part)}));if(i<0)return -2;s.value=String(i);s.dispatchEvent(new Event('change'));return i}})()""")
            settle(1.2)
            return n

        def compstat():
            return J("JSON.stringify([...document.querySelectorAll('#previews .compstat .comp')].map(s=>[s.dataset.key,s.classList.contains('mapped'),s.textContent]))")

        def banner():
            return c.js("(document.querySelector('#previews .envapp')||{}).textContent||''")

        def map_component(key, lines):
            """Manual game-wide mapping: the R3-S1 variant is authored from All sprites in another stage, so never
            that stage's local context (closest EXISTING colour on the line, no root colour written)."""
            c.js("document.querySelector('#uscope button[data-uscope=game]')&&document.querySelector('#uscope button[data-uscope=game]').click();true"); settle(0.8)
            for ln in lines:
                n = c.js(f"{JS_GAMEMAP}({ln})"); settle(1.2)
                m = J(f"JSON.stringify((POL.usage_palette_mappings||{{}})['{key}']||null)") or {}
                if n and n > 0 and m.get("line") == ln:
                    return "game", m, [ln]
            return "game", {}, list(lines)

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
        check("editor is v0.19.0 or later", c.js("document.querySelector('#appver').textContent") in ("v0.19.0", "v0.19.1", "v0.19.2", "v0.19.3", "v0.20.0", "v0.21.0", "v0.22.0"))
        snap0 = J("JSON.stringify({root:POL.usage_palette_mappings,lines:POL.target_palette_lines,ctx:POL.context_policies||{},prog:POL.progressive})")

        # ------------------------------------------------------------------ inventory / identity / appearance
        inv = J("JSON.stringify(O.usages.filter(u=>u.env0345&&u.env0345.family==='floor_spears_0266').map(u=>({id:u.usage_id,k:MK(u),o:u.object_id,"
                "sr:u.subround,view:u.view,sid:(u.appearance_authority||{}).stable_id,st:(u.appearance_authority||{}).appearance_status,"
                "prov:(u.appearance_authority||{}).provisional_placement,lab:(u.appearance_authority||{}).appearance_label,"
                "flab:u.frame_label,frame:u.env0345.census_frame,var:u.env0345.variant,"
                "uc:u.used_colors.map(x=>[x.src_index,x.arcade_rgb8,x.palette]),pcs:u.pieces.map(p=>[p.code,p.x,p.y,p.bank,p.rec,p.comp_key])})))")
        facts["inv"] = inv
        by_var = {}
        for u in inv:
            by_var.setdefault(u["o"], []).append(u)
        others = J(f"JSON.stringify(O.usages.filter(u=>!(u.env0345&&u.env0345.family==='floor_spears_0266')&&(u.appearance_authority||{{}}).stable_id==='{STABLE}').map(u=>u.usage_id))")
        check("inventory: one family, six variants (R3-S1, R3-S2 records 62, R3-S2 records 63-64 x palette components bank $3C / $3D), 33 frames each (32 movement rows + seed), 198 usages; every usage resolves to the EXISTING manifest identity marker.0x0266 and no other Composer usage claims it",
              set(by_var) == VARIANTS and all(len(v) == 33 for v in by_var.values()) and len(inv) == 198
              and all(u["sid"] == STABLE for u in inv) and not others
              and c.js("new Set(O.usages.map(u=>u.usage_id)).size===O.usages.length"),
              {"variants": {k: len(v) for k, v in by_var.items()}, "others": others[:4]})
        bad = [(u["o"], u["st"], u["view"]) for u in inv
               if (u["sr"] == "R3-S1" and not (u["st"] == "CONDITIONAL_PROVEN" and not u["prov"] and u["view"] == "authoring"))
               or (u["sr"] == "R3-S2" and not (u["st"] == "UNRESOLVED" and u["prov"] and u["view"] == "research" and "PROVISIONAL" in (u["lab"] or "")))]
        check("appearance: R3-S1 source-qualified (CONDITIONAL, record 54 marker cells, constructor $04B0E0 -> A5+$0448); R3-S2 placements UNRESOLVED + PROVISIONAL label, All sprites only",
              not bad, bad[:4])
        bank_ok = all(all(x[2] == ("0x3C" if u["k"] == K3C else "0x3D") for x in u["uc"]) for u in inv)
        rec_ok = all([p[4] for p in u["pcs"]] == list(range(len(u["pcs"]))) for u in inv)
        check("palette-bank selection: the $3C variant owns only bank-$3C pens (tips + shafts), the $3D variant only bank-$3D pens (floor cap); every piece carries its SAT index (first entry = highest priority)",
              bank_ok and rec_ok, {"bank_ok": bank_ok, "rec_ok": rec_ok})

        # ------------------------------------------------------------------ R3-S1 (Test 3.0 workspace): listed + previewed
        c.js("window._research=false;window.srpSelect('R3-S1')")
        c.wait("ACTIVE_SCENE==='PAL-R3-S1-PLANEA-OUTDOOR' && WS.active() && WS.ready() && document.querySelectorAll('#list .row.sprow').length>0", 180, "R3-S1"); settle(2)
        rr = rows()
        srow = [r for r in rr if "Floor spears · marker $46" in r["t"]]
        audit_row = c.js(f"(document.querySelector('#list .row.unmapped[data-use=\"{AUDIT}\"]')||{{}}).textContent||null")
        vl = [v[1] for v in srow[0]["v"]] if srow else []
        ws = {}
        for i, lab in enumerate(vl):
            c.js(f"""(()=>{{const r=[...document.querySelectorAll('#list .row.sprow')].find(r=>r.textContent.includes('Floor spears · marker $46'));
               const vs=r.querySelector('select.varsel');vs.value='{i}';vs.dispatchEvent(new Event('change'));return true}})()"""); settle(1.5)
            c.wait("!!document.querySelector('#previews img.pimg') && document.querySelector('#previews img.pimg').complete && document.querySelector('#previews img.pimg').naturalWidth>0", 60, "inventory preview")
            ws[lab] = J("JSON.stringify({src:document.querySelector('#previews img.pimg').src.slice(document.querySelector('#previews img.pimg').src.indexOf('/api')),"
                        "h:document.querySelector('#previews img.pimg').naturalHeight,note:(document.querySelector('#previews .envapp')||{}).textContent||''})")
            if i == 0:
                shot("01_r3s1_workspace_floor_spears_listed")
        check("R3-S1 (Test 3.0 workspace): one 'Floor spears · marker $46 · $0266' row whose variants name the two palette components; each previews the assembled movement-01 composite with its source-qualified placement and the authoring route; the pooled audit entity hazard.r3.0266 stays a separate, unchanged row not named floor spears",
              len(srow) == 1 and len(vl) == 2 and any("spear tips + shafts · bank $3C" in v for v in vl) and any("floor cap · bank $3D" in v for v in vl)
              and all(w["h"] > 18 and "source-qualified" in w["note"] and "All sprites" in w["note"] and "movement 01/32" in w["note"] for w in ws.values())
              and bool(audit_row) and "spear" not in audit_row.lower(),
              {"row": [r["t"][:90] for r in srow], "variants": vl, "previews": ws, "audit_row": (audit_row or "")[:80]})

        # ------------------------------------------------------------------ frames + mapping through All sprites (classic stage)
        host = None
        for sr in ("R3-S2", "R2-S2", "R1-S2"):
            try:
                c.js(f"window._research=false;window.srpSelect('{sr}');true")
                c.wait(f"!!ACTIVE_SCENE && ACTIVE_SCENE.startsWith('PAL-{sr}-') && !WS.active()", 60, sr); settle(1.5)
                c.js("document.querySelector('.tabs button[data-t=objects]')&&document.querySelector('.tabs button[data-t=objects]').click();true"); settle(1.0)
                c.wait("!!document.querySelector('#list .row.sprow')", 90, "rows"); host = sr; break
            except Exception:  # noqa: BLE001
                continue
        facts["authoring_host_stage"] = host
        r3s2_hits = [r["t"][:60] for r in rows() if "Floor spears" in r["t"]] if host == "R3-S2" else None
        research(True)
        pick(K3C + "@R3-S1", K3C)
        n = frames_n()
        first = c.js("U.frame_label")
        srcs = {}
        for lab, num in SHOTS:
            frame(lab)
            p = imgs()
            srcs[lab] = [p[0]["src"], p[1]["src"], p[0]["h"], c.js("U.frame_label")]
            shot(f"{num}_r3s1_{lab.split('/')[0].replace(' ', '_')}")
        frame("seed")
        seed_lab = c.js("U.frame_label"); imgs()
        shot("07_r3s1_seed_labelled_not_a_pose")
        heights = [srcs[l][2] for l, _ in SHOTS]
        check("R3-S1 spears: 33 frames, the default is movement 01 (not the seed); movement 01/08/16/24/32 each render arcade + Genesis previews that change with the state and grow as the spears rise; the seed is last and labelled NOT a displayed pose",
              n == 33 and first.startswith("movement 01/32") and len({v[0] for v in srcs.values()}) == len(SHOTS)
              and heights == sorted(heights) and heights[0] < heights[-1] and "NOT a displayed pose" in seed_lab,
              {"frames": n, "first": first, "heights": heights, "seed": seed_lab[:90]})
        facts["r3s1_render_urls"] = {l: v[0] for l, v in srcs.items()}

        # ------------------------------------------------------------------ manual mapping + full Genesis composite
        frame("movement 24/32"); imgs()
        cs0 = compstat()
        scope_3c, m3c, tried3c = map_component(K3C, (0, 1, 3))
        pv3c = J(JS_PREVIEW)
        pick(K3D + "@R3-S1", K3D); frame("movement 24/32"); imgs()
        cs1 = compstat()
        url_d1 = J("JSON.stringify([...document.querySelectorAll('#previews img.pimg')].map(i=>i.src.slice(i.src.indexOf('/api'))))")[1]
        shot("08_r3s1_tips_mapped_cap_unmapped")
        scope_3d, m3d, tried3d = map_component(K3D, (0, 1, 3))
        pv3d = J(JS_PREVIEW)
        pick(K3C + "@R3-S1", K3C); frame("movement 24/32"); imgs()
        cs2 = compstat()
        url_c2 = J("JSON.stringify([...document.querySelectorAll('#previews img.pimg')].map(i=>i.src.slice(i.src.indexOf('/api'))))")[1]
        shot("09_r3s1_full_genesis_composite")
        facts["composite_url"] = url_c2
        tq = parse_qs(urlparse(url_c2).query)
        check("manual mapping from All sprites (game-wide; the R3-S1 workspace authors only Test 3.0 entities): both components mapped (tips/shafts %s Line %s, cap %s Line %s); each Genesis preview == its mapping"
              % (scope_3c, m3c.get("line"), scope_3d, m3d.get("line")),
              m3c.get("line") is not None and m3d.get("line") is not None and pv3c and pv3c["match"] and pv3d and pv3d["match"],
              {"tried_3c": tried3c, "tried_3d": tried3d})
        check("full Genesis composite: before mapping both components are named NOT MAPPED; with only the tips mapped the cap view names the cap unmapped and sends the tips mapping; with both mapped the tips view also applies the cap mapping",
              len(cs0) == 2 and all(not m for _, m, _t in cs0)
              and dict((k, m) for k, m, _t in cs1) == {K3C: True, K3D: False} and "targets=" in url_d1
              and dict((k, m) for k, m, _t in cs2) == {K3C: True, K3D: True} and K3D in json.loads(tq["targets"][0]),
              {"before": cs0, "tips_only": cs1, "both": cs2})

        # ------------------------------------------------------------------ R3-S2 provisional variants
        research(True)
        rr2 = rows()
        srow2 = [r for r in rr2 if "Floor spears · marker $46" in r["t"]]
        pick(K3D + "@R3-S2.rec63-64", K3D); frame("movement 32/32"); p = imgs()
        bn = banner(); vlab = c.js(f"(()=>{{const o=[...document.querySelectorAll('select.varsel option')].find(o=>o.value==='{K3D}@R3-S2.rec63-64');return o?o.textContent:''}})()")
        shot("10_r3s2_records63_64_provisional_caps")
        check("All sprites: the six variants are offered; the R3-S2 variants are labelled PROVISIONAL with their records, and the records-63/64 variant shows the ROM-selected $0A14/$0A15 caps",
              len(srow2) == 1 and {v[0] for v in srow2[0]["v"]} == VARIANTS and "PROVISIONAL" in bn and "63/64" in vlab
              and all(pc[0] in (0x0A14, 0x0A15) for u in by_var[K3D + "@R3-S2.rec63-64"] for pc in u["pcs"] if pc[3] == 0x3D and u["flab"].startswith("movement")),
              {"variants": srow2[0]["v"] if srow2 else None, "banner": bn[:140], "vlabel": vlab})
        check("not promoted: the provisional R3-S2 spears are absent from the R3-S2 authoring list", r3s2_hits == [], {"host": host, "hits": r3s2_hits})

        # ------------------------------------------------------------------ Undo / Redo / Save / Reload
        st1 = c.js(f"{CANON}({{root:POL.usage_palette_mappings,ctx:POL.context_policies,prog:POL.progressive}})")
        c.js("document.querySelector('#undo').click();true"); settle(1.5)
        undone = c.js(f"{CANON}({{root:POL.usage_palette_mappings,ctx:POL.context_policies,prog:POL.progressive}})") != st1
        c.js("document.querySelector('#redo').click();true"); settle(1.5)
        redone = c.js(f"{CANON}({{root:POL.usage_palette_mappings,ctx:POL.context_policies,prog:POL.progressive}})") == st1
        c.js("document.querySelector('#save').click();true")
        c.wait("!DIRTY && /saved/.test(document.querySelector('#dirty').textContent)", 120, "save")
        c.js("document.querySelector('#reload').click();true"); settle(2.0)
        c.wait(f"POL && POL.profile_id==='{COPY}' && !DIRTY", 120, "reload"); settle(1.5)
        persisted = c.js(f"{CANON}({{root:POL.usage_palette_mappings,ctx:POL.context_policies,prog:POL.progressive}})") == st1
        fin = J("JSON.stringify({root:POL.usage_palette_mappings,lines:POL.target_palette_lines,ctx:POL.context_policies||{},prog:POL.progressive})")
        new_root = sorted(set(fin["root"]) - set(snap0["root"]))
        new_local = sorted("%s:%s" % (cid, k) for cid, cp in fin["ctx"].items() for k in ((cp or {}).get("usage_palette_mappings") or {})
                           if k not in (((snap0["ctx"].get(cid) or {}).get("usage_palette_mappings")) or {}))
        check("Undo reverts the last spear mapping, Redo restores it; Save -> Reload persists both spear mappings",
              undone and redone and persisted and (set(new_root) | {x.split(":", 1)[1] for x in new_local}) == {K3C, K3D},
              {"undone": undone, "redone": redone, "persisted": persisted, "new_root": new_root, "new_local": new_local})
        changed_root = [k for k, v in snap0["root"].items() if fin["root"].get(k) != v]
        ctx_changed = []
        for cid, cp in snap0["ctx"].items():
            f2 = fin["ctx"].get(cid) or {}
            for kk, vv in cp.items():
                if kk == "usage_palette_mappings":
                    ctx_changed += ["%s:%s" % (cid, k) for k, v in (vv or {}).items() if (f2.get(kk) or {}).get(k) != v]
                elif f2.get(kk) != vv:
                    ctx_changed.append("%s:%s" % (cid, kk))
        check("existing decisions unchanged: every pre-existing game mapping, palette line, stage context entry and the whole Test 3.0 progressive block (bindings + R3-S1 sprite assignments, incl. hazard.r3.0266) are identical; only the two spear keys were added",
              not changed_root and fin["lines"] == snap0["lines"] and not ctx_changed
              and c.js(f"{CANON}({json.dumps(fin['prog'])})") == c.js(f"{CANON}({json.dumps(snap0['prog'])})"),
              {"changed_root": changed_root, "ctx_changed": ctx_changed[:6]})
        facts["js_errors"] = c.js("_errs"); facts["alerts"] = c.js("window._alerts||[]")
        check("no JavaScript errors or alerts", not facts["js_errors"] and not facts["alerts"], {"errors": facts["js_errors"], "alerts": facts["alerts"]})
    except Exception as e:  # noqa: BLE001
        log.append("ERROR " + repr(e))
        try:
            c.shot(str(out / "1920x1080_99_error.png"))
            facts["js_errors"] = c.js("_errs")
        except Exception:
            pass
    finally:
        proc.terminate()
    Path(args.result).write_text(json.dumps({"checks": checks, "log": log, "facts": facts}, indent=1), encoding="utf-8")


def _census_assembly(d, frame, rom_caps, record=54):
    """INDEPENDENT offline assembly of a census frame (not the editor path): census components + census palettes,
    drawn in reverse SAT order (first entry on top). rom_caps applies the $03C89A cap rule."""
    from PIL import Image
    spr = (ROOT / "build/regions/pc090oj.bin").read_bytes()
    v = d["variants"][frame]
    g = d["graphics"][v["graphics"]]
    comps = json.loads(g["components"]) if isinstance(g["components"], str) else g["components"]
    pcs = []
    for cp, ph in zip(comps, v["component_palettes"]):
        code = cp["code"]
        if rom_caps and code in (0x0A0D, 0x0A0E):
            code = 0x0A0D + (1 if cp["x"] == -8 else 0) + (7 if record >= 0x3F else 0)
        pcs.append((code, cp["x"], cp["y"], cp["hflip"], cp["vflip"], d["palettes"][ph]["rgb"]))
    minx = min(p[1] for p in pcs); miny = min(p[2] for p in pcs)
    W = max(p[1] for p in pcs) + 16 - minx + 2; H = max(p[2] for p in pcs) + 16 - miny + 2
    im = Image.new("RGB", (W, H), BACKDROP)
    for code, x, y, fx, fy, pal in reversed(pcs):
        cell = spr[code * 128:code * 128 + 128]
        idx = [n for b in cell for n in ((b >> 4) & 15, b & 15)]
        for yy in range(16):
            for xx in range(16):
                val = idx[(15 - yy if fy else yy) * 16 + (15 - xx if fx else xx)]
                if val:
                    im.putpixel((x - minx + 1 + xx, y - miny + 1 + yy), tuple(pal[val]))
    return im


def offline(policy, work, port, facts, out):
    import urllib.request
    from PIL import Image, ImageDraw
    import r1s2_environmental_actors as R
    res = []
    d = R.census()
    inv = facts.get("inv") or []
    get = lambda url: Image.open(io.BytesIO(urllib.request.urlopen(f"http://127.0.0.1:{port}{url}", timeout=60).read())).convert("RGB")

    # 1. every R3-S1 frame: editor arcade preview == independent census assembly (ROM caps), pixel for pixel
    r3 = sorted([u for u in inv if u["o"] == R.SPEAR_KEY + ".bank0x3C@R3-S1"], key=lambda u: u["id"])
    mism, cap_diff = [], 0
    sheet = []
    for u in r3:
        ed = get("/api/render?usage=" + urllib.request.quote(u["id"]))
        ref = _census_assembly(d, u["frame"], True)
        raw = _census_assembly(d, u["frame"], False)
        if ed.tobytes() != ref.tobytes() or ed.size != ref.size:
            mism.append(u["flab"][:20])
        if u["flab"].startswith("movement"):
            cap_diff += raw.tobytes() != ref.tobytes()
        if any(u["flab"].startswith(x) for x in ("movement 01/", "movement 08/", "movement 16/", "movement 24/", "movement 32/", "seed")):
            sheet.append((u["flab"].split(" ·")[0], raw, ed))
    res.append({"check": "arcade preview == independent census assembly for all 33 R3-S1 frames, pixel for pixel (census components + census palettes + ROM cap order + SAT priority)",
                "pass": len(r3) == 33 and not mism, "detail": mism[:5]})
    res.append({"check": "the census's recorded cap order differs from the ROM ($03C8A2: X=-8 -> $0A0E) in every movement row; the editor uses the ROM order",
                "pass": cap_diff == 32, "detail": cap_diff})
    # side-by-side sheet for human inspection: census-as-recorded (top) vs editor (bottom)
    sc = 4
    W = sum(max(a.width, b.width) * sc + 16 for _, a, b in sheet) + 16
    H = max(a.height for _, a, _b in sheet) * sc + max(b.height for _, _a, b in sheet) * sc + 70
    img = Image.new("RGB", (W, H), (12, 12, 16)); dr = ImageDraw.Draw(img)
    dr.text((8, 4), "top: census assembly as recorded (caps as census)   bottom: Palette Composer v0.19.0 arcade preview (ROM cap order, SAT priority)", fill=(220, 220, 220))
    x = 16; top = max(a.height for _, a, _b in sheet) * sc
    for lab, a, b in sheet:
        A = a.resize((a.width * sc, a.height * sc), Image.NEAREST); B = b.resize((b.width * sc, b.height * sc), Image.NEAREST)
        img.paste(A, (x, 20 + top - A.height)); img.paste(B, (x, 40 + top)); dr.text((x, H - 14), lab, fill=(200, 200, 120))
        x += max(A.width, B.width) + 16
    img.save(out / "census_vs_editor_r3s1.png")
    # before: the 0345 entity's default frame (seed) as a reference crop of the census seed
    _census_assembly(d, next(u["frame"] for u in r3 if u["flab"].startswith("seed")), False).resize((18 * sc, 20 * sc), Image.NEAREST).save(out / "before_0345_default_seed_16x18.png")

    # 2. Genesis composite: the tips view paints the cap with the cap mapping
    url = facts.get("composite_url")
    if url:
        q = parse_qs(urlparse(url).query)
        tgt = json.loads(q["target"][0]); others = json.loads(q["targets"][0])
        a = get(url); b = get(url.split("&targets=")[0])
        allowed = {tuple(c) for c in tgt} | {tuple(c) for p in others.values() for c in p} | {BACKDROP}
        res.append({"check": "full Genesis composite: tips view with the cap mapping differs from the tips-only render and paints only mapped colours",
                    "pass": a.tobytes() != b.tobytes() and not (set(a.getdata()) - allowed), "detail": len(set(a.getdata()) - allowed)})
    else:
        res.append({"check": "full Genesis composite URL captured", "pass": False, "detail": ""})
    res.append({"check": "Cody's census JSON unchanged by the run", "pass": sha(R.CENSUS) == facts.get("_census_sha"), "detail": ""})
    saved = policy / (COPY + ".json")
    if not saved.exists():
        return res + [{"check": "saved disposable profile exists", "pass": False, "detail": str(saved)}]
    prof = json.loads(saved.read_text())
    import profile_resolution as pr
    try:
        pr.validate_v2(prof, purpose="authoring", colors=pr.ArcadeColorSource()); ok, err = True, ""
    except pr.ProfileError as e:
        ok, err = False, str(e)
    res.append({"check": "saved disposable profile passes the shared v2 validation", "pass": ok, "detail": err})
    gen = {}
    for name, src in (("production", (ROOT / "analysis/graphics_optimizer/editor_policy/Test_3_0.json").read_bytes()),
                      ("with_spears", pr.canonical_bytes(pr.strip_decoration(prof)))):
        dd = work / ("gen_" + name); dd.mkdir()
        (dd / "profile.json").write_bytes(src)
        r = subprocess.run([sys.executable, str(HERE / "gen_reindexed_pc090oj.py"), "--profile", str(dd / "profile.json"),
                            "--out", str(dd / "ed.bin"), "--manifest", str(dd / "man.json"), "--variants-inc", str(dd / "v.inc"),
                            "--variants-index", str(dd / "vi.json")], cwd=str(ROOT), capture_output=True, text=True, timeout=300)
        inc = [l for l in (dd / "v.inc").read_text().splitlines() if "profile_sha256=" not in l] if r.returncode == 0 else None
        gen[name] = {"rc": r.returncode, "region": sha(dd / "ed.bin") if r.returncode == 0 else None, "inc": inc, "err": r.stderr[-300:]}
    a, b = gen["production"], gen["with_spears"]
    res.append({"check": "native producer limitation recorded: the production sprite generator output is byte-identical with both spear mappings authored (the new key is NOT consumed)",
                "pass": a["rc"] == 0 and b["rc"] == 0 and a["region"] == b["region"] and a["inc"] == b["inc"], "detail": b["err"]})
    return res


def orchestrate(args):
    from verify_progressive_editor_roundtrip import Client, free_port
    import r1s2_environmental_actors as R
    out = Path(args.outdir).resolve() if args.outdir else OUTDIR.resolve()
    out.mkdir(parents=True, exist_ok=True)
    prod_dir = ROOT / "analysis/graphics_optimizer/editor_policy"
    guarded = [ROOT / "specs/palette_decisions.json", ROOT / "analysis/graphics_optimizer/pc090oj_gameplay_workload_manifest.json",
               Path(R.CENSUS), ROOT / "analysis/graphics_optimizer/r3s1_pc090oj_color_audit/entities/hazard.r3.0266.json"]
    shas0 = {str(p): sha(p) for p in list(prod_dir.glob("*.json")) + guarded}
    work = Path(tempfile.mkdtemp(prefix="p0346_ui_")); policy = work / "editor_policy"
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
        data.setdefault("facts", {})["_census_sha"] = shas0[str(Path(R.CENSUS))]
        try:
            extra += offline(policy, work, port, data["facts"], out)
        except Exception as e:  # noqa: BLE001
            extra.append({"check": "offline checks ran", "pass": False, "detail": repr(e)})
        srv_log.flush()
        data["facts"]["server_errors"] = [l for l in (work / "server.log").read_text(errors="replace").splitlines() if "Traceback" in l][-6:]
        extra.append({"check": "production editor profiles, specs/palette_decisions.json, the workload manifest, Cody's census and the hazard.r3.0266 audit entity are byte-identical before and after the run",
                      "pass": {str(p): sha(p) for p in list(prod_dir.glob("*.json")) + guarded} == shas0, "detail": len(shas0)})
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
    data.update({"tool": "verify_floor_spears_0346.py", "promt": "PROMT-ID-0346", "profile": PROFILE,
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
