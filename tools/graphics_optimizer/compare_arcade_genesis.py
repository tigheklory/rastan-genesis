#!/usr/bin/env python3
"""Create a matched offline terrain comparison or pair two MAME captures."""

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, PngImagePlugin

ROOT = Path(__file__).resolve().parents[2]
REGIONS = ROOT / "analysis/graphics_optimizer/r3s1_regional_color_analysis"
PACKAGE = REGIONS / "consolidated_terrain"

# Representative seed-46 scroll positions and the applicable terrain owner.
# The key is a backing record. The live cursor is derived from progression.
PRESETS = {
    46: (0, 256, "entry-46"),
    47: (624, 192, "47-48"),
    48: (1136, 192, "48-49"),
    49: (1648, 192, "49-50"),
    50: (2160, 192, "waterfall"),
    51: (2672, 192, "51_52"),
    52: (3184, 192, "52_53_qualified"),
    53: (3720, 192, "53_54"),
    54: (4208, 192, "54_55"),
    55: (4720, 192, "55_56_opaque_prefix"),
    56: (5232, 192, "56_57_{row}"),
    57: (5744, 192, "57_58_{row}"),
    58: (6256, 192, "58_59_prefix_{row}"),
    59: (6768, 192, "59_60_{row}"),
    60: (7280, 192, "60_61_{row}"),
    61: (7792, 112, "61_exit_{row}"),
}


def read(path):
    return json.loads(path.read_text())


def render_terrain(audit, grids, camera, configuration, bindings, animation):
    import numpy as np

    from analyze_graphics import rgb_from_arcade, rgb_from_genesis
    from extend_r3s1_midpoint_52_53 import pixel_uses, visible
    from pack_r3s1_midpoint_53_54_fire import FIRE

    overrides = configuration["animation_cram_overrides"]
    if animation != "initializer" and animation not in overrides:
        choices = ", ".join(overrides) if overrides else "initializer"
        raise ValueError(f"animation {animation} is unavailable here; choices: {choices}")
    palettes = {line: words.copy() for line, words in configuration["effective_cram"].items()}
    for slot, word in overrides.get(animation, {}).items():
        line, index = slot.split("/")
        palettes[line][int(index)] = word
    phase = "base" if animation == "initializer" else int(animation.rsplit("_", 1)[1])
    waterfall = "r3s1-mode9" in configuration["arcade_animation_domains"]
    fire = "arcade_mode_8" in configuration["arcade_animation_domains"]
    fire_row = read(FIRE)["terrain"]["source_rows"][0 if phase == "base" else 1 + phase] if fire else None

    a, b, ax, ay, bx, by = visible(audit, camera)
    names, uses = pixel_uses(audit, grids, camera, a, ax, ay, bx, by)
    entries = np.where(a != 0, a, b)
    arcade = np.zeros((*a.shape, 3), np.uint8)
    genesis = np.zeros_like(arcade)
    for key in map(int, np.unique(entries)):
        if key >> 4 == 22 and np.any((a == key) & (a != 0)):
            if fire_row is None:
                raise ValueError("visible fire requires a fire-owned terrain configuration")
            source = fire_row[key & 15]
        else:
            source = audit.color(key, phase if waterfall else "base", camera["bank9_row"])
        arcade[entries == key] = rgb_from_arcade(int(source["arcade_xbgr555"], 16))

    assignments = configuration["assignments"]
    for usage in map(int, np.unique(uses)):
        name = names[usage]
        if name not in assignments:
            raise ValueError(f"visible tile {name} has no mapping in this configuration")
        binding = bindings[assignments[name]]
        palette = palettes[str(binding["line"])]
        mask = uses == usage
        pens = entries[mask] & 15
        indices = binding["source_pen_to_index"]
        lut = np.zeros((16, 3), np.uint8)
        for pen in map(int, np.unique(pens)):
            if pen and str(pen) not in indices:
                raise ValueError(f"visible tile {name} has no mapping for pen {pen}")
            lut[pen] = rgb_from_genesis(int(palette[indices.get(str(pen), 0)], 16))
        genesis[mask] = lut[pens]
    return (Image.fromarray(arcade), Image.fromarray(genesis)), int(np.count_nonzero(a == 0))


def render_preset(segment, y, animation):
    from audit_r3s1_combined import Audit
    from extend_r3s1_midpoint_52_53 import pose
    from optimize_r3s1_brick_transition import label, locate_usage, progression

    try:
        audit = Audit()
    except AssertionError as error:
        raise ValueError("arcade region bytes or audit data failed the source consistency checks") from error
    x, default_y, owner = PRESETS[segment]
    row = next(row for row in progression(audit.maincpu, 46) if row[1] == x)
    camera = pose(audit, 46, row, default_y if y is None else y)
    if animation != "initializer" and segment == 50:
        raise ValueError("at the record-50 preset, the original mode-9 waterfall is still in its initializer")
    owner = owner.format(row=camera["bank9_row"])
    configurations = read(PACKAGE / "terrain_configurations.json")["configurations"]
    configuration = configurations[owner]
    bindings = read(PACKAGE / "source_to_native.json")["bindings"]
    _, ids, grid_a, grid_b = locate_usage(audit, read(REGIONS / "region_requirements.json"))
    grids = ({value: label(key) for key, value in ids.items()}, grid_a, grid_b)
    panels, b_pixels = render_terrain(audit, grids, camera, configuration, bindings, animation)
    metadata = {"configuration": owner, "animation": animation, "camera": camera,
                "visible_layer_b_pixels": b_pixels}
    return panels, metadata


def capture(path):
    with Image.open(path) as image:
        return image.convert("RGB")


def save_comparison(panels, labels, title, detail, metadata, scale, output):
    gap, top = 10, 69
    widths = [image.width * scale for image in panels]
    height = max(image.height for image in panels) * scale
    canvas = Image.new("RGB", (sum(widths) + 3 * gap, height + top + gap), "#171e27")
    draw = ImageDraw.Draw(canvas)
    draw.text((gap, 7), title, fill="white")
    draw.text((gap, 27), detail, fill="#c0cfdd")
    x = gap
    for image, label, width in zip(panels, labels, widths):
        draw.text((x, 49), label, fill="white")
        resized = image.resize((width, image.height * scale), Image.Resampling.NEAREST)
        canvas.paste(resized, (x, top))
        x += width + gap
    png_data = PngImagePlugin.PngInfo()
    png_data.add_text("Rastan comparison", json.dumps(metadata, sort_keys=True))
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("xb") as stream:
        canvas.save(stream, format="PNG", pnginfo=png_data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--round", type=int)
    parser.add_argument("--subround", type=int)
    parser.add_argument("--segment", type=int, help="global arcade backing record")
    parser.add_argument("--list", action="store_true", help="list record bands, or presets for a selected subround")
    parser.add_argument("--camera-y", type=int, choices=range(512), metavar="0..511",
                        help="diagnostic ring crop Y at the preset horizontal position")
    parser.add_argument("--animation", default="initializer",
                        help="initializer, active_N or held_after_N (where supported)")
    parser.add_argument("--arcade-image", type=Path, help="original Arcade MAME capture")
    parser.add_argument("--genesis-image", type=Path, help="Genesis NTSC MAME capture of the same scene")
    parser.add_argument("--scale", type=int, default=1, choices=range(1, 5))
    parser.add_argument("--output", type=Path, help="new output PNG path")
    args = parser.parse_args()

    scenes = {(s["round"], s["subround"]): s
              for s in read(ROOT / "specs/palette_subround_map.json")["subrounds"]}
    scope = args.round, args.subround
    if args.list and scope == (None, None):
        for key, scene in scenes.items():
            first, last = scene["record_band"]
            print(f"{scene['key']}  records {first}-{last}  "
                  f"{'offline terrain and MAME captures' if key == (3, 1) else 'MAME captures'}")
        return
    if scope not in scenes:
        parser.error("select a valid --round and --subround; use --list for available scenes")
    scene = scenes[scope]
    if args.list:
        if scope == (3, 1):
            for segment, (x, y, owner) in PRESETS.items():
                print(f"{segment:2}  A X/Y {x:4}/{y}  {owner}")
            print("{row} is the original Layer B sunset row selected at that pose.")
        else:
            print(f"{scene['key']} records {scene['record_band']}; MAME captures only")
        return

    first, last = scene["record_band"]
    if args.segment is None or not first <= args.segment <= last:
        parser.error(f"--segment must be a global backing record in {first}-{last} for {scene['key']}")
    if args.output is None or args.output.suffix.lower() != ".png":
        parser.error("--output must name a new PNG file")
    has_captures = args.arcade_image is not None and args.genesis_image is not None
    if not has_captures and (args.arcade_image or args.genesis_image):
        parser.error("--arcade-image and --genesis-image must be provided together")
    title = f"{scene['key']} | backing record {args.segment}"
    metadata = {"round": args.round, "subround": args.subround, "backing_record": args.segment,
                "scale": args.scale}
    try:
        if has_captures:
            if args.camera_y is not None or args.animation != "initializer":
                raise ValueError("camera and animation options apply only to offline terrain")
            panels = tuple(capture(path) for path in (args.arcade_image, args.genesis_image))
            labels = "Original Arcade MAME capture", "Genesis NTSC MAME capture"
            detail = "Supplied captures | scene and framing selected by the operator"
            metadata.update(mode="mame-captures", arcade_image=str(args.arcade_image),
                            genesis_image=str(args.genesis_image))
        else:
            if scope != (3, 1):
                raise ValueError("offline terrain is available for R3-S1 only; supply paired MAME captures")
            panels, result = render_preset(args.segment, args.camera_y, args.animation)
            labels = "Arcade source terrain", "Genesis offline terrain candidate"
            metadata.update(mode="offline-terrain", **result)
            camera = result["camera"]
            detail = (f"{result['configuration']} | cursor {camera['live_cursor']} | "
                      f"A {camera['a_scroll'][0]}/{camera['a_scroll'][1]} | "
                      f"B {camera['b_scroll'][0]}/{camera['b_scroll'][1]} | {args.animation}")
            if args.camera_y is not None:
                metadata["diagnostic_y_override"] = True
                title += " | diagnostic Y crop"
        save_comparison(panels, labels, title, detail, metadata, args.scale, args.output)
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
    print(args.output)
    print(json.dumps(metadata, sort_keys=True))


if __name__ == "__main__":
    main()
