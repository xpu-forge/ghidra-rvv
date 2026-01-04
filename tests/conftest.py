"""Pytest fixtures for the ghidra-rvv extension tests."""

import os
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
GHIDRA_INSTALL_DIR = Path(
    os.environ.get(
        "GHIDRA_INSTALL_DIR", "/opt/ghidra_12.0.4_PUBLIC"
    )
)
CORPUS_DIR = REPO_ROOT / "tests" / "corpus"


@pytest.fixture(scope="session")
def repo_root():
    return REPO_ROOT


@pytest.fixture(scope="session")
def ghidra_install_dir():
    if not (GHIDRA_INSTALL_DIR / "support" / "sleigh").exists():
        pytest.skip(f"Ghidra not at {GHIDRA_INSTALL_DIR}")
    return GHIDRA_INSTALL_DIR


@pytest.fixture(scope="session")
def sleigh_languages_dir():
    return REPO_ROOT / "data" / "languages"


@pytest.fixture(scope="session")
def opcodes_csv():
    return REPO_ROOT / "docs" / "opcodes.csv"


@pytest.fixture(scope="session")
def corpus_dir():
    return CORPUS_DIR
