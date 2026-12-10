# December resource receipts and snapshot source

Verified on the PR #19 candidate based on `9fc8edd68a62d788e701f12cd8a0bafde46a77df`. The candidate under test changed the response decoder, its HTTP regressions and control reference. The wheel SHA-256 was `8f5d171085383e05389149fd1b07401965c46e8b9b410fed90e74e2beec6e392`.

## SDK checks

- Before the fix, all 18 new signed HTTP 201 cases failed on the original candidate. After the fix, the eight resource creates and Sandbox connect all returned the expected resource, fields, actual status and request header over signed local HTTP in synchronous and asynchronous mode. Each call sent one request.
- The decoder continued to reject a snapshot 201 missing its object or resource ID, a 202 containing a completion-shaped body, and a 204 without one. A spurious 201 on a Team read or Sandbox pause also failed. The existing signed HTTP suite covers corresponding successful 200 responses, 403 errors and the explicitly asynchronous preheated-pool delete.
- Installed the locked dependencies with `uv sync --locked --group dev`, built with `uv build --wheel`, installed the same wheel on CPython 3.10.20 and 3.12.15 and ran `python -I -m pytest -q <checkout>/tests` outside the checkout. Both passed 284 tests. Repeating the target-contract suite against the user-supplied OpenAPI with `SDK_TEST_OPENAPI` passed all 51 tests. `python scripts/check_docs.py` checked the maintained links, generated SDK and control reference. The optional historical design pack was absent in the isolated worktree.
- Rebuilt after the change to dictionary-shaped acknowledgements. The wheel's SHA-256 was `3a746ad5d26c229b661c3cadf2471b70ae059c156875b02148cb2ddf6bcb649f`. With the supplied OpenAPI enabled, all 286 tests passed on each of Python 3.10.20 and 3.12.15. The signed HTTP cases cover all ten acknowledgement-returning public operations, plus the bound Sandbox pause and delete, in both modes. JSON serialization retained exactly the three actual business fields. The body request ID remained distinct from the HTTP response header. A December pause with an empty body, or with only code and message, failed in both modes even when a header supplied a request ID.

## Service contract

The supplied `openapi (3).json` specifies that `CreateSnapshot` must check the actual source instance's account, Team, access and creation source. It also says the gateway still needs to implement the source and resource-permission checks. A visible instance with an E2B or unknown source would be refused with 403 under that contract. Reconnecting via POP does not create another instance. There is no source parameter for the SDK to supply or translate. Listing, reading and deleting an existing snapshot have separate resource-access rules.

`UpdateSandbox` similarly restricts the source instance. The operation-specific descriptions for pause and connect allow E2B and POP sources, including legacy instances. The runtime generation does not establish which endpoint created a given instance.

The installed candidate made real `Team.list(max_results=1)` calls to the Hangzhou endpoint using RAM credentials. Sync and async each received HTTP 400 `InvalidVersion`. This probe created no resources. Success statuses on the December deployment and enforcement of its snapshot-source policy still require cloud verification. [Target control implementation](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/pull/19) · [Production acceptance](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/5)
