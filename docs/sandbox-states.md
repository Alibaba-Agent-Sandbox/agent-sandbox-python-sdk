# 查询 Sandbox 状态

用 `sb.get_info().state` 读取实例状态。手头只有 ID 时，用 `client.Sandbox.get_info(sandbox_id, team_id=team_id).state`。详情和列表都使用以下状态。

| `state` | 含义 |
| --- | --- |
| `running` | 实例正在运行。 |
| `resuming` | 正在恢复。 |
| `pausing` | 正在暂停。 |
| `paused` | 实例已暂停。 |
| `pause_fail` | 暂停失败或等待暂停超时。 |
| `resume_fail` | 恢复失败或等待恢复超时。 |
| `snapshotting` | 正在为这个实例创建快照。 |
| `snapshot_failed` | 为实例创建快照失败。 |
| `terminated` | 实例已终止，例如已到期、被删除或被驱逐。 |

## 停止跟踪一个实例

要停止轮询，可检查两个结果。`state == "terminated"` 表示实例已终止。404 表示当前身份在这个地域和 Team 中查不到该实例。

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

其他错误会抛给调用方，包括权限不足或请求超时。

## 按状态列出实例

```python
pages = client.Sandbox.list(team_id=team_id, state=["pausing", "paused", "pause_fail"])
while pages.has_next:
    for item in pages.next_items():
        print(item.sandbox_id, item.state)
```

`next_items()` 每次返回一页，异步读取用 `await pages.next_items()`。只查仍可见的终止记录时，传 `state=["terminated"]`。刚变更的状态可能稍后才出现在列表中。

## 检查能否执行命令

连接实例的命令和文件服务后，调用 `sb.is_running()` 检查它是否可访问。成功返回 `True`，收到 502 时返回 `False`，认证失败或超时会抛出异常。要检查自己启动的 Web 服务，请访问它监听的端口。[命令、文件和终端](data.md)
