# Python SDK release branches

GitHub reported both implementation PRs merged on 2026-12-02. Each push workflow then built and tested the installed wheel on Python 3.10 and 3.12.

| Branch | Python package version | Implementation merge | Post-merge CI |
| --- | --- | --- | --- |
| main (default) | 0.0.1rc0 | [PR 1](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/pull/1), 527ea6f | [Both jobs passed](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/actions/runs/46860281169) |
| 0.0.1 | 0.0.1 | [PR 2](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/pull/2), d5d6200 | [Both jobs passed](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/actions/runs/46860296525) |

The verification used the GitHub pull, branch, workflow and job records. The installed-wheel matrix and the current-service and target-gateway results are in the [SDK verification record](2026-12-02-python-sdk.md). Live target Sandbox creation through a deployed target gateway remains open. The delivered artifacts are Git branches and local wheels.
