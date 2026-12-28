#!/usr/bin/env python3
"""Verify the original Rastan ROM set and build the scripted-decompile input images.

Part of the independent, AI-free scripted decompilation (tools/decomp_scripted/).
It never writes into the repository: every image is created in the caller's
temporary directory and only hashes are reported.

Inputs come from the loose MAME-named ROM files in roms/ (the same files
tools/build_rastan_regions.py consumes). The expected SHA-1 values are those in
MAME's rastan.cpp ROM_START( rastan ) (World, Rev 1), kept as an inspectable
copy in docs/reference/mame/rastan/src/mame/taito/rastan.cpp.

Outputs in --output:
  maincpu_68000.bin      0x60000 bytes, ROM_LOAD16_BYTE interleave, base 0x000000
  audiocpu_z80_000000.bin 0x8000 bytes: Z80 0x0000-0x3FFF fixed ROM +
                          0x4000-0x7FFF window holding bank 1 (ROM 0x4000-0x7FFF)
  audiocpu_z80_bank2.bin 0x4000 bytes: ROM 0x8000-0xBFFF (window bank 2)
  audiocpu_z80_bank3.bin 0x4000 bytes: ROM 0xC000-0xFFFF (window bank 3)
  input_hashes.tsv       file, size, sha1, sha256 for every input and image
"""

import argparse
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# MAME rastan.cpp ROM_START( rastan ): name, LOAD16_BYTE offset, expected SHA-1.
MAINCPU = [
    ("b04-38.19", 0x00000, "17fc55e8546cc0b847aebd67fb4570a1e9f128f3"),
    ("b04-37.7", 0x00001, "92e46b1edef40a19be17091c09daba598d77bca8"),
    ("b04-40.20", 0x20000, "c269b3856040ed9409de99cca48f22a2f355fc4c"),
    ("b04-39.8", 0x20001, "f47557dcfa9d3137e2a3838e45858fc21471cc91"),
    ("b04-42.21", 0x40000, "7d967d04ade648c6ddb19aad9e184b6e272856da"),
    ("b04-43-1.9", 0x40001, "0f8c2d7d332c4e35884c48d87ba9fd26924d1692"),
]
AUDIOCPU = ("b04-19.49", "fa59dac2583a7d2979550dffc6f9c6c2bd67bfd5")
ROM_MEMBER_SIZE = 0x10000


def digest(data: bytes) -> tuple[str, str]:
    return hashlib.sha1(data).hexdigest(), hashlib.sha256(data).hexdigest()


def read_verified(roms: Path, name: str, sha1: str) -> bytes:
    path = roms / name
    if not path.is_file():
        sys.exit(f"missing ROM {path}")
    data = path.read_bytes()
    if len(data) != ROM_MEMBER_SIZE:
        sys.exit(f"{name}: expected {ROM_MEMBER_SIZE} bytes, found {len(data)}")
    actual = hashlib.sha1(data).hexdigest()
    if actual != sha1:
        sys.exit(f"{name}: SHA-1 {actual} does not match MAME {sha1}")
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--roms", type=Path, default=ROOT / "roms")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    rows = []
    image = bytearray(0x60000)
    for name, offset, sha1 in MAINCPU:
        data = read_verified(args.roms, name, sha1)
        image[offset:offset + 2 * len(data):2] = data
        rows.append((name, len(data)) + digest(data))

    audio = read_verified(args.roms, *AUDIOCPU)
    rows.append((AUDIOCPU[0], len(audio)) + digest(audio))

    images = {
        "maincpu_68000.bin": bytes(image),
        "audiocpu_z80_000000.bin": audio[0x0000:0x8000],
        "audiocpu_z80_bank2.bin": audio[0x8000:0xC000],
        "audiocpu_z80_bank3.bin": audio[0xC000:0x10000],
    }
    for name, data in images.items():
        (args.output / name).write_bytes(data)
        rows.append((name, len(data)) + digest(data))

    with (args.output / "input_hashes.tsv").open("w", encoding="utf-8") as handle:
        handle.write("file\tbytes\tsha1\tsha256\n")
        for row in rows:
            handle.write("%s\t%d\t%s\t%s\n" % row)
    print(f"verified {len(MAINCPU) + 1} ROM files; images in {args.output}")


if __name__ == "__main__":
    main()
