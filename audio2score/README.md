# 在 SV1 原菜单里用 SV2 模型提取音符

`audio2score.dll` 适用于 Windows x64 的 Synthesizer V Studio Flat 1.11.0b1。它从本机 Synthesizer V Studio 2 Pro 2.3.1 读取音符提取模型。日常使用无需启动 SV2，也无需运行 Python。

## 使用

1. 在 SV1 导入人声，选中要分析的音频片段。
2. 打开 **Automate → Audio Analysis → Extract Notes from Audio**，在原来的窗口选择语言、灵敏度、音高取整和歌词等选项。
3. 确认后用原来的进度窗口查看进度或中止。每段结果保留音频的时间偏移。首条人声轨没有音符、也没有额外音符组时，第一段可以复用它。其余结果各自新增一条人声轨，已有音符不会被覆盖。一次撤销可移除整批结果。

提取音符使用新版模型的频谱、分音预测和音高修正输入。连续音高、音频读取、长片段拼接、最终音符生成和工程写回仍由 SV1 完成。两版的音素编号不同，启用歌词时使用 SV1 的识别器，音符数可能随歌词分音变化。

## 安装和停用

先关闭 SV1。使用已经带有本仓库 `dwmapi.dll` 加载器的 Flat 安装。**只将 `audio2score.dll` 复制到 Flat 的 `plugins` 目录。** 可以和 `menu_fix.dll` 共存。重新启动 SV1 后生效。

| 文件 | 位置 |
| --- | --- |
| 正式插件 | `C:\Program Files\Synthesizer V Studio Flat\plugins\audio2score.dll` |
| SV1 原版模型 | Flat 主程序同目录的 `audio2score.dnni` |
| SV2 模型 | `%ProgramFiles%\Synthesizer V Studio 2 Pro\audio2score.dnni` |

启动时校验引擎、模型文件的 SHA-256 和调用位置。版本不匹配或缺少模型时，插件停止加载，菜单继续使用原版提取及原版落轨方式。可在 `sv_host_info` 的 `plugins` 里查看 `audio2score.dll` 的 `ok` 和 `error`。要主动停用，关闭 SV1，把该 DLL 移出 `plugins` 目录后重启。两份模型和宿主程序都无需恢复。

## 构建

在仓库根目录使用 MinGW-w64 GCC 和 Python 3.12 或更新版本。需要两版软件的原始文件，默认路径和支持的指纹见 [model.py](model.py)。

```bat
cmd /c "cd server && build.bat"
cmd /c "cd audio2score && build.bat"
```

`model.py` 按已校验的本机文件生成 `build/model_layout.h`，其中只有偏移、长度和指纹。正式插件在内存中组装第二份网络，不把模型权重写进 DLL。另生成的 `audio2score_probe.dll`、`build/drive.dll` 和 `build/reuse.dll` 只用于隔离测试。

## 实现和验证范围

- [dialog.c](src/dialog.c) 在宿主界面线程上识别原生提取设置窗，核对外层回调、设置处理函数和菜单完成函数，仅接管该窗口的确认回调。取消设置不会启动提取。
- [job.c](src/job.c) 复制本次选择与设置，复用宿主的音频读取、进度、取消和撤销接口。每个分析任务使用私有的函数表。写回时为每个片段单独选择目标轨，避免 SV1 把多个片段叠进当前人声轨。原生写回会先记录空组，填好音符后插件用组索引和唯一标识找到本次操作的副本，更新重做内容。
- [loader.c](src/loader.c) 用 Flat 的模型加载器在内存中建立第二份网络。[predict.c](src/predict.c) 按 5 毫秒一帧计算频谱，使用新版滤波矩阵和两帧合并的网络。每个窗口复制独立运行状态。原生分析保留发声状态和歌词数据，仍有一部分重复计算。
- 每个正常窗口含 1,024 个主体帧，两边各可带 128 帧上下文。窗口预测全部通过检查后才写回，失败时保留该窗口的原版预测。解码时按新版顺序把相对音高和能量送入音高修正分支，保留原版取整和歌词流程。

以下为日语、灵敏度 80、音高取整、关闭歌词时的本机对照。SV1 回读来自测试实例确认设置后的实际工程，SV2 来自独立实例的原生提取。两边按时间顺序比较，已扣除原音频偏移。最后一行由短片段拼接而成，样本之间有重复。比较衡量的是与 SV2 的一致性。

| 人声样本 | SV1 插件 / SV2 音符数 | 音高一致 | 最大起点差 | 最大时长差 |
| --- | --- | --- | --- | --- |
| G1，21.76 秒 | 97 / 97 | 97 / 97 | 10 ms | 10 ms |
| p1，3.50 秒 | 12 / 12 | 11 / 12 | 10 ms | 10 ms |
| smoke，4.52 秒 | 6 / 6 | 6 / 6 | 5 ms | 15 ms |
| p1 + smoke + p1，11.52 秒 | 27 / 27 | 27 / 27 | 5 ms | 5 ms |

p1 的第 9 个音在 SV1 中是 MIDI 64，SV2 是 65。关闭取整时两边都写入 64。现有证据不足以把这个差异完全归因于取整。

## 回归测试

以下实机命令使用一次性的专用工程。运行前关闭已有 SV1 实例。请使用能辨认出音符的干声，其中至少一段长于 5.76 秒可覆盖多个窗口。

```bat
python -B -X utf8 -m unittest discover -s audio2score/tests -v
python -B -X utf8 -m audio2score.tests.live_plugin "长人声.wav" "短人声.wav"
python -B -X utf8 -m audio2score.tests.live_plugin --blank --lyrics "人声甲.wav" "人声乙.wav"
```

`live_plugin` 支持 2 到 8 段。默认在首轨放一个标记音，`--blank` 留空首轨。脚本移动第一段音频，直接调用设置确认后的入口，核对每条输出轨、偏移、原轨和窗口统计。整批撤销后对比原始轨道，再重做并逐音核对起点、时长、音高、歌词和音素。它不模拟键盘或鼠标。真实设置窗口的回调识别另行验证。

### 单窗口三方对照

`audio2score_probe.dll` 在临时副本里运行原版 SV1 和适配网络，输出写入工程之前的音符。短样本须为 48 kHz 单声道 16 或 24 位 PCM WAV，时长 1 到 5.12 秒，末尾不足 5 毫秒的采样会被丢弃。只有生成 SV2 参考时才需要相邻的 SV2 仓库及其 MCP 服务。所有输出路径须为新文件。

```bat
python -B -X utf8 -m audio2score.tests.reference "人声.wav" "output/a2s/基准.json"
python -B -X utf8 -m audio2score.probe "人声.wav" "output/a2s/对比.json" --reference "output/a2s/基准.json"
python -B -X utf8 -m audio2score.tests.live_pair "较短人声.wav" "较长人声.wav"
```

省略 `--reference` 可只对比原版 SV1 和适配网络。对照文件的音频指纹须与输入一致。`start` 和 `duration` 以秒为单位，`pitch` 为 MIDI 音高。数量不同时只报告数量，避免错位比较。`live_pair` 在同一实例连续运行两个不同长度的窗口，检查网络状态是否正确重置。
