# Preview README quickstart verification

## Run in Hangzhou

On 2026-12-04 the verification harness extracted the Python and text blocks directly from each README and compared them byte for byte. It ran the Python block from outside the checkout with an installed `0.0.1rc0` wheel on CPython 3.12.13. For setup, RAM retrieved an existing Team and its unique active, readable key. The sample received only the Team ID and matching key. Each run used a separate short-lived sandbox.

| Finished (UTC) | Template input passed to the README | Command result | Independent cleanup check |
| --- | --- | --- | --- |
| 07:55:56 | `SANDBOX_TEMPLATE_ID` unset, so `template_id="base"` | `CommandResult`, exit code `0`, stderr `''` | A fresh client queried the returned instance ID and received HTTP 404. |
| 07:58:33 | `SANDBOX_TEMPLATE_ID` set to the existing base template's catalog ID, distinct from the alias | `CommandResult`, exit code `0`, stderr `''` | A fresh client queried the returned instance ID and received HTTP 404. |

In both runs, the SDK wrote `/tmp/hello.py` in the sandbox. The value of `result.stdout` and the captured output of the README program matched byte for byte. Python displayed both values as follows.

```python
'Hello from the sandbox!\n'
```

The console procedure for creating a new template was checked against the official Chinese and English instructions. The live runs used an existing template and did not exercise interactive template creation. [Chinese guide](https://help.aliyun.com/zh/agent-sandbox/console-management-custom-templates) · [English guide](https://help.aliyun.com/en/agent-sandbox/console-management-custom-templates)

## Package and documentation

- The alias run used a wheel built before merging the separate license change. SHA-256 was `a2351f243c1797cce718c4c99bababe029efffea2d5af90fbc884256c9c3bf19`. The explicit-ID run used the wheel built on `5413939d736152664f8dd13e04a4b24f5f294303` with the new homepage. SHA-256 was `c6a19ad67e519a6bfb41e0b44895ba9e2ffdcf8dc0e63c21601dbe4c07f42322`. Both wheels had the same 20 SDK package entries, each identical in content.
- `uv build` built the wheel from the sdist. The final sdist SHA-256 was `d25b4a4733544faaa9db4e58a68fa24b3605a4ab789d0bf68a5bb696704ff45b`. The wheel METADATA and the sdist PKG-INFO descriptions matched the Chinese README byte for byte. The sdist English README matched its source. Both distributions declared Apache-2.0.
- `uv sync --locked --group dev` prepared separate environments. After replacing the editable install with the final wheel, `python -I -m pytest -p no:cacheprovider -q` from outside the checkout passed 296 local tests on each of Python 3.10.20 and 3.12.13. The latter reported 164 upstream signing-library warnings.
- Two independent reviewers first checked the preview's actual control and data methods and which user task belongs on the first page. On the revised READMEs they checked the console route, credential scope, Python literals, command output and cleanup. The review added the template submission step and the command to run the saved example. `python scripts/check_docs.py` and `git diff --check` passed. Optional upstream regeneration requires research inputs outside the public checkout.
