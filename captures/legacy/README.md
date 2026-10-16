# captures/legacy/ — 已归档的中间产物

**归档日期**: 2026-10-16 · **原因**: 被 `captures/native-methods-complete.json`（全量 100% 覆盖、逐条验证）取代，或属一次性调试 dump。

**权威替代**: `native-methods-complete.json`（Lua 面方法→C 入口唯一权威）+ `synthv-unpacked-fixed.exe.i64`（IDA 数据库，58,859 函数）+ `docs/ARTIFACT_VERIFICATION.md`（校验台账）。

## 内容分类

| 类别 | 文件 | 状态 | 再生成方式 |
|---|---|---|---|
| 函数反汇编 dump（Capstone 线性） | `f-*.json`（~100 个，含 f-note_getPitch 等具名与 f-tmp* 临时） | ♻ 已被 IDA 数据库取代；其 func_va 与 catalog 一致性已验（台账 §7.6） | `tools/disas_function.py --at <VA>` |
| 注册器/流程 dump | `func-*.json`, `regsite-*.json`, `regwin-*.json`, `registration-disasm.json`, `f-rsv/f-rc` 等 | ♻ 同上 | `tools/disas_registration.py` |
| Invoker 参数编组分析 | `invoker-marshalling-full.json` | ♻ 结构结论已入主报告 §二 | `tools/extract_all_invokers.py` |
| 隐藏 API 早期手稿 | `hidden-api-decompiled.json` | ♻ 被 `all-21-hidden-apis-full.json`（保留在根目录）取代 | — |
| 绑定表旧版 | `lua-binding-tables.json` | ♻ 被 `lua-bindings-full.json`（根目录）取代 | — |
| 栈回溯/walk 中间态 | `w-*.json` | ♻ 调试用一次性 dump | — |

## 注意

- 本目录所有文件**不要手工编辑**（沿袭 captures/ 约定）；需要最新数据时用对应工具重生成。
- 这些文件在 2026-10-16 全库校验（台账 Wave A）中 VA 存在性全部通过后归档，不含虚假数据，仅是**过时/冗余**。
