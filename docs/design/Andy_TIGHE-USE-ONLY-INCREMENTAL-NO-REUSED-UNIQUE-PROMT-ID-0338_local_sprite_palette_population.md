# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0338 — Automatic colour population for stage-local sprite family mappings

Agent: Andy · Type: focused Palette Composer implementation (offline editor) · Classification: INFRASTRUCTURE
Editor: v0.13.0 → **v0.14.0** · Profile baseline: Test 3.0 (disposable copies only) · Date: 2026-12-12

## Summary

At the "R3-S2 only" scope (from PROMT-ID-0333), a sprite family can now be populated automatically:

- **Derive family colours → Line N**
- **Auto-fill (best line)**

The operation does the following:

1. Quantizes the family's own arcade colours to legal Genesis CRAM. Distinct colours stay distinct and shade order is kept.
2. Reuses identical colours already on the line.
3. Writes the remaining colours only into entries that the consumer accounting proves free in R3-S2.
4. Keeps the arcade pen index where possible.
5. Creates one stage-local mapping that every frame, facing and piece of the family uses.

Everything is shown as one proposal before it is applied: the lines compared, before/after swatches, the mapping table, consumer accounting and a proposed Genesis preview. Apply is one Undo step.

If a family does not fit, the proposal shows the protected entries and the colours still left over, and nothing changes. The result stays **authored, pending native producer support**.

## Phase 0

**Read:**
- the RULES / ARCHITECTURE / CLAUDE / AGENTS / NATIVE_REPLACEMENT_POLICY set, as for 0326/0333;
- KNOWN_FINDINGS: the preamble, KF index and the Deferred Candidates Appendix (DEF-001…005);
- OPEN_ISSUES and CLOSED_ISSUES;
- AGENTS_LOG entries since 0326 (Andy 0326 and 0333; Cody 0332, 0334, 0336 and 0337 by their headers only).

**Relevance and confidence:**
- No KF covers offline editor authoring.
- KF-043 and KF-046 (sprite bank → CRAM-line routing) and KF-103 (R3-S1 stale sprite lines) are CONFIRMED runtime facts. They are not touched here, because no producer or ROM changed.
- No CONFIRMED or STRONG finding is contradicted.
- The deferred findings are not used as priors.

**Rediscovery hazard:**
- R3-S2 has no authored Layer-A mappings in Test 3.0, and it is not a PC080SN producer scene. The producer scenes are R1 (phase), R1-S2, R1-S3, R2-S1, R2-S2 and R2-S3.
- R2-S2 has its own authored Line 3. Don't assume stages share the root Line 3.

**Prerequisite 0335 — not on disk.** There is no PROMT-ID-0335 design doc, AGENTS_LOG entry, code or verifier in the repo. The consumer accounting used here is therefore the existing authority:

- the PROMT-ID-0158 joined model's per-subround appearance legality (`joined_model.legality`, the same data behind `occupancy` / `line_release`);
- the PROMT-ID-0326 legacy reader rule (a stage's own Layer-A mappings).

These are combined into an entry-level accounting, `local_sprite_population.consumer_accounting`. This is reported rather than treated as a STOP: it is not an architectural or finding contradiction.

**Palette registry:**
- No decision in `specs/palette_decisions.json` names R3-S2 or the R3 knight.
- `PAL-PC090OJ-R1S2-GREEN-SWORD-KNIGHT-001` (R1-S2 knight) is unchanged.
- The registry is byte-identical (sha `90b48399…`).

## Backup

`/home/tighe/rastan-backups/palette_composer_0338_pre_20261212_192415/` contains:

- `palette_composer_v0130.tar.gz`: the editor, editor_policy, the palette registry and the PC080SN compiler;
- `git_head.txt`, `git_status_at_backup.txt`, `uncommitted_editor_diff.patch`, `live_profile_sha256_at_backup.txt` and `RESTORE.md`.

`sha256sum -c SHA256SUMS.txt` passed. A scratch extract was `diff -rq` identical to the live editor and editor_policy (EXTRACT_MATCH).

## Root cause (confirmed)

PROMT-ID-0333 deliberately disabled Derive and Auto-fill at the stage scope. The stage-local mapping could only reuse existing colours (`mapClosestExisting`), and the game-scope `autoFill` / `deriveSpritePalette` are blocked for v2 profiles (`v2AutoBlocked`). Those game-scope functions also:

- write to the root lines;
- have no per-stage consumer accounting;
- "own the line": `deriveSpritePalette` clears entries 1–15.

They therefore could not be reused at a stage scope without overwriting other consumers.

## Implementation

### `local_sprite_population.py` (new, offline planner)

**`consumer_accounting(profile, ctx, line, exclude_key)`** classifies every entry of the line in the stage context.

Sprite readers are all effective sprite mappings at the stage: game mappings plus the stage's own local overrides, resolved through `profile_resolution.legacy_effective`. Each reader is classified with the joined model's appearance legality for the subround:

| Reader | Treatment |
|---|---|
| Rastan / carried weapons (`object:player.`, `object:weapon.`, `usage:rastan_*`) | protected: persistent player colours |
| PROVEN_APPEARS / CONDITIONAL_PROVEN | protected: applicable sprite consumer |
| UNRESOLVED, NO_SCHEDULE, or not governed by the manifest | protected: unresolved consumer |
| PROVEN_ABSENT | not a consumer in this stage, so its entry may be reclaimed |

Other protected entries:
- **Terrain:** the stage's own Layer-A mappings (`context_policies[stage].plane_usage_palette_mappings`, the 0326 rule).
- **Animated entries**, plus entry 0 (transparent/backdrop).
- **Line 2** is never a destination.

An entry is **available** only if it is empty, or if every reader is proven absent from the stage. The family being populated is excluded, so its own previous entries are released to it.

**`quantize_family`:**
- uses nearest CIEDE2000 legal CRAM, distinct per pen (no merging);
- processes pens in Lab-L* order and rejects any candidate that would make a lighter arcade pen darker on Genesis;
- reports any inversion it cannot avoid (none for the tested families).

**Placement** reuses `scene_line_authoring.place_banks`, the 0326 Derive algorithm:
1. exact reuse of an identical existing colour (word unchanged, so other readers are unaffected);
2. otherwise the original pen index if it is available;
3. otherwise the lowest available entry.

Placement is all or nothing.

**Result:**
- colours go to `context_policies[stage].tpl[line]`, the stage's own palette;
- the mapping `context_policies[stage].usage_palette_mappings[key] = {line, index_map, status: authored_pending_native_producer}` is written;
- the profile is validated with `validate_v2` and checked with the production PC080SN consumer (`producer_check`).

**Auto-fill** plans Lines 0, 1 and 3 and picks a line that fits, with the fewest new colours and then the smallest mean ΔE. All candidates are listed.

### `server.py`

- `POST /api/local_sprite/plan` builds the family's colours as the union of `used_colors` over every frame of the family (one map key). It refuses a family whose pen has different arcade colours in different frames, and non-authorable families. It returns one proposal and never writes a profile.
- Explicit `/local_population.js` route. The generic `.js` route serves app.js.

### Client changes

**`local_population.js`** (new): proposal panel, Apply (one `pushUndo`, then the planned profile; token-checked against profile, revision, stage, family and line) and Cancel.

**`app.js`:**
- At the stage scope, Auto-fill Object, Recommend Line and Derive Palette → Line N call the planner.
- The scope bar gains **Derive family colours → Line 0/1/3** and **Auto-fill (best line)**.
- The manual-map message now points to Derive.

**`line_authoring.js`:** the 0326 Layer-A Derive / Auto-map at a stage now counts that stage's stage-local sprite mappings as protected sprite readers. Without this, the Layer-A Derive could overwrite colours authored here.

**Other files:**
- `index.html`: v0.14.0, `?v=0338`, script tag.
- `style.css`: proposal styles.
- `verify_subround_sprite_mapping.py` and `verify_scene_line_authoring.py`: the version check accepts v0.14.0.

## Usage

1. Open the Composer (`tools/graphics_editor/run.sh`; currently http://localhost:8770, v0.14.0). Choose an editable copy of Test 3.0 (**Create editable copy**).
2. **Stage → R3-S2**, then the **Sprites** tab, then pick a family (e.g. Green Sword Knight family).
3. Under **Mapping scope**, choose **R3-S2 only**.
4. Click **Derive family colours → Line N** to target a line, or **Auto-fill (best line)** / **Auto-fill Object** to let the planner choose. **Derive Palette → Line N** in the action bar uses the active line (click a LINE label at right).
5. Review the proposal: lines compared, Line N now/after (outlined = new colour, dimmed = protected), the pen → entry table (reused / added / same index, ΔE), consumer accounting, and the proposed Genesis preview.
6. Click **Apply** (one Undo step) or **Cancel**. If the family does not fit, Apply is disabled and the conflict and remaining colours are listed.
7. Save to keep the result. **Revert to game mapping** removes the family's override. Colours written to the stage palette stay, and later operations may reclaim them.

## Browser verification

Tool: `tools/graphics_editor/verify_local_sprite_population.py`. **Result: 25/25 PASS.**

- Run in headless Windows Chrome on a disposable copy of editor_policy, using a branched Test 3.0 copy `lp0338_disposable`; the copy is deleted after the run.
- Evidence: `analysis/graphics_optimizer/palette_composer_local_population_0338/`, with screenshots 01–07 and `results.json`.

| # | Check | Result |
|---|---|---|
| 1 | v0.14.0; for the R3-S2 knight at "R3-S2 only", Auto-fill / Recommend / Derive are enabled, plus Derive → Line 0/1/3 and Auto-fill (best line) | PASS |
| 2 | Auto-fill shows one proposal **before** any change: L0 does not fit (Rastan), L1 does not fit (flying demon), L3 fits with 0 reused + 15 new, mean ΔE 3.91; colours, mapping, accounting and preview are shown; the profile is unchanged | PASS |
| 3 | 15 opaque pens (union of 23 frames) get distinct colours with shade order preserved; written ⊆ available; 15/15 pen indexes kept; producer accepts | PASS |
| 4 | Apply writes R3-S2 `tpl[3]` (15 words) and one knight mapping on L3 with status pending native producer; root maps and root lines are unchanged | PASS |
| 5 | 4 frames (anim 0x93/0x94/0x98/0x73) resolve the R3-S2 mapping, and each preview requests exactly the derived colours | PASS |
| 6 | In R3-S2 only the written L3 entries changed; L0, L1 and L2 are identical | PASS |
| 7 | R1 phase context, R2-S2 and R3-S3 effective palettes are identical; other contexts are byte-identical; R3-S1 bindings are identical | PASS |
| 8 | Rastan in R3-S2 still previews his L0 game mapping, and the stage-only scope is disabled for him | PASS |
| 9 | R2-S2 Kind 04 previews its game mapping and has no override | PASS |
| 10 | **Capacity conflict:** knight → Line 1 in R3-S2 does not fit (needs 14 new, only entry 9 free). The protected entries are listed (flying demon: UNRESOLVED consumer) along with 14 remaining colours; Apply is disabled; the profile is unchanged | PASS |
| 11 | **Reuse:** Reward Kind 14 Auto-fill → Line 0 reuses 4/4 identical colours with 0 new; no word is written | PASS |
| 12 | Kind 14's stage-local mapping is applied; R3-S2 Line 0 words are unchanged | PASS |
| 13 | Kind 04 → Line 3 treats the knight's new entries as protected and never writes them (does not fit) | PASS |
| 14 | 0326 Layer-A Derive Scene Palette → Line 3 in R3-S2 counts the knight's entries as sprite readers and writes none of them | PASS |
| 15 | Undo removes Kind 14 as one step; Redo restores it | PASS |
| 16 | A second Undo removes the knight's colours **and** mapping together (atomic) | PASS |
| 17 | Redo ×2 restores both | PASS |
| 18 | Save → Reload: R3-S2 colours and both mappings persist (canonical comparison) | PASS |
| 19 | After Reload the knight previews the derived L3 colours and is labelled pending native producer | PASS |
| 20 | No JavaScript errors or alerts | PASS |
| 21 | Offline: the saved profile passes `validate_v2` | PASS |
| 22 | Offline: `legacy_effective` gives R3-S2 the knight on L3 with the derived words; R2-S2 resolves exactly its production L3 and has no knight mapping | PASS |
| 23 | Offline: the production sprite generator `gen_reindexed_pc090oj.py` output is byte-identical to the production profile's (apart from the input-SHA comment) | PASS |
| 24 | Production profiles and the palette registry are byte-identical | PASS |

25 checks in total (row 2 counts as two: proposal and candidates).

**Focused regressions:**

| Suite | Result |
|---|---|
| `verify_subround_sprite_mapping` (0333) | 22/22 |
| `verify_scene_line_authoring` (0326) | 21/21 |
| `verify_family_authoring` (0313) | 26/26 |
| `verify_unmapped_authoring` (0315) | 27/27 |
| `test_sprite_family_authoring` | 13/13 |
| `test_progressive_profile` | 37/40 |

The 3 `test_progressive_profile` failures are pre-existing and identical to 0333: a stale `specs/palette_decisions.json` provenance fingerprint (`test_lifecycle_export…`, `test_production_export_deterministic`, `test_validates_as_reference`).

## Producer limitation (pending native producer support)

No build producer reads stage-local sprite mappings or the sprite use of a stage's `tpl` colours:

- `gen_reindexed_pc090oj.py` (`_imap` / `resolve`) reads the root `usage_palette_mappings` only. Its output for the saved profile is byte-identical to production's.
- R3-S2 is not a PC080SN Layer-A producer scene.

A future native producer must:

- resolve `legacy_effective(profile, ["context:gameplay", <stage>])` per stage, both for each family's mapping and for the stage's line words;
- emit per-stage sprite palette-line selection and CRAM words at the stage's palette publication;
- honour the same consumer accounting.

All mappings carry `status: authored_pending_native_producer`, and the UI says so.

## Limitations

- **Reuse is exact only.** Identical quantized words are reused, the same as 0326 Derive. A near colour is not substituted, to avoid silently changing an arcade colour. Example: Kind 04's lossy game colours on L0 (ΔE 6–13 from arcade) are not reused, so Kind 04 does not fit in R3-S2 once L3 holds the knight.
- **Terrain readers come only from the profile.** R3-S2 has no authored Layer-A mappings, so no terrain entry is protected there. The runtime R3-S2 Plane-A line use lies outside the profile model. If R3-S2 terrain is later authored, the 0326 Derive now protects these sprite entries.
- **Reclaiming depends on the joined model.** Reclaiming relies on PROVEN_ABSENT legality. An absent family's game mapping still points at the reclaimed entry, which is harmless because that family is not in the stage.
- **Revert leaves the written colours in place.** Revert to game mapping keeps the stage's `tpl` colours; later operations may reclaim them.
- **One colour set per family.** A family whose pens have different arcade colours in different frames is refused, because one family mapping cannot serve both.
- **Scope of verification.** Only R3-S2 was exercised. Other static stages use the same code path; R1-S1 and R3-S1 are excluded by design (0333).

## Files

**New:**
- `tools/graphics_editor/local_sprite_population.py`
- `tools/graphics_editor/local_population.js`
- `tools/graphics_editor/verify_local_sprite_population.py`
- `analysis/graphics_optimizer/palette_composer_local_population_0338/`
- this report

**Modified:**
- `tools/graphics_editor/server.py`, `app.js`, `line_authoring.js`, `index.html`, `style.css`
- `verify_subround_sprite_mapping.py`, `verify_scene_line_authoring.py` (version checks only)

**Not touched:** production profiles, specs, apps, producers, the Makefile, the ROM, the build counter, the Bestiary, and Cody's census.

## Status

**Build and fix:**
- Build produced: **NO**. ROM path: **N/A**.
- Root cause confirmed: **YES**. Fix implemented: **YES**.
- No unrelated changes: **YES**.

**Architecture compliance:** offline editor only. Nothing in it runs on the Genesis, and no PC080SN/PC090OJ emulation, mirror or chip-address translation was added. The output remains profile data for a future native producer. Native implementation review: N/A.

**USER MUST VERIFY** at http://localhost:8770 (v0.14.0):
1. On an editable copy of Test 3.0, at R3-S2, select Green Sword Knight → **R3-S2 only** → **Auto-fill (best line)**. Check that the Line-3 proposal colours look right against the arcade preview, then Apply.
2. Browse frames and confirm the colours.
3. Try **Derive family colours → Line 1** to see the conflict report.
4. Confirm R2-S2 and R3-S3 look unchanged.

**Open/Closed Issues Impact:** none. OPEN-006 remains open. No issue changes status.

**KNOWN_FINDINGS impact:** Option A, no change. This is editor tooling, not a system-behaviour finding.
