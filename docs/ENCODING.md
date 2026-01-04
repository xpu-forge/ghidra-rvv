# RISC-V Vector Extension (RVV 1.0) Instruction Encoding Reference

## Overview

The RISC-V Vector extension (RVV) reuses the base 32-bit RISC-V
instruction word with two dedicated major opcodes:

| Major opcode | Hex | Family | Used for |
| --- | --- | --- | --- |
| `OP-V`     | `0x57` | Arithmetic / configuration | All vector arithmetic, mask ops, reductions, slide/gather, vset* |
| `LOAD-FP`  | `0x07` | Vector loads              | `vle{eew}.v`, `vlse{eew}.v`, `vluxei*`, `vloxei*`, `vlseg*` |
| `STORE-FP` | `0x27` | Vector stores             | `vse{eew}.v`, `vsse{eew}.v`, `vsuxei*`, `vsoxei*`, `vsseg*` |

All instructions are 32 bits, little-endian, naturally aligned to 2-byte
boundaries (compressed encodings are not part of the V extension).

The variable-length nature of RVV (the same opcode operates on a
variable number of elements determined by the most recent `vsetvli`
/ `vsetivli` / `vsetvl`) means SLEIGH cannot model the per-element
semantics directly. This module decodes the bit pattern accurately and
routes the semantics through opaque pcodeops; `RvvAnalyzer.java` then
annotates each `vset*` site with the resolved SEW / LMUL / VTA / VMA so
downstream vector ops display their active configuration.

## Instruction Token Layout

All RVV instructions share a single 32-bit token (`instr32`). The
following bit ranges are referenced by RVV constructors:

| Bits  | Field name | Used by | Description |
| --- | --- | --- | --- |
| `[6:0]`   | `opcode`  | all              | `0x57` OP-V, `0x07` LOAD-FP, `0x27` STORE-FP |
| `[11:7]`  | `rd`/`vd` | all              | Destination register (vector or GPR) |
| `[14:12]` | `funct3` / `width` | all     | OP-V: selects OPIVV/OPIVX/OPIVI/OPMVV/OPMVX/OPFVV/OPFVF. LOAD-FP/STORE-FP: encodes the element width (`width=0..7`). |
| `[19:15]` | `rs1` / `vs1` / `uimm5` / `simm5` | all | Source 1 register, or 5-bit immediate |
| `[24:20]` | `rs2` / `vs2` / `lumop` / `sumop` | all | Source 2 register, or unit-stride sub-mode |
| `[25:25]` | `vm`      | most             | Mask bit: `0` = masked by `v0`, `1` = unmasked |
| `[31:26]` | `funct6`  | OP-V arithmetic  | Selects the operation (e.g. `0x00` vadd, `0x02` vsub, `0x25` vmul) |
| `[27:26]` | `mop`     | LOAD-FP/STORE-FP | `00` unit-stride, `01` indexed-unordered, `10` strided, `11` indexed-ordered |
| `[28:28]` | `mew`     | LOAD-FP/STORE-FP | Extended element width (reserved; 0 for current EEW values) |
| `[31:29]` | `nf`      | LOAD-FP/STORE-FP | Number of fields minus 1 for segment ops (`nf+1` fields per element group) |
| `[31:25]` | `funct7`  | vsetvl           | `0x40` selects `vsetvl rd, rs1, rs2` |
| `[30:20]` | `zimm11`  | vsetvli          | 11-bit vtype immediate for `vsetvli` |
| `[29:20]` | `zimm10`  | vsetivli         | 10-bit vtype immediate for `vsetivli` (bit30/bit31 = 1) |

### OP-V `funct3` map (RVV 1.0 §4.5)

| funct3 | Class  | Source shape           |
| --- | --- | --- |
| 0     | OPIVV  | Integer vector-vector  |
| 1     | OPFVV  | Float vector-vector    |
| 2     | OPMVV  | Multiply / mask        |
| 3     | OPIVI  | Integer vector-immediate (simm5 in vs1 field) |
| 4     | OPIVX  | Integer vector-scalar (rs1 in vs1 field) |
| 5     | OPFVF  | Float vector-scalar (FPR in rs1 field) |
| 6     | OPMVX  | Masked vector-scalar (multiply class) |
| 7     | OPCFG  | Configuration (`vsetvli` / `vsetivli` / `vsetvl`) |

## Register File

### Vector registers

`v0`..`v31` — 32 vector registers. The width of each register
(`VLEN`) is implementation-defined and ranges from 128 bits to 64 Kbits:

| Implementation | VLEN |
| --- | --- |
| T-Head C906 / C910 (0.7.1) | 128 bits |
| SiFive X280               | 512 bits |
| SiFive X390               | 1024 bits |
| Andes NX27V               | 512 bits |
| Esperanto ET-SoC-1 minion | 256 bits |

SLEIGH models each vector register as a fixed 32-byte (256-bit) block;
this is a placeholder. Per-implementation widths can be added in
per-variant slaspecs once the analyzer needs exact byte-level layout.

`v0` plays a dual role per RVV 1.0 §4.5 — it is also the mask register
referenced by the `, v0.t` suffix when `vm=0`.

### Vector control / status registers (CSRs)

| CSR | Address | RW | Description |
| --- | --- | --- | --- |
| `vstart` | `0x008` | RW  | Preempted-element index (resume point after a trap) |
| `vxsat`  | `0x009` | RW  | Fixed-point saturation flag |
| `vxrm`   | `0x00A` | RW  | Fixed-point rounding mode |
| `vcsr`   | `0x00F` | RW  | Aggregate of `vxsat | vxrm` |
| `vl`     | `0xC20` | RO  | Current vector length |
| `vtype`  | `0xC21` | RO  | Current vtype (vsew, vlmul, vta, vma, vill) |
| `vlenb`  | `0xC22` | RO  | VLEN/8 in bytes |

### Scalar GPRs

`x0`..`x31` — the integer GPR file. RVV configuration reads AVL
(application vector length) and base addresses from these GPRs.
Definitive scalar decoding belongs to the mainline Ghidra RISC-V
processor module; this module keeps a minimal x-file so RVV
constructors can name registers when they appear as operands.

### Predicate / mask registers

RVV does not have a separate predicate register file. Mask values live
in vector register `v0` (per RVV 1.0 §4.5). A `vm` bit of `0` in an
arithmetic instruction means "operate only on elements where `v0[i]`
is set"; a `vm` of `1` means unmasked.

## Operand Encoding

### Source registers

- **`vs1`** (bits `[19:15]`) — vector source 1.
- **`vs2`** (bits `[24:20]`) — vector source 2.
- **`rs1`** (bits `[19:15]`) — scalar GPR source 1 (OPIVX / OPMVX / OPFVF, vsetvl*).
- **`rs2`** (bits `[24:20]`) — scalar GPR source 2 (vsetvl).

### Destination

- **`vd`** (bits `[11:7]`) — vector destination.
- **`rd`** (bits `[11:7]`) — scalar GPR destination (`vsetvli` / `vsetivli` / `vsetvl`, `vpopc.m`, `vfirst.m`).

### Immediate forms

- **`simm5`** (bits `[19:15]`, signed) — OPIVI source-immediate.
- **`uimm5`** (bits `[19:15]`, unsigned) — `vsetivli` AVL immediate and slide/gather index immediate.
- **`zimm10`** (bits `[29:20]`) — `vsetivli` vtype immediate.
- **`zimm11`** (bits `[30:20]`) — `vsetvli` vtype immediate.

### vtype layout (RVV 1.0 §3.3.2)

```
 bits [2:0]    vlmul   000=m1 001=m2 010=m4 011=m8 101=mf8 110=mf4 111=mf2
 bits [5:3]    vsew    000=e8 001=e16 010=e32 011=e64 100=e128 101=e256 110=e512 111=e1024
 bit  [6]      vta     0=tail-undisturbed 1=tail-agnostic
 bit  [7]      vma     0=mask-undisturbed 1=mask-agnostic
 bit  [XLEN-1] vill    0=vtype valid 1=vtype illegal
```

`RvvAnalyzer.java` decodes this immediate at each `vset*` site and
attaches a plate comment of the form
`[RVV] vsetvli -> SEW=e32 LMUL=m1 ta ma`.

## Data Type Encoding

RVV does not encode the operand element type in the instruction word —
the type comes from the active `vtype` (vsew / vlmul). The element
width selectors `e8 / e16 / e32 / e64` (plus the reserved `e128 / e256
/ e512 / e1024`) are part of the `vtype` immediate.

The exception is the LOAD-FP / STORE-FP families: `funct3` (the
`width` field) selects the element width:

| width | EEW |
| --- | --- |
| `0b000` (0) | 8-bit  |
| `0b101` (5) | 16-bit |
| `0b110` (6) | 32-bit |
| `0b111` (7) | 64-bit |

## Address Space Encoding

RVV does not partition memory: all loads and stores target the regular
RV64 address space. Optional Zicbom / Zicboz extensions add cache
management ops that operate on cache lines but are not part of RVV
proper.

## Variable-Length / Vtype Semantics

The key architectural quirk:

```
  vsetvli  t0, a0, e32, m4, ta, ma   # configure: 32-bit elements, LMUL=4
  vle32.v  v8, (a1)                  # load 32-bit elements at a1
  vadd.vv  v8, v8, v12               # element-wise add at the active EEW/LMUL
```

The `vadd.vv` and `vle32.v` work on whatever element width / grouping
the most recent `vsetvli` configured. SLEIGH constructors decode the
bit pattern but cannot emit per-element semantics — instead they call
into pcodeops (`RvvVecOp`, `RvvLoad`, etc.) and the analyzer attaches
the resolved configuration as a plate comment.

## Example Encodings

### vsetvli a0, a1, e32, m4, ta, ma

```
  funct3=111  rd=a0(=x10)  rs1=a1(=x11)  zimm11 = vtype(SEW=2, LMUL=2, vta=1, vma=1)
  zimm11 binary = 011 010 1 1 . . . .  (decoded by RvvAnalyzer)

  binary:  1 100 1110 1 010 11 11 010 00111 1010 1 0101011
                                                 ^^^^^^^ opcode=0x57
                                          ^^^^^^^^^^^^^^^ rd=0x0A (a0)
                                  ^^^^^^^ funct3=111
                          ^^^^^ rs1=0x0B (a1)
        ^^^^^^^^^^^ zimm11 (vtype immediate)
```

### vadd.vv v8, v12, v16

```
  funct6=000000  vm=1  vs2=v12(0x0C)  vs1=v16(0x10)  vd=v8(0x08)  funct3=000  opcode=0x57
  hex: 0x02 08 80 57   (little-endian: 57 80 08 02)
```

### vle32.v v0, (x10)

```
  nf=000 mew=0 mop=00 vm=1 lumop=00000 rs1=x10  width=110 vd=v0  opcode=0x07
  hex: 0x02 05 60 07   (little-endian: 07 60 05 02)
```

## References

- RVV 1.0 ratified spec — https://github.com/riscv/riscv-v-spec
- RISC-V Unprivileged ISA Manual (Volume I), Vector Extension chapter
- LLVM RISC-V backend — `llvm/lib/Target/RISCV/RISCVInstrInfoV.td`
- riscv-isa-sim (`spike`) — reference simulator, V-extension implementation
- T-Head OpenC910 (RVV 0.7.1) — https://github.com/T-head-Semi/openc910
- SiFive Intelligence Software Development Guide (X280 / X390 ISA extensions)
- Esperanto ET-SoC-1 (Hot Chips 33, 2021)
- AndeStar V5 — https://www.andestech.com/en/products-solutions/andestar-v5-architecture/
