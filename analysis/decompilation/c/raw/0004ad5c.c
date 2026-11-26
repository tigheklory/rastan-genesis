/* Original arcade R3-S1 palette disable paths in the $04AB54 dispatcher.
 * PROMT-ID-0200. These are the disable branches after the cursor checks.
 */
#include "raw_common.h"

extern void arcade_3a0ec(uint8_t command);
extern void arcade_4092e(uint8_t *actor);
extern void arcade_45aa0(uint8_t *actor);

void arcade_4ad5c(uint8_t *a5)
{
    if (W(a5, 0x026a))
        return;
    W(a5, 0x026a) = 1;
    W(a5, 0x12ee) = 0x00ff;
    arcade_3a0ec(0x25);
}

/* Cursor 58 and group >= 12. The below-group type-13 path uses a different latch. */
void arcade_4acba(uint8_t *a5)
{
    if (W(a5, 0x025a))
        return;
    W(a5, 0x025a) = 1;
    W(a5, 0x12ee) = 0x00ff;
    arcade_3a0ec(0x25);
    uint8_t *slot = a5 + 0x0688;
    arcade_4092e(slot);
    B(slot, 0x2a) = 1;
    B(a5, 0x052e) = 1;
    W(slot, 0x16) = 96;
    arcade_45aa0(slot);
}
