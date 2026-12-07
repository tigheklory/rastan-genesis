#!/usr/bin/env python3
"""PROMT-ID-0287 live Palette Composer round-trip verification (programmatic HTTP, not a browser).

Starts the REAL server (tools/graphics_editor/server.py) against a DISPOSABLE profile directory
(RASTAN_PALETTE_POLICY_DIR) holding byte-identical copies of Test.json, Test_2_0.json and Cody's
reference Test_3_0.json, then exercises the 17 required editor behaviours through actual GET/POST.
The canonical editor_policy directory and Cody's contract directory are only read.

Run:  python3 tools/graphics_editor/verify_progressive_editor_roundtrip.py [--report PATH] [--keep]
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import profile_resolution as pr  # noqa: E402

C = pr.CONTRACT_DIR
SCENE = "PAL-R3-S1-PLANEA-OUTDOOR"
EFF = json.loads((C / "effective_configurations.json").read_text())
CASES = json.loads((C / "cases.json").read_text())
RESULTS = []


def check(n, name, ok, detail=""):
    RESULTS.append({"n": n, "check": name, "pass": bool(ok), "detail": detail})
    print(f"{'PASS' if ok else 'FAIL'} {n:>2}. {name}" + (f" — {detail}" if detail and not ok else ""))
    return ok


class Client:
    def __init__(self, port):
        self.base = f"http://127.0.0.1:{port}"

    def req(self, method, path, body=None):
        data = None if body is None else json.dumps(body).encode()
        r = urllib.request.Request(self.base + path, data=data, method=method,
                                   headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r, timeout=120) as resp:
                raw = resp.read()
                return resp.status, (json.loads(raw) if resp.headers.get("Content-Type", "").startswith("application/json") else raw)
        except urllib.error.HTTPError as e:
            raw = e.read()
            try:
                return e.code, json.loads(raw)
            except ValueError:
                return e.code, raw

    def get(self, path):
        return self.req("GET", path)

    def post(self, path, body):
        return self.req("POST", path, body)


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", type=Path,
                    default=pr.ROOT / "analysis/graphics_optimizer/progressive_palette_implementation/editor_roundtrip_results.json")
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()
    work = Path(tempfile.mkdtemp(prefix="p0287_editor_"))
    policy = work / "editor_policy"
    policy.mkdir()
    canon = {pid: (pr.POLICY_DIR / f"{pid}.json").read_bytes() for pid in ("Test", "Test_2_0")}
    for pid, raw in canon.items():
        (policy / f"{pid}.json").write_bytes(raw)
    fixture_raw = (C / "Test_3_0.json").read_bytes()
    (policy / "Test_3_0.json").write_bytes(fixture_raw)               # disposable copy of the reference
    (policy / "profile_manifest.json").write_text(json.dumps({"active": "Test_2_0", "profiles": [
        {"profile_id": "Test", "display_name": "Test"}, {"profile_id": "Test_2_0", "display_name": "Test 2.0"},
        {"profile_id": "Test_3_0", "display_name": "Test 3.0 (REFERENCE COPY, disposable)"}]}, indent=1))
    port = free_port()
    env = dict(os.environ, RASTAN_PALETTE_POLICY_DIR=str(policy))
    srv = subprocess.Popen([sys.executable, str(HERE / "server.py"), str(port)], env=env, cwd=str(HERE),
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    cl = Client(port)
    try:
        for _ in range(240):
            try:
                if cl.get("/api/profiles")[0] == 200:
                    break
            except Exception:
                pass
            time.sleep(0.25)
        run(cl, policy, canon, fixture_raw)
    finally:
        srv.terminate()
        try:
            srv.wait(10)
        except subprocess.TimeoutExpired:
            srv.kill()
        if not args.keep:
            shutil.rmtree(work, ignore_errors=True)
    passed = sum(r["pass"] for r in RESULTS)
    report = {"tool": "verify_progressive_editor_roundtrip.py", "promt": "PROMT-ID-0287",
              "platform": "programmatic HTTP against the live Palette Composer server (no browser)",
              "disposable_policy_dir": "temporary directory (deleted)" if not args.keep else str(policy),
              "fixture_sha256": pr.sha256(fixture_raw), "passed": passed, "total": len(RESULTS),
              "status": "PASS" if passed == len(RESULTS) else "FAIL", "results": RESULTS}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")
    print(f"\nPROGRESSIVE_EDITOR_ROUNDTRIP {report['status']} ({passed}/{len(RESULTS)}) -> {args.report}")
    return 0 if report["status"] == "PASS" else 1


def resolve(cl, pid, geo, sunset=None, state="initializer"):
    st, d = cl.post("/api/progressive/resolve", {"profile_id": pid, "params": {"scene": SCENE, "geo": geo,
                                                                               "sunset": sunset, "state": state}})
    assert st == 200, d
    return d


def render(cl, pid, geo, kind, ident, sunset=None, state="initializer"):
    st, d = cl.post("/api/progressive/render", {"profile_id": pid, "params": {"scene": SCENE, "geo": geo,
                    "sunset": sunset, "state": state, kind: ident, "z": 2}})
    assert st == 200, d
    return base64.b64decode(d["png_base64"])


def stored(policy, pid):
    return (policy / f"{pid}.json").read_bytes()


def run(cl, policy, canon, fixture_raw):
    E = CASES["edit"]
    # 1-2 legacy profiles load normally and are never rewritten
    ok = True
    for pid, schema in (("Test", "v0.2"), ("Test_2_0", "v0.4")):
        st, d = cl.get(f"/api/policy?p={pid}")
        ok &= st == 200 and d.get("schema_stored") == schema and "_v2" not in d and d.get("profile_id") == pid
    check(1, "Test and Test 2.0 load normally (legacy path)", ok)
    ok = all(stored(policy, pid) == raw for pid, raw in canon.items()) and all(
        (pr.POLICY_DIR / f"{pid}.json").read_bytes() == raw for pid, raw in canon.items())
    check(2, "Test/Test 2.0 stored bytes unchanged (disposable + canonical)", ok,
          {pid: pr.sha256(raw) for pid, raw in canon.items()})
    st, d = cl.get("/api/policy?p=no_such_profile")
    check(2.1, "explicitly selected missing profile -> 404, no default substitution", st == 404)
    # 3 reference v2 loads through the v2 path
    st, d = cl.get("/api/policy?p=Test_3_0")
    fixture = json.loads(fixture_raw)
    ok = st == 200 and d.get("_v2", {}).get("kind") == "v2" and d["_v2"]["base_sha256"] == pr.sha256(fixture_raw) \
        and d["progressive"] == fixture["progressive"] and d["line2_display"] == fixture["line2_display"]
    check(3, "reference v2 profile loads through the v2 path (stored root preserved, no decoration overwrite)", ok)
    # 4 geography resolution
    ok = True
    for rid in ("entry-46", "47-48", "57_58_4", "61_exit_7"):
        loc = EFF["row_index"][rid]
        r = resolve(cl, "Test_3_0", loc["geography"], loc["sunset"])
        ok &= r["words"] == EFF["valuations"][f"{rid}/initializer"]["words"]
    check(4, "geography selection resolves the fixture's effective colours", ok)
    # 5 original event selection changes the preview state
    a = resolve(cl, "Test_3_0", "waterfall", None, "initializer")
    b = resolve(cl, "Test_3_0", "waterfall", None, "active_1")
    s4 = resolve(cl, "Test_3_0", "57_58", "4"); s5 = resolve(cl, "Test_3_0", "57_58", "5")
    ok = (a["words"] != b["words"] and b["words"] == EFF["valuations"]["waterfall/active_1"]["words"]
          and s4["words"] != s5["words"] and s5["words"] == EFF["valuations"]["57_58_5/initializer"]["words"])
    check(5, "animation-state and sunset-row selection change the preview state (separate selectors)", ok)
    # 6 sprite AND tile previews use the selected effective configuration
    bid = next(k for k in b["assignments"].values()
               if 15 in b["bindings"][k]["index_map"].values() or 14 in b["bindings"][k]["index_map"].values())
    t_a = render(cl, "Test_3_0", "waterfall", "binding", bid, None, "initializer")
    t_b = render(cl, "Test_3_0", "waterfall", "binding", bid, None, "active_1")
    st, scenes = cl.post("/api/progressive/scenes", {"profile_id": "Test_3_0", "params": {}})
    usage = scenes["scenes"][SCENE]["sprite_usages"][0]
    spr_before = render(cl, "Test_3_0", "entry-46", "usage", usage)
    check(6, "tile previews follow the selected owner state; sprite previews render through bindings",
          t_a != t_b and spr_before[:8] == b"\x89PNG\r\n\x1a\n", f"binding {bid}, usage {usage}")
    # branch a disposable working profile
    st, d = cl.post("/api/profile/branch", {"source": "Test_3_0", "profile_id": "disposable_r3_edit"})
    branched = st == 200 and d["parent_sha256"] == pr.sha256(fixture_raw)
    check(6.1, "v2 branch = complete deep copy with parent identity/fingerprint", branched, d)
    st, d = cl.post("/api/profile/branch", {"source": "disposable_r3_edit", "profile_id": "Test_3_0x"})
    st2, d2 = cl.post("/api/profile/branch", {"source": "disposable_r3_edit", "profile_id": "Test_3_0"})
    check(6.2, "a reference-purpose profile cannot be branched into the production ID", st2 == 422)
    pid = "disposable_r3_edit"

    def base():
        return cl.get(f"/api/policy?p={pid}")[1]["_v2"]["base_sha256"]

    def commit(edit):
        return cl.post("/api/progressive/edit", {"profile_id": pid, "base_sha256": base(), "edit": edit, "commit": True})

    # 7 shared-colour edit propagates to subscribers
    st, d = commit({"operation": "manual", "kind": "shared", "scene": SCENE, "geography": E["geography"],
                    "slot": E["shared_slot"], "value": E["replacement"]})
    subs = {s["geography"] for s in d.get("subscribers", [])}
    g_after = resolve(cl, pid, E["geography"]); p_after = resolve(cl, pid, E["peer"])
    check(7, "shared-colour edit propagates to every subscriber", st == 200 and E["peer"] in subs
          and g_after["slots"][E["shared_slot"]]["word"] == E["replacement"]
          and p_after["slots"][E["shared_slot"]]["word"] == E["replacement"], f"{st} {len(subs)} subscribers")
    # 8 local geography edit leaves other configurations unchanged
    before_peer = resolve(cl, pid, E["peer"])["words"]
    before_all = {g: resolve(cl, pid, g)["words"] for g in ("46-47", "47-48", "48-49")}
    st, d = commit({"operation": "manual", "kind": "local", "scene": SCENE, "geography": E["geography"],
                    "slot": "3/5", "value": "0x0222"})
    ok = st == 200 and resolve(cl, pid, E["geography"])["slots"]["3/5"]["word"] == "0x0222" \
        and resolve(cl, pid, E["peer"])["words"] == before_peer and all(
            resolve(cl, pid, g)["words"] == w for g, w in before_all.items())
    check(8, "local geography edit leaves unrelated configurations unchanged", ok, f"{st}")
    # 9 eligible manual L0 edit
    cur = cl.get(f"/api/policy?p={pid}")[1]
    samples = cur["progressive"]["scenes"][SCENE]["sprite_samples"]
    l0_usage = next(u for u, s in sorted(samples.items()) if any(
        cur["progressive"]["bindings"][p["binding"]]["line"] == 0
        and 4 in cur["progressive"]["bindings"][p["binding"]]["index_map"].values() for p in s["pieces"]))
    spr = render(cl, pid, "entry-46", "usage", l0_usage)
    st, d = commit({"operation": "manual", "kind": "donor", "scene": SCENE, "geography": "entry-46",
                    "slot": E["manual_L0_slot"], "value": E["replacement"]})
    ok = st == 200 and all(resolve(cl, pid, g, s)["slots"]["0/4"]["word"] == E["replacement"]
                           for g, s in (("entry-46", None), ("waterfall", None), ("61_exit", "7")))
    spr2 = render(cl, pid, "entry-46", "usage", l0_usage)
    check(9, "eligible manual L0 donor edit propagates to linked R3 scopes", ok, f"{st}")
    check(9.1, "sprite preview of an L0:4 consumer re-renders through the edited effective L0",
          spr != spr2, l0_usage)
    # 10 automatic protected L0 change rejected server-side
    b0 = stored(policy, pid)
    st1, _ = cl.post("/api/progressive/edit", {"profile_id": pid, "base_sha256": base(), "commit": True,
                                               "edit": {"operation": "auto", "kind": "donor", "scene": SCENE,
                                                        "geography": "entry-46", "slot": "0/4", "value": "0x0222"}})
    prof = cl.get(f"/api/policy?p={pid}")[1]
    prof["context_policies"]["context:gameplay.r01.p01"]["tpl"]["0"]["4"] = "0x0222"
    prof["_save"] = {"base_sha256": prof["_v2"]["base_sha256"], "operation": "auto"}
    st2, _ = cl.post("/api/policy", prof)
    st3, _ = cl.post("/api/solve", {"usage_ids": ["x"], "profile": pid})
    check(10, "automatic protected L0 change rejected server-side (edit 422, save 403, auto endpoint 409)",
          (st1, st2, st3) == (422, 403, 409) and stored(policy, pid) == b0, f"{st1} {st2} {st3}")
    # 11-12 persistence of shared IDs, ownership and event metadata
    st, d = cl.get(f"/api/policy?p={pid}")
    geo = d["progressive"]["scenes"][SCENE]["geographies"][E["geography"]]
    ref = fixture["progressive"]["scenes"][SCENE]["geographies"][E["geography"]]["tpl"][E["shared_slot"]]
    check(11, "shared-colour identifier survives save and reload",
          geo["tpl"][E["shared_slot"]] == ref and d["progressive"]["shared_colors"][ref[1:]] == E["replacement"])
    fs, ds = fixture["progressive"]["scenes"][SCENE], d["progressive"]["scenes"][SCENE]
    meta_ok = all(ds[k] == fs[k] for k in ("lifecycle", "original_events", "coverage", "pending_allocations",
                                           "provisional_bindings", "policy", "inherit_lines", "context_chain")) and \
        all(ds["geographies"][g][k] == fs["geographies"][g][k] for g in fs["geographies"]
            for k in ("leases", "activation", "residency", "animation"))
    raw = stored(policy, pid)
    check(12, "progressive ownership/event metadata survive save and reload; no GET decoration stored",
          meta_ok and b"schema_stored" not in raw and b"_v2" not in raw and raw == pr.canonical_bytes(json.loads(raw)))
    # 13 stale revision saves are rejected and the previous valid profile survives
    old = d["_v2"]["base_sha256"]
    commit({"operation": "manual", "kind": "local", "scene": SCENE, "geography": "46-47", "slot": "3/6", "value": "0x0444"})
    keep = stored(policy, pid)
    d["_save"] = {"base_sha256": old, "operation": "manual"}
    st1, r1 = cl.post("/api/policy", d)
    st2, _ = cl.post("/api/progressive/edit", {"profile_id": pid, "base_sha256": old, "commit": True,
                                               "edit": {"operation": "manual", "kind": "local", "scene": SCENE,
                                                        "geography": "46-47", "slot": "3/7", "value": "0x0444"}})
    check(13, "stale revision save and stale edit rejected (409); stored profile intact",
          st1 == 409 and st2 == 409 and stored(policy, pid) == keep and r1.get("stale"), f"{st1} {st2}")
    bad = cl.get(f"/api/policy?p={pid}")[1]
    bad["progressive"]["scenes"][SCENE]["geographies"]["entry-46"]["assignments"]["A/0020/003"] = "no-such-binding"
    bad["_save"] = {"base_sha256": bad["_v2"]["base_sha256"], "operation": "manual"}
    st, _ = cl.post("/api/policy", bad)
    check(13.1, "invalid save (dangling binding) rejected without damaging the previous profile",
          st == 422 and stored(policy, pid) == keep)
    # 14 manual mapping edit affects the offline graphics output
    cur = cl.get(f"/api/policy?p={pid}")[1]
    g46 = cur["progressive"]["scenes"][SCENE]["geographies"]["46-47"]
    tbid = next(k for k in sorted(set(g46["assignments"].values()))
                if len(cur["progressive"]["bindings"][k]["opaque_pens"]) >= 2
                and not cur["progressive"]["bindings"][k].get("equivalence"))
    tb = cur["progressive"]["bindings"][tbid]
    a_, c_ = tb["opaque_pens"][:2]
    m = dict(tb["index_map"]); m[str(a_)], m[str(c_)] = m[str(c_)], m[str(a_)]
    img_before = render(cl, pid, "46-47", "binding", tbid)
    st, d = commit({"operation": "manual", "kind": "mapping", "scene": SCENE, "geography": "46-47",
                    "binding": tbid, "index_map": m, "mapping_target": "local"})
    cur = cl.get(f"/api/policy?p={pid}")[1]
    nbid = cur["progressive"]["scenes"][SCENE]["geographies"]["46-47"]["assignments"][tb["use"]]
    nb = cur["progressive"]["bindings"][nbid]
    gfx = pr.SourceGraphics()
    ok = st == 200 and nbid != tbid and nb["payload"] != tb["payload"] and \
        pr.sha256(pr.verify_binding_payload(nb, gfx)) == nb["payload"] and \
        render(cl, pid, "46-47", "binding", nbid) != img_before
    check(14, "manual mapping edit regenerates the offline indexed payload (new content identity)", ok,
          f"{tbid} -> {nbid}")
    # 15 deterministic exports
    tmp = Path(tempfile.mkdtemp(prefix="p0287_det_"))
    outs = []
    for i in range(2):
        subprocess.run([sys.executable, str(HERE / "export_progressive_profile.py"), "--reference-compare",
                        "--profile", str(C / "Test_3_0.json"), "--out", str(tmp / f"r{i}.json")], check=True,
                       capture_output=True)
        outs.append((tmp / f"r{i}.json").read_bytes())
    check(15, "repeated exports are byte-deterministic (and equal Cody's reference_export.json)",
          outs[0] == outs[1] == (C / "reference_export.json").read_bytes())
    # 16 production export rejects the reference fixture
    fails = []
    for prof_path in (C / "Test_3_0.json", policy / "Test_3_0.json", pr.PRODUCTION_PROFILE_PATH):
        r = subprocess.run([sys.executable, str(HERE / "export_progressive_profile.py"), "--profile",
                            str(prof_path), "--out", str(tmp / "prod")], capture_output=True, text=True)
        fails.append(r.returncode != 0 and "PROGRESSIVE_EXPORT_FAIL" in (r.stderr + r.stdout))
    check(16, "production export rejects the fixture (contract path, disposable copy, absent production file)",
          all(fails) and not (tmp / "prod" / "progressive_manifest.json").exists(), fails)
    # 17 invalid or missing production decisions fail (no fallback)
    r = subprocess.run([sys.executable, str(HERE / "test_progressive_profile.py"), "Production"],
                       capture_output=True, text=True)
    check(17, "invalid/missing production decisions fail rather than falling back (Production test class)",
          r.returncode == 0, r.stderr[-400:])
    shutil.rmtree(tmp, ignore_errors=True)
    # legacy editor save path unchanged
    st, d = cl.get("/api/policy?p=Test")
    d["profile_id"] = "disposable_legacy_copy"; d["display_name"] = "disposable legacy copy"
    for k in ("schema_stored", "schema_normalized"):
        d.pop(k, None)
    st, r = cl.post("/api/policy", d)
    check(18, "legacy profile save path still works (disposable copy)", st == 200 and (policy / "disposable_legacy_copy.json").exists())
    st, r = cl.post("/api/policy", dict(d, profile_id="../escape"))
    check(19, "profile file names limited to profile IDs", st == 400)
    future = dict(json.loads(canon["Test_2_0"]), schema="palette-profile/v9", profile_id="disposable_future")
    (policy / "disposable_future.json").write_bytes(json.dumps(future).encode())
    raw_future = stored(policy, "disposable_future")
    st1, d1 = cl.get("/api/policy?p=disposable_future")
    st2, _ = cl.post("/api/policy", dict(future, _save={"base_sha256": pr.sha256(raw_future), "operation": "manual"}))
    check(20, "unsupported profile version opens read-only and cannot be saved",
          st1 == 200 and d1.get("_v2", {}).get("read_only") is True and st2 == 403
          and stored(policy, "disposable_future") == raw_future, f"{st1} {st2}")


if __name__ == "__main__":
    raise SystemExit(main())
