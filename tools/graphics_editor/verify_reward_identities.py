#!/usr/bin/env python3
"""PROMT-ID-0321 real-browser verification: the 17 gameplay reward kinds are 17 individual sprite objects.

Before: the legacy sprite workspace showed ONE "Gameplay Rewards" object whose 17-entry frame dropdown switched
between different reward items (e.g. "Kind 01 / Blue Crystal", frame 3 of 17 = Kind 03 Orange Crystal, $A5C).
Now every kind is its own row/object (object_id == map_key == object:item.reward.kindNN) with its own thumbnail,
name (Tighe alias where established), source colours, previews, mapping status and authoring; no frame dropdown
(each kind is one authentic source tile — no animation alternatives exist in the source data).

Disposable copy of editor_policy/ + headless Windows Chrome (same harness as 0312-0317).  Production profiles
must be byte-identical after the run.

    python3 tools/graphics_editor/verify_reward_identities.py
        -> analysis/graphics_optimizer/palette_composer_rewards_0321/*.png + results.json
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
COPY = "rw0321_disposable"
OUTDIR = ROOT / "analysis/graphics_optimizer/palette_composer_rewards_0321"
BESTIARY = ROOT / "docs/design/rastan_actor_bestiary.html"
CODES = [0xA5A, 0xA5B, 0xA5C, 0xA5D, 0xA5E, 0xA5F, 0xA60, 0xA61, 0xA62, 0xA63, 0xA65, 0xA67, 0xA69, 0xA6E, 0xA6F, 0xA70, 0xA71]

JS_ROWS = r"""[...document.querySelectorAll('#list .row.sprow')].filter(r=>/^Gameplay Reward Kind \d\d/.test((r.querySelector('.nm')||{}).textContent||''))
  .map(r=>({name:r.querySelector('.nm').textContent,sub:(r.querySelector('.sub')||{}).textContent||'',
            img:(r.querySelector('.thumb img')||{}).src||null,varsel:!!r.querySelector('.varsel')}))"""
JS_THUMBHASH = r"""(async()=>{const out=[];for(const r of [...document.querySelectorAll('#list .row.sprow')].filter(r=>/^Gameplay Reward Kind/.test((r.querySelector('.nm')||{}).textContent||''))){
  const im=r.querySelector('.thumb img');if(!im){out.push(null);continue;}if(!im.complete)await new Promise(ok=>{im.onload=ok;im.onerror=ok;});
  const cv=document.createElement('canvas');cv.width=im.naturalWidth;cv.height=im.naturalHeight;const x=cv.getContext('2d');x.drawImage(im,0,0);
  const d=x.getImageData(0,0,cv.width,cv.height).data;let h=0;for(let i=0;i<d.length;i++)h=(h*31+d[i])>>>0;out.push(h+':'+cv.width+'x'+cv.height);}return JSON.stringify(out)})()"""


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def driver(args):
    import socket
    import urllib.request
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    udd = tempfile.mkdtemp(prefix="p0321_chrome_")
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

        def shot(name):
            c.shot(str(out / f"1920x1080_{name}.png"))

        def set_sel(sel, value):
            c.js(f"(()=>{{const s=document.querySelector('{sel}');s.value='{value}';s.dispatchEvent(new Event('change'));return true}})()")

        def click_kind(k):
            c.js(f"[...document.querySelectorAll('#list .row.sprow')].find(r=>(r.querySelector('.nm')||{{}}).textContent.startsWith('Gameplay Reward Kind {k:02d}')).click();true")
            c.wait(f"!!(U && U.object_id==='object:item.reward.kind{k:02d}' && document.querySelector('#previews img,#previews canvas'))", 60, f"kind {k}")
            settle(1.2)

        def scroll_to_kind(k):
            c.js(f"(()=>{{const r=[...document.querySelectorAll('#list .row.sprow')].find(r=>(r.querySelector('.nm')||{{}}).textContent.startsWith('Gameplay Reward Kind {k:02d}'));const L=document.querySelector('#list');L.scrollTop+=r.getBoundingClientRect().top-L.getBoundingClientRect().top-120;return true}})()")
            settle(0.5)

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

        # ------------------------------------------------ data model (the editor's own oracle)
        dm = c.js("""JSON.stringify(O.usages.filter(u=>/^object:item\\.reward\\.kind\\d\\d$/.test(u.map_key)).map(u=>({o:u.object_id,k:u.map_key,code:u.reward_meta.code,
            alias:u.human_alias||null,n:O.usages.filter(x=>x.object_id===u.object_id).length,colors:u.n_used})))""")
        dm = json.loads(dm)
        check("model: 17 reward kinds are 17 individual objects (object_id == mapping key, one usage each), codes $A5A–$A71",
              len(dm) == 17 and all(d["o"] == d["k"] and d["n"] == 1 for d in dm) and
              [int(d["code"], 16) for d in sorted(dm, key=lambda d: d["k"])] == CODES and
              not c.js("O.usages.some(u=>u.object_id==='object:item.gameplay_rewards')"),
              [(d["k"][-6:], d["code"], d["n"]) for d in sorted(dm, key=lambda d: d["k"])][:5] + ["…"])

        # ------------------------------------------------ legacy sprite workspace: All sprites (every kind)
        c.js("window.srpSelect('R1-S1')")
        c.wait("ACTIVE_SCENE==='PAL-R1-S1-PLANEA-OUTDOOR' && !WS.active()", 90, "R1-S1")
        c.js("[...document.querySelectorAll('#list .groupbar button')].find(b=>b.textContent==='All sprites').click();true")
        c.wait("!!window._research && document.querySelectorAll('#list .row.sprow').length>20", 60, "all sprites")
        settle(1.5)
        rows = c.js(JS_ROWS)
        names = [r["name"] for r in rows]
        check("legacy list (All sprites): 17 separate reward rows, Gameplay Reward Kind 01…17, each with its own thumbnail",
              names == [f"Gameplay Reward Kind {k:02d}" for k in range(1, 18)] and all(r["img"] for r in rows), names[:3] + ["…"])
        check("established names shown with their kind: Kind 01 “Blue Crystal”, Kind 03 “Orange Crystal”; other kinds keep only their number",
              "“Blue Crystal”" in rows[0]["sub"] and "“Orange Crystal”" in rows[2]["sub"] and
              not any("“" in r["sub"] for i, r in enumerate(rows) if i not in (0, 2)), [r["sub"] for r in rows[:4]])
        hashes = json.loads(c.js(JS_THUMBHASH))
        facts["thumb_hashes"] = hashes
        check("each reward row's thumbnail is that kind's own decoded artwork (17 distinct images)",
              len(hashes) == 17 and None not in hashes and len(set(hashes)) == 17, len(set(hashes)))
        # select Kind 01, then Kind 03: different objects, no frame dropdown
        scroll_to_kind(1); click_kind(1)
        k1 = json.loads(c.js("JSON.stringify({o:U.object_id,hdr:document.querySelector('#srchdr').textContent,fb:!!document.querySelector('#list .framebrowser'),"
                             "src:document.querySelectorAll('#srccolors .ccell').length,code:U.reward_meta.code,prev:(document.querySelector('#previews img')||{}).src||''})"))
        shot("01_legacy_kind01_blue_crystal")
        check("Kind 01 selected: its own object, header names Blue Crystal, own source colours and preview, NO frame dropdown",
              k1["o"] == "object:item.reward.kind01" and "Blue Crystal" in k1["hdr"] and not k1["fb"] and k1["src"] > 0
              and "reward_kind01" in k1["prev"] and k1["code"] == "0xA5A", k1)
        scroll_to_kind(3); click_kind(3)
        k3 = json.loads(c.js("JSON.stringify({o:U.object_id,hdr:document.querySelector('#srchdr').textContent,fb:!!document.querySelector('#list .framebrowser'),"
                             "src:[...document.querySelectorAll('#srccolors .ccell')].map(x=>x.textContent),code:U.reward_meta.code,prev:(document.querySelector('#previews img')||{}).src||''})"))
        shot("02_legacy_kind03_orange_crystal")
        check("Kind 03 (Orange Crystal, $A5C) is a separate selectable object — not 'frame 3 of 17' of Kind 01",
              k3["o"] == "object:item.reward.kind03" and "Orange Crystal" in k3["hdr"] and k3["code"] == "0xA5C"
              and not k3["fb"] and "reward_kind03" in k3["prev"], k3)
        check("no reward row offers a frame/variant dropdown that switches identities",
              not any(r["varsel"] for r in c.js(JS_ROWS)) and not c.js("!!document.querySelector('#list .framebrowser')"))
        # mapping status per kind matches the profile's per-kind mapping
        st = c.js("""JSON.stringify([...document.querySelectorAll('#list .row.sprow')].filter(r=>/^Gameplay Reward Kind/.test(r.querySelector('.nm').textContent)).map((r,i)=>{
            const k='object:item.reward.kind'+String(i+1).padStart(2,'0'),m=POL.usage_palette_mappings[k];
            const want=m&&Object.keys(m.index_map||{}).length?('Line '+m.line):'not mapped';return [k.slice(-6),want,r.querySelector('.sub').textContent.includes(want)]}))""")
        st = json.loads(st)
        check("each row shows that kind's own mapping status (Line n / not mapped) from its own profile key",
              all(x[2] for x in st), [x[:2] for x in st])
        # author Kind 03 only
        before = json.loads(c.js("JSON.stringify(Object.fromEntries(Object.entries(POL.usage_palette_mappings).filter(([k])=>k.startsWith('object:item.reward.'))))"))
        line3 = before.get("object:item.reward.kind03", {}).get("line", 0)
        cur3 = before.get("object:item.reward.kind03", {}).get("index_map", {})
        src0 = c.js("U.used_colors[0].src_index")
        tix = next(i for i in range(15, 0, -1) if str(i) not in {str(v) for v in cur3.values()} and
                   c.js(f"POL.target_palette_lines[{line3}][{i}]!=null"))
        c.js("document.querySelector('#srccolors .ccell .sw').click();true"); settle(0.5)
        c.js(f"(()=>{{const rows=[...document.querySelectorAll('#genlines .line')];rows[{line3}].querySelectorAll('.sw')[{tix}].click();return true}})()")
        settle(0.6)
        c.js("[...document.querySelectorAll('#props button')].find(b=>b.textContent.startsWith('Map \"Gameplay Reward Kind 03\"')).click();true")
        c.wait(f"(POL.usage_palette_mappings['object:item.reward.kind03']||{{index_map:{{}}}}).index_map['{src0}']==={tix}", 30, "kind03 mapped")
        settle(1.0)
        after = json.loads(c.js("JSON.stringify(Object.fromEntries(Object.entries(POL.usage_palette_mappings).filter(([k])=>k.startsWith('object:item.reward.'))))"))
        others_same = all(after.get(k) == v for k, v in before.items() if k != "object:item.reward.kind03")
        shot("03_legacy_kind03_authored")
        check(f"authoring Kind 03 (pen {src0} → Line {line3} entry {tix}) changes only Kind 03's mapping; all other kinds unchanged",
              after["object:item.reward.kind03"]["index_map"][str(src0)] == tix and others_same,
              {"kind03_after": after["object:item.reward.kind03"]})
        c.js("document.querySelector('#undo').click();true"); settle(0.8)
        check("Undo restores Kind 03's previous mapping",
              json.loads(c.js("JSON.stringify(POL.usage_palette_mappings['object:item.reward.kind03']||null)")) == before.get("object:item.reward.kind03"))
        # authoring view of a stage: rewards present there appear individually
        c.js("[...document.querySelectorAll('#list .groupbar button')].find(b=>b.textContent==='This stage').click();true"); settle(1.5)
        stage_rows = [r["name"] for r in c.js(JS_ROWS)]
        facts["r1s1_reward_rows"] = stage_rows
        check("R1-S1 authoring view lists the rewards that appear there as individual kinds (no merged 'Gameplay Rewards' row)",
              stage_rows and len(stage_rows) == len(set(stage_rows)) and not c.js("[...document.querySelectorAll('#list .nm')].some(n=>n.textContent==='Gameplay Rewards')"),
              stage_rows)

        # ------------------------------------------------ R3-S1 workspace uses the same names
        c.js("window.srpSelect('R3-S1')")
        c.wait("WS.active() && WS.ready() && document.querySelectorAll('#list .row.sprow[data-use]').length>0", 180, "R3-S1")
        c.wait("!!document.querySelector('#list .row.unmapped[data-use=\"reward.kind03\"]')", 90, "unmapped rewards")
        settle(1.5)
        r3 = json.loads(c.js("""JSON.stringify([...document.querySelectorAll('#list .row.sprow[data-use^="reward."]')].map(r=>[r.dataset.use,r.querySelector('.nm').textContent,r.querySelector('.sub').textContent]))"""))
        c.js("(()=>{const r=document.querySelector('#list .row.unmapped[data-use=\"reward.kind03\"]');const L=document.querySelector('#list');L.scrollTop+=r.getBoundingClientRect().top-L.getBoundingClientRect().top-200;r.click();return true})()")
        c.wait("!!(WS.selected && WS.selected.split(':')[1]==='reward.kind03' && document.querySelectorAll('#previews canvas').length===2)", 60, "r3 kind03")
        settle(1.2)
        hdr = c.js("document.querySelector('#srchdr').textContent")
        fbn = c.js("(()=>{const s=document.querySelector('#list .framebrowser .fbsel');return s?s.options.length:0})()")
        shot("04_r3s1_kind03_same_identity")
        check("R3-S1 lists rewards with the same identities and names (Gameplay Reward Kind NN, alias where established); Kind 03 has no multi-frame selector",
              all(n == "Gameplay Reward Kind " + u[-2:] for u, n, _ in r3) and any(u == "reward.kind03" and "Orange Crystal" in s for u, _, s in r3)
              and "Orange Crystal" in hdr and fbn == 0, {"rows": r3, "header": hdr})
        facts["js_errors"] = c.js("_errs")
        check("no JavaScript errors during the run", not facts["js_errors"], facts["js_errors"])
    except Exception as e:  # noqa: BLE001
        log.append("ERROR " + repr(e))
        try:
            c.shot(str(out / "1920x1080_99_error.png"))
        except Exception:
            pass
    finally:
        proc.terminate()
    Path(args.result).write_text(json.dumps({"checks": checks, "log": log, "facts": facts}, indent=1), encoding="utf-8")


def orchestrate(args):
    from verify_progressive_editor_roundtrip import Client, free_port
    out = OUTDIR.resolve(); out.mkdir(parents=True, exist_ok=True)
    prod_dir = ROOT / "analysis/graphics_optimizer/editor_policy"
    shas0 = {p.name: sha(p) for p in prod_dir.glob("*.json")}
    work = Path(tempfile.mkdtemp(prefix="p0321_ui_")); policy = work / "editor_policy"
    shutil.copytree(prod_dir, policy)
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
        html = BESTIARY.read_text() if BESTIARY.exists() else ""
        extra.append({"check": "Bestiary: 17 individual reward cards (kind01…kind17), Kind 01 Blue Crystal and Kind 03 Orange Crystal, no shared parent object",
                      "pass": all(f"reward.kind{k:02d}" in html for k in range(1, 18)) and "object:item.gameplay_rewards" not in html
                      and "human: Blue Crystal" in html and "human: Orange Crystal" in html, "detail": ""})
        extra.append({"check": "production editor profiles are byte-identical before and after the run",
                      "pass": {p.name: sha(p) for p in prod_dir.glob("*.json")} == shas0, "detail": len(shas0)})
    finally:
        srv.terminate()
        try:
            srv.wait(10)
        except subprocess.TimeoutExpired:
            srv.kill()
        shutil.rmtree(work, ignore_errors=True)
    data["checks"] = data["checks"] + extra
    npass = sum(c["pass"] for c in data["checks"])
    data.update({"tool": "verify_reward_identities.py", "promt": "PROMT-ID-0321", "profile": PROFILE,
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
    a = ap.parse_args()
    return driver(a) if a.driver else orchestrate(a)


if __name__ == "__main__":
    sys.exit(main())
