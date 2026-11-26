# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0190

# Round 3 integrated into the Palette Composer — authoring enabled for R3-S1/S2/S3

Written for: Tighe and any agent continuing Palette Composer authoring.

Build 0583 displays Round 3; this task made all three Round-3 subrounds authorable in the existing
Palette Composer (no separate R3 tool, no new data model, no production/ROM/counter change). Arcade ROM
+ the 0186/0188 decompilation are the authority; no manual arcade capture was required.

## 1. What changed (tooling + authority only)

| File | Change |
|---|---|
| `specs/palette_subround_map.json` | R3-S1/S2/S3: `native` → `native_converted` (reflects Cody Build 0583), `mode` → null, added the `SPRITES` (PC090OJ) authoring environment to each. R3 records 46–68. Only R3 entries touched. |
| `analysis/graphics_optimizer/subround_corpus/PAL-R3-*` | NEW Layer-A corpus (`plane_a_uses.json` + `plane_palette_banks.json`) generated from the arcade ROM by the existing `gen_subround_layera_corpus.py`. |
| `.../subround_corpus/PAL-*/plane_b_residency.json` + `plane_b_residency_index.json` | NEW durable Plane-B (Layer B) residency contexts, from `gen_plane_b_residency.py` (new tool, arcade scene-descriptor decode). |
| `tools/graphics_editor/server.py` | New `r3_field_usages()`/`r3_castle_usages()`/`r3_boss_usages()` rosters wired into `build_usages`; `scene_line_ownership()` now attaches per-scene Plane-B residency to the protected Line-2 badge. |
| `tools/graphics_editor/scene_sprite_coverage.py` | Added R3 scenes to `ROSTER_SCENES` (round3_phase1/castle/boss). |
| `tools/graphics_editor/gen_plane_b_residency.py`, `verify_r3_rosters.py` | NEW durable generator + verifier. |
| `docs/design/rastan_actor_bestiary.html` | Regenerated (byte-identical; both guards PASS — R3 reuses proven identities, nothing fabricated). |

Untouched: `specs/palette_decisions.json`, `Test_2_0.json` (SHA `4339688e…`), all production source, `dist/`,
the build counter (583), the Flying Demon / R2-boss palettes, audio. No push.

## 2. Layer A — records now authorable

Generated from the arcade ROM (round-independent of the native package); each scene reads its OWN records
and the Round-3 per-round Plane-A palette base (`0x59C9A[round-1]` → `0x4F15A`), NOT a Round-1 or Genesis
palette. Full editing (logical tile/palette-variant) matches R1/R2 via `/api/layera?scene=…`.

| Subround | Records | Layer-A usages | Palette banks |
|---|---|---|---|
| R3-S1 OUTDOOR `PAL-R3-S1-PLANEA-OUTDOOR` | 46–61 | 1191 (861 physical patterns) | 16 (0x001–0x01D) |
| R3-S2 CASTLE `PAL-R3-S2-PLANEA-CASTLE` | 62–67 | 249 | 8 (0x00D–0x016) |
| R3-S3 BOSS `PAL-R3-S3-PLANEA-BOSS` | 68 | 184 | 2 (0x00D, 0x015) |

## 3. Sprites — per-subround rosters (authentic composites, honestly labelled)

Membership anchored to the field schedule `0x4A104`, the `round3_*` dynamic captures, the scripted-enemy
control flow (PROMT-ID-0188), and the per-round boss-body map. Composites render through the same VM as
R1/R2. Palette is unauthored → every entry is provisional and NOT auto-authored; Tighe authors the colors.

- **R3-S1 OUTDOOR:** field actors $004B(f0), $00D0(f1), $02E8(f3, captured), $0420(f4, captured),
  **$03B3(f6 — first scheduled in Round 3)**, $0241(f8), $0400(f11), $019D(aux, captured); scripted enemies
  **Flying Demon $0129**, **Large Bat $03F6**, **Small Bat $0268** (PROMT-ID-0188, membership "scripted");
  $0A73 compositor-2 = honest INCOMPLETE node (program not statically decodable).
- **R3-S2 CASTLE:** the **Green Sword Knight $033E** is supplied by the shared, round-general
  `green_knight_usages` object (`object:castle.green_sword_knight.r3`) — NOT duplicated here; this roster
  adds family-5 $01CB and the captured aux $0275, with $0A5A/$0A73 as INCOMPLETE comp-2 nodes.
- **R3-S3 BOSS:** boss **body base $082C** (proven per-round body map `0x444E0[2]=0x14`; supersedes the
  degenerate `dynamic_signature_map` $061D) + **wings $0129** (SHARED flying-demon sprites, recolored — a
  shared graphics resource, a DISTINCT semantic object, never merged). Boss palette = PENDING, not authorable.
- **Shared, round-general (auto-apply to R3):** Rastan + weapons + weapon pickups + the 17 gameplay rewards
  (`gameplay_reward_usages`) + fire/water/spike hazards (`hazard_trap_usages`). Items/pickups/effects are
  therefore already present in R3.

Shared-vs-semantic distinction preserved: Flying-Demon wings ($0129) are shared by the R3 boss but remain a
distinct object; the Green Knight is one shared object scene-tagged per round.

## 4. Arcade palette sources established

- **Plane A (Lines 0/1/3, editable):** per-round base pointer `0x59C9A[r-1]` → R3 `0x4F15A`, bank×32, 0RGB
  → rgb8 (the proven chain, `verify_r2_arcade_palette.py`). Each R3 scene's banks come from ITS corpus.
- **Sprites (Lines 0/1/3, editable):** per-round sprite palette, rendered per base; Tighe assigns Genesis entries.
- **Plane B (Line 2, PROTECTED):** arcade-controlled; never part of the ordinary editable allocation.

## 5. Layer B — R3 Plane-B residency contexts (protected Line 2)

From the proven scene-descriptor decode (`0x013E → 0x507C5 → 0x3951C`, `rastan_world_progression.c`). Round 3
changes its background package mid-round (`project_scene_background_bank_map`): distinct resident
backgrounds all render on the single protected Genesis Line 2.

| Subround | Residency contexts | Background source blocks | Arcade palette-select |
|---|---|---|---|
| R3-S1 OUTDOOR | 4 | 0x010 (`0x1091C`), 0x011 (`0x1111C`) | 2 |
| R3-S2 CASTLE | 5 | 0x010, 0x011, 0x012 (`0x1091C/0x1111C/0x1211C/0x1291C`) | 1 |
| R3-S3 BOSS | 5 | 0x010, 0x011, 0x012 | 1 |

Line 2 stays locked/protected (`RESERVED_LINES=[2]`, `editable:false`); the Composer now surfaces these
contexts on the Line-2 badge. The R3 preview does NOT depend on the Round-1 captured Line-2 palette: the
residency artifact states R3's live Line-2 colors are arcade-runtime/time-of-day and were not captured.

## 6. Authoring workflow (verified end-to-end over HTTP)

`run.sh` → select R3 subround (`/api/subrounds`) → inspect arcade colors/geometry (`/api/layera`,
`/api/render_tile`, Objects roster via `/api/oracle`) → create editable profile → assign Genesis entries →
preview → validate capacity/occupancy (`/api/appearance`) → Save (`POST /api/policy`). Confirmed with a
DISPOSABLE profile (created, saved, reloaded, then deleted): the R3 mapping persisted under schema
`palette-profile/v1` (the production-compatible schema Cody consumes), Line-2 protection enforced, and
`Test_2_0.json` + all R1/R2 authored decisions preserved byte-for-byte.

## 7. Remaining source gaps (honest)

- **R3 boss palette** — the per-round boss fade is not independently proven, so the boss body/wings are
  shown but not authorable (same status as the R2 boss). Needs the boss fade chain decoded.
- **Compositor-2 specials** ($0A73/$0A5A) — their programs do not statically decode; kept as INCOMPLETE
  nodes (no fabricated art).
- **Schedule-only field frames** ($004B/$00D0/$03B3/$0241/$0400) — membership is schedule-proven; the exact
  per-R3 captured animation frame is not in `dynamic_signature_map.json`, so a representative frame is shown.
- **Live Line-2 (Layer B) colors for R3** — residency contexts are statically proven; the live
  time-of-day colors are not captured for R3 (not required for authoring, Line 2 is protected).

## 8. What Tighe can begin authoring now

- **R3-S1 (records 46–61):** all 16 Layer-A banks; the full field roster + Flying Demon/bats + shared
  Rastan/weapons/pickups/rewards/hazards.
- **R3-S2 (records 62–67):** all 8 Layer-A banks; the Green Knight (shared object), family-5 $01CB, aux $0275.
- **R3-S3 (record 68):** both Layer-A banks; the boss composite is viewable (palette PENDING).
- **Layer B (all three):** inspect the protected Line-2 residency contexts (read-only).

Verifier: `python3 tools/graphics_editor/verify_r3_rosters.py` → 25/25 PASS. R2 verifier still 14/14 PASS;
19 Composer regression tests + appearance tests PASS; Bestiary guards PASS.

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0190
