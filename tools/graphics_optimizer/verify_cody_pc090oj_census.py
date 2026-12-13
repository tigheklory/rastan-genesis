#!/usr/bin/env python3
"""Regenerate with a strict input allowlist and verify embedded sprite pixels."""
from base64 import b64decode
from collections import Counter, defaultdict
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

# Decode these mode-zero programs directly from the original ROM. Check the
# retained tile/attribute words and updated XY independently of the generator.
def mode_zero_program(selector):
    return 0x3D09E + unpack_from(">h", program, 0x3D09E + 2 * selector)[0]


environmental_programs = {
    "0179": (0x70, 4, 0x41B6C, None),
    "0235": (0x91, 8, 0x41834, (0x92, 0x3CB18, 32, 7)),
    "0236": (0x77, 10, 0x41A14, (0x78, 0x3CD40, 40, 6)),
    "0546": (0xEF, 4, 0x417D2, (0xF0, 0x3CB00, 24, 1)),
    "05e9": (0xF1, 8, 0x41792, None),
    "0dab": (0x74, 13, 0x41B32, None),
}
marker_targets = {entry["marker"]: entry["branch_target"] for entry in data["marker_dispatch"]}
position_states = 0
for row in data["environmental_routes"]:
    key = row["key"]
    seed, count, classifier_pc, geometry = environmental_programs[key]
    actor = data["actors"][f"environment-{key}"]
    for route in row["source_routes"]:
        operand_pc = route["constructor_operand"]
        assert unpack_from(">H", program, operand_pc + 2)[0] == route["base"]
        if "marker_writer" in route:
            assert route["stage"] == "R2-S2" and key == "0235"
            assert unpack_from(">HHI", program, route["marker_writer"]) == (
                0x13FC, route["marker"], route["marker_address"])
            assert not route["backing_records"]
        else:
            assert marker_targets[route["marker"]] == classifier_pc
        stage = data["subrounds"][route["stage"]]
        changed = [record for record in route["backing_records"] if str(route["marker"]) in
                   data["backing_marker_correction"][str(record)]["changed_marker_coordinates"]]
        qualified = route.get("live_qualified_records", [])
        if qualified:
            join = data["r1s1_environmental_live_joins"][str(route["base"])]
            assert qualified == [join["record"]] and set(qualified) <= set(changed)
            assert route["stage"] == join["stage"] == "R1-S1"
            assert operand_pc in join["installer_operands"]
            changed = [record for record in changed if record not in qualified]
        assert changed == route.get("requalification_records", [])
        assert (bool(changed) and changed == route["backing_records"]) == (
            route.get("placement_status") == "needs_requalification")
        for record in route["backing_records"] + route["unjoined_backing_records"]:
            assert any(cell["marker"] == route["marker"] for cell in stage["marker_cells"][str(record)])
        assert not (set(route["backing_records"]) & set(route["unjoined_backing_records"]))
    sequences = {}
    for variant, frame in actor["frames"].items():
        binding = data["variants"][variant]
        components = data["graphics"][binding["graphics"]]["components"]
        actual = [
            (part["code"], part["x"], part["y"], part["hflip"], part["vflip"], nibble)
            for part, nibble in zip(components, binding["component_color_nibbles"], strict=True)
        ]
        for selection in frame["selectors"]:
            base = selection["base"]
            section, = selection["sections"]
            selector = selection["selector"]
            address = mode_zero_program(selector)
            assert selection["program"] == address
            routes = [route for route in actor["appearances"][section] if route["base"] == base]
            assert routes
            if all(route.get("placement_status") == "needs_requalification" for route in routes):
                assert selection["publication"]["kind"] == "unresolved"
                assert selection["publication"]["stage_placement"] == "needs_requalification"
            graphic_selector = seed if "row" in selection else selector
            graphic_address = mode_zero_program(graphic_selector)
            decoded = []
            for index in range(count):
                control, dy, delta, dx = unpack_from(">BbBb", program, graphic_address + 4 * index)
                assert control <= 0x0F
                decoded.append((base + delta, dx, dy, False, False, control))
            assert program[graphic_address + count * 4] == 0xFF
            phase, step = selection["phase"], selection["step"]
            sequences.setdefault((section, base, phase), set()).add(step)
            if "row" in selection:
                move_selector, table, rows, width = geometry
                assert selector == move_selector and 0 <= selection["row"] < rows
                assert unpack_from(">I", program, address + 2)[0] == table
                values = unpack_from(f">{width}b", program, table + width * selection["row"])
                if key == "0235":
                    dx, dy = (-8,-8,0,-16,-8,-8,-8,-8), (-16, *values)
                elif key == "0236":
                    dx, dy = (0,0,-16,-16,-8,-8,-8,-8,-8,-8), (-32,-48,-32,-48,*values)
                else:
                    dx, dy = tuple(values[0] + i for i in (0,16,32,48)), (0,)*4
                decoded = [(code,x,y,h,v,nibble)
                           for (code,_,_,h,v,nibble), x, y in zip(decoded,dx,dy,strict=True)
                           if y != -1]
                position_states += 1
            assert actual == decoded, (key, section, selector, step)
            palette_page = 0x30 if section.endswith("1") else 0x40
            for part, palette_id in zip(decoded, binding["component_palettes"], strict=True):
                nibble = part[-1]
                palette = data["palettes"][palette_id]
                assert palette["bank"] == palette_page + nibble
                assert palette["pool_selector_address"] == (
                    0x3BA88 + 32 * (int(section[1]) - 1) + nibble + (palette_page - 0x30))
    for (_, _, phase), steps in sequences.items():
        if phase in {"breakup", "live"}:
            assert steps == set(range(4))
        elif phase in {"advance","extend"}:
            assert steps == set(range(1, geometry[2] + 1))
        elif phase in {"return","retract"}:
            assert steps == set(range(geometry[2]+1, 2*geometry[2]+1))
        else:
            assert steps == {0}

column = data["actors"]["environment-05e9"]
column_route = next(row for row in data["environmental_routes"] if row["key"] == "05e9")
assert {stage: {tuple(route["backing_records"]) for route in routes}
        for stage, routes in column["appearances"].items()} == {"R2-S1": {(28,)}, "R5-S1": {(105,)}}
assert {route["marker"] for route in column_route["source_routes"]} == {0x5E, 0x5F, 0x60}
for marker in range(0x5E, 0x61):
    assert program[0x44582 + marker - 0x43] == 0x82
contact = column_route["contact"]
assert tuple(contact["rectangle"]) == unpack_from(">bbbb", program, 0x44CE0 + 4 * 0x82)
assert program[0x4542E + 0x16 - 0x13] == contact["event_value"] == 0x1E
assert unpack_from(">I", program, 0x550A8 + 4 * (2 * contact["event_value"] - 1))[0] == 0x553EE
assert unpack_from(">HHH", program, 0x553FC) == (0x3B7C, contact["effect_duration_updates"], 0x13B6)
assert unpack_from(">HHH", program, 0x43B14) == (0x302D, 0x0200, 0x0240)
assert unpack_from(">HH", program, 0x43B1A) == (0x000C, 0xE448)
assert unpack_from(">HH", program, 0x43B1E) == (0x322D, 0x0214)
for variant, frame in column["frames"].items():
    binding = data["variants"][variant]
    components = data["graphics"][binding["graphics"]]["components"]
    assert {pen for part in components for pen in part["opaque_pens"]} == {1, 9, 12}
    assert {data["palettes"][key]["source_address"] for key in binding["component_palettes"]} == {0x4FD62}
    assert all(selection["source"] == 0x43B14 and selection["phase"] == "live"
               for selection in frame["selectors"])

join = data["record21_environmental_join"]
assert program[0x50F6B + program[0x50EE0 + 21]] == join["selector"] == 1
assert program[0x5073A + 20:0x5073A + 22] == bytes([19,19])
assert unpack_from(">HH",program,0x5042C) == (0x33FC,64)
assert unpack_from(">HH",program,0x558FE) == (0x526D,0x013E)
assert unpack_from(">HHH", program, 0x43984) == (0x397C,0x0235,0x1E)
assert unpack_from(">HHHHHH", program, 0x439A0) == (0x197C,0x45,0x0D,0x197C,1,0x30)
assert {row["slot"]: (row["marker"],row["plate_ordinal"]) for row in join["waters"]} == {
    0x02C8: (0x4B,0),0x0308: (0x57,1),0x0348: (0x58,2)}
for water in join["waters"]:
    assert unpack_from(">HHH",program,water["seed_operand"]-2) == (
        0x7400 + water["marker"],0x363C,0x01FC)
    assert water["plate_ordinal"] == (0 if water["marker"] == 0x4B else water["marker"]-0x56)
    marker = water["carried_marker"]
    assert water["marker"] == (0x4B if marker + 3 == 0x56 else marker + 3)
    assert unpack_from(">HHH",program,water["carried_installer"]-2) == (0x7400+marker,0x363C,0x0224)
positions = {}
overwritten = {}
assert unpack_from(">HH",program,0x55A44) == (0x4DF2,0x7020)
assert unpack_from(">HH",program,0x559CE) == (0x4DF2,0x7020)
assert program[0x559BA:0x559C0] == program[0x55A22:0x55A28]
for publication in range(64):
    for descriptor_row in range(16):
        descriptor = 0x1691C + descriptor_row*0x22C0 + 21*0x40 + 4*(publication//4)
        source, = unpack_from(">H",program,descriptor+2)
        for i in range(4):
            offset = 34 if unpack_from(">H",program,source+32)[0] == 0xFF else 32 + (3-publication%4)*8 + 2*i
            if program[source+offset] == 0x45:
                positions[(descriptor_row*4+i,63-publication)] = source+offset
            if publication == 25:
                overwritten[descriptor_row*4+i] = program[source+offset]
assert positions == {tuple(cell["collision_ring_xy"]):cell["marker_rom_address"]
                     for cell in join["target_cells"]}
for scroll_x,scroll_y in ((0,248),(8,247),(16,245),(-8,241)):
    column_start = ((((-scroll_x)&511)//2 + 8)&0xFC)//4
    row = (((-scroll_y)&511)+8)//8 % 64
    hits = [(column_start+4*i)%64 for i in range(16) if ((column_start+4*i)%64,row) in positions]
    assert hits == [24+column_start,32+column_start,40+column_start]
    tails = []
    for column in hits:
        while ((column+1,row) in positions):
            column += 1
        tails.append(column)
    assert tails == [27,35,43]
assert all(water["vertical_overwrite_publication"] == 25 for water in join["waters"])
assert {cell["vertical_publication"] for cell in join["target_cells"]} == {29}
assert all(overwritten[x] != water["marker"] for water in join["waters"] for x,_ in water["source_xy"])
water_frames = data["actors"]["r3-01fc"]["frames"]
seen_water_poses = set()
for key, frame in water_frames.items():
    variant = data["variants"][key]
    parts = data["graphics"][variant["graphics"]]["components"]
    for selection in frame["selectors"]:
        if selection["sections"] != ["R1-S2"]:
            continue
        selector, row = selection["selector"], selection.get("position_step")
        seen_water_poses.add((selector,row))
        assert {data["palettes"][p]["bank"] for p in variant["component_palettes"]} == {0x4F}
        assert len(parts) == {0x87:4,0x88:8,0x89:8,0x8A:8}.get(selector,10)
        if row is not None:
            count = 4 if selector == 0x8A else 5
            assert [part["y"] for part in parts] == list(unpack_from(">5b",program,0x3CBF8+5*row))[:count]*2
assert seen_water_poses == {
    (selector,row) for selector in range(0x87,0x90)
    for row in (range(8) if selector in (0x8A,0x8C) else [None])
}


def source_grid(record, displacement):
    grid = {}
    for row in range(64):
        for column in range(64):
            descriptor = 0x1691C + 0x22C0 * (row // 4) + 0x40 * record + 4 * (column // 4)
            source, = unpack_from(">H", program, descriptor + 2)
            uniform = program[source + 32:source + 34] == b"\x00\xff"
            address = source + (34 if uniform else displacement + 2 * (column % 4) + 8 * (row % 4))
            grid[column, row] = program[address], descriptor, address, uniform
    return grid


changed_records = set()
candidate_changes = set()
for stage, section in data["subrounds"].items():
    counts = Counter()
    for record in section["records"]:
        corrected = source_grid(record, 0x20)
        previous = corrected if record in (20, 21) else source_grid(record, 20)
        expected = {xy: cell for xy, cell in corrected.items() if 0x31 <= cell[0] <= 0x7B}
        actual = {tuple(cell["source_tile_xy"]): (cell["marker"], cell["descriptor_rom_address"],
                   cell["marker_rom_address"], cell["uniform"])
                  for cell in section["marker_cells"][str(record)]}
        assert actual == expected, (stage, record)
        counts.update(cell[0] for cell in corrected.values())
        delta = data["backing_marker_correction"][str(record)]
        assert delta["stage"] == stage
        changed_values = sum(previous[xy][0] != cell[0] for xy, cell in corrected.items())
        assert delta["changed_backing_values"] == changed_values
        if changed_values:
            changed_records.add(record)
        markers = []
        for grid in (previous, corrected):
            cells = defaultdict(set)
            for xy, (value, _, _, _) in grid.items():
                if 0x31 <= value <= 0x7B:
                    cells[str(value)].add(xy)
            markers.append(cells)
        old, new = markers
        deltas = delta["changed_marker_coordinates"]
        if deltas:
            candidate_changes.add(record)
        assert delta["previous_candidate_cells"] == sum(map(len, old.values()))
        assert delta["corrected_candidate_cells"] == sum(map(len, new.values()))
        assert set(deltas) == {k for k in old.keys() | new.keys() if old[k] != new[k]}
        for value, cells in deltas.items():
            assert set(map(tuple, cells["previous"])) == old[value]
            assert set(map(tuple, cells["corrected"])) == new[value]
    assert {str(value): count for value, count in counts.items()} == section["marker_counts"]
assert set(range(138)) - changed_records == {20, 21}
assert set(range(138)) - candidate_changes == {20, 21, 22, 45, 68, 91, 114, 137}
water_cells = data["subrounds"]["R3-S1"]["marker_cells"]["49"]
assert {(cell["marker"], tuple(cell["source_tile_xy"])) for cell in water_cells
        if cell["marker"] in (0x4B, 0x57)} == {
            (0x4B, (49, 22)), (0x4B, (50, 22)), (0x57, (57, 22)), (0x57, (58, 22))}

joins = data["r1s1_environmental_live_joins"]
assert set(joins) == {str(0x179), str(0xDAB)}
for base, record, checkpoint, expected_coordinates, first_word, replacement in (
        (0x179, 1, 0, [(37, 46), (38, 46)], (0x4800, 0x4800), (0, 0)),
        (0xDAB, 15, 12, [(57, 38), (58, 38)], (0x4901, 0x497E), (0, 0x3F02))):
    join = joins[str(base)]
    assert join["record"] == record
    assert program[0x5073A + checkpoint] == join["seed_record"]
    incoming = join["first_streamed_record"]
    assert incoming == join["seed_record"] + 1
    assert all(program[0x50F6B + program[0x50EE0 + r]] == 0 for r in range(incoming - 1, record + 2))
    assert unpack_from(">hhhh", program, 0x50850 + 12 * incoming) == (0, 0, 0, 256)
    witness = join["scan_witness"]
    camera_x = 160 + 8 * ((record - incoming) * 64 + witness["columns_published"] - 1)
    assert witness["scroll_x"] == (-camera_x) & 511
    assert -248 <= witness["scroll_y"] - 512 <= 0
    screen_x = ((-witness["scroll_x"]) & 511) + witness["scan_x"]
    x = ((screen_x // 2 + 8) & 0xFC) // 4
    first_row = ((-witness["scroll_y"]) & 511) // 8
    # The target column is overwritten by each forward publication with the
    # source of that generation. The ordinary hunter follows that live column.
    assert x < witness["columns_published"]
    decoded = source_grid(record, 0x20)
    rows = ((first_row + probe) % 64 for probe in range(38))
    hit = next((x, y) for y in rows if decoded[x, y][0] == join["marker"])
    assert hit == expected_coordinates[0] == tuple(witness["collision_ring_xy"])
    assert (hit[1] - first_row) % 64 * 8 == witness["matched_scan_y"]
    assert witness["collision_address"] == 0x10DE00 + 128 * hit[1] + 2 * hit[0]
    previous = source_grid(record - 1, 0x20)
    following = source_grid(record + 1, 0x20)
    assert [tuple(cell["source_tile_xy"]) for cell in join["target_cells"]] == expected_coordinates
    for xy, cell, word, next_word in zip(expected_coordinates, join["target_cells"], first_word, replacement, strict=True):
        assert tuple(cell["collision_ring_xy"]) == xy
        assert cell["horizontal_publication"] == xy[0]
        assert decoded[xy][1:3] == (cell["descriptor_rom_address"], cell["marker_rom_address"])
        assert unpack_from(">H", program, previous[xy][2])[0] == 1
        assert unpack_from(">H", program, decoded[xy][2])[0] == word
        assert unpack_from(">H", program, following[xy][2])[0] == next_word

assert unpack_from(">HH", program, 0x559EC) == (0x3C80, 0x5488)
assert unpack_from(">h", program, 0x40BC2 + 2 * 0x1E)[0] + 0x40BC2 == 0x40E88
assert unpack_from(">HHHHHH", program, 0x467AE) == (0x197C, 0x0074, 1, 0x7449, 0x363C, 0x0DAB)
assert unpack_from(">HHHHHH", program, 0x40F82) == (0x397C, 0x0DAB, 0x001E, 0x197C, 0x0049, 0x000D)
assert unpack_from(">HHHHH", program, 0x41B5A) == (0x43ED, 0x0588, 0x7020, 0x4EB9, 3)
assert unpack_from(">h", program, 0x4213A)[0] + 0x4213A == 0x42BC8
assert unpack_from(">HH", program, 0x42BCC) == (0x0C00, 2)
print("VERIFIED R1-S1 horizontal collision publication and live scanner witnesses for records 1 and 15")

prior_path = census.OUT / "historical_0325/census.json"
if prior_path.is_file():
    prior = json.loads(prior_path.read_text())
    for name in ("graphics", "palettes", "variants"):
        assert all(data[name][key] == value for key, value in prior[name].items()), name
    for key, value in prior["actors"].items():
        current = data["actors"][key]
        if key == "r3-01fc":
            assert all(current["appearances"][k] == v for k,v in value["appearances"].items())
            assert all(current["frames"][k] == v for k,v in value["frames"].items())
            assert all(current[k] == v for k,v in value.items() if k not in ("frames","appearances"))
        else:
            assert current == value, key
    for name in ("field_schedules", "compositor_programs", "marker_dispatch"):
        assert data[name] == prior[name], name
    for stage, records in prior["subrounds"].items():
        current = data["subrounds"][stage]
        for key in ("records", "field_blocks"):
            assert current[key] == records[key], stage
print("VERIFIED prior actor evidence, assemblies, palettes and bindings, plus the full compositor index")
print(f"VERIFIED all 138 backing records against original ROM, {len(changed_records)} changed, "
      f"{len(candidate_changes)} with candidate-marker changes")

installer_candidates = data["environmental_installer_candidates"]
assert {row["kind"] for row in installer_candidates} == {"constructor", "in-place replacement"}
new_bases = {base for row in data["environmental_routes"] for base in row["bases"]}
assert set(row["base"] for row in installer_candidates) - new_bases
for row in installer_candidates:
    assert marker_targets[row["marker"]] == row["classifier_candidate"]
    assert unpack_from(">H", program, row["base_operand"] + 2)[0] == row["base"]
print(f"VERIFIED 15 environmental programs, {position_states} position-state bindings, "
      f"and {len(installer_candidates)} installer candidates")
print(f"VERIFIED record-21 vertical marker writes, ordinal scan and {len(seen_water_poses)} water poses")
