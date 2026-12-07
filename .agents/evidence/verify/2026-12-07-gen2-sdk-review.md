# 二代 preview 逐方法复核

杭州的本次实测使用从独立目录安装的 `0.0.1rc0` wheel，SHA-256 为 `08baa51ebe3924116affd4cbae7ef9072424c892437bb85261316d6182304b40`。包内 24 个 SDK 模块与上一轮 `c514b3f58bf1` 完全相同。本次安装包独立连接云服务，写后回查，并在资源释放后核对详情。下表的“通过”表示这个方法有正向业务结果。参数组合、工作站连接和地域权限分别记录。

## 公开能力与实际结果

现行 [POP 操作目录](https://api.aliyun.com/meta/v1/products/Sandbox/versions/2026-08-20/api-docs.json) 有 46 项，38 项在 SDK 范围内。其余为五个自定义域名操作、变更资源组、查询指标和查询资源用量。当前目录未列出独立的资源标签操作，资源自身的标签字段仍可用。现行 Team Key 服务另外提供 8 个 Sandbox 控制方法。十二月原件有 57 项，其中六项标记为不公开，五项自定义域名由产品排除。最终两版各有 46 个控制方法。原件 SHA、字段数和操作名逐项列在[控制结果](2026-12-07-gen2-sdk-review-control.json)。

固定 E2B 2.51.0 有 10 个文件方法、6 个命令方法、5 个 PTY 方法及 4 个通用实例方法。另有 21 项分页、句柄、配方或本地转换方法，合计 92 项，异步变体和同一操作的实例调用不另计。实例内解释器、上游未提供公开 Python 方法的 envd 路由均不纳入这 25 项。[实际返回与两处运行结果](2026-12-07-gen2-sdk-review-data.md) · [公开方法与输入输出](../../../docs/preview-methods.md)

| Python 控制方法 | 同步 | 异步 |
| --- | --- | --- |
| `ApiKey.create` | 通过 | 通过 |
| `ApiKey.delete` | 通过 | 通过 |
| `ApiKey.get_info` | 通过 | 通过 |
| `ApiKey.list` | 通过 | 通过 |
| `ApiKey.reset` | 通过 | 通过 |
| `ApiKey.update` | 通过 | 通过 |
| `Quota.delete` | 通过 | 通过 |
| `Quota.get_info` | 通过 | 通过 |
| `Quota.list` | 通过 | 通过 |
| `Quota.update` | 通过 | 通过 |
| `Sandbox.allocate_l4_endpoint` | 无私网端点 | 无私网端点 |
| `Sandbox.connect` | 通过 | 通过 |
| `Sandbox.create` | 通过 | 通过 |
| `Sandbox.get_info` | 通过 | 通过 |
| `Sandbox.kill` | 通过 | 通过 |
| `Sandbox.list` | 通过 | 通过 |
| `Sandbox.pause` | 通过 | 通过 |
| `Sandbox.update` | 通过 | 通过 |
| `Snapshot.create` | 通过 | 通过 |
| `Snapshot.delete` | 通过 | 通过 |
| `Snapshot.get_info` | 通过 | 通过 |
| `Snapshot.list` | 通过 | 通过 |
| `Team.create` | 通过 | 通过 |
| `Team.delete` | 通过 | 通过 |
| `Team.get_info` | 通过 | 通过 |
| `Team.list` | 通过 | 通过 |
| `Team.update` | 通过 | 通过 |
| `Template.create` | 通过 | 通过 |
| `Template.delete` | 通过 | 通过 |
| `Template.get_info` | 通过 | 通过 |
| `Template.list` | 通过 | 通过 |
| `Template.update` | 通过 | 通过 |
| `TemplateCache.create` | 一代缓存，本次不适用 | 一代缓存，本次不适用 |
| `TemplateCache.delete` | 一代缓存，本次不适用 | 一代缓存，本次不适用 |
| `TemplateCache.get_info` | 一代缓存，本次不适用 | 一代缓存，本次不适用 |
| `TemplateCache.list` | 一代缓存，本次不适用 | 一代缓存，本次不适用 |
| `Volume.create` | 通过 | 通过 |
| `Volume.delete` | 通过 | 通过 |
| `Volume.get_info` | 通过 | 通过 |
| `Volume.list` | 通过 | 通过 |
| `Volume.update` | 通过 | 通过 |
| `WarmPool.create` | 通过 | 通过 |
| `WarmPool.delete` | 通过 | 通过 |
| `WarmPool.get_info` | 通过 | 通过 |
| `WarmPool.list` | 通过 | 通过 |
| `WarmPool.update` | 通过 | 通过 |

二代或通用的 42 个方法中，41 个同步和异步均有正向结果。二代基础模板 CRUD 包括按唯一标签列表确认、详情读取、更新内存后读回及删除后的详情和列表检查。快照创建、恢复产生不同实例，重新读取的文件为 `b'hello from the snapshot\n'`。仓库内的 `control.py --owned-snapshot --restore-file` 另外经过独立运行。两种模式都在全新的专用 Team 完成 Key 创建、修改、重置、停用、删除，以及显式允许时生成一把并复用它创建二代实例。两个临时卷均更新了 OSS 路径并读回；两个预热池从零扩到一，独立详情给出 `ready=1` 后释放。测试专用模板、实例、快照、Team、Key、卷和私有 OSS 依赖对象/桶均已确认释放。

## 适用条件

- `allocate_l4_endpoint` 本次无入口 VPC 时得到 503。同账号同地域此前在两个方向均提供了真实 VPC、交换机、安全组，创建时返回 400、提示入站 VPC 未开通。另一个独立出站 VPC 的实例和网卡均已验证，不能用作私网 TCP 收发证据。依赖条件详见[入站和出站实测](2026-12-07-preview-vpc-l4.md)。普通二代模板 CRUD 通过，Layer 创建仍只有 403 的记录。
- `Sandbox.list` 两种模式都获取到了本次运行态、暂停态实例。删除后同一身份的详情均确认 404，同步显式终态查询在有界时间内未命中本次 ID；异步命中。空页本身不能证明删除或仍在运行。
- 杭州二代 envd 0.6.1 的 25 项分别在同步和异步全部通过。相同实例、相同 wheel 从工作站复用客户端均为 4/25；各场景独立进程复测后，两轮并集分别为 15/25、14/25。原始失败的阶段与成功结果分别保留。文件 metadata、较高版本的监听选项、私网地址、Layer 权限均不能从基本方法通过推出。[运行限制及未决问题](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/30)
- 目标公开字段严格按原名转 snake_case，不能把现行服务的所有私有选项当成可传的参数。现行 ListTemplates 有 prefix，在 SDK 中按名称前缀可遍历分页后过滤。早期原生 copy/envdInject、旧 metadata 筛选和运行中追加挂载等能力与目标字段并不等价。SDK 没有把这些私有名字改作公共参数，也没有把相似字段写成具有相同效果。
- 项目中只有基础 `Sandbox` / `AsyncSandbox`。文件内的路径、命令回调、句柄、流的业务行为保留 E2B 原型。本机路径、文件对象和 Base64 是显式转换。运行位置、上游最小版本和返回内容由实际实例决定。

## 复验与交叉检查

1. 用 `tests/live/check_pop_catalog.py` 比对本次下载的官方目录与两种公共入口，四个差集均为空。加入一项未分类操作后返回非零。原件对 46 个操作逐一核对了 194 个顶层字段（66 path、40 query、88 body），测试从仓库外载入两份 wheel 的签名与嵌套模型。
2. 驱动见[测试清单](../../../tests/README.md)。一代缓存拥有独立运行方法，本轮未执行一代写操作。区域无准入、显式拒绝、无匹配项以及服务错误均不计为该方法的正向通过。团队删除须按确切 ID 得到 TeamNotFound、精确名称列表也为空。
3. 实际运行首页、迁移示例、本地文件哈希和异步批处理，输出依次是 `Hello from the sandbox!`、`Sandbox True`、与本地相同的 SHA-256、`4 bytes received`，并各自确认释放。在工作站运行终端示例得到 `TimeoutException`，已独立确认清理。资源列表示例带文档规定的 `--endpoint` 后查到指定模板。初次验证漏传该选项，参数解析器退出 2。
4. 三名审查者先独立核查原生目录/模型、测试退出与清理、文档的 Python 用法。第二轮交换证据，发现模板 ID 已返回但列表延迟时的清理、Team 详情仍可见却因空页误判释放，以及写死 HTTP 状态的验收断言。已修复并加入反例。公共文档中的 200/201 差异已移除，状态轮询同时处理可见终态和实例不可见，其他错误继续抛出。

用最终同一 wheel 在仓库外运行整套回归，Python 3.10 为 486 项通过，Python 3.12 为 486 项通过。十个模板配方与本地文件转换方法按用户手册的原例执行，在同步与异步入口分别记录了[字面输出](2026-12-07-gen2-sdk-review-local.json)。分页在真实资源上读取，WriteInfo 与适用的九个句柄方法在数据证据中逐项列出。文档与代码生成检查通过，隔离检出不含历史设计源包，未重新生成历史研究材料。

本次没有发布到 PyPI。工作站与私网准入缺口继续由 [Issue 5](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/issues/5) 跟踪。
