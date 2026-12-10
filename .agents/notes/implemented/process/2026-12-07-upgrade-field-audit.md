# Verify the Python upgrade guide at field level

Status: implemented

## Problem

The migration table omitted a change to returned quota memory and left some shared and nested fields unexplained. Its manual Sandbox constructor entry could be read as requiring an envd version for ordinary create or connect calls.

## Decision

Put a two-row overview above the method-by-method table in this revision. Mark each affected method in the first column with 【可能不兼容变更】 and bold only the condition that can affect existing callers in the second column. Distinguish extensions, stronger types and an actual loss of a guarantee at field level.

## API design

This change describes the existing SDK interfaces. The original API's public names, the installed Python signatures and the branch-specific request and response handling determine which fields belong to a method and what callers receive.

## Alternatives considered

Checking only the generated names would miss service adapters which narrow accepted inputs or omit fields. Checking only the previous documentation would miss Quota.list. The original OpenAPI and both installed packages independently supply the field inventory.

## Dependencies

The supplied December OpenAPI and its [public projection on the reviewed SDK revision](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/96cb68461708576cf4da9981f64feb9ebdddcf49/specs/control-2026-12-15.json), the pinned native metadata and the preview adapters.

## Test strategy

Compare all control signatures and recursively traverse their models. Exercise boundary values through each package. Cross-review the Sandbox, Template, identity, storage and capacity findings. Verify both tables and all row markers in rendered GitHub Flavored Markdown.

## Acceptance criteria

The [guide](../../../../docs/versions.md) gives the user-visible input and output differences for every affected entry, including how the manual constructor differs from create/connect. The table marker and the highlighted field agree for every method. [Verification and method coverage](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-07-upgrade-field-audit.md)
