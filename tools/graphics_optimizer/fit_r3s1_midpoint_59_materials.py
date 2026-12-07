#!/usr/bin/env python3
"""Fit coherent indexed late-exterior materials against the 0271 inventory."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from itertools import combinations

import numpy as np
from PIL import Image, ImageDraw

from analyze_graphics import rgb_from_arcade, rgb_from_genesis
from correct_r3s1_masonry import ordered_fit, pair_cost, word_cost
from extend_r3s1_midpoint_58_59 import BASELINE, CONSTRAINTS, REGIONS, indexed_roles, write_sheet
from reconcile_r3s1_midpoint_59 import (
    Audit, OUT as PRIOR, PRIOR as MID58, check_static, contrast, encode, lab, label,
    locate_usage, packed, pixel_uses, read, save, visible,
)
from mockup_r3s1_flame_highlights import APPROVED, approved_pattern_bytes
from solve_terrain_palette import CRAM_WORDS, hexword

OUT = PRIOR.parent / "midpoint_59_joint_materials"
EDGE = ("A/0438/007", "A/0439/007")
VIOLET = dict(zip("12345678", (1, 2, 3, 4, 5, 6, 8, 7)))
GREEN = {"9", "10", "11", "12", "13", "14", "15"}


def sources(tiles):
    result = {}
    for tile in tiles.values():
        for p, word in tile["arcade_by_pen"].items():
            assert result.setdefault(p, int(word, 16)) == int(word, 16)
    return result


def assignments(tiles, slots, line):
    return {name: {"line": line, "pen_to_index": {p: slots[p] for p in tile["arcade_by_pen"]} |
                   ({"0": 0} if tile["transparent_pen"] is not None else {})}
            for name, tile in tiles.items()}


def luma(word, genesis):
    return lab(word, genesis)[0]


def green_word(word):
    r, g, b = rgb_from_genesis(word)
    return g > max(r, b)


def adjacency(tiles):
    return Counter(frozenset(pair) for t in tiles.values() for pair in combinations(t["arcade_by_pen"], 2))


def fit_edge(tiles, palettes):
    """Fit the two mixed edge patterns on L0 without a false green shade."""
    raw = sources(tiles)
    words = list(map(lambda w: int(w, 16), palettes["0"]))
    options = {}
    for p in raw:
        slots = (1, 2, 3, 5, 6, 8, 10) if p in "5678" else (5, 6, 7, 8, 9, 10, 11)
        options[p] = [(i, words[i]) for i in slots]
    result = ordered_fit(raw, options)
    mapped = assignments(tiles, {p: i for p, (i, _) in result.items()}, 0)
    return mapped, contrast(tiles, mapped, palettes)


def fit_pinned(tiles, palette):
    """Keep 0271's violet role map. Search two green words and shade substitutes."""
    raw, edges = sources(tiles), adjacency(tiles)
    words = list(map(lambda w: int(w, 16), palette))
    green_options = {p: sorted((w for w in CRAM_WORDS if green_word(w)),
                               key=lambda w: (word_cost(raw[p], w), w))[:4] for p in GREEN}
    selected = sorted({w for ws in green_options.values() for w in ws})
    fits = []
    for low, high in combinations(selected, 2):
        active = words[:14] + [low, high]
        states = [(0, 0, 0.0, VIOLET.copy())]
        for p in sorted(GREEN, key=lambda p: luma(raw[p], False)):
            next_states = []
            for collision, inversion, score, slots in states:
                for i in (*range(1, 9), 14, 15):
                    target = active[i]
                    connected = [(q, edges[frozenset((p, q))]) for q in slots if frozenset((p, q)) in edges]
                    repeats = sum(n for q, n in connected if target == active[slots[q]])
                    reversals = sum(n for q, n in connected if
                                    abs(delta := luma(raw[p], False)-luma(raw[q], False)) >= 3 and
                                    delta * (luma(target, True)-luma(active[slots[q]], True)) <= 0)
                    error = word_cost(raw[p], target) + sum(
                        pair_cost(raw[p], raw[q], target, active[slots[q]]) for q, _ in connected
                    ) / max(1, len(connected))
                    next_states.append((collision+repeats, inversion+reversals, score+error, slots | {p:i}))
            states = sorted(next_states, key=lambda item: item[:3])[:24]
        best = states[0]
        fits.append((*best[:3], low, high, best[3]))
    collisions, inversions, score, low, high, slots = min(fits, key=lambda item: item[:5])
    return slots, [*palette[:14], hexword(low), hexword(high)], {
        "bounded_palette_pairs": len(fits), "clear_inversions_in_search": inversions,
        "cooccurring_equal_colors": collisions, "score": score,
        "green_roles_using_purple_words": sorted(p for p in GREEN if slots[p] < 14),
    }


def fit_joint(tiles, palette):
    """Use the two edge tiles' five L3 slots and the two retired fire entries."""
    raw, edges = sources(tiles), adjacency(tiles)
    # Pens 13/14 are neighboring highlights and never coexist on any one tile.
    assert frozenset(("13", "14")) not in edges
    slot = VIOLET | {"6": 13, "15": 9, "9": 10, "10": 11, "11": 12, "12": 14,
                     "13": 15, "14": 15}
    candidates = {}
    for p in ("6", "15", "9", "10", "11", "12", "13"):
        is_green = p in GREEN
        options = [w for w in CRAM_WORDS if w and
                   (green_word(w) if is_green else (
                       rgb_from_genesis(w)[2] >= rgb_from_genesis(w)[0] > rgb_from_genesis(w)[1]))]
        candidates[p] = sorted(options, key=lambda w: (
            word_cost(raw[p], w) + (word_cost(raw["14"], w) if p == "13" else 0), w))[:18]
    fixed = {p: int(palette[i], 16) for p, i in VIOLET.items() if p != "6"}
    states = [(0.0, fixed)]
    for p in candidates:
        pens = (p, "14") if p == "13" else (p,)
        updated = []
        for score, chosen in states:
            for w in candidates[p]:
                pairs = [(a, b) for a in pens for b in chosen if frozenset((a,b)) in edges]
                if any(chosen[b] == w or (
                        abs(delta := luma(raw[a], False)-luma(raw[b], False)) >= 3 and
                        delta * (luma(w, True)-luma(chosen[b], True)) <= 0) for a, b in pairs):
                    continue
                error = sum(word_cost(raw[a], w) for a in pens)
                error += sum(pair_cost(raw[a], raw[b], w, chosen[b]) for a, b in pairs) / max(1, len(pairs))
                updated.append((score + error, chosen | {a:w for a in pens}))
        if not updated:
            raise ValueError(f"no joint option after source pen {p}")
        states = sorted(updated, key=lambda item: item[0])[:180]
    _, choice = states[0]
    words = palette.copy()
    for p, i in slot.items():
        words[i] = hexword(choice[p])
    return slot, words


def fit_bank1a(tiles, palettes):
    raw = sources(tiles)
    options = [(i, int(w, 16)) for i, w in enumerate(palettes["2"]) if i]
    choice = ordered_fit(raw, {p: options for p in raw})
    mapped = assignments(tiles, {p: i for p, (i, _) in choice.items()}, 2)
    return mapped, contrast(tiles, mapped, palettes)


def encoded_payload(audit, code, mapping):
    source = audit.patterns[code]
    result = encode(source, mapping)
    assert np.array_equal(source == 0, result == 0)
    return packed(result)


def adopted_payloads(audit, old, known):
    references = {}
    for t in read(CONSTRAINTS)["uses"].values():
        if t.get("layer") == "A":
            references.setdefault(t["native_indexed_8x8_sha256"], t["arcade_tile_code"])
    blobs = set(known)
    for source_hash, mapping in read(BASELINE / "index_trial.json")["physical_mappings"].items():
        if source_hash in references:
            data = encoded_payload(audit, references[source_hash], mapping)
            blobs.add(sha256(data).hexdigest())
    for name, mapping in old.items():
        if name.startswith("A/"):
            data = encoded_payload(audit, int(name.split("/")[1], 16), mapping["pen_to_index"])
            blobs.add(sha256(data).hexdigest())
    return blobs


def save_variants(audit, changes, known, filename):
    payloads, manifest = {}, {}
    for name, ass in changes.items():
        data = encoded_payload(audit, int(name.split("/")[1], 16), ass["pen_to_index"])
        digest = sha256(data).hexdigest()
        if digest not in known:
            payloads[digest] = data
        manifest[name] = digest
    ordered = sorted(payloads)
    (OUT / filename).write_bytes(b"".join(payloads[k] for k in ordered))
    return {"use_to_payload_sha256": manifest, "new_payload_offsets": {k: 32*i for i, k in enumerate(ordered)},
            "new_patterns": len(ordered), "new_bytes": 32*len(ordered)}


def render(audit, grids, camera, palettes, mapping):
    a, b, ax, ay, bx, by = visible(audit, camera)
    names, uses = pixel_uses(audit, grids, camera, a, ax, ay, bx, by)
    entries = np.where(a != 0, a, b)
    arcade, genesis = (np.zeros((*a.shape, 3), np.uint8) for _ in range(2))
    for k in np.unique(entries):
        word = audit.color(int(k), "base", camera["bank9_row"])["arcade_xbgr555"]
        arcade[entries == k] = rgb_from_arcade(int(word, 16))
    for use in np.unique(uses):
        mask = uses == use
        ass = mapping.get(names[int(use)])
        if ass is None:
            genesis[mask] = (236, 28, 165)
            continue
        ramp = [int(w,16) for w in palettes[str(ass["line"])]]
        lut = np.array([rgb_from_genesis(ramp[ass["pen_to_index"].get(str(p), 0)])
                        for p in range(16)], np.uint8)
        genesis[mask] = lut[entries[mask] & 15]
    return arcade, genesis


def draw_atlas(audit, tiles, palette_pinned, pinned, palette_joint, joint, filename, title, zoom):
    # Include every decoded pattern. Each cell has the three index-identical source poses.
    scale = zoom
    columns = 8
    width, height = 72*zoom, 53*zoom
    rows = (len(tiles) + columns - 1) // columns
    sheet = Image.new("RGB", (columns*width, rows*height + 48*zoom), "#161e27")
    draw = ImageDraw.Draw(sheet)
    draw.text((10, 7), title + " · Arcade / Pinned diagnostic / Joint alternative", fill="white")
    for k, (name, tile) in enumerate(sorted(tiles.items())):
        y, x = 45*zoom + (k//columns)*height, 7*zoom + (k%columns)*width
        code = int(name.split("/")[1], 16)
        draw.text((x, y), f"${code:04X}", fill="white")
        raw = audit.patterns[code]
        colors = {int(p): rgb_from_arcade(int(w, 16)) for p, w in tile["arcade_by_pen"].items()}
        ramps = [colors]
        for words, model in ((palette_pinned, pinned), (palette_joint, joint)):
            ass = model[name]
            line = words[str(ass["line"])]
            ramps.append({int(p): rgb_from_genesis(int(line[i], 16))
                          for p, i in ass["pen_to_index"].items() if p != "0"})
        for j, ramp in enumerate(ramps):
            pixels = np.full((*raw.shape, 3), 31, np.uint8)
            for p, rgb in ramp.items():
                pixels[raw == p] = rgb
            tile_image = Image.fromarray(pixels).resize((8*scale, 8*scale), Image.Resampling.NEAREST)
            sheet.paste(tile_image, (x + j*19*zoom, y + 20*zoom))
    sheet.save(OUT / filename)


def draw_swatches(palette_before, pinned, joint):
    sheet = Image.new("RGB", (1090, 185), "#161e27")
    draw = ImageDraw.Draw(sheet)
    for row, (name, palette) in enumerate((("0271 L3", palette_before), ("Pinned diagnostic", pinned),
                                            ("Joint alternative", joint))):
        y = 15 + row*55
        draw.text((10, y + 7), name, fill="white")
        for i, word in enumerate(palette):
            x = 128 + i*59
            changed = word != palette_before[i]
            draw.rectangle((x, y, x+51, y+22), fill=tuple(rgb_from_genesis(int(word,16))),
                           outline="#FEDE8A" if changed else "#ABB5C3", width=2)
            draw.text((x, y+25), f"{i:X} {word[2:]}", fill="#FEDE8A" if changed else "white")
    sheet.save(OUT / "L3_swatches.png")


def check_preceding_artifacts():
    """Reuse the checked earlier valuations and verify their adopted payload identity."""
    flame_path = MID58 / "adopted_flames.json"
    flame = read(flame_path)
    payloads = approved_pattern_bytes(read(APPROVED / "flame_candidate.json"))
    assert {key: sha256(data).hexdigest() for key, data in payloads.items()} == flame["approved_indexed_payload_sha256"]
    for name in flame["ownership_checks"]:
        model = flame["configurations"][name]
        assert model["palettes"]["3"][15] == "0x0AEE"
        assert model["animated_destinations"]["3/14"]["active_words"] == ["0x006E", "0x008E", "0x008E"]
    for name in ("waterfall", "51_52", "52_53_qualified"):
        model = flame["untouched_earlier_configurations"][name]
        assert {"3/14", "3/15"} <= model["animated_destinations"].keys()
    preceding = read(OUT.parent / "midpoint_57_58" / "result.json")
    assert all(result["status"] == "accepted" for result in preceding["checker_by_sunset_row"].values())
    return {"earlier_fire_configurations": sorted(flame["ownership_checks"]),
            "waterfall_configurations": ["waterfall", "51_52", "52_53_qualified"],
            "approved_fire_payloads": flame["approved_indexed_payload_sha256"],
            "flame_configuration_sha256": sha256(flame_path.read_bytes()).hexdigest(),
            "preceding_checked_frontiers": preceding["checked_through_publication"]}


def main():
    audit = Audit()
    previous = read(PRIOR / "result.json")
    inventory = read(PRIOR / "inventory.json")
    oldpal = previous["palettes_by_sunset_row"]["6"]
    stable = previous["retained_assignments"]
    tiles = inventory["terrain"]
    material = {b: {n:t for n,t in tiles.items() if t["source_palette_bank"] == b and t["arcade_by_pen"]}
                for b in (8, 26)}
    assert [len(t) for t in material.values()] == [59, 16]
    OUT.mkdir(parents=True, exist_ok=True)
    save(OUT / "requirements.json", {
        "source_inventory_sha256": sha256((PRIOR / "inventory.json").read_bytes()).hexdigest(),
        "material_uses": material, "two_mixed_bank07_edge_uses": {n: tiles[n] for n in EDGE},
        "frontiers": {s: [samples[0]["publication"], samples[-1]["publication"]]
                      for s, samples in inventory["frontiers"].items()},
        "retained_owner_evidence": inventory["mode8_retirement"], "additional_B_events": inventory["B_row6_nonsteady_events"],
    })
    edge, edge_check = fit_edge({n: tiles[n] for n in EDGE}, oldpal)
    warm, warm_check = fit_bank1a(material[26], oldpal)
    joint_roles, joint_words = fit_joint(material[8], oldpal["3"])
    joint_pal = oldpal | {"3": joint_words}
    joint = assignments(material[8], joint_roles, 3) | warm | edge
    print("Joint ramp found:", joint_words, flush=True)

    adopted = read(MID58 / "result.json")
    background = read(MID58 / "requirements.json")["background_bank09_union"]
    bg, _, _, _ = indexed_roles(background, adopted["adopted_interval_configurations"]["6"])
    assert oldpal["2"] == adopted["adopted_interval_configurations"]["6"]["palettes"]["2"]
    assert all(not transitions for path in inventory["B_row6_nonsteady_events"].values()
               for transitions in path.values())
    retained_supports = ("0", "2")
    assert all(joint_pal[line] == oldpal[line] for line in retained_supports)
    assert all(joint_pal["3"][i] == oldpal["3"][i] for i in range(9))
    replaced = {f"3/{i}" for i, (old,w) in enumerate(zip(oldpal["3"], joint_words)) if old != w}
    for path in inventory["frontiers"].values():
        for sample in path:
            assert all(set(sample["retained_slots"].get(slot, ())) <= set(EDGE) for slot in replaced)
    mixed = {n for n,a in stable.items() if a["line"] == 3 and
             any(i >= 9 for i in a["pen_to_index"].values())}
    # Outgoing 9–13 consumers qualify only before 0270's validated staging.
    # The two existing mixed tiles are the only late 9–13 consumers.
    assert mixed <= set(EDGE)
    verified = check_static(tiles, stable | joint, joint_pal)
    assert all(c["status"] == "accepted" for c in verified.values())
    joint_metrics = contrast(material[8], {n: joint[n] for n in material[8]}, joint_pal)
    assert joint_metrics["clear_order_inversions"] == warm_check["clear_order_inversions"] == 0
    assert edge_check["clear_order_inversions"] == 0
    prior_spaces = read(BASELINE / "index_trial.json")["physical_mappings"]
    boundaries = read(OUT.parent / "midpoint_51_52_requirements.json")["shared_pattern_pens_to_keep_separate"]
    assert len(boundaries) == 64
    assert all(prior_spaces[h][p] != prior_spaces[h][q] for h, pairs in boundaries.items() for p,q in pairs)
    previous_cliff = adopted["graphics_payload"]
    preceding_exterior = read(OUT.parent / "preferred_exterior_l0" / "indexed_mappings.json")["payload_byte_offset"]
    retained_payloads = adopted_payloads(audit, {n:a for n,a in stable.items() if n not in EDGE}, preceding_exterior)
    retained_payloads.update(digest for n, digest in previous_cliff["source_use_to_digest"].items() if n not in EDGE)
    removed = {previous_cliff["source_use_to_digest"][n] for n in EDGE} - retained_payloads
    known = retained_payloads | set(previous_cliff["new_payload_offsets"])
    joint_files = save_variants(audit, joint, known, "joint_additional_4bpp.bin")
    removed.difference_update(joint_files["use_to_payload_sha256"].values())
    joint_files["superseded_0270_payloads"] = sorted(removed)
    joint_files["net_patterns"] = joint_files["new_patterns"] - len(removed)
    joint_files["net_bytes"] = 32 * joint_files["net_patterns"]
    first_static_consumers = {}
    for seed, path in inventory["frontiers"].items():
        first_static_consumers[seed] = {
            i: next(sample["publication"] for sample in path if any(
                i in joint[n]["pen_to_index"].values() for n in sample["incoming_by_bank"]["8"]))
            for i in (14, 15)
        }
    save(OUT / "joint.json", {
        "status": "offline_candidate_visual_review",
        "palettes": joint_pal, "assignment_delta": joint, "L3_changes_from_0270": {
            k: {"prior": oldpal["3"][k], "candidate": w} for k,w in enumerate(joint_words) if oldpal["3"][k] != w},
        "checker": verified, "shade_order": {"bank08": joint_metrics, "bank1a": warm_check, "edge": edge_check},
        "background_proof": previous["retained_and_sunset_checks"]["6"]["bank_09_B"],
        "all_64_shared_separations": True, "payload": joint_files,
        "preceding_preservation": check_preceding_artifacts(),
        "first_covered_after_prior_baseline": {s:v[1]["publication"] for s,v in inventory["frontiers"].items()},
        "checked_through": {s:v[-1]["publication"] for s,v in inventory["frontiers"].items()},
        "staging": {"L3_9_to_13_and_edge": adopted["L3_geographic_staging"]["stage_by"],
                    "L3_14_and_15": {
                        "stage_by": adopted["L3_geographic_staging"]["stage_by"],
                        "first_indexed_consumers": first_static_consumers,
                        "owner_gate": {"fire_residency": "preserve existing remapped fire writes",
                                       "late_static_residency": "mode-8 writes cannot target L3:14",
                                       "checkpoint": "install seeded ownership before allowing palette publication"},
                    },
                    "old_owners_14_15": "approved earlier fire / waterfall preserved in earlier configuration data",
                    "checkpoint": "select geography and arcade sky state at initialization; stage before display",
                    "fire_lease": "no eligible bank-16 terrain under retreat; revoke only the physical L3:14 destination lease, preserve arcade mode, clock and held state",
                    "atomicity": "publish static CRAM and new terrain owner together, exclude stale pending fire lane from new owner commit"},
    })
    print("Joint independent depth, contrast and variants saved.", flush=True)

    pinned_roles, pinned_words, pinned_search = fit_pinned(material[8], oldpal["3"])
    pinned = assignments(material[8], pinned_roles, 3) | warm
    pinned_pal = oldpal | {"3": pinned_words}
    pinned_check = check_static(tiles, stable | pinned, pinned_pal)
    pinned_files = save_variants(audit, pinned, known, "pinned_diagnostic_4bpp.bin")
    save(OUT / "pinned.json", {
        "status": "rejected_visual_diagnostic", "palettes": pinned_pal, "assignment_delta": pinned,
        "checker": pinned_check, "bank08_shade_order": contrast(material[8],
                    {n:pinned[n] for n in material[8]}, pinned_pal),
        "pinned_search": pinned_search, "payload": pinned_files,
        "L3_changes_from_0270": {k:{"prior":oldpal["3"][k], "candidate":w}
                                 for k,w in enumerate(pinned_words) if oldpal["3"][k] != w},
    })
    print("Pinned diagnostic saved:", pinned_search, flush=True)

    _, ids, ga, gb = locate_usage(audit, read(REGIONS))
    grids = ({i: label(k) for k, i in ids.items()}, ga, gb)
    cameras = read(PRIOR / "preview_witnesses.json")
    preview_rows = {}
    for key, stem in (("first_bank08.png", "first_exposure"), ("bank08_bank1a_overlap.png", "material_overlap"),
                      ("midpoint59_partial.png", "midpoint59")):
        camera = cameras[key]["pose"]
        if stem == "material_overlap":
            # Choose the same x and a lower shared view to include ground below the green seam.
            camera = {**camera, "a_scroll": [camera["a_scroll"][0], 248],
                      "b_scroll": [camera["b_scroll"][0], 248]}
        original, simulated = render(audit, grids, camera, joint_pal, bg | stable | joint)
        _, pinned_view = render(audit, grids, camera, pinned_pal, bg | stable | pinned)
        a, _, ax, ay, bx, by = visible(audit, camera)
        names, uses = pixel_uses(audit, grids, camera, a, ax, ay, bx, by)
        changed = np.any(pinned_view != simulated, axis=2)
        allowed = [k for k, n in names.items() if n in joint]
        assert not np.any(changed & ~np.isin(uses, allowed))
        preview_rows[stem] = {"pose": camera, "visible_changed_edge_pixels": sum(
            int(np.count_nonzero(changed & (uses == k))) for k, n in names.items() if n in EDGE
        )}
        panels = [("Original arcade", "Matched source terrain", original),
                  ("Genesis · pinned cliff", "Rejected diagnostic", pinned_view),
                  ("Genesis · joint materials", "Offline candidate · visual review", simulated)]
        for zoom in (1, 2):
            write_sheet(OUT / f"{stem}_{zoom}x.png", panels, stem.replace("_", " ").title(), camera, zoom)
    save(OUT / "preview_witnesses.json", preview_rows)
    for bank, name in ((8, "bank08"), (26, "bank1a")):
        for zoom in (1, 2):
            draw_atlas(audit, material[bank], pinned_pal, pinned, joint_pal, joint,
                       f"{name}_atlas_{zoom}x.png", f"Bank ${bank:02X} materials", zoom)
    for zoom in (1, 2):
        draw_atlas(audit, {n:tiles[n] for n in EDGE}, oldpal, stable, joint_pal, joint,
                   f"mixed_bank07_edges_{zoom}x.png", "Two mixed cliff / ground patterns", zoom)
    draw_swatches(oldpal["3"], pinned_words, joint_words)


if __name__ == "__main__":
    main()
