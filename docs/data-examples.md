# 实例方法和本地工具的输入与返回

以下实例方法的输入和输出来自同一次调用。示例在杭州一个已有的二代实例上运行，使用 SDK 0.0.1、E2B Python 2.51.0 和 envd 0.6.1。尖括号代替实际的实例 ID、域名、签名、到期值和内存地址。模板配方和文件转换示例在本机运行。[连接到自己的实例](data.md)

本页的实例调用展示已获得连接信息后的操作。创建和连接实例还需所选地域支持对应的控制接口。[检查地域版本](README.md#判断地域是否提供此版本)

## Sandbox 数据方法

示例中的 `sb` 是已连接的实例。在 `AsyncSandbox` 上用 `await` 执行命令、操作终端和读写文件。两种实例上的 `get_host`、`download_url`、`upload_url` 都直接返回字符串。

文件示例共用 `/tmp/target-sdk-docs`。先运行 `files.make_dir`、`files.write` 和 `files.write_files` 的示例，再读取、列目录、重命名和删除。终端示例请先运行 `from e2b import PtySize`。异步读取流示例中的 `async_sb` 连接同一实例。

### 参数和返回对象

需要指定实例内用户时传 `user="guest"`。在 envd 0.4.0 之前，省略用户时客户端使用默认用户名，显式传 `user=""` 会省略用户名。从 0.4.0 起，未指定用户由实例决定。

| 参数 | Python 类型与约定 |
| --- | --- |
| `path`、`old_path`、`new_path`、`cwd`、`cmd`、`user` | 路径、命令及用户名为字符串。文件方法的路径属于实例。未指定 `user` 时按当前 envd 的用户规则执行。 |
| `pid`、`port`、`depth`、`size` | PID 和端口为整数。目录深度为整数，默认 1。终端尺寸用 `PtySize(rows=int, cols=int)`。 |
| `request_timeout`、`timeout`、`stream_idle_timeout`、`use_signature_expiration` | 前三项接受秒数或 `None`。监听命令或终端输出时，用 `timeout` 限制连接的持续时间。异步还可用 `request_timeout` 限制等待第一个事件的时间。文件链接的有效期接受整数秒数或 `None`。 |
| `envs`、`metadata` | 字符串键值字典。命令的 `envs` 传给进程。极速版写文件时省略自定义 `metadata`。E2B 要求该选项使用 envd 0.6.2 或更高版本，在 0.6.1 传非空值会抛出 `TemplateException`。[阿里云极速版兼容说明](https://help.aliyun.com/zh/agent-sandbox/e2b-compatibility-explanation) |
| `background`、`stdin` | 命令的可选布尔参数，默认均为 `None`。前台返回 `CommandResult`，后台返回同步或异步进程句柄。需要向进程写入时以 `stdin=True` 启动。关闭标准输入要求 envd 至少 0.5.2。 |
| `on_stdout`、`on_stderr`、`on_pty`、`on_data` | 标准输出和错误回调接收 `str`，PTY 回调接收 `bytes`。同步后台命令在 `handle.wait` 传回调。异步命令在 `run` 或 `connect` 传回调，异步 PTY 创建或重连都必传 `on_data`。异步接口接受返回 `None` 的回调，也接受异步回调。 |
| `data`、`files` | 命令输入接受 `str` 或 `bytes`，终端输入接受 `bytes`。写文件可传 `str`、`bytes` 或已打开的文件。批量写入用字典列表，每项填写实例内的 `path` 和文件内容 `data`。 |
| `format`、`gzip`、`use_octet_stream` | 读文件可选 `"text"`、`"bytes"` 或 `"stream"`。`gzip` 是压缩开关，`use_octet_stream` 可传布尔值或 `None`。可选择 gzip 或 octet-stream 的文件上传需要 envd 0.5.7 或更高版本。 |
| `recursive`、`include_entry`、`allow_network_mounts`、`on_event`、`on_exit` | 三个监听开关为布尔值。异步必传的 `on_event` 接收 `FilesystemEvent`。可选 `on_exit` 接收异常或 None。同步在 `get_new_events()` 取事件。 |

<a id="sb-is_running"></a>

### `sb.is_running`

**入参**　`(request_timeout=None)`。

**出参**　`bool`。`True` 表示实例的命令和文件服务（envd）可达。

**调用示例**

```python
print(repr(sb.is_running(request_timeout=7)))
```

**实际输出**

```text
True
```

<a id="sb-download_url"></a>

### `sb.download_url`

**入参**　`(path, user=None, use_signature_expiration=None)`。`path` 是实例内的文件路径，`use_signature_expiration` 为有效秒数。

**出参**　`str`，文件下载 URL。受保护实例还要求在 `X-Access-Token` 请求头中提供同一实例的 envd 令牌。

**调用示例**

```python
print(repr(sb.download_url("/tmp/target-sdk-docs/doc.bin", use_signature_expiration=60)))
```

**实际输出**

```text
'https://49983-<sandbox-id>.<sandbox-domain>/files?path=%2Ftmp%2Ftarget-sdk-docs%2Fdoc.bin&signature=<signature>&signature_expiration=<signature-expiration>'
```

<a id="sb-upload_url"></a>

### `sb.upload_url`

**入参**　`(path, user=None, use_signature_expiration=None)`。`path` 是实例内的目标路径，`use_signature_expiration` 为有效秒数。

**出参**　`str`，接收 multipart POST 的文件上传 URL。受保护实例还要求在 `X-Access-Token` 请求头中提供同一实例的 envd 令牌。

**调用示例**

```python
print(repr(sb.upload_url("/tmp/target-sdk-docs/doc.bin", use_signature_expiration=60)))
```

**实际输出**

```text
'https://49983-<sandbox-id>.<sandbox-domain>/files?path=%2Ftmp%2Ftarget-sdk-docs%2Fdoc.bin&signature=<signature>&signature_expiration=<signature-expiration>'
```

<a id="sb-get_host"></a>

### `sb.get_host`

**入参**　`(port)`。`port` 填实例内的端口号。

**出参**　`str`，不含 `https://` 的主机名。访问受保护的应用端口时还需该实例的流量令牌。

**调用示例**

```python
print(repr(sb.get_host(49983)))
```

**实际输出**

```text
'49983-<sandbox-id>.<sandbox-domain>'
```

<a id="sb-commands-list"></a>

### `sb.commands.list`

**入参**　`(request_timeout=None)`。

**出参**　`list[ProcessInfo]`。每项的 `pid`、`cmd` 和 `args` 分别是进程 ID、命令和参数。

**调用示例**

```python
h = sb.commands.run("exec sleep 30", background=True, timeout=28, request_timeout=7)
rows = sb.commands.list(request_timeout=7)
print(repr([{"pid": p.pid, "cmd": p.cmd, "args": p.args} for p in rows if p.pid == h.pid]))
```

**实际输出**

```text
[{'pid': 578, 'cmd': '/bin/bash', 'args': ['-l', '-c', 'exec sleep 30']}]
```

<a id="sb-commands-kill"></a>

### `sb.commands.kill`

**入参**　`(pid, request_timeout=None)`。`pid` 是要终止的进程 ID。

**出参**　`bool`。成功发送终止信号时为 `True`，找不到 PID 时为 `False`。

**调用示例**

```python
h = sb.commands.run("exec sleep 30", background=True, timeout=28, request_timeout=7)
print(repr(sb.commands.kill(h.pid, request_timeout=7)))
```

**实际输出**

```text
True
```

<a id="sb-commands-send_stdin"></a>

### `sb.commands.send_stdin`

**入参**　`(pid, data, request_timeout=None)`。`data` 可传 `str` 或 `bytes`。目标进程需已开启标准输入。

**出参**　`None`。

**调用示例**

```python
h = sb.commands.run('read -r value; printf "received:%s" "$value"', background=True, stdin=True, timeout=18, request_timeout=7)
print(repr(sb.commands.send_stdin(h.pid, "café\n", request_timeout=7)))
print(repr(h.wait()))
```

**实际输出**

```text
None
CommandResult(stderr='', stdout='received:café', exit_code=0, error=None)
```

<a id="sb-commands-close_stdin"></a>

### `sb.commands.close_stdin`

**入参**　`(pid, request_timeout=None)`。`pid` 是已开启标准输入的进程 ID。

**出参**　`None`。进程收到输入结束信号（EOF）。

**调用示例**

```python
h = sb.commands.run('cat; printf "done"', background=True, stdin=True, timeout=18, request_timeout=7)
print(repr(sb.commands.close_stdin(h.pid, request_timeout=7)))
print(repr(h.wait()))
```

**实际输出**

```text
None
CommandResult(stderr='', stdout='done', exit_code=0, error=None)
```

<a id="sb-commands-run"></a>

### `sb.commands.run`

**入参**　`(cmd, background=None, envs=None, user=None, cwd=None, on_stdout=None, on_stderr=None, stdin=None, timeout=60, request_timeout=None)`。`cmd` 是命令字符串。`cwd` 是实例内的工作目录。传 `None` 或省略时不发送，`""` 按空字符串发送，`"/tmp"` 指定目录。`envs` 是传给进程的环境变量。

**出参**　前台为 `CommandResult`，可读 `stdout`、`stderr` 和 `exit_code`。退出码非零时抛出 `CommandExitException`。传 `background=True` 时，同步返回 `CommandHandle`，异步返回 `AsyncCommandHandle`。

**调用示例**

```python
print(repr(sb.commands.run("printf ready", timeout=7, request_timeout=6)))
```

**实际输出**

```text
CommandResult(stderr='', stdout='ready', exit_code=0, error=None)
```

<a id="sb-commands-connect"></a>

### `sb.commands.connect`

**入参**

| 调用 | 参数 |
| --- | --- |
| 同步 | `(pid, timeout=60, request_timeout=None)` |
| 异步 | `(pid, timeout=60, request_timeout=None, on_stdout=None, on_stderr=None)` |

**出参**　同步为 `CommandHandle`，异步为 `AsyncCommandHandle`。`pid` 是所连接进程的 ID。

**调用示例**

```python
h = sb.commands.run('read -r value; printf "received:%s" "$value"', background=True, stdin=True, timeout=18, request_timeout=7)
_ = h.disconnect()
resumed = sb.commands.connect(h.pid, timeout=18, request_timeout=7)
print(repr({"type": type(resumed).__name__, "pid": resumed.pid}))
_ = sb.commands.send_stdin(resumed.pid, "reconnected\n", request_timeout=7)
print(repr(resumed.wait()))
```

**实际输出**

```text
{'type': 'CommandHandle', 'pid': 589}
CommandResult(stderr='', stdout='received:reconnected', exit_code=0, error=None)
```

<a id="sb-pty-kill"></a>

### `sb.pty.kill`

**入参**　`(pid, request_timeout=None)`。`pid` 是终端进程 ID。

**出参**　`bool`。成功发送终止信号时为 `True`，找不到 PID 时为 `False`。

**调用示例**

```python
term = sb.pty.create(PtySize(rows=28, cols=82), timeout=18, request_timeout=7)
print(repr(sb.pty.kill(term.pid, request_timeout=7)))
```

**实际输出**

```text
True
```

<a id="sb-pty-send_stdin"></a>

### `sb.pty.send_stdin`

**入参**　`(pid, data, request_timeout=None)`。`data` 是写入终端的 `bytes`。

**出参**　`None`。终端输出通过回调返回。

**调用示例**

```python
term = sb.pty.create(PtySize(rows=28, cols=82), timeout=18, request_timeout=7)
print(repr(sb.pty.send_stdin(term.pid, b"printf 'reply=%03d\\n' 12; exit\n", request_timeout=7)))
chunks = []
_ = term.wait(on_pty=chunks.append)
print(repr([line for line in b"".join(chunks).splitlines() if line == b"reply=012"]))
```

**实际输出**

```text
None
[b'reply=012']
```

<a id="sb-pty-create"></a>

### `sb.pty.create`

**入参**

| 调用 | 参数 |
| --- | --- |
| 同步 | `(size, user=None, cwd=None, envs=None, timeout=60, request_timeout=None)` |
| 异步 | `(size, on_data, user=None, cwd=None, envs=None, timeout=60, request_timeout=None)` |

`cwd` 是实例内的工作目录。传 `None` 或省略时不发送，`""` 按空字符串发送，`"/tmp"` 指定目录。

`size` 用 `PtySize(rows=行数, cols=列数)`。异步的 `on_data` 接收终端输出的字节。

**出参**　同步为 `CommandHandle`，异步为 `AsyncCommandHandle`。`pid` 是终端进程 ID。

**调用示例**

```python
term = sb.pty.create(PtySize(rows=28, cols=82), timeout=18, request_timeout=7)
print(repr({"type": type(term).__name__, "pid": term.pid}))
```

**实际输出**

```text
{'type': 'CommandHandle', 'pid': 629}
```

<a id="sb-pty-connect"></a>

### `sb.pty.connect`

**入参**

| 调用 | 参数 |
| --- | --- |
| 同步 | `(pid, timeout=60, request_timeout=None)` |
| 异步 | `(pid, on_data, timeout=60, request_timeout=None)` |

异步的 `on_data` 接收终端输出的字节。

**出参**　同步为 `CommandHandle`，异步为 `AsyncCommandHandle`。`pid` 是终端进程 ID。

**调用示例**

```python
term = sb.pty.create(PtySize(rows=28, cols=82), timeout=18, request_timeout=7)
_ = term.disconnect()
t = sb.pty.connect(term.pid, timeout=18, request_timeout=7)
print(repr({"type": type(t).__name__, "pid": t.pid}))
_ = sb.pty.send_stdin(t.pid, b"exit\n", request_timeout=7)
print(repr(t.wait().exit_code))
```

**实际输出**

```text
{'type': 'CommandHandle', 'pid': 647}
0
```

<a id="sb-pty-resize"></a>

### `sb.pty.resize`

**入参**　`(pid, size, request_timeout=None)`。`size` 用 `PtySize(rows=行数, cols=列数)`。

**出参**　`None`。

**调用示例**

```python
term = sb.pty.create(PtySize(rows=28, cols=82), timeout=18, request_timeout=7)
print(repr(sb.pty.resize(term.pid, PtySize(rows=37, cols=97), request_timeout=7)))
_ = sb.pty.send_stdin(term.pid, b"stty size; exit\n")
chunks = []
_ = term.wait(on_pty=chunks.append)
print(repr([line for line in b"".join(chunks).splitlines() if line == b"37 97"]))
```

**实际输出**

```text
None
[b'37 97']
```

<a id="sb-files-read"></a>

### `sb.files.read`

**入参**　`(path, format='text', user=None, request_timeout=None, gzip=False, stream_idle_timeout=None)`。`stream_idle_timeout` 只用于异步流式读取。

**出参**　`format="text"` 返回 `str`，`"bytes"` 返回 `bytearray`。`"stream"` 在同步调用中返回 `FileStreamReader`，在异步调用中返回 `AsyncFileStreamReader`。

**调用示例**

```python
print(repr(sb.files.read("/tmp/target-sdk-docs/doc.bin", format="bytes", request_timeout=8)))
```

**实际输出**

```text
bytearray(b'A\x00\xff\n')
```

<a id="sb-files-write"></a>

### `sb.files.write`

**入参**　`(path, data, user=None, request_timeout=None, gzip=False, use_octet_stream=None, metadata=None)`。`data` 可传 `str`、`bytes` 或已打开的文件。`str` 是文件内容。

**出参**　`WriteInfo`。可读 `name`、`path` 和 `type`。

**调用示例**

```python
print(repr(sb.files.write("/tmp/target-sdk-docs/doc.bin", b"A\x00\xff\n", request_timeout=8)))
```

**实际输出**

```text
WriteInfo(name='doc.bin', type=<FileType.FILE: 'file'>, path='/tmp/target-sdk-docs/doc.bin', metadata=None)
```

<a id="sb-files-write_files"></a>

### `sb.files.write_files`

**入参**　`(files, user=None, request_timeout=None, gzip=False, use_octet_stream=None, metadata=None)`。`files` 是字典列表，每项填写实例内的 `path` 和要写入的 `data`。

**出参**　`list[WriteInfo]`。每项的 `path` 是写入位置。批量上传报错时，其他文件可能已经写入或仍在写入。

**调用示例**

```python
print(repr(sb.files.write_files([{"path": "/tmp/target-sdk-docs/first.txt", "data": "first"}, {"path": "/tmp/target-sdk-docs/second.txt", "data": "second"}], request_timeout=8)))
```

**实际输出**

```text
[WriteInfo(name='first.txt', type=<FileType.FILE: 'file'>, path='/tmp/target-sdk-docs/first.txt', metadata=None), WriteInfo(name='second.txt', type=<FileType.FILE: 'file'>, path='/tmp/target-sdk-docs/second.txt', metadata=None)]
```

<a id="sb-files-list"></a>

### `sb.files.list`

**入参**　`(path, depth=1, user=None, request_timeout=None)`。

**出参**　`list[EntryInfo]`。每项的 `path`、`size`、`type` 分别是路径、字节数和文件类型。

**调用示例**

```python
print(repr(sb.files.list("/tmp/target-sdk-docs", request_timeout=8)))
```

**实际输出**

```text
[EntryInfo(name='doc.bin', type=<FileType.FILE: 'file'>, path='/tmp/target-sdk-docs/doc.bin', metadata=None, size=4, mode=420, permissions='-rw-r--r--', owner='user', group='user', modified_time=datetime.datetime(2026, 12, 4, 6, 56, 13, 325826, tzinfo=datetime.timezone.utc), symlink_target=None), EntryInfo(name='first.txt', type=<FileType.FILE: 'file'>, path='/tmp/target-sdk-docs/first.txt', metadata=None, size=5, mode=420, permissions='-rw-r--r--', owner='user', group='user', modified_time=datetime.datetime(2026, 12, 4, 6, 56, 13, 341825, tzinfo=datetime.timezone.utc), symlink_target=None), EntryInfo(name='second.txt', type=<FileType.FILE: 'file'>, path='/tmp/target-sdk-docs/second.txt', metadata=None, size=6, mode=420, permissions='-rw-r--r--', owner='user', group='user', modified_time=datetime.datetime(2026, 12, 4, 6, 56, 13, 341825, tzinfo=datetime.timezone.utc), symlink_target=None)]
```

<a id="sb-files-exists"></a>

### `sb.files.exists`

**入参**　`(path, user=None, request_timeout=None)`。

**出参**　`bool`，表示路径是否存在。

**调用示例**

```python
print(repr(sb.files.exists("/tmp/target-sdk-docs/doc.bin", request_timeout=8)))
```

**实际输出**

```text
True
```

<a id="sb-files-get_info"></a>

### `sb.files.get_info`

**入参**　`(path, user=None, request_timeout=None)`。

**出参**　`EntryInfo`。`size` 的单位是字节，`modified_time` 是带时区的 `datetime`。

**调用示例**

```python
print(repr(sb.files.get_info("/tmp/target-sdk-docs/doc.bin", request_timeout=8)))
```

**实际输出**

```text
EntryInfo(name='doc.bin', type=<FileType.FILE: 'file'>, path='/tmp/target-sdk-docs/doc.bin', metadata=None, size=4, mode=420, permissions='-rw-r--r--', owner='user', group='user', modified_time=datetime.datetime(2026, 12, 4, 6, 56, 13, 325826, tzinfo=datetime.timezone.utc), symlink_target=None)
```

<a id="sb-files-remove"></a>

### `sb.files.remove`

**入参**　`(path, user=None, request_timeout=None)`。

**出参**　`None`。

**调用示例**

```python
print(repr(sb.files.remove("/tmp/target-sdk-docs/renamed.txt", request_timeout=8)))
print(repr(sb.files.exists("/tmp/target-sdk-docs/renamed.txt", request_timeout=8)))
```

**实际输出**

```text
None
False
```

<a id="sb-files-rename"></a>

### `sb.files.rename`

**入参**　`(old_path, new_path, user=None, request_timeout=None)`。`old_path`、`new_path` 都是实例内的路径。

**出参**　`EntryInfo`，`name`、`path` 是移动后的名称和路径。

**调用示例**

```python
print(repr(sb.files.rename("/tmp/target-sdk-docs/first.txt", "/tmp/target-sdk-docs/renamed.txt", request_timeout=8)))
```

**实际输出**

```text
EntryInfo(name='renamed.txt', type=<FileType.FILE: 'file'>, path='/tmp/target-sdk-docs/renamed.txt', metadata=None, size=5, mode=420, permissions='-rw-r--r--', owner='user', group='user', modified_time=datetime.datetime(2026, 12, 4, 6, 56, 13, 341825, tzinfo=datetime.timezone.utc), symlink_target=None)
```

<a id="sb-files-make_dir"></a>

### `sb.files.make_dir`

**入参**　`(path, user=None, request_timeout=None)`。

**出参**　`bool`。本例的 envd 0.6.1 新建目录时返回 `True`，目录已存在时返回 `False`。

**调用示例**

```python
print(repr(sb.files.make_dir("/tmp/target-sdk-docs", request_timeout=8)))
print(repr(sb.files.make_dir("/tmp/target-sdk-docs", request_timeout=8)))
```

**实际输出**

```text
True
False
```

<a id="sb-files-watch_dir"></a>

### `sb.files.watch_dir`

**入参**

| 调用 | 参数 |
| --- | --- |
| 同步 | `(path, user=None, request_timeout=None, recursive=False, include_entry=False, allow_network_mounts=False)` |
| 异步 | `(path, on_event, on_exit=None, user=None, request_timeout=None, timeout=60, recursive=False, include_entry=False, allow_network_mounts=False)` |

`recursive=True` 要求 envd 至少为 0.1.4。`include_entry=True` 和 `allow_network_mounts=True` 还需地域支持，分别要求至少 0.6.3、0.6.4。在 0.6.1 上开启其中任一项会抛出 `TemplateException`。

**出参**　同步为 `WatchHandle`，异步为 `AsyncWatchHandle`。异步通过 `on_event` 接收 `FilesystemEvent`，每次写入的事件数和顺序可能不同。

**调用示例**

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

**实际输出**

```text
'WatchHandle'
[FilesystemEvent(name='event.txt', type=<FilesystemEventType.CREATE: 'create'>, entry=None), FilesystemEvent(name='event.txt', type=<FilesystemEventType.CHMOD: 'chmod'>, entry=None), FilesystemEvent(name='event.txt', type=<FilesystemEventType.WRITE: 'write'>, entry=None)]
```

## 数据对象与本地辅助方法

本节示例使用以下类型。

```python
from pathlib import Path

from agent_sandbox_sdk import FileContent
from e2b import WriteInfo
```

### 命令句柄

<a id="commandhandle-disconnect"></a>

#### `CommandHandle.disconnect`

**入参**　无。

**出参**　`None`。断开输出连接，进程可继续运行。

**调用示例**

```python
h = sb.commands.run('read -r value; printf "received:%s" "$value"', background=True, stdin=True, timeout=18, request_timeout=7)
print(repr(h.disconnect()))
```

**实际输出**

```text
None
```

<a id="commandhandle-wait"></a>

#### `CommandHandle.wait`

**入参**

| 调用 | 参数 |
| --- | --- |
| 同步 | `(on_pty=None, on_stdout=None, on_stderr=None)` |
| 异步 | `()` |

同步可传输出回调，异步使用命令或终端连接时已设置的回调。

**出参**　`CommandResult`。可读 `stdout`、`stderr` 和 `exit_code`。退出码非零时抛出 `CommandExitException`。

**调用示例**

```python
h = sb.commands.run("printf waiter", background=True, timeout=7, request_timeout=6)
print(repr(h.wait()))
```

**实际输出**

```text
CommandResult(stderr='', stdout='waiter', exit_code=0, error=None)
```

<a id="commandhandle-kill"></a>

#### `CommandHandle.kill`

**入参**　无。

**出参**　`bool`。成功发送终止信号时为 `True`，找不到 PID 时为 `False`。

**调用示例**

```python
h = sb.commands.run("exec sleep 30", background=True, timeout=28, request_timeout=7)
print(repr(h.kill()))
```

**实际输出**

```text
True
```

<a id="commandhandle-send_stdin"></a>

#### `CommandHandle.send_stdin`

**入参**　`(data, request_timeout=None)`。`data` 可传 `str` 或 `bytes`。仅用于已开启标准输入的命令进程。

**出参**　`None`。终端句柄调用此方法会抛出 `SandboxException`。

**调用示例**

```python
h = sb.commands.run('read -r value; printf "received:%s" "$value"', background=True, stdin=True, timeout=18, request_timeout=7)
print(repr(h.send_stdin(b"hello\n", request_timeout=7)))
print(repr(h.wait()))
```

**实际输出**

```text
None
CommandResult(stderr='', stdout='received:hello', exit_code=0, error=None)
```

<a id="commandhandle-close_stdin"></a>

#### `CommandHandle.close_stdin`

**入参**　`(request_timeout=None)`。仅用于已开启标准输入的命令进程，要求 envd 至少为 0.5.2。

**出参**　`None`。终端句柄调用此方法会抛出 `SandboxException`。

**调用示例**

```python
h = sb.commands.run('cat; printf "done"', background=True, stdin=True, timeout=18, request_timeout=7)
print(repr(h.close_stdin(request_timeout=7)))
print(repr(h.wait()))
```

**实际输出**

```text
None
CommandResult(stderr='', stdout='done', exit_code=0, error=None)
```

### 目录监听句柄

<a id="watchhandle-stop"></a>

#### `WatchHandle.stop`

**入参**

| 调用 | 参数 |
| --- | --- |
| 同步 | `(request_timeout=None)` |
| 异步 | `()` |

**出参**　`None`。已停止的同步句柄再次读取事件时会抛出 `SandboxException`。

**调用示例**

```python
watch = sb.files.watch_dir("/tmp/target-sdk-docs", request_timeout=6)
print(repr(watch.stop(request_timeout=6)))
```

**实际输出**

```text
None
```

<a id="watchhandle-get_new_events"></a>

#### `WatchHandle.get_new_events`

**入参**　`(request_timeout=None)`。仅用于同步监听。

**出参**　`list[FilesystemEvent]`。没有新事件时返回 `[]`。每个事件可读 `name` 和 `type.value`。

**调用示例**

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

**实际输出**

```text
[FilesystemEvent(name='event.txt', type=<FilesystemEventType.CHMOD: 'chmod'>, entry=None), FilesystemEvent(name='event.txt', type=<FilesystemEventType.WRITE: 'write'>, entry=None), FilesystemEvent(name='event.txt', type=<FilesystemEventType.WRITE: 'write'>, entry=None)]
```

### 文件读取流

<a id="filestreamreader-close"></a>

#### `FileStreamReader.close`

**入参**　无。

**出参**　`None`。关闭同步的文件下载流。

**调用示例**

```python
stream = sb.files.read("/tmp/target-sdk-docs/doc.bin", format="stream", request_timeout=8)
print(repr(type(stream).__name__))
print(repr(stream.close()))
```

**实际输出**

```text
'FileStreamReader'
None
```

<a id="asyncfilestreamreader-aclose"></a>

#### `AsyncFileStreamReader.aclose`

**入参**　无。异步调用使用 `await`。

**出参**　`None`。关闭异步的文件下载流。

**调用示例**

```python
stream = await async_sb.files.read("/tmp/target-sdk-docs/doc.bin", format="stream", request_timeout=8)
print(repr(type(stream).__name__))
print(repr(await stream.aclose()))
```

**实际输出**

```text
'AsyncFileStreamReader'
None
```

### 上传回执

<a id="writeinfo-from_dict"></a>

#### `WriteInfo.from_dict`

**入参**　`(payload)`。`payload` 是字典，须含 `name` 和 `path`。

**出参**　`WriteInfo`。可读 `name`、`path`、`type` 和 `metadata`。

**调用示例**

```python
from agent_sandbox_sdk import WriteInfo

result = WriteInfo.from_dict({"name": "plan.txt", "path": "/work/plan.txt", "type": "file"})
print(result)
```

**实际输出**

```text
WriteInfo(name='plan.txt', type=<FileType.FILE: 'file'>, path='/work/plan.txt', metadata=None)
```

### 模板构建配方

<a id="template-from_image"></a>

#### `Template.from_image`

**入参**　`(image, username=None, password=None)`。`image` 是镜像地址。私有镜像需要认证时，一起提供 `username` 和 `password`。

**出参**　`TemplateRecipe`。

**调用示例**

```python
recipe = client.Template().from_image("python:3.12-slim")
print(recipe)
```

**实际输出**

```text
<agent_sandbox_sdk._recipe.TemplateRecipe object at <memory-address>>
```

<a id="templaterecipe-run_cmd"></a>

#### `TemplateRecipe.run_cmd`

**入参**　`(command, user=None)`。`command` 可传命令字符串或字符串列表，`user` 是执行命令的用户名。

**出参**　`TemplateRecipe`，即原配方对象。

**调用示例**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.run_cmd(["python -V", "pwd"], user="app")
print(result)
print(result is recipe)
```

**实际输出**

```text
<agent_sandbox_sdk._recipe.TemplateRecipe object at <memory-address>>
True
```

<a id="templaterecipe-set_user"></a>

#### `TemplateRecipe.set_user`

**入参**　`(user)`。`user` 是用户名或 UID 字符串。

**出参**　`TemplateRecipe`，即原配方对象。

**调用示例**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_user("app")
print(result)
print(result is recipe)
```

**实际输出**

```text
<agent_sandbox_sdk._recipe.TemplateRecipe object at <memory-address>>
True
```

<a id="templaterecipe-set_workdir"></a>

#### `TemplateRecipe.set_workdir`

**入参**　`(workdir)`。`workdir` 可传 `str` 或 `pathlib.Path`。

**出参**　`TemplateRecipe`，即原配方对象。

**调用示例**

```python
from pathlib import Path

recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_workdir(Path("/opt/app"))
print(result)
print(result is recipe)
```

**实际输出**

```text
<agent_sandbox_sdk._recipe.TemplateRecipe object at <memory-address>>
True
```

<a id="templaterecipe-set_envs"></a>

#### `TemplateRecipe.set_envs`

**入参**　`(envs)`。`envs` 是环境变量字典，键和值都是字符串。

**出参**　`TemplateRecipe`，即原配方对象。

**调用示例**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_envs({"LANG": "C", "MODE": "test"})
print(result)
print(result is recipe)
```

**实际输出**

```text
<agent_sandbox_sdk._recipe.TemplateRecipe object at <memory-address>>
True
```

<a id="templaterecipe-set_start_cmd"></a>

#### `TemplateRecipe.set_start_cmd`

**入参**　`(start_cmd, ready_cmd)`。`start_cmd` 是启动命令，`ready_cmd` 是就绪检查，可传命令字符串或 E2B 的 `ReadyCmd`。

**出参**　`FinalTemplateRecipe`，包含启动命令和就绪检查命令的新配方。将返回对象直接传给普通模板的 `Template.create(..., build_config=result)`。

**调用示例**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_start_cmd("python -m http.server 8000", "curl -fsS http://localhost:8000/")
print(type(result).__name__)
print(result is recipe)
```

**实际输出**

```text
FinalTemplateRecipe
False
```

<a id="templaterecipe-set_ready_cmd"></a>

#### `TemplateRecipe.set_ready_cmd`

**入参**　`(ready_cmd)`。`ready_cmd` 是就绪检查，可传命令字符串或 E2B 的 `ReadyCmd`。

**出参**　`FinalTemplateRecipe`，包含新就绪检查命令的配方。将返回对象直接传给普通模板的 `Template.create(..., build_config=result)`。

**调用示例**

```python
recipe = client.Template().from_image("python:3.12-slim")
result = recipe.set_ready_cmd("test -s /tmp/ready")
print(type(result).__name__)
print(result is recipe)
```

**实际输出**

```text
FinalTemplateRecipe
False
```

### 从本地路径或 Base64 取得内容

<a id="filecontent-from_path"></a>

#### `FileContent.from_path`

**入参**　`(file_path, *, encoding=None)`。`file_path` 是本机文件路径，可传 `str` 或 `pathlib.Path`。

**出参**　默认返回 `bytes`，指定 `encoding` 时返回 `str`，保留文件中的换行。

**调用示例**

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

**实际输出**

```text
b'A\r\n'
'A\r\n'
```

<a id="filecontent-from_base64"></a>

#### `FileContent.from_base64`

**入参**　`(base64_data, *, encoding=None)`。`base64_data` 是标准 Base64 文本或字节。

**出参**　解码后默认返回 `bytes`，指定 `encoding` 时返回 `str`。

**调用示例**

```python
raw = FileContent.from_base64("QQA=")
text = FileContent.from_base64(b"SGk=", encoding="ascii")
print(repr(raw))
print(repr(text))
```

**实际输出**

```text
b'A\x00'
'Hi'
```

<a id="filecontent-open"></a>

#### `FileContent.open`

**入参**　`(file_path)`。`file_path` 是本机文件路径，可传 `str` 或 `pathlib.Path`。

**出参**　`ContextManager[BinaryIO]`。`with` 中的值是已打开的二进制文件，退出时关闭。

**调用示例**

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

**实际输出**

```text
BufferedReader b'A\x00' False
True
```

## MCP 网关、实例指标和本地辅助方法

### `sb.get_mcp_url`

**入参**

从已连接的实例直接调用，无需参数。

**出参**　返回字符串，包含实例的 HTTPS 业务域名、50005 端口路由和 `/mcp`。模板须在该端口运行兼容网关。受保护的业务端口还需实例的流量凭据。

```python
url = sb.get_mcp_url()
print(url == f"https://{sb.get_host(50005)}/mcp")
```

实际输出为 `True`。异步实例也可直接读取 URL。

### `sb.get_mcp_token`

**入参**

从已连接的实例直接调用，无需参数。异步调用使用 `await sb.get_mcp_token()`。

**出参**　通过 envd 以 root 读取网关的 `/etc/mcp-gateway/.token`，保留文件内容。每次调用都会重新读取文件。缺少该文件时会抛出 `FileNotFoundException`。模型凭据和 Team API Key 各有自己的认证用途。

```python
token = sb.get_mcp_token()
print(bool(token))
```

在带令牌文件的实例上，实际输出为 `True`。杭州受保护实例上的测试网关使用此令牌完成了初始化、列出工具和调用工具。网关拒绝错误的 Bearer 令牌时返回 401，平台拒绝缺少流量令牌的请求时返回 403。

### `sb.get_metrics`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `sandbox_id` | `str` | 必填 | 按 ID 调用时填写。 `client.Sandbox.get_metrics(sandbox_id, ...)` 指定目标。实例方法使用已连接实例的 ID。 |
| `start`、`end` | `datetime` | 非必填 | 查询起止时间，发送 Unix 整秒。可以只指定一个时间。 |
| `api_key`、`domain`、`api_url` | `str` | 非必填 | Team API Key、地域域名、指标 API 地址。显式 URL 优先，更换地址需使用该端点的凭据。 |
| `headers`、`api_headers` | `dict[str, str]` | 非必填 | 额外请求头，同名时 `api_headers` 优先。 |
| `request_timeout`、`retries` | `float`、`int` | 非必填 | 请求时限以秒计，0 取消该时限。限流响应有有效 Retry-After 时按重试上限等待，传 0 禁用重试。 |
| `debug`、`validate_api_key` | `bool` | 非必填 | debug 模式返回空列表。上游已停用 API Key 格式校验，保留该选项。 |
| `proxy`、`sandbox_url` | HTTPX 代理配置、`str` | 非必填 | 代理用于指标请求，`sandbox_url` 是实例数据地址选项。指标由 Team 服务返回。 |

使用标准公网 POP 地址时，SDK 可推导对应地域的实例指标入口。其他地址请在调用时指定指标 API 地址或设置 `E2B_API_URL`。以下调用从环境变量 `E2B_API_KEY` 读取对应地址和 Team 的有效 Key。也可在调用时直接传入 `api_key`。

**出参**　返回 `list[SandboxMetrics]`。每项含 `timestamp`、`cpu_count`、`cpu_used_pct`、`mem_used`、`mem_total`、`mem_cache`、`disk_used`、`disk_total`。内存和磁盘数值以字节计。服务可能返回空列表，分钟采样的磁盘和页缓存字段以地域服务提供的值为准。

```python
from datetime import datetime, timedelta, timezone
now = datetime.now(timezone.utc)
samples = sb.get_metrics(start=now - timedelta(minutes=20), end=now)
print(any(point.cpu_count > 0 and point.mem_total > 0 for point in samples))
```

杭州已有采样的实例实际输出为 `True`。查询已终止实例可用 `client.Sandbox.get_metrics(sandbox_id, start=..., end=...)`，异步入口为 `client.AsyncSandbox.get_metrics`。此操作使用实例所在地域的 Team API Key。两种调用都访问 Team 网关，无需实例在线，也不要求 envd 版本。

指标请求失败时，可以继续捕获 E2B 的 `SandboxException`，404 对应 `SandboxNotFoundException`。从异常的 `status_code`、`request_id`、`message` 和 `headers` 可读取 HTTP 状态、请求 ID、服务消息和公开响应头。`code` 是业务码的文本，`raw_code` 保留服务返回的原类型，`details` 和 `access_denied_detail` 保留服务提供的错误详情。未提供的业务码和详情为 `UNSET`。

### 文件详情与就绪命令

`EntryInfo.from_dict(payload)` 从已有文件详情创建类型化对象。字典包括 `name`、`path`、`type`、`size`、`mode`、`permissions`、`owner`、`group`、`modified_time` 和可选的 `metadata`、`symlink_target`。时间可用带时区的 datetime 或 RFC 3339 字符串，JSON 也可使用 `modifiedTime`、`symlinkTarget`。上传回执用 `WriteInfo.from_dict`。传入字符串构造 `ReadyCmd`，用 `get_cmd()` 取得模板就绪命令。

```python
from agent_sandbox_sdk import EntryInfo, ReadyCmd
entry = EntryInfo.from_dict(dict(name="a", path="/a", type="file", size=3, mode=420,
    permissions="rw-r--r--", owner="user", group="user", modified_time="2026-12-11T12:00:00Z"))
print(entry.size, ReadyCmd("test -f /a").get_cmd())
```

输出为 `3 test -f /a`。

### 生成模板就绪检查命令

这些函数在本地返回 `ReadyCmd`。创建模板时可将命令用于启动后的就绪检查。检查端口需要镜像提供 `ss`，检查进程需要 `pgrep`，检查 URL 需要 `curl` 和 `grep`。

从 `agent_sandbox_sdk` 导入所需函数，用 `get_cmd()` 读取命令文本。配方方法也可直接接收 `ReadyCmd`。

```python
from agent_sandbox_sdk import wait_for_port

recipe = client.Template().from_image(image)
build = recipe.set_start_cmd("python3 -m http.server 8080", wait_for_port(8080))
```

| 就绪条件 | 调用 |
| --- | --- |
| 文件存在 | `wait_for_file("/srv/ready")` |
| 监听指定端口 | `wait_for_port(8080)` |
| 进程匹配名称 | `wait_for_process("worker")` |
| 等待一段时间 | `wait_for_timeout(2500)`，毫秒向下取整到秒，最短一秒 |
| URL 返回指定 HTTP 状态 | `wait_for_url("http://localhost:8080/health", status_code=204)`，省略状态码时为 200 |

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

使用真实实例的 envd 令牌即可在本地签名。若只需文件 URL，请使用实例的[下载](#sbdownload_url)或[上传](#sbupload_url)方法。受保护实例可能还要求请求携带 `X-Access-Token`。
