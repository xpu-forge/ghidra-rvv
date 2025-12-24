# ghidra-rvv

A Ghidra processor module for the **RISC-V Vector Extension (RVV 1.0)**,
the in-flight **RISC-V matrix extensions**, and **vendor-specific RVV
accelerator variants**.

**Status: scaffold with real RVV 1.0 stubs.** Mainline Ghidra's
`RISCV` processor module ships *partial* RVV 1.0 coverage — useful for
casual disassembly, but missing accurate `vsetvli` / `vsetivli` /
`vsetvl` semantic tracking, mask-aware operand printing, full segment
load/store coverage (`vlseg<nf>e<eew>` / `vsseg<nf>e<eew>`), indexed
loads/stores (`vluxei*` / `vloxei*` / `vsuxei*` / `vsoxei*`), and
several reduction / mask-manipulation families. This repository's
goals are:

1. **Improve / complete** RVV 1.0 disassembly where mainline is incomplete.
2. Add **matrix-extension** coverage — there is no mainline Ghidra
   support for any of the in-flight RISC-V matrix proposals (RVA Vector
   Matrix, RVM, T-Head matrix, SiFive matrix).
3. Track **vendor-specific RVV accelerator** deltas as distinct language
   variants so each implementation can be disassembled accurately.

| Variant ID                | Target                                                          | Status   |
|---------------------------|-----------------------------------------------------------------|----------|
| `RVV:LE:64:1.0`           | Ratified RVV 1.0 (improvement over mainline)                    | Stubs    |
| `RVV:LE:64:Sifive`        | SiFive Intelligence X-series (X280, X390, ...)                  | Skeleton |
| `RVV:LE:64:Andes`         | Andes V5 (AndeStar V5, NX27V, AX45MPV)                          | Skeleton |
| `RVV:LE:64:Esperanto`     | Esperanto ET-SoC-1 (1088 minion cores)                          | Skeleton |
| `RVV:LE:64:Thead`         | T-Head / Alibaba C906 / C910 — RVV **0.7.1** pre-1.0 draft      | Skeleton |
| `RVV:LE:64:Matrix`        | RISC-V matrix-extension placeholder (multiple competing specs)  | Skeleton |

## What's here

```
ghidra-rvv/
├── data/languages/                # SLEIGH module
│   ├── rvv.ldefs                  # variant registry
│   ├── rvv.pspec                  # processor spec (vector CSRs)
│   ├── rvv.cspec                  # compiler spec (placeholder ABI)
│   ├── rvv_base.sinc              # shared regs, CSRs, pcodeops
│   ├── rvv_1_0.slaspec            # RVV 1.0 with real stub instructions
│   ├── rvv_sifive.slaspec         # SiFive X-series placeholder
│   ├── rvv_andes.slaspec          # Andes V5 placeholder
│   ├── rvv_esperanto.slaspec      # Esperanto ET-SoC-1 placeholder
│   ├── rvv_thead.slaspec          # T-Head 0.7.1 placeholder
│   └── rvv_matrix.slaspec         # Matrix-extension placeholder
├── src/main/java/rvv/
│   ├── RvvAnalyzer.java           # vset* tracking + vtype/vl annotation
│   └── RvvLoader.java             # placeholder raw loader
├── docs/                          # research notes (TBD)
├── scripts/                       # helper scripts (TBD)
├── tests/                         # SLEIGH compile tests (TBD)
└── build.gradle, ghidra.gradle, settings.gradle, extension.properties
```

## Why a separate module from mainline RISC-V?

Mainline Ghidra's RVV implementation lives in
`Ghidra/Processors/RISCV/data/languages/riscv.rv64gcv.slaspec` and
is good enough for general disassembly, but it has known issues that
make analysis of real RVV-heavy code painful:

- **`vsetvli` / `vsetivli` are decoded but `vtype` is opaque** — there's
  no per-call recovery of `SEW` / `LMUL` / `VTA` / `VMA`, so subsequent
  vector ops display without their actual element width.
- **Mask handling is shallow** — `vm` bit decodes but the
  `, v0.t` mask suffix is missing on many ops, and mask-only ops
  (`vmand.mm`, `vmsbf.m`, `vfirst.m`, `vpopc.m`) are partially covered.
- **Segment loads/stores** (`vlseg<nf>e<eew>` / `vsseg<nf>e<eew>`) are
  partially covered — the `nf` field is not always broken out.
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

- **SiFive Intelligence X-series** (X280, X390) — standard RVV 1.0 plus
  custom Int8 / FP matmul / dot-product extensions (xsfvqmaccdod,
  xsfvqmaccqoq, xsfvfwmaccqqq, xsfvfnrclipxfqf).
- **Andes V5** — standard RVV 1.0 plus AndeStar V5 DSP / packed-FP16
  custom CSRs and DMA descriptors.
- **Esperanto ET-SoC-1** — 1088-core RVV "minion" accelerator with
  tensor-tile fast paths and reduced-precision (Int4 / Int8 / FP8)
  dot products.
- **T-Head / Alibaba C906 / C910** — **RVV 0.7.1**, the pre-ratification
  draft. Different `vsetvli` encoding, no fractional LMUL, no `vma` /
  `vta` bits, several opcodes renamed between 0.7.1 and 1.0. Required
  for analyzing legacy C906 / C910 firmware.
- **Tenstorrent baby-core RVV** — baby cores on Wormhole / Blackhole
  ship a small RVV implementation for control-plane scalar code;
  encoding deltas TBD.

## RISC-V matrix extensions — in flux

There is **no ratified RISC-V matrix extension** as of the time of
writing (early 2026). Multiple competing proposals exist:

- **RISC-V Vector Matrix (RVA)** — the working-group official track
- **RVM** — an alternate proposal
- **T-Head XTheadMatrix** — vendor extension shipping on C908/C910
- **SiFive matrix extension** (xsfmatmul) — vendor custom

The `RVV:LE:64:Matrix` variant and the `RvvMatLoad` / `RvvMatStore` /
`RvvMatMul` / `RvvMatConfig` pcodeops exist as a placeholder until
one (or more) of these specs lands. Per-proposal slaspecs may fork
from `rvv_matrix.slaspec` as encodings firm up.

## Building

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
```

## References

- **RVV 1.0 ratified spec**: https://github.com/riscv/riscv-v-spec
- **LLVM RISC-V backend** (RVV intrinsic definitions, vendor ext patches):
  `llvm/lib/Target/RISCV/RISCVInstrInfoV*.td`
- **T-Head OpenC910**: https://github.com/T-head-Semi/openc910
- **SiFive Intelligence X-series product brief** (X280/X390 ISA extensions)
- **Esperanto ET-SoC-1** — Hot Chips 33 presentation
- **AndesTech AndeStar V5 architecture**:
  https://www.andestech.com/en/products-solutions/andestar-v5-architecture/

## Related repositories

- [ghidra-cuda](https://github.com/cwright7101/ghidra-cuda) — NVIDIA SASS
- [ghidra-amdgpu](https://github.com/cwright7101/ghidra-amdgpu) — AMD RDNA/CDNA
- [ghidra-intelgpu](https://github.com/cwright7101/ghidra-intelgpu) — Intel Gen9–Xe2
- [ghidra-applegpu](https://github.com/cwright7101/ghidra-applegpu) — Apple AGX
- [ghidra-tpu](https://github.com/cwright7101/ghidra-tpu) — Google TPU

## License

AGPL-3.0-or-later. Copyright (c) 2026 Christopher Wright.
