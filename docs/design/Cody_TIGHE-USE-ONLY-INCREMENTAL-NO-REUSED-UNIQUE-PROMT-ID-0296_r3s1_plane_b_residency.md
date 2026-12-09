# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0296

Cody · R3-S1 Plane B residency · resumes 0295 · baseline 0591 at `aa6cafe8` · Test 3.0

## Cause and correction

Build 0591 selected Plane B residency from the Plane A record. On entry to backing record 53, its incoming package omitted cave pattern identities still referenced by the independent arcade background ring. The native slot translator then mapped those names to slot 0. Original arcade `$055AD6 → $055B3C → $055C4A/$055C7A` advances the Plane B publication cursor at `A5+$10FC/$10F6` independently of Plane A. Accepted reversal changes B scroll without turning back that cursor. The accepted B vertical branch takes Y from `A5+$10B0` into `A5+$10EE`.

For the Test 3.0 R3-S1 cave overlap, the native B publishers select exact-pattern packages by the **next** B descriptor and the B logical top row. The old cave package remains active up to descriptor 128. The mixed packages cover descriptors 128–131. Starting with descriptor 132, the pre-existing exterior package covers the old ring and incoming column. Each mixed package includes the full physical ring for every subcolumn at the selected descriptor and a vertical guard on each side. Since reversal can expose any physically resident column, the proof does not assume a forward-only crop. The native B row producer derives the last written column as next minus one and follows the retained B vertical gates. The existing B remapper preserves exact pattern identities, uploads changed slots and publishes final native B names. The regular incoming row and column publishers retain their existing dirty staging and VBlank path.

The semantic cut remains at the accepted original camera and descriptor decisions. The retired PC080SN name-RAM publication tail is unchanged. Existing R3 initialization, native pattern ROM, palette data, VRAM allocation, and the final 0591 seed-50/57 maps are reused. Section 53 resolves to seed 52, whose new final-camera name map uses descriptors 124–127 through the same initializer. No new WRAM buffer or ROM pixel copy is introduced.

## Evidence

The previous ordinary-path model measured 596 viewport identities and up to 763 in one resident ring, with an unbounded mixed vocabulary of 1,024 patterns. The independent binary checker tested 6,144 descriptor, subcolumn and Y-top combinations for descriptors 127–132, including the vertical guards. Peak live ring demand was 763 exact identities. The compiler emitted 17 distinct mixed packages for 24 descriptor/vertical windows, each fitting the existing 854 slots. Existing upload mappings, all previously generated seed-fill products and the entire shared pattern ROM region match 0591 byte for byte.

Working evidence is under `states/traces/build0295_graphics/`. Reproduce the offline check with `python3 states/traces/build0295_graphics/verify_plane_b_seam.py` after compiling the Test 3.0 assets.

## Runtime verification

The controlled original arcade and Genesis NTSC MAME probes request section 53 through the original checkpoint lookup. They supply camera motion inputs at the original background dispatcher boundary and leave descriptor advancement, rendering and VDP publication to the game. The captured arcade and Genesis frontier, subcolumn, X and Y match for each test. Each Build 0593 capture matches all 2,048 B names and every referenced VRAM pattern byte relative to the original arcade ring and the existing Test 3.0 pattern encodings.

| Capture | Next B descriptor | Raw B Y | Resident nonzero slots | B viewport slots before A occlusion |
| --- | ---: | ---: | ---: | ---: |
| Seed 52, initial cave ring | 128 | 0 | 513 | 438 |
| First mixed strip, level pan | 129 | 0 | 569 | 422 |
| First mixed strip, upward pan | 129 | 392 | 739 | 472 |
| First mixed strip, downward pan | 129 | 120 | 402 | 342 |
| Horizontal reversal, same frontier | 129 | 0 | 569 | 420 |
| Exterior package installed | 133 | 0 | 267 | 188 |

Separate controlled Genesis checkpoint captures for seeds 50 and 57 match all 2,048 of the corresponding Build 0591 B name words. The reversal capture increases raw B X from 232 to 252 while retaining descriptor 129, subcolumn 0. Build 0592 exposed that correcting residency alone left seed 52 with the wrong initial names. Its seed-52 capture matched 0 of 2,048 names despite correct uploaded pattern bytes. Build 0593 adds that missing source-derived seed product. These captures exercise actual rendering but use controlled movement. Continuous player-driven traversal, natural repeated respawn and visible timing on hardware remain pending.

Run `bash states/traces/build0295_graphics/run_genesis_seam.sh` for the six Genesis fixtures. The paired arcade dumps and the annotated runtime checks are in the same evidence directory.

## Build

The Makefile advanced the counter from 591 to 592 to 593. Build 0592 is preserved as the intermediate candidate. Build 0593 uses Test 3.0 profile SHA-256 `44a1fe074249586349a240463740c0de5ac02dcb5f77d37793be7673d2fbe7ed`. The canonical, gameplay-entry and R1 epoch gates passed, together with the mandatory 30-second Genesis NTSC MAME run. The complete standard same-number ROM family gate passed, and the invincible direct-start derivative reached controllable R3-S1 in Genesis NTSC MAME. Genesis coverage is `$3B4EB8`, with 235 opcode replacement sites. Every delivery ROM is 3,886,776 bytes. The added metadata and link alignment increase the numbered image by 196,608 bytes over 0591. The 573,696-byte shared PC080SN graphics payload matches the numbered 0591 ROM byte for byte.

| Build 0593 deliverable | SHA-256 |
| --- | --- |
| `dist/rastan-direct/rastan_direct_video_test_build_0593.bin` | `1757b2a677f063135ccf6c49c6c10fbf9a8d884594589ad5245f936df87da599` |
| `dist/rastan-direct/rastan_direct_video_test_build_0593_S3-1.bin` | `8ea367fddeb423a9d7396b715983533eb80fe691f423cd10ea55886f82c24937` |
| `dist/rastan-direct/rastan_direct_video_test_build_0593_invincible_S3-1.bin` | `93b15ec8ef3e4f863a57e882b6f06d1b3cd5d30a3c65fe50539c4f55befb6156` |

Source changes are in `apps/rastan-direct/src/{fg_tile_cache,tilemap_hooks}.s`, `apps/rastan-direct/Makefile`, `tools/translation/compile_pc080sn_genesis.py`, and `tools/translation/verify_plane_a_scene_fill_maps.py`. The issue ledger stays open for human gameplay and hardware verification. Source and documentation changes remain local and uncommitted. No push.

## BlastEm acceptance

Play from the R3-S1 direct start through the cave-to-masonry seam. During the overlap, backtrack and change height. On the normal direct start, also die near the entrance and check the restored cave background. Watch for missing background tiles and brief flashes in motion between the sampled positions. Later fortress graphics and unrelated material, sprite and palette issues remain outside this correction.
