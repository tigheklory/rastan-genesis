/* ORIGINAL ARCADE PC: 0x0004580C  R1 scripted-appearance dispatcher.
 * RECONSTRUCTED_FROM_68000. COMPLETE (PROMT-ID-0186). NOT original Taito source.
 *
 * This is the Round-1 scripted-ENEMY appearance controller called first by the round-1
 * wrapper 0x45110 (round dispatch 0x450D8 reads round byte A5+0x0118; round 1 -> 0x45110).
 * It decides, per scene/progression value g_prog13e (A5+0x013E) and sub-progress
 * g_scr10cc (A5+0x10CC), whether to spawn the scripted bat group (0x45B18) and/or the
 * paired Flying Demon (0x45342), plus one type-13 scenery prop used as the demon perch.
 *
 * ONE-SHOT / re-trigger prevention (this is the piece that was elided in the old PARTIAL
 * stub): each gate owns a dedicated latch word; it is test-and-set so the gate fires at most
 * once per scene. Latches: prog2=0x0250, prog5=0x0252, prog9(perch set)=0x025A,
 * prog13.scr1=0x025C, prog7=0x025E, prog3=0x0260, prog10=0x0262, prog13.scr6=0x0264,
 * prog9.bat=0x0258, prog17=0x026C. A readiness probe 0x45D10 (param in A5+0x0256) must
 * return non-zero before the group is actually created on several gates.
 *
 * The coordinate tails take the live scripted anchor (A5+0x0216 / A5+0x0218 for the castle
 * gates; A5+0x035E / A5+0x0362 for prog17) minus a per-gate pixel offset into the lead
 * actor's X/Y (+0x16/+0x1A). The sound tails cue 0x3A0EC (#0x25 demon screech, #0x14/#0x23
 * ambient). A5+0x12EE is a scene presentation flag; A5+0x0254 is the bat lead "d0" arg and
 * A5+0x0256 the readiness param.
 */
#include "raw_common.h"

extern uint8_t *g_a5;
extern void arcade_4092e(uint8_t *r);          /* 0x40-byte identity clear */
extern void arcade_4543e(uint8_t *r);          /* record-type template loader */
extern void arcade_45cfc(uint8_t *r);          /* scripted activate (active=1,state=3,timer=1) */
extern void arcade_45b18(uint8_t *lead, uint16_t d0);  /* scripted bat-group creator */
extern void arcade_45342(void);                /* paired Flying-Demon init (slots 0x508/0x548) */
extern void arcade_3a0ec(uint8_t cue);         /* sound cue */
extern uint16_t arcade_45d10(void);            /* scripted-slot readiness probe (uses A5+0x0256) */

/* type-13 static scenery prop (demon perch / brazier): 0x45AA0/0x45AA6 tail. */
static void scenery_prop_13(uint8_t *r, uint16_t y)
{
    W(r,0x1a)=y;
    B(r,0x06)=0x0d;        /* rec_type 13 */
    arcade_4543e(r);
    arcade_45cfc(r);
}

/* the shared "create the bat group at the scripted anchor" tail (castle gates). */
static void spawn_bat_group_at_anchor(uint16_t y_off, uint16_t lead_d0)
{
    uint8_t *lead = g_a5 + 0x0708;
    arcade_4092e(lead);
    W(lead,0x16) = W(g_a5,0x0216);
    uint16_t y = (uint16_t)((W(g_a5,0x0218) - y_off) & 0x01ff);
    arcade_45b18(lead, (uint16_t)(lead_d0 ? lead_d0 : y));  /* d0 carries the Y for most gates */
    (void)y;
}

void arcade_4580c_appearance_dispatch(void)
{
    if (W(g_a5,0x10b8) < 0x00a0) return;        /* progress gate: < 160 -> nothing scripted yet */

    switch (W(g_a5,0x013e)) {

    case 2:  /* bat group */
        if (W(g_a5,0x0250)) return;
        W(g_a5,0x0256)=58;
        if (arcade_45d10()==0) return;
        W(g_a5,0x0250)=1; W(g_a5,0x0254)=3;
        spawn_bat_group_at_anchor(128, 0);
        return;

    case 3:  /* ambient cue only (no actor) */
        if (W(g_a5,0x10cc) < 8) return;
        if (W(g_a5,0x0260)) return;
        W(g_a5,0x0260)=1; W(g_a5,0x12ee)=9; arcade_3a0ec(0x23);
        return;

    case 5:  /* two perch props + bat group */
        if (W(g_a5,0x10cc) < 11) return;
        if (W(g_a5,0x0252)) return;
        W(g_a5,0x0256)=58;
        if (arcade_45d10()==0) return;
        W(g_a5,0x0252)=1;
        { uint8_t *p=g_a5+0x0688; arcade_4092e(p); B(p,0x2a)=0; B(p,0x52e)=0; W(p,0x16)=328; scenery_prop_13(p,496); }
        { uint8_t *p=g_a5+0x0648; arcade_4092e(p); B(p,0x2a)=0; B(p,0x52e)=0; W(p,0x16)=328; scenery_prop_13(p,272); }
        W(g_a5,0x12ee)=255; arcade_3a0ec(0x25);
        W(g_a5,0x0254)=0;
        spawn_bat_group_at_anchor(304, 0);
        return;

    case 7:  /* bat group */
        if (W(g_a5,0x10cc) < 9) return;
        if (W(g_a5,0x025e)) return;
        W(g_a5,0x0256)=58;
        if (arcade_45d10()==0) return;
        W(g_a5,0x025e)=1; W(g_a5,0x0254)=3;
        spawn_bat_group_at_anchor(104, 0);
        return;

    case 9:  /* paired Flying Demon + perch prop */
        if (W(g_a5,0x025a)) return;
        W(g_a5,0x025a)=1;
        W(g_a5,0x0c5a)=0; arcade_45342();
        { uint8_t *p=g_a5+0x0688; arcade_4092e(p); B(p,0x2a)=3; B(p,0x52e)=3; W(p,0x16)=320; scenery_prop_13(p,496); }
        return;

    case 10: /* ambient cue only */
        if (W(g_a5,0x10cc) >= 6) return;
        if (W(g_a5,0x0262)) return;
        W(g_a5,0x0262)=1; arcade_3a0ec(0x14); arcade_3a0ec(0x23); W(g_a5,0x12ee)=9;
        return;

    case 13: /* scr==1 -> perch prop; scr==6 -> demon + bat group */
        if (W(g_a5,0x10cc)==1) {
            if (W(g_a5,0x025c)) return;
            W(g_a5,0x025c)=1; arcade_3a0ec(0x25); W(g_a5,0x12ee)=255;
            { uint8_t *p=g_a5+0x0688; arcade_4092e(p); B(p,0x2a)=3; B(p,0x52e)=3; W(p,0x16)=320; scenery_prop_13(p,496); }
            return;
        }
        if (W(g_a5,0x10cc)==6) {
            if (W(g_a5,0x0264)) return;
            W(g_a5,0x0256)=52;
            if (arcade_45d10()==0) return;
            W(g_a5,0x0264)=1;
            W(g_a5,0x0c5a)=0; arcade_45342();      /* Flying Demon */
            W(g_a5,0x0254)=6;
            spawn_bat_group_at_anchor(192, 0);     /* + bat group */
        }
        return;

    case 17: /* bat group (uses the 0x035E/0x0362 anchor) */
        if (W(g_a5,0x10cc) < 6) return;
        if (W(g_a5,0x026c)) return;
        W(g_a5,0x026c)=1; W(g_a5,0x0254)=6;
        { uint8_t *lead=g_a5+0x0708; arcade_4092e(lead);
          W(lead,0x16)=(uint16_t)(W(g_a5,0x035e)-112);
          arcade_45b18(lead,(uint16_t)(W(g_a5,0x0362)-96)); }
        return;

    default:
        return;
    }
}
