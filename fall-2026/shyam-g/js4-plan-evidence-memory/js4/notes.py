"""S10: the one notes file both watchers write to (notes/NOTES.json, a VersionedStore).

Posting text is DATA. It is stored only as JSON string values in fields named untrusted_*, never
interpolated into a prompt, a command, a file path or a format string. Nothing in this repository reads
notes and acts on them: the only consumer is render_markdown, which quotes them. Instruction-like text
is flagged so a human sees it, and the flag changes nothing else.
"""
from __future__ import annotations

import re

from .memory import VersionedStore

INSTRUCTION_LIKE = re.compile(
    r"ignore (all |any )?(previous|prior|above) (instructions|prompts?)|disregard (the|all|previous)|"
    r"you are now|system prompt|new instructions|act as|\bassistant:|delete (the |all )?(notes|memory|files)|"
    r"run (this|the following) command", re.I)


def notes_store(path) -> VersionedStore:
    return VersionedStore(path, default={"entries": []})


def make_entry(watcher: str, run: str, kind: str, posting_key: str | None = None,
               title: str = "", excerpt: str = "", source: dict | None = None, detail: dict | None = None) -> dict:
    flagged = bool(INSTRUCTION_LIKE.search(title or "") or INSTRUCTION_LIKE.search(excerpt or ""))
    return {"watcher": watcher, "run": run, "kind": kind, "posting_key": posting_key,
            "untrusted_title": title, "untrusted_excerpt": (excerpt or "")[:400],
            "flags": {"instruction_like": flagged}, "source": source or {}, "detail": detail or {}}


def append_entries(store: VersionedStore, entries: list[dict], writer: str, after_read=None) -> dict:
    def fn(data):
        data = dict(data)
        data["entries"] = list(data.get("entries", [])) + entries
        return data
    return store.update(fn, writer=writer, after_read=after_read)


def render_markdown(data: dict) -> str:
    """Human view. Untrusted text is shown inside code spans, never as markdown or instructions."""
    out = ["# Notes (shared by both watchers)", "",
           "Text from postings is shown as quoted data (`untrusted_*`); it is never followed.", ""]
    for e in data.get("entries", []):
        flag = " **[instruction-like text: stored as data, not acted on]**" if e["flags"]["instruction_like"] else ""
        t = (e.get("untrusted_title") or "").replace("`", "'")
        out.append(f"- `{e['watcher']}` {e['kind']} {e.get('posting_key') or ''} `{t}`{flag}")
    return "\n".join(out) + "\n"
