# 二代 Sandbox 创建、重连与实例数据复查

杭州二代实例上，最终 preview wheel 的 25 个数据方法分别通过同步和异步真实调用。远程句柄方法同步 8/8、异步 7/7。工作站独立读取了两组用例留下的文件，完成核对后释放实例。每次调用的 Python 返回类型、`repr`、取值表达式和结果见[本轮实际输出](2026-12-07-gen2-final-data.json)。

受测 wheel 为 `agent_sandbox_python_sdk-0.0.1rc0-py3-none-any.whl`，SHA-256 为 `c514b3f58bf149ec6026467773df667a72fbd13b6faf1b0fc1f01814545b8a06`。工作站和地域内解释器均核对了 24 个 SDK 文件。实例内采用 Python 3.10.12、e2b 2.51.0 和 Python 3.10 对应的 59 个锁定运行依赖。三次运行均使用同一 Team 的就绪普通二代模板、独立短期实例及唯一标记，实际 envd 均为 0.6.1。

```python
sb = client.Sandbox.create(template_id=template_id, team_id=team_id,
                           metadata=run_marker, network={"allow_public_traffic": False},
                           timeout=1800, request_timeout=50)
written = sb.files.write("/tmp/sdk-create-connect-marker", b"create-connect\x00\xffSDK", request_timeout=15)
resumed = await client.AsyncSandbox.connect(sb.sandbox_id, team_id=team_id, timeout=1800, request_timeout=35)
observed = bytes(await resumed.files.read("/tmp/sdk-create-connect-marker", format="bytes", request_timeout=15))
print(sb.result.api_metadata.status_code, type(written).__name__,
      resumed.result.api_metadata.status_code, repr(observed))
```

最终运行及两次准备运行均得到以下投影。前两次的 `timeout` 为 1350 秒。

```text
201 WriteInfo 200 b'create-connect\x00\xffSDK'
```

| 准备用例 | 观察 | 释放确认 |
| --- | --- | --- |
| 在第一台实例准备地域内执行依赖 | 传送离线依赖的 1 MiB 分片时，服务返回 `ReadRequestBodyError`，提示读取请求体超时。逐方法驱动尚未启动。 | 删除 204，独立详情 404 |
| 在替代实例准备地域内执行依赖 | 78,361 字节的最终 wheel 和既有驱动已上传。实例为 Python 3.10.12，首次区域镜像解析使用了包含 Python 3.12 条目的一组约束，pip 返回依赖冲突。后续安装、轮询期间测试控制程序抛出 `RuntimeError` 并清理实例，没有取回 D01–D25 或句柄结果。 | 删除 204，独立详情 404 |
| 最终运行 | 地域内安装成功，按固定驱动跑完全部数据、句柄及本地模型用例，同步和异步进程分别退出 0。 | 删除 204，独立详情 404 |

## 最终运行的逐项范围

[原始用例](../../../tests/live/envd_methods.py) 的 SHA-256 为 `3ac5acd55625ad69dbce91fe45b49daed302e8d86b4bdee941a39cbfaae111bf`。工作站通过公开 create / connect 句柄交叉读写。地域内进程分别从这两次回执取得同一实例的 ID、域名及短期 envd 令牌，用实际 envd 版本绑定该实例，通过地域公网 HTTPS 地址通信。Team Key 和云账号凭据保留在工作站。

| 实测对象 | 同步 | 异步 |
| --- | ---: | ---: |
| D01–D25，含健康、签名 URL、域名、命令、文件和 PTY | 25/25 | 25/25 |
| 原生句柄和流 H01–H09 | 8/8，H09 为异步方法 | 7/7，H07、H08 为同步方法 |
| H10，`WriteInfo.from_dict` 本地转换 | 1/1 | 1/1 |

```text
sb.commands.run("printf worked", timeout=18, request_timeout=7)
CommandResult(stderr='', stdout='worked', exit_code=0, error=None)

sb.files.read(path, format="bytes", request_timeout=7)
bytearray(b'data\x00\xff')

sb.files.make_dir(path)  # 同一目录依次调用两次
True
False
```

两组在受保护的签名 URL 上直接下载、上传均为 403；携带所属实例的 envd 令牌后均为 200，驱动核对了字节。健康端点的实际成功响应为 204。`files.watch_dir` 返回原生同步或异步句柄。同步 `get_new_events` 捕捉到本次文件的 `create`、`chmod`、`write`。

驱动退出后，工作站独立访问两组各自生成的目录，分别回读 `read`、`written`、`batch1`、`batch2`、`after`。两组取得的五个值均为 `b'data\x00\xff'`、`b'file\x00\xff'`、`b'one'`、`b'two\x00\xff'`、`b'preserved'`。本轮的 25/25 适用于所列杭州地域客户端和二代实例；工作站此次仅复测了直接跨句柄和独立文件回读。
