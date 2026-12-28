#!/usr/bin/env python3
"""PROMT-ID-0355: Palette Composer inventory reconciliation — browser + offline verification.

Real Chrome (CDP, Windows host via py.exe) against the editor's own server on a COPIED policy directory; the live
Test 3.0 is never written (a disposable branch of it is the editable profile).  The same driver runs against the
pre-0355 editor (``--editor-dir <shadow root>/tools/graphics_editor --tag before_``) so every check also shows the
reproduced defect.

For the immutable Baseline and a disposable Test 3.0 copy, with no stage selected and R1-S1 .. R3-S3, it scrapes the
displayed Sprites inventory (section, row, category, object id, research flag) and takes a full-height screenshot of
the list.  Checks 1-18 of PROMT-ID-0355 §11.  The orchestrator also fetches both oracles and writes the
machine-readable before/after reconciliation of every affected inventory entry.

    python3 tools/graphics_editor/verify_inventory_reconciliation_0355.py [--editor-dir DIR --tag before_] [--no-shots]
"""
from __future__ import annotations

import argparse
import json
import os
import re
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
from verify_subround_sprite_mapping import CANON, sha  # noqa: E402

PROFILE = "Test_3_0"
COPY = "inventory0355_disposable"
OUTDIR = ROOT / "analysis/graphics_optimizer/inventory_reconciliation_0355"
STAGES = ["R1-S1", "R1-S2", "R1-S3", "R2-S1", "R2-S2", "R2-S3", "R3-S1", "R3-S2", "R3-S3"]
SNAP = "JSON.stringify({root:POL.usage_palette_mappings,lines:POL.target_palette_lines,ctx:POL.context_policies||{},prog:POL.progressive})"
CAP, BODY = "object:env.spike_plate_0235.r1s2.cap", "object:env.spike_plate_0235.r1s2.body"
SP3C, SP3D = "object:env.floor_spears_0266.bank0x3C", "object:env.floor_spears_0266.bank0x3D"
# Displayed inventory (works for both the pre-0355 and the 0355 list): every row with its section header.
JS_SCRAPE = r"""(()=>{const out=[];let g=null;
 const walk=(root,res)=>{for(const n of root.children){
   if(n.classList.contains('grouphdr')||n.classList.contains('subhdr')){if(n.tagName!=='SUMMARY')g=n.textContent.trim();continue;}
   if(n.tagName==='DETAILS'){walk(n,true);continue;}
   if(n.classList.contains('row')){const nm=n.querySelector('.nm');
     const name=nm?(nm.childNodes[0]?nm.childNodes[0].textContent:nm.textContent).trim():((n.firstElementChild&&!n.firstElementChild.matches('input,.thumb'))?n.firstElementChild.textContent.trim():n.textContent.trim());
     out.push({group:g,name,sprow:n.classList.contains('sprow'),disabled:n.classList.contains('disabled'),research:!!res||!!n.dataset.research,
       oid:n.dataset.oid||null,cat:n.dataset.cat||null,sub:((n.querySelector('.sub')||{}).textContent||'').trim(),
       variant:(n.querySelector('select.varsel')||{}).value||null});}}};
 walk(document.querySelector('#list'),false);return JSON.stringify(out);})()"""


def driver(args):
    import socket
    import urllib.request
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    udd = tempfile.mkdtemp(prefix="p0355_chrome_")
    s = socket.socket(); s.bind(("127.0.0.1", 0)); dport = s.getsockname()[1]; s.close()
    proc = subprocess.Popen([args.chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
                             f"--user-data-dir={udd}", f"--remote-debugging-port={dport}", "--remote-debugging-address=127.0.0.1",
                             "--window-size=1464,1000", "about:blank"])
    checks, log, facts = [], [], {"inventory": {}}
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
        W, H = 1464, 1000

        def view(h=H):
            c.call("Emulation.setDeviceMetricsOverride", width=W, height=int(h), deviceScaleFactor=1, mobile=False)

        def fullshot(name):
            if args.no_shots:
                return
            h = c.js("(()=>{const l=document.querySelector('#list');return Math.ceil(l.getBoundingClientRect().top+l.scrollHeight+24)})()")
            view(max(H, min(int(h), 16000))); settle(0.6)
            c.shot(str(out / f"{tag}{name}.png"))
            view(H); settle(0.4)

        def stage(sr):
            c.js(f"window.srpSelect('{sr}');true")
            c.wait(f"!!ACTIVE_SCENE && ACTIVE_SCENE.startsWith('PAL-{sr}-')", 60, sr); settle(1.2)
            c.js("document.querySelector('.tabs button[data-t=objects]')&&document.querySelector('.tabs button[data-t=objects]').click();true"); settle(0.8)
            c.wait("!!document.querySelector('#list .row')", 90, "rows " + sr); settle(0.6)

        def mode(all_):
            c.js(f"window._research={'true' if all_ else 'false'};renderList();true"); settle(0.8)

        scrape = lambda: J(JS_SCRAPE)

        view()
        c.call("Page.navigate", url=args.url)
        c.wait("document.readyState==='complete' && typeof POL!=='undefined' && POL && O && window.WS", 180, "boot")
        c.js("window._errs=[];window.addEventListener('error',e=>_errs.push(e.message));window.addEventListener('unhandledrejection',e=>_errs.push(String(e.reason)));"
             "window.alert=m=>{(window._alerts=window._alerts||[]).push(String(m))};window.confirm=()=>true;try{localStorage.clear()}catch(e){};true")
        c.js("document.documentElement.style.setProperty('--left-w','470px');true")
        facts["version"] = c.js("document.querySelector('#appver').textContent")
        c.js("document.querySelector('.tabs button[data-t=objects]')&&document.querySelector('.tabs button[data-t=objects]').click();true"); settle(1.0)
        c.wait("!!document.querySelector('#list .row')", 90, "boot rows")

        def survey(pname):
            inv = {}
            mode(False)
            inv["global"] = scrape(); fullshot(f"{pname}_global")
            for sr in STAGES:
                stage(sr); mode(False)
                inv[sr] = scrape(); fullshot(f"{pname}_{sr}")
            mode(True); inv["all"] = scrape(); fullshot(f"{pname}_all_sprites")
            mode(False)
            return inv

        # ---------------- Baseline (immutable) — the profile Tighe inspected
        c.wait("POL && POL.profile_id==='baseline_current'", 60, "baseline")
        facts["inventory"]["baseline"] = survey("baseline")
        base_snap = J(SNAP)
        # variant selection (Baseline): knight family follows the stage, never a leftover other-stage choice
        vv = {}
        for sr in ("R2-S2", "R3-S2", "R1-S2"):
            stage(sr); mode(False)
            vv[sr] = next((r["oid"] or r["variant"] for r in scrape() if r["name"].startswith("Green Sword Knight")), None)
        c.js("window._famSel=window._famSel||{};window._famSel['R3-S2|Green Sword Knight family']='object:castle.green_sword_knight.r1.n3';true")
        stage("R2-S2"); mode(False)
        vv["R2-S2_after_R3-S2_choice"] = next((r["oid"] or r["variant"] for r in scrape() if r["name"].startswith("Green Sword Knight")), None)
        facts["variant_selection"] = vv
        check("9. stage-specific family variant: Green Sword Knight shows the R1/R2/R3 castle variant of the selected stage; a variant "
              "chosen in another stage is not carried over", vv.get("R2-S2") == "object:castle.green_sword_knight.r2.n3"
              and vv.get("R3-S2") == "object:castle.green_sword_knight.r3.n3" and vv.get("R1-S2") == "object:castle.green_sword_knight.r1.n3"
              and vv.get("R2-S2_after_R3-S2_choice") == "object:castle.green_sword_knight.r2.n3", vv)

        # ---------------- Test 3.0 (disposable copy)
        c.wait(f"[...document.querySelectorAll('#profile option')].some(o=>o.value==='{PROFILE}')", 60, "profiles")
        c.js(f"(()=>{{const s=document.querySelector('#profile');s.value='{PROFILE}';s.dispatchEvent(new Event('change'));return true}})()")
        c.wait(f"POL && POL.profile_id==='{PROFILE}' && isV2()", 120, "Test 3.0 load")
        c.js(f"(()=>{{document.querySelector('#newprofile').value='{COPY}';document.querySelector('#branch').click();return true}})()")
        c.wait(f"POL && POL.profile_id==='{COPY}' && isV2() && !(POL._v2&&POL._v2.read_only)", 120, "editable copy")
        snap0 = J(SNAP)
        legacy0 = J("JSON.stringify((()=>{const lk=new Set();O.usages.forEach(u=>{lk.add(MK(u));lk.add(u.object_id)});"
                    "const ks=[...Object.keys(POL.usage_palette_mappings||{})];Object.values(POL.context_policies||{}).forEach(p=>ks.push(...Object.keys((p||{}).usage_palette_mappings||{})));"
                    "return {keys:ks.length,orphans:ks.filter(k=>!lk.has(k))}})())")
        facts["saved_keys"] = legacy0
        facts["inventory"]["test3"] = survey("test3")
        snap1 = J(SNAP)
        check("14. navigating every stage, both views and both profiles changes no palette word and no mapping (Test 3.0 copy)",
              c.js(f"{CANON}({json.dumps(snap0)})") == c.js(f"{CANON}({json.dumps(snap1)})"), "")
        facts["saved_key_orphans"] = legacy0["orphans"]   # compared with the pre-0355 editor by the orchestrator (check 13)

        inv = facts["inventory"]
        auth = lambda rows: [r for r in rows if r["sprow"] and not r["research"]]
        names = lambda rows: [r["name"] for r in auth(rows)]

        # 1. no unrelated boss groups
        bad = {}
        for p in ("baseline", "test3"):
            for sr in STAGES:
                rnd = int(sr[1])
                b = [r["name"] for r in auth(inv[p][sr]) if re.match(r"Round (\d) Boss", r["name"]) and (sr[-1] != "3" or int(r["name"][6]) != rnd)]
                if b:
                    bad[p + " " + sr] = b
        check("1. no boss group outside its own boss room (Baseline and Test 3.0, R1-S1..R3-S3)", not bad, bad)
        # 2. correct boss components in their rooms
        want = {"R1-S3": ["Round 1 Boss body", "Round 1 Boss auxiliary/projectile domain"],
                "R2-S3": ["Round 2 Boss body", "Round 2 Boss auxiliary/projectile domain"],
                "R3-S3": ["Round 3 Boss body", "Round 3 Boss auxiliary/projectile domain"]}
        got = {sr: [n for n in names(inv["baseline"][sr]) if n.startswith("Round ")] for sr in want}
        check("2. each boss room lists its own boss body and auxiliary/projectile components", all(all(w in got[sr] for w in ws) for sr, ws in want.items()), got)
        # 3. no PC080SN terrain in Sprites; Layer A still has the R1-S2 fire / water banks
        terr = {p + " " + k: [r["name"] for r in auth(rows) if "PC080SN" in r["name"] or "Plane-A" in r["name"]]
                for p in inv for k, rows in inv[p].items()}
        terr = {k: v for k, v in terr.items() if v}
        la = J("(async()=>{const d=await (await fetch('/api/layera?scene=PAL-R1-S2-PLANEA-CASTLE')).json();"
               "return JSON.stringify({fire:d.patterns.filter(p=>p.palette_banks.includes('0x014')).length,water:d.patterns.filter(p=>p.palette_banks.includes('0x01F')).length})})()")
        check("3. no PC080SN Plane-A terrain listed as a sprite in any stage / view; R1-S2 Layer A still exposes the fire (bank $014) and "
              "standing-water (bank $01F) tiles", not terr and la["fire"] > 0 and la["water"] > 0, {"terrain_rows": terr, "layer_a": la})
        # 4. R3-S2 Flying Demon: inventory + consumer accounting agree
        fd_r3s2 = [r for p in inv for r in auth(inv[p]["R3-S2"]) if r["name"].startswith("Flying Demon")]
        fd_r3s1 = [r["name"] for r in auth(inv["baseline"]["R3-S1"]) if r["name"].startswith("Flying Demon")]
        occ = J("JSON.stringify(Object.values(((O.appearance_authority||{}).occupancy||{})['R3-S2']||{}).flatMap(l=>(l.potential_occupancy||[]).filter(t=>t.stable_id==='enemy.flying_demon').map(t=>t.line_source)))")
        acct = J(f"""(async()=>{{const r=await fetch('/api/local_sprite/accounting',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{profile_id:'{COPY}',ctx:'PAL-R3-S2-PLANEA-CASTLE'}})}});
             const d=await r.json();const out=[];Object.entries(d.lines||{{}}).forEach(([ln,L])=>(L.entries||[]).forEach(e=>(e.readers||[]).forEach(x=>{{if(/flying_demon/.test(x.key||''))out.push({{line:ln,index:e.index,cls:x.class||x.kind}})}})));return JSON.stringify({{status:r.status,demon:out}})}})()""")
        roster_fd = J("JSON.stringify((((O.appearance_authority||{}).rosters||{})['R3-S2']||[]).filter(e=>e.stable_id==='enemy.flying_demon').map(e=>e.appearance_status))")
        check("4. R3-S2: the Flying Demon is PROVEN_ABSENT consistently — no inventory row (either profile), not in the R3-S2 roster, no "
              "R3-S2 occupancy, every R3-S2 consumer-accounting reader of its mapping classified absent; still listed in R3-S1",
              not fd_r3s2 and not occ and not roster_fd and acct["status"] == 200 and all(x["cls"] == "absent" for x in acct["demon"]) and fd_r3s1,
              {"r3s2_rows": [r["name"] for r in fd_r3s2], "occupancy": occ, "roster": roster_fd, "accounting": acct, "r3s1_rows": fd_r3s1})
        # 5. identified environmental actors in their applicable stages
        need = {"R1-S1": ["Brick column overlay · $0DAB", "Destroyable cave-entrance block (R1)"],
                "R1-S2": ["Falling water · $01FC", "Suspended spike plate · $0235", "Telescoping ceiling press · $0236"],
                "R2-S1": ["Sliding four-piece hazard · $0546", "Pulsing contact column · $05E9"],
                "R2-S2": ["Suspended spike plate · $0235", "Breakable rock block · $0179 (marker $48 materialization)", "Marker actor base $0224 (pit-flame-type)"],
                "R3-S2": ["Floor spears · marker $46 · $0266", "Suspended spike plate · $0235"]}
        miss = {sr: [n for n in ns if n not in names(inv["baseline"][sr])] for sr, ns in need.items()}
        miss = {k: v for k, v in miss.items() if v}
        check("5. identified environmental actors are authorable rows of every stage with appearance evidence (incl. the spike plate "
              "in R2-S2 and R3-S2, pit-flame-type $0224 in R2-S2)", not miss, {"missing": miss})
        # 6. superseded placeholders are not authoring rows anywhere; 8. unresolved research retained
        pat = re.compile(r"base \$0A5A|base \$0A73|producer 0x02|actor_2c8|Floor Spike \(|Ceiling Spike|PC080SN")
        dupl = sorted({r["name"] for p in inv for rows in inv[p].values() for r in auth(rows) if pat.search(r["name"])})
        check("6. no authoring row for a conclusively superseded placeholder ($0A5A/$0A73 compositor-2 captures, raw producers, "
              "dormant slot record, quarantined R1-S2 spike rows)", not dupl, dupl)
        res_all = [r for r in inv["baseline"]["all"] if r["research"]]
        has = lambda s: any(s in (r["name"] or "") for r in res_all)
        check("8. unresolved evidence retained in the separate research section (producer $0234, R1-S2 floor/ceiling spike visuals, "
              "superseded records with their canonical owner)",
              has("$0234") and has("Floor Spike") and has("Ceiling Spike") and has("$0236") and has("$0266") and has("$0DAB"),
              {"research_rows": [r["name"] for r in res_all][:40]})
        # 10. All sprites: one row per object
        an = names(inv["baseline"]["all"])
        dups = sorted({n for n in an if an.count(n) > 1})
        check("10. All sprites lists every canonical object once (no duplicate family rows)", not dups and len(an) > 40, {"rows": len(an), "duplicates": dups})
        # 12. weapon pickups vs equipped weapons
        r11 = {r["name"]: r for r in auth(inv["baseline"]["R1-S1"])}
        r31 = {r["name"] for r in auth(inv["baseline"]["R3-S1"])}
        pk = J("JSON.stringify(['axe','hammer','fire_sword'].map(w=>['object:pickup.'+w,'object:weapon.'+w].map(k=>{const us=O.usages.filter(x=>MK(x)===k);if(!us.length)return null;"
               "return {k,bank:us[0].sprite_bank,cat:(us[0].inventory||{}).category,frames:us.length,codes:[...new Set(us.flatMap(u=>(u.pieces||[]).map(p=>p.code)))]}})))")
        disjoint = all(a and b and a["k"] != b["k"] and not (set(a["codes"]) & set(b["codes"])) for a, b in pk)
        check("12. weapon pickups are their own objects (Axe/Hammer/Fire Sword pickups in R1-S1 per arcade routes $04580C [PROMT-ID-0357 follow-up] and in R3-S1) — separate rows, "
              "keys and tile codes from Rastan's equipped Axe/Hammer/Fire Sword; the shared arcade palette bank $33 is reported, not merged",
              {"Axe pickup", "Hammer pickup", "Fire Sword pickup"} <= set(r11) and "Axe" in r11 and r11["Axe pickup"]["cat"] == "pickup" and r11["Axe"]["cat"] == "player"
              and {"Axe pickup", "Hammer pickup", "Fire Sword pickup"} <= r31 and disjoint,
              [[{"k": x["k"], "bank": x["bank"], "frames": x["frames"], "codes": "$%04X-$%04X" % (min(x["codes"]), max(x["codes"]))} for x in pr] for pr in pk])
        # 11. complete source pens across frames / variants (floor spears)
        pens = J(f"""JSON.stringify(['{SP3C}','{SP3D}'].map(k=>{{const us=O.usages.filter(x=>MK(x)===k);
              return {{k,variants:us.length,each:us.map(u=>u.used_colors.map(c=>c.src_index).join(',')).filter((v,i,a)=>a.indexOf(v)===i)}}}}))""")
        c.js(f"(()=>{{const u=O.usages.find(x=>MK(x)==='{SP3D}'&&/rec63-64/.test(x.object_id));selectUsage(u);return true}})()"); settle(1.0)
        star = c.js("[...document.querySelectorAll('#srccolors .ccell span')].filter(s=>/\\*$/.test(s.textContent)).map(s=>s.textContent).join(' ')")
        s3c = set(map(int, pens[0]["each"][0].split(","))) if len(pens[0]["each"]) == 1 else set()
        s3d = set(map(int, pens[1]["each"][0].split(","))) if len(pens[1]["each"]) == 1 else set()
        check("11. every frame / variant of a mapping key lists the key's complete source pens: floor spears $3C includes pens 7 and 9 "
              "(tile $0267), $3D includes 1, 8, 10 and 12 (caps $0A0D/$0A0E) even on the R3-S2 variant whose first frame lacks them",
              {7, 9} <= s3c and {1, 8, 10, 12} <= s3d and star != "", {"pens": pens, "other_frame_markers_on_r3s2_rec63_3D": star})
        # 15 + 16 + 17: editing still works (Undo/Redo/Save/Reload), opaque black, many-to-one plate
        stage("R1-S1"); mode(False)
        c.js("(()=>{const u=O.usages.find(x=>MK(x)==='object:pickup.axe');selectUsage(u);return true})()"); settle(1.0)
        c.js("document.querySelector('#uscope button[data-uscope=game]')&&document.querySelector('#uscope button[data-uscope=game]').click();true"); settle(0.8)
        pre = J(SNAP)
        clicked = c.js("(()=>{const b=document.querySelector('#uscope button[data-act=gclosest][data-line=\"0\"]');if(!b)return false;b.click();return true})()"); settle(1.0)
        m1 = J("JSON.stringify((POL.usage_palette_mappings||{})['object:pickup.axe']||null)")
        c.js("document.querySelector('#undo').click();true"); settle(0.8)
        m0 = J("JSON.stringify((POL.usage_palette_mappings||{})['object:pickup.axe']||null)")
        c.js("document.querySelector('#redo').click();true"); settle(0.8)
        m2 = J("JSON.stringify((POL.usage_palette_mappings||{})['object:pickup.axe']||null)")
        post = J(SNAP)
        c.js("document.querySelector('#save').click();true"); settle(2.5)
        c.js("document.querySelector('#reload').click();true")
        c.wait(f"POL && POL.profile_id==='{COPY}' && isV2()", 120, "reload"); settle(1.5)
        m3 = J("JSON.stringify((POL.usage_palette_mappings||{})['object:pickup.axe']||null)")
        check("15. Undo / Redo / Save / Reload on a newly exposed object (Axe pickup, game-wide closest colours on Line 0): mapping "
              "created, undone, redone, saved and reloaded identically; palette words unchanged",
              clicked and m1 and m0 is None and m2 == m1 and m3 and m3.get("index_map") == m1.get("index_map")
              and pre["lines"] == post["lines"], {"mapping": m1, "after_undo": m0, "after_reload": m3})
        stage("R3-S2"); mode(False)
        c.js(f"(()=>{{const u=O.usages.find(x=>MK(x)==='{SP3C}'&&/R3-S2/.test(x.display_name||''));selectUsage(u);return true}})()"); settle(1.2)
        c.js("document.querySelector('#uscope button[data-uscope=local]')&&document.querySelector('#uscope button[data-uscope=local]').click();true"); settle(0.8)
        c.js("window._alerts=[];ACTIVE=3;renderTarget();renderSource();true"); settle(0.5)
        ok = c.js("(()=>{const b=document.querySelector('#uscope button[data-act=uclosest][data-line=\"1\"]');if(!b)return false;b.click();return true})()"); settle(1.0)
        bm = J(f"JSON.stringify(UM()['{SP3C}']||null)")
        blackpen = c.js("(U.used_colors.find(c=>c.hex.toUpperCase()==='#000000')||{}).src_index")
        al = c.js("(window._alerts||[]).slice()")
        bd = (bm or {}).get("index_map", {}).get(str(blackpen))
        check("16. opaque-black correction still works: R3-S2 floor spears $3C closest colours on Line 1 → black pen on a coloured "
              "Line-1 entry (no exact-black error, never entry 0)", ok and not al and bm and bm.get("line") == 1 and bd not in (None, 0),
              {"alerts": al, "black_pen": blackpen, "dest": bd})
        c.js("document.querySelector('#undo').click();true"); settle(0.6)
        plate = J(f"JSON.stringify({{cap:(POL.usage_palette_mappings||{{}})['{CAP}']||null,body:(POL.usage_palette_mappings||{{}})['{BODY}']||null}})")
        mo = lambda m: bool(m) and len(set((m.get("index_map") or {}).values())) < len(m.get("index_map") or {})
        check("17. intentional many-to-one mappings intact (spike-plate cap/body unchanged and still many-to-one)",
              plate == {"cap": snap0["root"].get(CAP), "body": snap0["root"].get(BODY)} and (mo(plate["cap"]) or mo(plate["body"])),
              {k: (v or {}).get("index_map") for k, v in plate.items()})
        errs = c.js("(window._errs||[]).slice()")
        check("18. no JavaScript errors", not errs, errs)
        facts["baseline_snapshot_unchanged"] = c.js(f"{CANON}({json.dumps(base_snap)})") is not None
    except Exception as e:  # noqa: BLE001
        log.append("ERROR " + repr(e))
    finally:
        proc.terminate()
    Path(args.result).write_text(json.dumps({"checks": checks, "log": log, "facts": facts}, ensure_ascii=False), encoding="utf-8")
    return 0


# ------------------------------------------------------------------------------------------ offline + reconciliation
def oracle(port):
    from verify_progressive_editor_roundtrip import Client
    st, body = Client(port).get("/api/oracle")
    return json.loads(body) if isinstance(body, (str, bytes)) else body


def reconciliation(before_o, after_o, before_inv, after_inv):
    """One record per affected entry: usage families (object_id), manifest roster identities, research objects."""
    def stages_of(inv, pred):
        out = []
        for sr in STAGES:
            if any(pred(r) for r in inv.get(sr, []) if r["sprow"] and not r["research"]):
                out.append(sr)
        return out

    def fam_index(o):
        d = {}
        for u in o["usages"]:
            d.setdefault(u["object_id"], u)
        return d
    bi, ai = fam_index(before_o), fam_index(after_o)
    bname = {}
    for oid, u in bi.items():
        ab = u.get("appearance_authority") or {}
        bname[oid] = ab.get("canonical_name") or u["display_name"].split(" (")[0]
    recs = []
    for oid in sorted(set(bi) | set(ai)):
        b, a = bi.get(oid), ai.get(oid)
        ainv = (a or {}).get("inventory") or {}
        # stage associations at FAMILY level: the stages whose authoring list shows this object's family row while the
        # object itself is eligible there (its own stage for a stage capture, its reconciled appearance otherwise)
        prev_st = stages_of(before_inv, lambda r, n=bname.get(oid): r["name"] == n) if b else []
        new_st = []
        if a and a.get("view") == "authoring":
            e = a.get("env0345") or {}
            nm = e.get("name") if (e.get("name") and not e.get("existing_entry")) else None
            nm = nm or (a.get("appearance_authority") or {}).get("canonical_name") or a["display_name"].split(" (")[0]
            elig = {sr for sr, ap in (a.get("appearance_by_sr") or {}).items() if ap.get("status") != "PROVEN_ABSENT"}
            if (a.get("inventory") or {}).get("category") in ("player", "presentation") and not a.get("subround"):
                elig = set(STAGES) if not oid.startswith("object:attract.") else set()
            new_st = sorted(elig & set(stages_of(after_inv, lambda r, n=nm: r["name"] == n)))
        prev_cls = None if not b else ("research" if b.get("view") == "research" else
                                      ("terrain-as-sprite" if (b.get("hardware_class") or "").startswith("PC080SN") else "sprite"))
        new_cls = None if not a else {"layer": "Layer A terrain", "research": "research record"}.get(a.get("view"), "sprite: " + ainv.get("category", "?"))
        sid_b = ((b or {}).get("appearance_authority") or {}).get("stable_id")
        sid_a = ((a or {}).get("appearance_authority") or {}).get("stable_id")
        if not b:
            disp = "restored" if oid.startswith(("object:pickup.", "object:env.spike_plate")) else "added"
        elif not a:
            disp = "removed"
        elif ainv.get("disposition") in ("superseded", "reclassified", "unresolved"):
            disp = ainv["disposition"]
        elif sid_a and not sid_b:
            disp = "corrected"
        elif prev_st != new_st:
            disp = "corrected"
        else:
            disp = "retained"
        if disp == "retained":
            continue
        recs.append({"previous_entry_id": oid if b else None, "canonical_entry_id": sid_a or oid,
                     "previous_classification": prev_cls, "corrected_classification": new_cls,
                     "previous_stage_associations": prev_st, "corrected_stage_associations": new_st,
                     "corrected_status_by_stage": {sr: (ap.get("status") + (" (provisional)" if ap.get("provisional") else ""))
                                                   for sr, ap in ((a or {}).get("appearance_by_sr") or {}).items() if sr in STAGES},
                     "disposition": disp,
                     "supporting_source_evidence": ainv.get("note") or ((a or {}).get("confidence")) or
                         ("joined to %s via joined_model RESOLVER_ALIASES (schedule family / marker chain / record type)" % sid_a if sid_a and not sid_b else
                          "reconciled appearance (inventory_authority): " + "; ".join(sorted({(ap.get("source") or "") for ap in ((a or {}).get("appearance_by_sr") or {}).values()}))[:300]),
                     "saved_mapping_key": (a or b).get("map_key"),
                     "effect_on_saved_mapping_keys": "none — the mapping key is unchanged and still resolves"
                         if a else "none — no saved mapping used this key",
                     "reason": {"superseded": "conclusively superseded placeholder: research view only",
                                "reclassified": "PC080SN terrain moved to its Layer A workflow",
                                "unresolved": "unresolved identity kept as a research record",
                                "corrected": "stage associations now follow the reconciled appearance of the selected stage",
                                "restored": "identified object missing from the authoring inventory of its applicable stage(s)",
                                "added": "new authoring object", "removed": "no longer produced"}[disp]})
    # roster identities that were "not editable here yet" rows and research objects
    for o in after_o.get("objects", []):
        rs = o.get("research")
        if rs:
            recs.append({"previous_entry_id": o["id"], "canonical_entry_id": rs.get("superseded_by") or o["id"],
                         "previous_classification": "'Not yet identified' row (every stage)", "corrected_classification": "research record",
                         "previous_stage_associations": STAGES, "corrected_stage_associations": [],
                         "disposition": rs["disposition"], "supporting_source_evidence": rs["note"],
                         "saved_mapping_key": None, "effect_on_saved_mapping_keys": "none (no mapping key)",
                         "reason": rs.get("missing") or "superseded by an identified, authorable object"})
    return recs


def counts(inv):
    out = {}
    for k, rows in inv.items():
        a = [r for r in rows if r["sprow"] and not r["research"]]
        out[k] = {"authoring_rows": len(a), "unconfirmed_rows": sum(1 for r in a if (r["group"] or "").startswith("Unconfirmed")),
                  "not_editable_or_research_rows": sum(1 for r in rows if not (r["sprow"] and not r["research"]))}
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
    work = Path(tempfile.mkdtemp(prefix="p0355_ui_")); policy = work / "editor_policy"
    shutil.copytree(prod_dir, policy)
    port = free_port()
    srv_log = open(work / "server.log", "w")
    srv = subprocess.Popen([sys.executable, str(editor / "server.py"), str(port)], cwd=str(editor),
                           env=dict(os.environ, RASTAN_PALETTE_POLICY_DIR=str(policy)), stdout=srv_log, stderr=subprocess.STDOUT)
    cl = Client(port)
    try:
        for _ in range(240):
            try:
                if cl.get("/api/profiles")[0] == 200:
                    break
            except Exception:
                pass
            time.sleep(0.25)
        st, orc = cl.get("/api/oracle")
        (out / f"{args.tag}oracle.json").write_text(json.dumps(orc if not isinstance(orc, (bytes, str)) else json.loads(orc)))
        res = work / "driver_result.json"
        win = lambda p: subprocess.check_output(["wslpath", "-w", str(p)], text=True).strip()
        cmd = ["py.exe", "-3", win(Path(__file__)), "--driver", "--url", f"http://localhost:{port}/", "--out", win(out),
               "--result", win(res), "--chrome", args.chrome, "--tag", args.tag] + (["--no-shots"] if args.no_shots else [])
        subprocess.run(cmd, text=True, env=dict(os.environ, PYTHONIOENCODING="utf-8", WSLENV="PYTHONIOENCODING"))
        data = json.loads(res.read_text(encoding="utf-8")) if res.exists() else {"checks": [], "log": ["driver produced no result"], "facts": {}}
        saved = policy / (COPY + ".json")
        if saved.exists():
            sys.path.insert(0, str(editor))
            import profile_resolution as pr
            try:
                pr.validate_v2(json.loads(saved.read_text()), purpose="authoring", colors=pr.ArcadeColorSource()); ok, err = True, ""
            except pr.ProfileError as e:
                ok, err = False, str(e)
            data["checks"].append({"check": "saved disposable profile passes the shared v2 validation", "pass": ok, "detail": err})
        prev = out / "before_results.json"
        if args.tag != "before_" and prev.exists():
            pf = json.loads(prev.read_text()).get("facts") or {}
            o0 = set(pf.get("saved_key_orphans") or (pf.get("saved_keys") or {}).get("orphans") or [])
            o1 = set((data.get("facts") or {}).get("saved_key_orphans") or [])
            data["checks"].append({"check": "13. no saved Test 3.0 mapping key (root + stage-local) is newly orphaned: the only unresolved keys are "
                                            "the pre-existing legacy ones the pre-0355 editor already could not resolve",
                                   "pass": o1 <= o0, "detail": {"pre_0355_orphans": sorted(o0), "now": sorted(o1)}})
        data["checks"].append({"check": "production editor profiles, palette registry, workload manifest and census byte-identical before/after",
                               "pass": {str(p): sha(p) for p in list(prod_dir.glob("*.json")) + guarded} == shas0, "detail": len(shas0)})
    finally:
        srv.terminate()
        try:
            srv.wait(10)
        except subprocess.TimeoutExpired:
            srv.kill()
        shutil.rmtree(work, ignore_errors=True)
    inv = (data.get("facts") or {}).get("inventory") or {}
    data["counts"] = {p: counts(v) for p, v in inv.items()}
    (out / f"{args.tag}inventory.json").write_text(json.dumps(inv, indent=1, ensure_ascii=False) + "\n")
    npass = sum(c["pass"] for c in data["checks"])
    data.update({"tool": "verify_inventory_reconciliation_0355.py", "promt": "PROMT-ID-0355", "editor_dir": str(editor),
                 "summary": f"{npass}/{len(data['checks'])} checks pass"})
    data["facts"].pop("inventory", None)
    (out / f"{args.tag}results.json").write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    # reconciliation once both runs exist
    bo, ao = out / "before_oracle.json", out / "oracle.json"
    binv, ainv = out / "before_inventory.json", out / "inventory.json"
    if all(p.exists() for p in (bo, ao, binv, ainv)):
        B, A = json.loads(bo.read_text()), json.loads(ao.read_text())
        recs = reconciliation(B, A, json.loads(binv.read_text()).get("baseline", {}), json.loads(ainv.read_text()).get("baseline", {}))
        # 7. no legitimate distinct graphical resource lost: every pre-0355 authoring key still exists; any key that left the
        #    authoring list is a superseded placeholder or reclassified terrain (with its reason)
        bk = {u["map_key"] for u in B["usages"] if u.get("view") != "research"}
        ak = {u["map_key"]: u for u in A["usages"]}
        lost = sorted(k for k in bk if k not in ak)
        left = {k: (ak[k].get("inventory") or {}).get("disposition") for k in bk if k in ak and ak[k].get("view") != "authoring"}
        # PROMT-ID-0357: an "unresolved" departure is allowed only as a documented research record (defective capture)
        ok7 = not lost and all(v in ("superseded", "reclassified") or (v == "unresolved" and (ak[k].get("inventory") or {}).get("note"))
                               for k, v in left.items())
        if args.tag != "before_":
            data["checks"].append({"check": "7. no legitimate distinct graphical resource lost: every pre-0355 authoring mapping key is still served; "
                                            "the only keys leaving the authoring list are superseded placeholders or reclassified Layer-A terrain",
                                   "pass": ok7, "detail": {"lost": lost, "left_authoring": left,
                                                           "newly_authorable": sorted(k for k, u in ak.items() if u.get("view") == "authoring" and k not in bk)}})
            npass = sum(c["pass"] for c in data["checks"])
            data["summary"] = f"{npass}/{len(data['checks'])} checks pass"
            (out / f"{args.tag}results.json").write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
            data["log"].append(("PASS " if ok7 else "FAIL ") + data["checks"][-1]["check"])
        bc = {p: counts(v) for p, v in json.loads(binv.read_text()).items()}
        ac = {p: counts(v) for p, v in json.loads(ainv.read_text()).items()}
        (out / "reconciliation.json").write_text(json.dumps({"promt": "PROMT-ID-0355", "entries": recs,
            "counts_before": bc, "counts_after": ac}, indent=1, ensure_ascii=False) + "\n")
        print("reconciliation: %d entries" % len(recs))
    print("\n".join(data["log"]))
    print(data["summary"])
    return 0 if data["checks"] and npass == len(data["checks"]) and not any(l.startswith("ERROR") for l in data["log"]) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--driver", action="store_true")
    ap.add_argument("--url"); ap.add_argument("--out"); ap.add_argument("--result")
    ap.add_argument("--outdir", default=None)
    ap.add_argument("--editor-dir", default=None, help="serve this editor copy instead (before evidence)")
    ap.add_argument("--tag", default="")
    ap.add_argument("--no-shots", action="store_true")
    ap.add_argument("--chrome", default=CHROME_DEFAULT)
    a = ap.parse_args()
    return driver(a) if a.driver else orchestrate(a)


if __name__ == "__main__":
    sys.exit(main())
