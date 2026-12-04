# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0243

## Phase 0

Branch `rastan-direct-proposal`, HEAD `a44709b7`, counter 585. Source analysis extends KF-079's scroll ownership evidence and the 0241 conditional witness. KF-068's semantic boundary and deferred DEF-004's offline palette conversion are relevant. OPEN-006 remains open. Source authority is the original arcade Ghidra export, full ROM disassembly and ROM collision descriptors. Tighe's R1-S1 observation corroborates the behavior. Coordinates below use the 0241 unwrapped X convention unless labeled as screen or register coordinates.

## Finding

**Gameplay reachability of the 0241 mixed-background pose is unresolved.** The original left limit moves with the Layer A publication frontier and rules out backtracking into fully retired terrain. It allows the small reversal at X 3340. The actual movement producer makes the worker-level loop substantially harder: Rastan must traverse the 80-pixel camera tracking band in each direction, including a solid step on the return leg. The one original arcade input run ended before reaching the target. Retain the independently exposed bank-9/bank-10 case as conditional palette demand. The ordinary bank-10-only verification remains applicable on its tested path.

## Arcade scroll lock and the witness range

| Arcade PC and state | Evidence |
| --- | --- |
| `$053956/$0539C2`, `A5+$10BE` | The collision-resolved player step becomes a right camera request beyond screen X 160 or a left camera request beyond screen X 80. Within the band the player moves on screen. A step that crosses an edge splits into player and camera movement. `$0539AE/$053A1A` set the direction flag and accepted camera step. |
| `$0557BA/$055854`, `A5+$10B8` | Right movement below 160 grows the reversible accumulator. At 160 or above the right selector-0 path grows the independent A subcolumn accumulator `$10B2` and publishes on bit 3. Accepted left movement reduces the reversible accumulator and leaves the A strip frontier intact. |
| `$055854/$0512C8`, `A5+$020C` and `$10D0` | Left scroll is vetoed when the script word is 1 or the **pre-step** signed accumulator is negative. The veto sets bit 7, suppressing B left scroll and routing step back into bounded player-on-screen movement. R5's `$04652C → $04C312/$04C33C` is a direct scripted set path. The R3 leg of that dispatch uses `$0465B2`. There is no equivalent direct set at the R3 witness in the examined paths. The earlier R3 diagnostic samples all have the word clear. |
| `$055948/$055968 → $0558A2/$0558E0` | The source column and collision publication advances the owner indices `$10CA/$10CC`. After a 64-column page the producer increments live cursor `$013E`. The reverse worker updates the scroll and actor coordinates through `$0406A4` with no corresponding decrement or republish. |

With seed 46, let `F = A X - signed(A5+$10B8)`. Retreat and recovery leave `F` fixed. New forward streaming increases it. Steps are capped at four by `$05188E/$0518AE`, so the signed accumulator can reach −4 on the last accepted left step and 163 on a right threshold overshoot. At the witness, A X 3340 with accumulator 160 gives **F=3180**, and the source envelope at that exact stream position is **A X 3176–3343**, inclusive, before foreground collision narrows it. Across all subcolumn remainders at publication 398, the outer envelope is **3172–3346**. The proposed pair 3340/3338 uses only the top of this range, with raw A X words `$00F4/$00F6`. The display offset is +16. At the witness's leftmost permitted crop, the first column is in backing record 52. Record 51 cannot return continuously.

## Player reachability and independent B

- `$05132A → $052550/$05263A` produces normal left/right walking demands of one or two pixels per movement update. `$05188E/$0518AE` and `$053E22/$053F26` cap and reduce the request against the original collision ring. Those probes query `$053A2E` at the leading side of the body. Wall rejection shortens the step before it reaches the camera.
- With the simple two-pixel loop, after the camera's left leg the player is at screen X 80, at world X 3418. Before changing the camera back to X 3340, the player must move through the band to screen X 160, then take the right scroll step to world X 3500. The round trip requires 164 pixels of player displacement. An uninterrupted walk needs at least 7,872 movement updates for 96 cycles, even before turning and collision costs. The four-pixel request cap yields a looser 3,936-update lower bound if using faster movement states. These are displacement bounds, not a completed input route.
- ROM collision decoding shows a lower solid surface at Y 352 on the left and an upper surface at Y 320 beginning at source-art X 3456. The route crosses that step. At a representative right-moving body center on the lower surface, the leading-foot probe hits property 1 on the rightward return. Holding Left then Right on the ground cannot repeat the path. Jumping or another movement state would be needed. The analysis did not establish a repeatable jump path with the required camera X/Y and enemy survival.
- At 160 → 158, `$055854/$055BB6` can retreat without undoing published columns. On 158 → 160, `$0557BA` sees the old below-threshold value and `$055B3C` sees the new threshold value. An accepted two-pixel return adds one B pixel to `$10F2`. Twelve extra publications can accumulate in 96 such cycles if both scroll positions return each time. This quantifies the reference witness, not a minimum over all input histories. Larger accepted threshold-crossing steps can add two B pixels. Earlier gains could carry forward. The phase must follow actual B publication, since `$055C22/$059DE8` select the row from the then-current A cursor.
- At the opposite end of the accumulator, `$055BB6` independently rejects a B-left update after A crosses below zero. Thus the scroll workers also do not prove an invariant half-rate camera offset through arbitrary reversals. The source lock is an A camera bound. It does not bind B's publication or camera history to the unit-step reference.
- The 0241 witness at A/B X 3340/1670, Y 192, A/B publications 398/211 and bank-9 row 3 still reconstructs 375 exposed bank-9 pixels and 22,987 bank-10 pixels. Its A frontier precedes waterfall release at 420. Preserve the mixed case as a conditional requirement while that route remains unresolved.

## Focused ORIGINAL ARCADE MAME diagnostic

One session ran the existing R3 collision probe with a bounded scroll-lock input route. The original Round-3 entry selector `$FD` was used. After entry the diagnostic used normal controller inputs and read-only observations. No HP assist, forced camera, position, lock or palette values. It logged 1,419 active samples, reached live cursor 48 and publication 89, and lost active play before reaching publication 398. It therefore did not test the target turns. Reused the existing MAME launcher conventions and probe control names. The opt-in analyser collects the two camera registers, frontier counters and movement state together. The additional sampling is enabled only for the scroll-lock route.

- [Source and route summary, including collision cells and checkpoint seed tuples](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/midpoint_52_53_scroll_lock_evidence.json)
- [Raw scroll and input trace](../../states/traces/prompt0243_arcade_scroll_lock/scroll_lock.tsv)
- [Existing probe with the scroll-lock mode](../../tools/mame/scripts/r3s1_collision_probe.lua)

## Progressive residency and visual quality

- Release graphics and CRAM consumers once the permitted viewport can no longer expose them. A physically retained column alone does not create visible demand. Include finite camera retreat, scroll-latch timing and any independently exposed B columns before releasing ownership. Stage incoming words before those pixels first become visible.
- Death takes a separate seed path. `$03A7DA` records live cursor in `$1242`; `$0501E4/$050248` map it through `$05073A`. The full fill reconstructs the collision and terrain rings, reloads both B descriptors and advances the live A cursor. `$0504FA` seeds the X/Y registers, accumulators and player coordinates from `$050850`; `$05053A` resets publication fractions. Requests at live 52–53 use seed 52 and B descriptor 124. Restore that seed's graphics, geographical CRAM and applicable original palette-writer initialization before display resumes. A possible future death does not justify holding old resources during continuous play.
- Prioritize distinct opaque colors, relative luminance ratios and local shading contrast, with highlight/midtone/shadow ordering preserved. Ordering by itself leaves contrast unconstrained. Minor chroma deviations are acceptable, especially in blue shades. Delta E 2000 bounds are adjustable quality settings. Exact quantized sky words may be approximated while retaining the timing, row selection and persistence of the arcade palette progression.

## Architecture and issue impact

The existing semantic boundaries are the arcade-owned accepted camera steps, publication frontiers, checkpoint seed and palette-writer state. This analysis changes no chip tail or transitional compatibility. OPEN-006 gains bounds and conditional visibility evidence and remains open. No build, production change or push.

## NEXT ACTION

Use the proven left limit and checkpoint reseed rules for the next progressive terrain configuration. Keep the mixed-bank constraint conditional until an input trace reaches the cave-to-brick junction and tests repeated turns under the original movement producer. Use the visual quality policy when evaluating candidate terrain words.
