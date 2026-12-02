"""The target control surface only accepts its POP credential configuration."""
import inspect

import pytest

import agent_sandbox_sdk as sdk


@pytest.mark.parametrize("field,value", [
    ("api_key", "test-key"), ("api_key_team_id", "t"), ("sandbox_endpoint", "https://example.invalid"),
    ("create_api_key_if_missing", True),
])
def test_target_has_no_preview_credential_resolution(field, value):
    assert field not in inspect.signature(sdk.AgentSandbox).parameters
    with pytest.raises(TypeError):
        sdk.AgentSandbox(endpoint="https://example.invalid", **{field: value})
    assert not hasattr(sdk, "CurrentSandboxConnection") and not hasattr(sdk, "CurrentSandboxInfo")
