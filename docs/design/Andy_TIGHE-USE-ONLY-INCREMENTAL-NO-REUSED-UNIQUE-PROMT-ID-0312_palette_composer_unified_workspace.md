# PROMT-ID-0312: Palette Composer unified Stage/Area workspace (v0.7.0)

Andy, 2026-12-09. Continues 0307–0311. Production baseline is Build 0607. No ROM was built, no production palette or profile was changed, and nothing was pushed. OPEN-006 remains open.

## Backups

- **New backup:** `/home/tighe/rastan-backups/palette_composer_0312_pre_20261209_154231/`. It holds the v0.6.0 editor and all profiles (2.1 MB, 90 entries), plus `SHA256SUMS.txt`, the worktree status and diff, and `RESTORE.md`. It was extracted and compared with the live tree: there were no differences.
- **0311 backup:** untouched at `palette_composer_0311_20261209_130411/`.

## What changed

**One selection model**
- The Stage bar and Area selector drive every tab.
- A stage whose primary scene exists in the loaded v2 profile's `progressive.scenes` (today only R3-S1 in Test 3.0) is marked ●. That stage resolves automatically through the shared server resolver (`/api/progressive/resolve`, `profile_resolution.py`) for:
  - the palette panel
  - the Sprites tab
  - Layer-A tile colours and pixel picking
  - the checks panel
- Other stages keep the legacy context path unchanged.
- Area is the Test 3.0 geography, shown with readable names, plus sky-row and animation-state selectors where the area has them.
- Choosing a record area (for example "Records 53–54") moves the Layer-A stage map to that record.
- Stage selection no longer forces the Layer A tab.

**No stale scope**
- A resolution is displayed only if it matches the current scene, area, row and state, and the Stage bar's scene. While one is pending, the panel says "Resolving".
- Changing stage clears the sprite, tile, colour and slot selections.
- Legacy palette and mapping writers are refused in a Test 3.0 stage (`progStageBlocked`) because they would not reach that palette. The legacy bulk tools are hidden there too.

**Palette panel**
- Same location in every tab: four lines of 16 entries each, never wrapped.
- Swatches scale with the panel. The right panel's minimum width is now 440 px, which keeps swatches at about 20 px or more, with no horizontal scroll.

**Sprites in a Test 3.0 stage**
- One row per Test 3.0 sprite use (18 families for R3-S1, covering all 386 facings Build 0607 consumes), grouped as Player, Weapons, Enemies, Scripted, Items and Effects.
- Selecting a family opens a variant browser for its frames.
- The centre shows arcade and Genesis canvases side by side from the same geometry, at integer fit zoom:
  - Arcade colours come from the per-round 0x3BA88→0x4FD02 bank decode.
  - Genesis colours are the binding's pen→entry map applied to the resolved words.
- Pixel picking selects the exact palette entry. The source colours and per-piece mapping rows reuse the existing progressive mapping editor ("Edit mapping…").
- **Click-to-map:** click a source colour, then a palette entry. This remaps that pen for the frame's pieces drawn from the same arcade bank, as a server-planned shared binding edit with Undo.
- **Inventory sprites** appear below the Test 3.0 families, split into three groups:
  - "Also confirmed in R3-S1 — not in Test 3.0 yet"
  - "Possibly in R3-S1"
  - "Unconfirmed for R3-S1"

  These come from the joined appearance model. The full inventory, including unmapped sprites, is under "All sprites". These entries are preview-only.
- **Legacy stages:** related objects are grouped into one family row with a variant selector. The six per-round Green Sword Knight castle objects are now one row with six variants.

**Diagnostic view**
- The existing progressive view is kept unchanged behind Technical details as "Progressive (diagnostic)". It follows the Stage bar.
- Its slot editor now leads with a plain-language summary.

**Other**
- Fixed the Layer-A Arcade/Genesis toggle, which highlighted the wrong button.

## Verification (disposable Test 3.0 copies)

**New verifier:** `tools/graphics_editor/verify_unified_workspace.py` passes **31/31**. It runs on a disposable policy copy plus a disposable editable branch, and produces screenshots at 1920×1080, 1600×900 and 1280×720 in `analysis/graphics_optimizer/palette_composer_ui_0312/`. Key checks:
- **R1-S1:** the palette matches `effEntry` for `r01.p01`, and a selected sprite (Lizardman) shows arcade and Genesis previews.
- **R3-S1:**
  - The palette matches the resolved words, and an independent server resolve gives the same words.
  - Lines 0–1 equal the R1-S1 palette they are linked to (30/30).
  - The Genesis sprite canvas matches the server's own `/api/progressive/render` pixel for pixel, across frames, after an area switch, and after a mapping edit.
  - Pixel pick selects the painted entry.
  - The family-1 variant browser shows 18/18 frames.
- **Switching:** R1-S1 → R3-S1 → R1-S1 with the same controls, including a race where R1-S1 is clicked before R3-S1 finishes resolving. The R3 palette never appears on R1-S1.
- **Layer A:** the Genesis map colours tiles through their Test 3.0 bindings.
- **Edits:** a legacy write is refused in R3-S1; click-to-map followed by Undo works.

**Existing verifiers**

| Verifier | Result |
|---|---|
| `verify_progressive_browser.py` | 15/15 |
| `verify_r2s3_mapping.js` | 9/9 |
| `verify_r3_rosters.py` | 25/25 |
| `verify_progressive_editor_roundtrip.py` | 24/25 |

The round-trip failure is unchanged from 0311: the exporter rejects a stale `specs/palette_decisions.json` provenance fingerprint. Two verifiers rewrite tracked 0287 evidence files; those files were restored with `git checkout`.

**Profile integrity:** production `Test_3_0.json` SHA-256 is still `72a32b06…887e`, the value Cody recorded for 0607.

## What reaches the ROM, and what is not connected yet

**What reaches the ROM.** The Makefile's default `EDITOR_PALETTE_PROFILE_ID` is `Test_3_0`, and Cody's 0310 report says the 0607 generator consumes the scene's sprite bindings. A **saved** edit to `Test_3_0.json` therefore becomes input to the **next numbered build**. Test 3.0 shows as Editable. Edits stay in the working copy until Save. This session built nothing, so there is no ROM evidence for any edit made here.

**Not connected yet:**
- Sprites without a Test 3.0 sprite assignment (the inventory groups and "All sprites" in a Test 3.0 stage) are preview-only. There is no operation to add a sprite to Test 3.0.
- The 0309 family-level game, round, subround and segment scopes, with exceptions, are **not implemented**. A sprite mapping edit changes one piece binding for the whole R3-S1 scene. A tile edit is shared across areas or local to one area.
- Only R3-S1 has a Test 3.0 progressive scene. Every other stage edits the legacy fields of the same profile.
- In a Test 3.0 stage these are unavailable:
  - legacy bulk tools: Auto-fill, Derive, Recommend, the solvers, Auto-map, Clear line, Move bank
  - v2 automatic operations, which stay disabled server-side

  The Contexts tab still lists legacy contexts and has no meaning for a Test 3.0 stage.
- Click-to-map applies immediately (with Undo). "Edit mapping…" gives the write-set preview first.

## Files

- **Modified:**
  - `tools/graphics_editor/app.js`
  - `progressive.js`
  - `index.html`
  - `style.css`
  - `server.py`: adds `/api/progressive/sprite` and serves `/workspace.js`
- **New:**
  - `tools/graphics_editor/workspace.js`
  - `tools/graphics_editor/verify_unified_workspace.py`
  - `analysis/graphics_optimizer/palette_composer_ui_0312/`

## Next focused assignment

Implement the 0309 family scope model on top of this selection model:
- Family identity across rounds, joining Test 3.0 sprite uses to the legacy inventory families.
- A game → round → subround → segment breadcrumb with override markers.
- An "add this inventory sprite to Test 3.0" operation, so confirmed-but-unmapped R3-S1 sprites can be authored.
