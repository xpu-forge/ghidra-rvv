#!/usr/bin/env python3
"""Track decode coverage of RVV instructions in RISC-V ELF or raw binaries.

Walks `.text` sections (for ELF) or the entire file (for raw blobs) at
4-byte instruction boundaries and reports what percentage of 32-bit words
match a known RVV opcode/funct3/funct6 entry from docs/opcodes.csv.

Usage:
    python3 decode_coverage.py [tests/corpus/]
    python3 decode_coverage.py --csv-output
"""

import argparse
import csv
import os
import struct
import sys

ELF_MAGIC = b"\x7fELF"
EM_RISCV = 243

# Bit-field extractors for a 32-bit RVV instruction (little-endian).
def _opcode(word):
    return word & 0x7F


def _funct3(word):
    return (word >> 12) & 0x7


def _funct6(word):
    return (word >> 26) & 0x3F


def _funct7(word):
    return (word >> 25) & 0x7F


def load_opcode_table(csv_path):
    """Return a set of decodable opcode-fingerprint strings.

    A fingerprint is "opcode_hex|funct3|funct6"; rows with '-' for
    funct3 or funct6 use the placeholder '*' which matches anything in
    that slot.
    """
    fingerprints = set()
    by_opcode_only = set()
    if not os.path.exists(csv_path):
        return fingerprints, by_opcode_only

    with open(csv_path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                opc = int(row["opcode_hex"], 16)
            except (ValueError, KeyError):
                continue
            f3 = row.get("funct3", "-").strip()
            f6 = row.get("funct6", "-").strip()
            by_opcode_only.add(opc)
            fingerprints.add(f"{opc:#04x}|{f3}|{f6}")
    return fingerprints, by_opcode_only


def is_decoded(word, fingerprints, by_opcode_only):
    """Return True if `word` matches a known fingerprint."""
    opc = _opcode(word)
    if opc not in by_opcode_only:
        return False
    f3 = _funct3(word)
    f6 = _funct6(word)
    # Exact match wins.
    if f"{opc:#04x}|{f3}|{f6:#04x}" in fingerprints:
        return True
    # Wildcard funct6.
    if f"{opc:#04x}|{f3}|-" in fingerprints:
        return True
    # Wildcard funct3 too (load/store wildcards).
    if f"{opc:#04x}|-|-" in fingerprints:
        return True
    return False


def parse_elf_text_sections(data):
    """Yield (name, offset, size) tuples for .text sections in an ELF."""
    if len(data) < 64 or data[:4] != ELF_MAGIC:
        return
    if data[4] != 2:  # ELF64 only for now
        return
    if struct.unpack_from("<H", data, 18)[0] != EM_RISCV:
        return
    e_shoff = struct.unpack_from("<Q", data, 40)[0]
    e_shentsize = struct.unpack_from("<H", data, 58)[0]
    e_shnum = struct.unpack_from("<H", data, 60)[0]
    e_shstrndx = struct.unpack_from("<H", data, 62)[0]
    if e_shoff == 0 or e_shnum == 0 or e_shentsize < 64:
        return

    sections = []
    for i in range(e_shnum):
        off = e_shoff + i * e_shentsize
        if off + 64 > len(data):
            break
        sh_name_off = struct.unpack_from("<I", data, off)[0]
        sh_type = struct.unpack_from("<I", data, off + 4)[0]
        sh_offset = struct.unpack_from("<Q", data, off + 24)[0]
        sh_size = struct.unpack_from("<Q", data, off + 32)[0]
        sections.append((sh_name_off, sh_type, sh_offset, sh_size))

    if e_shstrndx >= len(sections):
        return
    _, _, str_off, str_size = sections[e_shstrndx]
    strtab = data[str_off : str_off + str_size]

    for sh_name_off, sh_type, sh_off, sh_size in sections:
        if sh_type != 1:  # SHT_PROGBITS
            continue
        end = strtab.find(b"\x00", sh_name_off)
        name = (
            strtab[sh_name_off:end].decode("ascii", errors="replace")
            if end > sh_name_off
            else ""
        )
        if name.startswith(".text"):
            yield name, sh_off, sh_size


def analyze_file(filepath, fingerprints, by_opcode_only):
    try:
        with open(filepath, "rb") as f:
            data = f.read()
    except OSError:
        return None

    spans = []
    if data.startswith(ELF_MAGIC):
        for name, off, size in parse_elf_text_sections(data):
            spans.append((name, off, size))
    if not spans:
        spans.append(("raw", 0, len(data)))

    total = 0
    decoded = 0
    unknown = set()

    for name, off, size in spans:
        pos = 0
        while pos + 4 <= size:
            word = struct.unpack_from("<I", data, off + pos)[0]
            total += 1
            if is_decoded(word, fingerprints, by_opcode_only):
                decoded += 1
            else:
                unknown.add(word & 0x7F)
            pos += 4

    return (os.path.basename(filepath), total, decoded, unknown)


def main():
    parser = argparse.ArgumentParser(
        description="Track decode coverage of RVV instructions in RISC-V binaries."
    )
    parser.add_argument(
        "directory",
        nargs="?",
        default="tests/corpus",
        help="Directory containing binaries (default: tests/corpus)",
    )
    parser.add_argument(
        "--csv-output", action="store_true", help="Output results as CSV"
    )
    parser.add_argument(
        "--opcodes", default=None, help="Path to opcodes.csv (default: docs/opcodes.csv)"
    )
    args = parser.parse_args()

    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.dirname(script_dir)
    opcodes_path = args.opcodes or os.path.join(project_dir, "docs", "opcodes.csv")
    fingerprints, by_opcode_only = load_opcode_table(opcodes_path)
    if not fingerprints:
        print(f"Warning: No opcodes loaded from {opcodes_path}", file=sys.stderr)

    search_dir = args.directory
    if not os.path.isabs(search_dir):
        search_dir = os.path.join(project_dir, search_dir)

    if not os.path.isdir(search_dir):
        print(f"Error: directory not found: {search_dir}", file=sys.stderr)
        sys.exit(1)

    files = sorted(
        f
        for f in os.listdir(search_dir)
        if not f.startswith(".") and os.path.isfile(os.path.join(search_dir, f))
    )
    if not files:
        print(f"No files found in {search_dir}", file=sys.stderr)
        sys.exit(1)

    grand_total = 0
    grand_decoded = 0
    results = []
    for fname in files:
        result = analyze_file(
            os.path.join(search_dir, fname), fingerprints, by_opcode_only
        )
        if result is None:
            continue
        name, total, decoded, unknown = result
        if total == 0:
            continue
        rate = 100.0 * decoded / total
        results.append((name, total, decoded, rate, unknown))
        grand_total += total
        grand_decoded += decoded

    if args.csv_output:
        writer = csv.writer(sys.stdout)
        writer.writerow(["file", "total", "decoded", "unknown", "decode_rate_pct"])
        for name, total, decoded, rate, unknown in results:
            writer.writerow([name, total, decoded, total - decoded, f"{rate:.1f}"])
        if grand_total > 0:
            writer.writerow(
                [
                    "TOTAL",
                    grand_total,
                    grand_decoded,
                    grand_total - grand_decoded,
                    f"{100.0 * grand_decoded / grand_total:.1f}",
                ]
            )
        return

    print("Decode Coverage Report")
    print(f"Opcodes table: {len(fingerprints)} entries from {opcodes_path}")
    print("=" * 72)
    print(f"{'File':<40s} {'Total':>6s} {'Known':>6s} {'Unk':>5s} {'Rate':>7s}")
    print("-" * 72)
    for name, total, decoded, rate, unknown in results:
        unk = total - decoded
        print(f"{name:<40s} {total:>6d} {decoded:>6d} {unk:>5d} {rate:>6.1f}%")
    print("=" * 72)
    if grand_total > 0:
        grand_rate = 100.0 * grand_decoded / grand_total
        grand_unk = grand_total - grand_decoded
        print(
            f"{'OVERALL':<40s} {grand_total:>6d} {grand_decoded:>6d} {grand_unk:>5d} {grand_rate:>6.1f}%"
        )

    all_unknown = set()
    for *_, unknown in results:
        all_unknown |= unknown
    if all_unknown:
        print(
            "\nUnknown opcodes encountered: "
            + ", ".join(f"0x{o:02X}" for o in sorted(all_unknown))
        )


if __name__ == "__main__":
    main()
