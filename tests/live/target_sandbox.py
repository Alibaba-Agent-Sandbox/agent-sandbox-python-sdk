"""Exercise a disposable 0.0.1 POP sandbox and its native envd data plane.

Use a Team and template permitted for testing. The default exercises data
methods directly on the created and reconnected handles. For a custom route,
supply its verified envd version and origin together. Each run creates one instance.
No API keys, envd tokens, signed URLs or customer identifiers are logged.
"""
import argparse
import asyncio
from datetime import datetime, timezone
import inspect
import json
import os
import re
import shlex
import socket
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


async def confirm_deleted(resource, team, sandbox_id, marker):
    for delay in (0, 1, 2, 4, 8, 10):
        await asyncio.sleep(delay)
        try:
            row = await resolve(resource.get_info(sandbox_id, team_id=team))
        except CloudApiError as exc:
            if exc.status_code == 404 and exc.code in {"SandboxNotFound", "NotFound.Sandbox", "ResourceNotFound.Sandbox", "SandboxExpired"}:
                return error_fields(exc)
            raise
        if row.sandbox_id == sandbox_id and row.team_id == team and row.state == "terminated":
            assert isinstance(row.metadata, dict) and row.metadata.get("sdk_test") == marker
            return {"http": row.api_metadata.status_code, "state": row.state,
                    "request_id_present": present(row.api_metadata.request_id)}
    raise RuntimeError("sandbox deletion could not be verified")


def present(value):
    return isinstance(value, str) and bool(value.strip())


def error_fields(exc):
    code = exc.code if isinstance(exc.code, str) and re.fullmatch(r"[A-Za-z0-9._-]{1,75}", exc.code) else None
    return {"http": exc.status_code if isinstance(exc.status_code, int) else None,
            "code": code, "request_id_present": present(exc.request_id)}


def observed(method, result, **checks):
    meta = result.api_metadata
    assert 200 <= meta.status_code < 300 and present(meta.request_id)
    print(json.dumps({"method": method, "http": meta.status_code,
                      "request_id_present": isinstance(meta.request_id, str) and bool(meta.request_id.strip()), **checks}))


async def wait_for_state(sb, team, marker, expected):
    for delay in (0, 1, 2, 4, 8, 12, 15):
        if delay:
            await asyncio.sleep(delay)
        current = await resolve(sb.get_info())
        assert current.sandbox_id == sb.sandbox_id and current.team_id == team and current.metadata["sdk_test"] == marker
        if current.state == expected:
            return
    raise RuntimeError("the owned sandbox did not reach its expected state")


async def check_update_and_pause(sb, team, marker):
    requested_at = datetime.now(timezone.utc).timestamp()
    updated = await resolve(sb.update(timeout=360))
    acknowledged_at = datetime.now(timezone.utc).timestamp()
    for delay in (0, 1, 2, 4, 8, 12):
        if delay:
            await asyncio.sleep(delay)
        verified = await resolve(sb.get_info())
        assert verified.sandbox_id == sb.sandbox_id and verified.team_id == team and verified.metadata["sdk_test"] == marker
        if verified.timeout == 360:
            projection = "timeout"
            break
        if verified.timeout is UNSET and isinstance(verified.end_at, str):
            projected = datetime.fromisoformat(verified.end_at.replace("Z", "+00:00"))
            if projected.tzinfo is not None and requested_at + 355 <= projected.timestamp() <= acknowledged_at + 365:
                projection = "end_at"
                break
    else:
        raise AssertionError("the updated timeout was not confirmed by an independent detail request")
    observed("Sandbox.update", updated, requested_timeout=360, verified_field=projection)
    paused = await resolve(sb.pause(memory=True, request_timeout=90))
    await wait_for_state(sb, team, marker, "paused")
    observed("Sandbox.pause", paused, confirmed_state="paused")


async def check_private_tcp(sb, data):
    internal_port = 18081
    token = uuid4().hex
    endpoint = await resolve(sb.allocate_l4_endpoint(internal_port=internal_port, protocol="tcp"))
    assert endpoint.internal_port == internal_port and endpoint.protocol == "tcp" and 1 <= endpoint.port <= 65535
    script = (
        "import socket,sys\nwith socket.socket() as listener:\n"
        " listener.bind(('',int(sys.argv[1])))\n listener.listen(1)\n listener.settimeout(35)\n"
        " connection,_=listener.accept()\n with connection: connection.sendall(sys.argv[2].encode()+b'\\n')"
    )
    handle = await resolve(data.commands.run(shlex.join(["python3", "-c", script, str(internal_port), token]),
                                               background=True, timeout=45))
    assert isinstance(handle.pid, int) and handle.pid > 0
    for attempt in range(12):
        try:
            with socket.create_connection((endpoint.host, endpoint.port), timeout=3) as connection:
                with connection.makefile("rb") as stream:
                    assert stream.readline(65) == (token + "\n").encode()
            observed("Sandbox.allocate_l4_endpoint", endpoint, listener_bytes_matched=True)
            return
        except ConnectionRefusedError:
            if attempt == 11:
                raise
            await asyncio.sleep(0.25)


def data_plugin(**options):
    from agent_sandbox_e2b import E2BPlugin
    return E2BPlugin(**options)


async def main(args):
    if not __debug__:
        raise ValueError("run without Python optimization")
    if bool(args.envd_version) != bool(args.envd_origin):
        raise ValueError("--envd-version and --envd-origin must be supplied together")
    # Verify the optional plugin is installed before provisioning an instance.
    plugin = data_plugin()
    client = AgentSandbox(endpoint=args.endpoint, request_timeout=30,
                          data_plane=None if args.envd_origin else plugin)
    resource = client.Sandbox if args.mode == "sync" else client.AsyncSandbox

    def data_handle(sandbox):
        if not args.envd_origin:
            return sandbox
        origin = args.envd_origin.format(sandbox_id=sandbox.sandbox_id)
        manual = AgentSandbox(endpoint=args.endpoint, request_timeout=30,
                              data_plane=data_plugin(envd_version=args.envd_version, envd_url=origin))
        cls = manual.Sandbox if args.mode == "sync" else manual.AsyncSandbox
        return cls(connection=sandbox.result)

    marker = uuid4().hex
    lifecycle = getattr(args, "exercise_lifecycle", False)
    l4 = getattr(args, "exercise_l4", False)
    ingress = json.loads(os.environ["SDK_ACCEPTANCE_L4_INGRESS_VPC"]) if l4 else None
    # Confirm the target has the requested revision and permits reads before a write.
    page = resource.list(team_id=args.team_id, max_results=1)
    try:
        await resolve(page.next_items())
    except CloudApiError as exc:
        print(json.dumps({"method": "Sandbox.list", "stage": "preflight", **error_fields(exc)}))
        raise
    observed("Sandbox.list", page.last_result, stage="preflight")
    owned = None
    reconcile = False
    try:
        reconcile = True
        try:
            sb = await resolve(resource.create(team_id=args.team_id, template_id=args.template_id,
                                               client_token=str(uuid4()), timeout=240,
                                               metadata={"sdk_test": marker},
                                               network={"allow_public_traffic": False},
                                               **({"ingress_vpc_config": ingress} if l4 else {})))
        except CloudApiError as error:
            # An in-progress or unknown idempotency outcome can also be a 4xx.
            if (isinstance(error.status_code, int) and 400 <= error.status_code < 500 and error.status_code not in (408, 429)
                    and error.code not in {"IdempotencyInProgress", "IdempotencyOutcomeUnknown"}):
                reconcile = False
            raise
        info = await resolve(sb.get_info())
        assert info.sandbox_id == sb.sandbox_id and info.team_id == args.team_id and info.metadata["sdk_test"] == marker
        owned = info.sandbox_id
        observed("Sandbox.create", sb.result, identity_confirmed=True)
        path = "/tmp/sdk-test-" + marker
        expected = b"target-sdk\n"
        await resolve(data_handle(sb).files.write(path, expected))
        if lifecycle:
            await check_update_and_pause(sb, args.team_id, marker)
        connected = await resolve(sb.connect(timeout=240, **({"request_timeout": 90} if lifecycle else {})))
        assert connected is sb and sb.result.sandbox.sandbox_id == owned
        observed("Sandbox.connect", sb.result, same_instance=True)
        if lifecycle:
            await wait_for_state(connected, args.team_id, marker, "running")
        data = data_handle(connected)
        actual = await resolve(data.files.read(path, format="bytes"))
        assert bytes(actual) == expected
        command = await resolve(data.commands.run("printf agent-sandbox-sdk", timeout=10))
        assert command.exit_code == 0 and command.stdout == "agent-sandbox-sdk"
        if l4:
            await check_private_tcp(connected, data)
        print(json.dumps({"files.read": {"type": type(actual).__name__, "hex": actual.hex()},
                          "commands.run": {"type": type(command).__name__, "stdout": command.stdout,
                                           "exit_code": command.exit_code}}))
    finally:
        original_error = sys.exc_info()[1]
        try:
            if reconcile and owned is None:
                owned = await find_created(resource, args.team_id, marker)
            if owned:
                if lifecycle or l4:
                    current = await resolve(resource.get_info(owned, team_id=args.team_id))
                    assert current.team_id == args.team_id and current.sandbox_id == owned and current.metadata["sdk_test"] == marker
                try:
                    deleted = await resolve(resource.kill(owned, team_id=args.team_id))
                    observed("Sandbox.kill", deleted)
                except CloudApiError as error:
                    if error.status_code is not UNSET and error.status_code < 500:
                        raise
                print(json.dumps({"cleanup": await confirm_deleted(resource, args.team_id, owned, marker)}))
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
    parser.add_argument("--exercise-lifecycle", action="store_true", help="verify a timeout update, pause and resume")
    parser.add_argument("--exercise-l4", action="store_true", help="use the configured ingress VPC and verify private TCP")
    try:
        asyncio.run(main(parser.parse_args()))
    except CloudApiError as exc:
        print(json.dumps({"type": type(exc).__name__, **error_fields(exc)}), file=sys.stderr)
        raise SystemExit(1) from None
