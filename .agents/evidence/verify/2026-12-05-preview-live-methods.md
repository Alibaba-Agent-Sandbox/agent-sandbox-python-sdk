# Live method results for the Python preview, 2026-12-05

Wheel `agent_sandbox_python_sdk-0.0.1rc0-py3-none-any.whl`, SHA-256 `07249dd985b4c722b84245f0f4c3b7bb8a78d28fb0a31cbf7e9ead811062999e`. The service was Alibaba Cloud Agent Sandbox Express in Hangzhou. The data client used E2B 2.51.0. Test clients imported the installed package outside the SDK checkout. The source baseline was `04ef6581b5e3e7832238192dc4b326edc9cb0186` with the warm-pool validation and refusal message changes included in this PR.

The reviewed inventory contains **46 control operations, 25 instance data methods and 21 helpers**. It counts each public operation once across sync/async and class/handle forms. The tables identify the exact Python inputs, projected return values, failures and cleanup in two companion files. [Control call transcripts](2026-12-05-preview-live-controls.json) · [Data and helper transcripts](2026-12-05-preview-live-runtime.json) · [User-facing method examples](../../../docs/preview-methods.md)

## Control operations

The installed wheel received successful service responses for 40 operations in each mode. The other six raised locally in both modes. For a list, HTTP is reported only after `next_items()` fetched a page. `methods[method][mode]` in the control transcripts provides the invocation, actual printed output, HTTP status, supplied parameters and cleanup reference. Five Sandbox operations were also verified via the bound instance in each mode. All six refusals were tested with both control transports observed, with zero HTTP requests and zero attempted TCP connections.

| Method | Synchronous | Asynchronous |
| --- | --- | --- |
| `ApiKey.create` | 200 | 200 |
| `ApiKey.delete` | 200 | 200 |
| `ApiKey.get_info` | 200 | 200 |
| `ApiKey.list` | 200 | 200 |
| `ApiKey.reset` | 200 | 200 |
| `ApiKey.update` | 200 | 200 |
| `Quota.delete` | 200 | 200 |
| `Quota.get_info` | 200 | 200 |
| `Quota.list` | 200 | 200 |
| `Quota.update` | 200 | 200 |
| `Sandbox.allocate_l4_endpoint` | Local refusal | Local refusal |
| `Sandbox.connect` | 200 | 200 |
| `Sandbox.create` | 201 | 201 |
| `Sandbox.get_info` | 200 | 200 |
| `Sandbox.kill` | 204 | 204 |
| `Sandbox.list` | 200 | 200 |
| `Sandbox.pause` | 204 | 204 |
| `Sandbox.update` | 204 | 204 |
| `Snapshot.create` | 201 | 201 |
| `Snapshot.delete` | 200 | 200 |
| `Snapshot.get_info` | 200 | 200 |
| `Snapshot.list` | 200 | 200 |
| `Team.create` | 200 | 200 |
| `Team.delete` | 200 | 200 |
| `Team.get_info` | 200 | 200 |
| `Team.list` | 200 | 200 |
| `Team.update` | 200 | 200 |
| `Template.create` | Local refusal | Local refusal |
| `Template.delete` | Local refusal | Local refusal |
| `Template.get_info` | Local refusal | Local refusal |
| `Template.list` | Local refusal on first page | Local refusal on first page |
| `Template.update` | Local refusal | Local refusal |
| `TemplateCache.create` | 200 | 200 |
| `TemplateCache.delete` | 200 | 200 |
| `TemplateCache.get_info` | 200 | 200 |
| `TemplateCache.list` | 200 | 200 |
| `Volume.create` | 201 | 201 |
| `Volume.delete` | 200 | 200 |
| `Volume.get_info` | 200 | 200 |
| `Volume.list` | 200 | 200 |
| `Volume.update` | 200 | 200 |
| `WarmPool.create` | 200 | 200 |
| `WarmPool.delete` | 202 | 202 |
| `WarmPool.get_info` | 200 | 200 |
| `WarmPool.list` | 200 | 200 |
| `WarmPool.update` | 200 | 200 |

A newly issued test Key successfully queried its Team. After reset the old and new values returned 401 and 200 respectively. After deactivation the previously valid Key returned 401. Sandbox timeout changes were verified against actual expiry, and pause/connect preserved previously written bytes. The synchronous snapshot and sandbox lists needed a second query to find their newly created resource. Volumes were queried after changing the OSS bucket path. Each dedicated generation-one cache reached `ready` with progress 100. Each dedicated generation-two pool reached target capacity one with one ready sandbox.

Control cleanup covered both owned Teams, Keys, quotas, snapshots, class- and instance-deleted sandboxes, volumes, caches, pools and their dedicated fixture templates. Independent detail or filtered list calls are recorded by method and mode. A pool's `202` deletion was followed by `404 WarmPoolNotFound` and no matching list entry. Existing buckets and borrowed templates remained with their owners.

### Preview limits and current native API

There are five reserved `Template` methods and one reserved `Sandbox.allocate_l4_endpoint` method. We exercised their actual exception paths. The current native POP template list and details also returned 200 with Team scope under the same RAM identity. A legacy list contained generation-one and generation-two records on the same page, including ordinary templates without an effective `qos` in the response. A faithful list needs visibility and generation filtering before public pagination. The existing create and update receipts contain a template ID. Other differences include idempotency, patch/clear behavior, and generation and Layer reference checks for deletion. No Layer fixture qualified in this read comparison. With the same RAM identity, signed December `ListTemplates` and `GetTemplate` reads in both modes returned HTTP 400 `InvalidVersion`. These preview results establish no successful December control request. The supplied contract identifies a gateway extension for allocating a TCP endpoint. The preview lacks a verified adapter for that operation and its authorization and response semantics. The supported existing native operations, the gateway extension and the six public preview call results have distinct scopes.

### Warm-pool detail response

An earlier wheel saw one HTTP 200 contract error while polling after deletion. That run retained neither the field path nor the body. On the corrected artifact the 45 observed HTTP 200 pool details all had `currentError=null`. They contained actual integers for `ready`, `preparing`, `releasing` and a string for `capacityObservedTime`. In an independent installed-wheel response test explicit null for each of those four fields was rejected by the original wheel and accepted by the fix. The five permitted nullable properties, six other non-nullable properties, omitted values, wrong types and foreign identity were separately checked. These service responses do not establish what caused the earlier error. [Issue 29](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/29)

## Instance data

Each cell gives the synchronous and asynchronous case outcomes, in that order. The same-region client ran inside the owned instance and sent real HTTPS requests to its public TLS gateway. It installed the same wheel in CPython 3.13.13 on `base` and 3.10.12 on the second generation. Only the returned instance identity, route, actual envd version, token and status were supplied to the data binding. RAM and the Team Key stayed with the host. The external workstation used CPython 3.12.13. In each generation its full sequence targeted the same instance as the regional client. The fresh-process series used a separate dedicated second-generation instance with the same envd version.

The `input` member gives the public call the case was designed to exercise. Setup can fail before that method is reached. The named function in `tests/live/envd_methods.py` supplies its fixture, callback setup, and effect checks. `returned` contains the type and the actual `repr` of the selected expression. The code records values before checking effects. On a failed case the traceback locations can identify whether setup, the primary operation, verification or cleanup failed.

| Data method | Hangzhou 0.5.2 | Hangzhou 0.6.1 | Workstation 0.5.2, shared | Workstation 0.6.1, shared | Workstation 0.6.1, fresh process per case |
| --- | --- | --- | --- | --- | --- |
| `sb.is_running` | Pass / Pass | Pass / Pass | Pass / Pass | Pass / Pass | Pass / Pass |
| `sb.download_url` | Pass / Pass | Pass / Pass | Pass / Pass | Pass / Pass | Pass / Pass |
| `sb.upload_url` | Pass / Pass | Pass / Pass | Pass / Pass | Pass / Pass | Pass / Pass |
| `sb.get_host` | Pass / Pass | Pass / Pass | Pass / Pass | Pass / Pass | Pass / Pass |
| `sb.commands.list` | Pass / Pass | Pass / Pass | Fail / Fail | Fail / Fail | Fail / Fail |
| `sb.commands.kill` | Pass / Pass | Pass / Pass | Fail / Fail | Fail / Fail | Fail / Fail |
| `sb.commands.send_stdin` | Pass / Pass | Pass / Pass | Fail / Fail | Fail / Fail | Fail / Fail |
| `sb.commands.close_stdin` | Pass / Pass | Pass / Pass | Fail / Fail | Fail / Fail | Fail / Fail |
| `sb.commands.run` | Pass / Pass | Pass / Pass | Fail / Pass | Fail / Fail | Pass / Pass |
| `sb.commands.connect` | Pass / Pass | Pass / Pass | Fail / Fail | Fail / Fail | Fail / Fail |
| `sb.pty.kill` | Pass / Pass | Pass / Pass | Fail / Fail | Fail / Fail | Fail / Fail |
| `sb.pty.send_stdin` | Pass / Pass | Pass / Pass | Fail / Fail | Fail / Fail | Fail / Fail |
| `sb.pty.create` | Pass / Pass | Pass / Pass | Fail / Fail | Fail / Fail | Fail / Fail |
| `sb.pty.connect` | Pass / Pass | Pass / Pass | Fail / Fail | Fail / Fail | Fail / Fail |
| `sb.pty.resize` | Pass / Pass | Pass / Pass | Fail / Fail | Fail / Fail | Fail / Fail |
| `sb.files.read` | Pass / Pass | Pass / Pass | Fail / Fail | Fail / Fail | Pass / Pass |
| `sb.files.write` | Pass / Pass | Pass / Pass | Fail / Fail | Fail / Fail | Pass / Pass |
| `sb.files.write_files` | Pass / Pass | Pass / Pass | Fail / Fail | Fail / Fail | Pass / Pass |
| `sb.files.list` | Pass / Pass | Pass / Pass | Fail / Fail | Fail / Fail | Pass / Pass |
| `sb.files.exists` | Pass / Pass | Pass / Pass | Fail / Fail | Fail / Fail | Pass / Pass |
| `sb.files.get_info` | Pass / Pass | Pass / Pass | Fail / Fail | Fail / Fail | Pass / Pass |
| `sb.files.remove` | Pass / Pass | Pass / Pass | Fail / Fail | Fail / Fail | Pass / Pass |
| `sb.files.rename` | Pass / Pass | Pass / Pass | Fail / Fail | Fail / Fail | Pass / Pass |
| `sb.files.make_dir` | Fail / Fail | Pass / Pass | Fail / Fail | Fail / Fail | Pass / Pass |
| `sb.files.watch_dir` | Pass / Pass | Pass / Pass | Fail / Fail | Fail / Fail | Pass / Fail |

On both runtime generations, protected signed file URLs used alone returned 403. With the correct instance header the file transfers succeeded and the downloaded bytes matched. On `base`, creating a directory twice returned `True`, `True` in both modes and the directory existed. On the second generation the same calls returned `True`, `False`. This explains the two 24/25 same-region scores on `base`. Both second-generation regional scores were 25/25.

On the second-generation workstation path, both same-client sequences passed 4/25. Fresh processes passed 15/25 sync and 14/25 async. On `base`, the full workstation counts were 4/25 and 5/25. Standalone file transfers from `FileContent` and short foreground commands also succeeded from the workstation. The active-stream experiment in the runtime transcripts uses one test-owned instance, a known PID and identical credentials. A foreground command and the initial list succeeded. With a background stream open, listing in the same process timed out after roughly five seconds. A concurrent fresh process found the PID. A separate new process that disconnected the background stream before its first simultaneous list also saw an immediate `UNAVAILABLE` on the subsequent list. The official E2B client using the same instance origin and routing/authentication headers reproduced the active-stream timeout in both modes. These observations distinguish process/connection state. The specific client, network intermediary or gateway cause remains open. [Workstation investigation](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/30)

The first `base` preparation run found Python 3.13 instead of the initially prepared Python 3.10 dependency set. That instance was released without running the regional method suite. A separate run with locked CPython 3.13 dependencies completed the `base` cases. Each data fixture, including the diagnostic fixture, returned 204 on deletion and 404 on an independent detail read.

## Helpers and returned objects

The nine connected handle methods are counted once each, respecting the distinct sync and async interfaces. The remaining helpers comprise one local result parser, one pager, seven local template recipe operations and three local file conversions. The returned handle and pager belong to the individual call recorded in the transcript. Local recipe examples executed against both template entry points. The workstation client separately used file conversions as inputs to real writes and byte-for-byte reads on both Hangzhou runtime generations in each mode.

| Helper | Tested behavior |
| --- | --- |
| `CommandHandle.disconnect` | Connected native handle, sync, async, both envd generations |
| `CommandHandle.wait` | Connected native handle, sync, async, both envd generations |
| `CommandHandle.kill` | Connected native handle, sync, async, both envd generations |
| `CommandHandle.send_stdin` | Connected native handle, sync, async, both envd generations |
| `CommandHandle.close_stdin` | Connected native handle, sync, async, both envd generations |
| `WatchHandle.stop` | Connected native handle, sync, async, both envd generations |
| `WatchHandle.get_new_events` | Connected native handle, sync, both envd generations |
| `FileStreamReader.close` | Connected native handle, sync, both envd generations |
| `AsyncFileStreamReader.aclose` | Connected native handle, async, both envd generations |
| `WriteInfo.from_dict` | Local parsing, including the missing-path error |
| `Template.from_image` | Local recipe output, both Template entry points |
| `TemplateRecipe.run_cmd` | Local recipe output, both Template entry points |
| `TemplateRecipe.set_user` | Local recipe output, both Template entry points |
| `TemplateRecipe.set_workdir` | Local recipe output, both Template entry points |
| `TemplateRecipe.set_envs` | Local recipe output, both Template entry points |
| `TemplateRecipe.set_start_cmd` | Local recipe output, both Template entry points |
| `TemplateRecipe.set_ready_cmd` | Local recipe output, both Template entry points |
| `FileContent.from_path` | Local conversion and real write/readback, sync and async |
| `FileContent.from_base64` | Local conversion and real write/readback, sync and async |
| `FileContent.open` | Local conversion and real write/readback, sync and async |
| `CloudPaginator.next_items` | Real Team page fetch, sync and async |

The real `base` stream examples additionally consumed a sync command handle with `for`, and downloaded exact bytes through synchronous and asynchronous file-stream context managers. A Python protocol or property is not an additional named SDK operation. The wheel exposes the fixed E2B commands, PTY and file subobjects. Separate upstream Git, MCP and code-interpreter entry points fall outside this SDK inventory.

## Checks and review

- Built the wheel with `uv build --wheel`. Installed it outside the checkout in locked environments and checked the installed signatures against the supplied public projection. `scripts/project_control_contract.py <original> --check` uses the original SHA-256 `975a5c6fc57a4cb2681defcb11b06ea3768c1d6189b1ac3184aa0f51dd9cd170`.
- Ran `python -I -m pytest -p no:cacheprovider -q <checkout>/tests` with `SDK_TEST_OPENAPI` set. Python 3.10 and 3.12 each passed 430 local tests. Those cases complement the real service results above. `python scripts/check_docs.py` and `git diff --check` covered the guides, engineering links and generated SDK.
- First independent reviews challenged the inventory, control writes and cleanup, the six local refusals and data-plane conditions. The second round compared the final wheel to the runtime and native contracts, replayed the documented local examples, checked pagination and bound-method results, and challenged each positive and negative with independent service or transport observations.
- This review covers the supported inputs actually exercised in Hangzhou. Optional values, permissions and other runtime versions have their own prerequisites. Explicit Team Key and RAM-only auto-issuance/reuse have independent earlier evidence. The complete automated creation/reuse check was run on the earlier wheel in this review; its results are separate from the final wheel's explicitly managed Key lifecycle. Production qualification remains partial. [Open acceptance issue](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/5)
