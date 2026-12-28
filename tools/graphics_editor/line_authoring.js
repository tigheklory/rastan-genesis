// PROMT-ID-0326: line-level scene palette authoring in the normal Layer A workspace (palette-profile/v2).
//   Derive Scene Palette -> Line N · Auto-map Current Scene -> Line N · Move Arcade Bank -> Line N · Clear Line N
// One bar for both authoring models: legacy stages (per-stage context) and Test 3.0 progressive stages (the
// selected configuration).  Every operation is planned on the server (scene_line_authoring.py), validated like a
// save, checked with the production PC080SN consumer, shown as ONE proposal, and applied as ONE Undo step.
// A proposal is discarded if the profile, stage, position/configuration, line or working revision changes.
(function () {
  'use strict';
  let EDREV = 0;              // working-profile revision (bumped by every edit, Undo, Redo, load, save)
  let LINE = null;            // destination line chosen in the bar
  let REPLACE = false, EXISTING = false, BANK = '';
  let PROP = null;            // current proposal {token, res}
  let BUSY = false;
  const OPN = {derive: 'Derive Scene Palette', automap: 'Auto-map Current Scene', move: 'Move Arcade Bank'};
  const prog = () => !!(window.WS && window.WS.active());
  const hx = w => w || '—';

  function bump() { EDREV++; if (PROP) { PROP = null; const p = document.getElementById('lapropbox'); if (p) p.remove(); } }
  const wrap = name => { const f = window[name]; if (typeof f !== 'function') return; window[name] = function () { const r = f.apply(this, arguments); bump(); return r; }; };
  // pushUndo/undo/redo/loadProfile are app.js globals (function declarations) — wrap so every revision change counts
  ['pushUndo', 'undo', 'redo'].forEach(wrap);
  { const lp = window.loadProfile; window.loadProfile = async function (pid) { bump(); const r = await lp.apply(this, arguments); bump(); return r; }; }
  // keep the toolbar buttons pointing at the wrapped undo/redo
  setTimeout(() => { const u = document.getElementById('undo'), r = document.getElementById('redo');
    if (u) u.onclick = () => window.undo(); if (r) r.onclick = () => window.redo(); }, 0);

  // ------------------------------------------------------------------ line legality (what the UI offers)
  function lineInfo(line) {
    if (prog()) {
      const st = window.PROG && window.PROG.state, sc = st && st.summary && st.summary.scenes[st.scene];
      if (!sc) return {ok: false, why: 'the configuration palette has not resolved yet'};
      if (sc.inherit_lines[String(line)] || sc.policy.auto_protected_lines.includes(line))
        return {ok: false, why: 'Line ' + line + ' is linked to Round 1 (Rastan and the sprites) — protected from automatic changes; map onto it manually'};
      return {ok: true, mode: 'author', text: 'authorable (animated entries are kept)'};
    }
    if (isProtected(line)) {
      // The Layer-B display palette in the profile is the Round-1 capture (arcade bank 0x001); other rounds' Layer B
      // differs, so reuse is offered only on Round-1 stages (never substitute R1 colours for another round).
      const l2 = POL.line2_display && POL.line2_display.cram, ctx = automapContext();
      const r1 = ctx && (ctx.kind === 'phase' ? /\.r01\./.test(ctx.id + '.') : /^PAL-R1-/.test(ctx.id));
      return l2 && r1 ? {ok: true, mode: 'reuse', text: 'arcade Layer B — reuse its existing colours only'}
                : {ok: false, why: 'Line ' + line + ' carries this stage\'s arcade Layer B; its colours are not available in this profile (only Round 1\'s are)'};
    }
    return {ok: true, mode: 'author', text: 'authorable'};
  }
  function defaultLine() {
    if (LINE != null && lineInfo(LINE).ok) return LINE;
    if (!prog() && lineInfo(ACTIVE).ok) return ACTIVE;
    for (const l of [3, 2, 1, 0]) if (lineInfo(l).ok && lineInfo(l).mode === 'author') return l;
    return ACTIVE;
  }
  function scopeText(line, bank) {
    if (prog()) {
      const st = window.PROG.state;
      return (bank ? 'arcade bank ' + bank + ' in ' : '') + stageKeyText() + ' position ' + (window.WS.record) + ' (' + window.WS.areaLabel(st.geo) + ')' +
        ' — colours go to every configuration that shows the same Line ' + line + ' colours; mappings follow where the tile renders identically';
    }
    const ctx = automapContext();
    return (bank ? 'arcade bank ' + bank + ' in ' : '') + (ctx ? ctxName(ctx.id) : '—') + ' — the whole subround (this stage\'s own palette; other stages keep theirs)';
  }
  const stageKeyText = () => (typeof apActiveSubround === 'function' && apActiveSubround()) || ACTIVE_SCENE || '';

  // ------------------------------------------------------------------ the bar (in renderLayerA)
  function renderBar(L) {
    const box = el('div', 'labar2'); box.id = 'linebar';
    const ready = !prog() || window.WS.ready();
    const ctx = prog() ? null : automapContext();
    if (!prog() && !ctx) { box.appendChild(el('div', 'dim', 'Open a subround stage to author its palette lines.')); L.appendChild(box); return; }
    const line = defaultLine(); LINE = line;
    const head = el('div', 'fline');
    head.appendChild(el('b', null, 'Palette line authoring'));
    const ls = el('select'); ls.id = 'lalinesel';
    for (let l = 0; l < 4; l++) { const li = lineInfo(l); const o = el('option', null, 'Line ' + l + (li.ok ? (li.mode === 'reuse' ? ' (reuse only)' : '') : ' (protected)')); o.value = l; o.disabled = !li.ok; ls.appendChild(o); }
    ls.value = line; ls.onchange = () => { LINE = +ls.value; if (!prog()) { ACTIVE = LINE; renderTarget(); } renderLayerA($('#list')); };
    head.appendChild(el('span', 'dim', ' → ')); head.appendChild(ls);
    const li = lineInfo(line);
    head.appendChild(el('span', 'dim', ' ' + (li.ok ? li.text : li.why)));
    box.appendChild(head);
    box.appendChild(el('div', 'dim lascope', 'Applies to: ' + scopeText(line, null)));
    if (!ready) box.appendChild(el('div', 'dim', 'Available once the palette for this position has resolved.'));
    const acts = el('div', 'groupbar');
    const mk = (txt, op, tip, dis) => { const b = el('button', 'act', txt); b.dataset.op = op; b.title = tip; b.disabled = !!dis || BUSY || !ready || !li.ok; b.onclick = () => plan(op); acts.appendChild(b); return b; };
    mk(OPN.derive + ' → Line ' + line, 'derive', 'Add the colours this stage\'s tiles need to the free entries of Line ' + line +
      ' (existing identical colours are reused, original pen indexes kept where possible), then map those tiles. Banks that do not fit are listed and left unchanged.', li.mode === 'reuse');
    mk(OPN.automap + ' → Line ' + line, 'automap', 'Map tiles onto the colours already on Line ' + line + ' (palette colours do not change). Each tile keeps its distinct colours distinct.');
    box.appendChild(acts);
    const opts = el('div', 'groupbar');
    const rl = el('label', 'dim'); const rc = el('input'); rc.type = 'checkbox'; rc.id = 'lareplace'; rc.checked = REPLACE; rc.onchange = () => { REPLACE = rc.checked; };
    rl.appendChild(rc); rl.appendChild(el('span', null, ' Replace existing mappings (reorganize)'));
    rl.title = prog() ? 'Every tile of a Test 3.0 configuration already has a mapping, so Derive/Auto-map only change tiles when this is ticked.'
                      : 'Off: Derive fills the banks that have no mapping yet and Auto-map maps unmapped tiles. On: the selected tiles are re-planned.';
    opts.appendChild(rl);
    box.appendChild(opts);
    // Move arcade bank
    const mb = el('div', 'groupbar');
    const banks = prog() ? progBanks() : (LA ? LA.bank_ids : []);
    const bs = el('select'); bs.id = 'labanksel'; bs.appendChild(new Option('arcade bank…', ''));
    banks.forEach(b => bs.appendChild(new Option(b.label || b, b.value || b)));
    if (!BANK && LAFILT.bank) BANK = progBankKey(LAFILT.bank);
    bs.value = BANK; bs.onchange = () => { BANK = bs.value; };
    const ms = el('select'); ms.id = 'lamovemode'; [['add', 'reuse + add colours'], ['existing', 'existing colours only']].forEach(([v, t]) => ms.appendChild(new Option(t, v)));
    ms.value = EXISTING || li.mode === 'reuse' ? 'existing' : 'add'; ms.disabled = li.mode === 'reuse'; ms.onchange = () => { EXISTING = ms.value === 'existing'; };
    const bb = el('button', 'act', OPN.move + ' → Line ' + line); bb.dataset.op = 'move';
    bb.disabled = BUSY || !ready || !li.ok; bb.title = 'Move ONLY the chosen bank\'s tiles to Line ' + line + '. Other banks are not touched.';
    bb.onclick = () => { if (!bs.value) { $('#status').textContent = 'Choose the arcade bank to move first'; return; } BANK = bs.value; plan('move'); };
    mb.appendChild(bs); mb.appendChild(ms); mb.appendChild(bb);
    box.appendChild(mb);
    // Clear Line (existing legacy behaviour; not part of the Test 3.0 model)
    const cb = el('div', 'groupbar');
    const cbtn = el('button', 'mini', 'Clear Line ' + line); cbtn.id = 'laclear';
    if (prog()) { cbtn.disabled = true; cbtn.title = 'Not available for Test 3.0 configurations: every tile there must keep a mapping, so a line cannot be emptied. Re-plan it with Replace existing mappings instead.'; }
    else { cbtn.disabled = isProtected(line) || !editableLines().includes(line); cbtn.title = isProtected(line) ? 'Line ' + line + ' is protected' : 'Remove all colours + mappings on Line ' + line + ' at ' + ctxName(SCOPE) + ' (other subrounds keep theirs)'; cbtn.onclick = () => clearLine(line); }
    cb.appendChild(cbtn); cb.appendChild(el('div', 'dim', prog() ? 'Clear Line: not available in Test 3.0 configurations' : 'empties Line ' + line + ' at ' + ctxName(SCOPE) + ' · one Undo'));
    box.appendChild(cb);
    L.appendChild(box);
  }
  // Test 3.0 bank keys are 3-digit (A/0020/00B -> "00B"); legacy corpus banks are "0x00B".
  const progBankKey = b => prog() ? String(b).replace(/^0x/i, '').toUpperCase().padStart(3, '0') : b;
  function progBanks() {
    const st = window.PROG.state; if (!st || !st.res) return [];
    const c = {};
    Object.entries(st.res.assignments).forEach(([u, bid]) => { const b = st.res.bindings[bid] || POL.progressive.bindings[bid]; if (!b || b.family !== 'A') return;
      const k = u.split('/')[2]; c[k] = c[k] || {n: 0, lines: new Set()}; c[k].n++; c[k].lines.add(b.line); });
    return Object.keys(c).sort().map(k => ({value: k, label: 'bank ' + k + ' · ' + c[k].n + ' tiles · Line ' + [...c[k].lines].sort().join('/')}));
  }

  // ------------------------------------------------------------------ planning
  function token(op, line, bank) {
    const st = prog() ? window.PROG.state : null;
    return JSON.stringify({pid: POL.profile_id, rev: EDREV, scene: ACTIVE_SCENE, scope: SCOPE, op, line, bank: bank || null,
      geo: st ? st.geo : null, row: st ? st.row : null, state: st ? st.state : null, rec: prog() ? window.WS.record : null});
  }
  function legacyPayload(line) {
    const ctx = automapContext(), dest = ctx.id, saved = SCOPE; SCOPE = dest;
    try {
      const words = []; for (let i = 0; i < 16; i++) words[i] = isProtected(line) ? effCramAt(line, i) : tcram(line, i);
      // the stage's OWN Layer-A mappings — exactly what the production compiler reads for this stage
      // (compile_pc080sn_genesis.AuthoredLayerA: context_policies[stage].plane_usage_palette_mappings). Usage IDs are
      // stage-relative, so mappings inherited from the root/R1 corpus are never treated as this stage's tiles.
      const own = ((ctxPolicies()[dest] || {}).plane_usage_palette_mappings) || {}, eff = {};
      Object.entries(own).forEach(([uid, m]) => { if (m) eff[uid] = {line: m.line, index_map: m.index_map}; });
      // sprite readers = game mappings + this stage's own stage-local sprite mappings (PROMT-ID-0333/0338), all protected
      const spr = new Set(); [...Object.values(POL.usage_palette_mappings || {}), ...Object.values(((ctxPolicies()[dest] || {}).usage_palette_mappings) || {})].forEach(m => { if (m && +m.line === line) Object.values(m.index_map || {}).forEach(ix => { if (+ix) spr.add(+ix); }); });
      return {scene: ctx.scene || null, legacy: {dest, words, effective_maps: eff, sprite_entries: [...spr], forbid: [...new Set([...animatedIndices(line), ...(isProtected(line) && POL.line2_display ? (POL.line2_display.animated_indices || []) : [])])], reuse_only: isProtected(line)}};
    } finally { SCOPE = saved; }
  }
  async function plan(op) {
    if (POL._v2 && POL._v2.read_only) return alert('This profile is read-only. Use "Create editable copy" first.');
    const line = LINE, bank = op === 'move' ? BANK : null;
    const tok = token(op, line, bank);
    const body = {profile_id: POL.profile_id, op, line, bank, replace: REPLACE, existing_only: op === 'move' ? EXISTING || lineInfo(line).mode === 'reuse' : false};
    if (DIRTY) body.working = POL;
    if (prog()) { const st = window.PROG.state; Object.assign(body, {model: 'progressive', scene: st.scene, progressive: {configuration: st.geo, sunset: st.row, state: st.state}}); }
    else Object.assign(body, {model: 'legacy'}, legacyPayload(line));
    BUSY = true; $('#status').textContent = OPN[op] + ' → Line ' + line + ': planning and checking with the build producer…';
    PROP = null; showBox(el('div', 'dim', 'Planning ' + OPN[op] + ' → Line ' + line + '…'));
    let res;
    try { const r = await fetch('/api/scene_line/plan', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
      res = await r.json(); if (!r.ok) throw new Error(res.error || ('HTTP ' + r.status)); }
    catch (e) { BUSY = false; $('#status').textContent = OPN[op] + ' not possible: ' + e.message; showBox(el('div', 'vitem ERROR', OPN[op] + ' → Line ' + line + ' is not possible: ' + e.message)); return; }
    BUSY = false;
    if (tok !== token(op, line, bank)) { $('#status').textContent = OPN[op] + ' result discarded — the selection or profile changed while it was planned'; showBox(el('div', 'vitem WARN', 'Result discarded: the stage, position, line or profile changed while it was being planned. Nothing was changed.')); return; }
    PROP = {token: tok, res, op, line, bank};
    renderProposal();
    $('#status').textContent = OPN[op] + ' → Line ' + line + ': review the proposal, then Apply';
  }
  function showBox(child) {
    const P = $('#props'); let b = document.getElementById('lapropbox');
    if (!b || !P.contains(b)) { P.innerHTML = ''; b = el('div', 'laprop'); b.id = 'lapropbox'; P.appendChild(b); }
    b.innerHTML = ''; b.appendChild(child); return b;
  }
  function swatchRow(words, written, prot) {
    const row = el('div', 'line laline');
    for (let i = 0; i < 16; i++) {
      const w = words[i], s = swBox(i === 0 || !w ? null : cramToRGB(w), i === 0 ? 'tp' : '');
      s.appendChild(el('span', 'idx', String(i)));
      if (written && written[String(i)]) s.classList.add('lanew');
      if (prot && prot.includes(i)) { s.classList.add('animidx'); s.appendChild(el('span', 'anim', '⚡')); }
      s.title = 'entry ' + i + ' · ' + hx(w) + (written && written[String(i)] ? ' · NEW colour' : '') + (prot && prot.includes(i) ? ' · protected (changes during play)' : '');
      row.appendChild(s);
    }
    return row;
  }
  function renderProposal() {
    const {res, op, line} = PROP, s = res.summary, P = el('div');
    P.appendChild(el('h3', null, OPN[op] + ' → Line ' + line + (res.bank ? ' · bank ' + res.bank : '')));
    P.appendChild(el('div', 'dim', 'Applies to: ' + scopeText(line, res.bank)));
    if (res.model === 'progressive') P.appendChild(el('div', 'dim tech', 'configurations receiving the colours: ' + res.scope.colour_configurations.join(', ')));
    if (res.model === 'legacy' && !res.consumed_by_build) P.appendChild(el('div', 'vitem WARN', 'No build producer reads this stage\'s Layer-A palette yet — the result is saved in the profile for later.'));
    const lines = el('div', 'lalines');
    lines.appendChild(el('div', 'dim', 'Line ' + line + ' now')); lines.appendChild(swatchRow(res.line_before, null, res.protected_entries));
    lines.appendChild(el('div', 'dim', 'Line ' + line + ' after (outlined = new colour)')); lines.appendChild(swatchRow(res.line_after, res.written, res.protected_entries));
    P.appendChild(lines);
    const nNew = s.new_mappings != null ? s.new_mappings : 0, nRep = s.replaced || 0;
    const facts = [
      ['Tiles considered', s.tiles_considered], ['Tiles planned', s.tiles_planned],
      ['Mapped by this operation', s.tiles_mapped], ['New mappings', nNew], ['Existing mappings replaced', nRep],
      ['Still unmapped / unchanged (do not fit)', s.tiles_unmapped], ['New colours written', s.colours_written]];
    if (s.already_mapped_skipped) facts.push(['Already mapped, kept (not re-planned)', s.already_mapped_skipped]);
    if (s.encoding_blocked) facts.push(['Kept: tile also drawn in configurations with other colours', s.encoding_blocked]);
    if (s.protected_line_tiles) facts.push(['On a protected line, kept', s.protected_line_tiles]);
    const ft = el('div', 'lafacts'); facts.forEach(([k, v]) => { const r = el('div', 'fline'); r.appendChild(el('span', 'lbl', k)); r.appendChild(el('b', null, String(v))); ft.appendChild(r); });
    P.appendChild(ft);
    if (res.protected_entries && res.protected_entries.length) P.appendChild(el('div', 'dim', 'Protected entries (never written or used as targets): ' + res.protected_entries.join(', ') +
      (res.protected_reason ? ' (' + [...new Set(Object.values(res.protected_reason).filter(Boolean))].join(', ') + ')' : '')));
    if (res.entries_read_by_others && res.entries_read_by_others.length) P.appendChild(el('div', 'dim', 'Entries kept because other tiles or sprites read them: ' + res.entries_read_by_others.join(', ')));
    // PROMT-ID-0342: palette ownership from the SAME source-qualified consumer accounting the sprite tab uses
    if (res.ownership) {
      const o = res.ownership, t = o.terrain_ops, OW = {sprite: 'sprite that can appear here (reserved)', absent_only: 'only sprites proven absent (not reserved)',
        terrain_authored: 'this stage\'s authored Layer A', runtime_fallback: 'current runtime fallback (unauthored terrain) — replaced by authoring',
        animated: 'animated (protected)', free: 'no reader'};
      const d = el('div', 'vitem INFO'); d.id = 'laownership';
      d.textContent = 'Palette ownership in ' + o.subround + ' (same accounting as sprite authoring): reserved by sprites that can appear here: ' + (t.sprite_reserved.join(', ') || 'none') +
        ' · read only by sprites proven absent, not reserved: ' + (t.absent_only.join(', ') || 'none') +
        (t.runtime_fallback.length ? ' · current runtime fallback pens ' + t.runtime_fallback.join(', ') + ' (Layer A authoring replaces it; sprite operations keep it protected)' : '') +
        ' · game-wide mappings alone would reserve: ' + (o.game_wide_sprite_entries.join(', ') || 'none') + '.';
      P.appendChild(d);
      const det = el('details'); det.appendChild(el('summary', null, 'Entry-by-entry ownership (Line ' + line + ')'));
      o.entries.forEach(e => { if (!e.entry) return; const r = el('div', 'fline laown ' + t.owners[e.entry]); r.dataset.entry = e.entry;
        r.appendChild(el('b', null, e.entry + ' ')); r.appendChild(el('span', null, OW[t.owners[e.entry]] || t.owners[e.entry]));
        r.appendChild(el('span', 'dim', ' ' + (e.readers.map(x => x.class + ': ' + x.name).join('; ') || ''))); det.appendChild(r); });
      P.appendChild(det);
    }
    // banks table
    const bt = el('div', 'labanks');
    const hd = el('div', 'labank labh'); ['Bank', 'Result', 'Tiles', 'Reused', 'Added', 'Why'].forEach(h => hd.appendChild(el('span', null, h))); bt.appendChild(hd);
    (res.banks || []).forEach(b => { const r = el('div', 'labank ' + b.status);
      r.appendChild(el('span', null, b.bank)); r.appendChild(el('span', null, b.status === 'placed' ? 'fits' : b.status === 'partial' ? 'partly' : 'does not fit'));
      r.appendChild(el('span', null, b.mapped + '/' + b.tiles)); r.appendChild(el('span', null, b.reused != null ? String(b.reused) : '—'));
      r.appendChild(el('span', null, b.added ? String(Object.keys(b.added).length) : '—')); r.appendChild(el('span', 'dim', b.reason || ''));
      bt.appendChild(r); });
    P.appendChild(bt);
    if (res.encoding_blocked && res.encoding_blocked.length) P.appendChild(el('div', 'dim tech', 'kept (shared encoding): ' + res.encoding_blocked.slice(0, 8).map(x => x.tile + ' ↔ ' + x.also_in.join('/')).join('; ')));
    (res.notes || []).slice(0, 6).forEach(n => P.appendChild(el('div', 'vitem WARN', n)));
    const pr = res.producer || {};
    P.appendChild(el('div', 'vitem ' + (pr.ok ? 'PASS' : 'ERROR'), pr.ok
      ? 'Build producer accepts it (' + pr.consumer + ': ' + pr.mapped_legacy_uses + ' authored Layer-A uses' + (pr.progressive_checked ? ', Test 3.0 terrain ' + pr.progressive_cave_bindings + ' cave encodings' : '') + ').'
      : 'The production PC080SN compiler REJECTS this result: ' + pr.error + ' — it cannot be applied.'));
    const changes = (s.tiles_mapped || 0) + (s.colours_written || 0);
    const acts = el('div', 'actbar');
    const ap = el('button', 'act primary', 'Apply'); ap.id = 'laapply'; ap.disabled = !pr.ok || !(nNew + nRep + (s.colours_written || 0));
    ap.title = ap.disabled ? (pr.ok ? 'Nothing would change' : 'The build producer rejects this result') : 'Apply the whole proposal as one Undo step';
    ap.onclick = apply; acts.appendChild(ap);
    const cn = el('button', 'mini', 'Cancel'); cn.id = 'lacancel'; cn.onclick = () => { PROP = null; showBox(el('div', 'dim', 'Proposal cancelled — nothing changed.')); $('#status').textContent = 'proposal cancelled (no changes)'; }; acts.appendChild(cn);
    P.appendChild(acts);
    if (!changes) P.appendChild(el('div', 'dim', 'Nothing to change with these settings' + (prog() && !REPLACE ? ' — every tile here already has a mapping; tick "Replace existing mappings" to re-plan them.' : '.')));
    showBox(P);
  }
  function apply() {
    if (!PROP) return;
    if (PROP.token !== token(PROP.op, PROP.line, PROP.bank)) { PROP = null; showBox(el('div', 'vitem WARN', 'Proposal discarded: the selection or profile changed since it was planned. Nothing was changed.')); return; }
    const {res, op, line} = PROP;
    pushUndo();                          // ONE undo step for the whole operation
    const keep = POL._v2; POL = res.profile; POL._v2 = keep; DIRTY = true;
    PROP = null; bump();
    if (window.PROG && isV2() && prog()) window.PROG.refresh();
    afterChange(true);
    if (!prog()) ACTIVE = line;
    const s = res.summary;
    $('#status').textContent = OPN[op] + ' → Line ' + line + ' applied: ' + s.tiles_mapped + ' tiles mapped, ' + s.colours_written + ' colours added — Save to keep it';
    LAMAP = null; if (TAB === 'layera') renderLayerA($('#list'));
    showBox(el('div', 'vitem PASS', OPN[op] + ' → Line ' + line + ' applied (one Undo step): ' + s.tiles_mapped + ' tiles mapped, ' + (s.replaced || 0) + ' replaced, ' + s.colours_written + ' colours added, ' + s.tiles_unmapped + ' left as they were.'));
  }

  window.LAUTH = {renderBar, plan, apply, get proposal() { return PROP; }, get rev() { return EDREV; }, bump,
    setLine(l) { LINE = l; }, setReplace(v) { REPLACE = !!v; }, setBank(b) { BANK = b; }, setExisting(v) { EXISTING = !!v; }};
})();
