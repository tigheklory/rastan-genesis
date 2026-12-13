#!/usr/bin/env python3
"""Regenerate with a strict input allowlist and verify embedded sprite pixels."""
from base64 import b64decode
from functools import cache
from html.parser import HTMLParser
from io import BytesIO
import json
from pathlib import Path
from struct import unpack_from
from urllib.parse import unquote
import os
import sys

root = Path(__file__).resolve().parents[2]
tools = root / "tools/graphics_optimizer"
sys.dont_write_bytecode = True
sys.path.insert(0, str(tools))
data_reads = {
    *(root / "build/regions" / name for name in ("maincpu.bin", "pc090oj.bin")),
    *(root / "analysis/ghidra/rastan_arcade/exports" / name
      for name in ("linear_disassembly.tsv", "xrefs.tsv", "hw_refs.tsv")),
}
reads = set()
checking_inputs = True

def audit(event, args):
    if not checking_inputs or event != "open" or isinstance(args[0], int):
        return
    if args[2] & os.O_TRUNC or (args[2] & os.O_ACCMODE) == os.O_WRONLY:
        return
    path = Path(os.path.abspath(os.fsdecode(args[0])))
    if not path.is_relative_to(root):
        return
    if path.suffix in {".py", ".pyc", ".so"}:
        assert "bestiary" not in str(path).lower() and "graphics_editor" not in path.parts, path
        return
    assert path in data_reads, f"unexpected source data read: {path}"
    reads.add(path)

sys.addaudithook(audit)
import build_cody_pc090oj_census as census

census.main()
checking_inputs = False
assert reads == data_reads, reads
for path in sorted(reads):
    print("SOURCE READ", path.relative_to(root))

from PIL import Image

html_path = root / "docs/design/Cody_arcade_actor_census.html"
data = json.loads((census.OUT / "census.json").read_text())
program = (root / "build/regions/maincpu.bin").read_bytes()
sprites = (root / "build/regions/pc090oj.bin").read_bytes()

for palette in data["palettes"].values():
    if palette["encoding"] == "rom_0rgb":
        address = palette["source_address"]
        assert address == 0x4FD02 + 32 * program[palette["pool_selector_address"]]
        assert palette["words"] == list(unpack_from(">16H", program, address))
        channels = ((8, 4, 0), 15, 2)
    else:
        address = palette["input_row"]
        phase = palette["step"]
        table = palette["valuation_lut"]
        for saved, entry in zip(palette["words"][1:], unpack_from(">15H", program, address)):
            levels = [program[table + 8 * ((entry >> shift) & 15) + phase] for shift in (8, 4, 0)]
            assert saved == sum(level << shift for shift, level in zip((1, 6, 11), levels))
        channels = ((0, 5, 10), 31, 1)
    shifts, mask, factor = channels
    for word, color in zip(palette["words"], palette["rgb"]):
        rgb5 = [factor * ((word >> shift) & mask) for shift in shifts]
        assert color == [value * 8 + value // 4 for value in rgb5]


@cache
def tile_bytes(code):
    raw = sprites[code * 128:code * 128 + 128]
    return tuple(pen for byte in raw for pen in divmod(byte, 16))


def expected_image(variant):
    model = data["variants"][variant]
    parts = data["graphics"][model["graphics"]]["components"]
    left = min(part["x"] for part in parts)
    top = min(part["y"] for part in parts)
    width = max(part["x"] for part in parts) + 16 - left
    height = max(part["y"] for part in parts) + 16 - top
    image = bytearray(width * height * 4)
    for part, palette_id in reversed(list(zip(parts, model["component_palettes"]))):
        pixels = tile_bytes(part["code"])
        palette = data["palettes"][palette_id]["rgb"]
        assert sorted(set(pixels) - {0}) == part["opaque_pens"]
        for i, pen in enumerate(pixels):
            if not pen:
                continue
            y, x = divmod(i, 16)
            px = part["x"] - left + (15 - x if part["hflip"] else x)
            py = part["y"] - top + (15 - y if part["vflip"] else y)
            start = (py * width + px) * 4
            image[start:start + 4] = bytes((*palette[pen], 255))
    return (width, height), image


class GalleryChecker(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = set()
        self.images = set()
        self.image_count = 0
        self.previews = {}

    def handle_starttag(self, tag, attributes):
        attributes = dict(attributes)
        if "id" in attributes:
            assert attributes["id"] not in self.ids
            self.ids.add(attributes["id"])
        if tag == "a":
            self.links.add(attributes["href"])
        if tag != "img":
            return
        variant = attributes["data-variant"]
        if "data-preview-for" in attributes:
            self.previews[attributes["data-preview-for"]] = variant
        size, pixels = expected_image(variant)
        assert (int(attributes["width"]), int(attributes["height"])) == tuple(2 * n for n in size)
        prefix, payload = attributes["src"].split(",", 1)
        assert prefix == "data:image/png;base64"
        with Image.open(BytesIO(b64decode(payload, validate=True))) as image:
            assert image.format == "PNG" and image.mode == "RGBA" and image.size == size
            assert image.tobytes() == pixels, variant
        self.image_count += 1
        self.images.add(variant)


gallery = GalleryChecker()
gallery.feed(html_path.read_text())
gallery.close()
for link in gallery.links:
    if link.startswith("#"):
        assert link[1:] in gallery.ids, link
    else:
        assert (html_path.parent / unquote(link)).is_file(), link

assert len(data["subrounds"]) == 18
assert len(data["decoded_compositor_resources"]) == 692
assert all(
    item["linked_actor_rows"] or item["association"].startswith("unresolved:")
    for item in data["decoded_compositor_resources"].values()
)

visibility_order = {name: rank for rank, name in enumerate(
    ("normal", "conditional", "transient", "initializer", "unresolved"))}
for actor_id, variant in gallery.previews.items():
    def proof_rank(frame):
        return min((visibility_order[sel["publication"]["kind"]],
                    not sel["publication"].get("assembled", False))
                   for sel in frame["selectors"])
    frames = data["actors"][actor_id]["frames"]
    assert proof_rank(frames[variant]) == min(proof_rank(f) for key, f in frames.items()
        if None not in data["variants"][key]["component_palettes"])

for actor_id in (f"boss-{i}" for i in range(1, 7)):
    assert proof_rank(data["actors"][actor_id]["frames"][gallery.previews[actor_id]]) == (0, False)
    for variant, frame in data["actors"][actor_id]["frames"].items():
        banks = [data["palettes"][p] for p in data["variants"][variant]["component_palettes"]]
        for selection in frame["selectors"]:
            witness = selection["publication"]
            if witness["kind"] in {"normal", "transient"}:
                for bank in banks:
                    if bank["bank"] == 0x4F:
                        assert bank["writer"] == 0x47004 and bank["step"] == witness["palette_phase"]
                for owner in selection.get("component_owners", ()):
                    assert owner["program"] in map(int, data["decoded_compositor_resources"])
                    assert actor_id in data["decoded_compositor_resources"][str(owner["program"])]["linked_actor_rows"]

floor_steps = {}
for variant, frame in data["actors"]["r3-0266"]["frames"].items():
    item = data["variants"][variant]
    pieces = data["graphics"][item["graphics"]]["components"]
    for selection in frame["selectors"]:
        witness = selection["publication"]
        assert selection["seed_selector"] == 0x75
        assert set(item["component_color_nibbles"]) == {0xC, 0xD}
        step = witness["sequence_step"]
        assert step not in floor_steps
        floor_steps[step] = witness["table_row"]
        if not step:
            assert [part["y"] for part in pieces] == [0,-2,0,0,0] * 2
        else:
            assert (pieces[0]["x"], pieces[0]["code"]) == (-8, 0xA0D)
            assert next(p["code"] for p in pieces if p["x"] == -24) == 0xA0E
assert list(dict(sorted(floor_steps.items())).values()) == [None, *range(32), *range(31, -1, -1)]

dragon = data["actors"]["boss-6"]["frames"][gallery.previews["boss-6"]]
joint = next(s for s in dragon["selectors"] if s["publication"].get("assembled"))
assert [owner["arcade_slot"] for owner in joint["component_owners"]] == [0x648, 0x688, 0x6C8, 0x708]
assert [owner["selector"] for owner in joint["component_owners"]] == [0x66, 0x76, 0x7C, 0x30]
tail_table = 0x4EAC6 if joint["facing"] else 0x4EADA
assert joint["component_owners"][-1]["offset"] == list(unpack_from(">hh", program, tail_table))
print(f"VERIFIED {gallery.image_count} embedded PNGs, {len(gallery.images)} representative variants, "
      f"{len(data['palettes'])} palette assignments, and {len(gallery.links)} image/navigation destinations")
print("VERIFIED publication ranks, boss phase bindings, joint dragon owner order, and 65 spear sequence states")
