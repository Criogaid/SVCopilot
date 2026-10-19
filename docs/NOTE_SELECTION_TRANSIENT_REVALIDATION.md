# Note 选择暂存、移动与提交核验

适用 Synthesizer V Studio 2 Pro 2.2.1/build131585。证据根目录：`captures/revalidation-20261018/note-selection-transient-v1/`。本批完成旧 Note selection 记录的无 hook 独立核验，完整 ABI 目标仍 active。

使用原样例字节一致副本、track6/ref1 的12Note组。按未修改 SVP 计算足够间隔的目标，实际为 Note3和Note11；分别选择单个和两个。仅通过官方 selectNote 及宿主原生 non-resize prepare／move／commit 修改模型；没有 Frida、hook、输入模拟或原始字段写入。

## 静态证据和有效签名

`static-v2` 为39个完整函数、11张表；`static-replay-v2` 为84检查和50段 loaded immutable byte gate。重新核对源码、IDA字节和原始 unpacked image。已有 catalogue 的 Note／selection getter、selectNote 等闭包直接从表slot2追到唯一 BODY；没有增加重复目录映射。

| ABI | 有效调用形态 | 结论与范围 |
| --- | --- | --- |
| BFAE90 prepare | ignored-return(NoteSelection*,uint8 flag) | 官方 caller 提供 selection+38、flag0；两实机 bracket 通过 |
| BFA7F0 move | ignored-return(NoteSelection*,int64 dt,int32 dp,reserved R9,Ref* fifth) | 第五实参读取实际Ref，R9入口home不作为有效输入；4次正向移动通过 |
| BFAD20 commit | ignored-return(NoteSelection*) | 每选中Note走C104F0(index,-1,1)，2次commit、4undo、2redo通过 |
| NoteSelection+38／+44 | owned complete originals array／int32 count | 312B stride、与实际Note及undo clone分离；commit后仍保留 |
| NoteSelection+48／+50 | optional adjacent Note pointers | commit静态支持；16个实机phase均NULL，未覆盖相邻裁剪 |
| Note+130 | host-owned undo clone | 9个active记录、真实Note RTTI、原值、同一clone跨两次move |
| Note+118／+120／+128 | time active flag／saved local onset／duration | active时保存SVP原值，commit清flag；inactive存储本身不代表snapshot |

函数返回在 caller 侧忽略；没有将遗留反编译的 double／int64 返回类型当作证据。函数类型和新原值/相邻字段常量集中在 `sv_layout.h`，每项旁有状态、证据和未覆盖范围。

prepare(flag0)先逐Note执行真实Group undo准备，再清理和重建完整Note原值副本。flag1会额外把canonical duration写0，本批未调用。move根据原值副本的onset/pitch计算新值、发宿主D9B120描述符；参考Ref用于工程时间边界，另有受偏好影响的相邻音符裁剪分支。采用足够空隙的正向小delta，未把UI风格clamp视为公共C setter拒绝合同。

静态复算v1的工具误期望 caller 使用ADD而实际是LEA，并含若干错误寄存器期望；v2按实际指令修正，失败原件保留，无错误ABI实机调用。39函数中的父GUI controller和allocator/copy/destructor helpers只作静态取证；直接实机调用的是经过核验的三个Note子控制函数。

## 实机读取与事务

`live-v1` 为5个native终态／33RPC／622控制器检查；`replay-v2` 独立3088检查。两个场景各8个GUI phase：selected、prepared、moved1、moved2、committed、undo、redo、restored。共667个实际官方方法调用，192份全部12Note记录、576个官方Note getter值和576个实际C值。

| Phase | 选中Note的canonical | 官方getter／实际SDK | Group Note pending | History／dirty |
| --- | --- | --- | --- | --- |
| selected | SVP原值 | 原值 | 0 | 0/0 clean |
| prepared | 原值 | 原值 | N | 0/0 clean |
| moved1 | onset+16、pitch+1 | 原值 | N | 0/0 clean |
| moved2 | onset+32、pitch+2 | 原值 | N | 0/0 clean |
| committed | onset+32、pitch+2 | 新值 | 0 | 1/1 dirty |
| undo | 原值 | 原值 | 0 | 1/0 clean |
| redo | onset+32、pitch+2 | 新值 | 0 | 1/1 dirty |
| restored | 原值 | 原值 | 0 | 1/0 clean |

N为1或2；第二次move相对原始副本，未累加到+48/+3。6份canonical/onset和pitch与公开读数不同的记录明确证明临时态读取分支。未选中Note始终与SVP相同；duration本批不变。selected wrapper、原生selection Note*和当前Group的实际C Note相同；选中getter的time/pitch也遵循snapshot可见性。

9个active clone和time记录对应真实选中Note：clone为不同的typed Note对象，canonical字段保持原值，跨两次move地址相同；保存的local time与源文件一致。官方 hasUnfinishedEdits 在6个Note pending phase为true，另10个为false。Group child-snapshot和Track pending计数、相邻指针始终0；自动化4点及所有选择点集保持未修改。

原值数组是独立的宿主缓存。commit／undo之后仍有1或2份312B副本；第一次场景完成并native重载样例后，pair的selected phase仍保存上次的1份原值，尽管所有model pending／clone／active flag已清。这是实测行为，不能用缓存count判断pending。prepare会合法清理并重建该数组。helper-v1/v2均只构建、未运行；v3在实机前移除“缓存必须空”的过强准入，保留真正pending/clone/flag检查。replay-v1的初始fresh-cache条件对此批原始证据有效；v2也允许初始合法inactive缓存，并要求下一场景保留的缓存与上一场景原始记录逐字一致。两份复验均3088通过。

每场景一次undo撤销整组Note更改，redo重现，再undo还原；最终clear只在官方unfinished=false之后执行。导航恢复、真正owner释放、owned session finish后，各自通过内部GUI方法重开原样例副本。完整捕获的model/current/history与baseline相同，最终history0/0 clean。源工程和副本SHA256均保持 `577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。

## 持久化与范围

39条IDA注释保留旧内容追加，经MCP save并全部读回，IDB SHA256 `3b5f0ec943c2d616b7db45e06f07e86a0eb8ecc22f579358edcd628f1a0dbd41`。新layout声明未改变现有产品消费者的输出：13个消费者分别预包含旧／新layout的完整优化汇编逐字一致；完整native regressions、guard self-test和guard通过。产品没有重建或部署，所有既有build输出哈希保持。新native probe以C11/O2/Wall/Wextra/Werror构建，exact PID/path/FILETIME加载、运行、卸载，无挂起操作或残留probe。

宿主仍PID64984、FILETIME134368819959163195，owner为`factory-arity-v1/deployment-v1/report.json`，最新reference为本批`live-v1/report.json`。`host-after-v1.json`：inactive/commits62（初始56；owned session完成次数与model history区分），无probe、10秒存活，source/copy/adapter/archive及其它build输出保持。inventory-v1为17源／504layout定义／173VA／66函数指针词法命中，owner外数字地址0、字节不符0；这些计数不是全ABI通过证明。

未覆盖flag1 resize、改变duration、负delta及clamp、越界pitch、偏好相关adjacent trim、失效对象/并发寿命、完整GUI父控制器、逐free/observer完整投递、实际重绘或音频。下一项从剩余layout消费者与这些实质分支继续，完整goal active。

维护入口：`tools/extract_note_selection_transient_ida.py`（IDA MCP）、`tools/verify_note_selection_transient_static.py`、`tools/build_automation_probe.py --note-selection`、`tools/probe_note_selection_transient.py`、`tools/verify_note_selection_transient_live.py`、`tools/annotate_note_selection_transient_ida.py`。再次实机执行前重新确认所有权、当前fixture和部署身份，所有输出使用新的captures目录。
