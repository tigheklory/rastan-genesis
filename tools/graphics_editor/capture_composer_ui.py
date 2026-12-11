#!/usr/bin/env python3
"""Full-window Palette Composer screenshots at desktop resolutions (PROMT-ID-0311).

Visual evidence for UI work; it does not judge design.  Reuses the DevTools client of
verify_progressive_browser.py and its WSL-server / Windows-Chrome split:

    python3 tools/graphics_editor/capture_composer_ui.py --label after
        -> analysis/graphics_optimizer/palette_composer_ui_0311/<label>/<W>x<H>_<NN>_<view>.png

The server runs against a DISPOSABLE copy of editor_policy/ so no real profile can be written.
Views: sprite browsing, selected sprite editing, terrain tile browsing, selected tile editing,
scene map, progressive scope, and technical details on (when the UI has a toggle).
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

SIZES = [(1920, 1080), (1600, 900), (1280, 720)]
SCENE = "PAL-R1-S1-PLANEA-OUTDOOR"
PROFILE = "Test_3_0"


def driver(args):
    import socket
    import urllib.request
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    udd = tempfile.mkdtemp(prefix="p0311_chrome_")
    s = socket.socket(); s.bind(("127.0.0.1", 0)); dport = s.getsockname()[1]; s.close()
    proc = subprocess.Popen([args.chrome, "--headless=new", "--disable-gpu", "--no-first-run",
                             "--no-default-browser-check", f"--user-data-dir={udd}",
                             f"--remote-debugging-port={dport}", "--remote-debugging-address=127.0.0.1",
                             "--window-size=1920,1080", "about:blank"])
    log = []
    try:
        tgt = None
        for _ in range(120):
            try:
                tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{dport}/json/list", timeout=2).read())
                tgt = next(t for t in tabs if t.get("type") == "page")
                break
            except Exception:
                time.sleep(0.25)
        c = CDP(tgt["webSocketDebuggerUrl"])
        c.call("Page.enable"); c.call("Runtime.enable")
        settle = lambda t=0.8: time.sleep(t)

        def soft(cond, t, what):
            try:
                c.wait(cond, t, what)
            except TimeoutError:
                log.append(f"note: {what} not complete after {t}s (captured anyway)")

        def imgs_done(sel):
            return (f"(()=>{{const a=[...document.querySelectorAll('{sel}')];"
                    "return a.length>0&&a.slice(0,12).some(i=>i.complete&&i.naturalWidth>0)}})()")

        def click_text(sel, text):
            return c.js(f"(()=>{{const b=[...document.querySelectorAll('{sel}')].find(x=>x.textContent.trim().startsWith({json.dumps(text)}));"
                        "if(b){b.click();return true}return false})()")

        def tech(on):
            c.js(f"(()=>{{const t=document.querySelector('#techtoggle');if(!t)return false;"
                 f"if(t.checked!=={str(on).lower()})t.click();return true}})()")

        sizes = [tuple(int(v) for v in s.split("x")) for s in args.sizes.split(",")] if args.sizes else SIZES
        for (w, h) in sizes:
            c.call("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=1, mobile=False)
            c.call("Page.navigate", url=args.url)
            c.wait("document.readyState==='complete' && typeof POL!=='undefined' && POL && O", 180, "boot")
            c.js("window.alert=()=>{};window.confirm=()=>true;try{localStorage.clear()}catch(e){};true")
            c.wait(f"[...document.querySelectorAll('#profile option')].some(o=>o.value==='{PROFILE}')", 60, "profiles")
            c.js(f"(()=>{{const s=document.querySelector('#profile');s.value='{PROFILE}';s.dispatchEvent(new Event('change'));return true}})()")
            c.wait(f"POL && POL.profile_id==='{PROFILE}'", 120, "profile load")
            tech(False)
            # scene selection through the real subround control
            c.wait("document.querySelectorAll('.srp-cell').length>0", 60, "subround cells")
            c.js("[...document.querySelectorAll('.srp-cell')].find(b=>b.textContent.includes('R1-S1')).click();true")
            c.wait(f"ACTIVE_SCENE==='{SCENE}' && !!document.querySelector('#center canvas')", 180, "scene map")
            settle(1.5)
            tag = f"{w}x{h}"
            c.shot(out / f"{tag}_05_scene_map.png")
            # 1 sprite browsing
            c.js("document.querySelector('.tabs button[data-t=objects]').click();true")
            c.wait("document.querySelectorAll('#list .row').length>3", 60, "sprite list")
            settle(2.5)
            c.shot(out / f"{tag}_01_sprite_browse.png")
            # 2 selected sprite palette editing
            picked = c.js("""(()=>{const rows=[...document.querySelectorAll('#list .row:not(.disabled)')];
               const r=rows.find(x=>/lizard|skeleton|bat|harpy|chimera/i.test(x.textContent))||rows[0];
               r.click();return r.textContent.trim().slice(0,60)})()""")
            log.append(f"{tag} sprite: {picked}")
            soft(imgs_done('#previews img'), 30, "sprite previews")
            c.js("(()=>{const s=document.querySelector('#srccolors .sw');if(s)s.click();return true})()")
            settle(1.2)
            c.shot(out / f"{tag}_02_sprite_selected.png")
            if c.js("!!document.querySelector('#techtoggle')"):
                tech(True); settle(1.0)
                c.shot(out / f"{tag}_06_sprite_selected_tech_on.png")
                tech(False); settle(0.5)
            # 3 terrain tile browsing (Tile Library)
            c.js("document.querySelector('.tabs button[data-t=layera]').click();true")
            c.wait("typeof LA!=='undefined' && LA", 180, "layer A corpus")
            settle(0.8)
            click_text('#list button', 'Tile Library')
            c.wait("document.querySelectorAll('.laCard').length>0", 120, "tile grid")
            soft(imgs_done('.laCard img'), 30, "tile thumbnails")
            settle(1.5)
            c.shot(out / f"{tag}_03_tile_browse.png")
            # 4 selected tile editing
            c.js("document.querySelectorAll('.laCard')[Math.min(60,document.querySelectorAll('.laCard').length-1)].click();true")
            c.wait("typeof LAUSAGE!=='undefined' && LAUSAGE && document.querySelectorAll('#center img').length>=2", 120, "tile detail")
            soft(imgs_done('#center img'), 30, "tile detail images")
            c.js("(()=>{const s=document.querySelector('#center .apal .sw');if(s)s.click();return true})()")
            settle(1.5)
            c.shot(out / f"{tag}_04_tile_selected.png")
            if c.js("!!document.querySelector('#techtoggle')"):
                tech(True); settle(1.0)
                c.shot(out / f"{tag}_07_tile_selected_tech_on.png")
                tech(False)
            # progressive scope (Test 3.0 v2 authoring)
            c.js("document.querySelector('.tabs button[data-t=progressive]').click();true")
            c.wait("window.PROG && PROG.state.res && !!document.querySelector('#center .progressive-palette')", 240, "progressive")
            settle(4)
            c.shot(out / f"{tag}_08_progressive.png")
            log.append(f"{tag} ok")
    except Exception as e:
        log.append(f"ERROR {type(e).__name__}: {e}")
        print("DRIVER ERROR", e, flush=True)
        try:
            c.shot(out / "ERROR_state.png")
            log.append("state: " + json.dumps(c.js(
                "({scene:typeof ACTIVE_SCENE!=='undefined'?ACTIVE_SCENE:null,tab:typeof TAB!=='undefined'?TAB:null,"
                "status:(document.querySelector('#status')||{}).textContent,"
                "center:((document.querySelector('#center')||{}).innerText||'').slice(0,400)})")))
        except Exception as e2:
            log.append(f"(no error state: {e2})")
    finally:
        try:
            proc.terminate()
        except Exception:
            pass
    Path(args.result).write_text("\n".join(log) + "\n", encoding="utf-8")
    return 0


def orchestrate(args):
    from verify_progressive_editor_roundtrip import Client, free_port
    out = (ROOT / "analysis/graphics_optimizer/palette_composer_ui_0311" / args.label).resolve()
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="p0311_ui_"))
    policy = work / "editor_policy"
    shutil.copytree(ROOT / "analysis/graphics_optimizer/editor_policy", policy)
    port = free_port()
    srv = subprocess.Popen([sys.executable, str(HERE / "server.py"), str(port)], cwd=str(HERE),
                           env=dict(os.environ, RASTAN_PALETTE_POLICY_DIR=str(policy)),
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    cl = Client(port)
    try:
        for _ in range(240):
            try:
                if cl.get("/api/profiles")[0] == 200:
                    break
            except Exception:
                pass
            time.sleep(0.25)
        res = work / "driver_log.txt"
        win = lambda p: subprocess.check_output(["wslpath", "-w", str(p)], text=True).strip()
        subprocess.run(["py.exe", "-3", win(Path(__file__)), "--driver", "--url", f"http://localhost:{port}/",
                        "--out", win(out), "--result", win(res), "--chrome", args.chrome]
                       + (["--sizes", args.sizes] if args.sizes else []), text=True)
        text = res.read_text(encoding="utf-8") if res.exists() else "driver produced no log\n"
    finally:
        srv.terminate()
        try:
            srv.wait(10)
        except subprocess.TimeoutExpired:
            srv.kill()
        shutil.rmtree(work, ignore_errors=True)
    (out / "capture_log.txt").write_text(text)
    print(text)
    print("screenshots:", out)
    return 1 if "ERROR" in text else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--driver", action="store_true")
    ap.add_argument("--label", default="after")
    ap.add_argument("--url"); ap.add_argument("--out"); ap.add_argument("--result")
    ap.add_argument("--chrome", default=CHROME_DEFAULT)
    ap.add_argument("--sizes", help="comma list like 1920x1080,1280x720 (default: all three)")
    a = ap.parse_args()
    return driver(a) if a.driver else orchestrate(a)


if __name__ == "__main__":
    raise SystemExit(main())
