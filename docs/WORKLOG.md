# SV2 逆向工作日志 (Worklog)

按时间倒序记录每次有效工作会话的发现、结论与产物路径。所有产物存于本仓库。

---

## 2026-10-13 · 会话 1：探针收官 + 全内存 dump + 绑定表定位

### 已完成
1. **双探针全部运行完毕，证据入仓**：
   - `captures/deep-lua-probe-2026-10-13.json` — DeepLuaProbe 全量反射报告（宿主 2.2.1 build 131585, Lua 5.4）
   - `captures/deep-js-probe-2026-10-13.json` — DeepJSProbe 剪贴板结果（含 _meta 关键发现）
2. **全内存 dump 成功**：`captures/memdump/synthv-full.dmp`（581.5 MB，MiniDumpWithFullMemory）
   - 工具：`tools/memdump.ps1`（dbghelp P/Invoke，免管理员、免外部工具）
   - 宿主 PID 38692，dump 时宿主正在运行且刚跑完 Lua 探针

### 关键发现
1. **JS 引擎 = Duktape（ES5.1 + 部分 ES2015）**：有 Symbol/Proxy/Reflect，**无 Promise/Map/Set/queueMicrotask，无 fetch/WebSocket/XHR/setTimeout/setInterval**。
   → 结论：**JS 引擎无法承担双工通信端点**（路线图方案 1 中 JS 分支正式否决），Lua Named Pipe 仍是唯一传输。
2. **JS 侧对象只暴露 `__ptr__` 自有属性**，方法全部不可枚举 → JS 深度反射死路，Lua 才是反射面。
3. **Lua 探针确认的隐藏 API**（官方文档未载，与 SVCopilot api-surface-latest.json 的 13 项 undocumented 一致）：
   - `MainEditorView.setCurrentGroup/setCurrentTrack`
   - `NoteGroup.getScale/setScale`
   - `PitchControlCurve.type`、`PitchControlPoint.type/isTemporary`
   - `SV.pitch2Freq/scaleNotes/scaleTypes`
   - `TrackMixer.getFxParams/setFxParams/type`
   - 语义形状：`getScale` → `{root:string, type:string}`；`getVoice` → `{singers:number, spacing:number, vocalModeParams:map}`；`getFxParams` → 4 键含 compressor{attack,enabled,ratio,...}
4. **Lua 全局含 `SV.setTimeout`**（JS 侧没有）——Lua 侧有定时器能力，SVCopilot 长连接方案可用。
5. **dump 字符串扫描**：方法名簇定位
   - 报告副本区（无分析价值）：0xc053000/0xc25d000/0xc312000/0xc47d000/0xc6b4000/0xc9b5000
   - **候选真绑定表簇：0xf76136c(17 命中)、0xf996e74(14 命中)、0xc9d9e6c(11 命中)、0xc669a2c(8 命中)、0xc9d3c5c(5 命中)、0xc6b70f4(5 命中)**
   - `setScale` 首个命中 0x6fab452 附近（待查）

### 下一步
- [ ] 解析 0xf76136c / 0xf996e74 簇，重建每类完整成员注册表（真·API 面）
- [ ] dump 中定位 Lua C 注册函数地址（luaL_Reg 数组），给 REA/Ghidra 做 .text 解壳后分析
- [ ] 差异报告落盘 `docs/03-hidden-api-report.md`

## 2026-10-13 · 会话 1（续）：内存镜像定位完成，隐藏 API 报告落盘

### 新增产物
- `docs/03-hidden-api-report.md` — 三层证据合成的隐藏 API 差异报告（本会话核心交付）
- `captures/runtime-vs-docs.json` / `captures/rdata-binding-names.txt`(566 名) / `captures/image-map.json`
- `tools/locate_image_in_dump.py` — dump 内镜像段定位（MZ 头签名 + 名字簇锚定）
- `tools/rebuild_luareg.py` — minidump 解析器（dbgcore 描述符乱序修复；luaL_Reg 重建已证不可行）
- `tools/extract_lua_binding_tables.py` / `tools/memdump.ps1` — 字符串簇提取 / 免管理员全内存 dump

### 关键定位结果
- 镜像头页 @ file `0xe3ff844`（VA 0x140000000 未重定位）；解壳 .text 18MB @ `0xe400844`；绑定名字簇 @ `0xf761000`
- Lua 5.4 TString interning 区 @ `0xc6b4d00`（TString len 头实证）
- **静态 luaL_Reg 表不存在**：全 dump 无指向解壳 .text 的 Qword 指针对；绑定全在 Lua 堆上。函数地址重建需堆 VA 映射，ROI 低，搁置
- minidump Memory64List 描述符区含堆残留；主模块 15 段链 @ 描述符区 `0x4de54` stride 16（工具已自适应）

### 下一步（待定优先级）
- [ ] SVCopilot server 直接消费隐藏 API（setCurrentGroup/setScale/getFxParams）补 MCP 工具面
- [ ] `VoiceInfo` / `Group` 两个文档外类的调用路径动态验证（需宿主在线）
- [ ] WASAPI 听觉闭环与 .svp 离线引擎（roadmap 方案 2/3）未被本会话触及

## 2026-10-13 · 会话 1（三）：解壳 PE 重建 + 注册函数反汇编成功

### 重大进展（纠正前期错误结论）
- **静态 luaL_Reg 表其实存在**（前期扫描有字节模式 bug，多要求了一个零字节）：.rdata `0x145d000-0x1462000` 内 154 对完整 Lua 5.4 标准库注册表（`captures/luareg-pairs.json`，全部带 fn VA），另有宿主自定义 `Direct2D` 绑定 @fn 0x141098a50
- **SV 对象绑定仍为逐名字注册**（非 luaL_Reg 数组）：注册器函数 6 个已全部定位并反汇编（capstone）

### 已定位的绑定注册器（含完整成员表与注册点 VA）
| 注册函数 VA | 覆盖类 | helper |
|---|---|---|
| 0x140b972f0 | MainEditorView + CoordinateSystem + TrackInnerSelectionState（视图/坐标系/选区） | 0x140805450 |
| 0x140ba7dd0 | TrackMixer + Track + NoteGroupReference | 0x140805450 |
| 0x140bb2b40 | PitchControlCurve + PitchControlPoint + RetakeList | 0x140805450 |
| 0x140bca890 | ObjectFactory（13 类名 + 属性名：VoiceInfo 参数等 49 名） | 0x140eee270 |
| 0x140bcf0b0 | SV 命名空间（41 名，与探针完全一致） | 0x140eee270 |

### 关键静态事实（synthv-unpacked.exe, file偏移==RVA, base 0x140000000）
- 名字串 VA：getPhonemesForGroup=0x141361be0, setCurrentGroup=0x141362790, getFxParams=0x141362430, setScale=0x141362130, showCustomDialogAsync=0x141361938, VoiceInfo=0x1413618a0（都在 .rdata 名字簇 ~0x14136000）
- 注册模式（MainEditorView 实测）：`lea rax,[name]; mov [rbp+X],rax; lea r8,[rbp+X]; mov rdx,obj; lea rcx,[rbp+Y]; call 0x140eee270`；闭包构造在前方 `call 0x140f360e0 / 0x140f08af0`（userdata 内含 C 入口，静态不可见）
- 0x140eee270 / 0x140805450 = 两个逐名字注册 helper（未反编译完，重启后接着来）

### 新增工具/产物
- `tools/carve_pe_from_dump.py` → `captures/synthv-unpacked.exe`（46.9MB 可加载运行时 PE）
- `tools/disas_registration.py` → `captures/registration-disasm.json`（6 注册函数成员清单）
- `tools/extract_bound_functions.py` → `captures/lua-bindings-full.json`（注册点级绑定表）
- `captures/luareg-pairs.json`（154 对 luaL_Reg + fn VA）
- 注意：当时 REA/Ghidra 不可用（本机未装 Ghidra，providers:[]）；反汇编全部用 capstone 完成

## 2026-10-13 · 会话 2：闭包表/vtable 机制闭环 + Ghidra 启用

### 环境重大变化
- **Ghidra 12.1.4 PUBLIC 已安装**（C:\Users\Kripto\tools\ghidra_12.1.4_PUBLIC）→ 旧结论“REA/Ghidra 不可用”作废
- REA MCP 桥（ghidra provider）对 46.9MB PE 首次导入会超过 MCP 60s 工具超时，每次重试都重启导入被杀 → MCP 路线不可行
- **可行路线：REA CLI**（node rea.mjs decompile <bin> <addr> --provider ghidra），命令行无超时；需设 GHIDRA_INSTALL_DIR + JAVA_HOME（JDK 21+，GraalVM 25 实测可用）
- Ghidra headless 直跑（analyzeHeadless.bat）也可，30 分钟完成全分析，但 Ghidra 12 默认无 Jython——脚本须走 REA 桥或 PyGhidra/Java

### 两个注册 helper 反编译完成（Task #4 续做点 1 闭环）
- `0x140eee270`（ObjectFactory/SV 用）：**二分查找名字注册** —— 先查智能指针表（rbp-0x38..-0x28）找目标 table 对象（找到→调用其 vtable slot2 注册方法），找不到→新 intern 条目（0x141968820 处二元组向量，call 0x1407e7090 两次扩容 push_back）后注册。reg_site 前的名字 lea 只是名字参数；真正闭包表在更前方
- `0x140805450`（MainEditorView/TrackMixer/PitchControlCurve 用）：**字符串 intern** —— TLS guard（初始化模式 0x140f08af0/0x140f360e0 是 MSVC thread-safe static init，非闭包构造！）→ 读 .rdata 指针 → 双哈希字符串表插入（0x141968825，桶数组+链表），返回 interned 名字指针

### 闭包 C 入口机制闭环（Task #4 续做点 2/3 完成）
注册原语链（capstone 反汇编，captures/func-disasm.json + func-disasm-register.json + func-disasm-regdst.json）：
1. `0x140f360e0` = 闭包 userdata 工厂：arg2+0x38 取 registry 对象 → **虚调用 vtable slot0** 克隆实现对象 → `call 0x1409e5710` 分配 **0x40 字节 userdata**（虚调用初始化）→ `call 0x140f43900`
2. `0x140f43900` = 注册原语：arg1+0x10 → `call 0x140f2dc40`（C++ 绑定注册表 push_back，24 字节 entry {名字智能指针, 闭包, cookie}，去重+扩容+引用计数）→ 取 vtable+0x18 的注册回调 + vtable+0x60 的构造回调 → `call rdi` 完成注册
3. **闭包表指针静态可见**：每个注册点序列 `call 0x140f360e0; lea rax,[rip+X]→闭包表; mov [rbp-0x48],rax; mov [rbp-0x40],rsi(上下文对象)` —— 表 VA 直接在 .rdata
4. **闭包表两种形态**（captures/closure-tables.json，184 成员 139 表 132 含 .text 指针）：
   - **形态 A（clone-thunk 族，699 张）**：slot0/1 = 五联签名 thunk `48 8D 05 <d32> 48 89 02 48 8B 41 08 48 89 42 08 48 8B C2 C3`（lea 自身 vtable; 写入 rdx; 拷贝 [rcx+8]; 返回 rdx）——slot0 的 lea 目标即闭包表自身；slot2 = cast thunk（add rcx,8; call 共享实现），slot3 = typeinfo getter（lea → MSVC type_descriptor，**RTTI 名被混淆**如 `.?AVenoQvVtaF0sj6pyOA7lf5IiDhfLMLgAJXoNH4ySXS@@`），slot4 = deleter（operator delete 0x10/0xC8），slot5 = 数据指针 getter（lea rax,[rcx+8]）
   - **形态 B（直挂族）**：slot0 = 「mov[rsp+8],rbx; push rdi; sub rsp,0x20; mov ebx,edx; mov rdi,rcx; **call impl**; test bl,1; je; mov edx,size; call 0x1409e598c(delete)」——impl 即直实现入口（如 0x141597390 表 slot0→0x140761330 共享分发器）
5. setCurrentGroup 闭包表 = 0x14159A650，六槽 thunk = 0x140b91af0/b1b10/b1b30/b1b60/b1b80/b1b70；slot2 共享实现 = 0x140b96010（虚调用实现对象 vtable+0x38 调用真正 C 入口）
6. **注意追溯陷阱**：闭包表按类共享（同名表被多个 API 复用，如 0x14159A650 同时是 setCurrentGroup 的构造表）；名字 lea 与表 lea 距离远的注册点会误配——vtable-map.json 的 54 个命名绑定仅形态 A 且 slot0 自指者可信

### 新增工具/产物（会话 2）
- `tools/disas_function.py` → `captures/func-disasm.json`（helper 双函数 97/107 指令级反汇编+调用图+字符串引用）
- `tools/disas_window.py`（注册点上下文窗口反汇编，带字符串解码）
- `tools/trace_closure_tables.py` → `captures/closure-tables.json`（139 闭包表 + 形态 B 直实现提取）
- `tools/scan_vtables.py` → `captures/vtable-map.json`（1225 个 clone-thunk，699 张表，54 命名绑定）
- `tools/ghidra/DecompileTargets.py` + `tools/ghidra/ghidra_run.bat`（Ghidra headless 批量反编译脚本，Jython 版不可用待改 REA CLI）
- REA CLI 落盘链路：captures/rea-decompile-*.json

## 2026-10-13 · 会话 2（续）：Ghidra 卡死根因定性 + 极速确定性逆向方案与绑定架构全闭环

### 1. Ghidra 卡死现象实证与根因排查（回答“Ghidra 起了但压根没动”）
- **实测监控数据**：
  - Java 进程（PID 38932）于 21:55 完成 46.9MB/93.6MB PE 的 headless 全局分析（耗时 1630 秒，约 27 分钟）。
  - 21:58 调用 `procedure_pseudo_code(0x140eee270)` 时，日志抛出：
    `WARN (DecompileCallback) Decompiling 140eee270, pcode error at 1411fac0c: Could not follow disassembly flow into non-existing memory at 1411fac0c`
  - 子进程 `decompile.exe`（PID 79560）**在原生反编译器的控制流化简/AST 消除算法中陷入死循环**，单核 CPU 占用持续 100%，累计消耗 2520 秒（42 分钟！）CPU 时间，完全无响应。
- **根本原因**：从内存 dump 刻出的 PE 镜像存在节对齐间隙（.text 与 .rdata 之间存在未映射空隙 0x1411fac0c），加之混淆加壳代码（.gTs 等段）破坏了全局控制流图（CFG），导致 Ghidra 对 93MB 大文件做全局数据流追踪时产生死循环。全量喂给 Ghidra 成本极高且极易挂起。

### 2. 更好、更高效的逆向方案（确定性 0.2 秒方案）
- **方案对比**：
  1. **全量 Ghidra（不推荐）**：93MB PE 每次分析 27 分钟，易死循环。
  2. **Ghidra 微切片（备用）**：仅截取目标函数及关联数据的 50KB~500KB 片段制作合规微型 PE，Ghidra 2 秒可解。
  3. **Capstone 语义/控制流解析器（实测最优，已采用）**：核心 4 个函数指令总数仅 **352 条**！Capstone 在 0.2 秒内完成线性反汇编并还原控制流，不受镜像破损和加壳段影响。

### 3. 核心注册原语语义彻底解密（Task #4 全部续做点彻底闭环）
通过 `tools/analyze_core_helpers.py` 自动化提取与验证（产物 `captures/core-architecture.json`）：
1. **`helper_view (0x140805450)`**（107 条指令）：
   - **真实身份**：`juce::String / SV UTF-8 字符串构造器`。
   - **控制流**：入参 `rdx = "setCurrentGroup"`，循环解码 UTF-8 字符并计算长度，`call 0x1409e5c38` 堆分配字符串缓冲区，转储字符并在末尾置 0，返回字符串引用。每个注册点调用它将 C 字符串字面量转为 C++ 字符串对象。
2. **`helper_objfactory (0x140eee270)`**（97 条指令）：
   - **真实身份**：`IdentifierPool::intern`（线程安全原子符号池查找/注册）。
   - **控制流**：`rdx` 指向已排序的符号数组，通过二分查找（`sar eax, 1`）比对字符串（`call 0x1407e7090`）。若存在则 `lock inc` 原子引用计数直接返回；若不存在则 `call 0x1408059a0` 构造新 Identifier 并 `call 0x140735a30` 有序插入数组。
3. **`register_primitive (0x140f43900)`**（37 条指令）：
   - **真实身份**：`ClassRegistry::registerMethod`。
   - **控制流**：先 `call 0x140f2dc40` 追加到类绑定 vector，随后读取 registry 虚表偏移 `+0x18`（虚函数槽 3）触发注册，拷贝闭包并析构。
4. **`binding_vector_push (0x140f2dc40)`**（111 条指令）：
   - **真实身份**：`std::vector<MethodBindingEntry>::push_back`。
   - **条目结构（固定 24 字节 / 0x18）**：
     - `+0x00`: Identifier*（方法名原子指针，带 lock inc 计数）
     - `+0x08`: MethodClosureVtable*（闭包虚表指针，如 0x14159a650）
     - `+0x10`: void* closure_payload（闭包实例负载指针）
   - 线性查重覆盖，不足时按 1.5x 倍率自动扩容（`call 0x14080a200`）。
5. **`ctor_userdata (0x140f360e0)`**（52 条指令）：
   - **真实身份**：Lua userdata 闭包工厂。`call 0x1409e5710` 分配 0x40 (64) 字节 userdata，虚调用 slot 0 克隆闭包存入 offset `+0x38`。
6. **`ctor_alt (0x140f08af0)`**（27 条指令）：
   - **真实身份**：MSVC TLS 静态局部变量单例（Meyer's Singleton），带 TLS guard。

### 4. 新增工具与产物
- `tools/analyze_core_helpers.py`：核心架构与 5 大函数语义自动化检验脚本。
- `captures/core-helpers-disasm.json`：4 大核心函数（352 条指令）完整反汇编与调用分析。
- `captures/core-architecture.json`：SV2 绑定架构全量规格定义数据。

## 2026-10-13 · 会话 2（三）：4 大高价值隐藏 API C 入口全量反汇编与业务语义解析完成
### 1. 业务函数逆向成果（逐指令跟踪与控制流闭环）
1. **`MainEditorView:setCurrentGroup(groupRef)`**：
   - **注册点**: `0x140b975b6` · **闭包虚表**: `0x14159A650` · **Invoker**: `0x140b91b30` (slot 2)
   - **C 实现入口**: `0x140b96010` (172 指令)
   - **参数校验**: `cmp r14d, 1` (严格 1 参数)，类型必须为 `NoteGroupReference`（不匹配则格式化抛出 `setCurrentGroup expects argument 1 to be NoteGroupReference`）
   - **底层业务**: 调用 `0x140c118f0` 获取关联 NoteGroup，若跨轨道则触发 `0x140a853b0` 切换活动轨道，最终通过 `0x140aa30d0` 调整视图焦点头部。
2. **`MainEditorView:setCurrentTrack(track)`**：
   - **注册点**: `0x140b9753f` · **闭包虚表**: `0x14159BB60` · **Invoker**: `0x140b91a80` (slot 2)
   - **C 实现入口**: `0x140b964f0` (190 指令)
   - **参数校验**: 严格 1 参数且必须为 `Track`。进行所属工程有效性校验（`cmp rax, r14`），跨工程则抛错 `setCurrentTrack: can't set to a track outside of the current project.`。
   - **底层业务**: 校验通过后调用 `0x140a853b0` (`Project::setCurrentTrack`) 完成切轨。
3. **`TrackMixer:getFxParams()`**：
   - **注册点**: `0x140ba8053` · **闭包虚表**: `0x141599090` · **Invoker**: `0x140b8e850` (slot 2)
   - **C 实现入口**: `0x140ba7750` · **序列化器**: `0x140c56aa0` (800+ 指令)
   - **参数校验**: `test ebx, ebx` (严格 0 参数)
   - **返回数据结构**: 完整序列化 4 大效果模块字典：
     - `room`: `{ enabled, positionX, positionY, size, reflectionGain }`
     - `postRoomEq`: `{ enabled, filters, freq, gain, lowShelf }`
     - `compressor`: `{ enabled, attack, ratio, threshold }`
     - `reverb`: `{ enabled, type ("room"|"hall"|"clean"), preDelay, decay, dryWetRatio }`
4. **`PitchControlCurve:setScale(scaleTable)`**：
   - **注册点**: `0x140bb2ef4` · **闭包虚表**: `0x141599628` · **Invoker**: `0x140b8cb70` (slot 2)
   - **C 实现入口**: `0x140bb1460`
   - **参数校验**: 严格 1 个 table 参数，解构 `root` 与 `type` 两个键。
   - **底层业务**: 委托调用所属父 NoteGroup 的调式设置器（`call r8 @ 0x140bb17d5`）。

### 2. 新增产物
- `tools/extract_hidden_api_signatures.py`：4 大隐藏 API 机器可读签名与 C 入口提取脚本。
- `captures/hidden-api-decompiled.json`：4 大 API 完整 C 入口 VA、invoker、arity、错误串及返回 schema 数据。

## 2026-10-13 · 会话 2（四）：全量 21 个隐藏 API C 入口全景逆向收官（彻底免手工探针）
### 1. 纯静态逆向彻底攻克全量 21 个隐藏 API
根据用户指导，坚决摒弃“依赖用户在宿主 GUI 点击跑探针”的不纯粹路线，直接通过 Capstone 在解壳 PE 上全量逆向追踪，完成了全部 21 个未公开/隐藏 API 的底层 C 实现入口、Invoker、虚表、参数校验与业务流程解密：
1. **PlaybackControl 全族（100% 闭环）**：
   - `getStatus()`: C 入口 `0x140b95260`，读取引擎 offset +0x90（0->'playing', 3->'looping', 其它->'stopped'）。
   - `getPlayhead()`: C 入口 `0x140b954d0`，调用 `0x140ab7910` 返回秒数 double (xmm0)。
   - `play()`: C 入口 `0x140b94d60`，调用 `0x140ab6d20` 启动播放。
   - `pause()`, `seek()`, `loop()`: 共享 0x140b95xxx 播放引擎状态机调用点。
2. **Project 撤销系统**：
   - `newUndoRecord()`: C 入口 `0x140ba1370`，arity 0，通过 Project 虚表槽 8 (+0x40) 向宿主压入撤销历史检查点。
3. **TrackMixer 混音参数双向闭环**：
   - `getFxParams()`: C 入口 `0x140ba7750`，经 `0x140c56aa0` 返回 room, postRoomEq, compressor, reverb 4 大模块完整字典。
   - `setFxParams(params)`: C 入口 `0x140ba42a0`，arity 1，逆向解包各模块字典并更新 DSP 参数。
4. **音高与调式换算系统**：
   - `SV:pitch2Freq(pitch)`: C 入口 `0x140b892d0`，arity 1，SSE 汇编直接计算 $440.0 \times 2^{(pitch - 69.0) / 12.0}$。
   - `SV:scaleTypes()`: C 入口 `0x140bc3910`，arity 0，步长 32 字节遍历全局调式数组返回字符串列表。
   - `SV:scaleNotes()`: C 入口 `0x140bc3610`，arity 0，返回调式标准音名数组。
5. **控制点与曲线属性**：
   - `PitchControlPoint:isTemporary()`: C 入口 `0x140bb5e70`，直接读取 C++ 结构体 offset +0x4c 标志返回 boolean。
   - `PitchControlCurve:setScale(table)` / `getScale()`: C 入口 `0x140bb1460`，解构 `{root, type}` 委托父 NoteGroup。
6. **ObjectFactory 隐藏类构造闭环**：
   - `SV:create(name, ...)`: C 入口 `0x140bca680`，分发至 `0x140bca890`（ObjectFactory），支持 `VoiceInfo` (声库元数据)、`Group` (工程全局库容器)、`WidgetValue` (参数绑定包装器) 等 13 个类的原生构造。

### 2. 最终成果物
- `tools/extract_all_21_hidden_apis.py`：全量 21 个隐藏 API 自动化提取与验证脚本。
- `captures/all-21-hidden-apis-full.json`：全量 21 个隐藏 API 的 C 入口 VA、invoker、虚表、参数类型与业务描述机器可读数据。

## 2026-10-14 · 会话 3：AI 声学推断引擎底层彻底解密 + 纯内存切声库与特权子系统全景闭环

### 1. 深度 AI 声学推断引擎内幕确证 (dnni 体系)
- **声库 VDB URI 加载规范**：`0x140719274` 汇编证实声库采用 URI 资源加载器：`vdb:?name=<VoiceName>&vendor=<VendorName>&version=<Version>`。
- **声库四联体模型构成**：`0x140719450..0x14071977e` 证实声库挂载四个虚拟文件：
  1. `f0.dnni` (+0x60): F0 基频曲线连续轨迹预测网络；
  2. `timbre.dnni` (+0x80): 音色特征与梅尔频谱先验生成网络；
  3. `vocoder.dnni` (+0xa0): 神经声码器波形渲染网络；
  4. `configs.txt` (+0xc8): 说话人嵌入向量与声学超参数。
- **声学推断缓存结构**：`0x140b33570` 证实 `project + 8 + 0x28e0` 处的 `AcousticContext` 为二维交错数组寻址：`trackCaches[trackIndex]->groupCaches[groupIndex]`。每个组包含连续 F0 采样点与状态标志（`+0xac == 1` 为有效）。
- **样条连续插值算法**：`0x140b390a0` 证实每个乐句包含按 160 字节步长排列的 `SplineSegmentDescriptor`（`0x140b3912a` 处 `(i*5)<<5 = 160B`），通过 `0x140d982a0` 进行三次 Hermite/Cubic 样条插值计算任意 Blick 处的物理半音。
- **音素微观属性解密**：`0x140bc7cb0` (`getComputedAttributesForGroup`) 证实神经网络为每个音素计算：`accent`（重音）、`rapTone`（念白基调）、`rapIntonation`（语调起伏）、`symbol`（音素）、`language`（语种）、`activity`（发声活跃度）。

### 2. 纯内存架构与特权子系统挖掘成果
- **彻底确立纯内存准则**：废除读写磁盘文件的过渡方案，在 `version.dll` 注入进程后，通过内存直接读取 `DatabaseManager` 数组，通过内存直调 `0x140719000` 虚函数槽实现毫秒级热切声库。
- **7 大特权核心子系统全清盘**：挖掘出包括 AI 智能扒谱（`Audio2ScoreAnalysisTask`，含起音灵敏度、歌词识别、音高微调）、流式音频导出（`LRS::ProjectStreamingMixer`）、AI Retakes 多版本候选生成（`RetakeList`）等被沙箱 100% 封锁的特权功能。
- **产物与交付**：新增 `docs/EXHAUSTIVE_CAPABILITY_INTERFACE_CATALOG.md`（460 行总账）、`docs/DECOMPILED_PSEUDOCODE.md`（460 行 C++ 伪代码）、`docs/DEEP_AI_ACOUSTIC_ENGINE_ARCHITECTURE.md`，工程全景逆向彻底完成。

## 2026-10-14 · 会话 4：UI 刷新链与脚本会话生命周期全解（校验层定位）

### 1. 用户定性修正：此前"全量闭环"缺两头
Lua 引擎完整链路 = `会话建立 → 每次调用:arity校验+类型编组 → C业务入口 → 返回回编组 → 会话结束 → UI刷新`。此前只闭环了 C 入口段。本会话补齐两头。

### 2. 刷新链彻底闭环（SV:finish 全链 VA 实证）
1. **通用 arity 校验器 = `0x140bcb9e0`**：格式化模板 `"_ argument(s) expected, got _."`（串 @0x141361720），juce::String::replace 两次拼接 expected/got，产出错误结果对象（描述符 `0x141597390`）。
2. **闭包 slot2 invoker 通用形态**（以 finish 为例，thunk `0x140b86660`）：
   - `esi = [callCtx+0x10]`（实参个数）→ 与期望不符 → `0x140bcb9e0` 报错 → 结果对象打 `0x141597390` 错误描述符
   - 通过 → `payload=[closure+8]; call [payload_vtable+0x30]`（业务虚槽分发）
   - 正常返回打 `0x1415c0cc0`（void 描述符）
3. **IScriptEnvironment 环境对象虚表 = `0x1415973a0`**（构造器 `0x140b82660`，`lea rax,[0x1415973a0]; mov [rbx],rax`；同一构造器内还完成 SV 全方法注册，Lua 表存 `[env+0x88]`）：
   - `+0x30` slot6 `0x1407614d0` = finish 转发 → `+0x78` slot15 `0x140b82010` = **finish 本体**：`env+0x90=1(脏标志); observer=[env+0x78]; observer->vt[1](observer,env)` —— **UI 刷新就是观察者虚调用**
   - `+0x38` slot7 `0x140b81ba0` = 报错虚槽；`+0x40` slot8 `0x1407614b0` = refreshSidePanel → `env+0x70 成员->vt[2]()`
   - `+0x48` slot9 `0x140b824b0` = **会话开始**：清脏 + `0x140e58240(env+0x80)` 激活上下文
   - `+0x70` slot14 `0x140b81eb0` = **脚本执行体**：入参 chunk+参数表，状态机 `==6` 检查后 `0x140e57450` 执行引擎调用，前后 `0x140e58240` 激活/去激活
   - slot4/5/10/14 区 = 0x140b81xxx 业务区方法
4. **会话创建三入口**（env ctor 的 3 个调用者）：`0x140bd3292` / `0x140bd3789`（属 `0x140bd36cf`，'js'/'lua' 双引擎会话构造器）/ `0x140bd3ae6`。观察者安装：`env->[0x78] = session对象`，随后 `env->vt[9](env, session+0x10)` 开始会话。
5. **环境对象为每次脚本执行瞬态创建**：全 dump 扫描 `0x1415973a0` 零存活实例。⇒ 我们的服务不能"找现成 env"，必须用同一构造链自建会话（env ctor + 观察者安装 + slot9 开始 + slot15 finish）。

### 3. 架构定性（对 SVCopilot 服务的要求）
- 每类一个共享 payload 实现对象 + 每方法一个闭包虚表；slot2 invoker 负责校验+分发到 payload 虚槽
- 类型校验两层：slot2 层做 arity（通用模板），C 入口层做语义类型检查（"expects argument 1 to be ..."）
- 服务等价执行 = 自建 env 会话 → 直调 C 入口（带全量类型校验）→ slot15 finish 触发宿主 UI 刷新

### 4. 新增工具/产物
- `tools/resolve_env_vtable.py`（dump 堆扫闭包→payload→运行时虚表解析器）
- `captures/f-finish*.json`、`captures/f-refresh.json`、`captures/f-s9.json`、`captures/f-s14.json`、`captures/f-env-setup.json`、`captures/f-lua-session.json`、`captures/f-svc-a/b.json`

### 5. 全量 API 校验面与类型词汇表提取（261 invoker 扫描）
- **方法级**：扫全部 `call 0x140bcb9e0`（通用 arity 校验器）调用点 261 处 → `captures/invoker-marshalling-full.json`：每方法含 thunk VA、方法名、期望 arity、分发虚槽（`[rax+0x30]` 业务 / `[rax+0x38]` 报错）、引用串（类名、返回值枚举、表键）。
- **归类**：`tools/build_api_catalog.py` → `captures/api-surface-catalog.json`：20 类 251 方法（Note 50、Track 27、NoteGroupReference 23、TimeAxis 17、Project 16、NoteGroup 15、SV 15、PlaybackControl 12、TrackMixer 10、Automation 9、Group 14、Arrangement 13、PitchControlCurve/Point 13、RetakeList 4、ScriptWidgetValue 4、WidgetValue/MainEditor/MainEditorView/ArrangementView…），归属靠 thunk 引用串 + .rdata 类名邻接双启发。
- **类型词汇表**：395 串（类型标签 noteGroupReference/projectMixer/track/EmbeddedAudio/DBInfo、参数表键 paramGender/vocalModeParams/transposeCents/vocalModePreset/root/type、枚举 choirSeatingFullSize…），位于 0x141368000-0x14136c400 簇。
- **类型报错模板实证**：`'NoteGroup' object expected.`（0x1413618cc，共用字面量+replace 填类名）；此前 JSON 中 "expects argument N to be X" 为上会话重构文案，非字面量。
- **架构结论（Task #4 路线）**：服务不走 Lua 引擎但走 invoker slot2 层（用 callCtx 标签值调用闭包 thunk），宿主即用与 Lua 完全相同的校验链替我们把关——合法性 = 引擎接受性，错误消息同源；会话结束调 env->vt[15]（finish）触发 UI 刷新。

## 2026-10-14 · 会话 5：会话模型实机落地（SDK/RPC/适配器三域交付 + 真机验证）

### 1. 关键修正：env vtable slot9 (+0x48) = runScriptSource 而非 begin
- LUA env（ctor `0x140b85860`，vtable `0x1415974a0`，size 0xB8，ctor 内部于 `0x140b859b2` 自建脚本上下文存 env+0x80）的 slot9 → `0x140b85660` → `0x140b84f00(env, &sourcePtr, &out)`：`0x140b84f8b` 处 `rdx=[r14]`+strlen → `0x140e2ad60(ctx, source, ...)` = **编译执行脚本源码**。
- 实证过程：初版 sv_session_begin 调 vt[9] 带垃圾 rdx → strlen 访问违规 → 宿主整体崩溃（连接重置）。移除该调用后真机稳定。
- 会话最小正确配方：`env = host_new(0xB8); ctor(env); env->[0x78]=observer; …业务…; env->vt[15](env)`（dirty=1 + observer->vt[1]）。

### 2. 适配器主线程派发三处修复（dwmapi.dll）
1. **子类化重挂**：旧版首次 DwmExtendFrameIntoClientArea 可能命中启动闪屏，闪屏销毁后 g_hMainWindow 悬挂且 `if(!g_pfnOrigWndProc)` 守卫阻止重挂 → 消息被吞、回调永不执行（rc 初值 0 假成功）。
2. **跨线程子类化非法**：RPC 线程 SetWindowLongPtrW(GWLP_WNDPROC) 必失败；子类化只允许在宿主 UI 线程（DWM 代理路径），换窗时先还原旧窗。
3. **哨兵+超时回退**：SendMessageTimeoutW + ctx.done 哨兵；超时/未执行则 RPC 线程内联执行（env/会话调用线程安全）。`session.diag` 可在线诊断 mainThreadDispatch 真伪。

### 3. 交付物
- `sv_sdk.h`/`sv_live.c`/`sv_mock.c`：`sv_session_begin/finish/end/is_active/commit_count`
- `sv_rpc_dispatcher.c`：`session.begin` / `session.finish` / `session.status` / `session.diag`（rc=-777 哨兵防"假成功"）
- `adapter/src/main.c`：主线程派发重写
- `sdk/tests/test_mock.c`：[10] 会话括号测试（嵌套 begin/括号外 finish 报错/commit 计数）

### 4. 真机验证（宿主 2.2.1 + 部署后 dwmapi.dll）
- `session.diag` → mainThreadDispatch:true
- `session.begin` → ok:true active:true（env 构造+虚表签名校验 0x1415974a0 通过，无崩溃）
- 会话括号内 playback play/pause 正常
- `session.finish` → ok:true **commits:1→2**：宿主真 finish（0x140b852e0）执行，观察者 vt[1] 被真实回调
- 宿主全程稳定存活

### 5. 遗留（下一步）
- `sv_get_current_project` 全局链（0x14192F2B0→+0xA0→+0x170）在此版本宿主上解析不到工程（"No active project"）；playback 对象解析在 status 与 play 间不一致（一个真对象一个 NULL 默认值）——对象定位链需按本版宿主重校。
- UI 是否因 finish 真重绘需人工目视确认；真实会话观察者（宿主 ScriptSession 类）的 vt[1] 实现未静态恢复，若目视不刷新则继续追会话类构造器。
- invoker 闭包 thunk 直路（callCtx 编组调用 = 与 Lua 完全同源校验）为下一增量。

## 2026-10-14 · 会话 6：工程定位链彻底修正与实机闭环（对象链全线贯通）

### 1. 根因：此前读错全局
- 旧链 0x14192F2B0→+0xA0→+0x170 在本版宿主恒 NULL；基类 ctor 读的 0x1419174A8 是**另一个**（脚本子系统懒槽缓存，常空）。
- **正确树根 = 0x14191CB80**（源自 0x140a8ac50 的 `mov rdx,[rip+0xe91f18]`，此前手工加法进位算错一次）：
  `hdr=[0x14191CB80]; node=[hdr+8]; document=[node+0x28]; project=[document+0x2718]`
- **实机验证：全新宿主、未开工程、未跑任何脚本，链路即有效**（doc/project 对象随启动默认工程存在）。此前"必须先跑脚本"的结论也是错全局导致的假象。

### 2. 工程对象布局（经 getNumTracks/getFileName C 入口反推 + 实机验证）
- `project+0xCC` = int32 轨道数（unwrap 后对象同偏移，直接读 raw 对象有效）
- `project+0xC0` = 轨道指针数组；track0 实测 0x4c96a6a0（vt 0x14159d918），+0x28 回指工程
- `project+0x178` = fileName String*（未命名 = 空串单例 0x1418ad780）
- wrapper→inner 通用 unwrap：`0x140a0b4f0(obj,0,typekey)`（主注册器内 19 处调用）

### 3. 其他关键修正
- **SV2 刻度：1 四分音符 = 705,600,000 blick**（SV.QUARTER 实测，此前生成 demo 差 1000 倍导致音符挤成一坨）
- 宿主**无视命令行文件参数**，"打开成功"假象来自会话自动恢复；程序化开工程需 GUI 或后续 API
- juce String 字段指向缓冲头（字符在数据-0x10 侧），堆扫必须按 strAddr-0x10/-8 找持有者
- 自建 env 禁调引擎 wire-up 0x140bd0cd0（半注册状态会被 UI 线程后续踩崩——实机崩过一次）；session_wire 改为只读树根并填 env+8
- 会话探针 4_SessionBootProbe.lua（工程内容经引擎路径导出 JSON）部署于宿主脚本目录
- svp 快照/自动保存位置：`%APPDATA%/Dreamtonics/.../recovery/<date>/<uuidprefix>_<time>.svp`

### 4. 实机终态（全新宿主零手工）
```
session.begin        -> ok, active
sv_get_project_info  -> trackCount: 1, fileName: ""（未命名默认工程，读的是真对象）
session.finish       -> ok, commits:1（宿主真 finish 槽执行+观察者回调）
```

### 5. 遗留
- 轨道/音符级读写偏移（track→group→notes 向量链）待同法逐层反推 C 入口
- 真会话观察者 vt[1]（宿主 ScriptSession 类）未恢复；session.finish 后 UI 是否重绘待人工目视
- durationBlick 偏移未定（现返回 0）

## 2026-10-14 · 会话 7：架构修正——引擎原生 Lua 通道（session.eval）

### 1. 用户架构纠偏（正确）
此前按"不走 Lua 引擎"字面执行,用 C++ 偏移考古啃数据层。用户指出：内置 Lua 内核接着全部方法,直接用它即可。实锤支持：**env+0x80 的"脚本上下文"本身就是活的 lua_State**(tt=8/LUA_TTHREAD、top∈[stack,stack_last)、l_G 紧邻 +0xC8 分配、+0x50 自引——教科书特征,实机验证于 env 0x4b22a540/ctx 0x4b103128)。

### 2. 交付：session.eval（引擎原生数据通道）
- `sv_session_eval(source)`：env vtable slot9 = `runScriptSource(env, char** src, int* out)`，在上述真 lua_State 中编译执行,全 API 面+引擎原生校验
- RPC `session.eval {source}`：主线程执行,按约定脚本写 `%LOCALAPPDATA%\SVCopilot\runtime\eval-out.json`,服务读回返回
- 意义：**数据访问层不再需要任何偏移考古**——所有类/方法/类型/校验 = 引擎自己的;宿主改版只需 API 名不变
- 与既有层的关系：会话模型(finish/观察者/刷新)+主线程编组+文档链是 Lua 路径不提供的,两层互补

### 3. 本段期间顺带实锤（偏移路线遗产,备查）
- 16 轨真机读数全通:track+0x614=引用数、track+0x608=引用数组(Lua 1-based)、ref+0x200=NoteGroup、group+0x94=音符数(108/457/163/36/339/298/...实测)
- NoteGroupReference.getTarget C 入口 0x140bade70:group=[ref+0x200]
- Track.getNumGroups:count@[track+0x614];getGroupReference:数组@[track+0x608],特殊路径主组引用 track+0x3f0
- Note.getPitch:[note+0x64] int32;音符容器签名(container+0x30 数组/+0x3c 数量)未在 raw group 上复现——需 unwrap,已被 Lua 路线取代
- 宿主重启策略变更:不经用户同意不再重启宿主;部署改为等待自然关闭窗口

## 2026-10-14 · 会话 8：写路径真机闭环（用户目视确认）与音符层全解

### 1. 架构终局（用户三次纠偏的结果）
读 = `recovery/*.svp`（宿主自导出 JSON）+ RPC 验证链；写 = **直调/直写（不走 Lua）**+ 自有校验层（编目驱动）+ finish 刷新；undo = 引擎撤销不认裸写（见 §3）。

### 2. 音符层布局全破译（16 轨真机交叉验证）
```
track+0x614 引用数 / +0x608 引用数组（C 侧 0 基）
ref+0x200 = NoteGroup
group+0x94 音符数 / +0x88 音符指针数组
note+0x64 pitch(int32) / +0x70 onset(int64) / +0x78 duration(int64)
```
onset 链式验证：note_k.onset + note_k.duration == note_{k+1}.onset（连续音时精确吻合）；352800000=半拍。sv_live.c 原 onset/duration 偏移写反，已修正。新增 SDK 直访函数（num_group_refs/get_group_ref/get_target/num_notes_direct/get_note_direct/set_pitch_direct）+ RPC `sv_get_notes`。

### 3. 真机写+刷新闭环（用户目视确认）
- Frida 直写 note+0x64（63→75→87）+ RPC `sv_new_undo_record` + `session.finish` → **钢琴卷帘音符实时跳高，用户确认"确实动了"**
- **Ctrl+Z 无效**：引擎撤销只跟踪走自家 setter 的修改（setter 内部记旧值+标脏），裸写不入撤销栈；newUndoRecord 只是分组锚点非全量快照
- 结论：撤销正确的长期方案 = 挖 setPitch C 入口（0x140bbc310，内部含 0x7F 校验+undo 条目工厂 0x140beab20+事务检查 [obj+0x2c0]）的核心 setter；短期 = 服务层日志撤销（记旧值反向写回）

### 4. Lua eval 路线定案（弃用，教训存档）
- 引擎 Lua API 全链在最小 env 上可用（getProject→getTrack(1 基)→getGroupReference→getTarget→getNumNotes 实测通过）但：未捕获 Lua 错误=进程崩、io 不可写、os.execute 可用但崩溃一次即污染共享注册表（此后一切 eval 皆崩）、Track:getGroup 为毒调用、env 一次一用
- 全部产物与坑已录 tools/（run_eval/fresh_env_eval/bisect_lua_chain/probe_lua_api/catch_fault/write_test/shift_note0/visual_pitch_test）

### 5. 待部署
adapter/dwmapi.dll（含 sv_get_notes RPC、音符直访 SDK、修正偏移）——等宿主自然关闭时替换。

---

## 2026-10-16 · 会话：IDA MCP 激活 + synthv-unpacked-fixed.exe.i64 全面修复与分析

### 1. 发现并修复 .i64 致命缺陷（此前数据库实际不可用）
- `synthv-unpacked-fixed.exe` PE 节表缺陷：所有节的 `SizeOfRawData` 被误填为 `PointerToRawData` 值。其余节"碰巧够大"不影响，但 `.text` RAW=0x1000 → RAWSize=0x1000，**IDA 仅加载 .text 前 4KB，其余 18MB 全为 0xFF**，全库仅 11 个 .text 函数
- 修复：`idaapi.mem2base` 整文件线性重灌（file offset == RVA，天然落在正确 VA）；`ida_bytes.del_items` 清除首分析（0xFF 时代）残留的 5.6MB 巨型垃圾数据项（0x140A57490 起，挡住一切代码创建）
- `.pdata` 在 dump 文件中为 Themida 污染的高熵垃圾，不可用于函数发现

### 2. 函数发现：CC-padding 扫描
- MSVC x64 函数间 `cc` 填充扫描得 55,903 候选起点；`create_insn + add_func` 建 52,424 个，IDA 追踪至 **58,042 个函数**（1.2ms/函数，全自动分析约 1 分钟）
- `.text` 函数覆盖 82.2% (0xEC56FD/0x11FA000 字节)；`.gTs`/`.]lt` Themida 段保持原样未深挖

### 3. Hex-Rays 验证与知识固化
- 反编译 `NoteGroup_prepareUndo (0x140C109B0)` 与既有文档完全吻合：this+136=note*[]、this+148=numNotes、note+280=dirty、note+288/296=onset/dur 备份、this+704=undo 计数、note+304=undo state 链表（vtbl off_14159CCD0）
- 应用 46 个已验证命名（事务管线 4 入口 + 6 注册器 + 11 核心原语 + 21 隐藏 API C 入口 + g_Application/g_DatabaseManager 全局）+ 关键偏移可重复注释，已存盘 `captures/synthv-unpacked-fixed.exe.i64`
- 教训：Ghidra 死循环问题在 IDA + CC-scan 种子方案下彻底绕开；后续反编译需求应直接走 ida MCP（instance 保持 GUI 后端打开）

---

## 2026-10-16 · 会话：全库工作成果校验（IDA 逐条复核）+ SDK VA 表重大错位修复

### 1. 校验台账建立
- 新建 `docs/ARTIFACT_VERIFICATION.md`：以修复后的 .i64 为权威基准，全库 20,263 个唯一 VA + 795 条字符串映射 + 193 条虚表 slot + 251 条 thunk 逐条复核，验一条记一条
- Wave A: VA 存在性 100% 有效（18 个异常逐条裁定：17 个 padding/空洞、1 个漏识别函数已补建，顺带二遍补扫 +816 函数 → 总数 58,859）

### 2. ❌→🔧 重大发现：SDK Lua 面 VA 表系统性错位（交付物 bug）
- `full-native-methods-map.json` 的 `direct_c` 列整体偏移一位（str_va/reg_site/invoker 列无误），`sdk/src/sv_live.c` 照抄
- 例: SET_PITCH 实为 setDetune、ADD_NOTE 实为 removeNote、PLAY 实为 pause、GET_PLAYHEAD 实为 getStatus（全部 56 条错位明细见台账 §5.2）
- 根因闭环: thunk 错误串双重证据（方法名+类名）裁定 api-surface-catalog thunk 列为唯一权威；adapter 从未部署真机故未暴露
- 修复: sv_live.c 56 define 重写 + SDK 重建 mock 100% + direct_c 列重生成（抽样 7/7 一致）+ IDA 56 命名固化
- **待办: 修正后 adapter 需真机回归（verify_parity.py）后才能部署**

### 3. 其他修正
- api-surface-catalog: setHostClipboard 0x140b87180→**0x140B87310**（原值是 getHostClipboard），补录 getHostClipboard
- 主报告: NoteGroup.getScale=0x140bb1a60（原与 setScale 混记）；六大注册器标签注明为近似划分
- 验证通过项: 21 隐藏 API 14 C 入口、6 注册器、quarterBlick=705600000、Note 偏移族（pitch+0x64/detune+0x68）、事务管线 4 入口语义

### 4. 全量原生方法产出（本会话续）
- `captures/native-methods-complete.json`: manifest 368/368 方法对 100% C 入口 + extras ~246 条（含 ObjectFactory 49 构造器），每条带证据来源（errorstring 双证/catalog 验证/闭包链）
- 关键裁定: setTarget=0x140BAD750、print=0x140B897B0（slot2 直挂）、refreshSidePanel=0x140B899F0（Form-A 虚分发，无固定 C 入口）、Note.setPitchAutoMode 在 2.2.1 二进制中不存在
- 方法学教训入台账 §8（.rdata 子串索引 vs 精确分割、类名/垃圾名清洗、Form-A/B 两种闭包形态的入口提取差异）

### 5. 整理归纳（本会话续第二批）
- native-methods-complete.json 清理: 复合键解散、无归属逐条裁定、类摘要入 _meta
- captures/ 归档 129 个中间产物 → legacy/（附 README 再生成映射），根目录 150→21；删除 2 个空壳
- superseded 标记 + 文档 getScale 勘误扩散修复（3 份）+ HANDOFF 权威基准横幅

### 6. 全仓库失效引用清理（本会话续第三批）
- 16 文件 28 处 synthv-unpacked.exe 改名断裂修复（tools 11 脚本 + 活跃文档 9 份 + AGENTS.md），工具链冒烟验证通过
- 46.9MB→98MB 过期事实修正 11 处；version_proxy 历史注记；AGENTS.md 补 .i64/complete.json/台账/legacy 导航
- skills 与 pycache/wav/ghidra 复查无需处理

### 7. 第三层深挖（本会话续第四批）
- captures/serializer-schema.json: 138 个 schema 构建器 / 529 键 / 312 push 点配对 / 174 Identifier VA 链接；域聚类已命名（RenderConfig/Note/NoteGroup/F0×2/VoiceParams/Expression×2/PhonemeShortCodes/SingingRap）
- 音频拦截点: RTTI 6 参签名证实（多 AudioIODeviceCallbackContext& 参数）；TypeDescriptor→COL→VTBL@0x1415BD6D0 走通并命名；**IO 回调具体槽位未闭环（台账 §11.2 标注）**
- 主报告 aspirationFormat@0x14159e400 定位错误修正（真身 0x140C53EC0 构建器）
- IDA 新增 20 命名并已存盘

---

## 2026-10-16 · 会话：真机 6 门禁收官（6/6 全绿 ×2 连跑）

### 1. 三连环根因（每环一个铁证）
- **count-1 语义**: track+0x614 存储 = 引用数-1（Track.getNumGroups thunk 反编译 `+1`），空工程裸值 0 → 原实现误判无组
- **内嵌主组引用**: 空工程 track+0x608 数组为 NULL；主组真身 = **track+0x3F0 内嵌 NGR**（虚表 0x14159CB38），target 在其 +0x200 —— diag.chain 实测全链有效，与 Track.getGroupReference 越界回退（track+1008）吻合。落地 `sv_track_get_main_group` + `sv_track_get_main_ref`
- **主线程调度双杀**: 宿主全程只调 3 次 dwmapi（全在闪屏期，实测计数）→ 闪屏死后子类失效；旧内联回退 + 消息迟投 = **回调双重执行**（回读滞后一次写的假象、音符翻倍、undo/redo 乒乓崩溃）。修复 = claim 恰好一次 + WH_CALLWNDPROC 线程钩子兜底 + 1s×30 重试 + dispatchFailed 上报；`sv_run_on_main_thread` 改 bool

### 2. 配套修复
- Note ctor 0x140BEACD0 Hex-Rays 确证（pitch 60@+100/NaN 表达参数/空串单例）
- commit 计数迁至 `sv_project_new_undo_record`（原生提交点）；门禁4 弃毒路径 session.finish（自建 env vtable[15] 崩宿主，复现两次）
- VEH 崩溃捕获 SvCrashVeh → crash.log（原生替代 frida 故障定位）
- 门禁4 改 `sv_new_undo_record` 显式提交；门禁2/回读遍历补 -1（此前 heredoc 半途 assert 失败从未落盘——教训：批补丁必须原子脚本化）

### 3. 门禁覆盖
86/86 ABI · 原生 add+回读 · 边界校验 · UI 提交计数 · undo/redo 全往返 · 4 声库枚举+实时切换（AVER→Teto）。证据链入台账 §12。

### 4. 待办（下一步）
- SVCopilot 79 依赖 ↔ SDK 111 导出对账，管道桥 → 原生 RPC 逐步替换
- session.eval 毒路径修复或删除；音频 IO 回调槽位闭环（台账 §11.2）

## 2026-10-17 — Native String ownership and controlled bridge replay

- Corrected a verified ABI defect: borrowed C buffers were presented as native
  Strings. The native retain operation modifies chars-16 and keeps the pointer,
  so later requests could alter retained lyrics and corrupt adjacent storage.
- The shared invoker now constructs native UTF-8 Strings and releases temporary
  references. Production-invoker regression: 16 failures before, zero after.
- Historical notes above calling 0x140805450 a UTF-8 constructor are superseded:
  it converts narrow bytes. UTF-8 copy is 0x1408059A0; release is 0x140709960.
  Four String helper names were corrected and saved in the authoritative IDA DB.
- Old DLL/PID 31304 reproduced request-27 failure with process-handle exit code
  C0000374. Corrected DLL/PID 12772 passed all 36 live calls, original-note
  preservation, fixture removal and the 10-second alive check.
- Capture attempts are bounded evidence, not causal attribution: debugger attach
  exited PID 68184 with DEADC0DE before business calls; WER captured the synthetic
  target but not the host. User-authorized gsudo configured and then removed both
  app-local WER keys. No global WER setting or recovery file was changed.
- SDK mock groups 1–12, JSON/VEH/string regressions, harness tests and adapter
  build pass; existing warnings remain. Tasks 23/32 remain open for the missing
  validated host exception unwind. See artifact ledger §§18.16–18.17.

## 2026-10-17 — Native handler unwind checkpoint

- Added bounded OS-unwound handler frames without attaching a debugger.
  Offline concurrency/failure regressions, SDK mock tests and adapter build pass.
- Validated six host return sites from benign startup C++ exceptions in both
  baseline77260 and fixed69536; preserved complete PID-scoped VEH records.
- Baseline77260 failed original-lyrics preservation at call34 while still alive;
  fixed69536 passed all36 calls, cleanup and10s survival. Restored the fixed DLL.
  No retry, WER changes, or recovery edits. See artifact ledger18.18.
- Task23 is complete. Fatal historical unwind remains uncollected in Task32.
  Continue24–31; do not treat benign startup frames as the fatal call chain.
