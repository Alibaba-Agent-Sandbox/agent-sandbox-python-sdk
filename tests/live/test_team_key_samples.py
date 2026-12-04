"""Verify report redaction locally without requesting or changing cloud credentials."""

import importlib.util
import io
import json
from pathlib import Path

import pytest

from agent_sandbox_sdk import models


spec = importlib.util.spec_from_file_location("team_key_probe", Path(__file__).with_name("team_keys.py"))
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


@pytest.mark.parametrize(("method", "result_type"), [
    ("ApiKey.create", models.ApiKeyCreateResult),
    ("ApiKey.update", models.ApiKeyUpdateResult),
    ("ApiKey.reset", models.ApiKeyResetResult),
])
def test_receipt_contains_only_allowed_fields_from_the_returned_model(method, result_type):
    secret = "private-fixture-value"
    metadata = models.ApiMetadata(status_code=200, request_id=secret, headers={"Authorization": secret})
    name = "sdk-key-3bc2ffdab36d41-key"
    key = models.ApiKeyInfo(api_metadata=metadata, api_key_name=name, api_key_id=secret, team_id=secret,
                            api_key_value=secret, api_key_mask="partial-key-mask", user_id=secret,
                            username=secret, resource_group_id=secret, status="active", extra_fields={"debug": secret})
    result = result_type(api_metadata=metadata, api_key=key, request_id=secret, message=secret, code="200")
    agent = object.__new__(probe.KeyProbe)
    agent.key_names, agent.mode, agent.report = {name}, "sync", io.StringIO()
    arguments = {"team_id": secret, "api_key_name": name} if method == "ApiKey.create" else {"api_key_id": secret}
    agent.record_return(method, result, **arguments)
    report = agent.report.getvalue()
    assert secret not in report and "partial-key-mask" not in report
    row = json.loads(report)
    assert row["return_type"] == result_type.__name__
    assert row["method"] == method
    assert row["input"] == ({"team_id": "<team-id>", "api_key_name": name} if method == "ApiKey.create"
                            else {"api_key_id": "<key-id>"})
    assert row["output"] == {
        "api_metadata": {"status_code": 200}, "message": "<message>", "code": "200", "request_id": "<request-id>",
        "api_key": {"api_key_name": name, "api_key_id": "<key-id>", "team_id": "<team-id>", "status": "active",
                    "api_key_value": "<redacted>"},
    }


def test_delete_and_sparse_update_keep_only_fields_returned_by_that_call():
    metadata = models.ApiMetadata(status_code=200, headers={})
    deleted = models.ApiKeyDeleteResult(api_metadata=metadata, code="200", message="success")
    assert probe.key_return(deleted, set()) == {"api_metadata": {"status_code": 200}, "code": "200", "message": "success"}
    sparse = models.ApiKeyUpdateResult(api_metadata=metadata)
    assert probe.key_return(sparse, set()) == {"api_metadata": {"status_code": 200}}
    read = models.ApiKeyGetResult(api_metadata=metadata, api_key=models.ApiKeyInfo(
        api_metadata=metadata, api_key_name="private-name", expire_time="private-date", status="unrecognized-value"))
    assert probe.key_return(read, set())["api_key"] == {"api_key_name": "<key-name>", "status": "<status>"}
