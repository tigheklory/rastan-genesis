# Arcade and Genesis comparison PNGs

Run these commands from the repository root. The tool needs Python 3 and Pillow. Offline terrain rendering also uses NumPy and the existing arcade audit inputs.

```bash
python3 tools/graphics_optimizer/compare_arcade_genesis.py --list

python3 tools/graphics_optimizer/compare_arcade_genesis.py \
  --round 3 --subround 1 --list

python3 tools/graphics_optimizer/compare_arcade_genesis.py \
  --round 3 --subround 1 --segment 54 --animation active_1 \
  --scale 2 --output analysis/comparisons/r3s1-record54-fire.png
```

[Open the record 54 example](../../analysis/graphics_optimizer/r3s1_regional_color_analysis/comparison_example_record_54.png).

## Offline terrain

Use the global backing record shown in Palette Composer for `--segment`. R3-S1 uses records 46–61. The stage entry for backing record 46 has live cursor 47 after the initial fill. The tool prints both numbers when they differ. Each record has a representative horizontal camera position on the ordinary seed-46 path. The subround's `--list` prints those positions.

- `--scale 1` gives a 320×240 panel at the native audit size. Scales 2–4 use nearest-neighbor enlargement.
- `--camera-y 128` changes the vertical crop at the preset horizontal position. The PNG labels this as diagnostic because the requested Y is a ring coordinate and may fall outside the gameplay camera envelope. A pose with a visible tile missing from the selected configuration fails with its source tile identifier.
- `--animation initializer` is the default palette snapshot. Where the selected valuation owns animated terrain slots, use `active_N` or `held_after_N` to compare one source palette phase. For example, use `active_1` at record 51 for a waterfall state or at record 54 for a mode-8 flame state. These are phase comparisons. They do not predict the animation activation frame for a particular playthrough.
- Choose a new `--output` path. Existing output files are protected. The PNG embeds the same metadata printed to the terminal, including the two cameras, publication frontiers, configuration, phase and visible Layer B pixel count.

The left panel uses decoded original Arcade PC080SN patterns and palette words. The right panel uses the archived consolidated Genesis terrain candidate's line assignments, indexed mappings and effective CRAM words. The existing audit reconstructs each layer's resident columns and scroll separately at the same pose. It applies original tile flips and pen transparency before selecting visible Layer B pixels. At the record 54 preset, Layer A covers all of Layer B. Elsewhere, exposed Layer B pixels use the applicable original progression row.

Source inputs are `build/regions/maincpu.bin`, `build/regions/pc080sn.bin`, the existing R3-S1 layer audits, and the `consolidated_terrain` package. If the arcade region files are missing, regenerate the existing arcade region inputs with `python3 tools/build_rastan_regions.py` using the project's configured source ROMs. The renderer checks their hashes against the audits. The offline path covers ordinary R3-S1 terrain only. It omits sprites, HUD, scripted sprite flames, exceptional reversal, and checkpoint-specific residency. It uses the archived terrain candidate, which still carries the documented waterfall shade convergence. For the actual appearance of a numbered build, including sprites and transition behavior, use the capture workflow.

## Pair actual MAME captures

For any subround, supply an Original Arcade MAME PNG and a Genesis NTSC MAME PNG captured at comparable camera and gameplay positions. Use the numbered Genesis ROM you intend to compare. The existing WSL launchers support F12 screenshots.

```bash
SHOTS_DIR="$PWD/states/screenshots/comparison/arcade" \
  bash tools/mame/run_arcade_shots_wsl.sh

SHOTS_DIR="$PWD/states/screenshots/comparison/genesis" \
  bash tools/mame/run_genesis_shots_wsl.sh \
  dist/rastan-direct/rastan_direct_video_test_build_0585.bin
```

The launchers name snapshots `cave_0000.png`, `cave_0001.png`, and so on, regardless of the location. Select the actual files that match the scene. For example, for an R1-S2 record 17 capture pair, run:

```bash
python3 tools/graphics_optimizer/compare_arcade_genesis.py \
  --round 1 --subround 2 --segment 17 \
  --arcade-image states/screenshots/comparison/arcade/cave_0000.png \
  --genesis-image states/screenshots/comparison/genesis/cave_0000.png \
  --output analysis/comparisons/r1s2-record17-mame.png
```

Capture mode uses the supplied PNG pixels and labels. It preserves each image's framing and applies only the requested integer scale. The record is operator-provided metadata. Select and frame the captures in MAME before pairing them.

## Verification and project impact

Cody verified all 16 R3-S1 default poses. At the archived exterior witness, the Genesis panel matched all 76,800 pixels of the existing 1× overview. The waterfall and fire samples changed both panels between initializer and active phase, and the corresponding held phase matched the active phase. Visible Layer B was zero at the green masonry and firepit example. The capture mode was checked with saved R1 MAME PNGs, including pixel equality after 2× enlargement. The CLI rejected an out-of-band record, a subround without offline coverage, and an attempt to overwrite an existing output.

This is project-local visualization. It introduces no runtime/native replacement or palette decision. No open issue status changed. No ROM build, new MAME gameplay session, profile change or push. Build counter 585.
