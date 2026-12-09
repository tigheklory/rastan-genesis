# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0297

Cody · Test 3.0 · baseline Build 0593 at HEAD `aa6cafe8` plus its existing worktree changes. Tighe accepted the cave-to-masonry Layer B correction. Applicable findings are KF-068, KF-079 and KF-098–101. OPEN-006 and OPEN-017 remain open. The existing Test 3.0 profile and palette registry are input authority. No authored decision changes.

## Root cause and correction

Build 0593 stops selecting authored terrain CRAM as soon as Plane A's active cursor reaches 56. At that point the original selector-0 ring still contains outgoing record-55 masonry. Incoming record 56 also falls back to legacy foreground bytes for every use outside the L0 ground bindings. Reconstructing a vertical row could read one unwritten column from the new record because the runtime treated the next-column cursor as inclusive.

The compiler now resolves the existing Test 3.0 masonry and exterior A bindings for the full 56–58 overlap package and retains record 54/55 patterns. The existing native package install and VBlank name publication own graphics and name transfer. The corrected vertical row split uses the next published column as the first still-unwritten column. The PC080SN semantic cut stays at the original camera and producer decision, and the hardware-specific name write tail stays retired.

CRAM selection uses the camera staged for the same VBlank and the original next-A-column cursor to unwrap it. The transition point is X=176 relative to the start of record 56, the same aperture coordinate for original seeds 46, 50 and 52. Within the approved all-Y gap the outgoing bank-2 A uses and incoming B are both hidden. L3 masonry and fire colors remain stable. Reversal restores the outgoing L2 row before bank-2 bricks return. The source audit established the seed-local thresholds at X=4784/2736/1712. Original `$059DE8` still selects and holds the sunset valuation at A5+`$13AE`. The existing current/held mode-8 writer still drives fire.

Sunset's approved binding is an exact permutation of the 16 B pens. The compiler serializes the approved L2 words in original B pen order, preserving the approved displayed colors while retaining the 0296 B packages, names and pattern payloads. No new palette combination was authored.

## Residency and palette ownership

The approved outgoing record 55 uses 71 distinct A slots. Incoming record 56 uses 128, including 67 shared patterns for a union of 132. The complete overlap package uses 160 of the existing 676 A slots. It retains all 84 code-to-slot mappings from the preceding package, including both outgoing backing records. The existing A uploader loads the additional patterns before the incoming column can reference them. All 23 B packages match the outgoing build's name mappings, upload slots and indexed bytes.

The original A cursor and camera have separate roles. At original seed 52, cursor 56 was already active before X=164 relative to the record origin. The approved L2 transfer point is X=176, inside the all-Y aperture between the last bank-2 visibility and first exposure of the background. L3 stays masonry/fire-owned across the exchange. The selected sunset row is the last valuation from the retained arcade writer. Compiled rows 3–6 preserve the approved sunset colors in the existing B pen order. The verified fixture uses row 4. At the reverse sample X=168, the A frontier remains six columns into the new record and L2 has already returned to masonry.

## Runtime verification

Five original arcade and Genesis NTSC MAME pairs used the same original section-53 checkpoint request and forced camera requests at the original dispatcher. All five matched 2,048 Plane A cells and 2,048 Plane B cells including referenced VRAM pattern bytes and name attributes. Actual CRAM matched the authored valuation in every sample.

| Sample | Local X | Raw Y | Next A column | Verified L2 owner |
| --- | ---: | ---: | ---: | --- |
| Before handoff | 164 | 0 | 1 | Masonry |
| Overlap | 272 | 0 | 15 | Sunset |
| Reverse after passing handoff | 168 | 0 | 6 | Masonry |
| Incoming rocks and outgoing masonry | 360 | 0 | 26 | Sunset |
| Same overlap after vertical movement | 360 | 488 | 26 | Sunset |

Matched Build 0593 baseline captures had 32 wrong foreground palette/pattern bindings at X=164 and 360 at X=360. Build 0594 had zero. Baseline L2/L3 also differed from the approved expected values in 30 and 22 CRAM words respectively, while L0/L1 matched in both comparisons. MAME separately verified the invincible direct start reached controllable R3-S1.

Reproduce using `bash states/traces/build0297_graphics/run_controlled_exterior.sh` and `python3 states/traces/build0297_graphics/verify_exterior_vram.py`. The fixture coverage uses controlled camera inputs. It does not cover continuous human traversal, exceptional background frontiers outside the original overlap audit, later violet cliffs and fortress presentation, or real-hardware visual timing.

## Build 0594

Counter 593 → 594. All delivery ROMs are 3,886,776 bytes. Canonical, gameplay entry, R1 epoch, mandatory 30-second Genesis NTSC MAME and standard same-number family gates passed. Canonical coverage is `$3B4EB8` with 235 opcode-replacement sites. Test 3.0 SHA-256 is `44a1fe074249586349a240463740c0de5ac02dcb5f77d37793be7673d2fbe7ed`.

| ROM | SHA-256 |
| --- | --- |
| `dist/rastan-direct/rastan_direct_video_test_build_0594.bin` | `864cfc27ded93fe80f7ad8b9e1b7b7c38eea6da64385a8184d8421cc3b9d7d6e` |
| `dist/rastan-direct/rastan_direct_video_test_build_0594_S3-1.bin` | `4a860f0c98f3a9dfbf9f06c8d95042b0a6104a7df57ab3247a4e9c5a070b2699` |
| `dist/rastan-direct/rastan_direct_video_test_build_0594_invincible_S3-1.bin` | `bc430c04d406d06517c283629d86a820ec1f024540a5575001578d9df5dd0a37` |

Production changes are limited to `apps/rastan-direct/src/dma.s`, `apps/rastan-direct/src/tilemap_hooks.s` and `tools/translation/compile_pc080sn_genesis.py`. No remap spec edits, palette authoring or push. Local source and documentation changes remain uncommitted.

## USER MUST VERIFY

In BlastEm, enter the exterior from the last green-brick passage. Stop while the left side still shows masonry and the right side shows sunset or exterior ground. The remaining bricks should keep their pattern and color. Walk back into the passage, then move forward again and jump to change camera height. Watch for a flash or incorrect foreground tile at the handoff, and confirm the earlier cave-to-masonry background remains correct. Gameplay acceptance is pending.
