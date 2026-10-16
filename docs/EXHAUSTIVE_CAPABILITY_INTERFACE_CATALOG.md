# Synthesizer V Studio 2 全量功能点与底层接口图谱总账 (Exhaustive Capability & Interface Catalog)

**目标**: 无死角、无遗漏地整理 `synthv-studio.exe`（98MB 解壳 PE（-fixed））中存在的**所有业务功能、对象模型、特权子系统与控制接口**（不管目前用不用得上，全部清盘归档）。  
**适用范围**: 原生 In-Process Hook 驱动开发、第三方 Native MCP Server 协议映射、逆向协议分析与完整自动化控制。

---

## 目录
1. [第一部分：全量对象模型类与成员详表 (11 个核心业务类)](#第一部分全量对象模型类与成员详表)
   * 1.1 `SV` 全局命名空间 (41 成员)
   * 1.2 `Project` 工程管理类 (15 成员)
   * 1.3 `Track` 音轨类 (11 成员)
   * 1.4 `TrackMixer` 混音器与效果器类 (12 成员)
   * 1.5 `MainEditorView` 主编排器视口与导航类 (24 成员)
   * 1.6 `NoteGroup` 音符组类 (12 成员)
   * 1.7 `NoteGroupReference` 音符组引用与声音属性类 (17 成员)
   * 1.8 `Note` 音符实体类 (18 成员)
   * 1.9 `Automation` 参数自动化曲线类 (14 成员)
   * 1.10 `PitchControlCurve` 与 `PitchControlPoint` 音高控制类 (22 成员)
   * 1.11 `PlaybackControl` 走带状态机类 (7 成员)
   * 1.12 未公开轻量对象: `RetakeList`、`VoiceInfo`、`Group`、`WidgetValue`
2. [第二部分：七大特权核心底层子系统 (官方沙箱 0% 可见)](#第二部分七大特权核心底层子系统)
   * 2.1 AI 智能扒谱与音频转写 (`Audio2Score`)
   * 2.2 编程式多格式音频离线渲染与 Stems 分轨导出 (`ProjectStreamingMixer`)
   * 2.3 AI 多候选重唱与情绪变体生成 (`RetakeList`)
   * 2.4 跨宿主工程双向转换系统 (`FormatConverters`)
   * 2.5 纯内存声库模型管理与音色预设 (`DatabaseManager`)
   * 2.6 自定义发音字典与音素微调子系统 (`PhonemeDictionary`)
   * 2.7 伴奏瞬态打击点自动测速 (`autoTempoDetection`)
3. [第三部分：全量参数曲线、乐理调式与效果器 Schema 字典](#第三部分全量参数曲线乐理调式与效果器-schema-字典)
   * 3.1 9 大参数自动化曲线 (Automation Curves)
   * 3.2 9 种系统乐理调式 (Scales)
   * 3.3 4 大混音器效果器模块 (DSP FX)

---

## 第一部分：全量对象模型类与成员详表

### 1.1 `SV` 全局命名空间 (41 成员)
全局根单例，脚本层通过全局变量 `SV` 访问。

| 成员名称 | 类别 | 签名 / 规范 | 功能与底层机制 |
|---|---|---|---|
| `getProject` | 方法 | `() -> Project` | 获取当前活动工程对象 |
| `getMainEditor` | 方法 | `() -> MainEditorView` | 获取主编辑视口控制器 |
| `getPlayback` | 方法 | `() -> PlaybackControl` | 获取走带与播放引擎 |
| `getArrangement` | 方法 | `() -> ArrangementView` | 获取编排总览图控制器 |
| `create` | 方法 | `(className: string, ...) -> Object` | 对象工厂，原生支持 13 类（含 VoiceInfo 等） |
| `pitch2Freq` | 方法 | `(pitch: number) -> number` | 纯 SSE 浮点音高转频率（严格大写 F） |
| `freq2Pitch` | 方法 | `(freq: number) -> number` | 频率转 MIDI 半音数 |
| `scaleTypes` | 方法 | `() -> array<string>` | 获取系统支持的 9 种调式名称 |
| `scaleNotes` | 方法 | `() -> array<string>` | 获取当前调式下的音名列表 |
| `blackKey` | 方法 | `(pitch: number) -> boolean` | 判断指定音高是否为钢琴黑键 |
| `seconds2Blick` | 方法 | `(seconds: number) -> number` | 时间秒数转 Blick 内部时钟单位 |
| `blick2Seconds` | 方法 | `(blick: number) -> number` | Blick 内部时钟单位转秒数 |
| `quarter2Blick` | 方法 | `(quarters: number) -> number` | 四分音符拍数转 Blick |
| `blick2Quarter` | 方法 | `(blick: number) -> number` | Blick 转四分音符拍数 |
| `blickRoundDiv` | 方法 | `(dividend: number, divisor: number) -> number` | Blick 整数对齐除法 |
| `blickRoundTo` | 方法 | `(val: number, unit: number) -> number` | Blick 栅格对齐舍入 |
| `getPhonemesForGroup` | 方法 | `(group: NoteGroup) -> array` | 获取指定音符组由 AI 预测生成的音素时序串 |
| `getComputedPitchForGroup` | 方法 | `(group: NoteGroup) -> array` | 读取声学模型自动计算生成的真实音高曲线点列 |
| `getComputedAttributesForGroup`| 方法 | `(group: NoteGroup) -> table` | 读取神经网络为该组计算的时长/发音属性 |
| `refreshSidePanel` | 方法 | `(panelId: string) -> void` | 强制刷新宿主右侧特定属性面板渲染 |
| `getHostInfo` | 方法 | `() -> table` | 获取宿主版本、系统平台、语言环境 |
| `getHostClipboard` | 方法 | `() -> string` | 获取宿主内部剪贴板文本 |
| `setHostClipboard` | 方法 | `(text: string) -> void` | 写入宿主内部剪贴板 |
| `showMessageBox` | 方法 | `(title: string, msg: string) -> void` | 同步阻塞弹窗信息框 |
| `showMessageBoxAsync` | 方法 | `(title: string, msg: string, cb: function) -> void`| 异步非阻塞信息框 |
| `showOkCancelBox` | 方法 | `(title: string, msg: string) -> boolean` | 确定/取消确认框 |
| `showOkCancelBoxAsync` | 方法 | `(title: string, msg: string, cb: function) -> void`| 异步确定/取消框 |
| `showYesNoCancelBox` | 方法 | `(title: string, msg: string) -> number` | 是/否/取消确认框 |
| `showYesNoCancelBoxAsync`| 方法 | `(title: string, msg: string, cb: function) -> void`| 异步是/否/取消框 |
| `showInputBox` | 方法 | `(title: string, defaultText: string) -> string` | 单行文本输入对话框 |
| `showInputBoxAsync` | 方法 | `(title: string, defaultText: string, cb: function) -> void` | 异步文本输入对话框 |
| `showCustomDialog` | 方法 | `(dialogDef: table) -> table` | 自定义表单控件对话框 |
| `showCustomDialogAsync` | 方法 | `(dialogDef: table, cb: function) -> void` | 异步自定义对话框 |
| `setTimeout` | 方法 | `(ms: number, cb: function) -> void` | 单次定时器（宿主主线程回调） |
| `print` | 方法 | `(text: string) -> void` | 向宿主脚本调试控制台输出日志 |
| `finish` | 方法 | `() -> void` | 显式通知宿主当前脚本执行收尾 |
| `QUARTER` | 常数 | `705600000` | 一个四分音符代表的 Blick 恒定数值 |
| `__interrupt__` | 内部 | `() -> void` | 内部协程打断信号 |
| `_tmp_func` | 内部 | 动态函数占位 | 内部闭包暂存槽 |
| `Scripts` | 属性 | 表对象 | 宿主已加载脚本列表镜像 |
| `unknown` | 内部 | 占位对象 | 异常返回兜底类型 |

---

### 1.2 `Project` 工程管理类 (15 成员)
由 `SV:getProject()` 返回，代表当前打开的乐曲工程全貌。

| 成员名称 | 类别 | 签名 / 规范 | 功能与底层机制 |
|---|---|---|---|
| `newUndoRecord` | 方法 | `() -> void` | **[隐藏 API]** 向 UndoManager 强行压入撤销桩点 (`0x140ba1370`) |
| `getFileName` | 方法 | `() -> string` | 获取当前工程的文件绝对路径（未保存则为空） |
| `getDuration` | 方法 | `() -> number` | 获取工程总时长（以 Blick 为单位） |
| `getTimeAxis` | 方法 | `() -> TimeAxis` | 获取全局节拍速度时钟轴对象 |
| `getNumTracks` | 方法 | `() -> number` | 获取当前工程内的音轨总数 |
| `getTrack` | 方法 | `(index: number) -> Track` | 按 1-based 索引获取音轨实例 |
| `addTrack` | 方法 | `(track: Track) -> void` | 向工程追加一条新建音轨 |
| `removeTrack` | 方法 | `(index: number) -> void` | 从工程移除指定索引的音轨 |
| `getNumNoteGroupsInLibrary` | 方法 | `() -> number` | 获取工程全局库（Library）原型组总数 |
| `getNoteGroup` | 方法 | `(index: number) -> NoteGroup`| 获取工程全局库中的指定音符组原型 |
| `addNoteGroup` | 方法 | `(group: NoteGroup) -> void` | 向全局库注册一个新的音符组原型 |
| `removeNoteGroup` | 方法 | `(index: number) -> void` | 从全局库中注销指定的音符组原型 |
| `clone` | 方法 | `() -> Project` | 内存全量深拷贝工程镜像 |
| `getUUID` | 方法 | `() -> string` | 获取工程的全局唯一 GUID 标识字符串 |
| `getName` / `setName` | 方法 | `(name: string) -> void` | 读写工程显示标题 |

---

### 1.3 `Track` 音轨类 (11 成员)
由 `project:getTrack(i)` 返回，代表一条独立的人声/伴奏音轨。

| 成员名称 | 类别 | 签名 / 规范 | 功能与底层机制 |
|---|---|---|---|
| `getName` | 方法 | `() -> string` | 获取音轨名称 |
| `setName` | 方法 | `(name: string) -> void` | 设置音轨名称 |
| `getMixer` | 方法 | `() -> TrackMixer` | 获取该轨道的混音器通道实例 |
| `getNumGroups` | 方法 | `() -> number` | 获取该轨道包含的音符组引用总数 |
| `getGroupReference` | 方法 | `(index: number) -> NoteGroupReference` | 按 1-based 索引获取该轨上的组引用 |
| `addGroupReference` | 方法 | `(ref: NoteGroupReference) -> void` | 向该轨道添加音符组引用 |
| `removeGroupReference` | 方法 | `(index: number) -> void` | 移除指定索引的组引用 |
| `getDisplayColor` | 方法 | `() -> string` | 获取该轨在编排界面的十六进制颜色值 (如 `ffaa00`) |
| `setDisplayColor` | 方法 | `(colorHex: string) -> void`| 设置该轨的显示颜色 |
| `isBounced` | 方法 | `() -> boolean` | 当前音轨是否已被冻结/渲染为音频缓存 |
| `setBounced` | 方法 | `(bounced: boolean) -> void` | 切换音轨的冻结状态 |
| `getDisplayOrder` | 方法 | `() -> number` | 获取该轨道在主编排界面的垂直排序号 |

---

### 1.4 `TrackMixer` 混音器与效果器类 (12 成员)
由 `track:getMixer()` 返回，控制该轨道的音量增益、声像、静音、独奏以及 4 大 DSP 效果器。

| 成员名称 | 类别 | 签名 / 规范 | 功能与底层机制 |
|---|---|---|---|
| `getFxParams` | 方法 | `() -> table` | **[隐藏 API]** 读取 4 大模块完整效果器参数树 (`0x140ba7750`) |
| `setFxParams` | 方法 | `(params: table) -> void` | **[隐藏 API]** 写入 4 大模块效果器参数 (`0x140ba42a0`) |
| `getGainDecibel` | 方法 | `() -> number` | 获取当前推子增益电平分贝值（默认 0.0 dB） |
| `setGainDecibel` | 方法 | `(dB: number) -> void` | 设置推子增益电平（范围 `[-96.0, 12.0]`） |
| `getPan` | 方法 | `() -> number` | 获取当前主声像（范围 `[-1.0, 1.0]`，0 为中置） |
| `setPan` | 方法 | `(pan: number) -> void` | 设置主声像偏移 |
| `isMuted` | 方法 | `() -> boolean` | 判断当前音轨是否处于静音状态 |
| `setMuted` | 方法 | `(muted: boolean) -> void` | 切换静音开关 |
| `isSolo` | 方法 | `() -> boolean` | 判断当前音轨是否处于独奏（Solo）状态 |
| `setSolo` | 方法 | `(solo: boolean) -> void` | 切换独奏开关 |
| `setVoice` | 方法 | `(voiceTable: table) -> void` | 混音器级音色快捷重载 |
| `type` | 属性 | `string` | **[隐藏属性]** 返回类型描述字符串 `"TrackMixer"` |

---

### 1.5 `MainEditorView` 主编排器视口与导航类 (24 成员)
由 `SV:getMainEditor()` 返回，控制主编排器主视口、钢琴卷帘窗缩放、焦点与选择状态。

| 成员名称 | 类别 | 签名 / 规范 | 功能与底层机制 |
|---|---|---|---|
| `setCurrentGroup` | 方法 | `(groupRef: NoteGroupReference) -> void`| **[隐藏 API]** 视口聚焦并打开指定音符组 (`0x140b96010`) |
| `setCurrentTrack` | 方法 | `(track: Track) -> void` | **[隐藏 API]** 激活切换至指定音轨 (`0x140b964f0`) |
| `getCurrentGroup` | 方法 | `() -> NoteGroupReference` | 获取当前正处于编辑打开状态的音符组引用 |
| `getCurrentTrack` | 方法 | `() -> Track` | 获取当前高亮激活选中的音轨实例 |
| `setTimeLeft` | 方法 | `(seconds: number) -> void` | 设置主视口可视区域最左端对应的时间秒数 |
| `setTimeRight` | 方法 | `(seconds: number) -> void` | 设置主视口可视区域最右端对应的时间秒数 |
| `setTimeScale` | 方法 | `(scale: number) -> void` | 调整主时间轴的水平缩放因子（像素/Blick） |
| `setValueCenter` | 方法 | `(semitone: number) -> void` | 设置钢琴卷帘垂直中心对应的音高（如 60 为中央 C） |
| `snap` | 方法 | `(blick: number) -> number` | 将给定的 Blick 时间按当前吸附网格精度对齐 |
| `getSelection` | 方法 | `() -> SelectionState` | 获取当前选中的音符/音符组选择集状态对象 |
| `getNavigation` | 方法 | `() -> NavigationControl` | 获取导航器小地图控制句柄 |
| `getCoordinateSystem` | 方法 | `() -> CoordinateSystem` | 获取视口当前屏幕像素到时间/音高的坐标映射矩阵 |

---

### 1.6 `NoteGroup` 音符组类 (12 成员)
代表一个纯粹的音符容器（原型组），包含音符列表、音高控制曲线与声调参数。

| 成员名称 | 类别 | 签名 / 规范 | 功能与底层机制 |
|---|---|---|---|
| `getNumNotes` | 方法 | `() -> number` | 获取该组内包含的音符总数 |
| `getNote` | 方法 | `(index: number) -> Note` | 按 1-based 索引获取音符实例 |
| `addNote` | 方法 | `(note: Note) -> void` | 向该组追加一个新的音符 |
| `removeNote` | 方法 | `(index: number) -> void` | 移除指定索引的音符 |
| `setScale` | 方法 | `(scale: {root, type}) -> void` | **[隐藏 API]** 设置该组的乐理音阶调式约束 (`0x140bb1460`) |
| `getScale` | 方法 | `() -> table` | **[隐藏 API]** 读取当前音阶调式字典 (`0x140bb1460`) |
| `getParameter` | 方法 | `(type: string) -> Automation` | 获取指定类型的参数自动化曲线实例（如 `"loudness"`） |
| `addPitchControl` | 方法 | `(curve: PitchControlCurve) -> void` | 向该组追加自定义音高控制曲线 |
| `removePitchControl`| 方法 | `(index: number) -> void` | 移除指定音高控制曲线 |
| `getNumPitchControls`| 方法 | `() -> number` | 获取该组绑定的音高控制曲线数量 |
| `getPitchControl` | 方法 | `(index: number) -> PitchControlCurve` | 获取指定索引的音高控制曲线 |
| `getName` / `setName` | 方法 | `(name: string) -> void` | 读写该音符组的显示名称 |
| `getUUID` | 方法 | `() -> string` | 获取该音符组的唯一识别 GUID |
| `clone` | 方法 | `() -> NoteGroup` | 深度克隆该组（包含内部所有音符与参数） |

---

### 1.7 `NoteGroupReference` 音符组引用类 (17 成员)
由 `track:getGroupReference(i)` 返回，代表音符组在特定音轨上的“实例时间切片”，负责音色绑定与位置时序。

| 成员名称 | 类别 | 签名 / 规范 | 功能与底层机制 |
|---|---|---|---|
| `getVoice` | 方法 | `() -> table` | **[隐藏 API]** 读取当前声音参数表（含合唱人数 `singers`） |
| `setVoice` | 方法 | `(voiceTable: table) -> void` | **[隐藏 API]** 写入声音参数表（`singers` 夹紧 `[1,16]`） |
| `getTarget` | 方法 | `() -> NoteGroup` | 获取其引用的底层音符组原型实体 |
| `setTarget` | 方法 | `(group: NoteGroup) -> void` | 重定向其引用的音符组原型 |
| `getTimeOffset` | 方法 | `() -> number` | 获取该组在音轨时间轴上的起始 Blick 时间偏移 |
| `setTimeOffset` | 方法 | `(blick: number) -> void` | 移动该组在轨道上的起始位置 |
| `getPitchOffset` | 方法 | `() -> number` | 获取该组引用的全局半音移调值（Pitch Offset） |
| `setPitchOffset` | 方法 | `(semitones: number) -> void` | 设置全局半音移调 |
| `getDuration` | 方法 | `() -> number` | 获取引用的音符组在时间轴上的持续总时长 |
| `getOnset` / `getEnd` | 方法 | `() -> number` | 获取该组在工程绝对时间轴上的开始/结束 Blick |
| `isMain` | 方法 | `() -> boolean` | 判断是否为该轨道的主引用（Main Reference） |
| `isInstrumental` | 方法 | `() -> boolean` | 判断是否为纯伴奏音频组 |
| `isMuted` / `setMuted` | 方法 | `(muted: boolean) -> void` | 单独静音该组引用 |
| `getIndexInParent` | 方法 | `() -> number` | 获取其在父级轨道引用列表中的索引序号 |
| `clone` | 方法 | `() -> NoteGroupReference` | 浅层克隆引用（跨轨借用声库模型的关键方法） |

---

### 1.8 `Note` 音符实体类 (18 成员)
由 `group:getNote(i)` 返回，代表单个歌唱音符。

| 成员名称 | 类别 | 签名 / 规范 | 功能与底层机制 |
|---|---|---|---|
| `getPitch` | 方法 | `() -> number` | 获取音高半音数值（如 60 代表 C4） |
| `setPitch` | 方法 | `(semitone: number) -> void` | 设置音高数值 |
| `getOnset` | 方法 | `() -> number` | 获取相对音符组起始位置的 Blick 偏移 |
| `setOnset` | 方法 | `(blick: number) -> void` | 调整音符起始位置 |
| `getDuration` | 方法 | `() -> number` | 获取音符发音持续时间（Blick） |
| `setDuration` | 方法 | `(blick: number) -> void` | 调整音符时长 |
| `getEnd` | 方法 | `() -> number` | 获取音符结束位置（`onset + duration`） |
| `getLyrics` | 方法 | `() -> string` | 获取当前填入的歌词字词 |
| `setLyrics` | 方法 | `(lyrics: string) -> void` | 设置歌词（自动触发后台音素字典映射） |
| `getPhonemes` | 方法 | `() -> string` | 获取当前音素注音（如 `"k a"`，多音素以空格分隔） |
| `setPhonemes` | 方法 | `(phonemes: string) -> void` | 强制手动重写音素（覆盖默认发音字典） |
| `getAttributes` | 方法 | `() -> table` | 获取歌唱细部属性字典（如辅音长度、音准偏移） |
| `setAttributes` | 方法 | `(attr: table) -> void` | 批量写入细部发音属性 |
| `getMusicalType` | 方法 | `() -> string` | 获取歌唱发音模式（`"sing"` 或 `"rap"` 念白模式） |
| `getRapAccent` | 方法 | `() -> number` | 获取 Rap 模式下的重音节律强度 |
| `getLanguageOverride` | 方法 | `() -> string` | 获取音符独享的强制语种覆盖代码 |
| `setLanguageOverride` | 方法 | `(lang: string) -> void` | 单独设置该音符的发音语种（如 `"japanese"`） |
| `getDetune` / `setDetune` | 方法 | `(cents: number) -> void` | 设置该音符的微音程微调值（Cents） |
| `getIndexInParent` | 方法 | `() -> number` | 获取在音符组中的序号 |
| `clone` | 方法 | `() -> Note` | 复制音符实体 |

---

### 1.9 `Automation` 参数自动化曲线类 (14 成员)
由 `group:getParameter(type)` 返回，控制响度、气音、张力等 9 大连续包络。

| 成员名称 | 类别 | 签名 / 规范 | 功能与底层机制 |
|---|---|---|---|
| `get` | 方法 | `(blick: number) -> number` | 读取特定绝对 Blick 时间点上的曲线实际插值结果 |
| `add` | 方法 | `(blick: number, val: number) -> void`| 插入一个新的参数控制锚点 |
| `remove` | 方法 | `(blick: number) -> void` | 移除指定时间点附近的控制点 |
| `removeAll` | 方法 | `() -> void` | 清空整条参数曲线的所有控制点 |
| `getAllPoints` | 方法 | `() -> array<[blick, val]>` | 获取整条曲线上全部原始锚点坐标二维数组 |
| `getPoints` | 方法 | `(begin: number, end: number) -> array` | 读取指定时间区间内的控制点列表 |
| `getLinear` | 方法 | `(begin, end, step) -> array` | 按固定步长线性采样出数值数组（适于可视化/分析） |
| `simplify` | 方法 | `(tolerance: number) -> void` | 运行道格拉斯-普克（DP）算法剔除冗余平坦锚点 |
| `getInterpolationMethod` | 方法 | `() -> string` | 返回曲线插值方式（`"linear"`, `"cosine"`, `"cubic"`）|
| `getDefinition` | 方法 | `() -> table` | 获取该参数的元数据：`typeName`, `displayName`, `range` |
| `type` | 属性 | `string` | 参数类型名称（如 `"tension"`） |

---

### 1.10 `PitchControlCurve` 与 `PitchControlPoint` (22 成员)

#### `PitchControlCurve` (音高控制曲线)
* `getPoints()` / `setPoints(array)`: 读写整条曲线上的音高点列（`Argument must be an array.`）
* `getValueAt(blick)`: 计算指定时间的半音偏移
* `getPitch()` / `setPitch(pitch)`: 读写基准参考音高
* `getPosition()` / `setPosition(pos)`: 读写曲线在音符组中的相对位置
* `type`: 属性，返回 `"PitchControlCurve"`

#### `PitchControlPoint` (单个音高微调控制点)
* `isTemporary()`: **[隐藏 API]** 判断是否为拖拽操作中的临时瞬态点 (`0x140bb5e70`)
* `getPitch()` / `setPitch(pitch)`: 该点对应的半音微调偏移
* `getPosition()` / `setPosition(pos)`: 该点的时间位置
* `type`: 属性，返回 `"PitchControlPoint"`

---

### 1.11 `PlaybackControl` 走带状态机类 (7 成员)
由 `SV:getPlayback()` 返回，全成员均为官方沙箱隐藏 API：

| 成员名称 | 签名 | 底层 C 入口 | 行为说明 |
|---|---|---|---|
| `getStatus` | `() -> string` | **`0x140b95260`** | 读取引擎底层标志：`"playing"`, `"looping"`, `"stopped"` |
| `getPlayhead` | `() -> number` | **`0x140b954d0`** | 高精度返回播放头秒数（double in `xmm0`） |
| `play` | `() -> void` | **`0x140b94d60`** | 启动走带播放 |
| `pause` | `() -> void` | `0x140b94d60` 分支 | 暂停当前走带 |
| `stop` | `() -> void` | `0x140b94d60` 分支 | 停止走带并使时间头归位 |
| `seek` | `(sec: number) -> void` | `0x140b94d60` 分支 | 调整播放指针绝对秒数 |
| `loop` | `(enabled: bool) -> void` | `0x140b94d60` 分支 | 切换循环走带开关 |

---

### 1.12 未公开轻量对象: `RetakeList`、`VoiceInfo`、`Group`、`WidgetValue`

* **`RetakeList`** (AI 多版本重唱列表):
  * `getNumTakes()`: 获取候选版本总数
  * `generateTake()`: 请求声学模型生成新方案
  * `setActiveTake(index)`: 激活并试听指定候选版本
  * `deleteTake(index)`: 删除指定候选
* **`VoiceInfo`** (声库与音色配置体):
  * `singers`: 合唱声道数（`[1, 16]`）
  * `spacing`: 合唱时间离散度
  * `vocalModeParams`: 声线参数权重字典
  * `languageOverride`: 全局语种强制覆盖
  * `phonesetOverride`: 音素表强制覆盖
* **`Group`** (全局库原型组):
  * `getUUID()`, `getName()`, `setName()`, `getNumNotes()`, `getNote()`
* **`WidgetValue`** (UI 控件自动化值绑定包装器):
  * `expValueX`, `expValueY`, `strength`, `leftOffset`

---

## 第二部分：七大特权核心底层子系统 (官方沙箱 0% 可见)

### 2.1 AI 智能扒谱与音频转写 (`Audio2Score`)
* **底层类**: `Audio2ScoreAnalysisTask`（RTTI 位于 `0x1418c7e00`）
* **可控参数 (全量暴露)**:
  1. `audioTranscriptionOnsetSensitivity` (float): 起音切分灵敏度
  2. `audioTranscriptionLanguage` (enum): `"Chinese"`, `"Japanese"`, `"English"`
  3. `audioTranscriptionTransferPitch` (bool): 是否提取原音频真实音高曲线
  4. `audioTranscriptionEnableLyrics` (bool): 是否启用 ASR 语音识别自动填词
  5. `audioTranscriptionPitchCorrection` (bool): 是否自动半音吸附纠偏

### 2.2 编程式多格式音频离线渲染与 Stems 分轨导出 (`ProjectStreamingMixer`)
* **底层类**: `ProjectStreamingMixer`（RTTI 位于 `0x1418d7334`）
* **导出配置体 (`ExportAudioConfig`) 全量参数**:
  1. `destination`: 输出文件路径
  2. `sampleRate`: 44100 / 48000 / 96000 / 192000 Hz
  3. `bitDepth`: 16bit / 24bit / 32-bit float
  4. `numChannels`: 1 (单声道) 或 2 (立体声)
  5. `exportMixDown`: 是否导出总线母带混缩
  6. `aspirationFormat`: 气音独立导出格式（`"isolated"`）
  7. `exportPitch`: 是否伴随导出音高数据（CSV/MIDI）
  8. `bypassEffects`: 是否 Bypass 音轨效果器（纯干声导出）
  9. `bypassGain` / `bypassPan`: 是否 Bypass 推子增益与声像
  10. `blickAbsoluteBegin` / `blickAbsoluteEnd`: 精确小节时间选区

### 2.3 AI 多候选重唱与情绪变体生成 (`RetakeList`)
* **底层符号**: `0x141361f08`, `0x141597e50`
* **能力点**:
  1. 并发请求声学神经网络针对指定音符区间生成多组不同音高走势和音色情绪的候选；
  2. 运行时无损切换当前选区的活跃 Take 进行即时对比。

### 2.4 跨宿主工程双向转换系统 (`FormatConverters`)
* **格式解析器矩阵**:
  1. `.mid` / `.midi`: Standard MIDI File (SMF)
  2. `.musicxml` / `.xml`: MusicXML 3.0 / 4.0
  3. `.vsqx`: VOCALOID 3/4 Project
  4. `.ust`: UTAU Sequence Text
  5. `.ccs`: CeVIO Creative Studio Project
  6. `.s5p`: Synthesizer V R1 Legacy Project

### 2.5 纯内存声库模型管理与音色预设 (`DatabaseManager`)
* **底层单例**: `DatabaseManager`（RTTI 位于 `0x1418c91b9`）
* **能力点**:
  1. 纯内存遍历 `VoiceDatabase` 数组，获取已安装 100 款声库全量结构（0 磁盘 I/O）；
  2. 内存直调 `Track::setVoiceDatabase`，实时热切换目标轨道的声学 DNN 神经网络模型；
  3. `voicePresetName`: 音色参数包一键加载与应用。

### 2.6 自定义发音字典与音素微调子系统 (`PhonemeDictionary`)
* **底层组件**: `DictionaryPanel`（RTTI 位于 `0x1413890f0`）
* **能力点**:
  1. 运行时动态注入与挂载专有名词自定义字音字典；
  2. 音素细粒度控制：`usingPhonemeTimings`（时序微调）、`usingPhonemePosition`（偏移量）、`usingPhonemeActivity`（咬字清晰度）。

### 2.7 伴奏瞬态打击点自动测速 (`autoTempoDetection`)
* **底层入口**: `autoTempoDetection`（符号位于 `0x14134a768`）
* **能力点**:
  1. 传入音频伴奏波形，自动提取瞬态点（Transients）；
  2. 自动拟合 BPM 并自动在 `TimeAxis` 上打桩小节与速度标记。

---

## 第三部分：全量参数曲线、乐理调式与效果器 Schema 字典

### 3.1 9 大参数自动化曲线 (Automation Curves)

| 参数标识 (ID) | 中文名称 | 物理单位 | 允许取值区间 | 默认值 | 艺术表现效果说明 |
|---|---|---|---|---|---|
| `pitchDelta` | 音高偏差 | 音分 (cents) | `[-1200.0, 1200.0]` | `0.0` | 连续音高滑音、滑音过渡与手绘颤音 |
| `vibratoEnv` | 颤音包络 | 标量 (scalar) | `[0.0, 2.0]` | `1.0` | 控制自动颤音算法的振幅倍率 |
| `loudness` | 响度增益 | 分贝 (dB) | `[-48.0, 12.0]` | `0.0` | 控制歌声声强、渐强渐弱动态 |
| `tension` | 发音张力 | 标量 (scalar) | `[-1.0, 1.0]` | `0.0` | 负值松弛慵懒，正值紧绷有爆发力 |
| `breathiness` | 气声分量 | 标量 (scalar) | `[-1.0, 1.0]` | `0.0` | 增加人声呼吸感、耳语感与叹气声 |
| `voicing` | 发声度 | 标量 (scalar) | `[0.0, 1.0]` | `1.0` | 清浊音比例，设为 0 可模拟纯气声耳语 |
| `gender` | 性别共振峰 | 标量 (scalar) | `[-1.0, 1.0]` | `0.0` | 负值幼态/女声化，正值浑厚/男声化 |
| `toneShift` | 基频移调 | 半音 (semitones) | `[-12.0, 12.0]` | `0.0` | 音色共振峰移调（改变声道物理长度感）|
| `mouthOpening` | 张嘴度 | 标量 (scalar) | `[-1.0, 1.0]` | `0.0` | 模拟歌手张嘴幅度，改变元音明亮度与开阔感 |

---

### 3.2 9 种系统乐理调式 (Scales)

逆向确证于 `.rdata` 符号表的标准调式名称列表：
1. `major`: 大调式（自然大调）
2. `natural_minor`: 自然小调式
3. `harmonic_minor`: 和声小调式（升第 VII 级音）
4. `melodic_minor`: 旋律小调式（上行升 VI、VII 级音）
5. `dorian`: 多利亚调式（中古教会调式）
6. `phrygian`: 弗里吉亚调式
7. `lydian`: 利底亚调式
8. `mixolydian`: 混合利底亚调式
9. `locrian`: 洛克里亚调式

---

### 3.3 4 大混音器效果器模块 (DSP FX)

解密自 `0x140c56aa0` 序列化器的完整结构体定义：

```lua
{
  -- 1. 空间声像与早期反射 (Room Sound)
  room = {
    enabled = boolean,          -- 模块总开关
    positionX = float,         -- 横向声像位置 [-1.0, 1.0] (负左正右)
    positionY = float,         -- 纵深距离 [0.0, 10.0] (数值越大离话筒越远)
    size = float,              -- 房间物理体积尺寸
    reflectionGain = float     -- 早期反射声增益 (dB)
  },

  -- 2. 均衡器模块 (Post-Room EQ / "eq")
  postRoomEq = {
    enabled = boolean,          -- 均衡器总开关
    filters = array,           -- 滤波段列表
    freq = float,              -- 截止/中心频率 (Hz)
    gain = float,              -- 频段提升/衰减增益 (dB)
    lowShelf = boolean         -- 低频搁架滤波切换 (true: 搁架, false: 参量峰值)
  },

  -- 3. 动态压缩器 (Compressor)
  compressor = {
    enabled = boolean,          -- 压缩器总开关
    attack = float,            -- 启动压制时间 (秒，如 0.01)
    ratio = float,             -- 压缩比率 (如 4.0 代表 4:1)
    threshold = float          -- 启动阈值 (dB，如 -18.0)
  },

  -- 4. 算法混响总线 (Reverb)
  reverb = {
    enabled = boolean,          -- 混响总开关
    type = string,             -- 混响类型枚举: "room" | "hall" | "clean"
    preDelay = float,          -- 预延时时间 (秒)
    decay = float,             -- 混响衰减时间 (秒)
    dryWetRatio = float        -- 干湿比率 [0.0, 1.0] (0 为纯干声, 1 为纯湿声)
  }
}
```

---

## 总结：已就绪的全景资产一览

* **全景图谱文档**: 本文档 [`docs/EXHAUSTIVE_CAPABILITY_INTERFACE_CATALOG.md`](docs/EXHAUSTIVE_CAPABILITY_INTERFACE_CATALOG.md)
* **机器可读元数据**: [`captures/exhaustive-capability-catalog.json`](../captures/exhaustive-capability-catalog.json)
* **100 款声库元数据全集**: [`captures/available-singers.json`](../captures/available-singers.json)
* **特权子系统详表**: [`docs/PRIVILEGED_SUBSYSTEMS_MAP.md`](PRIVILEGED_SUBSYSTEMS_MAP.md)
* **生产级代理 DLL 工程**: [`tools/version_proxy/`](../tools/version_proxy/)
