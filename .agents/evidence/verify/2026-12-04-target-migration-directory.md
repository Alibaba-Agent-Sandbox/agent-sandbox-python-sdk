# Target migration guide verification

On 2026-12-04 GitHub reported the following refs before the guide edit. PR #19 was open against `0.0.1`. The version field in both target wheels was `0.0.1`.

| Ref and source commit | Controls, counting sync and async once | Standalone SDK resources among the five under review |
| --- | ---: | --- |
| Preview `main@6afa95aca7795403df6392fc3550a465f6c0d0ba` | 46 | None |
| Target branch `0.0.1@5dae78772915b74f3856c4d2b6ccd0bf59d466d5` | 53 | CustomDomain (5 methods), Metrics.get_info, ResourceUsage.get_info |
| [PR #19](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/pull/19) implementation `acecb7de119f88abafa2693e239fcbac1c4b27aa` | 51 | CustomDomain (5 methods) |

## Executed checks

- Built the three wheels separately using `uv build --wheel`, installed each into its own locked Python 3.12.15 environment, and inspected the bound `AgentSandbox` instances and installed `client.pyi`. The table above matched the sync and async surfaces. All 51 rows in the [per-method migration table](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/52b4818325de9ec28e35a4123bea8070b11cacc7/docs/versions.md#全部控制方法逐项对照) mapped one-to-one to the December methods.
- Compared `Team.list(resource_group_id=...)`, `Snapshot.create(..., resource_tags=...)` and the `QuotaGetResult.usage` field against both compared packages. Relative to the previous preview comparison at `c5672dd`, later runtime-source changes through `6afa95a` only reworded diagnostics.
- Executed the guide's entire Bash install block with standard pip in a new venv. The installed distribution's PEP 610 record identified commit `acecb7de119f88abafa2693e239fcbac1c4b27aa`. The version and Team signature check printed `0.0.1 True`.
- Checked the unchanged supplied OpenAPI SHA-256 `975a5c6fc57a4cb2681defcb11b06ea3768c1d6189b1ac3184aa0f51dd9cd170`. The source lists 57 operations. Each of the five domain operations is exposed. The six explicitly excluded operations match the guide. The public projection check, `python scripts/generate_control_sdk.py --check`, `python scripts/check_docs.py` and `git diff --check` passed.
- Ran the installed target wheel outside the checkout with `SDK_TEST_OPENAPI` pointing to the original document. `python -I -m pytest -p no:cacheprovider -q <tests>` passed 274 local tests.

Two reviews checked the branch distinction, method counts, named operations and actual install reference. No target service call or package-index release was part of this guide update. The [target service acceptance record](2026-12-04-target-control.md) describes the outstanding live verification.
