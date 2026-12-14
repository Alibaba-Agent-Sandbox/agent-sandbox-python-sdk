# Contributing

## Report an issue

Search the existing issues for the same behavior. For an SDK bug, include the source branch or commit, installed package version, Python version, region, and whether the call was synchronous or asynchronous. Provide a minimal example, the expected result, and the observed result or error code. Remove credentials, signed URLs, private keys and customer data from code and logs before sharing them. [Project issues](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues)

## Prepare a change

Start preview contributions on a topic branch from `main`. Put instructions for using the current SDK in `docs/` and design proposals in `.agents/design/`. Add a regression test for a behavior change and summarize checks in the pull request. Keep detailed run logs outside the checkout or as CI artifacts. [Design guide](.agents/design/AGENTS.md) · [Contributor instructions](AGENTS.md) · [Engineering records](.agents/README.md) · [Definition of done](.agents/definition-of-done.md)

Follow the [API forwarding rules](AGENTS.md#keep-business-rules-in-the-api). For changes to validation, use a value outside the known examples and verify the actual request and response through the public method.

Organize the user guide and method reference by the same tasks as the [Go SDK](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-go-sdk/blob/main/docs/README.md). Edit the corresponding resource page under `docs/` and link new tasks from the [guide index](docs/README.md). Document this language’s callable parameters, return types, error handling and examples. Label observed output with its source language when the distinction matters.

Use `python scripts/check_user_guide_parity.py . /path/to/matching-go-sdk` to check the paired user guides against both public method sets. Use the same service version in both checkouts. Run `python scripts/check_user_guide_fields.py . /path/to/matching-go-sdk` to check control input and response tables and the Python data method parameters.

The public checkout includes the projected control API and generator. Run `python scripts/generate_control_sdk.py --check` to verify methods, models and stubs. The original API is needed only to verify or replace the projection. For a change to a generated contract, identify the affected operation in an issue or pull request so maintainers can reproduce the generation step. [Generator inputs](scripts/README.md)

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
