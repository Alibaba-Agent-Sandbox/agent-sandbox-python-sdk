# Engineering records

| Task | Current entry |
| --- | --- |
| Proposed multi-size template creation, recovery and deletion | [Design](design/多规格模板与批量操作设计.md), [decision record](notes/proposed/architecture/2026-12-07-multi-profile-templates.md), [preview methods using template IDs and names](evidence/verify/2026-12-08-preview-template-identifiers.md), [size and ID checks](evidence/verify/2026-12-07-template-create-profile-resolution.md), [crash experiment](evidence/verify/2026-12-08-template-operation-recovery.md), [first-build results](evidence/verify/2026-12-08-template-first-build.md), [names and default selection](evidence/verify/2026-12-08-template-profile-names.md), [merge rules and recovery risks](evidence/verify/2026-12-08-template-merge-risks.md), [template-to-sandbox lifecycle review](evidence/verify/2026-12-08-template-flow-review.md), [parameter boundaries and package checks](evidence/verify/2026-12-08-template-profile-boundaries.md) |
| Optional control receipt values and method return fields | [Decision](notes/implemented/feature/2026-12-07-control-receipts-and-method-returns.md), [verification](evidence/verify/2026-12-07-control-receipts-and-method-returns.md) |
| Preview template sizing and sandbox pause settings | [Decision](notes/implemented/process/2026-12-08-preview-template-size-parameters.md), [verification](evidence/verify/2026-12-08-preview-template-size-parameters.md) |
| Public method return fields and the complete SandboxInfo table | [Decision](notes/implemented/process/2026-12-07-preview-return-field-tables.md), [checks](evidence/verify/2026-12-07-preview-return-field-tables.md) |
| Preview package, user examples and second-generation release status | [Decision](notes/implemented/process/2026-12-07-preview-release-readiness.md), [live results](evidence/verify/2026-12-07-preview-release-readiness.md), [92 methods](evidence/verify/2026-12-07-preview-release-readiness.json) |
| 二代 preview 公开方法、用户示例、两处云测与剩余条件 | [审查记录](notes/implemented/process/2026-12-07-gen2-sdk-review.md)、[逐项验收](evidence/verify/2026-12-07-gen2-sdk-review.md) |
| Preview guides for method arguments and results | [Decision](notes/implemented/process/2026-12-07-public-method-guide-preview.md), [checks](evidence/verify/2026-12-07-public-method-guide-preview.md) |
| 二代模板 CRUD、沙箱来源及回执、入站和出站 VPC | [实现决定](notes/implemented/feature/2026-12-07-gen2-preview-templates.md)，[安装包与云端调用](evidence/verify/2026-12-07-gen2-preview-templates.md)，[VPC 与端口实测](evidence/verify/2026-12-07-preview-vpc-l4.md) |
| 杭州 preview 安装包的 92 项逐方法验收 | [实测结果与逐项输入输出](evidence/verify/2026-12-07-preview-method-acceptance.md)，[验收范围](notes/implemented/process/2026-12-07-preview-method-acceptance.md) |
| Simplify the preview POP signer and model conversion | [Decision](notes/implemented/process/2026-12-07-preview-control-cleanup.md), [verification](evidence/verify/2026-12-07-preview-control-cleanup.md) |
| Preview method inputs, real sync and async outputs, and warm-pool null handling | [Method-by-method verification](evidence/verify/2026-12-05-preview-live-methods.md), [decision](notes/implemented/feature/2026-12-05-preview-live-methods.md) |
| One public Python control contract on the current service | [Decision](notes/implemented/feature/2026-12-05-preview-canonical-control.md), [verification](evidence/verify/2026-12-05-preview-canonical-control.md) |
| Python names for Sandbox connection, detail and list fields | [Decision](notes/implemented/feature/2026-12-05-preview-sandbox-response-names.md), [contract and cloud checks](evidence/verify/2026-12-05-preview-sandbox-response-names.md) |
| Find a preview method by task or Python object | [Index decision](notes/implemented/process/2026-12-04-preview-method-directory.md), [method and anchor checks](evidence/verify/2026-12-04-preview-method-directory.md) |
| Run Python in a sandbox from the preview README | [Quickstart decision](notes/implemented/process/2026-12-04-preview-sandbox-quickstart.md), [live output and cleanup](evidence/verify/2026-12-04-preview-sandbox-quickstart.md) |
| Preview public guides, status filters and distribution descriptions | [Decision](notes/implemented/process/2026-12-04-preview-public-guides.md), [package, navigation and service checks](evidence/verify/2026-12-04-preview-public-guides.md) |
| Preview method and parameter coverage against the current native catalog | [Review decision](notes/implemented/process/2026-12-04-preview-coverage-review.md), [checks, fresh service reads and open conditions](evidence/verify/2026-12-04-preview-coverage-review.md) |
| Preview Team Key writes, automatic issuance, regional data methods and executable examples | [Decision](notes/implemented/process/2026-12-04-preview-key-lifecycle.md), [live results and remaining limits](evidence/verify/2026-12-04-preview-key-lifecycle.md), [call-site outputs and timestamps](evidence/verify/2026-12-04-preview-key-lifecycle.json) |
| Scope, version branches, public sandbox types and field ownership | [Implementation decision](notes/implemented/feature/2026-12-02-python-sdk.md) |
| Current preview control scope and migration to native POP | [Resource ownership](notes/implemented/feature/2026-12-03-preview-pop-only.md), [installed package and cloud checks](evidence/verify/2026-12-03-preview-pop-only.md) |
| Preview method reference, current wheel and remaining cloud coverage | [Reference decision](notes/implemented/process/2026-12-03-preview-reference.md), [per-method audit and regional reads](evidence/verify/2026-12-03-preview-reference.md) |
| Preview method inputs and literal outputs, credential coverage and repository QR image | [Decision](notes/implemented/process/2026-12-04-preview-method-io.md), [verification](evidence/verify/2026-12-04-preview-method-io.md), [captured samples](evidence/verify/2026-12-04-preview-method-io.json) |
| Python return examples for the preview method guide | [Documentation decision](notes/implemented/process/2026-12-03-preview-return-examples.md), [sample sources and verification](evidence/verify/2026-12-03-preview-return-examples.md) |
| Current preview wheel, 93 method results and remaining production conditions | [Method-level service and local observations](evidence/verify/2026-12-03-preview-method-retest.md), [verification decision](notes/implemented/process/2026-12-03-preview-method-retest.md) |
| Code, installation, contract and end-to-end results | [Version verification](evidence/verify/2026-12-02-python-sdk.md) |
| Base E2B methods, local protocol exercise and live envd test | [Data verification](evidence/verify/2026-12-02-envd.md) |
| Release branches and post-merge CI | [Delivery record](evidence/verify/2026-12-02-release-branches.md) |
| 当前兼容服务的 Team 凭据与版本迁移 | [设计决定](notes/implemented/feature/2026-12-02-preview-team-credentials.md) |
| 逐方法验证与剩余生产验收 | [方法与结果](evidence/verify/2026-12-02-method-acceptance.md)、[脱敏观测](evidence/verify/2026-12-02-method-observations.json) |
| Preview 逐项云测与遗留条件 | [当前结果与未完成项](evidence/verify/2026-12-03-preview-delivery.md)、[201 响应处理](notes/implemented/feature/2026-12-03-preview-created-resources.md)、[12 月 2 日候选原始观测](evidence/verify/2026-12-02-preview-public-methods.json) |
| Development workflow and checks | [Definition of done](definition-of-done.md), [contribution guide](../CONTRIBUTING.md) |
| Public documentation, source installation and first read-only cloud call | [Decision](notes/implemented/process/2026-12-02-public-documentation.md), [verification](evidence/verify/2026-12-02-public-documentation.md) |
| Apache-2.0 license in source and Python distributions | [Decision](notes/implemented/process/2026-12-04-preview-distribution-license.md), [archive and installed-wheel checks](evidence/verify/2026-12-04-preview-distribution-license.md) |
| Layout and contract inputs | [Repository map](repository-layout.md), [specification sources](../specs/README.md) |

Record scoped decisions under `notes/` and actual checks under `evidence/verify/`. A later result gets a new record. Keep credentials, private account identifiers and raw service logs out of both.

The design workspace retains the existing `research/README.md` index, immutable source snapshots and historical decisions. Previous records describe the named revisions only. Load a relevant original when changing an API mapping. The SDK wheel contains the reviewed runtime contracts and uses no research files at runtime.
