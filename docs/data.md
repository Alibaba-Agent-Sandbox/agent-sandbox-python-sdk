# 在 Sandbox 中运行命令、使用终端和传文件

本页使用运行 envd 的模板。请先[安装 E2B 插件](client-options.md#为沙箱选择数据面插件)，并在客户端或创建、连接实例时选择 `E2BPlugin()`。模板使用其他业务服务时，请[选择对应的数据面插件](client-options.md#为沙箱选择数据面插件)。

客户端的 `request_timeout` 可设为秒数，创建或连接时覆盖后会成为新句柄的数据默认值。对已有句柄调用 `sb.connect(request_timeout=...)`，本次控制请求和需要时的版本探测分别使用该值，后续数据请求仍使用原默认值。版本探测的超时上限为 5 秒，传 0 时探测仍使用 5 秒。可用 `proxy` 配置 HTTP 或 SOCKS5 代理、用 `logger` 接收日志。实例 HTTP 使用 `api_headers` 的 `User-Agent`，RPC 保留协议客户端的标识。控制面使用自己的凭据。

通过 `Sandbox.create(...)` 或 `Sandbox.connect(...)` 取得实例后，插件使用该实例的访问令牌与服务返回的 envd 版本建立数据连接。如果仅缺版本且已有可信地址，插件会请求实例的 `/health`。未取得版本时仍可管理实例。运行命令、传文件和打开终端需要可用的数据连接。

## 在已有实例中执行命令

```python
from agent_sandbox_e2b import E2BPlugin

sb = client.Sandbox.connect(sandbox_id, team_id=team_id, data_plane=E2BPlugin())
sb.files.write("/tmp/message.txt", "ready\n")
result = sb.commands.run("cat /tmp/message.txt")
print(result.stdout, end="")
```

保留 `sb.sandbox_id` 可在之后用 `connect` 重连。自己创建的临时实例用完后，用 `sb.kill()` 释放。[各方法的输入和运行输出](data-examples.md)

## 二代实例的文件输入和返回值

下面的输入和输出来自杭州同一个二代实例（envd 0.6.1），采自拆分前的 0.0.1 安装包。示例在实例内已有的 `/tmp/target-sdk-docs` 目录操作。写入四个字节后，`WriteInfo` 给出远端文件名和路径。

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

## 命令与终端

需要指定实例内用户时传 `user="guest"`。在 envd 0.4.0 之前，省略用户时客户端使用默认用户名，显式传 `user=""` 会省略用户名。从 0.4.0 起，未指定用户由实例决定。

`commands.run` 和 `pty.create` 均接受 `cwd`，用于指定实例内的工作目录。传 `None` 或省略时不发送，`""` 按空字符串发送，`"/tmp"` 指定目录。

```python
from e2b import PtySize

result = sb.commands.run("pwd", cwd="/tmp")
print(result.stdout, end="")
term = sb.pty.create(PtySize(rows=24, cols=80), cwd="/tmp")
try:
    sb.pty.send_stdin(term.pid, b"exit\r")
    term.wait()
finally:
    term.disconnect()
```

在异步实例中用 `await` 运行命令、读写文件和操作终端。`get_host`、`upload_url` 和 `download_url` 直接返回字符串。

### 命令

| Python 调用 | 用途和结果 |
| --- | --- |
| `sb.commands.run(cmd, ...)` | 前台返回 `CommandResult`，可读取 `stdout`、`stderr`、`exit_code`。非零退出抛 `CommandExitException`。`background=True` 返回进程句柄，`stdin=True` 开启输入。支持 `envs`、`cwd`、`user` 和输出回调。 |
| `sb.commands.list()` | 返回 `ProcessInfo` 列表，包含进程 ID、命令、参数和可用的工作目录等。 |
| `sb.commands.connect(pid)` | 连接已有进程的输出并返回命令句柄。异步形式可在连接时传 `on_stdout` 和 `on_stderr`。 |
| `sb.commands.send_stdin(pid, data)`、`sb.commands.close_stdin(pid)` | 写入文本或字节，随后可关闭标准输入发送 EOF。关闭标准输入要求 envd 至少为 0.5.2。 |
| `sb.commands.kill(pid)` | 终止指定进程。找不到该进程时返回 `False`。 |

### 命令句柄

命令句柄提供 `wait()`、`disconnect()` 和 `kill()`。运行中断开输出后进程可以继续执行。普通命令句柄另可使用 `send_stdin()`、`close_stdin()`，终端输入通过 `sb.pty.send_stdin()`。同步后台命令将输出回调传给 `wait(on_stdout=..., on_stderr=...)`，异步后台命令将回调传给 `run` 或 `connect` 后再 `await handle.wait()`。

连接命令或终端输出时，用 `timeout` 限制连接的持续时间（秒，默认 60）。在异步调用中，`request_timeout` 还会限制等待第一个事件的时间。

### 交互终端

| Python 调用 | 用途和结果 |
| --- | --- |
| `sb.pty.create(size)`、`sb.pty.connect(pid)` | 创建或连接交互终端并返回句柄。尺寸使用 `e2b.PtySize(rows=24, cols=80)`。同步句柄用 `handle.wait(on_pty=callback)` 接收终端字节，异步创建或连接时须传 `on_data=callback`。 |
| `sb.pty.resize(pid, size)`、`sb.pty.send_stdin(pid, data)`、`sb.pty.kill(pid)` | 调整终端尺寸、向终端发送字节或关闭进程。 |

## 文件与目录

文件的 HTTP 上传、下载或健康查询失败时，从 `str(exc)` 读取服务说明。文件返回 404 会抛出 `FileNotFoundException`，健康查询收到 502 时 `is_running()` 返回 `False`。数据接口的这些异常没有控制接口的 `request_id`，也不能依靠 `exc.status_code` 取得 HTTP 状态。

```python
from e2b import FileNotFoundException

try:
    content = sb.files.read("/tmp/report.txt")
except FileNotFoundException as exc:
    print(str(exc))
```

| Python 调用 | 用途和结果 |
| --- | --- |
| `sb.files.read(path, format="text")` | `text` 返回 `str`，`bytes` 返回 `bytearray`，`stream` 返回读取流。同步用 `with` 或 `close()`，异步先 `await read(...)`，再用 `async with` 或 `aclose()` 释放。 |
| `sb.files.write(path, data)` | 向实例内的 `path` 写入文本、字节或已打开的文件对象，返回 `WriteInfo`。普通字符串会原样写入文件。 |
| `sb.files.write_files(files)` | 接受每项有 `path`、`data` 的列表，返回写入结果列表。批量上传中途出错时，已写入的文件可能保留，请逐个核对目标路径。 |
| `sb.files.list(path, depth=1)`、`sb.files.get_info(path)` | 返回目录条目的 `EntryInfo` 列表，或指定路径的单个 `EntryInfo`。 |
| `sb.files.exists(path)`、`sb.files.make_dir(path)` | `exists` 查询路径是否存在。`make_dir` 递归创建目录。杭州二代 envd 0.6.1 首次创建返回 `True`，重复创建同一目录返回 `False`。 |
| `sb.files.rename(old_path, new_path)`、`sb.files.remove(path)` | 移动／重命名返回目的条目，删除成功返回 `None`。 |
| `sb.files.watch_dir(path, ...)` | 同步句柄用 `get_new_events()` 拉取事件并可 `stop()`。异步调用需提供 `on_event` 回调，以 `await handle.stop()` 停止监听。 |

可逐个或批量上传文件。请求压缩下载时，实例也可能返回未压缩的内容。

在极速版上传文件时请省略自定义 `metadata`。监听子目录（`recursive=True`）需要 envd 0.1.4 或更高版本。要在事件中包含条目信息（`include_entry=True`）或监听网络挂载点（`allow_network_mounts=True`），分别需要至少 0.6.3 和 0.6.4。在 0.6.1 上启用这两个选项会抛出 `TemplateException`，也请确认地域服务对这些选项的支持。[阿里云极速版兼容说明](https://help.aliyun.com/zh/agent-sandbox/e2b-compatibility-explanation)

### 健康检查、端口和文件链接

| Python 调用 | 用途和结果 |
| --- | --- |
| `sb.is_running()` | 检查实例内的命令和文件服务（envd）是否可达。收到 502 时返回 `False`，认证失败或超时会抛出异常。 |
| `sb.get_host(port)` | 返回指定端口的主机名。访问受保护的应用端口还需该实例的流量令牌。 |
| `sb.upload_url(path, ...)`、`sb.download_url(path, ...)` | 生成给外部程序使用的文件链接。可设置 `user` 和有效秒数 `use_signature_expiration`。访问受保护的实例时，外部程序还需在 `X-Access-Token` 请求头中提供同一实例的 envd 令牌。`sb.files` 会自动携带这个令牌。 |

### 从本地路径或 Base64 取得内容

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

`FileContent.from_path(path)` 和 `from_base64(content)` 省略 `encoding` 或传 `None` 时返回 `bytes`。指定文本编码（如 `"utf-8"` 或 `"cp1252"`）时返回 `str`，保留换行。大文件用 `FileContent.open` 管理单个本地流，异步上传时让该流保持打开直至 `await` 结束。

## 手动指定已有实例的连接信息

`commands`、`files` 或 `pty` 抛出 `DataConnectionUnavailable` 时，可从异常的 `missing_fields` 查看缺少的信息。已有的 `sb.sandbox_id` 仍可用于查询或释放实例。

使用自定义地址或自动连接失败时，可填写该实例的 envd 版本和 HTTPS 地址，继续使用同一个实例。

```python
from agent_sandbox_sdk import AgentSandbox
from agent_sandbox_e2b import E2BPlugin

plugin = E2BPlugin(envd_version=envd_version, envd_url=envd_url)
client = AgentSandbox(endpoint=endpoint, data_plane=plugin)
data = client.Sandbox(connection=sb.result)
print(data.commands.run("pwd").stdout, end="")
```

异步使用 `client.AsyncSandbox(...)` 及 `await data.commands.run(...)`。手动配置时如需生成给其他程序使用的上传或下载链接，还应向插件传入可直达该实例的 `envd_direct_url`。

插件上显式设置的地址优先于客户端的 `sandbox_url`。两类地址均省略时，在线创建或重连可使用已核实的地域实例域名。共享网关如需实例 ID 请求头，不能单独用作文件链接。此时请另外提供专用于本实例的文件直连地址。只有回执、实际版本和文件直连地址时，也可在本地生成链接。

```python
plugin = E2BPlugin(envd_version=envd_version, envd_direct_url=file_origin)
files = AgentSandbox(endpoint=endpoint, data_plane=plugin).Sandbox(connection=receipt)
download = files.download_url("/tmp/report.txt", use_signature_expiration=60)
```

生成链接不会发起下载，也无法验证地址是否可达。不要记录签名 URL 或访问令牌。只有文件地址且没有命令服务地址时，可生成文件链接，不能执行命令或直接调用文件服务。[签名参数和本地示例](data-examples.md#为文件操作生成签名)

私网 POP 地址只用于管理请求。请确认实例数据地址和客户端网络均可访问对应的私网服务。自定义地址只填写可信的主机和协议，需要时带上端口。手动核对实例域名时，HTTPS 默认端口和显式 `:443` 等价。若回执域名包含 `:8443`，实例地址也需包含相同端口，才能据此确定业务端口和 MCP 的地址。控制请求使用的端口不会代替实例地址中的端口。
