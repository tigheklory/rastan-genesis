# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0315

Andy · Palette Composer v0.8.0 → v0.9.0 · production baseline Build 0607 · Test 3.0 · counter 607 (no build)

## Result

Confirmed-but-unmapped R3-S1 sprite families now appear in the normal sprite list, with their names and decoded
thumbnails. They open in the same family editor as mapped families.

The workflow:

1. Choose a starting mapping per arcade bank.
2. Adjust pens in the same pen table with the same palette clicks.
3. Add the whole family. A single operation creates the bindings and assignments for every decoded frame, facing
   and piece.
4. From then on it is an ordinary mapped family: family-level edits, scopes, Undo/Redo, Save and the build
   producer check all apply.

"Not mapped" is shown as a status in the same rows and panel. There is no separate workspace.

## Backup

`/home/tighe/rastan-backups/palette_composer_0315_pre_20261211_095309/`: the v0.8.0 editor plus all profiles,
SHA-256 verified, with `RESTORE.md`. The editor-only restore keeps the current profiles. Never copy archived
profiles over the live ones. The 0311, 0312 and 0313 backups are untouched.

## How it works

**Inventory (no new actor database).** The source is Cody's 0314 source-qualified R3-S1 inventory: the audit
entities `r3s1_pc090oj_color_audit/entities/*.json` and `r3s1_sprite_coverage_0314/coverage.tsv`. These use the
same stable IDs as Test 3.0 and the joined model. An entity with decoded frames and no Test 3.0 assignment is
unmapped; 25 qualify today.

Display names come from the existing atlas `ENTITY_NAMES` (parsed, not copied), plus Cody's 0314 names for the
hazards. A small number of families without an atlas name take the legacy usage Cody's coverage links them to.
Pickups stay individual identities (`reward.kindNN`, one family each, with their frames); no new grouping.

**Add operation (`sprite_family_authoring.add_family`).** Generic over any inventory entity:

- Builds one assignment per decoded frame and facing, using the original staging contract
  (`kind:use:frame:facing`, piece geometry and flips). Opposite facings are included where the audit has them.
- Creates one binding per (code, bank), with opaque pens taken from the immutable source pixels and transparent
  pen 0 mapped to 0.
- Compiles payloads offline and validates the whole profile.
- A (code, bank) already bound by another family keeps that family's mapping, because the 0607 overlay holds one
  mapping per piece identity.
- Adding a family that is already mapped is refused; existing mappings are never overwritten.

**Starting mappings, always chosen explicitly (nothing preselected):**

- *Inherit* a compatible existing mapping on the same arcade bank, either another R3-S1 family's mapping or a
  legacy game mapping. It is added as **decided**, because it is Tighe's explicit decision.
  - An inherit choice is offered only if it covers every pen, keeps pens distinct, keeps opaque black on a black
    entry and uses a sprite line (0/1).
  - Otherwise it is listed as unavailable with the reason. Examples: Valkyrie's game map merges pens 2/3/5/9;
    Flying Demon type 8's game map puts opaque black on L1, which has no black entry.
- *Closest colours on Line 0 or 1*: a distinct-entry ΔE00 proposal with opaque black pinned to black. It is added
  as **provisional**. The panel shows "N pieces still use a proposed mapping — review, then Approve". **Approve**
  marks the family decided.
- A draft edited before adding is also provisional until approved.

Opaque black is now enforced for sprite families: an edit may not introduce a new black violation. No existing
family had one.

## Demonstrated families (disposable copy, real browser)

| Family | Start | Frames / pieces | Producer result |
| --- | --- | --- | --- |
| Falling water `hazard.r3.01fc` ($3F) | closest L0, one pen swapped in the draft, one family edit after adding, Approved | 23 / 40 | 40 overlay entries on L0, bytes match |
| Skeleton `enemy.field.family6` ($38) | closest L0, Approved | 22 / 88 | 88 overlay entries on L0, bytes match |
| Four-armed insect `enemy.field.family3` ($3A) | explicit inheritance of `usage:four_armed_insect:bank0x3A` (decided) | 24 / 91 | 33 overlay entries on L1; the other 58 reuse the existing game cells (exact matches) |

The offline tests add **all 25** inventory families, including the six representative ones (Falling water,
Skeleton, Serpent, Swinging rope, Firepit rocks, Flying Demon type 9). The real generator accepts the result.

## Verification

- **`verify_unmapped_authoring.py`: 27/27.**
  - Unmapped rows have names and decoded thumbnails.
  - The same previews, frame browser and scope bar are shown; only R3-S1 is offered.
  - Explicit start, with nothing preselected.
  - Draft pen authoring, including swaps.
  - The ΔE00/ΔL/closest/RGB-hex columns are present.
  - Add creates every frame.
  - Two frames per family are pixel-exact against the server render.
  - A family-level edit after adding works, and so does Approve.
  - The in-panel producer check passes.
  - Every pre-existing binding, game map and assignment is unchanged.
  - Save, then Reload, keeps the families.
  - **Real `gen_reindexed_pc090oj.py` on the saved copy:**
    - Every new piece is emitted, either as an overlay cell whose bytes equal the authored payload and whose SAT
      line bits equal the authored line, or as an exact game cell.
    - All 252 production overlay entries keep their lines.
    - The R1/R2 game decisions are byte-identical.
  - Production `Test_3_0.json` is byte-identical (`72a32b06…`).
- **`test_sprite_family_authoring.py`: 13/13.**
- **Regressions:**
  - 0313 family authoring: 26/26. This rerun regenerated the 0313 screenshots, which now show v0.9.0.
  - 0312 workspace: 31/31 (output to scratch). Its row-count check now excludes the new unmapped group.
  - R3 rosters: 25/25.

Screenshots are in `analysis/graphics_optimizer/palette_composer_unmapped_0315/`:

- 01: Falling water, unmapped.
- 02: draft.
- 03: added.
- 04: approved, with the producer check.
- 05: Skeleton draft.
- 06: Skeleton added and approved.
- 07: Four-armed insect inherited.
- 08: after Save and Reload.

## Remaining limitations

- **Only Lines 0/1 are available to R3-S1 sprites** (the 0607 producer rule). Both lines are inherited Round 1
  sprite lines, so families whose arcade colours are absent from them, such as Falling water's blues, cannot be
  matched well. Proposals make this visible through ΔE. Better results need either new colours on L0/L1, which
  are linked to Round 1, or a Cody contract for L2/L3 sprite ownership.
- **Only R3-S1 has a source-decoded sprite inventory and a sprite producer.** Other stages have no unmapped list.
- **The Entire-game, Round and Area scopes are unavailable for newly added families.** The families have no
  game-level producer key, and no Round or Area consumer exists.
- **The inventory is only as complete as Cody's audit.** Frames marked `no_known_visible_pieces` are skipped.
  Cody's reconciliation of the game-wide actor inventory may add entities; they appear automatically.
- **R1's combined "Gameplay Rewards" list entry is unchanged.** The legacy R1 roster grouping was out of scope;
  R3 keeps individual pickup identities.
- **No ROM evidence:** no build was made.

## Files

- New:
  - `tools/graphics_editor/verify_unmapped_authoring.py`
  - `analysis/graphics_optimizer/palette_composer_unmapped_0315/`
- Modified:
  - `sprite_family_authoring.py`: inventory, start options, `add_family`, approve, black guard.
  - `server.py`: `/api/sprite_family/{unmapped,start,add}` and unmapped frame geometry.
  - `workspace.js`: unmapped list group, draft model, Add/Approve, working-copy frame binding, click wait.
  - `style.css`
  - `index.html`: v0.9.0.
  - `test_sprite_family_authoring.py`: 13 tests.
  - `verify_unified_workspace.py`: row-count selector.

No production profile, palette decision, generator, native runtime or Makefile change was made. OPEN-006
remains open.

# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0315
