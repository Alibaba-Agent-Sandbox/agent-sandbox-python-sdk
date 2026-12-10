# December control contract native POP scope verification

Reviewed the scope change on base commit `52b4818325de9ec28e35a4123bea8070b11cacc7` on 2026-12-05 UTC. The [decision](../../notes/implemented/feature/2026-12-05-native-pop-scope.md) identifies the public resources.

| Check | Observation |
| --- | --- |
| Generator and user documentation | Both generate_control_sdk.py --check and render_control_reference.py --check passed using the included December contract. An independent operation-ID comparison with the supplied original (SHA-256 975a5c6fc57a4cb2681defcb11b06ea3768c1d6189b1ac3184aa0f51dd9cd170) found exactly the 46 SDK operations after the six service exposure flags and five custom-domain exclusions. The documentation link check passed. |
| Retained control surface | Compared the installed bindings against their base commit. All 46 retained operation definitions, argument declarations and return annotations matched. Removed the five custom-domain operations from the previous 51 operations. |
| Installed package | Built the wheel with `uv build --wheel`. SHA-256 `9c042ef00207c1cae937e422d3bd2d5ace4b0586c8506896ea3d4737150a6146`. Checked the sync and async clients, type stub and public model exports. |
| Resource-linked fields | The installed clients retain `Team.list(resource_group_id=...)`, `Snapshot.create(resource_tags=...)`, the `usage` field on `QuotaGetResult`, template registry certificate types and working `FileContent.from_base64`. |
| Regression | In each of Python 3.10.20 and 3.12.13, ran `uv sync --locked --group dev --no-install-project`, installed the wheel without dependencies, and ran `python -I -m pytest` from outside the checkout. 256 passed in each interpreter. |

These checks verify the SDK surface and the fixtures for retained operations. Removing local entry points made no cloud-management calls and created no resources. The December control API's successful end-to-end verification remains tracked in [issue 5](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/5).
