# Synthesizer V Studio 2 原生 MCP 业务功能与工具全景规范 (MCP Business Specification)

本文档面向 **Synthesizer V Studio 2 宿主内嵌原生 In-Process MCP Server**，详细定义 AI 助手所需的全部核心业务工具（MCP Tools）、资源（Resources）与底层逆向映射。

特别针对用户提出的关键无阻碍场景：**“选中音轨 → 查看有哪些可用歌手 → 切换指定歌手”**，给出底层实现机制与标准输入输出定义。

---

## 一、核心业务场景详解：选轨、查歌手、换歌手

官方 Lua 脚本沙箱在这些场景上存在重大缺失（无切轨文档、无歌手列表 API、无切歌手 API）。通过外挂与底层逆向，已完整打通这三大核心业务闭环：

### 1. `sv_select_track`（选中/切换目标音轨）
* **功能描述**: 将 Synthesizer V Studio 2 界面上的当前活动轨道切换为指定的音轨，并在主编排器中同步高亮选区。
* **底层 C++ 映射**: `MainEditorView:setCurrentTrack`（C 入口 **`0x140b964f0`**，vtable `0x14159BB60` slot 2 `0x140b91a80`）。
* **输入参数**:
  ```json
  {
    "trackIndex": {
      "type": "integer",
      "description": "目标音轨索引 (0-based)"
    }
  }
  ```
* **执行流程**:
  1. 宿主根据 `trackIndex` 读取 `project->getTrack(index)`；
  2. 调用原生入口 `0x140b964f0`（底层执行 `Project::setCurrentTrack`）；
  3. UI 界面上的轨道瞬间完成切换，主编排器时间轴聚焦到该轨。

---

### 2. `sv_list_available_singers`（查询当前系统可用歌手列表）
* **功能描述**: 扫描并返回当前计算机上安装与可用的全部 Synthesizer V 商业/免费声库（Singers）清单，包含歌手名称、出品方、支持语种、推荐音域与音乐风格。
* **数据来源**: 自动读取并聚合 `%APPDATA%\Dreamtonics\Synthesizer V Studio 2\databases\meta\*.json` 缓存目录（已实测扫描出 **100 款声库**，参见 `tools/list_installed_singers.py`）。
* **输入参数**: 无。
* **返回数据示例**:
  ```json
  [
    {
      "name": "SOLARIA",
      "vendor": "Eclipsed Sounds",
      "languages": ["english"],
      "pitchRange": "F3 - D5",
      "genres": ["Pop", "Rock"]
    },
    {
      "name": "An Xiao 2",
      "vendor": "Dreamtonics Co., Ltd.",
      "languages": ["mandarin"],
      "pitchRange": "C#3 - D#4",
      "genres": ["Pop", "Ballad"]
    },
    {
      "name": "ANDI Vesper",
      "vendor": "AUDIOLOGIE",
      "languages": ["english", "japanese"],
      "pitchRange": "A2 - A4",
      "genres": ["R&B", "Soul"]
    }
  ]
  ```

---

### 3. `sv_set_track_singer`（为指定音轨切换/指派歌手）
* **功能描述**: 为指定音轨更换歌手（声库），自动匹配声库主语种与音素表，并触发宿主加载声学神经网络模型。
* **底层机制**:
  * 方式一（离线/工程流）: 通过 `tools/set_svp_singer.py` 修改当前工程恢复文件或目标 `.svp` 中的 `track.mainRef.database.name` 节点；
  * 方式二（In-Process 内存流）: `version.dll` 直接拦截调用 `VoicePanel` 的声库指派原生 C++ 虚函数。
* **输入参数**:
  ```json
  {
    "trackIndex": {
      "type": "integer",
      "description": "目标音轨索引 (0-based)"
    },
    "singerName": {
      "type": "string",
      "description": "目标歌手名称 (必须来自 sv_list_available_singers 列表，如 'SOLARIA', 'Kevin')"
    },
    "language": {
      "type": "string",
      "description": "可选：指定发音语种 (如 'english', 'mandarin', 'japanese')"
    }
  }
  ```

---

## 二、全量 18 个 MCP Tools 工具体系规范

| 模块 | 工具名称 (MCP Tool Name) | 参数描述 | 底层映射 / 机制 |
|---|---|---|---|
| **工程总览** | `sv_get_project_tree` | `{}` | 读取 Project 轨道树、总音符数、走带状态、全局调式 |
| **音轨编排** | `sv_select_track` | `{ trackIndex: int }` | **C 入口: 0x140b964f0** (`setCurrentTrack`) |
| **音轨编排** | `sv_add_track` | `{ name?: string, singer?: string }` | 调用 `project:addTrack` + 歌手指派 |
| **音轨编排** | `sv_delete_track` | `{ trackIndex: int }` | 调用 `project:removeTrack` |
| **视口导航** | `sv_focus_note_group` | `{ trackIndex: int, groupIndex: int }` | **C 入口: 0x140b96010** (`setCurrentGroup`) |
| **歌手音色** | `sv_list_available_singers` | `{}` | 扫描解析 100+ 款声库 metadata 缓存 |
| **歌手音色** | `sv_set_track_singer` | `{ trackIndex: int, singerName: string }` | 突破沙箱封锁，热切换目标音轨声库模型 |
| **歌手音色** | `sv_get_voice_parameters`| `{ trackIndex: int, groupIndex?: int }` | **C 入口: 0x140badc30** (`getVoice`: 张力/气音/合唱数) |
| **歌手音色** | `sv_set_voice_parameters`| `{ trackIndex: int, params: object }` | **C 入口: 0x140bab510** (`setVoice`: `singers=[1,16]`) |
| **音符编辑** | `sv_get_notes` | `{ trackIndex: int, groupIndex?: int }` | 遍历读取音符 (音高, onset, duration, 歌词, 音素) |
| **音符编辑** | `sv_batch_edit_notes` | `{ trackIndex: int, notes: array }` | 批量增删改音符，包裹在单次撤销事务内 |
| **参数自动化** | `sv_get_automation_curve`| `{ trackIndex: int, paramType: string }` | 读取 `pitchDelta`, `loudness`, `tension`, `voicing` 等曲线 |
| **参数自动化** | `sv_set_automation_curve`| `{ trackIndex: int, paramType: string, points: array }` | 写入贝塞尔/三次样条插值控制点 |
| **混音器 DSP**| `sv_get_mixer_fx` | `{ trackIndex: int }` | **C 入口: 0x140ba7750** (`getFxParams`: room, eq, comp, reverb) |
| **混音器 DSP**| `sv_set_mixer_fx` | `{ trackIndex: int, fxParams: object }`| **C 入口: 0x140ba42a0** (`setFxParams`) |
| **走带控制** | `sv_transport_control` | `{ action: "play"\|"pause"\|"stop"\|"seek", seconds?: float }` | **C 入口: 0x140b94d60** 等原生走带状态机 |
| **乐理调式** | `sv_set_scale` | `{ trackIndex: int, root: string, type: string }` | **C 入口: 0x140bb1460** (`setScale`: 支持 9 大调式) |
| **历史撤销** | `sv_undo_checkpoint` | `{}` | **C 入口: 0x140ba1370** (`newUndoRecord`: 打桩撤销节点) |

---

## 三、MCP Resources 与 Prompts 设计

### 1. 实时上下文资源 (Resources)
* **`synthv://project/active`**:
  * 实时获取当前打开工程的全局拓扑（包含每条音轨的名称、歌手、音符计数、当前时间线位置）。
* **`synthv://singers/catalog`**:
  * 实时获取本机 100 款声库的完整元数据规格库。
* **`synthv://mixer/master`**:
  * 当前混音器各轨道的实时电平增益、声像与效果器参数树。

### 2. 交互提示词模板 (Prompts)
* **`smart_vocal_tuning`**:
  * “审查选中音轨的歌词发音与旋律走势，自动调整张力（tension）、气音（breathiness）与辅音强化（consonantStrength）参数，使演唱更具自然呼吸感与表现力。”
* **`auto_scale_harmony`**:
  * “根据当前主旋律音轨的乐理调式（`getScale`），在下方新建一条和声音轨，选择音色互补的歌手，自动生成三度/五度协和音程和声。”

---

## 四、工程产物落地清单

* 业务规范文档: [`docs/MCP_BUSINESS_SPECIFICATION.md`](docs/MCP_BUSINESS_SPECIFICATION.md)
* 100 款可用声库扫描提取工具: [`tools/list_installed_singers.py`](../tools/list_installed_singers.py)
* 100 款声库机器可读完整数据: [`captures/available-singers.json`](../captures/available-singers.json)
* 生产级 Proxy DLL 基础工程: [`tools/version_proxy/`](../tools/version_proxy/)
