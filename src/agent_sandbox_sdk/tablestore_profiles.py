"""Store multi-size template records in a caller-supplied Alibaba Cloud Tablestore table."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from tablestore import OTSClient


class TemplateProfileStore:
    """Use a dedicated table with one string primary key named scope and unlimited TTL."""

    def __init__(self, client: OTSClient, table_name: str):
        import tablestore

        self._ots = tablestore
        self._client = client
        self._table = table_name

    def read(self, scope: str) -> tuple[int, bytes]:
        key = [("scope", scope)]
        _, row, next_token = self._client.get_row(
            self._table, key, columns_to_get=["scope", "revision", "state"], max_version=1,
        )
        if next_token:
            raise ValueError("Tablestore returned an incomplete template profile record")
        return self._decode(key, row)

    @staticmethod
    def _decode(key, row):
        if row is None:
            return 0, b""
        if row.primary_key != key:
            raise ValueError("Tablestore returned a different template profile scope")
        columns = {name: value for name, value, _ in row.attribute_columns}
        revision, state = columns.get("revision"), columns.get("state")
        if type(revision) is not int or revision < 1 or not isinstance(state, str):
            raise ValueError("Tablestore profile record requires an integer revision and a string state")
        return revision, state.encode("utf-8")

    def read_many(self, scopes: list[str]) -> dict[str, tuple[int, bytes]]:
        """Fetch the origins of one Sandbox page, up to 100 rows per service request."""
        result = {}
        unique = list(dict.fromkeys(scopes))
        for offset in range(0, len(unique), 100):
            batch = unique[offset:offset + 100]
            keys = [[("scope", scope)] for scope in batch]
            request = self._ots.BatchGetRowRequest()
            request.add(self._ots.TableInBatchGetRowItem(
                self._table, keys, columns_to_get=["scope", "revision", "state"], max_version=1,
            ))
            rows = self._client.batch_get_row(request).get_result_by_table(self._table)
            if rows is None or len(rows) != len(keys):
                raise ValueError("Tablestore returned an incomplete batch of profile records")
            for scope, key, item in zip(batch, keys, rows):
                if not item.is_ok:
                    raise self._ots.OTSClientError(f"Tablestore BatchGetRow failed: {item.error_code}")
                result[scope] = self._decode(key, item.row)
        return result

    def compare_and_swap(self, scope: str, revision: int, value: bytes) -> bool:
        if type(revision) is not int or not 0 <= revision < 2**63 - 1:
            raise ValueError("invalid Tablestore profile revision")
        ots = self._ots
        if revision == 0:
            condition = ots.Condition(ots.RowExistenceExpectation.EXPECT_NOT_EXIST)
        else:
            expected = ots.SingleColumnCondition(
                "revision", revision, ots.ComparatorType.EQUAL, pass_if_missing=False,
                latest_version_only=True,
            )
            condition = ots.Condition(ots.RowExistenceExpectation.EXPECT_EXIST, expected)
        row = ots.Row([("scope", scope)], [("revision", revision + 1), ("state", value.decode("utf-8"))])
        try:
            self._client.put_row(self._table, row, condition)
        except ots.OTSServiceError as exc:
            if exc.get_error_code() == "OTSConditionCheckFail":
                return False
            raise
        return True
