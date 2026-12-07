# Create and manage one template across multiple sizes

Status: proposed

## Problem

An ordinary second-generation template needs the CPU and memory requested at creation in addition to the three built-in sizes. A client may receive the real ID of any of the physical templates from the console and still needs to manage one template through the SDK.

## Decision

Take the requested pair from the existing template runtime configuration. Include it once alongside 2/4096, 4/8192 and 8/16384 in vCPU and MB. The caller still creates a single sandbox per launch. [Full design](../../../../design/多规格模板与批量操作设计.md)

## API design

The proposal uses the requested size as the default launch size and treats a custom JSON file as additive. The template has one public ID. The physical name convention starts discovery. Scoped template details, a creation identifier and matching real IDs establish the affected resources. Shared template updates and deletions can fan out. Instance creation selects one. Warm-pool capacities keep their physical targets.

## Alternatives considered

The previous proposal omitted the pair at template creation and allowed the file to replace the defaults. Those rules give different results for a caller requesting 1/2048. Recognizing members solely by name could include manual resources or reuse a deleted template's identity. In the proposed write order the anchor is created with the actual secondary IDs, without requiring metadata edits through UpdateTemplate.

## Dependencies

The current sandbox-create contracts only accept an existing source. The adapter needs reliable, authorized template reads, creation-time tags, sufficient tag capacity, and verifiable ownership during partial cleanup. A preview Team Key alone cannot distinguish the default and secondary IDs. Keeping a cold raw-ID launch working with only that key and the proposed common default would require a verified resolution path for that credential.

## Test strategy

Verify the union and selection rules, both public call forms, and each of the 13 public operations accepting a primary template ID. Future service tests cover resource identity, filtered pagination, actual allocations, concurrent creates, partial deletion, errors and cleanup. [Design verification](../../../evidence/verify/2026-12-07-template-create-profile-resolution.md)

## Acceptance criteria

The proposal is reviewable independently of the version migration guide. An implementation must produce four sizes for 1/2048, three for an already included pair, one public template and one sandbox per successful launch. Recovery must preserve unrelated resources, pool capacity and established IDs. [Previous review of launch selection](../../../evidence/verify/2026-12-07-template-launch-cpu-memory.md)
