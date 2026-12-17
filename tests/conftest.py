# tests/conftest.py

import os
import sys

# Make repo-root modules importable when pytest is run from anywhere.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Modules construct API clients at import time. Supply dummy credentials so the
# suite imports cleanly even with no .env present (real keys are never needed —
# every outbound call is monkeypatched).
os.environ.setdefault("CLAUDE_API_KEY", "test-key-not-real")
os.environ.setdefault("NOTION_API_KEY", "test-key-not-real")
os.environ.setdefault("NOTION_DATABASE_ID", "test-database-id")


class FakeResponse:
    """Stand-in for an httpx response."""

    def __init__(self, status_code=200, json_data=None, text=""):
        self.status_code = status_code
        self._json_data = json_data if json_data is not None else {}
        self.text = text

    def json(self):
        return self._json_data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")
