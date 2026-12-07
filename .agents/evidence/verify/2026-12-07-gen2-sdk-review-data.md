# 二代实例数据方法与句柄实测 · 2026-12-07

杭州地域内的客户端在一台受保护的二代 Linux 实例上跑通了全部 25 个数据方法，以及适用的进程、目录监听和文件流句柄。工作站用同一安装包、同一实例和公网 TLS 端点测试，仍有命令流和 PTY 场景失败。两处的输入、实际 Python 返回值、异常类型及用例失败的位置见[逐方法记录](2026-12-07-gen2-sdk-review-data.json)。

| 客户端与运行方式 | 数据方法（同步 / 异步） | 句柄（同步 / 异步） | 本地 `WriteInfo.from_dict`（同步 / 异步用例） |
| --- | --- | --- | --- |
| 杭州实例内，经地域公网 HTTPS，每种模式复用一个客户端 | 25/25 · 25/25 | 8/8 · 7/7 | 1/1 · 1/1 |
| 工作站，经同一公网地址，每种模式复用一个客户端 | 4/25 · 4/25 | 0/8 · 0/7 | 1/1 · 1/1 |
| 工作站首轮及失败用例逐个新开进程后的成功并集 | 15/25 · 14/25 | 4/8 · 3/7 | 1/1 · 1/1 |

9 个句柄方法按名字去重。目录监听的 `get_new_events` 和文件流的 `close` 仅用于同步对象，文件流的 `aclose` 仅用于异步对象。对已打开的真实流调用 `close` 或 `aclose` 后，驱动也检查了继续读取的行为。

## 安装包和真实实例

| 条件 | 本轮实际值 |
| --- | --- |
| 安装文件 | `agent_sandbox_python_sdk-0.0.1rc0-py3-none-any.whl`，SHA-256 `08baa51ebe3924116affd4cbae7ef9072424c892437bb85261316d6182304b40` |
| 解释器 | 工作站 Python 3.10.20，杭州实例 Python 3.10.12 |
| 运行依赖 | E2B 2.51.0，实例内核对了 Python 3.10 对应的 59 个锁定依赖，以及 wheel 中 24 个 SDK 文件的内容 |
| 数据驱动 | `tests/live/envd_methods.py`，SHA-256 `3ac5acd55625ad69dbce91fe45b49daed302e8d86b4bdee941a39cbfaae111bf` |
| 实例 | 杭州，Team 内就绪的二代普通模板，禁止匿名业务流量，服务返回 envd 0.6.1 |

工作站通过公开接口创建实例，使用创建时得到的句柄写入文件，再通过异步连接得到的句柄读回。

```python
sb = client.Sandbox.create(template_id=template_id, team_id=team_id,
                           metadata=run_marker, network={"allow_public_traffic": False},
                           timeout=1800, request_timeout=50)
path = "/tmp/sdk-create-connect-marker"
written = sb.files.write(path, b"create-connect\x00\xffSDK", request_timeout=15)
connected = await client.AsyncSandbox.connect(sb.sandbox_id, team_id=team_id,
                                             timeout=1800, request_timeout=35)
payload = await connected.files.read(path, format="bytes", request_timeout=15)
print(type(written).__name__, repr(bytes(payload)))
```

```text
WriteInfo b'create-connect\x00\xffSDK'
```

创建返回 201，连接返回 200。为在两个位置逐方法比较，驱动通过安装包的 Sandbox 构造器绑定这台实例，使用服务实际返回的 ID、域名、envd 版本和短期令牌。工作站独立核对了实例的唯一标记。云账号凭据和 Team Key 留在工作站。地域内依赖归档通过限时私有下载获取，下载进程校验 SHA-256 后才解压，运行时核对包版本和内容。两种模式使用各自的测试目录及进程。

## 部分调用与返回

```python
sb.commands.run("printf worked", timeout=18, request_timeout=7)
# CommandResult(stderr='', stdout='worked', exit_code=0, error=None)

sb.files.read(path, format="bytes", request_timeout=7)
# bytearray(b'data\x00\xff')

sb.files.write(path, b"file\x00\xff", request_timeout=7)
# WriteInfo(name='written', type=<FileType.FILE: 'file'>, path='/tmp/sdk-acceptance-<run>/written', metadata=None)
```

受保护的签名 URL 在同步、异步用例中单独下载、上传都返回 403，带正确的实例令牌后均为 200，并通过字节检查。两组对 envd 健康端点的查询都返回 204。逐方法记录保留取值表达式和返回对象的类型，例如命令句柄记录该次返回的 PID；匿名化替换了实例 ID 和临时目录名。

工作站对首轮失败的 29 个同步和 28 个异步用例分别启动独立进程，最多 4 个进程并发。复测仍观测到超时、连接失败等错误。部分错误发生在准备工作或验证返回效果时；JSON 的 `case_frames` 和 `returned` 可用于判断一次调用在哪一步结束。本轮观测不足以确定客户端、网络或网关中的具体原因。

完成两处验收后，清理进程重新校验了实例 ID 和创建标记。删除返回 204，独立查询返回 404。测试使用的既有 Team 和模板仍归原持有人管理。该记录只覆盖所列杭州二代实例、版本和实际输入。
