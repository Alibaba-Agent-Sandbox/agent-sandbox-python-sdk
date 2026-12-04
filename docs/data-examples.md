# 实例方法和本地工具的输入与返回

实例示例注明各次运行的来源。下列成组的历史样本取自 `0.0.1-preview` 的实际运行；0.0.1 安装包在同地域真实 envd 的字节往返另见[文件输入和实际返回](data.md#文件输入和实际返回)。两版使用同一基础 E2B Python `2.51.0`。文件、命令和终端的输出保留当次真实取值，实例标识、主机、令牌和内存地址用尖括号脱敏。文中 `Template().from_image`、六个配方步骤、三个 `FileContent` 方法和 `WriteInfo.from_dict` 的输入也已在目标版安装包运行，打印结果保持一致，地址仍按相同规则脱敏。在 `0.0.1` 重跑远端方法前，先取得目标 POP 创建或连接结果，再绑定同一实例经确认的 envd 版本和地址。[实例绑定与版本条件](data.md)

## Sandbox 数据方法

下列示例中的 `sb` 是已连接的 `Sandbox` 或 `AsyncSandbox`。异步实例在调用远端方法时使用 `await`。`get_host`、`download_url`、`upload_url` 在两种实例上都直接返回字符串。使用签名 URL 时，请求还需满足目标实例的访问策略。

本节示例由杭州同地域客户端访问私有 `base` 实例的公网 envd `0.5.2`。从工作站访问时，列进程和建立 PTY 均出现过超时。文件示例共用实例内目录 `/tmp/preview-sdk-docs`。用 `files.make_dir` 创建该目录，用 `files.write` 写入 `doc.bin`，用 `files.write_files` 写入 `first.txt` 和 `second.txt`，即可运行后续查询、重命名、删除和读取流的示例。监听示例展示了首次写入 `event.txt` 时的同一组事件，单独复现可以使用空目录。终端使用 `from e2b import PtySize`。异步读取流示例中的 `async_sb` 是连接同一实例的 `AsyncSandbox`。

### 参数和返回对象

| 参数 | Python 类型与约定 |
| --- | --- |
| `path`、`old_path`、`new_path`、`cwd`、`cmd`、`user` | 路径、命令及用户名为字符串。文件方法的路径属于实例。未指定 `user` 时按当前 envd 的用户规则执行。 |
| `pid`、`port`、`depth`、`size` | PID 和端口为整数。目录深度为整数，默认 1。终端尺寸用 `PtySize(rows=int, cols=int)`。 |
| `request_timeout`、`timeout`、`stream_idle_timeout`、`use_signature_expiration` | 前三者接受浮点秒数或 `None`。同步命令和 PTY 的流式调用保留 `request_timeout`，流的期限由 `timeout` 控制。异步调用还用 `request_timeout` 限制等待首个事件的时间。URL 签名有效期接受整数秒数或 `None`。 |
| `envs`、`metadata` | 字符串键值字典。命令的 `envs` 传给进程。写文件的 `metadata` 描述文件自定义属性，一次批量调用共用一组值。 |
| `background`、`stdin` | 命令的可选布尔参数，默认均为 `None`。前台返回 `CommandResult`，后台返回同步或异步进程句柄。需要向进程写入时以 `stdin=True` 启动。关闭标准输入要求 envd 至少 0.5.2。 |
| `on_stdout`、`on_stderr`、`on_pty`、`on_data` | 标准输出和错误回调接收 `str`，PTY 回调接收 `bytes`。同步后台命令在 `handle.wait` 传回调。异步命令在 `run` 或 `connect` 传回调，异步 PTY 创建或重连都必传 `on_data`。异步接口接受返回 `None` 的回调，也接受异步回调。 |
| `data`、`files` | 命令标准输入接收 `str` 或 `bytes`，PTY 输入接收 `bytes`。文件写入接收 `str`、`bytes` 或打开的 IO。批量写入接收列表，每项含远端 `path: str` 和上述类型的 `data`，结果为按调用返回的 `list[WriteInfo]`。 |
| `format`、`gzip`、`use_octet_stream` | 文件读取格式为三个字面值之一。压缩开关为布尔值。写入传输选择允许布尔值或 None，版本门槛见下文。 |
| `recursive`、`include_entry`、`allow_network_mounts`、`on_event`、`on_exit` | 三个监听开关为布尔值。异步必传的 `on_event` 接收 `FilesystemEvent`。可选 `on_exit` 接收异常或 None。同步在 `get_new_events()` 取事件。 |

文件读写主要查看 `WriteInfo.path/name/type` 或 `EntryInfo.size/type/path`。命令前台或 `handle.wait()` 返回的 `CommandResult` 提供 `stdout`、`stderr`、`exit_code`。命令列表返回 `list[ProcessInfo]`，可取进程的 `pid`、`cmd`、`args`。创建和连接终端返回进程句柄，终端产生的字节从对应回调取得。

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
print(repr(sb.download_url("/tmp/preview-sdk-docs/doc.bin", use_signature_expiration=60)))
```

**运行输出**

```text
'https://49983-<sandbox-id>.cn-hangzhou.e2b.fc.aliyuncs.com/files?path=%2Ftmp%2Fpreview-sdk-docs%2Fdoc.bin&signature=<signature>&signature_expiration=1796357310'
```

返回值是包含签名的 URL 字符串。示例隐藏了实例 ID 和签名。受保护实例上，单独用签名 URL 执行 GET 曾返回 403；加上同一实例的 `X-Access-Token` 后，下载返回 200。

<a id="sb-upload_url"></a>

### `sb.upload_url`

参数 `(path, user=None, use_signature_expiration=None)`。返回 `str`。

**输入**

```python
print(repr(sb.upload_url("/tmp/preview-sdk-docs/doc.bin", use_signature_expiration=60)))
```

**运行输出**

```text
'https://49983-<sandbox-id>.cn-hangzhou.e2b.fc.aliyuncs.com/files?path=%2Ftmp%2Fpreview-sdk-docs%2Fdoc.bin&signature=<signature>&signature_expiration=1796357310'
```

返回值是包含签名的 URL 字符串。示例隐藏了实例 ID 和签名。上传使用 multipart POST。在受保护实例上，单用签名 URL 曾返回 403。加上同一实例的 `X-Access-Token` 后，0.5.2 返回 201，0.6.1 返回 200，两次均已读回上传的字节。

<a id="sb-get_host"></a>

### `sb.get_host`

参数 `(port)`。返回 `str`。

**输入**

```python
print(repr(sb.get_host(49983)))
```

**运行输出**

```text
'49983-<sandbox-id>.cn-hangzhou.e2b.fc.aliyuncs.com'
```

可以把返回的主机名与 `https://` 拼接以访问该端口。这里传入的是 envd 端口；业务端口遵循自己的访问策略。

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
[{'pid': 3, 'cmd': '/bin/bash', 'args': ['-l', '-c', 'exec sleep 30']}]
```

`rows` 是 `list[ProcessInfo]`。示例只打印本次启动的进程，并选取其 PID、命令和参数。Python 属性可通过 `p.pid`、`p.cmd`、`p.args` 读取。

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

输入为进程的 PID。返回 `True` 表示已向该进程执行终止操作。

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

第一行是写入标准输入的返回值，第二行是进程结束后的 `CommandResult`。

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
{'type': 'CommandHandle', 'pid': 10}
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

示例先创建一个终端，然后用该终端的 PID 终止它。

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

第一行是发送字节后的返回值。第二行从终端回调中选取了命令输出的 `reply=012`。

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
{'type': 'CommandHandle', 'pid': 11}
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
{'type': 'CommandHandle', 'pid': 13}
0
```

示例打印重连句柄的类型和 PID。向这个终端发送 `exit` 后可从 `wait()` 结果取得退出码。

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

尺寸以行和列表示。第二行选取终端里运行 `stty size` 实际输出的行。

<a id="sb-files-read"></a>

### `sb.files.read`

参数 `(path, format='text', user=None, request_timeout=None, gzip=False, stream_idle_timeout=None)`。返回 `str`、`bytearray`、`FileStreamReader`、`AsyncFileStreamReader`。

**输入**

```python
print(repr(sb.files.read("/tmp/preview-sdk-docs/doc.bin", format="bytes", request_timeout=8)))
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
print(repr(sb.files.write("/tmp/preview-sdk-docs/doc.bin", b"A\x00\xff\n", request_timeout=8)))
```

**运行输出**

```text
WriteInfo(name='doc.bin', type=None, path='/tmp/preview-sdk-docs/doc.bin', metadata=None)
```

返回 `WriteInfo`。本次写响应的 `type` 和 `metadata` 均为 `None`。可用 `result.path` 取实例内路径。

<a id="sb-files-write_files"></a>

### `sb.files.write_files`

参数 `(files, user=None, request_timeout=None, gzip=False, use_octet_stream=None, metadata=None)`。返回 `list[WriteInfo]`。

**输入**

```python
print(repr(sb.files.write_files([{"path": "/tmp/preview-sdk-docs/first.txt", "data": "first"}, {"path": "/tmp/preview-sdk-docs/second.txt", "data": "second"}], request_timeout=8)))
```

**运行输出**

```text
[WriteInfo(name='first.txt', type=None, path='/tmp/preview-sdk-docs/first.txt', metadata=None), WriteInfo(name='second.txt', type=None, path='/tmp/preview-sdk-docs/second.txt', metadata=None)]
```

返回 `list[WriteInfo]`。例如用 `rows[0].path` 取得一个目标路径。批次单项失败时，其他项可能已经写入，可按各路径回读。

<a id="sb-files-list"></a>

### `sb.files.list`

参数 `(path, depth=1, user=None, request_timeout=None)`。返回 `list[EntryInfo]`。

**输入**

```python
print(repr(sb.files.list("/tmp/preview-sdk-docs", request_timeout=8)))
```

**运行输出**

```text
[EntryInfo(name='doc.bin', type=<FileType.FILE: 'file'>, path='/tmp/preview-sdk-docs/doc.bin', metadata=None, size=4, mode=420, permissions='-rw-r--r--', owner='1000', group='1000', modified_time=datetime.datetime(2026, 12, 4, 4, 7, 30, tzinfo=datetime.timezone.utc), symlink_target=None), EntryInfo(name='first.txt', type=<FileType.FILE: 'file'>, path='/tmp/preview-sdk-docs/first.txt', metadata=None, size=5, mode=420, permissions='-rw-r--r--', owner='1000', group='1000', modified_time=datetime.datetime(2026, 12, 4, 4, 7, 31, tzinfo=datetime.timezone.utc), symlink_target=None), EntryInfo(name='second.txt', type=<FileType.FILE: 'file'>, path='/tmp/preview-sdk-docs/second.txt', metadata=None, size=6, mode=420, permissions='-rw-r--r--', owner='1000', group='1000', modified_time=datetime.datetime(2026, 12, 4, 4, 7, 31, tzinfo=datetime.timezone.utc), symlink_target=None)]
```

返回 `list[EntryInfo]`。例如用 `row.path`、`row.size` 和 `row.type.value` 读取路径、字节数和文件类型。

<a id="sb-files-exists"></a>

### `sb.files.exists`

参数 `(path, user=None, request_timeout=None)`。返回 `bool`。

**输入**

```python
print(repr(sb.files.exists("/tmp/preview-sdk-docs/doc.bin", request_timeout=8)))
```

**运行输出**

```text
True
```

这里查询的是前面写入的二进制文件。

<a id="sb-files-get_info"></a>

### `sb.files.get_info`

参数 `(path, user=None, request_timeout=None)`。返回 `EntryInfo`。

**输入**

```python
print(repr(sb.files.get_info("/tmp/preview-sdk-docs/doc.bin", request_timeout=8)))
```

**运行输出**

```text
EntryInfo(name='doc.bin', type=<FileType.FILE: 'file'>, path='/tmp/preview-sdk-docs/doc.bin', metadata=None, size=4, mode=420, permissions='-rw-r--r--', owner='1000', group='1000', modified_time=datetime.datetime(2026, 12, 4, 4, 7, 30, tzinfo=datetime.timezone.utc), symlink_target=None)
```

文件详情是 `EntryInfo`。`size` 的单位是字节，`modified_time` 是带时区的 `datetime`。

<a id="sb-files-remove"></a>

### `sb.files.remove`

参数 `(path, user=None, request_timeout=None)`。返回 `None`。

**输入**

```python
print(repr(sb.files.remove("/tmp/preview-sdk-docs/renamed.txt", request_timeout=8)))
print(repr(sb.files.exists("/tmp/preview-sdk-docs/renamed.txt", request_timeout=8)))
```

**运行输出**

```text
None
False
```

第一行是删除调用的返回值，第二行是检查同一路径是否存在的结果。

<a id="sb-files-rename"></a>

### `sb.files.rename`

参数 `(old_path, new_path, user=None, request_timeout=None)`。返回 `EntryInfo`。

**输入**

```python
print(repr(sb.files.rename("/tmp/preview-sdk-docs/first.txt", "/tmp/preview-sdk-docs/renamed.txt", request_timeout=8)))
```

**运行输出**

```text
EntryInfo(name='renamed.txt', type=<FileType.FILE: 'file'>, path='/tmp/preview-sdk-docs/renamed.txt', metadata=None, size=5, mode=420, permissions='-rw-r--r--', owner='1000', group='1000', modified_time=datetime.datetime(2026, 12, 4, 4, 7, 31, tzinfo=datetime.timezone.utc), symlink_target=None)
```

返回 `EntryInfo`，其中 `name`、`path` 指向目标文件。

<a id="sb-files-make_dir"></a>

### `sb.files.make_dir`

参数 `(path, user=None, request_timeout=None)`。返回 `bool`。

**输入**

```python
print(repr(sb.files.make_dir("/tmp/preview-sdk-docs", request_timeout=8)))
print(repr(sb.files.make_dir("/tmp/preview-sdk-docs", request_timeout=8)))
```

**运行输出**

```text
True
True
```

首次创建与再次创建在这个 envd 0.5.2 上都返回 `True`。已有 envd 0.6.1 实例上，第二次调用返回 `False`。

<a id="sb-files-watch_dir"></a>

### `sb.files.watch_dir`

同步参数 `(path, user=None, request_timeout=None, recursive=False, include_entry=False, allow_network_mounts=False)`

异步参数 `(path, on_event, on_exit=None, user=None, request_timeout=None, timeout=60, recursive=False, include_entry=False, allow_network_mounts=False)`。返回 `WatchHandle`、`AsyncWatchHandle`。

**输入**

```python
watch = sb.files.watch_dir("/tmp/preview-sdk-docs", request_timeout=6)
print(repr(type(watch).__name__))
import time
_ = sb.files.write("/tmp/preview-sdk-docs/event.txt", "watch me", request_timeout=8)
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
[FilesystemEvent(name='event.txt', type=<FilesystemEventType.CREATE: 'create'>, entry=None), FilesystemEvent(name='event.txt', type=<FilesystemEventType.WRITE: 'write'>, entry=None), FilesystemEvent(name='event.txt', type=<FilesystemEventType.CHMOD: 'chmod'>, entry=None)]
```

同步调用返回 `WatchHandle`，事件需单独从句柄取出。签名中的高级选项有版本条件。异步调用需传 `on_event`，每次回调收到一个 `FilesystemEvent`。

`files.read` 的 `format` 可为 `"text"`、`"bytes"`、`"stream"`，分别返回 `str`、`bytearray` 或读取流。`stream_idle_timeout` 只在异步流式读取中生效，同步流使用传输层的空闲超时。envd 0.5.2 的文件上传使用未压缩的 multipart。从 0.5.7 起，上传可选 gzip 或 octet-stream。异步批量 octet-stream 上传并发写入，某一项报错后其余上传可能仍在进行，可按各目标路径核对结果。

文件写入的非空 `metadata` 要求 envd 至少为 0.6.2。在 0.6.1，单文件及批量写入都会在上传前抛出 `TemplateException`。阿里云极速版的兼容说明将文件自定义元数据列为未支持，普通写入可省略它。[阿里云极速版兼容说明](https://help.aliyun.com/zh/agent-sandbox/e2b-compatibility-explanation)

目录监听启用 `recursive` 要求 envd 至少为 0.1.4。`include_entry` 和 `allow_network_mounts` 分别要求至少 0.6.3 和 0.6.4，在 0.6.1 启用其中任一项都会在监听前抛出 `TemplateException`。更高版本的阿里云 envd 是否能返回条目信息或网络挂载事件，仍待确认。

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
watch = sb.files.watch_dir("/tmp/preview-sdk-docs", request_timeout=6)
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
watch = sb.files.watch_dir("/tmp/preview-sdk-docs", request_timeout=6)
_ = sb.files.write("/tmp/preview-sdk-docs/event.txt", "watch me", request_timeout=8)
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
[FilesystemEvent(name='event.txt', type=<FilesystemEventType.CREATE: 'create'>, entry=None), FilesystemEvent(name='event.txt', type=<FilesystemEventType.WRITE: 'write'>, entry=None), FilesystemEvent(name='event.txt', type=<FilesystemEventType.CHMOD: 'chmod'>, entry=None)]
```

列表的元素是 `FilesystemEvent`；可用 `event.name`、`event.type.value` 处理。一次轮询也可能返回空列表，本例在自己的等待期限内轮询。

<a id="filestreamreader-close"></a>

### `FileStreamReader.close`

参数 `()`。返回 `None`。

**输入**

```python
stream = sb.files.read("/tmp/preview-sdk-docs/doc.bin", format="stream", request_timeout=8)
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
stream = await async_sb.files.read("/tmp/preview-sdk-docs/doc.bin", format="stream", request_timeout=8)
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
