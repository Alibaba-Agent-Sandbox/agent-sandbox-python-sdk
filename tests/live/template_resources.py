"""Exercise a preview cache or warm pool on a dedicated, initially unused template."""

import argparse
import asyncio
import inspect
import json
import os
import re
import time
from pathlib import Path

from agent_sandbox_sdk import AgentSandbox, CloudApiError


async def resolve(result):
    return await result if inspect.isawaitable(result) else result


async def wait_for(read, matches, description, timeout):
    deadline = time.monotonic() + timeout
    while True:
        value = await read()
        if matches(value):
            return value
        if time.monotonic() >= deadline:
            raise TimeoutError(description)
        await asyncio.sleep(2)


async def exercise(args, team_id, template_id, report):
    cache = args.resource == "cache"
    group = "TemplateCache" if cache else "WarmPool"
    field = "template_cache" if cache else "warm_pool"
    client = AgentSandbox(endpoint=args.endpoint, request_timeout=20)
    api = getattr(client, ("Async" if args.direction == "async" else "") + group)
    key = {"team_id": team_id, "template_id": template_id}

    def record(method, stage, **values):
        row = {"method": group + "." + method, "mode": args.direction, "stage": stage, **values}
        print(json.dumps(row), file=report, flush=True)

    def owned(item):
        return item.team_id == team_id and item.template_id == template_id

    async def detail():
        try:
            result = await resolve(api.get_info(**key))
        except CloudApiError as error:
            if error.status_code == 404 and error.code == group + "NotFound":
                return None, 404
            raise
        item = getattr(result, field)
        if not owned(item):
            raise ValueError("detail returned a different Team or template")
        return item, result.api_metadata.status_code

    async def listing():
        page = api.list(**(key if cache else {"team_id": team_id}))
        rows = []
        while page.has_next:
            rows.extend(item for item in await resolve(page.next_items()) if owned(item))
        return rows, page.last_metadata.status_code

    async def absent():
        item, detail_status = await detail()
        rows, _ = await listing()
        return item is None and detail_status == 404 and not rows

    if not await absent():
        raise RuntimeError("the selected template already has this resource")

    # Only this caller uses the supplied template. An uncertain write can be
    # reconciled by its (Team, template) key after the empty preflight.
    ownership = "uncertain"
    operation = "create"
    try:
        args_create = key.copy()
        if not cache:
            args_create["capacity_policy"] = {"min_ready_sandboxes": 0}
        try:
            result = await resolve(api.create(**args_create))
        except CloudApiError as error:
            if error.status_code in {400, 401, 403, 404, 409, 422}:
                ownership = "rejected"
            raise
        if not owned(getattr(result, field)):
            ownership = "identity conflict"
            raise ValueError("create returned a different Team or template")
        ownership = "confirmed"
        record("create", "owned resource returned", http=result.api_metadata.status_code)

        operation = "get_info"

        def initial(value):
            item, _ = value
            if item is None:
                return False
            return item.status == "ready" if cache else item.capacity_policy.min_ready_sandboxes == 0

        item, http = await wait_for(detail, initial, "initial resource state", args.wait)
        record("get_info", "ready cache" if cache else "initial capacity", http=http,
               **({"status": item.status} if cache else {"min_ready_sandboxes": 0}))
        operation = "list"

        def listed(pair):
            rows, _ = pair
            if len(rows) != 1:
                return False
            return rows[0].status == "ready" if cache else rows[0].capacity_policy.min_ready_sandboxes == 0

        rows, http = await wait_for(listing, listed, "resource in its initial state on a list page", args.wait)
        record("list", "matched Team and template", http=http, matches=len(rows),
               **({"status": rows[0].status} if cache else {"min_ready_sandboxes": 0}))

        if not cache:
            operation = "update"
            result = await resolve(api.update(**key, capacity_policy={"min_ready_sandboxes": 1}))
            record("update", "update accepted", http=result.api_metadata.status_code)
            operation = "get_info"

            def configured(value):
                item, _ = value
                return item is not None and item.capacity_policy.min_ready_sandboxes == 1

            item, http = await wait_for(detail, configured, "configured capacity one", args.wait)
            record("get_info", "capacity read back", http=http, min_ready_sandboxes=1)

            def ready(value):
                item, _ = value
                return configured(value) and item.target_capacity == 1 and item.ready == 1

            item, http = await wait_for(detail, ready, "one ready sandbox", args.wait)
            record("get_info", "one ready sandbox", http=http, target=item.target_capacity, ready=item.ready)
    except Exception as error:
        fields = {"error": type(error).__name__}
        if isinstance(error, CloudApiError):
            fields["http"] = error.status_code
            if isinstance(error.code, str) and re.fullmatch(r"[A-Za-z0-9._-]{1,64}", error.code):
                fields["code"] = error.code
        record(operation, "failed", **fields)
        raise
    finally:
        if ownership in ("uncertain", "confirmed"):
            if ownership == "uncertain":
                record("create", "reconciling uncertain POST on exclusive template")
                await wait_for(detail, lambda pair: pair[0] is not None,
                               "could not locate the submitted resource", args.wait)
            try:
                result = await resolve(api.delete(**key))
                record("delete", "delete accepted", http=result.api_metadata.status_code)
            except Exception as error:
                record("delete", "no confirmed acknowledgement", error=type(error).__name__)
                # Verify the actual state even if the response was lost. Retain
                # the original error so this run does not pass delete acceptance.
                await wait_for(absent, bool, "resource deletion after an error", args.wait)
                record("delete", "independent detail and list", detail_http=404, list_absent=True)
                raise
            await wait_for(absent, bool, "resource deletion", args.wait)
            record("delete", "independent detail and list", detail_http=404, list_absent=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resource", choices=("cache", "warm-pool"), required=True)
    parser.add_argument("--direction", choices=("sync", "async"), required=True)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--wait", type=int, default=240, help="seconds per state transition")
    args = parser.parse_args()
    team_id = os.getenv("SDK_ACCEPTANCE_READ_TEAM_ID")
    template_id = os.getenv("SDK_ACCEPTANCE_OWNED_TEMPLATE_ID")
    if not team_id or not template_id or args.wait <= 0:
        parser.error("supply the Team, a dedicated template, and a positive wait time")
    with args.report.open("x", encoding="utf-8") as report:
        try:
            asyncio.run(exercise(args, team_id, template_id, report))
        except Exception as error:
            print(json.dumps({"result": "incomplete", "error": type(error).__name__}), file=report)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
