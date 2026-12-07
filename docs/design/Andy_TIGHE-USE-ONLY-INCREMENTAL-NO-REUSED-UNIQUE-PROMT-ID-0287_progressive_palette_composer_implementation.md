# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0287

# Andy — Progressive Palette Composer implementation (`palette-profile/v2`)

Written for: Cody (independent verification and production population) and Tighe.

Implementation of Cody's PROMT-ID-0286 contract
([FORMAT.md](../../analysis/graphics_optimizer/progressive_palette_contract/FORMAT.md),
[ANDY_IMPLEMENTATION.md](../../analysis/graphics_optimizer/progressive_palette_contract/ANDY_IMPLEMENTATION.md))
in the existing Palette Composer and offline export pipeline. No production profile was created, no
ROM was built, the counter stayed at 585, nothing was pushed, and Cody's reference files are untouched.

## 0. Phase 0

- Branch `rastan-direct-proposal`, HEAD `7240851f`, counter 585, 60 pre-existing worktree entries
  (concurrent Cody/collision work; not touched).
- Classification: **INFRASTRUCTURE** (authoring tool + offline export; no runtime change).
- Applicable findings: KF-046 / KF-066 (scene-qualified palette routes, carrier re-assert — runtime-side,
  CONFIRMED, HIGH hazard), KF-068 (complete arcade video surface / native leaf replacement — CONFIRMED,
  HIGH), KF-079 (live scroll authority — CONFIRMED, HIGH). DEF-004 (offline palette conversion, runtime
  CRAM DMA) is a deferred entry consistent with this design (no runtime profile parsing). No CONFIRMED/
  STRONG contradiction: this work changes neither runtime routes nor ownership.
- RULES §22 (registry is sole decision authority): unchanged. The profile↔registry migration stays Cody's
  coordinated task. `specs/palette_decisions.json` was read, not edited.
- OPEN-006 touched (sprite / high-bank palette mapping): remains OPEN.
- Required reads done: FORMAT.md, ANDY_IMPLEMENTATION.md, the 0286 report, all six fixtures and the
  independent validator. Fixture hashes verified against `integrity.json` before and after the work;
  `python3 tools/graphics_optimizer/validate_progressive_palette_contract.py` → PASS before and after.

## 1. Files

| File | Change |
|---|---|
| `tools/graphics_editor/profile_resolution.py` | **NEW** — the single shared v2 resolver (load/validate/resolve/lifecycle/edit planning/index preservation/offline payload compile). |
| `tools/graphics_editor/export_progressive_profile.py` | **NEW** — production exporter `progressive-native-export/v1` + separate `--reference-compare` mode + `--check` stale gate. |
| `tools/graphics_editor/progressive.js` | **NEW** — progressive authoring panel (Progressive tab). |
| `tools/graphics_editor/test_progressive_profile.py` | **NEW** — 39 production-code tests against Cody's fixtures. |
| `tools/graphics_editor/verify_progressive_editor_roundtrip.py` | **NEW** — live-server HTTP round trip (25 checks, disposable profile dir). |
| `tools/graphics_editor/verify_progressive_browser.py` | **NEW** — real headless Chrome driving the actual UI (13 checks). |
| `tools/graphics_editor/server.py` | v2 GET view, validated revision-checked atomic v2 save, `/api/progressive/*`, v2 branching, v2 auto-op refusal, file-name limits, missing-profile 404, env-overridable policy dir for disposable tests. Legacy paths unchanged. |
| `tools/graphics_editor/app.js` | v2 load/save/branch hooks, undo/redo keep progressive data and current revision, v2 guard on 11 automatic operations, profile id sent to automatic endpoints. |
| `tools/graphics_editor/index.html` | Progressive tab + `progressive.js`. |
| `tools/graphics_editor/appearance_authority.py`, `joined_model.py` | `PROGRESSIVE_PROFILE_SCHEMA = "palette-profile/v2"` beside the unchanged v1 constant; exposed in version blocks. |
| `tools/graphics_editor/gen_test_palette_cram.py`, `export_subround_palette_manifest.py`, `export_palette_policy.py` | Common strict loader; explicit missing profile now fails; v2 progressive scenes excluded from the legacy per-scene CRAM rule (and its Line-2 assumptions). Legacy outputs byte-identical (§9). |
| `analysis/graphics_optimizer/progressive_palette_implementation/` | **NEW** evidence: `unit_test_log.txt`, `editor_roundtrip_results.json`, `browser/browser_results.json` + 4 screenshots. |

## 2. Schema, loading, saving, branching

- **Versions.** `palette-profile/v2` is detected by `schema`; v0.2 (Test), v0.4 (Test 2.0) and
  `palette-profile/v1` keep the legacy path. Loading never rewrites a file. An unknown version opens
  **read-only** in the editor (save → 403) and is **rejected** by every exporter.
- **Strict JSON.** Duplicate keys and NaN/Infinity are rejected (`loads_strict`). Legacy files keep their
  previous lenient load path so legacy behaviour is unchanged.
- **GET `/api/policy?p=ID`** (v2): returns the stored content untouched plus decoration
  `schema_stored`, `schema_normalized`, `_v2{base_sha256, read_only, purpose, …}`. Decoration is
  stripped on every save; the stored `line2_display`, `line_owners`, `reserved_lines` are never
  overwritten by GET-time values (contrast legacy `_backfill_policy`). An explicitly selected missing
  profile now returns 404 (no default substitution); `baseline_current` keeps its built-in default.
- **POST `/api/policy`** (v2): requires `_save.base_sha256` equal to the stored file's SHA (else
  **409 stale**, file untouched); `operation` must be `manual` (automatic v2 mutation disabled → 403);
  profile_id/schema/purpose/inheritance/parent_sha256 are immutable; full `validate_v2`; complete write
  set (`write_set` over every progressive configuration, alias fan-out included) checked by
  `check_write_set`; changed bindings must recompile to their recorded payload; opaque-black checked on
  every touched configuration. Publication is **atomic** (temp file + fsync + `os.replace`) for the
  profile, then its manifest entry (`sha256`, `schema`, `purpose`, revision); a lock serializes saves.
  Saved bytes are the contract's canonical serialization (sorted compact JSON + LF).
- **POST `/api/profile/branch`**: complete deep copy of the stored v2 snapshot, new `profile_id`,
  `parent` = source ID, `progressive.parent_sha256` = SHA of the source file at copy time,
  `inheritance: snapshot`. A non-production profile can never be branched into the `Test_3_0` identity.
- **File names** are limited to profile IDs (`[A-Za-z0-9][A-Za-z0-9_-]*`) for all saves.
- **Undo/redo** snapshot the whole document (legacy root + `progressive`); the server revision
  (`_v2.base_sha256`) is carried forward, never rolled back.

## 3. Shared resolver (`profile_resolution.py`)

Entry points used by both the server and the exporter: `load_profile`, `schema_kind`, `loads_strict`,
`validate_v2(profile, purpose=authoring|reference|production, colors, check_provenance)`,
`resolve(profile, scene, geography, sunset, state) → Resolution(words[64], slots{word,layer,shared,owner},
assignments, leases)`, `enumerate_configurations`, `advance` (lifecycle), `plan_edit`, `write_set`,
`check_write_set`, `authorize`, `shared_subscribers`, `donor_subscribers`, `slot_consumers`,
`validate_index_map`, `validate_black`, `check_black`, `ArcadeColorSource`, `SourceGraphics`
(`compile`, `verify_binding_payload`), `branch_v2`, `new_v2_from_legacy` (helper for Cody's population).

Resolution order is FORMAT step 1→3 exactly: legacy base + `context_chain` tpl and whole-mapping
overrides → explicit `inherit_lines` copied from the donor chain's effective legacy context in the same
snapshot → declared unset transparent defaults (L1:0) → geography `tpl`/assignments/leases → selected
original sunset row (only on slots leased to an `arcade_reload` owner) → selected animation state (only
on slots leased to an `arcade_palette_phase` owner). Missing slots, a non-black L0:0, dangling aliases,
unqualified rows/states and writes without ownership are errors; there is no last-writer escape.

Validation covers every FORMAT table: exact key sets (unknown normative fields rejected inside
`progressive`; unfamiliar root metadata preserved by the editor, rejected by production), ID/slot/CRAM/
PC/SHA syntax, dangling references, residency (unknown sets/bindings, live-and-released conflicts,
released sets holding visible bindings), activation facts (scalars only), lifecycle ambiguity (static
compatible-facts check and runtime exactly-one-match), simultaneous mode-8/9 writers, coverage
vocabulary, pending allocations, provisional bindings and `source_decision` drift/cycles, sprite piece
schema, `sprite_assignments` required and `sprite_samples` empty in production, reference-only
activations rejected in production, provenance hashes (warning in authoring, failure in production).

## 4. Progressive authoring UI (Progressive tab)

Geography list (with lease owner and activation-status badges) → center panel with **separate**
original sunset-row and animation-state selectors (labelled as an authoring preview of original events,
not a gameplay timer), effective L0–L3 (owner badges: `shared @id`, `static local`, `donor`,
`writer:<owner>`, ⟳ runtime-owned slot, `?` provisional/unknown consumer), coverage/ownership/pending/
provisional warnings and visible-CRAM-convergence notes, source→native mapping rows with effective tile
previews, and sprite usages rendered through their bindings. Selecting a slot shows its layer, owner,
consumers, shared-alias subscribers and linked-donor scopes; the edit target is one of *Shared colour*,
*This geography only*, *Linked donor context*, or *Original event colour* (row/state that owns the
slot). **Preview edit** shows the complete write set and subscribers before **Apply**; reset removes a
local override or reinstates a named shared reference. Selecting a binding opens the mapping editor
(per-pen destination, line — pinned to L0 for Rastan/carried equipment — and a *this geography* vs
*shared binding* target). All edits are planned server-side against the working copy; Save publishes.
Previews always use the selected effective configuration, including unsaved edits.

## 5. L0/L1 protection and manual editability

Server-side (not only client): automatic operations are refused for v2 at three layers — the three
automatic endpoints (`/api/solve`, `/api/phase_automap`, `/api/scene_palette` → 409 when the named profile
is v2), the edit endpoint (`operation:auto` on protected lines/consumers → 422) and the save path
(`operation` other than manual → 403). `check_write_set` additionally rejects any automatic write set
touching an auto-protected line (L0 and L1 in this scope), any automatic reassignment of a protected-line
consumer, and any binding moving Rastan or carried equipment off L0. Manual edits stay available: L0 is
manually editable at eligible slots (L0:0 always fixed black); L0/L1 in R3-S1 are edited through the
linked donor context (R1-S1 `context:gameplay.r01.p01`), and the change propagates to every linked R3
scope. Manual values are never reset to the Test 2.0 snapshot. Legacy automation is untouched.

## 6. Source-index preservation

`validate_index_map` runs before any colour comparison: transparent→0, opaque→non-zero; distinct opaque
pens sharing a destination are rejected unless (a) a declared equivalence pair whose original
trajectories (base + mode-9 phases 0–3 for terrain; per-round ROM sprite palette for sprites) are
identical, or (b) the binding carries an allow-listed exception. The allowlist is hard-coded and cannot be
broadened by a profile: `firepit-tiles` = A/093A/016…A/0949/016 only; `firepit-sprites` = bank-$30
`hazard.r3.0224` cells only, with the approved pen-role partition enforced. The Fire Sword projectile and
any other asset borrowing the waiver are rejected. Equal CRAM words in distinct indices are allowed and
reported as *visible convergence* (never folded). Opaque black is checked per state against the original
arcade colour evidence (214 checks across the fixture). Colour edits never touch pen maps or payloads;
mapping edits regenerate the payload offline (copy-on-write new binding for a local edit). The waterfall
limitation is shown as a deferred coverage item and convergence warning; merging waterfall indices is
still rejected. The eight qualified identical-colour terrain bindings validate under their tested-state
equivalence.

Colour evidence comes from data files only — the saved original-arcade R3-S1 Layer-A record audits,
the Layer-B progression rows, and the maincpu sprite palette pool — read by my own `ArcadeColorSource`;
Cody's oracle code is not imported.

## 7. Production exporter (`progressive-native-export/v1`)

```sh
python3 tools/graphics_editor/export_progressive_profile.py \
    --profile analysis/graphics_optimizer/editor_policy/Test_3_0.json --out build/palette_export/progressive
python3 tools/graphics_editor/export_progressive_profile.py --check \
    --profile analysis/graphics_optimizer/editor_policy/Test_3_0.json --out build/palette_export/progressive
```

Gate before any output: exact path `analysis/graphics_optimizer/editor_policy/Test_3_0.json`, ID
`Test_3_0`, schema v2, purpose `production`, strict JSON, full production validation (unknown fields,
dangling references, ambiguity, cycles, illegal indexes, unsupported predicates, reference-only
activations, missing `sprite_assignments`, stale provenance), every published binding recompiled from the
immutable regions to its recorded payload, opaque-black on every configuration. Any failure prints
`PROGRESSIVE_EXPORT_FAIL` and publishes nothing; there is no fallback to Test 2.0, optimizer defaults or a
prior export. Outputs (all big-endian), each content-hashed in `progressive_manifest.json`:

| File | Record |
|---|---|
| `palette_rows.bin` | deduplicated 64 × u16 CRAM rows (line 0–3, index 0–15) |
| `config_rows.bin` | u16 config_id, u16 palette_row_id, u16 lease_set_id, u16 residency_set_id |
| `transitions.bin` | u16 from_id, u16 to_id, u32 write_offset, u16 count, u16 flags (bit0 expire) |
| `cram_deltas.bin` | u16 slot_0_to_63, u16 word (sorted by slot) |
| `graphics.bin` / `graphics_descriptors.bin` | content-addressed payloads once; u32 offset, u16 size, u16 layout (0 tile8, 1 cell16-column) |
| `binding_lookup.bin` | u16 graphics_id, u8 line, u8 0 (indexed by binding_id) |
| `owner_table.bin` | u16 owner_id, u16 count, sorted u16 slots |
| `lease_sets.bin` | u16 lease_set_id, u16 count, sorted u16 owner_ids (static slots absent) |
| `residency_lists.bin` | u16 set_id, u16 count, sorted unique u16 graphics_ids |
| `event_dispatch.bin` | u16 event_id, u16 from_id (0xFFFF wildcard), u16 source_selector_id, u16 to_id (0xFFFE retain, 0xFFFD scene handoff) |

The manifest records format, `effective_manifest_sha256`, inputs (profile ID/schema/path/SHA, maincpu,
pc080sn, pc090oj and registry SHAs, every provenance evidence SHA), dense ID tables (configurations,
owners, lease sets, bindings with source identity, graphics, residency sets, events, selector fact
tuples), explicit provisional resolutions, omitted (non-decided) coverage IDs, sprite assignment pieces,
scene hand-offs, residency preload/retain/release relations, and per-output SHA/size. Output order and
IDs derive from stable lexical keys; no timestamps, hosts or absolute paths. Publication is per-file
atomic with the manifest committed last; `--check` recomputes and fails on stale or missing outputs.

**Interpretations Cody should confirm** (FORMAT leaves these record details open; none changes semantics):
an *owner* is one writer event plus its leased slot set (owner IDs are dense over `scene/event:slots`);
`lease_sets.bin` mirrors the residency-list layout because FORMAT names `lease_set_id` without a record;
a configuration's `residency_set_id` points to a composite `#active` list (preload ∪ retain ∪ visible
bindings) alongside the declared sets; transitions are emitted only where both valuations are exact
(initializer→each state, and consecutive sunset rows at the same state) — checkpoint/lifecycle moves go
through `event_dispatch.bin` as complete-row staging; dispatch `from/to` IDs use the geography's
initializer configuration (first sunset row for sunset geographies); selector fact tuples are canonical
`name=json(value)` pairs sorted by name; the production opaque-black state rule uses mode-9 phase N only
when the geography leases a `mode9_phase` owner (identical results on all 131 fixture states); sprite
piece tables stay in the manifest JSON (FORMAT defines no binary record for them).

## 8. Reference comparison

```sh
python3 tools/graphics_editor/export_progressive_profile.py --reference-compare \
    --profile analysis/graphics_optimizer/progressive_palette_contract/Test_3_0.json --out /tmp/andy_ref.json
python3 tools/graphics_optimizer/validate_progressive_palette_contract.py --compare-export /tmp/andy_ref.json
```

My independent projection is **byte-identical** to `reference_export.json` (SHA `d76f0045…eb16da`) and
Cody's `--compare-export` returns PASS. Row identities come from the hash-pinned provenance input
`consolidated_terrain/terrain_configurations.json`, not from the expected fixtures. The reference mode
accepts only a purpose-`reference` profile and refuses the production path; production mode refuses the
fixture.

## 9. Verification evidence

| Evidence | Result |
|---|---|
| `test_progressive_profile.py` (production code vs fixtures) | **39/39 PASS** — all 131 valuations word-exact; 138 payloads recompile; cases.json mapping (10) and lifecycle (4 + ambiguous) cases; shared/local/donor/event/reset/mapping edits; L0 automation rejection; opaque black; waterfall non-waiver; flame scope; deep-copy branch; production gate (fixture, wrong path, wrong ID, unknown version, unknown field, missing decision, missing sprite assignments, broadened scope, malformed reference, reference-only activation, stale payload, stale provenance, duplicate key); determinism; `--check` stale detection. Log: `progressive_palette_implementation/unit_test_log.txt`. |
| `verify_progressive_editor_roundtrip.py` (live server, GET/POST, disposable dir) | **25/25 PASS** — the 17 required behaviours plus missing-profile 404, branch identity, production-ID guard, invalid-save rollback, legacy save path, file-name limit, read-only unknown version. |
| `verify_progressive_browser.py` (headless Chrome, real DOM controls) | **13/13 PASS** — profile selector, Progressive tab, geography rows, separate state/row selectors, tile+sprite previews, shared edit with subscriber preview, local isolation, donor L0, UI auto refusal, mapping editor, undo/redo, Save→Reload persistence, legacy Test 2.0 view. Screenshots in `progressive_palette_implementation/browser/`. |
| Legacy exporter byte identity (Test 2.0) | `palette_scene_manifest.json`, six per-scene CRAM blobs and the Test CRAM report **identical** before/after. |
| v2 snapshot through legacy consumers | `gen_reindexed_pc090oj.py` graphics and `gen_test_palette_cram.py` lines **identical** for the v2 fixture vs Test 2.0 (only the variants header's profile-SHA comment differs). |
| Existing regressions | appearance authority ALL PASS; joined model 19/19; residency 13/13; R3 rosters 25/25; R2 rosters 14/14; independent scopes 9/9; green knight 31/31; per-piece 6/6; scene automap 44/44; R2 arcade palette 12/12; death/item families PASS; palette families PASS with the Makefile profile Test_2_0. |
| Integrity | Cody's 6 fixtures + validator + FORMAT/ANDY_IMPLEMENTATION, Test.json, Test_2_0.json and all editor_policy files match the Phase-0 baseline; validator PASS; counter 585. |

Two pre-existing, unrelated verifier results: `verify_subround_palette_coverage.py` check 7 compares the
current registry (26 decisions, unchanged vs HEAD) with an October pre-migration backup (23);
`verify_palette_families.py` defaults to `Test.json` while the build LUT is generated from the Makefile's
Test_2_0 (it passes with `--profile …/Test_2_0.json`). The established legacy verifiers
`verify_independent_scopes.py`/`verify_scene_automap.py` re-save their own `t_*` scratch profiles in the
canonical directory and bump `profile_manifest.json` counters; the `t_*` contents were identical to HEAD and
the manifest was restored to its exact baseline bytes.

## 10. Remaining limitations and integration blockers

- **Native residency adapters not wired to progressive bindings.** `gen_reindexed_region.py`,
  `compile_editor_layera.py`, `gen_reindexed_pc090oj.py`, `compile_pc080sn_genesis.py` (`AuthoredLayerA`)
  and `precompute_pc090oj_frame_table.py` were inspected and left unmodified: they consume the retained
  legacy root for inherited scenes (identities preserved, §9). The progressive scene's compiled payloads,
  binding lookups and residency lists come from the new exporter; joining them into native plane names
  and SAT components is the separate residency-adapter step (Cody's plan step 3).
- **Automatic v2 operations are disabled** (solve, phase auto-map, scene palette derive, auto-fill,
  map-with-auto, compare solvers, apply solution, Layer-A solve/apply, tile auto-fill) — the bounded
  minimum release permitted by the contract.
- **Makefile not switched.** `EDITOR_PALETTE_PROFILE_ID ?= Test_2_0` is unchanged. Acceptance support is
  the exporter gate plus `--check` (tested); the coordinated switch and consumer pinning remain Cody's.
- **Colour evidence scope.** `ArcadeColorSource` currently holds original-arcade terrain evidence for R3-S1
  only; other progressive scenes would fail closed on equivalence claims and report black as unchecked
  until their evidence is added.
- **Production data not populated.** The production profile needs `sprite_assignments`, proved
  activation predicates and its own provenance; the fixture is samples only.
- UI polish is minimal (functional panel; no new layout work).

## 11. Cody handoff

1. Verify independently: `python3 tools/graphics_editor/test_progressive_profile.py`,
   `python3 tools/graphics_editor/verify_progressive_editor_roundtrip.py`,
   `python3 tools/graphics_editor/verify_progressive_browser.py` (Windows Chrome via `py.exe`), and the
   §8 compare command. All write tests use temporary directories (`RASTAN_PALETTE_POLICY_DIR`).
2. Create production Test 3.0 with `profile_resolution.new_v2_from_legacy(load_profile(Test_2_0),
   "Test_3_0", "Test 3.0", "production")`, then populate scenes, shared colours, bindings, graphics,
   exceptions, provenance and `sprite_assignments`; qualify activations as `proved`.
3. Run the production export; wire `build/palette_export/progressive/` into the native residency adapter
   and Makefile with `--check` as the stale gate; switch `EDITOR_PALETTE_PROFILE_ID` when authorized.
4. Confirm or amend the §7 record interpretations.

## 12. Architecture compliance

Tooling-only. Semantic cut implemented: **none**. Chip-specific tail removed: **none**. Transitional
compatibility retained: the legacy root path for inherited non-progressive scenes (producers:
`gen_test_palette_cram`, `export_subround_palette_manifest`, the reindexers and frame-table compiler;
removal boundary: Cody's production migration). No runtime profile parser, no runtime pixel conversion,
no PC080SN/PC090OJ emulation or mirror, no production 68000 change.

## 13. Issues and findings

- Open issues touched: OPEN-006 (authoring/export infrastructure for sprite and terrain palette mapping);
  remains OPEN. New issues: none. Closed: none. Deferred: native residency-adapter join, automatic v2
  operations, production population, Makefile switch.
- KNOWN_FINDINGS: **Option A** — infrastructure; no new durable arcade/Genesis system-behaviour finding.

Build produced: **NO**. ROM: none. Production Test 3.0 created: **NO**. Build selection changed: **NO**.

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0287
