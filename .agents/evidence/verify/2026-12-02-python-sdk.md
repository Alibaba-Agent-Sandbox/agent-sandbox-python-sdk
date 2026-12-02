# Python SDK release-branch verification

## Sources and review

The implementation follows the user-edited single-style design and the subsequent decision to expose only Sandbox and AsyncSandbox. Three independent workstreams reviewed the public controls, authorization and transport, and native envd binding. A second cross-review checked requests and results across those boundaries. The original third-design checker failed on createSandbox because it expected the previous aliases. The current check derives field names from the two API sources and compares the edited document. The 26-operation envd table and its component appendix were retained.

- The 53 public control operations have 214 root business parameters. Independent checks matched 106 sync/async signatures and sampled 370 nested scalar translations. The review fixed inherited VPC fields, including the different Sandbox and Template wire spellings for vSwitch IDs. It also reconciled business errors inside HTTP 200, read/write field directions, and input-only quota nullability.
- Signature and route checks exercised all 53 target operations synchronously and asynchronously through a signed local HTTP listener. The resulting 106 requests are controlled wire results. The [data evidence](2026-12-02-envd.md) records the base E2B calls and the distinct real-service exercise.
- A consumer typing example covers class and instance control calls. mypy 2.4.1 and Pyright 1.1.414 accepted the scoped valid examples and rejected four invalid ID/alias uses. Generated stubs distinguish the preview input and target constructor.

## Installed packages

The preview wheel is version 0.0.1rc0 under Python's version normalization; the target wheel is 0.0.1. Each uses e2b 2.51.0. Contract and wheel tests run from outside the checkout, with the full hash-locked dependency set. The packages do not require an interpreter distribution, CLI or source research directory.

The initial target workflow fixture treated E2B's multipart upload as raw bytes, so two readback assertions failed. The receiver now decodes the multipart part; both original sync/async byte assertions passed. Endpoint binding, typed control IDs, failed reconnect preserving the old snapshot, successful reconnect invalidating stale credentials, explicit null and verified instance cleanup remain separate assertions.

### Final installed-wheel matrix

The reviewed product revisions were `8583fbd` (preview) and `ef6e23f` (target). For each branch and each interpreter, a wheel was built from its committed code; a new external environment installed the hashed lock export and then that wheel with `--no-deps`. The checks ran under `python -I -m pytest` from outside the checkout. The import location was inside the new environment. Each package contained its public type stubs and py.typed marker; package contents excluded the research directory, tests and credentials.

| Branch / wheel | Python 3.10.20 | Python 3.12.15 | SHA-256, identical on the two builds |
| --- | --- | --- | --- |
| main / 0.0.1rc0 | 162 passed | 162 passed | `5a8b807e52ed5fec6784097554cc3682504d519b7f16baf2500539b072a002a6` |
| 0.0.1 / 0.0.1 | 162 passed | 162 passed | `07c7b010544d06efe35aa0169e960c2dfc410904787718b269ad0cbf27fe1f7e` |

Within the 106 route cases, the preview sent 80 signed loopback requests and explicitly declined 26 unusable calls before I/O. The target sent 106 signed loopback requests. CPython 3.12 emitted upstream deprecation warnings from the pinned POP signing library. The documentation checker passed both with the full design workspace and in the standalone SDK tree.

## Real services

- Current native Hangzhou POP read: installed preview wheel, official credential chain, Team.list(page_size=1).next_items(), HTTP 200 with typed page and actual request ID. No resource changes.
- Current Express data: one owned instance with envd 0.5.2; sync/async commands and binary transfer passed. The current control API created and deleted this fixture. Independent GET after DELETE returned 404. See the data evidence for binding provenance and limits.
- Target route availability: an installed 0.0.1 wheel read the native Team list from the same Hangzhou POP endpoint (HTTP 200). A target Sandbox.list(max_results=1) for an authorized Team returned HTTP 404, InvalidAction.NotFound. The supplied target contract has no servers entry. No target mutation was submitted; a deployed target gateway is needed for cloud target acceptance.

## Reproduction

Run the tests against each branch's installed wheel and use the original design pack for source regeneration. Source/checksum verification, local HTTP, current-service reads and a deployed target gateway are separate scopes. No PyPI publication was requested.
