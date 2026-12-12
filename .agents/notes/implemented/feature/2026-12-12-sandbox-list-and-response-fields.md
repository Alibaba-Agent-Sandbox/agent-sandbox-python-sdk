# Named and tagged sandbox listings and preserved hosted responses

Status: implemented

## Problem

The hosted regional POP can filter instances by their cloud template name and cloud tags. The public SDK exposed only its Team-key instance list. Its adapter also discarded received E2B fields on sandbox, snapshot and volume reads, and callers could not inspect the original paginator conditions. [Issue 131](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/131)

## Decision

Use the RAM-signed August ListSandboxes operation for a cloud template name or instance resource tags. Decode the actual instance response and page request ID. On a missing name, preserve the service's empty result when no managed family is visible. A verified multi-size family matches its physical IDs across full POP pages. A name with nonempty metadata uses the existing Team-key query after exact, authorized template resolution. Nonempty metadata and resource tags together have no shared filter contract.

## API Design

Sandbox.list accepts a case-sensitive template_name or template_id. For named and tagged POP listings, omitted or empty states select running and paused. Explicit states use a single CSV query and each resource tag uses key and value. Named fallback cursors keep the template ID, Team and route. Sandbox and snapshot paginators expose query and limit, including their originally supplied conditions. Snapshot paginators expose name and sandbox_id. Received snapshot names, volume content token/domain, sandbox domain, proxy address/username and HTTPS ports retain omitted, null and populated values. Credentials from response fields are excluded from model repr. Metrics exceptions retain original service diagnostics. An instance's connection_config represents the actual bound client configuration.

## Alternatives considered

The Team-key list did not apply its template query in regional checks. Repeating a name lookup on every page could silently switch to a replacement template. The RAM operation is reachable at /pop/2026-08-20/sandboxes even though the public operation directory omits it. The action and parameter behavior were verified through scoped, read-only calls in Hangzhou.

## Dependencies

The existing signed POP transport, current Team-key list, template membership verification and pinned e2b 2.51.0.

## Test Strategy

Both modes exercise the ordinary name, nonmatching name, tags, real request IDs, empty pages, raw or bound cursors, Team scope and protocol errors. Controlled service responses exercise optional fields the region does not always emit. The installed wheel and a same-version Go SDK are checked separately.

## Acceptance criteria

A user can inspect each original filter and the actual page receipt, select a known template by cloud name with RAM, continue a member-bound query without changing template, and distinguish an unreturned response field from null or an empty collection. Signed and Team-key requests retain their own authorization and error semantics.
