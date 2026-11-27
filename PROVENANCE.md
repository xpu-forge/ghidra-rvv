<!-- Copyright 2026 Christopher Wright; SPDX-License-Identifier: AGPL-3.0-or-later -->
# Provenance

This file records how far the instruction encodings in this module have been
validated, and what a contributor must state when adding or correcting one.
For a reverse-engineering project that matters more than it does in most
codebases, both for licence hygiene and so that anyone correcting an encoding
knows what the original claim rested on.

## Validation status

This module is **not** fully validated against a reference disassembler.
Encodings marked UNVALIDATED in the README and in `docs/opcodes.csv` are
best-effort interpretations and should be treated as such.

`tests/test_ghidra_decode_validation.py` diffs this grammar's output against a
RISC-V `objdump` on the corpus in `tests/corpus/`. It needs a local Ghidra
and objdump and skips otherwise; CI does not run it. The vendor variants
(SiFive, Andes, T-Head, Esperanto, matrix) have no such check.

## Related projects

The licence notice for T-head-Semi/openc910, whose material this repository
references, is in [NOTICE.md](NOTICE.md).

## Licence

This module is AGPL-3.0-or-later; see LICENSE.

## Contributing

Anyone adding or correcting an encoding must say how they established it —
see CONTRIBUTING.md. Contributions derived from differently-licensed projects
may require an attribution notice, and in some cases cannot be accepted.
