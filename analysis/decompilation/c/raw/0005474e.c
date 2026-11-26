/* Original arcade $05474E–$0547BE, fire projectile SAT staging.
 * Reconstructed from the 68000 listing for PROMT-ID-0199.
 * All three active slots consume one phase before advancing the counter.
 */
#include <stdint.h>

void arcade_5474e(const uint16_t shots[3][4], uint16_t sprites[3][4],
                  uint16_t *phase)
{
    for (unsigned i = 0; i < 3; ++i) {
        sprites[i][0] = 0x0010;
        if (shots[i][0] == 0x00ff) {
            sprites[i][1] = 0;
            sprites[i][2] = 0;
            sprites[i][3] = 0;
        } else {
            sprites[i][1] = shots[i][2];
            sprites[i][2] = (uint16_t)(0x09d9 + *phase);
            sprites[i][3] = shots[i][1];
        }
    }

    ++*phase;
    if (*phase == 3)
        *phase = 0;
}
