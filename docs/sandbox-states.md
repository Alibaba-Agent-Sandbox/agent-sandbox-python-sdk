# Sandbox 状态

查询单个 Sandbox 时调用 `client.Sandbox.get_info(sandbox_id, team_id=team_id)`。查询一组实例时调用 `client.Sandbox.list(team_id=team_id, state=[...])`。两版 SDK 的方法名相同，状态的精细程度取决于所连接的控制服务。状态值区分大小写。

## 如何理解一个状态

现行详情有四种成功状态，现行列表加上 `terminated` 共五种。目标 POP 的详情和列表保留九种内部状态。

| 底层 FC 状态 | POP 详情／列表 | 现行 E2B 详情 | 现行 E2B 列表 | 含义 |
| --- | --- | --- | --- | --- |
| Active | `running` | `running` | `running` | 运行中 |
| Resuming | `resuming` | `running` | `running` | 恢复中 |
| Pausing | `pausing` | `paused` | `paused` | 暂停中 |
| Paused | `paused` | `paused` | `paused` | 已暂停 |
| 无单一对应的 FC 值 | `pause_fail` | `paused` | `paused` | 暂停失败或等待超时 |
| 无单一对应的 FC 值 | `resume_fail` | `paused` | `paused` | 恢复失败或等待超时 |
| Snapshotting | `snapshotting` | `snapshotting` | `snapshotting` | 实例正在创建快照 |
| SnapshotFailed | `snapshot_failed` | `snapshot_failed` | `snapshot_failed` | 实例快照操作失败 |
| Expired、Deleted、Evicted | `terminated` | HTTP 404 | `terminated` | 到期、已删除或被驱逐。现行列表须显式筛选，且记录仍可见。 |

表中规则取自 2026-11-02 提供的 Sandbox Gateway 源码核对说明。SDK 使用服务返回的状态，FC 优先级、过期推导和恢复保护由部署的网关执行。详情读取和列表读取的时点、数据来源，以及恢复期间的保护逻辑，都可能影响同一次查询看到的值。

例如数据库记录为 `resume_fail`，实时 FC 已为 Active，现行详情可显示 `running`，POP 详情仍可显示 `resume_fail`。表中各值描述 Sandbox 实例的生命周期，快照资源有自己的状态。

## 查询详情和列表

**现行极速版兼容接口（preview）。** 详情优先读取可识别的实时 FC 状态，无法采用时使用内部记录。FC 的 Active 对应 `running`，Resuming 在兼容详情中也显示 `running`。MicroSandbox 恢复保护期间，即便 FC 已显示 Active，详情仍可能返回 `paused`。服务将无法识别的内部状态映射到兼容状态时默认使用 `paused`。详情成功时能看到 `running`、`paused`、`snapshotting` 或 `snapshot_failed`。终止后详情返回 HTTP 404。

现行列表根据已记录的状态生成结果。显式查询 `state=["terminated"]` 时还可得到 `terminated`。需要判断实例是否已可执行命令时，可用已绑定实例的 `sb.is_running()` 检查 envd，再根据所需业务调用判断是否可用。

**目标 POP 接口（0.0.1）。** 详情和列表从保存的状态记录读取，保留表中的九种区分。若记录仍为 `running`，但已超过到期时间，服务按实例自动暂停设置将其呈现为 `paused` 或 `terminated`。默认列表包含终止的记录。目标服务遇到无法识别的内部详情状态时可返回 HTTP 404 和 `SandboxExpired`。对服务成功返回的新状态字符串，SDK 原样交给调用方，应用可在分支末尾保留兼容处理。

以下示例在支持目标 POP 合同的端点读取列表。分页器在调用 `next_items()` 时取页。

```python
pages = client.Sandbox.list(
    team_id=team_id,
    state=["pausing", "paused", "pause_fail", "resume_fail"],
)
while pages.has_next:
    for item in pages.next_items():
        print(item.sandbox_id, item.state)
```

## 检查实例是否可用

`sb.is_running()` 访问已绑定实例的 envd `GET /health`。固定 E2B 版本在 HTTP 502 时返回 `False`，认证失败会抛出异常。控制服务的 `running` 可以包括恢复中的实例；envd 健康与特定业务端口就绪也有不同的检查方式。需要继续处理过渡状态时，可在应用设定的时间范围内重新查询详情或检查具体服务。遇到控制面 401、403 或连接错误时，应保留原错误，以便区分认证、网络和实例生命周期。
