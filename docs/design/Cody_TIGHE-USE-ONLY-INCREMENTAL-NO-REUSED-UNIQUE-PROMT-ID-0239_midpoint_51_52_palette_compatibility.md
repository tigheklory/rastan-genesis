# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0239

## Phase 0

HEAD `a44709b7`, branch `rastan-direct-proposal`, counter 585 and 137 porcelain entries. Offline infrastructure. KF-068 (semantic native graphics boundary), KF-079 (shared scroll authority), and DEF-004 (offline palette conversion) apply. OPEN-006 receives offline evidence only. No contradictory finding or palette registry change. OPEN-017 carries the collision work. Tighe verified passage of the original obstruction. The reported tile-pattern and swinging-rope defects are deferred.

## NEXT ACTION

Follow the 0216 midpoint geography and published ring owners through center X [2816,3328), then check the 0222 use constraints against the frozen 0234 words and mappings.

## Result

The frozen 0234 palette covers 1,434 of the 1,454 qualified uses at the existing color-quality limits. It covers every retained use, all of Plane B and all 286 animated waterfall uses. The 20 unresolved uses are the first green-brick artwork in bank `$01`. They fit the hardware color count on L2 only with larger color substitutions. No complete color-compatible extension was accepted.

The test freezes all 0234 CRAM words, established assignments and indexed maps. It carries forward the selected 0234 static color budgets of ΔE00 20 on L2 and 22 on L3, and clear original static lightness ordering for new assignments. The failure below follows from the color-error budgets before the lightness rule is needed. The budgets are quality criteria from the selected fit.

## Requirements and source ownership

| Item | Requirement |
| --- | --- |
| Midpoint interval | Source viewport center X [2816, 3328), 320 pixels across |
| Reference begin | Live cursor 51, A/B X 2640/1320, publications 311/156 |
| Reference end | Live cursor 52, A/B X 3151/1575, publications 374/188 |
| Plane A backing owners | Record 51 columns 12–63 and record 52 columns 0–51, all rows |
| Plane B | Independently published descriptors 122–126, active palette bank `$0A` initializer |
| Bank-9 progression | Original writer stays at row 2 along the sampled sequence. The visible B uses reference bank 10. |
| Terrain uses | 607 A, 847 B. 1,254 retained, 200 incoming, 42 outgoing. All use-count changes are in A. |
| Waterfall | 286 uses, including 115 incoming. L3:14/15 remain leased through the entire interval. |
| Indexed patterns | 109 incoming hashes absent from the 0234 stable encoding table. |

The underlying requirement is the union of original packed pixels in the two independently published column sets along the ordinary seed-46 reference. It keeps whole edge columns and all rows before occlusion. The shared pixel witness verifies that the green-brick demand is on screen. At A X/Y 3151/252 and B X/Y 1575/252, 5,580 bank-1 pixels and 5,062 waterfall-owned pixels coexist with 35,613 visible B bank-10 pixels. All 20 unresolved brick patterns appear in that crop. Tile `A/16E8/001` exposes all ten opaque pens, including opaque black and two green shades. First possible horizontal bank-1 exposure in the reference is A X 3121 (viewport center 3297). The Y witness is admitted by the conservative source envelope. Exact player-input reachability and native switch sequencing were outside this offline test.

The interval lies inside the 0233 reversal-safe seed-46 lease, publications 297–419 inclusive. The original effective `$1D` pair, initialization, four phases, and last-written holds are unchanged. The checkpoint lease bounds for seeds 50 and 52 remain in the requirements. The audit offers neither leased entry for static brick colors. Release remains the existing 0233 event where the applicable retained ring can no longer show waterfall pixels.

## Exact compatibility conflicts

- **L3 cannot represent the 20 brick tiles as frozen.** Each references opaque black source pen 2. L3's only black word is transparent index zero. Entries 14 and 15 belong to the waterfall in this interval, and neither can replace that opaque pen.
- **Eighteen brick tiles need two distinct greens.** Source pens 10 and 12 are arcade `$0180` and `$0280`, which normally quantize to Genesis `$0060` and `$00A0`. Neither word is present in a static slot. L2's closest word to each is `$0680` at index 3, at ΔE00 21.7591 and 18.1778, respectively. Pen 10 has no match within the L2 limit of 20. At 22, the two pens still have only the same one candidate word. They must remain distinct because they coexist. Even dropping the lightness rule, the minimum peak error for a distinct assignment is **25.7916**.
- **The other two tiles, `A/16EC/001` and `A/16FD/001`, still conflict.** At the L2 limit of 20, three distinct pens 1, 8 and 12 share just two eligible words, `$0680` and `$0AA6`. At 22, pens 1, 7, 8 and 12 share only three words. Their count-preserving minimum peak error is **25.3194**.

These are fixed-palette matching bounds for distinct words within each tile. They allow any legal static index on the chosen line and omit lightness ordering. The checker also validated a full 1,454-use hardware-depth-only assignment across all nine states when the static quality limits were removed. The larger color substitutions keep ten distinct colors where required, and the audit excludes them from the compatible result.

## CRAM ownership and verification

- Twenty-six of the preceding 29 occupied opaque entries retain consumers, including both animated entries. The outgoing uses release L3:3, L3:4 and L3:5 under this interval's inventory. Compatible incoming art reuses L3:3. L3:4 and L3:5 are unreferenced by the tested compatible assignments. Their frozen words are `$0640` and `$0442`, and the corresponding unused slots do not solve the lack of opaque black and greens under frozen CRAM.
- L2:14, previously unoccupied, is used as the second `$0000` slot by three incoming cave uses, `A/0435/006` to `A/0437/006`. Keeping this duplicate index preserves exterior separability. No L2 slot is vacant in the compatible mapping. The 64 shared cave/exterior separability checks still pass.
- The 1,434-use compatible subset passed the independent checker for the initializer, four active phases and four holds. All existing mappings remain fixed. Incoming uses of established pattern hashes use the established indices. The JSON records the compatible subset and the blocked uses explicitly. No matched Genesis extension preview was generated because the unchanged palette fails the full color compatibility test.

## Artifacts and reproduction

- [Requirements, pixel witness, source hashes and trajectories](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_51_52_requirements.json)
- [Frozen palette compatibility, consumers and exact matching conflicts](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_51_52_compatibility.json)
- [Reproducible audit](../../tools/graphics_optimizer/audit_r3s1_midpoint_51_52.py)

```sh
python3 tools/graphics_optimizer/audit_r3s1_midpoint_51_52.py
```

## Architecture and issue impact

The review uses the original semantic producers and existing staged CRAM/VBlank publication boundary. No replacement, chip-tail removal, runtime state, or emulation layer is introduced. The arcade retains ownership of progression, camera, animation and palette-writer timing. KNOWN_FINDINGS Option A. OPEN-006 gains offline evidence and remains open. No issue opened or closed. OPEN-017's runtime tile-pattern and swinging-rope work remains deferred. No production, editor, authored profile, audio, ROM or counter changes. No build, commit or push.

## NEXT ACTION

Review the 20 incoming brick patterns and their frozen L2/L3 matching conflicts before authorizing further optimization. The waterfall lease still overlaps the brick entrance. Fire and the deferred runtime tile-pattern and rope issues remain outside this audit.
