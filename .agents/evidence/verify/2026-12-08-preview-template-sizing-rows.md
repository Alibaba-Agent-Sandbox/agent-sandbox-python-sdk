# Preview template size documentation checks

The comparison used `main` at `553fab1` and Python 3.12.15 with the locked dependencies. The [preview reference](../../../docs/preview-methods.md#sandboxcreate), the two quickstarts and the example instructions were reviewed from the caller's perspective.

| Check | Result |
| --- | --- |
| Input table rendering | Parsed the Markdown with table support. `Sandbox.create`, `Template.create` and `Template.update` each have one input table. In both template methods the optional `runtime_config["cpu"]` and `runtime_config["memory_size"]` rows immediately follow their parent. In sandbox creation the ID and name selectors each describe the inherited size. |
| Installed signatures and local request construction | Checked the sync and async preview interfaces. Template creation and updates preserved CPU and memory independently and together, including `4.0` CPUs and `8192` MB. Local input validation also exercised zero, fractional CPUs, the positive int32 memory boundaries and invalid `None` values. Neither sandbox signature accepts a size keyword. |
| Layer handling | Checked omission, `None`, an empty dictionary and dictionaries containing either size field. An initial probe expected the entire native runtime block to be absent on a valid Layer request. That block also carries the build image. The corrected check confirmed both valid forms omit the size keys and that user-supplied runtime dictionaries are rejected. |
| Existing examples | Compared all 203 fenced Python and output blocks in the reference to the base revision. All were byte-identical and the 103 Python snippets compiled. |
| Repository checks | `python scripts/check_docs.py`, `python scripts/generate_control_sdk.py --check` and `git diff --check` passed. The public checkout uses the compiled contracts. Optional historical research generators were skipped. |
| Package and regression | Ran `uv sync --locked --group dev`, built with `uv build --wheel` and reinstalled the wheel with `--no-deps`. Its package description matches the updated Chinese README. Running `python -I -m pytest -q --disable-warnings` against the test directory from outside the checkout passed all 490 tests (201 warnings). |

The input checks exercised local SDK handling. This documentation edit made no cloud calls and created no service resources.
