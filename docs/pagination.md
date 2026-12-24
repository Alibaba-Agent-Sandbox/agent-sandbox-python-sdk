# 分页读取列表

首次查询可以省略续页标记。**不要用本页记录数判断是否结束。** 一页的条目数可能少于请求值，甚至可以是零。Team 和 API Key 列表也使用服务游标，不能沿用 preview 的页码。切换版本时请从第一页开始。

## 读取每一页

列表方法直接返回分页器。首次调用 `next_items()` 时才发出请求。每次返回当前页的条目列表，`last_result` 是本页结果，`last_metadata` 提供本次列表请求的响应信息。异步用 `client.AsyncTemplate.list(...)` 创建分页器，再用 `await pages.next_items()` 取页。

```python
pages = client.Template.list(team_id=team_id, prefix="demo-", max_results=10)
while pages.has_next:
    items = pages.next_items(request_timeout=15)
    print(pages.last_metadata.request_id, len(items))
    for item in items:
        print(item.template_id, item.name)
```

当服务没有后续页时，`pages.has_next` 变为 `False`，`pages.next_token` 为 `None`。如果服务重复返回同一游标，SDK 抛出 `PaginationContractError`。可查看 `exc.request_id` 和 `exc.last_result`。

请先检查 `pages.has_next`。所有页面已取完后再调用 `next_items()` 会抛出 `RuntimeError`。

## 保存进度后继续

处理完一页后保存 `pages.next_token`。仅在它是非空字符串时，用相同地域、Team、筛选条件和每页条数创建新的分页器。

```python
if saved_token:
    pages = client.Template.list(
        team_id=team_id, prefix="demo-", max_results=10, next_token=saved_token,
    )
    items = pages.next_items()
```

请原样传回复制的游标。不要解析、加一或跨接口复用。自定义域名列表还支持数字分页，服务只返回页码信息时，即使没有游标也可能有下一页。完整遍历时请沿用同一个分页器。服务返回 `nextToken: null` 时按没有游标处理；域名列表仍会依据有效的页码和总数继续读取。切换为数字分页后，后续请求仅使用服务返回的页长和下一页页码，不再携带最初的游标和 `maxResults`。从已有游标继续读取时，使用服务返回的实际页码推进。若服务随后返回游标，接下来的请求使用该游标，并清除旧的数字页码和页长。

## 按模板筛选时的查询范围

- [模板列表](template.md)的前缀匹配区分大小写。SDK 在每页返回的模板名上筛选，不额外读取下一页补足条数。完整遍历可能要读取 Team 中所有符合其他条件的模板。
- [沙箱列表](sandbox.md)按 `template_id` 筛选时直接提交模板 ID。另起分页器续查时，沿用原 Team 和筛选条件，原样传入服务返回的游标。
