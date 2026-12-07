# Sandbox creation examples and migration impact

The migration guide compares the aligned preview (`5057cc3`) and the December candidate (`4b0235e`). The earlier code on the named release branch has a different Team signature. The guide and its verification apply to the Python caller.

## Installed clients and examples

Used Python 3.12.15 outside both checkouts with a separate locked environment per wheel. The preview wheel SHA-256 was `07249dd985b4c722b84245f0f4c3b7bb8a78d28fb0a31cbf7e9ead811062999e`. The December wheel SHA-256 was `28d31f0972c2a7fed42b077e47d45e6504fbe004fc5caa117c659ff76e198d78`. The current service's generated SDK 1.5.5 located the existing Team template by ID for the preview run.

- Compiled the four Python blocks directly from the guide. Bound each of the three documented calls to both synchronous and asynchronous signatures in each wheel and passed the exact keyword values through each wheel's request preparation. Checked the alternate snapshot UUID and the three inline IAM, VPC and Layer examples, including nested wire names. Both wheels rejected mixed sources, a malformed snapshot UUID and an idle timeout equal to the total timeout. The preview adapter accepted the common input and rejected each additional source and the optional creation token before transmission.
- The candidate public contract projection matched the supplied `openapi (3).json`, SHA-256 `975a5c6fc57a4cb2681defcb11b06ea3768c1d6189b1ac3184aa0f51dd9cd170`. It specifies HTTP 200 for successful creation. Its description conditions the 24-hour idempotency behavior and idle timeout on service implementation.
- Ran the installed preview control suite, `tests/test_preview_control.py` (30 passed), and the candidate control, public input and scalar suites (25 passed). These are local tests. The candidate emitted deprecation warnings from the Alibaba Cloud OpenAPI dependency.

## Real Hangzhou requests

On 2026-12-07 the aligned preview listed Teams with the RAM credential chain (HTTP 200). Located one existing project template, then executed the guide's common initialization and entire template-ID example, including its cleanup. The call used a physical template ID, a five-minute timeout, environment variables, a unique metadata marker and protected business-port access. It printed exactly

```text
Sandbox 201
```

The real create returned a Sandbox handle and the documented HTTP 201. After the example's `sb.kill()`, an independent `Sandbox.get_info` for that instance returned HTTP 404. The run reused an existing Team Key. It created one instance and released it. No credential values or private resource identifiers were recorded.

In the same region the candidate's `Team.list` returned HTTP 400 with `InvalidVersion`. The two candidate-only creation examples, the HTTP 200 create response, idle termination and idempotency replay have no successful cloud observation in this run. The examples show inputs accepted by the candidate.

## Review and document checks

Three independent first-pass reviews compared the create contract, caller impact and examples. The second pass examined the actual guide. It distinguished names previously passed as IDs, applications that require a single success code, callers that assume a fixed state set, and operations that preview rejected entirely. It also checked creation and cleanup permissions, the default duration for snapshot creation, and token handling after successful cleanup.

GitHub's Markdown renderer produced one table with 28 two-cell method rows, four highlighted Python blocks, and a fragment link matching the creation example heading. Ran `python scripts/check_docs.py` and the staged whitespace check in each target tree. The candidate also checked generated controls and reference docs. The optional historical source pack was absent in the clean worktrees.
