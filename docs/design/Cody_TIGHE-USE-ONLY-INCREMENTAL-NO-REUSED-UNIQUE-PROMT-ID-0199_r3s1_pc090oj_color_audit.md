# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0199

Stage 4 working checkpoint for original arcade PC090OJ sprites in R3-S1 records 46–61.

## NEXT ACTION

Read the Stage 3 handoff, then inventory the existing sprite workload and Round 3 encounter data. Decode the first source-backed sprite families and save their color census before extending coverage.

## Source checkpoint

- Workload rows describe SPAWN_OR_SCHEDULE_EVIDENCE. `$04A02A` indexes the 40-byte field block with `(live_cursor - round) >> 1`. The workload's backing-record key is live cursor minus one. The two keys are retained separately for the 0198 join.
- Seven field families are scheduled. `$04A086` installs class, family, compositor, variant, reward and timer. `$04544E` loads the initial selector/base and `$045684` installs a palette override. `$03C9E8` lets an override with bit 6 win over a component's embedded palette. Ordinary death `$040CE4` clears that bit.
- R3-S1 enters with sprite control high bits `$60` via `$0452DA/$045306`. MAME translates this into physical CLCS bank prefix `$30`. Lanes use Round 3's row at `$03BAC8` in the `$03BA88` pool-index table. `$03BA20/$03BA56` stage them from `$04FD02`, and `$045DC4` publishes to the sprite palette range. `$03EEFA/$03EF5C` change low bits only and do not change those banks.
- Source gates extend the older roster. The Round 3 wrapper creates Flying Demon groups at live 51 and 59. Bat-group calls occur at 48, 52, 56 and 60, with position/scroll and latch conditions. Type-13 `$045AA0` prop calls at 47, 58 and 61 are separate. The `$04AF1A/$04AFAE/$04AE74` branches can install further sprite hazards through `$046790`. Those are kept conditional pending exact arming and component coverage.

## NEXT ACTION — source checkpoint

Persist the H24 player and weapon frames, field template anchors, scheduled reward frames and source-backed death/effect frames. Then close the additional encounter selector alternatives and prepare the segment workloads.

## Sprite and marker checkpoint

The first per-entity and all 16 record JSONs are saved. They include 60 H24 body pairings, 42 overlays for each weapon, the seven field families, nine scheduled reward kinds, six scripted/auxiliary groups, and conditional death/effect programs. Ordinary death uses compositor 2 and the actual `$040DCE` selector sequence. The type-9 demon route selects its own `$02AF` base. Source identities remain separate.

The existing collision descriptor decoder finds marker `$66` in backing record 53 and `$67/$68` in 54. At live cursor 53, successful `$66` activation reaches `$041662` to arm A5+`$021C`. Its consumer `$04AFAE` can install `$0224` from the `$67/$68` marker group. On successful `$67` activation, `$0415A4` writes mode 8 without a round or cursor check. This is an additional source-backed conditional mode-8 route within S1. Stage 3's exported mode-9-only states need this variant before a definitive CRAM capacity claim. No earlier artifact has been rewritten.

## NEXT ACTION — core census saved

Persist collision marker coordinates and the exact hazard activation programs. Close the typed bat and field selector branches possible from the existing compositor paths, and verify the saved half-step tile witness links.

## Body and equipment checkpoint

The body and equipment writers share the same adjusted torso slot. The original loops hold the source pointer at a zero tile word while filling the remaining SAT slots with blanks. The analyzer now verifies each torso and leg component against that rule. The four Fire Sword source-tile substitutions at `$054602` use phase `(A5+$1308 >> 1) & 3`, yielding 105 phase-specific overlay alternatives across 42 static selectors. The axe, hammer and ordinary sword each have 42 decoded nonblank selectors.

## NEXT ACTION — body and equipment saved

Register the new C slices in the coverage inventory. Verify the cursor-60 and cursor-61 handoff joins, then identify remaining sprite states whose palette demand cannot be derived from the current census.

## Saved Stage 4 handoff

All sixteen records have an initial sprite workload. The corpus has 40 entity or effect entries with 455 decoded frame alternatives. A decoded frame gives the exact colors of its emitted pieces before overlap or clipping. Coverage labels distinguish source-selected sequences from partial motion or hazard coverage.

| Scope | Saved evidence |
|---|---|
| Player and weapons | 60 H24 body/leg pairings, 42 selectors per weapon, four Fire Sword blade phases, three projectile phases, and both hit auxiliary lengths |
| Field actors and rewards | Seven scheduled families with template and selected movement/attack branches, plus nine exact scheduled one-cell reward kinds. Each schedule slot lists mutually exclusive alive, death, drop and absent states. |
| Scripted actors | Both paired demon template bases, bat group gates at live cursors 48, 52, 56 and 60, large and small bat selector candidates, the group leader, and type-13 templates |
| Hazards and effects | Marker coordinates by backing record, initial hazard frames, the conditional fire child and family-1 attack child, ordinary and bat death, and partial fixed-pool burst paths |

The normal R3-S1 sprite pool has a physical ceiling of 148 arcade colors or 110 Genesis-quantized colors over nonzero pens. The decoded eligible union ranges from 46/36 to 127/97 across the sixteen records when possible carryover and alternate states are included. Neither figure establishes simultaneous onscreen use. The field slots, fixed-slot actors, auxiliary effects and equipped weapon have separate lifetimes.

The Fire Sword has two independent clocks. The blade selects ROM tile words through `$054602` every two ticks of A5+`$1308`. `$05474E` uses A5+`$1364` for the three shots and advances it once after rendering all slots. The fixed shot attribute `$0010` selects sprite bank `$30`. The player hit auxiliary uses short selectors 0–2 or long selectors 4–8 at `$054810`. The regular damage accumulator at `$044804` sets a recovery timer and may enter death; the damage accumulator itself does not write CLCS.

The alternate mode-8 marker writers at `$0415A4` and `$04190C` are now listed in `marker_corpus.json`, together with constructor PCs. The `$04B014` branch feeding marker `$67` requires the retained X coordinate in `[112,120)` after two slots clear. The one-shot dispatches at live cursor 54 and live cursor 58 with group 12 or later can write mode `$FF`. Those branches and the marker activation order must be respected when joining tile and sprite states. Mode 8 changes Layer A bank 22. The ordinary sprite CLCS banks are outside that writer's range. The mode-8 alternative can affect cross-layer sharing without repacking the sprite palette.

### Stage 3 links

These are fixed Stage 3 tile samples with one selected player body and at most one same-slot weapon overlay. The unions retain the sampled tiles under potential sprite overdraw. Player visibility and pose are conditional. No other actors or effects enter these counts.

| Tile witness | Live cursor | Sprite backing schedule | Tiles alone, Genesis colors | Largest conditional tiles plus player/weapon union |
|---|---:|---:|---:|---:|
| Entry before opaque stretch | 53 | 52 | 32 | 43 |
| Opaque interval | 54 | 53 | 26 | 33 |
| Opaque interval | 55 | 54 | 26 | 33 |
| Exit from opaque stretch | 56 | 55 | 36 | 43 |
| Sampled tile peak | 60 | 59 | 39 | 52 |
| Mixed-background checkpoint witness | 61 | 60 | 24 | 38 |

### Files and checks

- [Corpus index](../../analysis/graphics_optimizer/r3s1_pc090oj_color_audit/index.json), [record example](../../analysis/graphics_optimizer/r3s1_pc090oj_color_audit/record_60.json), [palette data](../../analysis/graphics_optimizer/r3s1_pc090oj_color_audit/palette.json), [scripted routes](../../analysis/graphics_optimizer/r3s1_pc090oj_color_audit/scripted_routes.json), [marker coordinates](../../analysis/graphics_optimizer/r3s1_pc090oj_color_audit/marker_corpus.json), and [per-record swatches](../../analysis/graphics_optimizer/r3s1_pc090oj_color_audit/swatches.html).
- Regenerate with `python3 tools/graphics_optimizer/audit_r3s1_pc090oj.py` from the project root. It reads the two existing original arcade ROM regions, the H24 tables, workload manifest, and Stage 3 records. ROM fingerprints are stored in the output.
- New C reconstructions cover `$041752`, marker side effects at `$04159E/$04163A/$0418FE`, bat gates and shared tail `$04ADDC/$04AD7C/$04AD2E/$04AE06`, weapon phase selection at `$054602`, and projectile staging at `$05474E`. Existing lifts for `$03BA20/$04544E/$054492` were corrected against the listing. The durable tracker and generated gamewide coverage were refreshed.
- Verified ROM palette words, raw pixel nibble histograms, frame entry unions, schedule and witness keys, deterministic regeneration, and C syntax. The audit uses static evidence.

## NEXT ACTION — remaining Stage 4 work

Start at `$04AFAE` with A5+`$021C` set by the cursor-53 encounter. Resolve the reachable `$0224` marker matches and mode-8 arm order relative to `$04AD68`, then carry that state through the saved entry, exit and checkpoint witnesses. Use the per-record sprite schedules and marker coordinates already on disk.

For sprite closure, continue from the live fixed-slot update after `$045342` into `$040BAA/$0473B8` for template types 8 and 9. Follow the selector assignments and piece budgets through both paired records, then finish the selected field attack, damage visibility, hazard phase, and type-13 paths. The source of any R3-S1 weapon grant and its segment timing, any palette writer affecting the sprite banks during live damage or transitions, and any unresolved workload-manifest entry still need placement or exclusion. Prove which prior slots survive in the selected witness states before computing a sprite-inclusive simultaneous bound. Stage 4 remains partial. Full CRAM line packing and the Color Atlas can use this corpus once these dependencies are closed.

## TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0200 — continuation checkpoint

Retain the 0198 sample files and 0199 sprite census as the baseline. Resolve the runtime order using the original arcade caller, encounter state transitions and palette writer. Save additional combined palette cases and then close both Flying Demon selector paths.

## NEXT ACTION — 0200 in progress

Follow the main update order between the round wrapper, fixed-slot actor update, and palette dispatch. Then derive active and retained mode-8 palette rows from the existing audit tables.

### 0200 source findings saved

On forward selector-0 publication, the final column of backing record 53 advances the live cursor to 54. That publication requires A5+`$10B8 >= 160`, and `$055832` leaves it intact. The cursor-54 disable therefore runs on that update, before backing record 54 can supply marker `$67`. The gameplay update at `$041F0E` runs the marker scan before the R3 wrapper. The palette publisher at `$03A03A` precedes the gameplay update in the interrupt, so the resulting mode first affects the following eligible publish. The disable changes the mode word alone.

The `$66` actor has a specific seed route at `$0465F2` for entry with live cursor 50–53. The rewind-to-seed-52 route enters with live cursor 53. The normal start at live cursor 47 installs different actors; a natural-start claim requires its own source support.

The paired demon's actual active-slot path is `$041F18 → $0420E6 → $042102`. It dispatches through `$04213A`. State 3 seeds the emergence, states 4–9 resolve through `$042838`, and state 15 resolves through `$042ABC`. Its two slots are published at `$041DAE` with thirteen entries each.

## NEXT ACTION — 0200 source findings saved

Record the complete sparse bank-22 state sequence and extend the combined tile samples additively. Decode the two demon phase-table pairs with the actual thirteen-piece budgets and save their paired color sets.

### 0200 mode-8 conclusion

- The seed-52 checkpoint initializes at live cursor 53. `$0465DE/$0465F2` install marker `$65` in slot A5+`$0488` and `$66` in `$0448`. If `$66` matches in cursor 53, `$041662` arms `$021C`. `$04AFAE` waits for `$03C8/$0408` to clear. Its next phase waits for the anchor at A5+`$045E` to reach X 112–119, then installs `$0224/$68` and `$0224/$67`. The static seed-52 camera model gives an anchor window at X 745–752 and a later forward lookup for `$67` at X 857. These witnesses assume the actors remain available and the scan timer fires in the matching window.
- On entry to live 54, `$04AD68` disables mode 9. The marker `$67` in backing-record columns 22–23 can only enter the collision ring afterward. The first matching lookup in the forward model has 24 incoming columns, or 23 with retreat. The marker sets mode 8 at `$0415A4` after that one-shot disable. Marker `$68` activates its own record without writing the mode. Its activation releases the next `$04AFAE` phase. When the three prerequisite slots clear, `$04B0B8` installs the `$4C` actor. Its backing column 63 is available upon crossing into live 55. The matching `$04190C` path writes mode 8 again.
- The alternate `$55` route begins with seed actor `$65`. After its collision marker expires, `$043792` retargets it to `$69`, and `$043CA4` can later retarget it to `$6E`. Matching `$6E` at cursor 56 reaches `$041752`. At group ≥11 the `$04AF1A` sequence installs `$6F` and waits for its activation before `$04AF9A` installs `$55`. The incoming collision column and scan geometry permit a `$55` match in live 56, or on retreat into the retained map at live 57. That match also goes through `$04190C`. The route requires the staged actors and marker-expiry sequence. The ordinary live-47 seed uses different actors, so these checkpoint-supported branches do not establish activation on every natural pass.
- Live cursor 58 group ≥12, frontier ≥160 and a clear `$025A` latch let `$04ACC6` disable the writers. The earlier type-13 branch uses `$0258`. The mode and clock are reset by `$05057A–$050582` on entry, and the normal READY path repopulates base CLCS. During live play the disable preserves both the clock and the last published words. A later activation resumes that clock. The three sparse rows publish at active ticks 0, 8 and 16. Pens 0 and 5 always retain base. Row 2 also retains row-1 pens 6 and 7, source words `$0FFB/$0FFC`. Mode 9 and mode 8 cannot both be active. Their last writes to separate banks can coexist.

The [additive combined-audit supplement](../../analysis/graphics_optimizer/r3s1_combined_tile_color_audit/mode8_supplement.json) records these branches and coordinates. It adds 2,115 conditional palette valuations over saved representative poses in cursors 54–57. The mode-8 alternatives peak at 26 Genesis colors at cursors 54 and 55, and 36 at 56 and 57. Prior findings of no visible B in the forward opaque interval and a 39-color tile sample at cursor 60 still hold for the saved evidence. The supplement retains the earlier cases and separately states conservative bounds for the additional palette valuations. It covers representative poses. Exact player-input timing and all possible marker lifetimes are outside that calculation.

### 0200 Flying Demon conclusion

`$045342` installs both records in A5+`$0508/$0548`. The active-slot state-3 setup and state-4–9 animation dispatch are in the fixed-slot table at `$04213A`. The shared body state is selected by `$042838`, with the lead distinguished by +`$3F`. Each active record emits through `$041DAE/$03D054` to 13 SAT entries, starting at `$D001C8/$D00230`. The renderer uses the embedded ROM program banks. Facing changes component geometry, including the opposite-facing X correction from the arcade word at `$10`.

| Template | Trigger | Partner selectors | Lead selectors | 9-bit colors in largest conditional pair |
|---|---|---|---|---:|
| Type 8, base `$0129`, bank `$35` | Live 51, group ≥9 | `$30–$33` | `$34–$37` | 14 |
| Type 9, base `$02AF`, bank `$39` | Live 59 | `$57–$5A` | `$5B–$5E` | 12 |

Both triggers require frontier ≥160. The pair starts with the first template selector in both slots, and each slot may enter `$042ABC` death, using base `$0275` and selectors `$9D–$A0`. A new pair tests whether `$0548` is free. Segment workloads link the trigger to backing schedule 50 or 58 and list subsequent conditional carryover. The [pair data](../../analysis/graphics_optimizer/r3s1_pc090oj_color_audit/flying_demon_pairs.json) contains the sorted role alternatives, separate death pieces, and exact pre-clipping color sets. The pair-level combinations give a conservative bound without asserting particular movement or phase synchronization. The entity corpus now has 469 frame alternatives across its original 40 entries.

### 0200 files and verification

- Regenerate sprite data with `python3 tools/graphics_optimizer/audit_r3s1_pc090oj.py` and mode-8 data with `python3 tools/graphics_optimizer/audit_r3s1_mode8.py`. The latter reads the saved 0198 records and writes only its supplement files.
- Added durable C for `$04AFAE` states 0–5, the `$04AD5C/$04ACBA` stop branches, the `$0428DC` demon selector slice, and the `$041DAE` paired SAT publisher prefix. The existing R3 wrapper points to the new lifts and includes the outer frontier gate. Coverage metadata is regenerated.
- Verified the sparse mode-8 writes, selector tables, piece budgets, frame pixel pens and aggregate counts from ROM and saved case data. The verification is static.

## NEXT ACTION — after 0200

Use `flying_demon_pairs.json` and `mode8_supplement.json` for later pose joins. Resume the remaining Stage 4 actor work with the field selector and damage/visibility branches that were deferred in 0199. Resolve hazard phases, weapon-grant timing, and actor survival before attempting sprite-inclusive occupancy or CRAM packing. For a natural-start mode-8 comparison, start at the live-47 `$0465B2` seed and follow the surviving/retargeted slots to cursor 53. The checkpoint-supported path and the cursor-54 ordering are already documented.

## TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0201 — field actor continuation

The starting corpus has 469 frame alternatives. This continuation follows the common field update and publisher before extending each of the seven scheduled families.

## NEXT ACTION — 0201 in progress

Resolve damage and visibility in the common field update, then decode Family 0 using its exact schedule template and dispatcher states.

### 0201 common damage checkpoint

The field SAT publisher at `$041E30–$041E60` checks activity and state zero. Its ordinary-field path reads the current selector, pose bits and compositor and does not test the damage timer. The timer at actor +`$3D` gates contact/damage at `$0449F4/$044AA0/$044B44/$044BE2`. A nonlethal hit sets +`$0747`; `$04744E` consumes it on the applicable movement path to choose a new facing/state for 24 updates. This is pose behavior. `$040CE4` is the actual in-place transition to embedded palette attributes on ordinary death.

## NEXT ACTION — 0201 selector census

Use the fixed state jump table and exact attack branches to save each field family. Decode the Family 1 and Family 3 separate auxiliary records and the collision-triggered impact effect.

### 0201 checkpoint — Seven field domains decoded

| Family | Physical live bank | Live selectors | Conditional terrain-burst frames | Scheduled backing records |
|---|---|---:|---:|---|
| 0 | $36 | 9 | 4 | 46–47, 54–55, 58–59 |
| 1 | $34 | 15 | 4 | 46–47, 52–57, 60–61 |
| 3 | $3A | 20 | 4 | 48–51, 56–57, 60–61 |
| 4 | $37 | 7 | 4 | 48–53, 56–57 |
| 6 | $38 | 18 | 4 | 50–53, 58–59 |
| 8 | $32 | 18 | 4 | 56–57, 60–61 |
| 11 | $3E | 5 | 4 | 50–59 |

The analyzer saved each family and regenerated all sixteen record workloads. The ROM-selected attack tables contributed additional body poses for families 6 and 8. Family 8 also reaches state 17 via `$040928 → $041CEA → $04684E`, which indexes `$0468C8` with `+0E >> 2` after the common motion update. Family 3's computed airborne read at `$04759A` can extend two bytes past the nominal table into `$0475B4` if the fourth attack-direction value survives the transition. Those bytes resolve to selectors already in its audited domain. The frame JSON records the condition.

The ten-piece and nineteen-piece field budgets emitted identical component lists for every audited field frame. Auxiliary records use one piece and may coexist with a live or dying parent. Family 1's child uses bank $34. Family 3's child uses embedded $3A in flight and $34 in the specialized destruction sequence. The contact impact uses $30. The shared ordinary death sequence uses $30. A conditional terrain burst stays in the parent slot and uses the parent's bank.

#### NEXT ACTION

Finish the durable C slices for movement, damage, attack selectors and auxiliary frames. Verify all new component counts and changed entries, including whether the live `$05988C` bank-$33 write touches any reward pen.

### 0201 results — Field selector, damage and palette closure

The seven scheduled families have 92 live alternatives and 28 conditional terrain-burst alternatives. The two spawned attacks contribute 9 and 11 alternatives, and the collision impact contributes 3. With the shared 8-frame ordinary death, the scoped field set has 151 decoded alternatives. The complete corpus count is now 534 across 42 entries, up 65 from 0200. Records 46–61 retain schedule-slot alternatives for the initial and movement poses, attack, hit entry, recovery, death, terrain burst and eligible rewards. Auxiliary states have their own slot alternatives. These are source-conditional color sets before sprite overlap and screen clipping.

- **Selection and visibility.** `$041180/$04131A` take ordinary field actors out of parked state 0 and dispatch through `$040BAA`. `$047140` provides the ground selectors, `$0474CA` provides the airborne selectors, and `$042EF8` dispatches state 31 attacks. Pause state 16 retains the previous pose for these families or enters the hit-reaction tail when the hit latch is set. `$044804` starts a 16-count hit cooldown. If `$04744E` consumes the latch, it writes the movement state and starts a 24-count reaction. The family selectors and reload determine the resulting pose. The normal field publisher checks the active and state bytes and does not test the cooldown or hit-reaction timer.
- **Parent removal.** Lethal damage enters state 15 at `$0448B2`. The last live pose can still be published before the next actor update. `$040CE4` then clears bit 6 of actor +`$27`, selects compositor 2 and the `$0A73` death sequence. An eligible reward replaces that actor in the same slot. `$04736A` checks for three consecutive zero marker bytes four pixels below the actor on the eligible airborne path. Its `$040DD8` burst skips the override clear and keeps the parent's bank. Both routes exclude a concurrent living parent in that slot.
- **Separate attack records.** Family 1 spawns its child on attack step 4 at `$0430AC`; family 3 spawns its child on step 2 at `$042FFC`. Live motion selectors come from `$042C86/$042CB8`; `$042ABC` uses the even or odd specialized `$019D` destruction sequence by type. Offscreen retirement uses `$0420BC/$04092E`. Contact with the player's box can produce the type-2 impact at `$044B88 → $0433AC` when the actor's attack profile is active and a shared auxiliary slot is available. `$042BC8` advances the impact through `$A7–$A9`.
- **Physical palettes.** Both Round-3 override rows `$04573A/$045782` agree. The settled sprite pool is loaded at `$03BA20` and published at `$045DC4`. The terrain mode-8/mode-9 writes target terrain banks. `$047004` targets boss bank `$4F`. The gameplay palette pulse at `$05988C` dispatches by A5+`$02A2 & 3`. The first four words at `$059950` select `$33,$43,$43,$33`. Both source rows change only pen 3. Reward kinds 14 and 16 use bank `$33` pens 1, 2, 12 and 13. The pulse alters no decoded field, directly connected effect, death or reward pen. No damage-specific palette writer or blink gate was found in the scoped paths.

### 0201 artifacts and verification

- [Corpus index](../../analysis/graphics_optimizer/r3s1_pc090oj_color_audit/index.json), [per-entity files](../../analysis/graphics_optimizer/r3s1_pc090oj_color_audit/entities/), [record 60 example](../../analysis/graphics_optimizer/r3s1_pc090oj_color_audit/record_60.json), [palette evidence](../../analysis/graphics_optimizer/r3s1_pc090oj_color_audit/palette.json) and [swatch report](../../analysis/graphics_optimizer/r3s1_pc090oj_color_audit/swatches.html). Regenerate with `python3 tools/graphics_optimizer/audit_r3s1_pc090oj.py`.
- Added durable C at `$040B52,$042C86,$042EF8,$04736A,$04744E,$0474CA,$05988C`. Corrected the existing field branches at `$04684E/$047140`. The scoped raw reconstructions are the authority for this continuation; the older broad typed behavior sketch has existing compilation errors. Coverage metadata was regenerated and its guard passed. [C coverage inventory](../../analysis/decompilation/c/function_coverage.csv)
- Two analyzer runs with different hash seeds produced identical outputs. Cross-checked decoded component pixels against the packed ROM, palette words against the Round-3 pool, and the record-slot lifecycle alternatives for all 16 workloads. The scoped raw C passed strict syntax checks. Flying Demon pair and mode-8 files matched their pre-verification hashes. Static evidence establishes the selected branches and color sets; the session did not run gameplay or enumerate player-input paths.

## NEXT ACTION — after 0201

Continue at the remaining scripted hazard producer `$04AF1A`. Start from the cursor-56 gate already documented at `$041752/$041774`, follow the installed `$0224/$09EA` actor updates through `$040BAA` and `$03D054`, then decode the selected source components and any directly spawned child phases. The family-3 later movement phases are conditional on retention of the attack direction; the audit includes their full selector color set. Natural-start mode-8 eligibility, other scripted hazards, bat/type-13 closure, equipment timing, cross-segment actor survival and CRAM packing remain open.

## TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0204

Tighe's 0203 visual review failed the displayed Large Bat, Small Bat, type-12 leader and initial Chimera alternatives. Begin with constructor-to-SAT provenance for the bat pool and retain the 0201 hazard handoff.

### NEXT ACTION

Resolve record types 10–12 at the fixed-pool publisher, then check Chimera materialization and initial selector visibility.

### 0204 bat selector and pickup checkpoint

The R3 bat gates at live 48, 52, 56 and 60 clear the fixed type-12 slot and call `$045B18`. The constructors place Large Bat in A5+`$06C8`, the type-12 object in `$0708`, and Small Bat in `$09C8`. They load table `$045592` via `$04543E` and start in state 3. States 4–9 use the fixed-record dispatcher `$042102/$04213A → $042838`. The field-family tables at `$047140/$0473B8` previously applied to these records are a different dispatch.

The live selector table at `$042A2C` contains offsets 0, 1, 2, 1. Large Bat uses base `$03F6`, selectors `$B6–$B8` and clock bits 3–4. Small Bat uses base `$0268`, selectors `$B9–$BB` and clock bits 2–3. Both use compositor 0 and embedded bank `$3E`. Their initial selectors remain legitimate because the fixed-slot publisher uses activity and the constructor seeds those same selectors before the live branch. Large Bat has four SAT entries in `$041DF6`; Small Bat has one in `$041E84`.

Type 12 has base `$050B`, compositor 0 and four-entry publication through `$041DF6`. Its weapon silhouettes agree with the arcade semantics. `$045CE0` adds the gate's offset to `$BC`. `$042A46` adds the same offset to the live clock sequence. Contact at `$044AFE → $04495A` produces an equipment event, and `$054B28` sends it to the Fire Sword, Axe or Hammer grant. It has a visible pickup role. Live 48 and 60 select Axe offsets 3–5; live 52 selects Hammer offsets 6–8; live 56 selects Fire Sword offsets 0–2. Its embedded bank `$33` never uses pulse pen 3. The preexisting one-frame `$A8` death case for types 10–12 is valid because the route increments the phase twice per gated update.

### NEXT ACTION

Persist the fixed-pool selector slices and regenerate the bat and pickup entities. Finish the Chimera `$23` state-0 visibility proof and verify contact sheets.

### 0204 Chimera materialization checkpoint

`$04544E` seeds `$23` while the ordinary field actor is parked in state zero. The field SAT path at `$041E38` parks the entire slot during that state. On a floor match, `$04131A` sets the nonzero state and `$041332` immediately enters `$040BAA` in the same update. State changes at `$040A06` can select a ground branch, which also writes a live selector in that dispatch. In the initial airborne path, `$0473D4` seeds +`$0A` to 8, and `$0474F8` advances the counter and selects table index 1, yielding `$52`. No live Chimera selector branch returns `$23`. The audit now requires a live route for every ordinary field frame. The other field templates' initial numbers remain represented where a live branch independently emits them.

Durable C is saved at `$0429F0/$045CE0/$041DF6/$04131A`. The analyzer has saved three Large Bat alternatives, three Small Bat alternatives, nine pickup alternatives and the 18 remaining Chimera alternatives. It exports the actual type-12 variant candidates per record.

### 0204 regenerated audit and visual verification

The decoder now uses the fixed-slot compositor mode, ROM graphics bases and SAT piece limits for both bats and the type-12 pickup. It preserves the two facing variants and the phase that revisits the middle animation selector. The pickup occupies one slot with one weapon variant at a time. Possible retention across later record boundaries remains conditional. The gallery calls the bank-retaining `$9D–$A0` sequence **Splat (terrain-triggered burst)**. The shared ordinary bank-`$30` death sequence stays separate.

| Audit metric | 0203 | 0204 |
|---|---:|---:|
| Decoded frame alternatives | 534 | 511 |
| Exact indexed composites | 295 | 271 |
| Exact rendered composites | 326 | 302 |
| Shared physical pattern codes | 89 | 42 |
| Unique Genesis 9-bit color columns | 162 | 160 |
| Record 47 eligible / current-schedule sprite colors | 60 / 59 | 41 / 40 |
| Record 60 eligible / current-schedule sprite colors | 97 / 55 | 94 / 55 |

CRAM words `$06CE` and `$0CA2` lose their last references after correcting the decoded graphics. All sixteen record workloads were regenerated. Matched terrain witnesses retain the prior terrain data. Simultaneous sprite occupancy is still partial.

Visually inspected the Chrome captures for all six live bat poses, the nine type-12 weapon-pickup previews, the 18 Chimera alternatives, and the Splat sequence. The Chrome checks verified the record-specific gallery contents, the new deduplication totals, and swatch alignment and counts for 320 matrix rows across five dataset views. The offline analyzer and atlas generator reproduced the saved outputs byte-for-byte with different Python hash seeds. The new C slices and the updated constructor passed strict syntax checks, and refreshed coverage passed its guard. Verification used original ROM and static source evidence plus the rendered atlas.

- [Updated Color Atlas](../../analysis/graphics_optimizer/r3s1_color_atlas/index.html)
- [Chrome bat and weapon pickup contact sheets](../../analysis/graphics_optimizer/r3s1_color_atlas/corrected-bat-contact-sheets.png)
- [Chrome Chimera contact sheet](../../analysis/graphics_optimizer/r3s1_color_atlas/corrected-chimera-contact-sheet.png)
- [Sprite audit index](../../analysis/graphics_optimizer/r3s1_pc090oj_color_audit/index.json) and [coverage inventory](../../analysis/decompilation/c/function_coverage.csv)

Run `python3 tools/graphics_optimizer/audit_r3s1_pc090oj.py` followed by `python3 tools/graphics_optimizer/build_r3s1_color_atlas.py` to regenerate the results.

### NEXT ACTION — after 0204

Resume the 0201 scripted hazard handoff at live cursor 56. Start at `$041752/$041774 → $04AF1A`, follow the installed `$0224/$09EA` actor updates through `$040BAA` and `$03D054`, then decode the selected components and directly spawned child phases. Type 13, natural-start mode 8, equipment timing, broader actor retention and full CRAM packing remain separate open work.

## TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0207

### NEXT ACTION

Follow the cursor-56 gate through `$04AF1A`, then match live state dispatch to the sprite publishers before adding any frame alternatives. Preserve the 0204 corpus.

### 0207 cursor-56 source checkpoint

`$041752` runs after matching `$6E` at live 56. It clears or kills a four-slot range via `$043F52`, then arms A5+`$0288`. Phase 1 of `$04AF1A` waits for group 11. Phase 2 clears and installs `$0224/$54` at `$0348` and `$09EA/$6F` at `$03C8`. Phase 3 waits on that slot's state byte, then clears and installs `$09EA/$70` at `$0408` and `$0224/$55` at `$0388`. Installed hunters are state 0, so `$041E38` parks them. Only the matched nonzero states feed `$03D054`.

`$043E8E` selects four clock phases. For markers `$54/$55`, the published mode-0 selectors include initial `$7B` and live `$7F–$86`. The related `$4C/$52/$53` route uses `$7B–$7E`, and `$67/$68/$69` use `$07–$0A` in compositor 2 when installed with that mode. `$6F/$70` instead select state `$15` and publish a `$F7` seed followed by `$F6` position changes. Coordinate-only program `$03C636` can reposition six slots although `$F7` seeds four, so the two remaining entries need a residency qualification. `$0266/$00F4` and the linked fire child have live selectors beyond the old constructor-only samples.

### NEXT ACTION

Implement coordinate-table decoding against the established SAT seeds for modes `$B0/$10/$90`. Save the published selector sets, distinguish unproven SAT contents from known pieces, then check the actual gallery.

### 0207 decoded output checkpoint

The five scoped entity files and sixteen workload files are regenerated. The exact state-26 selector tail uses `$7B–$7E` for markers `$4C/$53`, `$7F–$82` for `$52/$54`, `$83–$86` for `$55`, and `$07–$0A` for `$67–$69` in the established mode-2 routes. This supersedes the preliminary attribution of marker `$52` above.

The `$09EA` checkpoint seed at `$04660A/$04661E` adds mode-2 `$27/$28` at markers `$71/$72`. `$0266` uses `$75/$76` on the marker-`$46` path, and `$91/$92` after `$67/$68` rearm to `$6C/$6D`. The mode-0 `$76` program modifies cap tile codes in SAT entries 0 and 5 at `$03C89A`, keeping the seed attributes. The mode-2 `$28` branch retains all its seed tile and attribute words. The fire child updates in auxiliary state 12 via `$042162`, uses mode 1 and one entry, and retires when the parent's marker byte changes. `$00F4` publishes the nine-piece light using 45 distinct selectors from the 90-step table at `$040FE0`. Its registration at `$041BEE` supports contact coordinates rather than palette replacement.

### NEXT ACTION

Verify the generated geometry and filters in Chrome. Document the unresolved prior contents of `$F6` SAT entries 4 and 5 and `$0D06` marker placement.

### 0207 retirement checkpoint

When the `$6E` gate finds one of its four slots already materialized, `$043F52 → $0448B2` sets state 15 and `+08=$FF`. The marker-actor branch at `$040E0E` can publish `$71–$73` with the same graphics base and compositor before retirement or replacement. The audit includes those conditional alternatives for existing mode-2 `$0224/$67/$68`, mode-0 `$0266/$6C/$6D` and the `$00F4` rope. Parked hunters clear directly. These alternatives share their parent's slot.

The gallery has 694 rendered alternatives before deduplication. The 164-column matrix adds CRAM words `$0468/$0882/$08AA/$0ECC`. Backing record 55, scheduled with live cursor 56, has 90 eligible sprite colors and 68 in the current conditional neighborhood. Record 60 has 107 eligible and 53 current. Those are unions of alternatives, with conditional carry counted separately from current candidates. The 0204 non-hazard frame metadata and preview pixels and the saved terrain witnesses compare unchanged.

### NEXT ACTION — after 0207

Resolve prior tile and attribute writes for zero-based SAT indices 4 and 5 of mode-0 `$09EA/$F6`. Start at the full-write `$03C902` and park-only `$041EDE` branches for A5+`$03C8/$0408`, at arcade object RAM `$D005C0/$D005C8` and `$D00610/$D00618`. Include the upstream `$6E` slot A5+`$0488` at `$D006B0/$D006B8`. If static slot history remains ambiguous, use the existing original arcade actor/SAT verifier with a cursor-56 capture and compare the last writes before `$03C636`. Then resolve `$0D06` at `$04AE74 → $04AF0A`, starting with whether its `$73–$75` markers can be generated in R3-S1, since the backing marker census contains none.

See the [0207 standalone report](Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0207_r3s1_scripted_hazard_audit.md).

The Chrome contact sheets were visually inspected after the final regeneration. The ordinary pit-flame, linked-fire, spear, rising-spike and rope sequences show coherent poses. The `$0266/$91–$92` marker sequence and forced-retirement frames show fragments in isolation. Their component words follow the identified source branches. Exact on-screen occupation and terrain occlusion for those conditional routes remain unverified. Chrome checked 694 cards across the full gallery, including 439 unique indexed composites, 470 unique rendered composites and 63 shared physical pattern codes, and verified all 320 matrix rows across five views.

### NEXT ACTION — after 0208

The `$09EA/$F6` tail is parked in R3-S1 and `$0D06` stays latent while its markers are outside the S1 backing records. The `$0266/$6C` frame chain survives the batch's self-retiring `$6D` counterpart. The [0208 source qualification](Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0208_r3s1_hazard_source_qualification.md) records the corrected selectors and the actor-lifetime handoff at live cursors 55–56. The 0207 gallery is preserved alongside the regenerated one.
