# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0197

Stage 2 has a Layer B source census for all 16 R3-S1 records, a straight-traverse camera reference, and checkpoint seed data. All addresses below are original arcade addresses. Stage 1 Layer A evidence remains in the 0194 report.

## Source and palette ownership

- The R3-S1 records use selector 0. `$050248` maps a checkpoint request through `$05073A` to the seed cursor. `$050294` reads the scene byte at `$0507C5 + seed_cursor`. `$0503A0` selects `$03951C + scene*12`. Two consecutive six-byte descriptors make up each seed-table pair. Each has a full attribute word and a long strip pointer.
- `$0503DC` fills four descriptors, 16 columns each. `$055C2E` binds the attribute and strip. `$055C7A` writes both attribute and tile for each row into Layer B name RAM at `$C00000`, with a 256-byte row stride. The strip word address is `strip + row*32 + subcolumn*2`. After column 15, `$055BEC/$055C14` advance six bytes. After the fourth descriptor, `$055C22` wraps the destination and arms the palette update. The source pointer keeps advancing.
- Original arcade MAME draws PC080SN layer 0 opaque. It decodes pattern `code & $3FFF`, bank `attr & $01FF` and the flip flags in bits 14–15. A referenced index 0 would contribute its CLCS color. The audited normal S1 strips reference 10 indexes in bank 10 and 15 in bank 9. Neither references index 0. See the local `rastan.cpp` and `pc080sn.cpp` snapshot under `docs/reference/mame/rastan/`.
- Andy's 0190 residency data correctly identifies the stored seed pairs. The rendered bank comes from the full nine-bit attribute, so `$000A` is bank 10 and `$0009` is bank 9. Those seed pairs do not represent the entire uninterrupted descriptor stream.
- New-round state `$03A878/$03A890` increments the round and runs full-bright loader `$059D20`. The third pointer in `$059C9A` selects Round 3's `$04F15A` table. Human READY also invokes the loader at `$03A73C`. `$045D7C` publishes four low banks per call from A5+`$1600` to CLCS at `$200000`, then arms the progression writer at `$045D90`. Bank 9's base words start at `$04F27A`. Bank 10's start at `$04F29A`.
- `$051096 → $055650` updates A, then `$05109C → $055AD6` updates B. `$0510A2 → $059DE8` consumes the palette arm in the same gameplay tick. It selects the row byte at `$05E24E + live A5+$013E`. Round 3 selects one lane through `$059EBC`, bank 9 through `$059E8C` and source `$05DD4E` through `$059EC8`. `$059AD4` writes the selected 16 entries directly to CLCS at `$200120–$20013F`. Its general `$FFFF` retain rule is present. All 128 words in the eight Round 3 rows are actual writes. Unarmed ticks hold the last row. The rows are progress-driven, with no independent timer, interpolation, or automatic cycling.
- Bank 9 indexes 0 and 8 have invariant words across all eight progression rows. The other 14 change. Bank 10 retains its Round 3 base during the audited gameplay path. The `$05988C` effect targets banks outside 9/10. Round 3 modes 8/9 target other banks. `$051190` is armed only for live cursors 116–131. The brightness loaders `$059C54/$059CB2` share the round pointer table, but the extant executable xrefs do not place them on the audited live path. The `$059C1E` controller that calls `$059C54` tests A5+`$12FE`, which `$05059E` disables at scene initialization. READY and the $03AE64 clear are scene presentation, with no demonstrated bank-9/10 gameplay fade.
- Direct B name-RAM writers `$05A3AC/$05A442` belong to frontend routes from `$03A304/$03A39A/$03A420`. Other `$05A4DE` square/block publishers in the nearby family are frontend/intermission callers, including `$0574E4` in the End Round state machine. The direct `$03AE64` writer is a scene clear. No additional live R3-S1 B palettes or patterns were identified from these routes. The canonical palette registry was consulted. No decision or native cut was changed.

## Transitions and checkpoints

| Descriptor run | Bank | Original ROM strip addresses | Residency |
| --- | --- | --- | --- |
| 112–127 | 10 | `$01091C`, `$01111C` | Shared background repertoire across the cavern and green-brick passage. There is no separate B palette switch at the Layer A masonry change. |
| 128–144 | 9 | `$01191C`, `$01211C`, `$01291C` | Exterior mountain/sky stream. Descriptor 128 starts at publication 193. Earlier columns remain until the ring overwrites them. |
| 145 | 10 | `$01091C` | The earlier background returns at publication 465 as R3-S1 approaches its exit. Bank 9 stays loaded on progression row 7 along the reference traverse. |

The unit-step, right-only viewport first intersects bank 9 at cursor 53, after 205 B publications. It ceases intersecting bank 10 at cursor 54, after 245 publications. The ring still retains bank 10 until publication 256. At cursor 61 the viewport intersects the returning bank 10 at publication 477. These are background coordinates before Layer A occlusion. The relative timing is saved in `progression.json`. The reference path applies palette rows 1–7 at B publication counts 64 through 448, using live cursors 48, 50, 52, 54, 56, 58 and 60. The initial fill arms row 0. Much of the early palette progression is invisible because the resident background still uses bank 10.

`$055B3C` advances horizontal Layer B scroll at half the Layer A rate with a signed fractional carry. `$055B28/$055B32` copy the resulting Layer A Y register when vertical movement is accepted. `$055BB6` can move the camera left without restoring reclaimed B columns, rolling back the palette, or decrementing the forward subpixel accumulator. Re-crossing the forward threshold with a larger step can alter frontier timing, so the straight-traverse ring bounds do not prove every reverse input's residency. The machine-readable progression carries the ring formula and physical scroll offsets for independent camera poses. The scope of the modeled B viewport is 320×240 pixels, with the MAME source origin shifted by +16 in X and +8 in Y after translating the raw scroll sign.

Checkpoint requests 46–49 map to seed cursor 46; 50–51 map to 50; 52–56 map to 52; 57–61 map to 57. The respective first B descriptors are 112, 120, 124 and 134. The shared 64-column seed rebuild advances the A cursor once before gameplay resumes. The per-record artifacts retain camera tuples, complete seed geometry and the phase selected at the first active cursor (rows 0, 2, 3 and 6 for those four seed groups). Those seed inventories are independent of the uninterrupted traverse. The progression file also records straight-traverse continuation endpoints and palette reloads from seed cursors 50, 52 and 57 for all three retained half-step carry values.

## Census and evidence

| Records | Banks resident over the reference interval | Maximum single-phase viewport bound, arcade / Genesis colors |
| --- | --- | --- |
| 46–52 | 10 | 10 / 8 |
| 53–54 | 9 and 10 | 24 / 21 |
| 55–56 | 9 | 15 / 14 |
| 57 | 9 | 14 / 13 |
| 58–59 | 9 | 15 / 14 |
| 60 | 9 | 15 / 15 |
| 61 | 9 and 10 | 24 / 21 |

The table ranges over all camera origins using whole edge tiles for the recorded reference frontiers. It uses the progression phases applicable on that path and gives an upper bound within those frontiers. Exact pixel-clipped counts are available for saved poses. Backing-ring counts, wider palette phase alternatives, exact duplicate groups, Genesis quantization groups, and unused indexes are in the record JSON. Each count evaluates a single palette phase before any Layer A occlusion.

- Reproduce with `python3 tools/graphics_optimizer/audit_r3s1_layer_b.py`. An optional list of record numbers regenerates individual results. The analyzer reuses the ROM fingerprint, pixel decoder, RGB conversion and atomic output helpers from the Layer A audit.
- Data directory `analysis/graphics_optimizer/r3s1_layer_b_color_audit/` contains `record_46.json` through `record_61.json`, `source_strips.json`, `progression.json`, and `swatches.html`. The strips hold raw name words, source offsets and per-pattern pixel-index counts. A consumer can resolve individual pixel indexes from each pattern's ROM offset and apply tile flips before clipping.
- C corpus adds `raw/00059de8.c` and expands `raw/00055ab4.c` and `raw/00055c4a.c`. Newly covered functions are `$055AD6/$055B28/$055B32/$055BB6`, `$055BEC/$055C14/$055C22/$055C2E`, and `$059DE8/$059E1E/$059E36/$059E50/$059E6C`. The short Y and palette table helpers are integrated in their callers. The previous Layer A/B mislabel and column stride are corrected in the touched decompilation. Existing coverage metadata and generated coverage views were refreshed.
- Verification checked 35 descriptors, 1,311 pattern index histograms, 275 pixel-clipped witnesses and nine checkpoint continuation branches. The analyzer validates the 0190 seed pairs against the ROM and checks each witness against its corresponding whole-tile bound. Verification uses static original arcade code and data. No manual capture or new ROM was needed.

## NEXT ACTION

Stage 3 can start with the Stage 1 selector-0 products and this audit's `progression.json` and `source_strips.json`. Join on a shared camera pose and the separate A and B publication counters. Begin at the first mixed bank window around cursors 53–54 and then the return at 61. Apply Layer A opacity before counting B colors, and apply the selected B bank-9 row once per candidate state. Keep checkpoint seeds and motion-dependent frontier variation explicit. The remaining uncertainty is exact viewport reachability for repeated reversals and camera paths other than the straight traversal after checkpoint seeding. The numeric B stream and palette rows for the documented contexts are saved.
