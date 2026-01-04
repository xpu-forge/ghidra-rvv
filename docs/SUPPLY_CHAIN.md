# Supply Chain Security

## Dependencies

| Component | Version | Source | Verification |
|-----------|---------|--------|-------------|
| Ghidra SDK | 12.0.4 | NSA GitHub releases | SHA256 checksum |
| Java | 21+ | Eclipse Temurin | GPG signed |
| Gradle | 8.5+ | gradle.org | SHA256 checksum |

## Build Process

1. Source code is hosted on GitHub with branch protection
2. CI builds use GitHub Actions with pinned action versions
3. Release artifacts include SHA256SUMS and CycloneDX SBOM
4. No external Maven/Gradle dependencies beyond the Ghidra framework

## Verification

To verify a release:

```bash
# Download release ZIP and SHA256SUMS
sha256sum -c SHA256SUMS

# Verify SBOM
cat sbom.json | python3 -m json.tool
```

## Reproducibility

Builds can be reproduced from source:

```bash
git clone https://github.com/cwright7101/ghidra-rvv.git
cd ghidra-rvv
export GHIDRA_INSTALL_DIR=/path/to/ghidra_12.0.4_PUBLIC
gradle buildExtension
sha256sum dist/*.zip
```

## External oracles

The following tools are used as decode-correctness oracles. They are
**not** linked into the build; they live on the developer machine.

| Tool | Provenance | Use |
| --- | --- | --- |
| `riscv64-unknown-elf-objdump -M vector` | riscv-gnu-toolchain (BSD / GPL) | Disassembly oracle |
| `spike --isa=rv64gcv` | riscv-isa-sim (BSD) | Behavioural oracle |
| LLVM `llvm-objdump -mattr=+v` | LLVM project (Apache 2.0 with LLVM exceptions) | Cross-check disassembly |
