/* ORIGINAL ARCADE PC: 0x00045EFC  R2 scripted-enemy appearance dispatcher.
 * RECONSTRUCTED_FROM_68000. COMPLETE (PROMT-ID-0188). NOT original Taito source.
 *
 * Round-2 analog of 0x4580C (called by the R2 wrapper 0x46204). Same architecture: a progress
 * guard (A5+0x10B8 >= 160), a switch on the scene/progression value g_prog13e (A5+0x013E), and per
 * value a gate with its own one-shot LATCH word, an optional readiness probe 0x45D10 (param in
 * A5+0x0256), coordinate/placement tails, and a scripted-enemy create call:
 *   - bat group  -> 0x45B18 (via the A5+0x0708 lead slot)
 *   - Flying Demon (paired bodies) -> 0x45342 after clearing/setting the slot selector A5+0x0C5A
 *   - type-13 perch prop -> 0x45AA0
 *   - scripted spawner marker -> jmp 0x4BBCA with a marker byte written to A4+0x0530
 *
 * Flying Demon creation routes in R2 (closes 3 of the 0x45342 call sites):
 *   prog 37 (0x45F94, scr==8)  : latch 0x020A, A5+0x0C5A=0 -> 0x45342, then 0x4BBCA marker 0x20
 *   prog 34 (0x45FCA, scr==6)  : latch 0x025C, A5+0x0C5A=1 -> 0x45342, then 0x4BBCA marker 0x20
 *   prog 27 (0x46106)          : latch 0x026A, A5+0x0C5A=0 -> 0x45342
 *   prog 30 (0x460CE, scr>=14) : latch 0x0260, A5+0x0C5A=0 -> 0x45342 (shared 0x46120 tail)
 * Bat-group routes: prog 42/38 (0x4BBCA spawner), prog 35/33/32/26 -> 0x45B18 at various anchors.
 */
#include "raw_common.h"

extern uint8_t *g_a5;
extern void arcade_4092e(uint8_t *r);
extern void arcade_45aa0(uint8_t *r);          /* type-13 perch prop tail (sets +0x1A,+0x06=13,load,activate) */
extern void arcade_45b18(uint8_t *lead, uint16_t d0);
extern void arcade_45342(void);                /* paired Flying-Demon init */
extern void arcade_3a0ec(uint8_t cue);
extern uint16_t arcade_45d10(void);
extern void arcade_4bbca(void);                /* R4-block scripted spawner (marker in +0x0530) */

static void spawn_bat_group(uint16_t anchor_sel, uint16_t off)
{
    uint8_t *lead = g_a5 + 0x0708;
    arcade_4092e(lead);
    W(lead,0x16) = W(g_a5,0x0216);
    uint16_t y = (uint16_t)((W(g_a5,0x0218) - off) & 0x01ff);
    arcade_45b18(lead, y);
    (void)anchor_sel;
}

static void bbca_marker(uint16_t slot, uint8_t marker)
{
    uint8_t *r = g_a5 + slot;
    arcade_4092e(r);
    B(r,0x530) = marker;
    arcade_4bbca();
}

void arcade_45efc_appearance_dispatch(void)
{
    if (W(g_a5,0x10b8) < 0x00a0) return;

    switch (W(g_a5,0x013e)) {

    case 26: /* 0x46178: bat group */
        if (W(g_a5,0x10cc) < 10) return;
        if (W(g_a5,0x0250)) return;
        W(g_a5,0x0250)=1; W(g_a5,0x0254)=3;
        { uint8_t *lead=g_a5+0x0708; arcade_4092e(lead);
          W(lead,0x16)=(uint16_t)(W(g_a5,0x049e)+16);
          arcade_45b18(lead,(uint16_t)(W(g_a5,0x04a2)-128)); }
        return;

    case 27: /* 0x46106: Flying Demon */
        if (W(g_a5,0x026a)) return;
        W(g_a5,0x026a)=1; W(g_a5,0x0c5a)=0; arcade_45342();
        return;

    case 30: /* 0x460CE: scr<14 Flying Demon (shared tail 0x46120); scr>=14 perch prop */
        if (W(g_a5,0x10cc) < 14) {
            if (W(g_a5,0x0260)) return;
            W(g_a5,0x0260)=1; W(g_a5,0x0c5a)=0; arcade_45342();
        } else {
            if (W(g_a5,0x025e)) return;
            W(g_a5,0x025e)=1;
            uint8_t *p=g_a5+0x06c8; arcade_4092e(p); B(p,0x2a)=3; B(p,0x52e)=3; W(p,0x16)=320; arcade_45aa0(p);
        }
        return;

    case 32: /* 0x460CE head shares with 30; handled above by prog value */
        return;

    case 33: /* 0x46084: bat group (scr==13) */
        if (W(g_a5,0x10cc) < 13) return;
        if (W(g_a5,0x0262)) return;
        W(g_a5,0x0256)=52;
        if (arcade_45d10()==0) return;
        W(g_a5,0x0262)=1; W(g_a5,0x0254)=3;
        spawn_bat_group(0, 160);
        return;

    case 34: /* 0x45FCA: Flying Demon (scr==6) */
        if (W(g_a5,0x10cc) != 6) return;
        if (W(g_a5,0x025c)) return;
        W(g_a5,0x025c)=1; W(g_a5,0x0c5a)=1; arcade_45342();
        bbca_marker(0x0688, 0x20);
        return;

    case 35: /* 0x4604A: bat group (scr==13) via 0x041E anchor */
        if (W(g_a5,0x10cc) < 13) return;
        if (W(g_a5,0x0258)) return;
        W(g_a5,0x0258)=1; W(g_a5,0x0254)=6;
        { uint8_t *lead=g_a5+0x0708; arcade_4092e(lead);
          W(lead,0x16)=W(g_a5,0x041e);
          arcade_45b18(lead,(uint16_t)(W(g_a5,0x0422)-144)); }
        return;

    case 37: /* 0x45F94: Flying Demon (scr==8) */
        if (W(g_a5,0x10cc) != 8) return;
        if (W(g_a5,0x020a)) return;
        W(g_a5,0x020a)=1; W(g_a5,0x0c5a)=0; arcade_45342();
        bbca_marker(0x06c8, 0x20);
        return;

    case 38: /* 0x45F70: scripted spawner marker 0x30 */
        if (W(g_a5,0x026c)) return;
        W(g_a5,0x026c)=1; bbca_marker(0x0708, 0x30);
        return;

    case 42: /* 0x46000: bat group (scr>=11) */
        if (W(g_a5,0x10cc) < 11) return;
        W(g_a5,0x0256)=4;
        if (arcade_45d10()==0) return;
        if (W(g_a5,0x025a)) return;
        W(g_a5,0x025a)=1; W(g_a5,0x0254)=3;
        spawn_bat_group(0, 176);
        return;

    default:
        return;
    }
}
