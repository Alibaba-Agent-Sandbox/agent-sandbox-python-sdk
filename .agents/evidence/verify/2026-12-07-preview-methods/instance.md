# 实例数据和返回句柄的实际输入和输出

2026-12-07，杭州两个受保护的真实 Sandbox。同步、异步在每一代实例上各跑完整业务断言。下列值来自二代 envd 0.6.1 的同地域执行。`base` 0.5.2 和工作站的首轮结果逐项列在同一方法下，独立进程重测单列。机器记录保留实际返回值或所列字段的投影、异常和失败阶段。首轮记录每组的起止时间，独立进程重测另有每个用例的起止时间。[完整记录](instance.json)

`sb` 是与测试实例绑定的 `Sandbox` 或 `AsyncSandbox`。每个方法使用独立实例内路径或自建进程；`path`、`paths`、`before`、`after` 是这些测试路径。`handle` 和 `original` 是该方法创建的进程或终端句柄。`watcher` 是对本次目录的监听，`stream` 是 `files.read(..., format="stream")` 的结果，`events`、`out`、`output` 收集实际回调。完整的准备、调用、业务断言和资源处理在固定驱动中。[逐项测试代码](../../../../tests/live/envd_methods.py)

`通过` 表示该场景的方法返回及后续断言通过。表内保留驱动最终捕获的失败阶段；清理时抛出的异常可能掩盖较早的错误。取得句柄后的后续写入失败、准备阶段未调用目标方法和方法本身抛错分别记录。独立进程只重跑二代工作站首轮失败项。

## `sb.is_running` · D01

**同步**
```python
sb.is_running(request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `bool` | `result` | `True` |

**异步**
```python
await sb.is_running(request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `bool` | `result` | `True` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 通过 | 通过 |
| 工作站 · 二代 0.6.1 | 通过 | 通过 |
| 工作站 · 二代独立进程重测 | 首轮已通过 | 首轮已通过 |

## `sb.download_url` · D02

**同步**
```python
sb.download_url(path, use_signature_expiration=60)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `str` | `sorted(parse_qs(urlsplit(result).query))` | `['path', 'signature', 'signature_expiration']` |

**异步**
```python
sb.download_url(path, use_signature_expiration=60)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `str` | `sorted(parse_qs(urlsplit(result).query))` | `['path', 'signature', 'signature_expiration']` |

签名 URL 单独访问在两代均为 HTTP 403。带同实例 envd token 下载均为 HTTP 200，已逐字节核对。

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 通过 | 通过 |
| 工作站 · 二代 0.6.1 | 通过 | 通过 |
| 工作站 · 二代独立进程重测 | 首轮已通过 | 首轮已通过 |

## `sb.upload_url` · D03

**同步**
```python
sb.upload_url(path, use_signature_expiration=60)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `str` | `sorted(parse_qs(urlsplit(result).query))` | `['path', 'signature', 'signature_expiration']` |

**异步**
```python
sb.upload_url(path, use_signature_expiration=60)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `str` | `sorted(parse_qs(urlsplit(result).query))` | `['path', 'signature', 'signature_expiration']` |

签名 URL 单独访问在两代均为 HTTP 403。带同实例 envd token 上传分别为 HTTP 201（base）和 200（二代），随后从实例读回相同字节。

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 通过 | 通过 |
| 工作站 · 二代 0.6.1 | 通过 | 通过 |
| 工作站 · 二代独立进程重测 | 首轮已通过 | 首轮已通过 |

## `sb.get_host` · D04

**同步**
```python
sb.get_host(49983)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `str` | `result.replace(sandbox_id, '<sandbox-id>')` | `'49983-<sandbox-id>.cn-hangzhou.e2b.fc.aliyuncs.com'` |

**异步**
```python
sb.get_host(49983)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `str` | `result.replace(sandbox_id, '<sandbox-id>')` | `'49983-<sandbox-id>.cn-hangzhou.e2b.fc.aliyuncs.com'` |

同一个 49983 健康地址带实例凭据查询，base 返回 HTTP 200，二代返回 HTTP 204。

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 通过 | 通过 |
| 工作站 · 二代 0.6.1 | 通过 | 通过 |
| 工作站 · 二代独立进程重测 | 首轮已通过 | 首轮已通过 |

## `sb.commands.list` · D05

**同步**
```python
sb.commands.list(request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `list` | `[(p.pid, p.cmd, p.args) for p in result if p.pid == handle.pid]` | `[(596, '/bin/bash', ['-l', '-c', 'exec sleep 23'])]` |

**异步**
```python
await sb.commands.list(request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `list` | `[(p.pid, p.cmd, p.args) for p in result if p.pid == handle.pid]` | `[(594, '/bin/bash', ['-l', '-c', 'exec sleep 23'])]` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 目标调用抛错 `TimeoutException` | 清理异常，未记录目标返回 `CancelledError` |
| 工作站 · 二代 0.6.1 | 目标调用抛错 `TimeoutException` | 清理异常，未记录目标返回 `CancelledError` |
| 工作站 · 二代独立进程重测 | 目标调用抛错 `TimeoutException` | 清理异常，未记录目标返回 `CancelledError` |

## `sb.commands.kill` · D06

**同步**
```python
sb.commands.kill(handle.pid, request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `bool` | `result` | `True` |

**异步**
```python
await sb.commands.kill(handle.pid, request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `bool` | `result` | `True` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 目标调用抛错 `TimeoutException` | 目标调用抛错 `TimeoutException` |
| 工作站 · 二代 0.6.1 | 目标调用抛错 `TimeoutException` | 目标调用抛错 `TimeoutException` |
| 工作站 · 二代独立进程重测 | 目标调用抛错 `TimeoutException` | 目标调用抛错 `TimeoutException` |

## `sb.commands.send_stdin` · D07

**同步**
```python
sb.commands.send_stdin(handle.pid, "method-7\n", request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `NoneType` | `result` | `None` |

**异步**
```python
await sb.commands.send_stdin(handle.pid, "method-7\n", request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `NoneType` | `result` | `None` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `CancelledError` |
| 工作站 · 二代 0.6.1 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `TimeoutException` |
| 工作站 · 二代独立进程重测 | 目标调用抛错 `TimeoutException` | 目标调用抛错 `TimeoutException` |

## `sb.commands.close_stdin` · D08

**同步**
```python
sb.commands.close_stdin(handle.pid, request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `NoneType` | `result` | `None` |

**异步**
```python
await sb.commands.close_stdin(handle.pid, request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `NoneType` | `result` | `None` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `CancelledError` |
| 工作站 · 二代 0.6.1 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `CancelledError` |
| 工作站 · 二代独立进程重测 | 目标调用抛错 `TimeoutException` | 目标调用抛错 `TimeoutException` |

## `sb.commands.run` · D09

**同步**
```python
sb.commands.run("printf worked", timeout=18, request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `CommandResult` | `result` | `CommandResult(stderr='', stdout='worked', exit_code=0, error=None)` |

**异步**
```python
await sb.commands.run("printf worked", timeout=18, request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `CommandResult` | `result` | `CommandResult(stderr='', stdout='worked', exit_code=0, error=None)` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 目标调用抛错 `ConnectError` | 通过 |
| 工作站 · 二代 0.6.1 | 目标调用抛错 `ConnectError` | 通过 |
| 工作站 · 二代独立进程重测 | 通过 | 首轮已通过 |

## `sb.commands.connect` · D10

**同步**
```python
sb.commands.connect(original.pid, timeout=18, request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `CommandHandle` | `result.pid` | `625` |

**异步**
```python
await sb.commands.connect(original.pid, timeout=18, request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `AsyncCommandHandle` | `result.pid` | `618` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 准备失败，未到目标方法 `ConnectError` | 目标调用抛错 `ConnectError` |
| 工作站 · 二代 0.6.1 | 准备失败，未到目标方法 `ConnectError` | 目标调用抛错 `ConnectError` |
| 工作站 · 二代独立进程重测 | 目标调用抛错 `ConnectError` | 目标调用抛错 `ConnectError` |

## `sb.pty.kill` · D11

**同步**
```python
sb.pty.kill(handle.pid, request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `bool` | `result` | `True` |

**异步**
```python
await sb.pty.kill(handle.pid, request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `bool` | `result` | `True` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `ConnectError` |
| 工作站 · 二代 0.6.1 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `ConnectError` |
| 工作站 · 二代独立进程重测 | 目标调用抛错 `TimeoutException` | 目标调用抛错 `TimeoutException` |

## `sb.pty.send_stdin` · D12

**同步**
```python
sb.pty.send_stdin(handle.pid, b"printf 'reply-%03d\\n' 12; exit\n", request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `NoneType` | `result` | `None` |

**异步**
```python
await sb.pty.send_stdin(handle.pid, b"printf 'reply-%03d\\n' 12; exit\n", request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `NoneType` | `result` | `None` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `ConnectError` |
| 工作站 · 二代 0.6.1 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `ConnectError` |
| 工作站 · 二代独立进程重测 | 目标调用抛错 `TimeoutException` | 目标调用抛错 `TimeoutException` |

## `sb.pty.create` · D13

**同步**
```python
sb.pty.create(PtySize(rows=28, cols=82), timeout=22, request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `CommandHandle` | `result.pid` | `726` |

**异步**
```python
await sb.pty.create(PtySize(rows=28, cols=82), timeout=22, request_timeout=7, on_data=output.append)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `AsyncCommandHandle` | `result.pid` | `704` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 目标调用抛错 `ConnectError` | 目标调用抛错 `ConnectError` |
| 工作站 · 二代 0.6.1 | 目标调用抛错 `ConnectError` | 目标调用抛错 `ConnectError` |
| 工作站 · 二代独立进程重测 | 已取得返回，后续验证失败 `NotFoundException` | 已取得返回，后续验证失败 `CancelledError` |

## `sb.pty.connect` · D14

**同步**
```python
sb.pty.connect(original.pid, timeout=20, request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `CommandHandle` | `result.pid` | `766` |

**异步**
```python
await sb.pty.connect(original.pid, timeout=20, request_timeout=7, on_data=output.append)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `AsyncCommandHandle` | `result.pid` | `732` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `ConnectError` |
| 工作站 · 二代 0.6.1 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `ConnectError` |
| 工作站 · 二代独立进程重测 | 目标调用抛错 `ConnectError` | 目标调用抛错 `ConnectError` |

## `sb.pty.resize` · D15

**同步**
```python
sb.pty.resize(handle.pid, PtySize(rows=37, cols=97), request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `NoneType` | `result` | `None` |

**异步**
```python
await sb.pty.resize(handle.pid, PtySize(rows=37, cols=97), request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `NoneType` | `result` | `None` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `ConnectError` |
| 工作站 · 二代 0.6.1 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `ConnectError` |
| 工作站 · 二代独立进程重测 | 目标调用抛错 `TimeoutException` | 目标调用抛错 `TimeoutException` |

## `sb.files.read` · D16

**同步**
```python
sb.files.read(path, format='bytes', request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `bytearray` | `result` | `bytearray(b'data\x00\xff')` |

**异步**
```python
await sb.files.read(path, format='bytes', request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `bytearray` | `result` | `bytearray(b'data\x00\xff')` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `ConnectError` |
| 工作站 · 二代 0.6.1 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `ConnectError` |
| 工作站 · 二代独立进程重测 | 通过 | 通过 |

## `sb.files.write` · D17

**同步**
```python
sb.files.write(path, b'file\x00\xff', request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `WriteInfo` | `result` | `WriteInfo(name='written', type=<FileType.FILE: 'file'>, path='/tmp/sdk-acceptance-6f167afc449b2076/written', metadata=None)` |

**异步**
```python
await sb.files.write(path, b'file\x00\xff', request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `WriteInfo` | `result` | `WriteInfo(name='written', type=<FileType.FILE: 'file'>, path='/tmp/sdk-acceptance-e90aa03feb0ef1b6/written', metadata=None)` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 目标调用抛错 `RemoteProtocolError` | 目标调用抛错 `RemoteProtocolError` |
| 工作站 · 二代 0.6.1 | 目标调用抛错 `RemoteProtocolError` | 目标调用抛错 `RemoteProtocolError` |
| 工作站 · 二代独立进程重测 | 通过 | 通过 |

## `sb.files.write_files` · D18

**同步**
```python
sb.files.write_files([{'path': p, 'data': v} for p, v in zip(paths, [b'one', b'two\x00\xff'])], request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `list` | `result` | `[WriteInfo(name='batch1', type=<FileType.FILE: 'file'>, path='/tmp/sdk-acceptance-6f167afc449b2076/batch1', metadata=None), WriteInfo(name='batch2', type=<FileType.FILE: 'file'>, path='/tmp/sdk-acceptance-6f167afc449b2076/batch2', metadata=None)]` |

**异步**
```python
await sb.files.write_files([{'path': p, 'data': v} for p, v in zip(paths, [b'one', b'two\x00\xff'])], request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `list` | `result` | `[WriteInfo(name='batch1', type=<FileType.FILE: 'file'>, path='/tmp/sdk-acceptance-e90aa03feb0ef1b6/batch1', metadata=None), WriteInfo(name='batch2', type=<FileType.FILE: 'file'>, path='/tmp/sdk-acceptance-e90aa03feb0ef1b6/batch2', metadata=None)]` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 目标调用抛错 `RemoteProtocolError` | 目标调用抛错 `RemoteProtocolError` |
| 工作站 · 二代 0.6.1 | 目标调用抛错 `RemoteProtocolError` | 目标调用抛错 `RemoteProtocolError` |
| 工作站 · 二代独立进程重测 | 通过 | 通过 |

## `sb.files.list` · D19

**同步**
```python
sb.files.list(path, depth=2, request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `list` | `[(r.name, r.type.value) for r in result]` | `[('child', 'dir'), ('file', 'file')]` |

**异步**
```python
await sb.files.list(path, depth=2, request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `list` | `[(r.name, r.type.value) for r in result]` | `[('child', 'dir'), ('file', 'file')]` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `ConnectError` |
| 工作站 · 二代 0.6.1 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `ConnectError` |
| 工作站 · 二代独立进程重测 | 通过 | 通过 |

## `sb.files.exists` · D20

**同步**
```python
sb.files.exists(path, request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `bool` | `result` | `False` |
| `bool` | `result` | `True` |

**异步**
```python
await sb.files.exists(path, request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `bool` | `result` | `False` |
| `bool` | `result` | `True` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 目标调用抛错 `ConnectError` | 目标调用抛错 `ConnectError` |
| 工作站 · 二代 0.6.1 | 目标调用抛错 `ConnectError` | 目标调用抛错 `ConnectError` |
| 工作站 · 二代独立进程重测 | 通过 | 通过 |

## `sb.files.get_info` · D21

**同步**
```python
sb.files.get_info(path, request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `EntryInfo` | `(result.name, result.size, result.type.value)` | `('info', 7, 'file')` |

**异步**
```python
await sb.files.get_info(path, request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `EntryInfo` | `(result.name, result.size, result.type.value)` | `('info', 7, 'file')` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 准备失败，未到目标方法 `RemoteProtocolError` | 准备失败，未到目标方法 `RemoteProtocolError` |
| 工作站 · 二代 0.6.1 | 准备失败，未到目标方法 `RemoteProtocolError` | 准备失败，未到目标方法 `RemoteProtocolError` |
| 工作站 · 二代独立进程重测 | 通过 | 通过 |

## `sb.files.remove` · D22

**同步**
```python
sb.files.remove(path, request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `NoneType` | `result` | `None` |

**异步**
```python
await sb.files.remove(path, request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `NoneType` | `result` | `None` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 准备失败，未到目标方法 `RemoteProtocolError` | 准备失败，未到目标方法 `RemoteProtocolError` |
| 工作站 · 二代 0.6.1 | 准备失败，未到目标方法 `RemoteProtocolError` | 准备失败，未到目标方法 `RemoteProtocolError` |
| 工作站 · 二代独立进程重测 | 通过 | 通过 |

## `sb.files.rename` · D23

**同步**
```python
sb.files.rename(before, after, request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `EntryInfo` | `result` | `EntryInfo(name='after', type=<FileType.FILE: 'file'>, path='/tmp/sdk-acceptance-6f167afc449b2076/after', metadata=None, size=9, mode=420, permissions='-rw-r--r--', owner='user', group='user', modified_time=datetime.datetime(2026, 12, 7, 5, 26, 13, 720809, tzinfo=datetime.timezone.utc), symlink_target=None)` |

**异步**
```python
await sb.files.rename(before, after, request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `EntryInfo` | `result` | `EntryInfo(name='after', type=<FileType.FILE: 'file'>, path='/tmp/sdk-acceptance-e90aa03feb0ef1b6/after', metadata=None, size=9, mode=420, permissions='-rw-r--r--', owner='user', group='user', modified_time=datetime.datetime(2026, 12, 7, 5, 26, 13, 701809, tzinfo=datetime.timezone.utc), symlink_target=None)` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 准备失败，未到目标方法 `RemoteProtocolError` | 准备失败，未到目标方法 `RemoteProtocolError` |
| 工作站 · 二代 0.6.1 | 准备失败，未到目标方法 `RemoteProtocolError` | 准备失败，未到目标方法 `RemoteProtocolError` |
| 工作站 · 二代独立进程重测 | 通过 | 通过 |

## `sb.files.make_dir` · D24

**同步**
```python
sb.files.make_dir(path, request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `bool` | `result` | `True` |
| `bool` | `result` | `False` |

**异步**
```python
await sb.files.make_dir(path, request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `bool` | `result` | `True` |
| `bool` | `result` | `False` |

杭州 base 的同步、异步结果均为 `True, True`。二代的两次返回均如上表所示，为 `True, False`。

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 返回值与断言不符 `AssertionError` | 返回值与断言不符 `AssertionError` |
| 工作站 · base 0.5.2 | 目标调用抛错 `ConnectError` | 目标调用抛错 `ConnectError` |
| 工作站 · 二代 0.6.1 | 目标调用抛错 `ConnectError` | 目标调用抛错 `ConnectError` |
| 工作站 · 二代独立进程重测 | 通过 | 通过 |

## `sb.files.watch_dir` · D25

**同步**
```python
sb.files.watch_dir(path, request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `WatchHandle` | `type(result).__name__` | `'WatchHandle'` |

**异步**
```python
await sb.files.watch_dir(path, request_timeout=7, on_event=events.append, timeout=18)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `AsyncWatchHandle` | `type(result).__name__` | `'AsyncWatchHandle'` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `ConnectError` |
| 工作站 · 二代 0.6.1 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `ConnectError` |
| 工作站 · 二代独立进程重测 | 通过 | 已取得返回，后续验证失败 `ReadTimeout` |

## `CommandHandle.disconnect` · H01

**同步**
```python
handle.disconnect()
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `NoneType` | `result` | `None` |

**异步**
```python
await handle.disconnect()
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `NoneType` | `result` | `None` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `ConnectError` |
| 工作站 · 二代 0.6.1 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `ConnectError` |
| 工作站 · 二代独立进程重测 | 已取得返回，清理异常 `ConnectError` | 已取得返回，清理异常 `ConnectError` |

## `CommandHandle.wait` · H02

**同步**
```python
handle.wait(on_stdout=out.append)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `CommandResult` | `result` | `CommandResult(stderr='', stdout='waiter', exit_code=0, error=None)` |

**异步**
```python
await handle.wait()
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `CommandResult` | `result` | `CommandResult(stderr='', stdout='waiter', exit_code=0, error=None)` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `ConnectError` |
| 工作站 · 二代 0.6.1 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `ConnectError` |
| 工作站 · 二代独立进程重测 | 通过 | 通过 |

## `CommandHandle.kill` · H03

**同步**
```python
handle.kill()
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `bool` | `result` | `True` |

**异步**
```python
await handle.kill()
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `bool` | `result` | `True` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `ConnectError` |
| 工作站 · 二代 0.6.1 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `ConnectError` |
| 工作站 · 二代独立进程重测 | 返回值与断言不符 `AssertionError` | 目标调用抛错 `CancelledError` |

## `CommandHandle.send_stdin` · H04

**同步**
```python
handle.send_stdin(b'04\n', request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `NoneType` | `result` | `None` |

**异步**
```python
await handle.send_stdin(b'04\n', request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `NoneType` | `result` | `None` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `ConnectError` |
| 工作站 · 二代 0.6.1 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `ConnectError` |
| 工作站 · 二代独立进程重测 | 目标调用抛错 `TimeoutException` | 目标调用抛错 `TimeoutException` |

## `CommandHandle.close_stdin` · H05

**同步**
```python
handle.close_stdin(request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `NoneType` | `result` | `None` |

**异步**
```python
await handle.close_stdin(request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `NoneType` | `result` | `None` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `ConnectError` |
| 工作站 · 二代 0.6.1 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `ConnectError` |
| 工作站 · 二代独立进程重测 | 目标调用抛错 `TimeoutException` | 目标调用抛错 `TimeoutException` |

## `WatchHandle.stop` · H06

**同步**
```python
watcher.stop()
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `NoneType` | `result` | `None` |

**异步**
```python
await watcher.stop()
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `NoneType` | `result` | `None` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 通过 |
| 工作站 · base 0.5.2 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `ConnectError` |
| 工作站 · 二代 0.6.1 | 准备失败，未到目标方法 `ConnectError` | 准备失败，未到目标方法 `ConnectError` |
| 工作站 · 二代独立进程重测 | 通过 | 通过 |

## `WatchHandle.get_new_events` · H07

**同步**
```python
watcher.get_new_events(request_timeout=7)
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `list` | `[(e.name, e.type.value) for e in result if e.name == 'event.txt']` | `[('event.txt', 'create'), ('event.txt', 'chmod'), ('event.txt', 'write')]` |

**异步**　该入口属于另一种返回对象。

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 不适用 |
| 工作站 · base 0.5.2 | 准备失败，未到目标方法 `ConnectError` | 不适用 |
| 工作站 · 二代 0.6.1 | 准备失败，未到目标方法 `ConnectError` | 不适用 |
| 工作站 · 二代独立进程重测 | 通过 | 不适用 |

## `FileStreamReader.close` · H08

**同步**
```python
stream.close()
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `NoneType` | `result` | `None` |

**异步**　该入口属于另一种返回对象。

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 通过 | 不适用 |
| 工作站 · base 0.5.2 | 准备失败，未到目标方法 `RemoteProtocolError` | 不适用 |
| 工作站 · 二代 0.6.1 | 准备失败，未到目标方法 `RemoteProtocolError` | 不适用 |
| 工作站 · 二代独立进程重测 | 通过 | 不适用 |

## `AsyncFileStreamReader.aclose` · H09

**同步**　该入口属于另一种返回对象。

**异步**
```python
await stream.aclose()
```


| 返回类型 | 取值表达式 | 实际 Python 值 |
| --- | --- | --- |
| `NoneType` | `result` | `None` |

| 客户端和实例 | 同步 | 异步 |
| --- | --- | --- |
| 杭州 · base 0.5.2 | 不适用 | 通过 |
| 工作站 · base 0.5.2 | 不适用 | 准备失败，未到目标方法 `RemoteProtocolError` |
| 工作站 · 二代 0.6.1 | 不适用 | 准备失败，未到目标方法 `RemoteProtocolError` |
| 工作站 · 二代独立进程重测 | 不适用 | 通过 |
