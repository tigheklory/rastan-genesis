# R1-S2 backing record 21 environmental installer

## Phase 0

EXTENDING the 0334 original-ROM census at eae76815, build counter 0607. Read the project rules, architecture, Claude and agent guidance, native replacement policy, KNOWN_FINDINGS including its deferred appendix, both issue ledgers and the recent agent log. CONFIRMED KF-108 and HIGH-hazard CONFIRMED KF-109 apply to the shared slot and live marker requirement. CONFIRMED KF-107 establishes the earlier R3-S1 falling-water route and explicitly leaves R1-S2 to independent proof. No applicable deferred finding or contradiction of a CONFIRMED or STRONG finding. OPEN-006 and OPEN-024 remain open. No closed issues affected. Native implementation review is N/A.

## Source summary

The missing base-$0235 installer is the Round 1 side of the falling-water retirement at $043984–$0439AC. The newly armed record hunts $45 after losing its $4B, $57 or $58 water marker. The following sections establish cold entry, carried slots, retained marker order and mode-0 publication.

## Installer and lifetime

**R1-S2 record 21 contains the suspended spike plates, PC090OJ base $0235.** The installer reuses three falling-water actor slots from record 20.

| Cold slot relative to A5 | Record-20 water marker and backing cells | Cold constructor operand | Carried flame marker and slot | Plate ordinal |
| --- | --- | --- | --- | --- |
| $02C8 | $4B at (17–18, 38) | $046820 | $53 in $03C8 | 0 |
| $0308 | $57 at (29–30, 38) | $046832 | $54 in $0408 | 1 |
| $0348 | $58 at (41–42, 38) | $046844 | $55 in $0448 | 2 |

- **Checkpoint route.** $050248 uses $05073A to select seed record 19 for late R1-S2. The 64-strip draw at $0503DC completes that backing record and $0558E0 increments the cursor to 20 before $04533C/$04650E dispatch Round 1. The $0467BC comparison then branches to $04681A, which installs the three parked water hunters through $045248. Seed record and live cursor are different at this boundary.
- **Carried route.** The earlier state-$1A pit-flame actors use $043B32/$043BAE below cursor $18. $043BE6 resets the slot and installs $01FC. It adds three to markers $53–$55 and substitutes $4B for the $56 result, yielding $53→$4B, $54→$57 and $55→$58. $0451B6/$04520E/$04523A install those flames in slots $03C8/$0408/$0448. The earlier slot and wave gates still apply. The separate floor-spear replacement selects $52 at $04419A, below the $043BD8 conversion guard. 
- **Water activation.** $041362 retains the matching collision word pointer. $0418A2 requires equality to the assigned $4B/$57/$58 and installs state $19. The object remains on that route while $040E74 continues to read the expected marker.
- **Plate rearm.** After loss of the water marker, $04396A saves it and calls $04103A. The Round 1 branch $043984 writes base $0235, target marker $45 and actor +$30=1 for the same-row scanner. Actor +$2F receives 0 for $4B or the old marker minus $56 for the other two. $041180 retries the search every two updates. $041834/$041854 materialize state $18, selector $91 and a marker-relative anchor of (+8,−80). $044082 retains the actor while the latched marker matches. $04409C clears the R1 actor on loss.

## What the live map actually publishes

The original indexed LEA at $0559CE and $055A44 encodes `4DF2 7020`. Its displacement is hexadecimal $20. The inherited census reader used decimal 20, so it sampled 12 bytes too early in nonuniform descriptors. I corrected the record-20 and record-21 marker arrays. The discrepancy is documented for a future audit of the other rows.

The ROM pass table reached through $0503BC/$055938 selects pass 0 at cursor 20 and vertical pass 1 at cursor 21. The record-20 water markers occupy collision ring row 38. In the up-scroll writer at $0556D8, publication 25 of record 21 overwrites that row, replacing all six water marker cells. $055A14/$055A62 place the twelve $45 cells four strips later, at publication 29. They land at ring row 34 in three runs of four columns, 24–27, 32–35 and 40–43. The three source descriptors are $023EF8, $028478 and $02C9F8.

The +$30=1 branch at $041064 scans screen Y=8, using $053A2E for the first pointer and advancing four collision cells per probe. With applicable scroll and the target row resident, ordinals 0–2 select the three runs. The subsequent $0410E2–$04110C loop advances to the rightmost matching tile within the run and saves that live pointer. For example, scroll X=0 and Y=248 yield probe hits at columns 26, 34 and 42, then latches at columns 27, 35 and 43. This is an offline address witness for the original scanner. The actual match still depends on the actor reaching the hunter state and the camera bringing that ring row to the scan line.

## Graphics and palette

- **Suspended spike plate.** $041E48 publishes mode 0 through $03D054. Selector $91 loads eight pieces from $023C–$023F. $044114 selects $92, and $03C75C uses 32 position rows in each direction while retaining the tile and attribute words. Round 1 uses bank $43 at $04FE82 for the cap and $4C at $050162 for the other pieces. The existing plate graphics are reused with their R1-S2 palette associations.
- **Falling water.** The predecessor's state $19 uses mode 0 selectors $87–$8F and R1-S2 bank $4F from $04FD42. The two position programs $8A/$8C use $03C4D2 and the table at $03CBF8, retaining the $89/$8B tile and attribute words. The gallery adds 23 source-qualified poses relative to the stream head. For the falling portion, actor +$18 translates the assembly in Y. The separate row-32 path parks the ten SAT entries at Y=$0180. It is a hidden state.

## Decompiled routines and verification

Selected canonical Ghidra exports cover $04681A, $043984, $043BE6, $041064, $055A14, $0439CC, $043A26 and $044082. Durable semantic C and coverage rows were added for $043984 and $043BE6. The installed routines' original addresses remain in the JSON route evidence. The production semantic-to-native boundary is unaffected.

The existing census verifier checks original ROM paths and backing placement, the publication overwrite order, the ordinal scan, the 23 water poses and the additional 64 plate position-state bindings. The census still has 534 linked compositor programs and 158 unjoined. Of the 1,908 embedded PNGs checked, the new R1-S2 variants are reused compositions with the original R1 castle palettes. The 0334 associations were compared before and after. Chrome failed under WSL, so browser interaction remains unverified.

To regenerate, run `python3 tools/graphics_optimizer/verify_cody_pc090oj_census.py` from the repository root. The HTML, JSON and contact sheet reproduced byte for byte. Candidate markers outside the two corrected records remain historical and were outside this assignment.

**USER MUST VERIFY** the R1-S2 entries for Falling water and Suspended spike plate in the updated HTML census. Exact live appearance frames and every possible carried actor lifetime remain outside the offline proof.

**Build produced: NO. ROM path: N/A. Root cause confirmed: YES. Fix implemented: YES (offline census). No unrelated changes: YES.** No native implementation, build-counter change, commit or push.

OPEN-006 and OPEN-024 remain open. No issue was opened, closed or reopened. **KNOWN_FINDINGS Option B.** Proposed KF-112 for approval. Status ACTIVE, confidence CONFIRMED by original ROM and static publication replay, applicability original arcade R1-S2, rediscovery hazard NORMAL. Source addresses $04681A, $043984, $041064, $041834, $055A44/$055A62. Source document this report. Related OPEN-006 and OPEN-024. Last verified 2026-12-12. Finding. Record 21 vertical strips overwrite the record-20 water markers before publishing three $45 runs. The original Round 1 water handler rearms those slots as three ordinal-selected $0235 spike-plate hunters. The two original indexed marker loads use displacement $20.
