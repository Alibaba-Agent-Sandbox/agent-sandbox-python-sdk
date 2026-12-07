# Control receipt values and method return verification

Base commit `eb35628185792c64af2c2de4dc2e4b7f307ac3f8`. [Issue 60](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/60).

## Installed package

Built `agent_sandbox_python_sdk-0.0.1rc0-py3-none-any.whl` from the changed source with Git file modes. SHA-256 `dc4a8d5931b9268a09fbb39f6a7bbdaa89d166256257523206a7c791d3c4c3b6`. Installed it with the repository's locked dependencies on Python 3.12.13, then ran `python -I -m pytest -q /path/to/repository/tests` outside the repository. **490 passed**. The full local suite includes transport fixtures. Its pass count measures the installed package.

Compared all 46 control operations against the installed public models. Tests cover ordinary POP results, Template projections, Sandbox create/connect, pagination, body/header precedence and preserved empty strings. Optional business fields such as warm-pool status still distinguish omission from null where their contract allows it. Ran the control generator in check mode.

## Real service

Exercised the installed wheel in Hangzhou with an existing Team API Key and existing RAM credentials. Two fresh second-generation instances covered synchronous and asynchronous deletion. Both returned `{}`, `code is None`, `message is None` and a request ID equal to the response header. Independently queried each deleted instance and received 404.

Used two new uniquely tagged second-generation templates to create warm pools with minimum ready capacity zero. Sync and async creates and reads returned `('200', 'success', True)` when printing `(result.code, result.message, bool(result.request_id))`. Template creation and the warm-pool page also returned these values. Confirmed warm-pool and template deletion using both a new detail request and list absence. No management Key was created or updated. [Sanitized fields, printed Python output and cleanup](./2026-12-07-control-receipts-and-method-returns.json).

The first list probe used a nonexistent `next_page()` and failed in the probe after the create and read checks succeeded. Cleanup ran. A read-only follow-up used `next_items()` and `last_result`. The second full run used that same public API successfully.

TemplateCache.delete has an [earlier sync/async real return](2026-12-07-preview-methods/control.json). That run captured the return type and HTTP status. This change verified its missing-field behavior with the installed package. No new first-generation cache was created. This is a targeted receipt check, not a fresh production acceptance of all methods.

## Method documentation

The handbook has 92 method sections, including all 46 control methods. Checked that each documents its result next to the call. Compared typed fields and nested paths against the SDK, checked the old example blocks and anchors, compiled the Python examples, and rendered the tables with GitHub Flavored Markdown. Independently checked the warm-pool, sandbox deletion, projected resource, page and final-recipe entries.

Repository checks include `python scripts/check_docs.py` and `git diff --check`. The PR checks build and install the wheel on Python 3.10 and 3.12.
