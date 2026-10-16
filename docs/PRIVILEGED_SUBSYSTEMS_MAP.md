# Synthesizer V Studio 2 特权未公开子系统全景图谱 (Privileged Subsystems Map)

**逆向基准**: `captures/synthv-unpacked-fixed.exe`（98MB 解壳运行时 PE（-fixed），基址 `0x140000000`）  
**分析范畴**: 全二进制 1162 个核心类 RTTI 符号、命令表、音频处理管线、模型加载器与底层业务拓扑

官方 Lua 脚本沙箱仅暴露了极窄的浅层对象模型（音符、歌词、基础曲线读取）。通过对解壳二进制的全面排查，挖出了 **7 大被官方沙箱完全封锁或隐藏的核心特权子系统**，这正是通过外挂 Hook 和原生驱动可以彻底解锁的完整能力面：

---

## 一、AI 扒谱与音频转音符子系统 (`Audio2Score`)

宿主内置了完整的深度神经网络音频转写与扒谱引擎，官方脚本沙箱可见度为 **0%**。

* **底层核心类**:
  * `Audio2ScoreAnalysisTask`（RTTI 位于 `0x1418c7e00`）
  * `AudioFileAnalysisTask` / `LongAudioFileAnalysisTask`
  * `AudioAnalysisResult` / `AudioChunkData`
* **内部关键配置与参数**（解密自 `0x141374990` 附近的配置表）：
  * `audioTranscriptionOnsetSensitivity`: 音符起音与切分灵敏度阈值
  * `audioTranscriptionLanguage`: 自动多语种识别（`"Chinese"`, `"Japanese"`, `"English"`）
  * `audioTranscriptionTransferPitch`: 自动提取并无损转录人声原始音高曲线（微表情保留）
  * `audioTranscriptionEnableLyrics`: 结合 ASR 语音识别，在生成音符的同时自动填入歌词
  * `audioTranscriptionPitchCorrection`: 音高自动纠偏（半音吸附与乐理调式量化）
* **MCP 超能赋能**:
  * AI 可直接接收用户上传的音频片段（如手机哼唱、干音录音），直接在宿主内部执行 `Audio2Score`，秒级生成包含歌词、音符与真实音高曲线的完整音轨！

---

## 二、音频离线渲染与分轨导出引擎 (`ProjectStreamingMixer`)

官方脚本完全没有导出音频（Render to File）的 API，用户只能手动点击菜单导出。底层实际上存在完整的编程式流式导出接口。

* **底层核心类**:
  * `ProjectStreamingMixer`（RTTI 位于 `0x1418d7334`）
  * `RenderingHelpers` / `TrackStemsIdManager`
* **完整导出配置 Schema**（解密自 `0x14159e400` 处的导出配置表）：
  ```cpp
  struct ExportAudioConfig {
      juce::String destination;       // 输出目录与文件名
      int sampleRate;                 // 采样率: 44100, 48000, 96000, 192000
      int bitDepth;                   // 位深: 16, 24, 32-bit float
      int numChannels;                // 声道数: 1 (单声道) 或 2 (立体声)
      bool exportMixDown;             // 是否导出总线立体声混缩母带
      juce::String aspirationFormat;  // 气音/咬字独立导出格式 ("isolated" 等)
      bool exportPitch;               // 是否伴随导出音高曲线数据 (CSV/MIDI)
      bool bypassEffects;             // 是否 Bypass 音轨效果器 (导出纯干声)
      bool bypassGain;                // 是否 Bypass 混音器推子增益
      bool bypassPan;                 // 是否 Bypass 混音器声像
      int64_t blickAbsoluteBegin;     // 导出起始时间 (Blick)
      int64_t blickAbsoluteEnd;       // 导出结束时间 (Blick)
      juce::Array<Track*> groups;     // 选择导出的分轨/音符组 (Stems)
  };
  ```
* **MCP 超能赋能**:
  * AI 调完音后，可直接发起 `sv_export_audio` 工具调用，自动分轨渲染无损 WAV/FLAC，甚至分离导出纯气声音轨（Aspiration Stems）供后续混音。

---

## 三、AI Retakes 多候选重唱与情绪生成系统 (`RetakeList`)

Synthesizer V Studio Pro 的核心卖点之一是 AI 重录（多样性候选），底层类已完全成型，但官方仅保留残缺接口。

* **底层核心类**:
  * `RetakeList`（符号位于 `0x141361f08`、`0x141597e50`）
  * `AI-Retakes` 属性管理器
* **核心方法与调用链**:
  * `generateTake()`: 请求声学神经网络在同一音符选区上生成另一种音高/音色表情方案
  * `getNumTakes()`: 获取当前选区的候选 Take 总数
  * `setActiveTake(index)`: 在多个候选方案间无缝切换试听
  * `deleteTake(index)`: 删除不符合预期的 Take 候选
  * `vocalModeTakes`: 针对特定声线特性的独立候选变体生成
* **MCP 超能赋能**:
  * AI 可以针对歌曲高潮段落自动调用 `generateTake()` 生成 5 组不同表现力版本，通过智能算法评估打分并选出最优 Take，或并排展示供用户选择。

---

## 四、全格式工程双向导入导出系统 (`FormatConverters`)

宿主底层内置了强大的跨宿主工程转换器，官方脚本沙箱无法接触。

* **支持的双向文件格式**:
  * **`.mid` / `.midi`**: 标准 MIDI 格式转换（多音轨与时钟同步）
  * **`.musicxml` / `.xml`**: 简谱/五线谱 MusicXML 乐谱交换格式
  * **`.vsqx`**: VOCALOID 3/4 工程格式无损转译
  * **`.ust`**: UTAU 工程格式转译
  * **`.ccs`**: CeVIO Creative Studio 工程格式转译
  * **`.s5p`**: Synthesizer V R1 旧版格式向下兼容转译
* **底层对应符号**:
  * `XUProjectConversionOptions`（工程转换选项配置体）
  * `importStripPunctuation`: 导入时歌词标点符号智能清洗
  * `splitLyricsBySpaces`: 词音智能对齐切分
* **MCP 超能赋能**:
  * AI 可直接读取用户发来的 VOCALOID `.vsqx` 或 UTAU `.ust` 文件，在内存中直接调用宿主转换器转入当前工程，实现“一键跨引擎工程迁移”。

---

## 五、声库模型管理器与音色预设 (`DatabaseManager`)

* **底层核心类**:
  * `DatabaseManager`（RTTI 位于 `0x1418c91b9`）
  * `VoiceDownloadInfo` / `LicenseManager`
* **内存特权能力**:
  * 全局枚举当前已载入内存的 `VoiceDatabase` 实体对象链表
  * `VoicePanel::onSingerSelected`: 在主线程直接触发音轨的声学模型切换
  * `voicePresetName`: 加载与应用声音预设（将张力、气音、声线权重、性别参数一键打包应用）
* **MCP 超能赋能**:
  * 彻底打破沙箱封锁，实现 `sv_list_singers`（纯内存直读）与 `sv_set_singer`（内存直调热切）。

---

## 六、发音词典与音素重写子系统 (`PhonemeDictionary`)

* **底层核心类**:
  * `DictionaryPanel`（RTTI 位于 `0x1413890f0`）
  * `dicts` 语言词典映射表
* **内存特权能力**:
  * 动态载入用户自定义字典（`.json` / `.txt` 映射表）
  * 针对专有名词、方言或特定字词，批量重写音素映射（如把特定字强制转写为指定音素串）
  * 细粒度控制音素时序参数：
    * `usingPhonemeTimings`: 音素开始时间与持续时间微调
    * `usingPhonemePosition`: 音素相对音符头部的相对偏移
    * `usingPhonemeActivity`: 音素强度与清晰度权重
* **MCP 超能赋能**:
  * AI 可作为“发音校对专家”，自动扫描全轨歌词，对多音字、生僻字自动注入专属自定义发音词典。

---

## 七、伴奏节奏与速度智能检测 (`autoTempoDetection`)

* **底层入口**:
  * `autoTempoDetection`（符号位于 `0x14134a768`）
* **内存特权能力**:
  * 传入音频伴奏音轨，宿主自动分析伴奏的节拍打击点（Beats / Transients）并计算出动态 BPM 曲线与小节标记（MeasureMarks）。
* **MCP 超能赋能**:
  * 用户导入纯伴奏音频后，AI 可直接触发自动测速与拍号吸附，完成工程的速度线自动铺设。

---

## 八、全特权子系统全景总表

| 子系统 | 核心 C++ 类 / 入口 | 官方沙箱现状 | Hook 可解锁特权能力 |
|---|---|---|---|
| **1. AI 扒谱** | `Audio2ScoreAnalysisTask` (`0x1418c7e00`) | **完全封锁 (0%)** | 接收外部干音/哼唱，自动转写为音符、歌词与音高曲线 |
| **2. 音频导出** | `ProjectStreamingMixer` (`0x1418d7334`) | **完全封锁 (0%)** | 编程式导出母带混缩与分轨 Stems（WAV/FLAC/气音分离） |
| **3. AI Retake**| `RetakeList` (`0x141597e50`) | 残缺未公开 | 自动批量生成 5 组不同表现力的 AI 歌声候选版本 |
| **4. 跨工程转译**| `ProjectConversionOptions` | **完全封锁 (0%)** | 一键导入/导出 VSQX、UST、MusicXML、MIDI |
| **5. 真实切声库**| `DatabaseManager` (`0x1418c91b9`) | **完全封锁 (0%)** | 纯内存毫秒级枚举声库并热切换音轨歌手 |
| **6. 发音词典** | `DictionaryPanel` (`0x1413890f0`) | 仅只读 | 动态注入自定义字音字典，细粒度调节音素时长强度 |
| **7. 自动测速** | `autoTempoDetection` (`0x14134a768`) | **完全封锁 (0%)** | 自动提取伴奏节奏，智能生成 BPM 速度线与拍号 |
| **8. 走带视口** | `MainEditorView` (`0x140b964f0` 等) | 隐藏已解密 | 自动切轨、自动聚焦音符组、全量走带控制 |
| **9. 混音器 DSP**| `TrackMixer` (`0x140ba42a0`) | 隐藏已解密 | 4 大模块效果器（空间混响、EQ、压缩、算法混响）全控 |
