# Preview Python field names and current Sandbox response values

Base `163175f`, wheel `agent_sandbox_python_sdk-0.0.1rc0-py3-none-any.whl`, SHA-256 `ed41ebb503c4a3c2c9dc7d55754f63ccad21099aae1a11167fc206f6d55ea901`. [Issue #25](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/25)

## Contract checks

| Check | Observed result |
| --- | --- |
| Original POP August metadata and supplied Sandbox/Template draft against the installed sync and async signatures | 46 control methods in each mode, 183 top-level business field occurrences per mode (44 path, 53 query, 86 JSON). The names and declared locations match. Of these methods 33 use native POP, seven adapt to the current Sandbox gateway, and six report preview limitations. |
| Named nested inputs and generated response models reachable from those contracts | Independent recursive traversal checked 167 distinct input type/property pairs across 53 types and 475 response type/property pairs across 83 models. A free dictionary keeps its keys. Both `vSwitchIDs` and `vSwitchIds` use the public spelling `v_switch_ids`. |
| Base E2B data methods | The 25 public sync data methods and 25 async counterparts retain the names, parameter kinds and defaults of e2b 2.51.0. |
| Actual Python binding | Sync and async accept `Sandbox.create(template_id="base", team_id=...)`. Supplying `template=` instead raises `TypeError` before I/O. |
| Current Sandbox response projection before the change | On the installed base wheel, a valid E2B `Sandbox` response containing `templateID`, `clientID` and `alias` lost all three on conversion. A real Hangzhou terminated list entry contained `cpuCount`, `memoryMB` and `diskSizeMB` only in the original-key dictionary. |
| Review and regression | A first implementation could reject an otherwise usable created instance when a descriptive field was malformed and changed equality of existing connection objects. The final tests check the original five-argument constructor, equality/hash, absent/null values, safe errors when reading individual fields, raw extension access and per-instance identity. |
| Read-side egress proxy | A separate sync/async HTTP check confirmed the typed proxy view returns only `address` and any present `username`, as in fixed E2B. Wire extensions remain accessible through the explicit raw dictionary. |

SDK-owned `request_timeout`, `api_headers` and `ApiKey.update(empty_body=...)` are outside the business-field count. A bound Sandbox already carries its Team and instance IDs. Neither the original-key extension dictionary nor user metadata is a collection of Python keyword arguments.

## Hangzhou HTTPS calls

Both modes used the installed final wheel. A read-only POP lookup matched the configured Team key against its existing ID and Team. Each mode created one private `base` instance with a 150-second timeout and a unique metadata marker. A passive observer read each real HTTP response before SDK parsing. The following comparisons used the full values in memory. The guide prints only public template and sizing values.

| Method | Sync | Async | Same-response comparison |
| --- | --- | --- | --- |
| `Sandbox.create(template_id="base", team_id=..., timeout=150, ...)` | 201 | 201 | The returned instance ID matched `sandboxID`. Connection fields `template_id`, `client_id`, `alias` matched `templateID`, `clientID`, `alias`. |
| `Sandbox.get_info(sandbox_id=..., team_id=...)` | 200 | 200 | The detail matched its marker, template and client IDs, alias, CPU, memory, disk, internet flag, domain and envd token. Network and lifecycle matched the present response fields. |
| `Sandbox.list(team_id=..., state=["running"], max_results=100).next_items()` | 200 | 200 | The owned entry matched its ID, marker, template ID, client ID, alias, CPU, memory and disk in the same HTTP array. |
| `Sandbox.connect(sandbox_id=..., team_id=...)` | 200 | 200 | Reconnecting the owned running instance returned its original instance ID. All three connection identity attributes matched the new receipt. |
| Cleanup | 204, then 404 | 204, then 404 | An independent read confirmed ownership before removal and confirmed absence afterwards. |

Both modes printed the following values using the guide's Python expressions.

```text
base
{'template_id': 'base', 'cpu_count': 2, 'memory_mb': 2048, 'disk_size_mb': 10240}
```

Two earlier builds exercised the same four service methods while checking response projection and compatibility. All four of their owned instances also had independent 404 confirmations. No cloud credential was created or rotated. Positive cloud coverage here is for these current-service fields on this template and region. The cloud responses did not include mounted volumes. Missing, null, malformed and extension fixtures run in the local regressions.

## Reproduction and scope

Build with `uv build --wheel`, install the wheel into the lockfile environments, and run `python -I -m pytest -q -p no:cacheprovider /path/to/repo/tests` outside the checkout. CPython 3.10.20 and 3.12.13 each passed **317** local tests. All 20 imported package files matched the wheel and source. The full design workspace also passed `python scripts/generate_control_sdk.py --check` (46 controls). Local regressions and the HTTPS calls above are counted separately.
