# Default sandbox size and physical template names

Design review on top of `114f314` in [draft PR 77](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/pull/77).

## Sources

The supplied December OpenAPI (SHA-256 `975a5c6fc57a4cb2681defcb11b06ea3768c1d6189b1ac3184aa0f51dd9cd170`) requires a nonempty name for ordinary templates and describes Team-scoped uniqueness. The published console guide permits letters, digits, hyphens and underscores in names of 1–36 characters, starting with a letter or digit. The current preview adapter forwards the provided name. The December sandbox-create request has template ID and template name selectors and no CPU or memory properties. Routing via a real template ID and attaching a default marker are features of the proposal. [Alibaba Cloud console naming rules](https://help.aliyun.com/zh/agent-sandbox/console-management-custom-templates)

## Checks

| Check | Result |
| --- | --- |
| Startup examples | An independent Python extraction compiled all five Python blocks. AST checks found synchronous calls with the same template ID, one omitting both size arguments and one specifying 4/8192, and an asynchronous call using the public name. Each example that creates a sandbox releases it in a `finally` block. |
| Names and default | Compared the four names and the IDs in the design table against the union of the requested and built-in sizes. A 4/8192 default produced three physical names and a single default marker. A 1.0 vCPU input produced the same names as 1. |
| Parsing and length | A separate encoder and right-to-left parser round-tripped 147 combinations, including mixed case, embedded numbers, underscores and input names ending in `_d`. With 1/2048 as default and the three built-in sizes, a public name of length 23 yielded a longest physical name of 36 characters. At length 24 it yielded 37. With 8/16384 as the default the corresponding public lengths were 22 and 23. |
| Review | Two independent reviews checked the original request, naming rules and ID resolution, then rechecked the edited proposal. They identified public/physical name collisions, the need to validate the public name even with a valid prefix, and the risk of selecting a physical name without checking membership. The draft specifies scoped lookup and uses the original IDs for writes and recovery. |

`python scripts/check_docs.py` passed for 93 Markdown files and 446 local links or anchors. Optional regeneration from the historical research pack was skipped. `python scripts/generate_control_sdk.py --check` verified 46 control operations and 18 resource classes. The existing SQLite recovery experiment and `git diff --check` also passed.

These checks exercised the examples and naming rules locally. The multi-size API, cloud name reservations and sandbox selection by size still require implementation and real-service tests.
