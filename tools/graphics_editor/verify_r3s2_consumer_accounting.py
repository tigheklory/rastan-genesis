#!/usr/bin/env python3
"""PROMT-ID-0341 real-browser verification: accurate R3-S2 palette consumer accounting (Palette Composer v0.15.0).

Disposable copy of editor_policy/, a branched copy of Test 3.0, headless Windows Chrome (same harness as 0333/0338).

  1  "Explain palette availability" for R3-S2: Lines 0/1/3 before (0338 accounting) and after.
  2  Flying Demon qualification: PROVEN_ABSENT from original arcade source (manifest said UNRESOLVED); bats
     CONDITIONAL_PROVEN at record 64.
  3  Consumer explanations: Line 0 (persistent player/weapon, presentation, confirmed/conditional actors,
     unresolved rewards), Line 1 (all proven absent -> available), Line 3 (current runtime terrain), and the
     unassigned terrain requirement.
  4  Green Sword Knight Derive -> Line 1 and Auto-fill (picks Line 1; Line 0 = Rastan, Line 3 = runtime terrain do
     not fit); Derive -> Line 3 shows the terrain conflict; Apply / Undo / Redo / Save / Reload.
  5  Other stages and production profiles unchanged; R2-S2 (a producer stage) accounting is not affected by the
     R3-S2 evidence.
  6  Offline: every source-evidence check re-derived from the arcade program passes; production sprite generator
     byte-identical; production profiles + registry byte-identical.

    python3 tools/graphics_editor/verify_r3s2_consumer_accounting.py
        -> analysis/graphics_optimizer/r3s2_consumer_accounting/*.png + results.json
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
from verify_subround_sprite_mapping import JS_PREVIEW, CANON, sha  # noqa: E402

PROFILE = "Test_3_0"
COPY = "acc0341_disposable"
OUTDIR = ROOT / "analysis/graphics_optimizer/r3s2_consumer_accounting"
R3S2 = "PAL-R3-S2-PLANEA-CASTLE"
KNIGHT = "object:castle.green_sword_knight.r3.n3"
DEMON = "usage:flying_demon:bank0x35"
STATUS = "authored_pending_native_producer"
JS_CTX = "JSON.stringify((POL.context_policies||{})['%s']||null)" % R3S2
JS_EFF = "JSON.stringify((()=>{const s=SCOPE;SCOPE='%s';try{return [0,1,2,3].map(l=>[...Array(16)].map((_,i)=>effCramAt(l,i)))}finally{SCOPE=s}})())"


def driver(args):
    import socket
    import urllib.request
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    udd = tempfile.mkdtemp(prefix="p0341_chrome_")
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

        def stage(sr, scene):
            c.js(f"window.srpSelect('{sr}');true")
            c.wait(f"ACTIVE_SCENE==='{scene}'", 90, sr); settle(1.5)
            c.wait("!!document.querySelector('#list .row.sprow')", 60, "sprite rows")

        def pick(key):
            ok = c.js(f"""(()=>{{const rows=[...document.querySelectorAll('#list .row.sprow')];
              for(const r of rows){{r.click();if(U&&MK(U)==='{key}')return true;}}return false}})()""")
            settle(1.0)
            c.wait("!!document.querySelector('#uscope') && !!document.querySelector('#previews img.pimg')", 60, "family panel")
            settle(1.0)
            return ok

        def scope(id_):
            c.js(f"document.querySelector('#uscope button[data-uscope={id_}]').click();true"); settle(0.8)

        def explain():
            c.js("window.LPOP && (LPOP._acc0=LPOP.accounting);document.querySelector('#uscope button[data-act=uexplain]').click();true")
            c.wait("!!document.querySelector('#lpexplain')", 180, "accounting panel"); settle(1.0)
            return J("JSON.stringify(LPOP.accounting)")

        def proposal(sel):
            c.js(f"document.querySelector('{sel}').click();true")
            c.wait("!!(window.LPOP && LPOP.proposal) || /Not possible/.test(document.querySelector('#status').textContent)", 180, "proposal")
            settle(1.2)
            return J("JSON.stringify(LPOP.proposal?(({res})=>({line:res.line,fits:res.fits,written:res.written,mapping:res.mapping||null,summary:res.summary,"
                     "available:res.accounting.available,protected:res.accounting.protected,classes:res.accounting.classes,candidates:res.candidates||null,"
                     "conflict:res.conflict||null,producer:res.producer,pens:res.pens}))(LPOP.proposal):null)")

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
        check("editor is v0.15.0 or later", c.js("document.querySelector('#appver').textContent") in ("v0.15.0", "v0.16.0", "v0.17.0", "v0.18.0", "v0.19.0", "v0.19.1", "v0.19.2", "v0.19.3", "v0.20.0", "v0.21.0", "v0.22.0"))
        others0 = c.js(f"{CANON}(Object.fromEntries(Object.entries(POL.context_policies||{{}}).filter(([k])=>k!=='{R3S2}')))")
        root0 = c.js(f"{CANON}([POL.usage_palette_mappings,POL.target_palette_lines,POL.progressive])")
        eff0 = {sc: J(JS_EFF % sc) for sc in ("PAL-R2-S2-PLANEA-CASTLE", "PAL-R3-S3-PLANEA-BOSS", "context:gameplay.r01.p01")}

        c.js("document.querySelector('.tabs button[data-t=objects]').click();true"); settle(1.2)
        stage("R3-S2", R3S2)
        pick(KNIGHT); scope("local")
        acc = explain()
        L = acc["lines"]
        shot("01_r3s2_palette_availability")
        av = {ln: (len(L[ln]["available"]), len(L[ln]["accounting_0338_available"])) for ln in ("0", "1", "3")}
        facts["availability_now_vs_0338"] = av
        check("R3-S2 availability before → after: Line 0 0 → 0 (Rastan), Line 1 1 → 15 (all readers proven absent), Line 3 15 → 0 (current runtime terrain)",
              av == {"0": (0, 0), "1": (15, 1), "3": (0, 15)}, av)
        ev = (acc.get("evidence") or {}).get("identities") or {}
        fd = ev.get("enemy.flying_demon") or {}
        demon_rows = [r for e in L["1"]["entries"] for r in e["readers"] if r["key"] == DEMON]
        txt = c.js("document.querySelector('#lpdemon').textContent")
        check("Flying Demon in R3-S2: PROVEN_ABSENT from the original arcade program (manifest UNRESOLVED) — the panel shows the creator / record-route / boundary-clear evidence, and its Line-1 entries no longer reserve",
              fd.get("status") == "PROVEN_ABSENT" and demon_rows and all(r["class"] == "absent" and r["manifest_status"] == "UNRESOLVED" and r["status"] == "PROVEN_ABSENT" for r in demon_rows)
              and "0x45342" in txt and "0x3A67A" in txt and all(ch["pass"] for ch in acc["evidence"]["checks"]),
              {"status": fd.get("status"), "evidence": fd.get("evidence")})
        check("bats re-qualified from source: large and small bat CONDITIONAL_PROVEN in R3-S2 (record 64 → 0x45B18)",
              (ev.get("enemy.large_bat") or {}).get("status") == "CONDITIONAL_PROVEN" and (ev.get("enemy.small_bat") or {}).get("status") == "CONDITIONAL_PROVEN"
              and (ev.get("enemy.large_bat") or {}).get("records") == [64])
        cl0 = set(L["0"]["classes"]); cl1 = set(L["1"]["classes"]); cl3 = set(L["3"]["classes"])
        unres0 = sorted({r["key"] for e in L["0"]["entries"] for r in e["readers"] if r["class"] == "unresolved"})
        check("Line 0 explanation: persistent player/weapon, persistent presentation (HUD), confirmed actor, conditional actors, proven-absent and unresolved actors (kept protected) — every entry protected",
              {"player", "presentation", "present", "conditional", "absent", "unresolved"} <= cl0 and len(L["0"]["protected"]) == 16, {"classes": sorted(cl0), "unresolved": unres0})
        check("Line 1 explanation: every reader proven absent from R3-S2 (none reserves) — entries 1-15 available", cl1 == {"absent"} and L["1"]["available"] == list(range(1, 16)))
        tr = acc["terrain_requirement"] or {}
        check("Line 3 explanation: the CURRENT runtime draws R3-S2's unauthored terrain on Line 3 (raw arcade pens 1-15) → protected; the terrain requirement is reported as UNASSIGNED (no authored palette consumed)",
              cl3 == {"terrain_runtime"} and L["3"]["runtime_terrain_pens"] == list(range(1, 16)) and not tr.get("producer_consumes_authoring")
              and tr.get("status", "").startswith("UNASSIGNED") and tr.get("usages") == 249 and len(tr.get("banks") or {}) == 8,
              {k: tr.get(k) for k in ("usages", "distinct_rgb", "status", "runtime_assignment")})
        c.js("document.querySelectorAll('#lpexplain details').forEach(d=>d.open=true);true"); settle(0.5)
        shot("02_r3s2_entry_explanations")

        # knight Derive -> Line 1 (corrected), Auto-fill, Derive -> Line 3 conflict
        p1 = proposal('#uscope button[data-act=uderive][data-line="1"]')
        shot("03_knight_derive_line1")
        check("Green Sword Knight Derive → Line 1 now fits: %s reused + %s new, only available entries written, producer accepts" % (p1["summary"].get("reused"), p1["summary"].get("added")),
              p1["fits"] and set(int(e) for e in p1["written"]) <= set(p1["available"]) and p1["producer"]["ok"], p1["summary"])
        c.js("document.querySelector('#lpcancel').click();true"); settle(0.5)
        p3 = proposal('#uscope button[data-act=uderive][data-line="3"]')
        shot("04_knight_derive_line3_terrain_conflict")
        cf = p3["conflict"] or {}
        check("Derive → Line 3 is refused by the terrain accounting: 0 available, every protected entry names the runtime terrain; nothing changes",
              p3["fits"] is False and cf.get("available_entries") == [] and all(any("runtime terrain" in w for w in x["why"]) for x in cf.get("protected") or [])
              and c.js(JS_CTX) == "null", cf.get("reason"))
        c.js("document.querySelector('#lpcancel').click();true"); settle(0.5)
        pa = proposal("#uscope button[data-act=uauto]")
        cand = {x["line"]: x for x in pa["candidates"]}
        check("Auto-fill uses the corrected accounting: picks Line 1; Line 0 (Rastan) and Line 3 (runtime terrain) do not fit",
              pa["fits"] and pa["line"] == 1 and not cand[0]["fits"] and not cand[3]["fits"], pa["candidates"])
        c.js("document.querySelector('#lpapply').click();true"); settle(1.5)
        ctx = J(JS_CTX)
        km = (ctx or {}).get("usage_palette_mappings", {}).get(KNIGHT) or {}
        pv = J(JS_PREVIEW)
        shot("05_knight_autofill_line1_applied")
        check("Apply: one R3-S2-only knight mapping on Line 1 (%s), preview matches; R3-S2 Lines 0/3 words unchanged" % STATUS,
              km.get("line") == 1 and km.get("status") == STATUS and pv["match"] and pv["line"] == 1
              and J(JS_EFF % R3S2)[3] == L["3"]["words"] and J(JS_EFF % R3S2)[0] == L["0"]["words"], km)
        before = c.js(JS_CTX)
        c.js("document.querySelector('#undo').click();true"); settle(1.0)
        u = c.js(JS_CTX)
        c.js("document.querySelector('#redo').click();true"); settle(1.0)
        check("Undo removes colours + mapping in one step; Redo restores", u in ("null", "{}") and c.js(JS_CTX) == before, u)
        saved = c.js(f"{CANON}((POL.context_policies||{{}})['{R3S2}'])")
        c.js("document.querySelector('#save').click();true")
        c.wait("!DIRTY && /saved/.test(document.querySelector('#dirty').textContent)", 120, "save")
        c.js("document.querySelector('#reload').click();true"); settle(2.0)
        c.wait(f"POL && POL.profile_id==='{COPY}' && !DIRTY", 120, "reload"); settle(1.5)
        check("Save → Reload persists the R3-S2 mapping and colours", c.js(f"{CANON}((POL.context_policies||{{}})['{R3S2}'])") == saved)
        stage("R3-S2", R3S2)
        pick(KNIGHT); scope("local")
        acc2 = explain()
        k1 = set(km["index_map"].values())
        shot("06_availability_after_knight")
        l1 = acc2["lines"]["1"]
        check("after the knight is authored, its %d Line-1 entries are protected as a confirmed R3-S2 actor (stage scope); the other %d stay available" % (len(k1), 15 - len(k1)),
              all(any(r["key"] == KNIGHT and r["class"] == "present" and r["scope"] == "stage" for r in l1["entries"][e]["readers"]) for e in k1)
              and sorted(l1["available"]) == sorted(set(range(1, 16)) - k1), {"knight_entries": sorted(k1), "available": l1["available"]})
        check("other stages unchanged: R1 phase, R2-S2, R3-S3 effective palettes identical; other contexts and game mappings / root lines / R3-S1 bindings byte-identical",
              {sc: J(JS_EFF % sc) for sc in eff0} == eff0
              and c.js(f"{CANON}(Object.fromEntries(Object.entries(POL.context_policies||{{}}).filter(([k])=>k!=='{R3S2}')))") == others0
              and c.js(f"{CANON}([POL.usage_palette_mappings,POL.target_palette_lines,POL.progressive])") == root0)
        stage("R2-S2", "PAL-R2-S2-PLANEA-CASTLE")
        pick("object:item.reward.kind04"); scope("local")
        r2 = explain()
        shot("07_r2s2_accounting_unchanged")
        check("R2-S2 (a Layer-A producer stage): the R3-S2 source evidence is not applied and no runtime-terrain substitution is made (its authored terrain is what the producer reads) — accounting equals the 0338 rules",
              r2.get("evidence") is None and all(r2["lines"][l]["available"] == r2["lines"][l]["accounting_0338_available"] for l in ("0", "1", "3"))
              and (r2["terrain_requirement"] or {}).get("producer_consumes_authoring") is True,
              {l: [len(r2["lines"][l]["available"]), len(r2["lines"][l]["accounting_0338_available"])] for l in ("0", "1", "3")})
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


def offline(policy, work):
    out = []
    import r3s2_consumer_evidence as ev
    d = ev.derive()
    out.append({"check": "offline: all %d source-evidence checks re-derived from the original arcade program pass" % len(d["checks"]),
                "pass": all(c["pass"] for c in d["checks"]) and d["identities"].get("enemy.flying_demon", {}).get("status") == "PROVEN_ABSENT",
                "detail": [c["check"] for c in d["checks"] if not c["pass"]]})
    saved = policy / (COPY + ".json")
    if not saved.exists():
        return out + [{"check": "offline: saved disposable profile exists", "pass": False, "detail": str(saved)}]
    prof = json.loads(saved.read_text())
    import profile_resolution as pr
    try:
        pr.validate_v2(prof, purpose="authoring", colors=pr.ArcadeColorSource()); v, err = True, ""
    except pr.ProfileError as e:
        v, err = False, str(e)
    out.append({"check": "offline: saved profile passes the shared v2 validation", "pass": v, "detail": err})
    prod_p = ROOT / "analysis/graphics_optimizer/editor_policy/Test_3_0.json"
    gen = {}
    for name, src in (("production", prod_p.read_bytes()), ("authored", pr.canonical_bytes(pr.strip_decoration(prof)))):
        dd = work / ("gen_" + name); dd.mkdir()
        (dd / "profile.json").write_bytes(src)
        r = subprocess.run([sys.executable, str(HERE / "gen_reindexed_pc090oj.py"), "--profile", str(dd / "profile.json"),
                            "--out", str(dd / "ed.bin"), "--manifest", str(dd / "man.json"), "--variants-inc", str(dd / "v.inc"),
                            "--variants-index", str(dd / "vi.json")], cwd=str(ROOT), capture_output=True, text=True, timeout=300)
        inc = [l for l in (dd / "v.inc").read_text().splitlines() if "profile_sha256=" not in l] if r.returncode == 0 else None
        gen[name] = {"rc": r.returncode, "region": sha(dd / "ed.bin") if r.returncode == 0 else None, "inc": inc}
    a, b = gen["production"], gen["authored"]
    out.append({"check": "offline producer: production sprite generator output byte-identical (stage-local mapping authored, pending native producer)",
                "pass": a["rc"] == 0 and b["rc"] == 0 and a["region"] == b["region"] and a["inc"] == b["inc"], "detail": ""})
    return out


def orchestrate(args):
    from verify_progressive_editor_roundtrip import Client, free_port
    out = Path(args.outdir).resolve() if args.outdir else OUTDIR.resolve()
    out.mkdir(parents=True, exist_ok=True)
    prod_dir = ROOT / "analysis/graphics_optimizer/editor_policy"
    guarded = [ROOT / "specs/palette_decisions.json", ROOT / "analysis/graphics_optimizer/pc090oj_gameplay_workload_manifest.json"]
    shas0 = {p.name: sha(p) for p in list(prod_dir.glob("*.json")) + guarded}
    work = Path(tempfile.mkdtemp(prefix="p0341_ui_")); policy = work / "editor_policy"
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
        data.setdefault("facts", {})["server_errors"] = [l for l in (work / "server.log").read_text(errors="replace").splitlines() if "Traceback" in l][-6:]
        extra.append({"check": "production editor profiles, specs/palette_decisions.json and the workload manifest are byte-identical before and after the run",
                      "pass": {p.name: sha(p) for p in list(prod_dir.glob("*.json")) + guarded} == shas0, "detail": len(shas0)})
    finally:
        srv.terminate()
        try:
            srv.wait(10)
        except subprocess.TimeoutExpired:
            srv.kill()
        shutil.rmtree(work, ignore_errors=True)
    data["checks"] = data["checks"] + extra
    npass = sum(c["pass"] for c in data["checks"])
    data.update({"tool": "verify_r3s2_consumer_accounting.py", "promt": "PROMT-ID-0341", "profile": PROFILE,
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
