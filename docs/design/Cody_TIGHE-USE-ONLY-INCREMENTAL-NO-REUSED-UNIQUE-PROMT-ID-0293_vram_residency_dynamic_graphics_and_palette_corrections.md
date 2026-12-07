# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0293

## Baseline

Build 0590, `rastan-direct-proposal` at `7240851f`, counter 590. Preserve KF-098, KF-099, the previously proven palette events, and original arcade gameplay. The Test 3.0 terrain consumer currently covers cave, masonry and the selected exterior L0 material. Its independent Layer B context and later Plane A package handoffs require verification. OPEN-006 and OPEN-017 remain active. This work reuses the existing 0197 source audit, 0278 native-consumer inputs, 0291/0292 evidence, and Genesis NTSC MAME checkpoint tooling.

## Initial diagnosis

The compiler's current Layer B model allocates a full four-descriptor seam at selected Layer A record boundaries. This differs from the original independent Layer B publication frontier. For example, the full seed-52 B ring is descriptors 124–127 (847 patterns), while the streaming record-53 package holds 126–129 (854). The all-row union 124–129 uses 1,024 patterns. It exceeds the 854-slot B band. That union is a conservative full-ring inventory. It does not prove that the visible viewport requires 1,024 patterns simultaneously.

The post-camera native B reconstruction contains no checkpoint seed maps for records 50, 52 and 57 in 0590. The existing controlled seed tests can distinguish a missing post-camera product from continuous-streaming retirement. The Plane A 55→56 package omits all 71 managed identities used by the completed backing record 55 even though the live transition can expose overlapping terrain. That loss is possible with spare managed slots.

## Next action

Compare the captured seed viewport to the corresponding original full-fill source. Correct representable checkpoint products and the proven outgoing Plane A vocabulary in the existing native compiler and publication path.

## Native VRAM map and measured demand

| VRAM byte range | Normal gameplay owner |
| --- | --- |
| $0000–$001F | Pattern zero, reserved |
| $0020–$52DF | Plane B patterns 1–662 |
| $52E0–$A75F | Plane A patterns 663–1338 (676 slots) |
| $A760–$BFFF | PC090OJ graphics, 49 cells of 128 bytes. Frontend full HUD reserves the first 20 cells in this band when active. |
| $C000–$CFFF | Plane B name table (64×32) |
| $D000–$DFFF | Plane B patterns 1664–1791 |
| $E000–$EFFF | Plane A name table (64×32) |
| $F000–$F7FF | Plane B patterns 1920–1983 |
| $F800–$FA7F | SAT, 80 entries, 640 bytes |
| $FA80–$FBFF | 384 bytes after SAT, outside the existing pattern allocators |
| $FC00–$FFFF | Horizontal scroll page. Full-screen mode writes the first four bytes during normal publication. Keep the rest reserved with the page. |

The name-table and SAT boundaries are checked against the native addresses in `vdp_comm.s`, `fg_tile_cache.s`, `pc090oj_hooks.s` and the compiler's allocation bands. The two current gaps total 1,404 bytes outside live normal full-screen writes. No new general allocation is authorized in either gap. The effective free capacity falls to 10 managed A slots in the late 666-pattern epoch and zero B slots in the 854-pattern seam. That is package occupancy. Sampled hardware contributes separate lower bounds of 215 distinct A names, 593 distinct B names and 27 unique sprite pattern cells, with 28 observed SAT entries at peak in the 0590 checkpoint captures.

The 0197 ORIGINAL ARCADE source reference replay models independent B frontiers for seeds 46, 50, 52 and 57. With exact pattern deduplication, across all 32-row placements the peak before Layer A occlusion is 596 for the viewport and 763 for a complete 64-column resident window. These are conservative Y envelopes within the reference paths. They do not cover all gameplay reversals, traversal and dynamic occupancy. The raw-code full-height package union reaches 1,024 in one seam, so blindly merging those packages is invalid. The current package switches nevertheless omit already needed identities below the supported visible capacity. In the unoccluded reference inventory at record 53, seed 46 has an upper witness of 170 missing identities in context 3. The witness starts at B publication 192. The comparable record-54 reference has up to 430 missing before Layer A occlusion. The modeled bounds and actual hardware counts are [recorded separately](../../states/traces/build0293_graphics/residency_measurements.json). Continuous peak A and sprite workload across every geography has not been captured.

## Build 0591 corrections

The semantic cut remains the arcade full-fill completion at `$050482` and final camera at `$050538`. The existing native post-camera B path now receives completed source products for checkpoint seeds 50 and 57. The compiler derives the exact four descriptors from the original seed selector and final camera Y. In these two fresh fills the first logical column belongs to the first filled descriptor, even though the retained pointer has already advanced to the next descriptor. All 2,048 names per map are independently verified against original data and actual native package slots.

The controlled Genesis NTSC MAME checkpoint captures set a section request before the original seed lookup. They do not alter the camera or render buffers. Against the expected map, 0590 has 1,968 missing B names at seed 50 and 1,787 at seed 57. All 2,048 expected names match actual 0591 VRAM at both seeds. Seed 50's representative cell 2 uses descriptor 120, logical row 32, source `$12A5`, and ROM address `$2CFFA0`. The name changes from `$4000` to `$41C3` and the referenced VRAM bytes match ROM. Seed 57 similarly restores descriptor 134 tile `$15C1` in cell 6. [Runtime evidence](../../states/traces/build0293_graphics/runtime_verification.txt) · [Seed 50](../../states/traces/build0293_graphics/0591-seed50/frame.png) · [Seed 57](../../states/traces/build0293_graphics/0591-seed57/frame.png).

The generated A packages now include previously reachable identities from backing records 54 and 55 at the incoming record-56 boundary and from 57 and 58 at record 59. The allocator retains exact old slots for every managed identity in those outgoing maps. The incoming A counts are 228 and 666 within the existing 676 slots. This corrects demonstrated missing translations without adding graphics bytes. Existing native composition and package uploads stay in use. Full natural transition, later palette integration, seed 52 and repeated natural checkpoint restore remain open. [Static slot evidence](../../states/traces/build0293_graphics/plane_a_slots.txt).

## Materials and dynamic graphics

- The offline comparison tool reproduces the saturated exterior red from the approved 0266-derived L0 artwork. Build 0590/0591 use that approved representation. The original arcade panel is browner. No new exterior palette was substituted. [Original versus approved](../../states/traces/build0293_graphics/approved_exterior_comparison.png) · [Actual 0590 exterior](../../states/traces/build0292_graphics/0590-exterior-checkpoint/frame.png).
- Stationary waterfall bank `$05/$1B/$1C/$1D` and cave floor banks `$06/$0B` share several original shades, including `$0445/$0467/$069B/$07CD`. The approved configuration assigns different Genesis colors to some of these even within the same source bank. For example, `A/035E/01D` uses `$0422/$0640` for two static shades while `A/0096/01D` uses `$0664/$0666`. This accounts for a material difference in the approved asset product. A local correction must identify the exact platform and adjacent floor fixture and preserve animated pens 14/15 plus per-tile depth. The precise screenshot ceiling tile and cave water-pit missing cells remain unqualified. [Source and CRAM examples](../../states/traces/build0293_graphics/cave_platform_mappings.txt) · [Waterfall comparison](../../states/traces/build0293_graphics/approved_waterfall_comparison.png).
- The swinging rope is PC090OJ base `$00F4`, activated through `$04B118/$041BCA` and selecting poses through `$040FE0`. The current universal native frame index has all 45 audited ordinary nine-piece frames in both orientations. Static frame omission is therefore excluded for this family. A live activation-to-lane-to-SAT trace is still needed to distinguish dispatch, clipping, palette and residency. The exterior moving blocks have not been identified against a live source producer. Their hardware classification remains open.
- The remaining scoped sprite binding gap from 0292 remains. No native color corrections were applied to the horned warriors, skeletons, bats, harpies, snakes, falling-water sprites, pickups, pit-flame sprites or fireball projectiles. Existing authored firepit terrain and depth exceptions remain in place. This build does not consume the remaining fortress mappings or alter the R3-S2 handoff.

## Build and acceptance

Build 0591 uses production `Test_3_0`, SHA-256 `44a1fe074249586349a240463740c0de5ac02dcb5f77d37793be7673d2fbe7ed`. Counter 590 → 591. Every standard variant and both R3-S1 derivatives are preserved. All are 3,690,168 bytes. The 573,696-byte PC080SN pattern region is byte-identical to 0590. Changes add seed name products and package entries only. The 0590 cave-entry and Old King sample both match 0591 byte-for-byte in actual VRAM, CRAM and rendered pixels. The invincible direct start reaches cursor 48 at frame 1,200.

| Artifact | SHA-256 |
| --- | --- |
| `dist/rastan-direct/rastan_direct_video_test_build_0591.bin` | `4ad0033d4bcf7c80dce27e253d7f02012cd279db4d672ea9f598b69a2eaaef03` |
| `dist/rastan-direct/rastan_direct_video_test_build_0591_S3-1.bin` | `0717933aa0f3da37424d5987a7b30416ec6c675abb360c3ebcaa200bebff8c27` |
| `dist/rastan-direct/rastan_direct_video_test_build_0591_invincible_S3-1.bin` | `65b07b76b200ad403a879570348b9480df98b725a7a67427dfe44c114d049ce7` |

Canonical, gameplay entry, six R1 epoch cases, 1,798-frame NTSC MAME smoke and standard family verification passed. The original collision, camera, actor and palette timing remains in place. The historical Round 1 and Round 2 compiler products are unchanged in their scope. Tighe's gameplay acceptance is pending. [Build log](../../states/traces/build0293_graphics/build0591.log) · [Family hashes](../../states/traces/build0293_graphics/build0591_sha256.txt).

Changed `tools/translation/compile_pc080sn_genesis.py`, `tools/translation/verify_plane_a_scene_fill_maps.py`, `apps/rastan-direct/src/fg_tile_cache.s`, this report and ledger/log documentation. Existing MAME tooling was reused, with a local residency analysis script that reads the saved source and runtime products. No additional tilemap, hardware mirror, relocated source change, palette edit, audio edit, commit or push. OPEN-006 and OPEN-017 remain open. KF-100 records the checkpoint fill finding.

Use the invincible R3-S1 file to inspect the masonry-to-exterior handoff. Use the ordinary file to lose a life around the waterfall and exterior checkpoints and check the cavern and sunset background immediately after READY. Keep the first bad natural transition separate from any post-death frame.

**NEXT ACTION.** Use the independent B frontier to qualify a bounded mixed-descriptor package across live records 53–54 and the seed-52 restore, preserving exact visible patterns before selecting the next context. Capture the rope's existing actor and queue/SAT admission at the first reported absent pose. Complete the remaining approved geography and sprite bindings once their native ownership is qualified.
