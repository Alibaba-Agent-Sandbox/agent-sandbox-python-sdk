# Python SDK delivery on two branches

Status: implemented

## Problem

The revised single-style design contains real control and envd contracts, but the workspace initially had a design scaffold only. The previous document renderer still produced aliases such as `template` and `limit`. Using it would overwrite the user's POP field names and their data-plane appendix.

## Decision

Implement the selected third design. Ship the current-backend preview on `main` and target the supplied Template/Sandbox API on branch `0.0.1`. The only sandbox types on the client are Sandbox and AsyncSandbox. Both consume the base E2B distribution. The old client and server distributions already own the `agent_sandbox` namespace, so this distribution uses `agent_sandbox_sdk`.

## API Design

Cloud operations expose resource methods, exact POP field names converted to snake_case and actual responses. Separate absence from explicit null. Bind native E2B commands, PTY and files on verified per-instance connections. Path, Base64 and PEM input helpers convert content explicitly. Credentials for one service stay with that service.

## Alternatives considered

The first design supplies the preview's adaptation rules. The second supplies a direct-service reference. The selected interface applies to both builds. The interpreter extension belongs to an independent upstream distribution. No alternate Sandbox class is required here.

## Dependencies

Pinned E2B 2.51.0, official Alibaba Cloud credential resolution and signing, the supplied target contract and the native 2026-08-20 metadata. The user-edited design includes the envd 0.6.1 wire inventory. Use response metadata to bind locally only when it establishes the actual runtime and routes.

## Test Strategy

1. Independently examine the control parameters, backend scopes and E2B bindings.
2. Implement them in parallel behind one client. Validate file input, certificate input and local template recipes.
3. Check real Python call signatures and final network requests, explicit null, permissions, error responses, paginated results, reconnect, routes and credential boundaries.
4. Run tests against installed wheels on both branches. Record local HTTP and real-cloud evidence separately. Verify Git branches and PR state.

## Acceptance criteria

The two branches are separately installable. Supported operations perform their declared work; unsupported backend semantics are explicit before a mutation. The basic sandbox type has no interpreter methods. Each branch's verification record states exactly what ran and what still needs an available service or authority.
