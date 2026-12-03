"""Use an interactive terminal to produce a file, then observe and read it asynchronously."""

import asyncio
import os
from pathlib import PurePosixPath

from e2b import PtySize

from _config import client_for_team


async def write_order(sb) -> None:
    """Create an order over a PTY and verify its file event, contents and terminal output."""
    directory = "/tmp/preview-orders"
    await sb.files.make_dir(directory)
    changed = asyncio.Event()

    def on_event(event):
        if PurePosixPath(event.name).name == "result.txt":
            changed.set()

    watcher = await sb.files.watch_dir(directory, on_event=on_event, timeout=45)
    try:
        output = bytearray()
        terminal = await sb.pty.create(PtySize(rows=24, cols=80), on_data=output.extend, timeout=35)
        await sb.pty.send_stdin(
            terminal.pid, b"printf 'order-%04d\\n' 42 | tee /tmp/preview-orders/result.txt; exit\n"
        )
        await terminal.wait()
        await asyncio.wait_for(changed.wait(), timeout=10)
        result = await sb.files.read(directory + "/result.txt")
        if result != "order-0042\n" or b"order-0042" not in output:
            raise ValueError("The terminal output or file does not match the expected order")
        print(f"Observed result.txt containing {result.strip()}")
    finally:
        await watcher.stop()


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
        await write_order(sb)
    finally:
        await sb.kill()


if __name__ == "__main__":
    asyncio.run(main())
