import asyncio
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import pytest
from alibabacloud_credentials.client import Client as CredentialClient
from alibabacloud_credentials.models import Config

from agent_sandbox_sdk import AgentSandbox, PaginationContractError


@pytest.fixture
def domain_service():
    replies, queries = [], []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            queries.append(parse_qs(urlsplit(self.path).query))
            request_id, payload = replies.pop(0)
            encoded = json.dumps(payload).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(encoded)))
            self.send_header("X-Acs-Request-Id", request_id)
            self.end_headers()
            self.wfile.write(encoded)

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        credential = CredentialClient(Config(type="access_key", access_key_id="test-id",
                                             access_key_secret="test-secret"))
        client = AgentSandbox(endpoint=f"http://127.0.0.1:{server.server_port}", credential=credential)
        try:
            yield client, replies, queries
        finally:
            server.shutdown()
            thread.join()


def domain_page(number, size, total, names, token=None):
    return {"customDomains": [{"domainName": name} for name in names],
            "pageNumber": number, "pageSize": size, "total": total, "nextToken": token}


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("initial,responses,expected_queries", [
    ({"next_token": "cursor-p2"},
     [domain_page(2, 2, 5, ["three.test", "four.test"]),
      domain_page(3, 2, 5, ["five.test"])],
     [{"nextToken": ["cursor-p2"]}, {"pageNumber": ["3"], "pageSize": ["2"]}]),
    ({"page_number": 1, "page_size": 10},
     [domain_page(1, 10, 11, ["first.test"], "tok2"),
      domain_page(2, 10, 11, ["last.test"])],
     [{"pageNumber": ["1"], "pageSize": ["10"]}, {"nextToken": ["tok2"]}]),
], ids=["cursor-to-numeric", "numeric-to-cursor"])
def test_domain_continuation_follows_service_mode(domain_service, asynchronous, initial, responses, expected_queries):
    client, replies, queries = domain_service
    resource = client.AsyncCustomDomain if asynchronous else client.CustomDomain
    replies.extend((f"page-{index}", body) for index, body in enumerate(responses))
    pages = resource.list(**initial)

    async def read():
        for index, body in enumerate(responses):
            result = await pages.next_items() if asynchronous else pages.next_items()
            assert [item.domain_name for item in result] == [item["domainName"] for item in body["customDomains"]]
            assert pages.last_metadata.request_id == f"page-{index}"
            assert pages.last_result.page_number == body["pageNumber"]
            assert pages.has_next is (index == 0)
        assert pages.next_token is None
        with pytest.raises(RuntimeError, match="exhausted"):
            if asynchronous:
                await pages.next_items()
            else:
                pages.next_items()
        assert pages.last_metadata.request_id == "page-1"

    asyncio.run(read())
    assert queries == expected_queries
    assert pages.query == initial


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_domain_repeated_numeric_successor_keeps_current_receipt(domain_service, asynchronous):
    client, replies, queries = domain_service
    resource = client.AsyncCustomDomain if asynchronous else client.CustomDomain
    repeated = domain_page(2, 2, 5, ["three.test", "four.test"])
    replies.extend([("initial-page", repeated), ("repeated-page", repeated)])
    pages = resource.list(next_token="cursor-p2")

    async def read():
        if asynchronous:
            await pages.next_items()
        else:
            pages.next_items()
        with pytest.raises(PaginationContractError) as caught:
            if asynchronous:
                await pages.next_items()
            else:
                pages.next_items()
        assert caught.value.request_id == "repeated-page"
        assert caught.value.last_result is pages.last_result
        assert pages.last_result.page_number == 2
        assert not pages.has_next and pages.next_token is None

    asyncio.run(read())
    assert queries == [{"nextToken": ["cursor-p2"]}, {"pageNumber": ["3"], "pageSize": ["2"]}]

