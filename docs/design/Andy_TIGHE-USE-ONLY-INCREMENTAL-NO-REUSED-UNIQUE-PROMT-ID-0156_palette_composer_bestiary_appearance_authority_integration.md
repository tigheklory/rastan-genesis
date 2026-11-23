# PROMT-ID-0156 — Palette Composer + Bestiary rebuilt around the PROMT-ID-0154 appearance authority

**TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0156**

Author: Andy · Date: 2026-11-17 · Branch: `rastan-direct-proposal`
Scope: **tooling/documentation only**. No production gameplay assembly changed. No ROM produced.
No build number consumed. Fire-pit runtime work remains paused.

---

## 1. Starting state

| Fact | Value |
|---|---|
| Branch | `rastan-direct-proposal` |
| HEAD | `ab046225` (Post PROMT-ID-0154) |
| Build counter | **573** (unchanged this task) |
| `git status` at start | clean |
| 0154 manifest SHA-256 | `6137deaa…45f` — **matches** the expected 0154 authority |
| Test 2.0 SHA-256 (before) | `4339688e…64cf` |
| Concurrent work preserved | nothing uncommitted at start; no reset/clean/rebase/checkout/push performed |

PROMT-ID-0155 was reviewed and **not executed** (consumed/historical). This is its corrected replacement.

## 2. Manifest SHA

`analysis/graphics_optimizer/pc090oj_subround_appearance_manifest.json`
schema `pc090oj-subround-appearance/v1`, SHA-256 `6137deaa10f17039e27e072a4d56af40c68dfc8fc384a3a7fb869420d618a45f`
— verified live, matches the PROMT-ID-0154 authority. 57 objects, 18 subrounds, 4-status vocabulary.
The manifest is **read-only authority** and was never modified.

## 3. Old roster architecture (what changed)

Before: the Palette Composer decided which PC090OJ gameplay objects appeared in a subround from
`membership` (`field_phase1` / `shared`) + `scene_key` (app.js `renderList`, lines ~166–172), and the
bestiary roster came from the actor-graphics manifest + curated membership. Those shortcuts
(`shared`, `field_phase1`, generic environment membership, curated scene lists, graphics existence,
bestiary labels, Test-2.0 mapping existence) are **no longer gameplay-appearance authority**.

After: gameplay-appearance authority for PC090OJ objects is the PROMT-ID-0154 manifest, consumed
through a single new module. Legacy fields are **retained** (backward-compat / presentation / audit)
and marked `NOT_GAMEPLAY_APPEARANCE_AUTHORITY` — not deleted.

## 4. Compatibility-metadata consumers (enumerated, deprecated, not deleted)

| Field | Consumers | Disposition |
|---|---|---|
| `membership` (`field_phase1`/`shared`) | app.js scene filter (`renderList`); server.py `build_usages` line ~1920 | retained on usages; marked `membership_authority = NOT_GAMEPLAY_APPEARANCE_AUTHORITY`; no longer the appearance filter for manifest-governed objects |
| `scene_key` | app.js scene-local actor/hazard/boss filter | retained; still governs **non-gameplay** scene-local actors/hazards/presentation |
| `view` (`research`) | app.js Authoring/Research toggle | retained unchanged |
| profile `schema = "v0.4"` | stored profiles incl. Test 2.0 | retained on disk; normalized in memory only (see §15) |

Migration is incremental: appearance authority is now manifest-driven; the legacy fields remain for
the non-gameplay roster, presentation grouping, and old profile loading until each is deliberately retired.

## 5. New appearance data flow

```
pc090oj_subround_appearance_manifest.json (0154 authority, read-only)
  -> tools/graphics_editor/appearance_authority.py  (loader + resolver + alias table + occupancy)
       -> server.py build_oracle(): per-usage `appearance_authority` block + top-level summary
            -> /api/oracle, /api/appearance, /api/line_release
                 -> app.js: appearance-aware roster filter, status/authored/0573/alias badges,
                    occupancy panel, "what to move to free a line"
       -> tools/graphics_optimizer/build_bestiary.py: PC090OJ subround appearance section
```

The resolver joins a live Composer object to a manifest identity primarily by `map_key == manifest
usage_id` (covers reward kinds, enemies, player, weapons, green knight, rope climber, R1 boss), with a
small explicit alias table for name drift (`specialized_death_019d`→`special019d`,
`effect.burst`→`generic_burst`, `boss.r2.*`, `enemy.valkyrie`/`green_sword_knight.r2..r6`→families).
38/57 identities resolve to a live asset; the other 19 (unresolved field families, later bosses,
scripted types, `effect.ordinary_death`) are correctly surfaced as **metadata-only** roster entries.

## 6. Subround roster behavior

Two distinct concepts (§6 of the prompt):

- **SUBROUND APPEARANCE ROSTER** — everything legal somewhere in the subround (present states:
  PROVEN_APPEARS / CONDITIONAL_PROVEN / UNRESOLVED). PROVEN_ABSENT hidden in Authoring, shown in Research.
- **RECORD/WINDOW POTENTIAL OCCUPANCY** — conservative; unknown lifetime stays included (see §7).

`manifest_identity_count` reports PROVEN_APPEARS + CONDITIONAL_PROVEN (the "N manifest identities"
figure); UNRESOLVED is counted separately but **never** treated as absent.

## 7. Record/spawn vs visibility lifetime

Manifest `records` are **spawn/schedule evidence** (`record_role = SPAWN_OR_SCHEDULE_EVIDENCE`), not a
visibility lifetime. Because the manifest proves creation/schedule records but not the latest legal
visibility boundary, `lifetime()` returns `LIFETIME_UNRESOLVED` for every present object. A
record-window filter may therefore exclude an object only if its latest boundary is proven — which it
is not — so nothing is excluded on spawn records alone. Occupancy is labeled `POTENTIAL_OCCUPANCY`;
co-residency is **potential**, never "PROVEN SIMULTANEOUS".

## 8. Human-alias model

Human aliases (Tighe visual identifications) live in `HUMAN_ALIASES`, separate from arcade identity,
graphics, palette and subround legality. Each carries `alias`, `technical_id`, and
`provenance = TIGHE_VISUAL_IDENTIFICATION`. The manifest's `canonical_name` and arcade identity are
never overwritten by an alias.

## 9. Blue Crystal treatment

`reward.kind01` (base `0x0A5A`) is displayed as **Blue Crystal** with secondary technical identity
`Reward Kind 01 / 0x0A5A` and provenance "Human alias: Tighe visual identification". Per the 0154
manifest, Reward Kind 01 is **PROVEN_ABSENT in R1-S2** (legal only in R1-S1/R2-S1/R4-S1/R5-S2/R6-S1).
The tool therefore does **not** show Blue Crystal as R1-S2-legal, and the old broad/shared Composer
behavior no longer overrides the manifest. No direct Tighe gameplay evidence of Kind 01 in R1-S2 was
supplied, so there is **no authority contradiction to flag**; if such evidence is later provided, the
correct action is to flag the 0154 manifest for research correction, not to patch around it in the tool.
Reward Kind 11 (independently R1-S2-legal, authored to Line 1) keeps the R1-S2 Line-1 allocation issue real.

## 10. Authored vs production mapping model

Every manifest-governed object exposes two independent columns:

- **TEST 2.0 AUTHORED TARGET** — `manifest_authored_line` (0154 snapshot) + `mapping_present_in_test_2_0`.
- **BUILD 0573 CONSUMPTION** — `PROVEN_GENERATOR_KEY` / `NOT_PROVEN_BY_CURRENT_GENERATOR` / etc.

An authored Test-2.0 mapping is never displayed as if it describes Build-0573 runtime behavior. (Many
reward-kind mappings are authored but not proven consumed; that distinction is preserved.)

## 11. Line-2 legacy-policy handling

Line 2 is the protected Layer-B line and is **unavailable for new sprite authoring** (`AUTHORABLE_LINES
= (0,1,3)`). Existing Test-2.0 sprite mappings to Line 2 (Small Bat, Large Bat, Reward Kind 06, bat
death, ordinary death) are **preserved, not deleted/remapped/hidden**, and surfaced as
`PRESERVED_LEGACY_ASSIGNMENT / POLICY_CONFLICT` in occupancy and as an `L2 LEGACY/POLICY` row badge.
Line 2 appears in occupancy because such assignments exist.

## 12. Occupancy model

Per line: **authored occupancy** (appearance + authored line) and **verified occupancy** (only
Build-0573-proven mappings) are reported separately. The `/api/line_release` view answers
"what would I have to move to free this line?" non-destructively (candidate alternate lines, appearance,
lifetime, 0573 status). The tool never auto-moves or auto-optimizes a mapping.

## 13. Bestiary integration

`build_bestiary.py` gained a manifest-driven **"PC090OJ Gameplay Subround Appearance Authority"**
section (per-subround P/C/A/? status, record/spawn evidence, authored line, 0573 consumption) and a
"known roster corrections" list (bats/rewards no longer broad; green knight per-subround; family-8
conflation; Blue Crystal alias separated). Human alias / graphics / palette / appearance provenance are
kept as separate columns; graphics, palette and screenshots still come from their existing sources.

## 14. Version separation

Three independent identifiers (§21): application `0.5.0`; profile schema `palette-profile/v1`;
appearance-manifest schema `pc090oj-subround-appearance/v1`. index.html title/header now read `v0.5.0`.

## 15. Schema-migration behavior

Legacy `v0.4` profiles (incl. Test 2.0) load unchanged: `_backfill_policy` normalizes in memory only,
adding `schema_stored` (kept `v0.4`) and `schema_normalized = palette-profile/v1`. **Loading never
rewrites a profile file.** Test 2.0 is not migrated by this task.

## 16. Test 2.0 SHA before/after

Before: `4339688ebe07bc121d5108d464f57b320a6628f4c36cdd71a95cfe5ea8c964cf`
After:  `4339688ebe07bc121d5108d464f57b320a6628f4c36cdd71a95cfe5ea8c964cf` — **byte-identical**.

## 17. Files changed

New:
- `tools/graphics_editor/appearance_authority.py` — appearance-authority consumer module.
- `tools/graphics_editor/test_appearance_authority.py` — deterministic tests.

Modified:
- `tools/graphics_editor/server.py` — oracle per-usage enrichment + top-level summary; `/api/appearance`,
  `/api/line_release`; version metadata; in-memory profile-schema normalization; startup banner.
- `tools/graphics_editor/app.js` — appearance-authority filter + badges, occupancy panel, free-a-line,
  Blue Crystal alias display, appearance helper functions.
- `tools/graphics_editor/index.html` — version `v0.5.0`; replaced the "sprites (per-scene roster pending)"
  placeholder with the manifest identity count.
- `tools/graphics_optimizer/build_bestiary.py` — appearance-authority section + manifest import.
- `docs/design/rastan_actor_bestiary.html` — regenerated output (contains the new section).

**No production gameplay assembly, Palette Composer palette math, Test 2.0, or the 0154 manifest changed.**

## 18. Tests

`tools/graphics_editor/test_appearance_authority.py` — **ALL PASS** (deterministic, read-only). Covers:
57 identities; 18 subrounds; P/C/A/? vocabulary; UNRESOLVED-never-absent; R1-S2 = 16 manifest
identities + required members; Small/Large Bat; Green Sword Knight; reward kinds 03/04/06/11/13;
family-8 not proven R1-S2; Blue Crystal alias separated from appearance authority; record/spawn vs
lifetime; unresolved lifetime stays resident; authored vs Build-0573; Line-2 preserved legacy + Line-2
unavailable for new authoring; legacy `shared`/`field_phase1` retained+deprecated; resolver cases;
oracle wiring; v0.4 profile loads; loading does not rewrite Test 2.0 (byte-identical); version
independence; presentation objects accessible; deterministic output.
Bestiary regenerates with `consistency_check: PASS`.

## 19. Manual verification

Server launches as `Palette Composer 0.5.0`; `/`, `/app.js`, `/api/oracle`, `/api/appearance`,
`/api/line_release` all serve. R1-S2 oracle identity count = 16; no "per-scene roster pending"
placeholder remains. Data-layer checks:
- **R1-S2**: 16 manifest identities + 6 UNRESOLVED shown; Small/Large Bat, Green Sword Knight, reward
  kinds 03/04/06/11/13, ordinary death, generic burst, bat death present; family-8 and Blue Crystal
  absent (PROVEN_ABSENT, not shown in Authoring); Line-1 authored workload = Reward Kind 11 + Flying
  Demon; Line-2 shows 5 preserved-legacy policy conflicts.
- **R1-S3**: R1 boss body (PROVEN) + auxiliary/projectile (CONDITIONAL) present; R1-S2-only identities absent.
- **R2-S1**: Lizardman, Chimera, Four-Armed Insect, Flying Demon, Small Bat, rewards present; Blue
  Crystal here is CONDITIONAL_PROVEN (legal in R2-S1) — demonstrating correct per-subround legality.

(GENESIS/arcade MAME is environment-blocked in this sandbox and not required for a web-tool change;
verification is data-layer + live HTTP serving.)

## 20. Remaining unresolved identities / lifetimes

- 19 manifest identities have no live Composer asset (field families 4–7/9–11, R3–R6 bosses + aux,
  scripted type0c/0d/batch16, `effect.ordinary_death`) → shown as "APPEARANCE PROVEN — AUTHORING
  UNAVAILABLE".
- All visibility lifetimes are conservatively UNRESOLVED (manifest proves spawn/schedule, not latest
  visibility boundary). Co-residency is potential, never proven simultaneous.
- The manifest's own limitations stand: later-round scripted dispatchers and five technical domains
  need further decompilation; human reward-item names are not source-proven.

### R1-S2 Line-1 current authored workload (informational, per §16/§25)

| Object | R1-S2 appearance | Record evidence | Lifetime | Build 0573 |
|---|---|---|---|---|
| Reward Kind 11 | CONDITIONAL_PROVEN | spawn/schedule | UNRESOLVED | NOT_PROVEN |
| Flying Demon | UNRESOLVED | spawn/schedule | UNRESOLVED | PROVEN |

Neither is concluded permanently occupied nor safely free — the tool now exposes the facts for Tighe to
decide. Fire-pit allocation (freeing a line) remains a later task.

---

**TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0156**
