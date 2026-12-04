/* Original arcade $04AE62-$04AE72. Round-3 controllers in original order. */
#include "raw_common.h"

extern void arcade_4ab54(uint8_t *a5);
extern void arcade_4afae(uint8_t *a5);
extern void arcade_4af1a(uint8_t *a5);
extern void arcade_4ae74(uint8_t *a5);

void arcade_4ae62(uint8_t *a5)
{
    arcade_4ab54(a5);
    arcade_4afae(a5);
    arcade_4af1a(a5);
    arcade_4ae74(a5);
}
