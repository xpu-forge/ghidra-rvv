#!/usr/bin/env bash
# validate_against_objdump.sh — disassemble a corpus ELF with
# riscv64-unknown-elf-objdump and emit the listing on stdout. If a
# baseline (tests/corpus/<name>.ghidra.txt) is present, diff against it
# and exit non-zero on mismatch.
#
# Usage:
#   scripts/validate_against_objdump.sh tests/corpus/elf/m1_config.o
#   scripts/validate_against_objdump.sh tests/corpus/elf/m1_config.o \
#       tests/corpus/m1_config.ghidra.txt
#
# Newer binutils (>=2.43) silently rejects the `-M vector` flag because
# vector mnemonics are emitted unconditionally on rv64gcv targets. We
# probe for support and only pass the flag when accepted.
set -euo pipefail

if [[ $# -lt 1 ]]; then
    echo "usage: $0 <corpus.elf> [baseline.txt]" >&2
    exit 64
fi

ELF="$1"
BASELINE="${2:-}"

OBJDUMP="${OBJDUMP_BIN:-riscv64-unknown-elf-objdump}"
if ! command -v "$OBJDUMP" >/dev/null 2>&1; then
    echo "error: $OBJDUMP not on PATH; install via brew install riscv-tools" >&2
    exit 69
fi

if [[ ! -f "$ELF" ]]; then
    echo "error: $ELF not a regular file" >&2
    exit 66
fi

# Probe for -M vector support. Old binutils accepts; new (>=2.43)
# returns "unrecognized disassembler option" on stderr. Both still
# disassemble correctly without the flag for rv64gcv ELFs.
OBJDUMP_ARGS=(-d)
if "$OBJDUMP" -d -M vector "$ELF" >/dev/null 2>/tmp/.rvv_objdump_probe.$$; then
    if ! grep -q "unrecognized disassembler option" /tmp/.rvv_objdump_probe.$$; then
        OBJDUMP_ARGS+=(-M vector)
    fi
fi
rm -f /tmp/.rvv_objdump_probe.$$

LISTING="$("$OBJDUMP" "${OBJDUMP_ARGS[@]}" "$ELF" 2>/dev/null \
    | grep -v "unrecognized disassembler option" || true)"

if [[ -z "$LISTING" ]]; then
    echo "error: objdump produced no output for $ELF" >&2
    exit 1
fi

if [[ -n "$BASELINE" ]]; then
    if [[ ! -f "$BASELINE" ]]; then
        echo "error: baseline $BASELINE not found" >&2
        exit 66
    fi
    diff -u "$BASELINE" <(printf '%s\n' "$LISTING")
    exit $?
fi

printf '%s\n' "$LISTING"
