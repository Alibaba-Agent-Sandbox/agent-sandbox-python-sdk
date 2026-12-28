# Python SDK Preview.2 candidate verification

The release content was built by `uv 0.11.28` from Git archive
`c9aff809696c6ddf02682aa98ee31fb73ad7989b`. The installed file was
`agent_sandbox_python_sdk-0.0.1rc2-py3-none-any.whl`, SHA-256
`13c01c2087a0f3e0c436ed0b579453b584669282619b2af3cf27e2be2cec1d0b`.

| Check | Observed result |
| --- | --- |
| Locked dependency sync and installed suite on Python 3.10.20 | `uv sync --locked --group dev --no-install-project` and `uv pip install --no-deps` passed. `python -I -m pytest -q -rs` from outside the source tree passed 1319 tests with two opt-in hosted template profile tests skipped. |
| Same wheel on Python 3.12.13 | Dependency sync and install passed. The same suite passed 1319 tests with the two hosted profile tests skipped. An upstream signing dependency emitted deprecation warnings. |
| Documentation and generated contracts | `scripts/check_docs.py`, fixed regional template projection and the supplied 2026-12-15 control source comparison passed. The standalone documentation check reported the absent optional research pack. |
| Public Hangzhou lifecycle with an existing Team key | Independently ran the sync and async creation, binary write, command, reconnection and binary read workflow. Each created with HTTP 201, reconnected with 200, deleted with 204, and returned 404 on independent detail. No marked instances remained. |
| Opt-in Hangzhou template profiles | Ran the skipped sync and async cases against the same wheel with a ready regional image. Both created two template sizes, launched the requested alternative and verified instance resources and command output. Cleanup confirmed four template IDs and two instance IDs returned 404, with no matches for their tags or metadata. |
| Bilingual README quickstart in a fresh consumer environment | Resolved normal package dependencies and installed the same wheel. The two Python snippets were identical. Running the unmodified snippet printed the documented output. The independent Hangzhou detail request returned 404 after cleanup. |

Public service deduplication, private L4/TCP and post-tag installation are
outside these observations. The cloud calls reused an existing authorized
Team key and did not issue or change a key.
