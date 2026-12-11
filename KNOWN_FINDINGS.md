# KNOWN_FINDINGS.md

This file is the project's curated long-term memory of durable system-behavior findings about arcade Rastan, the Genesis port, and the hardware behavior relevant to the port. Every agent reads this file at the start of every task. **Curated memory, not exhaustive memory** — bloat is a failure mode.

This file is NOT a task log. It is NOT a build log. It does NOT replace `AGENTS_LOG.md`, `OPEN_ISSUES.md`, or `CLOSED_ISSUES.md`.

## What belongs

- Durable system-behavior facts about arcade Rastan, the Genesis port, or relevant Genesis/68000 hardware.
- Verified addresses, byte sequences, hardware-register behaviors, code-routine purposes that future work must remember to avoid re-deriving.

## What does NOT belong

- Task summaries, "agent X did Y" content, build logs, implementation history.
- Issue bookkeeping (those live in OPEN_ISSUES.md / CLOSED_ISSUES.md).
- Speculative theories unsupported by evidence (those live in design docs).

## Three orthogonal axes

Every entry carries three independent labels.

**Status** (lifecycle). `ACTIVE` — current reading. `SUPERSEDED` — once active, narrowed/refined/replaced by a later finding; kept so older docs don't revive stale interpretations. `RETIRED` — no longer applies to current project state.

**Confidence** (evidence strength). `CONFIRMED` — verified by byte inspection, hash, trace, hardware docs, or multiple independent investigations agreeing. `STRONG` — well supported, no contradicting evidence, partly interpretive. `WORKING_HYPOTHESIS` — current best explanation; may be tested, promoted, demoted, or superseded. Multiple ratings are allowed when parts of one entry differ.

**Applicability** (scope). `GLOBAL` — all project builds/contexts. `BUILD_SPECIFIC`, `ERA_SPECIFIC`, `CONTAMINATED_CONTEXT` — cite specifics where used; contaminated-context findings may not generalize.

## Rediscovery Hazard (binary)

`HIGH` — historically rediscovered or reframed by agents lacking prior knowledge; HIGH entries include a "treat as canonical prior unless contradicted by explicit evidence" instruction in Use as prior. `NORMAL` — ordinary; no special handling.

## Observation vs. interpretation

Findings describe **observable system behavior** — what code does, addresses involved, bytes verified, runtime states measured. Interpretation, causality, and intent belong **only** in labeled "Working hypotheses" or "Use as prior" subsections.

- **BAD:** "The game intentionally resets because bootstrap progression is broken."
- **GOOD:** "Watchdog expires before any observed kick site executes, producing repeated bootstrap re-entry."

The bad version smuggles intent, causality, and characterization into a single sentence presented as fact. The good version is mechanical.

## Entry format

Metadata block mandatory; prose subsections render only when populated.

- **Status / Confidence / Applicability / Rediscovery Hazard** — per the schema above.
- **Addresses** — comma-separated, address-space labeled where applicable.
- **Source Documents** — file paths with section/line where applicable.
- **Related Issues** — comma-separated `OPEN-NNN` / `CLOSED-NNN`, or "(none)".
- **Last verified** — `YYYY-MM-DD` (build context).

Prose subsections:

- **Finding.** Observable system behavior. No interpretation, causality, or intent.
- **Use as prior.** How future agents should treat the finding (HIGH-hazard canonical-prior note lives here).
- **Working hypotheses.** Labeled interpretations not yet CONFIRMED/STRONG; each cites source and confidence.
- **Supersession notes.** Required when older readings have been narrowed/refined/replaced by this entry.

## Maintenance

Agents read this file at the start of every task. Propose updates only for durable system-behavior findings. If current evidence appears to contradict a `CONFIRMED` or `STRONG` finding, STOP and report — do not silently rewrite.

---

## KF-001 — Watchdog/reset routine

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (mechanism, addresses) / WORKING_HYPOTHESIS (OPEN-001+OPEN-004 collapse claim)
- **Applicability:** GLOBAL (rastan-direct, all builds post-determinism-gate)
- **Rediscovery Hazard:** HIGH (repeatedly rediscovered and reframed across project history; treat as canonical prior unless contradicted by explicit evidence)
- **Addresses:** routine 0x0003A180..0x0003A1AC; visible delay loop 0x0003A192 ↔ 0x0003A19C; counter A5+0x2C = WRAM 0x00FF002C; reset path vector sources 0x00000000 (SP) and 0x00000004 (PC); reset target _bootstrap 0x00000202; 11 kick sites (0x0003A5D4, 0x0003A63E, 0x0003AC88, 0x0003ACF2, 0x0003AD22, 0x0003AD5E, 0x0003ADD0; plus 4 tentative deeper sites at 0x0009A3B0/D0, 0x0009A4B0/D0)
- **Source Documents:** docs/design/Andy_polling_loop_investigation.md; docs/design/Andy_BM002_runtime_failure_investigation.md; BM-003 evidence at dist/rastan-direct/bookmarks/build_0076_pc_0x0003A19C/; docs/design/WRAM_memory_map.md (corroborates counter location 0xFF002C); AGENTS_LOG.md (corroborates mechanism via multiple historical entries)
- **Related Issues:** OPEN-001, OPEN-004
- **Last verified:** 2026-05-29 (Build 0077)

**Finding.** A software watchdog routine in the arcade-translated code. The routine tests a counter at 0x00FF002C; if positive, decrements and returns; if zero, runs a ~3.6s delay loop, reloads SP and PC from the reset vectors at 0x00000000 and 0x00000004, and jumps to _bootstrap at 0x00000202. The total cycle (delay + bootstrap restart) is ~4.3s, matching OPEN-004's observed 15-re-entries-in-64s. 11 code sites elsewhere in the ROM write positive values to 0x00FF002C ("kick sites"); 1 site explicitly clears it.

**Use as prior.** Do not frame 0x0003A192 ↔ 0x0003A19C as a mysterious loop or polling wait. The mechanism is established. Investigations involving the boot path or early game-loop run against this ~3.6s deadline. The watchdog mechanism is not itself the defect; the defect is upstream — arcade game-loop progression is failing to reach the kick sites before the counter expires. Investigations should target that upstream progression failure, not re-investigate the watchdog mechanism. The loop body at 0x0003A192 is a D1 countdown via SUBI.L + BNE.S; the MOVE.L $0.W,D0 read returns a constant ROM value and is not a polling read.

**Working hypotheses.** (1) OPEN-001 and OPEN-004 share this as common proximate cause. The math fits and symptoms align, but graphics-pipeline progress per CURRENT_STATE.md and GRAPHICS_STATUS.md complicates the simple reading; the alternative (shared upstream cause but functionally distinct manifestations) has not been ruled out. Per Andy_polling_loop_investigation §5.2. (2) Every bootstrap cycle hits the watchdog routine before any kick site is reached, so the counter (zero from BSS clear) immediately expires. Per Andy_polling_loop_investigation §5.3; explicitly flagged by Andy as hypothesis, not proven by static analysis alone.

**Supersession notes.** Earlier "delay loop" and "soft-reset preamble" characterizations (BM-002 era) describe parts of this mechanism and remain valid as far as they go. The earlier "staged_bg_buffer[0] = 0x0001 is the root cause" reading is superseded — that overlap is one specific path to a zero counter, not the broader cause.

## KF-002 — Bootstrap re-entry cadence (observed)

- **Status:** ACTIVE
- **Confidence:** STRONG
- **Applicability:** BUILD_SPECIFIC (observed in Build 55a/55b issue-window evidence)
- **Rediscovery Hazard:** HIGH (treat as canonical prior unless contradicted by explicit evidence)
- **Addresses:** runtime Genesis PC chain `0x00000202 -> 0x0000022C -> 0x0000024A`
- **Source Documents:** OPEN_ISSUES.md (OPEN-004 body)
- **Related Issues:** OPEN-004, OPEN-001
- **Last verified:** 2026-05-22 (Build 0077)

**Finding.** Runtime re-entry into the bootstrap/startup chain (`0x0202 -> 0x022C -> 0x024A`) was observed repeatedly at roughly 15 cycles per 64 seconds in the cited evidence window.

**Use as prior.** Treat bootstrap re-entry cadence as measured behavior in the cited window, not as a resolved cause statement.

## KF-003 — Watchdog kick-site inventory and progression-failure framing

- **Status:** ACTIVE
- **Confidence:** STRONG
- **Applicability:** GLOBAL (writer inventory) / BUILD_SPECIFIC (observed reachability omission in analyzed Build 0077 window)
- **Rediscovery Hazard:** HIGH (treat as canonical prior unless contradicted by explicit evidence)
- **Addresses:** kick sites `0x0003A5D4`, `0x0003A63E`, `0x0003AC88`, `0x0003ACF2`, `0x0003AD22`, `0x0003AD5E`, `0x0003ADD0`, `0x0009A3B0`, `0x0009A3D0`, `0x0009A4B0`, `0x0009A4D0`; force-expire clear `0x0003AE76`; watchdog counter `0x00FF002C`
- **Source Documents:** docs/design/Andy_polling_loop_investigation.md (§3.1, §4.1-§4.2); docs/design/Andy_first_kick_path_cross_reference.md (Phase 1-3 static cross-reference; Outcome B); docs/design/Andy_predecessor_chain_0x0003AC88.md (backward-trace; Outcome B; 9-node chain + %a5@(44) dual-use)
- **Related Issues:** OPEN-004, OPEN-001
- **Last verified:** 2026-06-11 (Build 0077)

**Finding.** The `%a5@(44)` (`0x00FF002C`) writer inventory includes 11 positive-value kick sites, 5 decrement sites, and one explicit force-expire clear site (`CLRW` at `0x0003AE76`). In the analyzed Build 0077 observation window, sampled execution included interrupt/helper excursions but did not include the known kick-site region. Static cross-reference of Build 0077 (Andy, `docs/design/Andy_first_kick_path_cross_reference.md`) identifies the path from reset to any kick site as `reset → init → main loop → Level-5 VBlank → state-machine dispatcher → handler containing the kick`. The arcade main loop at `0x3B07E` and its Genesis-translated equivalent at `0x3B27E` are byte-perfect translated-flow equivalents through the watchdog test wrapper at arcade `0x39FA8` / Genesis `0x3A1A8`. The WRAM rebase from arcade `0x10C000` to Genesis `0xFF0000` is a translation patch that preserves the `%a5@(44)` watchdog-counter invariant. No causally-meaningful static divergence is identifiable on the path from reset to a kick site; reachability is determined at runtime by VBlank dispatch and state-machine progression.

**Use as prior.** Use this as a two-part prior: writer inventory is a stable mechanism fact; sampled non-reachability is window-scoped evidence. When investigating non-reachability of kicks, do NOT search for a static divergence in the reset-to-main-loop layers — they are translation-equivalent. Focus instead on Level-5 VBlank vector setup, VBlank dispatcher entry, and state-machine initial conditions. The concrete predecessor chain to the first kick `0x0003AC88` (Andy, `docs/design/Andy_predecessor_chain_0x0003AC88.md`) is: Genesis Level-6 VBlank vector → `0x700c2` (servicing helpers) → `jmp 0x3a208` (arcade VBlank handler) → master dispatch on `%a5@(0)` at `0x3a256` (state 0 → `0x3abfe`) → title dispatcher gated on `%a5@(44)==0`, sub-dispatch on `%a5@(2)` (0) and `%a5@(4)` (1) → handler `0x3ac54` → kick `0x3ac88`. The chain is translated-flow equivalent arcade↔Genesis; the only byte difference is reachability-neutral NOP elision of arcade hardware writes (`0x350008`, `0x3c0000`) at the VBlank entry. The counter `%a5@(44)` is dual-use: the title dispatcher at `0x3abfe` decrements it each frame and dispatches only at zero, the same cell the KF-001 watchdog tests for expiry.

## KF-004 — runtime_genesis_pc equals cartridge ROM file offset

- **Status:** ACTIVE
- **Confidence:** CONFIRMED
- **Applicability:** GLOBAL
- **Rediscovery Hazard:** HIGH (treat as canonical prior unless contradicted by explicit evidence)
- **Addresses:** runtime Genesis PC `N` maps to ROM file offset `N` (example: `0x03A19C`)
- **Source Documents:** docs/design/Andy_BM002_runtime_failure_investigation.md (§1.2)
- **Related Issues:** CLOSED-010, CLOSED-011
- **Last verified:** 2026-05-22 (Build 0077)

**Finding.** CPU fetch at runtime Genesis PC `N` reads cartridge ROM bytes at file offset `N` in this port context.

**Use as prior.** Any bookmark or trace interpretation that breaks this identity is suspect until proven otherwise.

## KF-005 — Retired BM-001/BM-002 cycles exhibit target-space mismatch (evidence not trustworthy at face value)

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (BM-002 mismatch) / STRONG (BM-001 same fault class)
- **Applicability:** CONTAMINATED_CONTEXT (retired BM-001/BM-002 evidence)
- **Rediscovery Hazard:** HIGH (treat as canonical prior unless contradicted by explicit evidence)
- **Addresses:** BM-002 arcade_pc `0x03A19C` translated write offset `0x03A39C` vs trace/runtime `0x03A19C`; BM-001 arcade_pc `0x055948` translated write offset `0x055B48` vs trace/runtime `0x055948`
- **Source Documents:** docs/design/Andy_BM002_runtime_failure_investigation.md (§5.1, §6.1)
- **Related Issues:** CLOSED-010
- **Last verified:** 2026-05-22 (Build 0077)

**Finding.** Retired BM-001/BM-002 cycle evidence contains target-space mismatch between where activators were written and where runtime PCs were executed.

**Use as prior.** Do not treat BM-001/BM-002 Outcome-B-style non-hits as reachability evidence without first correcting for the target-space mismatch.

## KF-006 — identity_offset is 0x200 across current arcade_copy segments

- **Status:** ACTIVE
- **Confidence:** CONFIRMED
- **Applicability:** ERA_SPECIFIC (current `address_map.json` configuration)
- **Rediscovery Hazard:** NORMAL
- **Addresses:** translation constant `identity_offset = 0x200`
- **Source Documents:** docs/design/Andy_OPEN012_bookmark_coordinate_model_design.md (§1.1)
- **Related Issues:** CLOSED-010
- **Last verified:** 2026-05-22 (Build 0077)

**Finding.** In the current mapping configuration, all `arcade_copy` segments use `identity_offset = 0x200` and no alternate identity offset is present.

## KF-007 — bookmarks_v2 writes activators using trace PC verbatim

- **Status:** ACTIVE
- **Confidence:** CONFIRMED
- **Applicability:** GLOBAL
- **Rediscovery Hazard:** HIGH (treat as canonical prior unless contradicted by explicit evidence)
- **Addresses:** bookmark target `runtime_genesis_pc`; write location ROM file offset `runtime_genesis_pc`
- **Source Documents:** docs/design/Andy_OPEN012_bookmark_coordinate_model_design.md (§2.4, §3.1)
- **Related Issues:** CLOSED-010, CLOSED-011
- **Last verified:** 2026-05-22 (Build 0077)

**Finding.** Under `bookmarks_v2`, trace PC is used verbatim as `runtime_genesis_pc`, and activator bytes are written at that same ROM file offset without bookmark-side arithmetic.

## KF-008 — WRAM ownership split (arcade workram vs Genesis BSS)

- **Status:** ACTIVE
- **Confidence:** STRONG
- **Applicability:** ERA_SPECIFIC (WRAM map documented in source)
- **Rediscovery Hazard:** NORMAL
- **Addresses:** arcade workram `0xFF0000..0xFF3FFF`; Genesis BSS ownership starting `0xFF4000..`
- **Source Documents:** docs/design/WRAM_memory_map.md (Address Space Overview)
- **Related Issues:** (none)
- **Last verified:** 2026-05-22 (Build 0077)

**Finding.** The documented WRAM ownership split assigns `0xFF0000..0xFF3FFF` to arcade workram domain and `0xFF4000..` to Genesis BSS domain.

## KF-009 — Diagnostic bookmark helper location and bytes

- **Status:** ACTIVE
- **Confidence:** CONFIRMED
- **Applicability:** GLOBAL
- **Rediscovery Hazard:** NORMAL
- **Addresses:** helper runtime Genesis PC `0x00071C78`; bytes `60 FE`
- **Source Documents:** docs/design/Cody_BM003_insert.md; docs/design/Cody_BM003_revert.md
- **Related Issues:** OPEN-014
- **Last verified:** 2026-05-22 (Build 0077)

**Finding.** The diagnostic helper `genesistan_diag_bookmark` is located at `0x00071C78` and uses `60 FE` (`BRA -2`) as its parked-loop body.

## KF-010 — Plane mapping: BG → Plane B, FG → Plane A

- **Status:** ACTIVE
- **Confidence:** STRONG
- **Applicability:** ERA_SPECIFIC (documented direct-model mapping)
- **Rediscovery Hazard:** NORMAL
- **Addresses:** VRAM Plane B base `0xC000`; Plane A base `0xE000`
- **Source Documents:** AGENTS.md (VDP Layer Mapping)
- **Related Issues:** OPEN-001
- **Last verified:** 2026-05-22 (Build 0077)

**Finding.** The documented layer mapping places arcade BG on Genesis Plane B and arcade FG on Genesis Plane A.

## KF-011 — Frame ownership: arcade Level-5 VBlank owns progression

- **Status:** ACTIVE
- **Confidence:** STRONG
- **Applicability:** GLOBAL
- **Rediscovery Hazard:** HIGH (treat as canonical prior unless contradicted by explicit evidence)
- **Addresses:** N/A
- **Source Documents:** ARCHITECTURE.md (Frame Ownership / VBlank Behavior)
- **Related Issues:** (none)
- **Last verified:** 2026-05-22 (Build 0077)

**Finding.** Frame progression is owned by arcade Level-5 VBlank; Genesis-side VBlank is servicing-only (staged commit / DMA) and must not own gameplay progression.

## KF-012 — Interrupt enable site and ENABLE-then-CLEAR ordering

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (first IMASK lowering site) / STRONG (observed ENABLE-then-CLEAR ordering)
- **Applicability:** GLOBAL
- **Rediscovery Hazard:** NORMAL
- **Addresses:** Genesis boot enable `boot.s:160` (`move.w #0x2000,%sr`); arcade enable site `arcade_pc 0x03B07A`; startup clear site `0x03AEFC`
- **Source Documents:** docs/design/Andy_interrupt_enable_timing.md (Phase 3, summary)
- **Related Issues:** (none)
- **Last verified:** 2026-05-22 (Build 0077)

**Finding.** On the analyzed cold-boot path, first IMASK lowering occurs in Genesis bootstrap before arcade startup enable-site processing, yielding observed ENABLE-then-CLEAR ordering.

## KF-013 — Text producer dispatch fires inside VBlank handler

- **Status:** ACTIVE
- **Confidence:** STRONG
- **Applicability:** GLOBAL
- **Rediscovery Hazard:** NORMAL
- **Addresses:** text dispatch entry `0x0003BB48`; VBlank handler region around `0x0003A008`
- **Source Documents:** docs/design/rastan_vblank_and_vdp_buffer_architecture.md (Key Finding)
- **Related Issues:** OPEN-001
- **Last verified:** 2026-05-22 (Build 0077)

**Finding.** The primary text dispatch path (`0x3BB48`) is called from inside the VBlank interrupt handler for title/text selectors.

## KF-014 — PC080SN tile LUT O(1) lookup contract

- **Status:** ACTIVE
- **Confidence:** STRONG
- **Applicability:** GLOBAL
- **Rediscovery Hazard:** NORMAL
- **Addresses:** LUT tile-code domain `0x0000..0x3FFF`
- **Source Documents:** docs/design/pc080sn_tilemap_architecture.md (§2a)
- **Related Issues:** (none)
- **Last verified:** 2026-05-22 (Build 0077)

**Finding.** The PC080SN tile-LUT path pre-assigns VRAM slots for strip-table-reachable tile codes and uses direct LUT lookup at runtime (no per-hit lookup DMA work).

## KF-015 — Scroll model: full-plane with raw-Y negation plus +8 vertical bias, no per-line

- **Status:** ACTIVE
- **Confidence:** STRONG
- **Applicability:** GLOBAL
- **Rediscovery Hazard:** NORMAL
- **Addresses:** WRAM/A5 offsets `0x10EC`, `0x10EE`, `0x10AE`, `0x10B0`
- **Source Documents:** docs/design/pc080sn_tilemap_architecture.md (Scroll System); docs/design/build317_scroll_wram_staging_and_single_commit.md; docs/design/Cody_build0165_visual_issue_ledger_and_scroll_trace.md
- **Related Issues:** OPEN-017
- **Last verified:** 2026-07-13 (Build 0166 vertical-scroll sign fix)

**Finding.** Documented scroll commit uses full-plane BG/FG scroll values and does not use per-scanline scroll mode. For vertical scroll, raw PC080SN BG/FG Y source words (`a5+0x10EE` / `a5+0x10B0`) must be converted to Genesis VSRAM convention as `-raw + VDP_DISPLAY_ORIGIN_Y_BIAS` (bias currently `+8`), not committed raw with bias only. Build 0165 proved the raw source/staged Y values matched arcade directionally while Genesis VSRAM publication used the wrong sign; Build 0166 restored the negation in `vdp_commit_scroll`.

## KF-016 — Title-state VBlank sprite-RAM clear pattern

- **Status:** ACTIVE
- **Confidence:** STRONG
- **Applicability:** GLOBAL
- **Rediscovery Hazard:** NORMAL
- **Addresses:** clear-loop site around runtime Genesis PC `0x0003AD4C`; arcade sprite RAM region `0x00D00000`
- **Source Documents:** docs/design/rastan_vblank_and_vdp_buffer_architecture.md (Sprite RAM Clear)
- **Related Issues:** (none)
- **Last verified:** 2026-05-22 (Build 0077)

**Finding.** The title-state VBlank sequence includes sprite RAM clear writes using `0x00000100` off-screen Y marker semantics across clear loops.

## KF-017 — opcode_replace strict invariants under bookmarks_v2

- **Status:** ACTIVE
- **Confidence:** CONFIRMED
- **Applicability:** GLOBAL
- **Rediscovery Hazard:** NORMAL
- **Addresses:** invariant counts `94` sites, coverage `0x17CAEC`
- **Source Documents:** docs/design/Cody_OPEN012_OPEN013_implementation.md (A3, A5)
- **Related Issues:** CLOSED-011
- **Last verified:** 2026-05-22 (Build 0077)

**Finding.** Under `bookmarks_v2`, opcode_replace invariants remain strict canonical values (`94` sites, `0x17CAEC` coverage) in all build modes, including diagnostic runs.

## KF-018 — Bookmark schema validation: legacy forms fail-closed, failure IDs disambiguated

- **Status:** ACTIVE
- **Confidence:** CONFIRMED
- **Applicability:** GLOBAL
- **Rediscovery Hazard:** NORMAL
- **Addresses:** failure IDs `GATE_FAIL_LEGACY_BOOKMARK_SCHEMA`, `GATE_FAIL_2_5_BOOKMARK_SCHEMA_VALIDATION`
- **Source Documents:** docs/design/Cody_OPEN012_OPEN013_implementation.md (A2, A5, failure-ID table)
- **Related Issues:** CLOSED-011
- **Last verified:** 2026-05-22 (Build 0077)

**Finding.** Legacy bookmark schema forms (`diagnostic_bookmarks`, `opcode_replace.bookmark_cycle`) are rejected fail-closed, and schema-validation failures are emitted under disambiguated failure IDs with distinct meanings.

## KF-019 — MAME tracer parked-helper sampling gap

- **Status:** ACTIVE
- **Confidence:** CONFIRMED
- **Applicability:** GLOBAL (instrumentation-path limitation) / BUILD_SPECIFIC (BM-003 sampled-trace instance)
- **Rediscovery Hazard:** HIGH (treat as canonical prior unless contradicted by explicit evidence)
- **Addresses:** helper `0x00071C78`; MAME exit summary final PC `0x071C7A`
- **Source Documents:** OPEN_ISSUES.md (OPEN-014); AGENTS_LOG.md (BM-003 Insert/Revert entries)
- **Related Issues:** OPEN-014
- **Last verified:** 2026-05-22 (Build 0077)

**Finding.** In BM-003, helper park was confirmed by Exodus observation and MAME exit summary, while sampled MAME trace lines did not directly capture parked-helper PCs.

**Use as prior.** Treat sampled MAME-trace helper non-appearance as an instrumentation caveat unless paired with explicit currency and corroborating evidence.

## KF-020 — FG sentinel and overlay contamination invalidates Plane-A and text-pipeline evidence

- **Status:** ACTIVE
- **Confidence:** STRONG
- **Applicability:** CONTAMINATED_CONTEXT
- **Rediscovery Hazard:** HIGH (treat as canonical prior unless contradicted by explicit evidence)
- **Addresses:** N/A
- **Source Documents:** Master Diagnostic Debt.md (§2.1)
- **Related Issues:** (none)
- **Last verified:** 2026-05-22 (Build 0077)

**Finding.** When FG sentinel and overlay diagnostics are active, Plane A/text-pipeline conclusions from those runs are non-trustworthy.

**Use as prior.** Evidence gathered under this contamination class requires explicit decontamination or independent corroboration before promotion to canonical behavior claims.

## KF-021 — Combined sprite-renderer-early-return and SAT-DMA suppression masks sprite output

- **Status:** ACTIVE
- **Confidence:** STRONG
- **Applicability:** CONTAMINATED_CONTEXT
- **Rediscovery Hazard:** HIGH (treat as canonical prior unless contradicted by explicit evidence)
- **Addresses:** N/A
- **Source Documents:** docs/design/Andy_diagnostic_debt_audit.md (High-Risk Contaminants)
- **Related Issues:** (none)
- **Last verified:** 2026-05-22 (Build 0077)

**Finding.** If sprite-renderer early-return and SAT DMA suppression are both active, visible sprite output can be fully masked regardless of upstream sprite-generation behavior.

**Use as prior.** Sprite-layer conclusions from such runs are non-diagnostic until the contamination pair is removed.

## KF-022 — TC0040IOC input registers are active-low

- **Status:** ACTIVE
- **Confidence:** CONFIRMED
- **Applicability:** GLOBAL
- **Rediscovery Hazard:** NORMAL
- **Addresses:** `0x390001`, `0x390003`, `0x390005`, `0x390007`, `0x390009`, `0x39000B`
- **Source Documents:** docs/design/TC0040IOC_specifications.md (register map/convention)
- **Related Issues:** (none)
- **Last verified:** 2026-05-22 (Build 0077)

**Finding.** TC0040IOC input reads are active-low byte semantics: open/unpressed reads `1`, asserted/pressed reads `0`.

## KF-023 — TC0040IOC 0x380000 control-write semantics (coin lockout, flip-screen)

- **Status:** ACTIVE
- **Confidence:** STRONG
- **Applicability:** GLOBAL
- **Rediscovery Hazard:** NORMAL
- **Addresses:** control write target `0x380000`
- **Source Documents:** docs/design/TC0040IOC_specifications.md (§3.5)
- **Related Issues:** (none)
- **Last verified:** 2026-05-22 (Build 0077)

**Finding.** Writes to TC0040IOC control target `0x380000` carry control semantics that include coin-lockout and flip-screen state handling in the documented map.

## KF-024 — Rastan DIP defaults: DIP1=0x01, DIP2=0x00 for non-flipped upright

- **Status:** ACTIVE
- **Confidence:** STRONG
- **Applicability:** GLOBAL
- **Rediscovery Hazard:** NORMAL
- **Addresses:** DIP ports `0x390009`, `0x39000B`
- **Source Documents:** docs/design/Andy_rastan_dip_defaults_and_flip_behavior.md (§5.3, §9)
- **Related Issues:** (none)
- **Last verified:** 2026-05-22 (Build 0077)

**Finding.** For documented non-flipped upright defaults, active-high interpreted values are DIP1 `0x01` and DIP2 `0x00` after inversion.

## KF-025 — 0xDFFFFE is unmapped open-bus (not watchdog/control)

- **Status:** ACTIVE
- **Confidence:** STRONG
- **Applicability:** GLOBAL
- **Rediscovery Hazard:** NORMAL
- **Addresses:** `0xDFFFFE`; watchdog/control comparison target `0x3C0000`
- **Source Documents:** docs/design/Andy_dffffe_hardware_identification.md (§5)
- **Related Issues:** (none)
- **Last verified:** 2026-05-22 (Build 0077)

**Finding.** `0xDFFFFE` is classified as unmapped open-bus in the analyzed hardware mapping context and is distinct from watchdog/control register paths.

## KF-026 — PC090OJ runtime write surface not fully statically enumerable

- **Status:** ACTIVE
- **Confidence:** STRONG
- **Applicability:** GLOBAL
- **Rediscovery Hazard:** NORMAL
- **Addresses:** representative pointer-indexed write path around runtime Genesis PCs `0x41BF8..0x41C1C`
- **Source Documents:** docs/design/Andy_pc090oj_full_subsystem_design.md (§1.3, §3, §9)
- **Related Issues:** OPEN-006
- **Last verified:** 2026-05-22 (Build 0077)

**Finding.** Static analysis alone does not fully enumerate PC090OJ write surfaces because pointer-indexed runtime addressing contributes write destinations that require trace evidence.

## KF-027 — Rastan sound queue silently drops commands on full

- **Status:** ACTIVE
- **Confidence:** STRONG
- **Applicability:** GLOBAL
- **Rediscovery Hazard:** NORMAL
- **Addresses:** WRAM queue range `a5+0x292..0x297`
- **Source Documents:** docs/design/Andy_rastan_sound_command_execution_verified.md (queue behavior, edge case)
- **Related Issues:** (none)
- **Last verified:** 2026-05-22 (Build 0077)

**Finding.** The documented 6-slot sound queue silently drops new command bytes when all slots are occupied (no overflow flag).

### KF-028 — Genesis input mirror wiring exposes unrelocated title-text descriptor table

Status: ACTIVE
Confidence: CONFIRMED (input-mirror static facts; descriptor relocation/data facts; faulting instructions + crash records; Build 0091 helper precondition facts) / STRONG (U3 tool-gap classification; hook-behavior classification)
Applicability: BUILD_SPECIFIC (Build 0077 baseline, KF-028 input-shim wiring patched ROM, and OPEN-016 Part 2 Build 0091)
Rediscovery Hazard: HIGH (treat as canonical prior unless contradicted by explicit evidence)
Addresses: input mirror `0xff60fc..0xff6100` including `0xff60ff`; shim writer `0x711ac`; shim entry `0x710ca` / patched symbol `0x710ce`; intended caller `_vblank_service` runtime `0x700c2`; state gate `0x3ad96`; state-3 writer `0x3add6`; title handler `0x3acc6..0x3accc`; glyph/string renderer `0x3bd48`; faulting write `0x3bd66`; descriptor-pointer table `0x3bd7c`; `table[65]` at `0x3be80`; stale pointer `0x0003c246`; relocated descriptor `0x3c446`; fault address/text bytes `0x50205741` (`"P WA"`); Build 0091 helper fault write `runtime_genesis_pc 0x00070794`; stacked PC `0x00070796`; shared FG-staging helper `runtime_genesis_pc 0x000707bc`; `staged_fg_buffer` WRAM `0x00ff501a`; Build 0091 fault address `0x00000f41`
Source Documents: docs/design/Andy_0xff60ff_input_shim_audit.md (input mirror static audit; Outcome A); docs/design/Andy_0x710ca_call_site_investigation.md (intended shim caller); docs/design/Andy_kf028_real_fault_triage.md (real crash record; faulting instruction); docs/design/Andy_kf028_glyph_renderer_caller_trace.md (caller/d0/table chain); docs/design/Andy_kf028_title_text_descriptor_provenance.md (U3 provenance/root); docs/design/Andy_build_0091_helper_crash_triage.md (Build 0091 helper crash; hook behavior bug); BM-007 evidence at dist/rastan-direct/bookmarks/build_0077_pc_0x0003ADD6/ (runtime corroboration)
Related Issues: OPEN-001, OPEN-004, OPEN-015, OPEN-016
Last verified: 2026-06-19 (Build 0091 / OPEN-016 Part 2 ROM)

**Finding.** In Build 0077, the arcade TC0040IOC input mirror at Genesis WRAM `0xff60fc..0xff6100` is neither initialized nor updated: its sole writer is `0x711ac` inside the controller-poll shim at `0x710ca`, the shim was unreferenced, and the mirror lies in the boot-clear gap `0xff60fa..0xff6103`. Wiring the shim into `_vblank_service` changes execution from watchdog/state-3 routing into main-loop / Level-6 VBlank / title sub-state execution. In that newly reached title path, `0x3acc6` loads `d0=65`, `0x3acc8` calls glyph/string renderer `0x3bd48`, and stack breadcrumb `0x3accc` is the return address from that call. The renderer computes `idx=d0&0x7f=65`, reads `table[65]` from `0x3be80` in table `0x3bd7c`, gets stale Genesis value `0x0003c246`, loads descriptor pointer `0x3c246`, and reads `descriptor[0]=0x50205741` (`"P WA"`, odd text bytes). The faulting instruction is `0x3bd66: movew %d2,%a1@+`; crash-frame IR `0x32c2` matches that instruction and SSW confirms a write. The address error is therefore text data being used as the renderer destination pointer. OPEN-016 Part 2 Build 0091 adds `genesistan_hook_glyph_renderer_3bd48` to route the title glyph renderer's PC080SN FG writes into `staged_fg_buffer`, and the Build 0091 ROM faults with an ADDRESS ERROR write at `runtime_genesis_pc 0x00070794`. The instruction is `move.w %d1,(0,%a6,%d2.w)`; crash-frame IR `0x3d81` matches the instruction and extension word `0x2000`, stacked PC `0x00070796` points at the extension word per the m68k group-0 imprecise-PC convention, stacked SR is `0x2700`, SSW is `0x000d` (write, supervisor data), and the fault address is odd low address `0x00000f41`.

**Build 0153 extension (embedded-pointer class generalised).** The same OPEN-016/KF-028 embedded absolute data-pointer relocation class also covers the GAMEPLAY scene-asset pointer tables. `specs/rastan_direct_remap.json` `absolute_long_pointer_tables` now declares three per-stage/substage tables consumed by the gameplay scene loader R_c (arcade 0x059DE8) and its sub-loaders: arcade 0x059EC8 (palette, 6 entries) -> genesistan_palette_hook_59ad4; arcade 0x059C9A (PC080SN BG/tile patterns, 6 entries); arcade 0x059F1E (substage layout, 4 entries). Rule for identifying such a table: a run of embedded 24-bit ROM-address longwords indexed by a `movea.l #table,aN; movea.l (aN,dM),aN` loader, bounded by the first non-ROM-pointer longword (code or a pointed-to data block); relocate each in-window entry by the copy delta (+0x200). Distinguish from word/byte count tables (e.g. 0x05A0BC) and from code bytes that resemble pointers (0x30FC/0x4E75). Instruction-operand relocation remains a separate class and is unchanged.

**Use as prior.** Treat the original input-mirror bug and the later title-text crash as sequential findings in the same KF-028 arc: wiring the shim is required and correct, but it exposes a downstream title-text translation gap. Do not classify the `0x3bd66` crash as a `+4` layout-shift artifact: the renderer/table/descriptors are below the `0x700c6` insertion point, and Outcome A is not supported. Do not classify it as U1: `d0=65` is a hardcoded arcade immediate. Do not classify it as U2 for this crash: arcade descriptor data is valid and descriptors were correctly relocated. The root is U3: the arcade ROM blob moved by `+0x200`, descriptors such as arcade `0x3c246` became Genesis `0x3c446` with valid header `0x00c0914c | 0x0000 | "OTHERW..."`, but the embedded absolute descriptor-pointer table at Genesis `0x3bd7c` was not relocated. Its entries remain byte-identical to the arcade table, so `table[65]` stayed `0x0003c246` instead of `0x0003c446`. `postpatch_lenient.py` relocates absolute targets in instruction operands, not absolute longword pointers embedded in data tables. Treat the Build 0091 `0x00070794` crash as classification A, a hook behavior bug in `genesistan_hook_glyph_renderer_3bd48`, not as a shared-helper/staging-data fault: `.Lgr_store_cell` calls the shared FG-staging store helper `.Ltw_store_from_components_at_a2` at `runtime_genesis_pc 0x000707bc` without preloading `%a3=genesistan_pc080sn_tile_vram_lut`, `%a5=genesistan_pc080sn_attr_lut`, or `%a6=staged_fg_buffer` (WRAM `0x00ff501a`). Existing `genesistan_hook_text_writer_*` hooks, including `_3c550` at `tilemap_hooks.s:1090` and `_3c586` at `tilemap_hooks.s:1122`, satisfy that precondition before calling the helper; the glyph hook omits it, so `%a6` holds stale arcade-renderer context and the helper writes through the low odd address `0x00000f41`. The fix locus for this crash is the glyph hook register setup, not the shared store helper. Cross-reference KF-013 (VBlank/title text dispatch), KF-010 (FG maps to Plane A), OPEN-015 (crash-handler defects that required WRAM crash-record decoding), and OPEN-016 (embedded data-pointer relocation gap and Part 2 hook).

**Supersession notes.** Earlier KF-028 wording treated the intended shim caller as an open dropped-vs-never-wired question. Andy's call-site investigation classifies it as a never-wired Genesis-side gap: `rastan_direct_update_inputs` should be called from `_vblank_service` before the `jmp 0x3a208` handoff. The post-wiring address-error crash does not invalidate the shim fix; it exposes the unrelocated title-text descriptor-pointer table.

---


## KF-029 — Build 0094 FG cell-composition fix produces nonzero staged cells

- **Status:** ACTIVE
- **Confidence:** CONFIRMED
- **Applicability:** BUILD_SPECIFIC (Build 0094, `rastan-direct`)
- **Rediscovery Hazard:** HIGH (treat as canonical prior unless contradicted by explicit evidence)
- **Addresses:** title producer `runtime_genesis_pc 0x0003ACAE`; first render call `runtime_genesis_pc 0x0003ACB6`; FG store `runtime_genesis_pc 0x00070794`; compose-site instructions `runtime_genesis_pc 0x000707DA`, `0x000707DC`, `0x000707E0`; FG range gate `runtime_genesis_pc 0x000707E6`; staged FG buffer `WRAM 0x00FF501A`
- **Source Documents:** docs/design/Cody_tilemap_hooks_rebuild_dependency_fix.md; states/traces/build_0094_title_producer_entry_window_trace_20260622_183218/title_producer_runtime_analysis.md; docs/design/Cody_fg_cell_composition_fix_build.md
- **Related Issues:** OPEN-016, OPEN-001
- **Last verified:** 2026-06-22 (Build 0094)

**Finding.** In Build 0094 (`dist/rastan-direct/rastan_direct_video_test_build_0094.bin`, SHA256 `558c88b39b359af7ee1f2cee1fa2318dde34b20ebfab7d25e25c0a18e0a819e2`), preserving `%d7` across `.Ltw_translate_attr` in `.Ltw_compose_d1_from_d0_d2` fixes the previously observed zero-cell mechanism. The produced ROM contains the Option B instructions at `0x707DA` (`move.w %d7,-(%sp)`), `0x707DC` (`bsr 0x70752`), and `0x707E0` (`move.w (%sp)+,%d1`). Runtime title-entry trace records producer `0x3ACAE` hit once, first render `0x3ACB6` hit once, FG range gate `0x707E6` hit 258 times, and FG store `0x70794` hit 258 times with `%a6=0x00FF501A` and in-buffer offsets. Build 0094 produced 213 nonzero composed `%d1` stores and 45 zero stores; Build 0092 had 258 stores all `%d1=0x0000`.

**Use as prior.** Store-time `%d1` at `0x70794` is a composed Genesis cell word, not raw ASCII. Do not expect literal text bytes at the store point. The 45 zero stores are a raw observed count only and are not classified as a defect without further evidence.

## KF-030 — `total_genesis_bytes_covered` is finalized address-map coverage, not per-helper semantic growth

- **Status:** ACTIVE
- **Confidence:** CONFIRMED
- **Applicability:** GLOBAL (current `rastan-direct` postpatch invariant model)
- **Rediscovery Hazard:** HIGH (treat as canonical prior unless contradicted by explicit evidence)
- **Addresses:** invariant `total_genesis_bytes_covered`; `genesis_only` wrapper segment `0x070000..len(rom_bytes)`
- **Source Documents:** docs/design/Cody_fg_cell_composition_fix_build.md; docs/design/Cody_tilemap_hooks_rebuild_dependency_fix.md; tools/translation/postpatch_startup_rom.py:643-683; tools/translation/postpatch_startup_rom.py:1958-1974; tools/translation/postpatch_startup_rom.py:1979-2006
- **Related Issues:** CLOSED-008, OPEN-016
- **Last verified:** 2026-06-22 (Build 0094)

**Finding.** `total_genesis_bytes_covered` is the sum of finalized address-map segment coverage and must equal final ROM length. In `rastan-direct`, the native helper area is represented as one `genesis_only` wrapper segment, not as per-helper symbol spans. Helper-local instruction growth does not move `total_genesis_bytes_covered` unless final ROM length changes.

**Use as prior.** Do not treat helper-local semantic growth as requiring a `total_genesis_bytes_covered` change. Verify the produced ROM's bytes/disassembly and branch references directly when helper-local code shifts inside the wrapper segment.

## KF-031 — Build 0093 stale assembler object recurrence and Build 0094 assembler rebuild hardening

- **Status:** ACTIVE
- **Confidence:** CONFIRMED
- **Applicability:** BUILD_SPECIFIC (invalid Build 0093 / fixed Build 0094) / ERA_SPECIFIC (Makefile timestamp-based assembler rules before Build 0094 hardening)
- **Rediscovery Hazard:** HIGH (treat as canonical prior unless contradicted by explicit evidence)
- **Addresses:** stale object `apps/rastan-direct/out/tilemap_hooks.o`; edited source `apps/rastan-direct/src/tilemap_hooks.s`; Build 0093 SHA `4cc782854a40ccf3333ec8ecbe40f71a7617201576c124b60b49e5008fdd20e2`; Build 0094 SHA `558c88b39b359af7ee1f2cee1fa2318dde34b20ebfab7d25e25c0a18e0a819e2`
- **Source Documents:** docs/design/Cody_fg_cell_composition_fix_build.md; docs/design/Cody_tilemap_hooks_rebuild_dependency_fix.md; CLOSED_ISSUES.md (CLOSED-008 post-closure addendum)
- **Related Issues:** CLOSED-008, OPEN-016
- **Last verified:** 2026-06-22 (Build 0094)

**Finding.** Invalid Build 0093 linked a stale `tilemap_hooks.o` that was newer than the edited `tilemap_hooks.s`, producing a ROM byte-identical to Build 0092 despite the source edit. Build 0094 fixed this sibling build-integrity recurrence by forcing assembler object rebuilds and verified that the produced ROM contains the Option B compose-site instructions.

**Use as prior.** Classify this as a sibling recurrence of CLOSED-008's stale-input/determinism class, not the same original missing-`.incbin` prerequisite root. For assembler-source changes in this era, verify the produced ROM/disassembly rather than trusting source diffs alone.

## KF-032 — Raw copied arcade PC080SN writes must route through Genesis staging, not VDP mirror

- **Status:** ACTIVE
- **Confidence:** CONFIRMED
- **Applicability:** GENERAL (any verbatim-copied arcade write to PC080SN/PC090OJ hardware space)
- **Rediscovery Hazard:** HIGH (MAME-tolerant; BlastEm/Nomad/real-HW fatal — symptom hides on the common dev emulator)
- **Addresses:** Class-A confirmed instances — (1) PC080SN per-line scroll-RAM raw fill: raw primitive `runtime_genesis_pc 0x0003AF3C` called from `0x0003B15E`/`0x0003B16E` with A0=`HW_ADDRESS 0x00C04000`/`0x00C0C000` (Build 0106 HV-crash root cause); (2) story comma/special glyph: `runtime_genesis_pc 0x0003ACEA` = `arcade_pc 0x0003AAEA` (`arcade_copy` seg `0x03AB20..0x03AD00`), `move.w #0x2749,0x00C09172`, FG row17/col28, tile `0x2749 → slot 0x0039`.
- **Source Documents:** docs/design/Andy_build_0105_hv_counter_root_cause_fix_design.md; docs/design/Cody_build_0106_correction_taito_arcade_intent_paren_lut.md; docs/design/Cody_build_0106_c09172_writer_watchpoint.md; docs/design/Andy_build_0106_fixed_tile_findings_canonicalization.md
- **Related Issues:** OPEN-005, OPEN-018, OPEN-017
- **Last verified:** 2026-06-26 (Build 0106)

**Finding.** Verbatim-copied arcade `move.w`/`move.l` writes (and raw fill loops) targeting `HW_ADDRESS 0x00C00000..0x00C0FFFF` (PC080SN) or `0x00D00000..0x00D007FF` (PC090OJ) execute on Genesis as raw 68000 writes into VDP-mirror space. Because `(address & 0x1F)` can select the read-only HV-counter port (offset 0x08), strict targets fatal ("Illegal write to HV Counter port 8"); even when they don't crash, the cell never reaches Genesis staging and renders blank. These writes must route through the PC080SN/PC090OJ dispatch/staging path or a named site-specific staging helper, preserving arcade intent.

**Use as prior.** Do NOT fix by NOP/suppression, VDP-port sanitizer, suppressing 0xC00008, MAME-tolerance mimicry, or dropping the write unless arcade intent is proven irrelevant — route the intent to staging. Scan for sibling raw writes/fills; fixing one site commonly exposes the next (e.g. the C0C000 scroll clear and the inline title producer `0x0003B392`). This is the same class as the Build 0106 scroll-RAM HV crash and the story-comma write.

**Build 0107 validation (2026-06-27).** The routing model is VALIDATED on strict targets: routing four immediate-absolute raw FG writes through trampoline → `genesistan_hook_tilemap_fg_fill` (live LUT → FG staging → dirty → VBlank commit) fixed the story-page comma crash on BlastEm and real Genesis and made the comma render. Approved patch shape for an 8-byte `move.w #imm,(abs).L` site = byte-neutral 8-byte `jsr abs.l + nop`. Build 0107 SHA256 `4b4a588b1da2ccec6b31cac781bd53627993eaa6170ec013da56f349c99ef1e3`. Remaining raw-write shapes (register-absolute `0x3A92A`/`0x3D24C`; producer-loop `0x3B3CC`/`0x3B7F6`/`0x3B7F8`) are unrouted and tracked under OPEN-018.

## KF-033 — Low-code FG glyph/symbol LUT coverage gaps (routed but staged blank)

- **Status:** ACTIVE
- **Confidence:** CONFIRMED
- **Applicability:** BUILD_SPECIFIC (Build 0106 / current LUT) but ROOT is TOOL-LEVEL (`precompute_pc080sn_tile_lut.py` mapping assumption — persists until the tool/LUT is fixed)
- **Rediscovery Hazard:** HIGH
- **Addresses:** affected arcade tile codes `0x0021,0x0022,0x0027,0x0028,0x0029,0x002C,0x002D,0x003F` (the 8 `TEXT_SPECIAL_GLYPH_MAP` keys); confirmed-failing subset `0x0022,0x0027,0x0028,0x0029,0x002C,0x003F`; LUT `build/pc080sn_tile_vram_lut.bin`; generator `tools/translation/precompute_pc080sn_tile_lut.py` (`extract_text_writer_tiles` + `TEXT_SPECIAL_GLYPH_MAP`); FG store `runtime_genesis_pc 0x00070952`; glyph renderer `0x0003BD48..0x0003BD7C` (patched_site, `arcade_pc 0x0003BB48`).
- **Source Documents:** docs/design/Cody_build_0106_correction_taito_arcade_intent_paren_lut.md; docs/design/Cody_build_0106_taito_magenta_cell_arcade_intent.md; docs/design/Andy_build_0106_fixed_tile_findings_canonicalization.md
- **Related Issues:** OPEN-001, OPEN-019, OPEN-020
- **Last verified:** 2026-06-26 (Build 0106; LUT/preload binaries inspected)

**Finding.** The Build 0106 glyph renderer can route a cell correctly and still stage blank when the direct tile LUT maps a low arcade glyph/symbol code to slot `0x0000`. Root cause: `precompute_pc080sn_tile_lut.py` applies `TEXT_SPECIAL_GLYPH_MAP` (0x21→0x2744 … 0x3F→0x274B) and registers only the **mapped** punctuation tiles (0x2744–0x274B), assuming the runtime applies the same 0x563CE mapping. Verified: the title preload contains low codes `0x20,0x23–0x26,0x2B,0x2E,0x2F,0x30–0x3E` but is missing **exactly** the 8 map keys; `LUT[0x0022/0x0027/0x0028/0x0029/0x002C/0x003F]=0x0000` while `LUT[0x2745..0x274B]=0x0035..0x003B`. Symptoms: missing `INSERT COIN(S)` parens; four missing small red TAITO cells. No strict crash (writes are routed); the staged value is blank.

**Use as prior.** Two sub-cases differ by byte-identity: **(a)** parens `0x0028/0x0029` are byte-identical to preloaded aliases `0x2747/0x2748` (slots 0x37/0x38) → fixable by adding the LUT entry alone (pattern already in VRAM). **(b)** TAITO low codes `0x0022/0x0027/0x002C/0x003F` are NOT byte-identical to their mapped tiles and have their own nonblank ROM patterns → may need preload/slot coverage **plus** LUT entries; do not assume LUT-only. `0x0021 ('!')` and `0x002D ('-')` are latent gaps (LUT=0, not yet observed failing).

## KF-034 — Rendered-cell audits require two-context coordinate reconciliation

- **Status:** ACTIVE
- **Confidence:** CONFIRMED
- **Applicability:** GENERAL (any audit comparing a Genesis rendered cell to arcade tilemap intent)
- **Rediscovery Hazard:** MEDIUM-HIGH
- **Addresses:** wrong-cell precedent BG `0x22CB..0x22CE`; correct magenta cells FG `(23,17)/(23,22)/(23,24)/(24,20)`; evidence `states/screenshots/build_106_missing_TAITO_logo_tiles_highlighted_in_magenta_hex_code_#ff00ff.png`
- **Source Documents:** docs/design/Cody_build_0106_taito_magenta_cell_arcade_intent.md; docs/design/Andy_build_0106_fixed_tile_findings_canonicalization.md
- **Related Issues:** OPEN-001
- **Last verified:** 2026-06-26 (Build 0106)

**Finding.** Genesis rendered-screen cells and arcade PC080SN tilemap cells require two independent transforms before comparison: (1) Build rendered screen → staged row/col via the Genesis display scroll/origin/title positioning; (2) arcade rendered title position → arcade PC080SN row/col via arcade PC080SN scroll/visible-area/title positioning. Both must be validated with adjacent visible anchor tiles. A naive pixel→row/col conversion on the wrong layer mis-located the missing TAITO cells onto the BG `0x22CB..0x22CE` block; the two-context method correctly resolved them to FG low-code glyphs.

**Use as prior.** Do not audit guessed cells from single-context pixel math. Always anchor against adjacent known-good cells in both contexts and confirm the layer (BG vs FG) before attributing a coverage/staging defect.

## KF-035 — Tile usage/preload audits must derive intent from arcade tilemap, not Genesis LUT/staging

- **Status:** ACTIVE
- **Confidence:** CONFIRMED
- **Applicability:** GENERAL (process guardrail for all tile usage/preload/coverage audits)
- **Rediscovery Hazard:** HIGH
- **Addresses:** original audit `docs/design/Cody_build_0095_arcade_title_tile_usage_audit.md`; generator `tools/translation/precompute_pc080sn_tile_lut.py`; blind-spot codes `0x0021,0x0022,0x0027,0x0028,0x0029,0x002C,0x002D,0x003F`
- **Source Documents:** docs/design/Andy_build_0106_fixed_tile_findings_canonicalization.md (§4 Task-1 verification)
- **Related Issues:** OPEN-001, OPEN-019, OPEN-020
- **Last verified:** 2026-06-26 (Build 0106; blind spot CONFIRMED)

**Finding.** The Build 0095 title tile-usage/preload audit was CONFIRMED blind to the low-code FG glyph cells via a dual mechanism: (i) it scoped the "red TAITO logo" to the BG block `0x5B0B2` geometry (codes `0x22CB..0x22CE`) and never audited the FG glyph-renderer path; (ii) it relied on the preload/LUT generator's coverage assertions, which embed `TEXT_SPECIAL_GLYPH_MAP` and silently drop the 8 raw low glyph codes (LUT=0). Standing rules: staging nonzero does not prove visual correctness; staging zero does not prove a tile is not preloaded; Genesis LUT results cannot be the only source of truth for arcade tile usage; cross-check arcade tilemap intent, VRAM/pattern table, rendered output, and writer evidence.

**Use as prior.** Tile usage/preload analysis must derive "what should render" from original arcade tilemap/runtime intent (and the actual runtime-staged cell codes), not solely from Genesis-side LUT results or staging values. A tool that remaps codes (e.g. punctuation mapping) can hide whole code classes from a coverage check.


## KF-036 — Arcade work-RAM helper reads must use the mapped Genesis WRAM base

- **Status:** ACTIVE
- **Confidence:** CONFIRMED
- **Applicability:** GENERAL (rastan-direct helpers/opcode replacements that read or write arcade work-RAM data)
- **Rediscovery Hazard:** HIGH (easy to confuse shifted code addresses with data/RAM address mapping)
- **Addresses:** arcade work-RAM `0x0010C000..0x00110000`; mapped Genesis WRAM base `0x00FF0000`; high-score NAME source arcade `0x0010C157..0x0010C165`; mapped source `0x00FF0157..0x00FF0165`; bad Build 0111 helper source `0x0010C1BF..0x0010C1CD`; generated work-RAM remap sites `arcade_pc 0x03AEEA/0x03AF04`; high-score hook `runtime_genesis_pc 0x000707A0`, source-base add at `0x000707CA`.
- **Source Documents:** docs/design/Cody_highscore_name_column_source_audit_build_0111.md; docs/design/Cody_build_0112_highscore_name_source_base_fix.md
- **Related Issues:** OPEN-001, OPEN-018, CLOSED-017
- **Last verified:** 2026-06-28 (Build 0112)

**Finding.** In `rastan-direct`, arcade work-RAM data is not read through literal `0x0010xxxx` addresses. The translated runtime maps the arcade work-RAM base `0x0010C000` to Genesis WRAM `0x00FF0000`; helpers that consume arcade work-RAM records must therefore use the mapped Genesis base plus the original arcade offset. Build 0111 violated this in `genesistan_hook_highscore_fg_producer` by reading from literal `0x0010C068 + src_off`, which matched prior Genesis build output but not original arcade intent. The correct Build 0112 source base is `0x00FF0000`; the NAME source bytes at `0x00FF0157..0x00FF0165` are `COB/THS/YAG/TKG/YTN`, matching the original arcade runtime source at `0x0010C157..0x0010C165`.

**Use as prior.** JSON/address-map correlation is authority for code address movement; it is not a license to compensate stable data/RAM sources for helper/code growth. A previous Genesis build matching another previous Genesis build is not proof of arcade fidelity. Anchor data-source helpers to original arcade runtime data and the mapped Genesis equivalent. The established sprite-helper idiom is the safe pattern for arcade work-RAM pointers: subtract the arcade work-RAM base (for example `0x00100000`) and add the offset to the live Genesis WRAM/A5 base, rather than preserving a literal arcade-space pointer.

## KF-037 — Opcode-replacement hooks must preserve fall-through control flow

- **Status:** ACTIVE
- **Confidence:** CONFIRMED
- **Applicability:** GENERAL (opcode replacements for instructions inside fall-through routines)
- **Rediscovery Hazard:** HIGH (hook effect can look correct while the suppressed tail silently blocks state progression)
- **Addresses:** high-score entry palette site `arcade_pc 0x0003AB00` / `runtime_genesis_pc 0x0003AD00`; hook `genesistan_palette_hook_03ab00`; suppressing `rts` at `runtime_genesis_pc 0x0003AD06`; required fall-through tail starts at `runtime_genesis_pc 0x0003AD08`; safe terminal siblings `0x059AD4`, `0x045DB8`, `0x03BA64`.
- **Source Documents:** docs/design/Cody_highscore_timer_expiry_evidence_v3_build_0108.md; docs/design/Andy_03ab00_palette_hook_fallthrough_restore_design.md; docs/design/Cody_palette_hook_fallthrough_suppression_scan_build_0108.md
- **Related Issues:** CLOSED-015, OPEN-001
- **Last verified:** 2026-06-27 (Build 0109)

**Finding.** A replacement hook must preserve both the replaced instruction's side effect and the original routine's control-flow contract. Build 0108 reached the high-score entry palette site (`runtime_genesis_pc 0x0003AD00`) and executed the palette hook, but the replacement tail `jsr genesistan_palette_hook_03ab00; rts` returned early and suppressed the arcade fall-through into `0x0003AD08`, preventing the high-score setup tail from running. Build 0109 restored the fall-through by changing only `0x0003AD06: rts -> nop`, preserving the palette hook while allowing the high-score tail to execute.

**Use as prior.** Before adding `rts` after an opcode-replacement hook, prove the original site was terminal. If the original instruction fell through into live logic, the replacement must fall through too. Sibling-scan before generalizing: the related palette-hook siblings inspected for this case were terminal/safe and did not need the same change.

## KF-038 — Long PC080SN BG/FG C-window rows alias in current 32-row Genesis staging models

- **Status:** OPEN (architectural follow-up)
- **Confidence:** CONFIRMED (Build 0115 item-description aliasing evidence; Build 0169 Stage 1 gameplay BG terrain aliasing evidence; Build 0170 gameplay tall-BG candidate validation; Build 0171 rolling BG projection validation; Build 0172 gameplay FG 64-row parity validation; Build 0215 Stage 1 FG horizontal source-progression restoration) / STRONG (architectural interpretation)
- **Applicability:** GENERAL_FOR_PROVEN_LONG_PC080SN_PATHS (item-description page and Stage 1 gameplay BG/FG evidence) / PARTIALLY_IMPLEMENTED_FOR_STAGE1_GAMEPLAY_OPENING (Builds 0170/0171 BG, Build 0172 FG row-depth candidate, Build 0215 FG source-progression candidate) / ARCHITECTURAL_FOLLOWUP (representation design still required before global change)
- **Rediscovery Hazard:** HIGH (symptom can look like text-writer, LUT, or VDP commit failure)
- **Addresses:** shared text-writer dispatcher `runtime_genesis_pc 0x000714C8`; item-description writer call `runtime_genesis_pc 0x0005623C`; Stage 1 item-strip producer `genesistan_hook_itempage_strip_blit` / `runtime_genesis_pc 0x00071878`; BG fill helper `genesistan_hook_tilemap_bg_fill` / store `runtime_genesis_pc 0x00070840`; gameplay FG source-column helper `genesistan_stage_fg_src_column`; FG tall fill helper `genesistan_hook_tilemap_fg_fill_tall`; FG projection helper `vdp_project_fg_tall_if_dirty`; `FIRE SWORD` source destination `HW_ADDRESS 0x00C01428`; aliasing later row destination `HW_ADDRESS 0x00C03428`; aliased staging cell `WRAM 0x00FF4A2E`; adjacent surviving `I` cell `WRAM 0x00FF4A30`; Stage 1 source pointer `genesis_rom_offset/runtime_source 0x0000D31C`; Stage 1 BG dest cursor `HW_ADDRESS 0x00C00000`; Stage 1 FG C-window base `HW_ADDRESS 0x00C08000`; Stage 1 sample cells including `WRAM 0x00FF441E` (`row 7 col 0`) and `WRAM 0x00FF4C1E` (`row 23 col 0`); Build 0172 `staged_fg_buffer = WRAM 0x00FF70A6`, `staged_fg_tall_buffer = WRAM 0x00FF80A6`; staged scroll words `WRAM 0x00FF4012/0x00FF4014/0x00FF4016/0x00FF4018`; Build 0215 FG source pointer table `Genesis_WRAM 0x00FF1000`; rebuilt pointer table `Genesis_WRAM 0x00FF1040`; copied word/attr table `Genesis_WRAM 0x00FF1080`; source-progressing sites `arcade_pc 0x0558C8 -> runtime_genesis_pc 0x055AC8`, `arcade_pc 0x055904 -> runtime_genesis_pc 0x055B04`; Stage 1 FG helper `genesistan_stage_fg_src_column = runtime_genesis_pc 0x0007060C`
- **Source Documents:** docs/design/Cody_build0115_itemdesc_crash_scroll_evidence.md; states/traces/build_0115_itemdesc_crash_scroll_evidence_20260629_090111/native_events.log; states/traces/build_0115_itemdesc_crash_longcheck_20260629_090635/staged_bg_at_crash.bin; docs/design/Cody_build0170_stage1_bg_source_window_trace.md; states/traces/build0170_stage1_bg_source_window_trace_20260714_182717/genesis_transition_snapshots.csv; docs/design/Cody_build0170_tall_bg_representation_candidate.md; states/traces/build0170_tall_bg_validation_20260714_193346/build0170_tall_bg_snapshots.csv; docs/design/Cody_build0171_tall_bg_projection_rowbase_candidate.md; states/traces/build0171_tall_bg_projection_rowbase_20260714_200031/build0171_rowbase_samples.csv; docs/design/Cody_build0172_fg_64row_parity_candidate.md; states/traces/build0172_fg64_validation_20260715_181940/build0172_fg64_samples.csv; states/traces/build0172_fg64_validation_20260715_181940/build0172_fg64_summary.log; docs/design/Cody_build0215_fg_progression_restoration.md; states/traces/build0215_fg_progression_restoration_20260719_153538/reduced_findings.md; states/traces/build0215_fg_progression_restoration_20260719_153538/build0213_fg_progression_column_hash_probe.csv; states/traces/build0215_fg_progression_restoration_20260719_153538/build0215_fg_progression_column_hash_probe.csv
- **Related Issues:** OPEN-001, OPEN-022, OPEN-023, OPEN-024, KF-010, KF-032, KF-036
- **Last verified:** 2026-07-19 (Build 0215 Stage 1 FG source-progression restoration)

**Finding.** Build 0115's shared text-writer dispatcher successfully routes item-description text into Genesis BG staging: the six-caller producer-equivalence validation reported mismatch count `0`, and runtime evidence shows the item page reaches BG staging. However, the item-description page uses a longer PC080SN BG C-window address span than the current 32-row Genesis BG staging model preserves without aliasing. Later PC080SN BG rows can map to the same Genesis staging cells as earlier rows and overwrite them. This is a staging-geometry alias, not a dispatcher emission failure, LUT failure, or VDP commit failure.

**Concrete evidence.** The `F` in `FIRE SWORD` is emitted and staged correctly: the dispatcher records `DISPATCH_BG_ROUTE ... dest=00C01428 composed=00000046 code=0046 attr=0000`, followed by `BG_STAGING_STORE ... src_dest=00C01428 off=00000A14 eff=00FF4A2E cell=001C`. A later PC080SN BG row aliases into the same Genesis staging cell and clears it: `BG_STAGING_STORE ... src_dest=00C03428 off=00000A14 eff=00FF4A2E cell=0000`. Final/crash-time staging records `WRAM 0x00FF4A2E = 0x0000` while the adjacent `I` cell remains `WRAM 0x00FF4A30 = 0x001F`, producing `IRE SWORD`. The aliasing mechanism matches `genesistan_hook_tilemap_bg_fill`: after `(dest - ARCADE_PC080SN_CWINDOW_BASE_BG) >> 2`, the helper computes column with `andi.w #0x003F` and row with `lsr.w #6` then `andi.w #0x001F`, collapsing higher PC080SN rows into a 32-row staging space.

**Build 0169 gameplay extension.** Stage 1 gameplay proves the same mechanism outside the item-description page. In `docs/design/Cody_build0170_stage1_bg_source_window_trace.md`, the item-strip producer starts from expected gameplay source `0x0000D31C`, BG destination cursor `0x00C00000`, and attr `0x0002`; it then writes a 64-row PC080SN column through `genesistan_hook_tilemap_bg_fill`. The correct visible cell `YELLOW_2_16` (`row 7 col 0`) briefly stages source raw tile `0x050C` via LUT slot `0x00D3` as word `0x40D3`, then source row `39` (`row+32`) raw tile `0x06BB` maps to LUT slot `0x0281` and overwrites the same Genesis staging cell as `0x4281`. Likewise `BLACK_2_0` (`row 23 col 0`) should stage raw `0x0602` / slot `0x01C8`, but row `55` (`row+32`) raw `0x0694` / slot `0x025A` overwrites it as final word `0x425A`. This proves Stage 1 terrain is using a long/tall PC080SN BG column that the current 32-row staging model cannot preserve.

**Build 0170 implementation evidence.** Build 0170 implements a gameplay-only tall-BG representation for the proven Stage 1 item-strip source family: sources in `[0xD31C,0xFB1C)` write through `genesistan_hook_tilemap_bg_fill_tall` into `staged_bg_tall_buffer` (64x64 words), while non-gameplay paths keep the 32-row `genesistan_hook_tilemap_bg_fill` path. VBlank `vdp_project_bg_tall_if_dirty` is gated by `genesistan_current_scene_id==1`; it uses the existing Build 0166 `-raw + 8` vertical-scroll convention only to choose the 0..31 vs 32..63 half, then copies that half into the existing `staged_bg_buffer` and marks BG rows dirty for the normal Plane-B commit. Validation in `states/traces/build0170_tall_bg_validation_20260714_193346/build0170_tall_bg_snapshots.csv` shows the Stage 1 post-landing frame `820` retains `YELLOW_2_16=0x40D3`, `BLACK_2_0=0x41C8`, and `MOUNTAIN_8_9=0x4073` in projected staging, while former alias rows remain preserved only in tall backing (`row39=0x4281`, `row55=0x425A`, `row32=0x422C`). This validates the representation for the sampled Stage 1 opening window but does not close broader long-BG handling for every screen or later scroll window.

**Build 0171 projection evidence.** Build 0171 corrects the Build 0170 projection from a 0/32 half-buffer select to a rolling 64-row visible-window projection. `vdp_project_bg_tall_if_dirty` now derives `projection_row_base = (((-staged_scroll_y_bg + 8) & 0x01FF) >> 3) & 0x3F`, copies each visible row from `(projection_row_base + visible_row) & 0x3F`, and gameplay BG VSRAM commit applies only the pixel residual `& 0x0007` so the VDP does not reapply the tile-row portion of scroll. Validation in `states/traces/build0171_tall_bg_projection_rowbase_20260714_200031/` compares the projected 32-row staging against the corresponding tall-buffer rows: Build 0170 matched `24/204` sampled rolling-row cells, while Build 0171 matched `192/204`; the remaining Build 0171 mismatches are confined to frame `751`, where post-frame sampling sees next-frame scroll before the next projection. Screenshots show sky/clouds preserved and mountain bands materially more coherent, while black horizontal gap / missing ground remains a separate unresolved visual boundary.

**Build 0172 FG parity evidence.** Build 0172 proves the Stage 1 gameplay FG source path had the same class of row-depth preservation gap. Before Build 0172, `genesistan_stage_fg_src_column` folded the gameplay source family through `FG_PRODUCER_SEG_COUNT=8` and the legacy 32-row `genesistan_hook_tilemap_fg_fill`, preserving only rows `0..31` even though the source family provides 16 four-row segments (64 rows). Build 0172 adds scene-1-only `genesistan_hook_tilemap_fg_fill_tall`, `staged_fg_tall_buffer` (64x64 words), `fg_tall_dirty`, and `vdp_project_fg_tall_if_dirty`; gameplay FG vertical scroll now commits only the residual pixel offset `& 0x0007`, matching the Build 0171 BG projection ownership split. Runtime validation in `states/traces/build0172_fg64_validation_20260715_181940/` shows the path is live: by gameplay frame `571`, `fg_tall_nz=4032` and `fg_nz=2016`; steady frames `820/900/1081/1400` preserve `fg_tall_nz=4032`, and sampled projected FG cells equal their corresponding tall-buffer source rows. Visual output changed substantially but is not arcade-correct yet: repeated green/foreground-looking tiles appear where Build 0171 showed missing lower foreground, while black/blank bands and other gameplay issues remain separate unresolved boundaries.

**Build 0215 FG source-progression evidence.** Build 0215 refines the Stage 1 gameplay FG_SRC helper after Build 0213/Exodus showed the first repeated foreground/floor at frame `429`. The translated arcade path already advances and rebuilds the relocated PC080SN source tables (`Genesis_WRAM 0x00FF1000`, `0x00FF1040`, `0x00FF1080`) via JSON-mapped `arcade_pc 0x0558C8 -> runtime_genesis_pc 0x055AC8` and `arcade_pc 0x055904 -> runtime_genesis_pc 0x055B04`, but pre-Build-0215 `genesistan_stage_fg_src_column` ignored those runtime tables and recomputed source from the folded destination column. At the 64-column/page boundary, the destination folds modulo the C-window while the arcade-owned source tables continue advancing, so the helper replayed earlier foreground/floor groups. Build 0215 changes only the gameplay FG helper to read the rebuilt pointer table at `Genesis_WRAM 0x00FF1040` and `colidx = a5@0x10CA & 3`, preserving the existing tall-FG staging/projection route. Scripted right-held MAME comparison shows Build 0213 and Build 0215 match pre-boundary at frames `429` and `1000` (`tall_hash=57C2A48D`), then diverge after progression (`frame 1800`: Build 0213 `tall_hash=FDB0232D`, Build 0215 `tall_hash=D8767E3A`). Screenshots confirm the initial repeated floor pattern is no longer simply replayed, though gray/wrong lower-block content remains a separate unresolved visual issue.


**Scroll evidence.** The item-page staged scroll values stayed zero in the captured window (`staged_scroll_x_bg=0`, `staged_scroll_x_fg=0`, `staged_scroll_y_fg=0`; the relevant staged scroll words remained zero), and no raw PC080SN X/Y scroll writes were observed (`RAW_PC080SN_YSCROLL_WRITE=0`, `RAW_PC080SN_XSCROLL_WRITE=0`). The Genesis VBlank scroll commit path is active, but item-page scroll values were zero in this trace. The visible row corruption is therefore staging-geometry aliasing first, not a nonzero scroll-offset explanation.

**Use as prior.** Do not rediscover `FIRE SWORD -> IRE SWORD` as a `genesistan_hook_textwriter_dispatch`, `0x565CE` substitution, `attr_lut`, VDP commit, or Build 0115 opcode-rebasing defect. Do not rediscover the Build 0169 Stage 1 yellow/mountain/wrong-ground terrain as missing PC080SN pattern residency, a source-table relocation miss, an unrelated source-family selection error, an FG/BG swap, palette issue, input issue, or collision-reader issue. The Build 0115 dispatcher remains validated and item text reaches BG staging; the Build 0169 Stage 1 item-strip source family is also expected (`0xD31C`/`0xDB1C`/`0xF31C`) and emits correct lower rows before alias overwrite. Build 0171 is the current Stage 1 gameplay-opening BG projection candidate, Build 0172 is the current gameplay FG row-depth parity candidate, and Build 0215 is the current Stage 1 gameplay FG source-progression candidate: inspect scene-1 tall backing/projection and the `0x00FF1040` rebuilt pointer-table consumption before proposing another terrain source fix. Do not globally change `bg_fill` or `fg_fill` row mapping without a design pass: making staging taller globally could break currently working 32-row-wrapping screens such as title/story/high-score. Broader follow-up still needs to prove later scroll windows, non-gameplay tall layouts, and any remaining rendered black/blank bands as distinct from row-depth preservation.

## KF-039 — Arcade work-RAM absolute pointers map to Genesis WRAM via the A5 base 0x0010C000

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (arcade + Genesis runtime dumps; arcade disassembly; visual)
- **Applicability:** DURABLE mapping rule (rastan-direct); producer facts BUILD_SPECIFIC (Build 0149)
- **Rediscovery Hazard:** HIGH (treat as canonical prior unless contradicted by explicit evidence)
- **Addresses:** arcade A5 = `0x0010C000`; Genesis a5 = `0x00FF0000`; title high-score source arcade `0x0010C142` -> Genesis `0x00FF0142`; ranking table arcade `0x0010C140..0x0010C165` -> Genesis `0x00FF0140..0x00FF0165`; names at `0x00FF0157`; 0x3B802 hook `genesistan_pc090oj_hook_score_digit_3b802` (`0x00071D34`); clearer `genesistan_pc090oj_hook_target_59f5e` (`0x00071B84`); arcade `0x59F5E` clear base `0x00D00048` (record 9)
- **Source Documents:** docs/design/Andy_build_0149_title_highscore_coin_label.md; docs/design/Andy_build_0148_default_title_highscore.md
- **Related Issues:** OPEN-001, OPEN-024
- **Last verified:** 2026-07-09 (Build 0149)

**Finding.** Absolute arcade work-RAM pointers (`0x0010Cxxx`) held in translated data/record tables map to Genesis WRAM as `genesis = a5 + (pointer - 0x0010C000)` with runtime arcade A5 `0x0010C000` and Genesis a5 `0x00FF0000` (i.e. arcade `0x0010C000` -> Genesis `0x00FF0000`). Confirmed by the ranking table landing byte-identical at `0x00FF0140..0x00FF0165` (scores `31 27 00 …`, names COB/THS/YAG/TKG/YTN at `0x00FF0157`). The title high-score initialization is present and correct; the earlier "HIGH SCORE 00" defect was a producer read using region base `0x00100000` instead of the A5 base `0x0010C000` (off by `0xC000`, reading empty `0x00FFC142`). PC090OJ record clear/producer ranges expressed as arcade HW addresses map by record index: arcade `0x59F5E` clears 8 records from `0x00D00048` = record 9 (records 9..16), **not** records 0..7.

Reinforced Build 0151: `genesistan_hook_number_renderer_3c2e2` (arcade 0x3C2E2, BEST 5 SCORE/ROUND) had the same defect in a different guise -- it masked the descriptor's absolute source pointer with `& 0x0000FFFF` instead of subtracting `ARCADE_WORKRAM_A5_BASE`, reading 0x00FFCxxx zeros.

**Use as prior.** When translating an arcade routine that dereferences a `0x0010Cxxx` work-RAM pointer, subtract the A5 base `0x0010C000` (not the region base `0x00100000`) before adding Genesis a5. When translating a PC090OJ producer/clearer that addresses records by HW address, derive the record index as `(HW - 0x00D00000) / 8` rather than assuming a 0-based range. Do not seed default score/high-score values: the arcade high-score init already populates the Genesis table correctly.

---

## KF-040 — Gameplay Stage 1 BG is painted at scene entry via the item-page strip-blit hook; the raw column writers are dynamically dead; the boundary is scene selection / pattern residency

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (arcade + Genesis Build 0153 runtime taps; disassembly; screenshot)
- **Applicability:** DURABLE ownership/boundary rule (rastan-direct gameplay BG); producer facts BUILD_SPECIFIC (Build 0153)
- **Rediscovery Hazard:** HIGH (contradicts the intuitive "raw C-window writer" reading of the static address_map)
- **Addresses:** arcade raw BG writer loop `0x055C7A` (stores `0x055C80`/`0x055C94`) via producer `0x055C68`; arcade raw FG writer loop `0x0559B2` (stores `0x0559B8`/`0x055A06`); item-page BG strip-blit `genesistan_hook_itempage_strip_blit` runtime `0x716CA` installed at arcade `0x055C5E`/Genesis `0x055E5E`; descriptor walker arcade `0x03951C`; tile sources `0x00D11C`/`0x00D91C`/`0x00F11C` (arcade) -> `0x00D31C…` (+0x200); `staged_bg_buffer` `0x00FF409E`; `genesistan_current_scene_id` `0x00FF7474`; scene detector in `genesistan_hook_tilemap_plane_a`/`_fg` (`0x00070248`/`0x000703EA`, keyed on `a5@0x10A0`/`a5@0x10A4`)
- **Source Documents:** docs/design/Andy_gameplay_pc080sn_output_analysis.md; states/traces/build_0154_gameplay_pc080sn_output/
- **Related Issues:** OPEN-017
- **Last verified:** 2026-07-10 (Build 0153)

**Finding.** On the arcade, the Stage 1 outside BG/FG plane is painted **once at state `2/2/4`** (not during steady gameplay `2/3/0`, where there are zero PC080SN C-window writes) by raw column writers `0x055C7A` (BG) / `0x0559B2` (FG), each store firing 4096× = 64 cols × 64 rows, walking descriptor `0x03951C` with tile sources `0xD11C`-family (step `0x800`). On Genesis Build 0153 these raw writer instruction sites are statically `arcade_copy` but **dynamically dead**: no `0x055Bxx–0x055Fxx` PC ever writes the VDP, and producer `0x055E68` never stores its dest-cursor `0xFF10F8`. Instead the **already-hooked item-page BG strip-blit** (`0x716CA`, at `0x055E5E`) runs with a **relocated** source `0xD31C` (=`0xD11C`+0x200) and stages BG cells through `genesistan_hook_tilemap_bg_fill`: `staged_bg_buffer` is fully populated (2048/2048) and committed (`bg_row_dirty=0`). However the staged plane is a **uniform `0x4000`** (tile index 0 + priority), because `genesistan_current_scene_id` stays `0` (title), `load_scene_tiles(1)` never runs, the gameplay tile patterns are not resident, and the tile→VRAM LUT collapses the gameplay code words to tile 0. The Genesis scene detector lives only in the descriptor-hook path (`plane_a`/`fg`, keyed on `a5@0x10A0/0x10A4`), which is not exercised by the item-page/column gameplay path, and the descriptor slots never hold a gameplay-range (`0x56A22..0x570C2`) pointer during entry.

**Use as prior.** Do **not** treat the gameplay BG blank as an "untranslated raw PC080SN writer" problem: the raw writers do not execute on Genesis and the BG cells already stage+commit. The Stage 1 BG boundary is **scene selection + tile-pattern residency + real-content staging** — i.e. why the item-page branch stages a uniform tile-0 plane, why the arcade column producer `0x055C68` is bypassed on Genesis, and how to trigger `load_scene_tiles(1)` naturally from a proven authoritative gameplay scene pointer (which is not yet identified). When auditing a "raw C-window writer" flagged only by static `arcade_copy` mapping, confirm at runtime that the site actually executes on Genesis before treating it as a live gap.

---

## KF-041 — Gameplay tile preload/LUT model the wrong source; the runtime Stage 1 BG producer reads 0xD11C/0x03951C (codes 0x04A6+), of which the LUT maps ~0

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (offline reproduction over Build 0153 ROM + shipped LUT; generator source read; runtime taps; Build 0217/0218 cave-continuation descriptor/LUT evidence)
- **Applicability:** DURABLE pipeline/source-model rule (rastan-direct gameplay tile preload + LUT); code specifics BUILD_SPECIFIC (Build 0153)
- **Rediscovery Hazard:** HIGH (the intuitive "select the gameplay scene / run load_scene_tiles(1)" fix does nothing here)
- **Addresses:** runtime producer `genesistan_hook_itempage_strip_blit` `0x716CA` at arcade `0x055C5E`; source slot `0xFF1100` = `0xD31C` (arcade `0xD11C`+0x200); descriptor walker arcade `0x03951C` (6-byte entries); runtime Stage 1 codes `0x04A6`-family; generator `tools/translation/precompute_pc080sn_tile_lut.py` `GAMEPLAY_TABLE_START=0x5635E`; `genesistan_scene_a0_ranges` gameplay `0x00056A22..0x000570C2` (block-model, ROM@`0x56C22`=`00AD`-family); global `genesistan_pc080sn_tile_vram_lut`; `load_scene_tiles` (`scene_load.s`)
- **Source Documents:** docs/design/Andy_gameplay_scene_selection_analysis.md; states/traces/build_0154_gameplay_scene_selection/repro_lut_mismatch.py; docs/design/Cody_build0217_cave_map_tileset_fix.md; states/traces/build0217_cave_map_tileset_fix_20260719_204341/reduced_findings.md; states/traces/build0217_cave_map_tileset_fix_20260719_204341/build0216_cave_lut_coverage_before_patch.tsv; states/traces/build0217_cave_map_tileset_fix_20260719_204341/split_model_cave_lut_coverage_after_data_regen.tsv; states/traces/build0218_cave_map_tileset_release_20260719_210451/prebuild_pc080sn_coverage_budget.tsv; states/traces/build0218_cave_map_tileset_release_20260719_210451/build0218_artifact_hashes.txt; states/traces/build0218_cave_map_tileset_release_20260719_210451/cave_representative_cell_mapping.tsv
- **Related Issues:** OPEN-017
- **Related Findings:** KF-040
- **Last verified:** 2026-07-19 (Build 0218 cave-residency candidate produced; cave visual acceptance still user/manual)
- **Resolution (Build 0154):** RESOLVED for Stage 1 outside. `tools/translation/precompute_pc080sn_tile_lut.py` now models the runtime producer (`collect_runtime_gameplay_sources` walks descriptor `0x3951C` → 5 blocks `0xD11C..0xF91C`, replacing the misclassified `0x5635E` model); the global LUT now maps all 854 runtime codes `0x04A6..0x07FB` (was 1/854), and `genesistan_hook_itempage_strip_blit` gained a producer-source scene-selection preamble that calls `load_scene_tiles(1)` when the strip source is in `[0xD31C,0xFB1C)`. Build 0154 renders Stage 1 (`scene_id=1`, staged BG 277 distinct values). The durable rule below still holds as prior for any future producer-vs-generator source-model audit.
- **Build 0217 cave-continuation evidence:** the same runtime Stage 1 descriptor table continues after the outdoor attr `0x0002` entries with attr `0x0003` cave/interior entries: descriptor entries `56..111` use source bases `0x00F91C` and `0x01011C`. Build 0216/initial Build 0217 excluded them twice: the generator stopped before attr `0x0003`, and the runtime strip gate `[0x0000D31C,0x0000FB1C)` excluded relocated cave sources `0x0000FB1C` and `0x0001031C`. Pre-fix LUT coverage was `1/404` and `0/414` for the two cave source blocks. A naive outdoor+cave merge is not valid because it exceeds the PC080SN residency budget (`1422` tiles vs `1164`); the supported boundary is producer-source-selected residency (outdoor attr `0x0002` scene fits at `962`, cave attr `0x0003` scene fits at `568`). Source implementation for split residency was staged and assembly-checked in `docs/design/Cody_build0217_cave_map_tileset_fix.md`, but the numbered Build 0217 ROM was produced before the generated-data gap was corrected and is **not** a validated cave-fix artifact. Do not overwrite/reuse Build 0217; the corrected source requires a separately authorized next numbered build.
- **Build 0218 cave-residency materialization:** Build 0218 preserves Build 0217 and releases the split-residency data in a numbered ROM: `dist/rastan-direct/rastan_direct_video_test_build_0218.bin`, SHA256 `30a84f86cc34e8dc9861f945138e7aafabe6f072b466fa6d161b8b0e8ed60a95`, size `1,586,184`, counter `218`, config `PC090OJ_MIRROR_RECORDS=256 RASTAN_GAMEPLAY_HUD_SPRITES=0`, opcode_replace count `216`, coverage `0x183408`. Build 0218 generated-data evidence shows complete cave source coverage (`0x00F91C 404/404`, `0x01011C 414/414`) and representative cave cells mapping to real LUT slots / Genesis cell words. Runtime automation did not reach the Genesis cave source family: original arcade with the same input envelope reached a cave entrance/drop visual by frame `900`, while Build 0218 remained on outdoor source `0x0000D31C` / tileset `1` through frame `12005`. Therefore this finding is verified as a source/residency-model correction, but cave visual acceptance is still **USER MUST VERIFY** and should not be claimed from Build 0218 automation.

**Finding.** The Genesis gameplay tile-preload manifests, the global `pc080sn_tile_vram_lut`, and
`genesistan_scene_a0_ranges` are all generated from a **block-write descriptor source model** (generator
`GAMEPLAY_TABLE_START=0x5635E`, gameplay source range `0x56A22..0x570C2`, tile codes in the `0x00AD` family). The
**runtime Stage 1 BG producer does not use that model**: it is the general BG column/strip producer at arcade
`0x055C5E` (Genesis hook `0x716CA`), which reads source slot `0xFF1100` = `0xD31C` (arcade `0xD11C`+0x200,
correctly relocated by Build 0153) via descriptor walker `0x03951C`, emitting codes in the `0x04A6` family. A
controlled offline reproduction over the real Build 0153 ROM + shipped LUT (`cell = word@(base+row*32+col*2)`,
bases `0xD31C/0xDB1C/0xF31C`, 16 cols × 64 rows) yields `distinct_codes=834`, `covered=1/834`, `lut_nonzero=18
(0%)`. Because `genesistan_hook_tilemap_bg_fill` selects the Genesis tile index as `tile_vram_lut[code & 0x3FFF]`
— from the **LUT, not from VRAM residency** — these codes stage as tile 0 (`0x4000` + priority), giving the
uniform blank plane (see KF-040) **regardless of `load_scene_tiles`**.

**Use as prior.** Do **not** attempt to fix the gameplay BG by only "selecting scene 1" / running
`load_scene_tiles(1)`: pattern residency does not change the LUT, and the LUT maps ~0/834 of the runtime codes.
The gameplay tile-analysis pipeline (`precompute_pc080sn_tile_lut.py`) must first be **re-modeled around the
runtime producer's source family** (`0xD11C` + descriptor `0x03951C`, codes `0x04A6…`) so the regenerated
manifest + global LUT cover those codes; then a producer-source scene selector can drive `load_scene_tiles(1)`
naturally. When a scene manifest/LUT appears not to cover a producer's tiles, verify the generator's **source
model matches the producer's runtime source pointer**, not a statically-plausible descriptor range.

---


## Deferred Candidates Appendix

**This appendix is NOT canonical priors. Entries here are pre-canonical observations that did not meet promotion criteria at the time of the most recent curation pass. They may be promoted, refined, or rejected in future curation passes.**

**Do NOT treat appendix entries as priors for current investigations. They are tracked epistemic uncertainty, not established system behavior.**

Each deferred entry uses a lighter format than canonical KF entries: short statement, source citation, deferral reason. No confidence ratings, no applicability scopes, no rediscovery hazard flags — those classifications would imply canonization, which deferred entries explicitly lack.

### DEF-001 — Address-map non-ROM hardware-address reverse-lookup classification

Source: docs/design/Andy_address_map_artifact_design.md (§7.3, §8 example 5)

Candidate ID (from Task 1): MEMORY-04

Statement: Reverse-lookup classification in the cited design treats hardware-space runtime addresses (example `0xC09EA0`) as non-ROM/unmapped-to-arcade rather than translated arcade code addresses.

Deferral reason: Single-source design-doc classification semantics may evolve with `address_map.json` revisions; defer until corroborated by independent operational evidence or contradiction testing.


## KF-042 — Data-register pointer-literal not relocated by postpatch shift; Stage-1 tilemap pass selector a5@0x10A8 became 0x80 (FG) instead of 0x00 (BG)

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (arcade + Genesis runtime taps; ROM byte proof; build-verified fix Build 0159)
- **Applicability:** DURABLE relocation rule (rastan-direct); reinforces KF-039
- **Rediscovery Hazard:** HIGH
- **Addresses:** arcade `0x503CE` `movel #0x00050F6B,d0` (pass-seq table base) NOT relocated; sibling `0x503BC` `moveal #0x00050EE0,a1` WAS (-> 0x000510E0). Genesis ROM[0x050F6B]=0x80 vs relocated ROM[0x05116B]=0x00 (arcade ROM[0x050F6B]=0x00). Selector `a5@0x10A8` = arcade 0x10D0A8 / Genesis 0xFF10A8 (also PC080SN_DESC_REBUILD_OUT). Fix: opcode_replace 0x503CE 203C00050F6B -> 203C0005116B (Build 0159).
- **Source Documents:** docs/design/Andy_build0159_collision_producer_selection.md; docs/design/Andy_build0159_pass_selector_relocation.md
- **Related Issues:** OPEN-017
- **Last verified:** 2026-07-11 (Build 0159)

**Finding.** The postpatch shift-relocation only adjusts abs.l control-transfer/LEA operands (opcodes 0x4EB9/0x4EF9/LEA abs.l via `maybe_shift_abs_long_expected_bytes`). An absolute code/data pointer loaded into a DATA register via `movel #imm,Dn` (opcode 0x203C) is NOT recognized and is left un-shifted, even when its address-register sibling (`moveal #imm,An`) IS relocated. At arcade 0x503CE the PC080SN pass-sequence table base `#0x00050F6B` was left raw, so on Genesis `a5@0x10C6` landed 0x200 too low and the desc-rebuild set the Stage-1 tilemap PASS SELECTOR `a5@0x10A8` to 0x0080 (FG branch) instead of 0x0000 (BG). The arcade always selects BG (a5@0x10A8==0). This mis-selection is the upstream cause of the dead BG collision producer and drove Build 0155's FG staging to be triggered by the bug. Build 0159 relocates the literal (byte-neutral); dispatch is now 100% BG, matching arcade.

**Use as prior.** When an arcade routine loads a `[0,0x60000)` code/data pointer via `movel #imm,Dn` (or any data-register immediate), the postpatch will NOT relocate it; check for un-relocated `#imm` siblings of relocated `moveal #imm,An` loads and rebase them +0x200 (Genesis) via byte-neutral opcode_replace. Consequence to watch: fixing such a selector can bypass hooks (e.g. Build 0155 FG staging) that were built to accommodate the bug — re-anchor them to the corrected path.

---


## KF-043 — Arcade sprite palette bank 51 is produced only into the source buffer (0x10D600), not palette RAM; hook_3ba64 skipped it, blacking Genesis CRAM line 3

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (arcade + Genesis runtime taps; build-verified fix Build 0161)
- **Applicability:** DURABLE palette-ownership rule (rastan-direct)
- **Rediscovery Hazard:** HIGH
- **Addresses:** arcade sprite-palette source buffer 0x0010D600..0x0010D67F (Genesis a5@0x1600 = 0x00FF1600); bank 48 @0x10D600->0xFF1600, bank 51 @0x10D660->0xFF1660. Arcade producer 0x3BA64 (Genesis hook `genesistan_palette_hook_3ba64` @0x71996). Genesis CRAM: bank48->line2, bank51->line3.
- **Source Documents:** docs/design/Andy_build0161_sprite_palette_source_population.md; docs/design/Andy_build0161_sprite_bank_palette_chunk_routing.md; docs/design/Andy_build0161_gameplay_palette_cram_ownership.md
- **Related Issues:** OPEN-017
- **Last verified:** 2026-07-12 (Build 0161)

**Finding.** Arcade routine 0x3BA64 (a palette converter/writer) is called with different a0 destinations: bank 48 is written to arcade palette RAM 0x200600 (a direct write), but **bank 51 is written ONLY to the sprite-palette SOURCE buffer 0x10D660** (a5-relative, Genesis 0xFF1660), then a generic memcpy (0x3A2D0) copies 0x10D600->0x200600 (arcade palette RAM). On Genesis, `hook_3ba64` (replacing 0x3BA64) only stages writes whose a0 is in the palette-RAM range 0x200000..0x200FFF; for the bank-51 source-buffer write (a0=0xFF1660) it skips, and the memcpy destination 0x200600 is unmapped. So arcade bank 48 reached Genesis CRAM line 2 (BG visible) but bank 51 never reached line 3 -> gameplay FG (FG_PLANE_ATTR_HI->line3) and sprites/Rastan were black. Build 0161 fix: in hook_3ba64, stage the bank-51 source-buffer writes (a0 in 0xFF1660..0xFF167F) directly to staged line 3 via the existing xBGR->CRAM path; line 3 populates with 15 converted colors, frontend/line-2/lines-0-1 unaffected.

**Use as prior.** A Genesis CRAM line can be black even though its arcade bank is populated, if the arcade writes that bank to a WRAM source buffer (later memcpy'd to palette RAM) rather than directly to palette RAM -- and the palette hook only stages direct palette-RAM writes. Check whether a palette bank is produced via a source-buffer + memcpy path; if so, stage the source-buffer write directly (a5-relative dest is rebased WRAM, valid on Genesis). No hardcoded colors.

**Build 0162 follow-up.** The same empty source buffer also caused a destructive clobber: `hook_45dae`'s bank-0 chunk (a1=0x200000) copies the source buffer 0x00FF1600 -> staged lines 0-3, and on Genesis (empty source) it ZEROED lines 0/1 that `hook_3ba64` had correctly staged from the arcade direct palette-RAM writes of banks 0/1. Fix (Build 0162): `hook_45dae` skips writing ZERO converted values (advancing the staged slot positionally), so the empty source no longer clobbers the real palette. All four gameplay CRAM lines then populate.

---

## KF-044 — Raw arcade-WRAM immediate destination literals (movea.l/move.l #imm) are not rebased; Genesis producers using them write ROM (dropped), so their WRAM blocks stay empty

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (arcade + Genesis Build 0163 runtime write-taps; static disasm of writer sites)
- **Applicability:** DURABLE relocation rule (rastan-direct) — WRAM producer path
- **Rediscovery Hazard:** HIGH
- **Addresses:** player PC090OJ source block arcade `0x0010D1B2..0x0010D241` (A5+0x11B2) = Genesis `0x00FF11B2..0x00FF1241`. Base-literal loader sites (`movea.l #0x0010D1B2,An`, opcodes 0x207C/0x227C): `0x51E00, 0x5288C, 0x52A6C, 0x54074, 0x5430C, 0x5457A, 0x545BA, 0x547C8`. Executing writer PCs (arcade→Genesis +0x200): `0x5471E→0x5491E, 0x544DE→0x546DE, 0x545D6→0x547D6, 0x54530→0x54730, 0x54724→0x54924`. Record-offset literals: `0x10D1D2/1F2/212/2A8/2C8/338/420`. Broader residue: **61** raw-WRAM immediates in [0x10C000,0x110000), incl. palette `0x10D600`×6, collision `0x10DE00`.
- **Source Documents:** docs/design/Andy_player_source_block_population_fix_attempt.md
- **Related Issues:** OPEN-017
- **Related Findings:** KF-039 (arcade WRAM base 0x10C000→0xFF0000), KF-042 (pass-selector `movel #imm,Dn` not rebased), KF-043 (palette source buffer)
- **Last verified:** 2026-07-13 (Build 0163 baseline)

**Finding.** The postpatch relocation only shifts code-region absolute operands (0x4EB9/0x4EF9/LEA abs.l in [0,0x60000)). It does NOT rebase WRAM immediate operands (arcade [0x10C000,0x110000) → Genesis 0xFF0000..). The player source-block writers compute the destination base with raw immediates `movea.l #0x0010D1B2,An` (0x207C/0x227C), and read control fields via A5-relative (correct). On Genesis these writers execute (verified: writer PCs = arcade+0x200) but store to raw `0x10D1B2` = ROM (unmapped for writes) → dropped. Genesis `0x00FF11B2` stays all-zero, so the downstream `0x041F5E`/`pc090oj_workram_block_sprites` copy has nothing to move and the player/Rastan cluster never reaches sprite records. Same class as the pass-selector immediate (KF-042) but for `movea.l`, and the same root as the palette/collision raw-literal producers.

**Use as prior.** When a Genesis WRAM block is unexpectedly empty, check whether its arcade producer loads the destination as a raw WRAM immediate (`movea.l/move.l #imm` in [0x10C000,0x110000)). If so the write silently hits ROM on Genesis. The bounded per-site remedy is an `opcode_replace` on that immediate (`0x0010xxxx→0x00FFxxxx`, byte-neutral) as Build 0158 did for one literal (`0x10C016→0xFF0016`) and KF-036 did for the item-page descriptor block (`0x558C8..0x55C68`). Do NOT fix a downstream destination-record remap while the source block is still empty.

**Build 0164 update — a BLANKET systemic rebase is UNSAFE; the player source block is un-fixable by literal rebase.** A postpatch pass (`rewrite_wram_immediate_literals_in_scan_windows`, spec `wram_immediate_relocation`) was implemented to rebase all MOVE.L/MOVEA.L #imm operands in a WRAM value window by +0x00EE4000 (mechanically correct: 55 sites/28 literals, 0 anomalies, verified in-ROM). But **enabling it regresses gameplay progression**: rebasing even *only* the player source block `0x10D1B2` freezes the game before player spawn (writerExec 561→0; producer frozen at F480 vs progressing to F536 in Build 0163). Cause: the `0x10D1B2` block is read/initialised pre-spawn by non-player-cluster routines — reader `0x51E00` (`movea.l #0x0010D1B2,a1; move.w a1@,…`), writer/init `0x5288C`/`0x52A6C` (`move.w #5,a0@+`) — which on Genesis alias ROM (constant reads / dropped writes); the mis-ported transition logic only advances in that ROM-aliased state, so zero-initialised WRAM hangs it. There are also NO a5-relative gameplay writers to `0xFF11B2` (only startup-zeroing 0x03B102/0x03A4D4). **Conclusion: the player source cannot be populated by literal rebasing; safe WRAM rebases must stay per-site opcode_replace on vetted addresses.** The pass is kept in the tree but GATED OFF (`enabled:false`). Populating the player source requires first resolving the pre-spawn ROM-alias dependency on `0x10D1B2` (trace 0x51E00/0x5288C/0x52A6C + a5-base in the F480–F536 window). The paired 0x041F5E destination-record split (A5+0x11B2→records 120..137, A5+0x0170→92..95) shipped in Build 0164 and is correct but inert until the source populates.

---

---

## KF-045 — Stage-1 gameplay FG terrain uses arcade color bank 3, but the Genesis carrier line can be clobbered before gameplay

- **Status:** ACTIVE
- **Confidence:** STRONG (original arcade runtime PC080SN attr/palette samples; Build 0173/0174 Genesis runtime palette/cell probes; build-verified failed candidate)
- **Applicability:** Gameplay PC080SN FG_SRC palette/attribute mapping and Stage-1 terrain palette lifetime (rastan-direct)
- **Rediscovery Hazard:** HIGH
- **Addresses:** `genesistan_stage_fg_src_column`, `FG_PLANE_ATTR_HI`, `genesistan_hook_tilemap_fg_fill_tall`, `staged_fg_tall_buffer`, `staged_fg_buffer`, `staged_palette_words`, `genesistan_palette_hook_3ba64`, `genesistan_palette_hook_59ad4`, arcade bank-3 source `runtime_genesis_rom_offset 0x0004ED56` / JSON-mapped arcade source `0x0004EB56`
- **Source Documents:** docs/design/Cody_build0173_fg_palette_attribute_candidate.md; docs/design/Cody_build0174_fg_arcade_palette_source_candidate.md
- **Related Issues:** OPEN-017; related context KF-010, KF-032, KF-038, KF-043
- **Last verified:** 2026-07-15 (Build 0174 palette-source trace)

**Finding.** Build 0172 proved the Stage-1 gameplay FG_SRC path could preserve/project foreground terrain tile identities vertically, but rendered them through the wrong visible colors. Build 0173 moved the gameplay FG carrier from Genesis line 3 to line 2, but Build 0174 arcade-runtime evidence corrected the palette-source interpretation: original arcade Stage-1 visible FG PC080SN cells use attr/color bank `0x0003`, and converted arcade bank 3 is `0000 0868 0846 0646 0624 0424 0402 0202 0202 028C 044C 0226 0004 0002 0222 0424`. Build 0173 line 2 exactly matches arcade bank 2, not the arcade FG terrain bank. Build 0174 mechanically moved gameplay FG cells to Genesis line 1 and routed bank 3 there, but runtime provenance shows the correct bank-3 values are only briefly written by `genesistan_palette_hook_3ba64` (around `runtime_genesis_pc 0x00071E0A`) and then overwritten before gameplay by later `genesistan_palette_hook_59ad4` frontend/coined-up line-1 writes (around `runtime_genesis_pc 0x00071CEE`). Thus Build 0174 is a failed palette-source delivery candidate: the arcade bank is identified and can be converted, but its Genesis carrier line does not survive to gameplay.

**Use as prior.** Do not rediscover the Stage-1 FG palette problem as a tile-code, tile-LUT, row-depth, or projection failure when the FG tile identities are otherwise correct. Do not return to line 2 or line 3 merely because they are populated: line 2 is arcade bank 2, and line 3 remains related to the green/sprite/bank-51 family from KF-043. Do not globally suppress `0x59AD4` line-1 palette writes, because frontend/title/story content uses line 1. The next bounded fix should preserve frontend line-1 behavior and restore/load arcade bank 3 from the JSON-mapped source (`runtime_genesis_rom_offset 0x0004ED56` / arcade `0x0004EB56`) at a proven gameplay FG palette boundary, setting `palette_dirty` through the existing palette staging path.

---

### DEF-002 — Populated VDP internals can coexist with blank composed output

Source: OPEN_ISSUES.md (OPEN-001 summary)

Candidate ID (from Task 1): VDP-01

Statement: In the cited OPEN-001 evidence window, CRAM/pattern internals were reported populated while composed game output remained effectively blank.

Deferral reason: OPEN-003 emulator disagreement remains unresolved; defer canonization until evidence convergence or independent corroboration resolves the conflict.

---

### DEF-003 — All-zero Plane A/B nametable capture in OPEN-001 evidence

Source: OPEN_ISSUES.md (OPEN-001 Build 58b evidence)

Candidate ID (from Task 1): VDP-02

Statement: The cited Build 58b nametable captures reported Plane A (`0xE000..0xEFFF`) and Plane B (`0xC000..0xCFFF`) as all `0x0000` in that evidence run.

Deferral reason: This is build-era observation data; defer until re-verified against current canonical Build 0077 runtime-state captures.

---

### DEF-004 — Palette conversion precomputed offline; runtime direct CRAM DMA

Source: AGENTS.md (Palette Architecture section)

Candidate ID (from Task 1): VDP-03

Statement: The architecture note states palette conversion is precomputed offline into ROM and runtime palette load is direct CRAM DMA copy.

Deferral reason: Current support is primarily architecture-intent documentation rather than direct runtime corroboration artifact in this curation pass; defer until independently corroborated in runtime evidence.

---

### DEF-005 — MAME vs Exodus runtime-state disagreement (OPEN-003)

Source: OPEN_ISSUES.md (OPEN-003)

Candidate ID (from Task 1): DIAG-05

Statement: OPEN-003 records unresolved disagreement between MAME-captured runtime evidence and Exodus-observed runtime behavior for overlapping investigation scopes.

Deferral reason: Disagreement is still open and unconverged; defer canonical promotion until OPEN-003 is resolved or an independent reconciliation artifact lands.

---

## KF-046 — Arcade palette-bank → Genesis CRAM-line route table + scene-gated carrier re-assert (Stage 1 FG bank 3 on line 1)

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (Build 0174 + Build 0175 runtime CRAM traces; build-verified Build 0175)
- **Applicability:** DURABLE palette-routing mechanism (rastan-direct)
- **Rediscovery Hazard:** HIGH
- **Addresses:** route table `palette_route_table` + `palette_route_lookup` (palette_hooks.s); carrier cache `fg_bank3_line_cache`/`fg_bank3_cache_valid`/`fg_bank3_route_seen` and `vdp_reassert_fg_bank3_line` (vdp_comm.s); staged_palette_words line 1 = arcade PC080SN FG bank 3 during scene 1.
- **Source Documents:** docs/design/Cody_build0175_palette_route_lut_candidate.md
- **Related Findings:** KF-043 (bank-51/line-3 sprite ownership), KF-045 (Stage 1 FG palette carrier), KF-010 (BG/FG staging + full-plane commit)
- **Related Issues:** OPEN-017
- **Last verified:** 2026-07-15 (Build 0175)

**Finding.** Genesis CRAM-line ownership is scene-dependent, so a fixed `FG_PLANE_ATTR_HI = line N` guess cannot be correct across frontend and gameplay. Model it as a route table keyed on `(scene_id, owner, arcade_bank) -> (genesis_line, flags)`. For Stage 1: line 0 = arcade bank 0 (HUD), line 1 = arcade FG bank 3 during gameplay / frontend plane palette during title-story, line 2 = arcade BG bank, line 3 = arcade bank 51 (sprites). Line 1 is genuinely FREE to carry FG bank 3 during gameplay because nothing writes it during scene 1 — but a pre-gameplay frontend write leaves it holding a stale palette (this was the Build 0174 "raw steak" FG). Fix (classification A): the palette hooks snapshot the converted bank 3 into a carrier cache when they produce it, and a scene-1-gated VBlank re-assert restores the route-selected line from that cache if it drifts, marking palette_dirty. This does NOT globally suppress any palette hook and does NOT touch frontend line 1 (scene 0). Verified: gameplay line 1 == arcade bank 3 byte-exact; FG cells 996/996 on line 1; BG 2048/2048 on line 2; title/story line 1 preserved.

**Use as prior.** When a gameplay palette line shows the wrong colors but the tiles/cells correctly point at that line, check whether the line is (a) written by the arcade only pre-gameplay and (b) left holding a different scene's owner. If so, the fix is a scene-gated carrier re-assert from a cache captured at production time — never a global hook suppression or a fixed-line re-guess. Extend `palette_route_table` for new (scene, owner, bank) → line routes rather than hardcoding line bits.

---

## KF-047 — PC090OJ final SAT cap is too late; dirty mirror frames must derive bounded changed-record candidates

- **Status:** ACTIVE
- **Confidence:** STRONG (Build 0175/0176/0177 timing traces, Build 0177 candidate-flow proof, Build 0178 resident-cache restoration timing, and Build 0180 SAT-dirty byte-change gating)
- **Applicability:** PC090OJ sprite preparation / retained mirror / Genesis SAT worklist budgeting (rastan-direct)
- **Rediscovery Hazard:** HIGH
- **Addresses:** `vdp_prepare_sprites`, `pc090oj_object_ram`, `pc090oj_mirror_shadow`, `pc090oj_mirror_dirty`, `pc090oj_candidate_bitset`, `pc090oj_candidate_count`, `.Lpc090oj_set_all_candidates`, `.Lpc090oj_process_candidates`, `.Lpc090oj_mark_changed_candidates_since_shadow`, `.Lpc090oj_activate_record`, `.Lpc090oj_place_record_in_slot`, `pc090oj_sat_dirty`, `pc090oj_tile_dma_count`, `staged_sprite_active_count`
- **Source Documents:** docs/design/Cody_build0176_0177_pc090oj_presat_output_budget.md; docs/design/Cody_build0178_sprite_helper_residual_efficiency.md; docs/design/Cody_build0180_pc090oj_sat_dirty_enemy_offscreen.md
- **Related Findings:** KF-010, KF-032, KF-038, KF-043, KF-046
- **Related Issues:** OPEN-017, OPEN-024, OPEN-001 context
- **Last verified:** 2026-07-16 (Build 0180)

**Finding.** Full PC090OJ mirror/state tracking is required, but full expensive Genesis sprite-output preparation is not. Build 0175/0176 timing proved the dominant service cost was before DISPLAY_OFF in `vdp_prepare_sprites` (~35 ms / >2 frames), not the BG/FG commit section. Andy's Build 0176 mirror-shadow memoization did not materially improve timing because a dirty mirror still expanded into `.Lpc090oj_set_all_candidates`, forcing a full 256-record candidate pass before the final 80-SAT-entry cap could help. Build 0177 changed the boundary: `pc090oj_object_ram` still tracks all 256 records, but dirty frames compare the mirror against `pc090oj_mirror_shadow` and mark only changed 8-byte records as candidates; live producer candidates are preserved; bootstrap/global-control paths still use a full sweep. Runtime proof: Build 0177 gameplay candidate-flow averaged `14.00` live entry candidates plus `6.04` changed mirror tuples, `20.04` candidates after marking, and `0` after processing; gameplay `.Lpc090oj_set_all_candidates` hits were `0`. Timing improved from Build 0176 `DISPLAY_OFF=524/1500=0.349/frame`, prep ~`35.7 ms`, to Build 0177 `DISPLAY_OFF=703/1500=0.469/frame`, prep ~`12.0 ms`. Build 0178 then removed the expired Build 0163 gameplay-only forced tile-DMA requeue inside `.Lpc090oj_worklist_set`, allowing the existing resident-code equality check to cancel unchanged sprite tile work. This reduced gameplay tile-DMA work from `18/24` entries to about `6` per serviced frame and reduced dense/later DISPLAY_OFF time from `2.217 ms` to `1.175 ms`, with no BG/FG dirty-row evidence in the sampled timing windows. Build 0180 then proved the next residual budget boundary: animation-only PC090OJ code changes can require tile-DMA without changing Genesis SAT bytes because SAT word2 uses the slot-resident tile index rather than the arcade sprite code. `.Lpc090oj_place_record_in_slot` had been marking `pc090oj_sat_dirty` for every represented-record resync; gating SAT dirty on actual staged-SAT word changes reduced SAT dirty at DISPLAY_OFF from `503/503` to `1/523`, while leaving legitimate tile-DMA animation work intact.

**Use as prior.** Do not rediscover PC090OJ slowdown as merely a final SAT-emission cap problem. The Genesis 80-sprite limit must constrain output work before expensive decode/representation/tile-DMA/SAT construction, while retaining the full arcade mirror for correctness. It is valid to scan/compare all 256 lightweight mirror tuples to derive changed candidates, but dirty-frame processing must not mark all 256 records unless bootstrap or a proven global-control change requires full reevaluation. Also check for stale diagnostic forcing that bypasses resident caches: unchanged `sprite_tile_resident_code[slot]` must be allowed to cancel tile-DMA worklist entries. Animation-only sprite-code changes may still need tile-DMA but should not force SAT DMA unless the staged SAT words actually change. If sprites are still missing, first distinguish mirror existence from output eligibility/rejection; do not hardcode enemies, drop mirror records, force visibility, or broad-disable SAT/tile DMA as a performance fix.

---

## KF-048 — PC090OJ helper mirror sizing is build-time configurable (PC090OJ_MIRROR_RECORDS); default 256, safe to cap

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (build-verified 256/128/80, deterministic; MAME rate/represented/oob evidence)
- **Applicability:** DURABLE build/tuning mechanism (rastan-direct)
- **Rediscovery Hazard:** MEDIUM
- **Addresses:** `apps/rastan-direct/Makefile` var `PC090OJ_MIRROR_RECORDS` (default 256) -> generated `out/pc090oj_config.inc` (`PC090OJ_MIRROR_RECORDS`/`PC090OJ_MIRROR_BYTES`/`PC090OJ_BITSET_BYTES`) included by `pc090oj_hooks.s`. `PC090OJ_HW_ACTIVE_END = PC090OJ_HW_BASE + PC090OJ_MIRROR_BYTES`. Bounds checks in `.Lpc090oj_emit_slot` / `.Lpc090oj_family_apply_record` (drop record>=N to `pc090oj_producer_oob_count`).
- **Source Documents:** docs/design/Andy_build0181_pc090oj_configurable_mirror_records.md
- **Related Findings:** KF-044 (player-source records), KF-046 (palette route), Build 0177 per-record change scan
- **Related Issues:** OPEN-017
- **Last verified:** 2026-07-16 (Builds 0181/0182/0183)

**Finding.** The PC090OJ helper mirror (object RAM, shadow, candidate/represented/waiting bitsets, record_to_slot) and every record loop bound / not-found sentinel are sized from a single build-time value. Default 256 is functionally identical to Build 0180 (the bounds checks never fire; oob=0). Overriding via `make release PC090OJ_MIRROR_RECORDS=128` (or 80) rebuilds deterministically with a smaller mirror; records beyond N are safely dropped (no memory overflow). Measured: capping to 128/80 raises the VBlank-service rate ~19% (0.477 -> ~0.57) with sprite representation roughly preserved (22..28), because the active/visible sprite set fits within ~80 records and the arcade addresses many records the Genesis never displays.

**Use as prior.** To tune how many PC090OJ records are mirrored/scanned/processed, change the one Make variable — do NOT hand-edit assembly constants (they all derive from the config). Keep the default at 256. When adding a record-indexed mirror access, make it derive its size from `PC090OJ_MIRROR_*` and bounds-check record indices against `PC090OJ_MIRROR_RECORDS`. Capping the mirror is a slowdown lever but does not fix black bars or the frozen actor-progression (no enemies / uncontrollable) roots.

---

## KF-049 — PC090OJ mirror cap below 122 corrupts Rastan: canonical player anchor lives at records 120..121

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (deterministic diagnostic sweep 80..128 + head-SAT runtime evidence)
- **Applicability:** DURABLE safe-lower-bound for the configurable PC090OJ mirror (KF-048)
- **Rediscovery Hazard:** MEDIUM
- **Addresses:** player anchor mirror records 120 (009E) / 121 (009F) = arcade-canonical player (0x041F5E A5+0x11B2 -> records 120..137, Build 0164). Low duplicate at records 0/1. Head SAT slot 0 @ staged_sprite_sat 0x00FFA1B0.
- **Source Documents:** docs/design/Andy_build0183_80_record_visual_rejection.md
- **Related Findings:** KF-048 (configurable mirror), KF-044 (player-source records / 0x041F5E mapping)
- **Related Issues:** OPEN-017
- **Last verified:** 2026-07-16 (Builds 0181..0190)

**Finding.** `PC090OJ_MIRROR_RECORDS` (KF-048) has a hard visual floor at **122**. Sweep of the head SAT sprite X (fixed 0x00FFA1B0): >=122 correct (screen X≈16, left); 116..120 head sprite empty; <=112 flipped to screen X≈288 (right) — `0x1A0 = (320 - x - 16) + 0x80`, the PC090OJ flip-screen transform. The low player records 0..14 are byte-identical across caps, so the corruption is not in their data: the represent/player composition is load-bearing on the **canonical player anchor records 120..121**. Dropping them (any cap <122) leaves the surviving low-duplicate records unable to compose Rastan, and the global flip-screen ends up applied. 128 and 256 render correctly, so this is a game/represent-architecture dependency, NOT a bug in the configurable-mirror mechanism (no code fix warranted).

**Use as prior.** When tuning the PC090OJ mirror cap, do not go below **122**; use **128** for margin. The arcade's real Stage-1 player sprite is the record-120..137 cluster (0x041F5E/Build 0164), not the low records 0..11 — any cap that drops 120..121 breaks Rastan's position/orientation. Keep project default 256.

---

## KF-050 — Player Rastan renders arcade-equivalently at 256/128; Genesis double-draws Rastan (canonical 120..137 + spurious low duplicates 0..17)

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (arcade-vs-Genesis PC090OJ record/SAT trace + rendered screenshots, Builds 0181/0182/0183)
- **Applicability:** DURABLE player-sprite composition fact (rastan-direct)
- **Rediscovery Hazard:** MEDIUM
- **Addresses:** arcade canonical Rastan records 120,121,124,125,126 (codes 009E/009F/008E/008F/0090); Genesis spurious low duplicates 0,1,4,5,6,8..11 via pc090oj_workram_block_sprites default path (hook_target_45dfa) copying A5+0x11B2 -> records 0..17. Player SAT: palette line 3, hflip=1, screenX 16..32.
- **Source Documents:** docs/design/Andy_player_sprite_composition_256_128_vs_arcade.md; screenshots states/traces/build0181_sprite/snap_*/
- **Related Findings:** KF-049 (mirror floor 122 / anchor 120..121), KF-044 (0x041F5E player-source mapping / Build 0164)
- **Related Issues:** OPEN-017
- **Last verified:** 2026-07-16 (Builds 0181/0182)

**Finding.** At the default 256 and diagnostic-safe 128 caps, Rastan's player sprite is arcade-equivalent: LEFT position (screenX≈16, arcade X=0x10..0x20), sprite palette line 3, hflip=1 (facing right), coherent barbarian composition — confirmed both by PC090OJ record/SAT trace and by rendered screenshots (256 and 128 identical to each other; both match the arcade barbarian). The red/orange broken cluster on the right is exclusively the Build 0183/80 cap artifact (records 120..121 dropped). HOWEVER, Genesis draws Rastan roughly twice: from the arcade-canonical records 120..137 AND from spurious low-duplicate records 0..17 written by the pc090oj_workram_block_sprites default path (hook_target_45dfa) — while arcade 0x045DFA is a different routine that does not copy A5+0x11B2. The duplicate overlaps the canonical Rastan (same position, adjacent tiles) so there is no visible corruption, but it consumes ~2x the 80-slot SAT budget.

**Use as prior.** The safe builds already render Rastan correctly; do not treat "Rastan is a red blob" as a 256/128 defect — that is the 80 artifact. The arcade player is the record-120..137 cluster only; the Genesis low-record player copy (0..17) is spurious (Build 0164 45dfa mismatch) and a candidate for a bounded cleanup to reclaim SAT slots (possibly relevant to missing-enemy SAT pressure). Not a mirror-mechanism bug.

---

## KF-051 — Spurious low-record Rastan duplicate owned by hook_target_41dae/45dfa (default block-copy helper); Build 0192 gameplay-gated suppression halves player SAT

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (arcade-vs-Genesis producer trace + before/after SAT/rate measurement + screenshots; build-verified Build 0192)
- **Applicability:** DURABLE PC090OJ producer-routing rule (rastan-direct)
- **Rediscovery Hazard:** MEDIUM
- **Addresses:** genesistan_pc090oj_hook_target_41dae / _45dfa -> default pc090oj_workram_block_sprites (A5+0x11B2 -> records 0..17, A5+0x0170 -> 18..21). Canonical player from hook_target_41f5e -> pc090oj_workram_block_sprites_41f5e (records 120..137 / 92..95). genesistan_current_scene_id gameplay gate = 1.
- **Source Documents:** docs/design/Andy_spurious_low_record_player_duplicate_sat_budget.md
- **Related Findings:** KF-050 (double-draw), KF-049 (mirror floor 122), KF-044 (0x041F5E / Build 0164 lineage)
- **Related Issues:** OPEN-017
- **Last verified:** 2026-07-16 (Build 0192)

**Finding.** hook_target_41dae and hook_target_45dfa replace arcade routines 0x041DAE/0x045DFA, which copy A5+0x508/0x5C8 -> records 57/96/140/46 (via 0x3D054) — NOT A5+0x11B2. But the Genesis hooks call the default pc090oj_workram_block_sprites, which copies the player block A5+0x11B2 -> records 0..17 (and A5+0x0170 -> 18..21) — an exact duplicate of what hook_target_41f5e already stages to canonical records 120..137/92..95 (Build 0164 address-split artifact). In Stage 1 gameplay arcade records 0..17 are empty, so the low copy is a proven Genesis-only spurious duplicate that draws Rastan ~3x and consumes ~2/3 of the 80-slot SAT budget on redundant player sprites. Build 0192 gates the default copy off in gameplay (scene 1) at both hooks: player SAT slots 18->6 (arcade-faithful), SAT chain 28->15, VINT rate 0.484->0.588 (+21%), records 0..17 writes ->0, with NO player/frontend regression (Rastan still coherent on the left; title/READY intact). Canonical player is independently maintained by hook_target_41f5e at the same frame rate, so suppression cannot make it stale.

**Use as prior.** When a Genesis PC090OJ producer duplicates a sprite, check whether a hook (41dae/45dfa) is using the default block-copy helper instead of the arcade routine's real work. The arcade player is the record-120..137 cluster only; the low-record copy (0..17) is spurious. Suppress spurious producer routes scene-gated (only where proven), never globally, and never by faking SAT / forcing position. A faithful re-implementation of arcade 0x041DAE/0x045DFA (records 57/96/140/46) remains a separate future task.

---

## KF-052 — Build 0192 VINT bottleneck has shifted from PC090OJ prep to the arcade VINT + main loop (58.5%); display-off window now tiny (0.40 ms)

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (fine-grained per-section VINT timing, Build 0192, 653 services)
- **Applicability:** DURABLE timing/budget fact (rastan-direct)
- **Rediscovery Hazard:** MEDIUM
- **Addresses:** _vblank_service sections; arcade VINT chain 0x3A208; vdp_prepare_sprites; display-off/on VDP reg-1 writes (0x8134/0x8174).
- **Source Documents:** docs/design/Andy_build0192_remaining_vint_budget_and_duplicate_census.md; chart docs/design/build0192_vint_budget_breakdown.png
- **Related Findings:** KF-051 (spurious dup suppression), KF-050 (double-draw)
- **Related Issues:** OPEN-017
- **Last verified:** 2026-07-16 (Build 0192)

**Finding.** Build 0192 VINT service = 26.55 ms = 1.59 frames (overruns the 16.667 ms 60 Hz budget by ~9.9 ms; effective rate 0.588, ~35 Hz). Per-section: arcade VINT + main loop 15.52 ms (58.5%), vdp_prepare_sprites 10.30 ms (38.8%), everything else < 0.3 ms each. The display-off window (off->on) is only 0.40 ms — the VRAM commits are now cheap (Build 0178 tile-DMA cache + Build 0180 SAT gating + Build 0192 half-sprite set). Rolling black bars are now a small (~6-scanline) mid-screen band because display-off is issued ~10.4 ms into the service (after prepare_sprites), landing ~line 124, and rolls because the 1.59-frame service period is non-integer. The dominant cost has SHIFTED from PC090OJ prep (which dominated earlier builds) to the arcade VINT + main loop — i.e., the injected tilemap/palette/PC090OJ hooks and game logic running during the arcade VINT tail.

**Use as prior.** Further slowdown/black-bar reduction must target the arcade-VINT/main-loop cost (58.5%) and/or move display-off into VBlank (the commit window is only 0.4 ms, so display-off may be unnecessary) — NOT PC090OJ prep alone, and NOT more duplicate suppression (the sprite set is already near arcade-faithful after Build 0192). These are VBlank-ordering / hook-cost tasks, not duplicate cleanups.

---

## KF-053 — family_apply_record double-sync eliminated (Build 0193): defer to the VBlank candidate path + unchanged-tuple fast path; 41f5e hook 6.54->1.76 ms, VINT rate 0.588->0.769

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (measured sub-bucket + full-budget before/after; screenshots; build-verified Build 0193)
- **Applicability:** DURABLE PC090OJ producer-path rule (rastan-direct)
- **Rediscovery Hazard:** HIGH
- **Addresses:** .Lpc090oj_family_apply_record (pc090oj_hooks.s); hook_target_41f5e runtime jsr @0x4215E; VBlank mark/process path (.Lpc090oj_mark_changed_candidates_since_shadow / .Lpc090oj_process_candidates).
- **Source Documents:** docs/design/Andy_fable_build0192_cycle_optimization_pass.md
- **Related Findings:** KF-052 (bucket attribution), KF-051 (0192 suppression), Build 0177 shadow-compare
- **Related Issues:** OPEN-017
- **Last verified:** 2026-07-16 (Build 0193)

**Finding.** The 0x041F5E player block copy synced all 22 records inline every service (decode+SAT under 15-reg movem+SR mask = 6.54 ms in the arcade main-loop bucket) even for value-identical tuples, then set mirror_dirty so the VBlank shadow scan re-marked and process_candidates synced the same records a SECOND time. Build 0193 makes family_apply_record behave like every other producer: skip value-identical tuples (Build 0177 invariant: identical bytes => identical decoded output), else write mirror + set candidate; the proven VBlank path syncs exactly once before the same service's commit — VRAM output per service unchanged. Measured: 41f5e hook 6.541->1.762 ms; total service 26.554->21.669 ms (1.59->1.30 frames); rate 0.588->0.769 (~46 Hz); Rastan/title/READY/BG/FG/palette all correct.

**Use as prior.** PC090OJ producers must NOT sync inline + clear their candidate (that forces the VBlank path to redo the work); the correct producer contract is: bounds-check, skip identical tuples, write mirror, candidate_set, mirror_dirty. Remaining measured costs: prepare scan 4.16 ms + shadow copy 2.0 ms (candidates make the scan near-redundant — future candidate with debug guard), and the VBlank commit-first reorder (~0.3 ms commit window) is the highest-value remaining black-bar fix.

---

## KF-054 — VBlank commit-first reorder is unsafe without full double-buffering: SAT is produced in-service, all planes/palette/scroll by the arcade VINT

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (source data-lifetime trace + empirical static-motion measurement, Build 0193)
- **Applicability:** DURABLE presentation-ordering constraint (rastan-direct)
- **Rediscovery Hazard:** HIGH
- **Addresses:** _vblank_service (vdp_comm.s); staged_sprite_sat vs staged_bg/fg_buffer/staged_palette_words/staged_scroll_*; arcade VINT tail jmp 0x3A208.
- **Source Documents:** docs/design/Andy_build0193_vblank_commit_first_reorder.md
- **Related Findings:** KF-052/KF-053 (VINT budget), KF-015 (full-plane scroll model)
- **Related Issues:** OPEN-017
- **Last verified:** 2026-07-16 (Build 0193)

**Finding.** In the current architecture the sprite SAT is produced INSIDE _vblank_service by vdp_prepare_sprites (which reads the PC090OJ mirror), while BG/FG plane, palette, and scroll staging are all produced by the ARCADE VINT that runs after the tail jmp 0x3A208 (between services). Coherence holds only because the current order runs prepare immediately before the commit: prepare reads the mirror left by arcadeVINT_{N-1} and the planes/scroll staging is also arcadeVINT_{N-1}, so all classes reflect one arcade game frame. A commit-first reorder (commit at VBlank entry, prepare afterward) commits SAT from prepare_{N-1} (= arcadeVINT_{N-2}) against planes/scroll from arcadeVINT_{N-1} -> sprites lag the background by one frame -> tearing/positional mismatch under motion. The coherent {SAT+tiles+BG+FG+palette+scroll} snapshot exists only momentarily and is overwritten by the next arcade VINT, so a coherent commit-first requires double-buffering the whole ~4.2K-word snapshot (copy = ~0.4 frame, or a broad hook-destination-swap change). NOT bounded. The black band's root is the service overrunning one frame (prepare ~10 ms pushes DISPLAY_OFF to ~line 124 mid-screen); the coherence-preserving fix is to reduce prepare below ~2 ms (KF-053 scan/copy elimination) so prepare+commit fits inside VBlank.

**Use as prior.** Do NOT reorder _vblank_service to commit before prepare — it de-syncs sprites from planes/scroll. A naive reorder will appear safe ONLY because the game is currently frozen (measured: scroll and SAT head-X change 0x/900 gameplay samples); it tears once progression is fixed. To move the commit into real VBlank, either make prepare cheap enough that prepare+commit fits in VBlank (coherent, preferred) or design a full double-buffered presentation snapshot (separate larger task). No structured-metadata owner exists for _vblank_service ordering.

---

## KF-055 — Exodus READY lock at 0x3A342/0x3A346 is a TC0140SYT sound busy-wait on unredirected read 0x3E0003 (emulator-dependent open bus)

- **Status:** ACTIVE
- **Confidence:** CONFIRMED in MAME (loop exits, 0x3E0003=0x00); Exodus lock is Tighe's external observation (consistent with the mechanism)
- **Applicability:** DURABLE strict-emulator / sound-handshake boundary (rastan-direct)
- **Rediscovery Hazard:** HIGH
- **Addresses:** runtime loop 0x0003A33E..0x0003A346 (arcade 0x3A13E..0x3A146, sound-command dispatcher); TC0140SYT status read 0x0003F2A4 / arcade 0x3F0A4 (`moveb 0x3E0003,%d0`); send 0x3F284/arcade 0x3F084; 0x3E0000-0x3E0003 = arcade TC0140SYT (absent on Genesis).
- **Source Documents:** docs/design/Andy_exodus_ready_loop_entry_trace.md
- **Related Findings:** KF (sound suppression opcode_replace entries in spec)
- **Related Issues:** OPEN-017, OPEN-003 (emulator divergence)
- **Last verified:** 2026-07-16 (Build 0193, MAME)

**Finding.** The arcade sound-command dispatcher (arcade 0x3A126) sends queued commands (A5+0x292..0x297) to the TC0140SYT and busy-waits at 0x3A33E-0x3A346 (`bsr 0x3F29C; btst #0,d0; bne`) for the sound CPU ready bit (0x3E0003 bit 0). The spec suppresses the TC0140SYT WRITE side (reset/bank) but leaves the status-READ busy-wait (arcade 0x3F0A4, 0x3E0003) unredirected. Genesis has no TC0140SYT; 0x3E0003 is out-of-physical-ROM cartridge space (ROM 1.58 MB; addr ~3.87 MB) whose value is emulator open bus. MAME/BlastEm read 0x00 (bit 0 = 0) -> loop exits -> gameplay; Exodus reads bit 0 = 1 -> loop spins forever -> READY lock. The earlier-observed 0x702F0/0x702F6 and 0x702BA/0x702C0 loops are normal bounded VBlank dbf commit loops (palette + FG strips), not the lock.

**Use as prior.** Any arcade sound/coprocessor handshake that busy-waits on an absent Genesis chip register is emulator-open-bus-dependent and will lock strict emulators (Exodus) while lenient ones (MAME/BlastEm return 0) pass. The fix class is to redirect the READ (not just suppress the write) to return the ready value, or route the handshake through the Genesis Z80 sound path — never NOP the loop. Check the read value at the poll address before assuming a timing/interrupt cause.

---

## KF-056 — Build 0194 redirects the TC0140SYT status read (0x3E0003) so the sound busy-wait exits on all emulators (Exodus READY lock fixed)

- **Status:** ACTIVE
- **Confidence:** CONFIRMED in MAME (loop deterministically exits; gameplay/visuals intact); Exodus fix by construction (open-bus dependency removed)
- **Applicability:** DURABLE strict-emulator sound-handshake fix (rastan-direct)
- **Rediscovery Hazard:** MEDIUM
- **Addresses:** opcode_replace arcade 0x03F0A4 / runtime 0x0003F2A4: `moveb 0x3E0003,%d0` -> `andi.l #0xFFFFFFFE,%d0`. Loop 0x3A33E-0x3A346; subroutine 0x3F29C.
- **Source Documents:** docs/design/Andy_build0194_tc0140syt_status_read_redirect.md
- **Related Findings:** KF-055 (root cause)
- **Related Issues:** OPEN-017, OPEN-003
- **Last verified:** 2026-07-16 (Build 0194, MAME)

**Finding.** Per KF-055 the Exodus READY lock is the TC0140SYT sound busy-wait reading emulator-open-bus at 0x3E0003. Build 0194 replaces the single-caller status read at arcade 0x3F0A4 with `andi.l #0xFFFFFFFE,%d0`, forcing bit 0 (busy) clear so the arcade loop `btst #0,d0; bne` falls through naturally. Byte-exact 6->6, no NOP, no branch/loop/state change; the sole caller uses only bit 0 and overwrites d0 after. MAME: D0 bit 0 clear 3/3, loop exits, gameplay reached, rate 0.771 (no regression vs 0193), Rastan/title/READY/BG/FG/palette all correct. Removes the open-bus dependency, so Exodus (and any emulator) exits the loop deterministically.

**Use as prior.** When suppressing an absent-hardware coprocessor handshake, redirect the busy-status READ (not just the writes) to the ready value; a single andi.l/moveq at the read is enough when the poll only tests one bit and the caller discards the rest. Never NOP the wait loop or force its branch. opcode_replace count is now 152.

---

## KF-057 — Player control input chain: ten raw-literal latch reads (0x10C016) rebased in Build 0196; control still blocked by un-dispatched player routine (0x51090 jsr skipped)

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (live latch/shadow traces + ROM byte verification + zero-hit execution taps, Builds 0195/0196)
- **Applicability:** DURABLE input-architecture + frozen-progression boundary (rastan-direct)
- **Rediscovery Hazard:** HIGH
- **Addresses:** input latch A5+0x16 = 0xFF0016 (writer arcade 0x3A796, gate A5+0x34); shadows 0xFFA1A8..AB; ten rebased readers 0x5277A/0x527D4/0x527E4/0x527F4/0x52804/0x528CA/0x528DA/0x528EA/0x528FA/0x52BC8 (+ 0x5102E from Build 0158); player-control routine arcade 0x52732; sole caller 0x51090 jsr (skipped by 0x5108C braw 0x51096); gatekeeper 0x5132A / A5+0x10E8 state machine.
- **Source Documents:** docs/design/Andy_fable_build0196_player_control_and_mirror192.md
- **Related Findings:** KF-042 (0x10C016 raw literal, Build 0158), KF-044 (player source block / frozen spawn), KF-049 (mirror floor)
- **Last verified:** 2026-07-17 (Builds 0196/0197)

**Finding.** The Genesis input plumbing is fully correct through the latch: pad -> `rastan_direct_update_inputs` -> active-low shadows (P1 byte bit0..5 = U/D/L/R/B=attack/C=jump, exact arcade P1 layout) -> redirected port reads (0x3A4A2/0x3A778 -> shadow) -> arcade latch write A5+0x16 (0xFF0016), verified live (Right=0xF7, Left=0xFB, C=0xDF; gate A5+0x34=1). The player-control DISPATCH however read the latch via raw absolute `movew 0x10C016,%d0` at ELEVEN sites; Build 0158 rebased one (0x5102E) and Build 0196 rebased the remaining TEN (byte-neutral -> 0x00FF0016; opcode_replace count 162). ROM 0x10C016 reads 0xEFFF (low byte 0xFF = active-low nothing-pressed), so pre-0196 the control code saw "no input" forever. AFTER the rebase control is STILL blocked: the ten readers never execute because the sole caller of the player-control routine (arcade 0x51090 `jsr 0x52732`) sits after an unconditional `braw 0x51096` at 0x5108C; only the gatekeeper `jsr 0x5132A` (A5+0x10E8-driven player-state machine) can route into it, and it never does — while the master gameplay routine demonstrably runs (0x5102E command read fires continuously). This un-dispatched player routine is the frozen-progression root shared with missing enemies/scroll.

**Use as prior.** Input-layer work is DONE: shadows, port redirects, latch, bit mapping, and all eleven latch readers are correct — do not re-audit them for control bugs. The next control boundary is exclusively WHY the 0x5132A/A5+0x10E8 state machine never activates the 0x51090 player-control call (spawn-state completion; see KF-044). Beware m68k prefetch: execution taps at a routine head adjacent to another routine's end fire on prefetch without execution — verify with taps deeper inside the routine.

---

## KF-058 — Build 0198 makes Rastan controllable: 29-site raw-literal family 0x10D37A (per-frame input copy A5+0x137A) rebased; mode=action-state semantics decoded

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (live control test: walking/jump/fall + camera scroll; arcade-matched mode transitions; build-verified 0198/0199)
- **Applicability:** DURABLE input/action-state architecture (rastan-direct); THE frozen-progression root fix
- **Rediscovery Hazard:** HIGH
- **Addresses:** per-frame input copy A5+0x137A (writer 0x51034 a5-relative from latch read 0x5102E); 29 rebased readers 0x514A4..0x52A1A (`30390010D37A`->`303900FF137A`); action state A5+0x10E8 (0=idle,1=walk,2=jump,3=fall,8=death); HP A5+0x13A (init 0x3000; 0x517E6 death check); substate A5+0x1364 (walk anim).
- **Source Documents:** docs/design/Andy_fable_build0198_player_action_state_input_copy_rebase.md
- **Related Findings:** KF-057 (latch layer), KF-042 (0x10C016), KF-044 (raw-literal class)
- **Related Issues:** OPEN-017
- **Last verified:** 2026-07-17 (Builds 0198/0199)

**Finding.** The player action state machine (0x514A4..0x52A1A: gatekeeper heads 0x515B6/0x51600 + every walk/jump/attack handler) reads the per-frame input copy A5+0x137A exclusively through raw literal `movew 0x10D37A,%d0` — 29 sites, all previously reading Genesis ROM constant 0xEEEE (phantom frozen input). The copy itself was always correct (master routine 0x51034 writes it a5-relative from the Build-0158-rebased latch read every frame). Rebasing the 29 sites (byte-neutral) completes the 40-site input-read family (11 latch + 29 copy) and RESTORES CONTROL: Right -> mode=1 walking with camera scrollX advancing; C -> mode=2 jump; descent -> mode=3 with scrollY following; substate walk-cycle animates; arcade-matched semantics. This unfroze the entire progression (scroll was static for hundreds of builds). Mode is the ACTION state, not a spawn gate; A5+0x13A is HP (death -> mode=8 at 0x517E6); the 0x51090 `jsr 0x52732` is dead code in this flow on both machines.

**Use as prior.** The input chain is now FULLY complete (pad->shadow->latch->copy->40 readers); do not re-audit it. Player-adjacent raw-literal families follow the pattern: find `3039/1039/xx39 0010 xxxx` absolute reads of a5-mirrored fields and rebase byte-neutrally (+0xEE4000); the action state machine's a5-relative accesses always worked. With progression live, next tasks (enemies, sky-reset, FG streaming, black bars) must be re-evaluated against a SCROLLING game — prior static-frame findings may shift.


---

## KF-059 — Build 0200 fixes jump/fall stuck-at-top via copied-ROM arc-table pointer relocation

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (arcade-vs-Genesis jump trace + ROM byte verification + Build 0200/0201 validation)
- **Applicability:** DURABLE copied-ROM data-pointer relocation rule for player action physics (rastan-direct)
- **Rediscovery Hazard:** HIGH
- **Addresses:** player action state `A5+0x10E8` mode 2/3; arc pointer `A5+0x1332`; arc index `A5+0x1336`; pending flag `A5+0x1272`; vertical accumulator `A5+0x1262`; patched arcade PCs `0x0505DC`, `0x0514B8`, `0x0520DC`, `0x0520E6`, `0x05211A`, `0x052124`, `0x052150`, `0x05215A`, `0x05218E`, `0x052198`, `0x0521CA`, `0x0521D4`, `0x052212`, `0x05221C`, `0x052250`, `0x05225A`, `0x052298`, `0x0522A2`, `0x0522D6`, `0x0522E0`, `0x052310`, `0x05233E`, `0x0523C4`.
- **Source Documents:** docs/design/Cody_build0200_jump_fall_pending_move_flag.md; traces under states/traces/build0200_jump_fall_pending_move/
- **Related Findings:** KF-057, KF-058, KF-039/KF-044 raw-literal class
- **Related Issues:** OPEN-017
- **Last verified:** 2026-07-17 (Builds 0200/0201)

**Finding.** Build 0198 restored player control, but jump mode used embedded arcade ROM data-pointer literals such as `0x0005B548` for the jump/fall arc tables. In the Genesis copied-ROM layout, `address_map.json` places arcade data `0x0005B548` at runtime Genesis `0x0005B748`; leaving the raw literal unrelocated made the arc walker read runtime `0x0005B548` (mapped to arcade `0x0005B348`) whose bytes begin `00AD 00AD...` instead of the real arc table `FFFF 0004 0004 0003...`. The first jump step therefore loaded `A5+0x1262=0x00AD` instead of `0x0004`, causing `A5+0x1272=1`; the faithful branch at runtime `0x51564` then skipped the arc walker while the oversized pending movement drained, freezing `A5+0x1336` around 1 and producing the stuck/high jump. Build 0200 rebased the active arc-pointer literals and compare immediate byte-neutrally to the copied-ROM locations (`0x5B516->0x5B716`, `0x5B548->0x5B748`, `0x5B570->0x5B770`, `0x5B5A2->0x5B7A2`, `0x5B5EC->0x5B7EC`, `0x5B62E->0x5B82E`). Post-fix, Build 0200/0201 read pointer `0x0005B748`, first accumulator `0x0004`, `A5+0x1272` no longer sticks high, arc index reaches 18, and mode 3 transition is restored in the trace.

**Use as prior.** Do not re-chase this symptom as held-C retriggering, input-edge handling, collision, or a bad `A5+0x1272` clear. The pending flag was behaving according to the arcade branch; Genesis fed it the wrong movement magnitude because copied-ROM **data pointer literals** were not relocated. For future movement/physics defects, audit embedded ROM data-pointer immediates in active action-state routes against `address_map.json`, not by `+0x200` assumption alone. Residual exact jump cadence/visual feel, if any, is a separate timing/control-flow observation, not proof that this pointer fix failed.

---

## KF-060 — Enemy PC090OJ records (46/57/96/140) never staged: arcade writers 0x41DAE/0x45DFA NOPped, replacement hook misroutes + Build 0192 gameplay-skip

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (writer provenance + Genesis mirror evidence: populated actor block 0x2C8 → blank record 140; player record 120 real)
- **Applicability:** DURABLE PC090OJ enemy/actor sprite staging (rastan-direct); root of "no enemies appear"
- **Rediscovery Hazard:** HIGH
- **Addresses:** arcade enemy writers 0x41DAE (blocks A5+0x508/0x5C8/0x2C8/0x748 → records 57/96/140/46) and 0x45DFA (A5+0x5C8/0x748/0x8C8), both via actor→sprite expansion 0x3D054 (writes records through a1@+, sub-engine 0x3C902 at 0x3C982/0x3C990 — redirectable). Genesis NOPs them (0x42060..0x4208E etc.) and installs hook_target_41dae/41f5e/45dfa. Mirror pc090oj_object_ram=0xFFA9D8.
- **Source Documents:** docs/design/Andy_opus_build0202_enemy_record46_writer_provenance.md; docs/design/Cody_build0202_enemy_spawn_and_visual_issue_ledger.md
- **Related Findings:** KF-051 (Build 0192 duplicate suppression — the same gate that skips these hooks), KF-047/048/049/050
- **Related Issues:** OPEN-017, OPEN-024
- **Last verified:** 2026-07-17 (Build 0200)

**Finding.** The arcade enemy/actor sprite writers 0x41DAE and 0x45DFA expand actor-staging blocks into PC090OJ records 57/96/140/46 via engine 0x3D054. The Genesis port NOPped these routines and replaced them with hook_target_41dae/45dfa → pc090oj_workram_block_sprites, which (a) in Stage-1 gameplay SKIPS entirely (Build 0192 scene gate, cmpi.b #PC090OJ_SCENE_GAMEPLAY_ID), and (b) outside gameplay copies the WRONG source (player block A5+0x11B2) to the WRONG records (0..17/18..21). Only the player path (hook_target_41f5e → pc090oj_workram_block_sprites_41f5e, records 120..137/92..95) is faithfully reimplemented. Genesis mirror records 46/57/96/140 stay at blank placeholder [0000 0100 0000 0100]; record 120 (player) is real. Block A5+0x2C8 (→140) is populated (6 active) yet record 140 is blank — isolating the staging drop independent of actor population. Classification E. The port's own source (pc090oj_hooks.s:317-320, 494-503) documents this as a deferred gap.

**Use as prior.** A faithful fix is architecturally viable — the expansion engine 0x3D054 writes via a1@+, so a Genesis hook can point a1 at pc090oj_object_ram+rec*8 and call the relocated arcade expansion (0x3D254) — but it is a multi-routine reimplementation (4 actor blocks + per-block active/count/blank-fill logic + verify 0x3D054 sub-engines 0x4770E/0x3F0BC/0x3FFDC/0x3FFF0/0x3C902 and their ROM sprite-layout tables relocate correctly + candidate marking + avoid re-introducing the Build 0192 duplicate Rastan). NOT a byte-neutral rebase. Before implementing, resolve the remaining unknown: whether arcade actor block A5+0x748 (record 46's source) is populated at the matched point while Genesis 0xFF0748 is empty (pure staging gap = E) OR the enemy-logic that fills it also diverges (upstream spawn = B/C). Do not hardcode records, force SAT, or raise the mirror cap to "see" enemies.

---

## KF-061 — Enemy staging framework is safe, but arcade expansion engine 0x3D254 cannot be called from the hook, and the actor blocks are unpopulated upstream (refines KF-060)

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (Build 0202 attempt + engine-disable bisect: engine-enabled locks the player in mode 3; engine-disabled restores Build 0200 control exactly)
- **Applicability:** DURABLE — bounds the enemy-staging fix
- **Rediscovery Hazard:** HIGH (prevents re-attempting the same unsafe engine call)
- **Addresses:** arcade actor→sprite engine 0x3D054 (genesis 0x3D254) → 0x3CB02 family; actor blocks A5+0x508/0x5C8/0x2C8/0x748/0x8C8; mirror pc090oj_object_ram; hooks hook_target_41dae/45dfa.
- **Source Documents:** docs/design/Andy_opus_build0202_enemy_actor_staging_implementation.md
- **Related Findings:** KF-060 (writer provenance), KF-051 (Build 0192 duplicate suppression)
- **Related Issues:** OPEN-017, OPEN-024
- **Last verified:** 2026-07-17 (Build 0200 baseline)

**Finding.** A faithful Genesis reimplementation of the arcade enemy writers 0x41DAE/0x45DFA was built (scratch buffer + block iteration + family_apply_record flush + candidate marking; GATE_PASS, source-only). Bisect proved: the staging FRAMEWORK is safe (blank-only variant restores Build 0200 control exactly, player records intact), but CALLING the relocated arcade expansion engine 0x3D254 from the hook CORRUPTS player/collision state — the player locks in mode 3 (fall) from gameplay start and never gains control. Cause: at the matched window the Genesis enemy actor blocks are unpopulated (records 46/57/96/140 blank-fill only, no valid code), so the engine indexes its ROM sprite-layout tables with invalid actor fields and touches shared state. Blank-only staging yields zero enemies (no improvement). A full clone of 0x3CB02's multi-case sprite engine is out of bounded scope.

**Use as prior.** Do NOT call 0x3D254 from a Genesis hook against unpopulated/garbage actor blocks — it regresses control (proven). The enemy fix is blocked UPSTREAM: the arcade routine that populates A5+0x748 (and siblings) with valid enemy actor structs must be found and its Genesis divergence (spawn/progression/NOPped enemy-logic/raw-WRAM-literal) resolved FIRST. The staging framework from Build 0202 is reusable once valid actors exist. Decisive next evidence: arcade write-watch on A5+0x748 (0x10C748) vs Genesis 0xFF0748 at the matched frame (needs arcade romset). Do not ship blank-only staging (churn, no enemies), do not raise the mirror cap, do not force records.

---

## KF-062 — Genesis DOES populate enemy actor blocks (camera/scroll spawn works); enemy-visibility blocker is the NOPped staging + unsafe engine, plus sub-phase progression (revises KF-060/061 upstream framing)

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (live arcade-vs-Genesis WRAM sampling, both emulators)
- **Applicability:** DURABLE — redirects the enemy investigation
- **Rediscovery Hazard:** HIGH (prevents re-chasing a nonexistent "unrelocated spawn pointer")
- **Addresses:** camera A5+0x10B8 (spawn gate cmpiw #160 at 0x4580C/0x45EFC/0x4B170/0x4B9C4/0x4C3BE); scroll velocity A5+0x10D8; stage A5+0x118; sub-phase A5+0x13E; stage-init table arcade 0x50850 / genesis 0x50A50 (relocated, verified); actor blocks A5+0x2C8/0x748.
- **Source Documents:** docs/design/Andy_opus_build0203_enemy_actor_population_and_expansion_fix.md
- **Related Findings:** KF-060 (staging NOPped/misrouted), KF-061 (engine-call unsafe), KF-059 (jump/fall)
- **Related Issues:** OPEN-017, OPEN-024
- **Last verified:** 2026-07-17 (Build 0200, arcade romset via -rompath roms)

**Finding.** The arcade Rastan romset runs under MAME (`-rompath roms`; the `roms/allregions` set is bad and shadows it). Live comparison shows Genesis actor population is NOT globally broken: with the camera scrolling (A5+0x10B8 advancing past the spawn gate of 160, driven by scroll velocity A5+0x10D8), block A5+0x2C8 holds 6 entries and block A5+0x748 (rec 46) spawns (~F1800). The stage-init table pointer is correctly relocated (0x50850->0x50A50, data byte-identical), the spawn dispatcher/preprocessor (0x450D8/0x4580C) are intact, and spawn-control fields (stage 0x118, sub-phase 0x13E, wave 0x21C, trigger 0x2DE) match arcade. There is NO unrelocated pointer / raw literal / NOPped routine on the population path. Enemies still don't reach the screen because (1) the staging routines 0x41DAE/0x45DFA are NOPped and the expansion engine 0x3D254 is never called and is unsafe to call from a hook (KF-060/061), and (2) sub-phase progression diverges (Genesis A5+0x13E cycles 1->0 with resets vs arcade 1->2), the known level-reset symptom, limiting later waves.

**Use as prior.** Do NOT search for an "unrelocated enemy spawn pointer" or a raw-literal in the population path — there isn't one; population works. The enemy-visibility blocker is the staging/expansion layer (KF-061: make 0x3D254 safe to call on a validated actor, then drive the Build 0202 framework) and the sub-phase/level-reset progression bug. Both are separate bounded investigations, not single-instruction rebases. Arcade is now runnable for direct comparison (`-rompath roms`).

---

## KF-063 — Expansion engine 0x3D254 is safe on validated actors; Build 0204 fixes record-46 empty output by restoring shared 0x3C950 PC090OJ writes

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (Build 0203 diagnostic proved valid-code-guarded record-46 staging preserves player control; Build 0204 proved nonzero record-46 output reaches PC090OJ representation)
- **Applicability:** DURABLE — unblocks the enemy-staging approach; supersedes KF-061's "engine unsafe" as unconditional
- **Rediscovery Hazard:** HIGH
- **Addresses:** engine `runtime_genesis_pc 0x0003D254` (`arcade_pc 0x0003D054`, JSON-mapped); shared patched site `runtime_genesis_pc 0x0003CB50` (`arcade_pc 0x0003C950`, JSON-mapped); block A5+0x748 record-46 path; `genesistan_hook_text_writer_3c950`; `genesistan_pc090oj_hook_target_41dae`.
- **Source Documents:** docs/design/Andy_opus_build0203_single_actor_expansion_engine_safety.md; docs/design/Cody_build0204_pc090oj_record46_expansion_output_fix.md; docs/design/Cody_build0205_pc090oj_enemy_visual_correctness.md
- **Related Findings:** KF-061 (engine unsafe in broad hook — now scoped to invalid actors), KF-060, KF-062
- **Related Issues:** OPEN-017, OPEN-024
- **Last verified:** 2026-07-17 (Build 0205 visual-correctness evidence pass against Build 0204)

**Finding.** Calling the relocated arcade actor->sprite engine `0x3D254` from a Genesis hook is SAFE when restricted to VALIDATED actors (active flag AND non-zero code `a4@(1)` AND arcade `a4@(0x36)==0` gate). Build 0203 staged ONLY block A5+0x748 (record 46) with that guard: the player stayed fully controllable (mode 0->1->2, walk/scroll/jump), no mode-3 lock, player records intact. This proves KF-061's corruption was classification B (the Build 0202 broad hook called the engine on block-0x2C8 code-0 invalid actors -> wild jump-table dispatch), not an inherent engine hazard. The Build 0203 code-zero output was then root-caused to a shared opcode-replacement collision: the engine's default shape path reaches `runtime_genesis_pc 0x03CB50` (`arcade_pc 0x03C950`), but that site had been replaced by `genesistan_hook_text_writer_3c950`, which only routed PC080SN C-window text staging and did not preserve the original non-C-window `(%a1)+` PC090OJ record writes. Build 0204 made the helper destination-aware: C-window `%a1` continues through FG staging, while non-C-window `%a1` restores the original sprite-record emitter semantics. Focused Build 0204 validation shows record 46 first becomes nonzero/visible at frame 785 (`[0000 0069 0275 0070]`), becomes represented at frame 786, and remains represented in SAT slot 16 with final sampled tuple `[0000 0069 0277 009B]`.

Build 0205 visual-correctness evidence (against the preserved Build 0204 ROM) adds an important acceptance boundary: reaching SAT is NOT sufficient to accept the enemy fix visually. Runtime MAME samples prove record 46/slot 16 owns the new output (`SAT=00E1 0502 C440 00F0/00EB`, tile `0x0440`, palette line `2`, resident code `0x0275 -> 0x0277`), and original arcade samples show the same PC090OJ code family for visible green enemy actors. However Genesis composite snapshots at the corresponding sampled frames did not show an arcade-equivalent enemy, and MAME Lua `:gen_vdp` `videoram` reads returned zero for the expected sprite tile address (`0x8800`) while also returning zero in prior probes; VDP-port Lua taps likewise did not fire. Therefore the downstream true-VRAM/tile-DMA residency boundary remains unresolved and requires debugger-side VDP command/VRAM evidence before any visual-correctness patch.

**Use as prior.** The engine CAN be driven safely from a hook with a non-zero-code guard — do not re-fear it wholesale. If a future PC090OJ engine path reaches `arcade_pc 0x03C950`, preserve both roles of that shared routine: PC080SN C-window text must route to Genesis tile staging, while non-C-window destinations must preserve the original PC090OJ tuple writes into the caller's `%a1`. Do NOT stage code-0 actors, force SAT entries, hardcode enemies, or route raw D-window writes. Build 0204 fixes only the first validated record-46 output boundary; it does not prove visual correctness. Before patching palette or sprite decode for record 46, prove whether true VRAM at `0x8800..0x887F` matches `rastan_pc090oj + 0x0277*128` after `.Lvcs_tile_dma`. Sibling actor blocks/records 57/96/140, sub-phase/level-reset progression, stale record 132, and bat respawn remain separate OPEN-017 work.

---

## KF-064 — Corrected lizard-man ownership: first Stage-1 lizard men = block A5+0x2C8 → composite records ~140..229 (codes 0x004B-0x0069); record 46 (code 0x0277) is a DISTINCT non-lizard sprite

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (live arcade-vs-Genesis PC090OJ dumps + snapshots; block-0x2C8-activity ↔ composite-record-count correlation)
- **Applicability:** DURABLE — corrects the record-46→lizard attribution that Build 0204/0205 assumed
- **Rediscovery Hazard:** HIGH (prevents re-tracing record 46's VRAM as the lizard)
- **Addresses:** lizard actors block A5+0x2C8 (codes 0x17/0x18/0x1C-0x1F/0x70) → engine-expanded composite PC090OJ records ~140..229 (output codes 0x004B-0x0069, word0=0x4046); record 46 = block A5+0x748 (code 0x0277), single non-lizard sprite.
- **Source Documents:** docs/design/Cody_first_lizard_record_ownership_true_vram_trace.md
- **Related Findings:** KF-063 (record 46 reaches SAT — still valid, but record 46 is NOT the lizard), KF-060/061/062
- **Related Issues:** OPEN-017, OPEN-024
- **Last verified:** 2026-07-18 (Build 0204, arcade via -rompath roms)

**Finding.** The first normally-encountered Stage-1 lizard men are the composite PC090OJ record groups ~140..229 (4 groups of 8, sprite codes 0x004B-0x0069, word0=0x4046), produced by the engine expanding actor block A5+0x2C8 (arcade actors codes 0x17/0x18/0x1C-0x1F/0x70; composite record count 16->52 tracks block-0x2C8 activity; on-screen positions match the visible green lizards). Record 46 (block A5+0x748, code 0x0277) is a DISTINCT single 8x8 sprite that flickers on/off near Rastan and is off-screen when the lizards are visible -- NOT a lizard body. On Genesis Build 0204: block A5+0x2C8 holds VALID lizard actors (e4-e8, codes 0x17/0x18 matching arcade; plus one code-0 invalid entry e0), but composite records 140..229 are BLANK because the current staging helper (pc090oj_hooks.s:533) processes ONLY block A5+0x748 (record 46). So Build 0204 fixed a secondary non-lizard sprite; the visible lizard men remain unstaged. The lizard chain breaks at the object-source/staging layer for block A5+0x2C8 (proven via WRAM/mirror sampling; no VDP-VRAM Lua reads relied upon). Decision-matrix Outcome A.

**Use as prior.** Do NOT patch or true-VRAM-trace record 46 for the lizard man. The lizard target is block A5+0x2C8 -> composite records ~140..229. Next bounded task: extend the proven KF-063 non-zero-code-guarded narrow staging to block A5+0x2C8 (skips code-0 e0, processes valid e4-e8; reproduce arcade 0x41DAE block-3 iteration: 9 entries, d2=10/19, a4@(5)/a4@(3) gates), then true-VRAM-trace the actual lizard records. Does NOT weaken KF-063 (engine-safe / 0x3C950-fix / record-46-reaches-SAT claims remain valid).

---

## KF-065 — Block A5+0x2C8 lizard writer semantics + Build 0205 whole-block-scratch staging route

- **Status:** ACTIVE (implemented candidate; visual/runtime acceptance pending)
- **Confidence:** CONFIRMED (arcade static reconstruction of 0x41E22 + live d2-stride measurement; engine d2-budget proven)
- **Applicability:** DURABLE — the implementation contract for staging the first visible lizard men
- **Rediscovery Hazard:** MEDIUM
- **Addresses:** arcade writer arcade_pc 0x00041E22 (block 3 of 0x41DAE); block A5+0x2C8; engine 0x3D054/runtime 0x3D254; shared 0x3C950/runtime 0x3CB50; composite records 140..238.
- **Source Documents:** docs/design/Andy_lizard_composite_pc090oj_staging_design.md; docs/design/Cody_lizard_composite_pc090oj_staging_implementation.md; docs/design/Cody_lizard_b5_activation_writer_provenance.md; docs/design/Cody_lizard_actor_activation_progression_fix.md
- **Related Findings:** KF-064 (ownership), KF-063 (engine safety + 0x3C950 fix), KF-060/061/062
- **Related Issues:** OPEN-017, OPEN-024
- **Last verified:** 2026-07-18 (Build 0206 lizard activation progression fix)

**Finding.** Arcade block A5+0x2C8 (writer arcade_pc 0x00041E22) iterates 9 64-byte entries, destination PC090OJ record 140, calling engine 0x3D054 with d2=10 (19 for entry index 8). The engine writes EXACTLY d2 records per active actor (loop subql #1,%d2 at 0x3C9A0/0x3C9E2), so %a1 advances by exactly d2 per entry -> deterministic record placement, total span records 140..238 (99 records). Validity gates: a4@(0)!=0 AND a4@(5)!=0 AND a4@(3)==0 (a4@(3)!=0 -> arcade 0x3EFBE special, not engine); code a4@(1)==0 is invalid (Build 0202 corruptor). Measured layout: entry0 (0x3EFBE special) -> records 140-143 code 0x017C (NON-lizard); entries1-3 inactive -> blank 150-179; entries4-8 (valid, codes 0x17/0x18) -> the visible lizard bodies records 180-229 (output codes 0x006D/0x0069). Shared 0x3C950 writer is Build-0204 destination-aware (non-C-window a1 -> sprite-direct), so composite writes to a WRAM scratch are preserved. Build 0205 implements the selected staging route: whole-block scratch (`pc090oj_block2c8_scratch`, 100 records/800 bytes) seeded from mirror records 140..238, valid actors call runtime 0x3D254, inactive actors write only word1/Y=0x0180, special `a4@(3)!=0` and active code-zero actors preserve the seeded window, then records 140..238 flush through `.Lpc090oj_family_apply_record` (change-detecting, candidate/dirty, Build 0193 fast path). Capacity estimate remains ~50 lizard records + 17 existing = ~67 < 80 SAT (fits); per-scanline clustering and visual correctness are still pending validation.

Build 0205 runtime writer-provenance evidence refines the current acceptance boundary: the exact arcade b5 activation writer for block `A5+0x02C8` entries 4..8 is `arcade_pc 0x00041320` (`move.b %d1,5(%a4)`), reached via `0x3A7B4 -> 0x41F0E -> 0x40B66 -> 0x40B80 -> ... -> 0x41320`; `address_map.json` maps this to `runtime_genesis_pc 0x00041520` through the equivalent path `0x3A9B4 -> 0x4210E -> 0x40D66 -> 0x40D80 -> ... -> 0x41520`. Original arcade debugger watchpoints prove nonzero b5 activations for entries 8,7,6,5,4 at arcade WRAM `0x10C4CD/0x10C48D/0x10C44D/0x10C40D/0x10C3CD`. Genesis Build 0205 proves the mapped writer/path is alive for positive-control entry 8 (`0xFF04CD = 0x02`) but never reaches that writer for entries 4..7 in the captured window. The one-lizard limit is therefore upstream actor activation/progression reachability for entries 4..7, not the Build 0205 whole-block staging helper and not a later overwrite of correctly activated entries.

Build 0206 traced and fixed that upstream reachability divergence at the collision-scan boundary. The scan's Genesis-WRAM collision base was already rebased at `runtime_genesis_pc 0x00053C64` to `0x00FF1E00`, and the backward lower-bound compare at `runtime_genesis_pc 0x000414E8` was already `0x00FF1E00`; however, the forward upper-bound compare at `arcade_pc 0x000412CC` / `runtime_genesis_pc 0x000414CC` still used raw arcade `0x0010FE00`. Build 0205 entries 4..7 exhausted `SCAN_FAIL_FWD` with `%a0` around `0x00FA7Cxx`, while entry 8 remained the positive-control hit. Build 0206 replaces `B1FC0010FE00` with `B1FC00FF3E00`, completing the mapped collision-buffer range `0x00FF1E00..0x00FF3E00`. Runtime validation proves entries 8,7,6,5,4 all hit `runtime_genesis_pc 0x00041520`; acceptance metrics reached max `valid_actors=4`, `actor_windows_nonzero=5`, `represented=36`, `active_count=53`, and `waiting=0`. A focused record-46 probe kept record 46 nonzero/represented (`0x0275 -> 0x0277`, SAT slot 40), so the lizard activation fix did not regress that secondary sprite path in the sampled run.

**Use as prior.** Build 0206 is the current candidate implementation for block 0x2C8 lizard activation + staging. Do NOT reuse the 8-byte record-46 scratch; do NOT engine-call code-zero/special actors; do NOT write the mirror directly; do NOT blanket-mark candidates; do NOT change the mirror cap; do NOT seed `a4@(5)`/b5 or force actors/records/SAT. The safe activation fix is the paired mapped collision-buffer bounds: base/lower `0x00FF1E00`, upper `0x00FF3E00`. Do NOT claim final visual/combat acceptance from the trace alone: lizard palette bank 0x36, feet/ground alignment, damage/contact behavior, black bar/VBlank pressure, record 132, bats, and other gameplay visual issues remain separate evidence tasks.

---

## KF-066 — Gameplay HUD-sprite suppression option + shared line-0 carrier for PC090OJ bank 0x36 (lizard palette); route-lookup d3-clobber hazard

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (Build 0210 runtime validation: HUD retired at gameplay entry, CRAM line 0 = converted bank 0x36, lizards green/full-bodied on SAT line 0, Rastan line 3 intact)
- **Applicability:** DURABLE architecture (build option + palette carrier); hazard note prevents re-introducing the 0209 defect
- **Rediscovery Hazard:** HIGH
- **Addresses:** RASTAN_GAMEPLAY_HUD_SPRITES (Makefile -> pc090oj_config.inc); HUD records 0..45; .Lpc090oj_sync_record_from_mirror gate; vdp_prepare_sprites scene-transition sweep; palette_route_table row (1, PC090OJ, 0x36 -> line 0, CARRIER); sprite-palette SOURCE buffer bank 0x36 = 0x00FF16C0..DF (bank-51/Build-0161 pattern); pc090oj_bank36_line0_cache/_valid; vdp_reassert_bank36_line0; arcade bank 0x36 = 0000 4318 00C0 0246 01C0 030E 2948 318A 6356 6B9A 10D2 2996 210A 380E 01CE 39CE (written once at stage load).
- **Source Documents:** docs/design/Andy_opus_gameplay_hud_suppression_lizard_palette_build0208.md
- **Related Findings:** KF-043/KF-046 (palette routes), KF-064/KF-065 (lizard ownership/staging), KF-063
- **Related Issues:** OPEN-017, OPEN-024
- **Last verified:** 2026-07-19 (Build 0210)

**Finding.** (1) Gameplay HUD sprites are PC090OJ records 0..45; suppressing their REPRESENTATION only (draw=0 in sync during scene 1, plus a scene-transition full candidate sweep to retire pre-gameplay representations) frees 6-10 SAT slots and CRAM line 0 without touching arcade HUD/score/life state; frontend scenes keep full HUD presentation. (2) Lizard effective sprite bank 0x36 (word0 nibble 6 | colbank 0x30 from sprite_ctrl 0x0060) is carried to Genesis CRAM line 0 via the shared architecture: route-table row + palette_route_lookup consulted in the palsel general path + hook-side cache (the bank flows through the sprite-palette SOURCE buffer at a5+0x1600+(bank-0x30)*0x20 = 0xFF16C0, NOT the palette-RAM path) + scene-1 carrier re-assert (compare-then-restore, Build-0175 pattern). Rastan (0x33->line 3), BG (48->2), FG (3->1) unchanged. Result: full green arcade-matching lizard men.

**Use as prior.** HAZARD: palette_route_lookup returns flags in d3 and clobbers d0/d3/a0 — in .Lpc090oj_place_record_in_slot the decoded sprite code lives in d3 and feeds the tile-DMA queue; failing to preserve d3 makes every routed sprite load tile code 0x0001 (invisible bodies, thin bars — Build 0209 rejected for exactly this). Sprite palette banks arrive via the WRAM source buffer (0xFF1600 window), not palette RAM — catch them there (bank-51 precedent). The consumed-number release guard refuses counter reuse: iterating on a numbered build consumes a number per iteration (0208/0209 rejected+preserved, 0210 candidate).

---

## KF-067 — Lizard 8px-low root: Genesis collision map ground band one 8px row lower than arcade (row 39 vs 38); block-0x2C8 render compensated -8; expansion engine clobbers d0-d7 (latch on stack)

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (full 8KB map diff at matched frames; rendered-pixel proof: arcade foot 129, 0210 foot 137, 0213 foot 129)
- **Applicability:** DURABLE — explains any map-grounded actor sitting 8 low; hazard note prevents re-introducing the 0211/0212 corruption
- **Rediscovery Hazard:** HIGH
- **Addresses:** collision map arcade WRAM 0x0010DE00..0x0010FE00 / Genesis WRAM 0x00FF1E00..0x00FF3E00 (64 rows x 0x80 bytes; ground words 0x3400/0x3A00 at arcade row 38 vs Genesis row 39); producer genesistan_stage_bg_collision_column (tilemap_hooks.s); actor anchor a4@(0x1A) (arcade 0x79 vs Genesis 0x81 with identical world-Y/camera inputs); compensation in pc090oj_stage_block2c8 (uniform -8 on engine-emitted Y, stack-latched count).
- **Source Documents:** docs/design/Andy_fable_lizard_vertical_alignment_mirror192.md
- **Related Findings:** KF-064/065 (lizard staging), KF-066 (palette), KF-063
- **Related Issues:** OPEN-017, OPEN-024
- **Last verified:** 2026-07-19 (Builds 0213/0214)

**Finding.** (1) The Genesis-produced collision map carries the Stage-1 ground band one 8px row LOWER than arcade (map row 39 vs 38; 8KB diff at matched frames; also a leftmost-column X-edge word missing). Enemies ground on this map -> actor anchors read +8 (0x81 vs 0x79) with identical inputs; the engine/staging/decode faithfully render them 8 into the visible (correctly drawn) ground. The player's contact was separately tuned to the visible ground, so only map-grounded actors show the offset. Build 0213 compensates at the block-0x2C8 composite-producer boundary: uniform -8 on the Y field of exactly the d2 engine-emitted records (high bits preserved; blank/preserved windows untouched; actor state untouched). Rendered proof: feet 137->129 = arcade-identical. The durable future fix is the map row base itself + re-tuning the player path (moves Rastan -> out of scope here). (2) HAZARD: the expansion engine 0x3D254 clobbers d0-d7 (counts d2 to 0, uses d3 for byte fetches) -- post-call loops MUST latch counts on the stack; d2- and d3-latches caused the rejected Builds 0211/0212 (wild dbra walked WRAM backward applying -8 to every (addr%8)==2 word = global state corruption). (3) Mirror 192 is structurally incompatible with the lizard span: records 192..238 (47/99) OOB-dropped every frame (lizrep 2 vs 24) -- 192 is non-viable for lizard-era builds without span rebasing.

**Use as prior.** Any other actor family grounding 8 low shares the KF-067 map root -- compensate at its producer boundary or fix the map+player jointly. Never trust engine-preserved registers; stack-latch. Do not ship 192 expecting full lizards.

---

## KF-068 — Arcade VBlank tail must not lower IPM before final RTE after Genesis VBlank service growth; Build 0216 fixes the hurry-up swarm reentrant-IRQ stack/control corruption

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (Build 0215 native traces show repeated IRQ6 reentry at runtime 0x0003A27E; Build 0216 runs through the former frame-6030 swarm window to frame 8000)
- **Applicability:** DURABLE VBlank ownership/timing hazard (rastan-direct)
- **Rediscovery Hazard:** HIGH
- **Addresses:** `arcade_pc 0x0003A07A` / `runtime_genesis_pc 0x0003A27A` (`address_map.json` arcade_copy segment) `andi #0xF0FF,SR; rte` -> Build 0216 byte-neutral `ori #0x0600,SR; rte`; `_vblank_service 0x000700C2` tail-jumps to arcade VBlank `0x0003A208`; arcade final RTE at `0x0003A27E`.
- **Source Documents:** docs/design/Cody_build0216_pc090oj_swarm_stack_fix.md; docs/design/Cody_build0216_hurryup_bat_cpu_lock.md; docs/design/Cody_build0216_arcade_bat_path_genesis_lock.md
- **Related Findings:** KF-011 (arcade VBlank owns frame lifecycle), KF-052/KF-053/KF-054 (VBlank budget/timing), KF-047 (PC090OJ retained representation), KF-064/KF-065/KF-067 (lizard-era PC090OJ load)
- **Related Issues:** OPEN-017, OPEN-024
- **Last verified:** 2026-07-19 (Build 0216)

**Finding.** Build 0215's natural hurry-up bat swarm did not expose a local PC090OJ push/pop leak. Static stack audit of `_vblank_service`, `vdp_prepare_sprites`, candidate processing, decode/sync/activate/deactivate/link management, and SAT/tile-DMA helpers found balanced stack paths. The native MAME traces instead show the combined Genesis `_vblank_service` -> arcade VBlank chain becoming long enough that IRQ6 is pending when the arcade VBlank tail reaches `runtime_genesis_pc 0x0003A27A`. The original arcade instruction `andi #0xF0FF,SR` lowers IPM immediately before `rte`; on Genesis this creates a one-instruction reentry window where IRQ6 interrupts at `0x0003A27E`, stacking another frame and entering `_vblank_service` again. Repetition of this pattern explains the falling SP, repeated `0x3A27E` stack material, later impossible PCs, and eventual illegal-instruction/crash-render path. Build 0216 replaces only that 4-byte mask instruction with `ori #0x0600,SR`, keeping IPM >= 6 until the following `rte` restores the original stacked SR. Runtime validation with natural bat-family records (`0x0268/0x0269/0x026A`) reaches frame 8000 with no sampled exception/impossible PC and no `STABLE_SUSPECT_PC` event; the old failure boundary was around frame 6030.

**Use as prior.** Do not debug future overrun-era VBlank stack corruption as a PC090OJ helper push/pop leak without first checking the arcade tail IPM window and reentrant IRQ evidence. The accepted ownership remains `_vblank_service` servicing Genesis hardware and then tail-jumping into arcade VBlank; do not add a second renderer, watchdog recovery, bat suppression, or broad VBlank rewrite. If future VBlank service growth causes timing problems, preserve the final `rte` ownership and avoid lowering IPM before it.

---

## KF-068 — Complete arcade video-hardware surface measured (Ghidra): ~30 leaf translators, zero sprite-RAM readback, two tilemap readbacks; native leaf-boundary re-emission design

- **Status:** ACTIVE (design basis; implementation pending approval)
- **Confidence:** CONFIRMED (Ghidra hw_refs.tsv full catalog + register-indirect completion via linear disasm and runtime lineage KF-044/047/060/065/067)
- **Applicability:** DURABLE — the architectural foundation for the native Genesis video redesign
- **Rediscovery Hazard:** HIGH
- **Addresses:** PC090OJ writers: FUN_0000052A/0x3AD72/0x3B8B0/0x3B902/0x52AA2 (frontend) + 0x41DAE/0x41F5E/0x45DFA (gameplay) + shared composer 0x3D054->0x3C902 (indirect, (A1)+) + ctrl 0x3ADD8/0x3AE28/0x3EEFA/0x3EF5C. PC080SN: frontend/test writers (0x2CA/0x3A4/0x502/0x52A/0x5CC/0x100/0x3AE64/0x3C950/0x3ACAE), gameplay column producer 0x559B2 (indirect, + collision side-channel), scroll committer 0x55AB4 (the game's ONLY gameplay scroll writer, A5+0x10AE/0x10B0/0x10EC/0x10EE), readbacks ONLY at 0x3A552/0x3AC04 (title glyph probes on C-window bytes). Palette: 8 functions (0x264/0x52A/0x3B9F8/0x45D7C/0x45DC4/0x47004/0x59AD4 + source-buffer path A5+0x1600).
- **Source Documents:** docs/design/Andy_fable_native_genesis_video_architecture_redesign.md (hashes of all Ghidra exports and JSON maps inside)
- **Related Findings:** KF-060..067 (the per-defect lineage this design supersedes architecturally), KF-066 (route table survives), KF-067 (map fix relocated to the unified producer)
- **Related Issues:** OPEN-017, OPEN-024
- **Last verified:** 2026-07-20 (hw_refs.tsv 99acceb1..., address_map.json 2fb9a49a...)

**Finding.** Ghidra's complete hardware-reference catalog proves the arcade program touches PC090OJ from 27 absolute sites (9 functions) + one shared indirect composer, PC080SN from 59 sites + one indirect column producer, palette from 16 sites -- and NEVER reads sprite RAM back; the only video-memory readbacks in the whole game are two title-screen glyph probes (0x3A552/0x3AC04). Gameplay code expresses graphics intent purely through A5-relative state and these leaf calls. Therefore the chip-shaped mirrors (2KB PC090OJ mirror + 2KB shadow + 24.5KB plane staging = 32.4KB = 49% of WRAM, plus 3 full-buffer scans and an 8-stage per-sprite transformation chain per frame) are architecturally unnecessary: native emitters at the same leaf boundaries can write final-format Genesis structures (double-buffered link-ordered shadow SAT 2x640B, dirty-column plane ring, CRAM shadow) directly. Flicker roots identified: ascending-record-index eviction + 8-sprites-per-lizard scanline pressure + slot-keyed residency churn -- all removed by priority-ordered emission, composite merging (16x16 cells -> 16x32/32x32 Genesis sprites; lizard 8->2), and code-keyed per-scene residency manifests generated from the SAME ROM layout tables the arcade composer uses (covering unseen bosses/stages by construction). Rainbow Islands Genesis (a reimplementation) independently validates the renderer shape: final-format WRAM shadows + short display-on VBlank commit (shadow SAT 0xFFFFF800, ISR 0x380). Projected: ~23-28KB WRAM returned, VBlank ~1.3KB DMA + <1ms (display-off bracket deleted -> rolling black bar structurally eliminated), mirror-size question dissolved, audio headroom funded.

**Use as prior.** Implementation must replace at these exact boundaries (resolve Genesis PCs via the then-current address_map.json -- never fixed offsets), delete what each stage replaces (no dual renderers), preserve the collision side-channel (gameplay state, KF-067 fix point) and the two glyph probes (serve from the readable ring). Migration: N1 sprites (the architectural proof), N2 planes (+KF-067 joint fix), N3 merging+manifests, N4 palette/cleanup.

---

## KF-069 — N1 native sprite pipeline shipped (Build 0221): mirror/representation engine deleted; object table = arcade state; display-latch colbank rule; decode d5-clobber

- **Status:** SUPERSEDED (gameplay ownership superseded by KF-074 from Build 0250; frontend compatibility facts retained)
- **Confidence:** CONFIRMED (Build 0221 runtime validation; static deletion gate)
- **Applicability:** ERA_SPECIFIC (Builds 0221–0249 gameplay) / DURABLE (frontend compatibility object-store facts retained through Build 0254)
- **Rediscovery Hazard:** HIGH
- **Source Documents:** docs/design/Andy_fable_n1_native_pc090oj_sprite_pipeline.md
- **Related:** KF-068 (design), KF-067 (-8 preserved), KF-066 (palsel preserved), KF-049/051/063 (superseded machinery)
- **Last verified:** 2026-08-03 (Build 0250 architectural supersession)

**Finding.** N1 replaced the PC090OJ mirror/representation pipeline with: fixed 256-row object table (arcade's own persistent slot-addressed store -- incremental producers 0x3B802/0x54810/0x5607C/0x56114/0x56440/0x5A098 update rows in place, so the table is program state, not a mirror), one ascending per-frame emit pass (mainline at hook_41dae tail in gameplay; VBlank fallback in frontend) into a double-buffered final-format shadow SAT (link order = ascending record = PC090OJ paint priority; first-80-wins), code-keyed 64x2-way residency over 128 VRAM cells (tiles 1024-1535), bounded 8-entry upload queue, implicit retirement (validated: killed lizards vanish cleanly). Deleted: mirror shadow, candidates/waiting/used, represent/evict engine, record->slot, descriptor table, block2c8 scratch/seed/flush, shadow compare, sweeps, slot-keyed residency, mirror-size config. HAZARDS for posterity: (1) .Lpc090oj_decode_record CLOBBERS d5 (Build 0219 rejected: SAT overrun); (2) sprite_ctrl colbank is DISPLAY-LATCH state -- the arcade sets it AFTER its producers, so palette bits must be resolved at COMMIT (per-entry nibble array + VBlank fix-up; Build 0220 rejected for reading it at producer time). Residual: ~1.2 residency misses/frame at 4-lizard load (pop-in; N3 per-scene manifests), per-scanline 20-sprite limit (N3 merging).

**Use as prior.** Do not reintroduce record-identity state downstream of the object table. Any commit-time attribute that arcade hardware latches at display (ctrl flip, colbank) must be applied in the VBlank fix-up, not at emit. The engine 0x3D254 still writes table rows (native composer = N3).

**Supersession notes.** Build 0250 replaced the Build 0221 object-table scan as the gameplay renderer with native semantic priority lanes and a final SAT merge (KF-074). The Build 0221 object table and legacy emit pass remain current only for frontend/non-gameplay compatibility and unconverted writer families; this supersession does not authorize deleting `pc090oj_object_ram` or the frontend fallback.

---

## KF-070 — N1 residency stabilized (Build 0223): reference-protected 4-way cache + emit-on-miss; 0221 dual fault; movem-CCR lesson

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (drops 1.2/frame -> 0/frame measured; visual: five complete lizards + Rastan stable)
- **Applicability:** DURABLE sprite-residency architecture from Build 0223 onward
- **Rediscovery Hazard:** HIGH
- **Source Documents:** docs/design/Andy_fable_n1_sprite_residency_stabilization.md
- **Related:** KF-069 (N1 pipeline), KF-068 (design)
- **Last verified:** 2026-07-20 (Build 0223)

**Finding.** Build 0221's disappearing tiles had two roots: miss=>skip-emission (any new animation code vanished for a frame) and unprotected victim choice (uploads could steal a cell a displayed sprite referenced -> wrong art). Fixed by: 32x4-way code-keyed cache over the same 128 cells; per-frame 128-bit referenced-cell bitmap (victims must be unreferenced -> wrong art structurally impossible); EMIT-ON-MISS with optimistic tags (upload lands in VBlank before the SAT DMA -> misses invisible; deterministic warm-up at scene entry); bounded 12-entry queue; skip only on set-saturation/queue-full (measured 2 lifetime). Arcade inventory: 388 distinct codes over 60s (gameplay 372) vs ~50 per-frame concurrency -> pinning cannot work, protected replacement does. Build 0222 REJECTED: `move.w (%sp)+,%dN` after btst destroyed the CCR -> everything dropped; restore across flag-carrying returns with MOVEM (never touches CCR).

**Use as prior.** Never restore registers with move before a flags-consuming return. Residency identity = sprite code only. Any future cell-shape change (N3 merging) must preserve: reference protection, emit-on-miss ordering (patterns before SAT DMA), bounded queue.

---

## KF-071 — N2 native plane pipeline (Build 0226): ring rows + incremental projection + bounded display-on DMA; display-off bracket deleted; black-bar root proven

- **Status:** ACTIVE (candidate; one residual seam defect queued)
- **Confidence:** CONFIRMED (A/B: 0223 fall-frame mostly black vs 0224+ complete scene; title/READY clean in captures)
- **Applicability:** DURABLE plane architecture from Build 0226 onward
- **Rediscovery Hazard:** HIGH
- **Source Documents:** docs/design/Andy_fable_n2_native_pc080sn_plane_pipeline.md
- **Related:** KF-068 (design), KF-069/070 (N1), KF-067 (collision compensation retained), KF-041/038
- **Last verified:** 2026-07-20 (Build 0226)

**Finding.** The black bars' root: every vertical 8px crossing forced a full 2x4KB tall->staged reprojection + 8,192 PIO word writes inside a DISPLAY_OFF bracket; overruns disabled visible scanlines (title bar, rolling bar, near-black frames). N2 replaces it: the 64x32 plane is a vertical RING of the 64-row tall shadow (plane_row = tall_row & 31; VSRAM full value -- the &7 residual model deleted); vertical scroll streams only entering rows (128B DMA); producers mark dirty COLUMNS (bitset at the tall cell-write sites) which are ring-projected, gathered (64B bounce), and DMA'd; budgets 16 rows + 24 cols per plane/frame; scene entry streams a forced full projection via row_dirty. THE DISPLAY NEVER TURNS OFF. Tall buffers retained as the readable PC080SN C-window shadow (arcade intent, category-2 state); staged pair retained as the ring DMA source (glyph probes unchanged). HAZARD (0224's rejection): the FG narrow-strip descriptors and the direct FG/BG staged writers already address rows as arcade_row & 31 == RING rows -- do NOT add a viewport/base remap to them. Legacy mainline force-commit callers are stubs (dirty bits serve next VBlank). RESIDUAL queued: one fixed-plane-row garbage seam during gameplay scroll (a remaining producer addressing mismatch) + possible brief right-edge column staleness; both absent in frontend.

**Use as prior.** All plane row addressing is ring (tall&31) everywhere; VSRAM carries full scroll; never reintroduce display-off for plane commits; extend budgets rather than brackets. Next: root-cause the seam row, then delete the staged pair by DMA-ing directly from tall (ring-ordered), then KF-067 joint collision/player retune at this unified boundary.

---

## KF-072 — N2 plane correctness (Build 0227): the display-off bracket was the sole black-bar cause; the 0226 ring coordinate rewrite was the sole cause of the cyan band + half-screen FG displacement

- **Status:** ACTIVE (candidate)
- **Confidence:** CONFIRMED (matched Genesis 0226 vs 0227 capture + instrumentation)
- **Applicability:** DURABLE plane architecture from Build 0227 onward
- **Rediscovery Hazard:** HIGH
- **Source Documents:** docs/design/Andy_fable_n2_plane_correctness_followup.md; docs/design/Cody_build0252_runtime_legacy_hotpath_retirement.md; docs/design/Cody_build0253_dead_pc080sn_projector_retirement.md
- **Supersedes the ring guidance in:** KF-071 (0226 ring is REVERTED)
- **Related:** KF-067 (collision unchanged), KF-068/069/070 (N1 intact), KF-038/041
- **Last verified:** 2026-08-04 (Build 0253 user-accepted projector retirement, retained by Build 0254)

**Finding.** The proven-correct gameplay plane coordinate model is 0223's: producers write `staged_bg_buffer` at arcade-row&31 (BG, `genesistan_hook_tilemap_plane_a`) and FG routes through `staged_*_tall_buffer` with `vdp_project_*_tall_if_dirty` copying the visible 32-row window [base,base+32) into `staged_*_buffer[0..31]`; VSRAM carries only the `&7` sub-tile residual (scene-1), so screen row 0 = tall[base]. Measured gameplay: scYfg=scYbg=0x149 CONSTANT, base=23 CONSTANT, both tall buffers 64-row populated. The 0226 ring rewrite (VSRAM=full (−scY+BIAS); staged[(base+i)&31]=tall[base+i]) was NEVER matched by the producers (still arcade-row&31 / viewport rows), so: the cyan band = the ring wrap seam at plane row 31→0 (screen row 9 for base=23), a PLACEMENT artifact (not wrong tiles, not DMA corruption — identical bytes render correctly under the 0223 model); the half-screen FG displacement = a 32-row-domain coordinate-space error (full VSRAM vs window-placed content). The ONLY correct N2 change over 0223 is: delete the per-frame DISPLAY_OFF/ON bracket in `_vblank_service` (display stays enabled — this alone removes both the title and rolling black bars) and commit the two heavy full-row committers via bounded 68k→VRAM DMA (`.Lplane_dma_row`, autoinc 2) instead of PIO. HAZARD: do NOT reintroduce a ring / full-VSRAM / col-dirty layer without ALSO converting every producer (BG direct writer, FG tall producer, frontend narrow-strip writer) to the same coordinate space — piecemeal is what broke 0226. Peak plane+sprite DMA measured 4,736 B/frame (full reproject on jump + 640 B SAT), inside the ~7,600 B/frame VBlank budget; steady-state ~640 B (SAT only) or zero.

**Build 0252–0253 projector-retirement extension.** Build 0252 changed gameplay VBlank control flow so scene `1` skips calls to both legacy tall projector labels while still executing `vdp_commit_bg_strips_if_dirty` and `vdp_commit_fg_narrow_strips`. Build 0253 proved the old BG/FG projector bodies were unreachable in both gameplay (call-site skip) and non-gameplay (exported functions returned before the old bodies), removed only those bodies, and retained exported no-op stubs. The tall buffers, dirty flags, and project-base globals remain allocated because source/boot xrefs still exist. This removal changed canonical coverage from `0x184C9C` to `0x184BA0` (`-0xFC`) while opcode replacement count remained `218`. Build 0253 passed user visual verification and Build 0254 retained the same plane behavior.

**Use as prior.** Plane commit path = display-on + bounded row DMA over the UNCHANGED 0223 coordinates. Never turn the display off for a plane commit. Removing the display-off bracket — not touching coordinates — is what eliminates the bars. Do not restore the retired projector bodies, remove the active BG/FG strip commits, or delete tall-buffer/dirty/project-base storage without a fresh xref and producer/consumer proof. Frontend PC080SN compatibility/text/C-window staging is not converted by the 0252–0253 cleanup.

---

## KF-073 — Stage 1 progression stall blocks the cave; collision producer confirmed KF-067 (row +1) + sparse ground-surface markers (matched arcade vs Genesis)

- **Status:** ACTIVE (investigation; no fix)
- **Confidence:** CONFIRMED (matched arcade 0x10DE00 vs Genesis 0xFF1E00 collision dumps; matched runtime progression)
- **Applicability:** Stage 1 cave/rope/collision; Build 0227 baseline
- **Rediscovery Hazard:** HIGH
- **Source Documents:** docs/design/Andy_fable_build0228_stage1_cave_map_collision_authority.md
- **Related / refines:** KF-067 (collision row-base); KF-041 (cave source model); KF-072 (N2 planes)
- **Last verified:** 2026-07-20 (Build 0227)

**Finding.** Genesis Build 0227 Rastan cannot progress past the FIRST outdoor pit in Stage 1: hold-right stalls with scroll oscillating (never advances), player mode word (arcade 0x10D0E8 / Genesis 0xFF10E8) hits MODE 7 at the pit and the camera snaps backward; occasional mode-8 death->respawn. The cave (source >=0xFB1C / attr=0x0003 / tileset 3) is therefore NEVER reached, so all cave/rope/tileset/cover symptoms are DOWNSTREAM of this stall. Arcade Rastan with identical input walks past to the cave/rope (rope = green vertical vine; cave = pit drop). Matched flat-ground collision dumps prove the `genesistan_stage_bg_collision_column` producer diverges: (1) ground-surface markers 0x3400/0x3A00 land at collision-map ROW 39 in Genesis vs ROW 38 in arcade = the KF-067 8px-low shift, confirmed at the PRODUCER not just at rendering; (2) the markers are SPARSE (2-of-every-4 columns) in Genesis vs CONTIGUOUS in arcade, plus spurious 0x0020 in the rows above; the SOLID floor (rows 40+) matches in both. NOT YET PROVEN that these collision divergences cause the mode-7 pit stall (solid floor is intact and Rastan stands on flat ground normally), so patching is speculative and was NOT done. KF-067 still forbids blindly moving the row (compensated at the lizard boundary; needs joint player/enemy/terrain retune with matched proof). Genesis has NO death/collision/rope/cave-cover hooks — that logic is native arcade code (0x05385A collision, mode 6 skips floor collision = rope candidate, 0x053E0C death); it must be understood from the arcade disassembly + matched WRAM, not Genesis hooks.

**Use as prior.** Fix the Stage-1 progression stall FIRST (the mode-7 pit) — everything cave/rope is blocked behind it. Get matched interactive runtime (Tighe plays) before patching the collision producer or progression feed. The unverified arcade leads: descriptor table 0x03951C (12-byte stride), progression counter still unidentified (0x10D0FC/0x10D386 read constant, are NOT it), mode map {1/2/3 walk, 4 jump, 6 rope-candidate, 7 pit-stall, 8 death}.

---

## KF-074 — Gameplay PC090OJ ownership is native semantic lanes plus final SAT merge; frontend remains compatibility-owned

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (Build 0249 Ghidra producer contract; Build 0250 implementation; Build 0251 lifecycle trace; Build 0252–0254 static continuity; Build 0254 user visual verification)
- **Applicability:** DURABLE from Build 0251 for gameplay scene `1` / ERA_SPECIFIC as of Build 0254 for non-gameplay frontend compatibility
- **Rediscovery Hazard:** HIGH
- **Addresses:** gameplay hooks `genesistan_pc090oj_hook_target_41dae`, `_41f5e`, `_45dfa`; native reset `native_sprite_frame_begin`; producer `native_sprite_emit`; queues `HUD`, `FRONT_EFFECT`, `PLAYER_FRONT`, `MIDDLE`, `PLAYER_BODY`, `BACK_ENEMY`; finalizer `pc090oj_native_emit_pass`; frontend fallback `pc090oj_legacy_emit_pass`; transitional store `pc090oj_object_ram = Genesis-WRAM 0x00FFAF9A` (Build 0254)
- **Source Documents:** docs/design/Andy_build0249_shared_native_sprite_emitter_contract.md; AGENTS_LOG.md (`[Cody - Implementation, Build 0250 Native All-Gameplay Sprite Emitter]`); docs/design/Cody_build0251_rastan_player_body_visibility_fix.md; docs/design/Cody_build0252_runtime_legacy_hotpath_retirement.md; docs/design/Cody_build0254_attract_mode_legacy_reachability_audit.md
- **Related Issues:** OPEN-024; OPEN-017 (context)
- **Last verified:** 2026-08-04 (accepted Build 0254)

**Finding.** Build 0249 established the gameplay semantic cut at arcade actor/object state, traversal, mapping/piece expansion, lifecycle, coordinates, visibility, and priority. Build 0250 routes converted gameplay producer paths through `native_sprite_emit` into six semantic priority lanes; `pc090oj_native_emit_pass` concatenates those lanes front-to-back into final Genesis SAT output. In gameplay scene `1`, converted paths do not use the PC090OJ object-table scanner/decoder as the final renderer. Non-gameplay frontend/title/throne/story/high-score/insert-coin paths remain separate: their hooks still write the transitional `pc090oj_object_ram`, and the common emit entry falls back to `pc090oj_legacy_emit_pass`. Build 0254 user verification confirmed frontend screens and normal gameplay Rastan/lizard/bat/axe output remained visible.

**Build 0251 lifecycle ordering.** Build 0250 staged nonzero `PLAYER_BODY` entries in the `0x41F5E` path and then cleared `native_player_body_count` when the later `0x41DAE` dispatcher called `native_sprite_frame_begin`; the finalizer consequently saw zero player-body entries, so Rastan was absent from SAT despite his palette being present. Build 0251 moved the one gameplay frame reset to the start of `genesistan_pc090oj_hook_target_41f5e`, immediately before player staging, and removed resets from `0x41DAE`/`0x45DFA`. Post-fix trace observed `FRAME_BEGIN -> PLAYER_BODY count 0x000C -> dispatcher -> finalizer -> body-lane scan 0x000C -> emitted count 0x000E`; all 276 sampled nonzero player-body productions reached the finalizer scan.

**Use as prior.** Treat gameplay and frontend ownership separately. Do not restore a gameplay object-table scan, add a second finalizer, or move `native_sprite_frame_begin`, `PLAYER_BODY` staging, or lane finalization without proving the complete producer order and queue lifetime. Do not delete `pc090oj_object_ram` or `pc090oj_legacy_emit_pass` while frontend/unconverted producers still depend on them. PC090OJ-named residency, tile-DMA, final SAT staging, and VBlank commit support are Genesis output infrastructure; the names alone do not prove active chip emulation.

**Supersession notes.** This entry supersedes KF-069 for gameplay ownership from Build 0250 onward. KF-069 remains the accurate Build 0221–0249 renderer history and retains current relevance for the frontend compatibility object store.

---

## KF-075 — FUN_0005a502 raw PC090OJ writer is one paired D00298/D002B0 family; Build 0254 redirects both destinations

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (Ghidra arcade-reference disassembly/decompilation; generated address map and ROM disassembly; canonical gate; user BlastEm verification)
- **Applicability:** DURABLE raw-writer-family provenance / BUILD_SPECIFIC accepted fix in Build 0254
- **Rediscovery Hazard:** HIGH
- **Addresses:** `arcade_pc 0x0005A502..0x0005A5AA` (`FUN_0005a502`); `arcade_pc 0x0005A51E` / `runtime_genesis_pc 0x0005A71E` (`#HW_ADDRESS 0x00D00298`); first store `arcade_pc 0x0005A524` / `runtime_genesis_pc 0x0005A724`; paired reload `arcade_pc 0x0005A554` / `runtime_genesis_pc 0x0005A754` (`#HW_ADDRESS 0x00D002B0`); direct caller `arcade_pc 0x0005104E` / `runtime_genesis_pc 0x0005124E`; Build 0254 destinations `Genesis-WRAM 0x00FFB232` and `0x00FFB24A`
- **Source Documents:** docs/design/Cody_build0254_attract_mode_legacy_reachability_audit.md; docs/design/Cody_build0254_d00298_raw_pc090oj_writer_fix.md; specs/rastan_direct_remap.json (`arcade_pc 0x05A51E`, `0x05A554`); build/rastan-direct/address_map.json
- **Related Findings:** KF-032, KF-074
- **Related Issues:** OPEN-024; OPEN-001, OPEN-015, OPEN-017 (context)
- **Last verified:** 2026-08-04 (Build 0254 user BlastEm acceptance)

**Finding.** Ghidra resolves `FUN_0005a502` as one complete-record constructor for eight contiguous 8-byte PC090OJ records 83–90. It selects Y `0x0070` or hidden marker `0x0180` from `arcade_WRAM 0x0010C200` bit 5 and writes codes `0x0037`, `0x0038`, `0x003F..0x0044` with fixed X positions. The same function loads two raw PC090OJ destinations: `HW_ADDRESS 0x00D00298` before record 83 and `HW_ADDRESS 0x00D002B0` before record 86; no third raw `0x00D0xxxx` literal exists in the function. Build 0254 redirects both byte-neutral `movea.l` immediates to the existing transitional `pc090oj_object_ram + 0x298/+0x2B0`, producing `Genesis-WRAM 0x00FFB232/0x00FFB24A`, while preserving all record words, `(a0)+` stores, branches, call/return flow, and update order. The user verified in BlastEm that attract gameplay now starts and the previous D00298/D002B0 fatal no longer occurs; frontend screens and normal gameplay visuals remained intact.

**Use as prior.** Never patch only D00298: D002B0 is the same contiguous writer family's record-86 reload and must move with it. This is a compatibility destination repair for an unconverted raw writer, not final native SAT ownership and not permission to expand the compatibility table. MAME's bounded non-reproduction does not invalidate the strict-target BlastEm evidence.

**Separate attract-demo observation.** After the crash fix, the user observed no scripted/demo character input. No evidence from Build 0254 links that behavior to the paired destination remap, and normal controller input is a different path. Treat missing attract-demo scripting as preexisting/separate until a dedicated provenance audit proves its owner; do not patch or attribute it to Build 0254 without that audit.

## KF-076 — Frontend HUD PC090OJ records (4..45) are built by arcade 0x3B8B0 + 0x3B902 from fixed ROM templates via generic 0x3B930; retired at the arcade-code boundary in Build 0273

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (arcade disasm caller census + ROM template decode; runtime SAT byte-diff + object-record capture on Builds 0272/0273)
- **Applicability:** DURABLE frontend-HUD producer provenance
- **Rediscovery Hazard:** MEDIUM
- **Addresses:** `pc090oj_object_ram = 0x00FF6F92` (record*8: word0/Y/code/X). Main HUD builder **arcade 0x3B8B0** (sole caller **0x3B06A**): copies fixed ROM templates `0x3B950`(recs 4..27)/`0x3B9B0`(28..36)/`0x3B9D4`(37..45) via `bsr 0x3B930` + inert `0x3B802`. Credit builder **arcade 0x3B902** (recs 17..21 from table `0x3B984`): 8 callers `0x3A20E/0x3A264/0x3A640/0x3A6C4/0x3A820/0x3A8E0` + `0x3B8E8`(in 0x3B8B0) + `0x3B8F0`(in 0x3B8EE). Generic copier **0x3B930** (`genesistan_pc090oj_hook_target_3b930` runtime `0x072898`) — only callers are 0x3B8B0 and 0x3B902. Native owner `native_frontend_hud_emit` (`runtime 0x000732F4`); labels `.Lnq_title_labels`. relocation_delta = 0x200.
- **Source Documents:** docs/design/Andy_build0273_arcade_hud_pc090oj_tail_retirement.md
- **Related Findings:** KF-026
- **Related Issues:** OPEN-024
- **Last verified:** 2026-08-08 (Build 0273 SAT byte-diff + retirement capture)

**Finding.** The frontend HUD PC090OJ records (labels 4..16/18..20/34..36/43..45 and score/credit digit positions 17,21,22..45) are constructed by arcade **0x3B8B0** (and credit records 17..21 by **0x3B902**), copying **fixed ROM template tables** into object RAM via the generic **0x3B930** copier. The record VALUES are state-invariant (fixed ROM data). NOTE: an earlier Build-0272-era trace mis-attributed this to "~0x5007C" from a heuristic stack scan — that was a spurious stack word, NOT the producer; the authoritative producers are 0x3B8B0/0x3B902 (proven by arcade `bsr` caller census). `.Lnq_title_labels` holds exactly the object-RAM label records, and `.Lnq_emit_entry` applies the identical transform as the scan decoder `.Lpc090oj_decode_record`, so native output reproduces the former scan rendering byte-for-byte.

**Use as prior.** Retire this HUD family at the **arcade-code boundary**: opcode_replace `0x3B8B0`→`rts` and the `0x3B902` hook→`rts` (all consumers native). **Do NOT touch generic 0x3B930** (kept, becomes uncalled). This supersedes the Build-0272 write-then-clear workaround (deleted in 0273). 0x5A098's status row (recs 30..43, codes 0x3E8+) is a SEPARATE deep-gameplay family that still renders via the scan and must not be disturbed.

---

## KF-077 — Build 0282+ gameplay grounding and PC090OJ output are native; residual chip-shaped debt is frontend/shared producer debt

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (Build 0282 collision last-writer proof; Build 0283
  status conversion; current player-auxiliary static provenance and corrected
  unnumbered address-map validation)
- **Applicability:** DURABLE from Build 0282 for collision grounding and from
  Build 0251/0283 for gameplay native sprite ownership
- **Rediscovery Hazard:** HIGH
- **Addresses:** collision source `arcade_pc 0x0559CE`; status producer
  `arcade_pc 0x05A098`; auxiliary owner/constructor `arcade_pc
  0x0547C0/0x054810`; duplicate raw constructor `arcade_pc 0x052AA2`;
  auxiliary source `arcade_rom/data 0x05DA5E`
- **Source Documents:**
  `docs/design/Cody_collision_map_grounding_implementation.md`;
  `docs/design/Cody_status_sprite_5a098_native_conversion.md`;
  `docs/design/Cody_player_auxiliary_native_conversion.md`
- **Related Issues:** OPEN-006, OPEN-017, OPEN-024
- **Last verified:** 2026-08-16 (Build 0283 accepted baseline; Build 0284
  preserved/rejected; corrected auxiliary source validated unnumbered)

**Finding.** The Build 0282 grounding defect was a source-operand error: GNU
`20(base,index)` encoded decimal `0x14`, while the original arcade producer
uses displacement `0x20`. Correcting all live source readers restores the
ground marker to row 38, Lizardman logical Y 121 / visible bottom 129, and
standing/crouching sword overlap. The former BACK_ENEMY `-8` render-only
compensation is not part of current ownership.

Gameplay sprite output is direct-native semantic-lane output. The scene-1
finalizer reads native queues, not `pc090oj_object_ram`; measured gameplay
frontend-scanner executions and generic-decoder executions are both zero.
Build 0283 directly owns the `0x05A098` status family. The player auxiliary
family uses the retained damage/reaction state (`0x0547C0`) and source table
(`0x05DA5E`); `0x052AA2` is a duplicate raw PC090OJ publication of that same
state, not an additional semantic object.

**Use as prior.** Do not restore a gameplay scanner/decoder or a render-only Y
compensation. Build 0284 is not proof of this auxiliary conversion: it is
consumed and rejected because its `0x054810` table operand disagreed with the
JSON map. Corrected source has exact unnumbered mapping/gate proof but still
needs an authorized numbered candidate. The accepted Build 0283 therefore has
six bounded units including this auxiliary family; after its corrected release,
five remain: `0x05A502`, transient copy/clear, transient decay, setup/priority
plus maintenance, and final frontend compatibility infrastructure. Their
compatibility storage must remain until their own semantic consumers are
proven and replaced.

## Mode-2 1UP-only HUD release (Build 0285) — config, not a renderer defect
The apparent "missing 1UP score" in Builds 0283/0284 was configuration: those were built with
`RASTAN_GAMEPLAY_HUD_SPRITES=0` (score suppressed). Build 0285 is the corrected player-aux conversion released
with `RASTAN_GAMEPLAY_HUD_SPRITES=2` (P1/1UP-score-only gameplay HUD). Mode 2 does NOT restore the full arcade
gameplay HUD; the direct-native status/energy producer 0x05A098 (Build 0283) remains in the architecture but
Mode 2 intentionally does not display the status row. Build 0284 remains rejected because its damage/reaction
auxiliary table operand was arithmetic-derived (0x05DA5E+0x200=0x05DC5E, unrelated data); the corrected source
resolves it shift-aware via `operand_arcade_target: 0x05DA5E` → runtime 0x05DB52. The Mode-2 coverage invariant
is 0x184A88 (Mode-0 baseline was 0x184834). See docs/design/Andy_corrected_aux_mode2_1up_release.md.

## Frontend items + GAME OVER native conversion (Build 0286)
Two frontend PC090OJ producer families were converted to the frontend-direct emission model
(`.Lnq_emit_entry`) and their object-RAM output retired:
- **Treasure/item family** (arcade 0x56114 copy / 0x5607C decay / 0x56440 clear). Small Genesis-only state
  (`transient_items_active`, `transient_items_source_ptr`, `transient_items_scroll`) replaces the old object-RAM
  tuples. **0x5607C DEPENDED on that representation** (it scrolled the item Y and blanked at Y≤16), so it was
  converted in the same build: the uniform per-record Y decrement became a single scroll offset applied by
  `.Lnq_transient_items_emit` (`Y' = Y − scroll`, drop at `Y' ≤ 16`); the arcade `a5@0x10AE`/`a5@0x10B0` clears are
  preserved. The pre-existing legacy was inconsistent (copy → object_ram slots; decay → `staged_sprite_descriptor_table`),
  which this removes.
- **GAME OVER** (arcade 0x5A502, records 83–90). Producer retired byte-neutrally (`0x4280 clr.l d0` → `0x4E75 rts`);
  `.Lnq_gameover_emit` reads the arcade's own live conditions each frame — gate `a5@0x34==0` and visibility
  `a5@0x200` bit5 — which **corrects the broken absolute `0x10C200` cart-ROM read** locally (arcade a5=0x10C000, so
  0x10C200 = a5+0x200 = Genesis 0xFF0200). `wram_immediate_relocation` stays disabled. The dead-tail 0x5A51E/0x5A554
  destination redirects are retained so no raw `0x00D002xx` literal remains live (verified: 0 occurrences).
Canonical: `opcode_replace_count 227→228`, coverage `0x184A88→0x184A98`. GATE_PASS. Interactive acceptance deferred
to Tighe. See docs/design/Andy_frontend_items_gameover_native_conversion.md.

## 0x05A502 ownership correction + setup/priority retirement (Build 0287)
**Build0286 correction:** arcade 0x05A502 is the **no-human attract/demo GAME OVER row**, NOT the human terminal
GAME OVER (that is a separate 0x03A420 (2,4,5/6) path). Build0286 placed the row on the HIGH SCORE TABLE because its
gate (`a5+0x34==0` + `a5+0x200` bit5) is not screen-unique — the high-score screen also satisfies it. **Fix:** the
native `.Lnq_gameover_emit` is moved out of the broad `.Lnq_frontend_object_scan` into the GAMEPLAY finalizer
`.Lnq_gameplay`, gated on the exact original 0x051046 tuple: `a5+0x00==2 & a5+0x02==3 & a5+0x04∈{0,1} & a5+0x34==0 &
(a5+0x200 & 0x20)==0`. 0x5A502 stays retired (no object-RAM restore). The Build0286 transient-item conversion
(0x56114/0x5607C/0x56440) is independent and preserved.
**Setup/priority PC090OJ family retired:** 0x054052 (records 72-75, code=0 blank) and 0x03AD84 (76-79, code=0 blank,
priority order already owned by native lanes) — zero visible output; 0x03B926 (clear 5-13) and 0x059F5E (clear 9-16)
— dead clears (no live producer populates those records). All four hooks retired to register-preserving no-ops.
Verified: the only source emit_slot/clear_slot callers were these four hooks, so after retirement emit_slot,
clear_slot, the generic copier 0x3B930 and the mirror adapter are caller-dead (final-infra candidates, retained
because spec opcode_replace still references their symbols). 0x03AD44 D-range branch RETAINED (shared object-RAM
reset-clear still serving remaining consumers); PC080SN C-range preserved. Post-high-score exception remains OPEN
(unassigned). Canonical: opcode_replace 228 unchanged, coverage 0x184A98 -> 0x184A34 (retirement shrank genesis-only
code). GATE_PASS. See docs/design/Andy_5a502_ownership_setup_priority_native_conversion.md.

## Screenshot-first crash handler rebuild (Build 0289)
The exception handler (`apps/rastan-direct/src/crash_handler.s`) was rebuilt so a single screenshot from Tighe's
normal playtest is sufficient first-pass crash evidence. Fixed defects (all proven from the old source): (1) vector
stubs did `moveq #vec,d0` destroying original D0; (2) `_crash_common` clobbered D1-D5/A0/A1 before saving. New entry:
stubs write only the vector to WRAM (immediate->memory), then `_crash_common` does `movem.l %d0-%d7/%a0-%a6,CRASH_D0`
FIRST, capturing all 15 original registers intact (validated: sentinels D0=DEAD0000..A6=A6A6A6A6 captured exactly via
`-video none` MAME illegal-instruction test). Screen now shows: auto BUILD number (generated from the numbering
counter, no hand-edit), exception name+vector, **GEN PC** (exact runtime Genesis PC, never mislabeled arcade) + SRC
region classification (GENONLY/ARCADE/UNKNOWN from address_map.json boundaries; ARC PC never fabricated, shown
`-------- MAP OFFLINE`), SR, FAULT/ACCESS (bus/addr), D0-D7, A0-A6, FRAME SP/USP, game-flow STATE (a5+0/2/4/34/200,
or "A5 INVALID"), and a raw stack window. Full VDP clean-room: display OFF during rebuild, zero VSRAM + H-scroll,
clear Plane A/B/Window/SAT, deterministic CRAM, self-contained font, display ON last — no game rendering path used.
68000 frame offsets re-derived (normal: SR@0/PC@2; bus-addr: access@0/fault@2/IR@6/SR@8/PC@10). Removed fake FRAME
counter + low-value dirty/dest fields + stale "BUILD 0038". WRAM record (0x00FF6800) retained as supplemental only.
Validation: `states/traces/build0289_crash_handler_validation/` (register-capture text + crash_screen.png). The
Build 0287 item-page crash is untouched/OPEN. See docs/design/Cody_crash_handler_screenshot_diagnostics.md.

## Crash-screen numeric renderer D2-clobber + 0288 "gameplay regression" = Build0286 tst.l %a5 (Build 0290)
**Crash-screen numeric bug (fixed):** the Build0289 handler printed each hex field's cursor address, not the value —
`crash_put_hex{32,16,8}_at` called `crash_set_cursor` (which uses D2 for the Plane-A address) with D2 holding the
value to print. Proven arithmetically from Tighe's screenshot (GEN PC 0x190=row3col8, D0 0x406=row8col3, VECTOR
46=cursor low byte). Fixed by save/restore D2 around `crash_set_cursor` in all three `_at` wrappers. Only text fields
(exception NAME, SRC token) were trustworthy in 0289; ALL numeric fields were display artifacts. Build-number was
clipped at col 39 (H40) → moved to col 30/36 (full "BUILD 0290" now visible). Validated SCREEN==RECORD via controlled
illegal (sentinels DEAD0000.. captured AND displayed identically); evidence
states/traces/build0290_crash_screen_value_validation/.
**0287->0288 "gameplay-start regression" DISPROVEN as a code change:** byte diff of preserved ROMs shows the
arcade-copy (0x117E-0x600F4) and genesis-only (0x600F4-0x184A34) regions are BYTE-IDENTICAL between 0287 and 0289;
only the vector table (crash stubs moved, semantically identical halt), header checksum, and boot/crash-handler code
changed. The sole 68000-illegal instruction in executable code is `tst.l %a5` (0x4A8D) at runtime 0x073212 in
`.Lnq_transient_items_emit` (Build0286 transient-item conversion) — `tst An` is 68020+, ILLEGAL on the Genesis 68000.
PROVEN empirically: both 0287 and 0289 crash at 0x073212 in attract (frame 610); a throwaway ROM with only
0x073212 4A8D->200D (move.l a5,d0) runs 1500 frames with NO crash. So the "gameplay freeze" IS the pre-existing
Build0286 item-page crash, made obvious by the new clean handler. Per task, the transient-item family was NOT
modified (0x073212 still 4A8D in Build 0290). Ready byte-neutral fix when authorized: pc090oj_hooks.s:1547
`tst.l %a5` -> `move.l %a5,%d0`. See docs/design/Andy_crash_screen_values_and_build0288_regression.md.

## Build0287 "functional recovery" — gameplay is byte-identical 0287↔0290 (no build; STOP)
Investigating Tighe's report that 0288–0290 broke rope/BG while 0287 was good: exhaustive ROM comparison proves the
gameplay/rendering/frontend code is BYTE-IDENTICAL across 0287, 0288, 0289, 0290 (gameplay hash of 0x125C→end =
`ab632490…` for all four; only 0286 differs = `f4dadcb2…`). The crash-handler rewrite (0288–0290) changed ONLY the
exception-vector entries, the header checksum, and the crash-handler code/font inside the fixed-size 0x125C boot
region (boot stub 0x202–0x3A4 identical; arcade_copy starts at 0x125C in both). No gameplay/genesis code references
the changed crash region. SSP/RESET/VINT(0x700C2) unchanged. Therefore a "recovery" build would be gameplay-identical
to the "broken" 0290 — no recovery is possible because there is no gameplay-code difference to remove. The only
recent gameplay-code change was 0286→0287 (setup/priority retirement + GAME OVER emit moved into .Lnq_gameplay). NEXT
STEP (disambiguation): re-test the preserved 0287 ROM's rope/BG — if 0287 is ALSO broken, the regression is 0286→0287
(not the crash handler) and that is the fix target; if 0287 is genuinely good, the cause is non-gameplay-code
(handler clean-halt visibility, or platform/loaded-file). No source/spec changed. See
docs/design/Andy_build0287_functional_recovery_with_current_crash_handler.md.

## Build 0291 — Build0287 functional state + current crash handler (recovery candidate, produced)
Produced the requested isolation candidate: Build0287 gameplay + Build0290 crash handler. Verified vs preserved
`…_0287.bin`: gameplay region (0x125C→end) BYTE-IDENTICAL to 0287; genesis_only identical; only exception vectors
(crash stubs moved), header checksum, and crash-handler code/font/build-number differ (allowed classes A–D). tst.l %a5
item-page defect at 0x073212 preserved (unchanged). Crash SCREEN==WRAM record re-validated on 0291 (BUILD 0291 shown).
ROM `dist/rastan-direct/rastan_direct_video_test_build_0291.bin` SHA
`7b634b875a5a9837c3ee5227df70f93b631c13ef72bae08395b1539f33a18138`, size 1,591,860, counter 291, GATE_PASS + smoke.
Isolation logic: if 0291 still shows broken rope/BG, it is proven NOT a gameplay-code difference vs 0287 (identical
bytes) — pivot to crash-handler runtime visibility / platform, or re-test whether preserved 0287 itself is broken
(regression at 0286→0287). See docs/design/Andy_build0287_plus_current_crash_handler_candidate.md.

## Phase 1 — OLD crash handler relocated to high-ROM .crash section (Build 0293)
Root cause of the 0288-0291 low-ROM expansion mechanism PROVEN: postpatch_startup_rom.py splices the arcade copy at
`preserve_low_rom_end = max(0x400, genesistan_crash_handler_end)`, and the crash handler was in `.text.boot` (low
0x0 region), so enlarging it pushed the arcade splice 0x117E->0x125C. Fix (Phase 1): moved the OLD Build0287 handler
(semantically unchanged) to a new linker section `.crash` placed AFTER `.text.wrapper` (high ROM, 0x185000), and
PINNED `genesistan_crash_handler_end = 0x0000117E` in link.ld so the arcade splice stays at the Build0292 value. The
section is named `.crash` (not `.text.crash`) so `.text.wrapper`'s `*(.text.*)` glob can't capture it. Result vs
Build0292: boot code, arcade_copy, gap, and ALL genesis_only byte-IDENTICAL; SSP/RESET/VINT unchanged; only vectors
(crash stubs -> high), header checksum, old-handler-area->zeros, and the new high `.crash` section differ. Controlled
illegal reaches the high stub and executes from high ROM (CRASH_PC_AT_HANDLER=0x185114); the old screen renders as
before. ROM grew 1,591,860->1,596,890; canonical coverage 0x184A34->0x185DDA. Item-page tst.l %a5 @0x073212
unchanged. Build0287 handler backup: backups/crash_handler_build0292_build0287_baseline.s. Phase 2 will restore the
screenshot-first handler inside this proven high section. See
docs/design/Andy_phase1_high_rom_old_crash_handler_relocation.md.

## Phase 2 — screenshot-first handler transplanted into high .crash (Build 0294)
bk_crash_handler.s (Build0290/0291 screenshot-first handler WITH the D2 numeric-renderer fix + auto build number)
was transplanted into the active crash_handler.s and adapted ONLY for the Build0293 high-ROM architecture (section
.text.boot -> .crash; removed its low end-symbol so link.ld's pinned genesistan_crash_handler_end=0x117E governs the
arcade splice). Minimal crash_build.inc Makefile plumbing restored (crash-screen build string only). Result vs
Build0293: boot code, low freed area, arcade_copy, gap, and ALL genesis_only byte-IDENTICAL; SSP/RESET/VINT
unchanged; only vectors (bk stub layout), header checksum, and the .crash handler content differ. Controlled illegal
reaches the high handler; movem-first capture correct (D0=DEAD0000..A6); SCREEN==WRAM record (D2 fix confirmed),
BUILD 0294 shown, clean screen (no game-graphics bleed-through). ROM grew 1,596,890->1,597,112; coverage
0x185DDA->0x185EB8. bk_crash_handler.s preserved unchanged (archival backups/bk_crash_handler_pre_phase2.s).
Item-page tst.l %a5 @0x073212 unchanged. First-fortress/second-rope freeze NOT touched. Awaiting Tighe interactive
gameplay confirmation. See docs/design/Andy_phase2_backup_crash_handler_high_rom_test.md.

## Item-page illegal instruction FIXED — tst.l %a5 @ 0x073212 (Build 0295)
The scrolling item-page crash (ILLEGAL INSTR / VECTOR 04 / GEN PC 0x073212) is the `tst.l %a5` (0x4A8D) in
`.Lnq_transient_items_emit` — TST on an address register is 68020+, illegal on the Genesis 68000. Fixed byte-neutral:
`tst.l %a5` -> `move.l %a5,%d0` (0x4A8D -> 0x200D), same Z=(a5==0) for the following `beq .Lti_done`. D0 proven dead
(sole caller reloads d0 after the call; the loop's .Lnq_emit_entry already clobbers d0). Byte-neutral so 0x073212 and
all following addresses unchanged. Diff vs Build0294: only the 2-byte fix, the crash build-number string (0294->0295),
and the header checksum. Bounded attract validation: NO CRASH in 2400 frames with transient items active 1791 frames
(vs the ~frame-610 crash in 0287-0294); item page runs the emit without faulting, attract continues. High-ROM crash
architecture, arcade splice (0x117E), and all other code unchanged. See
docs/design/Andy_scrolling_item_page_illegal_73212_fix.md.

## KF-078 — Initial native Plane-A scene fill requires record-selected residency before its first publication

Original arcade `0x050206 -> 0x0503DC` performs a 64-publication scene fill after selecting the record, initializing
all 16 source pointers, and selecting the stream descriptor. Build-0386-semantics Phase-2 evidence reached the
correct record 17 / selector 1 / stream `0x51183` with valid sources and populated collision, but only 128/2048
Plane-A names because package 5 was installed after the fill; the resolver accumulated 3648 misses. VDP exactly
matched bad staging, ruling out publication. Build 0390 installs the general record-selected package at the existing
native descriptor-rebuild boundary (arcade `0x055904`) before publication: misses 0, staging 2048/2048, final VDP
2048/2048, and stage/VDP binaries identical through 120 idle frames. A zero-byte or ordinary copied-ROM insertion at
`0x050206` is unsafe with current reflow because downstream `MOVE.L #map_data,Dn` operands are not an automatically
relocated ROM-pointer class; rejected Builds 0388/0389 preserve that evidence. See
`docs/design/Cody_phase2_initial_plane_a_population.md`.

## KF-079 — Plane-A horizontal column producers and vertical row/pan producers must derive their vertical visible window from the SAME scroll source

Status: ACTIVE. Confidence: CONFIRMED (static source `tilemap_hooks.s` + Exodus Segment-6 VRAM/RAM capture). Applicability: GLOBAL. Rediscovery Hazard: HIGH.

In `tilemap_hooks.s` all Plane-A gameplay producers compute the visible-top logical row with the same arithmetic (`neg; addq #8; andi #0x1FF; lsr #3; andi #0x3F`). Through Build 0398 the two horizontal column producers (`genesistan_hook_tilemap_plane_a_selector0_native`, `…selector12_native`) fed that arithmetic from `staged_scroll_y_fg` (Genesis var 0xFF409E) — a one-stage-latent copy written by the arcade staged-scroll writer (arcade_pc `0x055AB4`) — while the vertical row/pan producers (`…pan_publish_entering_rows_up/down` via `.Lplane_a_visible_top_from_scroll_d0`) fed it from the LIVE arcade Plane-A vertical scroll `ARCADE_PC080SN_SCROLL_Y_FG_OFFSET(%a5)` = `a5@0x10B0`. During combined horizontal+vertical motion the live value leads the staged copy by that frame's vertical delta, so an entering column is staged one vertical cell out of phase with the resident rows the vertical path streamed the same frame. Observable result (Build 0398, Segment 6): isolated single terrain cells in sky rows at the correct column and correct vertical pattern phase but wrong ring row (captured Plane-A row22/col46=0x62D7, row28/col44=0x6316); `staged_fg_buffer == VRAM` at those cells (producer-side, not a publication fault). Build 0399 changes both horizontal producers to read `a5@0x10B0`, unifying the vertical front across axes.

Use as prior (treat as canonical unless contradicted by explicit evidence): the rendered VSRAM vertical scroll (`vdp_commit_scroll` → `staged_scroll_y_fg`) and a producer's world-row residency decision are DIFFERENT ownership questions; the producers' world-row decision must use the live arcade vertical scroll shared by all axes, and changing the producer source does not require changing the VSRAM output. `staged_scroll_y_fg` is read-only in `tilemap_hooks.s` and is populated indirectly by arcade `0x055AB4`, not by a local store.

## KF-080 — rom_absolute_call_relocation can misread PC080SN descriptor DATA as an abs-long opcode and corrupt an adjacent descriptor word1 (+0x200)

Status: ACTIVE. Confidence: CONFIRMED (built-ROM byte proof + Tighe arcade/Genesis 32x32 screenshots). Applicability: GLOBAL (mechanism); the known victims are BUILD-SPECIFIC (two sites). Rediscovery Hazard: HIGH.

`rom_absolute_call_relocation` scans the whole-maincpu copy window for abs-long opcodes (0x4EB9, 0x207C, 0x237C, ... ) and relocates the following 4-byte operand by the copied-ROM delta (+0x200). The scan does not distinguish code from data, so a PC080SN strip-descriptor whose word1 metatile-pointer value happens to equal a scanned opcode is misread as an instruction, and the NEXT descriptor entry's longword is relocated as its operand. Proven at exactly two sites through Build 0399/0400: descriptor word1 `0x237C` at arcade 0x02A586 and 0x02C54A (both immediately preceding a rope-exit descriptor `{0003,2120}` = 0x00032120) caused those two `{0003,2120}` entries to be relocated to `{0003,2320}`. `resolve_plane_a_cell` then adds `PC080SN_DESC_SECOND_WORD_BASE=0x200` to the already-bumped word1 and reads built[0x2520]=maincpu[0x2320] (wrong metatile; its cells 12/13 are collision markers 00FF/0001 that render blank) instead of built[0x2320]=maincpu[0x2120]. Visible as the two Round-1 climbable-rope-exit platforms missing/wrong on Genesis while the other ~10 `{0003,2120}` descriptors and the rope ledge `0x3408` render correctly.

Use as prior (treat as canonical unless contradicted): the `+0x200` copied-ROM rebase and `PC080SN_DESC_SECOND_WORD_BASE=0x200` are SEPARATE roles; a descriptor word1 must stay at its arcade value and get the rebase ONLY from the resolver base — if a relocation pass also bumps the stored word1 the +0x200 is double-counted. Build 0400 fixes the two known victims with `verbatim_restores` (restore word1 to 0x2120 after relocation) rather than changing the resolver base (which would be global and corrupt all terrain). If other "faithfully rendering the wrong metatile" PC080SN symptoms appear, first check whether a descriptor word1 equals a scanned abs-long opcode and corrupts its neighbor; the general cure is to exclude descriptor-table DATA ranges from the operand scan (not yet done — only the two proven sites are restored).

## KF-081 — Build 0400 per-frame execution is one IPL7 interrupt: publish N-1, THEN produce N, all inside IRQ6; mainline spins

Status: ACTIVE. Confidence: CONFIRMED (final-ROM disasm + source + memory-tap/beam trace). Applicability: GLOBAL (current port architecture). Rediscovery Hazard: HIGH.

Addresses: `_vblank_service` 0x700C2, `rastan_direct_update_inputs` 0x7238E, `vdp_prepare_sprites` 0x745DC, `dma_publish_frame` 0x70250, arcade VBlank worker 0x3A208, worker RTE 0x3A27E; mainline spin 0x3B0B6/0x3B0FE. Source: vdp_comm.s:175, dma.s:70, pc090oj_hooks.s:2380.

**Finding.** L6 → `_vblank_service` runs: input latch → `vdp_prepare_sprites` (SAT guard, no-op in gameplay) → `dma_publish_frame` (the 6 `vdp_commit_*`) → **tail `jmp 0x3A208`** into the original arcade VBlank worker, which raises IPL7 (`oriw #0x0F00,%sr`), runs the gameplay tick + CPU graphics producers + the real sprite emit (via hooks `genesistan_pc090oj_hook_target_41dae/_45dfa` → `native_stage_dispatch_*` → `pc090oj_native_emit_pass`), then `oriw #0x0600,%sr` + `rte` at 0x3A27E. The whole gameplay+producer worker executes inside the IRQ6 lifetime at IPL7 (non-preemptible); publication commits the PREVIOUS frame's staged buffers, the worker then stages the NEXT frame (publish N-1 → produce N). [STAT] 98.8% of frame-done PC samples are inside this handler; the post-RTE mainline is busy-wait/delay spin (0x3B0B6/0x3B0FE), not gameplay.

Use as prior: the sprite PRODUCER runs AFTER publication (not "pre-publication"). Handler overrun is PROVEN and next-VINT preemption is impossible (IPL7); **VINT loss/coalescing is NOT yet proven** (not distinguished from "serviced late") — do not state it as proven without steady-gameplay external-VBlank:IRQ6 counts. The worker body (0x3A20C–0x3A279) is linear BSR/JSR with no exception-frame reads; the only IRQ-context ops are the two `ori ...,%sr` and the `rte` (convertible to an RTS mainline worker once atomicity is re-provided narrowly). Design: docs/design/Andy_build0400_irq6_decomposition_and_reorder_plan.md.

## KF-082 — Build 0400 publication read-set: only SAT is double-buffered; palette/tiles/planes/scroll AND the sprite tile-DMA worklist are single-buffered

Status: ACTIVE. Confidence: CONFIRMED (source: dma.s:70-96, pc090oj_hooks.s). Applicability: GLOBAL. Rediscovery Hazard: HIGH.

**Finding.** `dma_publish_frame` consumes exactly six subsystem outputs: `vdp_commit_palette` (staged_palette_words + palette_pending, SINGLE), `vdp_commit_tiles_if_dirty` (staged_tile_words + tiles_dirty, SINGLE), `vdp_commit_bg_strips_if_dirty` (staged_bg_buffer + bg_row_dirty, SINGLE), `vdp_commit_fg_narrow_strips` (staged_fg_buffer, SINGLE), `vdp_commit_sprites_vram` (SAT via `pc090oj_sat_bank` flip = DOUBLE, **plus `pc090oj_tile_dma_worklist`/`_count` = SINGLE**), `vdp_commit_scroll` (staged scroll + VSRAM, SINGLE). The sprite producer writes BOTH the double-buffered SAT back bank AND the single-buffered tile-DMA worklist (and mutates cross-frame residency allocator state `sprite_tile_resident_code`/reverse directory).

Use as prior: moving the sprite producer out of IRQ6 is **NOT** safe on SAT double-buffering alone — the tile-DMA worklist that publication reads is single-buffered, so a preempted producer could hand publication a partial worklist. Any active-display relocation of a producer requires WORK/READY isolation of its single-buffered publication output first. [EXACT] cross-check: SAT DMA and VSRAM write occur exactly once per gameplay tick.

## KF-083 — Original arcade Rastan frame worker is ordinary code the Level-5 VBlank merely drives; its only exception-context deps are IPL7 + watchdog + RTE

Status: ACTIVE. Confidence: CONFIRMED (Ghidra exports: linear_disassembly, function_inventory, hw_refs, call_graph; arcade program). Applicability: GLOBAL (original-intent authority for the frame-reorder). Rediscovery Hazard: HIGH.

Addresses (ARCADE-native): VBlank = Level-5 autovector `vector_1d_target_03a008` (0x3A008, body 0x3A008–0x3A06A). Callees: 0x3A126 (pre-gameplay), 0x41F30 (gameplay+sprite driver), 0x3AB7C `warm_restart_gate_caller_a`, 0x3ABE2 (object subs), 0x3A0A8 (input read 0x390005), 0x3EEFA/0x3EF5C (palette → 0x200xxx), jump-table @0x3A06C → `frontend_stateN` handlers, 0x55CA2 (common). PC090OJ submission: 0x41F5E (begin) + 0x41DAE (dispatch) + 0x45DFA → `actor_family0_render_3d054` → 0xD00000. PC080SN writers: FUN_000003a4/000002ca → 0xC0xxxx/0xC20000/0xC40000. a5 WRAM base 0x10C000.

**Finding.** The arcade VBlank handler is: `ori #0x0F00,sr` (IPL7) → `clr.w 0x350008` + `move.w %d0,0x3C0000` (IO-nop + **watchdog** kick) → game-mode gate on a5@(2) → conditional gameplay driver 0x41F30 (player/actors + PC090OJ submission) → common subs (warm-restart gate, object subs, input read, two palette producers) → jump-table state dispatch → `jsr 0x55CA2` → `andi #0xF0FF,sr` → `rte`. The two watchdog/IO writes at 0x3A00C/0x3A012 are exactly what the Genesis port replaced with its 6 NOPs at runtime 0x3A20C. One-tick semantic order: gate → gameplay+sprite-submit → common(input/palette) → state dispatch. Hardware intent splits cleanly: PC080SN tilemap/scroll (FUN_000003a4/000002ca + state producers), PC090OJ sprites (0x41F5E/0x41DAE/0x45DFA → actor render), palette (0x3EEFA/0x3EF5C).

Use as prior: the ONLY exception-context code in Taito's original worker is the IPL7 raise/restore (atomicity/convention), the watchdog/IO kicks (hardware maintenance — already removed on Genesis, no watchdog), and the RTE; no part of the gameplay/graphics body reads the exception frame or needs interrupt context. This is original-intent proof (not inferred from our Genesis wrapper) that the frame worker is a normal-callable routine the VBlank drives — so invoking it from arcade mainline preserves semantics. Genesis mapping: 0x41F5E→native_sprite_frame_begin, 0x41DAE/0x45DFA→native_stage_dispatch_*→pc090oj_native_emit_pass (SAT+worklist), PC080SN→native Plane A/B + scroll staging, palette→staged_palette_words. The relative order gameplay→sprite→palette→state producers is identical across arcade/Build-0400/target (no gameplay reorder; no added latency). Open: gameplay-reachability of retained 0xC0xxxx-referencing frontend/status routines (0x52xxx/0x5Axxx) — the VDP gate from the decomposition plan. Source: docs/design/Andy_arcade_frame_worker_semantics_and_genesis_map.md.

## KF-084 — Build-0400 frame-timing trace labels are stronger than their observed events

Status: ACTIVE. Confidence: CONFIRMED (independent script/source/final-disassembly audit). Applicability: Build-0400 timing work. Rediscovery Hazard: HIGH.

`frame_timing_trace.lua`'s `irq6_total` is incremented by the `pc090oj_emitted_count` write tap, so it counts sprite-producer finalizer writes, not IRQ6 entries. Its `dropped_frames` and headline tick ratio therefore compare producer markers with `register_frame_done`, and cannot alone prove missed/coalesced VINT. The separate tap over `0xFF61F6..F7` observes exactly two stores per completed canonical `rastan_direct_update_inputs` call; in clean steady gameplay, even `input_writes/2` is the stronger serviced-handler delimiter because `_vblank_service` calls that helper once before game-mode gates. Capture-boundary, reset, exception, and variant conditions must still be excluded.

The emitted-count marker is inside the sprite finalizer and is not worker completion/RTE; no current exact worker-end marker exists. Publication target totals count decoded VDP address commands, not payload bytes, DMA time, or subphase duration; HScroll VRAM is classified as generic `tiles`. The VDP gate's broad publisher and `0x3A000..0x5FFFF` numeric ranges admit false negatives and flag `0x3Bxxx` initialization as failure before relabeling it boot-only. Do not use the current script to claim whole-tick `<16.67 ms`, VINT coalescing, exact subphase duration, or a closed post-publication VDP gate. Full evidence: `docs/design/Cody_build0400_preimplementation_independent_verification.md`.

**RESOLUTION (Andy trace repair, same baseline):** `frame_timing_trace.lua` was repaired to address all of the above (`docs/design/Andy_build0400_timing_instrument_repair.md`). Metric now named `producer_completions` (emit writes), with a DIRECT `serviced_irq6` from the 0x3A208 worker-entry opcode-fetch tap (cross-checked by `input_writes/2`), a semantic VDP gate (exact `dma_publish_frame` symbol membership, armed only when scene id 0xFFC554∈{1,3}, offenders named from symbol.txt), HScroll split at 0xFC00, and command counts explicitly labeled non-duration. Worker END remains UNOBSERVED (0x3A27E opcode fetch is prefetch-double-counted; no final-write marker) — whole-tick/16.67 ms stays OPEN pending an authorized diagnostic worker-end ROM. Fitness for the gameplay run is gated on Cody's re-audit of the repaired trace, not self-declared.

## KF-085 — MAME (this build) exec observation: opcode-fetch read-taps fire but are prefetch-polluted; JMP-target entries are clean; frontend HUD writes VDP via direct PIO

Status: ACTIVE. Confidence: CONFIRMED (direct headless tests, Build 0400). Applicability: GLOBAL (instrumentation capability + a VDP-ownership fact). Rediscovery Hazard: HIGH.

**Finding.** This MAME has no `cpu:add_exec`; `cpu.debug` breakpoints/watchpoints exist only under `-debug` and HALT execution with no Lua hit-callback (action is a debugger command string), so they cannot non-invasively time a PC. `install_read_tap`/`install_write_tap` give Lua callbacks and the tap offset is the ABSOLUTE address. A read-tap at an instruction address DOES fire on opcode fetch, but 68000 prefetch makes fetch-count ≠ execution-count: a mid-stream instruction like the worker RTE at 0x3A27E is fetched ~2× (prefetch + execute). A fetch at a JMP/branch TARGET is prefetch-clean (queue flush → one fetch per entry): the worker entry 0x3A208 fetch count equals the serviced-IRQ6 count (validated == `input_writes/2`). `rastan_direct_update_inputs` writes the input shadow 0xFF61F6 exactly twice per serviced IRQ6. A 32-bit `move.l` to the VDP port arrives at a write-tap as the full longword in one callback (not split). Separately: `native_frontend_hud_emit` (near 0x745AA, below vdp_commit_sprites) writes the Genesis VDP ports DIRECTLY via PIO (frontend/title HUD), i.e. NOT every VDP write goes through `dma_publish_frame` — the central-publisher invariant holds for gameplay publication, not for the frontend HUD path.

Use as prior: to observe an exact per-event PC non-invasively here, tap a JMP/branch-target address (clean), never a mid-stream instruction (prefetch-polluted); for worker END there is no clean target, so exact whole-worker duration needs a diagnostic RAM marker (ROM). When building a VDP-ownership gate, do not assume all VDP writes are publication — the frontend HUD emitter writes VDP directly.

## KF-086 — Independent repaired-trace re-audit: intervals remain mixed, and debugger execution boundaries avoid a diagnostic ROM

Status: ACTIVE. Confidence: CONFIRMED (Lua/source/symbol/final-disassembly and established MAME-tool audit). Applicability: Build-0400 timing work. Rediscovery Hazard: HIGH.

The repaired `frame_timing_trace.lua` must not be used for the controlled LIGHT/MEDIUM/HEAVY conclusions yet. `armed_frames` is gameplay-only after global frame 180, while `serviced_irq6`, `producer_completions`, input writes, target-command counts, and buckets remain lifetime-global; ratios using those unlike intervals are invalid. Zero denominators print `0.0000` rather than NOT EXERCISED. Target commands are global VDP traffic, not publication-only. `publication_outer_span` accumulates every VDP write and resets at producer completion rather than `dma_publish_frame` boundaries. The allowed first VDP-PC range includes generic helpers, `_vblank_service`, and non-publication `vdp_install_test_lines`, so it is not exact publication ownership.

The `install_read_tap(0x3A208)` result is strongly correlated with worker entry, but the aggregate 832/833 (also 252/253 in the retained summary) mismatch is only consistent with—not proof of—a capture ending between input and the tail jump. Existing repository tools already use MAME debugger breakpoints with `totalcycles()`, beam/HV expressions, `tracelog`, and automatic `g` (notably `build0354_vblank_independent_audit.lua` and `build0356_frame_timing_joint.lua`, which already list worker entry/RTE PCs). Those breakpoints halt host debugging momentarily but do not add emulated 68000 cycles or require a ROM mutation; use them as the execution boundary for an emulator timing trace and use existing `VC_MARK` publication boundaries. A diagnostic ROM is unnecessary unless debugger-based measurement is separately shown unsuitable. Full evidence: `docs/design/Cody_build0400_repaired_trace_independent_reaudit.md`.

**RESOLUTION (Andy debugger-exact rebuild, same baseline):** `frame_timing_trace.lua` was rebuilt to all of the above (`docs/design/Andy_build0400_timing_instrument_repair.md` UPDATE 2). It launches `-debug -debugger none` and sets `cpu.debug:bpset` at PUB_ENTRY 0x70250 / PUB_RTS 0x702D2 / WORKER_ENTRY 0x3A208 / WORKER_PRE_RTE 0x3A27E, pairing exact `totalcycles` per serviced handler (worker END now observed); the read tap was removed. Publication is bracketed by a Lua write-tap on `vblank_vc` (VC_MARK 0/6), VDP targets are counted only inside it, and a VDP write outside it during armed gameplay is a context gate violation (not PC-range). All stats reset at the scene-1 ARM; zero denominators / odd input / unexercised print N/A. Arming is scene id 1 ONLY (no logical scene 3 exists). Self-validated in attract (N/A, no contamination) and forced-arm (651 exact worker pairs). Not self-declared Tighe-ready; next gate = Cody final recheck.

## KF-087 — Exact MAME timing-trace mechanism gotchas for this build (debugger cycles + VC_MARK bracket + tap end-address rule)

Status: ACTIVE. Confidence: CONFIRMED (direct tests, Build 0400). Applicability: GLOBAL (instrumentation). Rediscovery Hazard: HIGH.

**Finding.** For exact 68000 timing in this MAME build: `install_execute_tap` and `cpu:total_cycles()` do NOT exist; use `-debug -debugger none` and `cpu.debug:bpset(pc,"1",'printf "...",totalcycles,frame,w@C00008; g')`, draining `manager.machine.debugger.consolelog` (lines are the printed payload). The `totalcycles`, `frame`, and `w@<addr>` debugger expressions work in the action; `g` auto-continues; host-side only (no emulated cycles added). Publication is bracketed WITHOUT the debugger by a Lua write-tap on `vblank_vc` (0xFF61E4): `dma_publish_frame`'s `VC_MARK n` writes the beam-V high byte to `vblank_vc+n` (n=0..6), so n=0 is publication start and n=6 is publication end. `install_write_tap`/`install_read_tap` pass the ABSOLUTE address as the callback's first arg, and REQUIRE the range end address to have its low bits SET (e.g. tapping 0xFF61E4..0xFF61EA fails — use 0xFF61EB); a pcall around install silently hides this. A 32-bit `move.l` to a VDP port arrives as one full-longword callback; a sub-word/masked control write cannot be decoded and must be classed UNKNOWN. Build-0400 runtime landmark PCs (0x70250 dma_publish_frame, 0x702D2 its rts, 0x3A208 worker entry, 0x3A27E worker pre-RTE) move under semantic reflow — resolve from symbol.txt/address_map.json in future builds.

Use as prior: reuse `build0354/0356` debugger-breakpoint pattern for exact cycles; reuse VC_MARK/`vblank_vc` for publication brackets; never tap an even end address; never claim command counts are durations.

## KF-088 — Final Build-0400 timing/NOP audit: exact debugger ownership, explicit user arm, and decoded NOP provenance

Status: ACTIVE. Confidence: CONFIRMED (MAME debugger API smoke test, source/disassembly/address-map/spec audit). Applicability: Build-0400 timing work plus semantic-remap cleanup. Rediscovery Hazard: HIGH.

The controlled timing trace uses MAME debugger execution breakpoints at `dma_publish_frame` entry/RTS (`0x70250`/`0x702D2`) and worker entry/pre-RTE (`0x3A208`/`0x3A27E`), plus a debugger VDP-port write watchpoint. Actions print `totalcycles`, frame/HV and write metadata, then `g`; they add no emulated 68000 instructions or cycles. This **supersedes KF-085's claim that debugger breakpoints cannot non-invasively time the worker**. Strict `PE->PR->WE->WR` pairing rejects/reports partial or out-of-order sequences. Tighe must press M once after entering normal scene-1 gameplay; scene 1 alone is not the interval start because READY/frontend can share it. All metrics reset at M. Exact PUB entry/RTS, not VC_MARK6, owns the VDP gate; VC marks remain subphase evidence. This also narrows KF-087: MARK0..6 encloses current Build-0400 normal publication traffic, but an optional forced-blank display-on write follows MARK6, so VC marks are not the future-general ownership bracket.

The final Build-0400 disassembly contains exactly 1,499 decoded NOPs / 2,998 bytes in 85 runs: 20 unchanged arcade-copy NOPs, 1,475 remapper `patched_site` NOPs, four Genesis-native controller-settle NOPs, and zero unresolved provenance. Exact spec parsing gives 65/231 `opcode_replace` entries containing all 1,475 inserted NOPs and 0/76 `shift_replacements` containing NOPs; this supersedes the provisional 12/231 and 3/76 counts. All ten largest runs are unreachable fill after their semantic replacement transfer/return, including `0x41FB6 x172`; they are ROM debt, not proven CPU cost. Guaranteed current serviced-tick NOP cost is 40 cycles: 24 removable cycles from six watchdog/IO NOPs at `0x3A20C`, plus 16 required controller-settle cycles from four native NOPs. The future worker conversion must remove the former by `shift_replacements`; current spec/tooling already proves shortening (23 negative deltas) and reference reflow.

The project diagnostic facility is `bookmarks_v2` + permanent `genesistan_diag_bookmark` (`60 FE`) under RULES.md Rule 10. BM-003 proved a temporary span activator and byte-identical revert; BM-009/BM-010 proved native-region use. Temporary diagnostic NOP fill is not production-scaffolding permission. Full evidence: `docs/design/Cody_build0400_final_trace_and_nop_reaudit.md`.

## KF-089 — Build 0400 has ZERO arcade-hardware bus emulation; PC090OJ/PC080SN remnants are dead vestige + a load-bearing translation bridge, not hardware mirrors

Status: ACTIVE. Confidence: CONFIRMED (full-source literal sweep + per-site read of every hit + hook-dispatch trace + remap-spec boundary inventory). Applicability: all future PC090OJ/PC080SN cleanup and the sprite perf rewrite. Rediscovery Hazard: HIGH.

A full-source sweep for arcade hardware address literals (`0x20xxxx` palette, `0x38xxxx` sprite-ctrl, `0x39xxxx` input, `0x3C0000` watchdog, `0xC2/C4/C5xxxx` scroll/ctrl, `0xD0xxxx` sprite) returns **five** hits across `apps/rastan-direct/src/*.s`, and **every one is a comment or `cmpi`/`cmpa`/`subi` token-arithmetic operand — none is a dereference**. There is no live read or write to any PC090OJ, PC080SN, palette-RAM, sprite-ctrl, input-latch, scroll, or ctrl address. The forbidden "emulated chip record → compatibility RAM → scan/decode/project → output" shape is **gone**; its last instance, the frontend 256-record object-RAM scanner `.Lnq_frontend_object_scan`, is **removed** (`pc090oj_hooks.s:2353-2358`, string survives in comments only, no live label).

What remains is three classes, not emulation: **(A) dead vestige** — `lea 0x00D00xxx,%a1` loads clobbered at `pc090oj_hooks.s:613`, `rts`-stub hook bodies (`3b902/3b926/41f5e`-frontend/`59f5e/5a098/3ad4c/3ad72`), uncalled dead arcade routines (`0x3B930/0x3B8B0`); **(B) translation bridge** (load-bearing) — native hooks read arcade A5-WRAM descriptor/actor/palette state and arcade-written *destination tokens* (`0xD00460` sprite, `0xC00000/0xC08000` C-window, `0x200000` palette) used purely as range-recognition and offset-decode keys, producing native staged Genesis output consumed by `dma_publish_frame`; **(D) ROM diagnostics** (73 refs) — `audit_guard` trap (`tilemap_hooks.s:3999`), `dma_self_test` (`pc090oj_hooks.s:2509`), `pc090oj_dma_test_*`, `VC_MARK`/`vblank_vc`.

Consequences: (1) the Build-0400 slowdown is **not** hardware emulation — it is the Category-B per-piece arcade→Genesis expansion in `.Lnative_emit_actor_common` (`worker ≈ 55,600 + 2,609×emitted`), fixed only by a resident/transient sprite redesign, not by deleting scaffolding; (2) the most arcade-coupled subsystem is the textwriter (`genesistan_hook_textwriter_dispatch`, still `jsr 0x565CE` for glyphs + C-window token keying, ungated by scene); (3) 64 hook sites intercept the arcade frame worker's graphics production in `0x03A0xx-0x03AFxx` — the worker still runs (correct semantic owner) and we re-decode its WRAM output every frame. Full audit: `docs/design/Andy_build0400_pc090oj_pc080sn_remnant_audit.md`.

## KF-090 — The six persistent A-0154 (tile 0x117) partial Layer-A holes are an unsplit ROM-source VDP DMA crossing a 128-KiB source-bank boundary — NOT active-display DMA

Status: RESOLVED / DURABLE (Build 0418 accepted on real Genesis). Confidence: CONFIRMED (Cody root cause + Andy independent arithmetic + hardware mask match + Tighe hardware acceptance). Applicability: all PC080SN/PC090OJ ROM-source VDP DMA. Rediscovery Hazard: HIGH (an earlier Andy review wrongly blamed active-display DMA).

The per-tile Plane-A pattern upload is a 68k→VRAM **ROM-source DMA**: `source = genesistan_pc080sn_tile_rom + code*32`, 16 words / 32 bytes (`apps/rastan-direct/src/scene_load.s:110-118`, `lsl.l #5` = ×32). The Genesis VDP DMA source counter increments only the low 17 bits, so it **wraps within the same 128-KiB (0x20000) bank**: after source `0x15FFFF` it continues at `0x140000`, not `0x160000`. When a tile's 32 bytes straddle a `0x20000` boundary, the tail bytes are read from the **bank base** (unrelated data) — which contains **zero nibbles → transparent Plane-A pixels → Layer B shows through** those sub-tile rows, in **settled VRAM on real hardware**.

Verified for A-0154 / code 0x117 (corpus base `0x15DD08`, `code*32 = 0x22E0`): **Normal 0417** source `0x15FFE8` → 24 bytes before `0x160000` → rows 0–5 correct, rows **6–7** corrupt, **8** transparent px/occurrence. **0417_do** source `0x15FFF8` (its linked corpus moved **+0x10**) → 8 bytes before → rows 0–1 correct, rows **2–7** corrupt, **23** transparent px/occurrence. `_do` is worse purely because the +0x10 **static layout** shift moves a larger portion of the *same* tile past the boundary — **not** a raster/timing effect. All six Segment-2 occurrences share one VRAM pattern slot → identical corrupted transparency mask over differing Layer-B artwork.

**MAME did not reproduce this** (it continues the source linearly across `0x160000`), so terminal VRAM dumps showed a correct pattern and contradicted the hardware observation — real Genesis is authoritative. **Do NOT attribute these six A-0154 holes to active-display VRAM DMA / publication overrun.** Those are real but SEPARATE performance/correctness topics (publication overruns VBlank ~180–230K vs 128,009; the one-frame `0x6297`→`0x63A4` entrance name transient). Repair direction (Build 0418 scope): make ROM-source VDP DMA 128-KiB-boundary safe — keep the one-DMA fast path, split only transfers that cross a `0x20000` source boundary, and **32-byte-align** `genesistan_pc080sn_tile_rom` (`0x20000 % 32 == 0` ⇒ each `code*32` tile lies wholly within one bank; the 0417 corpus base `0x15DD08` is not 32-aligned). Full evidence: `docs/design/Cody_build0417_partial_layer_a_dropout_root_cause.md` and `docs/design/Andy_build0417_partial_layer_a_dropout_architecture_review.md` §CORRECTION.

**RESOLUTION (Build 0418):** the autoincrement-2 ROM DMA entry now keeps a
one-DMA fast path and splits a true crossing into two fully reprogrammed DMAs;
the ROM-backed PC090OJ pattern caller uses that checked entry, while SAT and
autoincrement-128 column gathers remain on their bounded-WRAM specialized path.
The PC080SN corpus is `.balign 32`. Normal 0418 base/A-0154 are
`0x15DD80`/`0x160060`; every family variant is 32-byte aligned, non-crossing,
and uses one 16-word A-0154 DMA. Mechanical verification PASS. Tighe then
confirmed on real Genesis that all six A-0154 holes are gone, accepting Build
0418 as the forward baseline. The separate IRQ6/full-frame overrun,
active-display DMA, `_do` bands, one-frame entering-cell transient, and
background runtime cost remain open and must not be conflated with this
closed defect. Report:
`docs/design/Cody_build0418_vdp_dma_boundary_fix.md`.

## KF-091 — Build 0419 safely fuses duplicate Plane-A name/collision descriptor walks, but background translation is not closed

Status: ACCEPTED. Confidence: CONFIRMED (source contract, exact call inventory,
full-span verifier, build gates, Tighe real-Genesis acceptance). Applicability:
Build 0419+ background work.

Build 0418 selector 0 resolved each of 64 logical cells twice: once through
`resolve_plane_a_cell` and again through `resolve_plane_a_collision_cell`, even
though both chose the same live source entry, ring-unwrapped descriptor, and
metatile. Build 0419's `resolve_plane_a_name_collision_cell` shares that
selection and returns both products. Selector 0 changes from 128 resolver
entries/descriptor traversals to 64 fused entries/traversals; selector 1/2
uses the fused leaf only when its row is resident and retains collision-only
semantics otherwise. Full 64-cell logical maintenance, the 64x64 collision
ring, Plane B, physical 64x32 projection, dirty publication, DMA, palette
authority, and gameplay decisions are unchanged.

This is not background closure. Name-only Plane A, Plane B, and collision-only
paths still interpret live arcade descriptor layouts. The existing exact
0417/0418-equivalent selector-0 baseline is 135,751.6 cycles/event; the current
controlled MAME cold-boot route failed to arm on both comparison ROMs, so no
post-change cycle percentage is claimed. See
`docs/design/Cody_build0418_background_native_closure_audit.md` and
`docs/design/Cody_build0419_background_native_optimization.md`.

Tighe accepted Build 0419 on real Genesis: gameplay PASS, graphics PASS, no
observed regression, and subjectively somewhat faster than Build 0418. No
quantitative hardware percentage is inferred. Background/IRQ6 optimization is
still open because `_do` continues to show intentional overrun bands.

## KF-092 — REJECTED Build-0421 grouping assumption: a four-cell physical block can straddle the live Plane-A ring front

Status: REJECTED / CORRECTED BY BUILD 0422. Confidence: CONFIRMED (matched
0419/0421 MAME state and exact staged-buffer differential). Applicability:
all future grouped Plane-A row resolution.

Build 0421 assumed each aligned four-column physical block used one descriptor.
At `front=(A5+0x10CC)*4+(A5+0x10CA)`, the authoritative resolver assigns cells
after the front to the preceding ring revolution, so the one block containing
the front may require two descriptors. At front 0, row1/col1 should use
descriptor `0x01691C`, record 2997, name `0x62CA`; 0421 reused col0 descriptor
`0x01695C`, record 1412, yielding `0x6297`. The matched diff was 33 Plane-A
words, zero Plane-B words, and zero collision words. Never batch across this
semantic seam.

Build 0420 remains rejected for illegal `TST.L A0`; Build 0421 remains rejected
for this visual defect. See the Build-0421 root-cause report.

## KF-093 — Collision and Genesis visual planes share indexing context, not semantic ownership

Status: ACTIVE. Confidence: CONFIRMED (arcade source/Ghidra, translated source,
corpus counterexamples, matched runtime differential). Applicability: all
background/collision work. Rediscovery Hazard: HIGH.

Gameplay collision is the separate 64×64 word ring at arcade `0x0010DE00`,
mapped to Genesis WRAM `0x00FF1E00`, consumed through arcade `0x053A2E` and
written by the retained `0x0559B2/0x055A14` semantics plus independent dynamic
mutators such as `0x05A2EE`. Plane A and Plane B are visual only. The generated
record may co-store `visual[16]` and `collision[16]`, but APIs and products are
independent: visual-only lookup never reads collision, collision-only lookup
does not produce a name word, and Plane B never reads collision. The corpus
contains identical visuals with different collision and different visuals with
identical collision. Classification: **B — shared arcade descriptor,
independent fields/products**. Build 0422 matched 0419 with zero differences in
the complete collision map.

## KF-094 — Plane-B directional columns need only 32 resident-row emissions after one visual-record lookup

Status: ACCEPTED. Tighe verified Build 0423 gameplay and visuals on real
Genesis with no new defect observed.
Confidence: CONFIRMED (accepted-0422 semantic model, exhaustive generated-record
verifier, matched-state MAME differential, focused total-cycle measurement).
Applicability: Plane-B visual row and directional-column producers.

After the retained arcade state selects the live Plane-B descriptor, its
attribute conversion and copied-maincpu tile-block pointer are invariant. A
generated six-byte visual-only record stores those two products and contains no
collision. Descriptor/group choice, subcolumn, scroll, ring position,
scene/package state, tile residency, and final name word remain dynamic.

The accepted 0422 directional path probed 64 logical rows and called the generic
producer 64 times so that it could reject half as nonresident. Build 0423 starts
at the live visible top and directly emits the 32 resident rows: helper calls
64->0, raw tile-block reads 64->32, runtime attribute conversions 32->0, while
the 32 dynamic package/residency lookups remain. All 16 subcolumns, all 64 ring
alignments, descriptor boundaries, and dynamic-context semantics verify exact.
Matched 0422/0423 Plane A, Plane B, and collision maps differ by zero words.

Focused MAME timing over 66 matched calls fell from median 64,578 to 12,486
cycles (-52,092, -80.683%). The three-trial rope route improved from 879 to 858
frames (-2.389%). Background optimization is not closed: Plane-A selector 0
still repeats descriptor selection within a proven four-row vertical segment.
See `docs/design/Cody_build0423_plane_b_native_optimization.md`.

## KF-095 — Selector-0 four-row vertical segments share descriptor discovery, not visual/collision identity

Status: ACCEPTED. Tighe verified Build 0424 gameplay and visuals on real
Genesis with no new defect observed.
Confidence: CONFIRMED (source contract, exhaustive runtime-selection verifier,
matched-state differential, exact MAME cycle bracket). Applicability: Plane-A
selector-0 entering-column production.

The four rows in one aligned selector-0 segment share the same live row-group
source pointer, fixed entering column/source reference, descriptor address,
relocation/validation, native metatile record, and descriptor attribute. Their
record subcells, visual tile identities, collision values/destinations,
residency lookups, physical projection, and final names remain independent.
Build 0424 therefore reduces semantic descriptor/record discovery 4→1 per
valid segment (64→16 maximum per event) without repeating Build 0421's rejected
horizontal grouping.

Runtime equivalence passes 163,840 coordinate/front/wrap/rebase cases and
934,928 descriptor/subcell/context cases. Matched 0423/0424 Plane A, Plane B,
and full collision ring differ by zero words. The selector-0 median falls from
112,090 to 49,918 cycles (-62,172 / -55.466%); the deterministic rope route
falls 858→817 frames (-4.779%). Background work is not closed because the
separate selector-1/2 path still repeats the same class of descriptor/record
discovery per row. See
`docs/design/Cody_build0424_plane_a_selector0_segment_hoist.md`.

## KF-096 — Selector-1/2 four-column sharing is safe except at the live ring-front seam

Status: IMPLEMENTED; REAL-GENESIS VALIDATION REQUIRED.
Confidence: CONFIRMED (source contract, exhaustive runtime-selection verifier,
matched-state differential, exact controlled MAME cycle bracket). Applicability:
Plane-A selector-1/2 fixed-row production.

Selector 1/2 emits one fixed logical row across sixteen aligned four-column
blocks. Each block shares descriptor/native-record discovery, but the one block
that straddles the live horizontal ring front can contain two descriptor
revolutions and must retain accepted per-cell resolution. Build 0425 therefore
uses 15 shared lookups plus four seam-fallback lookups (64→19), not an unsafe
unconditional 64→16. Collision remains 64 independent writes; visual reads,
dynamic residency, and Plane-A staging remain resident-only.

The verifier passes 655,360 selection cases, 1,869,856 output cases, and all
4,096 row/top residency placements. Matched 0424/0425 Plane A, Plane B, and the
full collision ring differ by zero words. Fifty controlled matched invocations
reduce median selector cost 122,672→33,984 cycles (-72.297%); the natural rope
route remains 817 frames because it does not execute this hook. This closes the
currently identified material background optimization phase; remaining work is
dynamic/bounded. See
`docs/design/Cody_build0425_plane_a_selector12_segment_hoist.md`.

## KF-097 — Player facing is retained across R1-S3→R2-S1; no new-round force-right reset

- **Status:** ACTIVE
- **Confidence:** CONFIRMED (Tighe human ORIGINAL ARCADE LEFT/RIGHT controls; matching Build-0573 Genesis traces; original/native compositor source)
- **Applicability:** GLOBAL player-facing lifecycle; Build 0573 comparison explicitly verified
- **Rediscovery Hazard:** HIGH
- **Addresses:** authoritative facing `A5+$1114` = original arcade `$0010D114` / Genesis WRAM `$00FF1114`; original compositor readers `$0544AA/$0544E6/$054512`; native `native_player_frame_try` and `native_player_secondary_frame` in `apps/rastan-direct/src/pc090oj_hooks.s`
- **Source Documents:** `docs/design/Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0142_round_transition_player_facing_reset.md`; `docs/design/Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0144_round_transition_facing_oracle_resolution.md`; `states/traces/promt0142_arcade_left_human/`; `states/traces/promt0142_arcade_right_human/`
- **Related Issues:** CLOSED-043
- **Last verified:** 2026-11-16 (ORIGINAL ARCADE assisted R1-S3 human controls; Genesis Build 0573)

**Finding.** Original arcade retains the player's final facing across the R1-S3 boss-to-R2-S1 transition: LEFT finishes and enters R2-S1 with `$1114=$0002`; RIGHT finishes and enters with `$1114=$0003`. Build 0573 exhibits the same value preservation. The native player compositors read retained `$1114` directly and derive the generated orientation/SAT HFlip from it; no independent Genesis facing cache was identified.

**Use as prior.** Treat facing carry-over at new-round entry as arcade-accurate. Do not introduce a force-right write, SAT/HFlip workaround, READY/scene/round special case, or independent facing cache. The stock `$F7` R1-S3 selector and invincibility used by the arcade captures are test conveniences; input, final blow, facing, boss completion, and transition remained human/original-game controlled.

## KF-098 — Synthetic logical tile IDs can alias immutable frontend ROM sources

Status ACTIVE. Confidence CONFIRMED by compiler records, numbered ROM bytes and matched Genesis NTSC MAME captures. Applies to shared PC080SN pattern source storage.

Build 0586 used R3-S1 synthetic logical codes `$2235..$2488` as physical ROM source IDs, overwriting 596 slots in a shared region. The title preload still names 443 of those original source codes. At throne cell 787 the existing loader read code `$243E` into slot `$22E`. The name, attributes, SAT and CRAM matched 0585 while the payload differed. Build 0587 restores the original source range and resolves the R3 synthetic logical ID to an independent physical upload code. All 84 changed Plane B cells in the matched title frame use the restored payloads. Preserve logical identity for map and slot continuity. Check physical source codes, loader offsets and ROM bytes independently when adding authored variants. [Evidence](docs/design/Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0291_test_3_0_graphics_regression.md).

## KF-099 — R3-S1 checkpoint section requests and loaded backing records are different fields

Status ACTIVE. Confidence CONFIRMED by original 68000 control flow, numbered ROM graphics and matched Genesis NTSC MAME captures.

Arcade `$03A7DA` stores the live cursor in A5+`$1242` during a death path. `$050248` looks the requested section up in `$05073A` before rebuilding the ring. For example, section 51 restores backing seed 50 and section 53 restores seed 52. Build 0587 required the request to equal 46 when gating the R3-S1 authored cave CRAM and sprite palette route. The controlled checkpoint repro selected the correct original seed while native presentation lost the Test 3.0 owner. The following active package must preserve each still-reachable backing identity, even when the live cursor is one ahead after a fill. Builds 0588–0590 repair the bounded path and the matched section-53 sample verifies its native graphics, CRAM and retained identities. Later regions and natural repeated death remain separate acceptance work. [Evidence](docs/design/Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0292_progressive_terrain_sprite_checkpoint_integration.md).

## KF-100 — R3-S1 full checkpoint seeds require final-camera Plane B products

Status ACTIVE. Confidence CONFIRMED by original source descriptor traversal, matched Genesis NTSC MAME section requests, native names and actual VRAM.

Build 0590 lacked final-camera Plane B products for R3-S1 intermediate seeds. A successful tile upload and correct package identity do not establish a complete name-table restore. Fresh seeds 50 and 57 require descriptors 120–123 and 134–137 respectively. Original full fill publishes all 64 columns. Its walker then points at the next descriptor, which does not own column 0. Build 0591 restores all 2,048 actual B names at both seeds, versus 1,968 and 1,787 missing cells in the baseline. Seed 52 remains a distinct package-residency case. [Evidence](docs/design/Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0293_vram_residency_dynamic_graphics_and_palette_corrections.md).

## KF-101 — R3-S1 Plane B residency follows the background publication frontier

Status ACTIVE. Confidence CONFIRMED for the cave-to-masonry seam by original arcade code, exact-pattern capacity checks and matched original arcade and Genesis NTSC MAME captures.

On Build 0591 the Plane A backing record selected Plane B's residency early. The outgoing cave identities remained reachable in the independent B ring and disappeared when native names lost their slot mapping. Original arcade `$055AD6/$055B3C/$055C4A` advances A5+`$10FC/$10F6` independently of Plane A. An accepted horizontal reversal changes B scroll while retaining the frontier. Build 0593 keeps the cave package through the incoming background frontier, uses mixed packages for descriptors 128–131 keyed by B's logical top, then hands off to the existing exterior package. Seventeen packages cover all 24 seam windows within 854 slots. The separate final-camera product for original seed 52 restores descriptors 124–127. Six controlled MAME captures match all 2,048 names and referenced pattern bytes at each sample. This evidence covers graphics residency through the seam. Natural gameplay and hardware acceptance remain OPEN-017. [Evidence](docs/design/Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0296_r3s1_plane_b_residency.md).

## KF-102 — R3-S1 exterior CRAM handoff is inside the both-hidden camera aperture

Status ACTIVE. Confidence CONFIRMED for the authored 55–56 transition by the original frontier audit, Test 3.0 profile and paired MAME samples. Build 0593 dropped authored masonry CRAM at cursor 56, before the outgoing bank-2 ownership interval ended. Build 0594 uses the staged A camera at X=176 relative to that record, with the next publication column disambiguating the wrap. Reverse scroll restores masonry L2 while the frontier remains advanced. L3 stays with masonry/fire and the retained arcade `$059DE8` still supplies the original held sunset row. The bank-9 pen permutation can be applied to the immutable CRAM words offline, preserving exact displayed colors and 0296 B pattern residency. The existing A overlap package retains the outgoing identities, and its vertical split treats the frontier column as still unwritten. [Evidence](docs/design/Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0297_build0594_masonry_exterior.md).

## KF-103 — R3-S1 CRAM source transitions can publish stale WRAM sprite lines without an arcade dirty event

Status ACTIVE. Confidence CONFIRMED by source, Build 0594 VDP command and data traces, and paired arcade and Genesis NTSC MAME comparisons with Build 0596. Related issue OPEN-017.

At the late R3-S1 boundary Build 0594 switched to WRAM at `$FF60A6`. The source change itself armed a full CRAM DMA to `$C0000080`. Its sprite-line restore had already skipped the WRAM copy because the old dirty flag was clear. The output contained stale L0 white `$0EEE` and L1 red `$000E` entries. The next original bank-`$09` sunset update at row 7 armed the ordinary dirty path and restored both lines. Build 0596 selects the approved late ROM rows at the known fire-retirement frontier and also restores L0/L1 before a ROM-to-WRAM source-change DMA. The VDP destination encoding remains the correct full CRAM transfer. [Evidence](docs/design/Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0298_build0596_late_exterior.md).

## KF-104 — R3-S1 fortress background requires independent, palette-qualified native names

Status ACTIVE. Confidence CONFIRMED by original arcade source, approved Test 3.0 bindings, and paired arcade and Genesis NTSC MAME captures. Related issue OPEN-017.

Build 0596 used legacy A record-61 payloads and colors and treated returning B bank-$0A cave as legacy L2. Build 0598 stages the approved fortress L3 at cursor 60 next column 55, retains sunset L2, and changes B residency using independent descriptor 145. The bounded package retains 116 sunset patterns and adds 725 cave patterns in the existing 854 slots. The active A map also owns raw code $09A7, so the compiler gives B's returning descriptor final native slots rather than looking up these palette-qualified patterns through the shared code map. The terminal live cursor 62 retains R3-S1 ownership until actual scene initialization. Paired MAME checks cover forward, reverse, vertical and seed-52 cases. [Evidence](docs/design/Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0299_build0598_fortress_terrain.md).

### KF-104 follow-up — Build 0598 Plane B raw-code leak

A word-sized attribute load left D7's native-slot tag inherited on 12 ordinary columns in a traced section-53 traversal. Those columns bypassed slot translation and read raw arcade codes as Genesis indices. At descriptor 134 the resulting name $55A0 selected sprite VRAM at $B400 despite the terrain DMA remaining within its own allocation. Build 0599 initializes D7 before the descriptor load and still sets the native-slot tag for descriptor 145. At five exterior checkpoints all 2,048 names match 0596, and the nine prior fortress requirements remain governed by KF-104. [Evidence](docs/design/Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0300_build0599_exterior_plane_b.md).

## KF-105 — R3-S1 swinging rope requires two encounter-owned marker references

Status ACTIVE. Confidence CONFIRMED by mapped source operands and paired original arcade and Genesis NTSC MAME. Related issue OPEN-017.

Backing segment 55 uses the retained encounter to create base-$00F4 state $20 in A5+$0348. The pointer produced at $04B148 and marker write at $04B152 must address the same collision-map cell A5+$3302. In 0599 they address arcade $10F302 and the existing marker test retires the rope before it can swing. The preceding $0266/$46 actor in A5+$0448 supplies its anchor; its paired $04B100/$04B10A references must reach A5+$3B70. Rebase these operands together. A rope-only fix can sustain the actor with the wrong anchor. Build 0601 uses the existing lane and SAT publication after restoring both pairs. [Evidence](docs/design/Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0301_build0601_r3s1_swinging_rope.md).

## KF-106 — R3-S1 firepit rock position frames retain the $F7 PC090OJ pieces

Status ACTIVE. Confidence CONFIRMED by original arcade disassembly, source SAT captures and Genesis NTSC hardware SAT readback. Related issue OPEN-017.

Round-3 mode-0 base-$09EA state-$15 rocks at markers $6E–$70 publish $F7 then $F6. The $F6 position-only program at $03C636 retains the four slots from $F7 in bank $3C. Using $F5 as their graphics predecessor loses the intended rocks even with correct activation and moving collision. Build 0602 selects an offline $F7-seeded subframe bank for this semantic family and leaves other $F6 consumers on their existing path. [Evidence](docs/design/Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0302_build0602_firepit_rock_platforms.md).


## KF-107 — R3-S1 falling water is the PC090OJ base-$01FC marker pair

- **Status:** ACTIVE
- **Confidence:** CONFIRMED by original arcade code and paired Original Arcade and Genesis NTSC MAME attribute and palette reads
- **Applicability:** GLOBAL (original arcade R3-S1; fallback observation specific to Build 0607)
- **Rediscovery Hazard:** NORMAL
- **Addresses:** original arcade PC $0465B2/$046790, $0418A2, $04396A, $03C4D2. Arcade HW $D00000 object RAM and bank-$3F palette $2007E0.
- **Source Documents:** docs/design/Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0314_r3s1_sprite_mapping_coverage.md
- **Related Issues:** OPEN-006
- **Last verified:** 2026-12-10 (Build 0607)

**Finding.** Backing record 49 markers $4B/$57 materialize A5+$0488 and A5+$0448. State $19 publishes base $01FC through compositor 0 and bank $3F. Selectors $8A/$8C update positions using graphics from $89/$8B. At cursor 50 the native SAT publishes the same eight visible water pieces as the original arcade. Build 0607 uses L3 fallback for this unbound family.

**Use as prior.** Qualify the moving stream with PC090OJ bank $3F and the state-$19 selectors. The pool and terrain waterfall have their own PC080SN palette data. Earlier R1-S2 stream claims remain outside this evidence.


## KF-108 — Shared template bytes can serve different scripted record types

- **Status:** ACTIVE
- **Confidence:** CONFIRMED by original 68000 control flow and ROM table bytes
- **Applicability:** GLOBAL (original arcade program)
- **Rediscovery Hazard:** NORMAL
- **Addresses:** arcade PCs $045B3A–$045B54, $04BBCA–$04BBEC, $04BA56–$04BAB0. Original ROM table $045592–$045642.
- **Source Documents:** docs/design/Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0316_gamewide_actor_route_census.md
- **Related Issues:** OPEN-006
- **Last verified:** 2026-12-11 (original arcade ROM, Build 0607 workspace)

**Finding.** Round 2 writes type $12 and compositor 1 into the slot that carries type $0A in other rounds. Type $12 uses base $0400. The $04BBCA tail reached from R2 and R5 installs type $1C, base $0547, compositor 1. R5 also sets type $1D, base $0D5F, through $04BA8E. Types $0D and $1D read identical eight-byte template payloads.

**Use as prior.** Qualify these identities by constructor and record type before joining graphics, palette or appearance. A shared template base can identify reusable graphics while the spawn conditions and live state remain distinct.


## KF-109 — Later scripted variants require caller and marker context

- **Status:** ACTIVE
- **Confidence:** CONFIRMED by original 68000 branches and ROM tables
- **Applicability:** GLOBAL (original arcade)
- **Rediscovery Hazard:** HIGH
- **Addresses:** original arcade PCs $04510A, $04C6A4, $04C3BE, $04C440/$04C4EA/$04C610, $046790/$045248, $04145A, $043636 and $03F042.
- **Source Documents:** docs/design/Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0318_scripted_actor_route_resolution.md
- **Related Issues:** OPEN-006
- **Last verified:** 2026-12-11 (Build 0607 workspace)

**Finding.** Round 6 dispatch reaches $04C3BE and has three direct type-$09 Flying Demon creation routes. The $0D06 constructor seeds its hunter at Y=$0180. A matching marker materializes state $22; retained marker equality continues the pose cycle. The marker-$79 publisher tests unsigned actor +$34 before choosing visible publication or parked slots.

**Use as prior.** Treat this wrapper and marker evidence as canonical unless contradicted by explicit source or runtime evidence. The older 0188 R6 absence statement is superseded. Stored marker hits show where a match is possible; the live ring, actor lifetime and publisher still gate visibility.
