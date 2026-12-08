"""Opt in with SDK_LIVE_TEMPLATE_PROFILES=1 and an existing dedicated Tablestore table."""
import os
import time
import uuid

import pytest

from agent_sandbox_sdk import AgentSandbox, CloudApiError, CloudResponseContractError, TemplateOperationIncomplete, UNSET


@pytest.mark.skipif(os.getenv("SDK_LIVE_TEMPLATE_PROFILES") != "1", reason="requires a hosted Team and a shared cloud table")
def test_hosted_template_profiles():
    from alibabacloud_credentials.client import Client as Credentials
    from agent_sandbox_sdk.tablestore_profiles import TemplateProfileStore
    from tablestore import OTSClient

    team, endpoint, image, ots_endpoint, instance, table = (os.environ[k] for k in (
        "SANDBOX_TEAM_ID", "SANDBOX_ENDPOINT", "SDK_ACCEPTANCE_TEMPLATE_IMAGE",
        "OTS_ENDPOINT", "OTS_INSTANCE", "OTS_TABLE"))
    ram = Credentials()
    current = ram.get_credential()
    ots = OTSClient(ots_endpoint, current.access_key_id, current.access_key_secret, instance,
                    sts_token=current.security_token or None)
    config = {"endpoint": endpoint, "credential": ram, "template_profile_store": TemplateProfileStore(ots, table)}
    if key := os.getenv("SANDBOX_API_KEY"):
        config.update(api_key=key, api_key_team_id=team)
    client, reader = AgentSandbox(**config), AgentSandbox(**config)
    native = AgentSandbox(endpoint=endpoint, credential=ram)
    tag = uuid.uuid4().hex[:10]
    args = dict(team_id=team, name="ms" + tag, client_token=tag, build_config={"image": image},
                runtime_config={"cpu": 1, "memory_size": 2048},
                resource_tags=[{"tag_key": "sdk-profile-test", "tag_value": tag}])
    default_id, ids, sandbox_id = None, [], None
    try:
        try:
            default_id = client.Template.create(**args).template.template_id
        except TemplateOperationIncomplete as exc:
            client.Template.get_operation(exc.operation_id, team_id=team).cancel()
            raise
        assert reader.Template.create(**args).template.template_id == default_id
        deadline = time.monotonic() + 300
        while True:
            profiles = reader.Template.get_info(default_id, team_id=team).template.profiles
            assert profiles[0].template_id == default_id
            assert {(p.cpu, p.memory_size) for p in profiles} >= {(1, 2048), (2, 4096), (4, 8192), (8, 16384)}
            ids = [p.template_id for p in profiles]
            states = [p.status.state if p.status is not UNSET else None for p in profiles]
            if all(state == "ready" for state in states):
                break
            assert "error" not in states and time.monotonic() < deadline, states
            time.sleep(2)
        chosen = client.Template.resolve_id(default_id, team_id=team, cpu=4, memory_size=8192)
        assert chosen in ids and chosen != default_id
        assert reader.Template.resolve_id(chosen, team_id=team) == default_id
        assert [i.template_id for i in reader.Template.list(team_id=team, resource_tags=args["resource_tags"]).next_items()] == [default_id]
        try:
            sb = client.Sandbox.create(template_id=chosen, team_id=team, cpu=4, memory_size=8192,
                                       metadata={"sdk-profile-test": tag}, network={"allow_public_traffic": False}, timeout=120)
        except (TemplateOperationIncomplete, CloudResponseContractError) as exc:
            sandbox_id = getattr(exc, "sandbox_id", None)
            raise
        sandbox_id = sb.sandbox_id
        assert sb.result.sandbox.template_id == default_id
        fresh = reader.Sandbox.connect(sb.sandbox_id, team_id=team)
        info = fresh.get_info()
        assert (info.sandbox_id, info.template_id, info.cpu, info.memory_size) == (sb.sandbox_id, default_id, 4, 8192)
        assert fresh.commands.run("printf ready").stdout == "ready"
        for attempt in range(10):
            pages = reader.Sandbox.list(team_id=team, template_id=chosen)
            found = False
            while pages.has_next and not found:
                found = any(x.sandbox_id == sb.sandbox_id for x in pages.next_items())
            if found:
                break
            if attempt == 9:
                pytest.fail("created Sandbox was absent from the filtered list")
            time.sleep(2)
        client.Template.update(chosen, team_id=team, runtime_config={"allow_internet_access": False})
        assert all(native.Template.get_info(i, team_id=team).template.runtime_config.allow_internet_access is False for i in ids)
    finally:
        try:
            if sandbox_id:
                reader.Sandbox.kill(sandbox_id, team_id=team)
                with pytest.raises(CloudApiError) as stopped:
                    reader.Sandbox.get_info(sandbox_id, team_id=team)
                assert stopped.value.status_code == 404
        finally:
            if default_id:
                client.Template.delete(default_id, team_id=team)
                for i in ids:
                    with pytest.raises(CloudApiError) as deleted:
                        native.Template.get_info(i, team_id=team)
                    assert deleted.value.status_code == 404
