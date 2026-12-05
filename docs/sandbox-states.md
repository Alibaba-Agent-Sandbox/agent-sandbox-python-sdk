# Sandbox 状态

用 `client.Sandbox.get_info(sandbox_id, team_id=team_id)` 查询单个实例，读取返回对象的 `state`。用 `client.Sandbox.list(team_id=team_id, state=[...])` 按状态筛选实例。状态值使用小写，区分大小写。

| 实例情况 | `get_info()` | `list()` |
| --- | --- | --- |
| 运行中（Active）或恢复中（Resuming） | `running` | `running` |
| 已暂停（Paused）或暂停中（Pausing） | `paused` | `paused` |
| 暂停或恢复失败，详情采用已记录的失败状态 | `paused` | `paused` |
| 正在创建实例快照（Snapshotting） | `snapshotting` | `snapshotting` |
| 实例快照操作失败（SnapshotFailed） | `snapshot_failed` | `snapshot_failed` |
| 到期、删除或被驱逐，已判定为终止 | HTTP 404 | 记录仍可见且查询包含终态时返回 `terminated` |

## 查询详情和列表

详情优先采用可识别的实时 FC 状态，其他情况使用服务记录。即使上一次恢复失败，只要实时状态已是 Active，详情也可能返回 `running`。MicroSandbox 恢复期间，FC 已显示 Active 而 envd 仍在准备时，详情可能继续显示 `paused`。服务将未识别的内部状态映射为 `paused`。

列表使用已记录的状态。对于仍记录为运行中但已经超过生命周期期限的实例，服务可根据自动暂停设置推导出暂停或终止。因此，列表和详情可能在同一时刻读到不同状态。删除后的单实例详情返回 HTTP 404。省略 `state` 时，SDK 请求现行服务可查询的五种状态，包含 `terminated`。要只查找终止记录，传 `state=["terminated"]` 并逐页读取。新删除的实例可能暂时未出现在列表里。

```python
pages = client.Sandbox.list(team_id=team_id, state=["terminated"])
while pages.has_next:
    for item in pages.next_items():
        print(item.sandbox_id, item.state)
```

`next_items()` 读取一页。异步入口为 `client.AsyncSandbox.list(...)`，用 `await pages.next_items()` 取页。[查询的参数和返回示例](preview-methods.md#sandboxlist)

在杭州对一个保留了终态记录的 Team 读取默认第一页，下面的调用打印了整页类型、条目类型、数量、首项状态，以及服务是否省略了 `max_results`。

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

`running` 包含恢复中的实例。需要立即运行命令时，可先用已连接实例的 `sb.is_running()` 访问 envd 的 `GET /health`。固定的 E2B 客户端收到 HTTP 502 时返回 `False`，认证失败会抛出异常。业务端口是否就绪，需要访问该端口提供的服务。[命令、终端和文件](data.md)
