# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0185

# R1-S2 palette source-authority closure attempt — reconciliation + Ghidra-first investigation

Written for: Tighe and any agent continuing the R1-S2 / fire-pit palette workstream.

## 1. Task and outcome in one line

Attempt to source-close the three R1-S2 identities PROMT-ID-0158 left as `UNRESOLVED_SOURCE_BLOCK`
(falling-water stream, floor spike, ceiling/suspended spike). **Outcome: none of the three could be
source-closed from existing evidence or new static analysis; all three remain genuinely unresolved and
require an interactive original-arcade capture this non-interactive sandbox cannot perform.** No
fabricated certainty. A real, separate discrepancy was uncovered (see §6) and flagged for Tighe.

## 2. Starting state

HEAD `eba7ed09` (Build 0580 R2 gameplay), counter **582**. My PROMT-ID-0158 work is committed
(`06429273`); its artifacts (joined model v2, workload manifest, ledger, tests) are intact and the
manifest SHA is unchanged `cfdeb508…`. Unrelated uncommitted working-tree changes (R2/build artifacts,
Makefile, `apps/rastan-direct/out/*`, build logs) were **preserved untouched**.

## 3. Step-1 evidence reconciliation (required before any capture)

| Identity | 0158 status | Later/other evidence found | Sufficient to close? |
|---|---|---|---|
| Falling-water stream | SOURCE_UNRESOLVED (hardware/base) | `Andy_r1s2_trap_graphics_sources.md` (2026-11-06) states palette proven (mode-9 CRAM `0x1A–0x1D`) but **sprite base source-pending**; nothing after 0158 resolves it | **No** |
| Floor spike | SOURCE_UNRESOLVED | pre-0157 docs + memory claim base `$09EA` — but explicitly as **Tighe VISUAL identity** (`PROMPT-0086`), "engineering dimensions still require source and must NOT be fabricated"; 0157 rejected the `$09EA` R1-S2 promotion | **No** |
| Ceiling/suspended spike (crusher) | SOURCE_UNRESOLVED | same `$09EA` visual claim; today's PROMT-ID-0181 proves the **R2** crusher is base `$09F6`/`$0235` via scripted controller `$046216` (a different round) | **No** |

All "proven trap" trap docs are dated **2026-11-06/08**, i.e. pre-0157; the 0157 audit superseded their
`$09EA` R1-S2 claim. PROMT-ID-0181 (2026-11-24) is **R2-S2**, not R1-S2, and even there the crusher
lifecycle is left "unresolved."

## 4. Ghidra-first static investigation (the correct next step, done)

Reusing the existing arcade decompilation + `build/maincpu.disasm.txt`, I traced the per-round
creation dispatch:

- `0x450D8` reads the **round byte `A5+$0118`** and routes **round 1 → `0x45110`**, round 2 → `0x46204`
  (the latter confirms PROMT-ID-0181's R2 wrapper).
- **`0x45110` is the Round-1 scripted hazard/creation controller** — the R1 analog of R2's `$046216`.
  It is a progress-gated scroll spawner: a phase counter at `A5+$021C` advances as the scroll progress
  `A5+$02DE` crosses fixed windows (e.g. `#504`, `#183..#191`, `#20..#28`), each firing the creator
  `0x45248`.
- **`0x45248`** writes its `d3` argument to actor slot field **`+0x1E`**, which the actor-manifest
  authority itself defines as the graphics base ("H14 marker-chain base writes, exact `+0x1E`"). So
  `d3` **is** the graphics base.
- Across all its phases, `0x45110` creates **only two bases**: `d3=$0224` (0x451B6/0x4520E/0x4523A) and
  `d3=$00F4` (0x45150/0x451E2).

**Conclusion for the three targets:** no R1 creation path names a spike base or a falling-water base.
The only R1 scripted-hazard bases are `$0224` and `$00F4`. The `$09EA` "spike" is a visual label with
no R1 creation path; the falling-water sprite base is named nowhere. Static analysis therefore **cannot
close any of the three**.

## 5. Why a capture is required, and why this sandbox cannot do it

Closing the three needs an **interactive** original-arcade capture that correlates the on-screen R1-S2
floor spike / ceiling crusher / falling-water stream with the live actor slot's `+0x1E` base and the
scroll progress at that moment (to answer: are the "spikes" a distinct base, a form of `$0224`/`$00F4`,
or a non-sprite map hazard? what is the falling-water sprite base?).

`tools/mame/run_arcade_marker_capture_wsl.sh` is a **manual-play** harness (coin key `5`, start key `1`,
user-pressed markers). MAME (`/usr/games/mame`) and the ROMs (`roms/rastan*.zip`) are present, but:
- there is **no R1-S2 castle arcade save state** to load for a deterministic run;
- `arcade_marker_capture.lua` is a manual marker logger, not a scripted save-state/watchpoint capture;
- reaching the R1-S2 castle and the trap progress windows needs real play-through input this
  non-interactive session cannot provide, and a blind short `-seconds_to_run` would only sit in
  boot/attract (no R1-S2 traps) at the known risk of a sandbox MAME hang.

So capture is **required but not performable here**. This is the exact remaining source-authority
blocker — stated, not fabricated around.

## 6. Bonus finding (flagged for Tighe — NOT folded into authority)

Static `0x45110` **creates `$0224` and `$00F4` in the round-1 path**, which **contradicts** the actor
graphics manifest's `excluded_bases_r1: [0x0224, 0x00F4]` and its `phase2_marker_round_membership`
("the ONLY R1 Phase-2 marker actor is the 'M' burst"). The manifest reasoned over the marker-chain +
field-schedule paths and the "scripted paths" clause, but **missed this per-round scripted controller**.

I did **not** flip the `$0224`/`$00F4` R1 cells, because:
- whether these spawns actually **fire** in R1-S2 depends on the progress windows being reached
  (reachability is a runtime fact I have not confirmed) — flipping would be exactly the unproven
  certainty the task forbids; and
- `$0224`/`$00F4` are **not** among the three target identities (scope discipline).

Recommendation: the same capture that resolves the three targets should also log `0x45248` hits
(`d2`=marker, `d3`=base, `A5+$02DE`=progress, `A5+$0118`=round) to confirm whether `$0224`/`$00F4`
materialize in R1-S2 — then update the census for all of them together.

## 7. What I did NOT change

No v2 workload manifest change (no closure achieved → SHA stable `cfdeb508…`). No joined-model change,
no PALTOOL flip, no Bestiary change, no Test 2.0 change, no production/ROM/counter change, no push.
PALTOOL-005/006 stay `UNRESOLVED_SOURCE_BLOCK`; PALTOOL-030 stays; R1-S2 stays
`NOT_READY_AUTHORITY_GAPS`.

## 8. Line-1 allocation

Still **mechanically freeable** (PROMT-ID-0158: `flying_demon` + `reward.kind11` → Line 3,
`FEASIBLE_LOSSLESS`) but **not actionable** — the R1-S2 allocation gate remains blocked by the
unresolved candidates (falling stream, floor/ceiling spike, plus the unresolved death/scripted
candidates) and by unresolved visibility lifetimes. Tighe owns the allocation decision; source closure
has not made it safe.

## 9. Exact next step

Run `tools/mame/run_arcade_marker_capture_wsl.sh` **interactively** on the original arcade program:
play into the R1-S2 castle, mark each trap as it appears, and log the active actor slot's `+0x1E` base
+ `A5+$02DE` progress (and `0x45248` creator hits). That yields the falling-water sprite base, the real
spike/crusher identity, and the `$0224`/`$00F4` R1 reachability — enough to update the v2 workload
authority via its generator and re-run the R1-S2 gate.

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0185
