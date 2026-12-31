# Preview API fidelity, multi-size consistency and guide cleanup

Status: implemented

## Problem

Pre-`v0.0.1-preview.3` review against the regional POP (`2026-08-20`) and Express instance gateway APIs ([Issue #197](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/197), paired with [Go SDK Issue #110](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-go-sdk/issues/110)) identified six categories of client-side restrictions, special cases, and outdated documentation commentary:

1. `Template.exists` and `Template.alias_exists` returned `False` on gateway HTTP `404` without checking SDK-managed `abx_<name>_..._d` multi-size templates when RAM credentials were available; bound `sb.connect()` overwrote an already-normalized handle's `(template_id, template_name)` with the raw `abx_<name>_...` identifier returned by the gateway; and sparse `ListTemplates` responses omitting `runtimeConfig` were only hydrated via `GetTemplate` during `Sandbox.create`, leaving `Template.list`, `Template.get_info`, `Template.update`, `Template.delete`, `Template.create` collision checks, and `Sandbox.list` vulnerable to missing size fields.
2. Client-side regexes and response checks rejected valid service evolution: `_INSTANCE_ID` forbade underscores and `>63`-character IDs; `_parse_envd_version` and `ConnectionOptions.override` rejected 2-part/4-part Semver pre-release/build `envdVersion` values (or parsed `X.Y.Z-N` as a PEP-440 post-release instead of a pre-release); `PreviewTeamKeys` rejected Teams with `>1` active API keys and failed on future non-`"active"` key status strings; `Sandbox.update` rejected HTTP `200` JSON receipts; generated output schemas injected `not: {"required": [writeOnly]}` poison-pill assertions; and `Sandbox.get_metrics` raised `KeyError: 'timestampUnix'` when `timestampUnix` was omitted alongside a valid `timestamp`.
3. Keyed `Sandbox.create(template_name=..., idempotency_key=...)` failed when RAM signing credentials were unavailable instead of falling back to direct `POST /sandboxes {"templateName": ...}`.
4. `Template.create` silently injected `"generation": 2` on ordinary templates when `runtime_config.sandbox_config.generation` was omitted instead of letting the service apply its default generation.
5. `_team_key_resources._snapshot` only normalized `snapshotID`, leaving `teamID`, `sourceSandboxID` / `sandboxID`, `resourceGroupID`, and `userID` unmapped in Team-Key-only snapshot operations.
6. User guides and `examples/README.md` still documented the single-active-key limit, client-injected `generation: 2`, outdated `template_name` permission wording, and temporary single-region backend observations.

## Decision

Align all six areas strictly with observable API contracts while preserving official-gateway credential trust boundaries and full parity with the Go SDK.

## API Design

- **`Template.exists` / `Template.alias_exists` (`_team_key_resources.py`)**: After gateway `GET /templates/aliases/{name}` returns `404` (excluding pure Team-Key views where `_use_team_key_resources` is true), check `_find_template(..., managed_only=True, selecting_size=False)` under a single shared `request_timeout` deadline. Wrap `httpx.TransportError` and `_DeadlineExceeded` into `CloudApiError`, and return `False` when no managed family matches, when RAM signing credentials are unavailable, or when POP returns HTTP `400`, `401`, or `403`.
- **Bound `sb.connect()` & sparse `ListTemplates` hydration (`client.py`, `_native_profiles.py`)**: When refreshing an existing handle in place whose `template_name` is already normalized to `<name>` and the refreshed receipt reports `abx_<name>_<cpu>_<mem>[_d]`, preserve `(template_id, template_name)` without extra POP calls. Hydrate valid-tagged sparse `abx_` rows via `_selection_candidate` (`GetTemplate`) across `_members`, `_list_templates`, and `_create` collision checks (skipping `404` rows concurrently deleted during read-only/collision scans).
- **Client validation & response tolerance (`_data.py`, `_connection_options.py`, `_client_options.py`, `_preview_keys.py`, `_preview_control.py`, `_metrics_http_client.py`, `scripts/generate_control_sdk.py`)**:
  - Allow underscores and arbitrary length in `_INSTANCE_ID` while keeping official gateway suffix matching restricted to `(?:sandbox|e2b\.fc)\.aliyuncs\.com` so RAM Team-Key auto-lookup never extends to untrusted multi-tenant `*.aliyuncs.com` origins (custom `https://api.<domain>` endpoints continue to route automatically when configured with an explicit `api_key`).
  - Use `_parse_envd_version` in both `ConnectionOptions.override` and `_bind_data`, accepting 2+ numeric segments, Semver `-prerelease`/`+build` suffixes, and compact PEP-440 `a`/`b`/`rc` suffixes with consistent pre-release ordering (`0.6.2-1 < 0.6.2 <= 0.6.2.1-rc.1`).
  - Iterate all active, non-expired Team API key candidates in order and return the first readable plaintext key from `DescribeApiKey`; treat non-`"active"` non-empty status strings as non-active (`False`).
  - Accept HTTP `200` `{}` acknowledgements and validated HTTP `200` sandbox records (filtered via `_receipt_fields`) on `Sandbox.update` alongside HTTP `204`; remove `not: {"required": [writeOnly]}` from generated output schemas while keeping `writeOnly` properties omitted from typed model fields; backfill omitted `timestampUnix` on HTTP `200` metrics samples when `timestamp` is present.
- **Keyed `Sandbox.create`, omitted `generation`, and Team-Key `Snapshot` aliases (`_native_profiles.py`, `_preview_templates.py`, `_team_key_resources.py`)**:
  - Fall back to direct `POST /sandboxes {"templateName": ...}` on keyed `Sandbox.create` when RAM signing credentials are unavailable (`_CredentialLookupFailed`, `_MissingSigningCredential`) as well as POP HTTP `400`, while continuing to fail fast on POP `401`/`403` when RAM credentials are configured.
  - Stop injecting `"generation": 2` in `_preview_templates._write_body` when `generation` is omitted.
  - Normalize `teamID -> teamId`, `sourceSandboxID` / `sandboxID -> sourceSandboxId` (with deterministic `sourceSandboxId` > `sourceSandboxID` > `sandboxID` precedence), `resourceGroupID -> resourceGroupId`, and `userID -> userId` on non-null values in `_team_key_resources._snapshot`.
- **Documentation (`README*.md`, `docs/*.md`, `examples/README.md`)**: Update key-selection, `generation`, `Template.exists`, `Sandbox.create`, and `Sandbox.update` descriptions, and replace temporary single-region backend anecdotes with API-contract guidance.

## Alternatives considered

Broadening `_official_gateway_region` and `_REGIONAL_DOMAIN` to wildcard `(?:[a-z0-9-]+\.)+aliyuncs\.com` was rejected during adversarial review because multi-tenant Alibaba Cloud domains (such as FC or OSS subdomains) share `*.aliyuncs.com` and could otherwise trigger automatic RAM Team-Key resolution on derived clients without an explicit `api_key`; `same_custom` already supports arbitrary `https://api.<domain>` gateways safely when `api_key` is supplied.

## Dependencies

Uses existing `Sandbox/2026-08-20` POP operations and regional Express gateway routes. Matched Go SDK changes are tracked in https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-go-sdk/issues/110 and consume the updated `tests/fixtures/control_routes.tsv` wire fixture after this change lands on `main`.

## Test Strategy

Run `scripts/check_docs.py`, `scripts/generate_control_sdk.py --check`, `scripts/project_native_templates.py specs/sandbox-api.json --check`, `tests/live/check_pop_catalog.py`, build and install the wheel outside the source checkout, run the full sync/async `pytest` suite (including `tests/test_api_fidelity_regressions.py`), run all Go contract/guide/data parity checks, and execute end-to-end live cloud verification with multi-active Team API keys, omitted `generation`, managed multi-size `Template.exists`, `Sandbox.create(template_name)` -> `sb.connect()`, Team-Key snapshots, and verified zero-residue cleanup.

## Acceptance criteria

All six items pass unit/regression tests in the installed wheel (`1329 passed`), documentation and cross-repository parity gates pass, and live end-to-end verification confirms cloud compatibility with zero leftover resources.
