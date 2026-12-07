#!/usr/bin/env python3
"""Render palette-only highlight trials from the approved R3-S1 flame data."""
from copy import deepcopy
from hashlib import sha256

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from analyze_graphics import delta_e_2000
from audit_r3s1_midpoint_53_54 import light
from build_r3s1_color_atlas import flips, sprite_tile
from extend_r3s1_midpoint_56_57 import (
    Audit, PREVIOUS, REGIONS, label, locate_usage, read, rgb_from_genesis, save, terrain_pixels,
)
from fit_r3s1_sunset_rock_palette import OUT as SUNSET
from optimize_r3s1_flames import OUT as APPROVED, checker, composite, image, indexed_remap, packed
from render_r3s1_l0_subsets import write_sheet
from resolve_r3s1_fire_transition import OUT as PLACEMENTS
from solve_terrain_palette import lab

OUT = SUNSET.parent / "flame_highlight_trials"
OPTIONS = (("Baseline", 0x00EE), ("Option A", 0x02EE), ("Option B", 0x04EE))


def rgb(word):
    return tuple(rgb_from_genesis(word))


def unpack_pattern(data, shape):
    raw = np.frombuffer(data, dtype=np.uint8)
    return np.column_stack((raw >> 4, raw & 15)).reshape(shape)


def approved_pattern_bytes(flame):
    source = {}
    for system, block in (("terrain", 32), ("sprite", 128)):
        payload = (APPROVED / f"{system}_two_color_4bpp.bin").read_bytes()
        for index, entry in flame[system]["patterns"].items():
            start = entry["candidate_byte_offset"]
            encoded = payload[start:start+block]
            assert sha256(encoded).hexdigest() == entry["candidate_sha256"]
            assert encoded.hex() == entry["candidate_indexed_4bpp_hex"], index
        source[system] = payload
    return source


def terrain_column(audit, flame, data, *, source=False):
    block = np.empty((160, 32), np.uint8)
    for x, y, code, flip in flame["terrain"]["assembled_record_54_cells"]:
        record = flame["terrain"]["patterns"][code]
        offset = record["candidate_byte_offset"]
        native = unpack_pattern(data[offset:offset+32], (8, 8))
        raw = audit.patterns[int(code, 16)]
        assert np.array_equal(raw == 0, native == 0)
        assert packed(indexed_remap(raw, {int(p): i for p, i in flame["terrain"]["source_pen_to_index"].items()})) == packed(native)
        yy, xx = (y-44)*8, (x-20)*8
        tile = raw if source else native
        block[yy:yy+8, xx:xx+8] = tile[::(-1 if flip & 2 else 1), :: (-1 if flip & 1 else 1)]
    if not source:
        assert set(np.unique(block)) == {1, 2}
    return block


def sprite_frames(flame, data, *, source=False):
    remap = {int(p): i for p, i in flame["sprite"]["source_pen_to_index"].items()}
    for code, record in flame["sprite"]["patterns"].items():
        raw = sprite_tile(int(code, 16))
        start = record["candidate_byte_offset"]
        native = unpack_pattern(data[start:start+128], (16, 16))
        assert np.array_equal(native, indexed_remap(raw, remap))
        assert np.array_equal(native == 0, raw == 0)
    frames = {}
    for key, fr in flame["sprite"]["frames"].items():
        raw = composite(fr["pieces"]) & 15
        candidate = indexed_remap(raw, remap)
        assert sha256(candidate.tobytes()).hexdigest() == fr["candidate_composite_indexed_sha256"]
        assert np.array_equal(raw == 0, candidate == 0)
        assert set(candidate.flat) - {0} == {1, 2}
        frames[key] = raw if source else candidate
    return frames


def cells(indexed, warm, options=OPTIONS):
    variants = [image(indexed, {1: rgb(warm), 2: rgb(word)}) for _, word in options]
    baseline = np.array(variants[0])
    for sample in variants[1:]:
        actual = np.array(sample)
        assert np.array_equal(actual[..., 3], baseline[..., 3])
        assert np.array_equal(np.any(actual != baseline, axis=-1), indexed == 2)
    return variants


def contact(path, title, cards, scale, columns, labels=tuple(n for n, _ in OPTIONS)):
    max_w = max(pic.width for _, variants in cards for pic in variants) * scale
    max_h = max(pic.height for _, variants in cards for pic in variants) * scale
    column = max(max_w + 12, 76)
    card_width = len(labels) * column + 14
    card_height = max_h + 53
    rows = (len(cards) + columns - 1) // columns
    canvas = Image.new("RGB", (columns*card_width+20, 42+rows*card_height), "#171e27")
    draw = ImageDraw.Draw(canvas)
    head = ImageFont.truetype("DejaVuSans-Bold.ttf", 16)
    small = ImageFont.truetype("DejaVuSans.ttf", 12)
    draw.text((10, 8), f"{title} · {scale}×", fill="white", font=head)
    for i, (label_, variants) in enumerate(cards):
        row, col = divmod(i, columns)
        x, y = 10+col*card_width, 36+row*card_height
        draw.text((x, y), label_, fill="#eee8cd", font=small)
        for k, pic in enumerate(variants):
            left = x + column*k
            draw.text((left, y+16), labels[k], fill="#d5deeb", font=small)
            checker(canvas, left, y+34, pic, scale)
    canvas.save(path)


def owner_check(sunset, baseline):
    models = sunset["after_event_configurations"] | {
        n: x["model"] for n, x in baseline["opaque_masonry_configurations"].items()
    }
    result = {}
    for name, model in models.items():
        assert model["palettes"]["3"][15] == "0x00EE"
        assert "3/15" not in model["animated_destinations"]
        warm = model["animated_destinations"]["3/14"]
        assert warm["writer_domain"] == "arcade_mode_8"
        owners = [n for n, a in model["assignments"].items()
                  if a["line"] == 3 and 15 in a["pen_to_index"].values()]
        assert owners and all(n.endswith("/016") for n in owners)
        result[name] = {"L3_15_uses": sorted(owners), "mode8_destination": "3/14",
                        "mode8_initializer": model["palettes"]["3"][14], "mode8_writer": warm}
    return result


def overlay(canvas, indices, anchor, colors):
    x, y = anchor
    h, w = indices.shape
    # The saved 0249 contact frame uses direct piece coordinates when drawn
    # into the scene. The helper's composite carries its own bounding origin.
    left, top = max(0, x), max(0, y)
    right, bottom = min(canvas.shape[1], x+w), min(canvas.shape[0], y+h)
    crop = indices[top-y:bottom-y, left-x:right-x]
    view = canvas[top:bottom, left:right]
    for pen, color in colors.items():
        view[crop == pen] = color


def exterior_views(audit, grids, sunset, flame, fire_maps, *, options=OPTIONS, output_dir=OUT, show_arcade=False):
    camera = sunset["preview_witnesses"]["after.png"]["pose"]
    model = sunset["after_event_configurations"]["56_57_5"]
    arcade, native, _, entries, _ = terrain_pixels(audit, grids, camera, model, flame, fire_maps)
    mask = (entries >> 4 == 22) & np.isin(entries & 15, [
        int(p) for p, i in flame["terrain"]["source_pen_to_index"].items() if i == 2
    ])
    assert np.any(mask) and np.all(native[mask] == rgb(options[0][1]))
    frames = []
    for name, word in options:
        trial = native.copy()
        trial[mask] = rgb(word)
        if word != options[0][1]:
            assert np.array_equal(np.any(native != trial, axis=-1), mask)
        frames.append((name, f"L3:15 ${word:04X} · warm $008E", trial))
    if show_arcade:
        frames.insert(0, ("Original arcade", "Mode-8 active row 1", arcade))
    write_sheet(output_dir / "exterior_context_1x.png", frames, "Returning terrain fire · 0266 ground and 0267 sky", camera, 1)
    return {"pose": camera, "terrain_highlight_pixels": int(mask.sum()), "sprite_overlay": False}


def pit_views(grids, audit, baseline, flame, fire_maps, sprite, *, options=OPTIONS, output_dir=OUT, show_arcade=False):
    evidence = read(PLACEMENTS / "composite_evidence.json")
    model = baseline["opaque_masonry_configurations"]["53_54"]["model"]
    camera = evidence["pose"]
    arcade, native, _, entries, _ = terrain_pixels(audit, grids, camera, model, flame, fire_maps)
    mask = (entries >> 4 == 22) & np.isin(entries & 15, [
        int(p) for p, i in flame["terrain"]["source_pen_to_index"].items() if i == 2
    ])
    pieces = evidence["pieces_in_sat_order"]
    dx, dy = min(p["x"] for p in pieces), min(p["y"] for p in pieces)
    w, h = max(p["x"] for p in pieces)+16-dx, max(p["y"] for p in pieces)+16-dy
    source_stamp = np.zeros((h, w), np.uint8)
    remap = {int(p): i for p, i in flame["sprite"]["source_pen_to_index"].items()}
    for piece in reversed(pieces):
        raw = flips(sprite_tile(piece["tile"]))[int(piece["flip_x"]) + 2*int(piece["flip_y"])]
        sx, sy = piece["x"]-dx, piece["y"]-dy
        region = source_stamp[sy:sy+16, sx:sx+16]
        region[raw != 0] = raw[raw != 0]
    stamp = indexed_remap(source_stamp, remap)
    yy, xx = np.nonzero(stamp)
    assert np.array_equal(stamp[yy.min():yy.max()+1, xx.min():xx.max()+1], sprite)
    assert np.any(mask)
    frames = []
    for name, word in options:
        trial = native.copy()
        trial[mask] = rgb(word)
        for actor in evidence["actors"]:
            x, y = actor["illustrative_screen_anchor_xy"]
            overlay(trial, stamp, (x + dx, y + dy), {1: rgb(0x006E), 2: rgb(word)})
        if frames:
            baseline_frame = frames[0][2]
            assert not np.any(np.any(baseline_frame != trial, axis=-1) &
                              np.any(baseline_frame != rgb(options[0][1]), axis=-1))
        frames.append((name, f"Terrain and sprite highlight ${word:04X}", trial))
    if show_arcade:
        colors = {int(p): v["arcade_rgb8"] for p, v in flame["sprite"]["source_palette"].items()}
        for actor in evidence["actors"]:
            x, y = actor["illustrative_screen_anchor_xy"]
            overlay(arcade, source_stamp, (x + dx, y + dy), colors)
        frames.insert(0, ("Original arcade colors", "Same illustrative sprite placement", arcade))
    write_sheet(output_dir / "pit_composite_1x.png", frames, "Illustrative pit placement from 0249 · mode 2 / $08", camera, 1)
    return {"pose": camera, "placement_evidence": "0249 marker-anchored illustrative composite",
            "terrain_warm_word": "0x008E", "sprite_warm_word": "0x006E"}


def swatch(options=OPTIONS, output_dir=OUT):
    img = Image.new("RGB", (210*len(options)+12, 195), "#171e27")
    draw = ImageDraw.Draw(img)
    title = ImageFont.truetype("DejaVuSans-Bold.ttf", 17)
    label_font = ImageFont.truetype("DejaVuSans.ttf", 13)
    heading = "three" if len(options) == 3 else "five"
    draw.text((12, 10), f"Flame highlight · {heading} Genesis CRAM words", font=title, fill="white")
    draw.text((12, 38), "Same swatches for terrain L3:15 and sprite local index 2", font=label_font, fill="#d6dfef")
    for i, (name, word) in enumerate(options):
        x = 12 + i*210
        draw.text((x, 66), f"{name}   ${word:04X}", font=label_font, fill="white")
        draw.rectangle((x, 91, x+197, 149), fill=rgb(word))
        draw.text((x, 160), "RGB " + " / ".join(map(str, rgb(word))), font=label_font, fill="#d6dfef")
    img.save(output_dir / "highlight_swatches.png")


def contrast_results(trajectories, sprite_words):
    result = {}
    for state, words in trajectories.items():
        warm, original = map(lambda value: int(value,16), words["candidate_palette_words"])
        assert original == OPTIONS[0][1]
        result[state] = measure(warm)
    assert int(sprite_words[1], 16) == OPTIONS[0][1]
    result["sprite_static"] = measure(int(sprite_words[0], 16))
    return result


def measure(warm, options=OPTIONS):
    metrics = {}
    for name, highlight in options:
        assert highlight != warm
        metrics[name] = {"warm": f"0x{warm:04X}", "highlight": f"0x{highlight:04X}",
                         "relative_luminance_ratio": round(light(highlight, True)/light(warm, True), 4),
                         "delta_e00": round(delta_e_2000(lab(warm, True), lab(highlight, True)), 4)}
    ratios = [metrics[n]["relative_luminance_ratio"] for n, _ in options]
    assert ratios == sorted(ratios)
    return metrics


def main():
    audit = Audit()
    flame = read(APPROVED / "flame_candidate.json")
    sunset = read(SUNSET / "result.json")
    baseline = read(PREVIOUS / "result.json")
    originals = approved_pattern_bytes(flame)
    column = terrain_column(audit, flame, originals["terrain"])
    sprites = sprite_frames(flame, originals["sprite"])
    ownership = owner_check(sunset, baseline)
    trajectories = flame["terrain"]["candidate_trajectories"]
    OUT.mkdir(parents=True, exist_ok=True)
    palette_data = {
        name: {"terrain_L3_15": f"0x{w:04X}", "sprite_preview_local_index_2": f"0x{w:04X}",
               "terrain_states": {state: [row["candidate_palette_words"][0], f"0x{w:04X}"]
                                  for state, row in trajectories.items()},
               "sprite_preview_ramp": [flame["sprite"]["candidate_palette_words"][0], f"0x{w:04X}"]}
        for name, w in OPTIONS
    }
    metrics = contrast_results(trajectories, flame["sprite"]["candidate_palette_words"])
    sprite_cards = [(f"Compositor {key}", cells(indexed, 0x006E)) for key, indexed in sprites.items()]
    terrain_cards = [(caption, cells(column, warm)) for caption, warm in (
        ("Initializer / active 0 / hold 0", 0x006E), ("Active 1–2 / hold 1–2", 0x008E))]
    contact(OUT / "terrain_1x.png", "Layer A record-54 flame column", terrain_cards, 1, 2)
    contact(OUT / "terrain_2x.png", "Layer A record-54 flame column", terrain_cards, 2, 2)
    contact(OUT / "sprites_1x.png", "PC090OJ bank-$30 flame selectors", sprite_cards, 1, 3)
    contact(OUT / "sprites_2x.png", "PC090OJ bank-$30 flame selectors", sprite_cards, 2, 2)
    _, ids, ga, gb = locate_usage(audit, read(REGIONS))
    grids = ({i: label(k) for k, i in ids.items()}, ga, gb)
    fire_maps = read(OUT.parent / "first_sunset_overlap" / "result.json")["fire_source_to_cram_slot"]
    exterior = exterior_views(audit, grids, sunset, flame, fire_maps)
    pit = pit_views(grids, audit, baseline, flame, fire_maps, sprites["2/$08"])
    swatch()
    save(OUT / "result.json", {
        "status": "mockup_only_pending_visual_review", "options": palette_data,
        "approved_payload_sha256": {s: sha256(b).hexdigest() for s, b in originals.items()},
        "terrain_writer": flame["terrain"]["source_writer"],
        "terrain_highlight_ownership_by_scope": ownership,
        "sprite_ownership": "Bank-$30 source with trial-local highlight only. No final Genesis sprite CRAM slot assigned.",
        "sprite_unchanged_alternatives": sorted(sprites),
        "contrast_by_state": metrics,
        "exterior_context": exterior, "pit_composite": pit,
        "new_physical_encodings": 0, "additional_graphics_bytes": 0,
    })
    print("Verified 16 terrain patterns, 16 sprite alternatives, all flame states, and exclusive terrain L3:15 ownership.")
    print(metrics["initializer"], metrics["mode8_row_1"])
    print(exterior)


if __name__ == "__main__":
    main()
