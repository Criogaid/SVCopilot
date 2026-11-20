# Synthesizer V 的 MCP 客户端和服务端

```text
AI 客户端 ── stdio ──► SV Copilot ── 本机 HTTP ──► SynthV 进程内服务
                       client/                    server/
```

目录名按 Copilot 与 SynthV 之间的连接命名。Copilot 向宿主请求选区和音高控件，对 AI 提供音乐编辑工具。SynthV 服务端读取工程并提交修改。

- [client/](client/README.md) 包含 Node 应用、测试和曲线示例。想用中文连续调声，从[选区音高示例](client/examples/visual-pitch/README.md)开始。
- [server/](server/README.md) 包含进程内服务的源码、构建脚本和测试。
- [tools/](tools/) 包含共用的专用宿主启动工具。

在仓库根目录运行 `npm --prefix mcp/client ci` 构建客户端。用 `node` 加 `mcp/client/dist/visual-pitch/mcp.js` 的绝对路径配置 AI 客户端，即可加载选区编辑工具。
