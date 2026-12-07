# 在 Sandbox 中运行命令、使用终端和传文件

从标准地域地址调用 `client.Sandbox.create()` 或 `client.Sandbox.connect()` 后，返回的实例可以直接使用 `commands`、`files` 和 `pty`。这三个入口保留 E2B Python 2.51.0 的参数和返回类型。SDK 自动取得运行在实例内的文件与命令服务（envd）的版本和访问令牌。[配置凭据与创建实例](README.md)

## 在已有实例中执行命令

```python
sb = client.Sandbox.connect(sandbox_id, team_id=team_id)
result = sb.commands.run("pwd")
print(result.stdout, end="")
```

异步代码使用 `sb = await client.AsyncSandbox.connect(sandbox_id, team_id=team_id)`，随后调用 `await sb.commands.run("pwd")`。重连可能恢复已暂停的实例或延长其运行时间。其他进程也可以用自己的授权凭据连接同一个实例，按实例内的路径共享文件。由实例创建方在所有进程用完后调用 `sb.kill()`。[文件、批处理和终端示例](../examples/README.md)

## 命令与终端

异步实例的命令、文件读写和终端操作使用 `await`。`get_host`、`upload_url` 和 `download_url` 在同步、异步实例上都直接返回字符串。

| Python 调用 | 用途和结果 |
| --- | --- |
| `sb.is_running()` | 检查实例内的命令与文件服务是否可访问。网关返回 502 时得到 `False`，认证失败或请求超时会抛出异常。 |
| `sb.get_host(port)` | 返回指定端口的主机名。访问实例中运行的受保护业务服务时，使用该实例的 `traffic_access_token`。 |
| `sb.commands.run(cmd, ...)` | 前台返回 `CommandResult`，可读取 `stdout`、`stderr`、`exit_code`。非零退出抛 `CommandExitException`。`background=True` 返回进程句柄，`stdin=True` 开启输入。支持 `envs`、`cwd`、`user` 和输出回调。 |
| `sb.commands.list()` | 返回 `ProcessInfo` 列表，包含进程 ID、命令、参数和可用的工作目录等。 |
| `sb.commands.connect(pid)` | 连接已有进程的输出并返回命令句柄。异步形式可在连接时传 `on_stdout` 和 `on_stderr`。 |
| `sb.commands.send_stdin(pid, data)`、`sb.commands.close_stdin(pid)` | 写入文本或字节，随后可关闭标准输入发送 EOF。关闭标准输入要求 envd 至少为 0.5.2。 |
| `sb.commands.kill(pid)` | 终止指定进程。找不到进程时返回 `False`。 |
| `sb.pty.create(size)`、`sb.pty.connect(pid)` | 创建或连接交互终端并返回句柄。尺寸使用 `e2b.PtySize(rows=24, cols=80)`。同步句柄用 `handle.wait(on_pty=callback)` 接收终端字节，异步创建或连接时须传 `on_data=callback`。 |
| `sb.pty.resize(pid, size)`、`sb.pty.send_stdin(pid, data)`、`sb.pty.kill(pid)` | 调整终端尺寸、向终端发送字节或关闭进程。 |

命令句柄提供 `wait()`、`disconnect()` 和 `kill()`。运行中断开输出后进程可以继续执行。命令来源的句柄支持 `send_stdin()` 和 `close_stdin()`。PTY 来源的句柄调用这两个方法会在本地抛出 `SandboxException`。终端输入通过 `sb.pty.send_stdin(pid, data)` 发送。同步后台命令将文本输出回调传给 `handle.wait(on_stdout=..., on_stderr=...)`。异步后台命令将回调传给 `run` 或 `connect` 后再 `await handle.wait()`。异步 PTY 的 `on_data` 回调接收字节。

命令流和终端流的 `timeout` 以秒为单位，通常默认 60 秒。同步流式调用保留 `request_timeout` 形参，流的期限由 `timeout` 控制。异步调用还用 `request_timeout` 限制等待首个事件的时间。从工作站连接杭州实例时，后台命令或终端可能超时。已启动的进程可能继续运行。若保留了 PID，可用另一个已连接到同一实例的客户端调用 `commands.list()` 核实，再决定是否重新执行。

## 文件与目录

| Python 调用 | 用途和结果 |
| --- | --- |
| `sb.files.read(path, format="text")` | `text` 返回 `str`，`bytes` 返回 `bytearray`，`stream` 返回读取流。同步用 `with` 或 `close()`，异步先 `await read(...)`，再用 `async with` 或 `aclose()` 释放。 |
| `sb.files.write(path, data)` | 向实例内的 `path` 写入文本、字节或已打开的文件对象，返回 `WriteInfo`。普通字符串会原样写入文件。 |
| `sb.files.write_files(files)` | 接受每项有 `path`、`data` 的列表，返回写入结果列表。批量上传中途失败时，请分别核对各目标路径。异步 octet-stream 模式下，其余上传可能仍在运行。 |
| `sb.files.list(path, depth=1)`、`sb.files.get_info(path)` | 返回目录条目的 `EntryInfo` 列表，或指定路径的单个 `EntryInfo`。 |
| `sb.files.exists(path)`、`sb.files.make_dir(path)` | `exists` 查询路径是否存在。`make_dir` 递归创建目录。在杭州二代 envd 0.6.1 上，首次创建返回 `True`、重复创建同一目录返回 `False`，同步和异步一致。若仍使用旧实例，envd 0.5.2 对已有目录也可能返回 `True`。 |
| `sb.files.rename(old_path, new_path)`、`sb.files.remove(path)` | 移动／重命名返回目的条目，删除成功返回 `None`。 |
| `sb.files.watch_dir(path, ...)` | 同步句柄用 `get_new_events()` 拉取事件并可 `stop()`。异步调用需提供 `on_event` 回调，以 `await handle.stop()` 停止监听。 |
| `sb.upload_url(path, ...)`、`sb.download_url(path, ...)` | 生成外部程序可用的文件传输 URL，可设置 `user` 和签名有效期 `use_signature_expiration`。对受保护的杭州实例，外部程序还需在请求头 `X-Access-Token` 中提供同一实例的 envd 令牌。使用 `sb.files` 时 SDK 自动提供令牌。 |

等待文件时，先注册监听再触发写入，并为等待设置期限。若未及时收到事件，可按目标路径读取文件，确认写入是否已经完成。

对 `format="stream"` 的下载，显式的 `request_timeout` 限制整次传输。异步接口还可用 `stream_idle_timeout` 限制等待响应头或下一块数据的时间，每收到一块重新计时，传 `0` 关闭此空闲超时。同步接口由传输层管理空闲读取超时，忽略单次调用传入的 `stream_idle_timeout`。

上传时，envd 从 0.5.7 起支持 octet-stream 和 gzip。默认情况下，打开的文件对象在可用时使用 octet-stream，旧版本使用未压缩 multipart。杭州二代 Linux 模板的 envd 0.6.1 可同步或异步上传单个或批量文件，并保留原始字节。下载时 `gzip=True` 表示接受压缩，该环境也会返回未压缩内容。

在 `files.write` 和 `files.write_files` 中，E2B 2.51.0 以每个上传请求为单位处理 `request_timeout`。传入内存中的字符串或字节时，它限制缓冲上传的总时长。打开的文件对象经 octet-stream 上传时，E2B 关闭该请求的客户端总时限。multipart 中含打开的二进制文件时也会关闭总时限。只含文本文件对象时，multipart 会先读取内容再应用缓冲上传的超时。批量 octet-stream 上传会为每个文件分别发出请求。

写入时请省略自定义文件 `metadata`。极速版将它列为未支持。普通文件读写和目录监听可继续使用。监听子目录（`recursive=True`）需要 envd 0.1.4 或更高版本。监听事件包含条目详情（`include_entry=True`）和网络挂载点（`allow_network_mounts=True`）分别要求至少 0.6.3 和 0.6.4。在 0.6.1 上开启其中任一项会抛出 `TemplateException`。更高版本能否使用这些选项还取决于地域服务。[阿里云极速版兼容说明](https://help.aliyun.com/zh/agent-sandbox/e2b-compatibility-explanation)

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

<a id="绑定已有连接"></a>

## 手动指定实例地址

使用自定义网关时，SDK 可能无法从地域地址识别实例内的 envd。此时可以用 `sb.result` 和服务提供方确认的实例信息重新建立本地连接。版本和地址都须属于同一个实例。签名文件链接还需要能从调用方直接访问该实例的 `envd_direct_url`。

```python
data = client.Sandbox(
    connection=sb.result,
    envd_version=envd_version,
    envd_url=envd_url,
    envd_direct_url=envd_direct_url,
)
print(data.commands.run("pwd").stdout, end="")
```

手动连接只使用已有的实例，需释放自己创建的实例时，调用 `client.Sandbox.kill(sandbox_id, team_id=team_id)`。
