#!/usr/bin/env python3
"""Use one source-pen index map across the R3-S1 masonry pattern family."""
from collections import Counter
from functools import cache
from hashlib import sha256
from itertools import combinations
from math import log
from statistics import mean

import numpy as np
from PIL import Image, ImageDraw

from audit_r3s1_midpoint_53_54 import (
    Audit, BRICK, CAVE, CONSTRAINTS, FIRST, MID_51, MID_52, OUT, PRIOR, REGIONS, RES as OLD_LATE,
    BASELINE as OLD_MID, REQ, WATER, animation_fixture, cases, check, check_trajectory,
    label, light, locate_usage, occupied, pixel_uses, pose, preceding_checks, read,
    rgb_from_arcade, rgb_from_genesis, save, visible,
)
from optimize_r3s1_brick_transition import transition_proof
from optimize_r3s1_cave_waterfall import encoding_counts, forms
from solve_terrain_palette import CRAM_WORDS, distance, hexword, lab

RESULT = OUT / "midpoint_53_54_masonry_correction.json"
PREVIEW = OUT / "midpoint_53_54_masonry_correction_preview.png"
DETAIL = OUT / "midpoint_53_54_masonry_correction_details.png"
MUTABLE = (4, 5)
BEAM = 220


def is_masonry(tile):
    return tile["layer"] == "A" and tile["source_palette_bank"] in (1,4) and bool(tile["arcade_by_pen"])


def sources(tiles, bank):
    colors = {}
    for tile in tiles.values():
        if tile["source_palette_bank"] == bank:
            for pen,word in tile["arcade_by_pen"].items():
                val = int(word,16)
                assert colors.setdefault(pen,val) == val
    return colors


@cache
def log_light(word, genesis):
    return log(light(word,genesis))


@cache
def words_near(source):
    if source == 0:
        return (0,)
    raw = rgb_from_arcade(source)
    spread = max(raw)-min(raw)
    # Keep the search within a broad chroma neighborhood. The most muted
    # source colors cannot become saturated blue, green or red.
    legal = [w for w in CRAM_WORDS if w and
             max(rgb_from_genesis(w))-min(rgb_from_genesis(w)) <= spread+36]
    return tuple(sorted(legal,key=lambda w: (word_cost(source,w),w))[:32])


@cache
def word_cost(source, word):
    log_error = log_light(source,False)-log_light(word,True)
    dl = distance(source,word,True)
    return 2.0*log_error**2 + 0.002*dl**2


def green_dominant(word):
    red, green, blue = rgb_from_genesis(word)
    return green > max(red,blue)


@cache
def pair_cost(source, other, target, prior_target):
    delta = log_light(source,False)-log_light(other,False)
    rendered = log_light(target,True)-log_light(prior_target,True)
    return (delta-rendered)**2


def ordered_fit(colors, options):
    """Bounded ranked fit. Each option includes a CRAM slot identity or None."""
    order = sorted(colors,key=lambda p:(lab(colors[p],False)[0],int(p)))
    future_slots = []
    for index in range(len(order)):
        maximum = {}
        for pen in order[index+1:]:
            for slot,word in options[pen]:
                if slot is not None:
                    maximum[slot] = max(maximum.get(slot,-1),lab(word,True)[0])
        future_slots.append(maximum)
    states = [(0.0,())]
    for index, pen in enumerate(order):
        next_states = []
        previous_pens = order[:index]
        for cost, placed in states:
            occupied_slots = {i for i,w in placed if i is not None}
            for slot, word in options[pen]:
                if slot in occupied_slots:
                    continue
                if placed and lab(placed[-1][1],True)[0] >= lab(word,True)[0]:
                    continue
                maximum = future_slots[index]
                if slot is not None and sum(
                    i not in occupied_slots and i != slot and v > lab(word,True)[0]
                    for i,v in maximum.items()
                ) < len(order)-index-1:
                    continue
                error = sum(pair_cost(colors[pen],colors[p],word,previous)
                            for p,(_,previous) in zip(previous_pens,placed))
                score = cost + word_cost(colors[pen],word) + 3.0*error/len(colors)
                next_states.append((score, (*placed,(slot,word))))
        states = sorted(next_states, key=lambda pair: pair[0])[:BEAM]
        if not states:
            return None
    return dict(zip(order,states[0][1]))


def fit_early(colors, palette):
    fixed = {i:int(palette[i],16) for i in range(1,14) if i not in (3,*MUTABLE)}
    options = {}
    for p,raw in colors.items():
        if raw == 0:
            options[p] = [(3,0)]
        elif p in ("10","12"):
            # The two dominant greens need a green channel above both
            # neighbors even during the cave overlap.
            options[p] = [(i,w) for i in MUTABLE for w in words_near(raw)
                          if green_dominant(w)]
        else:
            options[p] = list(fixed.items())
    return ordered_fit(colors,options)


def fit_late(colors, shared):
    options = {p:[(None,word) for word in ((shared[p],) if p in shared else words_near(raw))]
               for p,raw in colors.items()}
    return ordered_fit(colors,options)


def revised_model(model, tiles, bank_words, indices):
    palettes = {line: words.copy() for line,words in model["palettes"].items()}
    for bank, fixed_words in bank_words.items():
        line = 3 if bank == 1 else 2
        for p,w in fixed_words.items():
            palettes[str(line)][indices[p]] = hexword(w)
    mapping = model["assignments"].copy()
    for name,tile in tiles.items():
        if is_masonry(tile):
            pens = {p:indices[p] for p in tile["arcade_by_pen"]}
            if tile["transparent_pen"] is not None:
                assert tile["transparent_pen"] == 0
                pens["0"] = 0
            mapping[name] = {"line":3 if tile["source_palette_bank"] == 1 else 2,"pen_to_index":pens}
    return {**model,"palettes":palettes,"assignments":mapping}


def metrics(tiles, model):
    pairs, reversals, chroma = [], [], []
    for n,tile in tiles.items():
        if not is_masonry(tile):
            continue
        a = model["assignments"][n]
        line = model["palettes"][str(a["line"])]
        c = {p:(int(raw,16),int(line[a["pen_to_index"][p]],16))
             for p,raw in tile["arcade_by_pen"].items()}
        chroma.extend(distance(raw,word,True) for raw,word in c.values())
        for (p,(raw,word)),(q,(other,target)) in combinations(c.items(),2):
            source_contrast = log_light(raw,False)-log_light(other,False)
            output_contrast = log_light(word,True)-log_light(target,True)
            pairs.append(abs(source_contrast-output_contrast))
            if abs(lab(raw,False)[0]-lab(other,False)[0]) >= 3 and source_contrast*output_contrast <= 0:
                reversals.append([n,p,q])
    return {"mean_log_luminance_ratio_error":round(mean(pairs),6),
            "max_log_luminance_ratio_error":round(max(pairs),6),"compared_pairs":len(pairs),
            "clear_shade_inversions":len(reversals),"inversions":reversals,"mean_delta_e00":round(mean(chroma),6)}


def check_lease(req, model, tiles, water, shared):
    consumers = {n:source for n,source in req.items() if n in tiles}
    f = animation_fixture({"tiles":tiles,"trajectory_consumers":consumers,
                           "animation_domains":water["animation_domains"],
                           "shared_pattern_pens_to_keep_separate":shared}, water["effective_tracks"])
    result = check_trajectory(f,model)
    assert result["status"] == "accepted"
    return result


def changed_words(old, new):
    return {f"{line}/{i}":[a,b] for line in old["palettes"]
            for i,(a,b) in enumerate(zip(old["palettes"][line],new["palettes"][line])) if a != b}


def frames(audit, model_before, model_after):
    _, ids, grid_a, grid_b = locate_usage(audit,read(REGIONS))
    grids = ({i:label(key) for key,i in ids.items()},grid_a,grid_b)
    panels, diagnoses = {}, {}
    for x in (3760,3920):
        p = pose(audit,FIRST,next(row for row in cases(audit,FIRST) if row[1]==x),192)
        a,b,ax,ay,bx,by = visible(audit,p)
        assert np.all(a)
        labels, uses = pixel_uses(audit,grids,p,a,ax,ay,bx,by)
        original = np.zeros((*a.shape,3),np.uint8)
        before, after = np.zeros_like(original), np.zeros_like(original)
        for pixel in np.unique(a):
            color = audit.color(int(pixel),"base",p["bank9_row"])["arcade_xbgr555"]
            original[a==pixel] = rgb_from_arcade(int(color,16))
        rows = []
        striped_words = set()
        for idx in np.unique(uses):
            name = labels[idx]
            for pen in np.unique(a[uses==idx]&15):
                mask = (uses==idx)&((a&15)==pen)
                bank = int(a[mask][0])>>4
                old = model_before["assignments"][name]
                new = model_after["assignments"][name]
                oi, ni = old["pen_to_index"][str(pen)],new["pen_to_index"][str(pen)]
                w = model_before["palettes"][str(old["line"])][oi]
                target = model_after["palettes"][str(new["line"])][ni]
                before[mask] = rgb_from_genesis(int(w,16))
                after[mask] = rgb_from_genesis(int(target,16))
                striped = bank==1 and pen==8
                blue = w=="0x0E40"
                if striped or blue or w=="0x040E":
                    yy,xx = np.where(mask)
                    if striped:
                        striped_words.add(target)
                    rows.append({"use":name,"source_bank":bank,"source_pen":int(pen),
                                 "source_word":audit.color(bank*16+int(pen),"base",3)["arcade_xbgr555"],
                                 "old":{"line":old["line"],"index":oi,"word":w},
                                 "corrected":{"line":new["line"],"index":ni,"word":target},
                                 "pixel_count":int(mask.sum()),
                                 "screen_bounds_inclusive":[int(xx.min()),int(yy.min()),int(xx.max()),int(yy.max())]})
        assert len(striped_words)==1
        assert all(row["corrected"]["word"]!="0x0E40" for row in rows)
        panels[x] = [Image.fromarray(i) for i in (original,before,after)]
        diagnoses[x] = {"pose":p,"examples":rows}
    return panels, diagnoses


def sheet(path, rows, scale):
    height = 42+sum(panels[0].height*scale+37 for _,panels in rows)
    width = 36+3*max(panels[0].width for _,panels in rows)*scale
    out = Image.new("RGB",(width,height),"#151e27")
    draw = ImageDraw.Draw(out)
    draw.text((12,10),"R3-S1 pre-fire masonry   |   original arcade, 0244, 0245",fill="white")
    y = 38
    for title, panels in rows:
        draw.text((10,y),title,fill="white")
        for col,(label_,pic) in enumerate(zip(("Original arcade","0244 candidate","0245 corrected candidate"),panels)):
            x = 10+col*(pic.width*scale+8)
            draw.text((x,y+14),label_,fill="white")
            out.paste(pic.resize((pic.width*scale,pic.height*scale), Image.Resampling.NEAREST),(x,y+29))
        y += panels[0].height*scale+37
    out.save(path)


def main():
    audit = Audit()
    before51, before52, before_late, water = map(read,(MID_51,MID_52,REQ,WATER))
    m51 = read(BRICK)["verification"]["candidate"]
    archive52 = read(OLD_MID)
    m52 = archive52["candidate"]
    late = read(OLD_LATE)["candidate"]
    t51 = {n:before51["tiles"][n] for n in m51["assignments"]}
    t52 = {n:before52["tiles"][n] for n in m52["assignments"]}
    tlate = before_late["prefire_ordinary_tiles"]
    colors = {b:sources(tlate,b) for b in (1,4)}
    assert len(colors[1])==len(colors[4])==11
    assert set(colors[1])==set(colors[4])
    early = fit_early(colors[1],m52["palettes"]["3"])
    assert early is not None
    indices = {p:i for p,(i,w) in early.items()}
    early_words = {p:w for p,(i,w) in early.items()}
    late1 = fit_late(colors[1],{})
    assert late1 is not None
    late_words = {p:w for p,(i,w) in late1.items()}
    shared_pens = sorted(p for p in colors[1] if colors[1][p]==colors[4][p])
    late4 = fit_late(colors[4],{p:late_words[p] for p in shared_pens})
    assert late4 is not None
    bank4_words = {p:w for p,(i,w) in late4.items()}

    # If two versions of the same physical pattern are sent to the same
    # line, both render the same contrast. These pens require opposite order.
    opposing = ["7","11"]
    d = {str(bank):lab(colors[bank]["7"],False)[0]-lab(colors[bank]["11"],False)[0]
         for bank in (1,4)}
    fixed = {"same_slot_equal_opaque_words_between_old_lines":[i for i in range(1,16)
             if late["palettes"]["2"][i]==late["palettes"]["3"][i]],
             "shared_exact_source_color_pens":shared_pens,"incompatible_on_same_line_pens":opposing,
             "source_lstar_difference_by_bank":d,"pair_example_uses":["A/1700/001","A/1700/004"]}
    assert not fixed["same_slot_equal_opaque_words_between_old_lines"]
    assert all(all(p in tlate[n]["arcade_by_pen"] for p in opposing) for n in fixed["pair_example_uses"])
    assert set(shared_pens) & set.intersection(*(set(tlate[n]["arcade_by_pen"]) for n in fixed["pair_example_uses"]))
    assert d["1"]>=3 and d["4"]<=-3

    new51 = revised_model(m51,t51,{1:early_words},indices)
    new52 = revised_model(m52,t52,{1:early_words},indices)
    new_late = revised_model({"palettes":m52["palettes"],"assignments":late["assignments"]},
                            tlate,{1:late_words,4:bank4_words},indices)
    shared = before51["shared_pattern_pens_to_keep_separate"]
    assert len(shared)==64
    stable = archive52["stable_indexed_mappings"].copy()
    initial_hashes = set(stable)
    audit_names = t51|t52|tlate
    modified_hashes = {t["indexed_pattern"] for t in audit_names.values() if is_masonry(t)}
    assert not modified_hashes & shared.keys()
    assert not (modified_hashes & {t["indexed_pattern"] for t in audit_names.values() if not is_masonry(t)})
    prior23 = read(PRIOR)["candidate"]
    assert not (modified_hashes & prior23["stable_indexed_mappings"].keys())

    for model, tiles in ((new51,t51),(new52,t52),(new_late,tlate)):
        for n,a in model["assignments"].items():
            digest = tiles[n]["indexed_pattern"]
            if digest in modified_hashes and is_masonry(tiles[n]):
                if digest in stable and stable[digest] != a["pen_to_index"]:
                    assert digest in initial_hashes
                stable[digest] = a["pen_to_index"]
            else:
                assert stable.setdefault(digest,a["pen_to_index"])==a["pen_to_index"]
    assert all(stable[h][p]!=stable[h][q] for h,ps in shared.items() for p,q in ps)
    for model,tiles in ((new51,t51),(new52,t52),(new_late,tlate)):
        assert all(stable[tiles[n]["indexed_pattern"]]==a["pen_to_index"] for n,a in model["assignments"].items())
    changed_early = changed_words(m52,new52)
    assert set(changed_early) <= {"3/3","3/4","3/5"}
    assert not changed_early.keys() & occupied({n:m52["assignments"][n] for n,t in t52.items()
                                                  if not is_masonry(t)}).keys()
    tc = transition_proof(audit,prior23,before51,new51["assignments"])
    # The old background is still selected up to the opaque-ring commit.
    # A checkpoint rebuild always begins on the earlier configuration.
    assert all(is_masonry(t) or not t["arcade_by_pen"] for t in tlate.values())
    checks = {"archived":preceding_checks(m52,water),
              "corrected_51_52":check_lease(before51["original_trajectory_consumers"],new51,t51,water,shared),
              "corrected_52_53":check_lease(before52["waterfall_consumers"],new52,t52,water,shared),
              "corrected_prefire":check({"tiles":tlate,"protected_lines":{}},new_late)}
    assert checks["corrected_prefire"]["status"]=="accepted"
    bounds = before_late["ring_and_lock_boundaries_by_seed"]
    for seed,row in bounds.items():
        seed = int(seed)
        n = row["opaque_from_publication"]
        for front in range(n,row["last_full_prefire_frontier"]+1):
            assert np.all(audit.a_ring(seed,front))
        assert np.all(audit.a_ring(seed,n)>>4 == 1)
        assert n > before52["waterfall_release_by_seed"][str(seed)]["release_at"]
    all_forms = forms(read(CAVE),water)|audit_names
    inventory = encoding_counts(audit,all_forms,{"stable_indexed_mappings":stable})
    aliases = {n:u["native_indexed_8x8_sha256"] for n,u in read(CONSTRAINTS)["uses"].items()
               if n not in audit_names and u["native_indexed_8x8_sha256"] in modified_hashes}
    quality = {"0244":metrics(tlate,late),"0245":metrics(tlate,new_late),
               "entrance_archived_51_52":metrics(t51,m51),
               "entrance_archived_52_53":metrics(t52,m52),
               "entrance_corrected_51_52":metrics(t51,new51),
               "entrance_corrected_52_53":metrics(t52,new52)}
    assert quality["0245"]["clear_shade_inversions"]==0
    panels, evidence = frames(audit,late,new_late)
    preview_rows = [(f"A X {x}, Y 192",images) for x,images in panels.items()]
    sheet(PREVIEW,preview_rows,2)
    details = [("Background masonry, A X 3760",[im.crop((8,0,152,88)) for im in panels[3760]]),
               ("Sloped masonry, A X 3920",[im.crop((248,14,320,96)) for im in panels[3920]])]
    sheet(DETAIL,details,4)
    result = {"status":"verified_offline_pending_visual_review",
              "source_sha256":{p.name:sha256(p.read_bytes()).hexdigest()
                               for p in (MID_51,MID_52,BRICK,OLD_MID,REQ,OLD_LATE,WATER,PRIOR)},
              "fixed_word_conflict":fixed,"same_index_by_source_pen":indices,
              "source_arcade_by_pen":{b:{p:hexword(w) for p,w in a.items()} for b,a in colors.items()},
              "corrected_words_by_pen":{"entrance_bank1":{p:hexword(w) for p,w in early_words.items()},
                                        "prefire_bank1":{p:hexword(w) for p,w in late_words.items()},
                                        "prefire_bank4":{p:hexword(w) for p,w in bank4_words.items()}},
              "models":{"51_52":new51,"52_53_qualified":new52,"53_54_prefire":new_late},
              "stable_indexed_mappings":stable,"reindexed_masonry_pattern_hashes":sorted(modified_hashes),
              "out_of_scope_aliases_requiring_same_index_map":aliases,
              "indexed_pattern_inventory":inventory,
              "all_64_exterior_separations_preserved":True,"checks":checks,"quality":quality,
              "incoming_palette_changes_against_0241":changed_early,
              "full_opacity_palette_change_from_entrance":changed_words(new52,new_late),
              "prefire_word_changes_against_0244":changed_words(late,new_late),
              "entrance_transition":tc,"full_opacity_boundary":bounds,
              "pixel_diagnostics":evidence,"fire_boundary_preserved":before_late["fire"]["first_reference_exposure"],
              "fire_optimized":False}
    save(RESULT,result)
    print(result["status"],"masonry hashes",len(modified_hashes),
          "inversions",quality["0244"]["clear_shade_inversions"],"->",quality["0245"]["clear_shade_inversions"],
          "mean ratio error",quality["0244"]["mean_log_luminance_ratio_error"],"->",
          quality["0245"]["mean_log_luminance_ratio_error"])


if __name__ == "__main__":
    main()
