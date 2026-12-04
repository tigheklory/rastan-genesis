# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0262

## Exterior ground on persistent L0

**Keep 0258 as the working allocation.** The preferred unrestricted exterior colors can be reproduced with a separate indexed variant for each of 49 shared hashes. Keeping the cave colors, masonry and waterfall intact rules out attribute-only sharing for those hashes, even with tile flips. The split frees two terrain CRAM entries in the checked exterior allocation. Their later availability is unproven, and the current R3-S1 selector supplies no authored L0 asset. The split is worth keeping as an offline candidate for its preferred exterior appearance, with adoption deferred until later palette demand and runtime ownership are known.

## Fixed inputs and single-encoding result

The trial uses the exact effective Test 2.0 R1-S1 L0 verified in 0260, including L0:4 `$0EEE`. It applies the preferred 0260 mapping to the 60 bank-`$07` logical uses in each of the three checked sunset rows. For source pens 7–15, the L0 indexes are **13, 1, 11, 7, 8, 6, 5, 10, 14**. The cave, masonry and static waterfall platform assignments continue to use the existing 0258 artwork and colors. [0260 palette and mapping authority](Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0260_r3s1_persistent_L0_terrain_sharing.md) · [0258 baseline](Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0258_earlier_masonry_allocation_reconciliation.md)

For each shared hash, the analyzer holds the preferred exterior indexed bytes fixed and tries the available palette lines and all four flip states against each other modeled use. It requires exact opaque colors, the same transparent mask and no use of an active animation destination as a static color. All **49** hashes have at least one incompatible cave consumer with the frozen palettes. For example, bank-`$06/$0B` users of code `$010D` require `$0A88/$0660/$0644/$0422` for source pens 10–13 on L2 in the early cave. The preferred exterior encoding puts those pens at indices **7, 8, 6, 5**. No available line reproduces the original cave pixels at those indices and positions. The trial retains the 0258 encodings for these cave consumers. [Per-hash blockers, source words and packed candidate tiles](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/exterior_l0_integration/result.json)

## Graphics cost

| Cost model | Pattern count | 4bpp pattern bytes |
|---|---:|---:|
| All preferred bank-`$07` payloads | 60 | 1,920 |
| Replaced originals with no remaining consumer in the checked union | 11 | 352 removed |
| Net addition across the checked offline union | **49** | **1,568** |
| Net addition to each checked exterior pattern set with replacement | **0** | **0** |
| Keeping all 60 originals and all 60 trial payloads resident together | 60 extra slots | 1,920 extra VRAM bytes |

Each tile is 32 bytes. Exact byte deduplication and optional H/V flip deduplication produce the same 49-tile increase. The 1,568 bytes are the net uncompressed pattern payload increase in the audited union. Final ROM size depends on the asset container, alignment and lookup data. The zero-VRAM-delta result is for replacing the exterior patterns in the exterior set. It is a comparison of modeled pattern requirements and does not establish the shipping VRAM high-water mark or the residency of a specific asset pack.

The cave banks are already outside the source-derived aperture by publications **444/188/60** for seeds 46/50/52. The first eligible exterior frontier is **598/342/214**. This gives runtime integration room to stage the exterior variants without retaining the old cave variants solely for a death that restores an earlier checkpoint. The checked coverage ends at **630/374/246**. [0258 release proof](Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0258_earlier_masonry_allocation_reconciliation.md) · [0251 frontier inventory](Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0251_midpoint_55_56_progressive_terrain_palette.md)

## CRAM and later inventory

In each checked exterior model, sunset rows 3–5, moving all bank-`$07` uses vacates **L3:8 `$0226`** and **L3:12 `$0624`**. No other checked tile or writer uses them there after the move. Other touched L3 entries remain occupied by retained terrain. The split retains both released words so it adds no L2/L3 geographical write. A later configuration could reuse them after establishing its own owners. Runtime recovery remains **zero**.

The backing inventory for records 57–61 contains all 60 trial bank-`$07` uses again, 140 additional bank-`$07` uses, and 12 bank-`$1A` logical uses of hashes in the trial set. The 12 other-bank aliases require separate consideration. None references one of the 11 payloads removed from the bounded union. Of the later uses outside this trial, **27** reference index 8 or 12 in a known stable map, including 15 bank-`$07` and 12 bank-`$1A` uses. These are possible consumers if assigned L3. They do not establish later coverage, visible overlap, or a permanent pair of free slots. [Per-record lookahead uses and slot consumers](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/exterior_l0_integration/result.json)

## Verification and runtime requirements

- The independent per-tile checker passes all 60 exterior uses at each of three sunset valuations. Pixel checks confirm transparent pen preservation and all 64 original cave/exterior separation constraints. All 14,540 other checked scope-uses retain their encoded bytes. The cave panel matches the 0258 candidate pixel for pixel.
- The split changes only the bank-`$07` assignments at initial publication of the corresponding terrain. It keeps all 0258 palette words and animation configurations for the non-targeted terrain. The original waterfall and flame active/held states and three sunset rows therefore retain the existing 0258 evidence, including the 21 exterior fire/sunset combinations. The 592 handoff retains its zero-geographical-write proof. No currently visible bank-`$07` cell changes line at a palette boundary.
- The current R3-S1 selector returns zero for records 46–61. Eventual native integration must install the effective authored R1-S1 L0 words under an R3 owner before the first L0 tile becomes visible, then preserve them across live gameplay writes. Checkpoint restoration must restore the selected native patterns/name words and the applicable palette owners before display release. Sunset L2 and the original waterfall/flame L3 destinations retain arcade writer ownership and applicable phase/hold state. L0 activation must preserve the intended R3 sprite appearance. Sprite mapping and runtime validation are outside this offline review. [Owner and checkpoint evidence](Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0260_r3s1_persistent_L0_terrain_sharing.md) · [Authored asset installer](../../apps/rastan-direct/src/vdp_comm.s#L413) · [Scene palette initialization](../../apps/rastan-direct/src/scene_load.s#L208)

## Matched terrain previews

| View | Native | Enlarged |
|---|---|---|
| Cave ground | [1×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/exterior_l0_integration/cave_ground_1x.png) | [2×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/exterior_l0_integration/cave_ground_2x.png) |
| Exterior ground | [1×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/exterior_l0_integration/exterior_ground_1x.png) | [2×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/exterior_l0_integration/exterior_ground_2x.png) |

These three-panel sheets show source arcade terrain, the 0258 Genesis candidate, and the split-encoding trial at the same poses. The exterior trial reproduces the preferred 0260 panel pixel for pixel. Generate them from the repository root with the 0258 and 0260 artifacts and saved palette export present.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/graphics_optimizer/evaluate_r3s1_exterior_l0_integration.py
```

## Baseline, architecture and issue impact

Phase 0 classification is **INFRASTRUCTURE**, scoped to an offline palette and payload comparison. HEAD `a44709b7` on `rastan-direct-proposal`, counter 585. KF-079 applies to the reused shared-scroll evidence, DEF-004 informs the offline palette path, and OPEN-006 is context only. No contradictions, new runtime finding or issue status change. No palette-decision registry edits. This evaluation retains arcade semantic decisions for source terrain, camera and publication. No new semantic cut, chip-tail replacement, VDP/SAT path or transitional compatibility is needed for these artifacts. No production change, ROM build or push. [Known findings](../../KNOWN_FINDINGS.md) · [Open issues](../../OPEN_ISSUES.md) · [Native replacement policy](PC080SN_PC090OJ_NATIVE_REPLACEMENT_POLICY.md)

## NEXT ACTION

Review the split's preferred exterior appearance, its 1,568-byte pattern cost and the two conditional slots. Then resume progressive palette optimization beyond midpoint 56 from 0258.

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0262
