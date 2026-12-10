# Control receipt values and method return verification

Base commit `721768eff14dbbe2c4c6d92a38dcecd097c2f792`. [Issue 60](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/60).

## Installed package

Built `agent_sandbox_python_sdk-0.0.1-py3-none-any.whl` from the changed source with Git file modes. SHA-256 `af561c68cb23eb250778e8c58fcad05602dd3ba45eac6a4986819ae5752d81d1`. Installed it with the repository's locked dependencies on Python 3.12.13, then ran `python -I -m pytest -q /path/to/repository/tests` outside the repository. **351 passed**. The full local suite includes transport fixtures. Its pass count measures the installed package.

Compared the 46 operations with the user-supplied December OpenAPI. Positive and negative installed-package checks cover optional pages, empty strings, conflicting or missing IDs, and rejection of a missing required body ID even when a header ID exists. Ran the control generator and the method-reference generator in check mode.

## Real service

A real RAM-authenticated Hangzhou Team.list read returned HTTP 400 InvalidVersion. Required success fields on this branch describe the supplied contract and installed parser. This run has no successful regional response for the December API.

## Method documentation

Compared the generated tables against the supplied OpenAPI and runtime models independently of the renderer: all 996 method-specific business field paths match. Checked the two local recipe examples against real Python output. The migration guide renders as one table with two columns and 47 unique entries. Verified that its content matches the corresponding 0.0.1 distribution branch guide byte for byte.

Repository checks include `python scripts/check_docs.py` and `git diff --check`. The PR checks build and install the wheel on Python 3.10 and 3.12.
