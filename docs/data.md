# 在 Sandbox 中运行命令、使用终端和传文件

通过 `client.Sandbox` 或 `client.AsyncSandbox` 获取实例。通过实例的 `commands` 执行命令、`pty` 打开终端、`files` 读写文件。这些方法使用 E2B Python 2.51.0 的参数和返回类型。实例内的文件和命令使用 envd 令牌。访问受保护的业务端口需用该实例的流量令牌。

## 绑定已有连接

`client.Sandbox.create(...)` 和 `client.Sandbox.connect(...)` 成功后即返回实例，可用 `sb.get_info()` 管理它。要使用 `commands`、`files` 或 `pty`，请准备同一实例的实际 envd 版本和可信的 HTTPS 服务地址。此版本需要在 Python 中显式传入这两项信息。`sb.result` 已包含控制服务返回的实例 ID、域名和实例令牌。[配置凭据与创建实例](README.md)

```python
def bind_existing(client, handle, envd_version, envd_url):
    return client.Sandbox(
        connection=handle.result,
        envd_version=envd_version,
        envd_url=envd_url,
    )
```

异步使用 `client.AsyncSandbox` 以相同参数绑定，然后用 `await sb.commands.run("pwd")` 调用。缺少必需信息时会收到 `DataConnectionUnavailable`，可读取异常的 `missing_fields`。如果还要生成外部上传或下载 URL，请在绑定时传入可直接访问该实例的 `envd_direct_url`。

## 命令与终端

下表使用 `sb` 表示已绑定的实例。各方法保留 E2B 的参数和默认值。异步实例的远端操作用 `await` 调用，本地计算的 `get_host`、`upload_url` 和 `download_url` 在两类实例上都同步返回。

| Python 调用 | 用途和结果 |
| --- | --- |
| `sb.is_running()` | 访问 envd 的健康接口。网关返回 502 时得到 `False`，认证失败或连接超时会抛出异常。 |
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
| `sb.files.write_files(files)` | 接受每项有 `path`、`data` 的列表，返回写入结果列表。批量写入中途出错时，已写入的文件可能保留，请逐个核对目标路径。 |
| `sb.files.list(path, depth=1)`、`sb.files.get_info(path)` | 返回目录条目的 `EntryInfo` 列表，或指定路径的单个 `EntryInfo`。 |
| `sb.files.exists(path)`、`sb.files.make_dir(path)` | `exists` 查询路径是否存在。`make_dir` 递归创建目录。杭州二代实例的 envd 0.6.1 首次创建返回 `True`，再次创建同一目录返回 `False`。 |
| `sb.files.rename(old_path, new_path)`、`sb.files.remove(path)` | 移动／重命名返回目的条目，删除成功返回 `None`。 |
| `sb.files.watch_dir(path, ...)` | 同步句柄用 `get_new_events()` 拉取事件并可 `stop()`。异步调用需提供 `on_event` 回调，以 `await handle.stop()` 停止监听。 |
| `sb.upload_url(path, ...)`、`sb.download_url(path, ...)` | 使用已确认的 `envd_direct_url` 在本地生成传输 URL。可设置 `user` 和签名期限 `use_signature_expiration`。在受保护的杭州二代实例上，使用该 URL 的程序还需通过 `X-Access-Token` 请求头传入同一实例的 envd 令牌。`sb.files` 会自动提供令牌。 |

上传的传输方式由 E2B 根据真实版本和输入类型选择。envd 0.5.7 起可使用 octet-stream，旧版本走 multipart。在极速版上，文件上传请省略自定义 `metadata`。监听子目录（`recursive=True`）需要 envd 0.1.4 或更高版本。在二代实例的 envd 0.6.1 上，启用 `include_entry=True` 或 `allow_network_mounts=True` 会抛出 `TemplateException`。这两个选项分别要求至少 0.6.3 和 0.6.4，更高版本还需所用服务支持。[阿里云极速版兼容说明](https://help.aliyun.com/zh/agent-sandbox/e2b-compatibility-explanation)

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

`FileContent.from_path(path)` 和 `from_base64(content)` 默认返回 `bytes`。指定 `encoding="ascii"` 或 `"utf-8"` 可取得文本，并保留换行。大文件用 `open` 管理单个本地流，异步上传时让该流保持打开直至 `await` 结束。

[使用本地文件向 Sandbox 上传内容](README.md#上传本地文件)
