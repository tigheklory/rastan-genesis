#!/usr/bin/env python3
"""Generate direct two-index R3-S1 flame artwork and phase-accurate previews."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import ceil

import numpy as np
from PIL import Image, ImageDraw

from build_r3s1_color_atlas import Audit, COMBINED, ROOT, SPRITES, composite, load, sprite_tile, sprites
from audit_r3s1_layer_a import atomic_write
from analyze_graphics import rgb_from_genesis
from audit_r3s1_midpoint_53_54 import REQ as FIRE_BOUNDARY
from correct_r3s1_masonry import RESULT as MASONRY
from extract_r3s1_tile_constraints import OUTPUT as CONSTRAINTS, label
from solve_terrain_palette import lab

OUT = ROOT / "r3s1_two_color_flame_optimization"
EDITOR = ROOT / "subround_corpus/PAL-R3-S1-PLANEA-OUTDOOR/plane_a_uses.json"
MODE8 = COMBINED / "mode8_supplement.json"
ENTITY = SPRITES / "entities/hazard.r3.0224.json"
A_CODES = range(0x093A,0x094A)
A_BANK, S_BANK = 0x16, 0x30
RAMP = (0x006E,0x00EE)
ORANGES = (0x004E,0x006E,0x008E,0x00AE)


def digest(data):
    return sha256(data).hexdigest()


def word(value):
    return f"0x{value:04X}"


def hist(indexed):
    return {str(p):int(c) for p,c in enumerate(np.bincount(indexed.reshape(-1),minlength=16)) if c}


def packed(indexed):
    flat = indexed.reshape(-1)
    return ((flat[::2]<<4)|flat[1::2]).tobytes()


def indexed_remap(indexed, groups):
    lut = np.zeros(16,dtype=np.uint8)
    for p,i in groups.items():
        lut[p] = i
    assert {int(p) for p in np.unique(indexed) if p} <= groups.keys()
    result = lut[indexed]
    assert np.array_equal(result==0,indexed==0)
    assert np.max(result) <= 2
    return result


def group(entry):
    # Keep amber pixels in the warm group so that the assembled terrain
    # still shows the darker flame streaks. Pale gold, yellow and white
    # are the bright group.
    return 2 if entry["arcade_rgb8"][1] >= 231 else 1


def phase_plan(source_rows, population, groups):
    means = [{i:sum(lab(int(row[p]["arcade_xbgr555"],16),False)[0]*population[p]
                    for p in groups if groups[p]==i)/sum(population[p] for p in groups if groups[p]==i)
              for i in (1,2)} for row in source_rows]
    names = ("initializer","mode8_row_0","mode8_row_1","mode8_row_2")
    states = {}
    for n,(name,row) in enumerate(zip(names,source_rows)):
        desired = lab(RAMP[0],True)[0]+means[n][1]-means[0][1]
        red = min(ORANGES,key=lambda value:abs(lab(value,True)[0]-desired))
        colors = (red,RAMP[1])
        states[name] = {
            "candidate_palette_words":list(map(word,colors)),
            "source_weighted_lstar_by_stable_group":{i:round(v,4) for i,v in means[n].items()},
            "source_red_role_disagreement_pixels":sum(population[p] for p in groups if groups[p]!=group(row[p])),
            "source_pens_with_role_disagreement":[p for p in sorted(groups) if groups[p]!=group(row[p])],
            "source_distinct_opaque_words":len({row[p]["arcade_xbgr555"] for p in groups}),
        }
    assert states["initializer"]["candidate_palette_words"] == states["mode8_row_0"]["candidate_palette_words"]
    for row in range(3):
        states[f"held_after_row_{row}"] = {"retains":f"mode8_row_{row}","candidate_palette_words":
                                          states[f"mode8_row_{row}"]["candidate_palette_words"]}
    signatures = defaultdict(list)
    for p in sorted(groups):
        signatures["".join(str(group(row[p])) for row in source_rows[1:])].append(p)
    # A stable pen that maps to the same output index shares one role
    # trajectory with every other pen at that index, even if roles swap.
    assert len(signatures)>2
    return states,dict(signatures)


def terrain_corpus(audit, constraints):
    by_hash = defaultdict(list)
    for use in load(EDITOR):
        by_hash[use["physical_pattern"]].append(use)
    order = sorted(by_hash.items(),key=lambda pair:min(u["tile_code"] for u in pair[1]))
    result = {}
    for idx,code in zip(range(462,478),A_CODES):
        hash_atlas, aliases = order[idx]
        name = label(("A",code,A_BANK))
        use = constraints["uses"][name]
        raw = audit.patterns[code]
        hashed = digest(packed(raw))
        assert hashed == hash_atlas == use["native_indexed_8x8_sha256"]
        assert {(u["tile_code"],int(u["palette_bank_hex"],16)) for u in aliases} == {(code,A_BANK)}
        assert set().union(*(set(u["records"]) for u in aliases))=={54,55,56}
        placements = [[record,x,y,attr>>14,addr] for record in (54,55,56)
                      for x,y,tile,attr,addr in audit.a_data[record]["backing_map_cells"]
                      if tile==code and attr&511==A_BANK]
        result[code] = {"physical_id":f"A-{idx:04}","logical_usage":name,"source_bank":word(A_BANK),
                        "rom_region_byte_offset":code*32,"source_sha256":hashed,"placements":placements}
    return result


def sprite_corpus():
    source = load(ENTITY)
    assert digest(sprites.PC090OJ)==source["pc090oj_sha256"]
    applicable = [f for f in source["frames"] if f["pieces"] and
                  all(p["bank"]==S_BANK for p in f["pieces"])]
    excluded = [f for f in source["frames"] if f not in applicable]
    assert {(f["compositor"],f["animation"]) for f in applicable} == (
        {(0,n) for n in range(0x7B,0x87)}|{(2,n) for n in range(7,11)})
    assert len(excluded)==4 and all(f["visual_qualification"]=="conditional_generic_retirement" for f in excluded)
    palette = {int(k)&15:v for k,v in source["entries"].items() if int(k)>>4==S_BANK}
    assert set(palette)=={3,4,5,6,7}
    return source,applicable,excluded,palette


def pattern_output(raw, reduced, row, ordinal, source_rows, block):
    generated = packed(reduced)
    assert len(generated)==block
    return {**row,"candidate_byte_offset":ordinal*block,"candidate_sha256":digest(generated),
            "candidate_indexed_4bpp_hex":generated.hex(),"source_pen_histogram":hist(raw),
            "candidate_index_histogram":hist(reduced),
            "original_opaque_color_counts":[len({p[int(i)]["arcade_xbgr555"]
                                                for i in np.unique(raw) if i!=0}) for p in source_rows],
            "candidate_opaque_colors":len(set(reduced.flat)-{0})}


def image(indexed, colors):
    lut = np.zeros((16,4),dtype=np.uint8)
    for pen,rgb in colors.items():
        lut[pen] = (*rgb,255)
    return Image.fromarray(lut[indexed],"RGBA")


def checker(canvas, x, y, image_, scale):
    w,h = image_.width*scale,image_.height*scale
    if not w or not h:
        return
    xx,yy = np.meshgrid(np.arange(w),np.arange(h))
    shade = np.where(((xx//(4*scale))^(yy//(4*scale)))&1,70,50).astype(np.uint8)
    canvas.paste(Image.fromarray(np.repeat(shade[:,:,None],3,axis=2)),(x,y))
    scaled = image_.resize((w,h),Image.Resampling.NEAREST)
    canvas.paste(scaled,(x,y),scaled)


def contact(path, sections, scale, columns):
    """Each card places original and candidate at equal pixel scale."""
    w = max(im.width for _,rows in sections for _,im,_ in rows)
    h = max(im.height for _,rows in sections for _,im,_ in rows)
    heading = f"R3-S1 flame artwork | original on left, two-color on right | {scale}x"
    measure = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    label_width = max(measure.textbbox((0, 0), label_)[2]
                      for _, rows in sections for label_, _, _ in rows)
    title_width = max(measure.textbbox((0, 0), title)[2]
                      for title in [heading, *(title for title, _ in sections)])
    card_w = max(2*w*scale+25, label_width+12)
    card_h = h*scale+36
    height = 33+sum(25+ceil(len(rows)/columns)*card_h for _,rows in sections)
    canvas = Image.new("RGB",(max(columns*card_w,title_width)+24,height),"#1a232d")
    draw = ImageDraw.Draw(canvas)
    draw.text((12,8),heading,fill="white")
    top = 31
    for title,rows in sections:
        draw.text((12,top),title,fill="#ffce90")
        top += 23
        for i,(label_,before,after) in enumerate(rows):
            r,c = divmod(i,columns)
            x,y = 12+c*card_w,top+r*card_h
            draw.text((x,y),label_,fill="white")
            checker(canvas,x,y+17,before,scale)
            checker(canvas,x+w*scale+9,y+17,after,scale)
        top += ceil(len(rows)/columns)*card_h+2
    canvas.save(path)


def compare(indexed, mapping, source, words):
    original = image(indexed,{p:v["arcade_rgb8"] for p,v in source.items() if p})
    reduced = image(indexed_remap(indexed,mapping),
                    {i:rgb_from_genesis(v) for i,v in enumerate(words,1)})
    assert original.getchannel("A").tobytes()==reduced.getchannel("A").tobytes()
    return original,reduced


def build():
    audit = Audit()
    mode, constraints, masonry, boundary = map(load,(MODE8,CONSTRAINTS,MASONRY,FIRE_BOUNDARY))
    entity, sprite_frames, excluded, sprite_palette = sprite_corpus()
    assert digest(audit.maincpu)==entity["maincpu_sha256"]
    base = mode["base"]
    rows = [base,*[row["entries"] for row in mode["mode8_rows"]]]
    assert [v["arcade_xbgr555"] for v in base]==[v["arcade_xbgr555"] for v in rows[1]]
    for row in [*rows,sprite_palette.values()]:
        for entry in row:
            address = int(entry["rom_address"],16)
            assert int.from_bytes(audit.maincpu[address:address+2],"big")==int(entry["rom_0rgb"],16)
    terrain_groups = {p:group(base[p]) for p in range(1,16)}
    sprite_groups = {p:group(e) for p,e in sprite_palette.items()}
    assert sprite_groups=={3:1,4:1,5:2,6:2,7:2}
    population = Counter(map(int,audit.patterns[A_CODES.start:A_CODES.stop].flat))
    phases, signatures = phase_plan(rows,population,terrain_groups)
    assert sum(population.values())==1024 and 0 not in population

    terrain = terrain_corpus(audit,constraints)
    assert not ({v["source_sha256"] for v in terrain.values()} & masonry["stable_indexed_mappings"].keys())
    assert {v["logical_usage"] for v in terrain.values()}==set(boundary["fire"]["uses"])
    for i,(code,metadata) in enumerate(terrain.items()):
        raw = audit.patterns[code]
        terrain[code] = pattern_output(raw,indexed_remap(raw,terrain_groups),metadata,i,rows,32)

    codes = sorted({p["tile"] for frame in sprite_frames for p in frame["pieces"]})
    spr = {}
    for i,code in enumerate(codes):
        raw = sprite_tile(code)
        original_bytes = sprites.PC090OJ[code*128:(code+1)*128]
        assert packed(raw)==original_bytes
        spr[code] = pattern_output(raw,indexed_remap(raw,sprite_groups),{
            "source_bank":word(S_BANK),"rom_region_byte_offset":code*128,
            "source_sha256":digest(original_bytes)},i,[sprite_palette],128)
    sprite_sections = defaultdict(list)
    frames = {}
    for frame in sprite_frames:
        indexed = composite(frame["pieces"])&15
        reduced = indexed_remap(indexed,sprite_groups)
        identifier = "%d/$%02X" % (frame["compositor"],frame["animation"])
        frames[identifier] = {**{k:frame[k] for k in ("base","compositor","animation","hazard_sequence",
                     "program_rom_address","candidate_live_cursors","pieces")},
                     "size_wh":[indexed.shape[1],indexed.shape[0]],"source_pen_histogram":hist(indexed),
                     "candidate_index_histogram":hist(reduced),"opaque_pixels":int(np.count_nonzero(indexed)),
                     "original_opaque_colors":len(set(indexed.flat)-{0}),
                     "candidate_opaque_colors":len(set(reduced.flat)-{0}),
                     "source_composite_indexed_sha256":digest(indexed.astype(np.uint8).tobytes()),
                     "candidate_composite_indexed_sha256":digest(reduced.tobytes())}
        sprite_sections[frame["hazard_sequence"]].append((identifier,*compare(indexed,sprite_groups,sprite_palette,RAMP)))
    assert frames["0/$7D"]["opaque_pixels"]==1333
    assert frames["0/$7D"]["candidate_index_histogram"]["1"]==483

    # Assemble the first 32x160 flame from its real record-54 cells.
    block = np.zeros((160,32),dtype=np.uint8)
    cells = []
    for x,y,code,attr,_ in audit.a_data[54]["backing_map_cells"]:
        if 20<=x<24 and 44<=y<64:
            assert code in terrain and attr&511==A_BANK
            raw = audit.patterns[code]
            if attr&0x4000:
                raw=raw[:,::-1]
            if attr&0x8000:
                raw=raw[::-1,:]
            xx,yy = (x-20)*8,(y-44)*8
            block[yy:yy+8,xx:xx+8]=raw
            cells.append([x,y,word(code),attr>>14])
    assert len(cells)==80
    terrain_sections, assembled = [], []
    for name,state_index,title in (
        ("initializer",0,"Initializer = active row 0 = held row 0"),
        ("mode8_row_1",2,"Active row 1 / held after row 1"),
        ("mode8_row_2",3,"Active row 2 / held after row 2"),
    ):
        words = tuple(int(w,16) for w in phases[name]["candidate_palette_words"])
        row = dict(enumerate(rows[state_index]))
        cards = [("A-%04d / $%04X" % (i,code),*compare(audit.patterns[code],terrain_groups,row,words))
                 for i,code in zip(range(462,478),terrain)]
        terrain_sections.append((title,cards))
        assembled.append((title,*compare(block,terrain_groups,row,words)))

    OUT.mkdir(parents=True,exist_ok=True)
    for name,records in (("terrain",terrain),("sprite",spr)):
        payload = b"".join(bytes.fromhex(r["candidate_indexed_4bpp_hex"]) for r in records.values())
        for rec in records.values():
            start = rec["candidate_byte_offset"]
            raw = bytes.fromhex(rec["candidate_indexed_4bpp_hex"])
            assert payload[start:start+len(raw)]==raw
        (OUT/f"{name}_two_color_4bpp.bin").write_bytes(payload)
    report = {
        "schema":"r3s1_two_color_flames_v1",
        "source_sha256":{p.name:digest(p.read_bytes()) for p in
                         (EDITOR,MODE8,ENTITY,CONSTRAINTS,MASONRY,FIRE_BOUNDARY)},
        "original_rom_sha256":{"maincpu":digest(audit.maincpu),"pc080sn":digest(audit.pixels.tobytes()),
                               "pc090oj":digest(sprites.PC090OJ)},
        "status":"two_color_candidate_pending_visual_review",
        "index_semantics":{"0":"transparent","1":"red_orange_group","2":"yellow_group",
                           "scope":"Art indices only. No CRAM line, slot or runtime allocation."},
        "common_initializer_palette_words":list(map(word,RAMP)),
        "terrain":{
            "source_rows":rows,"source_state_order":["initializer","active_0","active_1","active_2"],
            "source_pen_to_index":{0:0,**terrain_groups},"source_pen_counts":dict(population),
            "candidate_trajectories":phases,"unmerged_source_role_trajectories":signatures,
            "grouping_basis":"Initializer green channel >=231 goes to yellow. Amber remains in the warm group "
                             "to retain the darker streaks in the assembled flame.",
            "source_writer":{"activation_routes":mode["actor_routes"],"stops":mode["one_shot_stops"],
                             "reset":mode["reset"],"row_period_ticks":8,"clock_period_ticks":24,
                             "sparse_rows":mode["mode8_rows"],
                             "owner_arcade_pc":["0x059962","0x059AD4"],
                             "disabled_holds_last_state_and_clock":True},
            "patterns":{word(c):v for c,v in terrain.items()},
            "records":[54,55,56],"first_exposure_unchanged":boundary["fire"]["first_reference_exposure"],
            "assembled_record_54_cells":cells,
        },
        "sprite":{"source_pen_to_index":{0:0,**sprite_groups},"source_palette":sprite_palette,
                  "source_bank":word(S_BANK),"source_entity":entity["entity"],
                  "candidate_palette_words":list(map(word,RAMP)),
                  "palette_scope":"Static bank $30 for these alternatives. Sprite motion remains the original selector cycle.",
                  "frames":frames,"excluded_retirement_selectors":[word(f["animation"]) for f in excluded],
                  "patterns":{word(c):v for c,v in spr.items()}},
        "physical_pattern_counts":{
            k:{"source_code_count":len(v),"distinct_source_hashes":len({t["source_sha256"] for t in v.values()}),
               "distinct_candidate_hashes":len({t["candidate_sha256"] for t in v.values()})}
            for k,v in (("pc080sn",terrain),("pc090oj",spr))},
        "verification":{"preserved_transparency_masks":True,"phase_specific_graphics_copies":0,
                        "dithering":False,"production_packing_performed":False},
    }
    atomic_write(OUT/"flame_candidate.json",json.dumps(report,indent=2)+"\n")
    for scale in (1,4):
        contact(OUT/f"terrain_patterns_{scale}x.png",terrain_sections,scale,4)
        contact(OUT/f"terrain_assembled_{scale}x.png",[("Backing record 54, columns 20 to 23 and rows 44 to 63",assembled)],scale,3)
        contact(OUT/f"sprite_alternatives_{scale}x.png",list(sprite_sections.items()),scale,2)
    print("PASS",report["physical_pattern_counts"])
    print("terrain remap",terrain_groups,"active tracks",
          [state["candidate_palette_words"] for state in list(phases.values())[:4]])


if __name__=="__main__":
    build()
