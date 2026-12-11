# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0314

Cody · Test 3.0 · Baseline Build 0607 · HEAD 9446e18e plus the 0310 working-tree changes · Counter 607

The audit joins the existing R3-S1 actor/piece inventory, effective Test 3.0 assignments and the 0607 compiled manifest. The production semantic boundary remains the actor's selected frame, effective bank, component geometry and visibility entering the native SAT producer. No change to the authoring format or native chip boundary has been made.

Original Arcade and Genesis NTSC MAME, live cursor 50 column 16, camera X/Y 120/0. The falling-water column at X 248/264 uses bank $3F in the original SAT. Build 0607 publishes the same eight source codes in the same locations and selects L3. No corresponding Test 3.0 sprite assignments were found. This is independent of the Layer A waterfall and standing pool. The scene and actual attribute tables are saved in the 0310 scope harness output directories with suffix `-0314sat`.

## Coverage for Palette Composer

Counts are distinct effective bank/source-code pairs with opaque pixels. Scoped means the effective Test 3.0 scene binds the pair for that entity. Unbound pairs use the inherited compiler output and bank LUT. [Per-entity compiler coverage](../../analysis/graphics_optimizer/r3s1_sprite_coverage_0314/coverage.tsv).

| Family | Original arcade inventory | Build 0607 consumption | Reuse or authoring |
| --- | --- | --- | --- |
| Skeleton, family 6 | $38, 88 pairs | 0 scoped, L3 fallback | Author R3 body and attack pieces. Existing field audit supplies selectors and pens. |
| Snake / Serpent, family 11 | $3E, 51 pairs | 0 scoped, L2 fallback | Author serpent separately. The bat bindings match their own codes. |
| Horned Warrior, family 4 | $37, 57 pairs | 0 scoped, L3 fallback | Author body and attached pieces. Bank-$37 reward maps apply to different objects. |
| Exterior winged enemy, audited as Flying Demon type 9 | $39, 57 pairs | 0 scoped, L3 fallback. Matched 17 visible piece codes and relative geometry in MAME. | Author type 9. Type 8 ($35) already has 79/79 legacy L1 pairs and is a distinct palette identity. Any other appearance called a Harpy needs an identity match before sharing. |
| Large and small bats | $3E, 10 and 3 pairs | 13/13 scoped to L0. Live SAT, VRAM and CRAM confirm consumption. | Review the authored hues if needed. The legacy L2 maps belong to an earlier context. |
| Falling water | $3F, base $01FC, 40 pairs, 8 opaque source pens | 0 scoped. MAME confirms correct patterns and geometry using L3 fallback. | Author a separate $3F assignment. The Layer A waterfall has different graphics and palette ownership. |
| Swinging rope | $30, base $00F4, 12 pairs in 45 ordinary poses, pens 1–3 | 0 scoped. MAME confirms L0 publication. | Author a three-pen rope assignment. Keep conditional $3C retirement and the foreground climbable rope wall separate. |
| Rising/falling firepit rocks | $3C, $09EA, $09F2–$09F5, $F7 seeds $F6 | 0 scoped, L0 fallback. Existing fixture verifies the moving rock patterns in both directions. | Author seven opaque pens. The $3C cave block donor is $0179–$017C. The $71/$72 spike route has separate $3C/$3D coverage. |
| Pit flame crowns | $30, $0224, 16 active alternatives and 16 pairs | 0 scoped, L0 fallback | Reuse the approved Option E indexed reduction and ramp intent after qualifying a sprite-line destination. The Layer A flame ramp has separate ownership. Exclude the conditional $3F retirement route from the reduction. |
| Fireballs and related effects | $30 parent-linked $0D5C $F0–$F2 and carried Fire Sword shots $09D9–$09DB | 0/3 scoped for the parent-linked fire, 3/3 for carried shots. The family-1 child has 6/6 scoped. Family-3 child ($34/$3A) has 3/11 shared hits. | Author the parent-linked fire at full depth. Review the family-3 child separately. |
| Scripted weapon pickups, type 12 | $33, Axe $BF–$C1, Fire Sword $BC–$BE, Hammer $C2–$C4 | All five axe identities are scoped. Tighe verified the axe in BlastEm. The six Fire Sword and three Hammer pairs are unbound. | Author the missing pickups separately from carried weapons. |
| Death-to-reward pickups | Base $0A5A. $30 for 02/03/06/07/10/11/12, $33 for 14/16. | Kind 11 ($A65) is scoped. The other eight are unbound. The legacy graphics generator consumes no per-kind reward maps. | Kind 03 is a strong inherited donor candidate. The old kind-02 mapping merges distinct pens 6 and 7. Kinds 06/07/10 use L2 in the donor and need a qualified destination. Kinds 12/14/16 need authoring. |

Four-Armed Insect ($3A) has 58/91 identities in the inherited L1 corpus. Its used source pens match between R1 and R3, and the effective R1-S1 donor L1 in 0280 is present in R3-S1. The remaining 33 identities are a candidate for extending that mapping after confirming family scope. Family 8 ($32) has 18/70 identities in the inherited Valkyrie L0 corpus. The legacy map merges source pens and the historical rope-climber object has a different scope. Review that family before extending its assignments.

The palette registry's large/small bat, four-armed enemy, Flying Demon, Axe pickup and gameplay reward entries were consulted. Legacy graphics, SAT line and the authored overlay agree for the inspected mapped witnesses. The sampled defects arise from missing or partial scoped coverage. The existing reward donor maps still need a scope decision. No demonstrated runtime failure to consume an applicable scoped mapping warrants a new build in this pass.

## Falling-water inventory added for Andy

Original arcade $0465B2/$046790 seed A5+$0488 and A5+$0448 from markers $4B and $57 in backing record 49. At live cursor 50 the records are in state $19, base $01FC, mode 0, selectors $8A and $87. $0418A2 activates the marker matches. $04396A controls motion and selector changes. $8A and $8C move the previously published $89 and $8B pieces through $03C4D2. The existing decoder supplies seven full source frames, sixteen travel alternatives and two parked alternatives. Retention stays conservative beyond the verified cursor-50 neighborhood.

Join authoring by entity ID, effective bank and source code. Each frame provides component pens, flips and offsets. The selector, position step and seed distinguish the coordinate-only poses. The paired water check matches eight tiles, geometry and actual resident bytes. Original bank $3F pens 1–8 are $1084/$2940/$39C4/$4206/$5248/$62CA/$7318/$5AD6 in xBGR555. Genesis L3 publishes $0040/$0424/$0684/$0664/$00A0/$068A/$0666/$0862 at the same indexes. [New entity and source pens](../../analysis/graphics_optimizer/r3s1_pc090oj_color_audit/entities/hazard.r3.01fc.json).

## Runtime evidence and reproduction

The comparison uses actual Original Arcade MAME and Genesis NTSC MAME frames from controlled camera fixtures. It shows the water, swinging rope, exterior type-9 Flying Demon, bats and firepit flames. Animation clocks and crop origins can differ. Hardware comparisons check individual pieces independently of the screenshots. Field enemy palettes without matching captures are classified from source and compiled assets. [Arcade versus Genesis comparison](../../analysis/graphics_optimizer/r3s1_sprite_coverage_0314/arcade_vs_genesis_0607.png) · [SAT and palette check](../../analysis/graphics_optimizer/r3s1_sprite_coverage_0314/runtime_check.txt).

- Existing tools reused. The 0310 paired scope fixture, 0301 and 0302 dynamic-object fixtures, existing source audit and established Genesis NTSC rope race.
- New report tooling. The coverage checker joins the saved profile, compiled manifest and existing audit and reads actual SAT/CRAM. The existing fixture was extended to save original arcade SAT, palette, sprite-control and actor bytes. The earlier terrain capture lacked those buffers.
- Run `python3 tools/graphics_optimizer/audit_r3s1_pc090oj.py` and `python3 analysis/graphics_optimizer/r3s1_sprite_coverage_0314/check_coverage.py`. Captures are saved under `states/traces/build0314_sprite_coverage/`. The 0310 asset and runtime checks were rerun successfully.
- Fresh Build 0607 invincible R1 rope race. **785/785/785 frames (13.100201 seconds)** in Genesis NTSC MAME. [Trials](../../states/traces/build0314_sprite_coverage/rope_invincible_0314/trials.tsv).

## Build and issue impact

No new ROM. Counter 607. Standard 0607 remains 3,919,544 bytes. ROM and indexed payload deltas for this assignment are zero. The baseline has 252 scoped keys, 249 added unique payloads, and 413 exact inherited matches. Production code, authored decisions and Andy's editor work were preserved. OPEN-006 remains open. KF-107 records the falling-water identity. No push.

## NEXT ACTION

Expose the source-qualified families through Andy's 0313 workflow, beginning with $01FC water, $00F4 rope, $09EA rocks and the $39 Flying Demon variant. Review donor reuse against the exact R3 pens. Preserve full sprite color depth outside the approved $0224 pit-flame reduction.
