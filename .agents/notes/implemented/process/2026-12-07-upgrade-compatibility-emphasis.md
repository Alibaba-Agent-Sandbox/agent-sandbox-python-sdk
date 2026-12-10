# Compatibility emphasis in the Python SDK migration table

Status: implemented

## Problem

The input, output and change headings were bold. A reader looking for a preview call that needs attention had to read every field.

## Decision

Reserve bold in the Changes column for an existing call, permission or result-handling assumption affected by the upgrade. In a mixed field entry, emphasize only the affected clause. Keep compatible extensions, stronger result guarantees and group labels in ordinary text.

## API design

The guide describes the public behavior of the preview and the December candidate. The SDK contracts and runtime are unchanged.

## Alternatives considered

Highlighting a whole method would group the added snapshot selector with the restriction on passing a template name as an ID. These changes have different effects on existing calls.

## Dependencies

The [field inventory](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-07-migration-field-review.json) and the [existing table structure](2026-12-07-migration-parameter-lists.md).

## Test strategy

Compare both branch copies with the approved field inventory. Inspect each emphasized passage in local and GitHub-rendered HTML.

## Acceptance criteria

The guide retains its 47 distinct method and constructor rows and their input and output fields. Optional additions and stronger receipt guarantees stay plain. Removed arguments, weaker result guarantees and changes affecting existing uses are visibly distinguished. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-07-upgrade-compatibility-emphasis.md)
