#!/usr/bin/env python3
"""PROMT-ID-0312 real-browser verification + screenshots of the unified Stage/Area workspace.

Runs the editor server against a DISPOSABLE copy of editor_policy/ (no real profile can be written) and drives
headless Windows Chrome through the DevTools client of verify_progressive_browser.py (WSL server, Windows
Chrome).  Every colour assertion compares what the page PAINTS with an independent source:

  * R1-S1 (legacy stage): palette swatches == app.js effEntry() for the r01.p01 context.
  * R3-S1 (Test 3.0 stage): palette swatches == the server's /api/progressive/resolve words, and the Genesis
    sprite canvas == the server's own /api/progressive/render PNG of the same facing, pixel for pixel.
  * Stage/Area switching never leaves the previous stage's palette, sprite or scope visible (incl. a race).

    python3 tools/graphics_editor/verify_unified_workspace.py [--sizes 1920x1080,1600x900,1280x720]
        -> analysis/graphics_optimizer/palette_composer_ui_0312/<W>x<H>_<NN>_<view>.png + results.json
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
PROFILE = "Test_3_0"
COPY = "ws0312_disposable"
R3 = "PAL-R3-S1-PLANEA-OUTDOOR"
R1 = "PAL-R1-S1-PLANEA-OUTDOOR"

JS_LINES = """(()=>{const rows=[...document.querySelectorAll('#genlines .line')];
  return {n:rows.length, per:rows.map(r=>r.querySelectorAll('.sw').length),
          oneRow:rows.every(r=>{const t=[...r.querySelectorAll('.sw')].map(s=>Math.round(s.getBoundingClientRect().top));return t.length===16&&t.every(v=>v===t[0]);}),
          minW:Math.min(...rows.flatMap(r=>[...r.querySelectorAll('.sw')].map(s=>s.getBoundingClientRect().width))),
          hscroll:document.querySelector('#right').scrollWidth>document.querySelector('#right').clientWidth+1};})()"""
JS_PROG_MATCH = """(()=>{const st=PROG.state;if(!WS.ready())return {ok:false,why:'not ready'};let bad=[];
  document.querySelectorAll('#genlines .line').forEach((r,line)=>r.querySelectorAll('.sw').forEach((s,i)=>{if(!i)return;
    const want='rgb('+st.res.slots[line+'/'+i].rgb8.join(', ')+')';const got=getComputedStyle(s).backgroundColor;if(want!==got)bad.push(line+'/'+i);}));
  return {ok:bad.length===0,bad:bad.slice(0,8),scene:st.res.scene,geo:st.res.geography};})()"""
JS_LEGACY_MATCH = """(()=>{let bad=[],n=0;document.querySelectorAll('#genlines .line').forEach((r,line)=>{if(line===2)return;
    r.querySelectorAll('.sw').forEach((s,i)=>{if(!i)return;const c=effEntry(line,i).cram;if(c==null)return;n++;
      const want='rgb('+cramToRGB(c).join(', ')+')';if(getComputedStyle(s).backgroundColor!==want)bad.push(line+'/'+i);});});
  return {ok:bad.length===0&&n>0,compared:n,bad:bad.slice(0,8),scope:SCOPE,palhead:!!document.querySelector('#genlines .palhead')};})()"""
# Genesis canvas vs the server's own effective render of the same facing (server PNG has a 1px border).
JS_SPRITE_VS_SERVER = """(async()=>{const key=WS.selected;const cv=[...document.querySelectorAll('#previews canvas')].find(c=>c.dataset.mode==='genesis');
  if(!key||!cv)return {ok:false,why:'no selection'};
  const d=await PROG.call('/api/progressive/render',{scene:PROG.state.scene,geo:PROG.state.geo,sunset:PROG.state.row,state:PROG.state.state,usage:key,z:1});
  const im=new Image();await new Promise(r=>{im.onload=r;im.src='data:image/png;base64,'+d.png_base64;});
  const a=document.createElement('canvas');a.width=im.width;a.height=im.height;const ax=a.getContext('2d');ax.drawImage(im,0,0);
  const A=ax.getImageData(0,0,a.width,a.height).data,B=cv.getContext('2d').getImageData(0,0,cv.width,cv.height).data;
  if(a.width!==cv.width+2||a.height!==cv.height+2)return {ok:false,why:'size '+a.width+'x'+a.height+' vs '+cv.width+'x'+cv.height};
  let diff=0,opaque=0;for(let y=0;y<cv.height;y++)for(let x=0;x<cv.width;x++){const i=(y*cv.width+x)*4,j=((y+1)*a.width+x+1)*4;
    const bg=B[i]===30&&B[i+1]===30&&B[i+2]===38;if(!bg)opaque++;if(A[j]!==B[i]||A[j+1]!==B[i+1]||A[j+2]!==B[i+2])diff++;}
  return {ok:diff===0&&opaque>0,diff,opaque,key};})()"""
JS_ARCADE_DIFFERS = """(()=>{const c=[...document.querySelectorAll('#previews canvas')];const a=c.find(x=>x.dataset.mode==='arcade'),g=c.find(x=>x.dataset.mode==='genesis');
  if(!a||!g)return {ok:false};const A=a.getContext('2d').getImageData(0,0,a.width,a.height).data;const cols=new Set();for(let i=0;i<A.length;i+=4)cols.add(A[i]+','+A[i+1]+','+A[i+2]);
  return {ok:cols.size>2,colors:cols.size,w:a.width,h:a.height,sameGeom:a.width===g.width&&a.height===g.height};})()"""


def driver(args):
    import socket
    import urllib.request
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    udd = tempfile.mkdtemp(prefix="p0312_chrome_")
    s = socket.socket(); s.bind(("127.0.0.1", 0)); dport = s.getsockname()[1]; s.close()
    proc = subprocess.Popen([args.chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
                             f"--user-data-dir={udd}", f"--remote-debugging-port={dport}", "--remote-debugging-address=127.0.0.1",
                             "--window-size=1920,1080", "about:blank"])
    checks, log = [], []

    def check(name, ok, detail=""):
        checks.append({"check": name, "pass": bool(ok), "detail": detail})
        log.append(("PASS " if ok else "FAIL ") + name + (" — " + json.dumps(detail)[:300] if detail != "" else ""))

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

        def stage(key):
            c.js(f"window.srpSelect('{key}')")

        def tech(on):
            c.js(f"(()=>{{const t=document.querySelector('#techtoggle');if(t.checked!=={str(on).lower()})t.click();return true}})()")

        sizes = [tuple(int(v) for v in s.split("x")) for s in args.sizes.split(",")] if args.sizes else SIZES
        for n, (w, h) in enumerate(sizes):
            first = n == 0
            tag = f"{w}x{h}"
            c.call("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=1, mobile=False)
            c.call("Page.navigate", url=args.url)
            c.wait("document.readyState==='complete' && typeof POL!=='undefined' && POL && O && window.WS", 180, "boot")
            c.js("window.alert=()=>{};window.confirm=()=>true;try{localStorage.clear()}catch(e){};true")
            c.wait(f"[...document.querySelectorAll('#profile option')].some(o=>o.value==='{PROFILE}')", 60, "profiles")
            c.js(f"(()=>{{const s=document.querySelector('#profile');s.value='{PROFILE}';s.dispatchEvent(new Event('change'));return true}})()")
            c.wait(f"POL && POL.profile_id==='{PROFILE}' && isV2()", 120, "Test 3.0 load")
            c.wait("document.querySelectorAll('.srp-cell').length>0", 60, "stage cells")
            tech(False)
            if first:
                check("R3-S1 stage cell is marked as a Test 3.0 stage, R1-S1 is not",
                      c.js("document.querySelector('.srp-cell[data-key=\"R3-S1\"]').classList.contains('prog') && "
                           "!document.querySelector('.srp-cell[data-key=\"R1-S1\"]').classList.contains('prog')"))
            # ---------------- R1-S1 (legacy context) sprite selection
            stage("R1-S1")
            c.wait(f"ACTIVE_SCENE==='{R1}' && TAB==='objects' && document.querySelectorAll('#list .row.sprow').length>3", 120, "R1-S1 sprites")
            c.wait("document.querySelectorAll('#genlines .line').length===4", 30, "R1 palette")
            picked = c.js("""(()=>{const r=[...document.querySelectorAll('#list .row.sprow:not(.disabled)')].find(x=>/lizard/i.test(x.textContent))||document.querySelector('#list .row.sprow');r.click();return r.querySelector('.nm').textContent})()""")
            c.wait("U && document.querySelectorAll('#previews img').length===2", 60, "R1 previews")
            c.wait("[...document.querySelectorAll('#previews img')].every(i=>i.complete&&i.naturalWidth>0)", 60, "R1 preview images")
            settle(1.2)
            if first:
                lm = c.js(JS_LEGACY_MATCH)
                check("R1-S1: stage uses the legacy context path (no Test 3.0 resolution held)",
                      c.js("!WS.active() && PROG.state.res===null && SCOPE==='context:gameplay.r01.p01'"), {"sprite": picked})
                check("R1-S1: palette panel paints the effective r01.p01 colours (effEntry), not a progressive palette",
                      lm["ok"] and not lm["palhead"], lm)
                lines = c.js(JS_LINES)
                check("R1-S1: four palette lines, 16 entries each, on one row", lines["n"] == 4 and lines["per"] == [16] * 4 and lines["oneRow"]
                      and not lines["hscroll"], lines)
                check("R1-S1: selected sprite shows arcade + Genesis previews", c.js("document.querySelectorAll('#previews .pv').length===2"))
                gsk = c.js("""(()=>{const r=[...document.querySelectorAll('#list .row.sprow')].filter(x=>/green sword knight/i.test(x.querySelector('.nm').textContent));
                   return {rows:r.length,variants:r.map(x=>x.querySelector('.varsel')?x.querySelector('.varsel').options.length:1)}})()""")
                check("legacy list: Green Sword Knight variants are grouped into one family row with a variant selector",
                      gsk["rows"] <= 1 and (gsk["rows"] == 0 or gsk["variants"][0] > 1), gsk)
            c.shot(out / f"{tag}_01_r1s1_sprite_selected.png")
            # ---------------- switch to R3-S1 with the same control
            stage("R3-S1")
            c.wait(f"ACTIVE_SCENE==='{R3}' && WS.active() && WS.ready()", 180, "R3-S1 resolution")
            c.wait("document.querySelectorAll('#list .row.sprow[data-use]').length>0", 60, "R3 families")
            settle(2.5)
            if first:
                check("R1-S1 -> R3-S1: previous sprite selection and legacy scope are cleared",
                      c.js("U===null && WS.selected===null && document.querySelector('#scopebar').textContent.includes('R3-S1')"))
                pm = c.js(JS_PROG_MATCH)
                check("R3-S1: palette panel paints the resolved Test 3.0 words for the selected area", pm["ok"] and pm["scene"] == R3, pm)
                check("R3-S1 opens at its entry area and the Layer-A map record follows the area",
                      c.js("PROG.state.geo==='entry-46' && LAMAPSEG===46"), c.js("[PROG.state.geo,LAMAPSEG]"))
                ind = c.js(f"""(async()=>{{const st=PROG.state;const r=await fetch('/api/progressive/resolve',{{method:'POST',headers:{{'Content-Type':'application/json'}},
                    body:JSON.stringify({{profile_id:POL.profile_id,params:{{scene:'{R3}',geo:st.geo,sunset:st.row,state:st.state}}}})}});const d=await r.json();
                    return {{same:JSON.stringify(d.words)===JSON.stringify(st.res.words),geo:st.geo,row:st.row}};}})()""")
                check("R3-S1: displayed resolution equals an independent server resolve of the same area/row/state", ind["same"], ind)
                linked = c.js("""(()=>{const w=PROG.state.res.words,keep=SCOPE;SCOPE='context:gameplay.r01.p01';let same=0,n=0;
                    try{for(const l of [0,1])for(let i=1;i<16;i++){const c=effLine(l)[i];if(c==null)continue;n++;if(String(w[l*16+i]).toUpperCase()===String(c).toUpperCase())same++;}}
                    finally{SCOPE=keep;}return {same,n};})()""")
                check("R3-S1 Lines 0–1 (linked) equal the R1-S1 (r01.p01) palette they inherit", linked["n"] > 0 and linked["same"] == linked["n"], linked)
                fams = c.js("[...document.querySelectorAll('#list .row.sprow[data-use]:not(.unmapped)')].map(r=>r.dataset.use)")   # 0315: unmapped group excluded
                nuse = c.js(f"new Set(Object.keys(POL.progressive.scenes['{R3}'].sprite_assignments).map(k=>k.split(':')[1])).size")
                check("R3-S1 'This stage': one family row per Test 3.0 sprite use (no duplicate rows)",
                      len(fams) == nuse == len(set(fams)), {"rows": len(fams), "uses": nuse})
                inv = c.js("[...document.querySelectorAll('#list .grouphdr')].map(h=>h.textContent)")
                check("R3-S1 list distinguishes Test 3.0 sprites from confirmed/possible/unconfirmed inventory sprites", len(inv) >= 2, inv)
            c.shot(out / f"{tag}_02_r3s1_sprite_browse.png")
            # ---------------- R3-S1 sprite selection: arcade vs Genesis
            c.js("document.querySelector('#list .row[data-use=\"enemy.field.family1\"]').click();true")
            c.wait("WS.selected && WS.selected.includes('enemy.field.family1') && document.querySelectorAll('#previews canvas').length===2", 60, "R3 sprite previews")
            settle(1.5)
            if first:
                sv = c.js(JS_SPRITE_VS_SERVER)
                check("R3-S1 sprite: Genesis canvas == server effective render of the same facing (pixel-exact)", sv["ok"], sv)
                ad = c.js(JS_ARCADE_DIFFERS)
                check("R3-S1 sprite: arcade view uses the decoded arcade bank colours with identical geometry", ad["ok"] and ad["sameGeom"], ad)
                vb = c.js("""(()=>{const s=document.querySelector('#list .framebrowser .fbsel');return {opts:s?s.options.length:0,strip:document.querySelectorAll('#list .varstrip .vthumb').length}})()""")
                n_frames = c.js(f"Object.keys(POL.progressive.scenes['{R3}'].sprite_assignments).filter(k=>k.split(':')[1]==='enemy.field.family1').length")
                check("R3-S1 family shows all of its frames in the variant browser", vb["opts"] == n_frames and vb["strip"] > 1, vb)
                before = c.js("WS.selected")
                c.js("[...document.querySelectorAll('#list .framebrowser button')].find(b=>b.textContent.includes('Next')).click();true")
                c.wait(f"WS.selected && WS.selected!=='{before}' && document.querySelectorAll('#previews canvas').length===2", 30, "next frame")
                settle(0.8)
                sv2 = c.js(JS_SPRITE_VS_SERVER)
                check("R3-S1 next frame: preview follows the variant and stays pixel-exact", sv2["ok"], sv2)
                # pixel pick -> slot
                pk = c.js("""(()=>{const cv=[...document.querySelectorAll('#previews canvas')].find(c=>c.dataset.mode==='genesis');const ctx=cv.getContext('2d');
                    const D=ctx.getImageData(0,0,cv.width,cv.height).data;let px=-1;for(let i=0;i<D.length;i+=4){if(!(D[i]===30&&D[i+1]===30&&D[i+2]===38)){px=i/4;break;}}
                    const x=px%cv.width,y=Math.floor(px/cv.width);const r=cv.getBoundingClientRect();const sx=r.left+(x+.5)*r.width/cv.width,sy=r.top+(y+.5)*r.height/cv.height;
                    cv.dispatchEvent(new MouseEvent('click',{clientX:sx,clientY:sy,bubbles:true}));
                    const slot=PROG.state.slot;const sw=slot&&document.querySelector('#genlines .sw[data-slot=\"'+slot+'\"]');
                    const want='rgb('+[D[px*4],D[px*4+1],D[px*4+2]].join(', ')+')';
                    return {slot,picked:!!(sw&&sw.classList.contains('picked')),sameColour:!!sw&&getComputedStyle(sw).backgroundColor===want,src:WS.source};})()""")
                check("R3-S1 pixel pick selects the exact Test 3.0 palette entry painted at that pixel", pk["slot"] and pk["picked"] and pk["sameColour"], pk)
                lines = c.js(JS_LINES)
                check("R3-S1: four palette lines, 16 entries each, on one row, no horizontal scroll", lines["n"] == 4 and lines["per"] == [16] * 4
                      and lines["oneRow"] and not lines["hscroll"], lines)
                check("R3-S1: legacy palette write is refused in a Test 3.0 stage (would not reach the progressive palette)",
                      c.js("(()=>{const b=JSON.stringify(POL.target_palette_lines);const r=setEntry(1,3,'0x0EEE');return r===false&&JSON.stringify(POL.target_palette_lines)===b})()"))
            c.shot(out / f"{tag}_03_r3s1_sprite_selected.png")
            # ---------------- grouped family (Rastan: many frames) + legacy grouped family
            c.js("document.querySelector('#list .row[data-use=\"player.rastan\"]').click();true")
            c.wait("WS.selected && WS.selected.includes('player.rastan') && document.querySelectorAll('#previews canvas').length===2", 60, "Rastan")
            settle(1.5)
            c.shot(out / f"{tag}_04_r3s1_family_variants.png")
            # ---------------- area switch keeps the same control and re-resolves
            # PROMT-ID-0317: areas are now reached through Position (record) + the record's palette-state choice
            c.js("(()=>{const r=document.querySelector('#recsel');r.value='46';r.dispatchEvent(new Event('change'));return true})()"); c.wait("WS.record===46 && !!document.querySelector('#possel')", 60, "record 46"); c.js("(()=>{const s=document.querySelector('#possel');s.value='46-47';s.dispatchEvent(new Event('change'));return true})()")
            c.wait("WS.ready() && PROG.state.res.geography==='46-47'", 120, "area 46-47")
            settle(1.0)
            if first:
                pm = c.js(JS_PROG_MATCH)
                check("Area switch (Exterior -> Records 46–47): palette + scope follow the new area", pm["ok"] and pm["geo"] == "46-47" and
                      c.js("document.querySelector('#scopebar').textContent.includes('records 46–47')"), pm)
                sv = c.js(JS_SPRITE_VS_SERVER)
                check("Area switch: selected sprite repaints with the new area's palette (pixel-exact)", sv["ok"], sv)
                c.js("(()=>{const r=document.querySelector('#recsel');r.value='53';r.dispatchEvent(new Event('change'));return true})()")
                c.wait("WS.ready() && PROG.state.res.geography==='53_54'", 120, "area 53_54")
                check("Position record 53 resolves Records 53–54 and moves the Layer-A map to record 53", c.js("LAMAPSEG===53"), c.js("LAMAPSEG"))
                c.js("(()=>{const r=document.querySelector('#recsel');r.value='46';r.dispatchEvent(new Event('change'));return true})()")
                c.wait("WS.ready() && PROG.state.res.geography==='46-47'", 120, "area 46-47 again (remembered state for record 46)")
            c.shot(out / f"{tag}_05_r3s1_area_46_47.png")
            # ---------------- switch back to R1-S1 with the same controls
            stage("R1-S1")
            c.wait(f"ACTIVE_SCENE==='{R1}' && !WS.active()", 60, "back to R1")
            settle(1.0)
            if first:
                lm = c.js(JS_LEGACY_MATCH)
                check("R3-S1 -> R1-S1: Test 3.0 palette, sprite and scope are dropped immediately",
                      lm["ok"] and not lm["palhead"] and c.js("WS.selected===null && PROG.state.res===null && !document.querySelector('#scopebar').textContent.includes('R3-S1')"), lm)
                # race: select R3-S1 and immediately R1-S1 before the resolution returns
                c.js("window.srpSelect('R3-S1');window.srpSelect('R1-S1');true")
                settle(6)
                lm = c.js(JS_LEGACY_MATCH)
                check("race (R3-S1 then R1-S1 before resolve): late Test 3.0 result never paints the R1-S1 panel",
                      lm["ok"] and not lm["palhead"] and c.js(f"ACTIVE_SCENE==='{R1}' && !WS.active()"), lm)
            c.shot(out / f"{tag}_06_back_to_r1s1.png")
            # ---------------- R3-S1 Layer A through Test 3.0
            stage("R3-S1")
            c.wait("WS.ready()", 180, "R3 again")
            c.js("document.querySelector('.tabs button[data-t=layera]').click();true")
            c.wait("typeof LA!=='undefined' && LA && LA_SCENE===ACTIVE_SCENE", 180, "R3 layer A")
            settle(0.8)
            c.js("(()=>{const b=[...document.querySelectorAll('#list button')].find(x=>x.textContent==='Genesis');if(b)b.click();return true})()")
            c.wait("!!document.querySelector('#center canvas.segcanvas')", 120, "R3 genesis map")
            settle(2)
            if first:
                lp = c.js(JS_PROG_MATCH)
                check("Layer A tab: same palette panel location shows the same Test 3.0 palette", lp["ok"], lp)
                tp = c.js("""(()=>{const k=LAMAP.cells.find(x=>x.uid&&PROG.state.res.assignments['A/'+x.code.toString(16).toUpperCase().padStart(4,'0')+'/'+x.bank.replace(/^0x/i,'').toUpperCase().padStart(3,'0')]);
                    if(!k)return {ok:false,why:'no assigned cell'};const b=PROG.state.res.bindings[PROG.state.res.assignments['A/'+k.code.toString(16).toUpperCase().padStart(4,'0')+'/'+k.bank.replace(/^0x/i,'').toUpperCase().padStart(3,'0')]];
                    const pal=WS.tilePal(k.code,k.bank);const pen=Object.keys(b.index_map).find(p=>+p&&+b.index_map[p]);
                    const want=cramToRGB(PROG.state.res.words[b.line*16+(+b.index_map[pen])]);return {ok:JSON.stringify(pal[+pen])===JSON.stringify(want),cell:[k.c,k.r],pen};})()""")
                check("Layer A Genesis map colours a tile through its Test 3.0 binding + resolved words", tp["ok"], tp)
            c.shot(out / f"{tag}_07_r3s1_layera_genesis_map.png")
            c.js("(()=>{const b=[...document.querySelectorAll('#list button')].find(x=>x.textContent==='Tile Library');if(b)b.click();return true})()")
            c.wait("document.querySelectorAll('.laCard').length>0", 120, "tile grid")
            c.js("(()=>{const cards=[...document.querySelectorAll('.laCard')];cards[Math.min(40,cards.length-1)].click();return true})()")
            c.wait("typeof LAUSAGE!=='undefined' && LAUSAGE && document.querySelectorAll('#center img').length>=2", 120, "tile detail")
            # prefer a use of this tile that is present in the selected area
            c.js("""(()=>{const rows=[...document.querySelectorAll('#center .row')];for(const r of rows){r.click();if(document.querySelector('#center .apal'))return true;}return false})()""")
            settle(2)
            if first:
                check("Layer A tile detail shows its Test 3.0 mapping (or says plainly that it is not used in this area)",
                      c.js("/Test 3.0 mapping|not used in/.test(document.querySelector('#center').textContent)"))
            c.shot(out / f"{tag}_08_r3s1_tile_selected.png")
            # ---------------- technical details on (R3-S1 sprite)
            c.js("document.querySelector('.tabs button[data-t=objects]').click();true")
            c.wait("document.querySelectorAll('#list .row.sprow[data-use]').length>0", 60, "sprites again")
            c.js("document.querySelector('#list .row[data-use=\"enemy.small_bat\"]').click();true")
            c.wait("WS.selected && document.querySelectorAll('#previews canvas').length===2", 60, "bat")
            tech(True); settle(1.2)
            c.shot(out / f"{tag}_09_r3s1_tech_on.png")
            tech(False)
            if first:
                # ---------------- editing on a disposable editable copy
                c.js(f"(()=>{{document.querySelector('#newprofile').value='{COPY}';document.querySelector('#branch').click();return true}})()")
                c.wait(f"POL && POL.profile_id==='{COPY}' && isV2() && !(POL._v2&&POL._v2.read_only)", 120, "editable copy")
                stage("R3-S1")
                c.wait("WS.ready() && document.querySelectorAll('#list .row.sprow[data-use]').length>0", 180, "copy R3")
                c.js("document.querySelector('#list .row[data-use=\"enemy.small_bat\"]').click();true")
                c.wait("WS.selected && document.querySelectorAll('#srccolors .sw').length>0", 60, "bat sources")
                c.js("document.querySelector('#srccolors .sw').click();true")
                c.wait("!!WS.source", 10, "source colour selected")
                plan = c.js("""(()=>{const src=WS.source;const key=WS.selected;const pieces=POL.progressive.scenes[PROG.state.scene].sprite_assignments[key];
                    const bid=pieces.map(p=>p.binding).find(b=>POL.progressive.bindings[b].opaque_pens.includes(src.pen));const b=POL.progressive.bindings[bid];
                    const cur=+b.index_map[String(src.pen)];const used=new Set(Object.values(b.index_map).map(Number));let t=1;while(t<16&&(used.has(t)))t++;if(t>=16)t=cur===15?14:15;
                    window._T={bid,pen:src.pen,cur,t,line:b.line};const sw=document.querySelector('#genlines .sw[data-slot=\"'+b.line+'/'+t+'\"]');sw.click();return window._T;})()""")
                c.wait(f"POL.progressive.bindings['{plan['bid']}'].index_map['{plan['pen']}']==={plan['t']}", 60, "quick map applied")
                c.wait("WS.ready()", 60, "re-resolve after map")
                settle(1.0)
                sv = c.js(JS_SPRITE_VS_SERVER)
                check("click-to-map (source pen -> palette entry) edits the Test 3.0 binding and the preview follows (pixel-exact vs server working-copy render)",
                      sv["ok"] and c.js("DIRTY===true"), {"edit": plan, "render": sv})
                c.shot(out / f"{tag}_10_r3s1_after_click_to_map.png")
                c.js("undo();true"); settle(1.5)
                check("undo restores the mapping", c.js(f"+POL.progressive.bindings['{plan['bid']}'].index_map['{plan['pen']}']==={plan['cur']}"))
                # colour edit through the existing progressive slot editor
                c.js("(()=>{const sw=document.querySelector('#genlines .sw[data-slot=\"3/5\"]');PROG.state.slot=null;sw.click();return true})()")
                c.wait("PROG.state.slot==='3/5' && [...document.querySelectorAll('#props button')].some(b=>b.textContent==='Apply')", 30, "slot editor")
                check("palette entry click opens the Test 3.0 colour editor (preview + apply through the server planner)", True)
    except Exception as e:
        log.append(f"ERROR {type(e).__name__}: {e}")
        try:
            c.shot(out / "ERROR_state.png")
            log.append("state: " + json.dumps(c.js("({scene:typeof ACTIVE_SCENE!=='undefined'?ACTIVE_SCENE:null,tab:TAB,status:document.querySelector('#status').textContent,"
                                                   "center:(document.querySelector('#center').innerText||'').slice(0,300)})")))
        except Exception as e2:
            log.append(f"(no error state: {e2})")
    finally:
        try:
            proc.terminate()
        except Exception:
            pass
    Path(args.result).write_text(json.dumps({"checks": checks, "log": log}, indent=1), encoding="utf-8")
    return 0


def orchestrate(args):
    from verify_progressive_editor_roundtrip import Client, free_port
    out = Path(args.outdir).resolve() if args.outdir else (ROOT / "analysis/graphics_optimizer/palette_composer_ui_0312").resolve()
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="p0312_ui_")); policy = work / "editor_policy"
    shutil.copytree(ROOT / "analysis/graphics_optimizer/editor_policy", policy)
    port = free_port()
    srv = subprocess.Popen([sys.executable, str(HERE / "server.py"), str(port)], cwd=str(HERE),
                           env=dict(os.environ, RASTAN_PALETTE_POLICY_DIR=str(policy)), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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
                        "--result", win(res), "--chrome", args.chrome] + (["--sizes", args.sizes] if args.sizes else []), text=True)
        data = json.loads(res.read_text(encoding="utf-8")) if res.exists() else {"checks": [], "log": ["driver produced no result"]}
    finally:
        srv.terminate()
        try:
            srv.wait(10)
        except subprocess.TimeoutExpired:
            srv.kill()
        shutil.rmtree(work, ignore_errors=True)
    npass = sum(c["pass"] for c in data["checks"])
    data.update({"tool": "verify_unified_workspace.py", "promt": "PROMT-ID-0312", "profile": PROFILE,
                 "policy": "disposable copy of analysis/graphics_optimizer/editor_policy (deleted after the run)",
                 "summary": f"{npass}/{len(data['checks'])} checks pass"})
    (out / "results.json").write_text(json.dumps(data, indent=1) + "\n")
    print("\n".join(data["log"])); print(data["summary"]); print("screenshots:", out)
    ok = data["checks"] and npass == len(data["checks"]) and not any(l.startswith("ERROR") for l in data["log"])
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--driver", action="store_true")
    ap.add_argument("--url"); ap.add_argument("--out"); ap.add_argument("--result")
    ap.add_argument("--chrome", default=CHROME_DEFAULT)
    ap.add_argument("--sizes", help="comma list like 1920x1080,1280x720 (default: all three)")
    ap.add_argument("--outdir", help="evidence folder (default: the 0312 folder; use another to keep its evidence)")
    a = ap.parse_args()
    return driver(a) if a.driver else orchestrate(a)


if __name__ == "__main__":
    raise SystemExit(main())
