# Prepare Python SDK Preview.3

Status: implemented

## Context

Preview.3 delivers name-based sandbox creation, managed template resolution, and the
gateway request and response changes reviewed in [PR #196] and [PR #198].

## Decision

Pin source installation, package documentation links and live-test version checks to
`v0.0.1-preview.3`. Package it as `0.0.1rc3` and publish the tested wheel with its
SHA-256 checksum on GitHub Releases.

## Rationale

An exact tag keeps the installed package and user guides aligned. The wheel uses a
PEP 440 release candidate version.

## Scope

Distribution metadata, versioned examples and test version checks. The release
candidate takes its SDK runtime and locked dependencies from `5ca6ba57`.

## Alternatives

Installing from a moving branch would allow the SDK and its examples to change
between installs.

## Validation

Run the Python 3.10 and 3.12 installed-wheel CI matrix and the paired SDK contract
checks. Exercise hosted create, execute, reconnect, read and release using the wheel
selected for upload. After tagging the merged commit, verify both public installation
paths and compare the published wheel digest.

## Consequences

The new preview becomes available through the Git tag and GitHub Release assets.

[PR #196]: https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/pull/196
[PR #198]: https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/pull/198
