# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0306

Cody · R3-S1 standing water pools · continuation of 0305 · Build 0605 baseline · Test 3.0

## Finding

Original arcade MAME name RAM at $C08000 identifies the pool surface, solid fill and mixed water/rock edges as PC080SN Layer A, bank $06. ROM palette pens 1–6 are $0098/$0067/$0056/$0046/$0045/$0144 in 0RGB. Original color words, indexed pixel data and the captured name-table locations agree. The independent cave background is Layer B. The falling-water objects are outside this bank-qualified material.

Matched 0305 captures include cursor 49, column 48, and cursor 50, columns 0, 16, 24 and 32. The checker identifies the same authored payload and expected palette line at each tested pool tile in Build 0605. For example, $0F4A is present in VRAM with an opaque index-3 fill on L2 and the correct $0440 CRAM color. The same original source pen 6 (the water body) selects $0422 in mixed L2 tiles such as $0F4E/$174C and $0862 in mixed L3 tiles such as $173E/$1753. The water surface pen 5 also diverges across those lines. The bands and rectangles follow the incorrect color assignments at tile boundaries. The captured pool patterns, native references and transparent masks are present.

## Correction

Test 3.0 now maps the bank-$06 pool group consistently on the existing cave Line 2. All occurrences of water pen 6 use L2:3 ($0440). Water pens 1–6 use indexes 1/14/15/12/5/3 and distinct displayed colors. The six source shades exceed the set of close teal matches available alongside the required rock shades. The thin surface colors use existing approximate blues and teals, with the exact quantized water body retained. Mixed water/rock pixels use the surrounding Line 2 cave rock ramp for pens 9–13. Other cave tiles and their material bindings are unchanged. $0F4A retains its exact published binding. [All affected tile IDs and index maps](../../states/traces/build0305_graphics/changes.json).

This is an authored-data correction via PAL-R3-S1-STANDING-WATER-001. Semantic cut is the established arcade camera/descriptor publication to native Plane A name and pattern production. The existing compiler and VBlank publication consume the revised data without adding a chip tail, removing arcade code or changing runtime ownership. CRAM words are byte-identical in every authored configuration. The verifier confirms distinct opaque colors and unchanged transparent masks in each updated tile. The 0605 waterfall bindings and palette leases remain in effect.

Phase 0 uses HEAD aa6cafe8 plus the retained worktree, counter 605 and 0605 as Tighe's visual baseline. KF-079 and KF-103 guide separation of publication and color evidence. No contradiction and no new system-behavior finding. OPEN-017 remains open. Existing 0305/0304 MAME camera and name/pattern dump harness reused. The scoped authoring and comparison scripts determine which of those observed words are correct for the water group. No BlastEm automation.

## Verified 0606 standard candidate

Thirty-four bank-$06 pattern codes changed. The exact codes are $0F42/$0F43/$0F45/$0F46/$0F47/$0F49/$0F4B/$0F4C/$0F4E/$0F4F/$0F57–$0F5A, $1736/$173C–$173F, $1747 and $174A–$1757. Eighteen switch from L3 to L2. Sixteen were already L2 and now share the consistent pen assignments. Thirty-four unique indexed payloads replaced thirty-four obsolete payloads. The correctly colored solid $0F4A tile and all unrelated bindings remain byte-identical.

Original arcade and Genesis NTSC MAME matched the camera and both publication frontiers at five positions. The normal direct start passed a position before the main pools and four across them. The capture with the most pool coverage shows 115 corrected cells over 33 distinct source bindings. A sixth case at live cursor 52 confirms the remaining $1736 mixed edge binding and the preserved waterfall. In that case, 1,119 of 1,120 visible Plane A cells match the old attributes and addressed pattern bytes, with the one expected $1736 standing-water edge changed. All 2,048 Plane B cells and all 64 hardware CRAM words match 0605. Mode 9 valuation 2 still publishes $0884/$0CC8 to L3:14/15. The comparisons use controlled camera fixtures, so they establish output for the tested positions.

- [Original arcade vs. Genesis 0605 and 0606 at two camera positions](../../states/traces/build0305_graphics/standing_pools_arcade_0605_0606.png).
- [Normal direct-start proof](../../states/traces/build0305_graphics/verify0606.txt).
- [Waterfall regression proof](../../states/traces/build0305_graphics/verify_waterfall.txt).

Build counter 605→606. Canonical, gameplay entry, representative epoch and 30-second Genesis NTSC MAME checks passed. Canonical coverage delta remains `0x3B000`. Profile SHA-256 `72a32b0609062b18a17ff10932f0ba795df7cac5d423e8fab823d2fadbfe887e`. Standard ROM and standard direct-start derivative are 3,886,776 bytes each.

| ROM under dist/rastan-direct/ | SHA-256 |
| --- | --- |
| `rastan_direct_video_test_build_0606.bin` | `0dffa2794e1f013493a419c8887d6722da542967772676cd967ccebdd646e9e9` |
| `rastan_direct_video_test_build_0606_S3-1.bin` | `e80686f585a6d84ad4b78fb9992973fcc1ced03d0b578d81275653a955c56135` |

The [invincible direct start](../../states/traces/build0305_graphics/verify0606_invincible.txt) also passed two matched pool positions (97 and 115 corrected cells). Both variants produced the same CRAM as 0605.

| Additional ROM under dist/rastan-direct/ | Bytes | SHA-256 |
| --- | ---: | --- |
| `rastan_direct_video_test_build_0606_invincible.bin` | 3,886,776 | `267325e7daf8f288a71f03af3af5d319d34e1b94a5794be2f37e8c4fe48d276b` |
| `rastan_direct_video_test_build_0606_invincible_S3-1.bin` | 3,886,776 | `64a46befb013e0c4e804ab2137b875d2ed0703387332923848e45779346b1263` |

The initial process ended after the canonical ROM and smoke trace, during the diagnostic variants. Same-number production resumed with the invincible target first and passed the complete family gate, including zero unrelated differences in the invincibility verifier. Canonical 0606 is preserved. The Makefile owns all numbered artifact names. The production opcode specification is unchanged. The generated manifest records 235 opcode replacements.

**USER MUST VERIFY** in BlastEm. Scroll across the low pools between the first cave rock columns. Check that the body stays one dark teal at both rock edges and under the surface lip, including as the camera drops. Continue to the subsequent waterfall and check that the platform rock and animated water still have the approved 0605 appearance. Gameplay acceptance remains pending. No push.

## Diagnostic ROMs

| Additional ROM under dist/rastan-direct/ | Bytes | SHA-256 |
| --- | ---: | --- |
| `rastan_direct_video_test_build_0606_c.bin` | 3,886,776 | `e5a7090e4ef196dae33816cad4a5b460321b2a4c2008859ae6a70b0fc8721d0a` |
| `rastan_direct_video_test_build_0606_d.bin` | 3,886,776 | `5a9282d647b9bc246fc493751b31235ed13909e4266c05f7c2f3a607aee4ed1a` |
| `rastan_direct_video_test_build_0606_do.bin` | 3,886,776 | `32c08474977b1539bec22478061c2576994ed119854d949133d673de9603b1b8` |
| `rastan_direct_video_test_build_0606_full_hud.bin` | 3,886,776 | `b7d4757adeeeeea5ed6807190c9bdf511a1a52e2ae0d543d394d6f3efc905762` |
| `rastan_direct_video_test_build_0606_s.bin` | 3,886,776 | `784c7f65851158672924434a5134a5fe046ffa1242755f7c4a414ebe01020768` |
