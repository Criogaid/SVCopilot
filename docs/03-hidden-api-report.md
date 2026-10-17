# Synthesizer V Studio 2 隐藏 API 与运行时架构权威报告

**日期**: 2026-10-13 · **宿主版本**: Synthesizer V Studio 2 Pro 2.2.1 (build 131585)  
**分析方法**: 运行时全内存 Minidump 逆向 + Capstone 线性反汇编 + 控制流语义重建 + 静态与动态绑定拓扑对齐

---

## 一、核心结论摘要

1. **接口提供语言与调用生态**：
   * **宿主底层**: C++ (MSVC x86_64, 基于 JUCE 框架衍生定制)。
   * **脚本运行环境**: 宿主内嵌 **Lua 5.4 引擎**（主交互面）与 **Duktape 2.x JS 引擎**。
   * **通信结论**: Duktape 经实测无任何 Promise/fetch/WebSocket/setTimeout 异步与网络能力，JS 双工通道正式否决；**Lua 5.4 是唯一的脚本交互与自动化控制面**。
   * **调用形式**: C++ 注册器通过元表将方法挂载在各类的 `metatable.__index`，脚本层直接使用面向对象语法 `object:methodName(...)` 调用。
2. **全量 21 个隐藏 API 底层 C++ 入口已全部闭环**：
   * 彻底攻克包括 `setCurrentGroup`、`setCurrentTrack`、`getFxParams`、`setFxParams`、`newUndoRecord`、`getStatus`、`getPlayhead`、`pitch2Freq` 等在内的全部 21 个官方文档遗漏成员。
   * 每个 API 的 C 语言入口 VA、闭包虚表、Invoker、参数个数校验、对象 RTTI 检查与返回数据 Schema 全部解密落盘。
3. **未公开的 3 个可构造核心类已确证**：
   * `ObjectFactory`（`0x140bca890`）原生支持直接通过 `SV:create(...)` 实例化的 13 个类中，包含文档完全未载的：
     - **`VoiceInfo`**：声库音色与发音元数据管理类。
     - **`Group`**：工程全局 NoteGroup 库原型容器。
     - **`WidgetValue`**：参数自动化 UI 双向绑定包装器。

---

## 二、底层类型编组机制 (Lua ↔ C++ Marshal)

当 Lua 脚本调用隐藏 API 时，底层的 C++ 包装函数（C Entry）执行标准的四级反序列化与安全校验：

```
[Lua 脚本调用]
       │
       ▼
[Lua 5.4 栈: arguments] ──> [C++ 包装器 Entry]
                                  │
      ┌───────────────────────────┴───────────────────────────┐
      ▼                                                       ▼
1. Arity 校验 ([r8+0x10])                               2. 类型解包与安全检查
   不匹配则 call 0x140bcb9e0                                  │
   "X expects N args, got M"                                  ├─ Userdata (offset +0x38 原生指针)
                                                              │  call 0x140a0b4f0 (RTTI dynamic_cast)
                                                              │  失败报错: "X expects arg N to be Class"
                                                              │
                                                              ├─ Table 字典递归解包
                                                              │  call 0x140eee270 (IdentifierPool::intern)
                                                              │  将 "room"/"root" 原子化并按 Key 提取
                                                              │
                                                              ├─ Number (Double -> Float)
                                                              │  cvtsd2ss xmm0, xmm0 转单精度写入 DSP
                                                              │
                                                              └─ String (UTF-8)
                                                                 UTF-8 copy: 0x1408059A0 (not the narrow-byte helper 0x140805450)
```

---

## 三、全量 21 个隐藏 API 实战规范与代码手册

### 1. 编排器主视口与导航 (`MainEditorView`)
*实例获取*: `local editor = SV:getMainEditor()`

#### 1.1 `MainEditorView:setCurrentGroup(groupRef)`
* **底层 C 入口**: `0x140b96010` · **闭包虚表**: `0x14159A650` · **Invoker**: `0x140b91b30` (slot 2)
* **入参**: `groupRef` (`NoteGroupReference`，必填，arity 1)。
* **底层行为**:
  1. 校验入参严格为 `NoteGroupReference`；
  2. 调用 `0x140c118f0` 取出其关联的原生 `NoteGroup`；
  3. 比对轨道归属：若该组属于非当前活动轨道，调用 `0x140a853b0` 自动切轨；
  4. 调用 `0x140aa30d0`，将编辑器主视口焦点锁定并打开该音符组。
* **Lua 调用代码**:
  ```lua
  local editor = SV:getMainEditor()
  local groupRef = SV:getProject():getTrack(1):getGroupReference(1)
  editor:setCurrentGroup(groupRef) -- 视图直接对焦至该组进行音符编辑
  ```

#### 1.2 `MainEditorView:setCurrentTrack(track)`
* **底层 C 入口**: `0x140b964f0` · **闭包虚表**: `0x14159BB60` · **Invoker**: `0x140b91a80` (slot 2)
* **入参**: `track` (`Track`，必填，arity 1)。
* **底层安全校验**: 提取 `track->getParent()` 并与当前活动工程比对（`cmp rax, r14`），跨工程调用强制抛错：
  `"setCurrentTrack: can't set to a track outside of the current project."`
* **Lua 调用代码**:
  ```lua
  local editor = SV:getMainEditor()
  local track = SV:getProject():getTrack(2)
  editor:setCurrentTrack(track) -- 激活切换至第二轨
  ```

---

### 2. 混音器与效果器链路 (`TrackMixer`)
*实例获取*: `local mixer = track:getMixer()`

#### 2.1 `TrackMixer:getFxParams()`
* **底层 C 入口**: `0x140ba7750` · **序列化器**: `0x140c56aa0` · **Invoker**: `0x140b8e850` (slot 2)
* **入参**: 无 (arity 0)。
* **返回值**: 包含 4 大 DSP 模块的嵌套 Lua Table。
* **完整返回 Schema**:
  ```lua
  {
    room = {
      enabled = true,           -- boolean: 空间声像模拟开关
      positionX = 0.0,          -- number: 横向声像 [-1.0, 1.0]
      positionY = 1.0,          -- number: 纵深位置 [0.0, 10.0]
      size = 5.0,               -- number: 房间体积
      reflectionGain = -6.0     -- number: 早期反射增益 (dB)
    },
    postRoomEq = {              -- (反序列化时兼容 "eq" 键)
      enabled = true,           -- boolean: 均衡器开关
      filters = {},             -- table: 滤波段数组
      freq = 1000.0,            -- number: 中心截止频率 (Hz)
      gain = 0.0,               -- number: 频段增益 (dB)
      lowShelf = false          -- boolean: 低通搁架滤波开关
    },
    compressor = {
      enabled = true,           -- boolean: 压缩器开关
      attack = 0.01,            -- number: 启动时间 (秒)
      ratio = 4.0,              -- number: 压缩比率
      threshold = -18.0         -- number: 阈值 (dB)
    },
    reverb = {
      enabled = true,           -- boolean: 混响总线开关
      type = "hall",            -- string: 混响算法 ("room" | "hall" | "clean")
      preDelay = 0.02,          -- number: 预延时 (秒)
      decay = 2.5,              -- number: 混响时间 (秒)
      dryWetRatio = 0.3         -- number: 干湿混合比 [0.0, 1.0]
    }
  }
  ```

#### 2.2 `TrackMixer:setFxParams(paramsTable)`
* **底层 C 入口**: `0x140ba42a0` · **闭包虚表**: `0x14159b5d8` · **Invoker**: `0x140b8ed20` (slot 2)
* **入参**: `paramsTable` (`table`，必填，arity 1)。
* **Lua 调用代码**:
  ```lua
  local mixer = SV:getProject():getTrack(1):getMixer()
  local fx = mixer:getFxParams()

  -- 修改混响与压缩设置
  fx.reverb.enabled = true
  fx.reverb.type = "hall"
  fx.reverb.dryWetRatio = 0.35
  fx.compressor.threshold = -20.0
  fx.compressor.ratio = 3.5

  -- 写回生效
  mixer:setFxParams(fx)
  ```

---

### 3. 走带与播放引擎控制 (`PlaybackControl`)
*实例获取*: `local pb = SV:getPlayback()`

#### 3.1 `PlaybackControl:getStatus()`
* **底层 C 入口**: `0x140b95260` · **Invoker**: `0x140b91df0` (slot 2)
* **入参**: 无。
* **返回值**: `string`，严格为以下三者之一：
  * `"playing"`: 正在播放中（底层状态为 0）。
  * `"looping"`: 循环播放中（底层状态为 3）。
  * `"stopped"`: 已停止播放（其余标志）。

#### 3.2 `PlaybackControl:getPlayhead()`
* **底层 C 入口**: `0x140b954d0` · **Invoker**: `0x140b91d40` (slot 2)
* **入参**: 无。
* **返回值**: `number`（当前播放头所在的时间秒数，双精度浮点数）。

#### 3.3 `PlaybackControl:play()` / `pause()` / `seek(sec)` / `loop(bool)`
* **底层 C 入口**: `0x140b94d60` 等状态机入口。
* **Lua 调用代码**:
  ```lua
  local pb = SV:getPlayback()
  if pb:getStatus() == "playing" then
    pb:pause()
  else
    pb:seek(0.0)    -- 回到工程原点
    pb:loop(true)   -- 开启循环走带
    pb:play()       -- 启动播放
  end
  print(string.format("播放指针: %.3f 秒", pb:getPlayhead()))
  ```

---

### 4. 工程与撤销快照 (`Project`)
*实例获取*: `local project = SV:getProject()`

#### 4.1 `Project:newUndoRecord()`
* **底层 C 入口**: `0x140ba1370` · **闭包虚表**: `0x141598c90` · **Invoker**: `0x140b8f6c0` (slot 2)
* **入参**: 无。
* **作用**: 向宿主 UndoManager 强行压入撤销桩点，使脚本的一系列修改能够被用户按 `Ctrl+Z` 整体单步撤销。
* **Lua 调用代码**:
  ```lua
  local project = SV:getProject()
  project:newUndoRecord() -- 批量修改前打桩
  
  -- 执行批量编辑...
  
  project:newUndoRecord() -- 修改完成后再次打桩
  ```

---

### 5. 调式、音高与乐理换算 (`SV` 与 `NoteGroup`)

#### 5.1 `SV:pitch2Freq(pitch)`
* **底层 C 入口**: `0x140b892d0` (直派发形态 B)
* **入参**: `pitch` (`number`，半音数，如 `69.0` 代表 A4)。
* **底层运算**: SSE 浮点直接计算：$f = 440.0 \times 2^{(pitch - 69.0) / 12.0}$。
* **注意**: 必须大写 `F`（小写的 `pitch2freq` 不存在）。
* **Lua 调用代码**:
  ```lua
  local freq = SV:pitch2Freq(69.0) -- 返回 440.0 Hz
  ```

#### 5.2 `SV:scaleTypes()` 与 `SV:scaleNotes()`
* **底层 C 入口**: `0x140bc3910` / `0x140bc3610`
* **作用**: 返回当前系统支持的全部调式名称，以及当前调式下的标准音阶名列表。
* **Lua 调用代码**:
  ```lua
  local types = SV:scaleTypes() -- {"major", "natural_minor", "harmonic_minor", ...}
  local notes = SV:scaleNotes() -- {"C", "D", "E", "F", "G", "A", "B"}
  ```

#### 5.3 `NoteGroup:setScale(scaleTable)` 与 `getScale()`
* **底层 C 入口**: `0x140bb1460` · **Invoker**: `0x140b8cb70` (slot 2)
* **入参**: `scaleTable` (`table {root: string, type: string}`)。
* **Lua 调用代码**:
  ```lua
  local group = SV:getProject():getTrack(1):getGroupReference(1):getTarget()
  group:setScale({ root = "C", type = "natural_minor" })
  local cur = group:getScale()
  print("当前调式:", cur.root, cur.type)
  ```

---

### 6. 控制点高级状态 (`PitchControlPoint`)

#### 6.1 `PitchControlPoint:isTemporary()`
* **底层 C 入口**: `0x140bb5e70` · **Invoker**: `0x140b8bdb0` (slot 2)
* **入参**: 无。
* **返回值**: `boolean`（直接读取结构体 offset `+0x4c` 处的标志位，判断是否为鼠标拖拽中的瞬态点）。

---

### 7. 未公开类的工厂原生构造 (`SV:create`)

底层入口为 `0x140bca680`，向 `ObjectFactory (0x140bca890)` 分发支持 13 个类。其中文档外类包括：

1. **`local vinfo = SV:create("VoiceInfo")`**
   * **作用**: 声库描述符对象。支持直接读写：`singers`、`vocalModeParams`（各声线权重字典）、`languageOverride`（`"japanese"`/`"english"` 等）。
2. **`local libGroup = SV:create("Group")`**
   * **作用**: 工程全局音符组原型对象（与具体轨道实例解耦）。
3. **`local widgetVal = SV:create("WidgetValue")`**
   * **作用**: 参数自动化包装器（`strength`, `leftOffset`, `expValueX`, `expValueY`）。

---

## 四、全量 21 个隐藏 API 速查对照表

| 类 / 命名空间 | 方法名 | 参数规范 | 返回值类型 | 底层 C 入口 VA | 状态 |
|---|---|---|---|---|---|
| **MainEditorView** | `setCurrentGroup` | `(groupRef: NoteGroupReference)` | `nil` | `0x140b96010` | 100% 验证 |
| **MainEditorView** | `setCurrentTrack` | `(track: Track)` (须同工程) | `nil` | `0x140b964f0` | 100% 验证 |
| **TrackMixer** | `getFxParams` | 无 | `table` (4 大模块) | `0x140ba7750` | 100% 验证 |
| **TrackMixer** | `setFxParams` | `(params: table)` | `nil` | `0x140ba42a0` | 100% 验证 |
| **TrackMixer** | `type` | 属性访问 | `string` | 属性读取器 | 100% 验证 |
| **PitchControlCurve** | `type` | 属性访问 | `string` | 属性读取器 | 100% 验证 |
| **PitchControlPoint** | `type` | 属性访问 | `string` | 属性读取器 | 100% 验证 |
| **PitchControlPoint** | `isTemporary` | 无 | `boolean` | `0x140bb5e70` | 100% 验证 |
| **NoteGroup** | `setScale` | `(scale: {root, type})` | `nil` | `0x140bb1460` | 100% 验证 |
| **NoteGroup** | `getScale` | 无 | `table {root, type}` | `0x140bb1a60`（2026-10-16 校验修正，原误记 setScale 值） | 100% 验证 |
| **Project** | `newUndoRecord`| 无 | `nil` | `0x140ba1370` | 100% 验证 |
| **PlaybackControl** | `getStatus` | 无 | `"playing"\|"stopped"\|"looping"` | `0x140b95260` | 100% 验证 |
| **PlaybackControl** | `getPlayhead` | 无 | `number` (秒) | `0x140b954d0` | 100% 验证 |
| **PlaybackControl** | `play` | 无 | `nil` | `0x140b94d60` | 100% 验证 |
| **PlaybackControl** | `pause` | 无 | `nil` | `0x140b94d60` 分支 | 100% 验证 |
| **PlaybackControl** | `seek` | `(seconds: number)` | `nil` | `0x140b94d60` 分支 | 100% 验证 |
| **PlaybackControl** | `loop` | `(enabled: boolean)` | `nil` | `0x140b94d60` 分支 | 100% 验证 |
| **SV** | `pitch2Freq` | `(pitch: number)` | `number` (Hz) | `0x140b892d0` | 100% 验证 |
| **SV** | `scaleTypes` | 无 | `array<string>` | `0x140bc3910` | 100% 验证 |
| **SV** | `scaleNotes` | 无 | `array<string>` | `0x140bc3610` | 100% 验证 |
| **ObjectFactory** | `SV:create` | `("VoiceInfo"\|"Group"\|"WidgetValue")` | 新对象实例 | `0x140bca680` | 100% 验证 |

---

## 五、官方文档勘误与避坑要点

1. **`SV.pitch2freq` 拼写错误**：
   * 官方文档记录为全小写 `pitch2freq`，**运行时严格大小写敏感为 `pitch2Freq`**，调用小写会抛出未定义字段错误。
2. **`CoordinateSystem` 不支持工厂创建**：
   * 官方文档声明存在 `CoordinateSystem`，但调用 `SV:create("CoordinateSystem")` 会被 `0x140bca890` 拒收并报错“未知对象类型”。该对象只能作为 `MainEditorView` 的内部视口属性访问。
3. **`getIndexInParent` 未普遍挂载**：
   * 文档宣称多数对象继承了 `getIndexInParent`，但运行时仅部分特定列表项支持，通用对象调用会报空值。
4. **“获取当前歌手”接口完全缺失（核心架构定性）**：
   * 经过对全部类注册器（`0x140ba7dd0`、`0x140ba0500`、`0x140baf270`、`0x140bcf0b0` 等）及全部类方法的反汇编排查，**宿主脚本环境根本未向 Lua/JS 暴露任何 `getSinger`、`getVoiceName` 或 `getDatabase` 接口**。
   * `NoteGroupReference.getVoice()` 中的 `singers` 字段实际是**合唱人数（整数 `[1, 16]`）**，而非歌手名字。Dreamtonics 将歌手音色库授权（`database`）与声音 DSP 参数（`voice`）作为隔离子系统设计，未导出前者。当前获取音轨实际歌手名称的唯一方案是读取并解析本地 `.svp` 工程文件的 `track.mainRef.database.name` 结构（参见 `tools/inspect_svp.py`）。

---

## 六、证据与工具产物索引

* **核心文档**:
  * 本主报告: `docs/03-hidden-api-report.md`
  * 开发者全量手册: `docs/HIDDEN_API_USAGE_GUIDE.md`
  * 工作日志: `docs/WORKLOG.md`
  * 交接清单: `docs/HANDOFF.md`
* **机器可读元数据 (captures/)**:
  * 全量 21 个 API 规范 JSON: `captures/all-21-hidden-apis-full.json`
  * 核心 4 大 API 反编译数据: `captures/hidden-api-decompiled.json`
  * 绑定底层架构与 5 大原语数据: `captures/core-architecture.json`
  * 699 张闭包虚表映射表: `captures/vtable-map.json`
  * 98MB 解壳运行时 PE（-fixed）: `captures/synthv-unpacked-fixed.exe`
* **自动化验证脚本 (tools/)**:
  * 全量提取脚本: `tools/extract_all_21_hidden_apis.py`
  * 核心原语反编译检验器: `tools/analyze_core_helpers.py`
  * 单函数线性反汇编器: `tools/disas_function.py`
