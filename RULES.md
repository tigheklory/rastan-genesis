# RULES.md

## Non-Negotiable Rules

This project follows strict architectural constraints. These rules must never be violated.

---

## 1. Arcade Code Owns Execution

- The arcade code is the program.
- There is no separate Genesis-owned game loop.
- There is no `main_68k` runtime ownership.
- The arcade code must run continuously and retain full control of execution.

---

## 2. No Separate Genesis Runtime

- Genesis code must never:
  - own frame progression
  - own a main loop
  - schedule gameplay
- Genesis code exists only to service hardware.

---

## 3. VBlank Ownership

- The arcade VBlank is the only frame authority.
- There is no separate Genesis VBlank identity.
- Genesis VBlank is only a hardware servicing hook for:
  - VDP commits
  - DMA operations

---

## 4. Helper Functions Only

Genesis-side code must follow this pattern:

- Called by arcade code (JSR/JMP)
- Performs one finite hardware translation or operation
- Returns immediately via `RTS` to arcade-owned execution

**Bounded loops are allowed; unbounded control flow is not.**

- Allowed: a bounded loop that completes **one finite semantic hardware operation**
  and returns — e.g. iterating over a bounded row, column, plane seed, SAT set,
  palette set, or DMA job, where the bound comes from the retained arcade semantic
  operation (how many cells/entries the arcade decision requires).
- Forbidden: unbounded loops, frame waits, polling/spin waits, schedulers, gameplay
  loops, and any control-flow ownership.
- The helper must always return control to arcade-owned execution; it never waits for
  a frame, an event, or a condition, and never keeps running the program.

(The diagnostic-bookmark self-loop of §10 is a separate, explicitly-scoped exception —
it halts for observation and is not a working helper loop.)

Also forbidden in helpers:
- blocking
- scheduling
- control-flow ownership

---

## 5. No Test Code

- No scaffolding
- No temporary systems
- No alternate execution paths
- No debug-only logic that affects architecture

All code must be production-intent.

If there is a bug:
- Fix the real system
- Do not introduce temporary code paths

---

## 6. No Re-Entry Into Boot/Init

- Boot/init code runs once at cold start only
- Arcade code must never jump back into initialization
- Any such behavior is a bug

---

## 7. No Hidden State Machines

- Genesis-side code must not introduce its own lifecycle
- No “restart paths”
- No “safe re-entry”
- No secondary control logic

---

## 8. Arcade Intent → Genesis Execution

- Arcade code expresses intent
- Genesis executes that intent
- No reinterpretation of control flow

---

## 9. If It Doesn’t Belong in Final Build, It Doesn’t Belong Here

Every line of code must answer:

> Would this exist in the final production ROM?

If not, it is forbidden.

---

## 10. Diagnostic Bookmarks

A controlled exception to Rule 5 for evidence collection.

A diagnostic bookmark answers binary reachability questions ("did execution reach this address?") that traces and disassembly cannot answer alone. It does so without altering behavior.

Established by Tighe + Chad agreement; see `AGENTS_LOG.md` entry `[Andy — Add Diagnostic Bookmark Rule]`.

### Anatomy

A bookmark has two parts.

**Helper.** A small, immutable routine in a safe high-ROM region.
- Default body: deterministic self-loop (`bra .` or `jmp .`).
- Produces no side effects: no memory writes, no register clobbers visible to callers, no hardware writes, no return.
- Bytes are immutable across builds; SHA256-verifiable.
- May persist as project infrastructure indefinitely.

**Activator.** An `opcode_replace` entry (or equivalent JMP injection) redirecting execution from a target address to the helper.
- Temporary.
- Must be reverted in the immediately-following ROM-producing build.
- Persistence of an active activator across two consecutive ROM-producing builds is forbidden.
- Non-ROM-producing tasks (evidence reports, classification docs) do not shift the revert obligation; the clock is measured in ROM-producing builds.

### Constraints

- **Observation only.** Activator and helper must not alter game data, dirty flags, staging buffers, hardware register state, return values, rendering output, or downstream control flow that other code depends on. Halting execution at the bookmark IS the observation; that is not a hidden side effect.
- **No supervisor-mode assumption.** `STOP #$2700` is privileged on the 68000 and traps in user mode. Default helper body is a self-loop, not `STOP`. `STOP` is permitted only when supervisor mode is independently proven at the activator's reach point, OR when privilege-violation behavior itself is the observation.
- **ROM, not WRAM.** Helpers in WRAM are vulnerable to the corruption a bookmark is most often used to investigate (bootstrap re-entry, stack overflow, exception-handler bugs).
- **Scoped task.** A bookmark insertion task inserts only the activator. A revert task reverts only the activator. No other source, spec, tool, or build change occurs in either. At most one bookmark cycle is in flight at any time; a single ROM build does not combine an insert with another bookmark's revert.
- **Logged on both ends.** Insert and revert each get an `AGENTS_LOG.md` entry stating: target address, byte sequence before, byte sequence after, helper symbol, helper SHA256, and either the evidence question being answered (insert) or the evidence outcome and next step (revert).
- **Byte-verified against canonical ROM.** "Canonical ROM" means the current canonical post-patch artifact (e.g., `0057.bin` and its sequential successors per OPEN-002). Insert byte sequence is verified against the canonical ROM's bytes at the target address; revert byte sequence is verified to restore exactly those canonical bytes (which may themselves include a production `opcode_replace` patch — the activator does not "see through" to raw arcade bytes); helper SHA256 is verified at build time and on revert. Any mismatch is a STOP condition.

### Distinction from scaffolding

Scaffolding fakes data to make code appear to work. Bookmarks halt execution to confirm what state existed. The first masks bugs by producing misleading partial-success; the second narrows root-cause search by producing binary evidence.

Bookmarks comply with Rule 9. The helper IS final-build infrastructure: immutable, harmless if never reached, present in the shipping ROM. The activator is provably absent by the next ROM-producing build's revert log.

### Out of scope for this rule

The specific helper bytes, symbol name, and build-pipeline integration are defined in `docs/design/Andy_diagnostic_bookmark_helper_design.md`. Bookmark cycles may begin once Tighe approves that design and Cody ships the first build introducing the helper. The helper's resolved address is recorded in `out/symbol.txt` after the first build.

---

## 11. Native PC080SN / PC090OJ Replacement (no chip emulation)

The final architecture must **not** emulate, mirror, shadow, or translate PC080SN or
PC090OJ hardware behavior after the arcade program has specialized its output for those
chips. Preserve the arcade **semantic** decision and cut *before* chip-specific execution;
replace the complete chip tail with **direct Genesis VDP/SAT production**. No software
PC080SN/PC090OJ device, virtual chip RAM, C-window/name-RAM shadow, object-RAM mirror,
generic chip-address translation, or full-map projection as the final design. Any temporary
compatibility path must be explicitly labeled, isolated, non-overwriting, and scheduled for
removal.

**Authoritative details, examples, boundary proof, and review checklist:**
`docs/design/PC080SN_PC090OJ_NATIVE_REPLACEMENT_POLICY.md` (mandatory reading before any
PC080SN/PC090OJ work; agents must state the semantic cut and the chip tail being removed).

---

## 12. Established Tooling Before New Tooling

Before creating any analysis, tracing, input, save-state, or debugging harness, inspect the
existing project tools under `tools/mame/`, `tools/ghidra/`, and `tools/translation/` and reuse
the established capability when it applies.

A disposable replacement for an already-existing project tool is prohibited. A new capability
is permitted only after the exact gap is identified, existing tools are proven insufficient,
and extending an existing durable tool is considered first.

---

## 13. Ghidra First for Static Arcade Provenance

When a question concerns original arcade code ownership, caller structure, mapping data,
semantic intent, static data flow, or a native-replacement boundary, inspect the existing
arcade Ghidra project and exports first:

- `tools/ghidra/rastan_project/rastan_arcade_ref.gpr`
- `analysis/ghidra/rastan_arcade/exports/`

Use the decompiler, xrefs, call graph, data references, computed-pointer analysis, register
flow, and existing address maps/reports. Runtime tracing supplements static analysis for
genuinely dynamic facts; it does not replace the static provenance pass.

---

## 14. Arcade Is Authoritative for Intent

The original Rastan arcade ROM, code, and data are authoritative for game semantics, object
meaning, state behavior, mapping/frame ownership, timing intent, sprite/tile decisions, and
PC080SN/PC090OJ input semantics.

Do not infer original arcade intent from Genesis compatibility state or translated runtime
behavior when the original arcade code/data is available. The required order is:

    original arcade code -> semantic understanding -> native Genesis implementation
        -> Genesis validation

---

## 15. MAME Platform Must Be Explicit

Every MAME tracing or validation claim must identify its platform exactly:

- **ORIGINAL ARCADE**: original Rastan arcade program and authoritative dynamic ground truth.
- **GENESIS NTSC**: USA/NTSC Sega Genesis target used to validate the translation.
- **PAL MEGADRIVE**: PAL-specific testing only when intentionally requested.

The normal Genesis target is USA/NTSC `genesis`. PAL `megadriv` output must not be used as
acceptance evidence for the NTSC Genesis target.

---

## 16. Existing Evidence Workflows Must Be Exhausted Before BLOCKED

A STOP, provenance-blocked, writer-unreachable, or intent-unresolved claim is invalid until
the agent has checked all relevant existing resources:

- the arcade Ghidra project and exports;
- repository tracing/debugging tools;
- established input/control harnesses and MAME field names;
- established save-state and runtime workflows;
- current address maps and applicable reports.

The absence of a literal xref, a computed/register-passed store, one watchpoint that did not
fire, or one inconvenient debugger technique is not sufficient evidence of a blocker.

---

## 17. No Disposable Trace Sprawl

Do not create chains of one-off `/tmp` Lua scripts, debugger command files, launch wrappers,
or instrumentation probes while investigating the same problem.

If an exact capability is genuinely missing, create or extend one durable, repository-owned
tool after documenting why the established tools cannot provide it.

---

## 18. Report Tool Reuse

Every analysis or build report involving tracing, debugging, scripted input, save states, or
Ghidra automation must include:

    Existing project tools reused:
    New tooling created:
    Why new tooling was necessary:

If no new tooling was required, state that explicitly.

---

## 19. Usage Waste Is a Project Failure

Paid model and tool usage is a project resource. Repeatedly rediscovering established tools,
controls, field names, launch syntax, save-state methods, address mappings, or existing static
analysis is unacceptable.

Efficiency is part of correctness: spend usage on new semantic evidence, implementation, and
validation. Avoidable infrastructure rediscovery is a governance failure even when it
eventually produces a technically correct result.

---

## 20. Shift-Table Reflow Is Canonical

Production opcode replacement is not generally constrained to the original instruction or
routine byte count. When a native replacement is longer, use the established variable-length
`shift_replacements` path in `specs/rastan_direct_remap.json` and the current shift-table pipeline.
Ordinary `opcode_replace` entries remain the explicitly byte-neutral path; their equal-length
validation does not impose an equal-length architecture on the project.

The following claims are invalid justifications by themselves:

- "no room" or "will not fit";
- "the replacement must be byte-neutral";
- "a BSR/JSR is too large for the old instruction";
- "the whole function must be replaced because the local replacement is longer."

Do not distort a proven semantic boundary to fit an incidental byte window. Choose the highest
safe semantic cut first, then let the canonical insertion/reflow mechanism accommodate its size.
Before claiming a true size or reflow blocker, prove from the **current** tools that the exact site
or required reference/relocation class cannot be reflowed safely.

---

## 21. Current Shift and Address Pipeline Must Be Used

Every task that changes copied arcade code or reasons about relocated code must use the current
production pipeline:

- authoritative spec: `specs/rastan_direct_remap.json`;
- transformer: `tools/translation/postpatch_startup_rom.py`;
- variable-length reflow engine: `tools/translation/shift_table_patcher.py`;
- generated address authority: `build/rastan-direct/address_map.json`;
- guards/gate: `tools/translation/verify_rastan_direct_boot_guard.py` and
  `tools/translation/verify_canonical_rom.py`;
- workflow owner: `apps/rastan-direct/Makefile`.

Generated address maps, manifests, relocation reports, inventories, disassemblies, and counters
must not be hand-edited. Do not calculate `runtime_genesis_pc` from a historical or assumed
`+0x200` delta when the current generated map is available: the base copy relocation does not
include later insertion deltas. If a required reference class is not supported, document that
specific gap and extend the canonical pipeline only when authorized; do not invent an alternate
patch architecture.

---

## 22. Canonical Palette-Decision Registry

`specs/palette_decisions.json` is the **only** authoritative palette-decision registry. Every
palette task must consult and maintain it. Agents must preserve scene/stage context, identify all
affected Palette Decision IDs, and inspect the decision's listed consumers before changing
palette behavior. A palette-decision change and its JSON update belong in the same task.

For the production Test 3.0 R3-S1 cave realization, the registered profile is the editable
source for CRAM words, source-index mappings and binding assignments. The registry remains the
authority for decision identity, original semantics, provenance, status and consumer obligations.
Rounds 1 and 2 keep their established realization paths through the inherited Test 2.0
snapshot in the selected profile.

Do not create or maintain a duplicate palette mapping registry in Markdown, another JSON/spec,
source comments, or generated output. Evidence reports may cite Palette Decision IDs and explain
observations, but they must not redefine the canonical mapping independently.

Registry statuses are exactly `proven`, `decided`, `provisional`, and `unknown`. Do not use
`confirmed` or introduce another palette-status vocabulary.

---

## Every Build Gets a Number — Never Protect, Withhold, or Delete a Build Number (Tighe Imperative, 2026-09-08)

**This is a standing imperative from Tighe that OVERRIDES any future prompt, gate, or agent
judgment to the contrary.**

- **Do not protect build numbers.** There is no such thing as "saving" or "conserving" a build
  number. Build numbers are cheap and disposable; Tighe's ability to evaluate a build is not.
- **If you make a build, it gets a number.** Every ROM an agent produces — passing or failing,
  release or experimental, correct or broken — must be assigned the next sequential number and
  preserved on disk so Tighe can evaluate it. A build that fails a gate, verification, or
  expectation still gets its number and is kept, clearly labeled with why it failed. Never discard,
  overwrite, or refuse-to-number a build because it did not pass something.
- **You are NEVER permitted to delete a build number or its ROM artifact.** Not on gate failure,
  not on rejection, not to "clean up," not for any reason. Only Tighe may authorize deleting a
  numbered artifact.
- **Tighe must be able to evaluate any and all builds.** This is the reason for the rule: a build
  that never gets a number, or that is auto-deleted on failure, is a build Tighe cannot see. That
  outcome is not acceptable.
- **A blocking gate is not a reason to withhold a number.** If a gate (e.g. the Phase-1
  seven-epoch gate) fails, the failing ROM is still numbered, preserved, and labeled with the gate
  result. Surface the gate failure to Tighe as evidence; do not let it silently delete or
  un-number the build. If the existing tooling would auto-delete a failing build, treat that as a
  conflict to raise with Tighe, and preserve/number the artifact regardless.

Numbered ROM artifacts are evidence and must not be deleted, overwritten, or silently replaced.

### Standard damage and permanent invincibility benchmark variant (Build 0440+)

- Standard numbered ROMs retain normal original-arcade enemy damage; they must never be made
  invincible to stabilize a benchmark.
- Each normal build family also produces one normal-display `_invincible.bin` artifact using the
  same source build number; it consumes no additional number and does not change the meanings of
  `_d`, `_s`, `_do`, `_c`, or `_full_hud`.
- `_invincible` is diagnostic/performance-only and asserts the original arcade `A5+0x0040` debug
  gate at build time. It must not change `A5+0x0044`, bypass body-hit production/consumption or
  dispatch, add a per-frame poller, or suppress unrelated ungated death mechanisms.
- From Build 0440 onward, the canonical Genesis rope-race benchmark uses `_invincible.bin`, matching
  the arcade silver-standard's invincibility condition. Pre-0440 rope results remain historical;
  Build 0440 `_invincible` establishes the post-damage-restoration Genesis baseline.

If a numbered build, diagnostic build, or candidate ROM is produced, preserve the ROM file, SHA256, size, build counter, config, source patch/diff, and status.

Rejected or broken numbered builds must be preserved and clearly labeled: **REJECTED / NOT ACCEPTED / DIAGNOSTIC ONLY.**

- Do not delete a rejected numbered ROM just because the source was reverted.
- Do not reuse a numbered build slot after a numbered ROM was produced, even if that ROM was later rejected or accidentally deleted.
- If an artifact was accidentally deleted, do not spend time rebuilding it unless Tighe explicitly asks. Instead, document: that it existed; its SHA/size if known; why it was rejected; that the artifact is missing/deleted; that the number is consumed and must not be reused.
- Rolling ROM and accepted build status are separate from artifact preservation. A rejected diagnostic may exist on disk while the rolling ROM remains the prior accepted candidate.
- **Agents must ask before deleting any numbered ROM artifact.**
- Producing or rejecting a numbered artifact requires preservation and advancement to the next number. It is not, by itself, a STOP condition. When a ROM-producing task authorizes implementation and the next correction remains within the same proven technical boundary, agents continue with sequential numbered builds without requesting another directive.

### Consumed / deleted numbers

- **Build 0202** was produced during the failed enemy actor staging attempt (engine-enabled staging locked the player in mode 3 from gameplay start; partial SHA `ede84ca7...`), then deleted. Do not recreate it unless Tighe explicitly asks. Treat 0202 as **consumed by a deleted rejected diagnostic**. The next produced numbered ROM must not silently reuse 0202 (next candidates: Build 0203 main / Build 0204 comparison).

---

## Holistic Replacement and Usage-Efficiency Rules

These rules govern how PC090OJ/PC080SN native-replacement work is scoped and carried out. They
strengthen (never weaken) the rules above; where the native-replacement policy of §11 applies,
these define *how* to pursue it.

1. **TRACE TO THE SEMANTIC OWNER.** A patched function is not automatically the correct
   replacement boundary. If required state (position, attribute, value, visibility, palette,
   layout) is owned elsewhere, follow callers, xrefs, writes and runtime provenance until the
   complete semantic owner is identified.

2. **SPLIT OWNERSHIP IS NOT A STOP CONDITION.** If several arcade routines collectively produce
   one visual/game-semantic object, treat them as **one** replacement subsystem. Split ownership
   expands the conversion boundary; it does not justify a STOP or a partial change.

3. **RETIRE SUBSYSTEMS, NOT SCREENS.** Do not solve shared rendering code separately for title,
   ROUND, story, high-score, gameplay, etc. when a shared semantic producer can be converted once.

4. **NO PATCH ACCUMULATION.** Do not add scene/state gates merely to bypass legacy behavior for
   one more case when the proper solution is to replace the underlying producer family.

5. **EVERY NATIVE-CONVERSION BUILD MUST SHRINK LEGACY.** A native-replacement build must materially
   remove or permanently bypass obsolete PC090OJ/PC080SN code or dependencies. Adding a new native
   path while leaving the same legacy path intact is not completion.

6. **FOLLOW THE NATIVE GENESIS MODEL.** Prefer `semantic state -> native mapping/piece expansion
   -> Genesis staging -> VBlank commit`, using Rainbow Islands / Sonic 1 BuildSprites structural
   lessons. Never recreate the arcade graphics chip in software under another name.

7. **ANALYSIS SERVES IMPLEMENTATION.** Analysis should resolve the provenance needed to implement.
   Do not turn implementation tasks into analysis-only checkpoints unless there is a genuine
   hardware/semantic impossibility.

8. **DO NOT ASK TIGHE TO RESCOPE A CLEAR GOAL INTO TINY TASKS.** When the requested subsystem is
   clear, determine the necessary internal scope yourself and complete it.

9. **MINIMIZE PAID USAGE.** Model/tool usage and repeated iterations cost Tighe real money. Avoid
   redundant traces, rediscovery, unnecessary builds, verbose restatement, repeated STOP reports
   and low-value intermediate work.

10. **STOP MEANS TRUE BLOCKER.** STOP only when exhaustive evidence demonstrates that the requested
    semantic behavior cannot be determined or implemented without violating a project invariant.
    Difficulty, split ownership, a large call graph, cross-screen reuse, or needing additional
    tracing are not STOP reasons.

11. **DO NOT MISREPRESENT PARTIAL WORK.** A scene-specific bypass, dead-write suppression or
    partial producer conversion must not be described as retirement of the whole subsystem.

12. **KEEP THE CODEBASE MOVING TOWARD DELETION.** The expected trajectory is fewer PC090OJ/PC080SN-
    specific producers, records, scans, mirrors, translators and compatibility branches after each
    relevant task.

13. **PROVE ALL LIVE CONSUMERS BEFORE RETIRING A SHARED PRODUCER.** A shared arcade/legacy producer
    may be disabled, deleted, replaced with RTS/NOP, or have its output discarded **only** after all
    live callers/consumers are enumerated and, for **each**, one of the following is proven:
    (1) its semantic output is reproduced by the new native implementation; or (2) the caller is
    proven dead/unreachable from authoritative arcade behavior. "Not observed in the current test
    window" is not proof of deadness. Existing native ownership in one state does not establish
    ownership in another. A successful build, smoke test, unchanged title SAT, or lack of emulator
    errors is **not** sufficient retirement proof. A shared-producer retirement's standalone report
    **must** include a **consumer coverage matrix** with at least: `caller / semantic use / state(s)
    / old output / complete native owner / runtime-or-static proof / retirement status`. Every live
    row must show a native owner before the shared producer is globally retired. If validation
    cannot naturally reach a state, use external test tooling (not production scaffolding) to reach
    or establish it.

14. **DO NOT USE INERT STUBS AS A SUBSTITUTE FOR NATIVE REPLACEMENT.** An `rts`, NOP, ignored write,
    suppressed call, or empty hook counts as retirement **only** when complete semantic replacement
    is independently proven for every live consumer (per rule 13). Otherwise it is deletion of
    behavior and is forbidden.

---
## Mandatory Task Deliverables and Evidence Discipline

These requirements apply automatically to Andy, Cody, and any other implementation or
research agent. They apply even when a task prompt accidentally fails to restate them.
A prompt omission does not waive a RULES.md requirement.

### 1. Standalone Markdown Report Is Mandatory

Every ROM-producing implementation task must create a standalone permanent report:

`docs/design/<Agent>_buildNNNN_<descriptive_task_name>.md`

Examples:

- `docs/design/Andy_build0265_title_glyph_and_score_formatting.md`
- `docs/design/Cody_build0234_bat_retirement_fix.md`

The report must be created during the same task that produces the build.

`AGENTS_LOG.md` is a summary/index and is **not** a substitute for the standalone report.

Do not use statements such as:

- `Doc: (this entry)`
- `See AGENTS_LOG`
- `report omitted`
- `documentation deferred`

for a ROM-producing task.

A substantive analysis/evidence task that establishes reusable architectural,
provenance, runtime, or reverse-engineering findings must likewise create a standalone
report under `docs/design/`, using a descriptive non-build filename when no ROM is
produced.

Pure documentation-maintenance tasks are exempt unless the task explicitly requests a
separate report.

### 2. Required Build-Report Contents

Every build report must state, at minimum:

- agent and task name;
- baseline build;
- produced build number;
- ROM path;
- SHA-256;
- ROM size;
- build-counter transition;
- opcode-replacement count and canonical coverage when applicable;
- files changed;
- semantic subsystem changed;
- semantic cut used for native replacement;
- legacy PC080SN/PC090OJ code or dependency actually removed;
- legacy code intentionally remaining;
- static proof performed;
- runtime validation performed;
- exact test platform for each runtime test:
  - original arcade MAME,
  - Genesis-driver MAME,
  - BlastEm,
  - Exodus,
  - real hardware,
  - or another explicitly named platform;
- regressions checked;
- unresolved limitations;
- exactly what Tighe must visually or interactively verify;
- STOP status.

Do not claim completion beyond the evidence in the report.

### 3. Final Chat Response Does Not Replace the Report

The agent's final response must summarize the completed work, but the final response is
not the permanent project record.

Write the standalone `.md` report first, then summarize it in the final response.

If a build was produced and the required report does not exist, the task is incomplete.

### 4. Update AGENTS_LOG After Facts Are Final

For implementation/build tasks and reusable evidence tasks, append a concise
`AGENTS_LOG.md` entry only after the result is known.

The log entry must point to the standalone report and must not contain claims stronger
than the report's evidence.

Do not use `AGENTS_LOG.md` as a scratchpad or as the only documentation of a build.

### 4A. Accepted Numbered Builds Require Durable Source Commits

When Tighe accepts a numbered build on real hardware, the exact source state that produced that
artifact must already have, or immediately receive, a durable Git commit before development begins
on any subsequent build. Record the commit SHA as the accepted baseline in the applicable build
report and project log; create an acceptance tag/reference when project policy permits. A candidate
commit must not be called accepted before Tighe's explicit acceptance. Do not begin the next
numbered implementation while the current candidate's acceptance and durable-baseline record remain
unresolved.

### 5. Current Source Is Authority Over Historical Reports

Before modifying a subsystem, inspect the current source tree and current generated
mapping/build artifacts.

Historical reports, old prompts, old builds and prior agent conclusions are evidence,
not proof of current implementation state.

Do not implement from a stale report when the current source can answer the question.

### 6. Address Mapping Must Be Proven

For arcade-PC to Genesis-runtime-PC relationships,
`build/rastan-direct/address_map.json` is authoritative.

Do not assume a simple relocation such as `+0x200` unless membership in a copied region
has first been proven from the current address map.

Every task involving arcade/runtime addresses must clearly distinguish:

- `arcade_pc`
- `runtime_genesis_pc`
- `HW_ADDRESS`
- `Genesis-WRAM`

as applicable.

### 7. Reuse Proven Test Harnesses

Before creating a new MAME input script, tracing wrapper, debugger harness, or equivalent
test mechanism, inspect and reuse the project's existing proven harness when it already
supports the required test.

Do not spend paid usage rediscovering how to:

- coin up;
- press Start;
- move the player;
- attack/jump;
- reach normal attract/gameplay states;
- run existing arcade/Genesis traces.

A new harness is justified only when the existing one cannot collect the required
evidence.

### 8. Identify the Test Platform Explicitly

Never write simply `MAME test`, `runtime test`, or `trace passed` when platform identity
matters.

State whether the evidence came from:

- original Rastan arcade MAME;
- Rastan Genesis ROM under the MAME Genesis driver;
- BlastEm;
- Exodus;
- real Genesis hardware;
- or another named environment.

Arcade behavior and Genesis behavior are different evidence sources and must never be
silently conflated.

### 9. Metrics Must Say Exactly What Was Measured

Do not convert an observed count into a stronger rate or conclusion without proof.

Examples:

- `18 fewer writes during the measured interval` must not become `18 writes/frame`
  unless a per-frame measurement proves it.
- `no hits during this trace` must not become `unreachable`.
- `not observed` must not become `does not exist`.
- a clean emulator smoke test must not become visual correctness proof.

Use precise evidence language.

### 10. Build Number Discipline

Use the Makefile-owned next sequential build number. Do not prescribe, reuse, skip, or
manually invent a numbered build slot.

Do not intentionally create an intermediate numbered ROM merely to discover a coverage
constant, test whether assembly succeeds, or perform analysis that can be done before
the numbered release.

If a numbered ROM artifact is actually produced, its number is consumed and the artifact
must be preserved under the Numbered ROM Artifact Preservation Rule.

### 11. Implementation Tasks Must End With Implementation

When a task requests implementation and a build, provenance work, tracing, Ghidra work,
disassembly inspection and analysis are intermediate steps serving that implementation.

Do not silently redefine an implementation task as:

- research only;
- analysis only;
- a planning checkpoint;
- a smaller unrelated cleanup;
- a dead-code-only build;
- a scene-specific bypass;

unless a true STOP condition under these rules is proven.

### 12. Report the Actual Scope, Not the Requested Scope

The final report must describe what was actually changed.

If the requested subsystem was not fully retired, do not title or describe the result as
though it was.

Use explicit terms such as:

- `partial`
- `not complete`
- `compatibility remains`
- `producer family still active`

when those statements are true.

A successful build and a successful task are not automatically the same thing.

### 13. USER MUST VERIFY Must Be Concrete

For every ROM-producing gameplay or rendering task, the report and final response must
contain a concise `USER MUST VERIFY` section naming the exact observable behaviors Tighe
should test.

Do not merely say:

`verify visually`

or:

`verify no regressions`

State the specific screens, transitions, sprites, palettes, motion, HUD elements, input
sequence, or gameplay behavior affected by the change.

### 14. Do Not Create Documentation Afterthoughts

Documentation is part of completing the task, not optional cleanup after implementation.

Before declaring `Checkpoint complete: YES`, verify:

- required standalone report exists;
- report filename contains the actual build number when a build was produced;
- report describes the final source state;
- AGENTS_LOG points to it when required;
- validation evidence is recorded;
- USER MUST VERIFY is present when applicable.

If any required item is missing, finish it before responding.

---
## Summary

Arcade code is the program.

Genesis is the hardware execution layer.

Nothing may violate this separation.
