# SPDX-License-Identifier: MIT
"""The fault runner (validation/faults.py) must be able to say no: only a named failing test is
a catch, and nothing is judged when the unbroken copy fails. pytest is stood in for."""

from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "validation" / "faults.py"


@pytest.fixture
def faults(monkeypatch, tmp_path):
    spec = importlib.util.spec_from_file_location("faults", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "WORK", tmp_path)
    return module


def answer(monkeypatch, faults, reply):
    """Every run of pytest gives ``reply``: (exit status, output) or an exception."""

    def run(command, **kwargs):
        if "-c" in command:  # the check of which package is imported
            return subprocess.CompletedProcess(command, 0, str(faults.WORK / "00"), "")
        if isinstance(reply, Exception):
            raise reply
        return subprocess.CompletedProcess(command, *reply, "")

    monkeypatch.setattr(faults.subprocess, "run", run)


@pytest.mark.parametrize(
    ("reply", "verdict", "noticed"),
    [
        ((0, "290 passed"), "passed", set()),
        ((1, "FAILED tests/test_state.py::test_x"), "failed", {"test_state.py"}),
        ((1, "No module named pytest"), "BREAKS", set()),
        ((2, "ERROR tests/test_state.py - SyntaxError"), "BREAKS", set()),
        ((5, "no tests ran"), "BREAKS", set()),
        (subprocess.TimeoutExpired("pytest", 300), "NOT JUDGED", set()),
    ],
)
def test_only_a_named_failing_test_is_a_catch(monkeypatch, faults, reply, verdict, noticed):
    answer(monkeypatch, faults, reply)
    got, failed = faults.run_tests(faults.WORK)
    assert got.startswith(verdict)
    assert failed == noticed


@pytest.mark.parametrize("reply", [(1, "FAILED tests/test_state.py::test_x"), (2, "ERROR")])
def test_the_unbroken_copy_must_pass(monkeypatch, capsys, faults, reply):
    answer(monkeypatch, faults, reply)
    assert faults.main() == 1
    assert "the unbroken copy fails" in capsys.readouterr().out
