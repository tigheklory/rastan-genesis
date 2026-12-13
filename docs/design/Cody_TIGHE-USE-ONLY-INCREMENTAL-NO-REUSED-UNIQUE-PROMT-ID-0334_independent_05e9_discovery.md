# Independent arcade $05E9 discovery

## Phase 0

EXTENDING the 0332 source-only census at eae76815 on rastan-direct-proposal, build counter 0607. Read the project rules, architecture, native replacement policy, KNOWN_FINDINGS including its deferred appendix, both issue ledgers and the recent agent log. Confirmed KF-108 applies to distinguishing reused slots and template bytes. Confirmed HIGH-hazard KF-109 applies to the original caller, live marker, actor lifetime and publication requirements. Confirmed KF-105–107 provide context for distinguishing retained sprites and rope handoffs. No applicable deferred finding or contradiction of a CONFIRMED or STRONG finding. OPEN-006 and OPEN-024 remain open and no closed issues are affected. Native implementation review is N/A.

## Source summary

State $16 uses marker class $5E–$60. Round 2 derives these markers through the state-$17 handoff, while Round 5 creates them through three dedicated constructor calls. The original contact table selects rectangle class $82 for all three markers. The verified publication and collision paths follow.

## Identity and player interaction

Base $05E9 is a stationary, animated PC090OJ column that changes player movement on contact. The four decoded poses show a bubbling surface. “Pulsing contact column” is a descriptive census label. The recovered code establishes the movement effect. A published object name or material name remains unestablished.

1. The player–actor collision scan at $0449B4 classifies markers $5E–$60 through $044548 and the three $82 bytes at $04459D–$04459F. $04467C selects rectangle class $82. The signed bounds at $044EE8 are X −16 to +16 and Y −32 to 0 relative to the actor anchor. All four poses share this rectangle.
2. Materialization calls $045418, which sets actor +$29 to $1E from the state-$16 entry at $045431. On overlap, $044A26 emits that value as a generic contact event into the list at arcade $10D2A8. The sword scan uses a different path from $044ACE for marker hunters and admits marker $48.
3. $054A40 reads the contact. $054B04 uses event $1E to select long-pointer index 59 at $055194, reaching $0553EE. That sets A5+$1370 to 1 and refreshes A5+$13B6 to 16. $054DD2 counts down the timer. The handler itself writes those two words.
4. $051444 and $0520AC test the movement flag. $052304 selects the alternate player motion data at $05B62E, whose entries are eight pairs of $02/$01 followed by $FF/$FF. $052466 adds those values to A5+$1268 and A5+$1262. This identifies the column as a movement-affecting obstacle. The original input and player-state branches still control which motion route runs.

## Activation and retirement

| Subround | Backing record | Original producer and eligibility |
| --- | --- | --- |
| R2-S1 | 28 | $043F88 rechecks the state-$17 predecessor's marker. On loss before cursor $23, $043FA8 resets the slot and adds four to the old marker. $5A becomes $5E and $5B becomes $5F. $5D becomes $60 after the $61 correction. $59 first becomes $5D with base $0546 retained, and $5C clears early. $043FC4 installs $05E9 for $5E–$60. The earlier source constructors at $04644A/$0464C0/$0464EC install the predecessor records. |
| R5-S1 | 105 | $04BEE8 arms A5+$02C6 at cursor $68 if A5+$048D is nonzero. After the first phase clears three slots, $04BF58 installs marker $5E in slot $03C8. Phase three waits for that actor's state byte, then $04BF74/$04BF88 install $5F in slot $0448 and $60 in slot $0408. All three use $046790/$045248. |

The constructor or reset leaves a marker hunter at Y=$0180. $041362 latches the original live marker pointer and dispatches $5E–$60 to $041792. A match sets state $16 and anchors the column at marker X+8 and Y+24. The Y offset is +32 at cursor $69. The $F1 initializer flows immediately through $041332 into $040BAA. The state-$16 update at $043AE6 rechecks the marker through $040E74. On a mismatch, $5E/$5F clear through $04092E. $60 resets through $04103A and installs base $00F4 with marker $4F. The rope remains a separate actor identity and must pass its own marker test.

The two stage associations are conditional source joins. Exact activation frames, camera positions and continuous occupancy depend on the live ring and predecessor lifetime. No further subround had both an installer route and a backing-marker match in the audited source corpus.

## Publication, graphics and palette

The live selector at $043B14 is $F1 plus the low two bits of the sum of actor slot index A5+$0214 and bits 2–3 of A5+$0200. $03A7B0 increments that gameplay update counter before the actor update call. The resulting four phases have four counter updates each and neighboring slots can differ in phase. The atlas uses the four live selectors and labels them by source. It preserves the $F1 initializer as provenance through the constructor rather than counting it as a separate pose.

The field publisher at $041E30 checks live/state bytes and routes state $16 through $03EFBE to $041E48. $03D054 uses mode 0. Its ordinary ten-entry budget applies to these slots. The eight components fill a 32×64 rectangle, use forward coordinates, and have clear flip bits. A terminator parks the two remaining slots. Each pose writes its own tile and attribute words.

| Selector | Mode-0 program | PC090OJ codes |
| --- | --- | --- |
| $F1 | $03EDF7 | $05E9–$05F0 |
| $F2 | $03EE18 | $05F1–$05F8 |
| $F3 | $03EE39 | $05F9–$0600 |
| $F4 | $03EE5A | $0601–$0608 |

All 32 physical tile codes use palette bank $3F. The round selectors at $03BAB7 and $03BB17 both point to the same ROM pool row at $04FD62. $03BA20/$03BA56 convert its words and $045DC4 publishes the sprite palette into arcade palette RAM. The bank starts at $2007E0. The column's phase path updates the selector only, and the compositor keeps bank nibble $F. All four use three opaque pens plus transparent pen 0. The full 16-word row is preserved in the census.

| Opaque pen | ROM word | Arcade palette RAM word | RGB |
| --- | --- | --- | --- |
| 1 | $0A90 | $0254 | 165, 148, 0 |
| 9 | $0A70 | $01D4 | 165, 115, 0 |
| 12 | $0850 | $0150 | 132, 82, 0 |

## Durable decompilation and verification

Reused the 0328 exports for $041792 and $043B14 and the existing marker-recheck reconstruction. Ghidra supplied selected views at $043FA8, $04467C, $044A26, $04BEE8, $04BF42, $04BF62, $043B02, $0553EE, $052304 and $054A40. The durable semantic C adds the $041792 materialization, $043FA8 slot handoff and $0553EE movement effect, with provenance in function_coverage.csv. These scoped helpers passed strict C syntax checking. Legacy metadata guards report the same pre-existing failures as 0332.

Run `python3 tools/graphics_optimizer/verify_cody_pc090oj_census.py` from the repository root. It regenerates the three census artifacts from the allowlisted ROM and Ghidra inputs, independently checks all four pose assemblies and their palette contents, and verifies the contact and movement-event table operands. The comparison against a saved 0332 snapshot preserved all previous graphics, palettes, variants and associations. The one related text change removes the old deferral from the $0546 entry. The index remains 692 programs, with 534 joined and 158 unresolved. The verifier checked 1,903 PNGs and 78 link destinations. The final JSON, HTML and contact sheet reproduced byte for byte. Inspected the four PNGs embedded in the gallery and the contact sheet. Chrome failed to launch under WSL, so browser interaction remains unverified.

## Handoff

**USER MUST VERIFY** the new “Pulsing contact column” gallery, including the four poses and its R2-S1 and R5-S1 appearance rows.

**Build produced: NO. ROM path: N/A. Root cause confirmed: YES (missing source association). Fix implemented: YES (offline census). No unrelated changes: YES.** Native implementation review is N/A. HEAD and build counter remain eae76815 and 0607. No commit or push.

OPEN-006 and OPEN-024 remain open. No new issue, closed issue impact or contradiction. **KNOWN_FINDINGS Option B**, proposed KF-111 for approval, reserving proposed KF-110 for the 0332 rock-block finding. Status ACTIVE. Confidence CONFIRMED by original ROM bytes and control flow. Applicability GLOBAL to the original arcade program. Rediscovery Hazard NORMAL. Addresses $041792, $043AE6/$043B14, $04467C/$044A26, $054A40/$055194/$0553EE and $052304. Source is this report. Related OPEN-006 and OPEN-024. Verified 2026-12-12 in the Build 0607 workspace. Finding. The $05E9 actor uses state $16 and selectors $F1–$F4. Marker class $82 selects a fixed rectangle and emits contact event $1E, which sets a 16-update player movement flag. Use the state and live marker together before associating this resource with the sliding actor's earlier slot owner.
