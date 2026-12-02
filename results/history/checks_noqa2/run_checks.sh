#!/bin/bash
# checks and rebuild on the constants of stage joint without the q(a) < 2 penalty (2026-12-02)
cd "$(dirname "$0")/../../.."
C=results/history/checks_noqa2
python3 test_model.py > $C/test_model.log 2>&1; echo "test done $?"
python3 validate.py --mc 24 --out $C/validation.json > $C/validate.log 2>&1; echo "validate done"
python3 analysis/spread_diag.py --n 240 --json $C/spread_diag.json > $C/spread_diag.log 2>&1; echo "spread done"
python3 analysis/late_ends.py --n 240 --json $C/late_ends.json > $C/late_ends.log 2>&1; echo "late done"
python3 build_flattop.py --design > $C/build_flattop.log 2>&1; echo "flattop done $?"
python3 build_phase6.py > $C/build_phase6.log 2>&1; echo "phase6 done $?"
python3 build_report_data.py > $C/build_report_data.log 2>&1; echo "report_data done $?"
cp gm/fitted.json $C/fitted_before_breakdown.json
python3 calibrate.py breakdown > $C/breakdown.log 2>&1; echo "breakdown done $?"
