"""The only module allowed to reach the network (packet/02-data-boundary.md, 'What leaves the machine').

Modes:
  replay  - answers come from fixtures/model/*.jsonl recorded from real API calls. No network.
  live    - real API call. In own-bill mode every request first passes gate G3.
  record  - live, and each request/response pair is appended to the fixture file.

The Anthropic client is constructed only after every check has passed, inside `_default_transport`.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from . import gate
from .config import Budget


class NoRecording(Exception):
    """Replay found no recorded response for this exact request."""


class G3Declined(Exception):
    """The person did not approve sending this payload (refuse, defer or no input)."""


class PayloadMismatch(Exception):
    """The request about to be sent differs from the one that was approved."""


def append_recording(fixture: Path, request: dict, response: dict, model: str) -> None:
    fixture = Path(fixture)
    fixture.parent.mkdir(parents=True, exist_ok=True)
    rec = {"request_hash": gate.payload_hash(request), "model": model,
           "recorded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "response": response}
    with fixture.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def _default_transport(request: dict) -> dict:
    import anthropic  # imported here so replay and offline runs never load the client

    client = anthropic.Anthropic()
    response = client.beta.messages.create(**request)
    return response.model_dump(mode="json", exclude_none=True)


LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}


def tool_mode_for(capabilities) -> str:
    """Native tool calling if Ollama says the model supports tools, else JSON in the reply text."""
    return "native" if "tools" in (capabilities or []) else "json"


def ollama_capabilities(model: str, host: str = "http://127.0.0.1:11434") -> list[str]:
    from urllib.parse import urlparse
    from urllib.request import Request, urlopen
    if urlparse(host).hostname not in LOCAL_HOSTS:
        raise ValueError(f"the local model must run on this computer, not {host}")
    req = Request(host.rstrip("/") + "/api/show", data=json.dumps({"model": model}).encode("utf-8"),
                  headers={"Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=10) as resp:  # noqa: S310 - host checked above
            return list(json.loads(resp.read().decode("utf-8")).get("capabilities") or [])
    except Exception:
        return []


def ollama_transport(host: str = "http://127.0.0.1:11434", timeout: float = Budget().max_seconds):
    """Transport for a model served by Ollama on THIS computer. Any other host is refused,
    so the local decider can never send data off the machine."""
    from urllib.parse import urlparse
    from urllib.request import Request, urlopen

    if urlparse(host).hostname not in LOCAL_HOSTS:
        raise ValueError(f"the local model must run on this computer, not {host}")

    def send(request: dict) -> dict:
        body = json.dumps(request).encode("utf-8")
        req = Request(host.rstrip("/") + "/api/chat", data=body, headers={"Content-Type": "application/json"})
        with urlopen(req, timeout=timeout) as resp:  # noqa: S310 - host checked above
            return json.loads(resp.read().decode("utf-8"))
    return send


class LLMClient:
    def __init__(self, mode: str, fixture_path: Path | None = None, require_g3: bool = False,
                 g3_input=input, g3_output=print, transport=None):
        if mode not in ("replay", "live", "record"):
            raise ValueError(mode)
        self.mode = mode
        self.fixture_path = Path(fixture_path) if fixture_path else None
        self.require_g3 = require_g3
        self.g3_input = g3_input
        self.g3_output = g3_output
        self.transport = transport or _default_transport
        self.g3_records: list[dict] = []
        self._replay: dict[str, list[dict]] | None = None

    # -- replay
    def _load_replay(self) -> dict[str, list[dict]]:
        if self._replay is None:
            self._replay = {}
            if self.fixture_path and self.fixture_path.exists():
                for line in self.fixture_path.read_text(encoding="utf-8").splitlines():
                    if line.strip():
                        rec = json.loads(line)
                        self._replay.setdefault(rec["request_hash"], []).append(rec)
        return self._replay

    def send(self, request: dict, approval: dict | None = None) -> dict:
        if self.mode == "replay":
            queue = self._load_replay().get(gate.payload_hash(request))
            if not queue:
                where = f"{self.fixture_path.parent.name}/{self.fixture_path.name}" if self.fixture_path else "no fixture"
                raise NoRecording(f"no recorded response for this request in {where}; "
                                  "record one with --live --record")
            return queue.pop(0)["response"]

        if self.require_g3:
            if approval is None:
                approval = gate.ask_g3(request, self.g3_input, self.g3_output)
                self.g3_records.append(approval)
            if approval.get("decision") != "approve":
                raise G3Declined(approval.get("reason") or approval.get("decision"))
            if approval.get("payload_hash") != gate.payload_hash(request):
                raise PayloadMismatch("request differs from the approved payload; ask G3 again")

        response = self.transport(request)
        if self.mode == "record" and self.fixture_path:
            append_recording(self.fixture_path, request, response, request.get("model", ""))
        return response
