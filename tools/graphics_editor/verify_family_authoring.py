#!/usr/bin/env python3
"""PROMT-ID-0313 real-browser verification of family-level sprite palette authoring + inheritance.

Runs the editor server against a DISPOSABLE copy of editor_policy/ and drives headless Windows Chrome (the
verify_progressive_browser.py DevTools client, as in 0312).  Every operation is performed through the normal
graphical sprite workspace (family row -> pen row / preview pixel -> palette entry), then checked against
independent sources:

  * Entire-game edit (Rastan): the game mapping changes, EVERY inheriting R3-S1 Rastan piece and the
    Player-hit effect (same game mapping) follow, across many frames; the Genesis canvas equals the
    server's render of the working copy pixel for pixel on two different frames.
  * More specific override (Lizardman, R3-S1 scope): only R3-S1 pieces change, the game mapping does not,
    the panel reports the override; Revert restores the pieces byte-for-byte.
  * Piece exception (Lizardman, selected frame's pieces) + revert.
  * Unrelated families and the existing narrower Chimera R3-S1 override are unchanged throughout.
  * Save -> reload keeps the decisions; the production sprite generator (gen_reindexed_pc090oj.py, exactly
    the Makefile invocation, outputs in a temp folder) compiles the saved copy and keeps Rastan entirely
    on the game cells (no R3-S1 overlay entries, no duplicate payloads).
  * Legacy-panel game edit on save carries its Test 3.0 inheritors (server save guard).
  * Production Test_3_0.json is byte-identical before and after.

    python3 tools/graphics_editor/verify_family_authoring.py
        -> analysis/graphics_optimizer/palette_composer_family_0313/<W>x<H>_<NN>_<view>.png + results.json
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
COPY = "fam0313_disposable"
R3 = "PAL-R3-S1-PLANEA-OUTDOOR"
OUTDIR = ROOT / "analysis/graphics_optimizer/palette_composer_family_0313"

JS_SPRITE_VS_SERVER = """(async()=>{const key=WS.selected;const cv=[...document.querySelectorAll('#previews canvas')].find(c=>c.dataset.mode==='genesis');
  if(!key||!cv)return {ok:false,why:'no selection'};
  const d=await PROG.call('/api/progressive/render',{scene:PROG.state.scene,geo:PROG.state.geo,sunset:PROG.state.row,state:PROG.state.state,usage:key,z:1});
  const im=new Image();await new Promise(r=>{im.onload=r;im.src='data:image/png;base64,'+d.png_base64;});
  const a=document.createElement('canvas');a.width=im.width;a.height=im.height;const ax=a.getContext('2d');ax.drawImage(im,0,0);
  const A=ax.getImageData(0,0,a.width,a.height).data,B=cv.getContext('2d').getImageData(0,0,cv.width,cv.height).data;
  if(a.width!==cv.width+2||a.height!==cv.height+2)return {ok:false,why:'size'};
  let diff=0,opaque=0;for(let y=0;y<cv.height;y++)for(let x=0;x<cv.width;x++){const i=(y*cv.width+x)*4,j=((y+1)*a.width+x+1)*4;
    const bg=B[i]===30&&B[i+1]===30&&B[i+2]===38;if(!bg)opaque++;if(A[j]!==B[i]||A[j+1]!==B[i+1]||A[j+2]!==B[i+2])diff++;}
  return {ok:diff===0&&opaque>0,diff,opaque,key};})()"""
# Snapshot of a family's R3-S1 bindings (+ the game mapping) for exact before/after comparisons.
JS_SNAP = """((uses)=>{const sc=POL.progressive.scenes['%s'],B=POL.progressive.bindings,out={};
  const used=new Set();Object.values(sc.sprite_assignments).forEach(ps=>ps.forEach(p=>used.add(p.binding)));
  uses.forEach(u=>{out[u]={};[...used].filter(b=>B[b].use===u).sort().forEach(b=>out[u][b]=JSON.stringify([B[b].index_map,B[b].line,B[b].payload]));});
  return out;})""" % R3


def driver(args):
    import socket
    import urllib.request
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    udd = tempfile.mkdtemp(prefix="p0313_chrome_")
    s = socket.socket(); s.bind(("127.0.0.1", 0)); dport = s.getsockname()[1]; s.close()
    proc = subprocess.Popen([args.chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
                             f"--user-data-dir={udd}", f"--remote-debugging-port={dport}", "--remote-debugging-address=127.0.0.1",
                             "--window-size=1920,1080", "about:blank"])
    checks, log, facts = [], [], {}

    def check(name, ok, detail=""):
        checks.append({"check": name, "pass": bool(ok), "detail": detail})
        log.append(("PASS " if ok else "FAIL ") + name + (" — " + json.dumps(detail)[:400] if detail != "" else ""))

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
        snap = lambda uses: c.js("(" + JS_SNAP + ")(" + json.dumps(uses) + ")")
        game = lambda key: c.js(f"JSON.stringify(POL.usage_palette_mappings['{key}'])")

        def select_family(use):
            c.js(f"document.querySelector('#list .row[data-use=\"{use}\"]').click();true")
            c.wait(f"WS.selected && WS.selected.split(':')[1]==='{use}' && document.querySelectorAll('#previews canvas').length===2", 60, use)
            c.wait(f"!!(WS.family && WS.family.use==='{use}' && WS.family.model && document.querySelector('#maptable .fampanel'))", 60, use + " family panel")
            settle(1.0)

        def map_pen(pen, line, ix):
            c.js(f"document.querySelector('#maptable .famtr[data-pen=\"{pen}\"]').click();true")
            c.wait(f"!!(WS.source && WS.source.pen==={pen})", 10, "pen selected")
            stamp = c.js("window._famStamp=POL;true")
            c.js(f"document.querySelector('#genlines .sw[data-slot=\"{line}/{ix}\"]').click();true")
            c.wait("!!(POL!==window._famStamp && WS.family && WS.family.pol===POL && WS.family.model)", 90, "family edit applied")
            c.wait("WS.ready()", 60, "re-resolve")
            settle(1.5)

        def scope(sid):
            c.js(f"document.querySelector('#maptable .scopebtn[data-scope=\"{sid}\"]').click();true")
            c.wait(f"!!(WS.scope==='{sid}' && document.querySelector('#maptable .scopebtn.on[data-scope=\"{sid}\"]'))", 10, "scope " + sid)

        def show_panel():
            c.js("(()=>{const C=document.querySelector('#center'),p=document.querySelector('#maptable .fampanel');if(C&&p)C.scrollTop+=p.getBoundingClientRect().top-C.getBoundingClientRect().top-330;return true})()")
            settle(0.4)

        def model_bank():
            return c.js("(()=>{const f=WS.family,m=f.model;return m.banks.find(b=>b.bank===f.bank)||m.banks[0]})()")

        w, h = 1920, 1080
        tag = f"{w}x{h}"
        c.call("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=1, mobile=False)
        c.call("Page.navigate", url=args.url)
        c.wait("document.readyState==='complete' && typeof POL!=='undefined' && POL && O && window.WS", 180, "boot")
        c.js("window.alert=()=>{};window.confirm=()=>true;try{localStorage.clear()}catch(e){};true")
        c.wait(f"[...document.querySelectorAll('#profile option')].some(o=>o.value==='{PROFILE}')", 60, "profiles")
        c.js(f"(()=>{{const s=document.querySelector('#profile');s.value='{PROFILE}';s.dispatchEvent(new Event('change'));return true}})()")
        c.wait(f"POL && POL.profile_id==='{PROFILE}' && isV2()", 120, "Test 3.0 load")
        # Editable disposable copy (the server's policy directory is itself a temporary copy)
        c.js(f"(()=>{{document.querySelector('#newprofile').value='{COPY}';document.querySelector('#branch').click();return true}})()")
        c.wait(f"POL && POL.profile_id==='{COPY}' && isV2() && !(POL._v2&&POL._v2.read_only)", 120, "editable copy")
        c.wait("document.querySelectorAll('.srp-cell').length>0", 60, "stage cells")
        c.js("window.srpSelect('R3-S1')")
        c.wait(f"ACTIVE_SCENE==='{R3}' && WS.active() && WS.ready() && document.querySelectorAll('#list .row.sprow[data-use]').length>0", 180, "R3-S1")
        settle(2)
        UNREL = ["enemy.field.family1", "effect.ordinary_death", "scripted.type13", "enemy.small_bat", "weapon.sword"]
        unrel0 = snap(UNREL)
        chim_game0 = game("usage:chimera:bank0x34")

        # ------------------------------------------------ 1. Rastan: Entire-game scope by default
        select_family("player.rastan")
        b = model_bank()
        scopes = {s["id"]: s["available"] for s in b["scopes"]}
        check("Rastan family panel: Entire game (default, inherited), R3-S1 and piece scopes offered; Round 3 and Area shown unavailable with a reason",
              c.js("WS.scope") == "game" and scopes == {"game": True, "round": False, "subround": True, "area": False, "component": True}
              and not b["has_override"] and c.js("document.querySelectorAll('#maptable .scopebtn.na[disabled]').length===2"), {"scopes": scopes, "scope": c.js("WS.scope")})
        check("panel separates browsing (Viewing: stage · area) from authoring scope (Edit applies to …) and names the inheritance source",
              c.js("(()=>{const t=document.querySelector('#maptable .fampanel').innerText;return /Viewing/.test(t)&&/Edit applies to/.test(t)&&/Inherited from the Entire-game mapping/.test(t)})()"))
        hdr = c.js("[...document.querySelectorAll('#maptable .famth span')].map(s=>s.textContent)")
        check("colour-authoring metrics kept: ΔE00, ΔL, closest perceptual, closest lightness, RGB/hex, source and destination indices",
              hdr[:8] == ["Pen", "Arcade", "Genesis", "ΔE00", "ΔL", "Closest perceptual", "Closest lightness", "Mapping from"]
              and c.js("/#[0-9A-F]{6} \\(\\d+,\\d+,\\d+\\)/.test(document.querySelector('#maptable .famtr:not(.famth)').innerText) && /0x[0-9A-F]{4}/.test(document.querySelector('#maptable .famtr:not(.famth)').innerText) && /pen \\d+ → L0:\\d+/.test(document.querySelector('#maptable .famtr:not(.famth)').innerText)"),
              hdr)
        show_panel()
        c.shot(out / f"{tag}_01_rastan_family_entire_game.png")
        rast0, hit0 = snap(["player.rastan"])["player.rastan"], snap(["effect.player_hit_aux"])["effect.player_hit_aux"]
        g0 = json.loads(game("object:player.rastan"))
        pen_a = next(p for p in b["pens"] if p["pen"] == 2)
        pen_b = next(p for p in b["pens"] if p["pen"] == 10)
        facts["rastan_before"] = {"pen2": pen_a["index"], "pen10": pen_b["index"]}
        map_pen(2, 0, pen_b["index"])          # pen 2 -> pen 10's entry, swap pen 10 -> pen 2's entry
        g1 = json.loads(game("object:player.rastan"))
        rast1 = snap(["player.rastan"])["player.rastan"]
        hit1 = snap(["effect.player_hit_aux"])["effect.player_hit_aux"]
        nchg = sum(1 for k in rast1 if rast1[k] != rast0[k])
        bnow = model_bank()
        frames_status = c.js("document.querySelector('#status').textContent")
        check("Entire-game edit: the game mapping swaps pens 2/10 and every Rastan piece using them follows across frames (still fully inherited)",
              g1["index_map"]["2"] == pen_b["index"] and g1["index_map"]["10"] == pen_a["index"] and nchg > 100 and not bnow["has_override"]
              and all(p["source"] == "inherited" for p in bnow["pens"]),
              {"pieces_changed": nchg, "of": len(rast1), "status": frames_status})
        check("Entire-game edit reaches the Player-hit effect, which inherits the same game mapping",
              sum(1 for k in hit1 if hit1[k] != hit0[k]) > 0, {"hit_aux_changed": sum(1 for k in hit1 if hit1[k] != hit0[k])})
        sv = c.js(JS_SPRITE_VS_SERVER)
        check("Rastan preview after the game edit == server render of the working copy (pixel-exact)", sv["ok"], sv)
        before = c.js("WS.selected")
        for _ in range(5):
            c.js("[...document.querySelectorAll('#list .framebrowser button')].find(b=>b.textContent.includes('Next')).click();true")
            settle(0.4)
        c.wait(f"WS.selected && WS.selected!=='{before}' && document.querySelectorAll('#previews canvas').length===2", 30, "other frame")
        settle(1.0)
        sv2 = c.js(JS_SPRITE_VS_SERVER)
        check("a different Rastan frame also shows the family edit (pixel-exact vs server)", sv2["ok"], sv2)
        c.shot(out / f"{tag}_02_rastan_after_entire_game_edit.png")

        # ------------------------------------------------ 2. Chimera: existing narrower override is visible
        select_family("enemy.field.family1")
        cb = model_bank()
        check("Chimera shows its existing R3-S1 override (pen-level) over the Entire-game mapping and defaults to R3-S1 scope",
              cb["has_override"] and c.js("WS.scope") == "subround" and any(p["source"] == "override" for p in cb["pens"]),
              {"override_pens": [p["pen"] for p in cb["pens"] if p["source"] == "override"]})
        req = c.js("(()=>{const r=document.querySelector('#maptable .famtr[data-pen=\"5\"]');return {req:!!r.querySelector('.srcpill.req'),revert:[...r.querySelectorAll('button')].some(b=>b.textContent==='Revert'),why:(r.querySelector('.srcpill.req')||{}).title||''}})()")
        check("Chimera pen 5 override is marked required (game mapping merges pens 5/14) — no misleading Revert offered",
              req["req"] and not req["revert"] and "pen 14" in req["why"], req)
        show_panel()
        c.shot(out / f"{tag}_03_chimera_existing_override.png")

        # ------------------------------------------------ 3. Lizardman: create an R3-S1 override, then revert
        select_family("enemy.field.family0")
        lb = model_bank()
        liz0 = snap(["enemy.field.family0"])["enemy.field.family0"]
        lg0 = game("usage:lizardman:bank0x36")
        check("Lizardman starts fully inherited from the Entire-game mapping", not lb["has_override"], {"line": lb["line"]})
        scope("subround")
        pa, pb = lb["pens"][0], lb["pens"][1]
        map_pen(pa["pen"], lb["line"], pb["index"])
        lb1 = model_bank()
        liz1 = snap(["enemy.field.family0"])["enemy.field.family0"]
        check("R3-S1 override: every Lizardman R3-S1 piece using the pens changes, the Entire-game mapping does not, the panel marks the override",
              game("usage:lizardman:bank0x36") == lg0 and lb1["has_override"] and sum(1 for k in liz1 if liz1[k] != liz0[k]) > 10
              and {p["pen"]: p["source"] for p in lb1["pens"]}[pa["pen"]] == "override",
              {"pieces_changed": sum(1 for k in liz1 if liz1[k] != liz0[k]), "of": len(liz1)})
        sv = c.js(JS_SPRITE_VS_SERVER)
        check("Lizardman preview after the R3-S1 override == server render (pixel-exact)", sv["ok"], sv)
        show_panel()
        c.shot(out / f"{tag}_04_lizardman_r3s1_override.png")
        stamp = c.js("window._famStamp=POL;true")
        c.js("[...document.querySelectorAll('#maptable .famacts button')].find(b=>/^Revert R3-S1 override/.test(b.textContent)).click();true")
        c.wait("!!(POL!==window._famStamp && WS.family && WS.family.pol===POL && WS.family.model)", 90, "revert applied")
        settle(1.5)
        liz2 = snap(["enemy.field.family0"])["enemy.field.family0"]
        check("Revert R3-S1 override → Lizardman pieces are byte-identical to the inherited state again (map, line, payload)",
              liz2 == liz0 and not model_bank()["has_override"])
        show_panel()
        c.shot(out / f"{tag}_05_lizardman_reverted.png")

        # ------------------------------------------------ 4. piece exception on the selected frame, then revert
        scope("component")
        codes = c.js("(()=>{const f=WS.family;return [...new Set([...document.querySelectorAll('#maptable .famaff')].map(x=>x.textContent))]})()")
        map_pen(pa["pen"], lb["line"], pb["index"])
        lb2 = model_bank()
        liz3 = snap(["enemy.field.family0"])["enemy.field.family0"]
        nexc = sum(1 for k in liz3 if liz3[k] != liz0[k])
        check("Piece exception: only the selected frame's Lizardman pieces change and are reported as exceptions",
              0 < nexc < 10 and len(lb2["exception_codes"]) == nexc and game("usage:lizardman:bank0x36") == lg0,
              {"pieces_changed": nexc, "exception_codes": lb2["exception_codes"], "affects": codes})
        show_panel()
        c.shot(out / f"{tag}_06_lizardman_piece_exception.png")
        stamp = c.js("window._famStamp=POL;true")
        c.js("[...document.querySelectorAll('#maptable .famacts button')].find(b=>/piece exceptions/.test(b.textContent)).click();true")
        c.wait("!!(POL!==window._famStamp && WS.family && WS.family.pol===POL && WS.family.model)", 90, "exception revert")
        settle(1.0)
        check("Reverting the piece exception restores the family mapping exactly", snap(["enemy.field.family0"])["enemy.field.family0"] == liz0
              and not model_bank()["exception_codes"])
        check("unrelated families and the existing Chimera R3-S1 override are unchanged by all edits",
              snap(UNREL) == unrel0 and game("usage:chimera:bank0x34") == chim_game0)

        # ------------------------------------------------ 5. build producer check in the panel
        select_family("player.rastan")
        c.js("[...document.querySelectorAll('#maptable .famacts button')].find(b=>b.textContent==='Check with build producer').click();true")
        c.wait("/Build producer accepts it|REJECTS|failed/.test((document.querySelector('#maptable .fampanel .vitem:not(.famlast)')||{}).textContent||'')", 120, "producer check")
        pt = c.js("document.querySelector('#maptable .fampanel .vitem:not(.famlast)').textContent")
        check("in-panel build producer check accepts the working copy; Rastan stays entirely on the game cells (0 overlay pieces)",
              "Build producer accepts it" in pt and "276 piece(s) use the game cell, 0 come from" in pt, pt[:300])
        show_panel()
        c.shot(out / f"{tag}_07_rastan_producer_check.png")

        # ------------------------------------------------ 6. save, reload, decisions persist
        facts["rastan_game_after"] = json.loads(game("object:player.rastan"))
        facts["rastan_r3_after"] = snap(["player.rastan"])["player.rastan"]
        c.js("document.querySelector('#save').click();true")
        c.wait("DIRTY===false", 120, "save")
        c.js("document.querySelector('#reload').click();true")
        c.wait(f"POL && POL.profile_id==='{COPY}' && isV2() && !DIRTY", 120, "reload")
        c.js("window.srpSelect('R1-S1')"); settle(1); c.js("window.srpSelect('R3-S1')")
        c.wait("WS.ready() && document.querySelectorAll('#list .row.sprow[data-use]').length>0", 180, "R3 after reload")
        check("Save → Reload: the Entire-game Rastan mapping and every inheriting R3-S1 Rastan piece persist; Lizardman is back to inherited",
              json.loads(game("object:player.rastan")) == facts["rastan_game_after"]
              and snap(["player.rastan"])["player.rastan"] == facts["rastan_r3_after"]
              and snap(["enemy.field.family0"])["enemy.field.family0"] == liz0)
        select_family("player.rastan")
        show_panel()
        c.shot(out / f"{tag}_08_rastan_after_save_reload.png")
        # compact window: the panel stays usable (table scrolls inside its own box)
        c.call("Emulation.setDeviceMetricsOverride", width=1280, height=720, deviceScaleFactor=1, mobile=False)
        settle(1.5)
        c.js("document.querySelector('#maptable').scrollIntoView();true")
        settle(0.5)
        check("1280×720: palette lines stay one row of 16 and the family table scrolls inside its own box",
              c.js("(()=>{const rows=[...document.querySelectorAll('#genlines .line')];return rows.length===4&&rows.every(r=>{const t=[...r.querySelectorAll('.sw')].map(s=>Math.round(s.getBoundingClientRect().top));return t.length===16&&t.every(v=>v===t[0])})})()")
              and c.js("document.querySelector('#center').scrollWidth<=document.querySelector('#center').clientWidth+1"))
        c.shot(out / "1280x720_09_rastan_family_panel_compact.png")
        facts["copy"] = COPY
    except Exception as e:
        log.append(f"ERROR {type(e).__name__}: {e}")
        try:
            c.shot(out / "ERROR_state.png")
            log.append("state: " + json.dumps(c.js("({scene:typeof ACTIVE_SCENE!=='undefined'?ACTIVE_SCENE:null,tab:TAB,status:document.querySelector('#status').textContent,"
                                                   "map:(document.querySelector('#maptable').innerText||'').slice(0,400)})")))
        except Exception as e2:
            log.append(f"(no error state: {e2})")
    finally:
        try:
            proc.terminate()
        except Exception:
            pass
    Path(args.result).write_text(json.dumps({"checks": checks, "log": log, "facts": facts}, indent=1), encoding="utf-8")
    return 0


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def run_producer(profile_path, td):
    td = Path(td); td.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([sys.executable, str(HERE / "gen_reindexed_pc090oj.py"), "--profile", str(profile_path),
                        "--out", str(td / "ed.bin"), "--manifest", str(td / "man.json"),
                        "--variants-inc", str(td / "v.inc"), "--variants-index", str(td / "vi.json")],
                       cwd=str(ROOT), capture_output=True, text=True)
    return r, (json.loads((td / "man.json").read_text()) if r.returncode == 0 else None), td


def orchestrate(args):
    from verify_progressive_editor_roundtrip import Client, free_port
    import sprite_family_authoring as F
    out = (Path(args.outdir) if getattr(args, 'outdir', None) else OUTDIR).resolve(); out.mkdir(parents=True, exist_ok=True)
    prod = ROOT / "analysis/graphics_optimizer/editor_policy" / (PROFILE + ".json")
    prod_sha0 = sha(prod)
    work = Path(tempfile.mkdtemp(prefix="p0313_ui_")); policy = work / "editor_policy"
    shutil.copytree(ROOT / "analysis/graphics_optimizer/editor_policy", policy)
    port = free_port()
    srv = subprocess.Popen([sys.executable, str(HERE / "server.py"), str(port)], cwd=str(HERE),
                           env=dict(os.environ, RASTAN_PALETTE_POLICY_DIR=str(policy)), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    cl = Client(port)
    extra = []

    def check(name, ok, detail=""):
        extra.append({"check": name, "pass": bool(ok), "detail": detail})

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
                        "--result", win(res), "--chrome", args.chrome], text=True)
        data = json.loads(res.read_text(encoding="utf-8")) if res.exists() else {"checks": [], "log": ["driver produced no result"], "facts": {}}
        saved = policy / (COPY + ".json")
        # ---- production sprite generator on the SAVED disposable copy (Makefile invocation, temp outputs)
        if saved.exists():
            base_r, base_m, _ = run_producer(prod, work / "prod_base")
            r, m, td = run_producer(saved, work / "prod_copy")
            ok = r.returncode == 0 and base_m is not None
            check("production generator gen_reindexed_pc090oj.py compiles the saved disposable copy", ok, (r.stdout or r.stderr).strip()[-300:])
            if ok:
                g = json.loads(saved.read_text())["usage_palette_mappings"]["object:player.rastan"]["index_map"]
                check("generator's game-level decision for Rastan is the edited Entire-game mapping",
                      m["usage_decisions"]["object:player.rastan"]["index_map"] == {k: v for k, v in sorted(g.items(), key=lambda kv: int(kv[0]))}
                      or m["usage_decisions"]["object:player.rastan"]["index_map"] == g,
                      {"pen2": g.get("2"), "pen10": g.get("10")})
                prof = json.loads(saved.read_text())
                keys = {(k["bank"], k["code"]) for k in m["r3s1"]["keys"]}
                rast = [prof["progressive"]["bindings"][b] for b in F._family_bids(prof, R3, "player.rastan", 0x33)]
                check("R3-S1 overlay: no Rastan piece needs an overlay entry — all 276 resolve to the edited game cells (offline inheritance, no duplicate payloads)",
                      not any((b["source_bank"], b["source_code"]) in keys for b in rast) and len(rast) == 276,
                      {"rastan_overlay_entries": sum((b["source_bank"], b["source_code"]) in keys for b in rast)})
                check("overlay size and payload count unchanged vs production (no per-area or redundant payloads introduced)",
                      m["r3s1"]["lookup_entries"] == base_m["r3s1"]["lookup_entries"] and m["r3s1"]["new_rom_payloads"] == base_m["r3s1"]["new_rom_payloads"],
                      {"copy": {k: m["r3s1"][k] for k in ("lookup_entries", "new_rom_payloads", "unique_pen_maps")},
                       "production": {k: base_m["r3s1"][k] for k in ("lookup_entries", "new_rom_payloads", "unique_pen_maps")}})
                # every compiled Rastan base cell equals the saved binding payload bytes (ROM bytes == authored decision)
                from profile_resolution import SourceGraphics
                gfx, region = SourceGraphics(), (td / "ed.bin").read_bytes()
                bad = [b["source_code"] for b in rast if region[b["source_code"] * 128:(b["source_code"] + 1) * 128] != gfx.compile(b)]
                check("every Rastan R3-S1 piece's indexed bytes == the generator's game cell for that code (byte-exact)", not bad, {"mismatch": bad[:8]})
        else:
            check("saved disposable copy exists", False, str(saved))
        # ---- server save guard: a game mapping edited through the legacy panels carries its inheritors
        lp = json.loads(saved.read_text()) if saved.exists() else None
        if lp:
            st, man = cl.get("/api/profiles")
            base = next(p for p in man["profiles"] if p["profile_id"] == COPY)["sha256"]
            work_copy = json.loads(json.dumps(lp))
            lz = work_copy["usage_palette_mappings"]["usage:lizardman:bank0x36"]["index_map"]
            a_, b_ = sorted(lz, key=int)[:2]
            lz[a_], lz[b_] = lz[b_], lz[a_]
            work_copy["_save"] = {"base_sha256": base, "operation": "manual"}
            st, resp = cl.post("/api/policy", work_copy)
            after = json.loads(saved.read_text())
            fam = [after["progressive"]["bindings"][b] for b in F._family_bids(after, R3, "enemy.field.family0", 0x36)]
            follows = all(b["index_map"].get(a_) == lz[a_] for b in fam if int(a_) in b["opaque_pens"])
            check("legacy-panel Entire-game edit (Lizardman) on save carries every inheriting R3-S1 Lizardman piece (server save guard)",
                  st == 200 and resp.get("propagated") and follows and F.family_model(after, R3, "enemy.field.family0")["banks"][0]["has_override"] is False,
                  {"status": st, "propagated": resp.get("propagated"), "error": resp.get("error")})
        check("production Test_3_0.json is byte-identical before and after the run", sha(prod) == prod_sha0, prod_sha0[:16])
    finally:
        srv.terminate()
        try:
            srv.wait(10)
        except subprocess.TimeoutExpired:
            srv.kill()
        shutil.rmtree(work, ignore_errors=True)
    data["checks"] = data["checks"] + extra
    npass = sum(c["pass"] for c in data["checks"])
    data.update({"tool": "verify_family_authoring.py", "promt": "PROMT-ID-0313", "profile": PROFILE,
                 "production_profile_sha256": prod_sha0,
                 "policy": "disposable copy of analysis/graphics_optimizer/editor_policy (deleted after the run)",
                 "summary": f"{npass}/{len(data['checks'])} checks pass"})
    (out / "results.json").write_text(json.dumps(data, indent=1) + "\n")
    print("\n".join(data["log"]))
    for c in extra:
        print(("PASS " if c["pass"] else "FAIL ") + c["check"] + (" — " + json.dumps(c["detail"])[:300] if c["detail"] != "" else ""))
    print(data["summary"]); print("screenshots:", out)
    ok = data["checks"] and npass == len(data["checks"]) and not any(l.startswith("ERROR") for l in data["log"])
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--driver", action="store_true")
    ap.add_argument("--url"); ap.add_argument("--out"); ap.add_argument("--result")
    ap.add_argument("--chrome", default=CHROME_DEFAULT)
    ap.add_argument("--outdir", help="evidence folder (default: the PROMT folder; use another to keep its evidence)")
    a = ap.parse_args()
    return driver(a) if a.driver else orchestrate(a)


if __name__ == "__main__":
    raise SystemExit(main())
