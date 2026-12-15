# Review the preview-to-target migration guide

Status: implemented

## Problem

The migration table repeated complete legacy signatures and response trees for removed methods, listed some unchanged behavior as a change, and mixed target service rules with observed preview behavior.

## Decision

Compare the released `v0.0.1-preview` with the `0.0.1` branch. Remove unchanged claims and unsupported preview guarantees. Summarize removal of a whole method without describing shared response types as globally removed. Keep all existing method anchors, real parameter and model changes, required/null distinctions, permissions, and replacement limitations. Describe target service behavior as API-contract requirements, not cloud acceptance results.

## API design

No SDK or API changes. In particular, `Sandbox.create` keeps `cpu` and `memory_size`; clarify selection of the original physical template or an existing preview size member. Clarify the three renamed Template response model types, the unchanged null submission capability, and the distinction between target physical-template management and preview aggregation.

## Alternatives considered

Keeping the expanded old response trees obscures actual migration work. Removing whole rows would hide real removed entry points. Preserve the method table and link repeated nested fields to their complete description in the same table.

## Dependencies

The reviewed preview is Python `c323aed6ba688a18ca44a3f2d886ecaa48337554`; target source is `18a9dd8604405b34bbebe0cafd6d39c4b0ce07a1`. Use the corresponding [Go migration guide](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-go-sdk/blob/0.0.1/docs/versions.md) and the supplied December API contract as references.

## Test strategy

Independent reviewers inspect templates, sandboxes, other resources and their cross-language descriptions, then cross-review the combined diff. Public Python calls against local HTTP fixtures distinguish parameter forwarding and response decoding from service guarantees. Run documentation, generated-reference and paired-guide checks; retain detailed reports outside the repository. This documentation change requires no new cloud writes.

## Acceptance criteria

All 69 method anchors remain. The guide preserves actual compatibility differences and size parameters, removes repeated and unchanged claims, and passes documentation and paired-guide checks. Remote CI results are reported in the pull request.
