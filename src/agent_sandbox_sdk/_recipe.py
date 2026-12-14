"""Local template recipes for POP template builds."""

from __future__ import annotations

from copy import copy
from pathlib import Path
import re
import shlex
import sys
from typing import Dict, List, Literal, Optional, Union

from e2b import InvalidArgumentException
from e2b.template.main import TemplateBase as E2BTemplate, TemplateBuilder as E2BRecipe
from e2b.template.readycmd import ReadyCmd, wait_for_file
from e2b.template.main import TemplateFinal as E2BFinal


def _text(value: str, field: str) -> str:
    if not isinstance(value, str):
        raise InvalidArgumentException(f"{field} requires a string")
    return value


def _ready(value: Union[str, ReadyCmd]) -> str:
    return _text(value.get_cmd() if isinstance(value, ReadyCmd) else value, "ready_cmd")


class FinalTemplateRecipe:
    def __init__(self, native: E2BRecipe | E2BFinal):
        self._template = native._template

    def _for_export(self):
        return E2BFinal(self._template) if not isinstance(self, TemplateRecipe) else E2BRecipe(self._template)

    def _to_config(self) -> dict:
        """Project a POP-compatible image recipe into an independent build_config."""
        base = self._template
        registry = base._registry_config
        if (base._base_template is not None or base._force or base._force_next_layer
                or (registry and registry["type"] != "registry")
                or any(step["type"] == "COPY" for step in base._instructions)):
            raise InvalidArgumentException("Use Template.build or build_in_background for this build recipe")
        config = {"image": base._base_image}
        if registry:
            config["registry_config"] = {"auth_config": {"user_name": registry["username"], "password": registry["password"]}}
        if base._instructions:
            config["steps"] = [{"type": step["type"].value, "args": list(step["args"])} for step in base._instructions]
        if base._start_cmd is not None:
            config["start_command"] = base._start_cmd
        if base._ready_cmd is not None:
            config["ready_command"] = base._ready_cmd
        return config


class TemplateRecipe(E2BRecipe, FinalTemplateRecipe):
    def __init__(self, native: E2BRecipe):
        super().__init__(native._template)

    def copy(
        self,
        src: Union[Union[str, Path], List[Union[str, Path]]],
        dest: Union[str, Path],
        force_upload: Optional[Literal[True]] = None,
        user: Optional[str] = None,
        mode: Optional[int] = None,
        resolve_symlinks: Optional[bool] = None,
        gzip: Optional[bool] = None,
    ) -> TemplateRecipe:
        """Append one COPY per source, preserving an explicit permission mode of 0000."""
        instructions = self._template._instructions
        start = len(instructions)
        super().copy(src, dest, force_upload, user, mode, resolve_symlinks, gzip)
        # E2B 2.51.0 serializes mode zero as an omitted permission.
        if mode == 0:
            for step in instructions[start:]:
                step["args"][3] = "0000"
        return self

    def run_cmd(self, command: Union[str, List[str]], user: Optional[str] = None) -> TemplateRecipe:
        if isinstance(command, list):
            command = " && ".join(_text(item, "command") for item in command)
        if user is not None:
            user = _text(user, "user")
        super().run_cmd(_text(command, "command"), user)
        # E2B 2.51.0 treats an explicit empty user as an omitted argument.
        if user == "":
            self._template._instructions[-1]["args"].append(user)
        return self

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
        return super().set_user(_text(user, "user"))

    def set_workdir(self, workdir: Union[str, Path]) -> TemplateRecipe:
        if not isinstance(workdir, (str, Path)):
            raise TypeError("workdir must be a string or Path")
        return super().set_workdir(workdir)

    def set_envs(self, envs: Dict[str, str]) -> TemplateRecipe:
        if any(not isinstance(key, str) or not isinstance(value, str) for key, value in envs.items()):
            raise TypeError("environment names and values must be strings")
        return super().set_envs(envs)

    def _final_branch(self):
        branch = copy(self._template)
        branch._instructions = list(branch._instructions)
        branch._stack_traces = list(branch._stack_traces)
        return E2BRecipe(branch)

    def set_start_cmd(self, start_cmd: str, ready_cmd: Union[str, ReadyCmd]) -> FinalTemplateRecipe:
        return FinalTemplateRecipe(self._final_branch().set_start_cmd(_text(start_cmd, "start_cmd"), _ready(ready_cmd)))

    def set_ready_cmd(self, ready_cmd: Union[str, ReadyCmd]) -> FinalTemplateRecipe:
        return FinalTemplateRecipe(self._final_branch().set_ready_cmd(_ready(ready_cmd)))


class TemplateBuilder:
    def __init__(self, file_context_path: str | Path | None = None, file_ignore_patterns: list[str] | None = None):
        caller = Path(sys._getframe(1).f_code.co_filename).absolute().parent
        self._context = file_context_path if file_context_path is not None else caller
        self._ignore = file_ignore_patterns
        self._force = False

    def _base(self):
        base = E2BTemplate(file_context_path=self._context, file_ignore_patterns=self._ignore)
        return base.skip_cache() if self._force else base

    def skip_cache(self) -> TemplateBuilder:
        self._force = True
        return self

    def from_image(self, image: str, username: Optional[str] = None,
                   password: Optional[str] = None) -> TemplateRecipe:
        base = self._base()
        recipe = base.from_image(_text(image, "image"))
        if username is not None or password is not None:
            # The portable recipe has two string fields. E2B rejects empty ones.
            base._registry_config = {"type": "registry", "username": _text(username, "username"),
                                     "password": _text(password, "password")}
        return TemplateRecipe(recipe)

    def from_template(self, template: str) -> TemplateRecipe:
        return TemplateRecipe(self._base().from_template(template))

    def from_dockerfile(self, dockerfile_content_or_path: str) -> TemplateRecipe:
        base = self._base()
        recipe = base.from_dockerfile(dockerfile_content_or_path)
        # E2B 2.51.0 strips only lowercase "as" from the parsed FROM value.
        base._base_image = re.sub(r"(?i)\s+as\s+\S+$", "", base._base_image)
        return TemplateRecipe(recipe)

    def from_aws_registry(self, image: str, access_key_id: str, secret_access_key: str, region: str) -> TemplateRecipe:
        return TemplateRecipe(self._base().from_aws_registry(image, access_key_id, secret_access_key, region))

    def from_gcp_registry(self, image: str, service_account_json: str | dict) -> TemplateRecipe:
        return TemplateRecipe(self._base().from_gcp_registry(image, service_account_json))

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
        for step in template._template._instructions:
            if step["type"] == "ENV" and any(c in arg for arg in step["args"] for c in "\r\n\0"):
                raise ValueError("Dockerfile ENV cannot encode a line break or NUL")
        return E2BTemplate.to_dockerfile(template._for_export())
