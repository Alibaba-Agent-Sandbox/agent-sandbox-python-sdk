# Create and manage one template across multiple sizes

Status: proposed

## Problem

An ordinary second-generation template needs the CPU and memory requested at creation in addition to the three built-in sizes. A client may receive the real ID of any of the physical templates from the console and still needs to manage one template through the SDK.

## Decision

Take the requested pair from the existing template runtime configuration. Include it once alongside 2/4096, 4/8192 and 8/16384 in vCPU and MB. The caller still creates a single sandbox per launch. [Full design](../../../design/多规格模板与批量操作设计.md)

## API design

Omitting CPU and memory at launch selects the pair supplied when creating the template. Specifying another prepared pair selects that size for one sandbox. The public name is the caller's input. Each physical name encodes it as `abx_<name>_<cpu>_<memory in MB>`, with `_d` on the default size only. Validate the public name and all generated names before writing. The largest suffix in the requested set determines how much of the 36-character limit remains for the user's name. [Naming and launch checks](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-08-template-profile-names.md)

The SDK keeps no local template registry, progress file or persistent cursor state. A JSON file is input to a create call. The scope, original IDs, common labels, default and operation receipts are resolved in the cloud. Logical pages count published templates after membership and authorization checks. A same-name replacement with another ID stays outside the original batch. [Merge and risk verification](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-08-template-merge-risks.md)

The preview input inventory contains 14 methods, including `Template.create(name=...)`. Four more can expose a template identifier solely in the result. The proposal changes five Template and four Sandbox methods across those 18. Only Template creation, update and deletion write multiple physical templates. All five WarmPool methods and four first-generation TemplateCache methods retain physical IDs. An instance may display its public template identity when a cloud record connects it to the original member and creation batch. Reconnecting to that instance remains possible with existing instance permissions even when the extra template information is unavailable. [Method and result inventory](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-08-preview-template-identifiers.md)

An optional JSON file adds sizes. The default physical ID identifies the logical template. A regional control service would durably register the scoped names, original IDs, frozen inputs, operation version and per-write receipts. It would create the default size first and publish one template after all physical creates are accepted. Launches wait for the associated builds to complete. A delete freezes its membership before the first write and removes the default size last. Authorized detail lookups by a deleted member ID would still report the original operation until deletion completes. An operation handle would support inspecting, resuming and cancelling an unpublished create. Warm-pool capacities remain per physical template.

Each size retains its create receipt and its first build result separately. A confirmed rejection leaves the batch unpublished. A first build failure on a published template keeps its ID readable and blocks new launches across all sizes. Details expose the affected member’s build state and the operation that produced it. Details retain the native build state and optional reason. An explicit repair or deletion can proceed once conflicting writes are settled. A polling timeout only ends that wait. [Contract and failure cases](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-08-template-first-build.md)

A managed launch on a nondefault size returns the default member's physical ID as its public template ID. The instance keeps its own ID. Its source must outlive template deletion and operation replay while that instance is visible. Warm pools use the physical member ID from template details. A snapshot restore has its own source. Lost launch responses, cancellation competing with publication, and a corrective update after a partial rollout have explicit outcomes in the [lifecycle review](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-08-template-flow-review.md).

The proposed read-only `Template.resolve_id` returns one authorized physical ID for a size, such as the ID needed by a warm pool. Launch uses the same selection during its own call. Template management uses the original member set. The design specifies a partial-delete exception with member outcomes, request IDs and a cloud operation ID. The current preview guide documents only supported template size inputs. [Parameter, error and cost review](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-08-template-profile-boundaries.md)

## Alternatives considered

Creating secondaries first and storing their IDs on the default template can recover membership after publication. It loses the original delete intent when the default template disappears. A local file also loses that information when a different client takes over. A database commit can publish or withdraw one SDK-visible entry. The individual POP writes remain separately observable and can fail or complete at different times.

## Dependencies

The current sandbox-create contracts only accept an existing source. The proposed service needs transactional reservations and progress, permission checks on every lookup and recovery, and evidence of individual provider effects. A timeout, expired lease, ordinary 404 or matching name cannot retire an uncertain write. A step must have a verifiable outcome, replay under proven provider idempotency, or be sealed by the physical receiver before replacement. Existing POP alone has no cross-template transaction or such recovery service. A preview Team Key alone lacks a verified lookup path for physical template membership.

## Test strategy

Verify the union and selection rules using a public name and the real ID of a nondefault member. Check aggregate template reads and writes, one sandbox launch on the selected size, one pool on the specified physical member, and the source fields visible from a fresh client. Inject crashes at each boundary between a physical write, receipt, index update and logical commit. Read from a fresh client during partial deletion. Exercise concurrent launch, update, delayed writes, permissions and re-creation by name. A local design experiment covers two of the write/receipt gaps. Production acceptance needs the actual resource service. [Contract and example checks](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-07-template-create-profile-resolution.md) · [Crash experiment and review](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-08-template-operation-recovery.md)

## Acceptance criteria

The proposal is reviewable independently of the version migration guide. An implementation must produce four sizes for 1/2048, three for an already included pair, one public template and one sandbox per successful launch. Recovery must preserve unrelated resources, pool capacity and established IDs. [Previous review of launch selection](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/299b313e050566987d5028d4df3d6b16475ebc17/.agents/evidence/verify/2026-12-07-template-launch-cpu-memory.md)
