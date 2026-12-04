#!/usr/bin/env python3
"""Compare fixed Test 2.0 subsets against the saved 0260 terrain witnesses."""
from collections import defaultdict
from math import sqrt

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from correct_r3s1_masonry import log_light, pair_cost, word_cost
from evaluate_r3s1_l0_sharing import CONSTRAINTS, OUT as BASE, PRECEDING, candidate_releases, inventory, mappings_for, palette
from extend_r3s1_midpoint_52_53 import progression
from fit_r3s1_exterior_sunset import (
    Audit, FIRST, REGIONS, label, locate_usage, pixel_uses, pose, read, rgb_from_genesis, save, visible,
)

OUT = BASE.parent / "constrained_l0_terrain_trials"
NEUTRALS = (1, 2, 3, 4)
BROWN = (*NEUTRALS, 10)
GREENS = (*NEUTRALS, 13, 14, 15)
WARM = (*NEUTRALS, 8, 9, 10)
NEUTRAL_TRIALS = (("Neutrals", NEUTRALS), ("Neutrals + brown", BROWN))


def color_fit(population, words, subset):
    """Keep one map per raw source color and allow adjacent tones to merge."""
    members = defaultdict(set)
    for tile in population.values():
        for word in tile["arcade_by_pen"].values():
            members[int(word, 16)].add(tile["indexed_pattern"])
    sources = sorted(members, key=lambda raw: (log_light(raw, False), raw))
    weights = {raw: sqrt(len(members[raw])) for raw in sources}
    total_weight = sum(weights.values())
    target = {i: int(words[i], 16) for i in subset}
    ordered = sorted(target, key=lambda i: (log_light(target[i], True), i))
    ranks = {i: rank for rank, i in enumerate(ordered)}
    beam = [(0.0, ())]
    for n, source in enumerate(sources):
        proposals = []
        for score, slots in beam:
            for i in ordered:
                if (source == 0 and i != 1) or (slots and ranks[i] < ranks[slots[-1]]):
                    continue
                contrast = sum(weights[before] * pair_cost(source, before, target[i], target[j])
                               for before, j in zip(sources, slots))
                penalty = word_cost(source, target[i]) + 2 * contrast / total_weight
                proposals.append((score + weights[source] * penalty, (*slots, i)))
        beam = sorted(proposals)[:160]
    return dict(zip(sources, beam[0][1]))


def apply_remap(entries, uses, names, baseline, scope, mappings, words):
    result = baseline.copy()
    used = set()
    changed = np.zeros(entries.shape, dtype=bool)
    rgb = np.array([rgb_from_genesis(int(w, 16)) for w in words], np.uint8)
    for value in np.unique(uses):
        name = names[int(value)]
        if (scope, name) not in mappings:
            continue
        mask = uses == value
        source_pens = entries[mask] & 15
        mapping = mappings[scope, name]
        lut = np.array([mapping.get(str(i), 0) for i in range(16)], np.uint8)
        indices = lut[source_pens]
        assert np.all(indices != 0)
        result[mask] = rgb[indices]
        changed |= mask
        used.update(int(i) for i in np.unique(indices))
    assert changed.any()
    assert np.array_equal(result[~changed], baseline[~changed])
    assert np.array_equal(result[entries >> 4 == 22], baseline[entries >> 4 == 22])
    return result, sorted(used), int(changed.sum())


def write_sheet(destination, panels, title, camera, zoom):
    cols = 2 if len(panels) == 4 else 3
    pad, gap = 12 * zoom, 8 * zoom
    width, height = 320 * zoom, 240 * zoom
    header, band = 52 * zoom, 52 * zoom
    rows = (len(panels) + cols - 1) // cols
    sheet = Image.new("RGB", (2 * pad + cols * width + (cols - 1) * gap,
                               header + rows * (height + band + gap)), "#151d28")
    draw = ImageDraw.Draw(sheet)
    title_font = ImageFont.truetype("DejaVuSans-Bold.ttf", 17 * zoom)
    panel_font = ImageFont.truetype("DejaVuSans-Bold.ttf", 12 * zoom)
    small_font = ImageFont.truetype("DejaVuSans.ttf", 11 * zoom)
    draw.text((pad, 7 * zoom), title, font=title_font, fill="#f0f4f8")
    x, y = camera["a_scroll"]
    draw.text((pad, 30 * zoom), f"Live cursor {camera['live_cursor']}  ·  Camera {x}, {y}  ·  {zoom}×",
              font=small_font, fill="#b5c4d9")
    for i, (name, description, pixels) in enumerate(panels):
        row, col = divmod(i, cols)
        x = pad + col * (width + gap)
        y = header + row * (height + band + gap)
        draw.rectangle((x, y, x + width - 1, y + band), fill="#202c3b")
        draw.text((x + 8 * zoom, y + 7 * zoom), name, font=panel_font, fill="#ffffff")
        draw.text((x + 8 * zoom, y + 28 * zoom), description, font=small_font, fill="#c5d2e2")
        view = Image.fromarray(pixels).resize((width, height), Image.Resampling.NEAREST)
        sheet.paste(view, (x, y + band))
    sheet.save(destination)


def ownership(scopes, corpus, selected, shared):
    """Compare proposed indexed encodings with all currently modeled aliases."""
    live = defaultdict(set)
    hashes = {corpus[name]["native_indexed_8x8_sha256"] for _, name in selected}
    for scope, config in scopes.items():
        for name, assignment in config["assignments"].items():
            tile = corpus.get(name)
            if tile and tile["native_indexed_8x8_sha256"] in hashes:
                mapping = selected.get((scope, name), assignment["pen_to_index"])
                live[tile["native_indexed_8x8_sha256"]].add(tuple(sorted(mapping.items())))
    return {
        "hashes_with_conflicting_encodings": sorted(h for h, variants in live.items() if len(variants) > 1),
        "shared_rock_hashes_with_collapsed_required_pens": sorted(
            h for h in live.keys() & shared.keys()
            if any(m.get(a) == m.get(b) for m in map(dict, live[h]) for a, b in shared[h])
        ),
    }


def trial_data(population, mappings, entries, uses, names, previous, scope, words, scopes, corpus, shared):
    image, used, changed = apply_remap(entries, uses, names, previous, scope, mappings, words)
    potential, residual = candidate_releases(scopes, mappings, corpus)
    return image, {
        "visible_L0_indices": used,
        "visible_L0_colors": len(used),
        "visible_trial_pixels": changed,
        "whole_group_L0_indices": sorted({index for mapping in mappings.values() for index in mapping.values()} - {0}),
        "physical_hashes_tested": len({tile["indexed_pattern"] for tile in population.values()}),
        "source_colors_asset_group": len({w for tile in population.values() for w in tile["arcade_by_pen"].values()}),
        "potential_L2_L3_slots_if_all_trial_consumers_move": {s: v for s, v in potential.items() if v},
        "remaining_consumers": {s: v for s, v in residual.items() if v},
        "verified_recovered_slots": [],
        **ownership(scopes, corpus, mappings, shared),
    }


def main():
    audit = Audit()
    reference = read(BASE / "result.json")
    words, _ = palette()
    assert words == reference["effective_L0"]
    corpus = read(CONSTRAINTS)["uses"]
    shared = read(PRECEDING.parent / "midpoint_51_52_requirements.json")["shared_pattern_pens_to_keep_separate"]
    assert len(shared) == 64
    scopes, groups, _ = inventory(audit, read(PRECEDING / "result.json"), corpus)
    _, ids, ga, gb = locate_usage(audit, read(REGIONS))
    grids = ({i: label(k) for k, i in ids.items()}, ga, gb)
    rows = {r[1]: r for r in progression(audit.maincpu, FIRST)}
    cases = (
        ("masonry", "Green masonry", "53_54", ("A/01", "A/02", "A/03", "A/04"),
         (("Neutrals", NEUTRALS), ("Neutrals + greens", GREENS),
          ("Neutrals + greens + brown", (*BROWN, 13, 14, 15)), ("Warm stone", WARM))),
        ("cave_ground", "Cave ground", "entry-46", ("A/06", "A/0B"), NEUTRAL_TRIALS),
        ("waterfall_platform", "Waterfall entrance · static platforms", "51_52",
         ("A/05", "A/1B", "A/1C", "A/1D"), NEUTRAL_TRIALS),
        ("exterior_ground", "Exterior ground", "exterior_4", ("A/07",),
         (("Muted warm", WARM), ("Warm without bright red or yellow", (*NEUTRALS, 5, 6, 8, 9, 10, 11)))),
    )
    OUT.mkdir(parents=True, exist_ok=True)
    studies = {}
    for stem, title, scope, banks, subsets in cases:
        path = f"{stem}_l0_comparison.png"
        camera = reference["preview_poses"][path]["pose"]
        x, y = camera["a_scroll"]
        assert camera == pose(audit, FIRST, rows[x], y)
        # The prior sheet supplies the exact matched references at these poses.
        with Image.open(BASE / path) as prior:
            original, previous, old_trial = [np.array(prior.crop((i*640, 50, (i+1)*640, 530)))[::2, ::2]
                                             for i in range(3)]
        a, b, ax, ay, bx, by = visible(audit, camera)
        entries = np.where(a != 0, a, b)
        names, uses = pixel_uses(audit, grids, camera, a, ax, ay, bx, by)
        panels = [("Original arcade", "Source terrain", original),
                  ("Genesis · 0258 candidate", "Progressive terrain palette", previous)]
        population = {key: t for bank in banks for key, t in groups[bank].items()}
        trials = {}
        for name, subset in subsets:
            colors = color_fit(population, words, subset)
            mappings = {}
            for key, tile in population.items():
                remap = {p: colors[int(w, 16)] for p, w in tile["arcade_by_pen"].items()}
                if tile["transparent_pen"] is not None:
                    remap[str(tile["transparent_pen"])] = 0
                mappings[key] = remap
            image, data = trial_data(population, mappings, entries, uses, names, previous,
                                     scope, words, scopes, corpus, shared)
            trials[name] = {
                **data, "allowed_L0_indices": subset,
                "source_arcade_word_to_L0": {f"0x{word:04X}": index for word, index in colors.items()},
                "source_pen_to_L0_by_scope_use": {f"{s}:{n}": m for (s, n), m in mappings.items()},
            }
            selection = ", ".join(map(str, subset))
            panels.append((name, f"L0 {selection}  ·  {data['visible_L0_colors']} used", image))
        if stem == "exterior_ground":
            old = reference["static_groups"]["A/07"]["coherent_reindex_trial"]["source_pen_to_L0"]
            mappings = mappings_for(population, old)
            image, data = trial_data(population, mappings, entries, uses, names, previous,
                                     scope, words, scopes, corpus, shared)
            assert np.array_equal(image, old_trial)
            trials["0260 unrestricted"] = {
                **data, "allowed_L0_indices": list(range(1, 16)), "source_pen_to_L0": old,
            }
            panels.append(("0260 unrestricted", f"L0 1–15  ·  {data['visible_L0_colors']} used", old_trial))
        if stem == "masonry":
            assert np.any(entries >> 4 == 22)
        studies[stem] = {"scope": scope, "pose": camera, "artwork_banks": banks, "trials": trials}
        for zoom in (1, 2):
            write_sheet(OUT / f"{stem}_{zoom}x.png", panels, title, camera, zoom)
        print(title, {name: row["visible_L0_colors"] for name, row in trials.items()})
    save(OUT / "result.json", {
        "effective_L0": words,
        "baseline": "0258 ordinary-path candidate through midpoint 56, same offline witnesses as 0260",
        "mapping": "monotonic direct source-color mapping per artwork group, with optional shade merging",
        "cases": studies,
    })


if __name__ == "__main__":
    main()
