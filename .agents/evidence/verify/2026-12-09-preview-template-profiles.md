# Preview multi-size template implementation and acceptance

## Installed wheel

Parent commit `37c94fca2851e31a2352bf0911d2d85753dbf1a4`. A clean tracked-source snapshot produced `agent_sandbox_python_sdk-0.0.1rc0-py3-none-any.whl`, SHA-256 `0a19636011d266cd0b5ab12faf110e2233ca548054ff76c1130c710c970b549b`. The same wheel was installed into locked environments under Python 3.10.20 and 3.12.15. Pytest was run from outside the checkout using `python -I -m pytest -q /path/to/tests`. Each interpreter passed 509 cases. The two opt-in cloud cases were skipped there and run independently against Hangzhou with the 3.12 wheel. The Python 3.12 dependency emitted a datetime deprecation warning.

`uv lock --check`, `python scripts/generate_control_sdk.py --check`, `python scripts/check_docs.py` and `git diff --check` passed. The wheel contains no Tablestore adapter, external profile registry or resolver/operation exports. The comparative check found 37 control operations, 74 Python signatures and 170 top-level API fields across the Python and Go SDKs.

## SDK and service checks

[Sanitized per-method results](2026-12-09-preview-template-profiles.json) contain the observed types, IDs replaced consistently within each call sequence, selected fields, and return codes. Each hosted sequence used an existing authorized Team and Team key in Hangzhou. A second client checked the instance allocation (4 vCPUs, 8192 MiB) and ran `printf ready` (stdout `ready`, exit 0). The tests updated Internet access, read it back by each physical template ID, released the instance and verified its absence. They deleted the templates and confirmed each original ID returned `404 TemplateNotFound`.

A Python application additionally created one fixed-size template and instance. An external Go module found that instance using the fixed template ID. With the Team key and without RAM credentials, separate Python and Go processes listed and reconnected to the same instance and read a file containing `same-instance`. Python updated its timeout. A template-filtered page in each process reported missing credentials. The instance and template each returned 404 after cleanup. An earlier Go candidate returned the service's template name for a fixed-template match; the original probe passed after the ID projection was corrected.

A second Team-key-only probe used a newly created ready fixed template. With RAM credentials removed and instance-metadata credential lookup disabled, Python and Go each created and read a Sandbox by that physical ID. Python also tried selecting a size and resolving a name, both of which required the missing credentials. Each instance and the temporary template returned 404 after cleanup. An initial direct-ID probe against an existing catalog template received an HTTP 400 from Sandbox creation. That response did not establish a successful launch for that catalog template.

## Failure handling and review

Two rounds of independent review compared both clients, the regional contract, and the public guides. Focused regressions covered write ordering/concurrency, a failed or uncertain creation receipt, cleanup denied with 403, refusal before any write, name reuse, missing sizes during deletion, and cancellation. In a controlled transport failure after the service accepted an attached size, only the acknowledged non-default IDs received cleanup requests; the unconfirmed ID was not guessed and the default was retained. Error types, source IDs in filtered pages and the missing-size deletion behavior were checked in both languages.

The normal hosted sequences exercised the seven changed methods. The tests for missing or conflicting receipts and denied cleanup used controlled responses. Other account features such as inbound private endpoints were outside this run.

## Hosted build failure and visibility

The synchronous and asynchronous hosted suites each independently created four sizes and verified their four accepted IDs. Reproduce with `SDK_LIVE_TEMPLATE_PROFILES=1 python -I -m pytest -q -s /path/to/tests/live/test_template_profiles_service.py` and the test Team, regional endpoint and image in the test instructions.

An additional real create accepted 2/4096, 1/300, 4/8192 and 8/16384. A later `Template.get_info` showed `error` for 1/300 and `ready` for the other three. The SDK retained all original IDs. `Template.delete` succeeded once the members were visible, and independent checks confirmed all four were absent. In an earlier immediate-delete attempt, the service list exposed only one of the newly submitted templates and the SDK reported an incomplete operation. That diagnostic's first cleanup also used the incomplete listing. A subsequent full Team scan keyed by its original unique marker and names found and removed the remaining three templates and confirmed that no matching resource remained.
