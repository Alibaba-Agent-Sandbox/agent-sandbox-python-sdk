# Select CPU and memory when creating a sandbox

Status: proposed

## Problem

A developer needs to start instances with different CPU and memory allocations from one template ID or name. The same CPU count can be offered with more than one memory size.

## Decision

The product requirement puts both `cpu` (vCPU) and `memory_size` (MB) on `Sandbox.create` and `AsyncSandbox.create`. Ordinary template creation needs no size arguments. Every launch returns one sandbox. [Design](../../../../design/多规格模板与批量操作设计.md)

## API design

The built-in pairs are 2/4096, 4/8192 and 8/16384 in vCPU and MB. The proposal matches both supplied values exactly. A single value must identify one pair. Omission selects the template default. Configured pairs can share either value. The configuration file, first-entry default for new templates and physical naming scheme are proposed choices.

## Alternatives considered

One public template and one launch preserve the caller's template ID and return type. A CPU-only lookup cannot select between 4 vCPU with 8192 MB and 4 vCPU with 12288 MB. Any physical template preparation belongs inside the adapter.

## Dependencies

The supplied December create request and the current preview adapter have no launch fields for either size. Ordinary templates already have both fields in the runtime configuration. A compatibility adapter needs a durable association from each pair to its verified physical template in the same region and team. A native launch path depends on a service contract for both inputs.

## Test strategy

Check the supplied API, generated stubs and both examples. Future cloud acceptance covers same-CPU instances with different memory, actual allocations, ambiguous and missing pairs, fixed templates and snapshot restore.

## Acceptance criteria

A caller can select each configured pair from the same template. Reads on a second client resolve the same public ID. A caller with a fixed-size template can still omit both inputs. The proposal awaits implementation and cloud acceptance. [Current design checks](../../../evidence/verify/2026-12-07-template-launch-cpu-memory.md) · [Earlier CPU-only review](../../../evidence/verify/2026-12-07-template-launch-cpu.md)
