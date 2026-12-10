# Profile final review verification

Date: 2026-12-10. Scope: local fixtures, generated contracts, documentation, and the built Python wheel. No new cloud resource was created.

| Check | Result |
| --- | --- |
| `UV_PROJECT_ENVIRONMENT=/tmp/sdk-profile-final-python-venv uv run --locked python scripts/generate_control_sdk.py --check` | PASS: 37 public control operations, 14 sync/async resource classes. |
| `UV_PROJECT_ENVIRONMENT=/tmp/sdk-profile-final-python-venv uv run --locked python scripts/check_docs.py` | PASS: 124 Markdown files, 525 local links/anchors. The original research pack is absent, so upstream regeneration checks were not run. |
| `UV_PROJECT_ENVIRONMENT=/tmp/sdk-profile-final-python-venv uv run --locked pytest -q` | PASS: 565 passed, 2 skipped. The skipped tests require explicit hosted-service configuration. |
| `UV_PROJECT_ENVIRONMENT=/tmp/sdk-profile-final-python-venv uv build --wheel` | PASS: built `dist/agent_sandbox_python_sdk-0.0.1rc0-py3-none-any.whl`. |
| Installed-wheel pytest from `/tmp` | PASS: 565 passed, 2 skipped. The wheel was installed over the editable package and tests ran outside the checkout. |

The previous `test_preview_pop.py` expectations assumed that the SDK filled a logical page by reading additional service pages. They were updated to assert one service page per `next_items()` call, preservation of the real cursor, and repeated-cursor detection on the next page. The multi-size lifecycle tests cover default-ID selection, grouped short pages, and operation-level errors.

Limitations: this record does not claim a new hosted-service acceptance run. Historical cloud evidence remains attached to its own revisions and artifacts.
