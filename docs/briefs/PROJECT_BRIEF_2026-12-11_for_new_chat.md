# Rastan Genesis — Project Brief for a New Prompt-Authoring Chat (2026-12-11)

## What the project is
- Rastan Genesis is a **hardware-level translation** of the original Taito Rastan arcade program (68000) to the **USA/NTSC Sega Genesis**. It is not a remake.
- The arcade program stays authoritative for gameplay, state, timing and semantics. Only arcade-chip execution is replaced with native Genesis VDP/SAT/CRAM realization:
  - PC090OJ (sprites);
  - PC080SN (tile planes).
- Target shape: arcade semantic decision → mapping/piece selection → native Genesis sprite/plane production → staged SAT/Plane data → existing VBlank commit.
- Never accept emulated chip records that are scanned and decoded afterwards.
- Repo: `/home/tighe/projects/rastan-genesis`, branch `rastan-direct-proposal`. The current era is assembly in `apps/rastan-direct` (the old SGDK/C era in `apps/rastan` is obsolete).
- Authority docs: `CLAUDE.md`, `RULES.md`, `ARCHITECTURE.md`, `AGENTS.md`, `OPEN_ISSUES.md`, `CLOSED_ISSUES.md`, `KNOWN_FINDINGS.md`, `AGENTS_LOG.md`.

## People and agents
- **Tighe**: owner. Evaluates every build and makes all decisions.
- **Chad (ChatGPT)**: authors the task prompts.
- **Andy** and **Cody**: Claude Code agents with overlapping capabilities. Tighe assigns work by need and usage.
  - Andy is strongest at architecture and tooling.
  - Cody is strongest at Ghidra/static provenance and runtime verification.
- **Current ownership split:**
  - Andy exclusively owns the Palette Composer, the Actor Bestiary and their tools.
  - Cody owns an independent arcade PC090OJ actor census (0320), recorded in AGENTS.md. Andy must not read or modify Cody's 0320 inventory, and Cody's generator does not read Andy's Bestiary or the shared workload manifest.

## Prompt conventions
- Every prompt carries a unique incrementing ID: `TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-NNNN`.
  - The last one used is **0321**, so the next new prompt should be **0322** or later. Never reuse an ID.
  - Agents repeat the ID at the start and end of their response.
- Each task produces:
  - a design note `docs/design/<Agent>_<ID>_<topic>.md`;
  - an AGENTS_LOG entry;
  - issue-ledger updates only when an issue's status actually changes.
- Standing restrictions, unless the prompt explicitly authorizes otherwise:
  - no push;
  - no commit unless asked;
  - no ROM build in tooling-only tasks;
  - no production palette changes.
- Every tooling change starts with a timestamped, checksum-verified backup and is tested on a disposable copy.
- If a prompt asks an agent to break RULES (e.g. skip build numbering), the agent stops and asks Tighe.

## Hard rules (from CLAUDE.md)
- **Build numbers:** every build gets the next sequential number, pass or fail, and is preserved. Agents never delete a numbered build. A failing gate means label the build and keep it.
- **Producer retirement:** never retire a legacy producer until every live consumer has a proven native owner. No `rts`/NOP stubbing; that is deletion of behaviour, and Build 0267 caused a regression this way.
- **Patch size:** there is no equal-length patch constraint. Variable-length replacements use `shift_replacements` and shift-table reflow (`tools/translation/shift_table_patcher.py`). "Won't fit" is not a blocker.
- **Addresses:** `build/rastan-direct/address_map.json` is the authority for arcade↔Genesis PC claims. Never use blind +0x200 arithmetic.
- **Analysis order:** Ghidra first, using the existing project `tools/ghidra/rastan_project/` and its exports. Use arcade MAME only for dynamic facts and Genesis MAME (NTSC `genesis` machine, never PAL `megadriv`) for validation. Label every MAME claim:
  - ORIGINAL ARCADE MAME;
  - GENESIS NTSC MAME.
- **Reuse existing tooling:** `tools/mame/*`, `tools/translation/*`, Ghidra exports. Don't reinvent coin/start inputs (keys 5 and 1).
- **Palettes:** `specs/palette_decisions.json` is the **only** palette-decision registry. Statuses are `proven`, `decided`, `provisional` and `unknown`. Reports cite decision IDs and never duplicate the mappings.
- **Efficiency:** paid usage is real money. Avoid repeated STOPs, rediscovery and tiny partial changes.

## Build state
- The latest numbered ROM is **Build 0607** (counter 607). It came from Cody's 0310 native R3-S1 sprite mappings, and all gates passed.
- `dist/rastan-direct/rastan_direct_video_test_build_0607.bin` is 3,919,544 bytes, SHA-256 `beaf0a9e…f3aa`.
- Production palettes build from the `EDITOR_PALETTE_PROFILE_ID ?= Test_3_0` profile in `analysis/graphics_optimizer/editor_policy/Test_3_0.json`. Saved Test 3.0 edits feed the next numbered build.
- Performance canary: the R1 invincible rope race takes 785 frames on 0607.
- Gameplay status, broadly:
  - Round 1 is native.
  - The native R2 Plane-A is integrated; R2 palette work is partly provisional.
  - R3-S1 is the first fully progressive Test 3.0 scene, with native sprite mappings in 0607.
  - Rounds 3–6 remain largely to do.
  - Audio: the native architecture is in progress (OPEN-039; the Audio Composer exists).

## Palette Composer (Andy-owned editor), now v0.11.0
- Location: `tools/graphics_editor/` (`server.py`, `app.js`, `workspace.js`). Run it with `tools/graphics_editor/run.sh 8770`; it serves http://localhost:8770.
- Recent history:

| Prompt | Version | Change |
|---|---|---|
| 0311 | v0.6.0 | UI pass |
| 0312 | v0.7.0 | Unified Stage/Area workspace |
| 0313 | v0.8.0 | Family-level sprite authoring. Scopes: Entire game, R3-S1, piece exception. |
| 0315 | v0.9.0 | Add the 25 unmapped R3-S1 families. Inherit (decided) or closest-colour (provisional until Approve). |
| 0317 | v0.10.0 | Stage → Position(record) navigation. Records resolve from the real scroll progression in `stage_positions.py`. Fixed grey terrain and stale palettes. |
| 0321 | v0.11.0 | The 17 gameplay reward kinds are now 17 individual sprite objects (`object:item.reward.kindNN`). Previously they appeared as 17 "frames" of one object. See below. |

- 0321 details:
  - Names are "Gameplay Reward Kind NN".
  - Tighe aliases: Kind 01 = Blue Crystal, Kind 03 = Orange Crystal. Other names are not established.
  - Kinds 1–11 are mapped and 12–17 are unmapped.
- Backups live in `/home/tighe/rastan-backups/palette_composer_<ID>_pre_<timestamp>/`. The newest is 0321's.
- Verifiers live in `tools/graphics_editor/verify_*.py` and are browser-driven, running on a disposable policy copy. Evidence goes to `analysis/graphics_optimizer/palette_composer_*_<ID>/`.

## Bestiary
- `docs/design/rastan_actor_bestiary.html`, generated by `tools/graphics_optimizer/build_bestiary.py` from one joined model (`joined_model.py` over the workload manifest).
- It is a living status report: regenerate it after actor work and never fabricate entries to make it look complete.

## Known limitations and next candidates
- **R3-S1 sprite lines:** R3-S1 sprites only have the inherited Lines 0/1. Families like Falling water need a Cody L2/L3 sprite-ownership contract, or new L0/L1 colours.
- **Sprite scopes:** per-round and per-area sprite scopes need a Cody producer contract.
- **Record resolution:** automatic record resolution exists only for R3-S1, the only progressive scene so far.
- **Reward kinds:** names for kinds 02 and 04–17 are not established, and kinds 12–17 have no palette mapping.
- **`verify_0091_handoff` HZ1:** this check (R1-S2 $09EA spikes) fails, and it did so before 0321. The spike/falling-water sources remain unresolved in source.
- **`palette_decisions.json` fingerprint:** a stale provenance fingerprint makes round-trip check 17 fail. This is pre-existing.
- **Open issues:** **OPEN-006** (sprite/high-bank palette mapping) remains open. The full list is in `OPEN_ISSUES.md`, including OPEN-024 (PC090OJ incomplete), OPEN-033/034/035 (death/continue/attract lifecycle), OPEN-039 (audio) and OPEN-040/041/042.

## Recent prompt sequence (for continuity)

| Prompt | Agent | Result |
|---|---|---|
| 0310 | Cody | Build 0607 |
| 0311 | Andy | UI |
| 0312 | Andy | Workspace |
| 0313 | Andy | Family authoring |
| 0314 | Cody | R3-S1 mapping coverage |
| 0315 | Andy | Unmapped families |
| 0316 | Cody | Game-wide actor route census |
| 0317 | Andy | Stage/Position navigation |
| 0318 | Cody | Scripted actor routes |
| 0320 | Cody | Independent PC090OJ census |
| 0321 | Andy | Reward identities |

None of these were pushed. The repo has a large uncommitted worktree on `rastan-direct-proposal`. The last commit is "Build 606".
