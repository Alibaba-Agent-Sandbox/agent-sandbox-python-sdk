# SDK tests

Run `uv sync --locked --group dev` and `uv run --locked pytest`. The default suite uses local fixtures with test credentials. It covers typed cloud parameters, wire serialization, paging and errors, signed HTTP, the native E2B data protocol and the public SDK workflows. The branch's package version selects its control backend.

Build with `uv build --wheel`, then install the wheel and its locked dependencies into a fresh environment outside the source checkout to repeat the suite. The [verification record](../.agents/evidence/verify/2026-12-02-python-sdk.md) distinguishes this from live cloud operations.

## Method acceptance

The offline suite sends every published control operation through the branch's transport or its documented refusal. Native data tests drive the actual commands, PTY and filesystem objects against independent HTTP and Connect fixtures. Result bodies, callbacks, streams, filters, credential boundaries and error behavior have separate assertions.

### Preview on the real service

Run these scripts with the Python interpreter that has the preview wheel installed. Select a region and Team you may use. The POP probes use the official RAM credential chain. Pass a new path to each report argument so that earlier observations remain available.

| Script | Inputs and actions |
| --- | --- |
| `tests/live/control.py` | For read-only resource queries, pass `--endpoint`, `--direction sync` or `async`, and `--report`. To query a known template, set `SDK_ACCEPTANCE_READ_TEAM_ID` and `SDK_ACCEPTANCE_READ_TEMPLATE_ID` together. With `--owned-team`, it creates a uniquely named Team, changes its quota and verifies cleanup. With `--owned-snapshot`, set `SDK_ACCEPTANCE_OWNED_TEAM_ID`, `SDK_ACCEPTANCE_OWNED_SANDBOX_ID` and `SDK_ACCEPTANCE_SNAPSHOT_NAME` for a running disposable MicroVM and a fresh snapshot name. The probe waits for the named snapshot and deletes it. The owner maintains the source instance. |
| `tests/live/volume.py` | Provide `SDK_ACCEPTANCE_READ_TEAM_ID`, `SDK_ACCEPTANCE_OSS_BUCKET` and `SDK_ACCEPTANCE_OSS_ENDPOINT` for a Team and existing bucket in the selected region. Pass `--endpoint` and `--direction`. The probe creates a uniquely named read-only OSS volume configuration, verifies its ID and configuration, changes its bucket path, re-reads it, then deletes the configuration and checks the filtered list and detail. The existing bucket and objects remain with their owner. |
| `tests/live/preview_sandbox.py` | Set `SDK_ACCEPTANCE_READ_TEAM_ID` and the matching existing `E2B_API_KEY`. RAM must be able to read that Team’s key for the preflight comparison. Use `--region`, `--output` and `--mode explicit-sync` or `auto-async`. Each mode creates a private `base` instance, exercises its lifecycle and checks deletion. The network check changes egress on that instance and samples an HTTPS request before, during and after the change. |
| `tests/live/envd_current.py` | Set matching regional `E2B_API_URL`, `E2B_DOMAIN` and `E2B_API_KEY`, then pass `--output-dir`. This probe creates its own private `base` instance through the current service, binds the installed SDK to the returned data connection, exercises synchronous and asynchronous envd methods and checks cleanup. |

For example, the following read-only command writes one JSON line per call to a new report file.

```sh
python tests/live/control.py --endpoint sandbox.cn-hangzhou.aliyuncs.com \
    --direction sync --report preview-reads-sync.jsonl
```

Check the assertion and resource identity recorded for each method. An empty page can verify pagination without exercising item fields. A service rejection records the error path. A POST acknowledgement confirms acceptance, while an independent detail read, file readback or business request verifies the reported effect.
