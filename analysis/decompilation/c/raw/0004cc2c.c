/* ORIGINAL ARCADE PC: 0x0004CC2C — per-round boss controller dispatcher.
 * RECONSTRUCTED_FROM_68000. COMPLETE.
 * The source reads round byte 0x10C118, equivalent to retained A5+0x0118. */
#include "raw_common.h"
extern void arcade_4d110(void), arcade_4d650(void), arcade_4db50(void), arcade_4e29c(void);
void arcade_4cc2c(void){
    switch (g_round){
    case 2: arcade_4d110(); return;
    case 3: arcade_4d650(); return;
    case 4: arcade_4db50(); return;
    case 6: arcade_4e29c(); return;
    default: return;
    }
}
