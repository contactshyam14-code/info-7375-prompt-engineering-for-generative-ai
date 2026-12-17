"""Static, self-contained HTML view of one run's trace (no external assets, no network)."""
from __future__ import annotations

import html
import json
from pathlib import Path

CSS = """
:root{--teal:#0F766E;--bg:#F8FAFC;--ink:#1E293B;--amber:#B45309;--red:#B91C1C;--green:#15803D;--indigo:#4338CA;--line:#E2E8F0;--muted:#475569}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
header{background:var(--teal);color:#fff;padding:20px 28px}header h1{margin:0;font-size:22px;letter-spacing:.2px}
header p{margin:4px 0 0;opacity:.9}main{max-width:1100px;margin:0 auto;padding:24px 28px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin-bottom:24px}
.card{background:#fff;border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.card .k{font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:.5px}.card .v{font-size:20px;font-weight:600}
h2{font-size:17px;margin:28px 0 10px;color:var(--teal)}
table{width:100%;border-collapse:collapse;background:#fff;border:1px solid var(--line);border-radius:10px;overflow:hidden}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top;font-size:14px}
th{background:#F1F5F9;font-weight:600}code{font:13px ui-monospace,Consolas,monospace;white-space:pre-wrap;word-break:break-word}
.pill{display:inline-block;padding:1px 8px;border-radius:999px;font-size:12px;font-weight:600;color:#fff}
.ok{background:var(--green)}.flag{background:var(--amber)}.bad{background:var(--red)}.gate{background:var(--indigo)}.neutral{background:var(--muted)}
.note{color:var(--muted);font-size:13px}
"""

EXIT_CLASS = {"complete": "ok", "reconciliation_mismatch": "bad", "loop_detected": "bad"}


def _pill(text: str, cls: str) -> str:
    return f'<span class="pill {cls}">{html.escape(text)}</span>'


def _code(obj) -> str:
    return f"<code>{html.escape(json.dumps(obj, ensure_ascii=False) if not isinstance(obj, str) else obj)}</code>"


def render(run_dir: Path) -> Path:
    run_dir = Path(run_dir)
    events = [json.loads(l) for l in (run_dir / "trace.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    start = next((e for e in events if e["kind"] == "start"), {})
    loaded = next((e for e in events if e["kind"] == "loaded"), {})
    end = next((e for e in reversed(events) if e["kind"] == "exit"), {})
    exit_ = end.get("exit", "unfinished")
    steps: dict[int, dict] = {}
    for e in events:
        if "step" in e:
            steps.setdefault(e["step"], {}).setdefault(e["kind"], e)
    gates = [e for e in events if e["kind"] in ("gate", "decider_switch", "submit")]

    cards = [("Exit", _pill(exit_, EXIT_CLASS.get(exit_, "flag" if exit_.startswith("budget") else "neutral"))),
             ("Case", html.escape(str(loaded.get("case_id", start.get("input", "?"))))),
             ("Decider", html.escape(str(end.get("decider", start.get("decider", "?"))))),
             ("Steps", str(end.get("steps", 0))), ("Tokens", str(end.get("tokens", 0))),
             ("Issues flagged", str(len(end.get("issues", []))))]
    out = ["<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\">",
           f"<title>BillRight trace: {html.escape(run_dir.name)}</title><style>{CSS}</style></head><body>",
           "<header><h1>BillRight run trace</h1>",
           f"<p>{html.escape(run_dir.name)} &middot; mode: {html.escape(str(start.get('mode', '?')))}</p></header><main>",
           '<div class="cards">' + "".join(f'<div class="card"><div class="k">{k}</div><div class="v">{v}</div></div>'
                                          for k, v in cards) + "</div>"]
    if end.get("reason"):
        out.append(f'<p class="note">Why it stopped: {html.escape(end["reason"])}</p>')

    out.append("<h2>Flagged issues (amounts recomputed by code)</h2>")
    if end.get("issues"):
        out.append("<table><tr><th>Rule</th><th>Bill line</th><th>EOB line</th><th>Amount</th></tr>")
        for i in end["issues"]:
            out.append(f"<tr><td>{_pill(i['rule'], 'flag')}</td><td>{html.escape(', '.join(i['bill_lines']) or 'total')}</td>"
                       f"<td>{html.escape(', '.join(i['eob_lines']) or '-')}</td><td>${html.escape(i['amount'])}</td></tr>")
        out.append("</table>")
    else:
        out.append('<p class="note">None.</p>')
    if end.get("disagreements"):
        out.append("<h2>Lines the decider cleared but the arithmetic would flag</h2>")
        out.append(_code(end["disagreements"]))

    if gates:
        out.append("<h2>Human gates and what followed</h2><table><tr><th>Event</th><th>Decision</th><th>Detail</th></tr>")
        for g in gates:
            if g["kind"] == "gate":
                label = g.get("gate", "gate")
                dec = g.get("decision", "?")
                cls = "ok" if dec == "approve" else ("bad" if dec in ("refuse", "declined") else "flag")
                detail = []
                if g.get("draft_id"):
                    detail.append(f"draft {g['draft_id']}")
                if g.get("view_hash"):
                    detail.append(f"bound to view hash {g['view_hash'][:16]}…")
                if g.get("reason"):
                    detail.append(f"reason: {g['reason']}")
            elif g["kind"] == "submit":
                label, dec = "submit", ("allowed" if g.get("allowed") else "denied")
                cls = "ok" if g.get("allowed") else "bad"
                detail = [g.get("reason", "")]
            else:
                label, dec, cls = "switch", f"to {g.get('to', '?')}", "flag"
                detail = [g.get("reason", "")]
            out.append(f"<tr><td>{_pill(label, 'gate')}</td><td>{_pill(dec, cls)}</td>"
                       f"<td>{html.escape(' · '.join(d for d in detail if d))}</td></tr>")
        out.append("</table>")

    out.append("<h2>Every step: proposal, policy decision, result</h2>")
    out.append("<table><tr><th>#</th><th>Focus</th><th>Proposed</th><th>Policy</th><th>Result / check</th></tr>")
    for n in sorted(steps):
        s = steps[n]
        p, pol = s.get("proposal", {}), s.get("policy", {})
        res = s.get("check") or s.get("tool_result")
        allowed = pol.get("allowed")
        pol_html = _pill("allowed", "ok") if allowed else (_pill("denied", "bad") + f"<br><span class='note'>{html.escape(pol.get('reason', ''))}</span>" if pol else "-")
        if s.get("check") and not s["check"].get("ok"):
            res_html = _pill("arithmetic disagrees", "bad") + "<br>" + _code(s["check"].get("reason", ""))
        else:
            res_html = _code((res or {}).get("result", {k: v for k, v in (res or {}).items() if k not in ("seq", "t", "kind", "step")})) if res else "-"
        out.append(f"<tr><td>{n}</td><td>{html.escape(str(p.get('focus', '')))}</td>"
                   f"<td><b>{html.escape(str(p.get('tool', '')))}</b><br>{_code(p.get('args', {}))}</td>"
                   f"<td>{pol_html}</td><td>{res_html}</td></tr>")
    out.append("</table>")
    out.append('<p class="note">Generated from trace.jsonl by billright view. Synthetic data unless this is your own-bill run.</p>')
    out.append("</main></body></html>")
    target = run_dir / "trace.html"
    target.write_text("\n".join(out), encoding="utf-8")
    return target
