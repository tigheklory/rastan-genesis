#!/usr/bin/env python3
"""Extract an independent PC090OJ census from World Rev 1 arcade evidence."""
from collections import Counter, defaultdict
from csv import DictReader
from functools import cache
from pathlib import Path
from hashlib import sha256
import json
import os
import re
from struct import unpack_from, iter_unpack

import compositor_vm as vm
import audit_r3s1_pc090oj as cody
from build_cody_actor_previews import source_records
from render_cody_pc090oj_census import render

ROOT, ROM = vm.ROOT, vm.MAINCPU
OUT = ROOT / "analysis/graphics_optimizer/cody_pc090oj_census"
EXPORT = ROOT / "analysis/ghidra/rastan_arcade/exports"
# $03D054's five tables have explicit populated extents. Some tables share
# program targets and the last two have overlapping selector-word ranges.
LIMITS = (253, 246, 131, 167, 167)
ALL = [f"R{r}-S{s}" for r in range(1, 7) for s in range(1, 4)]


def word(address):
    return vm.be16(address)


def signed_word(address):
    return unpack_from(">h", ROM, address)[0]


def digest(value):
    return sha256(json.dumps(value, separators=(",", ":")).encode()).hexdigest()


def template(address):
    base, flag, selector, value, parameter = unpack_from(">HBBHH", ROM, address)
    return dict(address=address, base=base, flag=flag, selector=selector,
                configuration=value, parameter=parameter)


def field_slot(address, rnd):
    kind, family, selector, reward, timer, marker = unpack_from(">BBBBHH", ROM, address)
    comp, v = selector & 15, selector >> 4
    if family == 2:
        start = {0: 0x454BA, 3: 0x454D2}.get(comp, 0x454EA) + 8*v
        bank_addrs = [0x456EC + 18*v + 3*(rnd-1) + (comp if comp < 3 else comp-2)]
    else:
        start = (0x45562 if v else 0x45502) + 8*family
        bank_addrs = [b + 12*(rnd-1) + family for b in (0x45722, 0x4576A)]
    return dict(address=address, kind=kind, family=family, mode=comp, variant=v,
                optional_reward=reward, timer=timer, marker=marker, template=template(start),
                override_sources=bank_addrs, override_nibbles=sorted({ROM[a] & 15 for a in bank_addrs}))


def backing_markers(record):
    for y in range(16):
        for x in range(16):
            descriptor = 0x1691C + y*0x22C0 + record*0x40 + x*4
            source = word(descriptor+2)
            assert source+0x34 <= len(ROM)
            uniform = word(source+0x20) == 0xFF
            for sx in range(4):
                for sy in range(4):
                    cell = source + (0x22 if uniform else 20+sx*2+sy*8)
                    yield ROM[cell], [4*x+sx, 4*y+sy], descriptor, cell, uniform


def stage_inventory():
    sections, schedules = {}, {}
    for section in ALL:
        rnd, sub = int(section[1]), int(section[4])
        start, end = ((0, 16), (16, 22), (22, 23))[sub-1]
        records = range((rnd-1)*23 + start, (rnd-1)*23 + end)
        blocks = defaultdict(list)
        marker_counts = Counter()
        markers = {}
        for record in records:
            if sub != 3:
                blocks[(record+1-rnd)//2].append(record)
            # Original backing words, including collision/control values whose
            # actor consumer has not yet been resolved.
            markers[record] = []
            for value, xy, descriptor, address, uniform in backing_markers(record):
                marker_counts[value] += 1
                if 0x31 <= value <= 0x7B:
                    markers[record].append(dict(marker=value, source_tile_xy=xy,
                        descriptor_rom_address=descriptor, marker_rom_address=address, uniform=uniform))
        for block in blocks:
            schedules[f"{rnd}:{block}"] = [
                field_slot(0x4A104 + block*40 + i*8, rnd) for i in range(5)]
        sections[section] = dict(records=list(records), marker_counts=dict(marker_counts),
                                 marker_cells=markers, field_blocks=dict(blocks))
    assert {int(key.split(":")[1]) for key in schedules} == set(range(66))
    return sections, schedules


def decode_program(address):
    """Read position-independent program records without choosing an actor base."""
    pcs = []
    for i in range(21):
        pc = address+4*i
        control = ROM[pc]
        if control == 0xFF:
            return dict(status="terminated general program", components=pcs, terminator=pc)
        hi = control & 0xF0
        if hi in vm.SPECIAL_HANDLERS:
            return dict(status="special handler needs actor/SAT context", components=pcs, special_control=control,
                        handler=vm.SPECIAL_HANDLERS[hi], handler_input=ROM[pc:pc+8].hex())
        if hi not in (0,0x40,0x70,0x80):
            return dict(status="unknown control or table-tail word; reachability unresolved",
                        components=pcs, unrecognized_control=control, at=pc)
        dy, delta, dx = unpack_from(">bBb", ROM,pc+1)
        pcs.append(dict(control=control, offset=[dx,dy], code_delta=-delta if hi==0x40 else delta,
                        attr_nibble=control&15, flipped_when_forward=hi==0x80, adds_y_adjust=hi==0x70))
    return dict(status="past audited 20-piece read budget",components=pcs)


def compositor_inventory():
    programs = []
    aliases = {}
    for mode, count in enumerate(LIMITS):
        table = vm.COMPOSITOR_TABLES[mode]
        for sel in range(count):
            displacement = signed_word(table+2*sel)
            address = table+displacement
            first = ROM[address]
            handler = vm.SPECIAL_HANDLERS.get(first & 0xF0)
            alias = aliases.setdefault(address, [mode, sel])
            programs.append(dict(mode=mode, selector=sel, table_word=table + 2*sel, program=address,
                                 first_control=first, handler=handler, displacement=displacement,
                                 alias_of=None if alias == [mode, sel] else alias,
                                 format=("zero displacement; dispatch would read pointer table bytes"
                                         if displacement==0 else "position or special" if handler else "general candidate")))
    return programs


def scripted_seed_calls():
    """Extract the local literal D2/D3 inputs to $046790 without guessing shared tails."""
    with (EXPORT / "linear_disassembly.tsv").open() as f:
        listing = [row for row in DictReader(f,delimiter="\t")
                   if 0x450D8 <= int(row["arcade_pc"],16) < 0x04CD50]
    roots = {1:0x4580C,2:0x46204,3:0x4AE62,4:0x4B4B2,5:0x4BD32,6:0x4C6A4}
    seed_calls = []
    for i, row in enumerate(listing):
        if not re.fullmatch(r"(?:bsr[sw]|bra[sw]|jsr|jmp) 0x46790",row["text"]):
            continue
        pc = int(row["arcade_pc"],16)
        candidate, marker, slot = None,None,None
        for item in reversed(listing[max(0,i-12):i]):
            prior_pc = int(item["arcade_pc"],16)
            if pc-prior_pc>38:
                break
            inst = item["text"]
            m = re.fullmatch(r"move[qwb] #(-?\d+),%d([23])",inst)
            if m and m[2]=="3" and candidate is None:
                candidate=dict(value=int(m[1])&0xFFFF,source=prior_pc)
            elif m and m[2]=="2" and marker is None:
                marker=dict(value=int(m[1])&0xFF,source=prior_pc)
            else:
                alloc = re.fullmatch(r"lea %a5@\((\d+)\),%a4",inst)
                if alloc and slot is None:
                    slot=dict(offset=int(alloc[1]),source=prior_pc)
            if inst == "rts" or re.match(r"(?:b(?:ra|sr)[sw]|jmp) ",inst):
                break
        seed_calls.append(dict(pc=pc,target=0x46790,local_literal_base=candidate,local_literal_marker=marker,
                               local_slot=slot,status="literal candidates; shared tails and live marker guards require proof"))
    return dict(round_dispatch=0x450D8,round_roots=roots,calls=seed_calls)


def inline_writers():
    """Inventory literal and register-passed writes to actor graphical fields."""
    writes = []
    pattern = re.compile(r"(move[blw]|addq[blw]|subq[blw]|add[blw]|sub[blw]|clr[blw])\s+(?:(.*),)?%([af][0-7p])@\((1|30|39|56)\)")
    with (EXPORT / "linear_disassembly.tsv").open() as f:
        for line in DictReader(f,delimiter="\t"):
            pc = int(line["arcade_pc"],16)
            if not 0x3C000 <= pc < 0x57200:
                continue
            result = pattern.fullmatch(line["text"])
            if not result:
                continue
            raw = bytes.fromhex(line["words"])
            if not raw or ROM[pc:pc+len(raw)] != raw:
                continue
            inst, value, reg, offset = result.groups()
            writes.append(dict(pc=pc, instruction=inst, source=value, register=reg, offset=int(offset),
                               status="global A5 write" if reg=="a5" else "actor-pointer and publication join pending"))
    return writes


def xrefs_inventory():
    targets = {0x3D054, 0x41DAE, 0x41DF6, 0x41E30, 0x41E84, 0x41F5E, 0x45DFA,
               0x5474E, 0x54810, 0x45248, 0x45342, 0x453A8, 0x4543E, 0x4544E, 0x40D32}
    refs = {}
    with (EXPORT / "xrefs.tsv").open() as f:
        for row in DictReader(f, delimiter="\t"):
            if row["to_space"] != "arcade_ROM" or "CALL" not in row["type"] and "JUMP" not in row["type"]:
                continue
            target = int(row["to"], 16)
            if target in targets:
                refs[int(row["from_arcade_pc"], 16), target] = row["type"]
    direct_hw = {}
    with (EXPORT / "hw_refs.tsv").open() as f:
        for row in DictReader(f, delimiter="\t"):
            if row["target"].startswith("0x"):
                address = int(row["target"], 16)
                if 0xD00000 <= address < 0xD04000:
                    direct_hw[row["arcade_pc"], address] = row["instruction"]
    return ([dict(pc=pc, target=target, reference=ref) for (pc, target), ref in sorted(refs.items())],
            [dict(pc=int(pc, 16), address=address, instruction=instr)
             for (pc, address), instr in sorted(direct_hw.items())])


def rgb(word, encoding):
    if encoding == "rom_0rgb":
        channels = tuple(2*((word >> shift) & 15) for shift in (8, 4, 0))
    else:
        channels = tuple((word >> shift) & 31 for shift in (0, 5, 10))
    return [(v << 3) | (v >> 2) for v in channels]


@cache
def field_palette(rnd, nibble):
    selector = 0x3BA88 + (rnd-1)*32 + nibble
    address = 0x4FD02 + 32*ROM[selector]
    words = list(unpack_from(">16H", ROM, address))
    return dict(bank=0x30 | nibble, words=words, encoding="rom_0rgb",
                rgb=[rgb(w, "rom_0rgb") for w in words], transparent_pen=0,
                source_address=address, pool_selector_address=selector, state="field initializer")


@cache
def pens(code):
    return sorted({p for row in vm.decode_tile(code) for p in row} - {0})


def unpack_pieces(parts):
    return [[p["tile"], p["x"], p["y"], p["flip_x"], p["flip_y"], p["bank"] & 15]
            for p in parts]


def program(base, mode, selector, override=None, budget=20, facing=1):
    if mode not in vm.COMPOSITOR_TABLES or not 0 <= selector < LIMITS[mode]:
        raise ValueError("selector outside populated table")
    address = vm.COMPOSITOR_TABLES[mode]
    if not signed_word(address+2*selector):
        raise ValueError("zero displacement points back into the selector table")
    state = vm.ActorRenderState(base, selector, mode, facing_02=facing, piece_budget=budget,
                                palette_attr_27=0 if override is None else 0x40 | override)
    pieces = vm.visible_pieces(state)
    if any(p.tile & 0x1FFF >= len(vm.PC090OJ)//128 for p in pieces):
        raise ValueError("graphics code outside PC090OJ")
    signed = lambda v: ((v+256) & 511)-256
    return (address + signed_word(address + selector*2),
            [[p.tile & 0x1FFF, signed(p.x), signed(p.y), p.hflip, p.vflip, p.palette] for p in pieces])


class Census:
    def __init__(self):
        self.actors = {}
        self.graphics = {}
        self.palettes = {}
        self.variants = {}

    def actor(self, key, title, category, **data):
        return self.actors.setdefault(key, dict(name=title, category=category, appearances={},
                                               frames={}, unresolved=[], **data))

    def frame(self, actor, parts, selection, rounds, status="source composition", palette_reader=field_palette):
        if not parts or not any(pens(part[0]) for part in parts):
            item = dict(selection=selection, reason="empty or parked source composition")
            if item not in actor["unresolved"]:
                actor["unresolved"].append(item)
            return
        graphic = digest([p[:5] for p in parts])
        if graphic not in self.graphics:
            self.graphics[graphic] = dict(components=[
                dict(code=code, x=x, y=y, width=16, height=16, hflip=h, vflip=v, opaque_pens=pens(code))
                for code, x, y, h, v, _ in parts])
        nibbles = sorted({p[5] for p in parts})
        for rnd in rounds:
            palette_ids = {}
            for nibble in nibbles:
                palette = palette_reader(rnd, nibble)
                if palette is None:
                    palette_ids[nibble] = None
                    continue
                palette_key = digest(palette)
                self.palettes.setdefault(palette_key, palette)
                palette_ids[nibble] = palette_key
            sequence = [palette_ids[p[5]] for p in parts]
            variant = digest([graphic, sequence])
            self.variants.setdefault(variant, dict(graphics=graphic, component_palettes=sequence,
                                                   component_color_nibbles=[p[5] for p in parts]))
            frame = actor["frames"].setdefault(variant, dict(selectors=[], rounds=[], status=[], sections=[]))
            for section in selection.get("sections",()):
                if int(section[1]) == rnd and section not in frame["sections"]:
                    frame["sections"].append(section)
            if selection not in frame["selectors"]:
                frame["selectors"].append(selection)
            if rnd not in frame["rounds"]:
                frame["rounds"].append(rnd)
            if status not in frame["status"]:
                frame["status"].append(status)

    def poses(self, actor, base, mode, selectors, rounds, **options):
        status = options.pop("status", "source composition")
        palette_reader = options.pop("palette_reader", field_palette)
        source = options.pop("source", "")
        sections = options.pop("sections", [])
        for selector in selectors:
            for facing in (1, 0):
                selection = dict(base=base, mode=mode, selector=selector, facing=facing, source=source,
                                 sections=sections)
                try:
                    address, parts = program(base, mode, selector, facing=facing, **options)
                except (vm.SpecialCompositorProgram, ValueError, IndexError) as exc:
                    actor["unresolved"].append(dict(selection=selection, reason=str(exc)))
                    break
                selection["program"] = address
                self.frame(actor, parts, selection, rounds, status, palette_reader)


def field_actors(census, sections, schedules):
    made = set()
    names = {0:"Lizardman", 1:"Chimera", 3:"Four-Armed Swordsman", 8:"Valkyrie", 11:"Serpent (provisional)"}
    # Remaining ground/airborne branches read directly from $047140/$0473B8.
    other = {
        2: [(0x471C2, (0x93, 0x94, 0x96)), (0x4757E, (0x93, 0x94, 0x95)),
            (0x47562, tuple(range(0x20,0x24)))],
        5: [(0x4722A, (0xD5, 0xD6)), (0x475D6, tuple(range(0xD0,0xD4)))],
        7: [(0x4724E, (0x5F, 0x60)), (0x475EE, tuple(range(0x5F,0x63)))],
        9: [(0x47272, (0x6E, 0x6F)), (0x47610, (0x6E, 0x6F, 0x70))],
        10: [(0x472AC, tuple(0x2D+d for d in ROM[0x472AC:0x472B6])),
             (0x472E0, tuple(0x2D+d for d in sorted(set(ROM[0x472E0:0x472EE])))),
             (0x47300, tuple(0x2D+d for d in sorted(set(ROM[0x47300:0x4730E])))),
             (0x47634, tuple(range(0x2D,0x3D)))],
    }
    attacks = {2: ((0x42FBC,12,0x93),(0x42FD4,12,0x93)),
               5: ((0x430D0,8,0xD0),), 7: ((0x43270,10,0x5F),),
               9: ((0x43316,26,0x6E),), 10: ((0x43368,8,0x2D),)}
    for section, row in sections.items():
        rnd = int(section[1])
        for block, records in row["field_blocks"].items():
            for slot in schedules[f"{rnd}:{block}"]:
                family, mode, t = slot["family"], slot["mode"], slot["template"]
                actor = census.actor(f"field-{family:02x}", names.get(family, f"Field enemy family ${family:02X}"),
                                     "Field enemies", technical_family=family,
                                     evidence="$04A086 schedule installer and $04544E/$045684")
                actor["appearances"].setdefault(section, []).append(
                    dict(kind="scheduled with live slot/activation guards", records=records,
                         schedule_address=slot["address"], base=t["base"], compositor=mode,
                         **{"palette_override_nibbles": slot["override_nibbles"]}))
                for nibble in slot["override_nibbles"]:
                    key = section, family, mode, t["base"], nibble
                    palette_reader = field_palette if section.endswith("1") else boss_palette
                    if key in made:
                        continue
                    made.add(key)
                    if family in other:
                        for source, selectors in other[family]:
                            # Family 2 uses a different program domain when the
                            # airborne state switches away from selector $93.
                            options = [sel for sel in selectors if sel < LIMITS[mode]]
                            if family == 2 and source == 0x47562 and mode != 1:
                                actor["unresolved"].append(dict(round=rnd, source=source, mode=mode,
                                    reason="conditional airborne alternate requires class-to-compositor proof"))
                                continue
                            census.poses(actor, t["base"], mode, options, [rnd], override=nibble,
                                         budget=10, source=source, status="ground/airborne source branch",
                                         palette_reader=palette_reader, sections=[section])
                        for address,count,bias in attacks[family]:
                            attack_selectors = sorted({bias+b for b in ROM[address:address+count]})
                            census.poses(actor,t["base"],mode,attack_selectors,[rnd],override=nibble,
                                         budget=10, source=address, status="source attack sequence",
                                         palette_reader=palette_reader,sections=[section])
                        actor["unresolved"].append(dict(round=rnd, base=t["base"], mode=mode,
                            reason="secondary attacks, child spawning and state-specific palettes remain open"))
                        continue
                    # The seven closed selector paths dispatch on family, not round.
                    # Validate each alternate base/mode before treating it as a graphical resource.
                    routes = dict(family=family, base=t["base"], compositor=mode, nibble=nibble)
                    try:
                        frames = list(cody.field_frames(routes))
                    except (AssertionError, IndexError, ValueError, vm.SpecialCompositorProgram) as exc:
                        actor["unresolved"].append(dict(round=rnd, base=t["base"], mode=mode,
                                                        reason=f"alternate template requires qualification: {exc}"))
                        continue
                    for frame in frames:
                        census.poses(actor, frame["base"], frame["compositor"], [frame["animation"]], [rnd],
                                     override=nibble, budget=10, source=frame["source_routes_by_state"],
                                     palette_reader=palette_reader, sections=[section])


def local_bank_palette(palette_bytes, bank, capture):
    words = list(unpack_from(">16H", palette_bytes, bank*32))
    return dict(bank=bank, words=words, encoding="live_xbgr555", rgb=[rgb(w, "live") for w in words],
                transparent_pen=0, state="captured arcade MAME", capture=capture)


def recorded_mame(census):
    specs = (
        ("r3-01fc", "arcade-0607-50-16-0314-water", 0x01FC, 50, 10),
        ("r3-00f4", "arcade-0607-55-27-0314-rope", 0x00F4, 55, 10),
        ("r3-09ea", "arcade-0607-57-8-0314-rock", 0x09EA, 57, 10),
    )
    results = []
    for key, folder, base, cursor, budget in specs:
        capture_root = os.environ.get("CODY_CENSUS_ARCADE_CAPTURES")
        root = (ROOT / "states/traces/build0314_sprite_coverage" / folder if not capture_root else
                Path(capture_root) / folder.replace("-0314-"+folder.rsplit("-",1)[1], "-census"))
        required = [root / f"arcade_{name}.bin" for name in ("actors", "sat", "palette", "sprite_ctrl")]
        if not all(p.exists() for p in required):
            continue
        actors, sat, palette, ctrl = [p.read_bytes() for p in required]
        bank_base = (int.from_bytes(ctrl, "big") & 0xE0) >> 1
        capture = str(root.relative_to(ROOT)) if root.is_relative_to(ROOT) else str(root)
        if cursor in (50,55):
            for player_key, start, stop in (("player-rastan",124,132),("held-1",120,124)):
                raw = [w for w in iter_unpack(">HHHH", sat[start*8:stop*8]) if w[2] and w[1] != 0x180]
                if not raw:
                    continue
                parts = relative_sat(raw)
                actor = census.actors[player_key]
                matches = []
                for variant, frame in actor["frames"].items():
                    if 3 not in frame["rounds"]:
                        continue
                    v = census.variants[variant]
                    g = census.graphics[v["graphics"]]
                    x0, y0 = [g["components"][0][axis] for axis in ("x","y")]
                    candidate = [[p["code"],p["x"]-x0,p["y"]-y0,p["hflip"],p["vflip"],n]
                                 for p,n in zip(g["components"],v["component_color_nibbles"])]
                    if candidate == parts:
                        matches.append(variant)
                results.append(dict(actor=player_key,cursor=cursor,first_sat_entry=start,
                                    matching_tile_count=len(raw),source_graphics_matches=matches,
                                    capture=capture,captured_banks=sorted({bank_base|p[5] for p in parts})))
                census.frame(actor,parts,dict(source=capture,cursor=cursor,sections=["R3-S1"]),[3],
                            "original arcade MAME player SAT lane",lambda rnd,n:local_bank_palette(palette,bank_base|n,capture))
        for offset in range(0x18, len(actors)-63, 64):
            if unpack_from(">H", actors, offset+0x1E)[0] != base:
                continue
            selector, mode = actors[offset+1], actors[offset+0x38]
            try:
                _, parts = program(base, mode, selector, budget=budget)
            except (ValueError, vm.SpecialCompositorProgram):
                continue
            for index in range(0, min(512, len(sat)//8)-len(parts)+1):
                if not parts:
                    break
                entries = list(iter_unpack(">HHHH", sat[index*8:(index+len(parts))*8]))
                if [e[2] & 0x1FFF for e in entries] != [p[0] for p in parts] or any(e[1] == 0x180 for e in entries):
                    continue
                signed = lambda v: ((v+256)&511)-256
                observed = [[e[2]&0x1FFF, signed(e[3]-entries[0][3]), signed(e[1]-entries[0][1]),
                             bool(e[0]&0x4000), bool(e[0]&0x8000), e[0]&15] for e in entries]
                def normalized(items):
                    return sorted((p[0], p[1]-min(i[1] for i in items), p[2]-min(i[2] for i in items),
                                   p[3], p[4], p[5]) for p in items)
                geometry = []
                for facing in (0, 1):
                    _, candidate = program(base, mode, selector, budget=budget, facing=facing)
                    if normalized(observed) == normalized(candidate):
                        geometry.append(facing)
                capture = str(root.relative_to(ROOT)) if root.is_relative_to(ROOT) else str(root)
                results.append(dict(actor=key, cursor=cursor, selector=selector, sprite_control_bank_base=bank_base,
                                    mode=mode, actor_snapshot_offset=offset, first_sat_entry=index,
                                    matching_facings=geometry, matching_tile_count=len(parts), capture=capture,
                                    captured_banks=sorted({bank_base | p[5] for p in observed})))
                census.frame(census.actors[key], observed, dict(selector=selector, mode=mode, base=base,
                             cursor=cursor, source=capture, sections=["R3-S1"]), [3], "original arcade MAME SAT capture",
                             lambda rnd, n: local_bank_palette(palette, bank_base | n, capture))
                break
    return results


def original_sat_record(address, facing):
    parts = []
    for i in range(4):
        code, x, y, control = unpack_from(">HbbH", ROM, address + i*6)
        if not code:
            break
        parts.append([code & 0x1FFF, x if facing else -x-16, y+1,
                      bool(control & 0x4000) or not facing, bool(control & 0x8000), control & 15])
    return parts


def player_actors(census):
    actor = census.actor("player-rastan", "Rastan", "Player", evidence="$054118–$0546A8 → $041F5E")
    actor["appearances"] = {s: [dict(kind="player")] for s in ALL}
    # Consecutive source tables selected at $054118–$0542E4. Start and end
    # addresses bound the table data; gameplay timer reachability is separate.
    pairs = (
        (0x5B640, 0x5B660, 32), (0x5B640, 0x5B680, 32), (0x5B6D0, 0x5B6F8, 40),
        (0x5B720, 0x5B740, 32), (0x5B778, 0x5B7A0, 40), (0x5B7C8, 0x5B7E8, 32),
        (0x5B818, 0x5B840, 40), (0x5B868, 0x5B888, 32), (0x5B8D8, 0x5B900, 40),
        (0x5B928, 0x5B948, 32), (0x5B9A8, 0x5B9D0, 40), (0x5B9F8, 0x5BA00, 8),
        (0x5BA70, 0x5BA78, 8), (0x5BAB0, 0x5BAC8, 24),
        (0x5BAE0, 0x5BAE1, 24), (0x5BB10, 0x5BB11, 24),
        (0x5BB40, 0x5BB80, 64), (0x5BBC0, 0x5BC00, 64),
        (0x5BC40, 0x5BC80, 64), (0x5BCC0, 0x5BD00, 64),
    )
    selectors = set()
    for upper, lower, count in pairs:
        stride = 2 if lower == upper+1 else 1
        for step in range(count):
            u, l = ROM[upper+stride*step], ROM[lower+stride*step]
            if u >= word(0x5BD40)//2 or l >= word(0x5C466)//2:
                actor["unresolved"].append(dict(upper=upper, lower=lower, step=step,
                    reason="table value cannot index body compositor, state guard pending"))
                continue
            selectors.add(u)
            for facing in (1, 0):
                addresses = [address + word(address+2*index)
                             for address, index in ((0x5BD40, u), (0x5C466, l))]
                parts = [p for address in addresses for p in original_sat_record(address, facing)]
                for reader, sections in ((field_palette,[s for s in ALL if s.endswith("1")]),
                                         (boss_palette,[s for s in ALL if not s.endswith("1")])):
                    census.frame(actor, parts, dict(selector=u, legs=l, tables=[upper, lower], step=step,
                                 records=addresses, facing=facing, sections=sections), range(1, 7),
                                 "source table pairing; timer reachability partial", reader)
    actor["unresolved"].append(dict(reason="Qualify special ascent/death offsets, table padding, facing and combined equipped overlays."))
    for name, state, address in (("Sword", 1, 0x5CD8A), ("Fire Sword", 4, 0x5D068),
                                 ("Axe", 2, 0x5D346), ("Hammer", 3, 0x5D666)):
        weapon = census.actor(f"held-{state}", f"Held {name}", "Weapons",
                              evidence="$054536/$054598 → $041F5E", equipment_state=state)
        weapon["appearances"] = {s: [dict(kind="equipped if obtained" if state != 1 else "default weapon")] for s in ALL}
        for selector in sorted(selectors):
            record = address + word(address+selector*2)
            for facing in (1, 0):
                parts = original_sat_record(record, facing)
                animated = any(p[0] in cody.FIRE_ROWS for p in parts)
                for phase in range(4) if animated else (None,):
                    phased = [
                        [word(cody.FIRE_ROWS[p[0]]+2*phase), *p[1:]]
                        if animated and p[0] in cody.FIRE_ROWS else p for p in parts]
                    for reader, sections in ((field_palette,[s for s in ALL if s.endswith("1")]),
                                             (boss_palette,[s for s in ALL if not s.endswith("1")])):
                        census.frame(weapon, phased, dict(selector=selector, record=record, table=address,
                                     phase=phase, facing=facing, sections=sections), range(1, 7),
                                     "equipped overlay; selector eligibility partial", reader)


def boss_palette(rnd, nibble):
    # Boss scenes use the other 16 sprite banks copied from the same 32-row
    # original table. $047004 then writes bank $4F pens 1–15 independently.
    data = dict(field_palette(rnd, nibble+16))
    data.update(bank=0x40 | nibble, state="castle/boss initializer; phase writes separate")
    return data


def boss_actors(census):
    bosses = []
    for rnd in range(1, 7):
        address = 0x444E0 + rnd-1
        typ = ROM[address]
        t = template(0x45592+(typ-8)*8)
        mode = 2 if rnd == 6 else 1
        boss = census.actor(f"boss-{rnd}", f"Round {rnd} boss", "Bosses", type=typ,
                            template=t, constructor=0x4449E, compositor=mode)
        boss["appearances"][f"R{rnd}-S3"] = [dict(kind="boss constructor", record=23*rnd-1, table_byte=address)]
        census.poses(boss, t["base"], mode, [t["selector"]], [rnd], budget=20,
                     status="constructor seed; visible live selector path pending", palette_reader=boss_palette)
        boss["unresolved"].append(dict(reason="Live boss state graph, auxiliary composition and palette timeline partial."))
        # Complete per-round ROM source and eight writer valuations. Applicability
        # needs the boss-specific $026E/$0270 state owner.
        fade_address = 0x4708C + 30*(rnd-1)
        source = list(unpack_from(">15H", ROM, fade_address))
        valuations = []
        for step in range(8):
            words = []
            for color in source:
                red, green, blue = [ROM[0x46F84 + 8*((color >> shift)&15) + step] for shift in (8, 4, 0)]
                words.append((red << 1) | (green << 6) | (blue << 11))
            valuations.append(dict(step=step, words=words, rgb=[rgb(w, "live") for w in words]))
        bosses.append(dict(round=rnd, type=typ, table_byte=address, template=t, compositor=mode,
                           bank=0x4F, indexes=list(range(1,16)), auxiliary_palette_writer=0x47004,
                           source_words=source, source_address=fade_address, valuations=valuations))
    for rnd, typ, initializer, mode in ((1, 0x0F, 0x457D0, 1), (5, 0x11, 0x423DC, 1),
                  *((6, t, 0x4240A, 2) for t in range(0x18, 0x1B))):
        t = template(0x45592 + (typ-8)*8)
        actor = census.actor(f"boss-aux-{typ:02x}", f"Round {rnd} boss component · type ${typ:02X}",
                             "Bosses", type=typ, template=t, constructor=initializer)
        actor["appearances"][f"R{rnd}-S3"] = [dict(kind="boss auxiliary slot initialized")]
        census.poses(actor, t["base"], mode, [t["selector"]], [rnd], budget=10,
                     status="constructor resource; stage publication guards pending",
                     palette_reader=boss_palette)
    return bosses


def marker_dispatch():
    """Execute the immediate compare/branch prefix of the original classifier."""
    rows = []
    for marker in range(0x31, 0x7C):
        pc, comparison = 0x41372, 0
        while 0x41372 <= pc <= 0x41458:
            op = word(pc)
            if op == 0x0C00:
                comparison = marker - ROM[pc+3]
                pc += 4
            elif op in (0x6500, 0x6700):
                displacement = signed_word(pc+2)
                take = comparison < 0 if op == 0x6500 else comparison == 0
                pc = pc+2+displacement if take else pc+4
            elif op == 0x4E75:
                pc = None
                break
            else:
                raise ValueError(f"Unexpected marker dispatcher opcode at {pc:06x}")
        rows.append(dict(marker=marker, classifier=0x41362, branch_target=pc,
                         status="handler identified; actor base and activation guard require join" if pc else
                         "classifier returns without materializing"))
    return rows


def relative_sat(words):
    def s9(value):
        return ((value + 256) & 511) - 256

    y0, x0 = words[0][1], words[0][3]
    return [[code & 0x1FFF, s9(x-x0), s9(y-y0), bool(attr&0x4000), bool(attr&0x8000), attr&15]
            for attr, y, code, x in words]


def reduce_arcade_traces(root, output, *, boss):
    """Keep original SAT, actor fields and effective hardware palettes for exact matches."""
    verified, rejected = {}, Counter()
    multi_piece = defaultdict(list)
    for folder in sorted(root.glob("r[1-6]" if boss else "r[1-6]s[1-2]")):
        rnd = int(folder.name[1])
        with (folder / "palettes.csv").open() as stream:
            colors = {row["frame"]: row for row in DictReader(stream)}
        with (folder / "actors.csv").open() as stream:
            for row in DictReader(stream):
                render_mode = int(row["renderer_mode"],16)
                cursor = int(row["progression_13e"],16)
                sub = 3 if render_mode == 2 else (2 if render_mode == 1 else 1)
                if (boss != (render_mode == 2) or int(row["round"]) != rnd
                        or not 0 <= cursor-1-23*(rnd-1) < 23):
                    continue
                raw = bytes.fromhex(row["raw_00_3f"])
                observations = [tuple(int(v, 16) for v in w.split(":")[1:])
                                for w in row["sat_records"].split("|") if w]
                drawn = [w for w in observations if w[1] != 0x180 and (w[0] or w[2])]
                base, selector, mode, typ = (int(row[k], 16) for k in
                              ("base_1e","anim_01","compositor_38","record_type_06"))
                color = colors.get(row["frame"])
                if not drawn or not color:
                    continue
                if mode not in vm.COMPOSITOR_TABLES or selector >= LIMITS[mode]:
                    rejected[rnd, typ, base, mode, selector] += 1
                    continue
                state = vm.ActorRenderState(base, selector, mode, facing_02=raw[2], mirror_control_20=raw[0x20],
                       state_03=raw[3], palette_attr_27=raw[0x27], y_adjust_18=unpack_from(">h", raw, 0x18)[0],
                       piece_budget=len(observations))
                try:
                    expected = [(p.word0, p.y, p.tile, p.x) for p in vm.visible_pieces(state)]
                except (ValueError, vm.SpecialCompositorProgram, IndexError):
                    expected = []
                if not expected or relative_sat(expected) != relative_sat(drawn):
                    rejected[rnd, typ, base, mode, selector] += 1
                    continue
                parts = relative_sat(drawn)
                control = int(color["control"], 16)
                bank_base = (control & 0xE0) >> 1
                if bank_base != (0x30 if sub == 1 else 0x40):
                    continue
                words = [int(v, 16) for v in color["words"].split("|")]
                palettes = {str(n): words[n*16:n*16+16] for n in sorted({p[5] for p in parts})}
                family = int(row["family_3e"],16)
                actor_block = row["block"]
                if boss and actor_block == "actor_5c8" and rnd in (5,6):
                    structural = {5: {0x10,0x11}, 6: {0x17,0x18,0x19,0x1A}}[rnd]
                    if typ in structural:
                        sat_start = int(row["sat_records"].split(":",1)[0])
                        multi_piece[rnd, int(row["frame"])].append(
                            dict(slot=sat_start, type=typ, base=base, selector=selector, mode=mode,
                                 sat=drawn, palettes=palettes, cursor=cursor))
                key = digest([rnd, sub, typ, base, mode, selector, family, actor_block, parts, palettes])
                if key not in verified:
                    verified[key] = dict(round=rnd, subround=sub, record_type=typ, base=base, mode=mode,
                        selector=selector, family=family, actor_block=actor_block, cursors=[],
                        first_frame=int(row["frame"]), cursor=cursor,
                        actor_address=int(row["actor_address"],16), actor_record=raw.hex(),
                        sat_words=drawn, parts=parts, palettes=palettes, control=control,
                        palette_step=int(color["step"]), palette_writer_active=int(color["writer_active"]),
                        obs_count=0)
                verified[key]["obs_count"] += 1
                if cursor not in verified[key]["cursors"]:
                    verified[key]["cursors"].append(cursor)
    assemblies = {}
    for (rnd, frame), components in sorted(multi_piece.items()):
        wanted_count = 6 if rnd == 5 else 4
        if len(components) != wanted_count:
            continue
        components.sort(key=lambda c:c["slot"])
        combined = relative_sat([w for c in components for w in c["sat"]])
        pal = {n:w for c in components for n,w in c["palettes"].items()}
        key = digest([rnd, combined, pal])
        if key not in assemblies:
            assemblies[key] = dict(round=rnd, frame=frame, cursor=components[0]["cursor"],
                                    parts=combined, palettes=pal, assembled_slots=components)
    payload = dict(source="Original arcade MAME, level-selector-assisted, even frame sampling since frame 200",
                   matched=list(verified.values()), multi_slot_boss_assemblies=list(assemblies.values()),
                   unresolved=[
                       dict(round=rnd, record_type=typ, base=base, mode=mode, selector=sel, count=n)
                       for (rnd,typ,base,mode,sel), n in sorted(rejected.items())])
    output.write_text(json.dumps(payload,separators=(",",":"))+"\n")


def add_boss_traces(census, path):
    if not path.exists():
        return {}
    evidence = json.loads(path.read_text())
    for row in evidence["matched"]:
        rnd, typ, base = row["round"], row["record_type"], row["base"]
        primary = census.actors[f"boss-{rnd}"]
        aux_key = f"boss-aux-{typ:02x}"
        if typ == primary["type"] and base == primary["template"]["base"]:
            actor = primary
        elif aux_key in census.actors and base == census.actors[aux_key]["template"]["base"]:
            actor = census.actors[aux_key]
        else:
            key = f"boss-spawn-{typ:02x}-{base:04x}"
            actor = census.actor(key, f"Boss-scene spawn · type ${typ:02X}, base ${base:04X}",
                                 "Boss attacks and effects", type=typ, base=base,
                                 evidence="Live auxiliary SAT lane. Source constructor and attack identity pending.")
        actor["appearances"].setdefault(f"R{rnd}-S3", []).append(
            dict(kind="original arcade MAME observation", cursor=row["cursor"]))
        def live_palette(round_no, nibble):
            words = row["palettes"][str(nibble)]
            return dict(bank=0x40 | nibble, words=words, encoding="live_xbgr555",
                        rgb=[rgb(w,"live") for w in words], transparent_pen=0,
                        state="captured boss scene; original arcade MAME")
        selection = {k: row[k] for k in ("base","mode","selector","round","record_type",
                                          "palette_step","palette_writer_active","cursor")}
        selection["sections"] = [f"R{rnd}-S3"]
        selection["program"] = vm.COMPOSITOR_TABLES[row["mode"]] + signed_word(
            vm.COMPOSITOR_TABLES[row["mode"]] + 2*row["selector"])
        census.frame(actor,row["parts"],selection,[rnd],"source VM matched original arcade SAT",live_palette)
    for row in evidence.get("multi_slot_boss_assemblies",[]):
        rnd = row["round"]
        actor = census.actors[f"boss-{rnd}"]
        def live_component_palette(round_no,nibble):
            words = row["palettes"][str(nibble)]
            return dict(bank=0x40|nibble,words=words,encoding="live_xbgr555",
                        rgb=[rgb(w,"live") for w in words],transparent_pen=0,
                        state="captured boss scene; original arcade MAME")
        census.frame(actor,row["parts"],
                     dict(source="Original arcade MAME simultaneous structural slots",round=rnd,
                          cursor=row["cursor"], selectors=[a["selector"] for a in row["assembled_slots"]],
                          sections=[f"R{rnd}-S3"]),
                     [rnd],"all structural slots composed from same original arcade MAME frame",live_component_palette)
    return evidence


def add_field_traces(census, path, schedules):
    if not path.exists():
        return {}
    evidence = json.loads(path.read_text())
    templates = defaultdict(set)
    for key, slots in schedules.items():
        rnd = int(key.split(":")[0])
        for slot in slots:
            templates[rnd, slot["family"]].add((slot["template"]["base"],slot["mode"]))
    known_bases = {0x01FC:"r3-01fc", 0x0224:"r3-0224", 0x09EA:"r3-09ea", 0x0266:"r3-0266",
                   0x00F4:"r3-00f4",0x0D06:"r3-0d06",0x0D5C:"r3-0d5c",0x0A73:"enemy-death"}
    proven_types = {typ: f"type-{typ:02x}" for typ in (8,9,10,11,12,13,0x12,0x1C,0x1D)}
    for row in evidence["matched"]:
        rnd, sub, typ, base, mode, family = [row[key] for key in
                           ("round","subround","record_type","base","mode","family")]
        section = f"R{rnd}-S{sub}"
        raw = bytes.fromhex(row["actor_record"])
        if (row["actor_block"] == "actor_2c8" and (base,mode) in templates[rnd,family]
                and base not in (0x0A5A,0x0A73,0x0275)):
            key = f"field-{family:02x}"
        elif (typ in proven_types and base == word(0x45592+(typ-8)*8)
              and row["actor_block"] != "actor_2c8"):
            key = proven_types[typ]
        elif typ == 3 and base in (0x02E8,0x019D) and row["actor_block"]=="actor_748":
            key = "child-3"
        elif typ == 0 and base==0x019D and row["actor_block"]=="actor_748":
            key = "child-1"
        elif typ==4 and base==0x01CB and row["actor_block"]=="actor_748":
            key = "child-5"
        elif base == 0x0A5A and 1 <= raw[0x36] <= 17:
            key = f"reward-{raw[0x36]:02d}"
        elif base in known_bases and known_bases[base] in census.actors:
            key = known_bases[base]
        else:
            key = f"live-{typ:02x}-{base:04x}"
        if key not in census.actors:
            census.actor(key, f"Observed type ${typ:02X}, graphics base ${base:04X}",
                         "Observed gameplay sprites", type=typ, base=base,
                         evidence="Original arcade MAME actor slot and SAT match. Constructor and semantic name pending.")
        actor = census.actors[key]
        appearances = actor["appearances"].setdefault(section,[])
        observed = next((x for x in appearances if x["kind"]=="original arcade MAME observation"),None)
        if observed is None:
            observed = dict(kind="original arcade MAME observation", cursors=[])
            appearances.append(observed)
        observed["cursors"] = sorted(set(observed["cursors"]+row["cursors"]))
        bank_base = (row["control"] & 0xE0) >> 1
        def live_palette(round_no,nibble):
            words = row["palettes"][str(nibble)]
            return dict(bank=bank_base|nibble,words=words,encoding="live_xbgr555",
                        rgb=[rgb(w,"live") for w in words],transparent_pen=0,
                        state="captured original arcade MAME")
        selection = {k:row[k] for k in ("base","mode","selector","round","record_type")}
        selection["source"] = "MAME actor slot and SAT"
        selection["sections"] = [section]
        selection["program"] = vm.COMPOSITOR_TABLES[mode] + signed_word(
             vm.COMPOSITOR_TABLES[mode]+2*row["selector"])
        census.frame(actor,row["parts"],selection,[rnd],"source VM matched original arcade SAT",live_palette)
    return evidence


def reward_actors(census, sections, schedules):
    for kind in range(1, 18):
        title = "Blue Crystal" if kind == 1 else f"Reward kind ${kind:02X}"
        actor = census.actor(f"reward-{kind:02}", title, "Pickups",
                             type=kind, base=0x0A5A, constructor=0x40D32,
                             secondary_value=ROM[0x40C2D+kind], parameter_word=word(0x40C3E+2*kind))
        appearances = []
        for section, row in sections.items():
            rnd = int(section[1])
            for block, records in row["field_blocks"].items():
                for slot in schedules[f"{rnd}:{block}"]:
                    if slot["optional_reward"] != kind:
                        continue
                    actor["appearances"].setdefault(section, []).append(
                        dict(kind="conditional enemy drop", records=records, address=slot["address"]))
                    appearances.append(section)
        for section in sorted(set(appearances) or set(ALL)):
            census.poses(actor, 0x0A5A, 2, [kind+0x12], [int(section[1])],
                         budget=10, source="$040D64–$040DAC",
                         status="reward source selector" if appearances else "reward resource; stage placement unresolved",
                         sections=[section] if appearances else [],
                         palette_reader=field_palette if section.endswith("1") else boss_palette)


def r3_actors(census):
    names = {
        0x01FC: "Falling water", 0x0224: "Pit flame", 0x09EA: "Moving shaft / rock and rising spike",
        0x0266: "Floor spears and marker $6C slot", 0x00F4: "Swinging rope",
        0x0D06: "Blue wave hazard (provisional)",
    }
    for row in cody.scripted_hazard_entities():
        base = row["base"]
        if base == 0x0D06:
            continue  # The broader source record below retains this identity.
        actor = census.actor(f"r3-{base:04x}", names.get(base, "Parent-linked fire projectile"),
                             "Hazards and environmental actors", base=base,
                             evidence=row.get("origin", "$04AFAE / $04AF1A"))
        for f in row["frames"]:
            qualifier = f.get("visual_qualification")
            if qualifier in {"conditional_generic_retirement", "visual_identity_unresolved"}:
                actor["unresolved"].append(dict(selector=f.get("animation"), program=f.get("program_rom_address"),
                                                reason=qualifier, geometry=f.get("pieces", []),
                                                step=f.get("position_step"), seed=f.get("seed_selector")))
                continue
            selector = {k: f[k] for k in ("animation", "compositor", "program_rom_address", "seed_selector",
                                          "position_step", "hazard_sequence", "evidence") if k in f}
            selector["sections"] = ["R3-S1"]
            census.frame(actor, unpack_pieces(f.get("pieces", [])), selector, [3],
                         "position update using resident graphics" if "position_step" in f else "source composition")
            appearance = dict(kind="conditional scripted marker", cursor=f.get("candidate_live_cursors", []))
            appearances = actor["appearances"].setdefault("R3-S1", [])
            if appearance not in appearances:
                appearances.append(appearance)
    scripted = {
        8: ("Flying Demon · type $08", cody.demon_frames, [51]),
        9: ("Flying Demon · type $09", cody.demon_frames, [59]),
        10: ("Large Bat", cody.bat_fixed_frames, [48,52,56,60]),
        11: ("Small Bat", cody.bat_fixed_frames, [48,52,56,60]),
        12: ("Bat encounter weapon pickups", cody.bat_fixed_frames, [48,52,56,60]),
    }
    for typ, (name, read_frames, cursors) in scripted.items():
        actor = census.actor(f"type-{typ:02x}", name, "Scripted and conditional",
                             type=typ, template=template(0x45592+(typ-8)*8))
        actor["appearances"]["R3-S1"] = [dict(kind="scripted or child", cursor=cursors)]
        for f in read_frames(typ):
            data = {k: f[k] for k in ("animation", "compositor", "program_rom_address", "fixed_slot",
                                      "source_sequence", "source_routes", "evidence") if k in f}
            census.frame(actor, unpack_pieces(f["pieces"]), {**data, "facing":1, "sections":["R3-S1"]}, [3])
            census.frame(actor, unpack_pieces(f["opposite_facing_pieces"]),
                         {**data, "facing":0, "sections":["R3-S1"]}, [3])
        actor["unresolved"].append(dict(reason="Non-R3 composer and palette applicability pending caller qualification."))


def effects(census):
    active_rounds = range(1, 7)
    death = census.actor("enemy-death", "Ordinary enemy death", "Transient effects", base=0x0A73)
    census.poses(death, 0x0A73, 2, sorted(set(cody.DEATH_SELECTORS)), active_rounds,
                 budget=10, source="$040CCC/$040CE4/$040D20")
    for section in ALL:
        if not section.endswith("3"):
            death["appearances"][section] = [dict(kind="conditional ordinary field-enemy death")]
            if section.endswith("2"):
                census.poses(death,0x0A73,2,sorted(set(cody.DEATH_SELECTORS)),[int(section[1])],
                             budget=10,source="$040CCC/$040CE4/$040D20",palette_reader=boss_palette,sections=[section])
    shot = census.actor("fire-sword-shot", "Fire Sword projectile", "Projectiles", base=0x09D9)
    hit = census.actor("player-hit", "Player contact effect", "Transient effects", producer=0x547C0)
    for section in ALL:
        shot["appearances"][section] = [dict(kind="conditional on Fire Sword and live projectile")]
        hit["appearances"][section] = [dict(kind="conditional on contact event")]
    for reader, scopes in ((field_palette,[s for s in ALL if s.endswith("1")]),
                           (boss_palette,[s for s in ALL if not s.endswith("1")])):
        for phase in range(3):
            census.frame(shot, [[0x09D9+phase,0,0,False,False,0]], dict(phase=phase,source=0x5474E,sections=scopes),
                         active_rounds,"single hardware component per projectile",reader)
        for frame in cody.attack_frames():
            census.frame(hit,unpack_pieces(frame["pieces"]),
                         dict(selector=frame["animation"],source=frame["program_rom_address"],sections=scopes),
                         active_rounds,palette_reader=reader)
    for family, ident, base, selectors, pc in (
            (1, "Field family $01 projectile", 0x019D, range(0x2A, 0x30), 0x435E2),
            (3, "Field family $03 projectile", 0x02E8, range(0xAA, 0xB2), 0x435AC)):
        actor = census.actor(f"child-{family}", ident, "Projectiles", constructor=pc, parent_family=family)
        parent = census.actors[f"field-{family:02x}"]
        actor["appearances"] = {s: [dict(kind="conditional spawn by scheduled parent")] for s in parent["appearances"]}
        for section in actor["appearances"]:
            census.poses(actor,base,0,selectors,[int(section[1])],budget=1,source=pc,sections=[section],
                         palette_reader=field_palette if section.endswith("1") else boss_palette)


def prior_scripted(census):
    keys = ("r3-0d06", "type-12", "type-1c", "type-1d")
    for key, record in zip(keys, source_records(), strict=True):
        prior = record["source_preview"]
        actor = census.actor(key, record["canonical_name"], "Scripted and conditional",
                             evidence=prior["scope"])
        for f in prior["frames"] if key != "r3-0d06" else ():
            parts = [[p["source_code"], p["x"], p["y"], p["flip_x"], p["flip_y"], p["palette_nibble"]]
                     for p in f["components"]]
            census.frame(actor, parts, dict(selector=f["selector"], source=prior["scope"]),
                         prior["rounds"], "prior Cody source check; graphics may lack live context",
                         boss_palette if key=="type-1d" else field_palette)
        actor["unresolved"].append(dict(reason="Complete live and checkpoint appearance join pending."))
    demon = census.actors["type-09"]
    for section,cursor,minimum,caller in (("R6-S1",0x75,13,0x4C440),("R6-S1",0x7A,1,0x4C610),
                                          ("R6-S1",0x7F,8,0x4C4EA)):
        demon["appearances"].setdefault(section,[]).append(dict(kind="conditional original paired constructor",
            cursor=cursor,strip_group_rule=f"at least {minimum}" if cursor!=0x7F else "exactly 8",
            caller=caller,constructor=0x45342,branch="nonzero A5+$0C5A selects type 9"))
        for f in cody.demon_frames(9):
            for parts,facing in ((f["pieces"],1),(f["opposite_facing_pieces"],0)):
                census.frame(demon,unpack_pieces(parts),
                             dict(selector=f["animation"],program=f["program_rom_address"],base=f["base"],
                                  mode=f["compositor"],source=caller,facing=facing,sections=[section]),[6],
                             "source compositor, conditional R6 constructor",
                             field_palette if section.endswith("1") else boss_palette)
    for typ, limit in ((10,1),(11,3),(12,1)):
        bat=census.actors[f"type-{typ:02x}"]
        for section,cursor,guard,offset in (("R6-S1",0x7B,0x4C5C0,6),("R6-S2",0x84,0x4C48E,3)):
            bat["appearances"].setdefault(section,[]).append(dict(kind="conditional bat encounter",
                cursor=cursor,caller=guard,constructor=0x45B18,pickup_offset=offset,maximum_type_slots=limit))
            for f in cody.bat_fixed_frames(typ):
                if typ==12 and f["pickup_offset"]!=offset:
                    continue
                for pieces,facing in ((f["pieces"],1),(f["opposite_facing_pieces"],0)):
                    census.frame(bat,unpack_pieces(pieces),
                                 dict(selector=f["animation"],program=f["program_rom_address"],base=f["base"],
                                      mode=f["compositor"],source=guard,facing=facing,sections=[section],
                                      source_sequence=f["source_sequence"]),[6],"conditional bat encounter",
                                 field_palette if section.endswith("1") else boss_palette)
    wave=census.actors["r3-0d06"]
    for rnd, contexts in ((5, [(112,0x4BEB8,[0x74,0x79],"natural cursor $70"),
                                (109,0x4C388,[0x73],"checkpoint seed"),
                                (110,0x4C39C,[0x79],"checkpoint seed")]),
                           (6, [(135,0x4CA24,[0x73,0x74,0x79],"natural cursor $86/$87"),
                                (132,0x4CC14,[0x79],"checkpoint seed")])):
        section=f"R{rnd}-S2"
        for record,pc,markers,kind in contexts:
            wave["appearances"].setdefault(section,[]).append(dict(kind=kind,
                record=record,constructor_call=pc,marker_requirements=markers,
                qualification="stored marker and matching live hunter required"))
    for rnd in (3,5,6):
        section=f"R{rnd}-S2"
        census.poses(wave,0x0D06,2,(0x25,0x26,*range(0x29,0x30)),[rnd],budget=10,
                     source="$04145A/$043636",sections=[section],palette_reader=boss_palette,
                     status="castle initializer; live hunter match and clipping conditional")
    for key, routes in {
        "r3-0d06": {"R3-S2": (63, 0x04AF0A)}, "type-12": {"R2-S1": (None, 0x045B3A)},
        "type-1c": {"R2-S1": (None, 0x04BBCA), "R5-S1": (None, 0x04BBCA)},
        "type-1d": {"R5-S2": (None, 0x04BA8E)},
    }.items():
        for section, (record, pc) in routes.items():
            census.actors[key]["appearances"][section] = [
                dict(kind="conditional source route; placement coverage partial", record=record, constructor=pc)]


def main():
    sections, schedules = stage_inventory()
    census = Census()
    field_actors(census, sections, schedules)
    player_actors(census)
    bosses = boss_actors(census)
    boss_evidence = add_boss_traces(census, OUT / "boss_arcade_mame.json")
    reward_actors(census, sections, schedules)
    r3_actors(census)
    effects(census)
    prior_scripted(census)
    mame = recorded_mame(census)
    field_evidence = add_field_traces(census, OUT / "field_arcade_mame.json", schedules)

    typedefs = []
    for typ, addr in enumerate(range(0x45592, 0x45642, 8), 8):
        source_template = template(addr)
        known = [k for k, a in census.actors.items() if a.get("type")==typ and
                 (a.get("template")==source_template or a.get("base")==source_template["base"])]
        key = f"type-{typ:02x}"
        if key in census.actors and key not in known:
            known.append(key)
        if typ == 0x1B:
            # $04660A checkpoint path uses this record type directly; other
            # live rock/spike branches add $09EA without loading the template.
            known.append("r3-09ea")
        reason = "live owner not joined; template bytes alone cannot establish a complete actor"
        typedefs.append(dict(type=typ, template=template(addr), census_rows=known,
                             status="linked; live coverage partial" if known else reason))
        if not known:
            census.actor(key, f"Record type ${typ:02X}", "Unresolved templates", type=typ,
                         template=template(addr))["unresolved"].append(dict(reason=reason))
    programs = compositor_inventory()
    classifier = marker_dispatch()
    decoded_programs = {p["program"]: decode_program(p["program"]) for p in programs}
    joins = defaultdict(set)
    for key, actor in census.actors.items():
        for gallery in actor["frames"].values():
            for source in gallery["selectors"]:
                address = source.get("program", source.get("program_rom_address"))
                if address in decoded_programs:
                    joins[address].add(key)
    for address, value in decoded_programs.items():
        value["linked_actor_rows"] = sorted(joins.get(address,()))
    writers = inline_writers()
    seed_domains = scripted_seed_calls()
    direct, hardware = xrefs_inventory()
    markers = sum(len(cells) for s in sections.values() for cells in s["marker_cells"].values())
    repeated_states = {}
    states = []
    for state in range(35):
        addr = 0x40BC2+2*state
        handler = 0x40BC2+signed_word(addr)
        alias = repeated_states.setdefault(handler, state)
        states.append(dict(state=state, table_word=addr, target=handler, alias_of=alias if alias != state else None))
    selected_programs = {(sel.get("mode",sel.get("compositor")),sel.get("selector",sel.get("animation")))
                         for actor in census.actors.values() for variant in actor["frames"].values()
                         for sel in variant["selectors"]}
    metrics = dict(subrounds=len(sections), records=sum(len(s["records"]) for s in sections.values()),
                   backing_cells=sum(sum(s["marker_counts"].values()) for s in sections.values()),
                   backing_marker_candidate_cells_31_7b=markers, schedule_slots=66*5, record_types=len(typedefs),
                   classified_record_types=sum(bool(x["census_rows"]) for x in typedefs),
                   actor_state_rows=len(states), distinct_state_handlers=len(repeated_states),
                   compositor_selector_rows=len(programs), distinct_program_addresses=len({p["program"] for p in programs}),
                   indexed_special_selector_rows=sum(p["handler"] is not None for p in programs),
                   program_addresses_joined_to_actor=len(joins), candidate_graphics_writes=len(writers),
                   zero_displacement_selector_rows=sum(p["displacement"]==0 for p in programs),
                   marker_seed_call_candidates=len(seed_domains["calls"]),
                   program_addresses_unjoined=len(decoded_programs)-len(joins),
                   direct_constructor_publication_refs=len(direct), literal_sprite_ram_refs=len(hardware),
                   game_index_rows=len(census.actors), actor_rows_with_frames=sum(bool(a["frames"]) for a in census.actors.values()),
                   actor_rows_with_appearance=sum(bool(a["appearances"]) for a in census.actors.values()),
                   actor_frame_selector_links=sum(len(f["selectors"]) for a in census.actors.values() for f in a["frames"].values()),
                   compositor_mode_selector_pairs_in_actor_gallery=sum(m is not None and v is not None
                                                                      for m,v in selected_programs),
                   graphics_assemblies=len(census.graphics), palette_assignments=len(census.palettes),
                   graphics_palette_bindings=len(census.variants),
                   arcade_mame_slot_matches=sum(bool(x.get("matching_facings") or x.get("source_graphics_matches")) for x in mame),
                   arcade_mame_boss_frame_variants=len(boss_evidence.get("matched",[])),
                   arcade_mame_boss_rounds=len({x["round"] for x in boss_evidence.get("matched",[])}),
                   arcade_mame_multi_slot_boss_assemblies=len(boss_evidence.get("multi_slot_boss_assemblies",[])),
                   arcade_mame_field_frame_variants=len(field_evidence.get("matched",[])),
                   arcade_mame_field_subrounds=len({(x["round"], x["subround"])
                                                  for x in field_evidence.get("matched",[])}))
    data = dict(status="partial", original_roms=dict(maincpu=sha256(ROM).hexdigest(), pc090oj=sha256(vm.PC090OJ).hexdigest()),
                metrics=metrics, subrounds=sections, field_schedules=schedules,
                family_templates=[template(start+8*i) for start, count in
                    ((0x454BA,3),(0x454D2,3),(0x454EA,3),(0x45502,12),(0x45562,6)) for i in range(count)],
                record_types=typedefs, states=states, compositor_programs=programs, boss_primary=bosses,
                marker_dispatch=classifier, decoded_compositor_resources=decoded_programs,
                candidate_actor_graphics_writes=writers, scripted_marker_seeds=seed_domains,
                boss_arcade_mame_evidence="boss_arcade_mame.json" if boss_evidence else None,
                field_arcade_mame_evidence="field_arcade_mame.json" if field_evidence else None,
                direct_control_flow_refs=direct, literal_sprite_hardware_refs=hardware,
                arcade_mame=mame, actors=census.actors, graphics=census.graphics, palettes=census.palettes,
                variants=census.variants)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "census.json").write_text(json.dumps(data, separators=(",", ":"))+"\n")
    print(json.dumps(metrics, indent=2), flush=True)
    render(data, ROOT / "docs/design/Cody_arcade_actor_census.html", OUT / "gallery_review.png")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reduce-boss-traces", type=Path, help="directory containing r1–r6 raw MAME captures")
    parser.add_argument("--reduce-field-traces", type=Path, help="directory containing r1s1–r6s2 raw MAME captures")
    args = parser.parse_args()
    if args.reduce_boss_traces or args.reduce_field_traces:
        OUT.mkdir(parents=True, exist_ok=True)
    if args.reduce_boss_traces:
        reduce_arcade_traces(args.reduce_boss_traces, OUT / "boss_arcade_mame.json", boss=True)
    if args.reduce_field_traces:
        reduce_arcade_traces(args.reduce_field_traces, OUT / "field_arcade_mame.json", boss=False)
    main()
