# Preview resources and signed credential lookup

Status: implemented

## Problem

[Preview resource scope](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/180) removes independent account management from the SDK. The existing automatic Sandbox authentication path depended on the public Key resource.

## Decision

On `main`, remove `Team`, `ApiKey`, `Quota`, `ResourceGroup` and `Metrics` and keep standalone `ResourceTag` management out of the public API. This breaks calls to the removed resources. Use the console or the relevant cloud API for those tasks. The `0.0.1` branch is outside this change.

## API Design

Keep `Sandbox`, `Template`, `Snapshot`, `Volume`, `CustomDomain` and `ResourceUsage`. Keep `Sandbox.get_metrics`, template tags, resource tag values and resource group fields on those resources.

Exclude the management operations and their dedicated models from the generated sync and async bindings, stubs and public projections. The private credential resolver sends the four signed GETs via the existing POP transport and validates native responses and identifiers. Its page checks use the service's page size and total.

Callers still supply `team_id` in the same places. An explicitly bound Team Key takes precedence. Otherwise the resolver searches that Team with `ListApiKeys` and reads the single eligible Key with `DescribeApiKey`. It does not create, rotate or cache keys. Internal `ListTeams` and `GetTeam` remain available without adding either permission to automatic Key lookup.

## Alternatives considered

Leaving generated services intact would keep callers on the removed API. Removing every Team and Key operation would also disable signed reads. Automatically selecting a Team would change the caller's scope.

## Dependencies

Use the existing RAM credential chain, regional POP transport and Team gateway. No additional package or service is required.

## Test Strategy

Check generated exports, client views, HTTP requests, signed reads, credential errors and guide parity. Exercise explicit credentials, a paginated lookup, unavailable or ambiguous keys, masked values and mismatched identities. Keep cloud probes read-only.

## Acceptance criteria

The public resource set matches the guide and the other preview SDK. A known Team ID requires no Team listing. Invalid or ambiguous credentials stop before the gateway. Valid requests retain their original Team, authentication method and response metadata.
