# Preview resource restoration and Sandbox creation compatibility

Status: implemented

## Problem

Preview.1 removed public management APIs still needed by callers. The hosted regional catalog has changed, and a new gateway header governs retries for synchronous Sandbox creation. On an official private gateway, a receipt with a same-region public suffix previously left the instance handle without an automatically usable data route.

## Decision

Restore the 17 management controls removed for preview.1. Keep TemplateCache and WarmPool outside the SDK. Track the current public regional catalog as one source snapshot in Git. Map the newly documented pre-stop hook on regional template writes. Expose the gateway idempotency key as a single-call Sandbox creation header. Resolve effective private data routes from the official configured gateway and validated receipt. Preserve the chosen private Team gateway when changing only the same-region POP address. Bound instance metrics use the instance's Team context.

## API Design

Team, ApiKey, Quota, ResourceGroup and Metrics regain their previous signed POP signatures. Automatic Team key lookup remains read-only. Explicit Team-scoped key creation and reads require a matching Team in the response before returning credential data. Template create and update accept `runtime_config.lifecycle_hook_config.pre_stop`, forwarding `exec.command` and `timeout_seconds` to the regional service. The [regional source snapshot](../../../../specs/sandbox-api.json) is a build and audit input.

Sandbox creation takes an optional `idempotency_key` scoped to the call. The SDK rejects a reusable default idempotency header and avoids fallback to a raw template name after a failed keyed lookup. It also accepts explicit null for `metadata`, `env_vars` and `network` on both keyed and keyless calls. Existing creation results retain the reported domain. The [creation retry design](../../../design/Preview同步创建幂等.md) and [PrivateLink routing design](../../../design/Preview私网接入与实例域名.md) describe the respective contracts.

## Alternatives considered

Using a mutable network response during every build made generated contracts hard to reproduce. The pinned catalog gives each update a reviewable Git diff. Transparent creation retries would depend on every gateway replica honoring the key, so the application explicitly decides when to resend. Private routing uses supported official relationships and the existing explicit address overrides.

## Dependencies

The restored methods and hook depend on signed Sandbox/2026-08-20 POP. Instance creation and connection use the Team gateway. PrivateLink relies on VPC connectivity, DNS and the appropriate control and data endpoints. Explicit idempotency depends on the deployed gateway contract.

## Test Strategy

Build and install a wheel outside the checkout using the repository lock. Exercise signed controls, nested template inputs, guarded credential resolution, creation error replies, and data routing with controlled transports. Compare common methods and fields against the fixed Go reference. Check user guides and projected contracts. Real regional replay, hook execution and PrivateLink access require the matching service configuration.

## Acceptance criteria

The 17 bound sync and async methods match the restored POP contract. Neither retired resource is exposed or shipped. Catalog updates can be reviewed with a file diff. The hook reaches the regional request with its declared shape. The SDK sends at most one create for a public invocation. A connected handle uses the confirmed private route while retaining the original receipt and preserving explicit overrides. All claimed checks identify their actual execution scope.
