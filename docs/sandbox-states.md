# Sandbox 状态

用 `sb.get_info().state` 查询已连接实例的状态。只有实例 ID 时，调用 `client.Sandbox.get_info(sandbox_id, team_id=team_id)`。需要判断是否能执行命令时，用 `sb.is_running()` 检查实例中的命令和文件服务。

| 想知道什么 | 查询结果 |
| --- | --- |
| 实例是否在运行 | `running` 包括正在恢复的实例。恢复期间也可能暂时显示 `paused`。 |
| 实例是否已暂停 | `paused` 也可能表示正在暂停，或之前的暂停、恢复失败。 |
| 实例是否正在拍快照 | `snapshotting` 表示正在创建快照，`snapshot_failed` 表示这次操作失败。要使用某个快照，请另查该快照自身的状态。 |
| 实例是否已经终止 | 终止后的详情通常返回 404。列表仍可能包含 `state == "terminated"` 的记录。 |

## 停止跟踪一个实例

对之前能查询的实例，继续使用同一地域、Team 和身份查询。如果读到 `terminated`，可以确认实例已终止。如果收到 404，只能确定当前查不到该实例。两种情况都可以停止轮询。需要区分「已终止」和「不可见」时，保留两种结果。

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

## 列出终止记录

省略 `state` 时，列表包含仍可见的终止记录。只查看已终止的实例时，传 `state=["terminated"]` 并逐页读取。新删除的实例可能过一段时间才出现在列表里。实例到期时，服务会按照创建时的配置暂停或终止它。

```python
pages = client.Sandbox.list(team_id=team_id, state=["terminated"])
while pages.has_next:
    for item in pages.next_items():
        print(item.sandbox_id, item.state)
```

`next_items()` 读取一页。异步入口为 `client.AsyncSandbox.list(...)`，用 `await pages.next_items()` 取页。[查询的参数和返回示例](preview-methods.md#sandboxlist)

以下是杭州一个 Team 的实际第一页。代码打印整页类型、首项类型、本页条数、首项状态，以及服务是否省略了 `max_results`。

```python
from agent_sandbox_sdk import UNSET

pages = client.Sandbox.list(team_id=team_id)
first = pages.next_items()
if first:
    print(type(pages.last_result).__name__, type(first[0]).__name__, len(first),
          first[0].state, pages.last_result.max_results is UNSET)
```

```text
SandboxPage SandboxInfo 20 terminated True
```

## 检查实例是否可用

`sb.is_running()` 检查实例内的文件与命令服务。网关返回 502 时得到 `False`，认证失败或请求超时会抛出异常。如果要确认自己的 Web 服务已就绪，请访问该服务监听的端口。[命令、终端和文件](data.md)
