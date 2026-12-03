"""Upload a local file, compute its SHA-256 in a sandbox, then verify the download."""

import argparse
import hashlib
import os
from pathlib import Path

from agent_sandbox_sdk import FileContent

from _config import client_for_team


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="local file to upload")
    args = parser.parse_args()
    team_id = os.environ["SANDBOX_TEAM_ID"]
    client = client_for_team(team_id)
    with FileContent.open(args.file) as source:
        expected = hashlib.sha256()
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            expected.update(chunk)
        source.seek(0)

        sb = client.Sandbox.create(
            template_id=os.environ.get("SANDBOX_TEMPLATE_ID", "base"),
            team_id=team_id,
            timeout=180,
            network={"allow_public_traffic": False},
        )
        try:
            print(f"Created sandbox {sb.sandbox_id}", flush=True)
            path = "/tmp/preview-input.bin"
            sb.files.write(path, source)
            result = sb.commands.run("sha256sum /tmp/preview-input.bin", timeout=30)
            downloaded = hashlib.sha256()
            with sb.files.read(path, format="stream", request_timeout=30) as reader:
                for chunk in reader:
                    downloaded.update(chunk)
            if result.stdout.split()[0] != expected.hexdigest() or downloaded.digest() != expected.digest():
                raise ValueError("The uploaded or downloaded file has a different SHA-256 digest")
            print(f"Uploaded and downloaded {args.file.name}, SHA-256 {expected.hexdigest()}")
        finally:
            sb.kill()


if __name__ == "__main__":
    main()
