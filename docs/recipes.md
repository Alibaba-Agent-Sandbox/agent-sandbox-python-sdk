# 用配方定义模板

镜像、构建步骤、启动命令和就绪条件合起来构成一个模板配方。编写配方在本机完成，调用 [Template.create](template.md#templatecreate) 时才向云端提交。镜像能否拉取、构建步骤能否执行，由所选地域、镜像和授权决定。需要先配置云凭据或清理资源时，见[从镜像创建模板并启动沙箱](template-to-sandbox.md)。

## 构建一个 Python 服务

下面的程序可以在安装本版 SDK 后直接运行。它构造配方，并打印容器中将执行的就绪检查，无需发出管理请求。镜像构建时会安装 HTTP 检查需要的 curl 和 grep。

```python
from agent_sandbox_sdk import AgentSandbox, wait_for_url

client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com")
builder = client.Template()
recipe = (
    builder.from_python_image("3.12-slim")
    .apt_install(["curl", "grep"], no_install_recommends=True)
    .make_dir("/srv/demo", mode=0o755)
    .set_workdir("/srv/demo")
    .run_cmd("printf 'ready' > index.html")
)
ready = wait_for_url("http://127.0.0.1:8080/")
print(ready.get_cmd())
config = recipe.set_start_cmd("python -m http.server 8080", ready)
```

输出为 `curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8080/ | grep -q "200"`。这个检查在沙箱中执行。

在[完整示例](template-to-sandbox.md)中，使用目标地域的 `client`，将上述配方放到创建模板之前，并把创建调用改成下面这样。保留后续等待和清理步骤。

```python
created = client.Template.create(name, team_id=team, build_config=config)
template_id = created.template.template_id
print(template_id, created.api_metadata.request_id)
```

异步时用 `client.AsyncTemplate()` 构造配方，配方方法仍在本地同步执行。提交时用 `await client.AsyncTemplate.create(name, team_id=team, build_config=config)`。创建成功返回模板详情和请求 ID。构建结果请看模板状态。

## 选择基础镜像

以下方法都返回可继续添加步骤的 `TemplateRecipe`。镜像名、标签和认证字段均为字符串。标签非必填，括号中为默认值。

| 方法 | 镜像和入参 |
| --- | --- |
| `builder.from_image(image, username=None, password=None)` | 必填完整镜像名。仓库用户名和密码按填写情况提交。Layer 使用仓库认证时应提供两项。请从密钥管理服务读取 |
| `builder.from_debian_image(variant="stable")` | `debian:stable` |
| `builder.from_ubuntu_image(variant="latest")` | `ubuntu:latest` |
| `builder.from_fedora_image(variant="44")` | `fedora:44` |
| `builder.from_alpine_image(variant="3.24")` | `alpine:3.24` |
| `builder.from_arch_image(variant="latest")` | `archlinux:latest` |
| `builder.from_python_image(version="3")` | `python:3` |
| `builder.from_node_image(variant="lts")` | `node:lts` |
| `builder.from_bun_image(variant="latest")` | `oven/bun:latest` |
| `builder.from_base_image()` | 无入参，使用 `e2bdev/base` |

## 添加构建步骤

每次调用都会在当前配方末尾追加步骤，并返回同一 `TemplateRecipe`。请按依赖顺序调用。路径是镜像中的位置，支持 `str` 或 `pathlib.Path`。`packages` 是字符串或字符串列表，`user` 是执行该步骤的用户名或 UID 字符串。布尔开关和其他带默认值的参数非必填。命令和包名请使用可信内容。

| 方法 | 输入与效果 |
| --- | --- |
| `recipe.run_cmd(command, user=None)` | 必填命令字符串或字符串列表。多条命令用 `&&` 连接 |
| `recipe.set_workdir(workdir)` | 必填工作目录，添加 WORKDIR |
| `recipe.set_user(user)` | 必填用户，添加 USER |
| `recipe.set_envs(envs)` | 必填 `dict[str, str]`，添加 ENV，空字典不产生步骤 |
| `recipe.remove(path, force=False, recursive=False, user=None)` | 必填路径或路径列表，执行 rm，可启用强制或递归删除 |
| `recipe.rename(src, dest, force=False, user=None)` | 必填源和目标路径，执行 mv |
| `recipe.make_dir(path, mode=None, user=None)` | 必填路径或路径列表，执行 mkdir -p。权限为整数，例如 `0o750`。0 省略权限选项 |
| `recipe.make_symlink(src, dest, user=None, force=False)` | 必填源和链接路径，执行 ln -s |
| `recipe.pip_install(packages=None, g=True)` | 默认以 root 执行 pip install，包名省略时安装当前目录。`g=False` 使用 --user |
| `recipe.npm_install(packages=None, g=False, dev=False)` | npm install，可启用全局安装或 --save-dev |
| `recipe.bun_install(packages=None, g=False, dev=False)` | bun install，可启用全局安装或 --dev |
| `recipe.apt_install(packages, no_install_recommends=False, fix_missing=False)` | 必填软件包。以 root 更新 apt 索引并安装 |
| `recipe.git_clone(url, path=None, branch=None, depth=None, user=None)` | 必填仓库 URL 字符串。可指定目录、分支字符串和整数深度。省略空目录、空分支和零深度 |

## 配置 MCP 和开发容器

镜像需要预装对应命令和依赖，构建时需要能够访问软件源。下载 MCP 服务后还需配置网关启动命令。开发容器目录指镜像中的工作区。

| 方法 | 输入与结果 |
| --- | --- |
| `recipe.add_mcp_server(servers)` | 必填服务名字符串或字符串列表。追加 root 用户的 `mcp-gateway pull` 步骤，返回当前配方 |
| `recipe.beta_dev_container_prebuild(devcontainer_directory)` | 必填工作区路径。追加 root 用户的 `devcontainer build` 步骤，返回当前配方 |
| `recipe.beta_set_dev_container_start(devcontainer_directory)` | 必填工作区路径。设置 `devcontainer up` 启动命令并检查 `/devcontainer.up`，返回 `FinalTemplateRecipe`。镜像需要 sudo 及 `/prepare-exec.sh` |

## 设置启动命令和就绪条件

`recipe.set_start_cmd(start_cmd, ready_cmd)` 同时设置启动命令字符串和就绪条件。`recipe.set_ready_cmd(ready_cmd)` 只设置就绪条件。两者都返回新的 `FinalTemplateRecipe`，应把返回值传给 `build_config`。可直接传入检查命令字符串，也可以从 `agent_sandbox_sdk` 导入下表的函数，返回 `ReadyCmd`。调用 `get_cmd()` 可以查看底层命令。

| 方法 | 输入和检查方式 |
| --- | --- |
| `wait_for_port(port: int)` | 使用 ss 检查指定 TCP 或 UDP 端口是否已有监听 |
| `wait_for_file(filename: str)` | 检查指定路径是否为普通文件 |
| `wait_for_process(process_name: str)` | 使用 pgrep 按进程名模式匹配 |
| `wait_for_timeout(timeout: int)` | 输入毫秒数，生成 sleep 命令，按整秒向下取整且至少 1 秒。延迟结束不保证服务已就绪 |
| `wait_for_url(url: str, status_code: int = 200)` | 使用 curl 和 grep 检查 HTTP 状态码，例如 `wait_for_url("http://127.0.0.1:8080/", 200)` |
