# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0194

## R3-S1 Layer A arcade color audit

Stage 1 handoff after 0196. Scope is records 46–61 and PC080SN Layer A only.

| Work | Status |
| --- | --- |
| Prior 0190 and 0193 evidence inventory | Andy's 0190 corpus located. No named 0193 checkpoint found in the project search. |
| Arcade palette initialization | Natural entry and paid READY full-bright route verified. |
| Mode 8 and mode 9 | Writer bodies, sources and the Round 3 script arms verified. The mode-9 stop retains the last phase. |
| Records 46–61 | All 16 backing maps, 627 conditional viewport witnesses, color bounds and phase data saved. No extra tile requirement identified in the checked encounter paths. |

## Source checkpoint

- Arcade `$03BA04` points the startup loader at `$4EAF6`. The round-indexed table at `$59C9A` also lists that address for Round 1. Its third pointer at `$59CA2` is `$4F15A`. These are different times and roles, not conflicting ROM locations.
- Three routines use the indexed table. `$59CB2` stages separate brightness-limited channels. `$59D20` stages packed words and explicitly reloads D1 from each source word. `$59C54` does not reload D1 before isolating red at `$59C7C`. The original ROM bytes agree with the Ghidra disassembly. Neither the pointer nor a full-color preview is evidence that every intermediate publisher emits the same RGB.
- The existing `$045D7C` C lift and `$03A2D0` copy direction prove that the working palette is copied **to** CLCS. Andy 0190's per-bank colors describe nominal ROM values. Their exact runtime writer and timing must be established independently.
- Natural round advance increments the round byte at `$03A878`, calls the full-bright `$59D20` at `$03A890`, then arms the low-bank publisher at `$03A896`. Human READY also calls it at `$03A73C`. With A5 at `$10C000`, the publisher's A5+`$1600` is the same `$10D600` buffer. Round 3's stream is 480 words (30 banks) before the `$FFFF` at `$4F51A`. All backing-map banks observed in 0190 fall in that range.
- `$041F40` calls `$059882`, which calls two writers gated by A5+`$12EE`. Round 3 mode 8 targets bank `$16` from `$59B1A`. Its identified Round 3 arm is cursor 64, scroll step ≥6, latch `$0264`, and the successful `$45D10` check before `$04AC38`. Cursor 64 is outside S1. Its table is saved for reference because S1 records 54–56 use the bank. Those backing maps alone cannot establish active mode 8.
- The original compare at `$04AB74` is cursor `$33` (51). The `$04ADAA` arm requires scroll step ≥9 and a clear `$0260` latch, and writes mode 9 at `$04ADC8`. The Round 3 dispatcher also gates on A5+`$10B8` ≥160. The C corpus previously filed that arm under cursor 9. It now records cursor 51 and the mode store. The larger dispatcher remains partial.
- Mode 9 does four writes per update from `$59B7A`, to banks `$05,$1B,$1C,$1D`, with source row offsets 0/3/2/1. It changes only indexes 14/15. At starting tick zero, bank `$05` index 14 emits `$08CC,$06AA,$0488,$06AA` in source 0RGB, eight ticks per phase. Index 15 reverses the bright/dark phases. Other bank phases are saved in JSON. Cursor 54's `$04AD68` and cursor 58's `$04ACC6` stop mode writes without immediately repainting the bank. A bank's last written phase can persist on a later map.
- Checked possible overlapping palette destinations. The Round 3 `$059DE8` progression call targets bank `$09`. Only record 56 lists that bank, and it has no nonzero pixels in its backing map. This is an overlap check only. `$051190` writes banks 3/4 but the timer arm at `$05113A` requires cursor 116–131. The separate `$05988C` destinations at `$59950` are outside the audited bank set.

## Durable C and verification

New reconstructed C functions are `$059D20` (full-bright staging), `$059882` (dispatch), `$059962` (mode 8), and `$0599B2` (mode 9). The existing `$059AD4` lift supplies sparse write/keep semantics. Function coverage and the generated gamewide coverage views were refreshed. The four new functions pass a C11 syntax check with warnings treated as errors. Static evidence uses the existing Ghidra export and original ROM. No emulator trace was needed for the findings above.

Existing decoder reused is `tools/graphics_optimizer/analyze_graphics.py` with its selector-aware arcade map decoder and ROM conversion helpers. The new audit driver was required to emit per-record index counts, cell provenance, saved writer trajectories and incremental swatches. It writes its own directory and leaves the 0190 corpus alone.

## Saved data

Run `python3 tools/graphics_optimizer/audit_r3s1_layer_a.py`, optionally followed by individual record numbers. Each JSON file is published atomically after decoding its record. The swatch table updates alongside each file. Results are in `analysis/graphics_optimizer/r3s1_layer_a_color_audit/`.

| Record | Unique arcade base colors | Unique quantized base colors |
| --- | ---: | ---: |
| 46 | 14 | 12 |
| 47 | 12 | 10 |
| 48 | 18 | 14 |
| 49 | 18 | 14 |
| 50 | 18 | 14 |
| 51 | 23 | 19 |
| 52 | 32 | 28 |
| 53 | 11 | 11 |
| 54 | 36 | 26 |
| 55 | 34 | 26 |
| 56 | 33 | 27 |
| 57 | 6 | 5 |
| 58 | 9 | 7 |
| 59 | 28 | 25 |
| 60 | 9 | 7 |
| 61 | 14 | 13 |

All 16 records use selector 0. The regenerated code, bank, flip and pattern-hash tuples match Andy 0190 for each record. Counts use nonzero pixel indices only. Mode-9 affected indices occur in the backing maps of 51–52. Their distinct color counts do not change across the four phases, although the colors assigned to individual indices do. Mode-8 affected indices occur in 54–56. Phase colors are excluded from the base totals. Full-map placements, source offsets and raw pattern hashes support later viewport reconstruction, including clipping partially visible tiles from the original pattern data.

## Open evidence at the end of 0194

All sixteen record outputs are complete for the backed descriptor maps and the proven base publisher. They remain partial for live gameplay color requirements. A descriptor map alone cannot prove when its cells are resident, which neighbors remain during scrolling, or whether a hazard's later Layer A name writer adds indices that were absent from that map. No exact simultaneous viewport count or blanket fire/water classification is claimed.

The candidate surface marker at `$05A334` writes code `$25C7` in bank 0. Its sole call chain enters through `$05A29C`, whose `$05A2A6` guard requires live selector 1. There is no such selector in records 46–61, including the adjoining R3-S2 entry record 62. This producer does not add colors to the normal S1 scroll path.

## 0194 handoff (resumed by 0195)

Resume at the cursor 50–54 interval. Follow the retained selector-0 publication call at `$055950` into `$055968` and the camera updates that advance A5+`$013E/$10CC`. Reconstruct which cells from backing maps 50–54 can share a viewport when mode 9 arms and stops. Then finish the scripted Layer A name-RAM writer inventory using the existing Ghidra C-window exports, excluding the already checked `$05A334` route. Add any R3-S1-reachable tile/bank uses to the same schema. Keep later Layer B and sprite work out of this checkpoint.

## 0195 continuation checkpoint — strip publication

- Original arcade `$0557BA` is the X-right worker despite the misleading axis labels in an older C lift. Once A5+`$10B8` reaches 160, selector 0 accumulates pixel motion and publishes one column on its bit-3 boundary through `$055822 → $055948 → $055950 → $055968`.
- `$055818` targets Layer A at `$C08000 + 16×group + 4×subcolumn`. `$055968` invokes `$0559B2` sixteen times. Each inner call writes four attribute/code pairs one row apart, so exactly one full 64-row column changes. All other name cells remain resident.
- `$055954/$0558A2` advance the subcolumn, advance/rebuild all sixteen source descriptors every four columns, and increment the group. Group 16 resets the group and advances the source record cursor. The cursor identifies the incoming descriptor page. It is not the sole owner of the visible terrain.
- The X-left worker at `$055854` changes the camera and decreases A5+`$10B8` without republishing any column or rewinding the descriptor cursor. Rightward recovery before the threshold moves the camera over those retained columns. The viewport model must carry both publication frontier and current camera position.

### Saved viewport results

- `$0503DC` seeds all 64 columns from record 46, so the seed returns with incoming cursor 47. `$0504FA` indexes `$050850 + 47×12` and loads raw X/Y = 0/0, X/Y accumulators = 0/256, and player coordinates `$20/$C8`. `$05053A` seeds the horizontal subpixel accumulator to 8. In a one-pixel forward reference sequence the first gameplay column is published at X travel 161 and the second at 168.
- The replay tracks each physical column's last writer from the seed forward. At cursor 51, group 9, subcolumn 0, columns 0–35 are from record 51 and 36–63 still come from 50. Record 51's first mode-9-affected source column is 40. Neither resident owner supplies an affected index at the earliest arm gate, regardless of Y or retreat. That changes once the incoming waterfall columns are published.
- By cursor 54, group 0, record 53 owns all 64 columns. Neither a viewport crop nor reversal of that camera can reveal overwritten record-52 columns. The palette can retain the final mode-9 phase after the disable store even when no pixels consume it. The exported modes preserve separate base and phase alternatives.
- Example conditional witness at cursor 52, group 9, subcolumn 0, X=3000 and Y=192: records 51 and 52 coexist in the view. Mode-9 entries in banks `$05/$1B` are visible. Each of the four phases uses 18 distinct Genesis-quantized colors at that pose. At cursor 52, group 0, X=2552 and Y=192, the Genesis count is 17/17/16/17 across phases. These are pixel-clipped counts at stated poses. They do not establish that player/collision logic can reach every pose.
- All 16 JSON records and the swatch report now have a separate `live_layer_a` viewport section. The 627 witnesses include alternate horizontal camera positions without rewinding residency and several Y slices around the animation interval. The sampler independently checked all 65,536 saved attr/tile pairs against the ROM pointer expression. Run `python3 tools/graphics_optimizer/audit_r3s1_layer_a_viewports.py` to regenerate the new sections without rerunning the backing-map audit.
- New C lifts, syntax-checked and reflected in coverage metadata: `$055948`, `$055968`, and `$0558A2`. The existing `$0559B2` reconstruction now includes both name-word stores alongside its collision store.
- Dynamic-writer checks completed in this pass: `$046790 → $045248` itself initializes A4-relative actor fields and returns. The constructor does not write Layer A. Its downstream actor updates still need destination classification. The six literal call sites for `$0563A6` resolve to item/bonus and presentation paths: `$05603C/$056066` write Layer B addresses, `$0561F8/$056220` are Stage Clear states 10/12, `$0574FC` is End Round, and `$05A4CE` is the frontend composition called from `$03AB58`. They do not add a normal R3-S1 Layer A tile requirement. Do not re-audit these direct sites.

## 0195 handoff (resumed by 0196)

Finish the computed Layer A writer inventory at the post-construction actor updates from the R3 wrapper `$04AE62`. The `$046790/$045248` constructor, the six direct `$0563A6` sites and the surface-marker route are already checked. Separately, replace the conditional pose set with a camera-reachability envelope grounded in the movement/collision callers. Start from `$051880` and `$0539BA` and follow delivery of A5+`$10D8/$10DA` to `$055650`; test the envelope first around cursors 51–54, then across 46–61. In selector 0 the two ordinary vertical workers change scroll without publishing name rows, so the allowable Y poses can use the same residency model.

## 0196 working checkpoint

- `$051880` and its opposite-direction arm cap the request sent through A5+`$10DC` at four pixels, preserving excess for later. The X request at `$0539BA` sets movement flag 3 and A5+`$10D8`. Direction 2 uses `$053A26`. Y requests use `$0538E2/$05394E` and A5+`$10DA`. The direct scripted writes at `$052930/$052944/$052958/$05296C` also supply four. Existing decompilation axis comments can be misleading. The hardware scroll commits and dispatcher confirm X is `$10AE` and Y is `$10B0`.
- `$051830/$051850` likewise cap the other axis at four in A5+`$10DE`. The downstream request routines gate, split or reduce the requested step before the axis setters. `$055650` reads four direction flags independently and dispatches the two Y workers, then X right and X left. For selector 0 the Y workers update scroll without changing the name ring.

### Conservative simultaneous terrain bound

On the ordinary record-46 seed route, the X move accumulator can range from −4 to 163. Its reverse worker may subtract at zero, and the forward recovery worker may add when just below 160. Both recovery and retreat change the position and accumulator equally. Once the threshold is met, forward streaming adds to position and the subpixel counter without increasing the accumulator. After N positive publications, cumulative streaming travel is `8*N + subpixel − 8`, with subpixel 0–7 after the initial publication. Adding the accumulator gives an enclosing X interval `[8*N−12, 8*N+162]`. Before the first publication the enclosing range is −4…163.

The vertical accumulator starts at 256. Selector 0 stops positive raw-Y motion when the pre-step accumulator is ≥256 and stops reverse raw-Y motion below 8. With a four-pixel step, the enclosing accumulator interval is 4…259. The source-space Y offset is therefore −3…252 under the seed route. Origins then add 16 X and 8 Y per the local original-arcade MAME PC080SN driver and Rastan visible area.

The analysis first evaluated cursors 51–54, then all records 46–61. It tests all selector-0 column frontiers, allowing X and Y independently within the ordinary bounds. A second calculation allows every camera origin in the 64×64 ring for those same residency states, including a complete-record seed. A 320×240 rectangle intersects at most 41×31 tiles, so both calculations use whole edge tiles even when only a few pixels intersect. Both ignore foreground occlusion and permit palette phases independently of camera timing. Each state counts one phase at a time. The fallback permits restart or unusual camera **poses** without assuming those paths can produce additional name-ring generations.

| Cursor or seed | Ordinary upper bound, arcade / Genesis | All-origin upper bound, arcade / Genesis |
| --- | --- | --- |
| 46 | 14 / 12 | 14 / 12 |
| 47 | 14 / 12 | 14 / 12 |
| 48 | 18 / 14 | 18 / 14 |
| 49 | 18 / 14 | 18 / 14 |
| 50 | 18 / 14 | 18 / 14 |
| 51 | 23 / 19 | 23 / 19 |
| 52 | 32 / 28 | 32 / 28 |
| 53 | 32 / 28 | 32 / 28 |
| 54 | 36 / 26 | 36 / 26 |
| 55 | 36 / 26 | 36 / 26 |
| 56 | 34 / 27 | 34 / 27 |
| 57 | 33 / 27 | 33 / 27 |
| 58 | 9 / 7 | 9 / 7 |
| 59 | 28 / 25 | 30 / 26 |
| 60 | 30 / 26 | 30 / 26 |
| 61 | 14 / 13 | 14 / 13 |

The row keyed by cursor includes the just-completed incoming page. A cursor bound can exceed that record's backing-map count, because the prior record is still resident. All 627 saved pixel-clipped witnesses were checked against the fallback, including each reported mode-9 phase. The complete viewport bounds are reproducible with `python3 tools/graphics_optimizer/audit_r3s1_layer_a_bounds.py`. The new fields in each JSON are `simultaneous_layer_a_bounds` and `additional_scripted_tiles`. The existing map, witness and animation fields remain separate. The swatch report now shows both types of bound.

### Computed Layer A writer disposition

The Round 3 wrapper's downstream paths were checked by destination. No additional Layer A tile, bank or index requirement was identified.

| Path | Original arcade evidence | Layer A disposition |
| --- | --- | --- |
| Materialized marker actors | `$041180 → $040BAA`; state 1D dispatches through `$040E6C → $04415A`; `$040E74` reads the marker pointer through A4+`$0E`. The transform changes A4-relative animation/base and marker state. | Collision marker and actor-record updates. |
| Encounter pointer stores | `$04B106/$04B14E → $0461B4 → $045418`; destinations are actor fields and marker bytes `$10FB70/$10F302` in the collision grid. | No Layer A name destination. |
| Linked part activation | `$04B06C → $043F52 → $0447F0/$0448B2`; A4 advances in 64-byte actor records and initializes impact/retirement state. | No Layer A name destination. |
| Light/contact branch | `$04B160 → $041BEE` stores a pointer value in the A5+`$1282` table. `$040EDE/$040F52` update animation/registration; `$0513A8` consumes the registration through contact-coordinate reads. | Neither a terrain tile nor an additional Layer A palette track. |
| Visible actor sink | `$041DAE/$045DFA` reach the render helper `$03D054` with object destinations including `$D001C8/$D00300/$D00460`. Checked destination only to exclude Layer A. | Outside Layer A. No sprite audit performed. |
| Computed C-window text candidate | `$03C418` derives a Layer A destination from a text table. The call at `$03B700` is inside `$03B6BE`, reached from the `$03AB0C` frontend path. The nearby literal glyph store at `$03D04C` is called from `$03A36A/$03A4EC` in frontend flows. | No R3-S1 terrain addition from these writers. |

The prior six block-writer call sites and surface-marker verdict were carried forward unchanged. Newly reconstructed C covers `$055650`, the camera setters `$0539AE/$053A1A/$0538D6/$053942`, and scripted actor setup entries `$0461B4/$0461CE`. C syntax checks and regenerated coverage passed. Existing Ghidra exports, ROM bytes and the 0195 per-record tools were reused. The new analysis-side bounds driver was needed to evaluate all ring frontiers and conservatively widen the camera. No runtime trace was run.

## NEXT ACTION — Stage 1 handoff

Stage 1 is sufficient for the separate Stage 2 audit. Carry forward the all-origin Layer A bound of **36 distinct arcade colors / 28 Genesis-quantized colors**, evaluated per global palette phase. Keep the witness data for later visibility intersections. The bound is a terrain color count, with no CRAM slot allocation implied. Indirect writers outside the audited encounter routes, non-neighbor ring generations from unusual scene transitions, and exact player-reachable maxima remain unverified. Reopen Layer A only if later evidence identifies such a route or contradicts a bound assumption.
