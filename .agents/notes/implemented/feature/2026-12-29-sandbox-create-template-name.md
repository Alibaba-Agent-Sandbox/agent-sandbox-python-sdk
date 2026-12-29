# Sandbox creation template_name forwarding and managed-default fallback

Status: implemented

## Problem

In the preview `Sandbox.create` / `AsyncSandbox.create` adapter, `_create_body` previously rewrote `templateName` into the wire field `templateID`, causing gateways that distinguish `templateName` (including direct container image references and ordinary template names) from `templateID` / snapshot identifiers to reject valid `template_name` inputs. In addition, `_native_profiles` used a `":" in name` character heuristic to skip POP lookups, issued two upfront POP `ListTemplates` requests on every unkeyed `template_name` without `:`, rejected valid non-managed names locally when `idempotency_key` was combined with RAM credentials, and skipped valid managed defaults if `ListTemplates` omitted `runtimeConfig`.

## Decision

Keep `templateName` as `"templateName"` on `POST /sandboxes`, remove all `:` / `/` character heuristics from `Sandbox.create`, try direct gateway creation first on unkeyed `template_name` calls without `cpu`/`memory_size` (falling back to a single `abx_<name>_` POP lookup only on gateway HTTP `404`), and allow keyed RAM calls whose single upfront `abx_<name>_` lookup finds no managed group to submit `"templateName"` directly in one `POST /sandboxes` request. Keep `Template.create` multi-size expansion uniform without character-based special cases.

## API Design

`_create_body` preserves `"templateName"` (including `""`) when `template_name` is selected, while `template_id`, `snapshot_id` and `snapshot_name` continue mapping to `"templateID"`. `TemplateID` without `cpu`/`memory_size` continues to submit directly with zero POP calls, and explicit `(cpu, memory_size)` selection keeps existing `GetTemplate` / `ListTemplates` verification.

For `template_name` without `cpu` or `memory_size`:
- When `idempotency_key` is absent, `_sandbox_launch` sends `POST /sandboxes` with `"templateName"` first. Only when the gateway itself returns HTTP `404` (after Team API key resolution succeeds), `name` is non-empty, and the client is not in pure Team Key mode (`_use_team_key_resources`), the SDK queries `ListTemplates(prefix=f"abx_{name}_")`. If a verified managed multi-size default (`abx_<name>_<cpu>_<mem>_d`) exists, the SDK launches via `"templateID"` reusing the already-resolved Team API key and projects `(template_id, template_name)` to `(default_id, name)`. If no managed default matches, or if RAM credentials are missing or POP returns HTTP `400`, `401` or `403`, the original gateway `404` `CloudApiError` is re-raised unchanged.
- When `idempotency_key` (or per-call `api_headers` `Idempotency-Key`) is supplied, pure Team Key mode submits `"templateName"` directly with zero POP calls. In RAM mode, a single upfront `ListTemplates(prefix=f"abx_{name}_")` lookup selects `"templateID"` when a verified managed default exists and `"templateName"` when none exists, while propagating POP auth or transport failures before any `POST /sandboxes` write.

`_find_template` rejects empty `name` immediately without scanning the Team, fetches `GetTemplate` (`_selection_candidate`) when a valid-tagged `abx_<name>_..._d` list item omits `runtimeConfig` (skipping concurrently deleted `404` rows during non-size lookups), and `_sandbox_list` aligns missing-RAM fallback and physical member name checks with the Go SDK.

## Alternatives considered

Character heuristics (`:`, `/` or identifier regexes) fail symmetrically whenever managed template names contain tags/slashes or container image names omit `:tag`. Always pre-querying POP `ListTemplates` on every unkeyed `template_name` call adds unnecessary POP latency and throttling to ordinary templates and direct image launches, whereas falling back on gateway HTTP `404` keeps the primary path single-request while remaining backward-compatible with managed `abx_` multi-size templates.

## Dependencies

Direct `templateName` creation uses the regional Express instance gateway (`POST /sandboxes`). Managed multi-size fallback and upfront keyed resolution use signed `Sandbox/2026-08-20` POP `ListTemplates` (and `GetTemplate` when list items omit `runtimeConfig`). Matched Go SDK behavior is tracked in https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-go-sdk.

## Test Strategy

Run `scripts/check_docs.py`, `scripts/generate_control_sdk.py --check`, `scripts/project_native_templates.py specs/sandbox-api.json --check`, build and reinstall the wheel outside the source checkout, and execute the full sync/async `pytest` suite including new regression tests for `"templateName"` serialization, direct image names (with and without `:tag`), `404` managed-default fallback, sparse `ListTemplates` `GetTemplate` hydration, Team API key reuse vs `teamKey` `404` isolation, keyed RAM/Team-Key parity, and empty `template_name` size selection. Run the cross-repository Go contract, user-guide and data-parity checks, and exercise live `cn-shanghai` POP/gateway behavior with full resource cleanup.

## Acceptance criteria

`template_name` serializes as `"templateName"` on `POST /sandboxes` while `template_id`, `snapshot_id` and `snapshot_name` serialize as `"templateID"`. Unkeyed `template_name` calls without size make zero POP template reads on `201` or non-`404` responses, resolve verified `abx_<name>_..._d` defaults on gateway `404`, and preserve the original gateway `404` when no managed default is found or RAM access is unavailable. Keyed calls submit at most one `POST /sandboxes` request. Documentation, wheel tests and Go parity gates pass.
