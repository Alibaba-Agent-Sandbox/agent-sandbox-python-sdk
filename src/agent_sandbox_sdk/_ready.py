"""Build a POP template's ready command locally. No commands run on the client."""

import shlex


class ReadyCmd:
    def __init__(self, cmd: str):
        self._cmd = cmd

    def get_cmd(self) -> str:
        return self._cmd


def wait_for_file(filename: str) -> ReadyCmd:
    return ReadyCmd(f"[ -f {shlex.quote(filename)} ]")


def wait_for_port(port: int) -> ReadyCmd:
    # ss exits successfully on an empty result, so check its output.
    return ReadyCmd(f'[ -n "$(ss -Htuln sport = :{port})" ]')


def wait_for_process(process_name: str) -> ReadyCmd:
    return ReadyCmd(f"pgrep {shlex.quote(process_name)} > /dev/null")


def wait_for_timeout(timeout: int) -> ReadyCmd:
    """Convert a delay in milliseconds to whole seconds, with a one-second minimum."""
    return ReadyCmd(f"sleep {max(1, timeout // 1000)}")


def wait_for_url(url: str, status_code: int = 200) -> ReadyCmd:
    request = 'curl -s -o /dev/null -w "%{http_code}" ' + shlex.quote(url)
    return ReadyCmd(f'{request} | grep -q "{status_code}"')
