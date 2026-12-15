# 0.0.1-preview 方法手册与返回示例

本手册适用于 Git 标签 `v0.0.1-preview`，安装后的 Python 包版本为 `0.0.1rc0`。每个示例展示调用和应用可读取的结果。尖括号隐去了资源名称、ID、凭据或内存地址。命令、文件和终端使用 E2B Python 2.51.0。

[SDK 使用指南](README.md) · [配置客户端](client-options.md) · [在实例内使用 Git](git.md)

## 按任务查找方法

### 管理云资源

| 任务 | 方法与示例 |
| --- | --- |
| [创建、连接和释放沙箱](sandbox.md) | <a id="sandbox"></a>[Sandbox](sandbox.md#sandbox) · <a id="sandboxcreate"></a><a id="控制返回对象"></a><a id="preview-control-metadata"></a><a id="preview-control-sandbox-network"></a><a id="preview-control-sandbox-connection"></a>[Sandbox.create](sandbox.md#sandboxcreate) · <a id="sandboxlist"></a><a id="preview-control-pages"></a><a id="return-paginator"></a><a id="preview-control-page-sandbox"></a>[Sandbox.list](sandbox.md#sandboxlist) · <a id="sandboxget_info"></a><a id="sandbox-详情与分页结果"></a><a id="preview-control-sandbox-info"></a>[Sandbox.get_info](sandbox.md#sandboxget_info) · <a id="sandboxupdate"></a><a id="preview-control-sandbox-update"></a>[Sandbox.update](sandbox.md#sandboxupdate) |
|  | <a id="sandboxappend_mounts"></a>[Sandbox.append_mounts](sandbox.md#sandboxappend_mounts) · <a id="sandboxpause"></a><a id="preview-control-ack"></a>[Sandbox.pause](sandbox.md#sandboxpause) · <a id="sandboxconnect"></a>[Sandbox.connect](sandbox.md#sandboxconnect) · <a id="sandboxkill"></a>[Sandbox.kill](sandbox.md#sandboxkill) · <a id="sandboxallocate_l4_endpoint"></a><a id="preview-control-l4"></a>[Sandbox.allocate_l4_endpoint](sandbox.md#sandboxallocate_l4_endpoint) |
|  | <a id="sandbox-数据方法"></a>[实例健康和访问地址](sandbox.md#sandbox-数据方法) · <a id="参数和返回对象"></a>[参数和返回对象](sandbox.md#参数和返回对象) · <a id="sb-is_running"></a><a id="sbis_running"></a>[sb.is_running](sandbox.md#sbis_running) · <a id="sb-download_url"></a><a id="sbdownload_url"></a>[sb.download_url](sandbox.md#sbdownload_url) · <a id="sb-upload_url"></a><a id="sbupload_url"></a>[sb.upload_url](sandbox.md#sbupload_url) |
|  | <a id="sb-get_host"></a><a id="sbget_host"></a>[sb.get_host](sandbox.md#sbget_host) · <a id="已有实例的连接信息"></a>[已有实例的连接信息](sandbox.md#已有实例的连接信息) · <a id="currentsandboxconnection-from_response"></a>[绑定已有实例](sandbox.md#currentsandboxconnection-from_response) · <a id="mcp-网关实例指标和本地辅助方法"></a>[实例指标与 MCP 网关](sandbox.md#实例指标与-mcp-网关) · <a id="sbget_mcp_url"></a>[sb.get_mcp_url](sandbox.md#sbget_mcp_url) |
|  | <a id="sbget_mcp_token"></a>[sb.get_mcp_token](sandbox.md#sbget_mcp_token) · <a id="sbget_metrics"></a>[sb.get_metrics](sandbox.md#sbget_metrics) · <a id="secretfill--secretiam_token"></a>[Secret.fill / Secret.iam_token](sandbox.md#secretfill--secretiam_token) |
| [创建、构建和管理模板](template.md) | <a id="template"></a>[Template](template.md#template) · <a id="templatelist_available"></a>[Template.list_available](template.md#templatelist_available) · <a id="templateexists"></a>[Template.exists](template.md#templateexists) · <a id="templatealias_exists"></a>[Template.alias_exists](template.md#templatealias_exists) · <a id="templateget_tags"></a>[Template.get_tags](template.md#templateget_tags) |
|  | <a id="templateget_build_status"></a>[Template.get_build_status](template.md#templateget_build_status) · <a id="templateassign_tags"></a>[Template.assign_tags](template.md#templateassign_tags) · <a id="templateremove_tags"></a>[Template.remove_tags](template.md#templateremove_tags) · <a id="templatebuild"></a>[Template.build](template.md#templatebuild) · <a id="templatebuild_in_background"></a>[Template.build_in_background](template.md#templatebuild_in_background) |
|  | <a id="templatecreate"></a>[Template.create](template.md#templatecreate) · <a id="templatelist"></a><a id="preview-control-page-template"></a>[Template.list](template.md#templatelist) · <a id="templateget_info"></a><a id="preview-control-template"></a><a id="preview-control-template-config"></a>[Template.get_info](template.md#templateget_info) · <a id="templateupdate"></a>[Template.update](template.md#templateupdate) · <a id="templatedelete"></a>[Template.delete](template.md#templatedelete) |
|  | <a id="模板构建配方"></a>[用代码定义模板构建步骤](template.md#模板构建配方) · <a id="镜像构建步骤与配方导出"></a>[基础镜像、构建步骤与配置导出](template.md#镜像构建步骤与配方导出) · <a id="template-from_image"></a><a id="templatefrom_image"></a>[Template.from_image](template.md#templatefrom_image) · <a id="templaterecipe-run_cmd"></a><a id="templatereciperun_cmd"></a>[TemplateRecipe.run_cmd](template.md#templatereciperun_cmd) · <a id="templaterecipe-set_user"></a><a id="templaterecipeset_user"></a>[TemplateRecipe.set_user](template.md#templaterecipeset_user) |
|  | <a id="templaterecipe-set_workdir"></a><a id="templaterecipeset_workdir"></a>[TemplateRecipe.set_workdir](template.md#templaterecipeset_workdir) · <a id="templaterecipe-set_envs"></a><a id="templaterecipeset_envs"></a>[TemplateRecipe.set_envs](template.md#templaterecipeset_envs) · <a id="templaterecipe-set_start_cmd"></a><a id="templaterecipeset_start_cmd"></a>[TemplateRecipe.set_start_cmd](template.md#templaterecipeset_start_cmd) · <a id="templaterecipe-set_ready_cmd"></a><a id="templaterecipeset_ready_cmd"></a>[TemplateRecipe.set_ready_cmd](template.md#templaterecipeset_ready_cmd) |
| [查询和管理团队](team.md) | <a id="team"></a>[Team](team.md#team) · <a id="teamcreate"></a><a id="preview-control-team"></a>[Team.create](team.md#teamcreate) · <a id="teamlist"></a><a id="preview-control-page-team"></a>[Team.list](team.md#teamlist) · <a id="teamget_info"></a>[Team.get_info](team.md#teamget_info) · <a id="teamupdate"></a>[Team.update](team.md#teamupdate) |
|  | <a id="teamdelete"></a>[Team.delete](team.md#teamdelete) |
| [管理 Team API Key](api-key.md) | <a id="apikey"></a>[ApiKey](api-key.md#apikey) · <a id="apikeycreate"></a><a id="preview-control-apikey"></a>[ApiKey.create](api-key.md#apikeycreate) · <a id="apikeylist"></a><a id="preview-control-page-apikey"></a>[ApiKey.list](api-key.md#apikeylist) · <a id="apikeyget_info"></a>[ApiKey.get_info](api-key.md#apikeyget_info) · <a id="apikeyupdate"></a>[ApiKey.update](api-key.md#apikeyupdate) |
|  | <a id="apikeyreset"></a>[ApiKey.reset](api-key.md#apikeyreset) · <a id="apikeydelete"></a>[ApiKey.delete](api-key.md#apikeydelete) |
| [查看和调整团队配额](quota.md) | <a id="quota"></a>[Quota](quota.md#quota) · <a id="quotalist"></a><a id="preview-control-page-quota"></a>[Quota.list](quota.md#quotalist) · <a id="quotaget_info"></a><a id="preview-control-quota"></a>[Quota.get_info](quota.md#quotaget_info) · <a id="quotaupdate"></a>[Quota.update](quota.md#quotaupdate) · <a id="quotadelete"></a>[Quota.delete](quota.md#quotadelete) |
| [创建和管理存储卷](volume.md) | <a id="volume"></a>[Volume](volume.md#volume) · <a id="volumelist_available"></a>[Volume.list_available](volume.md#volumelist_available) · <a id="volumecreate"></a><a id="preview-control-volume"></a>[Volume.create](volume.md#volumecreate) · <a id="volumelist"></a><a id="preview-control-page-volume"></a>[Volume.list](volume.md#volumelist) · <a id="volumeget_info"></a>[Volume.get_info](volume.md#volumeget_info) |
|  | <a id="volumeupdate"></a>[Volume.update](volume.md#volumeupdate) · <a id="volumedelete"></a>[Volume.delete](volume.md#volumedelete) |
| [保存快照和恢复实例](snapshot.md) | <a id="snapshot"></a>[Snapshot](snapshot.md#snapshot) · <a id="snapshotcreate"></a><a id="preview-control-snapshot"></a>[Snapshot.create](snapshot.md#snapshotcreate) · <a id="snapshotlist"></a><a id="preview-control-page-snapshot"></a>[Snapshot.list](snapshot.md#snapshotlist) · <a id="snapshotget_info"></a>[Snapshot.get_info](snapshot.md#snapshotget_info) · <a id="snapshotdelete"></a>[Snapshot.delete](snapshot.md#snapshotdelete) |
| [绑定和管理自定义域名](custom-domain.md) | <a id="customdomain"></a>[CustomDomain](custom-domain.md#customdomain) · <a id="customdomaincreate"></a>[CustomDomain.create](custom-domain.md#customdomaincreate) · <a id="customdomainlist"></a>[CustomDomain.list](custom-domain.md#customdomainlist) · <a id="customdomainget_info"></a>[CustomDomain.get_info](custom-domain.md#customdomainget_info) · <a id="customdomainupdate"></a>[CustomDomain.update](custom-domain.md#customdomainupdate) |
|  | <a id="customdomaindelete"></a>[CustomDomain.delete](custom-domain.md#customdomaindelete) |
| [变更团队所属的资源组](resource-group.md) | <a id="resourcegroup"></a>[ResourceGroup](resource-group.md#resourcegroup) · <a id="resourcegroupchange"></a>[ResourceGroup.change](resource-group.md#resourcegroupchange) |
| [查询云监控指标](metrics.md) | <a id="metrics"></a>[Metrics](metrics.md#metrics) · <a id="metricsget_info"></a>[Metrics.get_info](metrics.md#metricsget_info) |
| [查询团队资源用量](resource-usage.md) | <a id="resourceusage"></a>[ResourceUsage](resource-usage.md#resourceusage) · <a id="resourceusageget_info"></a>[ResourceUsage.get_info](resource-usage.md#resourceusageget_info) |

### 在实例中执行任务

| 任务 | 方法与示例 |
| --- | --- |
| [运行命令和管理后台进程](commands.md) | <a id="sb-commands-list"></a><a id="sbcommandslist"></a><a id="进程文件和分页的返回值"></a><a id="return-process-info"></a>[sb.commands.list](commands.md#sbcommandslist) · <a id="sb-commands-kill"></a><a id="sbcommandskill"></a>[sb.commands.kill](commands.md#sbcommandskill) · <a id="sb-commands-send_stdin"></a><a id="sbcommandssend_stdin"></a>[sb.commands.send_stdin](commands.md#sbcommandssend_stdin) · <a id="sb-commands-close_stdin"></a><a id="sbcommandsclose_stdin"></a>[sb.commands.close_stdin](commands.md#sbcommandsclose_stdin) · <a id="sb-commands-run"></a><a id="sbcommandsrun"></a><a id="return-command-result"></a><a id="return-command-handle"></a>[sb.commands.run](commands.md#sbcommandsrun) |
|  | <a id="sb-commands-connect"></a><a id="sbcommandsconnect"></a>[sb.commands.connect](commands.md#sbcommandsconnect) · <a id="命令句柄"></a>[命令句柄](commands.md#命令句柄) · <a id="commandhandle-disconnect"></a><a id="commandhandledisconnect"></a>[CommandHandle.disconnect](commands.md#commandhandledisconnect) · <a id="commandhandle-wait"></a><a id="commandhandlewait"></a>[CommandHandle.wait](commands.md#commandhandlewait) · <a id="commandhandle-kill"></a><a id="commandhandlekill"></a>[CommandHandle.kill](commands.md#commandhandlekill) |
|  | <a id="commandhandle-send_stdin"></a><a id="commandhandlesend_stdin"></a>[CommandHandle.send_stdin](commands.md#commandhandlesend_stdin) · <a id="commandhandle-close_stdin"></a><a id="commandhandleclose_stdin"></a>[CommandHandle.close_stdin](commands.md#commandhandleclose_stdin) |
| [打开和操作交互终端](pty.md) | <a id="sb-pty-kill"></a><a id="sbptykill"></a>[sb.pty.kill](pty.md#sbptykill) · <a id="sb-pty-send_stdin"></a><a id="sbptysend_stdin"></a>[sb.pty.send_stdin](pty.md#sbptysend_stdin) · <a id="sb-pty-create"></a><a id="sbptycreate"></a>[sb.pty.create](pty.md#sbptycreate) · <a id="sb-pty-connect"></a><a id="sbptyconnect"></a>[sb.pty.connect](pty.md#sbptyconnect) · <a id="sb-pty-resize"></a><a id="sbptyresize"></a>[sb.pty.resize](pty.md#sbptyresize) |
| [读写文件和监听目录](files.md) | <a id="sb-files-read"></a><a id="sbfilesread"></a><a id="return-file-stream"></a>[sb.files.read](files.md#sbfilesread) · <a id="sb-files-write"></a><a id="sbfileswrite"></a><a id="return-file-info"></a>[sb.files.write](files.md#sbfileswrite) · <a id="sb-files-write_files"></a><a id="sbfileswrite_files"></a>[sb.files.write_files](files.md#sbfileswrite_files) · <a id="sb-files-list"></a><a id="sbfileslist"></a>[sb.files.list](files.md#sbfileslist) · <a id="sb-files-exists"></a><a id="sbfilesexists"></a>[sb.files.exists](files.md#sbfilesexists) |
|  | <a id="sb-files-get_info"></a><a id="sbfilesget_info"></a>[sb.files.get_info](files.md#sbfilesget_info) · <a id="sb-files-remove"></a><a id="sbfilesremove"></a>[sb.files.remove](files.md#sbfilesremove) · <a id="sb-files-rename"></a><a id="sbfilesrename"></a>[sb.files.rename](files.md#sbfilesrename) · <a id="sb-files-make_dir"></a><a id="sbfilesmake_dir"></a>[sb.files.make_dir](files.md#sbfilesmake_dir) · <a id="sb-files-watch_dir"></a><a id="sbfileswatch_dir"></a><a id="return-filesystem-event"></a>[sb.files.watch_dir](files.md#sbfileswatch_dir) |
|  | <a id="数据对象分页与本地辅助方法"></a>[文件、监听与本地输入](files.md#句柄和本地方法) · <a id="目录监听句柄"></a>[目录监听句柄](files.md#目录监听句柄) · <a id="watchhandle-stop"></a><a id="watchhandlestop"></a>[WatchHandle.stop](files.md#watchhandlestop) · <a id="watchhandle-get_new_events"></a><a id="watchhandleget_new_events"></a>[WatchHandle.get_new_events](files.md#watchhandleget_new_events) · <a id="文件读取流"></a>[文件读取流](files.md#文件读取流) |
|  | <a id="filestreamreader-close"></a><a id="filestreamreaderclose"></a>[FileStreamReader.close](files.md#filestreamreaderclose) · <a id="asyncfilestreamreader-aclose"></a><a id="asyncfilestreamreaderaclose"></a>[AsyncFileStreamReader.aclose](files.md#asyncfilestreamreaderaclose) · <a id="上传回执"></a>[上传回执](files.md#上传回执) · <a id="writeinfo-from_dict"></a><a id="writeinfofrom_dict"></a>[WriteInfo.from_dict](files.md#writeinfofrom_dict) · <a id="从本地路径或-base64-取得内容"></a>[从本地路径或 Base64 取得内容](files.md#从本地路径或-base64-取得内容) |
|  | <a id="filecontent-from_path"></a><a id="filecontentfrom_path"></a>[FileContent.from_path](files.md#filecontentfrom_path) · <a id="filecontent-from_base64"></a><a id="filecontentfrom_base64"></a>[FileContent.from_base64](files.md#filecontentfrom_base64) · <a id="filecontent-open"></a><a id="filecontentopen"></a>[FileContent.open](files.md#filecontentopen) · <a id="文件详情与就绪命令"></a>[文件详情与就绪命令](files.md#文件详情与就绪命令) |

### 处理返回对象和本地输入

| 任务 | 方法与示例 |
| --- | --- |
| [读取列表结果和续页](pagination.md) | <a id="分页续读"></a>[分页续读](pagination.md#分页续读) · <a id="cloudpaginator-next_items"></a><a id="cloudpaginatornext_items"></a>[CloudPaginator.next_items](pagination.md#cloudpaginatornext_items) |

## 控制参数与错误

Python 参数和配置字典使用小写加下划线。创建 Team 使用 `name`，按模板 ID 创建 Sandbox 使用 `template_id`，每页条数使用 `max_results`。用户自定义的环境变量、请求头和元数据键保留原样。各项方法的可用参数见[资源目录](README.md)。

参数表标明每个入参是否必填。只有类型中包含 `None` 的参数才接受显式 `None`。

资源方法用 `request_timeout` 设置单次请求的超时（秒）。默认连接超时为 5 秒，读、写和等待可用连接各为 10 秒。传正数可把各项设为同一时限，传 `0` 可关闭这些超时。一次 SDK 调用可能包含多个请求，实际等待时间可能更长。可在单次调用中覆盖 `request_timeout` 和 `api_headers`。[实例内命令和文件的超时](data.md)

调用失败时，可从 `CloudApiError` 读取 `code`、`request_id`、`status_code` 和响应头。只读查询遇到 `Retry-After` 时可按提示稍后重试。SDK 不会自动重试写操作。

创建卷或快照超时，或没有拿到 ID 时，先按唯一的卷名，或按源实例和快照名查询。查到已创建的资源即可继续使用，避免重复创建。

## 如何调用资源方法

同一方法可在 `client` 或 `client.with_options(...)` 上调用。例如 `client.with_options(request_timeout=5, retries=0).Template.list(team_id=team_id)` 返回沿用这些设置的分页器。已连接实例也支持 `sb.with_options(...)`。[设置客户端默认值和单次覆盖](client-options.md#设置客户端默认值和单次覆盖)

```python
from agent_sandbox_sdk import AgentSandbox, CloudApiError, PreviewUnsupportedError, UNSET

client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com")
```

创建和连接实例使用所属 Team 的 API Key。你可以直接配置已有 Key，也可以让获授权的 RAM 身份查询该 Team 唯一有效且能读到完整值的 Key。管理 Team、创建云模板等操作使用 RAM 凭据签名。按模板筛选实例、用 Team Key 提交构建时，请查看对应方法的权限要求。[各操作需要的凭据与权限](configuration.md)

将 `team_id`、`sandbox_id`、`template_id` 换成自己的资源 ID。`team_name`、`template_name`、`snapshot_name` 分别填写团队、模板和快照的名称。`image` 填写该地域能拉取的镜像地址。写操作请使用自己的测试资源。

出参表中的“可缺”表示缺少该字段时读到 `UNSET`。可读取 `None` 的字段会在表中标明。结果或整页对象上列出的 `code`、`message`、`request_id` 缺失时直接读到 `None`。嵌套字段的返回情况以父对象有值为前提，`[i]` 表示列表中的一项。

实例方法 `sb.get_info()`、`sb.update(...)`、`sb.pause()`、`sb.connect()` 和 `sb.kill()` 会使用该实例的 ID 和 Team ID。

列表方法返回分页器。`pages.next_items()` 读取一页，`pages.last_result` 保存这页的完整结果，`pages.has_next` 表示还能继续读取。若手动传 `next_token`，请沿用上次查询的条件和每页条数。

服务返回错误时可捕获 `CloudApiError`。传入本版不支持的选项时可能收到 `PreviewUnsupportedError`。

使用 `client.AsyncTeam` 等异步入口时，用 `await pages.next_items()` 读取列表，其他云资源方法在调用时加 `await`。下面的团队查询可以保存为 `.py` 文件直接运行，需要 `sandbox:ListTeams` 权限。

```python
import asyncio
from agent_sandbox_sdk import AgentSandbox

async def main():
    client = AgentSandbox(endpoint="sandbox.cn-hangzhou.aliyuncs.com")
    pages = client.AsyncTeam.list(max_results=10)
    for item in await pages.next_items():
        print(item.name)

asyncio.run(main())
```

下文含 `await` 的片段可以放进这样的 `async def` 函数，也可以在 `python -m asyncio` 交互环境中运行。

### 读取请求 ID 和公共响应信息

多值响应头可用 `result.api_metadata.header_values.get("x-trace", [])` 逐条读取。服务异常同样提供 `error.header_values`。

返回资源或分页结果时，可以从 `api_metadata` 读取 HTTP 状态码、服务提供的请求 ID 和响应头。同步与异步调用使用相同的字段。模板名称检查只返回布尔值。[模板名称检查](template.md#templateexists)

| 调用 | 业务结果 | 请求 ID |
| --- | --- | --- |
| `result = client.Team.get_info(team_id=team_id)` | `result.team.name`、`result.team.status` | `result.request_id` 或 `result.api_metadata.request_id` |
| `sb = client.Sandbox.create(...)` 或 `connect(...)` | `sb.sandbox_id`，后续可调用 `sb.commands`、`sb.files`、`sb.pty` | `sb.result.api_metadata.request_id` |
| `info = sb.get_info()`，或 `result = sb.kill()` | 分别取得实例详情或操作回执 | `info.api_metadata.request_id` 或 `result.api_metadata.request_id` |
| `items = pages.next_items()` | 本页的条目，整页对象为 `pages.last_result` | `pages.last_metadata.request_id`，每次成功取页后更新 |
| 抛出 `CloudApiError` | `exc.code`、`exc.message`、`exc.status_code` | `exc.request_id` |

API 提供 `requestId` 或 `RequestId` 时，SDK 读取正文中的值；正文省略时使用 `x-acs-request-id` 或 `x-request-id` 响应头。服务未提供请求 ID 时，`api_metadata.request_id` 为 `UNSET`，声明了 `request_id` 的回执上该属性为 `None`。分页器在首次取页前的 `last_metadata` 为 `UNSET`。HTTP 204 的空回执也保留这一次请求的元数据。

```python
result = client.Team.get_info(team_id=team_id)
print(result.team.status, result.code, result.message)
print(result.api_metadata.status_code, result.request_id)
```

```text
active 200 success
200 <request-id>
```

查询不存在的 Team 时，可以把服务端请求 ID 提供给支持人员。

```python
try:
    client.Team.get_info(team_id=missing_team_id)
except CloudApiError as exc:
    print(exc.status_code, exc.code, exc.request_id)
```

```text
404 TeamNotFound <request-id>
```

从本次结果的 `api_metadata.envelope_fields` 读取服务实际返回的 `success`、`httpStatusCode`，以及 API Key 回包顶层的 `ipWhitelist` 和 `ipBlacklist`。实际 HTTP 状态在 `api_metadata.status_code`。

### 读取多页结果

在 `list(..., api_headers=headers)` 设置的请求头适用于每一页。用 `pages.next_items(api_headers=overrides)` 覆盖本页的同名请求头，其他请求头继续发送。下一页沿用列表的设置。

`list(...)` 返回分页器。每次 `next_items()` 读取一页后，使用 `pages.last_metadata.request_id` 取得这页的请求 ID。遇到空页时继续检查 `pages.has_next`，异步代码使用 `await pages.next_items()`。[模板列表示例](template.md#templatelist)

### 错误类型

服务错误的 `exc.code` 保留响应正文中的业务码类型。数字按数值读取，字符串按字符串读取，省略时为 `UNSET`。HTTP 状态码单独从 `exc.status_code` 读取。用 `exc.request_id` 读取本次失败请求的 ID。响应缺少必需字段时，可从 `CloudResponseContractError.field_path` 获取字段位置。请求发送前发生的参数错误没有服务请求 ID。[读取公共响应信息](#读取请求-id-和公共响应信息)

[创建实例](sandbox.md#sandboxcreate)成功后若数据连接绑定失败，`CloudResponseContractError` 还可能保留 `sandbox_id` 和 `template_id`。用 `getattr(exc, "sandbox_id", None)` 取已确认的实例 ID，用 `getattr(exc, "template_id", None)` 取模板标识，后者可能是别名。[重连](sandbox.md#sandboxconnect)失败时沿用传入的实例 ID。

## 嵌套输入字段

域名方法的 `cert_config` 有 `cert_name`、`certificate`、`private_key` 三个可选字符串字段。域名的 `tls_config` 有可选字符串 `min_version`、`max_version` 以及可选字符串列表 `cipher_suites`。更新域名时，只有实际传入的配置会被替换。

配置字典的字段与取值列在对应方法的入参表。

| 配置 | 方法 |
| --- | --- |
| 实例网络、卷挂载、身份和 VPC | [创建实例](sandbox.md#sandboxcreate)、[更新实例](sandbox.md#sandboxupdate) |
| 模板运行规格、源仓库、复制目标和构建步骤 | [创建模板](template.md#templatecreate)、[更新模板](template.md#templateupdate) |
| API Key 的地址规则和授权策略 | [创建 API Key](api-key.md#apikeycreate)、[更新 API Key](api-key.md#apikeyupdate) |
| 卷的存储和挂载配置 | [创建卷](volume.md#volumecreate)、[更新卷](volume.md#volumeupdate) |
| 快照资源标签 | [创建快照](snapshot.md#snapshotcreate) |
