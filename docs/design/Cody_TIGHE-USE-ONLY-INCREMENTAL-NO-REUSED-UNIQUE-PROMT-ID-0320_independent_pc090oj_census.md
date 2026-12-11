# Cody’s independent original arcade PC090OJ census

PROMT-ID-0320 · 2026-12-11 · HEAD `9446e18e` · Genesis build counter 607

The [HTML actor census](Cody_arcade_actor_census.html) now covers the entire round/subround index. It has an appearance matrix, actor and subround filters, assembled frame galleries, arcade palette variants and links to the exact program, tile and color data. The inventory is partial. The full set of live actor appearances and animation states remains open.

| Domain | Accounted for |
| --- | --- |
| Game index | 75 actor or graphical-effect rows, all with galleries. 72 have source-linked or sampled appearances. Reward kinds $08, $09 and $11 have graphics and palette evidence with placement unresolved. |
| Backing geography | 6 rounds, 18 subrounds, 138 backing records, 565,248 stored cells and 4,214 candidate markers in $31–$7B. Marker records retain exact coordinates, original pointer provenance, and the $041362 classifier branch. A matched stored marker is a prerequisite for the applicable hunter routes. |
| Field schedule and constructor tables | 330 physical slots in 66 blocks, all 12 scheduled families, 27 family-template rows, all 22 record-type rows linked, six primary bosses, and 17 reward kinds. The $040BC2 dispatch has 35 state entries and 20 unique targets. |
| Composition programs | 964 table rows including 270 zero-displacement rows, 692 distinct pointer targets, 530 mode/selector pairs present in actor galleries. 162 program addresses lack a qualified actor join. Some targets are table/format candidates pending reachability. |
| Assembled resources | 1,842 distinct ordered component assemblies, including mirrored layouts and coordinate-only variants. 166 original palette assignments and 8,555 graphics/palette bindings retain original pens, words and RGB, plus palette bank and source context. 25,406 selector links include different source steps, contexts and aliases. |
| Publication evidence | 73 local $046790 marker-seed call candidates, 249 candidate actor graphics-field writes, 30 Ghidra constructor/publication references and 58 literal PC090OJ hardware references. Direct address references and logical actor fields are separately indexed. Indirect effects and inline destination ownership remain open. |

## Source and runtime findings

- $04A086 selects field templates, modes and reward options from $04A104. $045684 determines field palette overrides from original round tables. $040D64–$040DAC selects reward frames relative to base $0A5A. Seven field families reuse the earlier Cody source-selected movement/attack routines. Added code-selected ground, airborne and attack poses for the other five families. Family $05’s projectile at $434BA uses selectors $DA–$DC under $042CE4. Named identities come from independently source-verified actor evidence, with technical labels for unqualified identities.
- $0540CC–$0546A8 selects original body, weapon and death tables. The gallery includes body pairings and four weapon overlays. Two original arcade SAT snapshots match the assembled player body and equipped Sword. Remaining special player states and exact equipment overlay eligibility are open.
- $0452DA–$045306 selects sprite control $006x for the initial outdoor section and $FF8x for the castle/boss section. In the six boss fixtures the palette tap observed $FF83 and actual banks $40–$4F. $047004–$047088 writes bank $4F pens 1–15 using six source rows at $04708C and eight valuations per round. Of 152 sampled boss-frame variants using $4F, 150 match one of those valuations. The remaining two match the pre-writer initializer and have the writer flag clear. The unqualified $30-range palette probe in the older boss harness is superseded for these captures by the actual control register and palette RAM.
- Original arcade MAME samples cover all 18 subrounds with selector-assisted entry and recorded scripted input. The decoder matches 1,008 field-slot variants across 12 outdoor/castle contexts and 221 boss-slot variants across all six S3 rooms. Matching compares tile code, SAT order, relative X/Y, flips and palette nibble, with effective palette words captured separately. Six focused R3-S1 comparisons match the four-piece falling-water pose at cursor 50, the nine-piece rope pose at cursor 55, and the player body and Sword at both cursors.
- Same-frame boss assemblies include 108 R5 and 38 R6 variants where every structural slot matched. They preserve original SAT placement relative to neighboring components. These fixtures verify sampled animation and bank states. Boss attack branches and slot retirement coverage remain partial.
- Rechecked the late R6 scripted dispatch directly. $04C4EA is reached from live cursor $7F at strip group 8. Cursor $84 instead reaches the bat/axe route via $04C48E → $04B48A → $045B18. The two other source-qualified R6 Flying Demon type-$09 calls are at cursors $75 and $7A. $0D06’s natural R5/R6 and checkpoint alternatives remain conditional on a matching live marker, including R6’s separate $04CC14 checkpoint seed.
- R3-S1’s position-only programs retain their seed identity and step. Unqualified $0266/$6C and generic-retirement fragments stay in the machine evidence with their geometry and limitations. The gallery preserves the earlier independent fish, rotating rock, striped insect and wave research with source context for provisional frames.

## Reproduction

The generator’s audited repository reads used the original program and PC090OJ ROMs, original Ghidra exports, source inputs for reused Cody decoders, existing original arcade SAT snapshots and the Cody-owned reduced MAME records. The audited reads included no Bestiary, shared workload manifest, Palette Composer files, or actor-classification data owned by Andy. The persistent independence and ownership rules are recorded in [AGENTS.md](../../AGENTS.md).

Generate from the saved evidence:

```sh
python3 tools/graphics_optimizer/build_cody_pc090oj_census.py
```

Repeat the original arcade runtime harvest and update the reduced evidence:

```sh
bash tools/mame/run_cody_pc090oj_census_mame.sh /tmp/cody-0320-boss-live boss
bash tools/mame/run_cody_pc090oj_census_mame.sh /tmp/cody-0320-field field
python3 tools/graphics_optimizer/build_cody_pc090oj_census.py \
  --reduce-boss-traces /tmp/cody-0320-boss-live \
  --reduce-field-traces /tmp/cody-0320-field
```

- [Census JSON](../../analysis/graphics_optimizer/cody_pc090oj_census/census.json)
- [Boss SAT and palette evidence](../../analysis/graphics_optimizer/cody_pc090oj_census/boss_arcade_mame.json) and [field SAT and palette evidence](../../analysis/graphics_optimizer/cody_pc090oj_census/field_arcade_mame.json)
- [Extractor](../../tools/graphics_optimizer/build_cody_pc090oj_census.py), [renderer](../../tools/graphics_optimizer/render_cody_pc090oj_census.py), and [representative gallery thumbnails](../../analysis/graphics_optimizer/cody_pc090oj_census/gallery_review.png)

Validated the gallery’s index and JSON references, pen sets against raw 4-bit graphics, original palette lengths, embedded PNGs and script syntax. Visually inspected the representative thumbnail sheet. The Windows Chrome process could not start under WSL because the interop socket was unavailable, so browser interactions remain unverified.

## NEXT ACTION

Continue from `decoded_compositor_resources`, `scripted_marker_seeds`, `candidate_actor_graphics_writes` and the observed unmatched rows in the reduced arcade evidence. First qualify the 135 well-formed general programs among the 162 unjoined addresses against the original field, child and scripted selector writers. Follow the special-program seeds and computed register paths in parallel with the classifier routes that have no constructor/publication join. Capture event-driven selectors beyond initial stage windows and qualify boss attacks, remaining reward triggers, checkpoint/reversal-dependent hazards, direct presentation producers and palette overrides. Closure requires evidence for both resolved and unused domains, with no inference of absence from a missed capture.

This is an offline original arcade evidence task. OPEN-006 remains open. No production change, ROM build, counter change, commit or push.
