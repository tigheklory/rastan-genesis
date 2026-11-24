TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0181

# Build 0580 R2-S2 hazard investigation and R2 boss gameplay repair

## Result

Build 0580 fixes the Round-2 boss gameplay failure. Tighe subsequently verified on
November 24, 2026 that the boss moves, the fight functions, the boss can be defeated,
Stage Clear executes, and the game reaches `ROUND 3 READY`. The R2 boss palette was
deliberately untouched.

The R2-S2 crusher/spiked-trap defect is **not fixed** by Build 0580 according to
Tighe's gameplay test and remains open. The marker-address correction below is
source-backed and retained, but it was not sufficient to repair the observed traps.
No further crusher claim is made.

## Protected starting state

The task began at HEAD `c8b1c05b168f792a123f5ea030c02a6a55bca407`, counter
579. PROMT-ID-0180 had performed no project work. Build 0579 and its three
extra-life-gate WRAM corrections were preserved.

## R2-S2 scripted hazards

Original arcade `$046204` is the Round-2 wrapper and calls `$046216`, the six-phase
fixed-slot scripted-hazard controller at `A5+$028A`. It creates marker hunters and
companions in slots `A5+$0448`, `+$0488`, `+$0388`, `+$03C8`, and `+$0408`, followed
by two hunters in `+$0308` and `+$0348`. The first set uses base `$0235`; the two
record-40 crusher companions use PC090OJ base `$09F6`, component 2, and velocity
`$0020`. Their retained state, animation, collision, native PC090OJ realization, SAT
publication, and retirement paths were not replaced.

Five original absolute marker stores were semantically arcade work-RAM stores:

| Arcade PC | Original cell | Retained cell | Marker |
|---|---:|---:|---:|
| `$046264` | `$10F930` | `A5+$3930` | `$45` |
| `$046290` | `$10F940` | `A5+$3940` | `$6A` |
| `$0462F8` | `$10F950` | `A5+$3950` | `$6B` |
| `$04632E` | `$10F158` | `A5+$3158` | `$64` |
| `$046370` | `$10F578` | `A5+$3578` | `$65` |

On Genesis, the unmodified absolute addresses select cartridge space rather than the
retained work RAM based at `$FF0000`. This explains a real semantic loss: the creator
can initialize a child for a frame while the marker-hunter cannot observe the marker
at its retained WRAM cell. Build 0580 converts only those five 8-byte absolute stores
to 6-byte A5-relative stores through shift-table replacement.

A bounded Build-0579/0580 MAME comparison proved that forced phase 1 leaves markers
`$45/$6A` zero in 0579 and writes them to `A5+$3930/$3940` in 0580. That proves the
address correction, not the complete trap repair. Tighe's gameplay verdict is the
acceptance authority: the visible crusher defect persists, so its first remaining
divergence and full lifecycle are unresolved.

## R2 boss

Original `$045330` triggers creator `$04449E`. The boss body appears in slot
`A5+$0708` as type `$13`, PC090OJ base `$0753`, animation `$D6`, component 1,
and HP `$0A`. Actor dispatch `$040BAA` routes type `$13` to `$04221A` and then
`$046BE0`. After the entrance/fade state sets `A5+$02A6=1`, that path calls the
per-round boss dispatcher at `$04CC2C`.

Build 0579 read the round byte through obsolete absolute arcade address `$10C118`.
The Genesis retained round byte is `A5+$0118`; the absolute read therefore did not
select Round 2. Runtime evidence showed the body completing entrance, reaching state
`$10`, and then remaining stationary with unchanged HP and coordinates because
Round-2 update wrapper `$04D110` was never dispatched.

Build 0580 replaces only the six-byte absolute read at `$04CC2C` with the four-byte
A5-relative read. The original dispatcher then selects `$04D110`, which calls
`$04D122`, `$04D34C`, `$04D3C6`, and `$04D3E2`. No AI, coordinate, HP, death,
defeat, or completion logic was authored.

The retained completion chain remains original: transition checker `$0469E8`, caller
`$03A7FA` and writer at `$03A824` (`A5+$13AC <- 8`), followed by `$05122A` and
`$051250` (`A5+$10E8 <- $16`) for round progression. Tighe's successful boss kill,
Stage Clear, and `ROUND 3 READY` prove the original damage, death, defeat, and
round-completion chain is now reached.

## Build and validation

Source commit: `8e7c65fda43f193f3c9908676ae2d5905468a8f4`.

Canonical Build 0580:

- `dist/rastan-direct/rastan_direct_video_test_build_0580.bin`
- 3,296,952 bytes
- SHA-256 `1841a1b476672eb52531714740e8499a7ac1e69b007d8b715af1d325deb3bb22`
- 897,352 bytes below 4 MiB

Direct derivatives:

- R2-S2: `dist/rastan-direct/rastan_direct_video_test_build_0580_S2-2.bin`,
  SHA-256 `7d677449e452eca5794407d03f0ad9d2a57e92f3bbe28d38e512a138567c6c8d`
- R2-S3: `dist/rastan-direct/rastan_direct_video_test_build_0580_S2-3.bin`,
  SHA-256 `6f9cc545871c85771c3ca6ffda061fbb65228f9a676c62a8d4733c1f135ef254`

The complete seven-ROM family, canonical gate, gameplay-entry gate, standard header,
dynamic ROM end, and Sega checksum passed. The mandatory 30-second Genesis NTSC MAME
trace recorded no address, bus, illegal-instruction, or crash-handler event. The
pre-existing stale phase-epoch expectation remains a warning exactly as in Build
0579. Palette, Palette Composer, Test 2.0 decisions, audio, waterfall, and native-strip
code were unchanged.

Build 0580 remains a candidate for the still-open R2-S2 crusher defect. The boss
functional correction is human-accepted and must be preserved.

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0181
