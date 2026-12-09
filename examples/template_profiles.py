"""Create a multi-size template, run a command on one size, and release the resources."""

import argparse
import os
from time import monotonic, sleep
from uuid import uuid4

from agent_sandbox_sdk import CloudResponseContractError, TemplateOperationIncomplete, UNSET
from _config import client_for_team


def wait_ready(templates, template_id, team_id, cpu, memory_size, seconds):
    deadline = monotonic() + seconds
    while True:
        info = templates.get_info(template_id, team_id=team_id).template
        for member in info.profiles:
            if (member.cpu, member.memory_size) != (cpu, memory_size) or member.status is UNSET:
                continue
            if member.status.state == "ready":
                return
            if member.status.state in ("error", "updateFailed"):
                raise RuntimeError(f"template {member.template_id} build failed")
        remaining = deadline - monotonic()
        if remaining <= 0:
            raise TimeoutError("the selected template size did not reach ready before the timeout")
        sleep(min(3, remaining))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", required=True, help="Linux image accessible from the Sandbox region")
    args = parser.parse_args()
    team_id = os.environ["SANDBOX_TEAM_ID"]
    client = client_for_team(team_id)
    name = f"demo-{uuid4().hex[:8]}"
    print(f"template={name}", flush=True)
    try:
        result = client.Template.create(team_id=team_id, name=name,
                                         build_config={"image": args.image},
                                         runtime_config={"cpu": 2, "memory_size": 4096})
        template_id = result.template.template_id
        print(f"default template ID: {template_id}", flush=True)
        try:
            profiles = result.template.profiles
            chosen = profiles[1] if len(profiles) > 1 else profiles[0]
            wait_ready(client.Template, template_id, team_id, cpu=chosen.cpu, memory_size=chosen.memory_size, seconds=600)
            try:
                sb = client.Sandbox.create(team_id=team_id, template_id=template_id,
                                           cpu=chosen.cpu, memory_size=chosen.memory_size, timeout=120)
            except (TemplateOperationIncomplete, CloudResponseContractError) as exc:
                if sid := getattr(exc, "sandbox_id", None):
                    client.Sandbox.kill(sid, team_id=team_id)
                raise
            try:
                print(sb.commands.run("echo ready").stdout, end="")
            finally:
                sb.kill()
        finally:
            client.Template.delete(template_id, team_id=team_id)
    except TemplateOperationIncomplete as exc:
        print(f"template operation incomplete: {name}", flush=True)
        for member in exc.members:
            print(member.cpu, member.memory_size, member.template_id, member.operation_state)
        raise


if __name__ == "__main__":
    main()
