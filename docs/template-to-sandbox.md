# 从镜像创建模板并启动沙箱

这段程序在指定 Team 创建一个临时模板，等构建就绪后用返回的模板 ID 启动一个沙箱，在里面写入并运行 Python 文件。运行会消耗云资源。已有就绪模板时，可直接[从模板创建实例](README.md#从模板创建实例写文件和执行命令)，无需新建模板。

## 选择地域、Team 和凭据

先[安装 SDK](../README.md#从候选源码安装) 和 [E2B 插件](client-options.md#为沙箱选择数据面插件)，再[确认地域提供本版 API](README.md#判断地域是否提供此版本)。从 [Agent Sandbox 控制台](https://console.aliyun.com/sandbox)复制该地域的 Team ID。确保模板提供 envd，并选用该地域的构建服务能拉取且装有 Python 3 的 Linux 镜像，填写带版本标签的完整镜像地址。下面三项由示例程序读取。

```bash
export SANDBOX_POP_ENDPOINT='sandbox.<region>.aliyuncs.com'
export SANDBOX_TEAM_ID='<Team ID>'
export SANDBOX_IMAGE='<registry>/<namespace>/<image>:<tag>'
```

`endpoint` 填主机名，或改用 `api_url="https://sandbox.<region>.aliyuncs.com"`，替换地域占位符。两者都指向 POP。命令与文件使用实例自己的地址和令牌。在标准地域可省略自定义数据地址。[私网和自定义连接](data.md#手动指定已有实例的连接信息)

请用具备以下权限的 RAM 身份运行程序。优先使用运行环境绑定的 RAM 角色，也可在启动程序前配置阿里云默认凭据链所需的环境变量。使用 STS 时需同时提供该次签发的安全令牌。[配置 RAM 身份和授予权限](configuration.md)

| 任务 | 需授予的权限 | 资源 |
| --- | --- | --- |
| 创建临时模板 | `sandbox:CreateTemplate` | 所选 Team 下的新模板 |
| 等待就绪并清理 | `sandbox:GetTemplate`、`sandbox:DeleteTemplate` | 本次创建的模板 |
| 创建和释放实例 | 所选地域提供的实例创建和删除权限 | 同一 Team 及本次实例 |

程序不会创建或重置 Team API Key。`request_timeout` 设置单次请求时限为 20 秒，程序最多等待约 10 分钟让模板构建完成，实例的运行时限单独设为 120 秒。创建模板时设置的 2 核、4096 MB 对应该模板自身的配置，启动实例时直接用模板 ID。

## 从镜像创建临时模板并启动沙箱

将以下程序保存为 `demo.py`，运行 `python demo.py`。

```python
import os
import time
import uuid

from agent_sandbox_e2b import E2BPlugin
from agent_sandbox_sdk import AgentSandbox, UNSET

def main():
    client = AgentSandbox(
        endpoint=os.environ["SANDBOX_POP_ENDPOINT"], request_timeout=20, data_plane=E2BPlugin()
    )
    team = os.environ["SANDBOX_TEAM_ID"]
    name = "demo-" + uuid.uuid4().hex[:12]
    print("template name", name)
    created = client.Template.create(
        name, team_id=team,
        build_config={"image": os.environ["SANDBOX_IMAGE"]},
        runtime_config={"cpu": 2, "memory_size": 4096},
    )
    template_id = created.template.template_id
    print("template", template_id, created.api_metadata.request_id)
    try:
        deadline = time.monotonic() + 600
        while time.monotonic() < deadline:
            info = client.Template.get_info(template_id, team_id=team)
            status = info.template.status
            if status is not UNSET and status is not None:
                if status.state == "ready":
                    break
                if status.state in ("error", "updateFailed"):
                    raise RuntimeError(status.state, info.api_metadata.request_id)
            time.sleep(3)
        else:
            raise TimeoutError("Template is not ready")

        sb = client.Sandbox.create(
            team_id=team, template_id=template_id, timeout=120,
            network={"allow_public_traffic": False},
        )
        try:
            print("sandbox", sb.sandbox_id, sb.result.api_metadata.request_id)
            sb.files.write("/tmp/demo.py", "print(sum([10, 20, 12]))\n")
            result = sb.commands.run("python3 /tmp/demo.py")
            print(result.stdout, end="")
        finally:
            sb.kill()
    finally:
        client.Template.delete(template_id, team_id=team)

if __name__ == "__main__":
    main()
```

成功时，程序依次打印模板名、模板 ID 和创建请求 ID、实例 ID 和创建请求 ID。最后一行预期为 `42`。程序按先实例、后模板的顺序尝试清理。

## 按已有模板规格创建实例

已有模板时，也可同时传 `cpu` 和 `memory_size` 选择规格。下面的 `template_id` 是已有普通模板的 ID，或 preview 创建的多规格模板的任一成员 ID；请求的规格必须已经存在。SDK 读取实际规格，必要时按云端资源标签查找对应成员，不会新建或修改模板。

```python
from agent_sandbox_e2b import E2BPlugin

sb = client.Sandbox.create(
    team_id=team, template_id=template_id,
    cpu=2, memory_size=4096, timeout=120, data_plane=E2BPlugin(),
)
try:
    print(sb.sandbox_id, sb.result.sandbox.template_id)
    print(sb.commands.run("printf ready").stdout)
finally:
    sb.kill()
```

按 ID 选档需要 `sandbox:GetTemplate`，切换其他档位还需要 `sandbox:ListTemplates`。回执保留服务返回的实际物理模板 ID。省略这两个选档参数时直接创建，不查询模板。按名称选档的分页与权限说明见 [`Sandbox.create`](sandbox.md#sandboxcreate)。

## 处理失败和清理资源

| 现象 | 下一步 |
| --- | --- |
| 收到 `InvalidVersion` | 检查地域和 API 版本。如需切回 preview，请先核对[凭据与参数差异](versions.md) |
| 请求被拒绝 | 记录操作、错误码和请求 ID。核对当前 RAM 身份对该 Team、模板或实例的权限 |
| 取得模板 ID 后构建失败 | 查询 `Template.get_info` 的 `info.template.status.reason.message`（若有），核对镜像地址和拉取权限。需要保留现场时，请在运行前移除模板删除步骤，排查完按 ID 删除 |
| 等待超时或程序被中断 | 停止等待不会取消云端操作。根据输出的模板名、资源 ID 和请求 ID 在同一地域、Team 核实状态，避免重复创建 |
| 连接数据服务或清理失败 | 若实例仍存在，先按 ID 重连或释放，再核实并删除本次模板。请保留其他应用的实例和模板 |
