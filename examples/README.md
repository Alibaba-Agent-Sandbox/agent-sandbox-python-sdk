# Python examples for 0.0.1

Install the candidate SDK from source and configure a RAM identity with access to your team's sandboxes. Set `SANDBOX_POP_ENDPOINT` to the hostname of a region that offers the `2026-12-15` API. Listing teams needs only the SDK. For commands and files, [install the E2B plugin](../README.en.md#create-a-sandbox-from-a-template-and-run-a-command) and use a template running envd. Run these examples from the checkout root. [Install from source](../README.en.md#install-the-candidate-from-source)

| Task | Command or example | Resources and effect |
| --- | --- | --- |
| Create a sandbox, write a file, and run Python | [Quickstart](../README.en.md#create-a-sandbox-from-a-template-and-run-a-command) | Uses an existing second-generation Linux template with Python 3 and releases the instance. |
| Upload and download one file | `python examples/sandbox_files.py report.pdf /tmp/report.pdf downloaded.pdf` | Set `SANDBOX_TEAM_ID` and `SANDBOX_ID`. Connecting can resume the instance and extend its lifetime. The remote path may be overwritten and the local destination must be new. Your sandbox stays in the team. |
| List visible teams | `python examples/list_teams.py` | Requires RAM access to `ListTeams`. Prints the ID and name of each visible team. |

For a custom endpoint, supply the connection details for your instance. [Connection guide](../docs/data.md#手动指定已有实例的连接信息) · [Instance method examples](../docs/data-examples.md) · [Control methods](../docs/control.md)
