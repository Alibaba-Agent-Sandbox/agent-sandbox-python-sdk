# Template inputs, service values and instance ports

Status: implemented

## Problem

[Issue 155](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/155) covers request values rejected by the SDK before the service can evaluate them. [Issue 156](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/156) covers offline matching of HTTPS instance and receipt ports.

## Decision

Use one regional create for default sizes outside the original automatic expansion rule, or when the caller leaves Team selection to the service. Preserve the name, CPU and memory. With a Team and a representable default, keep the multi-size workflow. Forward explicit additional sizes, including fractional CPU, zero and negative values. Keep existing whole-core names and encode a decimal point as `p` in names and tags so it cannot split the list of sizes. Only fetch missing runtime details for matching names or marked members. A Sandbox size selects an existing physical ID from cloud results. Sending only an unmatched name or ID would discard the size request.

## API design

Python accepts integer and fractional CPU values for regional templates and gateway builds. Both sync and async calls share the wire adapter. The filesystem adapter uses the existing E2B encoding for a zero ListDir depth.

Preserve explicit nullable template patches, empty configurations, omitted switches, recipe text and representable numeric values. A JSON parent cannot be null and contain an additional field in the same update. Reject only those path conflicts in the patch projection. An empty instance tag array without metadata uses the regional route. Decimal page cursors have no SDK quota on the page number.

## Alternatives considered

Rounding CPU can select the wrong instance size. Turning an omitted switch into false or dropping a null changes the write. Copying a control port to another service changes the destination. When deriving a business address from an offline instance receipt, compare HTTPS authorities using the default port of 443. Keep explicit RPC and file origins unchanged.

## Dependencies

The control service decides whether to accept a request. Template builds may fail after an accepted create. The existing managed template representation, Team identity and data protocol still apply. No new runtime dependency is required.

## Test strategy

Check the captured request, call count and returned request ID. Use independent fixtures for fractional metrics, close CPU values, explicit zero file depth, missing switches, nested null and default or custom ports. Keep live profile and data outcomes in the pull request.

## Acceptance criteria

Ordinary template requests preserve the caller's fields, launches select an exact match, and successful and failed service calls preserve their corresponding receipts. Matching HTTPS ports qualify the instance route and differing ports do not change explicit destinations.
