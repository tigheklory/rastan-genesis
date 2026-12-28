# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0345 — Remaining census environmental actors in the Palette Composer

**Agent:** Andy · **Classification:** INFRASTRUCTURE (offline editor only) · **Editor:** Palette Composer v0.17.0 → **v0.18.0**
**Build produced:** NO · **ROM:** N/A · **Commit/push:** NO

> **Correction (PROMT-ID-0346):** this report's floor-spear statements are wrong. `hazard.r3.0266` is not the floor
> spears: it pools every base-$0266 route, and its default frame is the unpositioned seed. The real spears are the
> separate family described in [the 0346 report](Andy_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0346_floor_spear_inventory.md).

## Outcome

All six targets can now be inspected and palette-authored in the Palette Composer.

- **Five families** come from Cody's census through the 0343 adapter and mechanism.
- **The floor spears** were already a complete R3-S1 entry and were verified, not duplicated.
- **Colours:** none were chosen for production; no palette capacity work was done (per Tighe's 0345 directive).
- **Untouched:** native producers, runtime assembly, audio and Layer B are unchanged.

## Phase 0

| Finding | Confidence | Applicability | Use here |
|---|---|---|---|
| KF-107 (R3-S1 falling water = $01FC marker pair) | CONFIRMED | GLOBAL | The R3-S1 water and the floor spears' R3-S1 context remain separate; no conflict. |
| KF-108 (shared template bytes, different record types) | CONFIRMED | GLOBAL | Identities are qualified by constructor and marker, so the $0179 R1 block and the marker-$48 materialization are kept apart. |
| KF-109 (later scripted variants need caller and marker context) | CONFIRMED, HIGH hazard | GLOBAL | A stored marker hit is not proof of visibility, so census placements that "need requalification" stay **PROVISIONAL**. |

- **Deferred appendix:** not used (DEF-001 is unrelated).
- **Contradictions:** no CONFIRMED or STRONG finding is contradicted, so no STOP.
- **Workload manifest:** it contradicts the census for some placements (see below). Those are PALTOOL ledger statuses, not KNOWN_FINDINGS, and are reported without being changed.
- **Open issues:** OPEN-006 and OPEN-024 remain open; this task changes neither.

## Source evidence (read-only)

- **Census:** `analysis/graphics_optimizer/cody_pc090oj_census/census.json`. The run verifies its SHA is unchanged.
- **What was taken from it:**
  - frames and components (codes, positions, flips, opaque pens);
  - per-piece palettes (bank, ROM source address, 16 RGB);
  - selector, phase and step labels;
  - the corrected per-subround appearance entries.
- **Not modified:** Cody's census, its generator, the Bestiary and the workload manifest.

## Families

### Families added or completed

| Target | Composer key → existing identity | Frames per census stage | Arcade bank | Appearance |
|---|---|---|---|---|
| Breakable rock block $0179, R1 | **existing** `usage:cave_block:bank0x3C` → `env.cave_block.r1` | R1-S1: 4 (seed + breakup 1–3) | $3C | source-qualified (record 1), conditional |
| Rock block $0179, marker-$48 materialization | `object:env.rock_block_0179.marker48` → `marker.0x0179.r6` | R2-S2 / R4-S1 / R6-S1: 4 each | $4C (R2-S2), $3C | PROVISIONAL |
| Telescoping ceiling press $0236 | `object:env.ceiling_press_0236` → `marker.0x0236` | R1-S2 / R4-S2: 41 each (seed + extend 1–40 = retract 80–41) | $4C | PROVISIONAL |
| Sliding four-piece hazard $0546 | `object:env.sliding_hazard_0546` → `marker.0x0546` | R2-S1 / R5-S1: 25 each (seed + advance 1–24 = return 48–25) | $3E | PROVISIONAL |
| Pulsing contact column $05E9 | `object:env.pulsing_column_05e9` → `marker.0x05E9` | R2-S1 / R5-S1: 4 live poses each | $3F | PROVISIONAL |
| Brick column overlay $0DAB | `object:env.brick_column_0dab` → `marker.0x0DAB` | R1-S1: 1 (13-piece composite) | $3D | source-qualified (record 15), conditional |
| Floor spears, marker $46 (base $0266) | **existing** R3-S1 Test 3.0 audit entity `hazard.r3.0266` | R3-S1: 70 decoded frames | $33 / $3C / $3D, one mapping each | existing R3-S1 entity, unchanged |

### Identity notes

- **No new stable IDs.** Five resolver aliases point the new keys at existing manifest identities.
- **Rock block, R1-S1:** the frames join the existing cave-block row (same object and the same generator-consumed key), so the census adds frames rather than a second rock block.
- **Rock block, other stages:** PALTOOL-009 keeps the marker-$48 materialization a distinct identity. The R2-S2, R4-S1 and R6-S1 placements therefore map to `marker.0x0179.r6`.
- **Rock block palette:** banks $3C and $4C read the same ROM palette ($050162), so one mapping covers the frames in both banks.
- **Multi-bank objects:**
  - none of the five census families mixes banks within a frame;
  - the generic per-bank split (`<key>.bank0xNN`) therefore did not trigger;
  - the 0343 plate (cap $43 / body $4C) and the floor spears ($33/$3C/$3D) keep one mapping per bank.

## Appearance handling

- **Source-qualified sections:** these are census sections with `live_qualified_records`.
  - The status is CONDITIONAL_PROVEN.
  - They are listed in that stage's **This stage** list.
- **All other sections:** these are `needs_requalification` placements.
  - The status is `UNRESOLVED`, with the label "PROVISIONAL placement — graphics proven; census placement needs requalification".
  - They are listed only under **All sprites**, with a provisional row badge, variant label and preview banner.
  - They stay fully authorable.
- **Stage accounting:** `census_evidence(subround)` feeds the stage consumer accounting.
  - A provisional placement can only reopen a manifest PROVEN_ABSENT to UNRESOLVED, which keeps an authored stage mapping from being treated as free.
  - It never promotes a placement.

### Manifest statuses that the census contradicts

| Identity | Stage | Manifest | Census |
|---|---|---|---|
| `marker.0x0DAB` | R1-S1 | PROVEN_ABSENT | live-qualified record 15 |
| `marker.0x0236` | R1-S2 | PROVEN_ABSENT | provisional record 16 |
| `marker.0x0179.r6` | R2-S2, R4-S1 | PROVEN_ABSENT | provisional |

- These sit alongside the 0343 `marker.0x0235` and `marker.0x01FC` contradictions.
- The manifest names `$0DAB` "torch program $74"; the census calls it a brick column overlay (selector $74).
- Changing the manifest or Bestiary needs Tighe's approval.

## Full Genesis composite

- **Component list:** every census usage carries `env_components`, which gives each palette component's key, bank, pens and natural colours.
- **Rendering:**
  - The Genesis preview sends the edited component's mapping as `target`.
  - It sends every other component's authored mapping as `targets`.
  - The server renders each piece with its own component's mapping.
  - An unmapped component keeps its arcade colours.
- **Status line:** shown under the preview, for example "plate body · bank $4C: NOT MAPPED — arcade colours shown", or "mapped · Line N".

## Native producer limitations

- **New keys:** no native producer consumes the five new keys. `gen_reindexed_pc090oj` reads only generator-consumed root keys, and the generator output is byte-identical with all of them authored.
- **Existing cave-block key:** it was already consumed. The census frames only add previews, and its mapping is untouched.
- **Floor spears:** adding them through the existing R3-S1 family flow is consumed by the existing R3-S1 Test 3.0 producer, as for any R3-S1 family. The verifier confirmed that the output generates.
- **Stage-only mappings** stay `authored_pending_native_producer`.

## Files

- **New:**
  - `tools/graphics_editor/verify_census_environmental_actors_0345.py`
  - evidence in `analysis/graphics_optimizer/census_environmental_actors_0345/`
- **Modified:**
  - `r1s2_environmental_actors.py`: `CENSUS_FAMILIES`, `census_families()`, `census_evidence()`; the 0343 API is unchanged.
  - `server.py`:
    - `census_environmental_usages()`, `_env_components()`, `_scene_for_subround()`;
    - census appearance override;
    - multi-component render;
    - stage evidence supplement;
    - `comp_key` and `env_components` on the 0343 usages.
  - `joined_model.py`: five aliases.
  - `local_sprite_population.py`: provisional evidence can reopen a manifest PROVEN_ABSENT as UNRESOLVED.
  - `app.js`: stage scoping, provisional labels and badge, appearance banner, full composite and component status.
  - `workspace.js`: scoping.
  - `index.html`: v0.18.0.
  - Version lists in the 0326, 0333, 0338, 0341, 0342 and 0343 verifiers.
  - `AGENTS_LOG.md`.
- **Backup:** `/home/tighe/rastan-backups/palette_composer_0345_pre_20261213_115304/`, taken before any edit. Checksums pass and the extract matches exactly.

## Verification

**`verify_census_environmental_actors_0345.py`: 28/28** in a real browser on a disposable Test 3.0 copy.

- **Inventory and identities:**
  - 157 usages, every ID unique;
  - every key resolves to its existing identity;
  - no duplicate claims;
  - the cave block's R1-S1 frames sit in the existing family.
- **Appearance:**
  - source-qualified vs PROVISIONAL is correct for every section;
  - provisional families are absent from **This stage** in R1-S1, R1-S2, R2-S1, R2-S2 and R3-S2 (R4-S1, R4-S2, R5-S1 and R6-S1 aren't offered stages).
- **Per family:**
  - arcade and Genesis previews render;
  - frame selection changes both;
  - the Genesis preview matches the mapping;
  - mapped at the available scope: R1-S2 / R2-S1 stage-only, or game-wide where the stage authors on a shared context.
- **Full composite:** the plate shows the cap and body together, with unmapped components named.
- **Floor spears:** 70 frames and three banks, added through the existing flow; pre-existing bindings are unchanged.
- **Persistence:** Undo/Redo, then Save → Reload.
- **Existing decisions:** every pre-existing game mapping, root line, R1/R2/R3 context entry and Test 3.0 binding is byte-identical.
- **Offline checks:**
  - census colours at every pen;
  - arcade composites use only census colours;
  - the full-composite render uses only the cap and body mappings;
  - census SHA unchanged;
  - v2 validation passes;
  - generator byte-identical for the census keys;
  - production profiles, registry, manifest and census unchanged.

Regressions: see the AGENTS_LOG entry.

## USER MUST VERIFY

1. In **R1-S1 → This stage**, open the cave-entrance block and step to its "Frames (4)". Open the brick column.
2. In **All sprites**, open the following, step through their frames and compare them with the arcade:
   - ceiling press;
   - sliding hazard;
   - pulsing column;
   - rock block marker-$48 variants.
3. Map colours yourself (game-wide or stage-only). The Genesis preview and the component line under it show what is mapped.
4. Decide whether the manifest's PROVEN_ABSENT statuses above should be corrected, and whether $0DAB is a torch or a brick column.
