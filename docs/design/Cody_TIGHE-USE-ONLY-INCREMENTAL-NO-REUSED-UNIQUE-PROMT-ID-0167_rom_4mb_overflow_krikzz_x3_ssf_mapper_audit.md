# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0167

# Build 0573 ROM >4 MiB / Mega EverDrive X3 / EX-SSF audit

Date: 2026-11-20  
Scope: read-only audit and design; no production source change, ROM, or build number  
Preferred architecture: **A — return below 4 MiB by losslessly narrowing the authored Plane-A descriptor index**

## Executive conclusion

The real Mega EverDrive X3 rejection is authoritative: the current Build 0573 image is not a valid ordinary linear Genesis cartridge image. Its exact file size is `0x43CEB8` (4,443,832 bytes), so its physical end is `0x43CEB7`; the X3 displays the file in its next 64 KiB size class, `0x440000` / 4352 KiB. The first `0x3CEB8` bytes beyond the normal `$000000-$3FFFFF` cartridge window contain live audio and executable crash-handler content, not disposable end padding.

The earlier project claim that X3 does not support SSF2/EX-SSF is contradicted by the locally preserved official Krikzz document. That document is hosted under Krikzz's `x3x5x7` support tree, defines the EX-SSF registers, and states that the mapper is activated by a `SEGA SSF` header. This establishes X3-family EX-SSF support. It does **not** make the current ROM valid: the ROM still declares `SEGA MEGA DRIVE `, performs no mapper initialization, uses direct physical addresses, and places live Z80 audio and exception code above 4 MiB.

Banking is unnecessary for the present image. The growth that crossed 4 MiB is traced to Build 0561's expansion of `authored_descriptor_visuals.bin` from three to six contexts. The current blob uses 854,016 bytes of 32-bit offsets to select only 1,077 unique 64-byte records. The generator already assigns record IDs bounded to 16 bits. Storing those IDs as 16-bit values reduces the index by 427,008 bytes without removing or changing a single visual record. Because `.audio` is aligned to 32 KiB, the expected net linked reduction is `0x68000` (425,984 bytes), producing an estimated final end near `0x3D4EB7` and approximately `0x2B148` bytes of safety margin below 4 MiB. This preserves all six contexts, all graphics, all palettes, all nine songs, the crash handler, gameplay, and direct-address execution.

The production header independently needs repair: a 15-byte copyright field shifts every later field left by one byte. At standard offsets, the ROM range is therefore nonsensical, the SRAM block is spaces rather than zero, and the region block is all zero. Even the source's intended ROM end is only `0x0003FFFF`, not 4 MiB or the actual final end. Header repair is required in the eventual implementation, but a header-only change cannot solve the addressability failure.

## 1. Starting state

| Item | Value |
|---|---|
| Branch | `rastan-direct-proposal` |
| HEAD | `ab046225f6be5abd0d90d286b4e276c885ee77e5` |
| Build counter | `573` |
| Current rolling ROM | `apps/rastan-direct/dist/rastan_direct_video_test.bin` |
| Matching numbered ROM | `dist/rastan-direct/rastan_direct_video_test_build_0573.bin` |
| Rolling/numbered comparison | byte-identical |
| Exact size | 4,443,832 bytes = `0x43CEB8` |
| Exact physical last byte | `0x43CEB7` |
| SHA-256 | `1b396536f2a3543e42e6cab9b73e2f9bd67e40486ec3b070aa323223bc985b2f` |
| EverDrive displayed size | 4352 KiB = `0x440000` (64 KiB-rounded class; `0x3148` beyond the actual file) |
| Build manifest coverage | `0x43CEB8`, matching the file |

Pre-existing unrelated/concurrent work was preserved:

```text
 M AGENTS_LOG.md
 M docs/design/rastan_actor_bestiary.html
 M tools/graphics_editor/app.js
 M tools/graphics_editor/index.html
 M tools/graphics_editor/server.py
 M tools/graphics_optimizer/build_bestiary.py
?? analysis/graphics_optimizer/build_gameplay_workload_manifest.py
?? analysis/graphics_optimizer/palette_composer_post0156_defects.json
?? analysis/graphics_optimizer/paltool_repair_status.json
?? analysis/graphics_optimizer/pc090oj_gameplay_workload_manifest.json
?? analysis/graphics_optimizer/reward_kind_arcade_item_name_map.json
?? docs/design/Andy_TIGHE-...-0156_....md
?? docs/design/Andy_TIGHE-...-0158_....md
?? docs/design/Cody_TIGHE-...-0157_....md
?? docs/design/Cody_TIGHE-...-0160_....md
?? tools/analysis/audit_palette_composer_post0156.py
?? tools/graphics_editor/appearance_authority.py
?? tools/graphics_editor/joined_model.py
?? tools/graphics_editor/paltool_ledger.py
?? tools/graphics_editor/test_appearance_authority.py
?? tools/graphics_editor/test_joined_model.py
```

Only this report and the append-only task log entry belong to PROMT-ID-0167.

## 2. Krikzz documents found and used

### 2.1 Locally preserved primary authority

| Project path | Title/date/source | Relevant section | Established fact |
|---|---|---|---|
| `docs/everdrive_ex_ssf_mapper.md` | **Mega EverDrive EX-SSF Mapper Documentation**, Krikzz, 2014-09-22; local preservation of `https://krikzz.com/pub/support/mega-everdrive/x3x5x7/dev/extended_ssf-v2.txt` | Extensions, Registers, Important Usage Notes | EX-SSF supports 16 or 32 MiB depending on installed memory; 512 KiB bank fields; control at `$A130F0`, bank registers `$A130F2-$A130FE`; header trigger `SEGA SSF`; OS reserves banks 30-31; bank 31 upper 256 KiB is battery SRAM. The official URL is specifically under `x3x5x7`. |

This was the only locally preserved Krikzz document found after repository-wide searches for the requested terms. No local official X3 manual, error-code table, `10M` definition, or firmware compatibility matrix was found.

### 2.2 External official supplement, used only where local material is silent

| URL | Title/date | Relevant section | Established fact / limitation |
|---|---|---|---|
| `https://krikzz.com/pub/support/mega-everdrive/x3x5x7/Mega%20Everdrive-v2%20user%20manual%20%20EN.pdf` | **MEGA EVERDRIVE v2 User Manual**, 2014-01-05 | Features; Error Codes | Documents 16 MiB PSRAM, 10 MiB maximum ROM, and error `30: ROM is to large` for the v2 product. It does not identify itself specifically as X3, does not define `Error 45`, and therefore is not used to assign an exact X3 Error-45 meaning. |
| `https://krikzz.com/pub/support/mega-everdrive/x3x5x7/dev/extended_ssf-v2.txt` | Original official text mirrored by the local Markdown, 2014-09-22 | Lines 3-59 | Confirms the local transcription and the `SEGA SSF` activation rule. |

### 2.3 Questions the primary documents do not answer

- Exact model-specific X3 installed PSRAM size and maximum ROM size: **not stated in the local EX-SSF document**. The external v2 manual says 10 MiB for its v2 hardware, but does not name X3.
- `ROM Type: 10M`: **not defined**.
- `ERROR:45 / Unsupported game`: **not defined**. The older official manual instead lists error 30 for an oversized ROM.
- X3 versus X5 versus X7 mapper differences: **not stated**.
- Mapper firmware minimum: **not stated**. The note about math registers being removed in the last OS concerns math registers, not mapper removal.
- EEPROM restrictions in EX-SSF mode: **not stated**.

These gaps remain gaps; this report does not replace them with forum lore or guesses.

## 3. Historical X3/SSF claim reconciliation

The claim appears in `AGENTS_LOG.md` in the Build-112 architecture notes:

> `SSF2/EX-SSF mapper rejected: Everdrive X3 does not support SSF2 mapper.`

No primary-source citation accompanies it. Classification: **`CONTRADICTED_BY_KRIKZZ_DOCS`**.

It is superseded by this report. Krikzz's own EX-SSF document is stored in the project, its official source path is `mega-everdrive/x3x5x7/dev/`, and it explicitly specifies mapper activation and registers. This proves compatibility at the X3/X5/X7 family-document level. It does not prove that every X3 OS version behaves identically, because the document supplies no version matrix.

## 4. Exact current ROM header (`$100-$1FF`)

The final generated ROM, not a C template, contains:

```text
100: 53 45 47 41 20 4D 45 47 41 20 44 52 49 56 45 20  SEGA MEGA DRIVE 
110: 28 43 29 43 44 58 20 32 30 32 36 2E 41 50 52 52  (C)CDX 2026.APRR
180: 30 30 30 30 30 30 30 20 20 00 00 4A 20 20 D8 4C
190: 20 20 20 20 20 20 20 20 20 20 20 00 00 00 00 00
1A0: 03 FF FF 00 FF 00 00 00 FF FF FF 20 20 20 20 20
1B0: 20 20 20 20 20 20 20 20 20 20 20 20 20 20 20 20
1C0: 20 20 20 20 20 20 20 20 20 20 20 20 20 20 20 20
1D0: 20 20 20 20 20 20 20 20 20 20 20 20 20 20 20 4A
1E0: 55 45 20 20 20 20 20 20 20 20 20 20 20 20 20 00
1F0: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00
```

### 4.1 System field

`$100-$10F` is exactly `SEGA MEGA DRIVE `, not `SEGA SSF        `. The current ROM does not request Krikzz EX-SSF activation.

### 4.2 Structural defect

`apps/rastan-direct/src/boot/boot.s:138` emits `(C)CDX 2026.APR`, only 15 bytes. The next title's first `R` occupies `$11F`, and every later standard field is one byte early. The standard layout is confirmed by vendored `tools/sgdk/inc/sys.h:56-76`.

### 4.3 Standard-offset interpretation

| Header field | Standard offset | Actual final bytes/value |
|---|---:|---|
| System | `$100-$10F` | `SEGA MEGA DRIVE ` |
| Checksum | `$18E-$18F` | `D84C` |
| I/O | `$190-$19F` | eleven spaces, then five zero bytes; malformed |
| ROM start | `$1A0-$1A3` | `0x03FFFF00`; malformed |
| ROM end | `$1A4-$1A7` | `0xFF000000`; malformed |
| RAM start | `$1A8-$1AB` | `0xFFFFFF20`; malformed |
| RAM end | `$1AC-$1AF` | `0x20202020`; malformed |
| SRAM descriptor | `$1B0-$1BB` | twelve spaces, not zeroed and no `RA` signature |
| Region | `$1F0-$1FF` | sixteen zero bytes |

The source intended ROM start `0x00000000` and ROM end `0x0003FFFF`; even after fixing the one-byte shift, that end would declare only 256 KiB and would still be wrong. The final physical end is `0x43CEB7`, while the EverDrive-displayed padded class ends at `0x43FFFF`.

The stored Sega checksum `0xD84C` equals the recomputed 16-bit word sum from `$200` to the actual file end, so the checksum itself is internally valid. Tighe's X3 `Header CRC: 2FC1` is a separate EverDrive UI calculation; it is not the Sega checksum word and its algorithm is not documented in the located material. Although the X3 UI reports US NTSC, the standard region field in this ROM is actually zero; the loader's inference/override method is not documented here.

## 5. `ROM Type: 10M` and Error 45

### `10M`

**Result: undocumented.** Neither local Krikzz EX-SSF documentation nor the external official v2 manual defines this UI token. The shipped system field is ordinary `SEGA MEGA DRIVE ` and contains no mapper declaration. Because the header after `$11E` is malformed and the file exceeds 4 MiB, either may participate in the loader's internal classification, but there is no primary evidence assigning causality. `10M` must not be expanded as “10 MiB,” “mapper type 0x10,” or any other meaning without Krikzz evidence.

### Error 45

**Result: undocumented exact meaning.** Tighe's hardware proves that this X3/OS combination classifies the current file as unsupported and refuses to launch it. The located external official v2 manual documents `30` as “ROM is to large,” not 45. Therefore this report does not relabel Error 45 as a size error. The current ROM independently violates both the ordinary 4 MiB address model and standard header structure; either is sufficient reason not to claim it is hardware-valid.

## 6. What crossed 4 MiB

ELF sections before final postpatching:

| Section | Start | Size | End |
|---|---:|---:|---:|
| `.text.boot` | `0x000000` | `0x372` | `0x000371` |
| `.text.wrapper` | `0x070000` | `0x323A88` | `0x393A87` |
| alignment before audio | `0x393A88` | `0x4578` (17,784 bytes) | `0x397FFF` |
| `.audio` | `0x398000` | `0xA3595` | `0x43B594` |
| alignment before crash | `0x43B595` | `0xA6B` (2,667 bytes) | `0x43BFFF` |
| `.crash` | `0x43C000` | `0xEB8` | `0x43CEB7` |

The meaningful `$3C0000-$3FFFFF` lead-up is all audio:

| Range | Resource |
|---|---|
| `$3C0000-$3D7576` | tail of `Re-In-Carnation` loop |
| `$3D7577-$3D92FA` | `The Devil Boss Carnival` intro |
| `$3D92FB-$3E277C` | `The Devil Boss Carnival` loop |
| `$3E277D-$3E5882` | `Scene Clear` one-shot |
| `$3E5883` | one-byte empty loop marker |
| `$3E5884-$3F2FD5` | `Final Destroy` intro |
| `$3F2FD6-$3FFFFF` | first 53,290 bytes of `Final Destroy` loop |

Everything physically above `$3FFFFF`:

| Physical range | Size | Symbol/resource | Owner/source | Runtime/address behavior | Bank safety now |
|---|---:|---|---|---|---|
| `$400000-$4091EE` | 37,359 (`0x91EF`) | tail of `genesistan_audio_track_08_final_destroy_scene_3_round_6_boss_loop` | generated `apps/rastan-direct/out/audio_native/track_08_..._loop.bin`; included by `out/audio_assets_generated.inc`; generators under `tools/audio/` | Data, not 68k executable. Link-resolved direct long start/loop pointers occur in catalog/dispatch tables. `z80_init_and_start` copies them as 24-bit addresses; the Z80 streams cartridge bytes and advances its own 68k-bank window. No VDP DMA and no translated arcade absolute reference. | **Not safe currently.** It crosses the physical 4 MiB/512 KiB bank boundary and current Z80 code does not program the EX-SSF mapper. A banked design would need two adjacent mapper pages kept stable for the whole playback. |
| `$4091EF-$43B593` | 205,733 (`0x323A5`) | `genesistan_audio_track_09_the_man_of_saga_ending_start` | generated `track_09_..._intro.bin`; same audio pipeline | Data. Direct long pointer in native song catalog/dispatch, copied to Z80 RAM as a 24-bit source address. No VDP DMA; no translated arcade absolute reference. | **Not safe currently.** It fits within physical 512 KiB bank 8, but must be explicitly mapped and its pointer translated to a visible CPU/Z80 window. |
| `$43B594` | 1 | ending empty loop marker | generated audio | Not selected as a loop (`catalog` supplies zero loop pointer); harmless data | Same bank requirement as track 09. |
| `$43B595-$43BFFF` | 2,667 (`0xA6B`) | linker alignment | `link.ld` aligns `.crash` to 4 KiB | Padding, no consumer | Removable only by changing crash placement/alignment; insufficient and not the preferred fix. |
| `$43C000-$43CEB7` | 3,768 (`0xEB8`) | exception stubs, crash renderer, strings, font | `apps/rastan-direct/src/crash_handler.s`, linked through `vdp_comm.o` | **Executable.** Vector table contains direct absolute long pointers to these stubs. No VDP DMA and no translated arcade reference. | **Must not remain banked.** An exception can occur with any mapper state; handlers must be permanently visible. |

The missing `$43CEB8-$43FFFF` 12,616 bytes are not in the file. They only explain the X3's rounded 4352 KiB display.

## 7. What caused the growth

The current report and prior Build-0561 report agree:

- Before Round-2 authored Plane-A integration, coverage was approximately `0x3CCEB8`.
- Build 0561 changed `GENESIS_COVERAGE_DELTA` from `0x53000` to `0xC3000`, exactly `+0x70000`.
- Its report explicitly attributes this to native Round-2 authored Plane-A data and `authored_descriptor_visuals.bin` growing from three to six contexts.
- Current coverage remains `0x43CEB8`.

The current authored visual blob is:

| Component | Calculation | Bytes |
|---|---:|---:|
| Six context indexes | `35,584 entries × 6 × 4-byte offset` | 854,016 (`0xD0800`) |
| Deduplicated record payload | `1,077 unique × 64 bytes` | 68,928 (`0x10D40`) |
| Total |  | 922,944 (`0xE1540`) |

All six index blocks have distinct hashes, so none is a byte-for-byte duplicate context. However, 24,970 of 35,584 descriptor positions select the same record in all six contexts, and pairwise equality ranges from 28,991 to 33,788 positions. The payload is already deduplicated globally. The waste is the 32-bit absolute-offset index representation, not six duplicate graphics payloads.

The generator at `tools/translation/compile_pc080sn_genesis.py:1163-1177` already:

1. assigns each unique record a 1-based ID;
2. rejects IDs above `0xFFFF`;
3. then expands every ID into a 32-bit absolute blob offset.

With only 1,077 IDs, a 16-bit ID is lossless and has more than 60× headroom.

## 8. Accidental-bloat audit

| Candidate | Finding | Quantified opportunity | Disposition |
|---|---|---:|---|
| Authored visual index width | 32-bit offsets for 1,077 1-based records already constrained to 16 bits | **427,008 bytes gross**; expected `0x68000` net after linker alignment | **Preferred lossless cleanup** |
| Duplicate authored contexts | No whole context is identical; context-specific choices are legitimate | 0 safely removable as whole contexts | Keep all six |
| PC080SN graphics | One 512 KiB `native_pattern_region.bin`, not a second linked raw copy | 0 | Keep |
| PC090OJ graphics | 524,288-byte base plus 123 proven bank-divergent 128-byte variants = 540,032 bytes | 0 proven accidental; 15,744-byte extension is intentional | Keep |
| Audio files | Nine distinct authored tracks; four one-byte empty loop files share a hash | only 3 bytes if pooled | Not meaningful; keep generator simplicity |
| External duplicate audio files | `aggressive_world_*.bin` duplicates generated track-03 files on disk, but is not linked a second time | 0 ROM bytes | No ROM issue |
| Debug-only assets | No large debug asset was found in the linked image. Diagnostic flags assemble false. | negligible | No action |
| Crash handler | 3,768 bytes, live via vectors | 0 removable | Keep and keep fixed |
| Invincible title map | Normal image links both 4 KiB title maps for same-family variants | at most 4,096 bytes with build restructuring | Too small and variant-risky; not needed |
| Audio alignment | 17,784 bytes before `.audio`; required current 32 KiB/Z80-readable placement policy | at most 17,784, but unsafe to remove without audio proof | Keep |
| Crash alignment | 2,667 bytes | at most 2,667 | Too small; keep |
| Stale package/test copies | Generated reports/test artifacts exist under `build/`, but are not linked | 0 ROM bytes | No ROM issue |
| Palette packages | Small, scene-distinct, consumed; no large duplicate palette section | negligible | Keep |

There are no long zero/`FF` runs above 4 MiB except the 2,667-byte intentional crash alignment. Removing legitimate songs, Round-2 graphics, or the crash handler would be an architectural compromise and is rejected.

## 9. Under-4-MiB feasibility (Alternative A)

Replace each four-byte authored visual absolute offset with a two-byte 1-based record ID:

```text
new index = 35,584 × 6 × 2 = 427,008 bytes (0x68400)
payload   = 68,928 bytes (unchanged)
new blob  = 495,936 bytes (0x79140)
gross saving = 427,008 bytes (0x68400)
```

The `.audio` section's 32 KiB alignment absorbs 1,024 bytes of that saving, so the expected linked movement is `0x68000`:

```text
current end:   0x43CEB7
expected end:  0x3D4EB7
expected size: 0x3D4EB8 (4,017,848 bytes)
4 MiB margin:  0x2B148 (176,456 bytes)
```

This is cleanup, not content removal. Runtime lookup becomes: load unsigned ID, reject zero, subtract one, multiply by 64, and add the compile-time payload base. The existing descriptor/context choice remains unchanged. Verification can exhaustively compare every old resolved 64-byte record against the new resolved record for all `35,584 × 6` entries before accepting the format.

Risk is low and bounded to the authored descriptor lookup representation. It does not change Test 2.0, any source code/palette/index mapping inside a record, scene ownership, record selection, audio bytes, or translated arcade logic.

## 10. Vendored SGDK mapper implementation

The vendored version is **SGDK 2.11** (`tools/sgdk/inc/genesis.h`). It has real SSF2-style support:

- `tools/sgdk/inc/config.h`: `ENABLE_BANK_SWITCH` defaults to `0`; when enabled, internal far BIN resources are intended for `.far_rodata` access.
- `tools/sgdk/project/template/src/boot/rom_head.c`: changes the system field to `SEGA SSF        ` and declares ROM end `0x003FFFFF` when banking is enabled.
- `tools/sgdk/inc/mapper.h`: documents seven 512 KiB switchable CPU windows, byte registers `$A130F3-$A130FF`, `FAR`, `FAR_SAFE`, `SYS_getBank`, `SYS_setBank`, and far-data APIs.
- `tools/sgdk/src/mapper.c`: tracks windows 1-7, resets them to identity, and uses CPU windows `$300000-$37FFFF` and `$380000-$3FFFFF` for one- or two-bank far accesses. `SYS_getFarDataSafe` maps adjacent banks when a resource crosses 512 KiB.
- `tools/sgdk/src/sys.c`: calls `SYS_resetBanks()` during reset only when `ENABLE_BANK_SWITCH != 0`.
- `tools/sgdk/md.ld` and rescomp: ordinary and far BIN sections are the upstream SGDK placement mechanism.

But `apps/rastan-direct` is **not built as a normal SGDK application**. Its Makefile invokes the assembler/linker directly with `-nostdlib`, uses its own `link.ld`, custom boot header, custom assets, and does not link `mapper.o` or `sys.o`. Changing vendored `ENABLE_BANK_SWITCH` would not alter this ROM. Rastan would need an explicit mapper-aware linker/resource design and native assembly ownership.

## 11. Terminology separation

1. **Sega SSF2 cartridge mapper hardware:** the original 512 KiB-page cartridge mapping concept; conventional implementations keep the first 512 KiB fixed and switch seven later windows.
2. **`SEGA SSF` header identifier:** a 16-byte system-field prefix used to identify a mapper image. It is only a declaration/trigger.
3. **Krikzz EX-SSF:** EverDrive's extended mapper described in the local official document. It adds control at `$A130F0`, exposes `$A130F2-$A130FE`, can switch the first bank, and adds unrelated extended facilities. It is activated by `SEGA SSF`.
4. **SGDK abstraction:** `SYS_setBank`/`FAR`/`FAR_SAFE`, implementing conventional seven-window behavior through odd byte registers. It does not use Krikzz's first-bank extension and does not know the Krikzz OS bank-30/31 reservation.
5. **EverDrive compatibility:** the X3-family FPGA/OS behavior that recognizes `SEGA SSF` and realizes EX-SSF. It cannot be inferred from a header alone on an ordinary physical cartridge.

These mechanisms are related but not interchangeable.

## 12. X3 capability and restrictions established by Krikzz

- X3-family EX-SSF support: **yes**, based on the official `x3x5x7/dev/extended_ssf-v2.txt` path and content.
- Trigger: header contains `SEGA SSF` instead of the ordinary system identifier.
- Page size: 512 KiB.
- Capacity: 16 or 32 MiB depending on installed memory chip; exact X3 installed capacity is not stated locally.
- Registers: control `$A130F0`, bank selectors `$A130F2-$A130FE` as 16-bit register addresses; conventional low-byte access corresponds to odd bus addresses.
- OS reservation: do not touch banks 30-31; reset may fail until cold start.
- Save RAM: upper 256 KiB of bank 31 maps to battery SRAM. Current Rastan header has no valid `RA` descriptor and uses no save RAM.
- EEPROM: not documented.
- Firmware minimum/model differences: not documented.
- A ROM larger than the 4 MiB CPU cartridge window requires a mapper or some other hardware paging mechanism; `SEGA SSF` alone does not map accesses.

## 13. Rastan-specific mapper hazards

### Permanently visible execution and tables

The current translated/native architecture assumes physical ROM offset equals 68000 address:

- vectors and boot are at low ROM;
- translated arcade maincpu occupies the low copied program area;
- native helper code begins at `$70000` and extends beyond the mapper's conventional fixed first 512 KiB window;
- absolute JSR/JMP/LEA operands and generated address maps assume stable linear addresses;
- exception vectors directly target the high `.crash` section;
- link-resolved native tables directly name graphics and audio symbols.

The conventional mapper's reset identity mapping would initially expose the first 4 MiB, but any window switch can evict code or direct-address data in that window. Executable code must never be placed in a switched-out page, and exception code must be visible under every mapper state.

### Conflict with SGDK's default far windows

SGDK's far API uses `$300000-$3FFFFF`. Rastan currently places:

- native metatile records/indexes through roughly `$30A1FF`;
- the live 512 KiB PC080SN pattern corpus at `$30A200-$38A1FF`;
- scene preload tables through `$393723`;
- Z80 driver and song dispatch through `$3939xx`;
- audio from `$398000` onward.

PC080SN patterns are direct VDP DMA sources. Blindly adopting SGDK's default windows would evict currently direct-addressed graphics and scene data whenever a far bank is selected. Therefore mapper adoption would require relocation plus an explicit single owner, not a config toggle.

### Candidate bankable resources if future growth makes banking necessary

- Scene-specific/precomputed graphics and map packages, if all accesses are routed through one bank-aware owner.
- PC080SN/PC090OJ pattern corpora only if their VDP DMA source handling becomes mapper-aware and transfers are bounded by 512 KiB pages.
- Large audio streams, only with Z80/68000 mapper coordination for the whole song and boundary crossing.
- Scene-specific palettes, though they are too small to justify the complexity.

Translated executable, vectors, exception handlers, native helpers, absolute-reference tables, Z80 bootstrap/dispatch, and frequently direct-addressed tables are poor banking candidates.

## 14. VDP DMA implications

The current VDP DMA primitive handles the VDP's 128 KiB source-counter boundary, not cartridge mapper pages. `genesistan_pc080sn_tile_rom` and `rastan_pc090oj` are passed as ordinary 68k pointers. Under a mapper:

1. the required 512 KiB page must be selected before programming the DMA;
2. it must remain selected until the DMA has completed;
3. interrupts must not remap the same window;
4. no DMA may cross a mapper page unless two adjacent CPU windows are mapped contiguously;
5. physical far addresses must be converted to currently visible CPU addresses before programming VDP source registers.

Vendored SGDK's `FAR_SAFE` can arrange one/two CPU windows for CPU pointers, but the Rastan DMA code does not call it, and SGDK does not own Rastan's interrupt/DMA lifecycle. No source evidence supports treating current DMA as mapper-safe.

## 15. Audio implications

The Z80 audio engine streams cartridge data directly. The 68000 copies link-time 24-bit physical pointers from `genesistan_audio_song_dispatch` into Z80 RAM. The Z80 then sets the Genesis Z80-to-68k 32 KiB bank register and reads the stream, including automatic 32 KiB crossings. It does **not** write EX-SSF registers.

Consequences:

- `Final Destroy` currently crosses physical bank 7 to bank 8 at 4 MiB.
- `The Man Of Saga` lies in bank 8.
- A mapper architecture would need to map bank 7+8 contiguously into visible windows for Final Destroy and keep those mappings stable while the Z80 plays.
- An interrupt-side graphics far access could otherwise switch out active audio.
- The current “Channel 6/DAC” audio work is not involved in the proposed under-4-MiB index cleanup and should remain untouched.

Returning under 4 MiB moves all audio back into the ordinary linear cartridge window and avoids all of these new synchronization requirements.

## 16. Alternative B — SSF-style banking feasibility

It is technically feasible and supported by Krikzz at the family-document level, but it is not the smallest correct fix.

A hardware-correct design would require:

1. a structurally correct `SEGA SSF        ` header;
2. an explicit Rastan assembly mapper layer, not merely SGDK's global config;
3. all executable/interrupt/exception code and mapper-control code in permanently mapped pages;
4. a linker layout separating fixed and far resources by 512 KiB physical pages;
5. one mapper owner with interrupt exclusion or a strict non-overlapping window allocation;
6. pointer translation for every far CPU access;
7. mapper-aware VDP DMA with page-crossing checks;
8. mapper-aware Z80 audio, including stable adjacent pages for crossing streams;
9. avoidance of Krikzz banks 30-31;
10. BlastEm, Genesis MAME, and real-X3 validation of the exact mapper behavior.

For a reproduction cartridge, the PCB would need an SSF2-compatible 512 KiB page mapper and sufficient ROM; a large mask ROM alone is not enough. Emulator support must explicitly model that mapper. This is disproportionate for a ROM that can be reduced losslessly by over 400 KiB.

## 17. Alternative C

No better documented X3 mechanism was found. Krikzz EX-SSF is the documented mechanism for paging beyond the normal window. Its writable ROM, USB, SD, and math extensions are irrelevant and are not alternative cartridge-memory architectures.

## 18. Header-only diagnostic decision

No diagnostic ROM was produced. The official document already establishes that `SEGA SSF` changes mapper activation, while the current image lacks runtime mapping and contains live direct-address data/executable above 4 MiB. A header-only file could at most test loader classification; it could not safely test gameplay, audio, or exceptions. Producing it would also create another runnable artifact subject to the permanent build-number policy. The evidence did not justify consuming a number for that limited result.

## 19. Preferred architecture and bounded implementation plan

### Decision: **A — return under 4 MiB**

This is preferred because it:

- preserves every current asset and feature;
- removes a proven representation inefficiency rather than legitimate content;
- restores the ordinary Genesis linear-ROM model used throughout the translated code;
- avoids new mapper ownership, Z80, DMA, interrupt, and exception hazards;
- has approximately 176 KiB projected safety margin;
- remains compatible with an ordinary physical Genesis cartridge, Mega EverDrive X3, BlastEm, and Genesis MAME without special mapper emulation.

### Future implementation, separately authorized

1. In `compile_pc080sn_genesis.py`, emit one big-endian `u16` record ID per context/descriptor rather than a `u32` absolute offset; retain 0 as invalid and assert `unique_records <= 0xFFFF`.
2. Emit `FG_AUTHORED_DESC_INDEX_BYTES = entry_count * 2` and payload offset `entry_count * contexts * 2`.
3. Update `MAP_GET_AUTHORED_VISUAL_A0` to translate descriptor address to a word-index position, load/zero-extend ID, and calculate `payload + (id-1)*64`.
4. Extend existing verification to exhaustively compare old and new resolved records for all 213,504 context/descriptor combinations; keep all existing scene-fill and authored-map gates.
5. Repair the custom Genesis header as a real 256-byte structure: 16-byte copyright, correct standard offsets, no SRAM signature, `JUE` at `$1F0`, and a final-build ROM end derived from actual output size. Recompute the Sega checksum afterward.
6. Update the canonical coverage expectation from the generated final layout rather than retaining the Build-0561 `+0x70000` assumption.
7. Build the next unique family only after those source/tool changes, and validate exact size `< 0x400000`, complete Round-1/Round-2 authored visuals, all audio tracks, crash vectors, canonical gates, Genesis NTSC MAME, BlastEm, and Tighe's real X3.
8. Do not change Palette Composer, Test 2.0, visual records, palettes, scene logic, music data, or gameplay.

No production implementation or ROM was made in PROMT-ID-0167. The counter remains 573.

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0167
