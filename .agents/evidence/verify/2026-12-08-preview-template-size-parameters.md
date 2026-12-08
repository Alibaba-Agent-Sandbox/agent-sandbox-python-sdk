# Preview template sizing and sandbox pause settings

Documentation baseline `9541560e668813b0e6f5f82de450bbd04623ce37`. Checked with Python 3.13.

| Check | Result |
| --- | --- |
| Public arguments | Parsed the ten sync and async method declarations for Template create/update and Sandbox create/pause/connect. Both Template methods accept `runtime_config`. Neither Sandbox create method has a `cpu`, `memory_size` or `profiles` argument. |
| Field ownership and constraints | Compared the checked-in projection with its original OpenAPI and verified the source SHA-256. Template CPU is a whole number of at least 1. Memory is a positive int32 in MB. The two runtime fields are optional on ordinary template creation. The shared request defines the expiry default as `kill`, automatic resume as false, and pause/connect memory as true. |
| Preview behavior | Read `_preview_templates._write_body`, `_preview_control._create_body` and `_preview_control._request`. Preview creates one template, forwards explicitly set size fields, rejects null in template updates, requires `pause` for automatic wake-up, and rejects filesystem-only pause and reconnect. |
| Published examples | Compared every Python and text fence in the guide with the baseline. All 103 Python snippets and all 100 text blocks are identical, and all Python snippets compile, allowing top-level await. |
| Repository commands | `python scripts/check_docs.py`, `python scripts/generate_control_sdk.py --check` and `git diff --check` passed. The generator covered 46 control operations and 18 sync/async resource classes. The optional historical research pack was absent. |

This documentation change made no cloud calls and did not exercise multi-size behavior. The existing sync and async cloud runs cover ordinary templates with 2 vCPUs, a memory update from 2048 to 3072 MB, and manual pause and reconnect of a second-generation sandbox. [Recorded cloud results](2026-12-07-gen2-preview-templates.md)
