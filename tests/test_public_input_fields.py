"""Only structured inputs translate field names; never rewrite a caller's map keys."""

import asyncio

import pytest

from agent_sandbox_sdk import AgentSandbox
from agent_sandbox_sdk._control import _prepare
from inspect import signature


@pytest.mark.parametrize("mode", ["", "Async"])
def test_unrecognized_nested_names_cannot_change_key_permissions(mode):
    api = getattr(AgentSandbox(endpoint="https://example.test"), mode + "ApiKey")
    with pytest.raises(TypeError, match="undeclared field"):
        result = api.create(name="local", team_id="t", ip_whitelist=[{"ip_adress": "192.0.2.1"}])
        if mode:
            asyncio.run(result)


def test_maps_retain_identical_case_and_values_across_nested_objects():
    client = AgentSandbox(endpoint="https://example.test")
    args = signature(client.Sandbox.create).bind(
        template_id="test", team_id="t", env_vars={"templateId": "literal"},
        metadata={"A_B": "1"}, network={"rules": {"EXAMPLE.test": [{"transform": {"headers": {"X-Mixed": "v"}}}]}},
    )
    args.apply_defaults()
    body = _prepare("CreateSandbox", args.arguments)["body"]
    assert body["envVars"] == {"templateId": "literal"}
    assert body["metadata"] == {"A_B": "1"}
    assert body["network"]["rules"] == {"EXAMPLE.test": [{"transform": {"headers": {"X-Mixed": "v"}}}]}
