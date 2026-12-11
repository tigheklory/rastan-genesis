# PROMT-ID-0311 — Palette Composer backup and visual/usability pass

Andy · 2026-12-09 · Tooling only: no ROM build, no change to profiles, production palette data or the server.
Continuation of 0308/0309; base commit 9446e18e (Build 606) plus the uncommitted worktree.

## 1. Backup

- Location: `/home/tighe/rastan-backups/palette_composer_0311_20261209_130411/` (outside the repo, new folder,
  no earlier backup touched).
- `palette_composer_0311.tar.gz`, 54 MB, 1,018 files. Covers `tools/graphics_editor/` (frontend, server,
  resolvers, verifiers), `tools/graphics_optimizer/`, `analysis/graphics_optimizer/` (all profiles in
  `editor_policy/`, corpora, oracle), `analysis/actor_decompilation/`, `specs/`, `build/regions/`,
  `build/palette_export/`.
- Alongside: `SHA256SUMS.txt` (per file), `uncommitted_diff.patch`, `git_status_at_backup.txt`, `git_head.txt`,
  `python_version.txt`, `RESTORE.md` (exact procedure).
- Verified: extracted to a scratch directory, `sha256sum -c` passed for all 1,018 files, and the restored copy
  started and served `/`, `/app.js`, `/api/profiles` and `/api/oracle` (16.7 MB) with HTTP 200.
- Dependencies: Python 3 standard library only; start with `bash tools/graphics_editor/run.sh [port]`.

Restore just the editor UI (leaves newer profiles and production data alone):

    cd /home/tighe/projects/rastan-genesis
    tar -xzf /home/tighe/rastan-backups/palette_composer_0311_20261209_130411/palette_composer_0311.tar.gz \
        tools/graphics_editor/index.html tools/graphics_editor/app.js tools/graphics_editor/progressive.js \
        tools/graphics_editor/style.css tools/graphics_editor/server.py

A full restore goes into a separate directory (see `RESTORE.md`), never over a newer worktree.

0308/0309: no Palette Composer files or log entries carrying those prompt IDs exist in the repo or the
worktree (the only `0308`/`0309` documents are the unrelated Build 0308/0309 residency work). The backup
therefore captures the editor exactly as it stood after 0307, together with Cody's uncommitted
`gen_reindexed_pc090oj.py` change. The family-level scope authoring (whole game → round → subround → segment
→ exceptions) that 0309 describes is not implemented anywhere yet; this pass did not add it.

## 2. What changed in the interface

Files: `index.html`, `style.css`, `app.js`, `progressive.js` (display-only edits; every editing path,
endpoint and data structure is unchanged), `verify_progressive_browser.py` (one check generalized),
new `capture_composer_ui.py`.

Layout
- Toolbar on one row: profile selector with a plain **Read-only / Editable** chip, Undo/Redo, Save (green),
  Reload, status, new-profile name + **Create editable copy**, **Technical details** toggle, Help (?).
  At ≤1500 px the brand text and version shrink so the toolbar still fits 1280 px.
- Scope bar: one line — "Editing Round 1 / Phase 1 · 5 local color overrides".
- Stage bar replaces the 18-button grid and the environment table: compact stage buttons grouped by round
  (status colour kept as the left edge; unconverted stages dimmed), then **Area** buttons (Outdoor, Cave S4…)
  that load that background. The old table (records, scene keys, decision IDs) lives under Technical details,
  height-capped and scrollable.
- Three panes with draggable dividers (pointer drag, Left/Right arrow keys, Shift for bigger steps,
  double-click to reset; widths persist in localStorage). Asset list, editor and palette scroll independently.
- Right pane: the Genesis palette is pinned (sticky) at the top, so it stays reachable while the selection
  panel scrolls. Lines lay out 16 across when the pane is ≥640 px wide, otherwise 8×2, never shrinking swatches.

Controls and type
- Base text 14 px; buttons/selects 36 px high (secondary 30 px); palette and source swatches 32–36 px.
- Distinct hover, selected (amber ring / left bar), focused (blue focus ring), disabled and active states.
- Rows, tile cards, swatches and line labels are keyboard-focusable and activate with Enter/Space;
  Ctrl+Z / Ctrl+Y undo and redo.

Graphics first
- Sprite list rows show the actual ROM-decoded sprite (`/api/render`, the same renderer as the large preview)
  at the largest integer scale that fits 62 px, the readable family name, the stage for per-stage variants
  (e.g. "Green Sword Knight family · R3-S2"), the human alias when one exists, frame/colour counts and mapping
  status. The whole row is clickable.
- Selected sprite: Arcade and Genesis previews side by side at the top of the editor, nearest-neighbour,
  integer "Fit" zoom sized to the pane (1×/2×/4×/8×/± still available). Clicking a Genesis pixel still selects
  its palette entry. Source colours and the source→Genesis mapping table follow below.
- Layer A tile library: denser thumbnail grid (default 6× tiles; 4/6/8/12/16×), whole card clickable,
  pattern IDs only on hover or with Technical details.
- Tile editing: Arcade vs Genesis at 24×, palette variants, and "Uses of this tile" rows with a thumbnail and
  "Palette 0x004 · records 1, 2, 7… · 4 colors" instead of raw usage IDs.
- Stage map: "Fit" integer zoom plus 1–4×; tile click opens the tile editor as before.
- Progressive (Test 3.0): sprite usages render in a card grid with readable names; mapping thumbnails 4×.

Clutter moved behind **Technical details** (off by default, remembered)
- Context IDs, profile schema/revision hash, stage environment table and decision IDs, footer counts,
  joined-model/identity/consumption badges, legacy-mapping banner, scene-occupancy panel, CRAM line-ownership
  panel, Layer-A corpus counts, pattern IDs and hashes, tile inspector addresses, Lab/OKLab readouts,
  coverage/ownership/provisional listings in Progressive, binding payload hashes, routine PASS checks.
- Still visible: real errors and conflicts, in plain language ("3 sprite color pairs that must stay distinct now
  share one entry", "Line 1 has 17 colors — only 15 fit"); Progressive resolver notes; a short notice when a
  stage's sprite list may be incomplete; the Round-2+ base-palette caveat.
- The "Authoring / Research" switch is now **This stage / All sprites**, so unmapped and unresolved sprites
  stay browsable.

## 3. Verification

Platform: headless Google Chrome on the Windows host, driving the real UI served from WSL against a disposable
copy of `editor_policy/` (no real profile can be written).

- `verify_progressive_browser.py`: **PASS 15/15** after the change (v2 load, geography/row/state selection,
  tile and sprite previews, shared/local/donor colour edits, mapping edit with regenerated payload, undo/redo,
  Save→Reload persistence, legacy Test 2.0 loading, narrow-viewport swatch reachability). Check 15 previously
  required swatches to be exactly 30 px; it now checks they are not shrunk below their styled size (≥30 px).
- `node verify_r2s3_mapping.js`: PASS 9/9.
- `verify_progressive_editor_roundtrip.py`: 24/25. The failing check (#17) is in the exporter, not the UI:
  `PROGRESSIVE_EXPORT_FAIL: provenance[specs/palette_decisions.json]: input fingerprint mismatch (stale
  evidence)`. Neither the server nor the exporter was modified in this task; the recorded results file it
  rewrote was restored to its committed version.

Screenshots (actual decoded Rastan graphics, Test 3.0 profile, R1-S1 Outdoor, Lizardman / Layer-A tile):
`analysis/graphics_optimizer/palette_composer_ui_0311/{before,after}/<W>x<H>_<NN>_<view>.png` for 1920×1080,
1600×900 and 1280×720 — 01 sprite browse, 02 sprite selected, 03 tile browse, 04 tile selected, 05 stage map,
06/07 technical details on (after only — the old UI had no toggle, so its 01–05 are the "on" state),
08 Progressive. Regenerate with `python3 tools/graphics_editor/capture_composer_ui.py --label <name>
[--sizes 1920x1080,...]`.

## 4. Remaining usability issues

- The six per-round castle "Green Sword Knight" variants (R1-S2…R6-S2) appear in the R1-S1 list because the
  joined model marks them not proven absent; the list now names each stage, but filtering them is an
  authority question, not a UI one.
- Header status text persists across tabs (e.g. "pick an editable Genesis entry…" after leaving Layer A).
- Progressive still offers separate Scene and Area selection from the stage bar (which is hidden there), so the
  legacy and progressive views do not yet share one selection model; there is no family-level
  (game/round/subround/segment/exception) scope editor.
- Progressive mapping rows still use binding keys (`A/0020/003 → L2`) as names; sprite usages there are not
  clickable.
- Source-colour properties still show ΔE wording ("CLOSEST ΔE in LINE 1") rather than plain language.
- At 1280 px the Area buttons wrap to a second row of the stage bar.

## 5. Recommended next assignment

One shared selection model: a single Stage → Area → scope picker that drives both the legacy sprite/tile
editor and the Progressive (Test 3.0) view, with the 0309 family-level scope levels (whole game, round,
subround, segment, individual exception) shown as an explicit inheritance breadcrumb with override markers.
That removes the competing selectors and is the prerequisite for authoring unmapped sprites in Test 3.0.

OPEN-006 remains open. KNOWN_FINDINGS: no entry (tooling-only change, no system-behavior finding).
