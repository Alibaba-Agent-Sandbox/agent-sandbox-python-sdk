# SDK methods and envd routes

Archived from `docs/data.md` at `67cff67`. The table describes the protocol and method mapping for the pinned dependency. The earlier envd 0.5.2 file example and its original measurements are preserved in [the December 4 observations](2026-12-04-target-observations.json).

## envd 协议与 SDK 入口

对接现有 envd 服务时，可用下表核对数据 OpenAPI 0.6.1 的 HTTP 和 Connect RPC，以及每条路由对应的 Python 入口。

| 数据路由 | 在 SDK 中的调用 |
| --- | --- |
| `POST /filesystem.Filesystem/Stat` | `files.exists`、`files.get_info` |
| `POST /filesystem.Filesystem/MakeDir` | `files.make_dir` |
| `POST /filesystem.Filesystem/Move` | `files.rename` |
| `POST /filesystem.Filesystem/ListDir` | `files.list` |
| `POST /filesystem.Filesystem/Remove` | `files.remove` |
| `POST /filesystem.Filesystem/WatchDir` | 异步 `files.watch_dir` 流 |
| `POST /filesystem.Filesystem/CreateWatcher` | 同步 `files.watch_dir` |
| `POST /filesystem.Filesystem/GetWatcherEvents` | 同步 `WatchHandle.get_new_events` |
| `POST /filesystem.Filesystem/RemoveWatcher` | 同步 `WatchHandle.stop` |
| `POST /process.Process/List` | `commands.list` |
| `POST /process.Process/Start` | `commands.run`、`pty.create` |
| `POST /process.Process/Connect` | `commands.connect`、`pty.connect` |
| `POST /process.Process/Update` | `pty.resize` |
| `POST /process.Process/SendInput` | `commands.send_stdin`、`pty.send_stdin` |
| `POST /process.Process/CloseStdin` | `commands.close_stdin`、命令句柄的 `close_stdin` |
| `POST /process.Process/SendSignal` | `commands.kill`、`pty.kill`、进程句柄的 `kill` |
| `GET /health` | `is_running` |
| `GET /files`、`POST /files` | `files.read`、`files.write`、`files.write_files`。E2B 将上传结果解析为 `WriteInfo`；其 `from_dict` 也可在本地解析结果。 |
| `POST /process.Process/StreamInput` | 固定 E2B 基础包未公开流式输入入口。 |
| `GET /metrics`、`GET /envs` | envd 端点，固定 E2B 基础包未提供对应公开调用。 |
| `POST /init`、`POST /freeze`、`POST /unfreeze` | 实例编排端点；SDK 的 Sandbox 创建、暂停、连接均遵循控制服务的合同。 |
| `POST /files/compose` | envd 文件拼接端点；固定 E2B 基础包未提供对应公开调用。 |
