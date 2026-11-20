# SV Copilot

SV Copilot 让 AI 助手帮你操作 Synthesizer V Studio 2。你可以直接说“先检查这段主唱，再给我一个更自然的修改方案”，不用记工具名，也不用先学调声。

它可以读取音符、歌词和参数，提出修改方案，先预演，再由你确认是否写入工程。AI 听不到声音，最终好不好听仍由你判断。

想一边看图一边改音高，可以在钢琴卷帘选中一句，依次对 AI 说“末音轻轻下滑”“晚一点，幅度减半”“给首音加个短上滑”。每次写入后，原型都会返回控件读回对照图。[可视音高原型的启动方法与三张实机图](examples/visual-pitch/README.md)

## 准备

需要：

- Windows
- Synthesizer V Studio 2 Pro
- 支持 MCP 的 AI 客户端
- Node.js 22 或更高版本
- Git

不知道有没有安装 Node.js 和 Git，可以在 PowerShell 运行：

```powershell
node --version
git --version
```

命令不存在时，用 Windows 自带的 `winget` 安装：

```powershell
winget install --id OpenJS.NodeJS.LTS -e
winget install --id Git.Git -e
```

安装后关闭 PowerShell，再重新打开。`node --version` 显示的第一个数字必须不小于 `22`。

## 安装 SV Copilot

打开 PowerShell，整段复制执行：

```powershell
$svBase = Join-Path $env:APPDATA "Dreamtonics\Synthesizer V Studio 2"
$repo = Join-Path $svBase "SVCopilot"
$scriptDir = Join-Path $svBase "scripts\SV Copilot"

git clone https://github.com/Criogaid/SVCopilot.git $repo
New-Item -ItemType Directory -Path $scriptDir -Force | Out-Null
Copy-Item (Join-Path $repo "staging\StartSynthVCopilotPipe.lua") `
  (Join-Path $scriptDir "StartSynthVCopilot.lua") -Force

Set-Location (Join-Path $repo "server")
npm install
```

安装完成后，运行下面这行，记下显示的完整路径：

```powershell
(Resolve-Path (Join-Path $repo "server\dist\index.js")).Path
```

## 配置 AI 客户端

不同客户端的菜单名字不完全一样，但操作都是：

1. 打开 AI 客户端的 **Settings**。
2. 找到 **MCP**、**Tools** 或 **Extensions**。
3. 选择 **Add server** 或 **Add custom MCP server**。
4. 名称填写 `sv-copilot`。
5. Command 填写 `node`。
6. Arguments 依次填写 `--enable-source-maps` 和上一节得到的完整路径。
7. 保存并重启 AI 客户端。

如果客户端要求直接填写 JSON，使用：

```json
{
  "mcpServers": {
    "sv-copilot": {
      "command": "node",
      "args": [
        "--enable-source-maps",
        "C:\\Users\\你的用户名\\AppData\\Roaming\\Dreamtonics\\Synthesizer V Studio 2\\SVCopilot\\server\\dist\\index.js"
      ]
    }
  }
}
```

把 `你的用户名` 换成自己的 Windows 用户名。JSON 中的反斜杠必须写成 `\\`。

如果设置里完全找不到 MCP、Tools 或自定义服务器入口，说明这个客户端不能直接使用 SV Copilot，需要换一个支持 MCP 的客户端。

## 每次使用

1. 打开 Synthesizer V Studio 2 和要编辑的工程。
2. 先保存工程，重要工程建议另存一个副本。
3. 启动配置好 SV Copilot 的 AI 客户端。
4. 在 SynthV 中点击 **Scripts → Rescan**。
5. 点击 **Scripts → SV Copilot → Start SV Copilot (pipe)**。
6. 对 AI 说：“检查 SV Copilot 连接。”连接正常时会得到 `pong`。

## 可以直接这样说

- “只分析当前选中的主唱，不要修改。”
- “检查歌词、节奏和音高，告诉我最明显的问题。”
- “让这段演唱自然一点，幅度保守，先给 dry-run。”
- “给长音加轻微颤音，短音不要加，先预演。”
- “播放这段让我试听，结束后恢复播放位置和临时独奏。”
- “我确认方案，提交修改。”

不确定怎么描述时，只要说清楚三件事：改哪一段、想要什么感觉、是否允许写入。

## 修改工程时要记住

- 先让 AI 做 `dry-run`。它只展示计划，不写工程。
- 看清目标范围和修改摘要后，再确认提交。
- 一次高层修改通常只占一个用户 Undo，发现不满意可以撤销。
- 不要自动重试 `outcome_unknown`、`partial` 或恢复失败。出现这些状态时先停止，让 AI 重新读取工程并确认实际结果。
- AI 可以控制试听，但听不到声音。自然度、咬字、音色和情绪必须由你自己听。

## 开发与维护

日常音乐编辑使用 `sv_read`、`sv_plan`、`sv_edit`；和声目标可用 `sv_edit` 的 `clone_track` 从现有模板准备。基本试听保留 `sv_audition` 的 `start/get/stop/restore`，自动 A/B 编排已移除。

`sv_maintenance` 集中官方 API 的 `search_api/describe_api/root/call/index/free`，参数仍由 `sv_describe` 发现。它在工具目录中可见，是明确的开发维护边界，不是权限隔离或另一套运行模式。原 `sv_raw` 与 `run` 工作流已移除，没有兼容别名。

例如先以 `sv_maintenance` 调用 `{"operation":"search_api","arguments":{"query":"getFileName"}}`，再查 `describe_api` 的 `{"class":"Project","method":"getFileName"}`；`root` 返回的完整带 epoch 句柄可传给 `call`，用完通过 `free` 释放。保持宿主原生索引和参数类型，重连后重新获取句柄。

原始 `call` 可以写入，但不提供音乐事务的 dry-run、Undo 分组、读回验证、回滚或 Context 自动失效保证。不要自动重试不确定的写入；任何原始写入或不确定结果后重新捕获 Context，不能继续使用旧快照。

Retry eligibility follows the transaction status. Error details for phrase, curve, and pitch-control edits do not carry a separate retry flag; an uncertain write must be inspected before further edits.

MCP 曲线请求的比例定位统一写为 `{"position":"ratio","ratio":0.5}`；旧 `{"position":{"ratio":0.5}}` 写法不再自动转换，会在调用编辑器前返回 `INVALID_ARGUMENTS`。以 `sv_describe` 返回的完整 schema 为准。

Quantization keeps captured, unselected neighbours unchanged. A batch that would overlap a deferred neighbour is rejected before sealing; select a smaller set that keeps dependent adjacent changes in one transaction.

Plans with partial strength or maximum swing reject automatic continuation above the [note patch limit](server/src/domains/notes/note-patch.ts). Select smaller note sets and apply each selection once; repeating these settings can move already-processed notes again.

Range snapshots enforce context and total byte quotas after assembling captured data and cached pages. `CONTEXT_CAPACITY_EXCEEDED` means the capture cannot fit; request a smaller range or fewer data categories.

Quantize and harmony `perNote` responses are capped; summaries cover all selected notes. Sealed plans contain the current executable batch, without a full per-note review. Select a smaller note set to inspect omitted notes.

Harmony `sustain` uses the first eligible source lyric after the target offset. Source notes skipped before that offset do not consume the lyric. Harmony `perNote` and conflict entries identify the source note with its zero-based group index in `sourceNoteId`.

## 常见问题

### 找不到 SV Copilot 脚本

重新执行安装命令中的 `Copy-Item`，然后在 SynthV 点击 **Scripts → Rescan**。

### 连接检查没有返回 pong

确认：

1. AI 客户端已经重启并加载 MCP 配置。
2. SynthV 中已经运行 **Start SV Copilot (pipe)**。
3. MCP 配置里的 `server\dist\index.js` 路径真实存在。

也可以在仓库的 `server` 目录运行：

```powershell
npm run doctor
```

### npm install 或启动时报 Node 错误

再次运行 `node --version`，确认是 Node.js 22 或更高版本，然后在 `server` 目录重新运行 `npm install`。

### AI 找不到声库或不能导出音频

SynthV 官方脚本接口不提供完整声库列表，也不提供音频渲染。请在 SynthV 界面中选择声库并手动导出音频。

### 有些高级音高修改不能使用

SV Copilot 会在证据不足时拒绝修改，不会猜测宿主行为。让 AI 换用它明确支持的 `pitchDelta` 方案，并先做 dry-run。

## 更新

在 PowerShell 中运行：

```powershell
Set-Location "$env:APPDATA\Dreamtonics\Synthesizer V Studio 2\SVCopilot"
git pull
Set-Location server
npm install
```

如果桥接脚本有更新，再执行一次安装部分的 `Copy-Item`，然后在 SynthV 中 Rescan。

## 开发者命令

以下命令都从 `server` 目录运行：

```powershell
npm test
npm run smoke:mcp
npm run doctor
```

第三方依赖和许可证见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
