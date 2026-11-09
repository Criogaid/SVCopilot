# 2.3.0 Frida 混合基线当前状态

状态：未完成。本文记录当前实机证据，不把 ABI 命中、MCP 外壳或离线 dump 当成业务通过。

## 已验证

- 精确宿主：`C:\Program Files\Synthesizer V Studio 2 Pro\synthv-studio.exe`，ProductVersion `2.3.0`。
- 当前运行时基址：`0x7ff68ce50000`，映像大小 `47538176`，架构 `x64`。
- 纯 Frida 运行时模块中只有宿主和 System32 的 `dwmapi.dll`；安装目录旧 sideload DLL 在测试期间移出，测试结束已恢复。
- 当前 Lua 核心动态签名命中：`lua_gettop`、`lua_settop`、`lua_pcallk`。
- 当前 `SV.getProject` binding body 唯一命中：`0x7ff68d8804e8`；从当前指令位移动态解析得到 `Document` 的当前字段偏移 `0x2AE8`。
- 当前脚本环境构造函数唯一命中：`0x7ff68d832f10`。
- source fixture 与字节副本 SHA-256 均为 `577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。
- 当前宿主在测试结束时保持存活，未记录退出码；Frida 会话已 detach。
- 当前只读 command registration 捕获到动态 id `5` 的脚本 action：注册入口为当前映像 `0x8e4ae0`，脚本 action vtable 为当前基址加 `0x14f01d0`；该记录来自真实主线程，未调用旧 adapter 或 RPC。
- 使用真实脚本 action 的原始 context 和动态 command-table 指针，通过官方 command dispatcher 做过一次显式研究调用；宿主保持存活但未进入 `script_manager_load`、脚本 entry 或 Lua binding，不能算业务执行。
- 直接在脚本刷新回调中重入 manager 或 command dispatcher 的多次受控实验均以退出码 `0xC00000FF` 终止宿主；无触发对照的退出码为 `259 (STILL_ACTIVE)`。这些是失败/故障证据，不是通过证据。

证据：

- [runtime-resolver-live.json](../captures/pure-frida-2.3/runtime-resolver-live.json)
- [runtime-resolver-script-startup.json](../captures/pure-frida-2.3/runtime-resolver-script-startup.json)
- [pure_frida_runtime_resolver.py](../tools/pure_frida_runtime_resolver.py)
- [command-register-v1.json](../captures/pure-frida-2.3/command-register-v1.json)
- [script-action-setup-v2.json](../captures/pure-frida-2.3/script-action-setup-v2.json)
- [command-dispatch-trigger-corrected-v2.json](../captures/pure-frida-2.3/command-dispatch-trigger-corrected-v2.json)
- [command-dispatch-trigger-corrected-v3.json](../captures/pure-frida-2.3/command-dispatch-trigger-corrected-v3.json)

## 尚未通过

当前纯 Frida attach 在空白宿主启动窗口没有观察到 `lua_gettop`、`lua_pcallk`、`envCtor` 或 `SV.getProject` 事件，`lua_State` 数量为零。使用临时 Lua 文件验证了宿主不会在启动阶段自动执行 `scripts` 目录中的文件；临时文件已删除。

因此当前没有以下强证据：

- 活动 `lua_State` 和可复用脚本环境；
- 真实 `SV.getProject()` 返回值；
- 真实 project/track/group/note 读取；
- 官方 setter/transaction 写入；
- observer/UI 刷新、dirty、undo/redo；
- Python/TypeScript 纯 Frida Full；
- 275 项真实宿主逐项通过/失败覆盖。

275 项台账已逐项生成，但当前 275 项全部是 `unsupported`，没有把它误报为 Full：

- [native-275-pure-frida.json](../captures/pure-frida-2.3/native-275-pure-frida.json)
- [create_frida_coverage_report.py](../tools/create_frida_coverage_report.py)

## 可复现命令

```powershell
C:\Python312\python.exe -X utf8 tools/pure_frida_runtime_resolver.py --disable-adapter --seconds 10 --out captures/pure-frida-2.3/runtime-resolver-live.json
C:\Python312\python.exe -X utf8 tools/create_frida_coverage_report.py --evidence captures/pure-frida-2.3/runtime-resolver-live.json --out captures/pure-frida-2.3/native-275-pure-frida.json
```

## MCP 传输
- `tools/pure_frida_mcp.py` 已提供 `initialize`、`ping`、`tools/list`、`tools/call`，并暴露结构化 host/context/project/transaction 工具。
- 已在无安装目录旧 adapter 的精确 2.3.0 PID 上验证 `initialize`、`tools/list`、`host.context_status` 和 `project.read` 的 stdio 行为；后两者如无真实上下文会明确返回 `unsupported`，不会伪造业务结果。
- MCP 源码：[pure_frida_mcp.py](../tools/pure_frida_mcp.py)。
## 当前缺口

下一条合规路径必须在不使用桌面输入、旧 adapter、旧 RPC 或旧固定地址的前提下，动态进入官方脚本加载边界，捕获真实 `lua_State` 和当前 `Document`，然后再执行真实 `SV.getProject()` 与官方事务。没有这条运行时证据之前，不得调用 `goal_complete`。
官方脚本资料只记录通过宿主 Scripts 菜单、脚本面板或快捷键进入脚本；未发现 2.3.0 的无界面 CLI 脚本执行入口。当前 Frida 观察已能定位脚本 action 注册，但主动从外部回调触发会破坏宿主状态，必须等待合法宿主脚本事件或补充当前版本的安全调度边界。
