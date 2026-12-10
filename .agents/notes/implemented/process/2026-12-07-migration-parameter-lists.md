# Field lists in the Python SDK migration table

Status: implemented

## Problem

Several changes shared a single paragraph. It was hard to tell which restriction applied to which parameter, or which fields existed in both versions.

## Decision

Keep one row per changed public entry point. List inputs and outputs separately, with one item per field under additions, removals or adjustments. Use nested lists for fields of a dictionary or returned object. Include a group only when it contains changes.

## API design

This documentation change describes the preview and December candidate contracts; it changes no signatures or runtime behavior.

## Alternatives considered

Grouping by authentication, creation source or feature mixed inputs, return values and exceptions in the same paragraph.

## Dependencies

The two SDK implementations, the current service metadata, the supplied December OpenAPI and the [operation inventory](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-07-migration-field-review.json).

## Test strategy

Render both guides with GitHub Flavored Markdown. Check row coverage, change groups, nested fields and Python parameter names. Cross-review the classifications against the source contracts.

## Acceptance criteria

Both documented branches contain the same table. All 47 reviewed entries have one row each, with a separate list item for every field described. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-07-migration-parameter-lists.md).
