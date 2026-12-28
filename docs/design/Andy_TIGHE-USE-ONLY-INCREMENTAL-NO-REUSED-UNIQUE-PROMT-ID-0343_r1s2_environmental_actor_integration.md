# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0343 — R1-S2 falling water and suspended spike plate in the Palette Composer

**Agent:** Andy · **Editor:** Palette Composer v0.16.0 → **v0.17.0** · **Date:** 2026-12-13
**Scope:** two R1-S2 actor families · offline editor tooling · no build, ROM, counter, production profile, producer,
census, Bestiary, Layer B or manifest change.

## 1. Source evidence (read-only)

| Source | Used for |
|---|---|
| `analysis/graphics_optimizer/cody_pc090oj_census/census.json` (Cody 0336, corrected by 0337/0339) | `actors["r3-01fc"]` and `actors["environment-0235"]`, R1-S2 frames only; `variants` → `graphics` components (code, offset, flips, opaque pens) → `palettes` (bank, ROM source, RGB); `record21_environmental_join` (records 20 → 21) |
| `docs/design/Cody_…-0336_record21_environmental_installer.md` | Semantics: checkpoint/carried water routes, `$043984` rearm to base `$0235`, ordinal scan, states |

Neither file was modified. The verifier checks the census SHA before and after the run.

- **Falling water**, base `$01FC`, record 20.
  - Markers `$4B/$57/$58`, slots A5+`$02C8/$0308/$0348`; carried slots `$03C8/$0408/$0448`.
  - 23 R1-S2 poses: selectors `$87`–`$8F`, with position programs `$8A/$8C` taking graphics from `$89/$8B`.
  - Bank `$4F`, palette from ROM `$04FD42` (the castle initializer).
- **Suspended spike plate**, base `$0235`, record 21.
  - Installer `$043984` rearms the record-20 water slots as marker-`$45` hunters.
  - 33 R1-S2 compositions: seed selector `$91` plus selector `$92` extend steps 1–32. Each extend step equals
    retract step 65−n, giving 64 position-state bindings.
  - Cap: bank `$43` (`$04FE82`). Chain and plate: bank `$4C` (`$050162`).

## 2. Inventory before this task (no duplicates created)

| Existing entry | Relation |
|---|---|
| Manifest `env.falling_water.r1s2` (UNRESOLVED, no base) | **The water's identity.** The Composer key resolves to it. |
| Manifest `marker.0x0235` (R1-S2 PROVEN_ABSENT) | **The plate's identity.** Both component keys resolve to it. |
| Manifest `marker.0x01FC` (R1-S2 PROVEN_ABSENT) | Base-level technical identity. Not used for the R1-S2 stream (it stays `env.falling_water.r1s2`). Its absence claim is contradicted; see §5. |
| Composer `hazard.r3.01fc` (R3-S1 Test 3.0 family, bank `$3F`) | Same base, different stage and model. Kept separate and not merged. |
| Composer quarantined `Ceiling Spike / Crusher` and `Floor Spike` (`$09EA` graphics, research view, PALTOOL-005) | Tighe visual observations. **Not merged or promoted.** Whether the ceiling crusher is the `$0235` plate is for Tighe to confirm. |
| Composer Layer A `Water Pit` (PC080SN bank `0x01F`, `env.water_pool.r1s2`) | The standing pool: a different hardware path. Unchanged. |

## 3. Integration

- `tools/graphics_editor/r1s2_environmental_actors.py` (new) is a read-only adapter over the census. It raises an
  error rather than guessing if the expected join or actor entries are missing.
  - `frames()` returns the R1-S2 frames per family, ordered by selector or movement step.
  - `evidence()` returns the R1-S2 statuses (records, guards, constructors, scan witness, census report).
- `server.py`: `r1s2_environmental_usages()` adds 89 usages to `build_usages`:
  - 23 water usages, keyed `object:env.falling_water.r1s2`;
  - 33 plate cap usages, keyed `object:env.spike_plate_0235.r1s2.cap`;
  - 33 plate body usages, keyed `object:env.spike_plate_0235.r1s2.body`.

  Each usage carries the whole assembled frame, with every piece keeping its own census palette.
- **Why the plate has two keys:** banks `$43` and `$4C` show different colours at the shared pens 1, 2 and 12. One
  raw-pen mapping (the established one key / one line format) cannot reproduce both, so the plate is one identity
  with two palette components. The family list shows **one** row for it, with a variant selector (cap · bank $43 /
  plate body · bank $4C). Same-stage variant labels are disambiguated only when two would otherwise be identical.
- **Previews (`/api/render`):**
  - The arcade preview paints each piece with its census palette.
  - The Genesis (target) preview recolours only the selected component's pieces; the other plate component keeps
    its arcade colours.
- **Appearance:** for R1-S2 only, the usage block shows CONDITIONAL_PROVEN from the census. The manifest's status is
  kept alongside it (`manifest_appearance_status`, `source_evidence`). The workload manifest itself is unchanged.
- **Stage scoping:** these actors are listed only when R1-S2 is the selected stage, in both the Sprites list
  (`app.js`) and the Test 3.0 stage inventory (`workspace.js`). Before this rule, their R1-S2-specific status made
  them show in other stages.
- `joined_model.RESOLVER_ALIASES` gains three live-key → existing-identity aliases. No new stable IDs were created.
- **Consumer accounting:**
  - R1-S2 sprite operations use the census statuses for these two identities.
  - `classify_reader` lets an evidence entry flagged `supersedes_manifest_absence` replace a manifest PROVEN_ABSENT.
    That direction only adds protection, so authored plate entries stay protected.
  - The R1-S2 supplement never switches Layer A to the source-qualified model (`full_stage_only`), so the 0342
    behaviour stays R3-S2 only.
- `index.html`: v0.17.0, `?v=0343`.

## 4. Mapping support versus native consumption

| | Authorable | Consumed by a native producer |
|---|---|---|
| R1-S2-only mapping (`context_policies[PAL-R1-S2-…].usage_palette_mappings`) | Yes (0333 mechanism; status `authored_pending_native_producer`) | **No** |
| Game-wide mapping (root `usage_palette_mappings`) | Yes | **No**: `gen_reindexed_pc090oj` reads only the generator-consumed root keys, and there is no native R1-S2 `$01FC`/`$0235` producer |

The verifier confirms the production sprite generator output is byte-identical with all three mappings authored.

R1-S2's palette is fully occupied:
- Auto-fill correctly refuses new colours for the water (it would need 5–8 new entries) and for the plate body.
- The cap fits Line 0 entirely by exact reuse.
- The water and the body can only be mapped to the closest existing colours, which is lossy. The editor's own
  check flags colour pairs that then share an entry.

No production colour was chosen or saved.

## 5. Manifest contradiction (reported, not changed)

`marker.0x0235` and `marker.0x01FC` are R1-S2 **PROVEN_ABSENT** in the workload manifest. The basis is the
PALTOOL-010/011 note "round-1 marker chain materializes only the 'M' burst". Cody 0336 shows the Round-1 branch at
`$043984` writes base `$0235`, and the R1-S2 water uses base `$01FC`.

This isn't a KNOWN_FINDINGS CONFIRMED/STRONG entry, so the mandatory STOP doesn't apply. The manifest feeds the
Bestiary, so updating it is out of scope and needs Tighe's approval. The Composer applies the census in R1-S2 only.

## 6. Verification

`verify_r1s2_environmental_actors_0343.py`: **22/22**, real Windows Chrome, disposable Test 3.0 copy.
Evidence is in `analysis/graphics_optimizer/r1s2_environmental_actors_0343/`.

| Area | What passed |
|---|---|
| Inventory | 23 + 33 + 33 usages; all usage IDs unique |
| Identities | Resolve to the existing manifest identities; nothing else claims them |
| Appearance | Both CONDITIONAL_PROVEN in R1-S2, with the manifest's status shown alongside |
| Family list | One row per family; distinct plate variant labels; research rows and the R3-S1 water not merged |
| Water | 23 poses; selecting selector `$8A` changes both previews |
| Plate | 33 states; extend 20 = retract 45 selected and rendered |
| Authoring | Water → closest existing colours on Line 1 (Genesis preview matches the mapping). Cap Auto-fill → Line 0 (4/4 reused, 0 written). Body Auto-fill refused, then mapped to closest existing colours on Line 0 (preview matches) |
| Undo / Redo / Save / Reload | Undo removes the last mapping only; Redo restores it; all three mappings persist |
| Accounting | Authored entries classed *conditional*, stage scope (plate: manifest PROVEN_ABSENT superseded in R1-S2) |
| Not promoted | Absent from the R2-S2, R3-S2 and R3-S1 authoring lists (R4-S2 isn't an offered stage) |
| Unchanged | Other contexts, root mappings and lines, Test 3.0 progressive data |
| Errors | No JS errors or alerts |
| Offline: colours | Source colours equal the census palette at every opaque pen (89 usages); rendered arcade previews use only census colours |
| Offline: integrity | Census unchanged; v2 validation passes; production sprite generator byte-identical |
| Production | Profiles, registry, workload manifest and census byte-identical |

## 7. Limitations

- Live appearance frames and every carried-actor lifetime remain outside the offline proof (Cody 0336). The
  Composer shows the families as **conditional**.
- Water palette animation isn't modelled. The colours are the castle-initializer values the census reports.
- Bank `$4F` uses the census source (`$04FD42`), not the editor's generic per-round line F, which differs.
- No native R1-S2 producer consumes these mappings.
- R1-S2 has no free palette entries, so faithful colours need a future line-release decision.
- The census also places the plate in R2-S2, R3-S2 and R4-S2 (needs requalification) and the water in R3-S1. None
  of that is promoted here.

## 8. Backup

`/home/tighe/rastan-backups/palette_composer_0343_pre_20261212_234129/`, taken before any edit:
- editor and profiles archive;
- git head, status and uncommitted diff;
- live profile SHAs, `SHA256SUMS.txt` and `RESTORE.md`.

Checksums verified and the extract matches.

## 9. Status

- Build produced: NO.
- ROM path: N/A.
- Root cause confirmed: N/A (integration task).
- Fix implemented: YES.
- Architecture: offline editor only. Nothing runs on the Genesis, and no chip emulation or compatibility path was added.
- OPEN-006 and OPEN-024 remain open.
- KNOWN_FINDINGS impact: Option A (no change).
