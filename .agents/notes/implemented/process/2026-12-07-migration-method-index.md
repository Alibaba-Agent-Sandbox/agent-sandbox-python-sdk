# Index migration changes by method

Status: implemented

## Problem

The upgrade overview repeated a method for every changed field. Finding the affected methods required scanning hundreds of entries.

## Decision

The first table in `docs/versions.md` has two category headers and one body row. Each cell lists distinct Python method and constructor names. A name links to the field comparison for that call.

## API design

A method with both kinds of changes appears once in each column. The existing field comparisons determine membership.

## Alternatives considered

Assigning each method to only one column would hide enhancements for methods that also have a compatibility risk.

## Dependencies

The [previous inventory](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-07-complete-migration-overview.md) records the original category assignments.

## Test strategy

Compare each column with the previous inventory and check that every link resolves to the matching method in the detail table.

## Acceptance criteria

The overview contains two headers and two method lists in one body row. Each method appears at most once per column. The [verification record](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-07-migration-method-index.md) covers the table shape and the linked details.
