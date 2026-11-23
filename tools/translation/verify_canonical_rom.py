#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Set

FAIL_2_1 = "GATE_FAIL_2_1_INCBIN_SHA_MISMATCH"
FAIL_2_2 = "GATE_FAIL_2_2_HELPER_SHA_MISMATCH"
FAIL_2_3 = "GATE_FAIL_2_3_POSTPATCHER_INVARIANT"
FAIL_2_4 = "GATE_FAIL_2_4_ROM_NAMING"
FAIL_2_5 = "GATE_FAIL_2_5_SYMBOL_RESOLUTION"
FAIL_LEGACY_BOOKMARK_SCHEMA = "GATE_FAIL_LEGACY_BOOKMARK_SCHEMA"
FAIL_2_5_BOOKMARK_SCHEMA = "GATE_FAIL_2_5_BOOKMARK_SCHEMA_VALIDATION"
FAIL_2_6 = "GATE_FAIL_2_6_DEPENDENCY_AUDIT"
FAIL_2_7 = "GATE_FAIL_2_7_BOOKMARK_ACTIVATOR_BYTES"
FAIL_2_8 = "GATE_FAIL_2_8_REVERT_NOT_BYTE_IDENTICAL"

FAIL_STATE_ORPHANED_SPEC = "GATE_FAIL_STATE_ORPHANED_SPEC"
FAIL_STATE_ORPHANED_FILE = "GATE_FAIL_STATE_ORPHANED_FILE"
FAIL_STATE_MISMATCH = "GATE_FAIL_STATE_MISMATCH"
FAIL_STATE_REVERT_CONTEXT_MISMATCH = "GATE_FAIL_STATE_REVERT_CONTEXT_MISMATCH"
FAIL_STATE_REVERT_DURING_ACTIVE = "GATE_FAIL_STATE_REVERT_DURING_ACTIVE_CYCLE"
FAIL_STATE_REVERT_NO_CYCLE = "GATE_FAIL_STATE_REVERT_NO_CYCLE"
FAIL_STATE_CORRUPTED = "GATE_FAIL_STATE_CORRUPTED"

# Build 0156: +1 opcode_replace (0x03D04C C08C66 raw FG digit write -> staging).
# Build 0158: +1 opcode_replace (0x05102E raw WRAM literal 0x10C016 -> 0xFF0016 rebase).
# Build 0165: +5 opcode_replace targeted player-source WRAM immediate rebases
# (0x054492/0x05457A/0x0545BA/0x0546A8/0x05475A), byte-neutral.
# Build 0168: +9 opcode_replace collision-buffer immediate rebases to mapped WRAM 0x00FF1E00.
# Build 0206: +1 opcode_replace collision-buffer upper-bound rebase to mapped WRAM 0x00FF3E00.
# Build 0194: +1 opcode_replace (0x03F0A4 TC0140SYT status-read redirect -> andi.l #-2,d0; Exodus READY lock).
# Build 0196: +10 opcode_replace (player-control input-latch raw literal 0x10C016 -> 0xFF0016
# at 0x05277A/0x0527D4/0x0527E4/0x0527F4/0x052804/0x0528CA/0x0528DA/0x0528EA/0x0528FA/0x052BC8).
# Build 0198: +29 opcode_replace (player action-state input-copy raw literal 0x10D37A -> 0xFF137A;
# completes the input chain: latch 0x10C016 (0158/0196) + per-frame copy 0x10D37A (this build)).
# Build 0216: +1 byte-neutral opcode_replace (0x03A27A VBlank tail keeps IPM >= 6 until RTE).
# Build 0247: +2 byte-neutral opcode_replace no-publication vertical Plane A routes
# (0x055704/0x055790); copied-program coverage unchanged.
# Build 0254: +2 byte-neutral opcode_replace entries redirect the one Ghidra-proven
# FUN_0005a502 PC090OJ writer family (0x05A51E/0x05A554) from raw D00298/D002B0
# hardware destinations to pc090oj_object_ram + the same record offsets.
# Build 0255: +1 byte-neutral opcode_replace rebases the attract-demo stage selector
# source at 0x052B66 from raw arcade WRAM 0x10C118 to mapped WRAM 0xFF0118.
CANONICAL_OPCODE_REPLACE_COUNT = 232  # PROMT-ID-0108 adds four bounded Stage Clear round-selector WRAM rebases.
# KF-028 fix (2026-06-17): +4 bytes from bsr rastan_direct_update_inputs.
# OPEN-016 Part 2 (2026-06-19): +0x54 bytes from glyph hook,
# plus +0x14 bytes for the Build 0091 helper-crash register setup.
# Build 0096 title BG block-copy staging helper: +0xD4 bytes.
# Build 0097 display-origin scroll bias in vdp_commit_scroll: +0x14 bytes.
# Build 0106 PC080SN scroll-RAM C-lite dispatch/stubs: +0x40 bytes.
# Build 0110 high-score FG producer staging route hook: +0x68 bytes.
# Build 0113 shared PC080SN text-writer dispatcher: +0xBC bytes.
# Build 0141 PC090OJ precomputed tile-DMA worklist commit (worklist append helper
# + count-bounded commit replace the fixed 80-slot scan; .Lvcs_clear_dirty removed): +8 bytes.
# Build 0154 producer-source gameplay scene-selection preamble in
# genesistan_hook_itempage_strip_blit: +0x180 bytes (0x181D68 -> 0x181EE8). Paired with the
# same constant in tools/translation/postpatch_startup_rom.py.
# Build 0155 Stage 1 FG plane replay in genesistan_hook_tilemap_fg: +0x15C bytes
# (0x181EE8 -> 0x182044). Paired constant in both gate scripts.
# Build 0156 C08C66 raw FG digit-write route hook: +0x20 bytes (0x182044 -> 0x182064).
# Build 0157 PC090OJ mirror_dirty->candidate resweep in vdp_prepare_sprites: +0xC (0x182064 -> 0x182070).
# Build 0164 pc090oj_workram_block_sprites 41f5e-path split (parameterized dest-record
# base for 0x041F5E -> records 120..137/92..95): +0x1C (0x1820B8 -> 0x1820D4).
# Build 0165 targeted player-source immediate opcode_replace sites are byte-neutral; coverage unchanged.
# Build 0166 vertical scroll conversion adds two NEG.W instructions in the VBlank scroll commit: +0x4.
# Build 0168 collision producer side-effect adds +0x3C; Build 0169 BG collision side-channel net adds +0x94.
# Build 0175 palette route LUT + FG bank-3 carrier re-assert (route table,
# palette_route_lookup, vdp_reassert_fg_bank3_line, hook cache population):
# +0x150 (0x1824A4 -> 0x1825F4).
# Build 0176 mirror-shadow memoization plus Build 0177 per-record dirty
# Build 0178 removes the Build 0163 gameplay-only forced sprite tile-DMA requeue.
# Mechanical coverage delta: 0x182694 -> 0x18268C.
# Build 0180 gates PC090OJ SAT dirty on actual staged-SAT word changes.
# Mechanical coverage delta: 0x18268C -> 0x1826D0.
# Build 0181 configurable PC090OJ mirror sizing: record-based mirror writers
# (emit_slot, family_apply_record) gain out-of-range record bounds checks so
# PC090OJ_MIRROR_RECORDS<256 cannot overflow the mirror: +0x28 (0x1826D0 -> 0x1826F8).
# Build 0192 gameplay-gated suppression of spurious low-record player duplicate
# (hook_target_41dae/45dfa scene-1 skip of default block copy): +0x14 (0x1826F8 -> 0x18270C).
# Build 0193 family_apply_record unchanged-tuple fast path + deferred single sync
# (replaces double inline+VBlank sync; Fable cycle pass): +0x10 (0x18270C -> 0x18271C).
# Build 0205 lizard-man block A5+0x2C8 composite staging helper:
# +0xC0 (0x182890 -> 0x182950).
# Build 0230/0231 gameplay-HUD mode 2 narrows the HUD representation path and
# extends the bank-0x36 carrier-cache guards; opcode_replace site count unchanged.
# Build 0232 score/1UP white HUD sprite variant adds the score-glyph asset slice
# plus SAT palette-line force metadata; opcode_replace site count unchanged.
# Build 0242 byte-neutral selector-0 route removes no copied-program bytes but
# changes segment coalescing around the 0x055968 same-length replacement.
# Build 0243 selector-0 native Plane A collision store uses an explicit collision
# map base and widens the local cell-loop branch; opcode_replace site count unchanged.
# Build 0244 isolates native Plane A ownership from the transitional tall-FG
# projector with a bounded ownership flag; opcode_replace site count unchanged.
# Build 0245 adds the native selector-1/2 Plane A helper and keeps the
# selector-1/2 opcode_replace byte-neutral; opcode_replace site count unchanged.
# Build 0246 replaces duplicated native Plane A attr-LUT paths with one shared
# route-table conversion helper; opcode_replace site count unchanged.
# Build 0247 adds the native no-publication vertical Plane A row helper and
# two byte-neutral route sites: +0x208 Genesis-only helper bytes
# (0x183E4C -> 0x184054).
# Build 0248 adds the native gameplay Plane B direct row/cell publishers and
# gates off the transitional tall-BG projector for gameplay; opcode_replace
# site count remains unchanged (+0x38C, 0x184054 -> 0x1843E0). Build 0250
# expands the native gameplay PC090OJ sprite emitter while keeping the
# opcode_replace site count stable.
# Build 0253 removes only the statically unreachable legacy tall BG/FG projector
# bodies. Mechanical coverage delta: -0xFC (0x184C9C -> 0x184BA0).
# Build 0274 native PLAYER_BODY tuple-zero blank handling: +0x10 helper bytes.
# Build 0275 restores the original FRONT/BODY register contracts at their
# producer boundaries. The +0x14 reflow bytes cover existing copied source
# semantics, so canonical source/helper coverage remains unchanged.
# Build 0278 preserves the original BODY mode-7 clear-tail result D2=0. This
# grows emitted Genesis code by two bytes without changing covered semantics.
# Build 0282 corrects three native collision source bases and retires the
# eight-byte BACK_ENEMY representation compensation. Shift-table reflow changes
# canonical Genesis coverage by -0x260 (0x1848E0 -> 0x184680); the semantic
# opcode-replacement sites are unchanged. The direct-native 0x05A098 gameplay
# status producer adds 0x1D0 wrapper bytes without adding a replacement site.
# Build 0406 native sprite completion candidate adds the generated universal
# specialized-frame payload/index and the shared visual/contact dispatch code.
# Opcode-replacement site count remains unchanged.
# Build 0443 native title assets add three 4-KiB final Genesis plane maps.
# Build 0453 native item assets add the 8-KiB logical map plus 4 KiB of final
# pattern/icon packages to the Genesis-owned helper image.
# AUDIO-015 aligned native-audio ROM section plus relocated high crash tail.
# Build 0494 expands the native music library from 7 to all 9 authored songs
# (recovered Scene Clear + Final Boss): +0x27000 (0x30FEB8 -> 0x335EB8);
# RG-021 Round-2 native PC080SN package corpus: +0x8000.
# The committed revision-15 native-audio profile adds the Ending PSG2/PSG3
# routes.  Its larger track payload crosses one additional 0x8000 audio
# alignment unit plus the following 0x1000 crash-region alignment, so the
# canonical whole-ROM coverage grows by 0xC000 without changing maincpu
# replacement coverage.
# PROMT-ID-0101: includes the third offline-authored descriptor-index context
# for R1-S3; kept identical to postpatch_startup_rom.py.
CANONICAL_TOTAL_GENESIS_BYTES_COVERED = 0x379EB8

# Build 0277: arcade_pc 0x051DF8 is a BRA.S to the semantic entry at
# arcade_pc 0x051E00.  The target is also the start of a shrinking shift
# replacement, so its own delta must not be included when relocating the
# branch target.  A zero displacement changes 68000 decoding to BRA.W and
# consumes the following opcode as its extension word.
PLAYER_AUX_ENTRY_BRANCH_ARCADE_PC = 0x051DF8
PLAYER_AUX_ENTRY_TARGET_ARCADE_PC = 0x051E00
PLAYER_AUX_ENTRY_BRANCH_BYTES = bytes.fromhex("6006")

SYMBOL_LINE_RE = re.compile(r"^([0-9A-Fa-f]+)\s+\S+\s+(\S+)$")
LABEL_RE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*:\s*(?:;.*)?$")
INCBIN_RE = re.compile(r"\.incbin\s+\"([^\"]+)\"")
SPEC_SYMBOL_RE = re.compile(r"\{symbol:([A-Za-z_][A-Za-z0-9_]*)(?:[+-](?:0x[0-9A-Fa-f]+|\d+))?\}")
EXPECTED_ROM_RE = re.compile(r"^rastan_direct_video_test_build_(\d{4})\.bin$")
ASSIGN_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\s*(?::=|\?=|=)\s*(.*)$")
SYMBOL_TOKEN_PATTERN = re.compile(r"\{symbol:([A-Za-z_][A-Za-z0-9_]*)([+-](?:0x[0-9A-Fa-f]+|\d+))?\}")


@dataclass(frozen=True)
class IncbinEntry:
    asm_path: Path
    symbol: str
    bin_path: Path
    line_no: int


@dataclass(frozen=True)
class BookmarkV2Entry:
    cycle_id: str
    runtime_genesis_pc: int
    span_length: int
    helper_symbol: str
    activator_pattern: str
    nop_padding_word: int
    pre_insert_canonical_bytes: str
    pre_insert_canonical_rom_sha256: str


@dataclass(frozen=True)
class StateFile:
    cycle_id: str
    pre_insert_canonical_rom_sha256: str
    pre_insert_build_counter: int
    timestamp: str


def fail(fid: str, *lines: str) -> None:
    print(fid)
    for line in lines:
        print(line)
    sys.exit(1)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_hexish(value: object) -> int:
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        return int(value, 0)
    raise TypeError(f"Unsupported int/hex value: {value!r}")


def compact_hex(value: str) -> str:
    compact = "".join(value.split())
    if len(compact) % 2 != 0 or re.fullmatch(r"[0-9A-Fa-f]*", compact) is None:
        raise ValueError(f"Invalid hex string: {value!r}")
    return compact


def parse_symbol_table(path: Path) -> Dict[str, int]:
    symbols: Dict[str, int] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        m = SYMBOL_LINE_RE.match(raw.strip())
        if not m:
            continue
        addr_hex, name = m.groups()
        symbols[name] = int(addr_hex, 16)
    return symbols


def resolve_symbol(symbols: Dict[str, int], name: str) -> int | None:
    if name in symbols:
        return symbols[name]
    alt = f"_{name}"
    if alt in symbols:
        return symbols[alt]
    return None


def resolve_replacement_hex(raw_hex: str, symbols: Dict[str, int]) -> str:
    def _replace(match: re.Match[str]) -> str:
        sym = match.group(1)
        off = match.group(2)
        addr = resolve_symbol(symbols, sym)
        if addr is None:
            fail(FAIL_2_5, f"Unresolved symbol in replacement_bytes template: {sym}")
        if off:
            addr += int(off, 0)
        return f"{addr & 0xFFFFFFFF:08X}"

    expanded = SYMBOL_TOKEN_PATTERN.sub(_replace, raw_hex)
    return compact_hex(expanded)


def scan_incbins(src_dir: Path) -> List[IncbinEntry]:
    asm_workdir = src_dir.parent.resolve()
    out: List[IncbinEntry] = []
    for asm in sorted(src_dir.rglob("*.s")):
        last_label: str | None = None
        for line_no, raw in enumerate(asm.read_text(encoding="utf-8").splitlines(), start=1):
            lm = LABEL_RE.match(raw)
            if lm:
                last_label = lm.group(1)
            im = INCBIN_RE.search(raw)
            if im:
                if not last_label:
                    fail(
                        FAIL_2_1,
                        f"No preceding symbol label for .incbin at {asm}:{line_no}",
                        "Expected a symbol anchor immediately before .incbin.",
                    )
                rel = im.group(1)
                bin_path = (asm_workdir / rel).resolve()
                out.append(IncbinEntry(asm.resolve(), last_label, bin_path, line_no))
    return out


def check_incbin_bytes(rom: bytes, symbols: Dict[str, int], entries: List[IncbinEntry]) -> None:
    for entry in entries:
        if not entry.bin_path.exists():
            fail(
                FAIL_2_1,
                f"Missing .incbin source artifact: {entry.bin_path}",
                f"Referenced by {entry.asm_path}:{entry.line_no} ({entry.symbol})",
            )
        addr = resolve_symbol(symbols, entry.symbol)
        if addr is None:
            fail(
                FAIL_2_1,
                f"Missing symbol for .incbin anchor: {entry.symbol}",
                f"Source: {entry.asm_path}:{entry.line_no}",
            )
        disk = entry.bin_path.read_bytes()
        end = addr + len(disk)
        if addr < 0 or end > len(rom):
            fail(
                FAIL_2_1,
                f"ROM bounds error for .incbin symbol {entry.symbol}",
                f"symbol_addr=0x{addr:06X} length={len(disk)} rom_size={len(rom)}",
            )
        embedded = rom[addr:end]
        h_disk = sha256_bytes(disk)
        h_rom = sha256_bytes(embedded)
        if h_disk != h_rom:
            fail(
                FAIL_2_1,
                f"Symbol: {entry.symbol}",
                f"ASM: {entry.asm_path}:{entry.line_no}",
                f"Artifact: {entry.bin_path}",
                f"ROM offset: 0x{addr:06X}",
                f"Expected SHA256: {h_disk}",
                f"Found SHA256:    {h_rom}",
            )


def check_helper(rom: bytes, symbols: Dict[str, int], helper_symbol: str, expected_sha: str) -> None:
    addr = resolve_symbol(symbols, helper_symbol)
    if addr is None:
        fail(FAIL_2_2, f"Missing helper symbol: {helper_symbol}")
    if addr < 0 or addr + 2 > len(rom):
        fail(
            FAIL_2_2,
            f"Helper symbol out of ROM bounds: {helper_symbol} @ 0x{addr:06X}",
            f"ROM size={len(rom)}",
        )
    helper = rom[addr:addr + 2]
    got_hex = helper.hex().upper()
    got_sha = sha256_bytes(helper)
    if helper != bytes([0x60, 0xFE]) or got_sha.lower() != expected_sha.lower():
        fail(
            FAIL_2_2,
            f"Helper symbol: {helper_symbol}",
            f"Address: 0x{addr:06X}",
            f"Observed bytes: {got_hex}",
            f"Observed SHA256: {got_sha}",
            f"Expected bytes: 60FE",
            f"Expected SHA256: {expected_sha}",
        )


def read_json(path: Path, fail_id: str, label: str) -> dict:
    if not path.exists():
        fail(fail_id, f"Missing {label}: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        fail(fail_id, f"Failed to parse {label}: {path}", f"error={exc}")
    if not isinstance(data, dict):
        fail(fail_id, f"{label} must be a JSON object: {path}")
    return data


def parse_bookmarks_v2(spec: dict) -> list[BookmarkV2Entry]:
    if "diagnostic_bookmarks" in spec:
        fail(
            FAIL_LEGACY_BOOKMARK_SCHEMA,
            "Legacy spec field diagnostic_bookmarks is not supported under OPEN-012.",
            "Use top-level bookmarks_v2 entries.",
        )

    for idx, entry in enumerate(spec.get("opcode_replace", [])):
        if not isinstance(entry, dict):
            continue
        legacy_cycle = str(entry.get("bookmark_cycle", "")).strip()
        if legacy_cycle:
            fail(
                FAIL_LEGACY_BOOKMARK_SCHEMA,
                f"Legacy opcode_replace bookmark_cycle found at opcode_replace[{idx}]={legacy_cycle!r}.",
                "Bookmark activators must use bookmarks_v2 only.",
            )

    raw = spec.get("bookmarks_v2", [])
    if raw in (None, {}):
        return []
    if not isinstance(raw, list):
        fail(FAIL_2_5_BOOKMARK_SCHEMA, "bookmarks_v2 must be an array when present.")

    out: list[BookmarkV2Entry] = []
    seen_cycle_ids: set[str] = set()
    for idx, item in enumerate(raw):
        if not isinstance(item, dict):
            fail(FAIL_2_5_BOOKMARK_SCHEMA, f"bookmarks_v2[{idx}] must be an object.")
        if "arcade_pc" in item:
            fail(
                FAIL_2_5_BOOKMARK_SCHEMA,
                f"bookmarks_v2[{idx}] must not contain arcade_pc (OPEN-012 runtime coordinate model).",
            )

        cycle_id = str(item.get("cycle_id", "")).strip()
        if not cycle_id:
            fail(FAIL_2_5_BOOKMARK_SCHEMA, f"bookmarks_v2[{idx}] missing cycle_id.")
        if cycle_id in seen_cycle_ids:
            fail(FAIL_2_5_BOOKMARK_SCHEMA, f"Duplicate bookmarks_v2 cycle_id: {cycle_id}")
        seen_cycle_ids.add(cycle_id)

        pre_insert_bytes = str(item.get("pre_insert_canonical_bytes", "")).strip()
        pre_insert_sha = str(item.get("pre_insert_canonical_rom_sha256", "")).strip().lower()
        if not re.fullmatch(r"[0-9a-f]{64}", pre_insert_sha):
            fail(
                FAIL_2_5_BOOKMARK_SCHEMA,
                f"bookmarks_v2[{idx}] pre_insert_canonical_rom_sha256 must be 64 hex chars.",
            )

        try:
            runtime_genesis_pc = parse_hexish(item.get("runtime_genesis_pc"))
        except Exception as exc:  # noqa: BLE001
            fail(FAIL_2_5_BOOKMARK_SCHEMA, f"bookmarks_v2[{idx}] invalid runtime_genesis_pc: {exc}")
        try:
            span_length = int(item.get("span_length"))
        except Exception as exc:  # noqa: BLE001
            fail(FAIL_2_5_BOOKMARK_SCHEMA, f"bookmarks_v2[{idx}] invalid span_length: {exc}")

        helper_symbol = str(item.get("helper_symbol", "")).strip()
        activator_pattern = str(item.get("activator_pattern", "")).strip()
        nop_padding_raw = str(item.get("nop_padding_byte", "")).strip() or "0x4E71"
        try:
            nop_padding_word = int(nop_padding_raw, 0)
        except Exception as exc:  # noqa: BLE001
            fail(FAIL_2_5_BOOKMARK_SCHEMA, f"bookmarks_v2[{idx}] invalid nop_padding_byte: {exc}")

        out.append(
            BookmarkV2Entry(
                cycle_id=cycle_id,
                runtime_genesis_pc=runtime_genesis_pc,
                span_length=span_length,
                helper_symbol=helper_symbol,
                activator_pattern=activator_pattern,
                nop_padding_word=nop_padding_word,
                pre_insert_canonical_bytes=pre_insert_bytes,
                pre_insert_canonical_rom_sha256=pre_insert_sha,
            )
        )

    if len(out) > 1:
        fail(
            FAIL_2_5_BOOKMARK_SCHEMA,
            "bookmarks_v2 has more than one entry.",
            "Rule 10 allows at most one in-flight bookmark cycle.",
        )
    return out


def read_state_file(path: Path) -> StateFile | None:
    if not path.exists():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        fail(FAIL_STATE_CORRUPTED, f"State file is not valid JSON: {path}", f"error={exc}")

    if not isinstance(payload, dict):
        fail(FAIL_STATE_CORRUPTED, f"State file must be an object: {path}")

    cycle_id = str(payload.get("cycle_id", "")).strip()
    pre_sha = str(payload.get("pre_insert_canonical_rom_sha256", "")).strip().lower()
    build_counter = payload.get("pre_insert_build_counter")
    timestamp = str(payload.get("timestamp", "")).strip()

    if not cycle_id or not re.fullmatch(r"BM-\d{3}", cycle_id):
        fail(FAIL_STATE_CORRUPTED, f"State file cycle_id invalid/missing: {payload.get('cycle_id')!r}")
    if not re.fullmatch(r"[0-9a-f]{64}", pre_sha):
        fail(
            FAIL_STATE_CORRUPTED,
            "State file pre_insert_canonical_rom_sha256 invalid/missing.",
            f"value={payload.get('pre_insert_canonical_rom_sha256')!r}",
        )
    if not isinstance(build_counter, int):
        fail(
            FAIL_STATE_CORRUPTED,
            "State file pre_insert_build_counter invalid/missing.",
            f"value={build_counter!r}",
        )
    if not timestamp:
        fail(FAIL_STATE_CORRUPTED, "State file timestamp missing.")

    return StateFile(
        cycle_id=cycle_id,
        pre_insert_canonical_rom_sha256=pre_sha,
        pre_insert_build_counter=build_counter,
        timestamp=timestamp,
    )


def normalize_revert_context(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped if stripped else None


def determine_state_context(
    state: StateFile | None,
    bookmarks_v2_entries: list[BookmarkV2Entry],
    revert_cycle: str | None,
) -> str:
    has_state = state is not None
    has_spec = len(bookmarks_v2_entries) > 0
    has_revert = revert_cycle is not None
    spec_cycle = bookmarks_v2_entries[0].cycle_id if has_spec else None

    if not has_state and not has_spec and not has_revert:
        return "canonical"

    if not has_state and has_spec and not has_revert:
        fail(
            FAIL_STATE_ORPHANED_SPEC,
            "bookmarks_v2 is non-empty but active_bookmark_baseline.json is absent.",
            f"spec_cycle_id={spec_cycle}",
        )

    if has_state and has_spec and not has_revert:
        if state.cycle_id != spec_cycle:
            fail(
                FAIL_STATE_MISMATCH,
                "active_bookmark_baseline.json cycle_id does not match spec bookmarks_v2 cycle_id.",
                f"state_cycle_id={state.cycle_id}",
                f"spec_cycle_id={spec_cycle}",
            )
        return "diagnostic"

    if has_state and not has_spec and not has_revert:
        fail(
            FAIL_STATE_ORPHANED_FILE,
            "active_bookmark_baseline.json exists but bookmarks_v2 is empty and no explicit revert context provided.",
            f"state_cycle_id={state.cycle_id}",
        )

    if has_state and not has_spec and has_revert:
        if state.cycle_id != revert_cycle:
            fail(
                FAIL_STATE_REVERT_CONTEXT_MISMATCH,
                "Explicit revert cycle does not match active_bookmark_baseline.json cycle_id.",
                f"state_cycle_id={state.cycle_id}",
                f"revert_cycle_id={revert_cycle}",
            )
        return "authorized_revert"

    if has_state and has_spec and has_revert:
        fail(
            FAIL_STATE_REVERT_DURING_ACTIVE,
            "Explicit revert context provided while bookmarks_v2 is still non-empty (active cycle).",
            f"state_cycle_id={state.cycle_id}",
            f"spec_cycle_id={spec_cycle}",
            f"revert_cycle_id={revert_cycle}",
        )

    if not has_state and has_revert:
        fail(
            FAIL_STATE_REVERT_NO_CYCLE,
            "Explicit revert context provided but no active_bookmark_baseline.json exists.",
            f"revert_cycle_id={revert_cycle}",
            f"bookmarks_v2_count={len(bookmarks_v2_entries)}",
        )

    fail(
        FAIL_STATE_CORRUPTED,
        "Unhandled state-context combination.",
        f"has_state={has_state} has_spec={has_spec} has_revert={has_revert}",
    )
    return "unreachable"


def check_postpatcher_invariant(
    rom: bytes,
    manifest_path: Path,
    state_context: str,
    genesis_coverage_delta: int = 0,
) -> None:
    manifest = read_json(manifest_path, FAIL_2_3, "patch manifest")
    address_map_path = manifest_path.with_name("address_map.json")
    address_map = read_json(address_map_path, FAIL_2_3, "address map")

    expected_count = CANONICAL_OPCODE_REPLACE_COUNT
    expected_coverage = CANONICAL_TOTAL_GENESIS_BYTES_COVERED + genesis_coverage_delta
    expected_context = "canonical"
    if state_context == "diagnostic":
        expected_context = "diagnostic"

    observed_context = str(manifest.get("build_context", "canonical")).strip().lower()
    if observed_context and observed_context != expected_context:
        fail(
            FAIL_2_3,
            f"Manifest build_context mismatch: expected {expected_context}, found {observed_context}.",
        )


    segments = address_map.get("segments")
    if not isinstance(segments, list):
        fail(FAIL_2_3, f"address_map segments missing/invalid in {address_map_path}")

    def map_arcade_entry(arcade_pc: int) -> int:
        for seg in segments:
            if not isinstance(seg, dict):
                continue
            arcade_start = parse_hexish(seg.get("arcade_start", -1))
            arcade_end = parse_hexish(seg.get("arcade_end_exclusive", -1))
            if not (arcade_start <= arcade_pc < arcade_end):
                continue
            genesis_start = parse_hexish(seg.get("genesis_start", -1))
            if arcade_pc == arcade_start:
                return genesis_start
            if str(seg.get("kind", "")) == "arcade_copy":
                return genesis_start + (arcade_pc - arcade_start)
            fail(
                FAIL_2_3,
                "Canonical branch invariant address falls inside a non-copy patched segment.",
                f"arcade_pc=0x{arcade_pc:06X}",
                f"segment={seg}",
            )
        fail(
            FAIL_2_3,
            "Canonical branch invariant address is absent from address_map.json.",
            f"arcade_pc=0x{arcade_pc:06X}",
        )
        return -1

    branch_pc = map_arcade_entry(PLAYER_AUX_ENTRY_BRANCH_ARCADE_PC)
    branch_target = map_arcade_entry(PLAYER_AUX_ENTRY_TARGET_ARCADE_PC)
    observed_branch = rom[branch_pc : branch_pc + len(PLAYER_AUX_ENTRY_BRANCH_BYTES)]
    if observed_branch != PLAYER_AUX_ENTRY_BRANCH_BYTES:
        fail(
            FAIL_2_3,
            "Player auxiliary-entry branch relocation invariant failed.",
            f"arcade_pc=0x{PLAYER_AUX_ENTRY_BRANCH_ARCADE_PC:06X}",
            f"runtime_genesis_pc=0x{branch_pc:06X}",
            f"expected={PLAYER_AUX_ENTRY_BRANCH_BYTES.hex()}",
            f"observed={observed_branch.hex()}",
        )
    observed_disp = struct.unpack(">b", observed_branch[1:2])[0]
    observed_target = branch_pc + 2 + observed_disp
    if observed_target != branch_target:
        fail(
            FAIL_2_3,
            "Player auxiliary-entry branch does not target the replacement entry.",
            f"runtime_genesis_pc=0x{branch_pc:06X}",
            f"observed_target=0x{observed_target:06X}",
            f"expected_target=0x{branch_target:06X}",
        )

    observed_count = 0
    for seg in segments:
        if not isinstance(seg, dict):
            continue
        if str(seg.get("kind", "")) == "patched_site" and str(seg.get("origin", "")) == "opcode_replace":
            observed_count += 1

    segment_coverage = address_map.get("segment_coverage", {})
    observed_coverage_raw = None
    if isinstance(segment_coverage, dict):
        observed_coverage_raw = segment_coverage.get("total_genesis_bytes_covered")
    if observed_coverage_raw is None:
        fail(FAIL_2_3, "address_map segment_coverage.total_genesis_bytes_covered missing.")
    observed_coverage = int(observed_coverage_raw)

    manifest_expected_count = manifest.get("postpatch_expected_opcode_replace_sites")
    if manifest_expected_count is not None and int(manifest_expected_count) != expected_count:
        fail(
            FAIL_2_3,
            "Manifest expected opcode_replace sites mismatch with gate-computed expectation.",
            f"manifest_expected={manifest_expected_count}",
            f"gate_expected={expected_count}",
        )
    manifest_expected_cov = manifest.get("postpatch_expected_total_genesis_bytes_covered")
    if manifest_expected_cov is not None and int(str(manifest_expected_cov), 0) != expected_coverage:
        fail(
            FAIL_2_3,
            "Manifest expected total_genesis_bytes_covered mismatch with gate-computed expectation.",
            f"manifest_expected={manifest_expected_cov}",
            f"gate_expected=0x{expected_coverage:X}",
        )

    if observed_count != expected_count or observed_coverage != expected_coverage:
        fail(
            FAIL_2_3,
            "Postpatch invariant mismatch.",
            f"state_context={state_context}",
            f"expected_opcode_replace_sites={expected_count}",
            f"observed_opcode_replace_sites={observed_count}",
            f"expected_total_genesis_bytes_covered=0x{expected_coverage:X}",
            f"observed_total_genesis_bytes_covered=0x{observed_coverage:X}",
        )


def check_standard_genesis_header(rom: bytes) -> None:
    if len(rom) > 0x400000:
        fail(FAIL_2_3,
             "Ordinary SEGA MEGA DRIVE image exceeds the 4 MiB linear limit.",
             f"actual={len(rom)} excess={len(rom) - 0x400000}")
    expected = {
        (0x100, 0x110): b"SEGA MEGA DRIVE ",
        (0x110, 0x120): b"(C)TAITO 1987   ",
        (0x120, 0x150): b"RASTAN".ljust(48, b" "),
        (0x150, 0x180): b"RASTAN".ljust(48, b" "),
        (0x180, 0x18E): b"RDVD00000000  ",
        (0x190, 0x1A0): b"J".ljust(16, b" "),
        (0x1B0, 0x1BC): b" " * 12,
        (0x1F0, 0x200): b"JUE".ljust(16, b" "),
    }
    for (start, end), value in expected.items():
        if rom[start:end] != value:
            fail(FAIL_2_3, f"Genesis header mismatch at 0x{start:03X}..0x{end - 1:03X}.")
    numeric = {
        "rom_start": (0x1A0, 0),
        "rom_end": (0x1A4, len(rom) - 1),
        "ram_start": (0x1A8, 0x00FF0000),
        "ram_end": (0x1AC, 0x00FFFFFF),
    }
    for name, (offset, value) in numeric.items():
        actual = int.from_bytes(rom[offset:offset + 4], "big")
        if actual != value:
            fail(FAIL_2_3, f"Genesis header {name} mismatch: 0x{actual:08X} != 0x{value:08X}.")
    stored = int.from_bytes(rom[0x18E:0x190], "big")
    calculated = sum(
        ((rom[offset] << 8) | (rom[offset + 1] if offset + 1 < len(rom) else 0))
        for offset in range(0x200, len(rom), 2)
    ) & 0xFFFF
    if stored != calculated:
        fail(FAIL_2_3,
             f"Sega checksum mismatch: stored=0x{stored:04X} calculated=0x{calculated:04X}.")


def check_rom_naming(numbered_name: str, counter_path: Path) -> None:
    base = Path(numbered_name).name
    m = EXPECTED_ROM_RE.match(base)
    if not m:
        fail(
            FAIL_2_4,
            f"Observed numbered artifact name: {base}",
            "Expected format: rastan_direct_video_test_build_NNNN.bin",
        )
    observed_n = int(m.group(1))
    if counter_path.exists():
        try:
            current = int(counter_path.read_text(encoding="utf-8").strip() or "0")
        except ValueError:
            fail(FAIL_2_4, f"Invalid build counter content in {counter_path}")
    else:
        current = 0
    expected_n = current + 1
    if observed_n != expected_n:
        fail(
            FAIL_2_4,
            f"Observed numbered build: {observed_n:04d}",
            f"Expected next build from counter {counter_path}: {expected_n:04d}",
            f"Counter current value: {current}",
        )


def check_symbol_resolution(
    rom: bytes,
    symbols: Dict[str, int],
    spec_path: Path,
    helper_symbol: str,
    incbins: List[IncbinEntry],
) -> None:
    spec_text = spec_path.read_text(encoding="utf-8")
    needed = sorted(set(SPEC_SYMBOL_RE.findall(spec_text)))
    unresolved: List[str] = []
    for name in needed:
        if resolve_symbol(symbols, name) is None:
            unresolved.append(name)
    if unresolved:
        fail(
            FAIL_2_5,
            "Unresolved symbols from spec templates:",
            *[f"- {name}" for name in unresolved],
        )

    check_symbols = {helper_symbol}
    check_symbols.update(entry.symbol for entry in incbins)
    for name in sorted(check_symbols):
        addr = resolve_symbol(symbols, name)
        if addr is None:
            fail(FAIL_2_5, f"Missing required gate symbol: {name}")
        if not (0 <= addr < len(rom)):
            fail(
                FAIL_2_5,
                f"Symbol out of ROM bounds: {name}",
                f"Address: 0x{addr:06X}",
                f"ROM size: {len(rom)}",
            )


def normalize_make_lines(text: str) -> List[str]:
    lines = text.splitlines()
    out: List[str] = []
    buf = ""
    for raw in lines:
        cur = raw
        if cur.rstrip().endswith("\\"):
            buf += cur.rstrip()[:-1] + " "
            continue
        if buf:
            out.append((buf + cur).strip())
            buf = ""
        else:
            out.append(cur.strip())
    if buf:
        out.append(buf.strip())
    return out


def parse_make_vars(lines: List[str]) -> Dict[str, str]:
    vars_map: Dict[str, str] = {}
    for line in lines:
        if not line or line.startswith("#") or line.startswith("\t"):
            continue
        m = ASSIGN_RE.match(line)
        if not m:
            continue
        key, value = m.groups()
        vars_map[key] = value.strip()
    return vars_map


def expand_make_vars(value: str, vars_map: Dict[str, str], depth: int = 0) -> str:
    if depth > 20:
        return value

    def repl(match: re.Match[str]) -> str:
        name = match.group(1)
        if name in vars_map:
            return expand_make_vars(vars_map[name], vars_map, depth + 1)
        return match.group(0)

    return re.sub(r"\$\(([^)]+)\)", repl, value)


def parse_make_rules(lines: List[str], vars_map: Dict[str, str], makefile_path: Path) -> Dict[Path, Set[Path]]:
    rules: Dict[Path, Set[Path]] = {}
    for line in lines:
        if not line or line.startswith("#") or line.startswith("\t"):
            continue
        if ":" not in line:
            continue
        if ASSIGN_RE.match(line):
            continue

        lhs, rhs = line.split(":", 1)
        lhs = lhs.strip()
        rhs = rhs.strip()
        dep_part = rhs.split("|", 1)[0].strip()
        targets = [t for t in lhs.split() if t]
        deps = [d for d in dep_part.split() if d]

        norm_deps: Set[Path] = set()
        for dep in deps:
            expanded = expand_make_vars(dep, vars_map)
            if expanded.startswith("$"):
                continue
            p = Path(expanded)
            if not p.is_absolute():
                p = (makefile_path.parent / p).resolve()
            norm_deps.add(p)

        for target in targets:
            expanded_t = expand_make_vars(target, vars_map)
            if expanded_t.startswith("$"):
                continue
            pt = Path(expanded_t)
            if not pt.is_absolute():
                pt = (makefile_path.parent / pt).resolve()
            rules[pt] = norm_deps
    return rules


def check_dependency_audit(src_dir: Path, makefile_path: Path, incbins: List[IncbinEntry]) -> None:
    lines = normalize_make_lines(makefile_path.read_text(encoding="utf-8"))
    vars_map = parse_make_vars(lines)
    rules = parse_make_rules(lines, vars_map, makefile_path)
    by_asm: Dict[Path, List[IncbinEntry]] = {}
    for entry in incbins:
        by_asm.setdefault(entry.asm_path, []).append(entry)

    out_dir = (makefile_path.parent / "out").resolve()
    for asm_path, entries in sorted(by_asm.items(), key=lambda kv: str(kv[0])):
        target = (out_dir / f"{asm_path.stem}.o").resolve()
        deps = rules.get(target)
        if deps is None:
            fail(
                FAIL_2_6,
                f"Missing Makefile rule for target object: {target}",
                f"Derived from source: {asm_path}",
            )
        missing: List[str] = []
        for entry in entries:
            if entry.bin_path.resolve() not in deps:
                missing.append(f"{entry.bin_path} (from {asm_path}:{entry.line_no})")
        if missing:
            fail(
                FAIL_2_6,
                f"Dependency hole in Makefile rule for {target}",
                "Missing .incbin dependencies:",
                *[f"- {m}" for m in missing],
            )


def build_bookmark_activator_bytes(helper_addr: int, span_length: int, nop_padding_word: int) -> bytes:
    if span_length < 6 or ((span_length - 6) % 2) != 0:
        fail(
            FAIL_2_7,
            f"bookmark span_length must be >=6 and (span_length-6) divisible by 2; got {span_length}",
        )
    out = bytearray()
    out.extend((0x4E, 0xF9))
    out.extend((helper_addr & 0xFFFFFFFF).to_bytes(4, "big"))
    for _ in range((span_length - 6) // 2):
        out.extend((nop_padding_word & 0xFFFF).to_bytes(2, "big"))
    return bytes(out)


def check_bookmark_activator_bytes(
    rom: bytes,
    symbols: Dict[str, int],
    bookmarks_v2_entries: list[BookmarkV2Entry],
) -> None:
    for entry in bookmarks_v2_entries:
        helper_addr = resolve_symbol(symbols, entry.helper_symbol)
        if helper_addr is None:
            fail(
                FAIL_2_7,
                f"Missing helper symbol for bookmark cycle {entry.cycle_id}: {entry.helper_symbol}",
            )
        if entry.activator_pattern != "JMP_LONG_ABS":
            fail(
                FAIL_2_7,
                f"Unsupported activator_pattern for cycle {entry.cycle_id}: {entry.activator_pattern}",
            )
        expected = build_bookmark_activator_bytes(helper_addr, entry.span_length, entry.nop_padding_word)
        start = entry.runtime_genesis_pc
        end = start + entry.span_length
        if start < 0 or end > len(rom):
            fail(
                FAIL_2_7,
                f"Bookmark ROM range out of bounds for cycle {entry.cycle_id}.",
                f"runtime_genesis_pc=0x{start:08X}",
                f"span_length={entry.span_length}",
                f"rom_size=0x{len(rom):X}",
            )
        observed = rom[start:end]
        if observed != expected:
            fail(
                FAIL_2_7,
                f"Bookmark activator bytes mismatch for cycle {entry.cycle_id}.",
                f"runtime_genesis_pc=0x{start:08X}",
                f"expected={expected.hex().upper()}",
                f"observed={observed.hex().upper()}",
            )


def check_revert_byte_identical(rom: bytes, state: StateFile, state_file_path: Path) -> None:
    observed_sha = sha256_bytes(rom)
    expected_sha = state.pre_insert_canonical_rom_sha256
    if observed_sha != expected_sha:
        fail(
            FAIL_2_8,
            "Authorized revert failed byte-identical check.",
            f"cycle_id={state.cycle_id}",
            f"expected_pre_insert_sha={expected_sha}",
            f"observed_revert_sha={observed_sha}",
        )
    try:
        state_file_path.unlink()
    except FileNotFoundError:
        pass
    except Exception as exc:  # noqa: BLE001
        fail(
            FAIL_STATE_CORRUPTED,
            "Failed to delete active_bookmark_baseline.json after successful revert check.",
            f"path={state_file_path}",
            f"error={exc}",
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Verify canonical/diagnostic ROM determinism gate checks.")
    parser.add_argument("--rom", required=True)
    parser.add_argument("--symbols", required=True)
    parser.add_argument("--spec", required=True)
    parser.add_argument("--src-dir", required=True)
    parser.add_argument("--makefile", required=True)
    parser.add_argument("--postpatch-script", required=True)  # retained for compatibility
    parser.add_argument("--patch-manifest", required=True)
    parser.add_argument("--helper-symbol", default="genesistan_diag_bookmark")
    parser.add_argument("--helper-canonical-sha", required=True)
    parser.add_argument("--numbered-counter", required=True)
    parser.add_argument("--numbered-name", required=True)
    parser.add_argument("--bookmark-revert", default="")
    parser.add_argument("--state-file", default="")
    parser.add_argument("--genesis-coverage-delta", type=lambda value: int(value, 0), default=0)
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    rom_path = Path(args.rom).resolve()
    symbols_path = Path(args.symbols).resolve()
    spec_path = Path(args.spec).resolve()
    src_dir = Path(args.src_dir).resolve()
    makefile_path = Path(args.makefile).resolve()
    manifest_path = Path(args.patch_manifest).resolve()
    counter_path = Path(args.numbered_counter).resolve()

    if args.state_file.strip():
        state_file_path = Path(args.state_file).resolve()
    else:
        state_file_path = (Path(__file__).resolve().parents[2] / "build" / "rastan-direct" / "active_bookmark_baseline.json")

    if not rom_path.exists():
        fail(FAIL_2_5, f"ROM path does not exist: {rom_path}")
    if not symbols_path.exists():
        fail(FAIL_2_5, f"Symbol table path does not exist: {symbols_path}")
    if not spec_path.exists():
        fail(FAIL_2_5, f"Spec path does not exist: {spec_path}")
    if not src_dir.exists():
        fail(FAIL_2_5, f"Source directory does not exist: {src_dir}")
    if not makefile_path.exists():
        fail(FAIL_2_6, f"Makefile path does not exist: {makefile_path}")

    rom = rom_path.read_bytes()
    check_standard_genesis_header(rom)
    symbols = parse_symbol_table(symbols_path)
    spec = read_json(spec_path, FAIL_2_5, "spec")
    bookmarks_v2_entries = parse_bookmarks_v2(spec)
    state = read_state_file(state_file_path)
    revert_cycle = normalize_revert_context(args.bookmark_revert)
    state_context = determine_state_context(state, bookmarks_v2_entries, revert_cycle)

    incbins = scan_incbins(src_dir)

    check_incbin_bytes(rom, symbols, incbins)  # §2.1
    check_helper(rom, symbols, args.helper_symbol, args.helper_canonical_sha)  # §2.2
    check_postpatcher_invariant(
        rom,
        manifest_path,
        state_context=state_context,
        genesis_coverage_delta=args.genesis_coverage_delta,
    )  # §2.3
    check_rom_naming(args.numbered_name, counter_path)  # §2.4
    check_symbol_resolution(rom, symbols, spec_path, args.helper_symbol, incbins)  # §2.5
    check_dependency_audit(src_dir, makefile_path, incbins)  # §2.6

    if state_context == "diagnostic":
        check_bookmark_activator_bytes(rom, symbols, bookmarks_v2_entries)  # §2.7
    if state_context == "authorized_revert":
        if state is None:
            fail(FAIL_STATE_CORRUPTED, "authorized_revert context resolved without state file payload.")
        check_revert_byte_identical(rom, state, state_file_path)  # §2.8

    print("GATE_PASS")
    print(f"ROM: {rom_path}")
    print(f"Numbered name verified: {Path(args.numbered_name).name}")
    print(f"State context: {state_context}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
