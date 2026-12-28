# Scripted (AI-free) Ghidra decompilation of Rastan

Author: Andy. Date: 2026-12-28. The task prompt carried no PROMT-ID.

Platform: original arcade program, MAME set `rastan` (World Rev 1), static analysis only.
No emulator was run.

## Result

`make decompile-scripted` decompiles both Rastan CPUs to documentation-only C pseudocode
using only local Ghidra 12.0.4 (`analyzeHeadless`), Temurin JDK 21, Python 3 and MAME's
`unidasm`. It needs no AI, API key or network, and no AI was used in any generated output.

It does the following:

1. Verifies the ROM set by SHA-1.
2. Builds the 68000 and Z80 images in temporary storage only.
3. Seeds the MAME memory maps, vectors, labels and evidence-backed jump tables.
4. Repeats Ghidra analysis until the function count is stable.
5. Exports one `.c` file per function, plus coverage, unclassified-byte, indirect-flow,
   xref, failure and spot-check reports.
6. Writes a read-only comparison with the existing AI-assisted decompile.

| CPU | functions | decompiled | failures | instruction bytes | defined data | unclassified |
|---|---:|---:|---:|---:|---:|---:|
| 68000 (0x60000 bytes) | 697 | 697 | 0 | 73,284 (18.64%) | 1,253 (0.32%) | 318,679 (81.04%) |
| Z80 (0x10000 bytes, 4 banks) | 77 | 77 | 0 | 6,451 (9.84%) | 110 (0.17%) | 58,975 (89.99%) |

The ROMs are not "100% decompiled", and this pipeline does not pretend they are.
- Every function Ghidra discovers is decompiled: 774 of 774.
- Every ROM byte is accounted for as instruction, defined data or unclassified, and every
  unclassified range is listed with its evidence-based reason.
- Most unclassified bytes are graphics, map, text and table data, which this pipeline does
  not type.
- Unclassified bytes are not forced into code.

## Command

```bash
make decompile-scripted         # incremental: -process on the persistent project
make decompile-scripted-clean   # moves any existing scripted project aside (never deletes it), imports fresh
tools/decomp_scripted/discover.sh   # evidence iteration: run, decode new jump tables, append seeds, repeat
```

You can override these settings: `GHIDRA_INSTALL_DIR`, `JAVA_HOME`,
`RASTAN_SCRIPTED_WORKERS`, `RASTAN_SCRIPTED_OUT`, `RASTAN_SCRIPTED_PROJECT_DIR` and
`RASTAN_SCRIPTED_MAX_PASSES` (default 6).

## Separation from the existing decompile

Nothing in the existing AI-assisted work was read for seeding or modified:
- `analysis/ghidra/rastan_arcade/`
- `tools/ghidra/`
- `analysis/decompilation/`

The comparison step only reads those files.

| Role | Location | In Git |
|---|---|---|
| scripts | `tools/decomp_scripted/` | yes (authored) |
| seed data | `analysis/decomp_scripted/` | yes (authored) |
| Ghidra project | `.ghidra_scripted/project/rastan_decomp_scripted.gpr` | no (ignored) |
| outputs (C, reports) | `artifacts/decomp-scripted/` | no (ignored) |
| ROM images | `mktemp -d` scratch, deleted on exit | never |

## Relationship to Baby Pac-Man DX

The architecture was ported from Baby Pac-Man DX: its `decompile-vidiot.sh`,
`SeedVidiot.java`, `ExportVidiot.java` and design notes 0007/0008/0009. That repository
was only read. Nothing from it was run, and the code was rewritten into this repository
rather than called. These parts carry over:
- headless import/process;
- a pre-script seed and a post-script `ParallelDecompiler` export;
- repeating passes until two consecutive function counts match, and failing after the
  maximum;
- idempotent seeding;
- the timer/stats/passes files.

The MC6809 PULS-PC and JSR/JMP control-flow overrides (`CorrectVidiotControlFlow.java`)
were **not** ported. The 68000 run finishes with zero disassembly-conflict bookmarks and
needs no flow override. As in Baby Pac-Man note 0009, heuristic code finders are not used.

## Pipeline

1. **`prepare_inputs.py`.**
   - Checks the six maincpu ROMs and `b04-19.49` against the SHA-1 values in MAME
     `ROM_START( rastan )`.
   - Builds `maincpu_68000.bin` (LOAD16_BYTE interleave). Its SHA-256 matches the repo's
     existing verified image manifest.
   - Builds the Z80 images: 0x0000–0x7FFF, plus banks 2 and 3 as separate overlay files.
   - Writes `input_hashes.tsv`.
2. **`ghidra/SeedRastanScripted.java`** (pre-script, both CPUs, driven by TSV). It applies:
   - the analysis options;
   - memory blocks (ROM split, uninitialised RAM/IO, Z80 bank overlays) with permissions
     and volatile flags;
   - register context;
   - vectors (each value re-read and byte-checked);
   - labels;
   - evidence tables (each decoded entry must equal the recorded target).

   It never renames a user-defined symbol, never overwrites a non-empty comment and never
   deletes a function. Its one destructive action: it clears only a non-entry instruction
   that overlaps a byte-verified table slot, and reports each clear.
3. Ghidra auto-analysis runs with the heuristic analyzers disabled.
4. **`ghidra/ExportRastanScripted.java`** (post-script) writes the outputs below.
5. **`report.py`** writes the `unidasm` reference lines, the spot-check comparison and
   `summary.md`/`summary.json`.
6. **`compare_existing.py`** writes the read-only comparison.

Export outputs from step 4:
- `functions/*.c`;
- `functions.csv` (with body ranges), `xrefs.tsv`, `failures.tsv`;
- `indirect_flow.tsv`: every computed jump/call, its known targets and the 12 preceding
  instructions;
- `coverage.tsv`, `code_ranges.tsv`;
- `unclassified.tsv`: every range with its fill pattern, incoming references and reason;
- `bookmarks.tsv` (Ghidra Error/Warning), `spot_checks.tsv`, `stats.json`.

### Seed files (`analysis/decomp_scripted/`)

| File | Contents and source |
|---|---|
| `maincpu_memory_map.tsv` | MAME `rastan_state::main_map`. ROM 0x000000–0x05FFFF; work RAM 0x10C000; I/O volatile: palette, sprite control, inputs, watchdog, PC060HA, PC080SN, PC090OJ. |
| `audiocpu_memory_map.tsv` | MAME `sound_map` and `machine_start()` bank configuration (`configure_entries(0, 4, audiocpu, 0x4000)`, `sound_bankswitch_w`). Bank 1 sits in the default space; banks 2 and 3 are overlays. Bank 0 is the fixed ROM, so no byte is counted twice. |
| `maincpu_vectors.tsv` | All 64 longwords at 0x000000–0x0000FF, values read from the ROM and re-verified each run. Code entries: reset 0x3A000, autovectors 1–4 and 6 at 0x3A004, VBLANK level 5 at 0x3A008 (MAME `irq5_line_hold`). Data entries: SSP 0x10DE00; bus/address/illegal/…/line-F and TRAP 15, which point at 0x1100xx, outside MAME's map; TRAP 0–14, which point at 0x000000 (the SSP longword, not code); erased 0xFFFFFFFF entries. |
| `audiocpu_vectors.tsv` | Reset 0x0000, IM 1 INT 0x0038 (IM 1 executed at 0x010C; YM2151 drives INT) and NMI 0x0066 (PC060HA), each byte-checked. |
| `*_labels.tsv` | Hardware register names from MAME, plus vector-entry names only. Everything else keeps Ghidra's generic names, which keeps this decompile independent. |
| `maincpu_register_values.tsv` | A5 = 0x10C000 across the ROM. Evidence: the only A5 write in all verified code is `LEA $10C000.L,A5` at 0x3AF04, and no MOVEM reloads A5. Without it Ghidra turned every `(d16,A5)` operand into a fake ROM reference. With it, 5,499 references resolve into work RAM. |
| `analysis_options.tsv` | Disables Create Address Tables, Function Start Search, ASCII Strings, Embedded Media, Function ID, Non-Returning Functions – Discovered and Decompiler Switch Analysis. Each row records why. |
| `maincpu_tables.tsv` | 24 evidence tables, generated by `discover_tables.py` and recorded here with the reading instructions. |
| `audiocpu_tables.tsv` | 3 Z80 tables, authored by hand from the listing with guard evidence. |
| `*_spot_checks.tsv` | Spot-check addresses. |

### Why those analyzers are disabled (measured, not assumed)

- **Create Address Tables.** It created data inside real code: 13 "conflicting data"
  bookmarks, for example at 0x56340, which truncated functions mid-body. With it disabled
  there are 0 conflicts, instruction bytes rose from 68,408 to 73,284, and guessed
  "defined data" fell from 75,447 to 1,253 bytes.
- **Decompiler Switch Analysis.** On the Z80 it read the code after `JP (HL)` at 0x03F6 as
  the jump table: 68 targets into RAM/IO such as 0xA001, 0x8000 and 0xCBDD. That cascade
  produced about 4 KB of false code. On the 68000 it contributed nothing; the result is
  identical with it off.
- **Function Start Search.** A prologue-pattern code finder, which the prompt excludes.
- **The rest.** Speculative data typing, or not applicable to Rastan.

### Evidence-backed table discovery

`discover_tables.py` starts only from computed JMP/JSR instructions that Ghidra has already
disassembled from verified code. It matches exact 68000 dispatch idioms by their
instruction bytes:
- `LEA d(PC) / ADDA / MOVE.W (An) / LEA d(PC) / ADDA / JMP (An)`;
- `LEA d(PC) / MOVE.W (0,An,Dx) / JMP (0,An,Dx)`;
- `MOVEA.L #abs / MOVEA.L (0,An,Dx) / JSR (An)`;
- `MOVEA.L $4.W / JMP (An)` (reset-vector reload).

It proposes a row only when the table length is bounded:

| Bound rule | Tables |
|---|---:|
| inline: table ends at the first case target or the PEA-pushed return address | 22 |
| reset-vector longword | 1 |
| WEAK: next word is not a valid case offset (`0x03A17C`, 5 entries; code begins at 0x03A186) | 1 |

Slots with offset 0 (target = the table itself) are recorded as null cases with no
destination. The Z80 tables are each bounded by an explicit guard:
- `0x041B`: 15 slots. The sole caller at 0x02A5 admits only commands 0xF0–0xFE.
- `0x0AEC`: 32 slots. Index `((cmd&$70)>>1) + 2*((cmd&$0F)-$0C)`, ending exactly at the
  0x0B2C table.
- `0x16F4`: 8 slots, `AND $07`.

Discovery converged with **every computed jump/call resolved**: 68000 24 of 24, Z80 3 of 3.
`discover_tables.py` now reports `proposals=0 review=0 unmatched=0`.

The remaining evidence classes were checked and produced no code:
- ROM addresses that verified code loads as immediates (`MOVE.L #$5B5EC,($1332,A5)` etc.):
  all 7 targets are text or table data.
- `LEA` table bases: data.

## Validation results

The input hashes were:

| file | sha256 |
|---|---|
| b04-38.19 | `31068a3fcb4cea0109b5a86f1b88a100d7163cb37d0b7b3550a98d1c3a637b00` |
| b04-37.7 | `fd6a1ce96db63851890bbbf05049284d17c038d811155f8f75d5a0ab8117b241` |
| b04-40.20 | `c09d7b693f6a33a0d7767af646e39e3aae4138022a19aa455bed9244503c525a` |
| b04-39.8 | `4964d7dcf596fc1e3c367ece65fb54a82eb68cbb2d786cd23007763c0a1654b6` |
| b04-42.21 | `81ccd5d3bf871774d6e72e83d4e0d8c55013c2259e339b4d2c867e032bf19edc` |
| b04-43-1.9 | `74bb18531644bd4291f8a5d75f4673a7d44f62c6183bf88d21206e8c6fbd2915` |
| b04-19.49 | `db0e2d4954bcb0d558f6b6dd194badccdeb29c62282051ff47b687548701e478` |
| maincpu_68000.bin (generated) | `4f30b9e7aa946aa33d20e125a1726ff094f9615980107d0842efe1721cf32063` |
| audiocpu_z80_000000.bin (generated) | `a9a704f11c848fbf6d3fcf13e9455e38a79db66611396bf41217d0fb68309249` |
| audiocpu_z80_bank2.bin (generated) | `cb9dc0f654957c3d47e3ce9ad9676e9a2fe1817a59bbc821d79d375c6738ce63` |
| audiocpu_z80_bank3.bin (generated) | `0fbba07a833d4dcfc7024eaf313661a0ba8f80a05c6d29b8801c612e10e60dee` |

### Clean project, then incremental

These are wall-clock observations on this host with 24 workers, not performance promises.

| run | CPU | pass | mode | functions | failed | instruction B | analysis s | export s |
|---|---|---:|---|---:|---:|---:|---:|---:|
| clean | 68000 | 1 | cold-import | 696 | 0 | 73,284 | 4.70 | 5.22 |
| clean | 68000 | 2 | incremental-process | 697 | 0 | 73,284 | 4.51 | 5.68 |
| clean | 68000 | 3 | incremental-process | 697 (stable) | 0 | 73,284 | 4.47 | 5.80 |
| clean | Z80 | 1 | cold-import | 77 | 0 | 6,451 | 1.15 | 9.34 |
| clean | Z80 | 2 | incremental-process | 77 (stable) | 0 | 6,451 | 1.21 | 9.15 |
| incremental | 68000 | 1 | incremental-process | 697 (stable) | 0 | 73,284 | 4.58 | 5.26 |
| incremental | Z80 | 1 | incremental-process | 77 (stable) | 0 | 6,451 | 1.22 | 9.05 |

End to end, the clean run took 79.0 s and the incremental run 30.6 s. The incremental run
is stable in one pass because the seed digest is unchanged and the count matches the
previous run.

### Coverage and unclassified bytes

68000, 167 unclassified ranges:

| reason | ranges | bytes |
|---|---:|---:|
| referenced only as data by verified code; data type not yet defined | 99 | 201,427 |
| no references found from verified code, vectors or seeded tables | 59 | 76,542 |
| referenced only from data (pointer/table), not from verified code | 1 | 40,620 |
| erased EPROM fill 0xFF | 2 | 84 |
| zero fill | 6 | 6 |

Z80, 15 unclassified ranges:

| reason | ranges | bytes |
|---|---:|---:|
| no references found | 5 | 16,437 |
| banked window: no static reference resolves into bank 2 | 1 | 16,384 |
| erased EPROM fill 0xFF (all of bank 3) | 1 | 16,384 |
| referenced only as data by verified code | 4 | 9,711 |
| zero fill | 4 | 59 |

The Z80 bank-1 window (0x4000–0x7FFF) contains no instructions; no verified code flows
into it.

The full range lists are `artifacts/decomp-scripted/{maincpu,audiocpu}/unclassified.tsv`.
A range's reason reflects the strongest evidence anywhere in it. A large "referenced as
data" range is mostly untyped graphics, map, text and table data.

Ghidra's Z80 processor spec auto-creates `RST1`–`RST7` entry functions. Apart from the
seeded IM 1 entry at 0x38, no verified code executes an RST and their bytes are `00`. They
are kept (the pipeline never deletes functions), but they are processor defaults, not
evidence: about 50 bytes of NOP "instructions". The two Z80 "Bad Instruction" bookmarks at
0x0018 and 0x0030 are Ghidra refusing to run further through that `00` fill.

### Spot checks against MAME `unidasm` (independent disassembler)

| address | purpose | Ghidra | unidasm | bytes |
|---|---|---|---|---|
| 03A000 | reset vector target | `bra.w 0x0003ae86` | `bra $3ae86` | match |
| 03A004 | shared autovector | `bra.w 0x0003a080` | `bra $3a080` | match |
| 03A008 | VBLANK level 5 | `ori #0xf00,SR` | `ori #$f00, SR` | match |
| 03AE86 | existing `startup_common_body` | `move.w #0x0,(0x00c50000).l` | `move.w #$0, $c50000.l` | match |
| 03BB48 | existing `FUN_0003bb48` | `move.w D0w,D1w` | `move.w D0, D1` | match |
| 03B930 | existing `pc090oj_sprite_producer_3b930` | `clr.w D2w` | `clr.w D2` | match |
| 03ACAE | existing `title_fg_glyph_producer_3acae` | `clr.w (0x22,A5)` | `clr.w ($22,A5)` | match; it lies inside scripted function 0x03AC8A |
| 051090 | existing `player_main_update_51090` | not disassembled | `jsr $52732.l` | see below |
| Z80 0000 / 0038 / 0066 / 010B / 01F9 | reset, IM 1, NMI, init, IRQ service | NOP / JP 0x01f9 / PUSH AF / DI / PUSH AF | identical | all match |

## Comparison with the existing AI-assisted decompile (read-only)

The full report is `artifacts/decomp-scripted/comparison.md`.

| 68000 measure | existing | scripted |
|---|---:|---:|
| Ghidra functions | 334 | 697 |
| instruction bytes | 28,808 (7.33%) | 73,284 (18.64%) |
| bytes in both / only existing / only scripted | 27,466 / 1,342 / 45,818 | |
| function entries in both / only scripted | 293 / 404 | |
| hand-written C entries (`analysis/decompilation/c/function_coverage.csv`) | 265 | 195 at a scripted entry, 65 inside a scripted function, 1 unreached (0x041D26, a table in `rastan_actor_tables.c`) |

Of the 41 existing entries that are not scripted entries:
- 10 are scripted instructions without a function entry;
- 7 lie inside a larger scripted function;
- 24 are not reached.

The 24 unreached entries:
- **Existing errors in the old seed, not code.** 0x000000 is the vector table.
  `shared_glyph_renderer_3bd48` has 0 instructions and its bytes are ASCII (`4741` = "GA").
  `shared_pc080sn_text_writer_565a6` is also text. These look like Genesis runtime
  addresses (arcade + 0x200) entered as arcade PCs. The real arcade routines are at
  0x03BB48 and 0x0563A6, and both are scripted functions.
- **`player_main_update_51090` and the 0x052732–0x052AF6 cluster (21 entries).** They are
  entered only through `JSR $52732` at 0x51090. The preceding instruction at 0x5108C is
  `BRA $51096`, which jumps over 0x51090. A scan of every branch, absolute and PC-relative
  encoding in the ROM finds nothing that targets 0x51090. In this ROM the cluster is
  therefore not statically reachable, and it stays unclassified with that reason instead of
  being forced into code.

On the Z80, the existing work lists 22 addresses:
- 19 are scripted function entries;
- 1 (`adpcm_trigger` 0x1A00) lies inside scripted 0x19A8;
- 2 are data that the existing work itself names as tables (`channel_state_table` 0x0348,
  `sfx_jump_table` 0x041B). The scripted run defines 0x041B as the verified jump table.

The existing decompile was not changed because of this comparison.

## Limits

- The generated C is documentation-only Ghidra pseudocode. It is not recompilable source
  and not proof of the original programmers' intent, types or names.
- The coverage figures above are measured, and the remaining unclassified bytes are not
  zero.
- One 68000 table (0x03A17C) uses the weaker "next word is not a valid offset" bound. It is
  labelled `WEAK-BOUND` in its seed row.
- The Z80 bank selection (YM2151 CT port) is not modelled per call site. Bank 1 is in the
  default space and banks 2 and 3 are overlays.
- Dynamic facts (bank state, RAM-stored handler pointers set at run time) need runtime
  evidence, which static analysis cannot supply.

## Scaffolding inventory

None in production code. The pipeline is analysis-only. It touches no ROM build, Makefile
release recipe, numbered build or palette registry.
