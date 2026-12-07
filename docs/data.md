# 在 Sandbox 中运行命令、使用终端和传文件

用 `sb.commands` 执行命令、`sb.files` 读写文件、`sb.pty` 打开交互终端。这些方法使用 E2B Python 2.51.0 的参数和返回类型。

## 绑定已有连接

`handle` 是 `client.Sandbox.create(...)` 或 `client.Sandbox.connect(...)` 返回的实例。连接实例内的命令和文件服务（envd）时，`envd_version` 填该实例实际使用的服务版本，`envd_url` 填其可信的 HTTPS 地址。实例令牌已包含在 `handle.result` 中。[配置凭据与创建实例](README.md)

```python
sb = client.Sandbox(
    connection=handle.result,
    envd_version=envd_version,
    envd_url=envd_url,
)
print(sb.commands.run("pwd").stdout)
```

异步客户端使用相同参数创建 `client.AsyncSandbox(...)`，然后调用 `await sb.commands.run("pwd")`。遇到 `DataConnectionUnavailable` 时，查看异常的 `missing_fields` 可知道缺少哪项。要生成供其他程序上传或下载的链接，连接时还要传 `envd_direct_url`（可直接访问该实例的文件服务地址）。

## 命令与终端

异步实例的命令、文件和终端操作用 `await`。`get_host`、`upload_url` 和 `download_url` 可以直接取返回值。

| Python 调用 | 用途和结果 |
| --- | --- |
| `sb.is_running()` | 检查能否连接 envd。成功返回 `True`，收到 502 时返回 `False`。认证失败或超时会抛出异常。 |
| `sb.get_host(port)` | 返回实例指定端口的主机名。若报缺少 `port_route`，请确认连接时填写了该实例专用的 envd 地址。访问受保护的业务端口时，使用这个实例的 `sb.traffic_access_token`。 |
| `sb.commands.run(cmd, ...)` | 前台返回 `CommandResult`，可读取 `stdout`、`stderr`、`exit_code`。非零退出抛 `CommandExitException`。`background=True` 返回进程句柄，`stdin=True` 开启输入。支持 `envs`、`cwd`、`user` 和输出回调。 |
| `sb.commands.list()` | 返回 `ProcessInfo` 列表，包含进程 ID、命令、参数和可用的工作目录等。 |
| `sb.commands.connect(pid)` | 连接已有进程的输出并返回命令句柄。异步形式可在连接时传 `on_stdout` 和 `on_stderr`。 |
| `sb.commands.send_stdin(pid, data)`、`sb.commands.close_stdin(pid)` | 写入文本或字节，随后可关闭标准输入发送 EOF。关闭标准输入要求 envd 至少为 0.5.2。 |
| `sb.commands.kill(pid)` | 终止指定进程。找不到该进程时返回 `False`。 |
| `sb.pty.create(size)`、`sb.pty.connect(pid)` | 创建或连接交互终端并返回句柄。尺寸使用 `e2b.PtySize(rows=24, cols=80)`。同步句柄用 `handle.wait(on_pty=callback)` 接收终端字节，异步创建或连接时须传 `on_data=callback`。 |
| `sb.pty.resize(pid, size)`、`sb.pty.send_stdin(pid, data)`、`sb.pty.kill(pid)` | 调整终端尺寸、向终端发送字节或关闭进程。 |

后台命令返回的 `handle` 可以等待结束（`wait()`）、断开输出（`disconnect()`）或终止进程（`kill()`）。断开输出后进程可继续运行。向命令写入用 `handle.send_stdin(...)`，写完用 `handle.close_stdin()`。向交互终端写入用 `sb.pty.send_stdin(pid, data)`。

同步后台命令的输出回调传给 `handle.wait(on_stdout=..., on_stderr=...)`。异步后台命令的回调传给 `run` 或 `connect`，然后用 `await handle.wait()` 等待结束。

命令和终端的 `timeout` 控制连接最多保持多少秒，默认通常为 60 秒。同步调用用 `timeout` 设置这个时长。异步调用还可以用 `request_timeout` 限制等待首个事件的秒数。

## 文件与目录

| Python 调用 | 用途和结果 |
| --- | --- |
| `sb.files.read(path, format="text")` | `text` 返回 `str`，`bytes` 返回 `bytearray`，`stream` 返回读取流。同步用 `with` 或 `close()`，异步先 `await read(...)`，再用 `async with` 或 `aclose()` 释放。 |
| `sb.files.write(path, data)` | 向实例内的 `path` 写入文本、字节或已打开的文件对象，返回 `WriteInfo`。普通字符串会原样写入文件。 |
| `sb.files.write_files(files)` | 接受每项有 `path`、`data` 的列表，返回写入结果列表。批量写入中途出错时，已写入的文件可能保留，请逐个核对目标路径。 |
| `sb.files.list(path, depth=1)`、`sb.files.get_info(path)` | 返回目录条目的 `EntryInfo` 列表，或指定路径的单个 `EntryInfo`。 |
| `sb.files.exists(path)`、`sb.files.make_dir(path)` | `exists` 查询路径是否存在。`make_dir` 递归创建目录。杭州二代实例的 envd 0.6.1 首次创建返回 `True`，再次创建同一目录返回 `False`。 |
| `sb.files.rename(old_path, new_path)`、`sb.files.remove(path)` | 移动或重命名后返回新位置的文件信息。删除成功返回 `None`。 |
| `sb.files.watch_dir(path, ...)` | 同步句柄用 `get_new_events()` 拉取事件并可 `stop()`。异步调用需提供 `on_event` 回调，以 `await handle.stop()` 停止监听。 |
| `sb.upload_url(path, ...)`、`sb.download_url(path, ...)` | 返回上传或下载链接。可传 `user` 和签名有效秒数 `use_signature_expiration`。访问受保护实例的文件链接时，在 `X-Access-Token` 请求头中传入 `sb.result.sandbox.access_token`。直接调用 `sb.files` 时 SDK 会自动携带令牌。 |

上传文件时请省略自定义 `metadata`。使用 `watch_dir` 监听子目录可传 `recursive=True`（envd 0.1.4 起）。要在事件里读取文件信息，需 `include_entry=True`（0.6.3 起）。监听网络挂载目录需 `allow_network_mounts=True`（0.6.4 起）。使用前请确认实例支持该选项。在 envd 0.6.1 上，后两项会抛出 `TemplateException`。[极速版支持的参数](https://help.aliyun.com/zh/agent-sandbox/e2b-compatibility-explanation)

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

`FileContent.from_path(path)` 和 `FileContent.from_base64(content)` 默认返回 `bytes`。传 `encoding="ascii"` 或 `"utf-8"` 可取得保留原始换行的文本。上传大文件时用 `FileContent.open(path)`，异步上传时在 `with` 块里等待 `await sb.files.write(...)` 完成。

[使用本地文件向 Sandbox 上传内容](README.md#上传本地文件)
