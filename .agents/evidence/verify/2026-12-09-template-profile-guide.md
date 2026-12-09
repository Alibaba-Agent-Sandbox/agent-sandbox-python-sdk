# Verification of the template guide

The candidate changes documentation. The Python runtime matches `8102a8b3229007062f5d411dd2ca435b09b03ab2`. A wheel rebuilt from the tracked source had SHA-256 `0a19636011d266cd0b5ab12faf110e2233ca548054ff76c1130c710c970b549b`.

## Installed SDK

Python 3.12.15 ran the tests outside the checkout using `python -I -m pytest -q /path/to/tests`. 509 passed and the two opt-in cloud cases were skipped. The focused lifecycle and sizing suites passed 65 cases. The dependency emitted a datetime deprecation warning.

A separate local transport exercise ran these calls on both synchronous and asynchronous clients.

| Input | Observed result |
| --- | --- |
| Default 1/2048, file adds 4/12288 and repeats 2/4096 | Five distinct sizes. Each returned an ID. No template detail request during creation. |
| Remove the file, start with 4/12288 | One instance creation using that size. The handle contained the new instance ID and the default template ID. |
| Delete by a non-default size ID | Five deletes, with the default last. |
| Delete an unmarked template whose name looks like a generated size | One detail read and one delete for the exact ID. The other template remained. |
| First detail read returns 403 or 404 | Original error code and request ID. Zero deletes. |
| Instance creation returns 409 or a contradictory successful receipt | The 409 retained the service error and request ID. The contradictory receipt raised `CloudResponseContractError` carrying the instance ID. One create in both cases. |

## Documentation

`python scripts/check_docs.py`, `python scripts/generate_control_sdk.py --check` and `git diff --check` passed. Independent Python and Go reviewers checked the guide against both implementations. A separate reader compared the seven diagrams with the shared design and opened the offline copy at desktop and phone widths.

The transport exercise controlled the responses. [Separate hosted-service results](2026-12-09-preview-template-profiles.md) cover the seven multi-size methods in Hangzhou.
