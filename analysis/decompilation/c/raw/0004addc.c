/* Original arcade R3 bat group creation gates. PROMT-ID-0199.
 * $04ADDC, $04AD7C, and $04AD2E, with common tail $04AE06.
 * The caller $04AB54 has already selected the live cursor and X gate.
 */
#include "raw_common.h"

extern void arcade_4092e(uint8_t *actor);
extern void arcade_45b18(uint8_t *lead, uint16_t y);
extern uint16_t arcade_45d10(void);

void arcade_4ae06(uint8_t *a5)
{
    uint8_t *lead = a5 + 0x0708;
    arcade_4092e(lead);
    W(lead, 0x16) = W(a5, 0x0216);
    arcade_45b18(lead, (W(a5, 0x0218) - 112) & 511);
}

static void bat_gate(uint8_t *a5, uint16_t group, unsigned latch,
                     uint16_t readiness, uint16_t pose)
{
    if (W(a5, 0x10cc) < group || W(a5, latch))
        return;
    W(a5, 0x0256) = readiness;
    if (!arcade_45d10())
        return;
    W(a5, latch) = 1;
    W(a5, 0x0254) = pose;
    arcade_4ae06(a5);
}

void arcade_4addc(uint8_t *a5)
{
    bat_gate(a5, 2, 0x0252, 52, 3);
}

void arcade_4ad7c(uint8_t *a5)
{
    bat_gate(a5, 5, 0x025e, 49, 6);
}

void arcade_4ad2e(uint8_t *a5)
{
    bat_gate(a5, 13, 0x0262, 112, 0);
}
