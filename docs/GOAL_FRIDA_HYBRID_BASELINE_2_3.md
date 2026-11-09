# Goal Prompt：Frida 动态定位 + 少量静态基线的 2.3.0 宿主适配

## 使用方式

将本文档作为 `/goal` 的目标数据读取。必须禁止 subagent；所有调查、实现、测试、修复和提交由当前 agent 完成。

本目标建立在 [GOAL_PURE_FRIDA_MCP_2_3.md](GOAL_PURE_FRIDA_MCP_2_3.md) 的完整验收标准上。本文档规定实现路线，不降低原验收门槛。两份规范冲突时，以更严格的要求为准。

## 目标

针对当前安装的 Synthesizer V Studio 2.3.0，交付一套真正可执行宿主业务的纯 Frida MCP。适配采用“少量静态基线 + 当前版本动态解析 + 真实宿主合同验收”的方式：

- 2.2.1 的 IDA 数据库、旧 adapter、旧 SDK live backend、旧 RPC 和旧固定地址只能作为历史参考，不得进入 2.3.0 业务路径。
- 业务合同、MCP wire contract、参数验证和验收报告保持版本无关。
- Lua 核心、脚本环境、binding、对象和事务 ABI 必须从当前 2.3.0 运行时动态解析或动态验证。
- Frida 只提供受限的当前宿主能力，不提供任意地址调用、任意内存读写或绕过验证的通用接口。
- 不得把“找到地址”“启动 Frida”“挂钩函数”“MCP 协议可用”或“读取 dump”当作完成。

最终必须在真实 2.3.0 宿主中获得活动 `lua_State` 和宿主脚本上下文，执行真实 `SV.getProject()`，读取真实 project/track/group/note，并完成官方事务写入、通知、dirty、undo/redo、恢复和 Full 覆盖。

## 设计路线

### 版本无关业务合同

先固定业务层合同，再实现 2.3.0 host resolver。业务层只能依赖结构化能力：

- `host.identity`
- `host.context.status`
- `project.read`
- `track.read`
- `group.read`
- `note.read`
- `note.write`
- `transaction.undo`
- `transaction.redo`
- `host.final_state`
- `host.cleanup`

业务层不得出现 2.2.1 地址、Document 偏移、旧 vtable、旧 RPC 端口或旧 DLL 导出名。每个 host resolver 自己负责把当前版本的 ABI 转换成这些业务能力。

### 少量静态基线

静态基线只用于生成当前版本的候选解析规则和验证约束，不直接当作当前宿主事实。至少包含：

- Lua 核心函数的指令签名和调用约定。
- 脚本环境构造、执行和结束的候选结构。
- binding 注册表、method closure、CallContext、Var 和 wrapper 的结构线索。
- `SV.getProject`、`SV.getPlayback` 等 root binding 的候选调用路径。
- Document、Project、Track、Group、Note 的最小访问范围和父子关系线索。
- GUI/main thread、官方 setter、transaction、undo/redo 的候选入口。

每条基线必须标记来源版本、适用范围、解析规则和置信度。旧版本事实不得直接写成当前版本常量。当前版本证据必须包含运行时地址、当前模块基址、原始字节或签名命中、调用线程、参数布局、成功/失败结果和保存位置。

### Frida 早期注入

纯 Frida MCP 使用精确宿主路径和精确 PID。优先采用 `spawn()`：

1. 以 `CREATE_SUSPENDED` 等效方式启动宿主。
2. 在主线程执行前注入 resolver。
3. 动态解析当前主模块和 Lua 入口。
4. 安装受限的脚本边界和上下文观察器。
5. 验证模块列表中没有旧业务 DLL。
6. 只在解析和验证完成后 resume 宿主。

如果 spawn 在当前环境不可用，可以采用精确 PID 的最早 attach，但必须记录 attach 时间、宿主启动时间、模块状态和是否错过初始化。不得用旧 adapter 维持宿主后再把结果称为纯 Frida。

### 活动 Lua 上下文

必须通过真实运行时证据获得并验证：

- 合法 `lua_State*`；
- 脚本环境或等价宿主上下文；
- 当前宿主的 GUI/main thread；
- Lua stack、状态和生命周期；
- 上下文对应当前 PID 和当前 2.3.0 映像；
- 结束、异常和宿主退出后的清理行为。

优先从真实脚本边界捕获 `lua_State*`，例如宿主的 source runner、Lua C API 边界或 binding invoker。不得只扫描一个看起来像 Lua 的指针。至少要验证 Lua state 的结构特征、调用线程、stack 行为和可重复性。

不能依赖“自己构造的假 environment”代替活动脚本上下文。若需要建立短生命周期的执行环境，必须证明该环境使用当前宿主合法构造函数、当前 Document、当前 observer/生命周期，并且不绕过宿主线程和异常清理。

### 真实业务调用

获得活动上下文后，至少执行以下真实调用：

```lua
local project = SV.getProject()
```

或当前宿主实际支持的等价调用形式。结果必须来自宿主对象，不能来自 fixture JSON、MiniDump 中的预写字符串、恢复文件或人工填充数据。

至少读取：

- project 身份或文件名；
- track 数量和至少一个 track 属性；
- group/reference 关系；
- 至少一个真实 note 的 pitch、onset 或 duration。

读取结果必须同时保存：

- Lua/宿主原始结果；
- Frida MCP 结构化结果；
- fixture 独立预期；
- before/final 状态；
- 当前线程和上下文身份。

## 写入与事务

至少完成一项官方宿主事务写入，优先选择已有 Lua 官方 setter，例如 note scalar 或 note text。写入必须满足：

- 使用当前宿主官方 setter 或官方 transaction 路径；
- 在正确 GUI/main thread 执行；
- 参数在 MCP 边界结构化验证；
- 非法边界被拒绝，不静默 clamp；
- 错误返回包含字段、规则和允许形式；
- 真实 observer/notification 被观察；
- dirty 状态发生正确变化；
- undo 恢复原状态；
- redo 恢复修改状态；
- 写入失败保持原状；
- 不写源 fixture；
- 结束后内存模型、项目状态、文件和宿主会话恢复。

禁止用 raw field write 伪造 setter、dirty、通知或 undo。禁止在 Frida worker 线程直接调用 GUI 专属函数。禁止用旧 adapter 导出、旧 RPC 或旧 C SDK 包装当前写入。

## MCP 交付

交付 stdio MCP，必须支持：

- `initialize`
- `ping`
- `tools/list`
- `tools/call`

至少提供以下结构化工具：

- `host.identity`
- `host.abi_status`
- `host.context_status`
- `project.read`
- `track.read`
- `group.read`
- `note.read`
- `note.write`
- `transaction.undo`
- `transaction.redo`
- `host.final_state`
- `host.cleanup`

MCP 工具不得暴露任意地址、任意内存读写、任意 NativeFunction 或字符串拼接式 Lua 执行入口。所有扫描范围、事件数量、响应大小、执行超时和异常传播都必须有界。

## Full 覆盖

将现有 275 项 native contract 逐项映射到纯 Frida MCP。每一项只能是：

- `passed`
- `failed`
- `unsupported`

不得用旧 adapter、mock、方法名存在、符号存在、静态函数体或协议响应替代真实宿主验证。

每项记录：

- contract ID 和方法名；
- Python 结果；
- TypeScript 结果；
- 输入和验证边界；
- 当前线程；
- 当前 ABI 解析记录；
- 调用链；
- 原始宿主返回；
- 异常和退出证据；
- before/final 状态；
- fixture hash；
- cleanup 结果；
- `failed` 的复现条件和影响；
- `unsupported` 缺失的 ABI 证据和下一步。

Full 必须覆盖：

- Python client；
- TypeScript client；
- project/track/group/reference/note 读取；
- scalar/text/phoneme/attribute；
- playback/mixer/time axis；
- voice/database；
- 创建、删除和生命周期；
- 参数边界和错误；
- stale handle；
- reload；
- observer/notification；
- dirty；
- undo/redo；
- session cleanup；
- 宿主存活、退出和故障检测。

## Fixture 与生命周期

只使用 source project 的字节副本。测试前记录：

- 源文件 SHA-256；
- 副本 SHA-256；
- 项目身份；
- project/track/group/note before 快照；
- history、dirty、observer 和 session 状态；
- 宿主 PID、创建时间、路径、ProductVersion、模块列表和映像基址。

测试后必须验证：

- 源 fixture SHA 不变；
- 副本按要求恢复；
- 内存模型恢复；
- history/dirty 恢复；
- observer/session/Frida script 清理；
- 宿主存活或有真实退出码；
- 没有遗留锁、临时脚本、probe 或旧业务 DLL；
- 连接断开不能单独当作崩溃证据。

## 禁止提前完成

以下任一情况都不能调用 `goal_complete`：

- 只有动态地址或静态签名；
- 只有 ABI 扫描器；
- 只有 MCP 协议响应；
- 只有函数挂钩事件；
- 没有活动 `lua_State`；
- 没有真实 `SV.getProject()`；
- 没有真实 project/track/group/note 读取；
- 只能读不能写；
- 没有官方 setter/transaction；
- 没有 observer、dirty 或 undo/redo；
- 使用旧 DLL、旧 adapter、旧 RPC、旧固定地址或桌面输入；
- 只跑 mock、fixture 或离线 dump；
- 只完成部分 275 项却宣称 Full；
- 修改源 fixture；
- 宿主退出但没有退出码和故障证据；
- 没有恢复和清理报告；
- 没有 Python/TypeScript Full 结果；
- 没有可审阅提交。

## 必须交付

- 纯 Frida stdio MCP；
- 2.3.0 host resolver；
- 少量静态基线和当前版本适用性报告；
- 早期注入和宿主身份报告；
- 活动 Lua context 获取与验证报告；
- 真实 `SV.getProject()` 读取报告；
- project/track/group/note 读取报告；
- 至少一项官方写入、observer、dirty、undo/redo 报告；
- Python Full runner；
- TypeScript Full runner；
- 275 项逐项覆盖报告；
- fixture/lifecycle/cleanup 报告；
- ABI、失败、unsupported 和剩余缺口报告；
- 可复现命令；
- 独立 Conventional Commit。

## 完成条件

只有在当前 2.3.0 宿主中有强证据证明真实活动 Lua context、真实 `SV.getProject()`、真实 project/track/group/note 读取、至少一项官方事务写入、正确线程、参数验证、错误返回、observer、dirty、undo/redo、fixture 恢复、Python/TypeScript Full、275 项逐项状态、宿主清理和所有报告均完成，并且业务路径没有使用旧 DLL、旧 adapter、旧 RPC、旧固定地址或 UI 输入时，才允许调用 `goal_complete`。
