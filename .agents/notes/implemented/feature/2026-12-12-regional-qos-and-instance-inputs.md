# Regional QoS, page numbers, storage and instance inputs

Status: implemented

## Problem

The hosted SDK exposed subscription plans under two names. Its Team and API-key lists returned private digests for native page numbers. JuiceFS inputs inherited required fields from a different API version. The instance gateway accepted additional create, network update and listing settings that the public SDK could not submit. [Issue 136](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/136)

## Decision

Expose the regional subscription codes as `qos` for Team writes, reads, and filtering. Expose `team_qos` on returned API keys. Allow `eco`, `std`, `pro`, and `ent` on Team inputs. Template updates support the first three codes alongside runtime and build changes. Template creation and template results have no subscription field. Preserve the actual service string on returned teams and keys.

## API Design

Team and API-key lists accept a decimal `next_token` from `"1"` through `"10000"` and return the next page number as a decimal string. A caller can alternatively supply `page_number`. Existing query-scoped tokens retain their original endpoint, filters, page size, and authorization checks. Paginators keep the initial filter and stop at the service's page limit.

Volume creation and updates serialize all supplied JuiceFS fields. Omission, an empty settings object, an empty token, and an empty argument list produce distinct requests.

Sandbox creation sends an optional opaque JSON `mcp` object, named `iam.tokens`, and `network.https_ports`. Workload tokens and managed identity settings can be submitted independently or together. The optional `auto_pause_memory` flag preserves an explicit true or false and otherwise leaves the service default in effect. The `pause_filesystem` timeout action sends `autoPause=true` and `autoPauseMemory=false`. Network updates accept HTTPS ports. Instance lists on both control routes pass through `order` and `started_after` on every page.

## Alternatives considered

Inferring a template subscription after an update would manufacture a response field. Local sorting or filtering of a single instance page would change the meaning of the server cursor. Starting an MCP process inside a sandbox would introduce another operation and require application-specific configuration.

## Dependencies

The regional POP catalog, the existing Team-key gateway, and the pinned E2B 2.51.0 request conventions. Management credentials, workload token definitions, and an application's MCP gateway credentials have separate uses. [Go issue 53](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-go-sdk/issues/53)

## Test Strategy

Exercise sync and async public methods against captured native and gateway requests. Cover nonempty and sparse values, old scoped tokens, numeric pagination boundaries, original query recovery, unknown returned subscription codes, exact nested MCP and token keys, both list routes, and service errors with request IDs. Rebuild and install the wheel to exercise these cases outside the checkout.

## Acceptance criteria

Users can send each accepted field, read genuine response values, and resume each paginator. The handbook identifies the observed Hangzhou limits on list ordering and creation-time filtering. HTTP acceptance alone does not establish routing protocol, token issuance, an available MCP application, or pause and resume outcomes.
