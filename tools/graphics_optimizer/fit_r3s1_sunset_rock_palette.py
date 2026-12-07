#!/usr/bin/env python3
"""Apply a fixed-index background rock palette at the original R3 sunset reload."""
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from adopt_r3s1_exterior_l0 import OUT as ADOPTED
from audit_r3s1_layer_b import CURSOR_PHASE, palette as arcade_palette
from check_terrain_palette import check
from evaluate_r3s1_exterior_l0_integration import encode
from extend_r3s1_midpoint_56_57 import (
    Audit, FIRE, FIRST, OUT as MID57, REGIONS, SEEDS, a_frontier, contrast, label,
    locate_usage, packed, pose, progression, read, rgb_from_genesis, save, terrain_pixels, visible,
)
from extend_r3s1_midpoint_57_58 import OUT as MID58
from render_r3s1_l0_subsets import write_sheet

OUT = ADOPTED.parent / "sunset_rock_palette"
BEFORE_ROW, AFTER_ROW = 4, 5
SKY = set(range(9, 16))
ROCK_MUTABLE = set(range(1, 7))
ROCK_HELD = {7, 8}


def event_witnesses(audit, adopted):
    evidence = {}
    for seed in SEEDS:
        lo = adopted["first_possible_exposure_and_cave_retirement"][str(seed)]["first_possible_exterior_exposure"]
        hi = adopted["checked_through_publication"][str(seed)]
        witnesses = {}
        for carry in (-1, 0, 1):
            rows = [row for row in progression(audit.maincpu, seed, carry) if a_frontier(row[1]) <= hi]
            after, = [i for i, row in enumerate(rows)
                      if row[-1] and a_frontier(row[1]) >= lo and rows[i-1][4] != row[4]]
            prior, later = rows[after-1:after+1]
            assert (prior[4], later[4]) == (BEFORE_ROW, AFTER_ROW)
            assert later[3] % 64 == 0 and later[4] == audit.maincpu[CURSOR_PHASE + later[0]]
            assert all(row[4] == AFTER_ROW for row in rows[after:])
            exposed = next(row for row in rows[:after] if a_frontier(row[1]) >= lo and
                           np.any(audit.window_columns(audit.a_ring(seed, a_frontier(row[1])), row[1]) >> 4 == 7))
            witnesses[carry] = {"first_rock_reference": pose(audit, seed, exposed, 248),
                                "before": pose(audit, seed, prior, 248), "after": pose(audit, seed, later, 248),
                                "arcade_row_selector_byte_address": f"0x{CURSOR_PHASE + later[0]:06X}",
                                "through": pose(audit, seed, rows[-1], 248)}
        evidence[seed] = witnesses
    return evidence


def indexed_roles(tiles, configuration):
    assignments = {n: configuration["assignments"][n] for n in tiles}
    mapped = {}
    consumers = defaultdict(list)
    sky_witness = defaultdict(list)
    for name, tile in tiles.items():
        assignment = assignments[name]
        assert assignment["line"] == 2
        pens = {int(p) for p in tile["arcade_by_pen"]}
        for p in pens:
            i = assignment["pen_to_index"][str(p)]
            assert mapped.setdefault(p, i) == i
            consumers[i].append(name)
            if pens <= SKY:
                sky_witness[p].append(name)
    assert set(mapped) == SKY | ROCK_MUTABLE | ROCK_HELD
    assert set(sky_witness) == SKY and len(set(mapped.values())) == 15
    return assignments, mapped, consumers, sky_witness


def fixed_trial(tiles, assignments, configuration, mapped, colors, row):
    # Compare both candidates against the same original CLCS row.
    source = {p: track[row + 1] for (b, p), track in colors.items() if b == 9}
    case = {}
    for n, tile in tiles.items():
        rgb = {p: source[int(p)]["arcade_xbgr555"] for p in tile["arcade_by_pen"]}
        case[n] = {**tile, "arcade_by_pen": rgb, "required_opaque_color_count": len(set(rgb.values())),
                   "source_to_fixed_destination_index": assignments[n]["pen_to_index"]}
    before = configuration["palettes"]["2"]
    after = before.copy()
    if row == AFTER_ROW:
        for p in ROCK_MUTABLE:
            after[mapped[p]] = source[p]["genesis_cram"]
    locked = {str(mapped[p]): before[mapped[p]] for p in SKY | ROCK_HELD}
    locked["0"] = before[0]
    fixture = {"tiles": case, "protected_lines": {"2": locked}}
    output = {}
    for name, line in (("inherited", before), ("candidate", after)):
        palettes = {"2": line, "3": configuration["palettes"]["3"]}
        status = check(fixture, {"assignments": assignments, "palettes": palettes})
        assert status["status"] == "accepted", status["errors"][:12]
        output[name] = {"checker": status, "shading": contrast(case, assignments, palettes)}
    assert output["candidate"]["shading"]["clear_order_inversions"] == 0
    return before, after, output, source


def foreground_lock(models, evidence, paths):
    # The exterior allocation's entire accepted A assignment union contains no
    # L2 users. Check this invariant for row 4/5 and every post-event inventory.
    checked = {}
    for scope, model in models.items():
        layer_a = {n: a for n, a in model["assignments"].items() if n.startswith("A/")}
        assert all(a["line"] != 2 for a in layer_a.values())
        checked[scope] = {"L2_A_consumers": [], "A_use_count": len(layer_a)}
    for seed in SEEDS:
        for carry, event in evidence[seed].items():
            sample, = [s for s in paths[str(seed)]["a_samples"]
                       if s["a_publication"] == event["after"]["a_publications"]]
            assert 7 in sample["banks"] and set(sample["banks"]) <= {0, 1, 7, 22}, (seed, carry)
            assert all(models["56_57_5"]["assignments"][n]["line"] != 2 for n in sample["a_uses"])
    return checked


def preview(audit, grids, camera, before, after, flame, fire_maps, filename, title):
    arcade, inherited, _, entries, _ = terrain_pixels(audit, grids, camera, before, flame, fire_maps)
    _, candidate, _, _, _ = terrain_pixels(audit, grids, camera, after, flame, fire_maps)
    a, *_ = visible(audit, camera)
    changed = np.any(inherited != candidate, axis=-1)
    assert not np.any(changed & (a != 0))
    assert set(np.unique(entries[changed] & 15)) <= ROCK_MUTABLE
    write_sheet(OUT / filename, [
        ("Original arcade", "Original sunset and formations", arcade),
        ("Genesis · 0266", "Inherited background colors", inherited),
        ("Genesis · synchronized palette", "Fixed-index background colors", candidate),
    ], title, camera, 1)
    return {"pose": camera, "changed_rock_pixels": int(changed.sum()), "changed_A_pixels": 0}


def swatches(before, after, mapped, changed):
    img = Image.new("RGB", (1240, 240), "#171e27")
    d = ImageDraw.Draw(img)
    regular = ImageFont.truetype("DejaVuSans.ttf", 14)
    title = ImageFont.truetype("DejaVuSans-Bold.ttf", 20)
    reverse = {index: p for p, index in mapped.items()}
    d.text((15, 13), "R3-S1 Layer B · arcade sunset reload 4 → 5", font=title, fill="white")
    d.text((15, 42), "Amber outlines mark the extra formation writes, compared with inherited row 5.",
           font=regular, fill="#cbd4e2")
    for i in range(16):
        x = 112 + 70 * i
        d.text((x+30, 74), f"L2:{i}", font=regular, anchor="mm", fill="white")
        for y, words in ((105, before), (169, after)):
            rgb = tuple(rgb_from_genesis(int(words[i],16)))
            outline = "#ffbc58" if y == 169 and i in changed else "#4a586d"
            d.rectangle((x,y,x+62,y+44), fill=rgb, outline=outline, width=3 if i in changed else 1)
            d.text((x+31,y+22), words[i][2:], font=regular, anchor="mm",
                   fill="#080c12" if sum(rgb)>390 else "white")
        role = "sky" if reverse.get(i) in SKY else "rock" if i else "zero"
        d.text((x+31,225), role, font=regular, anchor="mm", fill="#cbd4e2")
    d.text((15, 115), "Before · row 4", font=regular, fill="white")
    d.text((15, 180), "After · row 5", font=regular, fill="white")
    img.save(OUT / "line2_before_after.png")


def main():
    audit = Audit()
    adopted = read(ADOPTED / "result.json")
    models = adopted["configurations_by_interval_and_sunset_row"]
    evidence = event_witnesses(audit, adopted)
    paths = read(MID57 / "requirements.json")["seed_paths"]
    foreground = foreground_lock(models, evidence, paths)
    OUT.mkdir(parents=True, exist_ok=True)
    save(OUT / "event_evidence.json", {
        "event": {"address_space": "original arcade 68000", "arm_pc": "0x055C22",
                  "arm": "A5+$13B0 == 1", "consumer_pc": "0x059DE8",
                  "selection": "ROM byte $05E24E + (A5+$013E), stored at A5+$13AE",
                  "round_index": 2, "destination_bank": 9, "clcs_writer_pc": "0x059AD4",
                  "clcs_palette_address_range": ["0x200120","0x20013F"],
                  "round3_row_table": "0x05DD4E", "row5_start": "0x05DDEE",
                  "hold": "unarmed tick retains last loaded row and native configuration"},
        "ordinary_reference_witnesses": evidence, "retained_foreground_owner_check": foreground,
        "excluded": "conditional mixed bank-9/bank-10 reversal and arbitrary accumulated B skew",
    })
    tiles = read(MID57 / "requirements.json")["layer_b_bank9_descriptor_union"]
    assert tiles == read(MID58 / "requirements.json")["layer_b_bank9_descriptor_union"]
    assignments, mapped, consumers, sky_witness = indexed_roles(tiles, models["56_57_5"])
    assert all(model["assignments"][n] == assignment
               for model in models.values() for n, assignment in assignments.items())
    colors = arcade_palette(audit.maincpu)
    checked, improved, inherited = {}, {}, {}
    for row in (3, 4, 5):
        inherited[row], improved[row], checked[row], source = fixed_trial(
            tiles, assignments, models[f"56_57_{row}"], mapped, colors, row)
    assert source[7]["arcade_xbgr555"] == source[12]["arcade_xbgr555"]
    assert improved[5][mapped[7]] == improved[5][mapped[12]]
    changes = {i: {"inherited": old, "preferred": new, "source_pen": p}
               for p, i in sorted(mapped.items()) if (old := inherited[5][i]) != (new := improved[5][i])}
    assert set(changes) <= {mapped[p] for p in ROCK_MUTABLE}
    assert checked[5]["candidate"]["shading"]["mean_delta_e00"] < checked[5]["inherited"]["shading"]["mean_delta_e00"]
    candidate = deepcopy(models)
    for key, model in candidate.items():
        if key.endswith("_5"):
            model["palettes"]["2"] = improved[5]
        assert model["assignments"] == models[key]["assignments"]
        assert {line: words for line, words in model["palettes"].items() if line != "2"} == {
            line: words for line, words in models[key]["palettes"].items() if line != "2"}
        assert all(model[k] == models[key][k] for k in
                   ("animation_domains","animated_destinations","geographical_writes"))
    # Digest the existing fixed indexed bytes per B use under both configurations.
    corpus = read(ADOPTED.parent / "tile_color_constraints.json")["uses"]
    encoded = []
    for main in (models["56_57_5"], candidate["56_57_5"]):
        encoded.append(sha256(b"".join(
            packed(encode(audit.patterns[corpus[n]["arcade_tile_code"]], main["assignments"][n]["pen_to_index"]))
            for n in sorted(tiles))).hexdigest())
    assert encoded[0] == encoded[1]
    _, ids, ga, gb = locate_usage(audit, read(REGIONS))
    grids = ({i: label(k) for k, i in ids.items()}, ga, gb)
    fire_maps = read(ADOPTED.parent / "first_sunset_overlap" / "result.json")["fire_source_to_cram_slot"]
    flame = read(FIRE)
    natural = evidence[FIRST][0]
    previews = {}
    for name, label_, scope, camera in (
        ("before.png", "Immediately before arcade sunset reload", "56_57", natural["before"]),
        ("after.png", "Immediately after arcade sunset reload", "56_57", natural["after"]),
        ("midpoint57.png", "Exterior at midpoint 57", "56_57", adopted["preview_witnesses"]["midpoint57"]["pose"]),
        ("midpoint58.png", "Exterior at midpoint 58", "57_58", adopted["preview_witnesses"]["midpoint58"]["pose"]),
    ):
        k = f"{scope}_{camera['bank9_row']}"
        previews[name] = preview(audit, grids, camera, models[k], candidate[k], flame, fire_maps, name, label_)
    assert not previews["before.png"]["changed_rock_pixels"]
    assert all(previews[n]["changed_rock_pixels"] for n in previews if n != "before.png")
    swatches(inherited[4], improved[5], mapped, changes)
    save(OUT / "result.json", {
        "status": "offline_candidate_for_visual_review",
        "adopted_0266_sha256": sha256((ADOPTED / "result.json").read_bytes()).hexdigest(),
        "checked_through_publication": adopted["checked_through_publication"],
        "background_indexed_use_bytes_before_and_after_sha256": encoded,
        "source_pen_to_L2": mapped, "L2_consumers": consumers, "sky_only_tile_witnesses": sky_witness,
        "source_row5_words": source, "extra_row5_rock_writes": changes,
        "before_event_configuration": models["56_57_4"],
        "after_event_configurations": candidate,
        "fixed_index_checks": checked, "preview_witnesses": previews,
        "event_ownership": {"original_sky_writer": "retain all existing sky slots at the normal reload",
                            "transition_selector": {"round": 3, "subround": 1, "arcade_bank": 9,
                                                    "applicable_context": "ordinary exterior terrain owner",
                                                    "previous_row": BEFORE_ROW, "selected_row": AFTER_ROW,
                                                    "requires_original_palette_reload_arm": True},
                            "shared_progressive_terrain": "overlay the qualified rock-only row after original row selection; same staged CRAM VBlank",
                            "hold": "retain the active overlay on unarmed ticks and restage on applicable row-5 reloads",
                            "checkpoint_restore": "select pre-event or restored row-5 overlay from the retained arcade palette and scene state before display release",
                            "rock_overlay_rows_verified": [5], "subsequent_rows_require_separate_values": [6,7]},
    })
    print("Extra rock writes:", changes)
    print("Row 5 metrics:", {k: v["shading"] for k, v in checked[5].items()})
    print("Witnesses:", previews)


if __name__ == "__main__":
    main()
