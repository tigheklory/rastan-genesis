# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0261

## Constrained L0 terrain color trials

These sheets compare original arcade terrain, the 0258 offline Genesis candidate, and the requested Test 2.0 L0 subsets at the same camera poses. Neutral plus green retains some of the masonry's green shading. Adding brown warms the dark mortar. Neutral cave terrain turns gray, and brown makes the same stone noticeably warmer. On the exterior, the muted ramp renders large black shadow areas, while the wider ramp retains more of the warm ground. Visual approval remains with Tighe.

## Comparison sheets

Each panel contains the full 320×240 terrain viewport. The 2× sheets use nearest-neighbor scaling. All trial color counts refer to remapped terrain pixels in the frame. Background, flames and other terrain can contain additional colors.

| Artwork | Camera X, Y | Native | Enlarged |
|---|---|---|---|
| Green masonry, live cursor 54 | 4080, 192 | [1×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/constrained_l0_terrain_trials/masonry_1x.png) | [2×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/constrained_l0_terrain_trials/masonry_2x.png) |
| Cave ground and stone, live cursor 47 | 168, 96 | [1×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/constrained_l0_terrain_trials/cave_ground_1x.png) | [2×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/constrained_l0_terrain_trials/cave_ground_2x.png) |
| Static waterfall platforms, live cursor 52 | 3160, 192 | [1×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/constrained_l0_terrain_trials/waterfall_platform_1x.png) | [2×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/constrained_l0_terrain_trials/waterfall_platform_2x.png) |
| Exterior ground, live cursor 56 | 5104, 248 | [1×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/constrained_l0_terrain_trials/exterior_ground_1x.png) | [2×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/constrained_l0_terrain_trials/exterior_ground_2x.png) |

## Actual color use

| Artwork | Trial | Allowed L0 indices | Used in viewport | Used across audited group |
|---|---|---|---|---|
| Green masonry | Neutrals | 1–4 | 3 (1–3) | 3 |
| Green masonry | Neutrals + greens | 1–4, 13–15 | 5 (1–3, 13, 15) | 5 |
| Green masonry | Neutrals + greens + brown | 1–4, 10, 13–15 | 6 (1–3, 10, 14, 15) | 6 |
| Green masonry | Warm stone | 1–4, 8–10 | 4 (1–3, 10) | 4 |
| Cave ground | Neutrals | 1–4 | 3 (1–3) | 3 |
| Cave ground | Neutrals + brown | 1–4, 10 | 4 (2–4, 10) | 5 |
| Static waterfall platforms | Neutrals | 1–4 | 3 (1–3) | 3 |
| Static waterfall platforms | Neutrals + brown | 1–4, 10 | 4 (1–3, 10) | 4 |
| Exterior ground | Muted warm | 1–4, 8–10 | 4 (1, 3, 8, 10) | 4 |
| Exterior ground | Wider warm | 1–6, 8–11 | 5 (1, 5, 8, 10, 11) | 5 |
| Exterior ground | 0260 unrestricted reference | 1–15 | 9 (1, 5–8, 10–11, 13–14) | 9 |

The generator recalculates effective L0 from the saved Test 2.0 profile, checks it against the R1-S1 export and matches it to the 0260 words. It fits one lookup per original arcade color within each artwork group. The fit preserves luminance order with ties, scores relative luminance contrast and color distance, and permits merging opaque shades. Opaque black uses L0:1. The composited previews retain the original transparent mask. The experiment uses direct remapping and no dithering. The waterfall and flame regions retain their respective 0258 colors in each trial. The unrestricted exterior panel matches the saved 0260 pixels exactly. [0260 authority and ownership](Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0260_r3s1_persistent_L0_terrain_sharing.md) · [Mapped words and per-use index maps](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/constrained_l0_terrain_trials/result.json)

## Hypothetical L2/L3 recovery

**Verified recovery is zero.** Current R3-S1 has no authored L0 owner. The estimates below assume every targeted static use can move to L0 while all other consumers retain their current assignments. An entry counts only if no applicable consumer or writer remains in that configuration. Subsets within one artwork group affect the same consumers, so their hypothetical recoveries are identical. Counts are per configuration.

| Group | Physical hashes | Slots the full move could vacate at the pictured configuration | Limits |
|---|---:|---|---|
| Green masonry | 68 | **17** in 53–54. L2:2, 4, 7, 9–11 and L3:1–7, 9–11, 13 | Between 26 and 48 hashes need differing encodings across applicable uses in the individual trials. Exterior sunset configurations show a separate upper bound of four slots. |
| Cave ground and stone | 317 | **9** at entry. L2:2, 8–9, 11, 13 and L3:1, 4, 6–7 | Both trials conflict on 49 hashes. Neutrals collapse required cave/exterior pen separations on 64 hashes and neutrals plus brown on 62. Later cave configurations show up to 11 vacant slots before accounting for these conflicts. |
| Static waterfall platforms | 27 | **0** | No encoding conflicts within the audited model. Remaining users occupy every touched slot. |
| Exterior ground | 60 | **2** in each checked sunset row. L3:8, 12 | Both constrained ramps collapse required cave/exterior pen separations on 48 hashes. All three exterior trials conflict on 49 hashes. |

The JSON gives the exact released and remaining consumer IDs for every trial and scope. The estimates do not imply that slots can switch at an established safe boundary. Integration would still need authored L0 staged before exposure, consistent encodings across aliases and independently validated transition ordering. The full ordinary-path audit remains bounded to midpoint 56.

## Baseline and architecture

Phase 0 classification is **INFRASTRUCTURE**, scoped to offline visualization. HEAD `a44709b7` on `rastan-direct-proposal`, counter 585. KF-079's shared scroll-source rule applies to the reused viewport evidence. DEF-004 informs offline precomputation and staged CRAM delivery. OPEN-006 is context only. No new finding to index or issue status change. No contradiction with the applicable priors. [Known findings](../../KNOWN_FINDINGS.md) · [Open issues](../../OPEN_ISSUES.md) · [Palette decision registry](../../specs/palette_decisions.json)

The study consumes saved evidence of the arcade's terrain choice, scroll and publication state above the hardware boundary. Semantic cut, chip tail removal, native VDP/SAT changes and compatibility migration are inapplicable to these offline previews. The authored palette and production allocation were untouched. No build or push. [Native replacement policy](PC080SN_PC090OJ_NATIVE_REPLACEMENT_POLICY.md)

Reproduce with the existing 0258 and 0260 artifacts and palette export present.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/graphics_optimizer/render_r3s1_l0_subsets.py
```

## NEXT ACTION

Tighe visually evaluates the alternatives and determines whether any warrant integration.

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0261
