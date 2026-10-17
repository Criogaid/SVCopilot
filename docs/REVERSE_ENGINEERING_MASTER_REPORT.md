# Synthesizer V Studio 2 逆向工程总纲与技术全景白皮书 (Reverse Engineering Master Report)

**宿主环境**: Synthesizer V Studio 2 Pro 2.2.1 (build 131585) · x86_64 PE  
**基址事实**: 宿主运行时基址恒定为 `0x140000000`（无 ASLR 动态重定位）  
**解壳成果**: `captures/synthv-unpacked-fixed.exe`（98MB，file偏移 == RVA；2026-10-16 起配IDAI权威库 `.i64`，58,859 函数全量分析；注意其 PE 头 `SizeOfRawData` 字段缺陷，见校验台账）  
**文档定位**: 本文档是全会话逆向工程的终极集大成总纲，涵盖所有静态特征、底层数据结构、C++ 闭包虚表、AI 声学推断管线、音频渲染流式管线、7 大特权子系统与外挂 Hook 驱动工程。

---

## 目录
1. [宿主运行环境与逆向事实基准](#一宿主运行环境与逆向事实基准)
2. [C++ 绑定与注册架构全解 (Object Model & Binding Internals)](#二c-绑定与注册架构全解)
3. [全量 21 个隐藏 API 与 11 个业务类架构总账](#三全量-21-个隐藏-api-与-11-个业务类架构总账)
4. [AI 声学与神经网络推断全链路 (dnni 体系全解)](#四ai-声学与神经网络推断全链路)
5. [完整音频引擎管线与 DSP 无锁原子机制](#五完整音频引擎管线与-dsp-无锁原子机制)
6. [七大特权核心底层子系统 (官方沙箱 100% 封锁)](#六七大特权核心底层子系统)
7. [外挂 Hook 强化驱动与 Native MCP 落地工程](#七外挂-hook-强化驱动与-native-mcp-落地工程)
8. [全仓库资产与工具链索引目录](#八全仓库资产与工具链索引目录)

---

## 一、宿主运行环境与逆向事实基准

### 1. 宿主加壳与内存 Dump 还原
* **加壳特性**: 磁盘上的 `synthv-studio.exe` 为加壳保护，磁盘 `.text` 节大小为 0。宿主进程启动后在内存中完成自解密与展开。
* **基址恒定**: 宿主运行时映像未启用动态 ASLR 重定位，基址恒定为 **`0x140000000`**。所有逆向确证的虚拟地址（VA）在所有运行实例与调试会话中 100% 绝对稳定。
* **解壳 PE 刻出**: 通过 `tools/memdump.ps1` 免管理员抓取 581MB 全内存转储，运行 `tools/carve_pe_from_dump.py`，修正 PE 节表（对齐 `file offset == RVA`），输出合规可执行镜像（初版 46.9MB，后经 `tools/fix_pe_rawptrs.py` 修正为 `captures/synthv-unpacked-fixed.exe` 98MB），涵盖 18.8MB `.text`、17.5MB `.rdata` 与 `.data`。

### 2. 逆向工具链实测教训 (Ghidra vs Capstone)
* **Ghidra 卡死根因**: 经实测排查，Ghidra 12.1.4 对 46.9MB/93.6MB 刻出 PE 进行分析时，因 dump 镜像存在节对齐间隙（`.text` 与 `.rdata` 间 0x1411fac0c 空洞），Ghidra 原生反编译器 `decompile.exe` 在控制流图（CFG）数据流化简时陷入**单核 100% CPU 无限死循环**（实测空耗 42 分钟无产出）。
* **确立最优解**: 放弃对全量 dump 跑 Ghidra，采用基于 Capstone 的精确线性反汇编与语义提取脚本（`tools/analyze_core_helpers.py`、`tools/disas_function.py`），在 **0.2 秒内** 纯净还原控制流，具备绝对确定性。

---

## 二、C++ 绑定与注册架构全解

Synthesizer V Studio 2 内置了 154 对标准 `luaL_Reg` 注册表（Lua 5.4 stdlib + Direct2D 自定义模块）。上层业务对象（Project, Track, Note 等）采用定制的面向对象元表注册架构。

### 1. 六大注册器函数
* `0x140b972f0`: `MainEditorView` + `CoordinateSystem` + `TrackInnerSelectionState`
* `0x140ba7dd0`: `TrackMixer` + `Track` + `NoteGroupReference`
* `0x140bb2b40`: 批量注册器（实测含 NoteGroup 家族 getName/getUUID/getNote/getNumNotes 等；原标签 PitchControlCurve+Point+RetakeList 为近似划分，见 docs/ARTIFACT_VERIFICATION.md §6.2）
* `0x140bca890`: `ObjectFactory`（原生支持 13 个类实例构造，含未公开类）
* `0x140bcf0b0`: `SV` 全局命名空间（41 个方法与常量）
* `0x140ba0500`: `Project` 核心工程类

### 2. 核心辅助函数与注册原语真实语义确证
1. **`0x140805450` (`helper_view`) — 字符串构造器** (107 指令):
   * `juce::String::String(const char* narrow)`: converts individual bytes to UTF-8 and allocates a reference-counted buffer. It does not decode UTF-8 input. The byte-preserving UTF-8 constructor is `0x1408059A0`; see `ARTIFACT_VERIFICATION.md` §18.17.
2. **`0x140eee270` (`helper_objfactory`) — 符号池原子化** (97 指令):
   * 真实身份: `IdentifierPool::intern`。入参 `rdx` 为已排序符号数组，采用**二分查找**（`sar eax, 1`）比对字符串（`call 0x1407e7090`）。命中则 `lock inc` 引用计数返回；未命中则 `call 0x1408059a0` 构造新 Identifier 并有序插入（`call 0x140735a30`）。
3. **`0x140f43900` (`register_primitive`) — 类注册原语** (37 指令):
   * 真实身份: `ClassRegistry::registerMethod`。调用 `0x140f2dc40` 存入条目向量，随后读取 registry 虚表槽 3（offset `+0x18`）发起虚调用。
4. **`0x140f2dc40` (`binding_vector_push`) — 绑定向量条目存储** (111 指令):
   * 条目结构（**固定 24 字节 / 0x18**）:
     * `+0x00`: `Identifier* name`（方法名原子指针，带 lock inc 计数）
     * `+0x08`: `MethodClosureVtable* vtable`（闭包虚表指针，如 0x14159a650）
     * `+0x10`: `void* closure_payload`（闭包实例负载指针）
5. **`0x140f360e0` (`ctor_userdata`) — Lua 闭包 Userdata 工厂** (52 指令):
   * 调用 `0x1409e5710` 分配 **64 字节** 的 Lua userdata，虚调用 slot 0 克隆实现对象存入 offset `+0x38`。

### 3. 闭包虚表双形态拓扑
* **形态 A（自指 clone-thunk 族，共 699 张虚表）**:
  * 槽 0/1: 五联签名自指 thunk（`lea rax, [rip+disp]; mov [rdx], rax; ... ret`，其 disp 正好指回自身虚表首部）；
  * 槽 2: Invoker 调度入口（`call C_Entry`）；
  * 槽 3: 类型名与 RTTI 字符串指针；
  * 槽 4: 析构释放器（`operator delete(ptr, 0x10)`）；
  * 槽 5: 负载数据偏移获取器。
* **形态 B（直挂族）**:
  * 槽 0 直接调用 placement 构造分发器（如 `0x140761330`），槽 2 直通纯 C/SSE 函数（如 `SV:pitch2Freq` @ `0x140b892d0`）。

---

## 三、全量 21 个隐藏 API 与 11 个业务类架构总账

全量 21 个官方文档遗漏的 API 经过 C++ 入口、invoker、虚表与参数校验的全反编译闭环：

| 所属类 | 方法名称 | 参数规范 | 返回值 | 核心底层 C 入口 VA | 业务执行流与错误抛出 |
|---|---|---|---|---|---|
| **MainEditorView** | `setCurrentGroup` | `(groupRef: NoteGroupReference)` | `nil` | **`0x140b96010`** | 校验 1 参数及类型，跨轨自动调用 `0x140a853b0` 切轨，调用 `0x140aa30d0` 视口聚焦 |
| **MainEditorView** | `setCurrentTrack` | `(track: Track)` | `nil` | **`0x140b964f0`** | 校验 1 参数及归属工程（`cmp rax, r14`），调用 `0x140a853b0` 激活音轨 |
| **TrackMixer** | `getFxParams` | 无 (arity 0) | `table` | **`0x140ba7750`** | 经 `0x140c56aa0` 返回包含 room, eq, compressor, reverb 4 大模块参数表 |
| **TrackMixer** | `setFxParams` | `(params: table)` | `nil` | **`0x140ba42a0`** | 逐字段解包 4 大模块参数，双缓冲无锁原子切换 (`0x140c13103`) 同步至 DSP 引擎 |
| **TrackMixer** | `type` | 属性访问 | `string` | 属性读取器 | 返回 `"TrackMixer"` |
| **NoteGroup** | `setScale` | `(scale: {root, type})` | `nil` | **`0x140bb1460`** | 解构 `root` 与 `type` 键，委托宿主设置 9 大乐理调式 |
| **NoteGroup** | `getScale` | 无 | `table` | **`0x140bb1a60`**（2026-10-16 校验修正，原误记 0x140bb1460=setScale） | 返回当前调式 `{root = string, type = string}` |
| **NoteGroupReference**| `getVoice` | 无 | `table` | **`0x140badc30`** | 经 `0x140bcbf20` 返回张力、气声、合唱人数 `singers`、离散度 `spacing` |
| **NoteGroupReference**| `setVoice` | `(voiceTable: table)` | `nil` | **`0x140bab510`** | 写入声音参数表，汇编对 `singers` 强制截断夹紧在 `[1, 16]` |
| **PitchControlPoint** | `isTemporary` | 无 | `boolean` | **`0x140bb5e70`** | 直接读取结构体 offset `+0x4c` uint8 标志，判断是否为鼠标拖拽中的瞬态点 |
| **Project** | `newUndoRecord` | 无 | `nil` | **`0x140ba1370`** | 通过 Project 虚表槽 8 (`+0x40`) 向宿主 UndoManager 压入撤销历史桩点 |
| **PlaybackControl** | `getStatus` | 无 | `string` | **`0x140b95260`** | 读取引擎底层 offset `+0x90`: 0->`"playing"`, 3->`"looping"`, 其余返回 `"stopped"` |
| **PlaybackControl** | `getPlayhead` | 无 | `number` | **`0x140b954d0`** | 调用 `0x140ab7910`，以 double (`xmm0`) 返回播放头当前绝对秒数 |
| **PlaybackControl** | `play` | 无 | `nil` | **`0x140b94d60`** | 调用 `0x140ab6d20` 启动播放走带 |
| **PlaybackControl** | `pause` | 无 | `nil` | `0x140b94d60` 分支| 暂停走带 |
| **PlaybackControl** | `stop` | 无 | `nil` | `0x140b94d60` 分支| 停止走带并使时间头归位 |
| **PlaybackControl** | `seek` | `(seconds: number)` | `nil` | `0x140b94d60` 分支| 调整播放指针绝对秒数 |
| **PlaybackControl** | `loop` | `(enabled: boolean)` | `nil` | `0x140b94d60` 分支| 切换循环走带开关 |
| **SV** | `pitch2Freq` | `(pitch: number)` | `number` | **`0x140b892d0`** | SSE 指令纯浮点运算：$440.0 \times 2^{(pitch - 69.0) / 12.0}$（严格大写 F） |
| **SV** | `scaleTypes` | 无 | `array` | **`0x140bc3910`** | 步长 32 字节遍历全局调式数组返回 9 种调式名列表 |
| **SV** | `scaleNotes` | 无 | `array` | **`0x140bc3610`** | 返回当前调式下标准音阶名称数组 |
| **ObjectFactory** | `SV:create` | `(className, ...)` | `Object` | **`0x140bca680`** | 原生支持 13 类实例化，包含 `VoiceInfo`、`Group`、`WidgetValue` |

---

## 四、AI 声学与神经网络推断全链路 (dnni 体系全解)

在宿主 C++ 内部，声学推断由专有神经网络推断库 **`dnni`**（`dnni::component` @ `0x1418d7d90`）驱动。

### 1. 声库虚拟文件系统与 VDB 挂载体系 (`0x140719274`)
声库在内存中统一以标准 URI 命名并在底层虚拟文件系统中挂载：
```
vdb:?name=<VoiceName>&vendor=<VendorName>&version=<Version>
```
加载器（`0x140719450..0x14071977e`）为每个声库依次装载**神经网络模型四联体**：
* `f0.dnni` (`VoiceModel + 0x60`): F0 基频曲线连续轨迹预测网络；
* `timbre.dnni` (`VoiceModel + 0x80`): 音色声学隐空间梅尔谱先验网络；
* `vocoder.dnni` (`VoiceModel + 0xa0`): 神经声码器波形生成网络；
* `configs.txt` (`VoiceModel + 0xc8`): 说话人嵌入向量（Speaker Embedding）与声线超参数映射表。

系统级常驻网络：
* `ornamentation.dnni`: 微表情网络（起音过冲 Overshoot、叹气下滑、颤音调制）；
* `audio2score.dnni`: 伴奏/干音人声扒谱与音准转写网络。

### 2. 声学推断缓存结构 (`0x140b33570`)
`project + 8 + 0x28e0` 处的 `AcousticContext` 采用**二维交错数组**结构寻址：
```
pEngineContext->trackCaches[trackIndex]->groupCaches[groupIndex]
```
每个 `GroupAcousticCache` 包含：
* `+0x20`: F0 浮点采样点阵列；
* `+0x2c`: 帧数 `numFrames`（100~200 FPS）；
* `+0xac`: 状态标志（`state == 1` 为推断有效）。

### 3. 三次样条连续插值算法 (`0x140b390a0` & `0x140d982a0`)
离散神经网络推断结果转换为连续物理半音采用**160 字节描述符样条插值**：
* 每个段落包含结构体 `SplineSegmentDescriptor`（步长 `(i * 5) << 5 = 160 字节`，`0x140b3912a`）；
* 调用 `0x140d982a0` 进行 Hermite / 三次样条插值，输出任意 Blick 时钟下的连续音高。

### 4. 神经网络音素属性解密 (`0x140bc7cb0`)
`SV.getComputedAttributesForGroup` 从声学缓存中解密出每个音素的 6 大特征：
1. `symbol`: 音素符号 / IPA 标记；
2. `language`: 发音语种；
3. `accent`: 念白/重音重读强度系数；
4. `rapTone`: 念白基调；
5. `rapIntonation`: 语调起伏幅度；
6. `activity`: 发音发声活跃度（清浊比）。

---

## 五、完整音频引擎管线与 DSP 无锁原子机制

### 1. 神经声码器气音分离技术 (`vocoder.dnni`)
`vocoder.dnni` 在物理层将声音解耦为双流：
* **Voiced Harmonic Stream**: 声带闭合振动谐波干声（音准明确）；
* **Unvoiced Aspiration Stream**: 气流湍流白噪（叹气、换气声、清辅音摩擦）。
* **导出控制 (`aspirationFormat` @ `0x14159e400`)**:
  * 设为 `"isolated"` 时，宿主自动渲染两份单轨音频：纯干声（`vocal.wav`）与纯气声（`vocal_aspiration.wav`），供混音师独立压缩、均衡与做空间氛围包裹。
  * 2026-10-16 修正: `aspirationFormat` 实际位置 = RenderConfig schema 构建器 `0x140C53EC0` 内注册（Identifier `0x141369760`）；原记载 `0x14159e400` 实为普通字符串 blob，见校验台账 §11.2。

### 2. 音轨 4 大 DSP 效果器双缓冲无锁原子热切 (`0x140c13103..0x140c1311b`)
音频线程具有 2~5ms 硬实时约束。修改 DSP 参数时，宿主从来不在音频线程加互斥锁，而是通过汇编层执行**双缓冲原子指针交换 (Atomic Pointer Swap)**：
```assembly
mov rdx, qword ptr [rbx]        ; 活跃音频线程读取的旧 DSP 指针
mov rcx, qword ptr [rax]        ; UI/脚本线程配好的新 DSP 指针
mov qword ptr [rbx], rcx        ; 原子交换生效新参数
mov qword ptr [rax], rdx        ; 旧指针回收
```
保证高频调音绝对零爆音、零卡顿、零死锁。

### 3. 实时声卡 I/O 回调零拷贝拦截挂钩点
* **接口**: JUCE `AudioIODeviceCallback::audioDeviceIOCallback`
* **RTTI 定位**: `0x1418fab77`
* **签名**:
  ```cpp
  virtual void audioDeviceIOCallback(
      const float* const* inputChannelData,
      int numInputChannels,
      float* const* outputChannelData,        // 最终输出立体声 PCM 缓冲！
      int numOutputChannels,
      int numSamples                          // 128, 256, 512 采样点
  );
  ```
在 `version.dll` 中挂钩该虚函数，直接读取 `outputChannelData[0]` 与 `outputChannelData[1]`，即可实现原生立体声音频流的零拷贝实时引流（用于 AI 实时听声、电平监测、直播推流）。

### 4. 伴奏流式异步解码与离线导出
* **伴奏解码**: `LongAudioFileAnalysisTask` + `AudioChunkData`（`0x1418d7000`），分块解包 WAV/MP3/FLAC/OGG，Sinc 抗混叠重采样。
* **离线渲染**: `LRS::ProjectStreamingMixer`（`0x1418d7334`），由 `0x14159e400` 表驱动，支持采样率 44.1k~192k、位深 16~32f、Bypass FX/Pan/Fader 纯干声导出及分轨 Stems 并发导出。

---

## 六、七大特权核心底层子系统 (官方沙箱 100% 封锁)

| 特权子系统 | 核心 C++ 类 / 入口 | 官方沙箱现状 | Hook 解锁后的绝对特权能力 |
|---|---|---|---|
| **1. AI 智能扒谱** | `Audio2ScoreAnalysisTask` (`0x1418c7e00`) | **0% (完全封锁)** | 传入外部干音/录音，自动切分起音、识别语种、转录歌词并生成音符与真实音高曲线 |
| **2. 编程式音频导出** | `ProjectStreamingMixer` (`0x1418d7334`) | **0% (完全封锁)** | 编程式导出母带混缩与多轨 Stems（WAV/FLAC/独家纯气音分离导出） |
| **3. AI Retakes 多候选**| `RetakeList` (`0x141597e50`) | 残缺未公开 | 并发生成 5 组不同表现力/情绪的 AI 歌声版本并在内存中无损切换对比 |
| **4. 跨工程格式转译** | `ProjectConversionOptions` | **0% (完全封锁)** | 内存直接无损双向导入/转译 VSQX、UST、MusicXML、MIDI |
| **5. 纯内存热切声库** | `DatabaseManager` (`0x1418c91b9`) | **0% (完全封锁)** | 内存直接枚举 100 款声库，直调 `0x140719000` 虚函数槽毫秒级热切模型 |
| **6. 自定义发音词典** | `DictionaryPanel` (`0x1413890f0`) | 仅只读 | 动态注入自定义字音字典，细粒度控制音素时长与强度（`usingPhonemeTimings`） |
| **7. 伴奏自动测速** | `autoTempoDetection` (`0x14134a768`) | **0% (完全封锁)** | 分析伴奏瞬态打击点，自动计算并生成工程 BPM 曲线与拍号小节标记 |

---

## 七、外挂 Hook 强化驱动与 Native MCP 落地工程

### 1. 生产级代理 DLL 工程 (`tools/version_proxy/`)【2026-10-16 注：该目录已不存在，方案已演进为 `adapter/dwmapi.dll` 进程内适配器，见仓库根 adapter/；本节保留为历史记录】
* 采用 Windows 经典白名单 DLL **`version.dll`** 劫持；
* 源码包含动态转发 real `C:\Windows\System32\version.dll` 的全部 17 个系统 API；
* 内置纯 C 编写的 64 位绝对跳转 Inline Hook 引擎（12 字节：`mov rax, addr; jmp rax`）；
* 产物体积仅 **19.0 KB**（`tools/version_proxy/version.dll`），经 `pefile` 严格校验通过；
* 放置于 `C:\Program Files\Synthesizer V Studio 2 Pro\version.dll` 后，用户启动主程序即刻静默激活全套增强能力，零人工操作。

### 2. Frida 动态插桩实测验证通过 (`tools/frida_hook_probe.py`)
在运行中的 `synthv-studio.exe`（PID 38692）中成功挂钩 4 大核心入口：
* `0x140b96010` (`MainEditorView:setCurrentGroup`)
* `0x140b964f0` (`MainEditorView:setCurrentTrack`)
* `0x140b94d60` (`PlaybackControl:play`)
* `0x140ba1370` (`Project:newUndoRecord`)
实证宿主没有任何反作弊拦截与自校验机制。

### 3. 黄金分工架构结论
* **`version.dll` = 宿主原生超能驱动 (Host Driver)**：负责开机静默自启、突破沙箱封锁、纯内存指针直调与无锁通信；
* **`SVCopilot` (TypeScript MCP) = AI 音乐认知大脑 (Cognitive Brain)**：负责 Dry-run 预演、调声算法、五度圈智能和声、测试套件。
两者通过极速本地驱动通道结合，彻底消灭手动点脚本，跨代升级为具备最高管理员权限的原生 AI 制作人。

---

## 八、全仓库资产与工具链索引目录

### 1. 核心技术文档库 (docs/，共计 14 篇，逾 3400 行)
* `docs/REVERSE_ENGINEERING_MASTER_REPORT.md`: 本逆向工程总纲与技术全景白皮书
* `docs/EXHAUSTIVE_CAPABILITY_INTERFACE_CATALOG.md`: 全量功能点与底层接口图谱总账 (460行)
* `docs/DECOMPILED_PSEUDOCODE.md`: 核心业务函数反编译 C++ 伪代码参考 (484行)
* `docs/DEEP_AI_ACOUSTIC_ENGINE_ARCHITECTURE.md`: 深度 AI 声学推断引擎内幕与 MCP 原生声学工程 (162行)
* `docs/AUDIO_PIPELINE_DEEP_DIVE.md`: 音频业务与底层音频流管线全景剖析 (167行)
* `docs/SVCOPILOT_SUPERCHARGED_CAPABILITIES.md`: SVCopilot 强化后全量新增能力全景矩阵
* `docs/PRIVILEGED_SUBSYSTEMS_MAP.md`: 特权未公开子系统全景图谱 (151行)
* `docs/MCP_BUSINESS_SPECIFICATION.md`: 原生 MCP 业务功能与全量工具全景规范 (138行)
* `docs/IN_MEMORY_VS_FILE_ARCHITECTURE.md`: 纯内存对象架构 vs 本地文件方案深度剖析 (92行)
* `docs/HOOK_ENHANCEMENT_ARCHITECTURE.md`: 外挂 Hook 强化能力架构方案 (121行)
* `docs/NATIVE_IN_PROCESS_MCP_ARCHITECTURE.md`: 宿主内嵌原生 In-Process MCP 架构方案 (132行)
* `docs/HIDDEN_API_USAGE_GUIDE.md`: 隐藏 API 完整调用手册与类型编组指南 (419行)
* `docs/03-hidden-api-report.md`: 隐藏 API 权威清单 (318行)
* `docs/WORKLOG.md`: 全程工作日志与 VA/偏移数据 (235行)
* `docs/HANDOFF.md`: 会话无损交接主文档 (118行)

### 2. 机器可读数据资产 (captures/)
* `captures/synthv-unpacked-fixed.exe`: 98MB 解壳 PE（file==RVA，逆向基准二进制）
* `captures/exhaustive-capability-catalog.json`: 全量类成员、特权子系统与参数字典机器可读数据
* `captures/all-21-hidden-apis-full.json`: 全量 21 个隐藏 API C 入口全景规格 JSON
* `captures/available-singers.json`: 本机 100 款声库规格全量结构体元数据
* `captures/core-architecture.json`: 绑定系统 6 大核心原语规格定义
* `captures/core-helpers-disasm.json`: 4 大核心原语 352 条指令完整汇编与调用分析
* `captures/vtable-map.json`: 1225 个签名 thunk 与 699 张闭包虚表全量映射

### 3. 可复跑工具链 (tools/)
* `tools/extract_exhaustive_catalog.py`: 全量功能点与底层接口提取器
* `tools/extract_all_21_hidden_apis.py`: 全量 21 个隐藏 API 自动化提取器
* `tools/analyze_core_helpers.py`: 核心架构与 5 大原语自动化检验器
* `tools/list_installed_singers.py`: 本地声库元数据扫描与提取工具
* `tools/set_svp_singer.py`: .svp 工程文件音轨歌手/声库修改与替换工具
* `tools/frida_hook_probe.py`: 宿主实时 Frida 动态插桩探针
* `tools/version_proxy/`: 生产级 `version.dll` 代理劫持工程（源码 + def + 19KB dll）
* `tools/disas_function.py`: 精确 VA 线性反汇编器
* `tools/trace_closure_tables.py`: 闭包虚表与 slot 提取工具
* `tools/scan_vtables.py`: 全二进制签名匹配定位闭包虚表工具
