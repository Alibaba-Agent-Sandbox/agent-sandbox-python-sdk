# Preview Sandbox control and Team credentials

Issue #5 tracks acceptance by public method. The preview branch has 40 native POP controls and seven Team-key Sandbox controls. The remaining L4 method and five target Template controls raise before network I/O. The target branch has 53 POP controls and no automatic management-key path. Public field names come from the supplied target operation. Both distributions use the same pinned E2B data objects.

Preview validates the chosen input subset before resolving any Team key. A manually supplied key is bound to the configured Team by the caller. With RAM credentials the SDK lists only that Team, verifies the single active unexpired candidate by ID and Team, and requires full plaintext. Only explicit create-if-missing authorizes creating a long-lived key. A single client never replays uncertain key creation and remembers the ID of the key it created. Separate clients have no server-side create-once guarantee. HTTP authentication errors do not switch identity. A sandbox response supplies its instance credential. API keys and POP credentials stay on their respective control origins.

The current returned detail/page types preserve service states and omit target-only fields. Preview timeout/network updates and pause return an empty operation result. POP target results retain their documented shapes. A current key-created instance cannot be resumed, updated or paused by the target POP controls. The target supports authorized lookup and deletion, and L4 if the recorded network configuration qualifies.

The supplied gateway report describes four current detail states, five current list states, and nine POP states. Rely on the service for expiration, FC projection and readiness decisions. The SDK passes through successful state strings and actual HTTP errors. The native `is_running()` uses the independently authenticated envd health endpoint.

The per-method verification record distinguishes real resources, empty results, cloud errors, local HTTP and pure local helpers. Its known cloud failures remain open in Issue #5.
