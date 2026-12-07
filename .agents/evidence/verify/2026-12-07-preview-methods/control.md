# 控制方法的实际输入和输出

2026-12-07，杭州，安装包 `0.0.1rc0`，SHA-256 `3a4643058c846d734b945ae5725b182099dc406f4f334a2213b1fbed5eccf56b`。以下每个输出与上方调用同次采集。

`client` 是 `AgentSandbox`。每项测试只使用本轮拥有的资源或有权读取的既有资源。`team_id`、`api_key_id`、`sandbox_id`、`volume_id`、`snapshot_id` 取对应资源的真实 ID。`template_id` 指该操作适用代际的就绪模板；`marker` 和 `name` 是本轮独立名称或标记。Key 输出可见本次测试起的名称、状态、ID 相等性和明文是否存在。卷的 `config` 使用杭州既有 OSS bucket、`bucket_path="/input/"`、`read_only=True` 和 `endpoint="oss-cn-hangzhou.aliyuncs.com"`。

分页示例在 `next_items()` 取得服务结果。打印表达式就地读取对象的字段。表中的 `UNSET` 是安装包对服务省略字段的表示。[逐项云端回读、资源清理与调用时间](control.json)

## `Sandbox.create`

**同步 · HTTP 201 · `Sandbox`**

```python
sb = client.Sandbox.create(team_id=team_id, template_id=template_id, timeout=630, env_vars={"SDK_ACCEPTANCE": "dec07"}, metadata={"sdk-acceptance": marker}, network={"allow_public_traffic": False})
print(type(sb).__name__, type(sb.result).__name__, {"http": sb.result.api_metadata.status_code, "same_id": sb.result.sandbox.sandbox_id == sb.sandbox_id, "template_id": sb.result.sandbox.template_id})
```

```text
Sandbox SandboxConnectionResult {'http': 201, 'same_id': True, 'template_id': 'python-hello-gen2'}
```


**异步 · HTTP 201 · `AsyncSandbox`**

```python
sb = await client.AsyncSandbox.create(team_id=team_id, template_id=template_id, timeout=630, env_vars={"SDK_ACCEPTANCE": "dec07"}, metadata={"sdk-acceptance": marker}, network={"allow_public_traffic": False})
print(type(sb).__name__, type(sb.result).__name__, {"http": sb.result.api_metadata.status_code, "same_id": sb.result.sandbox.sandbox_id == sb.sandbox_id, "template_id": sb.result.sandbox.template_id})
```

```text
AsyncSandbox SandboxConnectionResult {'http': 201, 'same_id': True, 'template_id': 'python-hello-gen2'}
```


## `Sandbox.list`

**同步 · HTTP 200 · `CloudPaginator`**

```python
p = client.Sandbox.list(team_id=team_id, state=["running"], max_results=100)
while p.has_next:
    rows = p.next_items()
    if any(row.sandbox_id == sandbox_id for row in rows):
        break
print(type(p).__name__, type(p.last_result).__name__, [{"state": row.state, "same_marker": row.metadata["sdk-acceptance"] == marker} for row in rows if row.sandbox_id == sandbox_id])
```

```text
CloudPaginator SandboxPage [{'state': 'running', 'same_marker': True}]
```


**异步 · HTTP 200 · `AsyncCloudPaginator`**

```python
p = client.AsyncSandbox.list(team_id=team_id, state=["running"], max_results=100)
while p.has_next:
    rows = await p.next_items()
    if any(row.sandbox_id == sandbox_id for row in rows):
        break
print(type(p).__name__, type(p.last_result).__name__, [{"state": row.state, "same_marker": row.metadata["sdk-acceptance"] == marker} for row in rows if row.sandbox_id == sandbox_id])
```

```text
AsyncCloudPaginator SandboxPage [{'state': 'running', 'same_marker': True}]
```


## `Sandbox.get_info`

**同步 · HTTP 200 · `SandboxInfo`**

```python
r = client.Sandbox.get_info(sandbox_id, team_id=team_id)
print(type(r).__name__, {"state": r.state, "cpu": r.cpu, "memory_size": r.memory_size, "disk_size": r.disk_size, "same_id": r.sandbox_id == sandbox_id})
```

```text
SandboxInfo {'state': 'running', 'cpu': 2, 'memory_size': UNSET, 'disk_size': UNSET, 'same_id': True}
```


**异步 · HTTP 200 · `SandboxInfo`**

```python
r = await client.AsyncSandbox.get_info(sandbox_id, team_id=team_id)
print(type(r).__name__, {"state": r.state, "cpu": r.cpu, "memory_size": r.memory_size, "disk_size": r.disk_size, "same_id": r.sandbox_id == sandbox_id})
```

```text
SandboxInfo {'state': 'running', 'cpu': 2, 'memory_size': UNSET, 'disk_size': UNSET, 'same_id': True}
```


**已连接实例上的同一方法**

**同步 · HTTP 200 · `SandboxInfo`**

```python
r = sb.get_info()
print(type(r).__name__, {"state": r.state, "cpu": r.cpu, "memory_size": r.memory_size, "disk_size": r.disk_size, "same_id": r.sandbox_id == sandbox_id})
```

```text
SandboxInfo {'state': 'running', 'cpu': 2, 'memory_size': UNSET, 'disk_size': UNSET, 'same_id': True}
```


**异步 · HTTP 200 · `SandboxInfo`**

```python
r = await sb.get_info()
print(type(r).__name__, {"state": r.state, "cpu": r.cpu, "memory_size": r.memory_size, "disk_size": r.disk_size, "same_id": r.sandbox_id == sandbox_id})
```

```text
SandboxInfo {'state': 'running', 'cpu': 2, 'memory_size': UNSET, 'disk_size': UNSET, 'same_id': True}
```


## `Sandbox.update`

**同步 · HTTP 204 · `SandboxInfo`**

```python
r = client.Sandbox.update(sandbox_id, team_id=team_id, timeout=500)
print(type(r).__name__, {"http": r.api_metadata.status_code, "sandbox_id": r.sandbox_id, "timeout": r.timeout})
```

```text
SandboxInfo {'http': 204, 'sandbox_id': UNSET, 'timeout': UNSET}
```


**异步 · HTTP 204 · `SandboxInfo`**

```python
r = await client.AsyncSandbox.update(sandbox_id, team_id=team_id, timeout=500)
print(type(r).__name__, {"http": r.api_metadata.status_code, "sandbox_id": r.sandbox_id, "timeout": r.timeout})
```

```text
SandboxInfo {'http': 204, 'sandbox_id': UNSET, 'timeout': UNSET}
```


**已连接实例上的同一方法**

**同步 · HTTP 204 · `SandboxInfo`**

```python
r = sb.update(timeout=410)
print(type(r).__name__, {"http": r.api_metadata.status_code, "sandbox_id": r.sandbox_id, "timeout": r.timeout})
```

```text
SandboxInfo {'http': 204, 'sandbox_id': UNSET, 'timeout': UNSET}
```


**异步 · HTTP 204 · `SandboxInfo`**

```python
r = await sb.update(timeout=410)
print(type(r).__name__, {"http": r.api_metadata.status_code, "sandbox_id": r.sandbox_id, "timeout": r.timeout})
```

```text
SandboxInfo {'http': 204, 'sandbox_id': UNSET, 'timeout': UNSET}
```


## `Sandbox.pause`

**同步 · HTTP 204 · `OperationSuccessResult`**

```python
r = client.Sandbox.pause(sandbox_id, team_id=team_id, request_timeout=110)
print(type(r).__name__, {"http": r.api_metadata.status_code, "code": r.code})
```

```text
OperationSuccessResult {'http': 204, 'code': UNSET}
```


**异步 · HTTP 204 · `OperationSuccessResult`**

```python
r = await client.AsyncSandbox.pause(sandbox_id, team_id=team_id, request_timeout=110)
print(type(r).__name__, {"http": r.api_metadata.status_code, "code": r.code})
```

```text
OperationSuccessResult {'http': 204, 'code': UNSET}
```


**已连接实例上的同一方法**

**同步 · HTTP 204 · `OperationSuccessResult`**

```python
r = sb.pause(request_timeout=110)
print(type(r).__name__, {"http": r.api_metadata.status_code, "code": r.code})
```

```text
OperationSuccessResult {'http': 204, 'code': UNSET}
```


**异步 · HTTP 204 · `OperationSuccessResult`**

```python
r = await sb.pause(request_timeout=110)
print(type(r).__name__, {"http": r.api_metadata.status_code, "code": r.code})
```

```text
OperationSuccessResult {'http': 204, 'code': UNSET}
```


## `Sandbox.connect`

**同步 · HTTP 200 · `Sandbox`**

```python
r = client.Sandbox.connect(sandbox_id, team_id=team_id, timeout=390, request_timeout=110)
print(type(r).__name__, type(r.result).__name__, {"http": r.result.api_metadata.status_code, "same_id": r.sandbox_id == sandbox_id})
```

```text
Sandbox SandboxConnectionResult {'http': 200, 'same_id': True}
```


**异步 · HTTP 200 · `AsyncSandbox`**

```python
r = await client.AsyncSandbox.connect(sandbox_id, team_id=team_id, timeout=390, request_timeout=110)
print(type(r).__name__, type(r.result).__name__, {"http": r.result.api_metadata.status_code, "same_id": r.sandbox_id == sandbox_id})
```

```text
AsyncSandbox SandboxConnectionResult {'http': 200, 'same_id': True}
```


**已连接实例上的同一方法**

**同步 · HTTP 200 · `Sandbox`**

```python
r = sb.connect(timeout=390, request_timeout=110)
print(type(r).__name__, type(r.result).__name__, {"http": r.result.api_metadata.status_code, "same_id": r.sandbox_id == sandbox_id})
```

```text
Sandbox SandboxConnectionResult {'http': 200, 'same_id': True}
```


**异步 · HTTP 200 · `AsyncSandbox`**

```python
r = await sb.connect(timeout=390, request_timeout=110)
print(type(r).__name__, type(r.result).__name__, {"http": r.result.api_metadata.status_code, "same_id": r.sandbox_id == sandbox_id})
```

```text
AsyncSandbox SandboxConnectionResult {'http': 200, 'same_id': True}
```


## `Sandbox.kill`

**同步 · HTTP 204 · `OperationSuccessResult`**

```python
r = client.Sandbox.kill(sandbox_id, team_id=team_id)
print(type(r).__name__, {"http": r.api_metadata.status_code, "code": r.code})
```

```text
OperationSuccessResult {'http': 204, 'code': UNSET}
```


**异步 · HTTP 204 · `OperationSuccessResult`**

```python
r = await client.AsyncSandbox.kill(sandbox_id, team_id=team_id)
print(type(r).__name__, {"http": r.api_metadata.status_code, "code": r.code})
```

```text
OperationSuccessResult {'http': 204, 'code': UNSET}
```


**已连接实例上的同一方法**

**同步 · HTTP 204 · `OperationSuccessResult`**

```python
r = sb.kill()
print(type(r).__name__, r.api_metadata.status_code, r.code)
```

```text
OperationSuccessResult 204 UNSET
```


**异步 · HTTP 204 · `OperationSuccessResult`**

```python
r = await sb.kill()
print(type(r).__name__, r.api_metadata.status_code, r.code)
```

```text
OperationSuccessResult 204 UNSET
```


## `Sandbox.allocate_l4_endpoint`

**同步 · 请求前拒绝**

```python
client.Sandbox.allocate_l4_endpoint(team_id='sdk-test-team', sandbox_id='sdk-no-sandbox', internal_port=8080)
```

```text
PreviewUnsupportedError: AllocateSandboxL4Endpoint is unavailable in preview: preview does not implement allocation through the L4 gateway extension.
```


**异步 · 请求前拒绝**

```python
await client.AsyncSandbox.allocate_l4_endpoint(team_id='sdk-test-team', sandbox_id='sdk-no-sandbox', internal_port=8080)
```

```text
PreviewUnsupportedError: AllocateSandboxL4Endpoint is unavailable in preview: preview does not implement allocation through the L4 gateway extension.
```


两个入口捕获到的 HTTP 发送、DNS 与连接事件均为 `[]`。

## `Template.create`

**同步 · 请求前拒绝**

```python
client.Template.create(team_id='sdk-test-team', name='reports', build_config={'image': 'python:3.12-slim'})
```

```text
PreviewUnsupportedError: CreateTemplate is unavailable in preview: preview does not translate template creation into a current POP write.
```


**异步 · 请求前拒绝**

```python
await client.AsyncTemplate.create(team_id='sdk-test-team', name='reports', build_config={'image': 'python:3.12-slim'})
```

```text
PreviewUnsupportedError: CreateTemplate is unavailable in preview: preview does not translate template creation into a current POP write.
```


两个入口捕获到的 HTTP 发送、DNS 与连接事件均为 `[]`。

## `Template.list`

**同步 · 请求前拒绝**

```python
client.Template.list(team_id='sdk-test-team', max_results=1).next_items()
```

```text
PreviewUnsupportedError: ListTemplates is unavailable in preview: preview does not translate current POP pages into the supported template view.
```


**异步 · 请求前拒绝**

```python
await client.AsyncTemplate.list(team_id='sdk-test-team', max_results=1).next_items()
```

```text
PreviewUnsupportedError: ListTemplates is unavailable in preview: preview does not translate current POP pages into the supported template view.
```


两个入口捕获到的 HTTP 发送、DNS 与连接事件均为 `[]`。两种分页器均在首次取页时报错。

## `Template.get_info`

**同步 · 请求前拒绝**

```python
client.Template.get_info(team_id='sdk-test-team', template_id='sdk-no-template')
```

```text
PreviewUnsupportedError: GetTemplate is unavailable in preview: preview does not translate current POP details into a template result.
```


**异步 · 请求前拒绝**

```python
await client.AsyncTemplate.get_info(team_id='sdk-test-team', template_id='sdk-no-template')
```

```text
PreviewUnsupportedError: GetTemplate is unavailable in preview: preview does not translate current POP details into a template result.
```


两个入口捕获到的 HTTP 发送、DNS 与连接事件均为 `[]`。

## `Template.update`

**同步 · 请求前拒绝**

```python
client.Template.update(team_id='sdk-test-team', template_id='sdk-no-template', qos='default')
```

```text
PreviewUnsupportedError: UpdateTemplate is unavailable in preview: preview does not translate template patches into current POP updates.
```


**异步 · 请求前拒绝**

```python
await client.AsyncTemplate.update(team_id='sdk-test-team', template_id='sdk-no-template', qos='default')
```

```text
PreviewUnsupportedError: UpdateTemplate is unavailable in preview: preview does not translate template patches into current POP updates.
```


两个入口捕获到的 HTTP 发送、DNS 与连接事件均为 `[]`。

## `Template.delete`

**同步 · 请求前拒绝**

```python
client.Template.delete(team_id='sdk-test-team', template_id='sdk-no-template')
```

```text
PreviewUnsupportedError: DeleteTemplate is unavailable in preview: preview does not implement deletion with the required template and reference checks.
```


**异步 · 请求前拒绝**

```python
await client.AsyncTemplate.delete(team_id='sdk-test-team', template_id='sdk-no-template')
```

```text
PreviewUnsupportedError: DeleteTemplate is unavailable in preview: preview does not implement deletion with the required template and reference checks.
```


两个入口捕获到的 HTTP 发送、DNS 与连接事件均为 `[]`。

## `Team.create`

**同步 · HTTP 200 · `TeamCreateResult`**

```python
r = client.Team.create(name='sdk-preview-ac507be092', description="SDK preview example")
print(type(r).__name__, {"name": r.team.name, "description": r.team.description, "status": r.team.status})
```

```text
TeamCreateResult {'name': 'sdk-preview-ac507be092', 'description': 'SDK preview example', 'status': 'active'}
```


**异步 · HTTP 200 · `TeamCreateResult`**

```python
r = await client.AsyncTeam.create(name='sdk-preview-c3a8c829e2', description="SDK preview example")
print(type(r).__name__, {"name": r.team.name, "description": r.team.description, "status": r.team.status})
```

```text
TeamCreateResult {'name': 'sdk-preview-c3a8c829e2', 'description': 'SDK preview example', 'status': 'active'}
```


## `Team.list`

**同步 · HTTP 200 · `CloudPaginator`**

```python
p = client.Team.list(name='sdk-preview-ac507be092', max_results=20)
rows = p.next_items()
print(type(p).__name__, type(p.last_result).__name__, [{"name": item.name, "status": item.status} for item in rows])
```

```text
CloudPaginator TeamPage [{'name': 'sdk-preview-ac507be092', 'status': 'active'}]
```


**异步 · HTTP 200 · `AsyncCloudPaginator`**

```python
p = client.AsyncTeam.list(name='sdk-preview-c3a8c829e2', max_results=20)
rows = await p.next_items()
print(type(p).__name__, type(p.last_result).__name__, [{"name": item.name, "status": item.status} for item in rows])
```

```text
AsyncCloudPaginator TeamPage [{'name': 'sdk-preview-c3a8c829e2', 'status': 'active'}]
```


## `Team.get_info`

**同步 · HTTP 200 · `TeamGetResult`**

```python
r = client.Team.get_info(team_id)
print(type(r).__name__, {"name": r.team.name, "description": r.team.description, "status": r.team.status})
```

```text
TeamGetResult {'name': 'sdk-preview-ac507be092', 'description': 'SDK preview example', 'status': 'active'}
```


**异步 · HTTP 200 · `TeamGetResult`**

```python
r = await client.AsyncTeam.get_info(team_id)
print(type(r).__name__, {"name": r.team.name, "description": r.team.description, "status": r.team.status})
```

```text
TeamGetResult {'name': 'sdk-preview-c3a8c829e2', 'description': 'SDK preview example', 'status': 'active'}
```


## `Team.update`

**同步 · HTTP 200 · `TeamUpdateResult`**

```python
r = client.Team.update(team_id, description="SDK preview renamed")
print(type(r).__name__, {"name": r.team.name, "description": r.team.description, "status": r.team.status})
```

```text
TeamUpdateResult {'name': 'sdk-preview-ac507be092', 'description': 'SDK preview renamed', 'status': 'active'}
```


**异步 · HTTP 200 · `TeamUpdateResult`**

```python
r = await client.AsyncTeam.update(team_id, description="SDK preview renamed")
print(type(r).__name__, {"name": r.team.name, "description": r.team.description, "status": r.team.status})
```

```text
TeamUpdateResult {'name': 'sdk-preview-c3a8c829e2', 'description': 'SDK preview renamed', 'status': 'active'}
```


## `Team.delete`

**同步 · HTTP 200 · `OperationSuccessResult`**

```python
r = client.Team.delete(team_id)
print(type(r).__name__, r.code, r.message)
```

```text
OperationSuccessResult 200 success
```


**异步 · HTTP 200 · `OperationSuccessResult`**

```python
r = await client.AsyncTeam.delete(team_id)
print(type(r).__name__, r.code, r.message)
```

```text
OperationSuccessResult 200 success
```


## `ApiKey.create`

**同步 · HTTP 200 · `ApiKeyCreateResult`**

```python
r = client.ApiKey.create(team_id=team_id, name="reports-reader")
print(type(r).__name__, {"name": r.api_key.name, "status": r.api_key.status})
```

```text
ApiKeyCreateResult {'name': 'reports-reader', 'status': 'active'}
```


**异步 · HTTP 200 · `ApiKeyCreateResult`**

```python
r = await client.AsyncApiKey.create(team_id=team_id, name="reports-reader")
print(type(r).__name__, {"name": r.api_key.name, "status": r.api_key.status})
```

```text
ApiKeyCreateResult {'name': 'reports-reader', 'status': 'active'}
```


## `ApiKey.list`

**同步 · HTTP 200 · `CloudPaginator`**

```python
p = client.ApiKey.list(team_id=team_id, max_results=100)
rows = p.next_items()
print(type(p).__name__, type(p.last_result).__name__, [{"name": item.name, "status": item.status} for item in rows])
```

```text
CloudPaginator ApiKeyPage [{'name': 'reports-reader', 'status': 'active'}]
```


**异步 · HTTP 200 · `AsyncCloudPaginator`**

```python
p = client.AsyncApiKey.list(team_id=team_id, max_results=100)
rows = await p.next_items()
print(type(p).__name__, type(p.last_result).__name__, [{"name": item.name, "status": item.status} for item in rows])
```

```text
AsyncCloudPaginator ApiKeyPage [{'name': 'reports-reader', 'status': 'active'}]
```


## `ApiKey.get_info`

**同步 · HTTP 200 · `ApiKeyGetResult`**

```python
r = client.ApiKey.get_info(api_key_id, team_id=team_id)
print(type(r).__name__, {"name": r.api_key.name, "status": r.api_key.status})
```

```text
ApiKeyGetResult {'name': 'reports-reader', 'status': 'active'}
```


**异步 · HTTP 200 · `ApiKeyGetResult`**

```python
r = await client.AsyncApiKey.get_info(api_key_id, team_id=team_id)
print(type(r).__name__, {"name": r.api_key.name, "status": r.api_key.status})
```

```text
ApiKeyGetResult {'name': 'reports-reader', 'status': 'active'}
```


## `ApiKey.update`

**同步 · HTTP 200 · `ApiKeyUpdateResult`**

```python
r = client.ApiKey.update(api_key_id, team_id=team_id, name='sdk-key-f3bfbba3b6004d-key-updated')
print(type(r).__name__, r.code, r.message)
```

```text
ApiKeyUpdateResult 200 success
```


**异步 · HTTP 200 · `ApiKeyUpdateResult`**

```python
r = await client.AsyncApiKey.update(api_key_id, team_id=team_id, name='sdk-key-8ef8f36508aa4e-key-updated')
print(type(r).__name__, r.code, r.message)
```

```text
ApiKeyUpdateResult 200 success
```


## `ApiKey.reset`

**同步 · HTTP 200 · `ApiKeyResetResult`**

```python
r = client.ApiKey.reset(api_key_id, team_id=team_id)
print(type(r).__name__, type(r.api_key).__name__, r.api_key.api_key_id == api_key_id, bool(r.api_key.api_key_value))
```

```text
ApiKeyResetResult ApiKeyInfo True True
```


**异步 · HTTP 200 · `ApiKeyResetResult`**

```python
r = await client.AsyncApiKey.reset(api_key_id, team_id=team_id)
print(type(r).__name__, type(r.api_key).__name__, r.api_key.api_key_id == api_key_id, bool(r.api_key.api_key_value))
```

```text
ApiKeyResetResult ApiKeyInfo True True
```


## `ApiKey.delete`

**同步 · HTTP 200 · `OperationSuccessResult`**

```python
r = client.ApiKey.delete(api_key_id, team_id=team_id)
print(type(r).__name__, r.code, r.message)
```

```text
OperationSuccessResult 200 success
```


**异步 · HTTP 200 · `OperationSuccessResult`**

```python
r = await client.AsyncApiKey.delete(api_key_id, team_id=team_id)
print(type(r).__name__, r.code, r.message)
```

```text
OperationSuccessResult 200 success
```


## `Quota.list`

**同步 · HTTP 200 · `CloudPaginator`**

```python
p = client.Quota.list(max_results=100)
while p.has_next:
    rows = p.next_items()
    if any(item.tag_value == team_id for item in rows):
        break
print(type(p).__name__, type(p.last_result).__name__, [(type(item).__name__, item.cpu, item.memory_size, item.instance_count) for item in rows if item.tag_value == team_id])
```

```text
CloudPaginator QuotaPage [('QuotaInfo', 0, 0, 0)]
```


**异步 · HTTP 200 · `AsyncCloudPaginator`**

```python
p = client.AsyncQuota.list(max_results=100)
while p.has_next:
    rows = await p.next_items()
    if any(item.tag_value == team_id for item in rows):
        break
print(type(p).__name__, type(p.last_result).__name__, [(type(item).__name__, item.cpu, item.memory_size, item.instance_count) for item in rows if item.tag_value == team_id])
```

```text
AsyncCloudPaginator QuotaPage [('QuotaInfo', 0, 0, 0)]
```


## `Quota.get_info`

**同步 · HTTP 200 · `QuotaGetResult`**

```python
r = client.Quota.get_info(team_id=team_id)
print(type(r).__name__, type(r.quota).__name__, (r.quota.cpu, r.quota.memory_size, r.quota.instance_count))
```

```text
QuotaGetResult QuotaInfo (0, 0, 0)
```


**异步 · HTTP 200 · `QuotaGetResult`**

```python
r = await client.AsyncQuota.get_info(team_id=team_id)
print(type(r).__name__, type(r.quota).__name__, (r.quota.cpu, r.quota.memory_size, r.quota.instance_count))
```

```text
QuotaGetResult QuotaInfo (0, 0, 0)
```


## `Quota.update`

**同步 · HTTP 200 · `QuotaUpdateResult`**

```python
r = client.Quota.update(team_id=team_id, cpu=0, memory_size=0, instance_count=0)
print(type(r).__name__, type(r.quota).__name__, (r.quota.cpu, r.quota.memory_size, r.quota.instance_count))
```

```text
QuotaUpdateResult QuotaInfo (0, 0, 0)
```


**异步 · HTTP 200 · `QuotaUpdateResult`**

```python
r = await client.AsyncQuota.update(team_id=team_id, cpu=0, memory_size=0, instance_count=0)
print(type(r).__name__, type(r.quota).__name__, (r.quota.cpu, r.quota.memory_size, r.quota.instance_count))
```

```text
QuotaUpdateResult QuotaInfo (0, 0, 0)
```


## `Quota.delete`

**同步 · HTTP 200 · `OperationSuccessResult`**

```python
r = client.Quota.delete(team_id=team_id)
print(type(r).__name__, r.code, r.message)
```

```text
OperationSuccessResult 200 success
```


**异步 · HTTP 200 · `OperationSuccessResult`**

```python
r = await client.AsyncQuota.delete(team_id=team_id)
print(type(r).__name__, r.code, r.message)
```

```text
OperationSuccessResult 200 success
```


## `Volume.create`

**同步 · HTTP 201 · `VolumeCreateResult`**

```python
result = client.Volume.create(name, team_id=team_id, oss_volume_config=config)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code, 'bucket_path': result.volume.oss_volume_config.bucket_path, 'read_only': result.volume.oss_volume_config.read_only})
```

```text
{'type': 'VolumeCreateResult', 'http': 201, 'bucket_path': '/input/', 'read_only': True}
```


**异步 · HTTP 201 · `VolumeCreateResult`**

```python
result = await client.AsyncVolume.create(name, team_id=team_id, oss_volume_config=config)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code, 'bucket_path': result.volume.oss_volume_config.bucket_path, 'read_only': result.volume.oss_volume_config.read_only})
```

```text
{'type': 'VolumeCreateResult', 'http': 201, 'bucket_path': '/input/', 'read_only': True}
```


## `Volume.list`

**同步 · HTTP 200 · `CloudPaginator`**

```python
pages = client.Volume.list(team_id=team_id, name=name, max_results=20)
items = []
while pages.has_next and not items:
    items.extend(row for row in pages.next_items() if row.team_id == team_id and row.name == name)
print(type(pages).__name__, type(pages.last_result).__name__, [{'type': type(row).__name__, 'bucket_path': row.oss_volume_config.bucket_path, 'read_only': row.oss_volume_config.read_only} for row in items])
```

```text
CloudPaginator VolumePage [{'type': 'VolumeInfo', 'bucket_path': '/input/', 'read_only': True}]
```


**异步 · HTTP 200 · `AsyncCloudPaginator`**

```python
pages = client.AsyncVolume.list(team_id=team_id, name=name, max_results=20)
items = []
while pages.has_next and not items:
    items.extend(row for row in await pages.next_items() if row.team_id == team_id and row.name == name)
print(type(pages).__name__, type(pages.last_result).__name__, [{'type': type(row).__name__, 'bucket_path': row.oss_volume_config.bucket_path, 'read_only': row.oss_volume_config.read_only} for row in items])
```

```text
AsyncCloudPaginator VolumePage [{'type': 'VolumeInfo', 'bucket_path': '/input/', 'read_only': True}]
```


## `Volume.get_info`

**同步 · HTTP 200 · `VolumeGetResult`**

```python
result = client.Volume.get_info(volume_id, team_id=team_id)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code, 'bucket_path': result.volume.oss_volume_config.bucket_path, 'read_only': result.volume.oss_volume_config.read_only})
```

```text
{'type': 'VolumeGetResult', 'http': 200, 'bucket_path': '/input/', 'read_only': True}
```


**异步 · HTTP 200 · `VolumeGetResult`**

```python
result = await client.AsyncVolume.get_info(volume_id, team_id=team_id)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code, 'bucket_path': result.volume.oss_volume_config.bucket_path, 'read_only': result.volume.oss_volume_config.read_only})
```

```text
{'type': 'VolumeGetResult', 'http': 200, 'bucket_path': '/input/', 'read_only': True}
```


## `Volume.update`

**同步 · HTTP 200 · `VolumeUpdateResult`**

```python
result = client.Volume.update(volume_id, team_id=team_id, oss_volume_config={**config, "bucket_path": "/output/"})
print({'type': type(result).__name__, 'http': result.api_metadata.status_code, 'bucket_path': result.volume.oss_volume_config.bucket_path, 'read_only': result.volume.oss_volume_config.read_only})
```

```text
{'type': 'VolumeUpdateResult', 'http': 200, 'bucket_path': '/output/', 'read_only': True}
```


**异步 · HTTP 200 · `VolumeUpdateResult`**

```python
result = await client.AsyncVolume.update(volume_id, team_id=team_id, oss_volume_config={**config, "bucket_path": "/output/"})
print({'type': type(result).__name__, 'http': result.api_metadata.status_code, 'bucket_path': result.volume.oss_volume_config.bucket_path, 'read_only': result.volume.oss_volume_config.read_only})
```

```text
{'type': 'VolumeUpdateResult', 'http': 200, 'bucket_path': '/output/', 'read_only': True}
```


## `Volume.delete`

**同步 · HTTP 200 · `OperationSuccessResult`**

```python
result = client.Volume.delete(volume_id, team_id=team_id)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code})
```

```text
{'type': 'OperationSuccessResult', 'http': 200}
```


**异步 · HTTP 200 · `OperationSuccessResult`**

```python
result = await client.AsyncVolume.delete(volume_id, team_id=team_id)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code})
```

```text
{'type': 'OperationSuccessResult', 'http': 200}
```


## `Snapshot.create`

**同步 · HTTP 201 · `SnapshotCreateResult`**

```python
result = client.Snapshot.create(team_id=team_id, sandbox_id=sandbox_id, name=marker, request_timeout=90)
print(type(result).__name__, type(result.snapshot).__name__, {"same_source": result.snapshot.source_sandbox_id == sandbox_id, "same_name": result.snapshot.name == marker, "status": result.snapshot.status})
```

```text
SnapshotCreateResult SnapshotInfo {'same_source': True, 'same_name': True, 'status': 'Available'}
```


**异步 · HTTP 201 · `SnapshotCreateResult`**

```python
result = await client.AsyncSnapshot.create(team_id=team_id, sandbox_id=sandbox_id, name=marker, request_timeout=90)
print(type(result).__name__, type(result.snapshot).__name__, {"same_source": result.snapshot.source_sandbox_id == sandbox_id, "same_name": result.snapshot.name == marker, "status": result.snapshot.status})
```

```text
SnapshotCreateResult SnapshotInfo {'same_source': True, 'same_name': True, 'status': 'Available'}
```


## `Snapshot.list`

**同步 · HTTP 200 · `CloudPaginator`**

```python
pages = client.Snapshot.list(team_id=team_id, sandbox_id=sandbox_id, name=marker, max_results=50)
items = []
while pages.has_next and not items:
    items.extend(row for row in pages.next_items() if row.team_id == team_id and row.snapshot_id == snapshot_id and row.source_sandbox_id == sandbox_id and row.name == marker)
print(type(pages).__name__, type(pages.last_result).__name__, [{'type': type(row).__name__, 'same_source': row.source_sandbox_id == sandbox_id, 'status': row.status} for row in items])
```

```text
CloudPaginator SnapshotPage [{'type': 'SnapshotInfo', 'same_source': True, 'status': 'Available'}]
```


**异步 · HTTP 200 · `AsyncCloudPaginator`**

```python
pages = client.AsyncSnapshot.list(team_id=team_id, sandbox_id=sandbox_id, name=marker, max_results=50)
items = []
while pages.has_next and not items:
    items.extend(row for row in await pages.next_items() if row.team_id == team_id and row.snapshot_id == snapshot_id and row.source_sandbox_id == sandbox_id and row.name == marker)
print(type(pages).__name__, type(pages.last_result).__name__, [{'type': type(row).__name__, 'same_source': row.source_sandbox_id == sandbox_id, 'status': row.status} for row in items])
```

```text
AsyncCloudPaginator SnapshotPage [{'type': 'SnapshotInfo', 'same_source': True, 'status': 'Available'}]
```


## `Snapshot.get_info`

**同步 · HTTP 200 · `SnapshotGetResult`**

```python
result = client.Snapshot.get_info(snapshot_id=snapshot_id, team_id=team_id)
print(type(result).__name__, type(result.snapshot).__name__, {"same_source": result.snapshot.source_sandbox_id == sandbox_id, "same_name": result.snapshot.name == marker, "status": result.snapshot.status})
```

```text
SnapshotGetResult SnapshotInfo {'same_source': True, 'same_name': True, 'status': 'Available'}
```


**异步 · HTTP 200 · `SnapshotGetResult`**

```python
result = await client.AsyncSnapshot.get_info(snapshot_id=snapshot_id, team_id=team_id)
print(type(result).__name__, type(result.snapshot).__name__, {"same_source": result.snapshot.source_sandbox_id == sandbox_id, "same_name": result.snapshot.name == marker, "status": result.snapshot.status})
```

```text
SnapshotGetResult SnapshotInfo {'same_source': True, 'same_name': True, 'status': 'Available'}
```


## `Snapshot.delete`

**同步 · HTTP 200 · `OperationSuccessResult`**

```python
result = client.Snapshot.delete(snapshot_id=snapshot_id, team_id=team_id)
print(type(result).__name__, {"http": result.api_metadata.status_code, "code": result.code})
```

```text
OperationSuccessResult {'http': 200, 'code': '200'}
```


**异步 · HTTP 200 · `OperationSuccessResult`**

```python
result = await client.AsyncSnapshot.delete(snapshot_id=snapshot_id, team_id=team_id)
print(type(result).__name__, {"http": result.api_metadata.status_code, "code": result.code})
```

```text
OperationSuccessResult {'http': 200, 'code': '200'}
```


## `TemplateCache.create`

**同步 · HTTP 200 · `TemplateCacheCreateResult`**

```python
result = client.TemplateCache.create(team_id=team_id, template_id=template_id)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code, 'status': result.template_cache.status, 'progress': result.template_cache.progress})
```

```text
{'type': 'TemplateCacheCreateResult', 'http': 200, 'status': 'creating', 'progress': 0}
```


**异步 · HTTP 200 · `TemplateCacheCreateResult`**

```python
result = await client.AsyncTemplateCache.create(team_id=team_id, template_id=template_id)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code, 'status': result.template_cache.status, 'progress': result.template_cache.progress})
```

```text
{'type': 'TemplateCacheCreateResult', 'http': 200, 'status': 'creating', 'progress': 0}
```


## `TemplateCache.list`

**同步 · HTTP 200 · `CloudPaginator`**

```python
pages = client.TemplateCache.list(team_id=team_id, template_id=template_id)
items = []
while pages.has_next and not items:
    items.extend(row for row in pages.next_items() if row.team_id == team_id and row.template_id == template_id)
print(type(pages).__name__, type(pages.last_result).__name__, [{'type': type(row).__name__, 'status': row.status, 'progress': row.progress} for row in items])
```

```text
CloudPaginator TemplateCachePage [{'type': 'TemplateCacheInfo', 'status': 'ready', 'progress': 100}]
```


**异步 · HTTP 200 · `AsyncCloudPaginator`**

```python
pages = client.AsyncTemplateCache.list(team_id=team_id, template_id=template_id)
items = []
while pages.has_next and not items:
    items.extend(row for row in await pages.next_items() if row.team_id == team_id and row.template_id == template_id)
print(type(pages).__name__, type(pages.last_result).__name__, [{'type': type(row).__name__, 'status': row.status, 'progress': row.progress} for row in items])
```

```text
AsyncCloudPaginator TemplateCachePage [{'type': 'TemplateCacheInfo', 'status': 'ready', 'progress': 100}]
```


## `TemplateCache.get_info`

**同步 · HTTP 200 · `TemplateCacheGetResult`**

```python
result = client.TemplateCache.get_info(team_id=team_id, template_id=template_id)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code, 'status': result.template_cache.status, 'progress': result.template_cache.progress})
```

```text
{'type': 'TemplateCacheGetResult', 'http': 200, 'status': 'ready', 'progress': 100}
```


**异步 · HTTP 200 · `TemplateCacheGetResult`**

```python
result = await client.AsyncTemplateCache.get_info(team_id=team_id, template_id=template_id)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code, 'status': result.template_cache.status, 'progress': result.template_cache.progress})
```

```text
{'type': 'TemplateCacheGetResult', 'http': 200, 'status': 'ready', 'progress': 100}
```


## `TemplateCache.delete`

**同步 · HTTP 200 · `OperationSuccessResult`**

```python
result = client.TemplateCache.delete(team_id=team_id, template_id=template_id)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code})
```

```text
{'type': 'OperationSuccessResult', 'http': 200}
```


**异步 · HTTP 200 · `OperationSuccessResult`**

```python
result = await client.AsyncTemplateCache.delete(team_id=team_id, template_id=template_id)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code})
```

```text
{'type': 'OperationSuccessResult', 'http': 200}
```


## `WarmPool.create`

**同步 · HTTP 200 · `WarmPoolCreateResult`**

```python
result = client.WarmPool.create(team_id=team_id, template_id=template_id, capacity_policy={"min_ready_sandboxes": 0})
print({'type': type(result).__name__, 'http': result.api_metadata.status_code, 'min_ready_sandboxes': result.warm_pool.capacity_policy.min_ready_sandboxes, 'ready': result.warm_pool.ready})
```

```text
{'type': 'WarmPoolCreateResult', 'http': 200, 'min_ready_sandboxes': 0, 'ready': UNSET}
```


**异步 · HTTP 200 · `WarmPoolCreateResult`**

```python
result = await client.AsyncWarmPool.create(team_id=team_id, template_id=template_id, capacity_policy={"min_ready_sandboxes": 0})
print({'type': type(result).__name__, 'http': result.api_metadata.status_code, 'min_ready_sandboxes': result.warm_pool.capacity_policy.min_ready_sandboxes, 'ready': result.warm_pool.ready})
```

```text
{'type': 'WarmPoolCreateResult', 'http': 200, 'min_ready_sandboxes': 0, 'ready': UNSET}
```


## `WarmPool.list`

**同步 · HTTP 200 · `CloudPaginator`**

```python
pages = client.WarmPool.list(team_id=team_id)
items = []
while pages.has_next and not items:
    items.extend(row for row in pages.next_items() if row.team_id == team_id and row.template_id == template_id)
print(type(pages).__name__, type(pages.last_result).__name__, [{'type': type(row).__name__, 'min_ready_sandboxes': row.capacity_policy.min_ready_sandboxes, 'deleting': row.deleting} for row in items])
```

```text
CloudPaginator WarmPoolPage [{'type': 'WarmPoolConfigInfo', 'min_ready_sandboxes': 0, 'deleting': False}]
```


**异步 · HTTP 200 · `AsyncCloudPaginator`**

```python
pages = client.AsyncWarmPool.list(team_id=team_id)
items = []
while pages.has_next and not items:
    items.extend(row for row in await pages.next_items() if row.team_id == team_id and row.template_id == template_id)
print(type(pages).__name__, type(pages.last_result).__name__, [{'type': type(row).__name__, 'min_ready_sandboxes': row.capacity_policy.min_ready_sandboxes, 'deleting': row.deleting} for row in items])
```

```text
AsyncCloudPaginator WarmPoolPage [{'type': 'WarmPoolConfigInfo', 'min_ready_sandboxes': 0, 'deleting': False}]
```


## `WarmPool.get_info`

**同步 · HTTP 200 · `WarmPoolGetResult`**

```python
result = client.WarmPool.get_info(team_id=team_id, template_id=template_id)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code, 'min_ready_sandboxes': result.warm_pool.capacity_policy.min_ready_sandboxes, 'ready': result.warm_pool.ready})
```

```text
{'type': 'WarmPoolGetResult', 'http': 200, 'min_ready_sandboxes': 1, 'ready': 1}
```


**异步 · HTTP 200 · `WarmPoolGetResult`**

```python
result = await client.AsyncWarmPool.get_info(team_id=team_id, template_id=template_id)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code, 'min_ready_sandboxes': result.warm_pool.capacity_policy.min_ready_sandboxes, 'ready': result.warm_pool.ready})
```

```text
{'type': 'WarmPoolGetResult', 'http': 200, 'min_ready_sandboxes': 1, 'ready': 1}
```


## `WarmPool.update`

**同步 · HTTP 200 · `WarmPoolUpdateResult`**

```python
result = client.WarmPool.update(team_id=team_id, template_id=template_id, capacity_policy={"min_ready_sandboxes": 1})
print({'type': type(result).__name__, 'http': result.api_metadata.status_code, 'min_ready_sandboxes': result.warm_pool.capacity_policy.min_ready_sandboxes, 'ready': result.warm_pool.ready})
```

```text
{'type': 'WarmPoolUpdateResult', 'http': 200, 'min_ready_sandboxes': 1, 'ready': UNSET}
```


**异步 · HTTP 200 · `WarmPoolUpdateResult`**

```python
result = await client.AsyncWarmPool.update(team_id=team_id, template_id=template_id, capacity_policy={"min_ready_sandboxes": 1})
print({'type': type(result).__name__, 'http': result.api_metadata.status_code, 'min_ready_sandboxes': result.warm_pool.capacity_policy.min_ready_sandboxes, 'ready': result.warm_pool.ready})
```

```text
{'type': 'WarmPoolUpdateResult', 'http': 200, 'min_ready_sandboxes': 1, 'ready': UNSET}
```


## `WarmPool.delete`

**同步 · HTTP 202 · `OperationSuccessResult`**

```python
result = client.WarmPool.delete(team_id=team_id, template_id=template_id)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code})
```

```text
{'type': 'OperationSuccessResult', 'http': 202}
```


**异步 · HTTP 202 · `OperationSuccessResult`**

```python
result = await client.AsyncWarmPool.delete(team_id=team_id, template_id=template_id)
print({'type': type(result).__name__, 'http': result.api_metadata.status_code})
```

```text
{'type': 'OperationSuccessResult', 'http': 202}
```
