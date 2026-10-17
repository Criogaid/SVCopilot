# Synthesizer V Studio 2 Pro 逆向分析与 SVCopilot 破局工程库

本项目针对 **Synthesizer V Studio 2 Pro**（`C:\Program Files\Synthesizer V Studio 2 Pro`）开展全量静态/动态逆向分析，并为 **SVCopilot** MCP 智能体项目提供完整的架构破局方案与工程工具链。

---

## 目录结构

```text
E:/Github/SV2/
├── .pi/
│   └── mcp.json              # 项目级 REA MCP 逆向服务配置 (170 项逆向工具就绪)
├── docs/
│   ├── 01-static-analysis-report.md     # 静态逆向全景报告 (PE强壳实证、DNNI模型、CLF词典、SVP格式)
│   └── 02-architecture-roadmap.md       # SVCopilot 三大破局方案 (双引擎探针、WASAPI听觉闭环、脱机SVP引擎)
├── tools/
│   ├── inspect_pe.py                    # PE 结构与加壳节区分析脚本
│   ├── inspect_dnni.py                  # Dreamtonics 专有深度学习声学模型 (.dnni) 结构解析器
│   ├── inspect_svp.py                   # .svp 纯 UTF-8 JSON 工程模型反序列化器
│   └── wasapi_recorder.py               # Windows 原生 WASAPI Loopback 音频录制与声学特征提取工具
└── README.md
```

---

## 核心发现精要

1. **宿主加壳现实**：
   - `synthv-studio.exe` 核心代码节区 `.text` 在磁盘上大小为 0，由 `.]lt` 高熵密文（17.6 MB，熵值 7.95）强加壳包装。**静态反编译无法直接获取 C++ 业务逻辑，主战场在运行时内存**。
2. **CLF 语言学发音字典金矿**：
   - 宿主安装目录下 `clf-data/` 包含 28 套完整的普通话、粤语、英语、日语、韩语、西语明文发音与 G2P 词典，彻底攻克 SVCopilot 歌词多音字校验难题。
3. **突破“AI 听不见声音”**：
   - 采用 Windows 原生 WASAPI Loopback 录音技术（已通过 `tools/wasapi_recorder.py` 实机验证），在不注入 DLL、不修改宿主的前提下，实现试听音频录制与 F0 声学特征提取自闭环。
4. **工程格式透明性**：
   - `.svp` 文件为纯标准 UTF-8 JSON，宿主 Lua API 屏蔽的声库/Database 身份在 `.svp` 中完全明文开放，支持免 GUI 离线批处理。

---

## 宿主端探针已部署位置

针对宿主内置的双脚本引擎，探针脚本已部署于：
- `%APPDATA%\Dreamtonics\Synthesizer V Studio 2\scripts\SVCopilotProbes\1_DeepLuaProbe.lua`
- `%APPDATA%\Dreamtonics\Synthesizer V Studio 2\scripts\SVCopilotProbes\2_DeepJSProbe.js`

在 Synthesizer V Studio 菜单中点击 `Scripts -> Rescan` 即可运行并导出运行时全量 API 内存元表。

## Native SDK build

The SDK keeps its public [C ABI](sdk/include/sv_sdk.h) while gradually moving
touched live-backend modules to C++20. Scalar transaction orchestration lives in
[sv_scalar_setters.cpp](sdk/backend/live/sv_scalar_setters.cpp).
Existing C modules stay C; public ABI and RPC callers are unchanged.

Requirements: the existing x86-64 MinGW GCC/G++ toolchain and Python. Run
[sdk/build_sdk.bat](sdk/build_sdk.bat) from `sdk/`, then
[adapter/build.bat](adapter/build.bat) from `adapter/`. These scripts compile C
and C++ separately; the current C++ module requires no additional runtime DLL.
C++ exceptions/RTTI are disabled for this slice, not an MSVC-host ABI solution.

Layers: `sdk/include/` contains RE-free C contracts, `sdk/core/` shared bridge JSON
and scalar RPC validation, `sdk/backend/live/` host-specific code, and
`sdk/backend/mock/` offline
simulation. The build runs [check_re_free.py](tools/check_re_free.py), a tested
lexical gate for public/core address, native-header and raw-offset leakage.
It is not a C parser or a lifetime-safety proof.

After building the SDK, run `python -X utf8 sdk/backend/mock/server.py --port 28766`
for the standalone offline bridge subset. No Synthesizer V process is required.
See [the bridge contract](docs/BRIDGE_JSON.md#offline-server-and-shared-conformance)
for supported operations, limits and the shared mock/live conformance runner.

Offline regression: `python -X utf8 sdk/tests/run_native_regressions.py`.
For deployment and bounded live checks, see the
[adapter lifecycle](.agents/skills/sv2-adapter-lifecycle/SKILL.md) and
[native parity workflow](.agents/skills/sv2-native-api-parity/SKILL.md).
