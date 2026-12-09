# Preview template selection design review

Result: PASS (local document and contract checks)

Reviewed the proposal against Python main `37c94fca2851e31a2352bf0911d2d85753dbf1a4` and Go main `a649dab4032930fe3daf8511bd4165a24c2a7ea5`.

- Parsed the two supplied OpenAPI files and the fixed Sandbox POP catalog with Python. They contain 13, 57 and 45 operations respectively. None defines an operation that resolves a template member ID and optional size to another member ID.
- Compared the Python and Go template selection and request paths. A Team key used directly with a known ID and no size may launch without template read access. A name, size selection or template-filtered instance page needs its applicable template reads. An instance update, pause or deletion has no template lookup.
- Checked the seven method headings and seven flowcharts, removal of unrelated method listings, and consistency with the Go design. `python scripts/check_docs.py` and `git diff --check` passed.
- Cross-checked existing regional results for [update](2026-12-07-preview-methods/control.json), [pause](2026-12-07-gen2-preview-templates.md) and [kill](2026-12-07-control-receipts-and-method-returns.md). None returned a template ID. The limited-permission creation path was checked in source. No fresh restricted-identity cloud call was made.

This local design review changes no SDK code. It establishes no package release or new cloud test result.
