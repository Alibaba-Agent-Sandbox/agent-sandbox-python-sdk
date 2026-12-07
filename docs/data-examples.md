# 实例方法和本地工具的输入与返回

以下实例方法的输入和输出来自同一次调用。示例在杭州一个已有的二代实例上运行，使用 SDK 0.0.1、E2B Python 2.51.0 和 envd 0.6.1。尖括号代替实际的实例 ID、域名、签名、到期值和内存地址。模板配方和文件转换示例在本机运行。[连接到自己的实例](data.md)

## Sandbox 数据方法

示例中的 `sb` 是已连接的实例。在 `AsyncSandbox` 上用 `await` 执行命令、操作终端和读写文件。两种实例上的 `get_host`、`download_url`、`upload_url` 都直接返回字符串。

文件示例共用 `/tmp/target-sdk-docs`。先运行 `files.make_dir`、`files.write` 和 `files.write_files` 的示例，再读取、列目录、重命名和删除。终端示例请先运行 `from e2b import PtySize`。异步读取流示例中的 `async_sb` 连接同一实例。

### 参数和返回对象

| 参数 | Python 类型与约定 |
| --- | --- |
| `path`、`old_path`、`new_path`、`cwd`、`cmd`、`user` | 路径、命令及用户名为字符串。文件方法的路径属于实例。未指定 `user` 时按当前 envd 的用户规则执行。 |
| `pid`、`port`、`depth`、`size` | PID 和端口为整数。目录深度为整数，默认 1。终端尺寸用 `PtySize(rows=int, cols=int)`。 |
| `request_timeout`、`timeout`、`stream_idle_timeout`、`use_signature_expiration` | 前三项接受秒数或 `None`。监听命令或终端输出时，用 `timeout` 限制连接的持续时间。异步还可用 `request_timeout` 限制等待第一个事件的时间。文件链接的有效期接受整数秒数或 `None`。 |
| `envs`、`metadata` | 字符串键值字典。命令的 `envs` 传给进程。写文件的 `metadata` 是可选自定义属性。在极速版写文件时请省略该参数。 |
| `background`、`stdin` | 命令的可选布尔参数，默认均为 `None`。前台返回 `CommandResult`，后台返回同步或异步进程句柄。需要向进程写入时以 `stdin=True` 启动。关闭标准输入要求 envd 至少 0.5.2。 |
| `on_stdout`、`on_stderr`、`on_pty`、`on_data` | 标准输出和错误回调接收 `str`，PTY 回调接收 `bytes`。同步后台命令在 `handle.wait` 传回调。异步命令在 `run` 或 `connect` 传回调，异步 PTY 创建或重连都必传 `on_data`。异步接口接受返回 `None` 的回调，也接受异步回调。 |
| `data`、`files` | 命令输入接受 `str` 或 `bytes`，终端输入接受 `bytes`。写文件可传 `str`、`bytes` 或已打开的文件。批量写入用字典列表，每项填写实例内的 `path` 和文件内容 `data`。 |
| `format`、`gzip`、`use_octet_stream` | 读文件可选 `"text"`、`"bytes"` 或 `"stream"`。`gzip` 是压缩开关，`use_octet_stream` 可传布尔值或 `None`。 |
| `recursive`、`include_entry`、`allow_network_mounts`、`on_event`、`on_exit` | 三个监听开关为布尔值。异步必传的 `on_event` 接收 `FilesystemEvent`。可选 `on_exit` 接收异常或 None。同步在 `get_new_events()` 取事件。 |

<a id="sb-is_running"></a>

### `sb.is_running`

参数 `(request_timeout=None)`。返回 `bool`。

**输入**

```python
print(repr(sb.is_running(request_timeout=7)))
```

**运行输出**

```text
True
```

该值来自实例的 envd 健康检查。

<a id="sb-download_url"></a>

### `sb.download_url`

参数 `(path, user=None, use_signature_expiration=None)`。返回 `str`。

**输入**

```python
print(repr(sb.download_url("/tmp/target-sdk-docs/doc.bin", use_signature_expiration=60)))
```

**运行输出**

```text
'https://49983-<sandbox-id>.<sandbox-domain>/files?path=%2Ftmp%2Ftarget-sdk-docs%2Fdoc.bin&signature=<signature>&signature_expiration=<signature-expiration>'
```

在受保护实例上，使用这个 URL 下载文件还需在 `X-Access-Token` 请求头中提供同一实例的 envd 令牌。请只在有权限访问该实例的程序中使用此令牌。

<a id="sb-upload_url"></a>

### `sb.upload_url`

参数 `(path, user=None, use_signature_expiration=None)`。返回 `str`。

**输入**

```python
print(repr(sb.upload_url("/tmp/target-sdk-docs/doc.bin", use_signature_expiration=60)))
```

**运行输出**

```text
'https://49983-<sandbox-id>.<sandbox-domain>/files?path=%2Ftmp%2Ftarget-sdk-docs%2Fdoc.bin&signature=<signature>&signature_expiration=<signature-expiration>'
```

使用这个 URL 时以 multipart POST 上传文件。在受保护实例上，请同时传入本实例的 `X-Access-Token`。上传后可通过 `sb.files.read(path, format="bytes")` 读取文件。

<a id="sb-get_host"></a>

### `sb.get_host`

参数 `(port)`。返回 `str`。

**输入**

```python
print(repr(sb.get_host(49983)))
```

**运行输出**

```text
'49983-<sandbox-id>.<sandbox-domain>'
```

用 `f"https://{sb.get_host(port)}"` 组成端口地址。访问受保护的应用端口需使用该实例的流量令牌。

<a id="sb-commands-list"></a>

### `sb.commands.list`

参数 `(request_timeout=None)`。返回 `list[ProcessInfo]`。

**输入**

```python
h = sb.commands.run("exec sleep 30", background=True, timeout=28, request_timeout=7)
rows = sb.commands.list(request_timeout=7)
print(repr([{"pid": p.pid, "cmd": p.cmd, "args": p.args} for p in rows if p.pid == h.pid]))
```

**运行输出**

```text
[{'pid': 578, 'cmd': '/bin/bash', 'args': ['-l', '-c', 'exec sleep 30']}]
```

示例只打印本次启动的进程。用 `p.pid`、`p.cmd` 和 `p.args` 读取进程 ID、命令和参数。

<a id="sb-commands-kill"></a>

### `sb.commands.kill`

参数 `(pid, request_timeout=None)`。返回 `bool`。

**输入**

```python
h = sb.commands.run("exec sleep 30", background=True, timeout=28, request_timeout=7)
print(repr(sb.commands.kill(h.pid, request_timeout=7)))
```

**运行输出**

```text
True
```

找不到这个 PID 时返回 `False`。

<a id="sb-commands-send_stdin"></a>

### `sb.commands.send_stdin`

参数 `(pid, data, request_timeout=None)`。返回 `None`。

**输入**

```python
h = sb.commands.run('read -r value; printf "received:%s" "$value"', background=True, stdin=True, timeout=18, request_timeout=7)
print(repr(sb.commands.send_stdin(h.pid, "café\n", request_timeout=7)))
print(repr(h.wait()))
```

**运行输出**

```text
None
CommandResult(stderr='', stdout='received:café', exit_code=0, error=None)
```

<a id="sb-commands-close_stdin"></a>

### `sb.commands.close_stdin`

参数 `(pid, request_timeout=None)`。返回 `None`。

**输入**

```python
h = sb.commands.run('cat; printf "done"', background=True, stdin=True, timeout=18, request_timeout=7)
print(repr(sb.commands.close_stdin(h.pid, request_timeout=7)))
print(repr(h.wait()))
```

**运行输出**

```text
None
CommandResult(stderr='', stdout='done', exit_code=0, error=None)
```

关闭后，`cat` 读到 EOF 并退出。下一条 shell 指令输出了 `done`。

<a id="sb-commands-run"></a>

### `sb.commands.run`

参数 `(cmd, background=None, envs=None, user=None, cwd=None, on_stdout=None, on_stderr=None, stdin=None, timeout=60, request_timeout=None)`。前台返回 `CommandResult`。传 `background=True` 时，同步返回 `CommandHandle`，异步返回 `AsyncCommandHandle`。

**输入**

```python
print(repr(sb.commands.run("printf ready", timeout=7, request_timeout=6)))
```

**运行输出**

```text
CommandResult(stderr='', stdout='ready', exit_code=0, error=None)
```

前台调用可通过 `result.stdout`、`result.stderr` 和 `result.exit_code` 处理结果。用 `background=True` 启动时，调用返回进程句柄。

<a id="sb-commands-connect"></a>

### `sb.commands.connect`

同步参数 `(pid, timeout=60, request_timeout=None)`

异步参数 `(pid, timeout=60, request_timeout=None, on_stdout=None, on_stderr=None)`。返回 `CommandHandle`、`AsyncCommandHandle`。

**输入**

```python
h = sb.commands.run('read -r value; printf "received:%s" "$value"', background=True, stdin=True, timeout=18, request_timeout=7)
_ = h.disconnect()
resumed = sb.commands.connect(h.pid, timeout=18, request_timeout=7)
print(repr({"type": type(resumed).__name__, "pid": resumed.pid}))
_ = sb.commands.send_stdin(resumed.pid, "reconnected\n", request_timeout=7)
print(repr(resumed.wait()))
```

**运行输出**

```text
{'type': 'CommandHandle', 'pid': 589}
CommandResult(stderr='', stdout='received:reconnected', exit_code=0, error=None)
```

`connect` 返回 `CommandHandle`。示例打印重连句柄的类名和 PID，再给同一进程传入一行文本并等待结果。异步重连取得 `AsyncCommandHandle`。

<a id="sb-pty-kill"></a>

### `sb.pty.kill`

参数 `(pid, request_timeout=None)`。返回 `bool`。

**输入**

```python
term = sb.pty.create(PtySize(rows=28, cols=82), timeout=18, request_timeout=7)
print(repr(sb.pty.kill(term.pid, request_timeout=7)))
```

**运行输出**

```text
True
```

<a id="sb-pty-send_stdin"></a>

### `sb.pty.send_stdin`

参数 `(pid, data, request_timeout=None)`。返回 `None`。

**输入**

```python
term = sb.pty.create(PtySize(rows=28, cols=82), timeout=18, request_timeout=7)
print(repr(sb.pty.send_stdin(term.pid, b"printf 'reply=%03d\\n' 12; exit\n", request_timeout=7)))
chunks = []
_ = term.wait(on_pty=chunks.append)
print(repr([line for line in b"".join(chunks).splitlines() if line == b"reply=012"]))
```

**运行输出**

```text
None
[b'reply=012']
```

终端的输出由回调接收。

<a id="sb-pty-create"></a>

### `sb.pty.create`

同步参数 `(size, user=None, cwd=None, envs=None, timeout=60, request_timeout=None)`

异步参数 `(size, on_data, user=None, cwd=None, envs=None, timeout=60, request_timeout=None)`。返回 `CommandHandle`、`AsyncCommandHandle`。

**输入**

```python
term = sb.pty.create(PtySize(rows=28, cols=82), timeout=18, request_timeout=7)
print(repr({"type": type(term).__name__, "pid": term.pid}))
```

**运行输出**

```text
{'type': 'CommandHandle', 'pid': 629}
```

同步接口返回 `CommandHandle`，示例打印类型和 PID。异步接口在创建时传 `on_data`，返回 `AsyncCommandHandle`。

<a id="sb-pty-connect"></a>

### `sb.pty.connect`

同步参数 `(pid, timeout=60, request_timeout=None)`

异步参数 `(pid, on_data, timeout=60, request_timeout=None)`。返回 `CommandHandle`、`AsyncCommandHandle`。

**输入**

```python
term = sb.pty.create(PtySize(rows=28, cols=82), timeout=18, request_timeout=7)
_ = term.disconnect()
t = sb.pty.connect(term.pid, timeout=18, request_timeout=7)
print(repr({"type": type(t).__name__, "pid": t.pid}))
_ = sb.pty.send_stdin(t.pid, b"exit\n", request_timeout=7)
print(repr(t.wait().exit_code))
```

**运行输出**

```text
{'type': 'CommandHandle', 'pid': 647}
0
```

向终端发送 `exit` 后，可从 `wait()` 的结果读取退出码。

<a id="sb-pty-resize"></a>

### `sb.pty.resize`

参数 `(pid, size, request_timeout=None)`。返回 `None`。

**输入**

```python
term = sb.pty.create(PtySize(rows=28, cols=82), timeout=18, request_timeout=7)
print(repr(sb.pty.resize(term.pid, PtySize(rows=37, cols=97), request_timeout=7)))
_ = sb.pty.send_stdin(term.pid, b"stty size; exit\n")
chunks = []
_ = term.wait(on_pty=chunks.append)
print(repr([line for line in b"".join(chunks).splitlines() if line == b"37 97"]))
```

**运行输出**

```text
None
[b'37 97']
```

终端大小按行、列填写。`stty size` 打印调整后的行数和列数。

<a id="sb-files-read"></a>

### `sb.files.read`

参数 `(path, format='text', user=None, request_timeout=None, gzip=False, stream_idle_timeout=None)`。返回 `str`、`bytearray`、`FileStreamReader`、`AsyncFileStreamReader`。

**输入**

```python
print(repr(sb.files.read("/tmp/target-sdk-docs/doc.bin", format="bytes", request_timeout=8)))
```

**运行输出**

```text
bytearray(b'A\x00\xff\n')
```

`format="bytes"` 返回 `bytearray`。可用 `bytes(data)` 取得不可变字节串。文本和流的格式见本节末尾。

<a id="sb-files-write"></a>

### `sb.files.write`

参数 `(path, data, user=None, request_timeout=None, gzip=False, use_octet_stream=None, metadata=None)`。返回 `WriteInfo`。

**输入**

```python
print(repr(sb.files.write("/tmp/target-sdk-docs/doc.bin", b"A\x00\xff\n", request_timeout=8)))
```

**运行输出**

```text
WriteInfo(name='doc.bin', type=<FileType.FILE: 'file'>, path='/tmp/target-sdk-docs/doc.bin', metadata=None)
```

返回的 `WriteInfo.path` 是实例内的文件路径。

<a id="sb-files-write_files"></a>

### `sb.files.write_files`

参数 `(files, user=None, request_timeout=None, gzip=False, use_octet_stream=None, metadata=None)`。返回 `list[WriteInfo]`。

**输入**

```python
print(repr(sb.files.write_files([{"path": "/tmp/target-sdk-docs/first.txt", "data": "first"}, {"path": "/tmp/target-sdk-docs/second.txt", "data": "second"}], request_timeout=8)))
```

**运行输出**

```text
[WriteInfo(name='first.txt', type=<FileType.FILE: 'file'>, path='/tmp/target-sdk-docs/first.txt', metadata=None), WriteInfo(name='second.txt', type=<FileType.FILE: 'file'>, path='/tmp/target-sdk-docs/second.txt', metadata=None)]
```

返回 `list[WriteInfo]`。例如用 `rows[0].path` 取得一个目标路径。批次单项失败时，其他项可能已经写入，可按各路径回读。

<a id="sb-files-list"></a>

### `sb.files.list`

参数 `(path, depth=1, user=None, request_timeout=None)`。返回 `list[EntryInfo]`。

**输入**

```python
print(repr(sb.files.list("/tmp/target-sdk-docs", request_timeout=8)))
```

**运行输出**

```text
[EntryInfo(name='doc.bin', type=<FileType.FILE: 'file'>, path='/tmp/target-sdk-docs/doc.bin', metadata=None, size=4, mode=420, permissions='-rw-r--r--', owner='user', group='user', modified_time=datetime.datetime(2026, 12, 4, 6, 56, 13, 325826, tzinfo=datetime.timezone.utc), symlink_target=None), EntryInfo(name='first.txt', type=<FileType.FILE: 'file'>, path='/tmp/target-sdk-docs/first.txt', metadata=None, size=5, mode=420, permissions='-rw-r--r--', owner='user', group='user', modified_time=datetime.datetime(2026, 12, 4, 6, 56, 13, 341825, tzinfo=datetime.timezone.utc), symlink_target=None), EntryInfo(name='second.txt', type=<FileType.FILE: 'file'>, path='/tmp/target-sdk-docs/second.txt', metadata=None, size=6, mode=420, permissions='-rw-r--r--', owner='user', group='user', modified_time=datetime.datetime(2026, 12, 4, 6, 56, 13, 341825, tzinfo=datetime.timezone.utc), symlink_target=None)]
```

返回 `list[EntryInfo]`。例如用 `row.path`、`row.size` 和 `row.type.value` 读取路径、字节数和文件类型。

<a id="sb-files-exists"></a>

### `sb.files.exists`

参数 `(path, user=None, request_timeout=None)`。返回 `bool`。

**输入**

```python
print(repr(sb.files.exists("/tmp/target-sdk-docs/doc.bin", request_timeout=8)))
```

**运行输出**

```text
True
```

<a id="sb-files-get_info"></a>

### `sb.files.get_info`

参数 `(path, user=None, request_timeout=None)`。返回 `EntryInfo`。

**输入**

```python
print(repr(sb.files.get_info("/tmp/target-sdk-docs/doc.bin", request_timeout=8)))
```

**运行输出**

```text
EntryInfo(name='doc.bin', type=<FileType.FILE: 'file'>, path='/tmp/target-sdk-docs/doc.bin', metadata=None, size=4, mode=420, permissions='-rw-r--r--', owner='user', group='user', modified_time=datetime.datetime(2026, 12, 4, 6, 56, 13, 325826, tzinfo=datetime.timezone.utc), symlink_target=None)
```

文件详情是 `EntryInfo`。`size` 的单位是字节，`modified_time` 是带时区的 `datetime`。

<a id="sb-files-remove"></a>

### `sb.files.remove`

参数 `(path, user=None, request_timeout=None)`。返回 `None`。

**输入**

```python
print(repr(sb.files.remove("/tmp/target-sdk-docs/renamed.txt", request_timeout=8)))
print(repr(sb.files.exists("/tmp/target-sdk-docs/renamed.txt", request_timeout=8)))
```

**运行输出**

```text
None
False
```

<a id="sb-files-rename"></a>

### `sb.files.rename`

参数 `(old_path, new_path, user=None, request_timeout=None)`。返回 `EntryInfo`。

**输入**

```python
print(repr(sb.files.rename("/tmp/target-sdk-docs/first.txt", "/tmp/target-sdk-docs/renamed.txt", request_timeout=8)))
```

**运行输出**

```text
EntryInfo(name='renamed.txt', type=<FileType.FILE: 'file'>, path='/tmp/target-sdk-docs/renamed.txt', metadata=None, size=5, mode=420, permissions='-rw-r--r--', owner='user', group='user', modified_time=datetime.datetime(2026, 12, 4, 6, 56, 13, 341825, tzinfo=datetime.timezone.utc), symlink_target=None)
```

返回 `EntryInfo`，其中 `name`、`path` 指向目标文件。

<a id="sb-files-make_dir"></a>

### `sb.files.make_dir`

参数 `(path, user=None, request_timeout=None)`。返回 `bool`。

**输入**

```python
print(repr(sb.files.make_dir("/tmp/target-sdk-docs", request_timeout=8)))
print(repr(sb.files.make_dir("/tmp/target-sdk-docs", request_timeout=8)))
```

**运行输出**

```text
True
False
```

在此二代实例上，目录已经存在时返回 `False`。

<a id="sb-files-watch_dir"></a>

### `sb.files.watch_dir`

同步参数 `(path, user=None, request_timeout=None, recursive=False, include_entry=False, allow_network_mounts=False)`

异步参数 `(path, on_event, on_exit=None, user=None, request_timeout=None, timeout=60, recursive=False, include_entry=False, allow_network_mounts=False)`。返回 `WatchHandle`、`AsyncWatchHandle`。

**输入**

```python
watch = sb.files.watch_dir("/tmp/target-sdk-docs", request_timeout=6)
print(repr(type(watch).__name__))
import time
_ = sb.files.write("/tmp/target-sdk-docs/event.txt", "watch me", request_timeout=8)
events = []
for _ in range(12):
    events.extend(watch.get_new_events(request_timeout=6))
    if any(e.name == "event.txt" for e in events):
        break
    time.sleep(0.2)
print(repr([e for e in events if e.name == "event.txt"]))
```

**运行输出**

```text
'WatchHandle'
[FilesystemEvent(name='event.txt', type=<FilesystemEventType.CREATE: 'create'>, entry=None), FilesystemEvent(name='event.txt', type=<FilesystemEventType.CHMOD: 'chmod'>, entry=None), FilesystemEvent(name='event.txt', type=<FilesystemEventType.WRITE: 'write'>, entry=None)]
```

同步用 `watch.get_new_events()` 读取事件，异步用 `on_event` 回调接收 `FilesystemEvent`。重复写入同一文件时，事件次数和顺序可能不同。

`files.read` 的 `format` 分别取 `"text"`、`"bytes"` 或 `"stream"` 时，返回 `str`、`bytearray` 或读取流。`stream_idle_timeout` 只用于异步流式读取。从 envd 0.5.7 起，上传可选择 gzip 或 octet-stream。异步批量上传出错时，其他项可能仍在写入，请逐个检查目标文件。

极速版写文件时请省略自定义 `metadata`。它要求 envd 至少为 0.6.2，在 0.6.1 上传单个或多个文件时，传入非空值会抛出 `TemplateException`。[阿里云极速版兼容说明](https://help.aliyun.com/zh/agent-sandbox/e2b-compatibility-explanation)

监听子目录（`recursive=True`）要求 envd 至少为 0.1.4。返回条目信息（`include_entry=True`）和监听网络挂载（`allow_network_mounts=True`）还需地域支持，分别要求至少 0.6.3 和 0.6.4。在 0.6.1 上启用这两项中的任一项会抛出 `TemplateException`。

## 数据对象与本地辅助方法

本节涉及的本地类型可按下列方式导入。

```python
from pathlib import Path

from agent_sandbox_sdk import FileContent
from e2b import WriteInfo
```

进程、终端、目录监听和下载流的句柄来自相应的实例调用。同步命令在 `handle.wait(...)` 中设置输出回调，异步命令在创建或连接时设置回调，再调用 `await handle.wait()`。PTY 句柄沿用命令句柄类型，直接调用其 `send_stdin()`、`close_stdin()` 会在本地抛出 `SandboxException`。向终端输入字节请使用 `sb.pty.send_stdin(pid, data)`。

模板配方、`FileContent`、`WriteInfo.from_dict` 均在本地执行。配方方法返回可供下一步使用的 Python 对象。涉及本地文件的示例使用临时目录。配方的 `image`、`username`、`password`、`start_cmd` 为字符串。`run_cmd` 的 `command` 接受字符串或字符串列表，`ready_cmd` 接受字符串或 E2B 的 `ReadyCmd`，`workdir` 接受字符串或 `pathlib.Path`。本地文件的 `file_path` 接受字符串或 `Path`，`base64_data` 接受字符串或字节。`encoding` 省略时返回字节，传编码名时返回文本。分页器的 `api_headers` 是可选的字符串键值字典，异步取页用 `await pages.next_items()`。

<a id="commandhandle-disconnect"></a>

### `CommandHandle.disconnect`

参数 `()`。返回 `None`。

**输入**

```python
h = sb.commands.run('read -r value; printf "received:%s" "$value"', background=True, stdin=True, timeout=18, request_timeout=7)
print(repr(h.disconnect()))
```

**运行输出**

```text
None
```

`disconnect()` 关闭输出连接，原进程可以按 PID 重连。

<a id="commandhandle-wait"></a>

### `CommandHandle.wait`

同步参数 `(on_pty=None, on_stdout=None, on_stderr=None)`

异步参数 `()`。返回 `CommandResult`。

**输入**

```python
h = sb.commands.run("printf waiter", background=True, timeout=7, request_timeout=6)
print(repr(h.wait()))
```

**运行输出**

```text
CommandResult(stderr='', stdout='waiter', exit_code=0, error=None)
```

通过 `result.stdout`、`result.stderr`、`result.exit_code` 读取命令结果。异步使用 `await handle.wait()`。

<a id="commandhandle-kill"></a>

### `CommandHandle.kill`

参数 `()`。返回 `bool`。

**输入**

```python
h = sb.commands.run("exec sleep 30", background=True, timeout=28, request_timeout=7)
print(repr(h.kill()))
```

**运行输出**

```text
True
```

该方法终止与句柄关联的进程，异步使用 `await handle.kill()`。

<a id="commandhandle-send_stdin"></a>

### `CommandHandle.send_stdin`

参数 `(data, request_timeout=None)`。返回 `None`。

**输入**

```python
h = sb.commands.run('read -r value; printf "received:%s" "$value"', background=True, stdin=True, timeout=18, request_timeout=7)
print(repr(h.send_stdin(b"hello\n", request_timeout=7)))
print(repr(h.wait()))
```

**运行输出**

```text
None
CommandResult(stderr='', stdout='received:hello', exit_code=0, error=None)
```

示例向句柄关联的进程发送一行字节，再读取进程打印的内容。

<a id="commandhandle-close_stdin"></a>

### `CommandHandle.close_stdin`

参数 `(request_timeout=None)`。返回 `None`。

**输入**

```python
h = sb.commands.run('cat; printf "done"', background=True, stdin=True, timeout=18, request_timeout=7)
print(repr(h.close_stdin(request_timeout=7)))
print(repr(h.wait()))
```

**运行输出**

```text
None
CommandResult(stderr='', stdout='done', exit_code=0, error=None)
```

示例关闭标准输入，命令读到 EOF 后打印 `done`。

<a id="watchhandle-stop"></a>

### `WatchHandle.stop`

同步参数 `(request_timeout=None)`

异步参数 `()`。返回 `None`。

**输入**

```python
watch = sb.files.watch_dir("/tmp/target-sdk-docs", request_timeout=6)
print(repr(watch.stop(request_timeout=6)))
```

**运行输出**

```text
None
```

停止后，该句柄的后续同步事件轮询会抛出 `SandboxException`。异步使用 `await watcher.stop()`。

<a id="watchhandle-get_new_events"></a>

### `WatchHandle.get_new_events`

参数 `(request_timeout=None)`。返回 `list[FilesystemEvent]`。

**输入**

```python
import time
watch = sb.files.watch_dir("/tmp/target-sdk-docs", request_timeout=6)
_ = sb.files.write("/tmp/target-sdk-docs/event.txt", "watch me", request_timeout=8)
events = []
for _ in range(12):
    events.extend(watch.get_new_events(request_timeout=6))
    if any(e.name == "event.txt" for e in events):
        break
    time.sleep(0.2)
print(repr([e for e in events if e.name == "event.txt"]))
```

**运行输出**

```text
[FilesystemEvent(name='event.txt', type=<FilesystemEventType.CHMOD: 'chmod'>, entry=None), FilesystemEvent(name='event.txt', type=<FilesystemEventType.WRITE: 'write'>, entry=None), FilesystemEvent(name='event.txt', type=<FilesystemEventType.WRITE: 'write'>, entry=None)]
```

用 `event.name` 和 `event.type.value` 读取文件名和事件类型。没有新事件时返回空列表。

<a id="filestreamreader-close"></a>

### `FileStreamReader.close`

参数 `()`。返回 `None`。

**输入**

```python
stream = sb.files.read("/tmp/target-sdk-docs/doc.bin", format="stream", request_timeout=8)
print(repr(type(stream).__name__))
print(repr(stream.close()))
```

**运行输出**

```text
'FileStreamReader'
None
```

同步读取器的 `close()` 释放本地流连接并返回 `None`。

<a id="asyncfilestreamreader-aclose"></a>

### `AsyncFileStreamReader.aclose`

参数 `()`。返回 `None`。

**输入**

```python
stream = await async_sb.files.read("/tmp/target-sdk-docs/doc.bin", format="stream", request_timeout=8)
print(repr(type(stream).__name__))
print(repr(await stream.aclose()))
```

**运行输出**

```text
'AsyncFileStreamReader'
None
```

请在异步函数或支持顶层 `await` 的 Python 会话中执行。

<a id="writeinfo-from_dict"></a>

### `WriteInfo.from_dict`

参数 `(payload)`。返回 `WriteInfo`。

**输入**

```python
result = WriteInfo.from_dict({"name": "plan.txt", "path": "/work/plan.txt", "type": "file"})
print(result)
```

**运行输出**

```text
WriteInfo(name='plan.txt', type=<FileType.FILE: 'file'>, path='/work/plan.txt', metadata=None)
```

<a id="template-from_image"></a>

### `Template.from_image`

参数 `(image, username=None, password=None)`。返回 `TemplateRecipe`。

**输入**

```python
recipe = client.Template().from_image("python:3.12-slim")
print(recipe)
```

**运行输出**

```text
<agent_sandbox_sdk._recipe.TemplateRecipe object at <memory-address>>
```

把返回的配方交给后续的 `set_workdir` 或 `run_cmd` 继续设置。

<a id="templaterecipe-run_cmd"></a>

### `TemplateRecipe.run_cmd`

参数 `(command, user=None)`。返回 `TemplateRecipe`。

**输入**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.run_cmd(["python -V", "pwd"], user="app")
print(result)
print(result is recipe)
```

**运行输出**

```text
<agent_sandbox_sdk._recipe.TemplateRecipe object at <memory-address>>
True
```

<a id="templaterecipe-set_user"></a>

### `TemplateRecipe.set_user`

参数 `(user)`。返回 `TemplateRecipe`。

**输入**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_user("app")
print(result)
print(result is recipe)
```

**运行输出**

```text
<agent_sandbox_sdk._recipe.TemplateRecipe object at <memory-address>>
True
```

<a id="templaterecipe-set_workdir"></a>

### `TemplateRecipe.set_workdir`

参数 `(workdir)`。返回 `TemplateRecipe`。

**输入**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_workdir(Path("/opt/app"))
print(result)
print(result is recipe)
```

**运行输出**

```text
<agent_sandbox_sdk._recipe.TemplateRecipe object at <memory-address>>
True
```

<a id="templaterecipe-set_envs"></a>

### `TemplateRecipe.set_envs`

参数 `(envs)`。返回 `TemplateRecipe`。

**输入**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_envs({"LANG": "C", "MODE": "test"})
print(result)
print(result is recipe)
```

**运行输出**

```text
<agent_sandbox_sdk._recipe.TemplateRecipe object at <memory-address>>
True
```

<a id="templaterecipe-set_start_cmd"></a>

### `TemplateRecipe.set_start_cmd`

参数 `(start_cmd, ready_cmd)`。返回 `FinalTemplateRecipe`。

**输入**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_start_cmd("python -m http.server 8000", "curl -fsS http://localhost:8000/")
print(result)
print(result is recipe)
```

**运行输出**

```text
<agent_sandbox_sdk._recipe.FinalTemplateRecipe object at <memory-address>>
False
```

<a id="templaterecipe-set_ready_cmd"></a>

### `TemplateRecipe.set_ready_cmd`

参数 `(ready_cmd)`。返回 `FinalTemplateRecipe`。

**输入**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_ready_cmd("test -s /tmp/ready")
print(result)
print(result is recipe)
```

**运行输出**

```text
<agent_sandbox_sdk._recipe.FinalTemplateRecipe object at <memory-address>>
False
```

<a id="filecontent-from_path"></a>

### `FileContent.from_path`

参数 `(file_path, *, encoding=None)`。返回 `bytes` 或 `str`。

**输入**

```python
from tempfile import TemporaryDirectory
with TemporaryDirectory() as directory:
    path = Path(directory) / "note.txt"
    path.write_bytes(b"A\r\n")
    raw = FileContent.from_path(path)
    text = FileContent.from_path(path, encoding="ascii")
print(repr(raw))
print(repr(text))
```

**运行输出**

```text
b'A\r\n'
'A\r\n'
```

<a id="filecontent-from_base64"></a>

### `FileContent.from_base64`

参数 `(base64_data, *, encoding=None)`。返回 `bytes` 或 `str`。

**输入**

```python
raw = FileContent.from_base64("QQA=")
text = FileContent.from_base64(b"SGk=", encoding="ascii")
print(repr(raw))
print(repr(text))
```

**运行输出**

```text
b'A\x00'
'Hi'
```

<a id="filecontent-open"></a>

### `FileContent.open`

参数 `(file_path)`。返回 二进制文件上下文管理器 `ContextManager[BinaryIO]`。

**输入**

```python
from tempfile import TemporaryDirectory
with TemporaryDirectory() as directory:
    path = Path(directory) / "blob.bin"
    path.write_bytes(b"A\x00")
    with FileContent.open(path) as stream:
        data = stream.read()
        print(type(stream).__name__, repr(data), stream.closed)
print(stream.closed)
```

**运行输出**

```text
BufferedReader b'A\x00' False
True
```

with 绑定的是二进制文件对象。最后一行在离开上下文后执行。
