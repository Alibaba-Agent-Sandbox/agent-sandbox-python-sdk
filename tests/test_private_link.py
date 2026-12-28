"""Exercise private Team control and instance routing through the public SDK."""

import asyncio
import inspect
from unittest.mock import AsyncMock, Mock

import httpx
import pytest

from agent_sandbox_sdk import AgentSandbox, ApiClient, CloudResponseContractError, ConnectionConfig, DataConnectionUnavailable


PRIVATE_DOMAIN = "cn-hangzhou-vpc.sandbox.aliyuncs.com"
GATEWAY = "https://api." + PRIVATE_DOMAIN
PUBLIC_DOMAIN = "cn-hangzhou.sandbox.aliyuncs.com"
PUBLIC_GATEWAY = "https://api.cn-hangzhou.e2b.fc.aliyuncs.com"
ENVD = "https://49983-owned." + PRIVATE_DOMAIN
PUBLIC_ENVD = "https://49983-owned." + PUBLIC_DOMAIN


async def call(method, *args, **kwargs):
    result = method(*args, **kwargs)
    return await result if inspect.isawaitable(result) else result


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("operation", ["create", "connect"])
def test_private_gateway_binds_saved_public_domain_to_private_ports(asynchronous, operation, monkeypatch):
    status, path = (201, "/sandboxes") if operation == "create" else (200, "/sandboxes/owned/connect")
    receipt = {"sandboxID": "owned", "domain": PUBLIC_DOMAIN, "envdVersion": "0.6.1",
               "envdAccessToken": "fixture-instance-token", "trafficAccessToken": "fixture-traffic-token"}
    requests = []

    def team_gateway(request):
        requests.append(request)
        return httpx.Response(status, json=receipt, headers={"x-request-id": "fixture-gateway"})

    async def run():
        api = ApiClient(ConnectionConfig(api_url=GATEWAY, api_key="fixture"), httpx.MockTransport(team_gateway))
        try:
            sdk = AgentSandbox(endpoint="sandbox-vpc.cn-hangzhou.aliyuncs.com", sandbox_endpoint=GATEWAY,
                               api_key="fixture", api_key_team_id="example", api_client=api)
            sandbox = sdk.AsyncSandbox if asynchronous else sdk.Sandbox
            source = "base" if operation == "create" else "owned"
            direct_override = "https://transfer.internal.example"
            sb = await call(getattr(sandbox, operation), source, team_id="example", envd_direct_url=direct_override)
            assert sb.result.sandbox.domain == sb.sandbox_domain == PUBLIC_DOMAIN
            assert sb.result.api_metadata.request_id == "fixture-gateway"
            assert sb.envd_api_url == ENVD
            assert sb.envd_direct_url == direct_override
            assert sb.download_url("/notes").startswith(direct_override + "/files?")
            assert sb.get_host(8080) == "8080-owned." + PRIVATE_DOMAIN
            assert sb.get_mcp_url() == "https://50005-owned." + PRIVATE_DOMAIN + "/mcp"
            assert sb.traffic_access_token == "fixture-traffic-token"
            restored = sb.with_options(sandbox_url="")
            assert restored.envd_api_url == restored.envd_direct_url == ENVD
            assert restored.download_url("/notes").startswith(ENVD + "/files?")
            assert restored.sandbox_domain == PUBLIC_DOMAIN
        finally:
            await api.aclose()

        health_statuses = iter((204, 502))

        def health(request, **kwargs):
            assert str(request.url) == ENVD + "/health"
            assert request.headers["x-access-token"] == "fixture-instance-token"
            assert "x-api-key" not in request.headers and "e2b-traffic-access-token" not in request.headers
            return httpx.Response(next(health_statuses), request=request)

        send = (AsyncMock if asynchronous else Mock)(side_effect=health)
        with monkeypatch.context() as patch:
            patch.setattr(httpx.AsyncClient if asynchronous else httpx.Client, "send", send)
            assert await call(sb.is_running)
            assert not await call(sb.is_running)
            assert send.call_count == 2

    asyncio.run(run())
    assert len(requests) == 1
    assert str(requests[0].url) == GATEWAY + path
    assert requests[0].headers["x-api-key"] == "fixture"
    assert "x-access-token" not in requests[0].headers


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_private_gateway_does_not_use_unrelated_receipt_domain(asynchronous):
    receipt = {"sandboxID": "owned", "domain": "cn-shanghai.sandbox.aliyuncs.com", "envdVersion": "0.6.1",
               "envdAccessToken": "fixture-instance-token"}

    async def run():
        transport = httpx.MockTransport(lambda request: httpx.Response(200, json=receipt))
        api = ApiClient(ConnectionConfig(api_url=GATEWAY, api_key="fixture"), transport)
        try:
            sdk = AgentSandbox(endpoint="sandbox-vpc.cn-hangzhou.aliyuncs.com", sandbox_endpoint=GATEWAY,
                               api_key="fixture", api_key_team_id="example", api_client=api)
            sandbox = sdk.AsyncSandbox if asynchronous else sdk.Sandbox
            sb = await call(sandbox.connect, "owned", team_id="example")
            assert sb.sandbox_domain == receipt["domain"]
            with pytest.raises(DataConnectionUnavailable, match="envd_url"):
                _ = sb.envd_api_url
            with pytest.raises(DataConnectionUnavailable, match="envd_direct_url"):
                sb.download_url("/notes")
            with pytest.raises(DataConnectionUnavailable, match="business ports"):
                sb.get_host(8080)
        finally:
            await api.aclose()

    asyncio.run(run())


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("operation", ["create", "connect"])
def test_public_gateway_uses_explicit_private_envd_for_implicit_file_links(asynchronous, operation):
    requests = []
    receipt = {"sandboxID": "owned", "domain": PUBLIC_DOMAIN, "envdVersion": "0.6.1",
               "envdAccessToken": "fixture-instance-token"}

    def team_gateway(request):
        requests.append(request)
        return httpx.Response(201 if operation == "create" else 200, json=receipt)

    async def run():
        api = ApiClient(ConnectionConfig(api_url=PUBLIC_GATEWAY), httpx.MockTransport(team_gateway))
        try:
            sdk = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com", api_key="fixture", api_key_team_id="example",
                               api_client=api)
            service = sdk.AsyncSandbox if asynchronous else sdk.Sandbox
            method = getattr(service, operation)
            source = "base" if operation == "create" else "owned"
            sb = await call(method, source, team_id="example", envd_url=ENVD)
            assert sb.sandbox_domain == PUBLIC_DOMAIN and sb.get_host(8080) == "8080-owned." + PUBLIC_DOMAIN
            assert sb.envd_api_url == sb.envd_direct_url == ENVD
            assert sb.download_url("/test").startswith(ENVD + "/files?")
            assert sb.upload_url("/test").startswith(ENVD + "/files?")

            files = "https://files.internal.example"
            sb = await call(method, source, team_id="example", envd_url=ENVD, envd_direct_url=files)
            assert sb.envd_api_url == ENVD and sb.envd_direct_url == files
            assert sb.download_url("/test").startswith(files + "/files?")

            shared = "https://shared.internal.example"
            sb = await call(method, source, team_id="example", envd_url=shared)
            assert sb.envd_api_url == shared and sb.envd_direct_url == PUBLIC_ENVD

            with pytest.raises(CloudResponseContractError, match="different region"):
                await call(method, source, team_id="example",
                           envd_url="https://49983-owned.cn-beijing-vpc.sandbox.aliyuncs.com")

            receipt["domain"] = PRIVATE_DOMAIN
            sb = await call(method, source, team_id="example")
            assert sb.sandbox_domain == PRIVATE_DOMAIN
            assert sb.envd_api_url == sb.envd_direct_url == ENVD
            assert sb.get_host(8080) == "8080-owned." + PRIVATE_DOMAIN
        finally:
            await api.aclose()

    asyncio.run(run())
    path = "/sandboxes" if operation == "create" else "/sandboxes/owned/connect"
    assert [str(request.url) for request in requests] == [PUBLIC_GATEWAY + path] * 5
