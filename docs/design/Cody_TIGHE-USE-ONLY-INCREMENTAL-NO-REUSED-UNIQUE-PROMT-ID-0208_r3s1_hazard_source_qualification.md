# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0208

## NEXT ACTION

Resolve the tile and attribute history for the two extra indices of the `$F6` position program across its three candidate object bands. Then qualify `$0D06` markers and the fragmented conditional frames from arcade source.

## First source findings

- `$03C644–$03C65C` chooses the six-coordinate path only in Round 2 or at live cursors 98–99. R3-S1 executes four coordinate writes at `$03C674–$03C682`, followed by a six-entry pointer advance at `$03C6A6`. The prior report's six extra addresses were two indices in each of three candidate bands. No extra index is exposed by `$F6`. `$F7` parks all indices after its four full writes. The hidden attribute and tile words can retain prior occupants.
- The `$041854` Round-3 arm of A5+`$028A` is reachable on the `$0266/$6C/$6D` marker chain. It batch-retires four slots starting at A5+`$0308`. This includes the `$6D` actor in A5+`$03C8` itself, while the paired `$6C` actor in A5+`$0408` is outside the range. The installed state in `$03C8` changes to 15 before the caller returns to `$040BAA`. Thus the `$91` store can be immediately replaced by `$70` on that route and cannot prove a live `$91/$92` sequence there.
- The marker census finds no `$73–$75` in records 46–62, and finds each twice in adjacent backing record 63. The `$04AE74` initializer can install the hunter before the relevant marker exists.

## NEXT ACTION

Check collision marker producers and checkpoint initialization for routes that could make `$0D06` visible inside S1. Verify the surviving `$6C` selector and check when the batch-retirement caller actually leaves a materialized actor in each band.

## SAT residency and selector qualification

`$F7` writes four full entries in bank `$3C`, in tile order `$09F3/$09F5/$09F2/$09F4`. The next byte of its program is `$FF`. The general compositor's `$03C9F6` path writes Y `$0180` to entries 4–9 and leaves their tile/attribute words resident. `$F6` on the R3-S1 branch updates entries 0–3 only. On table step 16 it parks all four. The segment's 50 visible `$09EA` alternatives and its color sets remain valid.

The earlier six addresses represented two zero-based indices per band. The initialization path `$03AD4C` or `$03AD72` seeds every covered entry with attribute `$0000` and blank tile `$0100`. Later full publishes can replace those words. The following are source-decoded last-writer examples. The last full write for a particular run depends on which predecessor actually published before the reset to the rock actor. In every case `$F7` is the last Y writer for the six parked entries.

| Actor band and entry addresses | Prior tile and attribute provenance for indices 4 and 5 |
|---|---|
| A5+`$03C8`, `$D005C0/$D005C8` | Mode-2 `$0224/$68` live uses four entries. A preceding mode-2 forced retirement can leave tiles `$025A/$025B` in `$70/$71` or `$0266/$0267` in `$72/$73`, with word 0 `$000F`. Its `$0266/$6D` continuation self-retires and does not seed `$91` here. |
| A5+`$0408`, `$D00610/$D00618` | The `$67 → $6C` route can seed both entries with tile `$026D` and word 0 `$000C` in `$91`. `$92` keeps those words while it changes coordinates. |
| A5+`$0488`, `$D006B0/$D006B8` | On the `$65 → $69 → $6E` chain, `$09F6` mode-2 selector `$01` seeds `$09F6/$09F8` with word 0 `$000C`. Mode-2 selector `$02` uses the coordinate-only `$03C586`. Mode-2 `$0224/$69` uses four entries and leaves the earlier graphics parked. |

The fixed pair installed at `$04AFAE` assigns `$68` to A5+`$03C8` and `$67` to A5+`$0408`. `$043C86/$043C6E` rearm them as `$6D/$6C`, clearing the old compositor field through `$04103A`. At `$041854`, the `$6D` route retires itself. The call through `$041846/$041850` can write `$91` before state 15 dispatches `$040E0E` in the same update and writes `$70`. The `$6C` route in `$0408` survives that batch and may publish `$91`. Its seed gives eight full entries in banks `$33/$3C`. The `$03C75C` handler repositions those eight in `$92`, with individual `$FF` offsets parking entries. The fragmented composites are the pixel content of those exact programmed tiles on that surviving route. The audit starts the route at live cursor 55, when backing record 55's markers can begin to publish.

Forced retirement goes through `$0448B2` with `+08=$FF` and countdown 1. `$040E0E` advances to counter zero and selects `$70`, then advances through `$71–$73` if time and ownership permit. These are full writes through their respective actor's compositor, using the old graphics base and embedded attributes. The resulting fragments are conditional source displays. The audit places these alternatives from live cursor 55, including the `$041854` batch and the later `$041752` batch at cursor 56. An empty slot or an immediate replacement can prevent any given frame from appearing.

## `$0D06` placement

`$04AE74` waits for four slots to clear and can install the `$73` hunter at `$04AEC8` during S1. The actor is parked in state zero. `$041292/$0412AA/$04145A` require its requested marker before it can materialize. Phase 3 tests the state byte for the slot A5+`$0388` at `$04AEE6`. Any installed `$74/$75` hunters still need their own exact matches.

The collision publisher at `$0559B2/$055A14` copies the high-byte markers from the descriptor columns. All columns in backing 46–62 lack `$73–$75`. Backing record 63 has two of each. The S1 phase-created grid stores at `$04B10A/$04B152` write `$46/$4F`. The similar explicit marker stores in the `$046204` wrapper belong to Round 2. Round-3 checkpoint dispatch `$04533C → $04650E → $0465B2` seeds other hunters, including the `$71/$72` pair, from the checkpoint's live cursor. The checkpoint map seed uses the same descriptor grid, supplies no matching `$73–$75`, and does not directly materialize `$0D06`. That leaves the `$0D06` art as an S2 reference in the entity JSON, outside the S1 atlas cards and counts.

## Results

| Backing record | Live cursor | Eligible sprite colors, 0207 → 0208 | Current sprite colors, 0207 → 0208 |
|---|---:|---:|---:|
| 53 | 54 | 80 → 79 | 61 → 60 |
| 54 | 55 | 81 → 90 | 55 → 65 |
| 55 | 56 | 90 → 90 | 68 → 68 |
| 60 | 61 | 107 → 107 | 53 → 53 |

The global matrix still has 164 normalized Genesis colors. The rebuilt gallery has 696 visible alternatives, from three newly included `$70` alternatives and the exclusion of one S2-only reference card. The saved 0207 atlas remains byte-identical. Non-hazard sprite pixels and saved terrain witnesses compare unchanged.

Added durable C for `$03C636/$03C75C/$041854/$043F52/$04AE74/$04AF0A`. Strict C syntax and the refreshed game-wide coverage guard passed.

Existing project tools reused were the original arcade Ghidra exports, the existing collision-descriptor and sprite census, the compositor decoder, the atlas generator and `tools/mame/scripts/arcade_actor_renderer_verify.lua`. The selector-assisted original arcade MAME run observed cursor 48 at most. It supplied no cursor-56 evidence. The conclusions above use original arcade code and ROM data. No new persistent tracing tool was required.

- [Qualified Color Atlas](../../analysis/graphics_optimizer/r3s1_color_atlas/index.html)
- [Preserved 694-frame 0207 atlas](../../analysis/graphics_optimizer/r3s1_color_atlas/index_0207.html)
- [Chrome hazard contact sheet](../../analysis/graphics_optimizer/r3s1_color_atlas/r3s1-qualified-hazards.png)
- [Updated sprite source routes](../../analysis/graphics_optimizer/r3s1_pc090oj_color_audit/scripted_routes.json)

## NEXT ACTION — after 0208

Begin actor-lifetime work at live cursors 55–56. Establish when the four slots A5+`$0348/$0388/$03C8/$0408` enter and leave the marker, retirement and replacement states around `$041854/$041752 → $040E0E/$04AF1A`. Use that ordering to narrow the conservative retained-color union. Exact per-run historical words in parked SAT entries 4–5 can vary with the previous owner. They cannot affect R3-S1 visibility. Full simultaneous sprite occupancy and CRAM packing remain open.

I visually checked the Chrome contact sheet for the four-entry rock transitions, survived `$6C` sequence and the retirement groups. Chrome also checked all 320 matrix rows across five views and counted 696 cards, 441 unique indexed composites, 472 unique rendered composites and 65 shared physical tile codes. The final atlas reproduced byte-for-byte with different Python hash seeds.
