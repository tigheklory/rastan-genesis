#!/usr/bin/env bash
# Run the existing selector-assisted arcade harness with a sprite-bank tap.
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
output=${1:?Usage: run_cody_pc090oj_census_mame.sh OUTPUT_DIRECTORY boss|field}
scope=${2:?Specify boss or field}
mkdir -p "$output"
output=$(cd "$output" && pwd)
run_round() {
    local round=$1 sub=$2 frames=3400 selector folder
    if [[ $sub == 3 ]]; then
        frames=1400
        selector=$((248-round))
        folder="$output/r$round"
    else
        selector=$((256-round-(sub-1)*32))
        folder="$output/r${round}s${sub}"
    fi
    mkdir -p "$folder"/{home,cfg,nvram}
    ACTOR_RENDER_SELECTOR=$selector ACTOR_RENDER_FRAMES=$frames ACTOR_RENDER_OUT="$folder/actors.csv" \
        CODY_CENSUS_PALETTE_OUT="$folder/palettes.csv" \
        CODY_CENSUS_ACTOR_HARNESS="$root/tools/mame/scripts/arcade_actor_renderer_verify.lua" \
        SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy \
        timeout 60 mame rastan -rompath "$root/roms" -video none -sound none -nothrottle -skip_gameinfo \
        -homepath "$folder/home" -cfg_directory "$folder/cfg" -nvram_directory "$folder/nvram" \
        -autoboot_script "$root/tools/mame/scripts/cody_pc090oj_census_palette.lua" >"$folder/run.log" 2>&1
    test -s "$folder/actors.csv" && test -s "$folder/palettes.csv"
}
case "$scope" in
    boss) sections=(3) ;;
    field) sections=(1 2) ;;
    *) printf 'Unknown capture scope %s\n' "$scope" >&2; exit 2 ;;
esac
for sub in "${sections[@]}"; do
    pids=()
    for round in {1..6}; do
        run_round "$round" "$sub" &
        pids+=("$!")
    done
    for pid in "${pids[@]}"; do
        wait "$pid"
    done
done
