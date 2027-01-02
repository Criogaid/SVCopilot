# SV2 调音工作区

在 Synthesizer V Studio 2 Pro 里调声、分析和制作歌曲的工作区。**在本目录里启动 Codex、Pi 或 Claude Code**，它们会读取这里的 `AGENTS.md`、技能和 MCP 配置。MCP 服务本体与它的开发资料在[上一层](../README.md)。

要从一首歌开始，先看[项目工作方式](.codex/tuning.md)。听感问题可从[演唱设计](.agents/skills/sv2-tune/SKILL.md)和[一段挽留与回答](.agents/skills/sv2-tune/references/handoff.md)入手。获准修改时进入[调声协调](.agents/skills/sv-vocal-tuning/SKILL.md)。已有作品先[核对版本和定稿](.agents/skills/sv2-production/references/record.md#写前检查与返工)，不必把每一首旧歌都改成制作单。

文档里的命令都从本目录运行。`python -m tools.名字` 先找这里的 `tools/`，没有的（如 `tools.host`、`tools.probe`）自动取顶层 `tools/` 的。

## 音乐杂谈研究

只分析上传的录音、不查外部资料时，使用 [sv2-music-research](.agents/skills/sv2-music-research/SKILL.md)。例如：`$sv2-music-research 比较两次副歌，给我能回放验证的配器变化、情绪转折和视频选题。` 不需要 SV2 工程；实际听辨、文件测量、乐理推断与个人感受分开标记。

## 虚拟人声制作（可选）

逐句演唱、制作索引和唱法设计共用[演唱核验规则](tools/performance.py)。`lock_key` 只表示技术复核依据；新返工和交接须使用人声确认后的 `approved_key`。旧返工与混音交接可用 `--history` 只读回放，见[各阶段的批准关系](docs/studio.md#分清谁批准了什么)。

要比较整段唱法、选 Take 或续做定稿时，见 [sv2-production](.agents/skills/sv2-production/SKILL.md) 和[制作记录](.agents/skills/sv2-production/references/record.md)。普通调声仍从 [sv-vocal-tuning](.agents/skills/sv-vocal-tuning/SKILL.md) 进入，无需迁移旧歌。离线查看一份未录音的虚构方案：

```powershell
python -B -X utf8 .agents/skills/sv-vocal-tuning/scripts/review.py --production tools/examples/production/production.json
```

制作索引放在 `output/歌名/production.json`。选段后要核实整合版，定稿需用户明确认可。`--check-edit` 单独使用只核轮次。编辑前先核用户授权与宿主未保存状态，再运行 `review.py --production --check-edit INDEX --target 当前已保存工程绝对路径`。试唱加 `--take ID`。返工从保留的定稿另存，工作副本与局部范围见[写前检查与返工](.agents/skills/sv2-production/references/record.md#写前检查与返工)。

从立项、声部编配、盲听到粗混、返修与交付，见[工作室流程与命令](docs/studio.md)、[虚构制作单](tools/examples/production/PRODUCTION.md)、[人声编配](.agents/skills/sv2-vocal-arrangement/SKILL.md)与[混音交接](.agents/skills/sv2-mix-prep/SKILL.md)。查看示例，不开宿主：

```powershell
python -B -X utf8 .agents/skills/sv-vocal-tuning/scripts/review.py --studio tools/examples/production/studio.json --sheet
```

## 按乐句核对导出

逐轨测量改动前后两次导出的电平与差异，以及声部起音偏移，可加一份基线重复导出作对照。只输出数值。已有渲染和音素表时，测量与出图都可以离线完成。

```powershell
python -X utf8 -m tools.phrase_capture groups.json phones.json
python -X utf8 -m tools.phrase_review job.json
python -X utf8 -m tools.phrase_review job.json --plot "主唱·副歌" 乐句.png
```

第一行只在需要新音素表时连接宿主。后两行可任选其一。输入格式、输出字段与声部配对示例见[乐句测量](docs/phrase-review.md)。

## 目录结构

Python 工具按用途分层。读 JSON、处理工程秒或配对音素时直接导入下表的共享模块，不经 `phrase_review`。制作与后期共同读取编配计划，由 `studio` 汇总两边的结果。用 `python -B -X utf8 -m unittest tools.tests.test_dependencies tools.tests.test_shared_api` 离线检查依赖方向和旧导入路径，不需要宿主或音频环境。

| 路径 | 内容 |
|---|---|
| `.agents/skills/`、`.codex/`、`.pi/extensions/` | 调音技能，Codex 配置与调音提示词，Pi 的听音频和手绘曲线扩展 |
| [tools/score.py](tools/score.py) | 从采集快照列出拍位、和弦内外音、乐句与再现，见 [docs/score-analysis.md](docs/score-analysis.md) |
| [tools/phrasing.py](tools/phrasing.py) | 列出连唱过长的段、换气音、会被宿主丢掉的重叠音和会被切断的句尾，见[说明](docs/score-analysis.md#phrasing断句与换气) |
| [tools/harmony.py](tools/harmony.py) | 对照主唱列出和声的音程、冲突、漏音、读音和收音，见[说明](docs/score-analysis.md#harmony和声与主唱的关系) |
| [tools/phrase_capture.py](tools/phrase_capture.py)、[tools/phrase_review.py](tools/phrase_review.py) | 音素采集、分轨差异测量与乐句图 |
| [tools/json_records.py](../tools/json_records.py)、[tools/production_files.py](tools/production_files.py) | JSON 重复字段检查和版本摘要；制作目录边界、单轮文件读取与材料摘要 |
| [tools/phrase_captions.py](tools/phrase_captions.py)、[tools/phrase_audio.py](tools/phrase_audio.py) | 谱面与音素按原索引配对；48 kHz 采样定位与分轨测量 |
| [tools/studio_plan.py](tools/studio_plan.py)、[tools/production.py](tools/production.py)、[tools/studio_post.py](tools/studio_post.py) | 分别核对编配计划、制作轮次和后期交接；[工作室入口](tools/studio.py)输出制作单 |
| [tools/host.py](../tools/host.py)、[tools/session.py](tools/session.py) | 可跨步骤复用的专用宿主，以及带日志和核对的工程操作 |
| [tools/project.py](tools/project.py)、[tools/lua/](tools/lua) | 建谱、采集，以及供 `sv_eval` 使用的编辑脚本，示例分唱表在 [tools/examples/](tools/examples) |
| [tools/capture.py](tools/capture.py)、[tools/project_clock.py](tools/project_clock.py) | 谱面、音素与音高共用的[源音符、可见区间与工程时钟](docs/score-analysis.md#采集坐标与工程时钟)，不改采集文件 |
| [tools/arrange.py](tools/arrange.py)、[tools/cover_prep.py](tools/cover_prep.py)、[tools/slice_ust.py](tools/slice_ust.py) | 生成分唱表、整理翻唱素材、切分 UST |
| [tools/kana.py](tools/kana.py)、[tools/boundary.py](tools/boundary.py)、[tools/pitch.py](tools/pitch.py)、[tools/blind_pack.py](tools/blind_pack.py) | 读音核对、字头时间、音高测量、盲听打包 |
| [tools/audio/](tools/audio) | 交付前核对，逐帧响度、亮度和 CREPE 音高，干声、总混、伴奏和参考录音的测量，声库对参数的反应，从录音取和弦与音符草稿（[说明](docs/audio-analysis.md)），需要 `.venv`（依赖见 [requirements.txt](requirements.txt)） |
| `output/`、`reference/` | 歌曲工程与参考素材，不入库，需自行备份 |
| `.venv/`、`models/`、`.cache/` | 音频分析环境、模型权重（[来源](docs/audio-analysis.md#模型权重)）和可随时删除的音高缓存，不入库 |

## 检查

离线检查在仓库根目录运行 `python -B -E -S -X utf8 -m tools.check_offline`，会连同本目录一起查。音频与 Lua 环境在本目录另跑：

```powershell
.venv/Scripts/python.exe -B -X utf8 -m unittest discover -s tools/tests -t .
lua tools/tests/test_perform.lua
```

模型成本实测见[音频窗口与复测](docs/audio-analysis.md#音频窗口与复测)。
