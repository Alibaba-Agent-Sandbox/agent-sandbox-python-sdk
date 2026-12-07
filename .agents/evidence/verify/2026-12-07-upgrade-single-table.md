# Single-table migration guide checks

Comparison sources: preview `057fbaa` and the December candidate `f2e95a5`. The distribution branch baseline is `8707e29`.

- Compared the two copies of `docs/versions.md` byte for byte. A GitHub Flavored Markdown renderer produced exactly one table, two columns and 47 data rows. The first-column entries are unique.
- Compared the rows with the [operation inventory](2026-12-07-migration-field-review.json). It records 46 controls. Of those, 45 have user-facing changes. The remaining two rows describe the client and sandbox constructors. `Quota.list` has no recorded difference.
- Cross-checked assumptions about template receipts and Layer fields, snapshot-source eligibility, preview-only credentials and the returned model, data binding and pagination fields. The three creation methods with a client token describe its regional support. The page identifies the December candidate and the recorded regional response.
- `python scripts/check_docs.py` and `git diff --check` passed in both worktrees. The public checkouts omit the archival design comparison inputs.

No SDK implementation or public signature changed. New-version cloud behavior is scoped to the contract and candidate. The previously recorded region checks are documented in the [underlying field review](2026-12-07-migration-field-review.md).
