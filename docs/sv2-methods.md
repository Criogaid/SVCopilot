# 从日语歌的任务选 SV2 技能

常用路线是 **对齐录音 → 核对日语落字 → 分唱试音 → 建工程 → 逐句调教 → 导出复听**。已有工程从需要的那一步开始。技能文件在 [`.agents/skills`](../.agents/skills)，每份开头写了触发条件，正文给出输入、操作和验收。脚本只用 Python 标准库或宿主内的同步 Lua。

## 按问题找入口

| 想做什么 | 先用哪一份 | 可以交付什么 |
|---|---|---|
| UST 和伴奏一开始就错位，第二次サビ又对不上 | [素材与制谱](../.agents/skills/sv2-cover-prep/SKILL.md) | `cover_prep.py` 读谱和拍点，`slice_ust.py` 按源事件切句。另有 LRC、音频转谱和重复段核对方法 |
| 「きょうは きっと はれ」有几拍，助词落在哪里 | [作词、填词与核词](../.agents/skills/sv2-lyrics/SKILL.md) | `kana.py` 得到 8 个音拍，可核读法和每个音拍所属音符。汉字、当て字和外语要按实际版本确认 |
| 星尘承担主线，AVER 在句尾接话，低音要怎样分 | [人声编排](../.agents/skills/sv2-vocal-arrangement/SKILL.md) | `arrange.py` 按句安排主线、接唱、复述、齐唱和调内三度，单列需要复听的和弦冲突 |
| 想把分唱表变成工程，或者采集已有工程 | [建谱与采集](../.agents/skills/sv2-project-build/SKILL.md) | `project.py build` 建轨、绑库、导入已对齐的伴奏、保存并重开。`capture` 采非主组、逐音属性、计算音高和音素时间 |
| 要交付一版完整调音 | [演唱调教](../.agents/skills/sv2-vocal-tuning/SKILL.md) | 先按句定意图，再选一类改动，有基线、候选、分轨和重开记录。《限りなく灰色へ》的专用约定另存于该技能内 |
| 批量改词、改音或从丢失响应中恢复 | [工程编辑](../.agents/skills/sv2-project-edit/SKILL.md) | `notes.lua` 先给整批预览，核对引用、邻音和旧值后再开一步撤销。涉及共享组或被裁掉的音符会停下 |
| 「きっ」像断气，换人时下一个字被吃掉 | [发音和气口](../.agents/skills/sv2-phoneme-edit/SKILL.md) | `boundary.py` 查邻音和槽位，`notes.lua` 定点改读法、边界或强度。普通话介音单独处理 |
| 尾音颤得快、滑音过冲，或想换一遍演唱 | [音高与 Retake](../.agents/skills/sv2-pitch-editing/SKILL.md) | `pitch.py` 比较同谱帧、估计持续元音颤速、量换音和过冲，附局部编辑与取舍步骤 |
| 希望副歌更有力度，尾音退给下一句 | [声线与自动化](../.agents/skills/sv2-expression/SKILL.md) | `expression.lua` 切换声线模式、调组级参数、在指定窗口增改线性曲线、按变速图测高于阈值的秒数 |
| 需要分轨、交付文件核验或等响盲听包 | [渲染与技术验收](../.agents/skills/sv2-render-review/SKILL.md) | 同窗导出、[保护轨核验](phrase-review.md)和 `blind_pack.py`。保留原电平，答案与随机编号的试听副本分开 |
| 只想听两版哪一句好、问题在哪里 | [只读听审](../.agents/skills/sv2-phrase-critique/SKILL.md) | 现有录音的逐句听辨、证据和下一项对照。未听到音频时只报测量和待听项 |
| 给另一编辑器准备固化 AI 音高的副本 | [音高转档](../.agents/skills/sv2-pitch-bake/SKILL.md) | `bake.lua` 按显式选择取样，核对副本路径后写入并逐点回读。保留原工程，转档副本不用于 SynthV 成品试听 |
| 写一段 Bメロ 的旋律、和弦、低音和鼓 | [作曲编曲](../.agents/skills/sv2-composition/SKILL.md) | 逐段小节表、声部进入与留白、八小节示例。固定伴奏的翻唱只处理允许变动的部分 |
| 宿主升级后版本检查失败 | [宿主升级](../.agents/skills/sv2-host-upgrade/SKILL.md) | 按本机版本重新核实原生接口，另做构建和专用宿主验收 |

## 跑一次双人日语示例

从仓库根目录运行。使用 Python 3.12 或更新版本，先准备空的 `output/demo` 目录。前两条可离线运行。建谱和采集需要已安装本项目服务的 SV2、MEDIUM5·Stardust 和 AVER AI 2，每次打开自己的专用宿主。已有宿主时保留它，等空闲再运行。所有输出都用新路径。

```sh
python -X utf8 .agents/skills/sv2-lyrics/scripts/kana.py --text "きょうは きっと はれ"
python -X utf8 .agents/skills/sv2-vocal-arrangement/scripts/arrange.py .agents/skills/sv2-vocal-arrangement/references/example.json output/demo/plan.json
python -X utf8 .agents/skills/sv2-project-build/scripts/project.py build output/demo/plan.json output/demo/song.svp
python -X utf8 .agents/skills/sv2-project-build/scripts/project.py capture output/demo/song.svp output/demo/groups.json --phones output/demo/phones.json
python -X utf8 .agents/skills/sv2-phoneme-edit/scripts/boundary.py output/demo/groups.json output/demo/phones.json --track Lead --group Call --note 1
```

示例有两轨、四组、六个音符。听「きっと」时分开看 /ky/ 起音、/i/、促音闭塞和 /t/。在本机两库试唱中，首音放第 0 拍时，/ky/ 分别早于零点 95 和 125 毫秒，移到第 1 拍后两轨在拍前都有声音。所以例谱留出一拍。实际歌曲以伴奏和版本为准，不自动平移。

工程秒以宿主的速度图为准。谱面起点、合成音素边界和波形中听见的起音分别记录。若问题只出现在混音里，先比较主唱、主唱加伴奏、主唱加配唱，再决定是否改发音。

## 两份资料的使用范围

`SV2-Tuning-Knowledge` 的 `recipes.json` 里有 41 个方法编号。按下表到相应技能及其参考页搜索编号，可找到适用条件、核对步骤和不能下结论的情况。社区包 `SV2-Community-Study-Pack` 的 14 个脚本按同一任务归类，链接固定到资料包记录的版本。只需本仓库就能运行上面的示例。

| 落点 | 方法数 | 社区原例与本地处理 |
|---|---:|---|
| 素材与制谱 | 11 | [fine_tune_bpm.lua](https://github.com/RigoLigoRLC/rigo-synthv-scripts/blob/744823f85117bfa521ad621ae643f7456147046c/fine_tune_bpm.lua)、[loadPitch.lua](https://github.com/hataori-p/real-voice/blob/172259ada2ff1e124b95223cd8170ebac0310b91/loadPitch.lua)。校时、重复段、转谱和保留原演绎，先定谱面再判演唱差 |
| 声部编排 | 5 | [HarmonyPanel.lua](https://github.com/avilesjf/synthv-scripts/blob/main/panels/HarmonyPanel.lua)。本地按音阶和局部和弦生成候选，按声库试唱决定八度 |
| 发音和气口 | 11 | [SetConsonantPhonemeDuration.js](https://github.com/suzumooof/synthv-suzu-scripts/blob/a988863efc04e99498c23ba0d4fec257734684f8/dist/editNote/SetConsonantPhonemeDuration.js)、[MandarinTweaks.js](https://github.com/DannyuNDos/SynthV2-Mandarin-Tweaks/blob/d13fb11bba56b51abe992bfc329a451347c9f3f21a59528b224d4da0ba0fc322/MandarinTweaks.js)。前者在 SV2 改用逐槽属性，后者只借助明确选音、切换音标和拆介音解决局部问题。[来源与许可](../.agents/skills/sv2-phoneme-edit/references/sources.md) |
| 音高与 Retake | 6 | [ManualPitch.lua](https://github.com/Turbo49/SVScripts/blob/bb7393ace45a94ef5d4d1efd57fd2dd9b99c907f/ManualPitch.lua)、[auto-tuned.lua](https://github.com/Kagakuri/SynthesizerV_scripts/blob/57fa7cba71ef50055792d4540e3a46ae9b157115/scripts/auto-tuned.lua)、[Dynamics_VibratoForTheCommonMan.lua](https://github.com/aike/SynthesizerV_ArticulationScripts/blob/20022b5de58a5c2f2f4f7f22fa66f44f3e2af17e/Dynamics_VibratoForTheCommonMan.lua)、[Transition_OverShoot.lua](https://github.com/aike/SynthesizerV_ArticulationScripts/blob/20022b5de58a5c2f2f4f7f22fa66f44f3e2af17e/Transition_OverShoot.lua)。分开检查音高、响度和谱面改动，先量过渡，避免整段清空 |
| 声线与曲线 | 3 | [ManualGrowl.lua](https://github.com/Turbo49/SVScripts/blob/bb7393ace45a94ef5d4d1efd57fd2dd9b99c907f/ManualGrowl.lua)、[copy_notes_and_parameters.lua](https://github.com/RigoLigoRLC/rigo-synthv-scripts/blob/744823f85117bfa521ad621ae643f7456147046c/copy_notes_and_parameters.lua)、[parameter-control.lua](https://github.com/0x1f320/synth-v-scripts/releases/tag/v1.1.0)、[vm_curve_arithmetic_transfer.lua](https://github.com/UtaUtaUtau/uta-resources/blob/cf3311cdd493899463982b33697e6a0fb7af8852/synthv/vm_curve_arithmetic_transfer.lua)。粗糙感、跨组复制和参数运算按任务核对，脚本写指定局部窗口 |
| 渲染与对照 | 5 | 版本选择、单变量检查、起点上下文、干声辨识与混音遮蔽、盲听。复用宿主导出和本地乐句核验 |
| 转档专用 | — | [BakeAIPitch.js](https://github.com/chichiRetro/svp2cevio/blob/eea831743292c344cbaa3202234caa44d144f5d7/scripts/BakeAIPitch.js)。已按本机同步 Lua 重写，生成独立转档层。[来源与许可](../.agents/skills/sv2-pitch-bake/references/sources.md) |

三份 `.mjs` 是离线分析程序。叠唱分工、普通话发音证据和重唱对照分别归入声部编排、发音、渲染。原作者的面板、整套自动改写规则和后台回调不在宿主脚本里运行。社区脚本中，和声面板为 CC0，普通话面板为 GPL-3.0，其余许可按原仓库 MIT 声明查阅。这里的脚本和示例针对本项目单独编写，未打包第三方技能库、工程、录音或私人会话。

## SynthVCopilot 与本地做法

- [SKILLS](https://github.com/SynthVCopilot/SKILLS/tree/dd605d35c76f6099be0adbd1cdfd2e7f8cead7a0) 的六个主题分别落到工程编辑与建谱、演唱调教与专项技能、只读听审、作词、作曲编曲、宿主升级。调教用本地 SVR3 实测约束，日语例句优先。上游有 [Commons Clause 和额外条款](https://github.com/SynthVCopilot/SKILLS/blob/dd605d35c76f6099be0adbd1cdfd2e7f8cead7a0/LICENSE-ADDITIONAL.md)。本文及本地技能由 AI 协助编写。
- [synthv-agent-bridge](https://github.com/SynthVCopilot/synthv-agent-bridge/tree/ab6bdc76d3b85ed02497300683f7c2f8c79759b4) 与 [SV1_Harmony_API](https://github.com/SynthVCopilot/SV1_Harmony_API/tree/329d163ca9e63447bb4d1a3ce08bb7eb232b98df) 提供上下文、预检、最小变更与恢复的参考。本地用组 UUID、引用、相邻值和整批预览，超时先回读，修改只走宿主。
- [synthv-toolbox](https://github.com/SynthVCopilot/synthv-toolbox/tree/b2f3b5d6ae85c60574e8276f4f2d2c1b22597927) 的分阶段翻唱准备、短窗对照落在素材、建谱与渲染。[pi-agent](https://github.com/SynthVCopilot/pi-agent/tree/ddc7e4fe0542af2e739b2e5cb3f71d48b1c722bb) 的同窗比较、歌词定位和音频特征判断落在音高、渲染与听审。[组织主页](https://github.com/SynthVCopilot/.github/tree/1224011b41246acc48c720782e3050d68187a637) 用于查找项目。
- 《ザムザ》的素材清点、对齐、分唱、建轨和声部平衡已拆进各任务。《限りなく灰色へ》的采集、核词、逐音比较、冻结项检查和盲包按同样原则整理。[该曲回合](../.agents/skills/sv2-vocal-tuning/references/kagiri.md)仍使用专属台账。其他曲目不依赖 `output/` 里的老脚本、固定速度、声部分配或音量阈值。

## 核验

运行 `python -X utf8 -m unittest discover -s tools/tests` 检查离线流程。在没有其他宿主且两库可用时，运行 `python -X utf8 -u tools/tests/live_skills.py` 检查撤销前的整批预检、日语发音槽、两套时间、可选普通话分支、声线模式、自动化和音高副本。实机测试用临时工程。音色是否动人、哪一版咬字更好，要用真实音频听辨。
