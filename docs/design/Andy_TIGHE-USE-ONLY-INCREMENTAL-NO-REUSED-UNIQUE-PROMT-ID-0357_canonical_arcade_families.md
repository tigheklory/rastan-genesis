# Canonical arcade families and corrupted stage-capture previews

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0357 · Andy · INFRASTRUCTURE · supersedes 0356 · Palette Composer **v0.21.0** (was v0.20.0) · Build produced: NO · ROM: N/A

> The prompt as received was truncated after "Maintain mapping-key compatibility when consolid…". The missing tail was assumed to repeat 0355's verification and deliverable requirements, and was handled that way.

The Lizardman is now one canonical family, the same in R1-S1, R2-S1 and R3-S1, and its arcade preview is the correct bank-`$36` green in every stage. The corrupted R2/R3 stage captures, and those of every other field and scripted family, are retired to research records. Every audited family's frames come from Cody's census with the actor's effective palette. Separate variants remain only where the arcade palette genuinely differs (R4–R6 ROM rows, the R6-S2 `$4x` banks, and the distinct Flying Demon type `$09` artwork).

## Phase 0
- Governance files are unchanged since 0355.
- **KF-069** (CONFIRMED, HIGH; display-time bank selection is not the producer state): this defect is exactly that distinction. The preview used the program's embedded attribute nibble instead of the bank the actor actually displays with.
- **KF-108** (shared template bytes ≠ identity): families are joined by census actor (record type / schedule family), never by base. Base `$0275` stays unjoined.
- **KF-109** (HIGH; caller and marker context): census section lists are not treated as appearance limits; the Flying Demon's non-R3 applicability stays as the reconciled identity status.
- **KF-107** is unaffected.
- No contradiction of a CONFIRMED or STRONG finding. DEF-001–005 do not apply.
- OPEN-006 and OPEN-024 remain open.

## Root cause (confirmed; reproduced on the pre-0357 editor, 2/8)

`server.r2_field_usages` / `r3_field_usages` (the PROMT 0190-era scene rosters) built each "stage variant" with the compositor VM:
- **Wrong palette.** Each piece kept the compositor program's **embedded attribute nibble** and was coloured from the round's stock rows (`_castle_used_colors(pcs, round)`). A field actor is displayed with its template's **palette override nibble** (census `palette_override_nibbles`). For base `$004B` anim `$6E`, the embedded nibble 8 gave the round's bank `$38` (pen 1 `#840000`, pen 3 `#F79400`; R3: `#C6C684`/`#312142`…). The real Lizardman uses override 6 → bank `$36` (pen 1 `#C6C684`, pen 3 `#319400`).
- **Wrong assembly and pens.** Compositors 0 **and** 1 were enumerated over anim `$00`–`$7F` instead of the actor's own mode, and pens were per-frame composite slots.
- **Not a palette difference.** Cody's census shows family 0 uses bank `$36` from ROM row **`$04FEA2` in R1, R2 and R3**, with identical artwork. The R2-S1 and R3-S1 rows were therefore not graphical variants: they were the same sprite rendered with an initializer/stock palette, the same failure class as Cody 0325's boss finding. Cody 0280 likewise found the bank `$30`/`$33`/`$34`/`$36` words identical in R1 and R3.
- **Wrong representation model.** 0355 joined these captures to their identity as "variants". Stage appearance, scene capture and graphical variant were the same object.

## Data model now

| Concept | Where it lives |
|---|---|
| Canonical graphical family | one object per identity (`object:enemy.lizardman`, …) with the existing canonical mapping key (`usage:lizardman:bank0x36`, … — generator-consumed keys kept) |
| Arcade graphics / palette variants | census frames grouped by artwork **and** effective palette (bank + ROM row). The first group is the canonical object; another group exists only if its palette or artwork differs (`object:…@pal<bank>.<ROM row>`), and it shares the mapping key |
| Subround appearance | the 0355 reconciled identity status. A palette group only separates the subrounds that use another palette, and never narrows the identity's appearance |
| Genesis mapping overrides | unchanged: one game-wide key, stage-only overrides in `context_policies[<stage>]` (verified in R2-S1) |

Families rebuilt from the census (`server.census_actor_family_usages`, the 12 census actors below). Frames = census frames of the primary group plus the existing legacy frames; the pen union covers all of them.

| Family (census) | Primary palette (sections) | Genuine variants |
|---|---|---|
| Lizardman (`field-00`) | `$36` / `$04FEA2` (R1–R3) | `$36` / `$04FEC2` (R4–R6) |
| Chimera (`field-01`) | `$34` / `$04FF42` | `$04FF62` (R4–R6), bank `$44` (R6-S2) |
| Four-Armed Insect (`field-03`) | `$3A` / `$04FFC2` | `$04FFE2` (R4–R6), `$4A` (R6-S2) |
| Valkyrie (`field-08`) | `$32` / `$04FEE2` (R1–R4) | — |
| Horned (`field-04`) | `$37` / `$050002` (R2/R3) | `$050022` (R5/R6) |
| Serpent (`field-0b`) | `$3E` / `$050182` | — |
| Skeleton (`field-06`) | `$38` / `$050042` | `$48` (R5-S2) |
| Field family 5 (`field-05`) | `$46` / `$050122` | `$050142` (R5/R6-S2) |
| Flying Demon type `$08` (`type-08`) | `$35` / `$04FF02` | — |
| Flying Demon type `$09` (`type-09`) — distinct artwork (codes from `$02AF`) | `$39` / `$04FF82` | `$04FFA2` (R6-S1) |
| Large / Small Bat (`type-0a`/`0b`) | `$3E` / `$050182` | `$4E` (R6-S2) |

The 17 superseded captures (r2field / r3field `$004B`, `$00D0`, `$02E8`, `$0420`, `$0241`, `$0400`, `$03B3`, `$01CB` and r3scr `$0129`/`$03F6`/`$0268`) are research records with the defect stated. No profile had a mapping under their keys (all saved maps use the canonical keys). The unjoined `$019D` and `$0275` captures share the defect, have no census replacement, and are unresolved research records with the missing evidence.

**Green Sword Knight — audit only, not changed.** In R1-S2/R2-S2/R3-S2, 4 of 15 preview colours are not in the census castle palettes: the nibble-3 pieces coloured from bank `$33` (`#101010`, `#009400`, `#006300`, `#004200`), whereas the census publishes the castle knight only on banks `$41`/`$42`/`$44`(/`$45`). This may be the same embedded-nibble-versus-override class. The knight's key is generator-consumed and mapped in Test 3.0, so it needs its own source qualification before its preview changes.

**Not rebuilt:** the castle marker captures (`$0224`/`$00F4`/`$09EA`). The census has no castle-stage data for them, so they keep their existing previews.

## Files

- **Modified:**
  - `tools/graphics_editor/server.py`: `CENSUS_ACTOR_FAMILIES`, `census_actor_family_usages`, palette-group eligibility, the legacy frames joining the primary group, the render path for census pieces.
  - `inventory_authority.py`: superseded captures and research records, the `applicable_sections` eligibility, the pen-union partition per palette group and a bank-agnostic legacy comparison.
  - `joined_model.py`: aliases for the four families with new keys and for type `$09`.
  - `app.js`: variant names.
  - `index.html`: v0.21.0, `?v=0357`.
  - The version lists of eight existing verifiers.
- **New:** `tools/graphics_editor/verify_arcade_family_variants_0357.py`, plus evidence in `analysis/graphics_optimizer/arcade_family_variants_0357/` (`results.json`, `before_results.json`, screenshots).
- **Unchanged:** profiles (Test 3.0 `c10ef9f5…`), the workload manifest, Cody's census, the palette registry, producers, ROMs and the counter.

## Verification

- **`verify_arcade_family_variants_0357.py`:** **10/10** on the current editor; 2/8 on the pre-0357 editor, where the defect reproduced and the driver aborted at the local-override step against the old model. It runs in real Chrome on Baseline plus a disposable Test 3.0 copy, with offline checks against the census:
  - exactly one Lizardman row (the canonical object) with no stage and in R1-S1/R2-S1/R3-S1;
  - its arcade preview PNG paints only bank-`$36` `$04FEA2` colours in all four contexts (before: `#0000B5`, `#0052F7`, `#840000`… with no stage and in R2-S1/R3-S1);
  - no family listed twice and no capture row in R1-S1…R3-S2;
  - all 620 authoring frames of the 12 census actors paint only their census effective-bank colours;
  - R1–R3 is one Lizardman palette group and R4–R6 the only other;
  - Test 3.0: the saved game-wide Lizardman map shows in R1-S1 and R2-S1, and a stage-only R2-S1 override is stored under the same key in `PAL-R2-S1-PLANEA-OUTDOOR` and undoes cleanly;
  - palette words unchanged; no JavaScript errors; production files byte-identical.
- **Unit tests:** `test_joined_model` 19/19 and `test_appearance_authority` pass.

**Regressions:**
- **0355 inventory verifier:** **20/20** on v0.21.0. Its check 7 now also accepts a key leaving the authoring list as an *unresolved* research record when the record documents why (the two defective `$019D`/`$0275` captures). The rerun replaced the after-run evidence in `analysis/graphics_optimizer/inventory_reconciliation_0355/`: its results, screenshots and reconciliation (now 89 entries) reflect v0.21.0, and its `before_*` files are untouched.
- **Unchanged from 0355:** 0352 21/21, 0349 18/19, 0348 11/15, 0346 14/20, 0345 20/28, 0343 17/22, 0342 13/17, 0341 12/17, 0338 3/5, 0333 22/22, 0326 20/21, family authoring 26/26, unified workspace 30/30, stage navigation 24/24.
- **Transient:** one 0345 run timed out once at save; it passed at its 0355 level when rerun.


**Limitations:**
- R4–R6 variants are computed but not browser-navigable.
- Census frames are the published selectors Cody decoded; the legacy trace frames are kept alongside.
- The knight discrepancy is open.
- The prompt text was truncated.

## Architecture compliance

Offline editor infrastructure only. No production runtime code, native producer, ROM, numbered artifact or build counter changed. Accordingly:
- **Semantic cut, PC080SN/PC090OJ chip-tail retirement, transitional compatibility:** N/A — no arcade execution path, chip emulation or compatibility layer is created, kept or removed.
- **§9 native implementation review:** N/A — no native implementation exists in this change.

## Preservation

- **Backup** (before any edit): `/home/tighe/rastan-backups/palette_composer_0357_pre_20261215_115748/` (SUMS OK, EXTRACT_MATCH).
- **Unchanged:** the 0355 reconciliation and stage filtering, the pen union (now also for the legacy field keys: Lizardman 12, Chimera 14, Valkyrie 15, Insect 11, Large Bat 14, Demon 14 pens), mapping keys, Test 3.0 decisions, many-to-one maps, the opaque-black rule, and Cody's census and production work.
- **Live server:** my server on port 8770 serves v0.21.0.

## USER MUST VERIFY

1. Reload the editor (v0.21.0, Baseline). With no stage, then in R1-S1, R2-S1 and R3-S1, the Lizardman is one green row and its arcade preview is identical in all four.
2. Check that Chimera, Four-Armed Insect, Horned, Valkyrie, Serpent, Skeleton, the Flying Demon and the bats in R2-S1/R3-S1 show their R1-style arcade colours.
3. In Test 3.0, your Lizardman Line 1 mapping appears in R2-S1/R3-S1 unchanged.
4. Decide whether to commission a knight palette qualification (the 4 bank-`$33` colours).

## Status

- Root cause confirmed: **YES** · Fix implemented: **YES** · No unrelated changes: **YES**
- Open/Closed Issues Impact: touched none; opened none; closed none; deferred none (OPEN-006, OPEN-024 remain open).
- KNOWN_FINDINGS impact: Option A — no new finding to index, because this is INFRASTRUCTURE.
- No commit or push.
