# Verify the preview method surface and preserve warm-pool observations

Status: implemented

## Problem

The previous public-contract check included successful live examples for 40 control methods. It did not establish both modes of each method on one wheel. A current-service detail response could also fail before decoding four nullable warm-pool observation fields. [Warm-pool issue](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/29)

## Decision

Use the public Python method as the counting unit. Verify both modes where available and record the result at the call site, including real failures. Keep the six preview refusals visible. Respect the five nullable observation fields on a returned warm pool.

## API design

The direction-specific native response validation accepts `None` for `ready`, `preparing`, `releasing`, `capacity_observed_time` and `current_error`. A missing field stays `UNSET`. Other observations and the resource identity retain their validation. The six unsupported control operations report the preview adapter's own limitation. Public signatures and E2B transports are unchanged.

## Alternatives considered

Relaxing all of `PublicWarmPool` would accept invalid resource identities and capacity types. Replacing one RPC with several calls to a differently scoped template or port-management API would require a separately reviewed adapter. A new process for each data case helps diagnose shared connection failures. The normal same-client sequence remains a separate test.

## Dependencies

The checks use the preview wheel with locked dependencies, E2B 2.51.0, the Hangzhou Express endpoints, two runtime generations, and test-owned resources. A pre-existing OSS bucket supplied a location for read-only volume configurations. The SDK test did not create or change its contents.

## Test strategy

Compare the installed methods against the public contract and the native E2B classes. Call through the public SDK, capture the returned type and its printed projection, and check effects and deletion independently. For a local helper, use real local inputs. For a local refusal, consume lazy pages and observe whether a network request occurred. Exercise response variants that the live service did not emit separately in local contract tests.

## Acceptance criteria

Every control, data and helper method has an identifiable result and scope. Report cross-network and cross-version behavior independently. A successful assertion in a local test, a type annotation or a failed setup step cannot supply a missing cloud return. [Results](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-05-preview-live-methods.md)
