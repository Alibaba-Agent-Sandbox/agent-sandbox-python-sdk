import asyncio

import pytest

from agent_sandbox_sdk import AgentSandbox, CloudApiError, PaginationContractError


class RegionalPages:
    def __init__(self):
        self.queries = []

    def request(self, action, **options):
        assert action == "ListCustomDomains"
        query = options["query"]
        self.queries.append(query)
        number = query["pageNumber"]
        if number == 3:
            return 200, {}, {"success": False, "httpStatusCode": 403, "code": "Denied",
                             "message": "test refusal", "requestId": "failure-3"}
        return 200, {"x-acs-request-id": f"page-{number}"}, {
            "customDomains": [{"domainName": f"domain-{number}"}],
            "pageNumber": number, "pageSize": 1, "total": 2, "success": True,
        }

    async def request_async(self, action, **options):
        return self.request(action, **options)


@pytest.mark.parametrize("asynchronous", [False, True])
def test_deployed_domain_pagination_and_embedded_refusal(asynchronous):
    client = AgentSandbox(endpoint="https://sandbox.example.test")
    client._transport = transport = RegionalPages()
    resource = client.AsyncCustomDomain if asynchronous else client.CustomDomain
    pages = resource.list(page_number=1, page_size=1)

    def read(pager):
        return asyncio.run(pager.next_items()) if asynchronous else pager.next_items()

    assert read(pages)[0].domain_name == "domain-1"
    assert pages.has_next and pages.next_token is None and pages.last_metadata.request_id == "page-1"
    assert read(pages)[0].domain_name == "domain-2"
    assert not pages.has_next and pages.last_metadata.request_id == "page-2"
    assert transport.queries == [{"pageNumber": 1, "pageSize": 1}, {"pageNumber": 2, "pageSize": 1}]
    with pytest.raises(CloudApiError) as caught:
        read(resource.list(page_number=3))
    assert (caught.value.status_code, caught.value.code, caught.value.request_id) == (200, "Denied", "failure-3")


@pytest.mark.parametrize("action", ["ListCustomDomains", "GetMetricData", "GetResourceUsage"])
@pytest.mark.parametrize("failure", [{"code": "AccessDenied"}, {"success": False}, {"httpStatusCode": 403}])
def test_each_documented_refusal_signal_retains_http_status(action, failure):
    class Refusal:
        def request(self, actual_action, **kwargs):
            assert action == actual_action
            return 200, {"x-acs-request-id": "regional-query"}, {"message": "refused", **failure}

    client = AgentSandbox(endpoint="https://sandbox.example.test")
    client._transport = Refusal()
    calls = {
        "ListCustomDomains": lambda: client.CustomDomain.list().next_items(),
        "GetMetricData": lambda: client.Metrics.get_info(metric_names=["cpuUsedCores"], period=60),
        "GetResourceUsage": lambda: client.ResourceUsage.get_info(
            usage_names=["activeVCPU"], granularity="Hour",
            start_time="2026-12-11T00:00:00Z", end_time="2026-12-11T01:00:00Z",
        ),
    }
    with pytest.raises(CloudApiError) as caught:
        calls[action]()
    assert caught.value.status_code == 200 and caught.value.request_id == "regional-query"
    assert caught.value.message == "refused"
    if "code" in failure:
        assert caught.value.code == failure["code"]


def test_domain_detail_accepts_its_own_response_contract():
    class Domain:
        def request(self, action, **kwargs):
            assert action == "GetCustomDomain"
            return 200, {}, {"domainName": "domain.example", "code": "custom", "success": False}

    client = AgentSandbox(endpoint="https://sandbox.example.test")
    client._transport = Domain()
    assert client.CustomDomain.get_info("domain.example").domain_name == "domain.example"


def test_domain_deletion_uses_its_documented_business_code():
    class Deletion:
        def __init__(self):
            self.body = {"code": "200", "success": False, "httpStatusCode": 400}

        def request(self, action, **kwargs):
            assert action == "DeleteCustomDomain"
            return 200, {"x-acs-request-id": "domain-delete"}, self.body

    client = AgentSandbox(endpoint="https://sandbox.example.test")
    client._transport = stub = Deletion()
    assert client.CustomDomain.delete("domain.example").api_metadata.request_id == "domain-delete"
    stub.body = {"code": "AccessDenied"}
    with pytest.raises(CloudApiError) as caught:
        client.CustomDomain.delete("domain.example")
    assert (caught.value.status_code, caught.value.code, caught.value.request_id) == (200, "AccessDenied", "domain-delete")


@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize("number,token", [(9, None), (2, "")])
def test_domain_paging_uses_service_position_and_separates_tokens(asynchronous, number, token):
    class Pages(RegionalPages):
        def request(self, action, **options):
            self.queries.append(options["query"])
            result = {"customDomains": [], "pageNumber": 1, "pageSize": 1, "total": 3}
            if len(self.queries) == 2:
                result["nextToken"] = "2"
            return 200, {"x-acs-request-id": "domain-page"}, result

    client = AgentSandbox(endpoint="https://sandbox.example.test")
    client._transport = transport = Pages()
    resource = client.AsyncCustomDomain if asynchronous else client.CustomDomain
    pages = resource.list(page_number=number, page_size=1, **({} if token is None else {"next_token": token}))

    def read():
        return asyncio.run(pages.next_items()) if asynchronous else pages.next_items()

    assert read() == [] and pages.has_next
    assert read() == [] and pages.next_token == "2"
    with pytest.raises(PaginationContractError) as caught:
        read()
    assert caught.value.request_id == "domain-page" and not pages.has_next
    start = {"pageNumber": number, "pageSize": 1}
    if token is not None:
        start["nextToken"] = token
    assert transport.queries == [start, {"pageNumber": 2, "pageSize": 1}, {"nextToken": "2", "pageSize": 1}]
