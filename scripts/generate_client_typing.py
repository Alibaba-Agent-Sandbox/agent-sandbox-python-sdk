"""Render the public typing view of the dual-bound Sandbox operations."""

from __future__ import annotations

import ast
from copy import deepcopy


def _args(function, removed=()):
    """Retain argument kinds, names and annotations; exclude runtime-bound IDs."""
    args = deepcopy(function.args)
    args.args[0].arg = "self"
    args.args = [arg for arg in args.args if arg.arg not in removed]
    kept = [(arg, default) for arg, default in zip(args.kwonlyargs, args.kw_defaults) if arg.arg not in removed]
    args.kwonlyargs = [arg for arg, _ in kept]
    args.kw_defaults = [default for _, default in kept]
    args.defaults = [ast.Constant(Ellipsis) for _ in args.defaults]
    args.kw_defaults = [ast.Constant(Ellipsis) if value is not None else None for value in args.kw_defaults]
    return ast.unparse(args)


def _constructor_arguments(node):
    args = deepcopy(node.args)
    args.kw_defaults = [ast.Constant(Ellipsis) if default is not None else None for default in args.kw_defaults]
    return ast.unparse(args)


def client_stub(classes, runtime_source):
    nodes = {c.name: c for c in ast.parse(runtime_source).body if isinstance(c, ast.ClassDef)}
    public_handle = {
        method.name: method for action, method in classes["Sandbox"]
        if action not in {"CreateSandbox", "ListSandboxes"}
    }
    basic = {"datetime", "Logger", "Any", "bool", "Dict", "float", "int", "List", "Literal", "Optional", "Self", "str",
             "UnsetType", "Union", "CloudPaginator", "AsyncCloudPaginator"}
    models = {"SandboxConnectionResult"}
    for _, fn in classes["Sandbox"]:
        for annotation in (fn.returns, *(a.annotation for a in [*fn.args.args, *fn.args.kwonlyargs] if a.annotation)):
            models.update(n.id for n in ast.walk(annotation) if isinstance(n, ast.Name) and n.id not in basic)
    lines = [
        "from datetime import datetime",
        "from logging import Logger",
        "from typing import Any, Coroutine, Dict, Generic, List, Literal, Optional, Protocol, TypeVar, Union, overload",
        "from typing_extensions import Self",
        "from alibabacloud_credentials.client import Client as CredentialClient  # type: ignore[import-untyped]",
        "from . import _resources as resources",
        "from .api_client import ApiClient",
        "from ._common import UnsetType",
        "from ._data import AsyncSandboxData, SandboxData",
        "from ._models import (",
        *(f"    {name}," for name in sorted(models)),
        ")",
        "from ._pagination import AsyncCloudPaginator, CloudPaginator",
        "from ._recipe import TemplateBuilder",
    ]
    lines += [
        "", "_R = TypeVar('_R', covariant=True)",
        "_ResourceCall = TypeVar('_ResourceCall', covariant=True)",
        "_HandleCall = TypeVar('_HandleCall', covariant=True)", "",
        "class _Handle:",
        *(f"    def {n.name}({_constructor_arguments(n)}) -> {ast.unparse(n.returns)}: ..."
          for n in nodes["_SandboxHandle"].body if isinstance(n, ast.FunctionDef) and n.name in {"__init__", "with_options"}),
    ]
    lines += [
        "", "class _BoundOperation(Generic[_ResourceCall, _HandleCall]):",
        "    @overload",
        "    def __get__(self, instance: None, owner: type[_Handle], /) -> _ResourceCall: ...",
        "    @overload",
        "    def __get__(self, instance: _Handle, owner: Optional[type[_Handle]] = ..., /) -> _HandleCall: ...",
    ]
    callbacks = {}
    descriptors = {}
    for name, method in public_handle.items():
        names = []
        for prefix, omit in (("Resource", ()), ("Handle", ("sandbox_id", "team_id"))):
            signature = _args(method, omit)
            if signature not in callbacks:
                classname = "_" + prefix + "".join(part.capitalize() for part in name.split("_"))
                callbacks[signature] = classname
                lines.extend(["", f"class {classname}(Protocol[_R]):",
                              f"    def __call__({signature}) -> _R: ..."])
            names.append(callbacks[signature])
        descriptors[name] = names

    for public, base_data in (("Sandbox", "SandboxData"), ("AsyncSandbox", "AsyncSandboxData")):
        lines.extend(["", f"class {public}(_Handle, {base_data}):"])
        lines.extend(["    @property", "    def result(self) -> SandboxConnectionResult: ..."])
        for action, method in classes[public]:
            result = ast.unparse(method.returns)
            async_call = isinstance(method, ast.AsyncFunctionDef)
            if method.name in descriptors:
                rname, hname = descriptors[method.name]
                return_type = f"Coroutine[Any, Any, {result}]" if async_call else result
                lines.append(f"    {method.name}: _BoundOperation[{rname}[{return_type}], {hname}[{return_type}]]")
            else:
                args = _args(method).replace("self,", "cls,", 1)
                lines += ["    @classmethod", f"    {'async ' if async_call else ''}def {method.name}({args}) -> {result}: ..."]

    for template, resource in (("_Template", "Template"), ("_AsyncTemplate", "AsyncTemplate")):
        lines.extend(["", f"class {template}(TemplateBuilder, resources.{resource}): ..."])
    lines.extend(["", "class AgentSandbox:"])
    for node in nodes["AgentSandbox"].body:
        if isinstance(node, ast.AnnAssign) and not node.target.id.startswith("_"):
            lines.append("    " + ast.unparse(node))
        if isinstance(node, ast.FunctionDef) and node.name in {"__init__", "with_options"}:
            lines.append(f"    def {node.name}({_constructor_arguments(node)}) -> {ast.unparse(node.returns)}: ...")
    return "\n".join(lines) + "\n"


def init_stub(source):
    """Mirror the package’s public exports in its type stub."""
    module = ast.parse(source)
    exports = next(ast.literal_eval(n.value) for n in module.body if isinstance(n, ast.Assign)
                   and any(isinstance(t, ast.Name) and t.id == "__all__" for t in n.targets))
    lines = []
    for node in ast.walk(module):
        if not isinstance(node, ast.ImportFrom):
            continue
        path = "." * node.level + (node.module or "")
        for name in node.names:
            symbol = name.asname or name.name
            if symbol in exports:
                lines.append(f"from {path} import {name.name} as {symbol}")
    return "\n".join(lines) + "\n"
