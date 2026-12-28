# 在 Sandbox 中运行命令、使用终端和传文件

在已经创建或连接的实例上，运行命令用 `sb.commands`，读写文件用 `sb.files`，交互终端用 `sb.pty`。使用标准地域地址时，SDK 会从实例回执取得连接信息。第一次使用时，可先按入门示例启动一个实例。[创建第一个沙箱](sandbox.md#创建实例运行命令与清理) · [命令方法](commands.md) · [文件方法](files.md) · [终端方法](pty.md)

## 在已有实例中执行命令

```python
sb = client.Sandbox.connect(sandbox_id, team_id=team_id)
result = sb.commands.run("pwd")
print(result.stdout, end="")
```

异步代码使用 `sb = await client.AsyncSandbox.connect(sandbox_id, team_id=team_id)`，随后调用 `await sb.commands.run("pwd")`。重连可能恢复已暂停的实例或延长其运行时间。其他进程也可以用自己的授权凭据连接同一个实例，按实例内的路径共享文件。由实例创建方在所有进程用完后调用 `sb.kill()`。[文件、批处理和终端示例](../examples/README.md)

创建或连接时指定的 `request_timeout` 会成为新句柄的数据请求默认值。在已有句柄上调用 `sb.connect(request_timeout=...)`，该值仅用于本次重连请求。可通过 `proxy` 和 `logger` 设置代理和日志。实例 HTTP 请求采用 `api_headers` 里的 `User-Agent`，RPC 使用协议客户端的标识。[客户端配置与单次覆盖](client-options.md)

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

异步实例的命令、文件读写和终端操作使用 `await`。`get_host`、`upload_url` 和 `download_url` 在同步、异步实例上都直接返回字符串。

| Python 调用 | 用途和结果 |
| --- | --- |
| `sb.is_running()` | 检查实例内的命令与文件服务是否可访问。网关返回 502 时得到 `False`，认证失败或请求超时会抛出异常。 |
| `sb.get_host(port)` | 返回指定端口的主机名。访问受保护的 Web 服务时，在请求头 `e2b-traffic-access-token` 中传 `sb.traffic_access_token`。 |
| `sb.commands.run(cmd, ...)` | 前台返回 `CommandResult`，可读取 `stdout`、`stderr`、`exit_code`。非零退出抛 `CommandExitException`。`background=True` 返回进程句柄，`stdin=True` 开启输入。支持 `envs`、`cwd`、`user` 和输出回调。 |
| `sb.commands.list()` | 返回 `ProcessInfo` 列表，包含进程 ID、命令、参数和可用的工作目录等。 |
| `sb.commands.connect(pid)` | 连接已有进程的输出并返回命令句柄。异步形式可在连接时传 `on_stdout` 和 `on_stderr`。 |
| `sb.commands.send_stdin(pid, data)`、`sb.commands.close_stdin(pid)` | 写入文本或字节，随后可关闭标准输入发送 EOF。关闭标准输入要求 envd 至少为 0.5.2。 |
| `sb.commands.kill(pid)` | 终止指定进程。找不到进程时返回 `False`。 |
| `sb.pty.create(size)`、`sb.pty.connect(pid)` | 创建或连接交互终端并返回句柄。尺寸使用 `e2b.PtySize(rows=24, cols=80)`。同步句柄用 `handle.wait(on_pty=callback)` 接收终端字节，异步创建或连接时须传 `on_data=callback`。 |
| `sb.pty.resize(pid, size)`、`sb.pty.send_stdin(pid, data)`、`sb.pty.kill(pid)` | 调整终端尺寸、向终端发送字节或关闭进程。 |

后台命令和终端都返回句柄。`handle.wait()` 等待进程结束，`handle.disconnect()` 断开输出，`handle.kill()` 结束进程。断开输出后，进程可以继续运行。

| 操作 | 后台命令 | 交互终端 |
| --- | --- | --- |
| 发送输入 | `handle.send_stdin(data)`，结束输入用 `handle.close_stdin()` | `sb.pty.send_stdin(pid, data)`，传入字节。在终端句柄上调用前一列的两个方法会抛出 `SandboxException`。 |
| 接收同步输出 | `handle.wait(on_stdout=..., on_stderr=...)` | `handle.wait(on_pty=...)` |
| 接收异步输出 | 在 `run` 或 `connect` 时传入回调，可在 `await handle.wait()` 前收到输出 | 在 `create` 或 `connect` 时传入 `on_data`，可在等待完成前收到终端字节 |

命令和终端的 `timeout` 控制输出连接的总时长，默认 60 秒。异步启动或重连时，`request_timeout` 限制从发出请求到服务确认进程 ID 的等待时间。即使进程一直没有输出，只要按时收到启动确认，后续仍可在 `timeout` 内读取输出。同步流式调用使用 `timeout` 控制流的时长。

后台命令仍在运行时，可以用同一个 `sb` 调用 `sb.commands.list()`，按 `handle.pid` 找到该进程，也可以继续读写实例里的文件。

## 文件与目录

文件的 HTTP 上传、下载或健康查询失败时，从 `str(exc)` 读取服务说明。文件返回 404 会抛出 `FileNotFoundException`，健康查询收到 502 时 `is_running()` 返回 `False`。数据接口的这些异常没有控制接口的 `request_id`，也不能依靠 `exc.status_code` 取得 HTTP 状态。

```python
from e2b import FileNotFoundException

try:
    content = sb.files.read("/tmp/report.txt")
except FileNotFoundException as exc:
    print(str(exc))
```

`files.write` 和 `files.write_files` 都接受 `metadata` 字符串字典。提供非空字典需要 envd 0.6.2 或更高版本，批量写入时同一组元数据用于每个文件。阿里云极速版目前不支持写入文件自定义元数据，使用该服务时可省略此项。[阿里云 E2B 兼容说明](https://help.aliyun.com/zh/agent-sandbox/e2b-compatibility-explanation)

| Python 调用 | 用途和结果 |
| --- | --- |
| `sb.files.read(path, format="text")` | `text` 返回 `str`，`bytes` 返回 `bytearray`，`stream` 返回读取流。同步用 `with` 或 `close()`，异步先 `await read(...)`，再用 `async with` 或 `aclose()` 释放。 |
| `sb.files.write(path, data)` | 向实例内的 `path` 写入文本、字节或已打开的文件对象，返回 `WriteInfo`。普通字符串会原样写入文件。 |
| `sb.files.write_files(files)` | 接受每项有 `path`、`data` 的列表，返回写入结果列表。multipart 通常整批提交。路径含双引号、制表符、回车或换行等字符时，整批按顺序逐项提交，遇错停止。异步 octet-stream 上传出错时，其他文件仍可能写入。[分批和错误处理](files.md#sb-files-write_files) |
| `sb.files.list(path, depth=1)`、`sb.files.get_info(path)` | 返回目录条目的 `EntryInfo` 列表，或指定路径的单个 `EntryInfo`。深度默认为 1。`depth=0` 和 `depth=None` 均使用协议默认值 0，目录遍历行为由 envd 决定。 |
| `sb.files.exists(path)`、`sb.files.make_dir(path)` | `exists` 查询路径是否存在。`make_dir` 递归创建目录。在杭州的 envd 0.6.1 实例上，首次创建返回 `True`、重复创建同一目录返回 `False`，同步和异步一致。envd 0.5.2 对已有目录也可能返回 `True`。 |
| `sb.files.rename(old_path, new_path)`、`sb.files.remove(path)` | 移动／重命名返回目的条目，删除成功返回 `None`。 |
| `sb.files.watch_dir(path, ...)` | 同步句柄用 `get_new_events()` 拉取事件并可 `stop()`。异步调用需提供 `on_event` 回调，以 `await handle.stop()` 停止监听。 |
| `sb.upload_url(path, ...)`、`sb.download_url(path, ...)` | 返回文件传输 URL。`use_signature_expiration` 是签名有效秒数。访问受保护实例时，外部程序还要在请求头 `X-Access-Token` 中传 `sb.result.sandbox.access_token`。使用 `sb.files` 时 SDK 会自动填写。 |

从已有字典构造文件详情时，调用包导出的 `from agent_sandbox_sdk import EntryInfo` 和 `EntryInfo.from_dict(payload)`。对于 `get_info()`、`list()`、`rename()` 直接返回的 E2B 文件对象，可以读取 `size`、`path` 等字段。

等待文件时，先注册监听再触发写入，并为等待设置期限。若未及时收到事件，可按目标路径读取文件，确认写入是否已经完成。

对 `format="stream"` 的下载，显式的 `request_timeout` 限制整次传输。异步接口还可用 `stream_idle_timeout` 限制等待响应头或下一块数据的时间，每收到一块重新计时，传 `0` 关闭此空闲超时。同步接口由传输层管理空闲读取超时，忽略单次调用传入的 `stream_idle_timeout`。

上传普通文本、字节或本地文件时，可直接调用 `files.write`。envd 0.5.7 起支持 `octet-stream` 和 gzip 上传。打开的文件对象默认优先使用 `octet-stream`，较早版本会使用未压缩的 `multipart`。下载时 `gzip=True` 表示接受 gzip 响应，服务仍可能返回未压缩内容。`gzip=False` 沿用 HTTP 客户端的压缩协商，仍可能收到 gzip 响应。

`files.write` 和 `files.write_files` 的 `request_timeout` 对缓冲上传的请求生效。流式上传文件时没有客户端总时限。

| 上传内容 | 超时如何计算 |
| --- | --- |
| 内存中的字符串或字节 | 限制这次上传的总时长。 |
| 打开的文件，以 `octet-stream` 上传 | 文件传输没有客户端总时限。批量上传时，每个文件单独请求。 |
| 打开的文件，以 `multipart` 上传 | 含二进制文件时没有客户端总时限。只有文本文件时，先读取内容，再对上传计时。 |

目录监听支持的选项取决于实例中的 envd 版本。

| `files.watch_dir` 参数 | 用途 | 最低 envd 版本 |
| --- | --- | --- |
| `recursive=True` | 同时监听子目录 | 0.1.4 |
| `include_entry=True` | 在事件中返回文件或目录详情 | 0.6.3 |
| `allow_network_mounts=True` | 允许监听网络挂载点 | 0.6.4 |

在 envd 0.6.1 上，后两项会抛出 `TemplateException`。更高版本还需地域服务支持相应功能。[阿里云极速版兼容说明](https://help.aliyun.com/zh/agent-sandbox/e2b-compatibility-explanation)

下面的示例从本机读取 `report.pdf`，在实例中创建临时子目录并写入两个文件，再将 PDF 下载到本机的 `downloaded.pdf`。

```python
from secrets import token_hex
from agent_sandbox_sdk import FileContent

directory = "/tmp/sdk-upload-" + token_hex(5)
sb.files.make_dir(directory)
with FileContent.open("report.pdf") as source:
    info = sb.files.write(directory + "/report.pdf", source)

payload = FileContent.from_base64("QQA=")
sb.files.write(directory + "/example.bin", payload)

with sb.files.read(info.path, format="stream") as chunks:
    with open("downloaded.pdf", "wb") as output:
        for chunk in chunks:
            output.write(chunk)
```

`FileContent.from_path(path)` 和 `from_base64(content)` 省略 `encoding` 或传 `None` 时返回 `bytes`。指定文本编码（如 `"utf-8"` 或 `"cp1252"`）时返回 `str`，保留换行。大文件可用 `FileContent.open` 打开本地二进制流，异步上传时让该流保持打开直至 `await` 结束。

### 将本地二进制文件上传并读回

要把本地文件写入已有实例，将打开的流传给 `sb.files.write`。异步调用也要在 `with` 内等待写入完成。下面读取同一个远端文件，最后释放本例创建的文件。

```python
from pathlib import Path
from agent_sandbox_sdk import FileContent
from secrets import token_hex
from tempfile import TemporaryDirectory

remote = "/tmp/preview-sdk-file-" + token_hex(5)
with TemporaryDirectory() as directory:
    path = Path(directory) / "payload.bin"
    path.write_bytes(b"A\x00\xff\r\npreview\n")
    try:
        with FileContent.open(path) as contents:
            sb.files.write(remote, contents, request_timeout=7)
        print(repr(sb.files.read(remote, format="bytes", request_timeout=7)))
    finally:
        if sb.files.exists(remote, request_timeout=7):
            sb.files.remove(remote, request_timeout=7)
```

**杭州服务实测输出**

```text
bytearray(b'A\x00\xff\r\npreview\n')
```

### 为文件操作生成签名

`get_signature(path, operation, user, envd_access_token, expiration_in_seconds=None)` 在本地生成指定路径的读写签名。`operation` 可填 `"read"` 或 `"write"`，`user=None` 使用空用户名。指定有效秒数时，返回的 `expiration` 是到期的 Unix 时间戳。下例用演示令牌生成 60 秒有效的签名，只打印是否取得签名和过期时间。请勿将真实令牌或签名写入日志。

```python
from agent_sandbox_sdk import get_signature

result = get_signature("/tmp/report.txt", "read", None, "example-token", 60)
print(bool(result["signature"]), result["expiration"] is not None)
```

本地运行输出如下。

```text
True True
```

访问真实实例时，使用该实例的非空 envd 令牌。若只需生成可供外部请求的文件 URL，可直接调用实例的下载或上传 URL 方法。访问受保护实例的文件时，请求还需携带该实例的 `X-Access-Token`。[sb.download_url](sandbox.md#sbdownload_url) · [sb.upload_url](sandbox.md#sbupload_url)

<a id="绑定已有连接"></a>

## 手动指定实例地址

选择官方私网实例网关时，SDK 可根据同地域的官方公网回执域名确定私网地址。`get_host` 和 `get_mcp_url` 使用已确认的实例端口域名。显式设置 `envd_url` 为同地域官方私网的实例专属 HTTPS 49983 地址时，SDK 在未另设文件地址的情况下也用它替换自动选择的公网文件链接地址。`envd_direct_url` 或 `sandbox_url` 仍按用户指定的地址处理。自定义控制地址可带端口，例如 `https://api.example.com:8443`。控制端口不决定实例数据地址。若回执无法确定实例路由，请显式填写数据地址。[配置 PrivateLink](configuration.md#通过-privatelink-从-vpc-访问实例)

创建或重连时，若只需生成上传或下载链接，可以单独指定实例专属的 `envd_direct_url`。SDK 用回执里的 envd 版本及相应凭据在本地签名，无需连接实例。运行命令和直接读写文件仍需 envd 请求地址。共享网关 `https://sandbox.<地域>.e2b.fc.aliyuncs.com` 依赖请求头定位实例，生成链接时请另填实例专属地址。

已有 `sb.result` 时，可以用回执和实例的 `envd_version` 在本地构造句柄。只需签名时，传入外部程序能访问的实例专属地址即可。

```python
signer = client.Sandbox(
    connection=sb.result, envd_version=envd_version, envd_direct_url=envd_direct_url
)
link = signer.download_url("/work/report.csv")
```

如果使用自定义网关，请向服务提供方获取该实例的 envd 地址和版本。回执含实例 ID 和访问令牌时，即使省略 `domain`，也可以用 `envd_url` 检查健康状态、运行命令、操作终端和读写文件。若未配置任何实例地址，句柄仍可读取回执，调用需要地址的方法时会抛出 `DataConnectionUnavailable`。

```python
data = client.Sandbox(
    connection=sb.result,
    envd_version=envd_version,
    envd_url=envd_url,
    envd_direct_url=envd_direct_url,
)
print(data.commands.run("pwd").stdout, end="")
```

手动构造句柄时，`get_host(port)` 需要已确认的实例域名。用 HTTPS 实例地址核对回执时，省略端口和显式写 `:443` 等价。其他端口须两边一致。例如回执的 `domain` 为 `customer.test:8443`，实例地址为 `https://49983-<实例ID>.customer.test:8443`，则 `get_host(8080)` 返回 `8080-<实例ID>.customer.test:8443`。若只有一边写了 `:8443`，仍可使用指定地址发送 envd 请求或生成文件链接，但无法据此推导业务端口和 MCP 地址。

回执含实例凭据，请在可信环境内传递。手动连接只使用已有的实例，需释放自己创建的实例时，调用 `client.Sandbox.kill(sandbox_id, team_id=team_id)`。

<a id="打印模板构建日志"></a>模板构建过程中的镜像拉取和构建步骤可在[模板构建日志](template.md#打印模板构建日志)中查看。
