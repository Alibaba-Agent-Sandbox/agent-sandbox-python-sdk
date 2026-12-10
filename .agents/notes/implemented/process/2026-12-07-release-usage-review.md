# Public usage and licensing on the 0.0.1 branch

## Problem

The branch's quick start queried Teams, its data guide exposed gateway internals, and the source distribution lacked the project's Apache-2.0 license. The migration table also described successful HTTP status codes as a change in how users create an instance.

## Decision

Lead with template ID, instance creation, commands and cleanup. Describe the branch's actual manual data connection in its own guide. Compare the December candidate with preview from the caller's perspective in the migration guide.

## API design

This branch keeps its existing Python methods. Both versions can stop polling on an explicit terminated state or an instance that is no longer visible. Permissions and transient service errors still propagate.

## Alternatives considered

An HTTP status comparison for successfully created instances offers no action for a caller using the returned handle. Treating all errors as termination could hide an authorization failure.

## Dependencies

The source and package use Apache-2.0. The developer group QR is the project's original image hosted in this repository.

## Test strategy

Install the built wheel outside the checkout, inspect source and wheel license contents, check links and examples, and compare the migration copy against the December candidate.

## Acceptance criteria

The release branch describes the data connection it actually offers. It distinguishes the candidate's service availability and the remaining production conditions. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-07-release-usage-review.md).
