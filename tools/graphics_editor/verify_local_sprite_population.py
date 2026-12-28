#!/usr/bin/env python3
"""PROMT-ID-0338 real-browser verification: automatic colour population (Derive / Auto-fill) for a stage-local
sprite family mapping in the Palette Composer family editor (v0.14.0), first case R3-S2.

Disposable copy of editor_policy/, a branched copy of Test 3.0, headless Windows Chrome (same harness as
0312-0333).  Production profiles must be byte-identical afterwards.

  1  R3-S2 Green Sword Knight, "R3-S2 only": Derive / Auto-fill are available at the stage scope.
  2  Auto-fill (best line) previews a proposal BEFORE anything changes (lines compared, colours, mapping,
     consumer accounting, proposed preview); Apply writes the colours to R3-S2's own context and ONE stage-local
     mapping (authored, pending native producer) — kept arcade pen indexes, distinct colours, shade order.
  3  The Genesis preview across several frames / categories uses exactly the new colours.
  4  Protected colours unchanged: only entries the accounting proved available were written; R3-S2 Lines 0/1,
     Rastan, the game mappings, other stages (R1-S1/R2-S2/R3-S3 effective Line 3) and R3-S1 bindings unchanged.
  5  Capacity conflict: Derive the knight -> Line 1 in R3-S2 shows the conflict (protected entries + remaining
     colours), Apply is disabled and nothing changes.
  6  Reuse: Reward Kind 14 Auto-fill reuses identical existing colours (no new colour); the knight's new
     stage-local entries are protected from another family (Kind 04 -> Line 3) and from the 0326 Layer-A Derive.
  7  Undo / Redo (one step each), Save, Reload.
  8  Offline: validate_v2, legacy_effective per stage, the real production sprite generator is byte-identical
     (the current ROM does not consume it), production profiles + palette registry byte-identical.

    python3 tools/graphics_editor/verify_local_sprite_population.py
        -> analysis/graphics_optimizer/palette_composer_local_population_0338/*.png + results.json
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
from verify_subround_sprite_mapping import JS_PREVIEW, CANON, sha  # noqa: E402  (0333 harness pieces)

PROFILE = "Test_3_0"
COPY = "lp0338_disposable"
OUTDIR = ROOT / "analysis/graphics_optimizer/palette_composer_local_population_0338"
R3S2 = "PAL-R3-S2-PLANEA-CASTLE"
KNIGHT = "object:castle.green_sword_knight.r3.n3"
KIND04 = "object:item.reward.kind04"
KIND14 = "object:item.reward.kind14"
RASTAN = "object:player.rastan"
STATUS = "authored_pending_native_producer"
# PROMT-ID-0341 corrected accounting: in R3-S2 Line 1 is free (Flying Demon proven absent) and Line 3 is the
# current runtime terrain line, so the knight lands on Line 1 and the capacity conflict is Line 3.
KL, CL = 1, 3
JS_CTX = "JSON.stringify((POL.context_policies||{})['%s']||null)" % R3S2
JS_EFF = "JSON.stringify((()=>{const s=SCOPE;SCOPE='%s';try{return [0,1,2,3].map(l=>[...Array(16)].map((_,i)=>effCramAt(l,i)))}finally{SCOPE=s}})())"


def driver(args):
    import socket
    import urllib.request
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    udd = tempfile.mkdtemp(prefix="p0338_chrome_")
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

        def stage(sr, scene, sprites=True):
            c.js(f"window.srpSelect('{sr}');true")
            c.wait(f"ACTIVE_SCENE==='{scene}'", 90, sr); settle(1.5)
            if sprites:
                c.wait("!!document.querySelector('#list .row.sprow')", 60, "sprite rows")

        def pick(key, research=False):
            if research:
                c.js("(()=>{const b=[...document.querySelectorAll('#list .groupbar button')].find(b=>b.textContent==='All sprites');if(b&&!b.classList.contains('on'))b.click();return true})()"); settle(1.0)
            ok = c.js(f"""(()=>{{const rows=[...document.querySelectorAll('#list .row.sprow')];
              for(const r of rows){{r.click();if(U&&MK(U)==='{key}')return true;}}return false}})()""")
            settle(1.0)
            c.wait("!!document.querySelector('#uscope') && !!document.querySelector('#previews img.pimg')", 60, "family panel")
            settle(1.0)
            return ok

        def scope(id_):
            c.js(f"document.querySelector('#uscope button[data-uscope={id_}]').click();true"); settle(0.8)

        def preview():
            c.wait("(()=>{const im=[...document.querySelectorAll('#previews img.pimg')].find(i=>/target=/.test(i.src));return !!(im&&im.complete)})()", 60, "preview")
            return J(JS_PREVIEW)

        def proposal(sel):
            c.js(f"document.querySelector('{sel}').click();true")
            c.wait("!!(window.LPOP && LPOP.proposal) || /Not possible/.test(document.querySelector('#status').textContent)", 120, "proposal")
            settle(1.2)
            return J("JSON.stringify(LPOP.proposal?(({res})=>({line:res.line,op:res.op,fits:res.fits,written:res.written,mapping:res.mapping||null,summary:res.summary,"
                     "shade:res.shade_order,pens:res.pens,available:res.accounting.available,protected:res.accounting.protected,line_before:res.line_before,line_after:res.line_after,"
                     "candidates:res.candidates||null,conflict:res.conflict||null,reclaimed:res.reclaimed||null,producer:res.producer,frames:res.frames}))(LPOP.proposal):null)")

        def ui_state():
            return J("JSON.stringify({apply:(document.querySelector('#lpapply')||{}).disabled,hasPv:!!document.querySelector('#lpbox img.lppimg'),"
                     "acc:!!document.querySelector('#lpbox .lpacc'),text:(document.querySelector('#lpbox')||{}).textContent||''})")

        c.call("Emulation.setDeviceMetricsOverride", width=1920, height=1080, deviceScaleFactor=1, mobile=False)
        c.call("Page.navigate", url=args.url)
        c.wait("document.readyState==='complete' && typeof POL!=='undefined' && POL && O && window.WS && window.LAUTH && window.LPOP", 180, "boot")
        c.js("window._errs=[];window.addEventListener('error',e=>_errs.push(e.message+' @ '+((e.error&&e.error.stack)||'').slice(0,300)));window.addEventListener('unhandledrejection',e=>_errs.push(String(e.reason)+' @ '+((e.reason&&e.reason.stack)||'').slice(0,400)));"
             "window.alert=m=>{(window._alerts=window._alerts||[]).push(String(m))};window.confirm=()=>true;try{localStorage.clear()}catch(e){};true")
        c.wait(f"[...document.querySelectorAll('#profile option')].some(o=>o.value==='{PROFILE}')", 60, "profiles")
        set_sel("#profile", PROFILE)
        c.wait(f"POL && POL.profile_id==='{PROFILE}' && isV2()", 120, "Test 3.0 load")
        c.js(f"(()=>{{document.querySelector('#newprofile').value='{COPY}';document.querySelector('#branch').click();return true}})()")
        c.wait(f"POL && POL.profile_id==='{COPY}' && isV2() && !(POL._v2&&POL._v2.read_only)", 120, "editable copy")
        c.wait("document.querySelectorAll('.srp-cell').length>0", 60, "stage cells")
        c.js("document.documentElement.style.setProperty('--left-w','470px');true")
        check("editor is v0.14.0 or later", c.js("document.querySelector('#appver').textContent") in ("v0.14.0", "v0.15.0", "v0.16.0", "v0.17.0", "v0.18.0", "v0.19.0", "v0.19.1", "v0.19.2", "v0.19.3", "v0.20.0", "v0.21.0", "v0.22.0"))
        root_maps0 = c.js(f"{CANON}(POL.usage_palette_mappings)")
        root_lines0 = c.js(f"{CANON}(POL.target_palette_lines)")
        bind0 = c.js(f"{CANON}(POL.progressive)")
        others0 = c.js(f"{CANON}(Object.fromEntries(Object.entries(POL.context_policies||{{}}).filter(([k])=>k!=='{R3S2}')))")
        eff_other0 = {sc: J(JS_EFF % sc) for sc in ("PAL-R2-S2-PLANEA-CASTLE", "PAL-R3-S3-PLANEA-BOSS", "context:gameplay.r01.p01")}
        eff_r3s2_0 = J(JS_EFF % R3S2)

        # ================================================= 1: knight, R3-S2 only, Derive / Auto-fill available
        tab("objects")
        stage("R3-S2", R3S2)
        pick(KNIGHT)
        scope("local")
        b = J("JSON.stringify({bar:[...document.querySelectorAll('#srccolors .actbar button')].filter(b=>/^(Auto-fill|Derive|Recommend)/.test(b.textContent)).map(b=>[b.textContent,b.disabled]),"
              "derive:[...document.querySelectorAll('#uscope button[data-act=uderive]')].map(b=>[b.dataset.line,b.disabled]),auto:!!document.querySelector('#uscope button[data-act=uauto]')})")
        check("R3-S2 knight at 'R3-S2 only': Auto-fill / Recommend / Derive are enabled again at the stage scope, plus Derive family colours → Line 0/1/3 and Auto-fill (best line)",
              b["auto"] and [x[0] for x in b["derive"]] == ["0", "1", "3"] and not any(x[1] for x in b["derive"])
              and any(t.startswith("Auto-fill") and not d for t, d in b["bar"]), b)
        before = c.js(JS_CTX)
        shot("01_r3s2_knight_local_scope")

        # ================================================= 2: Auto-fill -> proposal first, then Apply
        pr = proposal("#uscope button[data-act=uauto]")
        ui = ui_state()
        shot("02_autofill_proposal_preview")
        cand = {x["line"]: x for x in pr["candidates"]}
        check("Auto-fill previews ONE proposal before changing anything: compares Lines 0/1/3 (0 = Rastan and 3 = runtime terrain do not fit in R3-S2, 1 fits), shows colours, mapping table, consumer accounting and a proposed Genesis preview; the profile is still unchanged",
              pr["fits"] and pr["line"] == KL and not cand[0]["fits"] and not cand[CL]["fits"] and cand[KL]["fits"]
              and ui["hasPv"] and ui["acc"] and ui["apply"] is False and c.js(JS_CTX) == before and "pending native producer" in ui["text"],
              {"candidates": pr["candidates"], "summary": pr["summary"]})
        pens = pr["pens"]
        crams = [p["cram"] for p in pens]
        check("proposal: all %d opaque pens (union over %d frames) get distinct legal colours with shade order preserved; every added colour goes to an entry the R3-S2 accounting proves available; arcade pen index kept wherever free (%d/%d); producer accepts" % (len(pens), pr["frames"], pr["summary"]["kept_index"], len(pens)),
              len(set(crams)) == len(crams) and pr["shade"]["preserved"] and all(int(e) in pr["available"] for e in pr["written"])
              and not set(int(e) for e in pr["written"]) & set(pr["protected"])
              and all(p["entry"] == p["pen"] for p in pens if p["how"] == "added" and p["pen"] in pr["available"]
                      and p["pen"] not in {q["entry"] for q in pens if q["how"] == "reused"})
              and pr["producer"]["ok"] and pr["frames"] >= 2, {"written": pr["written"], "available": pr["available"], "shade": pr["shade"]})
        c.js("document.querySelector('#lpapply').click();true"); settle(1.5)
        ctx = J(JS_CTX)
        lm = ctx["usage_palette_mappings"][KNIGHT]
        tpl3 = (ctx.get("tpl") or {}).get(str(KL)) or {}
        check("Apply writes the colours to R3-S2's own context (tpl Line %d) and ONE R3-S2-only knight mapping on Line %d stamped %s; game mappings and root palette lines untouched" % (KL, KL, STATUS),
              lm["line"] == KL and lm.get("status") == STATUS and lm["index_map"] == pr["mapping"]["index_map"]
              and tpl3 == pr["written"] and c.js(f"{CANON}(POL.usage_palette_mappings)") == root_maps0
              and c.js(f"{CANON}(POL.target_palette_lines)") == root_lines0, {"mapping": lm, "tpl3": tpl3})
        facts["knight_mapping"] = lm; facts["knight_written"] = pr["written"]

        # ================================================= 3: previews across frames
        frames = [preview()]
        shot("03_knight_applied_preview")
        n = c.js("(()=>{const s=document.querySelector('#list .framebrowser .fbsel');return s?s.options.length:1})()")
        for i in (1, max(2, n // 2), n - 1):
            if i >= n:
                continue
            c.js(f"(()=>{{const s=document.querySelector('#list .framebrowser .fbsel');s.value='{i}';s.dispatchEvent(new Event('change'));return true}})()")
            settle(1.2); frames.append(preview())
        cats = c.js("[...document.querySelectorAll('#list .framebrowser .fbcat button')].length")
        if cats > 1:
            c.js("[...document.querySelectorAll('#list .framebrowser .fbcat button')][1].click();true"); settle(1.5)
            frames.append(preview())
        shot("04_knight_other_frame")
        exp_rgb = {str(p["pen"]): J(f"JSON.stringify(cramToRGB('{p['cram']}'))") for p in pens}
        okc = all(f and all(f["req"][int(k)] == v for k, v in exp_rgb.items()) for f in frames)
        check("every browsed frame (%d checked of %d, %d categories) resolves the R3-S2 mapping and its Genesis preview shows exactly the derived colours" % (len(frames), n, cats),
              all(f and f["match"] and f["key"] == KNIGHT and f["line"] == KL for f in frames) and len({f["usage"] for f in frames}) >= 2 and okc,
              {"frames": [(f or {}).get("usage") for f in frames]})

        # ================================================= 4: protected colours + other stages unchanged
        eff_r3s2_1 = J(JS_EFF % R3S2)
        changed = [(l, i) for l in range(4) for i in range(16) if eff_r3s2_0[l][i] != eff_r3s2_1[l][i]]
        check("in R3-S2 only the written Line-1 entries changed; Lines 0 (Rastan, weapons, HUD), 2 and 3 (runtime terrain) are identical",
              all(l == KL and str(i) in pr["written"] for l, i in changed) and eff_r3s2_0[0] == eff_r3s2_1[0] and eff_r3s2_0[3] == eff_r3s2_1[3], changed)
        eff_other1 = {sc: J(JS_EFF % sc) for sc in eff_other0}
        check("other stages unchanged: R1 (phase context), R2-S2 and R3-S3 effective palettes are identical; other contexts byte-identical; R3-S1 Test 3.0 bindings identical",
              eff_other1 == eff_other0 and c.js(f"{CANON}(Object.fromEntries(Object.entries(POL.context_policies||{{}}).filter(([k])=>k!=='{R3S2}')))") == others0
              and c.js(f"{CANON}(POL.progressive)") == bind0)
        pick(RASTAN) or pick(RASTAN, research=True)
        rp = preview()
        check("Rastan in R3-S2 still previews his game mapping (Line 0) and cannot take a stage-only mapping",
              rp["match"] and rp["line"] == 0 and c.js("document.querySelector('#uscope button[data-uscope=local]').disabled"))
        stage("R2-S2", "PAL-R2-S2-PLANEA-CASTLE")
        pick(KIND04) or pick(KIND04, research=True)
        p2 = preview()
        check("R2-S2 Kind 04 still previews the game mapping, no override", p2["match"] and p2["line"] == 0 and not c.js(f"!!localMapOf('{KIND04}')"))

        # ================================================= 5: capacity conflict (Line 3 = runtime terrain)
        stage("R3-S2", R3S2)
        pick(KNIGHT); scope("local")
        snap = c.js(f"{CANON}(POL)")
        pc = proposal("#uscope button[data-act=uderive][data-line=\"%d\"]" % CL)
        ui = ui_state()
        shot("05_capacity_conflict_line3_terrain")
        cf = pc["conflict"] or {}
        check("capacity conflict: Derive knight → Line 3 in R3-S2 does not fit; the proposal names the protected entries (current runtime terrain) and lists the %d remaining colours; Apply is disabled and the profile is unchanged" % len(cf.get("remaining_colours") or []),
              pc["fits"] is False and ui["apply"] is True and cf.get("available_entries") == [] and len(cf.get("remaining_colours") or []) >= 10
              and all(any("runtime terrain" in w for w in p["why"]) for p in cf.get("protected") or []) and c.js(f"{CANON}(POL)") == snap
              and "Does not fit" in ui["text"], {"reason": cf.get("reason"), "available": cf.get("available_entries")})
        c.js("document.querySelector('#lpcancel').click();true"); settle(0.5)

        # ================================================= 6: reuse (Kind 14) + the knight's entries protected
        pick(KIND14) or pick(KIND14, research=True)
        scope("local")
        pk = proposal("#uscope button[data-act=uauto]")
        shot("06_kind14_autofill_reuse")
        check("Reward Kind 14 Auto-fill in R3-S2 reuses identical existing colours (%s reused, %s new) on Line %s — Rastan's shared entries keep their words, no protected entry is written" % (pk["summary"].get("reused"), pk["summary"].get("added"), pk["line"]),
              pk["fits"] and pk["summary"]["reused"] == pk["summary"]["pens"] and pk["summary"]["added"] == 0 and not pk["written"],
              {"line": pk["line"], "summary": pk["summary"], "candidates": pk["candidates"]})
        c.js("document.querySelector('#lpapply').click();true"); settle(1.5)
        k14 = J(JS_CTX)["usage_palette_mappings"].get(KIND14) or {}
        check("Kind 14's stage-local mapping applied (status pending native producer); R3-S2 Line 0 words unchanged",
              k14.get("status") == STATUS and k14.get("line") == pk["line"] and J(JS_EFF % R3S2)[0] == eff_r3s2_0[0], k14)
        pick(KIND04) or pick(KIND04, research=True)
        scope("local")
        p3 = proposal("#uscope button[data-act=uderive][data-line=\"%d\"]" % KL)
        kn_entries = set(facts["knight_mapping"]["index_map"].values())
        check("the knight's new R3-S2 entries are protected from another family: Kind 04 → Line 1 never writes them (%s)" % ("fits by reuse" if p3["fits"] else "does not fit"),
              kn_entries <= set(p3["protected"]) and not set(int(e) for e in (p3["written"] or {})) & kn_entries, {"protected": p3["protected"], "written": p3["written"]})
        c.js("(document.querySelector('#lpcancel')||{click(){}}).click();true"); settle(0.5)
        # 0326 Layer-A Derive at R3-S2 sees the stage-local sprite entries as protected sprite readers
        tab("layera"); settle(2.0)
        c.wait("!!document.querySelector('#linebar')", 90, "layer A bar")
        c.js("LAUTH.setLine(%d);LAUTH.setReplace(true);LAUTH.plan('derive');true" % KL)
        c.wait("!!LAUTH.proposal || /not possible/i.test(document.querySelector('#status').textContent)", 180, "layer A plan")
        la = J("JSON.stringify(LAUTH.proposal?{sprite:LAUTH.proposal.res.sprite_entries,written:LAUTH.proposal.res.written}:{err:document.querySelector('#status').textContent})")
        check("the 0326 Layer-A Derive Scene Palette → Line 1 in R3-S2 counts the knight's stage-local entries as sprite readers and never writes them",
              "sprite" in la and kn_entries <= set(la["sprite"]) and not set(int(e) for e in la["written"]) & kn_entries, la)
        c.js("(document.querySelector('#lacancel')||{click(){}}).click();true"); settle(0.5)
        tab("objects")

        # ================================================= 7: Undo / Redo / Save / Reload
        before_undo = c.js(JS_CTX)
        c.js("document.querySelector('#undo').click();true"); settle(1.0)
        u1 = J(JS_CTX)
        c.js("document.querySelector('#redo').click();true"); settle(1.0)
        check("Undo removes Kind 14's Auto-fill as ONE step (mapping gone, knight colours + mapping intact); Redo restores it exactly",
              KIND14 not in u1["usage_palette_mappings"] and u1["usage_palette_mappings"][KNIGHT] == facts["knight_mapping"]
              and c.js(JS_CTX) == before_undo)
        c.js("document.querySelector('#undo').click();true"); settle(0.8)
        c.js("document.querySelector('#undo').click();true"); settle(1.0)
        u2 = J(JS_CTX)
        check("a second Undo removes the knight's colours AND mapping together (one atomic step) — R3-S2 is back to inheriting",
              u2 is None or (not (u2.get("usage_palette_mappings") or {}) and not (u2.get("tpl") or {}).get(str(KL))), u2)
        c.js("document.querySelector('#redo').click();true"); settle(0.8)
        c.js("document.querySelector('#redo').click();true"); settle(1.0)
        check("Redo twice restores both", c.js(JS_CTX) == before_undo)
        saved_canon = c.js(f"{CANON}((POL.context_policies||{{}})['{R3S2}'])")
        c.js("document.querySelector('#save').click();true")
        c.wait("!DIRTY && /saved/.test(document.querySelector('#dirty').textContent)", 120, "save")
        c.js("document.querySelector('#reload').click();true"); settle(2.0)
        c.wait(f"POL && POL.profile_id==='{COPY}' && !DIRTY", 120, "reload")
        settle(1.5)
        check("Save then Reload: R3-S2 colours and both stage-local mappings persist exactly (canonical comparison after the server round trip)",
              c.js(f"{CANON}((POL.context_policies||{{}})['{R3S2}'])") == saved_canon, J(JS_CTX))
        stage("R3-S2", R3S2)
        pick(KNIGHT); scope("local")
        pv = preview()
        shot("07_knight_after_reload")
        check("after Reload the knight (R3-S2 only) previews the derived Line-1 colours and is labelled pending native producer",
              pv["match"] and pv["line"] == KL and "pending native producer" in c.js("document.querySelector('#uscopenote').textContent"))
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
    out.append({"check": "offline: saved profile passes the shared v2 validation (stage-local maps target colours that exist in R3-S2)", "pass": v, "detail": err})
    pal3, _, m3 = pr.legacy_effective(prof, ["context:gameplay", R3S2])
    pal2, _, m2 = pr.legacy_effective(prof, ["context:gameplay", "PAL-R2-S2-PLANEA-CASTLE"])
    km = m3["usage_palette_mappings"][KNIGHT]
    prodp = json.loads((ROOT / "analysis/graphics_optimizer/editor_policy/Test_3_0.json").read_text())
    pal2p, _, _ = pr.legacy_effective(prodp, ["context:gameplay", "PAL-R2-S2-PLANEA-CASTLE"])
    root3 = [pal2p[pr.slot_key(3, i)] for i in range(16)]
    out.append({"check": "offline resolver: R3-S2 resolves the knight on Line 1 with the derived or reused words; R2-S2 resolves exactly its production Line 3 and no knight mapping",
                "pass": km["line"] == KL and all(pal3[pr.slot_key(KL, int(e))] == prof["context_policies"][R3S2]["tpl"][str(KL)].get(str(e), pal3[pr.slot_key(KL, int(e))]) for e in km["index_map"].values())
                        and [pal2[pr.slot_key(3, i)] for i in range(16)] == root3 and KNIGHT not in m2["usage_palette_mappings"], "detail": km})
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
    out.append({"check": "offline producer: the production sprite generator (gen_reindexed_pc090oj.py) accepts the saved profile and its output is byte-identical to the production profile's (apart from the input-SHA comment) — the current ROM does not consume the stage-local population (authored, pending native producer support)",
                "pass": a["rc"] == 0 and b["rc"] == 0 and a["region"] == b["region"] and a["inc"] == b["inc"],
                "detail": {"region": [a["region"], b["region"]], "err": b["err"]}})
    return out


def orchestrate(args):
    from verify_progressive_editor_roundtrip import Client, free_port
    out = Path(args.outdir).resolve() if args.outdir else OUTDIR.resolve()
    out.mkdir(parents=True, exist_ok=True)
    prod_dir = ROOT / "analysis/graphics_optimizer/editor_policy"
    shas0 = {p.name: sha(p) for p in prod_dir.glob("*.json")}
    reg0 = sha(ROOT / "specs/palette_decisions.json")
    work = Path(tempfile.mkdtemp(prefix="p0338_ui_")); policy = work / "editor_policy"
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
    data.update({"tool": "verify_local_sprite_population.py", "promt": "PROMT-ID-0338", "profile": PROFILE,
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
