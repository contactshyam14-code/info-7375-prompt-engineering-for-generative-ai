"""Pinned settings: model ID, budgets, folder paths (packet/03-action-surface.md, Budget)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

MODEL_ID = "claude-opus-5-5"
EFFORT = "medium"
MAX_OUTPUT_TOKENS = 4096
LOCAL_MODEL_ID = "qwen2.5:7b"  # default local model, served by Ollama on this computer (Apache-2.0)


def local_model() -> str:
    """The local model to use: BILLRIGHT_LOCAL_MODEL if set, else qwen2.5:7b."""
    return os.environ.get("BILLRIGHT_LOCAL_MODEL", "").strip() or LOCAL_MODEL_ID


def model_folder_name(model: str) -> str:
    """Filesystem-safe folder name for a model's recordings: 'deepseek-r1:8b' -> 'deepseek-r1_8b'."""
    import re
    return re.sub(r"[^A-Za-z0-9.-]", "_", model)


@dataclass(frozen=True)
class Budget:
    """Limits set 2026-12-15, before any code (packet/03-action-surface.md)."""
    max_steps: int = 40
    max_tokens: int = 60_000
    max_seconds: float = 120.0
    max_repeats: int = 3
    # Added 2026-12-16 after the first local-model run alternated two denied calls for 33 steps:
    max_stalled_steps: int = 8  # steps in a row with no line status change


@dataclass(frozen=True)
class Settings:
    root: Path

    def __post_init__(self):
        object.__setattr__(self, "root", Path(self.root).resolve())

    @property
    def data(self) -> Path:
        return self.root / "data"

    @property
    def cases_dir(self) -> Path:
        return self.data / "cases"

    @property
    def codes_csv(self) -> Path:
        return self.data / "codes.csv"

    @property
    def rules_json(self) -> Path:
        return self.data / "policy_rules.json"

    @property
    def prompts_dir(self) -> Path:
        return self.root / "prompts"

    @property
    def fixtures_dir(self) -> Path:
        return self.root / "fixtures" / "model"

    @property
    def my_bills(self) -> Path:
        return self.root / "my-bills"

    @property
    def evidence_dir(self) -> Path:
        return self.root / "evidence"

    def out(self, mode: str) -> Path:
        """Where a run may write: the project root (evaluation) or my-bills/out (own bill)."""
        return self.my_bills / "out" if mode == "own" else self.root


def default_settings() -> Settings:
    return Settings(Path(os.environ.get("BILLRIGHT_ROOT", Path(__file__).resolve().parent.parent)))
