# Direct preview inputs and outputs

The [method guide](../../../docs/preview-methods.md) pairs concrete Python inputs with output from the same invocation. The [capture](2026-12-04-preview-method-io.json) lists all 93 method names in guide order. Actual strings, numbers, native representations and container contents come from the returned objects. Some examples print selected public fields. Instance, Team, key, request and bucket identifiers, bearer signatures and object memory addresses are redacted before persistence.

## Tested artifacts

The service examples used the installed preview wheel based on SDK sources at `0a1e1e10cf21701b6f8f841e6c5bf53780760382`. Its SHA-256 is `17710c2ee086680861d2ec40fefa52990441870dcb78f1e229e41f78b2d606ce`. Dependencies were installed from `uv.lock` with E2B 2.51.0. The workstation used CPython 3.12.15. The same-region worker installed the same wheel with its locked dependencies and ran inside the private test instance using its own envd token and the regional HTTPS address.

The README change produced wheel SHA-256 `c48647d48f6ed99d5412a959ab0251b7b274b17153dfbc145dd989e04b93b626`. Compared as ZIP files, all 20 SDK package files are byte-identical. Only distribution METADATA and RECORD changed. On the rebuilt wheel all eight control list methods and ApiKey.get_info reached Hangzhou and returned HTTP 200 in both modes. Some list pages were empty. The Sandbox.list example in the guide is the two-item result from this rebuilt wheel. The first check called Quota.list with unsupported keywords and raised Python TypeError before sending the request. Repeating it with max_results returned HTTP 200.

## Method outcomes

| Group | Captured by the method examples |
| --- | --- |
| Control, 46 entries | 36 successful service invocations, including all 27 Team, Quota, Volume, Snapshot, TemplateCache and WarmPool methods, seven Sandbox methods and both ApiKey reads. The guide's new control examples use synchronous calls. The six unsupported Template/L4 operations raised the recorded exception in both modes. Template.list raised when reading the first page. Four long-lived Key writes have no successful service response. |
| E2B, 25 entries | Executed all public methods with a real private base instance on envd 0.5.2. The capture includes the actual arguments of an owned background process, complete native file entries, signed addresses with secret signatures removed, and PTY callback bytes. URL and hostname construction runs locally against the actual connection. |
| Handles, pagination and local helpers, 22 entries | The same regional run captured nine applicable handle/stream operations, including asynchronous stream close. The Team paginator produced rows in sync and async modes. Eleven native conversion, recipe and file methods ran with real local values. CurrentSandboxConnection.from_response processed a real gen2 control response with its instance token kept in memory. |
| Outstanding | ApiKey.create, update, reset and delete require separate authorization for a long-lived credential in a new disposable Team. Opt-in first key issuance is a separate scenario under the same authorization. No Key mutation was issued in this run. |

A second-generation instance on the team-visible python-hello-gen2 template returned envd 0.6.1. Its own metadata was matched before changes. Pause returned 204, the detail reached paused, reconnect returned the same bound instance, and its original file was read back. After the separate snapshot exercise, deletion returned 204 and an independent detail request returned 404.

A dedicated Team, its zero quota, an OSS-backed volume, a sandbox snapshot, a template cache, a warm pool and their temporary fixture resources were reconciled and removed. Volume and snapshot creation returned 201. The warm pool update echoed a minimum of 1. Independent polling reached one ready sandbox. Removal returned 202. An uncertain fixture template delete was reconciled by re-reading its identity; its final detail and filtered list confirmed absence. The two private base instances used for data capture were each deleted with 204 followed by an independent 404. A different reviewer re-queried the owned control fixture identities and recorded the results in the capture.

The workstation initially captured complete outputs for 21 of 33 entered data/handle scenarios. Failures included a command-list timeout and dependent scenarios for which setup did not obtain a handle. An online dependency setup did not produce a regional result. Installing local wheel files on the second instance produced all 34 data/handle outputs through real regional TLS, including the command list and PTY. The successful run does not establish that the workstation path is reliable. Older envd limitations, including repeated make_dir on 0.5.2 and higher-version file options, are in the guide. The new samples are one concrete input per method. They do not exercise every optional field, envd version or calling mode.

## Key probe and group QR

- The opt-in tests/live/team_keys.py records selected fields as each write returns. The subsequent credential use, rotation, revocation and cleanup checks remain independent. Its serializer was exercised on an actual read of an existing Key and four local redaction regressions. Running the live script without its confirmation argument exited 2 before creating a report. These checks exercise reporting and do not validate a cloud write.
- Retrieved the original JPEG and compared its bytes with the repository copy. It is 436 × 434, 110,276 bytes, SHA-256 `e7951550c99f07e60366801911577ecc29ff81966a7a36a172a10bca39573b39`. ZXing decoded the same qr.dingtalk.com invitation as both READMEs. The group number is 213605001586. The prior upload hostname only served the image.

## Verification and review

- The 93 headings match the previous inventory. Each input compiles, including top-level await for the asynchronous example. The output blocks compare exactly with 83 captured successful outputs and six actual exception messages. The four pending methods have no success output. A literal-value check found no configured cloud or GitHub credentials in the guide or capture.
- Three reviewers independently handled cloud controls, data and handles, and local methods/documentation. Cross-checks compared inputs, output projection and omission semantics, QR decoding, workstation failures and fixture cleanup. Corrections included retaining the worksite/region difference, identifying an omitted expiry as UNSET, documenting the inputs of connection conversion, and showing the public recipe representation without accessing its private configuration.
- `uv sync --locked --group dev --no-install-project`, `uv build --wheel` and installation of the wheel via `uv pip install --no-deps` succeeded. From outside the checkout, CPython 3.12.15 ran `python -I -m pytest -p no:cacheprovider -q <worktree>/tests`: 277 passed. These are local regression tests.
- `python scripts/check_docs.py` and `git diff --check` passed in the standalone worktree. Regeneration from the optional historical research input pack was skipped there.

[Open production acceptance](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/5)
