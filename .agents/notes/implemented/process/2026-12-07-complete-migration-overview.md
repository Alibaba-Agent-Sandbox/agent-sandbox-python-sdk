# Cover every changed method in the upgrade overview

Status: implemented

## Problem

The overview of the Python SDK migration guide named seven call sites. Each category was one cell containing multiple sentences. Readers could not find most affected methods without scanning the detailed table.

## Decision

Show one observable change per row in the overview. Repeat the public method name for each change, and link it to the same page's full field list. Preserve the two categories and emphasize only the potentially incompatible conditions. Related fields can share a row when they have the same change and conditions.

## API design

This revision documents the existing preview-to-0.0.1 differences. It changes neither SDK. A method can appear in both categories, for example if an output field becomes mandatory and its possible values also change.

## Alternatives considered

A row for each resource or a shortlist of examples would still omit methods. Repeating all field types and constraints in both tables would make the exact parameter details harder to find.

## Dependencies

The [previous field audit](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/9a7a0709bf4a35e7225616e9feab015422e8830c/.agents/evidence/verify/2026-12-07-upgrade-field-audit.md) and the public migration guide at the same revision. The decision applies to the target version's documentation.

## Test strategy

Cross-check the two categories against each method's existing field list. Inspect the GitHub-rendered rows, emphasis and same-page links. Compare the detailed method bodies to their reviewed originals.

## Acceptance criteria

Every affected method and field change is represented. Each overview row contains one change for one named method. The [coverage and rendering evidence](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/0a8b6f5a6ec1e12759470820954b98c272433205/.agents/evidence/verify/2026-12-07-complete-migration-overview.md) records the results.
