# Floor spear inventory correction — TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0346

**Agent:** Andy · **Classification:** INFRASTRUCTURE · **Editor:** Palette Composer v0.18.0 → v0.19.0 · **Build produced:** NO

## Summary

The 0345 report was wrong. It identified the R3-S1 Test 3.0 audit entity `hazard.r3.0266` as the floor spears and
called its 70 frames complete. That entity is not the floor-spear actor. It pools every base-$0266 route found by
the 0314 audit, and its default frame is the unpositioned compositor seed. That seed is the incoherent 16×18
composite in the 0345 screenshots `1920x1080_09/10`.

The real floor spears (marker $46, base $0266) are now a separate Composer family:
- 32 ordered movement states plus the labelled seed;
- two arcade palette components;
- a source-qualified R3-S1 placement and provisional R3-S2 variants.

Each R3-S1 frame matches an independent assembly of Cody's census pixel for pixel, with one exception: the
census has the two floor-cap tiles swapped against the ROM. The editor uses the ROM order.

## Root cause

| Question | Answer for `hazard.r3.0266` |
|---|---|
| Incorrect semantic identity? | **Yes.** It pools three groups by base: the floor spears ($75 seed + 32 × $76, 33 frames); the census's separately listed and **unresolved** "Base $0266 · marker $6C/$6D" resource ($91/$92, 33 frames, the only source of its bank $33); and four shared $70–$73 retirement frames that the census also attributes to the swinging rope and pit flame. Its Composer name is "Scripted hazard · $0266". The "floor spears" label came from my 0345 adapter and verifier. |
| Incorrect compositor selectors? | The spear selectors are correct ($75/$76), but $91/$92/$70–$73 do not belong to the spears. |
| Incorrect assembly or coordinates? | The $76 rows are correct. The **default frame is the $75 seed**, whose pieces all sit at (0,0)/(0,−2) because positions are written only by $76. That is the 16×18 stack. |
| Incorrect palette banks? | **Yes, for the spears.** The spears use $3C (tips and shafts) and $3D (floor cap) only. Bank $33 belongs to the unresolved $91/$92 resource. |
| Incorrect frame selection? | **Yes.** 70 frames = 33 spear + 33 unresolved + 4 shared. The spears have 33: the seed plus 32 movement rows, and retraction replays those rows in reverse. |

My 0345 mistake: I matched the entity by base and origin string, accepted an automated mapping pass as proof, and
never compared its preview against the census assembly.

## Correct source (original arcade ROM, checked byte for byte by the adapter)

| Item | Address | Meaning |
|---|---|---|
| Seed program | selector $75, program $03E239 | 10 resident pieces: 2 columns × (cap + tip + 3 shafts), unpositioned |
| Movement program | selector $76, program $03E262 → handler $03C830 | position control, table $03CE30 |
| Columns | $03C846 / $03C852 | X = −8, then X = −24; both columns use the same four table offsets |
| Parking | $03C874 | zero offset → Y = $180 (piece hidden) |
| Row stepping | $0442BA… | row 0→31 extends, 31→0 retracts |
| Offset table | $03CE30 | 32 rows × 4 signed bytes; row 0 = (−2,0,0,0) … row 31 = (−64,−48,−32,−16) |
| Cap tile | $03C89A–$03C8B8 | round 3 only: D7 = $0A0D; +1 when column X = −8; +7 when record A5+$013E ≥ $3F |
| Placement | census `r3-0266` R3-S1 | constructor call $04B0E0, marker $46, slot A5+$0448, marker cell $10FB70; marker-$46 cells in record 54 |

Resulting caps:

| Records | X = −24 | X = −8 |
|---|---|---|
| < $3F (R3-S1, R3-S2 record 62) | $0A0D | $0A0E |
| ≥ $3F (R3-S2 records 63–64) | $0A14 (plain stone block) | $0A15 (plain stone block) |

The census sequence (`cody_pc090oj_0325_publication.floor_spear_sequence`) gives $0A0D to X = −8. That swaps
the caps in all 64 cap pieces. The census is read-only, so the adapter applies the ROM order and records the
difference (`census_corrections`). The swapped order breaks the brick pattern at the column seam; the ROM order is
continuous.

**Draw order.** The first PC090OJ entry has the highest priority (MAME `pc090oj.cpp`, as noted for Build 0249).
Each spear piece carries its SAT index, so the composite draws the cap over the rising tip. The same rule applies
to the other 0345 census families, which do not yet carry the index. That is outside this prompt's scope (see Open
points).

**Out of scope.** The +$38 path ($03C8BE and $04430C select selector $28) is a different three-column layout. The
census does not source-qualify it, and it is not integrated.

## Corrected inventory

The new family is **"Floor spears · marker $46 · $0266"**: key `object:env.floor_spears_0266`, resolved to the
**existing** manifest identity `marker.0x0266`. Nothing else resolves to that identity.

| Variant | Appearance | Frames | Caps |
|---|---|---|---|
| R3-S1 · spear tips + shafts · bank $3C | CONDITIONAL (source-qualified: record 54 marker cells, constructor $04B0E0 → A5+$0448; KF-105 CONFIRMED the live $0266/$46 actor in A5+$0448) | 33 | $0A0D/$0A0E |
| R3-S1 · floor cap · bank $3D | same | 33 | same |
| R3-S2 · records 62 · ×2 components | UNRESOLVED, **PROVISIONAL** (marker-$46 cells; no census-qualified constructor join) | 33 each | $0A0D/$0A0E |
| R3-S2 · records 63/64 · ×2 components | UNRESOLVED, **PROVISIONAL** | 33 each | $0A14/$0A15 |

- **Frame order:** `movement NN/32 · spears up P px (extend step N; retract step 65−N)`, 01…32, then the `seed`
  frame labelled "NOT a displayed pose". The default frame is movement 01.
- **Mapping components:** banks $3C and $3D have different ROM colours ($050162 / $0501C2), so each is its own
  mapping key and variant. The Genesis preview applies both mappings together and names any component that is
  still unmapped.
- **Where it appears:**
  - In the R3-S1 Test 3.0 workspace, the family is listed under This stage with an assembled preview. That
    workspace authors only Test 3.0 entities, so it is preview-only there, and the note says where to author it.
  - Frame stepping and manual mapping happen in **All sprites** in any classic stage, mapped game-wide.
  - The provisional R3-S2 variants appear only under All sprites.
- **`hazard.r3.0266`** is preserved exactly as it was: entity file, Test 3.0 bindings and Composer name. The
  adapter's 0345 `EXISTING_ENTRIES` claim is replaced by `NOT_FLOOR_SPEARS`.

## Before / after evidence

All files are in `analysis/graphics_optimizer/floor_spear_inventory_0346/`.

- **Before:** `before_0345_default_seed_16x18.png` (the seed that 0345 showed). The 0345 originals
  `census_environmental_actors_0345/1920x1080_09_floor_spears_unmapped.png` and `_10_floor_spears_added.png` are kept.
- **After:**
  - `1920x1080_01_r3s1_workspace_floor_spears_listed.png`: R3-S1 This stage.
  - `1920x1080_02…06_r3s1_movement_{01,08,16,24,32}.png`: representative movement states, arcade and Genesis.
  - `1920x1080_07_r3s1_seed_labelled_not_a_pose.png`.
  - `1920x1080_08_r3s1_tips_mapped_cap_unmapped.png` and `1920x1080_09_r3s1_full_genesis_composite.png`.
  - `1920x1080_10_r3s2_records63_64_provisional_caps.png`.
  - `census_vs_editor_r3s1.png`: the census assembly as recorded (top) against the editor preview (bottom).
  - `after_arcade_movement_states.png`.

## Native producer limitations

- The new keys are **not consumed** by any native producer. The production sprite generator output is
  byte-identical with both spear mappings authored. These are authored mappings pending a native producer.
- The live R3-S1 SAT path still colours base $0266 from the Test 3.0 bindings of the pooled entity
  `hazard.r3.0266` (0345 observed that generator output changes when those bindings are added). That path is
  unchanged.
- No producer, runtime assembly, audio or Layer B change was made.

## Verification

`tools/graphics_editor/verify_floor_spears_0346.py` ran in a real browser on a disposable Test 3.0 copy (results in
`results.json`). It checks:
- inventory and identity;
- appearance;
- bank ownership and SAT order;
- the R3-S1 workspace listing and preview;
- 33 frames, with the default not the seed;
- representative states that grow as the spears rise;
- manual mapping of both components with the Genesis preview equal to the mapping;
- the full composite;
- provisional R3-S2 variants, including the $0A14/$0A15 caps;
- no promotion into R3-S2;
- Undo, Redo, Save and Reload;
- existing decisions and the whole Test 3.0 progressive block unchanged;
- no JS errors.

Offline it also checks:
- all 33 R3-S1 arcade previews equal an independent census assembly, pixel for pixel;
- the census cap order differs from the ROM in all 32 rows;
- the composite paints only mapped colours;
- the saved profile passes v2 validation;
- the generator output is byte-identical;
- production profiles, the registry, the workload manifest, the census and the `hazard.r3.0266` entity file are
  byte-identical.

Regression results are listed in the AGENTS_LOG entry.

## Open points for Tighe

- Map the spear colours yourself, using All sprites from any classic stage.
- Decide whether the in-game R3-S1 spear colours should keep coming from the pooled `hazard.r3.0266` bindings.
- Decide whether Cody's census sequence should be corrected. The census is read-only for me.
- The other 0345 census families render overlapping pieces in reverse PC090OJ priority. This is a preview-only
  issue, unchanged here because of the floor-spears-only scope.
- **Candidate KNOWN_FINDINGS entry (not written):** "Floor-spear cap tile = $0A0D + (X = −8) + 7·(record ≥ $3F),
  round 3 only ($03C89A); the census sequence swaps the caps."
