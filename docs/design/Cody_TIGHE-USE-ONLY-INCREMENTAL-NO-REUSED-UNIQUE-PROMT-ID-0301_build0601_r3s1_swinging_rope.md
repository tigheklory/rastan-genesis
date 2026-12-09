# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0301

Cody · Test 3.0 · user-verified terrain baseline Build 0599 on `aa6cafe8` with retained worktree changes. New investigation of the segment-55 swinging-rope activation failure. KF-068 governs the existing native renderer and KF-080 warns about operand provenance. KF-104 and its exterior regression follow-up establish the accepted terrain boundary. OPEN-017 remains open.

## First divergence

At backing segment 55's approach, the original encounter reaches phase 6 while live cursor 54 has one column remaining. Both original arcade and Genesis NTSC MAME reach `$04B118` and construct the nine-piece base-$00F4 actor in A5+$0348 with state $20. Original `$0461B4` saves D4 at actor+$0E. Its pointer is $10F302 and matches the arcade marker $4F. Build 0599 keeps that same absolute address even though the Genesis collision cell is $FF3302. The original `$040E74` check in `$040EDE` reads the wrong address, then clears the rope through the existing mismatch path. The next sample's actor slot is empty.

The same encounter's prior phase creates a floor-spear actor $0266/$46 in A5+$0448. Its marker pointer and store also still target arcade $10FB70 on Genesis. In paired traces it retires immediately on 0599 while remaining in state $1D on arcade. The rope constructor takes its anchor from that actor's A5+$045E/$0462. At activation, the arcade rope is at wrapped X=$184 and Y=$110. The Genesis intermediate without the live anchor starts at X=$050 and Y=$0D0. Both source address pairs are within the same original encounter and directly determine the rope's lifetime or placement.

## Semantic fix

The remap spec converts the two marker pointers and two marker stores at arcade $04B100/$04B10A and $04B148/$04B152 to A5-relative operands. Their cells and values are A5+$3B70/$46 and A5+$3302/$4F. The original encounter, constructor, state-20 animation, contact registration and collision remain in arcade ownership. Existing native actor expansion and SAT publication are unchanged. The established native cut remains the original actor-to-PC090OJ compositor and its chip-specific object-RAM tail. This task restores retained work-RAM operands above that cut and introduces no new chip tail or compatibility layer.

Build 0600 is preserved as an intermediate with the rope's own pair restored. It sustains state $20 but uses the cleared anchor. Build 0601 includes the corresponding prerequisite pair.

## Verification

The paired MAME fixture starts from section 53, passes the original activation gates, and uses the retained camera dispatcher to approach backing segment 55. Both engines construct the rope at live cursor 54, next column 63, with X/Y $0184/$0110 and pose $00. The predecessor stays live with pose $76 and X/Y $FF34/$01C0. The matched Genesis collision bytes are $4F and $46 at $FF3302 and $FF3B70. The rope advances through multiple original poses after the constructor returns.

A controlled camera move at live cursor 55, next column 27, brings the rope into view. In the normal derivative, the verifier matched 22 nine-piece native queue geometries against original arcade SAT samples. Hardware VRAM SAT dumps contain 12 samples with all nine pieces and 15 with six to eight pieces as the rope enters the screen. Seven complete hardware SAT samples have matching arcade relative geometry and verified native resident graphics. The final names select legal sprite slots. The existing route uses Line 0, with observed opaque pen values $0000/$0666/$0888. These captures confirm publication and visibility with the current Test 3.0 palette; no palette decision was changed.

Reusing the 0300 exterior and fortress harness, Build 0601 also matched all 2,048 Plane B cells at cursor 56/26. Both terrain rings and all 64 CRAM words matched at the held fortress scene. The four compiled remap replacements were independently checked at their address-map-resolved Genesis sites. Net reflow after each pointer/store pair is zero. The original call between each pair remains in place and the source shift pass adjusts its displacement.

Durable evidence is in `states/traces/build0301_graphics/`. The visible fixture uses `ROM_KIND='' CHECKPOINT_SECTION=53 CASES='55,27' ROPE_HOLD=105 FORTRESS_MOTION=vertical ROPE_VERTICAL_DISTANCE=144 ROPE_SAMPLE_MAX_Y=165 RUN_SUFFIX=-vertical bash states/traces/build0301_graphics/run_fortress.sh 0601` after loading the toolchain. `verify_rope.py` checks spawn, queue geometry, hardware SAT, sprite graphics and effective CRAM. This is controlled diagnostic traversal. It does not reproduce a manual rope grab or test a complete gameplay loop.

The invincible direct start passed the same fixture with identical match counts. Both full families passed the canonical, gameplay-entry, epoch, palette, mandatory 30-second Genesis NTSC and invincible separation checks. No production source outside the remap spec was changed for this task. The opcode-replacement inventory remains 235, with four new declared shift sites. Canonical coverage delta remains `0x3B000`.

## Build and acceptance

Counter `599 → 600 → 601`. Build 0600 and both direct starts remain archived as intermediate. Build 0601 was made from `aa6cafe8` plus the retained worktree and this task's spec changes. Effective Test 3.0 SHA-256 was `44a1fe074249586349a240463740c0de5ac02dcb5f77d37793be7673d2fbe7ed`. Artifacts below are under `dist/rastan-direct/`.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `rastan_direct_video_test_build_0600.bin` | 3,886,776 | `e22df060c108ae4c2eb691dfb991f8067e53cf82c3d7d760485e177e725b53d7` |
| `rastan_direct_video_test_build_0600_S3-1.bin` | 3,886,776 | `2cf4e9b42fcf85935bfa4b5d514e8c93a276fe8bf4f9e0ebd1ff68aa6ed9eb5e` |
| `rastan_direct_video_test_build_0600_c.bin` | 3,886,776 | `21efeaf34754f76104ad8070470e5b87ce8ee46c6228f54fd4ce165d88fcdd4a` |
| `rastan_direct_video_test_build_0600_d.bin` | 3,886,776 | `3cc3859fb7dcb839b02c89041b7e68b61c7ac2acde650c4c34131070efc4ce0c` |
| `rastan_direct_video_test_build_0600_do.bin` | 3,886,776 | `2193cdd8d63e718d67a30fdaa993cd2eb3dbea8fc3bec142f32f42fb1e17078e` |
| `rastan_direct_video_test_build_0600_full_hud.bin` | 3,886,776 | `0645374e1a2152989ff0a41348beb10a9a7d153f84faf6885332b7feb15bd8d3` |
| `rastan_direct_video_test_build_0600_invincible.bin` | 3,886,776 | `26b4d066b259ee9fa501f9ae38a7f9bbfa079a53993ae1c241855b011c8b8538` |
| `rastan_direct_video_test_build_0600_invincible_S3-1.bin` | 3,886,776 | `e4ea9bed7f1e9e85ce074e4172b810027fa8f56136fc06a3d7a550b4ee60133d` |
| `rastan_direct_video_test_build_0600_s.bin` | 3,886,776 | `b78d600cf4a44838ba5aa0ac177d4e61ebad7d46877ccdf72a4997b32e60cfb1` |
| `rastan_direct_video_test_build_0601.bin` | 3,886,776 | `52c2e9c99557cdda808d949f99e66d0c3c547c78cca035b9daed60b5c177917a` |
| `rastan_direct_video_test_build_0601_S3-1.bin` | 3,886,776 | `739aac874913a8eb8cf8fc3140a9582c20e788e15fc5ee8a7508fd33fd1da00d` |
| `rastan_direct_video_test_build_0601_c.bin` | 3,886,776 | `cd4f95bcead1fe7818a255c134fb1b2ca2b370407dada09b187b8f28c357d77f` |
| `rastan_direct_video_test_build_0601_d.bin` | 3,886,776 | `bea7b04d58c666c006c9eb5a5f23397542b35117e8c6c9c3623f50a26b1bf25d` |
| `rastan_direct_video_test_build_0601_do.bin` | 3,886,776 | `47c4fe84c4610511c7092ed8d07bcdf2fff9667112687fb83a43ccd256f0587a` |
| `rastan_direct_video_test_build_0601_full_hud.bin` | 3,886,776 | `c14cc23f35148a557cd7abe295d596ba299e2af06e1d2d5035e4a935b274fa6e` |
| `rastan_direct_video_test_build_0601_invincible.bin` | 3,886,776 | `1b0a6d74e9bac8c4623edae8c2201a51b41bf1cee0524d0b30a303e84c82a96b` |
| `rastan_direct_video_test_build_0601_invincible_S3-1.bin` | 3,886,776 | `2180b17c050ff38af7fb0c83bc75b7150b5a3f07480824efb9081f17acf61374` |
| `rastan_direct_video_test_build_0601_s.bin` | 3,886,776 | `fc099cf502d8b6a23ef7901f4da8a5d6f522b9529784d60c2532405dff42162e` |

For BlastEm acceptance, play to segment 55 in the green masonry section and verify the rope appears above the pit. Grab it, swing, and release to verify the original interaction on a natural route. Real-hardware acceptance and the natural attachment test remain open. STOP after this rope fix and build. No commit or push.
