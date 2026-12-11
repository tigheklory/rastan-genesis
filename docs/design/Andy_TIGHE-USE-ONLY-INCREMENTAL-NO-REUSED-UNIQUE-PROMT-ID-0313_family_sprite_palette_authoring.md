# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0313

Andy · Palette Composer v0.7.0 → v0.8.0 · production baseline Build 0607 · Test 3.0 · counter 607 (no build)

## Result

Sprite palette mappings are authored per **family and arcade bank** at a chosen scope, not per piece. One
click on a pen and a palette entry changes every frame, facing and piece of the family at that scope. More
specific decisions override broader ones and can be reverted to the inherited mapping. All inheritance is
resolved **offline into the data the existing producers already consume**: no new profile format, no runtime
inheritance, no per-area remapping and no duplicate payloads.

## Backup

`/home/tighe/rastan-backups/palette_composer_0313_pre_20261210_174309/`: the v0.7.0 editor plus every profile,
SHA-256 verified, with `RESTORE.md`. Restoring only the editor files keeps the current profiles; the archived
`editor_policy/` must never be copied over the live one. The 0311 and 0312 backups are untouched.

## Scopes and inheritance

| Scope | Where it lives (existing data) | Build consumer | Status |
| --- | --- | --- | --- |
| Entire game | legacy root `usage_palette_mappings[<game key>]` | `gen_reindexed_pc090oj.resolve/build_layout`: code-indexed base and variant cells used in every stage | **Operational** for Rastan, the four weapons, Lizardman, Chimera and the two bats |
| Round | — | none | **Not offered.** R1/R2 draw every sprite from the game mapping, and only R3-S1 has an overlay, so a Round 3 decision would be ignored outside R3-S1. |
| Subround (R3-S1) | the scene's sprite bindings for that family/bank | `append_scoped_sprites` (0607 overlay) | **Operational** |
| Current area | — | none | **Not offered.** The 0607 overlay holds one mapping per (code, bank) for the whole scene, so a per-area mapping would need runtime remapping or duplicate payloads. |
| Piece / frame exception | individual pieces whose map differs from the family consensus | same overlay | **Operational.** A frame exception covers that frame's pieces. The panel states that other frames drawing the same pieces change with them. |

Both unavailable scopes are shown struck through, with the exact reason in the panel.

**Inheritance is the producers' own rule.** A piece whose compiled bytes and line equal the game cell is
omitted from the R3-S1 overlay ("inherited exact match"). An R3-S1 value equal to the game value therefore *is*
inheritance in the ROM, not a copy.

The editor derives the per-pen source: inherited from the game, an R3-S1 override, R3-S1-only (no game
producer), or "R3-S1 fills a pen the game map lacks". An Entire-game edit moves every piece that inherited the
old value and leaves overrides alone. Pens are never assumed equal across banks: every decision is per (family,
bank), and a game key applies only at its own `USAGE_BANK`.

**Family identity.** A family is the Test 3.0 `use`, joined to its game key through the table the R3-S1 bindings
were inherited from (`evaluate_r3s1_inherited_sprite_palettes.ACTORS`). That table is filtered to keys that
`gen_reindexed_pc090oj.USAGE_UID` actually consumes. Sharing families are reported in the panel: the
Player-hit effect follows Rastan, and the Chimera projectile follows Chimera.

**Guards**

- A swap is offered instead of merging two pens onto one entry.
- Two families drawing the same (code, bank) follow together, as the 0607 overlay requires; the
  bat-death/attack-contact pair is the one current case.
- Rastan and the weapons stay on L0.
- Sprite lines are limited to 0/1 in R3-S1.
- Overrides the game mapping cannot replace are marked **required**, with no Revert button:
  - Chimera pen 5: the game map merges pens 5 and 14.
  - The bats' line: game Line 2 is not sprite-owned in R3-S1.
- **Save guard:** a game mapping changed in the legacy panels (for example from R1-S1) is carried into
  every inheriting Test 3.0 piece when saved, and the client adopts what was saved.

## How the production bindings consume it

`sprite_family_authoring.plan_family_edit` follows these steps:

1. Edit the legacy root map and/or the scene bindings in place; assignment IDs never change.
2. Recompile each touched payload offline with `SourceGraphics.compile`.
3. Prune unused graphics.
4. Run `validate_v2`, `check_write_set` and `verify_binding_payload`.

**Check with build producer** runs `gen_reindexed_pc090oj.py` exactly as the Makefile invokes it, with outputs
in a temporary folder. It reports how many family pieces use the game cell versus the overlay, plus the
overlay totals. Nothing under `build/` or `apps/` is written.

## Reuse

After an Entire-game Rastan edit, the real generator places all 276 Rastan pieces on the edited game cells:
0 overlay entries, and the overlay is unchanged at 252 entries and 249 new ROM payloads. Each piece's
indexed bytes equal the generator's game cell byte for byte. Identical maps share payload hashes in
`progressive.graphics`, and the generator reuses identical cells as before.

## Verification

Run on a disposable copy of `editor_policy/`, in headless Windows Chrome, at 1920×1080 and 1280×720.

- **`verify_family_authoring.py`: 26/26.**
  - Entire-game Rastan edit: 235 pieces changed across 67 frames, including 23 Player-hit pieces. The preview
    is pixel-exact against the server render on two frames.
  - Lizardman R3-S1 override: the game mapping is unchanged. Revert restores the pieces byte for byte.
  - Piece exception and its revert.
  - Chimera's required override is marked, and no Revert is offered.
  - Unrelated families and the existing Chimera override are unchanged.
  - The in-panel producer check passes.
  - Save, then Reload, persists the decisions.
  - The production generator compiles the saved copy.
  - The legacy-edit save guard moves 73 Lizardman pieces.
  - Production `Test_3_0.json` is byte-identical before and after (`72a32b06…`).
- **`test_sprite_family_authoring.py`: 8/8**, offline against production Test 3.0, read-only.
- **Regressions:**
  - `verify_unified_workspace.py`: 31/31 (output to scratch, so the 0312 evidence is preserved).
  - R3 rosters: 25/25.
  - `test_progressive_profile`: 3 failures; round-trip: 24/25. All are the pre-existing stale
    `specs/palette_decisions.json` provenance fingerprint (not touched here).

Screenshots are in `analysis/graphics_optimizer/palette_composer_family_0313/`:

- 01: Rastan, Entire-game scope.
- 02: after the game edit.
- 03: Chimera's required override.
- 04: Lizardman R3-S1 override.
- 05: reverted.
- 06: piece exception.
- 07: producer check.
- 08: after Save and Reload.
- 1280×720 09: the compact panel.

## Not supported yet

- The Round and Area scopes (reasons above). Supporting them needs a Cody producer contract: per-round
  sprite overlays for R1, R2 and other R3 subrounds.
- Families with no game producer can be authored only at R3-S1: effects, scripted objects and the
  kind-11 reward (`object:item.reward.kind11` and `object:effect.bat_death` are not read by the sprite
  generator).
- Only R3-S1 has a Test 3.0 sprite scene. Other stages still edit the game mapping through the legacy panels,
  which the save guard now keeps consistent.
- Adding unmapped sprites to Test 3.0 was out of scope. Cody's 0314 lists the missing R3-S1 families.
- No ROM evidence exists for any edited mapping; there was no build.

## Files

- New:
  - `tools/graphics_editor/sprite_family_authoring.py`
  - `verify_family_authoring.py`
  - `test_sprite_family_authoring.py`
  - `analysis/graphics_optimizer/palette_composer_family_0313/`
- Modified:
  - `workspace.js`: family panel, scope control, metrics table, family click-to-map.
  - `server.py`: `/api/sprite_family/{model,plan,producer}` and the save guard.
  - `app.js`: save passes `planned_game_keys` and adopts a propagated profile.
  - `style.css`
  - `index.html`: v0.8.0.
  - `verify_unified_workspace.py`: `--outdir`.

No production profile, palette decision, generator, native runtime or Makefile change was made. OPEN-006
remains open.

# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0313
