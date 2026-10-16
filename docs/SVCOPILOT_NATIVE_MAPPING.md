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

## 结论（2026-10-17 A/B 层收官后更新）
- **按方法数**: ~30/34 ≈ **88%**
- **按调用权重**: ≈ **95%**（全部 top 调用点原生覆盖）
- A 层 ✅: sv_remove_note（核心 0x140C12660）/ sv_edit_note 五字段（宿主精确管线）/ 富载荷 get_notes / sv_get_track_info
- B 层 ✅: 字段族（name/uuid/langOverride/phonemes/lyrics/detune）/ sv_get_selection + sv_select_track / clearNotes=removeNote 组合
- **剩余缺口**:
  - ScriptData 六件套（KV 共享适配层 sub_140BC2FA0，深挖成本高；迁移捷径 = SVCopilot 自持久化换本地存储）
  - C 层 3 个 getComputed*（引擎耦合计算，7.6K 反编译迭代器机器；需引擎上下文驱动器 = 独立子项目；过渡期保留 Lua 桥或用宿主 UI 触发计算）
- 迁移可开工：SVCopilot 桥接层加原生 transport（L5 适配），computed 三件走旧桥过渡
