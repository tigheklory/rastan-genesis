# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0246

## Phase 0

Branch `rastan-direct-proposal`, HEAD `a44709b7`, counter 585, 148 prior worktree entries. Offline artwork infrastructure. Tighe visually approved the 0245 masonry candidate. KF-068 and KF-079 govern native terrain publication and shared scroll authority. Deferred DEF-004 describes offline palette conversion. The task consumes the 0244 flame boundary, the 0245 working baseline, the saved mode-8 supplement and the source-decoded PC090OJ hazard corpus. OPEN-006 gains offline evidence. The canonical palette-decision registry is unaffected.

## Two-color candidate

Terrain and sprites share orange-red `$006E` (RGB 255/109/0) and yellow `$00EE` (255/255/0) in the initializer. Indexed art uses 0 for transparency, 1 for the warm group and 2 for yellow. These are local artwork indices. Both candidates are direct remaps without dithering. Terrain mode 8 can warm the red/orange word while the sprite uses the common base ramp.

| Artwork | Warm group, index 1 | Yellow group, index 2 | Original → reduced opaque colors |
| --- | --- | --- | --- |
| PC080SN bank `$16` | 1–4, 12–14 | 5–11, 15 | Initializer 13 across the set, 5–10 per tile → 2 across the set. Fourteen tiles use both colors. `$0941/$0942` are solid yellow. |
| PC090OJ bank `$30` | 3–4 | 5–7 | All 16 flame composites use five source colors → two each. Both color groups remain visible. |

For the terrain initializer, pale gold, yellow and white collapse to yellow. Amber stays with orange, exposing darker streaks in the assembled column. The initial trial grouped amber with yellow and left only 70 warm pixels across the 1,024 terrain source pixels. The selected mapping keeps 208 warm pixels and better retains the visible streaks. The sprite mapping is the same for either amber treatment. In the full `$7D` composite, the decoded 1,333 opaque pixels are split into 483 warm and 850 yellow. The original and remapped transparency masks are byte-identical, including at each component.

## Source identity and output

- Read the Palette Composer pattern ordering from the existing R3-S1 corpus. `A-0462–A-0477` resolve in order to `$093A–$0949`, bank `$16`. Each 32-byte indexed-ROM hash matches both the editor corpus and the independent tile constraint audit. They have 656 source placements, 144 in record 54, 64 in 55 and 448 in 56. The JSON includes every placement and source hash. The first assembled example uses the real 4×20 tile block in record 54, columns 20–23 and rows 44–63.
- The PC090OJ corpus supplies actor base `$0224`, compositor-0 selectors `$7B–$86` and compositor-2 selectors `$07–$0A`, each verified to use bank `$30` throughout. The four `$70–$73` conditional generic retirement composites use a different palette bank and remain outside the flame set. Sprite previews preserve the saved piece coordinates, compositing order and flips. The indexed component bytes match the ROM, and source palette words for both subsystems were verified at their ROM offsets.
- PC080SN has 16 distinct source hashes and 15 reduced hashes. The two solid-yellow codes become byte-identical. PC090OJ has 16 distinct source component hashes and 16 reduced hashes, shared by the 16 eligible frame alternatives. The generated blobs retain one record per source code for clear offset lookup (512 terrain bytes and 2,048 sprite bytes). No per-phase graphics copies were created, and no production deduplication was performed.

## Mode-8 fidelity and limits

The original `$059962 → $059AD4` path targets terrain bank `$16`. It publishes at active ticks 0, 8 and 16, wrapping after 24 active ticks. The original sparse retains are resolved from the last applicable source words. The saved routes through `$0415A4/$04190C` are conditional. Source stop and initializer behavior remains as audited in 0200. Disabling mode 8 freezes both its clock and last published colors until the source allows it to resume or reinitializes the scene. The candidate enumerates those same writer states. It introduces neither a clock nor a palette allocation. PC090OJ bank `$30` retains its separate static colors while its original selector cycles animate the flame graphics.

| Terrain valuation | Candidate warm / yellow | Source color-role mismatches over the 1,024 indexed terrain pixels |
| --- | --- | ---: |
| Initializer, active row 0, hold after row 0 | `$006E / $00EE` | 0 |
| Active row 1 or hold after row 1 | `$008E / $00EE` | 299 |
| Active row 2 or hold after row 2 | `$008E / $00EE` | 270 |

The mismatch column checks each source phase against the same orange/amber versus yellow/white split used for the initializer. It counts how often a pixel's arcade hue group changes while its reduced index stays fixed. The original pens have **seven distinct warm/yellow trajectories** across the three published rows. Two stable indices can represent at most two trajectories even if the displayed roles swap. Thus the red/yellow regions cannot migrate through the artwork exactly as they do on the arcade. The selected two-color ramp preserves the timing of the color pulse and its held values. Rows 1 and 2 quantize to the same two words here, so they lose their visible distinction. The assembled terrain also has flatter yellow regions and less internal detail. The sprite retains the silhouette and changing shape of each of its 16 composites. The visual comparisons remain pending Tighe's review.

## Artifacts and checks

The review pass corrected overlapping contact-sheet labels at 1×. The indexed mappings and both 4bpp payloads reproduced byte-for-byte.

| Comparison | Actual arcade pixels | Nearest-neighbor enlargement |
| --- | --- | --- |
| All 16 Layer A patterns in every distinct source valuation | [1×](../../analysis/graphics_optimizer/r3s1_two_color_flame_optimization/terrain_patterns_1x.png) | [4×](../../analysis/graphics_optimizer/r3s1_two_color_flame_optimization/terrain_patterns_4x.png) |
| Assembled record-54 flame column, with active and held states | [1×](../../analysis/graphics_optimizer/r3s1_two_color_flame_optimization/terrain_assembled_1x.png) | [4×](../../analysis/graphics_optimizer/r3s1_two_color_flame_optimization/terrain_assembled_4x.png) |
| All 16 assembled pit-flame sprite alternatives | [1×](../../analysis/graphics_optimizer/r3s1_two_color_flame_optimization/sprite_alternatives_1x.png) | [4×](../../analysis/graphics_optimizer/r3s1_two_color_flame_optimization/sprite_alternatives_4x.png) |

- [Indexed mappings, source values, timing, and verification](../../analysis/graphics_optimizer/r3s1_two_color_flame_optimization/flame_candidate.json)
- [Terrain 4bpp payload](../../analysis/graphics_optimizer/r3s1_two_color_flame_optimization/terrain_two_color_4bpp.bin) and [sprite 4bpp payload](../../analysis/graphics_optimizer/r3s1_two_color_flame_optimization/sprite_two_color_4bpp.bin)
- [Reproduction script](../../tools/graphics_optimizer/optimize_r3s1_flames.py)

```sh
python3 tools/graphics_optimizer/optimize_r3s1_flames.py
```

Source hashes, candidate offsets, two-color depth and transparency were checked offline. The matched sprite composites and assembled terrain were inspected. The 0244 first-exposure evidence at A X 3921 and conservative frontier 470 remains available. The authorized terrain hashes do not intersect the approved 0245 indexed pattern table. Ordinary artwork and all 64 cave/exterior separation checks stay outside the remap.

## Architecture and issue impact

This data supports the arcade-owned terrain and actor display decisions and the arcade's palette writer before the existing native staging boundary. It retires no chip tail and introduces no runtime owner or transitional compatibility. KNOWN_FINDINGS Option A. OPEN-006 gains offline artwork evidence and stays open. No final CRAM allocation, full terrain palette packing, production changes, build or push.

## NEXT ACTION

Tighe visually reviews the 1× and enlarged two-color artwork, especially the assembled terrain pulse, before integrating the flame requirements into the progressive terrain palette.
