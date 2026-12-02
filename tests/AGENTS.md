# Test instructions

Read the root [AGENTS.md](../AGENTS.md) and [test map](README.md).

- Test externally observable contracts and failure behavior. Do not add tests that merely count directories, repeat implementation branches, or assert documentation wording.
- Do not collect or execute downloaded SDK snapshots as project tests.
- Keep offline tests independent of account credentials. Real-backend tests require explicit selection and configuration; missing configuration is a recorded skip, never a pass.
- Test E2B fidelity and POP fidelity separately. Include Template omissions/null/empty values and required response handling where adaptation is implemented.
- Record local HTTP tests separately from real-backend tests. A mock or static signature comparison does not prove service compatibility.
- Clean up resources created by the test, preserving borrowed resources. Confirm remote deletion independently where the test's claim requires it.
- Keep minimal fixtures sanitized and versioned. Do not store tokens, account IDs or unredacted responses. Avoid duplicating full research snapshots in fixtures.
