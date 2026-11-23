# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0158

# Palette Composer / Bestiary full reconciliation — one joined semantic model

Written for: Tighe and any agent continuing the Palette-Composer / Bestiary / fire-pit workstream.

## 1. What this task did

PROMT-ID-0157 (Cody) audited Palette Composer 0.5.0 and the post-0156 Bestiary and found
`NOT_READY_BLOCKING_DEFECTS` — 31 defects (9 BLOCKER, 17 MAJOR, 4 MINOR, 1 INFORMATIONAL). The root
problem was architectural: PROMT-ID-0156 created *old Bestiary graphics model + appended 57-object
appearance table*, i.e. two semantic models plus generator literals that contradicted each other.

PROMT-ID-0158 replaces that with **one joined semantic model** that feeds the Composer, the Bestiary,
and occupancy/line-release. No production assembly, no ROM, no build number; Test 2.0 byte-identical;
the historical 0154 manifest is untouched.

## 2. Architecture

```
arcade workload manifest v2  (appearance + census + hardware domain)
 + actor graphics manifest   (graphics-resource registry)
 + human aliases/provenance   (workload manifest)
 + LIVE loaded profile        (Test 2.0 effective mappings)       <- derived at request time
 + LIVE generator consumer keys (Build-0573 derivation)           <- derived at request time
        |
        v
   tools/graphics_editor/joined_model.py   (ONE authority)
        |            |                 |
   Composer      Bestiary        occupancy / line-release
```

- **Successor workload authority:** `analysis/graphics_optimizer/pc090oj_gameplay_workload_manifest.json`
  schema `pc090oj-gameplay-workload/v2`, built reproducibly by
  `analysis/graphics_optimizer/build_gameplay_workload_manifest.py`. It records its ancestry (0154 SHA,
  0157 report + JSON SHA, graphics-manifest SHA). **The historical 0154 manifest is never modified**
  (`appearance_authority.py` remains the reproducible 0154 view).
- **Joined model:** `tools/graphics_editor/joined_model.py` — single authority consumed by both the
  Composer server and the Bestiary generator. Application version **0.5.1** (bugfix release) lives here
  as the single source of truth.

## 3. Successor census (v2): 78 identities

| census_class | count | meaning |
|---|---:|---|
| INCLUDED_PROVEN | 53 | PC090OJ workload identity with ≥1 proven/conditional cell |
| INCLUDED_UNRESOLVED | 17 | source-known identity, legality not yet closed (retained, never dropped) |
| EXCLUDED_NOT_PC090OJ | 2 | R1-S2 fire + standing water pool (PC080SN Plane-A) |
| EXCLUDED_PRESENTATION | 3 | HUD / attract sprite families |
| SOURCE_UNRESOLVED | 3 | falling-water stream + floor/ceiling spike visuals (hardware/base not closed) |

Source grounding for the census additions comes from the actor graphics manifest's
`phase2_marker_round_membership` (authority H14 + handler `0x44082` + schedule `0x4A02A`) and its
`excluded_bases_r1: [0x0224, 0x00F4]` — which proves `$0224`/`$00F4` cannot materialize in R1.

## 4. Key corrections (PALTOOL → repair)

- **$0179 split (009):** `env.cave_block.r1` vs `marker.0x0179.r6` — shared graphics base, distinct
  gameplay identity (`graphics_resource.shared_with`).
- **$0224 (007/008):** PC090OJ marker actor, CONDITIONAL in R2-S2/R4-S2, **PROVEN_ABSENT in all R1**;
  disjoint from the R1-S2 PC080SN fire (`$093A-$0949`, bank `$014`).
- **$09EA (005/008):** proven in R5; **PROVEN_ABSENT in R1**. The R1-S2 floor/ceiling spikes are a
  **separate SOURCE_UNRESOLVED** identity, NOT `$09EA`.
- **Falling water (006):** hardware domain **UNRESOLVED** (mode-9 proves palette animation, not sprite
  hardware); kept distinct from the proven PC080SN standing pool.
- **Family-8 rope (003/004):** R1-S2 = PROVEN_ABSENT (0154 already proved it); the live rope key
  `object:castle.rope_climber.family8.r1` is **quarantined** (loads, never authorable); the rope pose
  is an unresolved visual question.
- **Rewards 08/09/17 (028):** `NO_SCHEDULE_OCCURRENCE_CONSTRUCTORS_UNRESOLVED`, not global
  PROVEN_ABSENT. Every reward PROVEN_ABSENT cell is tagged `absence_basis: SCHEDULE_ONLY`.
- **Blue Crystal (013/025):** `reward.kind01` human alias, provenance `TIGHE_VISUAL_IDENTIFICATION`,
  NOT R1-S2 legal; canonical identity always leads, alias is secondary.

## 5. Live derivations (no frozen labels)

- **Test 2.0 authored line (014):** `effective_line()` reads the LIVE loaded profile
  `usage_palette_mappings[uid].line`; the 0154 line is only audit provenance. Changing a copied
  profile changes occupancy without regenerating the authority.
- **Build-0573 consumption (027):** `build_consumption()` derives from the current generator consumer
  keys (`GENERATOR_CONSUMED_KEYS`, mirroring `gen_reindexed_pc090oj.py::USAGE_UID`). Mutating the key
  set flips the status without touching appearance data.
- **Metadata-only (017):** `authoring_availability()` is a real graphics-resource join —
  `LIVE_EDITABLE` / `GRAPHICS_RESOURCE_NOT_LIVE_EDITABLE` / `AUTHORING_UNAVAILABLE`. Later bosses are
  `GRAPHICS_RESOURCE_NOT_LIVE_EDITABLE`, not mislabelled metadata-only.

## 6. Occupancy + line-release (conservative)

Lifetimes are UNRESOLVED, so occupancy is **POTENTIAL only** — never SIMULTANEOUS/SAFE/FREE. The
line-release solver (`line_release()`) returns per-destination feasibility:
`FEASIBLE_LOSSLESS` / `FEASIBILITY_UNRESOLVED` / `CONFLICT_INDEX_CAPACITY` / `CONFLICT_COLOR_CAPACITY`
/ `CONFLICT_PROTECTED_LINE` / `CONFLICT_POTENTIAL_CO_RESIDENCY`. It never auto-moves a mapping.

Legacy Line-2 sprite assignments (Small/Large Bat, Reward 06, bat/ordinary death) load unchanged,
remain policy conflicts, remain relocatable, and the solver evaluates moving them off L2.

## 7. Bestiary

`workload_authority_section()` generates current gameplay facts from the joined model; the old
`appearance_authority_section` is gone. Header/footer/docstring name the multiple joined sources (no
single-manifest claim). `html_contradiction_guard()` parses the **emitted HTML** and fails generation
on the forbidden contradictions (false single-manifest claim, R1-S2 `$09EA` spike, PC090OJ falling
water, stale Items denial, `$0224` R1-S2 fire, alias-as-technical-identity). Every contextual card
carries a `GRAPHICS RESOURCE · appearance NOT implied` authority reference.

## 8. Readiness: `NOT_READY_AUTHORITY_GAPS`

All 9 blockers are FIXED (6) or transformed into explicit unresolved constraints (3: PALTOOL-005,
006, 030). Because R1-S2 still has **source-unresolved** PC090OJ/environmental candidates (falling
stream, floor/ceiling spike) plus unresolved death/scripted candidates and unresolved lifetimes, the
allocation gate correctly reports **NOT_READY_AUTHORITY_GAPS**. This is the honest, source-faithful
outcome — no source proof was fabricated to force READY.

**Fire-pit implication:** R1-S2 **Line 1** is mechanically freeable — `flying_demon` and `reward.kind11`
both move to **Line 3** `FEASIBLE_LOSSLESS` — but allocation stays blocked until the unresolved R1-S2
candidates are source-closed. Closing them needs arcade capture
(`tools/mame/run_arcade_marker_capture_wsl.sh`), not a tool change.

## 9. Files

New: `build_gameplay_workload_manifest.py`, `pc090oj_gameplay_workload_manifest.json`,
`tools/graphics_editor/joined_model.py`, `test_joined_model.py`, `paltool_ledger.py`,
`paltool_repair_status.json`, this doc.
Modified: `server.py`, `app.js`, `index.html`, `build_bestiary.py`, `rastan_actor_bestiary.html`
(regenerated), `test_appearance_authority.py` (historical-view assertions updated for 0.5.1/v2),
`AGENTS_LOG.md`.

## 10. Scaffolding inventory

No production scaffolding was introduced. All new code is durable project tooling (web tool + data +
tests + ledger). `appearance_authority.py` is intentionally retained as the historical 0154 view and
its 0156 test still passes (reproducibility). No `/tmp` scripts, no ROM scaffolding.

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0158
