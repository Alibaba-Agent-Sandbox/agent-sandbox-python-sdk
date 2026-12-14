"""The installed-wheel extensions must detect failed verification and cleanup."""
import asyncio
import json
from pathlib import Path
from runpy import run_path
import signal
import time
from types import SimpleNamespace

import pytest

from agent_sandbox_sdk import CloudApiError, UNSET


probe = SimpleNamespace(**run_path(str(Path(__file__).with_name("extended.py"))))


@pytest.mark.parametrize("asynchronous", [False, True])
def test_live_build_timeout_cleans_up_reserved_template(monkeypatch, asynchronous):
    if not asynchronous and not hasattr(signal, "setitimer"):
        pytest.skip("blocking deadline requires the POSIX live runner")
    monkeypatch.setenv("SDK_ACCEPTANCE_TEMPLATE_IMAGE", "test-image")
    deleted = []

    class Template:
        def __call__(self):
            return self

        def from_image(self, image):
            return image

        def exists(self, name, *, team_id):
            return False

        def build_in_background(self, *args, **kwargs):
            async def wait():
                try:
                    await asyncio.sleep(2)
                except asyncio.CancelledError as exc:
                    exc.template_id = "reserved"
                    raise

            if asynchronous:
                return wait()
            try:
                time.sleep(2)
            except TimeoutError as exc:
                exc.template_id = "reserved"
                raise

        def delete(self, tid, **kwargs):
            deleted.append(tid)
            return SimpleNamespace(api_metadata=SimpleNamespace(status_code=200, request_id="removed"))

        def get_info(self, tid, **kwargs):
            raise CloudApiError(status_code=404, code="TemplateNotFound")

    with pytest.raises((TimeoutError, asyncio.TimeoutError)):
        asyncio.run(probe.build(lambda _: Template(), "test", {}, timeout=0.05))
    assert deleted == ["reserved"]
    if hasattr(signal, "getitimer"):
        assert signal.getitimer(signal.ITIMER_REAL) == (0, 0)


def test_build_readiness_requires_ready_and_bounds_background_waits():
    assert probe.build_ready("ready", background=False)
    assert not probe.build_ready("queued", background=True)
    assert probe.build_ready("ready", background=True)
    with pytest.raises(AssertionError, match="foreground"):
        probe.build_ready("queued", background=False)
    with pytest.raises(AssertionError, match="failed"):
        probe.build_ready("error", background=True)

    async def pending():
        return probe.build_ready("queued", background=True)

    with pytest.raises(AssertionError, match="pending"):
        asyncio.run(probe.eventually(pending, timeout=0))


@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize("expected,missing", [("TeamNotFound", "TeamNotFound"), (None, "404")])
def test_absence_requires_the_expected_404(asynchronous, expected, missing):
    def read():
        if error:
            raise error
        return "still visible"

    async def read_async():
        return read()

    def check():
        return asyncio.run(probe.absent(read_async if asynchronous else read, expected))

    error = None
    assert not check()
    error = CloudApiError(status_code=404, code=missing)
    assert check()
    for status, code in [(404, "InvalidAction"), (404, "ApiKeyNotFound"), (403, "Forbidden"), (503, "Unavailable")]:
        error = CloudApiError(status_code=status, code=code)
        with pytest.raises(CloudApiError):
            check()


def test_extension_failure_or_missing_fixture_cannot_pass(monkeypatch, capsys):
    monkeypatch.delenv("SDK_TEST_DOMAIN_ENDPOINT", raising=False)
    assert asyncio.run(probe.run("sync", "domain")) == 2
    assert '"status": "NOT_RUN"' in capsys.readouterr().out

    async def cleanup_failure(resource, team, result):
        result["updated"] = True
        raise CloudApiError(status_code=403, code="Forbidden", message="private input")

    monkeypatch.setenv("SDK_TEST_DOMAIN_ENDPOINT", "sandbox.example.invalid")
    monkeypatch.setitem(probe.SUITES, "domain", cleanup_failure)
    assert asyncio.run(probe.run("sync", "domain")) == 1
    output = capsys.readouterr().out
    assert '"status": "FAIL"' in output and '"http": 403' in output and '"code": "Forbidden"' in output
    assert "private input" not in output


@pytest.mark.parametrize("status, rid, expected", [
    (UNSET, UNSET, False), (503, UNSET, False), (503, "  ", False), (503, "server-id", True),
])
def test_extension_failure_reports_only_observed_metadata(monkeypatch, capsys, status, rid, expected):
    async def failed(*_):
        raise CloudApiError(status_code=status, request_id=rid, message="private detail")

    monkeypatch.setenv("SDK_TEST_DOMAIN_ENDPOINT", "sandbox.example.invalid")
    monkeypatch.setitem(probe.SUITES, "domain", failed)
    assert asyncio.run(probe.run("sync", "domain")) == 1
    output = capsys.readouterr().out
    row = json.loads(output)
    assert row["status"] == "FAIL" and row["http"] == (None if status is UNSET else status)
    assert row["request_id"] is expected and "server-id" not in output and "private detail" not in output


@pytest.mark.parametrize("rid", [UNSET, None, "", " "])
def test_live_receipt_needs_an_observed_request_id(rid):
    with pytest.raises(AssertionError):
        probe.receipt(SimpleNamespace(api_metadata=SimpleNamespace(status_code=200, request_id=rid)))


@pytest.mark.parametrize("owned", [True, False])
def test_missing_request_id_fails_but_cleanup_checks_ownership(monkeypatch, owned):
    monkeypatch.setenv("SDK_TEST_RESOURCE_GROUP_ID", "target")
    removed = []
    meta = SimpleNamespace(status_code=200, request_id=UNSET)

    class Teams:
        def list(self, **kwargs):
            return SimpleNamespace(next_items=lambda: [])

        def create(self, *, name, description):
            self.record = SimpleNamespace(team_id="tid", name=name, description=description, resource_group_id="old")
            return SimpleNamespace(api_metadata=meta, team=self.record)

        def get_info(self, tid):
            if removed:
                raise CloudApiError(status_code=404, code="TeamNotFound")
            if not owned:
                self.record.name = "unrelated"
            return SimpleNamespace(api_metadata=meta, team=self.record)

        def delete(self, tid):
            removed.append(tid)
            return SimpleNamespace(api_metadata=SimpleNamespace(status_code=200, request_id="id"))

    with pytest.raises(AssertionError):
        asyncio.run(probe.group(lambda _: Teams(), None, {}))
    assert removed == (["tid"] if owned else [])
