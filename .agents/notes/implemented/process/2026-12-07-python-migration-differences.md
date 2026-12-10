# Document version differences at the Python call site

Status: implemented

## Problem

The migration guide listed every service route and repeated shared behavior. A reader looking up a Python method had to decide which details required an application change.

## Decision

Use one row per Python call that has a meaningful migration difference. Describe accepted arguments, access requirements, observable results and actions the caller takes. Identify the compared packages with the public Team signature.

For client initialization, show the upgrade action for an explicit Team Key and for RAM-only code. Identify the destination Team permissions and when preview could obtain an existing key or issue one.

Label each difference by its effect on the caller. Show concrete creation calls for a shared template ID, a template name with mounts, and a snapshot with an idempotency token. Qualify changes that affect only a particular input, resource or success-code check.

## API design

This change affects the release migration guide and its navigation. The SDK interfaces and package versions are unchanged.

## Alternatives considered

A complete method directory already exists in the user reference. A route inventory and test results serve maintainers and remain available in the fixed historical records.

## Dependencies

The comparison uses the aligned preview and the December candidate. The named release branch also contains an earlier package with a different Team signature.

## Test strategy

Read both Python implementations and the supplied contract, challenge the draft against the method results, and check the Markdown, links and rendered table. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-07-python-migration-differences.md)

Check the two RAM constructor forms and the preview-only keywords in the wheels. [Credential migration verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-07-migration-credentials.md)

Run the shared creation example with preview and compare the additional source forms with the installed candidate and the supplied contract. [Creation example verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-07-sandbox-create-migration-examples.md)

## Acceptance criteria

Both target sources present the same two-column comparison. Every listed method represents a difference in SDK use. The candidate is identified separately from the earlier installation with the same version number.
