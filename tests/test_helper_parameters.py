"""The installed SDK must expose control and local helper methods and its entire parameter list."""
import inspect

from agent_sandbox_sdk import _pagination, _recipe
from agent_sandbox_sdk.files import FileContent

FAMILIES = {
    "paginator": (_pagination.CloudPaginator, _pagination.AsyncCloudPaginator),
    "template": (_recipe.TemplateBuilder, _recipe.TemplateBuilder),
    "recipe": (_recipe.TemplateRecipe, _recipe.TemplateRecipe),
    "file_content": (FileContent, FileContent),
}

# A slash separates the synchronous and asynchronous parameters when they differ.
EXPECTED = {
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


def test_installed_control_helper_parameter_inventory():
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
