# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0207

## R3-S1 scripted hazards

Cody continued the [0199 working audit](Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0199_r3s1_pc090oj_color_audit.md) from the 0204 handoff. This is original arcade source and offline graphics evidence.

At live cursor 56, a match for marker `$6E` calls `$041752`, which arms A5+`$0288` and clears or retires four existing actor slots. Once group A5+`$10CC` reaches 11, `$04AF1A` installs `$0224/$54` and `$09EA/$6F`. A nonzero state in the latter slot allows it to install `$09EA/$70` and `$0224/$55`. The installs are state-zero marker hunters. The field publisher at `$041E30/$03EFBE` parks those slots until they have a live state. It then passes that state's selector and compositor mode to `$03D054`.

| Actor or effect | Published selectors supported by source | Banks | Audited visible alternatives |
|---|---|---|---:|
| Pit flame `$0224` | Mode 0 `$7B–$86`. Mode 2 `$07–$0A`. Conditional mode-2 retirement `$71–$73`. | `$30/$3F` | 19 |
| Positioned hazard `$09EA` | Mode 0 `$F7 → $F6` at markers `$6E–$70`. Mode 2 `$27 → $28` at `$71/$72`, including the checkpoint install. | `$3C/$3D` | 50 |
| Floor spears and linked marker route `$0266` | Mode 0 `$75 → $76` at marker `$46` and `$91 → $92` at `$6C/$6D`. Conditional retirement `$71–$73`. | `$33/$3C/$3D` | 69 |
| Swinging rope `$00F4` | Mode 0 `$00–$16/$38–$4D` in a 90-step cycle at `$040FE0`. Conditional retirement `$71–$73`. | `$30/$3C` | 48 |
| Linked fire `$0D5C` | Mode 1 `$F0/$F1/$F2/$F1` in a one-entry auxiliary slot. | `$30` | 3 |

The position programs use the tile and attribute words of the preceding full publish. Mode-0 `$76` also replaces cap tile codes at `$03C89A`. The mode-0 `$F6` analysis includes the four entries established by `$F7`. Its last table step parks all four, so there is a saved position record for that step without a gallery card. The `$03C636` branch writes coordinates to two additional entries which require prior-residency proof. The fire child requires a free auxiliary slot and retires when the parent's marker byte changes. The rope registers its nine SAT entries for world contact. The registration does not change their palette.

The five entities contribute 189 visible alternatives, 183 more than their previous partial census. Across the sixteen backing records the atlas now has 164 unique Genesis colors. Backing record 55 (live cursor 56) has 90 eligible sprite colors and 68 current candidates. Record 60 has 107 eligible and 53 current. Position steps and conditional retirement are alternatives in the same slot. Full simultaneous sprite occupancy remains partial.

The new raw C entries cover `$04AF1A/$04B118/$04354E/$042162/$0442BA/$040E0E`. The existing `$040E74/$040E88/$043840/$043B32/$040EDE` reconstructions were corrected from the listing. The scoped C passed strict syntax checks. The game-wide coverage guard passed.

Existing project tools reused include the arcade Ghidra listing, linear disassembly, collision-marker corpus, compositor VM, PC090OJ census and Color Atlas generator. The existing compositor VM gained the position-program reader needed to correlate geometry updates with the preceding SAT seed. Chrome checked the hazard contact cards, selected-record filter and all five aligned matrix views. The 0204 bat, pickup, Chimera and Splat gallery frames were cross-checked against the saved report. There was no original arcade gameplay capture in this session.

- [Color Atlas](../../analysis/graphics_optimizer/r3s1_color_atlas/index.html)
- [Cursor-56 hazards and linked fire](../../analysis/graphics_optimizer/r3s1_color_atlas/r3s1-cursor56-hazards.png)
- [Related hazards and swinging rope](../../analysis/graphics_optimizer/r3s1_color_atlas/r3s1-related-hazards.png)
- [Sprite corpus index](../../analysis/graphics_optimizer/r3s1_pc090oj_color_audit/index.json)

## NEXT ACTION

Trace the last tile and attribute stores to the six `$F6` extra entries listed in the working report before treating the known-piece color census as complete. Then establish whether `$04AE74/$04AF0A` can produce a live `$0D06` within R3-S1. Markers `$73–$75` do not occur in the sixteen backing records. Cursor bounds in the audit describe source-supported candidate neighborhoods and conservative retention, with exact lifetimes still open.

The final Chrome sheets were visually inspected. The `$0266/$91–$92` sequence and forced-retirement frames show fragments in isolation. They are conditional source alternatives. Their appearance amid original gameplay terrain and the exact frames that coincide with the forced-retirement gate remain unverified. Chrome counted 694 cards, 439 unique indexed composites, 470 unique rendered composites and 63 shared physical pattern codes. The full matrix has 320 checked rows across five views.

### 0208 follow-up

The count above refers to two indices across each of three actor bands. The original R3-S1 branch of `$03C636` advances over those indices without writing them. Its six-coordinate path belongs to Round 2 or live cursors 98–99. See the [0208 qualification and current NEXT ACTION](Cody_TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0208_r3s1_hazard_source_qualification.md) for the exact writes, corrected retirement selectors and `$0D06` placement.
