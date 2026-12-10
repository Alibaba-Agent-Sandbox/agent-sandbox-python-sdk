Status: implemented

## Problem

The multi-size template preview still exposed a per-profile operation ledger, capped additional creates at three, and described list pages as if they always contained a fixed number of logical templates. Callers also needed an unambiguous statement that the returned template ID belongs to the creation-time default size.

## Decision

Submit every additional size after the default size succeeds, without an SDK concurrency cap. Return one operation-level failure for create, update, delete, incomplete detail reads, and template-filtered instance reads. Keep cleanup and per-profile operation state internal. Return one service page per paginator page, even when grouping makes that page shorter or empty. State that `Template.get_info` returns the creation-time default size ID, not the smallest size, and that build `error` is returned data.

## API Design

Python exports `TemplateOperationError` with `template_id`; the original error remains available through `__cause__`. `TemplateProfileInfo` exposes only CPU, memory, cloud name, template ID, and build status. Go uses the equivalent `TemplateOperationError` and public `TemplateProfile` fields. No public ID-resolution helper, database, or removed resource API is added.

## Alternatives considered

Keeping a public per-profile ledger was rejected because callers asked for one operation result. Retaining a three-worker cap was rejected because it delayed or分批 submitted valid configured sizes. Filling logical pages was rejected because it replayed successful service pages and hid the real cursor boundary.

## Dependencies

The change uses the existing current-service POP contract and cloud template tags. It does not add a runtime dependency or require a new cloud service. Real-backend acceptance remains separate from the local fixture checks recorded here.

## Test Strategy

Run the generator and documentation checks, the full local pytest suite, and an installed-wheel test from outside the checkout. Exercise default-ID selection, variable grouped pages, complete additional-size submission, and operation-level errors with local fixtures. Keep opt-in cloud tests skipped unless explicitly configured.

## Acceptance criteria

- Every configured additional size is submitted after the default succeeds.
- A short or empty grouped page preserves the service cursor.
- The default ID is the requested creation-time size.
- Public failures do not expose pending/done/failed/cleanup ledgers.
- Preview parameter tables include supported and explicitly unsupported signature fields.
