# Public field names against the December control contract

Compared the supplied `openapi (3).json` (SHA-256 `975a5c6fc57a4cb2681defcb11b06ea3768c1d6189b1ac3184aa0f51dd9cd170`) with the installed candidate at `f9441b1`. The documentation update changes no package code or contract inputs.

| Comparison | Result |
| --- | --- |
| Public operations | 46 of the original 57. Six have the SDK exposure flag disabled and five custom-domain actions are native-only. All 46 have sync and async bindings. |
| Top-level business inputs | 66 path, 40 query and 88 JSON fields. Each operation/field/location is counted once. All 194 have the expected snake_case spelling. The 13 methods that take `templateId` use `template_id` (eight path, two query, three JSON). |
| Declared nested fields | 148 named fields in 46 nested input types and 391 in 68 output models matched their SDK names. `metadata`, environment variable names, rule hostnames and caller-defined headers retain their original keys. |
| Projections | The Template result's `template` is an object. Its own `templateId` is read as `result.template.template_id`. For Sandbox create/connect the corresponding path is `sb.result.sandbox.template_id`. Re-checking the three method-specific result projections confirmed access to the remaining response envelope through `api_metadata.envelope_fields`. |
| Preview comparison | The current contracts have 183 top-level input occurrences. On 19 of the 46 resource methods the two Python parameter-name sets differ, including Team and API Key name fields, pagination and path scoping. The migration guide now identifies the source of both the connection identity and capacity values and each API's units. |
| Live status check | With the same Hangzhou RAM identity, August `ListTeams` returned 200 and a JSON `requestId`. December `ListTeams` returned 400 `InvalidVersion` and JSON `RequestId`. Each SDK exposed its received request ID. The December success models in this comparison are contract checks. |

`python scripts/project_control_contract.py --check "/path/to/openapi (3).json"` reproduced the public projection and `python scripts/generate_control_sdk.py --check` reproduced all 46 methods. With `SDK_TEST_OPENAPI` pointing to that original, the installed candidate passed all 256 local tests on CPython 3.12.13 outside the checkout. `python scripts/check_docs.py` checked the maintained Markdown. [Current contract PR](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/pull/19)
