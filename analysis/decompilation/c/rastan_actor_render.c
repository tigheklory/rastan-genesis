/* rastan_actor_render.c — CHECKPOINT H10
 * Semantic reconstruction of the actor sprite render dispatch (0x3D054) and the shared compositor
 * selector thunks (0x3F0BC / 0x4770E / 0x3FFDC / 0x3FFF0). NOT original Taito source; byte-faithful
 * control flow in raw/0003d054.c and raw/0003f0bc.c. The 68000 binary is final authority.
 *
 * PROVEN RENDER CHAIN (H10):
 *   per-actor render loop (0x41DAE...) : d0 = +0x01 anim, d6 = +0x20 mirror, d7 = +0x02 facing
 *     -> 0x3D054 : selector = +0x38; program table = COMPOSITOR_TABLE[selector]
 *                  { sel0:0x3D09E  sel1:0x4771C  sel2:0x3F0CE  sel3:0x40004  sel4:0x4002C }
 *     -> program = table + be16(table + anim*2)
 *     -> 0x3C902 : the SINGLE general compositor interpreter for ALL selectors
 *     -> PC090OJ SAT pieces (control/y/tile-delta/x records; the offline compositor_vm.py executes
 *        this exactly for every selector).
 * Key result: the five compositor selectors only pick the PROGRAM TABLE; the interpreter is shared.
 * The materialized H5/H6 actors (mostly selector 2, +0x38=2) therefore render as ordinary general
 * programs — no special/unimplemented rendering mode is required to assemble their legal frames.
 */
#include "rastan_arcade_types.h"

extern void     run_compositor(ActorRecord *a, unsigned program_addr);   /* 0x3C902 */
extern unsigned rom_word(unsigned addr);                                  /* be16 from maincpu */

static const unsigned COMPOSITOR_TABLE[5] = {
    0x03D09Eu, 0x04771Cu, 0x03F0CEu, 0x040004u, 0x04002Cu
};

/* 0x3C9E8: select the final SAT word-0 low byte.
 * +0x27 is an optional override, not the unconditional palette source. When
 * bit 6 is clear, the compositor program control byte (including its low
 * palette nibble) survives unchanged. When bit 6 is set, +0x27 replaces it.
 * The caller preserves D0's high byte and writes the result to PC090OJ SAT.
 *
 * H15 DISPLAY-PALETTE consequence: marker-chain-transformed family-2 actors have +0x27 = 0
 * (0x4092E cleared it during 0x4103A re-arm; 0x45684 is creation-only and is NOT re-run). So their
 * DISPLAYED palette line is the compositor program's control-byte low nibble here, NOT the
 * creation-time 0x45684 line. Proven display values (7 H14 Phase-2 instances) are in
 * analysis/actor_decompilation/h15_materialized_render_palettes.tsv.
 */
uint16_t apply_actor_attribute_override(const ActorRecord *a, uint16_t program_control){
    if ((a->pal_attr & 0x40u) == 0u) return program_control;
    return (uint16_t)((program_control & 0xFF00u) | a->pal_attr);
}

/* 0x3D054: pick program table by +0x38, index by +0x01, run the shared interpreter. */
void render_actor_sprite(ActorRecord *a){
    unsigned sel = a->comp;                 /* +0x38 compositor selector (0..4) */
    if (sel > 4) sel = 0;
    unsigned table = COMPOSITOR_TABLE[sel];
    unsigned program = table + rom_word(table + (a->anim & 0xFF) * 2);
    run_compositor(a, program);             /* 0x3C902 general interpreter (all selectors) */
}

/* 0322. $04770E/$03FFDC/$03FFF0 keep the word-indexed pointer in A0.
 * $03FFDC and $03FFF0 use a signed ADDA.W both for the indexed word
 * address and the relative program pointer. $04770E's indexed LEA is
 * equivalent for the zero-extended selector shifted by $03D054. */
uint32_t arcade_0322_compositor_thunk(const uint8_t *rom, unsigned mode, uint16_t index)
{
    uint32_t table = mode == 1 ? 0x4771c : mode == 3 ? 0x40004 : 0x4002c;
    uint32_t address = table + (int16_t)index;
    int16_t displacement = (int16_t)((rom[address] << 8) | rom[address+1]);
    return table + displacement;
}

/* Mode 0 floor spear part of $03C830-$03C89C. The cap branch always
 * writes X/Y, changes the tile in Round 3, and leaves attributes resident.
 * A parked subordinate slot only receives Y=$0180 for that update. */
void arcade_floor_spear_positions_3c830(uint16_t sat[10][4],
                                        const int8_t offsets[4],
                                        uint16_t x, uint16_t y,
                                        uint8_t round, uint16_t cursor)
{
    for (unsigned column = 0; column < 2; ++column) {
        const unsigned first = column * 5;
        const uint16_t column_x = (uint16_t)((x - 8 - 16 * column) & 0x1ff);
        sat[first][1] = y;
        sat[first][3] = column_x;
        if (round == 3)
            sat[first][2] = (uint16_t)(0x0a0d + column + (cursor >= 63 ? 7 : 0));
        for (unsigned row = 0; row < 4; ++row) {
            uint16_t *piece = sat[first + row + 1];
            piece[1] = offsets[row] ? (uint16_t)(y + offsets[row]) : 0x180;
            if (offsets[row])
                piece[3] = column_x;
        }
    }
}

/* $03C550-$03C584. Only the four resident X/Y words change. The
 * compositing caller advances through the rest of the ten-entry span. */
void arcade_sliding_hazard_publish_3c550(uint16_t sat[10][4],
                                         const int8_t *offset_table,
                                         uint8_t row, uint16_t x, uint16_t y)
{
    uint16_t position = (uint16_t)(x + offset_table[row]);
    for (unsigned i = 0; i < 4; ++i) {
        sat[i][1] = y;
        sat[i][3] = position;
        position += 16;
    }
}

/* Shared $03C7D2-$03C802 per-piece position helper. X is written even
 * when -1 parks Y. The source keeps both tile and attribute resident. */
static void arcade_environment_position_slot(uint16_t entry[4], int8_t dy,
                                               int16_t dx, uint16_t x, uint16_t y)
{
    entry[1] = dy == -1 ? 0x180 : (uint16_t)(y + dy);
    entry[3] = (uint16_t)((x + dx) & 0x1ff);
}

/* $03C7A4-$03C7D0. Four stationary sleeve pieces followed by six
 * table-driven positions, all using the preceding selector's graphics. */
void arcade_ceiling_press_publish_3c7a4(uint16_t sat[10][4],
                                         const int8_t row[6], uint16_t x, uint16_t y)
{
    for (unsigned i = 0; i < 4; ++i)
        arcade_environment_position_slot(sat[i], (i & 1) ? -48 : -32,
                                          i < 2 ? 0 : -16, x, y);
    for (unsigned i = 0; i < 6; ++i)
        arcade_environment_position_slot(sat[i + 4], row[i], -8, x, y);
}

/* $03C75C-$03C7A2. Eight updated entries and a two-entry advance.
 * Slot zero uses $03C742 and masks its Y to nine bits. */
void arcade_spike_plate_publish_3c75c(uint16_t sat[10][4],
                                       const int8_t row[7], uint16_t x, uint16_t y)
{
    static const int8_t offsets[7] = {-8, 0, -16, -8, -8, -8, -8};
    sat[0][1] = (uint16_t)((y - 16) & 0x1ff);
    sat[0][3] = (uint16_t)((x - 8) & 0x1ff);
    for (unsigned i = 0; i < 7; ++i)
        arcade_environment_position_slot(sat[i + 1], row[i], offsets[i], x, y);
}
