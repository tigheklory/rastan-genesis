# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0269

## Phase 0

Branch `rastan-direct-proposal`, HEAD `7240851f`, Build 0585 and counter 585. Pending 0264–0268 files and their log entries were present at entry. The two confirmed HIGH KF-068 findings apply as native-boundary and arcade VBlank constraints. The confirmed HIGH KF-079 shared live-scroll finding applies to the reused terrain context. DEF-004 is deferred architecture context for precomputed palette words. Flame phase and ownership evidence comes from the saved 0246 and 0268 work. OPEN-006 is context only. No closed issue touched. Classification is INFRASTRUCTURE for offline comparisons. No confirmed or strong contradiction.

## Working checkpoint

Compare the approved source artwork and warm words with highlights $00EE, $04EE, $06EE, $08EE and $0AEE. The 0268 generator remains the shared source for indexed-pixel checks and contextual placement.
## Visual recommendation

**Review Option D `$08EE` first for the terrain.** It gives the returning fire a noticeably paler core while the orange streaks stay readable. Option C `$06EE` is the more restrained alternative and comes closer to the original arcade's average terrain luminance in two phases. For sprites, compare C and D on the small compositor-2 frames. I would start with C because the existing sprite ramp already averages brighter than the original arcade art. Option E makes the broad two-color fills palest. No option has been adopted.

| Candidate | Genesis highlight | RGB | Highlight luminance Y | Warm / highlight ΔE00 with `$006E` | Warm / highlight ΔE00 with `$008E` |
|---|---|---|---:|---:|---:|
| Baseline | `$00EE` | 255 / 255 / 0 | 0.928 | 48.25 | 36.17 |
| Previous B | `$04EE` | 255 / 255 / 73 | 0.933 | 47.45 | 35.67 |
| C | `$06EE` | 255 / 255 / 109 | 0.939 | 46.46 | 35.11 |
| D | `$08EE` | 255 / 255 / 146 | 0.949 | 44.95 | 34.39 |
| E | `$0AEE` | 255 / 255 / 182 | 0.962 | 43.01 | 33.71 |

The blue steps leave red and green at maximum. Warm/highlight color separation declines gradually while luminance contrast increases. The regularized highlight-to-warm luminance ratio ranges from 2.746 to 2.843 with warm `$006E`, and 2.150 to 2.226 with warm `$008E`. Option D gives 2.805 and 2.197, respectively. The ratios reuse the 0268 checker offset of 0.025. [Labeled palette swatches](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/white_hot_flame_trials/highlight_swatches.png) · [Per-option contrast](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/white_hot_flame_trials/result.json)

## Original arcade luminance comparison

Mean Y is linearized sRGB luminance, averaged over matching opaque pixels. Terrain uses the assembled 5,120-pixel column from record 54. The sprite aggregate pools 17,248 opaque pixels across all 16 corresponding selectors. These measurements compare palette-derived RGB in the mockups. They do not model the original monitor signal or the local visual difference between many arcade shades and two Genesis shades.

| Artwork or arcade valuation | Original | Baseline | B | C | D | E |
|---|---:|---:|---:|---:|---:|---:|
| Terrain initializer / active 0 / held 0 | 0.8131 | 0.8047 | 0.8086 | 0.8135 | 0.8213 | 0.8317 |
| Terrain active / held 1 | 0.8306 | 0.8243 | 0.8281 | 0.8331 | 0.8408 | 0.8512 |
| Terrain active / held 2 | 0.8194 | 0.8243 | 0.8281 | 0.8331 | 0.8408 | 0.8512 |
| PC090OJ flame sprites, pooled | 0.6507 | 0.6805 | 0.6834 | 0.6871 | 0.6928 | 0.7005 |

The original arcade changes the color distribution between terrain rows 1 and 2. The approved Genesis reduction uses the same warm word and pixel groups for both, so a single static highlight cannot match both averages exactly. The exact per-frame sprite measurements and per-phase differences are saved in the result. [Luminance and indexed validation data](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/white_hot_flame_trials/result.json)

## Matched comparisons and checks

| View | Native | Enlarged |
|---|---|---|
| Terrain flame column, three original palette valuations | [1×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/white_hot_flame_trials/terrain_1x.png) | [2×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/white_hot_flame_trials/terrain_2x.png) |
| All 16 pit-flame selector composites | [1×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/white_hot_flame_trials/sprites_1x.png) | [2×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/white_hot_flame_trials/sprites_2x.png) |
| Returning terrain fire with 0266 ground and 0267 sky | [1×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/white_hot_flame_trials/exterior_context_1x.png) | |
| Terrain and sprites together at the saved pit pose | [1×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/white_hot_flame_trials/pit_composite_1x.png) | |

The returning-fire comparison uses mode-8 active row 1 and camera X/Y 5262/248. Its trial mask covers the same 17,055 highlight pixels as 0268. The combined pit view uses the original-color compositor-2 selector `$08` and 0249's marker-anchored **illustrative placement** in every column. The decoded component art and coordinates are source-backed. The on-screen placement and simultaneous publication are illustrative. [0249 placement evidence](Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0249_r3s1_fire_transition_shared_mapping_resolution.md)

The reused checker verifies the approved terrain and sprite indexed bytes, the original and reduced transparency masks, and that each of the five ramps changes only the highlight pixels. Warm values `$006E/$008E`, terrain mode-8 timing and held states, and sprite warm `$006E` remain intact. Every audited L3:15 consumer is flame terrain within the checked fire configurations. L3:14 retains the original mode-8 ownership at arcade PCs `$059962/$059AD4`. The sprite comparison uses local index 2. Final sprite CRAM ownership remains deferred. There are **zero additional physical encodings or graphics bytes** and no changed non-flame pixels between the Genesis columns. [Approved flame and timing evidence](Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0246_r3s1_two_color_flame_optimization.md)

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/graphics_optimizer/mockup_r3s1_white_hot_flames.py
```

## Architecture and issue impact

Offline mockups only. No runtime semantic cut, chip-tail replacement, or compatibility component. No prior palette adoption, production, editor, authored profile, or audio changes. No ROM build, counter change, or push. OPEN-006 remains open for context. No issue opened or closed. KNOWN_FINDINGS Option A applies because the mockups reuse established indexed assets and known palette ownership.

## NEXT ACTION

Obtain Tighe's visual selection for terrain and sprites before adopting either highlight. Start with D against C in the returning-fire scene, then compare the small sprites with the matching arcade selectors.

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0269
