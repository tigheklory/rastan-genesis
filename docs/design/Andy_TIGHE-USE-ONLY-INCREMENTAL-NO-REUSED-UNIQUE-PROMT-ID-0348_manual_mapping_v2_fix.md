# Manual mapping on v2 profiles — TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0348

**Agent:** Andy · **Classification:** INFRASTRUCTURE (offline editor bug fix) · **Editor:** v0.19.0 → v0.19.1 · **Build produced:** NO

## Defect (reproduced)

The case: Test 3.0 → R1-S2 → Falling water $01FC → scope "R1-S2 only" → bank $4F pen i4 (#318484) → L1:14,
which already holds colour `0x0640`.

On an unfixed v0.19.0 in a disposable copy, a click **and** a drag both raised: "Automatic palette operations are
disabled for palette-profile/v2 profiles (minimum release)…". No mapping was written. The 0343 spike-plate body
and an existing sprite, the R1 green sword knight, failed the same way. Evidence: the first run of
`verify_manual_mapping_v2_0348.py`, 8/14.

## Root cause (confirmed)

Every manual destination handler in `app.js` funnels into `mapWithAuto(line, index)`:
- the palette-entry click (`s.onclick`);
- the source-pen drop (`s.ondrop`);
- the protected Line-2 reuse click.

Its first statement was `if(v2AutoBlocked())return;`, the 0287 guard. That guard was meant for automatic
operations. The only automatic step inside `mapWithAuto` is creating a colour (`bestCramFor`) on an **empty**
entry, but the guard sat at the top, so every manual map on any v2 profile was rejected.

The scope-aware manual core, `mapSrcToTarget()`, was reachable only through the "Map … →" button, after picking a
target in the properties panel.

## Corrected execution path

Click or drop onto entry *(line, index)* → `mapWithAuto`:
1. If the stage uses the Test 3.0 workspace (`progStageBlocked`), stop. This is unchanged.
2. **On v2, for a non-protected line:**
   - index 0 → refused (transparent entry);
   - empty entry (`effCramAt == null`) → `v2AutoBlocked()`. Creating a colour stays an automatic operation and is
     still blocked;
   - otherwise → `TGT = {line, index}` → `mapSrcToTarget(true)`, the shared manual path.
3. Protected Line 2 keeps its existing reuse-only branch: an existing Layer-B colour can be reused, an empty entry
   is refused, and no colour is ever written.
4. Non-v2 profiles behave exactly as before.

`mapSrcToTarget(manualOnly)`:
- It respects the selected scope. `UM()` is either the game-wide root or the stage-only copy-on-write view.
- It keeps every existing check: protected lines, the stage-only rule that a target must already have a colour,
  in-family distinctness, and must-stay-distinct pairs.
- `manualOnly` skips the game-wide "fill an empty base word" step, so mapping never modifies a palette word.

**Save-parity check (new, stage-only scope).** The first stage-only edit copies the family's inherited game-wide
mapping. If that copy breaks the v2 stage-only rules Save enforces, the edit is refused before anything is
written. The rules come from `profile_resolution.py` and require:
- Lines 0/1/3 only;
- no opaque pen on entry 0;
- every target entry already has a colour;
- no two pens share an entry.

Without this check, the R1 knight case (whose game-wide mapping shares L0:5 and sends pen 12 to entry 0) produced
an edit that Save then rejected.

The fix is in the shared mechanism, not specific to the falling water. Undo/Redo use the existing `pushUndo`,
which runs only after all checks pass.

## Verification (real browser, disposable Test 3.0 copy)

`tools/graphics_editor/verify_manual_mapping_v2_0348.py`: **15/15**. Evidence is in
`analysis/graphics_optimizer/manual_mapping_v2_0348/`.

- **Exact case, click:** i4 → L1:14, stage-only `index_map {4: 14}` on Line 1. There is no alert. The Genesis
  preview requests L1:14's colour, and the table row reads `i4 #318484 L1:14 0x0640`.
- **Palette words:** every line and every context template is unchanged. L1:14 stays `0x0640`.
- **Undo / Redo** both pass.
- **Exact case, drag** onto L1:14 gives the same result.
- **Guards:**
  - Index 0 is refused.
  - The empty-entry and empty-protected-entry refusals are coded, but R1-S2 has no such entries to test.
  - The knight's unsaveable stage-only edit is refused with nothing changed.
- **Other sprites:**
  - The 0343 spike-plate body maps stage-only.
  - The existing green sword knight maps game-wide through the same click path, with palette words unchanged.
- **Save → Reload:** the mappings persist and the saved profile passes the shared v2 validation.
- **Unrelated data:** game-wide mappings, palette lines, other context entries and the Test 3.0 progressive block
  are unchanged.
- **Production files:** profiles, the palette registry, the workload manifest and the census are byte-identical.

Regression results are in the AGENTS_LOG entry.

## Scope kept

The change is the editor's manual mapping path only. Nothing else changed:
- no colours chosen and no automatic operations changed;
- production profiles untouched;
- R3-S1 decisions, R1/R2 mappings, Layer B, producers, audio and runtime untouched;
- no ROM build.

The verifiers' version lists accept v0.19.1.
