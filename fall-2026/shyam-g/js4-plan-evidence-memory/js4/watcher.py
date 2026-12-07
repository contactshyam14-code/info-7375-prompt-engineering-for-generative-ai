"""One watcher, steps S0-S11 of PLAN.md, for one (ATS, board).

A watcher run writes runs/<run>/<watcher>/... and touches shared state only through the
VersionedStore (state/seen.json) and the notes store (notes/NOTES.json).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import html
import json
import pathlib
import re
import time

from . import checks, filter as jfilter, notes, providers
from .memory import VersionedStore
from .policy import Policy

ROOT = pathlib.Path(__file__).resolve().parent.parent


def now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


class Budget:
    def __init__(self, cfg: dict):
        self.cfg, self.used = cfg, {"requests": 0, "claude_calls": 0}
        self.t0 = time.monotonic()

    def take(self, name: str, limit_key: str) -> bool:
        if self.used[name] >= self.cfg[limit_key] or time.monotonic() - self.t0 > self.cfg["max_seconds"]:
            return False
        self.used[name] += 1
        return True


class Watcher:
    def __init__(self, spec: dict, run_dir: pathlib.Path, run_label: str, state: VersionedStore,
                 notes_store: VersionedStore, budgets: dict, policy: Policy, seeded: bool,
                 seeded_fetched_at: str | None, use_claude: bool, live_checks: bool = True,
                 after_read=None, raw_override: pathlib.Path | None = None, log=print):
        self.spec, self.name = spec, spec["name"]
        self.source = f"{spec['ats']}-{spec['board']}"
        self.dir = run_dir / self.name
        self.run_label, self.state, self.notes = run_label, state, notes_store
        self.budget, self.policy = Budget(budgets), policy
        self.seeded, self.seeded_fetched_at = seeded, seeded_fetched_at
        self.use_claude, self.live_checks = use_claude, live_checks
        self.after_read, self.raw_override, self.log = after_read, raw_override, log
        self.report = {"watcher": self.name, "source": self.source, "run": run_label, "seeded": seeded,
                       "stops": [], "refusals": [], "not_run": []}

    def key(self, pid) -> str:
        return f"{self.spec['ats']}:{self.spec['board']}:{pid}"

    def write(self, rel: str, obj) -> pathlib.Path:
        p = self.dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(obj if isinstance(obj, str) else json.dumps(obj, indent=1, ensure_ascii=False),
                     encoding="utf-8")
        return p

    def get(self, url: str) -> bytes | None:
        d = self.policy.check_request(url, "GET")
        if not d.allowed:
            self.report["refusals"].append(f"REFUSED: {url}: {d.reason}")
            return None
        for attempt in (1, 2):
            if not self.budget.take("requests", "max_requests"):
                self.report["stops"].append(f"STOPPED: budget max_requests/max_seconds at {url}")
                return None
            try:
                return providers.http_get(url, self.budget.cfg["request_timeout_seconds"])
            except providers.Transient as e:
                if attempt == 2:
                    self.report["stops"].append(f"STOPPED: transient after 1 retry: {url}: {e}")
                    return None
                time.sleep(self.budget.cfg["retry_backoff_seconds"])     # the retry differs: it waits
            except providers.Permanent as e:
                self.report["stops"].append(f"STOPPED: permanent: {url}: {e}")
                return None

    # ------------------------------------------------------------------ the run
    def run(self) -> dict:
        url_fn, parse_fn = providers.PROVIDERS[self.spec["ats"]]
        list_url = url_fn(self.spec["board"])

        # S1 read memory
        version_read, mem = self.state.read()
        mine = {k: v for k, v in mem.get("postings", {}).items() if k.startswith(self.key(""))}
        remembered_live = {k.rsplit(":", 1)[1] for k, v in mine.items() if v["status"] == "live"}
        self.write("memory_before.json", {"version": version_read,
                                          "ids": sorted(k.rsplit(":", 1)[1] for k in mine)})
        self.report["memory_version_read"] = version_read

        # S2 fetch (or SEEDED: a saved earlier response)
        if self.seeded:
            body = pathlib.Path(self.raw_override).read_bytes()
            fetched_at, status = self.seeded_fetched_at, "SEEDED (saved response)"
        else:
            body = self.get(list_url)
            fetched_at, status = now(), 200
            if body is None:
                return self.finish(None)
        raw = self.write(f"raw/{self.source}.json", "")
        raw.write_bytes(body)
        meta = {"url": list_url, "http_status": status, "fetched_at": fetched_at, "seeded": self.seeded,
                "sha256": hashlib.sha256(body).hexdigest(), "bytes": len(body)}
        self.write(f"raw/{self.source}.meta.json", meta)

        # S3 parse + edge S2->S3, S3->S4
        try:
            postings = parse_fn(body)
        except providers.Permanent as e:
            self.report["stops"].append(f"STOPPED: edge S2->S3 failed: {e}")
            return self.finish(None)
        ids = [p["id"] for p in postings]
        if len(set(ids)) != len(ids) or not all(ids):
            self.report["stops"].append("STOPPED: edge S3->S4 failed: ids empty or not unique")
            return self.finish(None)
        src = {"url": list_url, "fetched_at": fetched_at, "seeded": self.seeded, "run": self.run_label}

        # S4 diff
        cur = set(ids)
        known = {k.rsplit(":", 1)[1] for k in mine}
        diff = {"baseline": version_read == 0 or not mine,
                "new_to_memory": sorted(cur - known) if mine else [],
                "still_listed": sorted(cur & remembered_live),
                "missing": sorted(remembered_live - cur)}
        self.write("diff.json", diff)

        # S5 liveness for remembered-live postings that are no longer listed
        liveness = {}
        todo = diff["missing"][: self.budget.cfg["max_liveness_checks"]]
        for pid in diff["missing"][len(todo):]:
            liveness[pid] = {"verdict": "unknown", "why": "budget max_liveness_checks"}
        for pid in todo:
            if self.seeded:
                liveness[pid] = {"verdict": "unknown", "why": "SEEDED run: no network"}
                continue
            url = checks.posting_url(self.source, pid)
            d = self.policy.check_request(url)
            if not d.allowed or not self.budget.take("requests", "max_requests"):
                liveness[pid] = {"verdict": "unknown", "why": "refused or budget"}
                continue
            try:
                code = checks.http_status(url, self.budget.cfg["request_timeout_seconds"])
            except Exception as e:
                code = None
            liveness[pid] = {"url": url, "http_status": code, "fetched_at": now(),
                             "verdict": "gone" if code == 404 else "live" if code == 200 else "unknown"}
        self.write("liveness.json", liveness)

        # S6 filter (JS3 FILTER.md v1.2.0) on postings that are new, or all of them on a baseline
        rules = jfilter.load_rules(ROOT / "FILTER.md")
        consider = postings if diff["baseline"] else [p for p in postings if p["id"] in set(diff["new_to_memory"])]
        # JS3 corpus shape: location is a string, content is plain text
        decisions = [{"id": p["id"], "title": p["title"],
                      **jfilter.decide({"title": p["title"], "location": p["location"]["name"],
                                        "content": _plain(p["content"])}, rules)} for p in consider]
        self.write("decisions.json", decisions)
        kept = [p for p, d in zip(consider, decisions) if d.get("decision") == "keep"]

        # S7 the generator: Claude reads each kept posting and states claims
        claims = self.generate(kept)

        # summary written by the watcher (its numbers are claims too; S8 recounts them from raw/)
        summary = {"listed": len(postings), "new_to_memory": len(diff["new_to_memory"]),
                   "still_listed": len(diff["still_listed"]), "missing_from_list": len(diff["missing"]),
                   "confirmed_gone": sum(1 for v in liveness.values() if v["verdict"] == "gone"),
                   "kept_by_filter": len(kept)}
        self.write("summary.json", summary)
        count_claims = [{"type": "count", "field": "listed", "source": self.source, "value": summary["listed"]}]
        if not diff["baseline"]:
            count_claims.append({"type": "count", "field": "new_to_memory", "source": self.source,
                                 "value": summary["new_to_memory"]})

        # S8 checks against the source
        results = [checks.run_check(c, self.dir) for c in count_claims]
        for c in claims:
            if c["type"] == "live" and not self.live_checks:
                results.append({"verdict": "insufficient", "claim": c, "evidence": "live check not run (SEEDED)"})
                continue
            if c["type"] == "live" and not self.budget.take("requests", "max_requests"):
                results.append({"verdict": "insufficient", "claim": c, "evidence": "budget: live check not run"})
                continue
            results.append(checks.run_check(c, self.dir))
        self.write("checks.json", results)

        # S9 memory (CAS, one rebase on the newer version)
        def apply(data):
            data = json.loads(json.dumps(data)) if data else {"postings": {}}
            ps = data.setdefault("postings", {})
            by_id = {p["id"]: p for p in postings}
            for pid in cur:
                e = ps.setdefault(self.key(pid), {"title": by_id[pid]["title"], "first_seen": fetched_at,
                                                  "observations": []})
                e["status"] = "live"
                e["last_listed"] = fetched_at
                e["observations"].append({"claim": "listed", "value": True, "step": "S2", **src})
            for pid, lv in liveness.items():
                e = ps.get(self.key(pid))
                if e is None:
                    continue
                e["status"] = lv["verdict"] if lv["verdict"] != "unknown" else e["status"]
                e["observations"].append({"claim": "liveness", "value": lv["verdict"], "step": "S5",
                                          "url": lv.get("url"), "http_status": lv.get("http_status"),
                                          "fetched_at": lv.get("fetched_at"), "why": lv.get("why"),
                                          "seeded": self.seeded, "run": self.run_label})
            return data
        res = self.state.update(apply, writer=self.name, max_rebases=self.budget.cfg["max_cas_rebases"],
                                after_read=self.after_read, start=(version_read, mem))
        self.report["memory_write"] = res
        if not res["ok"]:
            self.report["stops"].append("STOPPED: stale write, memory not saved")

        # S10 notes (same CAS rule)
        entries = [notes.make_entry(self.name, self.run_label, "run_summary", source=src, detail=summary)]
        for p in kept:
            entries.append(notes.make_entry(self.name, self.run_label, "kept_posting", self.key(p["id"]),
                                            title=p["title"], excerpt=_plain(p["content"])[:400], source=src))
        for pid, lv in liveness.items():
            if lv["verdict"] == "gone":
                entries.append(notes.make_entry(self.name, self.run_label, "fresh_is_not_true", self.key(pid),
                                                title=mine.get(self.key(pid), {}).get("title", ""),
                                                source={"url": lv["url"], "fetched_at": lv["fetched_at"]},
                                                detail={"memory_said": "live", "source_said": f"HTTP {lv['http_status']}"}))
        nres = notes.append_entries(self.notes, entries, self.name, after_read=self.after_read)
        self.report["notes_write"] = nres
        if not nres["ok"]:
            self.report["stops"].append("STOPPED: stale notes write, notes not saved")
        return self.finish({"summary": summary, "checks": results, "diff_sizes": {k: (len(v) if isinstance(v, list) else v) for k, v in diff.items()}})

    # ------------------------------------------------------------------ S7
    def generate(self, kept: list[dict]) -> list[dict]:
        claims = []
        if not self.use_claude:
            self.report["not_run"].append("S7 (Claude) not run: --no-claude")
            return claims
        template = (ROOT / "prompts" / "claims.txt").read_text(encoding="utf-8")
        for p in kept:
            if not self.budget.take("claude_calls", "max_claude_calls"):
                self.report["not_run"].append(f"S7 skipped for {p['id']}: budget max_claude_calls")
                continue
            raw_item = _raw_item(self.dir / "raw" / f"{self.source}.json", p["id"])
            published = raw_item.get("first_published") or (
                dt.datetime.fromtimestamp(raw_item["createdAt"] / 1000, dt.timezone.utc).date().isoformat()
                if raw_item.get("createdAt") else None)
            body = (f"Title: {p['title']}\nLocation: {p['location']['name']}\n"
                    f"Published (from board data): {published}\n\n{_plain(p['content'])}")
            prompt = template.replace("{POSTING}", body[:12000])
            self.write(f"claude/{p['id']}.prompt.txt", prompt)
            try:
                from .claude_cli import ask_claude
                answer = ask_claude(prompt, timeout=180)
            except Exception as e:
                self.report["not_run"].append(f"S7 failed for {p['id']}: {e}")
                continue
            self.write(f"claude/{p['id']}.response.txt", answer)
            m = re.search(r"\{.*\}", answer, re.S)
            try:
                j = json.loads(m.group(0)) if m else None
            except json.JSONDecodeError:
                j = None
            if not j:
                self.report["not_run"].append(f"S7 response for {p['id']} was not JSON")
                continue
            base = {"source": self.source, "id": p["id"], "by": "claude -p (S7)"}
            claims += [{**base, "type": "live", "value": True},
                       {**base, "type": "location", "value": j.get("location")},
                       {**base, "type": "work_auth", "value": j.get("work_authorization"),
                        "quote": j.get("work_authorization_quote")},
                       {**base, "type": "pay", "value": j.get("pay")},
                       {**base, "type": "recently_published", "value": j.get("first_published")}]
            if j.get("remote") is not None:
                claims.append({**base, "type": "remote", "value": j.get("remote")})
        return claims

    def finish(self, result) -> dict:
        self.report["result"] = result
        self.report["budget_used"] = self.budget.used
        self.write("report.json", self.report)
        return self.report


def _plain(s: str) -> str:
    t = html.unescape(html.unescape(s or ""))
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def _raw_item(path: pathlib.Path, pid: str) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    items = data["jobs"] if isinstance(data, dict) else data
    return next((i for i in items if str(i.get("id")) == str(pid)), {})
