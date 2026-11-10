# 2.3.0 Frida 混合基线当前状态

状态：**未完成**。当前记录区分真实 2.3.0 纯 Frida 宿主证据、失败证据和未支持项，不把 ABI 命中、MCP 外壳或旧 bridge 记录当作业务 Full。

## 已验证

- 精确宿主为 Synthesizer V Studio 2 Pro 2.3.0，x64；运行时基址和模块列表已保存。
- 纯 Frida 业务路径不加载安装目录旧 sideload DLL、不连接旧 RPC、不使用桌面输入模拟。
- 当前运行时动态核对了 Lua 核心、脚本边界、`SV.getProject` binding、Document→Project 偏移以及 Project/Track/Group/Note getter。
- 真实脚本边界捕获了合法活动 `lua_State`、Lua stack/top 和 GUI 线程。
- 真实 `SV:getProject()` 读取了 Project、Track、Group reference 和 Note getter 数据。
- 官方 Note/NoteGroup/Project 路径和 UndoManager undo/redo/undo 有纯 Frida 证据。
- Python MCP 的协议边界、参数拒绝、真实 Project 读取和选定写入有通过记录。

证据和范围见：[ABI report](FRIDA_2_3_ABI_REPORT.md)、[lifecycle report](FRIDA_2_3_LIFECYCLE_REPORT.md)、[Full coverage](FRIDA_2_3_FULL_COVERAGE.md)。

## 仍未通过

- 当前 Project-open 动态候选的安全调用边界尚未关闭；已有真实退出码 `0xC00000FF` 和 GUI 调度阻塞证据，不能把副本打开写成通过。
- 当前测试样本的已通过 Project 读取包含空的主 Group note 列表；通过纯 Frida 业务写入创建音符并挂接到音轨的最新实现尚未取得新的 live host 证据。
- observer/UI 刷新和 dirty 的独立 2.3.0 证据不足；UndoManager count/cursor 不能替代完整 dirty/UI 证明。
- TypeScript runner 已实现，但尚未取得纯 Frida live host Full JSON。
- 275 项逐项台账已完整生成，当前为 22 passed、0 failed、253 unsupported；这不是 Full 通过。

## 失败和生命周期

- `document-open-dynamic-v5.json` 保存了真实宿主退出码和 Frida script destroyed 证据。
- `document-open-dynamic-v13.json` 保存了宿主仍为 `259 (STILL_ACTIVE)` 但 GUI 消息发送未返回的证据。
- fixture source/copy SHA-256 都记录为 `577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。
- 收尾前必须删除生成脚本、输出和工作区中的 `NUL`，再复核旧 DLL、宿主进程、fixture 和临时锁。

## 可复现命令

```powershell
C:\Python312\python.exe -X utf8 tools/pure_frida_mcp_python_full.py
cd sdk/clients/typescript
node test/pure_frida_mcp_full.mjs
python -X utf8 tools/build_pure_frida_full_report.py --fixture captures/pure-frida-2.3/sample-project-copy.svp --out captures/pure-frida-2.3/native-275-pure-frida-hybrid.json
```

在上述未支持范围和 TypeScript/observer/dirty/fixture-open 证据关闭前，不得调用 `goal_complete`。
