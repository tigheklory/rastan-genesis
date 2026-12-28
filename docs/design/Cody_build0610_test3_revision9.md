# Build 0610 | Test 3.0 revision 9

The production profile is `analysis/graphics_optimizer/editor_policy/Test_3_0.json`, revision 9, SHA-256 `c10ef9f5c3294925fdc14b78fa8f528d76d68718fb21ac7f3576a3bd162d4a74`. Source HEAD `5e3f8237` also has the uncommitted 0608 palette integration and concurrent editor work. The Makefile regenerates its profile-dependent CRAM exports, reindexed sprite region, lookup tables and native frame products. Palette Composer's saved-profile cache already invalidates on file timestamp, size or inode changes.

## Native mapping coverage

The new compiler consumes the saved R1-S2 falling water ($4F), ceiling press ($4C), sliding hazard ($3E), and pulsing column ($3F) mappings. The spike plate still uses its independent cap and body maps and its R1-S2 override. Each family selects a compact table once at the existing native compositor using the retained actor identity, state, selector, marker and effective bank. Any piece whose code or palette diverges keeps its existing mapping. The selected variant supplies both the native indexed payload and SAT palette line without modifying animation, placement, collision, activation or lifetime.

The floor spear's visible $76 path is qualified by original marker $46, state $1D and the R3-S1 stage plus the exact bank. Code $0266 uses the authored map. $0267 lacks source pens 7 and 9. The two R3-S1 caps $0A0D/$0A0E lack pens 1, 8, 10 and 12. Those three tiles retain the previous production path. No colors were guessed, and the provisional R3-S2 cap placements were left alone. The $75 constructor seed and the pooled research entity keep their earlier path.

Gameplay reward kinds 1–11 consume their saved game mappings on the original bank-$30 reward path. The existing mode-2 producer checks original family 12, state $0F and selector-to-kind agreement. This includes revision 9's changes to kinds 4, 5, 6, 7 and 10. Other arcade banks and any prior R3-S1 scoped mapping keep their existing behavior. Kinds without a saved root mapping are outside this update.

Both paths attach to the existing semantic sprite emitters above VBlank. Original arcade compositor expansion and the PC090OJ object-RAM tail remain bypassed by compiled geometry, the native queue and direct SAT publication. No new compatibility shadow, runtime pixel conversion or CRAM writer. The previous R3-S1 overlay remains byte-identical. ROM sprite payload growth is 11,520 bytes, and the existing aligned ROM layout grows by $8000. The Makefile's Test 3.0 coverage expectation was updated to reflect the linker boundary.

## Build and verification

All 20 artifacts are 3,952,312 bytes and remain within the standard linear 4 MiB cartridge format. The canonical, boot, gameplay-entry and Round 1 epoch gates passed. The 30-second Genesis MAME trace completed. The standalone invincibility verifier confirmed the startup gate and zero unrelated payload differences. The 18 direct-start derivatives passed their selector, invincibility and checksum checks. Round 4–6 retain 0608's native terrain limitations.

The linked ROM checker compared 99 authored entries against their source nibbles, saved target indices and native table entries. Three fallback tiles had zero mapping entries. Controlled Genesis NTSC MAME tests observed the plate and press on Line 0, R1-S2 falling water on Line 1, slider and column on Line 0, available spear tip on Line 0 and reward kinds 4, 5, 6, 7 and 10 on their authored lines. These checks verify publication given the staged actor. They leave natural gameplay timing and visual acceptance for Tighe. Evidence is in `states/traces/build0610_test3_revision9/`.

Build 0609 and its variants were preserved. It passed boot and selector gates, but MAME found the environmental descriptor lookup used an indexed displacement that assembled to a 68020 extension. Build 0610 splits that address calculation into 68000 instructions and passed the same fixtures.

Changed source files are `apps/rastan-direct/Makefile`, `apps/rastan-direct/src/pc090oj_hooks.s`, and `tools/graphics_editor/gen_reindexed_pc090oj.py`. Standard build products and the numbered ledger refreshed. The saved profile, editor authoring files, Layer B source and earlier numbered artifacts were preserved. OPEN-006 and OPEN-024 remain open. KNOWN_FINDINGS Option A. No commit or push.

## ROMs

| Variant | File | SHA-256 |
| --- | --- | --- |
| Canonical | [rastan_direct_video_test_build_0610.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0610.bin) | `57446e103732184db52e9b5e4f5a55e963c028279f56dfb70dfd94310aee20f3` |
| Full-game invincible | [rastan_direct_video_test_build_0610_invincible.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0610_invincible.bin) | `89e6a8c8cb1b15680daa8ed45845735e1359840a291035688cdba896acde9ee6` |
| R1-S1 invincible | [rastan_direct_video_test_build_0610_invincible_S1-1.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0610_invincible_S1-1.bin) | `89e6a8c8cb1b15680daa8ed45845735e1359840a291035688cdba896acde9ee6` |
| R1-S2 invincible | [rastan_direct_video_test_build_0610_invincible_S1-2.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0610_invincible_S1-2.bin) | `ab55c12a77ea4bf6a8679d5e810c9a68ede0289b739041f56e9fbd502438081f` |
| R1-S3 invincible | [rastan_direct_video_test_build_0610_invincible_S1-3.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0610_invincible_S1-3.bin) | `4b6048ddab5a6adb8f998e3ecb26c0b8b6b86bdc288c768e369804ab7564a4b6` |
| R2-S1 invincible | [rastan_direct_video_test_build_0610_invincible_S2-1.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0610_invincible_S2-1.bin) | `379e1fc8af11c8bab5c42638fa7bcb148cc062d5a390ef0780ec5c5f6b005195` |
| R2-S2 invincible | [rastan_direct_video_test_build_0610_invincible_S2-2.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0610_invincible_S2-2.bin) | `aacff6790e5044c04b460c776ac085abbcad8a606c43d0923299c98856895285` |
| R2-S3 invincible | [rastan_direct_video_test_build_0610_invincible_S2-3.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0610_invincible_S2-3.bin) | `829493bd42ed1f5bac7eacb85366aaca0ea899888f8c61093d22837ec5355eac` |
| R3-S1 invincible | [rastan_direct_video_test_build_0610_invincible_S3-1.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0610_invincible_S3-1.bin) | `7be4976a10dba8d6b383abfe0ed1cba799e8e73b5c098a29a54c2f2d341b3937` |
| R3-S2 invincible | [rastan_direct_video_test_build_0610_invincible_S3-2.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0610_invincible_S3-2.bin) | `fbd83d3ade3712a33748c3f8a239fac22fd80ef8a0436e277b609b1bfedf1ef8` |
| R3-S3 invincible | [rastan_direct_video_test_build_0610_invincible_S3-3.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0610_invincible_S3-3.bin) | `c56084cc91228b8ed2c753e246b9e51c79e0cd9c4bf7644ea5ef0f144bfc04a4` |
| R4-S1 invincible | [rastan_direct_video_test_build_0610_invincible_S4-1.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0610_invincible_S4-1.bin) | `745b285aa6b5a404f6642f0e7cd57307191d2cfc900810845399aa673e4c14bb` |
| R4-S2 invincible | [rastan_direct_video_test_build_0610_invincible_S4-2.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0610_invincible_S4-2.bin) | `3ed82e48b7c4bdb09f5415a2c95ccea17273ab7726ef480d3d3917ed7a164cb3` |
| R4-S3 invincible | [rastan_direct_video_test_build_0610_invincible_S4-3.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0610_invincible_S4-3.bin) | `3783f042e9f997c36e16f6c88a25881cc60236990170508ec0aefdbdebe7733b` |
| R5-S1 invincible | [rastan_direct_video_test_build_0610_invincible_S5-1.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0610_invincible_S5-1.bin) | `16019ee784406e247a242fecc0370bb9fb851e7cc3eae0eacdbb3dfcfba2d648` |
| R5-S2 invincible | [rastan_direct_video_test_build_0610_invincible_S5-2.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0610_invincible_S5-2.bin) | `1d72810f1595415b8ce42a56a8826b73faeb13dcd145d8531bd20028fae3ce54` |
| R5-S3 invincible | [rastan_direct_video_test_build_0610_invincible_S5-3.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0610_invincible_S5-3.bin) | `7a79799d01901576f1a25ab588d8b1ac71b27c4a9977f2b56306949d6f808696` |
| R6-S1 invincible | [rastan_direct_video_test_build_0610_invincible_S6-1.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0610_invincible_S6-1.bin) | `5e953e99b4e4ad266d585bccc66c90aa91799ee4102b390cd76f66ce033501c7` |
| R6-S2 invincible | [rastan_direct_video_test_build_0610_invincible_S6-2.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0610_invincible_S6-2.bin) | `c3d1ade9e4533ff48661047599e563a1b5396fe1c4c2fad4809f01792f92103d` |
| R6-S3 invincible | [rastan_direct_video_test_build_0610_invincible_S6-3.bin](../../dist/rastan-direct/rastan_direct_video_test_build_0610_invincible_S6-3.bin) | `7db2632bb59b39062f1b8b1cfd557994ec6f1b99f4543c59ecfd60d621b2c53c` |
