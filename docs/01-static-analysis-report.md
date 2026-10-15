# Synthesizer V Studio 2 Pro 静态逆向分析全景报告

- **目标路径**：`C:\Program Files\Synthesizer V Studio 2 Pro`
- **目标程序**：`synthv-studio.exe` (版本 2.2.1 Pro, 构建时间 `2026-03-02 04:11:43 UTC`)
- **分析工具**：Ghidra 12.1.4, REA MCP, pefile, Sysinternals strings, Python 3.14

---

## 1. PE 结构与加壳保护分析

### 1.1 基本信息
- **Machine**: `0x8664` (AMD64 / x86_64)
- **Subsystem**: `2` (IMAGE_SUBSYSTEM_WINDOWS_GUI)
- **ImageBase**: `0x140000000`
- **AddressOfEntryPoint**: `0x1ef7e64` (位于 `.]lt` 加壳节区)
- **文件体积**: 17,762,392 字节 (~17 MB)

### 1.2 节区映射与加壳特征
静态 PE 节区表直接证实了商用强壳（VMProtect / Themida 特征）的存在：

| 节区名称 | 虚拟地址 (RVA) | 虚拟大小 (VirtualSize) | 磁盘大小 (RawSize) | 属性 (Characteristics) | 判定 |
|---|---|---|---|---|---|
| `.text` | `0x1000` | 18.8 MB (`0x11f9c0c`) | **0 字节** | `0x60000020` | 原生代码节，磁盘完全被掏空 |
| `.rdata` | `0x11fb000` | 6.8 MB (`0x687cdc`) | **0 字节** | `0x40000040` | 只读数据节，磁盘完全被掏空 |
| `.data` | `0x1883000` | 711 KB (`0xadd80`) | **0 字节** | `0xc0000040` | 全局数据节，磁盘完全被掏空 |
| `.pdata` | `0x1931000` | 725 KB (`0xb1720`) | **0 字节** | `0x40000040` | 异常处理表，磁盘为空 |
| `.fptable`| `0x19e3000` | 256 B (`0x100`) | **0 字节** | `0xc0000040` | 浮点表 |
| `_RDATA` | `0x19e4000` | 199 KB (`0x309e0`) | **0 字节** | `0x40000040` | 只读数据 |
| `.gTs` | `0x1a15000` | 3.9 MB (`0x3df079`) | **0 字节** | `0x60000020` | 混淆空节 |
| `.jj/` | `0x1df5000` | 8 KB (`0x1fc8`) | **8,192 字节** | `0xc0000040` | 加壳引导配置节 |
| `.]lt` | `0x1df7000` | 17.6 MB (`0x10dbacc`)| **17,677,312 字节**| `0x68000060` (RWX) | **高熵密文核心载荷 (熵值 7.95)** |
| `.rsrc` | `0x2ed3000` | 52 KB (`0xcc45`) | **52,736 字节** | `0x40000040` | 资源节 (图标、清单) |

> **关键工程结论**：
> 磁盘上的 `synthv-studio.exe` 是一个完全加密的加壳壳体。直接将磁盘 exe 载入 Ghidra / IDA 只能看到 `.]lt` 的装载混淆桩，无法直接获取 Dreamtonics 的 C++ 源码逻辑。必须采用**运行时内存探针（Lua/JS/Frida）**或**脱机数据逆向**破局。

### 1.3 导入表与技术栈推断
通过未加密的 PE 导入目录，可以准确勾勒宿主架构：
1. **GUI 与图形**：
   - 导入 `OPENGL32.dll`（共 342 个 API），结合 Direct2D/DirectX 11（`d2d1.dll`, `d3d11.dll`, `dxgi.dll`, `dcomp.dll`）。UI 采用高性能 GPU 硬件加速管线（具备典型 JUCE 深度定制特征）。
2. **MIDI 硬件控制**：
   - 导入 `WINMM.dll`（`midiInStop`, `midiOutClose`, `timeGetTime` 等 24 个 API），具备系统原生低延迟 MIDI 输入输出管理。
3. **网络与套接字**：
   - 导入 `WS2_32.dll`（`accept`, `WSASocketW`）与 `WININET.dll`（`InternetOpenW`），程序内置完备的 Windows 套接字与 HTTP 通信支持。

---

## 2. 深度学习声学模型文件剖析 (`.dnni`)

目录下存在 4 个核心 `.dnni` 模型文件和 1 个辅助权重文件：

| 模型文件名 | 体积 | Magic / Version | 内部特征字符串 | 职能解析 |
|---|---|---|---|---|
| `f0.dnni` | 1.7 MB | `0x7fca00ff` / v1 | `_g4fgv1`, `_f0g4v1`, `_psv1`, `japanese-romaji-phones` | **F0 基频预测网络**：输入音符音高与音素特征，预测连续基频曲线 |
| `ornamentation.dnni` | 1.1 MB | `0x7fca00ff` / v1 | `_nbcgv0`, `_nbfmv0`, `cmpu1`, `prim1` | **音符修饰/颤音模型**：生成音符起承转合的过渡曲线与装饰音 |
| `payload.dnni` | 1.7 MB | `0x7fca00ff` / v1 | `_vwrv2`, `_vocfv1`, `_ppusv0` | **声学载荷/频谱生成器**：合成声码器梅尔谱、气声与发声度特征 |
| `audio2score.dnni` | 12.9 MB | `0x7fca00ff` / v2 | `bEd`, `b8w`, 音素分类器 | **音频转乐谱 (扒谱模型)**：将人声录音反推为音符与音高 |
| `audio2score-b.bin` | 277 KB | `0x0ac4dc30` | 权重二阶量化矩阵 | `audio2score` 伴随权重基底 |

---

## 3. 发音与语言学字典静态剖析 (`clf-data/`)

目录 `clf-data`（Cross-Lingual Framework）共包含 **28 个纯文本/结构化数据文件**，完整披露了 Dreamtonics 的多语言 G2P（歌词转音素）底层标准：

### 3.1 汉语 (普通话 & 粤语)
- `mandarin-xsampa-phones.txt`：定义普通话 X-SAMPA 音素集合（元音 `a, A, o, @, e, 7, U, u, i, i\, i\``，二合元音 `AU, @U, ia...`）。
- `mandarin-xsampa-dict.txt`：拼音音节到 X-SAMPA 音素的标准映射表。
- `cedict.txt`：官方定制的 CC-CEDICT 汉语词典，直接作为多音字分词与发音依据。
- `cantonese-xsampa-dict.txt` / `cantonese-xsampa-phones.txt` / `cedict-canto.txt`：完整的粤拼转 X-SAMPA 音素与词汇发音表。

### 3.2 英语
- `cmudict-07b.txt`：CMU 英语发音大词典（ARPAbet 体系）。
- `english-arpabet-phones.txt`：音素集映射规范。
- `english-arpabet-jsm.data` / `english-arpabet-reverse-jsm.data`：快速音素查找状态机。

### 3.3 日语、韩语与西语
- `japanese-romaji-dict.txt` / `japanese-kanji-jsm.data` / `japanese-tokenizer.data`：汉字假名化分词器与罗马字发音字典。
- `korean-dict.txt` / `korean-xsampa-dict.txt`：谚文字母与罗马音转换字典。
- `spanish-xsampa-dict.txt`：西班牙语发音表。

> **SVCopilot 赋能**：无需再通过黑盒脚本猜测发音规则，可在 MCP 中直接引入 `clf-data` 进行 100% 精确的脱机歌词音素对齐与多音字预检。

---

## 4. 工程文件静态结构逆向 (`.svp`)

通过逆向实机恢复目录中的工程文件，确认 `.svp` 为 **纯 UTF-8 JSON 格式**（`version: 196`）：

```json
{
  "version": 196,
  "uuid": "449df64c-29a0-496d-b9f4-98fbba1d1627",
  "time": {
    "meter": [{ "index": 0, "numerator": 4, "denominator": 4 }],
    "tempo": [{ "position": 0, "bpm": 120.0 }]
  },
  "tracks": [
    {
      "name": "Track 1",
      "mainRef": {
        "database": {
          "name": "Mo Xu AI",
          "language": "mandarin",
          "phoneset": "xsampa",
          "version": "100"
        },
        "voice": {
          "vocalModeInherited": true,
          "vocalModePreset": "",
          "vocalModeParams": {}
        },
        "takes": {
          "activeTakeId": 0,
          "takes": [{ "id": 0, "seedDuration": 0, "seedPitch": 0, "seedTimbre": 0 }]
        }
      },
      "mainGroup": {
        "notes": [],
        "parameters": {
          "pitchDelta": {},
          "vibratoEnv": {},
          "loudness": {},
          "tension": {},
          "breathiness": {},
          "voicing": {},
          "gender": {},
          "toneShift": {},
          "mouthOpening": {}
        }
      }
    }
  ]
}
```

- **破除 Lua API 盲区**：Lua API 中声库属性被标记为不可读，但 `.svp` 文件结构中 `mainRef.database` 与 `mainRef.voice` 完整公开。
- **离线批处理**：所有的调教参数与多 Take 随机种子均可在脱机状态下用标准 JSON 工具秒级编辑并落盘。
