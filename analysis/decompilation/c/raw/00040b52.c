/* ORIGINAL ARCADE PC: 0x00040B52. RECONSTRUCTED_FROM_68000.
 * Hit/contact cooldown. The field renderer does not consult +0x3D. */
#include "raw_common.h"

void arcade_40b52(uint8_t *r)
{
    if (B(r, 0x3a) >= 2 && B(r, 0x3d) != 0)
        --B(r, 0x3d);
}
