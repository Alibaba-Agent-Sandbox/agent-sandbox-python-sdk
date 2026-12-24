# 在 Sandbox 中使用 Git

请先[安装并选择 E2B 插件](client-options.md#为沙箱选择数据面插件)，使用已经连接的 Sandbox 和已安装 Git 的镜像。Git 在实例内读写工作区和配置。访问网络仓库还需要到目标主机的网络连通性与仓库权限。

## 通用调用选项

同步和异步实例都通过 `sb.git` 调用以下方法。异步应用在每次调用前加 `await`。每个方法均可接收下表的五个可选参数。

| 参数 | 类型 | 填写条件 | 含义 |
| --- | --- | --- | --- |
| `envs` | `dict[str, str]` | 非必填 | 附加进程环境变量。缺省设置 GIT_TERMINAL_PROMPT=0，可显式覆盖。 |
| `user` | `str` | 非必填 | 在 Sandbox 内执行命令的系统用户。 |
| `cwd` | `str` | 非必填 | 命令起始目录。在给定仓库 path 时，Git 还会切换到该仓库。 |
| `timeout` | `float` | 非必填 | 命令流时限，以秒表示。默认或 0 均不设置流截止时间。 |
| `request_timeout` | `float` | 非必填 | 首事件请求时限，以秒表示。异步调用应用该选项，同步流沿用传输连接设置。 |

示例使用已有实例，`repo` 是工作仓库目录，`remote` 是另一个可写的裸仓库，`dest` 是新目录，`filename` 是工作区中的文件，`label` 是要写入并回读的配置值。示例分支 `branch` 取 `feature/quote'branch`。首次推送前需要已有提交。

普通命令成功时返回 `CommandResult`，包括 `stdout`、`stderr`、`exit_code` 和可空的 `error`。Git 退出非零时抛出 `e2b.CommandExitException`，认证或上游跟踪配置错误可抛出对应的 Git 异常。

## git.init

**入参**

| 参数 | 类型 | 填写条件 | 含义 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | Sandbox 内的仓库目录。 |
| `bare` | `bool` | 非必填 | 创建裸仓库。 默认值为 `False`。 |
| `initial_branch` | `str` | 非必填 | 新仓库的初始分支名。 |

另可传入本页的五个通用选项。

**出参**

返回命令执行结果 `CommandResult`。

```python
result = sb.git.init(repo, initial_branch="main")
print(result.exit_code)
```

实际输出为 `0`。

## git.configure_user

**入参**

| 参数 | 类型 | 填写条件 | 含义 |
| --- | --- | --- | --- |
| `name` | `str` | 必填 | 提交者姓名。 |
| `email` | `str` | 必填 | 提交者邮箱。 |
| `scope` | `str` | 非必填 | 配置范围，取 global、local 或 system。选 local 时须填写 path。 默认值为 `'global'`。 |
| `path` | `str` | 非必填 | local 配置范围使用的仓库目录。 |

另可传入本页的五个通用选项。

**出参**

返回命令执行结果 `CommandResult`。

```python
result = sb.git.configure_user("SDK Fixture", "sdk@example.invalid", scope="local", path=repo)
print(result.exit_code)
```

实际输出为 `0`。

## git.set_config

**入参**

| 参数 | 类型 | 填写条件 | 含义 |
| --- | --- | --- | --- |
| `key` | `str` | 必填 | Git 配置键。 |
| `value` | `str` | 必填 | 写入的配置值。 |
| `scope` | `str` | 非必填 | 配置范围，取 global、local 或 system。选 local 时须填写 path。 默认值为 `'global'`。 |
| `path` | `str` | 非必填 | local 配置范围使用的仓库目录。 |

另可传入本页的五个通用选项。

**出参**

返回命令执行结果 `CommandResult`。

```python
result = sb.git.set_config("sdk.label", label, scope="local", path=repo)
print(result.exit_code)
```

实际输出为 `0`。

## git.get_config

**入参**

| 参数 | 类型 | 填写条件 | 含义 |
| --- | --- | --- | --- |
| `key` | `str` | 必填 | Git 配置键。 |
| `scope` | `str` | 非必填 | 配置范围，取 global、local 或 system。选 local 时须填写 path。 默认值为 `'global'`。 |
| `path` | `str` | 非必填 | local 配置范围使用的仓库目录。 |

另可传入本页的五个通用选项。

**出参**

返回配置值字符串。没有值或值为空时返回 `None`。

```python
value = sb.git.get_config("sdk.label", scope="local", path=repo)
print(value == label)
```

实际输出为 `True`。

## git.status

**入参**

| 参数 | 类型 | 填写条件 | 含义 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | Sandbox 内的仓库目录。 |

另可传入本页的五个通用选项。

**出参**

返回 `GitStatus`。从 `current_branch`、`upstream`、`ahead`、`behind`、`detached` 读取分支状态。`file_status` 含每项的 `name`、`status`、`index_status`、`working_tree_status`、`staged` 和可空的 `renamed_from`。可按 `is_clean`、`has_changes`、`has_staged`、`has_untracked`、`has_conflicts` 判断，或读 `total_count`、`staged_count`、`unstaged_count`、`untracked_count`、`conflict_count`。

```python
status = sb.git.status(repo)
print(status.has_untracked)
```

实际输出为 `True`。

## git.add

**入参**

| 参数 | 类型 | 填写条件 | 含义 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | Sandbox 内的仓库目录。 |
| `files` | `list[str]` | 非必填 | 要暂存的路径列表。省略或空列表时由 all 决定范围。 |
| `all` | `bool` | 非必填 | 未指定文件时是否暂存全部变更。false 时暂存当前目录。 默认值为 `True`。 |

另可传入本页的五个通用选项。

**出参**

返回命令执行结果 `CommandResult`。

```python
result = sb.git.add(repo, files=[filename])
print(result.exit_code)
```

实际输出为 `0`。

## git.commit

**入参**

| 参数 | 类型 | 填写条件 | 含义 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | Sandbox 内的仓库目录。 |
| `message` | `str` | 必填 | 提交消息。 |
| `author_name` | `str` | 非必填 | 仅对本次提交生效的提交者姓名。 |
| `author_email` | `str` | 非必填 | 仅对本次提交生效的提交者邮箱。 |
| `allow_empty` | `bool` | 非必填 | 允许没有文件更改的提交。 默认值为 `False`。 |

另可传入本页的五个通用选项。

**出参**

返回命令执行结果 `CommandResult`。

```python
result = sb.git.commit(repo, "first", author_name="Guest", author_email="guest@example.invalid")
print(result.exit_code)
```

实际输出为 `0`。

## git.create_branch

**入参**

| 参数 | 类型 | 填写条件 | 含义 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | Sandbox 内的仓库目录。 |
| `branch` | `str` | 必填 | 分支名。 |

另可传入本页的五个通用选项。

**出参**

返回命令执行结果 `CommandResult`。

```python
result = sb.git.create_branch(repo, branch)
print(result.exit_code)
```

实际输出为 `0`。

## git.branches

**入参**

| 参数 | 类型 | 填写条件 | 含义 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | Sandbox 内的仓库目录。 |

另可传入本页的五个通用选项。

**出参**

返回 `GitBranches`。`branches` 是本地分支列表。`current_branch` 是当前分支名，Git 未标记当前项时为 `None`。在分离 HEAD 时，Git 可返回形如 `(HEAD detached at …)` 的当前项。

```python
branches = sb.git.branches(repo)
print(branches.current_branch)
```

实际输出为 `feature/quote'branch`。

## git.checkout_branch

**入参**

| 参数 | 类型 | 填写条件 | 含义 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | Sandbox 内的仓库目录。 |
| `branch` | `str` | 必填 | 分支名。 |

另可传入本页的五个通用选项。

**出参**

返回命令执行结果 `CommandResult`。

```python
result = sb.git.checkout_branch(repo, "main")
print(result.exit_code)
```

实际输出为 `0`。

## git.delete_branch

**入参**

| 参数 | 类型 | 填写条件 | 含义 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | Sandbox 内的仓库目录。 |
| `branch` | `str` | 必填 | 分支名。 |
| `force` | `bool` | 非必填 | 强制删除分支。 默认值为 `False`。 |

另可传入本页的五个通用选项。

**出参**

返回命令执行结果 `CommandResult`。

```python
result = sb.git.delete_branch(repo, branch, force=True)
print(result.exit_code)
```

实际输出为 `0`。

## git.reset

**入参**

| 参数 | 类型 | 填写条件 | 含义 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | Sandbox 内的仓库目录。 |
| `mode` | `GitResetMode` | 非必填 | 接受 soft、mixed、hard、merge、keep。 |
| `target` | `str` | 非必填 | 提交、分支或其他 Git 引用。 |
| `paths` | `list[str]` | 非必填 | 本次操作的文件路径列表。 |

另可传入本页的五个通用选项。

**出参**

返回命令执行结果 `CommandResult`。

```python
result = sb.git.reset(repo, mode="mixed", target="HEAD", paths=[filename])
print(result.exit_code)
```

实际输出为 `0`。

## git.restore

**入参**

| 参数 | 类型 | 填写条件 | 含义 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | Sandbox 内的仓库目录。 |
| `paths` | `list[str]` | 必填 | 本次操作的文件路径列表。至少传入一个路径。 |
| `staged` | `bool` | 非必填 | 是否还原暂存区。 |
| `worktree` | `bool` | 非必填 | 是否还原工作区。两项均省略时还原工作区，同时为 false 会报错。 |
| `source` | `str` | 非必填 | 提供恢复内容的 Git 引用。 |

另可传入本页的五个通用选项。

**出参**

返回命令执行结果 `CommandResult`。

```python
result = sb.git.restore(repo, [filename], staged=False, worktree=True, source="HEAD")
print(result.exit_code)
```

实际输出为 `0`。

## git.remote_add

**入参**

| 参数 | 类型 | 填写条件 | 含义 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | Sandbox 内的仓库目录。 |
| `name` | `str` | 必填 | 远端仓库名称。 |
| `url` | `str` | 必填 | 远端 Git URL，也可使用 Sandbox 内可读的本地仓库路径。 |
| `fetch` | `bool` | 非必填 | 添加远端时拉取其引用。 默认值为 `False`。 |
| `overwrite` | `bool` | 非必填 | 同名远端已存在时替换地址。 默认值为 `False`。 |

另可传入本页的五个通用选项。

**出参**

返回命令执行结果 `CommandResult`。

```python
result = sb.git.remote_add(repo, "origin", remote, fetch=True, overwrite=True)
print(result.exit_code)
```

实际输出为 `0`。

## git.remote_get

**入参**

| 参数 | 类型 | 填写条件 | 含义 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | Sandbox 内的仓库目录。 |
| `name` | `str` | 必填 | 远端仓库名称。 |

另可传入本页的五个通用选项。

**出参**

返回远端 URL 字符串。没有该远端时返回 `None`。

```python
address = sb.git.remote_get(repo, "origin")
print(address == remote)
```

实际输出为 `True`。

## git.push

**入参**

| 参数 | 类型 | 填写条件 | 含义 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | Sandbox 内的仓库目录。 |
| `remote` | `str` | 非必填 | 远端名称。显式 HTTP 用户名和密码配合省略 remote 时，仓库内须恰有一个远端。 |
| `branch` | `str` | 非必填 | 分支名。 |
| `set_upstream` | `bool` | 非必填 | 推送到指定远端时设置当前分支的跟踪关系。 默认值为 `True`。 |
| `username` | `str` | 非必填 | HTTP(S) 远端仓库的用户名。 |
| `password` | `str` | 非必填 | 该用户的密码或访问令牌。传入此项时必须同时提供用户名。 |

另可传入本页的五个通用选项。

**出参**

返回命令执行结果 `CommandResult`。

```python
result = sb.git.push(repo, "origin", "main", set_upstream=True)
print(result.exit_code)
```

实际输出为 `0`。

## git.clone

**入参**

| 参数 | 类型 | 填写条件 | 含义 |
| --- | --- | --- | --- |
| `url` | `str` | 必填 | 远端 Git URL，也可使用 Sandbox 内可读的本地仓库路径。 |
| `path` | `str` | 非必填 | 克隆到的实例目录。省略时使用 Git 根据 URL 取得的目录名。 |
| `branch` | `str` | 非必填 | 克隆并检出该分支。 |
| `depth` | `int` | 非必填 | 浅克隆的深度。 |
| `username` | `str` | 非必填 | HTTP(S) 远端仓库的用户名。 |
| `password` | `str` | 非必填 | 该用户的密码或访问令牌。传入此项时必须同时提供用户名。 |
| `dangerously_store_credentials` | `bool` | 非必填 | 允许将 HTTP(S) 凭据存入克隆仓库的 origin URL。该仓库的其他读者能取得凭据。 默认值为 `False`。 |

另可传入本页的五个通用选项。

**出参**

返回命令执行结果 `CommandResult`。

```python
result = sb.git.clone(remote, dest, branch="main", depth=1)
print(result.exit_code)
```

实际输出为 `0`。

## git.pull

**入参**

| 参数 | 类型 | 填写条件 | 含义 |
| --- | --- | --- | --- |
| `path` | `str` | 必填 | Sandbox 内的仓库目录。 |
| `remote` | `str` | 非必填 | 远端名称。显式 HTTP 用户名和密码配合省略 remote 时，仓库内须恰有一个远端。 |
| `branch` | `str` | 非必填 | 分支名。 |
| `username` | `str` | 非必填 | HTTP(S) 远端仓库的用户名。 |
| `password` | `str` | 非必填 | 该用户的密码或访问令牌。传入此项时必须同时提供用户名。 |

另可传入本页的五个通用选项。

**出参**

返回命令执行结果 `CommandResult`。

```python
result = sb.git.pull(dest)
print(result.exit_code)
```

实际输出为 `0`。

## git.dangerously_authenticate

**入参**

| 参数 | 类型 | 填写条件 | 含义 |
| --- | --- | --- | --- |
| `username` | `str` | 必填 | HTTP(S) 远端仓库的用户名。 |
| `password` | `str` | 必填 | 该用户的密码或访问令牌。传入此项时必须同时提供用户名。 |
| `host` | `str` | 非必填 | Git 服务器的主机名，可带端口。 默认值为 `'github.com'`。 |
| `protocol` | `str` | 非必填 | 凭据适用的协议。 默认值为 `'https'`。 |

另可传入本页的五个通用选项。 此操作会将凭据持久化到实例用户的 Git 凭据存储。

**出参**

返回命令执行结果 `CommandResult`。

```python
result = sb.git.dangerously_authenticate(git_user, git_token, host=git_host, protocol="https")
print(result.exit_code)
```

实际输出为 `0`。
