# Development guide — ghidra-rvv

## Prerequisites

- Ghidra 12.0.4+ unpacked locally; set `GHIDRA_INSTALL_DIR` before building.
- JDK 21 (Temurin or Homebrew openjdk).
- Gradle 8.5+ (Ghidra's `buildExtension.gradle` brings its own toolchain
  configuration, but a top-level Gradle install is convenient).
- Python 3.9+ for scripts/tests.
- (Optional) RISC-V GNU toolchain for the disassembler oracle:
  `brew tap riscv-software-src/riscv && brew install riscv-tools`.

## Quick start

```bash
export GHIDRA_INSTALL_DIR=/path/to/ghidra_12.0.4_PUBLIC
export JAVA_HOME=/path/to/jdk21

# Build extension ZIP
gradle buildExtension

# Compile every SLEIGH variant (faster iteration than gradle)
$GHIDRA_INSTALL_DIR/support/sleigh -a data/languages

# Run Python tests
python3 -m pytest tests/ -v

# Full CI runner
bash scripts/ci_test.sh
```

## Layout reminders

The SLEIGH module follows Ghidra's standard `Ghidra/Processors/<Name>/`
convention, flattened into this repo's `data/languages/`. Per-variant
slaspecs `@include` the shared `rvv_base.sinc` plus the topic `.sinc`
files they need:

| File | Purpose |
| --- | --- |
| `rvv_base.sinc`    | Endianness, address spaces, x/v register files, vector CSRs, instr32 token + attach tables, mask suffix subtable, pcodeops |
| `rvv_config.sinc`  | `vsetvli` / `vsetivli` / `vsetvl` |
| `rvv_alu.sinc`     | Integer `vadd` / `vsub` / `vrsub` / `vmul` / `vmacc` / `vmv` (`.vv` / `.vx` / `.vi`) |
| `rvv_float.sinc`   | `vfadd` / `vfsub` / `vfmul` / `vfdiv` / `vfmacc` / `vfmadd` (`.vv` / `.vf`) |
| `rvv_memory.sinc`  | `vle{8,16,32,64}.v`, `vse{8,16,32,64}.v`, indexed (`vluxei` / `vloxei` / `vsuxei` / `vsoxei`), segment (`vlseg.v` / `vsseg.v`) nf=1..7 |
| `rvv_mask.sinc`    | Mask logicals + scans (`vmand` / `vmnand` / `vmandnot` / `vmor` / `vmxor` / `vmornot` / `vmnor` / `vmxnor` / `vmsbf.m` / `vmsif.m` / `vmsof.m` / `vpopc.m` / `vfirst.m`) |
| `rvv_reduction.sinc` | Integer + float reductions |
| `rvv_misc.sinc`    | `vslideup` / `vslidedown` / `vslide1up` / `vslide1down` / `vrgather` / `vcompress` |

When adding a new variant:

1. Add a `<language>` entry to `data/languages/rvv.ldefs`.
2. Add a new `rvv_<variant>.slaspec` that `@include`s `rvv_base.sinc`
   plus the topic files it needs.
3. Re-run `sleigh -a data/languages` to confirm the spec compiles.
4. Update `README.md` table and `RvvAnalyzer.canAnalyze` if needed.

## Canonical iteration playbook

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

## Build commands

```bash
# Full extension build (produces installable ZIP)
gradle buildExtension

# Compile SLEIGH only (faster iteration)
$GHIDRA_INSTALL_DIR/support/sleigh -a data/languages

# Compile Java only
javac -proc:none -d build/classes \
    -cp "$(find $GHIDRA_INSTALL_DIR -name '*.jar' | tr '\n' ':')" \
    src/main/java/rvv/*.java

# Run pytest
python3 -m pytest tests/ -v

# Headless analysis test
$GHIDRA_INSTALL_DIR/support/analyzeHeadless /tmp/test_project Test \
    -import path/to/test.elf \
    -processor "RVV:LE:64:1.0" \
    -scriptPath scripts -postScript AnalyzeRvv.java

# Validate every variant compiles
bash scripts/validate_sleigh.sh

# Full CI runner
bash scripts/ci_test.sh
```

## Key architecture decisions

### 1. RVV's variable-length problem

Unlike most fixed-width SIMD ISAs, RVV operations consume / produce a
*variable* number of elements determined by the most recent
`vsetvli` / `vsetivli` / `vsetvl`. SLEIGH cannot model this directly,
so the strategy here is:

1. Decode the instruction encoding accurately (rd, vs2, vs1, vm, etc).
2. Route the semantic via a generic pcodeop (`RvvVecOp`, `RvvVecFOp`,
   `RvvLoad`, ...) that takes the source vectors as arguments.
3. Let `RvvAnalyzer.java` annotate each `vset*` site with the resolved
   SEW / LMUL / VTA / VMA so the user can see the active configuration
   at the call site.

Tradeoff: the decompiler will not see element-level data flow through
vector ops, but the disassembly is accurate. A future extension could
constant-propagate vtype across basic blocks and synthesise per-element
pcode (M5 stretch goal).

### 2. Topic-split SLEIGH files

The Phase 2 restructure split monolithic per-variant slaspecs into
topic `.sinc` files (`rvv_config`, `rvv_alu`, `rvv_float`,
`rvv_memory`, `rvv_mask`, `rvv_reduction`, `rvv_misc`). Each variant
slaspec `@include`s the subset it needs.

This mirrors the layout of `ghidra-intelgpu` and `ghidra-amdgpu` so
contributors moving between accelerator modules see the same shape.

### 3. Mask suffix subtable

Most RVV arithmetic instructions honor the `vm` bit. The base file
defines a single subtable `maskSuf` that emits `, v0.t` when `vm=0`
and the empty string when `vm=1`. Constructors reference it via
`^maskSuf` in their mnemonic + `& maskSuf` in their pattern.

### 4. Vendor variant strategy

Each vendor variant inherits the full RVV 1.0 topic set and layers
custom encodings on top. The recommended pattern when adding a vendor
opcode:

1. Confirm the encoding from vendor toolchain (LLVM backend patches
   are usually the most authoritative source).
2. Add a constructor in the relevant `rvv_<vendor>.slaspec`. Reserve a
   `funct6` slot that the standard RVV 1.0 instructions don't use
   (the M1 placeholders intentionally use `funct6 >= 0x36` so no
   collisions arise against the standard table).
3. If the semantic doesn't have a sensible mapping to existing
   `RvvVendorOp` / `RvvFma` pcodeops, add a new vendor-specific
   pcodeop to `rvv_base.sinc`.

### 5. Matrix-extension uncertainty

The matrix extension is in flux. Until a winning proposal is identified:

- Keep `rvv_matrix.slaspec` to the four placeholder constructors
  (`mcfg`, `mmul.tile`, `mtload.tile`, `mtstore.tile`).
- Use the `RvvMatLoad` / `RvvMatStore` / `RvvMatMul` / `RvvMatConfig`
  pcodeops in `rvv_base.sinc` as the abstract semantic layer.
- When a proposal stabilises, fork `rvv_matrix.slaspec` into
  `rvv_matrix_<proposal>.slaspec` rather than overloading the placeholder.

## Adding a new instruction

1. **Identify the opcode** — RVV 1.0 spec (§7 / §11 / §13 / §14 / §15 / §16)
   or LLVM `RISCVInstrInfoV.td`.
2. **Choose the .sinc file** — integer arithmetic in `rvv_alu.sinc`,
   float in `rvv_float.sinc`, memory in `rvv_memory.sinc`, etc.
3. **Write the constructor:**

   ```sleigh
   :newop.vv vd, vs2, vs1^maskSuf  is opcode=0x57 & funct3=N & funct6=0xNN
                                      & vd & vs2 & vs1 & vm & maskSuf {
       RvvVecOp(vs2, vs1);
   }
   ```

4. **Update `docs/opcodes.csv`** with the new opcode (hex / funct3 / funct6 /
   mnemonic / category / operands / description / source).
5. **Recompile SLEIGH:** `$GHIDRA_INSTALL_DIR/support/sleigh -a data/languages`.
6. **Test:** Load a binary containing the instruction and verify disassembly
   matches `riscv64-unknown-elf-objdump -d -M vector`.

## Debugging tips

### SLEIGH compilation errors

```bash
# Compile a single slaspec with verbose output
$GHIDRA_INSTALL_DIR/support/sleigh data/languages/rvv_1_0.slaspec
```

Common issues:

- **"no viable alternative on DEC_INT: '25'"** — you wrote a numeric
  bit-range as `(25,31)=0x40` instead of using the named subfield
  `funct7=0x40`. SLEIGH does not parse anonymous bit-range constraints.
- **"operand_symbol 'nf' is wrong type (should be family)"** — token
  fields cannot be constrained with `!=`. Enumerate the discrete
  values you need (e.g. `nf=1` ... `nf=7`) into separate constructors.
- **"duplicate constructor"** — two constructors match the same bit
  pattern; add more constraining fields (typically `vm`, `vs2`, or a
  specific `vs1` sub-selector for OPMVV ops).

### Unknown instructions in real binaries

```bash
# Check the opcode mix in a binary
python3 scripts/opcode_frequency.py path/to/binary

# Cross-reference with objdump
riscv64-unknown-elf-objdump -d -M vector path/to/binary | less
```

### Decompiler issues

The decompiler will not flow values through `RvvVecOp` / `RvvLoad`
pcodeops; this is by design (RVV semantics are vtype-dependent and
SLEIGH cannot express them). Use the `RvvAnalyzer` plate comments
plus `riscv64-unknown-elf-objdump -d -M vector` as a side-by-side
oracle when reading the listing.

## CI

`.github/workflows/ci.yml` runs on push and pull request: Python lint
(black/flake8/isort), `gradle buildExtension`, `sleigh -a data/languages`
followed by a check that every language in the `.ldefs` has its `.sla`,
pytest, and a Trivy filesystem scan. The lint and test steps are advisory
(`|| true`).

`.github/workflows/release.yml` runs on `v*` tags and publishes the
extension ZIP, a CycloneDX SBOM and SHA256SUMS. See
[docs/SUPPLY_CHAIN.md](docs/SUPPLY_CHAIN.md) for details.

## Commit guidelines

- Run `python3 -m pytest tests/ -v` before committing.
