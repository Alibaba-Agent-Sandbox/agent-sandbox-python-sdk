# 0.0.1-preview installed wheel, Hangzhou second-generation service

Tested on December 7, 2026. The wheel used in all current-package rows is `agent_sandbox_python_sdk-0.0.1rc0-py3-none-any.whl`, SHA-256 `878561c019678f3591a0e336dd9dc211e7070be6a1da9b47ee1e154779d5d0e0`. It contains the SDK from `main@b8201b5` and the revised README. The method handbooks and engineering evidence are outside the package. The local regression suite ran outside the source checkout against the installed wheel with the December source file available. Python 3.10 and 3.12 each passed 486 tests.

## Actual calls

| Scope | Synchronous | Asynchronous |
| --- | --- | --- |
| Controls applicable to second-generation resources | 41/42 successful | 41/42 successful |
| Data methods, Hangzhou client via public HTTPS | 25/25 | 25/25 |
| Applicable remote handle methods, Hangzhou | 8/8 | 7/7 |
| Data methods, workstation using one client | 4/25 | 5/25 |
| Data methods, workstation successes across shared client and individual-process retry | 15/25 | 14/25 |
| Applicable remote handle methods, workstation successes across these two runs | 4/8 | 3/7 |

The two locations used the same live second-generation instance, token and envd 0.6.1. The regional process checked its 24 SDK files against the installed wheel and used the locked runtime dependencies. The workstation's shared-client results retain the original failed steps. Some scenarios stopped in setup or cleanup. These counts describe complete scenarios. A successful connection or an intermediate PID does not establish a working interactive terminal.

The retained [92 method records](2026-12-07-preview-release-readiness.json) cover 46 cloud controls, 25 data methods and 21 returned-object or helper methods. They identify the test environment, observed returns and failures. Both modes read real pages. Eleven local method examples produced the exact documented output. The four first-generation TemplateCache methods have historical positive results. This second-generation run observed an empty list and a missing cache, without creating a first-generation cache.

## Remaining release checks

- `Sandbox.allocate_l4_endpoint` on the ordinary instance returned `CloudApiError` with status 503 both times. The independent L4 probe and the lifecycle matrix's skipped private-endpoint scenario are recorded separately. Earlier explicit ingress VPC creation in this account was refused. A successful allocation plus TCP send and receive still requires an enabled account. [Ingress and egress observations](2026-12-07-preview-vpc-l4.md)
- The workstation PTY example raised `TimeoutException`. Other command, file-watch and handle scenarios also lack consistent workstation results. The cause remains undetermined. [Workstation streaming issue](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/30)
- Ordinary generation-two templates passed CRUD. Layer creation was refused on this account. Options requiring a newer envd have no positive 0.6.1 sample. [Earlier scoped checks](2026-12-07-gen2-sdk-review.md)

The current package does not meet the requested all-method production acceptance. [Open acceptance issue](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/5)

## Documentation and resource checks

- The README ran end to end and printed `Hello from the sandbox!`. The file-transfer and async batch examples verified returned bytes. The resource inventory and the async team-list script ran. See the JSON for success and failure of the examples individually.
- The new team example created an owned Team with description `每日报表`, updated the description to `每周报表` and read back the new value. The new instance example printed its own ID and returned template reference. The filtered OSS volume example returned `[{'name': '<volume-name>', 'storage_class': 'OSS'}]`. Deletion returned `{'code': '200', 'message': 'success'}` when projecting the two business fields. Only identifiers are redacted in these outputs.
- Captured controls include ordinary template CRUD, Team Key creation, rotation, disable and deletion, quota updates, volume CRUD, a warm pool with one ready instance, and a snapshot used to recover the exact file bytes in a new instance. Tests used owned resources. Both temporary OSS buckets were removed. The shared data sandbox returned 204 on deletion and 404 on a fresh detail request. The new documentation Team, sandbox and volume were checked independently after deletion.
- The public reference contains one section for each method. The documented keyword sets were compared with 170 applicable installed Python signatures. Sync/async-only differences were checked separately. The Markdown examples compile. The 11 local snippets reproduce their printed output.
- Three independent reviews first compared installed behavior, documentation usability and version differences. The second pass challenged assumed cloud success, permissions, missing fields, pagination, async examples, and environment-specific failures. No package was uploaded during verification.
