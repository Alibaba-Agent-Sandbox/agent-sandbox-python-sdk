# Python preview resource removal

Date: 2026-12-09. Parent revision: `fa4891741a20f0592e17329434f68ed86d8eead3`.

## Public contract

Removed `TemplateCache.create/get_info/list/delete` and `WarmPool.create/get_info/list/update/delete`, including the async equivalents. An installed client has neither resource attribute, neither async attribute nor any of the affected public model classes. The type stub, generated resource classes and runtime agree. The retained surface has 37 control operations on seven resources, each available in both call modes.

## Installed wheel and checked contracts

Built from a clean export of the tracked candidate with `uv build --wheel`, installed with locked dependencies outside the checkout, and imported under `python -I`. Wheel: `agent_sandbox_python_sdk-0.0.1rc0-py3-none-any.whl`, SHA-256 `21026cf3606b6be7c61bc163382330a9cea3dccc62376051e302c6df53f7549e`.

| Executed check | Result |
| --- | --- |
| Installed wheel, `python -I -m pytest -q <candidate>/tests`, with `SDK_TEST_OPENAPI` pointing to the supplied source | Python 3.10.20 and 3.12.13 each passed 516 tests and skipped the opt-in multi-size service test. That test creates templates and requires an authorized Team and image. |
| `python scripts/project_control_contract.py <supplied-openapi> --check` and `python scripts/generate_control_sdk.py --check` | Source digest matched. Regeneration reported 37 operations and 14 sync/async resource classes. Retained operation parameters and results matched the parent projection. |
| `python tests/live/check_pop_catalog.py <Sandbox-2026-08-20-catalog>` using the installed package | Of the 46 actions in this native catalog, 29 are bound and 17 excluded. Zero missing bindings or unaccounted actions. The other eight supported controls use the Sandbox endpoint. |
| `python scripts/check_docs.py` in the tracked candidate | Maintained Markdown references, anchors and generated contracts passed. |
| Independent API and documentation review | Each of the 37 operations has a matching manual entry. No affected entry remains in the current user reference, examples or multi-size design. The retained multi-size flows passed six local sync/async regressions covering creation, selection, build failures and partial deletion. |

## Read-only cloud checks

Used the installed wheel above with the existing RAM credentials against `sandbox.cn-hangzhou.aliyuncs.com`. Each Team query requested one item. Each Template query used the Team returned in the same calling mode and requested one item. No credentials or identifiers are recorded here.

| Python call | HTTP | Python result |
| --- | --- | --- |
| `client.Team.list(max_results=1).next_items()` | 200 | One `TeamInfo` |
| `client.Template.list(team_id=team_id, max_results=1).next_items()` | 200 | One `TemplateInfo` |
| `await client.AsyncTeam.list(max_results=1).next_items()` | 200 | One `TeamInfo` |
| `await client.AsyncTemplate.list(team_id=team_id, max_results=1).next_items()` | 200 | One `TemplateInfo` |

These four reads verified the retained entry points. No cloud resources were created, changed or deleted. This run did not requalify every preview operation against the service.
