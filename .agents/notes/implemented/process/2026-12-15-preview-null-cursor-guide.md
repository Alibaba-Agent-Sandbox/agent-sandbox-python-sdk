# Preview null cursor documentation

Status: implemented

## Context

The pagination guide described every null cursor in a page result as `UNSET`.
The regional Sandbox list can preserve the returned null as `None`.

## Decision

Document both page-result representations and use `pages.has_next` as the
continuation condition. A custom domain can continue with numeric page data.

## Rationale

The guide must distinguish the page result from the paginator's continuation
state. Both representations already work; no runtime normalization is needed.

## Scope

Only the preview pagination guide and this decision record change.

## Alternatives

Changing response projection to make every null look identical would erase an
observable value without fixing a paging error, so it is not part of this change.

## Validation

Use the existing synchronous and asynchronous Sandbox list null-cursor tests,
the documentation checker and paired guide checks. Keep run logs outside the
repository and report their outcomes in the pull request.

## Consequences

No public parameter, response behavior, backend request or package version changes.
