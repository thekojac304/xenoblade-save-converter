#!/bin/sh
# Phase 3I: rerun every suite (3I tests first; GUI suites on phase3i/gui after the 3I-rc1 version bump); logs in phase3i/logs (one per suite) + a summary line each.
cd "$(dirname "$0")/../.." || exit 2
L=phase3i/logs
mkdir -p $L
: > $L/suites_summary.txt
run() {
  name=$1; shift
  start=$(date +%s)
  "$@" > $L/$name.log 2>&1
  rc=$?
  echo "$name exit $rc ($(( $(date +%s) - start )) s): $(grep -E '^(Ran |OK|FAILED|[0-9]+ passed|.*(passed|failed)(, [0-9]+ warnings)? in)' $L/$name.log | tail -2 | tr '\n' ' ')" >> $L/suites_summary.txt
}
run unittest_phase3i python -m unittest discover -s phase3i/tests -v
run unittest_phase3h python -m unittest discover -s phase3h/tests -v
run unittest_phase3g python -m unittest discover -s phase3g/tests -v
run unittest_root python -m unittest discover -s tests -v
run unittest_phase3a python -m unittest discover -s phase3a/tests -v
run unittest_phase3c python -m unittest discover -s phase3c/tests -v
run unittest_phase3d python -m unittest discover -s phase3d/tests -v
run unittest_phase3e python -m unittest discover -s phase3e/tests -v
run unittest_phase3f python -m unittest discover -s phase3f/tests -v
run unittest_phase3b python -m unittest discover -s phase3b/tests -v
run pytest_tests_gui python -m pytest phase3i/tests_gui -q
run pytest_tests_gui_3a python -m pytest phase3i/tests_gui_3a -q
echo ALL DONE >> $L/suites_summary.txt
cat $L/suites_summary.txt
