# Recovery of one template backed by several physical templates

Scope: system design revision on top of `1b2f5a4ecc2795e50d330e553b883bdc807a8092`. The affected proposal is [multi-size template management](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/ff8455e8c677e500700067e13c98ca3c1ce6181b/design/多规格模板与批量操作设计.md) in [draft PR 77](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/pull/77). The migration guides and SDK code are outside this change.

## Contract checks

An independent Python extraction checked the supplied December OpenAPI (SHA-256 `975a5c6fc57a4cb2681defcb11b06ea3768c1d6189b1ac3184aa0f51dd9cd170`), including the descriptions as well as the request schemas.

| Finding | Consequence for the design |
| --- | --- |
| CreateTemplate uses a unique Team-scoped name. Its proposed physical token has a 24-hour window from first acceptance, limited to one operation and still marked pending backend implementation. The 409 variants distinguish in-progress, different input and name conflict. The 422 outcome-unknown branch requires investigation. The preview adapter rejects a physical creation token. | Distinguish a logical operation token from each physical request. A name conflict cannot certify ownership. Timeout after submission can leave the outcome unknown. |
| GetTemplate and DeleteTemplate both describe 404 as missing **or invisible**. UpdateTemplate has runtime, build and QoS fields. GetTemplate may return the accepted target configuration while new instances still run the last successful build. The declared build states are building/ready/updating/updateFailed/error. | Store deletion intent and per-write evidence outside the resources. Track the operation independently of the public build state. Require evidence for the accepted build revision before re-enabling launches. |
| CreateSandbox has no CPU or memory size properties in its request. The current sync and async Template resources have no operation inspection method. | Size selection, recovery handles and a shared source of operation state are proposed capabilities. Ordinary second-generation template CRUD was observed separately. [Earlier service results](2026-12-07-gen2-preview-templates.md) |

The first ad hoc extraction used the wrong schema identifier for UpdateTemplate. It was rerun by resolving the operation's request-body reference to `PublicUpdateTemplateInput`. The corrected extraction passed. The four Python examples compiled, the example JSON parsed, and the independent union of sizes yielded four, three and five entries for the illustrated cases.

## Crash experiment

Run `python -I .agents/evidence/verify/2026-12-08-template-recovery-model.py`. The [standalone experiment](2026-12-08-template-recovery-model.py) uses Python 3.13.13 and SQLite 3.46.1 on Linux. It creates two temporary databases. One represents the logical catalog. The other deliberately models a provider that can commit an effect and its receipt together. A child process exits after the simulated third physical create and again after the simulated final physical delete, before the coordinator receives either reply.

```text
create: no published partial template; recovered four distinct IDs
during delete: [('T1', 'pending'), ('T2', 'done'), ('T4', 'failed'), ('T8', 'pending')]
final delete: settled after restart; retired IDs do not resolve to the reused name
concurrent creates: one name reserved, one conflict
```

The run exited 0. With an uncertain create step, the catalog refused publication. With all four IDs recorded, rolling back the publication transaction left zero published templates. Queries by the removed T2 and the remaining IDs found the same pending delete. Recovery used the independent final-delete receipt to finish. Two connections racing for a new name produced one reservation. The temporary directory was removed.

This model exercises database and process boundaries chosen for the proposal. It assumes authoritative per-write receipts for positive recovery. It does not exercise the SDK, RAM evaluation, ambiguous real-service 404s, physical fencing, build correlation or a deployed multi-size service.

## Adversarial review

Three independent reviewers first examined physical write ambiguity, partial deletion/concurrency and the native contract. A second pass reviewed the revised design. The resulting changes cover pre-reserving every physical name before dispatch, reading progress through a retired member ID, resuming with the frozen sizes on a different machine, explicitly cancelling an unpublished create, preventing late retries of old updates from overwriting newer ones, and fencing already-authorized sends at the resource receiver. The final pass scoped create replay to the logical retention window. Reusing an expired token in an independent create has no perpetual deduplication guarantee.

## Validation scope

- `python scripts/check_docs.py` and `python scripts/generate_control_sdk.py --check` passed. The standalone worktree skips optional regeneration from the historical research bundle. The source generator checked 46 control operations and 18 resource classes.
- `git diff --check` passed. No SDK or package runtime changed and no cloud resources were created. Actual recovery after cloud writes, launch admission vs. concurrent updates, scoped query authorization and the chosen retention policy require implementation and real service fault testing.
