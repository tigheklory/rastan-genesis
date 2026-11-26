# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0198

Stage 3 covers original arcade R3-S1 records 46–61. Layer A completely covers B at live cursors 54 and 55. At cursor 61 a checkpoint continuation pose exposes 19 Genesis-quantized B colors after occlusion. These two results make an unconditional Line 2 assumption too broad for palette analysis. A live opacity window exists, and a separate mixed-background state exceeds one line's opaque color budget.

## Matched camera and palette states

The audit consumes the 0194 Layer A and 0197 Layer B products and their ROM fingerprints. Each sample has one gameplay cursor, separate A and B publication counters, and one camera pose with B's half-rate X and shared Y. Each physical column resolves to its last descriptor writer. The audit decodes the original packed pattern at the saved source tile code, applies each plane's flips, and maps the 320×240 viewport with the original MAME offsets. It draws opaque B first, then skips A pen 0. B pen 0 would remain visible wherever A is transparent.

The ordinary reference traverses from seed 46. Separate references traverse from checkpoint seeds 50, 52 and 57 with the three saved initial B half-step carries. The sampled grid uses forward poses, retreats up to 160 pixels with publications held, and denser steps around the mixed-bank arrivals. The A opacity calculation covers every X/Y origin in the previously established motion envelope for its recorded frontiers. Both axes were widened by four pixels for commit timing. The complete-ring proof for 54–55 needs no camera bounds.

The static follow-up at `$03A008 → $041F30` found that both scroll registers latch before the gameplay state runs `$05100A`. The gameplay tick can write new name words and the bank-9 palette row while the prior scroll values are still latched. The analyzer includes previous committed horizontal poses around boundaries. It also keeps the broader source bound for motion-dependent frontier variation. The new [$041F30 C lift](../../analysis/decompilation/c/raw/00041f30.c) and amended [interrupt caller](../../analysis/decompilation/c/raw/0003a008.c) preserve the ordering. Both passed a strict C11 syntax check. Coverage metadata and generated coverage views were refreshed.

Each sampled color census uses one global CLCS state. B uses the bank-9 row from the last progression write. A mode 9 is evaluated one eligible written or retained phase at a time because the camera pose alone does not recover the animation tick or stop state. Bank 10 uses its Round 3 base. Stage 1's mode-8 track remains in the trajectory data for provenance and is inactive in this subround. The outputs distinguish the individual palette states and preserve both raw and quantized colors.

## Combined census

The peaks in each column may come from different poses. Each value counts simultaneous colors at one pose and phase choice. The source bound permits all audited B descriptors and palette rows, together with the current and preceding A maps, under one global palette valuation. It covers unresolved pose and B-frontier variation within that descriptor universe and can overestimate actual demand substantially.

| Live cursor or initial seed | Sampled combined arcade | Sampled combined Genesis | Sampled visible B Genesis | Source bound arcade / Genesis |
| --- | ---: | ---: | ---: | ---: |
| 46 | 23 | 18 | 7 | 39 / 33 |
| 47 | 21 | 17 | 7 | 39 / 33 |
| 48 | 25 | 18 | 7 | 42 / 33 |
| 49 | 26 | 19 | 7 | 42 / 33 |
| 50 | 26 | 19 | 7 | 42 / 33 |
| 51 | 31 | 23 | 7 | 52 / 40 |
| 52 | 40 | 31 | 7 | 59 / 47 |
| 53 | 41 | 32 | 7 | 57 / 46 |
| 54 | 36 | 26 | 0 | 36 / 26 |
| 55 | 36 | 26 | 0 | 36 / 26 |
| 56 | 44 | 36 | 14 | 68 / 53 |
| 57 | 44 | 36 | 13 | 58 / 47 |
| 58 | 21 | 19 | 14 | 34 / 29 |
| 59 | 43 | 38 | 14 | 55 / 46 |
| 60 | 45 | 39 | 15 | 55 / 46 |
| 61 | 29 | 28 | 19 | 41 / 36 |

The sampled maxima of 45 arcade and 39 Genesis colors both occur at cursor 60. The arcade peak uses A/B X 6928/3464, Y85 and bank-9 row 6. The Genesis peak uses A/B X 6912/3456, Y101 and row 6. Both use the ordinary seed 46 reference. An independent scalar pixel pass reproduced 50 saved peak poses directly from the original packed graphics and the saved descriptor positions.

## Passage, return, and Line 2

- **First mixed residency, 53–54.** Bank 9 starts streaming while bank 10 still resides. The observed exposed B entries at 53 are in bank 10 and use up to seven Genesis colors. At 54 the mixed B ring is fully hidden. The existence of two resident banks alone overstates the visible demand.
- **Isolated opaque interval, 54–55.** All 262,144 pixels in each of A records 53, 54 and 55 are opaque. The selector-0 A ring can have owners 53/54 at live cursor 54 and owners 54/55 at 55. Any scroll, retreat, or partial new-column frontier within those cursors still draws opaque A across the viewport. Cursor 53 can retain transparent record 52. Cursor 56 starts introducing transparent record 56 and exposes B again. A checkpoint request at 54 or 55 selects seed 52, with active cursor 53 after the fill. Its first viewport and approach use the restored A/B state, so a potential Line 2 reassignment cannot be carried blindly through READY or respawn. The opacity proof applies to the live ring state.
- **Background restoration requirements.** The bank-10 side uses indexes 1–9 and 15 over its audited backing strips. The bank-9 exterior uses indexes 1–15, with row changes continuing while A obscures it. At 56 the sampled exit uses all 15 bank-9 indexes across poses. The cursor-61 samples also expose bank-10 indexes 1, 3–8. Preserve B's running descriptor and palette-row state even when all of it is covered. Any future reuse needs a way to restore the appropriate B name/pattern/line mapping and current row before the first uncovered pixels, including on checkpoint restore.
- **Exterior and mixed return, 56–61.** Visible B peaks below 15 in the sampled poses at 56–59 and reaches 15 at 60. A cursor-61 continuation from seed 50, with initial B half carry −1, exposes both banks at A/B X 5584/2871, Y85, publications 679/339 and row 7. It uses 22 arcade B colors and 19 quantized B colors, of which 18 are nonblack. That pose exceeds a single line even if black is supplied by the backdrop. The ordinary forward samples of the late return did not expose both banks. The mixed checkpoint witness is a geometric result under the stated source-backed motion model, with exact input reachability unverified.
- **Sharing.** Fifteen distinct cross-layer entry pairs match throughout their independently eligible Genesis trajectories in the observed overlaps. Examples include A bank 6 index 2 and B bank 10 index 7 at `$0660`, and A bank 6 index 5 and B bank 10 index 8 at `$0440`. The per-record JSON distinguishes these from matches confined to a phase. Identical CRAM values only establish potential sharing. Each Genesis tile selects one palette line, index 0 has transparency semantics, and animations and neighbor exposure can require a slot to retain its previous assignment. The tile-only union counts make no packing or sprite-inclusive feasibility claim.

## Artifacts

- [Per-record JSON, summary and trajectories](../../analysis/graphics_optimizer/r3s1_combined_tile_color_audit/). Each case stores both visible CLCS index sets, the shared global phase, path, counts and a reproducible camera/residency pose. `palette_trajectories.json` resolves keys to actual arcade and Genesis words. `transition_summary.json` lists visible and changing entries by layer and records stable share pairs. Peak witnesses also store explicit color sets.
- [Per-record swatch and count report](../../analysis/graphics_optimizer/r3s1_combined_tile_color_audit/swatches.html).
- [Offline analyzer](../../tools/graphics_optimizer/audit_r3s1_combined.py). Run `python3 tools/graphics_optimizer/audit_r3s1_combined.py` with NumPy available. An optional list of cursors regenerates selected records. Results are written after each cursor.

## NEXT ACTION

Stage 4 can attach the PC090OJ audit to the saved matched camera and CLCS states. Start with the cursor-60 combined peak, the cursor-61 mixed checkpoint witness, and the entry and exit of the opaque 54–55 interval. Compare actual simultaneous color trajectories and tile/sprite line requirements before assessing any Line 2 allocation. The exact input-reachable maxima and B generations from repeated frontier re-crossing remain open. The broader bound covers the saved B descriptor range, and the opaque-window proof holds independently of the B generation.
