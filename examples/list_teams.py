"""Print the IDs and names of the teams visible to the configured RAM identity."""

import os

from agent_sandbox_sdk import AgentSandbox


def main() -> None:
    client = AgentSandbox(endpoint=os.environ["SANDBOX_POP_ENDPOINT"])
    pages = client.Team.list(max_results=20)
    while pages.has_next:
        for team in pages.next_items():
            print(team.team_id, team.name)


if __name__ == "__main__":
    main()
