"""Smoke tests for the decode_coverage helper script."""

import csv
import os
import struct
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import decode_coverage  # noqa: E402


def test_opcode_table_loads(opcodes_csv):
    fingerprints, by_opcode_only = decode_coverage.load_opcode_table(str(opcodes_csv))
    assert fingerprints, "Opcode fingerprint set should not be empty"
    # The three main RVV families must appear.
    assert 0x57 in by_opcode_only, "OP-V (0x57) should be a known opcode"
    assert 0x07 in by_opcode_only, "LOAD-FP (0x07) should be a known opcode"
    assert 0x27 in by_opcode_only, "STORE-FP (0x27) should be a known opcode"


def test_opcode_csv_well_formed(opcodes_csv):
    with open(opcodes_csv, newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    assert len(rows) >= 50, "Opcode CSV should have at least 50 entries after M1"
    required = {"opcode_hex", "funct3", "funct6", "mnemonic", "category", "source"}
    assert required.issubset(reader.fieldnames or [])


def test_known_vadd_vv_word_decodes(opcodes_csv):
    """A hand-built vadd.vv encoding must be decoded by the lookup helper."""
    fingerprints, by_opcode_only = decode_coverage.load_opcode_table(str(opcodes_csv))
    # vadd.vv v8, v12, v16:
    #   opcode=0x57 funct3=0 funct6=0x00 vm=1 vs2=v12(0x0C) vs1=v16(0x10) vd=v8(0x08)
    # word = funct6<<26 | vm<<25 | vs2<<20 | vs1<<15 | funct3<<12 | vd<<7 | opcode
    word = (0x00 << 26) | (1 << 25) | (0x0C << 20) | (0x10 << 15) | (0 << 12) | (0x08 << 7) | 0x57
    assert decode_coverage.is_decoded(word, fingerprints, by_opcode_only)


def test_known_vsetvli_decodes(opcodes_csv):
    """vsetvli rd=x10, rs1=x11, zimm11=arbitrary should be decoded.

    funct3=7, bit31=0 -> vsetvli.
    """
    fingerprints, by_opcode_only = decode_coverage.load_opcode_table(str(opcodes_csv))
    # zimm11 in [30:20]; we use 0x10F as an arbitrary vtype immediate.
    zimm11 = 0x10F
    word = (0 << 31) | (zimm11 << 20) | (0x0B << 15) | (7 << 12) | (0x0A << 7) | 0x57
    assert decode_coverage.is_decoded(word, fingerprints, by_opcode_only)


def test_unknown_word_not_decoded(opcodes_csv):
    """A scalar-add encoding (opcode=0x33) must not match RVV table."""
    fingerprints, by_opcode_only = decode_coverage.load_opcode_table(str(opcodes_csv))
    word = (0 << 25) | (1 << 20) | (2 << 15) | (0 << 12) | (3 << 7) | 0x33  # add x3,x2,x1
    assert not decode_coverage.is_decoded(word, fingerprints, by_opcode_only)


def test_raw_corpus_analysis(tmp_path, opcodes_csv):
    """Smoke-test analyze_file() on a synthetic raw blob of vadd.vv words."""
    fingerprints, by_opcode_only = decode_coverage.load_opcode_table(str(opcodes_csv))
    word = (0x00 << 26) | (1 << 25) | (0x0C << 20) | (0x10 << 15) | (0 << 12) | (0x08 << 7) | 0x57
    blob = struct.pack("<I", word) * 10
    f = tmp_path / "synthetic.bin"
    f.write_bytes(blob)
    result = decode_coverage.analyze_file(str(f), fingerprints, by_opcode_only)
    assert result is not None
    name, total, decoded, unknown = result
    assert total == 10
    assert decoded == 10, "All 10 synthetic vadd.vv words must decode"
