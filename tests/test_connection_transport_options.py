"""Public connection settings across control, health and file URLs."""
import asyncio
from contextlib import contextmanager
import select
import socket
import socketserver
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import inspect
import json
import logging
import threading

import pytest

from agent_sandbox_sdk import AgentSandbox, ApiClient, ConnectionConfig, DataConnectionUnavailable


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_connection_settings_survive_instance_reconnect(asynchronous, caplog):
    requests = []
    instance = "example-instance"
    domain = "cn-test.sandbox.aliyuncs.com"

    class Peer(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            self.rfile.read(int(self.headers.get("Content-Length", 0)))
            headers = {k.lower(): v for k, v in self.headers.items()}
            requests.append(("connect", headers))
            index = sum(kind == "connect" for kind, _ in requests)
            if index == 1:
                self.send_response(429)
                self.send_header("Retry-After", "0")
                body = {"code": "Busy", "message": "busy"}
            else:
                self.send_response(200)
                token = f"envd-{index}"
                body = {"sandboxID":instance,"teamID":"team","envdVersion":"0.6.1","domain":domain,"envdAccessToken":token}
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def do_GET(self):
            assert self.path == "/health"
            requests.append(("health", {k.lower(): v for k, v in self.headers.items()}))
            self.send_response(204)
            self.end_headers()

    server = ThreadingHTTPServer(("127.0.0.1", 0), Peer)
    worker = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .01}, daemon=True)
    worker.start()
    url = f"http://127.0.0.1:{server.server_port}"
    logger = logging.getLogger("test.sdk.connection")
    caplog.set_level(logging.DEBUG, logger=logger.name)
    sdk = make_client(url, logger)
    client = sdk.AsyncSandbox if asynchronous else sdk.Sandbox

    async def execute():
        async def call(result):
            return await result if inspect.isawaitable(result) else result

        handle = await call(client.connect(instance, team_id="team", envd_url=url,
                                            envd_direct_url=url, envd_version="0.6.1",
                                            request_timeout=1, retries=1,
                                            api_headers={"X-Instance": "initial", "User-Agent": "fixture/1"}))
        assert await call(handle.is_running()) is True
        assert await call(handle.connect(request_timeout=.8, api_headers={"X-Once": "yes"})) is handle
        assert await call(handle.is_running()) is True
        # The loopback control gateway cannot vouch for a regional business domain.
        with pytest.raises(DataConnectionUnavailable):
            handle.get_host(8080)
        assert handle.download_url("/report").startswith(url + "/files?")
        # The request I/O below is native E2B and the exact values of the inherited
        # deadlines are independently visible in the resulting handle.
        assert handle._native.connection_config.get_request_timeout() == 1

    try:
        asyncio.run(execute())
    finally:
        server.shutdown()
        worker.join()
        server.server_close()
    assert [k for k, _ in requests] == ["connect", "connect", "health", "connect", "health"]
    for i in (0, 1, 3):
        h = requests[i][1]
        assert h["x-client"] == "global" and h["x-instance"] == "initial"
        assert h.get("x-once") == ("yes" if i == 3 else None)
    for i, token in ((2,"envd-2"), (4,"envd-3")):
        h = requests[i][1]
        assert h["user-agent"] == "fixture/1" and h["x-access-token"] == token
        assert not h.keys() & {"x-once", "x-instance", "x-client", "x-api-key", "authorization"}
    assert any(r.name == logger.name and "429" in r.getMessage() for r in caplog.records)


def make_client(url, logger):
    return AgentSandbox(endpoint="sandbox.cn-test.aliyuncs.com", sandbox_endpoint=url,
                        api_key="fixture",api_key_team_id="team",logger=logger,
                        request_timeout=2,api_headers={"X-Client":"global"})


@pytest.mark.parametrize("suffix", ["", "-vpc"])
def test_private_link_uses_the_same_pop_region(suffix):
    sdk = AgentSandbox(endpoint=f"sandbox{suffix}.cn-beijing.aliyuncs.com",
                       sandbox_endpoint="https://api.cn-beijing-vpc.sandbox.aliyuncs.com")
    assert sdk.Sandbox is not None
    with pytest.raises(ValueError, match="region"):
        AgentSandbox(endpoint=f"sandbox{suffix}.cn-hangzhou.aliyuncs.com",
                     sandbox_endpoint="https://api.cn-beijing-vpc.sandbox.aliyuncs.com")

@contextmanager
def socks_proxy(destination_port):
    """A test-only SOCKS5 peer limited to the HTTP fixture on loopback."""
    forwarded = []

    class ProxyConnection(socketserver.StreamRequestHandler):
        def handle(self):
            self.connection.settimeout(3)
            version, methods = self.rfile.read(2)
            if version != 5 or 0 not in self.rfile.read(methods):
                return
            self.wfile.write(b"\x05\x00")
            version, command, _, addr_type = self.rfile.read(4)
            if version != 5 or command != 1:
                return
            if addr_type == 1:
                host = socket.inet_ntoa(self.rfile.read(4))
            elif addr_type == 3:
                host = self.rfile.read(self.rfile.read(1)[0]).decode("ascii")
            else:
                return
            port = int.from_bytes(self.rfile.read(2),"big")
            if host not in ("127.0.0.1","localhost") or port != destination_port:
                return
            with socket.create_connection(("127.0.0.1",port), timeout=3) as peer:
                forwarded.append(port)
                self.wfile.write(b"\x05\x00\x00\x01\x7f\x00\x00\x01"+port.to_bytes(2,"big"))
                while True:
                    ready, _, _ = select.select((self.connection, peer),(),(),3)
                    if not ready:
                        return
                    for source in ready:
                        data = source.recv(16384)
                        if not data:
                            return
                        (peer if source is self.connection else self.connection).sendall(data)

    proxy = socketserver.ThreadingTCPServer(("127.0.0.1",0), ProxyConnection)
    proxy.daemon_threads = True
    worker = threading.Thread(target=proxy.serve_forever,kwargs={"poll_interval":.01},daemon=True)
    worker.start()
    try:
        yield f"socks5://127.0.0.1:{proxy.server_address[1]}",forwarded
    finally:
        proxy.shutdown()
        worker.join()
        proxy.server_close()


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("mode", ["socks", "plain", "client", "connection"])
def test_explicit_forward_proxy_carries_control_and_data(asynchronous, mode, monkeypatch):
    for name in ("NO_PROXY", "no_proxy"):
        monkeypatch.delenv(name, raising=False)
    requests = []

    class Proxy(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            self.rfile.read(int(self.headers.get("Content-Length", 0)))
            requests.append((self.command, self.path))
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"sandboxID": "s", "teamID": "team", "domain": "example.test",
                                         "envdVersion": "0.6.1", "envdAccessToken": "fixture"}).encode())

        def do_GET(self):
            assert self.headers["X-Access-Token"] == "fixture"
            requests.append((self.command, self.path))
            self.send_response(204)
            self.end_headers()

    proxy = ThreadingHTTPServer(("127.0.0.1", 0), Proxy)
    worker = threading.Thread(target=proxy.serve_forever, kwargs={"poll_interval": .01}, daemon=True)
    worker.start()
    proxy_url = f"http://127.0.0.1:{proxy.server_port}"
    # Direct requests also succeed. Only the proxy receives absolute target URLs.
    origin = proxy_url

    async def exercise(url):
        api = ApiClient(ConnectionConfig(api_url=origin)) if mode in ("client", "connection") else None
        sdk = AgentSandbox(endpoint=origin, sandbox_endpoint=origin, sandbox_url=origin,
                           api_key="fixture", api_key_team_id="team", api_client=api)
        options = {"team_id": "team"}
        if mode == "client":
            sdk = sdk.with_options(proxy=url)
        else:
            options["proxy"] = url
        try:
            if asynchronous:
                handle = await sdk.AsyncSandbox.connect("s", **options)
                assert await handle.is_running()
            else:
                assert sdk.Sandbox.connect("s", **options).is_running()
        finally:
            if api:
                await api.aclose()

    try:
        if mode == "socks":
            with socks_proxy(proxy.server_port) as (url, forwarded):
                asyncio.run(exercise(url))
                assert len(forwarded) == 2
        else:
            asyncio.run(exercise(proxy_url))
    finally:
        proxy.shutdown()
        worker.join()
        proxy.server_close()
    prefix = "" if mode == "socks" else origin
    assert requests == [("POST", prefix + "/sandboxes/s/connect"), ("GET", prefix + "/health")]


@pytest.mark.parametrize("action,retry_after", [
    ("CreateSandbox", "0"), ("ConnectSandbox", "10"), ("ConnectSandbox", "1.5"),
    ("ConnectSandbox", "-1"), ("ConnectSandbox", "2147483648"),
])
def test_retry_uses_only_a_timed_connection_throttle(action, retry_after):
    from agent_sandbox_sdk._connection_options import call_options, send_control
    client = make_client("http://localhost:1", None)
    attempts = []
    def send(timeout):
        attempts.append(timeout)
        return 429, {"retry-after": retry_after}, {}
    with call_options(client, {"retries": 3}):
        send_control(action, 0.05, send)
    assert len(attempts) == 1


def test_nested_independent_clients_keep_their_own_transport_settings():
    from agent_sandbox_sdk._connection_options import call_options, http_options
    first = make_client("http://localhost:1", None)
    second = make_client("http://localhost:2", None)
    with call_options(first, {"proxy": "socks5://localhost:3", "api_headers": {"X-Bound": "one"}}):
        assert first._options(None, None)[1]["x-bound"] == "one"
        assert "x-bound" not in second._options(None, None)[1]
        assert http_options(first._connection_defaults)["proxy"] == "socks5://localhost:3"
        assert not http_options(second._connection_defaults)
