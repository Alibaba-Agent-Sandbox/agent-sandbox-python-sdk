"""Drive the public preview control methods over a scripted current-service transport."""
import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import httpx
import pytest
from alibabacloud_credentials.exceptions import CredentialException

from agent_sandbox_sdk import (
    AgentSandbox, CloudApiError, CloudResponseContractError, DataConnectionUnavailable, PreviewUnsupportedError,
    UNSET, models,
)
from agent_sandbox_sdk import _preview_control


TEAM = "example-team"
DOMAIN = "cn-hangzhou.e2b.fc.aliyuncs.com"
CURRENT = "https://api." + DOMAIN
CONNECTED = {"sandboxID": "owned", "domain": DOMAIN, "envdVersion": "0.5.2",
             "envdAccessToken": "instance-token", "trafficAccessToken": "traffic-token"}


@pytest.fixture
def wire(monkeypatch):
    outgoing = []
    replies = []
    def route(request):
        outgoing.append(request)
        status, value, headers = replies.pop(0)
        return httpx.Response(status, json=value, headers=headers) if value is not None else httpx.Response(status, headers=headers)
    transport = httpx.MockTransport(route)
    sync, asynchronous = httpx.Client, httpx.AsyncClient
    monkeypatch.setattr(_preview_control, "httpx", SimpleNamespace(
        Request=httpx.Request, Client=lambda **kw: sync(transport=transport, **kw),
        AsyncClient=lambda **kw: asynchronous(transport=transport, **kw)))
    yield SimpleNamespace(sent=outgoing, add=lambda status, value=None, **headers: replies.append((status, value, headers)))
    assert not replies


def client(**changes):
    args = dict(endpoint="sandbox.cn-hangzhou.aliyuncs.com", api_key="manual-key", api_key_team_id=TEAM,
                credential=Mock(get_credential=Mock(side_effect=CredentialException("no RAM credentials")),
                                get_credential_async=Mock(side_effect=CredentialException("no RAM credentials"))))
    return AgentSandbox(**{**args, **changes})


def args_sent(req, *, method, path, json_value=None, query=None):
    assert req.url.host == "api." + DOMAIN and req.url.path == path and req.method == method
    assert req.headers["x-api-key"] == "manual-key" and req.headers.get("authorization") is None
    assert not any(h in req.headers for h in ("x-access-token", "x-acs-action", "e2b-traffic-access-token"))
    assert dict(req.url.params) == (query or {})
    if json_value is None:
        assert not req.content
    else:
        assert json.loads(req.content) == json_value


@pytest.mark.parametrize("endpoint", ["sandbox-vpc.cn-hangzhou.aliyuncs.com", "sandbox.cn-hangzhou-vpc.aliyuncs.com"])
def test_private_pop_requires_an_explicit_gateway(endpoint):
    with pytest.raises(ValueError, match="sandbox_endpoint"):
        client(endpoint=endpoint)
    with pytest.raises(ValueError, match="region"):
        client(endpoint=endpoint, domain="cn-beijing.e2b.fc.aliyuncs.com")


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("gateway,domain,bind", [
    ("cn-hangzhou-vpc.sandbox.aliyuncs.com", DOMAIN, False),
    ("cn-hangzhou-vpc.sandbox.aliyuncs.com", DOMAIN.upper(), False),
    ("cn-hangzhou-vpc.sandbox.aliyuncs.com", "CN-HANGZHOU-VPC.e2b.fc.aliyuncs.com", True),
    ("cn-hangzhou-vpc.sandbox.aliyuncs.com", "CN-BEIJING-VPC.e2b.fc.aliyuncs.com", False),
    ("cn-hangzhou-vpc.sandbox.aliyuncs.com", "cn-hangzhou.sandbox.aliyuncs.com", False),
    ("cn-hangzhou-vpc.sandbox.aliyuncs.com", "cn-hangzhou-vpc.sandbox.aliyuncs.com", True),
    (DOMAIN, "cn-hangzhou-vpc.sandbox.aliyuncs.com", True),
    ("custom.example.test", "custom.example.test", True),
    ("CUSTOM.EXAMPLE.TEST:443", "custom.example.test", True),
    ("custom.example.test:8443", "custom.example.test", False),
    ("custom.example.test:8443", "custom.example.test:8443", False),
])
def test_private_gateway_does_not_bind_a_public_instance(wire, asynchronous, gateway, domain, bind):
    address = {"domain": gateway} if ":" in gateway else {"sandbox_endpoint": "https://api." + gateway}
    cloud = client(endpoint="https://SANDBOX-VPC.CN-HANGZHOU.ALIYUNCS.COM:443/", **address)
    sandboxes = cloud.AsyncSandbox if asynchronous else cloud.Sandbox
    wire.add(200, {**CONNECTED, "domain": domain})
    value = sandboxes.connect("owned", team_id=TEAM)
    sb = asyncio.run(value) if asynchronous else value
    assert sb.result.sandbox.domain == domain
    assert [request.url.host for request in wire.sent] == ["api." + gateway.split(":")[0].lower()]
    assert wire.sent[0].url.port == httpx.URL("https://api." + gateway).port
    if ":" in domain:
        with pytest.raises(ValueError, match="different instance"):
            sb.with_options(sandbox_url="https://49983-other." + domain)
        shared = sb.with_options(sandbox_url="https://sandbox." + domain)
        assert shared.envd_api_url == "https://sandbox." + domain
        with pytest.raises(DataConnectionUnavailable):
            _ = shared.envd_direct_url
        assert sb.with_options(sandbox_url="https://49983-owned." + domain).envd_api_url == "https://49983-owned." + domain
    if bind:
        assert sb.envd_api_url == sb.envd_direct_url == "https://49983-owned." + domain
        assert sb.get_host(8080) == "8080-owned." + domain
        return
    with pytest.raises(DataConnectionUnavailable):
        _ = sb.envd_api_url
    with pytest.raises(DataConnectionUnavailable):
        _ = sb.envd_direct_url
    with pytest.raises(DataConnectionUnavailable):
        sb.get_host(8080)


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("domain,confirmed", [
    (DOMAIN, False), ("cn-beijing.e2b.fc.aliyuncs.com", False),
    ("cn-hangzhou-vpc.sandbox.aliyuncs.com.", False),
    ("cn-hangzhou-vpc.sandbox.aliyuncs.com", True),
])
def test_custom_envd_does_not_change_the_business_domain(wire, asynchronous, domain, confirmed):
    gateway = "https://api.cn-hangzhou-vpc.sandbox.aliyuncs.com"
    custom = "https://envd.example.test"
    cloud = client(sandbox_endpoint=gateway, sandbox_url=custom)
    resource = cloud.AsyncSandbox if asynchronous else cloud.Sandbox
    wire.add(200, {**CONNECTED, "domain": domain})
    call = resource.connect("owned", team_id=TEAM)
    handle = asyncio.run(call) if asynchronous else call
    assert handle.envd_api_url == handle.envd_direct_url == custom
    override = handle.with_options(sandbox_url="https://49983-owned." + domain)
    cleared = override.with_options(sandbox_url="")
    for sb in (handle, override, cleared):
        assert sb.sandbox_domain == domain
        if confirmed:
            assert sb.get_host(8080) == "8080-owned." + domain
            assert sb.get_mcp_url() == "https://50005-owned." + domain + "/mcp"
        else:
            with pytest.raises(DataConnectionUnavailable, match="port"):
                sb.get_host(8080)
            with pytest.raises(DataConnectionUnavailable, match="port"):
                sb.get_mcp_url()
    if confirmed:
        assert cleared.envd_api_url == cleared.envd_direct_url == "https://49983-owned." + domain
    else:
        with pytest.raises(DataConnectionUnavailable):
            _ = cleared.envd_api_url
    assert len(wire.sent) == 1


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_private_envd_and_file_origins_are_independent(wire, asynchronous):
    private = "cn-hangzhou-vpc.e2b.fc.aliyuncs.com"
    cloud = client(sandbox_endpoint="https://api." + private)
    resource = cloud.AsyncSandbox if asynchronous else cloud.Sandbox

    def create(**options):
        wire.add(201, {**CONNECTED, "templateID": "actual"}, **{"x-request-id": "created"})
        call = resource.create("base", team_id=TEAM, **options)
        return asyncio.run(call) if asynchronous else call

    shared = "https://sandbox." + private
    direct = "https://49983-owned." + private
    sb = create(envd_url=shared)
    assert sb.envd_api_url == shared
    with pytest.raises(DataConnectionUnavailable):
        _ = sb.envd_direct_url
    files = create(envd_direct_url=direct)
    assert files.envd_direct_url == direct
    with pytest.raises(DataConnectionUnavailable):
        _ = files.envd_api_url
    with pytest.raises(DataConnectionUnavailable):
        _ = files.commands
    both = create(envd_url=shared, envd_direct_url=direct)
    for sign in ("download_url", "upload_url"):
        link = getattr(files, sign)("/demo")
        assert link == getattr(both, sign)("/demo")
        assert link.startswith(direct + "/files?") and "signature=" in link
    for handle in (sb, files, both):
        with pytest.raises(DataConnectionUnavailable):
            handle.get_host(8080)
    for url, reason in (
        ("https://49983-owned.cn-beijing-vpc.e2b.fc.aliyuncs.com", "region"),
        ("https://49983-other." + private, "instance"),
        ("https://8080-owned." + private, "port"),
        (shared, "instance-specific"),
    ):
        with pytest.raises(CloudResponseContractError, match=reason) as caught:
            create(envd_direct_url=url)
        error = caught.value
        assert error.sandbox_id == "owned" and error.template_id == "actual"
        assert error.request_id == "created" and error.status_code == 201
        assert url not in str(error) and "contract" not in str(error)
    assert len(wire.sent) == 7


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_shared_sandbox_url_routes_envd_without_inventing_a_direct_url(wire, monkeypatch, asynchronous):
    private = "cn-hangzhou-vpc.e2b.fc.aliyuncs.com"
    shared, direct = "https://sandbox." + private, "https://49983-owned." + private
    cloud = client(sandbox_endpoint="https://api." + private, sandbox_url=shared)
    service = cloud.AsyncSandbox if asynchronous else cloud.Sandbox

    def create(override):
        wire.add(201, CONNECTED)
        call = service.create("base", team_id=TEAM, envd_direct_url=override)
        return asyncio.run(call) if asynchronous else call

    with pytest.raises(CloudResponseContractError, match="instance-specific"):
        create(shared)
    assert create(direct).envd_direct_url == direct
    sb = create(None)
    assert sb.envd_api_url == shared
    with pytest.raises(DataConnectionUnavailable):
        _ = sb.envd_direct_url
    with pytest.raises(DataConnectionUnavailable):
        sb.download_url("/demo")
    with pytest.raises(DataConnectionUnavailable):
        sb.get_host(8080)

    send = (AsyncMock if asynchronous else Mock)(side_effect=lambda request, **kw: httpx.Response(204, request=request))
    monkeypatch.setattr(httpx.AsyncClient if asynchronous else httpx.Client, "send", send)
    assert asyncio.run(sb.is_running()) if asynchronous else sb.is_running()
    send.assert_called_once()
    request = send.call_args.args[0]
    assert str(request.url) == shared + "/health"
    assert request.headers["x-access-token"] == CONNECTED["envdAccessToken"]
    assert request.headers["e2b-sandbox-id"] == "owned" and "x-api-key" not in request.headers
    assert len(wire.sent) == 3


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_current_sandbox_lifecycle_uses_only_team_key_and_actual_responses(wire, asynchronous):
    async def workflow():
        cloud = client()
        resource = cloud.AsyncSandbox if asynchronous else cloud.Sandbox
        async def result(call):
            return await call if asynchronous else call
        wire.add(201, CONNECTED)
        sb = await result(resource.create("base", team_id=TEAM, timeout=120, metadata={"tag": "sample"},
                         api_headers={"X-Sandbox-Scope": "selected"}, env_vars={"CASE": "value"}, network={"allow_public_traffic": False, "allow_internet_access": False}))
        args_sent(wire.sent[-1], method="POST", path="/sandboxes", json_value={
            "templateID": "base", "timeout": 120, "metadata": {"tag": "sample"}, "envVars": {"CASE": "value"},
            "secure": True, "network": {"allowPublicTraffic": False}, "allow_internet_access": False})
        assert type(sb.result) is models.SandboxConnectionResult and sb.team_id == TEAM
        assert sb.result.sandbox.team_id is UNSET and sb.result.sandbox.sandbox_id == "owned"
        assert sb.result.sandbox.state is sb.result.sandbox.on_timeout is sb.result.sandbox.auto_resume is UNSET
        assert sb.result.code is sb.result.message is sb.result.request_id is None
        assert sb.envd_api_url == "https://49983-owned." + DOMAIN and sb.files is not None
        wire.add(200, {"sandboxID": "owned", "state": "snapshot_failed", "metadata": {"tag": "sample"},
                       "clientID": "original", "newField": 7, "templateID": "base"})
        info = await result(sb.get_info(api_headers={"x-request-id": "trace"}))
        args_sent(wire.sent[-1], method="GET", path="/sandboxes/owned")
        assert wire.sent[-1].headers["x-sandbox-scope"] == "selected"
        assert wire.sent[-1].headers["x-request-id"] == "trace"
        assert type(info) is models.SandboxInfo and info.state == "snapshot_failed" and info.team_id is UNSET
        assert (info.extra_fields, info.template_id) == ({"clientID":"original", "newField":7}, "base")
        wire.add(204)
        updated = await result(sb.update(timeout=250))
        args_sent(wire.sent[-1], method="POST", path="/sandboxes/owned/timeout", json_value={"timeout": 250})
        assert type(updated) is models.SandboxInfo and updated.api_metadata.status_code == 204
        assert updated.sandbox_id is updated.timeout is updated.state is UNSET
        wire.add(204)
        rules = {"example.org": [{"transform": {"headers": {"X-Example": "abc"}}}]}
        await result(sb.update(network={"allow_internet_access": False, "allow_out": ["example.org"], "rules": rules}))
        args_sent(wire.sent[-1], method="PUT", path="/sandboxes/owned/network",
                  json_value={"allow_internet_access": False, "allowOut": ["example.org"], "rules": rules})
        wire.add(204)
        paused = await result(sb.pause(memory=True))
        args_sent(wire.sent[-1], method="POST", path="/sandboxes/owned/pause", json_value={"memory": True})
        assert type(paused) is models.OperationSuccessResult and paused == {}
        assert json.dumps(paused) == "{}" and paused.code is paused.message is None
        wire.add(200, {"code": "200", "message": "ok", "requestId": "receipt-id"})
        populated = await result(sb.pause())
        assert populated == {"code": "200", "message": "ok", "request_id": "receipt-id"}
        assert json.loads(json.dumps(populated)) == populated
        wire.add(204, {"code": "200"})
        with pytest.raises(CloudResponseContractError):
            await result(sb.pause())
        wire.add(201, {**CONNECTED, "envdAccessToken": "refreshed", "code": "connected",
                       "message": "", "requestId": "body-id"}, **{"X-Request-Id": "header-id"})
        assert await result(sb.connect()) is sb and sb.result.sandbox.access_token == "refreshed"
        assert (sb.result.code, sb.result.message, sb.result.request_id) == ("connected", "", "body-id")
        args_sent(wire.sent[-1], method="POST", path="/sandboxes/owned/connect", json_value={})
        wire.add(204, **{"X-Request-Id": "delete-id"})
        deleted = await result(sb.kill())
        assert type(deleted) is models.OperationSuccessResult
        assert deleted == {} and deleted.code is deleted.message is None
        assert deleted.request_id == deleted.api_metadata.request_id == "delete-id"
        args_sent(wire.sent[-1], method="DELETE", path="/sandboxes/owned")
        wire.add(404, {"code": "SandboxExpired", "message": "ended"})
        with pytest.raises(CloudApiError) as exc:
            await result(sb.get_info())
        assert (exc.value.status_code, exc.value.code) == (404, "SandboxExpired")
        before_list = len(wire.sent)
        page = resource.list(team_id=TEAM, state=["snapshotting", "terminated"], max_results=8)
        assert len(wire.sent) == before_list
        wire.add(200, [{"sandboxID": "owned", "state": "terminated"}], **{"x-next-token": "cursor+/="})
        items = await result(page.next_items())
        args_sent(wire.sent[-1], method="GET", path="/v2/sandboxes",
                  query={"state":"snapshotting,terminated", "limit":"8"})
        assert type(page.last_result) is models.SandboxPage and items[0].state == "terminated"
        wire.add(200, [])
        assert await result(page.next_items()) == [] and not page.has_next
        assert wire.sent[-1].url.params["nextToken"] == "cursor+/=" and len(wire.sent) == before_list + 2
    asyncio.run(workflow())


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_preview_invalid_or_unsupported_inputs_cannot_resolve_a_key_or_send(wire, asynchronous):
    cloud = client(api_key=None, api_key_team_id=None)
    resource = cloud.AsyncSandbox if asynchronous else cloud.Sandbox
    for method, args, fields in (
        (resource.create, ("base",), ("client_token", "idle_timeout", "paused_retention", "resource_tags")),
        (resource.update, ("owned",), ("idle_timeout", "volume_mounts")),
    ):
        for field in fields:
            with pytest.raises(TypeError, match=field):
                method(*args, team_id=TEAM, **{field: None})
    for name, positional, kwargs in (
        ("update", ("owned",), {"timeout": 200, "network": {"deny_out": []}}),
        ("list", (), {"metadata": {"region": "test"}, "resource_tags": [{"tag_key":"env","tag_value":"qa"}]}),
    ):
        reason = "timeout and network in separate calls" if name == "update" else "metadata cannot be combined"
        with pytest.raises(PreviewUnsupportedError, match=reason):
            value = getattr(resource, name)(*positional, team_id=TEAM, **kwargs)
            if name == "list":
                value = value.next_items()
            if asynchronous:
                asyncio.run(value)
    other = client()
    with pytest.raises(ValueError, match="team_id"):
        other.Sandbox.kill("owned", team_id="another-team")
    assert not wire.sent


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_create_gen2_sandbox_translates_source_and_settings_without_widening_scope(wire, asynchronous):
    cloud = client()  # An already-issued Team Key alone can start an ordinary template.
    resource = cloud.AsyncSandbox if asynchronous else cloud.Sandbox
    def create(**kwargs):
        result = resource.create(team_id=TEAM, **kwargs)
        return asyncio.run(result) if asynchronous else result

    volume = [{"name": "work", "path": "/mnt/.cache"}]
    ingress = {"vpc_id": "vpc", "security_group_id": "sg-in", "v_switch_ids": ["vsw-in"]}
    egress = {**ingress, "security_group_id": "sg-out"}
    identity = {"name": "workload", "session_policy": {"Version": "1"}, "role_domains": ["oss.example"]}
    replacements = [{"placeholder": "EXAMPLE_VALUE", "value": "test-value"}]
    rules = {"example.org": [{"transform": {"tls_skip_verify": True}}],
             "[2001:db8::1]:443": [{"transform": {"tls_skip_verify": False}}],
             "files.example:8443": [{"transform": {
        "header_value_replacements": replacements, "tls_skip_verify": False, "headers": {"X-Trace": "abc"}}}]}
    sandbox_id = "sbx-c1-abcdefghijklm-work"
    wire.add(200, {**CONNECTED, "sandboxID": sandbox_id})
    handle = create(template_id="gen2-work-id", sandbox_id=sandbox_id, volume_mounts=volume,
                    metadata={"user": "marker"}, on_timeout="pause", auto_resume=True,
                    ingress_vpc_config=ingress, egress_vpc_config=egress, iam={"managed_identity": identity},
                    network={"rules": rules})
    assert handle.sandbox_id == sandbox_id and handle.result.api_metadata.status_code == 200
    req = wire.sent[-1]
    assert req.method == "POST" and req.url.path == "/sandboxes" and req.headers["x-api-key"] == "manual-key"
    data = json.loads(req.content)
    metadata = data.pop("metadata")
    assert metadata["user"] == "marker" and metadata["fc.sandbox.id"] == sandbox_id
    assert json.loads(metadata["fc.sandbox.network.portforwardvpc"]) == {
        "vpcId": "vpc", "securityGroupId": "sg-in", "vSwitchIds": ["vsw-in"]}
    assert json.loads(metadata["fc.sandbox.network.vpc"])["securityGroupId"] == "sg-out"
    assert metadata["fc.sandbox.identity.name"] == "workload"
    assert json.loads(metadata["fc.sandbox.identity.role.policy"]) == {"Version": "1"}
    assert json.loads(metadata["fc.sandbox.identity.role.domains"]) == ["oss.example"]
    sent_rules = data.pop("network")["rules"]
    for host, expected in (("example.org", "true"), ("[2001:db8::1]:443", "false")):
        assert sent_rules[host][0]["transform"]["headers"]["fc.sandbox.network.tls-skip-verify"] == expected
    headers = sent_rules["files.example:8443"][0]["transform"]["headers"]
    assert headers["X-Trace"] == "abc" and headers["fc.sandbox.network.tls-skip-verify"] == "false"
    assert json.loads(headers["fc.sandbox.network.header-value-replacements"]) == replacements
    assert data == {"templateID": "gen2-work-id", "secure": True, "volumeMounts": volume,
                    "autoPause": True, "autoResume": {"enabled": True}}
    assert rules["files.example:8443"][0]["transform"]["headers"] == {"X-Trace": "abc"}

    wire.add(201, CONNECTED)
    create(snapshot_name="My Team/work:v1", on_timeout="kill", auto_resume=False)
    args_sent(wire.sent[-1], method="POST", path="/sandboxes", json_value={
        "templateID": "My Team/work:v1", "autoPause": False, "autoResume": {"enabled": False}, "secure": True})
    wire.add(201, CONNECTED)
    with pytest.raises(CloudResponseContractError, match="sandboxID") as exc:
        create(template_id="gen2-id", sandbox_id="a-different-id")
    assert getattr(exc.value, "sandbox_id", None) is None


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_ordinary_template_names_reach_the_team_gateway(wire, monkeypatch, asynchronous):
    cloud = client()
    resource = cloud.AsyncSandbox if asynchronous else cloud.Sandbox
    def run(name):
        result = resource.create(team_id=TEAM, template_name=name)
        return asyncio.run(result) if asynchronous else result

    name = "cf667cba-d43d-4e82-88ac-80db422d5660"
    row = {"templateID": "tmpl-physical", "teamID": TEAM, "name": name,
           "runtimeConfig": {"sandboxConfig": {"generation": 2}}}
    replies = []
    def read(action, **kwargs):
        assert action == "ListTemplates" and kwargs["query"]["teamID"] == TEAM
        if kwargs["query"]["prefix"] == "abx_" + name + "_":
            return 200, {}, {"code": "200", "templates": []}
        assert kwargs["query"]["prefix"] == name
        return 200, {}, {"code": "200", **replies.pop(0)}
    async def read_async(*args, **kwargs):
        return read(*args, **kwargs)
    monkeypatch.setattr(cloud._transport, "request", read)
    monkeypatch.setattr(cloud._transport, "request_async", read_async)

    replies.extend([{"templates": [{"templateID": "other", "teamID": TEAM, "name": name,
                                    "templateType": "layer"}], "nextToken": "next"}, {"templates": [row]}])
    wire.add(201, CONNECTED)
    assert run(name).sandbox_id == "owned"
    args_sent(wire.sent[-1], method="POST", path="/sandboxes", json_value={"templateID": name, "secure": True})
    for rows in ([], [{**row, "name": "different"}],
                 [{**row, "runtimeConfig": {"sandboxConfig": {"generation": 1}}}], [{**row, "templateID": name}]):
        replies.append({"templates": rows})
        wire.add(201, CONNECTED)
        assert run(name).sandbox_id == "owned"
        assert json.loads(wire.sent[-1].content)["templateID"] == name
    replies.append({"templates": [row, {**row, "templateID": "duplicate"}]})
    with pytest.raises(ValueError, match="multiple templates"):
        run(name)
    assert len(wire.sent) == 5 and not replies


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_current_l4_uses_team_key_and_validates_returned_endpoint(wire, asynchronous):
    resource = client().AsyncSandbox if asynchronous else client().Sandbox
    def resolve(value):
        return asyncio.run(value) if asynchronous else value

    wire.add(200, CONNECTED)
    handle = resolve(resource.connect("owned", team_id=TEAM))
    endpoint = {"host": "172.16.0.10", "port": 30442, "internalPort": 5900, "protocol": "tcp"}
    wire.add(200, {**endpoint, "extension": {"enabled": False}}, **{"x-request-id": "req-1"})
    result = resolve(handle.allocate_l4_endpoint(internal_port=5900, protocol="TCP"))
    args_sent(wire.sent[-1], method="POST", path="/sandboxes/owned/fc-l4-ip",
              json_value={"internalPort": 5900, "protocol": "TCP"})
    assert type(result) is models.L4EndpointInfo
    assert (result.host, result.port, result.internal_port, result.protocol) == (
        "172.16.0.10", 30442, 5900, "tcp")
    assert result.api_metadata.request_id == "req-1"
    assert result.extra_fields == {"extension": {"enabled": False}}
    wire.add(200, {**endpoint, "host": "测试.example", "port": 0, "internalPort": 8080, "protocol": "gateway-v2"})
    result = resolve(handle.allocate_l4_endpoint(internal_port=5900, protocol="Future-V2"))
    assert json.loads(wire.sent[-1].content)["protocol"] == "Future-V2"
    assert (result.port, result.internal_port, result.protocol) == (0, 8080, "gateway-v2")
    assert result.host == "测试.example"
    for key, wrong in (("host", None), ("port", None), ("internalPort", "8080"), ("port", 2**31),
                       ("internalPort", -(2**31)-1), ("protocol", None), ("protocol", 7)):
        wire.add(200, {**endpoint, key: wrong}, **{"x-request-id": "malformed"})
        with pytest.raises(CloudResponseContractError, match=key) as malformed:
            resolve(handle.allocate_l4_endpoint(internal_port=5900))
        assert malformed.value.request_id == "malformed"
    wire.add(400, {"code": "InvalidPort"}, **{"x-request-id": "rejected"})
    with pytest.raises(CloudApiError) as rejected:
        resolve(handle.allocate_l4_endpoint(internal_port=49983, protocol=""))
    assert rejected.value.request_id == "rejected"
    assert json.loads(wire.sent[-1].content) == {"internalPort": 49983, "protocol": ""}
    wire.add(400, {"code": "InvalidProtocol"}, **{"x-request-id": "unsupported-protocol"})
    with pytest.raises(CloudApiError) as unsupported:
        resolve(handle.allocate_l4_endpoint(internal_port=5900, protocol="Unknown"))
    assert json.loads(wire.sent[-1].content)["protocol"] == "Unknown"
    assert (unsupported.value.status_code, unsupported.value.code, unsupported.value.request_id) == (
        400, "InvalidProtocol", "unsupported-protocol")
    wire.add(403, {"code": "Forbidden", "message": "missing allocation permission"})
    with pytest.raises(CloudApiError) as error:
        resolve(resource.allocate_l4_endpoint("owned", team_id=TEAM, internal_port=5900))
    assert json.loads(wire.sent[-1].content) == {"internalPort": 5900}
    assert error.value.status_code == 403 and error.value.code == "Forbidden"


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_current_credential_failure_and_redirect_are_not_replayed(wire, asynchronous):
    c = client()
    resource = c.AsyncSandbox if asynchronous else c.Sandbox
    for status in (401, 403, 307, 429, 503):
        wire.add(status, {"code":str(status)}, location="https://other.example.invalid")
        with pytest.raises(CloudApiError) as err:
            value = resource.create("base", team_id=TEAM, request_timeout=1)
            if asynchronous:
                asyncio.run(value)
        assert err.value.status_code == status
    assert [r.url.host for r in wire.sent] == ["api." + DOMAIN]*5


def test_current_connection_never_infers_data_origin_from_another_host(wire):
    c = client()
    wire.add(201, {**CONNECTED, "domain": "other.example.test"})
    handle = c.Sandbox.create("base", team_id=TEAM)
    with pytest.raises(DataConnectionUnavailable):
        handle.is_running()
    assert len(wire.sent) == 1 and handle.team_id == TEAM
    wire.add(200, {**CONNECTED, "sandboxID": "different"})
    with pytest.raises(CloudResponseContractError, match="sandboxID"):
        handle.connect()
    wire.add(201, {"sandboxID":"created-id"})
    with pytest.raises(CloudResponseContractError) as exc:
        c.Sandbox.create("base", team_id=TEAM)
    assert exc.value.sandbox_id == "created-id"
    assert handle.result.sandbox.sandbox_id == "owned"


def test_direct_key_configuration_requires_its_team_and_single_destination(wire):
    for settings in ({"api_key_team_id": None}, {"api_key": None}, {"api_key": "bad\nkey"},
                     {"sandbox_endpoint": "https://api.cn-beijing.sandbox.aliyuncs.com"},
                     {"endpoint": "https://custom.example.test"}):
        with pytest.raises(ValueError):
            client(**settings)
    with pytest.raises(ValueError):
        client().Sandbox.get_info("owned", team_id=TEAM, api_headers={"Authorization": "forged"})
    assert not wire.sent


def test_preview_runtime_types_follow_the_current_response():
    from typing import get_args, get_type_hints
    c = client()
    for resource in (c.Sandbox, c.AsyncSandbox):
        assert get_type_hints(resource.get_info)["return"] is models.SandboxInfo
        assert get_type_hints(resource.update)["return"] is models.SandboxInfo
        assert get_type_hints(resource.pause)["return"] is models.OperationSuccessResult
        assert get_args(get_type_hints(resource.list)["return"]) == (models.SandboxInfo, models.SandboxPage)


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_current_receipt_projects_the_canonical_fields(wire, asynchronous):
    async def run(value):
        return await value if asynchronous else value

    async def exercise():
        cloud = client()
        resource = cloud.AsyncSandbox if asynchronous else cloud.Sandbox
        wire.add(201, {**CONNECTED, "templateID": "returned", "alias": "only-alias", "clientID": "client-id"},
                 **{"x-request-id": "create-request"})
        handle = await run(resource.create("requested", team_id=TEAM))
        receipt = handle.result
        assert type(receipt) is models.SandboxConnectionResult
        assert receipt.request_id == receipt.api_metadata.request_id == "create-request"
        assert receipt.message is receipt.code is None
        assert receipt.sandbox.template_id == "returned"
        assert receipt.sandbox.team_id is UNSET and handle.team_id == TEAM
        assert receipt.sandbox.extra_fields == {"clientID": "client-id", "alias": "only-alias", "envdVersion": "0.5.2"}
        assert receipt.sandbox.access_token == "instance-token" and handle.traffic_access_token == "traffic-token"
        assert not hasattr(receipt, "template_id") and not hasattr(receipt.sandbox, "envd_access_token")
        assert not hasattr(receipt.sandbox, "alias")

        row = {"sandboxID": "owned", "teamID": TEAM, "state": "running", "templateID": "returned",
               "allowInternetAccess": False, "diskSizeMB": 15_625, "memoryMB": 2_048, "cpuCount": 2,
               "network": {"allowOut": [], "allowPublicTraffic": False, "maskRequestHost": None,
                           "rules": {"host": [{"transform": {"headers": {"Authorization": "private-value"}}}]},
                           "egressProxy": {"password": "private-value"}},
               "lifecycle": {"onTimeout": "pause", "autoResume": False},
               "metadata": {"UPPER_key": "zero", "fc.sandbox.private": "hidden"},
               "volumeMounts": [{"name": "reports", "path": "/mnt/reports", "extraToken": "hidden"}],
               "envdAccessToken": "no-detail-token"}
        wire.add(200, row)
        info = await run(handle.get_info())
        pages = resource.list(team_id=TEAM, next_token=None)
        wire.add(200, [row])
        (listed,) = await run(pages.next_items())
        assert "limit" not in wire.sent[-1].url.params
        assert "state" not in wire.sent[-1].url.params
        assert "nextToken" not in wire.sent[-1].url.params
        assert pages.last_result.max_results is UNSET
        for item in (info, listed):
            assert type(item) is models.SandboxInfo
            assert (item.sandbox_id, item.team_id, item.template_id, item.state) == ("owned", TEAM, "returned", "running")
            assert item.cpu == 2 and item.disk_size == 15_625 and item.memory_size == 2_048
            assert item.extra_fields["memoryMB"] == 2048
            assert not hasattr(item, "cpu_count") and not hasattr(item, "memory_mb")
            assert item.network.allow_public_traffic is item.network.allow_internet_access is False
            assert item.network.mask_request_host is UNSET and item.network.allow_out == []
            assert item.network.extra_fields == {} and "network" not in item.extra_fields
            mount, = item.volume_mounts
            assert (mount.name, mount.path, mount.extra_fields) == ("reports", "/mnt/reports", {})
            assert item.on_timeout == "pause" and item.auto_resume is False
            assert item.metadata == row["metadata"]
            assert item.network.rules == row["network"]["rules"]
        assert info.extra_fields["envdAccessToken"] == "no-detail-token"
        assert "envdAccessToken" not in listed.extra_fields
        wire.add(200, {"sandboxID": "owned", "state": "running", "volumeMounts": []})
        assert (await run(handle.get_info())).volume_mounts == []
        wire.add(200, {"sandboxID": "owned", "state": "running"})
        assert (await run(handle.get_info())).volume_mounts is UNSET
        wire.add(200, {"sandboxID": "owned", "state": "running", "volumeMounts": [{"name": "reports"}]})
        with pytest.raises(CloudResponseContractError):
            await run(handle.get_info())
        wire.add(200, [{"sandboxID": "partial", "state": "future_success", "network": None,
                        "lifecycle": None, "metadata": None, "cpuCount": 0, "memoryMB": 0}])
        (partial,) = await run(resource.list(team_id=TEAM).next_items())
        assert partial.state == "future_success"
        assert partial.network is partial.team_id is partial.metadata is partial.on_timeout is UNSET
        assert partial.cpu == partial.memory_size == 0

    asyncio.run(exercise())


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_future_timeout_action_is_read_without_changing_create_dispatch(wire, asynchronous):
    cloud = client()
    resource = cloud.AsyncSandbox if asynchronous else cloud.Sandbox

    def run(value):
        return asyncio.run(value) if asynchronous else value

    row = {**CONNECTED, "state": "running", "lifecycle": {"onTimeout": "future"}}
    wire.add(201, row)
    assert run(resource.create("base", team_id=TEAM)).result.sandbox.on_timeout == "future"
    wire.add(200, row)
    assert run(resource.connect("owned", team_id=TEAM)).result.sandbox.on_timeout == "future"
    wire.add(200, row)
    assert run(resource.get_info("owned", team_id=TEAM)).on_timeout == "future"
    wire.add(200, [row])
    assert run(resource.list(team_id=TEAM).next_items())[0].on_timeout == "future"
    with pytest.raises(ValueError):
        run(resource.create("base", team_id=TEAM, on_timeout="future"))
    assert len(wire.sent) == 4


@pytest.mark.parametrize("wire_field,value", [
    ("memoryMB", "private-value"), ("cpuCount", True), ("diskSizeMB", 1.0),
    ("allowInternetAccess", 1), ("network", "private-value"), ("network", {"allowOut": [False]}),
    ("lifecycle", {"autoResume": "private-value"}), ("teamID", "other"), ("state", None),
])
def test_invalid_present_fields_cannot_become_a_valid_public_sandbox(wire, wire_field, value):
    row = {"sandboxID": "owned", "state": "running", wire_field: value}
    wire.add(200, row)
    with pytest.raises(CloudResponseContractError) as caught:
        client().Sandbox.get_info("owned", team_id=TEAM)
    assert "private-value" not in str(caught.value)


@pytest.mark.parametrize("resource", ["Sandbox", "AsyncSandbox"])
def test_empty_sandbox_id_preserves_the_service_assigned_id(wire, resource):
    def create():
        result = getattr(client(), resource).create("base", team_id=TEAM, sandbox_id="")
        return asyncio.run(result) if resource == "AsyncSandbox" else result

    wire.add(201, CONNECTED)
    assert create().sandbox_id == "owned"
    assert json.loads(wire.sent[-1].content)["metadata"]["fc.sandbox.id"] == ""

    wire.add(201, {"sandboxID": "owned"}, **{"x-request-id": "created"})
    with pytest.raises(CloudResponseContractError) as caught:
        create()
    assert caught.value.sandbox_id == "owned"
    assert caught.value.request_id == "created"


@pytest.mark.parametrize("missing", ["domain", "envdVersion", "envdAccessToken"])
def test_malformed_create_retains_the_service_id_for_cleanup(wire, missing):
    response = dict(CONNECTED)
    del response[missing]
    wire.add(201, response)
    with pytest.raises(CloudResponseContractError) as caught:
        client().Sandbox.create("base", team_id=TEAM)
    assert caught.value.sandbox_id == "owned" and caught.value.field_path == "$." + missing
    wire.add(204)
    assert client().Sandbox.kill(caught.value.sandbox_id, team_id=TEAM).api_metadata.status_code == 204


def test_optional_descriptive_fields_do_not_block_cleanup(wire):
    resource = client().Sandbox
    wire.add(201, {**CONNECTED, "templateID": {"malformed": "private-value"}, "alias": None})
    handle = resource.create("base", team_id=TEAM)
    assert handle.result.sandbox.template_id is UNSET and handle.result.sandbox.extra_fields["alias"] is None
    wire.add(204)
    assert handle.kill().api_metadata.status_code == 204


@pytest.mark.parametrize("mode", ["Sandbox", "AsyncSandbox"])
def test_missing_current_gateway_cannot_fall_back_to_pop(mode):
    cloud = AgentSandbox(endpoint="https://custom.example.test", credential=Mock())
    resource = getattr(cloud, mode)
    with pytest.raises(PreviewUnsupportedError, match="sandbox_endpoint"):
        result = resource.get_info("s", team_id=TEAM)
        if mode == "AsyncSandbox":
            asyncio.run(result)
    assert not cloud._transport._credential.mock_calls


@pytest.mark.parametrize("spelling", ["teamID", "teamId"])
def test_another_teams_create_receipt_does_not_offer_a_cleanup_id(wire, spelling):
    wire.add(201, {**CONNECTED, spelling: "elsewhere"})
    with pytest.raises(CloudResponseContractError) as caught:
        client().Sandbox.create("base", team_id=TEAM)
    assert caught.value.field_path == "$." + spelling
    assert not hasattr(caught.value, "sandbox_id")
    assert len(wire.sent) == 1


@pytest.mark.parametrize("asynchronous", [True, False])
def test_minimum_and_default_timeout_are_preserved_on_current_service(wire, asynchronous):
    async def run(call):
        return await call if asynchronous else call

    async def exercise():
        resource = client().AsyncSandbox if asynchronous else client().Sandbox
        for timeout, body in ((0, {"timeout": 0}), (1, {"timeout": 1}), (59, {"timeout": 59}), (61, {"timeout": 61})):
            wire.add(201, CONNECTED)
            sb = await run(resource.create("base", team_id=TEAM, timeout=timeout))
            args_sent(wire.sent[-1], method="POST", path="/sandboxes", json_value={
                "templateID": "base", "secure": True, **body,
            })
        wire.add(204)
        await run(sb.update(timeout=5))
        args_sent(wire.sent[-1], method="POST", path="/sandboxes/owned/timeout", json_value={"timeout": 5})
        wire.add(200, CONNECTED)
        await run(sb.connect(timeout=3))
        args_sent(wire.sent[-1], method="POST", path="/sandboxes/owned/connect", json_value={"timeout": 3})

    asyncio.run(exercise())


@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize("extra, expected", [
    ({"metadata": {"private-name\n": 3}}, "$.metadata.*"),
    ({"env_vars": {"private-name\n": 3}}, "$.envVars.*"),
    ({"network": {"rules": {"private-name\n": [{"transform": {"headers": {"private-name\n": 3}}}]}}},
     "$.network.rules.*[0].transform.headers.*"),
])
def test_invalid_map_values_show_only_declared_field_paths(wire, asynchronous, extra, expected):
    resource = client().AsyncSandbox if asynchronous else client().Sandbox
    with pytest.raises(ValueError) as failure:
        result = resource.create("base", team_id=TEAM, **extra)
        if asynchronous:
            asyncio.run(result)
    assert expected in str(failure.value)
    assert "private-name" not in str(failure.value)
    assert "\n" not in str(failure.value)
    assert not wire.sent


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_sandbox_gateway_preserves_independent_selectors_options_and_receipts(wire, use_async):
    from urllib.parse import parse_qs

    resource = client().AsyncSandbox if use_async else client().Sandbox

    def run(value):
        return asyncio.run(value) if use_async else value

    uuid = "77121e9d-88d4-4bae-aef4-6d6ec715262e"
    for field, selector in (("snapshot_id", uuid), ("snapshot_id", "opaque-id"), ("snapshot_name", "Team/name:tag"),
                            ("template_id", uuid), ("template_id", "looks/qualified"),
                            ("template_name", "ordinary:tag"), ("template_id", ""), ("template_name", "")):
        wire.add(201, CONNECTED, **{"x-request-id": "create-id"})
        created = run(resource.create(team_id=TEAM, **{field: selector}, timeout=0))
        args_sent(wire.sent[-1], method="POST", path="/sandboxes",
                  json_value={"templateID": selector, "timeout": 0, "secure": True})
        assert created.result.request_id == created.result.api_metadata.request_id == "create-id"

    raw = {key: json.dumps({"mountPoints": []}) for key in (
        "fc.sandbox.storage.oss", "fc.sandbox.storage.agenticfs", "fc.sandbox.storage.agenticbucket",
        "fc.sandbox.storage.juicefs")}
    raw.update({"fc.sandbox.auth.role": "role", "abx:profile-default": "public", "abx:profile-physical": "customer"})
    ref = "${fc.sandbox.identity.oauth.userFederation:delegate}"
    rules = {"service.example:443": [{"transform": {"headers": {"Authorization": "Bearer " + ref}}}]}
    oauth = {"m2m": [{"provider": "agent", "scopes": ["read"], "custom_parameters": {"audience": "business"}}],
             "jwt": "test-assertion",
             "authorization_state": "opaque", "callback_url": "https://service.example/return"}
    sparse = {key: val for key, val in CONNECTED.items() if key != "envdAccessToken"}
    wire.add(201, {**sparse, "accountID": "account", "userID": "user"})
    handle = run(resource.create(team_id=TEAM, template_id="ordinary", secure=False, metadata=raw,
                                 iam={"managed_identity": {"name": "identity", "oauth": oauth}}, network={"rules": rules},
                                 layer_template_mounts=[{"mount_dir": "/opt/l", "layer_templates": [
                                     {"layer_template_id": "layer-a"}]}, {"mount_dir": "/opt/b", "layer_templates": [{"layer_template_id": "layer-b"}]}]))
    assert handle.result.sandbox.extra_fields["accountID"] == "account"
    assert handle.result.sandbox.extra_fields["userID"] == "user"
    request = json.loads(wire.sent[-1].content)
    assert request["secure"] is False
    meta = request["metadata"]
    assert {k: meta[k] for k in raw} == raw
    assert json.loads(meta["layerTemplateMounts"]) == [{"mountPath": "/opt/l", "layerTemplates": [
        {"layerTemplateId": "layer-a"}]}, {"mountPath": "/opt/b", "layerTemplates": [{"layerTemplateId": "layer-b"}]}]
    routed = request["network"]["rules"]
    assert routed["service.example:443"] == rules["service.example:443"]
    headers = routed["@fc.sandbox.identity"][0]["transform"]["headers"]
    assert json.loads(headers["fc.sandbox.identity.oauth.m2m.options"]) == {
        "agent": {"scopes": ["read"], "customParameters": {"audience": "business"}}}
    assert {suffix: headers["fc.sandbox.identity.oauth.userFederation." + suffix]
            for suffix in ("jwt", "state", "callbackUrl")} == dict(jwt="test-assertion", state="opaque",
                                                                    callbackUrl="https://service.example/return")
    assert handle.files is not None
    wire.add(200, sparse)
    run(handle.connect(memory=False))
    args_sent(wire.sent[-1], method="POST", path="/sandboxes/owned/connect", json_value={"memory": False})

    for secure in (False, True):
        wire.add(200, {**sparse, "secure": secure}, **{"x-request-id": "connect-id"})
        if secure:
            with pytest.raises(CloudResponseContractError) as exc:
                run(handle.connect())
            assert exc.value.request_id == "connect-id"
        else:
            assert run(handle.connect()).files is not None

    request_meta = {"a + &=/": "测试 X=Y&Z"}
    page_request = resource.list(team_id=TEAM, metadata=request_meta)
    row = {"sandboxID": "owned", "state": "running", "metadata": raw, "accountID": "acct", "userID": "uid",
           "sandboxIdleTimeoutInSeconds": 0}
    for first in (True, False):
        wire.add(200, [row], **({"x-next-token": "next+", "x-request-id": "one"} if first else {"x-request-id": "two"}))
        item, = run(page_request.next_items())
        query = wire.sent[-1].url.params
        assert parse_qs(query["metadata"]) == {k: [v] for k, v in request_meta.items()}
        assert "state" not in query and query.get("nextToken") == (None if first else "next+")
        assert item.metadata == raw and item.extra_fields["userID"] == "uid"
        assert item.extra_fields["sandboxIdleTimeoutInSeconds"] == 0
        assert page_request.last_metadata.request_id == ("one" if first else "two")
    wire.add(200, {**row, "network": {"rules": rules}, "envdAccessToken": "instance-only"})
    info = run(handle.get_info())
    assert info.extra_fields["envdAccessToken"] == "instance-only" and info.network.rules == rules
    assert info.metadata == raw
    wire.add(204)
    run(handle.update(network={"rules": None}))
    args_sent(wire.sent[-1], method="PUT", path="/sandboxes/owned/network", json_value={"rules": None})
    wire.add(403, {"code": "Denied", "details": {"authorizations": [
        {"providerName": "delegate", "authorizationUrl": "https://service.example/consent"}]}},
             **{"x-request-id": "pause-denied"})
    with pytest.raises(CloudApiError) as exc:
        run(handle.pause(memory=False))
    args_sent(wire.sent[-1], method="POST", path="/sandboxes/owned/pause", json_value={"memory": False})
    assert exc.value.code == "Denied" and exc.value.request_id == "pause-denied"
    assert exc.value.details["authorizations"][0]["providerName"] == "delegate"


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_gateway_evaluates_empty_mount_request(wire, use_async):
    resource = client().AsyncSandbox if use_async else client().Sandbox
    wire.add(400, {"code": "InvalidMounts"}, **{"x-request-id": "append-rejected"})
    with pytest.raises(CloudApiError) as exc:
        result = resource.append_mounts("owned", team_id=TEAM)
        if use_async:
            asyncio.run(result)
    args_sent(wire.sent[-1], method="POST", path="/sandboxes/owned/fc-volume-mounts", json_value={})
    assert (exc.value.status_code, exc.value.code, exc.value.request_id) == (400, "InvalidMounts", "append-rejected")


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_append_mounts_preserves_named_inline_and_own_response(wire, use_async):
    resource = client().AsyncSandbox if use_async else client().Sandbox
    wire.add(204, **{"x-request-id": "append-only"})
    result = resource.append_mounts("owned", team_id=TEAM, named_volume_mounts=[{"name": "existing", "path": "/one"}],
        inline_volume_mounts={
            "oss": {"mount_points": [{"bucket_name": "bucket", "bucket_path": "/dir", "mount_dir": "/oss",
                                      "endpoint": "oss-endpoint", "read_only": False}]},
            "agentic_fs": {"user_id": 0, "group_id": 7, "mount_points": [{"server_addr": "access", "mount_dir": "/fs"}]},
            "agentic_bucket": {"mount_points": [{"agentic_bucket": "space", "mount_dir": "/bucket"}]},
            "juice_fs": {"envs": {"BASE_URL": "origin"}, "mount_points": [{"volume_name": "juice", "mount_dir": "/juice",
                          "token": "test-token", "remote_dir": "/remote", "args": ["rw"]}]}})
    result = asyncio.run(result) if use_async else result
    args_sent(wire.sent[-1], method="POST", path="/sandboxes/owned/fc-volume-mounts", json_value={
        "namedVolumeMounts": [{"name": "existing", "path": "/one"}],
        "inlineVolumeMounts": {"oss": {"mountPoints": [{"bucketName": "bucket", "bucketPath": "/dir", "mountDir": "/oss",
                                                       "endpoint": "oss-endpoint", "readOnly": False}]},
            "agenticFS": {"userID": 0, "groupID": 7, "mountPoints": [{"serverAddr": "access", "mountDir": "/fs"}]},
            "agenticBucket": {"mountPoints": [{"agenticBucket": "space", "mountDir": "/bucket"}]},
            "juiceFS": {"envs": {"BASE_URL": "origin"}, "mountPoints": [{"volumeName": "juice", "mountDir": "/juice",
                                               "token": "test-token", "remoteDir": "/remote", "args": ["rw"]}]}}})
    assert dict(result) == {} and result.api_metadata.status_code == 204
    assert result.request_id == result.api_metadata.request_id == "append-only"


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_sandbox_details_preserve_received_network_and_domain(wire, asynchronous):
    sandbox = client()
    resource = sandbox.AsyncSandbox if asynchronous else sandbox.Sandbox

    async def exercise():
        for domain, network in [
            (UNSET, {}),
            (None, {"httpsPorts": None, "egressProxy": None}),
            ("", {"httpsPorts": [], "egressProxy": {}}),
            ("sandbox.example", {"httpsPorts": [443, 8443],
                                 "egressProxy": {"address": "proxy:1080", "username": None, "password": "discard"}}),
        ]:
            payload = {"state": "running", "sandboxID": "mine", "network": network}
            if domain is not UNSET:
                payload["domain"] = domain
            wire.add(200, payload, **{"x-request-id": "instance-details"})
            result = resource.get_info("mine", team_id=TEAM)
            info = await result if asynchronous else result
            assert info.sandbox_domain == domain and info.api_metadata.request_id == "instance-details"
            if not network:
                assert info.network is UNSET
                continue
            assert info.network.https_ports == network["httpsPorts"]
            proxy = info.network.egress_proxy
            if network["egressProxy"] is None:
                assert proxy is None
            else:
                assert proxy.address == network["egressProxy"].get("address", UNSET)
                assert proxy.username == network["egressProxy"].get("username", UNSET)
                assert "password" not in proxy.extra_fields and not hasattr(proxy, "password")

    asyncio.run(exercise())


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_gateway_forwards_mcp_tokens_ports_and_filesystem_pause(wire, asynchronous):
    import inspect

    cloud = client()
    resource = cloud.AsyncSandbox if asynchronous else cloud.Sandbox

    def run(result):
        return asyncio.run(result) if inspect.isawaitable(result) else result

    mcp = {"github/Owner/demo": {"installCmd": "", "Mixed_Case": [1, False, None, {"值": "雪"}]}}
    from agent_sandbox_sdk import Secret

    tokens = {"work.Name-1": Secret.iam_token(audience="signed.example", token_type="JWT-SVID")}
    wire.add(201, CONNECTED, **{"x-request-id": "create-gateway"})
    sb = run(resource.create("base", team_id=TEAM, mcp=mcp, network={"https_ports": [32131, 443]},
                             iam={"tokens": tokens, "managed_identity": {"name": "role"}},
                             on_timeout="pause_filesystem", auto_resume=False, timeout=300))
    req = json.loads(wire.sent[-1].content)
    assert req["templateID"] == "base" and req["mcp"] == mcp
    assert req["network"] == {"httpsPorts": [32131, 443]}
    assert req["iam"] == {"tokens": {"work.Name-1": {"audience": "signed.example", "tokenType": "JWT-SVID"}}}
    assert req["metadata"]["fc.sandbox.identity.name"] == "role"
    assert req["autoPause"] is True and req["autoPauseMemory"] is False and req["autoResume"] == {"enabled": False}
    assert sb.result.api_metadata.request_id == "create-gateway" and len(wire.sent) == 1
    wire.add(204)
    run(resource.update("owned", team_id=TEAM, network={"https_ports": [32131]}))
    args_sent(wire.sent[-1], method="PUT", path="/sandboxes/owned/network", json_value={"httpsPorts": [32131]})
    wire.add(204)
    run(sb.update(network={"https_ports": []}))
    args_sent(wire.sent[-1], method="PUT", path="/sandboxes/owned/network", json_value={"httpsPorts": []})
    wire.add(204, **{"x-request-id": "pause-gateway"})
    assert run(sb.pause(memory=False)).api_metadata.request_id == "pause-gateway"
    args_sent(wire.sent[-1], method="POST", path="/sandboxes/owned/pause", json_value={"memory": False})
    wire.add(201, CONNECTED)
    run(resource.create("base", team_id=TEAM, mcp={}, iam={"tokens": {}}, network={"https_ports": []}))
    args_sent(wire.sent[-1], method="POST", path="/sandboxes", json_value={
        "templateID": "base", "secure": True, "mcp": {}, "iam": {"tokens": {}}, "network": {"httpsPorts": []}})
    wire.add(201, CONNECTED)
    run(resource.create("base", team_id=TEAM, iam={}))
    args_sent(wire.sent[-1], method="POST", path="/sandboxes", json_value={"templateID": "base", "secure": True, "iam": {}})
    for invalid in (None, [], {"non_json": object()}, {"non_finite": float("nan")}, {"bad": UNSET}):
        with pytest.raises((TypeError, ValueError)):
            run(resource.create("base", team_id=TEAM, mcp=invalid))
    assert len(wire.sent) == 6


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_gateway_list_passes_order_and_start_time_through_each_page(wire, asynchronous):
    from datetime import datetime, timedelta, timezone

    cloud = client()
    service = cloud.AsyncSandbox if asynchronous else cloud.Sandbox
    when = datetime(2026, 12, 10, 11, 1, 2, 123456, tzinfo=timezone(timedelta(hours=8)))
    page = service.list(team_id=TEAM, order="asc", started_after=when, max_results=3)
    assert page.query["started_after"] == when and page.query["order"] == "asc"
    for headers in ({"x-next-token": "cursor"}, {}):
        wire.add(200, [], **headers)
        result = page.next_items()
        assert (asyncio.run(result) if asynchronous else result) == []
        params = dict(wire.sent[-1].url.params)
        assert (params["startedAfter"], params["order"]) == (when.isoformat(), "asc")
    assert params["nextToken"] == "cursor" and not page.has_next


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_gateway_preserves_explicit_pause_memory_and_rejects_conflicting_actions(wire, asynchronous):
    cloud = client()
    service = cloud.AsyncSandbox if asynchronous else cloud.Sandbox

    def create(**kwargs):
        result = service.create("base", team_id=TEAM, **kwargs)
        return asyncio.run(result) if asynchronous else result

    for options, expected in (
            ({"on_timeout": "pause"}, {"autoPause": True}),
            ({"on_timeout": "pause", "auto_pause_memory": True}, {"autoPause": True, "autoPauseMemory": True}),
            ({"on_timeout": "pause", "auto_pause_memory": False}, {"autoPause": True, "autoPauseMemory": False}),
            ({"on_timeout": "pause_filesystem", "auto_pause_memory": False},
             {"autoPause": True, "autoPauseMemory": False}),
            ({"auto_pause_memory": False}, {"autoPauseMemory": False})):
        wire.add(201, CONNECTED)
        create(**options)
        args_sent(wire.sent[-1], method="POST", path="/sandboxes",
                  json_value={"templateID": "base", "secure": True, **expected})
    with pytest.raises(ValueError, match="auto_pause_memory=True conflicts"):
        create(on_timeout="pause_filesystem", auto_pause_memory=True)
    assert len(wire.sent) == 5

@pytest.mark.parametrize("asynchronous", [False, True])
def test_explicit_envd_version_checked_before_create_and_against_receipt(wire, asynchronous):
    async def run():
        cloud = client()
        sandbox = cloud.AsyncSandbox if asynchronous else cloud.Sandbox
        async def take(value):
            return await value if asynchronous else value
        with pytest.raises(ValueError, match="envd_version"):
            await take(sandbox.create("base", team_id=TEAM, envd_version="bad input"))
        assert not wire.sent
        wire.add(201, {**CONNECTED, "templateID":"physical"})
        with pytest.raises(CloudResponseContractError) as failure:
            await take(sandbox.create("base", team_id=TEAM, envd_version="0.6.1"))
        assert failure.value.sandbox_id=="owned" and failure.value.template_id=="physical"
    asyncio.run(run())


@pytest.mark.parametrize("asynchronous", [False, True])
def test_network_field_presence_and_service_diagnostics(wire, asynchronous):
    from inspect import isawaitable
    from agent_sandbox_sdk import CloudApiError
    cloud = client()
    resource = cloud.AsyncSandbox if asynchronous else cloud.Sandbox
    def run(value):
        return asyncio.run(value) if isawaitable(value) else value

    for field in (UNSET, None, False, True):
        detail = {"sandboxID": "owned", "state": "running", "network": {"allowPublicTraffic": False}}
        if field is not UNSET:
            detail["allowInternetAccess"] = field
        wire.add(200, detail)
        assert run(resource.get_info("owned", team_id=TEAM)).network.allow_internet_access is field

    for opts, expected in (
        ({"rules": {"example.test": [{}, {"transform": {}}]}}, {"rules": {"example.test": [{}, {"transform": {}}]}}),
        ({"egress_proxy": {"address": "proxy.example:1080", "username": "", "password": ""}},
         {"egressProxy": {"address": "proxy.example:1080", "username": "", "password": ""}}),
        ({"egress_proxy": None}, {"egressProxy": None}),
        ({"egress_proxy": {}}, {"egressProxy": {}}),
    ):
        for updating in (False, True):
            wire.add(400, {"code": "InvalidParameter", "message": "rejected by service"}, **{"X-Request-Id": "gateway-id"})
            with pytest.raises(CloudApiError) as error:
                if updating:
                    run(resource.update("owned", team_id=TEAM, network=opts))
                else:
                    run(resource.create("base", team_id=TEAM, network=opts))
            body = json.loads(wire.sent[-1].content)
            assert (body if updating else body["network"]) == expected
            assert (error.value.status_code, error.value.request_id) == (400, "gateway-id")


@pytest.mark.parametrize("asynchronous", [False, True])
def test_opaque_control_id_is_not_used_to_synthesize_dns(wire, asynchronous):
    api = client()
    sandbox = api.AsyncSandbox if asynchronous else api.Sandbox
    def take(value):
        return asyncio.run(value) if asynchronous else value
    oid = "instance.with/slash"
    raw = {**CONNECTED, "sandboxID":oid}
    wire.add(200, {**raw, "state":"running"})
    assert take(sandbox.get_info(oid,team_id=TEAM)).sandbox_id == oid
    assert wire.sent[-1].url.raw_path == b"/sandboxes/instance.with%2Fslash"
    wire.add(200, raw)
    linked = take(sandbox.connect(oid,team_id=TEAM))
    assert linked.sandbox_id == oid
    from agent_sandbox_sdk import DataConnectionUnavailable
    with pytest.raises(DataConnectionUnavailable):
        _ = linked.envd_api_url
    with pytest.raises(DataConnectionUnavailable):
        linked.get_host(8080)
    with pytest.raises(ValueError, match="sandbox_id"):
        sandbox(connection=linked.result, envd_url="https://trusted.example.test", envd_version="0.5.2")

    wire.add(201, {"sandboxID": oid, "teamID": TEAM}, **{"x-request-id": "created"})
    with pytest.raises(CloudResponseContractError) as caught:
        take(sandbox.create("base", team_id=TEAM))
    error = caught.value
    assert (error.sandbox_id, error.request_id, error.status_code) == (oid, "created", 201)
    wire.add(204)
    take(sandbox.kill(error.sandbox_id, team_id=TEAM))
    assert wire.sent[-1].url.raw_path == b"/sandboxes/instance.with%2Fslash"


@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize("updating", [False, True])
def test_service_decides_network_header_count(wire, asynchronous, updating):
    resource = client().AsyncSandbox if asynchronous else client().Sandbox
    headers = {f"X-Test-{i}": str(i) for i in range(21)}
    network = {"rules": {"example.test": [{"transform": {"headers": headers}}]}}
    wire.add(400, {"code": "InvalidInput"}, **{"X-Request-Id": "header-count"})
    with pytest.raises(CloudApiError) as rejected:
        if updating:
            result = resource.update("owned", team_id=TEAM, network=network)
        else:
            result = resource.create("base", team_id=TEAM, network=network)
        if asynchronous:
            asyncio.run(result)
    request, = wire.sent
    body = json.loads(request.content)
    assert (body if updating else body["network"]) == network
    error = rejected.value
    assert (error.status_code, error.code, error.request_id) == (400, "InvalidInput", "header-count")


@pytest.mark.parametrize("asynchronous", [False, True])
def test_gateway_preserves_instance_values(wire, asynchronous):
    resource = client().AsyncSandbox if asynchronous else client().Sandbox

    def take(value):
        return asyncio.run(value) if asynchronous else value

    wire.add(201, {**CONNECTED, "cpuCount": 1.5})
    handle = take(resource.create("base", team_id=TEAM))
    assert handle.result.sandbox.cpu == 1.5
    wire.add(200, {**CONNECTED, "cpuCount": 1.0})
    assert take(resource.connect("owned", team_id=TEAM)).result.sandbox.cpu == 1
    detail = {"sandboxID": "owned", "state": "", "snapshotID": ""}
    wire.add(200, {**detail, "cpuCount": 0.5, "memoryMB": 2**31, "diskSizeMB": -(2**31)-1})
    info = take(handle.get_info())
    assert (info.state, info.snapshot_id) == ("", "")
    assert info.cpu == 0.5 and info.memory_size is info.disk_size is UNSET
    assert (info.extra_fields["memoryMB"], info.extra_fields["diskSizeMB"]) == (2**31, -(2**31)-1)
    wire.add(200, [{**detail, "cpuCount": 2.75, "memoryMB": -1, "diskSizeMB": -(2**31)}])
    item, = take(resource.list(team_id=TEAM).next_items())
    assert (item.state, item.snapshot_id) == ("", "")
    assert (item.cpu, item.memory_size, item.disk_size) == (2.75, -1, -(2**31))
    for invalid in (True, "1.5"):
        wire.add(200, {**detail, "cpuCount": invalid}, **{"X-Request-Id": "bad-cpu"})
        with pytest.raises(CloudResponseContractError) as rejected:
            take(handle.get_info())
        assert rejected.value.request_id == "bad-cpu"


@pytest.mark.parametrize("asynchronous", [False, True])
def test_delegated_provider_in_replacements_and_metadata_priority(wire, asynchronous):
    resource = client().AsyncSandbox if asynchronous else client().Sandbox
    raw = {"fc.sandbox.id": "raw-id", "fc.sandbox.identity.name": "raw-name", "fc.sandbox.custom": "keep"}
    rows = [{"placeholder": "REF", "value": "${fc.sandbox.identity.oauth.userFederation:委托&external}"}]
    rules = {"service.example": [{"transform": {"header_value_replacements": rows}}]}

    def create(**oauth):
        call = resource.create("base", team_id=TEAM, sandbox_id="owned", metadata=raw, network={"rules": rules},
                               iam={"managed_identity": {"name": "configured", "oauth": oauth}})
        return asyncio.run(call) if asynchronous else call

    with pytest.raises(ValueError, match="duplicate OAuth"):
        create(m2m=[{"provider": "same"}, {"provider": "same"}])
    assert not wire.sent
    wire.add(201, CONNECTED)
    create(jwt="fixture")
    body = json.loads(wire.sent[0].content)
    assert body["metadata"] == {"fc.sandbox.id": "owned", "fc.sandbox.identity.name": "configured",
                                "fc.sandbox.custom": "keep"}
    routed = body["network"]["rules"]
    headers = routed["service.example"][0]["transform"]["headers"]
    assert json.loads(headers["fc.sandbox.network.header-value-replacements"]) == rows
    assert routed["@fc.sandbox.identity"][0]["transform"]["headers"]["fc.sandbox.identity.oauth.userFederation.jwt"] == "fixture"


@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize("operation", ["create", "connect", "get_info", "list"])
def test_gateway_keeps_returned_template_fields(wire, asynchronous, operation):
    cloud = client()
    resource = cloud.AsyncSandbox if asynchronous else cloud.Sandbox
    row = {**CONNECTED, "templateID": "actual-id", "templateName": "actual-name", "state": "running",
           "resourceTags": [{"tagKey": "stage", "tagValue": "test", "tagType": "custom"}],
           "xExtra": {"revision": 4}, "timeout": "future", "cpuCount": 0.5,
           "iam": {"token": "secret"}, "oauth": {"jwt": "secret"}, "apiKey": "secret",
           "network": {"egressProxy": {"address": "proxy", "password": "secret"}}}
    wire.add(201 if operation == "create" else 200, [row] if operation == "list" else row,
             **{"x-request-id": "gateway-fields"})
    if operation == "list":
        value = resource.list(team_id=TEAM).next_items()
    elif operation == "create":
        value = resource.create("base", team_id=TEAM)
    else:
        value = getattr(resource, operation)("owned", team_id=TEAM)
    result = asyncio.run(value) if asynchronous else value
    info = result[0] if operation == "list" else result.result.sandbox if operation in ("create", "connect") else result
    assert (info.template_id, info.template_name) == ("actual-id", "actual-name")
    assert (info.resource_tags[0].tag_key, info.resource_tags[0].tag_value) == ("stage", "test")
    assert info.resource_tags[0].extra_fields["tagType"] == "custom"
    assert info.extra_fields["xExtra"] == {"revision": 4}
    assert info.extra_fields["timeout"] == "future" and info.timeout is UNSET
    assert info.cpu == info.extra_fields["cpuCount"] == 0.5
    assert not {"trafficAccessToken", "network", "iam", "oauth", "apiKey"} & info.extra_fields.keys()
    if operation != "get_info":
        assert "envdAccessToken" not in info.extra_fields
    assert info.api_metadata.request_id == "gateway-fields"


@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize("network,expected", [
    ({"allow_internet_access": False}, {"allow_internet_access": False}),
    ({"allow_internet_access": True}, {"allow_internet_access": True}),
    ({}, {"network": {}}),
    ({"allow_internet_access": False, "https_ports": []}, {"allow_internet_access": False, "network": {"httpsPorts": []}}),
])
def test_create_only_keeps_network_object_when_supplied_or_populated(wire, asynchronous, network, expected):
    resource = client().AsyncSandbox if asynchronous else client().Sandbox
    wire.add(400, {"code": "NetworkRejected", "message": "service checked network"}, **{"x-request-id": "network-check"})
    with pytest.raises(CloudApiError) as caught:
        result = resource.create("base", team_id=TEAM, network=network)
        if asynchronous:
            asyncio.run(result)
    assert json.loads(wire.sent[-1].content) == {"templateID": "base", "secure": True, **expected}
    assert (caught.value.code, caught.value.request_id) == ("NetworkRejected", "network-check")


def _business_plugin(bind, *, uses_envd=False):
    from agent_sandbox_sdk import AsyncSandboxHandle, DataPlanePlugin, SandboxHandle

    class Quotes(SandboxHandle):
        @property
        def quotes(self):
            return self.data

    class AsyncQuotes(AsyncSandboxHandle):
        @property
        def quotes(self):
            return self.data

    return DataPlanePlugin(sync=Quotes, asynchronous=AsyncQuotes, bind=bind,
                           bind_async=bind, uses_envd=uses_envd)


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_plugin_selection_and_independent_sessions(wire, asynchronous):
    opened, closed = [], []

    class Prices:
        def __init__(self, connection):
            self.connection = connection
            opened.append(self)

        def price(self, symbol):
            return (self.connection.sandbox_id, symbol)

        def close(self):
            closed.append((self, "sync"))

        async def aclose(self):
            closed.append((self, "async"))

    async def workflow():
        async def result(call):
            return await call if asynchronous else call

        plugin = _business_plugin(Prices)
        mode = "async" if asynchronous else "sync"
        cloud = client(data_plane=plugin).with_options(request_timeout=12)
        resource = cloud.AsyncSandbox if asynchronous else cloud.Sandbox
        wire.add(201, {"sandboxID": "owned", "domain": DOMAIN, "trafficAccessToken": "private-traffic"})
        sb = await result(resource.create("base", team_id=TEAM))
        args_sent(wire.sent[-1], method="POST", path="/sandboxes", json_value={"templateID": "base", "secure": True})
        assert not opened and not any(hasattr(sb, k) for k in ("files", "commands", "pty", "git"))
        assert sb.quotes.price("egg") == ("owned", "egg") and sb.quotes is sb.data
        first = sb.quotes
        context = first.connection
        assert context.get_host(8000) == sb.get_host(8000) == "8000-owned." + DOMAIN
        assert context.traffic_access_token == "private-traffic" and context.request_timeout == 12
        assert not hasattr(context, "api_key") and not hasattr(context, "api_headers")
        assert "private-traffic" not in repr(context) and context.envd_access_token is None
        view = sb.with_options(request_timeout=3)
        assert view.quotes is not first and view.quotes.connection.request_timeout == 3
        assert len(wire.sent) == 1 and len(opened) == 2
        # A control failure preserves the old data client.
        wire.add(503, {"message": "busy"})
        with pytest.raises(CloudApiError):
            await result(sb.connect())
        assert sb.quotes is first and not closed
        wire.add(200, CONNECTED)
        assert await result(sb.connect()) is sb
        assert closed == [(first, mode)]
        assert sb.quotes.connection.traffic_access_token == "traffic-token"
        assert sb.quotes.connection.envd_access_token is None
        active = sb.quotes
        if asynchronous:
            async with sb:
                assert sb.quotes is active
            await sb.aclose()
        else:
            with sb:
                assert sb.quotes is active
            sb.close()
        assert closed == [(first, mode), (active, mode)]
        with pytest.raises(DataConnectionUnavailable, match="closed"):
            _ = sb.quotes
        assert view.quotes is opened[1]
        assert len(wire.sent) == 3
        wire.add(200, {"sandboxID": "owned"})
        control = await result(resource.connect("owned", team_id=TEAM, data_plane=None))
        assert not any(hasattr(control, k) for k in ("data", "files", "commands", "quotes"))
        wire.add(200, CONNECTED)
        other = await result(resource.connect("owned", team_id=TEAM,
                                              data_plane=_business_plugin(Prices, uses_envd=True)))
        assert other.quotes.connection.envd_access_token == "instance-token"
        assert other.quotes.connection.traffic_access_token is None
        assert "instance-token" not in repr(other.quotes.connection)
        assert control.sandbox_id == sb.sandbox_id == other.sandbox_id
        wire.add(204, **{"X-Request-Id": "delete-once"})
        assert (await result(sb.kill())).request_id == "delete-once"
        assert len(wire.sent) == 6 and len(closed) == 2

    asyncio.run(workflow())


def test_one_plugin_per_handle_without_global_installation(wire):
    from agent_sandbox_sdk import DataPlanePlugin, SandboxHandle

    class Documents(SandboxHandle):
        @property
        def files(self):
            return self.data

    plugin = _business_plugin(lambda ctx: ctx)
    docs = DataPlanePlugin(sync=Documents, asynchronous=plugin.asynchronous,
                           bind=lambda ctx: SimpleNamespace(store=lambda: ctx.sandbox_id), bind_async=plugin.bind_async)
    resource = client().Sandbox
    for invalid in ([plugin, docs], "envd", object()):
        with pytest.raises(TypeError, match="one DataPlanePlugin"):
            resource.create("base", team_id=TEAM, data_plane=invalid)

    class OverridesKill(SandboxHandle):
        def kill(self):
            raise AssertionError

    with pytest.raises(TypeError, match="kill"):
        DataPlanePlugin(sync=OverridesKill, asynchronous=plugin.asynchronous, bind=plugin.bind, bind_async=plugin.bind_async)
    from agent_sandbox_sdk.client import ControlSandbox

    class AlternateControl(ControlSandbox):
        def kill(self):
            raise AssertionError

    class IndirectOverride(SandboxHandle[str], AlternateControl):
        pass

    with pytest.raises(TypeError, match="kill"):
        DataPlanePlugin(sync=IndirectOverride, asynchronous=plugin.asynchronous,
                        bind=plugin.bind, bind_async=plugin.bind_async)
    assert not wire.sent
    wire.add(201, {"sandboxID": "owned"})
    a = resource.create("base", team_id=TEAM, data_plane=docs)
    wire.add(200, {**CONNECTED, "domain": "unconfirmed.example"})
    b = resource.connect("owned", team_id=TEAM, data_plane=plugin)
    wire.add(200, CONNECTED)
    c = resource.connect("owned", team_id=TEAM)
    assert a.files.store() == "owned" and not hasattr(a, "quotes")
    assert not hasattr(b, "files") and b.quotes.traffic_access_token is None
    with pytest.raises(DataConnectionUnavailable):
        b.quotes.get_host(8080)
    assert callable(c.files.write) and not hasattr(c.files, "store")
    assert len(wire.sent) == 3


def test_plugin_errors_never_replay_control_or_hide_success(wire, caplog):
    attempts = []

    def fail():
        raise RuntimeError("private detail")

    def bind(ctx):
        attempts.append(ctx)
        if len(attempts) == 1:
            fail()
        return SimpleNamespace(close=fail)

    wire.add(201, {"sandboxID": "owned"})
    sb = client(data_plane=_business_plugin(bind)).Sandbox.create("base", team_id=TEAM)
    with pytest.raises(RuntimeError, match="private detail"):
        _ = sb.quotes
    assert sb.sandbox_id == "owned" and sb.quotes is sb.data
    wire.add(503, {"message": "busy"})
    with pytest.raises(CloudApiError):
        sb.kill()
    assert sb.quotes is sb.data and len(attempts) == 2
    wire.add(204, **{"X-Request-Id": "done"})
    assert sb.kill().request_id == "done"
    assert "cleanup failed" in caplog.text and "private detail" not in caplog.text
    assert [r.method for r in wire.sent] == ["POST", "DELETE", "DELETE"]


def test_late_plugin_reconnect_cannot_reopen_a_closed_handle(wire, monkeypatch):
    async def workflow():
        wire.add(200, CONNECTED)
        sb = await client(data_plane=_business_plugin(lambda c: c)).AsyncSandbox.connect("owned", team_id=TEAM)
        original = _preview_control.httpx.AsyncClient

        def delayed(**kw):
            session = original(**kw)
            send = session.send

            async def after_close(*args, **kwargs):
                await sb.aclose()
                return await send(*args, **kwargs)

            session.send = after_close
            return session

        monkeypatch.setattr(_preview_control.httpx, "AsyncClient", delayed)
        wire.add(200, CONNECTED)
        with pytest.raises(RuntimeError, match="changed"):
            await sb.connect()
        with pytest.raises(DataConnectionUnavailable, match="closed"):
            _ = sb.data

    asyncio.run(workflow())
