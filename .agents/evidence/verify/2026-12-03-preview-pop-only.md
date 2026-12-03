# Preview SDK surface and POP migration verification

Result: PASS for the requested SDK scope change.

The baseline was preview `c9f353d504e46bc872ceac7aaab4c75f6b5849c1`. The tested `0.0.1rc0` wheel had SHA-256 `17710c2ee086680861d2ec40fefa52990441870dcb78f1e229e41f78b2d606ce`. The scope decision applies to `main`. [Scope issue](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/11)

## Installed package and contract checks

| Check | Result |
| --- | --- |
| `uv sync --locked --group dev --no-install-project`, `uv build --wheel`, then `uv pip install --no-deps --reinstall` into separate locked environments | Installed the tested wheel on CPython 3.10.20 and 3.12.15. |
| `python -I -m pytest -q <checkout>/tests`, run outside the checkout on each interpreter | Both passed 272 tests. Python 3.12 reported deprecations in the upstream POP signing library. |
| Public interface regression, also run against the old wheel | The old wheel failed on its existing CustomDomain attribute. The new wheel has none of the five groups or their async counterparts. The runtime, type stubs and generated resource map agree. |
| `python scripts/generate_control_sdk.py --check` with the original design and pinned contract inputs | 46 control operations in 18 sync/async resource classes. The definitions of all 46 retained operations and 95 retained named wire schemas matched the baseline. The 19 removed Python models belonged exclusively to withdrawn operations. |
| `python scripts/check_docs.py`, `git diff --check`, method and example comparison | Local links, anchors and tooling passed. All 46 handbook entries matched the sync/async signatures, covering 183 POP parameter occurrences and the separate `ApiKey.update(empty_body=...)` option. The inventory example exposes eight read commands. The three withdrawn commands fail argument parsing. |

Three reviewers independently examined the generator and models, signed request and response coverage, and user-facing docs and examples. Cross-review compared the compiled operation set with the installed surface, the independent route fixture and the handbook. It also checked Snapshot's nested resource tags, Quota's current usage, template registry certificate fields and generic file conversions.

## Read-only service checks

On December 3, 2026, the installed preview used RAM credentials to call the real Hangzhou service. Both sync and async Team lists returned HTTP 200 with a nonempty page. Detail returned the matching Team. Using its real `resource_group_id` as the list filter returned that Team and every result on the page belonged to the requested group. The revised `control_inventory.py teams` example also completed with a nonempty result.

In a separate environment, the official `alibabacloud_sandbox20260820==1.5.5` client called `list_custom_domains` and `list_custom_domains_async` directly against Hangzhou. Each returned HTTP 200 with an empty list. These calls verify real POP access for listing. They did not bind a domain or exercise domain writes. All cloud calls in this run were reads.

## Production acceptance scope

The remaining 46 control entries comprise 33 native POP methods, seven current-service Sandbox methods, and six local preview refusals. Applying this scope to the earlier cloud observations leaves **31 of 40 callable methods** with a real positive case. Four API Key lifecycle methods and five WarmPool methods still need positive cloud coverage. Automatic creation of a long-lived Team key also needs explicit authorization. This change performed no new write or envd acceptance runs. Earlier observations, including empty or rejected calls, remain attached to their tested revision. [Previous cloud observations](2026-12-03-preview-delivery.md) · [Production acceptance](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/5)
