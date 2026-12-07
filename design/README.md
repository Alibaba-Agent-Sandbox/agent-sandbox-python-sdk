# Python SDK 的合同与设计

本项目已选用方案三。公开控制方法按资源组织，参数逐项对应 POP，数据操作复用基础 E2B Python SDK。preview 的控制接口由原设计收敛为 46 项。自定义域名、资源组管理、资源标签管理、指标和资源用量由相应的 POP API 提供。[实现记录](../.agents/notes/implemented/feature/2026-12-02-python-sdk.md) · [preview 控制接口范围](../specs/README.md)

设计工作区保留用户修订的 `Python-SDK统一E2B风格设计.md`，其中第 4 节给出控制接口，第 6 节给出 envd 与公开方法的对应，第 10 节给出数据合同组件。历史方案一 `Python-SDK融合规范.md` 提供现行服务适配边界，方案二 `Python-SDK目标OpenAPI直连设计.md` 提供目标控制合同分析，`SDK能力选择对照表.md` 比较两案。

[模板与 Sandbox 启动规格设计](多规格模板与批量操作设计.md) 说明拟在 `Sandbox.create` 中用 `cpu`（vCPU）和 `memory_size`（MB）选择实例规格。同一个模板内置 2 核／4096 MB、4 核／8192 MB、8 核／16384 MB 三档，可自定义。
