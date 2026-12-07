# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0281

## Current cumulative candidate

The [entry follow-up](Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0280_r3s1_inherited_r1s1_sprite_palettes.md#follow-up--entry-sprites-with-full-opaque-color-depth) restores Chimera and earlier effect depth. The default midpoint generator now consumes that corrected entry. The [current cumulative catalog](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_midpoint_47_48_full_depth/indexed_catalog.json) reuses one entry effect cell and adds 34 incoming cells, for 643 cumulative. The earlier standalone midpoint correction below remains archived.

## Follow-up — Preserve sprite and tile detail

Tighe requires opaque color depth to be preserved. The original 0281 fitter treated color merging as a penalty in its visual score. That let it trade index detail for closer hues. The current candidate requires every referenced opaque source pen in each incoming frame to retain its own visible CRAM word. The mapper fits distinct words in shade order within each source bank, with muted L0 choices for the neutral boulder. Full-depth output is the default. The original comparison remains archived.

| Artwork | Distinct opaque colors per frame after correction |
|---|---|
| Type-13 boulder | 5–12, including six in the ordinary stone frames |
| Large Bat | 6–7 |
| Small Bat | 6 |
| Axe pickup | 9 |
| Short retirement | 3 |

All 23 incoming alternatives pass without merging shades. Two cross-bank shade inversions remain in the boulder's mixed-bank poses, and the fixed words still leave the bats redder than the arcade. The approved Axe map and inherited CRAM words are preserved. The corrected delta is 35 new 16×16 cells, 4,480 uncompressed bytes, and 644 cumulative cells. The depth-preserving retirement payload requires one additional cell compared with the original trial.

The [corrected 2× gallery](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_midpoint_47_48_preserve_depth/incoming_sprites_2x.png), [matched 2× composite](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_midpoint_47_48_preserve_depth/midpoint48_composite_2x.png) and [verification](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_midpoint_47_48_preserve_depth/verification.json) are separate from the original artifacts.

This correction covers the newly eligible artwork. The inherited 0280 trial still records earlier shade merges in Chimera, field contact, ordinary death and carried Fire Sword projectile variants. Those existing decisions were not remapped in this follow-up. Treat any future sprite or tile candidate with lost opaque detail as requiring resolution before adoption.

## Phase 0

NEW, hybrid offline sprite palette adoption and interval qualification, on `rastan-direct-proposal` at `7240851f`, counter 585. Started with 50 preexisting worktree entries. Build 0585 is context only.

KF-064 (source ownership), KF-066 (scene-specific palette routing and register discipline), both KF-068 entries (arcade VBlank and native presentation boundary), and KF-079 (live scroll shared by terrain producers) are CONFIRMED and HIGH rediscovery hazards. The historical KF-066 Build 0210 allocation is scoped to that build. DEF-004 remains deferred for runtime corroboration. OPEN-006 receives offline evidence and stays open. No closed issues are affected and no confirmed or strong contradiction was found.

Tighe visually approved the 0280 primary entry candidate. The offline baseline adopts those primary maps and payloads by exact reference. Rastan and his carried weapons have a permanent L0 assignment. Automatic optimization and reassignment of L0 remain disallowed. Tighe retains manual editability in Palette Composer. Both inherited lines retain the exact effective R1-S1 Test 2.0 words.

## Adopted entry candidate

The [0280 report](Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0280_r3s1_inherited_r1s1_sprite_palettes.md) remains the visual reference. The new baseline artifact pins all 0280 output hashes and copies the 13 selected pen maps. The two full lines match the saved 0280 words, the R1-S1 export and the selected Test 2.0 profile provenance.

| Line | CRAM words at indexes 0–7 | CRAM words at indexes 8–F |
|---|---|---|
| L0 | `0000 0000 0666 0888 0EEE 0006 0008 000E` | `044A 08AE 0246 006E 00EE 0040 0060 0080` |
| L1 | `0000 08CC 0242 0486 0064 04C4 04A0 0442` | `0CCA 0CCC 0028 024C 0200 0AA6 0640 0AC4` |

Rastan, Sword and Hammer keep the authored L0 assignments. Axe and Fire Sword adopt the approved bank-$33 completions for Axe pen 7 and Fire Sword pen 15. The Lizardman and its Splat keep L1. The Chimera, its Splat and projectile, player hit, warm impact, ordinary death, and carried Fire Sword projectiles keep L0. Kind 11 keeps the inherited L1 default. The historical alternatives remain available through the pinned 0280 artifacts. Both profiles remain source inputs.

## Interval and original arcade source evidence

Addresses in this section denote original arcade main CPU ROM unless prefixed A5. The bounds reuse [the initial cave requirements](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/initial_cave_requirements.json), the [0199 sprite audit](Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0199_r3s1_pc090oj_color_audit.md) and its 0212/0213 lifetime refinements. The source check uses the matching arcade ROM, disassembly and Ghidra inventory, including `$045D10/$053A2E`. `raw/0004addc.c`, `00045b18.c`, `00045ce0.c`, `00041dae.c`, `00042abc.c` and `00054b1e.c` supply the durable reconstructions. This assignment adds a scoped decoder and source checks.

| Reference-path boundary | Center X | A scroll X | Live cursor | A/B publications |
|---|---:|---:|---:|---:|
| Previous midpoint 47 | 768 | 592 | 47 | 55/28 |
| Type-13 gate threshold | 808 | 632 | 47 | 60/30 |
| Live-48 selector boundary | 840 | 664 | 48 | 64/32 |
| Bat probe group first eligible | 904 | 728 | 48 | 72/36 |
| First successful reference marker scan | 940 | 764 | 48 | 76/38 |
| First midpoint-48 arrival | 1280 | 1104 | 48 | 119/60 |

- **Type 13.** `$04AB54` checks A5+`$10B8 >= $A0`. At live 47, `$04AE28` checks column group 15 and the A5+`$0250` latch, clears A5+`$0688`, then `$045AA0/$04543E/$045CFC` initialize base `$0D5F`, selector `$C5`, X/Y 96/496 and state 3. `$C5` is an active publisher seed near the wrap boundary. Its initial on-screen exposure is unverified. `$04228C` sets state 10 and aligns the coordinates. The state-10 and conditional state-13 paths visit `$042698`, which selects `$F4–$F7` and `$C9–$CC`; the XOR reverses the clock order when the actor phase reaches three. The four-entry budget comes from `$041DF6/$041E0A`. Decoding larger programs with the generic 20-entry default would include out-of-band components. The qualified pieces use banks `$32/$3C/$3D/$3F`.
- **Type-13 retained entries.** `$F6 → $03C636` changes the positions of the four resident entries through the round-3 path. It carries their tile and attribute words forward. `+$0B=0` selects the first position row on the scoped prop path. The catalog includes the `$C5` entry seed, `$F5` from the ordinary clock order, `$F7` from the reversed order, and conditional `$C9/$CA` seeds at the phase-XOR transition. These are alternatives before raster clipping. There is no claim that all conditional seed combinations appear during play. The phase-10 and phase-13 movement tails can clear the slot at the applicable retirement window. If a lethal branch enters state 15, the shared short `$A8` effect is eligible in that same slot.
- **Bats and pickup.** At live 48, `$04ADDC` checks group 2 and latch A5+`$0252`. `$045D10` scans the full resident collision column at X324 for high-byte marker `$34`. The first reference match is backing record 48, tile (10,51), descriptor `$031624`, marker byte `$0028F8`, at A76/B38. The complete successful reference scan set is saved in the workload. The scan itself does not mean a player catches the object. The latch is set by a successful return. `$045B18` installs type 10 in A5+`$06C8`, type 11 in `$09C8/$0988` in Round 3, and type 12 in `$0708`. The third small bat is a Round-6-or-later alternative. The live bank-$3E frames are `$B6–$B8` for Large Bat and `$B9–$BB` for Small Bat. The asserted type-12 offset 3 selects the bank-$33 **Axe pickup**, `$BF–$C1`. The pickup and bats use their existing record and component layouts, including applicable opposite-facing decodes.
- **Grant and retirement.** Contact can write event kind 2 through `$044AFA/$04495A` at A5+`$12C8`. `$054B1E/$054B62 → $054EDC` resets the carried-weapon timer and sets selector 2 for Axe. The carried Axe uses the unchanged 0280 map and cells. Hammer and Fire Sword remain mutually exclusive carry-in equipment here. `$0448B2` sets phase `$FF`, state 15 and a countdown of 1. `$042ABC/$042B68` selects `$A8` with base `$0275`, bank `$30`, then clears the record on the next gated step. For type 12 the retire path also applies X−22/Y+14. Clear and clipping paths may remove an actor before its retirement becomes visible. The sprites use the bank words from the Round-3 `$03BA88 → $04FD02` pool. The audited adjacent palette writer only reaches bank-$33 pen 3 inside the affected sprite bank range. The pickup does not use that pen.
- **Overlap.** `$04A02A/$049F30` retain the same five-slot schedule for live 47 and 48, with nine physical field records and conditional slot reuse. Lizardman, Chimera, the kind-11 reward and surviving auxiliaries remain eligible. A reward or retirement replaces the previous state in the same slot. Nothing at either new one-shot gate clears the live field bands. The prop and bat group can overlap if their lifetimes permit. `$041F30/$041DAE` publish before camera, fixed actors, contacts and scripted allocation in `$041F0E`. The per-frame occupancy and whether a particular actor survives first arrival or a later reversal remain dependent on gameplay. The interval ends before live 49 and its new field schedule.

The interval adds **23 frame alternatives** across five usages. This count includes 13 type-13 states and resident-entry variants, three for each bat, three for the pickup and one shared retirement. With 0280 there are 377 alternatives. The counts describe source-qualified alternatives and conservative lifetime cases. Simultaneous on-screen demand remains unmeasured.

## Fixed-line mapping and indexed costs

The R1 authoring maps checked were `usage:large_bat:bank0x3E`, `usage:small_bat:bank0x3E` and `object:effect.bat_death`. The R1/R3 arcade source words match for the used pens. The saved R1 maps use L2. For Large Bat, retaining the R1 indexes on either permitted line assigns its opaque black pen 7 a colored word. For Small Bat and the shared retirement, the attribute-only tests yield noticeably poorer shade or color error. Those results remain in the pen-map JSON. The Axe pickup reuses the approved carried Axe map because its used bank-$33 pens and roles match. Its pickup artwork requires separate cell bytes.

| Incoming artwork | Proposed allocation and exact cell count | Shade and depth check |
|---|---|---|
| Type-13 prop | 17 new cells. L0 for source banks `$32/$3C`, L1 for `$3D/$3F`. | Seven of thirteen alternatives merge 3–6 source opaque colors. Four distinct clear shade inversions. The cool L1 pieces retain their cyan or blue cast better than the all-L0 trial. The bank-$32 poses still lose the arcade blue-violet accents. |
| Large Bat | 10 new cells, shared coherent bank-$3E map on L0. | Every wing frame loses two opaque shades with zero clear inversions. Opaque black is preserved at L0:1. The wings are redder and less amber than the arcade. |
| Small Bat | 2 new exact payloads for three frames, same L0 bank-$3E map. | Every frame loses two opaque shades with zero clear inversions. The L1 comparison is darker and loses three shades per frame. |
| Axe pickup | 5 new cells, adopted Axe map on L0. | All three frames preserve depth with zero clear inversions. |
| Shared retirement | 1 exact cell reused from the approved 0280 catalog, tile `$0276` at byte offset 13,824 in its additional-cell payload. L0. | One merged warm shade with zero clear inversions. |

These metrics count distinct displayed opaque words in the decoded pieces before overlap clipping. A clear inversion reverses an arcade lightness difference of at least three L* units. Source pen zero remains transparent and opaque black keeps a nonzero index. Each existing sprite piece has one hardware palette line. The selected type-13 composite can use both lines across different original pieces.

There are **35 unique incoming 16×16 cells**, of which **34** are new and **1** reuses 0280. Direct selected matches exclusive to the R1 editor and existing raw conversion regions are both zero. The cumulative catalog is **643** cells, up from **609**. The delta is **4,352 uncompressed indexed bytes**. The 34 cells contain 136 native 8×8 constituent positions and 114 distinct 32-byte patterns within the delta. This count preserves the current four-pattern cell format and provides no ROM-growth or simultaneous VRAM estimate.

## Archived 0281 reproduction and review

From the repository root:

```sh
python3 tools/graphics_optimizer/extend_r3s1_sprite_palettes_midpoint_48.py --historical-0281-reduced-color
```

- [Adopted primary maps and 0280 hashes](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_midpoint_47_48/adopted_entry_baseline.json)
- [Source-qualified workload, gates and lifetimes](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_midpoint_47_48/incoming_workload.json)
- [Original palette authority, maps and metrics](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_midpoint_47_48/incoming_pen_maps.json) and [source-piece publication alternatives](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_midpoint_47_48/incoming_publications.json)
- [Indexed catalog](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_midpoint_47_48/indexed_catalog.json), [indexed payload](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_midpoint_47_48/additional_sprite_cells_4bpp.bin), and [verification](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_midpoint_47_48/verification.json)
- Incoming artwork [1×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_midpoint_47_48/incoming_sprites_1x.png) and [2×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_midpoint_47_48/incoming_sprites_2x.png).
- Matched midpoint-48 terrain composite [1×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_midpoint_47_48/midpoint48_composite_1x.png) and [2×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/sprite_palette_midpoint_47_48/midpoint48_composite_2x.png). Terrain scroll and residency are the saved source pose. Sprite placements are illustrative, with source-decoded per-actor components, positions relative to the actor origin, and flips. The composite is a visual comparison, with no simultaneous gameplay claim. Reviewed the native-sized gallery and composite visually.

Repeat generation produced 12 byte-identical files. An independent unpack of 97 piece instances verified all indexed pixels, transparent pen zero, and nonzero-index opaque black. The hashes for the approved entry, terrain words, graphics and writer-ownership artifacts checked against their existing manifests. No L2/L3 sprite allocation. Offline verification only.

## Architecture and issue impact

The audited semantic boundary is original creator, selector and retirement state before the PC090OJ publisher. This offline assignment introduced no runtime cut and removed no chip-specific tail. The original gameplay, VBlank, palette staging and hardware publish owners retain their existing roles. The generator uses the existing arcade decoder to produce flat native indexed payloads and visual comparisons. There is no new transitional compatibility path, chip-shaped RAM, runtime pixel remap or SAT producer.

Palette registry references are `PAL-PC090OJ-GAMEPLAY-RASTAN-SWORD-001`, `PAL-PC090OJ-GAMEPLAY-LARGE-BAT-001`, `PAL-PC090OJ-GAMEPLAY-SMALL-BAT-001`, `PAL-PC090OJ-GAMEPLAY-AXE-ITEM-001` and `PAL-PC090OJ-BAT-DEATH-001`. Their scope and statuses are preserved. OPEN-006 remains open and gains offline evidence. No new issue or closure. Runtime appearance, simultaneous occupancy, later returns, and subsequent sprite intervals are deferred. **KNOWN_FINDINGS Option A.** The bounded reference-path and palette-fit results are specific to this candidate. Existing actor publication and semantic ownership findings still apply. The work adds no general policy to the registry.

Production changes, build, ROM path, gameplay validation and push: none. Counter 585. Current and historical offline artifacts remain in the project.

## NEXT ACTION

Review the new incoming-artwork comparisons, especially the wing colors and the type-13 blue-violet accent. After Tighe reviews those fixed-line compromises, continue with midpoint 48–49 only, using A119/B60 as the starting witness and carrying the prop, bats and uncollected pickup forward with their source lifetime conditions.
