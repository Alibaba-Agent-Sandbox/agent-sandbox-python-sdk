# Preview return-field reference

Scope: the public handbook on preview source `057fbaacb28ebfe858ca4e7924720bcfd9617a88`.

- Compared all 92 method headings with the previous handbook. Confirmed return types for the 46 cloud operations and the 25 data and 21 helper methods. Compared the instance detail rows to the actual declarations and preview adapter: 22 instance fields, two inherited attributes, five nested network fields and four diagnostic fields. Create/connect, detail/list and update have different field guarantees.
- Checked the native file, process, directory-event, handle, reader and paginator results against E2B 2.51.0 and the preview classes. In particular, a file entry has eleven fields including its four inherited write-result fields. The sync process handle exposes its PID. The async handle also exposes stdout, stderr, exit code and error.
- Compiled all Python snippets, compared the existing input and literal output blocks with the pre-edit handbook and validated the Markdown with the GitHub Flavored Markdown table renderer. The added detail example's output matches the synchronous second-generation entry for `Sandbox.get_info` in the [recorded call](2026-12-07-preview-methods/control.json).
- All 98 Python snippets compiled. The 95 literal output blocks include the newly displayed recorded detail example. The Markdown link, generated-control and whitespace checks passed (`python scripts/check_docs.py`, `git diff --check`). The optional research snapshot is absent from the public checkout.

Documentation-only change. No cloud mutations or new service acceptance runs were needed. The L4 example continues to show the observed failure.
