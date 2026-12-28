# Scripted (AI-free) Rastan decompile

`make decompile-scripted` runs the whole pipeline with local Ghidra, Java, Python and
MAME `unidasm`. There is no AI or network step. The full design, evidence rules and
measured results are in
[docs/design/Andy_scripted_decompile_pipeline.md](../../docs/design/Andy_scripted_decompile_pipeline.md).

| File | Role |
|---|---|
| `decompile-scripted.sh` | Orchestration: verify ROMs, build temp images, run headless passes until stable, write reports. |
| `prepare_inputs.py` | Checks the ROM SHA-1s and builds the 68000 and Z80 images (temporary storage only). |
| `ghidra/SeedRastanScripted.java` | Pre-script that applies the seeds in `analysis/decomp_scripted/`. |
| `ghidra/ExportRastanScripted.java` | Post-script: parallel decompile, C files, coverage and other reports. |
| `discover_tables.py` / `discover.sh` | Evidence iteration: decodes the jump tables that verified computed jumps read, and appends them to the seed TSV. |
| `report.py` | `unidasm` spot checks and `summary.md`. |
| `compare_existing.py` | Read-only comparison with the existing AI-assisted decompile. |

Outputs go to `artifacts/decomp-scripted/` and the Ghidra project to `.ghidra_scripted/`.
Both are ignored by Git.

The existing AI-assisted decompile lives in `analysis/ghidra/`, `tools/ghidra/` and
`analysis/decompilation/`. It is separate and is never modified by this pipeline.
