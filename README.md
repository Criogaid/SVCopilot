# SV2 · 用中文调 SynthV 的音高

在 Synthesizer V Studio 2 Pro 的钢琴卷帘中选中一句音符，对 AI 说“把最后一个音的尾部轻轻往下收”。看到曲线后继续说“再晚一点开始，幅度减半”，就能修改刚才的尾音。[中文示例与三张实机读回图](client/examples/visual-pitch/README.md)

## 启动

准备 Windows、Node.js 22 或更高版本，以及启用了本机宿主服务的 SynthV。在仓库根目录打开 PowerShell，构建客户端并取得入口路径。

```powershell
npm --prefix client ci
(Resolve-Path client/dist/index.js).Path
```

在 AI 客户端添加 stdio MCP 服务，命令填 `node`，参数填上一步的绝对路径。同一个服务提供 `edit_selected_pitch` 和音乐操作工具。已配置旧路径 `client/dist/visual-pitch/mcp.js` 的客户端仍可使用同一服务。更多用法见[客户端说明](client/README.md)。

## 代码入口

| 目录 | 维护内容 |
|---|---|
| [client/](client/README.md) | 音乐手势、连续修改、绘图、离线测试和示例 |
| [server/](server/README.md) | SynthV 进程内的 MCP 服务与协议测试 |
| [tools/](tools/) | 供服务端测试和客户端实机示例共用的专用宿主启动器 |

独立原生 SDK 与研究工作区的已提交版本可通过本地 Git 分支 `archive/sv2-native-pre-product` 查看。项目使用范围见[合规说明](COMPLIANCE.md)。
