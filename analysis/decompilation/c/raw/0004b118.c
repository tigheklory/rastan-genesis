/* Original arcade $04B118-$04B16E, phase-6 registered light setup. */
#include "raw_common.h"

extern void arcade_46790(uint8_t *actor, uint8_t marker, uint16_t base);
extern void arcade_461b4(uint8_t *actor, uint8_t state, uint16_t x, uint16_t y,
                        uint8_t animation, uint32_t pointer);
extern void arcade_41bee(uint8_t *actor);
extern void arcade_write8(uint32_t address, uint8_t value);

void arcade_4b118(uint8_t *a5)
{
    if (!B(a5, 0x038d))
        return;
    uint8_t *actor = a5 + 0x0348;
    arcade_46790(actor, 0x4f, 0x00f4);
    W(a5, 0x02a8) = W(a5, 0x045e);
    W(a5, 0x02aa) = W(a5, 0x0462);
    arcade_461b4(actor, 0x20, 80, (uint16_t)-176, 0, 0x10f302);
    arcade_write8(0x10f302, 0x4f);
    W(a5, 0x0214) = 2;
    arcade_41bee(actor);
    W(a5, 0x02a4) = 0;
    ++W(a5, 0x021c);
}
