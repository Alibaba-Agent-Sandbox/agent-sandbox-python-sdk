# SDK control resources for this release

Status: implemented

## Problem

The release exposed four template cache operations and five warm pool operations through synchronous and asynchronous resource classes. The scope for this release includes seven control resources. [Scope and acceptance criteria](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/109)

## Decision

Project the service OpenAPI into a release specification that omits the four template-cache and warm-pool paths, their nine operations and their exclusive components. The original service specification retains its published identity.

## Public contract

Remove both resource bindings, all nine operations, and their dedicated request, response and pagination types from the installed client and its type declarations. Remove their examples, migration entries and live test cases. The release covers 37 control operations across Sandbox, Template, Team, ApiKey, Quota, Volume and Snapshot.

## Alternatives considered

Filtering client attributes alone left definitions in the source distribution, where tools and SDK users could still discover them.

## Dependencies

The Python generator and its public exports consume the checked-in release specification. Shared success and error envelopes are used by the retained resources.

## Verification

Regenerate from the supplied OpenAPI. Compare the surviving operations and their referenced schemas with the previous version. Exercise both invocation modes and inspect the wheel and source distribution. Per-branch results belong in the pull request and CI.

## Acceptance criteria

The installed SDK, its stubs, the packaged specification and the active method guides agree on the resource set. The 37 retained control operations keep their parameter and result contracts.
