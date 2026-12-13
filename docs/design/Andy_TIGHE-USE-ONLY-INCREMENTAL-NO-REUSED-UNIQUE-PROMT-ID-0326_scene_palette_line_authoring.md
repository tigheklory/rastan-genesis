# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0326: scene palette line authoring

**Agent:** Andy · **Date:** 2026-12-11 · **Editor:** Palette Composer v0.11.0 → **v0.12.0**
**Baseline:** HEAD `eae76815`, Build 0607, production profile Test 3.0 · **Build produced:** NO · **ROM:** N/A
**Classification:** INFRASTRUCTURE (offline authoring tool). KNOWN_FINDINGS impact: Option A — no new finding.

## Result

The Layer A workspace has one **Palette line authoring** bar again. It works on Test 3.0 for both
the legacy stages and the R3-S1 progressive configurations. Choose a stage, then a position (R3-S1),
then a Genesis line. From there you can:

- **Derive Scene Palette → Line N**: add the colours the scene needs, then map the tiles.
- **Auto-map Current Scene → Line N**: map tiles onto the colours already on the line.
- **Move Arcade Bank → Line N**: move one bank's tiles, either reusing and adding colours, or with existing colours only.
- **Clear Line N**: the existing behaviour, kept.

The sprite family editor gained **Map family → closest colours** onto a chosen sprite line.

Every operation follows the same steps:

1. It is planned on the server against a copy of the working profile.
2. It is validated exactly like a save: `validate_v2`, write set, protected-line rules and payload recompile.
3. It is checked with the real production PC080SN consumer (`compile_pc080sn_genesis.AuthoredLayerA`).
4. It is shown as one proposal. Apply makes it one Undo step; Cancel changes nothing.

A proposal is discarded if the profile, stage, position or configuration, line, or working revision
changes before Apply.

## Phase 0 baseline

- **Read:** RULES.md, ARCHITECTURE.md, CLAUDE.md, AGENTS.md (including the 0320 Cody census
  restriction), the PC080SN/PC090OJ native replacement policy, the KNOWN_FINDINGS preamble, index,
  deferred appendix and the R3-S1 findings, OPEN_ISSUES, CLOSED_ISSUES, and recent AGENTS_LOG.
- **Relevant findings:**

| Finding | Confidence | Hazard | What it means here |
|---|---|---|---|
| KF-046 (palette-bank → CRAM-line route) | CONFIRMED | HIGH | Line ownership is scene-dependent. Canonical reading: never assume a fixed line. Lines are offered only by the stage's own policy and producer. |
| KF-102 and KF-103 (R3-S1 sunset and fire CRAM ownership) | CONFIRMED | — | Runtime-leased entries must stay protected. |
| KF-104 (palette-qualified fortress names) | CONFIRMED | — | Same constraint. |
| KF-107 (falling water uses L3 fallback) | CONFIRMED | — | Untouched. |
| KF-098 (synthetic logical tile IDs) | CONFIRMED | — | Encoding and IDs are left to the compiler. |

- **Deferred:** DEF-001 is not applicable.
- **Contradictions:** none. No CONFIRMED or STRONG finding is contradicted.
- **Issues:** OPEN-006 is touched but stays open, and no closed issue is reopened.
- **Palette decisions:** consulted, none changed. The R3-S1 terrain decisions governing the lines
  these tools can rewrite are PAL-R3-S1-CAVE-CEILING-001, -ROPE-WALL-001, -WATERFALL-PLATFORMS-001
  and -STANDING-WATER-001 (all decided). The tool sets every binding it creates to `provisional`
  until approved; it never edits the registry.
- **Native implementation review:** not applicable. The tool runs offline, and no runtime,
  producer, Makefile or assembly change was made.

## Backup

`/home/tighe/rastan-backups/palette_composer_0326_pre_20261211_173739/` contains:

- `palette_composer_v0110.tar.gz`: the editor, its authoring modules and verifiers; every profile;
  `specs/palette_decisions.json`; and the two compiler references.
- `git_head.txt` (`eae76815`) and `git_status_at_backup.txt`.
- An empty editor diff: the editor matched HEAD.
- Per-profile hashes and `SHA256SUMS.txt`.
- `RESTORE.md`, which covers an editor-only restore and a side-by-side restore. It says never to
  copy archived profiles over live ones.

Verification: `sha256sum -c` passed. The archive was extracted to scratch, and its editor matches
the live one (`diff -rq`); its profile hashes all match. Earlier backups are untouched.

## Root cause

The functions `phaseAutoMap()` and `deriveScenePalette()` (and their server endpoints) still
existed. They were disabled for every `palette-profile/v2` profile in two places:

- client-side, by `v2AutoBlocked()`;
- server-side, by a 409 on `/api/phase_automap`, `/api/scene_palette` and `/api/solve`.

This was the 0287 "minimum release". The unified workspace also replaced the controls with a note
whenever a progressive stage was active (`layerAHead`).

Simply re-enabling them would have been wrong:

- **They target the wrong model.** They write the legacy per-stage context, but R3-S1 is authored
  in `progressive` bindings and geography palettes.
- **They overwrite the whole line.** The old derive cleared entries 1–15 and re-packed them,
  recolouring everything else that read that line. That includes Rastan, enemy and boss sprites,
  and tiles of other banks.
- **They treat Line 2 as Layer B everywhere.** In R3-S1, Line 2 is terrain; Lines 0 and 1 are the
  protected, Round-1-linked sprite lines.
- **Nothing checked the result against the producer.** A per-configuration change can break the
  compiler's stable `(code, bank)` encoding (the 0307 finding).

The old v0.2/v0.4/v1 profile path is unchanged.

## What was restored, and how

### Shared algorithms (`tools/graphics_editor/scene_line_authoring.py`, new)

`place_banks` implements Derive. For each arcade bank, in order of screen coverage:

- **Colours.** Every distinct source colour is quantized to its nearest legal Genesis CRAM
  (CIEDE2000). Colours stay distinct within the bank, so two source colours never merge.
- **Exact reuse.** A colour already on the line is reused, wherever it sits.
- **New entries.** Other colours go into available entries only, preferring the original arcade pen
  index. Available means empty, or holding a colour nothing in scope reads.
- **Entries released to a bank.** Entries read only by this bank's re-planned tiles are released to
  it. Entries read by anything else are never written.
- **Banks that don't fit.** These are reported as "needs N new entries, M available" and left
  exactly as they were.

`assign_existing` implements Auto-map. Each tile gets a pixel-weighted CIEDE2000 Hungarian
assignment onto the line's existing colours, injective per tile. Opaque black may only go to a black
entry, so transparency (entry 0) and opaque black stay distinct. A tile needing more colours than the
line has is reported.

`producer_check` runs `compile_pc080sn_genesis.AuthoredLayerA` — the class the Makefile's
`--authoring-profile` compile uses — on a temporary copy. A Test 3.0 copy is checked under the
production identity so the R3-S1 consumer runs too.

### Legacy stages (R1/R2, and R3-S2…R6-S3, which have corpora but no Test 3.0 configuration)

- **Where results go.** Colours and mappings go into the stage's own context only:
  `context_policies[stage].tpl` and `plane_usage_palette_mappings`. Other stages and the shared base
  are untouched.
- **Readers.** The tool considers exactly what the producer reads: the stage's own Layer-A mappings,
  plus every game-wide sprite mapping on the line. Rastan, his weapons, bosses and enemies are
  always protected. In Test 3.0, Lines 0 and 1 are fully read by sprites, so Derive adds colours only
  where entries are free (Line 3 on these stages). Lines 0 and 1 can still be used through Auto-map
  onto their existing colours.
- **Line 2.** On Round-1 stages it is reuse-only: Auto-map and Move Bank use existing Layer-B colours
  with the animated sky entry excluded. On other rounds it is not offered, because the profile's
  Layer-B palette is the Round-1 capture.
- **Build status.** A proposal says when no build producer reads the stage yet; today the compiler
  reads R1-S1/S2/S3 and R2-S1/S2/S3.

### R3-S1 (Test 3.0 progressive), and any future progressive scene; nothing is hardcoded

- **Scope.** The operation works on the selected position's configuration. Colours are written to
  every configuration that shows the same words on that line (where neither side leases the entry),
  so configurations that share a palette line stay identical. The production compiler requires this:
  for example, the cave set is packaged from one CRAM.
- **Protected lines.** Lines the scene policy protects from automatic operations, or that are
  inherited donor lines, are not offered. In R3-S1 these are Lines 0/1 (Round 1, Rastan).
- **Animated entries.** Entries leased to a runtime writer (sunset, waterfall, fire) in any
  configuration sharing the line are never written and never used as targets.
- **Shared encoding.** A tile moves only if every configuration that draws it with its current
  encoding shares the line's colours. Otherwise it is kept, with the reason given ("also drawn in
  56_57/57_58/exterior…"), so no `(code, bank)` encoding is ever split.
- **Mappings.** New mappings get a recompiled payload, a binding ID and the residency-set update.
  Then the whole profile is validated, the auto-protection write-set rule is applied, and a final
  guard rejects any colour change that another tile still reads. The compiler check runs last.
- **Replace.** Every R3-S1 tile already has a mapping, so Derive and Auto-map change tiles only when
  **Replace existing mappings** is ticked. Move Bank is itself an explicit replacement of the chosen
  bank.

### Sprite family editor (`workspace.js`, `sprite_family_authoring.closest_family_map`)

**Map family → closest colours** with a line selector. For every arcade bank of the family, it uses
the existing `propose_closest` algorithm (the same one as the 0315 unmapped-family start) onto the
line's existing colours. It shows ΔE and the number of changes per bank, then applies through
`plan_family_edit` at the chosen scope (Entire game / R3-S1 / pieces) to every frame, facing and
piece, as one Undo step. Banks are planned in sequence on a private copy, and nothing is adopted
unless all of them succeed.

Rastan and his weapons stay on Line 0. Populating a sprite line is not offered in R3-S1: the sprite
lines there are Round-1-linked, and writing them would recolour every linked stage. Round and area
scopes stay unavailable, as before.

### Fixes made while verifying

- **Wrong stage's tiles (legacy planner input).** Effective Layer-A mappings inherited from the
  root/R1 corpus were being treated as the stage's tiles; IDs are stage-relative. The planner now
  uses only the stage's own mappings, as the compiler does.
- **List overwritten on tab change (`app.js`).** `renderLayerA` no longer paints over another tab's
  list when the tab or stage changes while the corpus is loading. This race was already there.
- **Error on Reload (`app.js`).** `loadProfileV2Tail` no longer calls `renderSource()` when the
  centre pane has no source panel. This was a JavaScript error during Reload in the Layer A view,
  also already there.

## How to use it

1. Open the **Layer A** tab and choose the **Stage** (and **Position** in R3-S1).
2. In **Palette line authoring**, pick the destination line. Each line shows whether it is
   authorable, reuse-only or protected, and why.
3. Click one of:
   - **Derive Scene Palette → Line N**: add the colours, then map the tiles.
   - **Auto-map Current Scene → Line N**: map onto existing colours; the colours don't change.
   - **Move Arcade Bank → Line N**: choose the bank and the mode first.

   Tick **Replace existing mappings** to re-plan tiles that already have mappings.
4. Review the proposal in the right-hand panel:
   - the line before and after (new colours outlined, ⚡ protected);
   - counts of new, replaced and unmapped tiles;
   - a per-bank table with the reason when a bank doesn't fit;
   - entries kept because others read them;
   - the configurations receiving the colours;
   - the build-producer verdict.
5. **Apply** (one Undo step) or **Cancel**. Repeat on another line for the remaining banks. Save
   when done.
6. For sprites, open the family in **Sprites**, choose the scope, pick the line next to **Map family
   → closest colours**, review, then Apply.

## Verification (real browser, disposable copy)

`tools/graphics_editor/verify_scene_line_authoring.py` passes **21/21**. Evidence (15 screenshots
plus `results.json`) is in `analysis/graphics_optimizer/palette_composer_line_authoring_0326/`.

| Test | What it showed |
|---|---|
| **A** | R3-S2 Derive → Line 3 proposes 14 new colours and maps 144 tiles. Bank 0x00E (143 tiles) fits; seven other banks are reported as not fitting. Cancel changes nothing. Apply writes only R3-S2's context, and the Genesis map repaints. |
| **B** | Derive → Line 1 writes nothing, because all 15 entries are read by game-wide sprites; Apply is disabled. Continuing with Auto-map → Line 1 maps the remaining 105 tiles. Line 3's colours and its 144 mappings are preserved, and Line 1's words don't change. |
| **C** | Auto-map → populated Line 3, with Replace ticked: 229 replaced, 20 unchanged, 0 blocked, palette words identical. |
| **D** | Move bank 0x014 → Line 1 (existing colours) changes only that bank's tile. Every other mapping is unchanged. |
| **Clear Line 1** | Empties Line 1 at R3-S2 only, and Undo restores it exactly. |
| **E** | Chimera (`enemy.field.family1`) → Line 0 at R3-S1 scope: 133 pieces, all on one line, with one entry per pen. The production sprite generator (`gen_reindexed_pc090oj.py`, through the existing producer check) accepts it. |
| **F** | R3-S1 Lines 0/1 are not offered. In the waterfall configuration, Move bank 006 → Line 3 (existing colours) protects entries 14/15 (waterfall) and keeps the palette words. It moves 62 tiles in all 8 configurations that drew them with the same encoding, with no split encodings and no tile on an animated entry. The compiler accepts it. |
| **F (masonry)** | Derive → Line 2 at position 53 (replace) writes 8 new colours to free entries in the 4 configurations sharing that Line 2. It maps banks 003 and 002 and keeps 96 shared-encoding tiles (the firepit-exception tiles among them). The compiler accepts it. |
| **G** | Undo restores the exact previous profile and Redo the result. Save and Reload persist it. Changing the position before Apply discards the proposal. |
| **H** | R1-S1 offers Line 2 as reuse-only Layer B. The 17 individual reward objects are still listed. No JavaScript errors occurred. |

### Offline production consumers

These checks ran on the saved disposable profile, in scratch folders:

- **Layer-A compile.** `compile_pc080sn_genesis.py --boundary-experiment --authoring-profile` (the
  Makefile command) exits 0. It regenerates `r3_cave_cram.bin`, the boundary packages, native
  pattern region and record maps; these differ from the production-profile compile. Generating them
  is not proof of correct runtime display; that remains for a numbered build.
- **Resolver validation.** `profile_resolution.validate_v2` passes.
- **Profile integrity.** Production editor profiles (13) and `specs/palette_decisions.json` are
  byte-identical before and after.

### Regression

Earlier verifiers were run with scratch `--outdir` where supported, so the 0312–0317 evidence is
untouched. The 0321 evidence folder was restored after its rerun.

| Verifier | Result | Note |
|---|---|---|
| 0312 unified workspace | 31/31 | The first two attempts timed out before the page loaded (Windows-Chrome ↔ WSL start-up, `app.js` never ran); the third passed. |
| 0313 family authoring | 26/26 | |
| 0315 unmapped families | 27/27 | |
| 0317 stage navigation | 24/24 | |
| 0321 reward identities | 15/15 | Its evidence folder was restored byte-identical afterwards. |
| Death/item families | 15/15 | |
| R3 rosters | 25/25 | |
| `test_appearance_authority` | all pass | |
| `test_joined_model` | 19/19 | |
| `test_sprite_family_authoring` | 13/13 | |
| `test_progressive_profile` | 37/40 | The 1 failure and 2 errors are all the known stale `specs/palette_decisions.json` provenance fingerprint, pre-existing since 0311. `profile_resolution.py` was not changed. |

No new regressions.

## Remaining limitations

- **No colour authoring on Lines 0/1 of legacy stages.** In Test 3.0, game-wide sprite mappings
  read every entry of Lines 0 and 1. Derive cannot add colours there without recolouring sprites, so
  those lines are reuse-only (Auto-map). In R3-S1, Lines 0/1 are Round-1-linked and protected.
- **Full lines in R3-S1.** Most R3-S1 lines are full in the configurations sharing them (the cave
  set's Line 3, for example). A Derive there reports "0 available", and reorganization needs Replace.
- **Unconsumed stages.** R3-S2…R6-S3 can be authored and saved, but no build producer reads their
  Layer A yet; the proposal says so.
- **Line 2 outside Round 1.** Line 2 reuse is not offered there: the profile has only the Round-1
  Layer-B capture.
- **Leftover R1/P1 mappings in the Genesis map.** Nine root-level R1/P1 Layer-A mappings in Test 3.0
  are still applied by the legacy Genesis-colour map to tiles with the same stage-relative ID on
  other stages. This is the known scene-fallback display class. It affects the display only; the
  planner and the producer ignore them.
- **No per-round or per-area sprite scopes.** These still need a Cody producer contract.
- **OPEN-006 remains open.** Restoring the authoring workflow does not make gameplay sprite palettes
  complete or correct.

## Files

- **New:**
  - `tools/graphics_editor/scene_line_authoring.py`
  - `tools/graphics_editor/line_authoring.js`
  - `tools/graphics_editor/verify_scene_line_authoring.py`
  - the evidence folder
  - this report
- **Modified:**
  - `tools/graphics_editor/server.py`: the `/api/scene_line/plan` and `/api/sprite_family/closest`
    endpoints, and serving `line_authoring.js`.
  - `tools/graphics_editor/sprite_family_authoring.py`: `closest_family_map`.
  - `tools/graphics_editor/workspace.js`: the family "Map family → closest colours" control.
  - `tools/graphics_editor/app.js`: v2 profiles use the new bar, plus the two guards above.
  - `tools/graphics_editor/index.html` (v0.12.0) and `style.css`.
- **Not changed:**
  - production profiles and `specs/palette_decisions.json`;
  - production assembly, native producers and the Makefile;
  - numbered ROMs and the build counter;
  - the Bestiary and the shared workload manifest;
  - Cody's 0320/0322/0325 census.

## USER MUST VERIFY

1. **Derive and Clear Line (R3-S2).** Open **R3-S2 → Layer A**, choose **Line 3**, then **Derive
   Scene Palette → Line 3**. Check that the proposal's new colours look right for the castle stone
   and that the per-bank "does not fit" list makes sense. Apply, then switch the stage map to
   **Genesis** and compare it with **Arcade**. Then choose **Line 1**, click **Clear Line 1**, check
   that the line empties, and Undo it.
2. **Incremental line.** Choose **Line 1 → Auto-map Current Scene**. Confirm the remaining tiles
   map onto Line 1's existing colours and that Line 3 is untouched.
3. **R3-S1 animated entries.** Go to **R3-S1, Position 50 (Waterfall)**. Use **Move Arcade Bank
   006 → Line 3** with existing colours only. Confirm entries 14/15 (waterfall) are listed as
   protected and that the waterfall still animates on its own entries.
4. **R3-S1 masonry.** At **Position 53**, run **Line 2 → Derive** with Replace ticked. Judge whether
   the masonry colours look right before saving anything to Test 3.0.
5. **Sprite family.** In **Sprites**, open the Chimera family, choose a scope and **Map family →
   closest colours (Line 0)**. Judge the ΔE and the preview.

Edits feed the next numbered build only when saved to `Test_3_0`.

## Open/Closed Issues Impact

- Open issues touched: OPEN-006 (remains open).
- New issues opened: NONE.
- Issues closed: NONE.
- Issues intentionally deferred: OPEN-006 (sprite palette completeness).
