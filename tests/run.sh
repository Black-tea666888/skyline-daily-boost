#!/bin/sh
# Browser tests. Needs: pip install playwright sympy, and Chrome at /usr/bin/google-chrome
cd "$(dirname "$0")/.." && python3 -m http.server 8766 >/dev/null 2>&1 & S=$!
sleep 1; cd "$(dirname "$0")"
for f in hub fold fit steps generators generators_cs generators_all offline cities languages quizzh bank learn timer smooth touch scene live sync pages; do echo "== $f"; timeout 400 python3 $f.py 2>&1 | grep -E "FAIL|Error|errs|clean" ; done
kill $S 2>/dev/null
