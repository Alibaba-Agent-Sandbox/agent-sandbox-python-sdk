# Created volumes and snapshots in the current-service preview

Status: implemented

## Problem

In Hangzhou, CreateVolume and CreateSnapshot can commit the write and return HTTP 201 with the new resource. The preview decoder recognized only the documented 200. A caller could see a contract error after a successful write and create a duplicate by submitting it again.

## Decision

Accept the observed 201 on these two preview operations. Validate the response envelope and a nonblank resource ID, return the existing typed model, and retain the actual HTTP status on its metadata. Keep the current release label so existing source installations can be identified by revision or wheel digest.

## API design

The model exposes `result.volume.volume_id` or `result.snapshot.snapshot_id`. The caller can use that ID for independent reads and cleanup. Errors reported in the envelope still propagate. If the result of a write is uncertain, the caller can reconcile by Team and unique volume name, or by Team, source sandbox and unique snapshot name.

## Alternatives considered

Accepting every 2xx for every operation could turn an empty or malformed response into a successful creation without a resource identity. Replaying an uncertain write can create a second billable resource. A response override limited to the two observed operations preserves the existing method signatures and other operation contracts.

## Dependencies

The generated operation table comes from the checked-in generator, the native service metadata and the supplied target contract. The runtime continues to use the locked dependencies and the current Team credential rules.

## Test strategy

Exercise 201 responses and invalid or rejected envelopes on installed wheels in both calling modes. Verify that newly created cloud objects have the reported ID, reach the expected state or configuration, and can be deleted. Keep local regression, service observations, explicit preview refusals and fixture-dependent work separately identifiable in the per-method evidence.

## Acceptance criteria

Both resource families accept a genuine 201 with a usable identity. The user guide explains uncertain writes, the method reference covers the public preview surface, and the engineering record identifies the tested artifacts and remaining production gates. [Verification record](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-03-preview-delivery.md)
