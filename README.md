<!-- Copyright 2026 Christopher Wright; SPDX-License-Identifier: AGPL-3.0-or-later -->
# ghidra-rvv

A Ghidra processor module for the **RISC-V Vector Extension (RVV 1.0)**,
the in-flight **RISC-V matrix extensions**, and **vendor-specific RVV
accelerator variants**.

**Status: M1–M3 (RVV 1.0 configuration, arithmetic, float, memory,
mask, reduction and permute families) and M4 vendor extensions for SiFive,
Andes and T-Head are in; Esperanto and the matrix variant are still
placeholders.** `sleigh -a data/languages` reports `6 languages successfully
compiled` with zero errors. `tests/test_ghidra_decode_validation.py` diffs the
compiled RVV 1.0 grammar against a RISC-V `objdump` on the corpus in
`tests/corpus/`; its docstring records 92/92 (`m2_arith`) and 66/67
(`m3_memory`) base-mnemonic matches. That test needs a local Ghidra and
objdump, skips otherwise, and is not run in CI. The vendor variants have no
such check. Mainline Ghidra's `RISCV` processor module ships *partial*
RVV 1.0 coverage — useful for casual disassembly, but missing accurate
`vsetvli` / `vsetivli` / `vsetvl` semantic tracking, mask-aware operand
printing, full segment load/store coverage (`vlseg<nf>e<eew>` /
`vsseg<nf>e<eew>`), indexed loads/stores (`vluxei*` / `vloxei*` /
`vsuxei*` / `vsoxei*`), and several reduction / mask-manipulation
families. This repository's goals are:

1. **Improve / complete** RVV 1.0 disassembly where mainline is incomplete.
2. Add **matrix-extension** coverage — there is no mainline Ghidra
   support for any of the in-flight RISC-V matrix proposals (RVA Vector
   Matrix, RVM, T-Head matrix, SiFive matrix).
3. Track **vendor-specific RVV accelerator** deltas as distinct language
   variants so each implementation can be disassembled accurately.

| Variant ID                | Target                                                          | Status   |
|---------------------------|-----------------------------------------------------------------|----------|
| `RVV:LE:64:1.0`           | Ratified RVV 1.0 (improvement over mainline)                    | M1–M3    |
| `RVV:LE:64:Sifive`        | SiFive Intelligence X-series (X280, X390, ...)                  | RVV 1.0 + 19 SiFive vendor ops (unvalidated) |
| `RVV:LE:64:Andes`         | Andes V5 (AndeStar V5, NX27V, AX45MPV)                          | RVV 1.0 + 15 Andes vendor ops (unvalidated) |
| `RVV:LE:64:Esperanto`     | Esperanto ET-SoC-1 (1088 minion cores)                          | RVV 1.0 + vendor placeholders |
| `RVV:LE:64:Thead`         | T-Head / Alibaba C906 / C910 — RVV **0.7.1** pre-1.0 draft      | 29 XTheadVector 0.7.1 ops + 0.7.1 vset* (unvalidated) |
| `RVV:LE:64:Matrix`        | RISC-V matrix-extension placeholder (multiple competing specs)  | RVV 1.0 + matrix placeholders |

## Features

- **Six language variants** registered in `data/languages/rvv.ldefs`
  (`RVV:LE:64:{1.0,Sifive,Andes,Esperanto,Thead,Matrix}`)
- **About 550 instruction constructors** spread across topic `.sinc` files
  (`rvv_config`, `rvv_alu`, `rvv_float`, `rvv_memory`, `rvv_mask`,
  `rvv_reduction`, `rvv_misc`) plus per-variant vendor extensions
- **Accurate `vset*` decoding** — `vsetvli` / `vsetivli` / `vsetvl` all
  parse with correct `funct7=0x40` / `bit30` / `bit31` discriminators
  (the previous scaffold's `(25,31)=0x40` pattern did not compile;
  Phase 2 fixed this)
- **`RvvAnalyzer.java`** annotates each `vset*` site with the resolved
  `SEW` / `LMUL` / `VTA` / `VMA` so downstream ops display their
  active configuration as a plate comment
- **Mask-aware operand printing** — every arithmetic constructor that
  honors `vm` emits the `, v0.t` suffix when `vm=0`
- **Unit-stride, indexed, and segment loads/stores** all in
  `rvv_memory.sinc` per RVV 1.0 §7
- **Float ALU + FMA family** (`vfadd`/`vfsub`/`vfmul`/`vfdiv`/`vfmacc`/
  `vfmadd` with `.vv` and `.vf` forms)
- **Mask register manipulation** (vmand / vmnand / vmandnot / vmor /
  vmxor / vmornot / vmnor / vmxnor) plus mask scans (vmsbf / vmsif /
  vmsof / vpopc / vfirst)
- **Reductions** — integer (vredsum, vredand, vredor, vredxor,
  vredmin{u}, vredmax{u}) and float (vfredusum, vfredosum, vfredmin,
  vfredmax)
- **Slides / gather / compress** (vslideup, vslidedown, vslide1up,
  vslide1down, vrgather.{vv,vx,vi}, vcompress.vm)
- **Vendor extensions** — SiFive Intelligence (`sf.vc.*`,
  `sf.vqmacc*`, `sf.vfwmacc.4x4x4`, `sf.vfnrclip.*`) in `rvv_sifive.sinc`,
  AndeStar V5 (`nds.*`, plus `an.vfaddh` / `an.vfmulh`) in
  `rvv_andes.sinc`, and XTheadVector 0.7.1 (`th.*`) in `rvv_thead.sinc`.
  Esperanto (`et.vqdot`, `et.vbcast`) is still a placeholder.
- **Matrix-extension placeholders** — `mcfg`, `mmul.tile`,
  `mtload.tile`, `mtstore.tile` routed through the
  `RvvMatConfig` / `RvvMatMul` / `RvvMatLoad` / `RvvMatStore` pcodeops
- **Pytest suite** with 30 tests covering SLEIGH compilation, opcode
  CSV well-formedness, synthetic-encoding decode coverage, and objdump
  comparisons on the assembled corpus (the objdump and Ghidra-headless
  tests skip when those tools are absent)
- **Python coverage tooling** — `scripts/decode_coverage.py` and
  `scripts/opcode_frequency.py` walk ELF `.text` sections (or raw
  blobs) at 4-byte boundaries

## Installation

Requires Java 21+ and Gradle 8.5+.

```bash
export GHIDRA_INSTALL_DIR=/path/to/ghidra_12.0.4_PUBLIC
gradle buildExtension
```

This produces `dist/ghidra_<version>_ghidra-rvv.zip`. Install via
**File → Install Extensions** in Ghidra.

### Verify SLEIGH compilation

```bash
$GHIDRA_INSTALL_DIR/support/sleigh -a data/languages
# expected: "6 languages successfully compiled"
```

### Reference disassembler (oracle)

macOS:

```bash
brew tap riscv-software-src/riscv
brew install riscv-tools     # pulls riscv-gnu-toolchain + riscv-isa-sim + riscv-pk
```

Linux / Debian: `apt install gcc-riscv64-unknown-elf`.

Then:

```bash
riscv64-unknown-elf-objdump -d -M vector <elf-file>
spike --isa=rv64gcv <elf-file>     # behavioural oracle
```

## Layout

```
ghidra-rvv/
├── data/languages/
│   ├── rvv.ldefs                 # six-variant language registry
│   ├── rvv.pspec                 # processor spec (vector CSRs)
│   ├── rvv.cspec                 # compiler spec (placeholder ABI)
│   ├── rvv_base.sinc             # registers, CSRs, tokens, attach tables, maskSuf, pcodeops
│   ├── rvv_config.sinc           # vsetvli / vsetivli / vsetvl
│   ├── rvv_alu.sinc              # integer vadd/vsub/vmul/vmacc/vmv (M1)
│   ├── rvv_float.sinc            # vfadd/vfsub/vfmul/vfdiv/vfmacc/vfmadd
│   ├── rvv_memory.sinc           # vle/vse + indexed + segment
│   ├── rvv_mask.sinc             # vmand/vmnand/.../vmsbf/vmsif/vmsof/vpopc/vfirst
│   ├── rvv_reduction.sinc        # vredsum/.../vfredmax
│   ├── rvv_misc.sinc             # slides / gather / compress
│   ├── rvv_sifive.sinc           # SiFive Intelligence vendor ops
│   ├── rvv_andes.sinc            # AndeStar V5 vendor ops
│   ├── rvv_thead.sinc            # XTheadVector 0.7.1 vendor ops
│   ├── rvv_1_0.slaspec           # vanilla RVV 1.0 (@includes every topic file)
│   ├── rvv_sifive.slaspec        # RVV 1.0 + SiFive Intelligence ops
│   ├── rvv_andes.slaspec         # RVV 1.0 + Andes ops
│   ├── rvv_esperanto.slaspec     # RVV 1.0 + ET-SoC-1 placeholders
│   ├── rvv_thead.slaspec         # RVV 0.7.1 subset + XTheadVector ops
│   └── rvv_matrix.slaspec        # RVV 1.0 + matrix-extension placeholders
├── src/main/java/rvv/
│   └── RvvAnalyzer.java          # vset* tracking → SEW/LMUL/VTA/VMA plate comments
├── scripts/
│   ├── DumpUnknown.java
│   ├── AnalyzeRvv.java
│   ├── DecompToFile.java
│   ├── PrintDisassembly.java
│   ├── DecompileTest.java
│   ├── DisassembleAll.java
│   ├── DisassembleEntry.java
│   ├── decode_coverage.py
│   ├── opcode_frequency.py
│   ├── validate_sleigh.sh
│   ├── ci_test.sh
│   ├── validate_against_objdump.sh  # objdump oracle wrapper
│   ├── dump_ghidra_disasm.sh        # headless Ghidra listing dump
│   └── generate_sbom.py
├── tests/
│   ├── conftest.py
│   ├── test_sleigh_compile.py
│   ├── test_decode_coverage.py
│   ├── test_objdump_validation.py       # weak form: corpus vs objdump only
│   ├── test_ghidra_decode_validation.py # strong form: grammar vs objdump
│   └── corpus/                          # .s sources and assembled .o objects
├── docs/
│   ├── ENCODING.md               # bit-layout reference
│   ├── opcodes.csv               # machine-readable opcode table
│   ├── REFERENCES.md             # all sources cited
│   ├── RISK_ASSESSMENT.md
│   ├── STIG_CHECKLIST.md
│   └── SUPPLY_CHAIN.md
├── PLAN.md                       # M1 → M5 milestone roadmap
├── PROVENANCE.md                 # validation status
├── DEVELOPMENT.md
├── README.md (this file)
├── build.gradle, ghidra.gradle, settings.gradle, extension.properties
└── LICENSE
```

## Iteration playbook

```
1. Find unknown bytes: run `riscv64-unknown-elf-objdump -d -M vector`
   on the same bytes to get the canonical mnemonic / operands.
2. Match encoding from docs/opcodes.csv and docs/ENCODING.md.
3. Add the constructor to the appropriate topic .sinc file.
4. Update docs/opcodes.csv with the new entry.
5. Recompile: $GHIDRA_INSTALL_DIR/support/sleigh -a data/languages
6. Run DumpUnknown.java headless to confirm the UNKNOWN count dropped.
7. Add the binary to tests/corpus/ for regression.
```

## Why a separate module from mainline RISC-V?

Mainline Ghidra's RVV implementation lives in
`Ghidra/Processors/RISCV/data/languages/riscv.rv64gcv.slaspec` and is
good enough for general disassembly, but it has known issues that
make analysis of real RVV-heavy code painful:

- **`vsetvli` / `vsetivli` are decoded but `vtype` is opaque** — no
  per-call recovery of `SEW` / `LMUL` / `VTA` / `VMA`, so subsequent
  vector ops display without their actual element width.
- **Mask handling is shallow** — `vm` bit decodes but the `, v0.t`
  mask suffix is missing on many ops, and mask-only ops (`vmand.mm`,
  `vmsbf.m`, `vfirst.m`, `vpopc.m`) are partially covered.
- **Segment loads/stores** (`vlseg<nf>e<eew>` / `vsseg<nf>e<eew>`)
  are partially covered — the `nf` field is not always broken out.
- **Indexed loads/stores** (ordered vs unordered) are not always
  distinguished from strided loads.
- **No matrix-extension hooks**, since no matrix spec is ratified yet.

This module is meant to live alongside mainline RISC-V — users
disassemble RV64GC code with the mainline module, and switch the
language to one of the `RVV:LE:64:*` variants when they need accurate
vector / matrix coverage.

## Vendor accelerator variants

The vendor variants exist because each ships a slightly different
flavor of "RVV":

- **SiFive Intelligence X-series** (X280, X390) — standard RVV 1.0
  plus custom Int8 / FP matmul / dot-product extensions
  (xsfvqmaccdod, xsfvqmaccqoq, xsfvfwmaccqqq, xsfvfnrclipxfqf).
- **Andes V5** — standard RVV 1.0 plus AndeStar V5 DSP / packed-FP16
  custom CSRs and DMA descriptors.
- **Esperanto ET-SoC-1** — 1088-core RVV "minion" accelerator with
  tensor-tile fast paths and reduced-precision (Int4 / Int8 / FP8)
  dot products.
- **T-Head / Alibaba C906 / C910** — **RVV 0.7.1**, the
  pre-ratification draft. Different `vsetvli` encoding, no fractional
  LMUL, no `vma` / `vta` bits, several opcodes renamed between 0.7.1
  and 1.0. Required for analysing legacy C906 / C910 firmware.

## RISC-V matrix extensions — in flux

There is **no ratified RISC-V matrix extension** as of the time of
writing (early 2026). Multiple competing proposals exist:

- **RISC-V Vector Matrix (RVA)** — the working-group official track
- **RVM** — an alternate proposal
- **T-Head XTheadMatrix** — vendor extension shipping on C908 / C910
- **SiFive matrix extension** (xsfmatmul) — vendor custom

The `RVV:LE:64:Matrix` variant and the `RvvMatLoad` / `RvvMatStore` /
`RvvMatMul` / `RvvMatConfig` pcodeops exist as a placeholder until one
(or more) of these specs lands. Per-proposal slaspecs may fork from
`rvv_matrix.slaspec` as encodings firm up.

## References

- **RVV 1.0 ratified spec**: https://github.com/riscv/riscv-v-spec
- **LLVM RISC-V backend** (RVV intrinsic definitions, vendor ext patches):
  `llvm/lib/Target/RISCV/RISCVInstrInfoV*.td`
- **T-Head OpenC910**: https://github.com/T-head-Semi/openc910
- **SiFive Intelligence X-series product brief** (X280/X390 ISA extensions)
- **Esperanto ET-SoC-1** — Hot Chips 33 presentation
- **AndesTech AndeStar V5 architecture**:
  https://www.andestech.com/en/products-solutions/andestar-v5-architecture/

See `docs/REFERENCES.md` for the complete bibliography.

## Related repositories

- [ghidra-cuda](https://github.com/xpu-forge/ghidra-cuda) — NVIDIA SASS
- [ghidra-amdgpu](https://github.com/xpu-forge/ghidra-amdgpu) — AMD RDNA/CDNA
- [ghidra-intelgpu](https://github.com/xpu-forge/ghidra-intelgpu) — Intel Gen9–Xe2
- [ghidra-applegpu](https://github.com/xpu-forge/ghidra-applegpu) — Apple AGX
- [ghidra-tpu](https://github.com/xpu-forge/ghidra-tpu) — Google TPU

## Licence

AGPL-3.0-or-later. Copyright (c) 2026 Christopher Wright.

Third-party licence notices are in [NOTICE.md](NOTICE.md).

Free for academic, personal, and open-source use: use it, modify it, and
redistribute it, provided you release your changes under the same licence.
This includes running it as a network service — the AGPL's section 13 applies.

If you cannot or do not wish to comply with the AGPL — for example, to use
this module inside a proprietary product — a separate commercial licence is
available. Contact the copyright holder at cwright7101@gmail.com or via
https://github.com/cwright7101.

Contributions are welcome; see [CONTRIBUTING.md](CONTRIBUTING.md). Note that
contributors are asked to grant an additional licensing right so that the
commercial option above can continue to be offered.
