"""Verify a control-only installation before any optional integration tests."""
import importlib.util
import sys
from importlib import metadata

for module in ("e2b", "agent_sandbox_e2b", "pyqwest", "connectrpc"):
    if importlib.util.find_spec(module) is not None:
        raise RuntimeError(f"expected a clean host installation without {module}")

import agent_sandbox_sdk as sdk

assert "e2b" not in sys.modules
assert not {"EntryInfo", "WriteInfo", "VolumeConnectionConfig", "get_signature"} & set(vars(sdk))
assert not any(
    str(path).endswith(("/_data.py", "/_git.py", "/_file_info.py"))
    for path in metadata.files("agent-sandbox-python-sdk")
)
client = sdk.AgentSandbox(endpoint="sandbox.example.test")
for resource in (client.Sandbox, client.AsyncSandbox):
    assert not {"files", "commands", "git", "pty", "is_running", "get_mcp_token"} & set(dir(resource))
print("Control-only SDK imported with no E2B implementation installed.")
