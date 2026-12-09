# Preview 逐项修复验证

测试日期为 2026-12-09。真实服务使用杭州极速版、独立的临时资源与官方 base 镜像。模板 ID 和实例 ID 在记录中使用占位符。

## 独立的普通模板规格验证

| Template.create 传入的规格 | 创建回执 | 同一 ID 的 get_info | 删除后的独立查询 |
| --- | --- | --- | --- |
| 仅 CPU 2 | HTTP 200，模板 ID `<T1>` | cpu=2，memory_size=2048，ready | 404 TemplateNotFound |
| 仅内存 2048 MB | HTTP 200，模板 ID `<T2>` | cpu=2，memory_size=2048，ready | 404 TemplateNotFound |
| CPU、内存均省略 | HTTP 200，模板 ID `<T3>` | cpu=2，memory_size=2048，ready | 404 TemplateNotFound |

三次调用各取得一个模板 ID。使用本次的唯一标签和名称核对归属，逐个删除后标签查询均为空。返回的 CPU、内存仅代表本次服务的实际取值。此前的历史制品不用于证明本次输入的受理。

## 制品与回归

运行时代码为 `e0a63983200c96183a4c1cd2bbb9b109587cd0e4`。上述三个普通模板用例在冻结前的开发工作树执行。以下多规格、数据连接及 Team/Quota 验证使用冻结的 `0.0.1rc0` wheel，SHA-256 为 `217ec0a7cb00ee679c505cc4004cc4a0f8ff243d04a0720e0d6663cfd32e0e8a`。

| 环境 | 执行结果 |
| --- | --- |
| Python 3.10.20 和 3.12.15 | 两次均从仓库外导入同一 wheel，分别 549 项通过，2 项需杭州服务的多规格测试在此套件跳过。输入对照使用给定的完整 OpenAPI。 |
| 杭州多规格模板 | 上述 2 项随后使用云服务独立执行，同步、异步均通过。按默认 ID 选 4 核、12288 MB，实例详情读到 4 核、12288 MB，`commands.run("printf ready")` 返回 `stdout="ready"`、`exit_code=0`。更新后逐个 ID 读到 `allowInternetAccess=false`。 |
| 同名模板更换规格 | 初次创建返回 1/2048 和 2/4096 的两个 ID。同名申请新默认档 3/6144 得到 `ValueError`，原 ID 和规格仍可查询。显式删除后同名重建得到两个新 ID，3/6144 与 2/4096 均为 `ready`。最终按四个 ID 分别查询均为 `404 TemplateNotFound`。 |
| 显式 envd 地址 | 同步、异步使用实例返回的 ID、真实令牌、版本和其 HTTPS 地址。本地绑定时省略 `domain`，`is_running()` 返回 `True`，文件字节一致，命令退出码均为 `0`。只给 envd 地址时，端口域名和签名文件 URL 各自报告缺少的输入。 |
| 独立 Team 和配额 | 同步、异步分别创建各自的 Team。配置前配额查询 404，写入 `cpu=0, memory_size=0, instance_count=0` 后详情返回 200 并读回 `instance_count=0`。删除配额与 Team 后独立按 ID 查回 404，按 Team 名查询为空。 |

多规格正常创建只合并各档的创建回执。表中的 `ready` 来自测试随后主动调用的详情。唯一名称、Team、凭据和资源 ID 均已脱敏。[方法输入与返回值](2026-12-09-preview-review-results.json) · [同名模板完整调用结果](2026-12-09-template-reconfiguration.json)

### 读取、凭据和部分写入

独立测试分别校验了未选档缺失时只创建一台实例、单档按 ID 操作在禁止列模板时的请求数、超过服务分页上限时保留最后一页、同名不同批次的身份冲突，以及部分更新和删除的逐档结果。丢回执、签名前失败、无关档缺失和分页服务错误使用本地可控传输复现。第二轮交叉检查补上了凭据错误来源、真实端口及地址错误和 Go 的异构文件默认时限用例。

本次实际查询了既有 Team Key 的详情并使用该 Team 身份启动实例。客户端自签发后直接按该 ID 复查、签名前凭据错误可再次尝试，以及丢回执禁止再次签发，均有本地 HTTP 回归。本次没有签发新的长期 Team Key。普通列表在并发写入时出现短页的服务含义、HTTP 200 业务拒绝的写入副作用，都没有新的云端保证。

### 流式调用修复前的逐项数据测试

在杭州实例内用 Python 3.13.13 安装同一 wheel，核对包内模块后，通过公网 HTTPS 访问该实例的 `envd 0.6.1`。另从工作站用 Python 3.12.15 测试同一版本的 envd。每项都执行了准备、目标方法和结果断言。两个地点各自使用独立的测试实例，最后均删除并独立查回 404。

| 运行位置 | 同步数据方法 | 异步数据方法 | 同步句柄及本地模型 | 异步句柄及本地模型 |
| --- | --- | --- | --- | --- |
| 杭州地域内 | 25/25 | 25/25 | 9/9 | 8/8 |
| 工作站复用客户端 | 4/25 | 5/25 | 1/9 | 1/8 |

杭州的 `commands.run("printf worked")` 返回 `CommandResult(stderr='', stdout='worked', exit_code=0, error=None)`，文件读取返回 `bytearray(b'data\x00\xff')`。签名文件 URL 在受保护实例上只带 URL 返回 403，附实例令牌的上传、下载均返回 200。工作站运行中后台命令流及后续调用出现超时、取消或连接错误，部分用例在准备阶段中断。两处结果单独保留，故障原因尚未确定。[每项实际返回与失败位置](2026-12-09-preview-python-data.json) · [逐项输入及断言](../../../tests/live/envd_methods.py) · [工作站问题 #30](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/30)

## 最终制品的工作站和杭州复测

修复后的 wheel SHA-256 为 `ed9e8fa71f993f209c61ae3c79100281f3ad73bf7f06a7a3ee803d0fad8ea7c1`，运行时代码为 `b15a1535097c4ad3a4cabc6134592c2514d7a2ab`。工作站和杭州实例内的安装均逐一核对 27 个模块的字节。工作站使用 Python 3.12.15，杭州使用 Python 3.13.13；两地用同一受保护实例的真实 ID 和令牌，连接其公开 HTTPS 路由。云内进程只接收该实例的 envd 身份。

| 运行位置 | 同步数据方法 | 异步数据方法 | 同步句柄方法 | 异步句柄方法 |
| --- | --- | --- | --- | --- |
| 工作站 | 25/25 | 25/25 | 8/8 | 7/7 |
| 杭州地域内 | 25/25 | 25/25 | 8/8 | 7/7 |

另外，本地模型 `WriteInfo.from_dict` 在四组中均通过。`commands.run("printf worked")` 实际返回 `CommandResult(stderr='', stdout='worked', exit_code=0, error=None)`。文件读回 `bytearray(b'data\x00\xff')`。同步、异步省略 `domain`、显式传入该实例的可信地址时，`is_running()` 返回 `True`，`commands.run("printf f11-ready")` 的 stdout 为 `f11-ready`、退出码 `0`。同一制品另行通过了杭州多规格模板的同步和异步正常流程。实例和模板清理后按各自 ID 独立查询均为 404。

同一工作站、同一实例、四个独立进程的对照采用相同的前台命令、后台命令、列表、文件和清理操作。在默认传输配置下，同步和异步各通过 3/7，后台命令仍运行时 `commands.list` 均在约 5 秒超时。只把流式 RPC 预先分到独立 HTTP/1.1 池，两个模式都通过 7/7。该对照同时改变了流使用的协议和连接池，未观测云网关设置。对照与新制品逐方法的实际返回分别保存。[最终制品、逐方法结果及清理](2026-12-09-preview-regional-streams.json)
