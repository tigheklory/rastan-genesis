# 0325 independent actor palette and publication qualification

## Phase 0 and scope

Branch `rastan-direct-proposal`, HEAD `eae76815`, counter 0607. Classification EXTENDING. CONFIRMED KF-069 distinguishes display-time bank selection from the producer state. CONFIRMED KF-105, KF-106 and KF-107 describe the retained encounter, firepit rock and falling-water component relationships. CONFIRMED KF-108 and high-hazard KF-109 require caller, record type, marker and visibility context before assigning an appearance to a shared template. KF-109 supersedes the older R6 type-$09 absence statement. No applicable deferred candidate or confirmed or strong contradiction was found. OPEN-006 and OPEN-024 remain open, with no closed issue affected.

The working 0322 HTML, JSON, PNG, generator, renderer, verification and historical coverage files are preserved with hashes in `analysis/graphics_optimizer/cody_pc090oj_census/historical_0322/`. The historical 0320 archive remains separate. Only original arcade ROM and disassembly, Ghidra exports and deterministic offline decoding were used for conclusions.

## Boss bank and timing

The affected yellow/cyan renderings were created by pairing the actor's static template selector with the stock round initializer for bank $4F. That initializer is genuine ROM data. The normal boss's publication uses the separate bank-$4F writer. The producer and display ordering supplies the missing relationship.

1. $0452DA classifies the record modulo 23. Remainders 16 and above set the high sprite-control bits to $80 at $045306 and set the castle path. A terminal record also calls $04449E and selects the boss slot publisher. Embedded attribute nibble $F consequently selects physical bank $4F.
2. $03BA20 sources 32 rows via $03BA88 and converts the 0RGB words from $04FD02 in working RAM. $045DC4 copies 64 words per enabled pass to the region beginning at $200600. Bank $4F is the last 16 words in that region. The stock bank-$4F row contains $0FF0 in pens 9–15.
3. $04449E/$0453A8 sets active memory and loads the starting selector while setting Y=$0180. This creates a parked boss record. $042220 waits out the 128-count initializer before entering the placement arms for R1–R6. The placement arms set actual coordinates and converge at $042332, which arms A5+$026E and sets actor state $10. This update happens in the interrupt's later game-state dispatch, after that interrupt's palette and sprite service. The direct $03A818 publisher is on the completion branch guarded by $0469E8. It requires a nonzero battle state and does not bypass the entrance ordering.
4. At the next eligible IRQ, $03A03A calls $041F30. $041F46 runs $047004 before dispatching to $045DFA at $041F54. $047004 selects one 15-word row at $04708C plus (round−1)×30 and uses the phased channel LUT at $046F84. It writes opaque pens 1–15 to $2009E2–$2009FE in CLCS xBGR555. Pen 0 is left untouched. Phase 0 writes zero opaque color words. $046ED2 advances the phase after eight update ticks. At phase 7 the writer clears its enable and still writes the final row once. The following boss update paths use the held palette.
5. The stock row and constructor selectors remain available as initializer resources. The normal palette and the genuine fade are separate bindings with publication evidence. The original ordering makes the stock palette paired with the placed opening body an unsupported gameplay appearance.

| Affected resource | Source disposition |
|---|---|
| R1 selector $00 | Parked seed at construction. Eligible after placement with the writer's phase. State-zero precheck in $04CE6C returns without replacing the pose. Normal movement later goes through $046E56 and companions. |
| R2 selector $D6 | Parked seed, then eligible entrance pose with $047004 valuation. Reached again through the normal blue-armored update of $04D278. |
| R3 selector $24 | Parked seed, then eligible entrance pose. The normal state cycle and its held palette follow via $04DA1A. |
| R4 selector $E0 | Parked seed, then eligible entrance pose. The same selector also belongs to the held-palette movement cycle around $04DD36. |
| R5 body and type $11 | The five auxiliary records and primary become publishable after $04236A/$042380 place them. The palette phases during state zero are preserved. The initial state-2 boundary at $046E80 sets a body selector from $046E9C. The five component counters in $04DFF8 have not reached their update trigger, so the structural selectors remain $89. Clock-row conditions are recorded with the assembled views. |
| R6 $66 / type $18 $82 / type $19 $7C | Retain the template evidence separately. The yellow/cyan views reflect the initializer association. The first joint normal-domain assembly is qualified as described below. The full mixed head/component-facing timeline during phase zero has not been reconstructed as a visual sequence. |

The other existing bank-$4F boss components now carry the same classification rather than per-actor recoloring. Outside the boss fix, the gallery explicitly labels the source-qualified rope, falling-water and firepit rock publications as conditional. Falling-water $8A/$8C still depend on $89/$8B. The firepit rock $F6 retains $F7. Existing enemy, pickup, fire, death and effect resources with incomplete synchronization remain browsable with an unresolved publication label. The task did not establish a separate palette-transition fault in those assets.

## Marker $46 floor spears

The apparent color difference comes from the actual early graphics replacement and overlaps. It is not a switch between palette word sets. The source-backed encounter branch $04AFAE selects $04B0B4 at phase 5, after the preceding slot-clear checks. $04B0D4 clears A5+$0448, $04B0E0 seeds base $0266, and $04B106 calls $0461B4 with state $1D, selector $75, the existing flame anchor plus (200,16) and marker address $10FB70. $04B10A installs $46 at that address. The alternative scanned activation uses $041362 to store the matched pointer and set the initial wait. $041A48 requires the live byte to match actor +$0D before placing the actor, selecting $75 and immediately dispatching the state. $043C6A and $043C82 belong to the separate $6C/$6D reassignment route. Its fragmented evidence now has its own unresolved entry.

The full $75 program at $03E239 seeds two identical five-entry groups, using $0234 in bank $3D and $0266/$0267 in bank $3C. The seed's pieces overlap around the actor anchor. The first $76 output at $03E262 goes through $03C830 and separates the columns by X offsets −8 and −24. $03C89A writes $0A0D to slot 0 and $0A0E to slot 5 at R3-S1 cursors below $3F. The inherited generic offline position helper reversed those two replacements. It was bypassed locally by the independent census decoder, preserving shared tools. The remaining entries retain graphics and attributes. Zero Y offsets in the table park subordinate entries at $0180. The columns keep the seed's bank nibbles. The Round 3 palette rows for $3C and $3D are at $050162 and $0501C2. The audited seed-to-position path contains no palette write.

$0442BA counts down and $04430C switches to $76. The direct $46 route waits one initial update, uses an 8-count first dwell plus its slot-dependent offset where applicable, progresses through rows 0–31 at $03CE30, pauses for two counts at full extension, and retracts through rows 31–0. The JSON preserves 65 ordered source states by phase and row, including the seed and the repeated apex row. Pixel-identical rows group in the gallery and retain their original order metadata. $04415A checks the live marker outside the Y=$01D8–$01E7 exception. On mismatch the cursor and parent route choose retain/rebuild, replace with a flame or clear. This static sequence is conditioned on the encounter and retained marker and uses graphics relative to the actor anchor. Viewport clipping can remove individual pieces.

## Joint dragon and R5 projectile

- R6 $042340 first sets the anchor and repeats the primary through the three adjacent records with the overlapping forward copy at $03A2D0. $0423F4 applies templates $17–$1A, starting at A5+$0648. The publisher at $045DFA visits $0648/$0688/$06C8/$0708 in order, with 10/20/20/20 piece budgets. After fade, $04E37E starts state 2 and primes the head timer and component counters. At the first full active update, $04E4F2 reads shared phase 0, $04E7C6 copies the primary anchor and facing to types $18/$19, and $04E69C reads the facing-specific tail pair from $04EAC6 or $04EADA. The wing remains at $7C. The type-$18 counter starts at 1 and the head/table evaluation gives the joint sequence of selectors $66/$76/$7C/$30. The complete witness is shown in both permitted player-relative facings. Each part keeps its own compositor mode 2, position, flips and pen bank. Held phase 7 applies to bank $4F and the fourth slot retains its separate source bank where its compositor selects it. Later synchronized motions and attack transitions remain open.
- R5 type $05 reaching the Y threshold $00E9 at $042D02 takes $0447F0/$0448B2, which sets +$08=$FF and +$09=1. The caller then sets the high bit of +$3D. $042ABC increments +$08 to zero before $042B7C indexes the 16-step byte table at $042BB8. There are 12 distinct selector values, $C2–$CD, on that route, at six ticks per step after the first. The actor returns to mode 1 and retires when the counter reaches 16. A normal collision dispatch without the high bit branches to the clear path. The same sprite control and per-piece attributes determine the retirement palette. These twelve programs are newly joined in the census.

## Decompilation and coverage

The Ghidra export run used a scratch copy of World Rev 1 and the established `RastanDecompileSelected.java` workflow. It yielded 14 exports, 12 new durable raw files and two retained prior exports. Added verified C for the $046EAC entrance cadence, $04E4F2 head/shared-phase writer, the sprite-control selection prefix at $0452DA, the $042B7C expiry state and the mode-0 position/cap publication branch of $03C830. The routine tracker gained three complete internal ranges and one partial entry. The older Ghidra head join remained 9,804/33,274 unique bytes because those entries are internal to its original inventory.

| Subsystem | Historical span accounting | Expanded identified unique coverage |
|---|---:|---:|
| Enemy AI | 370 / 370 | 738 / 1,810 |
| Boss logic | 614 / 614 | 1,154 / 2,462 |
| PC090OJ compositor | 632 / 6,060 | 668 / 5,632 |

These denominators cover identified executable bytes, not entire subsystems. The supplement unions the legacy Ghidra classifications with source-proven internal ranges, excludes explicit ROM tables, and separates raw-only, reconstructed and unresolved intervals. PC090OJ's old span-sum denominator includes overlaps. Its unique Ghidra base is 5,376 bytes, with 256 additional code bytes in this pass. Full-subsystem executable totals remain unknown. The original 0322 totals and their measurement convention are preserved.

## Counts and verification

| Census measure | 0322 | 0325 |
|---|---:|---:|
| Subrounds | 18 | 18 |
| Compositor addresses indexed | 692 | 692 |
| Linked / unresolved | 507 / 185 | 519 / 173 |
| Assembled resources | 1,379 | 1,416 |
| Palette assignments / graphics-palette bindings | 126 / 7,849 | 154 / 7,912 |
| Gallery source references, including holds, facings, palette samples and aliases | 24,457 | 24,586 |
| Rows with a gallery / with stage evidence | 67 / 64 | 67 / 64 |

Thumbnail selection ranks evidence first: normal, conditional, transient, initializer, unresolved. Within a class it prefers complete assemblies, then greater component coverage and stable identity. It uses no color score or selector rank. The expanded detailed cards keep initializer and live appearances distinguishable and label their status. The original stage matrix, filters, ROM swatches and embedded images remain available.

```bash
python3 tools/graphics_optimizer/verify_cody_pc090oj_census.py
python3 tools/analysis/build_gamewide_coverage.py
python3 tools/analysis/check_gamewide_decompilation_coverage.py
python3 tools/analysis/build_cody_pc090oj_publication_coverage.py
```

The verifier rebuilds from the same five approved source files, checks 1,813 embedded PNGs and 154 palette assignments, rejects initializer-only palettes for qualified boss witnesses, checks the complete representative selection, cross-checks ordered dragon ownership against the ROM offset table and checks the 65 spear rows and cap placement. Deterministic regeneration, archive hashes, JavaScript syntax, the game-wide accounting guard and isolated C syntax checks passed. The actor and fidelity guard diagnostics match the previous checkpoint apart from row totals. I inspected the generated contact sheet and selected embedded gallery images offline, including the overlapped seed and separated floor-spear columns. All prior variant keys for 54 galleries outside the corrected boss and spear domains were preserved. The 18 subrounds and all compositor-table rows match 0322. Browser verification is pending because Windows Chrome could not launch through WSL and a Linux browser was unavailable.

## Next investigation

Extend the Round 6 witness from the first state-2 publication through the head table rollover, independent wing clock and tail palette override at $04E6EC–$04E7B2. Then follow the remaining boss death/attack transitions. The unresolved addresses include 146 terminated ordinary programs, 13 context-dependent special programs, 12 table-tail or unknown controls and two over the audited piece budget. The 47 direct presentation entries from $03B930 remain deferred.

Build produced NO. ROM path N/A. Root cause confirmed YES for the census boss palette mismatch and the floor-spear cap geometry. Fix implemented YES in the offline census. No unrelated changes YES. No native semantic cut, chip-tail retirement or implementation review applies. USER MUST VERIFY the visual census. OPEN-006 and OPEN-024 remain open. No closed issues affected. KNOWN_FINDINGS Option B proposes the shared boss bank-$4F interrupt ordering and the $75-to-$76 bank retention as durable findings. No registry edit, commit or push.
