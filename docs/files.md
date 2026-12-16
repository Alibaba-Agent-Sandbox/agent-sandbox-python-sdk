# 读写文件和监听目录

文件方法中的路径指向沙箱。可直接传入文本或字节，或在本机打开文件后上传。读取时可选择文本、字节或流，监听目录可以获得文件变更事件。[取得沙箱实例](sandbox.md) · [挂载存储卷](volume.md)

**上传和下载**　[`write`](#sbfileswrite)、[`write_files`](#sbfileswrite_files)、[`read`](#sbfilesread)

**查询文件和目录**　[`exists`](#sbfilesexists)、[`get_info`](#sbfilesget_info)、[`list`](#sbfileslist)、[`watch_dir`](#sbfileswatch_dir)

**修改文件和目录**　[`make_dir`](#sbfilesmake_dir)、[`rename`](#sbfilesrename)、[`remove`](#sbfilesremove)

[给外部客户端生成文件签名](data.md#为文件操作生成签名) · [目录监听句柄](#目录监听句柄) · [关闭读取流](#文件读取流) · [从本地文件和 Base64 准备内容](#从本地路径或-base64-取得内容)

以下示例中的 `sb` 为已连接的实例，需要一个本次调用专用的临时目录。每次运行可生成一个新目录。

```python
import secrets

root = "/tmp/sdk-acceptance-" + secrets.token_hex(8)
sb.files.make_dir(root)
```

示例中的运行结果来自杭州 Linux 实例（envd 0.6.1）。进程 ID、临时目录名和事件顺序因每次运行而异。

## 上传本地文件

下面的 `sb` 是已连接到 envd 的实例。`local_path` 指向本机文件，`remote_path` 指向实例内有写权限的位置。`FileContent.open` 在上传期间保持文件打开，退出 `with` 后关闭。

```python
from agent_sandbox_sdk import FileContent


def upload_file(sb, local_path, remote_path):
    with FileContent.open(local_path) as source:
        return sb.files.write(remote_path, source)
```

`sb.files.write(remote_path, "report.pdf")` 会写入文本 `report.pdf`。需要在内存中读取一个小文件时，可用 `FileContent.from_path(local_path)` 取得字节。已有标准 Base64 内容时，可用 `FileContent.from_base64(encoded)` 解码。

## 文件方法

<a id="sb-files-read"></a>

### `sb.files.read`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `format` | `'text' / 'bytes' / 'stream'` | 非必填 | `text`、`bytes` 或 `stream`。默认 `'text'` |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |
| `gzip` | `bool` | 非必填 | `True` 显式请求 gzip。默认 `False` 沿用 HTTP 客户端的压缩协商，仍可能收到 gzip 响应 |
| `stream_idle_timeout` | `float / None` | 非必填 | 异步流等待响应头或下一块的秒数。传 `0` 关闭，同步调用忽略此值。默认 `None` |

**出参**　返回类型由 `format` 决定。

<a id="return-file-stream"></a>

| `files.read` 的 `format` | 同步返回类型 | 异步调用 `await` 后的类型 | 内容 |
| --- | --- | --- | --- |
| `"text"`（默认） | `str` | `str` | 文件文本。 |
| `"bytes"` | `bytearray` | `bytearray` | 文件的全部字节。 |
| `"stream"` | `FileStreamReader` | `AsyncFileStreamReader` | 每次迭代得到一个 `bytes` 块。同步使用 `with` 和 `for`，异步使用 `async with` 和 `async for`。提前结束读取时也可用 `close()` 或 `await aclose()` 关闭流。 |

**调用**

```python
path = root + "/read"
sb.commands.run("printf 'data\\000\\377' > " + path, timeout=18, request_timeout=7)
print(repr(sb.files.read(path, format="bytes", request_timeout=7)))
```

**实际输出**

```text
bytearray(b'data\x00\xff')
```

<a id="sb-files-write"></a>

### `sb.files.write`

在部分 envd 0.6.1 实例上，直接覆盖 `/tmp` 下的同名文件会失败，原内容仍可读。遇到权限错误时，可在自己创建的子目录中写入并回读文件。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `data` | `str / bytes / IO` | 必填 | 写入文件的内容。字符串按文本写入，已打开的文件按内容上传 |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `request_timeout` | `float / None` | 非必填 | 缓冲上传的请求超时秒数。流式上传文件时此值不生效。默认 `None` |
| `gzip` | `bool` | 非必填 | 使用 gzip 上传需 envd 0.5.7 或更高。默认 `False` |
| `use_octet_stream` | `bool / None` | 非必填 | envd 0.5.7 起，文件对象默认使用 octet-stream。也可传 `True` 或 `gzip=True` 启用。较早版本使用 multipart。默认 `None` |
| `metadata` | `dict[str, str] / None` | 非必填 | 写入文件的自定义元数据。提供非空字典需 envd 0.6.2 或更高版本。 |

**出参**　`WriteInfo`。

<a id="return-file-info"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.name` | `str` | 必返 | 文件、目录或链接的名称。 |
| `result.path` | `str` | 必返 | 实例中的路径。 |
| `result.type` | `FileType` 或 `None` | 可为 `None` | 枚举的 `value` 可取 `"file"`、`"dir"`。类型缺失、为数字或无法识别时为 `None`。 |
| `result.metadata` | `dict[str, str]` 或 `None` | 可为 `None` | 文件的自定义元数据。没有元数据时为 `None`。 |

**调用**

```python
result = sb.files.write(root + "/written", b"file\x00\xff", request_timeout=7)
print(repr(result))
```

**实际输出**

```text
WriteInfo(name='written', type=<FileType.FILE: 'file'>, path='/tmp/sdk-acceptance-<run>/written', metadata=None)
```

<a id="sb-files-write_files"></a>

### `sb.files.write_files`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `files` | `list[WriteEntry]` | 必填 | 每项含实例中的 `path` 和待写入的 `data`（文本、字节或已打开的文件） |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `request_timeout` | `float / None` | 非必填 | 缓冲上传的请求超时秒数。流式上传文件时此值不生效。默认 `None` |
| `gzip` | `bool` | 非必填 | 使用 gzip 上传需 envd 0.5.7 或更高。默认 `False` |
| `use_octet_stream` | `bool / None` | 非必填 | envd 0.5.7 起，文件对象默认使用 octet-stream。也可传 `True` 或 `gzip=True` 启用。较早版本使用 multipart。默认 `None` |
| `metadata` | `dict[str, str] / None` | 非必填 | 写入文件的自定义元数据。提供非空字典需 envd 0.6.2 或更高版本。 |

**出参**　`list[WriteInfo]`。`item` 为列表中的一项。同一组 `metadata` 用于批次中的每个文件。批量写入没有整批回滚。发生异常时，已成功写入的文件会保留。重传前请逐项读回核对。

- 普通文本和字节默认以一次 multipart 请求上传。若 multipart 批次中任一路径含双引号或 `U+0000` 至 `U+001F` 的控制字符（如制表符、回车、换行），SDK 改为按输入顺序逐项提交，通过路径参数保留原名。同步和异步都在首次错误处停止。路径能否写入由实例文件服务决定。
- 使用 octet-stream 时逐文件上传。同步调用在首次错误处停止，异步调用可能已经发送其他文件。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.name` | `str` | 必返 | 文件、目录或链接的名称。 |
| `item.path` | `str` | 必返 | 实例中的路径。 |
| `item.type` | `FileType` 或 `None` | 可为 `None` | 枚举的 `value` 可取 `"file"`、`"dir"`。类型缺失、为数字或无法识别时为 `None`。 |
| `item.metadata` | `dict[str, str]` 或 `None` | 可为 `None` | 文件的自定义元数据。没有元数据时为 `None`。 |

**调用**

```python
files = [{"path": root + "/batch1", "data": b"one"},
         {"path": root + "/batch2", "data": b"two\x00\xff"}]
print(repr(sb.files.write_files(files, request_timeout=7)))
```

**实际输出**

```text
[WriteInfo(name='batch1', type=<FileType.FILE: 'file'>, path='/tmp/sdk-acceptance-<run>/batch1', metadata=None), WriteInfo(name='batch2', type=<FileType.FILE: 'file'>, path='/tmp/sdk-acceptance-<run>/batch2', metadata=None)]
```

<a id="sb-files-list"></a>

### `sb.files.list`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `depth` | `int / None` | 非必填 | 列举的目录层数，默认为 `1`。传 `0` 或 `None` 时使用协议默认值 0，遍历范围由 envd 决定 |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`list[EntryInfo]`。`item` 为列表中的一项。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.name` | `str` | 必返 | 文件、目录或链接的名称。 |
| `item.path` | `str` | 必返 | 实例中的路径。 |
| `item.type` | `FileType` 或 `None` | 可为 `None` | 枚举的 `value` 可取 `"file"`、`"dir"`、`"symlink"`。类型缺失或无法识别时为 `None`。 |
| `item.metadata` | `dict[str, str]` 或 `None` | 可为 `None` | 文件的自定义元数据。没有元数据时为 `None`。 |
| `item.size` | `int` | 必返 | 大小，单位字节。 |
| `item.mode` | `int` | 必返 | 数字形式的文件模式及权限位。 |
| `item.permissions` | `str` | 必返 | 文字形式的权限，例如 `-rw-r--r--`。 |
| `item.owner` | `str` | 必返 | 所有者用户名。 |
| `item.group` | `str` | 必返 | 所属用户组。 |
| `item.modified_time` | `datetime` | 必返 | 最后修改时间。 |
| `item.symlink_target` | `str` 或 `None` | 可为 `None` | 符号链接的目标路径。普通文件和目录为 `None`。 |

**调用**

```python
path = root + "/listed"
sb.commands.run("mkdir -p " + path + "/child; touch " + path + "/child/file",
                timeout=18, request_timeout=7)
entries = sb.files.list(path, depth=2, request_timeout=7)
print(repr([(entry.name, entry.type.value if entry.type is not None else None) for entry in entries]))
```

**实际输出**

```text
[('child', 'dir'), ('file', 'file')]
```

<a id="sb-files-exists"></a>

### `sb.files.exists`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`bool`。路径存在时为 `True`，不存在时为 `False`。

**调用**

```python
path = root + "/exists"
print(repr(sb.files.exists(path, request_timeout=7)))
sb.files.write(path, b"x", request_timeout=7)
print(repr(sb.files.exists(path, request_timeout=7)))
```

**实际输出**

```text
False
True
```

<a id="sb-files-get_info"></a>

### `sb.files.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`EntryInfo`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.name` | `str` | 必返 | 文件、目录或链接的名称。 |
| `result.path` | `str` | 必返 | 实例中的路径。 |
| `result.type` | `FileType` 或 `None` | 可为 `None` | 枚举的 `value` 可取 `"file"`、`"dir"`、`"symlink"`。类型缺失或无法识别时为 `None`。 |
| `result.metadata` | `dict[str, str]` 或 `None` | 可为 `None` | 文件的自定义元数据。没有元数据时为 `None`。 |
| `result.size` | `int` | 必返 | 大小，单位字节。 |
| `result.mode` | `int` | 必返 | 数字形式的文件模式及权限位。 |
| `result.permissions` | `str` | 必返 | 文字形式的权限，例如 `-rw-r--r--`。 |
| `result.owner` | `str` | 必返 | 所有者用户名。 |
| `result.group` | `str` | 必返 | 所属用户组。 |
| `result.modified_time` | `datetime` | 必返 | 最后修改时间。 |
| `result.symlink_target` | `str` 或 `None` | 可为 `None` | 符号链接的目标路径。普通文件和目录为 `None`。 |

**调用**

```python
path = root + "/info"
sb.files.write(path, b"7 bytes", request_timeout=7)
result = sb.files.get_info(path, request_timeout=7)
kind = result.type.value if result.type is not None else None
print(repr((result.name, result.size, kind)))
```

**实际输出**

```text
('info', 7, 'file')
```

<a id="sb-files-remove"></a>

### `sb.files.remove`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`None`。

**调用**

```python
path = root + "/removed"
sb.files.write(path, b"before", request_timeout=7)
print(repr(sb.files.remove(path, request_timeout=7)))
```

**实际输出**

```text
None
```

<a id="sb-files-rename"></a>

### `sb.files.rename`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `old_path` | `str` | 必填 | 实例中的原路径 |
| `new_path` | `str` | 必填 | 实例中的目标路径 |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`EntryInfo`。名称和路径为移动后的值。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.name` | `str` | 必返 | 文件、目录或链接的名称。 |
| `result.path` | `str` | 必返 | 实例中的路径。 |
| `result.type` | `FileType` 或 `None` | 可为 `None` | 枚举的 `value` 可取 `"file"`、`"dir"`、`"symlink"`。类型缺失或无法识别时为 `None`。 |
| `result.metadata` | `dict[str, str]` 或 `None` | 可为 `None` | 文件的自定义元数据。没有元数据时为 `None`。 |
| `result.size` | `int` | 必返 | 大小，单位字节。 |
| `result.mode` | `int` | 必返 | 数字形式的文件模式及权限位。 |
| `result.permissions` | `str` | 必返 | 文字形式的权限，例如 `-rw-r--r--`。 |
| `result.owner` | `str` | 必返 | 所有者用户名。 |
| `result.group` | `str` | 必返 | 所属用户组。 |
| `result.modified_time` | `datetime` | 必返 | 最后修改时间。 |
| `result.symlink_target` | `str` 或 `None` | 可为 `None` | 符号链接的目标路径。普通文件和目录为 `None`。 |

**调用**

```python
old_path, new_path = root + "/before", root + "/after"
sb.files.write(old_path, "preserved", request_timeout=7)
print(repr(sb.files.rename(old_path, new_path, request_timeout=7)))
```

**实际输出**

```text
EntryInfo(name='after', type=<FileType.FILE: 'file'>, path='/tmp/sdk-acceptance-<run>/after', metadata=None, size=9, mode=420, permissions='-rw-r--r--', owner='user', group='user', modified_time=datetime.datetime(2026, 12, 7, 7, 33, 36, 557031, tzinfo=datetime.timezone.utc), symlink_target=None)
```

<a id="sb-files-make_dir"></a>

### `sb.files.make_dir`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`bool`。envd 0.6.1 上新建目录返回 `True`，目录已存在时返回 `False`。envd 0.5.2 对已有目录也可能返回 `True`。要确认路径是否存在，可用 `sb.files.exists(path)`。

**调用**

```python
path = root + "/parent/child"
print(repr(sb.files.make_dir(path, request_timeout=7)))
print(repr(sb.files.make_dir(path, request_timeout=7)))
```

**实际输出**

```text
True
False
```

<a id="sb-files-watch_dir"></a>

### `sb.files.watch_dir`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | 实例中的路径 |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |
| `recursive` | `bool` | 非必填 | `True` 包含子目录，需要 envd 0.1.4 或更高。默认 `False` |
| `include_entry` | `bool` | 非必填 | `True` 在事件中返回条目信息，需要 envd 0.6.3 或更高。默认 `False` |
| `allow_network_mounts` | `bool` | 非必填 | `True` 监听网络挂载点，需要 envd 0.6.4 或更高。默认 `False` |
| `on_event` | `Callable[[FilesystemEvent], None / Awaitable[None]]` | 必填 | 仅异步调用，第 2 个参数。每次收到目录事件时调用，可传异步回调 |
| `on_exit` | `Callable[[Exception / None], None / Awaitable[None]] / None` | 非必填 | 仅异步调用。监听结束时传入异常或 `None`，支持同步或异步回调。默认 `None` |
| `timeout` | `float / None` | 非必填 | 仅异步调用。监听超时秒数，默认 `60` |

**出参**　同步返回 `WatchHandle`，调用 `get_new_events()` 读取新事件。异步返回 `AsyncWatchHandle`，每个事件传给 `on_event(event)`。两者均可调用 `stop()` 停止监听，异步需加 `await`。

<a id="return-filesystem-event"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `event.name` | `str` | 必返 | 相对于被监听目录的路径。 |
| `event.type` | `FilesystemEventType` | 必返 | `event.type.value` 可为 `create`、`write`、`chmod`、`rename` 或 `remove`。 |
| `event.entry` | `EntryInfo` 或 `None` | 可为 `None` | 设置 `include_entry=True` 且 envd 至少为 0.6.3 时可返回条目详情。条目已删除或已移走时可为 `None`。 |
| `event.entry.name` | `str` | 必返 | 文件、目录或链接的名称。 |
| `event.entry.path` | `str` | 必返 | 实例中的路径。 |
| `event.entry.type` | `FileType` 或 `None` | 可为 `None` | 枚举的 `value` 可取 `"file"`、`"dir"`、`"symlink"`。类型缺失或无法识别时为 `None`。 |
| `event.entry.metadata` | `dict[str, str]` 或 `None` | 可为 `None` | 文件的自定义元数据。没有元数据时为 `None`。 |
| `event.entry.size` | `int` | 必返 | 大小，单位字节。 |
| `event.entry.mode` | `int` | 必返 | 数字形式的文件模式及权限位。 |
| `event.entry.permissions` | `str` | 必返 | 文字形式的权限，例如 `-rw-r--r--`。 |
| `event.entry.owner` | `str` | 必返 | 所有者用户名。 |
| `event.entry.group` | `str` | 必返 | 所属用户组。 |
| `event.entry.modified_time` | `datetime` | 必返 | 最后修改时间。 |
| `event.entry.symlink_target` | `str` 或 `None` | 可为 `None` | 符号链接的目标路径。普通文件和目录为 `None`。 |

**调用**

```python
path = root + "/watch-main"
sb.files.make_dir(path)
watcher = sb.files.watch_dir(path, request_timeout=7)
try:
    print(repr(type(watcher).__name__))
    sb.files.write(path + "/event.txt", "watch me", request_timeout=7)
finally:
    watcher.stop()
```

**实际输出**

```text
'WatchHandle'
```

## 句柄和本地方法

本节涉及的本地类型可按下列方式导入。

```python
from pathlib import Path

from agent_sandbox_sdk import FileContent
from e2b import WriteInfo
```

目录监听和下载流由实例方法返回。`FileContent` 在本机读取文件或解码 Base64，处理后的内容可传给实例的写入方法。

### 目录监听句柄

<a id="watchhandle-stop"></a>

#### `WatchHandle.stop`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `request_timeout` | `float / None` | 非必填 | 仅同步调用。请求超时，单位为秒。默认 `None` |

**出参**　`None`。同步调用每次都请求服务移除监听器，重复调用可能收到服务错误。异步调用关闭当前监听流。

**调用**

```python
path = root + "/watch-stop"
sb.files.make_dir(path)
watcher = sb.files.watch_dir(path, request_timeout=7)
print(repr(watcher.stop()))
```

**实际输出**

```text
None
```

<a id="watchhandle-get_new_events"></a>

#### `WatchHandle.get_new_events`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　同步返回 `list[FilesystemEvent]`，自上次读取以来无新事件时为 `[]`。`event` 为其中一项。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `event.name` | `str` | 必返 | 相对于被监听目录的路径。 |
| `event.type` | `FilesystemEventType` | 必返 | `event.type.value` 可为 `create`、`write`、`chmod`、`rename` 或 `remove`。 |
| `event.entry` | `EntryInfo` 或 `None` | 可为 `None` | 设置 `include_entry=True` 且 envd 至少为 0.6.3 时可返回条目详情。条目已删除或已移走时可为 `None`。 |
| `event.entry.name` | `str` | 必返 | 文件、目录或链接的名称。 |
| `event.entry.path` | `str` | 必返 | 实例中的路径。 |
| `event.entry.type` | `FileType` 或 `None` | 可为 `None` | 枚举的 `value` 可取 `"file"`、`"dir"`、`"symlink"`。类型缺失或无法识别时为 `None`。 |
| `event.entry.metadata` | `dict[str, str]` 或 `None` | 可为 `None` | 文件的自定义元数据。没有元数据时为 `None`。 |
| `event.entry.size` | `int` | 必返 | 大小，单位字节。 |
| `event.entry.mode` | `int` | 必返 | 数字形式的文件模式及权限位。 |
| `event.entry.permissions` | `str` | 必返 | 文字形式的权限，例如 `-rw-r--r--`。 |
| `event.entry.owner` | `str` | 必返 | 所有者用户名。 |
| `event.entry.group` | `str` | 必返 | 所属用户组。 |
| `event.entry.modified_time` | `datetime` | 必返 | 最后修改时间。 |
| `event.entry.symlink_target` | `str` 或 `None` | 可为 `None` | 符号链接的目标路径。普通文件和目录为 `None`。 |

**调用**

```python
import time

path = root + "/watch-poll"
sb.files.make_dir(path)
watcher = sb.files.watch_dir(path, request_timeout=7)
try:
    sb.files.write(path + "/event.txt", "watch me", request_timeout=7)
    for _ in range(45):
        events = watcher.get_new_events(request_timeout=7)
        matching = [(e.name, e.type.value) for e in events if e.name == "event.txt"]
        if matching:
            print(repr(matching))
            break
        time.sleep(0.15)
finally:
    watcher.stop()
```

**实际输出**

```text
[('event.txt', 'create'), ('event.txt', 'chmod'), ('event.txt', 'write')]
```

### 文件读取流

<a id="filestreamreader-close"></a>

#### `FileStreamReader.close`

**入参**　无。

**出参**　`None`。

**调用**

```python
path = root + "/stream-close"
sb.files.write(path, b"stream", request_timeout=7)
stream = sb.files.read(path, format="stream", request_timeout=7)
print(repr(stream.close()))
```

**实际输出**

```text
None
```

<a id="asyncfilestreamreader-aclose"></a>

#### `AsyncFileStreamReader.aclose`

**入参**　无。

**出参**　`None`。

**调用**

```python
path = root + "/stream-aclose"
await async_sb.files.write(path, b"stream", request_timeout=7)
stream = await async_sb.files.read(path, format="stream", request_timeout=7)
print(repr(await stream.aclose()))
```

**实际输出**

```text
None
```

### 上传回执

<a id="writeinfo-from_dict"></a>

#### `WriteInfo.from_dict`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `payload` | `dict` | 必填 | 必填键为 `name`、`path`，可选键为 `type`、`metadata` |

**出参**　`WriteInfo`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.name` | `str` | 必返 | 文件、目录或链接的名称。 |
| `result.path` | `str` | 必返 | 实例中的路径。 |
| `result.type` | `FileType` 或 `None` | 可为 `None` | 枚举的 `value` 可取 `"file"`、`"dir"`。类型缺失、为数字或无法识别时为 `None`。 |
| `result.metadata` | `dict[str, str]` 或 `None` | 可为 `None` | 文件的自定义元数据。没有元数据时为 `None`。 |

**调用**

```python
info = WriteInfo.from_dict({"name": "payload", "path": "/work/payload", "type": "file"})
print(repr(info))
```

**实际输出**

```text
WriteInfo(name='payload', type=<FileType.FILE: 'file'>, path='/work/payload', metadata=None)
```

### 从本地路径或 Base64 取得内容

<a id="filecontent-from_path"></a>

#### `FileContent.from_path`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `file_path` | `str / Path` | 必填 | 本地文件路径 |
| `encoding` | `str / None` | 非必填 | 用关键字传入文本编码。UTF-8 可用 `"utf-8"` 或 `"cp65001"`。默认 `None` |

**出参**　省略 `encoding` 或传 `None` 返回文件的全部字节（`bytes`）。指定编码时按该编码解码，返回 `str`。

**调用**

```python
from tempfile import TemporaryDirectory

with TemporaryDirectory() as directory:
    path = Path(directory) / "note.txt"
    path.write_bytes("你好".encode("utf-8"))
    raw = FileContent.from_path(path)
    text = FileContent.from_path(path, encoding="cp65001")
print(raw.hex(" "))
print(text)
```

**实际输出**

```text
e4 bd a0 e5 a5 bd
你好
```

<a id="filecontent-from_base64"></a>

#### `FileContent.from_base64`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `base64_data` | `str / bytes` | 必填 | Base64 编码的内容 |
| `encoding` | `str / None` | 非必填 | 用关键字传入 Base64 解码后使用的文本编码。UTF-8 可用 `"utf-8"` 或 `"cp65001"`。默认 `None` |

**出参**　省略 `encoding` 或传 `None` 返回 Base64 解码后的 `bytes`。指定编码时再解码为 `str`。

**调用**

```python
raw = FileContent.from_base64("5L2g5aW9")
text = FileContent.from_base64(b"5L2g5aW9", encoding="cp65001")
print(raw.hex(" "))
print(text)
```

**实际输出**

```text
e4 bd a0 e5 a5 bd
你好
```

<a id="filecontent-open"></a>

#### `FileContent.open`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `file_path` | `str / Path` | 必填 | 本地文件路径 |

**出参**　`ContextManager[BinaryIO]`。在 `with` 中取得二进制文件流，退出时自动关闭。

**调用**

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

### 文件详情与就绪命令

`EntryInfo.from_dict(payload)` 从已有文件详情创建类型化对象。字典包括 `name`、`path`、`type`、`size`、`mode`、`permissions`、`owner`、`group`、`modified_time` 和可选的 `metadata`、`symlink_target`。时间可用带时区的 datetime 或 RFC 3339 字符串，JSON 也可使用 `modifiedTime`、`symlinkTarget`。上传回执用 `WriteInfo.from_dict`。传入字符串构造 `ReadyCmd`，用 `get_cmd()` 取得[模板就绪命令](template.md#模板构建配方)。

```python
from agent_sandbox_sdk import EntryInfo, ReadyCmd
entry = EntryInfo.from_dict(dict(name="a", path="/a", type="file", size=3, mode=420,
    permissions="rw-r--r--", owner="user", group="user", modified_time="2026-12-11T12:00:00Z"))
print(entry.size, ReadyCmd("test -f /a").get_cmd())
```

输出为 `3 test -f /a`。
