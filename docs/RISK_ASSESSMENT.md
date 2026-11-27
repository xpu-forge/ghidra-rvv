# Risk Assessment

## Overview

ghidra-rvv is a Ghidra processor module that adds RISC-V Vector
Extension (RVV 1.0), in-flight matrix-extension, and vendor accelerator
disassembly and decompilation. It processes untrusted binary input
(RISC-V ELF files and bare-metal firmware blobs containing RVV code)
within Ghidra's sandboxed JVM environment.

## Risk Categories

### Input Processing (Low Risk)
- **ELF parsing**: handled by mainline Ghidra's RISC-V ELF loader for
  ELF-wrapped inputs. Raw firmware uses Ghidra's `RawBinaryLoader`
  pathway. All bounds checks live in the upstream Ghidra framework.
- **Instruction decoding**: SLEIGH-based decoding is sandboxed within
  Ghidra. Unknown opcodes produce "UNKNOWN" placeholders rather than
  crashes.
- **Vtype tracking**: `RvvAnalyzer.java` reads scalar immediates from
  `vsetvli` / `vsetivli` instructions. All bit shifts are masked; no
  user-controlled iteration counts.

### Supply Chain (Low Risk)
- **No external dependencies**: build depends only on Ghidra SDK
  (12.0.4) and the Java 21 standard library.
- **No network access**: the module operates entirely offline.
- **Pinned Ghidra version**: CI and release download a fixed Ghidra
  release and check its SHA-256; build reproducibility has not been verified.
- **SBOM provided**: CycloneDX SBOM and SHA256SUMS in release
  artifacts.

### Information Disclosure (Low Risk)
- **No telemetry or data collection**: the module does not phone home.
- **Local processing only**: all analysis runs on the local machine.
- **No credential handling**: the module does not manage any secrets.

## Mitigations

1. All vtype-immediate decoding masks against the documented bit widths
   (3 bits for vlmul, 3 bits for vsew, 1 bit each for vta/vma).
2. Plate comments produced by the analyzer use bounded `switch` tables
   with `default` fallbacks rather than format-string substitution.
3. The module ships no loader, so it cannot intercept ELF imports — the
   mainline RISC-V ELF loader retains control of those binaries.
4. Vendor-extension placeholder constructors emit opaque `RvvVendorOp`
   pcodeops; they do not synthesise architectural state that could
   confuse downstream analysis.
5. Ghidra's JVM sandbox provides memory safety guarantees.

## Threat Model Boundaries

This module is **not** a sandbox or emulator. It does not execute
analysed binaries. Any threat that requires executing RVV code (e.g.
side-channel exfiltration via a malicious `vsetvli` sequence on real
hardware) is out of scope; the module's role is purely to disassemble
and annotate. Users analysing untrusted firmware should still observe
standard Ghidra hygiene (run on an isolated workstation, do not
auto-import from untrusted directories, etc.).
