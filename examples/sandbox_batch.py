"""Write a small batch of files and collect the results using AsyncSandbox."""

import asyncio
import os

from agent_sandbox_sdk import FileContent

from _config import client_for_team


async def main() -> None:
    team_id = os.environ["SANDBOX_TEAM_ID"]
    client = client_for_team(team_id)
    sb = await client.AsyncSandbox.create(
        template_id=os.environ.get("SANDBOX_TEMPLATE_ID", "base"),
        team_id=team_id,
        timeout=180,
        network={"allow_public_traffic": False},
    )
    try:
        print(f"Created sandbox {sb.sandbox_id}", flush=True)
        directory = "/tmp/preview-batch"
        await sb.files.make_dir(directory)
        payload = FileContent.from_base64("AAEC/w==")
        await sb.files.write_files([
            {"path": directory + "/report.txt", "data": "4 bytes received\n"},
            {"path": directory + "/input.bin", "data": payload},
        ])
        names = sorted(entry.name for entry in await sb.files.list(directory))
        if names != ["input.bin", "report.txt"]:
            raise ValueError("The batch did not produce both files")
        saved = await sb.files.rename(directory + "/input.bin", directory + "/processed.bin")
        if await sb.files.read(saved.path, format="bytes") != payload:
            raise ValueError("The processed file differs from the input")
        print((await sb.files.read(directory + "/report.txt")).strip())
    finally:
        await sb.kill()


if __name__ == "__main__":
    asyncio.run(main())
