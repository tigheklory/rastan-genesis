# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0175

# Build 0578: native scene reseed, legacy retirement, standard header, and X3 candidate

## 1. Recovered 0174 state

Work resumed on branch `rastan-direct-proposal` at HEAD
`ab046225f6be5abd0d90d286b4e276c885ee77e5`, counter 577. The protected baseline was
`dist/rastan-direct/rastan_direct_video_test_build_0577.bin`, 4,935,352 bytes,
SHA-256 `37ff19a45e23b9d05b8a04092c957712ce027b31745c593336252cc39efdab6d`.
Its status remains `AWAITING TIGHE GAMEPLAY VERIFICATION`.

The 0574 selector-0 path, 0575 selector-1/2 path, and 0577 retained-row path were
preserved. Concurrent Palette Composer, Bestiary, audio, and research work was not reset,
cleaned, or incorporated into this task.

## 2. Scene-reseed conversion

The semantic cut is the completed arcade scene/record/package/camera decision at retained
`0x0503DC/0x0504FA`. The new producer in `tilemap_hooks.s` selects the completed owner record,
derives the visible logical top from the final camera, selects 32 final-native rows through
the generalized row map, and copies each 64-word row into the existing 64x32 physical Plane-A
staging ring.

Only after each complete row is copied does it install its exact logical-row and owner-record
tags. It then marks all Plane-A rows dirty and releases presentation eligibility. Plane B keeps
its independent compact native scene-fill product and is copied only when the existing
scene-entry pending byte requires it.

The retired chip tail is the 64-event selector replay, descriptor-source rewind/rebuild,
authored-descriptor lookup, metatile lookup/decode, per-cell palette/LUT realization, and
PC080SN-shaped destination traversal. No new hidden map or runtime chip model was introduced.
The final routine occupies 252 linked bytes (`0x07089A..0x070995`); it adds no new linked data.

## 3. Scene-reseed equivalence

`verify_plane_a_scene_fill_maps.py` compares final words, physical placement, and provenance,
not merely hashes. It passed for records 0, 16, 22, 23, 39, and 45, corresponding to R1-S1,
R1-S2, R1-S3, R2-S1, R2-S2, and R2-S3:

- 24,576 scene Plane-A cells;
- 12,288 Plane-B scene cells;
- 3,072 scene-origin projections;
- 204,800 checkpoint/respawn Plane-A cells;
- 23,552 checkpoint-origin projections;
- 753,664 logical-row/owner provenance cases.

Natural entry and direct start use the same completed-record/final-camera row selection. The
direct R1-S2 derivative changes only the established start selector and natural R1-S2 audio
initialization byte.

## 4. Provenance initialization and R1-S2 interaction

Content is copied first; logical and owner tags become visible afterward. The retained-row
gate passed 3,200 whole rows, 184,320 selector-0 composite rows, 2,944 exact-owner no-copy
cases, 2,944 different-logical materializations, 2,944 different-owner materializations, and
512 reversal rows across 16->17, 17->18, 20->21, and 21->22. This includes row 0/32 physical
aliasing and ring wrap. It proves the semantic correction but does not replace Tighe's gameplay
acceptance of the previously reported R1-S2 downward stale-row defect.

## 5. Complete old-data consumer census

| Structure/path | Bytes | Production consumers after | Disposition/reason |
|---|---:|---:|---|
| `authored_descriptor_visuals.bin` | 922,944 | 0 | Unlinked; retained only as offline compiler/verifier evidence. |
| `pc080sn_native_metatile_index.bin` | 392,702 | 0 | Unlinked; retained as offline legacy-equivalence oracle. |
| `pc080sn_native_metatile_records.bin` | 302,912 | 0 | Unlinked; retained as offline legacy-equivalence oracle. |
| `pan_row_maps.bin` | 32,952 | 0 | Unlinked; retained as offline retained-row oracle. |
| `scene_fill_maps.bin` | 49,336 | 0 (already analysis-only) | Kept outside ROM for scene/checkpoint equivalence. |
| `record_native_maps.bin` | 410,152 | 0 (already analysis-only) | Kept outside ROM for equivalence. |
| selector-0 fallback body | code only | 0 | Production-disabled; native selector-0 is unconditional. |
| selector-1/2 fallback body | code only | 0 | Production-disabled; native selector-1/2 is unconditional. |
| retained descriptor/pan materializer | code only | 0 | Production-disabled; generalized final-native rows are unconditional. |
| scene-reseed descriptor reconstruction | code only | 0 | Removed from the production route. |
| package/context compiler products | varies | live where required | Retained for VRAM residency/package installation, not legacy row realization. |
| broad arcade source/lookup products | varies | offline verifier or other live subsystems | Not removed without subsystem-specific zero-consumer proof. |

`verify_plane_a_legacy_retirement.py` checks assembly declarations and the final symbol map.
The legacy production-consumer count is four before conversion and zero afterward. No retired
asset symbol is present in `apps/rastan-direct/out/symbol.txt`.

## 6. Exact retired structures

| Structure | Old linked bytes | New linked bytes | Savings |
|---|---:|---:|---:|
| `authored_descriptor_visuals.bin` | 922,944 | 0 | 922,944 |
| `pc080sn_native_metatile_index.bin` | 392,702 | 0 | 392,702 |
| `pc080sn_native_metatile_records.bin` | 302,912 | 0 | 302,912 |
| `pan_row_maps.bin` | 32,952 | 0 | 32,952 |
| **Total** | **1,651,510** | **0** | **1,651,510** |

## 7. Exact retained structures and why

- `record_native_row_maps.bin` (219,688 bytes): final Plane-A rows used by ordinary,
  retained/no-publication, and scene-reseed paths.
- selector-0 native products (245,672 bytes): 552 metadata, 5,888 visual IDs, 194,560
  visual pool, 5,376 collision IDs, and 39,296 collision pool.
- selector-1/2 native products (33,704 bytes): 552 metadata, 512 visual IDs, 25,088
  visual pool, 512 collision IDs, and 7,040 collision pool.
- `plane_b_scene_fill_maps.bin` (24,760 bytes): independent compact Plane-B scene entry.
- `pc080sn_plane_b_visual_records.bin` (2,802 bytes): live dynamic Plane-B descriptor products.
- Offline scene, record, pan, authored-descriptor, and metatile oracles remain generated where
  verification needs them, but are not linked into the ROM.

## 8. Linked-size accounting

Build 0577 was 4,935,352 bytes (`0x4B4EB8`). Build 0578 is 3,296,952 bytes
(`0x324EB8`), a net reduction of 1,638,400 bytes (`0x190000`). The four retired assets account
for 1,651,510 raw bytes. The exact 13,110-byte reconciliation is aggregate replacement
code/layout/alignment growth relative to those removed payloads; it includes the 252-byte native
reseed routine. New linked data is zero because the generalized final-row product already existed
in 0577. Build 0578 is 897,352 bytes (`0xDB148`) below 4 MiB.

## 9. Header correction

The canonical ROM directly verifies as:

- `$100-$10F`: `SEGA MEGA DRIVE `;
- `$110-$11F`: `(C)TAITO 1987   `;
- domestic and overseas titles: `RASTAN`, each space-padded to 48 bytes;
- serial `$180-$18D`: `RDVD00000000  `;
- I/O `$190-$19F`: `J` plus 15 spaces;
- ROM start: `0x00000000`;
- ROM end: `0x00324EB7`;
- work RAM: `0x00FF0000..0x00FFFFFF`;
- SRAM field: 12 spaces (no cartridge SRAM declaration);
- region: `JUE` plus 13 spaces.

## 10. Dynamic ROM-end mechanism

`postpatch_startup_rom.py` writes fixed-width standard fields after the final byte layout is
known, writes `len(rom)-1` to `$1A4`, and only then recomputes the Sega checksum. The assembler
header uses deterministic fixed-width placeholders rather than a fragile variable-length field.
`build_subround_variant.py` also recomputes the checksum after its declared selector/audio-byte
edits; this prevents direct-start derivatives from inheriting a stale canonical checksum.

## 11. Sega checksum verification

Canonical stored checksum: `0x0182`. Independent big-endian 16-bit sum over `$200..EOF`:
`0x0182`. ROM end `0x00324EB7` equals actual size minus one.

## 12. Ordinary-ROM 4 MiB gate

`verify_canonical_rom.py` now rejects an ordinary `SEGA MEGA DRIVE ` image above `0x400000`
and reports actual/excess bytes. It also checks every required field offset, dynamic ROM end,
normal work RAM, blank SRAM declaration, region, and checksum. Build 0578 passes at
3,296,952 bytes.

## 13. MAME and focused results

The Makefile-owned Genesis NTSC MAME gameplay-entry gate passed: credit, start, Round 1 READY,
fixed Plane B, record-0 Plane A, player control, and 240 post-entry frames. Address errors, bus
errors, illegal instructions, and crash-handler entries were all zero. The mandatory 30-second
trace is `states/traces/rastan_direct_video_test_build_0578_mame_30s_20261122_210705`.

The existing phase-epoch diagnostic gate still reports its known FAIL/warning while the current
nine-epoch transition gate passes. Build 0578 was preserved with ledger status
`canonical=PASS entry=PASS epoch=FAIL`; this is not concealed and is why automated evidence does
not constitute gameplay acceptance.

Static focused results: selector-0 2,944 visual columns / 2,688 collision columns / four
transition maps PASS; selector-1/2 256 visual and collision rows plus 128 transform checks PASS;
retained-row/reversal checks PASS; R1-S2 ownership transitions PASS.

## 14. Build 0578 family

All artifacts are 3,296,952 bytes:

| Artifact | SHA-256 |
|---|---|
| `dist/rastan-direct/rastan_direct_video_test_build_0578.bin` | `b1dd2c0d1e03cc14414074c9cdb6dcc991a3ef2b9b98602c3e974921675433b1` |
| `dist/rastan-direct/rastan_direct_video_test_build_0578_d.bin` | `dbb4f6a0d78df92aa3583a27420e96c908c4abd2750990e08000780eb3921871` |
| `dist/rastan-direct/rastan_direct_video_test_build_0578_s.bin` | `4982b7b12a8a661fbdf149b76f97d1ebc37e4bc99897138beb2508a3e57a590b` |
| `dist/rastan-direct/rastan_direct_video_test_build_0578_do.bin` | `f850b0c2508fbc163b0cddf40c334175820dd77006e965ff881ae7529917c2e6` |
| `dist/rastan-direct/rastan_direct_video_test_build_0578_c.bin` | `fec801008166f726b70b228b331c7027ea3733af80402464ef2e8ad24f1ecda1` |
| `dist/rastan-direct/rastan_direct_video_test_build_0578_full_hud.bin` | `2abfe525c268242e39313fe5e448741450bbd803d4ace63badcfa5036b7a285a` |
| `dist/rastan-direct/rastan_direct_video_test_build_0578_invincible.bin` | `d3cdbfe14096dcc86cfca658a5e8ea54ad52efa16db584c60ebeed40ffda6411` |
| `dist/rastan-direct/rastan_direct_video_test_build_0578_S1-2.bin` | `c6aec405ef2d1a52e7eda813f29c53831c1c5b1f3d62bbd40f897088ef8a968f` |

## 15. Candidate status

Build 0578 is the `FIRST POST-MIGRATION MEGA EVERDRIVE X3 CANDIDATE` and is
`READY FOR TIGHE MEGA EVERDRIVE X3 LAUNCH TEST`. It remains
`AWAITING TIGHE REAL-HARDWARE/GAMEPLAY VERIFICATION`. This does not claim Error 45 fixed or
the R1-S2 stale-row history human-accepted. EX-SSF, Test 2.0 decisions, Palette Composer, and
audio were not changed. Counter is 578; no push was performed.

Exact next step: Tighe launches the canonical 0578 image on the real X3, then gameplay-tests
R1/R2 scene transitions, checkpoint/respawn reseeds, and R1-S2 upward/downward retained-row
movement using the canonical and direct R1-S2 artifacts.

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0175
