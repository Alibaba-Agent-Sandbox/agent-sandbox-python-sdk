"""The installed-wheel extensions must detect failed verification and cleanup."""
import asyncio
from pathlib import Path
from runpy import run_path
from types import SimpleNamespace

import pytest

from agent_sandbox_sdk import CloudApiError


probe = SimpleNamespace(**run_path(str(Path(__file__).with_name("extended.py"))))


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
