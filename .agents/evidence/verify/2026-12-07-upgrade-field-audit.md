# Python migration guide: per-parameter audit

## Compared sources

- Preview [2ac839c](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/tree/2ac839ca1e9d3ae81b4cdbfc0d8b3da42141872c) and December implementation [96cb684](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/tree/96cb68461708576cf4da9981f64feb9ebdddcf49). Release-document base [5034ec1](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/tree/5034ec14c36cdee5f4cb1310e57bf410b74a65e1). The implementation under review is tracked by [PR 19](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/pull/19).
- Supplied `openapi (3).json` SHA-256 `975a5c6fc57a4cb2681defcb11b06ea3768c1d6189b1ac3184aa0f51dd9cd170`. Reviewed the raw descriptions, location, schema, required/nullable flags and service-dependent clauses. Consulted the pinned August native metadata, the preview response adapters, the fixed E2B dependency and the [previous preview receipt observations](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/2ac839ca1e9d3ae81b4cdbfc0d8b3da42141872c/.agents/evidence/verify/2026-12-07-control-receipts-and-method-returns.md).
- Built both wheels with `uv build --wheel` and installed them in separate CPython 3.12.15 environments with the locked dependencies. SHA-256 for this run: preview `5a7f02148a7f80938b3a9e58a7cbf3181f5371dedd3b00d586e24a9ed247ce12`, December `77b237e430c208ae3198aa1404df314d6cb9a73d7db65a877828953046a47366`.

## Checks and results

- Passed `python scripts/project_control_contract.py 'openapi (3).json' --check` and `python scripts/generate_control_sdk.py --check` against both reviewed implementations. From the 57 original operations, six are explicitly excluded from the SDK and five custom-domain operations are outside this product's agreed scope. Each of the remaining 46 has a public sync and async method. Used `inspect.signature` on both installed clients and resolved the original request properties, path/query parameters and references independently. All 194 operation-relative wire fields matched the public spelling and location (66 path, 40 query, 88 JSON). All 92 resource signatures matched across the two packages.
- Traversed dataclass fields, property return annotations and nested result types from each operation. There are 1,008 method-relative result paths per package, counting a shared model once per owning path and including the envelopes used by projections and paginators. Compared declared presence/types on every path. All 184 differences have corresponding entries in the updated guide, including the four stricter type annotations for IDs already present on every successful preview call. Separately inspected adapter-enforced identities, empty/missing/null, runtime numeric types, successful business code strings, pagination and legacy extra fields, which comparisons of annotated types alone cannot establish.
- Compared the signatures and the defining method source for 46 independent data and helper methods (78 applicable sync/async implementations). No direct method or parameter change was found. The caller-visible difference in how a Sandbox acquires an envd connection belongs with its create/connect and manual constructor entries.
- Ran each wheel's full repository suite from outside the checkout, `python -I -m pytest -q -p no:cacheprovider <checkout>/tests`. Preview: 490 passed. December: 351 passed. These runs include controlled transports. No cloud call or package publication was part of this documentation audit.

## Two review rounds

Three reviewers first traced their own methods from the original inputs and both SDKs, and then cross-examined another reviewer's rows. The control surface was partitioned into eight Sandbox operations plus the two constructors, 16 Template/Team/ApiKey operations, and 22 quota, snapshot, volume, cache and warm-pool operations.

| Point tested | Observed result or applicable contract |
| --- | --- |
| Manual vs managed Sandbox | In both wheels the manual sync/async constructor requires `envd_version`. None of the sync/async create/connect signatures accepts that keyword. With a valid connection shape but an empty domain or instance access token, the preview rejects the receipt. The December SDK can return a control handle with unavailable data operations. |
| Source, timeout and state | The four create selectors, reserved metadata, supported restore overrides, normalization and clear-vs-omit were checked independently. Invalid old restore combinations becoming submittable do not make them supported. Preview's SDK supplies five states when its list filter is absent (including terminated), and rejects an explicit empty list. December accepts the empty list. The SDK's documented defaults are distinct from the raw gateway's defaults. |
| Template | The input and output objects for ordinary and Layer templates were inspected separately. The 31 nullable update paths were tried individually; the preview rejected each reset and the December implementation accepted it for submission. Both packages accept 2 and 2.0 for a whole-valued CPU input. New-configuration receipts, nested build/runtime models, historical ID fallback and update errors were checked. A controlled older-ID response on get/update showed a preview comparison with the requested ID which the December SDK does not perform. |
| Team and API Key | Checked plan literals, returned Team identity, scope of the extra preview read, cursor binding and the exception when the permitted response omits its item array. Do not infer that a key list must contain a plaintext value. The resource expressions in the December RAM metadata can be narrower than the old wildcard for the same action. For example a GetTemplate grant can identify one template. The Volume declarations include both account/region and volume resources. |
| Quota | A configured native quota expressed in integer GB projects to positive multiples of 1024 MB in preview; `1537` MB can survive a December response. This applies to list, detail and update results. Usage from 1.5 GB can already be returned as 1536 MB in preview. Whole-valued JSON numbers such as 2.0 do not establish a new quota CPU return type. |
| Warm pool | The old write contract references the configuration model. The target explicitly references the full model with seven optional observation fields. Both installed SDKs preserved supplied values, including zero and null, and tolerated omission. An omitted raw last-page cursor in preview is distinct from the target contract's null; the paginator itself reports exhaustion in both. |
| Snapshot and Volume | The target specifies source-instance ownership and permissions for snapshot creation. Existing-gen2 preview restores and eligibility under the target contract concern different questions. Snapshot retention, server-side deduplication and expired deletion are service-dependent. Both SDKs could encode a list size of 101 in the relevant snapshot/cache calls; the old service documents a limit of 100. Verified partial Volume updates, explicit null and the structure of full VPC replacement. |
| Success results | Replay of schema-valid empty preview responses verified a potentially empty dictionary for all ten acknowledgement methods. A header request ID can be available by attribute while the dictionary is still empty. The December decoder rejected an empty acknowledgement and accepted the three populated keys for all ten. On 33 August native operations the decoder checked the business code string. On the target the success schema permits other strings. Of these, 32 operations expose a typed `code` attribute; Snapshot.list is the exception. `"Success"` was used as a controlled input to confirm parser behavior, not as an observed cloud value. |
| Open result objects | In a controlled Team detail, extra fields at the response root and team member were discarded by preview; both were available in the corresponding target `extra_fields`. Closed response schemas and the removed legacy Sandbox keys are separate cases. |

The first reviewers ran 41 Sandbox request cases, 59 Template/identity cases and 38 other resource checks per package. Cross-checks included 34 preview and 35 target Sandbox checks and 14 capacity, list-size and quota probes per package. Controlled responses and historic cloud observations remain separate from a successful December cloud integration.

## Method coverage

Each list below identifies the public business arguments checked against the original operation. Shared call settings such as `request_timeout`, `api_headers` and the optional explicit empty body were also compared through each signature. Result counts include nested members and repeated envelopes. A path can change because of runtime value restrictions even when its annotation stays the same.

| Public method | Inputs compared | Result paths inspected |
| --- | --- | ---: |
| `ApiKey.create` | `allowed_vpcs`, `expire_time`, `ip_blacklist`, `ip_whitelist`, `name`, `team_id` | 26 |
| `ApiKey.delete` | `api_key_id`, `team_id` | 3 |
| `ApiKey.get_info` | `api_key_id`, `team_id` | 26 |
| `ApiKey.list` | `max_results`, `name`, `next_token`, `resource_group_id`, `status`, `team_id`, `user_id` | 28 |
| `ApiKey.reset` | `api_key_id`, `team_id` | 26 |
| `ApiKey.update` | `allowed_vpcs`, `api_key_id`, `expire_time`, `ip_blacklist`, `ip_whitelist`, `name`, `status`, `team_id` | 26 |
| `Quota.delete` | `team_id` | 3 |
| `Quota.get_info` | `team_id` | 22 |
| `Quota.list` | `max_results`, `next_token` | 15 |
| `Quota.update` | `cpu`, `create_sandbox_concurrency`, `create_snapshot_concurrency`, `instance_count`, `memory_size`, `pause_concurrency`, `resume_concurrency`, `scaling_cpu_per_minute`, `team_id` | 22 |
| `Sandbox.allocate_l4_endpoint` | `internal_port`, `protocol`, `sandbox_id`, `team_id` | 8 |
| `Sandbox.connect` | `memory`, `sandbox_id`, `team_id`, `timeout` | 36 |
| `Sandbox.create` | `auto_resume`, `client_token`, `egress_vpc_config`, `env_vars`, `iam`, `idle_timeout`, `ingress_vpc_config`, `layer_template_mounts`, `metadata`, `network`, `on_timeout`, `paused_retention`, `resource_tags`, `sandbox_id`, `snapshot_id`, `snapshot_name`, `team_id`, `template_id`, `template_name`, `timeout`, `volume_mounts` | 36 |
| `Sandbox.get_info` | `sandbox_id`, `team_id` | 33 |
| `Sandbox.kill` | `sandbox_id`, `team_id` | 3 |
| `Sandbox.list` | `max_results`, `next_token`, `resource_tags`, `state`, `team_id`, `template_id` | 35 |
| `Sandbox.pause` | `memory`, `sandbox_id`, `team_id` | 3 |
| `Sandbox.update` | `idle_timeout`, `network`, `sandbox_id`, `team_id`, `timeout`, `volume_mounts` | 33 |
| `Snapshot.create` | `client_token`, `name`, `resource_tags`, `sandbox_id`, `snapshot_retention`, `team_id` | 20 |
| `Snapshot.delete` | `snapshot_id`, `team_id` | 3 |
| `Snapshot.get_info` | `snapshot_id`, `team_id` | 20 |
| `Snapshot.list` | `max_results`, `name`, `next_token`, `resource_group_id`, `resource_tags`, `sandbox_id`, `team_id` | 19 |
| `Team.create` | `description`, `name`, `qos`, `resource_group_id` | 14 |
| `Team.delete` | `team_id` | 3 |
| `Team.get_info` | `team_id` | 14 |
| `Team.list` | `max_results`, `name`, `next_token`, `qos`, `resource_group_id` | 17 |
| `Team.update` | `description`, `name`, `qos`, `resource_group_id`, `team_id` | 14 |
| `Template.create` | `build_config`, `client_token`, `name`, `qos`, `resource_tags`, `runtime_config`, `team_id`, `template_type` | 48 |
| `Template.delete` | `team_id`, `template_id` | 3 |
| `Template.get_info` | `team_id`, `template_id` | 48 |
| `Template.list` | `max_results`, `next_token`, `resource_tags`, `team_id` | 50 |
| `Template.update` | `build_config`, `qos`, `runtime_config`, `team_id`, `template_id` | 48 |
| `TemplateCache.create` | `team_id`, `template_id` | 13 |
| `TemplateCache.delete` | `team_id`, `template_id` | 3 |
| `TemplateCache.get_info` | `team_id`, `template_id` | 13 |
| `TemplateCache.list` | `max_results`, `next_token`, `status`, `team_id`, `template_id` | 15 |
| `Volume.create` | `agentic_bucket_volume_config`, `agentic_fs_volume_config`, `juice_fs_volume_config`, `name`, `oss_volume_config`, `role`, `team_id`, `vpc_config` | 41 |
| `Volume.delete` | `team_id`, `volume_id` | 3 |
| `Volume.get_info` | `team_id`, `volume_id` | 41 |
| `Volume.list` | `max_results`, `name`, `next_token`, `resource_group_id`, `status`, `storage_class`, `team_id`, `user_id` | 43 |
| `Volume.update` | `agentic_bucket_volume_config`, `agentic_fs_volume_config`, `juice_fs_volume_config`, `oss_volume_config`, `role`, `team_id`, `volume_id`, `vpc_config` | 41 |
| `WarmPool.create` | `capacity_policy`, `team_id`, `template_id` | 23 |
| `WarmPool.delete` | `team_id`, `template_id` | 3 |
| `WarmPool.get_info` | `team_id`, `template_id` | 23 |
| `WarmPool.list` | `max_results`, `next_token`, `team_id` | 18 |
| `WarmPool.update` | `capacity_policy`, `team_id`, `template_id` | 23 |

## Document checks

The two destination copies have SHA-256 `f45f6b7f763f139c096764a33876eba1cbe3caf7a010028e426f40d6f69b2c36`. The audit resolves 577 field entries against public inputs, nested result paths, documented attributes, or the identified legacy/error projections. Their number includes nested field items and occurrences on different methods; it is not a count of distinct API parameters.

Independent local cmark-gfm and GitHub Markdown rendering produced a two-row summary and a separate two-column detail table with 48 unique entries. 45 method cells carry 【可能不兼容变更】. The marker appears exactly when the matching details contain an emphasized clause. Merely making a present value mandatory is plain text. Checked the rendered head for the removed dated introduction. Ran `python scripts/check_docs.py` and `git diff --check` on both destination branches.

No regional operation, release availability or service acceptance is inferred from these checks. Target-only service behavior is documented against the supplied API; a regional acceptance run remains independent.
