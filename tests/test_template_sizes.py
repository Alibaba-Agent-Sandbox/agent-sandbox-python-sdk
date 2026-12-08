import asyncio
import inspect
import json

import pytest

from agent_sandbox_sdk import AgentSandbox
from agent_sandbox_sdk._template_sizes import Size, physical_names, profile_sizes, selected_size


def test_profile_file_adds_to_the_defaults_and_preserves_the_preferred_size(tmp_path, monkeypatch):
    config = tmp_path / "profiles.json"
    config.write_text('[{"cpu": 4, "memory_size": 12288}, {"memory_size": 4096, "cpu": 2}]')
    monkeypatch.setenv("AGENT_SANDBOX_TEMPLATE_PROFILES_FILE", str(config))
    sizes = profile_sizes(1, 2048)
    assert list(sizes) == [(1, 2048), (2, 4096), (4, 8192), (4, 12288), (8, 16384)]
    assert physical_names("my_reports", sizes) == (
        "abx_my_reports_1_2048_d", "abx_my_reports_2_4096", "abx_my_reports_4_8192",
        "abx_my_reports_4_12288", "abx_my_reports_8_16384",
    )
    assert selected_size(sizes) == (1, 2048)
    assert selected_size(sizes, memory_size=8192) == (4, 8192)
    assert selected_size(sizes, 4.0, 12288) == (4, 12288)
    with pytest.raises(ValueError, match="4/8192, 4/12288"):
        selected_size(sizes, cpu=4)
    with pytest.raises(ValueError, match="no matching"):
        selected_size(sizes, 4, 2048)
    assert profile_sizes(4, 8192)[0] == (4, 8192)


@pytest.mark.parametrize(("row", "error"), [
    ({"cpu": True, "memory_size": 1024}, TypeError), ({"cpu": .5, "memory_size": 1024}, ValueError),
    ({"cpu": 1, "memory_size": 1024.0}, TypeError), ({"cpu": 0, "memory_size": 4}, ValueError),
    ({"cpu": 1, "memory_size": 2**31}, ValueError), ({"cpu": 2, "wrong": 3}, ValueError),
])
def test_invalid_file(tmp_path, monkeypatch, row, error):
    config = tmp_path / "invalid.json"
    config.write_text(json.dumps([row]))
    monkeypatch.setenv("AGENT_SANDBOX_TEMPLATE_PROFILES_FILE", str(config))
    with pytest.raises(error):
        profile_sizes(2, 4096)


def test_overlong_physical_name():
    with pytest.raises(ValueError, match="36"):
        physical_names("r" * 29, [Size(2, 4096)])


@pytest.mark.parametrize("asynchronous", [False, True])
def test_fixed_template_selector_uses_real_team_and_does_not_send_a_write_on_mismatch(monkeypatch, asynchronous):
    client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com", api_key="test-key", api_key_team_id="team")
    calls = []

    def send(action, **opts):
        assert action == "GetTemplate" and opts["query"] == {"teamID": "team"}
        assert opts["path"] == {"templateID": "fixed"}
        calls.append(action)
        return 200, {}, {"teamID": "team", "templateID": "fixed", "name": "fixed", "status": {"state": "ready"},
                         "runtimeConfig": {"cpu": 2, "memorySize": 4096, "sandboxConfig": {"generation": 2}}}

    async def send_async(action, **opts):
        return send(action, **opts)

    monkeypatch.setattr(client._transport, "request", send)
    monkeypatch.setattr(client._transport, "request_async", send_async)

    def run(value):
        return asyncio.run(value) if inspect.isawaitable(value) else value

    sb, template = (client.AsyncSandbox, client.AsyncTemplate) if asynchronous else (client.Sandbox, client.Template)
    assert run(template.resolve_id("fixed", team_id="team", memory_size=4096)) == "fixed"
    with pytest.raises(ValueError, match="no matching"):
        run(sb.create("fixed", team_id="team", cpu=4.0))
    assert calls == ["GetTemplate", "GetTemplate"]
    for opts, exc in [({"snapshot_name": "team/snap", "cpu": 2}, ValueError),
                      ({"template_id": "fixed", "memory_size": None}, TypeError)]:
        with pytest.raises(exc):
            run(sb.create(team_id="team", **opts))
    assert calls == ["GetTemplate", "GetTemplate"]


@pytest.mark.parametrize("payload", [
    '[{"cpu": 4.00000001, "memory_size": 8192}]',
    '[{"cpu": 16777217, "memory_size": 8192}]',
    '[{"cpu": 4, "cpu": 8, "memory_size": 8192}]',
    '[{"cpu": NaN, "memory_size": 8192}]',
])
def test_reject_duplicate_keys_and_nonrepresentable_cpu(tmp_path, monkeypatch, payload):
    path = tmp_path / "profiles.json"
    path.write_text(payload)
    monkeypatch.setenv("AGENT_SANDBOX_TEMPLATE_PROFILES_FILE", str(path))
    with pytest.raises(ValueError):
        profile_sizes(2, 4096)
