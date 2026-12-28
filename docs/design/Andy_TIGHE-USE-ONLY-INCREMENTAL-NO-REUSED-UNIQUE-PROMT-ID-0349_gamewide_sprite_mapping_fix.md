# PROMT-ID-0349 — Game-wide sprite mapping on palette-profile/v2 (Palette Composer v0.19.2)

**Agent:** Andy · **Classification:** INFRASTRUCTURE (sprite authoring defect) · **Baseline:** v0.19.1 (after 0348)
**Build:** none · **ROM:** N/A · **Production profiles:** unchanged · **Commit/push:** none

## Defect

In Test 3.0 → R1-S2 → Suspended spike plate `$0235` (cap, arcade bank `$43`), switching the mapping scope to
**Entire game** and trying to use Line 0 raised:

> Automatic palette operations are disabled for palette-profile/v2 profiles (minimum release). Manual palette and mapping edits remain available.

## Reproduction (v0.19.1, served from the pre-change backup, disposable Test 3.0 copy)

`verify_gamewide_sprite_mapping_0349.py --editor-dir <backup editor> --tag before_` ran every execution path in
Entire-game scope for i1 → L0:1, i2 → L0:4, i12 → L0:3, i13 → L0:2 (`before_results.json`, 14/19):

| Path | v0.19.1 result |
|---|---|
| Click source pen, then palette entry | works (the 0348 fix already covered it) |
| Drag pen onto entry | works |
| Explicit `Map "…" src iN → L0:x` button | works |
| **Auto-fill Object** | **blocked: the v2 alert** |
| **Recommend Line → "Auto-fill on Line 0"** | **blocked: the v2 alert** |
| **Derive Palette → Line 0** | **blocked: the v2 alert** (by design, but the message is misleading) |

Tighe's live Test 3.0 (saved 2026-12-14 13:52) already holds the game-wide cap mapping `{1:1, 2:4, 12:3, 13:2}`
on Line 0, written by the manual path. That is consistent with the table: the alert came from the action-bar
buttons, all three of which offer Line 0.

## Root cause (confirmed)

`autoFill()` (reached from Auto-fill Object and from Recommend Line's "Auto-fill on Line N") and
`deriveSpritePalette()` began with the 0287 `v2AutoBlocked()` guard. In the stage-only scope those buttons are
re-routed to the stage planner (`LPOP`), so they never reached the guard. In the Entire-game scope they did,
and the guard refused the whole operation. That includes the non-destructive part: mapping pens onto colours
that already exist on the line. The legacy `autoFill` also writes new palette words into empty entries,
which is why it had been blocked outright.

## Correction (`tools/graphics_editor/app.js`)

**Mapping existing colours** is now allowed on v2 in both scopes. **Creating or replacing colours** stays refused.

1. **One shared reuse-only planner.** The 0333 stage-only `mapClosestExisting` is split into
   `closestExistingPlan(line)` (pure: every pen > 0 to the closest distinct existing colour on the line;
   black entries only for pure-black pens; refuses when the line lacks enough distinct colours) and a
   scope-aware `mapClosestExisting(line)`. The latter writes through `UM()`: the stage override in stage-only
   scope, the root mapping in game-wide scope. It never writes a palette word. The stage-only behaviour is
   unchanged.
2. **Auto-fill Object (v2)** maps onto the lowest-ΔE line among 0/1/3 that can take every pen
   (`v2BestExistingLine`), or onto the line chosen in Recommend. The legacy (v1) colour-creating Auto-fill is
   unchanged.
3. **Recommend Line (v2)** ranks Lines 0/1/3 by the existing-colour fit and offers "Auto-fill on Line N
   (existing colours)" for every line that fits.
4. **Game-wide scope bar (v2)** gets the same "Map family → closest colours on Line N" row that the stage-only
   scope already had (`data-act=gclosest`). Its note now says whether the family has a game-wide mapping,
   that stages without their own override inherit it, and that a stage override (e.g. R1-S2) takes
   precedence there and is not changed by game-wide edits.
5. **Derive Palette → Line N stays refused on v2.** It replaces a whole line's colours. The refusal now says so
   and names the mapping-only alternatives.
6. **Empty entries.** A click, drop or Map-button use on an entry without a colour gets a specific message
   (`v2EmptyEntry`): mapping uses only existing colours, so set the entry's colour first. This replaces the
   misleading automatic-operation alert.
7. **The Map button (`mapSrcToTarget`)** is forced to manual-only on v2. It can no longer write a root palette
   word when the root base entry is null but the scene supplies the colour. Index 0 and empty entries are
   refused.

The guards are unchanged:
- protected Line 2: reuse only;
- must-stay-distinct pairs;
- the stage-only save-parity precheck from 0348;
- read-only profiles;
- the other `v2AutoBlocked` callers (group solvers, Layer-A automatic operations, Derive Scene).

`index.html` → v0.19.2 (cache-busters `?v=0349`). Eight existing browser verifiers also accept v0.19.2.

## Verification (v0.19.2, disposable Test 3.0 copy): 19/19

`tools/graphics_editor/verify_gamewide_sprite_mapping_0349.py` writes to
`analysis/graphics_optimizer/gamewide_sprite_mapping_0349/` (`results.json`, `before_results.json`, screenshots).

- **Click, drag and Map button (Entire game).** Each maps the exact four-pen cap mapping
  `{1:1, 2:4, 12:3, 13:2}` on Line 0 into the root mapping, with:
  - no alert;
  - no palette word or context template changed;
  - the R1-S2 override and the body component unchanged;
  - the mapping table and preview updated;
  - Undo ×4 and Redo ×4 exact.
- **Auto-fill Object (Entire game).** Maps every pen onto distinct existing colours with no alert. R1-S2's
  stage-only view still resolves Tighe's override and labels it as the override.
- **Recommend Line → Auto-fill on Line 0, and the game-wide closest-colours row for Line 0.** Both give a
  Line 0 mapping onto existing colours, `{1:5, 2:4, 12:3, 13:2}`, with no alert.
- **Derive Palette → Line 0.** Still refused, with the new explanation; nothing changes.
- **Inheritance.** R2-S2, where the census also lists base `$0235`, resolves the game-wide mapping:
  - in the editor, labelled "Inherits the game mapping (Line 0)", with no R2-S2 copy created;
  - in `profile_resolution.legacy_effective`.

  R1-S2 still resolves its own override.
- **0348 regression.** R1-S2-only Falling water i4 → L1:14 still maps by click. An R1-S2-only cap edit writes
  only the override.
- **Persistence and isolation.**
  - Save → Reload persists the root cap mapping exactly once.
  - The saved profile passes v2 validation.
  - No other mapping, palette line, context template or progressive data changed.
  - Production profiles, `specs/palette_decisions.json`, the workload manifest and the census are
    byte-identical.
  - No JavaScript errors.

**Observation (not changed).** The shared closest-colour rule reserves black entries for pure-black pens, so the
near-black cap pen i1 (#101010) is proposed onto L0:5 (`0x0006`) rather than L0:1 (`0x0000`). This is the
existing 0333/0338 automatic rule, and changing it is outside this fix. Tighe's manual choice (i1 → L0:1)
maps directly.

## Regressions

| Suite | Result |
|---|---|
| 0348 | 15/15 |
| 0346 | 20/20 |
| 0345 | 26/28 |
| 0343 | 22/22 |
| 0342 | 17/17 |
| 0341 | 21/21 |
| 0338 | 25/25 |
| 0333 | 22/22 |
| 0326 | 21/21 |
| 0313 | 26/26 |
| 0315 | 27/27 |
| 0317 | 24/24 (rerun alone after a timing timeout) |

The two 0345 failures, and the original 0348 spike-plate body check, fail **identically on the pre-fix v0.19.1
editor**. Their fixtures assume the spike plate is unmapped, but Tighe's 2026-12-14 13:52 save of Test 3.0 added
game-wide cap and body mappings and an R1-S2 cap override. The body's game-wide mapping shares entries, so its
first stage-only edit is now correctly refused by the 0348 save-parity check. The 0348 body check was updated to
expect that refusal. The 0345 fixture was left unchanged.

## Backup

`/home/tighe/rastan-backups/palette_composer_0349_pre_20261214_135320/`, taken before any edit: SUMS OK,
EXTRACT_MATCH, plus SHA-256 values for the 16 protected files.

## Scope compliance

- Offline editor only.
- No producer, runtime, assembly, audio or Layer-B change.
- No palette colour chosen.
- R1/R2 and R3-S1 decisions untouched.
- No 0347 editor work exists to preserve.
- Native implementation review: N/A.
