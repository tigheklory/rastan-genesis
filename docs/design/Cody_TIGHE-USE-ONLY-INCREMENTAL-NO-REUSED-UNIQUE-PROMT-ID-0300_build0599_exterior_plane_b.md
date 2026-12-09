# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0300

Cody · Test 3.0 · baseline Build 0598 with local work on `aa6cafe8`, regression reference 0596. Tighe verified the fortress in 0598 and the earlier exterior in 0596. This extends KF-101 and KF-104. KF-068 and KF-079 remain HIGH for native video and shared scroll ownership. OPEN-017 remains open, and OPEN-006 is architecture context. No contradiction to an existing finding.

## Exterior reproduction

Matched original arcade and Genesis NTSC MAME fixtures use the established section-53 checkpoint/camera harness and compare real VDP VRAM and original name RAM. Each snapshot contains 2,048 B cells. 0596 and the canonical 0597 direct start match all five snapshots.

| A cursor/next column | Independent B descriptor/subcolumn | Wrong B cells in 0598 | Names pointing into sprite slots |
| --- | --- | ---: | ---: |
| 56/26 | 134/13 | 1,440 | 106 |
| 56/45 | 135/7 | 1,280 | 93 |
| 57/15 | 136/8 | 736 | 27 |
| 58/25 | 138/13 | 320 | 2 |
| 59/20 | 140/10 | 384 | 4 |

Every wrong cell uses the raw arcade code as the Genesis slot. At 56/26 row 18 column 11, arcade tile $15A0 produces name $55A0, which references Genesis slot $05A0 at VRAM $B400. This lies inside the sprite reservation $A760–$BFFF. The early affected descriptors precede fortress B descriptor 145.

## VRAM investigation

The generated package binaries assign B slots 1–662, 1664–1791 and 1920–1983, in VRAM $0020–$52DF, $D000–$DFFF and $F000–$F7FF. The fortress package uses 662, 128 and 51 slots across those ranges respectively. At the early exterior, runtime observed B package 4 and zero Plane B pattern transfers from cursor 56 to the cursor-59/20 fixture. The actual VDP command trace through the fortress observed 725 B transfers, each 16 words, increment 2, starting at aligned destinations in its legal bands. No captured terrain DMA entered the sprite reservation. The fortress package first activated at descriptor 145. The exterior fault is an invalid reference to a sprite or empty slot, with neither VRAM overflow nor premature fortress activation in the reproduced path.

At the branch `$072298` of canonical 0598, the debugger observed 12 ordinary column calls with D7 bit 16 set. For example, descriptor 134 subcolumns 0 and 1 had D7=$00064000 and D3.W=$051C immediately before the slot-resolver bypass. At descriptor 145 all 16 calls explicitly set that bit with the approved returning cave source.

## Correction

Build 0598's native column producer `.Ldirectional_publish_column_native` added a bit-16 tag in D7 to identify descriptor 145's pre-resolved native slots. The ordinary descriptor load writes D7.W and leaves D7's upper word intact. The inherited tag can bypass `fg_boundary_resolve_b`, sending raw source codes to the existing staged names and VBlank publisher. Build 0597's ordinary producer never used this tag. Initialize D7 with `moveq #0,%d7` before loading attribute bits. Descriptor 145 still explicitly sets the tag, preserving its qualified output. The native row path uses its separate initialized selector.

The existing semantic cut remains the original directional background column's descriptor/strip producer before its PC080SN name-RAM tail. The fix restores the ordinary native slot resolver at that boundary. It changes only `apps/rastan-direct/src/tilemap_hooks.s`, with no remap-table, slot allocation, palette profile or DMA changes.

## Verification

The candidate matched all 10,240 Plane B cells across the five exterior fixtures. Its Plane B name tables were byte-identical to Build 0596 at all five positions. Its Plane A names and CRAM were byte-identical to Build 0598 at those positions. At the fixed branch `$07229A`, 176 ordinary columns took the resolver and all 16 descriptor-145 columns retained the native-slot path in the section-53 trace through the end of the stage. The observed DMA ranges and package transitions matched the baseline.

Seven fortress fixtures matched both 2,048-cell name rings, referenced graphics and all 64 CRAM words. They cover the Line 3 handoff on each side, the sunset/cave overlap at cursor 61, a vertical move at that overlap, and the held terminal scene from seeds 52 and 57. They are scripted original arcade and Genesis NTSC MAME comparisons using the original camera dispatcher. Natural play remains Tighe's acceptance step.

Evidence and executable reproduction scripts are in `states/traces/build0300_graphics/`. Run `ROM_KIND='' CHECKPOINT_SECTION=53 CASES='56,26 56,45 57,15 58,25 59,20' bash states/traces/build0300_graphics/run_fortress.sh 0599` after loading `tools/setup_env.sh`. The paired captures are read by `compare_exterior.py 0599`. The DMA probe sets `TRACE_B_DMA=1 TRACE_B_BRANCH=0x7229a RUN_SUFFIX=-probe CASES='59,20 62,0'` with the same checkpoint. Its logs are read by `verify_dma.py genesis-0599-59-20-probe genesis-0599-62-0-probe`. The corresponding 0598 PC is `0x72298`. `verify_fortress.py` checks the retained fortress output.

The invincible direct start independently passed the previously failing 56/26 exterior point and held fortress state at cursor 62. Canonical, gameplay entry, representative epoch, authored palette, 30-second Genesis NTSC MAME and full standard family checks passed. The invincible comparison found zero unrelated ROM differences.

## Build 0599

Counter `598 → 599`. Source remains at HEAD `aa6cafe8` with the local correction and existing prior work. Opcode replacement count remains 235. Canonical coverage delta remains `0x3B000`. The effective Test 3.0 profile SHA-256 remains `44a1fe074249586349a240463740c0de5ac02dcb5f77d37793be7673d2fbe7ed`. The full numbered family and both direct starts are in `dist/rastan-direct/`.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `rastan_direct_video_test_build_0599.bin` | 3,886,776 | `c61fd92f788514e7c897e3051721094b989a1076f870ac608bd88b3ea8315628` |
| `rastan_direct_video_test_build_0599_S3-1.bin` | 3,886,776 | `0cd1a538efb4527f890f395d71ff5b3b81557c4e21419242a1c0e0a44e724c23` |
| `rastan_direct_video_test_build_0599_c.bin` | 3,886,776 | `d8f4f695432189c7ff1c5fa6ff26bbeaf2e96f37ced64c0a7f8b9adf7e56df40` |
| `rastan_direct_video_test_build_0599_d.bin` | 3,886,776 | `34c3f6026c37209c6bf8dccb8129daacb65fec0c733e93808bc39973e939411e` |
| `rastan_direct_video_test_build_0599_do.bin` | 3,886,776 | `2d4359ab203c42c032257b10d2d58459544f4755af17af137cbe9553dab2ca8a` |
| `rastan_direct_video_test_build_0599_full_hud.bin` | 3,886,776 | `26f7fb0f3607823ea3d2da20160a0bbccb3f2b89921f77621b22f8be16fcaabd` |
| `rastan_direct_video_test_build_0599_invincible.bin` | 3,886,776 | `a9060b172a6cbd73eb8aa46f25632baf79022139da16cae02df32362fbe979bb` |
| `rastan_direct_video_test_build_0599_invincible_S3-1.bin` | 3,886,776 | `66e1d0d1d58478f8e850c2f9d941e5ee1b9a769be7002496f5f521af1f7051cb` |
| `rastan_direct_video_test_build_0599_s.bin` | 3,886,776 | `89f86cafb6462e3accb79e95010d66ba6656acf8ecb211023a369539a252b525` |

## BlastEm acceptance

Play through the masonry exit and returning fire pit, then descend the long exterior slope. Check the sky and rock pillars for black blocks, holes or enemy fragments. Continue to the fortress and verify the wall and doorway still look as they did in 0598. Real-hardware and natural-play acceptance remain open. STOP at the bounded Plane B regression. No push.
