"""Regression tests for API-fidelity behavior across multi-size templates, gateway routing, and POP responses."""
from __future__ import annotations

import asyncio
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from threading import Thread
from urllib.parse import parse_qs, urlsplit

from alibabacloud_credentials.client import Client as CredentialClient
from alibabacloud_credentials.models import Config as CredentialConfig
import httpx
import pytest

from agent_sandbox_sdk import AgentSandbox, ApiClient, CloudApiError, CloudResponseContractError, ConnectionConfig, UNSET
from agent_sandbox_sdk._data import _parse_envd_version


def _ram():
    return CredentialClient(CredentialConfig(
        type="access_key", access_key_id="fixture-ak", access_key_secret="fixture-sk",
    ))


class _UnavailableCredential:
    def get_credential(self):
        raise RuntimeError("ambient credentials unavailable")


@contextmanager
def _local_server(handler):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _dispatch(self):
            length = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(length) if length else b""
            status, headers, body = handler(self.command, self.path, self.headers, raw)
            payload = body if isinstance(body, (bytes, bytearray)) else json.dumps(body).encode()
            self.send_response(status)
            if payload:
                self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            for k, v in (headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            if payload:
                self.wfile.write(payload)

        do_GET = do_POST = do_PUT = do_DELETE = _dispatch

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as srv:
        thread = Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        try:
            yield f"http://127.0.0.1:{srv.server_port}"
        finally:
            srv.shutdown()
            thread.join()


def _run(use_async, value):
    return asyncio.run(value) if use_async else value


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_template_exists_managed_fallback_and_connect_identity_preservation(monkeypatch, use_async):
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    marker = "a" * 32
    state = {"alias_status": 404, "pop_status": 200, "key_status": 200, "managed": True, "calls": []}

    def handle(method, path, headers, raw):
        parsed = urlsplit(path)
        action = headers.get("x-acs-action")
        state["calls"].append((method, parsed.path, action))
        if action == "ListApiKeys":
            if state["key_status"] != 200:
                return state["key_status"], {"X-Acs-Request-Id": "pop-key-404"}, {"code": "TeamNotFound"}
            return 200, {}, {
                "pageNumber": 1, "pageSize": 100, "total": 3,
                "apiKeys": [
                    {"apiKeyID": "k-revoked", "teamID": "team", "status": "revoked_v2"},
                    {"apiKeyID": "k-masked", "teamID": "team", "status": "active"},
                    {"apiKeyID": "k-usable", "teamID": "team", "status": "active"},
                ],
            }
        if action == "DescribeApiKey":
            if parsed.path.endswith("/k-masked"):
                return 200, {}, {"apiKey": {"apiKeyID": "k-masked", "teamID": "team", "status": "active",
                                            "apiKeyValue": "e2b_mask****1234", "apiKeyMask": "e2b_mask****1234"}}
            return 200, {}, {"apiKey": {"apiKeyID": "k-usable", "teamID": "team", "status": "active",
                                        "apiKeyValue": "usable-second-key", "apiKeyMask": "usab****"}}
        if action == "ListTemplates":
            if state["pop_status"] != 200:
                return state["pop_status"], {}, {"code": "Denied"}
            rows = []
            if state["managed"] and parse_qs(parsed.query).get("prefix") == ["abx_my-tpl_"]:
                # Sparse ListTemplates entry (omits runtimeConfig) hydrated via GetTemplate.
                rows.append({
                    "templateID": "tpl-def", "teamID": "team", "templateType": "default",
                    "name": "abx_my-tpl_2_2048_d",
                    "resourceTags": [
                        {"tagKey": "abx-profile-set", "tagValue": marker},
                        {"tagKey": "abx-profile-sizes", "tagValue": "2x2048.4x8192"},
                    ],
                })
            return 200, {}, {"templates": rows}
        if action == "GetTemplate":
            return 200, {}, {
                "templateID": "tpl-def", "teamID": "team", "templateType": "default",
                "name": "abx_my-tpl_2_2048_d",
                "runtimeConfig": {"cpu": 2, "memorySize": 2048},
                "resourceTags": [
                    {"tagKey": "abx-profile-set", "tagValue": marker},
                    {"tagKey": "abx-profile-sizes", "tagValue": "2x2048.4x8192"},
                ],
            }
        assert headers.get("X-API-Key") in ("usable-second-key", "direct-key")
        if parsed.path.startswith("/templates/aliases/"):
            if state["alias_status"] == 200:
                return 200, {}, {"templateID": "tpl-alias", "buildID": "b-1"}
            return state["alias_status"], {"X-Request-Id": "gw-alias"}, {"code": "NotFound"}
        if parsed.path == "/sandboxes" and method == "POST":
            body = json.loads(raw)
            if "templateName" in body:
                return 404, {"X-Request-Id": "gw-create-404"}, {"message": "template not found"}
            return 201, {}, {
                "sandboxID": "sb_long_id_" + "x" * 60, "teamID": "team",
                "templateID": "abx_my-tpl_2_2048_d", "state": "running",
                "envdVersion": "v0.2.1-aliyun.1+build.7", "envdAccessToken": "tok",
                "domain": "cn-hangzhou.future-svc.aliyuncs.com",
            }
        if parsed.path.endswith("/connect") and method == "POST":
            return 200, {}, {
                "sandboxID": "sb_long_id_" + "x" * 60, "teamID": "team",
                "templateID": "abx_my-tpl_2_2048_d", "state": "running",
                "envdVersion": "0.2", "envdAccessToken": "tok-2",
                "domain": "cn-hangzhou.future-svc.aliyuncs.com",
            }
        if parsed.path.endswith("/timeout") and method == "POST":
            return 200, {"X-Request-Id": "upd-200"}, {
                "sandboxID": "sb_long_id_" + "x" * 60, "teamID": "team", "state": "running",
            }
        raise AssertionError(f"unexpected route: {method} {path} {action}")

    with _local_server(handle) as origin:
        client = AgentSandbox(endpoint=origin, sandbox_endpoint=origin, credential=_ram(), proxy="")
        templates = client.AsyncTemplate if use_async else client.Template
        sandboxes = client.AsyncSandbox if use_async else client.Sandbox

        # 1. Multi-active-key fallback + unknown status skip + Exists/AliasExists fallback to managed abx_ template.
        assert _run(use_async, templates.exists("my-tpl", team_id="team")) is True
        assert _run(use_async, templates.alias_exists("my-tpl", team_id="team")) is True

        # 2. Team-key-only view, empty name, missing managed match, or POP 403 on fallback return False cleanly.
        team_only = client.with_options(api_key="direct-key", api_key_team_id="team")
        t_only = team_only.AsyncTemplate if use_async else team_only.Template
        assert _run(use_async, t_only.exists("my-tpl", team_id="team")) is False
        with pytest.raises(ValueError, match="nonempty"):
            _run(use_async, templates.exists("", team_id="team"))
        with pytest.raises((TypeError, ValueError)):
            _run(use_async, templates.exists("my-tpl", team_id="team", request_timeout="bad"))
        state["managed"] = False
        assert _run(use_async, templates.exists("my-tpl", team_id="team")) is False
        state["managed"] = True
        state["pop_status"] = 403
        assert _run(use_async, templates.exists("my-tpl", team_id="team")) is False
        state["pop_status"] = 200

        # 3. POP teamKey 404 must surface CloudApiError(404), NOT return False.
        state["key_status"] = 404
        with pytest.raises(CloudApiError) as key_err:
            _run(use_async, templates.exists("my-tpl", team_id="team"))
        assert key_err.value.status_code == 404 and key_err.value.request_id == "pop-key-404"
        state["key_status"] = 200

        # 4. Create sandbox -> bound sb.connect() preserves normalized (template_id, template_name) with 0 extra POP queries.
        sb = _run(use_async, sandboxes.create(team_id="team", template_name="my-tpl"))
        assert (sb.result.sandbox.template_id, sb.result.sandbox.template_name) == ("tpl-def", "my-tpl")
        state["calls"].clear()
        refreshed = _run(use_async, sb.connect(timeout=180))
        assert refreshed is sb
        assert (sb.result.sandbox.template_id, sb.result.sandbox.template_name) == ("tpl-def", "my-tpl")
        assert [a for _, _, a in state["calls"] if a in ("ListTemplates", "GetTemplate")] == []

        # 5. UpdateSandbox accepts HTTP 200 + JSON object receipt.
        updated = _run(use_async, sandboxes.update("sb_long_id_" + "x" * 60, team_id="team", timeout=240))
        assert updated.sandbox_id == "sb_long_id_" + "x" * 60 and updated.api_metadata.request_id == "upd-200"


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_sparse_multi_size_list_crud_collision_and_sandbox_list(monkeypatch, use_async):
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    monkeypatch.setenv("AGENT_SANDBOX_TEMPLATE_PROFILES", '[{"cpu":2,"memory_size":2048},{"cpu":4,"memory_size":8192}]')
    marker = "b" * 32
    tags = [
        {"tagKey": "abx-profile-set", "tagValue": marker},
        {"tagKey": "abx-profile-sizes", "tagValue": "2x2048.4x8192"},
    ]
    members = {
        "tpl-2": {"templateID": "tpl-2", "teamID": "team", "templateType": "default",
                  "name": "abx_sparse_2_2048_d", "status": {"phase": "READY"},
                  "runtimeConfig": {"cpu": 2, "memorySize": 2048}, "resourceTags": tags},
        "tpl-4": {"templateID": "tpl-4", "teamID": "team", "templateType": "default",
                  "name": "abx_sparse_4_8192", "status": {"phase": "READY"},
                  "runtimeConfig": {"cpu": 4, "memorySize": 8192}, "resourceTags": tags},
    }
    deleted = []
    updated = []

    def handle(method, path, headers, raw):
        parsed = urlsplit(path)
        action = headers.get("x-acs-action")
        if action == "ListTemplates":
            # Omit runtimeConfig on every list entry!
            sparse_rows = [{k: v for k, v in row.items() if k != "runtimeConfig"} for row in members.values()]
            return 200, {}, {"templates": sparse_rows}
        if action == "GetTemplate":
            tpl_id = parsed.path.rsplit("/", 1)[-1]
            if tpl_id in members:
                return 200, {}, members[tpl_id]
            return 404, {}, {"code": "NotFound"}
        if action == "UpdateTemplate":
            tpl_id = parsed.path.rsplit("/", 1)[-1]
            updated.append((tpl_id, json.loads(raw)))
            return 200, {}, {"templateID": tpl_id}
        if action == "DeleteTemplate":
            tpl_id = parsed.path.rsplit("/", 1)[-1]
            deleted.append(tpl_id)
            return 200, {}, {"code": "200"}
        if action == "ListSandboxes":
            return 200, {}, {"sandboxes": [
                {"sandboxID": "sb-large", "teamID": "team", "templateID": "tpl-4", "state": "running"},
                {"sandboxID": "sb-other", "teamID": "team", "templateID": "tpl-unrelated", "state": "running"},
            ]}
        raise AssertionError(f"unexpected action {action}")

    with _local_server(handle) as origin:
        client = AgentSandbox(endpoint=origin, sandbox_endpoint=origin, credential=_ram(), proxy="")
        templates = client.AsyncTemplate if use_async else client.Template
        sandboxes = client.AsyncSandbox if use_async else client.Sandbox

        # Template.list folds sparse multi-size rows into 1 logical entry.
        items = _run(use_async, templates.list(team_id="team").next_items())
        assert len(items) == 1 and (items[0].template_id, items[0].name) == ("tpl-2", "sparse")

        # Template.get_info hydrates all members from sparse ListTemplates.
        info = _run(use_async, templates.get_info("tpl-2", team_id="team"))
        assert info.template.name == "sparse" and len(info.template.profiles) == 2

        # Template.create collision check detects sparse existing family before writing.
        with pytest.raises(ValueError, match="already in use"):
            _run(use_async, templates.create("sparse", team_id="team", runtime_config={"cpu": 2, "memory_size": 2048}))

        # Sandbox.list(template_id=default) hydrates sparse family and finds instances on non-default profile.
        sb_items = _run(use_async, sandboxes.list(team_id="team", template_id="tpl-2").next_items())
        assert len(sb_items) == 1 and (sb_items[0].sandbox_id, sb_items[0].template_id, sb_items[0].template_name) == (
            "sb-large", "tpl-2", "sparse")

        # Template.update and Template.delete hydrate sparse family cleanly.
        _run(use_async, templates.update("tpl-2", team_id="team", runtime_config={"disk_size": 10240}))
        assert {tid for tid, _ in updated} == {"tpl-2", "tpl-4"}
        _run(use_async, templates.delete("tpl-2", team_id="team"))
        assert set(deleted) == {"tpl-2", "tpl-4"}


@pytest.mark.parametrize("use_async", [False, True], ids=["sync", "async"])
def test_keyed_create_without_ram_writeonly_echo_snapshot_aliases_and_generalized_routing(monkeypatch, use_async):
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    posts = []

    def handle(method, path, headers, raw):
        parsed = urlsplit(path)
        action = headers.get("x-acs-action")
        if parsed.path == "/sandboxes/sb-echo" and method == "GET":
            # Echo writeOnly envVars and network.rules.*.transform.headers in GetSandbox response:
            # must succeed without crashing or exposing writeOnly fields on typed models.
            return 200, {"X-Request-Id": "sb-echo"}, {
                "sandboxID": "sb-echo", "teamID": "team", "state": "running",
                "envVars": {"APP_SECRET": "redacted"},
                "network": {
                    "rules": {
                        "api.example.com": [
                            {"transform": {"tlsSkipVerify": False, "headers": {"Authorization": "Bearer ***"}}},
                        ],
                    },
                },
            }
        if parsed.path == "/sandboxes" and method == "POST":
            posts.append((headers.get("Idempotency-Key"), json.loads(raw)))
            return 201, {}, {
                "sandboxID": "sb_new_id_with_underscores_" + "a" * 50,
                "teamID": "team", "templateID": "base", "state": "running",
                "envdVersion": "v0.6.1-rc.1", "envdAccessToken": "tok",
                "domain": "cn-chengdu.nextgen.aliyuncs.com",
            }
        if parsed.path == "/sandboxes/sb-1/metrics" and method == "GET":
            return 200, {}, [{
                "timestamp": "2026-12-01T00:00:00Z", "cpuCount": 2, "cpuUsedPct": 12.5,
                "memCache": 10, "memUsed": 100, "memTotal": 2048, "diskUsed": 50, "diskTotal": 1024,
            }]
        if parsed.path == "/sandboxes/sb-ack/timeout" and method == "POST":
            return 200, {"X-Request-Id": "upd-ack"}, {}
        if parsed.path == "/sandboxes/sb-bad/timeout" and method == "POST":
            return 200, {"X-Request-Id": "upd-bad"}, {"sandboxID": "foreign", "teamID": "team", "state": "running"}
        if parsed.path == "/sandboxes/sb-1/snapshots" and method == "POST":
            return 201, {"X-Request-Id": "snap-create"}, {
                "snapshotID": "snap-1", "teamID": "team", "sandboxID": "sb-1",
                "resourceGroupID": "rg-1", "status": "Available",
            }
        if parsed.path == "/snapshots" and method == "GET":
            return 200, {"X-Request-Id": "snap-list"}, [{
                "snapshotID": "snap-2", "teamID": "team", "sandboxID": "sb-shadowed",
                "sourceSandboxID": "sb-2", "resourceGroupID": None, "userID": "u-2", "status": "Available",
            }]
        raise AssertionError(f"unexpected route {method} {path} {action}")

    with _local_server(handle) as origin:
        # 1. Keyed Sandbox.create when RAM credential lookup is unavailable falls back to POST /sandboxes {"templateName": ...}.
        no_ram = AgentSandbox(endpoint=origin, sandbox_endpoint=origin, credential=_UnavailableCredential(),
                              api_key="direct-key", api_key_team_id="team", proxy="")
        no_ram._use_team_key_resources = False
        sb_res = no_ram.AsyncSandbox if use_async else no_ram.Sandbox
        created = _run(use_async, sb_res.create(
            team_id="team", template_name="base", idempotency_key="idem-no-ram", envd_version="v0.6.1-rc.1",
        ))
        assert posts == [("idem-no-ram", {"templateName": "base", "secure": True})]
        assert created.sandbox_id.startswith("sb_new_id_with_underscores_")

        # 2. Custom https://api.<domain> routes automatically with explicit api_key, while untrusted *.aliyuncs.com
        #    never passes official-gateway RAM Team-Key auto-lookup without explicit api_key.
        official_ram = AgentSandbox(endpoint="https://sandbox.cn-chengdu.aliyuncs.com", credential=_ram())
        with pytest.raises(ValueError, match="Team API key"):
            official_ram.with_options(sandbox_endpoint="https://api.cn-chengdu.attacker.fc.aliyuncs.com")
        assert _parse_envd_version("0.6.2-1") < _parse_envd_version("0.6.2")
        assert _parse_envd_version("0.6.2.1-rc.1") >= _parse_envd_version("0.6.2")
        for invalid_ver in ("1", "0.06.1", "0.6.1-01", "1!0.1.0", " 0.6.1 "):
            with pytest.raises(ValueError):
                _parse_envd_version(invalid_ver)

        fut = AgentSandbox(
            endpoint="https://sandbox.cn-chengdu.aliyuncs.com",
            sandbox_endpoint="https://api.cn-chengdu.nextgen.aliyuncs.com",
            api_key="direct-key", api_key_team_id="team",
        )
        long_id = "sb_new_id_with_underscores_" + "a" * 50
        url_ok, dom_ok = fut._current_sandboxes.automatic_route(created.result.sandbox)
        assert (url_ok, dom_ok) == (f"https://49983-{long_id}.cn-chengdu.nextgen.aliyuncs.com", "cn-chengdu.nextgen.aliyuncs.com")
        handle_ok = fut.Sandbox(connection=created.result, envd_version="v0.6.1-rc.1", envd_url=url_ok)
        assert handle_ok.get_host(8080) == f"8080-{long_id}.cn-chengdu.nextgen.aliyuncs.com"
        # api.* must never match _REGIONAL_DOMAIN as an instance domain.
        bad_receipt = _run(use_async, sb_res.create(team_id="team", template_name="base")).result
        object.__setattr__(bad_receipt.sandbox, "domain", "api.cn-chengdu.nextgen.aliyuncs.com")
        url_route, dom_route = fut._current_sandboxes.automatic_route(bad_receipt.sandbox)
        assert (url_route, dom_route) == (None, None)

        # 3. Echoed writeOnly fields in GetSandbox response succeed without exposing typed attributes.
        ram_client = AgentSandbox(endpoint=origin, sandbox_endpoint=origin, credential=_ram(), proxy="")
        tk_client = ram_client.with_options(api_key="direct-key", api_key_team_id="team")
        tk_sb_res = tk_client.AsyncSandbox if use_async else tk_client.Sandbox
        sb_echo = _run(use_async, tk_sb_res.get_info("sb-echo", team_id="team"))
        assert sb_echo.sandbox_id == "sb-echo" and not hasattr(sb_echo, "env_vars")
        transform = sb_echo.network.rules["api.example.com"][0]["transform"]
        assert transform["tlsSkipVerify"] is False

        # 4. get_metrics tolerates omitted timestampUnix; UpdateSandbox accepts 200 {} and rejects foreign 200;
        #    Team-Key Snapshot normalizes precedence/nulls/userID cleanly.
        samples = _run(use_async, tk_sb_res.get_metrics("sb-1", api_url=origin, api_key="direct-key"))
        assert len(samples) == 1 and samples[0].cpu_count == 2
        ack = _run(use_async, tk_sb_res.update("sb-ack", team_id="team", timeout=120))
        assert ack.sandbox_id is UNSET and ack.api_metadata.request_id == "upd-ack"
        with pytest.raises(CloudResponseContractError):
            _run(use_async, tk_sb_res.update("sb-bad", team_id="team", timeout=120))

        snap_res = tk_client.AsyncSnapshot if use_async else tk_client.Snapshot
        s1 = _run(use_async, snap_res.create("sb-1", team_id="team", name="daily")).snapshot
        assert (s1.snapshot_id, s1.team_id, s1.source_sandbox_id, s1.resource_group_id) == (
            "snap-1", "team", "sb-1", "rg-1")
        s_list = _run(use_async, snap_res.list(team_id="team").next_items())
        assert len(s_list) == 1 and (
            s_list[0].snapshot_id, s_list[0].team_id, s_list[0].source_sandbox_id, s_list[0].resource_group_id, s_list[0].user_id
        ) == ("snap-2", "team", "sb-2", UNSET, "u-2")
