"""Query one resource family in the selected Alibaba Cloud region (read-only)."""

import argparse
import json
import os

from agent_sandbox_sdk import UNSET, AgentSandbox, CloudApiError

from _config import client_for_team


def show_pages(pages, fields):
    """Print selected business fields only, including when a page has more records."""
    records = 0
    while pages.has_next:
        for item in pages.next_items():
            values = {name: getattr(item, name) for name in fields}
            print(json.dumps({k: v for k, v in values.items() if v is not UNSET}, ensure_ascii=False))
            records += 1
    print(f"{records} records")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("resource", choices=(
        "teams", "templates", "keys", "volumes", "snapshots", "caches", "warm-pools", "quota", "sandboxes",
    ))
    parser.add_argument("--endpoint", required=True, help="regional Sandbox POP endpoint")
    parser.add_argument("--team-id", default=os.environ.get("SANDBOX_TEAM_ID"),
                        help="target Team ID (or SANDBOX_TEAM_ID)")
    args = parser.parse_args()
    team_id = args.team_id
    if args.resource != "teams" and not team_id:
        parser.error("this query needs --team-id or SANDBOX_TEAM_ID")

    if args.resource == "sandboxes":
        client = client_for_team(team_id, args.endpoint)
    else:
        client = AgentSandbox(endpoint=args.endpoint, request_timeout=15)

    if args.resource == "teams":
        show_pages(client.Team.list(max_results=20), ("team_id", "name", "qos"))
    elif args.resource == "templates":
        show_pages(client.Template.list(team_id=team_id, max_results=20), ("template_id", "name", "template_type"))
    elif args.resource == "keys":
        show_pages(client.ApiKey.list(team_id=team_id, max_results=20), ("name", "status"))
    elif args.resource == "volumes":
        show_pages(client.Volume.list(team_id=team_id, max_results=20), ("volume_id", "name", "status"))
    elif args.resource == "snapshots":
        show_pages(client.Snapshot.list(team_id=team_id, max_results=20), ("snapshot_id", "name", "status"))
    elif args.resource == "caches":
        show_pages(client.TemplateCache.list(team_id=team_id, max_results=20), ("template_id", "status"))
    elif args.resource == "warm-pools":
        show_pages(client.WarmPool.list(team_id=team_id, max_results=20), ("template_id", "team_id"))
    elif args.resource == "sandboxes":
        show_pages(client.Sandbox.list(team_id=team_id, max_results=20), ("sandbox_id", "state", "template_id"))
    elif args.resource == "quota":
        try:
            result = client.Quota.get_info(team_id=team_id)
        except CloudApiError as exc:
            if exc.status_code == 404 and exc.code == "ResourceQuotaNotFound":
                print("The selected Team has no quota configuration.")
                return
            raise
        for label, details in (("quota", result.quota), ("usage", result.usage)):
            if details is not UNSET:
                for field in ("cpu", "memory_size", "instance_count"):
                    value = getattr(details, field)
                    if value is not UNSET:
                        print(label, field, value)


if __name__ == "__main__":
    main()
