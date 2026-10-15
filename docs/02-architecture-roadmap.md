# SVCopilot 破局指引与架构演进路线图 (Architecture Roadmap)

本文档旨在为 `C:\Users\Kripto\AppData\Roaming\Dreamtonics\Synthesizer V Studio 2\SVCopilot` 项目指明最坚实、最高收益的工程路线，彻底解决原项目在官方 Lua API 局限下遇到的核心痛点。

---

## 一、 现状痛点诊断与根因分析

| 现存痛点 | 原架构表现 | 静态/动态逆向揭示的真实根因 |
|---|---|---|
| **听觉缺失** | 试听操作被标记为 `perception: human_only`，AI 调音盲人摸象 | 官方 API 无音频流导出机制，但 Windows WASAPI 原生支持进程回环采集，根本无需宿主提供 API。 |
| **GUI 强依赖与锁步** | 每次调用必须人工在 SynthV 点击启动脚本，UI 线程存在死锁风险 | 调教动作被局限在运行中 UI 线程；实际上 `.svp` 是标准 JSON，80% 的批量调教与和声生成可在脱机状态下秒级完成。 |
| **声库身份不可观察** | 官方 Lua API 读取 Database 身份被标记为 `capability-blocked` | Lua API 对象做了层级封装未暴露 Database 成员；但在工程 `.svp` 的 `mainRef.database` 中该字段完全明文透明。 |
| **API 文档与实机脱节** | 官方 HTML 遗漏了 13+ 个核心成员函数与 15+ 个类 | 官方文档长期滞后于版本迭代；宿主内存中的 Lua/JS 虚拟机实际暴露了更强大的内部方法。 |

---

## 二、 三大核心作战方案

```
                       ┌────────────────────────────┐
                       │     SVCopilot MCP Server   │
                       └─────────────┬──────────────┘
                                     │
         ┌───────────────────────────┼───────────────────────────┐
         ▼                           ▼                           ▼
  【双引擎内存探针】            【WASAPI 声学闭环】          【脱机 .svp 引擎】
 运行时内存完全解密              捕获实时渲染音频流           纯 UTF-8 JSON 读写
 提取隐藏 Lua/JS 绑定           计算 F0/LUFS/声学证据        免 GUI 离线秒级批量编辑
 (解除 API 盲区)                (实现真实听觉感知)           (解除 UI 锁步与卡顿)
```

### 方案 1：双引擎运行时动态反射探针 (Lua + JavaScript)
- **发现**：Synthesizer V Studio 2 原生内置 **Lua 5.4** 与 **JavaScript** 双脚本引擎。
- **实施**：
  - 本项目已生成 `1_DeepLuaProbe.lua` 与 `2_DeepJSProbe.js`，部署于宿主脚本目录：
    `%APPDATA%\Dreamtonics\Synthesizer V Studio 2\scripts\SVCopilotProbes\`
  - 运行时直接遍历 `debug.getregistry()`、`getmetatable()` 与 `Object.getOwnPropertyNames(SV)`，将宿主在内存解包后公开的所有隐藏方法导出为机器可读的 `runtime-api-surface.json`。
  - 探查 JavaScript 引擎的异步与通信能力（`setTimeout`、`Promise` 等），评估是否能用 JS 作为比阻塞式 Lua Named Pipe 更高效的双工通信端点。

### 方案 2：基于 WASAPI Loopback 的声学感知闭环
- **突破点**：打破“宿主不给音频流就听不见”的思维定势。
- **实施**：
  - 在 MCP 服务端伴随轻量音频捕获服务（基于 Python `soundcard` 或原生 Windows CoreAudio WASAPI）。
  - 在 `sv_audition` 触发播放时，无感启动系统级回环录制，截取当前片段的 PCM 数据。
  - 本地计算声学物理特征：
    1. **F0 音高提取**：通过自相关 / YIN / PyIN 计算连续音高线，与工程内目标音高曲线对比偏差（MSE / 误差半音数）。
    2. **响度与动态**：计算 LUFS 与能量包络，判断发声是否突兀。
    3. **发音时长对齐**：对比音符 Onset 与实际人声能量起始点。
  - 将分析报告作为结构化 `AudioEvidence` 回传给智能体，实现“听觉感知与参数微调”的自闭环。

### 方案 3：纯 `.svp` 工程文件离线无头解析与调教管线
- **突破点**：解除对 SynthV 图形界面的强依赖。
- **实施**：
  - 构建脱机 `.svp` 操作引擎（TypeScript/Python）：
    - 快速读取：提取曲速、节拍、音轨、声库设定、音符序列。
    - 批量分析：利用本地 `clf-data` 28 套发音字典做多音字合法性校验、音域越界检查。
    - 批量重写：自动化生成副歌和声伴唱轨、参数曲线批量平滑化、批量音素重标注。
  - 用户只需指定工程文件路径，MCP 在后台 10 毫秒内完成工程修改，无需用户频繁切换窗口。

---

## 三、 本地就绪工具清单

当前工作区 `E:\Github\SV2\tools\` 下已提供可直接执行的验证脚本：
1. `inspect_pe.py`：对加壳 PE 文件进行深度节区与导入表提取。
2. `inspect_dnni.py`：对 Dreamtonics 专有神经网络文件进行 Header/Chunk 解析。
3. `inspect_svp.py`：对 `.svp` 工程文件进行模型反序列化与结构体探查。
4. `wasapi_recorder.py`：Windows 原生 WASAPI Loopback 录音与声学特征提取原型。
