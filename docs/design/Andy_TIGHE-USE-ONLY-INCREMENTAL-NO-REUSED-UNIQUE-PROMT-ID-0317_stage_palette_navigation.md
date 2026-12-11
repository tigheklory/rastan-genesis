# Palette Composer: stage and palette navigation (PROMT-ID-0317)

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0317 · Andy · 2026-12-11 · Composer v0.9.0 → v0.10.0 · baseline Build 0607

## Result

Browsing is now **Stage → Position (record)**. The palette for that position resolves automatically, and the map,
sprite previews, palette panel and checks all update together. There is no separate Area selection in normal browsing.

| Before (v0.9.0) | Now (v0.10.0) |
|---|---|
| R3-S1: an Area list with 20 names in inconsistent styles ("Records 55–56 (handoff)", "Exterior", "Exit (record 61)"); a separate Record list in Layer A | One **Position** control in the header (◀ list ▶): "Record 50 · Waterfall" |
| Changing the Layer-A record kept the previous area's palette (records 47–61 showed the entry-46 palette, hence the grey terrain) | The record selects its configuration; 0 grey tiles at every record 46–61 (entry-46 at record 58 leaves all 1632 tiles grey) |
| R1-S1: Outdoor / Cave S4 / S5 / S6 buttons, each showing the same map and the same inherited palette | Records 0–15, named by place ("Record 5 · Cave S4"), on the one Round 1 palette, stated as such |
| A resolution dropped by an edit or Undo left "Resolving…" indefinitely; after Undo the pre-undo palette could still be shown | Resolutions are tied to the exact working copy and re-requested when stale; failures show the error and **Retry** |
| Checks could still say "No palette conflicts" for the previous stage after switching | Checks re-run on every stage change and show nothing until the current palette has resolved |

### How the configuration is chosen (R3-S1)

`tools/graphics_editor/stage_positions.py` (served by `/api/progressive/positions`) reuses Cody's established tooling. It does not match ranges against configuration names:

- The original seed-46 scroll progression (`audit_r3s1_layer_b.progression`, via `compare_arcade_genesis.py`) gives each backing record its Layer-A publication range and the original bank-9 sunset rows shown there.
- The default for each record is the comparison tool's `PRESETS` owner at its representative scroll position, including the actual sunset row there (56→row 4, 57→5, 58→5, 59/60→6, 61→7).
- The other configurations reachable inside the record come from `consolidated_terrain/terrain_configurations.json`. Its bounds turned out to be "through publication N"; this matches every preset. The predecessor chain supplies each start.

Several configurations are legitimately reachable at records 46, 55 and 56–61. There the header shows a labelled **Palette** list with the default marked; the choice is remembered per record. Sky rows appear only where the arcade has them, limited to the rows shown at that record. Animation phases appear only for animated configurations.

The **manual configuration** override is under Technical details, for investigating transitions. When it is set, a visible note says what the record would normally use, and **Return to automatic** clears it.

Stages without this source data fall back with an explanation. A Test 3.0 scene other than R3-S1 reports "No source-qualified record table exists for … choose its configuration manually". A legacy stage states that it has one palette for all records, or that this profile has no palette authored for it. The editor never shows a guessed palette.

## Unchanged

- **Authoring scope is separate from browsing.** Family scopes (0313), unmapped-family add (0315) and the Layer-A mapping target are unchanged.
- **R1-S1 cave contexts are still reachable.** They are under Technical details as "Authoring context"; their `context_policies` are empty in every profile.
- **Existing behaviour is preserved:**
  - arcade and Genesis previews;
  - the four palette lines;
  - ΔE00, ΔL, closest-colour and RGB/hex values;
  - Undo/Redo, Save and the producer check.
- **No data or runtime changes.** No production profile, palette decision, generator, Makefile or runtime was changed. There was no ROM build.

## Verification

`tools/graphics_editor/verify_stage_navigation.py` passes **24/24**. It drives real headless Chrome against a disposable copy of `editor_policy/`. Evidence is in `analysis/graphics_optimizer/palette_composer_navigation_0317/` (13 screenshots plus `results.json`).

**R1-S1**

- R1-S1 has one Position control and no visible Area buttons.
- Record 3 (outdoor) → 5 (cave) moves the map and stays on the Round 1 context.

**R3-S1 records**

- ▶ forward through 46→61 resolves each record's default configuration and sky row, with 0 grey map tiles.
- ◀ backward from 61 to 55 re-resolves each record.
- Rapid changes (47→52→58→53) show only the last record's palette.

**State selectors and override**

- Record 55 offers three states, and the chosen state is remembered.
- Sky rows at record 58 are 5/6; animation phases at record 50.
- The manual override works, and Return to automatic restores the record's configuration.

**Resolution feedback**

- While resolving there is no "no conflicts" claim.
- A simulated resolver failure shows an actionable message with Retry.
- The Layer-A note names the current record.

**Stage switching**

- R3→R1→R3 leaves no stale palette, checks, filters or map selection behind.

**Sprites and saving**

- A family edit after navigating to record 57 works.
- Undo re-resolves for the restored copy.
- Adding the unmapped Falling water family still works (23 frames).
- Save and Reload work, and no JavaScript errors occur.
- Production `Test_3_0.json` stays byte-identical (`72a32b06…`).

**Regressions** (written to scratch folders, so earlier evidence is unchanged):

| Verifier | Result |
|---|---|
| 0312 unified workspace | 31/31 (its area steps now go through Position) |
| 0313 family authoring | 26/26 |
| 0315 unmapped authoring | 27/27 |
| R3 rosters | 25/25 |
| `test_sprite_family_authoring.py` | 13/13 |

## Limitations

- **Automatic record resolution exists only for R3-S1.** It is the only progressive scene. Each new progressive stage needs an equivalent source table, which the endpoint reports instead of guessing.
- **The source table covers seed 46 only.** The defaults are the seed-46 (first-entry) presets. Checkpoint-restore starts (seed 50/52 → `52_53_qualified`) reach the same configurations and are offered through the per-record state list.
- **Legacy R1/R2 have one palette context per subround.** Record selection moves the map; there is nothing per-record to resolve.
- **Not changed here:** the R1 "Gameplay Rewards" grouping and the older Round-3 arcade-colour disclosure note in Layer A.

## Files

- **New:**
  - `tools/graphics_editor/stage_positions.py`
  - `tools/graphics_editor/verify_stage_navigation.py`
  - `analysis/graphics_optimizer/palette_composer_navigation_0317/`
- **Modified:**
  - `server.py` (`/api/progressive/positions`)
  - `workspace.js` (position model and bar, readiness, stale handling)
  - `progressive.js` (resolutions tied to the working copy, `ensureFresh`, guard against superseded `enter` calls)
  - `app.js` (stage-change cleanup, single record control, checks re-run, map note)
  - `index.html` (v0.10.0, help text)
  - `style.css`
- **Verifiers:**
  - `verify_unified_workspace.py` now drives Position instead of the Area list.
  - `verify_family_authoring.py` and `verify_unmapped_authoring.py` gained `--outdir`.

**Backup:** `/home/tighe/rastan-backups/palette_composer_0317_pre_20261211_121148/` (v0.9.0 editor and all profiles, SHA-256 verified, `RESTORE.md` with editor-only restore). Earlier backups are untouched.

**Scaffolding:** none in production. The verifier's simulated slow and failed resolver is injected into the browser page only, never into the server or a profile.

OPEN-006 remains open. No build, commit or push.
