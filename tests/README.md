# SDK tests

Run `uv sync --locked --group dev` and `uv run --locked pytest`. The default suite uses local fixtures with test credentials. It covers typed cloud parameters, wire serialization, paging and errors, signed HTTP, the native E2B data protocol and the public SDK workflows. The tests capture signed HTTP requests and responses locally, including the current POP and Team Key routes. The public signature checks use the projected control contract. Set `SDK_TEST_OPENAPI` to independently compare with the original document.

Build with `uv build --wheel`, then install the wheel and its locked dependencies into a fresh environment outside the source checkout to repeat the suite. The [verification record](../.agents/evidence/verify/2026-12-02-python-sdk.md) distinguishes this from live cloud operations.

## Method acceptance

The offline suite sends every published control operation through the branch's transport or its documented refusal. Native data tests drive the actual commands, PTY and filesystem objects against independent HTTP and Connect fixtures. Result bodies, callbacks, streams, filters, credential boundaries and error behavior have separate assertions.

### Preview on the real service

Run these scripts with the Python interpreter that has the preview wheel installed. Select a region and Team you may use. The POP probes use the official RAM credential chain. Pass a new path to each report argument so that earlier observations remain available.

| Public methods | Live driver and required fixture |
| --- | --- |
| Team (5), Quota (4) | Run `control.py --owned-team`. It creates one uniquely named Team, updates its quota, reads each change back, deletes the test resources and verifies deletion. |
| ApiKey (6) | Run `team_keys.py --workload gen2 --confirm-long-lived-key-changes` with `SDK_ACCEPTANCE_TEMPLATE_IMAGE` set to a Linux AMD64 image accessible to the new Team. Authorize test Key writes before running. It checks rename, rotation, authentication with the old and new values, deactivation and deletion. It also verifies automatic issuance, reuse on a second query, and a binary round trip on an instance created from the new Team's own Gen2 template. `--workload keys` exercises both Key paths using real Sandbox lists without allocating a template or instance. Only the legacy `--workload base` option needs the additional `alibabacloud_sandbox20260820==1.5.5` fixture-management package. |
| Template (5) | Run `control.py --owned-template` with `SDK_ACCEPTANCE_OWNED_TEAM_ID` and `SDK_ACCEPTANCE_TEMPLATE_IMAGE`. It tags a new Gen2 Linux template, waits for readiness, changes and reads back memory, then verifies deletion by detail and list. The image and Team remain yours. |
| Sandbox (8) | Run `preview_sandbox.py --mode both` with `SDK_ACCEPTANCE_READ_TEAM_ID`, `SDK_ACCEPTANCE_READ_TEMPLATE_ID` (a ready Gen2 template) and its existing `E2B_API_KEY`. RAM needs to read this Key to verify its Team. Each mode uses the public create and connect handles, waits for pause and resume, checks binary files across the two handles, tests egress from the guest, and verifies instance deletion independently. To test L4, supply `SDK_ACCEPTANCE_L4_INGRESS_VPC` as JSON containing `vpc_id`, `v_switch_ids`, and `security_group_id` and run on a client with access to that private network. The probe compares bytes with its own TCP listener. Missing ingress configuration is reported as `NOT_RUN`. |
| Snapshot (4) | Run `control.py --owned-snapshot` with `SDK_ACCEPTANCE_OWNED_TEAM_ID`, `SDK_ACCEPTANCE_OWNED_SANDBOX_ID` (a running disposable Gen2 instance) and a unique `SDK_ACCEPTANCE_SNAPSHOT_NAME`. To test recovery, put a small nonempty test file on the source and pass `--restore-file /absolute/sandbox/path`. The driver reconnects with a 900-second timeout, waits for an available snapshot of that source, restores it into a distinct private instance, checks the same bytes, and cleans up the copy and snapshot. The caller releases the source instance. |
| Volume (5) | Run `volume.py` with `SDK_ACCEPTANCE_READ_TEAM_ID`, `SDK_ACCEPTANCE_OSS_BUCKET` and `SDK_ACCEPTANCE_OSS_ENDPOINT` for an existing bucket in this region. It creates an OSS volume configuration, reads it back, changes the read-only mount path, re-reads it and verifies deletion. It does not write to the bucket. |
| WarmPool (5) and TemplateCache (4) | Run `template_resources.py --resource warm-pool` with `SDK_ACCEPTANCE_READ_TEAM_ID` and `SDK_ACCEPTANCE_OWNED_TEMPLATE_ID` for a dedicated Gen2 template with warm pools enabled. It verifies the change from zero to one ready instance and confirms deletion. Run the directions in sequence. The separate `--resource cache` probe uses a dedicated first-generation template. Exclude that resource lifecycle when testing only Gen2. `--wait 900` extends each readiness poll when capacity is queued. |
| Instance data (25) and applicable command, watch and stream handles (9) | Run `envd_current.py --template-id TEMPLATE_ID --output-dir NEW_DIRECTORY` with a ready Gen2 template (or set `SDK_ACCEPTANCE_READ_TEMPLATE_ID`) and matching regional `E2B_API_URL`, `E2B_DOMAIN`, and `E2B_API_KEY`. The driver creates a disposable protected instance using the current service. Two workers use the installed wheel and that instance's actual route, token and version. Each case records returned values or safe projections and verifies file, process or terminal effects. Run from the region and from each client location you intend to support, using a fresh output directory each time. |
| Paginator and local helpers (12) | The resource probes read real pages using `next_items()`. The data worker calls `WriteInfo.from_dict`. The lifecycle probe writes `FileContent.from_path`, `from_base64` and `open` outputs and checks the bytes after reconnect. The installed-wheel tests in `test_client_workflow.py` execute all seven local recipe methods and verify the build configuration submitted by the resulting objects. |

Give each driver a fresh report path. Run `control.py`, `volume.py`, and `template_resources.py` in both `--direction sync` and `--direction async` with `--endpoint sandbox.REGION.aliyuncs.com`. Use `--report PATH` except for `volume.py`, which writes JSON lines to stdout. `team_keys.py` uses `--region`, `--direction` and `--report`. `preview_sandbox.py` takes `--region` and `--output`.

The lifecycle driver exits 1 for a failed operation or check, and 2 for missing fixtures or an unobserved optional case. A terminated instance may leave the list before the probe sees it. The report records this separately from a successful kill and its independent detail check. The read-only inventory distinguishes an unconfigured cache or warm pool from an unsupported SDK method, a permission error, or a failed business assertion. For production acceptance, review the per-method results and cleanup in the same run, including the installed wheel identity and client location.

For example, the following read-only command writes one JSON line per call to a new report file.

```sh
python tests/live/control.py --endpoint sandbox.cn-hangzhou.aliyuncs.com \
    --direction sync --report preview-reads-sync.jsonl
```

Check the assertion and resource identity recorded for each method. An empty page can verify pagination without exercising item fields. A service rejection records the error path. A POST acknowledgement confirms acceptance, while an independent detail read, file readback or business request verifies the reported effect.

To check for new or removed current-service POP operations, download the official [Sandbox 2026-08-20 catalog](https://api.aliyun.com/meta/v1/products/Sandbox/versions/2026-08-20/api-docs.json) and run `python -I tests/live/check_pop_catalog.py /path/to/api-docs.json` with the preview wheel installed. It compares the catalog with both public receivers and the private operation table, without making cloud calls. A new unclassified operation makes the check fail. Parameter alignment and service behavior have separate tests above.

### 多规格模板与真实云表

`SDK_LIVE_TEMPLATE_PROFILES=1 python -m pytest -q tests/live/test_template_profiles_service.py` 使用已有测试 Team、镜像和表格存储表。配置 `SANDBOX_ENDPOINT`、`SANDBOX_TEAM_ID`、`SDK_ACCEPTANCE_TEMPLATE_IMAGE`、`OTS_ENDPOINT`、`OTS_INSTANCE`、`OTS_TABLE` 以及 RAM 凭据。`SANDBOX_API_KEY` 可指向该 Team 的既有 Key。测试使用新名称，创建并清理自己的模板和实例，逐个检查删除结果。表中保留此次操作的历史。请使用专用测试表。[运行条件及所需权限](../docs/template-profiles.md)
