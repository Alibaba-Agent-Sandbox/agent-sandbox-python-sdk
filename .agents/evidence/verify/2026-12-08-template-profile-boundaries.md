# Review of multi-size selection, deletion and request costs

The preview baseline is `323eed7aafdf792cb940d94200df9bf876d3d671`. The preceding proposal is [893254c](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/893254c16a77b9d176158f2629d4ad14749e4dc6/design/多规格模板与批量操作设计.md). The [current proposal](../../design/多规格模板与批量操作设计.md) lives under `.agents/design/`. The [preview method reference](../../../docs/preview-methods.md#sandboxcreate) describes the installed package.

## Independent review

| Area | Counterexample | Disposition |
| --- | --- | --- |
| Parameters and identity | A nondefault member ID alone would start the wrong size if every operation selected the supplied member. A warm pool would operate on the wrong member if every operation selected the default. | Template management uses the original member set. Sandbox launch selects one member and reports the default template ID. The proposed read-only resolver returns one physical ID for consumers such as warm pools. |
| Partial writes and retry | One deleted member, two confirmed refusals and a default member that has never received a delete cannot yield a success receipt. A lost final response and a subsequent 404 cannot prove removal. | Each member exposes its own outcome. A scoped refusal can coexist with other member results. A denied batch stops further writes. Retry uses the original IDs and checks uncertain writes first. A recorded final deletion can be replayed after a lost response. |
| Cloud state and cost | A stale build, a late update or a template name reused by a different ID can give a misleading result. Fetching every member for each item on an instance page can make a read expensive. | Identify the original batch and operation, verify current build results, and settle an outstanding write before a conflicting update. Resolve sources per page. Count physical writes, status reads and build wait separately. |

Three independent reviewers checked the earlier draft and then challenged the revised text. The second round distinguished member-level refusal from loss of batch authorization, single-template deletion from final batch completion, and read-only ID lookup from launch readiness. The design keeps one member list and one selection rule. It leaves database tables, worker scheduling and an arbitrary universal retention period to the owner of the control service.

## Checked on the preview package

- Built with `uv sync --locked --group dev` and `uv build --wheel`. Installed the wheel with dependencies from the lock and imported it from site-packages outside the checkout on Python 3.12.15. Wheel SHA-256 was `dc4a8d5931b9268a09fbb39f6a7bbdaa89d166256257523206a7c791d3c4c3b6`.
- Invoked the synchronous and asynchronous `Sandbox.create` with CPU alone, memory alone and both keyword arguments. All six raised Python's unexpected-keyword `TypeError` before any network connection. Both template creation signatures accepted `runtime_config={"cpu": 4, "memory_size": 8192}` at argument binding. Neither template class currently exposes `resolve_id`.
- `python -I -m pytest -q <checkout>/tests` from outside the checkout passed all 490 current-package tests (201 dependency warnings).
- `python scripts/project_control_contract.py '<original OpenAPI>' --check` matched SHA-256 `975a5c6fc57a4cb2681defcb11b06ea3768c1d6189b1ac3184aa0f51dd9cd170`. Template runtime configuration defines the size fields. The sandbox creation input has no such fields. The target single-template delete contract documents success for 200 and missing **or invisible** for 404.
- Parsed the 18 existing methods in the design inventory against 36 actual sync/async declarations. Compiled all four proposed Python examples and all 103 preview-method examples. Independently counted the displayed delete outcomes (one done, two failed, one pending).
- Re-ran [the existing local recovery experiment](2026-12-08-template-recovery-model.py). It exercised a lost create receipt, interrupted deletion, name reuse and concurrent reservation. The experiment assumes a simulated authoritative resource receipt and covers its original single-refusal case.
- `python scripts/check_docs.py`, `python scripts/generate_control_sdk.py --check` and `git diff --check` passed. Nine historical design references were pinned to their recorded Git revisions and the targets checked against those trees. Optional upstream research regeneration is skipped when the research pack is absent.

No cloud resources were used in this review. [Existing second-generation results](2026-12-07-gen2-preview-templates.md) cover individual templates. Multi-size selection, the proposed exceptions, recovery across machines and latency for multiple physical templates still require implementation and real-service acceptance.
