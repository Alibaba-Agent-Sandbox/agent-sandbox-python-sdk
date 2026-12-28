# Python SDK 设计

| 主题 | 状态 | 内容 |
| --- | --- | --- |
| [Preview 同步创建幂等](Preview同步创建幂等.md) | 已实现（preview 源码） | 创建请求头、重试条件、状态和实例回执。 |
| [Preview 私网接入与实例域名](Preview私网接入与实例域名.md) | 已实现（preview 源码） | PrivateLink 管控地址、实例端口、原始回执和地址覆盖。 |
| [Preview 请求配置与 Team 授权](Preview请求配置与Team授权.md) | 已实现（preview） | 客户端默认与请求覆盖、身份选择、物理清单和快照删除条件。 |
| [多规格模板与批量操作](多规格模板与批量操作设计.md) | 已实现（preview） | Python、Go 的七个相关方法，涵盖默认规格、按规格启动、模板读取权限和各档的失败处理。 |
| [SDK 资源调用与数据操作](../notes/implemented/feature/2026-12-02-python-sdk.md) | 已实现 | 控制方法按资源组织，参数名对应 POP。实例内的命令、文件和终端复用基础 E2B Python SDK。 |

查当前 preview 的可用参数和返回值，请看[方法手册](../../docs/preview-methods.md)。设计稿的编写与归档参见[维护约定](AGENTS.md)。

作者的设计工作区保留 `Python-SDK统一E2B风格设计.md` 原稿，以及历史备选 `Python-SDK融合规范.md`、`Python-SDK目标OpenAPI直连设计.md` 和 `SDK能力选择对照表.md`。preview 的控制方法见[接口范围](../../specs/README.md)。
