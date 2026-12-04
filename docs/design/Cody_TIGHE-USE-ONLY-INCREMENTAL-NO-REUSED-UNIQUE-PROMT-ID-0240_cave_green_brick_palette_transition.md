# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0240

## Phase 0

Starting HEAD `a44709b7`, branch `rastan-direct-proposal`, counter 585 and 139 porcelain entries. Offline infrastructure. KF-068, KF-079 and DEF-004 apply to semantic publication, scroll ownership and offline palette conversion. OPEN-006 receives offline evidence. The 0234 proof and 0239 frozen-palette conflicts agree. No registry change or issue closure.

## Result

The first geographical static palette change passes the complete midpoint 51–52 fixture. Three L3 writes accommodate all 20 incoming green-brick uses. The 0234 assignments and the colors of every retained use remain intact. Layer B bank 10 stays on L2 with the original index mapping. The approved waterfall pair keeps ownership of L3:14/15 throughout the overlap.

### CRAM and consumers

The table lists Genesis CRAM words at indices 0–15. The two waterfall destinations shown at initialization follow the original four-phase trajectory when active.

| Line and configuration | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | A | B | C | D | E | F |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L2 before and after | 0000 | 0000 | 0604 | 0680 | 0820 | 0420 | 0620 | 0660 | 0440 | 0640 | 0644 | 0AA6 | 0644 | 0422 | 0000 | 0A88 |
| L3 preceding, leased initializer | 0000 | 0202 | 0422 | 0660 | 0640 | 0442 | 0A84 | 0862 | 0644 | 0440 | 0662 | 0880 | 0220 | 0886 | 0AA6 | 0AA6 |
| L3 revised, leased initializer | 0000 | 0202 | 0422 | 0000 | 0040 | 0082 | 0A84 | 0862 | 0644 | 0440 | 0662 | 0880 | 0220 | 0886 | 0AA6 | 0AA6 |

| Slot | Before → after | Prior use count across 0234 | Incoming brick use |
|---|---|---:|---|
| L3:3 | `$0660 → $0000` | 16 | Opaque black, source pen 2 in all 20 brick uses |
| L3:4 | `$0640 → $0040` | 15 | Dark green, source pen 10 in 18 brick uses |
| L3:5 | `$0442 → $0082` | 26 | Brighter green, source pen 12 in all 20 brick uses |

The exact old and new use identities are in the result JSON. Since none of the retained 0234 uses reference the three changed words, their rendered colors are unchanged. Sixty proposed incoming mappings from 0239, all in the waterfall banks, use other static L3 indices. This keeps them valid on both sides of the transition. They remain on their same palette line. No established 0234 mapping was revised. The final union contains 1,407 exact source hashes and 1,406 exact encoded patterns. There are no additional encodings per source hash or phase-dependent copies.

### Brick color quality

The bounded search tried 144 pairs near the arcade greens with opaque black in the third released entry. Nineteen pairs passed the frozen-palette mapping and clear lightness-order constraints. Assigning both greens their normally quantized values, `$0060/$00A0`, leaves 16 of 20 brick uses outside the strict fit. The selected solution minimizes peak brick error among the fits found, then placement-weighted mean. It maps the two arcade greens `$0180/$0280` to `$0040/$0082` at ΔE00 8.3415 and 6.1061. The full brick fit has peak **18.1047** and placement-weighted mean **11.2633**. The minimum-mean alternative, using `$0060/$0286`, improves the mean by about 0.04 and raises the peak to 21.2428. The selected solution preserves original static lightness ordering for source pairs separated by at least 3 CIE L* units, as well as all distinct opaque colors and transparent pixels.

## Switch boundary and reversals

Counts below are selector-0 columns published **after** the named full seed. The proof tracks the last writer of all 64 physical columns, using the actual prior and incoming mapped consumers of the three changed indices. No tested ring contains both an old user and a new user. This full-ring separation applies at any camera crop. It includes any horizontal reversal that leaves the publication frontier intact.

| Seed | Last publication with any old consumer resident | First publication with any new consumer resident |
|---|---:|---:|
| 46, ordinary start | 291 | 369 |
| 50, checkpoint | 35 | 113 |
| 52, later checkpoint | None in the rebuilt ring | 0, at the seed |

On the ordinary reference, the last old column is record 50 column 35. It is overwritten at publication 292. Record 52 column 48 introduces the first new consumer at publication 369. The three words can be staged at **midpoint 51**, center X 2816, publication **311**, live cursor 51. The conservative safe window is from the completion of publication 292 through the same commit that presents publication 369. At the forward reference speed, the first possible horizontal exposure of bank 1 follows at A X 3121, center X 3297. Publication provides the safe deadline even when the viewport changes differently from that reference. The equivalent checkpoint-50 window is publications 36–113. Reversing before publication 369 after the switch leaves the new words in effect. The old tile consumers cannot return without a rebuilt seed. A restored ring must choose the appropriate words before display release. The seed-52 result checks ownership for the audited brick patterns only. Its complete viewport can extend beyond midpoint 52, so the test leaves full checkpoint palette coverage open.

Waterfall acquisition, hold, release and the original effective `$1D` callback stay as in 0233. These writes target static slots only, and leave all five applicable animation states and all four holds intact. Plane B remains independently published under bank 10. Original bank-9 writer row 2 remains source state and does not replace any of the tested B names or words.

## Verification and previews

- Independent checker accepted all five preceding configurations, the live-49 regression and the prior midpoint 50–51 trajectory. Their published 0234 artifacts remain byte-identical.
- Midpoint 51–52 passes **607 A and 847 B uses** in each of the nine tested animation states. The **587 nonbrick A uses and all 847 B uses** also pass with the old static words before the switch. All 64 cave/exterior hash separations hold.
- The matched terrain image combines Plane A over independently scrolled Plane B. The upper pair shows the cave approach at A X/Y 3088/252. The lower pair shows the mixed entrance at A X/Y 3151/252, with 35,613 exposed B pixels and 5,062 waterfall-owned A pixels. The image shows original and candidate phase 1 at identical camera and publication states. Both pairs were inspected visually. The evidence is an offline terrain projection with conditional Y witnesses. It leaves gameplay reachability and native switch timing untested.

[Matched arcade and Genesis terrain previews](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/cave_green_brick_transition_preview.png) · [Palette, stable mappings, transition proof, consumers and checker outputs](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/cave_green_brick_transition_result.json) · [Reproducible audit](../../tools/graphics_optimizer/optimize_r3s1_brick_transition.py)

```sh
python3 tools/graphics_optimizer/optimize_r3s1_brick_transition.py
```

## Architecture and issue impact

The future semantic boundary is the original published terrain frontier before the existing staged CRAM/VBlank commit. The offline result leaves arcade progression, scrolling and original palette writers in charge. No hardware tail, runtime buffer, mirrored tilemap, additional timer or chip emulation was added or retired. KNOWN_FINDINGS Option A. OPEN-006 gains offline evidence and stays open. No issue closed. The runtime terrain-pattern and swinging-rope defects remain deferred. No runtime, Palette Composer, profile, audio, ROM, or build-counter changes. No build, commit or push.

## NEXT ACTION

Review this first geographical static palette change and the matched terrain previews before continuing into the green-brick region. Midpoint 52 is the coverage limit.
