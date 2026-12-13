"""Source-qualified actor selector domains recovered from the arcade ROM."""
from functools import cache
from struct import unpack_from

from compositor_vm import MAINCPU as ROM, be16


# The first address is the owning update branch. Table-derived selectors retain
# their physical rows below. These are subsets of the state graphs, not all
# selectors that happen to decode with the given graphics base.
def boss_sequences(rnd):
    if rnd == 1:
        return (
            ("position and movement", 0x46E56, tuple(range(9))),
            ("state 5 attack", 0x46CDC, tuple(ROM[0x46CFE:0x46D03])),
            ("state 6 attack", 0x46D1C, tuple(ROM[0x46D36:0x46D3F])),
            ("state 7 attack", 0x46D54, tuple(ROM[0x46D78:0x46D86])),
        )
    if rnd == 2:
        return (
            ("primary pose transitions", 0x4D226, (0xCE, 0xD6, 0xDA)),
            ("state 2/3 cycle", 0x4D37A, tuple(range(0xD7, 0xDB))),
            ("state 10 cycle", 0x4D3A0, tuple(range(0xCE, 0xD2))),
            ("state-2 attack cycle", 0x4D30C, (0xD6, *range(0xDC, 0xE0))),
        )
    if rnd == 3:
        return (("state-table 3-step cycle", 0x4DA1A, tuple(range(0x29, 0x2D))),)
    if rnd == 4:
        return (
            ("primary pose transitions", 0x4DF08, (0xEB, 0xEC)),
            ("state 2/3/5 cycle", 0x4DD36, tuple(range(0xE0, 0xE4))),
        )
    if rnd == 5:
        return (("body clock cycle", 0x46E80, tuple(0x82+v for v in ROM[0x46E9C:0x46EAC])),)
    return (
        ("primary phase word", 0x4E516, tuple(0x66+be16(a) for a in range(0x4EAB4, 0x4EAC4, 2))),
        ("alternate timed cycle", 0x4E526, (0x67, 0x6A, 0x6D, 0x70, 0x73)),
    )


def auxiliary_sequences(typ):
    if typ == 0x0F:
        return (("R1 attack component clock", 0x42A6E,
                 tuple(0x14+v for v in ROM[0x42A8E:0x42A96])),)
    if typ == 0x11:
        centers = tuple(0x82+v for v in ROM[0x4E0CC:0x4E0D4])
        return (
            ("R5 structural pose sweep", 0x4E0BA, centers),
            ("R5 conditional attack offsets from structural pose", 0x4E0F2,
             tuple(center+delta for center in centers for delta in (1, 2, 3, 4))),
        )
    if typ == 0x18:
        return (
            ("R6 state dispatch default", 0x4E5AE, (0x82,)),
            ("R6 timed head poses", 0x4E5EA, (0x75, 0x76, 0x77, 0x78)),
            ("R6 head height and timer branches", 0x4E610, (0x79, 0x7A, 0x7B)),
        )
    if typ == 0x19:
        return (("R6 clock cycle", 0x4E94E, tuple(range(0x7C, 0x82))),)
    if typ == 0x1A:
        return (("R6 relative tail program by shared phase", 0x4E69C, tuple(range(0x30,0x55,9))),)
    raise ValueError(typ)


@cache
def boss_fade_words(rnd, step):
    """$047004–$047088 writes only pens 1–15 of physical bank $4F."""
    inputs = unpack_from(">15H", ROM, 0x4708C + (rnd-1)*30)
    words = []
    for rgb in inputs:
        channels = [ROM[0x46F84 + 8*((rgb >> shift)&15) + step] for shift in (8,4,0)]
        red, green, blue = channels
        words.append((red << 1) | (green << 6) | (blue << 11))
    return tuple(words)


def r2_insect_selectors():
    """$045B3A installs type $12, then $042A96 replaces the parked seed."""
    assert ROM[0x455E5] == 0xB1
    return sorted({0xB1+delta for delta in ROM[0x42AAC:0x42ABC]})


def r5_entry_slots(facing):
    """$04236A → $0423B2/$042380. Slots $05C8–$06C8 precede BODY $0708."""
    for slot in range(5):
        address = 0x43484+2*(slot+13)
        dx, dy = unpack_from(">bb", ROM, address)
        yield (0x05C8+slot*0x40, 0x455DA, dx if facing else -dx, dy, 10 if slot<3 else 20)
    yield (0x0708, 0x455D2, 0, 0, 20)


def batch_attack_routes():
    """Position and velocity rows selected before the shared $04CD42 call."""
    return {
        2: dict(caller=0x4D410, guard=0x4D3E2, requested=3, timing_reload=300,
                position_rows=[0x4D47E], velocity_rows=[0x4D466, 0x4D472]),
        3: dict(caller=0x4DAD2, guard=0x4DA9C, requested=5,
                position_rows=[0x4DAD8, 0x4DAEC],
                velocity_rows=[0x4DB00, 0x4DB14, 0x4DB28, 0x4DB3C]),
        4: dict(caller=0x4DFB4, guard=0x4DF84, requested=5, timing_reload=90,
                position_rows=[0x4DFBA], velocity_rows=[0x4DFCE, 0x4DFE2]),
    }


def direct_presentation_rows():
    """Boot/presentation rows supplied to the direct publisher at $03B930."""
    updates = (
        (0x3B8BC, 0x3B950, 0xD00020, 24),
        (0x3B8D2, 0x3B9B0, 0xD000E0, 9),
        (0x3B8E2, 0x3B9D4, 0xD00128, 9),
        (0x3B912, 0x3B984, 0xD00088, 5),
    )
    output = []
    for caller, table, destination, count in updates:
        rows = []
        for index in range(count):
            address = table + 4 * index
            y, code, x = unpack_from(">BBH", ROM, address)
            rows.append(dict(table_row=address, sat=destination + 8 * index,
                             y=y, code=code, x_before_05b512=x, attribute=0))
        output.append(dict(authority="source-proven presentation resource",
                           caller=caller, writer=0x3B930, rows=rows,
                           qualification="effective palette and later visibility unresolved"))
    return output
