# Repository map

| Path | Purpose |
| --- | --- |
| `src/agent_sandbox_sdk/` | Client and public models, cloud operations, signed transport and the data-plane plugin interface |
| `tests/` | Control contracts, local HTTP and plugin lifecycle tests. The [E2B plugin](https://github.com/Alibaba-Agent-Sandbox/data-plane-plugin/tree/main/e2b/python/1.0.0/tests) owns envd protocol tests. |
| `docs/` | Installation, credentials, control calls and data operations for users |
| `scripts/`, `specs/` | Code and documentation generators, pinned public control specification and provenance |
| `.agents/notes/`, `.agents/evidence/` | Scoped decisions and executed results |
| `.agents/design/`, `.agents/research/` in the design workspace | User-edited design, historical alternatives and source material |
| `VERSION`, `pyproject.toml`, `uv.lock` | Release identity, packaging and locked development dependencies |

Use [AGENTS.md](../AGENTS.md) as the contributor entry point.
