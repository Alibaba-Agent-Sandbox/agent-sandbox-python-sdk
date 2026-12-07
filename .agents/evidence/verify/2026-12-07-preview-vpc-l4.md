# 二代实例入站 VPC 与 L4 端点实测

2026-12-07 UTC，杭州，`cn-hangzhou-i`。从仓库外安装的 `agent_sandbox_python_sdk-0.0.1rc0-py3-none-any.whl` 运行，SHA-256 为 `2ec82629a895e763abd42b2ff317fc05e4f54d1af4f25feee2b6ac83403e6103`。使用可正常创建普通二代实例的现有 Team 和模板，另建本次独占的 VPC、交换机和安全组。下列变量代替实际标识。

```python
options = dict(
    team_id=team_id,
    timeout=600,
    metadata={"sdkcheck": run_marker},
    network={"allow_public_traffic": False},
    ingress_vpc_config={
        "vpc_id": vpc_id,
        "v_switch_ids": [v_switch_id],
        "security_group_id": security_group_id,
    },
)
# 在独立调用中执行
client.Sandbox.create(template_id, **options)
await client.AsyncSandbox.create(template_id, **options)
```

| UTC 时间 | 真实调用 | 观测结果 |
| --- | --- | --- |
| 06:29:50–06:29:53 | VPC `CreateVpc`、`CreateVSwitch`，ECS `CreateSecurityGroup` | 独立查询确认 VPC、交换机就绪，安全组位于本次 VPC。 |
| 06:30:42 | `Sandbox.create` | `CloudApiError`，`status_code=400`，`code="400"`，无实例 ID。 |
| 06:31:21 | `AsyncSandbox.create` | `CloudApiError`，`status_code=400`，`code="400"`，无实例 ID。服务消息含 `ingress vpc is not enabled for this account` 和 `please contact support to enable`。 |
| 06:31:22 | `Sandbox.list(team_id=team_id, state=["running"], max_results=100)` | 读完分页，按本次实例标记匹配到 `0` 条。 |
| 06:31:38–06:31:42 | ECS `DeleteSecurityGroup`、VPC `DeleteVSwitch`、`DeleteVpc` | 每次删除前核对唯一名称和创建返回的 ID，删除后重新按名查询，安全组和交换机另限定 VPC，三项均无匹配。 |

两次创建停在云端账号的 Sandbox 入站 VPC 准入检查。本次没有可用于正向测试的入站实例，未执行该实例的 `allocate_l4_endpoint`，也没有 TCP 收发结果。未修改既有网络，未开放安全组入站规则。

## 独立验证出站 VPC

从仓库外安装另一份 `0.0.1rc0` wheel，SHA-256 为 `c514b3f58bf149ec6026467773df667a72fbd13b6faf1b0fc1f01814545b8a06`。06:41:51–06:41:55 UTC，在杭州同一可用区新建第二套专用 VPC、交换机和安全组。两轮使用不同的资源 ID。ECS 在这套新网络中最初返回零张网卡。实例只指定出站 VPC，并关闭业务端口匿名访问。

```python
sb = client.Sandbox.create(
    template_id,
    team_id=team_id,
    timeout=300,
    egress_vpc_config={
        "vpc_id": vpc_id,
        "v_switch_ids": [v_switch_id],
        "security_group_id": security_group_id,
    },
    network={"allow_public_traffic": False},
    metadata={"sdkcheck": run_marker},
)
```

首次创建在 06:42:12 返回 201。验证脚本读取了 `SandboxInfo` 未声明的 `egress_vpc_config` 属性而中断，该实例的删除为 204，独立详情为 404。在相同专用网络中重测得到下列结果。

| 调用或观察 | 实际结果 |
| --- | --- |
| `Sandbox.create` | 06:42:29，HTTP 201，返回实例 ID。 |
| `Sandbox.get_info(sb.sandbox_id, team_id=team_id)` | HTTP 200，状态为 `'running'`，实例 ID 和测试标记均匹配。SDK 的详情模型没有出站 VPC 字段。 |
| `sb.files.write(path, "SDK-EGRESS-DATA\n")` 后调用 `sb.files.read(path)` | 写入返回 `WriteInfo`，读回 `'SDK-EGRESS-DATA\n'`。 |
| `sb.commands.run("printf 'SDK-EGRESS-CMD\\n'")` | `exit_code=0`，`stdout='SDK-EGRESS-CMD\n'`，`stderr=''`。 |
| ECS `DescribeNetworkInterfaces` | 06:42:07 创建的两张网卡均在本次 VPC 和交换机中，安全组与请求一致，描述指向 Function Compute，`ServiceManaged=true`、`Status='InUse'`。 |
| `sb.kill()` 后再次查询实例详情 | 06:42:32，HTTP 204、`{}`。06:42:33，详情 HTTP 404。 |

测试覆盖了带出站 VPC 的实例创建、envd 文件和命令，以及独立查询到的网卡身份。此次 VPC 内没有受控 TCP 对端，未取得经过该出站网络的业务数据包证据。

第二个实例在 06:42:33 UTC 返回 404，独立查询仍见两张 FC 托管网卡占用本轮交换机和安全组。06:58:26 查询到两张网卡均已离开 InUse，06:59:22 查到零张。06:59:23 删除安全组，06:59:26 删除交换机和 VPC。每项删除前按唯一名称和创建返回的物理 ID 确认归属，删除后重新查询均无匹配。未直接拆卸 FC 管理的网卡。以上回收耗时为本次观测。[阿里云 VPC 依赖说明](https://help.aliyun.com/zh/vpc/frequently-asked-questions)
