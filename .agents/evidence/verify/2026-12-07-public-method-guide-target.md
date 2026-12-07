# December SDK user guide by method, argument and result

Documentation baseline `f3520df`. Checks ran on the edited guides before submission.

- Ran `python scripts/check_docs.py`, including both generator checks, and `git diff --check`. These passed. Optional historical inputs are absent.
- Executed the 46 code snippets from the generated reference through the installed candidate and a local HTTP fixture. Two additional calls exercised Template recipe plus client_token and Snapshot retention of 3600 seconds. Validated 92 bound signatures and 95 documented result paths or methods. The 45 data and helper entries also have explicit input and output sections. The pagination helper lists its two optional inputs and per-page result. The four existing sync/async paging checks passed. Checked 76 installed signatures across those entries, including sync/async differences. All 46 Python blocks and 45 output blocks in that guide match the previous revision byte for byte. Preserved the 726 parameter/structure table rows and 48 pre-existing example outputs in the five other guides.
- Compared the 20 resource methods plus the constructor in the migration table with both the preview and December SDKs. The table’s two copies match. The supplied spec requires templateId, name, teamId, status and resourceTags on PublicTemplate and state inside status. Build and runtime configuration may be omitted.
- Exercised the published polling example against running, resuming, terminated, 404, 403 and 503. Syntax-checked 111 Python examples and two shell snippets across the public guides and entry points. The existing template parameter and sandbox state suites passed all 12 tests against the installed wheel.

No new cloud calls were made for these editorial changes. Existing cloud observations retain their original service, region and SDK scope.
