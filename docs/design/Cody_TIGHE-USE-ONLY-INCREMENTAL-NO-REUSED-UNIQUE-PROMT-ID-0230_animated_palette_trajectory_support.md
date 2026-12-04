# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0230

## Phase 0

Started at a44709b7 on rastan-direct-proposal, counter 583, with 106 porcelain entries. INFRASTRUCTURE. KF-068 (video-hardware surface) and KF-079 (shared scroll source) are CONFIRMED, HIGH rediscovery-hazard context. DEF-004 is offline conversion context. OPEN-006 receives offline evidence only. No contradiction or closed issue. Consulted the palette registry. Andy's 0229 work is out of scope.

## NEXT ACTION

Identify exact representative mode-9 uses and the retained-slot envelope for one saved source pose, then add trajectory contracts to the existing fitter and checker.

## Source checkpoint

In the complete 0228 49–50 scope, every L3 opaque slot is used. L2 has only slot 14 unreferenced by that terminal scope, but earlier black consumers use it. Preserve L2:14 and the whole L2 row for this proof. No 0228-wide palette allocation is implied.

Use the saved combined audit at record 52 case 111, ordinary seed 46. Its A scroll is (2864,173), A publication 339. The decoded foreground exposes `A/0289/01B` and `A/0270/01D`. Both consume pens 9, 14 and 15. Eleven 0228 A uses remain visible. Their actual indexed mappings occupy L3 slots 1–7 and 9–12. The representative tests only the two named newly exposed tiles and retained A, and conservatively preserves B's whole palette. Other waterfall graphics from that pose are outside its capacity claim. The two selected banks have identical trajectories under reversed pen roles.

## NEXT ACTION

Bind the two trajectories to distinct, available entries and use one tile mapping per source hash. Check all live phases and each possible retained stop phase.

## Completed checkpoint

The representative fixture uses source-derived live-52 case 111 and the two decoded Layer A tiles named above. The checker validates both representative tiles plus all eleven co-visible 0228 A uses in the selected pose. The fixture protects the full 0228 L2 row as retained context, including the opaque black at slot 14. The pose has 123 other newly visible A uses outside this proof. No full-viewport or interval allocation claim follows.

The existing progressive solver uses its deterministic slot assignment with separate classes for static colors and animation tracks. A track signature includes its original and normalized initializer and complete ordered phase colors, and belongs to one writer domain. Two sources can share a destination when that signature and their timing domain match. The candidate uses exact normalized source words because those words pass every tested state. Other substitutions remain outside this fixture's value policy. Only L3:14 and L3:15 acquire animation ownership. L3:8 is a separate static slot.

| Source qualified tile | Static source pen 9 | Dynamic source pen 14 | Dynamic source pen 15 |
| --- | --- | --- | --- |
| `A/0289/01B` | L3:8 | L3:15 | L3:14 |
| `A/0270/01D` | L3:8 | L3:14 | L3:15 |

Both tiles map transparent pen 0 to 0. Source pattern hashes and all pen maps are stable. No extra encoding. L3:9 remains static at `$0AA6` even though both animated entries contain the same value during some phases. Earlier 0228 consumers of L3:14/15 are recorded and those entries are eligible here only within the selected representative scope.

| State | L3:14 | L3:15 | Original opaque colors per selected tile |
| --- | --- | --- | ---: |
| Geographical initialization before writer ownership | $0AA6 | $0AA6 | 2 |
| Active phase 0 or stop after it | $0AA6 | $0AA6 | 2 |
| Active phase 1 or stop after it | $0884 | $0CC8 | 3 |
| Active phase 2 or stop after it | $0AA6 | $0AA6 | 2 |
| Active phase 3 or stop after it | $0CC8 | $0884 | 3 |

L3:8 holds static `$0440` throughout. The source itself uses identical colors in phases 0 and 2. Different indices at those phases preserve the two pen identities for phases 1 and 3. Stop retains whichever phase the writer last published. The recorded writer is `$0599B2` with four eight-tick phases, the cursor-51 gated arm, and cursor-54 and cursor-58 stop paths from the audited source. Those fields are preserved as contracts. This offline checker does not emulate gameplay clock advancement or prove when a later geography release can be published.

## Contract and verification

The fixture holds stable source usage IDs and pattern hashes, protected static slots, source-track-to-pen associations, source trajectories and the writer-domain contract. The result keeps initializer palettes, stable destination maps, writer-owned slot assignments and ordered values, and permitted geography writes as separate fields. Active or held writer slots receive no geography writes. This permits later editor or native-stage consumers to read shared data without duplicating graphics or deriving ownership from a color value. No Palette Composer or production implementation was touched.

The independent checker accepted all nine states. Each state independently recomputes the original arcade color count and checks actual CRAM distinctness, valid values and slots, protected colors, transparent/opaque semantical checks and stable indices. It rejected each of these controls:

1. Static pen 9 routed to an animated slot.
2. Two incompatible phase trajectories routed to one destination.
3. A geographical initializer replayed over a held phase.
4. Equal CRAM words during a phase whose source colors are distinct.
5. A phase-specific remap that changes the indexed tile mapping.

Cross-checked all four source tracks' base and phase words directly against their original palette ROM addresses. Both new JSONs were byte-identical under a different Python hash seed. The 0228 requirement and result SHA-256 values remained `b4132c3802c94da748ead605a4abd1ecc298d2bbf5879163ad0fe617e950735b` and `d0997a7383c3759c85476b7bc9d3f186e36a872132a3df97255475b16c8a5b2a`. The independent checker again passed all five initial cave intervals and the live-49 regression.

## Reproduction

```bash
d=analysis/graphics_optimizer/r3s1_regional_color_analysis
python3 tools/graphics_optimizer/build_r3s1_waterfall_fixture.py
python3 tools/graphics_optimizer/verify_r3s1_waterfall_fixture.py
python3 tools/graphics_optimizer/check_terrain_palette.py --trajectory "$d/waterfall_trajectory_fixture.json" "$d/waterfall_trajectory_result.json"
python3 tools/graphics_optimizer/extend_initial_cave_palette.py
python3 tools/graphics_optimizer/check_terrain_palette.py --progressive "$d/initial_cave_requirements.json" "$d/initial_cave_result.json"
```

Current trajectory solving is limited to this style of synchronized, full-write clock domain on a common allowed line for the new uses. Mode 8 sparse retention, bank-9 progression, other clock domains and animation substitution selection need additional work when applicable. The next interval must establish all co-resident tile and animated usages, safe slot release, and retained ownership across its actual poses. Reversal, checkpoints and runtime VBlank remain separate.

## Repository and issue impact

Start/end a44709b7 on rastan-direct-proposal, counter 583, 106 → 109 porcelain entries. Changes are uncommitted. Appended AGENTS_LOG.md. OPEN-006 gains offline evidence. No issue opened or closed. KNOWN_FINDINGS Option A. This is offline tooling for already-established behavior. The §9 review covered source mode-9 ownership and the original semantic animation boundary. Chip-specific production tails removed: NONE. Transitional compatibility changes: NONE. Production changes: NONE. Build produced: NO. No push.

## NEXT ACTION

Apply the verified trajectory-aware solver to the next midpoint-to-midpoint cave configuration approaching the waterfalls.
