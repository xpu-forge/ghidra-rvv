#!/usr/bin/env bash
# dump_ghidra_disasm.sh — drive Ghidra headless to disassemble a corpus
# ELF using one of the rvv variants and dump the listing to stdout (or a
# baseline file). The output is intended to be diffable against
# `scripts/validate_against_objdump.sh` output.
#
# Usage:
#   scripts/dump_ghidra_disasm.sh tests/corpus/elf/m1_config.o
#   scripts/dump_ghidra_disasm.sh tests/corpus/elf/m1_config.o \
#       tests/corpus/m1_config.ghidra.txt
#
# Environment:
#   GHIDRA_INSTALL_DIR   path to ghidra (required)
#   RVV_VARIANT          language id (default: RVV:LE:64:1.0)
#
# Notes:
#   - PrintDisassembly.java is the listing-dump script copied from the
#     intelgpu template. analyzeHeadless invokes it post-import.
#   - TODO(M5): wire the resulting baseline into pytest assertions so
#     every Ghidra mnemonic must match the corresponding objdump line.
#     Right now this script is documented but not yet called by
#     test_objdump_validation.py — that test only verifies objdump
#     produces non-empty output. See PLAN.md for the M5 plan.
set -euo pipefail

if [[ $# -lt 1 ]]; then
    echo "usage: $0 <corpus.elf> [baseline.txt]" >&2
    exit 64
fi

ELF="$1"
BASELINE="${2:-}"

if [[ -z "${GHIDRA_INSTALL_DIR:-}" ]]; then
    echo "ERROR: GHIDRA_INSTALL_DIR is not set; point it at a Ghidra install" >&2
    exit 1
fi
GHIDRA="$GHIDRA_INSTALL_DIR"
VARIANT="${RVV_VARIANT:-RVV:LE:64:1.0}"
HEADLESS="$GHIDRA/support/analyzeHeadless"
REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SCRIPT_DIR="$REPO_ROOT/scripts"

if [[ ! -x "$HEADLESS" ]]; then
    echo "error: analyzeHeadless not found at $HEADLESS" >&2
    echo "       set GHIDRA_INSTALL_DIR to a Ghidra 12.0.4 install" >&2
    exit 69
fi

if [[ ! -f "$ELF" ]]; then
    echo "error: $ELF not a regular file" >&2
    exit 66
fi

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
PROJECT="$WORK/rvv_disasm_project"
mkdir -p "$PROJECT"

OUT="$WORK/listing.txt"

# PrintDisassembly.java writes to stdout when its second arg is "-" but
# in headless contexts we capture the analyzeHeadless log and grep the
# `INFO  PrintDisassembly` lines out. Simpler: have the script write to
# OUT directly via the second argv.
"$HEADLESS" "$PROJECT" rvv_disasm_proj \
    -import "$ELF" \
    -processor "$VARIANT" \
    -scriptPath "$SCRIPT_DIR" \
    -postScript PrintDisassembly.java "$OUT" \
    -deleteProject \
    -overwrite \
    >"$WORK/headless.log" 2>&1 || {
        echo "error: analyzeHeadless failed; tail of log:" >&2
        tail -40 "$WORK/headless.log" >&2
        exit 1
    }

if [[ ! -s "$OUT" ]]; then
    echo "error: Ghidra produced no listing for $ELF" >&2
    tail -40 "$WORK/headless.log" >&2
    exit 1
fi

if [[ -n "$BASELINE" ]]; then
    cp "$OUT" "$BASELINE"
    echo "wrote $BASELINE"
    exit 0
fi

cat "$OUT"
