"""Create a multi-size template, run a command on one size, and release the resources."""

import argparse
import os
from time import monotonic, sleep
from uuid import uuid4

from alibabacloud_credentials.client import Client as RAMCredentials
from tablestore import OTSClient
from tablestore.credentials import Credentials, CredentialsProvider

from agent_sandbox_sdk import AgentSandbox, CloudResponseContractError, TemplateOperationIncomplete, UNSET
from agent_sandbox_sdk.tablestore_profiles import TemplateProfileStore


class TableCredentials(CredentialsProvider):
    def __init__(self, provider):
        self.provider = provider

    def get_credentials(self):
        value = self.provider.get_credential()
        return Credentials(value.access_key_id, value.access_key_secret, value.security_token)


def client_for_profiles(team_id):
    ram = RAMCredentials()
    table = OTSClient(os.environ["OTS_ENDPOINT"],
                      instance_name=os.environ["OTS_INSTANCE"],
                      credentials_provider=TableCredentials(ram))
    key = os.environ.get("SANDBOX_API_KEY")
    return AgentSandbox(
        endpoint=os.environ.get("SANDBOX_POP_ENDPOINT", "sandbox.cn-hangzhou.aliyuncs.com"),
        sandbox_endpoint=os.environ.get("SANDBOX_ENDPOINT"), credential=ram,
        api_key=key or None, api_key_team_id=team_id if key else None,
        template_profile_store=TemplateProfileStore(table, os.environ["OTS_TABLE"]),
    )


def wait_ready(templates, template_id, team_id, seconds):
    deadline = monotonic() + seconds
    while True:
        info = templates.get_info(template_id, team_id=team_id).template
        for member in info.profiles:
            if member.status is not UNSET and member.status.state in ("error", "updateFailed"):
                raise RuntimeError(f"template {member.template_id} build failed")
        if all(p.status is not UNSET and p.status.state == "ready" for p in info.profiles):
            return
        remaining = deadline - monotonic()
        if remaining <= 0:
            raise TimeoutError("template builds are still pending")
        sleep(min(3, remaining))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", required=True, help="Linux image accessible from the Sandbox region")
    args = parser.parse_args()
    team_id = os.environ["SANDBOX_TEAM_ID"]
    client = client_for_profiles(team_id)
    token = uuid4().hex
    name = f"demo-{token[:8]}"
    print(f"template={name} client_token={token}", flush=True)
    try:
        result = client.Template.create(team_id=team_id, name=name, client_token=token,
                                         build_config={"image": args.image},
                                         runtime_config={"cpu": 2, "memory_size": 4096})
        template_id = result.template.template_id
        print(f"default template ID: {template_id}", flush=True)
        try:
            wait_ready(client.Template, template_id, team_id, seconds=600)
            try:
                sb = client.Sandbox.create(team_id=team_id, template_id=template_id, cpu=4, memory_size=8192, timeout=120)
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
        print(f"incomplete operation: {exc.operation_id}", flush=True)
        for member in exc.members:
            print(member.cpu, member.memory_size, member.template_id, member.operation_state)
        raise


if __name__ == "__main__":
    main()
