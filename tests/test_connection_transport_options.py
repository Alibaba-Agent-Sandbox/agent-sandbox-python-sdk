"""Public connection settings across signed requests and retries."""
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
from types import SimpleNamespace

import pytest

from agent_sandbox_sdk import AgentSandbox, DataConnectionUnavailable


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
                body = {"code":"OK","message":"","requestId":"request","sandbox":{"sandboxId":instance,"teamId":"team","domain":domain,"state":"running","onTimeout":"kill","autoResume":False,"accessToken":token}}
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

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

        handle = await call(client.connect(instance, team_id="team", request_timeout=1, retries=1,
                                            api_headers={"X-Instance": "initial", "User-Agent": "fixture/1"}))
        assert await call(handle.connect(request_timeout=.8, api_headers={"X-Once": "yes"})) is handle
        with pytest.raises(DataConnectionUnavailable):
            handle.get_host(8080)
        assert handle.result.sandbox.access_token == "envd-3"

    try:
        asyncio.run(execute())
    finally:
        server.shutdown()
        worker.join()
        server.server_close()
    assert [k for k, _ in requests] == ["connect"] * 3
    for i in (0, 1, 2):
        h = requests[i][1]
        assert h["x-client"] == "global" and h["x-instance"] == "initial"
        assert h.get("x-once") == ("yes" if i == 2 else None)
    assert any(r.name == logger.name and "429" in r.getMessage() for r in caplog.records)


def make_client(url, logger):
    class Credentials:
        def get_credential(self):
            return SimpleNamespace(access_key_id="example",access_key_secret="secret",security_token=None,provider_name=None)

        async def get_credential_async(self):
            return self.get_credential()

    return AgentSandbox(endpoint=url,credential=Credentials(),logger=logger,
                        request_timeout=2,api_headers={"X-Client":"global"})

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
def test_explicit_forward_proxy_carries_control(asynchronous, monkeypatch):
    for name in ("NO_PROXY", "no_proxy"):
        monkeypatch.delenv(name, raising=False)
    destinations = []

    class Proxy(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            self.rfile.read(int(self.headers.get("Content-Length", 0)))
            destinations.append("control")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"code":"OK","message":"","requestId":"r","sandbox":{"sandboxId":"s","teamId":"team","domain":"example.test","accessToken":"fixture","state":"running","onTimeout":"kill","autoResume":False}}).encode())

    proxy = ThreadingHTTPServer(("127.0.0.1",0),Proxy)
    worker = threading.Thread(target=proxy.serve_forever, kwargs={"poll_interval":.01},daemon=True)
    worker.start()
    origin = f"http://127.0.0.1:{proxy.server_port}"
    sdk = make_client(origin, None)
    try:
        with socks_proxy(proxy.server_port) as (url, forwarded):
            options = dict(team_id="team", proxy=url)
            if asynchronous:
                async def run():
                    handle = await sdk.AsyncSandbox.connect("s", **options)
                    assert handle.sandbox_id == "s"
                asyncio.run(run())
            else:
                assert sdk.Sandbox.connect("s", **options).sandbox_id == "s"
            assert len(forwarded) == 1
    finally:
        proxy.shutdown()
        worker.join()
        proxy.server_close()
    assert destinations == ["control"]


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
