# Synthesizer V Studio 2 隐藏/未公开 API 完整使用与类型解析手册

本文档基于对 `synthv-studio.exe` 运行时解壳二进制（-fixed 98MB PE，基址 `0x140000000`）的汇编指令级逆向，详尽阐述隐藏 API 的**提供语言、底层类型解析机制、调用方式与完整参数规范**。

---

## 零、接口由什么语言提供？脚本层如何交互？

### 1. 宿主底层与绑定技术栈
* **宿主底层语言**：**C++**（MSVC x86_64 编译，重度基于 JUCE 框架衍生定制）。
* **宿主对象管理**：引用计数智能指针（内部结构含原子引用计数 `lock inc/dec`），通过虚函数表派发。
* **脚本运行环境**：宿主内嵌 **Lua 5.4 引擎**（通过 154 对标准静态注册表与 Direct2D 自定义模块初始化）。
* **暴露形式**：C++ 注册器（如 `0x140b972f0`、`0x140ba7dd0` 等）为每个 C++ 类在 Lua 全局环境构造元表（Metatable），方法挂载在 `metatable.__index`。
* **开发调用语言**：**Lua 5.4**（在 SV 脚本中以 `obj:methodName(...)` 或全局 `SV:methodName(...)` 形式直接调用）。

### 2. 底层类型解析与反序列化机制（Lua ↔ C++ 编组）
当 Lua 脚本调用一个方法时，底层的通用闭包分发器（如 `0x140f360e0`）会将 Lua 调用转为 C++ 包装函数（C Entry）：

1. **参数个数校验 (Arity)**：
   - 包装器首部读取 `[r8 + 0x10]`（表示传入的参数数量 `argc`）。
   - 若不匹配预期，调用 `0x140bcb9e0` 抛出标准错误：`"<method> expects N argument(s), got M"`。
2. **对象/Userdata 类型解析 (RTTI Check)**：
   - Lua 中的 SV 对象均为 64 字节的 `userdata`，偏移 `+0x38` 存储 C++ 原生实现类指针。
   - 包装器先调用虚函数槽 `[rax + 0x38]` 提取原生指针，再调用 `0x140a0b4f0`（内部 RTTI 类型安全转换，等价于 `dynamic_cast`）。
   - 若转换返回空指针，调用 `0x140bcb490` 抛出类型不匹配错误：`"<method> expects argument N to be <ClassName>"`。
3. **Table 字典解包 (Key Interning)**：
   - 对于接收 Table 的方法（如 `setFxParams`、`setScale`），C++ 包装器通过 `0x140eee270`（`IdentifierPool::intern`）将目标键名（如 `"root"`, `"room"`, `"enabled"`）原子化。
   - 然后通过哈希/红黑树在 Lua Table 中查找对应字段；未提供的字段使用 C++ 内置缺省值。
4. **基本类型转换 (Number / String / Boolean)**：
   - **Number**：从 Lua 栈读取 `double`（`xmm0`），经 `cvtsd2ss` 指令转换为 32 位单精度 `float` 或保留为 `double`。
   - **String**: native arguments require reference-counted String storage. `0x1408059A0` copies validated UTF-8; `0x140805450` converts narrow bytes and must not be used as a UTF-8 decoder. See artifact ledger §18.17.
   - **Boolean**：读取整型并检查低字节 `al`（0 为 false，非 0 为 true）。

---

## 一、主编排器视口与导航 API (`MainEditorView`)

通过 `local editor = SV:getMainEditor()` 获取调用实例。

### 1. `MainEditorView:setCurrentGroup(groupRef)`
* **底层 C 入口**: `0x140b96010` (闭包虚表 `0x14159A650`，slot 2 `0x140b91b30`)
* **作用**: 将主编排器视口焦点跳转并锁定到指定的音符组（NoteGroup）。
* **参数**:
  * `groupRef` (`NoteGroupReference`，必须)：要聚焦的音符组引用实例。
* **底层行为**:
  1. 校验入参严格为 `NoteGroupReference` 类型；
  2. 调用 `0x140c118f0` 取得其关联的实际 `NoteGroup`；
  3. 比对该组所在轨道：若该组属于非当前活动轨道，自动调用 `0x140a853b0` 切换当前轨道；
  4. 调用 `0x140aa30d0`，将编辑器主编辑区切入该音符组的编辑状态。
* **Lua 调用示例**:
  ```lua
  local editor = SV:getMainEditor()
  local project = SV:getProject()
  local track = project:getTrack(1)
  local groupRef = track:getGroupReference(1)

  -- 导航并打开第一个音符组进行编辑
  editor:setCurrentGroup(groupRef)
  ```

### 2. `MainEditorView:setCurrentTrack(track)`
* **底层 C 入口**: `0x140b964f0` (闭包虚表 `0x14159BB60`，slot 2 `0x140b91a80`)
* **作用**: 切换主编排器当前激活选中的轨道。
* **参数**:
  * `track` (`Track`，必须)：要切换的目标轨道。
* **底层安全校验**:
  * 包装器提取 `track->getParent()`，并与当前 `project` 比对（`cmp rax, r14`）。
  * 若轨道不属于当前打开的工程，强行抛错：
    `"setCurrentTrack: can't set to a track outside of the current project."`
* **Lua 调用示例**:
  ```lua
  local editor = SV:getMainEditor()
  local project = SV:getProject()
  local track = project:getTrack(2)

  -- 激活第二条轨道
  editor:setCurrentTrack(track)
  ```

---

## 二、混音器与效果器参数 API (`TrackMixer`)

通过 `local mixer = track:getMixer()` 获取调用实例。

### 1. `TrackMixer:getFxParams()`
* **底层 C 入口**: `0x140ba7750` (闭包虚表 `0x141599090`，slot 2 `0x140b8e850`)
* **专用序列化器**: `0x140c56aa0`
* **作用**: 获取当前轨道的完整效果器链参数树（包含房间混响、后级均衡、压缩器、混响 4 大 DSP 模块）。
* **参数**: 无（严格 arity 0）。
* **返回值**: Lua Table，具备完整的嵌套层级。
* **返回 Schema**:
  ```lua
  {
    room = {
      enabled = true,           -- boolean: 空间声像模拟开关
      positionX = 0.0,          -- number: 声源横向位置 [-1.0, 1.0]
      positionY = 1.0,          -- number: 声源纵深距离 [0.0, 10.0]
      size = 5.0,               -- number: 房间尺寸
      reflectionGain = -6.0     -- number: 早期反射增益 (dB)
    },
    postRoomEq = {              -- (注：反序列化时亦兼容 "eq" 别名)
      enabled = true,           -- boolean: 均衡器开关
      filters = {},             -- table: 滤波段列表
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
      type = "hall",            -- string: 混响算法类型 ("room" | "hall" | "clean")
      preDelay = 0.02,          -- number: 预延时 (秒)
      decay = 2.5,              -- number: 衰减时间 (秒)
      dryWetRatio = 0.3         -- number: 干湿混合比 [0.0, 1.0]
    }
  }
  ```

### 2. `TrackMixer:setFxParams(paramsTable)`
* **底层 C 入口**: `0x140ba42a0` (闭包虚表 `0x14159b5d8`，slot 2 `0x140b8ed20`)
* **作用**: 批量设置轨道的 DSP 效果器链参数（全字段支持或选择性覆盖）。
* **参数**:
  * `paramsTable` (`table`，必须)：结构与 `getFxParams()` 完全对齐的 Lua 表。
* **底层解析机制**:
  - 包装器先解析根表中的 `"room"`，若存在则遍历其中的浮点键，并调用 `cvtps2pd` / `cvtsd2ss` 写入内部 C++ DSP 结构；
  - 依次解析 `"postRoomEq"` (或 `"eq"`)、`"compressor"`、`"reverb"`；
  - 若 `"reverb.type"` 传入字符串，汇编内部逐字比对是否属于 `"room"`、`"hall"`、`"clean"`，匹配则写入对应枚举整型（0, 1, 2）。
* **Lua 调用示例**:
  ```lua
  local track = SV:getProject():getTrack(1)
  local mixer = track:getMixer()

  -- 1. 先读取当前参数
  local fx = mixer:getFxParams()

  -- 2. 修改混响与压缩设置
  fx.reverb.enabled = true
  fx.reverb.type = "hall"
  fx.reverb.dryWetRatio = 0.35
  fx.compressor.threshold = -20.0
  fx.compressor.ratio = 3.5

  -- 3. 写回生效
  mixer:setFxParams(fx)
  ```

---

## 三、播放引擎控制器 (`PlaybackControl`)

通过 `local playback = SV:getPlayback()` 获取调用实例。

### 1. `PlaybackControl:getStatus()`
* **底层 C 入口**: `0x140b95260` (闭包虚表 `0x14159c068`，slot 2 `0x140b91df0`)
* **作用**: 获取宿主底座播放引擎当前的运行状态字符串。
* **参数**: 无。
* **返回值**: `string`，严格为以下三者之一：
  * `"playing"`: 正在播放中（引擎底层状态标志为 0）。
  * `"looping"`: 循环播放中（引擎底层状态标志为 3）。
  * `"stopped"`: 已停止播放（其余标志）。
* **Lua 调用示例**:
  ```lua
  local pb = SV:getPlayback()
  local status = pb:getStatus()
  if status == "playing" then
    pb:pause()
  else
    pb:play()
  end
  ```

### 2. `PlaybackControl:getPlayhead()`
* **底层 C 入口**: `0x140b954d0` (闭包虚表 `0x14159a168`，slot 2 `0x140b91d40`)
* **作用**: 高精度读取当前播放指针所在的时间秒数。
* **参数**: 无。
* **返回值**: `number`（双精度浮点数，单位为秒）。
* **Lua 调用示例**:
  ```lua
  local pb = SV:getPlayback()
  local currentSec = pb:getPlayhead()
  print(string.format("当前播放位置: %.3f 秒", currentSec))
  ```

### 3. `PlaybackControl:play()` / `pause()` / `seek(seconds)` / `loop(enabled)`
* **底层 C 入口**: `0x140b94d60` 等
* **作用**: 直接操控宿主走带（Transport）逻辑。
* **Lua 调用示例**:
  ```lua
  local pb = SV:getPlayback()
  pb:seek(12.5)   -- 跳到 12.5 秒处
  pb:loop(true)   -- 开启循环
  pb:play()       -- 启动播放
  ```

---

## 四、工程与撤销历史 API (`Project`)

通过 `local project = SV:getProject()` 获取调用实例。

### 1. `Project:newUndoRecord()`
* **底层 C 入口**: `0x140ba1370` (闭包虚表 `0x141598c90`，slot 2 `0x140b8f6c0`)
* **作用**: 手动在宿主的撤销/重做管理器（UndoManager）中强制压入一个新的历史快照边界（Undo Checkpoint）。
* **使用场景**: 当脚本通过 API 执行了一连串音符/曲线修改操作时，若不显式切分撤销点，多次修改可能会合并，或者与宿主自身的编辑混合。调用该方法后，用户的 `Ctrl+Z` 能精确单步撤销整个脚本的操作。
* **参数**: 无。
* **返回值**: 无（`nil`）。
* **Lua 调用示例**:
  ```lua
  local project = SV:getProject()

  -- 批量修改前打一个撤销桩点
  project:newUndoRecord()

  -- 执行业务逻辑：批量修改音符属性
  local group = project:getTrack(1):getGroupReference(1):getTarget()
  for i = 1, group:getNumNotes() do
    local note = group:getNote(i)
    note:setLyrics("la")
  end

  -- 修改完成后再落一个撤销点
  project:newUndoRecord()
  ```

---

## 五、调式、音高与乐理计算 API (`SV` 与 `NoteGroup`)

### 1. `SV:pitch2Freq(pitch)`
* **底层 C 入口**: `0x140b892d0` (直派发形态 B)
* **作用**: 严格按标准十二平均律将 MIDI 半音数（含微音程小数值）换算为赫兹频率。
* **参数**: `pitch` (`number`，必须)：半音数值（例如 `69.0` 代表 A4，`60.0` 代表 C4）。
* **底层运算流**:
  纯 SSE 指令直接计算：
  $$\text{freq} = 440.0 \times 2^{\frac{\text{pitch} - 69.0}{12.0}}$$
* **注意**: 文档旧版本错误写为小写的 `pitch2freq`（调用会报错不存在），**必须使用大小写敏感的 `pitch2Freq`**。
* **Lua 调用示例**:
  ```lua
  local freqA4 = SV:pitch2Freq(69.0)  -- 440.0
  local freqC4 = SV:pitch2Freq(60.0)  -- 261.6255653006
  ```

### 2. `SV:scaleTypes()`
* **底层 C 入口**: `0x140bc3910` (闭包虚表 `0x14159C180`，slot 2 `0x140b89650`)
* **作用**: 返回 Synthesizer V 当前引擎支持的全部调式类型名称字符串列表。
* **参数**: 无。
* **返回值**: `table`（字符串数组），逆向查明包含：
  `"major"`, `"natural_minor"`, `"harmonic_minor"`, `"melodic_minor"`, `"dorian"`, `"phrygian"`, `"lydian"`, `"mixolydian"`, `"locrian"`。
* **Lua 调用示例**:
  ```lua
  local scales = SV:scaleTypes()
  for _, name in ipairs(scales) do
    print("支持的调式:", name)
  end
  ```

### 3. `SV:scaleNotes()`
* **底层 C 入口**: `0x140bc3610` (闭包虚表 `0x141599BD8`，slot 2 `0x140b89700`)
* **作用**: 返回当前全局设定调式中的标准音阶名列表（如 `{"C", "D", "E", "F", "G", "A", "B"}`）。
* **参数**: 无。
* **返回值**: `table`（字符串数组）。

### 4. `PitchControlCurve:setScale(scaleTable)` / `NoteGroup:setScale(scaleTable)`
* **底层 C 入口**: `0x140bb1460` (闭包虚表 `0x141599628`，slot 2 `0x140b8cb70`)
* **作用**: 为指定的音符组（或音高曲线上下文）设置乐理调式约束。
* **参数**:
  * `scaleTable` (`table`，必须)：包含两个必须字符串键的字典：
    * `root` (`string`): 根音名称（如 `"C"`, `"C#"`, `"Db"`, `"D"` 等）。
    * `type` (`string`): 调式类型名称（必须为 `SV:scaleTypes()` 返回的有效枚举串，如 `"natural_minor"`, `"major"`）。
* **Lua 调用示例**:
  ```lua
  local group = SV:getProject():getTrack(1):getGroupReference(1):getTarget()

  -- 将该音符组的音阶调式设置为 A 自然小调
  group:setScale({
    root = "A",
    type = "natural_minor"
  })

  -- 读取当前设置的调式
  local currentScale = group:getScale()
  print("Root:", currentScale.root, "Type:", currentScale.type)
  ```
### 5. 音色参数与合唱设置 (`NoteGroupReference:getVoice` / `setVoice`)
通过 `local ref = track:getGroupReference(1)` 获取调用实例。
#### 5.1 `ref:getVoice()` 与 `ref:setVoice(voiceTable)`
* **底层 C 入口**: `0x140badc30` (getVoice, 序列化器 `0x140bcbf20`) / `0x140bab510` (setVoice)
* **关键参数解析（解答 `singers` 的真实含义）**:
  * **`singers`**: **不是歌手名，而是合唱/重叠人数 (Choir Unison Count)**。类型为整数 `int`，底层汇编有严格夹紧逻辑：`cmp eax, 1; cmovl; cmp eax, 16; cmovg`，**取值区间严格限制在 `[1, 16]`**。对应 UI 声部面板中的“合唱声道数”。
  * **`spacing`**: 浮点数，合唱声音之间的时间离散度/偏移量。
  * **`vocalModeParams`**: 声线参数字典 `{ [modeName] = float }`。
  * **`paramLoudness`, `paramTension`, `paramBreathiness`, `paramGender`, `paramToneShift`**: 对应音色滑块浮点值。
* **核心疑问：没有能看当前歌手/音色库名的接口吗？**
  * **逆向确证结论：没有**。在全二进制导出方法表（包括未公开内部表）中，Dreamtonics **完全未向 Lua 暴露任何获取或设置当前音色库（Database / Singer）名称的方法**（无 `getSinger`, `getVoiceName`, `getDatabase`）。在底层，宿主将鉴权与音色模型定义（`database`）与声音参数（`voice`）彻底隔离，仅将后者开放给了脚本。
  * **解决方案（如何获取真实歌手）**：直接通过文件读取当前工程的本地 `.svp`（JSON 格式，由 `tools/inspect_svp.py` 解析）。每一个轨道结构中的 `track.mainRef.database.name` 即为当前轨道的真实歌手名称（如 `"SOLARIA"`, `"Kevin"`, `"Stardust"`）。
* **Lua 调用代码**:
  ```lua
  local ref = SV:getProject():getTrack(1):getGroupReference(1)
  local v = ref:getVoice()
  
  -- 开启 4 人合唱重叠，声道时间离散度设为 0.05 秒
  v.singers = 4
  v.spacing = 0.05
  v.paramTension = 0.2
  
  ref:setVoice(v)
  ref:setVoice(v)
  ```
#### 5.2 如何修改/切换当前歌手（Voicebank Database）？
如前所述，宿主出于保护 DNN 神经网络模型加载与商业授权校验，**未向 Lua 脚本沙箱导出 `setSinger` / `setDatabase` 运行时 API**。在自动化流程中，修改或切换当前歌手有以下 3 种工程落地方案：
##### 方案 A：直接修改 `.svp` 工程文件（离线与批量流程，最推荐）
Synthesizer V 的 `.svp` 工程文件为纯 JSON 文本，使用提供的脚本 `tools/set_svp_singer.py` 可直接重写任意轨道的歌手：
```bash
# 将第 0 轨的歌手变更为 SOLARIA (英语, arpabet 音素表)
python tools/set_svp_singer.py my_project.svp --track 0 --singer "SOLARIA" --lang "english" --phoneset "arpabet"
```
重新在宿主中载入该工程时，Synthesizer V 会自动完成对应声库神经网络权重的加载与音素初始化。
##### 方案 B：运行时组引用克隆（跨轨借用歌手）
若工程中已有一条轨道配置了目标歌手，可通过 Lua 脚本克隆该音符组引用：
```lua
-- 借用 Track 1 已有的歌手配置赋给新组
local sourceRef = project:getTrack(1):getGroupReference(1)
local clonedRef = sourceRef:clone() -- 继承 sourceRef 的底层 Database 原生指针
project:getTrack(2):addGroupReference(clonedRef)
```
##### 方案 C：桌面自动化注入 (SVCopilot Server)
对于运行中的宿主 GUI，通过 SVCopilot 桌面服务发送 Windows UI Automation 事件触发左侧 Voice 面板的歌手下拉菜单选择。

---

## 六、音高控制点高级状态 API (`PitchControlPoint`)

### 1. `PitchControlPoint:isTemporary()`
* **底层 C 入口**: `0x140bb5e70` (闭包虚表 `0x14159BB28`，slot 2 `0x140b8bdb0`)
* **作用**: 判断当前音高控制点是否为交互拖拽或生成过程中的临时过渡点（非持久化点）。
* **参数**: 无。
* **返回值**: `boolean`（`true` 或 `false`）。
* **底层原理**: 汇编直接读取 C++ 结构体内部偏移 `+0x4c` 处的 1 字节标志位。
* **Lua 调用示例**:
  ```lua
  local curve = note:getPitchControl()
  for i = 1, curve:getNumPoints() do
    local pt = curve:getPoint(i)
    if not pt:isTemporary() then
      -- 仅处理已确认的永久性控制点
      print("持久控制点位置:", pt:getPosition())
    end
  end
  ```

---

## 七、未公开类的工厂实例化 (`SV:create`)

底层入口为 `0x140bca680`，向 `ObjectFactory (0x140bca890)` 分发。

除官方文档列出的类之外，逆向确证以下 3 个类可以直接通过 `SV:create(...)` 创建：

### 1. `SV:create("VoiceInfo")`
* **对象类型**: `VoiceInfo`
* **作用**: 构造并管理音色/声库的高级元数据描述符。
* **支持访问的属性/成员**:
  * `singers`: 歌手名称或分配权重。
  * `vocalModeParams`: 声线参数字典（映射到各 Vocal Mode 的权重映射表）。
  * `languageOverride`: 强制语种覆盖代码（如 `"japanese"`, `"mandarin"`, `"english"`）。
  * `phonesetOverride`: 强制音素表覆盖。
* **Lua 调用示例**:
  ```lua
  local vinfo = SV:create("VoiceInfo")
  print("VoiceInfo 构造成功:", type(vinfo))
  ```

### 2. `SV:create("Group")`
* **对象类型**: `Group`
* **作用**: 构造工程全局库（Library）级别的音符组原型对象（与具体轨道上的实例 `NoteGroupReference` 解耦）。
* **Lua 调用示例**:
  ```lua
  local libGroup = SV:create("Group")
  print("全局音符组原型构造成功:", type(libGroup))
  ```

### 3. `SV:create("WidgetValue")`
* **对象类型**: `WidgetValue`
* **作用**: 宿主内部用于 UI 旋钮/滑块与底层参数自动化（Automation）双向绑定的值包装器，包含平滑插值与曲线范围映射（`strength`, `leftOffset`, `expValueX`, `expValueY`）。
* **Lua 调用示例**:
  ```lua
  local val = SV:create("WidgetValue")
  print("WidgetValue 构造成功:", type(val))
  ```

---

## 八、总结：全隐藏 API 速查对照表

| 分类 | 语法示例 | 参数类型 | 返回值 | 核心底层 VA |
|---|---|---|---|---|
| **视口导航** | `editor:setCurrentGroup(groupRef)` | `NoteGroupReference` | `nil` | `0x140b96010` |
| **轨道切换** | `editor:setCurrentTrack(track)` | `Track` (须同工程) | `nil` | `0x140b964f0` |
| **混音读取** | `mixer:getFxParams()` | 无 | `table` (4 效果模块) | `0x140ba7750` |
| **混音写入** | `mixer:setFxParams(params)` | `table` (4 效果模块) | `nil` | `0x140ba42a0` |
| **调式设置** | `group:setScale({root="C", type="major"})` | `table {root, type}` | `nil` | `0x140bb1460` |
| **调式读取** | `group:getScale()` | 无 | `table {root, type}` | `0x140bb1a60`（2026-10-16 修正） |
| **撤销桩点** | `project:newUndoRecord()` | 无 | `nil` | `0x140ba1370` |
| **走带状态** | `playback:getStatus()` | 无 | `"playing"\|"stopped"\|"looping"` | `0x140b95260` |
| **走带指针** | `playback:getPlayhead()` | 无 | `number` (秒) | `0x140b954d0` |
| **播放控制** | `playback:play()` / `pause()` / `seek(t)` | `t: number` (seek) | `nil` | `0x140b94d60` |
| **乐理换算** | `SV:pitch2Freq(pitch)` | `number` (MIDI半音) | `number` (Hz) | `0x140b892d0` |
| **系统调式** | `SV:scaleTypes()` | 无 | `array<string>` | `0x140bc3910` |
| **调式音名** | `SV:scaleNotes()` | 无 | `array<string>` | `0x140bc3610` |
| **点临时态** | `point:isTemporary()` | 无 | `boolean` | `0x140bb5e70` |
| **声库构造** | `SV:create("VoiceInfo")` | `"VoiceInfo"` | `VoiceInfo` 实例 | `0x140bca680` |
| **组库构造** | `SV:create("Group")` | `"Group"` | `Group` 实例 | `0x140bca680` |
| **控件值构造**| `SV:create("WidgetValue")` | `"WidgetValue"` | `WidgetValue` 实例 | `0x140bca680` |
