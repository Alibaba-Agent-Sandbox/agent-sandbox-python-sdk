"""Template configuration is available without selecting a data plugin."""
from pathlib import Path

import pytest

from agent_sandbox_sdk import (
    AgentSandbox, ReadyCmd, wait_for_file, wait_for_port, wait_for_process, wait_for_timeout, wait_for_url,
)


@pytest.mark.parametrize(("ready", "expected"), [
    (ReadyCmd("test -f /tmp/ready"), "test -f /tmp/ready"),
    (wait_for_file("/data/ready"), "[ -f /data/ready ]"),
    (wait_for_file("/data/file name"), "[ -f '/data/file name' ]"),
    (wait_for_port(8080), '[ -n "$(ss -Htuln sport = :8080)" ]'),
    (wait_for_process("worker server"), "pgrep 'worker server' > /dev/null"),
    (wait_for_timeout(0), "sleep 1"),
    (wait_for_timeout(2500), "sleep 2"),
    (wait_for_url("http://localhost:8080/ready", 204),
     'curl -s -o /dev/null -w "%{http_code}" http://localhost:8080/ready | grep -q "204"'),
    (wait_for_url("http://localhost/?a=1&b=2"),
     'curl -s -o /dev/null -w "%{http_code}" \'http://localhost/?a=1&b=2\' | grep -q "200"'),
])
def test_ready_commands(ready, expected):
    recipe = AgentSandbox(endpoint="sandbox.example.test").Template().from_image("image")
    assert isinstance(ready, ReadyCmd)
    assert ready.get_cmd() == recipe.set_ready_cmd(ready)._to_config()["ready_command"] == expected


def test_recipe_empty_inputs_and_optional_values():
    recipe = AgentSandbox(endpoint="sandbox.example.test").AsyncTemplate().from_image("image")
    assert recipe.make_dir([Path("/a b"), "/c"], mode=0).git_clone("repo", path="", branch="", depth=0) is recipe
    with pytest.raises(TypeError):
        recipe.apt_install(None)
    saved = recipe.pip_install([]).npm_install([]).bun_install().set_ready_cmd("check")
    with pytest.raises(TypeError, match="ready_cmd"):
        recipe.set_ready_cmd(None)
    assert saved._to_config()["steps"] == [
        {"type": "RUN", "args": ["mkdir -p '/a b' /c"]},
        {"type": "RUN", "args": ["git clone repo"]},
        {"type": "RUN", "args": ["pip install .", "root"]},
        {"type": "RUN", "args": ["npm install"]},
        {"type": "RUN", "args": ["bun install"]},
    ]
