# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0227

## Phase 0

Started at a44709b7 on rastan-direct-proposal, counter 583, with 100 worktree entries. INFRASTRUCTURE. KF-068 (video-hardware surface) and KF-079 (shared vertical viewport source) are CONFIRMED, HIGH rediscovery-hazard context. DEF-004 supplies offline conversion context only. OPEN-006 gains evidence. No applicable closed issue or contradiction. The new human-authored pool supersedes 0223's fixed-value assumption for this prototype. The palette registry was consulted.

## NEXT ACTION

Check exact cave/exterior pattern sharing and published R1-S1 waterfall evidence, then solve the live-49 regression with positional ownership and adjustable colors.

## Shared pattern and animation checkpoint

The 0222 indexed hashes establish **64 shared nonblank physical patterns and 64 identical arcade tile codes** between cave bank-6/11 rock uses in backing 46–52 and brown bank-7 uses in 56–61. Bank 6 alone shares 57. For example, arcade tile `$00BD` has the exact same packed pixels under the cave and exterior bank selections. Saved `shared_cave_exterior_rock_patterns.json`. The exterior counterpart can reuse the cave's eventual encoded indices if a later palette maps its own colors to those same slots. Exterior feasibility is out of scope.

Existing Build-0417 proof goes through the effective hardware state. It records the R1-S1 waterfall change in actual CRAM **L3 pens 14/15**, with all 16 hardware words matching staged L3 at frame 7713. This qualifies the earlier L2 recollection for that tested build. No R3 destination is inferred from it. R3's mode-9 banks 5/27/28/29 retain the audited four phases, activation and stop/hold behavior. Along the chosen ordinary cave approach, the progression writer advances bank 9 while the applicable B bank is stable bank 10. The two fixtures do not use animated pens.

## NEXT ACTION

Build both half-open midpoint scopes from the source maps and B reference frontiers. Solve stable reindexing jointly after checking the two palette domains separately.

## Checkpoint A — corrected live-49 regression

The original 0223 fixture and result are preserved. Its output regenerates byte-for-byte with the legacy policy. The new fixture keeps Layer B as L2 owner and preserves the source-to-destination pen identities. It removes the restrictions on the CRAM words at those indices. The normalized bank-10 words for pens 4, 5 and 6 all start as `$0420`. The solution uses `$0820/$0420/$0620` at those same slots. Only pens 4 and 6 change. Every Layer B pixel index is retained. The independent checker accepts all **209 A and 415 B** live-49 uses using the same shared candidate as the two intervals.

The existing bounded fitter now accepts optional color anchors and a shading preference. The progressive wrapper keeps unique normalized B words as anchors, resolves the collision group, and uses a stronger provisional CIE L* reversal penalty. It uses the existing CIEDE2000 implementation and original arcade RGB and Genesis conversions. For A, color pairs that coexist in a tile cannot share a word. The bounded fit needed the 16 ΔE00 source-color merge pass. A deterministic 15-slot assignment then maximizes preservation of original pixel indices for the chosen words. Blank uses keep pen 0. This proof keeps the existing B line and uses L3 for A. It does not search every possible A placement across the two terrain lines.

## Checkpoint B — two consecutive midpoint configurations

The midpoint coordinate is the unwrapped source-art X of the ordinary forward reference viewport center, including the archived +16 display bias. The intervals are half-open. All A tile uses in each record pair are retained, including seven transparent-only source uses per scope. B uses the auditor's independent half-rate scroll and last-written column owner. It conservatively contributes all rows of each B column touched before A occlusion. This bounds Y within those forward frontiers. It makes no claim about reverse or checkpoint reachability.

| Interval | Source X | A backing owners | Layer B descriptors | B logical columns | Verified uses A / B |
| --- | --- | --- | --- | --- | --- |
| Midpoint 48 → 49 | [1280, 1792) | 48, 49 | 116–120 | 1863–1934 | 291 / 847 |
| Midpoint 49 → 50 | [1792, 2304) | 49, 50 | 118–122 | 1895–1966 | 250 / 847 |

The two independently collected domains require the same 18 original A colors and the same 10 B source colors. Tile-local color constraints were joined to choose a shared encoding. No three-record viewport or three-record residency requirement was added. Both scopes pass with the same 25 used opaque slots, ten on L2 and fifteen on L3. The remaining five L2 opaque indices retain unused normalized words.

At midpoint 49, 1,094 tile uses are retained with stable line, index and color. The scopes release 44 tile uses and introduce three. **No used CRAM slot is released or introduced. No word changes.** The two configurations reuse one palette. The artifact lists retained slots and outgoing and incoming tile IDs explicitly.

| Line | Proposed words, slots 0–15 |
| --- | --- |
| L2 | `0000 0000 0604 0680 0820 0420 0620 0660 0440 0640 0A08 0606 0404 0404 0A48 0A88` |
| L3 | `0000 0A64 0844 0642 0640 0622 0442 0024 0860 0AA6 0A86 0862 0644 0422 0664 0880` |

The joint result covers 1,125 original physical patterns with **zero additional encoding copies**. Thirty-five of those patterns require one stable reindex. It assigns one mapping to each original hash. Forty-one of the 64 verified cave/exterior shared patterns appear in these cave scopes. Their mappings are saved so an exterior configuration can try to retain the same physical encodings. No exterior color assignment was attempted. Cave mappings are stable across these intervals and are inputs for later R3-S1 extension.

### Index and visual metrics

| Scope | A original pen-use indices kept | A original weighted pixels kept | B original indices | A mean / peak ΔE00 | B mean / peak ΔE00 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 48 → 49 | 1,384 / 1,457 | 326,896 / 337,204 | 100% | 7.902 / 15.426 | 6.770 / 12.813 |
| 49 → 50 | 1,145 / 1,219 | 337,406 / 350,708 | 100% | 7.820 / 15.426 | 6.776 / 12.813 |
| Live-49 regression | 1,046 / 1,071 | 20,530 / 20,729 | 100% | 8.592 / 15.426 | 6.932 / 12.813 |

Means for the interval scopes weight covered source placements. The regression weights pixels at the exact clipped pose. No compared co-occurring pair with original separation of at least 3 CIE L* reverses or collapses. The stronger shading preference can increase mean ΔE00. The pale/dark distinction is verified as color separation and ordering within the stated metric, with subjective art approval pending.

## Reproduce and verify

```bash
audit_dir=analysis/graphics_optimizer/r3s1_regional_color_analysis
python3 tools/graphics_optimizer/build_r3s1_cave_progressive_fixtures.py
python3 tools/graphics_optimizer/solve_progressive_terrain_palette.py "$audit_dir/progressive_cave_requirements.json" "$audit_dir/progressive_cave_result.json"
python3 tools/graphics_optimizer/check_terrain_palette.py --progressive "$audit_dir/progressive_cave_requirements.json" "$audit_dir/progressive_cave_result.json"
python3 tools/graphics_optimizer/check_terrain_palette.py --regression "$audit_dir/palette_checker_regression.json"
```

Outputs are `progressive_cave_requirements.json`, `progressive_cave_result.json`, and `shared_cave_exterior_rock_patterns.json` in the audit directory. Fixture builder and progressive solver are new. The existing fitter and checker have additive support. The checker independently verifies each whole-tile opaque count, CRAM validity, transparency, black, positional pins, retained values and identical source-pattern mappings.

Verified all shared hashes against original packed ROM bytes. The existing duplicate-word checker regression still passes. Mutation controls reject an otherwise legal change to a retained L2 word and a change that would force a second encoding of one shared pattern. All three JSON artifacts reproduced byte-for-byte under a different Python hash seed. The unchanged 0223 fixture still regenerates its original rejection under the old policy. No new emulator evidence.

The existing writer, timing, stop/hold and trajectory references are carried in the requirements file. The midpoint hypothesis remains offline. The solver intentionally rejects fixtures with applicable animation until a trajectory-aware implementation can preserve writer ownership and timing. Runtime publication, reversal, checkpoint safety, and any later CRAM reassignment remain outside these two configurations.

## Repository and issue impact

Start/end a44709b7 on rastan-direct-proposal, counter 583, 100 → 103 porcelain entries. Task changes are uncommitted. AGENTS_LOG.md was appended. OPEN-006 gains offline evidence. No issue opened or closed. Waterfall pattern reduction remains deferred. KNOWN_FINDINGS Option A applies. The existing runtime mechanisms were reused as constraints. Section 9 review covered arcade tile identity, palette writer ownership and positional index relationships. No gameplay, frame progression, VBlank or native VDP/SAT implementation changes. Chip-specific production tails removed: NONE. Transitional compatibility changes: NONE. Production changes: NONE. Build produced: NO. No push.

## NEXT ACTION

Review the two consecutive palette configurations, stable indexed mappings and shared rock-pattern evidence before extending the progressive palette model.
