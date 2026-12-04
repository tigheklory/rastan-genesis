# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0255

## Result

The shared cave/exterior artwork now has one coherent source-pen map. The 64 shared physical hashes keep one encoding per pattern. The revised cave configurations reproduce every previously accepted display word, and all 60 applicable bank-`$07` exterior uses pass with a dedicated static rock palette. The combined exterior allocation with masonry, sunset and returning fire remains open through publication 630. The archived 0254 no-recolor candidate remains the continuous reference through 597.

Phase 0 used `rastan-direct-proposal`, HEAD `a44709b7` and counter 585. KF-079 supplies the scroll-source prior, KF-068 the native rendering boundary and DEF-004 the offline conversion context. OPEN-006 stays open. The palette registry has no changed decisions. No additional system mechanism requires a Known Findings entry.

## Revised indexed artwork

The 64 original physical hashes have 50 earlier L3 owners and 14 earlier L2 owners. Each group was internally consistent. They differed on source pens 9, 10 and 13. The solution preserves the L3 index map, then permutes the earlier L2 indices and their CRAM words together. Cave source colors, appearances, opaque black and existing waterfall ownership remain exactly as in 0252. Low-frequency pen 14 returns to index 14. Only the offline asset encodings change.

| Bank-`$07` use | Previous pen destinations | Coherent pen destinations |
| --- | --- | --- |
| `$00BD` | `9→13, 10→6, 11→7, 12→8, 13→2` | `9→13, 10→6, 11→7, 12→8, 13→2` |
| `$00CD` | `8→9, 9→10, 10→15, 11→7, 12→8, 13→13` | `8→9, 9→13, 10→6, 11→7, 12→8, 13→2` |
| `$0435–$0437` | Pen 10→15, 13→13 and 14→11, with pen 9→10 wherever present | Pen 10→6, 13→2 and 14→14, with pen 9→13 wherever present |

The full source-pen convention is `0→0, 7→12, 8→9, 9→13, 10→6, 11→7, 12→8, 13→2, 14→14, 15→4`. Each tile uses only the entries in its source pixels. The replacement preserves all 64 pen-separation checks. Both `$00BD` and `$00CD` now put pen 9 at index 13 and pen 13 at index 2, so they can use the same static exterior line. In the dedicated rock palette, all three pen-14 uses take static `$0644` at L2:14.

The candidate retains 1,946 stable hash entries. The broader L2 permutation changes 1,526 encodings, including the cave/background consumers that must move with their palette words. The artifact supplies packed Genesis 4bpp bytes for those encodings and all members of the 75-hash rock corpus. Each original hash has exactly one resulting encoding. No geographical copies or runtime pixel reindexing are required.

## CRAM allocation and verification

| Palette | Words from index 0 through 15 |
| --- | --- |
| Cave entry L2 after permutation | `0000 0680 0422 0440 0000 0640 0A88 0660 0644 0644 0604 0820 0420 0AA6 0000 0620` |
| Cave entry L3 | `0000 0644 0422 0000 0640 0442 0A84 0862 0644 0440 0662 0880 0220 0886 0000 0000` |
| Dedicated exterior rock L2 | `0000 0000 0224 0000 0446 0000 046C 0248 0226 0422 0000 0000 0424 028C 0644 0000` |

The removal of early rock consumers from the aperture follows the 0249 whole-ring opacity transition at publications 444/188/60 for seeds 46/50/52. No shared rock hashes remain in the 53–54 fire inventory. The released L2 slots are 2, 4, 6, 7, 8, 9, 12, 13 and 14. At that transition masonry already reuses all except L2:6 and L2:14. The released L3 slots are 2, 6, 7, 8 and 13. L3:6 stays unused by the fire configuration while the other four have masonry consumers. These are released rock claims. Later background and masonry still govern which physical CRAM slots can be written.

- The independent checker passes the five progressive cave configurations and regression, the waterfall states, midpoint 51–52 and the qualified 52–53 configuration. A separate comparison checks each individual index against the prior displayed word. The reshuffle leaves all earlier rendered words and animated destinations identical.
- The isolated rock palette passes 60 exterior uses with no clear shade inversion and mean absolute log luminance-ratio error 0.117. The exterior preview uses the packed rock mapping and the dedicated Genesis rock colors over arcade context. It represents a rock allocation test.
- The separate integrated sunset experiment uses the revised B indexes, preserves the original `$055C22/$059DE8` row selection and keeps mode-8 ownership on L3:14/15. All three rows and seven fire valuations pass for the masonry/background/fire subset, with the new exterior rocks outside that check. At the three 592-equivalent witnesses the experiment changes zero retained pixels. The only writes at that handoff are L2:2 and L2:9, which now carry the two still-hidden B pens. The earlier stage writes before B exposure and stays disjoint from retained A consumers.
- The sunset experiment's B pen 2 shares the retained L2:10 green word, producing visible artificial green highlights. It has failed visual review and is saved for allocation evidence. Even after normalizing rock indexes, the integrated trial places B pen 14 on L2:14 with words `$08AC/$068E/$088C` across rows 3–5. That slot still cannot hold a static rock shade. L3:14 belongs to mode 8. Once all 15 B pens are applicable, L2 has no unused opaque slot in this layout, and L3:6 is the only free opaque slot with masonry and fire. Line placement and static shade sharing remain the unresolved part of the task.

## Artifacts

- [Coherent stable maps and packed 4bpp patterns](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/coherent_shared_rocks/indexed_patterns.json)
- [Before/after mappings, palette allocations, transition proof and checker results](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/coherent_shared_rocks/result.json)
- [Matched cave comparison](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/coherent_shared_rocks/cave_entry.png)
- [Matched isolated exterior-rock comparison](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/coherent_shared_rocks/exterior_isolated_rock.png)
- [Integrated sunset experiment showing the green highlight defect](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/coherent_shared_rocks/sunset_trial.png)

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/graphics_optimizer/reindex_r3s1_shared_rocks.py
```

Architecture compliance confirmed for offline scope. Original arcade animation ownership and the existing native staging contract remain the authority. The earlier conditional mixed-background case remains deferred. No production changes, authored palette changes, audio changes, ROM build, counter change or push. No issues opened or closed.

## NEXT ACTION

Use the normalized rock mapping as the input to the remaining joint palette allocation. Resolve the B pen 2 green conflict and give rock pen 14 a static destination before validating ordinary-path coverage through publication 630.
