# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0342 — Unified R3-S2 palette consumer accounting (Layer A + sprites)

**Agent:** Andy · **Editor:** Palette Composer v0.15.0 → **v0.16.0** · **Date:** 2026-12-12
**Scope:** R3-S2 only · offline editor tooling · no build, ROM, counter, production profile, producer, Layer B,
Bestiary or Cody-census change.

## 1. Problem

0341 gave sprite authoring a source-qualified consumer accounting for R3-S2. Under it, every Line 1 sprite reader
is proven absent from R3-S2 (the flying demon and others), so Line 1 has 15 entries available.

The Layer A tab (0326 `line_authoring.js` → `scene_line_authoring.plan_legacy`) still reserved every entry that
any game-wide sprite mapping reads on the line, ignoring whether that sprite can appear in the stage.
`verify_scene_line_authoring.py` Test B encoded that: "Derive → Line 1 writes no colour — all 15 Line 1 entries
are read by game-wide sprite mappings". The two tabs gave contradictory answers about the same palette words.

## 2. Root cause (confirmed)

For legacy stages, `line_authoring.js::legacyPayload` builds `sprite_entries` from the union of the root
`usage_palette_mappings` and the stage's own sprite mappings, then sends it to `/api/scene_line/plan`. The
server passes the list straight to `plan_legacy`. The 0341 accounting (`local_sprite_population.consumer_accounting`
with `r3s2_consumer_evidence`) was wired only into the sprite endpoints.

## 3. Fix

There is one accounting function. Each operation kind gets its own view of it.

| Reader | Sprite operations (0341, unchanged) | Layer A operations (0342) |
|---|---|---|
| Persistent player/weapon, HUD | reserved | reserved |
| Confirmed / conditional actor | reserved | reserved |
| Unresolved actor | reserved | reserved |
| Stage-authored sprite mapping (e.g. the knight) | reserved, except the family's own mapping when it is re-planned | reserved |
| Sprite proven absent in the stage | not reserved | not reserved |
| Authored Layer A mapping of the stage | reserved (`terrain_authored`) | the operation's own tiles (kept or re-planned by `plan_legacy`) |
| Current runtime fallback (record_map default: raw pens on Line 3) | reserved (`terrain_runtime`) | **not** a reservation: authoring is what replaces the fallback |
| Animated entry, entry 0, Line 2 | protected | protected (unchanged `forbid` / reuse-only) |

Exact-colour reuse is still allowed for protected entries. `place_banks` and `assign_existing` reuse an entry
that already shows the colour and never change its word.

### Code

- `local_sprite_population.py`
  - New `terrain_ops_view(acc)`. It returns `sprite_reserved`, `absent_only`, `authored`, `runtime_fallback`
    and a per-entry `owners` label.
  - `consumer_accounting` attaches it as `terrain_ops`, so both tabs read the same result.
- `server.py::_scene_line_plan` (legacy branch)
  - When the destination stage has source evidence (`_local_sprite_ctx_inputs`, R3-S2 only), the server
    computes `consumer_accounting` on the request's working profile.
  - `plan_legacy` then gets `sprite_entries = terrain_ops.sprite_reserved` instead of the client's game-wide list.
  - The response includes an `ownership` block: the terrain-ops view, the sprite-ops availability, the per-entry
    readers and the old game-wide list for comparison.
  - Every other stage keeps the client's list unchanged (verified on R2-S2).
- `server.py`: the sprite-name map is factored into `_sprite_names()`, which the accounting endpoint now uses.
  The behaviour is unchanged.
- `line_authoring.js::renderProposal` adds an `#laownership` panel (reserved by sprites that can appear here; read
  only by proven-absent sprites; runtime fallback; what game-wide mappings alone would reserve) plus an
  entry-by-entry ownership list.
- `local_population.js::explain` shows each line's Layer A view (`.laops`) next to the sprite view.
- `index.html`: v0.16.0, `?v=0342`.

## 4. Verifier changes

- `verify_scene_line_authoring.py` Test B (0326): the old assertion ("0 written, 15 entries kept for game-wide
  sprites, Apply disabled") is superseded, because it rested on the incorrect reservation. It now asserts:
  - an ownership block is present;
  - `reserved == []`;
  - the 15 game-wide entries are all read only by proven-absent sprites;
  - Derive proposes colours and the producer accepts them.

  The rest of Test B (Auto-map onto existing Line 1 colours, Line 3 preserved, words unchanged) and every other
  test are unchanged. `JS_PROP` gains an `own` field.
- Version lists accept v0.16.0 in the 0326, 0333, 0338 and 0341 verifiers.
- New `verify_unified_palette_accounting_0342.py` (17 checks; real Windows Chrome; disposable Test 3.0 copy).
  Evidence is in `analysis/graphics_optimizer/unified_palette_accounting_0342/`.

## 5. Verification (browser, disposable copy `acc0342_disposable`)

| # | Demonstrated | Result |
|---|---|---|
| 1 | Both tabs agree on initial Line 1. Sprites: 15 available. Layer A Derive → L1: reserved = [], absent-only = 1–15, game-wide would have reserved 15. Lines 1 and 3 reservation lists are identical. | PASS |
| 1b | Layer A Derive → L1 now proposes 13 colours / 144 tiles; producer accepts | PASS |
| 1c | Line 3 runtime pens 1–15 shown as a fallback for Layer A; sprites still see 0 available | PASS |
| 4 | Terrain authored on L1 first (14 entries) → classed `terrain_authored`; knight Derive → L1 writes none of them (refused: 1 entry left); words unchanged | PASS |
| 4b | Undo removes that terrain step in one step | PASS |
| 2 | Knight Auto-fill → L1 (all 15 entries). Layer A Derive → L1 reserves exactly those 15 and writes nothing (Apply disabled) | PASS |
| 3 | Layer A Derive → L3 writes 14 colours / 144 tiles despite the runtime fallback; producer accepts | PASS |
| 3b | Authored L3 entries protected from sprites; knight Derive → L3 writes none | PASS |
| 2b | Reuse: Auto-map → L1 maps the 105 remaining tiles onto the knight's existing colours; 0 words written; knight unchanged | PASS |
| 5 | Undo (last step only) / Redo / Save / Reload: the relationships persist, and both tabs still agree after reload | PASS |
| 6 | R2-S2 Layer A plan: no ownership block, game-wide reservation kept (15) | PASS |
| 6b | R1 phase, R2-S2, R3-S1, R3-S3 effective palettes; other contexts; root mappings / lines / progressive: identical | PASS |
| — | No JS errors or alerts. Offline: v2 validation and the production PC080SN compiler accept the saved copy. Production profiles, registry and manifest byte-identical | PASS |

Focused regressions: 0326 21/21 · 0341 21/21 · 0338 25/25 · 0333 22/22 · 0313 26/26 · 0315 27/27 (rerun after a UI timeout) · unit tests 13/13 · `test_progressive_profile` 37/40 (pre-existing).

## 6. Limitations

- The scope is R3-S2 only: source evidence exists only for R3-S2. Other legacy stages keep the 0326 game-wide
  sprite reservation in the Layer A tab, which errs on the protective side.
- Line 1 is a shared resource. Whichever is authored first, knight or terrain, takes the free entries. The other
  can then only reuse exact colours (shown in the test: the knight uses all 15 entries). The tool reports this but
  does not choose for Tighe.
- R3-S2 Layer A authoring remains pending: R3-S2 is not a `producer_layera_scenes()` scene, so authored terrain
  is saved in the profile but the runtime still draws the Line 3 fallback. Sprite operations therefore keep
  Line 3 protected even after Layer A authoring. The knight's stage-local mapping is likewise pending a native
  producer (0333).
- Layer B is untouched: Line 2 stays arcade-controlled and reuse-only, with no new authoring.

## 7. Backup

`/home/tighe/rastan-backups/palette_composer_0342_pre_20261212_214126/`
- Code archive at commit 5e3f8237. The working tree was clean at task start; 0 mismatches against the commit.
- Snapshot of live profiles, registry and manifest (extract matches).
- `SHA256SUMS.txt` and `RESTORE.md`.
- The backup was taken after the first source edits. Because the pre-change tree equals commit 5e3f8237 exactly,
  the backup is the true pre-change state.

## 8. Status

- Build produced: NO.
- ROM path: N/A.
- Root cause confirmed: YES.
- Fix implemented: YES.
- Architecture: offline editor only. Nothing runs on the Genesis, and no chip emulation or compatibility path was added.
- Native implementation review: N/A.
- OPEN-006 remains open.
- No KNOWN_FINDINGS change.
