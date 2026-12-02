# Contributing

Read [AGENTS.md](AGENTS.md), the [engineering index](.agents/README.md) and the [definition of done](.agents/definition-of-done.md). Check the owning Git root, branch, status and diff. Work on a scoped branch. Use a Conventional Commit and the [PR template](.github/PULL_REQUEST_TEMPLATE.md), then wait for required checks and review before merging.

Use `uv sync --locked --group dev` followed by `uv run --locked pytest`. Build with `uv build --wheel`, install the wheel outside the source checkout and exercise the public imports and calls. Run `python scripts/check_docs.py` when changing documentation. Product tests must not import research snapshots.

Keep user documentation in `docs/`. Internal decisions and actual test evidence belong in `.agents/`. Preserve original contracts, prior evidence and third-party notices. A static signature match, a local HTTP test, a published wheel and a verified cloud operation are different outcomes.
