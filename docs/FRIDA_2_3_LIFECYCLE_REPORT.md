# 2.3.0 纯 Frida 生命周期报告

状态：**部分通过，仍有未关闭的宿主生命周期缺口**。

## 测试边界

纯 Frida runner 使用精确宿主路径和独立测试副本；业务过程中不加载旧 sideload DLL，不连接旧 RPC，不使用桌面输入模拟。安装目录的旧 `dwmapi.dll` 在纯 Frida 测试前移出，宿主实际模块中的同名模块来自 Windows System32。

source fixture 与测试副本的 SHA-256：

`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`

测试副本：[sample-project-copy.svp](../captures/pure-frida-2.3/sample-project-copy.svp)。

## 已通过

- 精确宿主路径、ProductVersion 2.3.0、x64 和运行时映像基址均已保存。
- 无触发对照宿主保持存活，Windows exit code 为 `259 (STILL_ACTIVE)`。
- 真实 Lua context、GUI 线程、Project/Track/Group/Note 读取和官方写入均有 Frida 捕获。
- 官方 undo/redo/undo roundtrip 恢复 Project library count、UndoManager cursor 和最终内存模型。
- Python runner 的 MCP 协议边界和选定业务 Full 结果已保存。
- Frida session detach、精确宿主终止和临时输出清理路径已经实现。

代表性证据：[python-mcp-full-f2a7a20df8cc40ff86028a5ea3317cb7.json](../captures/pure-frida-2.3/python-mcp-full-f2a7a20df8cc40ff86028a5ea3317cb7.json)、[project-library-history-300s-v1.json](../captures/pure-frida-2.3/project-library-history-300s-v1.json)。

## 故障证据

- 直接调用当前 Project-open 候选导致宿主真实退出码 `0xC00000FF`，Frida script 被销毁。
- 另一条 GUI 调度实验在 `SendMessageTimeoutW` 后没有返回；宿主仍为 `259`，因此不能把连接中断当作崩溃。
- Windows Frida 后端对挂起 spawn PID拒绝加载 agent；`frida-early-pid-attach` 可以得到运行时脚本，但仍可能错过宿主一次性 action/setup。

证据：[document-open-dynamic-v5.json](../captures/pure-frida-2.3/document-open-dynamic-v5.json)、[document-open-dynamic-v13.json](../captures/pure-frida-2.3/document-open-dynamic-v13.json)、[direct-early-fallback-debug.json](../captures/pure-frida-2.3/direct-early-fallback-debug.json)。

## 收尾检查

- 最后一次纯 Frida 运行后旧安装目录 DLL 保持隔离状态；不存在旧业务 RPC 端口依赖。
- source fixture SHA 保持不变。
- Frida reports 保存宿主 PID、模块列表、基址、线程、异常、退出码和 cleanup 状态。
- 当前收尾检查已确认 Codex 临时脚本、纯 Frida MCP 临时输出和工作区 `NUL` 均已清理；安装目录旧 adapter 保持隔离。

## 未关闭

- 副本打开后真实非空 track/group/note 读取的安全官方入口。
- observer/UI 刷新和 dirty 的独立证明。
- TypeScript live host Full 结果。
- 275 项全部 native contract 的真实支持矩阵；当前台账完整但只有 22 项有 Python 当前宿主通过证据。
