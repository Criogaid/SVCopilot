# Synthesizer V 进程内 MCP 服务器

`mcp/server/dwmapi.dll` 放进 Synthesizer V Studio 2 Pro 的安装目录后，随宿主启动，在宿主进程里直接提供一个 MCP 服务器：

```
AI 客户端 ──HTTP──> http://127.0.0.1:28765/mcp（宿主进程内）──> 宿主自带的 Lua 脚本引擎 ──> 官方 SV 脚本 API
```

中间没有 Node 进程、命名管道，也不用在 Scripts 菜单里手动启动脚本。DLL 不重新实现宿主的任何业务方法：工具背后是一段 Lua，交给宿主自己的脚本引擎执行，校验、撤销和界面刷新都由宿主负责。

## 组成

| 文件 | 作用 |
| --- | --- |
| `src/sv_mcp.c` | `dwmapi` 导出转发、界面线程派发、HTTP 上的 MCP（`initialize`、`ping`、`tools/list`、`tools/call`）和工具表。不含宿主地址。 |
| `src/sv_lua.c` | 构造宿主 Lua 脚本环境、执行源码、接收错误、销毁环境。**唯一**接触宿主内部位置的代码。 |
| `lua/eval_wrapper.lua` | 包在每段源码外面：编译、执行、把返回值编码成 JSON。 |
| `lua/project_overview.lua` | 固定工具 `sv_project_overview` 的实现。 |
| `tests/test_mcp.py` | 离线检查，用假宿主，不启动 Synthesizer V。 |
| `tests/live_check.py` | 实机检查，会启动并结束真实宿主。 |
| `../tools/reverify_host.py` | 宿主升级后一条命令重新定位并核对版本相关常量。 |
| `../tools/` 其余文件 | 专用宿主启停、内存镜像导出、脚本环境定位，供上面的脚本使用。 |
| `examples/client.mjs` | 从 Node 调用本服务器的最小示例。 |

## 工具

| 工具 | 说明 |
| --- | --- |
| `sv_host_info` | 宿主进程号、界面线程号、可执行文件路径、产品版本、镜像基址。 |
| `sv_project_overview` | 只读。工程文件名，以及每条轨道的名称、分组数、音符数。 |
| `sv_eval` | 执行任意 Lua 并返回结果。 |

三个工具都默认可用，没有开关。

### `sv_eval` 的风险

宿主的 Lua 带 `io` 和 `os` 库，所以 `sv_eval` 收到的 Lua 可以修改工程，也可以读写这台电脑上的文件。端口只监听本机，网页发来的请求会被拒绝，但本机上任何程序、以及连接了本服务器的任何 AI 客户端都能调用它。给 AI 用的常用操作仍然建议固化成固定工具，AI 只传参数。

### Lua 源码的约定

- 源码里可以直接用官方 `SV` API；`return` 的第一个值是结果。
- 结果只能由数字、字符串、布尔值、`nil` 和表组成。连续整数键的表（含空表）编码成数组，字符串键的表编码成对象。宿主对象不能直接返回，要先取出需要的字段。
- 出错时工具结果的 `isError` 为 `true`，文本是宿主给出的错误信息；出错之前已经做的修改不会回滚。
- 每个工具结果带 `_meta["sv-mcp/luaExecuted"]`。为 `false` 表示这次调用确定没有在宿主里执行任何 Lua（参数不合法、宿主版本未核对、还没有工程窗口等），工程一定没被改动；为 `true` 且 `isError` 为 `true` 时，源码可能已经执行了一部分。编译错误也记为 `true`。
- 每次调用新建一个脚本环境，返回前销毁。不要使用 `SV:setTimeout` 这类事后回调的 API，也不需要调用 `SV:finish()`。
- 修改工程前先调用 `SV:getProject():newUndoRecord()`，这样一次调用对应一步撤销。

## 构建

需要 PATH 上有 x64 MinGW GCC。在仓库根目录的 Git Bash 里：

```bash
MSYS2_ARG_CONV_EXCL='*' cmd.exe /c "cd mcp/server && build.bat"
PYTHONUTF8=1 .venv/Scripts/python.exe -X utf8 mcp/server/tests/test_mcp.py
```

`build.bat` 生成 `mcp/server/dwmapi.dll` 和离线检查用的假宿主 `mcp/server/build/synthv-studio.exe`。两个 `.lua` 文件在构建时嵌入 DLL，改了 Lua 要重新构建。

## 安装

关闭 Synthesizer V 后，把 `mcp/server/dwmapi.dll` 复制到 `C:\Program Files\Synthesizer V Studio 2 Pro\`，再启动宿主。卸载就是删除这个文件。宿主运行时该文件被占用，不能替换。

## 连接 MCP 客户端

服务器是 Streamable HTTP 形式，地址 `http://127.0.0.1:28765/mcp`，只监听本机，每个请求返回一个普通 JSON 响应。客户端里添加一个 HTTP 类型的 MCP 服务器并填这个地址，例如：

```json
{
  "mcpServers": {
    "sv-mcp": { "type": "http", "url": "http://127.0.0.1:28765/mcp" }
  }
}
```

带 `Origin` 头且来源不是本机的请求会被拒绝（403），防止网页借浏览器调用本机工具。

## 从自己的程序调用

不需要 MCP SDK，就是向同一个地址发 JSON-RPC 的 HTTP POST。`examples/client.mjs` 是一个无依赖的 Node 示例：`callTool` 调用工具，`evalLua(source, args)` 把参数安全地转成 Lua 字面量后执行。

```bash
node mcp/server/examples/client.mjs
```

写法上的要点是把“碰宿主数据”和“计算”分开，示例加 `--write` 时演示完整的三步：

1. **读**：一次调用把需要的数据取出来。
2. **算**：在自己的进程里算，不占用宿主的界面线程，算多久界面都不卡。
3. **写**：一次调用把结果写回去，开头调用一次 `newUndoRecord()`。计算期间用户可能改过工程，所以写之前先核对每个目标还是读到时的样子，对不上就报错、什么都不改。

在 2.3.0 上对 401 个音符实测：读出起点、时长、音高和歌词用了 32 毫秒，写回 401 个音高用了 372 毫秒。写入明显比读取慢，量很大时界面会有可感知的停顿。一次空调用（`return 7`）约 8 毫秒，主要是新建和销毁脚本环境的开销，所以不要把它当成逐字段读写的接口。

## 增加一个固定工具

1. 在 `lua/` 下新建一个 `.lua` 文件，用 `return` 给出结果。
2. 在 `src/sv_mcp.c` 里仿照 `sv_lua_project_overview` 加一段 `.incbin` 嵌入它，写一个调用 `run_lua_tool` 的处理函数。工具需要参数时，在处理函数入口校验参数，再把它们拼进源码前面的 `local` 声明里（字符串必须转义，不要直接拼接调用方给的文本）。
3. 在 `g_tools` 里加一项：名称、给模型看的英文描述、输入 schema、处理函数。
4. 先用 `sv_eval` 在实机上把 Lua 调通，再固化成工具。

## 依赖宿主版本的位置

以下内容只对 **Synthesizer V Studio 2 Pro 2.3.0.0** 核对过，全部集中在 `src/sv_lua.c` 开头。2.3.0 启用了 ASLR，所以地址都是相对主模块基址的 RVA。

| 常量 | 值 | 含义 |
| --- | --- | --- |
| `HOST_PE_TIMESTAMP` / `HOST_SIZE_OF_IMAGE` | `0x6ae80b86` / `0x2d56000` | 版本身份，取自内存中的 PE 头 |
| `RVA_LUA_ENV_CTOR` | `0x9e2f10` | Lua 脚本环境构造函数 `env*(env*, document*)` |
| `RVA_LUA_ENV_VTABLE` | `0x14c9868` | Lua 脚本环境虚表 |
| `RVA_LUA_ENV_DTOR` | `0x9e31a0` | 虚表槽 0，析构 |
| `RVA_LUA_ENV_RUN` | `0x9e33e0` | 虚表槽 9，编译并执行源码 |
| `RVA_APP_INSTANCE` / `RVA_APP_VTABLE` | `0x17f1210` / `0x14f02f8` | 应用程序单例指针及其虚表 |
| `RVA_DOCUMENT_VTABLE` | `0x14bcfd0` | 工程文档对象的虚表 |
| `ENV_SIZE`、`ENV_FIELD_OBSERVER` | `0xb8`、`0x78` | 环境大小、观察者指针字段 |
| `APP_FIELD_WINDOWS`、`APP_FIELD_WINDOW_COUNT` | `0xe8`、`0xf4` | 应用程序对象里的窗口数组和个数 |
| `HOLDER_FIELD_WINDOW`、`WINDOW_FIELD_DOCUMENT` | `0x10`、`0x1c8` | 数组元素到工程窗口、工程窗口到文档 |
| `ERROR_FIELD_MESSAGE` | `0x10` | 方法调用错误对象里的消息 |

第一次调用前，`verify_host()` 比对版本身份、三个函数的起始字节，以及“构造函数里引用的虚表、虚表槽 0 和槽 9”是否互相吻合；每次调用还会检查应用程序对象和文档对象的虚表。任何一项不符就返回错误，不会调用宿主地址。所以宿主升级后，Lua 工具会自动停用，`sv_host_info` 仍然可用。

## 宿主升级后重新核对

关掉自己打开的 Synthesizer V，然后运行一条命令：

```bash
PYTHONUTF8=1 .venv/Scripts/python.exe -X utf8 mcp/tools/reverify_host.py --write
```

它会启动一个专用宿主，从内存里重新定位上表中的版本身份和七个 RVA，逐项和 `sv_lua.c` 对照；有变化就写回 `sv_lua.c`、重新构建，再跑实机检查 `tests/live_check.py`（安装 DLL，在空白工程上核对读取、出错恢复和一次写入）。实机检查通过才算核对完成。不带 `--write` 时只报告差异。已安装的旧 DLL 不需要先更新。

脚本不重新推导对象内偏移和调用约定。如果它报告找不到应用程序单例，或者实机检查失败，说明这些也变了，需要反汇编核对（可以用 `../tools/dump_host_image.py` 导出镜像，另建一个 IDA 库）。2.3.0 上的线索：

- 调用环境构造函数的函数有三个，都是脚本运行器的方法：`new(0xb8)` 之后把运行器自己的 `+0x30` 字段作为第二个参数传入，这个字段就是工程文档。
- 文档的 `+0x6f8` 是脚本管理器，管理器的 `+0x18` 指回文档。文档的构造函数是把 `+0x6f8` 起连续四个字段清零的那个，它开头写入的第一个虚表是 `RVA_DOCUMENT_VTABLE`。
- 分配文档并调用其构造函数的函数里，`this + 0xe8` 是窗口数组；`this` 就是应用程序单例，在它的调用者里以 `mov rcx, [rip+…]` 加一次 `dynamic_cast` 的形式取得，那个全局变量是 `RVA_APP_INSTANCE`。
- 构造函数的参数个数、观察者的五个回调（释放、完成、运行错误、编译错误、调用错误）和它们的参数，以运行器里的调用现场为准。2.2.1 的构造函数只有一个参数，2.3.0 多了文档参数。

## 已知限制

- 同时打开多个工程窗口时，工具操作的是最近创建的那个窗口，不区分哪个在前台。
- 结果经由临时目录里的一个文件从 Lua 交回 DLL（宿主没有可供 DLL 读取脚本返回值的稳定接口），调用结束即删除。临时目录路径必须能用系统 ANSI 代码页表示。
- 命令行传入工程路径不会让 2.3.0 打开该工程；目前没有通过本服务器打开工程文件的办法。
- 开发期间有两次宿主在启动阶段以 `0xC0000409` 退出（约 95 次启动中的 2 次，都发生在用 Frida 附加过宿主之后的一段时间内）。之后 170 次连续启动没有再出现。原因没有查明，是否与本 DLL 有关也没有确定。
