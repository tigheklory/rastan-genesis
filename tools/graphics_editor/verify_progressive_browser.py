#!/usr/bin/env python3
"""PROMT-ID-0287 real-browser verification of the progressive Palette Composer UI.

WSL side (default):  starts the real server (server.py) on a DISPOSABLE profile directory holding
byte-identical copies of Test.json, Test_2_0.json and Cody's reference Test_3_0.json, branches a
disposable v2 working profile, then runs THIS file under Windows Python (``py.exe -3 ... --driver``).

Driver side (--driver): launches its OWN throwaway headless Chrome (separate temporary user-data-dir;
DevTools on Windows loopback only), loads the editor, and operates the actual UI controls: profile
selector, Progressive tab, geography rows, sunset/state selectors, palette swatches, edit target,
colour input, Preview/Apply, Save/Reload, the mapping editor, and the legacy view.  Only that Chrome
process tree is stopped afterwards.  Screenshots are saved as evidence.

Run (WSL):  python3 tools/graphics_editor/verify_progressive_browser.py
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHROME_DEFAULT = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


# ============================================================================== driver (Windows)
class WS:
    """Minimal RFC 6455 client (stdlib only) for the Chrome DevTools protocol."""

    def __init__(self, url):
        u = urllib.parse.urlparse(url)
        self.s = socket.create_connection((u.hostname, u.port), timeout=120)
        key = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall((f"GET {u.path} HTTP/1.1\r\nHost: {u.hostname}:{u.port}\r\nUpgrade: websocket\r\n"
                        f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        resp = b""
        while b"\r\n\r\n" not in resp:
            resp += self.s.recv(4096)
        head, self.buf = resp.split(b"\r\n\r\n", 1)
        if b" 101 " not in head.split(b"\r\n")[0]:
            raise RuntimeError("websocket handshake failed: %r" % head[:120])

    def _exact(self, n):
        while len(self.buf) < n:
            chunk = self.s.recv(1 << 20)
            if not chunk:
                raise EOFError("devtools socket closed")
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def send(self, text):
        data = text.encode()
        n = len(data)
        hdr = bytearray([0x81])
        if n < 126:
            hdr.append(0x80 | n)
        elif n < 65536:
            hdr.append(0x80 | 126); hdr += struct.pack(">H", n)
        else:
            hdr.append(0x80 | 127); hdr += struct.pack(">Q", n)
        mask = os.urandom(4)
        masked = bytes(b ^ mask[i & 3] for i, b in enumerate(data))
        self.s.sendall(bytes(hdr) + mask + masked)

    def recv(self):
        msg = b""
        while True:
            b1, b2 = self._exact(2)
            op, n = b1 & 0x0F, b2 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._exact(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._exact(8))[0]
            mask = self._exact(4) if b2 & 0x80 else None
            payload = self._exact(n)
            if mask:
                payload = bytes(b ^ mask[i & 3] for i, b in enumerate(payload))
            if op == 8:
                raise EOFError("devtools closed")
            if op == 9:
                continue
            msg += payload
            if b1 & 0x80:
                return msg.decode()


class CDP:
    def __init__(self, ws_url):
        self.ws = WS(ws_url)
        self.n = 0

    def call(self, method, **params):
        self.n += 1
        my = self.n
        self.ws.send(json.dumps({"id": my, "method": method, "params": params}))
        while True:
            m = json.loads(self.ws.recv())
            if m.get("method") == "Page.javascriptDialogOpening":
                self.ws.send(json.dumps({"id": 10 ** 6 + self.n, "method": "Page.handleJavaScriptDialog",
                                         "params": {"accept": True}}))
            if m.get("id") == my:
                if "error" in m:
                    raise RuntimeError(f"{method}: {m['error']}")
                return m.get("result", {})

    def js(self, expr):
        r = self.call("Runtime.evaluate", expression=expr, awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in r:
            raise RuntimeError("JS error: %s" % json.dumps(r["exceptionDetails"])[:600])
        return r.get("result", {}).get("value")

    def wait(self, cond, timeout=90, what=""):
        end = time.time() + timeout
        while time.time() < end:
            try:
                if self.js(cond):
                    return True
            except RuntimeError:
                pass
            time.sleep(0.3)
        raise TimeoutError(f"timed out waiting for {what or cond}")

    def shot(self, path):
        data = self.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)["data"]
        Path(path).write_bytes(base64.b64decode(data))


def driver(args):
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    udd = tempfile.mkdtemp(prefix="p0287_chrome_")
    s = socket.socket(); s.bind(("127.0.0.1", 0)); dport = s.getsockname()[1]; s.close()
    proc = subprocess.Popen([args.chrome, "--headless=new", "--disable-gpu", "--no-first-run",
                             "--no-default-browser-check", f"--user-data-dir={udd}",
                             f"--remote-debugging-port={dport}", "--remote-debugging-address=127.0.0.1",
                             "--window-size=1680,1300", "about:blank"])
    results = []

    def check(n, name, ok, detail=""):
        results.append({"n": n, "check": name, "pass": bool(ok), "detail": detail})
        print(f"{'PASS' if ok else 'FAIL'} {n}. {name}" + (f" — {detail}" if detail and not ok else ""), flush=True)

    try:
        tgt = None
        for _ in range(120):
            try:
                tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{dport}/json/list", timeout=2).read())
                tgt = next(t for t in tabs if t.get("type") == "page")
                break
            except Exception:
                time.sleep(0.25)
        if tgt is None:
            raise RuntimeError("headless Chrome did not expose a page target")
        c = CDP(tgt["webSocketDebuggerUrl"])
        c.call("Page.enable"); c.call("Runtime.enable")
        c.call("Emulation.setDeviceMetricsOverride", width=1680, height=1300, deviceScaleFactor=1, mobile=False)
        c.call("Page.navigate", url=args.url)
        c.wait("document.readyState==='complete' && typeof POL!=='undefined' && POL && !!window.PROG", what="editor boot")
        ua = c.js("navigator.userAgent")
        # Test-page instrumentation only: capture alert/confirm text instead of blocking dialogs.
        c.js("window.__alerts=[];window.alert=m=>window.__alerts.push(String(m));window.confirm=()=>true;true")
        pid = args.profile
        c.wait(f"[...document.querySelectorAll('#profile option')].some(o=>o.value==='{pid}')", what="profile list")
        c.js(f"(()=>{{const s=document.querySelector('#profile');s.value='{pid}';s.dispatchEvent(new Event('change'));return true}})()")
        c.wait(f"POL && POL.profile_id==='{pid}' && isV2()", what="v2 profile load")
        check(1, "v2 profile selected in the real profile selector loads through the v2 path",
              c.js("document.querySelector('#pstatus').textContent.includes('palette-profile/v2')"),
              c.js("document.querySelector('#pstatus').textContent"))
        c.js("document.querySelector('.tabs button[data-t=progressive]').click();true")
        c.wait("document.querySelector('#center') && document.querySelector('#center').textContent.includes('Effective L0')",
               what="progressive panel")
        rows = c.js("[...document.querySelectorAll('#list .row')].map(r=>r.firstChild.textContent)")
        check(2, "Progressive tab lists the scene's geographies", len(rows) == 20, f"{len(rows)} geographies")
        # geography + original event selection
        def pick_geo(g):
            c.js(f"[...document.querySelectorAll('#list .row')].find(r=>r.firstChild.textContent==='{g}').click();true")
            c.wait(f"PROG.state.res && PROG.state.res.geography==='{g}' && document.querySelector('#scopebar').textContent.endsWith(' · {g}')",
                   what=f"geography {g}")

        def pick_state(st):
            c.js("(()=>{const s=[...document.querySelectorAll('#center select')].find(x=>[...x.options].some(o=>o.value==='initializer'));"
                 f"s.value='{st}';s.dispatchEvent(new Event('change'));return true}})()")
            c.wait(f"PROG.state.res && PROG.state.res.state==='{st}'", what=f"state {st}")

        def pick_row(r):
            c.js("(()=>{const s=[...document.querySelectorAll('#center select')].find(x=>[...x.options].some(o=>o.textContent.startsWith('row ')));"
                 f"s.value='{r}';s.dispatchEvent(new Event('change'));return true}})()")
            c.wait(f"PROG.state.res && PROG.state.res.sunset==='{r}'", what=f"row {r}")

        def swatch_title(slot):
            return c.js(f"([...document.querySelectorAll('#center .sw')].find(b=>b.title.startsWith('{slot} '))||{{}}).title")

        pick_geo("waterfall")
        init_314 = swatch_title("3/14")
        pick_state("active_1")
        act_314 = swatch_title("3/14")
        c.shot(out / "01_waterfall_active_1.png")
        check(3, "original animation-state selector changes the displayed effective L3:14 (writer badge shown)",
              init_314 != act_314 and "writer:waterfall" in act_314, f"{init_314} -> {act_314}")
        check(14, "progressive scope shows a single effective palette and hides legacy controls",
              c.js("""document.querySelector('#scopebar').textContent.includes('PAL-R3-S1-PLANEA-OUTDOOR') &&
                      [...document.querySelectorAll('.legacy-palette-panel, #subroundpanel')]
                        .every(p => getComputedStyle(p).display === 'none') &&
                      document.querySelectorAll('.progressive-palette .sw').length === 64"""))
        c.call("Emulation.setDeviceMetricsOverride", width=560, height=540, deviceScaleFactor=1, mobile=False)
        check(15, "short and narrow viewport keeps all swatches reachable without shrinking them",
              c.js("""(() => {
                  const palette=document.querySelector('.progressive-palette');
                  const last=palette.querySelector('.progressive-palette-row:last-child .sw:last-child');
                  palette.scrollLeft=palette.scrollWidth;
                  const main=document.querySelector('#main'), center=document.querySelector('#center');
                  return getComputedStyle(main).flexDirection==='column' &&
                    center.scrollHeight>center.clientHeight && palette.scrollLeft>0 &&
                    last.getBoundingClientRect().width===parseFloat(getComputedStyle(last).width) && last.getBoundingClientRect().width>=30 &&
                    last.getBoundingClientRect().right<=palette.getBoundingClientRect().right;
              })()"""))
        c.call("Emulation.clearDeviceMetricsOverride")
        pick_geo("57_58")
        pick_row("4"); r4 = c.js("PROG.state.res.words.join()")
        pick_row("5"); r5 = c.js("PROG.state.res.words.join()")
        check(4, "original sunset-row selector is separate from the animation state and changes L2", r4 != r5)
        # previews bound to the selected effective configuration
        pick_geo("waterfall")
        pick_state("initializer")
        tb = c.js("Object.values(PROG.state.res.assignments).find(k=>{const x=PROG.state.res.bindings[k];"
                  "return x.line===3&&Object.values(x.index_map).some(v=>v===14||v===15)})")
        loaded = (f"(()=>{{const i=[...document.querySelectorAll('#center img')].find(i=>i.title==='{tb}');"
                  "return i&&i.src.startsWith('data:image/png')})()")
        c.wait(loaded, what="tile preview (initializer)")
        tile_before = [tb, c.js(f"[...document.querySelectorAll('#center img')].find(i=>i.title==='{tb}').src")]
        pick_state("active_1")
        c.wait(loaded, what="tile preview (active_1)")
        tile_after = c.js(f"[...document.querySelectorAll('#center img')].find(i=>i.title==='{tb}').src")
        c.wait("[...document.querySelectorAll('#center img')].filter(i=>i.title.includes(':')&&i.src.startsWith('data:')).length>=1",
               what="sprite previews")
        nimg = c.js("[...document.querySelectorAll('#center img')].filter(i=>i.src.startsWith('data:image/png')).length")
        spr = c.js("[...document.querySelectorAll('#center img')].filter(i=>i.title.includes(':')&&i.src.startsWith('data:')).length")
        check(5, "tile AND sprite previews render through the selected effective configuration",
              tile_before[1] != tile_after and spr >= 1, f"{nimg} images; {spr} sprite usages; tile {tile_before[0]}")
        # shared edit with subscriber preview, then local edit isolation
        pick_geo("entry-46")

        def open_slot(slot):
            c.js(f"[...document.querySelectorAll('#center .sw')].find(b=>b.title.startsWith('{slot} ')).click();true")
            c.wait("[...document.querySelectorAll('#props button')].some(b=>b.textContent==='Preview edit')", what=f"slot {slot} editor")

        def edit(target, value, button="Apply"):
            c.js(f"(()=>{{const s=[...document.querySelectorAll('#props select')].find(x=>[...x.options].some(o=>o.value==='{target}'));"
                 f"s.value='{target}';const i=document.querySelector('#props input');i.value='{value}';i.dispatchEvent(new Event('change'));return true}})()")
            c.js(f"[...document.querySelectorAll('#props button')].find(b=>b.textContent==='{button}').click();true")

        open_slot("3/3")
        badge = swatch_title("3/3")
        edit("shared", "0x0444", "Preview edit")
        c.wait("document.querySelector('#props .mono:last-child').textContent.includes('effective change(s) across')", what="preview")
        prev = c.js("document.querySelector('#props .mono:last-child').textContent")
        c.shot(out / "02_shared_edit_preview.png")
        edit("shared", "0x0444", "Apply")
        c.wait("PROG.state.res.slots['3/3'].word==='0x0444'", what="shared apply")
        pick_geo("46-47")
        peer = c.js("PROG.state.res.slots['3/3'].word")
        check(6, "shared edit: subscriber/write-set preview shown before Apply; peer geography follows",
              "shared @" in badge and "46-47" in prev and peer == "0x0444", f"badge={badge[:60]} peer={peer} preview={prev[:700]}")
        before_entry = None
        pick_geo("entry-46"); before_entry = c.js("PROG.state.res.slots['3/5'].word")
        pick_geo("46-47")
        open_slot("3/5")
        edit("local", "0x0222", "Apply")
        c.wait("PROG.state.res.slots['3/5'].word==='0x0222'", what="local apply")
        pick_geo("entry-46")
        check(7, "local geography edit does not alter another geography", c.js("PROG.state.res.slots['3/5'].word") == before_entry)
        # manual L0 donor edit
        open_slot("0/4")
        opts = c.js("[...document.querySelectorAll('#props select')].flatMap(s=>[...s.options].map(o=>o.value))")
        edit("donor", "0x0444", "Apply")
        c.wait("PROG.state.res.slots['0/4'].word==='0x0444'", what="donor apply")
        pick_geo("61_exit")
        check(8, "manual L0 edit through the linked donor propagates to other R3 geographies",
              "donor" in opts and c.js("PROG.state.res.slots['0/4'].word") == "0x0444")
        # automatic operation blocked in the UI path
        c.js("window.__alerts=[];autoFill(0);true")
        check(9, "automatic operation in the UI is refused for v2", any("disabled" in a for a in c.js("window.__alerts")),
              c.js("window.__alerts"))
        # mapping edit through the binding editor
        pick_geo("46-47")
        bid = c.js("Object.values(PROG.state.res.assignments).find(k=>{const x=PROG.state.res.bindings[k];"
                   "return x.opaque_pens.length>=2&&!x.equivalence&&!x.exception})")
        use = c.js(f"PROG.state.res.bindings['{bid}'].use")
        c.js(f"[...document.querySelectorAll('#center .row')].find(r=>r.querySelector('img')&&r.querySelector('img').title==='{bid}').click();true")
        c.wait("[...document.querySelectorAll('#props button')].some(b=>b.textContent==='Apply mapping edit')", what="mapping editor")
        c.js("(()=>{const sels=[...document.querySelectorAll('#props table select')].filter(s=>!s.disabled);"
             "const a=sels[0].value;sels[0].value=sels[1].value;sels[1].value=a;return true})()")
        c.js("[...document.querySelectorAll('#props button')].find(b=>b.textContent==='Apply mapping edit').click();true")
        c.wait(f"PROG.state.res && PROG.state.res.assignments['{use}'] && PROG.state.res.assignments['{use}']!=='{bid}'",
               what="mapping apply")
        nbid = c.js(f"PROG.state.res.assignments['{use}']")
        newpay = c.js(f"PROG.state.res.bindings['{nbid}'].payload")
        oldpay = c.js(f"POL.progressive.bindings['{bid}'].payload")
        c.shot(out / "03_mapping_edit.png")
        check(10, "mapping editor applies a local index-map edit with a regenerated payload identity",
              nbid != bid and newpay != oldpay, f"{bid} -> {nbid}")
        # undo/redo keep the progressive document
        c.js("undo();true"); und = c.js(f"POL.progressive.scenes['PAL-R3-S1-PLANEA-OUTDOOR'].geographies['46-47'].assignments['{use}']")
        c.js("redo();true"); red = c.js(f"POL.progressive.scenes['PAL-R3-S1-PLANEA-OUTDOOR'].geographies['46-47'].assignments['{use}']")
        check(11, "undo/redo restore and reapply progressive data", und == bid and red == nbid, f"{und} / {red}")
        # save, reload, verify persistence
        c.js("document.querySelector('#save').click();true")
        c.wait("document.querySelector('#dirty').textContent==='saved'", what="save")
        c.js("document.querySelector('#reload').click();true")
        c.wait(f"POL && POL.profile_id==='{pid}' && POL._v2 && !DIRTY", what="reload")
        time.sleep(1.0)
        persisted = c.js("(()=>{const g=POL.progressive.scenes['PAL-R3-S1-PLANEA-OUTDOOR'].geographies;"
                         "const r=g['entry-46'].tpl['3/3'];return [r, POL.progressive.shared_colors[r.slice(1)],"
                         f"g['46-47'].tpl['3/5'], POL.context_policies['context:gameplay.r01.p01'].tpl['0']['4'], g['46-47'].assignments['{use}']]}})()")
        check(12, "Save then Reload persists shared ID, local override, L0 donor edit and mapping edit",
              persisted[0].startswith("@") and persisted[1] == "0x0444" and persisted[2] == "0x0222"
              and persisted[3] == "0x0444" and persisted[4] == nbid, persisted)
        # legacy profile in the same UI
        c.js("(()=>{const s=document.querySelector('#profile');s.value='Test_2_0';s.dispatchEvent(new Event('change'));return true})()")
        c.wait("POL && POL.profile_id==='Test_2_0'", what="legacy load")
        c.js("document.querySelector('.tabs button[data-t=objects]').click();document.querySelector('.tabs button[data-t=progressive]').click();true")
        time.sleep(1.0)
        c.shot(out / "04_legacy_test_2_0.png")
        check(13, "legacy Test 2.0 loads in the same UI (legacy editor, progressive tab declines)",
              not c.js("isV2()") and "palette-profile/v2 profiles only" in c.js("document.querySelector('#list').textContent")
              and c.js("[...document.querySelectorAll('.legacy-palette-panel')].every(p=>getComputedStyle(p).display!=='none')"))
        return results, ua
    except Exception as e:
        results.append({"n": "error", "check": "driver step failed", "pass": False, "detail": f"{type(e).__name__}: {e}"})
        print("DRIVER ERROR", e, flush=True)
        try:
            c.shot(out / "99_failure.png")
        except Exception:
            pass
        return results, None
    finally:
        try:
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
        except Exception:
            pass
        shutil.rmtree(udd, ignore_errors=True)


# ============================================================================== orchestrator (WSL)
def orchestrate(args):
    sys.path.insert(0, str(HERE))
    import profile_resolution as pr
    from verify_progressive_editor_roundtrip import Client, free_port
    evidence = Path(args.evidence_dir).resolve() if args.evidence_dir else (
        pr.ROOT / "analysis/graphics_optimizer/progressive_palette_implementation/browser")
    evidence.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="p0287_browser_"))
    policy = work / "editor_policy"; policy.mkdir()
    for pid in ("Test", "Test_2_0"):
        (policy / f"{pid}.json").write_bytes((pr.POLICY_DIR / f"{pid}.json").read_bytes())
    (policy / "Test_3_0.json").write_bytes((pr.CONTRACT_DIR / "Test_3_0.json").read_bytes())
    (policy / "profile_manifest.json").write_text(json.dumps({"active": "Test_2_0", "profiles": [
        {"profile_id": "Test", "display_name": "Test"}, {"profile_id": "Test_2_0", "display_name": "Test 2.0"},
        {"profile_id": "Test_3_0", "display_name": "Test 3.0 (REFERENCE COPY, disposable)"}]}, indent=1))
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
        st, d = cl.post("/api/profile/branch", {"source": "Test_3_0", "profile_id": "disposable_browser_v2"})
        assert st == 200, d
        res_file = work / "driver_results.json"
        win = lambda p: subprocess.check_output(["wslpath", "-w", str(p)], text=True).strip()
        r = subprocess.run(["py.exe", "-3", win(Path(__file__)), "--driver", "--url", f"http://localhost:{port}/",
                            "--profile", "disposable_browser_v2", "--out", win(evidence),
                            "--result", win(res_file), "--chrome", args.chrome], text=True)
        data = json.loads(res_file.read_text()) if res_file.exists() else {"results": [], "error": "driver failed"}
    finally:
        srv.terminate()
        try:
            srv.wait(10)
        except subprocess.TimeoutExpired:
            srv.kill()
        shutil.rmtree(work, ignore_errors=True)
    passed = sum(x["pass"] for x in data.get("results", []))
    total = len(data.get("results", []))
    report = {"tool": "verify_progressive_browser.py", "promt": "PROMT-ID-0287",
              "platform": "headless Google Chrome (Windows host) driven over the DevTools protocol; "
                          "real DOM controls of the live Palette Composer served from WSL",
              "user_agent": data.get("user_agent"), "passed": passed, "total": total,
              "status": "PASS" if total and passed == total else "FAIL",
              "screenshots": sorted(p.name for p in evidence.glob("*.png")), **data}
    (evidence / "browser_results.json").write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    print(f"\nPROGRESSIVE_BROWSER {report['status']} ({passed}/{total}) -> {evidence / 'browser_results.json'}")
    return 0 if report["status"] == "PASS" else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--driver", action="store_true")
    ap.add_argument("--url"); ap.add_argument("--profile"); ap.add_argument("--out"); ap.add_argument("--result")
    ap.add_argument("--chrome", default=CHROME_DEFAULT)
    ap.add_argument("--evidence-dir", help="write browser comparison results to this directory")
    args = ap.parse_args()
    if not args.driver:
        return orchestrate(args)
    err = None
    try:
        results, ua = driver(args)
    except Exception as e:                       # record the failure honestly
        results, ua, err = [], None, f"{type(e).__name__}: {e}"
        print("DRIVER ERROR", err, flush=True)
    Path(args.result).write_text(json.dumps({"results": results, "user_agent": ua, "error": err}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
