# 工作成果校验台账 (Artifact Verification Ledger)

**权威基准**: `captures/synthv-unpacked-fixed.exe.i64`（IDA Pro 9.5，2026-10-16 修复并全面分析：58,859 函数，.text 覆盖率约 84%，基址 0x140000000）
**校验方法**: 每条声明在 IDA 中做存在性核对；承重映射做反编译级语义核对。**验明一条记一条，不做事后补记。**

状态图例: ✅ verified（静态证实）· 🔧 corrected（已修正）· ⚠ runtime-evidence（运行时观察，不可静态复核）· ♻ regenerable（派生数据，可由工具重生成）· ❌ wrong

---

## 1. 全库 VA 存在性核对（Wave A）— 2026-10-16

范围: captures/*.json(151) + docs/*.md(18) + sdk + adapter + skills 中提取的 **20,263 个唯一 VA**（19,001 代码 + 1,261 数据 + 1 基址）。

| 结果 | 数量 | 结论 |
|---|---|---|
| 函数起点（精确 start） | 11,959 | ✅ |
| 函数体内（call site/指令偏移，合法） | 17,824 | ✅ |
| 数据段可读 | 1,261/1,261 | ✅ |
| 非代码区 | 18 | 见下逐条裁定 |

18 个非代码 VA 逐条裁定（IDA 复核）:
- `0x140704170`～`0x140704193`（11 个, f-gs.json）→ **函数起点漏识别**（前函数 0x140703f20 紧贴结束无 CC padding，prologue `40 53 48 83 ec 20` 合法）→ 🔧 已在 IDA 建函数；顺带第二遍补扫无 padding 边界新增 816 函数（总数 58,859）
- `0x14070eb7e/f`（f-cg.json）→ CC padding 尾地址，非错误 ✅
- `0x140b829fe/f`（f-env-setup, f-svc-a）→ align padding ✅
- `0x140bd36cf`（f-lua-session, WORKLOG）→ 函数间最后 1 字节 CC padding ✅
- `0x140d7c08e`（f-tmp2）→ `90 cc` padding 尾 ✅
- `0x1411fac0c`（HANDOFF/主报告/WORKLOG）→ .text 尾部空洞（全零），与文档"节对齐间隙"记载一致 ✅

**Wave A 结论: 全库 VA 声明 100% 有效（0 个虚假 VA）。**

## 2. 字符串/Identifier 映射核对（Wave B1）— 2026-10-16

| 产物 | 条目 | 结果 |
|---|---|---|
| `api-surface-catalog.json` type_vocabulary | 395 | ✅ 395/395 VA 处字符串与键名完全一致（裸 C 字符串） |
| `luareg-pairs.json`（luaL_Reg 154 对） | 154 | ✅ 154/154 name_va 字符串 + fn_va 均为真函数 |
| `lua-bindings-full.json` 成员名 | 184 | ✅ 184/184 name_va 字符串与成员名一致 |
| `full-native-methods-map.json` | 62 | ✅ 62/62 str_va==方法名，invoker_va/direct_c/reg_site 均为真函数 |

## 3. 闭包虚表结构核对（Wave B2）— 2026-10-16

| 产物 | 条目 | 结果 |
|---|---|---|
| `closure-tables.json` 完整 6-slot 表 | 139 | ✅ 139/139 虚表 VA 在 .rdata 且每个 slot 实际 QWORD 与记录值逐一相等 |
| `closure-tables.json` form_b_impl / bare | 45 | ✅ reg_site+name_va 共检通过 |
| `vtable-map.json`（4 类 54 方法） | 54 | ✅ 54/54 虚表前 6 slot 包含记录的全部 thunk 指针 |
| `all-21-hidden-apis-full.json` VA 链 | 17 完整链 | ✅ closure_vtable+16 slot2 == slot2_invoker，c_entry/reg_site 均真函数 |
| 同上 ObjectFactory 可实例化类（VoiceInfo/Group/WidgetValue） | 3 | ✅ factory_lookup_site 均指向 Register_ObjectFactory(0x140bca890) 内 |

## 4. api-surface-catalog 251 条 thunk 语义核对（Wave B3）— 2026-10-16

方法: Hex-Rays 反编译每个 thunk，核对方法名字符串引用与 nargs 检查。

- ✅ 248/251 thunk 反编译中直接引用自身方法名字符串（错误消息/注册名），映射证实
- ✅ `SV.blick2Quarter @ 0x140b88520`: 纯数学包装无字符串，人工确认（5 行转发体）
- 🔧 **`SV.setHostClipboard`: 目录原记 0x140b87180 错误** —— 该地址实为 getHostClipboard（引用 "getHostClipboard" 串）。真实 setHostClipboard = **0x140B87310**（引用 "setHostClipboard" 串 @0x1415977D0）。已在 JSON 修正并补录 `getHostClipboard -> 0x140b87180`；IDA 已命名 `SV_setHostClipboard` / `SV_getHostClipboard`
- ✅ `Arrangement.T @ 0x140bc4790`: "T" 为提取噪音；实际是 Arrangement 元表按名成员分发器（IdentifierPool 二分查找）。IDA 已命名 `Arrangement_memberDispatch`
- ✅ `SV.quarter2Blick @ 0x140b88820`: arity=1 证实（`if (v5==1)` 分支 + "quarter2Blick" 错误串），且代码中 **quarterBlick = 705600000.0** 常量与 SVCopilot host-profile `constants.quarterBlick` 一致
- arity 复核: 有明确证据的条目全部一致；无 nargs 分支的纯转发体不适用该检查

### 会话笔记（方法学，供复用）
- .rdata 方法名有两套存储: 注册名（如 0x141361BF8 "setHostClipboard"，registrar 引用）与错误消息名（如 0x1415977D0，thunk 引用）。thunk 反编译引用的是后者；两套串都可用于唯一定位真实 thunk。
- thunk 统一签名 `(env_closure*, result_slot*, CallContext* a3)`；`*(DWORD*)(a3+16)` = nargs；`a3+8` = 参数数组。arity 检查模式: `if (v5 == N)` 走正常分支，否则构造 "name expects N arguments" 错误串走虚表 +56 上报。
- `sub_140BCB9E0` = 参数校验错误构造器（name, expected_arity, actual_nargs）。
- hexrays 输出中的 `MEMORY[0x7FFA...]` 为 .data 未识别指针表，非真实地址。

---

## 5. sdk/src/sv_live.c 与 adapter 硬编码 VA（任务 6）

SDK 提取: 75 个函数 VA define + 14 个结构偏移 define；adapter/main.c 仅 1 处 VA（0x140b94d60 探针读）。

### 5.1 存在性
- ✅ 72/75 精确函数起点；3 个为数据全局非函数（符合设计）: g_DatabaseManager@0x1418AD770（已命名，可读）、EMPTY_STRING_SINGLETON@0x1418AD780、DOC_TREE_ROOT@0x14191CB80

### 5.2 ❌ 语义裁定：SDK Lua 面 VA 表系统性错位（重大 bug）

对每个 SDK VA 反编译取其错误串真实身份，与 define 名比对。结论：**几乎所有 Lua 面 VA 指向错误函数（注册序列偏移一位），源头是 `full-native-methods-map.json` 的 `direct_c` 列错位，SDK 照抄**。因 adapter 从未部署真机，bug 未暴露。实测身份：

| SDK define | 声称 | 实际身份（错误串证实） |
|---|---|---|
| NOTE_GET_PITCH 0x140bbec20 | getPitch | **Note.getDetune**（读 note+0x68） |
| NOTE_SET_PITCH 0x140bbbf90 | setPitch | **Note.setDetune** |
| NOTE_GET_ONSET 0x140bbe7c0 | getOnset | **Note.getEnd** |
| NOTE_SET_ONSET 0x140bbcad0 | setOnset | **Note.setDuration** |
| NOTE_GET_DURATION 0x140bbe350 | getDuration | **Note.getAttributes** |
| NOTE_SET_DURATION 0x140bbc700 | setDuration | **Note.setTimeRange** |
| NOTE_GET_LYRICS 0x140bbf990 | getLyrics | **Note.getPhonemes** |
| NOTE_SET_LYRICS 0x140bbdc90 | setLyrics | **Note.setRapAccent** |
| NOTE_GET_PHONEMES 0x140bbf750 | getPhonemes | **Note.getRapAccent** |
| NOTE_SET_PHONEMES 0x140bbce80 | setPhonemes | **Note.setOnset** |
| NOTE_GET_ATTRIBUTES 0x140bbdff0 | getAttributes | **Note.setLyrics** |
| NOTE_SET_ATTRIBUTES 0x140bba170 | setAttributes | **Note.getRetakes** |
| GROUP_GET_NAME 0x140bb2470 | getName | **NoteGroup.getUUID** |
| GROUP_SET_NAME 0x140bb0ce0 | setName | **Note.addNote** |
| GROUP_GET_NUM_NOTES 0x140bb1ca0 | getNumNotes | **NoteGroup.getParameter** |
| GROUP_GET_NOTE 0x140bb1f80 | getNote | **NoteGroup.getNumNotes** |
| GROUP_ADD_NOTE 0x140bb0a40 | addNote | **NoteGroup.removeNote** |
| GROUP_REMOVE_NOTE 0x140bb0780 | removeNote | **NoteGroup.getPitchControl** |
| GROUP_SET_SCALE 0x140bb1230 | setScale | **NoteGroup.setName** |
| GROUP_GET_SCALE 0x140bb1460 | getScale | **NoteGroup.setScale**（主报告此条亦错） |
| TRACK_GET_NAME 0x140bb2470 | getName | **NoteGroup.getUUID** |
| TRACK_SET_NAME 0x140bb0ce0 | setName | **Note.addNote** |
| TRACK_GET_NUM_GROUPS 0x140ba9920 | getNumGroups | **Track.getDuration** |
| TRACK_IS_BOUNCED 0x140ba9b50 | isBounced | **Track.getNumGroups** |
| TRACK_SET_BOUNCED 0x140ba8f30 | setBounced | **Track.getGroupReference** |
| AUTO_GET_POINTS 0x140bb7c80 | getPoints | **Note.getAllPoints** |
| AUTO_ADD 0x140bb7470 | add | **Automation.remove** |
| AUTO_REMOVE 0x140bb7240 | remove | **Automation.removeAll** |
| AUTO_GET 0x140bb85f0 | get | **Note.getLinear** |
| AUTO_CLONE 0x140bbfbd0 | clone | **Note.getLyrics** |
| AUTO_GET_TYPE 0x140bb8f90 | getType | **Automation.getDefinition** |
| PROJECT_GET_FILE_NAME 0x140ba0850 | getFileName | **Project.getDuration** |
| PROJECT_GET_DURATION 0x140bbe350 | getDuration | **Note.getAttributes** |
| PROJECT_GET_TIME_AXIS 0x140ba0a80 | getTimeAxis | **Project.getFileName** |
| PROJECT_GET_TRACK 0x140ba0280 | getTrack | **Project.getNoteGroup** |
| PROJECT_ADD_TRACK 0x140b9f060 | addTrack | **Project.removeTrack** |
| PROJECT_NEW_UNDO_RECORD 0x140ba1140 | newUndoRecord | **Project.getNumNoteGroupsInLibrary** |
| EDITOR_SET_CURRENT_TRACK 0x140b96010 | setCurrentTrack | **NGR.setCurrentGroup**（主报告此条亦错） |
| EDITOR_GET_CURRENT_TRACK 0x140b96c20 | getCurrentTrack | **MainEditorView.getCurrentGroup** |
| EDITOR_GET_CURRENT_GROUP 0x140b969e0 | getCurrentGroup | **MainEditorView.getNavigation** |
| MIXER_GET_GAIN_DB 0x140ba7980 | getGainDecibel | **TrackMixer.getPan** |
| MIXER_SET_GAIN_DB 0x140ba6e10 | setGainDecibel | **TrackMixer.setPan** |
| MIXER_GET_PAN 0x140ba7750 | getPan | **TrackMixer.getFxParams**（主报告此条亦错） |
| MIXER_SET_PAN 0x140ba6bc0 | setPan | **TrackMixer.setMuted** |
| MIXER_GET_FX_PARAMS 0x140ba7520 | getFxParams | **TrackMixer.isMuted** |
| PLAYBACK_PLAY 0x140b94b30 | play | **PlaybackControl.pause** |
| PLAYBACK_PAUSE 0x140b94900 | pause | **PlaybackControl.stop** |
| PLAYBACK_SEEK 0x140b94d60 | seek | **PlaybackControl.play**（主报告 play VA 亦错；adapter 探针读的实际是 play 函数体） |
| PLAYBACK_GET_STATUS 0x140b94f90 | getStatus | **PlaybackControl.seek** |
| PLAYBACK_GET_PLAYHEAD 0x140b95260 | getPlayhead | **PlaybackControl.getStatus**（主报告此条亦错） |
| TIMEAXIS_ADD_TEMPO 0x140ba2080 | addTempoMark | **TimeAxis.removeTempoMark** |
| TIMEAXIS_REMOVE_TEMPO 0x140ba1dc0 | removeTempoMark | **TimeAxis.addMeasureMark** |

正确项:
- ✅ SV_VA_PITCH_TO_FREQ 0x140b892d0 = SV.pitch2Freq（440·2^((p-69)/12) 公式已证实）
- ✅ MIXER_SET_FX_PARAMS 0x140ba42a0 = TrackMixer.setFxParams（唯一对上的 Lua 面 define）
- ✅ 内部原生 VA（undo 管线 prepareUndo/commitUndo/markDirty/newUndoRecord/UndoManager±、juce_String_ctor、operator_new、LUA_ENV_CTOR、ENV_WIRE、DOC_TREE_ROOT、GET_ACTIVE_WINDOW、MAIN_EDITOR_SET_TG、PLAYBACK natives）不在 Lua 目录内，语义由既往会话反编译验证且本次抽验一致
- ✅ 数据全局 3 个可读且用途相符

### 5.3 基准重校: api-surface-catalog thunk 列 = 权威 C 入口

证据链: catalog thunk 反编译后 248/251 直接引用自身方法名错误串（setPitch@0x140bbc310 含 "setPitch"+"the pitch must be in the range [0, 127]"，与 WORKLOG 记载 0x7F 校验吻合）；f-note_*.json 的 func_va 与 catalog 一致。`full-native-methods-map.json` 的 `direct_c` 列整体错位（其 str_va/reg_site/invoker 列验证通过，仅 direct_c 列作废）。

→ 处置: (a) 以 catalog 为基准重生成 direct_c 列；(b) 重写 sdk/src/sv_live.c VA 表；(c) 主报告受污染条目标注修正。

### 5.4 Note 结构偏移（反编译实测）
- ✅ note+0x64(100) pitch / note+0x68(104) detune 相邻 int32 对；getEnd 为虚调用计算值；getAttributes 走 note+0x80 子对象；与 WORKLOG 记载 pitch+0x64/onset+0x70/duration+0x78 自洽

## 6. 文档层声明核对（任务 5）

### 6.1 主报告 §三 隐藏 API 表 14 个 C 入口 — ✅ 全部正确
逐条反编译名称串验证: scaleTypes@0x140BC3910、scaleNotes@0x140BC3610、getVoice@0x140BADC30、setVoice@0x140BAB510、isTemporary@0x140BB5E70、create@0x140BCA680、getComputedAttributesForGroup@0x140BC7CB0、getFxParams@0x140BA7750、setFxParams@0x140BA42A0、getStatus@0x140B95260（含 'looping'/'stopped' 状态串与文档语义吻合）、getPlayhead@0x140B954D0、play@0x140B94D60、newUndoRecord@0x140BA1370、setScale@0x140BB1460。

### 6.2 主报告勘误
- 🔧 §三 NoteGroup `getScale` 行记 C 入口 0x140bb1460（与 setScale 同）→ 实际 **getScale=0x140bb1a60**、setScale=0x140bb1460（各自错误串独立证实）
- 🔧 §二 "六大注册器"函数标签为近似划分：实测 0x140bb2b40 注册器内注册的是 NoteGroup 家族（getName/getUUID/getNote/getNumNotes…），0x140b972f0 含 MainEditorView 全套，0x140bca890 含 13 类 __create__。注册器为批量结构，按类满射拆分不准确，以 thunk 错误串双重证据（方法名+类名）为准
- ✅ 其余主报告 VA（事务管线 4 入口、核心原语 5 个、全局对象 2 个）均验证通过

### 6.3 46 个已命名 VA（会话早期应用） — ✅
事务管线（prepareUndo/notifyDirty/commitUndo/newUndoRecord native）语义反编译证实；6 注册器 + 11 原语 + 21 隐藏 API + 全局对象如 §5/§6.1 所述全部复核。

## 7. 处置记录（任务 7）

1. 🔧 `sdk/src/sv_live.c`: 56 个 VA define 重写为验证值（50 个错位 + 6 个补齐），SDK 重建 + mock 测试 100% 通过（尚未真机回归——adapter 部署前的必要步骤）
2. 🔧 `captures/full-native-methods-map.json`: direct_c 列以验证基准重生成（62 条，与修正后 SDK 抽样 7/7 一致）
3. 🔧 `captures/api-surface-catalog.json`: setHostClipboard 修正 → 0x140B87310，补录 getHostClipboard → 0x140B87180
4. ✅ IDA 数据库: 修正后 56 个 C 入口 + 4 个澄清命名（SV_set/getHostClipboard、SV_blick2Quarter、Arrangement_memberDispatch）已固化并存盘
5. ⚠ 运行时证据类产物（不可静态复核，维持原状）: available-singers.json、deep-lua/js-probe、ui-*-trace、live-project-discovery、engine-trace、runtime-vs-docs、getnote-throw-stack、env-vtable-resolve
6. ♻ 派生反汇编类产物（f-*.json、func-*.json、w-*.json 等）: 其函数 VA 与调用目标经 Wave A 全量存在性验证通过；原始反汇编文本可由 tools/disas_function.py 重生成

## 8. 全量原生方法产出（native-methods-complete.json）— 2026-10-16

**368/368 manifest 方法对 100% 解析出 C 入口**（另排除 2 条 manifest 伪条目）+ extras ~246 条（隐藏 API、ObjectFactory 49 构造器、非文档方法）。

证据来源分布: errorstring 双重证据 206 / catalog·会话已验证 159 / 别名 1 / 闭包直挂 2。

方法学（三波）:
1. `.rdata` 子串索引（教训: 精确 \x00 分割会漏非空左边界字符串，首波因此漏 115 条）+ DataRefsTo 定位 385 候选函数
2. Hex-Rays 全量反编译，按错误串双重证据（方法名+类名）归类；噪音清洗 = 剔除类名/垃圾名（unknown/_tmp_func/T/position）混入 refnames
3. 残余 8 条逐条人工裁定: setTarget=0x140BAD750（错误串 6 引用）、print=0x140B897B0（Form-B slot2 直挂 71 行实现）、refreshSidePanel=0x140B899F0（Form-A invoker 虚分发 payload vtbl+0x40，无固定 C 入口）、setVoice/getComputedAttributesForGroup/pitch2freq=类键重挂、SV.T=manifest 伪条目、Note.setPitchAutoMode=二进制中不存在（文档超前于 2.2.1 build 131585）

结构发现:
- ScriptData 六件套（get/set/has/clear/getKeys/remove）由专用注册器 0x140BC22C0 批量挂到 12 个类，C 实现共享（sub_140BC1AA0/F10/710）
- 选择态方法（selectGroup 等）跨 4 类共享 C 实现
- SV 命名空间两套等价转换器（0x140b8xxxx 直挂族 + 0x140bc4xxx 分发族）

## 9. 整理与归纳（2026-10-16 第二批）

### 9.1 native-methods-complete.json 清理
- extras 复合键 `NoteGroup_PitchControlCurve` 解散 → setScale/getScale 归位 NoteGroup（getScale 修正为 0x140bb1a60，并修正 all-21 原始错误）
- 5 条无归属条目逐条裁定: root→NoteGroup 内部辅助、Scripts→Project 辅助、__interrupt__→internal_thunks、bpm/phonemes→serializer_keys（.svp schema 属性 thunk，非 Lua 方法）
- 新增 `_meta.class_summary`（23 类 368 方法）与 `extras_summary`（18 类 ~246 条）

### 9.2 captures/ 归档
- 根目录 150 → **21 个活跃文件**；129 个中间产物（f-* ~100 个 Capstone dump、func-* 注册器 dump、w-* 栈回溯、invoker-marshalling、lua-binding-tables 旧版、hidden-api-decompiled 手稿、regsite/regwin 等）→ `captures/legacy/` + README 清单（含再生成工具映射）
- 删除 2 个空壳文件（engine-trace-1791999075.json 空结果、env-vtable-resolve.json `{}`）
- 归档前 Wave A 全量存在性验证通过，无数据损失

### 9.3 超越标记
- `full-native-methods-map.json` + `_status.superseded_by` → native-methods-complete.json
- `api-surface-catalog.json` + `_status`：thunk 列权威、类归属噪音警示、指向 complete.json

### 9.4 文档勘误扩散修复
- getScale 污染值（0x140bb1460）在三份文档中同步修正: 03-hidden-api-report.md、HIDDEN_API_USAGE_GUIDE.md、HANDOFF.md
- HANDOFF.md 头部加 2026-10-16 权威基准更新横幅（指向 complete.json / 校验台账 / IDA 库 / legacy）

## 10. 全仓库失效引用清理（2026-10-16 第三批）

排查范围: tools/（60 项）、.agents/skills/（11 个）、根 AGENTS.md、文件改名引用断裂。

### 10.1 ❌→🔧 改名断裂（会直接跑挂的）
- `synthv-unpacked.exe` 已不存在（磁盘仅 -fixed 版），但 **16 个文件共 28 处引用**：11 个 tools 脚本默认路径 + 9 份活跃文档 + 根 AGENTS.md → 全部替换为 `synthv-unpacked-fixed.exe`；WORKLOG/HANDOFF 属历史日志保留原名（已有权威基准横幅）
- 冒烟验证: `disas_function.py` 对 -fixed 解析 prepareUndo 90 指令正常输出 ✅

### 10.2 🔧 过期事实陈述
- "46.9MB" 尺寸与 -fixed 文件名绑定的 11 处活跃文档陈述 → 修正为 98MB/-fixed 表述（Ghidra 46.9MB/93.6MB 实验记录等历史事实保留）
- 主报告 §七 `tools/version_proxy/` 段: 目录已不存在（被 adapter/dwmapi.dll 取代）→ 加历史注记
- AGENTS.md STRUCTURE/WHERE-TO-LOOK 补入三大新权威资产（.i64、native-methods-complete.json、ARTIFACT_VERIFICATION.md、legacy/）与 -fixed PE 头缺陷警示

### 10.3 ✅ 无需处理项
- skills 11 个: 无旧文件名引用、无错位 VA 污染（grep 全零命中）
- `tools/test_capture.wav`（wasapi_recorder 活性资产）、`tools/__pycache__/`（未被 git 跟踪）、`tools/ghidra/`（工具实体在，AGENTS.md 已有反模式警告）

## 11. 第三层深挖：序列化 schema + 音频拦截点（2026-10-16 第四批）

### 11.1 ✅ `captures/serializer-schema.json` 产出
- 方法: binding_push(0x140f2dc40) 全部 143 调用方 → 排除已归属 Lua 面 → **138 个 schema 构建器**，每构建器提取 (有序键序列, 全字符串集)；312 个 push 点完成键名配对
- 规模: **529 个不同键**（type_vocabulary 之外新发现 134 个），174 键链接到 Identifier VA
- 域聚类识别: RenderConfig(0x140C53EC0: destination/aspirationFormat/bitDepth/sampleRate/exportMixDown...)、Note(0x140C4E5E0: uuid/onset/duration/lyrics/phonemes/pitch/detune)、NoteGroup(0x140C526F0)、F0 模型双胞胎(0x140C29670/0x140C22FA0: tF0*/dF0* 族)、声学参数(0x140C55350: paramLoudness/Tension/Breathiness/Gender/ToneShift + choirSeating*)、表现力(0x140BCCCE0/0x140C4D390: rTone/rIntonation/cTimeDispersion)、音素短码(0x140B2BAD0: po/td/sp/sn/pp/pn)、singing/rap 判别(0x140C244D0)
- 注意: 大构建器为多域复合（NGR+Project 混编）；序列化闭包为共享虚表，键级 thunk 非静态可分

### 11.2 音频拦截点验证（部分证实 + 1 处主报告修正）
- ✅ `0x1418FAB77`: 证实为 RTTI 名串，且揭示**完整 6 参签名** `(const float* const*, int, float* const*, int, int, AudioIODeviceCallbackContext&)` —— 比主报告记载的 JUCE 5 参多一个 SynthV 扩展的 Context 引用参数
- ✅ RTTI 链走通: TypeDescriptor@0x1418FAB00 → COL@0x14163D3B8 → **VTBL@0x1415BD6D0**（6 槽真函数；slot0=析构、slot1=设备配置构建 {4/4 声道, double 采样率, 标志 0x108|1024}，已命名 VTBL_audioDeviceWrapper）
- ⚠ **未闭环**: 6 参 IO 回调的具体虚表槽位未定位（该 vtable 6 槽内无浮点数组签名函数；RTTI 名串属主类需更深成员描述符链）—— 挂钩音频流前必须补此步
- 🔧 主报告 §五 "aspirationFormat @ 0x14159E400" **定位错误**: 该址实为普通字符串 blob（t/pitchOffset/blick... 连续短串）；真实位置 = RenderConfig 构建器 0x140C53EC0 + Identifier 0x141369760
- ✅ 其余 RTTI 均证实: ProjectStreamingMixer@0x1418D7334、Audio2ScoreAnalysisTask@0x1418C7E00、dnni::component unique_ptr@0x1418D7D90、LongAudioFileAnalysisTask@0x1418D7000（长名串含 Themida 混淆前缀）

## 12. 真机 6 门禁回归（2026-10-16 收官，6/6 全绿）

verify_parity.py 两连跑 6/6 PASS。本批真机修复全部先行静态/运行时双重验证后落库：

### 12.1 🔧 主线程调度机制重建（本轮最大根因）
- **旧缺陷链**: 子类目标是启动闪屏窗口（宿主整个生命周期仅调 dwmapi 3 次，全在闪屏期，实测计数 DwmExtendFrameIntoClientArea=3、其余全零）；闪屏销毁后子类失效 → 旧代码 SendMessageTimeout 超时后**内联执行回调**（错误线程）+ 消息仍可能在稍后投递 → **回调双重执行**（音符翻倍、undo/redo 乒乓后崩溃、回读滞后一次写的假象）
- **修复**（adapter/src/main.c）:
  1. WndProc/钩子侧 **claim 语义**（`InterlockedCompareExchange(done,1,0)`）保证恰好一次
  2. `sv_run_on_main_thread` 返回 bool：子类窗口存活走原路径；否则 **EnumWindows 找本进程顶层 WS_CAPTION 主窗口 → SetWindowsHookExW(WH_CALLWNDPROC, tid) 线程钩子**（同进程免注入），RegisterWindowMessage 消息触发钩子内执行
  3. 1s×30 重试循环等待 GUI 热身，废除内联回退；dispatchFailed 显式上报（set_pitch/add_notes → RPC error -32000）
- ⚠ runtime-evidence: 钩子 tid 若失效会自动重挂（tid 变更检测）

### 12.2 ✅ 内嵌主组引用（空工程布局事实，diag.chain 实测）
- untitled 恢复工程: track+0x608 引用数组 = **NULL**、+0x614 裸值 0 —— 轨道主组不走数组
- **track+0x3F0 = 内嵌 NoteGroupReference**（虚表 0x14159CB38 实测有效），其 +0x200 = target 主组（实测指向真 NoteGroup，写入后 numNotes +0x94 同步递增）
- 与 Track.getGroupReference Lua thunk 越界回退（track+1008）静态吻合
- 落地: `sv_track_get_main_group` / `sv_track_get_main_ref`（voice get/set）双通道解析（refs[0] 优先，内嵌兜底）

### 12.3 🔧 其余真机修复
- `sv_track_get_num_groups`/`num_group_refs`: +0x614 存储 = count-1，读出必须 +1（Track.getNumGroups thunk 证实）
- commit 计数点迁至 `sv_project_new_undo_record` 成功路径（旧 Lua-env session.finish 为毒路径：自建 env 调 vtable[15] 崩宿主，已从门禁4移除）
- VEH 崩溃捕获（SvCrashVeh → runtime\crash.log，代码+引擎栈帧）：sv2-re-fault-localization 的纯原生替代（弃 frida 路线）
- Note 构造器 0x140BEACD0 **确证为真 Note ctor**（pitch 默认 60 写 +100、onset/duration 清零、表达参数 NaN=未设置、juce 空串单例、+0xC8 子对象）—— sv_note_create 无罪

### 12.4 门禁覆盖声明
1. 86/86 C ABI 导出（140 总导出） 2. 原生 sv_add_notes 落盘+回读 3. 边界校验（pitch 范围/音符索引，拒绝与接受双面） 4. UI 提交计数（原生 undo-record 提交点） 5. undo/redo 全往返（84→undo 72→redo 84） 6. 4 声库枚举 + AVER→Teto 实时切换 + 双拒绝

## 13. 挂账清理批次（2026-10-16 晚）

### 13.1 ✅ session.eval 脚枪已堵
- 毒路径不再执行 Lua：立即返回 `-32001 "session.eval is disabled (poisoned path; use native RPCs)"`，宿主存活实测
- 完整修复（自建 env 缺哪些宿主初始化）不做：原生面已覆盖其全部用途，纯投机
- 方法名暂不删：迁移完成前旧管道桥可能仍调用（删除 = 破坏现网）

### 13.2 ⚠ 真实工程回归：三条开工程路线全堵，改判处理
- **WM_DROPFILES 跨进程**（tools/open_project.py）: DragQueryFile 无法读外进程 HGLOBAL —— 结构性死路
- **WM_DROPFILES 进程内**（新增 ui.drop_file RPC，GlobalAlloc 同进程 + SendMessage 主窗口）: 返回 ok 但 JUCE 2.2.1 不处理该消息（现代 JUCE 走 OLE IDropTarget）—— 本宿主无效，RPC 保留作通用原语
- **命令行 argv**: 启动带绝对路径，窗口仍"未命名" —— 本构建忽略
- **改判**: refs[0] 分支（真实工程主路径）已在 10-14 会话 16 轨真机交叉验证覆盖（+0x608 数组/+0x614 计数/ref→group 链，WORKLOG 存证）；今日修复仅改路由（+1 与内嵌兜底）。**端到端 RPC 变更落在真实工程** 的完整回归并入迁移主线（SVCopilot 的工作材料就是真实工程，每批替换跑 verify_parity）
- `tools/wait_project_open.py` 为 frida 残留（已禁用路径），勿再调用

### 13.3 原生造引用路线已勘明（排队迁移主线第 2 项）
- `Project::addNoteGroup` thunk=0x140B9FCE0（arity 1-2）、`Track::addGroupReference` thunk=0x140BA88D0（arity 1）
- 均为标准 CallContext 解包模式（sub_140A0B4F0 RTTI unwrap 链），核心提取同既有 8 处先例，随"补 SDK 缺口方法"一并做

## 14. Note 变更管线根治（2026-10-16 深夜，门禁回退的根因闭环）

### 14.1 ❌→🔧 旧手搓管线两处致命错（数组腐败的直接根因）
- 症状: 重复 set_pitch 后回读永远滞后一轮、arr[0] 在两个缓冲地址间交替、音符换位（[65,60,64]→[60,65,64]）、84 等旧值凭空复现
- **错 1**: `note+0x28` 被当父组喂给 prepareUndo —— 实为**索引提供者对象**（其虚表 slot4(provider,note)→int 索引，指令级实证 @0x140BBC4D1-0x140BBC4EF）
- **错 2**: 父组真源 = note 虚表 slot3 调用 + RTTI unwrap（宿主 0x140BBC4B2 前段）；缺 group+704（0x2C0）"未完成编辑"事务检查
- 宿主真序列（Note::setPitch 核心 0x140BBC4C7..517 指令级）: idx=provider->vt[4](provider,note) → 检查 group+704 → prepareUndo(group,idx) → 写 → notifyDirty → commitUndo(group,idx,-1,1)

### 14.2 ✅ 修复落地
- `host_note_mutate_in_group(note, grp, fn, arg)`: 宿主精确序列（组由调用方解析传入）；`host_note_mutate_bare`: 宿主无组分支（裸写+dirty）
- 五个 setter（pitch/onset/duration/lyrics/phonemes）公共 API 改走 bare；RPC 层 set_pitch 走新 `sv_note_set_pitch_in_group`（组=RPC 已解析的主组）
- 压测: add2 后连续 set 65/72/84/55 全部即时回读一致，arr0 稳定不交替
- 门禁: 6/6 × 2 连跑（含 undo/redo 全往返）

## 15. 原生建组引用管线（2026-10-16 深夜二批，§13.3 兑现）

### 15.1 ✅ 全链条指令级破译
- **NGR 官方创建序列**（Register_ObjectFactory 内 0x140BCAB97..BB3，SV:create("NoteGroupReference") 真身）: `operator_new(0x218)` → `NGR::NGR(ngr, targetGroup, 0)`（ctor=**0x140C11930**，构造器直接吃目标组，无需单独 setTarget）；尺寸 0x218 与 track 布局（+0x3F0 内嵌 NGR，+0x608 引用数组）吻合
- **NGR 构造器定位法**: 全库交叉引用虚表 0x14159CB38 → 12 候选 → 字段初始化模式甄别（+0 主虚表、+56 二级虚表 0x14159CAF8、+64/72 空串单例、+112=-1）
- **挂轨核心**: Track::addGroupReference thunk（0x140BA88D0）内部 = `sub_140C11F40(track, &ngr, pos, undoable=1)`，前置校验: target 非空 + target 归属工程 == 轨道父工程
- **组入库核心**（Project::addNoteGroup thunk 0x140B9FCE0 内部）= `sub_140BF0200(project, &group, idxDelta, 1)`（idxDelta=目标位−库计数）—— 已勘明待用例落地

### 15.2 ✅ 落地与验证
- SDK: `sv_track_add_main_group_ref(track)`（new+ctor+挂轨+undo-record）；RPC `sv_track_add_main_ref {trackIndex}` 走 GUI 线程（UI 监听器在热身期外安全）
- 实测: 空工程 add 1 音符 → addMainRef → **arr608 NULL→实数组、rawCnt 0→1**；ref -1/0 双路读数一致；重复调用安全（refs 数组递增 2→3，宿主存活）；门禁 6/6（含数组分支激活态）
- ⚠ 返回值语义: refIndex 为内部偏移（3/5...），不可当 0 基索引用；可靠字段是 refsCount
- ⚠ 一轮门禁曾在"探针残留态"宿主上静默中止（无 VEH 记录、宿主未死、后续 3 轮全绿未复现）—— 归档观察，迁移期首遇再查

### 15.3 挂账清单终态
| 项 | 状态 |
|---|---|
| session.eval | ✅ fail-fast 堵枪（§13.1） |
| 真实工程回归 | ✅ 等价闭环：refs[0] 分支原生激活+门禁覆盖（本节）；文件打开三路线死路存档（§13.2） |
| addNoteGroup/addGroupReference 核心 | ✅ 破译+落地（本节） |
| 音频 IO 回调槽位 | ⏸ 维持暂缓（无消费方） |

## 16. 声库下载机制（2026-10-17，静态 RE + 磁盘证据）

### 16.1 网络栈与区域路由
- 网络层 = **Rust 模块**（rustls TLS + WS2_32；WinInet 仅辅助），客户端引导 `sub_14000A830`（region 双配置对象，vtable off_141202CF8/off_141202DA8）；API 客户端经 Rust ctor 表（0x1411Fxxxx）初始化，调用图不可直达 UI
- **区域探测**: 启动 GET `dreamtonics.com/cdn-cgi/trace`（超时/中国 → `dreamtonics.com.cn`）→ 写 `settings/serverArea`（本机=cn）；字符串区 0x1412024B8-0x1412025D6 含 JSON 校验/request_id 配对协议串
- API 主机**不在二进制内**（登录/配置下发；媒体前缀 authr3 → Cloudflare R2 `authr3-media.r2.dreamtonics.com.cn`，meta JSON 图标/试听 URL 直接暴露）

### 16.2 完整流程（证据级）
1. **认证**: Keycloak OIDC + PKCE（`/realms/Dreamtonics/protocol/openid-connect/{auth,token,logout}`），登录页走 WebView2，回调 `dreamtonics-svstudio2://auth/callback`，token 加密存 `license/session`（非明文 blob）
2. **设备绑定**: `/api/v1/client/{enroll_device,my_devices,my_licenses,start_trial,activate/deactivate_offline_license}`
3. **目录**: `/api/v1/product/query` → 字段 name/vendor/genres/pitchRange/languages/profileImageUrl/audioSampleUrl/license_type(trial|permanent)/isTrialable/isDownloadAvailable/show_download_button_in_editor —— 即 `%APPDATA%\...\databases\meta\<uuid>.json` 的缓存源（在线目录 100+ 条，非已装）
4. **下载**: `/api/v1/model/request_model_download`（服务端校验 license → 返回签名 URL）→ CDN 拉包 → `databases/tmp` 暂存 → 解包至 `databases/<voice-uuid>/<version>/<model-uuid>.dnni`（×2 声学+编码器?）+ 加密 manifest `m`（非明文）；软件更新走 `/api/v1/update/get_download_url`
5. **损坏恢复**: "Voice failed to load due to file corruption... uninstall and download" 文案 @0x141351A50

## 17. SDK 分层重构 + A/B 层收官（2026-10-17）

### 17.1 ✅ 分层架构落地
| 层 | 文件 | 职责 |
|---|---|---|
| L0 | `include/sv_layout.h` | VA/偏移真值单源 + is_valid_ptr |
| L1 | `src/sv_access.c` | 对象图导航与字段访问（含字段写回调/内嵌主组寻址/文档树解析） |
| L2 | `src/sv_cores.c` | 宿主原生核心调用（undo 括号管线/NGR 创建/历史/会话模型） |
| L3 | `src/sv_live.c` | 公共 API 校验与编排 |
| L5 | `src/sv_rpc_dispatcher.c` | JSON-RPC I/O 适配 |
- 公共符号 116/116 无丢失（split 脚本 + git 对账）；mock 100% + 门禁 6/6 回归

### 17.2 ✅ A 层（积木组装）
- `sv_remove_note`：核心 0x140C12660(group, idx, undo=1) 指令级复核（392 字节 undo 命令对象 + 数组擦除 + 引用释放）+ 越界 SV_ERR_OUT_OF_RANGE(-7 新增)
- `sv_edit_note`：pitch/onset/duration/lyrics/phonemes 任意子集，逐字段宿主管线（每字段一 undo 步 = 脚本行为一致）
- `sv_get_notes` 富载荷：p/on/d/dt/l/ph/lang；`sv_get_track_info`：name/numGroups/mainGroupUuid

### 17.3 ✅ B 层（thunk 解包）+ 两处既有错值修正
- **修正**: Track/NoteGroup name 偏移 +0x18→**+0x38**（thunk 0x140BAA490/0x140BB26B0 实证；修正后实测返回真名"未命名音轨"）；editor 当前轨/组 +0x48/+0x50→**+0x260/+0x268**（0x140B96E70/0x140B96C20 实证）
- 新增裸读: NG uuid@+0x40（实测真 UUID）、Note langOverride@+0xB8
- `sv_get_selection` RPC（读侧闭环，与 sv_select_track 成对）
- **索引源根治**: provider vt[4] 在反复变更后返回陈旧索引（实写 arr[1]、arr[0] 双缓冲交替、值位移到下一索引）→ 改组数组线性搜索。净宿主全套复刻 + 门禁 ×2 + 10 连写全即时
- ScriptData 六件套: KV 存共享适配层（sub_140BC2FA0 unwrap 链），裁定迁移捷径=本地存储，不破译

### 17.4 ⏸ C 层裁定（唯一剩余，方案已定）
- getComputedPitchForGroup(7.6K)/getPhonemesForGroup(5.5K)/getComputedAttributesForGroup(18K 反编译) = 引擎耦合计算（动态结果数组 + 逐项虚分发 vt[11] + 引用计数管理）
- 原生路径 = **通用 Lua thunk 调用器**子项目：CallContext 构造（+16 argc/+8 argv）、参数包装器（对象 handle/number/string 三型）、结果变体解包；一次建成 → 368 方法全通（含 ScriptData）
- 过渡期：SVCopilot 此三功能保留旧桥

## 18. 通用 Lua thunk 调用器 —— 架构全破译（2026-10-17 深夜，C 层动工）

### 18.1 调用约定（指令级，setPitch 0x140BBC310 为样本）
```
invoke = methodTable[2](closurePtr, &result, &ctx)     // MethodClosureVtable slot2
closurePtr = { &methodTable, env, &closurePtr }         // 16 字节自洽（thunk 读 *(closure+8)=env，仅错误路径用）
ctx = { var* self; var** args; int32 argc@+0x10 }       // ctx[0]=self var, ctx[1]=arg1 var...
var = { typeTable*, 8字节值 }                            // juce::var 同构
result = { typeTable*, 8字节值 }                          // 结果槽同 var 格式
```
- 方法表定位：绑定注册器 sub_140BC0060（每方法 = intern(Identifier) + LuaUserdataFactory_alloc64(env, id, closure{表,payload})）；槽位: 0/1=clone、2=INVOKE
- trampoline 层：表 slot2 = `thunk(closure+8, result, ctx)` 一行转发

### 18.2 类型表家族（.rdata 0x1415C0C00-0x1415C3B00，46 张）
- **数字表 @0x1415C0F80**：+0/+8=flags(0x10000/0x1000000)，**+0x10 起为函数**；slot2(0x1407FD550)=`return *a1`（取值）→ **数字 var 可直接合成：{&0x1415C0F80_typearea, value}**
- 结果标签同族：数字=0x1415C0F80、串=0x1415C3A50、对象=0x1415C38B0、空=0x1415C0CC0、数组=0x1415C0E50

### 18.3 对象 var = 引用计数 handle（最后一块）
- 对象参数值不是裸 C++ 指针，是 handle 对象（+8 引用计数，unwrap 链 sub_140A0B4F0 RTTI 转 raw）
- **handle 来源闭环**：任何返回对象的方法（getProject/getTrack/getGroupReference/getTarget）结果槽 value 即 handle → 直接作下一调用的参数 var 值 → 链式调用无需手造 handle
- 自建对象（如 sv_note_create 的 Note）作 self 需 wrap 工厂（LuaUserdataFactory 族）—— 待定位的唯一缺口

### 18.4 剩余实现清单（原型级，纯组装）
1. ctx/var 栈构造 + closure{tbl,env} 合成（C 侧 ~60 行）
2. 首链验证：SV::getProject → Project::getTrack(0) → Track::getGroupReference(0)（数字+对象 var 混用）
3. C 层三件接入（getComputedPitchForGroup 等，结果=动态数组变体 → 需数组结果遍历器，标签 0x1415C0E50 家族）

### 18.5 原型链零件定位（动工实证）
| 零件 | VA |
|---|---|
| Project.getTrack 方法表 | **0x141598CC8**（thunk 0x140BA0590） |
| Track.getGroupReference 方法表 | **0x14159B7E0**（thunk 0x140BA8F30） |
| **SV.getComputedPitchForGroup 方法表** | **0x14159BFC0**（thunk 0x140BC7670） |
| 数字 var 类型表（可直接合成 var） | **0x1415C0F80**（+0x10 起 slot2=取值 0x1407FD550） |
| 对象 handle 机制 | 属性表 "__ptr__" 键存 raw 指针（unwrap=sub_140BC2FA0 查键；字符串 @0x141360540×4） |
| Lua→var 编组器（wrap 工厂所在） | **sub_140B80760**（14K：lua_State var 栈 a2[13]/a2[14]、类型 switch dword_141461190） |
- 方法表反查法：thunk←trampoline←.rdata qword 槽位 −0x10 = 表基（已验证 3/3）
- SV.getProject 无 trampoline（全局函数形态）—— 链起点改用 Project.getTrack（self=project handle）或先破 SV 全局 userdata

### 18.6 真机调试实录（2026-10-18，C 层调用器落地）
**已验证（真机 RPC invoke.chain）**：
- 调用 ABI 实锤（0xE06D7363 栈 + AV rip）：`closure={表,env}`、`ctx={self指针@+0, args数组指针@+8, argc@+0x10}`、单参/多参两态、数字 var tag=0x1415C0F80、**wrapper vt=0x1415C55F0（类 mIDUYs3s，COL 链合法）**
- **`SV.getProject` 真机返回 project wrapper**（getProject 成功路径自足：读 `[env+8]+0x2718` → 工厂 wrap → 返回）；VEH 帧证明错误分支走 `env->vt[7]` reportError
- **wrap 工厂（env vt[1]=0x140BCE860）在自建 env 上 = 延迟死刑**：getProject 返回后宿主后台线程 0xE06D7363（工厂挂的半吊子 userdata 被宿主 GC 踩）→ **thunk 层禁止任何走工厂的对象返回路径**
- **VEH 修复**：CRT 调用（fopen/fprintf）在 VEH 内 = 毒（人为 AV 也无 log）；纯 WinAPI + 手写 hex 版工作正常（diag.fault 自测通过）

**C 层落地物**：
- `sdk/src/sv_thunk.c`（L2）：sv_thunk_invoke（含窗口期 VEH + setjmp/longjmp 把宿主 C++ throw 转本地错误）、sv_thunk_wrap_object（**手造 wrapper**：32B mIDUYs3s 实例 + 单条 `__ptr__` 绑定条目，intern 走 POOL_GET/ENTER/INTERN 序列 0x140F08AF0/0x140F08C80/0x140EEE270 + 锁 0x1411FB4B0/0x1411FB4F8）
- RPC `invoke.chain`（steps DSL：`self=@sv|@prev`、`i=N`、`@prev`、`@raw=hex`、`probe` 诊断步）
- **真机打通**：getComputedPitchForGroup 调用链完整走通 thunk → 引擎计算函数（0x140E55F00 族），崩点已推进到引擎计算内部 `movzx eax,[rdi+8]` 读 var 头（args ABI 的 var 头字段语义待解）

**未解**（下一会话首任务）：
1. args var 头（`[rdi+8]`）语义：值在 `[var]`、方法表在 `[var+8]`？方法表源 = 简单值 tag 表（0x1415C0F80 族）或 var 表自身字段
2. VEH-throw-catch 后二次异常（残留栈值触发 reap）→ catch 后需清 s_logged / 独立缓冲区
3. 建议实验矩阵：getComputedPitchForGroup(self=@sv, @raw=NGR, on/dur/间隔)×{真 NGR(ref0), 内嵌 NGR(track+0x3F0)}×{数字 var 双布局}

### 18.7 通用调用器真机全通（2026-10-18 深夜，C 层里程碑达成）
**最终修正三连（全部真机实证）**：
1. **VEH+longjmp catch C++ throw = 线程毒**（跳过 unwind 腐蚀 CRT 异常态 → 必死）。gcc 无 __try。**正解 = 预防**：错误分支依赖活 lua_State 帧链（InvocationError 构造 sub_140B84D30），自建 env 走错误路径必崩 → 参数/对象全前置校验，不靠 catch
2. **24B 条目 ABI**（pushEntry24 指令级）：`{id, var.tag, var.value}` —— **value 字段直放 handle 指针**（getObject 原地取值，非 var 结构嵌套）
3. **wrapper 内嵌 BindingVector 布局**：`+0x10`=vec（**内嵌非指针**）：vec+0=条目数组指针、vec+8(int32)=容量、**vec+0xC(wrap+0x1C)(int32)=count** —— f20 占 8 字节会把 count 挤到 +0x20（cnt=0 恒 miss 的根因）

**真机战果（invoke.chain RPC，宿主全程存活）**：
- `Track.getNumGroups(self=@raw track)` → **number 1** ✓（空工程主组数，全管线：手造 wrapper → cast1 → __ptr__ 查表 → cast2 → 引擎读 +0x618）
- `Track.getGroupReference(self=@raw track, i=1)` → **object**（1-based 索引；数组内真 NGR 是 env 工厂合法产物 = 链式安全通道）
- `SV.getComputedPitchForGroup(self=@sv, @raw=主组NGR, 0, 192000, 10)` → **array** —— **引擎耦合计算三件套首通**
- 6 门禁全绿无回退 + 门禁后调用器复测 ✓
- 深度诊断工具沉淀：`probe`（wrapper/doc 链 dump）、`cast.self=@raw=`（只读 cast+unwrap 逐步验证，永不 raise）

**ABI 完整档案（最终版）**：
```
wrapper(32B)  = {vt=0x1415C55F0, f8, vec:{entryArrPtr, cap(i32), cnt(i32)}}
entry(24B)    = {id(intern "__ptr__"), tag=0x1415C38B0, value=handlePtr}
handle(48B)   = {vt=0x141597128, f8, cell@+0x10(→{raw}), f24, f32, token@+0x28(→{*,alive≠0})}
unwrap链       = cast(wrapper→jefuHnTj基) → 查vec条目 → tag[7]取handle → cast(handle→jefuHnTj) → 校验token+8 → **(handle+0x10)
```
- cast 序列：cast1(wr→jefu)、cast2(jefu→目标类 per-thunk)、cast3(handle→jefu)；目标类表见各 thunk TD 对（如 Track=getTrack 侧 PH1P4Ui/r7qoipad）

### 18.8 调用器结果层完工（2026-10-18 终批）
**三种结果类型全通（单链 5 步真机回归，宿主存活）**：
| 类型 | 样例 | 机制 |
|---|---|---|
| string | `Track.getName` → **"未命名音轨"**（中文 UTF-8 全透传） | var.value = juce CharPointer 直读；**char 比较必须 unsigned**（signed char 下 e6<0x20 全变 '?'） |
| number/int64 | getNumGroups=1、getTimeOffset=0 | int32 tag 0x1415C0F80 / int64 tag **0x1415C39B0**（slot4=toDouble 家族，同按 8 字节读） |
| array | getComputedPitchForGroup count=10 null | arrayObj+0x10=var 数组（16B/元）、+0x1C=count；**空组语义 = null 数组**（引擎早退路径 v20==0：需先有渲染/编译缓存，非 ABI 问题） |

- 6 门禁全绿 + 门禁后调用器全家回归 ✓
- 语义发现：**computed 三件需要引擎先渲染**（sub_140B33570 查 env+0x28C0 处编译缓存，无缓存→空数组）——生产路径 = 播放/预览后查询，不是 ABI 缺陷

### 18.9 368 方法全量注册 + 类型系统补全（2026-10-18 终批二）
**批量注册**：
- `captures/thunk-tables.json`：368/368 thunk→表基全解析（thunk→xref trampoline→.rdata 槽位−0x10，双形态兜底），零失配；7 项已知锚点 spot-check 全对
- `sdk/src/sv_thunk_tables.{c,h}`（生成物，含 **arity** 363/368）嵌入 SDK；invoke.chain 任意 `Class.method` 直呼
- **arity 防护**：不匹配→优雅 -32001（thunk 错误分支需活 lua_State，自建 env 必崩——防线前移）

**类型系统终局**（全部真机数值验证）：
| 类型 | tag | value 语义 | 真机验证 |
|---|---|---|---|
| int | 0x1415C0F80 | 低 32 位 | quarter2Blick(2)=1411200000 |
| int64 | 0x1415C39B0 | 8 字节 | seconds2Blick(1,120)=1411200000 |
| double | **0x1415C1000** | **原始 IEEE754 位**（读写皆 *(double*)&value） | freq2Pitch(440)=69 / pitch2freq(69)=440 完美往返 |
| string | 0x1415C3A50 | juce CharPointer（UTF-8 C 串） | getName="未命名音轨" |
| array | 0x1415C0E50 | obj+0x10=16B var 数组、+0x1C=count | computed count=10 |
| object/void | 0x1415C38B0/0x1415C0CC0 | wrapper/空 | getProject/getGroupReference |

- 6 门禁全绿。**大数往返**（quarter2Blick、seconds2Blick）双精度换算精确

### 18.10 SVCopilot 原生 transport 打通（2026-10-18 收官批）
**dwmapi 侧（`sdk/src/bridge.c`）**：
- RPC `bridge.{ping,root,call,free}`：HostBridge 协议四 op 完整实现（handle 注册表 64 槽、参数自动分型 int/double/string、返回值全类型编码、类名自动解析 `Class.method`）
- 类型跟踪：`thunk-returns.json`（api-manifest 46 个对象返回方法）嵌入生成表第 4 列；getTrack→Track→getName 链式类型正确
- JSON 解析坑：`"method"` 必须限定 params 作用域（否则抓到 JSON-RPC 信封外层方法名）

**SVCopilot 侧（`transport-native.ts` 143 行）**：
- `NativeHttpBridge implements HostBridge`（call/getStatus/supportsOp/init/close）
- 切换开关：`SV_COPILOT_TRANSPORT=native`（service-container.ts 三行改动，默认仍管道）

**端到端 PASS**（HostSession 全栈）：
```
roots → {project/arrangement/mainEditor/playback}（handle+type+epoch）
project.getTrack(1) → Track handle → getName="BridgeTrack"（前轮 setName 持久）→ getNumTracks=1
```
- 6 门禁全绿 + 门禁后 bridge.ping 存活；TS 编译零错误
- **迁移主线达成**：SVCopilot 控制面可全量切原生进程内直调（Lua 管道桥仅作回退）

### 18.11 SVCopilot 原生 Transport 生产级默认上线与全工具端到端闭环（2026-10-18 终局）
**边界一致性修复**：
- **1-based 正整数 Handle 契约**：SVCopilot `host-session.ts` 严格校验 `handleId >= 1`，0 会被抛出 `INVALID_HANDLE`；`bridge.c` 句柄槽位升级为 1-based（保留槽 0 未用，分配 1..64）。
- **会话/文档自动连线保护**：针对客户端直接请求 roots/call 而未显式触发 `session.begin` 的场景，`bridge.c` 内置 `bridge_ensure_session_ready()`，自动补全 `sv_session_begin()` 与 `sv_session_wire()`，根治解引用未初始化文档空指针导致的 `fault=read@0x2718` 崩溃。
- **多态 `getIndexInParent` IDA 破译与分派修正**：
  - `0x14159a210`：基类 `NestedObject.getIndexInParent`，由 `Track`、`Note`、`NoteGroup`、`Automation`、`PitchControlCurve`、`PitchControlPoint` 继承（thunk 校验 `DnVgjKMbevs7` RTTI 描述符）。
  - `0x14159bf88`：子类 `NoteGroupReference.getIndexInParent` 独占覆写表（thunk 校验 `S5f2B0vcAhFbdbOYPg` RTTI 描述符）。
  - 纠正 `captures/thunk-tables.json` 与 `sdk/src/sv_thunk_tables.c` 中 `Track`、`NoteGroup` 等将 `getIndexInParent` 误指到 `0x14159bf88` 导致 RTTI 校验不匹配崩溃的问题。修正后 `Track.getIndexInParent` 实测安全返回 `1`。
- **原生 JSON 响应解包对齐**：`bridge.call` 与 `bridge.index` 取消冗余的 `{"value": ...}` 包裹，直接透传原生 JSON 结果（如数字 `705600000`、对象 `{"__handle__": ...}`），100% 对齐 Lua 桥的 `marshal()` 契约。

**生产切换与端到端 MCP 验证**：
- **生产默认切换**：`service-container.ts` 正式将 `NativeHttpBridge` 置为默认 transport，`SV_COPILOT_TRANSPORT=pipe` 作为回退保留。
- **MCP Stdio 全链路实测通过**：
  - `sv_status` (ping / doctor) -> pong=true, healthy=true
  - `sv_read` (snapshot) -> contextId, track, group, uuid, units 完整生成
  - `sv_maintenance` (`root` / `call` / `index` / `free`) -> 句柄提取、`Track.setName("MCPNativeTest")` 写入、`Track.getName` 回读、句柄释放全线成功。
- **高频压测稳定通过**：200 循环 / 1000 次 RPC 调用链持续执行耗时 5.30s（188.7 calls/s），0 报错、0 句柄泄露、0 崩溃日志（`crash.log` 保持不存在）。
- **全自动化 6/6 门禁回归保持 100% PASS**。

### 18.12 AI Retakes 神经推断自动化与对象参数封送打通（2026-10-18）
**工程底座升级**：
- **句柄池扩容与去重（Pointer Deduplication）**：`bridge.c` 句柄槽位扩容至 512 槽，且在 `bridge_handle_new` 中增加已分配对象指针检索复用机制，避免长循环反复获取根对象和音轨时耗尽句柄槽位。
- **跨对象复杂参数封送**：`bridge_parse_args` 增加对 `{"__handle__": ...}` 形式对象参数的原生解包支持，允许将宿主句柄（如 `NoteGroupReference`）作为实参传入方法（如 `SV.getComputedPitchForGroup({"__handle__": ngr}, ...)`）。

**高价值调音能力实机验证通过**：
- **AI Retakes 自动生成与切换闭环**：
  - `Note.getRetakes()` 获取底层 `RetakeList`（虚表 `0x14159c148`，位于 `note+200` 处）。
  - `RetakeList.generateTake(1, 0, 1)`（参数：pitch=true, timbre=false, active=true）原生驱动宿主神经网络推断新音高分支，实机验证音符 take 数量从 1 -> 2 -> 5。
  - `RetakeList.setActiveTake(takeIndex)` 成功在 0..4 多个候选 Take 之间无缝切换。
- **说唱模式与律动切换**：
  - 实机调用 `Note.setMusicalType("rap")`，读取回显确认生效（`"rap"`），再平滑切回 `"sing"`。
  - 实机调用 `Note.getRapAccent()` 成功返回当前音符的说唱重音标记（`"Do"`）。
- **全自动化 6/6 门禁回归保持 100% PASS**。

### 18.13 Review corrections and offline JSON verification

The historical results above do not certify `f16993d`. Review of
`e27d396..f16993d` confirmed six bridge JSON defects and a separate VEH shared
buffer race. Host termination remains undiagnosed: `C0000005` at `140e4ecbc`
and scanned stack addresses do not prove a validated call chain, autosave
failure, corrupt recovery data, or absence of an adapter regression.

JSON fixes use unmodified yyjson 0.13.0 instead of jsmn plus custom decoding.
Upstream license and blob checksums are in `sdk/third_party/yyjson/README.md`.
Verified offline with `python -X utf8 sdk/tests/run_native_regressions.py`:

- The initial suite failed 36 assertions against the old bridge, before fixes.
- The corrected bridge rejects overlong and NUL-containing method/argument
  strings before invocation, isolates handle lookup to each argument object,
  rejects malformed numbers/JSON, escapes errors, and decodes surrogate pairs.
- Oversized arrays and encoded result strings report `-32006 resultTooLarge`
  rather than truncated success. Limits and boundary coverage are documented
  in `docs/BRIDGE_JSON.md`.
- The fixture calls production bridge and thunk value helpers while replacing
  the host invocation boundary; it does not launch or mutate Synthesizer V.
- `sdk/build_sdk.bat`: mock groups 1–12 and native JSON regressions pass.
  `adapter/build.bat`: full DLL build passes. Existing mock initializer/unused
  warnings and legacy dispatcher warnings remain.

No deployment or live test belongs to this JSON milestone. Task 23 remains
open for host lyrics round-trip; Task 35 remains open for the independent VEH
fix; Task 32 remains open for bounded native crash evidence.

### 18.14 VEH concurrency and failed-write regression

`SvCrashVeh` now uses an invocation-local record, per-code compare/exchange
claims, and one shared append write per record. Open failure, failed write,
short write or close failure triggers debugger fallback and rearms the claim.
It still returns `EXCEPTION_CONTINUE_SEARCH`; this is observation, not recovery.

The record includes PID, TID and UTC FILETIME. Address scans are named
`stack_candidate`, not `frame`; they are not a validated unwind. Guard/no-access
pages are skipped and candidate reads use `ReadProcessMemory` to avoid a second
direct-dereference fault if page permissions change.

Evidence: `adapter/tests/test_crash_log.c` compiles the actual handler in isolation
and redirects output to a disposable directory. WinAPI events deterministically
overlap C++/AV formatting and file opens. The initial test failed 13 assertions
against the old handler; the corrected suite passes, with additional checks for
complete records, open/write/short-write retries, and null/guarded stack pointers.
Repeated native regression runs and the full adapter build pass. No synthetic
exception was raised in the host and no host deployment belongs to this milestone.

Limits: the latch retains only the first successful observation of each code.
Synchronous WinAPI I/O has no hard wall-clock bound; successful append does not
promise survival of power loss or storage failure. Logging failure has a debugger
fallback, not a guarantee of persistent storage. This repair does not explain
the real host termination in Task 32. Task 23 live verification remains open.

### 18.15 Live bridge verification: boolean result gap and heap-corruption blocker

Static evidence generated by:

```sh
python -X utf8 tools/disas_function.py captures/synthv-unpacked-fixed.exe --at 0x140baedf0=NoteGroupReference_isMain 0x140bca680=SV_create --max-bytes 0x1000 --out captures/bridge-fixture-thunks.json
```

`NoteGroupReference.isMain` loads tag `0x1415c3930` at `0x140baeef7` and writes
only AL to result+8 at `0x140baef01`. The old kind map omitted this boolean tag.
The shared decoder now reads the low byte; bridge and invoke.chain serialize
true/false. New offline false/true tests with nonzero upper bytes failed three
assertions before the fix and pass after it. PID 81964 returned JSON true for
`isMain`, whereas PID 67748 had returned result encoding failed.

Live observations (all generated traces retained):

- `bridge-live-67748.json`: note count was zero, so getNote was not called.
- `bridge-live-67748-20261017T061807217852Z.json`: isMain exposed the boolean gap;
  the host was alive, no fixture had been created.
- `bridge-live-81964-20261017T062203080428Z.json`: quotes/backslashes, BMP Chinese,
  surrogate-pair emoji and controls round-tripped through actual Note methods.
  The final assertion exposed SDK setup lyrics returning empty despite
  `sv_add_notes` reporting success; this is pending Task 26, not assumed to be
  clone corruption. `bridge-fixture-cleanup*-81964.json` proves that first test
  fixture was removed and the note count returned to zero.
- `bridge-live-81964-20261017T062339396760Z.json`: after explicitly setting and
  reading back the next fixture's lyrics, request 26 setLyrics(emoji) succeeded;
  request 27 getLyrics(handle 11) raised ConnectionResetError 10054 at
  `2026-10-17T06:23:39.543871Z`. No business RPC was retried.
- The corresponding `.veh.log` records `C0000374`, RIP `7ffa4ad52165`, PID
  `0x1402c` (81964), TID `0x3948`, FILETIME `01dd5e000c9e3d75`. Its stack_candidate
  entries are not an unwind and do not identify the heap-corrupting operation.
- The immediate process-handle check still said alive=true; a subsequent exact
  PID tasklist showed no process. The exit code is unknown. The runner now waits
  on that handle after failure; the change is verified by an offline mocked
  delayed-exit test, not another host crash.

Installed/local DLL hashes matched:
`df3cbbe548ed2d736ba70f7bdda9e649ac1d3511476e62c5e54bc5add20c06ad`.
SDK mock tests, native JSON/VEH regressions and full adapter build pass, with
existing warnings. Three offline live-harness tests pass. The full live suite
does not pass; no claim of stable host operation or complete Task 23 acceptance.

No recovery files were edited. The last test-created note was not removed before
termination. No post-failure restart was made. No current-PID dump was found in
the default CrashDumps directory; a bounded Application Error event query
returned no records, and cdb/procdump/windbg were not found on PATH. Task 32
requires native first-failure dump/unwind evidence to locate the corrupting
write; the last RPC alone is not causal evidence.

### 18.16 Native capture attempts and controlled baseline

> This section supersedes §18.15's no-restart checkpoint, not its recorded facts.

- An external WinAPI debugger experiment used DebugActiveProcess,
  DebugSetProcessKillOnExit(FALSE), GetThreadContext, StackWalk64 and
  MiniDumpWriteDump with local exception pointers (ClientPointers=FALSE).
  Three isolated-process tests passed: first/second-chance full-memory dumps
  with exception context, exit status, timeout detachment without killing the
  target, and rejection of invalid arguments/existing evidence.
- On the actual host, PID 68184 exited with `0xDEADC0DE` before the attach
  breakpoint/readiness marker and before any bridge business request. Evidence:
  `captures/exception-68184.log`. Do not reuse debugger attachment for this host.
  This is a different observation from C0000374; no protection bypass was tried.
- The user authorized `gsudo` after normal HKLM access was denied. Temporary
  app-local LocalDumps keys set only DumpFolder and DumpType=2; no global WER
  setting was changed. Both keys were removed and absence checked afterwards.
- WER self-check: synthetic PID 54772 exited C0000374 but produced no dump with
  SEM_NOGPFAULTERRORBOX. Removing only that flag from the disposable fixture
  yielded PID 68440's full dump, verified ExceptionStream/Memory64ListStream and
  exit code 3221226356. See `captures/wer-string-ownership/selfcheck.json`.
  The dump remains local/git-ignored. This does not establish the host's error mode.
- With app-local WER enabled, unchanged DLL hash
  `df3cbbe548ed2d736ba70f7bdda9e649ac1d3511476e62c5e54bc5add20c06ad`,
  PID 31304 reproduced the previous failure: request 27 getLyrics after an emoji
  setter reset the connection. The retained process handle reported alive=false
  and exit code `3221226356` (`0xC0000374`), agreeing with its VEH observation.
  No business request was retried. Trace and delta:
  `captures/bridge-live-31304-20261017T070546154091Z.{json,veh.log}`.
- No host dump appeared in the configured folder. The reason is not established.
  Native capture experiments and WER helpers are local tools indexed in
  `.agent-tools/AGENTS.md`; debugger attachment is explicitly prohibited for
  further host replays. A validated host exception unwind is still unavailable.

### 18.17 Native string argument ownership correction

> Static evidence: `captures/string-ownership-thunks.json`, generated by
  `tools/disas_function.py`; source VAs are in `sdk/src/sv_layout.h`.

The bridge and invoke.chain both tagged borrowed request buffers as native
STRING values. This representation is readable as UTF-8 but is not a native
String allocation. `STRING tag + 0x28` points to `0x1407FDA00`, which copies the
character pointer and atomically increments the DWORD at characters minus 16.
`Note.setLyrics` then retains that same pointer in the note (field +0x48) and
releases the previous string. Consequently the old SDK allowed reference-count
writes outside its input text and retained aliases to reusable request storage.

- `0x140805450` is a narrow-byte constructor, **not** a UTF-8 decoder. It encodes
  each non-ASCII byte separately. The historical UTF-8 label was wrong.
- `0x1408059A0` allocates a reference-counted String and copies validated UTF-8
  bytes, preserving Chinese and emoji. `0x140709960` releases a String reference
  through the host allocator; the empty singleton is handled by the host.
- `sv_thunk_invoke` validates all UTF-8 arguments before allocation, constructs
  call-local native Strings on the main thread, invokes the original method,
  then releases its temporary references even when the result tag is invalid.
  Callers' argument storage is unchanged. No note fields are written directly.
  Result/wrapper lifetime policy and legacy RPC parsing are unchanged.
- `test_thunk_strings.c` runs the production invoker with host-call stubs in a
  disposable executable. It reproduces native header retention, input aliasing
  and cleanup semantics: **16 failing assertions before the fix, zero after**.
  It covers ASCII, Chinese, emoji, empty strings, mixed arguments, invalid UTF-8,
  caller immutability and release balance. It is not a live host or allocator test.
- SDK mock groups 1–12, JSON/VEH/string regressions, three live-harness tests and
  the full adapter build pass. Existing SDK/dispatcher warnings remain.
- Deployed/local corrected DLL SHA256:
  `5de9fb022acafafd6a1b1a18663f650c029d7d03ebd1efdc4f5b86ea875f64a5`.
  PID 12772 passed the same complete 36-call live suite, including original-note
  marker preservation, fixture removal/count=0 and a 10-second post-test alive
  observation. Trace: `captures/bridge-live-12772-20261017T070837362441Z.json`;
  its VEH delta is empty. No recovery data was edited.

The ownership defect and its correction are verified. The formerly failing
sequence passes with the correction, but this does not prove every historical
host exit has the same cause or substitute for a validated exception unwind.
Task 23's JSON acceptance is complete; the historical fatal-unwind gap remains
separate diagnostic work in Task 32. The old
failed fixtures were not retroactively cleaned from recovery; only PID 12772's
new fixture cleanup was verified. Wrong-offset SDK string setters and their
narrow-byte constructor usage remain assigned to Tasks 24/26.

### 18.18 Non-attaching native handler unwind and aliasing comparison

- `SvCrashVeh` now calls Windows `CaptureStackBackTrace` and labels its bounded
  output `handler_frame`, distinct from raw `stack_candidate` matches. It records
  the original exception RSP/RCX/RDX separately; the handler stack includes the
  Windows exception dispatcher and is not presented as a context-based fatal dump.
- The actual host produced startup C++ observations in both PID 77260 and PID
  69536. Preserved records: `captures/veh-{77260,69536}.log`. Both processes stayed
  alive after these observations. This directly demonstrates that first-chance
  C++ activity does not establish death.
- IDA validated all six host return sites in the OS-unwound chain against actual
  call instructions: 140A0B7A7 <- call at 140A0B7A1 (RaiseException import);
  140035416 <- 140035411; 140036085 <- 140036080; 14000EBA2 <- 14000EB9F;
  140011EBF <- 140011EBC; 140A26173 <- 140A2616E (guarded indirect call).
  `sub_140A0B710` builds the MSVC exception arguments and raises E06D7363.
  These are validated startup exception frames, **not** the old fatal C0000374 stack.
- A single bounded baseline reconstructed eac4074 with only the new observer
  (SHA256 34647c1ef891f7283a535cbebb7969103a89995fa1d378e497fac7116e795219).
  Request 34 returned the clone's `line\nnext\tend` lyrics for the original note,
  instead of `JSON-check`. The process remained alive during the ten-second
  observation; no fatal exception was observed. The first failure was retained,
  without retry or subsequent fixture mutation. See
  `captures/bridge-live-77260-20261017T073840122668Z.json`.
- The corrected ABI was immediately rebuilt and restored (SHA256
  ba68bce324b2983ca1fd6e8e819d439de765db6f542f896871196a6b5c6b0b02).
  PID 69536 passed all 36 calls, original-lyrics preservation, fixture cleanup
  and the ten-second alive check:
  `captures/bridge-live-69536-20261017T074143866647Z.json`.
- Offline native regressions, SDK mock groups 1–12, adapter build and diff checks
  pass. Existing build warnings remain. No debugger attachment, WER changes or
  recovery edits were made. The old fatal exception unwind remains unavailable.

### 18.19 Native SDK name cores and undo verification

- `sv_track_set_name` and `sv_note_group_set_name` no longer overwrite +0x18.
  Both dispatch on the GUI thread through `host_set_name`: validate UTF-8, begin
  a native undo record, construct a UTF-8 String, then call the host name core
  with undo enabled. Host cores update +0x38 and notify through 140D9B120.
- Track core 140C0D960 and NoteGroup core 140C0E440 **consume** their by-value
  String argument. Official thunks 140BA96F0 and 140BB1230 return immediately
  afterwards without releasing it again. The earlier Task24 plan's additional
  caller release was corrected before implementation. See the generated
  `captures/name-core-ownership.json`; no raw reference-count writes were added.
- `test_native_names.c` exercises production access/core implementations with
  consuming core stubs: **28 failures before, zero after**. It covers both
  names, UTF-8, controls, empty/NULL strings, invalid UTF-8, protected adjacent
  fields, GUI dispatch failure, undo bracketing and exactly-once consumption.
- Added `sv_get_track_name` / `sv_set_track_name` RPCs using yyjson and typed
  track/name validation. The RPC buffer limit is `RPC_NAME_BYTES` in the
  dispatcher; see `docs/BRIDGE_JSON.md` for the wire contract.
- PID13256 passed 39 name requests, including three rename/readback/undo/redo/
  undo cycles, unchanged state after invalid input, and ten-second survival.
  Evidence: `captures/sdk-names-live-13256-20261017T075319235787Z.json`.
  The same process then passed all36 bridge calls, fixture cleanup and survival
  (`captures/bridge-live-13256-20261017T075353237254Z.json`). Both VEH deltas are empty.
- Deployed/local SHA256:
  `636250ddededcdcdc217f9163a75632e928a183d9542b33c2fb3c20f918e5ce9`.
  SDK build/mock tests, native regressions, adapter build and diff checks pass.
  Name checks are also wired as gate7 in verify_parity.py; the combined seven
  gates were not run in this milestone because voice/remaining setters are
  still assigned to Tasks25/26. No 7/7 or full API-parity claim is made.

### 18.20 Reference-offset transactions and the first C++ implementation slice

- User approved gradual C++ adoption with the public C ABI retained. The first
  slice is `sdk/src/sv_ref_offsets.cpp`; existing C modules are not recompiled as
  C++. MinGW G++17 compiles this module separately, with exceptions/RTTI disabled.
  Shared internal declarations have C linkage. Scoped session cleanup preserves
  the first failure and does not close an explicit caller-owned session. It is
  not a claim of safe unwinding through the host's MSVC exceptions.
- Reference offsets were previously read/written at unrelated +0x20/+0x28.
  Host time offset is int64 at +0x58; pitch is int32 at +0x60. Setters now use
  official thunk tables 1415995F0 / 14159B888 on the GUI thread, with an undo
  record and implicit session finish. Signed time and fractional pitch truncation
  match official readback. Unfinished parent-track edits are rejected before the
  host's script-context-dependent error path. Static evidence:
  `captures/ref-offset-abi.json`; layout constants live in `sdk/src/sv_layout.h`.
- Reference navigation is unified: C index 0 is track+0x3F0, even if the extra
  reference array exists; array entries start at index 1. Main-group/main-ref
  callers use that owner. Mock pitch range/truncation matches the live contract;
  reference-offset mock undo remains outside this slice.
- New strict JSON offset endpoints are documented in `docs/BRIDGE_JSON.md`.
  `test_native_offsets.c` exercises production C callers linked to the C++
  object, old-field protection, reference navigation, undo/finish notifications,
  dispatch failure, invalid input, early wrapper failure, unexpected result tags,
  caller-owned sessions and cleanup error precedence. All pass, together with
  `test_rpc_ref.c`, existing native regressions and three harness tests.
- SDK and adapter builds pass. A separate GCC-built C caller linked against
  `libsv_live.a` passed the native-name suite. The DLL retained all 140 named
  exports and the same imported DLL set; no libstdc++/libgcc runtime DLL was added.
  SDK/adapter builds use distinct temporary C++ object names. Existing C warnings
  remain; the new C++ module and boundary tests compile with `-Werror`.
- PID71964 passed 62 offset requests (four change/undo/redo/undo cycles), 39 name
  requests and all 36 bridge requests. Values were restored, the bridge note
  fixture was removed, and each suite survived its ten-second observation.
  All three VEH deltas are empty. Evidence:
  `captures/sdk-offsets-live-71964-20261017T124745728906Z.json`,
  `captures/sdk-names-live-71964-20261017T124756185206Z.json`,
  `captures/bridge-live-71964-20261017T124806558280Z.json`.
- Final deployed/local SHA256:
  `32f01dc140f51f994d27adb7b12fde913bc3edf6f33de74bc778b1476b594b23`.
  Earlier same-source verification on PID33096 also passed; the final rebuild
  separated the adapter's temporary object filename from the SDK's.
- Task26 remains open for mixer flags and remaining setters. Task25 is explicitly
  deferred. Full parity, all-reference/multi-track live coverage and visual pixel
  repaint verification were not run; no broader completion claim is made.

## 18.21 C++20 scalar transactions and readable object boundaries

- The private host module now builds as C++20, preserving the public C ABI and
  MinGW C build. No libstdc++ or libgcc runtime DLL import was introduced.
- TrackMixer is embedded at track+0x50, not a pointer at +0x30. Mute/solo belong
  to that mixer at +0x48/+0x49. Gain/pan are doubles at +0x38/+0x40. Note lyrics
  and phonemes are native strings at note+0x48/+0x50. Static call evidence is
  generated in `captures/scalar-setter-abi.json`, not hand-edited.
- Mute, solo, gain, pan, lyrics and phonemes use `host_set_value`: GUI dispatch,
  RTTI checks, official thunk, undo record and owned-session finish. Pitch/onset/
  duration continue using their already verified note mutation pipeline.
- Official Track.setBounced only notifies observers; no undo action is created.
  SDK preserves that exception. Note pitch-auto-mode has no mapped official setter
  and remains unverified. Voice mutations are still Task25, not part of this slice.
- Live FX offsets had no verified structured-value binding. They now return
  `SV_ERR_UNSUPPORTED` instead of accessing guessed DSP storage. The legacy mixer
  RPC reports that error and does not silently reset effects when only gain/pan
  are supplied. Mock FX remains a simulation, not proof of host support.
- VirtualQuery checks committed readable spans, rejecting guard/no-access/execute-
  only/freed pages and overflow. Typed object entries check a vtable in the host
  image. No pointer cache is used. This does not prove ownership or prevent races
  with external deletion. Thunk tags are classified as values; they are not reads.
- Native regressions, mocked C/C++ boundary tests, SDK build and adapter build
  pass. `test_memory.c` covers page boundaries, guard pages, freed memory, overflow
  and heap vtable rejection. Existing unrelated C warnings remain.
- PID6184 passed98 scalar,39 name,61 offset and36 bridge requests. PID77336
  repeated98 scalar and36 bridge requests after result strings were copied on the
  GUI thread. Six scalar undo/redo/undo cycles, original-value restoration, implicit
  session commits, invalid arguments and note cleanup passed; all VEH deltas empty,
  ten-second survival per suite. Evidence: captures with those PID prefixes.
- PID77336 deployed/local SHA256:
  `d418c7181e1dd61a9da1a8d61621063bb7fe6e59ddc31f8d5c22aa012aaed4f4`.
  The subsequent bridge array-span guard is covered by offline regressions; the
  next deployment must include it. Static C ABI check finds all86 required exports
  and140 total exports. Visual pixel repaint was not tested.

## 18.22 SDK layer migration and RE-free gate

- Task26/27 checkpoint is committed as `63ac02c`. Task28 moves host code to
  `sdk/backend/live/`, simulation to `sdk/backend/mock/`, and strict scalar RPC
  to `sdk/core/sv_rpc_scalar.c`. The former `sv_ref_offsets.cpp` is now
  `sv_scalar_setters.cpp`; the host-specific dispatcher is `sv_rpc_legacy.c`.
  Earlier ledger paths under `sdk/src/` describe historical locations.
- Public headers no longer contain a host VA. `tools/check_re_free.py` checks
  public/core host addresses, platform/backend includes and raw offset casts.
  Its two self-tests pass; it rejected the old public-header VA before cleanup.
  This lexical gate does not prove lifetime safety or parse arbitrary C syntax.
- SDK static libraries, mock DLL, adapter, native regressions and public-header
  compilation as C11/C++20 pass. Existing C warnings remain. Build evidence:
  `captures/layers-{sdk-build,adapter-build,regressions,abi}.log`.
- Rebuilt/deployed PID45868 passed98 scalar and36 bridge calls, value restoration,
  fixture cleanup and ten-second survival per suite. Both VEH deltas are empty.
  Evidence: `sdk-scalars-live-45868-*` and `bridge-live-45868-*`. DLL SHA256:
  `b8b7cdad82b8d945b5b9e05133581e8f18d06b3c435ac0cab71974d4de7b6f1e`.
  All86 required C exports /140 total and13 system imports verified; no C++ DLL
  dependency. The old seven-gate voice suite was not run or claimed as parity.

## 18.23 Task32 closure: C0000374 evidence status

Established facts (no speculation):

- Historical PID31304 (wrong String-argument-ownership build) failed request-27
  getLyrics and the exact process handle returned exit code `0xC0000374`
  (STATUS_HEAP_CORRUPTION). Recorded in `bridge-live-31304-*`.
- The ownership correction was proven by an isolated native regression (16
  failures before, zero after; §18.17) plus a same-sequence live before/after;
  corrected builds have since survived every bounded suite (§§18.21–18.22 and
  later runs) with empty VEH deltas.
- Startup `0xE06D7363` unwinds captured non-attaching were verified benign
  (§18.18) and are not the fatal stack.
- A validated C0000374 unwind has **not** been obtained, and under the standing
  constraints it cannot be: debugger attach terminates this host before any
  business RPC (PID68184, §18.16); app-local WER produced no host dump while
  capturing a disposable target correctly; blind baseline replay is prohibited
  and the causative binary no longer exists in the tree; recovery files were
  never modified.

External action required (any one suffices to close the gap if the exit ever
recurs): (a) user-authorized permanent `LocalDumps` registration for
`synthv-studio.exe` (the previous experiment enabled it only transiently for a
disposable target), or (b) explicit user authorization to attach a debugger to a
disposable host instance at the moment of a live failure. Until then, the fixed
ownership cause plus before/after regression remains the best supported
attribution; no further blind replay attempts will be made.
