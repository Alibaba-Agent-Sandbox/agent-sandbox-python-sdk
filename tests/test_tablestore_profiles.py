from unittest.mock import Mock

import pytest

from agent_sandbox_sdk.tablestore_profiles import TemplateProfileStore

ots = pytest.importorskip("tablestore")


def test_conditional_writes_use_absence_then_the_exact_latest_revision():
    client = Mock(spec=ots.OTSClient)
    store = TemplateProfileStore(client, "profiles")
    data = '{"name":"月报"}'.encode()
    assert store.compare_and_swap("team", 0, data)
    table, row, condition = client.put_row.call_args.args
    assert table == "profiles" and row.primary_key == [("scope", "team")]
    assert row.attribute_columns == [("revision", 1), ("state", data.decode())]
    assert condition.row_existence_expectation == ots.RowExistenceExpectation.EXPECT_NOT_EXIST
    assert store.compare_and_swap("team", 1, data)
    _, row, condition = client.put_row.call_args.args
    assert row.attribute_columns[0] == ("revision", 2)
    assert condition.row_existence_expectation == ots.RowExistenceExpectation.EXPECT_EXIST
    guard = condition.column_condition
    assert (guard.get_column_name(), guard.get_comparator(), guard.get_column_value()) == (
        "revision", ots.ComparatorType.EQUAL, 1,
    )
    assert guard.get_latest_version_only() and not guard.get_pass_if_missing()


def test_get_distinguishes_missing_scopes_from_invalid_existing_records():
    client = Mock(spec=ots.OTSClient)
    store = TemplateProfileStore(client, "profiles")
    key = [("scope", "team")]
    client.get_row.return_value = (None, None, b"")
    assert store.read("team") == (0, b"")
    client.get_row.assert_called_once_with("profiles", key,
                                           columns_to_get=["scope", "revision", "state"], max_version=1)
    client.get_row.return_value = (None, ots.Row(key, [("revision", 2, 1), ("state", '{"报告":2}', 1)]), b"")
    assert store.read("team") == (2, '{"报告":2}'.encode())
    for wrong in (ots.Row(key, []), ots.Row([("scope", "other")], [("revision", 1, 1), ("state", "{}", 1)])):
        client.get_row.return_value = (None, wrong, b"")
        with pytest.raises(ValueError):
            store.read("team")


def test_only_a_failed_service_condition_means_conflict():
    client = Mock(spec=ots.OTSClient)
    store = TemplateProfileStore(client, "profiles")
    client.put_row.side_effect = ots.OTSServiceError(400, "OTSConditionCheckFail", "condition mismatch")
    assert not store.compare_and_swap("team", 1, b"{}")
    for err in (ots.OTSServiceError(403, "OTSNoPermission", "forbidden"), TimeoutError("lost response")):
        client.put_row.side_effect = err
        with pytest.raises(type(err)) as exc:
            store.compare_and_swap("team", 1, b"{}")
        assert exc.value is err


def test_batch_read_preserves_absence_and_propagates_per_row_failure():
    client = Mock(spec=ots.OTSClient)
    store = TemplateProfileStore(client, "profiles")
    known = ots.RowDataItem(True, None, None, "profiles", None, [("scope", "known")],
                            [("revision", 1, 0), ("state", "{}", 0)])
    missing = ots.RowDataItem(True, None, None, "profiles", None, None, None)
    client.batch_get_row.return_value = ots.BatchGetRowResponse({"profiles": [known, missing]})
    assert store.read_many(["known", "missing", "known"]) == {"known": (1, b"{}"), "missing": (0, b"")}
    assert client.batch_get_row.call_count == 1
    missing.is_ok, missing.error_code = False, "OTSNoPermission"
    with pytest.raises(ots.OTSClientError, match="OTSNoPermission"):
        store.read_many(["known", "missing"])
