"""Source-qualified environmental PC090OJ activation and retained slot decoding."""
from collections import defaultdict
import re
from struct import unpack_from

import compositor_vm as vm


# These records contain matching marker bytes but are outside the proven
# route frontier, or still need a live-slot predecessor.
UNJOINED_RECORDS = {
    0x4C70C: {121},
    0x466F0: {34},
    0x4641A: {34},
    0x464C0: {34},
}

# A route joins an actual owner to the live-marker requirement. The census
# separately checks each original backing record for that route's marker.
# seed_site and trigger need not be the same PC when a slot is reassigned.
FAMILIES = (
    dict(key="0179", title="Breakable rock block · marker $48", bases=(0x179,),
         marker_entry=0x41B6C, state=0x1E, handler=0x40E88, seed=0x70,
         retirement=(0x70, 0x71, 0x72, 0x73), interaction=0x4497E,
         lifecycle="Weapon overlap via $04497E/$044C5A. $044804/$0448B2 arms shared retirement; $040E0E advances every six updates after its first tick, then $040E8E removes or reassigns the slot.",
         routes=(("R1-S1",0x48,0x4678C,0x179,"initial cursor below $02"),
                 ("R2-S2",0x48,0x46758,0x179,"checkpoint cursor $27–$2A"),
                 ("R4-S1",0x48,0x4B860,0x179,"cursor $4F marker-$71 event arms A5+$028A; phase four replaces slot $0388"),
                 ("R6-S1",0x48,0x4C70C,0x179,"cursor $81 and A5+$0206 phase one following the cursor $80 retirement event")),
         unresolved="R6 backing record 121 has a $48 candidate. The replacement at $0438AC can create this base from $6E, but its earlier R6 input slot is still unjoined."),
    dict(key="0235", title="Suspended spike plate · base $0235", bases=(0x235,),
         marker_entry=0x41834, state=0x18, handler=0x44082, seed=0x91,
         position=0x92, rows=32, chain=(0x3C75C,7),
         interaction=0x4456C,
         lifecycle="Selector $92 descends and retracts using retained graphic words. Extended contact uses the marker-$45 indexed box at $04456C; losing the marker can clear or replace the slot at $044082.",
         routes=(("R1-S2",0x45,0x43984,0x235,"Record 20 falling water loses $4B/$57/$58. $043984 rearms its slot at $45; record 21 vertical publication and the same-row ordinal scan must agree."),
                 ("R3-S2",0x45,0x4665C,0x235,"checkpoint cursor $3E–$41"),
                 ("R4-S2",0x45,0x4B524,0x235,"A5+$0220 armed by marker $46 at cursor $5A; installer waits for both slots")),
         dynamic_routes=((0x45,0x46240,0x46264,0x10F930,1),
                         (0x6A,0x4626C,0x46290,0x10F940,1),
                         (0x6B,0x462D4,0x462F8,0x10F950,3)),
         unresolved="Exact R1 activation depends on the source slot's lifetime and the live scan/camera alignment. Round 2 placements use live marker writes and scroll-relative anchors."),
    dict(key="0236", title="Telescoping ceiling press · marker $47", bases=(0x236,),
         marker_entry=0x41A14, state=0x1C, handler=0x44082, seed=0x77,
         position=0x78, rows=40, chain=(0x3C7A4,6),
         interaction=0x444F8,
         lifecycle="Selector $78 extends and retracts the resident piston. The state-$1C contact path reports its position to $04451E. Marker loss retires or retargets the slot.",
         routes=(("R1-S2",0x47,0x467F8,0x236,"checkpoint cursor $10–$13"),
                 ("R4-S2",0x47,0x4B5D6,0x236,"A5+$02C6 reaches phase two after marker $46 arms it at cursor $57")),
         unresolved="The $47 cell in R2 backing record 44 and alternate base-$0236 marker reassignment at $043C34 need qualified predecessor routes."),
    dict(key="0546", title="Sliding four-piece hazard · base $0546", bases=(0x546,),
         marker_entry=0x417D2, state=0x17, handler=0x43F88, seed=0xEF,
         position=0xF0, rows=24, chain=(0x3C550,1),
         interaction=0x4451E,
         lifecycle="Four entries translate horizontally by 1 to 48 pixels and back at fixed Y. $044048/$04406C advance to row 23 and back, with a per-slot starting delay. The state-$17 contact path publishes an environmental contact event. Marker loss branches to clear or another marker/base at $043F88.",
         routes=(("R2-S1",0x59,0x466F0,0x546,"early Round 2 checkpoint seed"),
                 ("R2-S1",0x59,0x4641A,0x546,"$041816 encounter controller arms the position-window installer"),
                 ("R2-S1",0x5A,0x4641A,0x546,"later phase of A5+$0288"),
                 ("R2-S1",0x5A,0x464C0,0x546,"A5+$021C encounter phase"),
                 ("R2-S1",0x5B,0x464C0,0x546,"A5+$021C encounter phase"),
                 ("R2-S1",0x5C,0x464C0,0x546,"A5+$021C encounter phase"),
                 ("R2-S1",0x5D,0x43FD0,0x546,"marker $59 expires before cursor $23; $043FB6 adds four and $043FD0 retains base $0546"),
                 ("R5-S1",0x59,0x4C366,0x546,"checkpoint cursor $65–$67"),
                 ("R5-S1",0x5A,0x4C020,0x546,"A5+$02C4 encounter phase"),
                 ("R5-S1",0x5B,0x4C02E,0x546,"A5+$02C4 encounter phase")),
         unresolved="R2 record 34 marker matches need a live predecessor. Replacement base $05E9 uses a separate marker class ($041792), state $16 and selectors $F1–$F4."),
    dict(key="05e9", title="Pulsing contact column · base $05E9", bases=(0x5E9,),
         marker_entry=0x41792, state=0x16, handler=0x43AE6, seed=0xF1,
         live_selectors=(0xF1,0xF2,0xF3,0xF4), interaction=0x4467C,
         phase_clock=dict(selector_writer=0x43B14, update_counter=0x200,
                          counter_increment=0x3A7B0, slot_index=0x214,
                          counter_mask=0x0C, counter_shift=2),
         contact=dict(marker_table=0x44582, marker_class=0x82, rectangle_table=0x44CE0,
                      rectangle=(-16,16,-32,0), event_writer=0x44A26, event_value=0x1E,
                      event_reader=0x54A40, dispatch_operand=0x55194, effect_writer=0x553EE,
                      movement_entry=0x52304, effect_duration_updates=16),
         lifecycle="$041792 places a stationary column. $043B14 selects four full poses from the gameplay update counter and actor slot index. Contact class $82 sends event $1E to $0553EE, which refreshes the timed player-movement effect. On marker loss, $43AE6 clears $5E/$5F or reuses $60 as the swinging-rope base $00F4 with marker $4F.",
         routes=(("R2-S1",0x5E,0x43FC4,0x5E9,"state $17 marker $5A expires before cursor $23; installed by $04644A or $0464C0"),
                 ("R2-S1",0x5F,0x43FC4,0x5E9,"state $17 marker $5B expires before cursor $23; installed by $0464E6/$0464EC"),
                 ("R2-S1",0x60,0x43FC4,0x5E9,"state $17 marker $5D expires before cursor $23; earlier $59→$5D uses $043FD0"),
                 ("R5-S1",0x5E,0x4BF58,0x5E9,"A5+$02C6 armed at cursor $68 with A5+$048D set; phase two installs slot $03C8 after three slots clear"),
                 ("R5-S1",0x5F,0x4BF74,0x5E9,"phase three waits for state in slot $03C8, then installs slot $0448"),
                 ("R5-S1",0x60,0x4BF88,0x5E9,"phase three installs slot $0408, then restores marker $55 in slot $0488")),
         unresolved="The exact frame and camera position of each live marker match depend on gameplay. The cartridge assigns no name to this column in the recovered route. No additional subround has a joined marker and installer."),
    dict(key="0dab", title="Brick column overlay · marker $49", bases=(0xDAB,),
         marker_entry=0x41B32, state=0, handler=0x42BC8, seed=0x74,
         interaction=None, fixed_slot=0x588, budget=13,
         lifecycle="Materialization copies the placed record to A5+$0588 and clears the source record. The fixed-slot publisher $041DBC emits its 13-piece composite. The slot has no independent movement table on this route.",
         routes=(("R1-S1",0x49,0x467B6,0xDAB,"checkpoint cursor $06–$0F, selector preset at $0467AE"),
                 ("R1-S1",0x49,0x40F82,0xDAB,"rope marker loss before cursor $10 retargets the actor")),
         unresolved="R2 also has a $49 backing cell. Its producer and matching fixed-slot retirement are unresolved."),
)


def signed9(value):
    return ((value + 256) & 511) - 256


def collision_cell(cell, *, vertical=False):
    """Map a decoded backing cell through the original strip writer."""
    x, y = cell["source_tile_xy"]
    if vertical:
        publication = (x & ~3) + (3 - y % 4)
        ring_x, ring_y = (y & ~3) + x % 4, 63 - publication
        timing = {"vertical_publication": publication}
    else:
        ring_x, ring_y = x, y
        timing = {"horizontal_publication": x}
    return dict(cell, **timing, collision_ring_xy=[ring_x, ring_y],
                collision_address=0x10DE00 + 128 * ring_y + 2 * ring_x)


def record21_live_join(subrounds):
    """Project the vertical strip targets and retain the scanner's live guard."""
    stage = subrounds["R1-S2"]["marker_cells"]
    slots = ((0x4B,0x02C8,0x46820,0x53,0x03C8,0x451B6),
             (0x57,0x0308,0x46832,0x54,0x0408,0x4520E),
             (0x58,0x0348,0x46844,0x55,0x0448,0x4523A))
    waters = []
    for ordinal, (marker, slot, seed, predecessor, carried_slot, flame) in enumerate(slots):
        backing = [cell["source_tile_xy"] for cell in stage[20] if cell["marker"] == marker]
        assert {y for x,y in backing} == {38}
        waters.append(dict(slot=slot, marker=marker, source_xy=backing,
                           seed_operand=seed, carried_marker=predecessor,
                           carried_slot=carried_slot, carried_installer=flame,
                           carried_writer=0x43BEA, plate_ordinal=ordinal,
                           vertical_overwrite_publication=63-38))
    cells = []
    for cell in stage[21]:
        if cell["marker"] != 0x45:
            continue
        cells.append(collision_cell(cell, vertical=True))
    return dict(stage="R1-S2", predecessor_record=20, target_record=21,
                checkpoint=dict(seed_record=19, fill=0x503DC, fill_publications=64,
                                advance=0x558E0, installer_cursor=20, installer=0x4681A),
                installer=0x43984, waters=waters, selector=1, strip_writer=0x55A14,
                collision_store=0x55A62, marker_displacement=0x20, target_cells=cells,
                scanner=0x41064, pointer_reader=0x53A2E, scanner_screen_y=8,
                first_column_bias_pixels=16, column_stride_tiles=4, column_count=16,
                scan_witness=dict(scroll_x=0,scroll_y=248,collision_row=34,
                                  ordered_marker_columns=[26,34,42],
                                  latched_marker_columns=[27,35,43]),
                anchor_adjustment=[8,-80], release=0x4409C)


def r1s1_live_joins(subrounds):
    stage = subrounds["R1-S1"]["marker_cells"]
    joins = {}
    for (record, marker, base, seed, scroll_x, columns, scan_y, anchor_y,
         handler, publisher, installers) in (
            (1, 0x48, 0x179, 0, 40, 40, 128, -32, 0x41B6C, 0x41E48, (0x4678C,)),
            (15, 0x49, 0xDAB, 12, 392, 60, 64, -31, 0x41B32, 0x41DBC, (0x467B6, 0x40F82)),
    ):
        cells = [collision_cell(cell) for cell in stage[record] if cell["marker"] == marker]
        first = cells[0]
        joins[base] = dict(
            stage="R1-S1", record=record, marker=marker, base=base,
            seed_record=seed, first_streamed_record=seed+1, fill=0x503DC,
            selector=0, strip_writer=0x55968, collision_store=0x559EC,
            installer_operands=installers, source_slot=0x02C8, target_cells=cells,
            placement_status="source_qualified_conditional",
            hunter_update=0x41180, ordinary_scan=0x411C4, collision_reader=0x53A2E,
            acquisition=0x41362, materializer=handler, publisher=publisher, compositor=0x3D054,
            anchor_adjustment=[8, anchor_y],
            scan_witness=dict(scroll_x=scroll_x, scroll_y=272, columns_published=columns,
                              scan_x=320, matched_scan_y=scan_y,
                              collision_ring_xy=first["collision_ring_xy"],
                              collision_address=first["collision_address"]),
        )
    joins[0x179].update(state=0x1E, retained_marker_check=0x40E74, lost_marker_dispatch=0x40E88,
                        breakup_writer=0x448B2, breakup_update=0x40E0E, replacement=0x40E8E)
    joins[0xDAB].update(fixed_slot=0x0588, owner_copy=0x41B60, old_slot_clear=0x41B66,
                        type=1, selector_pose=0x74, marker_recheck_after_transfer=False,
                        fixed_update=0x42BC8, reset_clear=0x3A592,
                        rope_marker=0x4F, rope_backing_record=5, rope_retirement=0x40F52)
    return joins


def record20_water_pieces():
    """Produce R1 state-$19 poses relative to the stream head."""
    emitted = {}
    for selector in range(0x87,0x90):
        address = vm.program_address(selector,0)
        if selector not in (0x8A,0x8C):
            pieces = vm.visible_pieces(vm.ActorRenderState(
                0x01FC, selector, 0, piece_budget=10, mirror_control_20=1, state_03=1))
            emitted[selector] = pieces
            yield selector, None, None, [[p.tile,signed9(p.x),signed9(p.y),p.hflip,p.vflip,p.palette]
                                         for p in pieces]
            continue
        seed = selector - 1
        table, = unpack_from(">I", vm.MAINCPU, address+2)
        stride = 4 if selector == 0x8A else 5
        for row in range(8):
            offsets = unpack_from(">5b", vm.MAINCPU, table + row*5)[:stride]
            yield selector, seed, row, [[p.tile,0 if i < stride else -16,offsets[i % stride],
                                        p.hflip,p.vflip,p.palette]
                                       for i,p in enumerate(emitted[seed])]


def pieces_for(family, base):
    # Environment templates set both +3 and +$20. $03CA26 therefore selects
    # the forward-coordinate branch regardless of the unused facing byte.
    budget = family.get("budget",10)
    seed = lambda selector: vm.visible_pieces(vm.ActorRenderState(
        base, selector, 0, piece_budget=budget, mirror_control_20=1, state_03=1))
    def convert(pieces):
        return [[p.tile & 0x1FFF, signed9(p.x), signed9(p.y), p.hflip, p.vflip, p.palette]
                for p in pieces]
    first = family["seed"]
    if "live_selectors" in family:
        for step, selector in enumerate(family["live_selectors"]):
            yield dict(selector=selector, phase="live", step=step), convert(seed(selector))
        return
    retained = seed(first)
    yield dict(selector=first, phase="seed", step=0), convert(retained)
    for step, selector in enumerate(family.get("retirement",())):
        yield dict(selector=selector, phase="breakup", step=step), convert(seed(selector))
    if "position" not in family:
        return
    selector = family["position"]
    handler, width = family["chain"]
    address = vm.program_address(selector,0)
    table = int.from_bytes(vm.MAINCPU[address+2:address+6],"big")
    assert vm.SPECIAL_HANDLERS[vm.MAINCPU[address] & 0xF0] == handler
    count = family["rows"]
    phase_rows = (("extend",range(count)), ("retract",range(count-1,-1,-1)))
    if handler == 0x3C550:
        phase_rows = (("advance",range(count)), ("return",range(count-1,-1,-1)))
    step = 0
    for phase, rows in phase_rows:
        for row in rows:
            step += 1
            values = unpack_from(f">{width}b", vm.MAINCPU, table + width * row)
            if handler == 0x3C550:
                coordinates = [(values[0]+16*i,0) for i in range(4)]
            elif handler == 0x3C75C:
                coordinates = [(-8,-16), *zip((-8,0,-16,-8,-8,-8,-8),values)]
            else:
                coordinates = [(0,-32),(0,-48),(-16,-32),(-16,-48),
                               *((-8,value) for value in values)]
            assert len(coordinates) == len(retained)
            parts = [vm.SATPiece(p.word0,y,p.tile,x) for p,(x,y) in zip(retained,coordinates)
                     if y != -1]
            yield dict(selector=selector, phase=phase, step=step, row=row,
                       seed_selector=first, position_table=table, position_writer=handler), convert(parts)


def marker_appearances(family, subrounds, marker_comparison, live_joins):
    appearances = defaultdict(list)
    census = []
    for stage, marker, site, base, guard in family["routes"]:
        support = []
        for record, cells in subrounds[stage]["marker_cells"].items():
            if any(cell["marker"] == marker for cell in cells):
                support.append(record)
        pending = sorted(set(support) & UNJOINED_RECORDS.get(site, set()))
        support = sorted(set(support) - set(pending))
        route = dict(kind="conditional marker plus original installer", marker=marker,
                     constructor_operand=site, base=base, guard=guard,
                     backing_records=support, unjoined_backing_records=pending)
        changed = [record for record in support
                   if marker in marker_comparison[record]["changed_marker_coordinates"]]
        join = live_joins.get(base)
        if join and stage == join["stage"] and site in join["installer_operands"] and join["record"] in changed:
            changed.remove(join["record"])
            route["live_qualified_records"] = [join["record"]]
        if changed:
            route["requalification_records"] = changed
            if changed == support:
                route["placement_status"] = "needs_requalification"
        if support:
            appearances[stage].append(route)
        census.append(dict(stage=stage, **route))
    for marker, installer, writer, address, phase in family.get("dynamic_routes", ()):
        route = dict(kind="conditional scripted live marker", marker=marker, base=0x235,
                     constructor_operand=0x4676E, installer=installer, marker_writer=writer,
                     marker_address=address, backing_records=[], unjoined_backing_records=[],
                     guard=f"$040EC6 arms A5+$028A after the rock-block retirement. "
                           f"$046216 phase {phase} installs state $18 and selector $91 through $0461CE.")
        appearances["R2-S2"].append(route)
        census.append(dict(stage="R2-S2", **route))
    return dict(appearances), census


def discover_installers(listing, classifier):
    """Inventory local marker/base pairs in constructor and in-place update paths."""
    marker_targets = {row["marker"]: row["branch_target"] for row in classifier}
    events = []
    for idx, (pc, inst) in enumerate(listing):
        if not 0x40000 <= pc < 0x4CD50:
            continue
        call = re.fullmatch(r"(?:bsr[sw]|bra[sw]|jsr|jmp) 0x(45248|46790)", inst)
        store = re.fullmatch(r"movew #(-?\d+),%a4@\(30\)", inst)
        if not (call or store):
            continue
        operands = {"base": (int(store[1]) & 0xFFFF, pc)} if store else {}
        for earlier_pc, earlier in reversed(listing[max(0, idx - 10):idx]):
            if pc - earlier_pc > 34 or re.match(r"(?:rts|jmp|jsr|bsr[sw]|bra[sw])\b", earlier):
                break
            if call:
                register = re.fullmatch(r"move[qbw] #(-?\d+),%d([23])", earlier)
                if register:
                    kind = "marker" if register[2] == "2" else "base"
                    operands.setdefault(kind, (int(register[1]) & 0xFFFF, earlier_pc))
            else:
                marker = re.fullmatch(r"moveb #(-?\d+),%a4@\(13\)", earlier)
                if marker:
                    operands.setdefault("marker", (int(marker[1]) & 0xFF, earlier_pc))
        if store and "marker" not in operands:
            for later_pc, later in listing[idx + 1:idx + 5]:
                if re.match(r"(?:rts|j\w+|b\w+)\b", later):
                    break
                marker = re.fullmatch(r"moveb #(-?\d+),%a4@\(13\)", later)
                if marker:
                    operands["marker"] = (int(marker[1]) & 0xFF, later_pc)
                    break
        if "base" not in operands or "marker" not in operands:
            continue
        base, base_pc = operands["base"]
        marker, marker_pc = operands["marker"]
        target = marker_targets.get(marker)
        if target is None:
            continue
        events.append(dict(pc=pc, kind="constructor" if call else "in-place replacement",
                           constructor=int(call[1],16) if call else None,
                           base=base, base_operand=base_pc, marker=marker, marker_operand=marker_pc,
                           classifier_candidate=target,
                           status="local operands; prove control flow and live marker before joining"))
    return events
