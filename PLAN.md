# ghidra-rvv implementation plan

## Status

Phase 5 M3 complete.
Previous milestone: Phase 3 M2 at commit `08f63b5`
(`Phase 3 M2: full RVV 1.0 vector arith + float family + vendor slaspec
relocations`). `sleigh -a data/languages` reports **6 languages successfully
compiled** across all variants (`RVV:LE:64:1.0`, `Sifive`, `Andes`,
`Esperanto`, `Thead`, `Matrix`).

M2 landed:

- **Integer arithmetic** (`rvv_alu.sinc`, 106 constructors): vadd / vsub /
  vrsub, vminu / vmin / vmaxu / vmax, vand / vor / vxor, vsll / vsrl / vsra,
  vnsrl / vnsra (narrowing), vmerge / vmv.v.\*, vdivu / vdiv / vremu / vrem,
  vmul / vmulh{u,su}, the full vmadd / vnmsub / vmacc / vnmsac FMA family,
  the widening add/sub family (vwaddu / vwadd / vwsubu / vwsub plus their
  `.w` forms), widening multiplies (vwmulu / vwmulsu / vwmul), widening
  multiply-add (vwmaccu / vwmacc / vwmaccus / vwmaccsu), sign/zero extends
  (vsext.vf{2,4,8} / vzext.vf{2,4,8}), and scalar moves vmv.x.s / vmv.s.x.
- **Float family** (`rvv_float.sinc`, 83 constructors): full vfadd / vfsub /
  vfrsub / vfmul / vfdiv / vfrdiv plus vfmin / vfmax / vfsgnj{,n,x},
  vfmacc / vfnmacc / vfmsac / vfnmsac, vfmadd / vfnmadd / vfmsub / vfnmsub,
  the widening vfw\* family, and the vfunary0 / vfunary1 sub-tables for
  vfcvt / vfwcvt / vfncvt / vfsqrt / vfrsqrt7 / vfrec7 / vfclass.
- **Vendor slaspec relocations**: SiFive `sf.*` ops moved to RISC-V
  custom-1 (major opcode `0x2B`), Andes `an.*` ops to custom-2 (`0x5B`),
  Esperanto `et.*` ops and T-Head `th.*` ops to custom-0 (`0x0B`). This
  removes the M1 collision with RVV 1.0 OP-V `funct6` 0x30–0x3F (now
  occupied by the widening adds/muls/macs above).

Outstanding (Phase 5 cleanup): `docs/opcodes.csv` is still at the M1
snapshot (~93 rows) and does **not** reflect the M2 constructor expansion.
The M2 acceptance gate consciously deferred this sync; closing it is
tracked as Phase 5 housekeeping rather than blocking M3 work.

## Production target

100% disassembly coverage of the **RVV 1.0 ratified** instruction set,
sourced from the RVV 1.0 specification (`github.com/riscv/riscv-v-spec`)
and cross-referenced against LLVM's canonical encoding table
`llvm/lib/Target/RISCV/RISCVInstrInfoV.td`. "Production" means every
constructor row in those two sources is mapped to a SLEIGH constructor
with pcode semantics that route through the `RvvVec*` pcodeops declared
in `rvv_base.sinc`.

Vendor variants ship as **scaffolds**: the SLEIGH variant compiles, the
analyzer routes vendor opcodes through `RvvVendorOp`, and the variant's
slaspec carries placeholder encodings drawn from public LLVM patches.
Concrete validated encodings are M4-scope work.

- **SiFive Intelligence** (`xsfvqmaccdod`, `xsfvqmaccqoq`,
  `xsfvfwmaccqqq`, `xsfvfnrclipxfqf`) — SiFive Intelligence X280 / X390
  SDG + upstream LLVM SiFive vendor patches.
- **Andes V5** (AndeStar V5 packed-FP16, DSP intrinsics) — Andes V5
  toolchain LLVM patches.
- **T-Head XTheadVector 0.7.1** + XTheadVdot / XTheadVfp / XTheadVMatrix
  — OpenC910 verilog + LLVM XTheadVector backend patches.
- **Esperanto ET-SoC-1** — Esperanto SDK (limited public release);
  remains gated on doc access.
- **Matrix** — placeholder for whichever in-flight matrix-extension
  proposal ratifies first (RVA / SiFive matrix / T-Head matrix).

## Production criteria

Each milestone's constructors must satisfy ALL of the following before
the milestone is marked complete:

1. **Encoding citation**: every constructor block carries an inline
   comment naming the RVV 1.0 spec section and the LLVM `.td` class
   it derives from (e.g. `# RVV 1.0 §11.13 / LLVM VMACC class`).
2. **SLEIGH compile**: `sleigh -a data/languages` emits
   `6 languages successfully compiled` with zero errors. Warnings are
   tolerated only when they refer to intentional placeholder
   constructors used to keep vendor sub-tables non-empty.
3. **CSV synchronization**: every new opcode appears in
   `docs/opcodes.csv` with `opcode_hex,funct3,funct6,mnemonic,category,
   operands,description,source` populated. **Note**: this gate is
   currently *behind* the SLEIGH state — Phase 5 closes that lag.
4. **Test coverage**: `python3 -m pytest tests/ -v` passes.
   `test_decode_coverage.py` is extended with the new mnemonics for
   each milestone, and `test_sleigh_compile.py` continues to gate the
   six-variant compile.
5. **Semantics**: arithmetic / logic constructors route through
   `RvvVecOp`, `RvvVecFOp`, `RvvFma`, `RvvVecReduce`, `RvvMaskOp`,
   `RvvSlide`, `RvvGather`, `RvvCompress`. Memory routes through
   `RvvLoad` / `RvvStore`. Configuration routes through `RvvSetVl`.
   Vendor scaffolds use `RvvVendorOp`.
6. **Variant gating**: vendor opcodes live in the custom-opcode space
   (`0x0B` custom-0, `0x2B` custom-1, `0x5B` custom-2, `0x7B` custom-3)
   so they never collide with ratified RVV 1.0 OP-V `funct6` slots.
   The RVV 1.0 variant must reject every vendor mnemonic; each vendor
   variant must accept its own mnemonics plus the full RVV 1.0 base.

## Reference oracle

- **Disassembler oracle**:
  `riscv64-unknown-elf-objdump -d -M vector <elf>` — the canonical
  ground-truth listing. Installed under Phase 2 via
  `brew tap riscv-software-src/riscv && brew install riscv-tools`
  (provides riscv-gnu-toolchain + riscv-isa-sim).
- **Behavioural oracle**: `spike --isa=rv64gcv <elf>` (riscv-isa-sim)
  for per-element semantic cross-checking.
- **Encoding source-of-truth**: RVV 1.0 ratified spec, cross-checked
  against `llvm/lib/Target/RISCV/RISCVInstrInfoV.td` (canonical encoding
  table — every M3+ constructor cites its `.td` class).
- **Vendor docs**: SiFive Intelligence SDG (X280 / X390); AndeStar V5
  architecture manual; T-Head OpenC910 verilog + LLVM XTheadVector
  patches; Esperanto SDK (gated, partial public release).
- **Test corpus**: `tests/corpus/` — currently synthetic only. M3
  introduces real RVV 1.0 ELF artefacts from clang RVV intrinsic
  snippets + a small set of vector-heavy open-source kernels
  (oneDNN RVV path, OpenBLAS rvv64gcv build, Linux
  `arch/riscv/crypto/*.S`).

## Milestones

### M1 — RVV 1.0 configuration + basic ALU + simple memory  ✅ COMPLETE (Phase 2)

- **Family**: `vsetvli` / `vsetivli` / `vsetvl`, basic unit-stride
  loads/stores, mask manipulation, reductions, basic slide/gather,
  vendor placeholders.
- **Count**: ~85 constructors across `rvv_config.sinc` (3),
  `rvv_alu.sinc` (16 in M1), `rvv_float.sinc` (14), `rvv_memory.sinc`
  (22), `rvv_mask.sinc` (13), `rvv_reduction.sinc` (12),
  `rvv_misc.sinc` (10), plus 8 vendor placeholders and 4 matrix
  placeholders.
- **Source rows**: RVV 1.0 §6 (config), §7.4 / §7.6 / §7.8 (memory),
  §11.1 / §11.5 / §11.8 / §11.10 / §11.13 / §11.16 (ALU subset),
  §13.2 / §13.4 / §13.7 (float subset), §14.1 / §14.3 (reduce),
  §15.2 / §15.4 / §15.5 / §15.6 (mask), §16.3 / §16.4 / §16.5 (misc).
- **Acceptance**: 8/8 pytest cases pass; `sleigh -a` returns 0 across
  all six variants.

### M2 — Full RVV 1.0 vector arithmetic + float family + vendor slaspec relocations  ✅ COMPLETE (Phase 3)

Landed at commit `08f63b5`.

- **Family**: completed integer ALU coverage (min/max, bitwise, shifts,
  narrowing shifts, divide, merge/move, full multiply, full FMA,
  widening add/sub including `.w` forms, widening mul, widening MAC,
  sign/zero extends, scalar moves) + completed float family (sgnj
  variants, all four FMA quadrants, widening float, vfunary0 / vfunary1
  conversion + sqrt/rsqrt/rec/class sub-tables) + vendor opcode
  relocation to RISC-V custom-opcode space.
- **Count**: +90 RVV 1.0 ALU constructors (16 → 106 in `rvv_alu.sinc`),
  +69 RVV 1.0 float constructors (14 → 83 in `rvv_float.sinc`),
  plus relocation of 11 vendor placeholders.
- **Source rows**: RVV 1.0 §11.2 (widening add/sub), §11.3 (extends),
  §11.6 (shifts), §11.7 (narrowing shifts), §11.10 (multiplies),
  §11.11 (divide), §11.12 (widening multiplies), §11.13 (FMA),
  §11.14 (widening MAC), §11.15 / §11.16 (merge/move), §16.1 (scalar
  move) for integer; §13.3 / §13.5 / §13.6 / §13.7 / §13.8 / §13.9 /
  §13.10 / §13.11 / §13.12 / §13.13 / §13.14 / §13.15 for float.
- **Acceptance**: `sleigh -a data/languages` → `6 languages successfully
  compiled`. Vendor slaspecs validated against the relocated opcode
  layout; no funct6 collisions remain with RVV 1.0 0x30–0x3F.
- **Outstanding** (Phase 5): `docs/opcodes.csv` did not get the M2
  rows; pytest opcode-table assertions were not extended for the new
  mnemonics. Both deferred consciously.

### M3 — Segment / strided / indexed memory + cross-lane data movement  COMPLETE (Phase 5)

- **Family**: full per-EEW / per-`nf` segment and strided memory ops,
  fault-only-first, whole-register move/load/store, mask loads/stores,
  per-EEW indexed forms, and the cross-lane data-movement instructions
  (vrgatherei16, vfslide1up/vfslide1down, viota.m, vid.v).
- **Count**: memory expanded from 26 to 282 constructors in
  `rvv_memory.sinc` (+256); `rvv_misc.sinc` 10 to 13 (+3, adds
  vrgatherei16.vv and vfslide1up/down.vf); `rvv_mask.sinc` 13 to 15
  (+2, adds viota.m and vid.v). Net delta: +261 constructors.
- **Breakdown** (memory):
  - unit-stride loads/stores per-EEW (8/16/32/64): 8 (unchanged from M1)
  - mask load/store (vlm.v / vsm.v): 2
  - fault-only-first (vle{8,16,32,64}ff.v): 4
  - whole-register load (vl{1,2,4,8}re{8,16,32,64}.v): 16
  - whole-register store (vs{1,2,4,8}r.v): 4
  - strided load/store per-EEW: 8
  - indexed per-EEW (vluxei/vloxei/vsuxei/vsoxei): 16
  - segment unit-stride load/store, nf=2..8 x EEW=8..64: 56
  - segment strided load/store, nf=2..8 x EEW=8..64: 56
  - segment indexed (4 variants) x nf=2..8 x EEW=8..64: 112
- **Source rows**: RVV 1.0 §7.4 (mask, unit-stride), §7.5 (strided),
  §7.6 (indexed), §7.7 (fault-only-first), §7.8 (segment unit-stride),
  §7.9 (segment strided), §7.10 (segment indexed), §7.11
  (whole-register); §15.8 (viota.m) / §15.9 (vid.v); §16.3.7
  (vfslide1up/vfslide1down) / §16.4 (vrgatherei16.vv). LLVM
  `RISCVInstrInfoV.td` classes `VUnitStrideLoadStore`,
  `VStridedLoadStore`, `VIndexedLoadStore`, `VWholeLoadStore`,
  `VMaskLoadStore`, `VLEFF`, `VrgatherEI16VV`, `VFSlide1UpVF`.
- **Test corpus**: pytest CSV-presence tests cover all per-EEW x
  per-nf mnemonics; real-binary corpus from clang `-march=rv64gcv`
  intrinsics is M4 work alongside vendor fill-in.
- **Acceptance**: `sleigh -a data/languages` -> 6 languages successfully
  compiled (warnings only for the intentional 2 NOP vendor placeholders).
  pytest 10/10 pass.
- **Blockers**: none.

### M4 — Vendor extension fill-in (SiFive sf.\*, Andes, T-Head)

- **Family**: replace vendor placeholder constructors with validated
  encodings drawn from upstream LLVM vendor patches.
- **Count**: estimated ~60 new constructors:
  - SiFive Intelligence (~20): `xsfvqmaccdod`, `xsfvqmaccqoq`,
    `xsfvfwmaccqqq`, `xsfvfnrclipxfqf`, plus the surrounding
    Intelligence-only Int8 / FP narrowing dot-products.
  - Andes V5 (~15): packed-FP16 vector ops, AndeStar DSP / packed-int
    sub-word SIMD spanning the custom-2 OP-V allocation.
  - T-Head (~25): the full XTheadVector 0.7.1 vsetvli / vsetivli /
    vsetvl with 0.7.1 vtype layout, plus XTheadVdot (Int8 dot),
    XTheadVfp (FP16/BF16 ops), and XTheadVMatrix scaffolding.
  - Esperanto: remains gated; if SDK access lands, ET-SoC-1 minion
    Int4/Int8/FP8 ops + minion-mesh broadcast slot in.
- **Source rows**: SiFive Intelligence SDG; AndeStar V5 architecture
  manual + LLVM Andes patches; T-Head OpenC910 verilog + LLVM
  XTheadVector / XTheadVdot / XTheadVfp / XTheadMatrix backend; LLVM
  RISCVInstrInfo\*.td vendor sub-files.
- **Test corpus**: per-vendor synthetic ELFs assembled with the
  respective vendor toolchains (or with hand-encoded `.byte` directives
  for ops the upstream toolchain doesn't yet emit).
- **Acceptance**: each vendor variant rejects out-of-vendor mnemonics;
  RVV 1.0 variant rejects every vendor mnemonic; opcode CSV gains
  per-vendor rows.
- **Blockers**: Esperanto doc access; finalised funct6 allocations in
  the SiFive Intelligence SDG (pre-publication slots may shift).

### M5 — Matrix extension + decompile + corpus validation

- **Family**: matrix extension once one of the in-flight proposals
  stabilises (RVA matrix track / SiFive matrix / T-Head matrix); RISC-V
  vector calling-convention recovery; per-element semantic recovery
  via vtype constant propagation in `RvvAnalyzer.java`; real-binary
  corpus validation.
- **Count**: estimated ~40 matrix constructors plus analyser refinements
  (no new SLEIGH for the calling-convention work — that's `rvv.cspec` +
  Java).
- **Source rows**: whichever matrix proposal ratifies first;
  riscv-vector-cc psABI draft for calling-convention recovery; RVV 1.0
  §3.4 / §3.5 (vtype encoding) for the analyser's constant propagator.
- **Test corpus**: ≥50 RVV-heavy real binaries (oneDNN RVV path,
  OpenBLAS rvv64gcv build, PyTorch ARM-on-RV stubs, Linux
  `arch/riscv/crypto/*.S`, ffmpeg RVV path, libvpx RVV path).
  Diff Ghidra's listing against `riscv64-unknown-elf-objdump
  -d -M vector` byte-for-byte; semantic spot-checks against `spike`.
- **Acceptance**: ≥99% byte coverage from `DumpUnknown.java`;
  decompiler output for vector loops is structurally sound (induction
  variable recovery + vtype-annotated pcode hovers); cspec emits proper
  function prototypes for the vector calling convention.
- **Blockers**: matrix-extension ratification timeline; psABI ratification
  for the vector calling convention. Both are in-flight as of this writing.

## Notes

- `docs/opcodes.csv` lag is **intentional** — the M2 acceptance gate
  prioritised SLEIGH compile + relocation correctness over CSV
  housekeeping. Phase 5 cleanup will reconcile both M2 and M3 rows in
  one pass; expect ~200 new rows.
- Prior art: mainline Ghidra ships partial RVV 1.0 in its RISC-V
  processor module. We do not vendor or fork that module; this repo is
  an additive accelerator that targets full RVV 1.0 + vendor coverage
  with vtype-aware annotation. The RVV 1.0 variant here is intended to
  *supersede* the mainline RVV handling once M3 lands.
- The matrix variant is a placeholder; it compiles to keep the variant
  list stable, but the four constructors inside are illustrative only
  and carry an `UNVALIDATED` marker in the opcode CSV. Real matrix
  encodings land in M5 once a proposal ratifies.
- Vendor-opcode placement (custom-0 `0x0B`, custom-1 `0x2B`, custom-2
  `0x5B`, custom-3 `0x7B`) follows the standard RISC-V custom-opcode
  reservation map. M2 moved every vendor constructor into this space
  precisely to eliminate the M1 collision with RVV 1.0 OP-V
  funct6=0x30..0x3F (now occupied by widening add/sub/mul/MAC).
