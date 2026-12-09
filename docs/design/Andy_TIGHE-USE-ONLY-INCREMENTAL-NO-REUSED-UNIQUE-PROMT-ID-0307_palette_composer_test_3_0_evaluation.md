# Palette Composer and production Test 3.0: evaluation (PROMT-ID-0307)

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0307

**Agent:** Andy. **Type:** evaluation only. **Baseline:** Build 0605, counter 605, branch `rastan-direct-proposal`.
**Profile evaluated:** a disposable byte-copy of the current working-tree
`analysis/graphics_optimizer/editor_policy/Test_3_0.json` (SHA-256 `3638114fd79d95fe…`, 4,500,244 bytes),
not the 0286 reference fixture. Production Test 3.0 was never written. Its SHA was the same before and after.

## 1. Verdict

The Palette Composer can author **terrain** for production Test 3.0, with one serious safety gap.
It **cannot author sprites that the ROM consumes.** Two separate problems cause this:

1. **The build ignores Test 3.0's sprite data.** Test 3.0 holds 666 R3-S1 sprite bindings and 386
   assembled sprite facings under `progressive`. No build stage reads them. The PC090OJ generators
   (`gen_reindexed_pc090oj.py`, `gen_pc090oj_palsel_lut.py`) still read only the legacy root
   `usage_palette_mappings`: 41 entries, keyed by R1/P1 object, scene-independent. Cody recorded this
   producer gap in 0292 and 0293, and it is still open at 0605.
2. **The editor has no way to edit sprites on Test 3.0.**
   - The Progressive tab draws the sprite facings but lets you select or edit none of them.
   - The legacy Sprites tab shows the R1/P1 roster. Every gesture there that maps a colour goes
     through `mapWithAuto`, which is blocked on v2 profiles with an "automatic operations disabled"
     alert. That includes clicking, dragging, "Map to Closest Legal" and "Add Natural Genesis Color".

So the upcoming sprite palette correction work has no editor path that reaches the ROM today.
**Terrain** edits do reach the build: `compile_pc080sn_genesis.py` resolves Test 3.0 through the shared
resolver. But the editor saves edits that the build then rejects (§4.2).

## 2. What I tested, and how

- Server: the unmodified `tools/graphics_editor/server.py`, with `RASTAN_PALETTE_POLICY_DIR` pointing at a
  disposable copy of `editor_policy/`. It ran under Windows Python on 127.0.0.1.
  - Windows could not reach WSL's loopback in this session (connection refused).
  - Exposing the WSL server on the network interface was blocked, and I did not pursue it.
- Browser: real headless Google Chrome, driven over DevTools with the existing `verify_progressive_browser.py`
  WS/CDP classes. All observations below come from clicking the actual controls. Screenshots are in
  [palette_composer_test30_evaluation_0307/](../../analysis/graphics_optimizer/palette_composer_test30_evaluation_0307/).
- Build-consumer tracing: I ran the production terrain loader
  (`compile_pc080sn_genesis.py` → `load_progressive_cave`) offline against each saved disposable profile.
  I also read the sprite generators' profile inputs. No ROM build. No MAME.

## 3. Current capabilities on Test 3.0

| Task | Works? | Where | Notes |
|---|---|---|---|
| Load Test 3.0 | Yes | profile selector | Loads in about 0.3 s. The status line correctly says v2 production with automatic operations disabled. |
| Select round/subround | Partial | subround grid | The grid selects a legacy scope. Only R3-S1 has a progressive scene, so other subrounds open the legacy model. |
| Select a geographic segment | Partial | Progressive geography list | Lists 20 configuration IDs (`46-47`, `51_52`, `entry-46`…) in alphabetical order, not traversal order. It shows no backing-record range and no human name. 19 of the 20 carry a `reference_only` badge, which is alarming on a production profile. |
| Effective palette, sunset row, animation state | Yes | Progressive | Resolved L0–L3 with owner badges. The sunset-row and animation-state selectors are separate and correct (screenshot 13). |
| Browse terrain inventory | Yes, hard to use | Progressive | One flat list per geography: entry-46 alone has 1,075 binding rows. There is no grouping by bank, material or region and no search. Rows show an 8×8 Genesis thumbnail only. |
| Browse sprite inventory | Display only | Progressive | 386 facings render in Genesis colours under raw keys (`entry:enemy.field.family1:0:decoded`). The keys sort as text (0, 10, 11, 1…). Nothing is clickable (screenshot 07). |
| Arcade vs Genesis comparison | No (Progressive) / Unreliable (legacy) | — | Progressive has no arcade view of a binding, a sprite or the scene. The legacy Sprites tab shows arcade and Genesis side by side, but it is not Test 3.0's model (§4.3). Cody's offline `compare_arcade_genesis.py` is not linked from the editor. |
| Find unmapped / provisional / wrong items | Weak | Progressive warnings | The coverage text lists DEFERRED and PROVISIONAL items. Bindings have no filter by status, and every visible binding is `decided`. |
| Change a sprite's palette line | **No** | — | No sprite control exists on v2. The resolver would accept a shared sprite mapping edit, but the build would not consume it. |
| Edit sprite index mappings | **No** | — | Same as above. |
| Edit terrain index mappings | Yes | Progressive → binding → right panel | Per-pen selectors, a line selector, and a choice of "This geography only" or "Shared binding". Preview, Apply and Save work. |
| Edit shared or geography colours | Yes | Progressive → palette slot | Edit targets: shared @id, this geography, linked donor, and original event (sunset row / animation state). Lists consumers and subscribers (screenshot 13). |
| See what a shared edit affects | Partial | preview | A colour edit lists its write set and subscribers. A **mapping** edit to a shared binding reports "0 effective changes, subscribers: —" (screenshot 09), even though the binding is used in 8 geographies. |
| Save so the build consumes it | Terrain yes / sprites no | Save | See §4.1. |

## 4. Defects and misleading behaviour, in order of severity

### 4.1 Sprite edits cannot reach the production build (blocker)

- **Producer:** the Makefile passes `EDITOR_PALETTE_PROFILE=…/Test_3_0.json` to the PC090OJ steps.
  - `gen_reindexed_pc090oj.py:95` reads `profile["usage_palette_mappings"]`.
  - `gen_pc090oj_palsel_lut.py:60` reads the same field to build a line table keyed by `[scene][effective bank]`.
  - Neither reads `progressive.bindings` (family `sprite`) or `scenes.*.sprite_assignments`.
- **Data mismatch today:** the 18 progressive sprite uses (`player.rastan`, `enemy.field.family0/1`,
  `enemy.large_bat`, `effect.bat_death`, weapons…) do not line up with the legacy root.
  - Only 6 of them have a legacy entry at all.
  - `effect.bat_death` is on L0 in Test 3.0's progressive data but on L2 in the legacy root that the ROM consumes.
- **Editor:**
  - Progressive renders sprite facings with no handlers (`renderSprites`, `progressive.js:215–218`).
  - `renderBindings` lists only `S.res.assignments`, which holds terrain only.
  - A local mapping edit on a sprite binding would fail with "not assigned in geography", because
    `plan_edit` rewrites `geo["assignments"]` only.
  - The legacy Sprites-tab gestures all call `mapWithAuto` (`app.js:396`), which `v2AutoBlocked` stops.
    The alert says "manual edits remain available", but that tab has no manual path (screenshots 04–05).
- **Coverage:** progressive sprite coverage ends at midpoint 48 (`late-sprites` DEFERRED). No progressive
  bindings exist for the horned, skeleton or serpent field families or for pickups. The pit-flame
  destination is still provisional.

### 4.2 The editor saves terrain edits that the build then rejects (high)

The resolver's validation passes, but `compile_pc080sn_genesis.py` has stricter checks that only run at
build time:
- per-`(code,bank)` stability across the cave, masonry, exterior and fortress groups;
- waterfall rows must not change non-waterfall entries;
- persistent Line 0 / sprite words must stay the same;
- the sunset 16-pen permutation.

Reproduced in the browser:
- Binding `A/00BD/006/L2/…` is used in 8 cave geographies.
- **Shared** mapping edit (pen 9 → 12): saved, and the build loader accepted it. The new payload reached
  `cave_a[(189,6)]`, so terrain edits do propagate.
- **"This geography only"** edit on entry-46 (pen 10 → 5): the editor previewed, applied and saved it with
  no warning. The production loader then stopped with
  `SystemExit: unstable initial cave encoding for A/00BD/006/L2/4c4555426be1` (screenshot 10).
- Tighe would only find out when `make` fails, or might blame an unrelated build.

Smaller related issue: after an edit, the binding ID keeps its old payload hash suffix (`…/4c4555426be1`
while the payload is `81f0a39d…`). That is harmless but misleading.

### 4.3 Legacy panels show data that disagrees with Test 3.0's real R3-S1 state (high)

- **Right-hand GENESIS TARGET PALETTE:** with R3-S1 selected, it shows and edits the legacy root lines
  under a header that says "Editing scope: R3-S1 OUTDOOR".
  - Example: L3:5 there is `0x0002`; the R3-S1 entry palette the build uses has `0x00A0`.
  - Edits there change legacy defaults. Those feed R1/R2 legacy scenes, not R3-S1 (screenshots 02, 12).
- **Sprites tab:** for R3-S1 it shows the R1-era roster.
  - Six duplicate "Green Sword Knight" rows, R1-S2 hazards, and stale `0573 ✓` build badges.
  - The R3 Large Bat shows all 13 pens unmapped, although Test 3.0 has 7 Large Bat bindings (screenshot 04).
  - The panel's arcade colours rely on a note that says R3 colours come from round-independent `0x4EAF6`
    and are "UNCONFIRMED". The project has since proven per-round palette tables (Plane A `0x59C9A`,
    sprite pool `0x03BA88`). This arcade panel should not be trusted for R3 until it is reconciled.
- **Layer A tab:** for R3-S1 it shows "complete undefined×undefined backing tilemap"; the map does not
  render (screenshot 02).
  - It also still offers "Auto-map Current Scene → Line 0", "Derive Scene Palette", "Clear Line 0"
    (blocked on click).
  - It describes Line 2 as "Layer B arcade-controlled, never authored", but Test 3.0 authors R3-S1 L2.
- **Header:** says "Build 313". The profile scope opens at R1/P1, which is not where Test 3.0's production
  content lives.
- **Contexts and Palettes tabs:** show only the legacy context tree and legacy bank list, with nothing
  that says Test 3.0's R3-S1 content is edited elsewhere.

### 4.4 Progressive tab usability (medium)

- No arcade-vs-Genesis view: no per-binding arcade tile with arcade pen colours, and no scene render at a
  record. The mapping editor shows only the resulting Genesis swatch for each pen, never the arcade
  colour being mapped (screenshot 08).
- The binding preview image in the right panel is broken (screenshot 08).
- No grouping, search or status filter over 1,000+ bindings.
- Consumers are listed as raw IDs (`B/118B/009 pen 9`) with no thumbnails.
- Geography names are configuration IDs, not "records 51–52, waterfall".

### 4.5 Workflow evidence

The 0303 and 0304 production corrections (161 platform bindings) were made with a script
(`states/traces/build0304_graphics/apply_platform_bindings.py`), not with the editor. Today, real Test 3.0
authoring happens outside the Composer.

## 5. Do edits reach the production build?

- **Sprite edits: NO.** There is no v2 editing path, and the build does not consume Test 3.0's progressive
  sprite bindings. Legacy `usage_palette_mappings` in the Test 3.0 root are consumed globally
  (scene-independent), but the editor blocks every gesture that changes them on v2.
- **Terrain edits: YES, for R3-S1.** Index-map changes and colour changes in the geographies that
  `load_progressive_cave` resolves are consumed. Mapping edits that break the compiler's cross-geography
  invariants are saved anyway and fail later at build time.
- **Legacy-panel colour edits on Test 3.0:** these write `target_palette_lines` / `context_policies`,
  which only inherited R1/R2 scenes consume. When R3-S1 is the selected scope, that is misleading.

## 6. Recommended assignments (small and independent, in order)

Each assignment fits one session and needs no editor rewrite.

1. **P1: Native consumption of Test 3.0 sprite bindings (Cody, ROM producer).**
   - Teach the PC090OJ generators to read `progressive` sprite bindings and `sprite_assignments` for
     R3-S1, scoped by scene, with legacy `usage_palette_mappings` as the inherited fallback.
   - Without this, no sprite editor work changes the ROM. It is the producer gap from 0292/0293.
2. **P1: Sprite workspace in the Progressive tab (Andy, editor).**
   - Group sprite usages by human-named object (reuse `object_labels` and the joined model), sorted by
     facing and frame.
   - Make each usage selectable. Open its piece bindings in the existing binding editor: line selector,
     per-pen index map, shared vs. this-use target.
   - Extend `plan_edit` local mapping to `sprite_assignments`. The L0 pin for Rastan and his weapons and
     the exception allowlist already exist.
3. **P1: Build-consumer validation before Save (Andy).**
   - Factor the compiler's progressive invariants out of `compile_pc080sn_genesis.py` into a callable
     check that both the compiler and the server's `_save_v2` / edit preview run.
   - Refuse, with the exact reason, an edit the build would reject (for example "unstable initial cave
     encoding").
   - Small, and removes the silent-break class in §4.2.
4. **P2: Arcade beside Genesis in the Progressive editor.**
   - In the binding and sprite editors, show the arcade source tile or sprite with its arcade pen colours
     and, for each pen, arcade colour → Genesis index → Genesis colour.
   - Add a "Compare scene at record N" action that calls Cody's `compare_arcade_genesis.py` offline
     renderer for R3-S1.
5. **P2: Stop the legacy panels from posing as Test 3.0.**
   - When a v2 profile has a progressive scene for the selected subround, open Progressive by default.
   - Hide or lock the legacy right-hand palette, the Sprites mapping actions and the Layer A auto buttons
     for that scope, with one line pointing to Progressive.
   - Fix the Layer A `undefined` header and the stale R3 "0x4EAF6 UNCONFIRMED" note.
   - Replace the "manual edits remain available" alert with an accurate message.
6. **P2: Impact preview for shared mapping edits.**
   - List every geography, sunset row and state that uses the binding, with before/after thumbnails.
   - Re-key the binding ID when its payload changes, or drop the hash suffix from new IDs.
7. **P3: Navigation and inventory.**
   - Geography list in traversal order with record ranges and readable names; activation badge wording
     that suits production.
   - Bank/material grouping, search, and a status filter (provisional / deferred / pending) for bindings.
   - Thumbnails next to consumer lists. Fix the broken binding preview image. Remove the stale "Build 313"
     and `0573 ✓` badges.
8. **P3: Late R3-S1 sprite coverage data.**
   - Populate bindings after midpoint 48 (horned, skeleton, serpent, pickups, pit-flame destination) so
     the workspace from 2 has content.
   - This is data, and depends on 1 and 2.

**Order:** 3 → 1 and 2 (can run in parallel: Cody on the producer, Andy on the editor) → 5 → 4 → 6 → 7 → 8.
Assignment 3 is first because it is small and protects the terrain authoring that already works.

## 7. Single highest-priority next assignment

**Make Test 3.0 sprite authoring reach the ROM**, as one paired assignment:
- Cody: assignment 1 (the PC090OJ producer consumes progressive sprite bindings for R3-S1).
- Andy: assignment 2 (sprite usages become selectable and editable in Progressive).

Accept it only when a disposable-profile edit of one R3-S1 enemy's line and index map, saved from the
browser, changes that enemy's generated PC090OJ payload and line-LUT output, verified offline. A Genesis
NTSC MAME check comes later, with the numbered build.

If only one agent session is available before sprite correction starts, run **assignment 3** first. It is
the smallest change that stops the editor from saving profiles the build rejects.

## 8. Issues and findings

- **OPEN-006** (sprite / high-bank palette mapping) is affected: this evaluation confirms that the scoped
  sprite bindings are not consumed at 0605, and adds that the editor cannot author them. It stays open.
- **OPEN-017** is not affected.
- **Proposed new issue (not filed; the ledger is being edited concurrently):** "Palette Composer cannot
  author production Test 3.0 sprite bindings, and saves terrain edits the build rejects." It covers §4.1–4.3.
- No issue closed.
- KNOWN_FINDINGS impact **A**: tooling evaluation, with no new arcade or Genesis runtime finding.

## 9. Limitations

- Browser verification was real headless Chrome on the Windows host. The server ran under Windows Python
  on loopback, because WSL loopback forwarding was unavailable in this session.
- I traced the build consumer offline: the terrain loader and the sprite generators' inputs. I did not
  build a ROM or run MAME, as the task scope required.
- Every edit test used a disposable directory in the session scratchpad. Production Test 3.0, the
  registry, the Makefile, the build counter (605) and `dist/` were not changed.
- I did not touch Cody's concurrent work.

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0307
