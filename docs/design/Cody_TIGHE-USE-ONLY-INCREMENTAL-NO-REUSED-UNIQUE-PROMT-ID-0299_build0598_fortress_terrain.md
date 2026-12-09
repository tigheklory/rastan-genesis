# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0299

## R3-S1 fortress integration

Baseline Build 0596, Test 3.0, branch `rastan-direct-proposal` at `aa6cafe8`. Tighe verified the preceding cave, masonry and exterior terrain. The fortress screenshot is a symptom reference. Original arcade MAME, source and the approved profile define the expected output.

## Baseline and requirements

Cody, new investigation of the unindexed record-61 and descriptor-145 handoff. CONFIRMED KF-068 and KF-079 carry HIGH rediscovery risk and establish native video ownership and live-scroll residency. CONFIRMED KF-101 governs the independent B frontier. KF-102 and KF-103 establish the accepted preceding palette handoffs. DEF-004 remains deferred context for offline conversion and staged CRAM. The task touches OPEN-017 and retains OPEN-006 as architectural context. No existing CONFIRMED or STRONG finding was contradicted.

## First divergence

The 0596 native compiler stopped applying progressive Plane A bindings before record 61. The live palette selector also fell back at cursor 61. Original arcade and Genesis NTSC MAME reached the same camera, A cursor, B descriptor and sunset row in five controlled fixtures. At cursor 61, next A column 50, 0596 differed from the approved payload/line for all 434 fortress bank-$13 cells and all 288 returning cave bank-$0A cells in the native planes' 32-row rings. Seventeen CRAM words differed, including the opaque L3 colors. At the terminal cursor 62, all 868 fortress and 512 returning cave cells differed.

## Native producer correction

- `compile_pc080sn_genesis.py` materializes record 61 with the approved `60_61` and `61_exit` bindings and verifies indexed payload SHA-256 values. Common late exterior bindings remain identical. The two geographies resolve to the same CRAM rows for each applicable sunset state.
- `dma.s` selects the fortress static L3 at A cursor 60, next column 55. This is publication 887/631/503 for seeds 46/50/52, respectively. The 0275 source-derived scroll-lock envelope qualifies the release of earlier L3 owners here. Rows 6/7 retain the original arcade sunset writer and existing native CRAM DMA.
- Original Plane B publication uses its own descriptor at A5+$10FC and subcolumn at A5+$10F6. Descriptor 145 starts returning bank-$0A cave while earlier bank-$09 sunset columns remain resident. The compiler emits 841 payloads within the existing 854-slot band, comprising 116 unchanged sunset patterns and 725 preindexed returning cave patterns. `fg_tile_cache.s` selects that package from the independent arcade descriptor. The native row and column producers in `tilemap_hooks.s` select L3 for the incoming cave, with sunset remaining L2. Descriptor 145 consumes compiler-generated native slots. Its arcade raw code $09A7 also exists in the active A epoch, where the shared lookup resolves to slot 663. Using the terminal descriptor’s final native slots in both producers gives each layer its intended payload while leaving ordinary descriptors on the original lookup.
- The original selector-0 strip and scroll helpers are the semantic boundary. The replacement continues to retire the original PC080SN name-RAM chip tail in favor of final native name words and existing VBlank staging. The original terminal event advances the live cursor to 62 while A5+$1242 still owns R3-S1. The fortress palette and native B package persist through that event. Actual R3-S2 initialization follows the existing scene path.
- This task consumes existing authored data. It changes no palette decisions in `specs/palette_decisions.json` or Test 3.0. The approved fortress and clip envelope come from the 0275 and 0276 reports.

## Verification

Paired captures are in `states/traces/build0299_graphics/`. The first intermediate normal ROM, Build 0597, matched all Plane A cells and all CRAM words. It left five incorrect returning cave cells at cursor 61 column 50 and fourteen at cursor 62, all raw code $09A7. The 0597 artifacts are preserved as intermediate. Its invincible variant was linked after the lookup correction and failed the unrelated-byte comparison against the canonical 0597 ROM. A fresh complete family build began at 0598.

Build 0598 passed nine paired original arcade and Genesis NTSC MAME samples. Each compared 2,048 Plane A names, 2,048 Plane B names, their actual VRAM payloads, and all 64 hardware CRAM words against the approved bindings and same arcade state. Full CRAM DMA samples retained the authored L0. The scene was sampled on each side of the palette boundary, during the A/B overlap, and at held cursor 62. It also passed a 16-pixel horizontal reversal, a 24-pixel vertical camera move from Y=0 to Y=488, and a separate seed-52 approach and terminal capture. These are controlled checkpoint and camera requests through the original dispatcher. They do not establish full player-input coverage.

| MAME position | Fortress A bank-$13 cells | Returning B bank-$0A cells | Pattern, name or CRAM mismatches |
| --- | ---: | ---: | ---: |
| Cursor 60 columns 54 and 57 | 0 | 0 | 0 |
| Cursor 61 column 30 | 0 | 0 | 0 |
| Cursor 61 column 50 | 434 | 288 | 0 |
| Cursor 61 column 50, vertical move | 392 | 288 | 0 |
| Cursor 61 column 50, reverse | 434 | 288 | 0 |
| Cursor 61 column 50, seed 52 | 434 | 288 | 0 |
| Held cursor 62, both tested seeds | 868 | 512 | 0 |

Reproduction uses `states/traces/build0299_graphics/run_fortress.sh` with `ROM_KIND='' bash .../run_fortress.sh 0598`. For the additional fixtures use `CASES='61,50'` with `FORTRESS_MOTION=vertical RUN_SUFFIX=-vertical` or `FORTRESS_MOTION=reverse RUN_SUFFIX=-reverse`. For seed 52 use `CHECKPOINT_SECTION=53 CASES='61,50 62,0' RUN_SUFFIX=-seed52`. The paired hardware dumps and `verify_fortress.py` are in the same evidence directory. Baseline and intermediate raw captures are retained.

The invincible R3-S1 direct start independently matched both 2,048-cell rings and all 64 CRAM words at held cursor 62. The Makefile’s canonical, entry, representative epoch, authored palette, 30-second Genesis NTSC MAME and standard family gates passed. The invincible family check found zero unrelated byte differences.

## Build 0598 artifacts

Counter `596 → 597 → 598`. Source is HEAD `aa6cafe8` plus the local production changes above and retained prior work. Build input `Test_3_0` SHA-256 is `44a1fe074249586349a240463740c0de5ac02dcb5f77d37793be7673d2fbe7ed`. All artifact paths below are relative to `dist/rastan-direct/`.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| `rastan_direct_video_test_build_0598.bin` | 3,886,776 | `c0ab792f59e23a4fb7636c7e7d49a47fbad69310a15624edee9613a94ad52de5` |
| `rastan_direct_video_test_build_0598_S3-1.bin` | 3,886,776 | `31adc5864eea54541d21ef574f66451e4f4149289c6824ec7a247f7962f664e8` |
| `rastan_direct_video_test_build_0598_c.bin` | 3,886,776 | `b30726fa47f5db458ced45ad173925c8ae3797c38873b9a8bbd8b794a9509df8` |
| `rastan_direct_video_test_build_0598_d.bin` | 3,886,776 | `af91fc9b9d8ddf51ea430d81bb14d98db68233fa6ca557c19ba309c66ad62adb` |
| `rastan_direct_video_test_build_0598_do.bin` | 3,886,776 | `7f979d50125d97d149c302ed5f25593fcdf829c2e7b31d8b2aced23e497c6117` |
| `rastan_direct_video_test_build_0598_full_hud.bin` | 3,886,776 | `bf3cb8a8962cff2476996eed18429a1e1f8f80d4149bf18143bb90391c482181` |
| `rastan_direct_video_test_build_0598_invincible.bin` | 3,886,776 | `d24685ffe84252307e2f6fd4aa5c81d24cfbbf5c3f071cbd89a6c8d1236ff099` |
| `rastan_direct_video_test_build_0598_invincible_S3-1.bin` | 3,886,776 | `368b1288bdbe65f72ae691fbc79b46c72e53a1aa4058f854795fb1c727a3b416` |
| `rastan_direct_video_test_build_0598_s.bin` | 3,886,776 | `3073503868a726b44b86f0b88d483fde6ce5863298776283bad5b325fe0cf96d` |

## Project impact and acceptance

The changed production files are `tools/translation/compile_pc080sn_genesis.py`, `apps/rastan-direct/src/fg_tile_cache.s`, `apps/rastan-direct/src/tilemap_hooks.s`, and `apps/rastan-direct/src/dma.s`. Declarative opcode replacement remains at 235 sites and canonical coverage delta remains `0x3B000`. The corrected descriptors retire legacy payload, lookup and CRAM selection for the qualified fortress interval. Later stages retain their established path. This builds on KF-068, KF-079 and KF-101–103 and establishes KF-104. OPEN-017 and OPEN-006 remain open. The unresolved exceptional mixed-background sequence and R3-S2 presentation are outside this result.

Tighe’s BlastEm check starts from the normal or invincible R3-S1 derivative. Approach the fortress, backtrack briefly and jump near the wall, then continue through the doorway. Check that the wall and doorway render with their intended tiles and colors and that retained sky/cave background and Rastan’s palette stay correct across the overlap. Natural gameplay and hardware acceptance remain pending. STOP after the fortress correction and build family. No push.
