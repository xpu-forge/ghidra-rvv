#!/usr/bin/env python3
"""Analyze opcode frequency distribution across RISC-V binaries.

For each file in the directory (default tests/corpus), walks the
.text section(s) of an ELF or the raw bytes of a non-ELF blob at 4-byte
boundaries and counts occurrences of each major opcode (bits [6:0]).

Usage:
    python3 opcode_frequency.py [tests/corpus/]
    python3 opcode_frequency.py --csv
    python3 opcode_frequency.py --top 30
"""

import argparse
import csv
import os
import struct
import sys
from collections import Counter

ELF_MAGIC = b"\x7fELF"
EM_RISCV = 243

MAJOR_OPCODE_NAMES = {
    0x07: "LOAD-FP (vle/vse-load class)",
    0x27: "STORE-FP (vse-store class)",
    0x57: "OP-V (vector arithmetic / config)",
    0x03: "LOAD (scalar)",
    0x23: "STORE (scalar)",
    0x13: "OP-IMM",
    0x33: "OP",
    0x63: "BRANCH",
    0x67: "JALR",
    0x6F: "JAL",
    0x73: "SYSTEM",
}


def load_opcode_names(project_dir):
    """Return {(opc,funct3,funct6): mnemonic} from docs/opcodes.csv."""
    names = {}
    csv_path = os.path.join(project_dir, "docs", "opcodes.csv")
    if not os.path.exists(csv_path):
        return names
    with open(csv_path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                opc = int(row["opcode_hex"], 16)
            except (ValueError, KeyError):
                continue
            f3 = row.get("funct3", "-").strip()
            f6 = row.get("funct6", "-").strip()
            names[(opc, f3, f6)] = row.get("mnemonic", "?")
    return names


def parse_elf_text_sections(data):
    if len(data) < 64 or data[:4] != ELF_MAGIC:
        return
    if data[4] != 2:
        return
    if struct.unpack_from("<H", data, 18)[0] != EM_RISCV:
        return
    e_shoff = struct.unpack_from("<Q", data, 40)[0]
    e_shentsize = struct.unpack_from("<H", data, 58)[0]
    e_shnum = struct.unpack_from("<H", data, 60)[0]
    e_shstrndx = struct.unpack_from("<H", data, 62)[0]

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
        if sh_type != 1:
            continue
        end = strtab.find(b"\x00", sh_name_off)
        name = (
            strtab[sh_name_off:end].decode("ascii", errors="replace")
            if end > sh_name_off
            else ""
        )
        if name.startswith(".text"):
            yield sh_off, sh_size


def walk_opcodes(data, off, size):
    pos = 0
    while pos + 4 <= size:
        word = struct.unpack_from("<I", data, off + pos)[0]
        yield word
        pos += 4


def main():
    parser = argparse.ArgumentParser(
        description="Analyze RVV/RISC-V opcode frequency."
    )
    parser.add_argument(
        "directory", nargs="?", default="tests/corpus", help="Directory of binaries"
    )
    parser.add_argument("--csv", action="store_true", help="Output as CSV")
    parser.add_argument(
        "--top", type=int, default=20, help="Show top N opcodes (default 20)"
    )
    args = parser.parse_args()

    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.dirname(script_dir)
    opcode_names = load_opcode_names(project_dir)

    search_dir = args.directory
    if not os.path.isabs(search_dir):
        search_dir = os.path.join(project_dir, search_dir)
    if not os.path.isdir(search_dir):
        print(f"Error: directory not found: {search_dir}", file=sys.stderr)
        sys.exit(1)

    files = sorted(
        f
        for f in os.listdir(search_dir)
        if not f.startswith(".")
        and os.path.isfile(os.path.join(search_dir, f))
    )
    if not files:
        print(f"No files found in {search_dir}", file=sys.stderr)
        sys.exit(1)

    overall = Counter()
    file_count = 0
    for fname in files:
        path = os.path.join(search_dir, fname)
        try:
            with open(path, "rb") as f:
                data = f.read()
        except OSError:
            continue

        spans = list(parse_elf_text_sections(data)) if data.startswith(ELF_MAGIC) else [(0, len(data))]
        if not spans:
            continue
        file_count += 1
        for off, size in spans:
            for word in walk_opcodes(data, off, size):
                overall[word & 0x7F] += 1

    total = sum(overall.values())

    if args.csv:
        writer = csv.writer(sys.stdout)
        writer.writerow(["opcode_hex", "name", "count", "percentage"])
        for opc, count in overall.most_common():
            pct = 100.0 * count / total if total else 0
            writer.writerow(
                [
                    f"0x{opc:02X}",
                    MAJOR_OPCODE_NAMES.get(opc, "?"),
                    count,
                    f"{pct:.2f}",
                ]
            )
        return

    print("Opcode Frequency Report")
    print(f"  Files analyzed: {file_count}")
    print(f"  Total 32-bit words: {total}")
    print(f"  Unique major opcodes: {len(overall)}")
    print()
    print(f"Top {args.top} opcodes:")
    print(f"  {'Opcode':<8s} {'Name':<35s} {'Count':>8s} {'Pct':>7s}")
    print("  " + "-" * 60)
    for opc, count in overall.most_common(args.top):
        pct = 100.0 * count / total if total else 0
        name = MAJOR_OPCODE_NAMES.get(opc, "?")
        print(f"  0x{opc:02X}     {name:<35s} {count:>8d} {pct:>6.1f}%")


if __name__ == "__main__":
    main()
