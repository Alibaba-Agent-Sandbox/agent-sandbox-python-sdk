# SDK contract tooling

`python scripts/check_docs.py` checks maintained navigation and tooling. In the full design workspace it additionally checks historical reproducibility, the independently maintained third design, and the generated Python resource/model definitions.

`python scripts/generate_control_sdk.py --check` compares the checked-in runtime files with the revised design, native metadata and supplied target OpenAPI. Without `--check` it regenerates the control sources. The inputs are `design/Python-SDK统一E2B风格设计.md`, `.agents/research/2026-11-30-pop-e2b/sources/sandbox-api.json` and `.agents/research/2026-11-30-preview-api/sources/openapi.json`. The generator selects the SDK resources documented in [the contract scope](../specs/README.md) from the original design. The design workspace retains these original materials. A clean runtime checkout needs none of them to build or to execute its tests.

`python scripts/check_e2b_style_design.py --check` checks the 53 operations and their 214 root parameters against the original APIs, retained E2B data signatures against the pinned reference, and the envd wire inventory. Historical proposal renderers and archived source evidence remain in the design workspace.
