"""Create, rename, rotate, deactivate and delete a new Team API key in the preview."""

import argparse
import sys
import time
from uuid import uuid4

from agent_sandbox_sdk import AgentSandbox, CloudApiError


def wait_for(read, description):
    deadline = time.monotonic() + 90
    while True:
        value = read()
        if value:
            return value
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError(description)
        time.sleep(min(2, remaining))


def show(action, result):
    fields = {"http": result.api_metadata.status_code}
    info = getattr(result, "api_key", None)
    if getattr(info, "status", None) in ("active", "inactive"):
        fields["api_key"] = {"type": type(info).__name__, "status": info.status}
    print(f"{action} -> {type(result).__name__}", fields, flush=True)


def check_access(endpoint, team_id, value, *, allowed, label):
    client = AgentSandbox(endpoint=endpoint, api_key_team_id=team_id, api_key=value, request_timeout=8)

    def read():
        try:
            page = client.Sandbox.list(team_id=team_id, max_results=1)
            page.next_items()
            status = page.last_metadata.status_code
        except CloudApiError as error:
            if error.status_code not in (401, 403):
                raise
            status = error.status_code
        expected = (200,) if allowed else (401, 403)
        return status if status in expected else None

    print(f"Sandbox.list ({label}) -> HTTP", wait_for(read, label), flush=True)


def run(endpoint, team_id, name):
    keys = AgentSandbox(endpoint=endpoint, request_timeout=8).ApiKey
    renamed = name + "-renamed"
    created = keys.create(team_id=team_id, name=name)
    key = created.api_key
    key_id = key.api_key_id
    if key.team_id != team_id or key.name != name or not isinstance(key_id, str) or not key_id:
        raise ValueError("incomplete creation receipt")
    def owned_key(*, wanted_name=None, wanted_status=None):
        try:
            info = keys.get_info(key_id, team_id=team_id).api_key
        except CloudApiError as error:
            if error.status_code == 404 and error.code == "ApiKeyNotFound":
                return None
            raise
        if info.api_key_id != key_id or info.team_id != team_id or info.name not in (name, renamed):
            raise ValueError("key identity differs from the receipt")
        if wanted_name is not None and info.name != wanted_name:
            return None
        if wanted_status is not None and info.status != wanted_status:
            return None
        return info

    try:
        show("ApiKey.create", created)
        wait_for(owned_key, "created key to appear")
        first = key.api_key_value
        check_access(endpoint, team_id, first, allowed=True, label="created key")
        show("ApiKey.update", keys.update(key_id, team_id=team_id, name=renamed))
        wait_for(lambda: owned_key(wanted_name=renamed), "updated name")

        reset = keys.reset(key_id, team_id=team_id)
        show("ApiKey.reset", reset)
        if reset.api_key.api_key_id != key_id or reset.api_key.team_id != team_id:
            raise ValueError("rotation receipt refers to a different key")
        rotated = reset.api_key.api_key_value
        if rotated == first:
            raise ValueError("rotation returned the original credential")
        check_access(endpoint, team_id, rotated, allowed=True, label="rotated key")
        check_access(endpoint, team_id, first, allowed=False, label="old key")
    finally:
        current = wait_for(owned_key, "owned key before cleanup")
        if current.status == "active":
            show("ApiKey.update", keys.update(key_id, team_id=team_id, status="inactive"))
            current = wait_for(lambda: owned_key(wanted_status="inactive"), "inactive key")
        if current.status != "inactive":
            raise ValueError("key status could not be confirmed before deletion")
        show("ApiKey.delete", keys.delete(key_id, team_id=team_id))
        wait_for(lambda: owned_key() is None, "deleted key to disappear")

    check_access(endpoint, team_id, rotated, allowed=False, label="deleted key")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--team-id", required=True, help="Team in which you may manage a new credential")
    parser.add_argument("--endpoint", required=True, help="official regional Sandbox POP endpoint")
    args = parser.parse_args()
    name = "sdk-example-" + uuid4().hex[:16]
    print("Example key name:", name, flush=True)
    try:
        run(args.endpoint, args.team_id, name)
    except (Exception, KeyboardInterrupt) as error:
        http = f" (HTTP {error.status_code})" if isinstance(error, CloudApiError) else ""
        print(f"Example incomplete: {type(error).__name__}{http}. Check the selected Team for "
              f"{name} or {name}-renamed before retrying.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
