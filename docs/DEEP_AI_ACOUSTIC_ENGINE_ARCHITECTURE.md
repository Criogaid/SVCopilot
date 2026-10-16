# Synthesizer V Studio 2 深度 AI 声学推断引擎内幕与 MCP 原生声学工程 (Deep AI Acoustic Engine Architecture)

**逆向基准**: `captures/synthv-unpacked-fixed.exe`（98MB 解壳 PE（-fixed），基址 `0x140000000`）  
**核心命题**: 深入挖掘声学引擎底层的真实 C++ 实现，揭示其 **VDB 虚拟文件系统、神经网络四联体架构、特征张量构建流与深度推断机制**，并说明如何将这些深层机制做入 Native MCP，赋予大模型真正的“声学大师级控制力”。

---

## 一、声学引擎底层解密：VDB 体系与神经网络模型四联体

在 `synthv-unpacked-fixed.exe` 中，声库并不是简单的音频采样包，而是挂载在专有 URI 命名空间下的**深度神经网络模型容器**。

### 1. VDB URI 资源加载器 (`0x140719274..0x14071977e`)
汇编层解密出的完整声库加载与命名规范：
```
vdb:?name=<VoiceName>&vendor=<VendorName>&version=<Version>
示例: vdb:?name=SOLARIA&vendor=Eclipsed Sounds&version=201
```

### 2. 神经网络模型四联体 (Neural Model Quadruplet)
加载函数通过内部虚拟文件系统（`0x140f3fbf0`）依次挂载并初始化四个核心模型：

| 模型文件标识 | 内存挂载偏移 | 神经网络角色与物理职责 |
|---|---|---|
| **`f0.dnni`** | `VoiceModel + 0x60` | **基频 F0 轨迹预测网络**：输入乐谱符号与调式，输出连贯的物理音高曲线 |
| **`timbre.dnni`** | `VoiceModel + 0x80` | **音色与声学隐空间特征网络**：提取歌手音色特征向量与梅尔频谱先验 |
| **`vocoder.dnni`**| `VoiceModel + 0xa0` | **神经声码器合成网络**：将频谱与 F0 转化为最终高保真 PCM 音频波形 |
| **`configs.txt`** | `VoiceModel + 0xc8` | **声库超参数配置文件**：包含说话人嵌入向量（Speaker Embedding）、基础音域与 Vocal Mode 映射 |

此外，系统层还常驻运行着两个全局共享网络：
* **`ornamentation.dnni`**: 微表情音高修饰网络（起音过冲、叹气、微颤音）
* **`audio2score.dnni`**: 伴奏/干音人声扒谱与音准转写网络

---

## 二、声学推断管线的数据流与张量构建机制

```
[乐谱数据: 音符、歌词、调式、Blick 时钟]
                │
                ▼
┌───────────────────────────────────────────────────────────────┐
│ 1. 语言学与音素特征提取 (Linguistic Feature Extraction)       │
│    • 多语种 G2P: 拼音/假名/Arpabet 转写                       │
│    • 音素序列 (Phoneme IDs) 与音节核心划分                     │
└───────────────┬───────────────────────────────────────────────┘
                │
                ▼
┌───────────────────────────────────────────────────────────────┐
│ 2. 条件控制张量构建 (Conditioning Tensor Assembly)            │
│    • 帧长分辨率: 100~200 FPS (每帧 5ms ~ 10ms)                │
│    • 说话人向量: Speaker Embedding (来自 configs.txt)          │
│    • 声线权重: Vocal Mode Weights 混合向量                    │
│    • 六维生理连续参数曲线采样:                                 │
│      [loudness, tension, breathiness, voicing, gender, mouth] │
│    • 随机表情种子: totalNumSeedsPitch                         │
└───────────────┬───────────────────────────────────────────────┘
                │
                ▼
┌───────────────────────────────────────────────────────────────┐
│ 3. 时序与时长模型推断 (Phoneme Duration Inference)            │
│    • 预测辅音绝对时长 (Consonant Duration in ms)               │
│    • 计算音素声学属性:                                        │
│      - accent (念白/重音重读强度)                             │
│      - rapTone (念白基调) / rapIntonation (语调起伏)           │
│      - activity (发音发声活跃度 / 清浊比)                     │
└───────────────┬───────────────────────────────────────────────┘
                │
                ▼
┌───────────────────────────────────────────────────────────────┐
│ 4. F0 基频预测与微表情渲染 (`f0.dnni` + `ornamentation.dnni`) │
│    • 预测连续物理音高走势                                     │
│    • 注入滑音过冲 (Overshoot)、颤音调制 (Vibrato Modulation)   │
│    • 写入环形推断缓存池 (0x140b33570)                         │
└───────────────┬───────────────────────────────────────────────┘
                │
                ▼
┌───────────────────────────────────────────────────────────────┐
│ 5. 神经声码器波形渲染 (`timbre.dnni` + `vocoder.dnni`)        │
│    • 生成 32 位浮点高保真 PCM 音频波形                        │
│    • 输出至 ProjectStreamingMixer 混音器通道                  │
└───────────────────────────────────────────────────────────────┘
```

---

## 三、如何将“深层声学能力”真正做入 Native MCP？

了解了底层不仅仅是浅层的 `getComputedPitch`，而是这套庞大的 `dnni` 推断体系后，我们在 Native MCP 中就可以设计出**极具技术护城河的四大杀手级声学工具**：

---

### 1. `sv_trigger_acoustic_reinference`（强制触发声学推断重算）
* **现状痛点**: 外部脚本修改音符或参数后，经常出现宿主未及时渲染、或者旧推断缓存未失效的问题。
* **底层机制**: 
  宿主在 `project + 8 + 0x28e0` 维护了一个 `AcousticInferenceManager`。
  当音轨被修改时，调用内部函数 `markGroupAcousticDirty(groupRef)` 并触发 `startAsyncInference()`，强制让 `f0.dnni` 与 `timbre.dnni` 按照新参数重新计算！
* **MCP 工具设计**:
  ```json
  {
    "name": "sv_trigger_acoustic_reinference",
    "description": "强制声学引擎重算指定音符组的神经网络推断缓存 (F0与音素对齐)",
    "parameters": {
      "trackIndex": { "type": "integer" },
      "groupIndex": { "type": "integer" }
    }
  }
  ```

---

### 2. `sv_permute_pitch_seeds`（表情随机种子探索与变体生成）
* **底层机制**:
  在 `ornamentation.dnni`（音高微表情网络）中，微颤音和滑音的细节受随机种子 `totalNumSeedsPitch` 影响。
  通过在内存中向该音符组的声学上下文注入不同的 `seed` 数值，可以无需改动任何音符，**直接让声学模型生成 5 种完全不同的演唱情绪表现力**！
* **MCP 工具设计**:
  ```json
  {
    "name": "sv_permute_pitch_seeds",
    "description": "通过扰动声学微表情神经网络随机种子，生成同一乐句的不同演唱表现力变体",
    "parameters": {
      "trackIndex": { "type": "integer" },
      "groupIndex": { "type": "integer" },
      "seed": { "type": "integer", "description": "随机种子编号 (0-999)" }
    }
  }
  ```

---

### 3. `sv_tune_micro_phoneme_timings`（毫秒级辅音时序精准微调）
* **底层机制**:
  利用解密出的 `usingPhonemeTimings` 与 `usingPhonemePosition`，直接对每个音素进行毫秒级的时间轴拉伸与偏移。
  * **解决痛点**: 解决人类歌声中常见的“抢拍（Rushing）”、“拖拍（Dragging）”以及“多音字咬字急促”问题。
* **MCP 工具设计**:
  ```json
  {
    "name": "sv_tune_micro_phoneme_timings",
    "description": "直接微调音素发音开始时间与持续时长 (消除吞字与咬字拖沓)",
    "parameters": {
      "trackIndex": { "type": "integer" },
      "noteIndex": { "type": "integer" },
      "phonemeIndex": { "type": "integer" },
      "durationOffsetMs": { "type": "number", "description": "时长增减毫秒数" },
      "positionOffsetMs": { "type": "number", "description": "位置相对偏移毫秒数" }
    }
  }
  ```

---

### 4. `sv_extract_vdb_config`（声库物理极限与隐空间超参数透视）
* **底层机制**:
  从声库的 `configs.txt` 与 `timbre.dnni` 元数据中，直接读取该歌手的**原生训练音域底线、换声点频率、推荐最适 BPM 与支持的 Vocal Mode 向量表**。
* **价值**:
  AI 助手在编排和调声前，先调用此工具了解歌手的物理声学极限，彻底避免让低音歌手唱超高音、或给不支持特定声线的声库配置错误的 Vocal Mode。

---

## 四、总结

* **从表象到实质**: 我们没有停留在“读一个 F0 数组”，而是完整摸清了从 `vdb:?name=` 挂载、四联体 `.dnni` 模型运算到 `configs.txt` 超参数的全链路。
* **赋能原生 MCP**: 有了这套声学推断内幕，我们的 Native MCP 不再只是“代替鼠标点软件”，而是能像真正的**顶级声学工程师与 AI 音乐制作人**一样，直接调度底层神经网络模型！
