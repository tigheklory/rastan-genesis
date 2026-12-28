#!/usr/bin/env bash
# Independent, AI-free scripted Ghidra decompilation of the original Rastan arcade program.
#
# Architecture ported from the Baby Pac-Man DX decompile-vidiot.sh pipeline (copied into
# this repository; nothing is run from that project). Uses only local Ghidra
# analyzeHeadless, Java, Python, MAME's unidasm and the ROM files. No AI, no API keys,
# no network.
#
# Separate from the existing AI-assisted decompile (analysis/ghidra/, tools/ghidra/):
#   scripts      tools/decomp_scripted/
#   seed data    analysis/decomp_scripted/
#   project      .ghidra_scripted/project/rastan_decomp_scripted.gpr   (ignored)
#   outputs      artifacts/decomp-scripted/                             (ignored)
#
# Usage: tools/decomp_scripted/decompile-scripted.sh [--clean]
#   --clean   move any existing scripted project aside (timestamped) and import fresh.
set -euo pipefail

pipeline_start_ns=$(date +%s%N)
run_started=$(date -u +%Y-%m-%dT%H:%M:%SZ)
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
tools=$root/tools/decomp_scripted
seeds=$root/analysis/decomp_scripted
output=${RASTAN_SCRIPTED_OUT:-$root/artifacts/decomp-scripted}
project_dir=${RASTAN_SCRIPTED_PROJECT_DIR:-$root/.ghidra_scripted/project}
project_name=rastan_decomp_scripted
workers=${RASTAN_SCRIPTED_WORKERS:-$(nproc)}
max_passes=${RASTAN_SCRIPTED_MAX_PASSES:-6}

find_ghidra() {
    if [[ -n "${GHIDRA_INSTALL_DIR:-}" && -x "$GHIDRA_INSTALL_DIR/support/analyzeHeadless" ]]; then
        printf '%s\n' "$GHIDRA_INSTALL_DIR"; return
    fi
    local candidate
    for candidate in "$HOME"/tools/ghidra_*_PUBLIC; do
        [[ -x "$candidate/support/analyzeHeadless" ]] && { printf '%s\n' "$candidate"; return; }
    done
    return 1
}
find_java_home() {
    if [[ -n "${JAVA_HOME:-}" && -x "$JAVA_HOME/bin/java" ]]; then
        printf '%s\n' "$JAVA_HOME"; return
    fi
    local candidate
    for candidate in "$HOME"/tools/jdk-21* "$root"/tools/local/java/jdk-21*; do
        [[ -x "$candidate/bin/java" ]] && { printf '%s\n' "$candidate"; return; }
    done
    if command -v java >/dev/null 2>&1; then
        dirname "$(dirname "$(readlink -f "$(command -v java)")")"; return
    fi
    return 1
}

ghidra_home=$(find_ghidra) || { echo "Ghidra not found; set GHIDRA_INSTALL_DIR." >&2; exit 3; }
java_home=$(find_java_home) || { echo "Java 21 not found; set JAVA_HOME." >&2; exit 3; }
command -v unidasm >/dev/null || { echo "MAME unidasm not found (package mame-tools)." >&2; exit 3; }

if [[ "${1:-}" == "--clean" && -d "$project_dir" ]]; then
    aside="$project_dir.previous-$(date +%Y%m%d_%H%M%S)"
    mv "$project_dir" "$aside"
    echo "Existing scripted project moved aside to $aside (not deleted)."
fi

mkdir -p "$output" "$project_dir" "$root/.ghidra_scripted/config" "$root/.ghidra_scripted/cache"
scratch=$(mktemp -d "${TMPDIR:-/tmp}/rastan-decomp-scripted.XXXXXX")
trap 'rm -rf "$scratch"' EXIT

# 1. Verify ROMs by hash and build the CPU images in temporary storage only.
python3 "$tools/prepare_inputs.py" --output "$scratch/images"
cp "$scratch/images/input_hashes.tsv" "$output/input_hashes.tsv"

run_cpu() {
    local cpu=$1 image=$2 language=$3
    local out=$output/$cpu
    mkdir -p "$out/functions" "$out/logs" "$out/reference"
    local mode=cold-import previous_count=
    local operation=(-import "$scratch/images/$image" -loader BinaryLoader
        -loader-baseAddr 0x0 -processor "$language" -cspec default)
    local index=$project_dir/$project_name.rep/idata/~index.dat
    if [[ -f "$index" ]] && grep -aq "$image" "$index"; then
        mode=incremental-process
        operation=(-process "$image")
        [[ -f "$out/stats.json" ]] &&
            previous_count=$(sed -n 's/.*"functions_discovered": \([0-9]*\).*/\1/p' "$out/stats.json")
    fi
    # A changed seed set invalidates the previous count: compare the seed digest.
    local seed_digest
    seed_digest=$(cat "$seeds/${cpu}"_*.tsv "$seeds/analysis_options.tsv" "$tools"/ghidra/*.java | sha256sum | cut -d' ' -f1)
    if [[ ! -f "$out/seed_digest.txt" || $(cat "$out/seed_digest.txt") != "$seed_digest" ]]; then
        previous_count=
    fi

    find "$out" -maxdepth 1 -name 'stats-pass*.json' -delete
    printf 'pass\tmode\tfunctions\tsuccess\tfailed\tinstruction_bytes\tdata_bytes\tunclassified_bytes\tanalysis_seconds\texport_seconds\n' \
        >"$out/passes.tsv"
    local stable=false pass status current
    for ((pass = 1; pass <= max_passes; pass++)); do
        local timer=$out/logs/analysis-timer-pass$pass.txt
        set +e
        XDG_CONFIG_HOME="$root/.ghidra_scripted/config" \
        XDG_CACHE_HOME="$root/.ghidra_scripted/cache" \
        JAVA_HOME="$java_home" \
        "$ghidra_home/support/analyzeHeadless" "$project_dir" "$project_name" \
            "${operation[@]}" \
            -scriptPath "$tools/ghidra" \
            -preScript SeedRastanScripted.java "$cpu" "$language" "$seeds" \
                "$scratch/images" "$timer" \
            -postScript ExportRastanScripted.java "$cpu" "$out" "$timer" "$mode" "$workers" \
                "$seeds/${cpu}_spot_checks.tsv" \
            -analysisTimeoutPerFile 1800 \
            -max-cpu "$workers" \
            -scriptlog "$out/logs/scripts-pass$pass.log" \
            -log "$out/logs/headless-pass$pass.log" \
            >"$out/logs/console-pass$pass.log" 2>&1
        status=$?
        set -e
        grep -E 'RASTAN_SCRIPTED|ERROR|Exception' "$out/logs/console-pass$pass.log" | head -20 || true
        if [[ $status -ne 0 ]] || grep -q "SCRIPT ERROR" "$out/logs/console-pass$pass.log" ||
                ! grep -q "RASTAN_SCRIPTED export" "$out/logs/console-pass$pass.log"; then
            echo "$cpu: Ghidra headless pass $pass failed (status $status); see $out/logs/console-pass$pass.log" >&2
            exit 1
        fi
        cp "$out/stats.json" "$out/stats-pass$pass.json"
        python3 - "$out/stats.json" "$pass" "$mode" >>"$out/passes.tsv" <<'PY'
import json, sys
s = json.load(open(sys.argv[1]))
print("\t".join(str(v) for v in (sys.argv[2], sys.argv[3], s["functions_discovered"],
    s["decompiled_successfully"], s["decompilation_failures"], s["executable_bytes"],
    s["data_bytes"], s["unclassified_bytes"], s["analysis_seconds"], s["export_seconds"])))
PY
        current=$(sed -n 's/.*"functions_discovered": \([0-9]*\).*/\1/p' "$out/stats.json")
        echo "$cpu pass $pass ($mode): $current functions"
        if [[ -n "$previous_count" && "$current" == "$previous_count" ]]; then
            stable=true
            break
        fi
        previous_count=$current
        mode=incremental-process
        operation=(-process "$image")
    done
    if [[ $stable != true ]]; then
        echo "$cpu: function discovery did not stabilise after $max_passes passes." >&2
        exit 4
    fi
    printf '%s\n' "$seed_digest" >"$out/seed_digest.txt"
    # Keep every run's pass table (passes.tsv only holds the latest command).
    [[ -f "$output/run_history.tsv" ]] ||
        printf 'run_started\tcpu\tpass\tmode\tfunctions\tsuccess\tfailed\tinstruction_bytes\tdata_bytes\tunclassified_bytes\tanalysis_seconds\texport_seconds\n' \
            >"$output/run_history.tsv"
    tail -n +2 "$out/passes.tsv" | sed "s/^/$run_started\t$cpu\t/" >>"$output/run_history.tsv"
}

run_cpu maincpu maincpu_68000.bin 68000:BE:32:default
run_cpu audiocpu audiocpu_z80_000000.bin z80:LE:16:default

# 2. Independent reference disassembly (MAME unidasm) and spot-check comparison,
#    then the pipeline summary.
python3 "$tools/report.py" --images "$scratch/images" --seeds "$seeds" --output "$output"
python3 "$tools/compare_existing.py"

end_ns=$(date +%s%N)
elapsed_ms=$(((end_ns - pipeline_start_ns) / 1000000))
printf '%d.%03d\n' "$((elapsed_ms / 1000))" "$((elapsed_ms % 1000))" >"$output/pipeline_seconds.txt"
printf '%s\t%s\n' "$run_started" "$(cat "$output/pipeline_seconds.txt")" >>"$output/pipeline_history.tsv"
echo "pipeline_seconds=$(cat "$output/pipeline_seconds.txt")"
echo "Scripted decompile artifacts: $output"
