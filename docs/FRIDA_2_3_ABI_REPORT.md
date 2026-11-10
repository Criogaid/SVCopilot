# 2.3.0 纯 Frida ABI 报告

状态：**部分通过，不能宣称 Full 完成**。

## 宿主身份

- 映像：`C:\\Program Files\\Synthesizer V Studio 2 Pro\\synthv-studio.exe`
- ProductVersion：`2.3.0`
- 架构：x64
- 运行时基址样例：`0x7ff68ce50000`
- 映像大小：`47538176`
- 业务路径没有加载安装目录旧 `dwmapi.dll`，模块中的 `dwmapi.dll` 是 Windows System32 版本。

## 解析方式

2.2.1 的 IDA 数据库、旧 adapter、旧 RPC 和旧固定地址只作为候选基线。当前脚本先验证候选序言，再从当前映像和运行时内存解析或核对地址；当前业务证据来自真实 2.3.0 PID。候选命中不能单独关闭 ABI 缺口。

当前动态核对到的边界包括：

- `lua_gettop`：当前模块内的 Lua stack 计算序言。
- `lua_pcallk`：当前保护调用边界。
- `SV.getProject` binding body：`0x7ff68d8804e8`（本次映像的运行时地址）。
- `getProject` body 指令中的 Document→Project 偏移：运行时解析为 `0x2AE8`。
- 当前脚本环境构造候选：`0x7ff68d832f10`。
- 当前脚本入口、刷新上下文、Project/Track/Group/Note getter 与 UndoManager 入口均保存了原始字节和命中序言。

证据：[runtime-resolver-live.json](../captures/pure-frida-2.3/runtime-resolver-live.json)、[runtime-resolver-script-startup.json](../captures/pure-frida-2.3/runtime-resolver-script-startup.json)、[business-probe-300s-v10.json](../captures/pure-frida-2.3/business-probe-300s-v10.json)。

## 活动 Lua 上下文

真实脚本入口曾捕获可重复的 `lua_State*`、stack holder、top pointer 和 `lua_gettop` 结果。代表性记录为：

- `lua_State`：`0x28867acf440`
- stack：`0x2886e3027c0`
- top pointer：`0x2886e302880`
- 结构计算 top：`10`
- 官方 `lua_gettop`：`10`

同一 GUI 线程还产生了 `SV.getProject()` binding 事件，随后由官方 Project/Track/Group/Note getter 读取真实宿主对象。证据：[entry-19-lua-stack-var-120s.json](../captures/pure-frida-2.3/entry-19-lua-stack-var-120s.json)、[business-probe-300s-v10.json](../captures/pure-frida-2.3/business-probe-300s-v10.json)。

## 已验证的业务边界

- 真实 `SV:getProject()`：通过。
- Project/Track/Group reference 读取：通过。
- Note getter 与 detached Note setter：通过。
- 官方 `Project:addNoteGroup`、`Project:newUndoRecord` 和 UndoManager undo/redo/undo：通过。
- Python MCP 的 `initialize`、`ping`、`tools/list`、参数拒绝、Project 读取和选定写入：有通过记录。

代表性证据：[mcp-project-read-6dd56e436ff44094abd331f8a8e12f94.json](../captures/pure-frida-2.3/mcp-project-read-6dd56e436ff44094abd331f8a8e12f94.json)、[mcp-note-write-07b44b609a544b44a91112473e56fbb9.json](../captures/pure-frida-2.3/mcp-note-write-07b44b609a544b44a91112473e56fbb9.json)、[project-library-history-300s-v1.json](../captures/pure-frida-2.3/project-library-history-300s-v1.json)。

## 当前 ABI 缺口

- 通过当前 scheduler 安全打开副本并继续在同一会话读取真实非空 Note 的路径尚未关闭。动态 Project-open 候选在直接调用时出现过真实 `0xC00000FF` 退出；另一轮在 GUI 回调内阻塞，均已保存失败证据。
- 当前 Windows Frida 后端拒绝对 `spawn()` 的挂起 PID注入；可复现路径是 resume 后 attach，早期 PID attach 也会错过部分一次性脚本 action。该限制不能被写成“早期注入已通过”。
- observer/UI 刷新和 dirty 的独立当前版本证据不足；UndoManager cursor/count 变化不能代替完整 dirty/UI 证明。

失败证据：[document-open-dynamic-v5.json](../captures/pure-frida-2.3/document-open-dynamic-v5.json)、[document-open-dynamic-v13.json](../captures/pure-frida-2.3/document-open-dynamic-v13.json)、[component-bootstrap-debug-v4.json](../captures/pure-frida-2.3/component-bootstrap-debug-v4.json)。
