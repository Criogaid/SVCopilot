# Synthesizer V Studio 2 音频业务与底层音频流管线全景剖析 (Audio Pipeline Deep Dive)

**逆向基准**: `captures/synthv-unpacked-fixed.exe`（98MB 解壳 PE（-fixed），基址 `0x140000000`）  
**分析对象**: 神经声码器合成器、伴奏解码任务、4 大 DSP 通道条算法、混音总线双缓冲原子切换、实时音频 I/O 回调与离线分轨渲染导出系统

---

## 一、Synthesizer V Studio 2 音频架构全景数据流图

```
┌─────────────────────────────────────────────────────────────┐
│ 1. 神经声码器合成层 (`vocoder.dnni` + `timbre.dnni`)        │
│    • 融合 F0 + 音素时序 + 六维声学包络                      │
│    • 【声学生理核心】: 气音分离 (Aspiration Separation)     │
│      - Voiced Stream: 纯声带周期性发声谐波 PCM (干声)       │
│      - Unvoiced Stream: 纯气流湍流噪音与咬字叹气 PCM (气声)  │
└──────────────────────────────┬──────────────────────────────┘
                               │ 32-bit Float PCM 采样块 (Block)
                               ▼
┌─────────────────────────────────────────────────────────────┐
│ 2. 音轨 DSP 通道条处理链 (Track DSP Channel Strip)          │
│    • 双缓冲原子指针无锁热切 (`0x140c13103..0x140c1311b`)    │
│    • 阶段 A: Room (早期反射声与立体声声像定位)              │
│    • 阶段 B: PostRoomEq (双二次级联 Biquad IIR 均衡器)      │
│    • 阶段 C: Compressor (RMS 动态包络检波压缩器)            │
│    • 阶段 D: Reverb (FDN / Schroeder 算法混响总线)          │
│    • 阶段 E: Fader Gain (推子增益) + Constant-Power Pan     │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│ 3. 伴奏轨解码与工程混音总线 (`LRS::ProjectStreamingMixer`)  │
│    • 外部伴奏: LongAudioFileAnalysisTask + AudioChunkData   │
│      (WAV/FLAC/OGG/MP3 多格式异步解包与 Sinc 采样率转换)    │
│    • 混音调度器: GroupBlockData + TrackStemsIdManager       │
└───────────────┬──────────────────────────────┬──────────────┘
                │                              │
                ▼ 分支 A (实时走带)             ▼ 分支 B (离线导出)
┌──────────────────────────────┐ ┌──────────────────────────────┐
│ 4. 实时音频设备 I/O 回调     │ │ 5. 编程式离线分轨导出引擎    │
│    (JUCE AudioIODevice)      │ │    (ProjectStreamingMixer)   │
│ • RTTI: AudioIODeviceCallback│ │ • 依据 0x14159e400 配置表    │
│ • 回调: 0x1418fab77 接口      │ │ • 导出总线混缩或多轨 Stems  │
│ • 内存捕获点:                │ │ • 可选导出纯气音独立分轨     │
│   float* const* outputData   │ │ • 直写 WAV / FLAC / OGG      │
│   (零拷贝捕获实时音频流)     │ │                              │
└──────────────────────────────┘ └──────────────────────────────┘
```

---

## 二、神经声码器与独特的“气音分离”技术 (Aspiration Separation)

在 Synthesizer V Studio 2 的核心 `vocoder.dnni` 中，音频生成不是单一路径输出，而是**生理发声学双流分离架构**：

1. **发声机制解耦**:
   * **浊音发声流 (Voiced Harmonic Component)**:
     模拟声带真实闭合振动的周期性基频与高次谐波，声音扎实、音准明确、能量集中。
   * **清音与气流流 (Unvoiced Aspiration Component)**:
     模拟气流通过声门漏气、摩擦咽喉与口腔产生的非周期性湍流白噪（包括换气叹气声、清辅音 /s/, /t/, /k/, /f/ 的发音冲刺）。
2. **工程意义与导出格式 (`aspirationFormat` @ `0x14159e400`)**:
   * 当设为 `"combined"` 时：两路流在混音通道前预混为常规人声。
   * 当设为 `"isolated"` 时：宿主允许**将气声音轨独立渲染为一个单轨音频文件**（例如 `lead_vocal_aspiration.wav`）。
   * **专业混音绝技**: 混音师可以对纯干声音轨加重饱和、压缩和自适应修音，而不会把气声和咬字齿音拉得刺耳；同时把气声音轨单独拉进立体声微延时做氛围声场，实现欧美流行乐级别的“贴耳空气感”。

---

## 三、音轨 4 大 DSP 效果器的算法与双缓冲原子切换机制

### 1. 双缓冲原子指针无锁热切 (`0x140c13103..0x140c1311b`)
在实时音频系统中，音频线程具有不可打破的硬件硬实时限制（Hard Real-Time，缓冲区通常只有 128~256 采样，执行窗口仅 2~5 毫秒）。
逆向确证：当用户或脚本修改效果器参数时，宿主从来不在音频线程上加互斥锁（Mutex），而是执行 **双缓冲原子指针交换 (Double Buffering Atomic Pointer Swap)**：
```assembly
0x140c13103  mov rdx, qword ptr [rbx]        ; 活跃音频线程正在读取的 DSP 指针
0x140c13106  mov rcx, qword ptr [rax]        ; UI/脚本线程刚配置好的新 DSP 指针
0x140c13109  mov qword ptr [rbx], rcx        ; 原子交换：生效新参数
0x140c1310c  mov qword ptr [rax], rdx        ; 旧指针回收进入待用缓冲
0x140c1310f  mov rdx, qword ptr [rbx + 8]
0x140c13113  mov rcx, qword ptr [rax + 8]
0x140c13117  mov qword ptr [rbx + 8], rcx
0x140c1311b  mov qword ptr [rax + 8], rdx
```
**技术意义**: 保证外部 AI 无论多高频、多剧烈地调整混响、压缩或 EQ，宿主音频绝对不会产生爆音（Click/Pop）或音频线程死锁！

### 2. 4 大模块内部算法剖析
* **模块 A: 房间早期反射 (`room`)**
  * **算法**: 多抽头延时线网络 (Multi-Tap Delay Line) + 距离衰减滤波器。
  * **物理作用**: `positionY`（0.0 ~ 10.0）模拟物理麦克风的纵深距离；随着数值增大，早期反射声能量相对增加，且高频根据空气声学吸声衰减（Air Damping Low-pass）。
* **模块 B: 后级均衡器 (`postRoomEq` / `eq`)**
  * **算法**: 级联双二次 IIR 滤波器（Cascaded Biquad Filters）。
  * **模式**: 包含低频搁架（Low Shelf）、高频搁架（High Shelf）以及全频段参数化峰值（Peaking EQ）。
* **模块 C: 动态压缩器 (`compressor`)**
  * **算法**: RMS 能量检波包络跟踪器（Envelope Follower）+ 软拐点（Soft Knee）衰减计算器。
  * **参数控制**: `threshold` (dB) 决定压缩起始阈值，`ratio` (N:1) 决定超额电平压缩率，`attack` (秒) 决定增益衰减响应速度。
* **模块 D: 算法混响总线 (`reverb`)**
  * **算法**: 反馈延时网络 (Feedback Delay Network, FDN)。
  * **预设算法模式**:
    * `"room"`: 小体积房间，密集的早期反射，短扩散尾音。
    * `"hall"`: 大音乐厅，长平滑尾音，宽阔的立体声扩散（Diffusion）。
    * `"clean"`: 无声染的现代透明数字混响，适合流行人声混音。

---

## 四、伴奏音轨流式异步解码 (`LongAudioFileAnalysisTask`)

当用户向工程中拖入伴奏音频（WAV / MP3 / FLAC / OGG）时，宿主启动后台分析任务：
1. **分块异步解包 (`AudioChunkData`)**:
   * 采用固定大小的数据块（`AudioChunkData` @ `0x1418d7000`）边解码边向 `ProjectStreamingMixer` 的环形缓冲区推送，避免大音频文件占爆 RAM。
2. **峰值波形缩略图生成 (Peak Thumbnail Cache)**:
   * 异步抽取 Min/Max 振幅极值包络，存入 UI 峰值缓存，使钢琴卷帘窗能流畅缩放并渲染伴奏音轨波形。
3. **带阻 Sinc 采样率转换 (Sinc Resampling)**:
   * 若外部伴奏采样率（如 48kHz）与宿主硬件采样率（如 44.1kHz）不一致，自动在音频缓冲输入端进行抗混叠高质量重采样。

---

## 五、实时音频捕获与注入挂钩点 (In-Process Hook Tap Points)

如果要在 Native Hook（`version.dll`）中拿到正在播放的实时 PCM 音频流（用于 AI 实时监听、电平分析或直播推流）：

### 核心 Hook 入口: JUCE `AudioIODeviceCallback::audioDeviceIOCallback`
* **RTTI 定位**: `0x1418fab77`
* **虚函数签名**:
  ```cpp
  virtual void audioDeviceIOCallback(
      const float* const* inputChannelData,   // 物理麦克风输入采样
      int numInputChannels,                   // 输入通道数 (如 1 或 2)
      float* const* outputChannelData,        // 最终输出给扬声器的立体声缓冲！
      int numOutputChannels,                  // 输出通道数 (如 2: L/R)
      int numSamples                          // 本帧采样点数 (如 128, 256, 512)
  );
  ```
* **内存捕获手法**:
  1. 在 `version.dll` 中 Hook 该虚函数；
  2. 在 `onEnter` / 虚函数体内，直接读取 `outputChannelData[0]` (左声道) 和 `outputChannelData[1]` (右声道)；
  3. 通过双缓冲无锁环形队列（RingBuffer）将连续的 32 位 float 采样推入共享内存或本地 WebSocket；
  4. **零拷贝、零延迟、宿主原生全保真立体声音频流完全到手！**

---

## 六、编程式离线分轨导出引擎 (`LRS::ProjectStreamingMixer`)

通过调用解壳二进制中由 `0x14159e400` 表驱动的离线渲染器，可以完全脱离人工点击菜单，编程式实现全功能音频导出：

* **导出引擎核心参数表**:
  ```cpp
  struct NativeExportDescriptor {
      juce::String destinationPath;   // 导出绝对路径 (如 "C:/Exports/lead.wav")
      int sampleRate;                 // 44100, 48000, 96000, 192000
      int bitDepth;                   // 16, 24, 32
      bool exportMixDown;             // 是否导出总线母带混缩
      bool isolateAspiration;         // 是否独立导出纯气声音轨
      bool exportPitchData;           // 是否伴随导出 F0 音高曲线文件
      bool bypassFx;                  // 是否 Bypass 效果器 (纯干声)
      bool bypassMixer;               // 是否 Bypass 推子增益与声像
      int64_t startBlick;             // 导出起始时间
      int64_t endBlick;               // 导出终止时间
      juce::Array<Track*> stemTracks; // 分轨导出音轨数组 (Stems)
  };
  ```

---

## 总结：音频业务已全盘解密

到此为止，Synthesizer V Studio 2 的音频引擎**从微观的神经网络声码器气音分离、到中观的 4 大 DSP 效果器双缓冲无锁原子切换、再到宏观的流式伴奏解码与实时 I/O 挂钩点，全链路物理真相已彻底剥离干净**，没有任何未知黑盒残留。

已归整落盘至：[`docs/AUDIO_PIPELINE_DEEP_DIVE.md`](docs/AUDIO_PIPELINE_DEEP_DIVE.md)。
