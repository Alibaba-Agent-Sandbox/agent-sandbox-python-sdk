# 在 Sandbox 中运行命令、使用终端和传文件

通过 `client.Sandbox` 或 `client.AsyncSandbox` 获取实例。它们的 `commands`、`pty` 和 `files` 直接提供 E2B Python 2.51.0 的对象、返回类型和异常。两者都使用实例的 envd 访问令牌。云资源的凭据留在控制客户端，受保护业务端口使用单独的 `traffic_access_token`。

## 绑定已有连接

在 `main` 的 `0.0.1-preview` 中，`client.Sandbox.create` 和 `client.Sandbox.connect` 均使用所选 Team 的 Sandbox API Key。在官方地域端点，SDK 根据成功响应中的实例 ID、令牌、envd 版本和同地域域名绑定数据接口。下面的函数在已有实例中读取工作目录，`client` 采用使用指南中的凭据配置。连接已有实例可能恢复实例或延长其寿命。[配置凭据与创建实例](README.md)

```python
def read_workdir(client, sandbox_id, team_id):
    sb = client.Sandbox.connect(sandbox_id, team_id=team_id)
    return sb.commands.run("pwd").stdout
```

异步使用 `await client.AsyncSandbox.connect(sandbox_id, team_id=team_id)` 和 `await sb.commands.run("pwd")`。如果 SDK 无法从当前端点和响应域名确认路由，请向平台取得该实例可信的 envd 地址。也可在已取得创建或连接响应时直接绑定，整个绑定过程在本地完成。

```python
from agent_sandbox_sdk import CurrentSandboxConnection

def bind_existing(client, current_response, envd_url):
    current = CurrentSandboxConnection.from_response(current_response)
    return client.Sandbox(connection=current, envd_url=envd_url)
```

`current_response` 可以是现行服务的响应 JSON 字典，或 E2B 的 `Sandbox`／`SandboxDetail` 响应模型。它需包含 `sandboxID`、`domain`、`envdVersion` 和 `envdAccessToken`。手动绑定时，使用签名文件 URL 还需传入已确认的实例专属 `envd_direct_url`。现行响应本身不含管理所需的 Team 身份，如需清理自己创建的实例，可通过有该 Team 权限的客户端调用 `client.Sandbox.kill(sandbox_id, team_id=team_id)`。

## 命令与终端

下表使用 `sb` 表示已绑定的实例。各方法保留 E2B 的参数和默认值。异步实例的远端操作用 `await` 调用，本地计算的 `get_host`、`upload_url` 和 `download_url` 在两类实例上都同步返回。

| Python 调用 | 用途和结果 |
| --- | --- |
| `sb.is_running()` | 访问 envd 的健康接口。原生实现在 HTTP 502 时返回 `False`，其余错误按相应异常处理。 |
| `sb.get_host(port)` | 按已确认的实例端口路由计算主机名。访问业务服务前需取得相应访问权限。 |
| `sb.commands.run(cmd, ...)` | 前台返回 `CommandResult`，可读取 `stdout`、`stderr`、`exit_code`。非零退出抛 `CommandExitException`。`background=True` 返回进程句柄，`stdin=True` 开启输入。支持 `envs`、`cwd`、`user` 和输出回调。 |
| `sb.commands.list()` | 返回 `ProcessInfo` 列表，包含进程 ID、命令、参数和可用的工作目录等。 |
| `sb.commands.connect(pid)` | 连接已有进程的输出并返回命令句柄。异步形式可在连接时传 `on_stdout` 和 `on_stderr`。 |
| `sb.commands.send_stdin(pid, data)`、`sb.commands.close_stdin(pid)` | 写入文本或字节，随后可关闭标准输入发送 EOF。关闭标准输入要求 envd 至少为 0.5.2。 |
| `sb.commands.kill(pid)` | 终止指定进程。原生方法在进程未找到时返回 `False`。 |
| `sb.pty.create(size)`、`sb.pty.connect(pid)` | 创建或连接交互终端并返回句柄。尺寸使用 `e2b.PtySize(rows=24, cols=80)`。同步句柄用 `handle.wait(on_pty=callback)` 接收终端字节，异步创建或连接时须传 `on_data=callback`。 |
| `sb.pty.resize(pid, size)`、`sb.pty.send_stdin(pid, data)`、`sb.pty.kill(pid)` | 调整终端尺寸、向终端发送字节或关闭进程。 |

命令句柄提供 `wait()`、`disconnect()` 和 `kill()`。运行中断开输出后进程可以继续执行。普通命令句柄另可使用 `send_stdin()`、`close_stdin()`，终端输入通过 `sb.pty.send_stdin()`。同步后台命令将输出回调传给 `wait(on_stdout=..., on_stderr=...)`，异步后台命令将回调传给 `run` 或 `connect` 后再 `await handle.wait()`。

命令流和终端流的 `timeout` 以秒为单位，通常默认 60 秒。固定版本的同步流式调用保留 `request_timeout` 形参，流生命周期由 `timeout` 控制。异步调用还用 `request_timeout` 限制等待首个事件的时间。

## 文件与目录

| Python 调用 | 用途和结果 |
| --- | --- |
| `sb.files.read(path, format="text")` | `text` 返回 `str`，`bytes` 返回 `bytearray`，`stream` 返回读取流。同步用 `with` 或 `close()`，异步先 `await read(...)`，再用 `async with` 或 `aclose()` 释放。 |
| `sb.files.write(path, data)` | 向实例内的 `path` 写入文本、字节或已打开的文件对象，返回 `WriteInfo`。普通字符串会原样写入文件。 |
| `sb.files.write_files(files)` | 接受每项有 `path`、`data` 的列表，返回写入结果列表。多文件即时写入可能部分成功。 |
| `sb.files.list(path, depth=1)`、`sb.files.get_info(path)` | 返回目录条目的 `EntryInfo` 列表，或指定路径的单个 `EntryInfo`。 |
| `sb.files.exists(path)`、`sb.files.make_dir(path)` | `exists` 查询路径是否存在。`make_dir` 递归创建目录。杭州极速版 envd 0.5.2 对已存在的目录也可返回 `True`，该布尔值在此版本上无法区分首次创建与重复调用。 |
| `sb.files.rename(old_path, new_path)`、`sb.files.remove(path)` | 移动／重命名返回目的条目，删除成功返回 `None`。 |
| `sb.files.watch_dir(path, ...)` | 同步句柄用 `get_new_events()` 拉取事件并可 `stop()`。异步调用需提供 `on_event` 回调，以 `await handle.stop()` 停止监听。 |
| `sb.upload_url(path, ...)`、`sb.download_url(path, ...)` | 使用已确认的 `envd_direct_url` 在本地生成传输 URL。可设置 `user` 和签名期限 `use_signature_expiration`。杭州极速版 envd 0.5.2 的受保护实例要求请求同时携带该实例的 `X-Access-Token`。仅持有 URL 的接收方可能收到 403。 |

上传的传输方式由 E2B 根据真实版本和输入类型选择。envd 0.5.7 起可使用 octet-stream，旧版本走 multipart。上传时附带文件元数据要求 envd 至少为 0.6.2。目录监听打开 `recursive`、`include_entry`、`allow_network_mounts` 时，所需最低版本分别为 0.1.4、0.6.3、0.6.4。具体服务还需要提供这些能力。[阿里云极速版兼容说明](https://help.aliyun.com/zh/agent-sandbox/e2b-compatibility-explanation)

下面的示例从本机读取 `report.pdf`，在自己实例的可写 `/tmp` 目录中创建或覆盖两个文件，再将 PDF 下载到本机的 `downloaded.pdf`。

```python
from agent_sandbox_sdk import FileContent

with FileContent.open("report.pdf") as source:
    info = sb.files.write("/tmp/sdk-report.pdf", source)

payload = FileContent.from_base64("QQA=")
sb.files.write("/tmp/sdk-example.bin", payload)

with sb.files.read(info.path, format="stream") as chunks:
    with open("downloaded.pdf", "wb") as output:
        for chunk in chunks:
            output.write(chunk)
```

`FileContent.from_path(path)` 和 `from_base64(content)` 默认返回 `bytes`。指定 `encoding="ascii"` 或 `"utf-8"` 可取得文本，并保留换行。证书的同名 API 字段可以直接接收准备好的 PEM 文本。大文件用 `open` 管理单个本地流，异步上传时让该流保持打开直至 `await` 结束。

为已有自定义域名更换证书时，`cert_config` 会整体替换。完整示例包含证书名称、证书链和匹配的私钥。[使用本地 PEM 文件更新证书](README.md#从本地文件上传或更新证书)

## envd 协议与 SDK 入口

对接现有 envd 服务时，可用下表核对数据 OpenAPI 0.6.1 的 HTTP 和 Connect RPC，以及每条路由对应的 Python 入口。

| 数据路由 | 在 SDK 中的调用 |
| --- | --- |
| `POST /filesystem.Filesystem/Stat` | `files.exists`、`files.get_info` |
| `POST /filesystem.Filesystem/MakeDir` | `files.make_dir` |
| `POST /filesystem.Filesystem/Move` | `files.rename` |
| `POST /filesystem.Filesystem/ListDir` | `files.list` |
| `POST /filesystem.Filesystem/Remove` | `files.remove` |
| `POST /filesystem.Filesystem/WatchDir` | 异步 `files.watch_dir` 流 |
| `POST /filesystem.Filesystem/CreateWatcher` | 同步 `files.watch_dir` |
| `POST /filesystem.Filesystem/GetWatcherEvents` | 同步 `WatchHandle.get_new_events` |
| `POST /filesystem.Filesystem/RemoveWatcher` | 同步 `WatchHandle.stop` |
| `POST /process.Process/List` | `commands.list` |
| `POST /process.Process/Start` | `commands.run`、`pty.create` |
| `POST /process.Process/Connect` | `commands.connect`、`pty.connect` |
| `POST /process.Process/Update` | `pty.resize` |
| `POST /process.Process/SendInput` | `commands.send_stdin`、`pty.send_stdin` |
| `POST /process.Process/CloseStdin` | `commands.close_stdin`、命令句柄的 `close_stdin` |
| `POST /process.Process/SendSignal` | `commands.kill`、`pty.kill`、进程句柄的 `kill` |
| `GET /health` | `is_running` |
| `GET /files`、`POST /files` | `files.read`、`files.write`、`files.write_files`。E2B 将上传结果解析为 `WriteInfo`；其 `from_dict` 也可在本地解析结果。 |
| `POST /process.Process/StreamInput` | 固定 E2B 基础包未公开流式输入入口。 |
| `GET /metrics`、`GET /envs` | envd 端点，固定 E2B 基础包未提供对应公开调用。 |
| `POST /init`、`POST /freeze`、`POST /unfreeze` | 实例编排端点；SDK 的 Sandbox 创建、暂停、连接均遵循控制服务的合同。 |
| `POST /files/compose` | envd 文件拼接端点；固定 E2B 基础包未提供对应公开调用。 |
