# PROMT-ID-0360 | Native weapon-pickup palette integration (Build 0612)

Classification: native sprite-pipeline extension that consumes existing mappings, supersedes 0359. Phase 0 found
no prior finding on weapon pickups. The applicable findings are KF-069 (display latch), KF-108 and KF-109
(source-qualified identity), the same set as Cody's 0353. Nothing contradicts a confirmed or strong finding.
OPEN-006 and OPEN-024 remain open.

## Profile

Test 3.0, revision 14 (`profile_manifest.json`, modified 2026-12-15T15:55:03Z), SHA-256
`4380cd5f5ff23da47b1a63983103441fb9810f688d050f0d632cf2fb09fea003`. This task did not edit it, and the build
manifest records the same hash. It has three game-wide Line 0 root mappings:
`object:pickup.fire_sword`, `object:pickup.axe` and `object:pickup.hammer`. It has no context override for
them. Cody's R3-S1 scene assignments (five `scripted.bat_leader` pieces, codes `$0511–$0515`) still exist.

## Arcade semantics preserved

Every pickup route goes through constructor `$045B18/$045CE0`. It stores `A5+$0254` as the pickup offset at
actor `+$25`. `$042A5E` selects `$BC + offset + clock`.

| Offset | Weapon | Selectors | Codes |
|---|---|---|---|
| 0 | Fire Sword | `$BC–$BE` | `$050B–$0510` |
| 3 | Axe | `$BF–$C1` | `$0511–$0515` |
| 6 | Hammer | `$C2–$C4` | `$0516–$0518` |

All pickups are type `$0C`, base `$050B`, mode 0 and effective bank `$33`. The R1 routes come from the
0357 follow-up:
- records 2 and 7: Axe;
- record 5: Fire Sword;
- record 13: Hammer;
- record 17 (R1-S2): Hammer.

## Change

**Generator** (`tools/graphics_editor/gen_reindexed_pc090oj.py`):
- One `weapon_pickup` environment descriptor replaces Cody's Axe-only descriptor. It keeps the same reused
  lookup, `compile_cell` and indexed-cell deduplication.
- Identity checks: base `$050B`, type `$0C`, lane `$30`, selectors `$BC–$C4`, records 0–137.
- One block covers codes `$050B–$0518` with bank nibble 3.
- The game route compiles each code from its own root key.
- The R3-S1 destination-scene assignments form an override route on records 46–61, falling back to the root
  key for codes they don't cover.
- An R1-S2 context override would use the castle band instead. If R3-S1 assignments also exist, that override
  is reported as unsupported.
- An override route is emitted only if it differs from the game route. Today the R3-S1 assignments are
  byte-identical to the root Axe map, so no override route is emitted. The three keys produce 14 unique
  cells, deduplicated across stages.
- Unsupported pens: none.

**Runtime** (`apps/rastan-direct/src/pc090oj_hooks.s`, `.Lnugt_environment_scope`):
- Descriptors grow from 18 to 20 bytes.
- The override route's record band was hard-coded to 16–21 and is now read from descriptor bytes 18/19.
- The existing environment descriptors are emitted with 16–21, so their behaviour is unchanged.
- Code size is unchanged: `cmpi.w #imm` is replaced by `cmp.b d(An)`, both 4 bytes.

The equipped weapons (different bases and producers), Rastan's mappings, the rewards, the R3-S1 overlay and the
other environment actors are unchanged.

## Native implementation review

- **Semantic cut:** unchanged. It sits after the arcade actor's state, bank, selector and orientation, and
  before compositor expansion, using the existing native universal mode-0 path, residency queue and VBlank
  publisher.
- **Mirrors and compatibility:** zero chip mirrors, virtual chip RAM or new compatibility surfaces.
- **Producers:** no competing producer. This extends the single existing environment lookup.

## Build 0612

Built from Build 0611's source state plus this change. The ROM size delta is **0** (3,952,312 bytes).
- Canonical: `dist/rastan-direct/rastan_direct_video_test_build_0612.bin`
  (`c335d51bede39230d7944924faf02539f42eb247cac303058b55540fefa69d88`).
- Full-game invincible: `dist/rastan-direct/rastan_direct_video_test_build_0612_invincible.bin`
  (`54d8c854ab745d53bb28daf0e6ca79e23d88fcf2c85a8be876e401481f9e795b`).
- 18 invincible direct starts: `dist/rastan-direct/rastan_direct_video_test_build_0612_invincible_S{1..6}-{1..3}.bin`.
- The Makefile's other same-number variants (`_d`, `_s`, `_do`, `_c`, `_full_hud`) were also produced.

**Validation** (build-time only):
- Assembly and link succeeded.
- Canonical gate: `GATE_PASS`.
- Invincibility: `unrelated_rom_differences=0`.
- Variant set verified.
- All 18 direct starts passed the selector, checksum and declared-byte checks.

The Makefile's emulator steps were **not run**, as the prompt instructs: the gameplay-entry gate, the R1 epoch
gate and the 30-second Genesis trace. A `mame` stub placed first on PATH refused to launch them. The release
ledger therefore mechanically records `entry=FAIL epoch=FAIL` for 0612. This means "not run", not an observed
failure.

**Gameplay verification is pending Tighe's testing.**

## Backup

`/home/tighe/rastan-backups/build0612_pre_0360_20261216_112023/`, with SHA256SUMS of the generator, hooks and
Test 3.0.
