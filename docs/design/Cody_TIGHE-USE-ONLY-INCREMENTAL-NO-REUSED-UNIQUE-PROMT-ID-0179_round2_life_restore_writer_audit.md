# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0179

# Build 0578 Round-2 life restoration writer audit and Build 0579 correction

Date: 2026-11-23

Starting branch/HEAD/counter: `rastan-direct-proposal`, `13b610b79cf781a05a8721082b218b3a71f51758`, 578

Scope: life and score-award state only. Waterfall investigation, graphics, native strips, Palette Composer, Test 2.0, and audio changes: **NONE**.

## Result

`BUILD 0578 ROUND-2 LIVES DEFECT: HUMAN-CONFIRMED / AUTOMATED ROUTE FAILED TO REPRODUCE`

The defect is proven. Build 0578 grants an earned extra life but fails to advance the per-player award index or install the next score threshold. Three retained instructions in the original `$059EE0` helper use absolute arcade work-RAM operands. They were never rebased from arcade `$0010C000` to Genesis WRAM `$00FF0000`, so Build 0578 reads/writes cartridge ROM at `$0010C10C/$0010C132`. Ordinary death decrements remain correct; score events can repeatedly satisfy the unchanged threshold and add both life words again.

Build 0579 makes only the three byte-neutral address-contract corrections. A Build 0578 control shows lives `3/2 -> 4/3` while index/threshold incorrectly remain `0/1000`. The identical Build 0579 regression shows `3/2 -> 4/3`, index `0 -> 1`, threshold `1000 -> 2000`, and that state survives natural R1-to-R2 transition.

PROMT-ID-0178 did not disprove the hardware result: its zero-input Round-2 route never increased score and never reached `$03B798/$03B79C`. It proved only that the separate death writer works.

## Evidence and method

Static authority was the canonical Ghidra export `analysis/ghidra/rastan_arcade/exports/decompiler_export.c`, reconstructed original code in `build/maincpu.disasm.txt`, and generated Genesis correlation in `build/rastan-direct/address_map.json`. Dynamic validation extended the existing `tools/mame/scripts/round1_completion_runtime_gate.lua`; no new tracing framework was created. All runtime claims below are **GENESIS NTSC MAME** unless explicitly identified as Tighe's real Genesis hardware observation.

The writer census includes direct operations, overlapping bulk copies, and the cold-start zero propagation. Counts are unique executable writer instruction PCs, not caller-context counts.

## Complete life-word writer census

### `A5+$0100` — seven original writer instructions

| Original PC | Genesis PC | Operation | Condition/caller | Classification and meaning |
|---|---:|---|---|---|
| `$03A200` | `$03A400` | `subq.w #1,A5+$0100` | frontend state 1 after a player death | Death decrement. Already proven by 0178 and preserved. |
| `$03A2D0` | `$03A4DC` | `move.w (A0)+,(A1)+` in bounded word-copy loop | `$03A294/$03A2B2` active-player swaps can place the 64-byte player block at `A5+$0100` | Other: two-player context save/restore, not a Round-2 initializer. |
| `$03A522` | `$03A73A` | `move.w A5+$0036,A5+$0100` | continue acceptance path, after credit/input checks | Continue restore to configured starting allotment. |
| `$03AB2C` | `$03AD58` | `move.w #0,(A0)` with `A0=A5+$0100` | attract state initialization | Attract/demo clear, not natural gameplay transition. |
| `$03AB42` | `$03AD6E` | `move.w #1,A5+$0100` | same attract/demo initialization | Attract/demo initial life, not natural gameplay transition. |
| `$03B798` | `$03B9C8` | `addq.w #1,A5+$0100` | score routine `$03B726` after threshold comparison and `$059EE0` | Legitimate extra-life award. |
| `$03AEFE` | `$03B12E` | `move.w (A0)+,(A1)+` zero-propagation loop | cold startup, after `$03AEF6` seeds zero | Initial game setup; covers all WRAM including `+$0100`. |

### `A5+$0102` — four original writer instructions

| Original PC | Genesis PC | Operation | Condition/caller | Classification and meaning |
|---|---:|---|---|---|
| `$03A190` | `$03A390` | `move.w D0,A5+$0102`, where `D0=A5+$0100` and normally decremented once if nonzero | reserve/HUD refresh | Derives displayed/reserve count from active allotment. |
| `$03A2D0` | `$03A4DC` | bounded word copy | active-player block swaps; `$03AB36` also copies the attract block beginning at `+$0100` through `+$0102` | Other/attract initialization depending caller; not a hidden Round-2 restore. |
| `$03B79C` | `$03B9CC` | `addq.w #1,A5+$0102` | paired with `$03B798` | Legitimate extra-life award. |
| `$03AEFE` | `$03B12E` | cold zero-propagation loop | cold startup only | Initial game setup. |

The translated Genesis copy contains all seven/four writer instructions at the mapped PCs. There is no separate respawn or natural round-transition writer. The only normal-play upward writer pair is `$03B798/$03B79C`; the continue writer is explicitly credit/input gated, while the bulk-copy writer only restores a saved player context.

## Extra-life dependency chain

The retained score routine is original `$03B726`. Its direct score-producing call sites are original `$044804` and `$0448D8`:

- `$044804` is reached from actor damage/lethal handling. It calls the score routine for qualifying actor records and can call it twice when `A5+$140C == 1`, exactly as the arcade code specifies.
- `$0448D8` calls the score routine when actor field `+$3E == 12`.
- `$03B726` does nothing unless `A5+$0034 != 0`, converts the event value in `D0` into BCD additions at `A5+$011C..+$011E`, and saturates the score at `999999` on carry.
- It compares score bytes `A5+$011D/+$011E` with the BCD threshold at `A5+$0132/+$0133`. Threshold `$9999` is the terminal sentinel.
- On a qualifying crossing it calls `$059EE0`, emits the retained award effect/sound, increments both lives at `$03B798/$03B79C`, and emits the retained sprite/effect work.

There is no independent boolean "already awarded" flag. The per-player next-award state is:

- `A5+$010C`: award-table index;
- `A5+$0132`: current two-byte BCD threshold.

At game initialization `$03A9E6` installs the DIP-derived first threshold from `A5+$0038` into the active player block's `+$0132`. `$059EE0` selects one of four tables at `$059F2E/$059F3A/$059F46/$059F52` from `(A5+$001D & $0C)`, increments `+$010C`, indexes the table, byte-swaps its selected word into BCD order, and stores it to `+$0132`. The tables end in `$9999`, so the arcade permits multiple awards only at successive configured thresholds, then stops.

## Arcade versus Build 0578 / Build 0579

| Original PC | Arcade semantic operation | Build 0578 runtime PC/operand | Build 0579 runtime PC/operand |
|---|---|---|---|
| `$059EF4` | increment next-award index at arcade WRAM `$0010C10C` (`A5+$010C`) | `$059F82`: `5279 0010C10C` — wrong, cartridge ROM | `$059F82`: `5279 00FF010C` — mapped WRAM |
| `$059EFA` | read the advanced index | `$059F88`: `3039 0010C10C` — wrong, cartridge ROM | `$059F88`: `3039 00FF010C` — mapped WRAM |
| `$059F16` | store next BCD threshold at arcade WRAM `$0010C132` (`A5+$0132`) | `$059FA4`: `33C1 0010C132` — wrong, cartridge ROM | `$059FA4`: `33C1 00FF0132` — mapped WRAM |

Thus Build 0578 retained the award itself but not the gate advancement. Build 0579 adds three `opcode_replace` entries to `specs/rastan_direct_remap.json`; every instruction remains six bytes and control flow, tables, score policy, life writers, and arcade ownership are unchanged. Canonical replacement-count guards were updated from 232 to 235.

## Natural R1-to-R2 state and focused dynamic comparisons

### Build 0578 controlled award comparison

Trace: `states/traces/promt0179_build0578_award_regression_control/`.

The existing natural completion harness retained the genuine first threshold/index, seeded score to BCD `000990`, and allowed the normal retained boss score event to cross the threshold. At frame 549 state was lives `3/2`, index `0`, threshold `1000`. By frame 1642 score was `500990` and lives correctly rose to `4/3`, but index/threshold incorrectly stayed `0/1000`. Stage Clear and Round 2 READY did not repair or reset them; R2 gameplay at frame 2062 still had `4/3`, `0/1000`.

### Build 0579 legitimate award regression

Trace: `states/traces/promt0179_build0579_award_regression/`.

The same retained score event produced one award: frame 549 `3/2`, index `0`, threshold `1000`; frame 1642 `4/3`, index `1`, threshold `2000`. Across End-Round states 9 through 13, Round 2 READY, and R2 gameplay frame 2062, all four values remained `4/3`, `1/2000`. Natural R1-to-R2 therefore preserves the arcade's per-player award progress; it does not clear or restore it.

The seed changes only score to put the next normal score event near the genuine threshold. It does not write lives, index, or threshold. Consequently the life increment and gate advancement are executions of the retained production path, not a synthetic life write.

### Build 0579 representative R2 input and repeated deaths

Trace: `states/traces/promt0179_build0579_r2_representative_lives/`.

The extended existing route exercised movement, attacks, jumping/up input, ordinary progression, deaths, and respawns. It did not obtain an R2 enemy kill in automation, so no claim is made that this small input driver is a complete gameplay player. The normal boss score event above supplies the score/award regression that the 0178 zero-input route lacked.

Every observed R2 transition was downward/derived:

| Frame | Word | Transition | Meaning |
|---:|---|---|---|
| 3276 | `+$0100` | `3 -> 2` | death decrement `$03A200/$03A400` |
| 3478 | `+$0102` | `2 -> 1` | reserve/HUD refresh `$03A190/$03A390` |
| 5010 | `+$0100` | `2 -> 1` | death decrement |
| 5212 | `+$0102` | `1 -> 0` | reserve/HUD refresh |
| 6744 | `+$0100` | `1 -> 0` | terminal death decrement |

There was no unexpected R2 upward/reset transition in this finite run; the first unexpected transition is therefore **not observed in the automated route**. The statically and comparatively proven writer responsible for Tighe's apparent infinite-life mechanism is nevertheless `$03B798/$03B79C`, enabled repeatedly by the broken `$059EE0` gate advancement. Human hardware gameplay reaches score events the bounded automated R2 input route did not.

## Build and verification

Build 0579 canonical artifact:

- path: `dist/rastan-direct/rastan_direct_video_test_build_0579.bin`
- size: 3,296,952 bytes (`0x324EB8`), below `0x400000`
- SHA-256: `65a9ba255454e8d6678c8bb4404c1458bd334d8039fcb09f2a4d0b80377cb8db`
- source baseline: starting HEAD above plus the three spec replacements and count-guard updates

The complete same-number seven-ROM family was generated; the canonical ROM is not the invincible derivative. The Makefile canonical gate and gameplay-entry gate pass. Header, dynamic ROM end, and Sega checksum pass the canonical gate. The mandatory 30-second **GENESIS NTSC MAME** trace is `states/traces/rastan_direct_video_test_build_0579_mame_30s_20261123_140038/`; it recorded no address, bus, illegal-instruction, or crash exception. The pre-existing phase-epoch diagnostic remains FAIL for its stale epoch expectation and is recorded in the consumed ledger; this is not a new Build 0579 life failure.

Focused results:

- normal R1 death decrement: preserved; 0178 already proved it, and no decrement instruction changed;
- legitimate extra life: PASS, one threshold crossing gives one life to both words and advances `0/1000 -> 1/2000`;
- natural R1-to-R2: PASS, award state preserved;
- R2 repeated deaths: PASS, `3 -> 2 -> 1 -> 0` active and `2 -> 1 -> 0` reserve;
- finite game over: PASS (`ROUND2_LIVES_COMPLETE` at frame 7731);
- unexpected R2 upward/reset changes in the focused finite run: NONE;
- long graphics/performance benchmarks: not run;
- real Genesis acceptance: pending Tighe.

## Exact hardware acceptance test

On a real USA/NTSC Genesis with Mega EverDrive X3, run canonical Build 0579 (not `_invincible`) from a fresh boot. Play naturally through R1, earn the first extra life by crossing its configured score threshold, enter R2, continue killing scoring enemies across later score events, and deliberately lose all remaining lives. Confirm: only configured successive threshold crossings award a life; ordinary score events do not repeatedly add lives; the life display falls after deaths; and finite GAME OVER remains reachable. This specifically reproduces the human route absent from the small automated R2 driver.

Status: Build 0579 is a candidate pending Tighe's real-hardware gameplay acceptance. Counter after task: 579. Push: none.

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0179
