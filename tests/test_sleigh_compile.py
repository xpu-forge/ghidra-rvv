"""Verify every RVV slaspec compiles cleanly with the bundled SLEIGH tool."""

import subprocess


def test_sleigh_compiles_cleanly(ghidra_install_dir, sleigh_languages_dir):
    """`sleigh -a data/languages` must return 0 with no compile failures."""
    result = subprocess.run(
        [
            str(ghidra_install_dir / "support" / "sleigh"),
            "-a",
            str(sleigh_languages_dir),
        ],
        capture_output=True,
        text=True,
        timeout=180,
    )
    combined = result.stdout + result.stderr
    assert result.returncode == 0, (
        "sleigh -a failed:\nSTDOUT:\n"
        f"{result.stdout}\nSTDERR:\n{result.stderr}"
    )
    assert "failed to compile" not in combined, (
        f"At least one slaspec failed:\n{combined}"
    )
    assert "languages successfully compiled" in combined, (
        f"sleigh did not report success:\n{combined}"
    )


def test_all_six_variants_compile(ghidra_install_dir, sleigh_languages_dir):
    """Spot-check that all six expected variant slaspecs are present and compile.

    We rely on the wildcard `sleigh -a` run from
    test_sleigh_compiles_cleanly to do the actual compile; here we just
    confirm the .sla output files exist after the wildcard run.
    """
    expected = [
        "rvv_1_0.sla",
        "rvv_sifive.sla",
        "rvv_andes.sla",
        "rvv_esperanto.sla",
        "rvv_thead.sla",
        "rvv_matrix.sla",
    ]
    # Trigger compile.
    subprocess.run(
        [
            str(ghidra_install_dir / "support" / "sleigh"),
            "-a",
            str(sleigh_languages_dir),
        ],
        capture_output=True,
        text=True,
        timeout=180,
    )
    missing = [n for n in expected if not (sleigh_languages_dir / n).exists()]
    assert not missing, f"Expected compiled .sla files missing: {missing}"
