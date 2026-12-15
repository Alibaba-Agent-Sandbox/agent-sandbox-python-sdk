# 绑定和管理自定义域名

在所选地域准备 DNS 记录和证书，再用 RAM 身份创建绑定。配置或更换证书之后，可查看详情确认当前域名与 TLS 设置。[配置凭据](configuration.md)

[初始化客户端](preview-methods.md#如何调用资源方法) · [读取请求 ID](preview-methods.md#读取请求-id-和公共响应信息)

**绑定与解除**　[`create`](#customdomaincreate)、[`delete`](#customdomaindelete)

**查找或更新绑定**　[`list`](#customdomainlist)、[`get_info`](#customdomainget_info)、[`update`](#customdomainupdate)

## CustomDomain

这五个方法通过所选地域的 Sandbox/2026-08-20 接口管理域名，使用客户端配置的 RAM 身份。以下 Python 示例使用新加坡（`ap-southeast-1`），域名、描述、证书名称和请求 ID 均已脱敏。异步调用使用 `client.AsyncCustomDomain` 并等待各方法的结果。异步列表先调用 `list()` 取得分页器，再用 `await pages.next_items()` 取页。

### `CustomDomain.create`

**入参**　在 DNS 服务中为控制域名（如 `api.sandbox.example.com`）和通配域名（如 `*.sandbox.example.com`）分别设置平台为本账号和地域提供的 CNAME。证书须覆盖通配域名。创建时传入通配域名、非空证书名称、PEM 完整证书链，以及匹配的未加密 RSA 私钥。省略 `tls_config` 可使用平台的 TLS 设置。[自定义域名配置](https://help.aliyun.com/zh/agent-sandbox/custom-domain-name)

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `domain_name` | `str` | 非必填 | 自定义域名。 |
| `description` | `str` | 非必填 | 自定义域名的描述信息。 |
| `cert_config` | `RegionalCertConfigOptions` | 非必填 | 域名使用的 HTTPS 证书配置。 |
| `cert_config.cert_name` | `str` | 非必填 | 证书名称。创建绑定时填写非空名称 |
| `cert_config.certificate` | `str` | 非必填 | 覆盖通配符域名的完整 PEM 证书链。传入证书文本 |
| `cert_config.private_key` | `str` | 非必填 | 与证书匹配的未加密 RSA 私钥，传入 PEM 文本 |
| `tls_config` | `RegionalTLSConfigOptions` | 非必填 | 域名使用的 TLS 协议配置。 |
| `tls_config.min_version` | `str` | 非必填 | 允许的最低 TLS 版本，例如 `TLSv1.2` |
| `tls_config.max_version` | `str` | 非必填 | 允许的最高 TLS 版本，例如 `TLSv1.2` |
| `tls_config.cipher_suites` | `list[str]` | 非必填 | 允许的加密套件名称列表。请按所选 TLS 版本填写 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数。省略时沿用客户端设置。 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 本次调用要附加的 HTTP 请求头。 |

**出参**　`CustomDomainCreateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.domain_name` | `str` | 可缺 | 自定义域名。 |
| `result.description` | `str` | 可缺 | 自定义域名的描述 |
| `result.created_at` | `int` | 可缺 | 域名的创建时间，Unix 时间戳，单位为毫秒 |
| `result.updated_at` | `int` | 可缺 | 域名的最后更新时间，Unix 时间戳，单位为毫秒 |
| `result.cert_config` | `RegionalCertConfigInfo` | 可缺 | 域名使用的 HTTPS 证书配置 |
| `result.cert_config.cert_name` | `str` | 可缺 | 证书名称，用于在控制台标识该证书。 |
| `result.cert_config.certificate` | `str` | 可缺 | PEM 格式的证书公钥内容，包含完整的证书链。 |
| `result.cert_config.private_key` | `str` | 可缺 | 服务端加密保存的证书私钥，查询时不返回明文。 |
| `result.tls_config` | `RegionalTLSConfigInfo` | 可缺 | 域名使用的 TLS 协议配置。 |
| `result.tls_config.max_version` | `str` | 可缺 | 允许的最高 TLS 协议版本。取值示例：TLSv1.2、TLSv1.3。不配置时使用服务端默认值，不要传入空字符串。 |
| `result.tls_config.min_version` | `str` | 可缺 | 允许的最低 TLS 协议版本。取值示例：TLSv1.2、TLSv1.3。不配置时使用服务端默认值，不要传入空字符串。 |
| `result.tls_config.cipher_suites` | `list[str]` | 可缺 | 允许使用的 TLS 加密套件列表。省略整个 TLS 配置时使用平台默认设置。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
from pathlib import Path

domain_name = "*.sandbox.example.com"
description = "sandbox-entry"
result = client.CustomDomain.create(
    domain_name=domain_name,
    description=description,
    cert_config={
        "cert_name": description,
        "certificate": Path("fullchain.pem").read_text(encoding="ascii"),
        "private_key": Path("private-key.pem").read_text(encoding="ascii"),
    },
)
print(result.domain_name, result.description)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

**实际输出**

```text
api.sandbox.example.com sandbox-entry
200 <请求 ID>
```

创建回执中的域名是控制域名。在新加坡，省略证书名称的一次创建请求返回了 HTTP 400。自定义 TLS 时，已验证可用的一组配置为 `{"min_version": "TLSv1.2", "max_version": "TLSv1.2", "cipher_suites": ["TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256"]}`。另一次只设置 TLS 1.2 下限和 TLS 1.3 上限时，服务返回 HTTP 400，提示需要受支持的加密套件。

### `CustomDomain.list`

服务返回非空游标时，分页器用该游标继续查询。若服务只返回数字页码、每页条数和总数，分页器按实际返回的页码计算下一页，并采用服务返回的 `page_size`；续页不再发送之前的 `max_results` 和 `next_token`。用 `pages.has_next` 判断是否还有下一页。数字分页时 `pages.next_token` 可以是 `None`。

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `max_results` | `int` | 非必填 | 每页最多返回的记录数。格式 `int32` |
| `next_token` | `str` | 非必填 | 下一页分页标记，供后续查询使用。 |
| `page_number` | `int` | 非必填 | 数字分页的页号，从 1 开始。 |
| `page_size` | `int` | 非必填 | 数字分页的每页条数。 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数。省略时沿用客户端设置。 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 本次调用要附加的 HTTP 请求头。 |

**出参**　`CloudPaginator[RegionalCustomDomainRespInfo, CustomDomainPage]`，异步返回 `AsyncCloudPaginator[RegionalCustomDomainRespInfo, CustomDomainPage]`。`pages.next_items()` 返回 `list[RegionalCustomDomainRespInfo]`。`page` 指 `pages.last_result`，`item` 指本页的一项。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `pages.has_next` | `bool` | 必返 | 能否继续读取下一页 |
| `pages.next_token` | `str` 或 `None` | 必返 | 下一次查询的游标 |
| `pages.last_result` | `CustomDomainPage` | 首次读页前为 UNSET | 最近读取的页 |
| `pages.last_metadata` | `ApiMetadata` | 首次读页前为 UNSET | 最近读取的页的响应信息 |
| `pages.pagination_error` | `PaginationContractError` 或 `None` | 必返 | 记录列表缺失或游标重复时的异常 |
| `page.custom_domains` | `list[RegionalCustomDomainRespInfo]` | 成功读页时必返 | 自定义域名。 |
| `item.domain_name` | `str` | 可缺 | 自定义域名。 |
| `item.description` | `str` | 可缺 | 自定义域名的描述 |
| `item.created_at` | `int` | 可缺 | 域名的创建时间，Unix 时间戳，单位为毫秒 |
| `item.updated_at` | `int` | 可缺 | 域名的最后更新时间，Unix 时间戳，单位为毫秒 |
| `item.cert_config` | `RegionalCertConfigInfo` | 可缺 | 域名使用的 HTTPS 证书配置 |
| `item.cert_config.cert_name` | `str` | 可缺 | 证书名称，用于在控制台标识该证书。 |
| `item.cert_config.certificate` | `str` | 可缺 | PEM 格式的证书公钥内容，包含完整的证书链。 |
| `item.cert_config.private_key` | `str` | 可缺 | 服务端加密保存的证书私钥，查询时不返回明文。 |
| `item.tls_config` | `RegionalTLSConfigInfo` | 可缺 | 域名使用的 TLS 协议配置。 |
| `item.tls_config.max_version` | `str` | 可缺 | 允许的最高 TLS 协议版本。取值示例：TLSv1.2、TLSv1.3。不配置时使用服务端默认值，不要传入空字符串。 |
| `item.tls_config.min_version` | `str` | 可缺 | 允许的最低 TLS 协议版本。取值示例：TLSv1.2、TLSv1.3。不配置时使用服务端默认值，不要传入空字符串。 |
| `item.tls_config.cipher_suites` | `list[str]` | 可缺 | 允许使用的 TLS 加密套件列表。省略整个 TLS 配置时使用平台默认设置。 |
| `page.total` | `int` | 可缺 | 匹配查询的域名总数 |
| `page.has_more` | `bool` | 可缺 | 是否有下一页 |
| `page.next_offset` | `int` | 可缺 | 下一页偏移量 |
| `page.request_id` | `str` 或 `None` | 缺值时为 None | 请求 ID。正文未返回时读取响应头 |
| `page.code` | `str` 或 `None` | 缺值时为 None | 结果码 |
| `page.message` | `str` 或 `None` | 缺值时为 None | 结果说明 |
| `page.max_results` | `int` | 可缺 | 每页最多返回的记录数 |
| `page.next_token` | `str` | 可缺 | 下一页游标 |
| `page.page_number` | `int` | 可缺 | 本次返回的数字页号。 |
| `page.page_size` | `int` | 可缺 | 本次返回的数字页长。 |
| `page.success` | `bool` | 可缺 | 服务返回的操作结果。 |
| `page.http_status_code` | `int` | 可缺 | 服务正文记录的 HTTP 状态码。 |
| `page.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `page.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `page.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `page.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `page.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `page.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
pages = client.CustomDomain.list(page_number=1, page_size=20)
items = pages.next_items()
print([item.domain_name for item in items])
print(pages.last_metadata.status_code, pages.last_metadata.request_id)
```

本操作的业务成功码为字符串 `"200"`。服务在 HTTP 200 正文中返回其他非空字符串业务码时，会抛出 `CloudApiError`，可读取 `error.status_code`、`error.code` 和 `error.request_id`。

**实际输出**

```text
['api.sandbox.example.com']
200 <请求 ID>
```

在杭州读取空列表时，同步和异步调用的第一页均返回 HTTP 200、0 个域名和非空请求 ID。

### `CustomDomain.get_info`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `domain_name` | `str` | 必填 | 自定义域名 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数。省略时沿用客户端设置。 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 本次调用要附加的 HTTP 请求头。 |

**出参**　`CustomDomainGetResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.domain_name` | `str` | 可缺 | 自定义域名。 |
| `result.description` | `str` | 可缺 | 自定义域名的描述 |
| `result.created_at` | `int` | 可缺 | 域名的创建时间，Unix 时间戳，单位为毫秒 |
| `result.updated_at` | `int` | 可缺 | 域名的最后更新时间，Unix 时间戳，单位为毫秒 |
| `result.cert_config` | `RegionalCertConfigInfo` | 可缺 | 域名使用的 HTTPS 证书配置 |
| `result.cert_config.cert_name` | `str` | 可缺 | 证书名称，用于在控制台标识该证书。 |
| `result.cert_config.certificate` | `str` | 可缺 | PEM 格式的证书公钥内容，包含完整的证书链。 |
| `result.cert_config.private_key` | `str` | 可缺 | 服务端加密保存的证书私钥，查询时不返回明文。 |
| `result.tls_config` | `RegionalTLSConfigInfo` | 可缺 | 域名使用的 TLS 协议配置。 |
| `result.tls_config.max_version` | `str` | 可缺 | 允许的最高 TLS 协议版本。取值示例：TLSv1.2、TLSv1.3。不配置时使用服务端默认值，不要传入空字符串。 |
| `result.tls_config.min_version` | `str` | 可缺 | 允许的最低 TLS 协议版本。取值示例：TLSv1.2、TLSv1.3。不配置时使用服务端默认值，不要传入空字符串。 |
| `result.tls_config.cipher_suites` | `list[str]` | 可缺 | 允许使用的 TLS 加密套件列表。省略整个 TLS 配置时使用平台默认设置。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.CustomDomain.get_info(domain_name=domain_name)
print(result.domain_name, result.description)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

**实际输出**

```text
api.sandbox.example.com sandbox-entry
200 <请求 ID>
```

新加坡可用 `*.sandbox.example.com` 或创建回执中的 `api.sandbox.example.com` 查询同一条绑定。对裸域名 `sandbox.example.com` 的查询返回 HTTP 404（`NotFound`）。在杭州查询未注册的域名，同步和异步调用也都收到 `CloudApiError`，可读取 `error.status_code`、`error.code` 和 `error.request_id`。

### `CustomDomain.update`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `domain_name` | `str` | 必填 | 域名。 |
| `description` | `str` | 非必填 | 自定义域名的新描述信息。 |
| `cert_config` | `RegionalCertConfigOptions` | 非必填 | 域名使用的新 HTTPS 证书配置。传入后整体覆盖原有配置。 |
| `cert_config.cert_name` | `str` | 非必填 | 证书名称。创建绑定时填写非空名称 |
| `cert_config.certificate` | `str` | 非必填 | 覆盖通配符域名的完整 PEM 证书链。传入证书文本 |
| `cert_config.private_key` | `str` | 非必填 | 与证书匹配的未加密 RSA 私钥，传入 PEM 文本 |
| `tls_config` | `RegionalTLSConfigOptions` | 非必填 | 域名使用的新 TLS 协议配置。传入后整体覆盖原有配置。 |
| `tls_config.min_version` | `str` | 非必填 | 允许的最低 TLS 版本，例如 `TLSv1.2` |
| `tls_config.max_version` | `str` | 非必填 | 允许的最高 TLS 版本，例如 `TLSv1.2` |
| `tls_config.cipher_suites` | `list[str]` | 非必填 | 允许的加密套件名称列表。请按所选 TLS 版本填写 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数。省略时沿用客户端设置。 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 本次调用要附加的 HTTP 请求头。 |

**出参**　`CustomDomainUpdateResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.domain_name` | `str` | 可缺 | 自定义域名。 |
| `result.description` | `str` | 可缺 | 自定义域名的描述 |
| `result.created_at` | `int` | 可缺 | 域名的创建时间，Unix 时间戳，单位为毫秒 |
| `result.updated_at` | `int` | 可缺 | 域名的最后更新时间，Unix 时间戳，单位为毫秒 |
| `result.cert_config` | `RegionalCertConfigInfo` | 可缺 | 域名使用的 HTTPS 证书配置 |
| `result.cert_config.cert_name` | `str` | 可缺 | 证书名称，用于在控制台标识该证书。 |
| `result.cert_config.certificate` | `str` | 可缺 | PEM 格式的证书公钥内容，包含完整的证书链。 |
| `result.cert_config.private_key` | `str` | 可缺 | 服务端加密保存的证书私钥，查询时不返回明文。 |
| `result.tls_config` | `RegionalTLSConfigInfo` | 可缺 | 域名使用的 TLS 协议配置。 |
| `result.tls_config.max_version` | `str` | 可缺 | 允许的最高 TLS 协议版本。取值示例：TLSv1.2、TLSv1.3。不配置时使用服务端默认值，不要传入空字符串。 |
| `result.tls_config.min_version` | `str` | 可缺 | 允许的最低 TLS 协议版本。取值示例：TLSv1.2、TLSv1.3。不配置时使用服务端默认值，不要传入空字符串。 |
| `result.tls_config.cipher_suites` | `list[str]` | 可缺 | 允许使用的 TLS 加密套件列表。省略整个 TLS 配置时使用平台默认设置。 |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.CustomDomain.update(
    domain_name=domain_name,
    description="sandbox-entry-updated",
)
print(result.domain_name, result.description)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

**实际输出**

```text
api.sandbox.example.com sandbox-entry-updated
200 <请求 ID>
```

再次调用 `get_info` 可读到新描述。在杭州对一次已查询为 404 的通配符域名更新描述，服务返回 HTTP 404，错误码为 `NotFound`，请求 ID 有值。随后再次查询该域名仍为 404。

### `CustomDomain.delete`

**入参**

| 入参 | Python 类型 | 填写条件 | 含义和取值 |
| --- | --- | --- | --- |
| `domain_name` | `str` | 必填 | 要删除的域名。 |
| `request_timeout` | `float / None` | 非必填 | 本次请求的超时秒数。省略时沿用客户端设置。 |
| `api_headers` | `dict[str, str] / None` | 非必填 | 本次调用要附加的 HTTP 请求头。 |

**出参**　`CustomDomainDeleteResult`。

| 出参字段 | Python 类型 | 返回情况 | 含义 |
| --- | --- | --- | --- |
| `result.message` | `str` | 可缺 | 结果说明 |
| `result.code` | `str` | 可缺 | 结果码 |
| `result.request_id` | `str` | 可缺 | 请求 ID |
| `result.api_metadata` | `ApiMetadata` | 必返 | 本次调用的响应信息 |
| `result.api_metadata.status_code` | `int` | 必返 | HTTP 状态码 |
| `result.api_metadata.headers` | `dict[str, str]` | 必返 | 已过滤敏感头的响应头字典 |
| `result.api_metadata.request_id` | `str` | 可缺 | 服务返回的请求 ID |
| `result.api_metadata.envelope_fields` | `Mapping[str, Any]` | 必返 | 空映射 |
| `result.extra_fields` | `dict[str, Any]` | 必返 | 服务返回的其他字段，可以为空字典 |

**调用**

```python
result = client.CustomDomain.delete(domain_name=domain_name)
print(result.api_metadata.status_code, result.api_metadata.request_id)
```

本操作的业务成功码为字符串 `"200"`。服务在 HTTP 200 正文中返回其他非空字符串业务码时，会抛出 `CloudApiError`，可读取 `error.status_code`、`error.code` 和 `error.request_id`。

**实际输出**

```text
200 <请求 ID>
```

删除后再次调用 `get_info` 返回 HTTP 404（`NotFound`），列表中也查不到原绑定。杭州对已查询为 404 的域名执行删除也返回了 HTTP 200。
