# List filters in the Python upgrade guide

Status: implemented

## Problem

The guide treated template-ID filtering as new and omitted the removal of the template name prefix.

## Decision

Document the change in permissions for `Sandbox.list(template_id=...)` and removal of `Template.list(prefix=...)`. Describe when readers receive the page size and template name. Drop the optional source snapshot ID from the list of new fields where preview already returned it.

## API design

The two list methods keep their existing rows in the upgrade table. The SDK has no API change in this edit.

## Alternatives considered

Comparing the schemas alone would miss the working filters available to preview callers.

## Dependencies

The preview Python methods and the supplied December OpenAPI determine the two sides of the comparison.

## Test strategy

Compare both method signatures and response fields. Exercise the existing filter, pagination, and state tests and verify the Markdown.

## Acceptance criteria

The guide distinguishes the removed prefix, continued template-ID filter, and newly usable tag filter. It describes list fields only where their availability changes.
