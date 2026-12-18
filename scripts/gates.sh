#!/usr/bin/env bash
# Run the quality gates at the same time; unit tests are spread across CPU cores.
# Tests marked "integration" call the local model and run separately, one at a time, so they don't share the GPU.
set -u
cd "$(dirname "$0")/.."
B=.venv/bin
run() { local name=$1; shift; if out=$("$@" 2>&1); then echo "PASS $name"; else echo "FAIL $name"; echo "$out" | tail -20; return 1; fi; }
run ruff "$B/ruff" check src tests scripts & a=$!
run format "$B/ruff" format --check src tests scripts & b=$!
run mypy "$B/mypy" src & c=$!
run imports "$B/lint-imports" & d=$!
run tests "$B/pytest" -q -n auto -m "not integration" & e=$!
status=0
for pid in $a $b $c $d $e; do wait "$pid" || status=1; done
exit $status
