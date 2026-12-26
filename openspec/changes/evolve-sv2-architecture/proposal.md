## Why

同一份演唱工程会经过代理、专用宿主、Lua、离线测量、制作记录和人工审批。风险在交接处：选中的宿主退出后下一笔写入可转到另一工程，导出启动失败也可能收走别人的进程；下游又可能对同一音符区间或同一份许可给出相反判断。单纯重排目录不能解决这些问题。

## What Changes

- A（P0，本轮实现）：把代理选择、会话调用与进程清理绑定到具体宿主。**BREAKING**：失效后必须显式重选；旧的纯数字记录不能单独授权接管存活的专用宿主；直接调用 `host_session.rpc` 不再猜测 28765。
- B、C（P0）：统一采集视图与时间坐标、统一制作证据与审批判断。
- D、E（P1）：消除 Python 业务循环依赖，收拢原生资源所有权并核对 Lua 写入契约。
- F、G（P2）：复用音频测量输入，建立离线架构检查和独立实机验收入口。
- 每阶段独立提交、独立验收；路线图不表示后续已实现，不引入新客户端、宿主工具、框架或后台服务。

## Capabilities

### New Capabilities

- `host-binding`：多宿主选择、会话隔离与任务清理。
- `architecture-boundaries`：跨层输入、审批、依赖方向、宿主互操作和验证边界。

### Modified Capabilities

无。本变更不修改原生 MCP 协议，也不替代制作流程已有规范。

## Impact

A 涉及 `tools/{sv_instances,sv_mcp_proxy,host_session,host,session,phrase_capture}.py`、`tools/audio/deliver.py`、`server/tests/live_check.py` 的线程池传参、离线测试与接入文档。B–G 的目标路径与迁移门槛见 design。保留 `sv_eval`、13 个原生工具、已有工程与交付格式。OpenSpec 不授权启动宿主、改歌、代听或批准定稿。
