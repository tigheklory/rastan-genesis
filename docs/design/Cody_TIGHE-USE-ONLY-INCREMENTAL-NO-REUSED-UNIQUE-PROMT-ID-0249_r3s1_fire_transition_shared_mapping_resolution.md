# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0249

## Result

The ordinary-path progressive palette now passes from R3-S1 entry through midpoint 54 with one indexed encoding per physical pattern. The twelve masonry aliases keep pen 6 at index 1 across 52–53 and 53–54. The 0248 fire-bearing palette and the approved 0246 flame artwork stay intact. The preceding 0245 masonry renders with the same color words as before the index change.

Phase 0 context is branch `rastan-direct-proposal`, HEAD `a44709b7`, counter 585. This offline task extends the publication and palette ownership evidence covered by KF-068 and KF-079. Deferred DEF-004 describes the offline conversion boundary. Prior reports 0243, 0245, 0246 and 0248 establish the camera, masonry, flame and overlap constraints. OPEN-006 gains offline candidate evidence and remains open.

## Earlier palette relocation

1. Route **16 bank-`$06` physical patterns** that formerly needed L3:3 to L2. A bounded search used the existing L2 words to find one coherent pen mapping for the moved patterns. It changes no Layer B palette word or index. None of these physical hashes consumes a waterfall trajectory or appears among the 64 reserved cave/exterior hashes.
2. Use L3:3 as opaque black. Move the earlier cave shadow (arcade `$1044`, previously rendered as `$0202` at L3:1) to L3:3 across all **75** affected physical hashes. This darkens one shade in those tiles. The checker preserves their per-tile opaque color count and zero remains reserved for transparency at index 0.
3. Set L3:1 to `$0644` throughout the affected early configurations. The twelve shared masonry patterns can now encode pen 6 at index 1, with the same early color as their previous L3:8. The number is already reserved when seed 52 is restored, so the overlap no longer needs a separate palette switch.

Both changed early words are installed in the candidate from entry. Before the fire configuration, the only word substitutions against the early archives are L3:1 `$0202 → $0644` and, where it was not already black, L3:3 `$0660 → $0000`. The 16-pattern remap also changes color approximations because it uses the fixed L2 palette. The moved group uses a single source-pen map. The 75-pattern shadow change adds no clear shade inversions in the checked initializer, active or held states. At 52–53 its mean absolute log luminance-ratio error changes from 0.300409 to 0.336612 on the affected shadow uses. The approved early brick shades are identical. The 0248 fire-side approximation remains cooler than the arcade in parts of the fire-lit masonry.

The alternative that overwrote an occupied L3:1 was rejected in 0248 on 70 preceding uses. The resolved mapping removes those consumers from the slot before the twelve aliases can appear. It covers the earlier conservative overlap at publications 382–419, 126–163 and 0–35 for seeds 46, 50 and 52. No duplicate geographical encodings or runtime pixel reindexing are required.

## Verification and handoff

- The independent checker accepts every entry-through-50 configuration and the live-49 regression, then 50–51, 51–52 and qualified 52–53 in the initializer and all active and held waterfall phases. The fit leaves waterfall ownership at L3:14/15 until its documented release. Static palette words and assignments for independently visible Layer B are identical to the preceding candidates.
- At full Plane A opacity, the terrain palette can replace the earlier words. Re-running the source ring proof confirms 177 fully opaque rings across the three seeds through the end of midpoint 54. The 0241/0243 conditional mixed Layer B exposure before this boundary stays open.
- The complete 53–54 fit accepts 150 ordinary uses and 16 flame uses across the initializer, three active rows and three held alternatives. It has zero clear masonry shade inversions. L3:14 takes the current arcade mode-8 orange-red word and L3:15 holds static yellow. Mode 8 keeps its original activation, eight-tick row cadence, 24-tick cycle and retained state. No geography write overwrites L3:14. The slot ownership and 24 static changes from the resolved preceding configuration are recorded in the result.
- The combined map contains 1,471 physical source hashes, each with one stable encoding. All 64 cave/exterior separations pass, and the approved 16 flame source patterns still deduplicate to 15 encoded patterns. The same offline mappings feed checkpoint restoration and continuous progression.

| Seed | Start fire-side palette at opacity frontier | Conservative first fire | Ordinary first fire | Last frontier checked |
| --- | ---: | ---: | ---: | ---: |
| 46 | 444 | 470 | 471 | 502 |
| 50 | 188 | 214 | 215 | 246 |
| 52 | 60 | 86 | 87 | 118 |

A checkpoint rebuild uses the earlier configuration's graphics and palette with the original applicable writer state. The continuous transition stages its words before first exposure. Original arcade Layer B progression may continue while Plane A hides its output.

## Pit-flame composite

The matched full-scene preview uses seed 52 at A X/Y 981/232 and frontier 103. The pit locations derive from record 54 collision markers `$67/$68` at columns 22 and 34 and rows 47 and 59. The arcade route at `$04B028–$04B04A` installs mode-2 actor `$0224` for these markers. `$0415D8–$041602` derives the actor position from the matched marker. The preview uses decoded selector `$08`, its four component coordinates and flips, and the sprite-over-terrain priority in the Rastan driver. It applies the static `$006E/$00EE` sprite ramp while terrain shows active row 1 with `$008E/$00EE`. [Original MAME Rastan driver](https://raw.githubusercontent.com/mamedev/mame/master/src/mame/taito/rastan.cpp) · [PC090OJ draw order and flips](https://raw.githubusercontent.com/mamedev/mame/master/src/mame/taito/pc090oj.cpp)

**Placement is illustrative.** The collision witnesses support the two pit locations and a conditional activation route. They do not supply a matched live SAT snapshot at this camera pose. The preview aligns the sprite origins to the decoded pit lips, 16 pixels left of the projected object X. The JSON records both coordinates and the selected component data. Actual simultaneous publication, facing, phase and screen positions were not runtime-verified.

## Artifacts

- [Matched pit-flame composite](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_53_54_fire_transition/fire_with_pit_flame_sprites.png) · [Same pose, terrain only](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_53_54_fire_transition/terrain_fire_row_1.png) · [Composite evidence](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_53_54_fire_transition/composite_evidence.json)
- [Matched cave shadow and visible Layer B](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_53_54_fire_transition/cave_shadow_and_background.png)
- The 0248 fire-bearing palette is unchanged, so its [before-fire](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_53_54_fire/prefire.png), [first-exposure](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_53_54_fire/first_fire.png) and [active-state](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_53_54_fire/fire_active_1.png) comparisons still apply.
- [Palette configurations, stable mappings, handoff and verification results](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_53_54_fire_transition/result.json)

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/graphics_optimizer/resolve_r3s1_fire_transition.py
```

No new native semantic cut, chip-tail retirement or compatibility bridge. Offline evidence only. No runtime, Palette Composer, authored profile or audio changes, ROM build, counter change or push.

## NEXT ACTION

Review the resolved progressive transition, the darker cave shadow and the illustrative flame-sprite composite before advancing to midpoint 54–55.
