# Preview tag installation and template terminology

Status: implemented

## Context

The user authorized a `0.0.1 preview` Git tag after the release review and asked
for clear installation instructions. The user also found the Chinese translation
of a template recipe unclear.

## Decision

Use `v0.0.1-preview` for the Git release. Keep the existing package version,
which Python normalizes to `0.0.1rc0`. Document installation into a new virtual
environment from the tag, source retrieval for examples, and replacement of an
older source build with the same package version. Pin the packaged README's
guide links and package documentation URL to the tag.

Describe template builders as code that defines build configuration and steps.
Preserve public type and method names, existing anchors, and documented service
limitations. Explain that preparing configuration locally does not submit a build.

## Rationale

A fixed tag makes the reviewed source and matching guides installable without
following a changing branch. Concrete descriptions help users distinguish build
configuration from cloud submission.

## Scope

README translations, user guides, example setup and the package documentation
URL. The corresponding Go guide uses the same tag in its own repository.

## Alternatives

Do not change runtime behavior, add a new version alias, rename public APIs or
claim publication to a package index. Repository layout is unchanged.

## Validation

Check documentation links, paired guides, fields, and locked installation. Run
required CI on the final merged commit before tagging. After pushing the tag,
install it outside the checkout, confirm its resolved commit and compare the
runtime package contents with the cloud-tested wheel. Keep run evidence outside
the checkout and report results in the pull request.

## Consequences

The package README changes wheel metadata and its full digest. Runtime source
and dependencies remain the same. The tag publication and subsequent installation
verification are recorded separately from this documentation decision.
