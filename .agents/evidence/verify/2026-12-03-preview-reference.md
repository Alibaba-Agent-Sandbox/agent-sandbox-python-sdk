# Preview method audit and real regional reads

On 2026-12-03, the preview was rebuilt from `c9781c3223b86d687c50c0167fe0bd1f8fd6590d`. The wheel SHA-256 was `17710c2ee086680861d2ec40fefa52990441870dcb78f1e229e41f78b2d606ce`, matching the preceding scope-change artifact. The comparison branch was `0.0.1@5dae78772915b74f3856c4d2b6ccd0bf59d466d5`.

## Local installation and contracts

- `uv sync --locked --group dev --no-install-project` and `uv pip install --no-deps <wheel>` installed the distribution in separate CPython 3.10.20 and 3.12.15 environments. Imported from their respective site-packages outside the checkout and ran `python -I -m pytest -q <checkout>/tests`. Each passed 272 local tests. Python 3.12 also reported 164 deprecation warnings in the upstream POP signing library.
- Three reviewers checked the cloud control observations, E2B and envd data behavior, and the two Git trees, design documents and installed package. Cross-review bound the 46 control examples to their public signatures and checked the 25 data and 22 auxiliary entries. It found an omitted nested mount alias, a generalization about omitted parameters, and a difference in the two branches' exports missing from the comparison table. The six deliberate preview refusals were exercised in sync and async mode without opening a connection. Template listing raises on the paginator's first page request.
- Checked all 56 named control input types and aliases referenced transitively by the methods against the revised appendix, including required fields, and checked the preview-specific detail and page fields against the installed classes. Compared each data/auxiliary example and its listed parameters before and after moving the engineering verdicts out of the user guide.
- Passed actual response bodies with valid identities through both installed wheels' decoders. Volume and snapshot creates accepted HTTP 200 in both versions. Both preview calls accepted 201, while both target calls raised `CloudResponseContractError` on the status. This comparison used local input. The real Hangzhou 201 observations belong to the earlier preview evidence. Checked preview `connect` with the timeout omitted (wire value 300) and with an explicit value.
- In the standalone worktree, `python scripts/check_docs.py` and `git diff --check` passed. The documentation check reports that regeneration requires the full design workspace.

## Real calls with the rebuilt wheel

The ordinary RAM credential chain accessed the Hangzhou POP endpoint. Sandbox reads used the SDK's default existing-key lookup for the selected Team. All calls in this run were reads. The examples below ran as normal subprocesses importing the installed wheel. Only outcomes and field checks are recorded here.

| Entry point | Observed result |
| --- | --- |
| `control_inventory.py teams`, `keys` | Both examples exited successfully. Each printed nonempty records with the documented identity or display field. The reported counts matched the number of displayed records. |
| `volumes`, `snapshots`, `caches`, `warm-pools`, `sandboxes` | All five examples printed zero matching records and exited successfully. The sandbox example uses the service's default filter. |
| `quota` | The service's missing-quota response followed the documented `404 ResourceQuotaNotFound` branch. The example printed the expected message and exited successfully. |
| `Team.list/get_info`, `ApiKey.list/get_info` | Sync and async calls returned HTTP 200. Matched the Team and Key identities and checked the Key's Team. |
| `Sandbox.list(state=["terminated"])` | Both calling modes returned HTTP 200 with nonempty records, actual sandbox IDs and the requested state. |
| `Volume.list`, `Snapshot.list`, `TemplateCache.list`, `WarmPool.list` | All four returned HTTP 200 with empty results in each mode for the selected Team. |

## Production coverage

Of 46 control methods, 40 have a callable backend path. Five methods have positive cases in both modes on this exact wheel in the read-only verification above. Across the [December 2 method observations](2026-12-02-preview-public-methods.json) and the [December 3 service runs](2026-12-03-preview-live.json), 31 of the 40 have a positive business case in each mode. This counts a method once across modes and artifacts. Four API Key writes and five WarmPool operations still need positive cloud cases. Automatic creation of a long-lived Team Key is a separate option lacking a live run. An empty pool list proves its empty-result branch.

The regional 25-method envd matrix used the previous wheel with SHA-256 starting `02438cea`. The data binding module matched this build byte for byte. The client, model, paginator, resource definitions and typing changed during the intervening scope reduction. See the [regional data observations and remaining limitations](2026-12-03-preview-delivery.md). No new sandbox or other cloud resource was created during this review. The [production acceptance issue](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/5) remains open.
