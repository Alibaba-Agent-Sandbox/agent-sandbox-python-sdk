"""Offline checks for the owned lifecycle probe. No credential discovery or I/O."""
import asyncio
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import httpx
import pytest

from agent_sandbox_sdk import CloudApiError, UNSET


spec = importlib.util.spec_from_file_location("preview_lifecycle_probe", Path(__file__).with_name("preview_sandbox.py"))
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


def test_missing_reference_records_not_run_before_cloud(tmp_path, monkeypatch):
    output = tmp_path / "probe.json"
    monkeypatch.setattr(sys, "argv", ["probe", "--output", str(output)])
    monkeypatch.delenv("SDK_ACCEPTANCE_READ_TEAM_ID", raising=False)
    monkeypatch.delenv("E2B_API_KEY", raising=False)
    assert probe.main() == 2
    row = json.loads(output.read_text())
    assert row["preflight"]["status"] == "NOT_RUN" and row["modes"] == {}


def test_previous_preview_is_rejected_before_lifecycle_calls(tmp_path, monkeypatch):
    output = tmp_path / "probe.json"
    monkeypatch.setattr(probe, "__version__", "0.0.1rc0")
    monkeypatch.setattr(sys, "argv", ["probe", "--output", str(output)])
    monkeypatch.delenv("E2B_API_KEY", raising=False)
    with pytest.raises(SystemExit) as exc:
        probe.main()
    assert exc.value.code == 2 and not output.exists()


def test_explicit_reference_key_can_match_a_later_page_without_writing():
    requests = []

    def request(action, **kwargs):
        requests.append(action)
        if action == "ListApiKeys":
            number = int(kwargs["query"]["pageNumber"])
            row = {"teamID": "fixture", "apiKeyID": str(number), "status": "active"}
            return 200, {}, {"apiKeys": [row], "pageNumber": number, "pageSize": 1, "total": 2}
        assert action == "DescribeApiKey"
        key_id = kwargs["path"]["apiKeyID"]
        return 200, {}, {"apiKey": {"teamID": "fixture", "apiKeyID": key_id, "status": "active",
                                    "apiKeyValue": "test-" + key_id}}

    client = probe.AgentSandbox(endpoint="http://127.0.0.1")
    client._transport = SimpleNamespace(request=request)
    probe.validate_team(client, "fixture", "test-2")
    assert requests == ["ListApiKeys", "DescribeApiKey"] * 2
    with pytest.raises(AssertionError, match="Team key match"):
        probe.validate_team(client, "fixture", "unrelated")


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
    assert probe.safe_error(exc) == {"error": "CloudApiError", "http": 400, "code": 400,
                                     "request_id_present": False, "reason_category": "unsupported"}
    conflict = CloudApiError(status_code=409, code=409, request_id="local-request", message="private fixture-value")
    assert probe.safe_error(conflict) == {"error": "CloudApiError", "http": 409, "code": 409, "request_id_present": True}
    resumed = CloudApiError(status_code=409, code=409, message="sandbox must be running")
    assert probe.safe_error(resumed)["reason_category"] == "sandbox_not_running"
    missing_client = CloudApiError(status_code=400, code=400, message="storage mount client is missing in the sandbox")
    assert probe.safe_error(missing_client)["reason_category"] == "missing_storage_client"


@pytest.mark.parametrize("mode", ["explicit-sync", "auto-async"])
@pytest.mark.parametrize("volume,role,expected", [
    ("fixture-volume", "fixture-role-arn", "fixture-role-arn"),
    ("fixture-volume", "", None),
    ("", "fixture-role-arn", None),
])
def test_storage_role_applies_only_at_creation_for_mount_fixture(monkeypatch, mode, volume, role, expected):
    sent = []

    def declined(**options):
        sent.append(options["metadata"])
        raise CloudApiError(status_code=403, code="Rejected")

    async def declined_async(**options):
        return declined(**options)

    resources = SimpleNamespace(
        Sandbox=SimpleNamespace(create=declined),
        AsyncSandbox=SimpleNamespace(create=declined_async),
    )
    monkeypatch.setattr(probe, "AgentSandbox", lambda **options: resources)
    monkeypatch.setenv("SDK_ACCEPTANCE_MOUNT_VOLUME", volume)
    monkeypatch.setenv("SDK_ACCEPTANCE_MOUNT_ROLE_ARN", role)
    report = {}
    asyncio.run(probe.scenario(mode, "endpoint", "team", "template", None, "unused", None,
                               probe.Checks(report, lambda: None), None))
    metadata, = sent
    assert metadata.pop("sdkAcceptance")
    assert metadata == ({"fc.sandbox.auth.role": expected} if expected else {})
    assert "fixture-role-arn" not in json.dumps(report)


def test_append_mounts_checks_the_file_at_the_returned_instance():
    mount = {}
    payload = b"known\0\xff"

    def append(*, named_volume_mounts):
        (entry,) = named_volume_mounts
        assert entry["name"] == "test-volume"
        mount["path"] = entry["path"]
        return SimpleNamespace(api_metadata=SimpleNamespace(status_code=204), request_id="mount-request")

    def read(path, *, format, request_timeout):
        assert path == mount["path"] + "/subdir/probe" and format == "bytes"
        return payload

    files = SimpleNamespace(exists=lambda path, **kwargs: True, read=read)
    sb = SimpleNamespace(sandbox_id="owned", append_mounts=append, files=files,
                         get_info=lambda **kwargs: SimpleNamespace(sandbox_id="owned", state="running"),
                         is_running=lambda **kwargs: True)

    async def check(digest):
        return await probe.check_named_volume(sb, "test-volume", "subdir/probe", digest)

    result = asyncio.run(check(sha256(payload).hexdigest()))
    assert result == {"http": 204, "request_id_present": True, "mounted_bytes_match": True,
                      "source_state_before_append": "running", "envd_healthy_before_append": True}
    with pytest.raises(AssertionError, match="mounted file contents"):
        asyncio.run(check(sha256(b"different").hexdigest()))
    for path in ("/absolute", "../escape", "double//separator"):
        with pytest.raises(ValueError, match="relative file"):
            asyncio.run(probe.check_named_volume(sb, "test-volume", path, "1" * 64))


def test_append_waits_for_resumed_instance_and_health_then_sends_once(monkeypatch):
    calls = []
    states = iter(["paused", "running", "running"])
    health = iter([False, True])

    async def detail(**kwargs):
        state = next(states)
        calls.append(state)
        return SimpleNamespace(sandbox_id="owned", state=state)

    async def is_running(**kwargs):
        ready = next(health)
        calls.append(("health", ready))
        return ready

    async def append(**kwargs):
        calls.append("append")
        raise CloudApiError(status_code=409, code=409, request_id=UNSET, message="test conflict")

    async def skip_delay(seconds):
        pass

    monkeypatch.setattr(probe.asyncio, "sleep", skip_delay)
    sb = SimpleNamespace(sandbox_id="owned", get_info=detail, is_running=is_running, append_mounts=append)
    with pytest.raises(CloudApiError) as error:
        asyncio.run(probe.check_named_volume(sb, "test-volume", "file", "1" * 64))
    assert error.value.status_code == 409
    assert calls == ["paused", "running", ("health", False), "running", ("health", True), "append"]


def test_append_stops_before_writing_when_reconnected_instance_never_becomes_ready(monkeypatch):
    elapsed = iter([10.0, 60.0])
    monkeypatch.setattr(probe, "time", SimpleNamespace(monotonic=lambda: next(elapsed)))
    sb = SimpleNamespace(sandbox_id="owned", get_info=lambda **kw: SimpleNamespace(sandbox_id="owned", state="paused"))
    with pytest.raises(AssertionError, match="running and healthy mount source"):
        asyncio.run(probe.check_named_volume(sb, "test-volume", "file", "1" * 64))
