/* Original arcade $055650–$055694: movement request consumer.
 * Workers can update flags, so each bit test reads the live word. */
#include <stdint.h>

extern uint16_t g_surface_postprocess_1330, g_scroll_mode_13d0, g_scroll_flags_10d0;
extern uint16_t g_scroll_step_x_10d8, g_scroll_step_y_10da;
extern void arcade_55696(void);
extern void arcade_5572e(void);
extern void arcade_557ba(void);
extern void arcade_55854(void);

void arcade_55650(void)
{
    g_scroll_mode_13d0 = 0xff;
    g_surface_postprocess_1330 = 0xff;
    if (g_scroll_flags_10d0 & 1u) arcade_55696();
    if (g_scroll_flags_10d0 & 2u) arcade_5572e();
    if (g_scroll_flags_10d0 & 8u) arcade_557ba();
    if (g_scroll_flags_10d0 & 4u) arcade_55854();
}

/* $0539AE–$0539BE, including the field store at $0539BA. */
void arcade_539ae(uint16_t step)
{
    g_scroll_flags_10d0 |= 8;
    g_scroll_step_x_10d8 = step;
}

/* $053A1A–$053A2A. */
void arcade_53a1a(uint16_t step)
{
    g_scroll_flags_10d0 |= 4;
    g_scroll_step_x_10d8 = step;
}

/* $0538D6–$0538E6 and $053942–$053952. */
void arcade_538d6(uint16_t step)
{
    g_scroll_flags_10d0 |= 1;
    g_scroll_step_y_10da = step;
}

void arcade_53942(uint16_t step)
{
    g_scroll_flags_10d0 |= 2;
    g_scroll_step_y_10da = step;
}
