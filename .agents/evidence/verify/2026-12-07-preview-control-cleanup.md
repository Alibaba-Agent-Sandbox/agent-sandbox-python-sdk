# Simplify the preview POP signer and model conversion verification

On CPython 3.10.20 and 3.12.15, `uv sync --locked --group dev`, `uv build --wheel`, and installation into an isolated environment preceded `python -I -m pytest -q <checkout>/tests` outside the source tree. 432 tests passed on each interpreter. Wheel SHA-256: `3a4643058c846d734b945ae5725b182099dc406f4f334a2213b1fbed5eccf56b`. The suite also used the supplied `openapi (3).json` as its reference (SHA-256 `975a5c6fc57a4cb2681defcb11b06ea3768c1d6189b1ac3184aa0f51dd9cd170`).

- Against the original preview transport, 33 native operations × four query sets × AK/STS produced identical signed URLs, headers and request bytes with fixed dates and nonces (264 comparisons). Arrays, objects, booleans, Unicode and reserved characters were exercised.
- The 189 removed names all equal the existing conversion result. Per-model wire mappings, public exports, 92 sync/async control signatures and type stubs agree with the baseline. The original OpenAPI projection and generated sources reproduced.
- A real RAM identity ran `client.Team.list(max_results=1).next_items()` synchronously and asynchronously in Hangzhou. Each returned a `list` containing one `TeamInfo` in a `TeamPage`, HTTP 200. `Snapshot.list` using that Team, one resource tag and a page limit returned `[]` in a `SnapshotPage`, HTTP 200, in both modes.

An initial isolated run exposed six pre-I/O fixture failures across the three workers, three SDK artifacts and two calling modes. A rerun after matching the receipt to the installed model bound all 18. In the first live probe the older worker did not record its health status under the key used by the reporter. In the final probe all 18 combinations called the same owned Hangzhou base instance (envd 0.5.2). `is_running()` returned `True`, the authenticated health request returned 200, `files.write` returned `WriteInfo`, and `files.read(..., format="bytes")` returned `bytearray(b'sdk cleanup\n')`. Both test instances were deleted (204) and independently read back as 404. Target workers use a local control receipt with real current-service instance credentials.

The maintained documentation and local links passed `python scripts/check_docs.py`. Historical research-pack regeneration was skipped in the isolated source checkouts.

The source and artifact comparisons, cloud reads and owned-instance checks are scoped to these changes. [Method qualification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/5) tracks the broader service coverage.
