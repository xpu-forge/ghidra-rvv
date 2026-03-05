"""Validate the RVV assembly corpus disassembles to expected mnemonics.

These tests run `riscv64-unknown-elf-objdump -d` over every ELF under
`tests/corpus/elf/` (assembled from the `.s` files in
`tests/corpus/asm/`) and assert that the expected RVV 1.0 mnemonics
appear in the listing. This is the *weak* form of the validation
harness: it confirms (a) the corpus assembles, (b) binutils agrees with
the mnemonics we believe we are exercising. The *strong* form
(mnemonic-level diff against `analyzeHeadless` Ghidra disasm) is M5
work — see `scripts/dump_ghidra_disasm.sh` for the scaffolding.

Skips cleanly if `riscv64-unknown-elf-objdump` is not on PATH (covers
the CI-without-toolchain case).
"""

import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
ELF_DIR = REPO_ROOT / "tests" / "corpus" / "elf"
ASM_DIR = REPO_ROOT / "tests" / "corpus" / "asm"
VALIDATOR = REPO_ROOT / "scripts" / "validate_against_objdump.sh"

# Mnemonic line in objdump output:  "   0:\t0c05f557      \tvsetvli\ta0,..."
_DISASM_LINE = re.compile(r"^\s*[0-9a-f]+:\s+[0-9a-f]+\s+(\S+)", re.MULTILINE)


def _objdump_available():
    return shutil.which("riscv64-unknown-elf-objdump") is not None


pytestmark = pytest.mark.skipif(
    not _objdump_available(),
    reason="riscv64-unknown-elf-objdump not on PATH; install via brew install riscv-tools",
)


def _mnemonics(elf_path: Path) -> set[str]:
    """Run the validator and parse mnemonics from objdump output."""
    result = subprocess.run(
        [str(VALIDATOR), str(elf_path)],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, (
        f"validator failed for {elf_path}:\n"
        f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    )
    assert result.stdout, f"empty objdump output for {elf_path}"
    return set(_DISASM_LINE.findall(result.stdout))


# ----------------------------------------------------------------------------
# Corpus shape — does every .s have a matching .o that decodes?
# ----------------------------------------------------------------------------

@pytest.mark.parametrize(
    "name",
    ["m1_config", "m2_arith", "m3_memory", "m3_permute"],
)
def test_corpus_assembles(name):
    """Every .s in tests/corpus/asm/ must have a matching .o in elf/."""
    assert (ASM_DIR / f"{name}.s").exists(), f"missing source {name}.s"
    assert (ELF_DIR / f"{name}.o").exists(), (
        f"missing ELF {name}.o — run "
        f"`riscv64-unknown-elf-as -march=rv64gcv -mabi=lp64d "
        f"tests/corpus/asm/{name}.s -o tests/corpus/elf/{name}.o`"
    )


@pytest.mark.parametrize(
    "name",
    ["m1_config", "m2_arith", "m3_memory", "m3_permute"],
)
def test_validator_emits_listing(name):
    """validate_against_objdump.sh must produce a non-empty listing."""
    result = subprocess.run(
        [str(VALIDATOR), str(ELF_DIR / f"{name}.o")],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert "Disassembly of section .text" in result.stdout
    assert _DISASM_LINE.search(result.stdout), (
        f"no decoded instructions parsed from objdump output for {name}"
    )


# ----------------------------------------------------------------------------
# Mnemonic coverage — what binutils sees per corpus.
# ----------------------------------------------------------------------------

def test_m1_config_mnemonics():
    """M1 corpus must round-trip vsetvli / vsetivli / vsetvl."""
    found = _mnemonics(ELF_DIR / "m1_config.o")
    expected = {"vsetvli", "vsetivli", "vsetvl"}
    missing = expected - found
    assert not missing, f"M1 config missing mnemonics: {missing}"


def test_m2_arith_int_mnemonics():
    """M2 corpus must exercise the integer arithmetic family."""
    found = _mnemonics(ELF_DIR / "m2_arith.o")
    expected = {
        "vadd.vv", "vadd.vx", "vadd.vi",
        "vsub.vv", "vsub.vx", "vrsub.vx", "vrsub.vi",
        "vminu.vv", "vmin.vv", "vmaxu.vv", "vmax.vv",
        "vand.vv", "vor.vv", "vxor.vv",
        "vsll.vv", "vsrl.vv", "vsra.vv",
        "vmul.vv", "vmulh.vv", "vmulhu.vv", "vmulhsu.vv",
        "vdivu.vv", "vdiv.vv", "vremu.vv", "vrem.vv",
        "vmacc.vv", "vnmsac.vv", "vmadd.vv", "vnmsub.vv",
        "vwaddu.vv", "vwadd.vv", "vwsubu.vv", "vwsub.vv",
        "vwmul.vv", "vwmulu.vv", "vwmulsu.vv",
        "vwmaccu.vv", "vwmacc.vv",
        "vsext.vf2", "vsext.vf4", "vsext.vf8",
        "vzext.vf2", "vzext.vf4", "vzext.vf8",
    }
    missing = expected - found
    assert not missing, f"M2 int arith missing mnemonics: {missing}"


def test_m2_arith_float_mnemonics():
    """M2 corpus must exercise the float family + FMA quadrants."""
    found = _mnemonics(ELF_DIR / "m2_arith.o")
    expected = {
        "vfadd.vv", "vfsub.vv", "vfrsub.vf",
        "vfmul.vv", "vfdiv.vv", "vfrdiv.vf",
        "vfmin.vv", "vfmax.vv",
        "vfsgnj.vv", "vfsgnjn.vv", "vfsgnjx.vv",
        "vfmacc.vv", "vfnmacc.vv", "vfmsac.vv", "vfnmsac.vv",
        "vfmadd.vv", "vfnmadd.vv", "vfmsub.vv", "vfnmsub.vv",
        "vfsqrt.v", "vfrsqrt7.v", "vfrec7.v", "vfclass.v",
        "vfcvt.x.f.v", "vfcvt.xu.f.v",
        "vfcvt.f.x.v", "vfcvt.f.xu.v",
        "vfwadd.vv", "vfwsub.vv", "vfwmul.vv", "vfwmacc.vv",
    }
    missing = expected - found
    assert not missing, f"M2 float missing mnemonics: {missing}"


def test_m3_memory_unit_stride_mnemonics():
    """M3 memory: unit-stride / mask / fault-only-first / whole-register."""
    found = _mnemonics(ELF_DIR / "m3_memory.o")
    expected = {
        # Unit-stride.
        "vle8.v", "vle16.v", "vle32.v", "vle64.v",
        "vse8.v", "vse16.v", "vse32.v", "vse64.v",
        # Mask.
        "vlm.v", "vsm.v",
        # Fault-only-first.
        "vle8ff.v", "vle16ff.v", "vle32ff.v", "vle64ff.v",
        # Whole-register (note: binutils may canonicalise vl1re8.v -> vl1r.v).
        "vl1re16.v", "vl1re32.v", "vl1re64.v",
        "vl2re32.v", "vl4re32.v", "vl8re32.v",
        "vs1r.v", "vs2r.v", "vs4r.v", "vs8r.v",
    }
    missing = expected - found
    assert not missing, f"M3 unit-stride missing mnemonics: {missing}"


def test_m3_memory_strided_indexed_mnemonics():
    """M3 memory: strided + indexed (vluxei / vloxei / vsuxei / vsoxei)."""
    found = _mnemonics(ELF_DIR / "m3_memory.o")
    expected = {
        # Strided.
        "vlse8.v", "vlse16.v", "vlse32.v", "vlse64.v",
        "vsse8.v", "vsse16.v", "vsse32.v", "vsse64.v",
        # Indexed.
        "vluxei8.v", "vluxei16.v", "vluxei32.v", "vluxei64.v",
        "vloxei8.v", "vloxei16.v", "vloxei32.v", "vloxei64.v",
        "vsuxei8.v", "vsuxei16.v", "vsuxei32.v", "vsuxei64.v",
        "vsoxei8.v", "vsoxei16.v", "vsoxei32.v", "vsoxei64.v",
    }
    missing = expected - found
    assert not missing, f"M3 strided/indexed missing mnemonics: {missing}"


def test_m3_memory_segment_mnemonics():
    """M3 memory: segment unit-stride / strided / indexed (sampled nf)."""
    found = _mnemonics(ELF_DIR / "m3_memory.o")
    expected = {
        # Segment unit-stride.
        "vlseg2e8.v", "vlseg2e16.v", "vlseg2e32.v", "vlseg2e64.v",
        "vlseg4e32.v", "vlseg8e32.v",
        "vsseg2e32.v", "vsseg4e32.v", "vsseg8e32.v",
        # Segment strided.
        "vlsseg2e32.v", "vlsseg4e32.v",
        "vssseg2e32.v", "vssseg4e32.v",
        # Segment indexed.
        "vluxseg2ei32.v", "vloxseg2ei32.v",
        "vsuxseg2ei32.v", "vsoxseg2ei32.v",
    }
    missing = expected - found
    assert not missing, f"M3 segment missing mnemonics: {missing}"


def test_m3_permute_mnemonics():
    """M3 cross-lane data movement: vrgather / vslide / vcompress / viota / vid."""
    found = _mnemonics(ELF_DIR / "m3_permute.o")
    expected = {
        "vrgather.vv", "vrgather.vx", "vrgather.vi", "vrgatherei16.vv",
        "vslideup.vx", "vslideup.vi",
        "vslidedown.vx", "vslidedown.vi",
        "vslide1up.vx", "vslide1down.vx",
        "vfslide1up.vf", "vfslide1down.vf",
        "vcompress.vm",
        "viota.m", "vid.v",
    }
    missing = expected - found
    assert not missing, f"M3 permute missing mnemonics: {missing}"


# ----------------------------------------------------------------------------
# Surfacing oracle quirks — narrow tests that document toolchain behaviour.
# ----------------------------------------------------------------------------

def test_objdump_canonicalises_vl1re8_to_vl1r():
    """binutils 2.45 disassembles vl1re8.v as the canonical vl1r.v alias.

    This is a documented quirk of the GNU binutils RVV disassembler: the
    `vl<n>re8.v` whole-register loads (which are byte-EEW forms that
    semantically match `vl<n>r.v`) are printed as the unsuffixed alias.
    Ghidra's SLEIGH should accept the canonical `vl<n>r.v` mnemonic
    *and* every `vl<n>re{8,16,32,64}.v` form so the alias direction is
    a non-issue for disassembly.
    """
    found = _mnemonics(ELF_DIR / "m3_memory.o")
    assert "vl1r.v" in found, (
        "binutils 2.45 should fold vl1re8.v to vl1r.v; if this test starts "
        "failing the toolchain has changed and the surrounding doc note in "
        "PLAN.md needs updating."
    )
