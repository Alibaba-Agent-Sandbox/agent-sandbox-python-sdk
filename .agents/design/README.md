# Python SDK 的合同与设计

本项目已选用方案三。公开控制方法按资源组织，参数逐项对应 POP。preview 内置 E2B 数据操作。0.0.1 默认仅提供控制操作，每个实例句柄可显式选择一个[数据面插件](../notes/implemented/feature/2026-12-24-data-plane-ownership.md)。0.0.1 的控制操作以 2026-12-15 合同为准，Team 路径、字段、响应和公开资源随合同更新。[目标合同决定](../notes/implemented/feature/2026-12-04-target-control.md) · [preview 迁移对照](../../docs/versions.md)

设计工作区保留用户修订的 `Python-SDK统一E2B风格设计.md`，其中第 4 节给出控制接口，第 6 节给出 envd 与公开方法的对应，第 10 节给出数据合同组件。历史方案一 `Python-SDK融合规范.md` 提供现行服务适配边界，方案二 `Python-SDK目标OpenAPI直连设计.md` 提供目标控制合同分析，`SDK能力选择对照表.md` 比较两案。
