# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0212

## Phase 0

NEW original arcade lifetime evidence. KF-064 and KF-068 provide confirmed actor-band and hardware-boundary context. OPEN-006 is context only. No directly applicable deferred candidate or contradiction. Start on rastan-direct-proposal at a44709b7, counter 583, with 79 preexisting worktree entries.

## NEXT ACTION

Follow the gameplay update and publication callers around the two retirement batches. Keep 0208 pixels and palette words as the baseline.

## Publication checkpoint

The level-5 ISR publishes at `$03A03A → $041F30 → $041DAE` before dispatching gameplay. The subsequent `$041F0E` pass handles player/camera first, scans the actor band ascending at `$040B66`, updates auxiliary actors, then calls the round wrapper at `$0450D8 → $04AE62`. Inside that wrapper `$04AFAE` precedes `$04AF1A`, and `$04AE74` follows it. Every visibility statement below concerns the next ordinary publish unless specified otherwise.

The `$03C8/$6D` self-retirement happens during its own update. `$0408/$6C` updates later and can renew the same retirement batch, so selector and countdown order are significant. The later-cursor `$6E` trigger is at A5+`$0488` on the audited route, after all four affected slots have run. It can set their retirement state while leaving the previous selector for the next publication.

## NEXT ACTION

Persist the slot replacement and marker-loss constraints in the workload. Prove a conservative cursor cutoff for the continuing `$6C` poses and keep other retirement colors where timing depends on player motion.

## Completed lifetime census

Live cursor identifies the arcade publication frontier. Backing record identifies the map source, which may still contribute resident columns at a neighboring live cursor.

| A5 slot | Before the cursor-56 replacement | Replacement from `$04AF1A` |
| --- | --- | --- |
| `$0348` | A live rope can publish retirement composites if it survives until publication. Earlier controller batches can also retire the existing owner. | Phase 2 clears the slot and parks `$0224/$54`. |
| `$0388` | A live `$0224/$67–$68` owner can publish bank-`$3F` retirement composites before the clear. A parked owner is discarded immediately by a retirement batch. | Phase 3 clears the slot and parks `$0224/$55`. |
| `$03C8` | Materializing `$0266/$6D` retires itself in its own update. Its assigned `$91` is superseded before normal publication. | Phase 2 clears the slot and parks `$09EA/$6F`. |
| `$0408` | `$0266/$6C` is outside its own early retirement batch and can publish its live sequence next to earlier slots in retirement. The later `$6E` batch includes it. | Phase 3 clears the slot and parks `$09EA/$70`. |

- `$041854 → $043F52` visits `$0308/$0348/$0388/$03C8`. `$041752` handles the live-56 `$6E` trigger at `$0488` after all four audited slots run and visits `$0348/$0388/$03C8/$0408`. A parked hunter clears immediately. A materialized actor enters state 15 through `$0447F0/$0448B2`. Late retirement can leave the previous selector available at the following publication.
- `$040E0E` selects `$70/$71/$72/$73` on uninterrupted state-15 updates 1, 7, 13 and 19, respectively. `$040E8E/$040ED4` clears on update 25 in the R3-S1 interval. Re-arming renews the timer. Controller replacement can truncate the sequence. The slot can publish across a cursor boundary while its current actor or retirement still qualifies.
- `$04AF1A` first tests column group `A5+$10CC >= 11`. A subsequent phase-2 call clears `$0348/$03C8` before installing their parked replacements. Phase 3 tests the state byte `A5+$03CD` at `$04AF76`, then clears `$0388/$0408` and parks their replacements. No old owner shares its own band with its replacement. A flame `$54` can materialize while phase 3 still waits, alongside surviving old retirement in the second pair. When phase 3 runs during the pass that materializes `$6F`, the old second pair clears before `$6F` can publish.
- Allocation and materialization are separate. `$041E30–$041E3C/$041EDE` handle inactive-slot display and parking. A materialized slot still faces state-specific suppression at `$03EFBE` and screen clipping. The clock and overlap constraints describe publication opportunities. Actual screen visibility depends on position and clipping.

## Last visible use and color workload

The continuing `$0266/$6C` live sequence requires a matching backing marker. State 24 checks it at `$044082 → $040E74` before each countdown and falls into `$0440CE` on mismatch in late S1, clearing the old actor and arming a parked `$0224/$55` in the band. Earlier forced retirement or replacement can end the live sequence sooner.

Backing 55 carries `$6C`. Backing 56 has none. The saved selector-0 residency model establishes that all backing-56 columns have published by live cursor 57. Ordinary camera reversal through `$055854` preserves the advanced publication frontier. Allow the preceding live selector at the live-57 publication and exclude the 33 continuing `$6C` poses from live 58 onward. The cutoff is for continued travel. A retirement sequence follows its own timer and replacement conditions. Checkpoint initialization clears the old slots at `$03A582/$03A592` and installs fresh seeds via `$04533C/$0465B2`. The relevant 55–56 checkpoint seeds are markers `$71/$72` in `$0488/$0448`.

From live 58, retained `$0266` source entries drop **28 → 26**, removing `$33:2` and `$33:C` from that entity's retained demand. The eligible, current-schedule and retained aggregate Genesis swatch sets for all 16 records are identical to 0208 because other candidates still require those CRAM words. These are qualified color unions. Actor mixtures and frame alternatives remain conditional.

## Gallery qualification

| Group | Result |
| --- | --- |
| `$0266/$6C $91–$92`, banks `$33/$3C` | Source supports the eight-entry `$91` seed and the following `$92` position program. Surviving `$6C` can publish them. The paired self-retiring `$6D` cannot publish its assigned `$91`. The gallery label now specifies which selector writes graphics and which updates positions. |
| `$0266` retirement `$70–$73`, bank `$3C` | These are full compositor writes using the retiring actor's graphics base. Each can publish if the timer advances far enough before a clear or re-arm. |
| `$00F4` rope retirement `$70–$73`, bank `$3C` | The same retirement selectors resolve through the rope's old base. Publication requires a live rope in the targeted band when the batch fires and survival until the relevant publish. The new label identifies the rope and the conditional lifetime. |
| `$0224/$67–$68` retirement `$70–$73`, bank `$3F` | The old mode-2 compositor and bank can publish these fragments when the slot retires in that configuration. The ordinary bank-`$30` pit flame has its own sequence. |

The four groups retain their prior graphics and component data. The audit establishes their publication conditions and leaves artistic intent unclassified.

## Evidence and verification

- Durable reconstructions `analysis/decompilation/c/raw/00040b66.c` and `0004ae62.c` cover ascending actor dispatch and ordered controller calls. Updated the C coverage CSV and generated game-wide coverage. Strict C syntax and the coverage guard passed.
- `analysis/graphics_optimizer/r3s1_pc090oj_color_audit/hazard_lifetimes.json` records the batch order, exclusive replacements, timer, checkpoint and cursor bound. Updated the affected entity entries and all 16 workloads through `tools/graphics_optimizer/audit_r3s1_pc090oj.py`.
- Updated the atlas generator and template. 0208 and 0212 both have **696 alternatives, 441 exact indexed frames, 472 exact rendered frames, 65 shared physical patterns and 164 normalized Genesis CRAM columns**. Compared all primary sprite pixels, terrain witness data and aggregate swatch sets against the preserved 0208 data.
- Chrome decoded all 45 affected PNG previews and checked the 320 matrix rows. The selected-record gallery carries 33 `$6C` travel poses at backing 56/live 57 and zero at backing 57/live 58 and backing 61. Reviewed `r3s1-lifetime-qualification.png` visually. The whole-subround gallery keeps all alternatives. The untouched 0208 HTML and the archived audit inputs and outputs are in the atlas directory.
- Original arcade disassembly and offline decoding establish the source bounds. Actual input reachability and whole-screen actor mixtures remain unmeasured.

## Architecture and issue impact

The boundary examined is the original mode/marker decision and actor lifetime through to the original PC090OJ band publisher. Under native replacement policy §9 the evidence qualifies the producer and its publication consumers for future cuts. Chip-specific production tails removed: NONE. Transitional compatibility changes: NONE. Production changes: NONE. Build produced: NO.

OPEN-006 gains palette-residency evidence and remains open. OPEN-024 is related sprite-producer context with no status change. No closed gameplay issue is affected. Reviewed the existing palette registry for context and added no palette decisions.

**KNOWN_FINDINGS Option B — proposed KF-098: R3-S1 hazard retirement publication is slot-ordered and owner-dependent.**

- **Status:** ACTIVE, proposed.
- **Confidence:** STRONG. Original arcade dispatch, controller and compositor disassembly plus offline collision-ring and frame decoding establish local constraints. The cross-controller alias below remains conditional.
- **Applicability:** Original arcade R3-S1 hazard bands and future Genesis color-residency analysis.
- **Rediscovery Hazard:** HIGH. Constructor assignments and animation selectors alone can include superseded frames, and a state byte can belong to a replacement actor.
- **Addresses:** `$03A03A/$041DAE`, `$040B66`, `$041854/$041752`, `$040E0E`, `$044082`, `$04AE62/$04AF1A`.
- **Source Documents:** This report, the 0208 source qualification and `hazard_lifetimes.json`.
- **Related Issues:** OPEN-006 and OPEN-024. Related findings: KF-064 and KF-068 (“Complete arcade video-hardware surface measured”).
- **Last verified:** 2026-11-29, original arcade disassembly and offline decoding.

**Finding.** The ordinary PC090OJ publisher runs before gameplay updates. Marker retirement and clear-before-replace therefore qualify which old selectors can reach the next publication. Old and new occupants of one actor band are mutually exclusive.

**Use as prior.** Scope sprite color demand by actor-band owner, marker lifetime and publication order. Proposed for owner review. Registry unchanged.

## NEXT ACTION

Before treating the conservative hazard colors as an exact simultaneous bound, check one remaining alias: `$04AE74` phase 3 at `$04AEE6` can read a nonzero `$038D` after the other controller at `$04AF90` installs `$0224/$55`. Follow the `$0288/$028A` phases into `$04AF0A → $046790/$045248` and verify whether the writes to `$0308/$0348` can preserve old state or selector fields through a publish. `$04AEE6` tests state, and the install path writes a parked Y. The marker proof still places `$73–$75` activation outside S1. Keep the overlap conditional until ownership and publication are established, then use the qualified evidence and authored decisions for perceptual color consolidation.
