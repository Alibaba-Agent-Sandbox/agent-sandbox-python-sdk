# Template creation and first-build results

Design review on top of `ff8455e`, in [draft PR 77](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/pull/77). This change clarifies the proposed multi-size service. The SDK has no implementation of that service.

## Source checks

A Python extraction checked the supplied `openapi (3).json` (SHA-256 `975a5c6fc57a4cb2681defcb11b06ea3768c1d6189b1ac3184aa0f51dd9cd170`). It read the operation descriptions, responses and status schema.

| Question | Verified contract |
| --- | --- |
| What does a successful physical create establish? | `CreateTemplate` returns an ID when it has created the template and accepted its first build. Its read-back status may already reflect a build result. `GetTemplate` supplies later observations. A 422 `IdempotencyOutcomeUnknown` leaves the create outcome uncertain. |
| Which fields establish readiness? | `PublicTemplateStatus.state` is required on a status object. The values are `building`, `ready`, `updating`, `updateFailed` and `error`. The latter can also describe a failed delete. The reason, its step and message, and the finish time can be absent. |
| What can trigger another build? | For ordinary updatable templates, the service can accept a configuration change requiring a build. Updating only QoS does not start one. The supplied API has five template CRUD operations and no dedicated forced-build operation. |

The official current-service example obtains an ID, polls the status and times out without submitting another create. The [Alibaba Cloud template guide](https://help.aliyun.com/zh/agent-sandbox/build-and-manage-custom-templates-with-code) illustrates that sequence.

Separately, an extraction read the saved stdout of the [December 7 regional single-template run](2026-12-07-gen2-preview-methods.json). The documented commands produced the following redacted outputs.

```text
TemplateCreateResult {'template_id': '<template-id>'}
TemplateGetResult {'template_id': '<template-id>', 'state': 'ready', 'memory_size': 2048}
```

## Adversarial review and acceptance cases

Two reviewers checked the native contract and independently examined recovery. A second pass identified an ambiguity in the exception for incomplete writes and the need to retain native update states. The design now distinguishes an outstanding write receipt from a timeout while observing a build. It also distinguishes a repair of a failed first build from an update to a previously successful version.

Three production acceptance cases were added to the [proposal](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/114f3148dc87a1f93e5971cb65a5b656240f62e1/design/多规格模板与批量操作设计.md). They cover a first-build failure overlapping another size's create rejection, a failed build after all IDs have been published, and a timeout followed by readiness on the same IDs. Those cases require a multi-size implementation and real service observations. No cloud resources were created in this review.

The four Python examples compiled. The existing SQLite recovery experiment exited 0 and exercises create and delete receipt recovery only. `python scripts/generate_control_sdk.py --check` verified 46 control operations and 18 resource classes. `python scripts/check_docs.py` checked 92 Markdown files and 444 local links or anchors. The optional historical source regeneration was skipped in this worktree. `git diff --check` passed.
