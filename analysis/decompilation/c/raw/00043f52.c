/* Original arcade $043F52-$043F86. Batch retirement of arena marker slots. */
#include "raw_common.h"

extern uint16_t g_iter232;
extern uint16_t g_a5_286;
extern void arcade_4092e(uint8_t *actor);
extern void arcade_447f0(uint8_t *actor);

void arcade_43f52(uint8_t *actor)
{
    g_iter232 = 0;
    do {
        if (B(actor, 0)) {
            if (!B(actor, 5)) {
                arcade_4092e(actor);
            } else {
                B(actor, 0x39) = 1;
                arcade_447f0(actor);
            }
        }
        actor += 0x40;
    } while (++g_iter232 != g_a5_286);
}
