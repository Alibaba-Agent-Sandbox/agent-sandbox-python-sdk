"""Query one resource family in the selected Alibaba Cloud region (read-only)."""

import argparse
import json
import os
from datetime import datetime, timedelta, timezone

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


def show_usage(client, team_id):
    end = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    start = end - timedelta(hours=1)
    result = client.ResourceUsage.get_info(
        team_id=team_id,
        usage_names=["activeVCPU"],
        start_time=start.strftime("%Y-%m-%dT%H:%M:%SZ"),
        end_time=end.strftime("%Y-%m-%dT%H:%M:%SZ"),
        granularity="Hour",
    )
    usage = result.resource_usage
    print(usage.start_time, usage.end_time, usage.granularity)
    for group in usage.groups:
        for item in group.items:
            if item.buckets is not UNSET:
                for bucket in item.buckets:
                    print(item.usage_name, bucket.start_time, bucket.quantity, item.unit)


def show_metrics(client, team_id):
    result = client.Metrics.get_info(team_id=team_id, metric_names=["sandboxCount"], period=60)
    for metric in result.metric_data.results:
        print(metric.metric_name, metric.unit, f"{len(metric.series)} series")
        for series in metric.series:
            for point in series.points:
                print(point.timestamp, point.value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("resource", choices=(
        "teams", "domains", "keys", "volumes", "snapshots", "caches", "warm-pools",
        "quota", "metrics", "usage", "sandboxes",
    ))
    parser.add_argument("--endpoint", required=True, help="regional Sandbox POP endpoint")
    parser.add_argument("--team-id", default=os.environ.get("SANDBOX_TEAM_ID"),
                        help="target Team ID (or SANDBOX_TEAM_ID)")
    args = parser.parse_args()
    team_id = args.team_id
    if args.resource not in {"teams", "domains"} and not team_id:
        parser.error("this query needs --team-id or SANDBOX_TEAM_ID")

    if args.resource == "sandboxes":
        client = client_for_team(team_id, args.endpoint)
    else:
        client = AgentSandbox(endpoint=args.endpoint, request_timeout=15)

    if args.resource == "teams":
        show_pages(client.Team.list(page_size=20), ("team_id", "team_name", "plan"))
    elif args.resource == "domains":
        show_pages(client.CustomDomain.list(max_results=20), ("domain_name", "description"))
    elif args.resource == "keys":
        show_pages(client.ApiKey.list(team_id=team_id, page_size=20), ("api_key_name", "status"))
    elif args.resource == "volumes":
        show_pages(client.Volume.list(team_id=team_id, max_results=20), ("volume_id", "volume_name", "status"))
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
            result = client.Quota.get_info(tag_value=team_id)
        except CloudApiError as exc:
            if exc.status_code == 404 and exc.code == "ResourceQuotaNotFound":
                print("The selected Team has no quota configuration.")
                return
            raise
        for label, details in (("quota", result.quota), ("usage", result.usage)):
            if details is not UNSET:
                for field in ("cpu_cores", "memory_gb", "instance_count"):
                    value = getattr(details, field)
                    if value is not UNSET:
                        print(label, field, value)
    elif args.resource == "metrics":
        show_metrics(client, team_id)
    elif args.resource == "usage":
        show_usage(client, team_id)


if __name__ == "__main__":
    main()
