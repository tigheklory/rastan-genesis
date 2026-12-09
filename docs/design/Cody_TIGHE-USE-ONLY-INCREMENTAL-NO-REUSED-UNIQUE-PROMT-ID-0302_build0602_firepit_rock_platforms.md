# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0302

Cody · Test 3.0 · baseline Build 0601 on aa6cafe8 with prior local changes. Tighe confirmed the swinging rope and its original grab and swing behavior. Rope colors are deferred. This extends the original PC090OJ compositor evidence in the 0207 and 0208 audits. KF-068 remains HIGH for native video ownership, KF-104 governs the accepted terrain and KF-105 establishes the separate rope fault. OPEN-017 remains open.

## Platform identity and first divergence

These are PC090OJ sprites. At live cursor 56, the $6E actor in A5+$0488 reaches state $15 and arms A5+$0288 through $041752/$041774. Controller $04AF1A installs the $6F and $70 actors in A5+$03C8 and A5+$0408. Their base is $09EA. Paired original arcade and Genesis NTSC MAME runs activate all three field actors and advance from $F7 to $F6. The Genesis actor marker pointers are already $FF3350/$FF3360/$FF3368, the correct counterparts to arcade $10F350/$10F360/$10F368.

The original publisher $041E30/$03EFBE calls $03D054. Its mode-0 $F7 publication seeds four entries with $09F3/$09F5/$09F2/$09F4, bank $3C. In R3-S1, $F6 reaches $03C636 and $03C674, changes four positions, and carries those previous tile and attribute words forward. Entry slots beyond the first four remain parked. At live cursor 56 column 47 all four source codes remain present in arcade sprite attribute RAM, and none appear for the platform in the 0601 native queue. The compiler had substituted adjacent selector $F5 as the preceding full-frame seed.

## Correction

The existing native cut is the original actor/piece expansion below $03D054 that would write the chip's object RAM. The offline frame compiler now emits a second mode-0 $F6 position bank for each orientation, using the four pieces from $F7 and the 17 source rows at $03CABC. $FF position values park their pieces. The existing universal helper selects that bank only for Round 3 base $09EA, state $15, markers $6E–$70, compositor 0 and selector $F6. Other consumers of $F6, including the earlier cave prop, retain their previous frames. The existing lane, graphics residency, bounds and VBlank SAT path consume the corrected output.

Files changed are the frame compiler, its independent verifier and pc090oj_hooks.s. The verifier checks both orientations across all 17 steps and retains the generic subframe checks. The mode-2 $27/$28 checkpoint hunters at $71/$72 are a separate branch and remained parked in the controlled checkpoint test. Their existing selection is preserved.

## Runtime verification

At live cursor 57, column 8, the controlled camera fixture brings the original actors' published pieces into view. The original arcade and Genesis NTSC readers examine the actual sprite attribute tables. The Genesis reader also compares resident pattern bytes to the existing native sprite assets and limits slot ranges to the sprite allocation.

- Build 0601 yielded zero matching rock pieces in the native SAT samples despite the same active actor movement. In the normal Build 0602 direct-start fixture, two descending samples and one rising sample matched the arcade position program after hardware clipping.
- The invincible Build 0602 fixture moves the camera farther, keeping more of the actors in view. It yielded 10 descending and 25 rising matching hardware SAT samples, including 10 complete four-piece samples. At stable camera position, the rising top edges follow the arcade in two-pixel steps, for example Y=162 at step 15, Y=148 at step 8 and Y=134 at step 1. Fifty sampled step-16 states had no rock pieces for the parked actor. Applicable source SAT entries in the paired arcade run match the same step geometry.
- Build 0602 matched the earlier Plane B ring at cursor 56/26, both terrain rings and CRAM at the held fortress state, and 0601's rope activation and nine-piece SAT publication. Controlled camera checks did not test riding a rock platform with player input.

Evidence and scripts are under `states/traces/build0302_graphics/`. Reproduction for the invincible fixture uses `CHECKPOINT_SECTION=53 CASES='57,8' ROPE_HOLD=320 FORTRESS_MOTION=vertical ROPE_VERTICAL_DISTANCE=196 ROPE_SAMPLE_MAX_Y=245 ROCK_ARCADE_ASSIST=1 RUN_SUFFIX=-invincible bash states/traces/build0302_graphics/run_fortress.sh 0602` after loading the toolchain. The arcade assist matches the permanent invincible derivative's original damage flag during the extended hold. Use `verify_platforms.py 0602 invincible` for the sprite-table comparison. The default normal direct start is unassisted.

## Build 0602

Counter `601 → 602`. Build 0602 uses Test 3.0 from the unchanged effective profile SHA-256 `44a1fe074249586349a240463740c0de5ac02dcb5f77d37793be7673d2fbe7ed`. The 235 opcode replacements and canonical coverage delta `0x3B000` are unchanged. Canonical, gameplay entry, representative epoch, palette, 30-second Genesis NTSC MAME and full normal/invincible family checks passed.

| Artifact under dist/rastan-direct | Bytes | SHA-256 |
| --- | ---: | --- |
| `rastan_direct_video_test_build_0602.bin` | 3,886,776 | `83beb7357cea847010851e471055b17e3fd087cb29d257f60eacf332d17ce270` |
| `rastan_direct_video_test_build_0602_S3-1.bin` | 3,886,776 | `0f29c7792991f4f4ddc7d890813e320e38fc0f8fb89dd3fa36ec48447eb48d81` |
| `rastan_direct_video_test_build_0602_c.bin` | 3,886,776 | `ab349eff63ddf8d2dfb82dca5c2a44e51e9e4642b258d5c49bfd11f11104dc77` |
| `rastan_direct_video_test_build_0602_d.bin` | 3,886,776 | `6d5faec16ac7e961ded5bdf659b2f62a58f16d151deb71162472d8aaa63be780` |
| `rastan_direct_video_test_build_0602_do.bin` | 3,886,776 | `f1a036a4ab184cd9079b9fe81f052e1c35d04310c8b1a83adf5bf42dd24b6ed3` |
| `rastan_direct_video_test_build_0602_full_hud.bin` | 3,886,776 | `f0a63219f30d2822c57101591e26f7ecb2a14bd123d2ce8afeb77319bb7687e1` |
| `rastan_direct_video_test_build_0602_invincible.bin` | 3,886,776 | `87ba44cf40f6114128852cf6ea47b5eb7477e0154437aed5e431f322f58f57b1` |
| `rastan_direct_video_test_build_0602_invincible_S3-1.bin` | 3,886,776 | `e0e618a0a2d876c235026e7b218284e688243f759450a08da488fe26bdc17f4f` |
| `rastan_direct_video_test_build_0602_s.bin` | 3,886,776 | `adcf11d542bfa3bc0c315e93c5adaa0dc8de6addea2d0991eda53c9c5ece615f` |


## BlastEm acceptance

At the exterior firepits, watch the rocks rise above the flame surface and sink back in. Land on a rock, ride it, and jump off to verify its visible surface follows the original collision. Recheck the swinging rope and fortress on the same run if convenient. Acceptance, natural riding, hardware testing and any separate palette corrections remain open. STOP after the bounded platform repair. No commit or push.
