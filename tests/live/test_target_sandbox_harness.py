"""An indeterminate create outcome must still clean up only the marked test instance."""
import asyncio
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import SimpleNamespace

import pytest

from agent_sandbox_sdk import CloudApiError


def load_harness():
    spec = spec_from_file_location("target_sandbox_probe", Path(__file__).with_name("target_sandbox.py"))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(("status", "code"), [(409, "IdempotencyInProgress"), (422, "IdempotencyOutcomeUnknown")])
def test_uncertain_create_is_reconciled_by_its_team_and_metadata(monkeypatch, status, code):
    harness = load_harness()
    marker = None
    deleted = []
    initial = CloudApiError(status_code=status, code=code)

    class Page:
        has_next = True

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

        def get_info(self, sandbox_id, *, team_id):
            assert deleted == [sandbox_id] and team_id == "test"
            raise CloudApiError(status_code=404, code="SandboxNotFound")

    monkeypatch.setattr(harness, "AgentSandbox", lambda **kwargs: SimpleNamespace(Sandbox=Resource()))
    args = SimpleNamespace(endpoint="https://example.test", mode="sync", team_id="test", template_id="tpl")
    with pytest.raises(CloudApiError) as error:
        asyncio.run(harness.main(args))
    assert error.value is initial and deleted == ["owned"]
