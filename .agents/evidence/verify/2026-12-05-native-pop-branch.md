# Release branch native POP scope verification

Reviewed the scope change on base commit `5dae78772915b74f3856c4d2b6ccd0bf59d466d5` on 2026-12-05 UTC. The [decision](../../notes/implemented/feature/2026-12-05-native-pop-scope.md) identifies the public resources.

| Check | Observation |
| --- | --- |
| Generator and user documentation | The historical generator was run in check mode against the retained design and the two original source snapshots from the design workspace. It reproduced the checked-in 46 operations and 18 resource classes. The documentation link check passed. |
| Retained control surface | Compared the installed bindings against their base commit. All 46 retained operation definitions, argument declarations and return annotations matched. Removed five custom-domain operations, GetMetricData and GetResourceUsage from the previous 53 operations. |
| Installed package | Built the wheel with `uv build --wheel`. SHA-256 `71b37234d09e76d9c4a3bcbca9f81fae80dc0533cf744bbdf6b389bcd369e125`. Checked the sync and async clients, type stub and public model exports. |
| Resource-linked fields | The installed clients retain `Team.list(resource_group_id=...)`, `Snapshot.create(resource_tags=...)`, the `usage` field on `QuotaGetResult`, template registry certificate types and working `FileContent.from_base64`. |
| Regression | In each of Python 3.10.20 and 3.12.13, ran `uv sync --locked --group dev --no-install-project`, installed the wheel without dependencies, and ran `python -I -m pytest` from outside the checkout. 190 passed in each interpreter. |

These checks verify the SDK surface and the fixtures for retained operations. Removing local entry points made no cloud-management calls and created no resources. The December control API's successful end-to-end verification remains tracked in [issue 5](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/5).
