# SynthV 宿主服务

`server/` 是 Synthesizer V Studio 2 Pro 的本机 MCP 服务。Copilot 通过 `http://127.0.0.1:28765/mcp` 读取选区和音高控件，再把计算好的手势写回工程。本项目的实机曲线来自 SynthV Studio 2 Pro 2.3.0。[客户端调声示例](../client/examples/visual-pitch/README.md)

## 构建与离线检查

将 x64 MinGW GCC 和 Python 3 加入 PATH。从仓库根目录的 PowerShell 运行以下命令。

```powershell
cmd /c "cd server && build.bat"
python -X utf8 server/tests/test_mcp.py
```

构建产物为 `server/dwmapi.dll`。离线检查启动构建生成的假宿主，验证 MCP 握手、工具目录和版本校验。运行离线检查前请确保本机服务端口空闲。

日常调声使用 Copilot 的 stdio 入口，由客户端提供固定的音乐工具。专用宿主的三轮验证命令见[实机复现说明](../client/examples/visual-pitch/README.md)。
