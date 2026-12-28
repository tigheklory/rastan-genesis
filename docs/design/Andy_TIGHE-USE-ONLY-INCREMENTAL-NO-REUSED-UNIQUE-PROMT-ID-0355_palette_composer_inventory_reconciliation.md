# Palette Composer inventory reconciliation

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0355 · Andy · INFRASTRUCTURE · Palette Composer **v0.20.0** (was v0.19.3) · Build produced: NO · ROM: N/A

The Sprites list now comes from a single reconciled authority. Each subround shows its own objects; proven-absent objects are not listed; unproven placements have their own section; superseded placeholders and raw research records are in a collapsed research section. Every pre-0355 mapping key still resolves.

## Phase 0

- **Read:** RULES, ARCHITECTURE, the native-replacement policy, KNOWN_FINDINGS (preamble and deferred appendix), OPEN/CLOSED_ISSUES, AGENTS_LOG through Cody 0353, and the 0341–0353 reports. The governance files are unchanged since 0352.
- **KF-107** (CONFIRMED; R3-S1 falling water = the `$01FC` marker pair, bank `$3F`): applied. The R3-S1 water stays the Test 3.0 progressive family `hazard.r3.01fc`; the R1-S2 stream (bank `$4F`) is a separate variant.
- **KF-108** (CONFIRMED; shared template bytes ≠ same identity): applied. Identity joins use the capture's schedule family, marker chain or record type, never a shared base. Base `$0275` (bat death and generic burst) and `$019D` therefore stay unjoined.
- **KF-109** (CONFIRMED, **HIGH**; later scripted variants need caller and marker context): treated as canonical. Census placements still marked `needs_requalification` are not promoted; they stay UNRESOLVED (provisional).
- **Not applicable:** KF-105, KF-106 and the runtime HIGH hazards (KF-001…), as this is offline editor work. DEF-001–005 do not apply.
- **Contradiction status:** none with a CONFIRMED or STRONG finding. The manifest-vs-census disagreements (for example `marker.0x0235` PROVEN_ABSENT in R1-S2 against the census installer route) are data-source disagreements. They are resolved by the established 0341/0343/0345 precedence, now applied everywhere.
- **Issues:** OPEN-006 and OPEN-024 remain open; none touched, opened, closed or deferred.

## Root causes (confirmed)

All five are reproduced by the same verifier on the pre-0355 editor (8/19, `before_results.json`).

1. **Appearance was evaluated for the wrong subround.**
   - `server.build_oracle` enriched each usage with its home-subround status (`enrich(subround=u.subround)`), and `app.js renderList` used that whenever present.
   - Every object proven in its own stage was therefore "present" everywhere: the R1/R2 bosses, the R1 knight variant, and the R1-S2 fire and water appeared in all nine stages, and R3-S3 showed three boss groups.
2. **Several independently maintained appearance tables.**
   - The consumer accounting merged the manifest with the 0341 R3-S2 source evidence and the 0343/0345 census evidence, but only inside `/api/local_sprite/accounting`.
   - The inventory, the "not editable here yet" roster and the occupancy panel read the raw manifest.
   - The R3-S2 Flying Demon was therefore PROVEN_ABSENT for accounting, but UNRESOLVED (listed, and a roster and occupancy member) everywhere else. The R1-S2 spike plate was PROVEN_ABSENT in the roster but present in the list.
3. **New discoveries were appended, never joined.**
   - Per-round scene captures (R2/R3 field rosters, castle marker chains, R3 scripted bats/demon, R3 boss) had no identity. They rendered as their own rows while the same identity also appeared under "not editable here yet".
   - Placeholders already superseded by a canonical object (`$0A5A`/`$0A73` compositor-2 captures, the raw producers `$0236`/`$0266`, the dormant `$0DAB` slot record) stayed in the authoring list.
4. **Coverage gaps.**
   - Census sections outside the 0343/0345 tables were never exposed: the spike plate in R2-S2/R3-S2/R4-S2, and the type-`$0C` weapon pickups.
   - Provisional census placements were hidden in research-only view.
   - PC080SN Layer-A fire and water were listed as sprites.
5. **Source pens came from the selected frame only.**
   - `used_colors` was per frame, and one mapping key spans many frames, facings and stage variants.
   - Floor spears `$3C`: the default frame lacks pens 7 and 9 (tip tile `$0267`).
   - Floor spears `$3D`: Tighe's saved map covers pens 2–7, exactly the first frame of the R3-S2 `rec63-64` variant (caps `$0A14`/`$0A15`), so the R3-S1 caps' pens 1, 8, 10 and 12 (`$0A0D`/`$0A0E`) were never shown.
   - This is the Build 0610 omission Cody reported.

## Fix

| Layer | Change |
|---|---|
| `tools/graphics_editor/inventory_authority.py` (new) | The one rule. `stage_evidence(sr)` is the 0341/0343/0345 merge, previously private to the accounting endpoint. `overlay()` applies the established precedence: source evidence replaces manifest UNRESOLVED, census presence or provisional reopens a manifest ABSENT, and manifest PROVEN/CONDITIONAL is never weakened. It also: derives the R3-S1 demon routes from the passed 0341 check (records 47/51/59 → CONDITIONAL); classifies categories; lists superseded, Layer-A and research records with their reasons; computes per-usage eligibility for all 18 subrounds; and builds the cross-frame pen union. |
| `joined_model.py` | `set_appearance_overlay` / `appearance()` / `status()`, used by `identity`, `roster`, `occupancy` and `line_release`; `legality()` and `manifest_identity_count` still report the manifest. Resolver aliases for the scene captures (schedule family, marker chain, record type) and the three pickup keys. `set_display_names` for identified marker bases; the manifest name is kept as `manifest_canonical_name`. |
| `r1s2_environmental_actors.py` | Census families gained `frame_filter`, `bank_keys`, `section_status` and `extra_sections`. New families: spike plate R2-S2/R3-S2/R4-S2 on the existing 0343 cap/body keys; Axe/Hammer/Fire Sword pickups (bank `$33`, base `$050B`). |
| `server.py` | Installs the overlay. Each usage carries `inventory` (category, view, disposition, note) and `appearance_by_sr`. Applies the pen union. `objects` gain research dispositions. `_local_sprite_ctx_inputs` uses `inventory_authority.stage_evidence`. Provisional census sections are authoring rows of their stage. |
| `app.js` | The Sprites list reads `appearance_by_sr[<selected stage>]`. Categories, in order: Player and equipment, Enemies, Weapon pickups, Gameplay rewards, Environmental hazards, Bosses and components, Projectiles and effects, HUD and presentation. Proven-absent objects are not listed. "Unconfirmed in &lt;stage&gt; — placement not proven" is a separate, still-authorable section. A collapsed "Research and not-yet-editable records" holds the roster rows without a variant in this stage, the occupancy panel, superseded placeholders, unresolved identities and raw producers. Variants are chosen per stage. Source colours from other frames are marked `*`. |
| `workspace.js` | The Test 3.0 R3-S1 inventory reads the same `appearance_by_sr`, excludes research/Layer-A rows and does not repeat identities the progressive workspace already lists. Census family key fixed for existing entries. |
| `style.css`, `index.html` | v0.20.0, cache-buster `?v=0355`. |
| 8 verifiers | Version lists accept v0.20.0 (0342, 0343, 0345, 0346, r3s2 accounting, local population, subround mapping, scene-line authoring). |

Unchanged: the workload manifest, Cody's census, Test 3.0 and every other profile, the palette registry, production code, native producers, numbered ROMs and the build counter (SHA-checked by the verifier).

## Inventory results (Baseline; Test 3.0 identical except R3-S1, which uses the progressive workspace)

| Context | Authoring rows before | after (of which unconfirmed) | Research / not-editable after |
|---|---|---|---|
| no stage | 37 + 4 | 66 (all objects, one row each) | 12 |
| R1-S1 | 40 | 33 (5) | 17 |
| R1-S2 | 34 | 28 (9) | 22 |
| R1-S3 | 22 | 16 (7) | 17 |
| R2-S1 | 45 | 33 (7) | 27 |
| R2-S2 | 29 | 24 (8) | 26 |
| R2-S3 | 20 | 14 (5) | 26 |
| R3-S1 | 48 (Test 3.0: 82) | 38 (5) (Test 3.0: 55 (7)) | 28 |
| R3-S2 | 33 | 25 (7) | 26 |
| R3-S3 | 25 | 17 (8) | 25 |
| All sprites | 82 | 66 | 24 |

The lists are shorter because of the corrected associations and joins. No graphical resource was removed: all 89 pre-0355 authoring mapping keys are still served (check 7). Seven left the authoring list:
- five `$0A5A`/`$0A73` compositor-2 placeholders, which had no decode and were never authorable;
- the two Layer-A terrain rows.

Seven became authorable: the ceiling press, sliding hazard, pulsing column and marker-`$48` rock block (previously research-only), and the three pickups.

The machine-readable before/after record for all 71 affected entries is `analysis/graphics_optimizer/inventory_reconciliation_0355/reconciliation.json`. Each entry has: previous ID, canonical ID, classification, stage associations before and after, per-stage status, disposition, evidence, mapping key and its effect, and reason. Dispositions: 45 corrected, 12 restored, 8 superseded, 4 unresolved, 2 reclassified.

### Corrected stage associations (examples)

| Object | Before | After |
|---|---|---|
| Round 1 boss body + auxiliary | all 9 stages | R1-S3 (plus the R1-S3 death effect) |
| Round 2 boss body + auxiliary | all 9 | R2-S3 |
| Round 3 boss | R3-S3 (and duplicated as "not editable") | R3-S3, joined to `boss.r3.body` / `boss.r3.auxiliary` |
| Green Sword Knight family | all 9 (R1 variant) | R1-S2 / R2-S2 / R3-S2, each with its own castle variant selected |
| Flying Demon | R1-S1, R1-S2, R2-S1, R2-S2, R3-S1, **R3-S2**, R3-S3 | **not R3-S2** (PROVEN_ABSENT, 0341); R3-S1 CONDITIONAL (routes 47/51/59); R1-S2/R2-S2/R3-S3 unconfirmed (manifest UNRESOLVED) |
| Field families 0/1/3/4/5/6/8/11 | generic R1 row + separate "R2-S1/R3-S1 field actor · base $xxxx" rows | one row per family; the stage's capture is selected as its variant |
| Cave block (R1) | R1-S1, R1-S2, R1-S3 | R1-S1 confirmed; R1-S2/R1-S3 **unconfirmed** |

### Identified objects restored to authoring

| Object | Stage(s) | Status | Mapping key | Native producer |
|---|---|---|---|---|
| Suspended spike plate `$0235` (cap `$43` / body `$4C`) | R2-S2, R3-S2, R4-S2 | UNRESOLVED (provisional census placement) | existing 0343 cap/body keys | Cody's 0351 plate producer resolves these keys for its qualified stages |
| Axe pickup (`$BF`–`$C1`, codes `$0511`–`$0515`) | R1-S1 (0353 route `$045ADE`), R3-S1, R6-S2 | CONDITIONAL / CONDITIONAL / provisional | `object:pickup.axe` | not consumed yet (0353 lookup reuses the R3-S1 progressive pieces) |
| Hammer pickup (`$C2`–`$C4`) | R3-S1, R6-S1 | CONDITIONAL / provisional | `object:pickup.hammer` | not consumed |
| Fire Sword pickup (`$BC`–`$BE`) | R3-S1 | CONDITIONAL | `object:pickup.fire_sword` | not consumed |
| Ceiling press `$0236`, sliding hazard `$0546`, pulsing column `$05E9`, marker-`$48` rock block | R1-S2 / R2-S1 / R2-S1 / R2-S2 (+R4/R5/R6) | UNRESOLVED (provisional) | 0345 keys | none |

- **Pit-flame-type `$0224` in R2-S2:** now the `marker.0x0224` identity (CONDITIONAL in R2-S2), so it no longer appears twice.
- **R3-S1 falling water, pit flame, rope and `$09EA` rocks:** authorable in Test 3.0's R3-S1 workspace under "not mapped in Test 3.0 yet" (progressive families `hazard.r3.*`). This is not an editor gap. Cody 0353 found the missing R3-S1 water map is a profile-data gap. The legacy list points there rather than creating a second, competing key.

### Reclassified and superseded

- **R1-S2 fire and standing water (PC080SN Plane-A):** reclassified out of Sprites. R1-S2 Layer A has the fire block (bank `$014`, 16 patterns, tiles `$093A`–`$0949`) and the pool (bank `$01F`, 25 patterns). No profile had a mapping under the old keys.
- **`$0A5A` placeholders** (R2-S1, R3-S2): superseded by Gameplay reward kinds 01–17 (base `$0A5A` mode 2).
- **`$0A73` placeholders** (R2-S1, R3-S1, R3-S2): superseded by `effect.ordinary_death` (base `$0A73`).
- **Producer `$0236`:** superseded by the telescoping ceiling press.
- **Producer `$0266`:** superseded by floor spears marker `$46`, plus the census-unresolved marker-`$6C`/`$6D` resource.
- **actor_2c8 slot-0 dormant `$0DAB`:** superseded by the brick column overlay.
- **Manifest placeholder names:** replaced for identified bases; the manifest name is kept.

## Remaining unresolved identities and placements (with the missing evidence)

| Record | Missing |
|---|---|
| Producer `$0234` | Control-flow and live-marker qualification of the census installer candidate (base `$0234`, marker `$4D`, constructor `$045248`, PC `$046654`). R1-S2 has two corrected `$4D` cells. |
| R1-S2 floor-spike visual (Tighe) | An R1-S2 marker-`$46` → base-`$0266` live join. R1-S2 has eight `$46` cells and the R1/P1 corpus saw producer `$0266` at section `$11`, but the census joins spears only in R3-S1. Candidate: floor spears. Not merged. |
| R1-S2 ceiling spike / crusher visual (Tighe) | Tighe's confirmation that it is the telescoping press `$0236` (R1-S2 record 16, `$0467F8`), plus requalification of that census placement. Not merged. |
| Family-8 rope climber R1-S2 | A source route (manifest family 8 PROVEN_ABSENT in R1-S2). |
| Cave block in R1-S2 / R1-S3 | No `$48` or `$6E` backing cells in records 16–22 (corrected census), so no marker route. Absence still needs proof that no R1-S1 block survives the R1-S1 → R1-S2 transition (an actor-RAM clear like 0341's `$03A67A`). Kept UNRESOLVED. |
| Census `needs_requalification` placements | 0339 requalified R1-S1 only: press R1-S2/R4-S2, slider and column R2-S1/R5-S1, rock R2-S2/R4-S1/R6-S1, plate R3-S2/R4-S2, spears R3-S2. Plate R2-S2 has scripted installers but no live qualification. |
| Rewards 08/09/17, specialized deaths `$019D`/`$09DC`, HUD, R3-S1 `$019D` and R3-S2 `$0275` captures, scripted `$0D`/`$16`/`$12`/`$1C`/`$1D`/`$0D06` | Unchanged manifest UNRESOLVED / NO_SCHEDULE. Listed as unconfirmed or research, and their palette entries stay reserved. |
| Ordinary enemy death, Fire Sword shots, parent-linked fire | No legacy graphics in the editor (the R3-S1 progressive families cover R3-S1). Listed under "not editable in this view". Saved key `object:effect.item_drop_death` was already unresolvable before 0355. |

The underlying arcade census is **not** complete.

## R3-S2 Flying Demon

- **Before:** the manifest cell (UNRESOLVED) governed the list, roster and occupancy. Only the accounting endpoint applied the 0341 proof.
- **Now:** `joined_model.appearance('enemy.flying_demon','R3-S2')` = PROVEN_ABSENT, source `r3s2_consumer_evidence` (manifest UNRESOLVED kept alongside). Specifically:
  - no row in either profile;
  - not in the R3-S2 roster;
  - no R3-S2 occupancy;
  - all 14 accounting readers of Test 3.0's `usage:flying_demon:bank0x35` on Line 1 are classified `absent` (check 4).
- **R3-S1:** CONDITIONAL from the same passed derivation (records 47/51/59 within band 46–61).

## Floor-spear source pens

Every usage of a mapping key now lists the key's union of opaque pens across all frames, facings and stage variants (`inventory_authority.union_pens`):
- `$3C` = 1, 2, 3, 4, 5, 6, **7, 9**, 12.
- `$3D` = **1**, 2–7, **8, 10**, 11, **12**, 13, 14.

Pens not in the shown frame are marked `*` with their stages. The union is skipped only where `src_index` is a per-frame composite slot: the multi-palette castle captures (`$0224`, `$00F4`, `$09EA`, rope climber) and R2/R3 field captures, which are reported in `pen_union`. No destination was invented and Tighe's saved maps are untouched. To cover tiles `$0267` and `$0A0D`/`$0A0E`, the `$3C` map needs pens 7 and 9, and the `$3D` map needs pens 1, 8, 10 and 12.

## Weapon pickups

- **The pickups are their own objects:** type `$0C`, base `$050B`, mode 0, selectors from the pickup offset at `$042A46`–`$042A66`.
- **Codes:** Fire Sword `$050B`–`$0510`, Axe `$0511`–`$0515` (matching Cody 0353), Hammer `$0516`–`$0518`. These are disjoint from the equipped weapons (`$046E`–`$049C`, `$06E0`).
- **Shared bank `$33`:** they share arcade palette bank `$33` with Rastan and his equipped weapons. The relationship is reported on the row, and the keys are not merged (separate producers, 0353).
- **Historical placeholders:** "Scripted weapon pickup (type `$0C`)" is now covered by the three pickups. "Scripted type `$0D`" stays an unresolved research row (census: live owner not joined; KF-108 shared template).

## Verification

`tools/graphics_editor/verify_inventory_reconciliation_0355.py` drives real Chrome (CDP) against the editor's own server on a copied policy directory, using a disposable branch of Test 3.0 (`inventory0355_disposable`).

- **Pre-0355 editor (shadow root):** 8/19 — the defects reproduced.
- **0355:** **20/20**.

Checks: 1–18 as specified, plus "saved disposable profile passes v2 validation" and "production profiles, palette registry, workload manifest and census byte-identical". Evidence in `analysis/graphics_optimizer/inventory_reconciliation_0355/`:
- full-height list screenshots for Baseline and Test 3.0, with no stage, each of R1-S1…R3-S3, and All sprites (`*.png`, `before_*.png`);
- `inventory.json` / `before_inventory.json`;
- `oracle.json` / `before_oracle.json`;
- `results.json` / `before_results.json`;
- `reconciliation.json`.

Unit tests: `test_joined_model` 19/19 and `test_appearance_authority` all pass (the manifest identity count stays manifest-based). `test_sprite_family_authoring` OK, `test_analyze_palette_residency` OK, `test_progressive_profile` the same 3 pre-existing failures.

**Regressions** (current editor, same Test 3.0 revision 9 data as 0352):

| Suite | 0352 | 0355 | Difference |
|---|---|---|---|
| 0352 opaque black | 21/21 | 21/21 | — |
| 0333 subround mapping, family authoring, unified workspace, stage navigation | all pass | 22/22, 26/26, 30/30, 24/24 | — (0333 timed out once at boot in the batch; it passes when rerun alone) |
| 0349, 0342, 0341, 0338, 0326 | 18/19, 13/17, 12/17, 3/5, 20/21 | same | — |
| 0348 | 11/15 | 11/15 | Fixture fix: its "existing sprite" step took the first listed row, now Rastan (category order); it now skips player/weapon rows, matching its original knight target. |
| 0346 | 16/20 | 14/20 | +2, intended: the fixture asserts the provisional R3-S2 spears are "All sprites only"; 0355 lists them under "Unconfirmed in R3-S2" (authorable, PROVISIONAL). |
| 0345 | 24/28 | 20/28 | +4, intended: the same "provisional = All sprites only" rule (rock block, press, slider, column). Fixture scoped to its five families (the 0355 plate and pickup families were outside it). |
| 0343 | 21/22 | 17/22 | +4, intended: R2-S2/R3-S2/R4-S2 plate variants deliberately share the 0343 cap/body keys (the keys Cody's 0351 producer resolves), so "no other usage claims the keys", "absent from R2-S2/R3-S2" and the key-wide status/colour equalities no longer hold. The R1-S2 statuses are unchanged (CONDITIONAL_PROVEN). |

- **Unchanged pre-existing failures:** stale fixtures that assume families Tighe has since mapped (composite "before mapping", Undo/new key, existing decisions), and the "generator output byte-identical" checks (Build 0610 now consumes those keys).
- **Census-colour equality checks:** these fail by design — per-frame source colours are now the key's all-frame union (§8). The union colours come from the usage's own census bank.


**Limitations:**
- R4–R6 are not browser-navigable in the editor; their appearance data is computed (all 18 subrounds in `appearance_by_sr`) but not browser-verified.
- The pen union does not apply to per-frame composite-slot captures (pre-existing schema).
- The R3-S1 environmental actors are reachable only through the Test 3.0 workspace.

## Architecture compliance

Offline editor infrastructure only: Python and JavaScript under `tools/graphics_editor`, plus evidence and documents. No production runtime code, native producer, ROM, numbered artifact or build counter changed. Accordingly:
- **Semantic cut, PC080SN/PC090OJ chip-tail retirement, transitional compatibility:** N/A — no arcade execution path, chip emulation or compatibility layer is created, kept or removed.
- **§9 native implementation review:** N/A — no native implementation exists in this change.

The editor reads the original-arcade evidence (census, 0341 derivation, manifest) read-only.

## Preservation

- **Backup** (before any edit): `/home/tighe/rastan-backups/palette_composer_0355_pre_20261215_104331/` (SHA256SUMS OK, EXTRACT_MATCH, 16 live profile hashes; Test 3.0 `c10ef9f5…`).
- **Profiles:** Test 3.0 and all profiles are byte-identical. Saved mappings, many-to-one plate maps, overrides, progressive bindings, the opaque-black rule (check 16), Line-2/Rastan protection, animated entries and Layer A/B are unchanged.
- **Other work:** Cody's census, Bestiary and production work, and the audio work, were not touched.
- **Live server:** my server on port 8770 was restarted and serves v0.20.0.

## USER MUST VERIFY

1. Reload the editor (v0.20.0, Baseline) and step R1-S1 … R3-S3. Each stage should list only its own boss room, its knight variant and no PC080SN rows. R3-S2 should have no Flying Demon.
2. In R2-S2, open "Unconfirmed in R2-S2": the spike plate (`$43` cap / `$4C` body) and the marker-`$48` rock block are there and authorable.
3. In R1-S1, "Weapon pickups → Axe pickup" sits next to "Player and equipment → Axe" as a separate object.
4. In Test 3.0, R3-S2 → Floor spears `$3D`. Source colours now include pens `1* 8* 10* 12*`; map them to finish the Build 0610 cap tiles. Do the same for `$3C` pens `7* 9*`.
5. Open "Research and not-yet-editable records" to review the unresolved records and say whether the R1-S2 "ceiling spike / crusher" you saw is the telescoping press `$0236`.

## Status

- Root cause confirmed: **YES** · Fix implemented: **YES** · No unrelated changes: **YES**
- Open/Closed Issues Impact: touched none; opened none; closed none; deferred none (OPEN-006, OPEN-024 remain open).
- KNOWN_FINDINGS impact: Option A — no new finding to index, because this is INFRASTRUCTURE.
- No commit or push.
