# 二代模板、实例、快照和回执的实测

2026-12-07，在杭州托管服务使用仓库外安装的 `0.0.1rc0`。从 Git 索引树的归档构建 wheel，SHA-256 为 `c514b3f58bf149ec6026467773df667a72fbd13b6faf1b0fc1f01814545b8a06`，依赖 `e2b==2.51.0`。以下同步与异步测试使用不同的自建资源。JSON 保存运行输出和指定业务字段的投影，省去账号、标识、镜像地址与凭据。[本轮逐方法输出](2026-12-07-gen2-preview-methods.json)

## 已有接口遗漏及复审结果

旧制品显式跳过了五个原生模板操作，在发送请求前拒绝模板操作和 L4 分配。旧验收记录只证明当时确实触发了这六个拒绝。新代码为公开的 46 个控制方法分别提供现行服务调用路径。此次逐一补测先前被拒绝的六个方法。其中五个普通二代模板方法获得云端成功。端口分配在未配置入站 VPC 的实例上得到了云端错误，正向验证受账号开通状态限制。[原制品的逐项结果](2026-12-07-preview-method-acceptance.md) · [入站与出站 VPC 试验](2026-12-07-preview-vpc-l4.md)

第一轮独立核查覆盖了原生模板输入与返回字段、实例和快照来源、成功与错误回执。第二轮反证核查了跨 Team 或多个同名记录、别名与 UUID 优先解析、混合代际分页、更新及删除前读取、Layer 可变性和业务字段同 HTTP 跟踪头的分离。直接传 UUID 形模板 ID 与通过名字解析到该类 ID 都能命中错误资源类型，因此两条路径均在提交前拒绝。实例模板按名称创建时实际从目标 Team 读取模板目录，并用返回的物理 ID 调用。快照恢复使用限定名。准入、实际 HTTP 返回和真实业务效果分别记录。

## 模板

使用 `tests/live/control.py --owned-template`，分别指定 `--direction sync` 与 `async`。模板使用同地域可读取的普通二代 Linux 镜像，CPU 为 2，初始内存为 2048。每次创建添加唯一标签，再按相同标签分页读取。两种模式创建、列出、查询、更新及删除都返回 HTTP 200。更新后详情内存均为 3072，独立核对后删除，详情均为 404 `TemplateNotFound`，相同标签列表均返回空。新建前的标签查询也均为空。一次创建后需等标签列表投影才能读到本项。

另一次从维护中的 Markdown 直接提取五个调用，在独立二代模板上执行，比较每个 `print` 的实际输出与页面代码块。以下为 stdout，仅替换模板标识及临时名字。删除后通过独立原生 POP 客户端按资源 ID 和列表二次确认。

```text
TemplateCreateResult {'template_id': '<template-id>'}
[{'template_id': '<template-id>', 'name': '<template-name>', 'template_type': 'default'}]
TemplateGetResult {'template_id': '<template-id>', 'state': 'ready', 'memory_size': 2048}
TemplateUpdateResult {'template_id': '<template-id>', 'memory_size_after_update': 3072}
OperationSuccessResult {'code': '200', 'message': 'success'}
```

在另一个具备已知二代模板的 Team 读路径，首轮安装包对 `max_results=1` 返回的游标以 `max_results=2` 继续查询，与一次读取的实际 ID 顺序一致。随机不存在的标签筛选返回 200 和空列表。Layer 创建尝试得到 HTTP 403 `AccessDenied`，随后按唯一名称核实无匹配。Layer 成功创建、引用中删除及各 QoS 值未获云端验收。

## Sandbox 与快照

`Sandbox.create(template_name=..., team_id=..., on_timeout="pause", auto_resume=True)` 在最终安装包上返回 201，异步入口也返回 201。创建后直接通过 `sb.files` 写入和读回文件。两种模式的 `sb.pause()` 都实际打印 `{}`，状态码 204。对原句柄调用 `sb.connect()` 后实例 ID 相同，原内容可读。对源实例执行 `Snapshot.create` 得到 201，状态为 `Available`。用 `Sandbox.create(snapshot_name="TeamName/name", ...)` 创建新实例，所得 ID 与源实例不同。同步与异步恢复实例的文件读回均为：

```python
b'hello from the snapshot\n'
```

恢复实例和源实例均已释放，详情分别返回 404，快照删除后独立查询为 404 `SnapshotNotFound`。无入站配置的实例申请 L4 时均收到 `CloudApiError`，HTTP 503。未取得 L4 的 host/port 或私网 TCP 成功结果。

这组实验使用同一代际的源和目标实例，以及现行区域服务。十二月 `CreateSnapshot` 对源实例创建入口的要求和当前区域对目标版本的 `400 InvalidVersion` 记录在独立的[候选版结果](https://github.com/Alibaba-Agent-Sandbox/agent-sandbox-python-sdk/pull/41)。这次恢复也没有验证跨版本快照操作。

## 二代实例的数据接口

同一个最终安装包在杭州二代实例内通过真实 envd 0.6.1 的公网 TLS 路由执行 25 个数据方法，同步和异步各 25/25。另覆盖有远端行为的句柄方法，同步 8/8、异步 7/7。两组的本地结果转换也通过。工作站独立读取每组的五个实际输出文件，与预期字节逐一相等。前两轮在准备或安装依赖时中断，均已回收，在区域内驱动输出完整前没有计为通过。[实例内运行与实际输出](2026-12-07-gen2-final-data.md)

## 安装与使用例

Python 3.10.20 和 3.12.15 使用 `uv sync --locked --no-install-project --group dev` 安装依赖，单独安装上述 wheel，从仓库外以 `python -I -m pytest -q` 和用户原始 `SDK_TEST_OPENAPI` 路径运行项目测试。两个解释器各 470 项通过。Python 3.12 报告 201 条上游库弃用提示。生成器、原始两个合同投影及维护文档检查通过。这些断言包括异常路径，不计入云端通过数。从提交 `11e2ef1` 的 Git 归档重建后，`cmp` 确认 wheel 与这次云端使用的制品逐字节相同。

另对指定 Team 运行同步和异步只读清单，各有 7 次返回非空业务结果，5 次正常空页及 4 次预期的资源不存在。所选二代模板没有缓存或预热池，对这两个详情的请求分别收到 404 `TemplateCacheNotFound` 和 `WarmPoolNotFound`。两次清单执行均按这两项报非零退出，保留原始分类。

中文 README 中的实际 Python 代码在二代模板上打印 `Hello from the sandbox!`，独立查询收到删除后的 404。`examples/control_inventory.py templates --endpoint ...` 从真实 Team 中读到已知模板。最初复跑该只读示例时漏传必填的 `--endpoint`，命令退出 2，按示例补全后完成。当前轮次以发生变化的方法为现场验收范围，既有逐方法云端记录对应各自标明的制品。高级选项的完整组合、工作站流式问题和其他地域没有在本轮重新验收。
