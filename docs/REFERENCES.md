# References

## RISC-V Vector Extension (RVV 1.0)

- **RVV 1.0 ratified specification** — https://github.com/riscv/riscv-v-spec
- **RISC-V Unprivileged ISA Manual (Volume I)** — Vector Extension chapter
- **LLVM RISC-V backend** — `llvm/lib/Target/RISCV/RISCVInstrInfoV.td`,
  `RISCVInstrInfoVPseudos.td`, `RISCVInstrInfoVSDPatterns.td`
- **riscv-isa-sim (`spike`)** — https://github.com/riscv-software-src/riscv-isa-sim
  Reference simulator implementing the V extension; the
  `spike --isa=rv64gcv` mode is the de-facto behavioural oracle.
- **riscv-gnu-toolchain** — https://github.com/riscv-collab/riscv-gnu-toolchain
  Provides `riscv64-unknown-elf-objdump -M vector` as the canonical
  disassembler oracle. macOS install:
  `brew tap riscv-software-src/riscv && brew install riscv-tools`.

## RVV vendor variants

### SiFive Intelligence (X280, X390)
- SiFive Intelligence Software Development Guide
- SiFive Intelligence X280 product brief
- SiFive Intelligence X390 product brief
- Vendor LLVM patches (xsfvqmaccdod / xsfvqmaccqoq / xsfvfwmaccqqq /
  xsfvfnrclipxfqf intrinsic definitions)

### Andes V5 (NX27V, AX45MPV)
- AndeStar V5 architecture overview —
  https://www.andestech.com/en/products-solutions/andestar-v5-architecture/
- Andes NX27V product brief
- AndeStar V5 DSP and packed-FP16 extension docs

### Esperanto ET-SoC-1
- "Esperanto ET-SoC-1: A 1088-Core RISC-V AI Accelerator" — Hot Chips 33
  (2021). Architectural overview of the minion-core mesh.
- Esperanto SDK documentation (limited public release).

### T-Head / Alibaba C906 / C910 (RVV 0.7.1)
- OpenC906 source — https://github.com/T-head-Semi/openc906
- OpenC910 source — https://github.com/T-head-Semi/openc910
- LLVM XTheadVector backend patches (XTheadVdot / XTheadVfp /
  XTheadMatrix intrinsic definitions)
- T-Head XuanTie ISA extension manual

## RISC-V matrix extension proposals (in flux as of 2026)

- **RISC-V Vector Matrix (RVA track)** — working-group proposal,
  RISC-V International matrix-extension SIG
- **RVM** — alternate matrix proposal
- **T-Head XTheadMatrix** — vendor extension shipping on C908 / C910
- **SiFive matrix extension (xsfmatmul)** — vendor-custom

## Reference disassembler

```bash
riscv64-unknown-elf-objdump -d -M vector <elf>
```

This is the M1 oracle: every RVV instruction this module decodes is
cross-checked against the `objdump` mnemonic and operand fields. The
`-M vector` flag instructs objdump to use V-extension-aware decoding.

## Related Ghidra processor modules

- Mainline Ghidra `RISCV` processor module — provides RV32 / RV64
  baseline and partial RVV 1.0 coverage. This module is meant to layer
  on top: analyse RV64GC code with mainline, then switch language to
  one of the `RVV:LE:64:*` variants when accurate vector / matrix
  decoding is needed.

## Companion Ghidra projects

- [ghidra-cuda](https://github.com/cwright7101/ghidra-cuda) — NVIDIA SASS
- [ghidra-amdgpu](https://github.com/cwright7101/ghidra-amdgpu) — AMD RDNA / CDNA
- [ghidra-intelgpu](https://github.com/cwright7101/ghidra-intelgpu) — Intel Gen9–Xe2
- [ghidra-applegpu](https://github.com/cwright7101/ghidra-applegpu) — Apple AGX
- [ghidra-tpu](https://github.com/cwright7101/ghidra-tpu) — Google TPU
