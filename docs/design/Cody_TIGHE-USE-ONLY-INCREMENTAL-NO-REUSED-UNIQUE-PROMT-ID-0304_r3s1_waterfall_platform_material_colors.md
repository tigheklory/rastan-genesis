# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0304

Cody · R3-S1 waterfall platform material correction · Baseline Build 0603 · Test 3.0

## Finding and correction

The supplied original arcade screenshot shows blue-gray platform rock beside the surrounding cave floor. The supplied Genesis screenshot shows a grayscale platform with conspicuous black gaps relative to the surrounding cyan and violet cave material. The independent original arcade MAME and Genesis NTSC MAME fixture at checkpoint seed 50, live cursor 52, reproduces the material difference. The screenshot at the violet cliff refers to the prior Build 0603 correction.

The 0293 material census and arcade Layer A palette audit identify raw arcade $0445/$0467/$069B/$07CD in the platform banks $05/$1B/$1C/$1D and the cave-floor banks $06/$0B. Waterfall pens 4/8, 7, 6 and 5 respectively have those words. The original mode-9 dispatcher at $0599B2 uses the bank table at $059AA4 and the frame table at $059B7A. Only source pens 14/15 receive its writes. Test 3.0 already supplies the correct cave material ramp at L2:8/7/6/13 ($0644/$0660/$0A88/$0AA6). Qualified platform interiors such as $0096 and $0097 instead selected L3 indexed payloads with $0664/$0666/$068A/$08AA. Other platform patterns such as $035E already selected L2 with different static pen choices. The difference is present in authored data before native compilation.

The final candidate corrects 161 source-qualified Layer A bindings across the waterfall geographies. The affected banks and exact before/after source pen mappings for every changed tile are in [changes.json](../../states/traces/build0304_graphics/changes.json). The cave palette word table, other authored material and sprite decisions, palette ownership and animation schedules are retained. Static platform interiors can use the exact corresponding cave ramp. Mixed tiles must keep L3 when they consume animated water. L3 lacks $0422, $0660, $0A88 and $0AA6, so those mixed tiles use the best compatible static L3 ramp that preserves shading order and distinct displayed colors. For example, mixed $03C0/$05 keeps original water pens 14/15 at L3:14/15, changes rock pen 7 from L3:7 to L3:4 and rock pen 8 from L3:4 to L3:11. Rock pen 6 remains at L3:6. Actual source opaque black and transparency are preserved. No animated or static water pixel changes its effective word. The intermediate 0604 treated the dark rock outline as opaque black, preserving the baseline assignment. Visual inspection revealed this was the remaining harsh contrast. Original source pen 1 is $0212 in arcade 0RGB ($1044 as xBGR555, RGB 33/16/33). The final candidate uses the cave floor's L2:2 shadow ($0422) for the stationary outline on L2 and the compatible L3 shadow where the tile must share the animated water line. The exact L2 mapping for $0096/$1D is 1→2, 5→13, 6→6, 7→7, 8→8. Mixed $03C0/$05 uses L3:2 ($0424) for the outline. This changes a nonblack source pen formerly assigned to a black CRAM word.

## Architecture and verification checkpoint

Production inputs are Test_3_0.json and palette_decisions.json. The existing semantic cut consumes retained arcade camera, descriptor and tile identity and produces final Genesis Plane A names and native indexed tiles. No additional arcade chip tail is replaced for this data-only correction. The mode-9 callback stays under arcade ownership and native VBlank publishes the existing palette valuations. The authoring verifier checks effective CRAM across all geography, sunset and animation states. It finds no clear rock shade inversions in the changed mappings. Reused the production progressive exporter, native PC080SN compiler, and the 0303 paired MAME camera harness. The new audit compares the specific source pens and hardware name/pattern evidence for the material correction.

Phase 0 uses HEAD aa6cafe8, counter 603 and the user-verified 0603 ceiling and wall correction. KF-068, KF-079 and KF-103 provide the established semantic and palette ownership context. The waterfall material data refines the existing 0293 evidence without a new system-behavior finding. Production changes are confined to the two authored inputs. Affects OPEN-017 only.

## Build 0605 focused MAME evidence

- [Arcade, Build 0603 and Build 0605 at two active phases](../../states/traces/build0304_graphics/waterfall_platforms_arcade_0603_0605.png).
- [Build 0604 intermediate comparison](../../states/traces/build0304_graphics/waterfall_platforms_arcade_0603_0604.png).
- [Normal Build 0605 hardware assertions](../../states/traces/build0304_graphics/verify0605.txt).
- [Build 0603 ceiling and rope-wall regression assertions on 0605](../../states/traces/build0304_graphics/verify_0603_materials_preserved.txt).

The focused tests used checkpoint seed 50 and the original arcade camera routine with bounded debugger-driven camera requests. At cursor 52, local column 0, 92 Layer A cells over 88 qualified IDs matched the new binding and every other Layer A cell matched 0603. At local column 32 the counts are 180 cells and 116 qualified IDs. Plane B names and addressed graphics and all 64 CRAM words match 0603 throughout these samples. MAME observed original mode 9 and native valuations 1–4. At local column 0 the committed pairs were $0AA6/$0AA6 for valuations 1 and 3, $0884/$0CC8 for valuation 2 and $0CC8/$0884 for valuation 4. At local column 32 the valuation had advanced to 3 while the hardware still showed the preceding pair, identically in both builds. The controlled fixtures do not establish natural player-input reachability for every camera pose.

The final profile changes 98 source tile codes across 161 palette-qualified uses (55 bank $05, 46 bank $1B, 19 bank $1C and 41 bank $1D). It adds 89 unique packed payloads and retires 98, including reuse of existing payloads where the corrected bytes coincide. Fifty-two corrected uses take the exact Line 2 ramp. A further 14 have all applicable rock shades match on Line 3. Ninety-five have at least one locally approximated Line 3 shade with no additional loss of color depth. Ninety-nine changed uses contain at least one animated water pen. All non-rock source pixels retain their effective words across the applicable profile states. The 0603 cave ceiling and rope-wall matched poses each retained all 4,096 Plane A/B name attributes and referenced pattern bytes plus all 64 CRAM words. The final comparisons visibly preserve the red wall and violet cliff and keep the newly matched platform coloring during mode 9.

For reproduction, use the saved profile inputs and `apply_platform_bindings.py` under `states/traces/build0304_graphics/`. After the profile is selected, run `source tools/setup_env.sh` and `EDITOR_PALETTE_PROFILE_ID=Test_3_0 make -C apps/rastan-direct`. Numbered builds are retained individually. The paired fixtures use `CHECKPOINT_SECTION=50 CASES='52,0' SHOT_HOLD=4` (or 12, 20 and 32), the matching `RUN_SUFFIX=-hold4`, and `run_waterfall.sh NNNN`. Set `ROM_KIND=` for standard. Use `verify_platforms.py NNNN "" 52-0-hold4 52-0-hold12 52-0-hold20 52-0-hold32` and `compare_platform_captures.py NNNN`. The case captures are MAME snapshots, not offline terrain renders.

USER MUST VERIFY in BlastEm by taking the R3-S1 invincible direct start to the cave falls, looking at the first and lower stationary platforms beside the surrounding cave floor while the water cycles, then comparing the rock faces at the fall lip and the mixed wet edges. Tighe's gameplay and hardware acceptance are pending. No commits or push. OPEN-017 remains open. No new issue and no KNOWN_FINDINGS entry. This is a localized authored binding correction under PAL-R3-S1-WATERFALL-PLATFORMS-001.

## Numbered artifacts

Counter 603→604→605. Source base `aa6cafe8` with preserved worktree and scoped profile/registry edits. Final Test 3.0 SHA-256 `3638114fd79d95fea5426edc29c2996cfc6cdc4c0b62a88087119eac3dc357af`. Both full build families passed canonical, gameplay-entry, representative epoch, authored palette, 30-second Genesis NTSC MAME and same-number variant gates. Invincibility separation found zero unrelated byte differences. Build 0604 is the preserved intermediate material candidate with the baseline black outline. Build 0605 is the candidate for gameplay review.

The [invincible direct-start fixtures](../../states/traces/build0304_graphics/verify0605_invincible.txt) also match the normal result at all four valuations. For valuation 2, the invincible capture used one extra frame after its camera stopped so the comparison sampled the same committed CRAM pair. The earlier sample was retained and records the preceding pair one frame before publication.

| Artifact under dist/rastan-direct/ | Bytes | SHA-256 |
| --- | ---: | --- |
| `rastan_direct_video_test_build_0604.bin` | 3,886,776 | `84fc5e239095dd597df08880c696906429feb27960763dfdd0033456787be78e` |
| `rastan_direct_video_test_build_0604_S3-1.bin` | 3,886,776 | `3209c25041278acbb462c64678f10857298c8e85bdabef1445a12a2f45faaedf` |
| `rastan_direct_video_test_build_0604_c.bin` | 3,886,776 | `f8e3a27cb20c2f2093220595870fe61cab45b72a82802b869c8189a1d21799f8` |
| `rastan_direct_video_test_build_0604_d.bin` | 3,886,776 | `5f36e7afe11b6758c9771bf8a1364c26475a596eecafd4fe232fc2e126b92b9a` |
| `rastan_direct_video_test_build_0604_do.bin` | 3,886,776 | `0804009ceeb690044e8b38855d6f1160f5e7abdd6bbd472d467b5eb2a2c02af9` |
| `rastan_direct_video_test_build_0604_full_hud.bin` | 3,886,776 | `815c106c7619d33f88fea728907051574ee8e95e0c5f62be7678f9ebb5c99371` |
| `rastan_direct_video_test_build_0604_invincible.bin` | 3,886,776 | `324443d37ff46104306d6430697cd1272f72eb081f9dca5c89d2e2ad8ceb6c37` |
| `rastan_direct_video_test_build_0604_invincible_S3-1.bin` | 3,886,776 | `25ac0310531f849f533134fe454a2082d6b8c7e3dee607e753de9c1ba23d7594` |
| `rastan_direct_video_test_build_0604_s.bin` | 3,886,776 | `6eaf398d46aec91195f471bc90f595bac06b7b5de789e1585a63abd485ea55be` |
| `rastan_direct_video_test_build_0605.bin` | 3,886,776 | `46e2ca944c6a5d31bc89541d90cdf543cc517e71e7060104057e31f8aa876080` |
| `rastan_direct_video_test_build_0605_S3-1.bin` | 3,886,776 | `409d69399f8f3afcc6a6f105e8c156c5fcb4940a251310ca0d46613518a8ade8` |
| `rastan_direct_video_test_build_0605_c.bin` | 3,886,776 | `7b8f87681fd4623916298ebd2255dc6f7221470cab30ac6d37c07a1f71c9b2bc` |
| `rastan_direct_video_test_build_0605_d.bin` | 3,886,776 | `d61babc4a9bdf2a27f669fabb2286bc8031bb3181008f38d5ab1a107614d340a` |
| `rastan_direct_video_test_build_0605_do.bin` | 3,886,776 | `57035b71b7f2a247c875f430b2bb08eef2519a2ce0e6f360b80a3889580c8645` |
| `rastan_direct_video_test_build_0605_full_hud.bin` | 3,886,776 | `547d275b71afaab20587d1beb73c1a5b9046daafa2b04880c5f45794ae60c02f` |
| `rastan_direct_video_test_build_0605_invincible.bin` | 3,886,776 | `c4b85efd97cc2177d24eeff72189f4e4a8322fdc6a9a5916b7204ebfa985382d` |
| `rastan_direct_video_test_build_0605_invincible_S3-1.bin` | 3,886,776 | `fb3d16d45bea8bc5d74be8fa8de36d62b79d2566a8d5242503480d550ec08872` |
| `rastan_direct_video_test_build_0605_s.bin` | 3,886,776 | `a2f954a53e2ef31f52fd3c6aa02df31ad6d4f474f6862f631aea2a5d84d30300` |
