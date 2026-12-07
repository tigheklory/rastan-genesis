# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0291

Build 0585 is the user-tested baseline. Build 0586 is the first Test 3.0 candidate and remains preserved, including its direct-start variants. This task addresses a confirmed frontend source-pattern regression and R3-S1 sprite palette routing. It keeps the existing terrain semantic cut, collision, VDP publication, and authored profile.

## Old King Rastan

Matched Genesis NTSC MAME captures at coin-in frame 150 have identical 0585/0586 Plane A and B names, SAT, and all 64 CRAM entries. The throne is Plane B. Of the names in that plane, 84 reference corrupted patterns. For example, physical cell 787 keeps name `$222E` and source code `$243E`. Slot `$22E` starts `0000000000000000` in 0585 and `e8888cff8888dc8f` in 0586. The source image appears clean in 0585 and corrupted in 0586. [0585](../../states/traces/build0291_graphics/0585-throne/0150_0001_0001_0000.png) · [0586](../../states/traces/build0291_graphics/0586-throne/0150_0001_0001_0000.png).

The earlier compiler wrote 596 R3-S1 synthetic logical patterns over source codes `$2235..$2488` in the shared PC080SN ROM region. The frontend preload manifest still references 443 of those original codes. `load_scene_tiles` correctly computes the relocated ROM base plus source-code × 32. The payload at that address was wrong before the loader ran.

R3 A logical IDs remain in their existing map and slot tables. Their physical source IDs now resolve independently in the existing upload records. A and B exact-byte reuse share one appended pool and can also reuse compatible bytes already present in the original region. The entire original 524,288-byte source-code region, including the earlier R1/R2 authored data, returns to the 0585 byte image. The compiler uses the existing native loader's u16 upload code × 32 addressing. No frontend conditional or second renderer is involved.

## R3-S1 sprite palette and L0

At the cave sample, actual resident VRAM payloads for seven player body parts, two sword parts and eight Lizardman parts match their Test 3.0 binding hashes while the SAT selects L3 for every sampled part. The approved parts call for L0 on player and sword, L1 on Lizardman. In 0586, the current sprite palette lookup pointer still targets the Scene 0 row, with effective bank `$33` or `$36` under control nibble `$30`. The R3-S1 stage has no legacy scene-palette asset. The profile installer returned before selecting the gameplay sprite row. This choice is now made at the existing gameplay palette activation boundary for stage 46.

The 0586 exact CRAM initially hid the underlying staged palette divergence. The cave DMA selects a literal resolved row in records 46–52. At its exit, the same code switches back to the staged WRAM row. The 0586 trace finds `$0EEE` repeatedly in the staged L0, written by the frontend palette preparation at Genesis PC `$075D42` during Stage 0. The earlier bootstrap palette writer `$073A02` also writes the same positions. No stage-46 owner replaced that row before the sample. The new presentation path writes Test 3.0 L0/L1 into the existing staging surface outside the cave, keeping original staged L2/L3 for provisional later terrain. This uses the same VBlank boundary and the original stage owner. A live late-stage matched capture remains required.

## Remaining terrain and sprite work

- Cave source addressing is corrected. The integrated physical A/B set and the fixed Test 3.0 cave row remain in use.
- The 0586/0587 terrain compiler only consumes qualified configurations into records 46–52. At record 53 it switches to the pre-existing nonprogressive A/B package. Its outgoing transformed cave names and incoming legacy patterns do not implement the known geographic overlap. The later bank-qualified masonry assignments and approved L0 exterior pattern realization are therefore absent from the active native producer path. The generated identities prove a separate name-residency failure at this handoff. Package 9 has 593 Plane A identities and package 10 has 161, with only two shared. In the complete record 52 backing map, 377 of the 378 used managed slots (2,587 cells) have no incoming translation. The existing `.Linstall_remap_plane` in `fg_tile_cache.s:964` writes zero as the pattern index for such names while preserving the upper attribute bits. Build 0585 had one epoch across 46–58. This identifies a concrete destructive handoff in 0586/0587. The cell count covers the full backing map. A matched live first-bad frame and Plane B cell trace remain pending. Build 0587 leaves this handoff in place.
- The original mode-9 writer runs, but the existing sparse writer in the Genesis hook is gated to R1, and the cave DMA uses the fixed initializer. This is distinct from the known offline convergence. Corrected waterfall phase publication is pending.
- Player and sword reuse already-correct indexed payloads. This build corrects the shared sprite route and reads the existing authored mapping. Reuse is proven for the sampled Lizardmen only. The corrected R3-specific Chimera, bat and other component bindings still need native selection. No unrelated palette edits.

## Build and evidence

The Makefile issued Build 0587 on `rastan-direct-proposal`, HEAD `7240851f`, with working-tree changes. Counter 586 → 587. Production used `Test_3_0`, SHA-256 `44a1fe074249586349a240463740c0de5ac02dcb5f77d37793be7673d2fbe7ed`. The postpatch coverage is exactly `0x384EB8`, with 235 opcode replacements. The canonical gate, gameplay-entry gate, six R1 epoch checks, 1,798-frame USA/NTSC Genesis MAME trace and standard family including invincibility checks passed. [Build log](../../states/traces/build0291_graphics/build.log).

| Artifact | Size (bytes) | SHA-256 |
| --- | ---: | --- |
| `dist/rastan-direct/rastan_direct_video_test_build_0587.bin` | 3,690,168 | `005001d35df5eae67117b7ad89da3e442b7f03808ed113dad65b3f814158f756` |
| `dist/rastan-direct/rastan_direct_video_test_build_0587_S3-1.bin` | 3,690,168 | `ea70f4403789d2c6b0975a6f28210b7f6b39a8dd51ee54a155a370efbb4bda79` |
| `dist/rastan-direct/rastan_direct_video_test_build_0587_invincible_S3-1.bin` | 3,690,168 | `e3af9d0ed8fe8cd7f1ecac7c3c887639e34944966068382a7212169ca25b688d` |

The ordinary and invincible direct starts are separate. Their bytes differ only at the existing invincibility configuration byte `$060007` and the Sega checksum. The invincible direct start reached live cursor 48 at frame 1,200 in the existing Genesis MAME movement probe. [Family hashes](../../states/traces/build0291_graphics/rom_sha256.txt) · [Movement evidence](../../states/traces/build0291_graphics/0587-route/route.tsv).

The 0587 throne capture restores all 84 affected Plane B cells to the 0585 payloads while preserving the names, SAT and CRAM. The direct-start cave entered stage 46 at frame 376. At frame 496, all 593 Plane A and 847 Plane B generated uploads matched the actual VRAM bytes, and all 64 cave CRAM words matched their compiled values. The same sample verifies ROM bytes, VRAM, SAT and selected CRAM for the 17 body, sword and Lizardman pieces. [Throne capture](../../states/traces/build0291_graphics/0587-throne/0150_0001_0001_0000.png) · [Cave capture](../../states/traces/build0291_graphics/0587-cave/frame.png) · [Runtime data](../../states/traces/build0291_graphics/runtime_verification.json) · [Terrain upload check](../../states/traces/build0291_graphics/cave_upload_verification.txt).

## ROM and legacy graphics

| Build | ROM bytes | Native PC080SN pattern region | ROM region base |
| --- | ---: | ---: | --- |
| 0585 | 3,624,632 | 524,288 bytes | `$2449C0` |
| 0586 | 3,657,400 | 551,392 bytes | `$245940` |
| 0587 | 3,690,168 | 570,400 bytes | `$245940` |

The restored source region retains all 16,384 original slots. A and B contributed 1,443 authored payload demands. The revised compiler reuses two by exact indexed bytes and appends 1,441 unique 32-byte payloads (46,112 bytes). This adds 19,008 bytes to the PC080SN region compared with 0586. The numbered ROM grows by 32,768 bytes at the linked layout boundary. The generated A and B upload records resolve source codes independently of the map IDs and VRAM destinations. The A cave occupancy remains 593 in the existing 676 slots, B remains 847 in its existing context, and the SAT graphics reservation remains 49 16×16 cells.

The complete original source region compares byte-for-byte with 0585. A compiler comparison separately verifies all 46 legacy A maps and alternates, all 13 legacy A package slot-to-ROM payload sets, and both legacy B package tables and payload sets against Test 2.0. The normal R1 entry and six R1 epoch gates ran in MAME. A complete Round 2 visual replay remains outstanding. [Legacy and transition checks](../../states/traces/build0291_graphics/legacy_and_transition_verification.txt).

## Scope, issue impact and user verification

Source changes are in `tools/translation/compile_pc080sn_genesis.py`, `apps/rastan-direct/src/vdp_comm.s`, `apps/rastan-direct/src/dma.s` and the Makefile. Other task changes are this report, the open-issue updates, the append-only agent log and generated build/evidence outputs. The existing native package and palette staging mechanisms remain the publication boundary. No remap spec, arcade collision/gameplay, delayed audio, authored profile, or Palette Composer changes were made for 0291. No commit or push.

OPEN-006 and OPEN-017 remain open. No issue was closed. The source-slot alias was added as KF-098 and is distinct from KF-090's DMA source-bank crossing. The related palette decisions remain unchanged, including `PAL-PC090OJ-GAMEPLAY-RASTAN-SWORD-001`, `PAL-PC090OJ-STAGE1-LIZARDMAN-001` and `PAL-PC090OJ-STAGE1-CHIMERA-001`.

Use the canonical ROM to check the Old King on the title sequence. Load either R3-S1 direct-start file and press Start to check Rastan, the sword and the Lizardman at cave entry. Use the invincible file to reach the masonry and exterior. Report the first visible break and whether Rastan's colors remain correct there. Later terrain, waterfall animation, the preferred exterior L0 terrain and complete R3 sprite bindings remain pending. Tighe's gameplay acceptance remains pending.
