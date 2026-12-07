# Upgrade table compatibility and rendering checks

Reviewed the migration table on release base `93e8747` and candidate base `ea6b95d` against preview `2ac839c` and the supplied December OpenAPI (SHA-256 `975a5c6fc57a4cb2681defcb11b06ea3768c1d6189b1ac3184aa0f51dd9cd170`).

- Compared the ordered method, input/output group, change group and field sequences before and after rendering. Both copies have the same 47 rows and 447 field entries, including nested entries. Headers are 方法 and 变化.
- Reviewed removed arguments and imports, authentication permissions, template aliases, lifecycle and snapshot eligibility, cursor reuse and response fields. For `Template.update`, only the changed Layer exception is bold in the permission/exception entry. For `Sandbox.get_info`, the new terminal and transitional states are bold while the unchanged not-found response stays plain.
- Checked the two SDKs' acknowledgement objects and pagination. Reading an optional string that becomes required stays plain. Testing a returned dictionary against `{}` and comparing the raw warm-pool cursor only to `UNSET` are highlighted separately. Both paginator implementations still support `has_next`.
- Parsed cmark-gfm output and the response of GitHub's GFM renderer (`POST /markdown`). In both renderings there is one table, two columns, 78 field entries with at least one breaking clause, and 80 strong spans. All strong spans in the table belong to those field entries. Group labels, added fields and compatible clauses stay plain. The guide SHA-256 is `005b892b60a06d5431adab5dc226e7639c0eb33cc77e713b90ede4bd8bff8edf` in both branches.
- Verified the [documentation](../../../docs/versions.md) with `python scripts/check_docs.py` and `git diff --check`. The candidate also passed its generated-code and reference checks. Optional comparisons with the historical workspace design pack are skipped in these checkouts.

This documentation check introduces no new cloud or package test results. The December service observations retain the scope recorded in the [field review](2026-12-07-migration-field-review.md).
