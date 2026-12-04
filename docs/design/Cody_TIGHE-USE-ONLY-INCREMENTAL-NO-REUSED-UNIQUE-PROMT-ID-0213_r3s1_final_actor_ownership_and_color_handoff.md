# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0213

## Phase 0

Started at a44709b7 on rastan-direct-proposal, counter 583, with 86 worktree entries. NEW behavior for the unmerged KF-098 proposal. CONFIRMED, HIGH rediscovery hazard KF-064 provides actor-band context and the video-hardware KF-068 provides semantic boundary context. Actor allocation, sprite publication and on-screen visibility are separate observations. No applicable deferred entry or contradiction. OPEN-006 and OPEN-024 are affected as evidence context. No closed issue is implicated.

## NEXT ACTION

Check both controllers, constructor writes, active and inactive publication branches, then update the gallery qualifications and compare against 0212.

## Controller checkpoint

`$04AE62` calls `$04AF1A` before `$04AE74`. At `$04AF90`, `$04092E` clears the slot, including `+05`. The constructor leaves `+05` untouched, so the same-pass install cannot itself satisfy `$04AEE6`. In a later actor pass, a matching `$55` collision marker reaches `$0418F4/$04191A` and sets state `$1A`. If `$028A` is still in phase 3 and slot `$0388` remains nonzero at the controller call, this state is sufficient. The gate tests the state byte only. Backing record 56 supplies a `$55` marker at tile (59, 51). Whether gameplay reaches that controller overlap remains conditional.

`$04AF0A → $046790/$045248` installs base `$0D06`, mode 2, marker `$75` in `$0308` and marker `$74` in `$0348`. It explicitly writes Y `$0180` and leaves state and selector bytes untouched. The older assigned graphics base and the main compositor mode cannot survive that write. A prior state's nonzero value can survive the overwrite and enter the publisher with a retained selector interpreted using the replacement base and mode. A zero-state band parks through `$041E38/$041EDE`, even if old tile words remain stored. This qualifies the 0212 concern about retained fields.

## NEXT ACTION

Check the publication path for preserved states, including mode-2 projection at the parked Y. Annotate the atlas and validate 0212 counts and provenance.

## Ownership and publication result

**RESOLVED for the gate and audited owner handoff.** The install pass cannot raise the gate. A subsequently materialized `$55` can raise it if `$028A=3`. The report does not claim a replay that reaches that phase overlap. `$028A` phase 1 requires `$0308/$0348/$0388/$03C8` to be empty. Any old state in the two destination bands at phase 3 must come from intervening activity. Examples of intervening installers are `$04B0C2` for `$0308/$52`, `$04AF48` for `$0348/$54` and `$04B11E` for `$0348/$4F`.

- The phase-3 constructor overwrites the marker, base, compositor mode and Y before ordinary publication can run again. The next publisher can use a preserved nonzero state and selector, subject to `$03EFBE`. A general program then draws from the new base and mode. Inherited object RAM tile and attribute words may still exist, including for a coordinate-only program, so a mechanical write is distinct from screen visibility.
- Checked the mode-2 projection of 58 selectors from the audited potential outgoing flame, rope and generic retirement sequences using the existing compositor decoder and the original ROM. For general programs the occupied Y positions are 288–400, below the R3-S1 visible raster. The exceptional rope selectors `$02/$04/$06` dispatch to `$03C586`, which can preserve tile and attribute words but rewrites all ten Y positions to `$0170` or `$0180` for this parked actor. Thus these stale selector paths add no visible color at the next ordinary publication. The existing `$73–$75` marker proof still excludes ordinary `$0D06/$29` activation in R3-S1.
- The 0212 record-scoped `$6C` cutoff, actor clear-before-replace exclusions, retained-entry unions, and conditional overlap rules still apply. The analysis concerns the named ownership handoff and its known outgoing selector domains. It does not establish that every actor combination occurs or that any retirement sprite is seen during play.

## Gallery and color handoff

The 45 ordinary bank-`$30` rope poses are recognizable gameplay artwork. The four conditional bank-`$3C` cards now appear under **Conditional retirement output · Outgoing slot with base $00F4**. The `$0224` and `$0266` retirement groups get the same publication qualification. `$6C` continues to have its 33 source-backed travel cards, qualified as visual identity unresolved. The superseded `$6D/$91` assignment remains excluded. Retained unions continue to include conditional retirement and unidentified graphics as applicable. Their presence in a source union does not assign artistic priority. No frame, pixel, color or terrain witness was added or removed.

Archived the 0212 HTML and underlying audit inputs and outputs beside the 0208 baseline. Added `visual_qualification` to the three affected entity files through the PC090OJ analyzer and rendered it in the existing gallery. Updated `hazard_lifetimes.json` with the controller predicate and publication result. Reconstructed `$046790` in `analysis/decompilation/c/raw/0004ae74.c` next to the existing caller, with a new coverage row and refreshed gamewide metadata.

## Issue and architecture impact

OPEN-006 and OPEN-024 receive evidence only. No closed issue or newly demonstrated gameplay defect. **KNOWN_FINDINGS Option B** carries forward the pending KF-098 from 0212 with a refinement. The state-byte gate can accept a different materialized owner in a subsequent pass. Constructor overlay can leave the old selector stored, but a parked actor is outside the raster for the audited outgoing programs. Include `$04AF90/$04AEE6/$04AF0A/$046790/$045248` in the proposed evidence. STRONG static confidence for the gate and publication mechanics. Gameplay overlap remains conditional. No registry edit.

Native replacement policy §9 applies to any future implementation. This audit followed arcade marker/actor ownership into the ordinary PC090OJ publication boundary. Arcade gameplay, frame progression and VBlank ownership were untouched. No native VDP/SAT consumer, chip-specific tail removal, or change to mirrors, shadows, projectors or transitional compatibility. No production change, ROM or push.

## Verification and repository state

Strict C syntax and the gamewide coverage guard passed. A small offline C driver exercised the two reconstructed controllers in arcade call order, checked that the clearing install leaves the gate waiting, then injected the proven marker-match state and checked the partial overwrite. This confirms the reconstructed predicate and stores, with gameplay timing outside the driver. The offline ROM selector projection and Atlas renderer checks passed. Chrome was unavailable in this session because the WSL launch socket failed. The JavaScript gallery render functions were exercised with a Node DOM stub.

All 16 per-record workload JSON files are byte-identical to 0212. The atlas comparison matched sprite pixels, terrain and matrix data, palette provenance and original source usage. Gallery totals before and after are **696 alternatives, 441 unique indexed frames, 472 unique rendered frames, 65 shared physical patterns and 164 normalized Genesis CRAM colors**. The three qualified categories contain 45 recognizable rope poses, 33 unidentified `$6C` cards and 12 generic retirement cards.

Ended at a44709b7 on rastan-direct-proposal, counter 583, with 89 worktree entries and the task changes uncommitted.

## NEXT ACTION

Begin perceptually informed R3-S1 color consolidation using the completed color audit and Tighe's authored R1-S1 palette decisions as a reference for acceptable color sharing and visual priorities. The existing evidence is sufficient to begin that milestone. Carry the conditional retirements and unresolved `$6C` identity in the conservative audit.
