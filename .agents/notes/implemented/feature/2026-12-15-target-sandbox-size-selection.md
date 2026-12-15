# Preserve explicit Sandbox size selection

Status: implemented

## Problem

The target Sandbox create signature removed the preview `cpu` and `memory_size` selection options. The user requires those existing options to remain. The supplied target CreateSandbox protocol has no writable CPU or memory fields, so sending them in the body cannot preserve the established contract.

## Decision

Keep both optional parameters on sync and async create. When both are supplied, resolve one existing physical template from the actual cloud runtime configuration. Read the supplied template ID, or page the Team's templates to resolve a physical name or a tagged logical profile name. Switching profiles uses the existing cloud profile-set and sizes tags and verifies the selected member's runtime. Both omitted keep the original single create request.

## API design

These are SDK selection options and do not enter CreateSandbox JSON. CPU accepts finite JSON numbers, including fractions; memory is integer MB. No allocation range is enforced locally. A partial pair, snapshot source, absent match or ambiguous identity cannot select one template and fails without creating an instance. Service read failures retain their request IDs. A directly matching physical template does not require valid profile tags or a surviving default member. The create response retains the service's physical template ID and metadata is unchanged.

The migration table was independently compared with both versions' public methods, schemas and response adapters. It now distinguishes required-field changes from already readable lifecycle values, documents template tag presence, keeps metadata as a supported input, and names the actual OAuth `m2m` and `user_federation` credential paths. Local HTTP probes confirm these paths and the relevant response behavior; this is not a target cloud success claim.

## Alternatives considered

Do not add undeclared wire fields, automatic template creation, group lifecycle handling, a local profile cache, new public parameters, new retry behavior or response-ID rewriting. The requested feature needs only read-only selection. Name selection must page the target ListTemplates API because its supplied contract has no native name or prefix query.

## Dependencies

Use the existing target POP transport, credentials and response models. The supplied OpenAPI and its wire operation definitions remain unchanged. Track delivery in [Python issue 174](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/174) and the corresponding [Go issue 91](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-go-sdk/issues/91).

## Test strategy

Public sync and async calls use a local HTTP service. Assert request ordering, selected physical ID, absence of CPU/memory from the create body, unchanged metadata and request headers, omitted options producing a single POST, fractional/zero/negative sizes, multi-page selection, sparse candidate detail reads, ambiguous or missing matches, and service 403/request-ID preservation. Run generation, documentation and full repository checks. These fixtures do not establish target cloud deployment availability.

## Acceptance criteria

Both public create methods accept the retained options and choose a unique existing physical template. No cloud write occurs while selection is unresolved. Matching Python and Go implementations use the same semantics, and the migration guide no longer describes these parameters as removed. Report real-backend limits separately from local protocol verification.

## Verification

The final wheel was installed outside the checkout and passed all 660 tests with Python 3.10 (`python -I -m pytest -q <checkout>/tests`). Its 26 package files match the source. The selector suite includes 64 sync/async cases. Generation, `scripts/check_docs.py`, paired guide/field checks and the Go repository's control/data signature checks passed. Independent cross-review fixed the relevant-row lookup and source-Team identity differences before the final run. Target Team.list in Hangzhou returned HTTP 400 InvalidVersion in both modes; no target create success or package publication is claimed. Final-head CI is recorded in the delivery PR linked to issue 174.
