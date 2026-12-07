#!/usr/bin/env python3
"""Adopt the approved entry sprites and qualify the next R3-S1 aperture offline."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from itertools import combinations

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import evaluate_r3s1_inherited_sprite_palettes as entry
from audit_r3s1_pc090oj import frame, piece, program_frame, schedule, signed9, vm, word

OUT = entry.REGIONS.parent / "sprite_palette_midpoint_47_48"
NAMES = {
    "scripted.type13": "Type-13 perch prop",
    "enemy.large_bat": "Large Bat",
    "enemy.small_bat": "Small Bat",
    "scripted.bat_leader": "Type-12 Axe pickup",
    "effect.bat_death": "Bat death / pickup retirement",
}
R1_KEYS = {
    "enemy.large_bat": "usage:large_bat:bank0x3E",
    "enemy.small_bat": "usage:small_bat:bank0x3E",
    "effect.bat_death": "object:effect.bat_death",
}
read, save = entry.read, entry.save
digest, ROM = entry.digest, entry.ROM


def original_bytes():
    signatures = {
        0x04AB54: "0c6d00a010b8", 0x04AE28: "0c6d000f10cc",
        0x04ADDC: "0c6d000210cc", 0x04ADEA: "3b7c00340256",
        0x04AE00: "3b7c00030254", 0x045D30: "00053a2e",
        0x042696: "672a", 0x042A2C: "00010201",
        0x04495C: "0c2c000c0006",
        0x054B62: "61000378", 0x054EEA: "3b7c000212fa",
        0x0448B2: "422c0007197c00ff0008",
    }
    # The source disassembly carries ROM addresses, not translated Genesis PCs.
    for pc, value in signatures.items():
        expected = bytes.fromhex(value)
        assert ROM[pc:pc+len(expected)] == expected, hex(pc)
    assert word(0x04213A + 10*2) + 0x04213A == 0x0425EA
    assert word(0x04213A + 13*2) + 0x04213A == 0x0424F6
    assert word(0x04213A + 15*2) + 0x04213A == 0x042ABC


def collision_column(record, x):
    """Original $0559B2 descriptor words read by the $045D10 collision probe."""
    for y in range(64):
        d = 0x1691C + (y//4)*0x22C0 + record*0x40 + (x//4)*4
        col = word(d + 2)
        addr = col + (0x22 if word(col + 0x20) == 0xFF else 20 + 2*(x%4) + 8*(y%4))
        if ROM[addr] == 0x34:
            yield {"record": record, "source_tile_xy": [x,y], "descriptor_rom": d, "marker_rom": addr}


def qualify_interval(audit):
    initial = read(entry.REGIONS.parent / "initial_cave_requirements.json")["configurations"]
    left,right = initial["47-48"]["viewport_center_source_x_half_open"]
    rows = [r for r in entry.progression(audit.maincpu,46) if left <= r[1]+176 <= right]
    assert (rows[0][0],rows[0][1],entry.a_frontier(rows[0][1]),rows[0][3]) == (47,592,55,28)
    assert (rows[-1][0],rows[-1][1],entry.a_frontier(rows[-1][1]),rows[-1][3]) == (48,1104,119,60)
    poses = [entry.pose(audit,46,r,224) for r in rows]
    gates = []
    for p in poses:
        frontier = p["a_publications"]
        if p["live_cursor"] != 48 or (frontier % 64)//4 < 2:
            continue
        ax = p["a_scroll"][0]
        # $045D10 tests X324. $053A2E contributes 16 px before the tile
        # shift. The initial Y input is scroll Y minus 4, so scan row 63
        # first and walk up the complete ring regardless of camera height.
        physical = ((ax + 324 + 16)//8)&63
        logical = audit.logical(physical,frontier)
        record,x = divmod(logical,64)
        matches = list(collision_column(46+record,x))
        if matches:
            gates.append({"A_scroll_x":ax, "A_publication":frontier, "B_publication":p["b_publications"],
                          "physical_collision_column":physical, "logical_column":logical,
                          "selected_marker":matches[-1], "all_matches":matches})
    assert gates and (gates[0]["A_scroll_x"],gates[0]["A_publication"]) == (764,76)
    assert schedule(46) == schedule(47)
    results = {
        "natural_seed":46, "center_x_inclusive":[left,right], "first_arrival":poses[-1],
        "preceding_midpoint":poses[0], "new_field_schedule":[],
        "retained_field_schedule":schedule(46), "field_actor_limit":9,
        "field_lifecycle":read(entry.CORPUS/"record_47.json")["exclusive_decoded_lifecycle_choices_by_schedule_slot"],
        "retained_auxiliary_lifecycle":read(entry.CORPUS/"record_47.json")["field_auxiliary_alternatives"],
        "type_13": {"slot":0x688, "first_eligible_A_publication":60, "latch":0x250,
                    "creator":"$04AE28 → $045AA0/$045CFC", "publisher":"$041DF6 → $03D054, four entries",
                    "initial_anchor_registers":[96,496], "lifecycle":"State 3 seed, state 10 movement and conditional state 13; clear on retirement window or lethal state 15."},
        "type_10_11_12": {"gate":"$04ADDC → $045D10 → $053A2E",
                           "first_group_eligible_A_publication":72, "latch":0x252,
                           "marker":0x34, "probe_X":324, "reference_path_marker_witnesses":gates,
                           "pickup_slot":0x708, "large_bat_slot":0x6c8,
                           "small_bat_slots":[0x9c8,0x988],
                           "pickup_offset":3, "pickup_selectors":[0xbf,0xc0,0xc1],
                           "pickup_event":"$044AFA/$04495A encodes kind 2 at A5+$12C8. $054B1E/$054B62 calls $054EDC, sets $12FA=2 and clears $1326.",
                           "followup":"Active prop and one-shot bat group can overlap the prior field schedule, recovery, rewards and auxiliaries. Slot-local retirement replaces the living poses.",
                           "slots_conditions":"$045B18 installs type 10 at $06C8 for round 3, type 11 at $09C8 and $0988. Round >=6 would install another follower."},
        "priority_and_lifetime": {
            "update_order":"$041F30 publishes before $041F0E. Camera then actor dispatch, contacts, scripted wrapper and field allocator.",
            "retention":"Same field schedule at live 47 and 48. Field spawn/retirement and reward replacement remain slot-based, not cleared merely by moving into live 48. Pickup does not logically require bat kills.",
            "qualification":"First forward arrival of the unit-step reference path. Actor cursor gates are source conditions, not assertions that a player takes the pickup or sees every pose. Post-midpoint returns, actor survival by input path and per-frame concurrent occupancy remain unqualified.",
            "excluded":"The schedule changes at live 49 (A128), beyond A119. No Hammer/Fire Sword pickup here. Those equipped states may still carry in from earlier gameplay. Later hazards, including the rock, are outside this gate.",
        },
    }
    save(OUT/"incoming_workload.json",results)
    return poses[-1],results


def prop_frames():
    # State 10 or 13 uses the same clock selector tail. For this gate +2A is
    # 1 initially. A later XOR only reverses the same selector domain. The band has four entries.
    selectors = tuple(0xC5 + c + (0x2F if c < 4 else 0) for c in range(8))
    assert selectors == (0xF4,0xF5,0xF6,0xF7,0xC9,0xCA,0xCB,0xCC)
    base = 0xD5F
    full = {
        s:program_frame(base,0,s,"$04543E initializer" if s==0xC5 else "$042698 clock → $041DF6, budget 4",budget=4,facing=0)
        for s in (0xC5,*[s for s in selectors if s != 0xF6])
    }
    assert all(0 < len(f["pieces"]) <= 4 for f in full.values())
    for s,f in full.items():
        for p in f["pieces"]:
            p["x"] += 16-word(0x10)
        f.update({"source_sequence":"Perch prop","constructor_selector":s==0xc5,
                  "publisher":0x041DF6,"fixed_slot":0x688,"physical_slot_piece_budgets":[4]})
    frames = list(full.values())
    for seed_selector in (0xC5,0xF5,0xF7,0xC9,0xCA):
        previous = vm.visible_pieces(vm.ActorRenderState(base,seed_selector,0,facing_02=0,piece_budget=4))
        state = vm.ActorRenderState(base,0xF6,0,piece_budget=4)
        positioned = vm.reposition_round3_hazard(state,previous,0,47)
        assert len(positioned)==4 and [(q.tile,q.palette) for q in positioned] == [(q.tile,q.palette) for q in previous]
        pieces = [piece(q.tile&0x1fff,signed9(q.x),signed9(q.y),q.hflip,q.vflip,q.palette,f"sat_{i}")
                  for i,q in enumerate(positioned) if not q.hidden]
        if pieces:
            frames.append(frame({"base":base,"compositor":0,"animation":0xF6,
                                 "program_rom_address":vm.program_address(0xF6,0),
                                 "position_step":0,"seed_selector":seed_selector,"publisher":0x041DF6,
                                 "fixed_slot":0x688,"physical_slot_piece_budgets":[4],
                                 "source_sequence":"Perch prop · retained position update",
                                 "evidence":"$03C636 uses +$0B row 0. F5 precedes in forward clock order, F7 with XOR, and the first update may follow C5. C9/CA are conditional at the XOR threshold."}, pieces))
    return frames


def incoming():
    entities = {k:read(entry.CORPUS/"entities"/f"{k}.json") for k in NAMES}
    for name,data in entities.items():
        assert data["maincpu_sha256"] == digest(ROM)
        if name == "scripted.bat_leader":
            data["frames"] = [f for f in data["frames"] if 48 in f["trigger_live_cursors"]]
        if name == "scripted.type13":
            assert data["frames"][0]["base"] == 0xd5f and data["frames"][0]["animation"] == 0xc5
            data["frames"] = prop_frames()
        data["frame_count"] = len(data["frames"])
    fields = sorted({f["animation"] for f in entities["scripted.bat_leader"]["frames"]})
    assert fields == [0xbf,0xc0,0xc1]
    return entities


def approved_baseline(baseline_dir):
    saved = read(baseline_dir/"verification.json")
    for name,value in saved["outputs_sha256"].items():
        assert digest((baseline_dir/name).read_bytes()) == value
    cram = read(baseline_dir/"inherited_cram.json")
    assert cram["profile_sha256"] == digest(entry.PROFILE.read_bytes())
    palettes = {int(line):tuple(int(w,16) for w in words) for line,words in cram["effective_words"].items()}
    actual = (entry.REPO/cram["cram_export"]).read_bytes()[:64]
    assert b"".join(w.to_bytes(2,"big") for words in palettes.values() for w in words) == actual
    terrain = entry.TERRAIN
    assert saved["terrain_manifest_sha256"] == digest((terrain/"terrain_configurations.json").read_bytes())
    assert saved["terrain_payload_sha256"] == digest((terrain/"terrain_4bpp.bin").read_bytes())
    terrain_files = read(terrain/"integrity.json")["derived_outputs_sha256"]
    for name,value in terrain_files.items():
        assert digest((terrain/name).read_bytes()) == value
    options = read(baseline_dir/"coherent_pen_maps.json")
    results = read(baseline_dir/"sprite_mapping_results.json")
    assignments = {}
    for name,bank in entry.ACTORS.items():
        data = options[bank[1]]
        selected = data["choices"][data["primary"]]
        assert results[name]["primary"] == data["primary"]
        assert results[name]["choices"][data["primary"]]["selected_line"] == selected["line"]
        if name.startswith(("weapon.","player.")):
            assert selected["line"] == 0
        assignments[name] = {"decision":data["primary"], **selected}
    save(OUT/"adopted_entry_baseline.json",{
        **({"tighe_visual_approval":"PROMT-ID-0281"} if baseline_dir == entry.OUT else {
            "candidate_status":"Full-depth correction to approved 0280 entry; revised artwork is pending visual review",
        }),
        "authoritative_entry_directory":str(baseline_dir.relative_to(entry.REPO)),
        "profile_sha256":cram["profile_sha256"], "effective_words":cram["effective_words"],
        "approved_entry_primary_by_entity":assignments, "approved_entry_artifact_sha256":saved["outputs_sha256"],
        "L0_ownership":{"Rastan_and_carried_weapons":"permanent", "automatic_reassignment_or_optimization":False,
                        "manually_editable_in_Palette_Composer":True},
    })
    return palettes,assignments


def pool(frames):
    counts = Counter()
    pairs = set()
    for f in frames:
        keys = set()
        for p in f["pieces"]:
            for pen,n in p["nonzero_pixel_counts"].items():
                key = p["bank"]*16 + int(pen)
                counts[key] += n
                keys.add(key)
        pairs.update(combinations(sorted(keys),2))
    return counts,pairs


def target_line(choice, bank):
    return choice["line_by_source_bank"][bank] if "line_by_source_bank" in choice else choice["line"]


def metrics(frames, choice, palettes):
    if "line_by_source_bank" not in choice:
        return entry.metrics(frames,choice,palettes)
    losses, inversions = {}, set()
    pixels = error = 0
    for i,f in enumerate(frames):
        counts,_ = pool([f])
        words = {}
        for key,n in counts.items():
            index = choice["mapping"][key]
            assert 1 <= index <= 15
            words[key] = palettes[target_line(choice,key//16)][index]
            assert entry.original_word(key) != 0 or words[key] == 0
            error += n*entry.distance(entry.original_word(key),words[key],True)
            pixels += n
        loss = len({entry.original_word(key) for key in counts}) - len(set(words.values()))
        if loss > 0:
            losses[i] = loss
        for a,b in combinations(sorted(counts),2):
            source = entry.lab(entry.original_word(a),False)[0] - entry.lab(entry.original_word(b),False)[0]
            native = entry.lab(words[a],True)[0] - entry.lab(words[b],True)[0]
            if abs(source)>=3 and source*native<0:
                inversions.add((a,b))
    return {"line_by_source_bank":choice["line_by_source_bank"],"frames_with_opaque_color_loss":losses,
            "unique_clear_inverted_pairs":sorted(inversions),"mean_delta_E00_pixel_weighted":round(error/pixels,3)}


def ordered_distinct_fit(counts, words, allowed_indices):
    """Fit distinct opaque source colors to strictly ordered, distinct CRAM words."""
    source_groups = defaultdict(list)
    for key in counts:
        source_groups[entry.original_word(key)].append(key)
    colors = sorted(source_groups,key=lambda w:(entry.lab(w,False)[0],w))
    targets = sorted({words[i] for i in allowed_indices},key=lambda w:(entry.lab(w,True)[0],w))
    # A solid black pixel needs a black word at a nonzero index.
    if 0 in source_groups and 0 not in targets:
        return None
    if len(colors) > len(targets):
        return None
    weight_max = max(counts.values())
    earlier = {-1:(0.0,())}
    for n,color in enumerate(colors):
        current = {}
        for i,target in enumerate(targets):
            if color == 0 and target != 0:
                continue
            weight = 1 + (sum(counts[k] for k in source_groups[color])/weight_max)**0.5
            color_cost = weight * entry.distance(color,target,True)**2
            source_step = entry.lab(color,False)[0]-entry.lab(colors[n-1],False)[0] if n else 0
            candidates = []
            for j,(cost,assignment) in earlier.items():
                if j >= i:
                    continue
                target_step = entry.lab(target,True)[0]-entry.lab(targets[j],True)[0] if n else 0
                contrast_cost = 0.8 * (source_step-target_step)**2
                candidates.append((cost+color_cost+contrast_cost,assignment+(i,)))
            if candidates:
                current[i] = min(candidates)
        earlier = current
    if not earlier:
        return None
    _, selected = min(earlier.values())
    return {key:next(i for i in allowed_indices if words[i] == targets[index])
            for color,index in zip(colors,selected)
            for key in source_groups[color]}


def fixed_choices(frames, palettes, preserve_depth):
    counts,pairs = pool(frames)
    choices = {}
    for line,words in palettes.items():
        mapping = {}
        for bank in sorted({k//16 for k in counts}):
            subset = {k:v for k,v in counts.items() if k//16==bank}
            # Bank $3C is a neutral stone ramp in this prop. L0's muted
            # warm shades offer extra steps without introducing green.
            allowed = (1,2,3,4,8,9,10) if bank == 0x3C and line == 0 else range(1,16)
            result = (ordered_distinct_fit(subset,words,allowed) if preserve_depth else
                      entry.fixed_fit(subset,pairs,words))
            if result is None:
                break
            mapping.update(result)
        if mapping.keys() == counts.keys():
            choices[f"fixed_L{line}"] = {"line":line,"mapping":mapping,
                                        "provenance":"new coherent fixed-line comparison"}
    return choices


def rank(frames,choice,palettes):
    result = metrics(frames,choice,palettes)
    return (result["mean_delta_E00_pixel_weighted"]
            + 0.5*sum(result["frames_with_opaque_color_loss"].values())/len(frames)
            + 0.35*len(result["unique_clear_inverted_pairs"]))


def mappings(entities, palettes, baseline, editor_manifest, preserve_depth):
    bats = [*entities["enemy.large_bat"]["frames"],*entities["enemy.small_bat"]["frames"]]
    bat_shared = fixed_choices(bats,palettes,preserve_depth)["fixed_L0"]
    profile = read(entry.PROFILE)
    effective = profile["usage_palette_mappings"] | profile["context_policies"][entry.CTX].get("usage_palette_mappings",{})
    results = {}
    for name,data in entities.items():
        frames = data["frames"]
        counts,_ = pool(frames)
        choices = fixed_choices(frames,palettes,preserve_depth)
        historical = None
        if name in R1_KEYS:
            use = R1_KEYS[name]
            old = effective[use]
            assert old["line"] == 2
            if use in editor_manifest["usage_decisions"]:
                registered = editor_manifest["usage_decisions"][use]
                assert {k:registered[k] for k in ("line","index_map")} == old
            banks = {key//16 for key in counts}
            assert len(banks) == 1
            bank = next(iter(banks))
            r1 = ROM[0x03BA88 + bank-0x30]
            for k in counts:
                address = 0x04FD02 + r1*32 + 2*(k&15)
                assert word(address) == int(entry.arcade_palette(bank-0x30,k&15)["rom_0rgb"],16)
            direct = {k:old["index_map"][str(k&15)] for k in counts}
            historical = {"authored_key":use,"original_line":old["line"],"index_map":direct,
                          "exact_arcade_source_word_match":True,"attribute_only_trials":{}}
            for line,words in palettes.items():
                false_black = [k for k,i in direct.items() if entry.original_word(k)==0 and words[i]!=0]
                if false_black:
                    historical["attribute_only_trials"][line] = {"rejected_opaque_black_keys":false_black}
                    continue
                candidate = {"line":line,"mapping":direct,"provenance":"existing R1 indices, new line attribute"}
                historical["attribute_only_trials"][line] = metrics(frames,candidate,palettes)
                # Keep byte-identical reuse as a candidate when it does not
                # introduce pronounced shading or materially poorer colors.
                fixed = choices.get(f"fixed_L{line}")
                if fixed and rank(frames,candidate,palettes) <= rank(frames,fixed,palettes)+0.5:
                    choices[f"R1_indices_L{line}"] = candidate
        if name in ("enemy.large_bat","enemy.small_bat"):
            choices["fixed_L0"] = {**bat_shared,"mapping":{k:bat_shared["mapping"][k] for k in counts},
                                  "provenance":"new shared bank-$3E mapping"}
        if name == "scripted.bat_leader":
            axe = baseline["weapon.axe"]
            existing = {int(k):i for k,i in axe["mapping"].items()}
            assert set(counts) <= existing.keys()
            choices["approved_Axe_indices"] = {"line":0,"mapping":{k:existing[k] for k in counts},
                                              "provenance":"adopted Axe source-bank map, separate pickup cells"}
        primary = min(choices,key=lambda k:rank(frames,choices[k],palettes))
        if name == "scripted.type13":
            # Different arcade bank attributes already belong to different
            # hardware pieces. Keep the neutral stone and warm ramp on L0,
            # and use the existing cooler L1 shades for the cyan/blue pieces.
            bank_lines = {0x32:0,0x3c:0,0x3d:1,0x3f:1}
            choices["material_lines"] = {"line_by_source_bank":bank_lines,
                "mapping":{k:choices[f"fixed_L{bank_lines[k//16]}"]["mapping"][k] for k in counts},
                "provenance":"new map per existing piece bank"}
            primary = "material_lines"
        if name in ("enemy.large_bat","enemy.small_bat"):
            # Both bat sizes use the same source ramp and appear together.
            primary = "fixed_L0"
        if name == "scripted.bat_leader":
            primary = "approved_Axe_indices"
        if preserve_depth:
            choices = {k:v for k,v in choices.items()
                       if not metrics(frames,v,palettes)["frames_with_opaque_color_loss"]}
            assert primary in choices, f"{name}: selected mapping merges opaque shades"
            for choice in choices.values():
                for frame_data in frames:
                    visible_pens = frame_data["entries"]
                    slots = {(target_line(choice,k//16),choice["mapping"][k]) for k in visible_pens}
                    words = {palettes[target_line(choice,k//16)][choice["mapping"][k]] for k in visible_pens}
                    assert len(slots) == len(words) == len(visible_pens), (name, frame_data["animation"])
        source_palette = {k:entry.arcade_palette(k//16-0x30,k&15) for k in counts}
        results[name] = {"primary":primary,"source_palette":source_palette,
                         "choices":{k:{**v,"metrics":metrics(frames,v,palettes)} for k,v in choices.items()},
                         "R1_source_review":historical}
    return results


def index_results(entities, choices, editor, baseline_dir):
    raw = (entry.REPO/"build/pc090oj_genesis.bin").read_bytes()
    assets = read(baseline_dir/"indexed_catalog.json")
    earlier_blob = (baseline_dir/"additional_sprite_cells_4bpp.bin").read_bytes()
    assert digest(earlier_blob)==assets["new_payload_sha256"]
    reuse_class = "approved_0280" if baseline_dir == entry.OUT else "entry_candidate"
    old = assets["reuse_cell_by_digest"] | assets["source_conversion_reuse_cell_by_digest"] | assets["new_byte_offset_by_digest"]
    assert len(old)==assets["unique_primary_cells"]

    def index(blob):
        assert len(blob)%128 == 0
        return {digest(blob[i:i+128]):i//128 for i in range(0,len(blob),128)}

    editor_index, raw_index = index(editor),index(raw)
    payloads = {}
    publication = {}
    for name,data in entities.items():
        chosen = choices[name]["choices"][choices[name]["primary"]]
        frames = []
        for f in data["frames"]:
            source_facings = {"decoded":f["pieces"]}
            if f.get("opposite_facing_pieces"):
                source_facings["opposite"] = f["opposite_facing_pieces"]
            variants = {}
            for facing, source in source_facings.items():
                pieces = []
                for p in source:
                    pen_map = {int(pen):chosen["mapping"][p["bank"]*16+int(pen)] for pen in p["nonzero_pixel_counts"]}
                    payload = entry.cell_payload(p["tile"],pen_map)
                    h = digest(payload)
                    assert payloads.setdefault(h,payload) == payload
                    pieces.append({**p,"line":target_line(chosen,p["bank"]),"source_pen_to_index":pen_map,"native_cell_sha256":h})
                variants[facing] = pieces
            frames.append({k:v for k,v in f.items() if k not in ("pieces","opposite_facing_pieces")} | {"facings":variants})
        publication[name] = frames
    sources = {}
    new = bytearray()
    counts = Counter()
    for h,payload in sorted(payloads.items()):
        if h in old:
            kind,offset = reuse_class,old[h]
            if h in assets["reuse_cell_by_digest"]:
                assert editor[128*offset:128*(offset+1)]==payload
                source = "R1 editor cell"
            elif h in assets["source_conversion_reuse_cell_by_digest"]:
                assert raw[128*offset:128*(offset+1)]==payload
                source = "existing source-conversion cell"
            else:
                assert earlier_blob[offset:offset+128]==payload
                source = "0280 additional byte offset" if baseline_dir == entry.OUT else "entry candidate additional byte offset"
        elif h in editor_index:
            kind,offset,source = "R1_editor",editor_index[h],"R1 editor cell"
            assert editor[128*offset:128*(offset+1)]==payload
        elif h in raw_index:
            kind,offset,source = "source_conversion",raw_index[h],"existing source-conversion cell"
            assert raw[128*offset:128*(offset+1)]==payload
        else:
            kind,offset,source = "new",len(new),"0281 additional byte offset"
            new.extend(payload)
        sources[h] = {"reuse_class":kind,"source":source,"index_or_offset":offset}
        counts[kind] += 1
    assert sum(counts.values()) == len(payloads)
    assert len(new)==128*counts["new"]
    (OUT/"additional_sprite_cells_4bpp.bin").write_bytes(new)
    native_patterns = {bytes(new[i:i+32]) for i in range(0,len(new),32)}
    info = {"cell_bytes":128,"native_patterns_per_cell":4,"cell_order":"TL, BL, TR, BR",
            "unique_incoming_cells":len(payloads),
            ("new_to_0280_catalog" if baseline_dir == entry.OUT else "new_to_entry_catalog"):len(payloads.keys()-old.keys()),
            "cumulative_unique_cells":len(old.keys()|payloads.keys()),
            "unique_incoming_by_reuse_class":{k:counts[k] for k in (reuse_class,"R1_editor","source_conversion","new")},
            "net_additional_uncompressed_bytes":len(new),
            "new_cell_native_pattern_positions":len(new)//32,
            "new_cells_distinct_constituent_8x8_patterns":len(native_patterns),
            "additional_blob_sha256":digest(new),
            "R1_editor_sha256":digest(editor),"existing_source_conversion_sha256":digest(raw),
            "cells":sources}
    save(OUT/"indexed_catalog.json",info)
    save(OUT/"incoming_publications.json", publication)
    return info


def sprite_rgba(f, choice, palettes):
    if choice is None or "line_by_source_bank" not in choice:
        return entry.rgba([(f,choice)],palettes)
    pieces = [({"pieces":[p]}, {"line":target_line(choice,p["bank"]),"mapping":choice["mapping"]})
              for p in f["pieces"]]
    return entry.rgba(pieces,palettes)


def gallery(path, rows, scale, heading="R3-S1 midpoint 47–48 · Newly eligible sprites"):
    width, gap, pad = 260, 10, 12
    heights = [max(img.height for _,img in pics)*scale+44 for _,pics in rows]
    sheet = Image.new("RGB",(2*pad+3*width+2*gap,48+sum(heights)),"#151d28")
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.truetype("DejaVuSans-Bold.ttf",16)
    label = ImageFont.truetype("DejaVuSans.ttf",12)
    draw.text((pad,10),f"{heading} · {scale}×",font=title,fill="white")
    y=42
    for (name,pics),height in zip(rows,heights):
        draw.text((pad,y),name,font=label,fill="#ffe4af")
        for i,(caption,img) in enumerate(pics):
            x = pad+i*(width+gap)
            draw.text((x,y+17),caption,font=label,fill="#f1f5fa")
            view = img.resize((img.width*scale,img.height*scale),Image.Resampling.NEAREST)
            step = 4*scale
            for dy in range(0,view.height,step):
                for dx in range(0,view.width,step):
                    fill = "#354459" if (dx//step+dy//step)%2 else "#253140"
                    draw.rectangle((x+dx,y+34+dy,x+min(dx+step,view.width)-1,
                                    y+33+min(dy+step,view.height)),fill=fill)
            sheet.paste(view,(x,y+34),view)
        y += height
    sheet.save(path)


def figures(audit, camera, entities, choices, palettes, baseline):
    rows = []
    for name,data in entities.items():
        selected = choices[name]
        primary = selected["primary"]
        best = selected["choices"][primary]
        for f in data["frames"]:
            titles = [("Original arcade",sprite_rgba(f,None,palettes)[0])]
            options = [best]
            if name != "scripted.bat_leader":
                if "line_by_source_bank" in best:
                    if "fixed_L0" in selected["choices"] and any(target_line(best,p["bank"]) != 0 for p in f["pieces"]):
                        options.append(selected["choices"]["fixed_L0"])
                else:
                    other = [v for v in selected["choices"].values() if v["line"] != best["line"]]
                    options.extend(sorted(other,key=lambda v:rank(data["frames"],v,palettes))[:1])
            for option in options:
                used = "reused Axe map" if option["provenance"].startswith("adopted") else "new fixed map"
                lines = "/".join(f"L{line}" for line in sorted({target_line(option,p["bank"]) for p in f["pieces"]}))
                titles.append((f"Genesis {lines} · {used}",sprite_rgba(f,option,palettes)[0]))
            banks = "/".join(f"${bank:02X}" for bank in sorted({p["bank"] for p in f["pieces"]}))
            seed = ""
            if "seed_selector" in f:
                seed = f" · retained ${f['seed_selector']:02X} cells"
            elif name == "scripted.type13" and f["constructor_selector"]:
                seed = " · constructor seed"
            rows.append((f"{NAMES[name]} · ${f['animation']:02X} · bank {banks}{seed}",titles))
    for scale in (1,2):
        gallery(OUT/f"incoming_sprites_{scale}x.png",rows,scale)
    _,ids,ga,gb = entry.locate_usage(audit, read(entry.REGIONS))
    grids = ({i:entry.label(k) for k,i in ids.items()},ga,gb)
    model = read(entry.TERRAIN/"terrain_configurations.json")["configurations"]["47-48"]
    bindings = read(entry.TERRAIN/"source_to_native.json")["bindings"]
    mapping = {n:{"line":bindings[k]["line"],"pen_to_index":bindings[k]["source_pen_to_index"]}
               for n,k in model["assignments"].items()}
    arcade,native = entry.render(audit,grids,camera,model["effective_cram"],mapping)
    assert not np.any(np.all(native==(236,28,165),axis=2))
    scenes = [Image.fromarray(arcade),Image.fromarray(native)]
    placement = [
        ("scripted.type13",0xf7,56,156),
        ("enemy.large_bat",0xb6,231,87),
        ("enemy.small_bat",0xb9,266,114),
        ("scripted.bat_leader",0xbf,203,109),
    ]
    body = read(entry.CORPUS/"entities/player.rastan.json")["frames"][0]
    sword = next(f for f in read(entry.CORPUS/"entities/weapon.sword.json")["frames"] if f["torso_slot"]==body["torso_slot"])
    a = entry.visible(audit,camera)[0]
    hero_x = 123
    floor = next(y for y in range(206,235) if np.count_nonzero(a[y:y+3,hero_x-6:hero_x+7])>=36)
    for target,scene in enumerate(scenes):
        for name,selector,x,y in reversed(placement):
            f = next(f for f in entities[name]["frames"] if f["animation"]==selector)
            option = choices[name]["choices"][choices[name]["primary"]]
            img,(ox,oy) = sprite_rgba(f, option if target else None,palettes)
            scene.paste(img,(x+ox,y+oy),img)
        group = [(sword,baseline["weapon.sword"]), (body,baseline["player.rastan"])]
        group = [(f,{**v,"mapping":{int(k):i for k,i in v["mapping"].items()}} if target else None) for f,v in group]
        img,(ox,_) = entry.rgba(group,palettes)
        scene.paste(img,(hero_x+ox,floor-img.height),img)

    for zoom in (1,2):
        width,height,pad = 320*zoom,240*zoom,12
        sheet = Image.new("RGB",(2*width+3*pad,height+78),"#151d28")
        draw = ImageDraw.Draw(sheet)
        title = ImageFont.truetype("DejaVuSans-Bold.ttf",16)
        label = ImageFont.truetype("DejaVuSans.ttf",12)
        draw.text((pad,8),f"Midpoint 48 · A119 / B60 · {zoom}×",font=title,fill="white")
        draw.text((pad,30),"Source-decoded component layouts · Illustrative actor placement",font=label,fill="#b5c4d9")
        for i,(title,image) in enumerate(zip(("Original arcade","Genesis · inherited L0/L1"),scenes)):
            x = pad+i*(width+pad)
            draw.text((x,50),title,font=label,fill="white")
            sheet.paste(image.resize((width,height),Image.Resampling.NEAREST),(x,66))
        sheet.save(OUT/f"midpoint48_composite_{zoom}x.png")
    save(OUT/"preview_placement.json",{"terrain_pose":camera,"configuration":"47-48",
        "placement":"Illustrative screen positions. Actor component transforms and selectors are source-decoded.",
        "placements":placement,"rastan_anchor":[hero_x,floor],"rastan_body_pair":body["pair_index"],
        "arcade_terrain_pixels_sha256":digest(arcade.tobytes()),"native_terrain_pixels_sha256":digest(native.tobytes())})


def main():
    global OUT
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--historical-0281-reduced-color", action="store_true",
                        help="Reproduce the archived 0281 visual trial.")
    preserve_depth = not parser.parse_args().historical_0281_reduced_color
    baseline_dir = entry.OUT
    if preserve_depth:
        baseline_dir = entry.OUT.with_name(entry.OUT.name + "_preserve_depth")
        OUT = OUT.with_name(OUT.name + "_full_depth")
    OUT.mkdir(exist_ok=True)
    original_bytes()
    palettes,baseline = approved_baseline(baseline_dir)
    audit = entry.Audit()
    camera,workload = qualify_interval(audit)
    entities = incoming()
    source = entry.REPO/"build/regions"
    editor = (source/"pc090oj_editor.bin").read_bytes()
    manifest = read(source/"pc090oj_editor_manifest.json")
    assert manifest["profile_sha256"] == digest(entry.PROFILE.read_bytes())
    for item in manifest["entries"]:
        i = item["region_cell"]
        assert digest(editor[128*i:128*(i+1)]) == item["cell_sha256"]
    choices = mappings(entities,palettes,baseline,manifest,preserve_depth)
    save(OUT/"incoming_pen_maps.json",choices)
    info = index_results(entities,choices,editor,baseline_dir)
    figures(audit,camera,entities,choices,palettes,baseline)
    save(OUT/"verification.json",{
        **({"all_incoming_physical_pen_and_color_counts_preserved":True} if preserve_depth else {}),
        "status":"offline reference-path and fixed-palette comparisons",
        "maincpu_sha256":digest(ROM),"pc090oj_sha256":digest(vm.PC090OJ),
        "inherited_L0_L1_equal_0280_and_R1_export":True,
        **({"approved_0280_artifacts_all_byte_exact":True} if baseline_dir == entry.OUT else {
            "full_depth_entry_artifacts_all_byte_exact":True,
            "entry_candidate":str(baseline_dir.relative_to(entry.REPO)),
        }),
        "terrain_words_and_graphics_equal_0280_inputs":True,
        "source_piece_order_geometry_and_flips_retained_in_catalog":True,
        "selected_source_transparency_and_opaque_black_checked":True,
        "sprite_lines_allowed":[0,1],"frontier":workload["first_arrival"],
        "incoming_entities":{k:len(d["frames"]) for k,d in entities.items()},
        "output_sha256":{p.name:digest(p.read_bytes()) for p in sorted(OUT.iterdir()) if p.name!="verification.json"},
    })
    print("Qualified R3-S1 through midpoint 48", camera, flush=True)
    print({k:v for k,v in info.items() if k!="cells"}, flush=True)


if __name__ == "__main__":
    main()
