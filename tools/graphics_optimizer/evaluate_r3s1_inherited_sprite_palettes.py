#!/usr/bin/env python3
"""R3-S1 entry sprite comparisons with frozen authored R1-S1 CRAM words."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations
from pathlib import Path
from struct import unpack

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from analyze_graphics import rgb_from_arcade, rgb_from_genesis
from audit_r3s1_combined import Audit
from audit_r3s1_layer_b import progression
from audit_r3s1_pc090oj import ROM, palette as arcade_palette
from build_r3s1_color_atlas import flips, selector_text, sprite_tile
from extend_r3s1_midpoint_52_53 import a_frontier, pose, visible
from fit_r3s1_midpoint_59_materials import render
from optimize_r3s1_brick_transition import REGIONS, label, locate_usage, read, save
from solve_terrain_palette import distance, lab

REPO = Path(__file__).resolve().parents[2]
ASSETS = REGIONS.parent.parent
TERRAIN = REGIONS.parent / "consolidated_terrain"
OUT = REGIONS.parent / "sprite_palette_inherited_entry"
CORPUS = ASSETS / "r3s1_pc090oj_color_audit"
PROFILE = ASSETS / "editor_policy" / "Test_2_0.json"
CTX = "context:gameplay.r01.p01"
EFFECTS = "unassigned_warm_effects"

# Body and weapons are independently published existing pieces, with one line per piece.
# Keep an authored enemy map coherent across its Splat and child projectile.
ACTORS = {
    "player.rastan": ("Rastan", "object:player.rastan"),
    "weapon.sword": ("Sword", "object:weapon.sword"),
    "weapon.axe": ("Axe · carried equipment", "object:weapon.axe"),
    "weapon.hammer": ("Hammer · carried equipment", "object:weapon.hammer"),
    "weapon.fire_sword": ("Fire Sword · carried equipment", "object:weapon.fire_sword"),
    "enemy.field.family0": ("Lizardman", "usage:lizardman:bank0x36"),
    "enemy.field.family1": ("Chimera", "usage:chimera:bank0x34"),
    "effect.family1.attack_child": ("Chimera projectile / retirement", "usage:chimera:bank0x34"),
    "effect.player_hit_aux": ("Player hit effect", "object:player.rastan"),
    "effect.field_attack_contact": ("Lizardman attack contact", EFFECTS),
    "effect.ordinary_death": ("Ordinary enemy death", EFFECTS),
    "effect.player_fire_shots": ("Carried Fire Sword projectile", EFFECTS),
    "reward.kind11": ("Kind-11 Chimera reward", "object:item.reward.kind11"),
}


def digest(data):
    return sha256(data).hexdigest()


def pack(pixels):
    data = pixels.reshape(-1)
    return bytes((data[::2] << 4) | data[1::2])


def cell_payload(code, mapping):
    pixels = sprite_tile(code)
    table = np.arange(16, dtype=np.uint8)
    for p, idx in mapping.items():
        table[p] = idx
    native = table[pixels]
    assert np.array_equal(pixels == 0, native == 0)
    return b"".join(pack(native[y:y+8, x:x+8]) for x in (0, 8) for y in (0, 8))


def inherited():
    authored = read(PROFILE)
    parent = PROFILE.with_name("Test.json")
    assert authored["parent"] == read(parent)["profile_id"] == "Test"
    keys = ("context:gameplay", "context:gameplay.r01", CTX, "PAL-R1-S1-PLANEA-OUTDOOR", "PAL-R1-S1-PC090OJ")
    words = {line: authored["target_palette_lines"][line].copy() for line in (0,1)}
    overlays = {}
    decisions = authored["usage_palette_mappings"].copy()
    for key in keys:
        data = authored["context_policies"].get(key, {})
        overlay = {line:data.get("tpl", {}).get(str(line), {}) for line in (0,1)}
        if any(overlay.values()):
            overlays[key] = overlay
        for line, delta in overlay.items():
            for i, w in delta.items():
                words[line][int(i)] = w
        decisions.update(data.get("usage_palette_mappings", {}))
    export = REPO / "build/palette_export/cram/PAL-R1-S1-PLANEA-OUTDOOR.bin"
    expected = unpack(">32H", export.read_bytes()[:64])
    assert [i for line in (0,1) for i,x in enumerate(words[line]) if x is None] == [0]
    words[1][0] = f"0x{expected[16]:04X}"
    assert tuple(int(x,16) for line in (0,1) for x in words[line]) == expected
    assert words[1][0] == "0x0000"
    consolidated = read(TERRAIN / "terrain_configurations.json")["configurations"]
    assert all(c["effective_cram"]["0"] == words[0] for c in consolidated.values())
    save(OUT / "inherited_cram.json", {"profile": str(PROFILE.relative_to(REPO)),
         "profile_sha256": digest(PROFILE.read_bytes()), "parent": str(parent.relative_to(REPO)),
         "parent_sha256": digest(parent.read_bytes()), "context_overlay": overlays,
         "cram_export": str(export.relative_to(REPO)), "cram_export_sha256": digest(export.read_bytes()),
         "transparent_L1_index0_from_export": True, "effective_words": words,
         "R3S1_Terrain_L0_matches": True, "publish_profiles": False,
         "L0_automatic_optimization": False, "L0_manual_user_editability": True})
    return {line:tuple(int(v,16) for v in words[line]) for line in (0,1)}, decisions


def workload(audit):
    initial = read(REGIONS.parent / "initial_cave_requirements.json")["configurations"]
    midpoint = initial["46-47"]["viewport_center_source_x_half_open"][1]
    r3_end = next(r for r in progression(audit.maincpu,46) if r[1]+176 == midpoint)
    assert (r3_end[0], a_frontier(r3_end[1])) == (47,55)
    assert ROM[0x04AE28:0x04AE2E] == bytes.fromhex("0c6d000f10cc")
    # Even bat/type-12 artwork is outside the bound because live 48 starts at 64.
    assert 55 < 15*4 < 64
    assert ROM[0x050234:0x050238] == bytes.fromhex("610002bc")
    assert ROM[0x0504F2:0x0504F8] == bytes.fromhex("066d0c00013a")
    assert ROM[0x0504B6:0x0504BC] == bytes.fromhex("3b7c000112fa")
    sample = read(CORPUS / "record_46.json")
    assert sample["schedule_live_cursor"] == r3_end[0]
    eligible = {n:read(CORPUS / "entities" / f"{n}.json") for n in ACTORS}
    for n, e in eligible.items():
        assert n in sample["decoded_frame_alternatives_by_entity"]
        assert e["maincpu_sha256"] == digest(ROM)
        assert all(f["pieces"] for f in e["frames"])
    save(OUT / "workload.json", {
        "natural_seed": 46, "midpoint_47_source_center_x": midpoint,
        "unit_step_first_arrival": {"A_x": r3_end[1], "A_publication": 55, "B_publication": r3_end[3], "live_cursor": 47},
        "range": "entry through first midpoint-47 arrival; returning from later progression is outside scope",
        "field_schedule": sample["field_schedule"], "field_lifecycle_alternatives": sample["exclusive_decoded_lifecycle_choices_by_schedule_slot"],
        "audit_entity_file_sha256": {
            n: digest((CORPUS/"entities"/f"{n}.json").read_bytes()) for n in eligible},
        "eligible": {n: {"name": ACTORS[n][0], "frames": d["frame_count"], "evidence": d["origin"],
                         "source_palette_entries": d["used_entries_across_decoded_frames"],
                         "piece_count_by_frame": [len(f["pieces"]) for f in d["frames"]]}
                     for n,d in eligible.items()},
        "conditional": {
            "equipment": "Default sword on fresh initialization. Natural round reentry type 2 takes $050234->$0504F2 and keeps prior selector/timer. Carry alternatives are mutually exclusive; no pickup grant in this aperture.",
            "reward": "Kind 11 is a scheduled Chimera slot replacement on death; no extra surviving enemy in the same slot.",
            "field_attack_effects": sample["field_auxiliary_alternatives"],
            "ordinary_death_and_hit": "Only on the corresponding live field/player state. No parked constructor alternative.",
            "Splat": "The eligible family files already carry their own live bank-qualified Splat. The global bank-$30 generic burst is not placed by the scheduled parents in this scope.",
        },
        "excluded": {
            "type13": "$04AE28 requires group 15 at live 47, A publication 60, beyond first midpoint 47",
            "bat_group_and_pickup": "first source gate at live cursor 48",
            "scripted_hazards": "no scoped source marker, actor lifetime or eligible arm route",
            "parked_and_retired": "use the saved live-selector domain and owner lifetime; no parked templates or stale entries",
        }})
    return eligible


def populations(entities):
    pools = defaultdict(Counter)
    observed = defaultdict(set)
    for name, source in entities.items():
        owner = ACTORS[name][1]
        for f in source["frames"]:
            current = set()
            for p in f["pieces"]:
                for pen, count in p["nonzero_pixel_counts"].items():
                    key = p["bank"]*16 + int(pen)
                    pools[owner][key] += count
                    current.add(key)
            observed[owner].update(combinations(sorted(current),2))
    return pools, observed


def original_word(key):
    bank, pen = divmod(key, 16)
    return int(arcade_palette(bank - 0x30, pen)["arcade_xbgr555"],16)


def fixed_fit(counts, pairs, words):
    """Stable pen map with moderate material and shade penalties on a fixed line."""
    order = sorted(counts, key=lambda k:(lab(original_word(k),False)[0],k))
    slots = {i:w for i,w in enumerate(words) if i}
    result = [(0.0, ())]
    for x,k in enumerate(order):
        original = original_word(k)
        candidates = [i for i,w in slots.items() if original != 0 or w == 0]
        if not candidates:
            return None
        choices = []
        weight = 1 + np.sqrt(counts[k] / max(counts.values()))
        for i in candidates:
            native = slots[i]
            d = distance(original,native,True)
            luminance = lab(original,False)[0] - lab(native,True)[0]
            weight_cost = weight * (d*d + 0.18*luminance*luminance)
            penalties = []
            for p in order[:x]:
                a = original_word(p)
                arc = lab(original,False)[0] - lab(a,False)[0]
                same_frame = tuple(sorted((p,k))) in pairs
                penalties.append({j:(0 if a == original else
                                     (28 if same_frame else 7) * (w == native) +
                                     (65 if same_frame else 15) * (arc >= 3 and lab(w,True)[0] > lab(native,True)[0]))
                                  for j,w in slots.items()})
            for cost, assigned in result:
                choices.append((cost + weight_cost + sum(p[j] for p,j in zip(penalties,assigned)), assigned+(i,)))
        result = sorted(choices)[:120]
    cost, selection = result[0]
    return dict(zip(order,selection))


def mapping_options(entities, palettes, authored):
    pools, observed = populations(entities)
    options = {}
    for owner, counts in pools.items():
        candidates = {}
        preferred = "fixed_L0"
        if owner in authored:
            entry = authored[owner]
            bank_set = {k >> 4 for k in counts}
            assert len(bank_set) == 1 and entry["line"] in (0,1)
            explicit = entry["index_map"]
            missing = {k for k in counts if str(k&15) not in explicit}
            mapping = {k:explicit.get(str(k&15), k&15) for k in counts}
            for k in mapping:
                bank, pen = divmod(k,16)
                r1pool = ROM[0x03BA88+bank-0x30]
                source = 0x04FD02+32*r1pool+2*pen
                assert int.from_bytes(ROM[source:source+2],"big") == int(arcade_palette(bank-0x30,pen)["rom_0rgb"],16)
            candidates["inherited"] = {"line": entry["line"], "mapping": mapping, "provenance": owner,
                                       "index_passthrough_source_keys": sorted(missing)}
            preferred = "inherited"
            if missing:
                assert owner.startswith("object:weapon.") and bank_set == {0x33} and entry["line"] == 0
                body = authored["object:player.rastan"]["index_map"]
                completion = mapping | {k:body[str(k&15)] for k in missing}
                if completion != mapping:
                    candidates["shared_bank_completion"] = {
                        "line": 0, "mapping": completion, "provenance": "authored weapon with missing bank-$33 pens from the authored body map",
                        "completion_source_keys": sorted(missing)}
                    preferred = "shared_bank_completion"
        for line, words in palettes.items():
            if preferred == "shared_bank_completion":
                break
            if any(v["line"] == line for v in candidates.values()):
                continue
            if (mapping := fixed_fit(counts, observed[owner], words)) is not None:
                candidates[f"fixed_L{line}"] = {"line": line, "mapping": mapping, "provenance": "coherent fixed-word mockup"}
        # Keep the authored choice wherever it exists. A provisional warm effect
        # comparison uses the familiar L0 warm ramp, subject to visual review.
        options[owner] = {"primary": preferred,
                          "choices": candidates}
    return options


def metrics(frames, item, palettes):
    line, mapping = item["line"], item["mapping"]
    target = palettes[line]
    depths, inverted = {}, set()
    error, pixels = 0.0, 0
    for i, frame in enumerate(frames):
        keys = set()
        for piece in frame["pieces"]:
            for pen, n in piece["nonzero_pixel_counts"].items():
                key = piece["bank"]*16 + int(pen)
                keys.add(key)
                assert 1 <= mapping[key] <= 15
                word = original_word(key)
                if word == 0:
                    assert target[mapping[key]] == 0
                error += n * distance(word,target[mapping[key]],True)
                pixels += n
        source = {original_word(k) for k in keys}
        native = {target[mapping[k]] for k in keys}
        if len(native) < len(source):
            depths[i] = len(source) - len(native)
        for a,b in combinations(sorted(keys),2):
            delta = lab(original_word(a),False)[0] - lab(original_word(b),False)[0]
            out = lab(target[mapping[a]],True)[0] - lab(target[mapping[b]],True)[0]
            if abs(delta) >= 3 and delta*out < 0:
                inverted.add((a,b))
    return {"selected_line": line, "used_nonzero_indices": sorted(set(mapping.values())),
            "frames_with_opaque_color_loss": depths, "unique_clear_inverted_pairs": sorted(inverted),
            "mean_delta_E00_pixel_weighted": round(error/max(pixels,1),3)}


def catalog(entities, options, palettes):
    region = REPO / "build/regions"
    editor = (region / "pc090oj_editor.bin").read_bytes()
    manifest = read(region / "pc090oj_editor_manifest.json")
    assert manifest["profile_sha256"] == digest(PROFILE.read_bytes())
    raw_native = (REPO / "build/pc090oj_genesis.bin").read_bytes()
    primary_by_digest, reuse = {}, {}
    available = defaultdict(list)
    for i in range(0,len(editor),128):
        available[digest(editor[i:i+128])].append(i // 128)
    native_sources = {digest(raw_native[i:i+128]): i//128 for i in range(0,len(raw_native),128)}
    source_reuse = {}
    variants = {}
    for entry in manifest["entries"]:
        start = 128 * entry["region_cell"]
        assert digest(editor[start:start+128]) == entry["cell_sha256"]
        variants[entry["code"],int(entry["bank"],16)] = entry["region_cell"]
    report = {}
    for name, source in entities.items():
        owner = ACTORS[name][1]
        options_for_owner = options[owner]
        report[name] = {"primary": options_for_owner["primary"], "choices": {},
                        "arcade_publication_frames": []}
        for choice, data in options_for_owner["choices"].items():
            report[name]["choices"][choice] = metrics(source["frames"], data, palettes)
        selected = options_for_owner["choices"][options_for_owner["primary"]]
        for frame in source["frames"]:
            pieces = []
            for p in frame["pieces"]:
                code, bank = p["tile"],p["bank"]
                needed = {int(pen): selected["mapping"][bank*16+int(pen)] for pen in p["nonzero_pixel_counts"]}
                payload = cell_payload(code, needed)
                h = digest(payload)
                assert primary_by_digest.setdefault(h, payload) == payload
                if h in available:
                    candidate = variants.get((code,bank),code)
                    match = candidate if candidate in available[h] else available[h][0]
                    spot = match * 128
                    assert editor[spot:spot+128] == payload
                    reuse[h] = match
                elif h in native_sources:
                    match = native_sources[h]
                    assert raw_native[128*match:128*(match+1)] == payload
                    source_reuse[h] = match
                pieces.append({"arcade_tile": code, "arcade_bank": bank, "line": selected["line"],
                               "x": p["x"], "y": p["y"], "flip_x": p["flip_x"], "flip_y": p["flip_y"],
                               "payload_sha256": h, "source_pen_to_index": needed})
            report[name]["arcade_publication_frames"].append({"selector": frame["animation"],
                "evidence": frame["evidence"], "program_rom_address": frame.get("program_rom_address"),
                "torso_slot": frame.get("torso_slot"), "pieces": pieces})
    new = sorted(primary_by_digest.keys() - reuse.keys() - source_reuse.keys())
    offsets = {h:i*128 for i,h in enumerate(new)}
    rom = b"".join(primary_by_digest[h] for h in new)
    assert all(digest(rom[off:off+128]) == h for h,off in offsets.items())
    (OUT / "additional_sprite_cells_4bpp.bin").write_bytes(rom)
    save(OUT / "indexed_catalog.json", {"cell_order": ["top-left","bottom-left","top-right","bottom-right"],
         "cell_bytes": 128, "existing_region": str((region/"pc090oj_editor.bin").relative_to(REPO)),
         "existing_region_sha256": digest(editor), "reuse_cell_by_digest": reuse,
         "new_byte_offset_by_digest": offsets, "new_payload_sha256": digest(rom),
         "additional_uncompressed_bytes": len(rom), "unique_primary_cells": len(primary_by_digest),
         "source_conversion_path": "build/pc090oj_genesis.bin",
         "source_conversion_sha256": digest(raw_native), "source_conversion_reuse_cell_by_digest": source_reuse,
         "absent_from_editor_region": len(new)+len(source_reuse),
         "uncompressed_bytes_absent_from_editor_region": 128*(len(new)+len(source_reuse)),
         "used_authored_mappings": sorted({ACTORS[n][1] for n in entities if "inherited" in report[n]["choices"]}),
         "historical_R1_manifest_entries": sorted(manifest["usage_decisions"])})
    save(OUT / "sprite_mapping_results.json", report)
    save(OUT / "coherent_pen_maps.json", options)
    return report


def style_board(names, pairs, scale, filename):
    font = ImageFont.truetype("DejaVuSans.ttf", 12)
    title = ImageFont.truetype("DejaVuSans-Bold.ttf", 17)
    band = 52
    width, gap, pad = 310, 8, 12
    heights = [max(im.height for _,im in imgs)*scale + 34 for _,imgs in pairs]
    sheet = Image.new("RGB",(2*pad+3*width+2*gap, band+sum(heights)+16),"#141b25")
    draw = ImageDraw.Draw(sheet)
    draw.text((pad,7), f"R3-S1 entry sprite comparison · {scale}×", font=title, fill="white")
    draw.text((pad,29), names, font=font, fill="#b3c1d4")
    y = band
    for (label, images), height in zip(pairs,heights):
        draw.text((pad,y),label,font=font,fill="#ffe4af")
        for i,(caption, image) in enumerate(images):
            x = pad+i*(width+gap)
            draw.text((x,y+16),caption,font=font,fill="#f1f5fa")
            native = image.resize((image.width*scale,image.height*scale),Image.Resampling.NEAREST)
            for yy in range(0,native.height,6):
                for xx in range(0,native.width,6):
                    color = "#334251" if ((xx+yy)//6)%2 else "#253140"
                    draw.rectangle((x+xx,y+32+yy,x+min(xx+5,native.width-1),
                                    y+32+min(yy+5,native.height-1)),fill=color)
            sheet.paste(native,(x,y+32),native)
        y += height+1
    sheet.save(OUT / filename)


def rgba(composition, palettes):
    bundle = [(p,choice) for frame,choice in composition for p in frame["pieces"]]
    x = min(p["x"] for p,_ in bundle)
    y = min(p["y"] for p,_ in bundle)
    w = max(p["x"] for p,_ in bundle)+16-x
    h = max(p["y"] for p,_ in bundle)+16-y
    surface = np.zeros((h,w,4),np.uint8)
    for p, choice in reversed(bundle):
        arr = flips(sprite_tile(p["tile"]))[int(p["flip_x"])+2*int(p["flip_y"])]
        target = np.zeros((16,4),np.uint8)
        for pen in np.unique(arr):
            if pen == 0:
                continue
            key = p["bank"]*16+int(pen)
            color = (rgb_from_arcade(original_word(key)) if choice is None else
                     rgb_from_genesis(palettes[choice["line"]][choice["mapping"][key]]))
            target[pen] = (*color,255)
        xx, yy = p["x"]-x, p["y"]-y
        surface[yy:yy+16,xx:xx+16][arr!=0] = target[arr[arr!=0]]
    return Image.fromarray(surface), (x,y)


def pictures(entities, options, palettes, audit):
    equip = {}
    for f in entities["player.rastan"]["frames"]:
        equip.setdefault(f["torso_slot"],f)
    representative = {}
    for name, source in entities.items():
        frames = source["frames"]
        if name.startswith("weapon."):
            rep = sorted({0, min(2,len(frames)-1)})
        elif name in ("enemy.field.family0","enemy.field.family1"):
            states = {f.get("base"): i for i,f in reversed(list(enumerate(frames)))}
            rep = sorted({0, min(3,len(frames)-1), *states.values(), len(frames)-1})
        else:
            rep = sorted({0,len(frames)//2,len(frames)-1})
        representative[name] = rep

    groups = {"rastan_equipment": list(entities)[:5],
              "field_enemies": ["enemy.field.family0","enemy.field.family1","effect.family1.attack_child"],
              "effects_reward": [n for n in entities if n not in list(entities)[:8]]}
    for sheet, names in groups.items():
        panels = []
        for name in names:
            bank_options = options[ACTORS[name][1]]
            for i in representative[name]:
                frame = entities[name]["frames"][i]
                base = equip.get(frame.get("torso_slot")) if name.startswith("weapon.") else None
                if name.startswith("weapon.") and base is None:
                    continue
                body_option = options["object:player.rastan"]["choices"]["inherited"]
                original = [(frame,None)] + ([(base,None)] if base else [])
                choices = [("Original arcade",rgba(original,palettes)[0])]
                for key, choice in bank_options["choices"].items():
                    group = [(frame,choice)] + ([(base,body_option)] if base else [])
                    labels = {"inherited":"authored / inherited", "shared_bank_completion":"missing pens from body map"}
                    title = f"Genesis L{choice['line']} · " + labels.get(key,"fixed-word mockup")
                    if base and choice["line"] != body_option["line"]:
                        title += " (body L0)"
                    choices.append((title,rgba(group,palettes)[0]))
                note = f"{ACTORS[name][0]} · {selector_text(frame)}"
                if frame.get("base") == 629 and name.startswith("enemy.field."):
                    note += " · Splat"
                panels.append((note,choices))
        for scale in (1,2):
            style_board("One CRAM line per existing piece. Equipment is paired to its authored torso slot.",
                        panels,scale,f"{sheet}_{scale}x.png")

    swatches = Image.new("RGB",(850,170),"#141b25")
    draw = ImageDraw.Draw(swatches)
    draw.text((12,12),"Effective Test 2.0 R1-S1 · carried unchanged",fill="white")
    for line in (0,1):
        y = 44+line*58
        draw.text((12,y+8),f"L{line}",fill="white")
        for i,w in enumerate(palettes[line]):
            x = 52+i*49
            draw.rectangle((x,y,x+43,y+24),fill=tuple(rgb_from_genesis(w)),outline="#738094")
            draw.text((x,y+27),f"{i:X} {w:04X}",fill="white")
    swatches.save(OUT / "inherited_swatches.png")
    terrain_and_placement(audit, entities, options, palettes)


def terrain_and_placement(audit, entities, options, palettes):
    _, ids, ga, gb = locate_usage(audit, read(REGIONS))
    grids = ({i:label(k) for k,i in ids.items()},ga,gb)
    configurations = read(TERRAIN / "terrain_configurations.json")["configurations"]
    bindings = read(TERRAIN / "source_to_native.json")["bindings"]

    def terrain(name, camera):
        model = configurations[name]
        mapping = {n:{"line":bindings[k]["line"], "pen_to_index":bindings[k]["source_pen_to_index"]}
                   for n,k in model["assignments"].items()}
        source, native = render(audit,grids,camera,model["effective_cram"],mapping)
        assert not np.any(np.all(native==(236,28,165),axis=2))
        return source,native

    reference = read(REGIONS.parent / "preferred_exterior_l0/result.json")["preview_witnesses"]["midpoint58"]["pose"]
    _, expected = terrain("57_58_5",reference)
    consolidated = np.asarray(Image.open(TERRAIN / "terrain_overview_1x.png").convert("RGB"))[327:567,340:660]
    assert np.array_equal(expected,consolidated)
    old_path = REGIONS.parent / "preferred_exterior_l0/midpoint58.png"
    old = np.asarray(Image.open(old_path).convert("RGB"))[104:344,668:988]
    differences = np.any(old!=expected, axis=2)
    a,b,*_ = visible(audit,reference)
    assert differences.any() and not np.any(differences & ((a!=0)|(b>>4!=9)))
    save(OUT / "terrain_overview_check.json", {
        "pose": reference, "consolidated_configuration": "57_58_5", "old_preview": str(old_path.relative_to(REPO)),
        "old_preview_sha256": digest(old_path.read_bytes()),
        "old_overview_sha256": "57c58134055f762d7516dd7829dd99c73a40227949805cc2d66082c7b3b5f1e7",
        "corrected_overview_sha256": digest((TERRAIN/"terrain_overview_1x.png").read_bytes()),
        "changed_visible_pixels": int(differences.sum()), "changed_terrain_A_pixels": 0,
        "approved_consolidated_payload_sha256": digest((TERRAIN/"terrain_4bpp.bin").read_bytes()),
        "conditional_0277_diagnostic_A_preserved": True,
        "conditional_0277_sheet_sha256": digest((REGIONS.parent /
            "exceptional_background_qualification/conditional_seam_1x.png").read_bytes())})
    camera = pose(audit,46,next(progression(audit.maincpu,46)),224)
    source,native = terrain("entry-46",camera)
    hero = entities["player.rastan"]["frames"][0]
    sword = next(f for f in entities["weapon.sword"]["frames"] if f["torso_slot"]==hero["torso_slot"])
    scenes = (Image.fromarray(source),Image.fromarray(native))
    foreground = visible(audit,camera)[0]
    # Illustrative placement on the first fully opaque ground span beneath the
    # cavern pocket, using the unchanged assembled sprite bounds to set the feet.
    floor = next(y for y in range(70,160) if np.all(foreground[y,24:285]))
    placement = [
        ([("weapon.sword", sword), ("player.rastan",hero)], 38, floor),
        ([("enemy.field.family0",entities["enemy.field.family0"]["frames"][0])], 133, floor),
        ([("enemy.field.family1",entities["enemy.field.family1"]["frames"][0])], 234, floor),
        ([("effect.family1.attack_child",entities["effect.family1.attack_child"]["frames"][0])], 185, floor-23),
    ]
    for group, x, bottom in placement:
        for target, stage in enumerate(scenes):
            frames = [(frame, None if target==0 else
                       options[ACTORS[n][1]]["choices"][options[ACTORS[n][1]]["primary"]]) for n,frame in group]
            img,(ox,_) = rgba(frames,palettes)
            stage.paste(img,(x+ox,bottom-img.height),img)
    from render_r3s1_l0_subsets import write_sheet
    for scale in (1,2):
        write_sheet(OUT/f"cave_composite_{scale}x.png",
                    [("Original arcade", "Original sprite palettes", np.asarray(scenes[0])),
                     ("Genesis · authored L0/L1", "Rastan L0 · Lizardman L1 · Chimera and projectile L0", np.asarray(scenes[1]))],
                    "Cave composite · illustrative placement, source-decoded sprites",camera,scale)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    palettes,authored = inherited()
    audit = Audit()
    entities = workload(audit)
    options = mapping_options(entities,palettes,authored)
    report = catalog(entities,options,palettes)
    pictures(entities,options,palettes,audit)
    summary = defaultdict(set)
    for data in report.values():
        s = data["choices"][data["primary"]]
        summary[s["selected_line"]].update(s["used_nonzero_indices"])
    save(OUT / "verification.json", {
        "status": "offline_fixed_palette_mockups",
        "source_maincpu_sha256": digest(ROM),
        "source_pc090oj_sha256": digest((REPO/"build/regions/pc090oj.bin").read_bytes()),
        "nonzero_indices_used_by_primary_alternatives": {str(k):sorted(v) for k,v in summary.items()},
        "terrain_manifest_sha256": digest((TERRAIN/"terrain_configurations.json").read_bytes()),
        "terrain_payload_sha256": digest((TERRAIN/"terrain_4bpp.bin").read_bytes()),
        "no_CRAM_optimization": True, "transparency_and_opaque_black_checked_per_piece": True,
        "all_primary_and_alternative_composites_use_existing_piece_layout": True,
        "frame_colors_use_one_map_per_authored_usage_or_fixed_effect_group": True,
        "outputs_sha256": {p.name:digest(p.read_bytes()) for p in sorted(OUT.iterdir()) if p.name!="verification.json"}})
    print("Inherited L0/L1 checked and native sprite comparisons saved.",flush=True)


if __name__ == "__main__":
    main()
