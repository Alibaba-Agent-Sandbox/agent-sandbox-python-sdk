# SDK tests

Run `uv sync --locked --group dev` and `uv run --locked pytest`. The default suite uses local fixtures with test credentials. It covers typed cloud parameters, wire serialization, paging and errors, signed HTTP, the native E2B data protocol and the public SDK workflows. The branch's package version selects its control backend.

Build with `uv build --wheel`, then install the wheel and its locked dependencies into a fresh environment outside the source checkout to repeat the suite. The [verification record](../.agents/evidence/verify/2026-12-02-python-sdk.md) distinguishes this from live cloud operations.
