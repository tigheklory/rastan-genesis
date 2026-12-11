# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0310

Cody · Build 0606 baseline · Test 3.0 R3-S1 native sprite bindings

## Phase 0 and semantic boundary

HEAD 9446e18e, counter 606. Andy 0307, OPEN-006, KF-103 and accepted R3-S1 terrain and sprite behavior are the relevant priors. Andy's progressive sprite assignment schema is consumed as-is. No editor, authored profile or palette-registry decision was changed. Existing unqualified objects inherit the existing global route. No finding contradicts the accepted terrain or palette ownership evidence.

The input is the retained live sprite-piece semantic tuple, with original piece code (recovered from the legacy prefinalized index if needed), effective arcade bank, coordinates and flips. The existing cut already retires the PC090OJ object-RAM materialization/scan. This change resolves the final Genesis palette line and indexed cell at that cut, keeping the original actor/frame/piece selection, opaque bounds, residency keys, DMA worklist and SAT commit. No new or reintroduced chip tail, shadow mirror, runtime parser or graphics conversion.

## Implementation and offline proof

The native graphic generator consumes the existing scene's 386 assembled facings. They reference 666 binding records, representing 665 distinct code/bank identities, 222 distinct source-pen dictionaries and 643 distinct indexed 128-byte payloads. Identical effective identities collapse. Conflicting frame- or family-level decisions with the same native code/bank fail compilation rather than picking a winner. L0/L1 are stable across the resolved geographies. Any future authored L2/L3 sprite needs its own verified palette ownership contract.

The generator shares the legacy line oracle from gen_pc090oj_palsel_lut.py. It omits 413 exact fallback matches from the lookup, including all 276 authored Rastan bindings. The remaining 252 identities use one sparse bank/page table, with 3,766 bytes of lookup and source-alias rows. The graphic region grows by 249 unique payloads, 31,872 bytes. Existing identical bytes are reused and identical variant results share an identity. Legacy indexed graphics and fallback LUT match the pre-change Build 0606 generator outputs byte-for-byte. An independent evidence checker verifies the emitted payload and line for every assignment and the source transparency masks. The precomputed legacy frame tables and actor selection logic remain in use.

The retained palette handoff acquires the authored scope for original gameplay stage $1242 held in 46–61. This stage word is distinct from the scrolling cursor. Scope changes publish only when the effective subround owner changes. The native gameplay finalizer selects its precompiled entry once per pass, with unchanged legacy behavior for R1/R2 and no per-piece overlay probe on those routes. No terrain hook invalidates the sprite cache or constructs mappings.

## Build and runtime evidence

Preserve the numbered 0606 baseline. The first compile-only attempt caught a public-wrapper ABI verifier mismatch and the second stopped before ROM publication at the coverage invariant. The measured aligned ROM coverage moved by $8000 and the Test 3.0 recipe was updated accordingly. The Makefile still owns numbering. Reused the 0305 controlled-camera MAME harness and extended its evidence taps to record the palette owner and CRAM/sprite pattern transfers.


- Original Arcade MAME and Genesis NTSC captures confirmed the R3-S1 rope and anchor coordinates. The Genesis trace published all nine rope pieces, with full hardware SAT geometry verified in six samples. The exterior firepit fixture verified complete four-piece platforms in both rising and falling phases. One Genesis sample remained unmatched. These were controlled-camera fixtures.
- Matched Genesis NTSC frames verified actual indexed VRAM bytes, SAT palette bits and CRAM words for the small bat, large bat, bat encounter assets and family-1 field enemy in normal and invincible direct starts. Those runtime witnesses exercised L0. The independent offline checker covered both lines, including inherited Rastan colors.
- The matched 0606/0607 terrain traces crossed live cursors 47–55 and each executed five palette handoffs. 0607 changed its sprite scope once, at entry. Later handoffs made zero scope changes. At cursor 51 column 0 and cursor 54 column 0 both builds sent zero sprite pattern DMA words and one 64-word CRAM transfer per sampled boundary. Unchanged L0/L1 accounted for 32 words (64 bytes) per transfer. Both traces recorded 54 full transfers across all observed R3-S1 palette events, including animation. The actual distinct CRAM payloads matched. Cycle cost was outside this measurement.
- The established R1 invincible rope race measured 785 frames in each of three trials on 0607 versus 786 on 0606. This is a route measurement.
- Canonical, variant, entry, epoch and palette checks and the fixed 30-second Genesis NTSC smoke passed. Test 3.0 profile SHA-256 is `72a32b0609062b18a17ff10932f0ba795df7cac5d423e8fab823d2fadbfe887e`. Counter 607. The standard ROM is 3,919,544 bytes, up 32,768 from 0606.

Evidence lives under `states/traces/build0310_sprites/`, including the build log, `verify_scoped_assets.txt`, `verify_runtime0607.txt`, `r3s1_sprite_mapping_comparison.png` and `rope_invincible/summary.txt`. The regression fixtures saved captures under `states/traces/build0301_graphics/genesis-0607-55-27-vertical/` and `states/traces/build0302_graphics/genesis-0607-57-8-invincible/`.

## Numbered artifacts

| ROM | Bytes | SHA-256 |
| --- | ---: | --- |
| `dist/rastan-direct/rastan_direct_video_test_build_0607.bin` | 3,919,544 | `beaf0a9ec24c12009d8cd12f15f4a46b998509b13e727b6f19ecad6da2e8f3aa` |
| `dist/rastan-direct/rastan_direct_video_test_build_0607_S3-1.bin` | 3,919,544 | `aee0c7dd6cdfaecff6636c25417dce96a7bdeececc87509c276c5d0a863bc5db` |
| `dist/rastan-direct/rastan_direct_video_test_build_0607_c.bin` | 3,919,544 | `1cad41708f758fa2c106f20929892ecca5e25a69e649bdf6f5c752f96b78ecb8` |
| `dist/rastan-direct/rastan_direct_video_test_build_0607_d.bin` | 3,919,544 | `af41c9e7f4bddb8492103545276fccde191b11f406d27d323683be817461893b` |
| `dist/rastan-direct/rastan_direct_video_test_build_0607_do.bin` | 3,919,544 | `4cebdc92c1b378a27000bc16a29389190b87c1afcfddd8533a1d4071147f3cb5` |
| `dist/rastan-direct/rastan_direct_video_test_build_0607_full_hud.bin` | 3,919,544 | `463631b4e5581025e793d6cb53870c04cdb2771e20bfe42a9cd43d085b2eb381` |
| `dist/rastan-direct/rastan_direct_video_test_build_0607_invincible.bin` | 3,919,544 | `4b556be4a8b3356dc2b5c818b0c1b8682ba0eccf2a0c29629fe6e3384555f5ad` |
| `dist/rastan-direct/rastan_direct_video_test_build_0607_invincible_S3-1.bin` | 3,919,544 | `61890ab2f44486adcf2d20128d2ac18b306c3a777457a5ea969b7ed760265cac` |
| `dist/rastan-direct/rastan_direct_video_test_build_0607_s.bin` | 3,919,544 | `1000704009ae8d37de40fefa087f8dc41372262a69da8c3b5d7001551f3da3eb` |


## Issue impact and handoff

OPEN-006 remains open for Tighe's gameplay verification, unqualified sprites and remaining coverage. In BlastEm, use either R3-S1 direct start to compare bat and field enemy colors and check the inherited Rastan palette as the terrain changes. Later enemy and pickup coverage and a natural Round 2 playthrough remain unverified in this build. No push.
