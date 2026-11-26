/* ORIGINAL ARCADE $0558A2–$0558C4. Bounded strip/group advance. */
#include <stdint.h>

extern uint16_t g_strip_subcolumn_10ca, g_strip_group_10cc;
extern void arcade_558c6(void);
extern void arcade_55904(void);
extern void arcade_558e0(void);

void arcade_558a2(void)
{
    if (g_strip_subcolumn_10ca != 4) return;
    arcade_558c6(); /* Advance all sixteen source pointers and clear subcolumn. */
    arcade_55904(); /* Refresh the sixteen attribute/source pairs. */
    if (++g_strip_group_10cc == 16)
        arcade_558e0(); /* Clear group and advance selector/record. */
}
