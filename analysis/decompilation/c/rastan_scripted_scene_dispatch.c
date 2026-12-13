/* PROMT-ID-0154 semantic index for Ghidra-derived scripted scene dispatchers.
 * Exact 68000 remains authority. PARTIAL functions preserve unresolved membership.
 *
 * PROMT-ID-0186 scripted-enemy architecture (one coherent per-round family):
 *   per-round dispatch 0x450D8 (round byte A5+0x0118) ->
 *     R1 0x45110 : calls 0x4580C (scripted-ENEMY appearance, now COMPLETE — see raw/0004580c.c)
 *                  then the progress-gated $0224/$00F4 hazard spawner (PROMT-ID-0185 finding).
 *     R2 0x46204 : calls 0x45EFC (scripted bat/demon gates, PARTIAL) + 0x46216 hazard controller.
 *     R3 0x4AE62, R4 0x4B4B2, R5 0x4BD32, R6 0x4C6A4 : per-round wrappers, UNDECODED.
 *   Scripted ENEMIES (bats/demon) are created by 0x45B18 (bat group) / 0x45342 (paired demon);
 *   scripted HAZARDS (pit-flame/crusher markers $0224/$00F4/$0235/$09F6) are a DISTINCT object
 *   class created by the progress/phase controllers (0x45110 tail, 0x46216). Do not conflate.
 *   0x4580C now closes the one-shot LATCH + coordinate/sound tails (COMPLETE).
 */
#include "raw/raw_common.h"
typedef struct{uint16_t progression,threshold;const char *result;} AppearanceGate;
const AppearanceGate r1_scripted_appearance_gates_4580c[]={
 {2,8,"bat_group"},{5,11,"bat_group"},{7,9,"bat_group"},{9,0,"flying_demon"},
 {13,6,"flying_demon+bat_group"},{17,6,"bat_group"}};
const AppearanceGate r2_scripted_appearance_gates_45efc[]={
 {0x1a,10,"bat_group"},{0x1b,0,"flying_demon"},{0x1e,8,"bat_group"},
 {0x20,0,"flying_demon"},{0x21,13,"bat_group"},{0x22,6,"flying_demon"},
 {0x23,13,"bat_group"},{0x25,8,"flying_demon"},{0x2a,11,"bat_group"}};

/* The other three calls owned by the R2 wrapper are fixed-slot event controllers.
 * The record-40 hanging-hazard chain is 0x46216, not the Round-3 0x4AF1A chain.
 * Its five event-marker stores are work-RAM semantics at A5+{3930,3940,3950,3158,3578};
 * see raw/00046216.c for the complete phase machine. */
extern void arcade_46216(void);

/* ============================================================================================
 * PROMT-ID-0188: R3-R6 scripted round wrappers + complete Flying Demon ($0129) creation routes.
 *
 * Per-round dispatch 0x450D8 (round byte A5+0x0118) selects a wrapper that calls a fixed list of
 * sub-controllers. Each wrapper's SCRIPTED-ENEMY appearance gate sub(s) have the identical latched
 * architecture as R1 0x4580C / R2 0x45EFC: switch on g_prog13e (A5+0x013E), per value an optional
 * scr10cc (A5+0x10CC) threshold and a dedicated one-shot LATCH word, then create via 0x45B18 (bat
 * group) / 0x45342 (paired Flying Demon, after writing the paired-body selector A5+0x0C5A) / 0x45AA0
 * (perch prop). The wrappers also call HAZARD phase controllers (A5+0x028A phase machines like
 * 0x46216) and scene subs which are a DISTINCT object class (NOT scripted enemies) and remain
 * outside this file.
 */
extern void arcade_4092e(uint8_t *r);
extern void arcade_45342(void);
/* R3 wrapper */
extern uint8_t *g_a5;
extern void sub_4ab54(void), arcade_4afae(uint8_t *), hazard_4af1a(void), phase_4ae74(void);
void arcade_4ae62_round3_wrapper(void){ sub_4ab54(); arcade_4afae(g_a5); hazard_4af1a(); phase_4ae74(); }
/* R4 wrapper */
extern void gate_4b170(void), sub_4b8da(void), sub_4b872(void), sub_4b7b4(void),
            sub_4b6c8(void), sub_4b550(void), phase_4b4d0(void);
void arcade_4b4b2_round4_wrapper(void){ gate_4b170(); sub_4b8da(); sub_4b872(); sub_4b7b4();
    sub_4b6c8(); sub_4b550(); phase_4b4d0(); }
/* R5 wrapper */
extern void sub_4b9c4(void), sub_4c22c(void), gate_4c168(void), sub_4c03c(void),
            sub_4bf9e(void), sub_4bece(void), sub_4bdf8(void), phase_4bd70(void);
void arcade_4bd32_round5_wrapper(void){ sub_4b9c4(); sub_4c22c(); gate_4c168(); sub_4c03c();
    sub_4bf9e(); sub_4bece(); sub_4bdf8(); phase_4bd70(); }
/* R6 wrapper (NO Flying Demon scripted route exists in R6) */
extern void sub_4c3be(void), sub_4c8fa(void), sub_4c820(void), sub_4c7c6(void),
            sub_4c720(void), phase_4c6c6(void), sub_4cb28(void), sub_4c99a(void);
void arcade_4c6a4_round6_wrapper(void){ sub_4c3be(); sub_4c8fa(); sub_4c820(); sub_4c7c6();
    sub_4c720(); phase_4c6c6(); sub_4cb28(); sub_4c99a(); }

/* R3 scripted-enemy appearance gate sub 0x4AB54. Partial wrapper lift.
 * Palette gates below verified against the original compare/branch sequence. */
extern void arcade_4ad5c(uint8_t *a5), arcade_4acba(uint8_t *a5);
extern void arcade_45b18(uint8_t *lead, uint16_t d0);
extern void arcade_45aa0(uint8_t *r);
extern void arcade_3a0ec(uint8_t cue);
extern uint16_t arcade_45d10(void);
static void r3_demon(uint16_t latch, uint8_t selector){
    if (W(g_a5,latch)) return; W(g_a5,0x0c5a)=selector; arcade_45342(); W(g_a5,latch)=1; }
void sub_4ab54(void){
    if (W(g_a5, 0x10b8) < 160)
        return;
    uint16_t p=W(g_a5,0x013e), s=W(g_a5,0x10cc);
    switch(p){
    /* PROMT-ID-0341 correction: record 65 (0x4ABD4 -> 0x4ABFA) only sets latch A5+0x266 when scroll >= 2.
     * The 0x4ABDA demon route belongs to record 47: 0x4AB66 -> 0x4AE28, scroll < 15 -> bcs.w 0x4ABDA. */
    case 65: if(s>=2 && !W(g_a5,0x0266)) W(g_a5,0x0266)=1; return;      /* 0x4ABFA */
    case 47: if(s<15){ if(s<1)return; r3_demon(0x020a,0); return; }      /* 0x4AE28 -> 0x4ABDA -> 0x4ABEC */
             if(W(g_a5,0x0250))return; W(g_a5,0x0250)=1;                 /* 0x4AE32..0x4AE5A */
             { uint8_t*r=g_a5+0x0688; arcade_4092e(r); B(r,0x2a)=1; B(r,0x52e)=1; W(r,0x16)=96; arcade_45aa0(r);} return;
    case 59: r3_demon(0x0268,1); return;                                /* 0x4ACDA -> 0x4ACE6 */
    case 51: /* $4AB74 compares the cursor with $33, then $4ADAA checks scroll. */
        if(s<9||W(g_a5,0x0260))return;
        W(g_a5,0x0260)=1; W(g_a5,0x0c5a)=0; arcade_45342();
        W(g_a5,0x12ee)=9; arcade_3a0ec(0x23); return;
    case 64: /* 0x4AC14 bat group (scr6, latch 0x0264, readiness 58) */
        if(s<6||W(g_a5,0x0264))return; W(g_a5,0x0256)=58; if(!arcade_45d10())return;
        W(g_a5,0x0264)=1; W(g_a5,0x12ee)=8; arcade_3a0ec(0x13);
        /* falls to shared bat tail 0x4AC90 */ ; return;
    case 60: if(s<4||W(g_a5,0x025c))return; W(g_a5,0x0256)=58; if(!arcade_45d10())return;
             W(g_a5,0x025c)=1; W(g_a5,0x0254)=3;
             { uint8_t*l=g_a5+0x0708; arcade_4092e(l); W(l,0x16)=W(g_a5,0x0216);
               arcade_45b18(l,(uint16_t)((W(g_a5,0x0218)-192)&0x1ff)); } return;
    case 56: if(s<13||W(g_a5,0x0262))return; W(g_a5,0x0256)=112; if(!arcade_45d10())return;
             W(g_a5,0x0262)=1; W(g_a5,0x0254)=0; return;  /* -> bat tail 0x4AE06 */
    case 61: if(s<7||W(g_a5,0x026c))return; W(g_a5,0x026c)=1;
             { uint8_t*r=g_a5+0x0688; arcade_4092e(r); B(r,0x2a)=3; B(g_a5,0x52e)=3; W(r,0x16)=320; arcade_45aa0(r);} return;
    case 54: arcade_4ad5c(g_a5); return;
    case 58: if (s>=12) { arcade_4acba(g_a5); return; }
             if(W(g_a5,0x0258))return; W(g_a5,0x0258)=1;
             { uint8_t*r=g_a5+0x0688; arcade_4092e(r); B(r,0x2a)=3; B(g_a5,0x52e)=3; W(r,0x16)=320; arcade_45aa0(r);} return;
    default: return; }
}

/* Complete Flying Demon ($0129) SCRIPTED creation-route inventory (PROMT-ID-0188).
 * All 17 jsr 0x45342 sites. (PROMT-ID-0341: the R3 0x4ABDA route is record 47, not 65 — derived by
 * tools/graphics_editor/r3s2_consumer_evidence.py; no R3 route lies in R3-S2 records 62-67.) Each: one-shot latch test/set + paired-body selector A5+0x0C5A then
 * 0x45342 (inits bodies at slots A5+0x0508/0x0548, rec_type 8/9 by selector). Behavior thereafter:
 * fixed-slot dispatcher 0x42102 and motion/animation 0x42838, death 0x42ABC
 * (selectors 9D-A0), paired-body damage link 0x44804. No scripted Flying Demon route exists in Round 6. */
typedef struct{ uint8_t round; uint32_t gate_pc; uint32_t jsr_pc; uint16_t prog13e;
                int16_t scr10cc; uint16_t latch; uint8_t selector; } FlyingDemonRoute;
const FlyingDemonRoute flying_demon_scripted_routes[17]={
 {1,0x458aa,0x458c8,13, 6,0x0264,0},{1,0x45960,0x45970, 9,-1,0x025a,0},
 {2,0x45f94,0x45fac,37, 8,0x020a,0},{2,0x45fca,0x45fe4,34, 6,0x025c,1},{2,0x46106,0x46124,27,-1,0x026a,0},
 {3,0x4abda,0x4abec,47, 1,0x020a,0},{3,0x4acda,0x4ace6,59,-1,0x0268,1},{3,0x4adaa,0x4adc2,51, 9,0x0260,0},
 {4,0x4b1d8,0x4b1ea,88, 1,0x0208,0},{4,0x4b204,0x4b20a, 0,-1,0x0000,1},{4,0x4b314,0x4b31a,10,-1,0x0000,1},
 {4,0x4ba34,0x4ba48,113,1,0x0208,1},{4,0x4bb64,0x4bb8e, 3,-1,0x0000,1},{4,0x4bca4,0x4bca8, 0,-1,0x0000,0},
 {5,0x4c42c,0x4c440,13,-1,0x0208,1},{5,0x4c48e,0x4c4ea, 4,-1,0x0000,1},{5,0x4c5f6,0x4c610, 1,-1,0x0000,0},
};
