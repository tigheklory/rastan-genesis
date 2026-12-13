# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0341 — Accurate R3-S2 palette consumer accounting

Agent: Andy · Classification: INFRASTRUCTURE (offline editor accounting) · Editor v0.14.0 → **v0.15.0** · 2026-12-12

## Result

R3-S2 consumer accounting now separates genuinely occupied entries from inherited reservations, using evidence derived from the original arcade program.

| R3-S2 | 0338 accounting | Corrected | Why |
|---|---|---|---|
| Line 0 | 0 available | **0** | Rastan / weapons (persistent), HUD (persistent presentation), confirmed and conditional actors, unresolved rewards |
| Line 1 | 1 available (entry 9) | **15** | Every reader is proven absent. The Flying Demon is now **PROVEN_ABSENT** from arcade source. |
| Line 3 | 15 available (wrong) | **0** | The **current runtime** draws R3-S2's unauthored terrain on Line 3, using raw arcade pens 1–15 |

With the corrected accounting, Green Sword Knight **Auto-fill picks Line 1**: 1 colour reused, 14 new, mean ΔE 3.91. Derive → Line 3 is refused with a terrain explanation.

## Phase 0

**Read:** the RULES / ARCHITECTURE / CLAUDE / AGENTS / native-replacement policy set; KNOWN_FINDINGS (preamble, KF index, Deferred Appendix DEF-001…005); OPEN_ISSUES; CLOSED_ISSUES; and AGENTS_LOG through Cody 0339 (header only).

**Applicable findings** (all CONFIRMED, GLOBAL to the original arcade):
- **KF-108:** the large-bat slot carries type `$0A` except in round 2, where it carries `$12`. This matches `0x45B18`'s round test, so R3 gets `$0A`.
- **KF-109** (HIGH hazard): scripted variants require caller and marker context, and the 0188 R6 absence statement is superseded. This task uses exactly that caller context (record handlers). It also corrects a second 0188 label: the R3 route at `0x4ABDA` is record 47, not 65.

**Contradiction status:** no CONFIRMED or STRONG finding is contradicted. The deferred findings are not used as priors.

**Rediscovery hazards:**
- The 0188 durable C table mislabelled the R3 demon route as record 65. It is corrected here.
- Missing authored terrain in the profile does not mean a line is free. The runtime default is Line 3 at raw pens.

**Prerequisite 0335** is still absent on disk, as reported in 0338.

## Original arcade source evidence

All of this is re-derived from `build/regions/maincpu.bin` and the existing Ghidra `linear_disassembly.tsv` by `tools/graphics_editor/r3s2_consumer_evidence.py`. 13 checks, all passing, are saved to `analysis/graphics_optimizer/r3s2_consumer_accounting/source_evidence.json`.

### Flying Demon in R3-S2: PROVEN_ABSENT (STRONG, static)

1. **There is only one creator.** `0x45342` initialises the paired slots A5+`0x508`/`0x548`; this matches the manifest's `spawn_source`. A whole-program byte scan finds exactly **17** call sites (jsr/jmp abs.l, bsr/bra .w/.b) and no absolute pointer to it.
2. **No route in R3-S2.**
   - The R3 wrapper `0x4AE62` calls gate `0x4AB54`, which switches on the progress record A5+`0x013E`.
   - Intraprocedural reachability from each record handler shows the three R3 creator sites are reached only from **record 47** (`0x4AE28` → `bcs.w 0x4ABDA` → `jsr 0x45342` at `0x4ABEC`), **record 51** (`0x4ADAA` → `0x4ADC2`) and **record 59** (`0x4ACDA` → `0x4ACE6`). All three are R3-S1 records (46–61).
   - R3-S2 covers records 62–67. Record 64 creates bats; record 65 (`0x4ABFA`) only sets latch A5+`0x266`.
   - The wrapper's other callees do not call the creator.
3. **No carry-over from R3-S1.**
   - A demon of types 8/9 otherwise retires only when screen X falls in 432..447 (`0x427C4` → `0x427B2`), so a separate boundary proof is required.
   - The R3-S1 exit (`0x3A7D2`/`0x3A7DA`, player state 7; see Cody 0276) sets main state A5+2 = 2 and sub-state A5+4 = 2.
   - Main table `0x3A17C[2]` = `0x3A5BC` dispatches on A5+4; sub table `0x3A5D2[2]` = `0x3A67A`.
   - `0x3A67A` clears A5+`0x2C8`, then copies each word forward with `0x3A2D0` (`move.w (a0)+,(a1)+`; count 1567). This zero-fills A5+`0x2C8..0xF07`, which contains both demon slots, before R3-S2 starts.

### Bats in R3-S2: CONDITIONAL_PROVEN

The record 64 handler `0x4AC14` runs its gate (A5+`0x10CC` ≥ 6, latch A5+`0x264`, readiness `0x45D10`), then `0x4AC90` → `0x45B18`. That creates the large bat (type `0x0A`, slot A5+`0x6C8`) and the small bat (type `0x0B`, slot A5+`0x9C8`).

Their game mappings are on protected Line 2, so this corrects their status but does not change availability on Lines 0, 1 or 3.

### Terrain: current runtime assignment vs intended authored palette

- `compile_pc080sn_genesis.AuthoredLayerA.resolve` returns the raw pattern on **Line 3** for every record outside `SCENES` and the R3-S1 progressive ranges. `record_map` defaults to `line = 3`.
- R3-S2 (records 62–67) is not a producer scene. Its terrain is therefore drawn on Line 3 at its raw arcade pens: **pens 1–15** across 8 banks (`0x00D`, `0x00E` and `0x00F`–`0x016`; 24,576 map cells).
- **Unassigned terrain requirement:** 249 tile uses, 8 banks, 54 distinct colours (66 bank colours). Status UNASSIGNED: no authored terrain palette is consumed for R3-S2 yet.
- A stage whose authored Layer A *is* consumed by a producer (R1/R2) keeps the 0326 rule: its authored mappings are its terrain.

## Corrected reservations (consumer classes)

`local_sprite_population.consumer_accounting` now classifies every reader:

| Class | Treatment |
|---|---|
| persistent player / weapon | protected |
| persistent presentation (HUD / game-over) | protected |
| confirmed actor | protected |
| conditional actor | protected |
| **proven absent** | does not reserve |
| unresolved actor | protected |
| terrain, runtime | protected |
| terrain, authored | protected |

The terrain requirement summary is reported separately.

How source evidence is applied:
- It replaces a manifest UNRESOLVED / NO_SCHEDULE status **only for R3-S2**.
- It never weakens a manifest PROVEN status.
- Each reader shows both values (e.g. `manifest UNRESOLVED → PROVEN_ABSENT`).

**Corrected in R3-S2:**

| Identity | Manifest status | Corrected status |
|---|---|---|
| `enemy.flying_demon` | UNRESOLVED | PROVEN_ABSENT |
| `enemy.large_bat`, `enemy.small_bat` | UNRESOLVED | CONDITIONAL_PROVEN |

HUD labels and score digits are now classed as persistent presentation (protected, as before). The Line 3 runtime terrain is newly protected.

**Still unresolved and protected, with the exact missing evidence:**
- `reward.kind08` / `reward.kind09` (Line 0) have no schedule (+`$36`) occurrence, but their **non-schedule reward grant constructors** are not enumerated (PALTOOL-028). Their Line 0 entries are Rastan's anyway.
- `presentation.attract_game_over` (Line 0) is a persistent presentation consumer.
- `effect.special019d` / `09dc` (Line 2) are outside Lines 0/1/3.

## Available palette entries in R3-S2 (Test 3.0)

| Line | Available | Notes |
|---|---|---|
| Line 0 | none | |
| Line 1 | entries 1–15 | All reclaimable; readers are R1 boss / daggers / rewards 01, 11 / four-armed insect / lizardman / Flying Demon, all proven absent. |
| Line 3 | none | Runtime terrain |
| Line 2 | — | Arcade Layer B, never a destination |

After the knight is placed, its Line 1 entries are protected as a confirmed R3-S2 actor.

## Implementation

**New:**
- `tools/graphics_editor/r3s2_consumer_evidence.py`: source-evidence derivation (cached; on any failed check the corrections are not applied).
- `tools/graphics_editor/verify_r3s2_consumer_accounting.py`: browser verifier.
- `analysis/graphics_optimizer/r3s2_consumer_accounting/`: `source_evidence.json`, screenshots 01–07, `results.json`.

**Modified:**
- `local_sprite_population.py`: reader classes, evidence, runtime terrain, terrain requirement, class summary.
- `server.py`:
  - `_stage_terrain` (runtime terrain from the arcade corpus for non-producer stages);
  - `_local_sprite_ctx_inputs`;
  - `POST /api/local_sprite/accounting` (corrected accounting plus the 0338 baseline);
  - the plan endpoint now passes the evidence and terrain.
- `local_population.js`: **Explain palette availability** panel (demon status, bats, terrain requirement, per-line now-vs-0338 counts, class summary, entry-by-entry readers).
- `app.js`: button `data-act=uexplain`.
- `index.html`: v0.15.0, `?v=0341`.
- `style.css`
- `analysis/decompilation/c/rastan_scripted_scene_dispatch.c`: the record 47 / 65 route correction (table row and `sub_4ab54` cases).

**Verifier updates:**
- `verify_local_sprite_population.py` (0338) is re-baselined to the corrected accounting: knight → Line 1, conflict case → Line 3 terrain.
- The version lists in the 0333 and 0326 verifiers now include v0.15.0.

**Unchanged:** Derive, Auto-fill, manual mapping, exact reuse and Undo/Redo. No profile is recoloured automatically.

## Browser verification

Tool: `verify_r3s2_consumer_accounting.py`, run in headless Windows Chrome on a disposable Test 3.0 copy. **Result: 21/21 PASS.**

1. v0.15.0.
2. R3-S2 availability before → after: L0 0 → 0, L1 1 → 15, L3 15 → 0.
3. Flying Demon is PROVEN_ABSENT (manifest UNRESOLVED). The panel shows the creator, record-route and boundary-clear evidence, and its Line 1 readers are class "absent".
4. Bats are CONDITIONAL_PROVEN (record 64).
5. Line 0 explanation covers persistent player/weapon, presentation, confirmed, conditional, absent and unresolved (kind08/09); all entries are protected.
6. Line 1: all readers are absent, so entries 1–15 are available.
7. Line 3: runtime terrain covers pens 1–15; the terrain requirement is UNASSIGNED (249 uses, 8 banks, 54 colours).
8. Knight Derive → Line 1 fits (1 reused + 14 new); producer accepts.
9. Derive → Line 3 is refused, naming the runtime terrain; nothing changes.
10. Auto-fill picks Line 1 (L0 Rastan and L3 terrain do not fit).
11. Apply: R3-S2-only knight mapping on L1; preview matches; R3-S2 Lines 0 and 3 unchanged.
12. Undo is one step; Redo restores.
13. Save → Reload persists.
14. The knight's entries are now protected as a confirmed actor.
15. Other stages (R1 phase, R2-S2, R3-S3) have identical palettes; other contexts, game mappings, root lines and R3-S1 bindings are byte-identical.
16. R2-S2 (a producer stage) is not affected: no evidence or runtime-terrain substitution, so its accounting equals the 0338 rules.
17. No JavaScript errors.
18. Offline: all 13 source-evidence checks pass.
19. Offline: `validate_v2` passes.
20. Offline: the production sprite generator output is byte-identical.
21. Production profiles, palette registry and workload manifest are byte-identical.

**Focused regressions:**

| Suite | Result |
|---|---|
| 0338 (re-baselined) | 25/25 |
| 0333 | 22/22 |
| 0326 | 21/21 |
| 0313 | 26/26 |
| 0315 | 27/27 |
| `test_sprite_family_authoring` | 13/13 |
| `test_progressive_profile` | 37/40 |

The 3 `test_progressive_profile` failures are pre-existing: a stale fingerprint for `specs/palette_decisions.json`.

## Remaining limitations

- **The evidence is an accounting supplement, not yet in the PROMT-ID-0158 workload manifest or Bestiary.** Those still say UNRESOLVED for R3-S2. Promoting it is a separate task (it would change Bestiary facts).
- **The demon result is static (STRONG).** It is not confirmed by a runtime capture. A capture can show presence but cannot prove absence.
- **The runtime-terrain rule is general.** It applies to every stage that has a Layer-A corpus and no producer, so R3-S3 is also protected (it errs on the side of protecting more). Only R3-S2 was verified.
- **R3-S2's runtime Line 3 CRAM words come from the native R3 package, outside the profile model.** The profile's Line 3 words for R3-S2 are therefore not the displayed colours.
- **Rewards 08/09 remain unresolved** until their non-schedule grant constructors are enumerated.

## Status

**Build and fix:**
- Build produced: **NO**. ROM path: **N/A**.
- Root cause confirmed: **YES**. The 0338 accounting relied only on the manifest's UNRESOLVED demon status and only on authored terrain mappings, and the 0188 route table mislabelled record 47 as 65.
- Fix implemented: **YES**.
- No unrelated changes: **YES**.

**Backup:** `/home/tighe/rastan-backups/palette_composer_0341_pre_20261212_201734/`. `sha256sum -c` passes and the extract matched (EXTRACT_MATCH).

**Architecture compliance:** offline editor accounting only. No producer, ROM or chip-emulation change was made, and nothing runs on the Genesis. Native implementation review: N/A.

**USER MUST VERIFY** at http://localhost:8770 (v0.15.0):
1. On an editable copy of Test 3.0, open R3-S2 → Green Sword Knight → **R3-S2 only** → **Explain palette availability**.
2. Read the Line 0/1/3 explanations and the Flying Demon evidence.
3. Run **Auto-fill (best line)**: it should propose Line 1. Judge the colours before applying.
4. Confirm you agree that Line 3 is occupied by R3-S2 terrain.

**Open/Closed Issues Impact:** none. OPEN-006 remains open.

**KNOWN_FINDINGS impact:** Option B (proposed, not written). A candidate KF:

> R3 scripted Flying Demon creation routes are records 47/51/59 (R3-S1). R3-S2 records 62–67 have none, and the R3-S1 exit's scene-setup sub-state 2 (`0x3A67A`) zero-fills actor work RAM A5+`0x2C8..0xF07` before R3-S2.

It would be CONFIRMED by ROM bytes and the static control flow. It is left for Tighe's curation pass.
