# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0254

## Result

The 0253 handoff at publication 592 recolors retained, visible Layer B artwork. The replacement stages thirteen sunset colors before first exposure and changes only the two still-hidden sky entries at 592. The earlier allocation remains continuous through publication 597. The complete exterior palette through 630 remains unresolved. The saved partial includes the eleven previously mapped exterior uses and records the two-line trials for the other 49.

Phase 0 used branch `rastan-direct-proposal`, HEAD `a44709b7` and counter 585. KF-079 supplies the shared scroll-source prior. KF-068 supplies the native rendering boundary and DEF-004 supplies offline conversion context. OPEN-006 stays open. No palette decision changes. This refines candidate data and adds no new Known Findings entry.

## The 592 handoff

At natural seed 46, A X/Y 4887/96 and 4888/96 straddle publications 591 and 592. The B camera moves from X 2443 to 2444. B publication stays 296 and arcade bank-`$09` stays on row 4. Matching the same physical B columns and source Y pixels, and keeping only pixels unoccluded by A in both poses, gives **4,680 retained pixels whose 0253 CRAM word would change**. The two corresponding checkpoint witnesses use a different resident B slice. Their retained pixels happen to use unchanged words. The natural witness alone disproves the 0253 handoff.

The replacement uses the established aperture bounds with all 512 possible source Y pixels, the permitted retreat allowance, and an independent horizontal sweep over the audited bank-`$09` source columns. Arcade `$055B28/$055B32` copy the A vertical scroll into B. The [0252 census](Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0252_first_sunset_masonry_overlap_resolution.md) established that B pens 10 and 11 are absent from that entire early aperture, including the full tile pen sets, through publication 597. The replacement keeps every other B pen's CRAM word across 592 in each of rows 3, 4 and 5. No retained static pixel changes word in any of the three matched witnesses.

| A event | Seed 46 | Seed 50 | Seed 52 | CRAM action |
| --- | ---: | ---: | ---: | --- |
| Last fully opaque aperture | 585 | 329 | 201 | Stage the applicable B words at L2 indexes 4–8, 11 and 13–15. Every such word is released by the retained A inventory. |
| First possible B exposure | 586 | 330 | 202 | Thirteen B pens are ready. Retained masonry still owns L2:9 and L2:10. |
| Old L2 masonry exits the conservative aperture | 592 | 336 | 208 | Change only L2:9 and L2:10. Their new B pen 10/11 consumers are still hidden. |
| Last covered frontier | 597 | 341 | 213 | Hold the same configuration and follow the original row selection. |
| Exterior first eligible | 598 | 342 | 214 | Forty-nine rock uses remain unallocated. |
| Returning fire first eligible | 614 | 358 | 230 | Preserve the L3:14/15 fire allocation. |
| Last inventory frontier | 630 | 374 | 246 | Full terrain verification remains open. |

The geography change at 592 has no L3 writes. The machine-readable transition report lists the outgoing L2:9/10 tile consumers and the changed words by row. Checkpoint restoration initializes its own applicable source row and graphics. The original arcade `$055C22/$059DE8` path owns progression and holds the last row on an unarmed tick. Fire retains the approved indexed graphics, static yellow and mode-8 initializer, timing and held state.

## Remaining rock allocation

The safe allocation still carries the six L2 masonry indexes during the first sunset overlap. This constrains B shading before first exposure. The selected candidate warms the adjustable shades there. Some shared shadows remain visibly cooler than the 0253 exterior palette. Both remain available for review as separate archived artifacts.

- **`$00BD/$00CD`**. With the preserved encodings, index 13 supplies source pen 9 in `$00BD` and source pen 13 in `$00CD`. Index 10 supplies pen 9 in `$00CD`, where 9 and 13 coexist and must remain distinct. This prevents the direct one-line assignment. The same issue affects both shared rock groups.
- **`$0435/$0436/$0437`**. Their original index-14 conflict was shifted to index 11 by the earlier cave permutation. L2:11 now changes with the sky, while L3:11 is occupied by retained masonry. The static destination needs coordinated reuse or reindexing across the earlier cave aliases.
- At 5104/96 all 15 B pens have visible consumers. L2 has fifteen occupied opaque destinations and L3 has only one free opaque destination during fire, L3:6. Both lines were tested with the fixed 49 rock encodings. The output records per-use depth, rendered pen words and shading for each. This limits the tested allocation. It does not establish infeasibility of a revised joint mapping.

The existing 1,946 indexed mappings and all 64 required separations are preserved. The new fixtures rerun three early sunset rows and seven fire valuations per row, then repeat the checks with all 15 B pens and the eleven allocated exterior patterns. The prior cave layouts and their checked outputs are reused unchanged. There are zero clear shade inversions in the checked sunset and rock subset. The subset retains per-tile depth, but its mean absolute log-luminance-ratio error is 0.368. It needs visual review alongside the cooler retained background shadows.

## Artifacts

- [Transition proof and source-aligned pixel witnesses](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/exterior_rock_continuity/transition_verification.json)
- [Full first and later CRAM configurations, mappings and failed fixed-encoding trials](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/exterior_rock_continuity/result.json)
- [Publication 591](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/exterior_rock_continuity/continuity_before.png) and [publication 592](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/exterior_rock_continuity/continuity_after.png)
- [Returning flames at 5104/248](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/exterior_rock_continuity/returning_flame_partial.png) and [all sunset pens at 5104/96](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/exterior_rock_continuity/all_sunset_pens_partial.png). Hatching marks unresolved rock pixels.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/graphics_optimizer/resolve_r3s1_exterior_continuity.py
```

Architecture compliance confirmed for offline scope. Palette ownership stays with the original arcade semantics and the candidate uses precomputed native words. No production code, editor, profile, audio, ROM or counter changes. No build or push. The earlier conditional mixed-background reversal remains deferred.

## NEXT ACTION

Jointly revise the two common cave/exterior rock mappings and the static pen-14 group against the retained masonry and sky constraints. Recheck the publication 592 no-recolor condition before extending the continuous claim from 597 to 630.
