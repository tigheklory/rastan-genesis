# Gameplay reward identities in the Palette Composer (PROMT-ID-0321)

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0321 · Andy · 2026-12-11 · Composer v0.10.0 → v0.11.0

## Problem and cause

The legacy sprite workspace showed one "Gameplay Rewards" object with a 17-entry frame dropdown. For example, "frame 3 of 17" of Kind 01 (Blue Crystal) was really Kind 03 (Orange Crystal, code $A5C).

The cause was in the model, not the labels. `gameplay_reward_usages()` (`server.py`) gave all 17 kinds the shared `object_id` `object:item.gameplay_rewards`, and the sprite list groups rows by `object_id`. Mapping keys were already per kind (`object:item.reward.kindNN`), and so were the joined-model identities (`reward.kind01`…`reward.kind17`).

## Correction

- **Each kind is its own object.** `object_id = map_key = object:item.reward.kindNN`; the shared parent is gone.
  - Each kind is one source record and one authentic tile (family 12, base $0A5A, compositor 2, anim $13–$23, codes $A5A–$A71).
  - The source data has no animation alternatives for any kind, so no frame selector is shown. No frames were invented.
- **Everything is per kind:** row, decoded thumbnail, header, source colours, arcade and Genesis previews, mapping status and authoring.
  - Authoring writes only that kind's existing key, so no stored decision moved.
  - Test 2.0/3.0 already held 11 per-kind mappings.
- **Names:**
  - Every kind uses the joined model's canonical name, "Gameplay Reward Kind NN".
  - Tighe visual aliases are shown beside it: Kind 01 "Blue Crystal" (existing) and Kind 03 "Orange Crystal".
  - The Kind 03 alias comes from Tighe's description in this prompt. It is recorded in `appearance_authority.HUMAN_ALIASES` with provenance `TIGHE_VISUAL_IDENTIFICATION`.
  - No other names were assigned.
- **R3-S1 workspace:** rewards were already individual. They now use the same names and aliases ("Reward item — kind 3" → "Gameplay Reward Kind 03 · “Orange Crystal”").
- **Bestiary:** rebuilt with 17 individual reward cards, Kind 01 and Kind 03 aliases, and no parent object. Two descriptive strings were updated to match:
  - `rastan_actor_graphics_manifest.json`
  - `h25_death_and_effect_families.tsv`

  The rebuild also picked up the committed decompilation census (`gamewide_coverage_summary.json`, 12-04): 28.0% fully decompiled. The previous HTML still showed the older 24.2%.
- **Not consumed:** Cody's 0320 inventory and the workload manifest were neither read nor modified. The manifest is unchanged since 12:18, before 0320 started.

## Verification

`tools/graphics_editor/verify_reward_identities.py` passes **15/15**. It drives real headless Chrome against a disposable copy, and production profiles stay byte-identical. Evidence is in `analysis/graphics_optimizer/palette_composer_rewards_0321/`.

**Model and list**

- The model has 17 objects with one usage each and codes $A5A–$A71.
- The "All sprites" list shows 17 rows, Kind 01…17, each with its own decoded thumbnail (17 distinct images).
- Aliases appear only on Kinds 01 and 03.

**Selection**

- Selecting Kind 01 and then Kind 03 selects two separate objects.
- Each has its own header, colours and preview, and neither shows a frame dropdown.
- No reward row offers a selector that switches identities.

**Mapping and authoring**

- Each row's mapping status matches its own profile key.
- Authoring Kind 03 (pen 2 → Line 0 entry 15) changes only Kind 03, and Undo restores it.

**Stage views and Bestiary**

- The R1-S1 stage view lists its 12 present kinds individually.
- R3-S1 uses the same names, and Kind 03 is "Orange Crystal" with no frame selector.
- The Bestiary has 17 cards and both aliases.

**Regressions** (written to scratch folders, so earlier evidence is unchanged):

| Verifier | Result |
|---|---|
| 0312 workspace | 31/31 |
| 0313 family authoring | 26/26 |
| 0315 unmapped authoring | 27/27 |
| 0317 navigation | 24/24 |
| R3 rosters | 25/25 |
| `test_appearance_authority.py` | pass |
| `test_joined_model.py` | 19/19 |
| `test_sprite_family_authoring.py` | 13/13 |
| `verify_death_item_families.py` | 15/15 (updated to the per-kind model) |
| `verify_0091_handoff.py` | RW1–RW6 pass |

`verify_0091_handoff.py` still fails HZ1, the R1-S2 $09EA spike check. That failure is pre-existing: it fails identically against the backed-up v0.10.0 editor.

## Files

- **New:**
  - `tools/graphics_editor/verify_reward_identities.py`
  - the evidence folder above
- **Modified:**
  - `server.py`
  - `app.js`
  - `workspace.js`
  - `sprite_family_authoring.py`
  - `appearance_authority.py`
  - `index.html` (v0.11.0)
  - `verify_death_item_families.py`
  - `verify_0091_handoff.py`
  - `verify_stage_navigation.py` (`--outdir`)
  - `tools/graphics_optimizer/build_bestiary.py`
  - `docs/design/rastan_actor_graphics_manifest.json` (one description string)
  - `analysis/actor_decompilation/h25_death_and_effect_families.tsv` (one description string)
  - the regenerated `docs/design/rastan_actor_bestiary.html`

**Backup:** `/home/tighe/rastan-backups/palette_composer_0321_pre_20261211_124243/` (v0.10.0 editor and all profiles, SHA-256 verified, `RESTORE.md`).

**Scaffolding:** none. No profile, palette decision, generator, runtime or build was changed.

## Remaining

- Human names for Kinds 02 and 04–17 are not established; they show their kind number and real thumbnail.
- Kinds 12–17 have no mapping in Test 2.0/3.0 yet.
- OPEN-006 remains open. No build, commit or push.
