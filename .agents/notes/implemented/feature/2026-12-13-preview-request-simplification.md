# Preview request forwarding and build inputs

Status: implemented

## Problem

Handwritten business rules can prevent the service from evaluating a request. The metrics API also required a data address it never used. A local COPY source could change between hashing and upload.

## Decision

Forward network host keys, mount paths, supported OAuth values, L4, quota, IP list and registry inputs after schema mapping. Retain credential scoping, explicit field conflicts, and checks needed for a lossless mapping. Prepare the shared template body once per profile set. Use the reported envd version for metrics.

## API design

The service can now return an error with a request ID in cases that previously raised a local exception. Team and API key page tokens are decimal page numbers. Restart those lists if a pre-release client saved an obsolete encoded cursor.

Compute COPY hashes before reserving a build. On a cache miss, check the actual archive against the requested E2B hash before upload. Preserve the reservation and primary error if the completion callback also fails. JSON environment values can contain line breaks. Dockerfile export requires representable text.

## Alternatives considered

Deleting and recreating a file on an access error can destroy existing content. Replaying writes after a conflict can change remote state. Neither behavior belongs in this client.

## Dependencies

The regional POP contract, Team gateway and E2B 2.51.0 remain unchanged. No additional dependency or persistent state is needed.

## Test strategy

Exercise both installed interfaces against recorded HTTP requests, including an unchanged and a changed file. Check response IDs and nonzero input values. Guide checks compare resources, public methods and fields while allowing language-specific prose.

## Acceptance criteria

The service sees representable values, metrics work without an envd address and a changed archive cannot be uploaded under the previous digest. Regional feature availability is independent of local forwarding.

## Preview follow-up

Remove nine unusable arguments from generated requests and guides. These were clientToken on Template, Sandbox and Snapshot creation, snapshotRetention on Snapshot creation, idleTimeout on Sandbox creation and update, pausedRetention and resourceTags on Sandbox creation, and volumeMounts on Sandbox update. Existing callers passing even an empty placeholder must omit it. Creation mounts and the explicit append operation remain available.

For an ordinary template ID without metadata filtering, list instances with signed POP after checking template membership. This avoids an extra Team key lookup. Look up ordinary and managed names by their two cloud prefixes. Keep the first request ID and retain duplicate header values. A derived connection respects cleared URL overrides and has its own MCP token lookup. A manually provided envd address does not supply a file signing URL.

Regression checks cover the real HTTP request paths, denied key lookup, URL derivation, signed list filtering and nonzero build and Git options. The cross-language checks use the matching preview projection. Live checks are scoped to the configured Team and supported fixtures.

The generated input schema is also the validation source for network, identity and OAuth mapping. Remove the duplicate allowlists. Omit userAssertionRef and credentialRef from OAuth inputs. User federation takes only a provider name referenced in the destination header. M2M still accepts scopes and custom parameters. Python keeps the provider dictionary and narrows its annotation. Go callers using UserFederation switch from []OAuthProvider to []OAuthFederationProvider.

## API-owned values and fresh reads

Resolve the Team on each automatic credential lookup. Do not retain an issued key ID or plaintext for later selection. Never reconstruct a key from a mask or assume a product prefix. Preserve explicit credentials and the per-client guard against duplicate creation of long-lived keys. Read the MCP file on every request, including reads from the same handle. This deliberately differs from the upstream helper, which can return stale content.

Remove duplicate business value constraints during generation. Keep route identifiers, structural types and the choices that select different wire representations. The server decides plan and state values, opaque snapshot identifiers, step types, pagination ranges and service quotas. Use the page size the service actually returns. Regression checks exercise credential rotation, masks, ambiguous keys, stale MCP reads, unlisted plan values and service rejection with a request ID.

Quota conversion must keep the unlimited marker distinct from -1024 MB, which would become -1 GB. Forward empty create selectors without scanning templates, and never drop a supplied template ID from a filtered list.
