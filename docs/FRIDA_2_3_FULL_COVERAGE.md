# 2.3.0 纯 Frida Full 覆盖报告

状态：**incomplete**。

## 275 项台账

最新逐项台账：[native-275-pure-frida-hybrid.json](../captures/pure-frida-2.3/native-275-pure-frida-hybrid.json)。

当前计数：

| 状态 | 数量 |
| --- | ---: |
| `passed` | 22 |
| `failed` | 0 |
| `unsupported` | 253 |
| 总数 | 275 |

台账本身已逐项生成，所有行都只有 `passed`、`failed` 或 `unsupported`，并保存 contract ID、Python/TypeScript 状态、输入边界、线程、ABI、调用链、原始结果字段、异常、before/final、fixture hash、cleanup、缺失证据和下一步。台账完整不等于 Full 通过。

## Python

Python MCP 选定宿主范围有通过证据：

- `initialize`
- `ping`
- `tools/list`（12 个结构化工具）
- 非法 pitch 边界拒绝
- 真实 Project/Track/Group reference 读取
- 官方 Note/NoteGroup/Project 写入和 undo/redo/undo

证据：[python-mcp-full-f2a7a20df8cc40ff86028a5ea3317cb7.json](../captures/pure-frida-2.3/python-mcp-full-f2a7a20df8cc40ff86028a5ea3317cb7.json)。

## TypeScript

TypeScript runner 已实现并通过 Node syntax check：[pure_frida_mcp_full.mjs](../sdk/clients/typescript/test/pure_frida_mcp_full.mjs)。它会实际请求非法输入、`project.read` 和 `note.write`，并要求写入结果含有音轨引用中的真实 Note。
最新 live 尝试保存了失败证据：[mcp-project-read-c3e47cae489349a9aed869789280692e.json](../captures/pure-frida-2.3/mcp-project-read-c3e47cae489349a9aed869789280692e.json) 和 [mcp-note-write-db5cb019802846fcbb5a88310826dba4.json](../captures/pure-frida-2.3/mcp-note-write-db5cb019802846fcbb5a88310826dba4.json)。两次都得到 `Lua result missing`，宿主保持 `259 (STILL_ACTIVE)`，没有伪造 TypeScript 通过。台账因此把 TypeScript 行记录为 `unsupported`。

## 范围缺口

以下类别当前没有足够的 2.3.0 纯 Frida 宿主证据：

- 完整 project-open/reload 和非空 fixture Note 读取；
- scalar/text/phoneme/attribute 的全矩阵；
- playback/mixer/time axis；
- voice/database；
- 创建、删除、生命周期和 stale handle；
- observer/notification、dirty 和 UI 刷新；
- TypeScript live host；
- 275 项中未到达的 253 项。

因此报告保留 `incomplete`，没有把旧 adapter、mock、历史 2.2.1 bridge 或静态方法表升级成当前宿主通过。
