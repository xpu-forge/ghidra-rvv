#!/bin/bash
# Validate SLEIGH compilation for all RVV language specs.
# Usage: ./scripts/validate_sleigh.sh

set -e

if [ -z "$GHIDRA_INSTALL_DIR" ]; then
    echo "ERROR: GHIDRA_INSTALL_DIR not set"
    exit 1
fi

SLEIGH="$GHIDRA_INSTALL_DIR/support/sleigh"
LANG_DIR="data/languages"
SPECS=(
    rvv_1_0
    rvv_sifive
    rvv_andes
    rvv_esperanto
    rvv_thead
    rvv_matrix
)

echo "Validating SLEIGH specs..."
PASS=0
FAIL=0

for spec in "${SPECS[@]}"; do
    echo -n "  $spec.slaspec ... "
    if $SLEIGH "$LANG_DIR/${spec}.slaspec" "$LANG_DIR/${spec}.sla" 2>/dev/null; then
        echo "OK"
        ((PASS++))
    else
        echo "FAIL"
        ((FAIL++))
    fi
done

echo ""
echo "Results: $PASS passed, $FAIL failed"
[ $FAIL -eq 0 ] && exit 0 || exit 1
