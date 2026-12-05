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
def bind_existing(client, connection, envd_version, envd_url, direct_url):
    return client.Sandbox(connection=connection, envd_version=envd_version,
                          envd_url=envd_url, envd_direct_url=direct_url)
```

`connection` 传创建或连接实例取得的 `sb.result`，类型是 `SandboxConnectionResult`。实例 ID 和数据令牌分别从 `connection.sandbox.sandbox_id` 和 `connection.sandbox.access_token` 读取。`envd_version` 使用实例实际报告的版本。手动绑定时，使用签名文件 URL 还需传入已确认的实例专属 `envd_direct_url`。现行响应本身不含管理所需的 Team 身份，如需清理自己创建的实例，可通过有该 Team 权限的客户端调用 `client.Sandbox.kill(sandbox_id, team_id=team_id)`。

两个独立的 Python 进程可以协作使用同一实例。创建方先用 `sb.files.write(path, data)` 写入文件，将 Team ID、实例 ID 和实例内路径交给协作者。协作者用自己的已授权客户端调用 `client.Sandbox.connect(sandbox_id, team_id=team_id)`，随后读取文件、处理数据并写回结果。创建方可用原句柄回读结果，并在所有协作者结束后调用 `sb.kill()`。每个进程分别取得该实例的数据连接。

文件上传、批量写入和目录监听都有完整的 Python 示例。逐方法参考列出了参数、回调差异、版本条件和实际调用结果。[可运行示例](../examples/README.md) · [数据方法参考](preview-methods.md#sandbox-数据方法)

## 命令与终端

下表使用 `sb` 表示已绑定的实例。各方法保留 E2B 的参数和默认值。异步实例的远端操作用 `await` 调用，本地计算的 `get_host`、`upload_url` 和 `download_url` 在两类实例上都同步返回。

| Python 调用 | 用途和结果 |
| --- | --- |
| `sb.is_running()` | 访问 envd 的健康接口。原生实现在 HTTP 502 时返回 `False`，其余错误按相应异常处理。 |
| `sb.get_host(port)` | 按已确认的实例端口路由计算主机名。使用实例令牌访问 49983 的 `/health` 时，杭州 0.5.2 返回过 200，0.6.1 返回过 204。业务端口使用该实例的业务访问策略。 |
| `sb.commands.run(cmd, ...)` | 前台返回 `CommandResult`，可读取 `stdout`、`stderr`、`exit_code`。非零退出抛 `CommandExitException`。`background=True` 返回进程句柄，`stdin=True` 开启输入。支持 `envs`、`cwd`、`user` 和输出回调。 |
| `sb.commands.list()` | 返回 `ProcessInfo` 列表，包含进程 ID、命令、参数和可用的工作目录等。 |
| `sb.commands.connect(pid)` | 连接已有进程的输出并返回命令句柄。异步形式可在连接时传 `on_stdout` 和 `on_stderr`。 |
| `sb.commands.send_stdin(pid, data)`、`sb.commands.close_stdin(pid)` | 写入文本或字节，随后可关闭标准输入发送 EOF。关闭标准输入要求 envd 至少为 0.5.2。 |
| `sb.commands.kill(pid)` | 终止指定进程。原生方法在进程未找到时返回 `False`。 |
| `sb.pty.create(size)`、`sb.pty.connect(pid)` | 创建或连接交互终端并返回句柄。尺寸使用 `e2b.PtySize(rows=24, cols=80)`。同步句柄用 `handle.wait(on_pty=callback)` 接收终端字节，异步创建或连接时须传 `on_data=callback`。 |
| `sb.pty.resize(pid, size)`、`sb.pty.send_stdin(pid, data)`、`sb.pty.kill(pid)` | 调整终端尺寸、向终端发送字节或关闭进程。 |

命令句柄提供 `wait()`、`disconnect()` 和 `kill()`。运行中断开输出后进程可以继续执行。命令来源的句柄支持 `send_stdin()` 和 `close_stdin()`。PTY 来源的句柄调用这两个方法会在本地抛出 `SandboxException`。终端输入通过 `sb.pty.send_stdin(pid, data)` 发送。同步后台命令将文本输出回调传给 `handle.wait(on_stdout=..., on_stderr=...)`。异步后台命令将回调传给 `run` 或 `connect` 后再 `await handle.wait()`。异步 PTY 的 `on_data` 回调接收字节。

命令流和终端流的 `timeout` 以秒为单位，通常默认 60 秒。同步流式调用保留 `request_timeout` 形参，流的期限由 `timeout` 控制。异步调用还用 `request_timeout` 限制等待首个事件的时间。从工作站访问杭州的 base 或二代 Linux 实例时，命令流和终端流都可能在取得句柄前超时或断开连接。在杭州地域内通过公网 TLS 使用这两类实例，均能取得终端句柄并完成文件写入。一次工作站实测中，后台命令仍在运行时，同一 Python 进程里的 `commands.list()` 超时，另一个连接同一实例的 Python 进程按 PID 查到了它。处理已启动的任务时，可用已知 PID 核实进程是否仍在运行。

## 文件与目录

| Python 调用 | 用途和结果 |
| --- | --- |
| `sb.files.read(path, format="text")` | `text` 返回 `str`，`bytes` 返回 `bytearray`，`stream` 返回读取流。同步用 `with` 或 `close()`，异步先 `await read(...)`，再用 `async with` 或 `aclose()` 释放。 |
| `sb.files.write(path, data)` | 向实例内的 `path` 写入文本、字节或已打开的文件对象，返回 `WriteInfo`。普通字符串会原样写入文件。 |
| `sb.files.write_files(files)` | 接受每项有 `path`、`data` 的列表，返回写入结果列表。批量上传中途失败时，请分别核对各目标路径。异步 octet-stream 模式下，其余上传可能仍在运行。 |
| `sb.files.list(path, depth=1)`、`sb.files.get_info(path)` | 返回目录条目的 `EntryInfo` 列表，或指定路径的单个 `EntryInfo`。 |
| `sb.files.exists(path)`、`sb.files.make_dir(path)` | `exists` 查询路径是否存在。`make_dir` 递归创建目录。杭州极速版 envd 0.5.2 对已存在的目录也可返回 `True`，0.6.1 同步和异步均在首次创建时返回 `True`、重复创建时返回 `False`。 |
| `sb.files.rename(old_path, new_path)`、`sb.files.remove(path)` | 移动／重命名返回目的条目，删除成功返回 `None`。 |
| `sb.files.watch_dir(path, ...)` | 同步句柄用 `get_new_events()` 拉取事件并可 `stop()`。异步调用需提供 `on_event` 回调，以 `await handle.stop()` 停止监听。 |
| `sb.upload_url(path, ...)`、`sb.download_url(path, ...)` | 使用已确认的 `envd_direct_url` 在本地生成传输 URL。可设置 `user` 和签名期限 `use_signature_expiration`。杭州 envd 0.5.2 和 0.6.1 的受保护实例仅凭 URL 返回 403。携带同一实例的 `X-Access-Token` 后，下载均返回 200，上传分别返回 201 和 200，均可读回原字节。 |

等待文件时，先注册监听再触发写入，并为等待设置期限。杭州 envd 0.5.2 的异步监听可以收到首写和覆盖事件，也曾在文件已写入后未及时收到事件。到期后按目标路径读取文件，可核对业务产物是否已就绪。

对 `format="stream"` 的下载，显式的 `request_timeout` 限制整次传输。异步接口还可用 `stream_idle_timeout` 限制等待响应头或下一块数据的时间，每收到一块重新计时，传 `0` 关闭此空闲超时。同步接口由传输层管理空闲读取超时，忽略单次调用传入的 `stream_idle_timeout`。

上传时，envd 从 0.5.7 起支持 octet-stream 和 gzip。默认情况下，打开的文件对象在可用时使用 octet-stream，旧版本使用未压缩 multipart。杭州二代 Linux 模板的 envd 0.6.1 可同步或异步上传单个或批量文件，并保留原始字节。下载时 `gzip=True` 表示接受压缩，该环境也会返回未压缩内容。

在 `files.write` 和 `files.write_files` 中，E2B 2.51.0 以每个上传请求为单位处理 `request_timeout`。传入内存中的字符串或字节时，它限制缓冲上传的总时长。打开的文件对象经 octet-stream 上传时，E2B 关闭该请求的客户端总时限。multipart 中含打开的二进制文件时也会关闭总时限。只含文本文件对象时，multipart 会先读取内容再应用缓冲上传的超时。批量 octet-stream 上传会为每个文件分别发出请求。

E2B 对非空文件 `metadata` 要求 envd 至少 0.6.2，阿里云极速版的兼容说明将自定义文件元数据列为未支持。目录监听打开 `recursive`、`include_entry`、`allow_network_mounts` 所需的最低版本分别为 0.1.4、0.6.3、0.6.4。在 0.6.1，写入非空文件元数据或要求监听条目信息、网络挂载事件都触发客户端的版本检查。[阿里云极速版兼容说明](https://help.aliyun.com/zh/agent-sandbox/e2b-compatibility-explanation)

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

`FileContent.from_path(path)` 和 `from_base64(content)` 默认返回 `bytes`。指定 `encoding="ascii"` 或 `"utf-8"` 可取得文本，并保留换行。大文件可用 `FileContent.open` 打开本地二进制流，异步上传时让该流保持打开直至 `await` 结束。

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
