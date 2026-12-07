# Clarify migration outcomes and repair the installed-wheel envd probe verification

On CPython 3.10.20 and 3.12.15, `uv sync --locked --group dev`, `uv build --wheel`, and installation into an isolated environment preceded `python -I -m pytest -q <checkout>/tests` outside the source tree. 192 tests passed on each interpreter. Wheel SHA-256: `b0728a062e1919f1d0787347d140e8721d6edbabcc69983240c0d2a34576cf92`.

- The migration table retains all 28 original method or constructor entries in the same order and two columns, four compilable Python blocks and the captured `Sandbox 201` output. The guide is byte-identical to the December candidate revision prepared in this change.
- The one duplicate navigation page had no inbound link in tracked Markdown. User guides and public SDK sources on this branch did not change contract.
- The older target has actual legacy receipt flags and two operations with empty successes. The cleanup does not remove its decoder paths. Its envd probe now records the real health status and accepts the 200 and 204 observed across the two runtime generations in historical runs.

An initial isolated run exposed six pre-I/O fixture failures across the three workers, three SDK artifacts and two calling modes. A rerun after matching the receipt to the installed model bound all 18. In the first live probe the older worker did not record its health status under the key used by the reporter. In the final probe all 18 combinations called the same owned Hangzhou base instance (envd 0.5.2). `is_running()` returned `True`, the authenticated health request returned 200, `files.write` returned `WriteInfo`, and `files.read(..., format="bytes")` returned `bytearray(b'sdk cleanup\n')`. Both test instances were deleted (204) and independently read back as 404. Target workers use a local control receipt with real current-service instance credentials.

The maintained documentation and local links passed `python scripts/check_docs.py`. Historical research-pack regeneration was skipped in the isolated source checkouts.

The source and artifact comparisons, cloud reads and owned-instance checks are scoped to these changes. [Method qualification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/5) tracks the broader service coverage.
