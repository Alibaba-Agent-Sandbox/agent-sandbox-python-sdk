# Python SDK 的合同与设计

本项目已选用方案三。公开控制方法按资源组织，参数逐项对应 POP，数据操作复用基础 E2B Python SDK。preview 的控制接口由原设计收敛为 46 项。自定义域名、资源组管理、资源标签管理、指标和资源用量由相应的 POP API 提供。[实现记录](../.agents/notes/implemented/feature/2026-12-02-python-sdk.md) · [preview 控制接口范围](../specs/README.md)

设计工作区保留用户修订的 `Python-SDK统一E2B风格设计.md`，其中第 4 节给出控制接口，第 6 节给出 envd 与公开方法的对应，第 10 节给出数据合同组件。历史方案一 `Python-SDK融合规范.md` 提供现行服务适配边界，方案二 `Python-SDK目标OpenAPI直连设计.md` 提供目标控制合同分析，`SDK能力选择对照表.md` 比较两案。

[多规格模板与 Sandbox 启动](多规格模板与批量操作设计.md) 提议创建普通二代模板时填写 CPU 和内存，将该档加入默认三档。文档给出任一真实模板 ID 的识别、模板批量更新和删除、单次实例选档，以及已有模板和仅持 Team Key 时的行为。
