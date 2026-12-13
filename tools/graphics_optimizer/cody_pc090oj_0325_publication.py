"""Original arcade publication witnesses for the independent PC090OJ census."""
from struct import unpack_from

import compositor_vm as vm

BOSS_PALETTE_PATH = {
    "bank": 0x4F,
    "sprite_control": 0x45306,
    "initializer": [0x3BA20, 0x45DC4],
    "parked_constructor": [0x4449E, 0x453A8],
    "placement_arms_fade": 0x42332,
    "interrupt_service": [0x3A03A, 0x41F30, 0x41F46, 0x41F54],
    "publisher": 0x45DFA,
    "writer": 0x47004,
    "phase_update": 0x46ED2,
    "held_phase": 7,
}


def dragon_slots(facing):
    """A publication witness immediately after $04E37E starts R6 state 2."""
    phase = vm.be16(0x4EAB4)
    assert phase == 0
    index = (0, 3, 6, 9, 12).index(phase)
    table = 0x4EAC6 if facing else 0x4EADA
    tail_offset = unpack_from(">hh", vm.MAINCPU, table + index * 4)
    # At the first state-2 pass $04CC62's counter 1 expires and the type
    # $18 selector goes from its $75 bias to $76. The wing stays $7C.
    selectors = (0x66 + phase, 0x76, 0x7C, 0x30 + 9 * index)
    for index, selector in enumerate(selectors):
        yield (0x648 + index * 0x40, 0x4560A + index * 8, selector,
               tail_offset if index == 3 else (0, 0), 10 if index == 0 else 20, facing)


def floor_spear_sequence():
    """The segment-55 mode-0 route with its original relative anchor."""
    seed = vm.visible_pieces(vm.ActorRenderState(
        0x0266, 0x75, 0, facing_02=0, mirror_control_20=1, state_03=1, piece_budget=10))
    assert len(seed) == 10
    update_program = vm.program_address(0x76, 0)
    table = int.from_bytes(vm.MAINCPU[update_program + 2:update_program + 6], "big")
    assert table == 0x3CE30
    yield 0x75, None, "seed", seed
    for phase, rows in (("extend", range(32)), ("retract", range(31, -1, -1))):
        for row in rows:
            offsets = unpack_from(">bbbb", vm.MAINCPU, table + 4 * row)
            parts = []
            for column, (x, cap) in enumerate(((-8, 0xA0D), (-24, 0xA0E))):
                base = 5 * column
                initial = seed[base]
                parts.append(vm.SATPiece(initial.word0, 0, cap, x))
                for offset, resident in zip(offsets, seed[base + 1:base + 5]):
                    if offset:
                        parts.append(vm.SATPiece(resident.word0, offset, resident.tile, x))
            yield 0x76, row, phase, parts


def r5_projectile_retirement():
    """$042D02's high-bit expiry route initializes +8=$FF via $0448B2."""
    return tuple(0xC2 + offset for offset in vm.MAINCPU[0x42BB8:0x42BC8])
