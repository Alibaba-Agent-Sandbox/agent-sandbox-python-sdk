# Public documentation and installation on main

Reviewed against base `b04fa4c` on 2026-12-02. The public repository was accessible anonymously. Its license metadata was empty and its license endpoint returned 404. The PyPI lookup for `agent-sandbox-python-sdk` returned 404. The README therefore documents a source install. Project licensing remains for the rights holder to confirm.

| Check | Observed result |
| --- | --- |
| Source install | An anonymous clone of `main` with the proposed README and package metadata installed via `python -m pip install .` in a fresh CPython 3.12.13 virtual environment. `pip check` succeeded. Importing `agent_sandbox_sdk` printed `0.0.1rc0`. |
| Installed README example on the real service | Ran the Python block from the front page using the existing RAM credential chain and the Hangzhou endpoint. `Team.list(page_size=10).next_items()` returned a nonempty page. The count and displayed names matched the returned models. Tenant identifiers, output and credentials were not recorded. This was a read-only query. |
| Wheel and metadata | `uv build --wheel` succeeded. The wheel description matched the Chinese README. All three project URLs identified the repository, branch guide and issue tracker. The 20 runtime and type files in `agent_sandbox_sdk/` matched the prior branch wheel byte for byte. Rebuilt wheel SHA-256: `c24f9667f026fe36e4b1f4dea5b0474d7e3e55b8bcefab39e963a87702774bcc`. |
| Installed-wheel regression suite | `uv sync --locked --group dev` dependencies, `uv pip install --no-deps --reinstall` of this wheel, and isolated `python -I -m pytest -q` from outside the checkout: 281 local tests passed on Python 3.12. Upstream deprecation and workspace test-cache warnings were reported. |
| Documentation | The two languages have identical executable examples and matching branch link targets. Python examples parse and the repository documentation/link checker passes in the public source tree. The generator comparisons require the separate research inputs. |
| Community resources | The supplied 436 × 434 JPEG decoded to the same invitation as the text link. The invitation opened a DingTalk landing page. |

The first review examined the new-reader journey, licensing and contributor workflow independently. Cross-review checked permissions against native metadata, data binding against the branch exports, callbacks against E2B 2.51.0 and certificate updates against the replacement semantics. A duplicate certificate example that omitted the certificate name was replaced with a link to the complete example.

The Team read is the extent of the new cloud verification. Real SDK acceptance for other operations remains tracked in [issue 5](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/5). No wheel was published by this change.
