# 读取列表结果和续页

用 `max_results` 指定每页条数。当前页为空也可能还有下一页。手动续页时请保留地域、Team、筛选条件和每页条数，原样传回上页的非空游标。不同列表的游标不能混用。

## 分页器

用 `client.Template.list(team_id=team_id, max_results=10)` 等方法创建分页器。调用 `pages.next_items()` 读取一页，异步代码使用 `await pages.next_items()`。读取后可从 `pages.last_result` 获取整页结果，从 `pages.last_metadata.request_id` 获取本页的[请求 ID](preview-methods.md#读取请求-id-和公共响应信息)。

只要 `pages.has_next` 为 `True` 就继续读取。读完末页后，`pages.has_next` 为 `False`，`pages.next_token` 为 `None`。服务返回 `nextToken: null` 时，SDK 按未提供游标处理；`pages.last_result.next_token` 可能为 `None` 或 `UNSET`，应使用 `pages.has_next` 判断是否继续。自定义域名仍会检查数字分页信息。

自定义域名列表支持游标和数字分页。转为数字续页后，仅发送下一页 `page_number` 和服务返回的 `page_size`，不再携带首请求的 `max_results` 和 `next_token`。从已有游标继续读取时，使用服务返回的实际页码推进。若服务随后返回游标，接下来的请求使用该游标，并清除旧的数字页码和页长。服务只返回数字分页信息时，`pages.next_token` 可能为 `None`，此时仍用 `pages.has_next` 判断是否继续。

### 分页续读

查询实例时，同时传 `template_id` 和 `template_name` 会直接使用区域 POP 的游标。手动续页时保留这两个原始值。省略状态时，服务可能返回已终止的实例。

汇总多规格模板时，区域 POP 的一页可能只有其他模板的实例。此时当前页为空。只要 `pages.has_next` 仍为 `True`，就继续调用 `pages.next_items()`。如果已有按多规格 ID 查询时取得的实例网关游标，请从首页重新查询。

<a id="cloudpaginator-next_items"></a>

#### `CloudPaginator.next_items`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `request_timeout` | `float / None` | 非必填 | 用关键字传入。请求超时，单位为秒。默认 `None` |
| `api_headers` | `dict[str, str] / None` | 非必填 | 用关键字传入。附加请求头。默认 `None` |

**出参**　当前页的列表，没有匹配项时返回 `[]`。异步用 `await pages.next_items()`。

| 列表方法与返回字段 | `next_items()` 返回类型 | `pages.last_result` 读页后的类型 |
| --- | --- | --- |
| [`Sandbox.list`](sandbox.md#sandboxlist) | `list[SandboxInfo]` | `SandboxPage` |
| [`Template.list`](template.md#templatelist) | `list[TemplateInfo]` | `TemplatePage` |
| [`Volume.list`](volume.md#volumelist) | `list[VolumeInfo]` | `VolumePage` |
| [`Snapshot.list`](snapshot.md#snapshotlist) | `list[SnapshotInfo]` | `SnapshotPage` |
| [`CustomDomain.list`](custom-domain.md#customdomainlist) | `list[RegionalCustomDomainRespInfo]` | `CustomDomainPage` |

**调用**

```python
items = client.Template.list(team_id=team_id, max_results=2).next_items()
print([{"template_id": t.template_id, "name": t.name} for t in items])
```

**实际输出**

```text
[{'template_id': '<template-id-1>', 'name': '<template-name-1>'}, {'template_id': '<template-id-2>', 'name': '<template-name-2>'}]
```
