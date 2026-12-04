# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0245

## Phase 0

Branch `rastan-direct-proposal`, HEAD `a44709b7`, counter 585, 146 existing worktree entries. Offline palette infrastructure. KF-068 and KF-079 govern the native publication boundary and shared scroll authority. Deferred DEF-004 describes offline palette conversion. This pass consumes the 0240, 0241 and 0244 candidates and the previously decoded original arcade terrain evidence. OPEN-006 gains offline evidence. The palette-decision registry is unaffected.

## Finding

The 0244 optimizer reassigned palette pens separately for individual patterns. That changed the colors of neighboring bricks even when both referenced the same arcade pen, and a subsequent free-slot search gave a slope midtone a false saturated-blue value. Pixel-level comparisons use the same source maps, palette initializer and A/B camera poses as the 0244 preview.

| 0244 source use | Original color | Old mapping and visible result | Corrected pre-fire mapping |
| --- | --- | --- | --- |
| Bank `$01` `$16E8` pen 8 | `$424E`, RGB 115/148/132 | L3:11 `$0880`, RGB 0/146/146. Cyan brick fill spans 636 pixels at A X 3760. | L3:11 `$0886`, RGB 109/146/146 |
| Bank `$01` `$16EB` pen 8 | The same `$424E` | L3:13 `$0886`, RGB 109/146/146. The same pen differs across 280 pixels at that pose. | L3:11 `$0886`, same word as `$16E8` |
| Banks `$01/$04`, `$1700/$1704/$1705/$1708/$170A/$170D`, pen 5 | `$3988/$398A`, muted slope midtones | L3:7 `$0E40`, RGB 0/73/255. The 12 uses put 106 false-blue pixels in the X 3920 view. | Index 9 on both lines. Bank 1 uses L3 `$0664`, bank 4 uses L2 `$0666`. |
| Banks `$01/$04`, `$1709`, pen 8 | `$424E/$4A0C`, muted stone shades | L2:11 `$040E` adds a saturated red pixel in each bank's slope variant at X 3920. | Index 11 on both lines, word `$0886` in both variants. |

The evidence JSON lists actual visible use names, source pens, old and corrected assignments, pixel counts and screen bounds at both camera poses.

### Why index changes alone are insufficient

The old pre-fire words were checked for same-index equality across L2 and L3. None of the 15 opaque indices have the same word on both lines. The two bank variants of `$1700` share some exact source colors and require the same indexed pattern. Putting them on different lines with the old words would render a shared pen differently at any index. Putting them on the same line would force identical shading, yet source pen 7 is 5.73 L* units brighter than pen 11 in bank `$01` and 3.24 units darker in bank `$04`. This pair alone rules out an index-only fix that preserves both shared colors and their shade relationships.

## Corrected mapping

One 11-pen mapping applies across the 64 physical masonry patterns. Opaque black stays on index 3, and pen zero stays transparent when present. Every bank-`$01` variant selects L3 throughout the qualified route. Bank `$04` selects L2 after the opaque-ring transition. Shared source colors for pens 1, 2, 10 and 12 are identical across the two pre-fire lines. No per-tile shade substitutions or dithering are introduced.

| Source pen | Stable index | Bank 1, cave overlap | Bank 1, pre-fire | Bank 4, pre-fire |
| --- | ---: | --- | --- | --- |
| 1 | 13 | `0886` | `08AA` | `08AA` |
| 2 | 3 | `0000` | `0000` | `0000` |
| 3 | 12 | `0220` | `0640` | `0446` |
| 4 | 2 | `0422` | `0644` | `0664` |
| 5 | 9 | `0440` | `0664` | `0666` |
| 6 | 8 | `0644` | `0666` | `0864` |
| 7 | 7 | `0862` | `0686` | `0A66` |
| 8 | 11 | `0880` | `0886` | `0886` |
| 10 | 4 | `0042` | `0060` | `0060` |
| 11 | 10 | `0662` | `0080` | `0084` |
| 12 | 5 | `0286` | `00A0` | `00A0` |

At the entrance the only CRAM changes relative to 0241 are L3:4 `$0040 → $0042` and L3:5 `$0082 → $0286`. Both are within the previously qualified three-slot transition. The selected entrance frontier remains 311, inside the source-proven 292–369 window. Checkpoint seeds 50 and 52 continue using the separately verified earlier transition rules. Layer B bank-10 indices, non-masonry colors and the waterfall lease stay intact. The bank-1 entrance mapping is now coherent, with no clear shade inversions. Its mean log luminance-ratio error increases modestly from 0.307 to 0.319 in 51–52 and from 0.330 to 0.342 in 52–53. Its muted stone and green approximations remain more constrained while cave and waterfall colors share CRAM.

At full A-ring opacity, stage the pre-fire words with A publication 444 for seed 46, 188 for seed 50, or 60 for seed 52. The ring contains only bank-1 pixels at that commit, and stays opaque through the pre-fire bound. It has already released the waterfall destinations. The candidate intentionally improves the visible bank-1 colors at that geographical transition while keeping the exact same encodings. It changes 21 words from the corrected cave-overlap configuration and 23 words compared with the archived 0244 pre-fire lines. Unused slots use the earlier words. The independent B sky state continues while its output is hidden.

## Verification

| Pre-fire comparison across all 2,012 co-occurring opaque pen pairs | 0244 | 0245 |
| --- | ---: | ---: |
| Clear shade inversions, source L* gap ≥3 | 71 | 0 |
| Mean absolute log luminance-ratio error | 0.370745 | 0.123602 |
| Maximum absolute log luminance-ratio error | 1.841502 | 0.338565 |
| Mean ΔE00, per evaluated opaque pen | 12.639414 | 5.876331 |

The luminance metric compares `log((Y1+0.025)/(Y2+0.025))` in each tile. The bounded ranked fit keeps shade order and gives pair contrast priority. Chroma comes from a near-source set, with a spread bound that excludes false highly saturated highlights. Residual quantization and contrast differences are visible in the matched crops.

- Independent checks accepted all 80 pre-fire uses and revalidated the corrected 1,454-use 51–52 and 1,323-use qualified 52–53 fixtures in the initializer, active phases and holds. Archived 0234 cave, waterfall and subsequent fixtures also passed.
- One stable byte encoding per physical source hash. The cumulative inventory is 1,451 source hashes and 1,450 distinct encoded patterns. No extra encodings per source and all 64 cave/exterior separation checks pass. The report data identifies 66 further aliases that must reuse the same index map when their contexts are allocated.
- The original arcade, 0244 and corrected panels use A X 3760 and 3920 at Y 192. Enlarged brick and slope crops were inspected. Offline checks leave Tighe's visual acceptance pending.
- The 0244 flame inventory and first-exposure boundary stay archived. The first ordinary fire crop remains A X 3921, with the conservative stop at A publication 470. The conditional earlier mixed-B exposure remains open.

## Artifacts

- [Corrected CRAM lines, stable mappings, pixel diagnoses and checker results](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_53_54_masonry_correction.json)
- [Matched full scenes](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_53_54_masonry_correction_preview.png) and [enlarged brick and slope crops](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_53_54_masonry_correction_details.png)
- [Reproduction script](../../tools/graphics_optimizer/correct_r3s1_masonry.py)

```sh
python3 tools/graphics_optimizer/correct_r3s1_masonry.py
```

## Architecture and issue impact

This uses the existing arcade-owned terrain frontier and full-opacity boundary before native palette staging and VBlank. No chip-tail change, transitional compatibility or new runtime owner. KNOWN_FINDINGS Option A. OPEN-006 remains open pending visual review and later palette work. No production, editor, authored profile, audio, ROM or counter changes. No build or push.

## NEXT ACTION

Tighe reviews the corrected masonry previews before the separate two-color fire optimization assignment.
