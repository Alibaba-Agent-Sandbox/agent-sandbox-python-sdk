"""The installed SDK must expose each supported E2B operation and its entire parameter list."""
import inspect

from agent_sandbox_sdk import _data, _pagination, _recipe
from agent_sandbox_sdk.files import FileContent
from e2b.sandbox_async.commands.command_handle import AsyncCommandHandle
from e2b.sandbox_async.filesystem.filesystem import AsyncFileStreamReader, AsyncWatchHandle
from e2b.sandbox_sync.commands.command_handle import CommandHandle
from e2b.sandbox_sync.filesystem.filesystem import FileStreamReader, WatchHandle, WriteInfo

FAMILIES = {
    "sandbox": (_data.SandboxData, _data.AsyncSandboxData),
    "commands": (_data.Commands, _data.AsyncCommands),
    "pty": (_data.Pty, _data.AsyncPty),
    "files": (_data.Filesystem, _data.AsyncFilesystem),
    "command_handle": (CommandHandle, AsyncCommandHandle),
    "watch_handle": (WatchHandle, AsyncWatchHandle),
    "file_stream": (FileStreamReader, AsyncFileStreamReader),
    "write_info": (WriteInfo, WriteInfo),
    "paginator": (_pagination.CloudPaginator, _pagination.AsyncCloudPaginator),
    "template": (_recipe.TemplateBuilder, _recipe.TemplateBuilder),
    "recipe": (_recipe.TemplateRecipe, _recipe.TemplateRecipe),
    "file_content": (FileContent, FileContent),
}

# A slash separates the synchronous and asynchronous parameters when they differ.
EXPECTED = {
    "sandbox.download_url": "path,user,use_signature_expiration",
    "sandbox.get_host": "port",
    "sandbox.get_mcp_url": "",
    "sandbox.get_mcp_token": "",
    "sandbox.get_metrics": "start,end,opts",
    "sandbox.is_running": "request_timeout",
    "sandbox.upload_url": "path,user,use_signature_expiration",
    "commands.close_stdin": "pid,request_timeout",
    "commands.connect": "pid,timeout,request_timeout/pid,timeout,request_timeout,on_stdout,on_stderr",
    "commands.kill": "pid,request_timeout",
    "commands.list": "request_timeout",
    "commands.run": "cmd,background,envs,user,cwd,on_stdout,on_stderr,stdin,timeout,request_timeout",
    "commands.send_stdin": "pid,data,request_timeout",
    "pty.connect": "pid,timeout,request_timeout/pid,on_data,timeout,request_timeout",
    "pty.create": "size,user,cwd,envs,timeout,request_timeout/size,on_data,user,cwd,envs,timeout,request_timeout",
    "pty.kill": "pid,request_timeout",
    "pty.resize": "pid,size,request_timeout",
    "pty.send_stdin": "pid,data,request_timeout",
    "files.exists": "path,user,request_timeout",
    "files.get_info": "path,user,request_timeout",
    "files.list": "path,depth,user,request_timeout",
    "files.make_dir": "path,user,request_timeout",
    "files.read": "path,format,user,request_timeout,gzip,stream_idle_timeout",
    "files.remove": "path,user,request_timeout",
    "files.rename": "old_path,new_path,user,request_timeout",
    "files.watch_dir": "path,user,request_timeout,recursive,include_entry,allow_network_mounts/path,on_event,on_exit,user,request_timeout,timeout,recursive,include_entry,allow_network_mounts",
    "files.write": "path,data,user,request_timeout,gzip,use_octet_stream,metadata",
    "files.write_files": "files,user,request_timeout,gzip,use_octet_stream,metadata",
    "command_handle.close_stdin": "request_timeout",
    "command_handle.disconnect": "",
    "command_handle.kill": "",
    "command_handle.send_stdin": "data,request_timeout",
    "command_handle.wait": "on_pty,on_stdout,on_stderr/",
    "watch_handle.get_new_events": "request_timeout/-",
    "watch_handle.stop": "request_timeout/",
    "file_stream.aclose": "-/",
    "file_stream.close": "/-",
    "write_info.from_dict": "payload",
    "paginator.next_items": "request_timeout,api_headers",
    "template.from_debian_image": "variant",
    "template.from_ubuntu_image": "variant",
    "template.from_fedora_image": "variant",
    "template.from_alpine_image": "variant",
    "template.from_arch_image": "variant",
    "template.from_python_image": "version",
    "template.from_node_image": "variant",
    "template.from_bun_image": "variant",
    "template.from_base_image": "",
    "recipe.add_mcp_server": "servers",
    "recipe.beta_dev_container_prebuild": "devcontainer_directory",
    "recipe.beta_set_dev_container_start": "devcontainer_directory",
    "recipe.remove": "path,force,recursive,user",
    "recipe.rename": "src,dest,force,user",
    "recipe.make_dir": "path,mode,user",
    "recipe.make_symlink": "src,dest,user,force",
    "recipe.pip_install": "packages,g",
    "recipe.npm_install": "packages,g,dev",
    "recipe.bun_install": "packages,g,dev",
    "recipe.apt_install": "packages,no_install_recommends,fix_missing",
    "recipe.git_clone": "url,path,branch,depth,user",
    "template.from_image": "image,username,password",
    "recipe.run_cmd": "command,user",
    "recipe.set_envs": "envs",
    "recipe.set_ready_cmd": "ready_cmd",
    "recipe.set_start_cmd": "start_cmd,ready_cmd",
    "recipe.set_user": "user",
    "recipe.set_workdir": "workdir",
    "file_content.from_base64": "base64_data,encoding",
    "file_content.from_path": "file_path,encoding",
    "file_content.open": "file_path",
}


def test_installed_e2b_public_parameter_inventory():
    observed = {}
    for family, classes in FAMILIES.items():
        signatures = []
        for cls in classes:
            signatures.append({
                name: ",".join(p for p in inspect.signature(fun).parameters if p not in ("self", "cls"))
                for name, fun in inspect.getmembers(cls, lambda f: inspect.isfunction(f) or inspect.ismethod(f))
                if not name.startswith("_")
            })
        sync, async_ = signatures
        for method in sync.keys() | async_.keys():
            a, b = sync.get(method, "-"), async_.get(method, "-")
            observed[f"{family}.{method}"] = a if a == b else f"{a}/{b}"
    assert observed == EXPECTED


def test_pop_recipe_helpers_match_upstream_arguments_but_return_local_type():
    from typing import get_type_hints
    from e2b.template.main import TemplateBuilder

    for method in ("remove", "rename", "make_dir", "make_symlink", "pip_install", "npm_install",
                   "bun_install", "apt_install", "git_clone"):
        native = getattr(TemplateBuilder, method)
        local = getattr(_recipe.TemplateRecipe, method)
        def parameters(fn):
            return [(name, p.kind, p.default) for name, p in inspect.signature(fn).parameters.items()]
        assert parameters(local) == parameters(native)
        assert get_type_hints(local) == {**get_type_hints(native), "return": _recipe.TemplateRecipe}
