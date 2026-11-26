/* ORIGINAL ARCADE PC $059962–$0599B0. Exact 68000 reconstruction.
 * Mode 8 sparse palette cycle. $059AD4 retains entries whose source is $FFFF.
 * Linear disassembly crosses data at $59960. Decode this entry at $59962. */
#include <stdint.h>

extern uint8_t g_round;
extern uint16_t g_palette_mode_12ee, g_palette_mode8_tick_12e8;
extern uint16_t rom_word(uint32_t address);
extern const uint16_t *rom_palette_words(uint32_t address);
extern void arcade_59ad4(const uint16_t *table, uint16_t source_row, uint16_t dest_line);

void arcade_59962(void)
{
    if (g_palette_mode_12ee != 8) return;
    uint16_t tick = g_palette_mode8_tick_12e8;
    if ((tick & 7) == 0)
        arcade_59ad4(rom_palette_words(0x59b1a), tick >> 3,
                     rom_word(0x59a98u + 2u * (g_round - 1u)));
    g_palette_mode8_tick_12e8 = tick == 23 ? 0 : (uint16_t)(tick + 1);
}
