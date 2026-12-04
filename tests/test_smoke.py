"""Integration smoke tests for twitter-lyr.

These tests invoke the real CLI commands with ``--yaml`` against the live
Twitter/X API using your local browser cookies.  They are **skipped by
default** and only run when explicitly requested::

    uv run pytest -m smoke -v

Only read-only operations are tested — no writes.
"""

from __future__ import annotations

import pytest
import yaml
from click.testing import CliRunner

from twitter_cli.cli import cli

smoke = pytest.mark.smoke

runner = CliRunner()


def _invoke(*args: str):
    """Run a CLI command with --yaml and return parsed payload."""
    result = runner.invoke(cli, [*args, "--yaml"])
    # click >= 8.4 mixes stderr into `result.output`, so parse only the clean
    # stdout stream (log/daemon diagnostics live on stderr).
    stdout = result.stdout
    if stdout:
        payload = yaml.safe_load(stdout)
    else:
        payload = None
    return result, payload


@pytest.fixture()
def authenticated_smoke_session():
    """Require an authenticated local session before any live smoke check."""
    result, payload = _invoke("status")
    if (
        result.exit_code != 0
        or not isinstance(payload, dict)
        or not payload.get("ok")
        or not payload.get("data", {}).get("authenticated")
    ):
        pytest.skip(
            "Twitter/X authentication is required for smoke tests; set "
            "TWITTER_AUTH_TOKEN and TWITTER_CT0 or log into a supported browser."
        )
    return result, payload


# ── Auth ────────────────────────────────────────────────────────────────


@smoke
@pytest.mark.usefixtures("authenticated_smoke_session")
class TestAuth:
    """Verify authentication is working end-to-end."""

    def test_status(self, authenticated_smoke_session):
        result, payload = authenticated_smoke_session
        assert result.exit_code == 0, f"status failed: {result.output}"
        assert payload["ok"] is True
        assert payload["data"]["authenticated"] is True
        assert payload["data"]["user"]["username"]

    def test_whoami(self):
        result, payload = _invoke("whoami")
        assert result.exit_code == 0, f"whoami failed: {result.output}"
        assert payload["ok"] is True
        assert payload["data"]["user"]["username"]
        assert payload["data"]["user"]["id"]


# ── Read-only queries ───────────────────────────────────────────────────


@smoke
@pytest.mark.usefixtures("authenticated_smoke_session")
class TestReadOnly:
    """Read-only CLI smoke tests."""

    def test_user(self):
        result, payload = _invoke("user", "elonmusk")
        assert result.exit_code == 0, f"user failed: {result.output}"
        assert payload["ok"] is True

    def test_search(self):
        result, payload = _invoke("search", "python", "--max", "3")
        assert result.exit_code == 0, f"search failed: {result.output}"
        assert payload["ok"] is True
        items = payload["data"]
        assert isinstance(items, list)
        assert len(items) >= 1

    def test_user_posts(self):
        result, payload = _invoke("user-posts", "elonmusk", "--max", "3")
        assert result.exit_code == 0, f"user-posts failed: {result.output}"
        assert payload["ok"] is True

    def test_feed(self):
        result, payload = _invoke("feed", "--max", "3")
        assert result.exit_code == 0, f"feed failed: {result.output}"
        assert payload["ok"] is True
