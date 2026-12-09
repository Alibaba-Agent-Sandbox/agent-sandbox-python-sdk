"""Local template recipes and value rules shared by POP template build inputs."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import re
from typing import Dict, List, Optional, Union

from e2b import InvalidArgumentException
from e2b.template.readycmd import ReadyCmd


_ENV_KEY = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_COMMAND_BYTE_LIMIT = 16 * 1024


def _validate_step_values(index: int, step: dict) -> None:
    # The request schema has already checked types, argument counts and NUL.
    kind, args = step["type"], step["args"]
    path = f"build_config.steps[{index}].args"
    if kind == "ENV":
        if len(args) % 2 or any(not _ENV_KEY.fullmatch(key) for key in args[::2]):
            raise ValueError(f"{path} requires pairs of environment variable names and values")
        if any("\n" in value or "\r" in value for value in args[1::2]):
            raise ValueError(f"{path} environment values cannot contain CR or LF")
    elif kind == "USER":
        parts = args[0].split(":")
        if len(parts) > 2 or not all(parts):
            raise ValueError(f"{path}[0] requires a user and an optional group")
        if len(parts) == 2 and bool(re.fullmatch("[0-9]+", parts[0])) != bool(re.fullmatch("[0-9]+", parts[1])):
            raise ValueError(f"{path}[0] must pair names with names or numeric IDs with numeric IDs")
        if len(args) == 2 and args[1] not in {"true", "false"}:
            raise ValueError(f"{path}[1] requires the string true or false")
    elif kind == "RUN":
        if not args[0]:
            raise ValueError(f"{path}[0] requires a nonempty command")
        if len(args) == 2 and ":" in args[1]:
            raise ValueError(f"{path}[1] accepts a user name or UID")


def validate_template_build(action: str, body: dict) -> None:
    """Check documented build inputs that depend only on the submitted values."""
    config = body.get("buildConfig")
    if not config:
        return
    for field in ("startCommand", "readyCommand"):
        command = config.get(field)
        if command is not None and len(command.encode("utf-8")) > _COMMAND_BYTE_LIMIT:
            raise ValueError(f"{field} exceeds the 16 KiB UTF-8 limit")
    steps = config.get("steps") or []
    if action == "CreateTemplate" and config.get("osType") not in (None, "", "linux-amd64"):
        if steps or config.get("installStorageClients") is True:
            raise ValueError("Nonempty steps and enabled install_storage_clients require linux-amd64")
    for index, step in enumerate(steps):
        _validate_step_values(index, step)


def _text(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip() or "\0" in value:
        raise InvalidArgumentException(f"{field} requires a nonempty string")
    return value


def _ready(value: Union[str, ReadyCmd]) -> str:
    return _text(value.get_cmd() if isinstance(value, ReadyCmd) else value, "ready_cmd")


class FinalTemplateRecipe:
    def __init__(self, config: dict):
        self._config = config

    def _to_config(self) -> dict:
        """Return an independent build_config suitable for Template.create."""
        return deepcopy(self._config)


class TemplateRecipe(FinalTemplateRecipe):
    def _append(self, step: str, args: list[str]) -> TemplateRecipe:
        self._config.setdefault("steps", []).append({"type": step, "args": args})
        return self

    def run_cmd(self, command: Union[str, List[str]], user: Optional[str] = None) -> TemplateRecipe:
        if isinstance(command, list):
            command = " && ".join(_text(item, "command") for item in command)
        args = [_text(command, "command")]
        if user:
            args.append(_text(user, "user"))
        return self._append("RUN", args)

    def set_user(self, user: str) -> TemplateRecipe:
        return self._append("USER", [_text(user, "user")])

    def set_workdir(self, workdir: Union[str, Path]) -> TemplateRecipe:
        if not isinstance(workdir, (str, Path)):
            raise TypeError("workdir must be a string or Path")
        return self._append("WORKDIR", [_text(str(workdir), "workdir")])

    def set_envs(self, envs: Dict[str, str]) -> TemplateRecipe:
        args = []
        for key, value in envs.items():
            if not isinstance(value, str):
                raise TypeError("environment values must be strings")
            if not isinstance(key, str) or not _ENV_KEY.fullmatch(key):
                raise InvalidArgumentException("invalid environment variable name")
            if any(char in value for char in ("\r", "\n", "\0")):
                raise InvalidArgumentException("invalid environment variable value")
            args.extend((key, value))
        return self._append("ENV", args) if args else self

    def set_start_cmd(self, start_cmd: str, ready_cmd: Union[str, ReadyCmd]) -> FinalTemplateRecipe:
        config = self._to_config()
        config.update(start_command=_text(start_cmd, "start_cmd"), ready_command=_ready(ready_cmd))
        return FinalTemplateRecipe(config)

    def set_ready_cmd(self, ready_cmd: Union[str, ReadyCmd]) -> FinalTemplateRecipe:
        config = self._to_config()
        config["ready_command"] = _ready(ready_cmd)
        return FinalTemplateRecipe(config)


class TemplateBuilder:
    def from_image(self, image: str, username: Optional[str] = None,
                   password: Optional[str] = None) -> TemplateRecipe:
        config = {"image": _text(image, "image")}
        if username is not None or password is not None:
            if not isinstance(username, str) or not username or not isinstance(password, str) or not password:
                raise InvalidArgumentException("Both username and password must be nonempty strings")
            config["registry_config"] = {"auth_config": {"user_name": username, "password": password}}
        return TemplateRecipe(config)
