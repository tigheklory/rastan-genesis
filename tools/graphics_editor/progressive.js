/* PROMT-ID-0287 — Progressive Palette Composer controls for palette-profile/v2.
 * All resolution, validation and edit planning happen on the server through the shared resolver
 * tools/graphics_editor/profile_resolution.py; this file only selects, displays and requests.
 * The selected original sunset row / animation state is an AUTHORING PREVIEW selector, not a
 * gameplay timing mechanism.  Automatic operations are disabled for v2 (server-enforced). */
(function () {
  'use strict';
  const S = {scene: null, geo: null, row: null, state: 'initializer', slot: null, binding: null,
             summary: null, res: null, plan: null, zoom: 4};
  const LVL = [0, 36, 73, 109, 146, 182, 219, 255];
  const hex4 = w => '0x' + (w >>> 0).toString(16).toUpperCase().padStart(4, '0');
  const rgbOf = w => { const n = parseInt(w, 16); return [LVL[(n >> 1) & 7], LVL[(n >> 5) & 7], LVL[(n >> 9) & 7]]; };
  const esc = s => String(s).replace(/[<>&"]/g, c => ({'<': '&lt;', '>': '&gt;', '&': '&amp;', '"': '&quot;'}[c]));
  const v2 = () => typeof isV2 === 'function' && isV2();

  async function call(path, params, extra) {
    const body = Object.assign({profile_id: POL.profile_id, params: params || {}}, extra || {});
    if (typeof DIRTY !== 'undefined' && DIRTY) body.working = POL;      // previews follow unsaved edits
    const r = await fetch(path, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
    const d = await r.json();
    if (!r.ok) throw new Error(d.error || ('HTTP ' + r.status));
    return d;
  }
  const params = () => ({scene: S.scene, geo: S.geo, sunset: S.row, state: S.state});

  function badgeFor(slot, sd) {
    if (sd.owner && sd.owner !== 'static') return ['writer:' + sd.owner, 'PARTIAL'];
    const L = sd.layer || '';
    if (L.startsWith('sunset:') || L.startsWith('animation:')) return ['event ' + L, 'PARTIAL'];
    if (L.startsWith('geography:')) return sd.shared ? ['shared @' + sd.shared, 'PROVEN'] : ['static local', 'OTHER'];
    if (L.startsWith('inherit:')) return ['donor ' + L.slice(8), 'OTHER'];
    if (L === 'unset-transparent-default') return ['unset default', 'UNKNOWN'];
    return ['legacy ' + L, 'UNKNOWN'];
  }
  function unresolvedSlot(sd) {
    return (sd.consumers || []).some(c => {
      const b = S.res && S.res.bindings[c.binding];
      return b && (b.status === 'provisional' || b.status === 'unknown');
    });
  }

  // ------------------------------------------------------------------ left list
  async function renderList(L) {
    if (!POL || !v2()) {
      ensureCenter();
      $('#props').replaceChildren();
      L.appendChild(el('div', 'dim', 'Progressive editing is available for palette-profile/v2 profiles only. ' +
        'Legacy Test / Test 2.0 profiles keep their existing editor and are never migrated.'));
      return;
    }
    renderScopeBar();
    if (!S.summary) {
      try { S.summary = await call('/api/progressive/scenes', {}); }
      catch (e) { L.appendChild(el('div', 'dim', 'progressive scenes unavailable: ' + e.message)); return; }
    }
    const scenes = Object.keys(S.summary.scenes).sort();
    if (!S.scene || !scenes.includes(S.scene)) S.scene = scenes[0] || null;
    const ss = el('select'); scenes.forEach(s => { const o = el('option', null, s); o.value = s; ss.appendChild(o); });
    ss.value = S.scene; ss.onchange = () => { S.scene = ss.value; S.geo = null; L.innerHTML = ''; renderList(L); };
    L.appendChild(el('div', 'dim', 'Progressive scene (purpose ' + S.summary.purpose + ')')); L.appendChild(ss);
    if (!S.scene) return;
    const sc = S.summary.scenes[S.scene];
    L.appendChild(el('div', 'dim', 'Geographies — original semantic owner configurations'));
    Object.entries(sc.geographies).forEach(([gid, g]) => {
      const r = el('div', 'row' + (gid === S.geo ? ' sel' : ''));
      r.appendChild(el('span', null, gid));
      if (g.sunset_rows.length) r.appendChild(el('span', 'badge OTHER', 'sunset ' + g.sunset_rows.join('/')));
      const owners = [...new Set(Object.values(g.leases).filter(o => o !== 'sunset'))];
      owners.forEach(o => r.appendChild(el('span', 'badge PARTIAL', o)));
      r.appendChild(el('span', 'badge ' + (g.activation.status === 'proved' ? 'PROVEN' : 'UNKNOWN'), g.activation.status));
      r.onclick = () => { selectGeo(gid); [...L.querySelectorAll('.row')].forEach(x => x.classList.toggle('sel', x === r)); };
      L.appendChild(r);
    });
    if (S.geo && sc.geographies[S.geo]) refresh();
    else selectGeo(Object.keys(sc.geographies)[0]);
  }

  function selectGeo(gid) {
    const g = S.summary.scenes[S.scene].geographies[gid];
    S.geo = gid;
    if (!g.sunset_rows.includes(S.row)) S.row = g.sunset_rows.length ? g.sunset_rows[0] : null;
    if (!g.states.includes(S.state)) S.state = 'initializer';
    S.slot = null; S.binding = null; S.plan = null;
    $('#props').replaceChildren();
    refresh();
  }

  function renderScope(bar) {
    const context = [S.scene, S.geo].filter(Boolean).join(' · ');
    bar.textContent = 'EDITING SCOPE · ' + (context || 'Progressive palette');
    bar.title = 'Palette and mapping edits apply to the progressive scope selected here.';
  }

  // ------------------------------------------------------------------ center: configuration view
  async function refresh() {
    if (!S.scene || !S.geo) return;
    renderScopeBar();
    const C = $('#center'); window._layerActive = true;
    const profile = POL;
    const requested = params();
    const current = () => TAB === 'progressive' && POL === profile &&
      Object.entries(requested).every(([key, value]) => params()[key] === value);
    Q.gen++; Q.jobs = [];                                  // drop previews of the previous selection
    C.innerHTML = '<div class="dim">resolving ' + esc(S.geo) + '…</div>';
    let resolved;
    try { resolved = await call('/api/progressive/resolve', requested); }
    catch (e) {
      if (current()) C.replaceChildren(el('div', 'mono', 'RESOLUTION FAILED: ' + e.message));
      return;
    }
    if (!current()) return;
    S.res = resolved;
    C.innerHTML = '';
    const sc = S.summary.scenes[S.scene], g = sc.geographies[S.geo];
    const bar = el('div', 'scopebar');
    if (g.sunset_rows.length) {
      bar.appendChild(el('span', null, 'Original sunset row (bank-9 reload): '));
      const rs = el('select'); g.sunset_rows.forEach(x => { const o = el('option', null, 'row ' + x); o.value = x; rs.appendChild(o); });
      rs.value = S.row; rs.onchange = () => { S.row = rs.value; refresh(); }; bar.appendChild(rs);
    } else bar.appendChild(el('span', 'dim', 'no sunset valuation in this geography · '));
    bar.appendChild(el('span', null, '  Original animation state: '));
    const st = el('select'); g.states.forEach(x => { const o = el('option', null, x); o.value = x; st.appendChild(o); });
    st.value = S.state; st.onchange = () => { S.state = st.value; refresh(); }; bar.appendChild(st);
    bar.appendChild(el('span', 'dim', '  (authoring preview of original events — not a gameplay timer)'));
    C.appendChild(bar);
    C.appendChild(el('div', 'dim', 'Activation: ' + g.activation.event + ' ' + JSON.stringify(g.activation.match) + ' — ' +
      g.activation.status + ' · rows SHA ' + S.res.cram_sha256.slice(0, 12)));
    renderPalette(C);
    renderWarnings(C, sc);
    renderBindings(C);
    renderSprites(C, sc);
    if (S.slot) showSlot();
    else if (S.binding && S.res.bindings[S.binding]) showBinding();
  }

  function renderPalette(C) {
    C.appendChild(el('h3', null, 'Effective L0–L3 (resolved for this geography / row / state)'));
    const sc = S.summary.scenes[S.scene];
    const palette = el('div', 'progressive-palette');
    for (let line = 0; line < 4; line++) {
      const row = el('div', 'progressive-palette-row');
      const prot = sc.policy.auto_protected_lines.includes(line);
      const lab = el('div', 'dim', 'L' + line + (line === sc.policy.player_line ? ' player' : '') + (prot ? ' 🔒auto' : '') +
        (sc.inherit_lines[String(line)] ? ' linked' : ''));
      row.appendChild(lab);
      for (let i = 0; i < 16; i++) {
        const slot = line + '/' + i, sd = S.res.slots[slot];
        const b = swBox(sd.rgb8, slot === S.slot ? 'picked' : '');
        b.title = slot + ' ' + sd.word + ' · ' + badgeFor(slot, sd)[0] + (sd.consumers.length ? ' · ' + sd.consumers.length + ' consumer(s)' : '');
        const ix = el('span', 'idx', String(i)); b.appendChild(ix);
        if (sd.owner !== 'static') { const a = el('span', 'anim', '⟳'); b.appendChild(a); b.classList.add('animidx'); }
        if (unresolvedSlot(sd)) { const t = el('span', 'objtag', '?'); b.appendChild(t); }
        b.onclick = () => { S.slot = slot; S.binding = null; S.plan = null; showSlot(); [...C.querySelectorAll('.sw.picked')].forEach(x => x.classList.remove('picked')); b.classList.add('picked'); };
        row.appendChild(b);
      }
      palette.appendChild(row);
    }
    C.appendChild(palette);
    C.appendChild(el('div', 'dim', 'Badges (hover/select): shared @id · static local · donor (linked R1 context) · writer:<original owner> · ⟳ = runtime-owned slot · ? = provisional/unknown consumer.'));
  }

  function renderWarnings(C, sc) {
    const box = el('div', 'mono'); const lines = [];
    (S.res.notes || []).forEach(n => lines.push('⚠ ' + n));
    (S.res.visible_duplicates || []).forEach(d => lines.push('visible CRAM convergence ' + d.word + ' at ' + d.slots.join(', ') +
      ' — distinct destination indices retained (no merge)'));
    sc.coverage.forEach(c => lines.push('coverage ' + c.status.toUpperCase() + ' ' + c.id + ': ' + c.detail));
    Object.entries(sc.pending_allocations).forEach(([k, p]) => lines.push('pending ' + k + ': ' + p.status + ', preferred ' +
      p.preferred_highlight + ', destination ' + (p.destination || 'UNRESOLVED (no CRAM published)') + ', exception ' + p.exception));
    Object.entries(sc.provisional_bindings).forEach(([u, b]) => lines.push('provisional binding ' + u + ' → ' + b));
    if (S.summary.purpose !== 'production') lines.push('profile purpose = ' + S.summary.purpose + ' (cannot run production export)');
    box.textContent = lines.join('\n') || 'no warnings';
    C.appendChild(el('h3', null, 'Coverage, ownership and provisional-decision warnings')); C.appendChild(box);
  }

  // Preview render queue: bounded concurrency, and requests belonging to a superseded selection
  // (geography / row / state changed) are dropped instead of piling up on the server.
  const Q = {jobs: [], busy: 0, gen: 0, max: 4};
  function pump() {
    while (Q.busy < Q.max && Q.jobs.length) {
      const job = Q.jobs.shift();
      if (job.gen !== Q.gen) continue;
      Q.busy++;
      call('/api/progressive/render', job.p)
        .then(d => { if (job.gen === Q.gen) job.im.src = 'data:image/png;base64,' + d.png_base64; })
        .catch(e => { job.im.alt = 'render failed: ' + e.message; job.im.title += ' — render failed: ' + e.message; })
        .finally(() => { Q.busy--; pump(); });
    }
  }
  function imgFor(kind, id, z) {
    const im = el('img'); im.style.imageRendering = 'pixelated'; im.style.margin = '2px'; im.title = id;
    const p = Object.assign(params(), {z: z || S.zoom}); p[kind] = id;
    Q.jobs.push({im, p, gen: Q.gen}); pump();
    return im;
  }

  function renderBindings(C) {
    C.appendChild(el('h3', null, 'Source → native mappings in this configuration (effective palette previews)'));
    const wrap = el('div');
    Object.entries(S.res.assignments).sort().forEach(([use, bid]) => {
      const b = S.res.bindings[bid];
      const r = el('div', 'row' + (bid === S.binding ? ' sel' : ''));
      r.appendChild(imgFor('binding', bid, 3));
      r.appendChild(el('span', null, ' ' + use + ' → L' + b.line + ' '));
      r.appendChild(el('span', 'badge ' + (b.status === 'decided' || b.status === 'proven' ? 'PROVEN' : 'UNKNOWN'), b.status));
      if (b.exception) r.appendChild(el('span', 'badge PARTIAL', 'exception ' + b.exception));
      if (b.equivalence) r.appendChild(el('span', 'badge OTHER', 'equivalence ' + JSON.stringify(b.equivalence.pairs) + ' ' + b.equivalence.confidence));
      r.onclick = () => { S.binding = bid; S.slot = null; S.plan = null; showBinding(); };
      wrap.appendChild(r);
    });
    C.appendChild(wrap);
  }

  function renderSprites(C, sc) {
    if (!sc.sprite_usages.length) return;
    C.appendChild(el('h3', null, 'Sprite usages (' + sc.sprite_usage_kind + ') rendered with this configuration'));
    const w = el('div'); w.style.display = 'flex'; w.style.flexWrap = 'wrap';
    sc.sprite_usages.forEach(u => { const f = el('div'); f.style.margin = '4px'; f.appendChild(imgFor('usage', u, 3)); f.appendChild(el('div', 'dim', u)); w.appendChild(f); });
    C.appendChild(w);
  }

  // ------------------------------------------------------------------ right panel: slot editing
  function colorEditor(P, word, onChange) {
    const wrap = el('div'); const inp = el('input'); inp.value = word; inp.size = 8;
    const n = parseInt(word, 16); const comps = [(n >> 1) & 7, (n >> 5) & 7, (n >> 9) & 7];
    const sw = swBox(rgbOf(word));
    const sels = ['R', 'G', 'B'].map((nm, k) => { const s = el('select'); for (let v = 0; v < 8; v++) { const o = el('option', null, nm + v); o.value = v; s.appendChild(o); } s.value = comps[k]; return s; });
    const sync = w => {
      inp.value = w; sw.style.background = 'rgb(' + rgbOf(w).join(',') + ')';
      const v = parseInt(w, 16);
      if (!Number.isNaN(v)) { sels[0].value = (v >> 1) & 7; sels[1].value = (v >> 5) & 7; sels[2].value = (v >> 9) & 7; }
      onChange(w);
    };
    sels.forEach(s => s.onchange = () => sync(hex4((sels[2].value << 9) | (sels[1].value << 5) | (sels[0].value << 1))));
    inp.onchange = () => sync(inp.value.trim().toUpperCase().replace(/^0X/, '0x'));
    wrap.appendChild(sw); wrap.appendChild(inp); sels.forEach(s => wrap.appendChild(s)); P.appendChild(wrap);
    onChange(word);
  }

  async function showSlot() {
    const P = $('#props'); P.innerHTML = '';
    const sd = S.res.slots[S.slot], line = +S.slot.split('/')[0];
    const sc = S.summary.scenes[S.scene];
    P.appendChild(el('div', 'mono', 'SLOT ' + S.slot + '  ' + sd.word + '\nlayer ' + sd.layer + '\nowner ' + sd.owner +
      (sd.shared ? '\nshared @' + sd.shared : '') + '\nauto-protected ' + sd.auto_protected + ' · manual-editable ' + sd.manual_editable +
      '\nconsumers: ' + (sd.consumers.map(c => c.use + ' pen ' + c.pen + ' (' + c.family + ')').join(', ') || 'none in this configuration')));
    let sub = null;
    try { sub = await call('/api/progressive/subscribers', Object.assign(params(), {slot: S.slot})); } catch (e) { sub = null; }
    if (sub) {
      const t = [];
      if (sub.shared_id) t.push('shared @' + sub.shared_id + ' subscribers (' + sub.subscribers.length + '): ' +
        sub.subscribers.map(s => s.geography + '/' + s.layer + '/' + s.slot).join(', '));
      if (sub.donor_chain) t.push('linked donor chain: ' + sub.donor_chain.join(' → ') + '\nlinked scopes: ' +
        sub.donor_subscribers.map(s => s.scene).join(', '));
      P.appendChild(el('div', 'mono', t.join('\n') || 'no shared/donor subscribers'));
    }
    if (S.slot === '0/0') { P.appendChild(el('div', 'dim', 'L0:0 is fixed black (backdrop invariant).')); return; }
    const targets = [];
    const leased = sd.owner !== 'static';
    const inherited = !!sc.inherit_lines[String(line)];
    if (leased) {
      const L = sd.layer || '';
      if ((L.startsWith('sunset:') && S.row != null) || (L.startsWith('animation:') && S.state !== 'initializer'))
        targets.push(['event', 'Original event colour (' + sd.owner + ', ' + (L.startsWith('sunset:') ? 'row ' + S.row : S.state) + ')']);
    } else if (inherited) {
      targets.push(['donor', 'Linked donor context ' + sc.inherit_lines[String(line)].slice(-1)[0] + ' (propagates to linked scopes)']);
    } else {
      if (sd.shared) targets.push(['shared', 'Shared colour @' + sd.shared + ' (all subscribers)']);
      targets.push(['local', 'This geography only (local static override)']);
    }
    if (!targets.length) { P.appendChild(el('div', 'dim', 'This slot is owned by an original runtime writer; select the writing sunset row or animation state to edit its authored event colour.')); return; }
    const tsel = el('select'); targets.forEach(([k, label]) => { const o = el('option', null, label); o.value = k; tsel.appendChild(o); });
    P.appendChild(el('div', 'dim', 'Edit target')); P.appendChild(tsel);
    let value = sd.word; colorEditor(P, sd.word, w => { value = w; });
    const out = el('div', 'mono'); out.textContent = 'Preview shows the complete write set and every affected subscriber before you apply.';
    const edit = () => ({operation: 'manual', kind: tsel.value, scene: S.scene, geography: S.geo, slot: S.slot, value,
                         sunset: S.row, state: S.state});
    mkbtn(P, 'Preview edit', async () => {
      try { S.plan = await call('/api/progressive/edit', {}, {edit: edit(), commit: false}); showPlan(out, S.plan); }
      catch (e) { S.plan = null; out.textContent = 'REJECTED: ' + e.message; }
    });
    mkbtn(P, 'Apply', async () => {   // always re-planned server-side against the current working copy
      try { applyPlan(await call('/api/progressive/edit', {}, {edit: edit(), commit: false})); }
      catch (e) { out.textContent = 'REJECTED: ' + e.message; }
    });
    const geoTpl = (POL.progressive.scenes[S.scene].geographies[S.geo].tpl || {})[S.slot];
    if (geoTpl !== undefined && !String(geoTpl).startsWith('@')) {
      const cands = Object.keys(POL.progressive.shared_colors).filter(k => k.includes('.' + S.slot.replace('/', '.') + '.'));
      const rsel = el('select'); const o0 = el('option', null, 'remove local override'); o0.value = ''; rsel.appendChild(o0);
      cands.forEach(k => { const o = el('option', null, 'reinstate @' + k + ' (' + POL.progressive.shared_colors[k] + ')'); o.value = k; rsel.appendChild(o); });
      P.appendChild(el('div', 'dim', 'Local override reset')); P.appendChild(rsel);
      mkbtn(P, 'Reset override', async () => {
        try { applyPlan(await call('/api/progressive/edit', {}, {edit: {operation: 'manual', kind: 'reset', scene: S.scene,
          geography: S.geo, slot: S.slot, shared_id: rsel.value || undefined}, commit: false})); }
        catch (e) { out.textContent = 'REJECTED: ' + e.message; }
      });
    }
    P.appendChild(out);
  }

  function showPlan(out, plan) {
    const geos = [...new Set(plan.write_set.map(c => c.geography + (c.sunset ? '/row' + c.sunset : '') + '/' + c.state))];
    out.textContent = 'write set: ' + plan.write_set_size + ' effective change(s) across ' + geos.length + ' configuration(s)\n' +
      geos.slice(0, 40).join(', ') + (geos.length > 40 ? ' …' : '') +
      '\nsubscribers: ' + (plan.subscribers.map(s => (s.geography || s.scene) + (s.layer ? '/' + s.layer : '') + (s.slot ? '/' + s.slot : '')).join(', ') || '—') +
      '\nconsumers: ' + (plan.consumers.map(c => c.use + ' pens ' + c.source_pens.join(',')).join('; ') || '—') +
      '\nbinding changes: ' + plan.binding_changes.length +
      (plan.visible_duplicates.length ? '\nvisible duplicates (flag only, no index merge): ' + plan.visible_duplicates.map(d => d.word + '@' + d.slots.join('/')).join('; ') : '') +
      (plan.notes.length ? '\nnotes: ' + plan.notes.join('; ') : '');
  }

  function applyPlan(plan) {
    pushUndo();
    const keep = POL._v2;
    POL = plan.profile; POL._v2 = keep;
    afterChange(true);
    $('#status').textContent = 'applied: ' + plan.write_set_size + ' effective change(s) — Save to publish';
    S.plan = null; refresh();
  }

  // ------------------------------------------------------------------ right panel: mapping editing
  function showBinding() {
    const P = $('#props'); P.innerHTML = '';
    const bid = S.binding, b = S.res.bindings[bid];
    P.appendChild(el('div', 'mono', 'BINDING ' + bid + '\nuse ' + b.use + ' · ' + b.family + ' · code ' + b.source_code +
      ' bank ' + b.source_bank + ' · status ' + b.status + '\npayload ' + b.payload.slice(0, 16) + '…' +
      (b.exception ? '\nexception ' + b.exception : '') + (b.source_decision ? '\nprovisional reuse of ' + b.source_decision : '')));
    P.appendChild(imgFor('binding', bid, 8));
    const player = /^(player|weapon)\./.test(b.use);
    const lsel = el('select'); [0, 1, 2, 3].forEach(l => { const o = el('option', null, 'L' + l); o.value = l; lsel.appendChild(o); });
    lsel.value = b.line; lsel.disabled = player;
    P.appendChild(el('div', 'dim', player ? 'Rastan / carried equipment: pinned to L0' : 'Palette line')); P.appendChild(lsel);
    const tbl = el('table'); const im = Object.assign({}, b.index_map); const sels = {};
    const pens = [...b.transparent_pens, ...b.opaque_pens].sort((x, y) => x - y);
    pens.forEach(p => {
      const tr = el('tr'); tr.appendChild(el('td', null, 'pen ' + p + (b.transparent_pens.includes(p) ? ' (transparent)' : '')));
      const s = el('select'); for (let i = 0; i < 16; i++) { const o = el('option', null, String(i)); o.value = i; s.appendChild(o); }
      s.value = im[String(p)] != null ? im[String(p)] : 0; s.disabled = b.transparent_pens.includes(p); sels[p] = s;
      const td = el('td'); td.appendChild(s); tr.appendChild(td);
      const word = S.res.words[(+lsel.value) * 16 + (+s.value)];
      const tdc = el('td'); tdc.appendChild(swBox(rgbOf(word))); tr.appendChild(tdc); tbl.appendChild(tr);
    });
    P.appendChild(tbl);
    const tgt = el('select'); [['local', 'This geography only (new binding, others unchanged)'], ['shared', 'Shared binding (every geography using it)']]
      .forEach(([k, t]) => { const o = el('option', null, t); o.value = k; tgt.appendChild(o); });
    P.appendChild(el('div', 'dim', 'Mapping edit target')); P.appendChild(tgt);
    const out = el('div', 'mono'); out.textContent = 'Mapping edits regenerate the indexed payload offline; colour edits never touch pen indices.';
    const edit = () => { const m = {}; pens.forEach(p => m[p] = +sels[p].value);
      return {operation: 'manual', kind: 'mapping', scene: S.scene, geography: S.geo, binding: bid, index_map: m,
              line: +lsel.value, mapping_target: tgt.value}; };
    mkbtn(P, 'Preview mapping edit', async () => {
      try { const plan = await call('/api/progressive/edit', {}, {edit: edit(), commit: false}); showPlan(out, plan); }
      catch (e) { out.textContent = 'REJECTED: ' + e.message; }
    });
    mkbtn(P, 'Apply mapping edit', async () => {
      try { applyPlan(await call('/api/progressive/edit', {}, {edit: edit(), commit: false})); }
      catch (e) { out.textContent = 'REJECTED: ' + e.message; }
    });
    P.appendChild(out);
  }

  window.PROG = {
    renderList,
    renderScope,
    onProfile(pol, keepSel) { S.summary = null; if (!keepSel) { S.scene = null; S.geo = null; S.res = null; } if (typeof TAB !== 'undefined' && TAB === 'progressive') {
      renderList(Object.assign($('#list'), {innerHTML: ''})); } },
    onSaved() { S.summary = null; },
    state: S,
  };
})();
