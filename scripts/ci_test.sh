#!/bin/bash
# CI test runner for the RVV Ghidra extension.
#
# Validates SLEIGH files exist, runs Python tests, and checks decode
# coverage if a test corpus is present.
#
# Usage:
#     ./scripts/ci_test.sh
#
# Exit codes:
#     0 - All checks passed
#     1 - One or more checks failed

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
LANG_DIR="$PROJECT_DIR/data/languages"
CORPUS_DIR="$PROJECT_DIR/tests/corpus"

PASS=0
FAIL=0
ERRORS=""

check() {
    local desc="$1"
    shift
    echo -n "  $desc ... "
    if "$@" >/dev/null 2>&1; then
        echo "OK"
        ((PASS++))
    else
        echo "FAIL"
        ((FAIL++))
        ERRORS="$ERRORS\n  - $desc"
    fi
}

file_exists() {
    [ -f "$1" ]
}

echo "========================================"
echo "ghidra-rvv - CI Tests"
echo "========================================"
echo ""

echo "[1/4] Checking SLEIGH language files..."
EXPECTED_SLASPECS=(
    rvv_1_0
    rvv_sifive
    rvv_andes
    rvv_esperanto
    rvv_thead
    rvv_matrix
)
EXPECTED_SINCS=(
    rvv_base
    rvv_config
    rvv_alu
    rvv_float
    rvv_memory
    rvv_mask
    rvv_reduction
    rvv_misc
)

for spec in "${EXPECTED_SLASPECS[@]}"; do
    check "$spec.slaspec exists" file_exists "$LANG_DIR/${spec}.slaspec"
done
for sinc in "${EXPECTED_SINCS[@]}"; do
    check "$sinc.sinc exists" file_exists "$LANG_DIR/${sinc}.sinc"
done
echo ""

echo "[2/4] Running SLEIGH compile check..."
if [ -n "${GHIDRA_INSTALL_DIR:-}" ] && [ -x "$GHIDRA_INSTALL_DIR/support/sleigh" ]; then
    echo -n "  sleigh -a ... "
    if "$GHIDRA_INSTALL_DIR/support/sleigh" -a "$LANG_DIR" >/tmp/sleigh-out.txt 2>&1; then
        echo "OK"
        ((PASS++))
    else
        echo "FAIL"
        ((FAIL++))
        ERRORS="$ERRORS\n  - sleigh -a failed (see /tmp/sleigh-out.txt)"
    fi
else
    echo "  sleigh -a ... SKIP (GHIDRA_INSTALL_DIR not set)"
fi
echo ""

echo "[3/4] Running Python tests..."
echo -n "  pytest ... "
cd "$PROJECT_DIR"
if python3 -m pytest tests/ -q 2>&1; then
    echo "OK"
    ((PASS++))
else
    echo "FAIL"
    ((FAIL++))
    ERRORS="$ERRORS\n  - pytest failed"
fi
echo ""

echo "[4/4] Decode coverage check..."
echo -n "  decode_coverage.py ... "
if [ -d "$CORPUS_DIR" ] && ls "$CORPUS_DIR" 2>/dev/null | grep -qv '^$'; then
    if python3 "$SCRIPT_DIR/decode_coverage.py" "$CORPUS_DIR" >/tmp/cov-out.txt 2>&1; then
        echo "OK"
        ((PASS++))
    else
        echo "FAIL"
        ((FAIL++))
        ERRORS="$ERRORS\n  - decode_coverage.py failed"
    fi
else
    echo "SKIP (no corpus)"
fi
echo ""

TOTAL=$((PASS + FAIL))
echo "========================================"
echo "Results: $PASS/$TOTAL passed, $FAIL failed"
echo "========================================"
if [ "$FAIL" -gt 0 ]; then
    echo -e "\nFailures:$ERRORS"
    exit 1
else
    echo "All checks passed."
    exit 0
fi
