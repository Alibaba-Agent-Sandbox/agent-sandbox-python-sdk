# 查询 Sandbox 状态

通过 `sb.get_info().state` 读取实例状态。只有实例 ID 时，用 `client.Sandbox.get_info(sandbox_id, team_id=team_id).state`。

| `state` | 含义 |
| --- | --- |
| `running` | 实例在运行。 |
| `resuming` | 正在恢复。 |
| `pausing` | 正在暂停。 |
| `paused` | 实例已暂停。 |
| `pause_fail` | 暂停失败或等待暂停超时。 |
| `resume_fail` | 恢复失败或等待恢复超时。 |
| `snapshotting` | 正在为这个实例创建快照。 |
| `snapshot_failed` | 为该实例创建快照失败。 |
| `terminated` | 实例已终止，例如已到期、被删除或被驱逐。 |

服务可能返回新的状态字符串。业务程序可先保留原值，并按需查询[实例详情](sandbox.md)。

## 停止跟踪一个实例

当实例已终止或在当前 Team 中查不到时，可以停止轮询。下面的函数保留了权限错误和超时等其他异常。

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

`terminated` 表示实例已终止。404 只表示当前身份在所选地域和 Team 中查不到该实例。

## 按状态列出实例

省略状态时，由服务决定返回的范围，可能包含仍可见的 `terminated` 记录。只查询运行中和已暂停的实例时，传 `state=["running", "paused"]`。

```python
pages = client.Sandbox.list(team_id=team_id, state=["pausing", "paused", "pause_fail"])
while pages.has_next:
    for item in pages.next_items():
        print(item.sandbox_id, item.state)
```

`next_items()` 读取一页。异步分页器用 `await pages.next_items()`。如果只想查看仍可见的终止记录，请传 `state=["terminated"]`。详情和列表可能在不同时间反映同一次状态变化。

[分页读取全部结果](pagination.md)

## 检查能否执行命令

[选择 E2B 插件](client-options.md#为沙箱选择数据面插件)后，用 `sb.is_running()` 检查实例内的命令和文件服务是否可达。收到 502 时返回 `False`，认证失败或请求超时会抛出异常。要检查自己的 Web 服务，请访问它监听的端口。[命令、文件和终端](data.md)

实例处于运行状态、envd 可达和应用已就绪是三项独立的判断。需要确认命令执行权限时，可用一个简短命令验证返回值。应用有自己的健康检查路径时，还应按应用要求提交认证信息。
