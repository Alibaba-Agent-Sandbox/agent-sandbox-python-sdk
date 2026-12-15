# 运行 preview 示例

先按[安装指南](../README.md#从源码安装)安装 `v0.0.1-preview`，再获取同一标签的示例源码：

```bash
git clone --branch v0.0.1-preview --single-branch https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk.git
cd agent-sandbox-python-sdk
```

## 运行前准备

先完成[凭据配置及只读验证](../docs/configuration.md)，再选择下表中的任务。

| 输入 | 如何取得、在哪些示例中使用 |
| --- | --- |
| `SANDBOX_ENDPOINT` | 所用地域的 POP 主机名，例如 `sandbox.cn-hangzhou.aliyuncs.com` |
| `SANDBOX_TEAM_ID` | 同地域控制台中的 Team ID，或用有权限的 RAM 身份查询 Team 列表 |
| `SANDBOX_API_KEY` | 可选；由目标 Team 管理员提供的完整 Key。省略时，实例操作需要 RAM 身份有权读取该 Team 唯一有效的已有 Key |
| `ALIBABA_CLOUD_ACCESS_KEY_ID`、`ALIBABA_CLOUD_ACCESS_KEY_SECRET` | 使用 RAM 用户 AccessKey 时，在启动程序前设置；使用默认角色凭据时按凭据指南配置 |
| `ALIBABA_CLOUD_SECURITY_TOKEN` | 使用 STS 时与同次签发的临时 AK/SK 配套；长期 AK/SK 不设置此变量 |
| `SANDBOX_TEMPLATE_ID` | 已就绪模板的真实 ID；从已有模板启动时使用 |
| `SANDBOX_TEMPLATE_IMAGE` | 地域服务可以拉取的镜像地址和版本；只有新建模板的示例需要 |

`SANDBOX_*` 由示例代码读取并传入 SDK。SDK 不会自动加载当前目录的 `.env` 文件。不要把凭据提交到仓库。

创建模板的例子会产生模板和实例；从已有模板启动的例子只创建实例。程序的清理范围和异常后按 ID 清理步骤见[完整案例](../docs/template-to-sandbox.md)。读取列表的例子不会创建资源。Key 生命周期示例会轮换并删除它新建的 Key，运行前请确认用途与权限。

## 选择示例

在仓库根目录运行以下命令。

| 任务 | 命令 | 结果 |
| --- | --- | --- |
| [从镜像创建模板并运行沙箱](../docs/template-to-sandbox.md) | `python examples/template_to_sandbox.py` | 设置 `SANDBOX_TEAM_ID`、`SANDBOX_TEMPLATE_IMAGE` 并配置 RAM 凭据。等待模板就绪，运行 Python 打印 `42`，释放实例并删除新模板。 |
| 列出 Team | `python examples/control_inventory.py teams --endpoint sandbox.cn-hangzhou.aliyuncs.com` | 打印可见团队的 ID、名称、套餐（如有）和数量。 |
| 列出普通模板和 Layer | `python examples/control_inventory.py templates --endpoint sandbox.cn-hangzhou.aliyuncs.com --team-id "$SANDBOX_TEAM_ID"` | 打印模板 ID、名称和类型。 |
| 查看 Team 配额 | `python examples/control_inventory.py quota --endpoint sandbox.cn-hangzhou.aliyuncs.com --team-id "$SANDBOX_TEAM_ID"` | 打印配额和已用量。该 Team 尚未配置配额时会给出提示。 |
| 从同一模板选规格启动 | `python examples/template_profiles.py --image "$SANDBOX_TEMPLATE_IMAGE"` | 从创建结果中选一档启动，执行命令并清理。使用内置规格时选 4 核、8192 MB |
| 创建和轮换一把测试 Key | `python examples/team_key_lifecycle.py --endpoint sandbox.cn-hangzhou.aliyuncs.com --team-id "$SANDBOX_TEAM_ID"` | 创建 Key，更名、轮换、停用并删除。用新旧 Key 分别查询 Sandbox，检查轮换是否生效。 |
| 上传并校验一个本地文件 | `python examples/sandbox_files.py ./report.pdf` | 上传到新实例，在实例中计算 SHA-256，流式下载后与本地摘要比较，匹配时打印文件名及摘要。 |
| 异步批量处理两个文件 | `python examples/sandbox_batch.py` | 在新实例写入文本和从 Base64 解码的二进制数据，列出文件、重命名、读回字节，最后打印 `4 bytes received`。 |
| 异步终端与目录监听 | `python examples/sandbox_terminal.py` | 在终端写入文件，收到目录变更并读回内容后打印 `Observed result.txt containing order-0042`。 |

`control_inventory.py` 还支持 `keys`、`volumes`、`snapshots` 和 `sandboxes`。

运行 Key 示例的 RAM 身份需要该 Team 的 `sandbox:CreateApiKey`、`sandbox:DescribeApiKey`、`sandbox:UpdateApiKey`、`sandbox:ResetApiKey`、`sandbox:DeleteApiKey` 权限。新 Key 需能查询该 Team 的 Sandbox。如果中断，用打印的名称或加上 `-renamed` 的名称找到本次创建的 Key，先停用再删除。[各方法的参数和返回示例](../docs/api-key.md#apikey)

资源查询使用阿里云 RAM 凭据。查询 Sandbox 或运行实例示例时，用 `SANDBOX_TEAM_ID` 指定团队，可从上面的 Team 列表取得 ID。如果已有该 Team 的 API Key，通过 `SANDBOX_API_KEY` 提供。只配置 RAM 凭据时，SDK 可复用该 Team 中唯一有效且能读取明文的 Key。[配置 Team API Key](../docs/configuration.md#配置-team-api-key)

文件、批处理和终端示例使用就绪的 Linux 模板。文件校验需要 `sha256sum`，终端示例需要 Shell 和 `tee`。

```bash
export SANDBOX_TEAM_ID="你的 Team ID"
export SANDBOX_TEMPLATE_ID="你的模板 ID"
python examples/sandbox_batch.py
```

三个示例都在结束时释放实例，实例超时设为 180 秒。默认地域为杭州。`SANDBOX_ENDPOINT` 可指定其他地域的 POP 端点，`SANDBOX_POP_ENDPOINT` 可覆盖该值。使用官方 POP 地域端点时，SDK 自动选择同地域的实例网关。使用自定义 POP 地址时，通过 `E2B_API_URL` 指定实例网关。[命令、终端与文件接口](../docs/data.md)

多规格示例需要设置 `SANDBOX_TEMPLATE_IMAGE`，指向目标地域可拉取的 Linux 镜像，并使用有权创建、查询和删除测试模板的 RAM 身份。多规格操作失败时，示例报告一次失败，并在已取得默认档 ID 时显示该 ID。[权限和失败处理](../docs/template.md#用同一个模板启动不同规格的实例)
