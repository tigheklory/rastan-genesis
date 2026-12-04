# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0260

## R3-S1 persistent L0 terrain sharing

Keep the 0258 terrain allocation through midpoint 56. The current R3-S1 scene selector supplies no authored L0 asset. Even with the effective R1-S1 Test 2.0 line installed hypothetically, the study found **zero exact attribute-only moves, zero stable exact reindexes and zero recoverable L2/L3 entries**. The coherent approximate trials worsen color fidelity. Several also conflict with existing shared pattern encodings.

## Baseline and scope

HEAD `a44709b7` on `rastan-direct-proposal`, build counter 585. This investigation uses the 0258 **offline candidate**, through natural publication 630 and checkpoint equivalents 374/246. The 15 saved assignment scopes include a cave regression fixture, overlapping verification inventories and three exterior sunset valuations. A scope-use is one logical tile use within one of those saved configurations. It can recur in multiple scopes. The source corpus also supplies later Layer A aliases for lookahead. Actual new allocation ends at midpoint 56. The unresolved conditional bank-9/bank-10 case remains outside the verified ordinary path. [0258 baseline and source boundaries](Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0258_earlier_masonry_allocation_reconciliation.md)

## Effective saved R1-S1 Line 0

The Test 2.0 R1-S1 gameplay context overlays slot 4 with `$0EEE` over the profile-wide `$0CCC`. All sixteen effective words match the first 32 bytes of the existing R1-S1 outdoor CRAM export. The selected profile SHA-256 is `4339688ebe07bc121d5108d464f57b320a6628f4c36cdd71a95cfe5ea8c964cf`. [Authored Test 2.0 profile](../../analysis/graphics_optimizer/editor_policy/Test_2_0.json) · [Context export](../../tools/graphics_editor/export_subround_palette_manifest.py#L44) · [R1-S1 outdoor CRAM export](../../build/palette_export/cram/PAL-R1-S1-PLANEA-OUTDOOR.bin)

| L0 index | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| CRAM | `$0000` | `$0000` | `$0666` | `$0888` | `$0EEE` | `$0006` | `$0008` | `$000E` |
| L0 index | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
| CRAM | `$044A` | `$08AE` | `$0246` | `$006E` | `$00EE` | `$0040` | `$0060` | `$0080` |

![Test 2.0 effective R1-S1 L0 swatches](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/persistent_l0_terrain_sharing/r1s1_l0_swatch.png)

### Persistence and eligibility

- **With the authored R1-S1 asset active**, indices 1–15 hold the above values during live gameplay. Index 0 remains reserved for transparency and backdrop. Index 1 supplies opaque black.
- Weapon selection and fire-sword expiry affect frame selection and sprite output. The damage and impact path acts on sprite state and emitted pieces. These paths do not write L0. The authored-owner checks in the native hooks for arcade `$059AD4`, `$045DAE` and `$03BA64` protect the installed line. The effect at `$03AB00` writes L1:1, the boss fade uses L1 in its own scene, and the waterfall writer targets L3:14/15. The VBlank commit transfers staged words to CRAM. [Player and weapon selectors](../../apps/rastan-direct/src/pc090oj_hooks.s#L413) · [Damage and impact path](../../apps/rastan-direct/src/pc090oj_hooks.s#L1903) · [Palette writers](../../apps/rastan-direct/src/palette_hooks.s#L259) · [VBlank CRAM commit](../../apps/rastan-direct/src/dma.s#L245)
- **Current R3-S1 has zero guaranteed authored entries.** The generated scene selector sends records 0–15 to asset 1 and records 46–61 to asset 0. The installer clears the active asset, then exits before the authored copy when it reads 0. That leaves the fallback writer branches applicable. The current-round Layer B palette handoff loads L2 and does not establish L0 ownership. Any future authored R3 scene would need correct L0 staging and visibility ordering at initial entry and checkpoint restoration. READY and frontend transitions have their own palette ownership. [Selector](../../build/pc080sn_boundary/palette_scene_select.bin) · [Authored installer](../../apps/rastan-direct/src/vdp_comm.s#L413) · [Current-round palette handoff](../../apps/rastan-direct/src/palette_hooks.s#L180) · [Ownership and asset table](../../apps/rastan-direct/src/palette_hooks.s#L615) · [Scene palette restore](../../apps/rastan-direct/src/scene_load.s#L208)

## Terrain trials

The exact attribute-only test retains the existing tile indices and compares every opaque displayed word against 0258. The exact offline reindex test looks for those same displayed words elsewhere in L0 and requires one mapping for every applicable use of the physical hash. The approximate trials fit one consistent palette mapping per source bank, retain opaque color equivalence and depth within each tile, and keep transparent pixels at index 0. They compare displayed colors and relative luminance against original arcade source pens and then inspect every tested alias. Group and scope counts are non-additive. [Analyzer](../../tools/graphics_optimizer/evaluate_r3s1_l0_sharing.py) · [Tile constraint corpus](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/tile_color_constraints.json)

| Plane/bank | Static physical hashes | Depth-valid with attribute only | Hashes reindexed in coherent trial | Hashes with other in-scope consumers | Mean ΔE00, 0258 → L0 |
|---|---:|---:|---:|---:|---:|
| A/$06 cave ground | 109 | 99 | 109 | 49 | 13.92 → 36.66 |
| A/$0B cave stone | 221 | 214 | 221 | 13 | 10.08 → 32.69 |
| A/$05 static waterfall platforms | 22 | 22 | 22 | 18 | 20.53 → 21.48 |
| A/$1B, $1C, $1D static variants | 20 / 2 / 21 | 20 / 2 / 21 | 20 / 2 / 21 | 20 / 2 / 18 | 20.52 → 21.81 / 17.24 → 19.88 / 20.38 → 21.06 |
| A/$01 green masonry | 68 | 2 | 68 | 48 | 10.55 → 23.51 |
| A/$02 masonry | 16 | 1 | 16 | 16 | 3.54 → 7.48 |
| A/$03, $04 masonry variants | 40 / 26 | 1 / 1 | 40 / 26 | 40 / 26 | 11.99 → 21.94 / 10.95 → 21.81 |
| A/$07 exterior rock | 60 | 60 | 60 | 49 | 15.14 → 16.09 |
| B/$0A cave background | 847 | 847 | 847 | 725 | 6.85 → 29.02 |

Every attribute-only depth match changes at least one displayed color. Exact reindexing fits nine scope-uses of the same black Layer B tile, code `$09A7` in bank `$0A`, by mapping pen 1 to L0:1. Other consumers of the same physical hash require the original encoding, so this move provides no stable mapping. The machine-readable results list those consumers. No move or extra copy is adopted. The A/$06 and A/$0B group trials also collapse required pen pairs in eight and seven shared hashes respectively. Retaining 0258 preserves all 64 cave/exterior separations. [Exact reindex proposals, alias exclusions and group mappings](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/persistent_l0_terrain_sharing/result.json)

Static L0 also cannot follow the original waterfall or two-color flame writer. The analyzer excludes uses with applicable animated pens or native destinations. For the exterior Layer B, all 1,189 bank-$09 uses reference at least one pen that changes among sunset rows 3, 4 and 5. Bank-9 pen 8 being static by itself does not make a whole tile eligible. A name-table entry selects one complete line. [Layer B writer and residency audit](Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0197_r3s1_layer_b_color_audit.md) · [Approved flame trajectory](Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0246_r3s1_two_color_flame_optimization.md)

### L2/L3 capacity

Actual recovery is **0 slots** in all checked scopes. The counter counts a slot as vacant only when every applicable consumer moves and the slot has no animation owner. The rejected whole-group trials illustrate the difference:

- Moving the 22 static bank-$05 waterfall platform hashes would vacate no slot. At 51–52, other users still consume every touched L2/L3 entry.
- Moving all 60 exterior-rock hashes would vacate only L3:8 and L3:12 in the three local sunset valuations. Retained uses tie up L3:2, :4, :6, :7, :9, :11 and :13. The move requires changes to 49 shared hashes with other in-scope consumers, and the exterior rock mean log luminance-ratio error rises from 0.1763 to 0.3315.
- Moving all bank-$02 masonry hashes would vacate L2:2, :4, :7, :9, :10 and :11 in the opaque prefix, but all 16 hashes have other applicable uses. That trial more than doubles mean ΔE00 and has no stable encoding compatible with those retained assignments.

The JSON records hypothetical vacated slots and the remaining consumer IDs separately from verified recovery. Cave, masonry and exterior all benefit from keeping their terrain-specific ramps for this candidate. [Scope-by-scope consumers and comparisons](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/persistent_l0_terrain_sharing/result.json)

## Matched terrain previews

Left is the decoded original arcade scene, center is 0258, and right is the isolated L0 trial. All panels share camera coordinates, publication state and visible geometry. The experiment changes only the selected group in the right-hand panel. Cave ramps lose cool shading, the platform gains dark red, masonry develops red highlights and exterior rocks become strongly red. These are offline terrain comparisons at 2× scale. Fire is shown in a representative initializer arcade palette and its corresponding approved terrain remap. [Cave ground](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/persistent_l0_terrain_sharing/cave_ground_l0_comparison.png) · [Cave background](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/persistent_l0_terrain_sharing/cave_background_l0_comparison.png) · [Waterfall platform](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/persistent_l0_terrain_sharing/waterfall_platform_l0_comparison.png) · [Green masonry](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/persistent_l0_terrain_sharing/masonry_l0_comparison.png) · [Exterior rocks](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/persistent_l0_terrain_sharing/exterior_ground_l0_comparison.png)

The approximate search evaluates coherent single-bank trials against fixed L0 and the existing 0258 mappings. It does not exhaustively reoptimize all palette lines or all terrain subsets. Runtime persistence was reviewed in source and generated scene products. No new runtime trace or ROM was produced.

## Architecture and issue impact

The work uses the native model of a stable offline indexed tile, a palette-line attribute, and existing staged CRAM publication. It introduces no new runtime producer, chip-tail replacement, graphics duplication, CRAM write, or palette decision. `DEF-004` remains applicable. The historical `PAL-PC090OJ-GAMEPLAY-RASTAN-SWORD-001` registry entry describes an older Line 3 decision and remains scoped to that decision. `OPEN-006` stays open, and no issues change status. No editor, profile, production code, audio, build counter, or numbered ROM was changed. No push. [Findings](../../KNOWN_FINDINGS.md#def-004--palette-conversion-precomputed-offline-runtime-direct-cram-dma) · [Palette decision registry](../../specs/palette_decisions.json) · [Open issues](../../OPEN_ISSUES.md#open-006--sprite--high-bank-palette-mapping-deferred)

Reproduce from the repository root with the existing 0258 products and R1-S1 export present.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/graphics_optimizer/evaluate_r3s1_l0_sharing.py
```

## NEXT ACTION

Tighe reviews the matched comparisons and the zero-recovery result before deciding whether L0 terrain sharing warrants any future integration.
