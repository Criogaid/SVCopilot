# Selection 读取独立核验

适用 Synthesizer V Studio 2 Pro 2.2.1/build131585。证据根目录：`captures/revalidation-20261018/selection-reads-v1/`。完整 ABI 目标仍 active。

本批从原始指令重新确认官方选择对象、音符和自动化点集读取，再通过官方选择方法建立受控场景。未使用 Frida、hook、模拟输入或原始模型写入。源样例和字节一致副本均保持 SHA256 `577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。

## 已通过的范围

`static-v2` 提取 35 个完整函数、13 张表；`static-replay-v1` 为 115 检查和 57 段实机不可变字节准入。所有闭包均以 closure+8 调用 BODY `(env-cell, Var*out, CallContext*) -> out`。已有生成目录提供表和 arity，本批没有增加重复映射。

| 官方方法 | Arity／真实返回 | 新核验范围 |
| --- | --- | --- |
| MainEditorView.getSelection | 0／owned OBJECT | raw 等于 editor+C8，实际主虚表 14159D2A8 |
| getSelectedNotes | 0／owned ARRAY of OBJECT | 空、Note0、Note0/2、重复、取消、clear、混合选择 |
| getSelectedPoints | 1／owned ARRAY of INT64 | 空、2、重复2、4、取消后3；值为 blick 键 |
| hasSelectedNotes | 0／BOOL | 与实际 Note 数组一致 |
| hasSelectedContent | 0／BOOL | Note-only、point-only、mixed 与 empty |
| hasUnfinishedEdits | 0／BOOL | 曲线无位移 stage／commit 的 false／true／false |
| selectNote | 1／VOID | 当前 Group 中的 Note0/2；重复保持唯一 |
| unselectNote | 1／BOOL | Note0 被取消，返回 false |
| clearNotes | 0／BOOL | Note2 被清空，返回 false |
| selectPoints／unselectPoints | 2／VOID | 正确 ARRAY 准入、输入保持、实际4→3 |
| clearAll | 0／BOOL | 无 pending 时清空1Note/3points，返回 false |

`live-v2` 三个 native 终态／21 RPC／434 控制器检查；`replay-v2` 独立 618 检查。15 个 GUI phase、89 次 selection 方法调用、30 个真实 getter ARRAY；5 个非空 Note 数组、6 个非空 point 数组和一个 unfinished=true。目标是原样例 track6/ref1 的12Note、4点 mouthOpening 组。Note wrapper 与原生 Note-selection 数组和实际 C Note 指针相同；C 读取 pitch/onset/duration/lyrics 与未修改 SVP 一致。原生 point-set 的 ParamID8、空 suffix 和 int64 键列表逐项匹配官方结果及文件中的预期键。

输入借用真实32B ARRAY 布局和 INT64 children。静态证明 BODY 只逐个复制/转换/清理 children，并自行构造宿主管理、交由 core 消费的 key buffer；探针不向 core 提供借用 buffer。每次真实 tag40 RTTI 准入通过，调用后外层和 children 逐字节保持。真正返回的 ARRAY／OBJECT 才进入 native cleanup；子值在父 owner 释放前读取。未声称逐次 free 或任意 copy/escape 已获证明。

## 观察到的语义

unselectNote、clearNotes、clearAll 的 BOOL 表示是否提交了编辑，不能作为选择是否改变的判断。本批没有 pending Note 编辑，这三个调用均返回 false，但 getter 和原生容器确认选择已改变。

hasUnfinishedEdits 的官方虚调用到主表 slot10。新静态证据重新确认 BF9410 的 Note+118 检查及尾调用 BF9310；后者解析 selection+180 weak handle 并检查当前 Group 曲线的 selected tree count+68。15 个 phase 的 token alive／cell 解析均等于实际 C current Ref。本批只实机验证 Automation pending 分支。

使用已独立核验的 Automation core stage／commit，输入原有首末两键且不做位移。stage 后四树与文件预期一致、unfinished=true、history0/0；commit 后四树恢复、unfinished=false，但仍产生真实 action，history1/1 dirty。实际 C undo 后1/0 clean，模型点值始终不变。这里的 no-shift 不是“无事务”。

commit 通知会清空该曲线选择列表。本批并未调用完整 GUI 选择 controller。`live-v1` 的后续 phase 名称 points4/points3 原为意图；只添加旧 complement 后实际为2点，取消缺失首键后仍2点。`replay-v1` 独立618检查将其标为 `passed_partial_raw_selection_reads`，保留原始证据和覆盖缺口。`helper-v3` 显式重新选择全部4键，`live-v2/replay-v2` 才覆盖实际4→3。

getSelectedPoints 使用763550 lookup/ensure，静态可为缺失 ParamID 分配32B set，故读取并不保证无内部副作用。本批所有目标 set 已存在，getter 前后容器完全一致；未实机测试缺失-set 分配。clearAll 可提交 pending，所以只在本批创建的 pending 已 commit/undo 且官方 unfinished=false 后清理。

## 工具、恢复与持久化

`helper-v1` 因 C misleading-indentation 在 Werror 下编译失败，未调用宿主；原件保留。`helper-v2` 成功运行首轮，`helper-v3` 仅修正四点场景。所有 DLL 通过 exact PID/path/FILETIME 控制器加载、运行并卸载，绝对 helper 路径、未完成远端调用禁止重试。

两轮各自完成原导航恢复、真实 owner 清理、owned session finish，然后内部 GUI 方法重新打开原样例副本。完整捕获的 model/current/history 与 baseline 相同，最终 history0/0。宿主 PID64984，FILETIME134368819959163195；owner 为 `factory-arity-v1/deployment-v1/report.json`，最新 reference 为本批 `live-v2/report.json`。`host-after-v1.json` 为 inactive/commits56（本批初始50；两轮 session 完成计数各+3，与模型 action 数区分）、无 probe、10秒存活；source/copy/products 哈希保持。

layout 的相关字段、虚表、未完成判断和选择 core 旁已追加本批范围注释。35条 IDA 注释保留旧内容追加，经 MCP save 后全部读回；IDB SHA256 `93c9b793b0b1e8f585e8e5c47654903cee1c92acbd8661df0ecf4c6e81f9c1f7`。词法 inventory-after：17源文件、499定义、173VA、63函数指针命中、owner外数字地址0、字节不符0；这些统计不代表所有 ABI 已通过。

产品仅旁注，`product-source-v1` 确认13产品消费者+layout与236ea2a代码 token一致，复用上一里程碑完整汇编等价证据；无产品重建部署。完整 native regressions／guard 结果见 `checks-v1`。新 native 诊断以 C11/O2/Wall/Wextra/Werror 构建。

未覆盖任意对象或参数拒绝、非整数转换、巨大列表、Note/pitch pending、选择其它内容类型、缺失-set 分配、完整 GUI drag controller、跨窗口/失效 token/并发寿命、逐 free、实际重绘和音频。下一项继续剩余 layout 消费者和读取矩阵。

复现入口：`tools/extract_selection_reads_ida.py`（IDA MCP）、`tools/verify_selection_reads_static.py`、`tools/build_automation_probe.py --selection`、`tools/probe_selection_reads.py`、`tools/verify_selection_reads_live.py`、`tools/annotate_selection_reads_ida.py`。所有输出必须使用新的 captures 目录；实机调用前重新确认归属和当前 clean 样例状态。
