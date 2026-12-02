"""Offline checks for the owned lifecycle probe. No credential discovery or I/O."""
import importlib.util
import json
from pathlib import Path
import sys

import httpx

from agent_sandbox_sdk import CloudApiError


spec = importlib.util.spec_from_file_location("preview_lifecycle_probe", Path(__file__).with_name("preview_sandbox.py"))
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


def test_missing_reference_records_not_run_before_cloud(tmp_path, monkeypatch):
    output = tmp_path / "probe.json"
    monkeypatch.setattr(probe, "__version__", "0.0.1rc0")
    monkeypatch.setattr(sys, "argv", ["probe", "--output", str(output)])
    monkeypatch.delenv("SDK_ACCEPTANCE_READ_TEAM_ID", raising=False)
    monkeypatch.delenv("E2B_API_KEY", raising=False)
    assert probe.main() == 2
    row = json.loads(output.read_text())
    assert row["preflight"]["status"] == "NOT_RUN" and row["modes"] == {}


def test_marker_search_compares_only_the_unique_tag_across_pages_and_states():
    marker = {"sdkAcceptance": "unique-value"}
    seen = []

    def response(request):
        state, cursor = request.url.params["state"], request.url.params.get("nextToken")
        assert request.method == "GET" and request.url.path == "/v2/sandboxes"
        seen.append((state, cursor))
        if (state, cursor) == ("running", None):
            return httpx.Response(200, json=[{"sandboxID": "other", "metadata": {"sdkAcceptance": "different"}}],
                                  headers={"x-next-token": "second"})
        if (state, cursor) == ("running", "second"):
            return httpx.Response(200, json=[{"sandboxID": "owned", "metadata": {**marker, "provider": "added"}}])
        return httpx.Response(200, json=[{"sandboxID": "not-ours", "metadata": None}])

    with httpx.Client(base_url="https://fixture.invalid", transport=httpx.MockTransport(response)) as raw:
        assert probe.find_marker(raw, marker) == {"owned"}
    assert seen == [("running", None), ("running", "second"), ("paused", None), ("snapshotting", None),
                    ("snapshot_failed", None), ("terminated", None)]


def test_report_keeps_only_whitelisted_service_reason_categories():
    exc = CloudApiError(status_code=400, code=400, message="restricted instance with secret-value not supported")
    assert probe.safe_error(exc) == {"error": "CloudApiError", "http": 400, "code": 400, "reason_category": "unsupported"}
