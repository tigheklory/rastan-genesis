# TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0202

## R3-S1 Color Atlas working report

The atlas will consume the saved Layer A, Layer B, combined terrain, mode-8 and PC090OJ records. The 0201 scripted hazard handoff remains in the 0199 report.

## NEXT ACTION

Inspect saved JSON schemas and the existing renderers. Build and verify the fixed CRAM columns, then connect previews and browser checks.

## Implemented checkpoint

The generator loaded all sixteen records and produced the standalone atlas with 162 normalized CRAM columns. It checked the original counts against every saved combined baseline, mode-8 witness and conservative palette valuation. Each selectable viewport was reconstructed with the existing PC080SN ring and tile functions and checked against the saved visible entry sets before export.

The first visual review in Chrome showed the two frozen labels and the opaque passage at live cursors 54–55. The separate Layer B preview still shows the resident scenery. The composed preview and matrix show its full occlusion.

## NEXT ACTION

Verify all five displayed datasets in Chrome, exercise record and phase selection, and capture the final two screenshots.

## Delivered

- [Offline HTML atlas](../../analysis/graphics_optimizer/r3s1_color_atlas/index.html)
- [Python generator](../../tools/graphics_optimizer/build_r3s1_color_atlas.py) and [HTML template](../../tools/graphics_optimizer/r3s1_color_atlas.html)
- Chrome screenshots of the [opaque passage](../../analysis/graphics_optimizer/r3s1_color_atlas/overview.png) and [record 60 eligible colors](../../analysis/graphics_optimizer/r3s1_color_atlas/record-60-eligible.png)

Regenerate from the project root with `python3 tools/graphics_optimizer/build_r3s1_color_atlas.py`. The generator uses NumPy, Pillow, the existing audit JSON, and the original arcade tile and sprite regions. The generated file embeds its data and opens offline in a modern browser with DecompressionStream support.

The atlas keeps 162 normalized CRAM columns in one hue, saturation and brightness order with neutral grays grouped first. Its drilldown connects original ROM and CLCS words, RGBs, bank/pen, tile codes and sprite entities to each column. Trajectory groups compare normalized words point by point over the audited valuation axes. Equal colors at one phase can diverge later. A shared trajectory does not establish feasible Genesis palette-line packing.

The five views give unions for all eligible and current-schedule evidence, a conditional retained-actor union, matched terrain witnesses, and conservative terrain bounds. The current schedule uses backing Layer A and the nominal Layer B seed at base colors. A matched witness uses a single pose and palette valuation for both terrain layers. If available, one conditional player alternative can populate the sprite row. The combined terrain subtotal stays separate from unresolved full sprite occupancy. Retained-actor colors and boundary carryovers remain conditional. The atlas offers representative saved poses by context and valuation, including checkpoint, reversal, progression and mode-8 rows. This is a partial audit of gameplay and sprite coverage.

Headless Chrome verified 64 matrix rows in each view, fixed-column identity, displayed swatches against displayed counts, and the frozen record and layer labels after horizontal scrolling. Record 60 renders 97 eligible sprite swatches and 55 current-schedule sprite swatches. Its peak matched terrain has 39 colors. The browser checks also covered the 54–55 zero-visible-B case, a mixed-background checkpoint at live 61, mode-8 selection, backing geometry, color provenance and sprite frames. Both screenshots were read back visually. Regeneration matched byte for byte under a different Python hash seed.

## NEXT ACTION

Regenerate the atlas when the PC090OJ audit gains new evidence. Use the existing 0201 NEXT ACTION in the 0199 working report to continue the scripted hazard investigation. No source investigation, build or push occurred during 0202.
