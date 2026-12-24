"""Local template recipes for POP template build inputs."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import shlex
from typing import Dict, List, Optional, Union

from ._ready import ReadyCmd, wait_for_file


def _text(value: str, field: str) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{field} requires a string")
    return value


def _ready(value: Union[str, ReadyCmd]) -> str:
    return _text(value.get_cmd() if isinstance(value, ReadyCmd) else value, "ready_cmd")


def _paths(value: str | Path | list[str | Path]) -> list[str]:
    return [str(value)] if isinstance(value, (str, Path)) else [str(p) for p in value]


def _packages(value: str | list[str] | None) -> list[str]:
    return [value] if isinstance(value, str) else value or []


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
        if user is not None:
            args.append(_text(user, "user"))
        return self._append("RUN", args)

    def remove(self, path: Union[str, Path, List[Union[str, Path]]], force: bool = False,
               recursive: bool = False, user: Optional[str] = None) -> TemplateRecipe:
        flags = (["-r"] if recursive else []) + (["-f"] if force else [])
        return self.run_cmd(shlex.join(["rm", *flags, *_paths(path)]), user=user)

    def rename(self, src: Union[str, Path], dest: Union[str, Path], force: bool = False,
               user: Optional[str] = None) -> TemplateRecipe:
        command = shlex.join(["mv", str(src), str(dest)])
        return self.run_cmd(command + (" -f" if force else ""), user=user)

    def make_dir(self, path: Union[str, Path, List[Union[str, Path]]], mode: Optional[int] = None,
                 user: Optional[str] = None) -> TemplateRecipe:
        permissions = ["-m", f"{mode:04o}"] if mode else []
        return self.run_cmd(shlex.join(["mkdir", "-p", *permissions, *_paths(path)]), user=user)

    def make_symlink(self, src: Union[str, Path], dest: Union[str, Path], user: Optional[str] = None,
                     force: bool = False) -> TemplateRecipe:
        flags = ["-s", "-f"] if force else ["-s"]
        return self.run_cmd(shlex.join(["ln", *flags, str(src), str(dest)]), user=user)

    def pip_install(self, packages: Optional[Union[str, List[str]]] = None, g: bool = True) -> TemplateRecipe:
        prefix = "pip install " if g else "pip install --user "
        return self.run_cmd(prefix + " ".join(_packages(packages) or ["."]), user="root" if g else None)

    def npm_install(self, packages: Optional[Union[str, List[str]]] = None, g: Optional[bool] = False,
                    dev: Optional[bool] = False) -> TemplateRecipe:
        flags = (" -g" if g else "") + (" --save-dev" if dev else "")
        return self.run_cmd(" ".join(["npm install" + flags, *_packages(packages)]), user="root" if g else None)

    def bun_install(self, packages: Optional[Union[str, List[str]]] = None, g: Optional[bool] = False,
                    dev: Optional[bool] = False) -> TemplateRecipe:
        flags = (" -g" if g else "") + (" --dev" if dev else "")
        return self.run_cmd(" ".join(["bun install" + flags, *_packages(packages)]), user="root" if g else None)

    def apt_install(self, packages: Union[str, List[str]], no_install_recommends: bool = False,
                    fix_missing: bool = False) -> TemplateRecipe:
        install = "DEBIAN_FRONTEND=noninteractive DEBCONF_NOWARNINGS=yes apt-get install -y "
        if no_install_recommends:
            install += "--no-install-recommends "
        if fix_missing:
            install += "--fix-missing "
        names = packages if isinstance(packages, str) else " ".join(packages)
        return self.run_cmd(["apt-get update", install + names], user="root")

    def git_clone(self, url: str, path: Optional[Union[str, Path]] = None, branch: Optional[str] = None,
                  depth: Optional[int] = None, user: Optional[str] = None) -> TemplateRecipe:
        command = ["git", "clone", url]
        if branch:
            command.extend(["--branch", branch, "--single-branch"])
        if depth:
            command.extend(["--depth", str(depth)])
        if path:
            command.append(str(path))
        return self.run_cmd(shlex.join(command), user=user)

    def add_mcp_server(self, servers: Union[str, List[str]]) -> TemplateRecipe:
        names = [servers] if isinstance(servers, str) else servers
        return self.run_cmd("mcp-gateway pull " + shlex.join(names), user="root")

    def beta_dev_container_prebuild(self, devcontainer_directory: Union[str, Path]) -> TemplateRecipe:
        directory = shlex.quote(str(devcontainer_directory))
        return self.run_cmd(f"devcontainer build --workspace-folder {directory}", user="root")

    def beta_set_dev_container_start(self, devcontainer_directory: Union[str, Path]) -> FinalTemplateRecipe:
        directory = shlex.quote(str(devcontainer_directory))
        return self.set_start_cmd(
            f"sudo devcontainer up --workspace-folder {directory} && sudo /prepare-exec.sh {directory}"
            " | sudo tee /devcontainer.sh > /dev/null && sudo chmod +x /devcontainer.sh && sudo touch /devcontainer.up",
            wait_for_file("/devcontainer.up"),
        )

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
            _text(key, "environment variable name")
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
                name: _text(value, name)
                for name, value in (("user_name", username), ("password", password))
                if value is not None
            }}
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
