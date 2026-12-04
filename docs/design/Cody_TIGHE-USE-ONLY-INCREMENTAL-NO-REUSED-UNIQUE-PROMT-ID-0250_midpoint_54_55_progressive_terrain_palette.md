# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0250

## Result

The resolved 0249 palette and indexed graphics extend through midpoint 55 as-is. The new interval contains the same 150 ordinary masonry uses and 16 flame uses as midpoint 53–54, including the same bank and physical-pattern variants. Midpoint 54 requires **zero CRAM writes, zero assignment changes and zero new physical encodings**. All 1,471 stable source hashes and 64 cave/exterior separations carry forward.

Phase 0 baseline is branch `rastan-direct-proposal`, HEAD `a44709b7`, build counter 585. KF-068 and KF-079 cover the native rendering boundary and shared scroll provenance. DEF-004 describes offline indexed conversion. The 0243 arcade scroll-lock evidence and 0249 stable palette candidate govern this extension. OPEN-006 gains offline palette evidence and stays open. The canonical palette decision registry has no change.

## Visibility and ownership

This audit covers center X [4352, 4864) in the unwrapped seed-46 convention. It resumes at the first A frontier after 0249. At each frontier it applies the prior 0243 retreat and latch envelope and scans all 512 pixel rows. For opacity it checks every physical pixel of the ring, so the Layer B result is independent of scroll drift and frontier ordering.

| Seed | Inclusive A publication range | A X range on forward reference | Layer B aperture banks on forward reference |
| --- | --- | --- | --- |
| 46 | 503–566 | 4176–4687 | `$09` |
| 50 | 247–310 | 2128–2639 | `$09` |
| 52 | 119–182 | 1104–1615 | `$09` |

The 192 full rings are opaque. Each end frontier retains flame pixels in the conservative aperture. At A X/Y 4687/248, the seed-46 matched crop still shows 528 flame pixels. A view at the same X and Y 192 has none, so visibility at a single camera height would release the flame slots too early.

| Backing record | Previously exposed columns that are inaccessible at entry | Prior columns that remain eligible during the interval | Newly eligible columns during the interval |
| --- | --- | --- | --- |
| 52 | 60–63 | — | — |
| 53 | 0–54 | 55–63 | — |
| 54 | — | 0–52 | 53–63 |
| 55 | — | — | 0–52 |

The oldest eligible column increases monotonically. By the last checked frontier it is record 54 column 54. Thus record 53 and record 54 columns 0–53 are inaccessible on continuous movement by then. Their repeated artwork variants still appear in the interval and no palette consumer retires. The evidence file keeps per-frontier residency and exposure bounds. Checkpoints for live cursors 54–56 return to seed 52, which restores the earlier configuration and applicable original writer state separately.

Layer B has independent reference scroll and publication evidence for initial half-carries −1, 0 and +1. Its bank-`$09` selector progresses from row 3 to row 4 at B publication 256, 128 and 64 on seeds 46, 50 and 52 respectively, following the original `$055C22/$059DE8` path. Layer A hides all B pixels in this interval. No new CRAM destination or reservation is needed for B here. The earlier 0241/0243 conditional mixed-background requirement stays open.

## Verified palette and pattern data

Initializer CRAM words are in index order from 0 through 15.

| Line | $0–$7 | $8–$F |
| --- | --- | --- |
| L2 | `0000 0666 0664 0000 0060 00A0 0620 0A66` | `0864 0666 0080 0886 0640 08AA 0000 0A88` |
| L3 | `0000 0864 0664 0000 0060 00A0 0A84 0686` | `0864 0666 0080 0886 0640 08AA 006E 00EE` |

L3:14 remains the arcade mode-8 orange-red destination. Active rows 0/1/2 publish `$006E/$008E/$008E` at the original eight-tick cadence with a 24-tick cycle. Disable holds the last word and clock. Initializer restores `$006E` under the original initialization semantics. L3:15 keeps static yellow `$00EE`. The 16 accepted source patterns still yield 15 unique indexed flame patterns, with no additional copies. There is no midpoint-54 palette handoff to reset either the flame writer or Layer B.

The exact opaque-color depth and transparency checks pass for ordinary terrain, including opaque black. The same source bank and pen map to the same displayed masonry word throughout. All 3,619 shade comparisons have zero clear inversions. Mean and maximum absolute log luminance-ratio errors remain 0.155490 and 0.414504. The retained fire-lit masonry is cooler than the arcade in the same places as the 0249 palette. No chroma retuning was performed.

The new fixture passes the independent checker in initialization, all three active rows and all three holds. Rechecks of the 0249 cave and live-49 regression, the waterfall interval, 51–52, qualified 52–53 and 53–54 also pass. This verifies the ordinary-path offline candidate. The previews are source-derived terrain samples with representative modes and audit Y positions.

## Artifacts

- [Requirements and per-frontier ownership](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_54_55/requirements.json)
- [Palette, stable mappings and verification](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_54_55/result.json)
- [First view at midpoint 54](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_54_55/interval_entry.png) · [Active fire](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_54_55/active_fire.png) · [Last view before midpoint 55](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_54_55/row_2_at_interval_end.png)
- [Preview pose and phase metadata](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_54_55/preview_poses.json)

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/graphics_optimizer/extend_r3s1_midpoint_54_55.py
```

## Architecture and issue impact

Arcade camera, checkpoint and palette-writer state remain the authorities at the existing native boundaries. There is no new semantic cut, chip-tail retirement or compatibility bridge. This task adds offline evidence only. No production, Palette Composer, authored profile, audio, numbered ROM or counter changes. No build or push.

## NEXT ACTION

Review the unchanged midpoint 54–55 configuration and the last fire exposure before advancing toward the exterior transition.
