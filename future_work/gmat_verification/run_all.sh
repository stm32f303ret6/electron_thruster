#!/usr/bin/env bash
# Run every generated GMAT script, 6 at a time (GMAT is single-threaded).
cd "$(dirname "$0")"
B=~/.local/share/gmat/GMAT/R2026a/bin
ls -S scripts/*.script | xargs -P 6 -I{} bash -c 'cd '"$B"' && s=$(realpath "'"$PWD"'/{}") && t=$(date +%s) && ./GmatConsole --run "$s" --exit --verbose off > "'"$PWD"'/logs/$(basename "$s" .script).log" 2>&1; echo "$(basename "$s") rc=$? $(( $(date +%s) - t )) s"'
