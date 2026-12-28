#!/usr/bin/env python3
"""PROMT-ID-0333 real-browser verification: subround-local (stage-only) sprite mapping in the Palette Composer
family editor (v0.13.0), first case R3-S2.

Disposable copy of editor_policy/, a branched copy of Test 3.0, headless Windows Chrome (same harness as
0312-0326).  Production profiles must be byte-identical afterwards.

  1  R3-S2 Green Sword Knight (proven in R3-S2): "R3-S2 only" scope, Map family -> closest colours on Line 1
     (existing colours only).  Stored in context_policies[PAL-R3-S2-PLANEA-CASTLE].usage_palette_mappings,
     stamped authored_pending_native_producer; the game mapping is untouched.
  2  Every frame of the family uses the same local mapping; the Genesis preview shows the mapped colours.
  3  Inheritance: Reward Kind 04 (shared, game mapping on Line 0) inherits until edited; one manual pen edit
     creates a copy-on-write override (other pens inherited), then Map -> closest on Line 3.
  4  Other subrounds unchanged: R1-S1 / R3-S3 still resolve the game mapping (UI + preview), R3-S1 (Test 3.0
     bindings) and Rastan do not offer the stage-only scope.
  5  Undo / Redo / Save / Reload; Revert to game mapping.
  6  Offline: validate_v2 on the saved profile, legacy_effective per stage, and the REAL production sprite
     generator (gen_reindexed_pc090oj) gives byte-identical output -> the current ROM does not consume the
     local mapping (pending native producer support), and the production profiles are byte-identical.

    python3 tools/graphics_editor/verify_subround_sprite_mapping.py
        -> analysis/graphics_optimizer/palette_composer_subround_sprite_0333/*.png + results.json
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
COPY = "sr0333_disposable"
OUTDIR = ROOT / "analysis/graphics_optimizer/palette_composer_subround_sprite_0333"
R3S2 = "PAL-R3-S2-PLANEA-CASTLE"
KNIGHT = "object:castle.green_sword_knight.r3.n3"
KIND04 = "object:item.reward.kind04"
STATUS = "authored_pending_native_producer"

# expected Genesis preview palette (same rule as app.js renderPreviews) vs the palette the preview image requested
JS_PREVIEW = r"""JSON.stringify((()=>{const im=[...document.querySelectorAll('#previews img.pimg')].find(i=>/target=/.test(i.src));if(!im||!U)return null;
 const req=JSON.parse(decodeURIComponent(new URL(im.src).searchParams.get('target')));const map=UM()[MK(U)];const exp=[[0,0,0]];for(let i=1;i<16;i++)exp[i]=[60,60,72];
 U.used_colors.forEach(c=>{let rgb=c.genesis_rgb8;if(map&&map.index_map[c.src_index]!=null){const g=cramToRGB(effCramAt(map.line,map.index_map[c.src_index]));if(g)rgb=g;}exp[c.src_index]=rgb;});
 return {usage:U.usage_id,key:MK(U),match:JSON.stringify(req)===JSON.stringify(exp),line:map?map.line:null,req}})())"""
JS_STATE = """JSON.stringify((()=>{const cp=(POL.context_policies||{})['%s']||{};return {local:cp.usage_palette_mappings||null,root:{knight:POL.usage_palette_mappings['%s']||null,kind04:POL.usage_palette_mappings['%s']||null}}})())""" % (R3S2, KNIGHT, KIND04)
CANON = "(function canon(v){if(Array.isArray(v))return '['+v.map(canon).join(',')+']';if(v&&typeof v==='object')return '{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canon(v[k])).join(',')+'}';return JSON.stringify(v)})"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def driver(args):
    import socket
    import urllib.request
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    udd = tempfile.mkdtemp(prefix="p0333_chrome_")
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

        def stage(sr, scene):
            c.js(f"window.srpSelect('{sr}');true")
            c.wait(f"ACTIVE_SCENE==='{scene}'", 90, sr); settle(1.5)
            if TAB_OBJECTS[0]:
                c.wait("!!document.querySelector('#list .row.sprow')", 60, "sprite rows")

        def pick(key, research=False):
            """Click the family's row in the sprite list (the real UI path)."""
            if research:
                c.js("(()=>{const b=[...document.querySelectorAll('#list .groupbar button')].find(b=>b.textContent==='All sprites');if(b&&!b.classList.contains('on'))b.click();return true})()"); settle(1.0)
            ok = c.js(f"""(()=>{{const rows=[...document.querySelectorAll('#list .row.sprow')];
              for(const r of rows){{const before=U;r.click();if(U&&MK(U)==='{key}')return true;}}return false}})()""")
            settle(1.0)
            c.wait("!!document.querySelector('#uscope') && !!document.querySelector('#previews img.pimg')", 60, "family panel")
            settle(1.0)
            return ok

        def scope(id_):
            c.js(f"document.querySelector('#uscope button[data-uscope={id_}]').click();true"); settle(0.8)

        def preview():
            c.wait("(()=>{const im=[...document.querySelectorAll('#previews img.pimg')].find(i=>/target=/.test(i.src));return !!(im&&im.complete)})()", 60, "preview")
            return J(JS_PREVIEW)

        TAB_OBJECTS = [False]
        c.call("Emulation.setDeviceMetricsOverride", width=1920, height=1080, deviceScaleFactor=1, mobile=False)
        c.call("Page.navigate", url=args.url)
        c.wait("document.readyState==='complete' && typeof POL!=='undefined' && POL && O && window.WS && window.LAUTH", 180, "boot")
        c.js("window._errs=[];window.addEventListener('error',e=>_errs.push(e.message+' @ '+((e.error&&e.error.stack)||'').slice(0,300)));window.addEventListener('unhandledrejection',e=>_errs.push(String(e.reason)+' @ '+((e.reason&&e.reason.stack)||'').slice(0,400)));"
             "window.alert=m=>{(window._alerts=window._alerts||[]).push(String(m))};window.confirm=()=>true;try{localStorage.clear()}catch(e){};true")
        c.wait(f"[...document.querySelectorAll('#profile option')].some(o=>o.value==='{PROFILE}')", 60, "profiles")
        set_sel("#profile", PROFILE)
        c.wait(f"POL && POL.profile_id==='{PROFILE}' && isV2()", 120, "Test 3.0 load")
        c.js(f"(()=>{{document.querySelector('#newprofile').value='{COPY}';document.querySelector('#branch').click();return true}})()")
        c.wait(f"POL && POL.profile_id==='{COPY}' && isV2() && !(POL._v2&&POL._v2.read_only)", 120, "editable copy")
        c.wait("document.querySelectorAll('.srp-cell').length>0", 60, "stage cells")
        c.js("document.documentElement.style.setProperty('--left-w','470px');true")
        check("editor is v0.13.0 or later", c.js("document.querySelector('#appver').textContent") in ("v0.13.0", "v0.14.0", "v0.15.0", "v0.16.0", "v0.17.0", "v0.18.0", "v0.19.0", "v0.19.1", "v0.19.2", "v0.19.3", "v0.20.0", "v0.21.0", "v0.22.0"))
        root0 = c.js(f"{CANON}(POL.usage_palette_mappings)")
        bind0 = c.js(f"{CANON}(POL.progressive)")
        r1ctx0 = c.js(f"{CANON}(Object.fromEntries(Object.entries(POL.context_policies||{{}}).filter(([k])=>k!=='{R3S2}')))")

        # ================================================= 1: R3-S2 knight -> R3-S2 only -> closest existing colours on Line 1
        tab("objects"); TAB_OBJECTS[0] = True
        stage("R3-S2", R3S2)
        ok = pick(KNIGHT)
        bar = J("JSON.stringify([...document.querySelectorAll('#uscope button')].map(b=>[b.dataset.uscope,b.textContent,b.disabled,b.classList.contains('on')]))")
        check("R3-S2 Green Sword Knight: the family panel offers 'Entire game' (selected) and 'R3-S2 only'", ok and bar[0][3] and bar[1][1] == "R3-S2 only" and not bar[1][2], bar)
        scope("local")
        note0 = c.js("document.querySelector('#uscopenote').textContent")
        shot("01_r3s2_knight_local_scope_inherits")
        c.js("document.querySelector('#uscope button[data-act=uclosest][data-line=\"1\"]').click();true"); settle(1.5)
        st = J(JS_STATE)
        lm = (st["local"] or {}).get(KNIGHT)
        used = J("JSON.stringify(U.used_colors.filter(c=>c.src_index>0).map(c=>c.src_index))")
        words = J("JSON.stringify([...Array(16)].map((_,i)=>effCramAt(1,i)))")
        vals = list((lm or {}).get("index_map", {}).values())
        check("Map family → closest colours on Line 1 creates ONE R3-S2-only mapping (context_policies[%s]) on Line 1, stamped %s, covering every opaque pen with distinct EXISTING colours; the game mapping is untouched" % (R3S2, STATUS),
              "Inherits the game mapping" in note0 and lm and lm["line"] == 1 and lm.get("status") == STATUS
              and sorted(int(k) for k in lm["index_map"]) == sorted(used) and len(set(vals)) == len(vals)
              and all(words[v] is not None and v > 0 for v in vals) and st["root"]["knight"] is None
              and c.js(f"{CANON}(POL.usage_palette_mappings)") == root0,
              {"note_before": note0, "local": lm, "pens": used})
        facts["knight_local"] = lm
        # ================================================= 2: every frame uses it; Genesis preview updates
        frames = []
        pv = preview(); frames.append(pv)
        shot("02_r3s2_knight_local_line1_preview")
        n = c.js("(()=>{const s=document.querySelector('#list .framebrowser .fbsel');return s?s.options.length:1})()")
        for i in (1, max(2, n // 2), n - 1):
            if i >= n:
                continue
            c.js(f"(()=>{{const s=document.querySelector('#list .framebrowser .fbsel');s.value='{i}';s.dispatchEvent(new Event('change'));return true}})()")
            settle(1.2)
            frames.append(preview())
        cats = c.js("[...document.querySelectorAll('#list .framebrowser .fbcat button')].length")
        if cats > 1:   # another frame category (other states/facings of the family)
            c.js("[...document.querySelectorAll('#list .framebrowser .fbcat button')][1].click();true"); settle(1.5)
            frames.append(preview())
        shot("03_r3s2_knight_other_frame")
        note1 = c.js("document.querySelector('#uscopenote').textContent")
        check("every browsed frame of the family (%d checked, %d frames, %d categories) resolves the same R3-S2 mapping and the Genesis preview requests exactly the mapped Line-1 colours; the panel labels it pending native producer support" % (len(frames), n, cats),
              all(f and f["match"] and f["key"] == KNIGHT and f["line"] == 1 for f in frames) and len({f["usage"] for f in frames}) >= 2
              and "pending native producer" in note1,
              {"frames": [(f or {}).get("usage") for f in frames], "match": [(f or {}).get("match") for f in frames], "note": note1})

        # ================================================= 3: Reward Kind 04 — inherit, copy-on-write pen edit, closest Line 3
        pick(KIND04, research=False) or pick(KIND04, research=True)
        scope("local")
        g = J(f"JSON.stringify(POL.usage_palette_mappings['{KIND04}'])")
        inh = J(JS_PREVIEW)
        note2 = c.js("document.querySelector('#uscopenote').textContent")
        st = J(JS_STATE)
        check("Reward Kind 04 in R3-S2 'R3-S2 only' inherits the game mapping (Line %s) until edited — no override is stored by selecting the scope" % g["line"],
              "Inherits the game mapping (Line %d)" % g["line"] in note2 and not (st["local"] or {}).get(KIND04) and inh["match"] and inh["line"] == g["line"],
              {"note": note2})
        # one manual pen edit through the normal click-to-map path: source colour -> another existing entry on the same line
        pen = sorted(g["index_map"], key=int)[0]
        taken = set(g["index_map"].values())
        lw = J(f"JSON.stringify([...Array(16)].map((_,i)=>effCramAt({g['line']},i)))")
        dest = next(i for i in range(1, 16) if lw[i] is not None and i not in taken)
        c.js(f"(()=>{{SRC=U.used_colors.find(c=>c.src_index==={int(pen)});TGT={{line:{g['line']},index:{dest}}};mapSrcToTarget();return true}})()"); settle(1.2)
        st = J(JS_STATE)
        k4 = (st["local"] or {}).get(KIND04) or {}
        exp = dict(g["index_map"]); exp[pen] = dest
        check("one manual pen edit at the R3-S2 scope creates a copy-on-write override: pen %s → L%d:%d, every other pen still equals the inherited game value; the game mapping is unchanged" % (pen, g["line"], dest),
              k4.get("index_map") == exp and k4.get("line") == g["line"] and k4.get("status") == STATUS and st["root"]["kind04"] == g,
              {"local": k4, "game": g})
        c.js("document.querySelector('#uscope button[data-act=uclosest][data-line=\"3\"]').click();true"); settle(1.5)
        st = J(JS_STATE); k4 = (st["local"] or {}).get(KIND04) or {}
        pv4 = preview()
        shot("04_r3s2_kind04_local_line3")
        check("Map family → closest colours on Line 3 moves Kind 04's R3-S2 mapping to Line 3 existing colours; preview matches; game mapping still Line %s" % g["line"],
              k4.get("line") == 3 and pv4["match"] and pv4["line"] == 3 and st["root"]["kind04"] == g, {"local": k4})
        lbl = c.js("[...document.querySelectorAll('#list .row.sprow.sel .sub')].map(x=>x.textContent).join(' | ')")
        check("the sprite list row labels the override 'R3-S2 only (pending producer)'", "R3-S2 only (pending producer)" in lbl, lbl)

        # ================================================= 4: other subrounds unchanged
        res4 = {}
        for sr, scene in (("R1-S1", "PAL-R1-S1-PLANEA-OUTDOOR"), ("R3-S3", "PAL-R3-S3-PLANEA-BOSS"), ("R2-S2", "PAL-R2-S2-PLANEA-CASTLE")):
            stage(sr, scene)
            if not (pick(KIND04) or pick(KIND04, research=True)):
                res4[sr] = "kind04 not listed"; continue
            p = preview()
            res4[sr] = {"line": p["line"], "match": p["match"], "local": c.js(f"!!localMapOf('{KIND04}')"),
                        "scope_on": c.js("(document.querySelector('#uscope button.on')||{}).dataset.uscope||null"),
                        "um_is_root": c.js(f"UM()['{KIND04}']===POL.usage_palette_mappings['{KIND04}']")}
            if sr == "R1-S1":
                res4[sr]["local_btn"] = J("JSON.stringify([...document.querySelectorAll('#uscope button[data-uscope=local]')].map(b=>[b.disabled,b.title]))")
        shot("05_r2s2_kind04_game_mapping")
        check("other subrounds keep Kind 04's game mapping (Line %s): R1-S1, R3-S3 and R2-S2 resolve and preview the game map, have no override, and start at the Entire-game scope; R1-S1 does not offer a stage-only scope (shared Round-1 phase context)" % g["line"],
              all(isinstance(v, dict) and v["line"] == g["line"] and v["match"] and not v["local"] and v["um_is_root"] and v["scope_on"] == "game" for v in res4.values())
              and res4["R1-S1"]["local_btn"][0][0], res4)
        stage("R3-S1", "PAL-R3-S1-PLANEA-OUTDOOR")
        c.wait("WS.active()", 60, "R3-S1 workspace")
        check("R3-S1 (Test 3.0 sprite bindings) keeps its family editor — the legacy stage-only scope is not involved and its bindings are byte-identical",
              c.js(f"{CANON}(POL.progressive)") == bind0 and c.js("!document.querySelector('#uscope')"))
        stage("R3-S2", R3S2)
        pick("object:player.rastan") or pick("object:player.rastan", research=True)
        rb = J("JSON.stringify([...document.querySelectorAll('#uscope button[data-uscope=local]')].map(b=>[b.disabled,b.title]))")
        check("Rastan cannot take a stage-only mapping (button disabled with the reason); his game mapping is unchanged",
              rb and rb[0][0] and "game-wide" in rb[0][1] and c.js(f"{CANON}(POL.usage_palette_mappings)") == root0, rb)
        check("no other stage context or game mapping changed (R1/R2 contexts byte-identical, root usage maps identical)",
              c.js(f"{CANON}(Object.fromEntries(Object.entries(POL.context_policies||{{}}).filter(([k])=>k!=='{R3S2}')))") == r1ctx0
              and c.js(f"{CANON}(POL.usage_palette_mappings)") == root0)

        # ================================================= 5: Undo / Redo / Save / Reload / Revert
        before_undo = J(JS_STATE)["local"]
        c.js("document.querySelector('#undo').click();true"); settle(1.0)
        u1 = J(JS_STATE)["local"]
        c.js("document.querySelector('#redo').click();true"); settle(1.0)
        r1 = J(JS_STATE)["local"]
        check("Undo returns Kind 04's R3-S2 override to the pen-edited Line-%s state; Redo restores Line 3" % g["line"],
              u1[KIND04]["line"] == g["line"] and u1[KIND04]["index_map"] == exp and r1 == before_undo, {"undo": u1.get(KIND04), "redo": r1.get(KIND04)})
        saved_ctx = c.js(f"{CANON}(POL.context_policies)")
        c.js("document.querySelector('#save').click();true")
        c.wait("!DIRTY && /saved/.test(document.querySelector('#dirty').textContent)", 120, "save")
        c.js("document.querySelector('#reload').click();true"); settle(2.0)
        c.wait(f"POL && POL.profile_id==='{COPY}' && !DIRTY", 120, "reload")
        settle(1.5)
        check("Save then Reload: both R3-S2 overrides persist exactly (context policies identical after the server round trip)",
              c.js(f"{CANON}(POL.context_policies)") == saved_ctx and J(JS_STATE)["local"][KNIGHT]["line"] == 1, J(JS_STATE)["local"])
        stage("R3-S2", R3S2)
        pick(KIND04) or pick(KIND04, research=True)
        scope("local")
        shot("06_r3s2_kind04_after_reload")
        c.js("[...document.querySelectorAll('#srccolors .actbar button')].find(b=>b.textContent==='Revert to game mapping').click();true"); settle(1.2)
        rv = J(JS_STATE)
        pr = preview()
        check("Revert to game mapping removes only Kind 04's R3-S2 override (it inherits Line %s again); the knight override remains" % g["line"],
              KIND04 not in (rv["local"] or {}) and KNIGHT in (rv["local"] or {}) and pr["match"] and pr["line"] == g["line"], rv["local"])
        c.js("document.querySelector('#undo').click();true"); settle(1.0)
        check("Undo of the revert restores the override", (J(JS_STATE)["local"] or {}).get(KIND04, {}).get("line") == 3)
        c.js("document.querySelector('#save').click();true")
        c.wait("!DIRTY && /saved/.test(document.querySelector('#dirty').textContent)", 120, "save 2")
        facts["saved_profile"] = COPY
        facts["js_errors"] = c.js("_errs"); facts["alerts"] = c.js("window._alerts||[]")
        check("no JavaScript errors or alerts during the run", not facts["js_errors"] and not facts["alerts"], {"errors": facts["js_errors"], "alerts": facts["alerts"]})
    except Exception as e:  # noqa: BLE001
        log.append("ERROR " + repr(e))
        try:
            c.shot(str(out / "1920x1080_99_error.png"))
            facts["js_errors"] = c.js("_errs"); facts["alerts"] = c.js("window._alerts||[]"); facts["status"] = c.js("document.querySelector('#status').textContent")
        except Exception:
            pass
    finally:
        proc.terminate()
    Path(args.result).write_text(json.dumps({"checks": checks, "log": log, "facts": facts}, indent=1), encoding="utf-8")


def offline(policy, work):
    out = []
    saved = policy / (COPY + ".json")
    if not saved.exists():
        return [{"check": "offline: saved disposable profile exists", "pass": False, "detail": str(saved)}]
    prof = json.loads(saved.read_text())
    import profile_resolution as pr
    try:
        pr.validate_v2(prof, purpose="authoring", colors=pr.ArcadeColorSource())
        v, err = True, ""
    except pr.ProfileError as e:
        v, err = False, str(e)
    out.append({"check": "offline: saved profile passes the shared v2 validation, including the new stage-local sprite-map rules", "pass": v, "detail": err})
    bad = json.loads(json.dumps(prof))
    bad["context_policies"][R3S2]["usage_palette_mappings"]["object:player.rastan"] = {"line": 0, "index_map": {"1": 1}, "status": STATUS}
    bad["context_policies"][R3S2]["usage_palette_mappings"][KIND04]["status"] = "decided"
    try:
        pr.validate_v2(bad, purpose="authoring", colors=pr.ArcadeColorSource()); rej = []
    except pr.ProfileError as e:
        rej = e.errors
    out.append({"check": "offline: validation rejects a stage-local Rastan mapping and a local mapping not marked pending native producer",
                "pass": any("Rastan" in x for x in rej) and any("status must be" in x for x in rej), "detail": rej[:4]})
    _, _, m_r3s2 = pr.legacy_effective(prof, ["context:gameplay", R3S2])
    _, _, m_r4s2 = pr.legacy_effective(prof, ["context:gameplay", "PAL-R2-S2-PLANEA-CASTLE"])
    g = prof["usage_palette_mappings"][KIND04]
    out.append({"check": "offline resolver (legacy_effective): R3-S2 resolves the local Kind 04 / knight mappings, R2-S2 resolves the game mapping",
                "pass": m_r3s2["usage_palette_mappings"][KIND04]["line"] == 3 and m_r3s2["usage_palette_mappings"][KNIGHT]["line"] == 1
                        and m_r4s2["usage_palette_mappings"][KIND04] == g and KNIGHT not in m_r4s2["usage_palette_mappings"], "detail": ""})
    prod_p = ROOT / "analysis/graphics_optimizer/editor_policy/Test_3_0.json"
    gen = {}
    for name, src in (("production", prod_p.read_bytes()), ("authored", pr.canonical_bytes(pr.strip_decoration(prof)))):
        d = work / ("gen_" + name); d.mkdir()
        (d / "profile.json").write_bytes(src)
        r = subprocess.run([sys.executable, str(HERE / "gen_reindexed_pc090oj.py"), "--profile", str(d / "profile.json"),
                            "--out", str(d / "ed.bin"), "--manifest", str(d / "man.json"), "--variants-inc", str(d / "v.inc"),
                            "--variants-index", str(d / "vi.json")], cwd=str(ROOT), capture_output=True, text=True, timeout=300)
        inc = [l for l in (d / "v.inc").read_text().splitlines() if "profile_sha256=" not in l] if r.returncode == 0 else None
        gen[name] = {"rc": r.returncode, "region": sha(d / "ed.bin") if r.returncode == 0 else None, "inc": inc,
                     "err": (r.stderr or r.stdout)[-300:] if r.returncode else ""}
    a, b = gen["production"], gen["authored"]
    out.append({"check": "offline producer: the real production sprite generator (gen_reindexed_pc090oj.py, as the Makefile runs it) accepts the saved profile; its sprite region is byte-identical and its variant index identical (apart from the input-profile SHA comment) to the production profile's — the current ROM does not consume the local mapping (authored, pending native producer support)",
                "pass": a["rc"] == 0 and b["rc"] == 0 and a["region"] == b["region"] and a["inc"] == b["inc"],
                "detail": {"region": [a["region"], b["region"]], "inc_lines": [len(a["inc"] or []), len(b["inc"] or [])], "err": b["err"]}})
    return out


def orchestrate(args):
    from verify_progressive_editor_roundtrip import Client, free_port
    out = Path(args.outdir).resolve() if args.outdir else OUTDIR.resolve()
    out.mkdir(parents=True, exist_ok=True)
    prod_dir = ROOT / "analysis/graphics_optimizer/editor_policy"
    shas0 = {p.name: sha(p) for p in prod_dir.glob("*.json")}
    reg0 = sha(ROOT / "specs/palette_decisions.json")
    work = Path(tempfile.mkdtemp(prefix="p0333_ui_")); policy = work / "editor_policy"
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
            extra += offline(policy, work)
        except Exception as e:  # noqa: BLE001
            extra.append({"check": "offline checks ran", "pass": False, "detail": repr(e)})
        srv_log.flush()
        tb = [l for l in (work / "server.log").read_text(errors="replace").splitlines() if "Traceback" in l or "rror" in l]
        data.setdefault("facts", {})["server_errors"] = tb[-12:]
        extra.append({"check": "production editor profiles and specs/palette_decisions.json are byte-identical before and after the run",
                      "pass": {p.name: sha(p) for p in prod_dir.glob("*.json")} == shas0 and sha(ROOT / "specs/palette_decisions.json") == reg0,
                      "detail": len(shas0)})
    finally:
        srv.terminate()
        try:
            srv.wait(10)
        except subprocess.TimeoutExpired:
            srv.kill()
        shutil.rmtree(work, ignore_errors=True)
    data["checks"] = data["checks"] + extra
    npass = sum(c["pass"] for c in data["checks"])
    data.update({"tool": "verify_subround_sprite_mapping.py", "promt": "PROMT-ID-0333", "profile": PROFILE,
                 "policy": "disposable copy of analysis/graphics_optimizer/editor_policy (deleted after the run)",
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
