# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0229

# Andy — R3-S1 collision obstruction investigation (analysis only, no build)

Written for: Tighe (review) and Cody (potential follow-up). Investigation only — no production
source, spec, ROM, build, or counter change; no push. The original arcade program is authoritative.

## 0. Phase 0 / baseline

Branch `rastan-direct-proposal`, HEAD `a44709b7`. Build counter 583; accepted artifact
`dist/rastan-direct/rastan_direct_video_test_build_0583_*.bin`. Source consumed (read-only):
`apps/rastan-direct/src/tilemap_hooks.s`, `.../fg_tile_cache.s`,
`tools/translation/compile_pc080sn_genesis.py`, `build/regions/maincpu.bin`,
`build/pc080sn_boundary/*`, prior collision docs (Build 0159 selector/rebase, Build 0378 third-chain,
Build 0421 collision/visual semantic audit, Build 0169 ground-contact). No Cody / palette / audio
files touched. This advances the existing collision thread (OPEN-017 family); no issue status changed.

## 1. Human-verified defect (restated)

Build 0583, Round 3 Stage 1: Layer A and Layer B display; Rastan cannot progress beyond the first
segment; an apparent collision obstruction blocks forward progression. Tighe's hypothesis — a missed
coordinate or collision-map offset in the arcade→Genesis translation — is treated here as a
hypothesis to test, not a diagnosis.

## 2. Original arcade collision semantics (authoritative)

Gameplay collision is a **separate 64×64 word ring** at arcade WRAM `0x0010DE00`
(mapped Genesis `0x00FF1E00`), independent of the PC080SN visual planes (Build 0421 audit;
Build 0159 rebase site table). It is **not** read from name RAM or a rendered tile code.

- **Lookup:** `collision_map_lookup_53a2e` (`0x053A2E`) converts a requested world point plus the
  foreground scroll at `A5+0x10AE` (X) / `A5+0x10B0` (Y) into a ring address in `A0`; player/actor
  routines read the word and usually mask the low seven bits (property). Cell address =
  `0xFF1E00 + row*128 + col*2` (verified in Build 0378: world `0x0121,0x0025`, scroll `0x015F,0x0026`
  → row 63, col 58, `0xFF3DF4`).
- **Producers:** the arcade base-map producers `0x0559B2` / `0x055A14` select the collision word from
  each metatile's collision field at descriptor offset `+0x20` (with the `0x00FF` uniform-value form at
  `+0x22`) and write the ring. `collision_map_surface_postprocess_5a29c` (`0x05A29C`) →
  `collision_map_surface_mark_5a2ee` (`0x05A2EE`) may overwrite a few collision words afterward.
- **Record model:** `0x452A8` proves a physical round owns 23 stage records. Rounds are records
  0–22 (R1), 23–45 (R2), **46–68 (R3)**. A record is a 64×64 collision map = one ring width.
  The active record is the progression counter `A5+0x013E`; the round owner is stage index `A5+0x1242`.
- **Per-record selector** `decode_record_selector` (`STREAM 0x50F6B` indexed by `SEED 0x50EE0[record]`)
  ∈ {0,1,2}: 0 = horizontal, 1 = vertical (rope/climb, transposed), 2 = reserved.

## 3. Genesis translation (what actually runs for R3-S1)

Native gameplay realization lives in `tilemap_hooks.s`
(`genesistan_hook_tilemap_plane_a_selector0_native`) + `fg_tile_cache.s`. Offline data is compiled by
`compile_pc080sn_genesis.py` into `build/pc080sn_boundary/selector0_native_*`. Two runtime paths:

- **Selector-0 native strip** (records `< FG_SEL0_STRIP_RECORDS = 69`): per-record metadata selects a
  compressed *collision map id*; the publisher streams that record's 64-row collision column into the
  ring at `0xFF1E00 + col*2` as each column **enters** (`tilemap_hooks.s:442–461`).
- **Selector-1/2 row path** (the 7 vertical records): separate row-based tables; such records carry
  `0xFFFF` metadata sentinels in the strip path and bail.

Entering ring column = `((A5+0x10CC)&0xF)*4 + ((A5+0x10CA)&3)` masked to 6 bits
(`tilemap_hooks.s:353–363`) — the arcade's own PC080SN strip-walk indices. The publisher and the
arcade lookup therefore derive the column origin from the **same** arcade scroll/strip state.

## 4. Source-backed comparison — findings

All four checks below were computed from `build/regions/maincpu.bin` and the committed
`build/pc080sn_boundary/*` using the generator's own decode.

**F1 — R3-S1 is entirely selector-0 (same class as the working R1 records).**
Selectors for records 46–61 are all `0`. The only selector-1 records in the game are {17, 21, 43, 44,
65, 66, 67}; none are in R3-S1. So R3-S1 uses the identical path proven to work in R1/R2 — no
transpose, no vertical special-case.

**F2 — the decoded R3-S1 collision maps are authentic, non-degenerate terrain.**
Decoding `record_map(record, selector=0)` for records 46–61 (arcade descriptor collision channel
`+0x20/+0x22`, identical code to R1/R2) yields plausible terrain: record 46 has a left wall (cols 0–3),
a ceiling (rows 0–15), a floor (rows 40–63) and a raised block at the right (cols 56–63, rows 32–39);
record 47 is a descending ramp (property-4 diagonal); records 60/61/68 are coherent castle/boss
geometry. **None are empty, uniformly solid, or stale-duplicated.** The property values are arcade
collision words, not visual tile codes.

**F3 — the runtime strip metadata for R3-S1 is valid (publisher is active, not bailing).**
`selector0_native_strip_metadata.bin` records 46–61 each carry a real visual id (= record) and a real
collision-map id (42–57), with **no `0xFFFF` sentinel**. Only the selector-1 records (17/21/43/44/
65/66/67) are sentinels. So the selector-0 publisher runs for every R3-S1 record and streams the
authentic collision column — it does not fall through to a legacy/empty path.

**F4 — the reseed / scene-fill schedule matches the arcade exactly for R3-S1.**
`fg_boundary_advance_segment` arms a per-record reseed bitmap (masks LO/HI/R3 over record bands
[0,32)/[32,64)/[64,96)) at records **{16, 22, 39, 45, 62, 68}**. The source `scene_reinit` set is
**{0,16,22,23,39,45,46,62,68}**; the difference {0,23,46} is exactly the three round-entry records,
handled by the round-entry path, not the incremental mask. **R3-S1 (46–61) correctly contains no
intermediate scene re-init** — it is one continuous horizontal scene entered at record 46 (via the
record-45 reseed) and advancing 47…61 incrementally, with its transition armed at record 61→62. The
mask is not a round/record conflation; it is byte-correct.

### Consequence

The offline/native collision data path for R3-S1 is **sound**: correct selector, authentic terrain,
valid metadata, correct scene-fill scheduling, and a ring column origin that is coordinate-consistent
with the arcade lookup by construction (same scroll `0x10AE/0x10B0`, same strip indices
`0x10CA/0x10CC`). **No static collision-map offset, wrong record selection, or round-specific
coordinate transform was found in the translation.** The suspected "missed offset during translation"
is not present in the data/selection path.

## 5. Exact suspected mismatch — classification

This is **D (reframe): the confirmed-clean half is the offline native collision pipeline; the
remaining cause is runtime STATE at the stuck position, which static analysis cannot settle alone.**
No single confirmed defect is established. The obstruction must lie in one of the runtime mechanisms
below, each of which is round-agnostic in *code* but state-dependent at runtime, so only a capture of
R3-S1's live state can select among them. Ranked by likelihood given the evidence:

1. **Ring population vs. camera scroll at the stuck point (leading).** The selector-0 publisher writes
   only the **entering** column (`tilemap_hooks.s:363,442`). If, in R3-S1, the FG camera does not
   advance (so new columns never "enter") or the initial ring rebuild on R3 entry did not seed all 64
   columns, the lookup reads stale/not-yet-published cells — presenting as a wall. The
   **direct-entry vs. natural-progression** path is the key variable here (see §8): a stage-direct
   R3-S1 ROM enters record 46 without the record-45 reseed that natural progression uses, which can
   change whether `plane_a_initial_ring_rebuild_active` seeded the full ring.
2. **Vertical probe row / Y-scroll bias.** Build 0378 showed the analogous R1 "obstruction" was an
   **arcade-correct** head-probe rejecting a legitimately solid cell. R3-S1 record 46 has a genuine
   raised block (cols 56–63, rows 32–39) and a full ceiling (rows 0–15). If the vertical scroll
   (`0x10B0`) → probe-row mapping is biased, the player-probe can read a solid row where open space is
   expected — or the terrain is simply authentic and requires a jump. This must be excluded before
   declaring a bug.
3. **Post-process collision marks** (`0x05A29C/0x05A2EE`) overwriting ring cells — arcade-owned,
   round-agnostic code, lower likelihood, but it mutates the ring after the base map and should be
   confirmed inert at the stuck cell.

## 6. Source-backed evidence summary

| Claim | Evidence | Verdict |
|---|---|---|
| R3-S1 records 46–61 selector-0 | `decode_record_selector` over `maincpu.bin`; only {17,21,43,44,65,66,67} are sel-1 | CONFIRMED |
| R3-S1 collision = authentic terrain | `record_map(r,0)` decode of arcade `+0x20/+0x22` channel, records 46–61 | CONFIRMED |
| Native publisher active for R3-S1 | `selector0_native_strip_metadata.bin` [46..61] valid ids, no sentinel | CONFIRMED |
| Reseed schedule correct for R3-S1 | mask records {16,22,39,45,62,68} == source `scene_reinit` minus round entries | CONFIRMED |
| Ring origin ↔ lookup coordinate-consistent | publisher col from `0x10CA/0x10CC`; lookup `0x53A2E` from `0x10AE/0x10B0` | CONFIRMED (by construction) |
| A specific runtime collision mismatch at the stuck cell | — | UNPROVEN (needs §7 capture) |

## 7. Recommended minimal correction / next step

**No correction is established, and none should be implemented yet** (the obstruction is not localized
to a confirmed site). The smallest targeted diagnostic — not a broad trace campaign, one bounded
capture reusing the existing `states/traces/build0378_third_chain_diagnostic/` and
`build0169_ground_contact_alignment` harnesses on **GENESIS NTSC MAME** at the exact stuck R3-S1
state — must record:

- `A5+0x013E` (active record), `fg_boundary_active_record`, `fg_boundary_active_package`;
- player X/Y, player state, FG scroll `A5+0x10AE/0x10B0`, strip `A5+0x10CA/0x10CC`;
- the ring address returned by `collision_map_lookup_53a2e` for the player front/feet/head probes, and
  the ring word at that address;
- whether the test ROM was **direct-entry** (`build_subround_variant.py`) or **natural progression**.

Discriminator: if the ring word at the probe equals the §4/F2 authentic terrain for that record and
column → the ring is correct and the cause is probe/vertical-scroll (hypothesis 2, possibly
arcade-correct terrain). If it differs → the cause is runtime publication/scroll (hypothesis 1), and
the capture localizes which column failed to publish. This single capture selects the fix owner.

## 8. Potential impact on previously working stages

Any change to the selector-0 publisher, the ring origin, the reseed mask, or the arcade lookup is
**shared by R1/R2** (same code path, F1–F4). R1 phase-2 and R2 are accepted-working; a fix must be
regressed against them. The offline collision tables are generated for all 69 records together, so a
generator change cannot be R3-only without an explicit record gate — avoid one.

## 9. Recommended gameplay verification procedure (for a later corrected build)

On **GENESIS NTSC MAME** (`genesis`, USA/NTSC — not `megadriv`): (a) natural progression R1→R2→R3
confirming R1/R2 unaffected and R3-S1 traverses past record 46→47→…→61 into R3-S2; (b) the
`build_subround_variant.py` direct R3-S1 ROM traverses identically; (c) re-run the §7 capture to show
the stuck cell now reads the authentic word; (d) ORIGINAL ARCADE MAME `rastan` as the ground-truth
reference for the same record-46/47 traversal.

## 10. Remaining uncertainties

- Whether Tighe's Build 0583 test was direct-entry or natural progression (changes the entry seed
  path; §5.1, §7).
- Whether the camera actually scrolls in R3-S1 at the stuck point (not statically determinable).
- Whether record 46's raised block / ceiling is authentic terrain requiring a jump (would make the
  "obstruction" arcade-correct, as in Build 0378) vs. a probe-row bias.
- The post-process marks (`0x5A2EE`) behavior at the stuck cell (not captured here).

## 11. Cody handoff

**None authorized yet.** Per the task's STOP boundary, the next action is to present this evidence to
Tighe and run the §7 diagnostic. A Cody implementation handoff is appropriate only after the capture
localizes the cause to a specific site; it would then be scoped to that site with an R1/R2 regression
requirement (§8). Do not implement a speculative offset fix: the offline data path is proven clean.

## 12. Architecture compliance

CONFIRMED. Analysis only — no source/spec/tool/ROM/build/counter edit, no push. Evidence is static
decode of the authoritative arcade `maincpu.bin` + committed generated tables + existing docs; the
arcade program remains the reference. Did not modify Cody/palette/audio work, the collision code, the
generator, or any numbered artifact.

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0229
