# 2.3.0 纯 Frida ABI 与 MCP

本记录对应安装目录中的 Synthesizer V Studio 2.3.0 宿主。目标是让 Frida 直接附加宿主并解析当前映像，业务通道不依赖旧的 sideload DLL。

## 已落地

[tools/frida_native_mcp.py](../tools/frida_native_mcp.py) 提供 stdio MCP 服务，启动时只附加指定 PID 或唯一的 `synthv-studio.exe` 进程。当前工具包含：

- `frida_host_identity`：读取宿主路径、PID、ASLR 基址和架构。
- `frida_resolve_abi`：在当前宿主的可执行段和只读段中分块异步扫描 Lua 核心签名、脚本绑定字符串及 RIP 相对交叉引用。
- `frida_abi_status`：读取解析进度和当前结果。
- `frida_capture_start`：挂钩已解析的 Lua 核心入口。
- `frida_capture_status`：读取调用线程、候选 `lua_State` 和事件。
- `frida_capture_clear`：清空捕获缓冲区。

实现没有旧桥接端口、旧 DLL 导出调用、任意地址 `NativeFunction` 调用或宿主写入路径。扫描和捕获都是只读操作；没有已捕获的脚本调用时，`states` 为空是有效结果。

## 当前 2.3.0 证据

2026-11-09 的专用宿主观测：

- 文件：`C:\Program Files\Synthesizer V Studio 2 Pro\synthv-studio.exe`
- ProductVersion：`2.3.0`
- SHA-256：`37592B7D3C41FFAF0491B6B335EE630A34F03416B85FE9081021E6981EB5C2D3`
- 运行时映像基址：`0x7ff68ce50000`
- 映像大小：`0x2d56000`
- 解析到的 Lua 入口：
  - `lua_gettop`：`0x7ff68ddd2d00`
  - `lua_settop`：`0x7ff68ddb10e0`
  - `lua_pcallk`：`0x7ff68ddb2100`
- 当前脚本绑定字符串：
  - `getProject`：`0x7ff68e31a150`
  - `getMainEditor`：`0x7ff68e31a160`
  - `getPlayback`：`0x7ff68e31a1f0`
  - `getHostInfo`：`0x7ff68e31a210`

`getProject` 当前代码交叉引用至少包含 `0x7ff68d8406cc` 和 `0x7ff68d880446`；其余三个绑定也各自发现了当前映像中的 RIP 相对引用。以上地址都是本次运行时解析结果，不能写回旧版本固定地址表。

## MCP 验证

使用 PID 19548 的当前 2.3.0 宿主运行：

```text
initialize                         成功
 tools/list                       6 个纯 Frida 工具
frida_host_identity               返回 x64、宿主路径和 0x7ff68ce50000 基址
frida_resolve_abi(timeoutMs=15000) phase=done，耗时约 817 ms
frida_capture_start               3 个 Lua 入口挂钩成功
frida_capture_status              events=[]、states=[]
```

空白宿主在测试期间没有执行脚本，所以没有 Lua 调用事件；该结果只说明入口挂钩已经安装，不能据此宣称已经获得一个活动脚本环境或完成业务 API 调用。下一次宿主执行脚本时，`frida_capture_status` 会返回调用线程和候选 `lua_State`，再以该运行时证据继续完成脚本上下文定位。

## 运行

必须使用安装了 Frida 的 Python 环境：

```bash
C:/Python312/python.exe -X utf8 tools/frida_native_mcp.py --pid <synthv-studio-pid>
```

也可以省略 `--pid`，此时要求进程名匹配唯一宿主。工具只附加已运行进程，不负责启动宿主，也不模拟鼠标键盘。
