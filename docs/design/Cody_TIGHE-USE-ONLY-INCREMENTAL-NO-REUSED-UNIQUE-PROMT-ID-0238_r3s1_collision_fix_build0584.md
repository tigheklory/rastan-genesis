# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0238

## Phase 0

HEAD a44709b7, counter 583. Extending OPEN-017 and Andy 0229's runtime collision investigation. KF-067 (separate gameplay collision surface), KF-079 (shared scroll authority), and KF-068 (native semantic graphics boundary) apply. Build 0583 display evidence and authentic offline descriptors are the baseline. No contradictory finding. Pending matched original arcade and Genesis NTSC probes.

## Confirmed first divergence

Original arcade MAME, selector `$FD`, seeds all 4,096 words at `$10DE00` from record 46. Genesis NTSC Build 0583 enters at the same player coordinates (32,200) and scroll (0,0); its collision ring at `$FF1E00` has 1,016 wrong words and exactly matches the shared records 0/23 collision image. Build 0583's first fill store at `$07067A` has retained cursor 46, countdown 64 and collision index offset `$0000`, proving it selected compressed map 0 for the first column. It reads its collision ID from the visual metadata indexed by `fg_boundary_active_record`. The Build 0583 ownership repair installs R3 graphics at the subsequent retained scene-fill return. This leaves the earlier fill's collision writes behind.

At frame 675, the mapped player consumer at Genesis `$053FB0` reads `$0000` at `$FF3070` (row 36, column 56) with scroll `$00FA/$0159` and player X/Y 160/98. This is a record-46 cell outside the entering frontier. Original arcade ring evidence gives `$0001`. Build 0584 reads `$0001` at the corresponding player probe and matches every entry word, on the direct path and after an actual R2 boss defeat with HP assistance. Its assembly uses retained `A5+$013E` for the original `A5+$10AA` full-fill countdown.

## Build 0584 follow-up

The first four entering columns also need independent cursor ownership. On Build 0584, the retained cursor is 47 and the countdown is zero, but the publisher still uses compressed record-46 map 42 for columns 0–3. After descriptor-group rollover it uses record-47 map 43. A live probe on that stale first column at frame 845 reads `$0001` at `$FF2C00` (row 28, col 0); the entering record has `$0000`. The actual staged visual slots for all four columns match record 46 (0 mismatches per 32-row column against the matching logical window; 19 mismatches per column against record 47). Thus the same late graphics-owner synchronization also affects visible terrain. Build 0584 remained at cursor 47 in the input replay. It is preserved as an intermediate candidate.

The follow-up independently publishes collision from the retained cursor for initial and streaming calls. Before normal incoming visual publication, it also synchronizes the package through the existing installer if the owner still differs. This happens at the strip boundary, before waiting for the next descriptor-group rebuild; the post-camera redraw keeps ownership of the completed initial visual record. No collision lookup, offsets, compiler tables or retained postprocessor changes.

## Verified Build 0585 result

The same right, jump and attack inputs reach cursor 48 at frame 1121 on direct entry, and at frame 2477 after the actual Round 2 boss transition. The latter test starts at the R2 boss and assists only player HP during the fight. It uses the retained boss and round-transition code. The direct-entry replay uses no damage or state assistance.

| Test | Entry word differences (of 4,096) | Cursor-47 player-probe differences | First four staged visual name columns |
| --- | ---: | ---: | --- |
| Original arcade MAME, stage 46 direct | 0 | Original entry used as runtime source authority | — |
| Genesis NTSC 0583 direct | 1,016 | 6,280 of 19,671 | — |
| Genesis NTSC 0584 direct | 0 | 288 of 19,919 | 19 mismatches in each 32-word column |
| Genesis NTSC 0585 direct | 0 | 0 of 19,481 | 0 mismatches in each column |
| Genesis NTSC 0585 after R2 boss | 0 | 0 of 19,387 | 0 mismatches in each column |

Counts are for retained player collision read taps at cursor 47, deduplicated by frame, consumer PC, address, value and mode. Expected source ownership uses record 47 before the next-column frontier and record 46 in the retained columns. The first four collision columns have 20 mismatched words each on 0584 and zero each on 0585. Visual comparisons check each 32-word physical staging column against its corresponding valid logical ring window. The matched frame-845 player read at Genesis `$053F6A` has identical X/Y and scroll on both builds and changes from `$0001` to the correct `$0000` at `$FF2C00`.

The 0585 R1 opener checks 14,642 reads and the R2 opener checks 14,463 reads, with zero differences against descriptor authority, and both entry rings are exact. Their route TSVs match the 0583 R1 and 0584 R2 runs byte-for-byte. The normal build also passed the canonical, gameplay-entry, six-case R1 epoch and original collision/visual-equivalence gates. The separate original arcade input sequence supplied the complete runtime entry ring. It did not reproduce the entire later Genesis input route, so the subsequent ring comparisons use the original descriptor columns and the measured retained frontiers.

The original Makefile 0585 smoke launch stalled after frame 14 in its shared MAME home. The same instrumented harness completed 1,798 frames on the preserved numbered 0585 ROM using an isolated home and explicit MIDI provider setting. The interrupted family build resumed with its Makefile variant targets. Both standard families and the generated direct-start derivatives passed their variant checks under their original build numbers.

[Machine-readable before/after evidence](../../states/traces/build0585_r3s1_collision/verification.json) · [Focused probe](../../tools/mame/scripts/r3s1_collision_probe.lua) · [Instrumented smoke summary](../../states/traces/build0585_r3s1_collision/smoke_home/genesistrace/genesis_exec_summary.txt)

## Native architecture and issue impact

The semantic cut remains original `$055968`, reached from `$055950` after the selector and column are known. The retained PC080SN destination-walk and per-cell descriptor/visual emission had already been replaced at this cut. The native publisher now chooses the gameplay collision product from the authoritative retained descriptor cursor and writes it to the existing collision ring. The independent visual side uses the existing package install and final-format native column, with its original dirty flag and VBlank commit. No chip-tail patch site, shadow, mirrored map, runtime descriptor translator, or separate collision engine was added. Original movement, lookup, scripts, postprocessing and VBlank timing still own their behavior. No new compatibility component or retirement dependency. Known-findings impact is corroboration of the existing gameplay collision and scroll authority findings. OPEN-017 receives the verified R3-S1 evidence and remains open.

Source change is limited to the native selector-0 publisher in `apps/rastan-direct/src/tilemap_hooks.s`. Runtime evidence adapts the Build 0378 control sampler and Build 0169 collision taps. Existing offline palettes and the selected Test 2.0 SHA `4339688ebe07bc121d5108d464f57b320a6628f4c36cdd71a95cfe5ea8c964cf` were preserved. Progressive palette data was not integrated. MAME snapshots still show the existing provisional R3 colors.

## ROMs

Every listed ROM is 3,624,632 bytes. Build counter 583 → 584 → 585. The canonical manifest retains 235 opcode replacements. No prior numbered build was overwritten. No commit or push.

| Artifact under `dist/rastan-direct/` | SHA-256 |
| --- | --- |
| `rastan_direct_video_test_build_0584.bin` | `a91aa747eace75866bc446cf53f2e8582651dd4357ec4d5a963757f671f12f9f` |
| `rastan_direct_video_test_build_0584_S3-1.bin` | `3c22a85bd31bc18eec104cc0721ae69505614001a11118d97c6354ce094433f0` |
| `rastan_direct_video_test_build_0585.bin` | `71ca2ead91a5154a398fbeceb85076cf9a00c950b88cd1ec4e566ad115152120` |
| `rastan_direct_video_test_build_0585_S3-1.bin` | `5766fd2f64670f12f0e3ed102376d155ceb3b61f40f03831acfdf9ec7f2aa5bf` |

[Full Build 0584/0585 family SHA-256 manifest](../../states/traces/build0585_r3s1_collision/rom_sha256.txt). Scoped source and document diff checks passed. Generated objdump whitespace remains in the regenerated disassembly.

## NEXT ACTION

Load **Build 0585 S3-1**, start at Round 3, and walk and jump across the first raised ledge and into the following terrain. Check for an invisible block, footing that disagrees with the displayed terrain, and the same issue after losing a life. The replay proves progression beyond the reported blocking region and ends later in cursor 48. The full subround and Tighe's interactive gameplay acceptance remain pending.
