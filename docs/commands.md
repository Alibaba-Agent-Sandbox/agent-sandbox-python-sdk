# 运行命令和管理后台进程

运行短命令可以直接读取输出和退出码。后台任务会返回进程句柄，可继续写标准输入、等待进程结束或主动终止。以下示例使用已连接的沙箱。[取得沙箱实例](sandbox.md) · [交互终端](pty.md)

**运行、连接和管理进程**　[`run`](#sbcommandsrun)、[`connect`](#sbcommandsconnect)、[`list`](#sbcommandslist)、[`kill`](#sbcommandskill)

**向进程写入输入**　[`send_stdin`](#sbcommandssend_stdin)、[`close_stdin`](#sbcommandsclose_stdin)

[等待命令和读取后台输出](#命令句柄)

以下示例中的 `sb` 是已连接的实例。需要异步操作时，使用 `client.AsyncSandbox` 返回的句柄。

示例中的运行结果来自杭州 Linux 实例（envd 0.6.1）。进程 ID、临时目录名和事件顺序因每次运行而异。

## 命令方法

<a id="sb-commands-run"></a>

### `sb.commands.run`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `cmd` | `str` | 必填 | 要执行的命令 |
| `background` | `bool / None` | 非必填 | `True` 表示后台运行。默认 `None` |
| `envs` | `dict[str, str] / None` | 非必填 | 环境变量名与值。默认 `None` |
| `user` | `str / None` | 非必填 | 实例中的用户名。默认 `None` |
| `cwd` | `str / None` | 非必填 | 实例内的工作目录。传 `None` 或省略时不发送，`""` 按空字符串发送，`"/tmp"` 指定目录 |
| `on_stdout` | `Callable[[str], None / Awaitable[None]] / None` | 非必填 | 接收标准输出，默认 `None` |
| `on_stderr` | `Callable[[str], None / Awaitable[None]] / None` | 非必填 | 接收标准错误，默认 `None` |
| `stdin` | `bool / None` | 非必填 | 以 `True` 启用标准输入。默认 `None` |
| `timeout` | `float / None` | 非必填 | 最长运行时间，单位为秒。默认 `60` |
| `request_timeout` | `float / None` | 非必填 | 异步等待首个事件的超时秒数。同步命令或终端流使用 `timeout`。默认 `None` |

异步调用的 `request_timeout` 限制等待启动确认（含 PID）的时间。命令可以稍后才输出第一行。同步调用使用 `timeout` 控制命令流。客户端超时后，进程可能仍在运行。

同步前台命令在 `run` 中传入回调。同步后台命令设置 `background=True` 时，两个回调只能在 [`handle.wait(on_stdout=..., on_stderr=...)`](#命令句柄) 中传入。异步命令在 `run` 中传入同步或异步回调，后台运行时可在 `await handle.wait()` 前收到输出。

**出参**　前台运行返回 `CommandResult`。传 `background=True` 时，同步返回 `CommandHandle`，异步返回 `AsyncCommandHandle`。

<a id="return-command-result"></a>
<a id="return-command-handle"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.stdout` | `str` | 必返，可为空字符串 | 标准输出。 |
| `result.stderr` | `str` | 必返，可为空字符串 | 标准错误输出。 |
| `result.exit_code` | `int` | 必返 | 进程退出码。正常返回时为 `0`。 |
| `result.error` | `str` 或 `None` | 可为 `None` | 服务随进程退出报告的错误信息。 |

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `handle.pid` | `int` | 同步、异步都有 | 实例内的进程 ID。 |
| `handle.stdout` | `str` | 仅异步，可为空字符串 | 已收到的标准输出。 |
| `handle.stderr` | `str` | 仅异步，可为空字符串 | 已收到的标准错误输出。 |
| `handle.exit_code` | `int` 或 `None` | 仅异步 | 进程退出码，收到退出结果前为 `None`。 |
| `handle.error` | `str` 或 `None` | 仅异步 | 服务报告的错误信息，收到退出结果前或无错误信息时为 `None`。 |

**调用**

```python
result = sb.commands.run("printf worked", timeout=18, request_timeout=7)
print(repr(result))
```

**实际输出**

```text
CommandResult(stderr='', stdout='worked', exit_code=0, error=None)
```

<a id="sb-commands-list"></a>

### `sb.commands.list`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`list[ProcessInfo]`。`item` 为列表中的一个进程。

<a id="进程文件和分页的返回值"></a>
<a id="return-process-info"></a>

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `item.pid` | `int` | 必返 | 实例内的进程 ID。 |
| `item.cmd` | `str` | 必返 | 启动进程的命令。 |
| `item.args` | `list[str]` | 必返，可为空 | 命令参数，按传入顺序排列。 |
| `item.envs` | `dict[str, str]` | 必返，可为空 | 进程启动配置中的环境变量。 |
| `item.cwd` | `str` 或 `None` | 可为 `None` | 进程启动时指定的工作目录。 |
| `item.tag` | `str` 或 `None` | 可为 `None` | 进程标签。 |

**调用**

```python
h = sb.commands.run("exec sleep 23", background=True, timeout=18, request_timeout=7)
try:
    rows = sb.commands.list(request_timeout=7)
    print(repr([(p.pid, p.cmd, p.args) for p in rows if p.pid == h.pid]))
finally:
    h.kill()
```

**实际输出**

```text
[(612, '/bin/bash', ['-l', '-c', 'exec sleep 23'])]
```

<a id="sb-commands-connect"></a>

### `sb.commands.connect`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `pid` | `int` | 必填 | 实例中已启动的进程或终端 PID |
| `timeout` | `float / None` | 非必填 | 最长运行时间，单位为秒。默认 `60` |
| `request_timeout` | `float / None` | 非必填 | 异步等待首个事件的超时秒数。同步命令或终端流使用 `timeout`。默认 `None` |
| `on_stdout` | `Callable[[str], None / Awaitable[None]] / None` | 非必填 | 仅异步调用。收到标准输出时调用，支持同步或异步回调。默认 `None` |
| `on_stderr` | `Callable[[str], None / Awaitable[None]] / None` | 非必填 | 仅异步调用。收到标准错误时调用，支持同步或异步回调。默认 `None` |

**出参**　同步返回 `CommandHandle`，异步返回 `AsyncCommandHandle`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `handle.pid` | `int` | 同步、异步都有 | 实例内的进程 ID。 |
| `handle.stdout` | `str` | 仅异步，可为空字符串 | 已收到的标准输出。 |
| `handle.stderr` | `str` | 仅异步，可为空字符串 | 已收到的标准错误输出。 |
| `handle.exit_code` | `int` 或 `None` | 仅异步 | 进程退出码，收到退出结果前为 `None`。 |
| `handle.error` | `str` 或 `None` | 仅异步 | 服务报告的错误信息，收到退出结果前或无错误信息时为 `None`。 |

**调用**

```python
h = sb.commands.run('read -r value; printf "reattached-%s" "$value"',
                    stdin=True, background=True, timeout=18, request_timeout=7)
h.disconnect()
resumed = sb.commands.connect(h.pid, timeout=18, request_timeout=7)
print(repr(resumed.pid))
sb.commands.send_stdin(resumed.pid, b"10\n")
resumed.wait()
```

**实际输出**

```text
642
```

<a id="sb-commands-send_stdin"></a>

### `sb.commands.send_stdin`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `pid` | `int` | 必填 | 以 `stdin=True` 启动的命令 PID |
| `data` | `str / bytes` | 必填 | 写入命令标准输入的文本或字节 |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`None`。

**调用**

```python
h = sb.commands.run('read -r value; printf "pid-%s" "$value"',
                    stdin=True, background=True, timeout=18, request_timeout=7)
print(repr(sb.commands.send_stdin(h.pid, "method-7\n", request_timeout=7)))
h.wait()
```

**实际输出**

```text
None
```

<a id="sb-commands-close_stdin"></a>

### `sb.commands.close_stdin`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `pid` | `int` | 必填 | 以 `stdin=True` 启动的命令 PID，需要 envd 0.5.2 或更高 |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`None`。

**调用**

```python
h = sb.commands.run('cat; printf "received-eof"',
                    stdin=True, background=True, timeout=18, request_timeout=7)
print(repr(sb.commands.close_stdin(h.pid, request_timeout=7)))
h.wait()
```

**实际输出**

```text
None
```

<a id="sb-commands-kill"></a>

### `sb.commands.kill`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `pid` | `int` | 必填 | 实例中已启动的进程或终端 PID |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`bool`。发出终止信号时为 `True`，未找到进程时为 `False`。

**调用**

```python
h = sb.commands.run("exec sleep 25", background=True, timeout=18, request_timeout=7)
print(repr(sb.commands.kill(h.pid, request_timeout=7)))
```

**实际输出**

```text
True
```

<a id="句柄和本地方法"></a>

### 命令句柄

<a id="commandhandle-disconnect"></a>

#### `CommandHandle.disconnect`

**入参**　无。

**出参**　`None`。

**调用**

```python
h = sb.commands.run("exec sleep 25", background=True, timeout=18, request_timeout=7)
try:
    print(repr(h.disconnect()))
finally:
    sb.commands.kill(h.pid)
```

**实际输出**

```text
None
```

<a id="commandhandle-wait"></a>

#### `CommandHandle.wait`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `on_pty` | `Callable[[bytes], None] / None` | 非必填 | 仅同步调用。每次收到终端的输出字节时调用。默认 `None` |
| `on_stdout` | `Callable[[str], None] / None` | 非必填 | 仅同步调用。每次收到标准输出文本时调用。默认 `None` |
| `on_stderr` | `Callable[[str], None] / None` | 非必填 | 仅同步调用。每次收到标准错误文本时调用。默认 `None` |

**出参**　成功返回 `CommandResult`。进程以非零状态退出时抛出 `CommandExitException`，可从异常读取相同的四个字段。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.stdout` | `str` | 必返，可为空字符串 | 标准输出。 |
| `result.stderr` | `str` | 必返，可为空字符串 | 标准错误输出。 |
| `result.exit_code` | `int` | 必返 | 进程退出码。正常返回时为 `0`。 |
| `result.error` | `str` 或 `None` | 可为 `None` | 服务随进程退出报告的错误信息。 |

**调用**

```python
out = []
h = sb.commands.run("printf waiter", background=True, timeout=18, request_timeout=7)
print(repr(h.wait(on_stdout=out.append)))
```

**实际输出**

```text
CommandResult(stderr='', stdout='waiter', exit_code=0, error=None)
```

<a id="commandhandle-kill"></a>

#### `CommandHandle.kill`

**入参**　无。

**出参**　`bool`。发出终止信号时为 `True`，未找到该进程时为 `False`。

**调用**

```python
h = sb.commands.run("exec sleep 26", background=True, timeout=18, request_timeout=7)
print(repr(h.kill()))
```

**实际输出**

```text
True
```

<a id="commandhandle-send_stdin"></a>

#### `CommandHandle.send_stdin`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `data` | `str / bytes` | 必填 | 写入命令标准输入的文本或字节。限启用了标准输入的命令句柄 |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。默认 `None` |

**出参**　`None`。

**调用**

```python
h = sb.commands.run('read -r value; printf "handle-%s" "$value"',
                    stdin=True, background=True, timeout=18, request_timeout=7)
print(repr(h.send_stdin(b"04\n", request_timeout=7)))
h.wait()
```

**实际输出**

```text
None
```

<a id="commandhandle-close_stdin"></a>

#### `CommandHandle.close_stdin`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `request_timeout` | `float / None` | 非必填 | 请求超时，单位为秒。限命令句柄，关闭标准输入需要 envd 0.5.2 或更高。默认 `None` |

**出参**　`None`。

**调用**

```python
h = sb.commands.run('cat; printf "handle-eof"',
                    stdin=True, background=True, timeout=18, request_timeout=7)
print(repr(h.close_stdin(request_timeout=7)))
h.wait()
```

**实际输出**

```text
None
```
