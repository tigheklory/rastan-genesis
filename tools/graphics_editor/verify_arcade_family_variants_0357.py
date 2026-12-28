#!/usr/bin/env python3
"""PROMT-ID-0357: one canonical arcade family per actor, census-correct arcade previews, genuine palette variants only.

Offline (oracle served by the editor under test, Cody's census read-only):
  * every authoring frame of the audited families (Lizardman, Chimera, Four-Armed Insect, Horned, Valkyrie, Serpent,
    Skeleton, family 5, Flying Demon types $08/$09, Large/Small Bat) paints only colours of the family's census
    effective bank for its palette group, and every census piece carries that bank;
  * the R2/R3 VM scene captures (embedded-nibble palette) are no longer authoring rows; their records keep the defect;
  * the Lizardman's R1-S1/R2-S1/R3-S1 census sections share one palette group (bank $36, ROM $04FEA2) — one variant;
    R4-R6 ($04FEC2) is the only other (genuine) palette variant.
Browser (real Chrome, Baseline + a DISPOSABLE Test 3.0 copy on a copied policy dir):
  * no stage / R1-S1 / R2-S1 / R3-S1: exactly one Lizardman row, the same canonical object, and its arcade preview
    PNG paints only bank-$36 colours (the R2-S1 / R3-S1 corruption is gone);
  * every audited family is one row per stage; no corrupted capture row anywhere;
  * Test 3.0: the saved game-wide Lizardman mapping is inherited in R2-S1 / R3-S1 (same key), a stage-only override
    in R2-S1 is stored locally and is undoable; palette words unchanged; no JavaScript errors.

    python3 tools/graphics_editor/verify_arcade_family_variants_0357.py [--editor-dir DIR --tag before_]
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
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
from verify_progressive_browser import CDP, CHROME_DEFAULT  # noqa: E402
from verify_subround_sprite_mapping import CANON, sha  # noqa: E402
from verify_inventory_reconciliation_0355 import JS_SCRAPE  # noqa: E402

PROFILE = "Test_3_0"
COPY = "families0357_disposable"
OUTDIR = ROOT / "analysis/graphics_optimizer/arcade_family_variants_0357"
SNAP = "JSON.stringify({root:POL.usage_palette_mappings,lines:POL.target_palette_lines,ctx:POL.context_policies||{},prog:POL.progressive})"
LIZ_KEY = "usage:lizardman:bank0x36"
FAMS = {  # census actor -> (map key, family row name)
    "field-00": (LIZ_KEY, "Lizardman"), "field-01": ("usage:chimera:bank0x34", "Chimera"),
    "field-03": ("usage:four_armed_insect:bank0x3A", "Four-Armed Insect"), "field-04": ("object:enemy.field.family4", "Horned field family"),
    "field-08": ("usage:valkyrie:bank0x32", "Family-8 Valkyrie / rope-state actor"), "field-0b": ("object:enemy.field.family11", "Serpent field family"),
    "field-06": ("object:enemy.field.family6", "Skeleton field family"), "field-05": ("object:enemy.field.family5", "Field family 5"),
    "type-08": ("usage:flying_demon:bank0x35", "Flying Demon"), "type-09": ("object:enemy.flying_demon.type09", "Flying Demon"),
    "type-0a": ("usage:large_bat:bank0x3E", "Large Bat"), "type-0b": ("usage:small_bat:bank0x3E", "Small Bat")}


def driver(args):
    import socket
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    udd = tempfile.mkdtemp(prefix="p0357_chrome_")
    s = socket.socket(); s.bind(("127.0.0.1", 0)); dport = s.getsockname()[1]; s.close()
    proc = subprocess.Popen([args.chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
                             f"--user-data-dir={udd}", f"--remote-debugging-port={dport}", "--remote-debugging-address=127.0.0.1",
                             "--window-size=1464,1000", "about:blank"])
    checks, log, facts = [], [], {}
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
        J = lambda e: json.loads(c.js(e))
        c.call("Emulation.setDeviceMetricsOverride", width=1464, height=1000, deviceScaleFactor=1, mobile=False)

        def shot(name):
            h = c.js("(()=>{const l=document.querySelector('#list');return Math.ceil(l.getBoundingClientRect().top+l.scrollHeight+24)})()")
            c.call("Emulation.setDeviceMetricsOverride", width=1464, height=max(1000, min(int(h), 16000)), deviceScaleFactor=1, mobile=False)
            settle(0.6); c.shot(str(out / f"{tag}{name}.png"))
            c.call("Emulation.setDeviceMetricsOverride", width=1464, height=1000, deviceScaleFactor=1, mobile=False); settle(0.3)

        def stage(sr):
            c.js(f"window.srpSelect('{sr}');true")
            c.wait(f"!!ACTIVE_SCENE && ACTIVE_SCENE.startsWith('PAL-{sr}-')", 60, sr); settle(1.2)
            c.js("window._research=false;renderList();true"); settle(0.8)
            c.wait("!!document.querySelector('#list .row')", 90, "rows " + sr)

        def liz_rows():
            return [r for r in J(JS_SCRAPE) if r["sprow"] and not r["research"] and r["name"] == "Lizardman"]

        def liz_preview(oid):
            """select the family's representative frame and return the arcade preview's opaque colours"""
            c.js(f"(()=>{{const u=O.usages.find(x=>x.object_id==='{oid}');selectUsage(u);return true}})()"); settle(1.2)
            c.wait("!!document.querySelector('#previews img.pimg')", 60, "preview")
            return c.js("(()=>{const im=[...document.querySelectorAll('#previews img.pimg')][0];return im?im.src:null})()")

        c.call("Page.navigate", url=args.url)
        c.wait("document.readyState==='complete' && typeof POL!=='undefined' && POL && O && window.WS", 180, "boot")
        c.js("window._errs=[];window.addEventListener('error',e=>_errs.push(e.message));window.addEventListener('unhandledrejection',e=>_errs.push(String(e.reason)));"
             "window.alert=m=>{(window._alerts=window._alerts||[]).push(String(m))};window.confirm=()=>true;try{localStorage.clear()}catch(e){};true")
        c.js("document.documentElement.style.setProperty('--left-w','470px');true")
        facts["version"] = c.js("document.querySelector('#appver').textContent")
        c.js("document.querySelector('.tabs button[data-t=objects]')&&document.querySelector('.tabs button[data-t=objects]').click();true"); settle(1.0)
        c.wait("!!document.querySelector('#list .row')", 90, "boot rows")
        seen, pv = {}, {}
        for sr in (None, "R1-S1", "R2-S1", "R3-S1"):
            if sr:
                stage(sr)
            rows = liz_rows()
            seen[sr or "none"] = [(r["oid"], r["sub"]) for r in rows]
            if rows:
                pv[sr or "none"] = liz_preview(rows[0]["oid"])
            shot("baseline_" + (sr or "global"))
        facts["lizardman_rows"] = seen; facts["lizardman_preview_urls"] = pv
        check("Lizardman: exactly one row with no stage and in R1-S1 / R2-S1 / R3-S1, always the canonical object (no stage "
              "capture variants)", all(len(v) == 1 and v[0][0] == "object:enemy.lizardman" for v in seen.values()), seen)
        # every audited family: one row per stage, no corrupted capture rows
        all_rows = {}
        for sr in ("R1-S1", "R1-S2", "R2-S1", "R2-S2", "R3-S1", "R3-S2"):
            stage(sr)
            all_rows[sr] = J(JS_SCRAPE)
        dup = {sr: sorted({r["name"] for r in rows if r["sprow"] and not r["research"] and
                           sum(1 for x in rows if x["sprow"] and not x["research"] and x["name"] == r["name"]) > 1}) for sr, rows in all_rows.items()}
        dup = {k: v for k, v in dup.items() if v}
        bad = sorted({r["oid"] for rows in all_rows.values() for r in rows if r["sprow"] and not r["research"]
                      and (r["oid"] or "").startswith(("object:r2field", "object:r3field", "object:r3scr"))})
        check("no stage lists a family twice and no R2/R3 VM capture is an authoring row in any stage", not dup and not bad, {"dup": dup, "capture_rows": bad})
        # Test 3.0: inheritance + local override
        c.wait(f"[...document.querySelectorAll('#profile option')].some(o=>o.value==='{PROFILE}')", 60, "profiles")
        c.js(f"(()=>{{const s=document.querySelector('#profile');s.value='{PROFILE}';s.dispatchEvent(new Event('change'));return true}})()")
        c.wait(f"POL && POL.profile_id==='{PROFILE}' && isV2()", 120, "Test 3.0 load")
        c.js(f"(()=>{{document.querySelector('#newprofile').value='{COPY}';document.querySelector('#branch').click();return true}})()")
        c.wait(f"POL && POL.profile_id==='{COPY}' && isV2() && !(POL._v2&&POL._v2.read_only)", 120, "editable copy")
        snap0 = J(SNAP)
        inh = {}
        for sr in ("R1-S1", "R2-S1"):
            stage(sr)
            rows = liz_rows()
            inh[sr] = rows[0]["sub"] if rows else None
        root = (snap0["root"] or {}).get(LIZ_KEY)
        check("Test 3.0: the saved game-wide Lizardman mapping (one key) is the mapping shown in R1-S1 and R2-S1 — inheritance kept",
              root and all(v and ("Line %d" % root["line"]) in v for v in inh.values()), {"root": root, "rows": inh})
        stage("R2-S1")
        c.js("(()=>{const u=O.usages.find(x=>x.object_id==='object:enemy.lizardman'&&x.census0357);selectUsage(u);return true})()"); settle(1.0)
        c.js("document.querySelector('#uscope button[data-uscope=local]')&&document.querySelector('#uscope button[data-uscope=local]').click();true"); settle(0.8)
        ctx = c.js("(typeof uscopeCtx==='function'&&uscopeCtx())||null")
        pen = c.js("U.used_colors.find(c=>c.src_index>0).src_index")
        c.js(f"(()=>{{const sw=[...document.querySelectorAll('#srccolors .ccell div')].find(d=>(d.title||'').startsWith('src idx {pen} '));sw.click();return true}})()"); settle(0.5)
        line = (root or {}).get("line", 1)
        tgt_i = c.js(f"(()=>{{const m=(UM()['{LIZ_KEY}']||{{index_map:{{}}}});const used=new Set(Object.values(m.index_map));for(let i=1;i<16;i++)if(effCramAt({line},i)!=null&&!used.has(i))return i;return null}})()")
        c.js("window._alerts=[];true")
        if tgt_i is not None:
            c.js(f"(()=>{{const s=[...document.querySelectorAll('#genlines .sw')].find(s=>(s.title||'').startsWith('L{line}:{tgt_i} '));s.click();return true}})()"); settle(1.0)
        loc = J(f"JSON.stringify((((POL.context_policies||{{}})[{json.dumps(ctx)}]||{{}}).usage_palette_mappings||{{}})['{LIZ_KEY}']||null)") if ctx else None
        post = J(SNAP)
        c.js("document.querySelector('#undo').click();true"); settle(0.8)
        und = J(SNAP)
        check("Test 3.0: a stage-only override of the Lizardman in R2-S1 is stored in the R2-S1 context under the SAME key, leaves the "
              "game-wide mapping and every palette word unchanged, and Undo removes it",
              bool(ctx) and loc is not None and loc.get("index_map", {}).get(str(pen)) == tgt_i and post["root"] == snap0["root"]
              and post["lines"] == snap0["lines"] and c.js(f"{CANON}({json.dumps(und)})") == c.js(f"{CANON}({json.dumps(snap0)})"),
              {"ctx": ctx, "pen": pen, "target": [line, tgt_i], "local": loc, "alerts": c.js("(window._alerts||[]).slice()")})
        errs = c.js("(window._errs||[]).slice()")
        check("no JavaScript errors", not errs, errs)
    except Exception as e:  # noqa: BLE001
        log.append("ERROR " + repr(e))
    finally:
        proc.terminate()
    Path(args.result).write_text(json.dumps({"checks": checks, "log": log, "facts": facts}, ensure_ascii=False), encoding="utf-8")
    return 0


def offline(port, facts):
    """Census colour truth for every audited family + the Lizardman preview PNGs."""
    from PIL import Image
    import r1s2_environmental_actors as R
    d = R.census()
    O = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/api/oracle", timeout=300).read())
    out = []
    # census effective palettes per actor: {(bank, palette_source): rgb list}
    pals = {}
    for actor in FAMS:
        for h, f in d["actors"][actor]["frames"].items():
            for cpt in R._components(d, h):
                pals.setdefault(actor, {})[(cpt["bank"], cpt["palette_source"])] = [tuple(x) for x in cpt["rgb"]]
    keys = {v[0]: a for a, v in FAMS.items()}
    bad, nfr = [], 0
    for u in O["usages"]:
        if u.get("view") != "authoring" or u.get("map_key") not in keys:
            continue
        actor = keys[u["map_key"]]
        if u["map_key"] == "usage:flying_demon:bank0x35" and u["object_id"].startswith("object:enemy.flying_demon.type09"):
            actor = "type-09"
        allowed = set()
        for (bk, src), rgb in pals[actor].items():
            if not u.get("pal_partition") or ("$%06X" % src) in u["pal_partition"]:
                allowed |= {tuple(x) for x in rgb}
        nfr += 1
        cols = {tuple(c["arcade_rgb8"]) for c in u["used_colors"] if c["src_index"] > 0}
        if not cols <= allowed:
            bad.append((u["usage_id"], sorted(cols - allowed)[:3]))
    out.append({"check": "every authoring frame of the audited families (%d frames, 12 census actors) paints only its census "
                         "effective-bank colours for its palette group" % nfr, "pass": nfr > 0 and not bad, "detail": bad[:6]})
    caps = sorted({u["object_id"] for u in O["usages"] if u["object_id"].startswith(("object:r2field", "object:r3field", "object:r3scr"))
                   and u.get("view") == "authoring"})
    res = {u["object_id"]: (u.get("inventory") or {}).get("note", "") for u in O["usages"]
           if u["object_id"].startswith(("object:r2field.base_0x004B", "object:r3field.base_0x004B"))}
    out.append({"check": "the R2/R3 VM scene captures are research records (superseded) carrying the embedded-nibble defect, not authoring rows",
                "pass": not caps and all("embedded nibble" in v for v in res.values()) and len(res) == 2, "detail": {"authoring": caps, "notes": res}})
    liz = {}
    for u in O["usages"]:
        if u["map_key"] == LIZ_KEY and u.get("census0357"):
            liz.setdefault(u["object_id"], set()).update(u["census0357"]["sections"])
    out.append({"check": "Lizardman: R1-S1/R2-S1/R3-S1 are ONE palette group (bank $36, ROM $04FEA2); R4-R6 ($04FEC2) is the only "
                         "other variant (genuine palette difference)",
                "pass": liz.get("object:enemy.lizardman") == {"R1-S1", "R2-S1", "R3-S1"} and len(liz) == 2
                and any("04FEC2" in k for k in liz), "detail": {k: sorted(v) for k, v in liz.items()}})
    # the Lizardman arcade preview PNG of every stage paints only bank-$36 colours
    b36 = {tuple(x) for (bk, src), rgb in pals["field-00"].items() if src == 0x04FEA2 for x in rgb}
    pv = {}
    for sr, url in (facts.get("lizardman_preview_urls") or {}).items():
        try:
            png = urllib.request.urlopen(f"http://127.0.0.1:{port}" + url[url.index("/api/"):], timeout=120).read()
            im = Image.open(io.BytesIO(png)).convert("RGBA")
            cols = {p[:3] for p in im.getdata() if p[3] == 255}
            from collections import Counter
            bg = Counter(p[:3] for p in im.getdata()).most_common(1)[0][0]
            pv[sr] = sorted("#%02X%02X%02X" % c for c in cols - b36 - {bg})[:6]
        except Exception as e:  # noqa: BLE001
            pv[sr] = ["ERR " + repr(e)]
    out.append({"check": "the arcade preview of the Lizardman paints only bank-$36 ($04FEA2) colours with no stage and in R1-S1, R2-S1 "
                         "and R3-S1 (was yellow/orange/cyan in R2-S1 and white/blue/orange/green in R3-S1)",
                "pass": len(pv) == 4 and all(v == [] for v in pv.values()), "detail": pv})
    return out


def orchestrate(args):
    from verify_progressive_editor_roundtrip import Client, free_port
    out = Path(args.outdir).resolve() if args.outdir else OUTDIR.resolve()
    out.mkdir(parents=True, exist_ok=True)
    editor = Path(args.editor_dir).resolve() if args.editor_dir else HERE
    prod_dir = ROOT / "analysis/graphics_optimizer/editor_policy"
    guarded = [ROOT / "specs/palette_decisions.json", ROOT / "analysis/graphics_optimizer/pc090oj_gameplay_workload_manifest.json",
               ROOT / "analysis/graphics_optimizer/cody_pc090oj_census/census.json"]
    shas0 = {str(p): sha(p) for p in list(prod_dir.glob("*.json")) + guarded}
    work = Path(tempfile.mkdtemp(prefix="p0357_ui_")); policy = work / "editor_policy"
    shutil.copytree(prod_dir, policy)
    port = free_port()
    srv = subprocess.Popen([sys.executable, str(editor / "server.py"), str(port)], cwd=str(editor),
                           env=dict(os.environ, RASTAN_PALETTE_POLICY_DIR=str(policy)), stdout=open(work / "server.log", "w"), stderr=subprocess.STDOUT)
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
        oc = offline(port, data.get("facts") or {})
        data["checks"] += oc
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
    data.update({"tool": "verify_arcade_family_variants_0357.py", "promt": "PROMT-ID-0357", "editor_dir": str(editor),
                 "summary": f"{npass}/{len(data['checks'])} checks pass"})
    (out / f"{args.tag}results.json").write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    print("\n".join(data["log"]))
    print(data["summary"])
    return 0 if data["checks"] and npass == len(data["checks"]) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--driver", action="store_true")
    ap.add_argument("--url"); ap.add_argument("--out"); ap.add_argument("--result")
    ap.add_argument("--outdir", default=None)
    ap.add_argument("--editor-dir", default=None)
    ap.add_argument("--tag", default="")
    ap.add_argument("--chrome", default=CHROME_DEFAULT)
    a = ap.parse_args()
    return driver(a) if a.driver else orchestrate(a)


if __name__ == "__main__":
    sys.exit(main())
