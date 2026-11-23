# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0160

# Reward-kind to arcade item-name authority

Date: 2026-11-19  
Agent: Cody  
Scope: source research and durable naming authority only  
Starting repository state: branch `rastan-direct-proposal`, HEAD `ab046225f6be5abd0d90d286b4e276c885ee77e5`, build counter `573`

## Result

The arcade source proves names for 14 of the 17 technical reward kinds. Three remain unresolved: kinds 08, 09, and 17. They have real graphics, identities, values, and collection handlers, but none of their exact PC090OJ codes occurs in either attract item-icon table. Assigning them a displayed arcade name would therefore be an invention.

The attract sequence has 13 player-facing headings. Three—AXE, HAMMER, and FIRE SWORD—belong to the separate weapon pickup/event and equipped-weapon systems, not to `reward.kind01..17`. The other ten headings cover 14 reward kinds because JEWEL has three color variants, while MEDICINE and POISON each have two strength/forms.

The three JEWEL mappings are:

- `reward.kind01`, `$0A5A`: Blue Jewel.
- `reward.kind02`, `$0A5B`: Yellow Jewel.
- `reward.kind03`, `$0A5C`: Red Jewel.

The arcade heading remains `JEWEL`; color is a technical/display variant beneath that category.

## Why this is source proof rather than icon resemblance

The reward transform at `$40CCC..$40D32` selects base `$0A5A`, compositor 2, animation `(kind-1)+$13`, identity `$40C2E[kind-1]`, and value `$40C40[kind-1]`. This yields 17 exact gameplay PC090OJ codes.

The attract implementation independently decodes its headings from `$5672A` and `$5697E`, and copies icon descriptors from `$56226` and `$562B0` through `$56114`. Each descriptor is `{attribute,Y,source code,X}`. Fourteen attract descriptors use the *same exact PC090OJ codes* as gameplay rewards. Their authored Y positions put them in the same screen bands as the decoded headings. That exact code-and-position join is the naming bridge:

| Attract heading | Authored icon Y | Exact reward codes |
|---|---:|---|
| SHIELD | `$00E0` | `$0A6E` |
| MANTLE | `$0110` | `$0A6F` |
| ARMATURE | `$0140` | `$0A70` |
| MEDICINE | `$0170` | `$0A5F`, `$0A60` |
| POISON | `$0190` | `$0A5D`, `$0A5E` |
| GOLD SHEEP | `$01B0` | `$0A63` |
| JEWEL | `$01DC` | `$0A5A`, `$0A5B`, `$0A5C` |
| RING | `$019C` on page B | `$0A69` |
| ROD | `$01C0` on page B | `$0A67` |
| NECKLACE | `$01E0` on page B | `$0A65` |

The player-status dispatcher supplies a second independent check. Identity `$12/$13` subtracts power (POISON), `$14/$15` adds power (MEDICINE), `$16` sets maximum power (GOLD SHEEP), `$11` arms the speed status (RING), `$1A/$1B` arm the ROD/NECKLACE status fields, and `$0D..$10` select four protection states.

The jewel colors come from the actual arcade PC090OJ cells under their established embedded Line-0 palette, not from a screenshot guess:

- kind 01 uses the blue/cyan ramp at indices 9–12;
- kind 02 uses the yellow/gold ramp at indices 4–6;
- kind 03 uses the red/orange ramp at indices 2–5.

Tighe's screenshots establish the player-visible color names; the ROM graphics and palette establish which kind owns each color.

## Complete technical mapping

| Reward kind | Code | Anim | Canonical arcade name | Variant/color | Attract entry | Gameplay effect | Evidence | Confidence |
|---|---:|---:|---|---|---|---|---|---|
| 01 | `$0A5A` | `$13` | JEWEL | Blue | page A descriptor 14, JEWEL band | bonus points, value `$0010` | exact attract/gameplay code; blue arcade ramp | `SOURCE_PROVEN_VARIANT` |
| 02 | `$0A5B` | `$14` | JEWEL | Yellow | page A descriptor 15, JEWEL band | bonus points, value `$0020` | exact attract/gameplay code; yellow arcade ramp | `SOURCE_PROVEN_VARIANT` |
| 03 | `$0A5C` | `$15` | JEWEL | Red | page A descriptor 16, JEWEL band | bonus points, value `$0030` | exact attract/gameplay code; red arcade ramp | `SOURCE_PROVEN_VARIANT` |
| 04 | `$0A5D` | `$16` | POISON | `$0100` reduction form | page A descriptor 11, POISON band | `$54FA4`: power `-$0100` | exact code + effect dispatcher | `SOURCE_PROVEN_VARIANT` |
| 05 | `$0A5E` | `$17` | POISON | `$0200` reduction form | page A descriptor 12, POISON band | `$54FBC`: power `-$0200` | exact code + effect dispatcher | `SOURCE_PROVEN_VARIANT` |
| 06 | `$0A5F` | `$18` | MEDICINE | `+$0400` power form | page A descriptor 9, MEDICINE band | `$54FD4`: power `+$0400` | exact code + effect dispatcher | `SOURCE_PROVEN_VARIANT` |
| 07 | `$0A60` | `$19` | MEDICINE | `+$0800` power form | page A descriptor 10, MEDICINE band | `$54FEC`: power `+$0800` | exact code + effect dispatcher | `SOURCE_PROVEN_VARIANT` |
| 08 | `$0A61` | `$1A` | unresolved | unresolved | absent | value `$0020`; identity `$1D` reaches sound-only `$55060` | no attract descriptor | `UNRESOLVED` |
| 09 | `$0A62` | `$1B` | unresolved | unresolved | absent | value `$0020`; identity `$1C` reaches sound-only `$55054` | no attract descriptor | `UNRESOLVED` |
| 10 | `$0A63` | `$1C` | GOLD SHEEP | — | page A descriptor 13 | `$55004`: power becomes `$3000` | exact code + text + effect | `SOURCE_PROVEN` |
| 11 | `$0A65` | `$1D` | NECKLACE | — | page B descriptor 2 | `$5503E`: arms `A5+$140C`; double point value | exact code + text + effect | `SOURCE_PROVEN` |
| 12 | `$0A67` | `$1E` | ROD | — | page B descriptor 1 | `$55028`: arms `A5+$1410`; attract effect text is `?` | exact code + text + effect field | `SOURCE_PROVEN` |
| 13 | `$0A69` | `$1F` | RING | — | page B descriptor 0 | `$54F60`: timed status; weapon speed up | exact code + text + effect | `SOURCE_PROVEN` |
| 14 | `$0A6E` | `$20` | SHIELD | — | page A descriptor 6 | `$54F08`: protection state 0; enemy-attack damage reduction | exact code + text + effect | `SOURCE_PROVEN` |
| 15 | `$0A6F` | `$21` | MANTLE | — | page A descriptor 7 | `$54F1E`: protection state 1; enemy damage halved | exact code + text + effect | `SOURCE_PROVEN` |
| 16 | `$0A70` | `$22` | ARMATURE | — | page A descriptor 8 | `$54F34`: protection state 2; all enemy damage reduced | exact code + text + effect | `SOURCE_PROVEN` |
| 17 | `$0A71` | `$23` | unresolved | unresolved | absent | `$54F4A`: protection state 3 | no attract descriptor | `UNRESOLVED` |

Kinds 04/05 and 06/07 are source-proven members of the POISON and MEDICINE categories, respectively. The arcade gives them different graphics and effect strengths but does not provide separate player-facing variant names; future tools should not invent “small,” “large,” or color labels.

## Reverse authority

| Canonical name | Reward kind(s) | Variant notes |
|---|---|---|
| AXE | none | separate weapon event: subtype/state 2; equipped overlay is also separate |
| HAMMER | none | separate weapon event: subtype/state 3; equipped overlay is also separate |
| FIRE SWORD | none | separate weapon event: subtype/state 4; equipped overlay is also separate |
| SHIELD | 14 | one attract-visible reward form |
| MANTLE | 15 | one attract-visible reward form |
| ARMATURE | 16 | one attract-visible reward form |
| MEDICINE | 06, 07 | two effect-strength forms; no separate arcade names |
| POISON | 04, 05 | two effect-strength forms; no separate arcade names |
| GOLD SHEEP | 10 | one attract-visible reward form |
| Blue Jewel | 01 | arcade category JEWEL |
| Red Jewel | 03 | arcade category JEWEL |
| Yellow Jewel | 02 | arcade category JEWEL |
| RING | 13 | one attract-visible reward form |
| ROD | 12 | one attract-visible reward form; attract description is `?` |
| NECKLACE | 11 | one attract-visible reward form |

## Weapon pickups and equipped weapons

AXE, HAMMER, and FIRE SWORD must not be assigned reward-kind numbers. The `$10D2C8` weapon-event path dispatches subtype 2 to `$54EDC` (AXE/state 2), subtype 3 to `$54EC6` (HAMMER/state 3), and subtype 1 to `$54EF2` (FIRE SWORD/state 4). The equipped render overlays selected by `A5+$12FA` are another distinct identity again. The attract screen's weapon illustrations use codes `$050D/$050E/$0511/$0512/$0513/$0516`, not any of the 17 `$0A5A..$0A71` reward cells.

Future tools therefore need separate records for weapon pickup/event identity and equipped weapon overlay identity. Neither should be hidden under a reward-kind alias.

## Why 17 does not equal 13

The 13 attract headings divide as follows:

- 3 separate weapon-system categories: AXE, HAMMER, FIRE SWORD;
- 10 reward-system categories: SHIELD, MANTLE, ARMATURE, MEDICINE, POISON, GOLD SHEEP, JEWEL, RING, ROD, NECKLACE.

Those ten reward headings account for 14 technical kinds: JEWEL contributes three, MEDICINE two, POISON two, and the other seven one each. Technical kinds 08, 09, and 17 do not occur in the attract icon tables and remain unresolved. Prior schedule research also found no schedule occurrence for those three, while leaving other constructors unresolved; this report does not upgrade them to globally unused.

## Naming rule for future tools

Use the exact attract heading as the primary category. Add only a source-proven variant. Keep the stable technical identity secondary:

```text
Blue Jewel
Reward Kind 01 · $0A5A

MANTLE
Reward Kind 15 · $0A6F
```

For kinds 04/05 and 06/07, use POISON or MEDICINE plus the neutral technical strength/form detail. Do not invent a color or size name. For kinds 08/09/17, retain `Unresolved Reward Kind XX` until new source evidence identifies them.

## Withdrawn terminology audit

The withdrawn `Crystal` terminology still appears in current-facing generated/tooling surfaces. Andy should correct these together so generated artifacts and tests agree:

1. `tools/graphics_editor/appearance_authority.py:57-62` — live human-alias authority used by Composer/joined model.
2. `analysis/graphics_optimizer/build_gameplay_workload_manifest.py:188-194` — generator that writes the current workload alias.
3. `analysis/graphics_optimizer/pc090oj_gameplay_workload_manifest.json:11289-11294` — current machine-readable workload output.
4. `tools/graphics_optimizer/build_bestiary.py:1089` — current Bestiary-facing roster correction; line 1190 is a non-facing source comment using the same stale example.
5. `docs/design/rastan_actor_bestiary.html:131` and its reward card at line 256 — generated current-facing Bestiary output.
6. `tools/graphics_editor/paltool_ledger.py:56` and `analysis/graphics_optimizer/paltool_repair_status.json:190` — current repair-ledger claim.

Harmless fixtures that must be updated in the same later implementation so the corrected authority passes are `tools/graphics_editor/test_appearance_authority.py:83-89` and `tools/graphics_editor/test_joined_model.py:75`.

Historical-only occurrences remain in `AGENTS_LOG.md` and PROMT-ID-0154/0156/0157/0158 reports. The post-0156 audit script/JSON also record the then-current defect and are historical audit evidence, not current naming authority. `tools/analysis/build_pc090oj_subround_appearance_manifest.py` generates the historical 0154 report and should not be treated as current authority.

The unrelated hardware-clock use in `tools/sgdk/inc/ext/mw/16c550.h` is not item terminology.

## Exact later changes for Andy

After this research task, Andy should make one coordinated tool-only naming repair:

1. remove the stale kind-01 human alias authority;
2. install this JSON as the single kind-to-name input, or copy its exact mapping into the existing joined authority without creating a competing registry;
3. display kind 01 as Blue Jewel, kind 02 as Yellow Jewel, and kind 03 as Red Jewel under category JEWEL;
4. apply the remaining mappings exactly as listed above;
5. leave kinds 08/09/17 unresolved;
6. represent AXE/HAMMER/FIRE SWORD as separate pickup/event and equipped-overlay identities, with no reward-kind assignment;
7. regenerate the workload output and Bestiary and update the affected fixtures/ledger assertions atomically;
8. do not change appearance legality, palette decisions, Test 2.0, sprite graphics, production assembly, or ROM behavior as part of the naming repair.

## Files and non-changes

Created:

- `analysis/graphics_optimizer/reward_kind_arcade_item_name_map.json`
- this report

Appended reusable evidence to `AGENTS_LOG.md` as required by project policy. Production source, Palette Composer, Bestiary, Test 2.0, 0158 work, workload manifests, palette decisions, assembly, builds, and ROMs were not changed.

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0160
