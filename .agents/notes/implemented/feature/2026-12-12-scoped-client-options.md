# Preview client defaults and per-call options

Issue [#139](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/139) covers configuration of signed POP, the Team-key gateway, instance metrics and bound envd operations.

## Decision

[Shared design and authorization rules](../../../design/Preview请求配置与Team授权.md).

Bind the resource classes and lazy paginators to a derived client. Bind an instance view to the previous verified instance receipt. This preserves the selected credentials, captured filters and request timeouts across pages and concurrent calls. Changing to a new region requires an explicit identity for that region. Supply RAM to sign POP operations or bind the new Team Key and Team ID to use that region’s compatible gateway. A custom gateway requires an explicit address. Changing identity or authority drops origin-bound application headers, cookies and custom HTTP transports. Bound instance metrics can reuse the Team recorded by the control service to read an existing Key with the current RAM identity, while lookup by ID alone still requires a Key. A view explicitly selecting only a Team key cannot sign a POP operation with the parent identity or environment credential chain. A bound instance accepts only the same control authorities and Team.

Use server-guided retries on GET and Connect when HTTP 429 includes a valid retry delay within the caller’s deadline. An explicit retry count controls the total retries of an individual template read. Existing multi-size read recovery applies when callers omit retries. Debug logging records method, host and response status. A disabled proxy bypasses environment proxies across signed HTTP, gateway HTTP, metrics, envd files and RPC.

## Local recipe and runtime helpers

Expose the nine image names and nine ordinary RUN builders that fixed E2B 2.51.0 reduces to an image or an ordered shell step. Reuse its RUN builders and JSON/Dockerfile renderers. Validate both renderings against upstream and independently inspect the signed CreateTemplate request. The local Git init path uses an explicit option boundary for directory names beginning with a hyphen. Snapshot and physical catalog operations use the Team-key gateway only on the routes the service exposes. The public readiness command factories and the file-signature generator follow their fixed E2B implementation. `Secret.fill` creates a local placeholder, and `Secret.iam_token` builds a nested `Sandbox.create(..., iam=...)` value. Neither operation creates or renews a cloud key.

## Regional fields and response handling

Project the production quota allocation and used CPU separately. The allocation is an `int32` number of cores. Usage is a `double` and can be fractional. Project the optional fields for volume creation and updates directly from their respective request definitions. An omitted nested field stays absent on the wire, and the service can report the details of an incomplete volume configuration.

The control error and metric HTTP error paths preserve the failing request’s ID and repeated public response headers. The local HTTP tests use distinct IDs for successive failures, actual signed queries and Team-key requests, and two separate origins. The paired guide checks enumerate the public resource methods, including the physical catalog pages, and compare their input and response tables across languages.

The Hangzhou Team-key gateway accepted omitted, zero and negative physical catalog limits on separate read-only requests. The SDK preserves these inputs. Single-request Layer creation can omit Team ID under the production POP contract, and the resulting receipt exposes only the template ID actually returned. Explicit registry instance strings are passed unchanged. The production create operation requires the source enterprise registry ID when `registryType` is `acree` and requires `enabled` when a copy or envd injection action is supplied. Its update operation accepts partial actions.

For an ordinary template write, the regional contract accepts CPU as a number in the float32 range and memory/disk as int32 values. A signed HTTP regression exercises fractional CPU, the integer 16777217, zero memory and negative disk. The cross-resource multi-size operation still validates positive whole CPU and positive memory before building the member list.

The compatible gateway decides whether auto-resume may be used on its own or together with a kill action. The client sends both independent options and preserves the service error and request ID. An explicit memory-preserving pause still conflicts with a filesystem-only pause because they require different values of the same wire field.
