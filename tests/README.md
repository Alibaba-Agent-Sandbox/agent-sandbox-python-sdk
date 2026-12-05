# SDK tests

Run `uv sync --locked --group dev` and `uv run --locked pytest`. The default suite uses local fixtures with test credentials. It covers typed cloud parameters, wire serialization, paging and errors, signed HTTP, the native E2B data protocol and the public SDK workflows. The signed HTTP cases use the current POP backend and the Sandbox lifecycle cases use its Team-key routes. The public signature checks use the projected control contract. Set `SDK_TEST_OPENAPI` to independently compare with the original document.

Build with `uv build --wheel`, then install the wheel and its locked dependencies into a fresh environment outside the source checkout to repeat the suite. The [verification record](../.agents/evidence/verify/2026-12-02-python-sdk.md) distinguishes this from live cloud operations.

## Method acceptance

The offline suite sends every published control operation through the branch's transport or its documented refusal. Native data tests drive the actual commands, PTY and filesystem objects against independent HTTP and Connect fixtures. Result bodies, callbacks, streams, filters, credential boundaries and error behavior have separate assertions.

### Preview on the real service

Run these scripts with the Python interpreter that has the preview wheel installed. Select a region and Team you may use. The POP probes use the official RAM credential chain. Pass a new path to each report argument so that earlier observations remain available.

| Script | Inputs and actions |
| --- | --- |
| `tests/live/control.py` | For read-only resource queries, pass `--endpoint`, `--direction sync` or `async`, and `--report`. To query a known template, set `SDK_ACCEPTANCE_READ_TEAM_ID` and `SDK_ACCEPTANCE_READ_TEMPLATE_ID` together. With `--owned-team`, it creates a uniquely named Team, changes its quota and verifies cleanup. With `--owned-snapshot`, set `SDK_ACCEPTANCE_OWNED_TEAM_ID`, `SDK_ACCEPTANCE_OWNED_SANDBOX_ID` and `SDK_ACCEPTANCE_SNAPSHOT_NAME` for a running disposable MicroVM and a fresh snapshot name. The probe waits for the named snapshot and deletes it. The owner maintains the source instance. |
| `tests/live/team_keys.py` | Use an account authorized to create a disposable Team, manage its Keys, use the regional `base` sandbox and clean up that Team’s templates. Install the official fixture-management client in the probe environment with `python -m pip install alibabacloud_sandbox20260820==1.5.5`. Pass `--region`, `--direction sync` or `async`, a new `--report` and `--confirm-long-lived-key-changes`. The probe tests rename, rotation, old/new Sandbox authentication, deactivation and deletion. On the empty Team it then tests opt-in key issuance, a private instance, a binary round trip and cleanup. If the service provisions a Team-local base template, the probe compares the pre-create list with its ID, Team identity, creation time and the owned instance before removal. Each report includes UTC, redacted response fields and independent checks. |
| `tests/live/volume.py` | Provide `SDK_ACCEPTANCE_READ_TEAM_ID`, `SDK_ACCEPTANCE_OSS_BUCKET` and `SDK_ACCEPTANCE_OSS_ENDPOINT` for a Team and existing bucket in the selected region. Pass `--endpoint` and `--direction`. The probe creates a uniquely named read-only OSS volume configuration, verifies its ID and configuration, changes its bucket path, re-reads it, then deletes the configuration and checks the filtered list and detail. The existing bucket and objects remain with their owner. |
| `tests/live/preview_sandbox.py` | Set `SDK_ACCEPTANCE_READ_TEAM_ID` and the matching existing `E2B_API_KEY`. RAM must be able to read that Team’s key for the preflight comparison. Use `--region`, `--output` and `--mode explicit-sync` or `auto-async`. Each mode creates a private `base` instance, exercises its lifecycle and checks deletion. The network check changes egress on that instance and samples an HTTPS request before, during and after the change. |
| `tests/live/template_resources.py` | Set `SDK_ACCEPTANCE_READ_TEAM_ID` and `SDK_ACCEPTANCE_OWNED_TEMPLATE_ID` to a Team and a **dedicated, unused** template. Pass `--resource cache` for a generation-one template or `--resource warm-pool` for a warm-pool-enabled generation-two template, plus `--direction`, `--endpoint` and a new `--report` path. The test creates a cache and waits for readiness, or provisions a pool, changes its target from zero to one and waits for one ready sandbox. It deletes the resource and checks both detail and list. The template remains with its owner. Run one mode at a time on this template. Use `--wait 900` to give each transition a longer observation window when capacity is queued. |
| `tests/live/envd_current.py` | Set matching regional `E2B_API_URL`, `E2B_DOMAIN` and `E2B_API_KEY`, then pass `--output-dir`. The probe creates and deletes one private instance. It uses `base` by default. To test another runtime, pass `--template-id TEMPLATE_ID` for an existing template available to your Team. Workers run on the machine launching the probe and use the returned instance connection. For a same-region measurement, launch from a client in the instance's region. The output directory contains the reported envd version and separate sync and async method results. Each case records the type and `repr` of its actual return or a named projection. It also checks the resulting file, process or terminal behavior. On failure the report identifies the local case frames, including setup and cleanup. A protected URL is represented by its query parameter names. |

For example, the following read-only command writes one JSON line per call to a new report file.

```sh
python tests/live/control.py --endpoint sandbox.cn-hangzhou.aliyuncs.com \
    --direction sync --report preview-reads-sync.jsonl
```

Check the assertion and resource identity recorded for each method. An empty page can verify pagination without exercising item fields. A service rejection records the error path. A POST acknowledgement confirms acceptance, while an independent detail read, file readback or business request verifies the reported effect.
