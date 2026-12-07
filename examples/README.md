# 运行 preview 示例

在安装了 `agent_sandbox_sdk` 的 Python 3.10+ 环境中，从本仓库根目录运行以下命令。脚本使用 `main` 分支的 `0.0.1-preview`（Python 包版本 `0.0.1rc0`）。

| 任务 | 命令 | 可观察的结果 |
| --- | --- | --- |
| 列出 Team | `python examples/control_inventory.py teams --endpoint sandbox.cn-hangzhou.aliyuncs.com` | 逐页输出当前 RAM 身份可见的团队 ID、名称、服务提供的 QoS（如有）和记录数。 |
| 列出二代模板和 Layer | `python examples/control_inventory.py templates --endpoint sandbox.cn-hangzhou.aliyuncs.com --team-id "$SANDBOX_TEAM_ID"` | 打印模板 ID、名称和类型。 |
| 查看 Team 配额 | `python examples/control_inventory.py quota --endpoint sandbox.cn-hangzhou.aliyuncs.com --team-id "$SANDBOX_TEAM_ID"` | 分别输出服务提供的配额和已用量。如果服务返回 404 ResourceQuotaNotFound，脚本打印当前 Team 没有配额配置。 |
| 创建和轮换一把测试 Key | `python examples/team_key_lifecycle.py --endpoint sandbox.cn-hangzhou.aliyuncs.com --team-id "$SANDBOX_TEAM_ID"` | 为指定 Team 新建 Key，更名、轮换、停用并删除。打印各次写入的返回类型、HTTP 状态和响应中的 Key 状态，并用新旧凭据查询 Sandbox 验证鉴权。 |
| 上传并校验一个本地文件 | `python examples/sandbox_files.py ./report.pdf` | 上传到新实例，在实例中计算 SHA-256，流式下载后与本地摘要比较，匹配时打印文件名及摘要。 |
| 异步批量处理两个文件 | `python examples/sandbox_batch.py` | 在新实例写入文本和从 Base64 解码的二进制数据，列出文件、重命名、读回字节，最后打印 `4 bytes received`。 |
| 异步终端与目录监听 | `python examples/sandbox_terminal.py` | 终端写出订单号，程序等待文件事件并核对终端输出与文件内容。此流程要求客户端到 envd 的长连接可以及时收到事件；等待首事件可能超时。 |

资源查询脚本还接受 `keys`、`volumes`、`snapshots`、`caches`、`warm-pools` 和 `sandboxes`。实际返回的记录取决于地域、资源和权限。

Key 生命周期示例会创建真实凭据。运行前，请确认当前 RAM 身份在传入的 Team 拥有 `sandbox:CreateApiKey`、`sandbox:DescribeApiKey`、`sandbox:UpdateApiKey`、`sandbox:ResetApiKey`、`sandbox:DeleteApiKey` 权限，且允许用新签发的 Key 查询该 Team 的 Sandbox。脚本只更新和删除从本次创建响应取得并经详情核实的 Key，凭据明文始终留在进程内。如果执行中断，可按脚本打印的唯一名称或其 `-renamed` 名称查找演示 Key，核对归属后先停用再删除。[各方法的参数和返回示例](../docs/preview-methods.md#apikey)

删除已停用的 Key 时，可以打印返回对象中的业务码。下面保留了这次调用的完整输出。

```python
result = client.ApiKey.delete(team_id=team_id, api_key_id=api_key_id)
print(type(result).__name__, {"http": result.api_metadata.status_code, "code": result.code})
```

```text
OperationSuccessResult {'http': 200, 'code': '200'}
```

资源查询使用阿里云 RAM 凭据。查询 Sandbox 或运行实例示例时，用 `SANDBOX_TEAM_ID` 指定团队，可从上面的 Team 列表取得 ID。如果已有该 Team 的 API Key，通过 `SANDBOX_API_KEY` 提供。只配置 RAM 凭据时，SDK 可复用该 Team 中唯一有效且能读取明文的 Key。[配置 Team API Key](../docs/configuration.md#配置-team-api-key)

三个实例示例还需要该 Team 中就绪的二代 Linux 模板。将模板 ID 设为 `SANDBOX_TEMPLATE_ID`。文件摘要示例需要镜像中安装了 `sha256sum`，终端示例需要可交互的 Shell 和 `tee`。例如，以下命令用选好的模板运行批量文件示例。

```bash
export SANDBOX_TEAM_ID="你的 Team ID"
export SANDBOX_TEMPLATE_ID="你的二代模板 ID"
python examples/sandbox_batch.py
```

每个实例示例创建一个最长运行 180 秒的 Sandbox，结束时会调用 `kill()`。如需核实，可用脚本打印的 ID 调用 `client.Sandbox.get_info(id, team_id=team_id)`。释放后通常会收到 404。示例默认访问杭州，其他地域用 `SANDBOX_POP_ENDPOINT` 指定地址。使用自定义入口时还需设置同地域的 `SANDBOX_ENDPOINT`。[命令、终端与文件接口](../docs/data.md)
