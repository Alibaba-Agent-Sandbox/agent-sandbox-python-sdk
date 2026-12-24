"""An indeterminate create outcome must still clean up only the marked test instance."""
import asyncio
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import SimpleNamespace

import pytest

from agent_sandbox_sdk import CloudApiError

RECEIPT = SimpleNamespace(api_metadata=SimpleNamespace(status_code=200, request_id="fixture-request"))

def load_harness():
    spec = spec_from_file_location("target_sandbox_probe", Path(__file__).with_name("target_sandbox.py"))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    module.data_plugin = lambda **kwargs: kwargs
    return module


@pytest.mark.parametrize(("status", "code"), [(409, "IdempotencyInProgress"), (422, "IdempotencyOutcomeUnknown")])
def test_uncertain_create_is_reconciled_by_its_team_and_metadata(monkeypatch, status, code):
    harness = load_harness()
    marker = None
    deleted = []
    initial = CloudApiError(status_code=status, code=code)

    class Page:
        has_next = True
        last_result = RECEIPT

        def next_items(self):
            self.has_next = False
            if marker is None:
                return []
            return [
                SimpleNamespace(sandbox_id="borrowed", team_id="test", state="running", metadata={"sdk_test": "other"}),
                SimpleNamespace(sandbox_id="old", team_id="test", state="terminated", metadata={"sdk_test": marker}),
                SimpleNamespace(sandbox_id="owned", team_id="test", state="resuming", metadata={"sdk_test": marker}),
            ]

    class Resource:
        def list(self, **options):
            assert options["team_id"] == "test"
            return Page()

        def create(self, **options):
            nonlocal marker
            marker = options["metadata"]["sdk_test"]
            raise initial

        def kill(self, sandbox_id, *, team_id):
            assert team_id == "test"
            deleted.append(sandbox_id)
            return RECEIPT

        def get_info(self, sandbox_id, *, team_id):
            assert deleted == [sandbox_id] and team_id == "test"
            raise CloudApiError(status_code=404, code="SandboxNotFound")

    monkeypatch.setattr(harness, "AgentSandbox", lambda **kwargs: SimpleNamespace(Sandbox=Resource()))
    args = SimpleNamespace(endpoint="https://example.test", mode="sync", team_id="test", template_id="tpl",
                           envd_origin=None, envd_version=None)
    with pytest.raises(CloudApiError) as error:
        asyncio.run(harness.main(args))
    assert error.value is initial and deleted == ["owned"]


@pytest.mark.parametrize("version,origin", [(None, "https://custom.example"), ("0.6.1", None)])
def test_partial_manual_configuration_fails_before_any_cloud_call(monkeypatch, version, origin):
    harness = load_harness()
    monkeypatch.setattr(harness, "AgentSandbox", lambda **_: pytest.fail("unexpected cloud client"))
    with pytest.raises(ValueError, match="supplied together"):
        asyncio.run(harness.main(SimpleNamespace(envd_version=version, envd_origin=origin)))


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize("manual", [False, True])
def test_data_written_after_create_is_read_after_reconnect(monkeypatch, mode, manual):
    harness = load_harness()
    events = []
    stored = {}

    class Handle:
        sandbox_id = "test-instance"

        def get_info(self):
            return SimpleNamespace(sandbox_id=self.sandbox_id, team_id="test", metadata=self.metadata)

        def connect(self, **options):
            events.append("connect")
            self.result = SimpleNamespace(api_metadata=RECEIPT.api_metadata, sandbox=SimpleNamespace(sandbox_id=self.sandbox_id))
            return self

        def write(self, path, data):
            events.append("write")
            stored[path] = data

        def read(self, path, format):
            events.append("read")
            return stored[path]

        def run(self, *args, **kwargs):
            events.append("run")
            return SimpleNamespace(exit_code=0, stdout="agent-sandbox-sdk")

        @property
        def files(self):
            return self

        @property
        def commands(self):
            return self

    class Resource:
        def list(self, **options):
            return SimpleNamespace(next_items=lambda: [], last_result=RECEIPT)

        def create(self, **options):
            events.append("create")
            self.handle = Handle()
            self.handle.metadata = options["metadata"]
            self.handle.result = RECEIPT
            return self.handle

        def __call__(self, *, connection):
            assert connection is self.handle.result
            events.append("bind")
            return self.handle

        def kill(self, sandbox_id, *, team_id):
            events.append("kill")
            assert sandbox_id == self.handle.sandbox_id and team_id == "test"
            return RECEIPT

        def get_info(self, *args, **kwargs):
            events.append("confirm")
            raise CloudApiError(status_code=404, code="SandboxNotFound")

    client = SimpleNamespace(**{"AsyncSandbox" if mode == "async" else "Sandbox": Resource()})
    def make_client(**opts):
        if manual and opts["data_plane"] is not None:
            assert opts["data_plane"] == {"envd_version": "0.6.1", "envd_url": "https://test-instance.custom.example"}
        return client
    monkeypatch.setattr(harness, "AgentSandbox", make_client)
    args = SimpleNamespace(endpoint="sandbox.test", team_id="test", template_id="tpl", mode=mode,
                           envd_version="0.6.1" if manual else None,
                           envd_origin="https://{sandbox_id}.custom.example" if manual else None)
    asyncio.run(harness.main(args))
    bind = ["bind"] if manual else []
    assert events == ["create", *bind, "write", "connect", *bind, "read", "run", "kill", "confirm"]
