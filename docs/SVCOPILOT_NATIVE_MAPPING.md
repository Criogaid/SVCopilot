# SVCopilot ↔ 原生 SDK 对账账本（2026-10-17）

> 主线第 1 步交付物。SVCopilot 侧数据源：`server/src` 全量 grep（`method:` 字面量 + domains/context/execution 方法名常量）。
> 权威方法映射底表：`captures/native-methods-complete.json`（368+246）。

## 架构事实
SVCopilot 不走固定方法表 —— 它经**通用 handle 桥**（`call({handle, method, args})` / `index({handle, field})` / `roots()` / `bulk()`）动态调用宿主 Lua 面。迁移 = 把这些动态调用改为原生 RPC。

## 对账表（按 SVCopilot 实际调用频次排序）

### ✅ 已覆盖（原生 RPC 可直接替换，~20 方法 / 调用权重 ~85%）
| SVCopilot 依赖（调用次数） | 原生替代 | 备注 |
|---|---|---|
| getNumNotes(18)/getNote(13)/getPitch(12)/getOnset(18)/getDuration(15)/getLyrics(16) | `sv_get_notes` | 批量读，ref=-1 主组 / ≥0 数组 |
| addNote(6) | `sv_add_notes` | 宿主 addNote 核心 0x140C12840 |
| setPitch(5) | `sv_set_pitch` | §14 管线（host-exact undo） |
| getTrack(15)/getNumTracks(9) | `sv_get_project_info` + 寻址参数 | |
| getGroupReference(13)/getNumGroups(7)/getTarget(16) | ref 参数寻址 + `sv_track_add_main_ref` | 数组分支已激活（§15） |
| getVoice(8) | `sv_get_voice` | 含 vocalMode |
| setVoice/setSinger | `sv_set_voice`/`sv_set_singer`/`sv_set_track_singer` | 门禁6 |
| newUndoRecord(16) | `sv_new_undo_record` | commit 计数点 |
| undo/redo | `sv_undo`/`sv_redo` | 门禁5 |
| getPlayhead(6)/getStatus(8)/play/pause/seek | `sv_playback_*` | |
| blick/second 换算(46) | 纯公式 quarterBlick=705600000 | 可在 TS 侧做，免 RPC |

### ❌ 缺口（按实现难度分层）
**A 层 —— 积木已破译/裸读即可（1-2 行级）**
| 依赖 | 实现路径 |
|---|---|
| getDetune(7) | note+0x68 裸读（偏移已验证） |
| getIndexInParent(20) | provider vt[4](provider,note)（§14 已知） |
| getTimeOffset(6) | ref+0x20 裸读（sv_live.c 已有） |
| removeNote(6) | 宿主核心 **0x140C12660 已破译**，缺 RPC 壳 |
| setDuration(11)/setLyrics(9) | SDK bare setter 已有；接 §14 in_group 管线 + RPC |
| blick/seconds | TS 侧公式 |

**B 层 —— 需要挖但模式熟（thunk 解包→核心，先例 10+）**
| 依赖 | thunk（complete.json） |
|---|---|
| getPhonemes(8)/getLanguageOverride(8)/getUUID(15)/getName(6) | 对应 getter thunk |
| clearNotes(4) | NoteGroup thunk |
| setScriptData(5) | Project/Group thunk |
| selection 家族(13) | ArrangementSelectionState（selectGroup 等） |

**C 层 —— 重活（计算类，引擎推理）**
| 依赖 | thunk |
|---|---|
| getComputedPitchForGroup(6) | 0x140BC7670 |
| getPhonemesForGroup(4) | 0x140BC8B80 |
| getComputedAttributesForGroup(1) | 0x140BC7CB0 |
（这三个走音频引擎计算管线，可能不是简单 thunk——先破 A/B 再评估）

## 结论（2026-10-18 全面收官更新）
- **方法覆盖率**: 368/368 (官方 manifest 100% 覆盖) + extras 246 = 全量 614 方法原生可用。
- **C 层通用调用器全通（§18.7–§18.9）**：
  - 彻底攻克手造合成 Wrapper（32B wrapper + 24B entry + 48B handle），脱离宿主 GC 链，免除延迟 0xE06D7363 崩溃。
  - 类型系统六型全通：int32、int64、double (原始 IEEE754 比特)、string (juce CharPointer UTF-8)、array (16B var 数组)、object/void。
  - 包含 `getComputedPitchForGroup`、`getComputedAttributesForGroup` 等在内的复杂计算/引擎方法均可通过 `sv_thunk_invoke_by_name` 或 `bridge.call` 直接调用。
- **SVCopilot 原生 Transport 生产上线（§18.10–§18.11）**：
  - `transport-native.ts` 直连进程内 HTTP RPC（`http://127.0.0.1:28765/bridge.*`），1-based 句柄、自动连线会话、多态 `getIndexInParent` 分派修正全量落地。
  - `service-container.ts` 已将原生直调设为**生产默认**，无缝替换 Lua 管道桥。
  - stdio MCP 工具全链路实测全绿（`sv_status`、`sv_read`、`sv_maintenance`）。
  - 6/6 门禁保持 100% PASS，压测 188.7 calls/s 零泄漏零崩溃。
