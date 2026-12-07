# 分页、模板配方、文件输入和模型方法的实际输入和输出

2026-12-07，安装包 `0.0.1rc0`。分页器从杭州服务读取。配方在 Python 进程内构建；为能核对具体字段，测试记录了返回对象配置的副本。`_to_config()` 仅用于检查。三个文件转换方法另将返回内容写入真实 Sandbox 并按字节读回。[逐项记录与文件往返](local-and-pagination.json)

配方示例中的 `recipe` 来自 `client.Template().from_image("python:3.12-slim")` 或 `client.AsyncTemplate().from_image("python:3.12-slim")`，每项使用新配方。文件示例的本地 `path` 保存 `b"A\x00\xff\r\npreview\n"`。

## `WriteInfo.from_dict`

**两个客户端共用的本地调用**
```python
r = WriteInfo.from_dict({'name': 'payload', 'path': '/work/payload', 'type': 'file'})
print(repr(r))
```


返回对象类型 `WriteInfo`。
```text
WriteInfo(name='payload', type=<FileType.FILE: 'file'>, path='/work/payload', metadata=None)
```



```python
WriteInfo.from_dict({'name':'missing-path'})
```

```text
KeyError('path')
```


## `CloudPaginator.next_items`

**同步**
```python
pages = client.Team.list(max_results=1)
while pages.has_next:
    items = pages.next_items(request_timeout=12)
    print([(type(t).__name__, bool(t.team_id), bool(t.name)) for t in items])
```


第 1 页 · HTTP 200 · `TeamPage` · `list`，按 `[(type(t).__name__, bool(t.team_id), bool(t.name)) for t in items]` 读取
```text
[('TeamInfo', True, True)]
```


第 2 页 · HTTP 200 · `TeamPage` · `list`，按 `[(type(t).__name__, bool(t.team_id), bool(t.name)) for t in items]` 读取
```text
[('TeamInfo', True, True)]
```


读完后再调用
```text
SandboxException('The paginator is exhausted')
```


**异步**
```python
pages = client.AsyncTeam.list(max_results=1)
while pages.has_next:
    items = await pages.next_items(request_timeout=12)
    print([(type(t).__name__, bool(t.team_id), bool(t.name)) for t in items])
```


第 1 页 · HTTP 200 · `TeamPage` · `list`，按 `[(type(t).__name__, bool(t.team_id), bool(t.name)) for t in items]` 读取
```text
[('TeamInfo', True, True)]
```


第 2 页 · HTTP 200 · `TeamPage` · `list`，按 `[(type(t).__name__, bool(t.team_id), bool(t.name)) for t in items]` 读取
```text
[('TeamInfo', True, True)]
```


读完后再调用
```text
SandboxException('The paginator is exhausted')
```


## `Template.from_image`

**同步**
```python
result = client.Template().from_image('python:3.12-slim')
print(result._to_config())
```


返回对象类型 `TemplateRecipe`。
```text
{'image': 'python:3.12-slim'}
```


**异步**
```python
result = client.AsyncTemplate().from_image('python:3.12-slim')
print(result._to_config())
```


返回对象类型 `TemplateRecipe`。
```text
{'image': 'python:3.12-slim'}
```


## `TemplateRecipe.run_cmd`

**两个客户端共用的本地调用**
```python
result = recipe.run_cmd(['printf first', 'printf second'])
print(result._to_config())
```


返回对象类型 `TemplateRecipe`。
```text
{'image': 'python:3.12-slim', 'steps': [{'type': 'RUN', 'args': ['printf first && printf second']}]}
```


## `TemplateRecipe.set_user`

**两个客户端共用的本地调用**
```python
result = recipe.set_user('app')
print(result._to_config())
```


返回对象类型 `TemplateRecipe`。
```text
{'image': 'python:3.12-slim', 'steps': [{'type': 'USER', 'args': ['app']}]}
```


## `TemplateRecipe.set_workdir`

**两个客户端共用的本地调用**
```python
result = recipe.set_workdir('/workspace')
print(result._to_config())
```


返回对象类型 `TemplateRecipe`。
```text
{'image': 'python:3.12-slim', 'steps': [{'type': 'WORKDIR', 'args': ['/workspace']}]}
```


## `TemplateRecipe.set_envs`

**两个客户端共用的本地调用**
```python
result = recipe.set_envs({'LANG': 'C', 'MODE': 'sdk'})
print(result._to_config())
```


返回对象类型 `TemplateRecipe`。
```text
{'image': 'python:3.12-slim', 'steps': [{'type': 'ENV', 'args': ['LANG', 'C', 'MODE', 'sdk']}]}
```


## `TemplateRecipe.set_start_cmd`

**两个客户端共用的本地调用**
```python
result = recipe.set_start_cmd('python app.py', 'echo ready')
print(result._to_config())
```


返回对象类型 `FinalTemplateRecipe`。
```text
{'image': 'python:3.12-slim', 'start_command': 'python app.py', 'ready_command': 'echo ready'}
```


## `TemplateRecipe.set_ready_cmd`

**两个客户端共用的本地调用**
```python
result = recipe.set_ready_cmd('echo ready')
print(result._to_config())
```


返回对象类型 `FinalTemplateRecipe`。
```text
{'image': 'python:3.12-slim', 'ready_command': 'echo ready'}
```


## `FileContent.from_path`

**两个客户端共用的本地调用**
```python
print(repr(FileContent.from_path(path)))
```


返回对象类型 `bytes`。
```text
b'A\x00\xff\r\npreview\n'
```


同次二代同步上传返回 `WriteInfo`。用 `sb.files.read(remote, format="bytes", request_timeout=7)` 读取上传文件
```text
bytearray(b'A\x00\xff\r\npreview\n')
```

两代的同步、异步运行均在删除后查到 `exists(remote) == False`。

## `FileContent.from_base64`

**两个客户端共用的本地调用**
```python
print(repr(FileContent.from_base64('QQD/DQpwcmV2aWV3Cg==')))
```


返回对象类型 `bytes`。
```text
b'A\x00\xff\r\npreview\n'
```



```python
FileContent.from_base64('???')
```

```text
Error('Invalid Base64 padding')
```


同次二代同步上传返回 `WriteInfo`。用 `sb.files.read(remote, format="bytes", request_timeout=7)` 读取上传文件
```text
bytearray(b'A\x00\xff\r\npreview\n')
```

两代的同步、异步运行均在删除后查到 `exists(remote) == False`。

## `FileContent.open`

**两个客户端共用的本地调用**
```python
manager = FileContent.open(path)
with manager as stream:
    contents = stream.read()
print(repr(contents))
```


返回对象类型 `_GeneratorContextManager`。进入上下文得到 `BufferedReader`，退出后 `stream.closed` 为 `True`。
```text
b'A\x00\xff\r\npreview\n'
```


同次二代同步上传返回 `WriteInfo`。用 `sb.files.read(remote, format="bytes", request_timeout=7)` 读取上传文件
```text
bytearray(b'A\x00\xff\r\npreview\n')
```

两代的同步、异步运行均在删除后查到 `exists(remote) == False`。
