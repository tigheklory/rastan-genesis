/* ORIGINAL ARCADE PC $0599B2–$059A96. Exact 68000 reconstruction.
 * Mode 9 uses four synchronized banks and staggered source rows. */
#include <stdint.h>

extern uint8_t g_round;
extern uint16_t g_palette_mode_12ee, g_palette_mode9_tick_12ea;
extern uint16_t rom_word(uint32_t address);
extern const uint16_t *rom_palette_words(uint32_t address);
extern void arcade_59ad4(const uint16_t *table, uint16_t source_row, uint16_t dest_line);

void arcade_599b2(void)
{
    if (g_palette_mode_12ee != 9) return;
    uint16_t tick = g_palette_mode9_tick_12ea;
    if ((tick & 7) == 0) {
        uint32_t banks = 0x59aa4u + 8u * (g_round - 1u);
        uint16_t phase = tick >> 3;
        const uint16_t *table = rom_palette_words(0x59b7a);
        arcade_59ad4(table, phase, rom_word(banks));
        arcade_59ad4(table, (phase + 3) & 3, rom_word(banks + 2));
        arcade_59ad4(table, (phase + 2) & 3, rom_word(banks + 4));
        arcade_59ad4(table, (phase + 1) & 3, rom_word(banks + 6));
    }
    g_palette_mode9_tick_12ea = tick == 31 ? 0 : (uint16_t)(tick + 1);
}
