#!/usr/bin/env python3
"""Fit fortress and returning cave background through R3-S1 midpoint 61."""
from hashlib import sha256

import numpy as np
from PIL import Image, ImageDraw

from analyze_graphics import rgb_from_genesis

from audit_r3s1_layer_b import CURSOR_PHASE
from correct_r3s1_masonry import ordered_fit, words_near
from extend_r3s1_midpoint_58_59 import (
    Audit, BASELINE, CONSTRAINTS, FIRST, REGIONS, a_frontier, arcade_palette,
    encode, interval, label, locate_usage, packed, pose, progression, read, recount, save, visible,
    write_sheet,
)
from extend_r3s1_midpoint_59_60 import OUT as PRIOR, verify_payload
from fit_r3s1_midpoint_59_materials import (
    OUT as JOINT, adopted_payloads, assignments, check_preceding_artifacts, encoded_payload,
    render, save_variants, sources,
)
from reconcile_r3s1_midpoint_59 import check_static, contrast, indexed_roles, shade_pairs, use_slots
from solve_terrain_palette import hexword

OUT = PRIOR.parent / "midpoint_60_61"
LEFT, RIGHT = 7424, 7936


def archived_background(background, prior_maps, entry):
    """Use the superseding 0258 cave encoding and its exact CRAM value."""
    mapped = {}
    for name, tile in background.items():
        original = entry["assignments"][name]
        assert original["line"] == 2
        assert prior_maps[tile["indexed_pattern"]] == original["pen_to_index"]
        mapped[name] = {**original, "line": 3}
    cases = {name: {**tile, "source_to_fixed_destination_index": mapped[name]["pen_to_index"]}
             for name, tile in background.items()}
    indices = [int(key.split("/")[1]) for key in use_slots(mapped, mapped)]
    fixed = {i: int(entry["palettes"]["2"][i], 16) for i in indices}
    return mapped, cases, fixed


def fortress_fit(tiles, fixed, inherited):
    raw = sources(tiles)
    free = sorted(set(range(1, 16)) - fixed.keys())
    options = {p: sorted(fixed.items()) + [(i, w) for i in free for w in words_near(color)[:12]]
               for p, color in raw.items()}
    # This is also bank-$0A pen 15. Preserve its exact common color.
    assert raw["8"] == 0x5250 and fixed[6] == 0x0A88
    options["8"] = [(6, fixed[6])]
    result = ordered_fit(raw, options)
    assert result
    words = [int(w, 16) for w in inherited]
    for i, word in fixed.items():
        words[i] = word
    for i, word in result.values():
        words[i] = word
    used = fixed.keys() | {i for i, _ in result.values()}
    assert len({words[i] for i in used}) == len(used)
    return list(map(hexword, words)), assignments(tiles, {p: i for p, (i, _) in result.items()}, 3)


def background_palette(source, tiles, maps, slots, base, row):
    entries = {p: source[9, p][row+1] for p in range(16)}
    raw = {p: int(item["arcade_xbgr555"], 16) for p, item in entries.items()}
    case = dict(recount(tiles, raw, {"assignments": maps}))
    line = base["2"].copy()
    for p, i in slots.items():
        if row == 7:
            line[i] = entries[p]["genesis_cram"]
    palettes = base | {"2": line}
    checks = check_static(case, maps, palettes)
    assert checks[2]["status"] == "accepted"
    inversions = {n: err for n, t in case.items()
                  if (err := shade_pairs(t, maps[n]["pen_to_index"], line))}
    assert all(all(set(x["pens"]) <= set(map(str, range(9,16))) for x in err)
               for err in inversions.values())
    return palettes, {"source_entries": entries, "checker": checks[2],
                      "shade_order": contrast(case, maps, palettes), "inversions": inversions}


def event_scope(audit, seed, path):
    begin, end = [path[k]["a_publications"] for k in ("first", "last")]
    result = {}
    for carry in (-1, 0, 1):
        states = [s for s in progression(audit.maincpu, seed, carry) if begin <= a_frontier(s[1]) <= end]
        index, = [i for i, s in enumerate(states) if s[-1]]
        prev, event = states[index-1:index+1]
        source = CURSOR_PHASE + event[0]
        assert event[3] % 64 == 0 and (prev[4], event[4]) == (6,7) and audit.maincpu[source] == 7
        result[carry] = {"before": pose(audit, seed, prev, 256), "after": pose(audit, seed, event, 256),
                         "arcade_selector_rom_offset": f"0x{source:06X}"}
    return result


def ownership(audit, path, fg, a_map, cave):
    rows = path["a_samples"]
    records = set()
    seed = path["first"]["seed_cursor"]
    b_desc = path["first"]["b_seed_descriptor"]
    returning = min(c for c in path["guarded_B_ring_columns"]
                    if audit.b_data["descriptors"][str(c//16)]["bank"] == 10)
    first_b_fill = returning - 16*b_desc - 63
    assert path["first"]["b_publications"] < first_b_fill
    for sample in rows:
        n = sample["a_publication"]
        records.update(seed + k//64 for k in range(n,n+64))
        assert not set(sample["banks"]) & {22, 26}
        assert all(a_map[name]["line"] in (0,3) for name in sample["a_uses"])
        assert all(a_map[n]["line"] == 0 or not set(a_map[n]["pen_to_index"].values()) - {0}
                   for n in sample["a_uses"] if n not in fg)
    markers = read(OUT.parent.parent / "r3s1_pc090oj_color_audit" / "marker_corpus.json")
    assert sha256(audit.maincpu).hexdigest() == markers["maincpu_sha256"]
    assert not any(e["marker"] in (0x67, 0x4C, 0x55) for r in records for e in markers["backing_records"][str(r)])
    assert all(a["line"] == 3 for a in cave.values())
    return {"stage_by_publication": rows[0]["a_publication"],
            "returning_bank10_first_B_ring_publication": first_b_fill,
            "first_fortress_aperture": next(s["a_publication"] for s in rows if 19 in s["banks"]),
            "retained_A_background_records": sorted(records), "L2_foreground_consumers": [],
            "mode8_arm_marker_matches": [], "late_L3_fire_destination_enabled_under_owner_contract": False,
            "verified_through": rows[-1]["a_publication"]}


def capture(audit, grids, camera, models, mapped, stem, title):
    row = camera["bank9_row"]
    source, native = render(audit, grids, camera, models[str(row)], mapped)
    assert not np.any(np.all(native == (236,28,165), axis=2))
    a, b, _, _, _, _ = visible(audit, camera)
    info = [("Original arcade", f"Source sunset row {row}", source),
            ("Genesis · offline candidate", f"Fixed indices · sunset row {row}", native)]
    for scale in (1,2):
        write_sheet(OUT / f"{stem}_{scale}x.png", info, title, camera, scale)
    return {"pose": camera, "visible_fortress_pixels": int(np.count_nonzero(a >> 4 == 19)),
            "visible_bank9_pixels": int(np.count_nonzero((a == 0) & (b >> 4 == 9))),
            "visible_bank10_pixels": int(np.count_nonzero((a == 0) & (b >> 4 == 10)))}


def choose_views(audit, paths, rows):
    candidates = []
    for x in sorted(rows)[::8]:
        for y in (112, 160, 192, 224, 256, 288):
            camera = pose(audit, FIRST, rows[x], y)
            a, b, *_ = visible(audit, camera)
            count = int(np.count_nonzero(a >> 4 == 19))
            if count:
                candidates.append((count, int(np.count_nonzero(a == 0)), camera))
    fortress = max(candidates, key=lambda t:t[:2])[2]
    last = paths[str(FIRST)]["last"]
    endpoints = []
    for y in (112, 160, 192, 224, 256, 288):
        camera = last | {"a_scroll": [last["a_scroll"][0], y], "b_scroll": [last["b_scroll"][0],y]}
        a, b, *_ = visible(audit, camera)
        endpoints.append((np.count_nonzero(a >> 4 == 19), np.count_nonzero(a == 0), camera))
    endpoint = max(endpoints, key=lambda t:t[:2])[2]
    mixed = []
    for seed in (50,52):
        p = paths[str(seed)]
        begin, end = map(lambda k:p[k]["a_publications"], ("first","last"))
        for row in progression(audit.maincpu, seed):
            if not begin <= a_frontier(row[1]) <= end or row[1] % 4:
                continue
            for y in (96,144,192,240,288):
                camera = pose(audit, seed, row, y)
                a, b, *_ = visible(audit, camera)
                count = int(np.count_nonzero((a == 0) & (b >> 4 == 10)))
                if count and np.any((a == 0) & (b >> 4 == 9)):
                    mixed.append((count, camera))
    return fortress, endpoint, max(mixed, key=lambda t:t[0])[1] if mixed else None


def swatches(old, models):
    sheet = Image.new("RGB", (1110, 238), "#161e27")
    draw = ImageDraw.Draw(sheet)
    for row, (name, before, after) in enumerate((
        ("Late L3", old["3"], old["3"]),
        ("Fortress/cave L3", old["3"], models["6"]["3"]),
        ("Sunset 6 L2", old["2"], old["2"]),
        ("Sunset 7 L2", old["2"], models["7"]["2"]),
    )):
        y = 12 + row*55
        draw.text((10,y+6), name, fill="white")
        for i,w in enumerate(after):
            x = 135 + i*59
            marked = w != before[i]
            color = "#FFE085" if marked else "#ABB5C3"
            draw.rectangle((x,y,x+51,y+22), fill=tuple(rgb_from_genesis(int(w,16))), outline=color, width=2)
            draw.text((x,y+25), f"{i:X} {w[2:]}", fill=color)
    sheet.save(OUT / "palette_swatches.png")


def main():
    audit = Audit()
    before = read(PRIOR / "result.json")
    adopted = read(PRIOR / "adopted_midpoint59.json")
    inherited = adopted["palettes"]
    assert inherited == before["palettes"]
    assert check_preceding_artifacts() == adopted["preceding_preservation"]
    _, ids, ga, gb = locate_usage(audit, read(REGIONS))
    grids = ({i:label(k) for k,i in ids.items()}, ga, gb)
    terrain, background, paths, columns, rows = interval(
        audit, read(CONSTRAINTS), ga, grids[0], left=LEFT, right=RIGHT, include_bank10=True)
    old = adopted["assignments"]
    fg = {n:t for n,t in terrain.items() if n not in old and t["arcade_by_pen"]}
    assert len(fg) == 39 and all(t["source_palette_bank"] == 19 for t in fg.values())
    sky = {n:t for n,t in background.items() if t["source_palette_bank"] == 9}
    cave = {n:t for n,t in background.items() if t["source_palette_bank"] == 10}
    assert len(sky) == 1189 and len(cave) == 562
    events = {s:event_scope(audit, int(s), p) for s,p in paths.items()}
    for s,p in paths.items():
        assert p["first"]["a_publications"] == before["continuous_through"][s] + 1
    raw_rom = audit.maincpu
    assert int.from_bytes(raw_rom[0x59EC0:0x59EC2],"big") == 1
    assert int.from_bytes(raw_rom[0x59E9C:0x59E9E],"big") == 9
    assert int.from_bytes(raw_rom[0x59ED0:0x59ED4],"big") == 0x05DD4E
    OUT.mkdir(parents=True, exist_ok=True)
    save(OUT / "requirements.json", {
        "normalized_center_x": [LEFT, RIGHT], "A_source_columns": {r:sorted(c) for r,c in columns.items()},
        "seeds": paths, "terrain": terrain, "unassigned_fortress": fg, "sky_bank09": sky,
        "returning_bank10": cave, "original_reload_witnesses": events,
        "source_0274_result_sha256": sha256((PRIOR / "result.json").read_bytes()).hexdigest(),
    })
    print("Saved 39 fortress uses and independent B rows 6/7 with returning bank-$0A.", flush=True)

    previous = read(BASELINE / "result.json")
    early = previous["early_trial_configurations"]["entry-46"]
    old_index = read(BASELINE / "index_trial.json")["physical_mappings"]
    shared = read(OUT.parent / "midpoint_51_52_requirements.json")["shared_pattern_pens_to_keep_separate"]
    assert len(shared) == 64 and all(old_index[h][p] != old_index[h][q] for h, pairs in shared.items() for p,q in pairs)
    assert all(t["indexed_pattern"] not in old_index for t in fg.values())
    cave_map, cave_cases, cave_slots = archived_background(cave, old_index, early)
    fixed_trial = check_static(cave_cases, cave_map, inherited)[3]
    fixed_shading = contrast(cave_cases, cave_map, inherited)
    assert fixed_shading["clear_order_inversions"] > 0
    l3, fortress = fortress_fit(fg, cave_slots, inherited["3"])
    blank = {n:{"line":0, "pen_to_index":{"0":0}} for n,t in terrain.items() if n not in old and n not in fg}
    assert all(not terrain[n]["arcade_by_pen"] and terrain[n]["transparent_pen"] == 0 for n in blank)
    a_map = {n:a for n,a in (old | fortress | blank).items() if n in terrain}
    owned = {s:ownership(audit,p,fg,a_map,cave_map) for s,p in paths.items()}
    source = arcade_palette(audit.maincpu)
    provisional = read(PRIOR.parent / "midpoint_58_59" / "result.json")["adopted_interval_configurations"]["6"]
    sky_map, sky_slots, _, _ = indexed_roles(sky, provisional)
    models, sky_checks = {}, {}
    for row in (6,7):
        models[str(row)], sky_checks[str(row)] = background_palette(source, sky, sky_map, sky_slots,
                                                                     inherited | {"3":l3}, row)
    assert models["6"]["2"] == inherited["2"]
    a_check = check_static(terrain, a_map, models["7"])
    cave_check = check_static(cave_cases, cave_map, models["7"])
    assert all(c["status"] == "accepted" for c in (*a_check.values(), *cave_check.values()))
    fortress_quality = contrast(fg, fortress, models["7"])
    cave_quality = contrast(cave_cases, cave_map, models["7"])
    assert fortress_quality["clear_order_inversions"] == cave_quality["clear_order_inversions"] == 0

    # Verify every old B encoding independently while keeping its assigned line local to this interval.
    cave_payloads = {}
    for name, ass in cave_map.items():
        code = int(name.split("/")[1], 16)
        digest = sha256(encoded_payload(audit, code, ass["pen_to_index"])).hexdigest()
        earlier = sha256(encoded_payload(audit, code, early["assignments"][name]["pen_to_index"])).hexdigest()
        assert digest == earlier
        cave_payloads[name] = digest
    # Include the entire 0258 indexed catalog, approved exterior payloads and source-stable earlier
    # bank-$09/0A representations before counting any byte as new.
    prior_joint = read(JOINT / "joint.json")["payload"]
    verify_payload((JOINT / "joint_additional_4bpp.bin").read_bytes(), prior_joint["new_payload_offsets"])
    known = set(prior_joint["use_to_payload_sha256"].values()) | set(cave_payloads.values())
    known.update(read(OUT.parent / "preferred_exterior_l0" / "indexed_mappings.json")["payload_byte_offset"])
    known.update(read(OUT.parent / "midpoint_58_59" / "result.json")["graphics_payload"]["new_payload_offsets"])
    known = adopted_payloads(audit, {}, known)
    reference_b = sky_map | {n:a for n,a in early["assignments"].items() if n.startswith("B/")}
    for name, assignment in reference_b.items():
        raw = audit.patterns[int(name.split("/")[1],16)]
        known.add(sha256(packed(encode(raw, assignment["pen_to_index"]))).hexdigest())
    payload = save_variants(audit, fortress, known, OUT / "fortress_additional_4bpp.bin")
    l2_changes = {i:{"before":o,"after":n} for i,(o,n) in enumerate(zip(inherited["2"],models["7"]["2"])) if o != n}
    l3_changes = {i:{"before":o,"after":n} for i,(o,n) in enumerate(zip(inherited["3"],l3)) if o != n}
    result = {
        "status": "verified_offline_ordinary_path", "continuous_through": {s:v["verified_through"] for s,v in owned.items()},
        "configurations": models, "A_assignments": a_map, "sky_B_assignments": sky_map, "returning_B_assignments": cave_map,
        "unchanged_palette_returning_cave_trial": {"status": fixed_trial["status"], "errors": fixed_trial["errors_by_code"],
                                                        "shade_order": fixed_shading},
        "new_fortress_assignments": fortress, "writers": {"castle_L3": "progressive static geography",
            "sky_L2": {"arcade_pcs": ["0x055C22","0x059DE8","0x059AD4"], "source_row7_rom_offset": "0x05DE2E"},
            "fire_L3_14": adopted["staging"]["L3_14_and_15"]["owner_gate"],
            "owner_commit": adopted["staging"]["atomicity"], "checkpoint": adopted["staging"]["checkpoint"]},
        "L2_original_reload_word_changes": l2_changes, "L3_geographical_word_changes": l3_changes,
        "L3_ownership_by_seed": owned, "background_reload_witnesses": events,
        "checks": {"A_depth": a_check, "returning_B_depth": cave_check, "sky_rows":sky_checks,
                   "fortress_shading": fortress_quality, "returning_B_shading": cave_quality,
                   "shared_cave_exterior_patterns": len(shared)},
        "payload": payload, "reused_cave_B_payloads": cave_payloads,
    }
    save(OUT / "result.json",result)
    print("Qualified both sunset valuations, 562 reused B uses and fortress under one L3.", flush=True)

    mapping = a_map | sky_map | cave_map
    natural = events[str(FIRST)][0]
    fort, endpoint, mixed = choose_views(audit, paths, rows)
    pictures = [
        ("before_row7", "Before original row-7 reload", natural["before"]),
        ("after_row7", "After original row-7 reload", natural["after"]),
        ("fortress", "Fortress exterior · new L3 ramp", fort),
        ("midpoint61", "Midpoint 61 · ordinary forward pose", endpoint),
    ]
    if mixed is not None:
        pictures.append(("checkpoint_background_overlap", "Checkpoint-seeded path · mixed bank-$09/$0A", mixed))
    report = {name:capture(audit, grids, camera, models, mapping,name,title) for name,title,camera in pictures}
    save(OUT / "preview_witnesses.json", report)
    swatches(inherited,models)
    print("Verified through",result["continuous_through"], "payload",payload["new_patterns"], payload["new_bytes"],flush=True)


if __name__ == "__main__":
    main()
