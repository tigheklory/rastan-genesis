#!/usr/bin/env python3
"""PROMT-ID-0315 real-browser verification: authoring previously UNMAPPED sprite families through the normal
v0.9.0 sprite editor, then compiling the saved result with the real production sprite generator.

Disposable copy of editor_policy/ + headless Windows Chrome (same harness as 0312/0313).  Demonstrated:
  * Falling water (hazard.r3.01fc, bank $3F)  — closest-colour start (provisional), a pen authored in the draft,
    Add (all 23 frames at once), a family-level edit after adding, Approve.
  * Skeleton (enemy.field.family6, bank $38)  — ordinary enemy, same flow.
  * Four-armed insect (enemy.field.family3)    — explicit inheritance of its game mapping (decided, no approval).
Checks multiple frames pixel-exact against the server render, the in-panel build-producer check, Save/Reload,
then (orchestrator) runs gen_reindexed_pc090oj.py on the saved copy and verifies every emitted overlay cell's
bytes and palette line for the new families, that every pre-existing mapping is unchanged, and that the
production Test_3_0.json is byte-identical.

    python3 tools/graphics_editor/verify_unmapped_authoring.py
        -> analysis/graphics_optimizer/palette_composer_unmapped_0315/*.png + results.json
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
from verify_family_authoring import JS_SPRITE_VS_SERVER, sha, run_producer  # noqa: E402

PROFILE = "Test_3_0"
COPY = "unm0315_disposable"
R3 = "PAL-R3-S1-PLANEA-OUTDOOR"
OUTDIR = ROOT / "analysis/graphics_optimizer/palette_composer_unmapped_0315"
WATER, SKEL, INSECT = "hazard.r3.01fc", "enemy.field.family6", "enemy.field.family3"


def driver(args):
    import socket
    import urllib.request
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    udd = tempfile.mkdtemp(prefix="p0315_chrome_")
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

        def show_panel():
            c.js("(()=>{const C=document.querySelector('#center'),p=document.querySelector('#maptable .fampanel');if(C&&p)C.scrollTop+=p.getBoundingClientRect().top-C.getBoundingClientRect().top-330;return true})()")
            settle(0.4)

        def fam_keys(use):
            return c.js(f"Object.keys(POL.progressive.scenes['{R3}'].sprite_assignments).filter(k=>k.split(':')[1]==='{use}').length")

        def statuses(use):
            return c.js(f"""(()=>{{const sc=POL.progressive.scenes['{R3}'],B=POL.progressive.bindings,s={{}};const u=new Set();
                Object.entries(sc.sprite_assignments).filter(([k])=>k.split(':')[1]==='{use}').forEach(([k,ps])=>ps.forEach(p=>u.add(p.binding)));
                [...u].forEach(b=>s[B[b].status]=(s[B[b].status]||0)+1);return s}})()""")

        def select_unmapped(use):
            c.wait(f"!!document.querySelector('#list .row.unmapped[data-use=\"{use}\"]')", 90, use + " unmapped row")
            c.js(f"document.querySelector('#list .row.unmapped[data-use=\"{use}\"]').click();true")
            c.wait(f"!!(WS.selected && WS.selected.split(':')[1]==='{use}' && document.querySelectorAll('#previews canvas').length===2 && WS.family && WS.family.model && WS.family.model.unmapped && document.querySelector('#maptable .famstart'))", 90, use + " panel")
            settle(1.2)

        def choose(oid):
            c.js(f"(()=>{{const s=document.querySelector('#maptable .famstart');s.value='{oid}';s.dispatchEvent(new Event('change'));return true}})()")
            c.wait("!!document.querySelector('#maptable button[data-act=\"add\"]:not([disabled])')", 20, "start chosen")
            settle(0.8)

        def click_pen_to(pen, line, ix):
            c.js(f"document.querySelector('#maptable .famtr[data-pen=\"{pen}\"]').click();true")
            c.wait(f"!!(WS.source && WS.source.pen==={pen})", 10, "pen")
            c.js(f"document.querySelector('#genlines .sw[data-slot=\"{line}/{ix}\"]').click();true")
            settle(1.0)

        def add(use):
            c.js("window._famStamp=POL;document.querySelector('#maptable button[data-act=\"add\"]').click();true")
            c.wait(f"!!(POL!==window._famStamp && WS.family && WS.family.pol===POL && WS.family.model && !WS.family.model.unmapped && WS.family.use==='{use}')", 120, "added")
            c.wait("WS.ready() && document.querySelectorAll('#previews canvas').length===2", 60, "re-resolve")
            settle(1.5)

        def draft():
            return c.js("(()=>{const f=WS.family,b=f.model.banks.find(x=>x.bank===f.bank);return {line:b.line,map:Object.fromEntries(b.pens.map(p=>[p.pen,p.index]))}})()")

        def next_frames(n):
            before = c.js("WS.selected")
            for _ in range(n):
                c.js("[...document.querySelectorAll('#list .framebrowser button')].find(b=>b.textContent.includes('Next')).click();true")
                settle(0.4)
            c.wait(f"WS.selected && WS.selected!=='{before}' && document.querySelectorAll('#previews canvas').length===2", 30, "next frame")
            settle(1.0)

        c.call("Emulation.setDeviceMetricsOverride", width=1920, height=1080, deviceScaleFactor=1, mobile=False)
        c.call("Page.navigate", url=args.url)
        c.wait("document.readyState==='complete' && typeof POL!=='undefined' && POL && O && window.WS", 180, "boot")
        c.js("window.alert=()=>{};window.confirm=()=>true;try{localStorage.clear()}catch(e){};true")
        c.wait(f"[...document.querySelectorAll('#profile option')].some(o=>o.value==='{PROFILE}')", 60, "profiles")
        c.js(f"(()=>{{const s=document.querySelector('#profile');s.value='{PROFILE}';s.dispatchEvent(new Event('change'));return true}})()")
        c.wait(f"POL && POL.profile_id==='{PROFILE}' && isV2()", 120, "Test 3.0 load")
        c.js(f"(()=>{{document.querySelector('#newprofile').value='{COPY}';document.querySelector('#branch').click();return true}})()")
        c.wait(f"POL && POL.profile_id==='{COPY}' && isV2() && !(POL._v2&&POL._v2.read_only)", 120, "editable copy")
        c.wait("document.querySelectorAll('.srp-cell').length>0", 60, "stage cells")
        c.js("window.srpSelect('R3-S1')")
        c.wait(f"ACTIVE_SCENE==='{R3}' && WS.active() && WS.ready() && document.querySelectorAll('#list .row.sprow[data-use]').length>0", 180, "R3-S1")
        settle(2)
        snap0 = c.js("JSON.stringify([POL.progressive.bindings,POL.usage_palette_mappings])")
        keys0 = c.js(f"Object.keys(POL.progressive.scenes['{R3}'].sprite_assignments).sort()")
        rows = c.js("[...document.querySelectorAll('#list .row.unmapped')].map(r=>[r.dataset.use,r.querySelector('.nm').textContent])")
        want = {WATER, SKEL, "enemy.field.family11", "hazard.r3.00f4", "hazard.r3.09ea", "enemy.flying_demon.type9"}
        check("R3-S1 list shows confirmed unmapped families as ordinary rows with names (all six representative families present)",
              want <= {u for u, _ in rows} and dict(rows)[WATER].startswith("Falling water") and dict(rows)[SKEL].startswith("Skeleton"),
              {"unmapped_rows": len(rows), "names": [n for _, n in rows][:12]})
        thumbs = c.js("""[...document.querySelectorAll('#list .row.unmapped .thumb canvas')].slice(0,6).map(cv=>{const D=cv.getContext('2d').getImageData(0,0,cv.width,cv.height).data;const s=new Set();for(let i=0;i<D.length;i+=4)s.add(D[i]+','+D[i+1]+','+D[i+2]);return s.size})""")
        check("unmapped rows carry actual decoded thumbnails (arcade colours, not placeholders)", thumbs and min(thumbs) > 2, thumbs)

        # ------------------------------------------------ Falling water
        select_unmapped(WATER)
        nkeys = c.js(f"WS.family.model.facings")
        vb = c.js("(()=>{const s=document.querySelector('#list .framebrowser .fbsel');return s?s.options.length:0})()")
        sc = c.js("(()=>{const b=WS.family.model.banks[0];return Object.fromEntries(b.scopes.map(s=>[s.id,s.available]))})()")
        check("Falling water opens in the same sprite editor: arcade+Genesis previews, frame browser with every decoded frame, scope bar (only R3-S1 offered)",
              vb == nkeys == 23 and sc == {"game": False, "round": False, "subround": True, "area": False, "component": False}, {"frames": vb, "scopes": sc})
        opts = c.js("[...document.querySelector('#maptable .famstart').options].map(o=>[o.value,o.disabled,o.textContent])")
        check("starting-mapping choices are explicit; nothing is preselected or auto-approved",
              opts[0][0] == "" and c.js("document.querySelector('#maptable .famstart').value") == "" and
              c.js("!!document.querySelector('#maptable button[data-act=\"add\"][disabled]')"), opts)
        show_panel()
        c.shot(out / "1920x1080_01_falling_water_unmapped.png")
        choose("closest:0")
        d0 = draft()
        pens = sorted(d0["map"], key=int)
        pa, pb = pens[0], pens[1]
        click_pen_to(int(pa), d0["line"], d0["map"][pb])
        d1 = draft()
        check("authoring before adding: picking a pen and a palette entry edits the family draft (swap keeps pens distinct)",
              d1["map"][pa] == d0["map"][pb] and d1["map"][pb] == d0["map"][pa], {"before": d0, "after": d1})
        hdr = c.js("[...document.querySelectorAll('#maptable .famth span')].map(s=>s.textContent)")
        check("ΔE00 / ΔL / closest perceptual / closest lightness / RGB-hex columns are present for the unmapped family",
              hdr[:8] == ["Pen", "Arcade", "Genesis", "ΔE00", "ΔL", "Closest perceptual", "Closest lightness", "Mapping from"]
              and c.js("/ΔE \\d/.test(document.querySelector('#maptable .famtbl').innerText) && /#[0-9A-F]{6}/.test(document.querySelector('#maptable .famtbl').innerText)"))
        c.shot(out / "1920x1080_02_falling_water_draft.png")
        add(WATER)
        st = statuses(WATER)
        check("Add creates the whole family at once: 23 frames assigned, 40 piece bindings, all provisional (proposal not auto-approved)",
              fam_keys(WATER) == 23 and st == {"provisional": 40}, {"frames": fam_keys(WATER), "statuses": st})
        fb = c.js("(()=>{const b=WS.family.model.banks[0];return {line:b.line,map:Object.fromEntries(b.pens.map(p=>[p.pen,p.index]))}})()")
        check("the added family carries exactly the authored draft (line + every pen)", fb == {"line": d1["line"], "map": {k: v for k, v in d1["map"].items()}}, fb)
        sv = c.js(JS_SPRITE_VS_SERVER)
        check("Falling water Genesis preview == server render of the working copy (pixel-exact)", sv["ok"], sv)
        next_frames(6)
        sv2 = c.js(JS_SPRITE_VS_SERVER)
        check("another Falling water frame is mapped and pixel-exact too", sv2["ok"] and "hazard.r3.01fc" in sv2["key"], sv2)
        c.shot(out / "1920x1080_03_falling_water_added.png")
        # family-level edit after adding (normal v0.8 tools) then approve
        m1 = c.js("(()=>{const b=WS.family.model.banks[0];return Object.fromEntries(b.pens.map(p=>[p.pen,p.index]))})()")
        pc_, pd_ = sorted(m1, key=int)[2], sorted(m1, key=int)[3]
        c.js("window._famStamp=POL;true")
        c.js(f"document.querySelector('#maptable .famtr[data-pen=\"{pc_}\"]').click();true")
        c.js(f"document.querySelector('#genlines .sw[data-slot=\"{fb['line']}/{m1[pd_]}\"]').click();true")
        c.wait("!!(POL!==window._famStamp && WS.family && WS.family.pol===POL && WS.family.model)", 90, "family edit")
        settle(1.2)
        m2 = c.js("(()=>{const b=WS.family.model.banks[0];return Object.fromEntries(b.pens.map(p=>[p.pen,p.index]))})()")
        check("after adding, a palette click remaps the pen for the whole family (all frames) — same tool as mapped families",
              m2[pc_] == m1[pd_] and m2[pd_] == m1[pc_], c.js("document.querySelector('#status').textContent"))
        c.js("window._famStamp=POL;document.querySelector('#maptable button[data-act=\"approve\"]').click();true")
        c.wait("!!(POL!==window._famStamp && WS.family && WS.family.pol===POL && WS.family.model)", 90, "approve")
        settle(1.0)
        check("Approve marks the Falling water mapping decided (explicit approval by the author)", statuses(WATER) == {"decided": 40}, statuses(WATER))
        c.js("[...document.querySelectorAll('#maptable .famacts button')].find(b=>b.textContent==='Check with build producer').click();true")
        c.wait("/Build producer accepts it|REJECTS|failed/.test((document.querySelector('#maptable .fampanel .vitem:not(.famlast)')||{}).textContent||'')", 120, "producer")
        pt = c.js("document.querySelector('#maptable .fampanel .vitem:not(.famlast)').textContent")
        check("in-panel build producer check: Falling water compiles, all 40 pieces come from the R3-S1 overlay",
              "Build producer accepts it" in pt and "0 piece(s) use the game cell, 40 come from" in pt, pt[:240])
        show_panel()
        c.shot(out / "1920x1080_04_falling_water_approved_producer.png")
        facts["water"] = {"line": fb["line"], "map": m2}

        # ------------------------------------------------ Skeleton (ordinary enemy)
        select_unmapped(SKEL)
        choose("closest:0")
        c.shot(out / "1920x1080_05_skeleton_draft.png")
        add(SKEL)
        check("Skeleton added: 22 frames, 88 pieces, provisional", fam_keys(SKEL) == 22 and statuses(SKEL) == {"provisional": 88}, statuses(SKEL))
        next_frames(4)
        sv = c.js(JS_SPRITE_VS_SERVER)
        check("Skeleton frame pixel-exact vs server render", sv["ok"], sv)
        c.js("window._famStamp=POL;document.querySelector('#maptable button[data-act=\"approve\"]').click();true")
        c.wait("!!(POL!==window._famStamp && WS.family && WS.family.pol===POL && WS.family.model)", 90, "approve skel")
        settle(1.0)
        check("Skeleton approved", statuses(SKEL) == {"decided": 88}, statuses(SKEL))
        show_panel()
        c.shot(out / "1920x1080_06_skeleton_added_approved.png")
        facts["skeleton_line"] = c.js("WS.family.model.banks[0].line")

        # ------------------------------------------------ explicit inheritance (Four-armed insect)
        select_unmapped(INSECT)
        choose("game:usage:four_armed_insect:bank0x3A")
        add(INSECT)
        gm = c.js("POL.usage_palette_mappings['usage:four_armed_insect:bank0x3A']")
        ib = c.js("(()=>{const b=WS.family.model.banks[0];return {line:b.line,map:Object.fromEntries(b.pens.map(p=>[p.pen,p.index]))}})()")
        check("explicitly inheriting an existing game mapping (Four-armed insect) adds it as decided with exactly that mapping",
              statuses(INSECT) == {"decided": 91} and ib["line"] == gm["line"] and all(gm["index_map"][k] == v for k, v in ib["map"].items()), statuses(INSECT))
        show_panel()
        c.shot(out / "1920x1080_07_insect_inherited.png")
        # ------------------------------------------------ unrelated unchanged, save, reload
        same = c.js(f"""(()=>{{const [B0,U0]=JSON.parse({json.dumps(snap0)});const B=POL.progressive.bindings;
            return {{bindings:Object.keys(B0).every(k=>JSON.stringify(B0[k])===JSON.stringify(B[k])),usage:JSON.stringify(U0)===JSON.stringify(POL.usage_palette_mappings)}}}})()""")
        k1 = c.js(f"Object.keys(POL.progressive.scenes['{R3}'].sprite_assignments)")
        check("every pre-existing binding, game mapping and frame assignment is unchanged (only the three new families were added)",
              same["bindings"] and same["usage"] and set(keys0) <= set(k1) and
              {k.split(':')[1] for k in set(k1) - set(keys0)} == {WATER, SKEL, INSECT}, same)
        c.js("document.querySelector('#save').click();true")
        c.wait("DIRTY===false", 120, "save")
        c.js("document.querySelector('#reload').click();true")
        c.wait(f"POL && POL.profile_id==='{COPY}' && isV2() && !DIRTY", 120, "reload")
        c.js("window.srpSelect('R1-S1')"); settle(1); c.js("window.srpSelect('R3-S1')")
        c.wait("WS.ready() && document.querySelectorAll('#list .row.sprow[data-use]').length>0", 180, "R3 after reload")
        settle(2)
        check("Save → Reload: the three families are mapped Test 3.0 families (no longer listed as unmapped) with their decisions",
              fam_keys(WATER) == 23 and fam_keys(SKEL) == 22 and statuses(WATER) == {"decided": 40}
              and c.js(f"!document.querySelector('#list .row.unmapped[data-use=\"{WATER}\"]') && !!document.querySelector('#list .row[data-use=\"{WATER}\"]:not(.unmapped)')"))
        c.js(f"document.querySelector('#list .row[data-use=\"{WATER}\"]').click();true")
        c.wait(f"!!(WS.family && WS.family.use==='{WATER}' && WS.family.model && !WS.family.model.unmapped && document.querySelector('#maptable .fampanel'))", 90, "water after reload")
        settle(1.5)
        check("after reload the Falling water family mapping equals what was authored", c.js("(()=>{const b=WS.family.model.banks[0];return JSON.stringify(Object.fromEntries(b.pens.map(p=>[p.pen,p.index])))})()") == json.dumps(facts["water"]["map"], separators=(",", ":")))
        show_panel()
        c.shot(out / "1920x1080_08_after_save_reload.png")
    except Exception as e:
        log.append(f"ERROR {type(e).__name__}: {e}")
        try:
            c.shot(out / "ERROR_state.png")
            log.append("state: " + json.dumps(c.js("({status:document.querySelector('#status').textContent,map:(document.querySelector('#maptable').innerText||'').slice(0,500)})")))
        except Exception as e2:
            log.append(f"(no error state: {e2})")
    finally:
        try:
            proc.terminate()
        except Exception:
            pass
    Path(args.result).write_text(json.dumps({"checks": checks, "log": log, "facts": facts}, indent=1), encoding="utf-8")
    return 0


def orchestrate(args):
    from verify_progressive_editor_roundtrip import Client, free_port
    import sprite_family_authoring as F
    from profile_resolution import SourceGraphics
    out = (Path(args.outdir) if getattr(args, 'outdir', None) else OUTDIR).resolve(); out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    prod = ROOT / "analysis/graphics_optimizer/editor_policy" / (PROFILE + ".json")
    prod_sha0 = sha(prod)
    work = Path(tempfile.mkdtemp(prefix="p0315_ui_")); policy = work / "editor_policy"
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
        if saved.exists():
            base_r, base_m, _ = run_producer(prod, work / "prod_base")
            r, m, td = run_producer(saved, work / "prod_copy")
            ok = r.returncode == 0 and base_m is not None
            check("production generator gen_reindexed_pc090oj.py compiles the saved copy with the new families", ok, (r.stdout or r.stderr).strip()[-300:])
            if ok:
                prof = json.loads(saved.read_text())
                region = (td / "ed.bin").read_bytes()
                keys = {(k["bank"], k["code"]): k for k in m["r3s1"]["keys"]}
                gfx = SourceGraphics()
                for use, bank in ((WATER, 0x3F), (SKEL, 0x38), (INSECT, 0x3A)):
                    bs = [prof["progressive"]["bindings"][b] for b in F._family_bids(prof, R3, use, bank)]
                    miss = [hex(b["source_code"]) for b in bs if (bank, b["source_code"]) not in keys
                            and region[b["source_code"] * 128:(b["source_code"] + 1) * 128] != gfx.compile(b)]
                    badline = [hex(b["source_code"]) for b in bs if (bank, b["source_code"]) in keys and keys[(bank, b["source_code"])]["line"] != b["line"]]
                    badbytes = [hex(b["source_code"]) for b in bs if (bank, b["source_code"]) in keys
                                and region[keys[(bank, b["source_code"])]["region_cell"] * 128:(keys[(bank, b["source_code"])]["region_cell"] + 1) * 128] != gfx.compile(b)]
                    n_overlay = sum((bank, b["source_code"]) in keys for b in bs)
                    check(f"{use}: every piece is emitted — overlay cell bytes == authored indexed payload and SAT palette line == authored line",
                          bs and not miss and not badline and not badbytes,
                          {"pieces": len(bs), "overlay_entries": n_overlay, "line": sorted({b['line'] for b in bs}), "missing": miss[:5], "bad_line": badline[:5], "bad_bytes": badbytes[:5]})
                base_keys = {(k["bank"], k["code"]): k["line"] for k in base_m["r3s1"]["keys"]}
                check("every overlay entry that existed in production keeps its palette line (unrelated mappings unchanged)",
                      all(keys.get(k, {}).get("line") == v for k, v in base_keys.items()),
                      {"production_entries": len(base_keys), "copy_entries": len(keys),
                       "new_rom_payloads": [base_m["r3s1"]["new_rom_payloads"], m["r3s1"]["new_rom_payloads"]]})
                legacy_same = m["usage_decisions"] == base_m["usage_decisions"]
                check("game-level (R1/R2) sprite decisions are byte-identical to production", legacy_same)
        else:
            check("saved disposable copy exists", False, str(saved))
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
    data.update({"tool": "verify_unmapped_authoring.py", "promt": "PROMT-ID-0315", "profile": PROFILE,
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
