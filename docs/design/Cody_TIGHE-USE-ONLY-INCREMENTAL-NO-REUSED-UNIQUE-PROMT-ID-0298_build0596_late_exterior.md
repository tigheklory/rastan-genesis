# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0298

Cody · Test 3.0 · baseline Build 0594 on HEAD `aa6cafe8` with the existing local source and build changes. Tighe accepted the 0297 masonry handoff and the earlier 0296 independent B residency. Applicable priors are KF-068, KF-079 and KF-098–102, the 0270/0274 late palette contracts and the existing Test 3.0 profile. No authored palette decision or remap spec changes. OPEN-006 and OPEN-017 remain active.

## Reproduction and cause

Controlled original arcade and Genesis NTSC MAME runs restored original section 57, then sent forward requests through the original camera dispatcher. The Genesis VDP control tap recorded the actual color DMA destination, source, length and Line 0 source words. Terminal CRAM dumps independently verified the values. On Build 0594, at the cursor-59 boundary the palette source changed from the immutable approved ROM row to `staged_palette_words` at `$FF60A6`. The WRAM copy still held the legacy values that had been masked by the ROM row. `.Lpal_keep_sprite_lines` tested `palette_pending` before the selected-source comparison set it. The first DMA was therefore forced by the ownership change without restoring Lines 0 and 1. The VDP command was correctly `$C0000080` with a length of 64 words.

| Build 0594 event | Actual Line 0, pens 0–15 |
| --- | --- |
| Before, cursor 58 and held sky row 6 | `0000 0000 0666 0888 0EEE 0006 0008 000E 044A 08AE 0246 006E 00EE 0040 0060 0080` |
| During, cursor 59 through cursor 61 before row 7 | `0000 0EEE 000E 0468 08AC 046A 0246 0EEE 0EEE 0EEE 0EEE 0EEE 0EEE 0EEE 0EEE 0EEE` |
| Recovery after the original row-7 event | `0000 0000 0666 0888 0EEE 0006 0008 000E 044A 08AE 0246 006E 00EE 0040 0060 0080` |

The original background walker eventually wrapped and set A5+`$13B0`. Original `$059DE8/$059AD4` selected and wrote bank `$09`, which armed the native palette commit through the ordinary dirty path. That path copied the saved sprite lines before the next DMA and ended the corruption. It did not cause the first wrong write. The controlled traversal reproduced both the failure and the recovery with the original arcade cadence as source authority. Line 1 also changed to black followed by fifteen `$000E` entries during the bad interval. The reported purple cliff and rope-wall material also had an independent asset issue. The late foreground compiler used legacy bytes for the non-L0 cliff patterns and the runtime had no late authored L3 owner.

## Correction

At cursor 58's next A column 55, the approved fire-retirement boundary, VBlank selects the late immutable Test 3.0 row. Original sky rows 5 and 6 select their corresponding approved valuations. The native fire destination lease expires there while the original mode-8 writer and clock continue. The already accepted exterior entrance selector and independent B pattern packages stay in use. The legacy exit path now restores the authored sprite/ground lines before a source-change DMA as well as on ordinary dirty publication. The handoff stays inside existing native CRAM ownership. No chip-tail writes or new shadows are introduced.

The compiler consumes the approved prefix, joint-cliff and 59–60 documents for records 59 and 60. It verifies the existing indexed payloads and keeps L0 unchanged. The bank-`$1A` wall on L2 shares the approved bank-`$09` colors, so its offline indexed bytes are translated to the already resident B pen order. The decoded colors agree with the authored mapping, and B name and pattern bytes need no change. The combined whole late/fortress package exceeded its 676-slot limit, so the native compiler installs a bounded 277-pattern late package and a 477-pattern subsequent package with the existing installer. The subsequent package retains outgoing record 60. Fortress assets and palettes are not integrated by this work.

## Runtime verification

The baseline port-level trace shows the correct payload at frame 372, the stale WRAM payload at frame 505, and recovery at frame 932 at the original row-7 event. At the same intermediate fortress-excluded aperture the corrected build's row resides in ROM, with the expected L0 values on every traced full CRAM DMA. At the compatibility exit back to the existing WRAM path, the first DMA also carries the approved L0 even before the next sky event.

The controlled MAME comparison checks the complete A and B rings and actual 64-word CRAM rows at the late prefix, first purple rock, actual wall overlap and retained cliff. The seed-52 runs capture late row 5 and the original transition to row 6 at cursor 58. The seed-57 captures include 116 bank-`$08` and 36 bank-`$1A` cells at the sampled cliff/wall overlap. Eight matched late samples preserve all 2,048 native names and referenced pattern bytes per plane. A separate compatibility-exit sample verifies both authored sprite lines. Five paired 0297 masonry transition captures also pass on 0595. The first 26 CRAM rows and all A record 46–58 map words match Build 0594. Every one of the 23 B packages preserves its name and slot mappings and indexed payload.

Evidence and reproducible MAME tooling are under `states/traces/build0298_graphics/`. Run `bash states/traces/build0298_graphics/run_late.sh 0596` for the seed-57 comparisons. Run the same command with `CHECKPOINT_SECTION=53 RUN_SUFFIX=-seed52 CASES='58,55 58,63'` for the two earlier-seed captures. Analysis uses `python3 states/traces/build0298_graphics/verify_late.py 0596`.

## Build history

The Makefile first produced 0595. Canonical and invincible ROMs and both starts are preserved. Its optional CPU-bar postpatch hit an unrelated false relocation. The scanner interpreted low word `$608A` of the already-resolved native JSR as a short BRA at an old interior instruction boundary of the replaced arcade routine `$054810`. The spec now declares the completed replacement opaque to that scan, preserving the deferred arcade pointer resolution. This made no change to canonical gameplay bytes. The numbered canonical ROMs 0595 and 0596 differ only in their embedded diagnostic build digit and header checksum.

Canonical 0596 gate, entry gate and R1 epoch gate passed. The standard 30-second Genesis NTSC MAME run and complete same-number family gate passed. The invincible R3-S1 derivative matched normal CRAM and both native name tables at the cliff overlap. Counter 594 → 595 → 596. Each delivery ROM is 3,886,776 bytes. Canonical Genesis coverage is `$3B4EB8` with 235 opcode-replacement sites. Production changes are in `apps/rastan-direct/src/{dma,tilemap_hooks}.s`, `tools/translation/compile_pc080sn_genesis.py`, the matching retention gate and the one declared spec span. Source and documentation remain local and uncommitted. No push.

| Build 0596 ROM | SHA-256 |
| --- | --- |
| `dist/rastan-direct/rastan_direct_video_test_build_0596.bin` | `caea1883b5922e8e512eb1f678dce814e6ae96f0e726ac7c9194026fbd3e41b2` |
| `dist/rastan-direct/rastan_direct_video_test_build_0596_S3-1.bin` | `faf86b81cfeb07cecc5a6f224839e35d7bc564e2d7fca971b3be7c3489092d95` |
| `dist/rastan-direct/rastan_direct_video_test_build_0596_invincible_S3-1.bin` | `20a03560bf37f2541062c855a56daac7cbf2d0dcba2c188ae3f0f98690890cc4` |

## USER MUST VERIFY

In BlastEm, play through the exterior stretch where the ground and Rastan turned white in 0594. The exterior ground, Rastan and nearby enemies should retain their colors across the sunset change. Continue toward the purple cliff and adjacent rope-wall. Check the violet rock and wall material as they enter, including on a jump or short retreat. The scripted MAME fixtures use controlled camera requests. Natural traversal and hardware timing still need acceptance. Fortress integration, the swinging-rope actor and sprite recoloring are outside this change.
