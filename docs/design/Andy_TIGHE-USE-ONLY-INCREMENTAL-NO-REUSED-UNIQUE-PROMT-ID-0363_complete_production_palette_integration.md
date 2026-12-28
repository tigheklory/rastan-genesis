# PROMT-ID-0363 | Complete production palette integration (Build 0613)

Supersedes 0362. Classification: production sprite-pipeline extension that consumes authored data, plus a
consumption report.

**Phase 0.** No contradiction with a confirmed or strong finding.
- KF-069: the bank an actor is displayed with is the effective bank, not the producer's state.
- KF-108 and KF-109: a shared base is not a shared identity; source-qualified pieces only.

OPEN-006 and OPEN-024 remain open.

## Profile

Test 3.0, revision 15 (`profile_manifest.json`, modified 2026-12-16T13:07:05Z), SHA-256
`258113012a1b6761bc5c57d34465141bb6b4371f02aa0f38d4d9f6052af212e6`. This task did not edit it.

## Root cause (common to most reported defects)

The production sprite generator `gen_reindexed_pc090oj.py` compiled only the authored keys it knew about:
- a hard-coded R1/P1 list (Rastan, the 4 weapons, 7 R1 enemies, the R1 knight, the cave block and the burst),
  using code sets from the R1 corpus;
- the R3-S1 progressive scene;
- Cody's actor-qualified environment, pickup and reward tables.

The SAT line came from a bank-to-line table that only reads keys ending in `:bank0xNN`. So:
- Keys such as `object:enemy.field.family4/5/6/11`, the R1 boss, the effects, rewards 12–17 and the rope climber
  were **silently ignored**. Their pieces drew raw pens on the fallback line `(bank>>4)&3`. For bank `$37`/`$38`
  that is Line 3, whose colours differ per scene.
- Enemies in the list were consumed only for codes present in the R1 corpus:
  - Valkyrie: 52 of 70 authored pieces were raw;
  - Lizardman: 33;
  - Chimera: 66 (including the `$44` palette variant);
  - Four-Armed Insect: 124 (including `$4A`).
- Different lines on the same bank could not be expressed:
  - bank `$3E`: serpent Line 0, bats Line 2;
  - bank `$33`/`$34`: specialised deaths Line 2, while the other keys on those banks are Line 0;
  - bank `$3F`: boss Line 1, column Line 0.

## Implementation

The Composer's joined model (`server.build_oracle()`, offline, about 4 s) is now the single definition of the
(code, effective bank) pieces each authored key covers. Census pieces carry their real effective bank.

For every authored key, in the game scope (root mappings) and in each subround scope (`context_policies`
sprite overrides), the generator classifies the key into a route:

| Route | Keys |
|---|---|
| `semantic_profile` | HUD and GAME OVER |
| `reward_route` | rewards 1–11 |
| `environment_route` | Cody's actor-qualified descriptors |
| `legacy_exact` | the existing route already realises the map |
| `overlay` | needs a forced-line overlay entry |
| `unconsumed` | with a reason |

Only pieces whose existing result differs from the authored map become overlay entries, so objects that were
already correct keep their existing cells and lines. Overlay entries are compiled offline:
- reindexed cells are deduplicated against existing ROM cells;
- each entry carries a forced SAT line;
- entries are emitted as (bank → 32-code page) directories over one shared page pool, alongside the existing
  R3-S1 table.

**Runtime** (`pc090oj_hooks.s`, the existing finalizer emitter):
- A shared `(bank, code)` probe.
- Precedence: R3-S1 progressive table (while the original palette handoff has installed the R3-S1 owner), then
  the current subround's context table (record `$FF1242` → subround, resolved once per finalizer pass), then the
  game-wide table, then the original route.
- Scoped environment, pickup and reward keys and HUD profile assets bypass it, so the weapon pickups are
  unchanged.

**Conflicts** (same arcade code and bank, authored differently) keep the mapping the existing route already
realises and are reported. There are 4: chimera vs rope climber, codes `$194–$197` on bank `$34`.

**Build integration.** The generator now depends on the Composer model files, the census and the subround
map, so any profile or model change regenerates it in a normal numbered build. Every build writes
`build/rastan-direct/palette_consumption_report.json`, which also covers Layer A (per-context
authored/raw-fallback counts) and the R3-S1 progressive scene.

**Build blocker fixed.** `gen_pc090oj_palsel_lut.py --verify` hard-coded bank `$36` → Line 1. Revision 15
authors the Lizardman on Line 0, which stopped the build. Spot checks now take an authored bank's line from the
profile.

**New authorable families** (`r1s2_environmental_actors.py`, census-qualified, R3-S1, provisional placement).
Each is consumed automatically once Tighe saves a mapping:
- `object:env.falling_water.r3s1` (bank `$3F`);
- `object:env.pit_flame_0224` (bank `$30`);
- `object:env.parent_fire_0d5c` (bank `$30`).

## Consumption summary (revision 15)

| Route | Keys |
|---|---|
| overlay | 17 |
| legacy + overlay | 7 |
| legacy exact | 8 |
| environment | 11 |
| reward | 11 |
| semantic | 3 |
| unconsumed | 6 |

The game-wide overlay has 686 entries. There are 0 subround sprite entries: the only context sprite override,
the R1-S2 spike-plate cap, goes through Cody's environment route.

**Layer A.** All R1/R2 contexts are consumed by `compile_pc080sn_genesis`. Raw-fallback tile usages: R1-S1 5,
R1-S2 3, R2-S1 8, all others 0. The 9 root plane keys have empty maps.

**Unconsumed:**

| Key | Reason |
|---|---|
| `object:effect.item_drop_death` | no Composer pieces (orphaned key) |
| `object:item.gameplay_reward_b31` | no Composer pieces (orphaned key) |
| `object:item.gameplay_reward_b37` | no Composer pieces (orphaned key) |
| `usage:rastan_f7722:bank0x33` | no Composer pieces (orphaned key) |
| `usage:rastan_f15828:bank0x33` | empty index maps |
| `usage:rastan_f16199:bank0x33` | empty index maps |

## Reported defects

| Defect | Classification | Status in 0613 |
|---|---|---|
| Valkyrie (R1-S1 and later) | mapping consumption (52/70 pieces raw) | fixed via overlay |
| Horned / skeleton / serpent (R2-S1, R3-S1) | mapping consumption (keys ignored; raw pens on fallback Line 3 / bank line) | fixed via overlay |
| Bats | authoring: both bat keys target **Line 2**, the protected Layer-B line, which changes with round and time-of-day segment; large bat leaves pens 1, 2, 4, 6, 8, 9 and 15 unmapped | consumed faithfully. **Tighe must re-author both bats to Line 0/1 and map every pen** |
| Bats vs weapon (Tighe's hypothesis) | arcade: `$045B18` builds the pickup **and** its bat group (large bat slot `$06C8` type `$0A`, R2 type `$12`; 1–3 small bats type `$0B`, count by round). The offset is stored only on the pickup; bat palette = type template, census bank `$3E` (R6-S2 `$4E`) | no authentic weapon-linked bat palette |
| Knight weapon (R1-S2) | authoring: knight map sends **pen 12 → Line 0 entry 0** (transparent on Genesis). Pen 12 is the grey sword blade (`$026B` pens 2/12/13) and grey armour | **Tighe must map pen 12 to an opaque entry** |
| Falling water R3-S1 | missing authoring: different arcade bank (`$3F`) from R1-S2 (`$4F`), previously not authorable | now authorable (`object:env.falling_water.r3s1`); **Tighe must author it** |
| Pit-flame sprites / fireballs | missing authoring: `$0224` and `$0D5C` draw on bank `$30` and had no key, so raw pens landed on Line 0 | now authorable (R3-S1). **Tighe must author them**. The R1-S2 pit flames are the Layer-A fire block (bank `$014`, arcade mode-8 palette cycle); `$0224` is retired in R1 |
| Floor spikes R1-S2 | spike plate `$0235` is consumed (environment route, cap override). The R1-S2 floor/ceiling spike visuals remain **unresolved source identities** (0355 research rows), so they are not authorable | needs source qualification before authoring |
| Floor spears `$3D` caps / `$3C` `$0267` | missing pen coverage: 1, 8, 10, 12 / 7, 9 | **Tighe must map these pens** |
| Other missing pens | rope climber 15; cave block 6, 10; four-armed insect 4; weapons axe 7, sword 6, fire sword 6 | reported; unmapped pens keep their raw index |

## Changed files

- `tools/graphics_editor/gen_reindexed_pc090oj.py`: authored overlay, shared directory emission, Layer-A report,
  consumption report.
- `apps/rastan-direct/src/pc090oj_hooks.s`: probe, three-tier emitter, per-pass subround scope, one WRAM word.
- `apps/rastan-direct/Makefile`: Composer model dependencies, report path, coverage delta `0x4B000` → `0x53000`.
- `tools/translation/gen_pc090oj_palsel_lut.py`: profile-aware spot checks.
- `tools/graphics_editor/r1s2_environmental_actors.py`: three census families.

## Build 0613

Size 3,985,080 bytes, **+32,768** against 0612: overlay cells and directories, one `$8000` alignment boundary.
- Canonical: `dist/rastan-direct/rastan_direct_video_test_build_0613.bin`
  (`44fd24a488541bdd78e9e7d1341a6b066b17fee0c1152df8322e7bacf858003c`).
- Full invincible: `dist/rastan-direct/rastan_direct_video_test_build_0613_invincible.bin`
  (`6b9253234114f12ae27e565ab2886cdf417878a2d0978f63817b2e36d813a4cd`).
- 18 direct starts: `..._0613_invincible_S{1..6}-{1..3}.bin`.

**Checks:**
- Canonical: `GATE_PASS`.
- Invincibility: 0 unrelated differences.
- Variant set complete.
- All 18 subround checks pass.

**Emulator gates NOT RUN** (MAME stubbed per prompt): the ledger's `entry=FAIL epoch=FAIL` means not run. Two
earlier attempts at this build stopped before numbering: the stale spot check and the assembler branch range.
Neither consumed a number.

**Performance note.** Every gameplay sprite piece now passes through the overlay probe. Banks with no entries
exit after a few instructions; mapped banks take about 25 more instructions. This has not been measured.

**Gameplay verification is pending Tighe's testing.**

## Compliance

- **Semantic cut:** unchanged. Original arcade actor state, effective bank and code feed native offline-compiled
  cells and SAT lines.
- **Chip-specific state:** no chip mirrors, virtual RAM or new compatibility surface.
- **Producers:** extends the single existing emitter and generator, with no competing producer.

KNOWN_FINDINGS: Option A. No commit or push.

**Backup:** `/home/tighe/rastan-backups/build0613_pre_0363_20261216_170409/` (revision 14 and 15 profiles and the
pre-0360 generator/hooks; taken after editing began, so it does not hold the exact 0612 versions of the
generator and hooks).

## Follow-up: independent palette-variant mappings (Tighe, after Build 0613)

Tighe could not map the red R4–R6 Lizardman (`$04FEC2`) apart from the green R1–R3 one (`$04FEA2`). The 0357 census
families gave every palette group the family's single mapping key.

**Composer** (`server.py`, `joined_model.py`, `app.js`; v0.22.0):
- Each non-primary census palette group now has its own key, `<family key>@pal<bank>.<ROM row>`, for example
  `usage:lizardman:bank0x36@pal36.04FEC2`, with `variant_of` naming the family.
- The joined model resolves it to the family's identity.
- An unmapped variant is labelled "inherits family map (Line N)".
- Stage-only overrides are no longer labelled "pending native producer": production consumes them.

**Production** (`gen_reindexed_pc090oj.py`):
- An authored variant key is compiled into the stage tables of its own subrounds. The red Lizardman's are
  R4-S1, R5-S1 and R6-S1, records 69–84, 92–107 and 115–130.
- Precedence: stage-only override, then variant, then game-wide mapping.
- An unauthored variant inherits the family's game-wide mapping for its own pieces, including pieces on other
  banks such as bats `$4E` and Chimera `$44`.

Variant keys: Lizardman, Chimera ×2, Four-Armed Insect ×2, Horned, family 5, Skeleton, Flying Demon type `$09`,
Large and Small Bat (R6-S2).

**Checks:**
- With revision 15, which has no variant keys authored, the generator output (cells and `.inc`) is
  byte-identical to Build 0613, so no new build was needed.
- A scratch-profile test with the red variant on Line 1 produced 76 entries in each of R4-S1, R5-S1 and R6-S1,
  plus the record-to-stage table.
- The stage-table runtime path assembled with the build's normal assembler settings.

**Existing finding.** `pc090oj_hooks.s` lines 2037 and 2442 (audit-guard register snapshot, commit `5facb8b6`)
use `(%sp,%d0.w*4)`, a 68020-only scaled index. A 68000 ignores the scale, so the diagnostic snapshot would read
the wrong slots. This is diagnostic-only and was not changed.
