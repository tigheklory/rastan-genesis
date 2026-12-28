#!/usr/bin/env python3
"""PROMT-ID-0352: opaque arcade black maps to the closest opaque Genesis colour (no exact-black destination required).

Browser part (real Chrome, DISPOSABLE copy of Test 3.0, own server on a copied policy dir):
  R3-S2 · Floor spears · marker $46 · $0266 (R3-S2, provisional) · component bank $3C (pen 1 = #000000 opaque black)
  - closest-colour mapping onto Line 1 and Line 3 (no exact black there) at the R3-S2-only and Entire-game scopes,
    each started with a STALE active line to prove the explicit destination line is used;
  - exact black preferred on a line that has it (Line 0);
  - manual mapping of opaque black onto L1:12 (game-wide: allowed even when that entry is shared = many-to-one);
  - transparency (pen 0 never mapped), never entry 0, no palette word changed, bank $3D component independent,
    R1-S2 spike-plate many-to-one mappings intact, Undo/Redo/Save/Reload, unrelated scopes unchanged, no JS errors.
Offline part (focused regressions of the shared rule):
  - sprite_family_authoring.propose_closest / closest_family_map (progressive R3-S1, large bat $3E pen 7 → Line 1);
  - profile_resolution.check_black exempts sprite bindings but still enforces terrain (Layer A/B) bindings.

    python3 tools/graphics_editor/verify_opaque_black_mapping_0352.py [--outdir DIR] [--editor-dir DIR --tag before_]
"""
from __future__ import annotations

import argparse
import copy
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
COPY = "opaqueblack0352_disposable"
OUTDIR = ROOT / "analysis/graphics_optimizer/opaque_black_mapping_0352"
SP3C = "object:env.floor_spears_0266.bank0x3C"
SP3D = "object:env.floor_spears_0266.bank0x3D"
R3S2 = "PAL-R3-S2-PLANEA-CASTLE"
CAP = "object:env.spike_plate_0235.r1s2.cap"
BODY = "object:env.spike_plate_0235.r1s2.body"
BLACKMSG = "Opaque black needs"
SNAP = "JSON.stringify({root:POL.usage_palette_mappings,lines:POL.target_palette_lines,ctx:POL.context_policies||{},prog:POL.progressive})"
# evidence rows: pen, arcade hex, destination L:i, destination CRAM word, destination RGB (Genesis)
JS_ROWS = """(m=>{if(!m)return null;const t=(U.used_colors||[]).reduce((a,c)=>(a[c.src_index]=c,a),{});
  return Object.keys(m.index_map||{}).map(Number).sort((a,b)=>a-b).map(p=>{const i=m.index_map[p],w=effCramAt(m.line,i),r=cramToRGB(w);
   return {pen:p,src:t[p]?t[p].hex:null,dest:'L'+m.line+':'+i,word:w,dest_rgb:r?'#'+r.map(v=>v.toString(16).padStart(2,'0')).join('').toUpperCase():null,
           de:(t[p]&&r)?Math.round(deltaE00(t[p].arcade_rgb8,r)*100)/100:null};});})"""


def tpls(snap):
    """Colour templates per context (contexts that only carry mappings have none)."""
    return {k: (v or {}).get("tpl") for k, v in snap["ctx"].items() if (v or {}).get("tpl") is not None}


def driver(args):
    import socket
    import urllib.request
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    udd = tempfile.mkdtemp(prefix="p0352_chrome_")
    s = socket.socket(); s.bind(("127.0.0.1", 0)); dport = s.getsockname()[1]; s.close()
    proc = subprocess.Popen([args.chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
                             f"--user-data-dir={udd}", f"--remote-debugging-port={dport}", "--remote-debugging-address=127.0.0.1",
                             "--window-size=1920,1080", "about:blank"])
    checks, log, facts = [], [], {"evidence": {}}
    tag = args.tag

    def check(name, ok, detail=""):
        checks.append({"check": name, "pass": bool(ok), "detail": detail})
        log.append(("PASS " if ok else "FAIL ") + name + (" — " + json.dumps(detail, ensure_ascii=False)[:900] if detail != "" else ""))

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

        def pick_spears(key):
            c.js(f"""(()=>{{const u=O.usages.find(x=>MK(x)==='{key}'&&/R3-S2/.test(x.display_name||''));if(u){{selectUsage(u);return true}}return false}})()""")
            settle(1.2)
            c.wait(f"U && MK(U)==='{key}' && /R3-S2/.test(U.display_name) && !!document.querySelector('#previews img.pimg')", 60, "spears " + key); settle(0.8)

        def pick_key(key):
            c.js(f"(()=>{{const u=O.usages.find(x=>MK(x)==='{key}');selectUsage(u);return true}})()"); settle(1.2)
            c.wait(f"U && MK(U)==='{key}'", 60, key); settle(0.6)

        def scope(id_):
            c.js(f"document.querySelector('#uscope button[data-uscope={id_}]').click();true"); settle(0.8)

        def pick_src(idx):
            c.js(f"(()=>{{const sw=[...document.querySelectorAll('#srccolors .ccell div')].find(d=>(d.title||'').startsWith('src idx {idx} '));sw.click();return true}})()")
            settle(0.5)

        def swatch(line, i):
            return f"[...document.querySelectorAll('#genlines .sw')].find(s=>(s.title||'').startsWith('L{line}:{i} '))"

        def click_entry(line, i):
            c.js(f"(()=>{{const s={swatch(line, i)};s.click();return true}})()"); settle(0.9)

        def stale(line):
            """Make a DIFFERENT line the active (highlighted) line before an explicit-destination action."""
            c.js(f"ACTIVE={line};renderTarget();renderSource();true"); settle(0.5)

        def row_btn(act, line):
            return c.js(f"(()=>{{const b=document.querySelector('#uscope button[data-act={act}][data-line=\"{line}\"]');if(!b)return false;b.click();return true}})()")

        cur = lambda key=SP3C: J(f"JSON.stringify(UM()['{key}']||null)")
        rows = lambda key=SP3C: J(f"JSON.stringify(({JS_ROWS})(UM()['{key}']||null))")
        root_map = lambda key: J(f"JSON.stringify((POL.usage_palette_mappings||{{}})['{key}']||null)")
        ctx_map = lambda cid, key: J(f"JSON.stringify((((POL.context_policies||{{}})['{cid}']||{{}}).usage_palette_mappings||{{}})['{key}']||null)")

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

        c.js("window._research=false;window.srpSelect('R3-S2');true")
        c.wait("!!ACTIVE_SCENE && ACTIVE_SCENE.startsWith('PAL-R3-S2-') && !WS.active()", 60, "R3-S2"); settle(1.5)
        c.js("document.querySelector('.tabs button[data-t=objects]')&&document.querySelector('.tabs button[data-t=objects]').click();true"); settle(1.0)
        c.wait("!!document.querySelector('#list .row.sprow')", 90, "rows")
        pick_spears(SP3C)
        lines = J("JSON.stringify([0,1,3].reduce((a,l)=>(a[l]=[...Array(16).keys()].map(i=>effCramAt(l,i)),a),{}))")
        pens = J("JSON.stringify(U.used_colors.map(c=>({pen:c.src_index,hex:c.hex,bank:c.palette})))")
        blackpen = next((p["pen"] for p in pens if p["hex"].upper() == "#000000"), None)
        has_black = {l: [i for i in range(1, 16) if (lines[str(l)][i] or "").upper() == "0X0000"] for l in (0, 1, 3)}
        sp3d0 = {"root": root_map(SP3D), "r3s2": ctx_map(R3S2, SP3D)}
        many0 = {"cap": root_map(CAP), "body": root_map(BODY), "cap_r1s2": ctx_map("PAL-R1-S2-PLANEA-CASTLE", CAP)}
        facts["setup"] = {"name": c.js("U.display_name"), "pens": pens, "black_pen": blackpen, "lines": lines,
                          "exact_black_entries_1_15": has_black, "L1:12": lines["1"][12], "root_3C": root_map(SP3C), "r3s2_3C": ctx_map(R3S2, SP3C)}
        check("setup: R3-S2 Floor spears $0266 (R3-S2, provisional) bank $3C has opaque-black pen #000000; Lines 1 and 3 have NO exact-black "
              "entry in 1..15, Line 0 does; L1:12 holds a colour",
              blackpen is not None and not has_black[1] and not has_black[3] and has_black[0] and lines["1"][12]
              and "provisional" in facts["setup"]["name"], facts["setup"])

        def black_dest(m):
            return (m or {}).get("index_map", {}).get(str(blackpen))

        def closest_case(scope_id, act, line, stale_line, label):
            scope(scope_id); clear(); stale(stale_line)
            pre = J(SNAP)
            clicked = row_btn(act, line)
            al = alerts(); m = cur(); post = J(SNAP); ev = rows()
            facts["evidence"][label] = {"alerts": al, "mapping": m, "rows": ev, "clicked": clicked}
            vals = list(((m or {}).get("index_map") or {}).values())
            # the black pen went to the closest entry of the line (min ΔE among the line's coloured entries 1..15 it was granted)
            bde = next((r["de"] for r in (ev or []) if r["pen"] == blackpen), None)
            return {"ok": clicked and not al and m and m.get("line") == line and black_dest(m) not in (None, 0)
                    and 0 not in vals and "0" not in (m.get("index_map") or {})
                    and post["lines"] == pre["lines"] and tpls(post) == tpls(pre), "m": m, "al": al, "rows": ev, "black_de": bde,
                    "word": (lines[str(line)][black_dest(m)] if black_dest(m) not in (None, 0) else None)}

        # ---- 1-2. R3-S2-only: closest colours onto Line 1 and Line 3 (stale active line = the other one)
        r1 = closest_case("local", "uclosest", 1, 3, "r3s2_only_closest_line1")
        shot("01_r3s2_only_closest_line1")
        check("R3-S2 only · 'Map family → closest colours on Line 1' (active line was 3): no exact-black error; opaque black #000000 → "
              "closest opaque Line-1 entry; mapping on Line 1 (the requested line); no pen on entry 0; palette words unchanged", r1["ok"],
              {"alerts": r1["al"], "black": {"dest": black_dest(r1["m"]), "word": r1["word"], "dE": r1["black_de"]}, "rows": r1["rows"]})
        r3 = closest_case("local", "uclosest", 3, 1, "r3s2_only_closest_line3")
        shot("02_r3s2_only_closest_line3")
        check("R3-S2 only · 'Map family → closest colours on Line 3' (active line was 1): same, onto Line 3", r3["ok"],
              {"alerts": r3["al"], "black": {"dest": black_dest(r3["m"]), "word": r3["word"], "dE": r3["black_de"]}, "rows": r3["rows"]})
        # closest = the minimum-ΔE coloured entry of the line for the black pen (it is the darkest pen; greedy takes it first)
        def best_entry(line):
            return c.js(f"(()=>{{let b=null;for(let i=1;i<16;i++){{const w=effCramAt({line},i);if(w==null)continue;const d=deltaE00([0,0,0],cramToRGB(w));if(!b||d<b.d)b={{i,d}};}}return b.i}})()")
        b1, b3 = best_entry(1), best_entry(3)
        check("the opaque-black pen lands on the line's closest entry to black by the existing ΔE00 algorithm (Line 1 → L1:%s, Line 3 → L3:%s)" % (b1, b3),
              black_dest(r1["m"]) == b1 and black_dest(r3["m"]) == b3, {"line1": [black_dest(r1["m"]), b1], "line3": [black_dest(r3["m"]), b3]})

        # ---- 3. exact black preferred where the line has it (Line 0), stale active line 1
        r0 = closest_case("local", "uclosest", 0, 1, "r3s2_only_closest_line0_exact_black")
        check("exact black preferred when the line has it: closest colours on Line 0 → opaque black pen on an exact-black entry (0x0000, ΔE 0)",
              r0["ok"] and (r0["word"] or "").upper() == "0X0000" and r0["black_de"] == 0, {"black": {"dest": black_dest(r0["m"]), "word": r0["word"], "dE": r0["black_de"]}})
        # undo back to the Line-1 R3-S2 override for Undo/Redo coverage
        st = c.js(f"{CANON}({{root:POL.usage_palette_mappings,ctx:POL.context_policies}})")
        c.js("document.querySelector('#undo').click();true"); settle(0.8)
        und = (cur() or {}).get("line") == 3
        c.js("document.querySelector('#redo').click();true"); settle(0.8)
        red = c.js(f"{CANON}({{root:POL.usage_palette_mappings,ctx:POL.context_policies}})") == st
        check("Undo returns to the Line-3 mapping; Redo restores the Line-0 mapping exactly", und and red, {"undo": und, "redo": red})

        # ---- 4. Entire game: closest on Line 1 (stale 3), then MANUAL opaque black → L1:12
        rg = closest_case("game", "gclosest", 1, 3, "game_closest_line1")
        check("Entire game · 'Map family → closest colours on Line 1' (active line was 3): opaque black → closest Line-1 entry, game-wide mapping on Line 1",
              rg["ok"], {"black": {"dest": black_dest(rg["m"]), "word": rg["word"], "dE": rg["black_de"]}, "rows": rg["rows"]})
        clear(); pre = J(SNAP)
        pick_src(blackpen); click_entry(1, 12)
        am = alerts(); m = cur(); post = J(SNAP); ev = rows()
        sharers = [p for p, i in ((m or {}).get("index_map") or {}).items() if i == 12 and p != str(blackpen)]
        facts["evidence"]["game_manual_black_L1_12"] = {"alerts": am, "mapping": m, "rows": ev, "shares_with": sharers}
        shot("03_game_manual_black_to_L1_12")
        check("MANUAL (Entire game): opaque black pen → L1:12 maps (no exact-black requirement); L1:12's word unchanged; "
              "if another pen already uses L1:12 the authored many-to-one mapping is kept",
              not am and black_dest(m) == 12 and post["lines"] == pre["lines"] and tpls(post) == tpls(pre)
              and all(((m or {}).get("index_map") or {}).get(p) == 12 for p in sharers),
              {"alerts": am, "black": next((r for r in (ev or []) if r["pen"] == blackpen), None), "shares_with": sharers})
        # ---- 5. R3-S2-only manual black → L1:12 (stage rule: distinct entries; free L1:12 first if a sibling pen holds it)
        scope("local"); c.js("document.querySelector('#uscope button[data-act=uclosest][data-line=\"1\"]').click();true"); settle(0.9)
        clear(); pre = J(SNAP)
        holder = [p for p, i in ((cur() or {}).get("index_map") or {}).items() if i == 12 and p != str(blackpen)]
        swap = None
        if holder:   # move the sibling to the black pen's current entry first (a manual, colour-preserving swap)
            bd = black_dest(cur())
            pick_src(int(holder[0])); click_entry(1, bd); swap = [holder[0], bd]
        pick_src(blackpen); click_entry(1, 12)
        al = alerts(); m = cur(); post = J(SNAP); ev = rows()
        facts["evidence"]["r3s2_only_manual_black_L1_12"] = {"alerts": al, "mapping": m, "rows": ev, "swap_first": swap}
        shot("04_r3s2_only_manual_black_to_L1_12")
        check("MANUAL (R3-S2 only): opaque black pen → L1:12 maps into the R3-S2 override; palette words unchanged",
              black_dest(m) == 12 and m.get("status") == "authored_pending_native_producer" and post["lines"] == pre["lines"] and tpls(post) == tpls(pre)
              and not any(BLACKMSG in a for a in al), {"alerts": al, "swap_first": swap, "black": next((r for r in (ev or []) if r["pen"] == blackpen), None)})
        # ---- transparency + entry 0 + preview
        pv = J(JS_PREVIEW)
        im = (cur() or {}).get("index_map") or {}
        check("transparent pen 0 stays transparent (never mapped) and no opaque pen maps to entry 0; Genesis preview matches the mapping",
              "0" not in im and 0 not in im.values() and pv and pv["match"], {"index_map": im, "preview_line": pv and pv["line"]})
        # ---- component independence
        check("component independence: the bank $3D spears component's game-wide and R3-S2 mappings are unchanged by every bank $3C operation",
              root_map(SP3D) == sp3d0["root"] and ctx_map(R3S2, SP3D) == sp3d0["r3s2"], {"before": sp3d0, "after": {"root": root_map(SP3D), "r3s2": ctx_map(R3S2, SP3D)}})

        # ---- Save / Reload
        st = c.js(f"{CANON}({{root:POL.usage_palette_mappings,ctx:POL.context_policies,lines:POL.target_palette_lines}})")
        c.js("document.querySelector('#save').click();true")
        c.wait("!DIRTY && /saved/.test(document.querySelector('#dirty').textContent)", 120, "save")
        c.js("document.querySelector('#reload').click();true"); settle(2.0)
        c.wait(f"POL && POL.profile_id==='{COPY}' && !DIRTY", 120, "reload"); settle(1.5)
        fin = J(SNAP)
        persisted = c.js(f"{CANON}({{root:POL.usage_palette_mappings,ctx:POL.context_policies,lines:POL.target_palette_lines}})") == st
        r3m = ((fin["ctx"].get(R3S2) or {}).get("usage_palette_mappings") or {}).get(SP3C) or {}
        check("Save → Reload persists the R3-S2 override (black → L1:12) and the game-wide Line-1 mapping (black → L1:12)",
              persisted and r3m.get("index_map", {}).get(str(blackpen)) == 12 and (fin["root"].get(SP3C) or {}).get("index_map", {}).get(str(blackpen)) == 12,
              {"r3s2": r3m, "root": fin["root"].get(SP3C)})
        check("intentional many-to-one mappings intact: R1-S2 spike-plate cap/body game-wide maps (body shares L0:1/L0:2/L0:10) and the cap R1-S2 override unchanged",
              fin["root"].get(CAP) == many0["cap"] and fin["root"].get(BODY) == many0["body"]
              and ((fin["ctx"].get("PAL-R1-S2-PLANEA-CASTLE") or {}).get("usage_palette_mappings") or {}).get(CAP) == many0["cap_r1s2"], many0)
        changed_root = [k for k in set(snap0["root"]) | set(fin["root"]) if snap0["root"].get(k) != fin["root"].get(k) and k != SP3C]
        ctx_changed = []
        for cid in set(snap0["ctx"]) | set(fin["ctx"]):
            a0, f2 = snap0["ctx"].get(cid) or {}, fin["ctx"].get(cid) or {}
            for kk in set(a0) | set(f2):
                if kk == "usage_palette_mappings":
                    ua, ub = a0.get(kk) or {}, f2.get(kk) or {}
                    ctx_changed += ["%s:%s" % (cid, k) for k in set(ua) | set(ub) if ua.get(k) != ub.get(k) and not (cid == R3S2 and k == SP3C)]
                elif a0.get(kk) != f2.get(kk):
                    ctx_changed.append("%s:%s" % (cid, kk))
        check("unrelated profile scopes unchanged: only the bank $3C spears key changed (game-wide + R3-S2); every palette line, context template, "
              "other mapping and the progressive (R3-S1) block identical",
              not changed_root and not ctx_changed and fin["lines"] == snap0["lines"] and fin["prog"] == snap0["prog"],
              {"changed_root": changed_root, "ctx_changed": ctx_changed})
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


def offline_checks(editor: Path, policy: Path):
    """Focused offline regressions of the shared rule, run against the editor modules in ``editor``."""
    sys.path.insert(0, str(editor))
    for m in ("profile_resolution", "sprite_family_authoring"):
        sys.modules.pop(m, None)
    import profile_resolution as pr
    import sprite_family_authoring as sfa
    out, facts = [], {}
    prof = json.loads((policy / (COPY + ".json") if (policy / (COPY + ".json")).exists() else policy / (PROFILE + ".json")).read_text())
    sid = "PAL-R3-S1-PLANEA-OUTDOOR"
    words = sfa.scene_line_words(prof, sid)
    # 1. pure proposal rule: black pen, a line without black (dark grey present) and a line with black
    rgbs = {1: (0, 0, 0), 2: (200, 200, 200)}
    nob = [None, "0x0222", "0x0EEE"] + [None] * 13
    wb = [None, "0x0EEE", "0x0000", "0x0222"] + [None] * 12
    try:
        a = sfa.propose_closest(rgbs, [1, 2], nob, [1]); ea = None
    except Exception as e:  # noqa: BLE001
        a, ea = None, str(e)
    try:
        b = sfa.propose_closest(rgbs, [1, 2], wb, [1]); eb = None
    except Exception as e:  # noqa: BLE001
        b, eb = None, str(e)
    facts["propose_closest"] = {"no_black_line": a or ea, "with_black_line": b or eb}
    out.append({"check": "offline · propose_closest: opaque black on a line WITHOUT black → closest dark entry (1: 0x0222); with black → the exact-black entry (2: 0x0000); never entry 0",
                "pass": a == {1: 1, 2: 2} and b == {1: 2, 2: 1}, "detail": facts["propose_closest"]})
    # 2. progressive R3-S1: whole-family closest map of the large bat ($3E, pen 7 opaque black) onto Line 1 (no black in 1..15)
    try:
        r = sfa.closest_family_map(prof, sid, "enemy.large_bat", 1)
        bk = [x for x in r["banks"] if x["bank"] == 0x3E][0]
        w = words[1]; d = (bk.get("map") or {}).get("7")
        facts["r3s1_large_bat_line1"] = {"map": bk.get("map"), "reason": bk.get("reason"), "black_pen_7": None if d is None else {"dest": "L1:%d" % d, "word": w[d]},
                                         "line1_exact_black_1_15": [i for i in range(1, 16) if w[i] == "0x0000"]}
        ok = bk.get("map") is not None and d not in (None, 0)
    except Exception as e:  # noqa: BLE001
        facts["r3s1_large_bat_line1"] = {"error": str(e)}; ok = False
    out.append({"check": "offline · progressive R3-S1 'Map family → closest colours' Line 1 for the large bat ($3E pen 7 = opaque black; Line 1 has no black): proposal produced, pen 7 → a non-zero opaque entry",
                "pass": ok, "detail": facts["r3s1_large_bat_line1"]})
    # 3. progressive MANUAL path (plan_family_edit, subround scope): large bat $3E pen 7 (opaque black) -> a non-black
    #    Line-1 entry is accepted and writes no palette word; entry 0 stays refused.
    try:
        r = sfa.closest_family_map(prof, sid, "enemy.large_bat", 1)
        mp = [x for x in r["banks"] if x["bank"] == 0x3E][0]["map"]
        plan = sfa.plan_family_edit(prof, {"scene": sid, "use": "enemy.large_bat", "bank": 0x3E, "scope": "subround",
                                           "action": "set", "line": 1, "map": mp}, colors=pr.ArcadeColorSource())
        after = plan["profile"] if isinstance(plan, dict) and "profile" in plan else plan
        same_words = sfa.scene_line_words(after, sid) == words
        try:
            sfa.plan_family_edit(prof, {"scene": sid, "use": "enemy.large_bat", "bank": 0x3E, "scope": "subround",
                                        "action": "set", "line": 1, "map": dict(mp, **{"7": 0})}, colors=pr.ArcadeColorSource()); zero = "accepted"
        except sfa.FamilyError as e:
            zero = "refused: " + str(e)[:120]
        facts["r3s1_manual_set"] = {"map": mp, "pen7": "L1:%s %s" % (mp["7"], words[1][mp["7"]]), "words_unchanged": same_words, "entry0": zero}
        ok = same_words and zero.startswith("refused")
    except Exception as e:  # noqa: BLE001
        facts["r3s1_manual_set"] = {"error": repr(e)[:300]}; ok = False
    out.append({"check": "offline · progressive R3-S1 manual family map (subround scope): large bat opaque-black pen 7 → non-black L1 entry accepted, "
                         "sprite line words unchanged; mapping an opaque pen to entry 0 is still refused",
                "pass": ok, "detail": facts["r3s1_manual_set"]})
    # 4. Layer A/B terrain keeps its opaque-black rule (shared check_black unchanged)
    try:
        C = pr.ArcadeColorSource(); ext = prof["progressive"]; terr = None
        for sid2 in sorted(ext["scenes"]):
            for gid, row, st in pr.enumerate_configurations(prof, sid2):
                res = pr.resolve(prof, sid2, gid, row, st)
                phase = pr.state_phase(ext["scenes"][sid2], ext["scenes"][sid2]["geographies"][gid], st)
                for use, bid in sorted(res.assignments.items()):
                    bb = ext["bindings"][bid]
                    bl = C.black_pens(bb, phase, res.sunset if res.sunset is not None else "base", pr.scene_round(sid2) or 3)
                    if bl:
                        terr = (sid2, gid, row, st, bid, bl[0]); break
                if terr: break
            if terr: break
        p2 = copy.deepcopy(prof); sid2, gid, row, st, bid, pen = terr
        res = pr.resolve(p2, sid2, gid, row, st); line = p2["progressive"]["bindings"][bid]["line"]
        nz = next(i for i in range(1, 16) if res.line(line)[i] not in (None, "0x0000"))
        p2["progressive"]["bindings"][bid]["index_map"][str(pen)] = nz
        try:
            pr.check_black(p2, pr.resolve(p2, sid2, gid, row, st), C); tv = "accepted"
        except pr.ProfileError as e:
            tv = "rejected: " + str(e)[:160]
        facts["terrain_black"] = {"binding": terr, "result": tv}
        ok = tv.startswith("rejected")
    except Exception as e:  # noqa: BLE001
        facts["terrain_black"] = {"error": repr(e)[:300]}; ok = False
    out.append({"check": "offline · Layer A/B unchanged: a terrain binding whose opaque-black pen is moved to a non-black entry is still rejected by check_black",
                "pass": ok, "detail": facts["terrain_black"]})
    return out, facts


def orchestrate(args):
    from verify_progressive_editor_roundtrip import Client, free_port
    out = Path(args.outdir).resolve() if args.outdir else OUTDIR.resolve()
    out.mkdir(parents=True, exist_ok=True)
    editor = Path(args.editor_dir).resolve() if args.editor_dir else HERE
    prod_dir = ROOT / "analysis/graphics_optimizer/editor_policy"
    guarded = [ROOT / "specs/palette_decisions.json", ROOT / "analysis/graphics_optimizer/pc090oj_gameplay_workload_manifest.json",
               ROOT / "analysis/graphics_optimizer/cody_pc090oj_census/census.json"]
    shas0 = {str(p): sha(p) for p in list(prod_dir.glob("*.json")) + guarded}
    work = Path(tempfile.mkdtemp(prefix="p0352_ui_")); policy = work / "editor_policy"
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
            sys.path.insert(0, str(editor))
            import profile_resolution as pr
            try:
                pr.validate_v2(json.loads(saved.read_text()), purpose="authoring", colors=pr.ArcadeColorSource()); ok, err = True, ""
            except pr.ProfileError as e:
                ok, err = False, str(e)
            data["checks"].append({"check": "saved disposable profile passes the shared v2 validation", "pass": ok, "detail": err})
        oc, of = offline_checks(editor, policy)
        data["checks"] += oc; data["facts"]["offline"] = of
        data["log"] += [("PASS " if x["pass"] else "FAIL ") + x["check"] + " — " + json.dumps(x["detail"], ensure_ascii=False)[:700] for x in oc]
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
    data.update({"tool": "verify_opaque_black_mapping_0352.py", "promt": "PROMT-ID-0352", "editor_dir": str(editor),
                 "summary": f"{npass}/{len(data['checks'])} checks pass"})
    (out / f"{args.tag}results.json").write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    print("\n".join(data["log"]))
    for c in data["checks"][-1:]:
        print(("PASS " if c["pass"] else "FAIL ") + c["check"])
    print(data["summary"])
    return 0 if data["checks"] and npass == len(data["checks"]) and not any(l.startswith("ERROR") for l in data["log"]) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--driver", action="store_true")
    ap.add_argument("--url"); ap.add_argument("--out"); ap.add_argument("--result")
    ap.add_argument("--outdir", default=None)
    ap.add_argument("--editor-dir", default=None, help="serve/import this editor copy instead (before/after evidence)")
    ap.add_argument("--tag", default="", help="filename prefix for screenshots/results (e.g. 'before_')")
    ap.add_argument("--chrome", default=CHROME_DEFAULT)
    a = ap.parse_args()
    return driver(a) if a.driver else orchestrate(a)


if __name__ == "__main__":
    sys.exit(main())
