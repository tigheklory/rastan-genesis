#!/usr/bin/env bash
# Evidence iteration for the scripted decompile: run the pipeline, decode the jump tables
# read by newly verified computed-flow instructions, append them to the authored seed
# file, and repeat until no further evidence-backed table is reachable.
# No AI or network: Ghidra headless + discover_tables.py only.
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
max_rounds=${RASTAN_SCRIPTED_DISCOVERY_ROUNDS:-40}
scratch=$(mktemp -d "${TMPDIR:-/tmp}/rastan-decomp-discover.XXXXXX")
trap 'rm -rf "$scratch"' EXIT
python3 "$root/tools/decomp_scripted/prepare_inputs.py" --output "$scratch" >/dev/null
log=$root/artifacts/decomp-scripted/discovery_rounds.tsv
mkdir -p "$(dirname "$log")"
printf 'round\tfunctions\tinstruction_bytes\tnew_tables\treview\tunmatched\n' >"$log"
for ((round = 1; round <= max_rounds; round++)); do
    "$root/tools/decomp_scripted/decompile-scripted.sh" >"$scratch/pipeline-$round.log" 2>&1 || {
        tail -30 "$scratch/pipeline-$round.log"; exit 1; }
    result=$(python3 "$root/tools/decomp_scripted/discover_tables.py" --image "$scratch/maincpu_68000.bin" --apply)
    summary=$(tail -1 <<<"$result")
    new=$(sed -n 's/proposals=\([0-9]*\).*/\1/p' <<<"$summary")
    review=$(sed -n 's/.*review=\([0-9]*\).*/\1/p' <<<"$summary")
    unmatched=$(sed -n 's/.*unmatched=\([0-9]*\).*/\1/p' <<<"$summary")
    stats=$root/artifacts/decomp-scripted/maincpu/stats.json
    functions=$(sed -n 's/.*"functions_discovered": \([0-9]*\).*/\1/p' "$stats")
    code=$(sed -n 's/.*"executable_bytes": \([0-9]*\).*/\1/p' "$stats")
    printf '%d\t%s\t%s\t%s\t%s\t%s\n' "$round" "$functions" "$code" "$new" "$review" "$unmatched" | tee -a "$log"
    if [[ "$new" == 0 ]]; then
        printf '%s\n' "$result" >"$root/artifacts/decomp-scripted/discovery_final.txt"
        echo "No further evidence-backed tables after round $round."
        exit 0
    fi
done
echo "Discovery did not converge in $max_rounds rounds." >&2
exit 4
