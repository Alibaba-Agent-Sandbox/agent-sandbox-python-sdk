# Native POP ownership of five preview control areas

Status: implemented

## Problem

The preview offered custom domain management, metrics queries and usage queries alongside the native POP APIs. The product decision assigns these operations and standalone resource group and tag management to POP. [Scope request](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/11)

## Decision

On `main`, the preview generator selects the 46 control operations in the revised scope. It drops the five CustomDomain operations, GetMetricData and GetResourceUsage. ResourceGroup and ResourceTag already had no independent binding.

## API design

The removed resource classes have no synchronous or asynchronous client attributes, typing declarations or exclusive business models. Clients of the old preview can use the corresponding native APIs. Retained operations keep their POP fields. Examples include Team's resource group filter, Snapshot's tags and the usage in the Quota response. The local file helpers and the base E2B data objects keep their existing interfaces. [Migration guide](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/c9781c3223b86d687c50c0167fe0bd1f8fd6590d/docs/versions.md#preview-中的原生-pop-操作)

## Alternatives considered

A disabled method would still appear in completion and count as a public SDK interface. Selecting the resource surface during generation keeps the runtime, type checker and method reference consistent.

## Dependencies

The original design, POP metadata and supplied OpenAPI remain the generator inputs. The package retains its preview version and locked dependencies.

## Test strategy

Exercise the absence of the five resource groups and their async counterparts on the installed package. Compare the retained operations and models against the previous preview, test the resource group and tag fields, and verify a read-only POP migration with the separate official client. [Verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-03-preview-pop-only.md)

## Acceptance criteria

The signed contract suite covers the retained surface, the public examples and handbook match the installed package, and both Python versions in CI pass. The separate production-acceptance issue continues to track service-level requirements on retained methods. [Production acceptance](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/5)
