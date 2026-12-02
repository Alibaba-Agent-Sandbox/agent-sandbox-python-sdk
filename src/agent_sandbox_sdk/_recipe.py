"""Local image recipe for the four step types accepted by Template buildConfig."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import re
from typing import Dict, List, Optional, Union

from e2b import InvalidArgumentException
from e2b.template.readycmd import ReadyCmd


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
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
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
            config["registry_config"] = {"auth_config": {
                "user_name": _text(username, "username"),
                "password": _text(password, "password"),
            }}
        return TemplateRecipe(config)
