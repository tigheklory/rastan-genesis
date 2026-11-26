/* R3 encounter phase dispatcher $04AFAE–$04B116, PROMT-ID-0200.
 * State 6 delegates to the existing $04B118 registration tail.
 */
#include "raw_common.h"

extern void arcade_46790(uint8_t *actor, uint8_t marker, uint16_t base);
extern void arcade_4092e(uint8_t *actor);
extern void arcade_43f52(uint8_t *actor);
extern void arcade_461b4(uint8_t *actor, uint8_t state, uint16_t x, uint16_t y,
                         uint8_t animation, uint32_t pointer);
extern void arcade_4b118(uint8_t *a5);
extern void arcade_write8(uint32_t address, uint8_t value);

static unsigned count_empty(uint8_t *a5, unsigned offset, unsigned count)
{
    W(a5, 0x0214) = 0;
    W(a5, 0x0230) = 0;
    while (W(a5, 0x0214) < count) {
        if (!B(a5, offset + 64 * W(a5, 0x0214)))
            ++W(a5, 0x0230);
        ++W(a5, 0x0214);
    }
    return W(a5, 0x0230);
}

void arcade_4afae(uint8_t *a5)
{
    uint16_t x;
    uint8_t *slot;
    switch (W(a5, 0x021c)) {
    case 0:
        return;
    case 1:
        if (count_empty(a5, 0x03c8, 2) == 2)
            ++W(a5, 0x021c);
        return;
    case 2:
        x = W(a5, 0x045e) & 511;
        if (x < 112 || x >= 120)
            return;
        arcade_46790(a5 + 0x03c8, 0x68, 0x0224);
        B(a5, 0x0400) = 2;
        arcade_46790(a5 + 0x0408, 0x67, 0x0224);
        B(a5, 0x0440) = 2;
        W(a5, 0x02a4) = 0;
        ++W(a5, 0x021c);
        return;
    case 3:
        if (!B(a5, 0x03cd))
            return;
        W(a5, 0x0286) = 3;
        arcade_43f52(a5 + 0x0308);
        W(a5, 0x02a4) = 1;
        ++W(a5, 0x021c);
        return;
    case 4:
        if (count_empty(a5, 0x0308, 3) == 3)
            ++W(a5, 0x021c);
        return;
    case 5:
        arcade_46790(a5 + 0x0388, 0x4c, 0x0224);
        arcade_46790(a5 + 0x0308, 0x52, 0x0224);
        slot = a5 + 0x0448;
        arcade_4092e(slot);
        arcade_46790(slot, 0x46, 0x0266);
        W(a5, 0x02a8) = W(a5, 0x03de);
        W(a5, 0x02aa) = W(a5, 0x03e2);
        arcade_461b4(slot, 29, 200, 16, 0x75, 0x10fb70);
        arcade_write8(0x10fb70, 0x46);
        ++W(a5, 0x021c);
        return;
    case 6:
        arcade_4b118(a5);
        return;
    default:
        W(a5, 0x021c) = 0;
    }
}
