"""The JS5 screen (APPROVAL.md section 5). Runs on what the JS3 filter keeps.

screen(posting_text, title, constraints) -> {"outcome": "pass"|"skip"|"escalate", "rule", "detail", "notes"}

Rules, in order:
  authorization          posting refuses sponsorship and the persona needs it        -> skip
  authorization_unclear  posting talks about visas/sponsorship but neither way        -> escalate
  discipline_title       title names another discipline (mechanical, software, ...)   -> skip
  degree_field           degree lines name only engineering/science fields            -> skip
"""
from __future__ import annotations

import html
import re

VERSION = "1.0.2"  # 1.0.2 (2026-12-13): negation must govern "sponsor" within 3 words (review finding 6); 1.0.1  # 1.0.1 (2026-12-11): degree window stops at a sentence end (eval R-KW-3)


def plain(s: str) -> str:
    t = html.unescape(html.unescape(s or ""))
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", t).strip()


# ---------- work authorization (stricter than JS4: "sponsored professional development" is not about visas) ----------

_AUTH_TERM = re.compile(
    r"\b(visas?|h-?1b|immigration|work authori[sz]ation|authori[sz]ed to work|right to work|"
    r"(?:visa |employment |immigration )?sponsorship|sponsor(?:s|ing)?\s+(?:a\s+|any\s+|your\s+|new\s+)?"
    r"(?:visas?|employment|immigration|candidates|applicants|work))\b", re.I)
_NEG = re.compile(
    r"\b(unable to|not able to|will not|won't|cannot|can't|does not|do not|don't|not)\s+(?:[\w-]+\s+){0,3}sponsor"
    r"|\bwithout (the need for )?(visa |employer )?sponsorship|\bno (visa )?sponsorship"
    r"|\bsponsorship (is )?not (available|provided|offered)", re.I)
_POS = re.compile(
    r"\b(will|can|able to|happy to)\s+(provide\s+|offer\s+)?sponsor"
    r"|\bsponsorship (is )?(available|provided|offered)", re.I)


def work_authorization(text: str) -> tuple[str, list[str]]:
    """Returns (reading, sentences): reading in not_stated | no_sponsorship | sponsors | unclear."""
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n", text) if _AUTH_TERM.search(s)]
    if not sents:
        return "not_stated", []
    if any(_NEG.search(s) for s in sents):
        return "no_sponsorship", sents
    if any(_POS.search(s) for s in sents):
        return "sponsors", sents
    return "unclear", sents


# ---------- what job it really is ----------

DISCIPLINE_TITLE = ["mechanical", "electrical", "software", "hardware", "firmware", "chemical", "mechatronics"]
SCI_ENG_FIELDS = ["engineering", "chemistry", "physics", "computer science", "materials science", "science"]
_DEGREE_WINDOW = re.compile(r"(?:\bdegree\b|\bbachelor\S*|\bb\.\s?s\b\.?|\bm\.\s?s\b\.?)[^;\n]{0,170}", re.I)


_SENTENCE_END = re.compile(r"(?<![A-Z])\.\s+(?=[A-Z])")   # "field. NetSuite" ends; "B.S. degree" does not


def degree_windows(text: str) -> list[str]:
    return [_SENTENCE_END.split(m.group(0), 1)[0] for m in _DEGREE_WINDOW.finditer(text)]


def degree_reading(text: str, accepted: list[str]) -> tuple[str, list[str]]:
    """'mismatch' if some degree line names engineering/science fields and no degree line names an accepted field."""
    wins = [w for w in degree_windows(text)
            if any(re.search(r"\b" + re.escape(f) + r"\b", w, re.I) for f in SCI_ENG_FIELDS + accepted)]
    if not wins:
        return "not_stated", []
    acc = [w for w in wins if any(re.search(r"\b" + re.escape(f) + r"\b", w, re.I) for f in accepted)]
    if acc:
        return "accepted", acc
    return "mismatch", wins


def screen(title: str, text: str, constraints: dict) -> dict:
    notes = []
    auth, sents = work_authorization(text)
    if auth == "no_sponsorship" and constraints.get("needs_visa_sponsorship"):
        return {"outcome": "skip", "rule": "authorization", "detail": sents[:2], "notes": notes}
    if auth == "unclear":
        return {"outcome": "escalate", "rule": "authorization_unclear", "detail": sents[:2], "notes": notes}
    if auth == "not_stated" and constraints.get("needs_visa_sponsorship"):
        notes.append("sponsorship not stated: ask before applying")
    t = title.lower()
    hit = [w for w in DISCIPLINE_TITLE if re.search(r"\b" + w + r"\b", t)]
    if hit:
        return {"outcome": "skip", "rule": "discipline_title", "detail": hit, "notes": notes}
    deg, wins = degree_reading(text, constraints.get("accepted_degree_fields", []))
    if deg == "mismatch":
        return {"outcome": "skip", "rule": "degree_field", "detail": [w.strip()[:170] for w in wins[:2]],
                "notes": notes}
    if deg == "not_stated":
        notes.append("no degree field stated")
    return {"outcome": "pass", "rule": None, "detail": {"authorization": auth, "degree": deg}, "notes": notes}
