# Preview request forwarding and build inputs

Status: implemented

## Problem

Handwritten business rules can prevent the service from evaluating a request. The metrics API also required a data address it never used. A local COPY source could change between hashing and upload.

## Decision

Forward network host keys, mount paths, supported OAuth values, L4, quota, IP list and registry inputs after schema mapping. Retain credential scoping, explicit field conflicts, and checks needed for a lossless mapping. Prepare the shared template body once per profile set. Use the reported envd version for metrics.

## API design

Public signatures are unchanged. The service can now return an error with a request ID in cases that previously raised a local exception. Team and API key page tokens are decimal page numbers. Restart those lists if a pre-release client saved an obsolete encoded cursor.

Compute COPY hashes before reserving a build. On a cache miss, check the actual archive against the requested E2B hash before upload. Preserve the reservation and primary error if the completion callback also fails. JSON environment values can contain line breaks. Dockerfile export requires representable text.

## Alternatives considered

Deleting and recreating a file on an access error can destroy existing content. Replaying writes after a conflict can change remote state. Neither behavior belongs in this client.

## Dependencies

The regional POP contract, Team gateway and E2B 2.51.0 remain unchanged. No additional dependency or persistent state is needed.

## Test strategy

Exercise both installed interfaces against recorded HTTP requests, including an unchanged and a changed file. Check response IDs and nonzero input values. Guide checks compare resources, public methods and fields while allowing language-specific prose.

## Acceptance criteria

The service sees representable values, metrics work without an envd address and a changed archive cannot be uploaded under the previous digest. Regional feature availability is independent of local forwarding.
