// PROMT-ID-0338: Derive / Auto-fill for a sprite family at the stage-local scope (PROMT-ID-0333 "R3-S2 only").
// Planned on the server (local_sprite_population.py): the family's colours over every frame are quantized to
// legal Genesis CRAM (distinct, shade order kept), identical colours already on the line are reused, the rest go
// only into entries the consumer accounting proves available in this stage, keeping the arcade pen index where
// possible.  Shown as ONE proposal (colours, mapping, accounting, preview) and applied as ONE Undo step.
// Colours are written to the stage's own context; the mapping is stage-local, authored, pending native producer.
(function () {
  'use strict';
  let PROP = null, BUSY = false;
  const rev = () => (window.LAUTH ? window.LAUTH.rev : 0);
  const tok = (line) => JSON.stringify({pid: POL.profile_id, rev: rev(), ctx: uscopeCtx(), key: U ? MK(U) : null, line, scene: ACTIVE_SCENE});
  const box = (child) => { const P = $('#props'); P.innerHTML = ''; const b = el('div', 'laprop lpprop'); b.id = 'lpbox'; b.appendChild(child); P.appendChild(b); return b; };

  async function populate(line) {
    const cid = uscopeCtx();
    if (!cid || !U) return;
    if (POL.immutable || (POL._v2 && POL._v2.read_only)) return alert('Create an editable copy first.');
    if (line !== 'auto' && isProtected(line)) return alert('Line ' + line + ' is protected (arcade Layer B).');
    const t = tok(line), label = localSpriteCtx().label;
    const body = {profile_id: POL.profile_id, ctx: cid, key: MK(U), line};
    if (DIRTY) body.working = POL;
    BUSY = true; PROP = null;
    $('#status').textContent = (line === 'auto' ? 'Auto-fill' : 'Derive → Line ' + line) + ' (' + label + ' only): planning…';
    box(el('div', 'dim', 'Planning ' + U.display_name + ' for ' + label + '…'));
    let res;
    try { const r = await fetch('/api/local_sprite/plan', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
      res = await r.json(); if (!r.ok) throw new Error(res.error || ('HTTP ' + r.status)); }
    catch (e) { BUSY = false; $('#status').textContent = 'Not possible: ' + e.message; box(el('div', 'vitem ERROR', 'Not possible: ' + e.message)); return; }
    BUSY = false;
    if (t !== tok(line)) { box(el('div', 'vitem WARN', 'Result discarded: the family, stage, scope or profile changed while it was planned. Nothing was changed.')); return; }
    PROP = {token: t, req: line, res};
    render();
  }

  function swRow(words, written, prot) {
    const row = el('div', 'line laline');
    for (let i = 0; i < 16; i++) {
      const w = words[i], s = swBox(i === 0 || !w ? null : cramToRGB(w), i === 0 ? 'tp' : '');
      s.appendChild(el('span', 'idx', String(i)));
      if (written && written[String(i)]) s.classList.add('lanew');
      if (prot && prot.includes(i) && i) s.classList.add('lpprot');
      s.title = 'entry ' + i + ' · ' + (w || '—') + (written && written[String(i)] ? ' · NEW colour' : '') + (prot && prot.includes(i) && i ? ' · protected' : '');
      row.appendChild(s);
    }
    return row;
  }

  function previewPal(res) {
    const pal = [[0, 0, 0]]; for (let i = 1; i < 16; i++) pal[i] = [60, 60, 72];
    const m = res.mapping; if (!m) return null;
    Object.entries(m.index_map).forEach(([p, e]) => { const g = cramToRGB(res.line_after[e]); if (g) pal[+p] = g; });
    return pal;
  }

  function render() {
    const {res} = PROP, label = res.subround, P = el('div');
    const op = res.op === 'autofill' ? 'Auto-fill' : 'Derive family palette';
    P.appendChild(el('h3', null, op + ' → Line ' + res.line + ' · ' + label + ' only'));
    P.appendChild(el('div', 'dim', 'Applies to: ' + (res.family || res.key) + ' — every frame, facing and piece (' + res.frames + ' frames share this mapping) in ' + label +
      ' only. Other stages keep the game mapping. Colours are written to ' + label + '\'s own palette.'));
    P.appendChild(el('div', 'vitem WARN', 'Authored, pending native producer support: the current ROM still draws this family from the game mapping.'));
    if (res.candidates) {
      const c = el('div', 'lafacts'); c.appendChild(el('div', 'dim', 'Lines compared (Auto-fill picks one that fits, fewest new colours, closest colours):'));
      res.candidates.forEach(x => c.appendChild(el('div', 'vitem ' + (x.fits ? (x.line === res.line ? 'PASS' : 'INFO') : 'ERROR'),
        'Line ' + x.line + ': ' + (x.fits ? ('fits · ' + x.reused + ' reused + ' + x.added + ' new colours · mean ΔE ' + x.mean_de) : ('does not fit — ' + x.reason)))));
      P.appendChild(c);
    }
    const acc = res.accounting, prot = acc.protected;
    const L = el('div', 'lalines');
    L.appendChild(el('div', 'dim', 'Line ' + res.line + ' in ' + label + ' now (dimmed = protected)')); L.appendChild(swRow(res.line_before, null, prot));
    if (res.fits) { L.appendChild(el('div', 'dim', 'Line ' + res.line + ' after (outlined = new colour)')); L.appendChild(swRow(res.line_after, res.written, prot)); }
    P.appendChild(L);
    const s = res.summary;
    if (res.fits) {
      const f = el('div', 'lafacts');
      [['Colours (opaque pens, all frames)', s.pens], ['Reused existing colours', s.reused], ['New colours added', s.added],
       ['Pens keeping their arcade index', s.kept_index], ['Mean / worst ΔE00', s.mean_de + ' / ' + s.worst_de],
       ['Shade order', res.shade_order.preserved ? 'preserved' : 'inverted pairs ' + JSON.stringify(res.shade_order.inversions)],
       ['Entries reclaimed (only proven-absent readers)', (res.reclaimed || []).join(', ') || 'none']]
        .forEach(([k, v]) => { const r = el('div', 'fline'); r.appendChild(el('span', 'lbl', k)); r.appendChild(el('b', null, String(v))); f.appendChild(r); });
      P.appendChild(f);
    } else {
      const c = res.conflict || {};
      P.appendChild(el('div', 'vitem ERROR', 'Does not fit: ' + (c.reason || 'no room')));
      if (c.remaining_colours && c.remaining_colours.length) {
        P.appendChild(el('div', 'dim', 'Colours still needing an entry (' + c.remaining_colours.length + '):'));
        const rr = el('div', 'line laline'); c.remaining_colours.forEach(x => { const b = swBox(cramToRGB(x.cram)); b.appendChild(el('span', 'idx', 'i' + x.pen)); b.title = 'pen ' + x.pen + ' → ' + x.cram; rr.appendChild(b); }); P.appendChild(rr);
      }
      if (c.available_entries) P.appendChild(el('div', 'dim', 'Available entries on this line in ' + label + ': ' + (c.available_entries.join(', ') || 'none') + (c.reusable_pens && c.reusable_pens.length ? ' · pens with an identical existing colour: ' + c.reusable_pens.join(', ') : '')));
    }
    // mapping table (proposed)
    if (res.fits) {
      const T = el('div', 'labanks lpmap'); const h = el('div', 'labank labh lprow'); ['Pen', 'Arcade', 'Genesis', 'Entry', 'How', 'ΔE'].forEach(x => h.appendChild(el('span', null, x))); T.appendChild(h);
      res.pens.forEach(p => { const r = el('div', 'labank lprow');
        r.appendChild(el('span', null, 'i' + p.pen)); const a = el('span'); a.appendChild(swBox(p.arcade_rgb)); r.appendChild(a);
        const g = el('span'); g.appendChild(swBox(cramToRGB(p.cram))); g.appendChild(el('span', 'dim', ' ' + p.cram)); r.appendChild(g);
        r.appendChild(el('span', null, 'L' + res.line + ':' + p.entry)); r.appendChild(el('span', null, p.how + (p.same_index ? ' · same index' : '')));
        r.appendChild(el('span', 'dim', String(p.de))); T.appendChild(r); });
      P.appendChild(T);
    }
    // consumer accounting
    const A = el('details', 'lpacc'); A.open = !res.fits; A.appendChild(el('summary', null, 'Consumer accounting for Line ' + res.line + ' in ' + label + ' — ' + prot.filter(i => i).length + ' protected, ' + acc.available.length + ' available'));
    acc.entries.forEach(e => { if (!e.entry) return; const r = el('div', 'fline lpent ' + e.state);
      r.appendChild(el('b', null, e.entry + ' ')); r.appendChild(el('span', null, e.state + (e.word ? ' ' + e.word : '')));
      const why = e.protect.length ? e.protect : e.readers.map(x => x.name + ' — ' + x.why);  // proven-absent readers do not reserve
      r.appendChild(el('span', 'dim', ' ' + (why.join('; ') || 'no reader in this stage'))); A.appendChild(r); });
    A.appendChild(el('div', 'dim', 'Terrain: ' + acc.terrain_note + '.'));
    P.appendChild(A);
    // preview of the proposal (same server renderer as the family preview)
    const pal = res.fits ? previewPal(res) : null;
    if (pal) {
      const pv = el('div', 'lppv'); pv.appendChild(el('div', 'dim', 'Proposed Genesis preview (this frame):'));
      const im = new Image(); im.className = 'pimg lppimg'; im.src = '/api/render?usage=' + encodeURIComponent(U.usage_id) + '&target=' + encodeURIComponent(JSON.stringify(pal));
      im.onload = () => { const z = Math.max(1, Math.min(4, Math.floor(260 / Math.max(im.naturalWidth, im.naturalHeight)))); im.style.width = im.naturalWidth * z + 'px'; };
      pv.appendChild(im); P.appendChild(pv);
    }
    const pr = res.producer;
    if (res.fits) P.appendChild(el('div', 'vitem ' + (pr && pr.ok ? 'PASS' : 'ERROR'), pr && pr.ok ? 'Validated like a save; the production PC080SN consumer accepts the profile.' : 'The production consumer rejects this result: ' + (pr ? pr.error : '?')));
    const bar = el('div', 'actbar');
    const ap = el('button', 'act primary', 'Apply'); ap.id = 'lpapply'; ap.disabled = !res.fits || !(pr && pr.ok);
    ap.title = ap.disabled ? 'Nothing can be applied' : 'Apply colours and mapping as one Undo step'; ap.onclick = apply; bar.appendChild(ap);
    const cn = el('button', 'mini', 'Cancel'); cn.id = 'lpcancel'; cn.onclick = () => { PROP = null; box(el('div', 'dim', 'Proposal cancelled — nothing changed.')); $('#status').textContent = 'proposal cancelled (no changes)'; }; bar.appendChild(cn);
    P.appendChild(bar);
    box(P);
    $('#status').textContent = res.fits ? (op + ' → Line ' + res.line + ' (' + label + ' only): review the proposal, then Apply') : (op + ': does not fit — nothing changed');
  }

  function apply() {
    if (!PROP || !PROP.res.fits) return;
    if (PROP.token !== tok(PROP.req)) { PROP = null; box(el('div', 'vitem WARN', 'Proposal discarded: the selection or profile changed since it was planned. Nothing was changed.')); return; }
    const {res} = PROP;
    pushUndo();                                   // ONE Undo step for colours + mapping
    const keep = POL._v2; POL = res.profile; POL._v2 = keep; DIRTY = true;
    PROP = null;
    ACTIVE = res.line;
    afterChange(); renderPreviews(); relist();
    const s = res.summary;
    $('#status').textContent = res.subround + ' override: ' + (res.family || res.key) + ' → Line ' + res.line + ' (' + s.reused + ' reused, ' + s.added + ' new colours; every frame). Authored, pending native producer support — Save to keep it.';
    box(el('div', 'vitem PASS', 'Applied (one Undo step): ' + s.pens + ' colours on Line ' + res.line + ' in ' + res.subround + ' only — ' + s.reused + ' reused, ' + s.added + ' added. Pending native producer support.'));
  }

  // PROMT-ID-0341: per-line consumer accounting of the stage (Lines 0/1/3 + Layer B), corrected vs 0338
  const CLS = {player: 'Persistent player / weapon', presentation: 'Persistent presentation (HUD)', present: 'Confirmed actor',
    conditional: 'Conditional actor', absent: 'Proven absent (does not reserve)', unresolved: 'Unresolved actor (kept protected)',
    terrain_runtime: 'Terrain — current runtime assignment', terrain_authored: 'Terrain — authored mapping'};
  let ACC = null;
  async function explain() {
    const c = localSpriteCtx(); if (!c.id) return;
    box(el('div', 'dim', 'Accounting ' + c.label + ' palette consumers…'));
    const body = {profile_id: POL.profile_id, ctx: c.id}; if (DIRTY) body.working = POL;
    let res; try { const r = await fetch('/api/local_sprite/accounting', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
      res = await r.json(); if (!r.ok) throw new Error(res.error || ('HTTP ' + r.status)); }
    catch (e) { box(el('div', 'vitem ERROR', 'Accounting failed: ' + e.message)); return; }
    ACC = res; const P = el('div'); P.id = 'lpexplain';
    P.appendChild(el('h3', null, c.label + ' palette availability — who reads each entry'));
    const ev = res.evidence && res.evidence.identities || {};
    const fd = ev['enemy.flying_demon'];
    const dv = el('div', 'vitem ' + (fd ? 'PASS' : 'WARN')); dv.id = 'lpdemon';
    dv.textContent = 'Flying Demon in ' + res.subround + ': ' + (fd ? fd.status + ' — ' + fd.confidence + '. ' + fd.evidence.join(' · ') : 'no source evidence for this stage (manifest status kept, still protected)');
    P.appendChild(dv);
    ['enemy.large_bat', 'enemy.small_bat'].forEach(k => { if (ev[k]) P.appendChild(el('div', 'vitem INFO', k.replace('enemy.', '').replace('_', ' ') + ': ' + ev[k].status + ' (records ' + ev[k].records.join(', ') + ') — ' + ev[k].evidence.join(' · '))); });
    const tr = res.terrain_requirement;
    if (tr) P.appendChild(el('div', 'vitem ' + (tr.producer_consumes_authoring ? 'INFO' : 'WARN'), 'Terrain: ' + tr.status + '. Runtime: ' + tr.runtime_assignment + '. Requirement: ' +
      tr.usages + ' tile uses, ' + Object.keys(tr.banks).length + ' arcade banks, ' + tr.distinct_rgb + ' distinct colours (' + tr.distinct_bank_colours + ' bank colours) still need an authored palette.'));
    [0, 1, 3, 2].forEach(ln => {
      const a = res.lines[String(ln)]; if (!a) return;
      const sec = el('div', 'lpline'); sec.dataset.line = ln;
      sec.appendChild(el('h4', null, 'Line ' + ln + ': ' + a.available.length + ' available' + (ln === 2 ? ' (arcade Layer B — never a destination)' : '') +
        ' · 0338 accounting: ' + a.accounting_0338_available.length + ' available'));
      sec.appendChild(swRow(a.words, null, a.protected));
      const sum = el('div', 'dim'); sum.textContent = Object.entries(a.classes).map(([k, v]) => (CLS[k] || k) + ': entries ' + v.join(',')).join(' · ') || 'no readers'; sec.appendChild(sum);
      sec.appendChild(el('div', 'dim', 'Terrain: ' + a.terrain_note + '.'));
      // PROMT-ID-0342: the same accounting as Layer A (terrain) operations see it
      if (ln !== 2 && a.terrain_ops) { const t = a.terrain_ops, lo = el('div', 'dim laops'); lo.dataset.line = ln;
        lo.textContent = 'Layer A operations on Line ' + ln + ': reserved by sprites that can appear here: ' + (t.sprite_reserved.join(',') || 'none') +
          ' · proven-absent readers only (not reserved): ' + (t.absent_only.join(',') || 'none') + ' · authored terrain: ' + (t.authored.join(',') || 'none') +
          (t.runtime_fallback.length ? ' · runtime fallback ' + t.runtime_fallback.join(',') + ' (replaced by Layer A authoring; protected from sprite operations)' : '');
        sec.appendChild(lo); }
      const det = el('details'); det.appendChild(el('summary', null, 'Entry-by-entry explanation'));
      a.entries.forEach(e => { if (!e.entry) return; const r = el('div', 'fline lpent ' + e.state);
        r.appendChild(el('b', null, e.entry + ' ')); r.appendChild(el('span', null, e.state + (e.word ? ' ' + e.word : '')));
        r.appendChild(el('span', 'dim', ' ' + (e.readers.map(x => (CLS[x.class] || x.class) + ': ' + x.name + (x.manifest_status && x.status !== x.manifest_status ? ' [manifest ' + x.manifest_status + ' → ' + x.status + ']' : '')).join('; ') || 'no reader in this stage')));
        det.appendChild(r); });
      sec.appendChild(det); P.appendChild(sec);
    });
    box(P);
    $('#status').textContent = c.label + ' palette availability: Line 0 ' + res.lines['0'].available.length + ', Line 1 ' + res.lines['1'].available.length + ', Line 3 ' + res.lines['3'].available.length + ' entries available';
  }

  window.LPOP = {populate, apply, explain, get proposal() { return PROP; }, get busy() { return BUSY; }, get accounting() { return ACC; }};
})();
