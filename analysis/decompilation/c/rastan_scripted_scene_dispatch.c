/* PROMT-ID-0154 semantic index for Ghidra-derived scripted scene dispatchers.
 * Exact 68000 remains authority. PARTIAL functions preserve unresolved membership.
 */
#include <stdint.h>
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
