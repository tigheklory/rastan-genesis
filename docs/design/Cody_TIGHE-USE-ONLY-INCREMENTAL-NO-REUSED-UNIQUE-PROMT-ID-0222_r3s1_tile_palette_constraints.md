# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0222

## Phase 0

Started at a44709b7 on rastan-direct-proposal, counter 583, with 94 worktree entries. INFRASTRUCTURE. KF-068 (video hardware surface, CONFIRMED, HIGH) supplies the semantic boundary. KF-079 (shared vertical viewport source, CONFIRMED, HIGH) supplies context for inherited visibility. The extraction reuses these models. DEF-004 is context for offline conversion only and confers no palette authority. OPEN-006 is evidence context. No closed issue or contradiction. Consulted the canonical palette registry. No decision changes.

## NEXT ACTION

Join source pattern pens to each palette-qualified use, preserving Layer B opacity and animation trajectories before assigning region and transition applicability.

## Completed checkpoint

The extractor reads original packed PC080SN pixels and the existing palette, backing map, strip and 0216 footprint evidence. It publishes a read-only constraint corpus for all backing records 46–61 and the audited B descriptors. Arcade code and ROM data are the authority. Source-map renders were used only to inspect which decoded patterns form the fire pits.

| Identity or qualification | Count |
| --- | ---: |
| Exact indexed 8×8 patterns, deduplicated by packed bytes | 2,172 |
| Distinct native uses by layer, exact pattern and bank | 3,224 |
| Source uses by layer, arcade tile code and bank | 3,227 |
| A / B source uses | 1,191 / 2,036 |
| Source uses with opaque pixels | 3,214 |
| Source uses visible in at least one saved witness | 2,319 |
| Distinct saved camera/residency geometries joined | 1,718 |
| Source uses with a within-tile base quantization collision | 954 |
| Source uses with a collision in at least one audited state | 1,009 |

Flip attributes stay on placements. They preserve the opaque color set and do not produce another constraint. Distinct arcade tile codes with byte-identical patterns share native pattern identity. The source identities remain addressable for checking placements.

### Opaque color counts

This distribution is over all 3,227 source uses at initializer colors. Layer B bank 9 initializes black and has separate **live row 0–7 distributions** in the JSON. These initialized black uses do not represent sunset demand. Live bank-9 rows contain up to nine distinct colors in a tile. The JSON also reports mode-8 and mode-9 distributions per written or retained phase.

| Distinct opaque colors | Arcade | Normal Genesis quantization |
| ---: | ---: | ---: |
| 0 | 13 | 13 |
| 1 | 1,202 | 1,206 |
| 2 | 42 | 90 |
| 3 | 180 | 306 |
| 4 | 416 | 624 |
| 5 | 498 | 538 |
| 6 | 480 | 273 |
| 7 | 260 | 79 |
| 8 | 48 | 26 |
| 9 | 45 | 35 |
| 10 | 41 | 36 |
| 11 | 2 | 1 |

Every palette constraint names the pens that coexist in one tile and the pairs that have distinct source colors per state. Its cross-state pair union is applicable when retaining one mapping through all those states. Ordinary tiles need distinct assigned color values for those pairs in the applicable state, even where ordinary quantization collapses them. For example, A tile `$00BD` bank 7 uses pens 9–13. Arcade colors `$108A/$1888` both quantize to `$0224`, so the five-color source tile quantizes to four. The extractor records the loss. It makes no replacement color decision.

Layer A pen 0 is transparent. Layer B is opaque, and the audited B strips reference no source pen 0. Actual opaque black remains in the opaque palette constraint, including bank-9 initialization and nonzero A pens. It needs a nonzero native tile index where rendered. The 13 zero-opaque-color A source uses carry placement and transparency evidence only.

### Fire, waterfall and protected entries

- The **16** Layer A bank-22 uses with codes `$093A–$0949` form the fire-pit artwork in records 54–56. They have 5–10 distinct initializer arcade colors per tile. The bank-22 use of blank `$0020` is outside the exception. The corpus marks fire eligibility for the later four-opaque-color exception and includes each applicable sparse mode-8 row with retained words.
- **286** Layer A uses from the record-51/52 waterfall bank families actually consume mode-9 pen 14 and/or 15. Banks 5, 27, 28 and 29 retain the four source phases and the last written words after stop. For example, `A/026D/01D` consumes both animated pens and has 29 transparent pixels. The qualification identifies entry consumption and backing geography. The source audit governs the live gate and retained row.
- R1-S1 animated waterfall indices are an external preservation requirement. The prompt specifies L2, while the checked-in `.L59_water` helper explicitly writes staged L3 pens 14/15. The live R1-S1 line mapping was outside this extraction. The JSON preserves the requested rule and this source discrepancy. Layer B's existing protected Line 2 ownership remains in effect. L2/L3 is recorded as the eventual terrain pool objective.

## Reproduction, format and verification

Run `python3 tools/graphics_optimizer/extract_r3s1_tile_constraints.py` from the repository root with the existing audit inputs, original ROM regions, and NumPy. It writes `analysis/graphics_optimizer/r3s1_regional_color_analysis/tile_color_constraints.json`. The output references prior audit data for full trajectories, phase gates, region definitions and source placements.

- `patterns` maps indexed tile SHA-256 to the pen histogram and original arcade tile codes. `uses` maps layer/code/bank to its pattern, pen set, visibility summary, flip options, source placement example and exception flags. `palette_constraints` resolves the per-state XBGR555 and Genesis colors, counts, distinctness pairs, collisions and opaque black pens.
- `source_regions` and `source_transition_candidate` encode A backing geography. `conservative_descriptor_groups` joins B's audited descriptor residency envelopes. `saved_witness_groups` means at least one opaque pixel of that use survives clipping and Layer A occlusion in a saved pose assigned to the group. B has no such visible uses at live 54–55. A missing witness leaves the conservative source applicability in place. The corpus does not exhaust every input path, determine progressive palette changes, or test two-line packing feasibility.
- Cross-checked all pattern pen histograms against the saved source audits and independently decoded representative packed nibble data and Round-3 palette words. Confirmed the `$00BD` collision, `$026D` waterfall indices, `$093A` fire pixels, `$0020` transparent blank and B bank-9 solid pen-14 tile. Re-runs under different Python hash seeds produced identical JSON SHA-256 `684e488cf1158db46217df89cbb59d81621ab4b0cfaa19b1e3e729c12926ffc3`. No gameplay trace.

## Issue and architecture impact

OPEN-006 gains offline constraint evidence. No issue opened or closed. Waterfall pattern reduction remains deferred. KNOWN_FINDINGS Option A applies because this is infrastructure derived from existing arcade findings. The §9 review covered source PC080SN tile identity, palette semantics and viewport ownership. No change to arcade gameplay, frame progression or VBlank ownership. Chip-specific production tails removed: NONE. Transitional compatibility changes: NONE. Production changes: NONE. Build produced: NO. No push.

Ended at a44709b7 on rastan-direct-proposal, counter 583, with 96 porcelain entries. The new JSON lives under an already-untracked audit directory. Task changes are uncommitted.

## NEXT ACTION

Develop and validate a small two-line terrain palette-packing solver using the cave region as the initial test case. That is a separate task.
