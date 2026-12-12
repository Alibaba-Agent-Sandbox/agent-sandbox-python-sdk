from dataclasses import replace

import pytest

from agent_sandbox_sdk import AgentSandbox, ConnectionConfig, DataConnectionUnavailable, models


@pytest.mark.parametrize("resource", ["Sandbox", "AsyncSandbox"])
def test_bound_connection_config(resource, monkeypatch):
    monkeypatch.setenv("E2B_API_KEY", "ambient-team-key")
    monkeypatch.setenv("E2B_API_URL", "https://unrelated.example")
    monkeypatch.setenv("E2B_SANDBOX_URL", "https://unrelated.example")
    monkeypatch.setenv("E2B_DOMAIN", "unrelated.example")

    def unexpected_key_lookup():
        raise AssertionError("a bound instance must not consult ambient Team credentials")

    monkeypatch.setattr(ConnectionConfig, "_api_key", staticmethod(unexpected_key_lookup))
    cls = getattr(AgentSandbox(endpoint="https://sandbox.cn-hangzhou.aliyuncs.com"), resource)
    metadata = models.ApiMetadata(status_code=200, headers={})
    receipt = models.SandboxConnectionResult(
        api_metadata=metadata, request_id="example", code="OK", message="",
        sandbox=models.SandboxConnectionInfo(
            api_metadata=metadata, sandbox_id="test-instance", team_id="example",
            state="running", on_timeout="kill", auto_resume=False, domain="sandbox.example",
            access_token="instance-token", traffic_access_token="port-token",
        ),
    )
    sb = cls(
        connection=receipt, envd_version="0.6.1", envd_url="https://envd.example",
        envd_direct_url="https://files.example", request_timeout=7,
        api_headers={"User-Agent": "instance-example", "X-Control-Only": "control"},
    )
    cfg = sb.connection_config
    assert isinstance(cfg, ConnectionConfig)
    assert cfg.get_sandbox_url(sb.sandbox_id, sb.sandbox_domain) == "https://envd.example"
    assert cfg.get_sandbox_direct_url(sb.sandbox_id, sb.sandbox_domain) == "https://files.example"
    assert cfg.get_request_timeout() == 7
    options = cfg.get_api_params()
    assert options["api_url"] == "https://envd.example" and options["api_key"] is None
    assert options["headers"] == {"User-Agent": "instance-example"}
    assert {k.lower(): v for k, v in cfg.sandbox_headers.items()} == {
        "user-agent": "instance-example", "e2b-sandbox-id": sb.sandbox_id,
        "e2b-sandbox-port": "49983", "x-access-token": "instance-token",
    }
    cfg.headers.clear()
    assert sb.connection_config.sandbox_headers["User-Agent"] == "instance-example"
    no_direct = cls(connection=receipt, envd_version="0.6.1", envd_url="https://envd.example")
    cfg = no_direct.connection_config
    assert cfg.get_sandbox_url(sb.sandbox_id, sb.sandbox_domain) == "https://envd.example"
    assert cfg.get_sandbox_direct_url(sb.sandbox_id, sb.sandbox_domain) == ""
    missing = cls(
        connection=replace(receipt, sandbox=replace(receipt.sandbox, access_token=None)),
        envd_version="0.6.1", envd_url="https://envd.example",
    )
    with pytest.raises(DataConnectionUnavailable):
        _ = missing.connection_config
