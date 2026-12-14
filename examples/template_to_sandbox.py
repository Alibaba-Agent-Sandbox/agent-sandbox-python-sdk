"""Build one temporary template, wait for readiness and run a private sandbox."""
import os
import time
from uuid import uuid4

from agent_sandbox_sdk import AgentSandbox, CloudResponseContractError, UNSET


def main():
    team = os.environ["SANDBOX_TEAM_ID"]
    image = os.environ["SANDBOX_TEMPLATE_IMAGE"]
    if not team or not image:
        raise ValueError("Set SANDBOX_TEAM_ID and SANDBOX_TEMPLATE_IMAGE")
    key = os.getenv("SANDBOX_API_KEY") or None
    client = AgentSandbox(
        endpoint=os.getenv("SANDBOX_ENDPOINT") or "sandbox.cn-hangzhou.aliyuncs.com",
        api_key=key, api_key_team_id=team if key else None, request_timeout=20,
    )
    name = "demo-" + uuid4().hex[:12]
    print("Creating", name, flush=True)
    created = client.Template.create(name=name, team_id=team, build_config={"image": image})
    template_id = created.template.template_id
    print("Template", template_id, "request", created.api_metadata.request_id, flush=True)
    try:
        deadline = time.monotonic() + 600
        while time.monotonic() < deadline:
            status = client.Template.get_info(template_id, team_id=team).template.status
            if status is not UNSET and status.state == "ready":
                break
            if status is not UNSET and status.state in ("error", "updateFailed"):
                raise RuntimeError(f"Template {template_id} build failed")
            time.sleep(3)
        else:
            raise TimeoutError(f"Stopped waiting for template {template_id}")

        try:
            sb = client.Sandbox.create(
                team_id=team, template_id=template_id, timeout=120,
                secure=True, network={"allow_public_traffic": False},
            )
        except CloudResponseContractError as exc:
            if sid := getattr(exc, "sandbox_id", None):
                print("Check instance", sid, "request", exc.request_id, flush=True)
            raise
        try:
            print("Sandbox", sb.sandbox_id, "request", sb.result.api_metadata.request_id, flush=True)
            result = sb.commands.run("python3 -c 'print(sum([10, 20, 12]))'")
            print(result.stdout, end="")
        finally:
            sb.kill()
    finally:
        client.Template.delete(template_id, team_id=team, physical_only=True)


if __name__ == "__main__":
    main()
