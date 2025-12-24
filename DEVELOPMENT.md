# Development guide — ghidra-rvv

## Prerequisites

- Ghidra 12.0.4+ unpacked locally; set `GHIDRA_INSTALL_DIR` before building.
- JDK 21 (Temurin recommended).
- Gradle 8.5+ (Ghidra's `buildExtension.gradle` brings its own toolchain
  configuration, but a top-level Gradle install is convenient).
- Python 3.12+ for scripts/tests.

## Layout reminders

The SLEIGH module follows Ghidra's standard `Ghidra/Processors/<Name>/`
convention, flattened into this repo's `data/languages/`. Per-variant
slaspecs `@include` the shared `rvv_base.sinc`.

When adding a new variant:

1. Add a `<language>` entry to `data/languages/rvv.ldefs`.
2. Add a new `rvv_<variant>.slaspec` that `@include`s `rvv_base.sinc`.
3. Re-run `sleigh -a data/languages` to confirm the spec compiles.
4. Update `README.md` table and `RvvAnalyzer.canAnalyze` if needed.

## Common Gradle tasks

```bash
gradle buildExtension       # produces dist/*.zip for Ghidra install
gradle clean                # remove build/ and dist/
gradle test                 # JUnit tests (none yet)
```

## SLEIGH iteration loop

```bash
# Compile in place to see syntax errors quickly:
$GHIDRA_INSTALL_DIR/support/sleigh data/languages/rvv_1_0.slaspec

# Compile all variants:
$GHIDRA_INSTALL_DIR/support/sleigh -a data/languages

# After edits, rebuild the extension and reinstall via Ghidra UI:
gradle buildExtension
```

## RVV's variable-length problem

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

This is a tradeoff: the decompiler will not see element-level data
flow through vector ops, but the disassembly is accurate. A future
extension could constant-propagate vtype across basic blocks and
synthesize per-element pcode.

## Vendor variant strategy

Each vendor variant inherits everything in `rvv_base.sinc` and layers
custom encodings on top. The recommended pattern when adding a vendor
opcode:

1. Confirm the encoding from vendor toolchain (LLVM backend patches
   are usually the most authoritative source).
2. Add a token / sub-constructor in the relevant `rvv_<vendor>.slaspec`.
3. If the semantic doesn't have a sensible mapping to existing
   `RvvVendorOp` / `RvvFma` pcodeops, add a new vendor-specific
   pcodeop to `rvv_base.sinc`.

## Matrix-extension uncertainty

The matrix extension is in flux. Until a winning proposal is identified:

- Keep `rvv_matrix.slaspec` minimal (single placeholder).
- Use the `RvvMatLoad` / `RvvMatStore` / `RvvMatMul` / `RvvMatConfig`
  pcodeops in `rvv_base.sinc` as the abstract semantic layer.
- When a proposal stabilizes, fork `rvv_matrix.slaspec` into
  `rvv_matrix_<proposal>.slaspec` rather than overloading the placeholder.

## CI

`.github/workflows/ci.yml` runs on push/PR:

- Python lint (black / flake8 / isort) — currently lenient (`|| true`).
- Java build via `gradle buildExtension`.
- `sleigh -a data/languages` to validate the SLEIGH module.
- Pytest for `tests/`.
- Trivy filesystem scan.

`.github/workflows/release.yml` runs on `v*` tags and creates a GitHub
release with the extension ZIP and SHA256SUMS.
