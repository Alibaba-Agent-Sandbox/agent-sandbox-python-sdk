# Python examples for 0.0.1

Install the SDK from the `0.0.1` branch and configure the Alibaba Cloud credential chain. Set `SANDBOX_POP_ENDPOINT` to a regional POP hostname that serves version `2026-12-15`. Run commands from the checkout root.

| Task | Command | Resources and effect |
| --- | --- | --- |
| List visible teams | `python examples/list_teams.py` | Requires RAM access to `ListTeams`. Prints the ID and name of each visible team. |
| Upload and retrieve one file | `python examples/sandbox_files.py report.pdf /tmp/report.pdf downloaded.pdf` | Set `SANDBOX_TEAM_ID`, `SANDBOX_ID` and the deployment-confirmed `SANDBOX_ENVD_VERSION` and `SANDBOX_ENVD_URL` of this instance. Connect can resume the instance and extend its lifetime. The remote file may be overwritten and the local destination must be new. The original instance remains in your team. |

Individual calls, including all control operations, their complete parameters and how to read the result, appear in the [control method reference](../docs/control.md). See [instance operations with input and output](../docs/data-examples.md) for command, file and terminal examples and [using local certificates](../docs/README.md#从本地文件上传或更新证书) for domain updates.
