# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0184

Cody · Round 3 display handoff · 2026-11-24

## Failure and correction

Build 0582 reached playable R3-S1 state while the Genesis VDP remained disabled. At the retained gameplay-fill return (arcade `$050482`, Genesis `$05067E`) the live stage was 46 and the descriptor cursor was 47. The legacy strip helper's gameplay ownership test accepted relocated sources in `[$D31C,$10B1C)`. The R3-S1 fill issued 64 calls with sources `$10B1C` and `$1131C`. Both take the rejection branch at Genesis `$072A14`. The helper never armed native gameplay entry. The post-camera hook at arcade `$050538` (Genesis `$05073A`) then returned on frontend ownership. Readiness stayed on hold, and the VBlank completion helper kept programming VDP register 1 to `$34`.

The existing `fg_boundary_install_post_reseed` now acquires gameplay ownership when the retained gameplay fill finishes under an active presentation hold, the owner is still non-gameplay, and the retained stage is in the compiled record range. It arms deferred presentation before calling `load_scene_tiles(1)`, clears the consumed package-reseed flag, and requests the existing post-camera two-plane reconstruction. The legacy strip output is superseded there. The existing VBlank completion enables the display only after the final names, scroll, CRAM and SAT have been published.

The semantic cut is the completed gameplay fill before the retained camera assignment, with final names still owned by the existing post-camera native producer. This fix changes the native ownership handoff and removes the outside-strip address range as a prerequisite for that handoff. The existing shared strip writer remains for its established consumers, including frontend and legacy preload paths. No new arcade patch site, chip-specific translator, or compatibility buffer was added. Stage geometry, collision, authored palettes, sprites and audio retain their existing producers.

## Genesis NTSC MAME evidence

Both S3-1 comparisons sampled frame 650 with stage `$002E`, cursor `$002F` and player X `$00A0`.

| Check | 0582 | 0583 |
| --- | --- | --- |
| VDP register 1 and readiness | `$34`, display off, hold 1 | `$74`, display on, readiness 0 |
| Scene and active Plane A record/package | Frontend, 0/0 | Gameplay, 46/9 |
| Plane A staging and VRAM | Equal, 2,048 nonzero tile references from the wrong owner | Equal, 2,048 nonzero tile references |
| Plane B staging and VRAM | Equal, 32 nonzero tile references, native R3 package absent | Equal, 2,048 nonzero tile references |
| Pattern residency | Native R3 package absent | All 215 unique A and 593 unique B referenced slots byte-match the linked package patterns |
| CRAM nonzero entries, excluding index 0 on each line | 15 / 15 / 11 / 14 | 15 / 15 / 14 / 14 |
| Published SAT links | 30 entries | 55 entries |
| MAME snapshot | Black | Visible terrain, background and sprite output |

Existing tools reused were the subround builder, MAME gameplay-entry and epoch gates, and the palette subround runtime capture. The capture gained optional fixed-frame staging and debugger evidence because its historical appearance latch precedes live scene publication. No separate tool was created. Durable evidence is under `states/traces/build0582_promt0184_strip_selection`, `states/traces/build0582_promt0184_display_proof` and `states/traces/build0583_promt0184_display_proof`.

Canonical, R1 gameplay-entry, six representative R1 epoch cases, native scene-fill, retained-row and collision equivalence gates passed. The mandatory Genesis NTSC smoke trace completed with no unmapped addresses reported. No long performance tests were run. The direct-start capture establishes the R3-S1 reveal. The natural R2-boss exit and R3 respawn have not been replayed in 0583, and the image is not certified arcade-color-accurate.

## Delivery

Starting HEAD `eba7ed092d85e13b373dfdb4ce469a73850dfafc`. Counter 582 → 583. Both ROMs are 3,624,632 bytes. Canonical manifest reports 235 opcode replacements. Build 0582 was preserved.

- `dist/rastan-direct/rastan_direct_video_test_build_0583.bin` — SHA-256 `13e475b9b3baf868ac9e193222390d76336da44d5ea00965e47264d0be7816da`
- `dist/rastan-direct/rastan_direct_video_test_build_0583_S3-1.bin` — SHA-256 `417d0b30401040ec0dc3d203b513ac54c287bc656dff7e02f17c55fa82b5a8fd`

Task source changes are in `apps/rastan-direct/src/fg_tile_cache.s` and `tools/mame/scripts/palette_subround_runtime_capture.lua`. The assembly edit sits on top of the existing uncommitted Build 0582 integration. No commit or push.

USER MUST VERIFY. Start the S3-1 derivative and check that terrain, background and Rastan appear after ROUND 3 READY and after losing a life. On the canonical build, confirm the same reveal after naturally defeating the Round 2 boss. No further blocker to the initial reveal was found in the direct-start capture.
