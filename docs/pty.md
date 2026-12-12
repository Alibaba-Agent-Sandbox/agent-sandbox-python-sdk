# 打开和操作交互终端

程序需要终端、键盘输入或窗口尺寸时，先创建 PTY 并保存进程 ID，再通过该 ID 发送输入、调整终端大小或重连。[取得沙箱实例](sandbox.md) · [运行普通命令](commands.md)

**打开或重连终端**　[`create`](#sbptycreate)、[`connect`](#sbptyconnect)

**输入、调整大小和结束**　[`send_stdin`](#sbptysend_stdin)、[`resize`](#sbptyresize)、[`kill`](#sbptykill)

[等待终端退出和断开连接](commands.md#命令句柄)

Python 示例使用 `from e2b import PtySize` 提供终端尺寸。`sb` 是已连接的实例。

示例中的运行结果来自杭州 Linux 实例（envd 0.6.1）。进程 ID、临时目录名和事件顺序因每次运行而异。

## 终端方法

<a id="sb-pty-create"></a>

### `sb.pty.create`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `size` | `PtySize` | 必填 | 终端尺寸，`PtySize(rows=行数, cols=列数)` |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `cwd` | `str / None` | 非必填 | 实例内的工作目录。传 `None` 或省略时不发送，`""` 按空字符串发送，`"/tmp"` 指定目录 |
| `envs` | `dict[str, str] / None` | 非必填 | 环境变量名与值。默认 `None` |
| `timeout` | `float / None` | 非必填 | 最长运行时间，单位为秒。默认 `60` |
| `request_timeout` | `float / None` | 非必填 | 异步等待首个事件的超时秒数。同步命令或终端流使用 `timeout`。默认 `None` |
| `on_data` | `Callable[[bytes], None / Awaitable[None]]` | 必填 | 仅异步调用，第 2 个参数。接收终端输出字节，支持同步或异步回调 |

**出参**　同步返回 `CommandHandle`，异步返回 `AsyncCommandHandle`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `handle.pid` | `int` | 同步、异步都有 | 实例内的进程 ID。 |
| `handle.stdout` | `str` | 仅异步，可为空字符串 | 已收到的标准输出。 |
| `handle.stderr` | `str` | 仅异步，可为空字符串 | 已收到的标准错误输出。 |
| `handle.exit_code` | `int` 或 `None` | 仅异步 | 进程退出码，收到退出结果前为 `None`。 |
| `handle.error` | `str` 或 `None` | 仅异步 | 服务报告的错误信息，收到退出结果前或无错误信息时为 `None`。 |

终端输出为 `bytes`。同步用 `handle.wait(on_pty=...)` 接收，异步通过 `on_data` 接收。

**调用**

```python
h = sb.pty.create(PtySize(rows=28, cols=82), timeout=22, request_timeout=7)
print(repr(h.pid))
sb.pty.send_stdin(h.pid, b"stty size; exit\n")
h.wait(on_pty=lambda chunk: None)
```

**实际输出**

```text
744
```

<a id="sb-pty-connect"></a>

### `sb.pty.connect`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `pid` | `int` | 必填 | 实例中已启动的进程或终端 PID |
| `timeout` | `float / None` | 非必填 | 最长运行时间，单位为秒。默认 `60` |
| `request_timeout` | `float / None` | 非必填 | 异步等待首个事件的超时秒数。同步命令或终端流使用 `timeout`。默认 `None` |
| `on_data` | `Callable[[bytes], None / Awaitable[None]]` | 必填 | 仅异步调用，第 2 个参数。接收终端输出字节，支持同步或异步回调 |

**出参**　同步返回 `CommandHandle`，异步返回 `AsyncCommandHandle`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `handle.pid` | `int` | 同步、异步都有 | 实例内的进程 ID。 |
| `handle.stdout` | `str` | 仅异步，可为空字符串 | 已收到的标准输出。 |
| `handle.stderr` | `str` | 仅异步，可为空字符串 | 已收到的标准错误输出。 |
| `handle.exit_code` | `int` 或 `None` | 仅异步 | 进程退出码，收到退出结果前为 `None`。 |
| `handle.error` | `str` 或 `None` | 仅异步 | 服务报告的错误信息，收到退出结果前或无错误信息时为 `None`。 |

终端输出为 `bytes`。同步用 `handle.wait(on_pty=...)` 接收，异步通过 `on_data` 接收。

**调用**

```python
old = sb.pty.create(PtySize(rows=28, cols=82), timeout=22, request_timeout=7)
old.disconnect()
h = sb.pty.connect(old.pid, timeout=20, request_timeout=7)
print(repr(h.pid))
sb.pty.send_stdin(h.pid, b"printf 'connection-%03d\\n' 14; exit\n")
h.wait(on_pty=lambda chunk: None)
```

**实际输出**

```text
784
```

<a id="sb-pty-send_stdin"></a>

### `sb.pty.send_stdin`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `pid` | `int` | 必填 | 实例中已启动的进程或终端 PID |
| `data` | `bytes` | 必填 | 终端输入字节 |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`None`。

**调用**

```python
h = sb.pty.create(PtySize(rows=28, cols=82), timeout=22, request_timeout=7)
print(repr(sb.pty.send_stdin(h.pid, b"printf 'reply-%03d\\n' 12; exit\n", request_timeout=7)))
h.wait(on_pty=lambda chunk: None)
```

**实际输出**

```text
None
```

<a id="sb-pty-resize"></a>

### `sb.pty.resize`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `pid` | `int` | 必填 | 实例中已启动的进程或终端 PID |
| `size` | `PtySize` | 必填 | 终端尺寸，`PtySize(rows=行数, cols=列数)` |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`None`。

**调用**

```python
h = sb.pty.create(PtySize(rows=28, cols=82), timeout=22, request_timeout=7)
print(repr(sb.pty.resize(h.pid, PtySize(rows=37, cols=97), request_timeout=7)))
sb.pty.send_stdin(h.pid, b"stty size; exit\n")
h.wait(on_pty=lambda chunk: None)
```

**实际输出**

```text
None
```

<a id="sb-pty-kill"></a>

### `sb.pty.kill`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `pid` | `int` | 必填 | 实例中已启动的进程或终端 PID |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`bool`。发出终止信号时为 `True`，未找到终端进程时为 `False`。

**调用**

```python
h = sb.pty.create(PtySize(rows=28, cols=82), timeout=22, request_timeout=7)
print(repr(sb.pty.kill(h.pid, request_timeout=7)))
```

**实际输出**

```text
True
```
