# SynthVCopilot 对照与 SV2 能力缺口

最初对照基于本仓库 `ce59d9a4` 和下列公开仓库快照。当前可执行步骤见[日语歌技能与方法索引](sv2-methods.md)。上游版本和接口不作为本项目的运行前提。

## 六项技能如何落在本项目

参考 [SynthVCopilot/SKILLS 的六个主题](https://github.com/SynthVCopilot/SKILLS/tree/dd605d35c76f6099be0adbd1cdfd2e7f8cead7a0)。本地按现有宿主能力独立编写，未引入上游技能包。原包有 [Commons Clause 与附加条款](https://github.com/SynthVCopilot/SKILLS/blob/dd605d35c76f6099be0adbd1cdfd2e7f8cead7a0/LICENSE-ADDITIONAL.md)，涉及捆绑销售、输出和 AI 披露。若要分发原文或衍生包，另核对许可。

| 参考主题 | 本地入口 | 采用范围 |
|---|---|---|
| synthv-agent | [工程编辑](../.agents/skills/sv2-project-edit/SKILL.md)、[建谱](../.agents/skills/sv2-project-build/SKILL.md) | 按目标读上下文、先核对整批、只写变化项、超时回读。保留自由 Lua 和一步撤销 |
| synthv-tuning | [症状表](vocal-diagnosis.md#症状表)、[调音回合](../.agents/skills/sv2-vocal-tuning/SKILL.md) | 用可区分原因的对照选改法。声线以实际声库为准，沿用本地 SVR3 规则 |
| synthv-audio-critique | [只读听审](../.agents/skills/sv2-phrase-critique/SKILL.md) | 独立人声与伴奏分听、短窗比较、参考演唱与歌词对齐。模型仅作线索 |
| lyric-writing | [日语作词与核词](../.agents/skills/sv2-lyrics/SKILL.md) | 字义、重音、韵脚与可唱性。现有歌词的修改范围由任务决定 |
| composition-arrangement | [作曲编曲](../.agents/skills/sv2-composition/SKILL.md)、[分唱和声](../.agents/skills/sv2-vocal-arrangement/SKILL.md) | 段落递进、声部职责、节奏和遮蔽。完整编曲工作站不在本项目内 |
| synthv-inject | [宿主升级](../.agents/skills/sv2-host-upgrade/SKILL.md)、[原生模块](../server/README.md) | 沿用本机版本核对、原生保存、声库、音素、渲染和实机验收。不同构建的偏移不能移用 |

## 已有实现与剩余缺口

已有操作沿用本项目 MCP 与离线工具。下表区分已有脚本、需要人工判断的地方，以及尚未自动化的部分。

| 触发场景 | 已有基础与缺口 | 最小验收 |
|---|---|---|
| 外部计算后工程已变 | [Bridge 的旧值检查](https://github.com/SynthVCopilot/synthv-agent-bridge/blob/ab6bdc76d3b85ed02497300683f7c2f8c79759b4/synthv/SynthVAgentBridge.lua#L2948-L2958) 可借鉴。[批量预览](../.agents/skills/sv2-project-edit/scripts/notes.lua)与[实机验收](../tools/tests/live_skills.py)已有旧值冲突检查。失去响应仍需回读 | 在专用工程里读两音后只改第二音，旧计划应在第一笔写入前停止。模拟丢响应后回读，不能重复加音 |
| 频繁准备盲听 | [Toolbox 的音频分析](https://github.com/SynthVCopilot/synthv-toolbox/blob/b2f3b5d6ae85c60574e8276f4f2d2c1b22597927/src/PiDesktop.Tauri/electron/services/audio-clip-analysis.ts#L98) 提供片段指标。已有范围渲染、[乐句核验](phrase-review.md)和[盲听包](../.agents/skills/sv2-render-review/SKILL.md)，按路径输入同窗 PCM，支持衰减到相同 RMS | 按导出清单挑选对应文件，保留原始电平与声道。试听增益、起点、盲号映射单独保存。可还原工程时间，静音不放大，无削波 |
| 要模型参与验收 | [听审记录](audio-models.md)已有误报。未接自动模型调用和评分 | 独立测相同样本误报、换序一致性、局部定位和弃答。未达任务要求时只作线索 |
| 参考演唱扒腔或 LRC 多遍副歌错位 | `sv_add_audio_track`、`sv_extract_notes` 和合成音素已可用。[按遍核对](../.agents/skills/sv2-cover-prep/references/alignment.md)和[假名落字检查](../.agents/skills/sv2-lyrics/SKILL.md)已有入口，实际参考录音的字界仍需人工确认 | 同词重复、速度漂移、一字多音和缺字都能回查来源，无法确定的边界保留为空 |
| 直接拿到 MIDI 或 MusicXML | [Bridge 支持单旋律预览导入](https://github.com/SynthVCopilot/synthv-agent-bridge/blob/ab6bdc76d3b85ed02497300683f7c2f8c79759b4/README_CN.md#L32-L43)。我们的 Voice-to-MIDI 接收音频，未提供同类乐谱预览 | 有实际文件需求时先查宿主导入能力。预览声部、速度变化、歌词与重叠，明确旋律后经宿主导入并核对时间 |

## 保留的实现选择

- [Harmony](https://github.com/SynthVCopilot/SV1_Harmony_API/tree/329d163) 的字段差量适合写回脚本。无需引入 SV1 文件轮询、定时回调或整份工程交换。
- [Bridge 的失败恢复说明](https://github.com/SynthVCopilot/synthv-agent-bridge/blob/ab6bdc76d3b85ed02497300683f7c2f8c79759b4/README_CN.md#L211-L230) 值得沿用。旧版崩溃清单只作试验提示，本机以专用宿主验证为准。
- 继续用 `sv_render` 导出。仅当问题只在实时播放中出现且文件无法重现时，才重新评估进程回环录音。
- [pi-agent](https://github.com/SynthVCopilot/pi-agent/tree/ddc7e4f) 的运行时、桌面工具箱、账号管理与离线工程改写不引入。外部模型若要试验，与服务端构建和 Python 标准库工具隔离。
