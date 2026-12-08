# Python preview multi-size templates using existing Sandbox services

## Hosted run

Hangzhou, 2026-12-08, existing Team key and RAM, no profile store. A unique business tag separated the resources created in this run. Only resources created by this test were modified. Python and Go used independent clients. These observations apply to the named source/build of the step; this was not a package publication.

| Call | Observed result |
| --- | --- |
| Python `Template.create` with 1 CPU, 2048 MB | Nonempty default ID. Independent Sandbox POP returned four distinct physical IDs. Their CPU/MB pairs were `[(1,2048),(2,4096),(4,8192),(8,16384)]`. All reached `ready`. One SDK list item; the application tag survived on all four. |
| Go `Template.GetInfo`, `ResolveID`, `Sandbox.Create` | Four members, one matching 4/8192 ID, one new instance. Its creation result contained the default template ID. |
| Python `Sandbox.connect`, Go `Sandbox.Connect/GetInfo`, envd file read/write | Same instance. The template was configured with 4 CPU and 8192 MB. The independent terminated-instance lookup returned `cpu=4`, raw `extra_fields["memoryMB"]=8192` (MiB), and `memory_size is UNSET` because the value does not convert exactly to integer MB. The first Go run exposed the physical alias on reconnect. With the default RAM chain fixed, Go binary `4538cb6f` returned the default ID and read back the bytes written by Python. Python async readback also matched. |
| Go `Template.Update` | Four independent native reads showed internet access set to false. |
| Python `Template.delete` interrupted, then fresh reads | One real physical deletion completed. The next write was deliberately refused by the test transport before submission. The error listed `[pending,done,failed,pending]`. The deleted ID returned 404. The default ID returned `incomplete` and four planned entries with `[done,missing,done,done]`. Three physical members remained. An initial evidence counter tested the truthiness of the missing sentinel and miscounted this row; the explicit sentinel check and independent native reads agreed. |
| Filtered instance lists | Initially the implementation scanned historical pages for 146.4 s in one traversal. The revised Python call with terminated state and a page size of 20 sent one actual instance-page request, returned the matching owned instance and a next cursor in 1.60 s. Go returned that same instance and a next cursor in 1.34 s. The original traversal used different filters. These times are observations, not a comparative benchmark. |
| Go `Template.Delete` after partial deletion | The default ID still resolved the surviving members. The call completed. Native Get returned 404 for **each of the four original IDs** and no template with the unique ownership tag remained. The instance was independently confirmed 404. |

Python directory digest at initial creation: `fe888132cf434ecafa126a1b1f235f1df42331e63d4d8dfb3e996ad00bbce3d8`. At the partial deletion and one-page check: `88833326fda78d6494057ba5f2effdb3cf977f703209f5f776216122202bf033`. Go binary at final termination-page lookup and cleanup: `eb70623f97117819810730aa5877c30f710458034fc19a0cf8dee804d4b9a7f0`. Source changes after these steps are covered separately by the installed-artifact and regression checks. No Tablestore service or table was provisioned; no Team key was created or rotated.

## Adversarial review

The first round traced the database requirement from the examples through the clients and compared it with the service's template IDs, names, tags and pagination. The second round challenged identity on reconnect, old IDs, nondefault sizing, tag-filter visibility, names reused after deletion, read error classification, and actual page consumption. Read-only validation and per-ID checks precede batch writes. Partial writes are observable, with no cross-template transaction or history on an already-deleted ID.

## Installed Python wheel on the real service

The opt-in repository test `tests/live/test_template_profiles_service.py` ran on Python 3.12 from the installed `0.0.1rc0` wheel (SHA-256 `65fd0d0a85e0da1c3f709d4b9662662a3a945c58942dadd47102773cd3b05ae1`) outside the checkout. It passed in 24.03 s. Two ordinary clients, an existing Team/key and the Sandbox APIs were used. The run covered four physical sizes, one public template, readiness, selecting the 4-CPU size, starting and reconnecting to the same instance, `printf ready`, filtered listing, updating all four physical configurations, releasing the instance and deleting the templates. Independent checks got 404 for the original IDs. The wheel was exercised before the final guard for attempts to modify a newly tagged template through the old opt-in client. That guard concerns a different client configuration.

## Installed artifact and documentation checks

- Final wheel SHA-256 `62056956b601f2d77a6644ea8826b98467134ab5e9adadd61df6883f8341c4f3`. The isolated Python 3.10.20 and 3.12.15 environments were prepared with the locked dev and optional legacy-adapter dependencies. After installing the wheel, `python -I -m pytest -q tests` from outside the source checkout returned **563 passed, 1 skipped** on each interpreter. The skip was the explicitly enabled hosted test.
- The same final wheel then ran the opt-in hosted test from Python 3.12, **1 passed** in 24.01 s with its original per-resource assertions and cleanup. This tests the native Sandbox path. The separately configured historical Tablestore adapter was not connected to a real table in this change.
- `python scripts/check_docs.py` passed on 110 Markdown files and 530 links or anchors, including the control generator check. The historical research-source regeneration was skipped because the separate research checkout was absent.
- All 30 methods in the design table have matching headings, distinct diagrams and working anchors. Mermaid CLI 11.12.0 rendered every graph with Chromium. The offline HTML was opened at 1280 and 390 CSS pixels; all 30 images decoded and all 30 method links had matching destinations, with no page-wide horizontal overflow.
- A deterministic mixed-mode regression first reproduced one unintended physical update or deletion. The fixed sync and async clients reject both operations before writing, using the already-read template response. Similar-looking cloud names and unrelated malformed markers were checked separately.
