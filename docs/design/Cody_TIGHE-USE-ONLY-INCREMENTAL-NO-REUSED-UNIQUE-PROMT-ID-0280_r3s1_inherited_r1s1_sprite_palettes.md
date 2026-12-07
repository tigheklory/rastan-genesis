# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0280

## Follow-up — Entry sprites with full opaque color depth

The R3-S1 correction inherits Tighe's effective R1-S1 Test 2.0 bank-$34 Chimera map and changes one pen in the offline R3 candidate. The saved map sends both pen 5 (arcade olive) and pen 14 (arcade bright orange) to L0:9. Moving pen 5 to L0:3 restores the 14th visible shade in 14 Chimera alternatives. All other authored Chimera entries and all published child-projectile indices match the earlier candidate. Olive is approximated by gray under the fixed L0 words. The three existing inversion pairs stay unchanged.

The Lizardman attack contact, ordinary enemy death, and carried Fire Sword projectile now share the full six-step bank-$30 ramp. Pens 2–7 map to L0 indices `5, 7, 11, 9, 12, 4`. The first three entries match the full-depth midpoint-48 retirement map, letting the cumulative catalog reuse one cell. The effects retain redder warm tones under the available L0 words. Art geometry, frame order, opaque black, and transparency are preserved. All 354 entry alternatives and all 23 incoming midpoint-48 alternatives retain their distinct opaque pens and colors. Other approved entry publication records match byte-for-byte. The corrected entry has 609 unique cells and needs 23,552 uncompressed bytes beyond the existing R1 and conversion regions, up 8,064 bytes from the earlier entry candidate. The cumulative midpoint-48 catalog contains 643 cells.

Tighe authorizes reduced depth exclusively for the approved fire-pit Layer A flame tiles and accompanying pit-flame sprites. The carried Fire Sword projectile retains all its colors. An audit of the 29 saved ordinary-path terrain configurations checked 140,687 nonfire tile use/state combinations. Eight bindings share an index for source pens whose original colors are already identical in every tested state. The audit found one older nonfire compromise still requiring correction. The two-entry mode-9 waterfall model stages the last bank's pair, which can make pens 14/15 equal while the corresponding arcade bank-$05 or bank-$1C colors differ. This affects 116 uses across 1,360 configuration/use/state combinations. No other nonfire terrain color-depth loss was found in these saved configurations. The waterfall result remains a separate palette-allocation conflict and the terrain was left intact by the sprite correction. The released slot count on L2/L3 is 3 in the first waterfall configuration, 1 in the next, and 0 in the final overlap. A full-depth waterfall solution therefore needs more than filling two unused slots across those intervals.

- [1× comparison](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_inherited_entry_preserve_depth/entry_depth_comparison_1x.png) and [2× comparison](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_inherited_entry_preserve_depth/entry_depth_comparison_2x.png)
- [Corrected entry verification](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_inherited_entry_preserve_depth/verification.json) and [terrain depth audit](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_inherited_entry_preserve_depth/terrain_depth_audit.json)
- [Cumulative midpoint-48 catalog](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_midpoint_47_48_full_depth/indexed_catalog.json)

```sh
python3 tools/graphics_optimizer/repair_r3s1_entry_sprite_color_depth.py
python3 tools/graphics_optimizer/extend_r3s1_sprite_palettes_midpoint_48.py
```

The alternate assets are offline. Authored profiles, L0/L1 words, terrain, arcade palette-writer ownership, ROMs and counter remain the same. OPEN-006 remains open. The original 0280 evidence follows.

## Phase 0

Hybrid offline evaluation on branch `rastan-direct-proposal`, HEAD `7240851f`, counter 585. KF-064/KF-066 actor/render ownership and KF-068 native boundaries are confirmed, HIGH rediscovery hazards. KF-079 governs the terrain overview's live scroll evidence. DEF-004 remains deferred. OPEN-006 stays open. No confirmed or strong contradiction identified. The ordinary terrain allocation and unrelated work are preserved. This prompt supersedes 0279. No L1 palette optimization is authorized.

## Exact inherited CRAM

The authoritative files are `analysis/graphics_optimizer/editor_policy/Test.json` (parent Test) and `Test_2_0.json` (selected Test 2.0). The selected profile's SHA-256 is `4339688ebe07bc121d5108d464f57b320a6628f4c36cdd71a95cfe5ea8c964cf`. The effective R1-S1 context is `context:gameplay.r01.p01`. Its L0:4 override supplies `$0EEE`. L1:5, :7 and :12 supply `$04C4`, `$0442` and `$0200`. L1:0 is unset in the authored profile and exported as transparent `$0000`. No other applicable scene write changes these lines. Both full lines match the existing R1-S1 CRAM export. The consolidated R3-S1 L0 matches all sixteen words.

| Line | 0–7 | 8–F |
|---|---|---|
| L0 | `0000 0000 0666 0888 0EEE 0006 0008 000E` | `044A 08AE 0246 006E 00EE 0040 0060 0080` |
| L1 | `0000 08CC 0242 0486 0064 04C4 04A0 0442` | `0CCA 0CCC 0028 024C 0200 0AA6 0640 0AC4` |

The R3-S1 initial baseline inherits both lines. L0 is protected from automatic optimization and reassignment. Tighe retains manual access to edit it in Palette Composer. Palette ownership protects authored decisions from automated changes and remains independent from UI editability. This assignment changes no profile or editor code. It introduces no new palette words or L2/L3 sprite allocation.

## Qualified entry workload

Natural seed 46 fills the original ring and starts live cursor 47. The 0278 midpoint-47 aperture ends at center X 768. The first unit-step arrival has A scroll X592, A publication 55 and B publication 28. At this point live cursor is still 47. Original arcade `$04AE28` gates the type-13 prop on column group 15, A publication 60, beyond the endpoint. The large/small bats, type-12 pickup and their retirement graphics enter from live cursor 48. Parked outputs, stale selectors, the late scripted hazards, and weapon grants from later bat gates are outside this window. The report bounds entry through first midpoint arrival. A return to the same aperture after progressing farther is a separate lifetime case.

- The field schedule qualifies family 0 **Lizardman**, family 1 **Chimera**, and the conditional kind-11 Chimera reward. The reward replaces the dying enemy in the same band. The actor and frame records retain the independently proven live damage, attack, ordinary death and family-specific Splat states.
- Conditional effects include the Chimera child projectile and its retirement, Lizardman contact effect, Rastan hit effect and ordinary death. The family Splat composites use their proven per-family banks. The separate bank-`$30` generic burst lacks an applicable placement in this window.
- A fresh start uses the ordinary sword through `$0504B6`. A natural round reentry with transition type 2 follows `$050234 → $0504F2`, which adds energy and does not reset the weapon selector or timer. The Axe, Hammer and Fire Sword are therefore carried-equipment alternatives. Fire Sword projectiles depend on that carried state. There is no in-window weapon grant. A player pairing has at most one equipped weapon.
- There are **354 decoded frame alternatives across 13 qualified usage entries**, including conditional equipment and effects. These are occupancy alternatives. The report makes no simultaneous actor-count or gameplay appearance claim.

## Fixed-word maps and indexed reuse

The original bank-`$30/$33/$34/$36` ROM pool words match R1 and R3 for the used inherited pens. The candidate preserves the authored L0 Rastan and sword mappings, authored L1 Lizardman and kind-11 reward, and authored L0 Chimera and shared child mapping. It also retains the Hammer mapping. Unmapped Sword pen 6 agrees with the legacy identity rule and the authored body index. The Axe's missing pen 7 and Fire Sword's missing pen 15 are displayed both with legacy identity fallback and with the corresponding authored bank-`$33` body indices. Fire Sword pen 6 is unchanged by that completion. The color-corrected comparison takes the dark-red Axe pen and orange-red Fire Sword pen from the same authored bank. It introduces one alternate Axe cell and three alternate Fire Sword cells outside the R1 editor region, with no change to any explicitly authored pen. These completions are candidates for visual review.

Every source 16×16 piece remains one line-qualified piece with the same position, flips and composition order. The catalog stores each cell in four native 8×8 subtiles in column order. Bytes are deduplicated across all primary alternatives. There is no runtime conversion, new split, or SAT expansion.

| Primary preview catalog | Total |
|---|---:|
| Unique 16×16 indexed cells | 609 |
| Reused byte-identical cells from the existing R1 editor region | 457 |
| Further byte-identical cells reusable from the existing raw Genesis conversion | 31 |
| Newly indexed cells beyond both sources | 121 |
| Newly indexed uncompressed bytes emitted | 15,488 |
| Cells / bytes absent from the R1 editor region alone | 152 / 19,456 |

All **261 Rastan body cells** match existing R1 bytes. All Sword and Hammer cells also match. The candidate retains **eight explicit authored map groups** and a separate stable fixed-line comparison for the bank-`$30` warm effects. Most additional cells arise in field states and effects outside the authored R1 editor asset corpus. The raw-conversion reuses may require copies into a future ROM asset set. No ROM growth is measured here.

Primary alternatives reference L0 indices **1–15** and L1 indices **1–12 and 14**. These are union counts over the bounded workload. Sprite transparency and nonzero-index opaque black are verified per piece. Source-pen mappings stay fixed across animation.

## What to compare

| Representative primary result | Depth and shade findings |
|---|---|
| Rastan, Sword and Hammer on L0 | No opaque-color depth loss or clear shade inversion. L1 Rastan loses distinctions in 53 of 60 tested poses. Keep L0. |
| Axe and Fire Sword with the bank-`$33) completions on L0 | No depth loss or clear shade inversion. The fallback Axe loses one color in five poses and reverses shade relationships. The fallback Fire Sword displays green accents from an unmapped red source pen. |
| Lizardman on inherited L1 | No depth loss. Four distinct source-pen pairs reverse shade order. L0 drops distinctions across nine poses and looks more saturated. Compare the L1 greens and armor. |
| Chimera and its child on inherited L0 | Chimera loses one source color in 14 of 18 alternatives and has three distinct inverted shade pairs. L1 is duller and loses detail in every alternative. The L0 child effect preserves depth and shade order. Compare the mantle and orange body before approving. |
| Warm L0 impact, death and carried Fire Sword shots | Each tested effect frame loses one warm distinction. Source shade order has no clear inversion. L1 is visibly dimmer. L0 keeps the effects recognizable at native scale. |
| Kind-11 reward | Both lines preserve five colors in its single frame. Authored L1 is subdued and the provisional L0 alternative is closer to the arcade yellow outline. Keep the preference open for Tighe. |

The numerical measurements describe the rendered candidates. They do not authorize a replacement for either inherited line.

## Terrain and overview check

The 0278 slope panel reused the 0266 midpoint-58 preview, before the approved row-5 formation update. Regeneration uses the exact `57_58_5` consolidated palette and mappings at the same natural-seed A758 pose, scroll X6223/Y248. **5,719 exposed bank-`$09` pixels changed in the picture and zero foreground pixels changed.** The only changed 0278 derived output is the overview PNG. Its integrity metadata now matches. Terrain CRAM, mappings, raw indexed payload SHA-256, checkpoint and terminal writer data all remain intact.

Tighe's approval of 0277 Diagnostic A for its conditional cave/sunset pose is recorded. The cave palette and diagnostic stay intact. Larger exceptional publication skew remains flagged. This approval does not establish gameplay reachability of the conditional pose.

## Artifacts and reproduction

- [L0/L1 swatches](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_inherited_entry/inherited_swatches.png)
- [Rastan and equipment 1×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_inherited_entry/rastan_equipment_1x.png) · [2×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_inherited_entry/rastan_equipment_2x.png)
- [Field enemies and projectile 1×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_inherited_entry/field_enemies_1x.png) · [2×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_inherited_entry/field_enemies_2x.png)
- [Effects and reward 1×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_inherited_entry/effects_reward_1x.png) · [2×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_inherited_entry/effects_reward_2x.png)
- [Cave composite 1×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_inherited_entry/cave_composite_1x.png) · [2×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_inherited_entry/cave_composite_2x.png). The assembled frame geometry is original. Scene sprite positions are illustrative.
- [Corrected overview](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/consolidated_terrain/terrain_overview_1x.png)

The sprite output directory also contains `inherited_cram.json`, `workload.json`, `coherent_pen_maps.json`, `sprite_mapping_results.json`, `indexed_catalog.json`, `additional_sprite_cells_4bpp.bin`, `terrain_overview_check.json` and `verification.json`.

```bash
PYTHONPATH=tools/graphics_optimizer \
  python3 tools/graphics_optimizer/evaluate_r3s1_inherited_sprite_palettes.py
```

The revised terrain overview is reproducible through the existing `consolidate_r3s1_progressive_terrain.py` generator. No gameplay verification, new runtime semantic cut, build, counter change or push. OPEN-006 remains open. No issues opened or closed. Deferred scope includes later sprite work, exceptional skew, runtime graphics and rope. **KNOWN_FINDINGS option A.** The existing source and lifetime evidence resolves this entry scope without requiring a new register or behavior finding.

## NEXT ACTION

Tighe reviews the primary inherited L0/L1 candidates, especially the carried Fire Sword's red details, the Chimera's warm shading, the Lizardman's L1 armor and the reward alternatives. Keep palettes and all later allocation decisions pending that review.
