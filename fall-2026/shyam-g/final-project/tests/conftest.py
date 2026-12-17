"""Shared fixtures for the BillRight contract tests.

Written by Claude on 2026-12-15 at the builder's request, BEFORE any implementation
(see SOURCES.md). Each test names the CONTRACT.md item or failure case it pins down.
"""
from __future__ import annotations

import json
import shutil
import socket
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from billright.config import Settings  # noqa: E402


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """A throwaway project root holding copies of the data. The held-out set is NOT copied:
    tests never read it (it is sealed for the one reported evaluation run)."""
    shutil.copytree(ROOT / "data", tmp_path / "data",
                    ignore=shutil.ignore_patterns("heldout", "heldout.SEAL.json"))
    shutil.copytree(ROOT / "prompts", tmp_path / "prompts")
    (tmp_path / "fixtures" / "model").mkdir(parents=True)
    return tmp_path


@pytest.fixture
def settings(root: Path) -> Settings:
    return Settings(root)


class NetworkBlocked(RuntimeError):
    pass


@pytest.fixture
def no_network(monkeypatch):
    """Any attempt to open a network connection fails the test."""
    def deny(*args, **kwargs):
        raise NetworkBlocked("network access attempted")
    monkeypatch.setattr(socket.socket, "connect", deny)
    monkeypatch.setattr(socket, "create_connection", deny)
    return deny


def dev_case_paths(root: Path) -> list[Path]:
    return sorted((root / "data" / "cases" / "dev").glob("*.json"))


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def expected_set(case: dict) -> set:
    return {(x["rule"], tuple(x["bill_lines"]), x["amount"]) for x in case["expected"]["issues"]}


def issue_set(issues) -> set:
    out = set()
    for i in issues:
        bill = tuple(b for b in i.bill_lines if b != "TOTAL")
        out.add((i.rule, bill, f"{i.amount:.2f}"))
    return out


class Answers:
    """Scripted answers for a gate prompt. Raises EOFError when it runs out (= no input)."""
    def __init__(self, *answers: str):
        self.answers = list(answers)
        self.prompts: list[str] = []

    def __call__(self, prompt: str = "") -> str:
        self.prompts.append(prompt)
        if not self.answers:
            raise EOFError
        return self.answers.pop(0)
