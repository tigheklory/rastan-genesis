# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0178

# Build 0578 R2 apparent infinite-lives diagnosis

## Result

Canonical Build 0578 did **not** reproduce infinite lives. A comparable zero-input death route in
Round 1 and a natural Round-1-to-Round-2 route both executed the retained arcade decrement at
original arcade PC `$03A200` (runtime Genesis PC `$03A400`) three times. In both rounds the active
allotment at `A5+$0100` followed `3 -> 2 -> 1 -> 0`; the reserve/display state at `A5+$0102`
followed `2 -> 1 -> 0`; both non-final deaths returned control without restoring the active
allotment; and the third death reached the terminal game-over presentation.

There is therefore no proven production root cause and no justified production correction. No ROM
was built and Build 0579 was not consumed.

## Recovered state and reused work

- Starting branch/HEAD: `rastan-direct-proposal`,
  `064292732fc0864aa4d6cfcf392f8758d67c1a37`.
- Starting and ending counter: `578`.
- Protected canonical input: `dist/rastan-direct/rastan_direct_video_test_build_0578.bin`,
  3,296,952 bytes (`0x324EB8`), SHA-256
  `b1dd2c0d1e03cc14414074c9cdb6dcc991a3ef2b9b98602c3e974921675433b1`.
- Reused the interrupted PROMT-ID-0176 canonical-versus-invincible audit. It already proved that
  canonical Build 0578 installs `A5+$0040 = $0000`; only the declared `_invincible` derivative
  installs `$0040`. Canonical invincibility leakage remains rejected.
- Reused and completed the PROMT-ID-0176 natural progression extension in
  `round1_completion_runtime_gate.lua`. Its temporary assistance writes only R1-boss HP; it does
  not alter lives or the invincibility gate, and it stops before Stage Clear and Round 2.
- Reused the established final-life zero-input regression for the Round 1 control.
- Waterfall/graphics work performed in this task: **NONE**. The unrelated partial VRAM-dump edit
  recovered in `opt003_natural_transition.lua` was not retained.

## Original arcade authority

The existing Ghidra export and original disassembly establish the required semantics:

- `build/maincpu.disasm.txt` original `$03A200`: `subq.w #1,A5+0100`; `$03A204` branches to the
  non-final respawn path when the result is nonzero.
- `analysis/ghidra/rastan_arcade/exports/decompiler_export.c`,
  `frontend_state1_update_3a200`: the same active-allotment decrement and zero/nonzero split.
- Original `$03A186..$03A190`: derives `A5+$0102` from active `A5+$0100`, subtracting one when the
  active allotment is nonzero. Thus `A5+$0102` is the visible reserve count, not the active total.
- Original `$03B798/$03B79C`: the extra-life path increments both words. It was not reached or
  synthesized by either diagnostic route.
- Original `$03A878/$03A87C`: the round-completion path increments round state; it does not install
  a Round-2-specific life allotment.
- `build/rastan-direct/address_map.json` maps the copied `$03A200` instruction to runtime Genesis
  `$03A400`; its opcode remains the original `536D 0100`.

The durable semantic reference is
`docs/design/Cody_arcade_bottom_hud_lives_round_decompilation.md`: `A5+$0100` is the active
allotment and `A5+$0102` is the selected player's reserve/display count.

## Comparable captured sequences

### Round 1 ordinary deaths — canonical Build 0578

Evidence:
`states/traces/promt0178_build0578_canonical_r1_lives/events.tsv` and `summary.txt`.

| Boundary | Active `$0100` | Reserve `$0102` | Evidence |
|---|---:|---:|---|
| First death entry, frame 900 | 3 | 2 | `DEATH_ENTRY` |
| `$03A200` execution, debugger frame 956 | 3 before | 2 before | exact runtime breakpoint at `$03A400` |
| Immediately after decrement, frame 958 | 2 | 2 | `LIFE_VALUES_CHANGE` |
| First visible restart/control, frame 1164 | 2 | 1 | `FIRST_VISIBLE_RESTART`, player state 3 |
| Second death entry | 2 | 1 | finite value retained |
| Second decrement | 1 | 1 | writer hit 2 |
| Second visible restart/control | 1 | 0 | no restoration |
| Third decrement | 0 | 0 | writer hit 3 |

The run passed at frame 3535 in outer/phase/subphase `2/4/6`, with two visible non-final restarts,
the continue dwell, and visible game-over handoff. Decrement-writer hits: 3. Exceptions: 0.

### Natural Round 1 -> Round 2 ordinary deaths — canonical Build 0578

Evidence:
`states/traces/promt0178_build0578_canonical_r2_lives_final/r2_lives.tsv` and `summary.txt`.

Round 2 gameplay began at frame 2278 with temporary R1-boss HP assistance already off.

| Boundary | Active `$0100` | Reserve `$0102` | Evidence |
|---|---:|---:|---|
| First R2 death entry, frame 3217 | 3 | 2 | `R2_DEATH_ENTRY` |
| `$03A200` execution, debugger frame 3274 | 3 before | 2 before | exact runtime breakpoint at `$03A400` |
| Immediately after decrement, frame 3276 | 2 | 2 | `R2_LIFE_VALUES_CHANGE` |
| Respawn/control resumes, frame 3477 | 2 | 2 | `R2_CONTROL_RESUMED`, player state 3 |
| Stable returned-control frame 3478 | 2 | 1 | reserve refresh; active remains 2 |
| Second death entry/decrement | 2/1 -> 1/1 | | writer hit 2 |
| Second returned-control stable value | 1 | 0 | no restoration |
| Third death entry/decrement | 1/0 -> 0/0 | | writer hit 3 |

The run passed at frame 7731 after the third death reached terminal phase/subphase `4/5` or `4/6`.
It recorded three death entries, two non-final control resumptions, and three exact decrement-writer
hits. No crash or exception occurred.

## First semantic divergence and classification

There is **no unexpected R1/R2 semantic divergence** in the captured sequence. Both rounds reach
the same retained instruction, decrement the same active word, retain the new active value across
respawn, refresh the reserve word, and exhaust at zero.

The one observer-order difference is not a life-system divergence: the R2 frame notifier sees
player state 3 one frame before the reserve/display word changes from 2 to 1, whereas the stricter
R1 visible-restart gate records the following stable visible frame. In both cases active `$0100`
is already 2 and is never restored. This is consistent with the original separation between the
active allotment and event-driven reserve/HUD refresh; it is not infinite lives.

The requested failure classifications are rejected for this canonical run:

- A: rejected — `$03A200` was reached three times in R2.
- B: rejected — `$0100` decremented on every hit.
- C: rejected — `$0100` was not restored after either non-final R2 death.
- D: no persistent error observed — `$0102` refreshed to 1 and 0 at restart.
- E/F: rejected — neither Round-2 entry nor respawn restored the active allotment.
- G: rejected — terminal game-over was reached after active zero.
- H: no alternative defect mechanism was proven.

Accordingly, the actual reported symptom remains **not reproduced**. The traces prove finite
canonical behavior; they do not justify guessing whether a different gameplay session involved an
extra-life award, a different ROM, or another unrecorded condition.

## Changes and verification

Only reusable MAME observers/runners were extended:

- exact debugger breakpoint evidence for runtime `$03A400`;
- active and reserve values before/after decrement;
- R2 returned-control boundaries;
- terminal game-over requirement rather than stopping merely when `$0100` first became zero.

Production assembly, remap specs, graphics, native strips, Test 2.0, Palette Composer, and audio
were unchanged. Focused results:

- Round 1 ordinary-death control: PASS.
- Natural Round-1-to-Round-2 transition: PASS.
- Three repeated R2 deaths: PASS, finite `3 -> 2 -> 1 -> 0`.
- R2 non-final respawns: PASS, no active-life restoration.
- R2 game-over/exhaustion: PASS.
- Address/bus/illegal/crash-handler events: none observed.
- Production correction: NONE.
- Build/ROM produced: NONE.

## Smallest next action

Tighe should retest the protected canonical Build 0578 and record the HUD value plus the number of
ordinary deaths beginning at natural R2 entry. If the symptom repeats, preserve a save state or
short video immediately before the first R2 death and identify whether the HUD reserve changes;
that supplies the missing condition without broadening this diagnosis.

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0178
