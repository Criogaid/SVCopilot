# 宿主内嵌原生 MCP 架构设计方案 (In-Process Native MCP Server)

**核心命题**: 既然已经实现了 DLL 劫持与 In-Memory Hook，为什么还要通过外部 Python/Node 守护进程跨进程中转？**直接在 `version.dll` 内置原生 MCP (Model Context Protocol) 服务端，将 Synthesizer V Studio 2 直接变成一个自治的 AI MCP 节点！**

---

## 一、架构对比：传统外挂链路 vs 原生 In-Process MCP

### 传统多层中转架构（冗余、脆弱、高延迟）
```
┌─────────────────┐
│ Claude / Cursor │
└────────┬────────┘
         │ MCP JSON-RPC (stdio)
         ▼
┌─────────────────┐
│  Python 守护进程 │
└────────┬────────┘
         │ 命名管道 / 磁盘文件轮询
         ▼
┌─────────────────┐
│  version.dll    │ (宿主外部注入)
└────────┬────────┘
         │ Lua 栈 / C++ 包装
         ▼
┌─────────────────┐
│ SV2 宿主音轨与UI │
└─────────────────┘
```
* **缺陷**: 4 个进程协作；存在管道读写、文件锁竞争、编码转义；一旦某个中转进程崩溃全链路瘫痪；操作延迟在 100~300ms。

---

### 原生 In-Process MCP 架构（一步直达，极简优雅）
```
┌─────────────────────────────────┐
│       Claude / Cursor / Pi      │
└────────────────┬────────────────┘
                 │ 直接 HTTP / SSE / Streamable HTTP (http://127.0.0.1:28765/sse)
                 ▼
┌───────────────────────────────────────────────────────────┐
│  Synthesizer V Studio 2 宿主进程 (synthv-studio.exe)       │
│                                                           │
│  ┌─────────────────────────────────────────────────────┐  │
│  │  version.dll (内置嵌入式 Micro-MCP Server)           │  │
│  │                                                     │  │
│  │  • 轻量 HTTP/SSE 监听线程 (端口 28765)              │  │
│  │  • cJSON 单文件解析器                               │  │
│  │  • 线程安全派发器 (MessageManager 调度)              │  │
│  └───────────┬─────────────────────────┬───────────────┘  │
│              │ 直接内存指针 (<0.1ms)   │ 虚函数直调       │
│              ▼                         ▼                  │
│     ┌─────────────────┐       ┌─────────────────┐         │
│     │ C++ 原生宿主对象 │       │ Lua 5.4 虚拟机  │         │
│     │ (Project, Track)│       │ (内置扩展模块)  │         │
│     └─────────────────┘       └─────────────────┘         │
└───────────────────────────────────────────────────────────┘
```
* **核心优势**:
  1. **零外部中间件**: 用户不需要启动任何 Python 或 Node 脚本，开开 SV 即可被 AI 操控；
  2. **微秒级响应 (延迟 < 0.2ms)**: 没有跨进程 IPC 序列化损耗，指令直通内存；
  3. **内存级全量视野**: 原生直接访问 解壳二进制（-fixed 98MB）中的全部 21 个隐藏 API，甚至直接读取音轨波形、实时走带和全量未公开类；
  4. **单文件交付**: 只需将一个 ~50KB 的 `version.dll` 放置在安装目录，永久生效。

---

## 二、MCP 协议端点与能力设计 (Protocol Surface)

`version.dll` 内部监听 `http://127.0.0.1:28765/sse`（或 Streamable HTTP / WebSocket），向 LLM 暴露全套标准 MCP 特性：

### 1. 核心 MCP Tools（操作原语）
* **`sv_get_project_summary`**:
  * 返回工程全部音轨、歌手、音符组、播放头时间秒数与走带状态（调用 `0x140ba0500` / `0x140b95260`）。
* **`sv_navigate_view`**:
  * 入参: `{ trackIndex: number, groupIndex?: number }`
  * 直接调用已逆向的 `0x140b96010` (`setCurrentGroup`) 与 `0x140b964f0` (`setCurrentTrack`)，瞬间将用户屏幕焦点对准目标段落。
* **`sv_update_track_mixer`**:
  * 入参: `{ trackIndex: number, fxParams: object }`
  * 直接调用 `0x140ba42a0` (`setFxParams`)，修改 4 大效果器（空间声像、EQ、压缩器、混响）。
* **`sv_switch_singer`**:
  * 入参: `{ trackIndex: number, singerName: string }`
  * 突破沙箱封锁，直接在 C++ 层面调用原生声库加载器，热切换目标轨道的声库！
* **`sv_transport_control`**:
  * 入参: `{ action: "play" | "pause" | "stop" | "seek" | "loop", seconds?: number }`
  * 直接调用 `0x140b94d60` / `0x140b95xxx`。
* **`sv_batch_edit_notes`**:
  * 入参: `{ trackIndex: number, groupIndex: number, notes: array }`
  * 在单次 `Project::newUndoRecord`（`0x140ba1370`）包裹内批量写入，保证用户一次 `Ctrl+Z` 完美撤销。

### 2. 实时 MCP Resources（资源上下文）
* `synthv://project/current`: 返回当前工程的实时完整 JSON 拓扑。
* `synthv://mixer/active`: 返回当前混音器 DSP 实时参数。
* `synthv://playback/status`: 实时走带指针与状态。

### 3. MCP Prompts（预设交互模板）
* `tune_selected_notes`: "分析当前焦点 NoteGroup 中的歌词发音与音高走势，自动优化张力与气音参数"。
* `mix_track_fx`: "根据曲风为当前音轨智能匹配合适的 EQ 与空间混响参数"。

---

## 三、工程实现关键技术路径

### 1. 极简网络协议栈选择（保持 DLL 极度轻量）
* 使用单头文件 C 语言 HTTP/SSE 库（例如嵌入式成熟的 `mongoose.c` 或 150 行基于原生 `ws2_32.dll` 的轻量 SSE 服务器）；
* JSON 编解码：使用单文件 [`cJSON.c`](https://github.com/DaveGamble/cJSON)；
* 整体编译出来的 `version.dll` 体积仅在 **50KB ~ 120KB** 之间。

### 2. 线程安全与 UI 同步 (UI Thread Synchronization)
* **避坑要点**: HTTP 请求来自于独立背景线程，而 Synthesizer V 的工程数据树在 GUI 主线程上维护。若直接跨线程读写 C++ 指针，会导致 UI 渲染撕裂或竞争奔溃。
* **解决方案**:
  `version.dll` 拦截时获取宿主主窗口句柄 `HWND`，将 MCP Tool 请求通过 `PostMessage(hWnd, WM_SV_DISPATCH, ...)` 或 JUCE 的 `callFunctionOnMessageThread` 派发至主线程执行，出参通过条件变量同步等待返回。

---

## 四、最终用户配置体验

用户或开发者在 `Claude Desktop` 或 `Cursor` 的 MCP 配置文件中，只需添加简单的一行：

```json
{
  "mcpServers": {
    "synthesizer-v": {
      "url": "http://127.0.0.1:28765/sse"
    }
  }
}
```

**开机即用**:
1. 用户启动 Synthesizer V Studio；
2. 宿主自拉起内置 MCP 服务端，端口 `28765` 自动就绪；
3. 打开 Claude 或 Cursor，AI 即可直接与当前的数字音频工作站对话协同！
