# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0186

# Deep static decompilation of the scripted-enemy subsystem

Written for: Tighe and any agent continuing arcade decompilation / R1-S2 authority.

## 1. Starting state

HEAD `eba7ed09`, counter **582**. Arcade-understanding task only; no production/ROM/counter/Test-2.0
changes; unrelated Cody/build working-tree changes preserved; nothing reset/reverted/pushed.

## 2. Scripted dispatcher architecture (one coherent model)

The per-round dispatch `0x450D8` reads the **round byte `A5+0x0118`** (1-based) and routes to a
per-round wrapper:

| Round | Wrapper | Status |
|---|---|---|
| 1 | `0x45110` | wrapper; calls `0x4580C` (scripted enemies) then the progress-gated `$0224`/`$00F4` hazard spawner |
| 2 | `0x46204` | COMPLETE; calls `0x45EFC` (scripted enemies, PARTIAL) + `0x46216` hazard controller (PROMT-ID-0181) |
| 3 | `0x4AE62` | UNDECODED |
| 4 | `0x4B4B2` | UNDECODED |
| 5 | `0x4BD32` | UNDECODED |
| 6 | `0x4C6A4` | UNDECODED |

**Two distinct object classes share this dispatch and must not be conflated:**
- **Scripted ENEMIES** (bats, Flying Demon) — created by `0x45B18` (bat group) / `0x45342` (paired
  demon), gated by the appearance dispatchers `0x4580C` (R1) / `0x45EFC` (R2).
- **Scripted HAZARDS** (pit-flame / crusher markers `$0224`/`$00F4`/`$0235`/`$09F6`) — created by the
  progress/phase controllers (the `0x45110` tail and `0x46216`) via the parameterized creator
  `0x45248`. These are the PROMT-ID-0185 hazard bases, a different subsystem.

## 3. Round-specific wrapper inventory

R1 `0x45110` and R2 `0x46204` are decoded; the R1 enemy gate `0x4580C` is now **COMPLETE**
(PROMT-ID-0186). R3–R6 wrappers (`0x4AE62`/`0x4B4B2`/`0x4BD32`/`0x4C6A4`) remain **UNDECODED** — this
is the main remaining scripted-subsystem gap and bounds the completeness of every scripted actor's
cross-round invocation map.

## 4. Creator `0x45248` semantics (hazard/hunter creator; 18 callers)

Initializes an actor slot `A4`: `+0x00=1` (active), `+0x03=1`, `+0x04=1`, `+0x1C=1` (word), `+0x20=1`,
`+0x1A=0x180`; and from args: `D0→+0x2F` (variant), `D1→+0x21` (comp index), `D2→+0x0D` (marker/record),
**`D3→+0x1E` (graphics base)**. The `+0x1E` write is the authoritative base field (H14). This creator
serves the HAZARD markers, **not** the bats (bats use `0x45B18 → 0x4543E` template loader). The R1
hazard spawner in `0x45110` passes `D3=$0224`/`$00F4`; the R2 one passes `$0235`/`$09F6` (PROMT-ID-0181).

## 5–7. The three ENEMY_SCRIPTED entries — behavior status

Behavior chain functions already decompiled COMPLETE and reused (per CLAUDE.md, not redone):
state dispatcher `0x40BAA` (jump table `0x40BC2`); template loader `0x4543E`; scripted activate
`0x45CFC` (active=1,state=3,timer=1); airborne AI engine `0x473B8` (states 1/2 active pursuit, 0D/0E
passive) + motion core `0x3CEB0` + config `0x41CFA`; death/retire `0x42ABC`; damage `0x44804`.

### Small Bat `$0268` — **behavior-proven (NEW)**
Create `0x45B18` (rec_type `0x0B`, base `$0268`, comp 0, fixed slot `A5+0x09C8`; +1 at R4, +1 at R6).
R1 gating now closed by `0x4580C` one-shot latches (PROMT-ID-0186). AI `0x473B8`; death `0x42ABC`
selector `A8` → retire. Dedup: distinct from Large Bat (`0x0A`). Residual: R3–R6 appearance gates
undecoded.

### Large Bat `$03F6` — **behavior-proven (NEW)**
Create `0x45B18` (rec_type `0x0A`, base `$03F6`, comp 0, slot `A5+0x06C8`; R2 substitutes rec_type
`0x12`/comp 1). Same gating/AI/death chain as Small Bat. Residual: R3–R6 gates undecoded.

### Flying Demon `$0129` — **PARTIAL (not promoted)**
Behavior decoded: paired bodies (slots `A5+0x508/0x548`, rec_type 8/9 by `A5+0x0C5A`) via init
`0x45342`; AI `0x473B8`; death `0x42ABC` selectors `9D–A0`; paired-body damage link `0x44804`. **Not
promoted** because `0x45342` has **17 call sites, only 5 decoded; 12 sites in `0x4A000–0x4C700`
(R3–R6 wrappers) UNDECODED** — its full scripted creation-route enumeration is not closed. Honest
result: **1 short of 3/3.**

## 8. ENEMY_SCRIPTED count: **0/3 → 2/3 behavior-proven**

Set from durable decompilation in `analysis/actor_decompilation/h21_gameplay_object_census.tsv`
(`behavior_status`): Small Bat + Large Bat → `PROVEN`; Flying Demon → `PARTIAL`. Not forced to 3/3.

## 9. Newly durable-C functions

- `raw/0004580c.c` — R1 scripted-enemy appearance dispatcher **promoted PARTIAL → COMPLETE**: all gates,
  per-gate one-shot latch words, readiness probe `0x45D10`, coordinate/sound tails, type-13 perch props.

## 10–13. Coverage (precise, honest)

- Overall H24: the committed summary was **stale** (19.7% / 74 complete); regenerating from the current
  tracker gives **20.1% span-sum / 24.2% union, 77 complete** — but that refresh reflects **pre-existing
  tracked work, not PROMT-ID-0186**.
- `0x4580C` is **not a distinct Ghidra function-inventory entry**, so promoting it adds a durable
  COMPLETE tracker row (150→151) but does **not** move the 334-function subsystem/overall percentages
  (the documented entry-PC under-credit quirk). I did not game the denominator.
- **Actor core/lifecycle 25/53 (23.5%), Enemy AI 1/9 (14.4%), PC090OJ 10/87 (10.4%) — UNCHANGED by this
  work.** The genuine 0186 gains are the closed one-shot latch semantics (durable C) and the honest
  behavior-proven 0/3 → 2/3.

## 14. R1-S2 authority questions (secondary goal)

This work **confirms and sharpens** the PROMT-ID-0185 picture but does **not** resolve the three R1-S2
hazard identities, because they belong to the HAZARD subsystem, not the scripted-ENEMY subsystem:
- `$0224`/`$00F4` **do** have an R1 creation path (the `0x45110` progress-gated hazard spawner) —
  reconfirmed; their R1-S2 *reachability* (progress-window firing) still needs runtime capture.
- **Falling-water stream, floor spike, ceiling/suspended spike** are **not** created by the
  scripted-enemy path (`0x4580C`/`0x45B18`/`0x45342`) and remain **SOURCE_UNRESOLVED** — unchanged.

No authority file (v2 workload manifest, PALTOOL status, Test 2.0) was changed; R1-S2 stays
`NOT_READY_AUTHORITY_GAPS`.

## 15. Remaining scripted-subsystem unknowns

R3–R6 wrappers `0x4AE62`/`0x4B4B2`/`0x4BD32`/`0x4C6A4` UNDECODED; `0x45EFC` (R2 gates) PARTIAL;
`0x45342` 12/17 call sites UNDECODED; collision manager `0x449B4` PARTIAL; the R1-S2 hazard identities
(falling water / spikes) need an interactive arcade capture (PROMT-ID-0185).

## 16–19

Bestiary regenerated: **YES** (`consistency_check: PASS`, `html_contradiction_guard: PASS`; ENEMY_SCRIPTED
shows 2/3). Production changes: **NONE**. ROM/build changes: **NONE** (counter 582). Push status:
**not pushed.**

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0186
