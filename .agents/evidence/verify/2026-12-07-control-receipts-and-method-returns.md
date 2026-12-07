# Control receipt values and method return verification

Base commit `2687df2a1b93627e1473a8e2edc5fde641213dc8`. [Issue 60](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/60).

## Installed package

Built `agent_sandbox_python_sdk-0.0.1-py3-none-any.whl` from the changed source with Git file modes. SHA-256 `c2c91154ead68cb968fb99ab25d59670d8227cffdaf816ace8aff267ab1a5f6c`. Installed it with the repository's locked dependencies on Python 3.12.13, then ran `python -I -m pytest -q /path/to/repository/tests` outside the repository. **194 passed**. The full local suite includes transport fixtures. Its pass count measures the installed package.

Two new regressions exercise WarmPool.create, AsyncWarmPool.get_info, TemplateCache.delete and required Sandbox.kill response fields. Before the fix the optional-result test read three UNSET values. The required-body check already passed. Reviewed all 46 operation responses independently. Compared the 105 changed fields with the generator’s response roots. Original business fields, including nested error messages, are unchanged. Verified generated sources using the original reference pack.

## Real service

The receipt backport on this distribution branch was tested with the installed package and existing service contracts. No new positive cloud return is claimed for this distribution. The December comparison references the candidate contract. The candidate’s real Hangzhou Team.list read returned 400 InvalidVersion.

## Method documentation

Verified that the two copies of the upgrade guide are identical and render as one two-column table with 47 unique entries. It distinguishes an absent dictionary key from an attribute that reads None and optional preview strings from required candidate strings.

Repository checks include `python scripts/check_docs.py` and `git diff --check`. The PR checks build and install the wheel on Python 3.10 and 3.12.
