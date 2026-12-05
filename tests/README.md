# SDK checks

Install locked dependencies with `uv sync --locked --group dev`. Run `uv run --locked pytest` for offline contracts and `python scripts/check_docs.py` for documentation and regeneration checks. CI builds a wheel, installs it over the editable installation and executes the suite outside the checkout on Python 3.10 and 3.12.

The control route fixtures cover the 46 operations exposed by the SDK for the 2026-12-15 contract. Requests travel over signed local HTTP in both sync and async modes. The checks compare business arguments, path, query and body, parsed objects, bound handles, paging and errors. The scope test verifies that SDK resource bindings and type declarations omit custom domains, resource group and tag management, metrics and resource usage. E2B data checks use local HTTP and Connect protocol fixtures.

To check method availability, argument names, locations and required fields directly against the original service file, run
`SDK_TEST_OPENAPI="/path/to/openapi (3).json" python -m pytest tests/test_target_contract.py`.
The default suite reads the public copy in this repository. Both checks run offline.

## Real deployment checks

Use an installed wheel, the standard Alibaba Cloud RAM credential chain and an endpoint serving the matching API version. `tests/live/control.py --help` describes the read-only checks and explicit write scenarios on owned Teams, quotas or snapshots. Give the read-only run `SDK_ACCEPTANCE_READ_TEAM_ID` to include scoped reads even when the Team list is empty. Each invocation writes its own sanitized JSON-lines report to a new file. Check the status and service error on each line.

`tests/live/target_sandbox.py` exercises creation, detail, connection, native file write/read and command execution, then deletes its own instance and independently reads its terminal state. Supply a Team and template for testing, the confirmed envd version and a route pattern supplied by that deployment. Run the two modes separately.

```sh
python tests/live/target_sandbox.py --endpoint "$SANDBOX_POP_ENDPOINT" \
  --team-id "$SANDBOX_TEAM_ID" --template-id "$SANDBOX_TEMPLATE_ID" \
  --envd-version "$SANDBOX_ENVD_VERSION" --envd-origin "$SANDBOX_ENVD_ORIGIN" --mode sync
```

`tests/live/envd_current.py` exercises a current Express instance using an explicitly configured Team API Key. An optional target worker adapts the instance data credentials to a local test envelope. These runs measure only the guest protocol. Production acceptance of the target control-to-data flow requires a real POP creation or connection response. [Release-specific verification](../.agents/evidence/verify/2026-12-04-target-control.md)
