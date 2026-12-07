# Select CPU when creating a sandbox

Status: proposed

## Problem

A developer needs to reuse one template ID or name for sandboxes of different sizes. The earlier proposal required choosing a physical member and introduced public batch results.

## Decision

The product requirement places the choice on `Sandbox.create(cpu=...)`. Template CRUD retains one public identity and each launch returns one ordinary sandbox. The [design](../../../../design/多规格模板与批量操作设计.md) specifies the proposed defaulting and compatibility behavior.

## API design

Creating an ordinary second-generation template requires the build configuration. CPU selects memory at instance creation, with built-in pairs of 2/4096, 4/8192 and 8/16384 in vCPU and MB. The configuration-file format, first-entry default for new templates and physical naming scheme are proposals.

## Alternatives considered

The previous [design revision](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/98f734d/design/多规格模板与批量操作设计.md) introduced public group selection and fan-out. Those calls would allocate extra instances and return a different Python object. The current design keeps any physical template preparation inside the adapter.

## Dependencies

The supplied current and December interfaces place CPU and memory on ordinary templates. They do not yet support CPU selection on an instance create request. A compatibility adapter requires reliable cloud-side association and the relevant read and write permissions. A native launch path depends on a service contract for startup sizing.

## Test strategy

Static checks verify the source fields and Python examples. The design lists separate installed-SDK and cloud acceptance cases for resource identity, actual CPU and memory, launch count, recovery, fixed templates and snapshot restore.

## Acceptance criteria

A caller uses one template ID and one launch call per instance. Cross-machine reads resolve the same public ID and existing single-size callers retain their original behavior. Runtime implementation and cloud acceptance remain pending. [Design checks](../../../evidence/verify/2026-12-07-template-launch-cpu.md)
