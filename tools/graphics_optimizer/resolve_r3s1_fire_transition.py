#!/usr/bin/env python3
"""Verify a shared terrain encoding across the R3-S1 firepit transition."""
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256

import numpy as np
from PIL import Image, ImageDraw

from check_terrain_palette import check_progressive, check_trajectory
from audit_r3s1_midpoint_53_54 import CAVE, FIRST, REGIONS, cases
from audit_r3s1_combined import DISPLAY_Y
from build_r3s1_color_atlas import flips, sprite_tile
from correct_r3s1_masonry import changed_words, ordered_fit
from extend_r3s1_midpoint_52_53 import pixel_uses, pose, progression, visible
from optimize_r3s1_cave_waterfall import OUTPUT as JOINT
from optimize_r3s1_flames import ENTITY, MODE8
from pack_r3s1_midpoint_53_54_fire import (
    Audit, CONSTRAINTS, FIRE, MASONRY, MID_51, MID_52, OUT as LOCAL, REQ, WATER,
    animation_fixture, contrast, label, locate_usage, occupied, read, rgb_from_arcade,
    rgb_from_genesis, save, scope,
)

OUT = LOCAL.parent / "midpoint_53_54_fire_transition"


def earlier_models(approved, joint, cave, waterfall, req51, req52):
    models = {}
    for name, fixture in cave["configurations"].items():
        models[name] = (fixture, joint["cave"]["configurations"][name])
    models["regression"] = (cave["regression"], joint["cave"]["regression"])
    models["waterfall"] = (waterfall, joint["waterfall"])
    for key, source, consumers in (
        ("51_52", req51, "original_trajectory_consumers"),
        ("52_53_qualified", req52, "waterfall_consumers"),
    ):
        model = approved["models"][key]
        models[key] = ({
            "tiles": {n: source["tiles"][n] for n in model["assignments"]},
            "trajectory_consumers": source[consumers],
        }, model)
    return models


def reserve_shadow_slot(models, shared, aliases):
    """Free L3:1 without repainting approved masonry or changing L2 words."""
    owners = defaultdict(set)
    dark, bank6 = set(), set()
    for name, (fixture, model) in models.items():
        for n, assignment in model["assignments"].items():
            tile = fixture["tiles"][n]
            digest = tile["indexed_pattern"]
            owners[digest].add(assignment["line"])
            slots = set(assignment["pen_to_index"].values())
            if assignment["line"] == 3 and 1 in slots:
                assert {w for p, w in tile["arcade_by_pen"].items()
                        if assignment["pen_to_index"][p] == 1} == {"0x1044"}
                dark.add(digest)
            if name not in ("51_52", "52_53_qualified") and assignment["line"] == 3 and 3 in slots:
                assert tile["source_palette_bank"] == 6
                bank6.add(digest)
    assert not (dark & bank6 or (dark | bank6) & aliases)
    assert all(owners[h] == {3} for h in dark | bank6 | aliases)
    assert not (dark | bank6 | aliases) & shared.keys()
    colors = {}
    for fixture, model in models.values():
        for n in model["assignments"]:
            tile = fixture["tiles"][n]
            if tile["indexed_pattern"] in bank6:
                for p, w in tile["arcade_by_pen"].items():
                    assert colors.setdefault(p, int(w, 16)) == int(w, 16)
    l2 = models["waterfall"][1]["palettes"]["2"]
    generator = [(i, int(w, 16)) for i, w in enumerate(l2) if i]
    moved = ordered_fit(colors, {p: [(i, w) for i, w in generator if (w == 0) == (s == 0)]
                                 for p, s in colors.items()})
    assert moved is not None
    candidates, metrics, affected = {}, {}, {}
    for key, (fixture, model) in models.items():
        trial = deepcopy(model)
        palettes = trial["palettes"]
        assert palettes["2"] == l2
        palettes["3"][3] = "0x0000"
        assert palettes["3"][8] == "0x0644"
        palettes["3"][1] = palettes["3"][8]
        changed_names = defaultdict(list)
        old_slots = occupied(model["assignments"])
        affected_names = set()
        for n, assignment in trial["assignments"].items():
            tile = fixture["tiles"][n]
            digest = tile["indexed_pattern"]
            pen_map = assignment["pen_to_index"]
            if digest in bank6:
                assignment.update(line=2, pen_to_index={p: moved[p][0] if p != "0" else 0
                                                         for p in pen_map})
                changed_names["bank6_to_l2"].append(n)
            elif digest in dark:
                assert 3 not in pen_map.values()
                assignment["pen_to_index"] = {p: 3 if j == 1 else j for p, j in pen_map.items()}
                changed_names["shadow_to_opaque_black"].append(n)
            elif digest in aliases:
                assert pen_map["6"] == 8
                pen_map["6"] = 1
                changed_names["masonry_pen_6_to_1"].append(n)
            if digest in dark | bank6 | aliases:
                affected_names.add(n)
        assert old_slots["3/1"] == set(changed_names.get("shadow_to_opaque_black", ()))
        affected[key] = dict(changed_names)
        metrics[key] = {
            name: {phase: contrast(fixture["tiles"], {n: data["assignments"][n] for n in uses},
                                   data["palettes"])
                   for phase, data in (("previous", model), ("updated", trial))}
            for name, uses in changed_names.items()
        }
        for n in model["assignments"].keys() - affected_names:
            ass = model["assignments"][n]
            assert ass == trial["assignments"][n]
            assert all(palettes[str(ass["line"])][i] == model["palettes"][str(ass["line"])][i]
                       for i in ass["pen_to_index"].values()), (key, n)
        for n, ass in trial["assignments"].items():
            if fixture["tiles"][n]["layer"] == "B":
                assert ass == model["assignments"][n]
        candidates[key] = trial
    return candidates, affected, metrics, {
        "shadow_hashes": sorted(dark), "bank6_hashes": sorted(bank6),
        "bank6_pen_map": {p: i for p, (i, _) in moved.items()},
    }


def waterfall_shade_checks(fixture, original, revised, affected):
    changed = {n for uses in affected.values() for n in uses}
    result = {}
    for phase in (None, 0, 1, 2, 3):
        name = "initialize" if phase is None else f"active_or_held_{phase}"
        tiles = {}
        for n in changed:
            tile = fixture["tiles"][n]
            colors = tile["arcade_by_pen"].copy()
            for pen, key in fixture["trajectory_consumers"].get(n, {}).items():
                trajectory = fixture["trajectories"][key]
                step = trajectory["initial"] if phase is None else trajectory["phases"][phase]
                colors[pen] = step["arcade_xbgr555"]
            tiles[n] = {**tile, "arcade_by_pen": colors}
        comparison = {}
        for side, model in (("previous", original), ("revised", revised)):
            palettes = {line: words.copy() for line, words in model["palettes"].items()}
            if phase is not None:
                for slot, plan in model["animated_destinations"].items():
                    line, index = slot.split("/")
                    palettes[line][int(index)] = plan["active_words"][phase]
            assignments = {n: model["assignments"][n] for n in tiles}
            comparison[side] = contrast(tiles, assignments, palettes)
        assert comparison["revised"]["clear_order_inversions"] <= comparison["previous"]["clear_order_inversions"]
        result[name] = comparison
    return result


def composite_preview(audit, model, flame, fire_maps):
    """Render a conditional marker-67/68 pose at their ROM-derived anchors."""
    seed, camera_x, camera_y = 52, 981, 232
    row = next(r for r in cases(audit, seed) if r[1] == camera_x)
    camera = pose(audit, seed, row, camera_y)
    assert camera["live_cursor"] == 54
    _, ids, grid_a, grid_b = locate_usage(audit, read(REGIONS))
    grids = ({i: label(key) for key, i in ids.items()}, grid_a, grid_b)
    a, _, ax, ay, bx, by = visible(audit, camera)
    assert np.all(a)
    names, uses = pixel_uses(audit, grids, camera, a, ax, ay, bx, by)
    original = np.zeros((*a.shape, 3), np.uint8)
    native = np.zeros_like(original)
    sprite_state = 8
    fire_state = 1
    warm = model["animated_destinations"]["3/14"]["active_words"][fire_state]
    palettes = {k: v.copy() for k, v in model["palettes"].items()}
    palettes["3"][14] = warm
    mode_row = flame["terrain"]["source_rows"][fire_state + 1]
    for pixel in np.unique(a):
        bank, pen = divmod(int(pixel), 16)
        source = mode_row[pen] if bank == 22 else audit.color(int(pixel), "base", camera["bank9_row"])
        original[a == pixel] = rgb_from_arcade(int(source["arcade_xbgr555"], 16))
    for usage in np.unique(uses):
        key = names[usage]
        ass = model["assignments"][key]
        colors = np.zeros((16, 3), np.uint8)
        for pen, slot in fire_maps.get(key, ass["pen_to_index"]).items():
            colors[int(pen)] = rgb_from_genesis(int(palettes[str(ass["line"])][slot], 16))
        mask = uses == usage
        native[mask] = colors[a[mask] & 15]
    save_preview_pair("terrain_fire_row_1", original, native, "Seed 52 | mode-8 row 1 | terrain")
    mode8, entity = read(MODE8), read(ENTITY)
    frame, = [f for f in entity["frames"] if f["compositor"] == 2 and f["animation"] == sprite_state]
    accepted = flame["sprite"]
    rgb_original = {p: v["arcade_rgb8"] for p, v in accepted["source_palette"].items()}
    rgb_native = {p: rgb_from_genesis(int(accepted["candidate_palette_words"][i - 1], 16))
                  for p, i in accepted["source_pen_to_index"].items() if i}
    placement = []
    # $4B028 assigns $68 the lower-address SAT slot. Descending compositing
    # leaves smaller original SAT indices on top, as in the PC090OJ decoder.
    for marker, actor in ((0x67, "0x0408"), (0x68, "0x03C8")):
        witness = next(w for w in mode8["collision_scan_witnesses"]["54"]
                       if w["seed"] == seed and w["marker"]["marker"] == marker and not w["retreat"])
        assert witness["camera_x"] <= camera_x
        tile_x, tile_y = witness["marker"]["source_tile_xy"]
        object_x = witness["actor_scan_x"] + 16 - (camera_x - witness["camera_x"])
        assert object_x == (54 - seed) * 512 + tile_x * 8 - camera_x
        # The saved collision witness has no paired live SAT. Align the
        # illustrative sprite origin to the decoded pit lip in tile space.
        x = object_x - 16
        y = tile_y * 8 - 32 - camera_y - DISPLAY_Y
        count = 0
        for piece in reversed(frame["pieces"]):
            assert piece["bank"] == 0x30
            tile = flips(sprite_tile(piece["tile"]))[int(piece["flip_x"]) + 2 * int(piece["flip_y"])]
            px, py = x + piece["x"], y + piece["y"]
            for dy, dx in zip(*np.nonzero(tile)):
                sx, sy = px + dx, py + dy
                if 0 <= sx < a.shape[1] and 0 <= sy < a.shape[0]:
                    pen = str(tile[dy, dx])
                    original[sy, sx] = rgb_original[pen]
                    native[sy, sx] = rgb_native[pen]
                    count += 1
        assert count
        placement.append({"marker": hex(marker), "actor_offset": actor,
                          "projected_object_x_before_illustrative_alignment": object_x,
                          "illustrative_screen_anchor_xy": [x, y], "collision_witness": witness,
                          "visible_piece_pixels": count})
    save_preview_pair("fire_with_pit_flame_sprites", original, native,
                      "Illustrative pit-lip placement | seed 52 | mode 2 / $08")
    return {"pose": camera, "terrain_mode8_row": fire_state, "selector": sprite_state,
            "compositor": 2, "pieces_in_sat_order": frame["pieces"], "actors": placement,
            "qualification": "The source marker rows and columns anchor the two pits. The sprite "
                             "X origin is aligned 16 pixels left of the object-CPU projection for "
                             "illustration. Actual SAT position, facing and phase were not captured."}


def cave_preview(audit, model, affected):
    """Find a matched shadow view with the independently visible background."""
    _, ids, grid_a, grid_b = locate_usage(audit, read(REGIONS))
    grids = ({i: label(key) for key, i in ids.items()}, grid_a, grid_b)
    shadow_uses = set(affected["shadow_to_opaque_black"])
    shadow_ids = {i for i, n in grids[0].items() if n in shadow_uses}
    for row in progression(audit.maincpu, FIRST):
        if not 3152 <= row[1] <= 3344 or row[1] % 8:
            continue
        camera = pose(audit, FIRST, row, 192)
        a, b, ax, ay, bx, by = visible(audit, camera)
        names, uses = pixel_uses(audit, grids, camera, a, ax, ay, bx, by)
        if not np.any(a == 0) or not np.any(np.isin(uses, list(shadow_ids))):
            continue
        if any(names[u] not in model["assignments"] for u in np.unique(uses)):
            continue
        break
    else:
        raise AssertionError("No matched cave shadow and Layer B sample")
    keys = np.where(a != 0, a, b)
    arcade = np.zeros((*a.shape, 3), np.uint8)
    genesis = np.zeros_like(arcade)
    for k in np.unique(keys):
        word = audit.color(int(k), "base", "base")["arcade_xbgr555"]
        arcade[keys == k] = rgb_from_arcade(int(word, 16))
    for u in np.unique(uses):
        assignment = model["assignments"][names[u]]
        words = model["palettes"][str(assignment["line"])]
        rgb = np.zeros((16, 3), np.uint8)
        for pen, slot in assignment["pen_to_index"].items():
            rgb[int(pen)] = rgb_from_genesis(int(words[slot], 16))
        mask = uses == u
        genesis[mask] = rgb[keys[mask] & 15]
    save_preview_pair("cave_shadow_and_background", arcade, genesis,
                      f"Cave shadow and visible Layer B | A X {camera['a_scroll'][0]}, initializer")
    return camera


def save_preview_pair(name, original, native, note):
    w, h = original.shape[1] * 2, original.shape[0] * 2
    sheet = Image.new("RGB", (2 * w, h + 44), "#171e27")
    draw = ImageDraw.Draw(sheet)
    draw.text((8, 6), note, fill="white")
    for col, (label_, pixels) in enumerate((("Original arcade", original), ("Genesis candidate", native))):
        draw.text((col * w + 8, 24), label_, fill="white")
        sheet.paste(Image.fromarray(pixels).resize((w, h), Image.Resampling.NEAREST), (col * w, 44))
    sheet.save(OUT / f"{name}.png")


def main():
    audit = Audit()
    approved, cave, waterfall, req51, req52, local, local_req, local_maps, flame = map(
        read, (MASONRY, CAVE, WATER, MID_51, MID_52, LOCAL / "result.json",
               LOCAL / "requirements.json", LOCAL / "mappings.json", FIRE))
    models = earlier_models(approved, read(JOINT)["candidate"], cave, waterfall, req51, req52)
    stable = approved["stable_indexed_mappings"]
    aliases = set(local["masonry"]["reindexed_aliases"])
    shared = req51["shared_pattern_pens_to_keep_separate"]
    updated, affected, metrics, relocation = reserve_shadow_slot(models, shared, aliases)
    checks = {"cave": check_progressive(cave, {"configurations": {
        name: updated[name] for name in cave["configurations"]}, "regression": updated["regression"]})}
    waterfall_quality = {}
    for name in ("waterfall", "51_52", "52_53_qualified"):
        fixture, earlier = models[name]
        fixture = animation_fixture({**fixture, "animation_domains": waterfall["animation_domains"],
                                     "shared_pattern_pens_to_keep_separate": shared},
                                    waterfall["effective_tracks"])
        checks[name] = check_trajectory(fixture, updated[name])
        waterfall_quality[name] = waterfall_shade_checks(fixture, earlier, updated[name], affected[name])
    for name, result in checks.items():
        if result["status"] != "accepted":
            print("REJECTED", name, str(result)[:1200])
    assert all(c["status"] == "accepted" for c in checks.values())
    assert all(q["updated"]["clear_order_inversions"] <= q["previous"]["clear_order_inversions"]
               for config in metrics.values() for q in config.values())
    resolved = {}
    for name, model in updated.items():
        for n, a in model["assignments"].items():
            digest = models[name][0]["tiles"][n]["indexed_pattern"]
            assert resolved.setdefault(digest, a["pen_to_index"]) == a["pen_to_index"], (name, n)
    late = local["local_candidate"]
    for digest, mapping in local_maps["local_candidate_source_pen_mappings"].items():
        assert resolved.setdefault(digest, mapping) == mapping, digest
    assert len(shared) == 64 and all(resolved[h][p] != resolved[h][q] for h, pairs in shared.items()
                                     for p, q in pairs)
    assert all(h in resolved for h in stable)
    checks["53_54"] = check_trajectory(local_req["checker_fixture_with_approved_local_fire_indices"], late)
    assert checks["53_54"]["status"] == "accepted"
    scanned, bounds, _ = scope(audit, read(REQ), read(CONSTRAINTS))
    assert scanned == local_req["tiles"] and bounds == local_req["boundaries_by_seed"]
    before = updated["52_53_qualified"]
    prior_users, next_users = occupied(before["assignments"]), occupied(late["assignments"])
    handoff = {
        "changed_words": changed_words(before, late),
        "slot_ownership": {
            slot: {"retained": sorted(prior_users[slot] & next_users[slot]),
                   "outgoing": sorted(prior_users[slot] - next_users[slot]),
                   "incoming": sorted(next_users[slot] - prior_users[slot])}
            for slot in sorted(prior_users.keys() | next_users.keys())
        },
        "arcade_mode_8_slots": sorted(late["animated_destinations"]),
    }
    handoff["static_writes"] = {slot: pair[1] for slot, pair in handoff["changed_words"].items()
                                if slot not in late["animated_destinations"]}
    OUT.mkdir(parents=True, exist_ok=True)
    save(OUT / "result.json", {
        "status": "verified_offline_ordinary_progressive_path",
        "configurations": {**updated, "53_54_fire": late}, "stable_source_pen_mappings": resolved,
        "relocations": relocation, "affected_uses_by_configuration": affected,
        "quality": metrics, "waterfall_phase_quality": waterfall_quality,
        "checks": checks, "all_64_shared_separations_pass": True,
        "static_changes_by_configuration": {k: changed_words(models[k][1], v) for k, v in updated.items()},
        "53_54_boundaries": bounds, "53_54_handoff": handoff,
        "fire_indexed_patterns": local_maps["flame_indexed_patterns"],
        "fire_source_to_cram_slot": local_maps["flame_source_to_cram_slot"],
        "conditional_mixed_b_exposure": local_req["conditional_pre_switch_mixed_banks"],
        "source_sha256": {p.name: sha256(p.read_bytes()).hexdigest()
                          for p in (JOINT, MASONRY, FIRE, LOCAL / "result.json", LOCAL / "requirements.json",
                                    LOCAL / "mappings.json", MID_51, MID_52, CAVE, WATER, CONSTRAINTS,
                                    REQ, MODE8, ENTITY)},
    })
    placement = composite_preview(audit, late, flame, local_maps["flame_source_to_cram_slot"])
    placement["cave_terrain_pose"] = cave_preview(
        audit, updated["52_53_qualified"], affected["52_53_qualified"])
    save(OUT / "composite_evidence.json", placement)
    print("PASS", {k: v["status"] for k, v in checks.items()}, len(relocation["bank6_hashes"]),
          len(relocation["shadow_hashes"]), len(aliases))


if __name__ == "__main__":
    main()
