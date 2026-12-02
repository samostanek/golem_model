#!/bin/bash
cd "$(dirname "$0")/../../.."
C=results/history/checks_noqa2
while pgrep -f run_more.sh >/dev/null; do sleep 20; done
python3 run_proposal.py --n 60 > $C/run_proposal.log 2>&1; echo "proposal done $?"
python3 make_report.py > /dev/null 2>&1
python3 build_report_data.py > $C/build_report_data2.log 2>&1; echo "report_data2 done $?"
