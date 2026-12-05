# SynthV 宿主 MCP 服务

`server/` 是 Synthesizer V Studio 2 Pro（已核对 `2.3.1.0`）的进程内 Streamable HTTP MCP 服务，监听 `http://127.0.0.1:28765/mcp`，提供 `sv_host_info`、`sv_project_overview`、`sv_eval`、`sv_list_singers` 和 `sv_set_singer`。

## 构建与检查

将 x64 MinGW GCC 和 Python 3 加入 `PATH`，在仓库根目录运行：

```powershell
cmd /c "cd server && build.bat"
python -X utf8 server/tests/test_mcp.py
```

构建产物为 `server/dwmapi.dll`。离线检查会启动假宿主验证 MCP 握手、工具目录、版本校验与错误处理；运行前请确保 `127.0.0.1:28765` 端口空闲。

## 实机检查与示例

- 串行实机检查（需先关闭现有 SynthV 进程）：`python -X utf8 server/tests/live_check.py`
- 最小 Node 调用示例：[examples/client.mjs](examples/client.mjs)
- 官方 `SV.*` Lua API 速查：[../docs/sv-lua-api.md](../docs/sv-lua-api.md)
