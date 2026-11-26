# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0188

# Scripted round-wrapper completion — Flying Demon creation routes closed (ENEMY_SCRIPTED 3/3)

Written for: Tighe and any agent continuing arcade decompilation.

## 1. Starting state

HEAD `eba7ed09`, counter **582**. Arcade-understanding task only; preserved unrelated Cody/build
working-tree changes; no reset/revert/push; no production/ROM/counter/Test-2.0/Composer change.

## 2. Scripted dispatcher architecture (completed)

Per-round dispatch `0x450D8` (round byte `A5+0x0118`) → per-round wrapper. Each wrapper calls a fixed
list of sub-controllers; the **scripted-ENEMY appearance gate sub(s)** all share the identical latched
architecture (switch on `g_prog13e` `A5+0x013E`, optional `g_scr10cc` `A5+0x10CC` threshold, a
dedicated **one-shot latch word**, then create). Scripted **HAZARD** phase controllers
(`A5+0x028A` machines, `0x4BBCA` spawner, etc.) are a **distinct object class** and are named as the
residual, not conflated with enemies.

## 3–6. Round wrapper status

| Round | Wrapper | This task |
|---|---|---|
| R2 gate `0x45EFC` | — | **PARTIAL → COMPLETE** (full R2 appearance dispatcher: gates, latches, readiness `0x45D10`, bat `0x45B18` / demon `0x45342` / perch `0x45AA0` / `0x4BBCA` markers) |
| R3 `0x4AE62` | entry | **COMPLETE** (spine) + gate sub `0x4AB54` **COMPLETE** |
| R4 `0x4B4B2` | entry | **COMPLETE** (spine); demon gate subs `0x4B170`/`0x4B8DA` **PARTIAL** (all demon routes decoded; non-demon branches not fully lifted) |
| R5 `0x4BD32` | entry | **COMPLETE** (spine); demon gate sub `0x4C22C` **PARTIAL** (demon routes decoded) |
| R6 `0x4C6A4` | entry | **COMPLETE** (spine); **no Flying Demon scripted route exists in R6** |

## 7. `0x45342` call sites closed: **17 / 17**

All seventeen `jsr 0x45342` sites are statically identified and characterized (durable route table
`flying_demon_scripted_routes[17]` in `rastan_scripted_scene_dispatch.c`): per route the round, gate PC,
`jsr` PC, `g_prog13e`, `g_scr10cc` threshold, one-shot latch word, and paired-body selector
(`A5+0x0C5A` = 0→rec_type 8 / 1→rec_type 9). Distribution: R1 ×2, R2 ×3, R3 ×3, R4 ×6, R5 ×3, R6 ×0.
Every route is the same mechanism: one-shot latch test/set → write `A5+0x0C5A` → `0x45342` (inits the
paired bodies at slots `A5+0x0508`/`0x0548`).

## 8–10. Flying Demon dimensions (kept separate)

- **Identity: PROVEN / unchanged** — Flying Demon, base `$0129`. Not touched.
- **Graphics/composite: PROVEN / unchanged** — authentic body+wings composite.
- **Palette: PROVEN / unchanged** — arcade source + Genesis mapping already authored; **not touched**.
- **Composer integration: PROVEN / unchanged** — existing Composer object left exactly as-is.
- **Shared wing-resource relationship to R2 boss: documented — YES.** The Flying Demon wing artwork
  (`$0129`) is a reusable graphical/actor resource also used in the Round-2 boss presentation. This is a
  **shared graphics resource only**; Flying Demon and the Round-2 boss remain **distinct semantic
  gameplay objects**. No Composer/palette/identity change was made on either; this is recorded here and
  in the durable C commentary, not by merging the objects.

## 11. Flying Demon behavior status: **PROVEN (promoted)**

Justification (control-flow chain now closed): all 17 scripted creation routes are statically
identified with their one-shot latches and paired-body selectors; the creation mechanism (`0x45342`
paired init → `0x453A2` activate) is COMPLETE; and the behavior chain is COMPLETE — airborne engine
`0x473B8`, death `0x42ABC` (selectors 9D–A0), paired-body damage link `0x44804`, state dispatch
`0x40BAA`. The only undecoded remainder in the R3–R6 wrappers is **hazard/scene** logic, not Flying
Demon control-flow.

## 12. ENEMY_SCRIPTED before/after

**2/3 → 3/3** behavior-proven (Small Bat + Large Bat already PROVEN in PROMT-ID-0186; Flying Demon
promoted here). Set in `analysis/actor_decompilation/h21_gameplay_object_census.tsv`.

## 13. Newly durable-C functions

`raw/00045efc.c` (R2 gate, PARTIAL→COMPLETE); and in `rastan_scripted_scene_dispatch.c`: R3–R6 wrapper
entries `0x4AE62`/`0x4B4B2`/`0x4BD32`/`0x4C6A4`, R3 gate sub `0x4AB54`, and the 17-route Flying Demon
inventory. R4/R5 demon gate subs `0x4B170`/`0x4B8DA`/`0x4C22C` tracked PARTIAL (demon routes closed).

## 14. Coverage changes (precise, honest)

Durable COMPLETE tracker rows **150 → 157**. But — exactly as with `0x4580C` in PROMT-ID-0186 — none of
the new functions (`0x45EFC`, `0x4AE62`, `0x4AB54`, `0x4B4B2`, `0x4BD32`, `0x4C6A4`) is a distinct
**Ghidra function-inventory entry**, so the 334-function subsystem/overall percentages do **not** move:
overall stays **20.1% span-sum / 24.2% union**; ACTOR_CORE 25/53, ENEMY_AI 1/9, PC090OJ 10/87 unchanged
(documented entry-PC under-credit quirk). The genuine gain is the durable decompilation itself + the
honest behavior-proven **2/3 → 3/3**. I did not game the denominator.

## 15. Bestiary regenerated

**YES** — `consistency_check: PASS`, `html_contradiction_guard: PASS`; ENEMY_SCRIPTED renders **3/3**
behavior-proven.

## 16. New scripted actors/hazards discovered

The R3–R6 wrappers each dispatch a hazard phase controller (`0x4AF1A` R3; analogous `A5+0x028A`
machines R4–R6) and the `0x4BBCA` scripted spawner (marker in `A4+0x0530`). These are **hazards**, named
here as residual; per the task they were **not** expanded into a hazard investigation. No new scripted
**enemy** was found beyond the bats + Flying Demon.

## 17–20

Production changes: **NONE**. Palette Composer mapping changes: **NONE** (Flying Demon palette/identity/
Composer object untouched). ROM/build changes: **NONE** (counter 582). Push status: **not pushed.**

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0188
