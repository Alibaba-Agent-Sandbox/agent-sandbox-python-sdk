"""Local template recipes for POP template builds."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import re
from typing import Dict, List, Optional, Union

from e2b import InvalidArgumentException
from e2b.template.main import TemplateBase as E2BTemplate, TemplateBuilder as E2BRecipe
from e2b.template.readycmd import ReadyCmd


_ENV_KEY = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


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

    def _for_export(self):
        config = self._config
        auth = config.get("registry_config", {}).get("auth_config", {})
        recipe = E2BTemplate(file_context_path=".").from_image(
            config["image"], auth.get("user_name"), auth.get("password")
        )
        for step in config.get("steps", ()):
            args = step["args"]
            kind = step["type"]
            if kind == "RUN":
                recipe.run_cmd(*args)
            elif kind == "USER":
                recipe.set_user(*args)
            elif kind == "WORKDIR":
                recipe.set_workdir(*args)
            elif kind == "ENV":
                recipe.set_envs(dict(zip(args[::2], args[1::2])))
            else:
                raise InvalidArgumentException(f"Unsupported recipe export step {kind!r}")
        if "start_command" in config:
            return recipe.set_start_cmd(config["start_command"], config["ready_command"])
        if "ready_command" in config:
            return recipe.set_ready_cmd(config["ready_command"])
        return recipe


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

    def _run_step(self, method, *args) -> TemplateRecipe:
        # These pinned E2B helpers only call the builder's run_cmd. Use the same
        # commands, shell quoting, options and execution user in POP build steps.
        method(self, *args)
        return self

    def remove(self, path: str | Path | list[str | Path], force: bool = False,
               recursive: bool = False, user: Optional[str] = None) -> TemplateRecipe:
        return self._run_step(E2BRecipe.remove, path, force, recursive, user)

    def rename(self, src: str | Path, dest: str | Path, force: bool = False,
               user: Optional[str] = None) -> TemplateRecipe:
        return self._run_step(E2BRecipe.rename, src, dest, force, user)

    def make_dir(self, path: str | Path | list[str | Path], mode: Optional[int] = None,
                 user: Optional[str] = None) -> TemplateRecipe:
        return self._run_step(E2BRecipe.make_dir, path, mode, user)

    def make_symlink(self, src: str | Path, dest: str | Path, user: Optional[str] = None,
                     force: bool = False) -> TemplateRecipe:
        return self._run_step(E2BRecipe.make_symlink, src, dest, user, force)

    def pip_install(self, packages: str | list[str] | None = None, g: bool = True) -> TemplateRecipe:
        return self._run_step(E2BRecipe.pip_install, packages, g)

    def npm_install(self, packages: str | list[str] | None = None, g: Optional[bool] = False,
                    dev: Optional[bool] = False) -> TemplateRecipe:
        return self._run_step(E2BRecipe.npm_install, packages, g, dev)

    def bun_install(self, packages: str | list[str] | None = None, g: Optional[bool] = False,
                    dev: Optional[bool] = False) -> TemplateRecipe:
        return self._run_step(E2BRecipe.bun_install, packages, g, dev)

    def apt_install(self, packages: str | list[str], no_install_recommends: bool = False,
                    fix_missing: bool = False) -> TemplateRecipe:
        return self._run_step(E2BRecipe.apt_install, packages, no_install_recommends, fix_missing)

    def git_clone(self, url: str, path: str | Path | None = None, branch: Optional[str] = None,
                  depth: Optional[int] = None, user: Optional[str] = None) -> TemplateRecipe:
        return self._run_step(E2BRecipe.git_clone, url, path, branch, depth, user)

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

    def from_debian_image(self, variant: str = 'stable') -> TemplateRecipe:
        return self.from_image(f'debian:{variant}')

    def from_ubuntu_image(self, variant: str = 'latest') -> TemplateRecipe:
        return self.from_image(f'ubuntu:{variant}')

    def from_fedora_image(self, variant: str = '44') -> TemplateRecipe:
        return self.from_image(f'fedora:{variant}')

    def from_alpine_image(self, variant: str = '3.24') -> TemplateRecipe:
        return self.from_image(f'alpine:{variant}')

    def from_arch_image(self, variant: str = 'latest') -> TemplateRecipe:
        return self.from_image(f'archlinux:{variant}')

    def from_python_image(self, version: str = '3') -> TemplateRecipe:
        return self.from_image(f'python:{version}')

    def from_node_image(self, variant: str = 'lts') -> TemplateRecipe:
        return self.from_image(f'node:{variant}')

    def from_bun_image(self, variant: str = 'latest') -> TemplateRecipe:
        return self.from_image(f'oven/bun:{variant}')

    def from_base_image(self) -> TemplateRecipe:
        return self.from_image("e2bdev/base")

    @staticmethod
    def to_json(template: FinalTemplateRecipe) -> str:
        """Render an image recipe using the E2B template JSON representation."""
        return E2BTemplate.to_json(template._for_export())

    @staticmethod
    def to_dockerfile(template: FinalTemplateRecipe) -> str:
        """Render the Dockerfile instructions of an image recipe."""
        return E2BTemplate.to_dockerfile(template._for_export())
