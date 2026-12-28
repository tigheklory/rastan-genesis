#!/usr/bin/env python3
"""RG-018: generate a starting-subround test ROM from a parent canonical ROM.

Rastan's original startup reads a packed config byte (arcade 0x05FF9F, the low byte
of the word read at 0x05FF9E by `movew 0x5ff9e,d0` in the 0x03AFEE startup decoder
and the 0x04527E gameplay stage decoder).  Its bits select the starting stage:

    bits 0-2 : round      (0xF8 | (8 - round))   -> R1=111 .. R6=010
    bit 3    : 0 => Boss subround
    bit 5    : 0 => Castle subround
    (bits 3 and 5 both set => Outside subround)
    bit 6    : 0 => invincible

The MAME cheat "Select Starting Round/Sub-Round" (tools/mame/cheat/output.xml) writes
this same arcade byte.  This tool performs the Genesis-native equivalent: it looks up
the relocated Genesis ROM offset of arcade 0x05FF9F via the maintained address map and
patches that byte on a COPY of the parent canonical ROM.  The R1-S2 derivative also
restores authentic command 0x1B at the retained direct-start stage initializer because
direct start bypasses the natural R1-S2 entry event.  Command 0x27 belongs to the
later non-final-round Stage Clear controller at 0x055F68.
No runtime scene poller or gameplay code is added; the variant shares the parent's
build number and embedded crash-handler stamp.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
from pathlib import Path

ARCADE_SELECTOR_PC = 0x05FF9F        # low byte of the config word at arcade 0x05FF9E
DEFAULT_SELECTOR = 0xFF              # R1 Outside, not invincible (canonical default)
SUBROUNDS = {1: "Outside", 2: "Castle", 3: "Boss"}

# The Genesis stage decoder (translated arcade 0x04527E/0x04529C) reads its config
# operand as the UNRELOCATED literal 0x5FF9E/0x5FF9F -- `movew 0x5ff9e,d0` and
# `btst #3/#5,0x5ff9f`. (The startup/invincible decoder's operand WAS relocated, to
# 0x5FFE4, which is why the invincible variant patches 0x5FFE5 and why a naive address-
# map translation of 0x5FF9F -> 0x5FFE5 does NOT reach the stage decoder.)  So the byte
# the stage decoder actually reads is the literal Genesis offset 0x5FF9F, which is 0xFF
# padding on the canonical ROM.  We detect that read form in the ROM and patch there;
# if a future build relocates the operand, we fall back to the address-map location.
STAGE_DECODE_READ_OPCODES = (b"\x30\x39\x00\x05\xff\x9e", b"\x32\x39\x00\x05\xff\x9e")
LITERAL_READ_OFFSET = 0x0005FF9F
R1S2_DIRECT_START_COMMAND_PC = 0x050690
R1S2_DIRECT_START_COMMAND_BYTES = bytes.fromhex("303c0025")
R1S2_AUTHENTIC_COMMAND = 0x1B


def update_sega_checksum(data: bytearray) -> int:
    """Recompute the standard big-endian word sum over $200..EOF."""
    payload = bytes(data[0x200:])
    if len(payload) & 1:
        payload += b"\x00"
    checksum = sum(struct.unpack(f">{len(payload) // 2}H", payload)) & 0xFFFF
    data[0x18E:0x190] = checksum.to_bytes(2, "big")
    return checksum


def selector_value(round_no: int, subround: int, *, invincible: bool = False) -> int:
    """Packed selector byte for (round 1-6, subround 1=Outside/2=Castle/3=Boss)."""
    if not 1 <= round_no <= 6:
        raise ValueError(f"round must be 1-6, got {round_no}")
    if subround not in SUBROUNDS:
        raise ValueError(f"subround must be 1,2,3, got {subround}")
    value = 0xF8 | ((8 - round_no) & 0x07)   # bits 0-2 encode the round
    if subround == 2:                        # Castle: clear bit 5
        value &= ~0x20
    elif subround == 3:                      # Boss: clear bit 3
        value &= ~0x08
    return value if not invincible else value & ~0x40


def genesis_offset(address_map: dict, arcade_pc: int) -> int:
    for seg in address_map["segments"]:
        if "arcade_start" not in seg:
            continue
        a0 = int(seg["arcade_start"], 0)
        a1 = int(seg["arcade_end_exclusive"], 0)
        g0 = int(seg["genesis_start"], 0)
        if a0 <= arcade_pc < a1:
            return g0 + (arcade_pc - a0)
    raise ValueError(f"arcade 0x{arcade_pc:05X} not found in address map segments")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", required=True, type=Path, help="parent canonical ROM")
    ap.add_argument("--address-map", required=True, type=Path)
    ap.add_argument("--round", required=True, type=int)
    ap.add_argument("--subround", required=True, type=int)
    ap.add_argument("--invincible", action="store_true")
    ap.add_argument("--output", required=True, type=Path)
    args = ap.parse_args()

    amap = json.loads(args.address_map.read_text())
    relocated = genesis_offset(amap, ARCADE_SELECTOR_PC)   # address-map config location

    data = bytearray(args.rom.read_bytes())
    # Patch the byte the stage decoder actually reads.
    if any(op in bytes(data) for op in STAGE_DECODE_READ_OPCODES):
        off, read_form = LITERAL_READ_OFFSET, "unrelocated_stage_decode_operand"
    else:
        off, read_form = relocated, "relocated_config"
    selectors = {off: selector_value(args.round, args.subround)}
    if args.invincible:
        # Startup's original A5+$0040 gate reads the relocated config word.
        # The separate legacy stage reader still owns round/subround selection.
        selectors[relocated] = selector_value(args.round, args.subround, invincible=True)
    for offset, value in selectors.items():
        if offset >= len(data) or data[offset] != DEFAULT_SELECTOR:
            raise SystemExit(f"parent has no canonical selector at 0x{offset:06X}")
        data[offset] = value

    audio_patch = None
    if (args.round, args.subround) == (1, 2):
        command_pc = genesis_offset(amap, R1S2_DIRECT_START_COMMAND_PC)
        actual = bytes(data[command_pc:command_pc + len(R1S2_DIRECT_START_COMMAND_BYTES)])
        if actual != R1S2_DIRECT_START_COMMAND_BYTES:
            raise SystemExit(
                f"R1-S2 direct-start publisher @0x{command_pc:06X} is {actual.hex()}, "
                f"expected {R1S2_DIRECT_START_COMMAND_BYTES.hex()}")
        command_byte_offset = command_pc + 3
        data[command_byte_offset] = R1S2_AUTHENTIC_COMMAND
        audio_patch = {
            "arcade_pc": f"0x{R1S2_DIRECT_START_COMMAND_PC:05X}",
            "genesis_command_byte_offset": f"0x{command_byte_offset:06X}",
            "original_command": "0x25",
            "replacement_command": f"0x{R1S2_AUTHENTIC_COMMAND:02X}",
            "reason": "restore natural R1-S2 command 0x1B in direct-start initialization",
        }

    # Safety: only the selector byte and the declared R1-S2 initialization
    # command may change. Round 1 Outside (0xFF) is legitimately identical.
    parent = args.rom.read_bytes()
    changed = [i for i in range(len(parent)) if parent[i] != data[i]]
    expected = [offset for offset, value in selectors.items() if value != DEFAULT_SELECTOR]
    if audio_patch:
        expected.append(int(audio_patch["genesis_command_byte_offset"], 0))
    expected.sort()
    if changed != expected:
        raise SystemExit(f"expected changed bytes {expected or '[] (default)'} , got {changed}")

    checksum = update_sega_checksum(data)
    with args.output.open("xb") as output:
        output.write(data)
    sha = hashlib.sha256(data).hexdigest()
    print(json.dumps({
        "output": str(args.output),
        "round": args.round,
        "subround": args.subround,
        "subround_name": SUBROUNDS[args.subround],
        "arcade_selector_pc": f"0x{ARCADE_SELECTOR_PC:05X}",
        "genesis_offset": f"0x{off:06X}",
        "read_form": read_form,
        "address_map_relocated_offset": f"0x{relocated:06X}",
        "selector_value": f"0x{selectors[off]:02X}",
        "invincibility_selector": f"0x{selectors[relocated]:02X}" if args.invincible else None,
        "audio_initialization_patch": audio_patch,
        "sega_checksum": f"0x{checksum:04X}",
        "sha256": sha,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
