"""Round-trip a local file through an existing sandbox using its Sandbox ID."""

import argparse
import os
from pathlib import Path

from agent_sandbox_e2b import E2BPlugin
from agent_sandbox_sdk import AgentSandbox, FileContent


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Local file to upload")
    parser.add_argument("remote", help="Writable path inside the sandbox (may be overwritten)")
    parser.add_argument("destination", type=Path, help="New local file for the download")
    args = parser.parse_args()
    client = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"], data_plane=E2BPlugin())
    sb = client.Sandbox.connect(
        sandbox_id=os.environ["SANDBOX_ID"], team_id=os.environ["SANDBOX_TEAM_ID"]
    )
    with FileContent.open(args.source) as source:
        uploaded = sb.files.write(args.remote, source)
    with sb.files.read(uploaded.path, format="stream") as chunks:
        with args.destination.open("xb") as output:
            for chunk in chunks:
                output.write(chunk)
    print(uploaded.path, args.destination)


if __name__ == "__main__":
    main()
