"""Command line (packet/04-plan.md, Toolchain).

  billright case <path> [--decider rules|local|claude] [--live] [--record]
  billright mine <path> [--local | --live]
  billright eval --split dev|heldout [--decider rules|local|claude] [--live] [--record]
  billright view <run-dir>
  billright ui [--port 8765]
  billright clean | forget
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

from . import evaluate, gate, letter, loop, tools, viewer
from .config import MODEL_ID, Settings, default_settings, local_model, model_folder_name
from .deciders import LLMDecider, LocalDecider, RuleDecider
from .llm import LLMClient, NoRecording, ollama_capabilities, ollama_transport, tool_mode_for
from .trace import Trace


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="billright", description="Check a medical bill against its EOB.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("case", help="audit a synthetic case from data/cases/")
    c.add_argument("path")
    c.add_argument("--decider", choices=["rules", "local", "claude"], default="rules")
    c.add_argument("--live", action="store_true", help="call the model (default: replay recordings)")
    c.add_argument("--record", action="store_true", help="with --live: save responses to fixtures/model/")
    c.add_argument("--local-model", help="Ollama model for --decider local (default: BILLRIGHT_LOCAL_MODEL or qwen2.5:7b)")
    m = sub.add_parser("mine", help="audit your own bill from my-bills/ (offline unless --live)")
    m.add_argument("path")
    m.add_argument("--local", action="store_true", help="use the local model on this computer (nothing leaves it)")
    m.add_argument("--local-model", help="Ollama model for --local")
    m.add_argument("--live", action="store_true", help="use Claude, after you approve each payload (gate G3)")
    e = sub.add_parser("eval", help="score a split against ground truth")
    e.add_argument("--split", choices=["dev", "heldout"], required=True)
    e.add_argument("--decider", choices=["rules", "local", "claude"], default="rules")
    e.add_argument("--live", action="store_true")
    e.add_argument("--record", action="store_true")
    e.add_argument("--local-model", help="Ollama model for --decider local")
    v = sub.add_parser("view", help="write trace.html for a run")
    v.add_argument("run_dir")
    u = sub.add_parser("ui", help="open the local web app (this computer only)")
    u.add_argument("--port", type=int, default=8765)
    u.add_argument("--no-browser", action="store_true")
    sub.add_parser("clean", help="delete runs/, drafts/, outbox/, approvals/ (never my-bills/)")
    sub.add_parser("forget", help="delete my-bills/out/ after asking")
    return ap


def load_dotenv(path: Path) -> bool:
    """Read KEY=value lines from .env into the environment, without overriding what is set.
    Only used with --live. The file is git-ignored; its values are never printed."""
    if not path.is_file():
        return False
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and value and key not in os.environ:
            os.environ[key] = value
    return True


def _llm(settings: Settings, case_id: str, live: bool, record: bool, provider: str = "claude",
         model: str | None = None, **kw) -> LLMClient:
    if provider == "local":
        folder = settings.fixtures_dir / "local" / model_folder_name(model or local_model())
    else:
        folder = settings.fixtures_dir
    mode = ("record" if record else "live") if live else "replay"
    if provider == "local" and live:
        kw.setdefault("transport", ollama_transport())
    return LLMClient(mode, fixture_path=folder / f"{case_id}.jsonl", **kw)


def _local_tool_mode(model: str, live: bool, settings: Settings) -> str:
    """Live: ask Ollama whether the model supports tools. Replay: use what the recordings were made with."""
    folder = settings.fixtures_dir / "local" / model_folder_name(model)
    marker = folder / "tool_mode.txt"
    if live:
        mode = tool_mode_for(ollama_capabilities(model))
        folder.mkdir(parents=True, exist_ok=True)
        marker.write_text(mode + "\n", encoding="utf-8")
        return mode
    return marker.read_text(encoding="utf-8").strip() if marker.exists() else "native"


def _decider(name: str, settings: Settings, case_id: str, live: bool, record: bool, local: str | None = None):
    if name == "claude":
        return LLMDecider(_llm(settings, case_id, live, record), settings)
    if name == "local":
        model = local or local_model()
        return LocalDecider(_llm(settings, case_id, live, record, provider="local", model=model), settings,
                            model=model, tool_mode=_local_tool_mode(model, live, settings))
    return RuleDecider()


def _report(r: loop.Result) -> str:
    lines = [f"Result: {r.exit}" + (f" ({r.reason})" if r.reason else ""),
             f"Decider: {r.decider} · steps: {r.steps} · tokens: {r.tokens}"]
    if r.issues:
        lines.append("Possible issues worth asking about (amounts computed by code):")
        for i in r.issues:
            where = ", ".join(i.bill_lines) or "bill total"
            lines.append(f"  - {i.rule} on {where}: ${i.amount:.2f}")
    elif r.exit == "complete":
        lines.append("No discrepancies found between the bill and the EOB.")
    if r.disagreements:
        lines.append(f"Note: {len(r.disagreements)} line(s) were cleared although the arithmetic would flag them.")
    lines.append("Not medical, legal or financial advice. Your provider and insurer are the authority on your bill.")
    lines.append(f"Trace: {r.trace_path}")
    return "\n".join(lines)


def _after_run(r: loop.Result, settings: Settings, input_fn, output_fn) -> None:
    out = settings.out(r.mode)
    (r.run_dir / "report.txt").write_text(_report(r) + "\n", encoding="utf-8")
    output_fn(_report(r))
    if r.exit != "complete" or not r.issues:
        return
    draft = letter.draft_letter(r.case, r.issues, out / "drafts", run_id=r.run_dir.name)
    record = gate.ask_g1(draft, out / "approvals", input_fn=input_fn, output_fn=output_fn)
    trace = Trace(r.run_dir)
    trace.event("gate", gate="G1", draft_id=draft["draft_id"], decision=record["decision"],
                reason=record["reason"], view_hash=record["view_hash"])
    if record["decision"] == "approve":
        d = tools.submit_letter(draft["draft_id"], settings, r.mode)
        trace.event("submit", draft_id=draft["draft_id"], allowed=d.allowed, reason=d.reason)
        output_fn(("Letter " + d.reason + ". BillRight did not send it: you send it.") if d.allowed
                  else f"Not submitted: {d.reason}")


def main(argv=None, input_fn=input, output_fn=print, settings: Settings | None = None) -> int:
    a = _parser().parse_args(argv)
    settings = settings or default_settings()
    if getattr(a, "live", False):
        load_dotenv(settings.root / ".env")

    if a.cmd in ("case", "mine"):
        path = Path(a.path)
        if a.cmd == "mine":
            if a.local:
                model = a.local_model or local_model()
                decider = LocalDecider(LLMClient("live", transport=ollama_transport()), settings, model=model,
                                       tool_mode=tool_mode_for(ollama_capabilities(model)))
            elif a.live:
                client = LLMClient("live", require_g3=True, g3_input=input_fn, g3_output=output_fn)
                decider = LLMDecider(client, settings)
            else:
                decider = RuleDecider()
            r = loop.run(path, decider, mode="own", settings=settings, fallback=RuleDecider())
        else:
            decider = _decider(a.decider, settings, path.stem, a.live, a.record, a.local_model)
            try:
                r = loop.run(path, decider, settings=settings)
            except NoRecording as e:
                output_fn(f"No recorded model responses for this case: {e}\n"
                          f"Use --decider rules, or record with --decider {a.decider} --live --record.")
                return 2
        _after_run(r, settings, input_fn, output_fn)
        return 0 if r.exit == "complete" else 1

    if a.cmd == "eval":
        decider_label = a.decider
        if a.decider in ("claude", "local"):
            local = a.local_model or local_model()

            def factory(case):
                return _decider(a.decider, settings, case["case_id"], a.live, a.record, local)
            mode_label = ("live+record" if a.record else "live") if a.live else "replay"
            model = MODEL_ID if a.decider == "claude" else local
            if a.decider == "local":
                decider_label = f"local-{model_folder_name(local)}"
        else:
            def factory(case):
                return RuleDecider()
            mode_label, model = "rules (no model)", None
        try:
            rep = evaluate.run_eval(a.split, factory, decider_label, settings, mode_label=mode_label, model=model)
        except (RuntimeError, NoRecording) as e:
            output_fn(f"Evaluation not run: {e}")
            return 2
        output_fn(evaluate.to_markdown(rep))
        output_fn("Written: " + ", ".join(rep["written"]))
        return 0

    if a.cmd == "view":
        target = viewer.render(Path(a.run_dir))
        output_fn(f"Wrote {target}")
        return 0

    if a.cmd == "ui":
        from . import ui
        server = ui.make_server(ui.App(settings), a.port)
        url = f"http://127.0.0.1:{a.port}/"
        output_fn(f"BillRight is running at {url} (this computer only). Press Ctrl+C to stop.")
        if not a.no_browser:
            import webbrowser
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()
        return 0

    if a.cmd == "clean":
        removed = tools.clean(settings)
        output_fn("Removed: " + (", ".join(removed) or "nothing") + ". my-bills/ was not touched.")
        return 0

    if a.cmd == "forget":
        target = settings.my_bills / "out"
        if not target.exists():
            output_fn("Nothing to forget.")
            return 0
        try:
            answer = input_fn(f"Delete {target} (your reports, drafts and traces)? Type y to confirm: ").strip().lower()
        except EOFError:
            answer = ""
        if answer == "y":
            shutil.rmtree(target)
            output_fn("Deleted. Your own template files in my-bills/ were kept.")
        else:
            output_fn("Kept.")
        return 0
    return 2


def entry() -> None:
    # Windows consoles often default to cp1252; never crash on a character like "≥".
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    sys.exit(main())


if __name__ == "__main__":
    entry()
