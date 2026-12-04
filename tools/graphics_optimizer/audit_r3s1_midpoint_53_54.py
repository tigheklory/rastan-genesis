#!/usr/bin/env python3
"""Inventory midpoint 53–54 and verify only the pre-fire palette."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations, product
from math import log
from statistics import mean

import numpy as np
from PIL import Image, ImageDraw

from audit_r3s1_combined import DISPLAY_Y
from audit_r3s1_midpoint_51_52 import REQUIREMENTS as MID_51
from check_terrain_palette import check, check_progressive, check_trajectory
from extend_r3s1_midpoint_52_53 import (
    Audit, BRICK, CAVE, CONSTRAINTS, DISPLAY_X, FIRST, PRIOR, REGIONS, SEEDS, WATER, WIDTH,
    REQUIREMENTS as MID_52, RESULT as BASELINE, a_frontier, animation_fixture, color_form, fit_family,
    label, locate_usage, occupied, phase_words, pixel_uses, pose, progression, read, save, tiles_for, visible,
    rgb_from_arcade, rgb_from_genesis,
)
from extract_r3s1_tile_constraints import COMBINED
from solve_terrain_palette import CRAM_WORDS, distance, hexword, lab

OUT = REGIONS.parent
REQ = OUT / "midpoint_53_54_requirements.json"
RES = OUT / "midpoint_53_54_prefire_result.json"
PREVIEW = OUT / "midpoint_53_54_prefire_preview.png"
LOCK = OUT / "midpoint_52_53_scroll_lock_evidence.json"
MODE8 = COMBINED / "mode8_supplement.json"
LEFT, RIGHT = 3840, 4352
OFFSET = DISPLAY_X + WIDTH//2


def cases(audit, seed):
    bias = (seed-FIRST)*512
    return [row for row in progression(audit.maincpu, seed)
            if LEFT <= bias+row[1]+OFFSET < RIGHT]


def windows(audit, rows, seed):
    a, b = defaultdict(set), set()
    desc = 2*audit.maincpu[0x507C5+seed]
    for _, ax, bx, bn, _, _ in rows:
        n = a_frontier(ax)
        ax_cells = ((np.arange(WIDTH)+ax+DISPLAY_X)&511)//8
        bx_cells = ((np.arange(WIDTH)+bx+DISPLAY_X)&511)//8
        for col in audit.logical(ax_cells, n):
            page, local = divmod(int(col), 64)
            a[seed+page].add(local)
        b.update(map(int, 16*desc+audit.logical(bx_cells, bn)))
    return a, b


def survey(audit, corpus, rows):
    first_fire = next(row for row in rows if np.any(
        audit.window_columns(audit.a_ring(FIRST, a_frontier(row[1])), row[1]) >> 4 == 22))
    stop_x = first_fire[1]
    a_cols, b_cols = windows(audit, rows, FIRST)
    tiles, _, _ = tiles_for(audit, corpus, a_cols, b_cols)
    fires = {key: corpus["uses"][key] for key in tiles if corpus["uses"][key]["fire_exception_eligible"]}
    placements = [[FIRST+8, x, y, label(("A", code, attr&511))]
                  for x,y,code,attr,_ in audit.a_data[54]["backing_map_cells"]
                  if x in a_cols[54] and label(("A", code, attr&511)) in fires]
    assert all(t["source_palette_bank"] != 22 or n in fires or not t["arcade_by_pen"]
               for n,t in tiles.items() if t["layer"] == "A")
    first_column = min(row[1] for row in placements)
    first_source_x = 8*((54-FIRST)*64+first_column)
    assert stop_x == first_source_x-(DISPLAY_X+WIDTH-1)
    check_pose = pose(audit, FIRST, first_fire, 192)
    a, *_ = visible(audit, check_pose)
    fire_y, fire_x = np.where(a >> 4 == 22)
    assert len(fire_x) and np.all(fire_x == WIDTH-1)
    assert not np.any(a == 0)
    # Checkpoint models seed a fresh ring and can start with earlier colors.
    locks, pre_by_owner = {}, defaultdict(set)
    for seed in SEEDS:
        ordinary = cases(audit, seed)
        shift = (seed-FIRST)*64
        lo = a_frontier(ordinary[0][1])
        hi = (stop_x-1+16)//8-shift
        safe = next(n for n in range(lo, hi+1) if np.all(audit.a_ring(seed,n)))
        assert all(np.all(audit.a_ring(seed,n)) for n in range(safe, hi+1))
        first_masonry_n, first_possible_fire_n = None, None
        for n in range(safe, hi+2):
            x_low, x_high = 8*n-16, 8*n+166
            cols = np.arange(x_low+DISPLAY_X, x_high+DISPLAY_X+WIDTH)&511
            exposed = audit.a_ring(seed,n)[:, cols] >> 4
            if first_masonry_n is None and np.any(exposed == 4):
                first_masonry_n = n
            if first_possible_fire_n is None and np.any(exposed == 22):
                first_possible_fire_n = n
        assert first_masonry_n is not None and first_possible_fire_n is not None
        # A separate case with the new palette ends before the first frontier
        # that can expose fire, including permitted retreat and latch skew.
        for n in range(safe, first_possible_fire_n):
            for source in audit.logical(np.arange(64), n):
                page, column = divmod(int(source), 64)
                owner = seed+page
                pre_by_owner[owner].add(column)
        first_b4 = next(row for row in ordinary if np.any(
            audit.window_columns(audit.a_ring(seed,a_frontier(row[1])),row[1]) >> 4 == 4))
        locks[seed] = {
            "opaque_from_publication": safe,
            "last_preswitch_publication": safe-1,
            "latest_conservative_switch_publication": first_masonry_n,
            "reference_first_masonry": pose(audit, seed, first_b4, 192),
            "first_possible_fire_publication_with_latch_allowance": first_possible_fire_n,
            "last_full_prefire_frontier": first_possible_fire_n-1,
            "bank9_reference_rows": sorted({row[4] for row in ordinary}),
            "b_reference_publications": [ordinary[0][3], ordinary[-1][3]],
            "b_reference_writes": [pose(audit,seed,row,192) for row in ordinary if row[-1]],
        }
    pre_rows = [row for row in rows if row[1] < stop_x]
    pre_columns, _ = windows(audit, pre_rows, FIRST)
    for owner, cols in pre_columns.items():
        if owner >= 53:
            pre_by_owner[owner].update(cols)
    # References may contain staged fire beyond the right edge. Only cells
    # with a pre-fire visible column belong in this alternative's checker.
    pre_by_owner[54].intersection_update(range(first_column))
    pre, consumers, _ = tiles_for(audit, corpus, pre_by_owner, set())
    assert not consumers
    return {
        "center_x_half_open": [LEFT, RIGHT], "reference_start": pose(audit, FIRST, rows[0], 192),
        "reference_end": pose(audit, FIRST, rows[-1], 192),
        "ring_and_lock_boundaries_by_seed": locks,
        "a_aperture_columns_by_owner": {r: sorted(c) for r,c in a_cols.items()},
        "b_aperture_columns": sorted(b_cols),
        "b_exposure": "The ordinary path is opaque throughout; before whole-ring opacity the old configuration "
                      "still owns any permissible previously visible bank 10. 0241/0243 independent mixed exposure stays open.",
        "b_reference_row_writes": [pose(audit,FIRST,row,192) for row in rows if row[-1]],
        "qualified_tile_uses_before_occlusion": tiles, "prefire_ordinary_tiles": pre,
        "fire": {"uses": sorted(fires), "placements": placements,
                 "positions_format": ["backing_record", "column", "row", "use"],
                 "first_source": [first_source_x, min(y for _,x,y,_ in placements if x == first_column)*8],
                 "first_owning_record_publication_seed46": (54-FIRST)*64+first_column+1,
                 "first_reference_exposure": check_pose, "first_reference_center_x": stop_x+OFFSET,
                 "first_reference_exposed_pixels": int(len(fire_x)),
                 "first_reference_screen_extent": [int(fire_x[0]),int(fire_y.min()),int(fire_y.max())],
                 "palette_constraints": {k: corpus["palette_constraints"][u["palette_constraint"]]
                                         for k,u in fires.items()},
                 "mode8_bank_source": read(MODE8)},
    }


def fit_prefire(tiles, old, stable, palette, shared):
    groups = defaultdict(list)
    for use, tile in tiles.items():
        groups[tile["indexed_pattern"]].append(use)
    vals = {l: phase_words(palette, {}, l) for l in (2,3)}
    source = {n: color_form(tile, {}, {}) for n,tile in tiles.items()}
    mapped, conflicts = {}, {}
    for digest, uses in sorted(groups.items()):
        best = None
        pending = {n for n in uses if n not in old}
        domains = ([old[n]["line"]] if n not in pending else tiles[n]["allowed_lines"] for n in uses)
        for lines in product(*domains):
            restricted = {n: {**tiles[n], "allowed_lines": [line]} for n,line in zip(uses,lines)}
            for cap in (True, False):
                fit, info = fit_family(uses, restricted, {}, source, stable.get(digest), old,
                                       set(map(tuple, shared.get(digest, []))), vals, {}, cap=cap)
                if fit is None:
                    continue
                relevant = {n:a for n,a in fit.items() if n in pending}
                metric = contrast(tiles, relevant, palette)
                score = quality_order(metric)
                if best is None or score < best[0]:
                    best = score,fit
        if best is None:
            conflicts[digest] = {"uses": uses, "indices": info}
        else:
            mapped.update(best[1])
    return mapped, conflicts


def light(word, genesis):
    value = lab(word, genesis)[0]
    return (value/903.3 if value <= 8 else ((value+16)/116)**3) + 0.025


def contrast(tiles, mapped, palettes):
    gaps, inversions, chroma_proxy = [], 0, []
    for name, assignment in mapped.items():
        slots = assignment["pen_to_index"]
        words = palettes[str(assignment["line"])]
        pairs = [(int(raw,16), int(words[slots[p]],16)) for p,raw in tiles[name]["arcade_by_pen"].items()]
        chroma_proxy.extend(distance(raw, target, True) for raw,target in pairs)
        for (a, aa), (b, bb) in combinations(pairs, 2):
            original = log(light(a,False)/light(b,False))
            target = log(light(aa,True)/light(bb,True))
            gaps.append(abs(original-target))
            inversions += abs(lab(a,False)[0]-lab(b,False)[0]) >= 3 and original*target <= 0
    return {"mean_absolute_log_luminance_ratio_error": round(mean(gaps),6) if gaps else 0,
            "max_absolute_log_luminance_ratio_error": round(max(gaps),6) if gaps else 0,
            "clear_order_inversions": int(inversions), "mean_delta_e00": round(mean(chroma_proxy),6) if chroma_proxy else 0,
            "compared_pairs": len(gaps)}


def quality_order(metric):
    return (metric["clear_order_inversions"], metric["mean_absolute_log_luminance_ratio_error"],
            metric["max_absolute_log_luminance_ratio_error"], metric["mean_delta_e00"])


def retained_shading_conflicts(tiles, stable, retained, palette):
    """Prove a fixed-word obstacle where either line inverts a source shade pair."""
    occupied_slots = occupied(retained)
    conflicts = {}
    for name, tile in tiles.items():
        mapping = stable.get(tile["indexed_pattern"])
        if tile["source_palette_bank"] != 4 or mapping is None:
            continue
        inverted = {}
        for line in tile["allowed_lines"]:
            words = palette[str(line)]
            for (p, a), (q, b) in combinations(tile["arcade_by_pen"].items(),2):
                i, j = mapping[p], mapping[q]
                slots = [f"{line}/{i}",f"{line}/{j}"]
                if not all(k in occupied_slots for k in slots):
                    continue
                source = lab(int(a,16),False)[0]-lab(int(b,16),False)[0]
                target = lab(int(words[i],16),True)[0]-lab(int(words[j],16),True)[0]
                if abs(source) >= 3 and source*target <= 0:
                    inverted[line] = {"source_pens":[p,q],"source_words":[a,b],
                                      "destination_slots":slots,"destination_words":[words[i],words[j]],
                                      "source_lightness_gap":round(source,4),
                                      "destination_lightness_gap":round(target,4),
                                      "retained_consumers":[sorted(occupied_slots[k]) for k in slots]}
                    break
        if len(inverted) == len(tile["allowed_lines"]):
            conflicts[name] = inverted
    return conflicts


def tune_released(tiles, assignments, initial, old):
    palette = {line: words.copy() for line,words in initial.items()}
    frozen = occupied({n:a for n,a in assignments.items() if n in old})
    fresh = occupied({n:a for n,a in assignments.items() if n not in old})
    changes = {}
    # Keep existing tile colors and assignments. Evaluate only reclaimed
    # entries that are actually used by the new masonry. Hardware distinction
    # and opaque black constrain every trial.
    for _ in range(2):
        for slot in sorted(fresh.keys()-frozen.keys()):
            line, i = slot.split("/")
            i = int(i)
            consumers = {n: assignments[n] for n in fresh[slot]}
            local = {n: assignments[n] for n,a in assignments.items()
                     if str(a["line"]) == line and i in a["pen_to_index"].values()}
            baseline = palette[line][i]

            def score():
                return quality_order(contrast(tiles, consumers, palette))

            best = score(), baseline
            for word in CRAM_WORDS:
                palette[line][i] = hexword(word)
                valid = check({"tiles": {n: tiles[n] for n in local}, "protected_lines": {}},
                              {"palettes": palette, "assignments": local})
                if valid["status"] == "accepted":
                    best = min(best, (score(), palette[line][i]))
            palette[line][i] = best[1]
            if best[1] != initial[line][i]:
                changes[slot] = {"before": initial[line][i], "after": best[1],
                                 "incoming_consumers": sorted(local)}
            else:
                changes.pop(slot,None)
    return palette, changes


def render(audit, rows, candidate):
    _, ids, grid_a, grid_b = locate_usage(audit, read(REGIONS))
    grids = ({i: label(key) for key, i in ids.items()}, grid_a, grid_b)
    sheet = Image.new("RGB", (1320, 36+3*515), "#171e27")
    draw = ImageDraw.Draw(sheet)
    draw.text((12, 10), "R3-S1 midpoint 53–54   |   terrain only   |   2x", fill="white")
    for row, (title, x, use_candidate) in enumerate((
        ("Opaque green-brick passage", 3760, True),
        ("Masonry approach, just before fire", 3920, True),
        ("First fire exposure, arcade source only", 3921, False),
    )):
        p = pose(audit, FIRST, next(r for r in rows if r[1] == x), 192)
        a,b,ax,ay,bx,by = visible(audit,p)
        assert np.all(a)
        names, uses = pixel_uses(audit,grids,p,a,ax,ay,bx,by)
        original = np.zeros((*a.shape,3), dtype=np.uint8)
        for c in np.unique(a):
            word = audit.color(int(c),"base",p["bank9_row"])["arcade_xbgr555"]
            original[a==c] = rgb_from_arcade(int(word,16))
        images = [("Original arcade initializer", original)]
        if use_candidate:
            genesis = np.zeros_like(original)
            for index in np.unique(uses):
                mask = uses==index
                ass = candidate["assignments"][names[index]]
                table = np.zeros((16,3), dtype=np.uint8)
                words = candidate["palettes"][str(ass["line"])]
                for pen, i in ass["pen_to_index"].items():
                    table[int(pen)] = rgb_from_genesis(int(words[i],16))
                genesis[mask] = table[a[mask]&15]
            images.append(("Genesis pre-fire candidate", genesis))
        y = 32+row*515
        draw.text((12,y),f"{title} | A X {x}, Y 192 | A publication {p['a_publications']}",fill="white")
        for col,(heading,pixels) in enumerate(images):
            x = 12+col*652
            draw.text((x,y+15),heading,fill="white")
            sheet.paste(Image.fromarray(pixels).resize((640,480),Image.Resampling.NEAREST),(x,y+31))
    sheet.save(PREVIEW)


def preceding_checks(old, water):
    tracks = water["effective_tracks"]
    prev23 = read(PRIOR)["candidate"]
    prev24 = read(BRICK)["verification"]["candidate"]

    def trajectory(req, model, consumers):
        fixture = animation_fixture({**req,"trajectory_consumers":consumers},tracks)
        return check_trajectory(fixture,model)["status"]

    midpoint51 = read(MID_51)
    midpoint52 = read(MID_52)
    leased = {n: midpoint52["tiles"][n] for n in old["assignments"]}
    result = {
        "0234_cave": check_progressive(read(CAVE),prev23["cave"])["status"],
        "0234_waterfall": trajectory(water,prev23["waterfall"],water["trajectory_consumers"]),
        "0240": trajectory(midpoint51,prev24,midpoint51["original_trajectory_consumers"]),
        "0241_qualified": trajectory({**midpoint52,"tiles":leased,"animation_domains":water["animation_domains"],
                                      "shared_pattern_pens_to_keep_separate":midpoint51["shared_pattern_pens_to_keep_separate"]},
                                     old,midpoint52["waterfall_consumers"]),
    }
    assert all(state=="accepted" for state in result.values())
    return result


def main():
    audit = Audit()
    corpus, prev, water = map(read,(CONSTRAINTS,BASELINE,WATER))
    rows = cases(audit,FIRST)
    req = survey(audit,corpus,rows)
    for row in rows:
        a = audit.window_columns(audit.a_ring(FIRST,a_frontier(row[1])),row[1])
        assert np.all(a)
    req["source_sha256"] = {f.name: sha256(f.read_bytes()).hexdigest()
                            for f in (MID_51,MID_52,BASELINE,LOCK,BRICK,CONSTRAINTS,WATER,MODE8)}
    save(REQ,req)
    old = prev["candidate"]
    prior_stable = prev["stable_indexed_mappings"]
    shared = read(MID_51)["shared_pattern_pens_to_keep_separate"]
    tiles = req["prefire_ordinary_tiles"]
    mapped, conflicts = fit_prefire(tiles,old["assignments"],prior_stable,old["palettes"],shared)
    answer = {"status":"prefire_mapping_conflicts" if conflicts else "prefire_verified_fire_pending",
              "requirements_sha256":sha256(REQ.read_bytes()).hexdigest(),"mapping_conflicts":conflicts}
    save(RES,answer)
    if conflicts:
        print(answer["status"],len(conflicts))
        return
    palette, changes = tune_released(tiles,mapped,old["palettes"],old["assignments"])
    current = {"palettes":palette,"assignments":mapped}
    verified = check({"tiles":tiles,"protected_lines":{}},current)
    assert verified["status"] == "accepted"
    stable = prior_stable.copy()
    for n,a in mapped.items():
        assert stable.setdefault(tiles[n]["indexed_pattern"],a["pen_to_index"]) == a["pen_to_index"]
    assert all(stable[h][i]!=stable[h][j] for h,pairs in shared.items() for i,j in pairs)
    assert len(shared) == 64
    retained = mapped.keys() & old["assignments"].keys()
    for n in retained:
        a = mapped[n]
        assert a == old["assignments"][n]
        line = str(a["line"])
        assert all(palette[line][i]==old["palettes"][line][i] for i in a["pen_to_index"].values())
    old_slots, new_slots = occupied(old["assignments"]), occupied(mapped)
    retired = old_slots.keys() - occupied({n:mapped[n] for n in retained}).keys()
    fresh = {n:a for n,a in mapped.items() if n not in retained}
    quality = contrast(tiles,fresh,palette)
    if quality["clear_order_inversions"]:
        answer["status"] = "prefire_hardware_fit_shading_open_fire_pending"
    answer.update({
        "candidate":current,"stable_indexed_mappings":stable,
        "all_64_cave_exterior_separations_preserved":True,
        "quality_new_uses": {"unmodified_words":contrast(tiles,fresh,old["palettes"]),
                            "candidate":quality},
        "fixed_retained_word_shading_conflicts":retained_shading_conflicts(
            tiles,prior_stable,{n:mapped[n] for n in retained},palette),
        "changed_static_slots":changes,"released_prior_slots":sorted(retired),
        "slot_consumers":{slot:{"retained":sorted(old_slots[slot]&new_slots[slot]),
                                "incoming":sorted(new_slots[slot]-old_slots[slot]),
                                "outgoing":sorted(old_slots[slot]-new_slots[slot])}
                          for slot in sorted(old_slots.keys()|new_slots.keys())},
        "preceding_checks":preceding_checks(old,water),
        "prefire_checker":verified,
        "fire_packing_performed":False,
    })
    save(RES,answer)
    render(audit,rows,current)
    print(answer["status"],"ordinary uses",len(mapped),"changed",changes,
          "boundary",req["fire"]["first_reference_exposure"])


if __name__ == "__main__":
    main()
