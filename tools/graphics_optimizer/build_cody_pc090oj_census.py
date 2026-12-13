#!/usr/bin/env python3
"""Extract an independent PC090OJ census from World Rev 1 arcade evidence."""
from collections import Counter, defaultdict
from csv import DictReader
from functools import cache
from hashlib import sha256
import json
import re
from struct import unpack_from

import compositor_vm as vm
import cody_pc090oj_0322_source as source
import cody_pc090oj_0325_publication as publication
import cody_pc090oj_0328_environment as environment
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


def backing_markers(record, *, marker_offset=0x20):
    # $0559CE/$055A44 encode indexed displacement $20.
    for y in range(16):
        for x in range(16):
            descriptor = 0x1691C + y*0x22C0 + record*0x40 + x*4
            source = word(descriptor+2)
            assert source+0x34 <= len(ROM)
            uniform = word(source+0x20) == 0xFF
            for sx in range(4):
                for sy in range(4):
                    cell = source + (0x22 if uniform else marker_offset + sx*2 + sy*8)
                    yield ROM[cell], [4*x+sx, 4*y+sy], descriptor, cell, uniform


def stage_inventory():
    sections, schedules = {}, {}
    comparison = {}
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
            corrected = list(backing_markers(record))
            # Replay the historical census only for the migration comparison.
            previous = list(backing_markers(record, marker_offset=0x20 if record in (20, 21) else 20))
            old_cells = defaultdict(list)
            new_cells = defaultdict(list)
            for value, xy, _, _, _ in previous:
                if 0x31 <= value <= 0x7B:
                    old_cells[value].append(xy)
            for value, xy, descriptor, address, uniform in corrected:
                marker_counts[value] += 1
                if 0x31 <= value <= 0x7B:
                    new_cells[value].append(xy)
                    markers[record].append(dict(marker=value, source_tile_xy=xy,
                        descriptor_rom_address=descriptor, marker_rom_address=address, uniform=uniform))
            comparison[record] = dict(
                stage=section,
                changed_backing_values=sum(old[0] != new[0] for old, new in zip(previous, corrected)),
                previous_candidate_cells=sum(map(len, old_cells.values())),
                corrected_candidate_cells=len(markers[record]),
                changed_marker_coordinates={
                    value: dict(previous=old_cells.get(value, []), corrected=new_cells.get(value, []))
                    for value in sorted(old_cells.keys() | new_cells.keys())
                    if old_cells.get(value) != new_cells.get(value)
                },
            )
        for block in blocks:
            schedules[f"{rnd}:{block}"] = [
                field_slot(0x4A104 + block*40 + i*8, rnd) for i in range(5)]
        sections[section] = dict(records=list(records), marker_counts=dict(marker_counts),
                                 marker_cells=markers, field_blocks=dict(blocks))
    assert {int(key.split(":")[1]) for key in schedules} == set(range(66))
    return sections, schedules, comparison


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


def program(base, mode, selector, override=None, budget=20, facing=1, mirror_control=0):
    if mode not in vm.COMPOSITOR_TABLES or not 0 <= selector < LIMITS[mode]:
        raise ValueError("selector outside populated table")
    address = vm.COMPOSITOR_TABLES[mode]
    if not signed_word(address+2*selector):
        raise ValueError("zero displacement points back into the selector table")
    state = vm.ActorRenderState(base, selector, mode, facing_02=facing, piece_budget=budget,
                                mirror_control_20=mirror_control,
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
        if "publication" not in selection:
            selection = {**selection, "publication": {"kind": "unresolved"}}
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
        visibility = options.pop("publication", {"kind": "unresolved"})
        for selector in selectors:
            for facing in (1, 0):
                selection = dict(base=base, mode=mode, selector=selector, facing=facing, source=source,
                                 piece_budget=options.get("budget",20),
                                 mirror_control=options.get("mirror_control",0), sections=sections,
                                 publication=visibility)
                try:
                    address, parts = program(base, mode, selector, facing=facing, **options)
                except (vm.SpecialCompositorProgram, ValueError, IndexError) as exc:
                    actor["unresolved"].append(dict(selection=selection, reason=str(exc)))
                    break
                selection["program"] = address
                self.frame(actor, parts, selection, rounds, status, palette_reader)


def field_actors(census, sections, schedules):
    made = set()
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
                actor = census.actor(f"field-{family:02x}", f"Field enemy family ${family:02X}",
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


def boss_scene_palette(rnd, nibble, step=7):
    initializer = boss_palette(rnd, nibble)
    if nibble != 15:
        return initializer
    pen_zero = initializer["words"][0]
    red, green, blue = (2*((pen_zero>>shift)&15) for shift in (8,4,0))
    words = [red | green<<5 | blue<<10, *source.boss_fade_words(rnd, step)]
    return dict(bank=0x4F, words=words, encoding="writer_xbgr555", rgb=[rgb(w,"live") for w in words],
                state=f"bank $4F original writer phase {step}", transparent_pen=0, writer=0x47004,
                input_row=0x4708C+30*(rnd-1), valuation_lut=0x46F84, step=step)


def add_boss_source_sequences(census):
    for rnd in range(1,7):
        key = f"boss-{rnd}"
        boss = census.actors[key]
        stage = f"R{rnd}-S3"
        for label, writer, selectors in source.boss_sequences(rnd):
            census.poses(boss, boss["template"]["base"], boss["compositor"], sorted(set(selectors)), [rnd],
                         budget=10 if rnd == 6 else 20, source=writer, status=label, sections=[stage],
                         palette_reader=boss_scene_palette,
                         publication=dict(kind="normal", writer=writer, publisher=0x45DFA,
                                          assembled=(rnd in (1,2,3,4)), palette_phase=7))
        if rnd == 6:
            # The phase-0 initializer is parked before placement. Visible
            # attack poses of the four components are retained independently.
            boss["unresolved"].append(dict(reason="Synchronized live assembly still needs joint coordinate/state proof."))
    for rnd, typ, mode in ((1,0x0F,1),(5,0x11,1),(6,0x18,2),(6,0x19,2),(6,0x1A,2)):
        aux = census.actors[f"boss-aux-{typ:02x}"]
        # R1 uses the first five six-piece effect slots. The five R5 structural
        # slots span the ten- and twenty-piece ranges of the same publisher.
        budgets = {1:(6,), 5:(10,20), 6:(20,)}[rnd]
        for label, writer, selectors in source.auxiliary_sequences(typ):
            for budget in budgets:
                census.poses(aux,aux["template"]["base"],mode,sorted(set(selectors)),[rnd],
                             budget=budget,source=writer,status=label,sections=[f"R{rnd}-S3"],
                             palette_reader=boss_scene_palette,
                             publication=dict(kind="conditional", writer=writer, publisher=0x45DFA,
                                              palette_phase=7))

    # The entrance retains the primary selector in the ordinary phase-zero
    # path. R6 is kept as component evidence until the synchronized witness.
    for rnd in range(1, 5):
        actor = census.actors[f"boss-{rnd}"]
        seed = actor["template"]["selector"]
        for step in range(8):
            facing = int(step != 0)
            pc, parts = program(actor["template"]["base"], 1, seed, facing=facing)
            census.frame(actor, parts,
                         dict(selector=seed, mode=1, program=pc, facing=facing, source=0x42332,
                              sections=[f"R{rnd}-S3"], publication=dict(
                                  kind="transient", publisher=0x45DFA, palette_phase=step,
                                  writer=0x47004, assembled=True, sequence_step=step)),
                         [rnd], "entrance fade after placement",
                         lambda r, n: boss_scene_palette(r, n, step))

    # At this exact constructor boundary $42380 has placed all five R5
    # structural slots. Publish their own ordered component lists plus BODY.
    actor = census.actors["boss-5"]
    # After fade the first state-2 update calls $046E80. The five children
    # retain $89 before the $04DFF8 counters can rewrite their selectors.
    entries = [(0x82, step) for step in range(8)]
    entries.extend((0x82 + delta, None) for delta in dict.fromkeys(ROM[0x46E9C:0x46EAC]))
    for body_selector, step in entries:
        facing = 0
        combined, owners = [], []
        for slot, addr, dx, dy, budget in source.r5_entry_slots(facing):
            t = template(addr)
            selector = body_selector if slot == 0x708 else t["selector"]
            pc, parts = program(t["base"],1,selector,budget=budget,facing=facing)
            owners.append(dict(arcade_slot=slot,template=addr,program=pc,selector=selector,
                               offset=[dx,dy],slots=budget))
            combined.extend([code,x+dx,y+dy,h,v,n] for code,x,y,h,v,n in parts)
        if step is None:
            witness = dict(kind="normal", publisher=0x45DFA, writer=0x46E80,
                           palette_phase=7, assembled=True, clock_rows=[
                               position for position, delta in enumerate(ROM[0x46E9C:0x46EAC])
                               if 0x82 + delta == body_selector])
        else:
            witness = dict(kind="transient", publisher=0x45DFA, writer=0x47004,
                           palette_phase=step, assembled=True, sequence_step=step)
        census.frame(actor, combined, dict(source=0x4236A if step is not None else 0x46E80,
                     placement=0x42380, offset_table=0x43484, component_owners=owners,
                     facing=facing, sections=["R5-S3"], publication=witness), [5],
                     "state-2 body clock with five retained structural selectors" if step is None else
                     "placed entrance structure while phase zero inhibits component updates",
                     lambda r, n: boss_scene_palette(r, n, step if step is not None else 7))

    actor = census.actors["boss-6"]
    for facing in (0, 1):
        parts, owners = [], []
        for slot, addr, selector, (dx, dy), budget, part_facing in publication.dragon_slots(facing):
            t = template(addr)
            pc, components = program(t["base"], 2, selector, budget=budget, facing=part_facing)
            owners.append(dict(arcade_slot=slot, template=addr, program=pc, selector=selector,
                               offset=[dx,dy], slots=budget, facing=part_facing))
            parts.extend([code,x+dx,y+dy,h,v,n] for code,x,y,h,v,n in components)
        census.frame(actor, parts, dict(source=0x4E29C, placement=[0x4E7C6,0x4E69C],
                     component_owners=owners, facing=facing, sections=["R6-S3"],
                     publication=dict(kind="normal", publisher=0x45DFA, writer=0x4E37E,
                                      palette_phase=7, assembled=True, sequence_step=0)),
                     [6], "joint state 2 after the first active update of all four slots", boss_scene_palette)


def add_scripted_source_sequences(census):
    actor = census.actors["type-12"]
    census.poses(actor,0x0400,1,source.r2_insect_selectors(),[2],
                 source=0x42A96,budget=4,sections=["R2-S1"],
                 status="original clock table; high-bank variants require a separate spawn")
    actor["unresolved"] = [
        row for row in actor["unresolved"] if "Complete live and checkpoint" not in row["reason"]]
    actor["unresolved"].append(dict(reason="Full R2 schedule and alternate palette-writer coverage remain open."))


def add_boss_attack_actors(census):
    batch = census.actor("boss-projectile-16", "Boss projectile · type $16",
                         "Projectiles", type=0x16, base=0x0D56, constructor=0x4CD42)
    for rnd, route in source.batch_attack_routes().items():
        stage = f"R{rnd}-S3"
        batch["appearances"][stage] = [dict(kind="conditional boss attack", **route)]
        for budget in (6, 4):
            census.poses(batch, 0x0D56, 1, (0xED, 0xEE, 0xEF), [rnd],
                         budget=budget, source=0x421D8, sections=[stage],
                         status="boss attack projectile; shared clock selector",
                         palette_reader=boss_scene_palette)
    child = census.actor("boss-projectile-05", "Round 5 boss projectile · type $05",
                         "Projectiles", type=5, base=0x09DC, constructor=0x434EA)
    stage = "R5-S3"
    child["appearances"][stage] = [dict(kind="conditional structural attack",
                                      caller=0x4E11C, writer=0x4E0F2, offset_table=0x4E134)]
    for budget in (6, 4):
        census.poses(child, 0x09DC, 1, (0xBF, 0xC0, 0xC1), [5],
                     budget=budget, source=0x42D02, sections=[stage], mirror_control=1,
                     status="live projectile cycle", palette_reader=boss_scene_palette,
                     publication=dict(kind="conditional", publisher=0x45DFA, writer=0x42D02, palette_phase=7))
        for step, selector in enumerate(publication.r5_projectile_retirement()):
            census.poses(child, 0x09DC, 1, [selector], [5], budget=budget, source=0x42B7C,
                         sections=[stage], mirror_control=1, palette_reader=boss_scene_palette,
                         status="high-bit expiry retirement; six ticks per table row",
                         publication=dict(kind="transient", publisher=0x45DFA, writer=0x42B7C,
                                          palette_phase=7, sequence_step=step))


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
        census.poses(boss, t["base"], mode, [t["selector"]], [rnd], budget=10 if rnd == 6 else 20,
                     status="constructor seed at parked Y $0180", palette_reader=boss_palette,
                     publication=dict(kind="initializer", constructor=0x453A8, parked_y=0x180))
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
        census.poses(actor, t["base"], mode, [t["selector"]], [rnd], budget=6 if rnd == 1 else 20,
                     status="constructor resource; stage publication guards pending",
                     palette_reader=boss_palette,
                     publication=dict(kind="initializer", constructor=initializer))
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


def reward_actors(census, sections, schedules):
    for kind in range(1, 18):
        title = f"Reward kind ${kind:02X}"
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
        0x0266: "Floor spears · marker $46", 0x00F4: "Swinging rope",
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
            if base == 0x0266 and f.get("animation") in (0x75, 0x76):
                continue
            if qualifier in {"conditional_generic_retirement", "visual_identity_unresolved"}:
                owner = actor
                if base == 0x0266:
                    owner = census.actor("r3-0266-marker6c", "Base $0266 · marker $6C/$6D",
                                         "Unresolved resources", base=0x0266,
                                         evidence="$043C6A/$043C82 change the prior slot's marker and base")
                owner["unresolved"].append(dict(selector=f.get("animation"), program=f.get("program_rom_address"),
                                                 reason=qualifier, geometry=f.get("pieces", []),
                                                 step=f.get("position_step"), seed=f.get("seed_selector")))
                continue
            selector = {k: f[k] for k in ("animation", "compositor", "program_rom_address", "seed_selector",
                                          "position_step", "hazard_sequence", "evidence") if k in f}
            selector["sections"] = ["R3-S1"]
            anim = f.get("animation")
            # Reuse the independently established update/seed pairs. Other
            # compositions stay unresolved until their publication is joined.
            qualified = ((base == 0x01FC and anim in (0x89,0x8A,0x8B,0x8C))
                         or (base == 0x09EA and anim in (0xF6,0xF7))
                         or (base == 0x00F4 and qualifier == "recognizable_gameplay"))
            if qualified:
                selector["publication"] = dict(kind="conditional", publisher=0x41E48,
                                                marker_guard=True, retained_seed=f.get("seed_selector"))
            census.frame(actor, unpack_pieces(f.get("pieces", [])), selector, [3],
                         "position update using resident graphics" if "position_step" in f else "source composition")
            appearance = dict(kind="conditional scripted marker", cursor=f.get("candidate_live_cursors", []))
            appearances = actor["appearances"].setdefault("R3-S1", [])
            if appearance not in appearances:
                appearances.append(appearance)
    spears = census.actors["r3-0266"]
    spears["appearances"]["R3-S1"] = [
        dict(kind="conditional scripted marker", constructor_call=0x4B0E0,
             marker=0x46, slot=0x448, marker_address=0x10FB70),
    ]
    for step, (selector, row, phase, pieces) in enumerate(publication.floor_spear_sequence()):
        record = dict(animation=selector, compositor=0, program_rom_address=vm.program_address(selector, 0),
                      hazard_sequence="Marker $46 extension and retraction",
                      position_step=row, sections=["R3-S1"], seed_selector=0x75,
                      publication=dict(kind="conditional", publisher=0x41E48, writer=0x4B106 if row is None else 0x442BA,
                                       sequence_step=step, geometry_phase=phase, table_row=row,
                                       palette_banks=[0x3C,0x3D]))
        if row is None:
            del record["position_step"]
        def signed_position(value):
            return ((value + 256) & 511) - 256
        census.frame(spears, [[p.tile,signed_position(p.x),signed_position(p.y),p.hflip,p.vflip,p.palette]
                              for p in pieces], record, [3],
                     "full seed before position loop" if row is None else
                     "position update retains attributes and rewrites two cap tiles")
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


def environmental_actors(census, subrounds, marker_comparison, live_joins):
    index = []
    for family in environment.FAMILIES:
        actor = census.actor(f"environment-{family['key']}", family["title"],
                             "Hazards and environmental actors", evidence=family["lifecycle"],
                             constructor=family["marker_entry"], state=family["state"], compositor=0)
        actor["appearances"], routes = environment.marker_appearances(
            family, subrounds, marker_comparison, live_joins)
        actor["unresolved"].append(dict(reason=family["unresolved"]))
        index.append(dict(key=family["key"], **{
            k: v for k, v in family.items() if k not in {"routes", "key", "title", "unresolved"}},
            source_routes=routes))
        by_base = defaultdict(list)
        for stage, arrivals in actor["appearances"].items():
            for base in {arrival["base"] for arrival in arrivals}:
                by_base[base].append(stage)
        for base, stages in by_base.items():
            for selection, parts in environment.pieces_for(family, base):
                selector = selection["selector"]
                selector_pc = vm.program_address(selector, 0)
                for stage in stages:
                    rnd = int(stage[1])
                    phase = selection["phase"]
                    initializer = family["marker_entry"]
                    if family.get("dynamic_routes") and stage == "R2-S2":
                        initializer = 0x461CE
                    evidence = dict(kind="transient" if phase == "breakup" else "conditional",
                                    publisher=0x41DBC if "fixed_slot" in family else 0x41E48,
                                    compositor_entry=0x3D054,
                                    writer=0x40E0E if phase == "breakup" else
                                    initializer if phase == "seed" else
                                    family.get("phase_clock", {}).get("selector_writer", family["handler"]),
                                    geometry_phase=phase, sequence_step=selection["step"],
                                    marker_guard=True)
                    arrivals = [route for route in actor["appearances"][stage] if route["base"] == base]
                    if all(route.get("placement_status") == "needs_requalification" for route in arrivals):
                        evidence.update(kind="unresolved", stage_placement="needs_requalification")
                    if family["state"] == 0x17:
                        evidence["additional_field_publication_guard"] = (
                            "$03EFC8: bit 7 of actor+$34 is set or (actor X & $01FF) < $0180")
                    placement = dict(selection, mode=0, base=base, program=selector_pc,
                                     source=evidence["writer"], sections=[stage], publication=evidence)
                    if "row" in selection:
                        placement["position_step"] = selection["row"]
                    census.frame(actor, parts, placement, [rnd],
                                 "retained tile and attribute words" if "row" in selection else
                                 "shared retirement" if phase == "breakup" else "full seed composition",
                                 field_palette if stage.endswith("1") else boss_palette)
    return index


def add_record21_relationship(census, sections):
    join = environment.record21_live_join(sections)
    actor = census.actors["r3-01fc"]
    actor["appearances"]["R1-S2"] = [dict(
        kind="conditional source-qualified predecessor", marker=water["marker"],
        constructor_operand=water["seed_operand"], backing_records=[20], slot=water["slot"],
        alternate_slot=water["carried_slot"], alternate_installer=water["carried_installer"],
        guard="Checkpoint seed 19 advances to cursor 20 during initial fill, or state $1A hands off the live slot. $0418A2 requires the record-20 marker.",
    ) for water in join["waters"]]
    for selector, seed, row, pieces in environment.record20_water_pieces():
        witness = dict(mode=0, base=0x01FC, selector=selector,
                       program=vm.program_address(selector,0), sections=["R1-S2"],
                       source=0x439CC, per_actor_y_adjustment=True,
                       publication=dict(kind="conditional", publisher=0x41E48,
                                        marker_guard=True, retained_seed=seed))
        if row is not None:
            witness.update(seed_selector=seed, position_step=row)
        census.frame(actor, pieces, witness, [1],
                     "R1 falling water relative to the stream head", boss_palette)
    return join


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
        title = {"r3-0d06": "Scripted marker actor · base $0D06", "type-12": "Round 2 flying actor · type $12",
                 "type-1c": "Scripted actor · type $1C", "type-1d": "Scripted actor · type $1D"}[key]
        actor = census.actor(key, title, "Scripted and conditional",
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
    sections, schedules, marker_comparison = stage_inventory()
    census = Census()
    field_actors(census, sections, schedules)
    player_actors(census)
    bosses = boss_actors(census)
    reward_actors(census, sections, schedules)
    r3_actors(census)
    live_joins = environment.r1s1_live_joins(sections)
    environmental = environmental_actors(census, sections, marker_comparison, live_joins)
    record21_join = add_record21_relationship(census, sections)
    effects(census)
    prior_scripted(census)
    add_scripted_source_sequences(census)
    add_boss_source_sequences(census)
    add_boss_attack_actors(census)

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
    with (EXPORT / "linear_disassembly.tsv").open() as f:
        listing = [(int(row["arcade_pc"],16), row["text"]) for row in DictReader(f,delimiter="\t")]
    environmental_candidates = environment.discover_installers(listing, classifier)
    decoded_programs = {p["program"]: decode_program(p["program"]) for p in programs}
    joins = defaultdict(set)
    for key, actor in census.actors.items():
        for gallery in actor["frames"].values():
            for selection in gallery["selectors"]:
                owners = selection.get("component_owners", ())
                addresses = [selection.get("program", selection.get("program_rom_address")),
                             *(owner["program"] for owner in owners)]
                for address in addresses:
                    if address in decoded_programs:
                        joins[address].add(key)
    for address, value in decoded_programs.items():
        value["linked_actor_rows"] = sorted(joins.get(address,()))
        value["association"] = ("source actor/component association" if address in joins else
            "unresolved: no qualified consumer connecting this selector to a live actor base and publishing slot")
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
                   graphics_palette_bindings=len(census.variants))
    data = dict(status="partial", original_roms=dict(maincpu=sha256(ROM).hexdigest(), pc090oj=sha256(vm.PC090OJ).hexdigest()),
                metrics=metrics, subrounds=sections, field_schedules=schedules,
                family_templates=[template(start+8*i) for start, count in
                    ((0x454BA,3),(0x454D2,3),(0x454EA,3),(0x45502,12),(0x45562,6)) for i in range(count)],
                record_types=typedefs, states=states, compositor_programs=programs, boss_primary=bosses,
                marker_dispatch=classifier, decoded_compositor_resources=decoded_programs,
                candidate_actor_graphics_writes=writers, scripted_marker_seeds=seed_domains,
                direct_control_flow_refs=direct, literal_sprite_hardware_refs=hardware,
                direct_presentation_rows=source.direct_presentation_rows(),
                environmental_routes=environmental,
                backing_marker_correction=marker_comparison,
                r1s1_environmental_live_joins=live_joins,
                record21_environmental_join=record21_join,
                environmental_installer_candidates=environmental_candidates,
                boss_palette_publication=publication.BOSS_PALETTE_PATH,
                actors=census.actors, graphics=census.graphics, palettes=census.palettes, variants=census.variants)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "census.json").write_text(json.dumps(data, separators=(",", ":"))+"\n")
    print(json.dumps(metrics, indent=2), flush=True)
    render(data, ROOT / "docs/design/Cody_arcade_actor_census.html", OUT / "gallery_review.png")


if __name__ == "__main__":
    main()
