# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0268

## Phase 0

Branch `rastan-direct-proposal`, HEAD `7240851f`, Build 0585 and counter 585. The 0264–0267 deliverables and append-only log entries were present at entry. The confirmed HIGH KF-068 native video boundary and VBlank findings constrain eventual integration. The confirmed HIGH KF-079 shared live-scroll finding applies to the source-derived terrain views. DEF-004 is deferred context for offline precomputation and CRAM publication. No separate confirmed flame-specific finding governs this color choice. The source timing and ownership come from 0246 and the saved progressive configurations. Classification is INFRASTRUCTURE, offline visual trials. OPEN-006 is context only and remains open. No closed issues touched. No confirmed or strong contradiction.

## Result

**Option B `$04EE` is the recommended visual candidate for both flame systems.** It makes the yellow core visibly paler at native scale, while the darker streaks remain readable. Option A gives a subtler change. Both are mockups for Tighe's approval. No palette value was adopted.

| Trial | Genesis highlight | RGB preview | Change |
|---|---|---|---|
| Baseline | `$00EE` | 255 / 255 / 0 | Existing yellow |
| Option A | `$02EE` | 255 / 255 / 36 | One blue-channel step toward white |
| Option B | `$04EE` | 255 / 255 / 73 | Two blue-channel steps toward white |

The red and green channels are already at their maximum values. The highlight becomes less saturated by adding blue. The trials leave the approved warm word in each phase untouched. No new graphics encoding or bytes are required. [Word and RGB swatches](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/flame_highlight_trials/highlight_swatches.png)

## Ownership and verification

- **Layer A terrain.** In the checked fire configurations, every L3:15 tile consumer is an approved bank-$16 flame. The original arcade mode-8 producer at PC `$059962` and palette writer at PC `$059AD4` continue to control the warm color at L3:14. Initializer, active row 0 and its held valuation use `$006E`. Rows 1 and 2 and their held valuations use `$008E`. L3:15 stays static within the flame scopes. Changing that slot outside its fire ownership would require separate requalification.
- **PC090OJ pit flames.** The same two highlight words work in the approved static sprite ramp with warm `$006E`. The trials replace index 2 in a local preview palette. Existing bank-$30 selectors and their original animation timing remain intact. No final Genesis sprite CRAM slot is assigned, so eventual sprite ownership and any other consumers of the intended destination still need checking. The preview does not recommend rewriting a shared source bank.
- Checked the 16 saved terrain patterns and all 16 eligible sprite composites against the approved indexed payloads and ROM-decoded source masks. Every trial retains pixel positions, indexed bytes, transparency and its existing number of opaque colors. Active and held phases render with their original warm words. No ordinary tile or non-flame word was changed.
- The luminance ratio for warm terrain phase 1 rises from **2.150** to **2.153** and **2.161** for A and B. In the initializer and sprite ramp it rises from **2.746** to **2.749** and **2.759**. Color separation eases slightly as blue increases, while the warm/light structure remains visible. The large solid-yellow regions in the approved two-color terrain look paler, with no added detail. Human review determines whether that balance is desirable. [Approved artwork, original phase constraints and timing](Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0246_r3s1_two_color_flame_optimization.md) · [Trial words, hashes and checks](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/flame_highlight_trials/result.json)

## Comparison sheets

| Sheet | Native | Enlarged |
|---|---|---|
| Layer A assembled terrain flames in all distinct approved valuations | [1×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/flame_highlight_trials/terrain_1x.png) | [2×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/flame_highlight_trials/terrain_2x.png) |
| All 16 pit-flame sprite selectors | [1×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/flame_highlight_trials/sprites_1x.png) | [2×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/flame_highlight_trials/sprites_2x.png) |
| Returning Layer A fire with 0266 exterior ground and 0267 background | [1×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/flame_highlight_trials/exterior_context_1x.png) | |
| Layer A plus pit sprite overlay at the saved marker-anchored pose | [1×](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/flame_highlight_trials/pit_composite_1x.png) | |

The returning-fire view uses the 0267 after-reload pose. Both trial masks cover exactly 17,055 terrain highlight pixels and leave the ground and sunset pixel-identical. The separate combined pit sheet uses 0249's illustrative marker placement and the saved compositor-2 selector `$08`. That scene tests the two ramps together. Its sprite placement and simultaneity are illustrative. [0249 placement qualification](Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0249_r3s1_fire_transition_shared_mapping_resolution.md)

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/graphics_optimizer/mockup_r3s1_flame_highlights.py
```

## Architecture and issue impact

Offline comparison data only. Arcade semantic ownership and timing remain in place. No runtime semantic cut, chip-tail replacement or compatibility component. No edits to prior palette candidates, authored profiles, Palette Composer, production or audio. No ROM build, counter change or push. OPEN-006 remains open for context. No issues opened or closed. KNOWN_FINDINGS Option A applies because the mockups use established source and indexed assets. No runtime or gameplay verification was performed.

## NEXT ACTION

Tighe visually reviews Option B in the native exterior, terrain and sprite sheets. If approved, adopt the single terrain value `$04EE` under existing fire ownership in a separate bounded assignment. Keep the sprite value available until its final palette destination and sharing are established.

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0268
