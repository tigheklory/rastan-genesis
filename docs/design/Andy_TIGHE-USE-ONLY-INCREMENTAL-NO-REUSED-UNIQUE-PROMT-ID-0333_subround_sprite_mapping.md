# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0333 — Subround-specific sprite mapping (R3-S2 first)

Agent: Andy · Type: focused Palette Composer implementation · Baseline v0.12.0 (0326) → **v0.13.0** ·
Classification: INFRASTRUCTURE · Offline editor work: no build, no ROM, no commit or push.

## Phase 0

- Read:
  - CLAUDE.md;
  - RULES.md: the outline, plus §22 (palette registry) and the deliverable rules §12–14;
  - ARCHITECTURE.md: the outline;
  - AGENTS.md: the palette architecture and the Cody census restriction;
  - the native replacement policy: §1, plus the outline;
  - KNOWN_FINDINGS.md: the preamble, the KF index with the latest sprite and palette entries KF-104..KF-109 in full, and the deferred appendix;
  - OPEN-006 in OPEN_ISSUES.md;
  - the recent AGENTS_LOG entries (0320–0326).
- Relevant findings:
  - **KF-069** (CONFIRMED): the display-latch colbank rule. Sprite palette lines are chosen per native sprite at commit.
  - **KF-107** (CONFIRMED, Build 0607): only R3-S1 has a Test 3.0 sprite overlay. Unbound families use fallback lines.
  - **KF-046** (STRONG): the arcade bank → Genesis CRAM line route table.
  - All three are applicable as context only. None is HIGH-hazard for this work.
- HIGH-hazard findings: KF-001 and KF-109 are not touched by editor work.
- Deferred findings: DEF-004 (offline palette conversion) is consistent with this offline-only change.
- Issue impact: OPEN-006 is touched and stays open.
- Contradictions: none. The change writes nothing a producer reads, and every finding stays as stated.
- No STOP condition applies.

## Palette-decision registry

`specs/palette_decisions.json` was consulted.

- The only related decision is **PAL-PC090OJ-R1S2-GREEN-SWORD-KNIGHT-001** (decided). It covers the R1-S2 knight, game key `object:castle.green_sword_knight.r1.n3`, and is unchanged: the verifier proves the root usage maps and the R1/R2 contexts are identical.
- No decision exists for R3-S2 sprites, and none was created or changed.
- The stage-local mappings are profile authoring data. They are labelled pending native producer support, which is not a registry decision. The registry is byte-identical.

## Backup

`/home/tighe/rastan-backups/palette_composer_0333_pre_20261211_231636/`

- `palette_composer_v0120.tar.gz` holds:
  - the complete v0.12.0 editor;
  - every profile in `editor_policy/`;
  - `specs/palette_decisions.json`;
  - the two producer references.
- It also holds `git_head.txt`, `git_status_at_backup.txt`, `uncommitted_editor_diff.patch`, `live_profile_sha256_at_backup.txt`, `RESTORE.md` and `SHA256SUMS.txt`.
- `sha256sum -c` passes. An extract to scratch is `diff -rq`-identical to the live editor and profiles.

## Root cause (why the feature was missing)

R3-S2 is a static legacy stage: it has no Test 3.0 progressive scene. Its sprites are authored in the Objects panel, and that panel read and wrote only the game-wide `usage_palette_mappings[<family key>]`. All 14 mapping sites in `app.js` used the root collection directly.

The data model already allowed a per-stage override. `profile_resolution.legacy_effective()` overlays `context_policies[<context>].usage_palette_mappings` over the root, as a whole-mapping override per family. The editor simply had no way to author it. The R3-S1 family editor scopes (0313) apply only to scenes with Test 3.0 bindings.

## Implementation

The existing panel and resolver were extended; no separate editor was created.

1. **Storage (existing resolver key).** A stage-only mapping is stored at `context_policies["PAL-R3-S2-PLANEA-CASTLE"].usage_palette_mappings[<family map key>] = {line, index_map, status: "authored_pending_native_producer"}`. This is R3-S2's existing static subround context, with parent `context:gameplay` and no geographic progression. `legacy_effective()` already resolves it.

2. **Scope selector (`app.js`, Objects panel).**
   - "Mapping scope: Entire game | R3-S2 only".
   - It is offered on a static stage whose editing scope is its own context, and only if no other context inherits from that context.
   - It is not offered:
     - on R1-S1, whose phase context other Round 1 stages inherit;
     - on R3-S1, which uses Test 3.0 bindings and keeps its 0313 family editor;
     - on unconverted stages;
     - for Rastan and his weapons, which stay game-wide;
     - for unauthorable families.
   - A stage or profile change returns the scope to Entire game.

3. **Inheritance until explicitly overridden.** `UM()` returns the active scope's collection; all 14 mapping sites now use it. At stage scope it is a copy-on-write view:
   - Reading a family returns the game mapping, so the preview, map table and list show the inherited mapping, and nothing is stored.
   - The first edit stores a full copy that includes the edited pen, while the other pens keep their inherited values. Verified: one pen edit gives `{2:1}` plus the inherited `{3:7, 4:11, 6:12, 7:4}`.
   - "Reset Mapping" becomes "Revert to game mapping", which deletes only that stage's override.

4. **Mapping to existing colours.** "Map family → closest colours on Line 0/1/3":
   - Pixel order follows the existing sprite rule: greedy global CIEDE2000 with distinct entries, and opaque black only onto `0x0000` entries.
   - It maps every opaque pen of the family onto the stage's effective existing line colours, with one Undo step.
   - Manual click-to-map also works at stage scope. It refuses empty entries, and refuses merging two pens of the family onto one entry.
   - Derive and Auto-fill (which create colours) are disabled at stage scope.
   - In `mapSrcToTarget`, the old code wrote a missing colour into the game palette; that is now skipped at stage scope.

5. **Frames, facings and pieces.** Every frame of a family shares one map key, so one stage-only mapping covers all of them. The verifier checked several frames, including different animation states.

6. **Labels.**
   - The panel note says: "R3-S2 override on Line N — authored, pending native producer support. The current ROM still draws this family from the game mapping."
   - The list row reads "Line N · R3-S2 only (pending producer)".
   - The status bar repeats the label.

7. **Validation (`profile_resolution.validate_local_sprite_maps`, called by `validate_v2` on every save).** A stage-only map must:
   - belong to a `PAL-R#-S#` context other than R1-S1;
   - carry the pending status;
   - use Line 0, 1 or 3;
   - map opaque pens to existing colours of that context, never entry 0, and keep pens distinct;
   - never apply to Rastan or his equipment.

8. **Undo and Redo.**
   - The existing whole-profile snapshots cover the new data.
   - A latent ordering bug was fixed: `mapSrcToTarget` changed the line before taking the Undo snapshot.
   - `sizeImg` now ignores an image that finishes loading after the selection was cleared. This was a pre-existing JavaScript error when switching stages.

**Not changed:**
- the 0326 line authoring;
- the R3-S1 family editor and bindings;
- game mappings;
- R1/R2 contexts;
- Layer B;
- the producers, Makefile, assembly, ROMs, build counter, Bestiary and workload manifest;
- Cody's census (not read).

## How to use it

1. Open the editor and choose your editable Test 3.0 copy. Production `Test_3_0` is read-only: use "Create editable copy".
2. Stage **R3-S2** → **Sprites** → pick the family, for example Green Sword Knight family.
3. Under Source colors, set **Mapping scope** to **R3-S2 only**. The note says whether it currently inherits the game mapping.
4. Either click **Map family → closest colours on Line 0, 1 or 3**, or click a source colour and then an existing entry on the right.
5. Check the Genesis preview, and browse frames with the frame browser; every frame uses the same mapping.
6. **Revert to game mapping** removes the override. Use Undo and Redo as usual, then **Save**.

## Verification

`python3 tools/graphics_editor/verify_subround_sprite_mapping.py`: **22/22 PASS**.

- The run used real headless Windows Chrome, a disposable copy of `editor_policy/` and a branched Test 3.0 copy.
- Evidence: `analysis/graphics_optimizer/palette_composer_subround_sprite_0333/` (screenshots and `results.json`).

| # | Check | Result |
|---|---|---|
| 1 | R3-S2 Green Sword Knight (proven in R3-S2, 23 frames): scope bar shows Entire game (on) and R3-S2 only | PASS |
| 2 | Map → closest on Line 1: one R3-S2 mapping, 15 pens, distinct existing colours, pending status; game mapping untouched | PASS |
| 3 | Four frames, including other states: the same mapping, and the Genesis preview requests exactly the mapped colours | PASS |
| 4 | Reward Kind 04 (game Line 0) inherits at R3-S2 scope; nothing stored by selecting the scope | PASS |
| 5 | One manual pen edit creates a copy-on-write override (other pens inherited); game mapping unchanged | PASS |
| 6 | Map → closest on Line 3 moves the R3-S2 mapping; the preview matches; the list row shows "R3-S2 only (pending producer)" | PASS ×2 |
| 7 | R1-S1, R3-S3 and R2-S2: Kind 04 still uses the game Line-0 mapping (UI and preview); no stage-only scope on R1-S1 | PASS |
| 8 | R3-S1 bindings byte-identical; Rastan's stage-only scope disabled with the reason; R1/R2 contexts and root maps identical | PASS ×3 |
| 9 | Undo, Redo, Save, Reload (exact persistence), Revert to game mapping, and Undo of the revert | PASS ×4 |
| 10 | No JavaScript errors or alerts | PASS |
| 11 | Offline: `validate_v2` accepts the saved profile, and rejects a local Rastan map and a map without the pending status | PASS ×2 |
| 12 | Offline `legacy_effective`: R3-S2 resolves the overrides; R2-S2 resolves the game mapping | PASS |
| 13 | Offline producer `gen_reindexed_pc090oj.py`: the sprite region is byte-identical to production's, and so is the variant index (apart from the input-SHA comment). The ROM does not consume the mapping. | PASS |
| 14 | Production profiles and `specs/palette_decisions.json` byte-identical | PASS |

Focused regressions (evidence written to scratch with `--outdir`):

| Verifier | Result |
|---|---|
| 0313 family editor | 26/26 |
| 0315 add family | 27/27 |
| 0326 line authoring | 21/21. The first run was 20/21: its only failure was the hard-coded "v0.12.0" version check, which was updated to accept v0.13.0 |
| 0312 unified workspace | 31/31 |
| `test_sprite_family_authoring` | 13/13 |
| `test_progressive_profile` | 37/40. The 3 failures are the pre-existing stale `specs/palette_decisions.json` provenance fingerprint, the same as at 0326 |

**Production profile integrity:** `Test_3_0.json` is still `72a32b0609062b18…`. Test_2_0, Test, Tighe and the registry are unchanged (hash list in the backup).

## Remaining producer limitation (where the local mapping must eventually be consumed)

The current ROM does not read these mappings. The native producer would consume them as follows:

- `tools/graphics_editor/gen_reindexed_pc090oj.py` `_imap()` / `resolve()` read only the root `profile["usage_palette_mappings"]`. These bake the game-wide code-indexed base and variant cells.
- The established precedent for a scoped overlay is `append_scoped_sprites()`, the Build 0607 R3-S1 overlay. It compiles one mapping per (code, bank) for one scene into appended cells plus a runtime-selected overlay table.
- A native R3-S2 consumer should resolve `context_policies["PAL-R3-S2-PLANEA-CASTLE"].usage_palette_mappings` through `legacy_effective`.
- It should compile only the (code, bank) cells whose bytes or line differ from the game cell into a per-subround overlay, using the same inherited-exact-match omission as R3-S1.
- The native SAT/palette selector, which today gates the R3-S1 overlay by scene, would select it while the active subround is R3-S2.
- One limitation carries over from 0607: the overlay holds one mapping per (code, bank). Two R3-S2 families that share a code and bank cannot diverge without duplicate cells.
- Until then, the label "authored, pending native producer support" is accurate, and test 13 proves the generator output is unchanged.

## Limitations

- Stage-only scope is offered on converted static stages, not on R1-S1 or R3-S1 (reasons above). R4–R6 castle and boss stages are "not converted yet" in the Stage bar and cannot be selected.
- Local mappings use existing colours only, by design. To add colours, author the stage's lines with the 0326 Layer A line tools.
- The R3-S2 palette lines are still the inherited game lines: "No palette is authored for R3-S2 in this profile".

## Files

- Modified:
  - `tools/graphics_editor/app.js`: the scope, copy-on-write view, closest mapping, labels, guards, and the Undo-order and `sizeImg` fixes;
  - `tools/graphics_editor/profile_resolution.py`: `validate_local_sprite_maps`;
  - `tools/graphics_editor/index.html`: v0.13.0, `?v=0333`;
  - `tools/graphics_editor/style.css`;
  - `tools/graphics_editor/verify_scene_line_authoring.py`: its version check now accepts v0.13.0.
- New:
  - `tools/graphics_editor/verify_subround_sprite_mapping.py`;
  - the evidence folder `analysis/graphics_optimizer/palette_composer_subround_sprite_0333/`;
  - this report.

## USER MUST VERIFY: R3-S2 local sprite mapping

1. In an editable Test 3.0 copy: R3-S2 → Sprites → Green Sword Knight family → **R3-S2 only** → **Map family → closest colours on Line 1**. Judge the colours and browse several frames.
2. Switch to R1-S2 or R2-S2 and confirm the other knight variants, and Reward Kind 04, look as before.
3. Back in R3-S2: map one colour by hand, then use Undo, Redo, Save and Reload. Then use **Revert to game mapping**.

## Open/Closed Issues Impact

- Open issues touched: OPEN-006 (stays open).
- New issues opened: NONE.
- Issues closed: NONE.
- Issues intentionally deferred: OPEN-006. Native producer consumption of stage-local sprite mappings and correct gameplay sprite palettes are still to do.

## KNOWN_FINDINGS

Option A: No new finding to index — INFRASTRUCTURE.
