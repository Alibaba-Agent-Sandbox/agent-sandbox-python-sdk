# POP request parameter review for Python 0.0.1

The supplied `openapi (3).json` identifies POP `2026-12-15`. Its SHA-256 is `975a5c6fc57a4cb2681defcb11b06ea3768c1d6189b1ac3184aa0f51dd9cd170`. This review began at `3db2824` on [PR #19](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/pull/19). The verified updated wheel has SHA-256 `9a7c288d0a3888cbc05461c23fe91ea657140d512a73f9bbed6671c812b71015`.

## Results

| Check | Result |
| --- | --- |
| Public operations and signatures | The original contains 57 actions. Exactly 51 appear in both the sync and async clients. The other six set `x-sandbox-sdk-expose` to false. |
| Declared business input | All 206 action/field combinations match the original Python-to-wire mapping. There are 69 path, 42 query and 95 JSON fields. The source declares no operation-specific business request header. There are 78 unconditionally required fields (69 path and nine JSON). Conditional combinations still apply. |
| Type declarations | Checked 412 sync/async top-level annotations against the recursively resolved source types, including required TypedDict keys, arrays, maps, enums and null. The installed type stub also matches the 102 class entry points and the 12 additional bound Sandbox forms. The latter supply their handle's Team and Sandbox IDs. |
| Nested inputs | Read the original source independently of the SDK generator. Compared the input validators for the 102 path/query objects, 20 request bodies and 66 referenced schema components. Four source prose/schema exceptions are detailed below. All 427 per-action leaf/enum/null/map probes produced the expected encoded field or literal map key. These probes examine the encoder. |
| Actual request serialization | All 51 operations in both modes sent the expected HTTP method, route, location, signed action/version, sample JSON body and query to a local HTTP listener. Additional checks compared 20 compound requests and verified that 12 invalid inputs across sync and async issued no HTTP call. |
| Public reference | Read the 51 method sections separately. All 206 top-level rows agree with raw wire names, Python names and parameter locations. Four inline rows document the per-item Template and Snapshot tag filters. |
| Installed-wheel tests | From outside the checkout, Python 3.10.20 and 3.12.13 each passed 274 tests, using the original source for the contract comparisons. Python 3.12 generated 357 upstream Alibaba Cloud timestamp deprecation warnings. |
| Real service | On 2026-12-04 the same RAM identity and Hangzhou endpoint returned HTTP 200 with Teams for the August ListTeams action. For December, all ten list methods plus Team and Quota detail returned HTTP 400 `InvalidVersion`, in both sync and async. Real Python error tuple `('CloudApiError', 400, 'InvalidVersion')`. No writes were attempted. Positive target control acceptance remains open in [issue #5](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/5). |

### Contract distinctions

- The four source descriptions authorizing JSON null are `CreateApiKey.allowedVpcs` and `UpdateApiKey.ipWhitelist`, `ipBlacklist`, `allowedVpcs`. The schema omits `nullable: true` for each. The SDK accepts `None`, retains absent vs explicit null, and preserves an explicit empty array. For an update, `empty_body=True` sends an actual `{}`. Omitting all update fields leaves the entity absent.
- `request_timeout` and `api_headers` are SDK options. `empty_body` is an additional option only on ApiKey.update. Template.create accepts a local template recipe for `build_config` and sends the typed POP fields. The UpdateApiKey prose mentions `permissionPolicy`, `expectedPolicyVersion` and the earlier name `vpcBindings`. The body schema defines `allowedVpcs` and has no named policy/version input. There is no SDK policy update alias.
- `state` uses repeated keys on ListSandboxes. Its empty list emits no entries. The three resource tag filters use a single JSON query value. Sandbox tag entries require the fields declared by Tag. Template and Snapshot tag entries use their own inline shapes with optional tagKey and tagValue.
- `GetMetricData`, `GetResourceUsage`, `ChangeResourceGroup`, `ListTagResources`, `TagResources` and `UntagResources` have the explicit exposure exclusion.

### Counterexamples and corrections

- The previous release candidate sent `maxResults=1.0`, accepted out-of-range integer formats and sent malformed snapshot UUIDs. Input validation now checks signed widths, Python integer inputs, finite float32 range, canonical hyphenated UUIDs (including uppercase) and absolute URIs at their specific declared fields. Mixed-case TCP is passed through. URI tests include URNs, custom callback schemes and a trailing newline. Other identifying strings such as `client_token` keep their declared string contract. [OpenAPI float format](https://spec.openapis.org/registry/format/float)
- The public methods now check timeouts supplied together, OAuth pairs and exclusions, certificate/key pairing, clearly reserved Sandbox metadata keys, duplicate mount directories, L4 protocol, quota clear/rate values, and Template build argument/value and command byte constraints. SDK tests retain valid zeroes, empty strings where allowed, nulls and omitted inputs. They verify the submitted value is preserved.
- The reference now includes nullable referenced VPC updates, integral vCPU units, branch-specific requirements for regular and Layer templates, inline resource tag keys and build instruction arguments. Resource state, ownership, existing mounts, account-specific restrictions, full reserved-key lists, certificate usability and FC-normalized build-step size still depend on the cloud service. [User reference](../../../docs/control.md)

The installed candidate produced the following request results at a signed loopback listener. The listener used synthetic resource IDs.

| Python input | Observed result |
| --- | --- |
| `client.Team.list(max_results=1.0).next_items()` | `ValueError: ListTeams: query $.maxResults violates type`, zero requests |
| `client.ApiKey.update("id", team_id="t")` | No HTTP entity or content type |
| `client.ApiKey.update("id", team_id="t", empty_body=True)` | JSON `{}` |
| `client.ApiKey.update("id", team_id="t", allowed_vpcs=None)` | JSON `{"allowedVpcs":null}` |
| `client.Sandbox.allocate_l4_endpoint("sid", team_id="t", internal_port=80, protocol="tCp")` | JSON `{"internalPort":80,"protocol":"tCp"}` |

## Per-operation field inventory

An asterisk denotes an unconditionally required field. Optional groups can impose further conditions. The inventory counts the common top-level fields of alternative request bodies once per action. Each row was checked for both modes.

| Python resource method | POP action | Path | Query | JSON body |
| --- | --- | --- | --- | --- |
| `ApiKey.create` | `CreateApiKey` | `teamId*` | — | `name`, `expireTime`, `ipWhitelist`, `ipBlacklist`, `allowedVpcs` |
| `ApiKey.delete` | `DeleteApiKey` | `teamId*`, `apiKeyId*` | — | — |
| `ApiKey.get_info` | `DescribeApiKey` | `teamId*`, `apiKeyId*` | — | — |
| `ApiKey.list` | `ListApiKeys` | `teamId*` | `name`, `status`, `maxResults`, `nextToken`, `resourceGroupId`, `userId` | — |
| `ApiKey.reset` | `ResetApiKey` | `teamId*`, `apiKeyId*` | — | — |
| `ApiKey.update` | `UpdateApiKey` | `teamId*`, `apiKeyId*` | — | `name`, `status`, `expireTime`, `ipWhitelist`, `ipBlacklist`, `allowedVpcs` |
| `CustomDomain.create` | `CreateCustomDomain` | — | — | `domain`, `description`, `certConfig`, `tlsConfig` |
| `CustomDomain.delete` | `DeleteCustomDomain` | `domain*` | — | — |
| `CustomDomain.get_info` | `GetCustomDomain` | `domain*` | — | — |
| `CustomDomain.list` | `ListCustomDomains` | — | `maxResults`, `nextToken` | — |
| `CustomDomain.update` | `UpdateCustomDomain` | `domain*` | — | `description`, `certConfig`, `tlsConfig` |
| `Quota.delete` | `DeleteTeamQuota` | `teamId*` | — | — |
| `Quota.get_info` | `GetTeamQuota` | `teamId*` | — | — |
| `Quota.list` | `ListQuota` | — | `maxResults`, `nextToken` | — |
| `Quota.update` | `UpdateTeamQuota` | `teamId*` | — | `cpu`, `memorySize`, `instanceCount`, `scalingCpuPerMinute`, `createSnapshotConcurrency`, `pauseConcurrency`, `resumeConcurrency`, `createSandboxConcurrency` |
| `Sandbox.allocate_l4_endpoint` | `AllocateSandboxL4Endpoint` | `teamId*`, `sandboxId*` | — | `internalPort*`, `protocol` |
| `Sandbox.connect` | `ConnectSandbox` | `teamId*`, `sandboxId*` | — | `timeout`, `memory` |
| `Sandbox.create` | `CreateSandbox` | `teamId*` | — | `clientToken`, `templateId`, `templateName`, `snapshotId`, `snapshotName`, `timeout`, `onTimeout`, `autoResume`, `idleTimeout`, `pausedRetention`, `metadata`, `envVars`, `resourceTags`, `network`, `iam`, `ingressVpcConfig`, `egressVpcConfig`, `volumeMounts`, `sandboxId`, `layerTemplateMounts` |
| `Sandbox.get_info` | `GetSandbox` | `teamId*`, `sandboxId*` | — | — |
| `Sandbox.kill` | `DeleteSandbox` | `teamId*`, `sandboxId*` | — | — |
| `Sandbox.list` | `ListSandboxes` | `teamId*` | `nextToken`, `templateId`, `maxResults`, `state`, `resourceTags` | — |
| `Sandbox.pause` | `PauseSandbox` | `teamId*`, `sandboxId*` | — | `memory` |
| `Sandbox.update` | `UpdateSandbox` | `teamId*`, `sandboxId*` | — | `timeout`, `idleTimeout`, `network`, `volumeMounts` |
| `Snapshot.create` | `CreateSnapshot` | `teamId*` | — | `clientToken`, `sandboxId*`, `snapshotRetention`, `name`, `resourceTags` |
| `Snapshot.delete` | `DeleteSnapshot` | `teamId*`, `snapshotId*` | — | — |
| `Snapshot.get_info` | `GetSnapshot` | `teamId*`, `snapshotId*` | — | — |
| `Snapshot.list` | `ListSnapshots` | `teamId*` | `sandboxId`, `name`, `resourceGroupId`, `maxResults`, `nextToken`, `resourceTags` | — |
| `Team.create` | `CreateTeam` | — | — | `name`, `description`, `resourceGroupId`, `qos` |
| `Team.delete` | `DeleteTeam` | `teamId*` | — | — |
| `Team.get_info` | `GetTeam` | `teamId*` | — | — |
| `Team.list` | `ListTeams` | — | `name`, `resourceGroupId`, `maxResults`, `nextToken`, `qos` | — |
| `Team.update` | `UpdateTeam` | `teamId*` | — | `description`, `name`, `resourceGroupId`, `qos` |
| `Template.create` | `CreateTemplate` | `teamId*` | — | `clientToken`, `name*`, `runtimeConfig`, `buildConfig*`, `resourceTags`, `templateType`, `qos` |
| `Template.delete` | `DeleteTemplate` | `teamId*`, `templateId*` | — | — |
| `Template.get_info` | `GetTemplate` | `teamId*`, `templateId*` | — | — |
| `Template.list` | `ListTemplates` | `teamId*` | `maxResults`, `nextToken`, `resourceTags` | — |
| `Template.update` | `UpdateTemplate` | `teamId*`, `templateId*` | — | `runtimeConfig`, `buildConfig`, `qos` |
| `TemplateCache.create` | `CreateTemplateCache` | `teamId*` | — | `templateId*` |
| `TemplateCache.delete` | `DeleteTemplateCache` | `templateId*`, `teamId*` | — | — |
| `TemplateCache.get_info` | `DescribeTemplateCache` | `templateId*`, `teamId*` | — | — |
| `TemplateCache.list` | `ListTemplateCache` | `teamId*` | `templateId`, `status`, `maxResults`, `nextToken` | — |
| `Volume.create` | `CreateVolume` | `teamId*` | — | `name*`, `ossVolumeConfig`, `role`, `vpcConfig`, `agenticBucketVolumeConfig`, `juiceFsVolumeConfig`, `agenticFsVolumeConfig` |
| `Volume.delete` | `DeleteVolume` | `teamId*`, `volumeId*` | — | — |
| `Volume.get_info` | `GetVolume` | `teamId*`, `volumeId*` | — | — |
| `Volume.list` | `ListVolumes` | `teamId*` | `name`, `status`, `resourceGroupId`, `userId`, `maxResults`, `nextToken`, `storageClass` | — |
| `Volume.update` | `UpdateVolume` | `teamId*`, `volumeId*` | — | `ossVolumeConfig`, `role`, `vpcConfig`, `agenticBucketVolumeConfig`, `juiceFsVolumeConfig`, `agenticFsVolumeConfig` |
| `WarmPool.create` | `CreateWarmPool` | `teamId*` | — | `templateId*`, `capacityPolicy*` |
| `WarmPool.delete` | `DeleteWarmPool` | `teamId*`, `templateId*` | — | — |
| `WarmPool.get_info` | `DescribeWarmPool` | `teamId*`, `templateId*` | — | — |
| `WarmPool.list` | `ListWarmPools` | `teamId*` | `maxResults`, `nextToken` | — |
| `WarmPool.update` | `UpdateWarmPool` | `teamId*`, `templateId*` | — | `capacityPolicy*` |

## Reproduce the contract comparison

Install the built wheel with its locked dependencies in a separate virtual environment. Run these checks with that interpreter. The final pytest command works outside the repository with an absolute path to the tests.

```sh
python scripts/project_control_contract.py --check "/path/to/openapi (3).json"
python scripts/generate_control_sdk.py --check
python scripts/check_docs.py
SDK_TEST_OPENAPI="/path/to/openapi (3).json" python -I -m pytest -q /path/to/agent-sandbox-python-sdk/tests
```

The source projection and generated package files reproduced. Building the wheel from the source distribution reproduced the wheel digest above. The installed Python consumer type check passed with mypy 1.20.2. The documentation check passed with 36 Markdown files and 76 local links/anchors. Its optional historical design-pack comparison was skipped in this checkout.
