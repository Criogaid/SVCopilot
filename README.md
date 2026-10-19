# Synthesizer V 原生 SDK 与互操作验证工作区

本工作区包含 C SDK、共享 JSON 层、宿主内进程 adapter、离线 mock 和逆向分析材料。先前 AI 的说明已于 2026-10-18 归档，技术断言正在重新验证。

- [当前进度与待办](docs/PROGRESS.md)：已完成范围、未完成验收及下一步顺序。
- [当前验证台账](docs/REVALIDATION.md)：本轮证据、已发现缺口和适用范围。
- [历史归档](docs/archive/2026-10-18-inherited-records/README.md)：42 份原文及校验清单。
- [逐文件队列](docs/VALIDATION_QUEUE.md)：归档材料的复核状态。
- [会话接续](docs/SESSION_STATE.md)、[桥接边界](docs/BRIDGE_JSON.md)。

当前 129 个公开 C 函数已有 adapter 导出；符号齐全不等于行为全部通过。实机 ABI 核验保持暂停，已验证功能与剩余缺口见进度页。

C ABI 位于 `sdk/include/`，共享 JSON 位于 `sdk/core/`，两种 backend 位于 `sdk/backend/`，adapter 位于 `adapter/`。工作区 IDA MCP 配置为 [.codex/config.toml](.codex/config.toml)。

Git 维护源码、测试、配置和必要文档。[captures 与历史档案](docs/CAPTURE_STORAGE.md)默认保留在本地，不随核验批量提交。

旧 README 的[完整原文](docs/archive/2026-10-18-inherited-records/originals/README.md)已逐字节保存。操作约束见 AGENTS.md；历史技能中的技术结论仍需证据核查。
