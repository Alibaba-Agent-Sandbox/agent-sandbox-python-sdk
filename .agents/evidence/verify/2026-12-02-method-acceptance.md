# 两个版本的逐方法验收

方法目录按调用者可见的逻辑操作计数。两版均有 53 个控制方法、25 个 E2B 数据方法和 21 个辅助方法，共 99 项。preview 另有一个已有连接响应的本地转换，共 100 项。同步／异步、类／实例绑定和重载不重复计数。preview 中 47 个控制方法具有可发送的路径，6 个按约定本地拒绝。目标版 53 个控制方法具有 POP 路径。当前生产结论为有条件的分支候选，完整云端验收尚未通过。

| 安装制品 | Python 3.10 | Python 3.12 | 依赖与运行位置 |
| --- | --- | --- | --- |
| 0.0.1rc0 | 281 通过 | 281 通过 | 锁定依赖，在仓库外从 wheel 导入并执行 |
| 0.0.1 | 203 通过 | 203 通过 | 同上 |

两个 Python 版本的同版 wheel 字节一致。preview 的 SHA-256 为 `d2825a356aefb291930f680a29722e59dc6bb3fda93d95a0ed2804f880b2e62e`，目标版为 `fec2716cdbacea361413b0995bf74a884369287ff0f9c65db8cf8ab665fb16a6`。逐文件比对已安装的包源码与候选源码，目标 wheel 没有 preview Key 实现。mypy 1.19.1 对两个安装制品的公开调用类型样例均通过。原始合同检查核对 53 个操作、214 个根控制参数、26 个 envd HTTP 操作及 99 项共用逻辑调用。真实云测试在功能建设期间分别运行，覆盖的具体行为见下文，未将最终 wheel 的哈希写成所有云测试使用的制品身份。

## 控制方法

本地的 `test_resource_routes` 对 53 个接口逐一核查公开方法、路径、HTTP 方法、签名、非空业务结果及错误。六个实例操作另核对已绑定身份。preview 的七个当前服务入口另由 `test_preview_control` 验证真实表示、Key 域、无重放、游标和非法组合。目标的所有成功形态均通过本地协议测试。表中云端结果来自 cn-hangzhou，除单独说明外均含同步与异步。

| ID | 公开方法 | 操作 | preview 云端／本地拒绝 | 0.0.1 云端 |
| --- | --- | --- | --- | --- |
| C01 | `Sandbox.create` | `createSandbox` | 云端 201，独立详情核对 | 目标端点待提供 |
| C02 | `Sandbox.list` | `listSandboxesV2` | 云端 200，见下方列表范围 | 现行 POP 404 InvalidAction |
| C03 | `Sandbox.get_info` | `getSandboxV2` | 云端 200，删除后真实 404 | 目标端点待提供 |
| C04 | `Sandbox.kill` | `deleteSandbox` | 云端 204，独立 GET 404 | 目标端点待提供 |
| C05 | `Sandbox.update` | `updateSandbox` | 超时 204 并回读；网络 204，出网效果未通过 | 目标端点待提供 |
| C06 | `Sandbox.pause` | `pauseSandbox` | 云端 400，暂停未通过 | 目标端点待提供 |
| C07 | `Sandbox.connect` | `connectSandbox` | 运行中连接成功；暂停恢复未通过 | 目标端点待提供 |
| C08 | `Sandbox.allocate_l4_endpoint` | `allocateSandboxL4Endpoint` | 本地拒绝（已验证） | 目标端点待提供 |
| C09 | `Template.create` | `createTemplateV2` | 本地拒绝（已验证） | 目标端点待提供 |
| C10 | `Template.list` | `listTemplatesV2` | 本地拒绝（已验证） | 现行 POP 404 InvalidAction |
| C11 | `Template.delete` | `deleteTemplateV2` | 本地拒绝（已验证） | 目标端点待提供 |
| C12 | `Template.get_info` | `getTemplateV2` | 本地拒绝（已验证） | 目标端点待提供 |
| C13 | `Template.update` | `updateTemplateV2` | 本地拒绝（已验证） | 目标端点待提供 |
| C14 | `ApiKey.create` | `CreateApiKey` | 未实调 | 未实调 |
| C15 | `CustomDomain.create` | `CreateCustomDomain` | 未实调 | 未实调 |
| C16 | `Snapshot.create` | `CreateSnapshot` | 同步 云端 400 InvalidParameter，异步 未实调 | 未实调 |
| C17 | `Team.create` | `CreateTeam` | 云端成功 | 云端成功 |
| C18 | `TemplateCache.create` | `CreateTemplateCache` | 未实调 | 未实调 |
| C19 | `Volume.create` | `CreateVolume` | 未实调 | 未实调 |
| C20 | `WarmPool.create` | `CreateWarmPool` | 未实调 | 未实调 |
| C21 | `ApiKey.delete` | `DeleteApiKey` | 未实调 | 未实调 |
| C22 | `CustomDomain.delete` | `DeleteCustomDomain` | 未实调 | 未实调 |
| C23 | `Quota.delete` | `DeleteQuota` | 云端成功 | 云端成功 |
| C24 | `Snapshot.delete` | `DeleteSnapshot` | 未实调 | 未实调 |
| C25 | `Team.delete` | `DeleteTeam` | 云端成功 | 云端成功 |
| C26 | `TemplateCache.delete` | `DeleteTemplateCache` | 未实调 | 未实调 |
| C27 | `Volume.delete` | `DeleteVolume` | 未实调 | 未实调 |
| C28 | `WarmPool.delete` | `DeleteWarmPool` | 未实调 | 未实调 |
| C29 | `ApiKey.get_info` | `DescribeApiKey` | 云端成功 | 云端成功 |
| C30 | `Quota.get_info` | `DescribeQuota` | 云端成功 | 云端成功 |
| C31 | `TemplateCache.get_info` | `DescribeTemplateCache` | 仅真实 404 | 仅真实 404 |
| C32 | `WarmPool.get_info` | `DescribeWarmPool` | 仅真实 404 | 仅真实 404 |
| C33 | `CustomDomain.get_info` | `GetCustomDomain` | 仅真实 404 | 仅真实 404 |
| C34 | `Metrics.get_info` | `GetMetricData` | 云端成功 | 云端成功 |
| C35 | `ResourceUsage.get_info` | `GetResourceUsage` | 云端成功 | 云端成功 |
| C36 | `Snapshot.get_info` | `GetSnapshot` | 仅真实 404 | 仅真实 404 |
| C37 | `Team.get_info` | `GetTeam` | 云端成功 | 云端成功 |
| C38 | `Volume.get_info` | `GetVolume` | 仅真实 404 | 仅真实 404 |
| C39 | `ApiKey.list` | `ListApiKeys` | 云端成功 | 云端成功 |
| C40 | `CustomDomain.list` | `ListCustomDomains` | 云端 200，仅空页 | 云端 200，仅空页 |
| C41 | `Quota.list` | `ListQuota` | 云端 200，仅空页 | 云端 200，仅空页 |
| C42 | `Snapshot.list` | `ListSnapshots` | 云端 200，仅空页 | 云端 200，仅空页 |
| C43 | `Team.list` | `ListTeams` | 云端成功 | 云端成功 |
| C44 | `TemplateCache.list` | `ListTemplateCache` | 云端 200，仅空页 | 云端 200，仅空页 |
| C45 | `Volume.list` | `ListVolumes` | 云端 200，仅空页 | 云端 200，仅空页 |
| C46 | `WarmPool.list` | `ListWarmPools` | 云端 200，仅空页 | 云端 200，仅空页 |
| C47 | `ApiKey.reset` | `ResetApiKey` | 未实调 | 未实调 |
| C48 | `ApiKey.update` | `UpdateApiKey` | 未实调 | 未实调 |
| C49 | `CustomDomain.update` | `UpdateCustomDomain` | 未实调 | 未实调 |
| C50 | `Quota.update` | `UpdateQuota` | 云端成功 | 云端成功 |
| C51 | `Team.update` | `UpdateTeam` | 云端成功 | 云端成功 |
| C52 | `Volume.update` | `UpdateVolume` | 未实调 | 未实调 |
| C53 | `WarmPool.update` | `UpdateWarmPool` | 未实调 | 未实调 |

杭州四组原生 POP 调用分别使用两个版本的同步／异步入口。每组均独立创建、更新、回读并清理了本次的 Team 和配额。12 项有实际非空结果或可独立验证的变更，6 项仅有空页，5 项仅取得服务的不存在错误。快照在 preview 同步另用自建的运行中 base 实例尝试，创建返回 HTTP 400。按 Team、源实例及唯一本次名称复查为空，没有可用于正向查询或删除的已创建快照。Key 管理仅实调 list/get，轮换、创建、删除和更改策略尚无实云写验收。

preview 同步使用显式 Key，异步使用 AK/SK 解析指定 Team 的真实已有 Key。两组都创建并独立查明实例、取得初始健康和命令结果、更新超时并回读、连接运行中实例、删除并独立取得 404，显式查询终态页也找到对应 ID。同步样本创建后的首次 running 列表没有查到该实例，异步样本查到。现行服务查询一个不存在的模板仍返回五条其他模板的记录。preview 拒绝 template_id 筛选，两版有独立行为断言。仅文件系统模式在现行服务不受支持，preview 在本地拒绝 memory=False。两组默认暂停均返回 400，未得到暂停后恢复的正向结果。网络更新及还原均返回 204，随后出网和部分 envd 请求超时或连接中断，业务效果未验收。首次测试程序错误地要求云端 metadata 只有一个键，两个短实例按所设 TTL 终止，独立详情均 404 且终态列表包含对应 ID。随后两组按所有权标记核对并主动清理。其它数据矩阵使用的两实例也均 DELETE 204、独立 GET 404。

目标合同的两项只读实测在当前 POP 端点得到 InvalidAction.NotFound。实例绑定的目标形态、返回投影和 RAM 签名在本地验证；部署目标合同的端点和适用的 Team、模板是其正向云端验收条件。域名与证书、卷存储、缓存、预热池、微型沙箱快照和其它未实调写操作需归属明确的相应资源。没有把 404、HTTP 204 单一回执、空列表或本地拒绝记成完整正向业务通过。

## E2B 数据方法及原生返回对象

固定 e2b 2.51.0。在本地的 `test_data` 中，使用公开子对象发送 HTTP/Connect 请求，逐项检查路由、令牌、请求、业务字节或事件及错误。下表地理范围为杭州一个现行 envd 0.5.2 实例，通过 TLS 公网实例域名在同地域运行两套 wheel 的同步和异步程序。目标版数据测试用当前实例的真实令牌、版本和路由配上本地目标连接信封。它没有执行目标 POP create/connect。异地测试的流式超时保留为失败观察。

| ID | 调用 | 本地行为用例 | 当前 envd 0.5.2 或纯本地结果（两版） |
| --- | --- | --- | --- |
| D01 | `Sandbox.is_running` | `test_native_health_host_and_signed_urls` | 同步及异步均通过 |
| D02 | `Sandbox.download_url` | `test_native_health_host_and_signed_urls` | 签名 URL 单独 403，附实例令牌下载 200，字节一致 |
| D03 | `Sandbox.upload_url` | `test_native_health_host_and_signed_urls` | 签名 URL 单独 403，附实例令牌上传 201，内容相符 |
| D04 | `Sandbox.get_host` | `test_native_health_host_and_signed_urls` | 两版分别验证 envd 地址与 /health；另一次业务端口无凭据 403，加流量令牌 200 且内容相符 |
| D05 | `commands.list` | `test_native_commands_protocol` | 同步及异步均通过 |
| D06 | `commands.kill` | `test_native_commands_protocol` | 同步及异步均通过 |
| D07 | `commands.send_stdin` | `test_native_commands_protocol` | 同步及异步均通过 |
| D08 | `commands.close_stdin` | `test_native_commands_protocol` | 同步及异步均通过 |
| D09 | `commands.run` | `test_native_commands_protocol` | 同步及异步均通过 |
| D10 | `commands.connect` | `test_native_commands_protocol` | 同步及异步均通过 |
| D11 | `pty.kill` | `test_native_pty_protocol` | 同步及异步均通过 |
| D12 | `pty.send_stdin` | `test_native_pty_protocol` | 同步及异步均通过 |
| D13 | `pty.create` | `test_native_pty_protocol` | 同步及异步均通过 |
| D14 | `pty.connect` | `test_native_pty_protocol` | 同步及异步均通过 |
| D15 | `pty.resize` | `test_native_pty_protocol` | 同步及异步均通过 |
| D16 | `files.read` | `test_native_file_transfer_and_explicit_close` | 同步及异步均通过 |
| D17 | `files.write` | `test_native_file_transfer_and_explicit_close` | 同步及异步均通过 |
| D18 | `files.write_files` | `test_native_file_transfer_and_explicit_close` | 同步及异步均通过 |
| D19 | `files.list` | `test_native_filesystem_rpc` | 同步及异步均通过 |
| D20 | `files.exists` | `test_native_filesystem_rpc` | 同步及异步均通过 |
| D21 | `files.get_info` | `test_native_filesystem_rpc` | 同步及异步均通过 |
| D22 | `files.remove` | `test_native_filesystem_rpc` | 同步及异步均通过 |
| D23 | `files.rename` | `test_native_filesystem_rpc` | 同步及异步均通过 |
| D24 | `files.make_dir` | `test_native_filesystem_rpc` | 不一致。创建目录成功，再次创建仍返回 True，原生已存在分支预期 False |
| D25 | `files.watch_dir` | `test_native_watcher_protocol` | 同步及异步均通过 |
| H01 | `CommandHandle.disconnect` | `test_native_commands_protocol` | 同步及异步均通过 |
| H02 | `CommandHandle.wait` | `test_native_commands_protocol` | 同步及异步均通过 |
| H03 | `CommandHandle.kill` | `test_native_commands_protocol` | 同步及异步均通过 |
| H04 | `CommandHandle.send_stdin` | `test_native_commands_protocol` | 同步及异步均通过 |
| H05 | `CommandHandle.close_stdin` | `test_native_commands_protocol` | 同步及异步均通过 |
| H06 | `WatchHandle.stop` | `test_native_watcher_protocol` | 同步及异步均通过 |
| H07 | `WatchHandle.get_new_events` | `test_native_watcher_protocol` | 原生同步句柄读取真实事件。异步句柄使用回调 |
| H08 | `FileStreamReader.close` | `test_native_file_transfer_and_explicit_close` | 同步响应流关闭通过；异步方法单列 H09 |
| H09 | `AsyncFileStreamReader.aclose` | `test_native_file_transfer_and_explicit_close` | 异步响应流关闭通过；同步方法单列 H08 |
| H10 | `WriteInfo.from_dict` | `test_native_file_transfer_and_explicit_close` | 纯本地字典解析，两个构建中均通过 |

## 其它公开辅助方法

| 调用 | 验收内容 | 范围 |
| --- | --- | --- |
| `CloudPaginator.next_items / AsyncCloudPaginator.next_items` | `test_public_paginator_retries_same_page_and_stops` | 服务失败保留游标并可重取，末页结束；另有真实 POP 列表 |
| `Template.from_image` | `test_recipe_submission_and_terminal_branches` | 选择镜像及镜像认证配置 |
| `TemplateRecipe.run_cmd` | `test_recipe_submission_and_terminal_branches` | 有序命令与用户切换 |
| `TemplateRecipe.set_user` | `test_recipe_submission_and_terminal_branches` | 用户步骤序列化 |
| `TemplateRecipe.set_workdir` | `test_recipe_submission_and_terminal_branches` | 工作目录进入配方 |
| `TemplateRecipe.set_envs` | `test_recipe_submission_and_terminal_branches` | 变量保留大小写并进入配方 |
| `TemplateRecipe.set_start_cmd` | `test_recipe_submission_and_terminal_branches` | 启动与就绪命令进入最终配方 |
| `TemplateRecipe.set_ready_cmd` | `test_recipe_submission_and_terminal_branches` | 仅设置就绪命令的最终配方 |
| `FileContent.from_path` | `test_file_content_reaches_certificate_fields_and_closes_on_error` | 本地文件读取为 PEM、编码及输入错误 |
| `FileContent.from_base64` | `test_file_content_reaches_certificate_fields_and_closes_on_error` | Base64 解码进入证书字段，非法输入被拒 |
| `FileContent.open` | `test_file_content_reaches_certificate_fields_and_closes_on_error` | 不改变 E2B 文件输入类型，异常退出关闭本地流 |
| `CurrentSandboxConnection.from_response（仅 preview）` | `test_data / test_current_sandbox_lifecycle_uses_only_team_key_and_actual_responses` | 现行创建／连接 JSON、原生对象和缺字段；另有真实实例绑定 |

模板配方与文件转换的主要行为在本地完成。测试额外追踪到目标 Template 或 POP 证书的最终 HTTP 请求体。未将它们列为已完成云端模板构建或证书变更。

## 对抗复核与已修正的问题

第一轮分别独立检查控制参数与返回、E2B 子对象/句柄、云端权限与资源所有权。旧测试允许响应投影丢弃业务字段。在两个版本、两个 Python 版本中注入丢失 CreateVolume.volumeName、ListTeams 记录的对照改动，新增断言均检测到。真实旧 wheel 遇到 ListWarmPools 末页 nextToken=null 拒绝成功响应；只修正该响应字段，保留请求约束，并用四组真实末页重测。

第二轮交换审查。修复脚本忽略多发请求、误把共享源 metadata 当成完整用户标签、preview 公开运行时返回注解仍指向目标类型、网络出网开关写入字段和跨 Team 选择问题。为新建 Key 增加同一客户端按 Team 和 ID 续用、自建后跨同步与异步清理、掩码、过期、轮换、取消、不确定结果不重放以及多 Key 同时存在的反例。两个独立 HTTP 端点分别接收 AK/SK 签名和 Sandbox API Key，验证跨认证的创建与删除。正式版拒绝所有 preview 构造参数。对照含静态和本地测试，云上自动创建/轮换/注销管理 Key 仍待专门授权。

状态表来自给定的网关静态分析。实际观测了 running、删除后详情 404 及显式终态列表。暂停中、失败、恢复就绪保护、过期推导和未知内部状态没有在云端人为触发。两版的本地 HTTP 测试分别覆核四种/五种当前状态、九种目标状态、未来成功字符串及服务 404 错误。
