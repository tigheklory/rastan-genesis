/* ORIGINAL ARCADE PC: 0x00045CE0. RECONSTRUCTED_FROM_68000.
 * Type-12 weapon pickup installed at A5+$0708 by the R3 bat encounter.
 */
#include "raw_common.h"

extern void arcade_4543e(uint8_t *actor);
extern void arcade_45cfc(uint8_t *actor);
extern uint8_t *g_a5;

void arcade_45ce0(uint8_t *actor)
{
    B(actor, 0x06) = 12;
    arcade_4543e(actor);
    B(actor, 0x25) = (uint8_t)W(g_a5, 0x0254);
    B(actor, 0x01) += B(actor, 0x25);
    B(actor, 0x26) = 1;
    arcade_45cfc(actor);
}
