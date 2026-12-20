import json
import os
import tempfile
from pathlib import Path

import pytest

# Point the module-level app at a throwaway database before it is imported.
os.environ.setdefault("DOLLAR_WORDS_DB", str(Path(tempfile.mkdtemp()) / "import.db"))

from fastapi.testclient import TestClient  # noqa: E402

from dollar_words.app import create_app  # noqa: E402

PID = "12345678-1234-1234-1234-123456789abc"
TODAY = "2026-12-20"


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(tmp_path / "board.db"))


def state(**kw) -> str:
    """The JSON state the browser sends with each request."""
    base = {"today": TODAY, "found": [], "solved": [], "streak": {"n": 0, "last": -1}, "pid": PID, "nick": ""}
    base.update(kw)
    return json.dumps(base)


def events(resp) -> dict:
    return json.loads(resp.headers.get("hx-trigger") or "{}")
