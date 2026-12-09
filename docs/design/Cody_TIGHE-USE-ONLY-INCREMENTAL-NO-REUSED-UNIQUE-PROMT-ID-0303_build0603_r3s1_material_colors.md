# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0303

Cody · Build 0602 baseline · Test 3.0. Existing source and ROM work are retained. KF-068 and KF-079 govern native video and scanout ownership. KF-103/KF-104 cover the existing progressive CRAM and cliff/fortress routes. KF-105/KF-106 cover the rope and moving rock restorations. This task updates two authored material decisions. OPEN-017 stays open and OPEN-006 is context. No contradiction to the verified production selection path.

## Source attribution and mappings

In the paired stage-entry capture, the miscolored ceiling strip alternates source tiles $16BE and $16BF in arcade bank $0B, in the same row as $00D8/$00D9. Genesis was consuming the authored Line 3/index-and-payload bindings exactly. Move both to the donor cave-material Line 2. Source pens 10, 11, 12 and 13 now use indexes 6, 7, 8 and 2, selecting $0A88/$0660/$0644/$0422. Pen 10 appears only in $16BF. The old Line 3 mappings were 10→6, 11→7, 12→4, 13→1. The eight active geography assignments are updated together. Registry ID PAL-R3-S1-CAVE-CEILING-001.

The brown strip is four columns of arcade bank $1A in the late cliff ring. Its original authored Genesis binding used the sunset Line 2 shades. The existing runtime's pen permutation preserves those shades as specified. Twelve codes share identical source patterns with adjacent bank-$07 ground. These codes are $00CD/$00D2/$00D5/$00D6/$00D9/$00DA/$00DD/$00DE/$0112/$0116/$0123/$0125. For source pens 8–13, their previous Line 2 indexes were 14, 7, 8, 10, 1, 12. Their corrected Line 0 indexes are 1, 11, 7, 8, 6, 5, using exactly the existing red ground payload for each code. The four leading edge codes $0487–$048A preserve the original black edge on pen 6 at L0:1, use muted warm L0:10 for their pen 8, and use neutral L0:2 for pen 5. Pen 5 previously selected L2:15 and pen 6 selected the opaque-black L2:3. Other edge pens use the same red ramp. Both late geographies are updated. Registry ID PAL-R3-S1-ROPE-WALL-001.

The two authorized edits replace 18 palette-qualified bindings. They reuse twelve existing packed patterns and add six new encodings (two ceiling and four edge). Eighteen obsolete unreferenced payloads are removed from the profile's graphics catalog. Source patterns, transparent masks, distinct opaque pen counts, violet cliff bindings, all effective CRAM words and original writer ownership are preserved. The exact per-use edit audit, previous profile and reproducible authoring command are in states/traces/build0303_graphics/.

## Architecture

Changed production inputs are Test_3_0.json and palette_decisions.json. The already established native PC080SN semantic cut remains the retained descriptor and camera producer feeding generated final VDP names instead of the arcade chip's name-RAM tail. The same compiler and VBlank publication consume the corrected decisions. No new semantic cut, chip routine removal, compatibility layer, editor change or runtime code change.

## Verification and visual evidence

Paired original arcade and Genesis NTSC MAME fixtures used the established camera harness. The two snapshots match stage, cursor, both scroll positions and the independent background frontier. The compiler's authored payload hashes and actual VRAM name attributes agree. In the entry fixture, all 30 occurrences of the two ceiling tiles were corrected and all 2,018 other A cells matched the baseline. At the rope wall, all 88 bank-$1A cells were corrected and all 1,960 other A cells matched, including the violet cliff. Both fixtures preserved Plane B names and pattern bytes and all 64 hardware CRAM words. The authoring verifier also checked every Test 3.0 geography, sunset row and animation state for identical effective CRAM.

- [Cave ceiling before and after](../../states/traces/build0303_graphics/cave_ceiling_0602_0603.png)
- [Climbable rope wall before and after](../../states/traces/build0303_graphics/rope_wall_0602_0603.png)

The standalone PNGs contain the actual MAME frames enlarged with nearest-neighbor sampling. The matched raw arcade, VRAM and CRAM dumps are archived alongside them.

The final fortress still matched both 2,048-cell name rings and CRAM. The swinging rope again matched original activation and all nine pieces in the hardware SAT. The rising, falling and parked rock sample counts for the controlled normal fixture matched Build 0602. Both material fixtures also passed on the invincible direct start.

## Build and acceptance

Counter `602 → 603`. Build 0603's Test 3.0 profile SHA-256 is `718d8f4bf6114273e995a7cbe1261147c403a6ae9374ec63034271ded344d6bc`. Source base remains `aa6cafe8` plus the retained worktree and the two authored input edits. Opcode replacement inventory and canonical coverage delta `0x3B000` remain unchanged. Canonical, gameplay-entry, representative epoch, palette, 30-second Genesis NTSC and full standard family gates passed. Invincibility separation found zero unrelated byte differences.

| Artifact under dist/rastan-direct/ | Bytes | SHA-256 |
| --- | ---: | --- |
| `rastan_direct_video_test_build_0603.bin` | 3,886,776 | `b44edff7370eafc982215783c827b9f9536294969e58b28cfeb68f2939343f75` |
| `rastan_direct_video_test_build_0603_S3-1.bin` | 3,886,776 | `d0fd17cab07a09d0a4f74a2762606a8d85a5011806b5e95fb52503923f8784f6` |
| `rastan_direct_video_test_build_0603_c.bin` | 3,886,776 | `93e125291b0d1d614d9d0506bfa23df5d100980b8a23f69a68f441d89e00e312` |
| `rastan_direct_video_test_build_0603_d.bin` | 3,886,776 | `f991251afaf6a79e5a016cda7b49a49983431eab078c8175a6ff73975898e61c` |
| `rastan_direct_video_test_build_0603_do.bin` | 3,886,776 | `1de3f19bbce3d01f85cf6f09b80d9deb6174e22273fb6b91491be384f1923915` |
| `rastan_direct_video_test_build_0603_full_hud.bin` | 3,886,776 | `d538422f90ea6504c1ee65387eebd56e6be7e6d14ab1ed1db75614cfa76d6cd9` |
| `rastan_direct_video_test_build_0603_invincible.bin` | 3,886,776 | `a2a258a619f184f215306d8388a1572b3305fc04c65c2ed974986b277e821109` |
| `rastan_direct_video_test_build_0603_invincible_S3-1.bin` | 3,886,776 | `125faa49e7e3ad6eb373ff0df2369a3ef74f79404f7cd57f071a5bc5cc35bd5c` |
| `rastan_direct_video_test_build_0603_s.bin` | 3,886,776 | `3489cc12219c89f8448084910e1c4ff25a443fc167de08888b2621e76850d163` |


In BlastEm, check that the repeating ceiling edge matches the adjacent cave material at R3-S1 entry. At the climbable exterior rope, check that the right-hand strip follows the red ground as the camera pans while the cliff to its left remains violet. Natural gameplay and hardware acceptance remain open. STOP at the two material corrections. No commit or push.
