# Preview 私网接入与实例域名

状态为 preview 源码已实现。适用于使用地域 POP 和极速版 Team 网关的 Python SDK。PrivateLink 实际可达性由地域、账号开通条件和客户端 VPC 决定。

## 地址与调用

| 用途 | 杭州示例 | 调用方控制 |
| --- | --- | --- |
| RAM POP | `sandbox-vpc.cn-hangzhou.aliyuncs.com` | `endpoint` 或 `api_url`，支持选择同地域公网接入点。 |
| 私网 Team 网关 | `https://api.cn-hangzhou-vpc.sandbox.aliyuncs.com` | `sandbox_endpoint`，也可通过 `domain="cn-hangzhou-vpc.sandbox.aliyuncs.com"` 等价配置。 |
| envd RPC、命令和文件请求 | `https://49983-<sandbox_id>.cn-hangzhou-vpc.sandbox.aliyuncs.com` | 按确认的实例路由自动生成，调用方可用 `envd_url` 或 `sandbox_url` 明确覆盖。 |
| 文件签名链接 | 同一个实例专属的 49983 地址 | `envd_direct_url` 独立覆盖。`sandbox_url` 同时覆盖文件地址时，如识别为需要实例请求头的共享网关，文件直连缺省。 |
| 实例业务和 MCP 端口 | `https://<port>-<sandbox_id>.cn-hangzhou-vpc.sandbox.aliyuncs.com` | `get_host` 和 `get_mcp_url` 使用已确认的实例端口域名。 |

PrivateLink 的官方管控服务是 `com.aliyuncs.privatelink.<region>.sandbox`，数据服务是 `com.aliyuncs.privatelink.<region>.sandbox.data`。同地域客户端可为数据使用平台的 100 网段直连或数据终端节点。跨地域需要在客户端 VPC 建立两条到服务地域的终端节点连接。两种数据接入方式使用相同的地域 `-vpc.sandbox.aliyuncs.com` 后缀。客户端 DNS 与 TLS 决定访问实际到达的入口。配置私网 Team 网关时，站点仍可另选同地域 RAM POP 接入地址。模板入站 VPC 及公网访问策略决定实例端口允许的来源。实例出站 VPC 是沙箱主动访问私网资源的部署条件。[私网接入指南](https://help.aliyun.com/zh/agent-sandbox/access-the-sandbox-instance-through-the-private-network) · [POP 服务接入点](https://help.aliyun.com/zh/agent-sandbox/api-sandbox-2026-08-20-endpoint) · [模板入站 VPC](https://help.aliyun.com/zh/agent-sandbox/restrict-sandbox-access-to-bound-vpcs)

## 创建与重连

实例管理请求带经过 Team 绑定校验的 Team Key。校验回包里声明的实例 ID、Team、实例令牌及 envd 版本后，绑定实例已有的命令、文件和终端对象。配置了标准 HTTPS 私网 Team 网关且回执中的标准公网域名与其地域一致时，用所选私网网关的官方数据后缀构造有效路由。已确认的私网回执按服务提供的后缀使用。同地域私网和公网别名分别比较地域和入口类型，禁止由同地域这一项推导公网回退。私网早期兼容域名保留既有匹配规则。跨地域回执、无关自定义域名或不完整连接信息无法用此规则确认默认实例端口。

`SandboxConnectionResult.sandbox.domain` 与 `sb.sandbox_domain` 始终提供原始回包值。`sb.envd_api_url`、`sb.envd_direct_url`、`get_host` 及 `get_mcp_url` 提供实际使用的地址或 `DataConnectionUnavailable`。网关幂等重放时沿用原回包值，同一套私网绑定规则重新处理该回执，SDK 无需进行额外创建、连接、DNS 探测或健康请求。创建阶段的本地绑定错误保留本次请求 ID 和核实到的实例 ID。

显式的文件直连或共享地址按原配置使用。用户只指定 `envd_url`，且此地址是同地域官方私网的标准 HTTPS 实例专属地址时，自动生成的公网文件直连改用该私网地址。只有目标实例、49983 服务和标准 HTTPS 端口全部匹配才使用该规则。共享地址和自定义主机仍按原有地址规则处理。创建原始句柄、派生客户端设置和按原 ID 重连所绑定的业务端口仍只来源于当前网关验证的回执。清空连接覆盖时回到同一个网关能够确定的默认地址。公网 Team 网关返回经验证的同地域私网回执时，保留其私网数据地址。需要让 SDK 一律生成私网地址或限制 Team Key 来源 VPC 时，用私网 Team 网关接入。SDK 保留显式地址的既有兼容语义，由配置者确认这些地址和代理仅通往可信目标。

envd 只使用实例令牌。业务 HTTP 端口的流量令牌由调用方交给该端口。签名文件 URL 只从文件直连地址生成，并按服务要求附带实例访问凭据。Token 校验和网络入口选择相互独立。

## 验收条件

通过同步和异步创建与连接验证网关请求与数据请求的 URL 和认证头。对同地域公网回执、正式私网回执、跨地域回执、显式文件直连地址以及清空覆盖逐项检查命令路由、文件签名链接和业务端口。平台侧验收需要从有权配置的客户端 VPC 核对两条链路的 DNS、TLS、API 读写及受保护实例端口，同地域直连和跨地域两终端节点按实际测试范围记录。SDK 本地地址检查不推断 VPC 路由已开通。
