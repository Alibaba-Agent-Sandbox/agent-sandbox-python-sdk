# Contributing

Edit control examples and field descriptions in `scripts/render_control_reference.py` and regenerate the resource pages with `python scripts/render_control_reference.py`. Follow the [API forwarding rules](AGENTS.md#keep-business-rules-in-the-api).

## Report an issue

Search the existing issues for the same behavior. For an SDK bug, include the source branch or commit, installed package version, Python version, region, and whether the call was synchronous or asynchronous. Provide a minimal example, the expected result, and the observed result or error code. Remove credentials, signed URLs, private keys and customer data from code and logs before sharing them. [Project issues](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues)

## Prepare a change

Use `main` for the preview that talks to the current Alibaba Cloud service. Use the `0.0.1` branch for changes to the 2026-12-15 POP control APIs. Create a topic branch from the version you intend to change. Put user-facing guidance in `docs/`, add a regression test for a behavior change, and report executed checks in the pull request, with detailed results in CI or outside the checkout. [Contributor instructions](AGENTS.md) · [Engineering records](.agents/README.md) · [Definition of done](.agents/definition-of-done.md)

Use `python scripts/check_user_guide_parity.py . /path/to/matching-go-sdk` to check the paired user guides against both public method sets. Use the same service version in both checkouts. Run `python scripts/check_user_guide_fields.py . /path/to/matching-go-sdk` to compare each control method’s parameter and response-field tables.

The public checkout includes the control contract used by the generator. Run `python scripts/generate_control_sdk.py --check` to compare it with the generated models, methods and signatures. For an API revision, record the original source digest and identify the operations and business fields that changed. [Generator inputs](scripts/README.md)

## Run the checks

From the repository root, use Python 3.10 or later and uv (CI pins `0.11.28`). The default test suite uses local fixtures and can run without cloud credentials.

```sh
uv sync --locked --group dev
uv run --locked python scripts/check_docs.py
uv run --locked pytest
uv build --wheel
```

CI also installs the built wheel over the editable package and runs pytest from outside the checkout on Python 3.10 and 3.12. The documentation check reports when optional comparisons with the original design inputs are skipped. When you test a cloud operation, record the region, observed behavior and cleanup of resources you created. [CI workflow](.github/workflows/sdk.yml) · [Cloud test instructions](tests/README.md)

Test the installed host with `python -I scripts/check_control_install.py` in a clean environment. Run optional integrations separately. The [E2B plugin project](https://github.com/Alibaba-Agent-Sandbox/data-plane-plugin/tree/main/e2b/python/1.0.0) owns the guest protocol and its tests. Install the candidate host wheel over the pinned host in a separate plugin test environment before running those tests.

For cross-language comparisons the workflow uses an archive of the pinned Go revision. Apply `scripts/go-plugin-parity.patch` only to that temporary archive. It directs the existing Python inspections to the selected plugin and compares the three connection options on its constructor. Use the integration environment for these checks. The control routes, field positions, Go source and reference operation lists stay unchanged.

## Submit a pull request

Use a Conventional Commit such as `docs: clarify preview credentials`. Open the pull request against the corresponding base branch, link an existing issue where applicable, and describe the user-visible change, validation and remaining limits. [Pull request template](.github/PULL_REQUEST_TEMPLATE.md)
