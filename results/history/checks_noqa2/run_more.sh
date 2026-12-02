#!/bin/bash
cd "$(dirname "$0")/../../.."
C=results/history/checks_noqa2
while pgrep -f run_checks.sh >/dev/null; do sleep 20; done
python3 build_flattop.py --grid --ki --whatif --range > $C/build_flattop_all.log 2>&1; echo "flattop all done $?"
