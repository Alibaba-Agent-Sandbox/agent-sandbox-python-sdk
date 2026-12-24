# Engineering records

[SDK design](design/README.md)

| Task | Current entry |
| --- | --- |
| Remove the built-in guest client on 0.0.1 | [Decision](notes/implemented/feature/2026-12-24-data-plane-ownership.md) |
| Select a Python data-plane plugin on 0.0.1 | [Decision](notes/implemented/feature/2026-12-23-python-data-plane.md) |
| Review migration claims and remove repeated descriptions | [Decision](notes/implemented/process/2026-12-15-migration-guide-review.md) |
| Explicit Sandbox size selection in the target SDK | [Decision](notes/implemented/feature/2026-12-15-target-sandbox-size-selection.md) |
| Domain pagination follows service continuations | [Decision](notes/implemented/feature/2026-12-15-domain-pagination.md) |
| Service-owned template combinations and pagination | [Decision](notes/implemented/feature/2026-12-15-target-forwarding-review.md) |
| Service parameters and sandbox list filters | [Decision](notes/implemented/feature/2026-12-14-target-sdk-parameters.md) |
| Target POP options, parameter forwarding and migration | [Decision](notes/implemented/feature/2026-12-14-pop-client-parity.md) |
| Regional clients and resource results | [Decision](notes/implemented/feature/2026-12-14-sdk-migration.md) |
| Preview field changes in the upgrade guide | [Decision](notes/implemented/feature/2026-12-12-preview-field-migration.md) |
| Sandbox list selectors and observable response fields | [Decision](notes/implemented/feature/2026-12-12-sandbox-list-and-response-fields.md) |
| Singapore custom domain examples | [Guide decision](notes/implemented/process/2026-12-11-singapore-custom-domain-guide.md) |
| Production POP operations and supported E2B methods | [Decision](notes/implemented/feature/2026-12-11-regional-pop-and-e2b-methods.md) |
| Public parameters, responses and cross-language parity | [Decision](notes/implemented/feature/2026-12-10-public-parameter-parity.md) |
| Control resources in this release | [Scope and verification criteria](notes/implemented/feature/2026-12-10-sdk-control-scope.md) |
| Preview list filters in the Python upgrade guide | [Migration guide correction](notes/implemented/process/2026-12-10-list-filter-upgrade-guide.md) |
| Regional envd streams on the target SDK | [Decision and regression coverage](notes/implemented/feature/2026-12-10-regional-envd-streams.md) |
| Regional SDK fields when upgrading | [Decision](notes/implemented/process/2026-12-10-regional-fields-migration.md) |
| Method-by-method upgrade guide | [Format](notes/implemented/process/2026-12-07-migration-details-only.md) |
| Python upgrade overview by method | [Format](notes/implemented/process/2026-12-07-migration-method-index.md) |
| All changes in the Python upgrade overview | [Decision](notes/implemented/process/2026-12-07-complete-migration-overview.md) |
| Method and parameter audit of the Python upgrade guide | [Decision](notes/implemented/process/2026-12-07-upgrade-field-audit.md) |
| Breaking changes in the Python upgrade table | [Formatting decision](notes/implemented/process/2026-12-07-upgrade-compatibility-emphasis.md) |
| Optional control receipt values and method return fields | [Decision](notes/implemented/feature/2026-12-07-control-receipts-and-method-returns.md) |
| Per-field input and output lists in the migration table | [Decision](notes/implemented/process/2026-12-07-migration-parameter-lists.md) |
| December SDK user guide by method, argument and result | [Decision](notes/implemented/process/2026-12-07-public-method-guide-target.md) |
| Release-branch guides, distribution license and migration | [Decision](notes/implemented/process/2026-12-07-release-usage-review.md) |
| Preview-to-0.0.1 compatibility table final review | [Decision](notes/implemented/feature/2026-12-10-compat-final-review.md) |
| Release-branch user guides and migration by Python method | [Decision](notes/implemented/process/2026-12-07-public-method-guide-release.md) |
| Single-table migration guide for SDK callers | [Decision](notes/implemented/process/2026-12-07-upgrade-single-table.md) |
| Public Python fields, accepted values and return shapes when upgrading | [Decision](notes/implemented/process/2026-12-07-migration-field-review.md) |
| Python input and output differences in the migration table | [Decision](notes/implemented/process/2026-12-07-migration-input-output.md) |
| Regional Sandbox data binding, user guides and readiness | [Decision](notes/implemented/feature/2026-12-07-gen2-candidate-connection.md) |
| Decode created resource representations and clarify snapshot eligibility | [Decision](notes/implemented/feature/2026-12-07-created-resource-receipts.md) |
| Second-generation templates, snapshot eligibility, pause receipts and terminal checks | [Decision](notes/implemented/process/2026-12-07-generation-two-migration.md) |
| Migrate from the tested preview to the December control API | [Decision](notes/implemented/process/2026-12-05-preview-migration-retest.md) |
| Remove legacy branches from the December control client | [Decision](notes/implemented/process/2026-12-07-december-control-cleanup.md) |
| Clarify migration outcomes and repair the installed-wheel envd probe | [Decision](notes/implemented/process/2026-12-07-migration-harness-cleanup.md) |
| Identify the installed 0.0.1 source and the aligned preview | [Decision](notes/implemented/process/2026-12-05-migration-source-selection.md) |
| Verify shared public names and preview migration | [Decision](notes/implemented/feature/2026-12-05-canonical-migration.md) |
| Native POP scope for the five service-management tasks | [Decision](notes/implemented/feature/2026-12-05-native-pop-scope.md) |
| Identify the target build used by the migration guide and check native POP resource ownership | [Decision](notes/implemented/process/2026-12-04-target-migration-directory.md) |
| Scope, version branches, public sandbox types and field ownership | [Implementation decision](notes/implemented/feature/2026-12-02-python-sdk.md) |
| 当前兼容服务的 Team 凭据与版本迁移 | [设计决定](notes/implemented/feature/2026-12-02-preview-team-credentials.md) |
| 2026-12-15 control API and migration from preview | [Decision](notes/implemented/feature/2026-12-04-target-control.md) |
| Write the migration guide from the Python caller’s perspective | [Decision](notes/implemented/process/2026-12-07-python-migration-differences.md) |
| Development workflow and checks | [Definition of done](definition-of-done.md), [contribution guide](../CONTRIBUTING.md) |
| Public documentation, source installation and first read-only cloud call | [Decision](notes/implemented/process/2026-12-02-public-documentation.md) |
| Layout and contract inputs | [Repository map](repository-layout.md), [specification sources](../specs/README.md) |

Record scoped decisions under `notes/`. Report check summaries in the pull request. Retain detailed results outside the checkout or as CI artifacts.

The design workspace retains the existing `research/README.md` index, immutable source snapshots and historical decisions. Previous records describe the named revisions only. Load a relevant original when changing an API mapping. The SDK wheel contains the reviewed runtime contracts and uses no research files at runtime.

- [Required target quota usage receipts](notes/implemented/feature/2026-12-11-quota-update-receipt.md)
- [Same-version public API and user guide contracts](notes/implemented/feature/2026-12-11-same-version-user-guides.md)
