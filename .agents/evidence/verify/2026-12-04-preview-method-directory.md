# Preview method directory verification

Source base `6afa95aca7795403df6392fc3550a465f6c0d0ba`. The scoped change in [the method reference](../../../docs/preview-methods.md#按任务查找方法) replaces its opening table.

| Check | Observed result |
| --- | --- |
| Method links and section text | Resolved every method link to its actual heading, checked receiver and method spelling, and compared the set with all 93 method sections. Counts were 40 cloud methods, 6 restricted controls, 25 instance methods and 22 object or local helpers. No duplicate or missing destination. Content from the control calling conventions through the last result example was byte-identical to the source base. |
| Python package | Built with `uv build --wheel` and installed with `uv pip install --no-deps --reinstall` into a locked Python 3.12.15 environment. The installed client and type stubs exposed 46 control methods on each of the sync and async resource families. There were no standalone custom-domain, metrics, usage, resource-group or tag-management entries. |
| Local tests | From outside the checkout, `python -I -m pytest -p no:cacheprovider -q <tests>` passed 296 tests. |
| Documentation | `python scripts/check_docs.py` and `git diff --check` passed. Optional comparison with the historical research pack is skipped in this standalone checkout. |

Independent reviews checked the index against the generated resources and each method destination, including deferred list errors, sync event polling, async stream closure and local template recipes. This documentation change required no cloud operations.
