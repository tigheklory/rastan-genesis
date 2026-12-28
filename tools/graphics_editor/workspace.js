/* PROMT-ID-0312 — Unified Stage/Area workspace for the Palette Composer.
 *
 * ONE selection model: the Stage bar (R#-S#) + Area selector drive every tab.  When the selected Stage has a
 * Test 3.0 (palette-profile/v2) progressive scene, the normal Sprites / Layer A workspace, the palette panel
 * and the checks all resolve through that scene via the shared server resolver (profile_resolution.py, the
 * same path the progressive diagnostic tab uses).  Otherwise the legacy context path is used unchanged.
 *
 * Safety: a resolution is only displayed when it matches the CURRENT scene/area/row/state (PROG.resMatches)
 * AND the Stage bar's scene; while it is pending the panel says "Resolving", never shows the old palette.
 * Legacy palette/mapping writes are refused in a progressive stage (app.js progStageBlocked) because they
 * would not reach the progressive palette.  Edits here go through /api/progressive/edit (server-planned and
 * validated), become part of the working copy, and reach disk only on Save.  Nothing here builds a ROM. */
(function () {
  'use strict';
  const P = () => window.PROG;
  const S = () => window.PROG.state;
  let PU = null;          // selected Test 3.0 sprite facing key (scene sprite_assignments key)
  let PSRC = null;        // selected source colour of PU: {bank, pen}
  let LU = null;          // inventory usage previewed in a progressive stage (not part of Test 3.0)
  let TSRC = null;        // selected source pen of the open Layer-A tile
  let TTARGET = 'shared'; // Layer-A mapping edit target
  let FRAMES = {};        // profile|scene|key -> Promise(frame geometry: raw pens + arcade bank colours)
  let THUMBS = [];        // live thumbnail canvases, repainted after each resolution
  const BG = [30, 30, 38], NOTRES = [96, 96, 104];

  // ------------------------------------------------------------------ selection model
  function sceneId() {
    if (typeof isV2 !== 'function' || !isV2() || !POL || !POL.progressive || !ACTIVE_SCENE) return null;
    return POL.progressive.scenes[ACTIVE_SCENE] ? ACTIVE_SCENE : null;
  }
  const active = () => !!sceneId();
  // PROMT-ID-0317: also not ready while a position change is still being applied (NAV.pending) or the scene
  // summary was dropped (Save) — the panel/chip/checks never report a palette that is not the current one.
  const ready = () => { const st = S(); return !!(st && st.summary && st.scene === sceneId() && P().resMatches() && NAV.pending == null); };
  const stageKey = () => (typeof apActiveSubround === 'function' && apActiveSubround()) || '';
  // PROMT-ID-0317: one consistent vocabulary for configurations (server stage_positions.label) with a
  // name-only fallback when the scene has no position table.
  function areaLabel(g) {
    if (!g) return '—';
    if (NAV.pos && NAV.pos.labels && NAV.pos.labels[g]) return NAV.pos.labels[g];
    const nums = (g.match(/\d+/g) || []).map(Number);
    const word = g.replace(/[\d_-]+/g, ' ').trim();
    const base = word ? word.charAt(0).toUpperCase() + word.slice(1) : 'Configuration';
    return base + (nums.length ? ' · record' + (nums.length > 1 ? 's ' + nums[0] + '–' + nums[1] : ' ' + nums[0]) : '');
  }
  const baseLabel = g => areaLabel(g).split(' · ')[0];
  const stateLabel = s => s === 'initializer' ? 'Start' : s.replace(/^active_(\d+)$/, (x, n) => 'Active ' + (+n + 1))
    .replace(/^held_after_(\d+)$/, (x, n) => 'Held after ' + (+n + 1));

  // ------------------------------------------------------------------ PROMT-ID-0317 position model
  // Browsing = Round / Subround (Stage bar) + backing record (Position).  The applicable palette is resolved
  // automatically from the record (progressive: server stage_positions over the original scroll progression;
  // legacy: the stage's single Plane-A context).  Authoring scope stays separate (family panel / mapping target).
  const NAV = {record: null, choice: {}, override: null, pos: null, posFor: null, posErr: null, t0: 0, gen: 0};
  const stageInfo = () => (window.srpCurrent ? window.srpCurrent() : null);
  const recPos = r => (NAV.pos && NAV.pos.supported && NAV.pos.records) ? NAV.pos.records.find(x => x.record === r) || null : null;
  function legacyEnvAt(r) {        // non-primary Plane-A environment covering record r (e.g. an R1-S1 cave)
    const sr = stageInfo(); if (!sr) return null;
    const envs = (sr.environments || []).filter(e => e.family === 'PLANEA' && e.records);
    const sub = envs.slice(1).find(e => r >= e.records[0] && r <= e.records[1]);
    return sub || envs[0] || null;
  }
  const niceEnv = e => String(e.env).toLowerCase().replace(/(^|[-_ ])([a-z0-9])/g, (m, p, c) => (p ? ' ' : '') + c.toUpperCase());
  function recordLabel(r) {
    const rp = recPos(r);
    if (rp) return 'Record ' + r + ' · ' + baseLabel(rp.default);
    const e = legacyEnvAt(r); return 'Record ' + r + (e ? ' · ' + niceEnv(e) : '');
  }
  function loadPositions() {        // one request per profile+scene; superseded only by a scene/profile change
    const sid = sceneId(), pol = POL; if (!sid) return Promise.resolve();
    const key = pol.profile_id + '|' + sid;
    if ((NAV.pos || NAV.posErr) && NAV.posFor === key) return Promise.resolve();
    if (NAV.posP && NAV.posPKey === key) return NAV.posP;
    NAV.pos = null; NAV.posErr = null; NAV.posPKey = key;
    NAV.posP = P().call('/api/progressive/positions', {scene: sid}).then(d => {
      if (sceneId() !== sid || !POL || POL.profile_id !== pol.profile_id) return;   // superseded
      NAV.pos = d; NAV.posFor = key;
    }).catch(e => { if (sceneId() === sid) { NAV.posErr = e.message; NAV.posFor = key; } })
      .finally(() => { if (NAV.posPKey === key) { NAV.posP = null; NAV.posPKey = null; } });
    return NAV.posP;
  }
  // Resolve the palette for the current record: manual override > chosen state at this record > default.
  function applyRecord() {
    const sid = sceneId(); if (!sid) { renderAreaBar(); return; }
    if (!NAV.pos && !NAV.posErr) { loadPositions().then(() => { if (sceneId() === sid) applyRecord(); }); renderAreaBar(); return; }
    const r = NAV.record, rp = recPos(r);
    let geo = null, row = null;
    if (NAV.override) geo = NAV.override;
    else if (rp) {
      const opt = rp.options.find(o => o.geo === NAV.choice[r]) || rp.options.find(o => o.default) || rp.options[0];
      geo = opt.geo; row = opt.geo === rp.default ? rp.default_row : (opt.rows[0] || null);
    }
    NAV.t0 = Date.now();
    setTimeout(() => { if (sceneId() === sid && !ready()) { renderProgTarget(); renderAreaBar(); } }, 10500);
    const gen = ++NAV.gen;
    NAV.pending = gen;
    P().enter(sid, geo, {row, isCurrent: () => gen === NAV.gen && sceneId() === sid})
      .then(() => { if (gen === NAV.gen) { NAV.pending = null; onResolved(); renderAreaBar(); } })
      .catch(e => { if (gen === NAV.gen) { NAV.pending = null; S().err = e.message; onResolved(); renderAreaBar(); } });
    renderAreaBar(); if (TAB !== 'progressive') { renderProgTarget(); validateProg(); }
  }
  function setRecord(r, opts) {
    if (!SCENE_RECORDS) return;
    r = Math.max(SCENE_RECORDS[0], Math.min(SCENE_RECORDS[1], +r));
    if (r === NAV.record && !(opts && opts.force)) return;
    NAV.record = r; NAV.gen++;
    LAMAPSEG = r; LAMAP = null; LAMAPSEL = null; TSRC = null;       // map follows the position; drop stale picks
    if (active()) applyRecord(); else renderAreaBar();
    if (TAB === 'layera') renderLayerA($('#list'));
  }

  function onStage() {
    PU = null; PSRC = null; LU = null; TSRC = null; FAM = null; FLAST = null;
    NAV.gen++; NAV.record = SCENE_RECORDS ? SCENE_RECORDS[0] : null; NAV.choice = {}; NAV.override = null;
    const sid = sceneId();
    if (!sid) { if (P()) P().leave(); NAV.pos = null; NAV.posErr = null; NAV.posFor = null; NAV.pending = null; renderAreaBar(); return; }
    const st = S(); if (st.scene !== sid) { st.res = null; st.resKey = null; st.err = null; }
    renderAreaBar();
    applyRecord();
  }
  function stageForScene(sid) {   // diagnostic scene selector -> same Stage bar selection
    const m = /^PAL-(R\d+-S\d+)-/.exec(sid || ''); if (m && window.srpSelect) window.srpSelect(m[1], sid);
  }

  // ------------------------------------------------------------------ Position bar (header)
  function mkSel(id, title, items, value, onchange) {
    const s = el('select', 'areasel'); s.id = id; s.title = title;
    items.forEach(([v, t]) => { const o = el('option', null, t); o.value = v; s.appendChild(o); });
    s.value = value == null ? '' : String(value); s.onchange = () => onchange(s.value); return s;
  }
  function renderAreaBar() {
    const box = document.getElementById('srp-envs'); if (!box) return;
    const sr = stageInfo();
    box.innerHTML = '';
    box.appendChild(el('span', 'srp-label', 'Position'));
    if (!sr) { box.appendChild(el('span', 'srp-current', 'select a stage')); return; }
    if (sr.native !== 'native_converted' || !SCENE_RECORDS) {
      box.appendChild(el('span', 'srp-current', sr.key + ' — not converted yet (no native background)')); return; }
    if (NAV.record == null) NAV.record = SCENE_RECORDS[0];
    const [lo, hi] = SCENE_RECORDS, r = NAV.record;
    const nav = el('span', 'posnav');
    const prev = el('button', 'mini', '◀'); prev.id = 'posprev'; prev.title = 'Previous record'; prev.disabled = r <= lo; prev.onclick = () => setRecord(r - 1);
    const recs = []; for (let i = lo; i <= hi; i++) recs.push([i, recordLabel(i)]);
    const rs = mkSel('recsel', 'Position in ' + sr.key + ' (backing record)', recs, r, v => setRecord(+v));
    const next = el('button', 'mini', '▶'); next.id = 'posnext'; next.title = 'Next record'; next.disabled = r >= hi; next.onclick = () => setRecord(r + 1);
    nav.appendChild(prev); nav.appendChild(rs); nav.appendChild(next);
    box.appendChild(nav);
    if (active()) progressivePaletteBar(box, r); else legacyPaletteBar(box, sr, r);
  }
  function progressivePaletteBar(box, r) {
    const sid = sceneId(), st = S(), sc = st.summary && st.summary.scenes[sid];
    box.appendChild(el('span', 'srp-label', 'Palette'));
    if (!NAV.pos && !NAV.posErr) { box.appendChild(el('span', 'srp-current palstat wait', 'Finding the palette for record ' + r + '…')); return; }
    const rp = recPos(r);
    if (NAV.posErr || (NAV.pos && !NAV.pos.supported)) {
      // No source table: say so, and let Tighe pick the configuration explicitly (never guessed).
      box.appendChild(el('span', 'srp-current palnote', (NAV.posErr ? 'Automatic resolution failed: ' + NAV.posErr : NAV.pos.reason)));
      if (sc) box.appendChild(mkSel('mansel', 'Configuration (manual)', Object.keys(sc.geographies).map(g => [g, areaLabel(g)]), st.geo,
        v => { NAV.override = v; applyRecord(); }));
    } else if (NAV.override) {
      const ov = el('span', 'srp-current palnote override', 'Manual configuration: ' + areaLabel(NAV.override) +
        (rp ? ' — record ' + r + ' normally uses ' + baseLabel(rp.default) : ''));
      ov.id = 'overridenote'; box.appendChild(ov);
      const back = el('button', 'mini', 'Return to automatic'); back.id = 'posauto'; back.onclick = () => { NAV.override = null; applyRecord(); };
      box.appendChild(back);
    } else if (rp && rp.options.length > 1) {
      box.appendChild(mkSel('possel', 'Record ' + r + ' passes through ' + rp.options.length + ' palette configurations; the default is the arcade preset position',
        rp.options.map(o => [o.geo, o.label + (o.default ? ' (default here)' : '')]), st.geo && rp.options.some(o => o.geo === st.geo) ? st.geo : rp.default,
        v => { NAV.choice[r] = v; applyRecord(); }));
    } else if (rp) {
      const a = el('span', 'srp-current palauto', areaLabel(rp.default)); a.id = 'palauto'; a.title = 'Resolved automatically from the original scroll progression'; box.appendChild(a);
    }
    const g = sc && st.geo && st.scene === sid ? sc.geographies[st.geo] : null;
    if (g && g.sunset_rows.length) {
      const opt = rp && !NAV.override ? rp.options.find(o => o.geo === st.geo) : null;
      const rows = (opt && opt.rows.length) ? opt.rows : g.sunset_rows;
      box.appendChild(el('span', 'srp-label', 'Sky'));
      box.appendChild(mkSel('skysel', 'Original sunset/sky palette row shown at this record (authoring preview, not a gameplay timer)',
        rows.map(x => [x, 'Row ' + x]), st.row, v => { P().setRow(v).then(renderAreaBar); renderAreaBar(); }));
    }
    if (g && g.states.length > 1) {
      box.appendChild(el('span', 'srp-label', 'Animation'));
      box.appendChild(mkSel('animsel', 'Original palette animation phase (authoring preview)', g.states.map(x => [x, stateLabel(x)]), st.state,
        v => { P().setState(v).then(renderAreaBar); renderAreaBar(); }));
    }
    const chip = el('span', 'palstat');
    chip.id = 'palstat';
    if (ready()) { chip.classList.add('ok'); chip.textContent = '✓ resolved'; }
    else if (st.err) { chip.classList.add('bad'); chip.textContent = 'not resolved'; chip.title = st.err; }
    else { chip.classList.add('wait'); chip.textContent = Date.now() - NAV.t0 > 10000 ? 'still resolving…' : 'resolving…'; }
    box.appendChild(chip);
    if (st.err || (!ready() && Date.now() - NAV.t0 > 10000)) { const rb = el('button', 'mini', 'Retry'); rb.onclick = () => { S().err = null; applyRecord(); }; box.appendChild(rb); }
    if (sc && NAV.pos && NAV.pos.supported) {     // deliberate transition investigation only
      const adv = el('span', 'tech posadv');
      adv.appendChild(el('span', 'srp-label', 'Manual configuration'));
      adv.appendChild(mkSel('mansel', 'Override the automatic configuration (transition investigation)',
        [['', 'Automatic (recommended)']].concat((NAV.pos.order || Object.keys(sc.geographies)).map(x => [x, areaLabel(x)])), NAV.override || '',
        v => { NAV.override = v || null; applyRecord(); }));
      box.appendChild(adv);
    }
    box.appendChild(el('span', 'srp-current tech', sid + ' · ' + (st.geo || '—') + (st.row != null ? ' · row ' + st.row : '') + ' · ' + st.state));
  }
  function legacyPaletteBar(box, sr, r) {
    box.appendChild(el('span', 'srp-label', 'Palette'));
    const has = typeof POL !== 'undefined' && POL && ((POL.context_policies || {})[SCOPE] || SCOPE === 'context:gameplay.r01.p01');
    const ctx = typeof ctxName === 'function' ? ctxName(SCOPE) : SCOPE;
    const t = el('span', 'srp-current palauto', has ? ctx + ' — one palette for every record of ' + sr.key
      : 'No palette is authored for ' + sr.key + ' in this profile (previews show source colors only)');
    t.id = 'palauto'; if (!has) t.classList.add('palnote');
    box.appendChild(t);
    const envs = (sr.environments || []).filter(e => e.family === 'PLANEA');
    if (envs.length > 1) {          // authoring contexts (e.g. R1-S1 caves) stay available, outside normal browsing
      const adv = el('span', 'tech posadv'); adv.appendChild(el('span', 'srp-label', 'Authoring context'));
      envs.forEach(e => { const b = el('button', 'mini' + (e.scene_key === ACTIVE_SCENE ? ' on' : ''), niceEnv(e));
        b.title = 'Load the ' + niceEnv(e) + ' Plane-A context (records ' + e.records.join('–') + ')';
        b.onclick = () => window.loadSubroundScene(e.scene_key, e.records); adv.appendChild(b); });
      box.appendChild(adv);
    }
  }

  function renderScope(b) {
    const st = S();
    b.innerHTML = 'Viewing <b>' + escH(stageKey()) + ' · record ' + escH(NAV.record) + ' · ' + escH(areaLabel(st.geo)) + '</b>' + (NAV.override ? ' (manual configuration)' : '') + ' · Test 3.0 palette' +
      (st.row != null ? ' · sky row ' + escH(st.row) : '') + (st.state && st.state !== 'initializer' ? ' · ' + escH(stateLabel(st.state)) : '') +
      ' <span class="cid tech">' + escH(sceneId() + ' · ' + st.geo) + '</span>';
    b.title = 'Browsing position. Color edits apply to the palette configuration shown; sprite family edits use the scope chosen in the family panel.';
  }

  // ------------------------------------------------------------------ palette panel (same location, every tab)
  function usedSlots() {
    const out = new Map();
    if (!ready()) return out;
    if (TAB === 'objects' && PU && FRAMES._last && FRAMES._last.key === PU) {
      FRAMES._last.fd.pieces.forEach(pc => { const b = POL.progressive.bindings[pc.binding] || pc;
        Object.entries(b.index_map).forEach(([pen, ix]) => { if (+ix) out.set(b.line + '/' + ix, (PSRC && +pen === PSRC.pen && pc.source_bank === PSRC.bank)); }); });
    } else if (TAB === 'layera' && LAUSAGE) {
      const b = tileBinding(LAUSAGE.tile_code, LAUSAGE.palette_bank);
      if (b) Object.entries(b.index_map).forEach(([pen, ix]) => { if (+ix) out.set(b.line + '/' + ix, TSRC === +pen); });
    }
    return out;
  }
  function renderProgTarget() {
    const G = $('#genlines'); if (!G) return; G.innerHTML = '';
    const st = S();
    const head = el('div', 'palhead');
    head.appendChild(el('b', null, 'Test 3.0 palette'));
    head.appendChild(el('span', 'dim', ' · ' + stageKey() + ' · record ' + NAV.record + ' · ' + areaLabel(st.geo)));
    G.appendChild(head);
    if (!ready()) {
      // PROMT-ID-0317: actionable failure / stale re-request instead of an indefinite "Resolving" message.
      if (!st.err) P().ensureFresh();
      const w = el('div', 'dim palwait');
      if (st.err) { w.textContent = 'The palette for record ' + NAV.record + ' could not be resolved: ' + st.err + ' '; w.classList.add('bad'); }
      else w.textContent = (Date.now() - NAV.t0 > 10000 ? 'Still resolving' : 'Resolving') + ' the palette for record ' + NAV.record + (st.geo ? ' (' + baseLabel(st.geo) + ')' : '') + '… ';
      if (st.err || Date.now() - NAV.t0 > 10000) { const rb = el('button', 'mini', 'Retry'); rb.onclick = () => { S().err = null; applyRecord(); }; w.appendChild(rb); }
      G.appendChild(w);
      for (let line = 0; line < 4; line++) { const row = el('div', 'line'); row.appendChild(el('span', 'lbl', 'Line ' + line));
        for (let i = 0; i < 16; i++) row.appendChild(el('div', 'sw tp pending')); G.appendChild(row); }
      return;
    }
    const sc = st.summary.scenes[st.scene];
    const used = usedSlots();
    for (let line = 0; line < 4; line++) {
      const row = el('div', 'line'); row.dataset.line = line;
      const linked = sc.inherit_lines[String(line)];
      const lb = el('span', 'lbl', 'Line ' + line + (linked ? ' ⛓' : ''));
      lb.title = 'Line ' + line + (line === sc.policy.player_line ? ' — Rastan and his equipment' : '') +
        (linked ? ' — linked to ' + linked[linked.length - 1].replace('context:gameplay.', '') + ' (color edits apply to every linked stage)' : '') +
        (sc.policy.auto_protected_lines.includes(line) ? ' · protected from automatic changes' : '');
      row.appendChild(lb);
      for (let i = 0; i < 16; i++) {
        const slot = line + '/' + i, sd = st.res.slots[slot];
        const s = swBox(i === 0 ? null : sd.rgb8, i === 0 ? 'tp' : '');
        s.dataset.slot = slot;
        s.appendChild(el('span', 'idx', String(i)));
        if (sd.owner && sd.owner !== 'static') { s.classList.add('animidx'); s.appendChild(el('span', 'anim', '⚡')); }
        if (used.has(slot)) { s.classList.add('objassigned'); if (used.get(slot)) s.classList.add('srcmatch'); }
        if (st.slot === slot) s.classList.add('picked');
        s.title = 'Line ' + line + ' entry ' + i + ' · ' + sd.word + (sd.owner && sd.owner !== 'static' ? ' · changes during play (' + sd.owner + ')' : '') +
          (sd.shared ? ' · shared color' : '') + (sd.consumers.length ? ' · used by ' + sd.consumers.length + ' tile/sprite mapping(s) in this area' : '');
        s.onclick = () => onSwatch(line, i);
        row.appendChild(s);
      }
      G.appendChild(row);
    }
    G.appendChild(el('div', 'dim pallegend', '⛓ linked to Round 1 · ⚡ changes during play · outlined = used by the selection'));
  }
  function onSwatch(line, i) {
    if (TAB === 'objects' && PU && PSRC) return quickMapFamily(line, i);   // PROMT-ID-0313: whole family at the chosen scope
    if (TAB === 'layera' && LAUSAGE && TSRC != null) return quickMapTile(line, i);
    P().selectSlot(line + '/' + i); renderProgTarget();
  }

  function validateProg() {
    const V = $('#valid'); if (!V) return; V.innerHTML = '';
    if (!ready()) { V.appendChild(el('div', 'dim', S().err ? 'Checks unavailable: the palette did not resolve' : 'Checks run once the palette for record ' + NAV.record + ' has resolved…')); return; }
    const res = S().res, notes = res.notes || [];
    notes.forEach(n => V.appendChild(el('div', 'vitem WARN', n)));
    const d = res.visible_duplicates || [];
    if (d.length) V.appendChild(el('div', 'vitem WARN tech', d.length + ' sets of palette entries show the same color (kept as separate entries)'));
    if (!notes.length) V.appendChild(el('div', 'vitem PASS', 'No palette conflicts at record ' + NAV.record + ' · ' + areaLabel(S().geo)));
  }

  // ------------------------------------------------------------------ sprite frames (geometry + colours)
  function frame(key) {
    const sid = sceneId(), k = POL.profile_id + '|' + sid + '|' + key;
    if (!FRAMES[k]) FRAMES[k] = fetch('/api/progressive/sprite?p=' + encodeURIComponent(POL.profile_id) + '&scene=' +
      encodeURIComponent(sid) + '&usage=' + encodeURIComponent(key)).then(r => r.json().then(d => { if (!r.ok) throw new Error(d.error || r.status); return d; }));
    return FRAMES[k];
  }
  // A frame fetched while its family was unmapped (or before Save) binds to the working copy's assignment once the
  // family is added: same audit piece order, so piece i -> assignment piece i.
  function bindWorking(fd, key) {
    if (!fd || !fd.unmapped || !sceneId()) return fd;
    const entry = ((POL.progressive.scenes[sceneId()] || {}).sprite_assignments || {})[key];
    if (!entry || entry.length !== fd.pieces.length) return fd;
    entry.forEach((p, i) => { const b = POL.progressive.bindings[p.binding]; Object.assign(fd.pieces[i], {binding: p.binding, line: b.line, index_map: b.index_map}); });
    fd.unmapped = false;
    return fd;
  }
  function paintInto(cv, fd, mode) {
    cv.width = Math.max(1, fd.w); cv.height = Math.max(1, fd.h);
    const ctx = cv.getContext('2d'), im = ctx.createImageData(cv.width, cv.height), D = im.data;
    const words = ready() ? S().res.words : null;
    const pcs = fd.pieces.map(pc => ({b: (POL.progressive.bindings || {})[pc.binding] || pc, apal: pc.arcade_palette}));
    for (let k = 0; k < fd.w * fd.h; k++) {
      const o = fd.owner[k]; let rgb = BG;
      if (o) {
        const pc = pcs[o - 1], pen = fd.pen[k];
        if (mode === 'arcade') rgb = pc.apal ? pc.apal[pen] : [255, 0, 255];
        else { const ix = pc.b.index_map[String(pen)]; rgb = (words && ix != null) ? cramToRGB(words[pc.b.line * 16 + (+ix)]) : NOTRES; }
      }
      D[k * 4] = rgb[0]; D[k * 4 + 1] = rgb[1]; D[k * 4 + 2] = rgb[2]; D[k * 4 + 3] = 255;
    }
    ctx.putImageData(im, 0, 0);
    cv.style.imageRendering = 'pixelated';
  }
  function thumb(key, max) {
    const th = el('div', 'thumb'); const cv = el('canvas'); th.appendChild(cv);
    frame(key).then(fd => { bindWorking(fd, key); const z = Math.max(1, Math.floor(Math.min(max / fd.w, max / fd.h)));
      cv.style.width = fd.w * z + 'px'; cv.style.height = fd.h * z + 'px'; paintInto(cv, fd, fd.unmapped ? 'arcade' : 'genesis'); if (!fd.unmapped) THUMBS.push({cv, fd}); })
      .catch(() => { th.classList.add('empty'); th.textContent = 'no preview'; });
    return th;
  }
  function repaintThumbs() { THUMBS = THUMBS.filter(t => t.cv.isConnected); THUMBS.forEach(t => paintInto(t.cv, t.fd, 'genesis')); }

  // ------------------------------------------------------------------ sprite families
  const NAMES = {'player.rastan': 'Rastan', 'weapon.sword': 'Sword', 'weapon.axe': 'Axe', 'weapon.hammer': 'Hammer',
    'weapon.fire_sword': 'Fire sword', 'enemy.field.family0': 'Lizardman (field enemy family 0)', 'enemy.field.family1': 'Chimera (field enemy family 1)',
    'enemy.small_bat': 'Small bat', 'enemy.large_bat': 'Large bat', 'scripted.bat_leader': 'Bat leader',
    'scripted.type13': 'Scripted object — type 13', 'reward.kind11': 'Gameplay Reward Kind 11', 'effect.ordinary_death': 'Death effect',
    'effect.bat_death': 'Bat death effect', 'effect.player_hit_aux': 'Player hit effect', 'effect.player_fire_shots': 'Fire-sword shots',
    'effect.field_attack_contact': 'Attack contact effect', 'effect.family1.attack_child': 'Chimera projectile'};   // names: evaluate_r3s1_inherited_sprite_palettes.ACTORS
  const CATS = [['player', 'Player'], ['weapon', 'Weapons'], ['enemy', 'Enemies'], ['scripted', 'Scripted objects'], ['hazard', 'Hazards'], ['reward', 'Items'], ['effect', 'Effects']];
  const SNAMES = {};     // PROMT-ID-0315: names of inventory families (atlas table + Cody 0314), filled from the server
  const famLabel = use => NAMES[use] || SNAMES[use] || use.split('.').slice(1).join(' ').replace(/_/g, ' ').replace(/^./, c => c.toUpperCase());
  // PROMT-ID-0321: Tighe visual alias of an individual identity (e.g. reward.kind01 "Blue Crystal"), same source
  // as the legacy sprite list (joined model human_alias, else the usage's appearance_authority alias).
  const aliasOf = use => { const u = (typeof O !== 'undefined' && O && O.usages || []).find(x => x.child_id === 'object:item.' + use ||
      (x.appearance_authority && x.appearance_authority.stable_id === use));
    if (!u) return null; const ab = u.appearance_authority; return (ab && ab.human_alias && ab.human_alias.alias) || u.human_alias || null; };
  const keyParts = k => { const p = k.split(':'); return {kind: p[0], use: p[1], n: +p[2], variant: p[3]}; };
  const frameLabel = k => { const p = keyParts(k); return (p.kind === 'mid48' ? 'After record 48 · ' : '') + 'Frame ' + (p.n + 1) + (p.variant === 'opposite' ? ' (opposite facing)' : ''); };
  function families() {
    const sc = POL.progressive.scenes[sceneId()], fam = new Map();
    Object.keys(sc.sprite_assignments || {}).forEach(k => { const u = keyParts(k).use; if (!fam.has(u)) fam.set(u, []); fam.get(u).push(k); });
    fam.forEach(ks => ks.sort((a, b) => { const x = keyParts(a), y = keyParts(b);
      return (x.kind === y.kind ? 0 : x.kind === 'entry' ? -1 : 1) || x.n - y.n || (x.variant === y.variant ? 0 : x.variant === 'decoded' ? -1 : 1); }));
    return fam;
  }
  function famInfo(keys) {
    const sc = POL.progressive.scenes[sceneId()], lines = new Set(); let prov = 0;
    keys.forEach(k => (sc.sprite_assignments[k] || []).forEach(p => { const b = POL.progressive.bindings[p.binding];
      if (b) { lines.add(b.line); if (b.status === 'provisional' || b.status === 'unknown') prov++; } }));
    return {lines: [...lines].sort(), prov};
  }

  // ------------------------------------------------------------------ PROMT-ID-0315 unmapped families
  // Confirmed families of the scene's source-decoded inventory (Cody 0314) with no Test 3.0 assignment yet.  They
  // use the same rows, thumbnails, frame browser, previews and family panel; mapping status is the only difference.
  let UNM = null;          // {pol, scene, list, byUse}
  let DRAFT = {};          // use -> {bank: {from, line, map}}  (local until "Add to Test 3.0")
  function loadUnmapped() {
    const sid = sceneId(); if (!sid) return null;
    if (UNM && UNM.pol === POL && UNM.scene === sid) return UNM;
    UNM = {pol: POL, scene: sid, list: null, byUse: {}};
    const mine = UNM;
    famCall('/api/sprite_family/unmapped', {}).then(d => { if (UNM !== mine) return;
      mine.list = d.families; d.families.forEach(f => { mine.byUse[f.use] = f; SNAMES[f.use] = f.name; });
      if (TAB === 'objects' && active()) { const L = $('#list'), y = L.scrollTop; renderList(); L.scrollTop = y; } })
      .catch(e => { mine.err = e.message; });
    return UNM;
  }
  const isUnmapped = use => !!use && !families().has(use);     // mapping status comes from the working copy
  function unmappedSection(L) {
    const U0 = loadUnmapped(); if (!U0 || !U0.list) { if (U0 && !U0.list && !U0.err) L.appendChild(el('div', 'dim listhint', 'Loading the unmapped inventory…')); return; }
    if (!U0.list.length) return;
    L.appendChild(el('div', 'grouphdr', 'In ' + stageKey() + ' — not mapped in Test 3.0 yet (' + U0.list.length + ')'));
    L.appendChild(el('div', 'dim listhint', 'Confirmed in the source-decoded ' + stageKey() + ' inventory. Pick one, choose a starting mapping and add the whole family.'));
    CATS.forEach(([cat, title]) => {
      const fams = U0.list.filter(f => f.category === cat); if (!fams.length) return;
      L.appendChild(el('div', 'subhdr', title));
      fams.forEach(f => {
        const selFam = PU && keyParts(PU).use === f.use;
        const r = el('div', 'row sprow unmapped' + (selFam ? ' sel' : '')); r.dataset.use = f.use; r.dataset.unmapped = '1';
        r.appendChild(thumb(selFam ? PU : f.first_key, 62));
        const nb = el('div', 'sname'); nb.appendChild(el('span', 'nm', f.name));
        nb.appendChild(el('span', 'sub', (aliasOf(f.use) ? '“' + aliasOf(f.use) + '” · ' : '') + f.frames + (f.frames === 1 ? ' frame' : ' frames') + (f.facings > f.frames ? ' · both facings' : '') +
          ' · arcade bank ' + f.banks.map(hex2).join('/') + ' · not mapped'));
        nb.appendChild(el('span', 'dim tech', f.use));
        r.appendChild(nb);
        r.onclick = () => selectSprite(selFam ? PU : f.first_key);
        L.appendChild(r);
        if (selFam && f.keys.length > 1) L.appendChild(variantBrowser(f.keys));
      });
    });
  }
  // Synthetic family model for an unmapped family: the same panel renders it; edits go to DRAFT.
  function draftModel(start, use) {
    const d = DRAFT[use] || (DRAFT[use] = {});
    return {unmapped: true, start, use, subround: stageKey(), facings: start.facings, banks: start.banks.map(bo => {
      const ch = d[bo.bank];
      return {bank: bo.bank, line: ch ? ch.line : null, pieces: bo.pieces, codes: [], provisional: 0, exception_codes: [], has_override: false,
        line_source: 'subround_only', game: {consumed: false, reason: 'not mapped in Test 3.0 yet', shares_with: []}, scopes: start.scopes,
        options: bo.options, black_pens: bo.black_pens, shares_pieces_with: bo.shares_pieces_with,
        pens: bo.pens.map((pen, k) => ({pen, index: ch ? ch.map[pen] : null, rgb: bo.arcade[k], source: ch ? 'draft' : 'unmapped', exceptions: [],
          black: bo.black_pens.includes(pen)}))};
    })};
  }
  function applyDraft(fd) {      // preview the draft mapping on the frame's pieces (client-side only)
    if (!fd || !fd.unmapped) return;
    const d = DRAFT[keyParts(PU).use] || {};
    fd.pieces.forEach(pc => { const ch = d[pc.source_bank]; pc.line = ch ? ch.line : null;
      pc.index_map = ch ? Object.fromEntries(Object.entries(ch.map).map(([k, v]) => [String(k), v])) : {}; });
  }
  function chooseStart(bank, oid) {
    const b = FAM.model.banks.find(x => x.bank === bank), opt = b.options.find(o => o.id === oid);
    const d = DRAFT[FAM.use] || (DRAFT[FAM.use] = {});
    if (!opt || !opt.map) delete d[bank];
    else d[bank] = {from: oid, line: opt.line, map: Object.fromEntries(Object.entries(opt.map).map(([k, v]) => [+k, v]))};
    FAM.model = draftModel(FAM.model.start, FAM.use);
    afterDraft();
  }
  function afterDraft() {
    if (FRAMES._last) applyDraft(FRAMES._last.fd);
    renderProgPreviews(); renderProgSources(); renderProgMapTable(); renderProgTarget();
  }
  function draftMap(pen, ix) {
    const d = DRAFT[FAM.use], b = famBank(); const ch = d && d[b.bank]; if (!ch) { $('#status').textContent = 'Choose a starting mapping for arcade bank ' + hex2(b.bank) + ' first'; return; }
    const other = Object.keys(ch.map).find(p => +p !== pen && ch.map[p] === ix);
    if (other != null) { if (!confirm('Entry ' + ix + ' is already used by pen ' + other + '.\nSwap them (pen ' + other + ' → entry ' + ch.map[pen] + ')?')) return; ch.map[other] = ch.map[pen]; }
    ch.map[pen] = ix;
    FAM.model = draftModel(FAM.model.start, FAM.use);
    $('#status').textContent = 'Draft: pen ' + pen + ' → Line ' + ch.line + ' entry ' + ix + (other != null ? ' (swapped with pen ' + other + ')' : '') + ' — not added yet';
    afterDraft();
  }
  async function addFamily() {
    if (readOnly()) return;
    const use = FAM.use, d = DRAFT[use] || {}, banks = {};
    FAM.model.banks.forEach(b => { if (d[b.bank]) banks[b.bank] = {from: d[b.bank].from, line: d[b.bank].line, map: d[b.bank].map}; });
    $('#status').textContent = 'Adding ' + famLabel(use) + ' to Test 3.0…';
    let r; try { r = await famCall('/api/sprite_family/add', {use, banks}); }
    catch (err) { $('#status').textContent = 'Add rejected: ' + err.message; alert('Add rejected:\n' + err.message); return; }
    pushUndo();
    const keep = POL._v2; POL = r.profile; POL._v2 = keep; DIRTY = true;
    delete DRAFT[use];
    FAM = {use, pol: POL, model: r.model, bank: r.model.banks[0].bank}; FSCOPE = 'subround';
    const s = r.summary;
    FLAST = {label: 'Added ' + famLabel(use) + ' to Test 3.0', scope: 'subround', pieces_changed: s.pieces, frames_affected: s.facings,
      other_families: s.follows_existing_pieces_of, game_key_changed: null, new_unique_payloads: s.new_unique_payloads, reused_payloads: s.reused_payloads};
    Object.keys(FRAMES).forEach(k => { if (k !== '_last') delete FRAMES[k]; });
    afterChange(true);
    $('#status').textContent = 'Added ' + famLabel(use) + ': ' + s.facings + ' frames, ' + s.pieces + ' pieces' + (s.provisional ? ' (' + s.provisional + ' provisional — review, then Approve)' : '') + ' — Save to keep it';
    P().refresh();
    const L = $('#list'), y = L.scrollTop; renderList(); L.scrollTop = y;
    renderProgSprite();
  }

  function spriteList(L) {
    if (!active()) return false;
    THUMBS = THUMBS.filter(t => t.cv.isConnected);
    const research = !!window._research;
    const tb = el('div', 'groupbar');
    const mk = (lbl, on, fn, tip) => { const b = el('button', 'mini' + (on ? ' on' : ''), lbl); b.onclick = fn; b.title = tip; tb.appendChild(b); };
    mk('This stage', !research, () => { window._research = false; renderList(); }, 'Sprites of the selected stage');
    mk('All sprites', research, () => { window._research = true; renderList(); }, 'The complete sprite inventory, including other stages and unmapped sprites');
    L.appendChild(tb);
    const fam = families();
    L.appendChild(el('div', 'grouphdr', 'In ' + stageKey() + ' — mapped in Test 3.0'));
    const hint = el('div', 'dim listhint', 'These are the sprites Build 0607 draws natively from Test 3.0. Pick one to compare and edit.');
    L.appendChild(hint);
    CATS.forEach(([cat, title]) => {
      const uses = [...fam.keys()].filter(u => u.split('.')[0] === cat);
      if (!uses.length) return;
      L.appendChild(el('div', 'subhdr', title));
      uses.forEach(use => {
        const keys = fam.get(use), selFam = PU && keyParts(PU).use === use;
        const r = el('div', 'row sprow' + (selFam ? ' sel' : '')); r.dataset.use = use;
        r.appendChild(thumb(selFam ? PU : keys[0], 62));
        const nb = el('div', 'sname'); nb.appendChild(el('span', 'nm', famLabel(use)));
        const fi = famInfo(keys);
        nb.appendChild(el('span', 'sub', (aliasOf(use) ? '“' + aliasOf(use) + '” · ' : '') + keys.length + (keys.length === 1 ? ' frame' : ' frames') + ' · Line ' + fi.lines.join('/') +
          (fi.prov ? ' · ' + fi.prov + ' provisional piece mapping(s)' : '')));
        nb.appendChild(el('span', 'dim tech', use));
        r.appendChild(nb);
        r.onclick = () => selectSprite(selFam ? PU : keys[0]);
        L.appendChild(r);
        if (selFam && keys.length > 1) L.appendChild(variantBrowser(keys));
        if (fi.prov) r.querySelector('.sub').classList.add('provnote');
      });
    });
    unmappedSection(L);
    inventorySection(L, research);
    return true;
  }
  function variantBrowser(keys) {
    const wrap = el('div', 'framebrowser');
    const idx = Math.max(0, keys.indexOf(PU));
    const nav = el('div', 'fbnav');
    const prev = el('button', 'mini', '◀ Prev'); prev.disabled = idx <= 0; prev.onclick = e => { e.stopPropagation(); selectSprite(keys[idx - 1]); };
    const next = el('button', 'mini', 'Next ▶'); next.disabled = idx >= keys.length - 1; next.onclick = e => { e.stopPropagation(); selectSprite(keys[idx + 1]); };
    const sel = el('select', 'fbsel'); keys.forEach((k, i) => { const o = el('option', null, frameLabel(k)); o.value = i; if (i === idx) o.selected = true; sel.appendChild(o); });
    sel.onchange = () => selectSprite(keys[+sel.value]);
    nav.appendChild(prev); nav.appendChild(el('span', 'fbpos', (idx + 1) + ' / ' + keys.length)); nav.appendChild(next); nav.appendChild(sel);
    wrap.appendChild(nav);
    const strip = el('div', 'varstrip');
    const lo = Math.max(0, Math.min(idx - 8, keys.length - 18)), hi = Math.min(keys.length, lo + 18);
    keys.slice(lo, hi).forEach(k => { const t = thumb(k, 40); t.classList.add('vthumb'); if (k === PU) t.classList.add('on');
      t.title = frameLabel(k); t.onclick = e => { e.stopPropagation(); selectSprite(k); }; strip.appendChild(t); });
    wrap.appendChild(strip);
    return wrap;
  }
  function selectSprite(key) {
    PU = key; PSRC = null; LU = null; U = null;
    if (S().slot) { S().slot = null; $('#props').innerHTML = ''; }
    const L = $('#list'), y = L.scrollTop; renderList(); L.scrollTop = y;
    renderProgSprite();
  }

  // Inventory section: other sprites of this stage (confirmed / possible / unconfirmed) and, in "All sprites",
  // the complete inventory.  Previews only: they are not part of the Test 3.0 configuration yet.
  function inventorySection(L, research) {
    // PROMT-ID-0355: the same reconciled per-stage appearance the legacy list uses (u.appearance_by_sr), research /
    // Layer-A rows excluded, and identities Test 3.0 already lists as progressive families are not repeated here.
    const SR = stageKey();
    const statusOf = u => { const a = (u.appearance_by_sr || {})[SR]; if (!a) return null;
      return a.provisional ? 'UNRESOLVED' : a.status; };
    const progUses = new Set([...families().keys()]); { const U0 = loadUnmapped(); ((U0 && U0.list) || []).forEach(f => progUses.add(f.use)); }
    const dup = u => { const b = u.appearance_authority; return !!(b && progUses.has(b.stable_id)); };
    const famName = u => { if (u.env0345 && u.env0345.name && !u.env0345.existing_entry) return u.env0345.name; const a = u.appearance_authority; return (a && a.canonical_name) ? a.canonical_name : u.display_name.split(' (')[0]; };
    const groups = research ? [['all', 'Complete sprite inventory (all stages)', () => true]] : [
      ['PROVEN_APPEARS', 'Also confirmed in ' + SR + ' — not in Test 3.0 yet', s => s === 'PROVEN_APPEARS'],
      ['CONDITIONAL_PROVEN', 'Possibly in ' + SR + ' — appears only under some conditions', s => s === 'CONDITIONAL_PROVEN'],
      ['UNRESOLVED', 'Unconfirmed for ' + SR + ' — appearance not yet proven either way', s => s && s !== 'PROVEN_APPEARS' && s !== 'CONDITIONAL_PROVEN' && s !== 'PROVEN_ABSENT']];
    groups.forEach(([gid, title, test]) => {
      // PROMT-ID-0343: census-qualified R1-S2 actors carry an R1-S2-specific status: listed for R1-S2 only
      const pool = O.usages.filter(u => u.view !== 'research' && u.view !== 'layer' && (research ? true : (!dup(u) && test(statusOf(u)))));
      if (!pool.length) return;
      const fams = new Map(); pool.forEach(u => { const k = famName(u); if (!fams.has(k)) fams.set(k, new Map()); const m = fams.get(k);
        if (!m.has(u.object_id)) m.set(u.object_id, []); m.get(u.object_id).push(u); });
      L.appendChild(el('div', 'grouphdr', title + ' (' + fams.size + ')'));
      fams.forEach((objs, name) => {
        const vars = [...objs.values()];
        const pick = vars.find(r => LU && r.some(x => x.usage_id === LU.usage_id)) || vars.find(r => r[0].subround === SR) || vars[0];
        const u0 = pick.find(x => x.frame_category === 'fullbody') || pick[0];
        const r = el('div', 'row sprow inv' + (LU && pick.some(x => x.usage_id === LU.usage_id) ? ' sel' : ''));
        r.appendChild(spriteThumb(u0, name));
        const nb = el('div', 'sname'); const nm = el('span', 'nm', name); if (u0.subround) nm.appendChild(el('span', 'dim', ' · ' + u0.subround)); nb.appendChild(nm);
        const sub = []; if (pick.length > 1) sub.push(pick.length + ' frames'); if (vars.length > 1) sub.push(vars.length + ' variants');
        sub.push(research ? (u0.subround === SR ? 'this stage' : 'preview only') : 'preview only');
        nb.appendChild(el('span', 'sub', sub.join(' · ')));
        if (vars.length > 1) { const vs = el('select', 'varsel'); vars.forEach((v, i) => { const o = el('option', null, ((v[0].env0343 || v[0].env0345) && v[0].variant_label ? v[0].variant_label : (v[0].subround || v[0].scene_key || 'variant ' + (i + 1))) + (v[0].subround === SR ? ' (this stage)' : ''));
            o.value = i; if (v === pick) o.selected = true; vs.appendChild(o); });
          vs.onclick = e => e.stopPropagation(); vs.onchange = e => { e.stopPropagation(); const v = vars[+vs.value]; selectInventory(v.find(x => x.frame_category === 'fullbody') || v[0]); };
          nb.appendChild(vs); }
        r.appendChild(nb);
        r.onclick = () => selectInventory(u0);
        L.appendChild(r);
      });
    });
  }
  function selectInventory(u) {
    LU = u; PU = null; PSRC = null; U = null;
    const L = $('#list'), y = L.scrollTop; renderList(); L.scrollTop = y;
    renderInventoryPreview();
  }
  function renderInventoryPreview() {
    ensureCenter(); const u = LU; if (!u) return;
    $('#srchdr').textContent = (u.appearance_authority && u.appearance_authority.canonical_name) || u.display_name;
    const P0 = $('#previews'); P0.innerHTML = '';
    const nb = el('div', 'note'); nb.textContent = 'Not part of the Test 3.0 configuration for ' + stageKey() +
      ', so it has no Genesis mapping in this stage yet. Arcade artwork is shown for reference; adding new sprites to Test 3.0 is not connected yet.';
    P0.appendChild(nb);
    // PROMT-ID-0346: census environmental actors are authored through their own mapping key in All sprites
    if (u.env0345 || u.env0343) {
      const e = u.env0345 || u.env0343, ab = u.appearance_authority || {};
      const en = el('div', 'note envapp');
      en.textContent = (ab.appearance_label || e.appearance_label || '') + ' · ' + (u.frame_label || '') +
        '. Step its frames and map each palette component from All sprites in any other stage (game-wide mapping). ' +
        (u.native_producer || '');
      P0.appendChild(en);
    }
    const pv = el('div', 'pv'); pv.appendChild(el('div', 'pvh', 'Arcade'));
    const im = new Image(); im.className = 'pimg';
    im.onload = () => { const AVW = Math.max(160, ($('#previews').clientWidth || 600) - 40), AVH = Math.max(160, Math.floor(window.innerHeight * 0.5));
      const z = Math.max(1, Math.floor(Math.min(AVW / im.naturalWidth, AVH / im.naturalHeight, 8))); im.style.width = im.naturalWidth * z + 'px'; im.style.height = im.naturalHeight * z + 'px'; };
    im.src = '/api/render?usage=' + encodeURIComponent(u.usage_id); pv.appendChild(im); P0.appendChild(pv);
    const SC = $('#srccolors'); SC.innerHTML = '';
    (u.used_colors || []).forEach(c => { const cell = el('div', 'ccell'); cell.appendChild(swBox(c.arcade_rgb8)); cell.appendChild(el('span', null, 'pen ' + c.src_index)); SC.appendChild(cell); });
    $('#maptable').innerHTML = '';
    $('#maptable').appendChild(el('div', 'dim', 'No Test 3.0 mapping exists for this sprite in ' + stageKey() + '.'));
  }

  // ------------------------------------------------------------------ selected Test 3.0 sprite
  let ZREQ = 0;
  async function renderProgSprite() {
    ensureCenter(); const key = PU; if (!key) return;
    const p = keyParts(key);
    $('#srchdr').textContent = famLabel(p.use) + (aliasOf(p.use) ? ' “' + aliasOf(p.use) + '”' : '') + ' — ' + frameLabel(key);
    const tok = ++ZREQ;
    let fd; try { fd = await frame(key); } catch (e) { $('#previews').textContent = 'Preview unavailable: ' + e.message; return; }
    if (tok !== ZREQ || PU !== key) return;
    bindWorking(fd, key);
    FRAMES._last = {key, fd};
    renderProgPreviews(); renderProgSources(); renderProgMapTable(); renderProgTarget();
  }
  function renderProgPreviews() {
    const P0 = $('#previews'); if (!P0 || !PU || !FRAMES._last || FRAMES._last.key !== PU) return;
    const fd = bindWorking(FRAMES._last.fd, PU); P0.innerHTML = ''; applyDraft(fd);
    const zb = el('div', 'zoombar'); zb.appendChild(el('span', 'dim', 'Zoom'));
    [['Fit', 'fit'], ['1×', 1], ['2×', 2], ['4×', 4], ['8×', 8]].forEach(([lbl, z]) => { const b = el('button', 'mini' + (z === ZOOM ? ' on' : ''), lbl); b.onclick = () => setZoom(z); zb.appendChild(b); });
    const zl = el('span', 'dim', ''); zb.appendChild(zl); P0.appendChild(zb);
    const AVW = Math.max(120, Math.floor(((P0.clientWidth || $('#center').clientWidth || 600) - 40) / 2)), AVH = Math.max(160, Math.floor(window.innerHeight * 0.5));
    const Z = ZOOM === 'fit' ? Math.max(1, Math.floor(Math.min(AVW / fd.w, AVH / fd.h))) : ZOOM;
    zl.textContent = '  ' + (ZOOM === 'fit' ? 'Fit (' + Z + '×)' : Z + '×') + ' · ' + fd.w + '×' + fd.h + ' px · ' + fd.pieces.length + ' pieces';
    const st = S();
    [['arcade', 'Arcade', 'Round ' + fd.round + ' arcade palette'], ['genesis', 'Genesis', fd.unmapped ? ('not in Test 3.0 yet — ' + ((DRAFT[keyParts(PU).use] && Object.keys(DRAFT[keyParts(PU).use]).length) ? 'draft starting mapping preview' : 'choose a starting mapping below')) : ('Test 3.0 · ' + areaLabel(st.geo) + ' — click a pixel to select its color')]].forEach(([mode, t, sub]) => {
      const pv = el('div', 'pv'); const h = el('div', 'pvh', t + ' '); h.appendChild(el('span', 'dim', '— ' + sub)); pv.appendChild(h);
      const cv = el('canvas', 'pimg pickable'); cv.dataset.mode = mode; paintInto(cv, fd, mode);
      cv.style.width = fd.w * Z + 'px'; cv.style.height = fd.h * Z + 'px';
      cv.onclick = e => pickSpritePixel(e, cv, fd);
      pv.appendChild(cv); P0.appendChild(pv);
    });
    if (!ready()) P0.appendChild(el('div', 'dim', 'Genesis colors appear when the Test 3.0 palette has resolved.'));
  }
  function pickSpritePixel(e, cv, fd) {
    const rc = cv.getBoundingClientRect();
    const x = Math.floor((e.clientX - rc.left) / rc.width * fd.w), y = Math.floor((e.clientY - rc.top) / rc.height * fd.h);
    if (x < 0 || y < 0 || x >= fd.w || y >= fd.h) return;
    const o = fd.owner[y * fd.w + x];
    if (!o) { $('#status').textContent = 'Transparent pixel — no palette entry'; return; }
    const pc = fd.pieces[o - 1], pen = fd.pen[y * fd.w + x];
    selectSource(pc.source_bank, pen);
  }
  function selectSource(bank, pen) {
    PSRC = {bank, pen};
    const fd = FRAMES._last.fd, pc = fd.pieces.find(x => x.source_bank === bank && (((POL.progressive.bindings[x.binding] || x).index_map[String(pen)]) != null));
    if (pc) { const b = POL.progressive.bindings[pc.binding] || pc, ix = b.index_map[String(pen)];
      if (ready()) P().selectSlot(b.line + '/' + ix);
      $('#status').textContent = 'Arcade color (bank 0x' + bank.toString(16).toUpperCase() + ', pen ' + pen + ') → Line ' + b.line + ', entry ' + ix +
        ' · click another Line ' + b.line + ' entry to remap it for the whole family (' + ((famBank() && (famBank().scopes.find(x => x.id === FSCOPE) || {}).label) || 'chosen scope') + ')'; }
    if (FAM && FAM.model && FAM.use === keyParts(PU).use && FAM.model.banks.some(x => x.bank === bank)) FAM.bank = bank;
    renderProgTarget(); renderProgSources(); renderProgMapTable();
  }
  function frameSources(fd) {          // distinct (bank, pen) colours actually painted in this facing
    const m = new Map();
    for (let k = 0; k < fd.owner.length; k++) { const o = fd.owner[k]; if (!o) continue; const pc = fd.pieces[o - 1], key = pc.source_bank + ':' + fd.pen[k];
      if (!m.has(key)) m.set(key, {bank: pc.source_bank, pen: fd.pen[k], n: 0, rgb: pc.arcade_palette ? pc.arcade_palette[fd.pen[k]] : null, targets: new Set()});
      const e = m.get(key); e.n++; const b = POL.progressive.bindings[pc.binding] || pc; const ix = b.index_map[String(fd.pen[k])]; e.targets.add(ix == null ? 'unmapped' : 'L' + b.line + ':' + ix); }
    return [...m.values()].sort((a, b) => a.bank - b.bank || a.pen - b.pen);
  }
  function renderProgSources() {
    const SC = $('#srccolors'); if (!SC || !PU || !FRAMES._last) return; SC.innerHTML = '';
    frameSources(FRAMES._last.fd).forEach(c => {
      const cell = el('div', 'ccell'); const sw = swBox(c.rgb); if (PSRC && PSRC.bank === c.bank && PSRC.pen === c.pen) sw.classList.add('picked');
      sw.title = 'Arcade bank 0x' + c.bank.toString(16).toUpperCase() + ' pen ' + c.pen + ' · ' + c.n + ' pixels';
      sw.onclick = () => selectSource(c.bank, c.pen);
      cell.appendChild(sw); cell.appendChild(el('span', null, 'pen ' + c.pen));
      cell.appendChild(el('span', 'tag', '→ ' + [...c.targets].join(', ')));
      SC.appendChild(cell);
    });
  }
  // ------------------------------------------------------------------ PROMT-ID-0313 family authoring
  // One decision covers the whole family (every frame, facing and piece drawn from one arcade bank) at the
  // chosen scope; sprite_family_authoring.py resolves it offline into the existing production data.
  let FAM = null;            // {use, pol, model, bank, pending}
  let FSCOPE = null;         // authoring scope id: game | subround | component
  let FLAST = null;          // summary of the last family change (shown under the panel)
  const GAME_KEYS_DONE = new Set();   // game keys the planner already propagated (save skips them)
  window.FAMILY_GAME_KEYS = GAME_KEYS_DONE;
  const hex2 = n => '0x' + (+n).toString(16).toUpperCase().padStart(2, '0');
  const hex4 = n => '0x' + (+n).toString(16).toUpperCase().padStart(4, '0');
  const rgbHex = c => c ? '#' + c.map(v => v.toString(16).padStart(2, '0')).join('').toUpperCase() : '—';
  async function famCall(path, extra) {
    const body = Object.assign({profile_id: POL.profile_id, scene: sceneId()}, extra);
    if (DIRTY) body.working = POL;
    const r = await fetch(path, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
    const d = await r.json(); if (!r.ok) throw new Error(d.error || ('HTTP ' + r.status)); return d;
  }
  function famBank() { return FAM && FAM.model ? (FAM.model.banks.find(b => b.bank === FAM.bank) || FAM.model.banks[0]) : null; }
  function defaultScope(b) {
    if (b.game.consumed && !b.has_override) return 'game';
    return 'subround';
  }
  async function loadFamily(force) {
    const use = PU && keyParts(PU).use; if (!use) return null;
    if (isUnmapped(use)) {
      if (!force && FAM && FAM.use === use && FAM.pol === POL && FAM.model && FAM.model.unmapped) return FAM;
      if (FAM && FAM.use === use && FAM.pol === POL && FAM.pending) return FAM.pending;
      const keepBank = FAM && FAM.use === use ? FAM.bank : null;
      FAM = {use, pol: POL, model: null, bank: keepBank};
      FAM.pending = famCall('/api/sprite_family/start', {use}).then(st => {
        if (!FAM || FAM.use !== use) return FAM;
        FAM.model = draftModel(st, use); FAM.pending = null;
        if (FAM.bank == null || !st.banks.some(b => b.bank === FAM.bank)) FAM.bank = st.banks[0].bank;
        FSCOPE = 'subround'; return FAM;
      }).catch(e => { FAM.err = e.message; FAM.pending = null; return FAM; });
      return FAM.pending;
    }
    if (!force && FAM && FAM.use === use && FAM.pol === POL && FAM.model) return FAM;
    if (FAM && FAM.use === use && FAM.pol === POL && FAM.pending) return FAM.pending;
    const keepBank = FAM && FAM.use === use ? FAM.bank : null, keepScope = FAM && FAM.use === use ? FSCOPE : null;
    FAM = {use, pol: POL, model: null, bank: keepBank};
    FAM.pending = famCall('/api/sprite_family/model', {use}).then(m => {
      if (!FAM || FAM.use !== use) return FAM;
      FAM.model = m; FAM.pending = null;
      if (FAM.bank == null || !m.banks.some(b => b.bank === FAM.bank)) {
        const src = PSRC && m.banks.find(b => b.bank === PSRC.bank); FAM.bank = (src || m.banks[0]).bank; }
      const b = famBank(); const ok = id => b.scopes.some(s => s.id === id && s.available);
      FSCOPE = keepScope && ok(keepScope) ? keepScope : defaultScope(b);
      return FAM;
    }).catch(e => { FAM.err = e.message; FAM.pending = null; return FAM; });
    return FAM.pending;
  }
  const SRC_LABEL = {inherited: 'Entire game', override: 'R3-S1 override', subround_fills: 'R3-S1 (game map has no entry)', subround_only: 'R3-S1'};
  function srcText(p, b, sub) {
    if (p.source === 'inherited') return 'Entire game';
    if (p.source === 'override') return sub + ' override (game: entry ' + p.game_index + ')';
    if (p.source === 'subround_fills') return sub + ' (game mapping has no entry for this pen)';
    if (p.source === 'draft') return 'Draft — not added yet' + (p.black ? ' · opaque black' : '');
    if (p.source === 'unmapped') return 'Not mapped' + (p.black ? ' · opaque black' : '');
    return sub + ' only';
  }
  function closestEntries(rgb, line, words) {
    if (!rgb || !words) return null;
    let bp = null, bl = null; const L0 = oklab(rgb)[0];
    for (let i = 1; i < 16; i++) { const w = words[line * 16 + i]; if (!w) continue; const c = cramToRGB(w);
      const de = deltaE00(rgb, c), dl = Math.abs(oklab(c)[0] - L0);
      if (!bp || de < bp.de) bp = {i, de, dl}; if (!bl || dl < bl.dl) bl = {i, de, dl}; }
    return {perceptual: bp, lightness: bl};
  }
  function scopeAffects(b, scope) {
    const fd = FRAMES._last && FRAMES._last.fd, sub = FAM.model.subround;
    if (scope === 'game') return b.pieces + ' ' + famLabel(FAM.use) + ' pieces in ' + sub + ' that inherit it' +
      (b.game.shares_with.length ? ', ' + b.game.shares_with.map(famLabel).join(', ') + ' (same game mapping)' : '') +
      ', and every ' + (b.game.name || b.game.key) + ' sprite cell outside the ' + sub + ' overlay (Rounds 1–2 and the rest of the game)';
    if (scope === 'subround') return 'all ' + b.pieces + ' pieces of ' + famLabel(FAM.use) + ' on arcade bank ' + hex2(b.bank) + ' in all ' +
      FAM.model.facings + ' frames of ' + sub + (b.exception_codes.length ? ' (except ' + b.exception_codes.length + ' piece exception(s))' : '');
    if (scope === 'component') { const codes = compCodes(); return codes.length + ' piece(s) of the selected frame (' + codes.map(hex4).join(', ') +
      '); every other frame that draws these same pieces changes with them'; }
    return '';
  }
  function compCodes() {
    const fd = FRAMES._last && FRAMES._last.key === PU ? FRAMES._last.fd : null; if (!fd) return [];
    return [...new Set(fd.pieces.filter(pc => pc.source_bank === FAM.bank && POL.progressive.bindings[pc.binding] &&
      POL.progressive.bindings[pc.binding].use === FAM.use).map(pc => POL.progressive.bindings[pc.binding].source_code))].sort((a, c) => a - c);
  }
  async function familyEdit(edit, label) {
    if (readOnly()) return;
    const b = famBank(); if (!b) return;
    const req = Object.assign({use: FAM.use, bank: b.bank, scope: FSCOPE}, edit);
    if (req.scope === 'component' && !req.codes) req.codes = compCodes();
    $('#status').textContent = 'Applying ' + label + '…';
    let d; try { d = await famCall('/api/sprite_family/plan', {edit: req}); }
    catch (err) { $('#status').textContent = 'Family mapping rejected: ' + err.message; alert('Family mapping rejected:\n' + err.message); return; }
    pushUndo();
    const keep = POL._v2; POL = d.profile; POL._v2 = keep; DIRTY = true;
    if (req.scope === 'game' && d.summary.game_key_changed) GAME_KEYS_DONE.add(d.summary.game_key_changed);
    FAM = {use: FAM.use, pol: POL, model: d.model, bank: b.bank};
    FLAST = Object.assign({label, scope: req.scope}, d.summary);
    afterChange(true);
    const s = d.summary;
    $('#status').textContent = label + ' — ' + s.pieces_changed + ' piece(s) in ' + s.frames_affected + ' frame(s)' +
      (s.other_families.length ? ' (also ' + s.other_families.map(famLabel).join(', ') + ')' : '') + ' — Save to keep it';
    P().refresh();
    if (FRAMES._last) { const fk = FRAMES._last.key; Object.keys(FRAMES).forEach(k => { if (k !== '_last') delete FRAMES[k]; }); }
    renderProgSprite();
  }
  // Map the selected source pen to (line, ix) for the whole family at the chosen scope.  If another pen of the
  // family already uses that entry, offer to swap the two (keeps every arcade colour distinct).
  async function quickMapFamily(line, ix) {
    let b = famBank();
    if (!b && PU) { $('#status').textContent = 'Loading the family mapping…'; await loadFamily(); b = famBank(); }   // a fast click must not be lost
    if (!b || !PSRC) return;
    if (ix === 0) { $('#status').textContent = 'Entry 0 is transparent — pick entries 1–15'; return; }
    if (PSRC.bank !== b.bank) { FAM.bank = PSRC.bank; return renderProgMapTable(); }
    if (FAM.model && FAM.model.unmapped) {
      if (b.line == null) { $('#status').textContent = 'Choose a starting mapping for arcade bank ' + hex2(b.bank) + ' first'; return; }
      if (line !== b.line) { $('#status').textContent = 'This start uses Line ' + b.line + ' — pick an entry on Line ' + b.line; return; }
      return draftMap(PSRC.pen, ix);
    }
    const p = b.pens.find(x => x.pen === PSRC.pen); if (!p) return;
    if (line !== b.line) { $('#status').textContent = famLabel(FAM.use) + ' uses Line ' + b.line + ' — pick an entry on Line ' + b.line + ' (change the line below)'; return; }
    if (p.index === ix) { $('#status').textContent = 'Pen ' + p.pen + ' already maps to Line ' + line + ' entry ' + ix; return; }
    const map = {[p.pen]: ix}; const other = b.pens.find(x => x.pen !== p.pen && x.index === ix);
    if (other) {
      if (!confirm('Entry ' + ix + ' is already used by pen ' + other.pen + ' of ' + famLabel(FAM.use) + '.\nSwap them (pen ' + other.pen + ' → entry ' + p.index + ')?')) return;
      map[other.pen] = p.index;
    }
    familyEdit({action: 'set', map}, 'Mapped pen ' + p.pen + ' → Line ' + line + ' entry ' + ix + (other ? ' (swapped with pen ' + other.pen + ')' : ''));
  }
  async function producerCheck(out) {
    const b = famBank(); out.textContent = 'Running the production sprite generator on this working copy…';
    try {
      const d = await famCall('/api/sprite_family/producer', {use: FAM.use, bank: b.bank});
      if (!d.ok) { out.className = 'vitem ERROR'; out.textContent = 'The production sprite generator REJECTS this configuration: ' + d.error; return; }
      out.className = 'vitem PASS';
      const f = d.family, r = d.r3s1 || {};
      out.innerHTML = '<b>Build producer accepts it.</b> ' + escH(famLabel(FAM.use)) + ': ' + f.inherited + ' piece(s) use the game cell, ' + f.overlay +
        ' come from the ' + escH(FAM.model.subround) + ' overlay. Overlay total: ' + r.lookup_entries + ' entries, ' + r.inherited_exact_matches +
        ' inherited exact matches, ' + r.unique_pen_maps + ' distinct pen maps, ' + r.new_rom_payloads + ' new ROM payloads (' + r.new_rom_bytes + ' bytes).' +
        ' <span class="tech">region ' + escH(d.region_sha256.slice(0, 16)) + ' · ' + escH(d.summary) + '</span>';
    } catch (e) { out.className = 'vitem ERROR'; out.textContent = 'Producer check failed: ' + e.message; }
  }
  async function renderProgMapTable() {
    const T = $('#maptable'); if (!T || !PU || !FRAMES._last) return;
    const key = PU, f = await loadFamily();
    if (PU !== key || !FRAMES._last || FRAMES._last.key !== key) return;
    T.innerHTML = '';
    if (!f || f.err || !f.model) { T.appendChild(el('div', 'vitem ERROR', 'Family mapping unavailable: ' + ((f && f.err) || 'loading'))); return; }
    const m = f.model, b = famBank(), sub = m.subround, st = S(), words = ready() ? st.res.words : null;
    const box = el('div', 'fampanel');
    const head = el('div', 'famhead');
    head.appendChild(el('b', null, 'Family mapping — ' + famLabel(FAM.use)));
    if (m.banks.length > 1) {
      const bs = el('select', 'fambank'); m.banks.forEach(x => { const o = el('option', null, 'Arcade bank ' + hex2(x.bank) + ' · ' + x.pieces + ' pieces');
        o.value = x.bank; if (x.bank === b.bank) o.selected = true; bs.appendChild(o); });
      bs.onchange = () => { FAM.bank = +bs.value; PSRC = null; const nb = famBank(); FSCOPE = defaultScope(nb); renderProgMapTable(); renderProgTarget(); };
      head.appendChild(bs);
      head.appendChild(el('span', 'dim', ' Each arcade bank keeps its own mapping: pen numbers can mean different colors in different banks.'));
    } else head.appendChild(el('span', 'dim', ' · arcade bank ' + hex2(b.bank) + ' · ' + b.pieces + ' pieces in ' + m.facings + ' frames'));
    box.appendChild(head);
    // Browsing vs authoring scope
    const brow = el('div', 'famrow'); brow.appendChild(el('span', 'famk', 'Viewing'));
    brow.appendChild(el('span', null, stageKey() + ' · ' + areaLabel(st.geo) + ' — palette and previews only; the area does not limit the edit'));
    box.appendChild(brow);
    const srow = el('div', 'famrow'); srow.appendChild(el('span', 'famk', 'Edit applies to'));
    const seg = el('span', 'famscopes');
    b.scopes.forEach(s => { const btn = el('button', 'mini scopebtn' + (FSCOPE === s.id ? ' on' : '') + (s.available ? '' : ' na'), s.label);
      btn.dataset.scope = s.id; btn.disabled = !s.available; btn.title = s.available ? ('Reaches ' + s.reaches) : ('Not available: ' + s.reason);
      btn.onclick = () => { FSCOPE = s.id; renderProgMapTable(); }; seg.appendChild(btn); });
    srow.appendChild(seg); box.appendChild(srow);
    const cur = b.scopes.find(s => s.id === FSCOPE);
    const aff = el('div', 'famrow'); aff.appendChild(el('span', 'famk', 'Affects'));
    aff.appendChild(el('span', 'famaff', scopeAffects(b, FSCOPE))); box.appendChild(aff);
    const na = b.scopes.filter(s => !s.available);
    if (na.length) { const d = el('details', 'famna'); d.appendChild(el('summary', 'dim', 'Why ' + na.map(s => s.label).join(' / ') + (na.length > 1 ? ' are' : ' is') + ' not available'));
      na.forEach(s => d.appendChild(el('div', 'dim', s.label + ': ' + s.reason))); box.appendChild(d); }
    // Inheritance summary
    const nOver = b.pens.filter(p => p.source === 'override').length;
    const inh = el('div', 'famrow'); inh.appendChild(el('span', 'famk', 'Effective mapping'));
    const it = el('span');
    if (m.unmapped) it.textContent = 'Not mapped in Test 3.0 yet — Build 0607 draws it with the inherited fallback palette line. ' +
      (b.line == null ? 'Choose a starting mapping below.' : 'Draft on Line ' + b.line + ' (not added yet). Adjust pens, then add the whole family.');
    else if (!b.game.consumed) it.textContent = 'Authored for ' + sub + ' only — ' + b.game.reason + '.';
    else if (!b.has_override) it.textContent = 'Inherited from the Entire-game mapping (' + (b.game.name || b.game.key) + '); no ' + sub + ' override.';
    else it.textContent = sub + ' overrides the Entire-game mapping on ' + (nOver ? nOver + ' pen(s)' : '') +
      (b.line_source === 'override' ? (nOver ? ' and ' : '') + 'the line (game Line ' + b.game.line + (b.game.line_usable_here ? '' : ', not available to sprites in ' + sub) + ')' : '') + '; the other pens are inherited.';
    if (b.exception_codes.length) it.textContent += ' ' + b.exception_codes.length + ' piece exception(s): ' + b.exception_codes.map(hex4).join(', ') + '.';
    inh.appendChild(it); box.appendChild(inh);
    const acts = el('div', 'famacts');
    const mkb = (lbl, fn, tip, dis) => { const x = el('button', 'mini', lbl); x.onclick = fn; x.title = tip || ''; x.disabled = !!dis; acts.appendChild(x); return x; };
    if (b.revert_blocked) it.appendChild(el('span', 'dim famwhy', 'Kept on purpose: ' + b.revert_blocked + '.'));
    if (!m.unmapped && b.provisional) it.appendChild(el('span', 'famwhy provnote', b.provisional + ' piece(s) still use a proposed (provisional) mapping — review the pens, then Approve.'));
    if (m.unmapped) {
      const ss = el('select', 'famstart'); ss.dataset.bank = b.bank;
      const o0 = el('option', null, 'Choose a starting mapping…'); o0.value = ''; ss.appendChild(o0);
      const ch = (DRAFT[FAM.use] || {})[b.bank];
      b.options.forEach(o => { const lbl = o.kind === 'inherit' ? ('Inherit ' + (o.id.startsWith('family:') ? famLabel(o.source) + ' (' + stageKey() + ')' : o.source + ' (game mapping)') + ' · Line ' + o.line)
          : ('Closest colours on Line ' + o.line + ' — proposal, needs approval');
        const op = el('option', null, lbl + (o.map ? '' : ' — unavailable: ' + o.reason)); op.value = o.id; op.disabled = !o.map; if (ch && ch.from === o.id) op.selected = true; ss.appendChild(op); });
      ss.onchange = () => chooseStart(b.bank, ss.value);
      acts.appendChild(el('span', 'dim', 'Start bank ' + hex2(b.bank) + ' from ')); acts.appendChild(ss);
      if (b.black_pens.length) acts.appendChild(el('span', 'dim', ' · opaque-black pen(s) ' + b.black_pens.join(', ') + ' use the closest opaque colour (exact black when the line has it)'));
      const missing = m.banks.filter(x => !(DRAFT[FAM.use] || {})[x.bank]);
      const add = mkb('Add ' + famLabel(FAM.use) + ' to Test 3.0 — all ' + m.facings + ' frames', addFamily,
        missing.length ? 'Choose a starting mapping for arcade bank ' + missing.map(x => hex2(x.bank)).join(', ') : 'Creates the bindings and assignments for every decoded frame, facing and piece', missing.length > 0);
      add.classList.add('primary'); add.dataset.act = 'add';
      box.appendChild(acts);
    } else {
    if (b.provisional) { const ab = mkb('Approve ' + famLabel(FAM.use) + ' mapping', () => familyEdit({scope: 'subround', action: 'approve'}, 'Approved the ' + famLabel(FAM.use) + ' mapping'),
        'Marks the ' + b.provisional + ' provisional piece mapping(s) of this family as decided'); ab.dataset.act = 'approve'; }
    if (b.game.consumed && b.has_override && !b.revert_blocked) {
      const blocked = b.line_source === 'override' && !b.game.line_usable_here;
      mkb('Revert ' + sub + ' override to Entire game', () => familyEdit({scope: 'subround', action: 'revert', pens: blocked ? b.pens.filter(p => p.source === 'override').map(p => p.pen) : undefined},
        'Reverted ' + sub + ' override to the game mapping'), blocked ? 'Pens revert; the line override stays because game Line ' + b.game.line + ' is not available to sprites in ' + sub : 'Every pen and the line return to the Entire-game mapping', blocked && !nOver);
    }
    if (FSCOPE === 'component') {
      const codes = compCodes(), exc = codes.filter(c => b.exception_codes.includes(c));
      mkb('Revert this frame\'s piece exceptions', () => familyEdit({scope: 'component', action: 'revert', codes: exc}, 'Reverted ' + exc.length + ' piece exception(s) to the family mapping'),
        'The selected frame\'s pieces return to the family mapping', !exc.length);
    }
    const lineSel = el('select', 'famline'); [0, 1].forEach(l => { const o = el('option', null, 'Line ' + l); o.value = l; if (l === b.line) o.selected = true; lineSel.appendChild(o); });
    lineSel.title = 'Genesis palette line for the whole family at the chosen scope (sprites may use Lines 0/1 in ' + sub + ')';
    lineSel.disabled = FAM.use.startsWith('player.') || FAM.use.startsWith('weapon.');
    lineSel.onchange = () => familyEdit({action: 'set', line: +lineSel.value, map: {}}, 'Moved ' + famLabel(FAM.use) + ' to Line ' + lineSel.value);
    acts.appendChild(el('span', 'dim', 'Line ')); acts.appendChild(lineSel);
    // PROMT-ID-0326: whole-family line mapping — every pen of every bank, all frames/facings/pieces, at the chosen scope
    const fl = el('select', 'famautoline'); fl.id = 'famautoline'; [0, 1].forEach(l => { const o = el('option', null, 'Line ' + l); o.value = l; if (l === b.line) o.selected = true; fl.appendChild(o); });
    fl.disabled = FAM.use.startsWith('player.') || FAM.use.startsWith('weapon.');
    const fb = mkb('Map family → closest colours', () => familyLineMap(+fl.value),
      'Proposes the closest distinct existing colour on the chosen line for every pen of every arcade bank of ' + famLabel(FAM.use) +
      ', then applies it to all frames, facings and pieces at the chosen scope (one Undo). Line colours do not change: in ' + sub +
      ' the sprite lines are linked to Round 1, so populating them is not offered.');
    fb.dataset.act = 'famlinemap'; acts.appendChild(fl);
    const pc = el('div', 'vitem'); pc.style.display = 'none';
    mkb('Check with build producer', () => { pc.style.display = ''; producerCheck(pc); }, 'Runs gen_reindexed_pc090oj.py (the Makefile sprite generator) on this working copy in a temporary folder');
    box.appendChild(acts); box.appendChild(pc);
    if (FLM && FLM.use === FAM.use && FLM.box) box.appendChild(FLM.box);
    }
    // Per-pen table with the colour-authoring metrics
    const tbl = el('div', 'famtbl');
    const hdr = el('div', 'famtr famth');
    ['Pen', 'Arcade', 'Genesis', 'ΔE00', 'ΔL', 'Closest perceptual', 'Closest lightness', 'Mapping from'].forEach(h => hdr.appendChild(el('span', null, h)));
    tbl.appendChild(hdr);
    b.pens.forEach(p => {
      const r = el('div', 'famtr' + (PSRC && PSRC.bank === b.bank && PSRC.pen === p.pen ? ' sel' : '') + ' src-' + p.source);
      r.dataset.pen = p.pen;
      r.appendChild(el('span', 'fm', 'pen ' + p.pen + ' → ' + (p.index == null ? '—' : 'L' + b.line + ':' + p.index)));
      const a = el('span', 'famc'); a.appendChild(swBox(p.rgb)); a.appendChild(el('span', 'fm', rgbHex(p.rgb) + (p.rgb ? ' (' + p.rgb.join(',') + ')' : ''))); r.appendChild(a);
      const w = (words && p.index != null) ? words[b.line * 16 + p.index] : null, g = w ? cramToRGB(w) : null;
      const gc = el('span', 'famc'); gc.appendChild(swBox(g)); gc.appendChild(el('span', 'fm', w ? (w + ' ' + rgbHex(g)) : '—')); r.appendChild(gc);
      const de = (p.rgb && g) ? deltaE00(p.rgb, g) : null, dl = (p.rgb && g) ? Math.abs(oklab(p.rgb)[0] - oklab(g)[0]) : null;
      r.appendChild(el('span', 'fm' + (de == null ? '' : de <= 3 ? ' good' : de <= 8 ? ' warn' : ' bad'), de == null ? '—' : de.toFixed(2)));
      r.appendChild(el('span', 'fm', dl == null ? '—' : dl.toFixed(3)));
      const cl = b.line == null ? null : closestEntries(p.rgb, b.line, words);
      [cl && cl.perceptual, cl && cl.lightness].forEach((c, k) => {
        const cell = el('span', 'famc');
        if (!c) { cell.textContent = '—'; r.appendChild(cell); return; }
        const btn = el('button', 'mini' + (c.i === p.index ? ' on' : ''), 'L' + b.line + ':' + c.i);
        btn.title = (k ? 'Closest lightness' : 'Closest perceptual color') + ' on Line ' + b.line + ': entry ' + c.i + ' · ΔE00 ' + c.de.toFixed(2) + ' · ΔL ' + c.dl.toFixed(3) + (c.i === p.index ? ' (current)' : ' — click to map pen ' + p.pen + ' here');
        btn.disabled = c.i === p.index;
        btn.onclick = e => { e.stopPropagation(); PSRC = {bank: b.bank, pen: p.pen}; quickMapFamily(b.line, c.i); };
        cell.appendChild(btn); cell.appendChild(el('span', 'dim fm', ' ' + (k ? 'ΔL ' + c.dl.toFixed(3) : 'ΔE ' + c.de.toFixed(2)))); r.appendChild(cell);
      });
      const sc = el('span', 'famsrc'); sc.appendChild(el('span', 'srcpill ' + p.source, srcText(p, b, sub)));
      if (p.exceptions.length) sc.appendChild(el('span', 'srcpill exc', p.exceptions.length + ' exception(s)'));
      if (p.source === 'override' && p.revert_blocked) sc.appendChild(el('span', 'srcpill req', 'required')).title = 'Cannot revert: ' + p.revert_blocked;
      if (p.source === 'override' && !p.revert_blocked) { const rv = el('button', 'mini', 'Revert'); rv.title = 'Pen ' + p.pen + ' returns to the Entire-game entry ' + p.game_index;
        rv.onclick = e => { e.stopPropagation(); familyEdit({scope: 'subround', action: 'revert', pens: [p.pen]}, 'Reverted pen ' + p.pen + ' to the game mapping'); }; sc.appendChild(rv); }
      r.appendChild(sc);
      r.onclick = () => selectSource(b.bank, p.pen);
      tbl.appendChild(r);
    });
    box.appendChild(tbl);
    box.appendChild(el('div', 'hint', 'Click a pen (or a pixel in the preview), then a Line ' + b.line + ' palette entry: the whole family changes at the scope above. ' +
      'Mapping onto an entry another pen uses offers a swap, so arcade colors never merge.'));
    if (FLAST) { const s = FLAST; box.appendChild(el('div', 'vitem PASS famlast', 'Last change: ' + s.label + ' — ' + s.pieces_changed + ' piece(s), ' + s.frames_affected + ' frame(s)' +
      (s.other_families.length ? ', also ' + s.other_families.map(famLabel).join(', ') : '') + (s.game_key_changed ? ', game mapping ' + s.game_key_changed : '') +
      ' · graphics: ' + s.new_unique_payloads + ' new, ' + s.reused_payloads + ' reused indexed cells')); }
    T.appendChild(box);
    // Individual pieces of this frame (inspection + single-piece editor) stay available, collapsed.
    const det = el('details', 'fampieces'); det.appendChild(el('summary', null, 'Pieces in this frame'));
    const fd = FRAMES._last.fd, seen = new Set();
    fd.pieces.forEach(pc => {
      if (seen.has(pc.binding)) return; seen.add(pc.binding);
      const b = POL.progressive.bindings[pc.binding] || pc;
      const row = el('div', 'maprow pmap');
      row.appendChild(el('span', 'pmlbl', 'Piece 0x' + b.source_code.toString(16).toUpperCase().padStart(4, '0') + ' · Line ' + b.line +
        (b.status !== 'decided' && b.status !== 'proven' ? ' · ' + b.status : '')));
      const chips = el('span', 'pmchips');
      b.opaque_pens.forEach(pen => { const ix = b.index_map[String(pen)]; const ch = el('span', 'pmchip');
        ch.appendChild(swBox(pc.arcade_palette ? pc.arcade_palette[pen] : null)); ch.appendChild(el('span', 'dim', '→'));
        ch.appendChild(swBox(words && ix != null ? cramToRGB(words[b.line * 16 + (+ix)]) : null)); ch.title = 'pen ' + pen + ' → Line ' + b.line + ' entry ' + ix;
        chips.appendChild(ch); });
      row.appendChild(chips);
      const eb = el('button', 'mini', 'Edit mapping…'); eb.onclick = () => { if (!P().editBinding(pc.binding)) $('#status').textContent = 'Mapping editor unavailable until the palette resolves'; };
      row.appendChild(eb);
      row.appendChild(el('span', 'dim tech', pc.binding));
      det.appendChild(row);
    });
    T.appendChild(det);
  }
  // PROMT-ID-0326: Map family -> Line N.  One proposal (closest_family_map), then one atomic application: every bank is
  // planned in sequence on a private working copy and adopted only if all succeed (one Undo step).
  let FLM = null;
  async function familyLineMap(line) {
    if (readOnly()) return;
    const use = FAM.use, scope = FSCOPE, box = el('div', 'vitem famlinebox'); box.id = 'famlinebox';
    $('#status').textContent = 'Planning ' + famLabel(use) + ' → Line ' + line + '…';
    const tok = POL.profile_id + '|' + use + '|' + scope + '|' + line + '|' + (window.LAUTH ? window.LAUTH.rev : 0);
    let d; try { d = await famCall('/api/sprite_family/closest', {use, line}); }
    catch (e) { box.className = 'vitem ERROR'; box.textContent = 'Map family → Line ' + line + ' is not possible: ' + e.message; FLM = {tok: null, use, box}; renderProgMapTable(); return; }
    if (tok !== POL.profile_id + '|' + FAM.use + '|' + FSCOPE + '|' + line + '|' + (window.LAUTH ? window.LAUTH.rev : 0)) { $('#status').textContent = 'Family proposal discarded — the selection changed'; return; }
    FLM = {tok, d, use, scope, line, box}; box.appendChild(el('b', null, 'Map ' + famLabel(use) + ' → Line ' + line + ' (closest existing colours) · scope: ' + scopeAffects(famBank(), scope)));
    d.banks.forEach(b => box.appendChild(el('div', b.map ? 'dim' : 'vitem WARN', 'bank ' + hex2(b.bank) + ': ' + (b.map ? b.pens.length + ' pens, ' + b.changes + ' change(s), mean ΔE00 ' + b.mean_de + ', worst ' + b.worst_de +
      (b.black_pens.length ? ' · opaque black pens ' + b.black_pens.join(', ') + ' → closest opaque colour' : '') : 'not possible — ' + b.reason))));
    const ok = d.banks.filter(b => b.map && b.changes);
    const ap = el('button', 'act', 'Apply to ' + famLabel(use)); ap.dataset.act = 'famlineapply'; ap.disabled = !ok.length;
    ap.onclick = () => applyFamilyLineMap(); box.appendChild(ap);
    const cn = el('button', 'mini', 'Cancel'); cn.onclick = () => { FLM = null; box.remove(); $('#status').textContent = 'Family proposal cancelled (no changes)'; }; box.appendChild(cn);
    renderProgMapTable(); $('#status').textContent = 'Review the ' + famLabel(use) + ' → Line ' + line + ' proposal, then Apply';
  }
  async function applyFamilyLineMap() {
    if (!FLM) return;
    const {d, use, scope, line} = FLM;
    if (FLM.tok !== POL.profile_id + '|' + FAM.use + '|' + FSCOPE + '|' + line + '|' + (window.LAUTH ? window.LAUTH.rev : 0)) { FLM = null; $('#status').textContent = 'Family proposal discarded — the selection or profile changed'; return; }
    let work = POL, summary = [];
    try {
      for (const b of d.banks.filter(x => x.map && x.changes)) {
        const body = {profile_id: POL.profile_id, scene: sceneId(), working: work, edit: {use, bank: b.bank, scope, action: 'set', line, map: b.map}};
        const r = await fetch('/api/sprite_family/plan', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
        const x = await r.json(); if (!r.ok) throw new Error('bank ' + hex2(b.bank) + ': ' + (x.error || r.status));
        work = x.profile; summary.push(x.summary);
        if (scope === 'game' && x.summary.game_key_changed) GAME_KEYS_DONE.add(x.summary.game_key_changed);
      }
    } catch (e) { FLM = null; $('#status').textContent = 'Map family rejected (nothing changed): ' + e.message; alert('Map family rejected — nothing was changed:\n' + e.message); return; }
    pushUndo();
    const keep = POL._v2; POL = work; POL._v2 = keep; DIRTY = true; FLM = null;
    FAM = {use, pol: POL, model: null, bank: FAM.bank};
    const pieces = summary.reduce((n, s) => n + s.pieces_changed, 0), frames = Math.max(0, ...summary.map(s => s.frames_affected));
    FLAST = {label: 'Mapped ' + famLabel(use) + ' → Line ' + line + ' (closest colours)', scope, pieces_changed: pieces, frames_affected: frames,
      other_families: [...new Set(summary.flatMap(s => s.other_families))]};
    afterChange(true);
    $('#status').textContent = 'Mapped ' + famLabel(use) + ' → Line ' + line + ': ' + pieces + ' piece(s) in ' + frames + ' frame(s) — Save to keep it';
    P().refresh();
    Object.keys(FRAMES).forEach(k => { if (k !== '_last') delete FRAMES[k]; });
    await loadFamily(true); renderProgSprite();
  }
  function readOnly() { if (POL._v2 && POL._v2.read_only) { alert('This profile is read-only. Use "Create editable copy" first.'); return true; } return false; }
  async function applyMappingEdits(edits, label) {
    if (readOnly()) return;
    pushUndo();
    try {
      for (const e of edits) {
        const plan = await P().call('/api/progressive/edit', {}, {edit: e, commit: false});
        const keep = POL._v2; POL = plan.profile; POL._v2 = keep; DIRTY = true;
      }
    } catch (err) { $('#status').textContent = 'Mapping rejected: ' + err.message; alert('Mapping rejected: ' + err.message + '\n(Use Undo if part of it was applied.)'); }
    afterChange(true);
    $('#status').textContent = label + ' — Save to keep it';
    P().refresh();
  }
  function quickMapSprite(line, ix) {
    const fd = FRAMES._last && FRAMES._last.key === PU ? FRAMES._last.fd : null; if (!fd || !PSRC) return;
    if (ix === 0) { $('#status').textContent = 'Entry 0 is transparent — pick entries 1–15'; return; }
    const bids = [...new Set(fd.pieces.filter(pc => pc.source_bank === PSRC.bank).map(pc => pc.binding))]
      .filter(bid => { const b = POL.progressive.bindings[bid]; return b && b.opaque_pens.includes(PSRC.pen); });
    if (!bids.length) return;
    const wrong = bids.filter(bid => POL.progressive.bindings[bid].line !== line);
    if (wrong.length) { const l = POL.progressive.bindings[wrong[0]].line;
      $('#status').textContent = 'These pieces use Line ' + l + ' — pick an entry on Line ' + l + ' (or change the line with "Edit mapping…")'; return; }
    const merge = bids.some(bid => { const b = POL.progressive.bindings[bid];
      return Object.entries(b.index_map).some(([pen, t]) => +pen !== PSRC.pen && +t === ix && b.opaque_pens.includes(+pen)); });
    if (merge && !confirm('Another color of this piece already uses Line ' + line + ' entry ' + ix + '. Mapping here makes two arcade colors identical on Genesis. Continue?')) return;
    const st = S();
    const edits = bids.map(bid => { const b = POL.progressive.bindings[bid]; const im = Object.assign({}, b.index_map); im[String(PSRC.pen)] = ix;
      return {operation: 'manual', kind: 'mapping', scene: st.scene, geography: st.geo, binding: bid, index_map: im, line, mapping_target: 'shared'}; });
    applyMappingEdits(edits, 'Mapped pen ' + PSRC.pen + ' → Line ' + line + ' entry ' + ix + ' in ' + edits.length + ' piece(s)');
  }

  // ------------------------------------------------------------------ Layer A through Test 3.0
  const tileKey = (code, bank) => 'A/' + (+code).toString(16).toUpperCase().padStart(4, '0') + '/' + String(bank).replace(/^0x/i, '').toUpperCase().padStart(3, '0');
  function tileBinding(code, bank) {
    if (!ready()) return null; const bid = S().res.assignments[tileKey(code, bank)]; return bid ? S().res.bindings[bid] : null;
  }
  function tilePal(code, bank) {
    const b = tileBinding(code, bank), pal = [];
    for (let i = 0; i < 16; i++) pal[i] = NOTRES;
    if (!b) return pal;
    const words = S().res.words;
    Object.entries(b.index_map).forEach(([pen, ix]) => { pal[+pen] = cramToRGB(words[b.line * 16 + (+ix)]); });
    return pal;
  }
  function tileStatus(p) {
    const keys = []; (p.tile_codes || [p.rep_tile_code]).forEach(c => p.palette_banks.forEach(b => keys.push(tileKey(c, b))));
    if (!ready()) return 'unmapped';
    const n = keys.filter(k => S().res.assignments[k]).length;
    return n === 0 ? 'unmapped' : n === keys.length ? 'mapped' : 'partial';
  }
  function pickTile(code, bank, pen) {
    const b = tileBinding(code, bank);
    if (!b) { $('#status').textContent = 'This tile is not used in the selected area'; return; }
    TSRC = pen; const ix = b.index_map[String(pen)];
    if (ix != null) P().selectSlot(b.line + '/' + ix);
    $('#status').textContent = 'Tile pen ' + pen + ' → Line ' + b.line + ', entry ' + ix + ' · click another Line ' + b.line + ' entry to remap it';
    renderProgTarget();
  }
  const laHeadText = () => ready()
    ? 'Genesis tile colors come from the Test 3.0 palette for record ' + NAV.record + ' (' + areaLabel(S().geo) + '). Grey tiles in the Genesis map are not used by this configuration. Mapping filter = used in this configuration.'
    : 'Genesis tile colors appear once the palette for record ' + NAV.record + ' has resolved (see the palette panel).';
  function layerAHead(L) { const n = el('div', 'note', laHeadText()); n.id = 'lahead'; L.appendChild(n); }
  function tilePanel(C, u) {
    const st = S(), bid = ready() ? st.res.assignments[tileKey(u.tile_code, u.palette_bank)] : null;
    if (!bid) { C.appendChild(el('div', 'vitem WARN', ready() ? 'This tile (palette ' + u.palette_bank + ') is not used in ' + areaLabel(st.geo) +
        '. Choose an area where it appears to edit its Test 3.0 mapping.' : 'Waiting for the Test 3.0 palette…')); return; }
    const b = st.res.bindings[bid];
    C.appendChild(el('h3', null, 'Source colors'));
    const bar = el('div', 'actbar');
    const ts = el('select'); [['shared', 'Mapping changes apply to every area using this tile'], ['local', 'Mapping changes apply to ' + areaLabel(st.geo) + ' only']]
      .forEach(([v, t]) => { const o = el('option', null, t); o.value = v; ts.appendChild(o); }); ts.value = TTARGET; ts.onchange = () => { TTARGET = ts.value; };
    bar.appendChild(ts);
    mkbtn(bar, 'Edit mapping…', () => P().editBinding(bid));
    C.appendChild(bar);
    C.appendChild(el('div', 'hint', 'Click a color (or a pixel above), then an entry on Line ' + b.line + ' to map it.'));
    const grid = el('div', 'apal');
    u.used_colors.forEach(c => { const cell = el('div', 'ccell'); const sw = swBox(c.arcade_rgb8); if (TSRC === c.src_index) sw.classList.add('picked');
      sw.onclick = () => { pickTile(u.tile_code, u.palette_bank, c.src_index); renderLADetail(); };
      cell.appendChild(sw); cell.appendChild(el('span', null, 'pen ' + c.src_index));
      const ix = b.index_map[String(c.src_index)]; cell.appendChild(el('span', 'tag', ix != null ? '→ L' + b.line + ':' + ix : 'unmapped'));
      grid.appendChild(cell); });
    C.appendChild(grid);
    C.appendChild(el('div', 'vitem ' + (b.status === 'decided' || b.status === 'proven' ? 'PASS' : 'WARN'), 'Test 3.0 mapping · Line ' + b.line + ' · ' + b.status));
  }
  function quickMapTile(line, ix) {
    const u = LAUSAGE, st = S(); if (!u || TSRC == null) return;
    const bid = st.res.assignments[tileKey(u.tile_code, u.palette_bank)]; const b = bid && st.res.bindings[bid]; if (!b) return;
    if (ix === 0) { $('#status').textContent = 'Entry 0 is transparent — pick entries 1–15'; return; }
    if (b.line !== line) { $('#status').textContent = 'This tile uses Line ' + b.line + ' — pick an entry on Line ' + b.line + ' (or change the line with "Edit mapping…")'; return; }
    const im = Object.assign({}, b.index_map); im[String(TSRC)] = ix;
    applyMappingEdits([{operation: 'manual', kind: 'mapping', scene: st.scene, geography: st.geo, binding: bid, index_map: im, line, mapping_target: TTARGET}],
      'Mapped tile pen ' + TSRC + ' → Line ' + line + ' entry ' + ix + (TTARGET === 'local' ? ' (this area only)' : ''));
    TSRC = null;
  }

  // ------------------------------------------------------------------ wiring
  function onResolved() {
    if (!POL) return;
    renderScopeBar(); renderTarget(); validate();
    if (active()) { renderAreaBar(); const lh = document.getElementById('lahead'); if (lh) lh.textContent = laHeadText(); }
    if (!active() || TAB === 'progressive') return;
    const moved = false;     // PROMT-ID-0317: the record drives the configuration, never the reverse
    if (TAB === 'objects') { repaintThumbs(); if (PU) { renderProgPreviews(); renderProgSources(); renderProgMapTable(); } }
    else if (TAB === 'layera') {
      if (LADET) renderLADetail();
      else if (LAVIEW === 'map' && moved) renderLayerA($('#list'));
      else if (LAVIEW === 'map' && LAMAP && LAMAPMODE === 'genesis') renderSegMap();
    }
    const st = S();
    if (ready()) { if (st.slot) P().selectSlot(st.slot); else if (st.binding) P().editBinding(st.binding); }
  }
  // Stages whose primary scene has a Test 3.0 progressive configuration in the loaded profile get a marker.
  function markStages() {
    const scenes = (typeof isV2 === 'function' && isV2() && POL && POL.progressive) ? POL.progressive.scenes : {};
    document.querySelectorAll('#srp-grid .srp-cell').forEach(b => {
      const on = Object.keys(scenes).some(sid => sid.indexOf('PAL-' + b.dataset.key + '-') === 0);
      b.classList.toggle('prog', on);
      b.title = b.title.replace(/ · Test 3\.0 configuration$/, '') + (on ? ' · Test 3.0 configuration' : '');
    });
  }
  function onProfile() {
    markStages();
    FRAMES = {}; THUMBS = []; PU = null; PSRC = null; LU = null; TSRC = null; FAM = null; FLAST = null; GAME_KEYS_DONE.clear();
    NAV.pos = null; NAV.posErr = null; NAV.posFor = null; NAV.gen++;
    if (sceneId()) applyRecord();
    else if (P()) P().leave();
    renderAreaBar();
    if (TAB !== 'progressive') renderList();
  }

  const base = {renderTarget, validate, renderPreviews, renderSource, renderMapTable, loadProfile};
  renderTarget = function () { if (active() && TAB !== 'progressive') return renderProgTarget(); return base.renderTarget(); };
  validate = function () { if (active() && TAB !== 'progressive') return validateProg(); return base.validate(); };
  renderPreviews = function () { if (active() && TAB === 'objects') { if (PU) return renderProgPreviews(); if (LU) return renderInventoryPreview(); } return base.renderPreviews(); };
  renderSource = function () { if (active() && TAB === 'objects' && (PU || LU)) { if (PU) renderProgSources(); return; } return base.renderSource(); };
  renderMapTable = function () { if (active() && TAB === 'objects' && (PU || LU)) { if (PU) renderProgMapTable(); return; } return base.renderMapTable(); };
  loadProfile = async function (pid) {
    PU = null; PSRC = null; LU = null; TSRC = null; FRAMES = {}; FAM = null; FLAST = null; GAME_KEYS_DONE.clear();
    await base.loadProfile(pid);
    markStages(); renderAreaBar();
    if (typeof isV2 === 'function' && !isV2() && TAB !== 'progressive') { ensureCenter(); renderList(); }
  };

  // Tab switches repaint the shared palette panel and checks for the newly active tab.
  document.querySelectorAll('.tabs button').forEach(b => b.addEventListener('click', () => setTimeout(() => {
    if (!POL) return; renderTarget(); validate(); if (TAB !== 'objects') { PSRC = null; } if (TAB !== 'layera') TSRC = null;
  }, 0)));
  const mo = new MutationObserver(markStages); const g = document.getElementById('srp-grid'); if (g) mo.observe(g, {childList: true});

  window.WS = {
    active, ready, onStage, onResolved, onProfile, stageForScene, renderAreaBar, renderScope, spriteList,
    tilePal, tileStatus, pickTile, tilePanel, layerAHead,
    selectSprite, families, areaLabel, setRecord, renderPositionBar: renderAreaBar,
    get record() { return NAV.record; }, get override() { return NAV.override; }, get positions() { return NAV.pos; },
    setOverride(g) { NAV.override = g || null; applyRecord(); }, setChoice(g) { NAV.choice[NAV.record] = g; applyRecord(); },
    get family() { return FAM; }, get scope() { return FSCOPE; }, setScope(s) { FSCOPE = s; renderProgMapTable(); },
    quickMapFamily, familyEdit, loadFamily, familyLineMap, applyFamilyLineMap,
    get selected() { return PU; }, get inventory() { return LU; }, get source() { return PSRC; },
  };
})();
