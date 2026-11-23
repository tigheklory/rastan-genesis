# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0157

# Palette Composer 0.5.0 / post-0156 Bestiary independent audit

## 1. Starting state

- Branch: `rastan-direct-proposal`.
- HEAD: `ab046225f6be5abd0d90d286b4e276c885ee77e5`.
- Makefile counter: `573`.
- Palette Composer application version: `0.5.0`.
- Test 2.0 SHA-256: `4339688ebe07bc121d5108d464f57b320a6628f4c36cdd71a95cfe5ea8c964cf`.
- PROMT-ID-0154 appearance-manifest SHA-256: `6137deaa10f17039e27e072a4d56af40c68dfc8fc384a3a7fb869420d618a45f`.
- Regenerated Bestiary SHA-256: `5e145f9d11f1e62078ad0554daf5a99ad8ded5933118b744e71305bccdb210a9`.
- PROMT-ID-0156 report: untracked at `docs/design/Andy_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0156_palette_composer_bestiary_appearance_authority_integration.md`; SHA-256 `f84f8648d201dff4377028b69ff8e7f6d15e782f60cd12344a96b9cae913cb95`.
- Starting unrelated/concurrent work: modified `AGENTS_LOG.md`, Bestiary HTML, Composer `app.js`, `index.html`, `server.py`, and Bestiary generator; untracked 0156 report, `appearance_authority.py`, and its test. This audit preserved all of it.

No reset, clean, restore, build, ROM publication, counter increment, or push occurred.

## 2. Sources and authority model

| Fact | Authority used in this audit |
|---|---|
| Arcade identity, constructor, legality, record | World Rev. 1 binary, canonical Ghidra exports, faithful durable C |
| Human alias | Explicit Tighe identification, labelled as human/visual provenance |
| Graphics identity and preview | PC090OJ/PC080SN ROM plus proven compositor/tile decode |
| Hardware domain | Actual arcade producer/render path, never palette mode or silhouette alone |
| Arcade palette source | Actor compositor/program or PC080SN palette-animation path |
| Test-authored line/index map | Live `Test_2_0.json`, including effective context policy |
| Production consumption | Current Build-0573 generator/source consumer graph |
| Appearance summary | PROMT-ID-0154 manifest only while consistent with arcade source |
| Historical prose | Evidence to reconcile, never authority by itself |

Identity, alias, graphics, hardware, palette source, subround legality, spawn record, lifetime, authored line, production consumption, presentation membership, and deprecated metadata are distinct facts. The current tools still merge or freeze several of them.

## 3. Bestiary global/header audit

The header says the document is generated **entirely** from `rastan_actor_graphics_manifest.json`. That is false after 0156: the generator also imports the 57-object appearance authority and embeds substantial semantic prose in Python. It also calls the result a living static-decompilation view while unresolved and human-identified facts appear beside ROM-proven facts.

The new authority section correctly separates appearance, graphics, palette, alias, and Build-0573 columns. It does not make the whole page coherent. Older sections later contradict it. `PALTOOL-001`, `002`, `020`, and `021` cover the global failures.

## 4. Complete card audit

The rendered artifact contains 86 `<article>` cards, 171 headings, and the following complete semantic card inventory. Repeated per-round cards inherit the classification shown here; their repetition is separately defective because the cards do not carry contextual appearance provenance.

| Card set (every generated member) | Count/occurrence | Audit classification |
|---|---:|---|
| Rastan | 1 player card | `CONSISTENT` graphics; contextual appearance is separated elsewhere |
| Sword, Axe, Hammer, Fire Sword | 4 | `CONSISTENT` technical resources; conditional possession is not visible on each card |
| Lizardman, Chimera, family 5, Valkyrie/family 8, Four-Armed Swordsman, Skeleton, Serpent, Horned Warrior, 0x043A, 0x06E2, 0x0889 | 11 master cards plus round repeats | family 8 `CONTRADICTORY/DUPLICATE-CONFLATED`; all contextual repeats `OVERCLAIMED` as round presence is not subround legality; unresolved human names remain `UNRESOLVED` |
| `$00F4,$0179,$01FC,$0224,$0235,$0236,$0266,$0546,$05E9,$09EA,$09F6,$0DAB` plus `$033E` controller | 13 | graphics/source inventory valuable; `MISSING_REQUIRED_OBJECT` from 57 manifest; `$0179` `DUPLICATE/CONFLATED`; `$0224/$09EA` legal only in their proven contexts |
| Flying Demon, Large Bat, Small Bat | 3 | bats' new appearance table is source-improved; old cards remain `UNDERCLAIMED`/unscoped; Flying Demon has `UNRESOLVED` R1-S2 appearance despite a live mapping |
| Destroyable cave-entrance block | 1 | source-backed R1 object; `MISSING_REQUIRED_OBJECT` from 57 and conflated by shared `$0179` graphics |
| Burst/impact `$0275` | 1 plus death taxonomy | technical effect is source-backed; duplicated semantic models make it `DUPLICATE/CONFLATED` |
| Reward kinds 01–17 | 17 compact cards | technical kind/base/anim/code are `CONSISTENT`; aliases are `STALE` because all cards say human name pending while Kind 01 has a Tighe Blue Crystal alias; production integration remains correctly not proven |
| Death/effect taxonomy cards | ordinary, reward transition, burst, bat death, specialized families | mostly source-backed; `DUPLICATE/CONFLATED` with the 57-model categories and stale Items prose |
| Boss bodies R1–R6 | 6 master plus 6 round repeats | body graphics identity `CONSISTENT`; later-round palette/frames correctly pending; contextual cards omit appearance provenance |
| Boss auxiliary domains R1–R6 | table-only | `MISSING_REQUIRED_OBJECT` as actual cards/editable graphics for most rounds |
| Unresolved `$050B,$019D,$0D5F` | 3 | legitimately unresolved as cards, but inconsistent with the five unresolved identities in the appearance manifest and with omitted materialized bases |

No new bottom table excuses a contradictory earlier card. Full rendered H4 title/occurrence inventory is machine-recorded in the defect JSON.

## 5. Complete 18-subround audit

“Global-inclusive” counts include defects that invalidate every subround view (snapshot occupancy, incomplete census, round/subround scope, provenance). “Scene-specific” counts are additional defects with explicit subround evidence.

| Subround | Global-inclusive discrepancies | Scene-specific | Principal local issue |
|---|---:|---:|---|
| R1-S1 | 24 | 1 | R1 cave-block `$0179` merged with R6 materialization |
| R1-S2 | 30 | 7 | family-8 rope, `$09EA` traps, falling stream, fire naming, incomplete roster |
| R1-S3 | 23 | 0 | global boss/card/occupancy defects |
| R2-S1 | 23 | 0 | global field/reward/card defects |
| R2-S2 | 24 | 1 | omitted `$0224` PC090OJ actor |
| R2-S3 | 23 | 0 | missing auxiliary authoring/current consumption proof |
| R3-S1 | 23 | 0 | global field/reward/card defects |
| R3-S2 | 23 | 0 | global materialized/reward/card defects |
| R3-S3 | 23 | 0 | missing auxiliary authoring/current consumption proof |
| R4-S1 | 23 | 0 | global field/reward/card defects |
| R4-S2 | 24 | 1 | omitted `$0224` PC090OJ actor |
| R4-S3 | 23 | 0 | missing auxiliary authoring/current consumption proof |
| R5-S1 | 23 | 0 | global field/reward/card defects |
| R5-S2 | 24 | 1 | omitted `$09EA` marker actor |
| R5-S3 | 23 | 0 | missing auxiliary authoring/current consumption proof |
| R6-S1 | 23 | 0 | global field/reward/card defects |
| R6-S2 | 24 | 1 | omitted R6 `$0179` marker materialization |
| R6-S3 | 23 | 0 | missing auxiliary authoring/current consumption proof |

## 6. Detailed R1-S2 audit

`P` = proven appears, `C` = conditional, `?` = unresolved, `A` = proven absent. Records are spawn/schedule evidence, not lifetime.

| Identity | Domain | R1-S2 source status/records | Human alias | Test 2.0 | Build 0573 | Current representation/result |
|---|---|---|---|---:|---|---|
| Rastan | PC090OJ | P, 16–21 | Rastan | L0 | consumed | consistent |
| Sword/Axe/Hammer/Fire Sword | PC090OJ overlays | C, 16–21 | named equipment | L0 | consumed | consistent; possession conditional |
| Green Sword Knight family 2/base `$033E` | PC090OJ | P, every 16–21 | Tighe/source label | L0 | consumed | correct family; pose names remain secondary |
| Small Bat `$0268` | PC090OJ | C, record 16 | Small Bat | L2 legacy | consumed | authority correct; policy conflict surfaced |
| Large Bat `$03F6` | PC090OJ | C, record 16 | Large Bat | L2 legacy | consumed | authority correct; policy conflict surfaced |
| Flying Demon `$0129` | PC090OJ | ? | Flying Demon | L1 | consumed key | mapping/consumption does not prove appearance |
| Rewards 03/04/06/11/13 `$0A5A` | PC090OJ | C: 18–19 / 16–17 / 16–17,20–21 / 16–17 / 18–19 | no proven human names | L0/L0/L2/L1/unmapped | none proven consumed | legal kinds correct; authoring/production incomplete |
| Ordinary reward/death transition `$0A73->$0A5A` | PC090OJ | C, 16–21 window | none | L2 | not proven | present in authority; stale Items prose denies it |
| Generic burst `$0275` | PC090OJ | C, 16–21 window | generic visual | unmapped | not proven | present but split across models |
| Bat death `$0275/$A8` | PC090OJ | C, 16–21 window | bat death | L2 | not proven | present; lifetime unresolved |
| Family 8/base `$0241` | PC090OJ | A in records 16–21 | “Rope Climber” is only a visual/legacy label here | stale L0 key | not consumed | current separate R1-S2 row/card is wrong |
| Floor/ceiling spike rows | claimed PC090OJ `$09EA` | not source-proven in R1-S2 | Tighe trap visuals | authorable rows exist | not established | wrong-subround promotion |
| Falling-water stream | hardware/base unresolved | unresolved | Tighe visual | unavailable/incomplete | not established | text overclaims PC090OJ |
| Fire pit | PC080SN Plane A | proven `$093A-$0949`, bank `$014`, mode 8 | fire/pit visual | Plane-A authoring | PC080SN package path | correct asset exists; prose must separate it from `$0224` |
| Standing water pit | PC080SN Plane A | proven bank `$01F`, mode 9 palette domain | water pit | Plane-A authoring | PC080SN package path | must remain distinct from falling stream |
| type0C/type0D/batch16/special019d/special09dc | PC090OJ technical domains | ? | none | metadata-only | not proven | correctly not absent, but incomplete authoring |

Visibility lifetime is unresolved for every present manifest identity. Consequently no line can be declared simultaneously free merely from record appearance.

## 7. Rope/family-8 reconciliation

The arcade schedule proves family 8/base `$0241` in R1 outside records 6–7. It does not place it in R1-S2 records 16–21. A rope-climbing pose is a valid visual observation, not a constructor, family, or spawn proof. The new table says family 8 is absent in R1-S2, while the older Bestiary prose and Composer live key still assert `object:castle.rope_climber.family8.r1`. Every stale occurrence is covered by `PALTOOL-003/004`; the old `verify_0091_handoff.py`, `verify_0092_bestiary_artifact.py`, `verify_0098_r1_boss_green_knight.py`, `gen_reindexed_pc090oj.py`, `server.py`, and Bestiary generator remain historical/stale carriers.

Conclusion: do not delete the family-8 graphics identity; remove its independent R1-S2 technical membership. The R1-S2 rope pose remains unresolved within the legal family-2/state domain until source closes it.

## 8. Fire/hardware-domain reconciliation

- R1-S2 investigated fire: PC080SN Plane A, tiles `$093A–$0949`, bank `$014`, mode-8 palette animation. It is not a sprite.
- `$0224`: PC090OJ marker-chain pit-flame-type actor, source-proven in R2 and R4. Its exact frame/timer/collision/palette path remains pending. It must remain represented, but never as the R1-S2 Layer-A fire.
- The phrase “pit flame” is ambiguous across these domains. Canonical labels must include hardware and context.

The 57 manifest omits `$0224`, while the older Bestiary includes it and the R1-S2 hazard paragraph discusses both. This is simultaneously a census and presentation defect (`PALTOOL-007/008`).

## 9. Falling-water reconciliation

The R1-S2 standing pool is proven PC080SN Layer A and uses the mode-9 water palette family. The current repository does not close a separate falling-stream PC090OJ base, constructor, renderer, or exact legal subrounds. Mode 9 identifies palette behavior, not sprite hardware. Therefore:

- “falling-water streams are a PC090OJ sprite” is overclaimed;
- no base is invented here;
- it cannot yet be counted as one of the 57 or safely excluded from that census;
- it belongs in the authority model as an unresolved environmental/technical candidate until source closes the domain.

## 10. Reward-kind audit

All use base `$0A5A`, compositor 2, technical identity bytes and embedded source line 0 for kinds 1–13 / line 3 for kinds 14–17. They materialize through the in-place `$40CCC->$40D32` death transition. None of the 17 per-kind Test mappings is proven consumed by Build 0573.

| Kind | Legal subrounds from current schedule authority | Test line | Human name |
|---:|---|---:|---|
| 01 | R1-S1, R2-S1, R4-S1, R5-S2, R6-S1 | 1 | Blue Crystal — Tighe visual alias only |
| 02 | R1-S1, R2-S1, R3-S1, R4-S1, R5-S1, R6-S1, R6-S2 | 0 | unresolved |
| 03 | R1-S1, R1-S2, R3-S1, R4-S1, R5-S1, R5-S2, R6-S1 | 0 | unresolved |
| 04 | R1-S2, R3-S2, R6-S1 | 0 | unresolved |
| 05 | R2-S1, R4-S1, R5-S2 | 0 | unresolved |
| 06 | R1-S1, R1-S2, R2-S1, R3-S1, R4-S1, R5-S1, R6-S1 | 2 legacy | unresolved |
| 07 | R1-S1, R2-S1, R2-S2, R3-S1, R4-S1, R5-S1, R6-S1 | 2 legacy | unresolved |
| 08 | no schedule occurrence found | 0 | unresolved |
| 09 | no schedule occurrence found | 0 | unresolved |
| 10 | R2-S1/S2, R3-S1/S2, R4-S1/S2, R5-S1/S2, R6-S1/S2 | 2 legacy | unresolved |
| 11 | R1-S1/S2, R2-S2, R3-S1, R4-S1, R5-S2, R6-S1/S2 | 1 | unresolved |
| 12 | R1-S1, R2-S1, R3-S1/S2, R4-S1, R5-S1, R6-S1 | unmapped | unresolved |
| 13 | R1-S2, R2-S1, R4-S1/S2, R5-S1, R6-S1/S2 | unmapped | unresolved |
| 14 | R1-S1, R2-S1, R3-S1, R4-S1, R6-S1 | unmapped | unresolved |
| 15 | R1-S1, R2-S2, R3-S2, R4-S1/S2, R5-S1, R6-S1 | unmapped | unresolved |
| 16 | R3-S1, R6-S2 | unmapped | unresolved |
| 17 | no schedule occurrence found | unmapped | unresolved |

Kind 01/Blue Crystal is proven absent from R1-S2 under the current technical-kind mapping. The alias does not add legality. Kinds 08/09/17 need an all-constructors absence proof before “absent from active gameplay” is stronger than “not found in the schedule.” Kinds 12–17 lack complete authored mappings. All 17 have Composer graphical child rows, but current production does not consume their per-kind keys.

## 11. 0154 manifest completeness audit

The 0154 schedule matrix is strong for the identities it models, especially player/weapons, field schedule, bats, reward schedule, and bosses. It is not a complete PC090OJ workload census. Required correction candidates are:

- add/split `$0224`, `$09EA`, `$00F4`, and R6 `$0179` active marker products;
- retain unresolved `$0DAB`, `$01FC`, `$0235`, `$0236`, `$0266`, `$0546`, `$05E9`, and `$09F6` until excluded or merged by source;
- separate R1 cave-block `$0179` semantics from R6 `$0179` materialization;
- represent unresolved falling-water hardware identity without inventing a sprite base;
- prove all constructors before global absence for reward kinds 08/09/17;
- keep presentation-only exclusions explicit rather than silently outside the denominator.

No manifest change was made.

## 12. 57-identity census audit

The existing 57 are 1 player, 4 weapons, 15 enemies, 17 rewards, 5 death/effect identities, 6 boss bodies, 6 boss auxiliary domains, and 3 other gameplay domains. This is not complete. The additional source-known/candidate domains above make “57 canonical identities” a versioned partial census, not the complete active-gameplay workload.

False/conflated identities: family-8 R1-S2 Rope Climber; shared-base `$0179` semantics; death/effect rows duplicated between actor and appearance models. Remaining unresolved technical domains include the marker products, falling stream, later scripted domains, and exact boss auxiliaries.

## 13. Unresolved-object audit

The UI correctly keeps `UNRESOLVED` visible rather than converting it to absent. However, “metadata-only” is not itself proof of no graphics: later bosses and source-known materialized bases already have Bestiary render resources under another registry. The three Bestiary unresolved cards (`$050B/$019D/$0D5F`) do not equal the five manifest unresolved technical identities, and neither set covers all unresolved handler products. Every metadata-only row needs a stable graphics-resource join or an explicit reason authoring is unavailable.

## 14. Composer rendered-roster audit

Browser automation was not required or introduced. DOM/render logic and the server oracle were inspected directly, and the actual generated HTML was parsed. Authoring mode hides `A`, shows P/C/?, groups by `object_id`, and adds disabled metadata-only rows. Presentation objects remain accessible. Failures are:

- stale rope live asset survives alias resolution;
- visually inferred R1-S2 spike rows are authorable;
- falling-water claims are not source-closed;
- metadata-only classification follows resolver coverage, not one graphics registry;
- friendly alias replaces the canonical name as primary text;
- per-round Bestiary cards and Composer scene rows do not share one semantic object model.

## 15. Composer palette-authoring audit

For the source-valid R1-S2 live rows, previews/swatches/index maps and move operations exist. New Line-2 authoring is server-blocked. Existing L2 bats/reward rows load, can be preserved, and can in principle be moved to 0/1/3; they are not trapped on L2. The defect is decision support: alternate lines are offered without checking target indices, MRD, colors, or context. Metadata-only objects cannot be edited even where another registry has graphics. Rewards 12–17 are graphically exposed but incompletely mapped and not production-consumed.

Save/reload preservation is covered by existing 0156 tests without mutating Test 2.0 during this audit. The test suite passes; it does not test the missing joins or the stale new-profile schema constructor.

## 16. Occupancy/line-release audit

Current Test 2.0 lines happen to match all corresponding manifest snapshot lines: zero present mismatches. Nevertheless occupancy is unreliable for allocation because:

1. it reads frozen `manifest_authored_line`, not the loaded/effective profile;
2. it excludes active/candidate objects omitted from 57;
3. all present lifetimes are unresolved, so results are potential, never simultaneous occupancy;
4. “verified” means a frozen 0573 key label, not a fresh generator join;
5. line-release alternatives are policy line numbers, not feasible remaps;
6. aliases and duplicate identities can suppress or double rows through `liveStable`.

Wrong/incomplete test cases: edit a copied profile line without regenerating 0154; introduce an R2 `$0224` row; move a legacy L2 object whose index map cannot fit; resolve a metadata-only object to an existing graphics card; change a production consumer key; load a context override. Current occupancy either stays stale or omits required constraints.

## 17. Composer↔Bestiary consistency audit

Common stable facts agree for player, four weapons, currently mapped field actors, bats, Green Knight, and technical reward codes. Mismatches are family-8 R1-S2 membership, human alias display, hazard domains, materialized identities, contextual round/subround claims, metadata-only versus rendered graphics, reward narrative, and current-consumption derivation. There are presently two semantic models plus generator literals, not one model.

## 18. Version/schema audit

- Application: `0.5.0` — correct visible version.
- Declared new profile schema: `palette-profile/v1`.
- Appearance schema: `pc090oj-subround-appearance/v1`.
- Stored Test 2.0 remains legitimate legacy `v0.4` and loads normalized in memory without rewrite.
- Bugs: `app.js::branch()` creates new `v0.4` profiles; `server.py::default_profile()` does likewise.
- Stale documentation: server module title says V0.2.
- Legitimate `v0.4` occurrences: legacy constant, compatibility tests, stored profiles, and migration documentation.

## 19. Bestiary generation-integrity audit

The generator writes a deterministic single HTML path from deterministic inputs, but this audit did not overwrite the protected Bestiary merely to rerun it. Its integrity guard covers selected boss/frame contradictions only. It cannot catch the current cross-manifest contradictions. Stale manually embedded chronological prose survives inside generated output. The desired repair is a joined fact model before rendering—not another appended correction panel.

## 20. Full PALTOOL defect ledger

The machine ledger contains exact claim, evidence, cause, repair kind, subrounds, and regression test for every row.

| ID | Severity | Surface | Defect / required repair |
|---|---|---|---|
| PALTOOL-001 | MAJOR | BESTIARY | False single-manifest header; declare fact-specific sources. |
| PALTOOL-002 | BLOCKER | BESTIARY | New authority appended beside contradictory old content; reconcile one model. |
| PALTOOL-003 | BLOCKER | BOTH | False independent family-8 R1-S2 Rope Climber membership; remove pending constructor proof. |
| PALTOOL-004 | MAJOR | COMPOSER | Legacy rope alias becomes a live scene row; quarantine migration key. |
| PALTOOL-005 | BLOCKER | BOTH | R1-S2 spike/crusher promoted to `$09EA` without constructor proof. |
| PALTOOL-006 | BLOCKER | BOTH | Falling stream called PC090OJ from palette mode alone; return hardware/base to unresolved. |
| PALTOOL-007 | BLOCKER | BESTIARY | `$0224` and R1-S2 Plane-A fire are ambiguously conflated; use disjoint identities. |
| PALTOOL-008 | BLOCKER | MANIFEST | 57 omits active `$0224/$09EA/$00F4/$0179` marker products; expand census. |
| PALTOOL-009 | MAJOR | MANIFEST | `$0179` cave block and R6 materialization require semantic split. |
| PALTOOL-010 | MAJOR | MANIFEST | Known `$0DAB` technical domain omitted rather than unresolved. |
| PALTOOL-011 | MAJOR | MANIFEST | Seven additional handler-product bases absent from census. |
| PALTOOL-012 | MAJOR | BESTIARY | Items prose denies cards/transform rendered later; remove stale narrative. |
| PALTOOL-013 | MAJOR | BESTIARY | Reward cards deny Kind-01 alias; integrate Tighe provenance consistently. |
| PALTOOL-014 | BLOCKER | COMPOSER | Occupancy uses manifest line snapshot, not live effective profile. |
| PALTOOL-015 | BLOCKER | COMPOSER | Occupancy excludes consumers outside 57. |
| PALTOOL-016 | MAJOR | COMPOSER | Alternate lines reported without feasibility checks. |
| PALTOOL-017 | MAJOR | COMPOSER | Metadata-only determined by resolver drift, not graphics-resource authority. |
| PALTOOL-018 | MAJOR | BOTH | Round-wide galleries imply subround legality; label graphics-only or join appearance. |
| PALTOOL-019 | MAJOR | BESTIARY | R1-S2 hazard box says both unresolved and proven. |
| PALTOOL-020 | MAJOR | BESTIARY | Generator “sole semantic source” contract is false. |
| PALTOOL-021 | MAJOR | BESTIARY | Consistency guard ignores cross-model facts. |
| PALTOOL-022 | MINOR | COMPOSER | New client-side profiles use stale `v0.4`. |
| PALTOOL-023 | MINOR | COMPOSER | New server defaults use stale `v0.4`. |
| PALTOOL-024 | MINOR | COMPOSER | Server title says V0.2. |
| PALTOOL-025 | MINOR | COMPOSER | Human alias visually outranks canonical identity. |
| PALTOOL-026 | MAJOR | COMPOSER | Legacy L2 relocation has no feasibility result. |
| PALTOOL-027 | MAJOR | BOTH | Build-0573 consumption is a frozen label, not current consumer derivation. |
| PALTOOL-028 | MAJOR | MANIFEST | Kinds 08/09/17 global absence exceeds the stated schedule-only proof. |
| PALTOOL-029 | INFORMATIONAL | BOTH | Live Test 2.0 currently equals stored line snapshots; preserve as passing test. |
| PALTOOL-030 | BLOCKER | COMPOSER | R1-S2 authoring roster is not complete enough for safe allocation. |
| PALTOOL-031 | MAJOR | BESTIARY | Contextual cards lack their own appearance provenance. |

Totals: 31 defects — 9 BLOCKER, 17 MAJOR, 4 MINOR, 1 INFORMATIONAL. Surface ownership: 11 COMPOSER, 9 BESTIARY, 5 MANIFEST, 6 BOTH.

## 21. Proposed regression tests

1. Reject technical R1-S2 family-8 membership without a cited constructor and record.
2. Require R1-S2 fire to resolve only to PC080SN `$093A–$0949`; require `$0224` only in proven R2/R4 contexts.
3. Reconcile every contextual Bestiary fact against appearance authority or label it historical/graphics-only.
4. Require every human alias to retain canonical ID and provenance.
5. Prove authored mapping and production consumption independently from live sources.
6. Never map unresolved lifetime to absence or simultaneous residency.
7. Require every authoring row to resolve to one stable authority identity.
8. Require every P/C manifest identity to have a live Composer asset or justified metadata-only record.
9. Require a graphics-resource reason for every metadata-only classification.
10. Reject duplicate/conflicting technical identities unless an explicit shared-resource relation exists.
11. Reject global single-manifest claims when multiple fact authorities are active.
12. Compare all handler-produced PC090OJ bases with manifest included/excluded inventory.
13. Require all-creator coverage for `PROVEN_ABSENT`.
14. Compute occupancy from the loaded profile/context and the complete live consumer set.
15. Validate line-release candidates with index capacity, MRD, color, protected-line, and context rules.
16. Test legacy L2 round trip and movement to a solver-validated editable line.
17. Test that new profiles use `palette-profile/v1`, while legacy `v0.4` loads without rewrite.
18. Parse generated HTML into fact keys and fail on contradictory current claims/status badges.

## 22. Defects blocking future fire-pit work

`PALTOOL-005`, `006`, `007`, `008`, `014`, `015`, `019`, `027`, and `030` block palette allocation. The critical issue is not the proven PC080SN fire asset; it is an incomplete/incorrect co-resident roster and occupancy calculation. Line 1 cannot be declared available while R1-S2 reward 11, unresolved lifetimes, omitted identities, and stale hazard rows are not reconciled from live sources.

## 23. Exact recommended Andy repair scope

Andy should receive one bounded reconciliation task:

1. Correct/extend the appearance census from arcade constructors/render paths, including explicit included/excluded reasons.
2. Create one joined read-only semantic model for appearance, graphics resource, alias, Test 2.0 effective mapping, and current generator consumption.
3. Remove stale R1-S2 family-8 and unproven `$09EA`/falling-stream assertions; preserve visual aliases as aliases.
4. Keep PC080SN R1-S2 fire/water separate from PC090OJ `$0224` and unresolved stream candidates.
5. Rebuild Composer roster, metadata-only status, occupancy, and line release from the joined model.
6. Regenerate one coherent Bestiary, removing superseded chronological prose rather than appending another table.
7. Add the 18 regression classes above, including full rendered-HTML contradiction checks.
8. Preserve Test 2.0 authored colors/index maps; do not make palette decisions during reconciliation.

## 24. Files changed by this audit only

- `tools/analysis/audit_palette_composer_post0156.py`
- `analysis/graphics_optimizer/palette_composer_post0156_defects.json`
- this report

All pre-existing/concurrent modifications were preserved.

## 25. Production changes: NONE

No assembly, remap, generator production path, or runtime source was changed.

## 26. Test 2.0 changes: NONE

The file remained byte-identical at the reported SHA.

## 27. Bestiary/Composer changes: NONE

No Composer, Bestiary generator, or Bestiary HTML fix was made. Only read-only audit tooling and artifacts were added.

## 28. ROM/build number: NONE

No ROM was built. Counter remains 573. Final classification:

`NOT_READY_BLOCKING_DEFECTS`

The current automated 0156 tests pass, but they validate the integration's own 57-object assumptions rather than completeness and whole-document consistency.

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0157
