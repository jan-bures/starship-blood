#!/bin/sh
# run a Blender-side script in the Baku session: ./run.sh src/x.js [json params]; the script also gets the folder of the repository as params.root
cd "$(dirname "$0")" || exit
P=$(node -p 'JSON.stringify({ root: process.argv[1], ...JSON.parse(process.argv[2] || "{}") })' "$PWD" "$2") || exit
exec ba --session starship script.run --path "$PWD/$1" --root "$PWD" --timeout_ms 1500000 --params "$P"
