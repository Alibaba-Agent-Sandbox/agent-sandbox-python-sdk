# Contributing

## Report an issue

Search the existing issues for the same behavior. For an SDK bug, include the source branch or commit, installed package version, Python version, region, and whether the call was synchronous or asynchronous. Provide a minimal example, the expected result, and the observed result or error code. Remove credentials, signed URLs, private keys and customer data from code and logs before sharing them. [Project issues](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues)

## Prepare a change

Use `main` for the preview that talks to the current Alibaba Cloud service. Use the `0.0.1` branch for changes to the Team-scoped target Template and Sandbox APIs. Create a topic branch from the version you intend to change. Put user-facing guidance in `docs/`, add a regression test for a behavior change, and record the checks you actually ran under `.agents/`. [Contributor instructions](AGENTS.md) · [Engineering records](.agents/README.md) · [Definition of done](.agents/definition-of-done.md)

The public checkout contains the compiled control contracts needed to build and test the SDK. Regenerating them also requires the original design and API inputs held in the design workspace. For a change to a generated contract, identify the affected operation in an issue or pull request so maintainers can reproduce the generation step. [Generator inputs](scripts/README.md)

## Run the checks

From the repository root, use Python 3.10 or later and uv (CI pins `0.11.28`). The default test suite uses local fixtures and can run without cloud credentials.

```sh
uv sync --locked --group dev
uv run --locked python scripts/check_docs.py
uv run --locked pytest
uv build --wheel
```

CI also installs the built wheel over the editable package and runs pytest from outside the checkout on Python 3.10 and 3.12. The documentation check reports when optional comparisons with the original design inputs are skipped. When you test a cloud operation, record the region, observed behavior and cleanup of resources you created. [CI workflow](.github/workflows/sdk.yml) · [Cloud test instructions](tests/README.md)

## Submit a pull request

Use a Conventional Commit such as `docs: clarify preview credentials`. Open the pull request against the corresponding base branch, link an existing issue where applicable, and describe the user-visible change, validation and remaining limits. [Pull request template](.github/PULL_REQUEST_TEMPLATE.md)
