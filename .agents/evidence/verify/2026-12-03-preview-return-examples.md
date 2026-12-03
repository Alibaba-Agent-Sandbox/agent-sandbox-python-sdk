# Python returns from the installed preview wheel

The [user reference](../../../docs/preview-methods.md) covers 46 control methods, 25 E2B data methods and 22 handle, pagination or local methods. The [sanitized captures](2026-12-03-preview-return-examples.json) include a source entry per method. Captures identify object types and fields selected with public Python expressions. Identifiers, continuation tokens and private metadata values are redacted. No bearer credentials, signed URLs, account identifiers or complete headers were recorded.

## Artifact and sources

Used the preview wheel built from the code at `ee219a9f056c89a78e2a14a46faad8770ce66c00` with SHA-256 `17710c2ee086680861d2ec40fefa52990441870dcb78f1e229e41f78b2d606ce`. Installed it in an isolated CPython 3.12.15 environment with dependencies from `uv.lock`, including `e2b==2.51.0`. The working directory for the sample programs was outside the checkout.

The source map uses paths into this capture and method names in the [previous wheel run](2026-12-03-preview-method-retest.json) and its [per-method record](2026-12-03-preview-method-retest.md). Older transfer results are identified with the corresponding artifact. For prior methods that retained assertions, use only fields whose values follow from the actual call, the passing assertion and the installed method. A response to one call does not supply missing fields in a different response.

## Direct service observations in Hangzhou

| Scenario | Observed Python result and independent check |
| --- | --- |
| Sandbox.list | A synchronous `terminated` query with `max_results=1` returned a `CloudPaginator`, a one-item `list` of `CurrentSandboxInfo`, and a `CurrentSandboxPage`. Recorded state, base template, envd version, timestamps, resource sizes and continuation. The entry was an existing terminated instance. |
| Existing key and pagination | Queried the owner and status of an existing key. A known key was matched in memory. Synchronous and asynchronous Team pagination each returned a nonempty `list[TeamInfo]` with a populated `last_result`. |
| Temporary Team and zero quota | Recorded all five Team operations and all four Quota operations on one newly created Team. Body code was the string `'200'`, HTTP status the integer `200`. The detail returned separate quota and usage objects. The snapshot concurrency limit was omitted, while the corresponding usage was zero. After deletion the quota and Team detail calls returned 404 with their respective error codes. |
| Files, commands and directory watch | Created one private `base` sandbox on envd 0.5.2. Wrote and read four bytes, queried and renamed the file, listed a directory and sampled a synchronous watch. WriteInfo.type was None. The detail returned FileType.FILE and size 4. A single matching poll returned create, write and chmod. The foreground command returned stdout, empty stderr and exit code 0. |
| Sandbox cleanup | An initial check required the entire metadata dictionary to equal the submitted dictionary. The service included extra keys. A separate read matched both unique user markers, the instance identity and creation window. The SDK delete returned 204 and the independent detail returned 404. The final capture projects the two submitted metadata keys from a detail that also carried service-added keys. |
| Additional process sample | A second private sandbox returned a CommandHandle for an owned background process. The workstation list call timed out. Reconnecting, killing that process and starting a separate background command each raised ConnectError. The command listing example uses the previous successful same-region observation, which recorded a matching PID and nonempty command and arguments. The exact command fields were not retained. Both file signing methods on this second instance returned the three query key names shown in the guide. Instance deletion returned 204 and an independent detail returned 404. |

## Local observations and remaining coverage

Both modes raised the six documented `PreviewUnsupportedError` exceptions. `Template.list()` constructs a paginator and raises on the first page read. Named exceptions and operation IDs are preserved in the capture.

The 12 local methods ran with networking disabled, using real temporary files and SDK objects. Local observation of a template recipe includes the generated configuration as a verification detail. User examples use its public builder methods. For the nine process, watch and stream handles, use the indicated current or earlier real service run. The connection helper additionally has a successful binding of a real control response in the previous wheel run.

The four API Key mutations and automatic first key issuance still require authorization for a dedicated long-lived test credential. Their success samples are absent. Reads and local signature checks do not count as writes. Higher-version file options and the workstation stream failures retain the limits of their respective runs. [Production acceptance](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/5)

## Review and checks

Three reviewers independently examined control objects, E2B data and helper results. Cross-review reconciled successful call inputs, full-page traversal, sync and async PTY callbacks, the direction of model field conversion, handle return values and redaction. The method guide identifies 36 cloud control success examples, six local control refusals and four control methods with a declared return only.

- `uv sync --locked --group dev --no-install-project` followed by installation of the fixed wheel with `uv pip install --no-deps` succeeded.
- `python -I -m pytest -p no:cacheprovider -q <checkout>/tests` from the installed wheel environment passed 273 local tests.
- The installed-wheel reference checks bound the 46 public control calls and compared the 47 data and helper method signatures in their applicable modes. Twenty local transcript checks from eleven of those helper methods reproduced the displayed output. The separate local observation of the connection parser used local input. Its public example uses the earlier real connection.
- `python scripts/check_docs.py`, a comparison of all 93 method headings against the source map, Python transcript syntax and `git diff --check` were checked in the public checkout. The original research pack for optional generators is held in the design workspace.
