# Resource-based preview SDK guides

Status: implemented

## Problem

The method manual contained the sandbox lifecycle, template recipes, storage, account management and instance operations in one page. Following a link directly to a method could skip the setup used by its example.

## Decision

Use the same task and resource names as the [Go SDK guide](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-go-sdk/blob/main/docs/README.md). The [guide index](../../../../docs/README.md) and both project READMEs lead directly to individual resources. Keep each method and its Python input, result and sample together. Earlier manual and tutorial anchors link to the current sections.

## API design

The reference describes existing preview calls. Template sizing and build logs belong with Template, instance state belongs with Sandbox, and each data handle is described beside the operation that creates it. The Python file guide documents upload metadata and partial completion. The regional resource tables include the supported timeout and header arguments.

## Alternatives considered

A single alphabetical method index helps readers who know the method name. A task index also serves readers who start with a ready template, a sandbox ID or a file they want to upload. Keep both entry points. The [E2B quickstart](https://docs.e2b.dev/quickstart) and [template guide](https://docs.e2b.dev/template/quickstart) provided examples of task-based navigation.

## Dependencies

Use the public preview SDK signatures, pinned E2B data methods and the matching Go checkout for parity. User guides retain their language-specific examples and observed responses.

## Test strategy

Check links, old fragments, method and field coverage, and examples against the local SDK. Compare both the reorganized guides and the previously pinned Go reference during rollout. Keep the execution results in the pull request and CI.

## Acceptance criteria

A user can reach the right resource from a README, run the quickstart, look up an input or returned field, and find the request ID or cleanup method. Each previous method link has a destination in the new guides.
