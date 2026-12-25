#!/bin/sh
# like run.sh, but prints the script's console output
cd "$(dirname "$0")" || exit
P=$(node -p 'JSON.stringify({ root: process.argv[1], ...JSON.parse(process.argv[2] || "{}") })' "$PWD" "$2") || exit
ba --session starship script.run --path "$PWD/$1" --root "$PWD" --detail true --timeout_ms 1500000 --params "$P" | python3 -c "
import sys,json
d=json.load(sys.stdin)
if 'error' in d: print(json.dumps(d['error'])[:3000])
for l in (d.get('detail') or {}).get('logs',[]): print(l.get('message',l) if isinstance(l,dict) else l)"
