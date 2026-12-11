import asyncio
import base64
import ipaddress
import select
import socket
import ssl
import threading
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import httpx
import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from e2b.exceptions import InvalidArgumentException

from agent_sandbox_sdk import AgentSandbox, ApiClient, ConnectionConfig, VolumeConnectionConfig


@contextmanager
def server(handler, tls=None):
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as http:
        if tls is not None:
            http.socket = tls.wrap_socket(http.socket, server_side=True)
        thread = threading.Thread(target=http.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        try:
            yield http.server_port
        finally:
            http.shutdown()
            thread.join()


def local_tls(tmp_path):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "loopback proxy fixture")])
    now = datetime.now(timezone.utc)
    ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "local test CA")])
    def certificate(subject, public_key, is_ca):
        return (x509.CertificateBuilder().subject_name(subject).issuer_name(ca_name).public_key(public_key)
                .serial_number(x509.random_serial_number()).not_valid_before(now-timedelta(days=1))
                .not_valid_after(now+timedelta(days=1))
                .add_extension(x509.BasicConstraints(ca=is_ca, path_length=None), critical=True))
    ca = certificate(ca_name, ca_key.public_key(), True).sign(ca_key, hashes.SHA256())
    cert = (certificate(name, key.public_key(), False)
            .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]), critical=False)
            .sign(ca_key, hashes.SHA256()))
    crt, leaf, pem = tmp_path / "ca.pem", tmp_path / "leaf.pem", tmp_path / "test-key.pem"
    crt.write_bytes(ca.public_bytes(serialization.Encoding.PEM))
    leaf.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    pem.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(leaf, pem)
    return crt, ctx


class QuietHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_structured_proxy_uses_authenticated_connect_only(tmp_path, monkeypatch, mode):
    origin_headers, connect_headers = [], []
    crt, tls = local_tls(tmp_path)
    monkeypatch.setenv("SSL_CERT_FILE", str(crt))

    class Origin(QuietHandler):
        def do_GET(self):
            origin_headers.append(self.headers)
            self.send_response(200)
            self.send_header("Content-Length", "2")
            self.end_headers()
            self.wfile.write(b"[]")

    with server(Origin, tls) as origin_port:
        host = f"127.0.0.1:{origin_port}"
        class Proxy(QuietHandler):
            def do_CONNECT(self):
                if self.path != host:
                    self.send_error(403)
                    return
                connect_headers.append(self.headers)
                with socket.create_connection(("127.0.0.1", origin_port), timeout=4) as peer:
                    self.send_response(200)
                    self.end_headers()
                    while True:
                        ready, _, _ = select.select((self.connection, peer), (), (), 4)
                        if not ready:
                            return
                        for src in ready:
                            chunk = src.recv(65536)
                            if not chunk:
                                return
                            (peer if src is self.connection else self.connection).sendall(chunk)

        with server(Proxy) as port:
            address = f"http://127.0.0.1:{port}"
            endpoint = f"https://{host}"
            option = httpx.Proxy(address, auth=("user", "fixture"), headers={"X-Proxy-Route": "control"})
            cfg = ConnectionConfig(api_url=endpoint, api_key="selected-team", proxy=option)
            assert cfg.get_api_params()["proxy"] is option
            assert VolumeConnectionConfig(proxy=option).get_api_params()["proxy"] is option
            invalid = httpx.Proxy(address, ssl_context=ssl.create_default_context())
            with pytest.raises(InvalidArgumentException, match="ssl_context"):
                ApiClient(ConnectionConfig(api_url=endpoint, proxy=invalid))
            api = ApiClient(cfg, verify_ssl=ssl.create_default_context(cafile=str(crt)))
            client = AgentSandbox(endpoint=endpoint, api_client=api)
            async def run():
                try:
                    if mode == "sync":
                        assert api.get_httpx_client().get(endpoint).is_success
                        assert client.Sandbox.get_metrics("id", api_url=endpoint, api_key="selected-team", proxy=option) == []
                        with pytest.raises(InvalidArgumentException, match="ssl_context"):
                            client.Sandbox.get_metrics("id", api_url=endpoint, api_key="selected-team", proxy=invalid)
                    else:
                        assert (await api.get_async_httpx_client().get(endpoint)).is_success
                        assert await client.AsyncSandbox.get_metrics("id", api_url=endpoint, api_key="selected-team", proxy=option) == []
                        with pytest.raises(InvalidArgumentException, match="ssl_context"):
                            await client.AsyncSandbox.get_metrics("id", api_url=endpoint, api_key="selected-team", proxy=invalid)
                finally:
                    await api.aclose()
            asyncio.run(run())

    assert len(connect_headers) == len(origin_headers) == 2
    expected = "Basic " + base64.b64encode(b"user:fixture").decode()
    assert all(h.get("Proxy-Authorization") == expected and h.get("X-Proxy-Route") == "control" and h.get("X-API-Key") is None for h in connect_headers)
    assert all(h.get("Proxy-Authorization") is None and h.get("X-Proxy-Route") is None and h.get("X-API-Key") == "selected-team" for h in origin_headers)


def test_plain_http_proxy_settings_are_hop_headers():
    seen = []
    class Origin(QuietHandler):
        def do_GET(self):
            seen.append(("origin", self.headers))
            self.send_response(200)
            self.send_header("Content-Length", "2")
            self.end_headers()
            self.wfile.write(b"[]")

    with server(Origin) as port:
        endpoint = f"http://127.0.0.1:{port}"

        class Forwarder(QuietHandler):
            def do_GET(self):
                seen.append(("proxy", self.headers))
                if not self.path.startswith(endpoint + "/"):
                    self.send_error(403)
                    return
                hop = {name.strip().lower() for name in self.headers.get("Connection", "").split(",")}
                hop.update(("connection", "proxy-authorization", "host"))
                outgoing = {name: value for name, value in self.headers.items() if name.lower() not in hop}
                with httpx.Client(trust_env=False) as forward:
                    response = forward.get(self.path, headers=outgoing)
                self.send_response(response.status_code)
                self.send_header("Content-Length", str(len(response.content)))
                self.end_headers()
                self.wfile.write(response.content)

        with server(Forwarder) as proxy_port:
            proxy = httpx.Proxy(f"http://127.0.0.1:{proxy_port}", headers={"X-Route": "proxy"},
                                auth=("user", "fixture"))
            api = ApiClient(ConnectionConfig(api_url=endpoint, api_key="team-key", proxy=proxy))
            try:
                assert api.get_httpx_client().get(endpoint).is_success
                client = AgentSandbox(endpoint=endpoint, api_client=api)
                assert client.Sandbox.get_metrics("id", api_url=endpoint, api_key="team-key", proxy=proxy) == []
            finally:
                api.close()
    assert [where for where, _ in seen] == ["proxy", "origin"] * 2
    for role, headers in seen:
        assert headers.get("X-API-Key") == "team-key"
        if role == "proxy":
            assert headers.get("X-Route") == "proxy" and headers.get("Proxy-Authorization", "").startswith("Basic ")
        else:
            assert headers.get("X-Route") is None and headers.get("Proxy-Authorization") is None
