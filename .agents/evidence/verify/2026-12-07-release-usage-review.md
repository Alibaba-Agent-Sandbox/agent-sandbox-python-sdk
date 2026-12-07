# Release-branch usage and distribution checks

Baseline `35e9d149da`. The branch contains an earlier 0.0.1 implementation. The December candidate is tracked separately by [PR 19](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/pull/19).

| Check | Result |
| --- | --- |
| Independent locked installs outside the checkout | 192 tests passed on CPython 3.10.20 and 192 on 3.12.15. |
| Built wheel SHA-256 | `9f7c9c4db195c01429113f9ea38b3fe1248cda285bccbceb4c3312092881910a`. Wheel and sdist include the Apache-2.0 text. Wheel metadata declares the SPDX expression. The sdist contains the original QR image. |
| Public usage | The Chinese and English quick starts cover creation, explicitly binding the confirmed instance connection for this implementation, command execution and teardown. Ten Python snippets compiled. The common polling snippet handled running, transitional, terminated, 404, and other failures in local checks. |
| Migration example using the preview wheel | Hangzhou gen2 created a private sandbox with template ID, env vars and metadata. The exact updated example printed `Sandbox True`; an independent query after its own cleanup returned 404. |
| Documents | The two migration copies match. The early branch's [envd route mapping](2026-12-07-early-release-envd-route-reference.md) preserves the previous engineering reference. |

No cloud success for the December control API is claimed. A later candidate accepting a version reported by the instance does not add that implementation to this early branch.
