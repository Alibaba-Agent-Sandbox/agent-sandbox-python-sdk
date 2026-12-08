# CPU and memory at sandbox creation

Design review against preview `bbe4da0` and the supplied December OpenAPI with SHA-256 `975a5c6fc57a4cb2681defcb11b06ea3768c1d6189b1ac3184aa0f51dd9cd170`. [Reviewed proposal](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/754b54cae0c5624b78b1fc67d163cdd00635c4ba/design/多规格模板与批量操作设计.md)

| Check | Result |
| --- | --- |
| Request and response fields | Compared the original and versioned projection with Python. `CreateSandboxRequest` excludes `cpu` and `memorySize` and disallows extra properties. Both fields exist on template runtime configuration and are optional on the instance and connection responses. The two public launch stubs and preview adapter have no launch sizing arguments. |
| Examples | Compiled the three Python blocks, including the asynchronous example, without executing service calls. The template example omits hardware. The sync and async launches pass 4 vCPU and 8192 MB and include cleanup. Parsed the default table and custom JSON. Both 4/8192 and 4/12288 match CPU 4. Both 4/8192 and 8/8192 match 8192 MB. CPU 8 alone and 12288 MB alone each match one pair. The pair 8/12288 is absent. |
| Two review rounds | Independent contract and caller reviews identified CPU-only matching, naming and snapshot checks in the previous draft. Cross-review of the revision caught an unnecessary lookup implied for a Team Key caller using a known template ID and a naming example that applied the suffix to the default template. Both examples now agree with the selection and ownership rules. |
| Repository checks | `python scripts/check_docs.py`, `python scripts/generate_control_sdk.py --check` and `git diff --check` exited 0. The docs checker skipped the optional upstream research-pack regeneration in the standalone checkout. The supplied OpenAPI was compared directly in the request and response check above. |

The checks cover the proposal and its consistency with the existing SDK. Installed-SDK and cloud tests of the proposed inputs require an implementation. No cloud resources were created.
