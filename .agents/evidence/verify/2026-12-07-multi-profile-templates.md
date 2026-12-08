# Multi-profile template design review

Scope: the proposed [Python design](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/blob/98f734d2ca41bf316d784a9fb3a7f7e1148e6346/design/多规格模板与批量操作设计.md). The SDK baselines were `main@2ac839ca1e9d3ae81b4cdbfc0d8b3da42141872c` and `0.0.1@30295eecfa37faee027a345ed975de8cf091b4d3`. The supplied `openapi (3).json` had SHA-256 `975a5c6fc57a4cb2681defcb11b06ea3768c1d6189b1ac3184aa0f51dd9cd170`.

## Independent review

Three reviewers examined the cloud contract, the Python calling experience, and identity and recovery independently. Their second pass challenged the complete draft against those same sources.

| Case | Finding and resolution |
| --- | --- |
| Template and instance cardinality | One physical create accepts one specification or source. The proposal exposes a group of actual templates and one ordinary SDK sandbox handle per explicitly selected member. The draft covers existing single-resource consumers, Layer, snapshot and envd calls. |
| Discovery | `ListTemplates` has no exact-name or prefix query. Native pages and tag visibility can split a group. The draft specifies full visible-page discovery, physical and grouped views, tag filtering and ambiguity handling. |
| Name and tag limits | The supplied schema gives the template name a minimum length. The [official console documentation](https://help.aliyun.com/zh/agent-sandbox/console-management-custom-templates) supplies the 36-character rule. The proposed reserved values use only simple ASCII characters and a bounded profile string. Product tag limits and readability still require a regional check. |
| Lost replies and retries | A group identity must be available before writing. Only the caller's original receipt can distinguish a known unsubmitted member from an unseen member. The proposal covers deterministic identifiers where the service supports idempotency, first-member conflicts and incomplete deletion. |
| Cancellation and cleanup | A created instance may have a verified ID even when binding its data connection fails. The sample cleans all verified new IDs and continues after individual cleanup errors. The proposed cancellation result preserves known IDs and in-flight uncertainty. |
| Permissions and cost | The supplied document provides RAM resource scopes for template, cache and warm-pool operations. Target sandbox create and list declare POP signature without RAM action metadata. Legacy cache observations and regional single-template results were not taken as proof of three-profile support. |

## Checks

- A read-only Python audit checked the supplied digest, all 57 OpenAPI operations and both branches' 46 public control methods. It matched the template-facing inventory, CPU and memory constraints, mutually exclusive sandbox sources, list filters, RAM data for 14 operations and signature declarations for two sandbox operations.
- The same audit parsed both Python examples using `ast.parse` and the JSON configuration using `json.loads`. It checked the three cloud names, ordered profile tag value, default memory amounts and aggregate CPU and memory. The snippets use proposed APIs.
- `python scripts/check_docs.py` and `git diff --cached --check` validate the maintained document links, installed-project documentation rules, and change formatting. The repository's optional external research pack is absent from a standalone checkout.

## Verification boundary

This change adds a design proposal and its indexes and records. It does not modify runtime code or the release comparison. No new templates, instances, caches or pools were created. Installed-wheel and real regional acceptance of the proposed operations are pending implementation. Historical single-template observations remain in the [December 7 template record](2026-12-07-gen2-preview-templates.md).
