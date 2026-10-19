# C ABI 独立复核：先读

**2026-10-19：固定Note属性输入实机准入。** `note-attributes-v1/input-static-replay-v1`64检查确认32B原生Array专用vtable/RTTI、slot40及selected String/double/bool签名，常量/类型与限定旁注已集中layout。`input-admission-live-v1`精确自有PID66412完成7次加载/运行/卸载，五种固定full/Unicode/sparse/empty-array/empty-object输入；独立raw replay-v3的311检查确认9 typed字典、3数组、33数值/4bool/4String转换及调用方借用输入保持和自有引用清理。完整捕获模型/history/current/session保持，未调用属性setter或修改模型；不证明任意schema/native数组copy/escape/通知/undo。4条IDA注释保存4/4读回；收尾inactive/commits5、无probe、源/副本/DLL哈希及10秒存活。失败原件保留；详情 `docs/NOTE_ATTRIBUTES_REVALIDATION.md`，完整离线回归及最终冻结以input-checks-v1/input-checkpoint-v1实际report为准。下一项官方属性setter/读回/undo与恢复，完整目标active。

**2026-10-19：Note属性setter静态复核。** `note-attributes-v1/static-replay-v2`106检查重新确认get/setAttributes绑定、12个scalar/String字段及phoneme数组布局和事务调用点。八个顶层数值直接slot+20→float32，不混同phoneme有限值position/activity0..1、strength-1..1的BODY范围处理；tag+0A不是严格类型身份。attached路径有parent/pending检查、prepare、BEA700通知及commit，不能据此宣称通知完成或undo通过。layout定义旁已补STATIC ONLY，2条IDA旁注保存读回。仅只读host审计inactive/commits5、无probe、哈希及10秒存活；无setter调用、模型修改、产品构建部署。已有451/12正常读取范围沿用，下一步固定输入准入再setter/undo；详见 `docs/NOTE_ATTRIBUTES_REVALIDATION.md`。完整目标继续，最终冻结依note-attributes-v1/static-checkpoint-v1实际report。

**2026-10-19：音阶非零根音扩展。** `group-roots-v1`静态194检查从IDA原字节解出12个根音名称及顺序索引，同一vector被parser/getter使用。沿用90157fe已部署产物，在PID66412／FILETIME134368673029754368上另完成140次official读取、5个native终态步骤，独立100790检查确认root0..11与文件一致、15type混合及11个非零root主组、完整捕获模型/历史保持与样例恢复。4条IDA旁注保存读回；postlive inactive/commits5、无probe、哈希及10秒存活通过。只有注释／核验工具变化，无产品构建部署或新增C getter。未覆盖全部180组合、异名/非法root、临时态及setter/undo；详见 `docs/GROUP_SCALE_REVALIDATION.md` 非零根音扩展，最终冻结以group-roots-v1/final-checkpoint-v1实际report为准。完整ABI/CRUD目标继续。

**2026-10-19：NoteGroup 音阶读取限定闭环。** `group-scale-v1` 独立静态97检查确认 getScale 返回 `{type,root}` 拥有引用的字典、typed Group 两个 int32 字段+298/+29C，以及15个type枚举。只把 getter 加入生成目录（372项）；setter 的tag+0A检查不能证明String-only，四个不同tag反证已留存并纠正layout旁注，接受类型细节／通知／undo仍仅静态部分确认。

完整SDK/adapter/native regressions及489项产物检查通过，仅sv_thunk_tables.o改变，公共头及imports/exports保持。新精确自有PID66412／FILETIME134368673029754368，deployment-v1原生加载样例字节副本；read-live-v2两份fixture共140次官方getScale、5个native终态步骤，独立raw重放100622检查确认15类/root C与文件一致、捕获模型/历史保持并恢复字节一致样例。无公共typed C scale getter。5条IDA旁注保存5/5读回；host审计inactive/commits3、无probe、哈希及10秒存活通过。全部失败原件保留，实机v1是相对DLL路径加载失败，静态工具、returns-map和失败解读工具错误已分别修正验证，不能归因宿主崩溃。详细证据和未覆盖范围见 `docs/GROUP_SCALE_REVALIDATION.md`；最终冻结依 `group-scale-v1/final-checkpoint-v1/report.json` 实际终态。非零root、临时态、setter及其它ABI/CRUD继续，不代表目标完成。

**2026-10-19：七处调用签名的限定闭环完成。** 前置基线 `e7c28d4` 可重建为原部署产物（385检查）。5种layout类型/7处消费者已完成静态43检查、完整SDK/adapter/native回归；产物473检查只见sv_thunk.o改变。新宿主PID21328／FILETIME134368656666765123上原生加载样例副本，3轮actual C/official/file读取独立41694检查通过，cold实际C Note工厂单参数unwrap/默认值/session_end释放独立1111检查通过，完整捕获工程/历史保持。

新词法清单51命中=46layout+3系统DWM类型+2adapter自有callback，7处宿主签名归位；旧扫描漏识别NTAPI/WINAPI已修正。四条IDA函数注释保存4/4读回；最终host审计inactive/commits5、无probe、哈希保持及10秒存活通过。状态/证据/失败/边界见 `docs/INLINE_SIGNATURE_REVALIDATION.md`；最终冻结见 `inline-signatures-v1/final-checkpoint-v1` 实际report。未将普通factory间接执行扩展为入口寄存器、精确析构计数、强制pruning或全部ABI证明。完整读取/临时态/CRUD目标继续；以下待部署文字为旧阶段。

**2026-10-19 里程碑提交接续。** Mixer 静态提取已独立67检查并提交 `7e963fb`，限于10个所选方法。两个锁IAT槽位新增限定实机只读证据及独立进程调用证据：`inline-signatures-v1/import-abi-v3/report.json` 25检查通过，`LONG (NTAPI *)(LPCRITICAL_SECTION)` 的本进程正常递归路径符合状态0/0/0/0、计数1/2/1/0。两个宿主槽位匹配实际映射ntdll导出RVA；不证明pool生命周期／并发／异常，未调用宿主锁。

v1 PE目录映射假设错误与v2独立测试printf编译错误均保留。ABI定义旁已更正为runtime身份来源，重建PE导入目录不能独立命名这些原槽位。IDA两条数据旁注保存并2/2读回，checkpoint见 `inline-signatures-v1/ida-imports-v1/`。独立锁证据提交为 `b0ee304`。产品签名候选尚未构建／部署；不将当前静态归位算作消费者实机通过。提交边界见 `docs/MILESTONE_COMMITS.md`，早期“无commit”为历史叙述。
