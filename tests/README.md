# SDK checks

Install locked dependencies with `uv sync --locked --group dev`. Run `uv run --locked pytest` for offline contracts and `python scripts/check_docs.py` for documentation and regeneration checks. CI builds a wheel, installs it over the editable installation and executes the suite outside the checkout on Python 3.10 and 3.12.

The control route fixtures cover the 37 operations exposed by the SDK for the 2026-12-15 contract. Requests travel over signed local HTTP in both sync and async modes. The checks compare business arguments, path, query and body, parsed objects, bound handles, paging and errors. Eight additional regional operations use 2026-08-20 for custom domains, resource group changes, metrics and resource usage. Standalone tag management uses its own POP API. Run `python -I scripts/check_control_install.py` on the installed SDK in a clean environment. The [E2B plugin tests](https://github.com/Alibaba-Agent-Sandbox/data-plane-plugin/tree/main/e2b/python/1.0.0/tests) own local HTTP and Connect protocol fixtures. CI exercises those fixtures with the new SDK wheel in a second environment.

To check method availability, argument names, locations and required fields directly against the original service file, run
`SDK_TEST_OPENAPI="/path/to/openapi (3).json" python -m pytest tests/test_target_contract.py`.
The default suite reads the public copy in this repository. Both checks run offline.

## Real deployment checks

Use an installed wheel, the standard Alibaba Cloud RAM credential chain and a regional endpoint serving the matching API version. `tests/live/control.py --help` describes read-only checks and explicit write scenarios for disposable Teams, quotas, templates or snapshots. For read-only testing, supply `SDK_ACCEPTANCE_READ_TEAM_ID` for Team-scoped reads and optionally `SDK_ACCEPTANCE_READ_TEMPLATE_ID` for template details. To exercise ordinary second-generation Template CRUD, run with `--owned-template` and set `SDK_ACCEPTANCE_OWNED_TEAM_ID` and `SDK_ACCEPTANCE_TEMPLATE_IMAGE`. Each write scenario starts with a resource-specific read and stops if that call fails. Each invocation writes its own sanitized JSON-lines report to a new file.

To exercise all 14 read-only methods, set `SDK_ACCEPTANCE_READ_TEAM_ID` and pass `--all-reads`. The driver uses IDs returned by each list. For a known fixture, set `SDK_ACCEPTANCE_READ_TEMPLATE_ID`, `SDK_ACCEPTANCE_READ_SANDBOX_ID`, `SDK_ACCEPTANCE_READ_SNAPSHOT_ID`, `SDK_ACCEPTANCE_READ_API_KEY_ID` or `SDK_ACCEPTANCE_READ_VOLUME_ID`. Without a fixture or a list item, the driver also sends the detail request with a fresh ID and records the service response. Exit 2 indicates missing positive coverage, and exit 1 indicates an error. The report records HTTP status, service error codes and whether each response supplied a request ID.

```sh
python tests/live/control.py --endpoint "$SANDBOX_POP_ENDPOINT" --all-reads \
  --direction sync --report "$OUT/target-reads-sync.jsonl"
```

Repeat with `--direction async` and a new report path.

The Sandbox list requires a request ID. For the other six list methods the report records whether the service supplied one. To check an owned snapshot, pass `--owned-snapshot` and set `SDK_ACCEPTANCE_OWNED_TEAM_ID`, `SDK_ACCEPTANCE_OWNED_SANDBOX_ID` and `SDK_ACCEPTANCE_SNAPSHOT_NAME` to an owned source and an unused name. The driver confirms the source, Team and snapshot ID, waits for `Available` and verifies deletion through a new detail request and the filtered list.

`--owned-team` creates a temporary Team and exercises its quota. If the quota write has no confirmed receipt and the follow-up read finds a quota or fails, the driver retains both and reports the generated Team name for independent cleanup.

Two further `control.py` scenarios require a dedicated existing test Team in `SDK_ACCEPTANCE_OWNED_TEAM_ID`. Run each in both directions and give each run a fresh `--report` path. Both scenarios check the target POP version and resource access with a list request before creating anything.

| Scenario | Required fixture and assertions |
| --- | --- |
| `--owned-api-key --confirm-long-lived-key-changes` | Enable this only when authorized to create and rotate a credential. The driver creates its own uniquely named Key with a one-hour expiration, checks the rename, verifies that rotation changes the returned credential while preserving its ID, and reads back deactivation before deletion. It confirms absence by independent detail and list requests. Reports omit credential values. |
| `--owned-volume` | Set `SDK_ACCEPTANCE_OSS_BUCKET` and `SDK_ACCEPTANCE_OSS_ENDPOINT` for an existing regional OSS bucket. Optionally set `SDK_ACCEPTANCE_OSS_PREFIX` for the test path. The driver creates a read-only Volume, changes and reads back its bucket path, releases the configuration, and confirms absence by detail and list. |

Install the [E2B plugin](https://github.com/Alibaba-Agent-Sandbox/data-plane-plugin/tree/main/e2b/python/1.0.0) alongside this SDK for the following optional integration check. `tests/live/target_sandbox.py` takes a Team and a ready sandbox template. It writes a file through the handle returned by creation, reconnects, reads back the same bytes and executes a command. It then deletes its instance and checks its terminal state with an independent request. Run each mode separately against a regional service that accepts the target API.

```sh
python tests/live/target_sandbox.py --endpoint "$SANDBOX_POP_ENDPOINT" \
  --team-id "$SANDBOX_TEAM_ID" --template-id "$SANDBOX_TEMPLATE_ID" --mode sync
```

Repeat with `--mode async`. For an explicitly verified custom envd route, supply `--envd-origin` and `--envd-version` together. The origin may include `{sandbox_id}`.

Pass `--exercise-lifecycle` to update the new instance's timeout to 360 seconds, independently read it back, pause the instance, and confirm its paused and subsequent running states. The file written before pause is read through the reconnected handle. For a private TCP allocation, also pass `--exercise-l4` and set `SDK_ACCEPTANCE_L4_INGRESS_VPC` to JSON with `vpc_id`, `v_switch_ids` and `security_group_id`. Use an ingress-enabled Team, a Python 3 template and a runner that can reach the allocated private address. The driver checks bytes emitted by a listener in that specific instance. Each optional write reports its HTTP status and request-ID availability after checking its effect.

The [plugin live driver](https://github.com/Alibaba-Agent-Sandbox/data-plane-plugin/blob/main/e2b/python/1.0.0/tests/live/envd_current.py) exercises a current Express instance using an explicitly configured Team API Key. An optional target worker adapts the instance data credentials to a local test envelope. These runs measure only the guest protocol. Production acceptance of the target control-to-data flow requires a real POP creation or connection response. [Release-specific verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-04-target-control.md)
