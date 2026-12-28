# PROMT-ID-0352: Opaque black in sprite mapping (Palette Composer v0.19.3)

**Agent:** Andy · **Classification:** INFRASTRUCTURE · **Baseline:** v0.19.2, Test 3.0 rev. saved 2026-12-14 16:17 (SHA-256 `c10ef9f5…`), Build 0608
**Build produced:** NO · **ROM:** N/A · **Production profiles:** unchanged · **Commit/push:** none

## Defect

In Test 3.0, R3-S2, Floor spears · marker `$46` · `$0266` (R3-S2, provisional), component bank `$3C` (pen 1 =
`#000000` opaque black), closest-colour mapping refused with:

> Opaque black needs 1 black entries on Line 3; it has 0. Choose another line.

Tighe wants Line 1, where L1:12 (`0x0422`) is close enough to black. He does not want an extra exact-black CRAM
entry.

## Phase 0

- RULES, ARCHITECTURE, CLAUDE, AGENTS, KNOWN_FINDINGS (preamble and deferred appendix), OPEN/CLOSED_ISSUES and
  the native-replacement policy are unchanged since 0349.
- Recent log: 0349 (Andy); 0351 (Cody, Build 0608 consumes Test 3.0 rev 4 and its plate maps).
- No KF covers editor colour matching. KF-107/108/109 (R3-S1 actors) do not apply and are not contradicted.
- DEF-001–005 do not apply. No STOP.
- OPEN-006 and OPEN-024 are untouched. No issue opened, closed or deferred.

## Root cause (confirmed)

The exact-black rule was a hard precondition in the shared sprite closest-colour planners. It came from the
original tile/sprite proposal design (0313/0326/0333), which reserved `0x0000` entries for opaque-black pens and
kept other pens off them:

| Where | Rule | Affected |
|---|---|---|
| `app.js` `closestExistingPlan` | refused a line with fewer exact-black entries than black pens ("Opaque black needs N black entries…"); other pens barred from black entries | game-wide and stage-only "Map family → closest colours on Line N", v2 Auto-fill Object / Recommend Line |
| `sprite_family_authoring.propose_closest` | same reservation and refusal | progressive (R3-S1) unmapped-family starts and "Map family → closest colours" |
| `sprite_family_authoring` start-option check | rejected inherited starts that put black on a non-black entry | progressive starts |
| `sprite_family_authoring.family_black_errors` (called by `plan_family_edit` and `add_family`) | rejected any family edit that put an opaque-black pen on a non-black word | progressive **manual** family mapping |

**Reproduction (v0.19.2 served from the pre-change backup, `before_results.json`, 13/21):**
- "Opaque black needs 1 black entries on Line 1; it has 0" and the same for Line 3.
- R3-S1 large bat (`$3E` pen 7): the proposal returned "1 opaque-black pens need 1 black entries on this line (it
  has 0)", and the manual family map was refused with "opaque black source pen(s) [7] painted a non-black CRAM
  word".

**Line 3 vs Line 1.** Every explicit "Map family → closest colours on Line N" action uses its own line. Even when
another line was active, the old message named the requested line, so Line 1 and Line 3 each failed on their own.
The screenshot named Line 3 because that was the button pressed. No stale-active-line defect exists. The new
verifier starts every explicit action from a different active line and confirms the mapping lands on the
requested line.

## Correction

One rule change, applied wherever the rule lived:

- Opaque black is an ordinary opaque source colour. Every opaque pen competes for every coloured entry 1..15 by the
  existing ΔE00 greedy (global sort, distinct entries).
- Exact black wins naturally at ΔE 0 when the line has it.
- Entry 0 is never a target.
- Pen 0 (transparent) is never mapped.

| File | Change |
|---|---|
| `tools/graphics_editor/app.js` | `closestExistingPlan`: black reservation and refusal removed; black entries are ordinary candidates |
| `tools/graphics_editor/sprite_family_authoring.py` | `propose_closest`: same rule. Inherited-start check: the non-black-entry rejection is removed (merge and entry-0 rejections kept). `family_black_errors` and its two callers (`plan_family_edit`, `add_family`) are removed |
| `tools/graphics_editor/workspace.js` | progressive family notes: "stay black" → "use the closest opaque colour (exact black when the line has it)" |
| `tools/graphics_editor/index.html` | v0.19.3, cache-busters `?v=0352` |
| eight existing `verify_*.py` | accept v0.19.3 |
| new `tools/graphics_editor/verify_opaque_black_mapping_0352.py` | browser + offline verifier |

**Unchanged on purpose:**
- **Manual legacy mapping** never had a black rule. In both scopes it already allowed black → L1:12.
- **Layer A/B terrain** keeps its opaque-black rule: `profile_resolution.validate_black` / `check_black` and
  `scene_line_authoring.assign_existing`.
  - `check_black` only walks geography (terrain) assignments; sprite bindings live in `sprite_assignments`, so it
    never applied to sprites.
  - A sprite exemption added during development was reverted. `profile_resolution.py` is byte-identical to the
    backup.
- **Other existing rules:**
  - opaque → entry 0 refusal (`validate_index_map`, stage-local rules, `plan_family_edit`);
  - stage-only distinct-entry rule;
  - must-stay-distinct pairs;
  - Line 2 protection;
  - Rastan/weapon Line 0;
  - animated-entry confirm;
  - the 0348 save-parity precheck;
  - the v2 automatic-operation guards.
- **Many-to-one mappings:** no new restriction was introduced, and the spike-plate cap/body consolidations are
  untouched.
- **Out of scope:** `tools/graphics_optimizer/validate_progressive_palette_contract.py` checks a frozen R3-S1
  reference contract with its own opaque-black check. It is not in the Makefile path and is left unchanged. If it
  is ever re-run over a Test 3.0 that maps an R3-S1 sprite's opaque black to a non-black entry, it would flag that.

## Verification

`verify_opaque_black_mapping_0352.py` ran on a disposable Test 3.0 copy (own server, copied policy directory) in
real Chrome. Evidence is in `analysis/graphics_optimizer/opaque_black_mapping_0352/` (`results.json`,
`before_results.json`, screenshots). Result: **21/21** (before the fix: 13/21).

Floor spears `$3C` source pens: 1 `#000000`, 2 `#424242`, 3 `#C6C6C6`, 4 `#949494`, 5 `#737373`, 6 `#525252`,
12 `#633100`.

| Case (R3-S2) | Opaque black pen 1 → | Word / RGB | ΔE00 |
|---|---|---|---|
| R3-S2 only · closest on Line 1 (active line 3) | L1:12 | `0x0422` / `#242449` | 20.01 |
| R3-S2 only · closest on Line 3 (active line 1) | L3:10 | `0x0200` / `#000024` | 15.36 |
| R3-S2 only · closest on Line 0 (has black) | L0:1 | `0x0000` / `#000000` | 0 |
| Entire game · closest on Line 1 (active line 3) | L1:12 | `0x0422` | 20.01 |
| Entire game · manual pen 1 → L1:12 | L1:12 | `0x0422` | 20.01 |
| R3-S2 only · manual pen 1 → L1:12 | L1:12 | `0x0422` | 20.01 |

Full Line 1 map (both scopes): 1→L1:12, 2→L1:14 `0x0640`, 3→L1:9 `0x0CCC`, 4→L1:13 `0x0AA6`, 5→L1:3 `0x0486`,
6→L1:7, 12→L1:10. Every row with source and destination colours is in `results.json → facts.evidence`.

**Browser checks:**
- In each case the black pen takes its line's minimum-ΔE entry; exact black is preferred on Line 0.
- No pen 0 in the map and no opaque pen on entry 0. The preview matches the mapping.
- No palette word or context template changed.
- Bank `$3D` component unchanged.
- R1-S2 cap/body many-to-one maps and the cap override unchanged.
- Undo/Redo exact. Save → Reload persists the R3-S2 override and the game-wide map.
- No other key, context, palette line or progressive block changed.
- The saved profile passes v2 validation. No JavaScript errors.

**Offline checks:**
- `propose_closest`: black → `0x0222` on a line without black; black → `0x0000` where present.
- R3-S1 progressive large bat `$3E` pen 7 → L1:12 `0x0200` (proposal). The manual subround family map is accepted
  with the sprite line words unchanged; mapping an opaque pen to entry 0 is still refused.
- A Layer-A terrain binding with opaque black moved off black is still rejected.
- Production profiles, the palette registry, the workload manifest and the census are byte-identical.

**Unit tests:**
- `test_sprite_family_authoring` 13/13 and `test_analyze_palette_residency` 13/13.
- `test_progressive_profile` 37/40, with the same three pre-existing failures recorded at 0346.

**Limitations:** no Floor-spear binding exists in the progressive R3-S1 data, so the progressive path was verified
with the large bat. The fix changes the editor only. Build 0608 and the native producers are unchanged.

## Regressions

| Suite | Result |
|---|---|
| 0333 | 22/22 |
| 0313 | 26/26 |
| 0315 | 27/27 |
| 0317 | 24/24 |
| 0349 | 18/19 |
| 0348 | 11/15 |
| 0346 | 16/20 |
| 0345 | 24/28 |
| 0343 | 21/22 |
| 0342 | 13/17 |
| 0341 | 12/17 |
| 0338 | 3/5 |
| 0326 | 20/21 |

- **0333/0313/0315/0317** pass in full.
- **The nine failing suites** fail **identically on the pre-0352 editor** (their own verifier copies from the backup,
  same live data). Their fixtures assume families that Tighe has since mapped game-wide in Test 3.0 are still
  unmapped: falling water, floor spears, ceiling press, sliding hazard, pulsing column, spike plate, and reward
  kinds 04–07/10.
- **0346 and 0345** each have one extra "production profiles byte-identical" failure. Tighe saved Test 3.0 through
  the live editor at 16:31:26 during those runs (manifest revision 6 → 9, Test 3.0 content SHA unchanged
  `c10ef9f5…`). None of my processes write the production policy directory.
- **Next step:** these fixtures need re-basing against the current Test 3.0. That was not done here.

## Architecture compliance

This is offline editor infrastructure only.
- There is no arcade semantic cut, no PC080SN/PC090OJ chip-tail retirement and no transitional compatibility path,
  because no runtime code, producer, ROM, build counter or numbered artifact was touched.
- The §9 native implementation review is N/A.
- The editor only authors palette mappings that a native producer may later consume.

## Backup

`/home/tighe/rastan-backups/palette_composer_0352_pre_20261214_161915/`, taken before any edit: SUMS OK,
EXTRACT_MATCH, plus SHA-256 values for the 16 protected files (Test 3.0 `c10ef9f5…`).

## Live server

Restarted (it was my process) on port 8770, serving v0.19.3. A read-only API call confirmed the corrected
progressive proposal (large bat pen 7 → L1:12).
