# Multi-profile templates in the Python SDK

Status: proposed

## Problem

A caller wants one build configuration to create several ordinary second-generation cloud templates and to address those templates together. Current template and sandbox writes allocate one resource per request.

## Decision

The [design proposal](../../../../design/多规格模板与批量操作设计.md) specifies default profiles, configuration, single and group calls, resource naming, membership, pagination, partial outcomes and recovery. Product approval and implementation remain pending.

## API Design

The default profile list is 2 vCPU / 4096 MB, 4 / 8192 and 8 / 16384. A physical ID selects one resource. An explicit group selects all its members. Each sandbox retains its independent data connection. Default template creation and listing have a different return shape under the proposal.

## Alternatives considered

Inferring groups from cloud name suffixes would include unrelated resources. Independently grouping each native list page would split or repeat the same group. Storing membership only in a local file would make cloud groups disappear for a new SDK client. The proposal uses create-time tags, provider IDs, and the original cloud name as the first member.

## Dependencies

The existing native template adapter, the supplied December OpenAPI and the regional service determine the supported per-resource fields. The design relies on name uniqueness within a Team, readable group tags and physical IDs.

## Test Strategy

Review every existing resource method and reference to a template. Exercise lookup and naming examples against the supplied schema. The design specifies separate installed-wheel and cloud scenarios for a future implementation.

## Acceptance criteria

The proposal identifies cardinality, return types, billing effects, scoped permissions and recovery for affected calls. The proposed runtime capability requires the independent cloud runs in the design before it can be advertised. See the [review record](../../../evidence/verify/2026-12-07-multi-profile-templates.md).
