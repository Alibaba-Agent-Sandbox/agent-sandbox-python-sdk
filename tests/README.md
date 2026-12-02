# SDK tests

Run `uv sync --locked --group dev` and `uv run --locked pytest`. The default suite uses local fixtures with test credentials. It covers typed cloud parameters, wire serialization, paging and errors, signed HTTP, the native E2B data protocol and the public SDK workflows. The branch's package version selects its control backend.

Build with `uv build --wheel`, then install the wheel and its locked dependencies into a fresh environment outside the source checkout to repeat the suite. The [verification record](../.agents/evidence/verify/2026-12-02-python-sdk.md) distinguishes this from live cloud operations.

## Method acceptance

The offline suite sends every published control operation through the branch's transport or its documented refusal. Native data tests drive the actual commands, PTY and filesystem objects against independent HTTP and Connect fixtures. Result bodies, callbacks, streams, filters, credential boundaries and error behavior have separate assertions.

Use `tests/live/control.py --help` for real POP reads or an explicitly owned disposable Team and quota. `tests/live/envd_current.py --help` runs data methods on an owned current-service Sandbox and supports a second installed target Python. The target worker uses the real instance data service through a local target-shaped connection envelope. Target POP control deployment requires separate verification.

`tests/live/preview_sandbox.py --help` exercises explicit and RAM-resolved existing Team keys, current Sandbox methods and cleanup. It does not create or rotate management keys.
