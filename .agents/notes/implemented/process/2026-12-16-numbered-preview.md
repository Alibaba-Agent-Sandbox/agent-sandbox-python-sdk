# Install the preview with the reduced resource API

Status: implemented

## Context

[PR #181](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/pull/181)
removed the public management resources. The previous installation instructions
still selected a revision that exposes them.

## Decision

Use Git tag `v0.0.1-preview.1` and Python distribution version `0.0.1rc1`.
Pin the packaged guides and examples to the same tag. Keep the version checks
in the preview lifecycle probe and in the standalone envd worker exact.

## Rationale

Users need to distinguish this API surface from the earlier preview. The
documentation check must keep rejecting links to the target branch and check
anchors in the versioned README.

## Scope

Version, project metadata, guides, examples and test programs. The SDK and its
dependencies stay unchanged. The Gen2 directory test keeps its strict second
call assertion. The guide describes the observed envd 0.5.2 result separately.

## Alternatives

Reusing the earlier package version risks leaving the old API installed. Moving
the earlier tag would break existing source pins.

## Validation

Test the same installed wheel on Python 3.10 and 3.12. Check receipt binding,
rejection of the previous preview by the lifecycle probe, user guide links,
and the hosted lifecycle and Gen2 data suites. Compare the runtime files with
the previously tested artifact. Keep run results in CI and the pull request.

## Consequences

The tag and distribution have different spellings. Confirm the resolved Git
commit and installed package after tagging. Private L4 allocation and TCP
exchange remain unverified in this release.
