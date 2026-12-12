# Named sandbox queries and observable list arguments

Status: implemented

## Problem

The December ListSandboxes API accepts a template ID. SDK applications using a template's current name had to resolve it themselves. Snapshot and sandbox paginators did not expose the business arguments passed by the caller. [Issue 131](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/131)

## Decision

Add a local template_name selector for the current Team and expose the original pagination conditions. Keep the December contracts for instance details, network fields and write-only storage credentials.

## API Design

Sandbox.list accepts template_name as an alternative to template_id. The first page searches the entire visible template list, requires one exact, case-sensitive ordinary template ID and submits that ID to ListSandboxes. Access-denied, missing name and ambiguous name are distinct outcomes. A successful resolution persists after a failed instance request. Subsequent pages keep the same ID. Resuming a bound cursor in another paginator checks the stored template's identity, name and Team. Only instance page responses populate last_result and last_metadata. The query and limit properties report original values, and a snapshot paginator exposes name and sandbox_id. The instance's connection_config exposes the bound configuration. Metrics exceptions retain service status, message and response diagnostics.

## Alternatives considered

The December ListSandboxes operation has no native name query. Using the August regional control operation here would change the target version and authorization contract. Matching the first prefix result or resolving the present-day name again at each page would risk using a different template.

## Dependencies

The December templates and sandboxes API projections, existing signed transport, and pinned e2b 2.51.0.

## Test Strategy

Use the public sync and async methods with controlled full December responses. Exercise duplicate, missing and renamed templates, multiple template pages, state and tag forwarding, retry and cursor continuity, page metadata, and separation of omitted and empty values. Validate the built wheel outside its checkout. The Hangzhou regional probe reports InvalidVersion for the December API.

## Acceptance criteria

The service receives templateId, and no templateName query is sent in an instance request. A successful page exposes the issuing ListSandboxes response ID. Unresolved or ambiguous inputs never fall through to an unfiltered search.
