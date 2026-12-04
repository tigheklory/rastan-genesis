# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0228

## Phase 0

Started at a44709b7 on rastan-direct-proposal, counter 583, with 103 porcelain entries. INFRASTRUCTURE. CONFIRMED, HIGH rediscovery-hazard findings KF-068 (video-hardware surface) and KF-079 (shared vertical viewport authority) supply architectural and scroll context. This audit preserves both. DEF-004 supplies offline conversion context. OPEN-006 receives evidence only. No closed issue or contradiction applies. The canonical palette registry was consulted and is untouched.

## NEXT ACTION

Recover stage-entry seed scope and early midpoint requirements. Replay the 0227 palette and stable mappings before considering changes.

## Source-scope checkpoint

Recovering both rings from the ordinary seed-46 path gives A owner sets 46, 46/47 and 47/48 in the three half-open intervals. B touches descriptors 112–115, 112–116 and 114–118, respectively. The first interval includes the complete initial four-descriptor B seed, not just the exposed columns. All use stable B bank 10. No applicable animated palette trajectory was found.

The unchanged palette has no opaque black on L3. Four new A tiles with black also use foreground shades. On the unchanged L2, original `$6B0E` in three of them has minimum ΔE00 26.66, beyond the existing bounded fitter's 22.0 limit. This demonstrates failure under the inherited perceptual bound. It is not a general hardware infeasibility proof.

The exterior constraints revealed an additional preservation issue in 0227. Source codes `$00CC/$00CD/$00D2` collapse pens 8 and 12 to one native index in the cave. Their brown exterior counterparts require the two indices to remain distinct. New shared early patterns also need to retain separate identities for matching-color cave pens 8/12 and 14/15. Separate native slots may hold the same CRAM word in the cave when the original cave colors match. The indexed pattern can then preserve both identities for a later exterior assignment.

## NEXT ACTION

Test a targeted L2 reassignment on affected patterns using only slots unreferenced by the existing B mappings. Reuse the existing fitter and slot assignment, then verify all five intervals and exterior index separability.

## Completed checkpoint — entry through midpoint 50

| Active scope | Source-art viewport center X | A backing records | B descriptors | Checker A / B passes | A original indexed pixels retained |
| --- | --- | --- | --- | --- | ---: |
| Entry → midpoint 46 | [0, 256), first modeled center 176 | 46 | 112–115 | 228 / 847 | 94.0% |
| Midpoint 46 → 47 | [256, 768) | 46, 47 | 112–116 | 279 / 847 | 94.0% |
| Midpoint 47 → 48 | [768, 1280) | 47, 48 | 114–118 | 304 / 847 | 94.0% |
| Midpoint 48 → 49 | [1280, 1792) | 48, 49 | 116–120 | 291 / 847 | 93.0% |
| Midpoint 49 → 50 | [1792, 2304) | 49, 50 | 118–122 | 250 / 847 | 92.5% |

Weights count original indexed pixels across the source placements in the fixture. The tile counts include transparent-only uses. All B indexed pixels, occupied B palette words and B pen positions stay as in 0227. For entry the full B seed is the original four-descriptor fill at `$0503DC`. The later intervals follow the independent B half-rate motion and publication frontier. The bank-9 progression writer's seed and row events remain represented. Bank 9 is not in use by these B column sets, which use bank 10 base. There is no active mode-9 tile trajectory in this scope.

The extension reuses the existing bounded CIEDE2000 fitter and the existing deterministic slot assignment with allowed-position masks. The original 0227 L3 contents stay fixed. The L2 fit tested ten anchored-color subsets in the affected A uses. Six fits filled unreferenced L2 slots within the existing perceptual bound. The selected result changes **L2 slots 10–14 only** at initial palette preparation:

| L2 slot | 0227 word | Initial-cave word |
| ---: | --- | --- |
| 10 | $0A08 | $0644 |
| 11 | $0606 | $0AA6 |
| 12 | $0404 | $0644 |
| 13 | $0404 | $0422 |
| 14 | $0A48 | $0000 |

Slots 10 and 12 encode two cave pens with the same cave color. They keep separate indices for future exterior colors. Slots 1 and 14 similarly provide separate opaque black indices as required. Transparency still uses index 0. The six prior uses of `$00CC/$00CD/$00D2` across banks 6 and 11 consistently move to L2 in the extended offline result. Their original 0227 assignments remain as archived evidence. The affected L2 tiles reuse two nearby existing B shades where necessary. In these tiles, original `$5A4C` uses `$0A88` and `$3988` uses `$0660`. Other 0227 tile mappings stay unchanged. The updated live-49 regression passes all 624 uses.

**One distinct palette covers all five configurations.** Midpoints 46, 47, 48 and 49 each change zero CRAM entries. Midpoint 50 is the end of the modeled coverage. The result separately names each interval, the shared palette identity, the stable pattern mapping, and future animation ownership. No editor or native-runtime consumer was changed.

Across 1,165 physical source patterns, 46 require one stable reindex and **zero require an extra encoding copy**. The checker verifies all 64 shared cave/exterior hashes retain the necessary separate indices for the exterior's distinct source colors. It does not assign the exterior colors or prove that an exterior palette fits those relationships. Worst A error across all scope pens is 16.401 ΔE00. Placement-weighted means are 8.397, 8.404 and 8.378 for the three new A scopes. No compared foreground lightness pair with at least 3 CIE L* original separation reverses or collapses. These provisional metrics do not replace art review.

## Reproduction and verification

```bash
audit_dir=analysis/graphics_optimizer/r3s1_regional_color_analysis
python3 tools/graphics_optimizer/extend_initial_cave_palette.py
python3 tools/graphics_optimizer/check_terrain_palette.py --progressive "$audit_dir/initial_cave_requirements.json" "$audit_dir/initial_cave_result.json"
python3 tools/graphics_optimizer/check_terrain_palette.py --progressive "$audit_dir/progressive_cave_requirements.json" "$audit_dir/progressive_cave_result.json"
```

The wrapper writes `initial_cave_requirements.json` and `initial_cave_result.json` separately from 0227. Reused the 0227 fixture builder, fitter, slot assignment and checker. The checker now confirms cross-region source-pen separability when the fixture supplies exterior pair evidence. A mutation merged the two identical-looking cave pens of `$00CD`. The ordinary cave color checks still passed, and the independent shared-pattern check correctly rejected the mutation. All five interval checks and the live-49 regression passed. Both new JSONs reproduced byte-for-byte under a different Python hash seed. The original 0227 requirements, shared patterns and solver result reproduced unchanged. The scoped diff check passed.

The source model is the ordinary forward path. These results do not establish runtime switch sequencing, checkpoint or reversal reachability, animated color substitutions, or hardware presentation. No waterfall interval was optimized.

## Repository and issue impact

Start/end a44709b7 on rastan-direct-proposal, counter 583, 103 → 105 porcelain entries. Task changes are uncommitted. Appended AGENTS_LOG.md. OPEN-006 gains offline evidence. No issue opened or closed. Waterfall pattern reduction remains deferred. KNOWN_FINDINGS Option A applies because the findings concern offline encodings and existing source contracts. The §9 review covered source tile identity, indexed representation and palette-writer ownership. Chip-specific production tails removed: NONE. Transitional compatibility changes: NONE. Production changes: NONE. Build produced: NO. No push.

## NEXT ACTION

Add animated palette-trajectory support for the next cave interval approaching the waterfalls. That is a separate task.
