# SDK tests

Run `uv sync --locked --group dev` and `uv run --locked pytest`. The default suite uses local fixtures with test credentials. It covers typed cloud parameters, wire serialization, paging and errors, signed HTTP, the native E2B data protocol and the public SDK workflows. The tests capture signed HTTP requests and responses locally, including the current POP and Team Key routes. The public signature checks use the projected control contract. Set `SDK_TEST_OPENAPI` to independently compare with the original document.

Build with `uv build --wheel`, then install the wheel and its locked dependencies into a fresh environment outside the source checkout to repeat the suite. Use the regional tests below for hosted-service calls.

## Running the release suites

Run from this repository with the installed wheel and pytest. Use a dedicated Team, RAM credentials, a ready Gen2 template and the Team’s existing API key. These checks create billable resources. Provide `SANDBOX_TEAM_ID`, `SANDBOX_TEMPLATE_ID`, `E2B_API_KEY`, `SANDBOX_ENDPOINT` and `SDK_ACCEPTANCE_TEMPLATE_IMAGE` through your test environment. The POP endpoint must match `--region` (default `cn-hangzhou`). Use a new private output directory for each invocation.

```sh
python -I tests/live/release.py --output ../control-checks control snapshot profiles
python -I tests/live/release.py --output ../instance-checks data lifecycle git
python -I tests/live/release.py --output ../regional-checks reads build volume group domain
python -I tests/live/release.py --output ../storage-checks mount
python -I tests/live/release.py --output ../private-network-checks l4
```

See the fixture tables below. The snapshot suite creates its own source instance. The volume suite runs both configuration and catalog tests. For mounting use a prepared read-only volume with a full endpoint such as `https://oss-cn-hangzhou.aliyuncs.com`. The private network test requires ingress VPC access on the account and a client on the private network. For domain checks reserve separate wildcard names and matching certificates for each mode. Use the listed variables for sync and `SDK_TEST_ASYNC_DOMAIN`, `SDK_TEST_ASYNC_CERT_FILE`, `SDK_TEST_ASYNC_KEY_FILE` for async. Both use the same `SDK_TEST_DOMAIN_ENDPOINT`.

Run the following only with permission to issue, rotate and delete disposable long-lived keys in a temporary Team.

```sh
python -I tests/live/release.py --output ../key-checks --confirm-long-lived-key-changes keys
```

Use `all` in place of `keys` with that explicit confirmation to run every suite when all fixtures are available on the same host. Each selection requires a zero exit and a PASS for every entry in `results.json`. The lifecycle driver inventories unselected L4 and mount fixtures separately. Selecting either makes its checks mandatory. Keep reports private and review cleanup results before repeating a failed run.

## Method acceptance

The offline route suite calls every public control method against a loopback HTTP server, checks its verb, path, query, body, credentials and result, then submits a denied request and verifies the service error and request ID. It also calls each instance-bound Sandbox method with the handle's identity. Native data tests drive the actual commands, PTY and filesystem objects against independent HTTP and Connect fixtures. Result bodies, callbacks, streams, filters, credential boundaries and error behavior have separate assertions.

### Preview on the real service

Run these scripts with the Python interpreter that has the preview wheel installed. Select a region and Team you may use. The POP probes use the official RAM credential chain. Pass a new path to each report argument so that earlier observations remain available.

| Public methods | Live driver and required fixture |
| --- | --- |
| Team (5), Quota (4) | Run `control.py --owned-team`. It creates one uniquely named Team, updates its quota, reads each change back, deletes the test resources and verifies deletion. |
| ApiKey (6) | Run `team_keys.py --workload gen2 --confirm-long-lived-key-changes` with `SDK_ACCEPTANCE_TEMPLATE_IMAGE` set to a Linux AMD64 image accessible to the new Team. Authorize test Key writes before running. It checks rename, rotation, authentication with the old and new values, deactivation and deletion. It also verifies that a RAM lookup on an empty Team leaves its Key list empty, two queries reuse the one explicitly created Key, and a binary payload round-trips through an instance created from the new Team's own Gen2 template. `--workload keys` exercises both Key paths using real Sandbox lists without allocating a template or instance. Only the legacy `--workload base` option needs the additional `alibabacloud_sandbox20260820==1.5.5` fixture-management package. |
| Template (5) | Run `control.py --owned-template` with `SDK_ACCEPTANCE_OWNED_TEAM_ID` and `SDK_ACCEPTANCE_TEMPLATE_IMAGE`. It tags a new Gen2 Linux template, waits for readiness, changes and reads back memory, then verifies deletion by detail and list. The image and Team remain yours. |
| Sandbox (9) | Run `preview_sandbox.py --mode both` with `SDK_ACCEPTANCE_READ_TEAM_ID`, `SDK_ACCEPTANCE_READ_TEMPLATE_ID` (a ready Gen2 template) and its existing `E2B_API_KEY`. RAM needs to read this Key to verify its Team. Each mode uses the public create and connect handles, waits for pause and resume, checks binary files across the two handles, tests egress from the guest, and verifies instance deletion independently. For `append_mounts`, build the source template with `build_config={"image": image, "install_storage_clients": True}` so the sandbox has the storage client. Set `SDK_ACCEPTANCE_MOUNT_VOLUME` to a read-only named volume in this Team, `SDK_ACCEPTANCE_MOUNT_FILE` to a known relative file and `SDK_ACCEPTANCE_MOUNT_SHA256` to its byte digest. For storage that requires an FC execution role (such as OSS), set `SDK_ACCEPTANCE_MOUNT_ROLE_ARN` to an existing role that permits reading the fixture. The driver passes it in the sandbox creation metadata only when testing a mount. Each mode attaches at a fresh path and reads the file. To test L4, supply `SDK_ACCEPTANCE_L4_INGRESS_VPC` as JSON containing `vpc_id`, `v_switch_ids`, and `security_group_id` and run on a client with access to that private network. The probe compares bytes with its own TCP listener. Each missing optional fixture is recorded as `NOT_RUN`. [Append a volume](https://help.aliyun.com/zh/agent-sandbox/append-mount-volume) and [storage role configuration](https://help.aliyun.com/zh/agent-sandbox/create-ram-role). |
| Snapshot (4) | Run `control.py --owned-snapshot` with `SDK_ACCEPTANCE_OWNED_TEAM_ID`, `SDK_ACCEPTANCE_OWNED_SANDBOX_ID` (a running disposable Gen2 instance) and a unique `SDK_ACCEPTANCE_SNAPSHOT_NAME`. To test recovery, put a small nonempty test file on the source and pass `--restore-file /absolute/sandbox/path`. The driver reconnects with a 900-second timeout, waits for an available snapshot of that source, restores once by its UUID and once by its qualified name, checks the same bytes from each private instance, and independently confirms deletion of both copies and the snapshot. The caller releases the source instance. |
| Volume (5) | Run `volume.py` with `SDK_ACCEPTANCE_READ_TEAM_ID`, `SDK_ACCEPTANCE_OSS_BUCKET` and `SDK_ACCEPTANCE_OSS_ENDPOINT` for an existing bucket in this region. It creates an OSS volume configuration, reads it back, changes the read-only mount path, re-reads it and verifies deletion. It does not write to the bucket. |
| Instance data (25) and applicable command, watch and stream handles (9) | Run `envd_current.py --template-id TEMPLATE_ID --output-dir NEW_DIRECTORY` with a ready Gen2 template (or set `SDK_ACCEPTANCE_READ_TEMPLATE_ID`) and matching regional `E2B_API_URL`, `E2B_DOMAIN`, and `E2B_API_KEY`. The driver creates a disposable protected instance using the current service. Two workers use the installed wheel and that instance's actual route, token and version. Each case records returned values or safe projections and verifies file, process or terminal effects. Run from the region and from each client location you intend to support, using a fresh output directory each time. |
| Paginator and local helpers (12) | The resource probes read real pages using `next_items()`. The data worker calls `WriteInfo.from_dict`. The lifecycle probe writes `FileContent.from_path`, `from_base64` and `open` outputs and checks the bytes after reconnect. The installed-wheel tests in `test_client_workflow.py` execute all seven local recipe methods and verify the build configuration submitted by the resulting objects. |

Give each driver a fresh report path. Run `control.py` and `volume.py` in both `--direction sync` and `--direction async` with `--endpoint sandbox.REGION.aliyuncs.com`. Use `--report PATH` except for `volume.py`, which writes JSON lines to stdout. `team_keys.py` uses `--region`, `--direction` and `--report`. `preview_sandbox.py` takes `--region` and `--output`.

The lifecycle driver exits 1 for a failed operation or check, and 2 for missing fixtures or an unobserved optional case. A terminated instance may leave the list before the probe sees it. The report records this separately from a successful kill and its independent detail check. For production acceptance, review the per-method results and cleanup in the same run, including the installed wheel identity and client location.

For example, the following read-only command writes one JSON line per call to a new report file.

```sh
python tests/live/control.py --endpoint sandbox.cn-hangzhou.aliyuncs.com \
    --direction sync --report preview-reads-sync.jsonl
```

Check the assertion and resource identity recorded for each method. An empty page can verify pagination without exercising item fields. A service rejection records the error path. A POST acknowledgement confirms acceptance, while an independent detail read, file readback or business request verifies the reported effect.

To compare supported operations and their request fields, download the official [Sandbox 2026-08-20 catalog](https://api.aliyun.com/meta/v1/products/Sandbox/versions/2026-08-20/api-docs.json) and run `python -I tests/live/check_pop_catalog.py /path/to/api-docs.json` with the preview wheel installed. It compares the catalog with both public receivers and the private operation table, without making cloud calls. It reports new operations and differences in field location, nested types, integer width, required fields and nullability. CI checks the catalog against its pinned digest and runs this comparison with the installed wheel. Adapter tests separately cover the SDK’s public names, conversions and requests.

### Extended cloud checks

Run from the checkout with the installed wheel. Choose an isolated test Team. The suites create short-lived resources that may incur charges. Run one client at a time against a shared domain. Keep credentials and report files outside the checkout.

```sh
python -I tests/live/extended.py --mode sync --suite all
python -I tests/live/extended.py --mode async --suite all
```

For a focused check, replace `all` with one suite name below. The program emits one JSON line per selected suite. It exits 1 for a failed operation, assertion or cleanup, and 2 for missing configuration when there are no failures. Both modes require separate successful runs. Inspect the reported source lines and resource cleanup flags before rerunning a failed suite.

Use RAM credentials with the [actions for the operations you select](../docs/configuration.md). Set `SANDBOX_ENDPOINT` to the regional POP endpoint for all suites except `domain`. The `reads`, `build`, `git` and `volume` suites also require `SANDBOX_TEAM_ID` and that Team's existing `E2B_API_KEY`. These suites do not create API keys.

| Suite | Additional setup and observable checks |
| --- | --- |
| `reads` | Query CPU monitoring and the Team's active vCPU usage for the preceding 24 complete UTC hours. Use a Team with usage results and access to the `base` template. Check the available templates and both alias lookups against existing and unused names. |
| `build` | Set `SDK_ACCEPTANCE_TEMPLATE_IMAGE` to an accessible Linux image or `SANDBOX_TEMPLATE_ID` to a source template whose image can be reused. Run foreground and background builds, verify readiness and logs, locate the new template by ID, assign and remove a tag and check its target build. Delete both temporary templates by physical ID. |
| `git` | Set `SANDBOX_TEMPLATE_ID` to a ready Linux template with Git, Python 3, an unused port 50005 and no existing `/etc/mcp-gateway/.token`. The test creates a protected instance. It exercises all 19 Git methods using an in-guest repository, a non-default branch and synthetic credentials. It uses root to install a test token and an HTTP listener to check the generated MCP URL, rotation of the token file and a byte round trip. This checks the SDK helpers only. The template does not need a managed MCP gateway. The test waits up to three minutes for real instance metrics, then releases the instance. To use historical samples, set `SANDBOX_METRICS_ID`, `SANDBOX_METRICS_FROM` and `SANDBOX_METRICS_TO` in the same Team. Use RFC 3339 timestamps in UTC. |
| `volume` | Set `SDK_ACCEPTANCE_OSS_BUCKET` and `SDK_ACCEPTANCE_OSS_ENDPOINT`. A temporary read-only volume configuration must appear by name and ID in the Team catalog and disappear after removal. The bucket and its objects remain unchanged. |
| `group` | Set `SDK_TEST_RESOURCE_GROUP_ID` to an accessible group different from the initial one. The test moves a newly created Team, checks its group and deletes the Team. You retain the resource group. |
| `domain` | Set `SDK_TEST_DOMAIN_ENDPOINT` to the POP endpoint for the domain's region, `SDK_TEST_DOMAIN` to an unused wildcard such as `*.sandbox.example.com`, and `SDK_TEST_CERT_FILE` and `SDK_TEST_KEY_FILE` to the matching local PEM files. Prepare both [CNAME records](../docs/custom-domain.md) first. The test creates, reads, lists, updates and deletes its own binding. You retain the DNS records and certificate files. |

### 多规格模板

`SDK_LIVE_TEMPLATE_PROFILES=1 python -m pytest -q tests/live/test_template_profiles_service.py` 使用已有的测试 Team 和镜像。同步用例的默认档为 1 核、2048 MB，环境变量只配置 4 核、12288 MB。异步用例的默认档为 2 核、4096 MB，环境变量包含默认档和 4 核、12288 MB。两个用例均核对只创建了两档，再清除环境变量，用默认模板 ID 启动 4 核、12288 MB 的实例，核对实际规格和命令输出，最后按创建时的 ID 清理资源。

设置 `SANDBOX_TEAM_ID`、`SDK_ACCEPTANCE_TEMPLATE_IMAGE` 及有相应权限的 RAM 凭据。默认使用杭州的 POP 端点。Python 和 Go 测试都可以用 `SANDBOX_ENDPOINT` 指定官方 POP 地域端点，Python 也可用 `SANDBOX_POP_ENDPOINT` 覆盖该值。实例网关由官方 POP 地域端点自动推导，使用自定义 POP 地址时通过 `E2B_API_URL` 提供实例网关。`SANDBOX_API_KEY` 可提供该 Team 的既有 Key。调用方使用自动查找时须有读取既有 Key 的权限。[运行条件及所需权限](../docs/template-profiles.md)
