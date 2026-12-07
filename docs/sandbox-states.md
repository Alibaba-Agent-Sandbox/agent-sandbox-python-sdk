# 查询 Sandbox 状态

通过 `sb.get_info().state` 读取一个实例的状态。只有 ID 时，调用 `client.Sandbox.get_info(sandbox_id, team_id=team_id)`。下面是本版本的详情和列表中定义的状态。

| `state` | 含义 |
| --- | --- |
| `running` | 实例在运行。要确认能否执行命令，可检查实例内的 envd 服务。 |
| `resuming` | 正在恢复。 |
| `pausing` | 正在暂停。 |
| `paused` | 实例已暂停。 |
| `pause_fail` | 暂停失败或等待暂停超时。 |
| `resume_fail` | 恢复失败或等待恢复超时。 |
| `snapshotting` | 正在为这个实例创建快照。 |
| `snapshot_failed` | 实例的快照操作失败。要查看某个快照的状态，请查询该快照。 |
| `terminated` | 实例已终止，例如已到期、被删除或被驱逐。 |

## 停止跟踪一个实例

此前能查询的实例可能已经终止，也可能已无法在当前 Team 中查询。若只需决定是否继续轮询，可以这样写。其他服务错误和连接错误会继续抛给调用方。

```python
from agent_sandbox_sdk import CloudApiError


def should_stop_polling(client, team_id, sandbox_id):
    try:
        info = client.Sandbox.get_info(sandbox_id, team_id=team_id)
    except CloudApiError as error:
        if error.status_code == 404:
            return True
        raise
    return info.state == "terminated"
```

若需向用户显示确切原因，分别保留这两种结果。详情明确返回 `terminated` 表示已终止。404 表示在所选地域、Team 和当前身份下查不到该实例。

## 按状态列出实例

```python
pages = client.Sandbox.list(team_id=team_id, state=["pausing", "paused", "pause_fail"])
while pages.has_next:
    for item in pages.next_items():
        print(item.sandbox_id, item.state)
```

`next_items()` 读取一页。异步分页器用 `await pages.next_items()`。如果只想查看仍可见的终止记录，请传 `state=["terminated"]`。详情和列表可能在不同时间反映同一次状态变化。

## 检查能否执行命令

为实例设置好命令和文件连接后，调用 `sb.is_running()` 可以检查 envd 是否可用。网关返回 502 时结果为 `False`，认证失败或请求超时则抛出异常。要确认自己的 Web 服务是否就绪，请访问该服务监听的端口。[命令、文件和终端](data.md)
