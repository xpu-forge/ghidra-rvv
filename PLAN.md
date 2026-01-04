# ghidra-rvv implementation plan

## Status

**Phase 2 (template upgrade + M1) complete.**

The repository now mirrors the structure of the sibling `ghidra-*`
accelerator modules (ghidra-intelgpu, ghidra-cuda, ghidra-amdgpu): per-topic
SLEIGH `.sinc` files, full `docs/` (ENCODING / opcodes.csv / REFERENCES /
RISK / STIG / SUPPLY), Ghidra analysis scripts, Python coverage tooling,
and a pytest suite that gates `sleigh -a` compilation.

`sleigh -a data/languages` reports `6 languages successfully compiled`.

## Reference oracle

- **Disassembler**: `riscv64-unknown-elf-objdump -d -M vector <elf>`
  (install on macOS via `brew tap riscv-software-src/riscv && brew install
  riscv-tools` — riscv-gnu-toolchain + riscv-isa-sim).
- **Behavioural oracle**: `spike --isa=rv64gcv` (riscv-isa-sim).
- **Encoding source of truth**: RVV 1.0 ratified spec
  (`github.com/riscv/riscv-v-spec`) cross-checked against LLVM's
  `llvm/lib/Target/RISCV/RISCVInstrInfoV.td`.
- **Test corpus**: TODO. Initial M1 only tests synthetic encodings; M2
  introduces real RVV ELF artefacts compiled with the gnu / clang
  toolchain.

## Milestones

### M1 — RVV 1.0 configuration + basic ALU + simple memory  *COMPLETE*

Constructors added (split across topic `.sinc` files):

| Topic | Constructors | Source |
| --- | --- | --- |
| `rvv_config.sinc`     | 3   | vsetvli / vsetivli / vsetvl |
| `rvv_alu.sinc`        | 16  | vadd / vsub / vrsub / vmul / vmacc / vmv (.vv/.vx/.vi) |
| `rvv_float.sinc`      | 14  | vfadd/vfsub/vfmul/vfdiv/vfmacc/vfmadd (.vv/.vf) |
| `rvv_memory.sinc`     | 22  | vle{8,16,32,64}.v, vse{8,16,32,64}.v, vluxei/vloxei/vsuxei/vsoxei, vlseg/vsseg (nf=1..7) |
| `rvv_mask.sinc`       | 13  | vmand / vmnand / vmor / vmxor / vmornot / vmandnot / vmnor / vmxnor / vmsbf / vmsif / vmsof / vpopc / vfirst |
| `rvv_reduction.sinc`  | 12  | vredsum / vredand / vredor / vredxor / vredmin{u} / vredmax{u} / vfredusum / vfredosum / vfredmin / vfredmax |
| `rvv_misc.sinc`       | 11  | vslideup / vslidedown / vslide1up / vslide1down / vrgather / vcompress |
| Vendor placeholders   | 8   | sf.vqmacc{dod,qoq}, sf.vfwmaccqqq, an.vfaddh, an.vfmulh, et.vqdot, et.vbcast, th.vmaqa |
| Matrix placeholders   | 4   | mcfg / mmul.tile / mtload.tile / mtstore.tile |

**Validation**: 8/8 pytest cases pass; `sleigh -a` returns 0 across all
six variants.

### M2 — Per-EEW segment / strided / whole-register memory ops

- Per-`nf`, per-EEW segment loads/stores (`vlseg2e8.v` ... `vlseg8e64.v`)
- Strided loads/stores (`vlse{eew}.v`, `vsse{eew}.v`, mop=10)
- Whole-register move and load (`vmv1r.v` ... `vmv8r.v`, `vl1re8.v` ...)
- Mask loads/stores (`vlm.v`, `vsm.v`)
- Fault-only-first (`vle{eew}ff.v`)
- Per-EEW indexed forms (`vluxei8.v` ... `vsoxei64.v`)
- Estimated additional constructors: ~120
- Sources: RVV 1.0 §7 (all subsections), LLVM RISCVInstrInfoV.td
- Test corpus: clang RVV intrinsic snippets compiled to RVV 1.0 ELF
- Blockers: none

### M3 — Vector integer extension (widening / narrowing / saturating / fixed-point)

- Widening adds/subtracts (`vwaddu`, `vwadd`, `vwsubu`, `vwsub`,
  `vwaddu.w`, `vwadd.w`)
- Widening multiplies (`vwmulu`, `vwmulsu`, `vwmul`, `vwmaccu`,
  `vwmacc`, `vwmaccsu`, `vwmaccus`)
- Narrowing right shifts (`vnsrl`, `vnsra`, `vnclipu`, `vnclip`)
- Saturating add/sub (`vsadd`, `vsaddu`, `vssub`, `vssubu`)
- Averaging (`vaadd`, `vaaddu`, `vasub`, `vasubu`)
- Estimated additional constructors: ~80
- Sources: RVV 1.0 §11.2 / §11.3 / §11.5 / §11.7 / §11.11 / §11.12
- Blockers: none

### M4 — Vendor variant validation

Replace the placeholder vendor opcodes with validated encodings:

- **SiFive Intelligence** (X280 / X390): xsfvqmaccdod / xsfvqmaccqoq /
  xsfvfwmaccqqq / xsfvfnrclipxfqf — sources: SiFive Intelligence SDG,
  LLVM SiFive vendor patches.
- **Andes V5**: AndeStar V5 packed-FP16 and DSP intrinsics — sources:
  Andes vendor toolchain LLVM patches.
- **Esperanto ET-SoC-1**: Int4/Int8/FP8 tensor dot-products and
  minion-mesh primitives — sources: Esperanto SDK docs (limited
  public release).
- **T-Head**: XTheadVector / XTheadVdot / XTheadVfp / XTheadMatrix —
  sources: T-Head OpenC910 verilog + LLVM XTheadVector patches.
- Estimated additional constructors: ~60
- Blockers: vendor doc access for Esperanto and the X-series-specific
  funct6 reservations.

### M5 — 100% disasm + decompile-correct on real binaries

- Mainline RISC-V ABI integration (decompiler emits proper
  function prototypes through the RVV vector calling convention).
- Per-element semantic recovery via vtype constant propagation in
  `RvvAnalyzer.java` (use Ghidra's symbolic propagator over scalar
  GPRs and v0).
- Real test corpus of >= 50 RVV-heavy binaries (oneDNN, OpenBLAS,
  PyTorch ARM-on-RV stubs, Linux kernel `crypto/riscv64/*.S`).
- Stretch goal: estimated total constructors ~350.
- Blockers: the RISC-V Vector Calling Convention is still in flight,
  so the cspec may need to be revised once the psABI lands.
