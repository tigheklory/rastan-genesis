# PROMT-ID-0353 | Axe pickup and R3-S1 falling water

Phase 0 classified this as a focused defect investigation and extension of existing native mapping consumption. KF-069 (display latch, high rediscovery hazard), KF-107 (R3-S1 bank $3F water), and KF-108/109 (source-qualified identity) apply. Deferred candidates do not govern this correction. The reported observations do not directly contradict a confirmed or strong finding. OPEN-006 and OPEN-024 remain open.

## Saved profile evidence

Test 3.0 revision 9 SHA-256 `c10ef9f5c3294925fdc14b78fa8f528d76d68718fb21ac7f3576a3bd162d4a74`. The R3-S1 Axe is assigned five bank-$33 pickup-piece mappings in the `mid48:scripted.bat_leader` frame assignments. The legacy identifier names an encounter slot. The equipped Axe is a separate root mapping. The bank-$4F water edit is explicitly scoped to the R1-S2 resource identity. No game, R3-S1 or progressive sprite mapping supplies bank-$3F water pens for codes $01FC–$0223. The saved profile therefore supplies no R3-S1 water edit for the compiler to consume.

## Axe pickup | root cause confirmed YES | fix implemented YES

R1-S1's original 68000 ROM dispatch at `$04580C` selects the cursor-2 route at `$045ADE`. It scans for marker `$3A` via `$045D10`, sets pickup offset 3 and installs the object in A5+`$0708` through `$045B18/$045CE0`. R3-S1's cursor-48, group-2 route at `$04ADDC` uses marker `$34` and the same pickup offset, slot and constructor. `$04543E` reads the type-`$0C` template at `$0455B0`. It initializes base `$050B` and mode 0. The constructor starts in state 3. Live captures in both subrounds show state 9. `$042A46–$042A66` selects `$BF–$C1` using the offset and original animation clock. The fixed-slot publisher at `$041DF6/$041E0C` dispatches to `$03D054` with a four-piece ceiling. The equipped weapon, bank-`$3E` bats and mode-2 rewards have separate producers or source identities.

Original Arcade MAME observed the pickup at arcade WRAM `$10C708` on both routes. The sprite-control write at arcade I/O `$380000` was `$0063`. Its high bank `$30` and the object attribute's low nibble 3 give bank `$33`. The actual arcade palette words at `$200660–$20067F` agreed across the two runs:

```text
0000 0842 739C 429E 2154 190C 0012 000C 03DE 01DE 0240 0180 4A52 318C 0100 001E
```

Build 0610 had the correct Line 0 CRAM in both subrounds, but the R3-S1 overlay selected rewritten cells only in R3-S1. R1-S1 used the universal emitter's raw indexes. Switching CRAM or applying Rastan's equipped Axe map would change the wrong producer. The compiler now reuses the five existing pickup pieces under their original source bank and codes. A matching destination-scene pickup assignment takes precedence if present. The compact descriptor checks selector interval, retained actor type, exact base, mode, stage and effective bank. The piece lookup reuses the same resident keys and indexed bytes as the R3-S1 overlay. The stage restriction keeps the existing R3-S1 selection and other type-`$0C` weapons on their established paths.

| Arcade source code | Opaque source pen → Genesis index | Existing native variant | Indexed ROM region cell |
| --- | --- | --- | --- |
| `$0511` | 7→5, 10→15, 11→14, 12→3, 13→2, 15→7 | 209 | 4305 |
| `$0512` | 1→1, 2→4, 6→6, 7→5, 10→15, 11→14, 12→3, 13→2, 15→7 | 210 | 4306 |
| `$0513–$0515` | 1→1, 2→4, 12→3, 13→2 | 211–213 | 4307–4309 |

In Genesis NTSC MAME, R1-S1 advanced via player inputs on the invincible direct-start build. At frame 954, selector `$C1`, the three visible pieces `$0515/$0512/$0511` used VRAM tiles `$0557/$055B/$055F` in both releases. The resident keys changed from `$0515/$0512/$0511` to `$A0D5/$A0D2/$A0D1`. Every uploaded cell matched the expected bytes. In R3-S1 at frame 1133, selector `$C1`, both releases published the same visible cells, with resident keys `$A0D4/$A0D2/$A0D1` at VRAM tiles `$0573/$0577/$057B`. Both captured subrounds used Line 0 at VDP CRAM byte addresses `$00–$1F`:

```text
0000 0000 0666 0888 0EEE 0006 0008 000E 044A 08AE 0246 006E 00EE 0040 0060 0080
```

The resident keys, SAT entries and VRAM bytes are recorded together in the [readback table](../../states/traces/build0611_axe_pickup/verified-sat.tsv). The live Genesis slot is at WRAM `$FF0708`, the VDP SAT at VRAM `$F800`, and the resident-code table at WRAM `$FFDD60`. The new table is at Genesis ROM `$1A0890`. An earlier R3-S1 edge-of-screen frame had a one-cell mismatch against the matching frame's resident ledger in **both** builds. The farther-in capture verified all three cells. This is limited sampling of publication, and gameplay acceptance remains with Tighe.

[Original arcade R1-S1](../../states/traces/build0611_axe_pickup/arcade-r1-inset/frame.png) · [0610 R1-S1](../../states/traces/build0611_axe_pickup/0610-r1/frame.png) · [0611 R1-S1](../../states/traces/build0611_axe_pickup/0611-r1/frame.png) · [0611 R3-S1](../../states/traces/build0611_axe_pickup/0611-r3-inset/frame.png)

## R3-S1 falling water | root cause confirmed YES | fix implemented NO

The compiler can only link authored mappings saved for the actual sprite bank. In revision 9, `object:env.falling_water.r1s2` supplies an R1-S2 bank-`$4F` Line 1 mapping. R3-S1's source identity is `hazard.r3.01fc`, original mode 0, state `$19`, markers `$4B/$57` and effective bank `$3F`. Direct qualification starts at backing record 49, live cursor 50, with actors A5+`$0448/$0488`. The missing authoring data is one source-qualified bank-`$3F` map covering all eight opaque pens, 1–8, in the R3-S1 sprite scope. The 40-code inventory is in the [0314 water entity audit](../../analysis/graphics_optimizer/r3s1_pc090oj_color_audit/entities/hazard.r3.01fc.json). The `$87–$8F` family includes coordinate-only updates `$8A/$8C` retaining the `$89/$8B` seeds. An authored mapping must apply to those seeded component cells as well. No bank-`$3F` component or seed in the interval has a matching saved override. No new binding or CRAM assignment was created.

The controlled camera fixture at cursor 50, column 16, let the original actor install, update and publish after camera positioning. The visible R3-S1 water witness matched ten source codes in both Genesis builds. Both builds uploaded the raw indexed payloads and selected Line 3. Original arcade control was `$0063` with object low nibble `$F`, giving bank `$3F`. The palette readbacks were:

| Source | Actual words for opaque pens 1–8 |
| --- | --- |
| Arcade `$2007E2–$2007F0` | `1084 2940 39C4 4206 5248 62CA 7318 5AD6` |
| Genesis CRAM `$62–$70`, both 0610 and 0611 | `0040 0424 0684 0664 00A0 068A 0666 0862` |

Unassisted scripted movement reached the Axe but did not reach a usable water capture. The controlled camera result verifies live fallback publication rather than natural traversal or all animation phases. [Arcade water](../../states/traces/build0611_axe_pickup/water-arcade/actual_frame.png) · [Genesis water](../../states/traces/build0611_axe_pickup/water-0611/actual_frame.png)

## Native implementation review

- The semantic cut is after arcade actor state, bank, selector and orientation selection and before arcade compositor expansion. The fixed-lane native dispatcher uses the existing universal mode-0 frame path.
- The existing native dispatcher bypasses the complete PC090OJ composite expansion and object-RAM writer for these mode-0 pieces. The change operates on retained actor fields and compiled mapping tables.
- The native producer still supplies indexed cells and final SAT attributes to the existing residency queue and VBlank publisher. Original arcade activation, movement, collision, frame clocks, retirement and the retained VBlank handoff remain authoritative.
- This change introduces zero chip mirrors or compatibility surfaces. There is no new transitional producer or retirement boundary. Existing compatibility outside this semantic cut is unaffected.
- The modified descriptor-selection routine assembled with strict `-m68000`. The five existing indexed payloads are byte-identical to 0610. Added data is 36 bytes of descriptor and lookup words. Added code is 16 bytes. ROM alignment overhead, new resident cell capacity and indexed graphics growth are all zero.

## Build and issue status

Source HEAD `5e3f8237`, with the current integrated Test 3.0 worktree. Production profile SHA-256 is recorded above and was verified after the build. The Makefile regenerated profile-dependent assets and native lookups. The editor already uses saved-file cache invalidation. No profile or editor source was edited. Canonical `GATE_PASS`, boot, gameplay-entry, Round 1 phase-1 epoch and 30-second Genesis NTSC MAME trace passed. Invincibility verifier passed with zero unrelated ROM differences. All 18 direct starts passed the selector, checksum and invincibility checks. Round 4–6 retain the earlier native terrain limitations.

Changed `tools/graphics_editor/gen_reindexed_pc090oj.py` and `apps/rastan-direct/src/pc090oj_hooks.s`, appended `AGENTS_LOG.md`, and saved this report and [diagnostic evidence](../../states/traces/build0611_axe_pickup/). Standard build products, manifests, cache inputs and numbered artifacts refreshed. Build produced YES. Build 0611 is 3,952,312 bytes per ROM. No unrelated source changes YES. No commit or push.

OPEN-006 touched and remains open. OPEN-024 remains open. No issue opened or closed. The R2-S2 disappearing-sprite issue is deferred. KNOWN_FINDINGS Option A. USER MUST VERIFY the R1-S1 Axe pickup, R3-S1 Axe pickup and R3-S1 falling water in BlastEm. Next water action is to save the bank-`$3F` map for the R3-S1 falling-water identity, then verify the authored payload through the native publisher.

## ROMs

| Variant | File | SHA-256 |
| --- | --- | --- |
| Canonical | [rastan_direct_video_test_build_0611.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0611.bin) | `9c1790021e5072a03110b994b10767abcf37ac642b292c07b6e7a9ce73e4c3a8` |
| Full-game invincible | [rastan_direct_video_test_build_0611_invincible.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0611_invincible.bin) | `e6f1b8d668495ab91feb5ad3b09612833f24632b16afe88a410fdbd71427d24a` |
| Invincible R1-S1 | [rastan_direct_video_test_build_0611_invincible_S1-1.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0611_invincible_S1-1.bin) | `e6f1b8d668495ab91feb5ad3b09612833f24632b16afe88a410fdbd71427d24a` |
| Invincible R1-S2 | [rastan_direct_video_test_build_0611_invincible_S1-2.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0611_invincible_S1-2.bin) | `a785b4e9e2d3cacd82119423f5061b67107cd019cc8a2de18f101e7af6ced62d` |
| Invincible R1-S3 | [rastan_direct_video_test_build_0611_invincible_S1-3.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0611_invincible_S1-3.bin) | `008a9e43b533a3866c8db254c3371d1e8eb33fe465b58fd52445443ca771d402` |
| Invincible R2-S1 | [rastan_direct_video_test_build_0611_invincible_S2-1.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0611_invincible_S2-1.bin) | `d62173913193a1c0b45b6e4ad905dda7f52be7502b96efd90e08146eb91071ae` |
| Invincible R2-S2 | [rastan_direct_video_test_build_0611_invincible_S2-2.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0611_invincible_S2-2.bin) | `552ea100a4f6f8198edad4d849bf010676913b11d5eb50f8859847fa9a40eb1b` |
| Invincible R2-S3 | [rastan_direct_video_test_build_0611_invincible_S2-3.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0611_invincible_S2-3.bin) | `a40a8ac56e69daee5085c07fd99146099208e76c99fca940cec5d6cda6483655` |
| Invincible R3-S1 | [rastan_direct_video_test_build_0611_invincible_S3-1.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0611_invincible_S3-1.bin) | `00e494366b7c1c2832644d61dd65bd0d2642f8c6b2944d1c0e60f4c56ec490e8` |
| Invincible R3-S2 | [rastan_direct_video_test_build_0611_invincible_S3-2.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0611_invincible_S3-2.bin) | `7992bef51247a8c493ae2e68dfcbe522129758834f30bcc3e0074a5e404f3a8f` |
| Invincible R3-S3 | [rastan_direct_video_test_build_0611_invincible_S3-3.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0611_invincible_S3-3.bin) | `295a725537194f56d89f0d6b669367bee287695a7963a569c6a65b8730696444` |
| Invincible R4-S1 | [rastan_direct_video_test_build_0611_invincible_S4-1.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0611_invincible_S4-1.bin) | `a7a6388a9e2c31c6044cd30f2122d434cc81efd102a80f57e8d11e1dff5295a1` |
| Invincible R4-S2 | [rastan_direct_video_test_build_0611_invincible_S4-2.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0611_invincible_S4-2.bin) | `e71a8497195c3de34bae660fb01d4f2203524679bf889099d4f2da135a73b2fa` |
| Invincible R4-S3 | [rastan_direct_video_test_build_0611_invincible_S4-3.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0611_invincible_S4-3.bin) | `8bd9743bcbad53c9ed24a6267969542e2a7757e01a4918f06f79bd5f8618f814` |
| Invincible R5-S1 | [rastan_direct_video_test_build_0611_invincible_S5-1.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0611_invincible_S5-1.bin) | `d7eaa2bc94592f57e5a1a4577e9b095d354da57d902471ad92345448e27e137e` |
| Invincible R5-S2 | [rastan_direct_video_test_build_0611_invincible_S5-2.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0611_invincible_S5-2.bin) | `e8423fb21a6176df0482f57c4f46ab8a3844f4f765b936d96b5664c50b3bdd9f` |
| Invincible R5-S3 | [rastan_direct_video_test_build_0611_invincible_S5-3.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0611_invincible_S5-3.bin) | `5bb5cecb99678c443cc149edf0cc55e48f86cddb5408706d8ef48d65f89a255a` |
| Invincible R6-S1 | [rastan_direct_video_test_build_0611_invincible_S6-1.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0611_invincible_S6-1.bin) | `2bfa777a2192903ebeeb3d4f2d7f97124ba7737be42185446397b55ecb01e586` |
| Invincible R6-S2 | [rastan_direct_video_test_build_0611_invincible_S6-2.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0611_invincible_S6-2.bin) | `db57edde6887fd90f90bffadf4ac57f3c371852a7c2e5129a8c89c6d604341ee` |
| Invincible R6-S3 | [rastan_direct_video_test_build_0611_invincible_S6-3.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0611_invincible_S6-3.bin) | `0639f61904cdfdc7558b9eed2385321b7dff30c37a2b9083be2f04cffae6b35d` |
