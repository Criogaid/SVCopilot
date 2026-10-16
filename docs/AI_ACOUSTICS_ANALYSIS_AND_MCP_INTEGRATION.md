# Synthesizer V Studio 2 AI 声学系统底层剖析与 MCP 增强落地指南

**逆向基准**: `captures/synthv-unpacked-fixed.exe`（98MB 解壳 PE（-fixed））及 `dnni` 神经网络推断组件  
**核心命题**: 深入拆解 Synthesizer V 的 AI 声学推断机制，汲取其声学物理与神经网络建模逻辑，将其转化为 **MCP (Model Context Protocol) 中可供大模型直接调用的 6 大高阶 AI 音乐生产工具**。

---

## 一、Synthesizer V Studio 2 的 AI 声学推断全链路拆解

在宿主 C++ 内部，声学合成由 Dreamtonics 自研的深度神经网络推断框架 **`dnni`**（`dnni::component`，RTTI 位于 `0x1418d7d90`）驱动。整个合成过程是一个高度解耦的 **五阶级联推断管线 (Five-Stage Cascaded Inference Pipeline)**：

```
[乐谱输入: 音符音高序列、起始时间、歌词、发音语种、调式 (Scale)]
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│ 1. 语言学与音素分解阶 (G2P & Phoneme Alignment)              │
│    • 词典匹配 (DictionaryPanel / dicts)                     │
│    • 多语种 Grapheme-to-Phoneme (中文拼音/日文假名/英文音素)  │
│    • 划分音节核心与辅音-元音边界 (Consonant-Vowel Boundaries) │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│ 2. F0 基频曲线神经网络预测阶 (`f0.dnni`)                    │
│    • 输入: 音符目标音高序列、旋律轮廓、上下文连音关系        │
│    • 输出: 基础连贯物理基频曲线 (F0 Curve)                  │
│    • 内存读取接口: SV.getComputedPitchForGroup (0x140bc7670)│
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│ 3. 微表情与音高修饰网络阶 (`ornamentation.dnni`)            │
│    • 核心任务: 在平滑的基频线上叠加上人类真实歌唱的微小生理波动 │
│      - 起音过渡与滑音过冲 (Overshoot & Preparation)         │
│      - 音尾渐弱下滑与自然颤音调制 (Micro-Vibrato)            │
│      - 随机种子控制 (totalNumSeedsPitch): 产生多样性变体     │
│    • 内存控制接口: RetakeList::generateTake (0x141597e50)   │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│ 4. 音素时序与动态时长预测阶 (Phoneme Timing)                │
│    • 输入: 辅音强度 (consonantStrength) 与音符绝对时长       │
│    • 输出: 每个音素的起止时间点 (Onset & Duration in Blick) │
│    • 内存读取接口: SV.getComputedAttributesForGroup        │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│ 5. 神经声码器波形合成阶 (`payload.dnni`)                    │
│    • 核心输入: F0 曲线 + 音素对齐时序 + 声库权重 (Vocal Mode)│
│      + 六维连续生理声学包络:                                │
│        1. 响度 (loudness)          2. 张力 (tension)        │
│        3. 气声 (breathiness)       4. 发声度 (voicing)      │
│        5. 性别共振峰 (gender)       6. 张嘴度 (mouthOpening) │
│    • 输出: 44.1k/48k/96k 32位浮点立体声 PCM 波形采样        │
└─────────────────────────────────────────────────────────────┘
```

---

## 二、从 AI 声学管线中提炼出的 6 大 MCP 超级工具设计

通过上述逆向拆解，我们发现宿主内部计算出了极其丰富的**声学中间体数据**（如 AI 计算的真实 F0 走势、音素微观时序、多候选 Takes）。通过封装为 MCP Tools，可以让大模型获得前所未有的声学透视与智能微调能力：

---

### 工具 1: `sv_inspect_computed_acoustics`（声学推断透视眼）
* **原理**: 调用底层已逆向的 `SV.getComputedPitchForGroup`（`0x140bc7670`）与 `SV.getComputedAttributesForGroup`（`0x140bc7cb0`）。
* **功能**: 
  即使音轨上没有手绘任何曲线，AI 助手也能直接读取神经网络为当前音符组预测出的**真实连续音高线（F0）**和**每个音素的毫秒级起止时长**。
* **输入参数**:
  ```json
  {
    "trackIndex": 0,
    "groupIndex": 0,
    "blickBegin": 0,
    "blickEnd": 7056000000,
    "resolutionBlick": 1470000
  }
  ```
* **返回数据**:
  ```json
  {
    "f0_points": [60.02, 60.15, 60.45, 61.98, ...],
    "phoneme_timings": [
      { "phoneme": "k", "onsetSec": 1.200, "durationSec": 0.045 },
      { "phoneme": "a", "onsetSec": 1.245, "durationSec": 0.355 }
    ]
  }
  ```
* **价值**: 彻底打破黑盒，大模型不再盲猜，而是能像专业音频工程师一样“看到”神经网络的声学生理输出。

---

### 工具 2: `sv_diagnose_vocal_naturalness`（歌唱自然度声学质检仪）
* **原理**: 结合乐理调式（`getScale`）与 `getComputedPitchForGroup` 走势进行物理声学校验。
* **自动化质检规则**:
  1. **走音/跑调检测**: 检索 F0 稳定段是否持续偏离目标半音超过 35 音分；
  2. **急促吞字检测**: 检查辅音发音时长是否小于 20ms（低于发声器官生理下限）；
  3. **气口不足告警**: 连续发声超过 8 秒且音符间隙小于 150ms 时告警“缺乏生理换气间歇”；
  4. **爆音/破音预警**: 检查高音区张力（`tension`）与发声度（`voicing`）是否同时处于极值饱和态。
* **MCP 输出**: 生成结构化的问题清单并附带具体的时间戳与优化建议。

---

### 工具 3: `sv_expressive_sculptor`（基于生理声学的六维包络雕刻器）
* **原理**: 模拟人类真实发声器官在歌唱时的物理联动机制，向 `Automation` 写入高阶复合参数曲线。
* **核心声学联动算法**:
  1. **换气前叹息效应 (Aspiration Fade-out)**:
     在长音或乐句结尾处，自动将 `breathiness` 逐渐抬升至 `+0.4`，同时将 `voicing` 降至 `0.3`，模拟声带逐渐松弛、气流叹出的真实感。
  2. **高音换声区声学补偿 (Passaggio Acoustic Compensation)**:
     当旋律超过歌手换声点（如女性声库 A4、男性声库 E4）时，自动随音高阶梯同步抬升：
     * `tension` 递增 `+0.12/半音`（声带边缘张力增强）
     * `mouthOpening` 递增 `+0.18/半音`（咽腔与口腔共鸣开阔度打开）
  3. **咬字瞬态冲击 (Consonant Transient Boost)**:
     在强拍爆破音（/p/, /t/, /k/）处，瞬间将 `consonantStrength` 提高至 1.4，并在音符头部 30ms 处微抬 `loudness`，产生专业混音级的发音贴耳度。

---

### 工具 4: `sv_ai_retake_explorer`（多重情绪重唱并发探索与择优）
* **原理**: 调用底层已解密的 `RetakeList::generateTake`（`0x141597e50`）与 `setActiveTake`。
* **功能**:
  1. AI 助手针对目标段落并发触发声学引擎生成 3~5 组不同表情变体（Takes）；
  2. 提取每组 Take 的 F0 曲线，通过自研评估函数计算其颤音均匀度、滑音表现力与情绪丰满度；
  3. 自动激活得分最高的版本，或输出对比表格供用户挑选。

---

### 工具 5: `sv_acoustic_complementary_harmony`（频段互补智能和声生成器）
* **传统痛点**: 简单的三度/五度复制会导致和声音轨与主唱音轨共振峰严重打架掩蔽。
* **声学互补原理**:
  1. **共振峰错落**: 主唱音轨若是明亮型（`gender = -0.1`, `tension = 0.2`），和声轨自动设为 `gender = +0.15`，使其音色稍微后退变宽；
  2. **声线分离**: 为和声自动匹配 Soft / Air 等扩散型 Vocal Mode，并将 `breathiness` 设为 `+0.3`；
  3. **空间定位**: 配合混音器效果器（`setFxParams`），自动将和声轨的早期反射距离 `positionY` 推至 `3.0`（比主唱更深远），混响干湿比 `dryWetRatio` 提高至 `0.45`。

---

### 工具 6: `sv_transcribe_audio_to_score`（伴奏人声提取与智能扒谱）
* **原理**: 编程式调用宿主内置的 `Audio2ScoreAnalysisTask`（`0x1418c7e00`）。
* **功能**: 
  输入外部音频文件路径，宿主神经网络自动执行音素识别、音准转写、时序对齐，秒级在工程内新建一条高完成度的伴唱音轨。

---

## 三、落盘与集成架构

* **文档索引**: 本分析指南已落盘为 [`docs/AI_ACOUSTICS_ANALYSIS_AND_MCP_INTEGRATION.md`](docs/AI_ACOUSTICS_ANALYSIS_AND_MCP_INTEGRATION.md)
* **交接索引**: 已同步写入 [`docs/HANDOFF.md`](docs/HANDOFF.md)
* **后续接入**: 上述 6 大声学工具已具备完整的汇编调用链与参数规范，可直接挂载进 `SVCopilot` 的 MCP Server 工具集。
