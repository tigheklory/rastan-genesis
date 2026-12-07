#!/usr/bin/env python3
"""Extend the saved flame mockups toward white with original arcade comparisons."""
from hashlib import sha256

import numpy as np

from analyze_graphics import srgb_linear
from mockup_r3s1_flame_highlights import (
    APPROVED, SUNSET, Audit, PREVIOUS, REGIONS, approved_pattern_bytes, cells,
    contact, exterior_views, image, label, locate_usage, measure, owner_check,
    pit_views, read, rgb, save, sprite_frames, swatch, terrain_column,
)

OUT = SUNSET.parent / "white_hot_flame_trials"
OPTIONS = (("Baseline", 0x00EE), ("Option B", 0x04EE), ("Option C", 0x06EE),
           ("Option D", 0x08EE), ("Option E", 0x0AEE))
LABELS = ("Arcade", *(n for n, _ in OPTIONS))


def luminance(color):
    return sum(weight * srgb_linear(v) for weight, v in zip((0.2126, 0.7152, 0.0722), color))


def counts(indexed):
    return np.bincount(indexed.ravel(), minlength=16)


def weighted_luminance(histogram, colors):
    opaque = int(histogram[1:].sum())
    return sum(int(histogram[p]) * luminance(color) for p, color in colors.items() if p) / opaque


def comparison(raw_histogram, native_histogram, arcade, warm):
    assert raw_histogram[0] == native_histogram[0]
    assert raw_histogram.sum() == native_histogram.sum()
    original = weighted_luminance(raw_histogram, arcade)
    trial = {n: weighted_luminance(native_histogram, {1: rgb(warm), 2: rgb(word)})
             for n, word in OPTIONS}
    return {"opaque_pixels": int(raw_histogram[1:].sum()), "arcade_mean_Y": round(original, 6),
            "candidates": {n: {"mean_Y": round(y, 6), "difference_from_arcade_Y": round(y-original, 6)}
                           for n, y in trial.items()}}


def comparison_cards(audit, flame, assets):
    column = terrain_column(audit, flame, assets["terrain"])
    source_column = terrain_column(audit, flame, assets["terrain"], source=True)
    assert np.array_equal(column == 0, source_column == 0)
    terrain_cards, terrain_luminance = [], {}
    for key, label_, index in (
        ("initializer", "Initializer = arcade active 0 / held 0", 0),
        ("mode8_row_1", "Arcade active 1 / held 1", 2),
        ("mode8_row_2", "Arcade active 2 / held 2", 3),
    ):
        arcade = {p: entry["arcade_rgb8"] for p, entry in enumerate(flame["terrain"]["source_rows"][index]) if p}
        words = flame["terrain"]["candidate_trajectories"][key]["candidate_palette_words"]
        warm, old = map(lambda w: int(w, 16), words)
        assert old == OPTIONS[0][1]
        terrain_cards.append((label_, [image(source_column, arcade), *cells(column, warm, OPTIONS)]))
        terrain_luminance[key] = comparison(counts(source_column), counts(column), arcade, warm)

    source_frames = sprite_frames(flame, assets["sprite"], source=True)
    native_frames = sprite_frames(flame, assets["sprite"])
    arcade = {int(p): entry["arcade_rgb8"] for p, entry in flame["sprite"]["source_palette"].items()}
    warm, old = map(lambda w: int(w, 16), flame["sprite"]["candidate_palette_words"])
    assert (warm, old) == (0x006E, OPTIONS[0][1])
    sprite_cards, sprite_luminance = [], {}
    for frame, indexed in native_frames.items():
        raw = source_frames[frame]
        assert np.array_equal(indexed == 0, raw == 0)
        sprite_cards.append((f"Compositor {frame}", [image(raw, arcade), *cells(indexed, warm, OPTIONS)]))
        sprite_luminance[frame] = comparison(counts(raw), counts(indexed), arcade, warm)
    aggregate = comparison(sum(counts(x) for x in source_frames.values()),
                           sum(counts(x) for x in native_frames.values()), arcade, warm)
    return terrain_cards, sprite_cards, native_frames, terrain_luminance, sprite_luminance, aggregate


def main():
    audit = Audit()
    flame = read(APPROVED / "flame_candidate.json")
    sunset = read(SUNSET / "result.json")
    baseline = read(PREVIOUS / "result.json")
    assets = approved_pattern_bytes(flame)
    owners = owner_check(sunset, baseline)
    terrain_cards, sprite_cards, sprites, terrain_y, sprite_y, aggregate = comparison_cards(audit, flame, assets)
    OUT.mkdir(parents=True, exist_ok=True)
    for scale in (1, 2):
        contact(OUT / f"terrain_{scale}x.png", "Layer A flame column · corresponding arcade phases",
                terrain_cards, scale, 1, LABELS)
        contact(OUT / f"sprites_{scale}x.png", "PC090OJ flame sprites · original selector matches",
                sprite_cards, scale, 2 if scale == 1 else 1, LABELS)
    _, ids, ga, gb = locate_usage(audit, read(REGIONS))
    grids = ({i: label(k) for k, i in ids.items()}, ga, gb)
    fire_maps = read(OUT.parent / "first_sunset_overlap" / "result.json")["fire_source_to_cram_slot"]
    exterior = exterior_views(audit, grids, sunset, flame, fire_maps,
                              options=OPTIONS, output_dir=OUT, show_arcade=True)
    pit = pit_views(grids, audit, baseline, flame, fire_maps, sprites["2/$08"],
                    options=OPTIONS, output_dir=OUT, show_arcade=True)
    swatch(OPTIONS, OUT)
    save(OUT / "result.json", {
        "status": "mockup_only_pending_visual_selection",
        "options": {n: {"highlight": f"0x{w:04X}", "rgb8": rgb(w), "highlight_relative_Y": round(luminance(rgb(w)), 6),
                        "terrain_slot": "L3:15 in fire scopes", "sprite_slot": "local preview index 2"}
                    for n, w in OPTIONS},
        "luminance_method": "Linearized sRGB Rec.709 Y, opaque-pixel weighted. Sprite aggregate pools all 16 alternatives.",
        "terrain_luminance_by_arcade_phase": terrain_y,
        "sprite_luminance_by_selector": sprite_y,
        "sprite_luminance_all_selectors": aggregate,
        "warm_highlight_contrast": {"warm_006E": measure(0x006E, OPTIONS),
                                    "warm_008E": measure(0x008E, OPTIONS)},
        "approved_indexed_sha256": {s: sha256(data).hexdigest() for s, data in assets.items()},
        "approved_terrain_phase_values": flame["terrain"]["candidate_trajectories"],
        "approved_terrain_writer": flame["terrain"]["source_writer"],
        "terrain_ownership_check": owners,
        "unchanged_sprite_selectors": sorted(sprites),
        "final_sprite_cram_destination": None,
        "new_physical_encodings": 0, "additional_graphics_bytes": 0,
        "contextual_exterior": exterior, "illustrative_combined_pit": pit,
    })
    print("Terrain mean Y:", terrain_y)
    print("Sprite mean Y:", aggregate)
    print("Verified 16 sprite alternatives and L3:15 fire-only ownership.")


if __name__ == "__main__":
    main()
