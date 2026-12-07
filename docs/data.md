# 在 Sandbox 中运行命令、使用终端和传文件

在已开放该版本 API 的标准地域，`client.Sandbox.create(...)` 和 `client.Sandbox.connect(...)` 返回的实例可以直接运行命令、传文件和打开终端。SDK 会查询实例内的 envd 版本，据此选用兼容的文件传输方式和监听选项。云资源管理使用 RAM 身份。上述数据操作使用该实例的 envd 令牌，受保护的业务端口使用单独的流量令牌。

## 在已有实例中执行命令

```python
sb = client.Sandbox.connect(sandbox_id, team_id=team_id)
sb.files.write("/tmp/message.txt", "ready\n")
result = sb.commands.run("cat /tmp/message.txt")
print(result.stdout, end="")
```

要保留这个实例供之后使用，请保留其 ID。`connect` 可以恢复已暂停的实例。若这是你创建的临时实例，用完后可通过 `sb.kill()` 释放。各方法的输入、返回类型和实际运行结果可在示例中查看。[数据方法示例](data-examples.md)

## 二代实例的文件输入和返回值

下面的输入和输出来自杭州同一个二代实例（envd 0.6.1），使用 0.0.1 安装包。示例在实例内已有的 `/tmp/target-sdk-docs` 目录操作。写入四个字节后，`WriteInfo` 给出远端文件名和路径。

```python
print(repr(sb.files.write("/tmp/target-sdk-docs/doc.bin", b"A\x00\xff\n", request_timeout=8)))
```

```text
WriteInfo(name='doc.bin', type=<FileType.FILE: 'file'>, path='/tmp/target-sdk-docs/doc.bin', metadata=None)
```

以 `format="bytes"` 读出同一文件，结果类型为 `bytearray`。其中的零字节、`0xff` 和换行符都保留。

```python
print(repr(sb.files.read("/tmp/target-sdk-docs/doc.bin", format="bytes", request_timeout=8)))
```

```text
bytearray(b'A\x00\xff\n')
```

其他命令、终端和文件示例也提供同次运行的输入和输出。[二代实例数据方法示例](data-examples.md)

## 命令与终端

下表使用 `sb` 表示已经连接的实例。各方法保留 E2B 的参数和默认值。异步实例的远端操作用 `await` 调用，本地计算的 `get_host`、`upload_url` 和 `download_url` 在两类实例上都同步返回。

| Python 调用 | 用途和结果 |
| --- | --- |
| `sb.is_running()` | 访问 envd 的健康接口。网关返回 502 时得到 `False`，认证失败或请求超时会抛出异常。 |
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
| `sb.files.write_files(files)` | 接受每项有 `path`、`data` 的列表，返回写入结果列表。批量上传中途出错时，已写入的文件可能保留，请逐个核对目标路径。 |
| `sb.files.list(path, depth=1)`、`sb.files.get_info(path)` | 返回目录条目的 `EntryInfo` 列表，或指定路径的单个 `EntryInfo`。 |
| `sb.files.exists(path)`、`sb.files.make_dir(path)` | `exists` 查询路径是否存在。`make_dir` 递归创建目录。杭州二代 envd 0.6.1 首次创建返回 `True`，重复创建同一目录返回 `False`。 |
| `sb.files.rename(old_path, new_path)`、`sb.files.remove(path)` | 移动／重命名返回目的条目，删除成功返回 `None`。 |
| `sb.files.watch_dir(path, ...)` | 同步句柄用 `get_new_events()` 拉取事件并可 `stop()`。异步调用需提供 `on_event` 回调，以 `await handle.stop()` 停止监听。 |
| `sb.upload_url(path, ...)`、`sb.download_url(path, ...)` | 生成外部程序可以使用的文件传输 URL。可设置 `user` 和签名期限 `use_signature_expiration`。在受保护的二代实例上，使用签名链接的程序还需向该实例提供自己的 `X-Access-Token`。使用 `sb.files` 时，SDK 会自动附上实例令牌。 |

上传时，SDK 根据实例的 envd 版本和输入类型选择传输方式。在杭州二代实例的 envd 0.6.1 上，单个和批量文件都可上传。请求压缩下载时，服务也可以返回未压缩的内容。

在极速版上传文件时请省略自定义 `metadata`。监听子目录（`recursive=True`）需要 envd 0.1.4 或更高版本。要在事件中包含条目信息（`include_entry=True`）或监听网络挂载点（`allow_network_mounts=True`），分别需要至少 0.6.3 和 0.6.4。在 0.6.1 上启用这两个选项会抛出 `TemplateException`，也请确认地域服务对这些选项的支持。[阿里云极速版兼容说明](https://help.aliyun.com/zh/agent-sandbox/e2b-compatibility-explanation)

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

`FileContent.from_path(path)` 和 `from_base64(content)` 默认返回 `bytes`。指定 `encoding="ascii"` 或 `"utf-8"` 可取得文本，并保留换行。大文件用 `FileContent.open` 管理单个本地流，异步上传时让该流保持打开直至 `await` 结束。

## 手动指定已有实例的连接信息

在自定义网关上，或 SDK 暂时无法确认实例的 envd 版本时，资源创建或连接仍可能已经成功。`sb.sandbox_id` 可用于查询或释放实例。`commands`、`files`、`pty` 如果抛出 `DataConnectionUnavailable`，可从异常的 `missing_fields` 查看缺少的信息。

已有该实例的真实 envd 版本、可信 HTTPS 地址和完整连接结果时，可显式指定连接信息。下面的写法复用已有实例。

```python
data = client.Sandbox(
    connection=sb.result,
    envd_version=envd_version,
    envd_url=envd_url,
)
print(data.commands.run("pwd").stdout, end="")
```

异步使用 `client.AsyncSandbox(...)` 及 `await data.commands.run(...)`。手动配置时如需生成给其他程序使用的上传或下载链接，还应传入可直达该实例的 `envd_direct_url`。
