# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0223

## Phase 0

Started at a44709b7 on rastan-direct-proposal, counter 583, with 96 porcelain entries. INFRASTRUCTURE. KF-068 (video hardware surface) and KF-079 (shared vertical viewport input) are CONFIRMED and HIGH rediscovery-hazard context. This work uses the existing semantic and scroll models. DEF-004 supplies offline conversion context only. OPEN-006 gains evidence. No applicable closed issue or contradiction. The canonical palette registry was consulted and will remain untouched.

## NEXT ACTION

Recover the actual tile usage IDs at the saved live-49 combined terrain peak, preserve the complete bank-10 fixture line and source pen mapping, and save the test fixture.

## Checkpoint A — saved

`cave_palette_fixture.json` uses `r3s1_combined_tile_color_audit/record_49.json#/sample_peaks/genesis_combined`. Ordinary seed 46, live cursor 49, A/B scroll (1392,125)/(696,125), A/B publications 155/78. This is cave-only, with 56,071 exposed B pixels and before waterfall activation. Its progression row 1 targets bank 9. Visible bank 10 remains at its Round 3 base. There are 209 A and 415 B visible source uses. Their whole opaque tile color sets are required even if a pen is clipped in this pose. The saved matched pixels have 26 arcade colors and 19 normalized Genesis words.

The protected fixture is the source-derived normalized bank-10 row at identity pen indexes on L2. It models arcade color intent with the existing Layer B ownership, separate from the Build 0583 runtime CRAM state. Exact A has 84 colliding uses. Protected B has 339 colliding uses. For example, `B/10F0/00A` source pens 5 and 6 are distinct arcade colors `$2080/$28C0` but protected slots 5 and 6 both contain `$0420`. That is already a certificate of fixture infeasibility. Search will preserve L2 and look for the best bounded diagnostic candidate for the unprotected A assignments.

## NEXT ACTION

Implement the exact pass, bounded foreground substitution and independent checker. Carry the protected collision certificate into the result.

## Checkpoint B — saved

**Full fixture proven infeasible under the protected fixture row and identity pen mappings.** This is independent of search width. The fixed B example in Checkpoint A requires six colors and has five after quantization. Altering an A tile, making a different L3 palette, or moving an A tile onto a matching word of L2 leaves that conflict intact. This certificate applies to the static offline fixture. The supplied bank-10 normalization is the arcade-authoritative cave target for this test. `palette_hooks.s` separately maps the ongoing Round-3 progression writer for bank 9 to L2, so this test does not establish what Build 0583 stages for the cave.

### Solver

The exact pass tries unchanged normalized words. An eligible tile can reuse entries already on the fully protected L2. Everything else must fit one writable L3. Its exact candidate uses 14 distinct L3 words, within the hardware slot count, yet fails the 84 A distinctions and 339 B distinctions. The hard floor is the count of original distinct opaque arcade colors in each whole indexed tile.

The substitution pass enforces every distinct in-tile pair in its writable subset. It works on stable original color identities. It only shares two mutually compatible source colors when needed to fit the slots and their pairwise perceptual distance is within the search limit. It also chooses distinct actual Genesis words for the remaining groups. The existing project RGB conversions and CIEDE2000 supply the provisional cost. A completed 0217 perceptual reference was unavailable. The cost prioritizes visible-pixel-weighted squared error, prefers normalized words, and penalizes reversals of material CIE L* ordering. All allowed colors are valid Genesis CRAM words.

The deterministic search keeps 24 candidate groupings per merge depth, 48 word assignments per step and 16 nearest word choices per group. The 15.0 ΔE00 cluster limit exhausted its bounded search. The 16.0 limit found a foreground candidate. Substitutions are limited to 22.0 ΔE00 to the original arcade color. No global optimum is claimed.

### Foreground diagnostic candidate

All 209 A uses fit on L3 and retain their full opaque color count. Their 18 different original source colors occupy 15 different words. Three pairs share words across tiles where the source colors do not coexist. All 415 B uses reference the frozen L2. No B pen or entry changed. The independent checker rejects the overall candidate. **It is a foreground proof, with the protected background conflicts still present.**

| Line and index order | CRAM words |
| --- | --- |
| L2, 0–15, protected | `0000 0000 0604 0680 0420 0420 0420 0660 0440 0640 0A08 0606 0404 0404 0A48 0A88` |
| L3, 0–15, diagnostic | `0000 0022 0420 0422 0622 0640 0642 0644 0664 0844 0860 0862 0880 0A64 0A86 0AA6` |

A's visible-pixel-weighted mean ΔE00 is 7.686, compared with 7.691 under normalized quantization. Peak error over all mapped A tile pens is 16.485. The lightness ranking of original `$20C4/$30C6` reverses, from L* 19.69/22.83 to 29.08/18.97. No other compared A pair with at least 3.0 original L* separation reverses or collapses. Fixed B's weighted mean remains 6.453 and its inherited contrast losses remain present. These measures describe the diagnostic palette independently of the rejected overall hardware-color constraint verdict.

### Checker and reproduction

The checker reads the fixture and the result separately. It derives conflicts from original pen words and the actual destination CRAM words. It verifies one allowed line per usage, complete source pen maps, index-0 transparency, opaque black, nonzero opaque destination indices, protected words and pen positions, and 9-bit CRAM words. The duplicate-word regression fails even though the two opaque destination indices differ. A control with different words passes. Small in-memory controls also passed the exact and substitution branches of the solver.

Run from the repository root:

```bash
audit_dir=analysis/graphics_optimizer/r3s1_regional_color_analysis
python3 tools/graphics_optimizer/build_r3s1_cave_palette_fixture.py
python3 tools/graphics_optimizer/solve_terrain_palette.py "$audit_dir/cave_palette_fixture.json" "$audit_dir/cave_palette_result.json"
python3 tools/graphics_optimizer/check_terrain_palette.py --regression "$audit_dir/palette_checker_regression.json"
python3 tools/graphics_optimizer/check_terrain_palette.py "$audit_dir/cave_palette_fixture.json" "$audit_dir/cave_palette_result.json"
```

The last command returns exit 1 for the saved cave candidate. It verifies 209 A and 76 B uses, with 339 B violations, all distinctness failures. The fixture asserts the clipped A and exposed B source-entry sets and exposed B pixel count against the matched source witness. Regeneration under a different Python hash seed preserved the fixture and result byte-for-byte. `git diff --check` passed.

Only one static viewport was solved. Future cases with animation need a supported trajectory constraint and checker. The initial solver admits exact reuse on L2 and substitutes only on writable L3. It does not evaluate arbitrary alternate protected-line policies. The test has no relevant animated pens, and all palette and tile values remain offline proposals. No ROM, runtime or visual acceptance is claimed.

## Repository and issue impact

Start/end a44709b7 on rastan-direct-proposal, counter 583. Worktree entries 96 → 100. Added the fixture builder, solver, independent checker, three JSON artifacts and this report, and appended AGENTS_LOG.md. Uncommitted. Authored profiles, the palette registry, production sources and build artifacts were untouched.

OPEN-006 gains the protected-background constraint evidence. No issue opened or closed. Waterfall pattern reduction remains deferred. KNOWN_FINDINGS Option A. The result is an offline constraint and implementation finding, with no runtime mechanism change. The native policy §9 review covered source tile/palette semantics and the existing Layer B ownership. No change to gameplay, VBlank or native VDP/SAT ownership. Chip-specific production tails removed: NONE. Transitional compatibility changes: NONE. Production changes: NONE. Build produced: NO. No push.

## NEXT ACTION

Extend the verified solver to additional cave viewport states in a separate task. Carry forward the fixed-L2 collision certificate and preserve the existing hard requirements.
