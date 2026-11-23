TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0172

# Build 0574 selector-0 native-strip production conversion

## Result

Build 0574 converts only ordinary R1/R2 Plane-A selector-0 horizontal realization from the Build-0573 descriptor/metatile path to bounded final-native strip lookup and copies. The existing arcade semantic decision, active record/package, logical column, camera-derived logical top, collision ring, 32-row physical staging, dirty-column bit, gather, and VBlank DMA remain authoritative. Scene reseed deliberately takes the legacy realization, and selectors 1/2, retained/no-publication rows, vertical production, Plane B, package installation, and VBlank publication are unchanged.

The production generator and independent gate prove 5,888 selector-0 visual products, 5,376 collision products, and all four overlap/transition maps exact. Actual Genesis NTSC MAME sampling measured 182 ordinary selector-0 calls at 5,608 minimum, 5,610 median, 5,998 maximum, and 5,621.758242 mean cycles. This is 7.8856 times faster than Build 0573's 44,238-cycle median and remains below the 6,000-cycle stop threshold, although it is above the optimistic 2,500-4,500 target class.

Status: **IMPLEMENTATION PASSED AUTOMATED/EQUIVALENCE/PERFORMANCE GATES**. Build 0574 remains an engineering candidate awaiting Tighe's gameplay validation and is **NOT YET A MEGA EVERDRIVE X3 CANDIDATE**.

## Starting state

- Branch: `rastan-direct-proposal`.
- HEAD: `ab046225f6be5abd0d90d286b4e276c885ee77e5`.
- Build counter: 573.
- Protected baseline: `dist/rastan-direct/rastan_direct_video_test_build_0573.bin`, 4,443,832 bytes, SHA-256 `1b396536f2a3543e42e6cab9b73e2f9bd67e40486ec3b070aa323223bc985b2f`.
- Starting production compiler SHA-256 at HEAD: `db99d7f70b64d455c7f09ab70136ba580b068b9b96b6b706382c778f59ad5dd6` (`tools/translation/compile_pc080sn_genesis.py`).
- Prototype compiler SHA-256: `a900978d026035e09f2889f9be4e898b87385f235e78c0bb37fd02e6e5752cc5`.
- Prototype summary SHA-256: `0151a120a01827c3bfd4ae3bb860654f9ec4d9ee6ea515ee2376f7ddfeb063a0`.
- Prototype visual column IDs/pool: `c2f87580887b107a8c1da1507cd863925186ad09713e0a2f63415387f655e322` / `939ba8e9fdb4cbfb182a8985e81566d4f63a771abe0fc65073a3ce16e4e7c827`.
- Prototype collision column IDs/pool: `dafabb4afeb741ac8e5e6b112c863e831d105871fe403f9c09ddc2ed7b30a517` / `dfe0cb7ad0885a287eae508525171cde5370186495282f2cf77bd629791d9857`.
- Prototype all-138 geometry records/u16: `d0e8f786842438352cbd4aed9b343ebb069adc27306534e8041d690cb438c93b` / `9e4b64564e6ce19c6f8f03afdeac506495d7b2119168a919f80963398c6df8a6`.

The starting worktree already contained modified `AGENTS_LOG.md`, Bestiary/Palette Composer sources and generated HTML, plus untracked Palette/Bestiary/research reports, analysis products, PROMT-ID-0170/0171 documents, and their prototype tool. Those concurrent changes were preserved. No reset, clean, restore, rebase, rollback, or push was performed.

## Semantic cut and retired chip tail

The retained semantic side is:

```text
arcade selector-0 publication decision
  -> retained record/package ownership and map-stream progression
  -> retained logical entering column and camera/top
  -> existing collision and physical staging destinations
  -> existing dirty-column state
  -> existing 32-word gather and VBlank DMA
```

The converted chip-shaped realization tail is:

```text
descriptor lane traversal/relocation/validation
  -> authored-context lookup
  -> metatile reconstruction
  -> package tile-code LUT and palette/attribute realization
  -> per-cell visual and collision production
```

For ordinary selector-0 events that tail is replaced by stable/overlap map selection, O(1) strip-ID lookup, a 32-word logical-window-to-physical-ring copy, a complete 64-word collision-column copy, and the existing dirty bit. This is the required arcade-semantic-to-final-Genesis boundary; no PC080SN virtual hardware or whole-map shadow was added.

## Production generator and linked products

`tools/translation/compile_pc080sn_genesis.py` now emits selector-0 products directly from its established clean-room final native maps and decoded collision geometry. It does not read `build/analysis/native_strip_prototype/`. Compact all-138 geometry remains the durable architecture/source proof from PROMT-ID-0171, but it is not linked because this one converted consumer does not use it.

The independent build gate is `tools/translation/verify_selector0_native_strips.py`. It reconstructs visual columns from the production map oracle and independently decodes collision columns from original arcade descriptor/metatile data. It verifies asset hashes/sizes, stable maps, overlap package identity, all final name words (including palette line, slot, priority, and flips), and collision words. Current source hashes are:

- production compiler: `acf0e17a5a42a8cdc59ef569d797556fcba83aeaed1dd37ba94d280abba180d2`;
- independent verifier: `e4658f9a107a65ceb0489293d49ce8f7f43850c9a95b103d585452d9fbec27bb`.

| Linked product | Bytes | SHA-256 |
|---|---:|---|
| metadata | 552 | `2ea5a78bd192440a1a09dd1999e8e5a089f18e7c072cd241aee8ff078b56cba2` |
| visual-column IDs | 5,888 | `091cb29db81710d1c62f6e67e8f48a6c4dd34aa496df9ed47817d055ff0911fb` |
| visual-column pool (1,520 unique columns) | 194,560 | `8c37ae21e00adcf26d0abca3879ec39fa2a4f3372f75774f2db92e58d9e8face` |
| collision-column IDs | 5,376 | `3443c4d619d5c5d9bbd580a222725231fce1e813a232d29cbf1d815e144e1e1b` |
| collision-column pool (307 unique columns) | 39,296 | `c6d0b998f39482f412915cebbbb3d32bfdbcccdde06c5751c538e2eff874634c` |
| **Total** | **245,672** | individual hashes above |

The metadata spans 46 record slots, with four non-selector-0 slots explicitly invalid; 42 selector-0 records and 46 stable/overlap visual maps are live.

## Assembly implementation and fallback

`apps/rastan-direct/src/tilemap_hooks.s:340` contains one isolated compile-time conditional. The default `RASTAN_PLANE_A_SEL0_NATIVE_STRIPS=1` implementation begins at line 347. It performs:

1. an explicit scene-reseed escape to the legacy producer;
2. retained logical-column and transition-step calculation;
3. live camera logical-top calculation;
4. bounded record metadata and overlap-package selection;
5. O(1) visual and collision strip-ID lookup;
6. 32 visual-word copies with logical 64-row and physical 32-row wrap;
7. 64 collision-word copies into the existing logical collision ring;
8. the unchanged dirty-column mark.

The Build-0573 implementation begins at line 488 and remains compiled as the reseed consumer. With `RASTAN_PLANE_A_SEL0_NATIVE_STRIPS=0`, the public symbol aliases directly to that body, so there is no per-column comparison branch. Both modes assemble; the new mode completes the canonical full link and the old mode also completed an independent full ELF link. No comparison ROM was emitted, so no extra build number was consumed.

The five strip products are declared together beside the existing generated Plane-A data. The Makefile regenerates and verifies them before assembly and propagates the compile-time selector to all family variants.

## Exhaustive production equivalence

The compiler's internal proof and the independent production verifier both pass:

| Proof | Count | Result |
|---|---:|---|
| Selector-0 visual rows + columns | 5,888 products | PASS |
| Linked selector-0 visual columns | 2,944 columns | PASS |
| Selector-0 collision rows + columns | 5,376 products | PASS |
| Linked selector-0 collision columns | 2,688 columns | PASS |
| Stable/overlap visual maps | 46 maps | PASS |
| Overlap/transition maps | 4 maps | PASS |
| Old compile-time mode assembly/full link | 1 mode | PASS |
| New compile-time mode assembly/canonical full link | 1 mode | PASS |

Final visual words are compared, not merely tile codes, so palette selection, VRAM slot, priority, H flip, and V flip are included. Collision is independently decoded from arcade source rather than inferred from visual identity.

## Measured cycles

The established read-only `tools/mame/scripts/rg0018_selector0_cycles.lua` method was reused under the Genesis NTSC driver. Build 0574's linked boundary is `0x0705B0` through the new-path `RTS` at `0x070718`.

| Build | Samples | Minimum | Median | Maximum | Mean |
|---|---:|---:|---:|---:|---:|
| 0573 | 235 | 40,666 | 44,238 | 44,626 | 44,186.127660 |
| 0574 | 182 | 5,608 | 5,610 | 5,998 | 5,621.758242 |

Median improvement is 38,628 cycles, 87.3186%, or **7.8856x**. The implementation is substantially below the Build-0573 median and its 5,610 median is below the mandatory 6,000-cycle stop threshold. It misses the optional 2,500-4,500 architecture target class by 1,110 cycles; likely contributors are the complete 64-word collision copy, strided 32-word visual copy, wrap checks per visual word, and preserved transition bookkeeping. No unrelated optimization was added to chase the estimate.

Raw measurements remain in `/tmp/promt0172_selector0_build0574/selector0_cycles.tsv`; this is transient measurement output, not project documentation or a production input.

## VDP payload and regression gates

The new path marks the same `fg_col_dirty` bit and leaves `fg_col_gather` and `vdp_commit_fg_columns_if_dirty` untouched. `verify_bg_a_incremental_background.py` passes the 32-row projection, dirty gather, and 32-word column DMA contract. Therefore Plane-A horizontal payload remains **32 words / 64 bytes before and after**; combined A+B horizontal planning remains 128 bytes. No new VBlank transfer exists.

Passed evidence includes:

- selector-0 production visual/collision/transition equivalence;
- selector-0 segment-hoist reference proof (163,840 coordinate cases and 934,928 descriptor/context cases);
- selector-1/2 equivalence (1,869,856 visual and 1,869,856 descriptor/context cases, with 4,096 residency cases);
- scene-fill/pan/retained-map verification;
- transition-retention gate;
- collision/visual semantic independence;
- native PC080SN metatile and Plane-B record gates;
- palette-family validation with Test 2.0 SHA-256 `4339688ebe07bc121d5108d464f57b320a6628f4c36cdd71a95cfe5ea8c964cf`;
- canonical gate, boot guard, gameplay-entry gate, selector relocation, final-life transition, Round-1 completion semantics, and complete family verification.

The older `build0310_epoch_gate.lua` phase-epoch sweep remains a non-fatal warning: its second case expects record 3 -> package 8, while the current nine-epoch Test-2.0 compiler maps record 3 -> package 9. The current `BUILD0311_TRANSITION_GATE` passes all nine stable epochs. This stale expectation is neither hidden nor attributed to selector-0 strips.

## Emulator evidence

### Genesis NTSC MAME

- Canonical gate: PASS.
- Gameplay-entry gate: PASS through 240 post-entry control frames; valid fixed Plane B and record-0 Plane A installs; zero address, bus, or illegal-instruction exceptions; zero crash-handler entries; valid stack.
- Mandatory 30-second run: 1,798 frames; its title/frontend execution and VDP-write summary matches Build 0573 (101,330 live VDP writes and no C-window writes in both summaries).
- Targeted gameplay/cycle run: 182 selector-0 horizontal publications completed with no MAME exception.

Automated MAME is supporting evidence only and is not gameplay acceptance.

### BlastEm

Not used as validation, per Tighe's correction that this work should use MAME. One preliminary boot-only launch occurred before that correction; it did not automate gameplay and its result is discarded from acceptance evidence. All reported gameplay entry, horizontal exercise, exception checks, and cycle measurements are from Genesis NTSC MAME.

## ROM size and retained legacy data

- Build 0573: 4,443,832 bytes.
- Build 0574: 4,673,208 bytes.
- Exact ROM increase: **229,376 bytes**.
- New linked strip products: **245,672 bytes**.
- Existing legacy level-realization data still linked: **1,771,010 bytes** (unchanged PROMT-ID-0170/0171 accounting).

The ROM delta is smaller than the new product total because the linked image/layout already had alignment slack; it is not a claim that some strip assets are absent. Coverage advanced exactly `0x38000`, from `0x43CEB8` to `0x474EB8`. The Makefile's declared canonical coverage delta was correspondingly updated from `0xC3000` to `0xFB000`; mapper and header are unchanged.

The legacy authored descriptor visuals, broad metatile index, metatile records, pan maps, row maps, package support, selector-0 fallback, and scene-reseed support cannot yet be deleted. Selectors 1/2, vertical/retained publication, and scene reseed still consume them. This intentional coexistence is why Build 0574 is not an X3 candidate.

## Build 0574 family

All members are 4,673,208 bytes and inherit the intentional over-4-MiB limitation.

| Artifact | SHA-256 |
|---|---|
| `dist/rastan-direct/rastan_direct_video_test_build_0574.bin` | `3e86564a5e37184eba81f0ae1c5b7b74fa39b65757bb6d52ea7233ab7ddfb32e` |
| `dist/rastan-direct/rastan_direct_video_test_build_0574_d.bin` | `9f6801293b04792fe3bf1bdadd1641cd1d7d90100da12cef0f04e7574ba2b1a9` |
| `dist/rastan-direct/rastan_direct_video_test_build_0574_s.bin` | `b54ba02632e3082fe856f6abb46b0907aa7ad889ccc398f61ca3cb5e6e46165b` |
| `dist/rastan-direct/rastan_direct_video_test_build_0574_do.bin` | `908f166f42bbb89ec3c625a541a99c521be8a763a29b0df0a7d85dda0df21199` |
| `dist/rastan-direct/rastan_direct_video_test_build_0574_c.bin` | `212674173f35038e5670c71fcf01975e0a5cd1214e2747f6151c219b66c1a36c` |
| `dist/rastan-direct/rastan_direct_video_test_build_0574_full_hud.bin` | `a550aa5c597a4400a6b0e92b7d9bb5f199497a92ac2b70c31edae9dea34fff52` |
| `dist/rastan-direct/rastan_direct_video_test_build_0574_invincible.bin` | `c5d3bbf13bbe4b8f92440b309f86ab05e24e1b52bcffa60ca481d7311552e8a5` |

Counter after publication: 574.

## Scope preservation

- Test 2.0 changes: NONE.
- Palette Composer changes: NONE.
- Audio changes: NONE.
- Selector-1/2 changes: NONE.
- Retained-row changes: NONE.
- Scene-reseed algorithm changes: NONE; it explicitly uses the legacy selector-0 body.
- Plane-B changes: NONE.
- Mapper/header changes: NONE.
- Push: NONE.

## Exact next migration recommendation

Convert the ordinary R1/R2 Plane-A selector-1/2 vertical producer to production native row IDs/pools, while retaining the current publication decision, collision ring, physical staging, dirty rows, and VBlank DMA. Add the same independent production equivalence and compile-time fallback discipline. Do not combine that task with retained/no-publication rows or scene reseed. After selector-1/2 acceptance, convert retained/no-publication materialization as a separate consumer, then scene reseed; only after all consumers are native should obsolete descriptor/metatile/pan/row assets and fallback code be retired and a below-4-MiB X3-capable build attempted.

Gameplay acceptance: **AWAITING TIGHE AFTER HARDWARE-CAPABLE MIGRATION BUILD**.

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0172
