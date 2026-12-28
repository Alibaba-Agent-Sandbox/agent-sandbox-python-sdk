# Prepare Python SDK Preview.2

Status: implemented

## Context

The preview main branch restores 17 administrative operations and adds
request-scoped idempotency, PrivateLink routing improvements and template
pre-stop hooks. The Preview.1 installation tag selects the earlier API.

## Decision

Version the Python distribution as `0.0.1rc2` and prepare the Git tag
`v0.0.1-preview.2`. The README guides and package metadata use the versioned
documentation. Keep the published Preview.1 tag available for existing pins.

## Rationale

Consumers can select one SDK version, verify the package version and follow
the examples from the matching checkout. The release notes describe the
configuration changes for the creation header and metrics credentials.

## Scope

Python package version, metadata, bilingual installation entry points, the
linked user workflows and the version-exact live-test probes. The SDK runtime
and dependency lock are identical to preview main before the release change.

## Alternatives

A moving main reference makes install and documentation behavior depend on
when the source was fetched. A new tag keeps the source and guide reproducible.

## Validation

Build a wheel from the frozen source, install it into clean locked Python 3.10
and 3.12 environments, run the tests outside the checkout, and check user links
and generated contracts. Use the candidate for hosted user workflows and
compare the installed version from the public tag after publication.

## Consequences

Cloud support depends on the selected gateway, Team and region. A hosted
end-to-end pass covers the tests that ran there. Publishing requires a separate
remote tag and public verification.
