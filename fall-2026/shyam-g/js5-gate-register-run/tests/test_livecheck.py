"""The independent act-time check. Offline: HTTP is stubbed. Inputs SYNTHETIC unless named."""
import json

import pytest

from js5 import livecheck, proposal as prop
from tests.helpers import job

KEY = "greenhouse:testboard:1"


def stub(status, obj=None, exc=None):
    def get(url):
        if exc:
            raise exc
        return status, json.dumps(obj).encode() if obj is not None else b""
    return get


def test_two_hash_copies_agree_greenhouse_and_lever():
    gh = job(1)
    lv = {"id": "x", "text": "Planner", "categories": {"location": "Boston"}, "descriptionPlain": "d",
          "additionalPlain": "a", "lists": [{"text": "You", "content": "<li>SQL</li>"}]}
    assert livecheck.own_hash("greenhouse", gh) == prop.content_sha256("greenhouse", gh)
    assert livecheck.own_hash("lever", lv) == prop.content_sha256("lever", lv)


def test_verdicts():
    j = job(1)
    h = prop.content_sha256("greenhouse", j)
    assert livecheck.check_item(KEY, h, stub(200, j))["verdict"] == "live"
    assert livecheck.check_item(KEY, h, stub(404))["verdict"] == "dead"
    changed = dict(j, content=j["content"] + " Now 10+ years.")
    assert livecheck.check_item(KEY, h, stub(200, changed))["verdict"] == "changed"
    assert livecheck.check_item(KEY, h, stub(503))["verdict"] == "unknown"
    assert livecheck.check_item(KEY, h, stub(0, exc=TimeoutError("t")))["verdict"] == "unknown"


def test_urls_and_allow_list():
    assert livecheck.posting_url("greenhouse:formlabs:123") == "https://boards-api.greenhouse.io/v1/boards/formlabs/jobs/123"
    assert livecheck.posting_url("lever:spotify:ab-c") == "https://api.lever.co/v0/postings/spotify/ab-c"
    with pytest.raises(PermissionError):
        livecheck.http_get("https://example.com/jobs/1")


def test_livecheck_imports_nothing_from_js5():
    import ast
    tree = ast.parse(open(livecheck.__file__, encoding="utf-8").read())
    mods = [n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
    mods += [a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names]
    levels = [n.level for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
    assert not any(m.startswith("js5") for m in mods) and not any(levels), mods
