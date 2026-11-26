/* ORIGINAL ARCADE PC $059D20–$059D66. Exact 68000 reconstruction.
 * Natural round entry: $03A890. Paid READY: $03A73C.
 * Stages full-bright words. $045D7C subsequently publishes the low banks. */
#include <stdint.h>

extern uint8_t g_round; /* A5+$0118, one-based */
extern uint32_t rom_long(uint32_t address);
extern uint16_t rom_word(uint32_t address);
extern uint16_t *g_working_palette_1600;

void arcade_59d20(void)
{
    uint32_t source = rom_long(0x59c9au + 4u * (g_round - 1u));
    uint16_t *dest = g_working_palette_1600;
    for (uint16_t w; (w = rom_word(source)) != 0xffff; source += 2) {
        uint16_t r = (w >> 7) & 0x001e;
        uint16_t g = (w << 2) & 0x03c0;
        uint16_t b = (w << 11) & 0x7800;
        *dest++ = (uint16_t)(r + g + b);
    }
}
