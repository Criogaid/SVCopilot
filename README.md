# SV2 · Synthesizer V Studio 2 宿主 MCP 服务

在 Synthesizer V Studio 2 Pro 进程内提供本机 Streamable HTTP MCP 服务（`http://127.0.0.1:28765/mcp`），让 AI 直接通过 `sv_eval` 执行官方 `SV.*` Lua 脚本操控工程。

要从一首歌开始，先看[项目工作方式](.codex/tuning.md)。听感问题可从[演唱设计](.agents/skills/sv2-tune/SKILL.md)和[一段挽留与回答](.agents/skills/sv2-tune/references/handoff.md)入手。获准修改时进入[调声协调](.agents/skills/sv-vocal-tuning/SKILL.md)。已有作品先[核对版本和定稿](.agents/skills/sv2-production/references/record.md#写前检查与返工)，不必把每一首旧歌都改成制作单。

## 暴露的工具

| 工具 | 说明 |
|---|---|
| `sv_host_info` | 只读，返回宿主进程 PID、UI 线程 ID、路径、版本、基址、窗口状态和工程文件名、未保存标记 |
| `sv_project_overview` | 只读，返回当前工程文件名、各轨道名称、显示顺序、分组数、音符数及音频轨的实际路径和文件是否存在 |
| `sv_eval` | 在宿主 UI 线程执行官方 `SV.*` Lua 脚本，返回值自动编码为 JSON。脚本提供调声和常规轨道混音。人声与伴奏均可读写增益、声像、静音和独奏。空间音效、均衡器与压缩永久禁用。播放控制、视图导航、对话框和剪贴板继续隐藏。可用 `file`（绝对路径的 UTF-8 `.lua` 文件）代替 `source`，可选的 `args` 对象在脚本里是 `SVMCP.args`，同一份脚本换参数即可复用。调用了不存在或被隐藏的方法时，报错附上名字相近的可用方法。脚本内另有 `SVMCP` 辅助函数：JSON 文件读写、按名字找轨道/组、读写声线继承、按工程零点对齐的计算音高采样 `pitchFrames`、时间换算（见 `docs/sv-lua-api.md`） |
| `sv_list_singers` | 只读，列出本机已安装的歌手声库（含每个声库支持的声线模式名 `vocalModes`）以及当前工程各轨道绑定的声库。`catalog` 为 `ready` 表示列表可读且至少有一个声库就绪：宿主刚启动的几秒内可能是 `scanning`/`busy`/`empty`，此时重试；`notReady` 为因数据库未就绪而暂未列出的声库数，大于 0 时要找的歌手可能稍后才出现 |
| `sv_set_singer` | 切换指定轨道或分组的歌手声库（1-based，支持撤销与 `languageOverride`） |
| `sv_phoneme_timing` | 只读，单组或按 `groups` 批量读取 1–256 个组引用（合计最多 1,048,576 个音符），按请求顺序返回每个音符的音素在合成后的实际起止时间（秒，工程时间轴；即钢琴窗音素时长视图显示的边界，Lua 只给音素名不给时间）。还没算完的音符 `phonemes` 为 `null`，`pending` 计数；等到 `computed` 为 true、`pending` 为 0 再用，改动后重读。可带 `range: [起, 止]`（工程秒）只取这段里出声的音符，并附组内序号 `index` 和整组音符数 `noteCount` |
| `sv_synth_changes` | 只读，不用导出就能知道编辑后宿主里的合成音频变没变、变在哪。改之前 `mark` 记下各组现有音频，改之后 `compare` 列出变化的组和时间段（工程秒），附电平、频段变化和每 0.1 秒频谱差的最大值；`over3Db` 是差 3 dB 以上的位置，只提示待查的时窗。另对照同版重合成、具体改动及邻字，不能从门限直接判断原因。两者都先等合成完成。不含混音台的音量、声像、静音；换工程后要重新 `mark` |
| `sv_vocal_mode_inheritance` | 读取或设置分组是否继承轨道声线模式（`vocalModeInherited`，Lua 无法读写；支持撤销）。`sv_eval` 脚本内可直接调用 `SVMCP.setVocalModeInherited(ref, inherited)`，并入脚本的撤销记录；`SVMCP.getVocalModeInherited(ref)` 读取 |
| `sv_save_project` | 用宿主自己的“保存”保存当前工程（Lua 无法保存）。不带 `path` 存回当前文件；带绝对 `.svp` 路径则另存并切换到新文件，覆盖其他已有文件需 `overwrite=true`。跨目录另存时重算相对音频路径，仍引用原素材，不复制音频。临时更改声道数导出时请先等 `sv_render` 返回 `idle` |
| `sv_open_project` | 用宿主自己的“打开最近文件”打开另一个 `.svp` 工程替换当前工程（Lua 无法打开工程）。打开前先等宿主把当前工程合成完（最多 180 秒，超时报错）：合成中途换工程，改过的组可能在新工程的导出里留着旧音频。当前工程有未保存修改时拒绝，除非 `discardChanges=true`；宿主询问“短暂停顿间隙或重叠音符过多，是否清理”时由 `noteCleanup` 代答：默认 `keep`（不动，等同“我会手动处理”），`clean` 交给宿主自动清理（工程随后算未保存），`ask` 照旧弹框（用户自己在宿主里打开的工程也一律按 `keep` 载入，不再弹框）；其他询问（如 SV1 格式转换）最多等 60 秒由用户在宿主窗口作答，宿主另有窗口未关时拒绝调用；SV1 转换丢掉的轨道声线设置以 `lostTrackVoices` 返回 |
| `sv_render` | 用宿主 Render 面板的“导出到文件”按工程里存的渲染设置（导出目录、文件名、格式、导出哪些轨或混音）导出音频（Lua 无法渲染）。`start` 立即返回将写出的文件，已有同名文件时须 `overwrite=true`；`start` 可用 `mixdown`、`tracks` 指定本次导出的混音和分轨，用 `channels`（1 或 2）、`sampleRate`（44100、48000、96000）、`bitDepth`（16、24、32）临时指定格式。临时声道数生效时 `sv_save_project` 会拒绝保存，手动保存也请等到导出结束；`status` 返回进度和待合成任务数 `synthesisJobs`，`waitSynthesis` 单独等待合成任务连续 500 毫秒为零，无需导出，`wait` 等到导出结束，`start` 带 `wait=true` 则一次调用导出完并在结果里附上 `status`，两者最多等 `timeoutSeconds` 秒（1–300，默认 300），到时返回当时的状态；等待期间仍可查 `status` 或用 `abort` 中止。`start` 可带 `destination`（已存在的绝对目录）与 `filename`（不含目录和扩展名），先改写工程的导出目录与文件名（与在面板里填写相同，随工程保存）；工程没设导出目录且未传 `destination` 时报错。`start` 可带 `range: [起, 止]`（秒，工程时间轴）只导出这一段，裁到内容结尾，比整首快得多，适合局部 A/B |
| `sv_add_audio_track` | 用宿主自己的“导入音频”把音频文件（如伴奏）加为末尾的新音频轨，一步撤销（Lua 无法新建音频轨）。MP3、M4A、AAC、WMA 会先静默转成旁边的 WAV，位置才准。音频从工程开头开始，之后用 `sv_eval` 移动主引用的 `setTimeOffset` |
| `sv_extract_notes` | 用宿主自己的 Voice-to-MIDI（编辑 > 从音频提取音符）把一条音频轨里的歌声转成音符（Lua 无法调用）。参数对应宿主“Voice-to-MIDI Conversion”对话框：`language`（auto/japanese/english/mandarin）、`sensitivity`（音符检测灵敏度 0–100，默认 80）、`roundPitch`、`lyrics`；“把音高转移到音符上”和多线程沿用对话框上次保存的设置。宿主转换期间窗口忙（4.5 分钟的人声约 45 秒），完成后在末尾新增一条轨，组名取自音频文件名。宿主放置音符时忽略音频轨的时间偏移，工具会把新组按该偏移后移（另一步撤销）。输入用干净的分离人声；《无限灰》实测音高半音内命中 64%（另有 8% 差八度），节奏跟随演唱而非网格，适合作参考 |

## 构建与接入

准备 Windows、x64 MinGW GCC 和 Python 3。

1. 构建 `server/dwmapi.dll` 并跑离线协议测试：

   ```powershell
   cmd /c "cd server && build.bat"
   python -X utf8 server/tests/test_mcp.py
   ```

2. 关闭现有 SynthV 后，将 `server/dwmapi.dll` 复制到 `synthv-studio.exe` 同目录，再启动 Synthesizer V Studio 2 Pro。
3. 让 AI 客户端以 stdio 方式运行代理 `uv run --script <仓库>/tools/sv_mcp_proxy.py`（Claude Code 的 `.mcp.json` 和 Antigravity 的 `.agents/plugins/sv2/` 已配好）。代理在宿主关闭时仍列出工具，宿主启动或重启后无需重连，长调用也不受 HTTP 5 分钟空闲超时影响。也可以直接配置 Streamable HTTP 地址：

   ```text
   http://127.0.0.1:28765/mcp
   ```

   本机可同时运行多个 SV2：每个监听 28765 起的空闲端口。首次只有一个宿主时代理自动连接；有多个或所选宿主退出、重启后，先用 `sv_instances` 列出，再用 `sv_select_instance` 明确选定。即使只剩一个也不会自动切换。专用宿主请保留 `PIDFILE` 和 `PIDFILE.json`，见[多宿主与迁移](docs/mcp-tools.md#多个宿主)。宿主只能正常退出，强关会丢失在线授权、需要重新登录。

   接入方式、工具注解与各工具的完整说明见 [docs/mcp-tools.md](docs/mcp-tools.md)。

   使用批量预览脚本时，先确认宿主已加载本次构建的 DLL。`sv_eval` 现在提供 [`SVMCP.undoState`](docs/sv-lua-api.md#execution-contract)；旧 DLL 仍可预览，但不能用新版脚本应用。升级后重新预览，不沿用之前的 `expected`。

## 分层验收

在仓库根目录按需要运行。第一层不要求安装 SV2、第三方 Python 包或模型。跳过的项目单列，不算通过。

| 范围 | 命令和前提 |
|---|---|
| 离线回归 | `python -B -E -S -X utf8 -m tools.check_offline`。核对 MCP 表与快照、文档工具名、技能入口及本地链接，再运行含依赖图的标准库测试。失败时返回非零。解析器只覆盖当前 C 工具表约定，不代替编译后的检查。 |
| Windows 假宿主 | 先运行上面的 `build.bat`，再给离线入口加 `--mcp`，核对编译后的协议、快照和拒绝路径。不安装 DLL。 |
| 可选音频与 Lua 环境 | `.venv/Scripts/python.exe -B -X utf8 -m unittest discover -s tools/tests`；四个批量脚本另跑 `lua tools/tests/test_perform.lua`。模型成本实测见[音频窗口与复测](docs/audio-analysis.md#音频窗口与复测)。 |
| 实机 | 见[专用宿主验收](server/README.md#实机检查与文档)。另用 `python -B -X utf8 -m tools.tests.live_binding --live` 检查同一代理在原目标退出后的拒绝与显式重选。后者要求已安装 DLL 且无已有登记，依次启停两个专用空白实例，不会接管用户宿主。 |

## 宿主试验与窗口核对

从仓库根目录运行，均使用 Python 标准库。

- 试验未知的参数写法时运行 `python -X utf8 -m tools.probe tools/tests/probe_smoke.lua`，将示例路径换成要试的 Lua 文件。程序另起一个宿主（可与正在调音的宿主并存），只在这个空白工程内执行一次，然后让它正常退出。它隔离的是宿主进程，Lua 仍有本机文件权限，只运行可信脚本。
- 宿主已在运行时，用 `python -X utf8 -m tools.host_window 状态.png` 保存窗口截图，文件名必须未占用；有多个宿主时加 `--pid`。`inspect_windows` 表示主窗口被禁用或还有其他带标题的窗口。`inspect_image` 仍需查看截图，自动恢复等对话框可能画在主窗口内。工具不会点击、切换或回答弹窗。截图只在本地保存。
- 运行离线检查用 `python -X utf8 -m unittest discover -s tools/tests`。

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

仓库变更用 [OpenSpec](openspec/config.yaml) 管理，和每首歌的制作进度分开。未安装 CLI 时可临时用 `npx.cmd --yes --package=@fission-ai/openspec@2.4.2 -- openspec list`；将 `list` 换成 `validate --all --strict` 可验证规格。SV2 运行与上述 Python 检查均不依赖 OpenSpec。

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
| [server/](server/README.md) | 进程内 MCP 服务（C / Lua）与离线、实机测试 |
| [tools/host_session.py](tools/host_session.py) | 专用测试宿主启停与 `dwmapi.dll` 安装脚本 |
| [tools/probe.py](tools/probe.py)、[tools/host_window.py](tools/host_window.py) | 独立宿主试验与只读窗口截图 |
| [tools/score.py](tools/score.py) | 从采集快照列出拍位、和弦内外音、乐句与再现，见 [docs/score-analysis.md](docs/score-analysis.md) |
| [tools/phrasing.py](tools/phrasing.py) | 列出连唱过长的段、换气音、会被宿主丢掉的重叠音和会被切断的句尾，见[说明](docs/score-analysis.md#phrasing断句与换气) |
| [tools/harmony.py](tools/harmony.py) | 对照主唱列出和声的音程、冲突、漏音、读音和收音，见[说明](docs/score-analysis.md#harmony和声与主唱的关系) |
| [tools/phrase_capture.py](tools/phrase_capture.py)、[tools/phrase_review.py](tools/phrase_review.py) | 音素采集、分轨差异测量与乐句图 |
| [tools/json_records.py](tools/json_records.py)、[tools/production_files.py](tools/production_files.py) | JSON 重复字段检查和版本摘要；制作目录边界、单轮文件读取与材料摘要 |
| [tools/phrase_captions.py](tools/phrase_captions.py)、[tools/phrase_audio.py](tools/phrase_audio.py) | 谱面与音素按原索引配对；48 kHz 采样定位与分轨测量 |
| [tools/studio_plan.py](tools/studio_plan.py)、[tools/production.py](tools/production.py)、[tools/studio_post.py](tools/studio_post.py) | 分别核对编配计划、制作轮次和后期交接；[工作室入口](tools/studio.py)输出制作单 |
| [tools/reverify_host.py](tools/reverify_host.py) | 按[原生所有权表](server/README.md#原生所有权与依赖方向)核对升级锚点，显式 `--write` 才更新定义、构建与验收 |
| [docs/sv-lua-api.md](docs/sv-lua-api.md) | 面向 `sv_eval` 的官方 `SV.*` Lua API 与坐标系速查 |
| [tools/host.py](tools/host.py)、[tools/session.py](tools/session.py) | 可跨步骤复用的专用宿主，以及带日志和核对的工程操作 |
| [tools/project.py](tools/project.py)、[tools/lua/](tools/lua) | 建谱、采集，以及供 `sv_eval` 使用的编辑脚本，示例分唱表在 [tools/examples/](tools/examples) |
| [tools/capture.py](tools/capture.py)、[tools/project_clock.py](tools/project_clock.py) | 谱面、音素与音高共用的[源音符、可见区间与工程时钟](docs/score-analysis.md#采集坐标与工程时钟)，不改采集文件 |
| [tools/arrange.py](tools/arrange.py)、[tools/cover_prep.py](tools/cover_prep.py)、[tools/slice_ust.py](tools/slice_ust.py) | 生成分唱表、整理翻唱素材、切分 UST |
| [tools/kana.py](tools/kana.py)、[tools/boundary.py](tools/boundary.py)、[tools/pitch.py](tools/pitch.py)、[tools/blind_pack.py](tools/blind_pack.py) | 读音核对、字头时间、音高测量、盲听打包 |
| [tools/audio/](tools/audio) | 交付前核对，逐帧响度、亮度和 CREPE 音高，干声、总混、伴奏和参考录音的测量，声库对参数的反应，从录音取和弦与音符草稿（[说明](docs/audio-analysis.md)），需要根目录 `.venv`（依赖见 [requirements.txt](requirements.txt)） |
| [COMPLIANCE.md](COMPLIANCE.md) | 互操作与合规说明 |

历史版本归档分支：
- `archive/full-client`：移除 `client/` 前的完整 TypeScript 调声客户端
- `archive/sv2-native-pre-product`：早期独立原生 SDK 与研究工作区
