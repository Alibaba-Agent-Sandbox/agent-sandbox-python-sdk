"""Exercise a disposable 0.0.1 POP sandbox and its native envd data plane.

Use a Team and template permitted for testing. The default exercises data
methods directly on the created and reconnected handles. For a custom route,
supply its verified envd version and origin together. Each run creates one instance.
No API keys, envd tokens, signed URLs or customer identifiers are logged.
"""
import argparse
import asyncio
import inspect
import json
import sys
from uuid import uuid4

from agent_sandbox_sdk import AgentSandbox, CloudApiError, UNSET


async def resolve(value):
    return await value if inspect.isawaitable(value) else value


async def find_created(resource, team, marker):
    """Reconcile a possibly committed create without submitting it again."""
    for delay in (0, 1, 2, 4, 8):
        await asyncio.sleep(delay)
        pages = resource.list(team_id=team, max_results=100)
        found = []
        while pages.has_next:
            batch = await resolve(pages.next_items())
            found.extend(row.sandbox_id for row in batch if row.team_id == team
                         and row.state != "terminated" and isinstance(row.metadata, dict)
                         and row.metadata.get("sdk_test") == marker)
        if len(found) == 1:
            return found[0]
        if found:
            raise RuntimeError("multiple instances matched the test metadata")
    raise RuntimeError("unable to confirm whether a sandbox was created")


async def confirm_deleted(resource, team, sandbox_id):
    for delay in (0, 1, 2, 4, 8, 10):
        await asyncio.sleep(delay)
        try:
            row = await resolve(resource.get_info(sandbox_id, team_id=team))
        except CloudApiError as exc:
            if exc.status_code == 404 and exc.code in {"SandboxNotFound", "NotFound.Sandbox", "SandboxExpired"}:
                return {"http": 404, "code": exc.code}
            raise
        if row.sandbox_id == sandbox_id and row.team_id == team and row.state == "terminated":
            return {"http": row.api_metadata.status_code, "state": row.state}
    raise RuntimeError("sandbox deletion could not be verified")


async def main(args):
    if not __debug__:
        raise ValueError("run without Python optimization")
    if bool(args.envd_version) != bool(args.envd_origin):
        raise ValueError("--envd-version and --envd-origin must be supplied together")
    client = AgentSandbox(endpoint=args.endpoint, request_timeout=30)
    resource = client.Sandbox if args.mode == "sync" else client.AsyncSandbox

    def data_handle(sandbox):
        if not args.envd_origin:
            return sandbox
        origin = args.envd_origin.format(sandbox_id=sandbox.sandbox_id)
        return resource(connection=sandbox.result, envd_version=args.envd_version, envd_url=origin)

    marker = uuid4().hex
    # Confirm the target has the requested revision and permits reads before a write.
    await resolve(resource.list(team_id=args.team_id, max_results=1).next_items())
    owned = None
    reconcile = False
    try:
        reconcile = True
        try:
            sb = await resolve(resource.create(team_id=args.team_id, template_id=args.template_id,
                                               client_token=str(uuid4()), timeout=240,
                                               metadata={"sdk_test": marker},
                                               network={"allow_public_traffic": False}))
        except CloudApiError as error:
            # An in-progress or unknown idempotency outcome can also be a 4xx.
            if (error.status_code in (400, 401, 403) and
                    error.code in {"InvalidParameter", "InvalidVersion", "Unauthorized", "Forbidden"}):
                reconcile = False
            raise
        info = await resolve(sb.get_info())
        assert info.sandbox_id == sb.sandbox_id and info.team_id == args.team_id and info.metadata["sdk_test"] == marker
        owned = info.sandbox_id
        path = "/tmp/sdk-test-" + marker
        expected = b"target-sdk\n"
        await resolve(data_handle(sb).files.write(path, expected))
        connected = await resolve(sb.connect(timeout=240))
        assert connected is sb and sb.result.sandbox.sandbox_id == owned
        data = data_handle(connected)
        actual = await resolve(data.files.read(path, format="bytes"))
        assert bytes(actual) == expected
        command = await resolve(data.commands.run("printf agent-sandbox-sdk", timeout=10))
        assert command.exit_code == 0 and command.stdout == "agent-sandbox-sdk"
        print(json.dumps({"files.read": {"type": type(actual).__name__, "hex": actual.hex()},
                          "commands.run": {"type": type(command).__name__, "stdout": command.stdout,
                                           "exit_code": command.exit_code}}))
    finally:
        original_error = sys.exc_info()[1]
        try:
            if reconcile and owned is None:
                owned = await find_created(resource, args.team_id, marker)
            if owned:
                try:
                    await resolve(resource.kill(owned, team_id=args.team_id))
                except CloudApiError as error:
                    if error.status_code is not UNSET and error.status_code < 500:
                        raise
                print(json.dumps({"cleanup": await confirm_deleted(resource, args.team_id, owned)}))
        except Exception as cleanup_error:
            if original_error is None:
                raise
            print(json.dumps({"cleanup": "unconfirmed", "error": type(cleanup_error).__name__}), file=sys.stderr)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--team-id", required=True)
    parser.add_argument("--template-id", required=True)
    parser.add_argument("--envd-version", help="confirmed envd version for an explicit origin")
    parser.add_argument("--envd-origin", help="verified envd origin, optionally containing {sandbox_id}")
    parser.add_argument("--mode", choices=("sync", "async"), required=True)
    try:
        asyncio.run(main(parser.parse_args()))
    except CloudApiError as exc:
        print(json.dumps({"type": type(exc).__name__, "http": exc.status_code if isinstance(exc.status_code, int) else None,
                          "code": exc.code if isinstance(exc.code, str) else None}), file=sys.stderr)
        raise SystemExit(1) from None
