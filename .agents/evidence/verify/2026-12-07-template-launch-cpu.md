# Review of CPU selection at sandbox launch

Reviewed the [design](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/841a75c93722a5ee6a354e0e844be893ce040a42/design/多规格模板与批量操作设计.md) against preview base `ab68214`, the versioned control projection, and the supplied original with SHA-256 `975a5c6fc57a4cb2681defcb11b06ea3768c1d6189b1ac3184aa0f51dd9cd170`.

| Check | Observed result |
| --- | --- |
| Request definitions | The original and projection put CPU and memory in the ordinary template runtime configuration. CPU has a minimum of 1 and an integral step. Memory has a positive int32 representation in MB. The sandbox create schema has four sources, has no CPU or memory field, and disallows extra properties. The sync and async SDK stubs and preview request adapter also have no CPU input. |
| User examples | Python AST parsing verified one template create call without hardware parameters, one sandbox create call with the returned template ID and CPU 4, and cleanup of that sandbox. The default table contains 2/4096, 4/8192 and 8/16384. The optional JSON example parses with distinct CPU keys. |
| First review | Independent reviews checked template and instance cardinality, native contract fields, custom defaults, legacy snapshots and permission requirements for resolving physical templates. A known-ID Team Key caller must keep its original omitted-CPU path. |
| Second review | Both reviewers identified an identity gap in non-default launches. The design now covers confirming the public template ID from a different client after create, list, detail and reconnect. It distinguishes this check from a raw template alias and records the existing preview instance filter limitation. |
| Documentation | `python scripts/check_docs.py`, a separate Python contract and example audit, and `git diff --check` passed. |

This is a proposal. No SDK runtime, installed package or cloud resource was changed or tested. The previous [design review](2026-12-07-multi-profile-templates.md) describes its original revision. The new acceptance cases require a future implementation, durable identity resolution and actual launches for each size.
