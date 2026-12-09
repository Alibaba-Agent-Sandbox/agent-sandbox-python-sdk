# Template method index, size inputs and partial writes

Python preview base `45e1c75`. The runtime and its public signatures are unchanged. Two independent review rounds checked the Python/Go methods, pagination, request fields, cloud permissions and failure paths. The two-column index has seven rows, one for each existing diagram. All seven Mermaid blocks match the original byte for byte.

## Parameters and permissions

The current POP metadata for `CreateTemplateRuntimeConfig` declares `cpu` and `memorySize` without required flags or numeric defaults. The examples `2` and `2048` are not defaults. For `CreateTemplate`, `ListTemplates`, `GetTemplate`, `UpdateTemplate` and `DeleteTemplate`, each entry in `ram.ramActions` lists the corresponding action, the sole resource ARN `*` and an empty action-specific condition list. This finding describes the supported RAM resource syntax. [Official Sandbox 2026-08-20 metadata](https://api.aliyun.com/meta/v1/products/Sandbox/versions/2026-08-20/api-docs.json)

## Executed checks

Python 3.12 with the locked dependencies ran `python -m pytest -q`. 524 tests passed and two opt-in cloud tests were skipped. The following request captures used the synchronous and asynchronous public clients with the repository's local POP transport fixture. Each row produced exactly one `CreateTemplate` in both modes.

| Sizing input | Size fields in the outgoing runtime configuration |
| --- | --- |
| Only CPU | `{"cpu": 2}` |
| Only memory | `{"memorySize": 2048}` |
| Neither | No CPU or memory field |
| Both with an empty extra-size array | `{"cpu": 2, "memorySize": 2048}` |

The first three calls performed no template reads. An injected HTTP 400 with service code `BadSize` propagated after one request. These local captures establish serialization and call counts. There was no new hosted-service test of any omitted-field configuration.

On three templates with initial disk size 4096, the local service rejected the third update to 7168 and the second update during an explicit restore to 4096. Both Python clients reported the following values. Each vector is in template order.

| Call | Per-template outcome | Values read back from the fixture |
| --- | --- | --- |
| Update to 7168 | `[done, done, failed]` | `[7168, 7168, 4096]` |
| Restore to 4096 | `[done, failed, pending]` | `[4096, 7168, 4096]` |

The [earlier Hangzhou run](2026-12-09-preview-template-profiles.md) independently observed four accepted IDs followed by one failed build, and a list that temporarily omitted accepted IDs. RAM revocation and the two failed writes above were not induced on the hosted service.

`python scripts/check_docs.py`, `python scripts/generate_control_sdk.py --check` and `git diff --check` passed. The separate historical research pack was absent from the checkout, as reported by the documentation checker. [Go verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-go-sdk/blob/main/.agents/evidence/verify/2026-12-09-template-size-fields.md)
