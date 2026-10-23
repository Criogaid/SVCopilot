# 会话状态：独立重新验证

用户最新约束：声库可用性已完成，停止围绕安装、注册、授权或离线冷启动重复验收，不再进行可用性轮询、重复绑定／F0矩阵或为此重启客户端。后续离线渲染与接口工作直接复用既有声库证据；历史适用范围说明不转化成新增待办。

## 2026-10-23 当前：修复版双客户端275项实机验收通过

最终真实运行`python-v2`和`typescript-v4`各通过275项业务正例、275项选定反例、5964次实际RPC及556条返回／效果断言，八阶段全部完成。同一PID67712／FILETIME134372506501574771始终保持，没有测试中重启或崩溃。两个journal各17892条记录，完整且无写入失败；timer实际回调、非空computed结果、宽整数、finish和实际console输出均有证据。选定反例仅为274项过量参数拒绝及SV.print内嵌NUL拒绝，不宣称穷举所有类型／边界／寿命。

`remaining-controller-v3.json`终态`passed_real_clients_and_selected_native_restoration`；`native-final-v1`确认工程／TimeAxis／current／history四域恢复，实际C end后inactive／commits29，owner和result为空、无pending，源工程和副本SHA不变。`replay-v1`独立核483697项、0失败；文档范围说明更新后的离线复核见`replay-v2`及[验收表](CLIENT_HOST_ACCEPTANCE.md)。进程观察器v2在18:50:47 UTC以`stopped_observing_live_process`正常结束，宿主仍存活；未终止宿主。原PID56664历史退出的第一处破坏写入／唯一原因仍未证实，旧失败证据不改写。

用户最新要求“那你就实机试一下”，现已授权为实机验收构建／部署修复版并启动专用测试宿主。旧owned PID56664已终止，安装DLL与原owner一致、源／旧副本字节未改，部署工具经exited-owner门控后启动唯一新PID67712，FILETIME134372506501574771；owner为`captures/revalidation-20261023/client-host-acceptance/deployment-v1/report.json`，安装／本地DLL SHA256`8995a040a247983b54998a2eaced8cb399668fb7924fa8e154df6e5932fabc39`。部署30秒启动观察后一次native open及内容读回通过。后续全套测试保持此PID，不重启；声库可用性复验、输入模拟和外部Lua路线仍排除。

SDK／adapter构建及全套离线回归通过，见同目录`build-v2`；`build-v1`因默认Python3.14缺Capstone失败，保留原记录，v2使用已有`C:/Python312/python.exe`。`helpers-v1`按当前修复后的源码重建完整business所需功能，未复用旧helpers-v6中仍存在env+0x88读取函数的二进制；未证明旧helper选定路径执行过该函数。`native-before-v1`原生基线及实际C end通过。只读进程观察器持有精确PID67712句柄，v1自17:38至18:23 UTC、v2自18:23至18:50 UTC重叠观察，均以宿主存活结束。停止文件只停止观察器。

`timer-smoke-v1`仅2/275项正例范围已通过：一次argc0回调、dropped0、再次poll空、collector在finish前释放、raw finished/observer正确、owner清空、无pending及10秒存活。独立保存证据复核同目录`independent-timer-smoke-review.json`。完整恢复仍需最终native对照，不把该partial报告写成全套通过。

`python-v1`真实275正例／275选定反例均有返回及断言，但额外finish阶段前置条件失败，整轮保留`failed_business_cases`。原因为globals先执行SV.finish，focused finish未重开会话；只修测试前置，在inactive时显式session.begin，保留全部raw finish断言。`timer-finish-v2`同PID验证timer→finish→rebegin→finish，原生同env／commit9→10／inactive及清理通过，`finish-fixture-diagnosis-v1`独立6195项核对通过。没有产品重建或重启。

`typescript-v1`到191正例／202选定反例时，记录器在第4362条Note.getPitch请求转发前的proxy.save抛MemoryError。上一条4361 result.free已有完整响应，源快照与真实异常栈证明该未回答请求没有建立上游连接；不是仅凭缺响应推断取消。旧报告保留failed/pending，`recorder-recovery-v1/admission.json`另记录确定的本地未发送状态，随后同PID native reopen及inactive、文件不变、10秒存活通过。未证明系统RAM不足是MemoryError原因。记录器已改紧凑流式限块原子写，失败保留上一份完整报告；代理记录明确未转发状态、小型紧急文件并阻断后续调用，转发后错误仍保持未知且禁止重试。12项相关离线检查通过；不计作宿主通过。

`typescript-v2`在955条完整宿主响应后又遇到本地PermissionError，旧元数据未保留具体OS错误号／代码位置，不推断其精确原因。全部955条请求均有匹配HTTP200响应，最后Note.getMusicalType返回cursor1620993；`recorder-recovery-v2`以该完整响应作为完成证明，明确释放该cursor，再同PID native reopen、inactive、文件不变和10秒存活通过。旧失败报告未改写。

记录器随后改为追加式NDJSON journal：REQUEST及ATTEMPT在上游前flush，RESPONSE在交付前flush，保存真实原始字节／文本／SHA和HTTP状态。每次RPC只更新内存统计；admission、阶段结束和native操作前保存唯一checkpoint，代理关闭和最终存活观察后仅写一次完整report.json。失败路径仍保留完整终态或紧急记录；本地文件发布重试仅覆盖有界Windows共享冲突，不重试RPC。17项相关离线测试及独立journal格式／篡改拒绝检查通过，不计作宿主通过。

`typescript-v3`记录器正常，但globals的pause测试错误地假设循环关闭；实际native pause正确回到已开启循环的起点。只修测试oracle：按基线loopBegin及实际tempo计算起点，先核native playing start，再核pause复制该起点。保留v3失败阶段及旧partial终态；状态汇总已修正为失败优先，2项离线回归通过。最终`run-remaining-v3.py`串行运行TypeScript-v4和Python-v2、循环关闭、native-final-v1和replay-v1，所有步骤exit0。旧v1／v2控制器失败和所有日志继续保留，未把恢复操作或日志重放计成新宿主调用。

恢复范围限制：首次播放循环测试将Document全局loop从0／区间0..0改为1／0..705600000，stop及project reopen保留该配置。`playback-cleanup-static-v1`完整IDA证据确认AB74A0为原生loop setter；隔离诊断helper经121字节loaded-code、typed Playback及GUI线程门控实际调用，`loop-mode-cleanup-final-v1`确认loop=false、stopped、inactive、原工程／历史未变、10秒存活。范围仍为不生效的0..705600000：AB7520强制至少一拍，不能合法还原0..0。未做raw写、ctor重放或UI扩展；最终四域恢复不等于全部全局transport配置恢复。隔离helper的原始源与derived_source分别冻结，不进入产品SDK。

当前Mock新审计`mock-gap-v1`仍为32/275目录项、243不支持及3个实际差异；不计作宿主通过。验收复核器新增`--mock-report`以冻结本轮报告，保留当前source/DLL hash校验及差异断言，避免硬引用旧构建。按用户要求分里程碑提交：`bdc1549`命名空间所有权修复、`648a4ae`数据模型提取与核验、`826c6bc`实机验收前置与日志修正；最终验收文档单列提交。提交整理仅更正sv_layout.h验收注释及文档时态，运行时源码和DLL哈希仍以冻结证据为准。

## 2026-10-23 历史阶段：275项所用数据模型静态提取与逐项审查已收口

用户将目标改为先提取275项方法对应的所有数据模型。范围沿`report_bridge_coverage.py`的15类／275项，包括真实模型布局、输入输出容器、继承／偏移、构造复制析构、引用／弱引用、撤销动作和通知／定时器依赖。当前成果见[数据模型清单](NATIVE_DATA_MODELS.md)、机器可读JSON及[按要求收口审查](NATIVE_DATA_MODELS_REVIEW.md)，维护源在`tools/model_inventory/`，生成器`tools/generate_native_models.py`。以下旧调查及297／349模型检查点保留过程证据，不覆盖本段最终状态。禁止宿主启动／重启、声库可用性复验及外部Lua路线的约束保持。

最终维护源为369模型／2107字段；四份肯定性台账合并恰为275方法，3项computed重复审查一致。全部方法有实际主体、参数／结果及接收者ABI，生成JSON的`reviewed_native_binding`直接链接报告，原始提取的候选标记不改写。生成器逐台账核适用模块SHA及每项输入／结果；独立验证器另核报告SHA、主体实际转移、原PE和声明尺寸边界。52条语义未定及不消费的派生实现／最小接口视图边界保留；没有已知重要消费布局或所有权缺口。此结论基于逐要求和逐领域实质审查，不能由0条unresolved或数量齐全单独推出。

最终图见`independent-model-link-reachability-review-369.json`：367模型经方法及支持依赖可达，另2项明确为Lua前端记录，无未解释孤立模型。最后补录RefBase→24B请求control的生产依赖，engine持strong而reference数组持weak，没有反造request拥有control。工程源码最终SHA为`236e3bc2ae65acc3cb460f2ffd0b242e3af436262719099cbdff4587f8a6a98c`。这一轮还补齐Ref两个raw64、组延迟数组头、会话锁和100ms状态、位图计数、856B请求、backend字节数组及临时DB迭代器，纠正72B发布队列为延迟销毁；96B定时回调与144B控制块分别记录。IDA已处理至204，后续编号205；当前进程仍必须现场核实，不凭记录启动或重开。

本阶段没有产品构建、部署、宿主调用或重启。原SV悬空接收者修复仍仅本地构建／离线通过；双客户端275项正反例、Mock对齐及原崩溃第一处破坏写入仍未验收，不随模型收口而改成通过。生成器与结构验证器的`completion_proven`／`semantic_completion_proven`仍为false，表示工具不提供完整二进制语义／运行正确性证明；静态范围收口依据在独立审查和上述文档。

本轮IDA默认nexus锁`655b300c163db202.lock`因权限无法打开；重命名尝试也拒绝，未改旧锁／ACL。确认默认工具无数据库实例后，使用`captures/model-inventory-20261023/ida-channel/run.py`建立同一IDA MCP的独立可写状态目录，打开的仍是权威`captures/synthv-unpacked-fixed.exe.i64`。当前通道状态和精确controller／server PID在`ida-channel/state.json`；旧instance614b8e5acb7c与d581d8c37a43均已结束，后者有controller KeyboardInterrupt及精确PID消失证据。核无其它数据库实例后，以DETACHED_PROCESS／CREATE_NEW_PROCESS_GROUP启动controller49720、server68124、instance b35a15119e7d。续接必须先核活进程并读取open.json，不能凭此记录认定存活或另开并发IDB。当前IDB输入SHA／固定base及提取全部chunk与原PE逐字节一致。通过requests/*.json提交reference／execute_python，由root串行协调，结果responses/*.json；关闭时写stop标记并核终态，不终止其它服务。默认Python已为mise3.14.9且无Capstone；含Capstone的独立审计使用`C:/Python312/python.exe -X utf8`，普通生成／验证继续默认Python。

`tools/extract_model_functions_ida.py`冻结完整函数chunk、反编译、直接调用和数据引用；275方法共用174个入口已完整提取，`scope.json`／`method-paths.json`与分批报告在`captures/model-inventory-20261023/`。直接调用目标仅列候选，不自动当BODY或所有权证明。Sol代理分别维护notes／curves／project，root维护shared；所有缺失结构和生命周期保持显式未完成。之前的SV命名空间修复仍在工作区，未部署；本轮没有宿主请求。

维护源已扩展computed／notifications模块。新增独立验证器`tools/verify_native_models.py`自动发现模型模块，核对275项原范围、源／生成文件一致、模型关联、明确分配边界和原PE字节；`independent-model-audit.json`保留通过检查的实际范围，始终不把结构检查称为语义完成。仍在核查缓存根／行创建、音频处理器内嵌成员、异步队列消费及公共环境／接口余项。

已纠正的关键事实：模型句柄持有首个8B间接单元的强引用和第二个8B单元的弱引用，原模型强持两者；模型寿命单元不是环境的一字节标记。Lua值封装48B通过24B弱目标链接注册；完整B856B0证明先E37810关闭Lua，再761D80清仍存活封装的state，最后释放环境基类。先前“先清state再关Lua”的记录已纠正，不能假设并发或重入安全。封装自身析构先清link.target。脚本数据112B撤销动作使用NULL1415C0ED0（tag+1）作删除哨兵，区别于VOID1415C0CC0（tag+0）。独立复核修正见`independent-shared-ownership-review-v2.json`：保留v1原件，明确其16函数初审遗漏外层析构而错误推断关闭顺序；新增B856B0完整字节及精确调用点。NULL／VOID首次复核修正也保留。

`F360E0`旧LuaUserdataFactory_alloc64名称已证伪：它创建native METHOD Var／64B callable holder；实际Lua userdata由B831A0分配16B载荷，GC头32B。属性项24B是key＋完整Var。`tools/annotate_native_model_bindings.py`保留旧注释并修正8处IDA名称／注释，MCP保存到原权威IDB且核对返回路径与注释；`binding-annotations-checkpoint.json`为保存验证。根AGENTS及static-binding／memory-layout技能同步纠错，未改原PE字节。

后续闭包专项已核对精确275项对应的174张操作表和870个非调用入口辅助函数：`tools/verify_method_closures.py`逐表、逐完整函数范围比对原PE并检查指令结构，报告`independent-method-closure-review.json`。两种复制槽均将16B表指针／借用环境写入调用者缓冲；销毁槽flag0不操作、非零释放16B，不释放环境。这只完成该共享模型的静态核对，不是275项宿主请求验收。完整方法输入输出宽度及NULL／VOID区别继续由各域模型证据承担。

环境`+20`已确定为可选72B翻译表：String、三个String数组、比较标志和递归拥有的fallback，BD03B0销毁它；Lua-state到环境的64B全局map、32B节点及构造／移除／退出释放已建模。五个实际父模型的索引／selector／子对象分派已记录。VoiceInfo工厂创建208B VoiceParameters，其RTTI仅继承DnV／r7，封装落入通用NestedObject方法，不能虚构VoiceInfo专属注册。Automation工厂用参数自身的`equals(VOID)`判断缺参，0／false／空字符串也会比较相等；原“只拒绝VOID”描述已纠正。新增5处IDA名称／注释（错误字段析构、源位置复制、翻译缓存和两个具体注册器）已保存并核验，见`binding-annotations-v2-checkpoint.json`，原8处记录未覆盖。

工程／轨道／组引用数组的转移与删除、Fx稀疏字段转换、音频会话拥有而播放控制借用的流、部分音频缓存和引用回调清理已有进一步完整函数证据。当前仍有音频队列／元数据元素、具体监听器及部分处理器已访问字段等结构缺口；语义未知名称、未访问字节和动态接口边界分别保留，不能以重分类或映射齐全宣称目标完成。没有新的宿主调用、产品构建、部署或实机验收。

历史一致性检查点（请求121时）：297个模型／1680个字段、275项原范围映射；独立校验通过，1443处证据引用、1599个原PE字节记录累计557622字节、448个可保守判定宽度的字段检查具体边界，无缺失模型引用或证据文件。当时82条未决注释及17条单列语义未知，`semantic_completion_proven=false`。后续提取已继续，不能用此数量或当时代理停写状态代表当前源文件；最新一致性数据见下方检查点。

后续共享模型补齐Windows40B临界区、FILE88B／descriptor72B及64项桶、root64B基类与全局借用根表、设置descriptor24B、ValueTree节点80B／句柄48B及同步监听器载荷。完整指令纠正了反编译省略的FILE锁`+48`与fd转换；`verify_native_print_locks.py`通过原PE及既有导入ABI证据独立核验。已补静态stdout真正初始化7008F0和退出1411FAA84，证明先绑定后构造ostream、FILE仅借用、条件关闭标志为0；当前进程OS端点不作静态推断。见`independent-static-stdout-filebuf-producer-review.json`。

原生路径D9A2E0／D9A0E0消费并释放传入路径的两条vector，撤销动作必须传副本。缺失子节点返回最后找到的父节点，不保证NULL；非空路径遇NULL根会无检查解引用。已纠正旧模型结论；独立SDK搜索未发现直接依赖旧假设的调用，见`independent-shared-model-review-notes.json`。Preferences单例初始化有全局guard，重入可返回NULL；getHostInfo的language查找可创建缺失的General节点。ComputedNoteCache+11已确认来自Note+B0的even_syllable_duration，不是+B1的muted。上述均为模型／证据修正，不冒充新增产品修复。

IDA原先漏识别的三个处理函数按原PE RuntimeFunction边界恢复；stdout初始化也有RuntimeFunction边界，退出leaf由确切两指令及注册引用核定。五处函数定义和共27处名称／注释已分批保存到原IDB并核验，证据为`recovered-functions-checkpoint.json`及`binding-annotations-v3/v4/v5-checkpoint.json`；保留先前not_function_start和不完整xref结果，不将它们改为成功。没有修改原PE字节、产品构建、部署或宿主调用。

历史一致性检查点（请求185时）：349个模型／1968个字段、275项原范围映射；六个维护模块与生成JSON／Markdown一致。独立校验通过：1641处证据引用、1797个原PE字节记录累计646163字节，571个可保守判定宽度的字段通过具体边界检查；无缺失模型或证据文件。当前已列出的普通消费布局／所有权缺口为0，另有49条语义未定及逐模型适用范围限制；这不是完整语义或实机通过证明，`semantic_completion_proven=false`保持。所有Sol代理已停写；下一步应对这份最终快照完成全范围收口审查，不再重复已通过的声库、闭包或锁检查。

音频图已补实际播放队列peek/pop、退休转移、渲染池读写预留、读取器／写入器公共前缀，以及渲染任务已有导出状态的WAV格式32B、重采样源416B、通道deque48B和插值owner120B。导出准备和具体编码／重采样算法并不声明由275项调用触发；保留其已有宿主状态的外层所有权及虚表接口边界。处理器剩余标量、固定环形状态和bulk区域已按完整消费者建模；字段语义未知和未访问区域不伪装成已还原的成员。

完整性挑战实际补出了先前遗漏的缓存任务队列：Document+0x2788构造／销毁ComputedCacheController，getComputed*从Document+0x28E0借用缓存表；后台job生产作为单独依赖，不声称getter会调度任务。线程池接受／移除／条件删除、运行后成员检查、控制器清理、状态消息借用job、结果发布32B封装、152B分派器及两种不同元素的deque均已补齐。job+280是24B共享控制块内的原子DWORD取消单元，不是byte。目标弱引用提升只描述控制块协议，不推广为任意并发对象寿命保证；GUI同步和具体观察者实现仍按用户范围排除。

复核记录：`independent-shared-notes-computed-completeness-challenge.json`（新增48个完整函数／48原PE范围）、`independent-thread-pool-ownership-review.json`（9函数／5763字节及已修正的post-run membership措辞）、`independent-curves-dsp-completeness-challenge.json`和`independent-model-link-reachability-review.json`（后者冻结较早336模型快照，不当作349模型最终图证明）。四类曲线／TimeAxis clone明确OBJECT Var、ModelWrapper／ModelHandle及实际tag清理；TimeAxis访问跨度纠正为96B，尾8B仍只是未访问存储。打印及870闭包专项本轮通过；notes/computed审计更新为368文件／416原PE范围，并保留semantic_unknowns／limitations。IDA已处理至185，后续编号186；续接仍先读取实际state/PID。

## 2026-10-23 历史阶段：SV 接收者悬空指针仅本地修复

完整构造／转换／释放链确认`env+88`在环境构造结束前已悬空，旧 getter 仍把它作为 SV self，setTimeout 会复制／释放该对象。证据与准确 VA 见[验证台账首节](ARTIFACT_VERIFICATION.md)。这纠正下节“尚未确认所有权bug”的旧判断；原PID56664的第一处堆破坏写入仍未证实，不能把静态缺陷认定为该次退出的唯一原因。

getter现改为原生`BCF0B0(env)`工厂加native OBJECT copy，SDK持有引用，finish保留，discard在环境销毁前释放。诊断helper独立缓存同步释放。生产回归验证引用存活／拒绝／清理顺序，旧 getter负对照失败；本地 SDK、adapter 和完整离线检查记录在`client-host-acceptance/sv-namespace-fix-build-v1/report.json`，独立静态复核在`sv-namespace-fix-review-v1/review.json`。修复未部署、未启动或请求宿主；实机275项、TS及Mock的未完成范围保持，下节失败记录不改为通过。禁止重启、声库复验和外部Lua执行的约束继续有效。

## 2026-10-22 历史状态：双客户端补测未完成，原宿主已异常退出

用户要求两种客户端连接真实宿主，不能以fake HTTP离线测试或codec回放替代两端逐方法实机验收。下节的历史批次只证明Python覆盖275选定场景、TS代表性308RPC／89断言和7,131帧codec复验，不证明TS也已逐项实机275、全反例或Mock一致。原提交标题已改为`feat(bridge): 交付双语言客户端并验收275项业务场景`（791248c）。

新增统一runner可用实际Python客户端或Node中的实际TS BridgeClient执行相同八域场景；TS stdio driver只安排命令，HTTP请求由交付TS客户端执行，记录转发器不伪造回复。新增每方法首个正常调用前的274个超额参数拒绝／SV.print一个NUL拒绝；只代表指定反例，不等于全部业务参数边界。TS worker／facade仅离线机制检查完成，本轮TS实机尚未启动。

`client-host-acceptance/python-positive-negative-v1/report.json`整轮**失败**：5908次RPC尝试，273项选定业务断言、274项指定反例已观察通过，但SV.setTimeout未完成事件与结果读取，SV.finish未执行，不能合并为本轮275通过。请求5907的`SV.setTimeout(1, callback1050)`收到cursor2934273，5908读取该cursor时连接拒绝；此后没有宿主跟进、重试、恢复或重新启动。

精确owned PID56664／FILETIME134370513462293157实际退出，进程句柄exit3221226356（0xC0000374）。精确PID VEH同码时间2026-10-22T01:35:47.616340Z；证据在`client-host-acceptance/host-exit-v1/{report.json,crash.log,owned-veh.txt,ida-readonly.json}`。源工程／副本仍字节不变；本轮没有最终原生恢复，旧`native-final-v2`只是补测之前的历史快照，禁止当成当前运行状态。用户“不能重启宿主”的约束继续有效。

权威IDA只读检查定位了B86F60 timer析构／A39580 free-shaped检测路径的合法call-return边界；VEH handler_frame不是原始异常CONTEXT unwind，未定位原始堆破坏者。没有本PID dump；有界源码／旧成功证据审查未确认生产所有权bug，不作猜测性修复。继续TS实机需要重新建立宿主，当前授权不允许；先保留全部失败及准备好的驱动。

生产Mock独立审计`client-host-acceptance/mock-gap-audit-v1/report.json`确认只实现275中的32个方法名、243未支持；实际DLL还复现retainResult不支持、NoteGroup工厂不支持和9007199254740993 onset被舍入为9007199254740992。32项不是完整语义parity。UI／剪贴板、调用者Lua执行／yield、声库可用性复验继续排除。最新索引见[两客户端实机状态](CLIENT_HOST_ACCEPTANCE.md)。

## 2026-10-21 历史终态：275项业务场景及Python／TypeScript代表性对接完成

本轮目标已完成，交付入口为[逐项业务验收](BRIDGE_BUSINESS_ACCEPTANCE.md)、[TypeScript客户端](../sdk/clients/typescript/README.md)和[Python客户端](../sdk/clients/python/README.md)。275/275项选定业务场景均有返回值预期对照，写入项另有实际效果断言；不外推全部参数、拒绝、undo、并发或寿命。UI／剪贴板及调用者Lua函数体／yield继续排除；声库可用性已关闭，不产生新待办。只使用Sol子代理，宿主动作由root串行执行。

最终`native-business-contracts/business-evidence-v4/report.json`以38,985项检查／0失败核验原始RPC、断言归属、冻结源码及明确列举的次级独立语义oracle；275项无remaining，SHA`beb232e7e48b5dcb7454dcc51527bf17a8de1191fbb85caed2f20773c23bd138`。这不是全部275项的独立模拟器。旧完整运行的11条预期快照失配被明确保留并由冻结Note预期的新运行替代；首次客户端重复finish拒绝已修复、独立恢复并重新实机通过。不得将首次失败报告整体称为成功。

当前客户端完整验证：`typescript-frames-replay-v2`将7,131条真实响应经交付TS编解码器往返，最终汇总由Python逐树／精确int64对照；`typescript-live-v4`308次真实RPC、89条断言通过，Python `python-client-finish-v2`118次RPC通过。`final-offline-v1`的Python14／TS28项测试、签名与场景生成检查、public/core guard及self-test全部通过。TS在安全整数范围外使用bigint，Python保持int64；session只清自己获得的owner，native已finish时不重复结束，成功业务字典中的pending命名字段保持普通数据。

精确owner仍`native-bridge-coverage/open-resumed-v1/report.json`，PID56664／FILETIME134370513462293157／产品DLL SHA`f2230d67117519f98fcdb398f6c04adf1bd5a78e70e11ed6f734297ebd3e9a85`。最终closed native reference为`native-business-contracts/native-final-v2/report.json`（SHA`d78f2d14d765b72bd44e2609a9333405837993de3e8652f7036adf65365afa03`），与本轮`native-before-v1`四域完全恢复，实际C end即时env／active=false，最终inactive／commits43、无pending／probe、10秒存活。源工程和测试副本SHA均保持`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。未编译／部署产品、终止或重启宿主；过程中只原生重开同一副本恢复状态。

诊断专用helpers-v6严格DLL／EXE构建通过并冻结10feature源码，28个loaded完整函数gate通过。新增guard内只读状态／computed cache／console采集不会进入普通产品构建。SV.print已读取实际console UTF16文本与游标；computed已获得一个既有Mai2描述符的新非空业务样本，与raw缓存／C采样对照，没有重新枚举或检查声库可用性。最终快照之后不再增加宿主请求。

下方接续及终态均为保留的历史阶段，不能覆盖本节。

## 2026-10-21 历史接续：275项业务预期值对照和两种语言客户端仍在推进

本轮目标比下方275项正常请求更强：逐方法保存独立预期值及必要的实际写入效果，并提供可用的Python／TypeScript客户端。不能将旧sweep的成功响应、结构检查、有限数值或计算空数组提升为全部业务验收。目标仍active，尚未宣称275项全部完成。继续禁止重启宿主、UI／剪贴板扩展及外部Lua函数体／yield；只用Sol代理，宿主请求由root串行执行。

新增`native_methods.json`及业务场景目录从唯一275项catalogue生成；设计项保持pending，实际完成由`test_bridge_business_live.py`的值／效果断言账本决定。Python stdlib客户端和TypeScript Node20+客户端已实现完整缓存分页、独立model／cursor所有权、session范围清理、未知完成永久阻止后续请求；TS使用lossless-json保留signed64，禁止不安全number输入。两者分别12和24项离线测试通过。TS生成签名还纠正了Automation批量输入、可空parent、工厂可选参数、removeNoteGroup只接受索引，并将computed pitch声明为`Array<number|null>`。

独立业务运行证据均在`captures/revalidation-20261021/native-business-contracts/`：`python-domains-v2`曲线53项通过；`python-structure-v1`结构114项实际执行但只有112项满足账本，已补两条clone源隔离效果断言，尚待新运行；`python-note-globals-v1`Note59项通过，后续globals因原有loop配置导致play状态预期错误，已依据native配置修正。首轮错误和恢复记录原样保留，不合并为275通过。`typescript-live-v2`实际300次RPC、86条业务断言通过，覆盖宽整数、Unicode、完整208点曲线、Note属性／metadata、TimeAxis和真实timer；是代表性TS业务验证，不是TS逐项275。

当前owner仍`native-bridge-coverage/open-resumed-v1/report.json`，PID56664／FILETIME134370513462293157，产品DLL SHA`f2230d67117519f98fcdb398f6c04adf1bd5a78e70e11ed6f734297ebd3e9a85`未编译或部署。最新closed native reference为`native-business-contracts/native-after-typescript-v2/report.json`：与本轮`native-before-v1`四域完全恢复，实际C end即时env／active=false，源与副本SHA`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`保持，无pending／probe。各域之后仅在同PID原生重开同一测试副本，没有重启。

下一次运行使用新诊断专用`helpers-v3`（严格构建通过，9feature，未注入过）及`business-oracle-gates-v1/index.json`的28个完整函数loaded gates。新增guard内raw reader读取非空computed cache、General.interfaceLanguage、即时env.finished及loop完整区间；普通C／C++产品头预处理与旧构建相同。计划只复用既有Mai2七字段闭合证据构造一个新计算业务样本，不查询库存／可用性。`SV.print`的实际ostream文本去向尚未闭合，不能以VOID冒充输出效果；正在离线调查已有CRT sink。产品代码未变。

## 2026-10-21 当前终态：275项非UI方法逐项正常请求通过，宿主未重启

用户要求对275项逐项实际请求，明确禁止重启宿主。本轮未编译／部署产品、未终止／重启进程、未使用桌面输入或调用者Lua代码；只在原owned PID56664上执行，FILETIME134370513462293157和DLL f2230d67117519f98fcdb398f6c04adf1bd5a78e70e11ed6f734297ebd3e9a85保持。

`captures/revalidation-20261021/native-275-sweep/live-v1/report.json`首次完整运行通过：275/275方法至少一条合法请求得到成功result，1248总RPC／496次bridge.call、六域均completed、847项读回／状态检查全通过、零错误响应。新增独立sweep runner及三个域模块；正常setter优先owned clones，Project增删和Retake只操作临时成员／scratch Note；原有源对象读回保持，全部模型owner／result cursor释放，无pending。计算接口可返回空数组，不据此声称已获得非空声学数据；本轮是逐方法正常请求及代表性读回，不扩称所有参数边界、拒绝、通知、undo或并发寿命均已验。

`finalize-v1`复用冻结native helper，真实C undo/redo/undo使history cursor2→1→2→1，redo恢复完整捕获tracks／TimeAxis／current／history。随后只通过native ui.open_project在同PID重开原字节一致测试副本；`native-after-v1`与本轮`native-before-v1`四域完全相同，history0/0／stamps0／clean、实际C end即时env及active为false，最终inactive／commits10、无probe、10秒存活、源／副本SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098保持。旧275仅路由核对的说明已由本轮正常请求证据补足，其余更强历史分域结论和限制分别保留。

独立`native-275-sweep/replay-v1`以15,786项检查复算全部原始请求、79个保留结果、模型／cursor owner记录、三次native history动作及最终四域／文件／进程身份，通过并restored=true；SHA8deb037b6352a89a58da7aee1c478504a4d954105fee2ee89bcd3e3879538ade。没有额外宿主调用。

当前exact owner仍为`native-bridge-coverage/open-resumed-v1/report.json`，最新closed native reference为`native-275-sweep/native-after-v1/report.json`。没有未完成远端调用或需要重启的后续步骤；下文为保留的历史状态。

## 2026-10-21 当前终态：非UI宿主API原生路由及分页验收通过

用户范围已收口为直接原生能力覆盖Lua暴露的宿主功能，UI及剪贴板排除。外部Lua函数体执行、callback.invoke、coroutine及其新增ABI／测试已撤回；既有固定callback.create/poll事件collector保持。只使用已有Sol代理，不重验声库。

本轮交付精确signed64 JSON参数、原生结果retainResult／path分页及非UI目录审计。`captures/revalidation-20261021/native-bridge-coverage/coverage-v1`从369目录项筛出275项非UI／15类，94项明确排除；275项都有生成通用原生路由，不等于逐方法业务验收。仅SV.setTimeout需要函数参数，既有固定collector适用；没有新增调用者Lua执行或yield接口的必要。

SDK完整构建／原生回归及adapter构建均exit0，冻结于`build-v1`。`nonui-live-v2`70RPC通过宽整数／TimeAxis及两个computed接口的有效空数组；`paging-live-v2`74RPC通过208对Curve文件／float32 oracle、字典路径、scalar、独立模型owner、参数拒绝、free／stale和finish失效。`native-before-v1`／`native-after-v1`确认已捕获tracks／TimeAxis／current／history0/0/clean完全保持，真实C end及最终inactive、无probe、文件不变及10秒存活。计算空数组合同和首轮测试预期错误见`computed-contract-v1`，不转成声库待办。

独立`native-bridge-coverage/replay-v1`从原始74RPC、文件点集、owner记录及native快照复算1174项通过，SHA5fd4f36899a9f8fefcd88965fffda4f28fac2ab78503b23887fe9fe892103a27；没有额外宿主调用。

当前owned宿主PID56664，FILETIME134370513462293157，start2026-10-21T10:15:46.2293150Z，DLL f2230d67117519f98fcdb398f6c04adf1bd5a78e70e11ed6f734297ebd3e9a85。owner为`open-resumed-v1/report.json`，由`deployment-v1`唯一新客户端接续：启动时首次native open完成但NOT_READY，核可用工程后同PID原生resume-open成功，没有第二次重启。当前closed reference为`native-after-v1/report.json`，inactive／commits7，无pending。源与测试副本SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098；源项目未改。

已取消路线的失败原始记录保留在`callback-return-yield`，不计入当前交付或后续待办。前owned PID49408／FILETIME134370468328241987已终止，本轮按该exact exited-owner证据部署；build-v7主动停止，不作当前成功依据。

## 2026-10-21 当前终态：三库正向实机及独立复算通过

`captures/revalidation-20261020/installed-database-ready/live-v1/report.json` SHA `3e6cf198cb887b27676eb31853d0468314f0a090dcf30fc7838926ddd6e9bad8`：`passed_installed_database_ready`、29 steps、restored=true、pending=false。独立 `replay-v1/report.json` SHA `2d9426dc2710e985f983ef5dbae93d27ed3bed71ec8b3c5e3a39a0898b714624`：`passed_installed_database_ready_raw_evidence_replay`。以下“准备完成／仍待就绪”均为保留的历史状态。

真实锁内 raw version＋导出 C scan 提供 Teto201／AVER200／Mai201 的独立七字段预期（japanese、romaji、空 override、SVR3）。C／raw RPC query 全256B与 guards、无 donor Track6 真绑定／另一入口 no-op、Ref1 local mandarin／xsampa及version-1保持、每库17 voiced＋3 VOID的 C／官方对照、一事务 undo／redo／undo及 owner释放全部通过。原生重开后原样例完整捕获模型／TimeAxis／current及history0/0/clean恢复，无文件修改。

最新终态 `installed-database-ready/host-after-live-v1.json`，UTC2026-10-21T06:18:50.835665+00:00：PID39716、FILETIME134369901460255548，DLL `320c1034524e37fb289760e173d9b6dc452756e79aa7c4ae70aa46a675f4215e`，inactive／commits46、无 probe、10秒存活；源／副本 SHA `577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。无产品构建、部署、重启或未知 pending。helper 调用依据自身冻结源码；后续仅诊断 guard 内旁注不视为新 helper 编译，ABI常量／签名保持。

本轮关闭既定公开 C 最后正向交付缺口，目标可按已有范围结束。用户正常登录先于本轮验证，但不以此倒推旧空注册状态原因。未使用的 native core、离线 PCM/render及全部 Lua 目录保留原状态与限制，不扩大本次验收承诺。

收尾旁注：guarded 版本字段块已移至 producer VA／typedef 旁，明确覆盖此前 STATIC 的 runtime-pending 备注；无常量、字段或签名变化。当前 header SHA `7e2ac0c687c814b7b688c302bc4c5d87e967fa14edc3e8cecb0ac1f095ce539d`。`installed-database-ready/annotations-v1/report.json` SHA `2d82d728ab7593ec6e38b61167687e1ba7d3991f616ec07465dfcfb7491a0625` 核四 guard 剔除后的完整产品头与冻结构建一致，普通 C／C++预处理相同；实际 installed feature及全部诊断 guard启用时，当前头与已执行 helpers-v1冻结头的完整 C／C++预处理亦相同。原 helpers-v1／live-v1源哈希保留，不重建产品或重跑业务来更新注释。

## 2026-10-21 当前接续：三库正向流程准备完成，实机仍待就绪版本

产品及 owner 保持 PID39716／FILETIME134369901460255548，DLL `320c1034524e37fb289760e173d9b6dc452756e79aa7c4ae70aa46a675f4215e`。最新终态为 `installed-database-ready/host-after-preparation.json`，UTC2026-10-21T05:52:39.607105+00:00：read_only_transport_passed、inactive／commits27、无 probe、10秒存活，源与副本 SHA `577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。只读 session.status／bridge.ping，没有库存查询、加载、写入或重启。最新 closed native reference 仍为下段 `registry-headers/live-v1/report.json`，没有远端 pending。

新 helper `installed-database-ready/helpers-v1` 是 names／timeaxis／rpc-dispatch／installed-singers／computed-pitch 的严格组合。`inventoryVersionsOnly` 在 manager 锁内复制版本后立即退出，不走 registry／目录。新增 version language／phoneset 仅在 `SV_PROBE_INSTALLED_SINGERS` 下启用；当前 header SHA `f9ca935635c60bec0008725d41e74c540b31fa59a1fcde4dd95a747d87b068f7`。产品未重建；四 guard 剔除后完整头及普通 C／C++ 预处理与冻结 build-v1 精确相同，其余生产源码和四产物不变。

`installed-database-ready/preparation-v1/report.json` SHA `1834bc15863643c28a2e0aacb3949e49cc375059cce243399e1f142ab136b05c`，status=passed_ready_workflow_offline_preparation_only、positive_completed=false。保留控制器、oracle、独立 verifier 和 helper 源码快照，核完整静态函数／表及独立 gate 集合、真实公开头导出的容量／错误合同、六字段 padding 拒绝与无必要输入准入失败。没有伪造 live 报告或将 synthetic oracle 测试计作三库验收。

真正就绪后使用 `probe_sdk_product.py --installed-database-ready`，必需 `--owned-report`、上述 `--helpers`、`--product-build-report installed-database-descriptor/build-v1/report.json`、`--expected-voices captures/revalidation-20261019/inventory-source/physical-metadata-final-20261020.json` 及新 `--out`。必须先按 lifecycle 重核当前 ownership。控制器从一次稳定版本／真实 scan 建三库七字段预期；各库9步 C／RPC query、bind、no-op、voiced／VOID F0、undo／redo／undo，最后 `ready-final` 原生恢复。独立复算用 `verify_installed_database_ready.py --live <完成目录> --build-report <匹配build/report.json> --out <新目录>`。原 `--installed-database`／`verify_installed_database.py` 仍只覆盖 NOT_READY，不作正向替代。未知 pending 不重试或重开；空版本直接拒绝，不轮询、不操作账户／缓存。

本轮 `final-audit-v1/report.json` SHA `cfa31d917e9884d64c7ed2182d7affbcb295fabb0e8200d72be3b23cdfe9c33c` 记录当前离线 runner 与当时生产源哈希，回归及交付 guard 通过；之后仅新增诊断 header／helper 和测试工具，header 适用性由上述 preparation 等价证明衔接。实际 PE 导出、已完成 metadata／simplify、Automation／clone／唯一歌声轨删除／FX v2／Mai2 C F0 和受控 native core 的 raw 证据已独立复核适用，未发现另一公开 C 生产缺口。三库 descriptor producer 与无 donor 正向绑定／计算仍未实机，目标不标完成；停止在当前已知空注册状态重复查询。

## 2026-10-21 当前接续：声库上游原始记录为空已核

owner／PID39716／FILETIME134369901460255548／start2026-10-20T17:15:46.0255540Z、DLL `320c1034524e37fb289760e173d9b6dc452756e79aa7c4ae70aa46a675f4215e`、源／副本 `577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`保持。新helper `captures/revalidation-20261020/registry-headers/helpers-v1/report.json` SHA256 `a7c1709dad4b63c7d416ff7d5a68e03e9ac3993c560c620194b18f6138729225`，仅timeaxis诊断，严格C DLL／exe两命令exit0无warning；产品未构建／部署／重启／重开，header仍a3ace98c…，已有三guard产品投影及C／C++预处理证明、其它产品源及四产物通过独立复用。

最新closed native reference `registry-headers/live-v1/report.json` SHA256 `14cff900ea8ec7f6b0c6b93b049584ec8330c1f9f6a67ebbf5fa1cc5ec6f542d`：status=passed、restored=true、pending_remote_completion=false；只一次read driver，load／run0／unload1终态。原生结果SHA256 `6921cbec8a0d02c6741c1a90ccb293f3da835f5d8dfc10927b464e02e822eb4e`；registry6676592／vptr141592E80，before／after的products和catalogue两头均完整16B零。每GUI先读两头，再复读两头和root／vptr，不解引用data；没有manager／records／phase／credential／folder读取或刷新。无registry锁证明，不外推并发一致性；0输入不证明物理未安装或账户／授权原因。

独立`replay-v2/report.json` status=passed_registry_headers_raw_evidence_replay，SHA256 `c25ba789f6030dc6d38c0e2470429a3f36e1fad5ebc0e4bc2085d47f3799187c`。保留v1验证器KeyError history：非extended快照没有history，修范围后仅离线v2，无宿主重跑。所有捕获Track／Ref／Note与文件一致（main UUID身份沿closed reference），TimeAxis markers／current沿上轮终态，session inactive及RPC commits27保持；没有新增native history读数。`host-after.json` UTC2026-10-21T05:15:32.831904+00:00，SHA256 `14a379e05d4e8a7174324115d13f5275fdd03a44de1201c65aa24de0a9045b85`核同owner／DLL／文件、inactive27、无probe、存活10秒；无pending driver或远端任务。

static checkpoint `4beb8905e4c57fe3413ab6b5d271c2a2eb38b819a86a40b7538e69f3b5fe5970`复用完整AFBE10／732E80／703B10，原PE／当前IDA单chunk及root独立原字节复核通过；旧registry表144B跨相邻RTTI，仅前16B作tag来源，无新ABI／IDB修改或保存。helper C SHA256 `919da4b764b591a44a7dd99285577b937051fb99d925924755cfdc9516b8fb92`，driver `5f6b3e73bc50f76dac01100c4e152b72c67e0e0f1689c79712fad994d5c6f98c`，verifier `a9c2b22c9588b66e6496bafe5019dc9271d77d7f483da7ee9c6e8b8ce66205d7`均冻结。driver旧check label带history字样，实际只比较TimeAxis；适用范围以raw和独立v2为准。

范围审计未发现实际产品所用private ABI的缺行／待签核项，唯一正向缺口仍是既有ready-installed七字段producer。公开C的legacy FX与pitch_auto_mode限制均有合同结论，其它未测Lua或未用core不自动加为必做。当前上游0输入已收敛，停止状态轮询及发布链重复调查；下一做最终交付完成条件审计，正常客户端形成就绪注册版本后才补descriptor C／RPC、无donor三库绑定／读回／no-op／undo／redo／恢复及计算。目标仍active，未将拒绝或静态证据升级为正向通过。

## 2026-10-21 当前接续：清空回调已完成

owner保持`retake-core/fixed-deployment-v1/report.json`：PID39716／FILETIME134369901460255548／start2026-10-20T17:15:46.0255540Z，产品DLL SHA256 `320c1034524e37fb289760e173d9b6dc452756e79aa7c4ae70aa46a675f4215e`，源样例及deployment副本SHA256均`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。本轮复用`selection-callback/helpers-v1`，全部当前／冻结source和output hash相同；header仍`a3ace98c27f1f71c4624a785ff74b376f64afc4b379bcfef49554129ee732683`，三guard产品完整头及C／C++预处理证明保持。无C／layout／helper／产品编译、部署、重启或工程重开，仅Sol代理。

最新closed native reference `captures/revalidation-20261020/clear-callback/live-v1/report.json` SHA256 `8bb6526b6c8468b1aa5b937d489c0373a00e84a6db6ecba138c1cd1e19721fa9`，status=passed_clear_callbacks、restored=true、pending=false、clear_callback_restoration.restored=true；独立`replay-v1` status=passed_clear_callbacks_raw_evidence_replay，SHA256 `91230c4041b803b82942c0e62d6601bdd39051603d078d27d70c3ab82e421ea9`。5个native stages：initial／initial-end／registered／ended／final，未重复finish／fresh矩阵。普通bridge同env注册clear及selection witness，选择Ctrack0/ref1后witness实际group,true／ack，再读clear为空；clearGroups干净false而成员为空，clear实际argc1/groups／ack，原空选集／MainEditor Track0／Ref1保持。全部捕获模型／TimeAxis／current／history0/0/clean、文件及owner恢复，真实C end即时envNULL且两种登记移除，外层C getter允许重建空环境。

实际registry selection1289108648／env1754397792，selection函数1738649056、clear函数1738647904；仅身份数值，不要求后续地址不同，不解引用旧env／函数。`host-after.json` UTC2026-10-21T04:59:10.506696+00:00，SHA256 `cb0965876a536bbe221744ae38e95d43365ad58dfe62357ea850fc3cb9558eb2`核同身份／DLL／文件、inactive／commits27、无probe及10秒存活。没有pending driver或远端任务。

static index SHA256 `a77c750cc2e4bcc848a290fade1cfc73abaa9fe6faed242559f5e798fe8fbbd8`，checkpoint `75e8c1f4394aa15cc8290ac61b25fcc7f9a177bd4456512eea7abff9dc8cc9f6`，root-review `560de03edaa752ec0dfae581d62abc084c779c343897c77bec6d23a94a1c1c4a`：47复用完整函数／6复用表加1完整16B清空event表，54段loaded；7RTTI数据单列。BFDA40构造14159D488→BD5E50 flags[5]→BD5920／BD54E0 flag1数组单String groups。无新IDB注释／修改／保存，最新IDB仍前轮`630d315d874a18369c6a781f7d4e22aeca9d18ffdb9408c40ca186f92488a26e`；不扩称TrackInner／pending／空集重复clear。

producer SHA256 `298f46c92239ebdcc8243d3ad32275a64bc6cb0f8883e4d82cf032d412306bf1`，controller `a8749082f111c0b8fb9cb86dfbb9a82302eda81aafb50f90d35d32731378b6c4`，verifier `a3cd9fac809bcccf5c363740e185d590ea9eb6bbb304da6bf3f3cd612d8e19db`；verifier复用旧validate_diagnostic／records／semantic、独立重放本轮RPC和文件身份，不导入producer预期。执行源码继续冻结，旧selection run的controller hash仅作为历史冻结来源，不要求新mode后整文件仍相同。

已按sv_sdk.h公开头、实际dwmapi.def／build及产品消费者收敛交付范围：未发现新的常态public-C空实现方法族。legacy FX已有完整v2替代，本版pitch_auto_mode官方无setter；computed F0已有Mai2实际C／官方17 voiced＋3 VOID对照，不重复列缺口。主要交付阻塞是ready-installed七字段producer正向C／RPC→无donor绑定／读回／no-op／undo／redo／恢复及三库计算。离线render是未实现private新业务，保留寿命限制，未测Lua目录与未用native core各自状态保持，不自动扩张必做范围；总目标active。

库存上游既有完整证据已重核：7069B0 accessor、D8AF60 UI只锁内读取现有manager；AA6FE0从AFBE10合并ProductRegistry记录，经AAF620构造local版本，在manager+30锁内交换数组并通知。AB1360 ctor首次注册registry+C8并调用该发布；AEDBA0产品响应200→732E80换registry+A8→7269F0／736AC0派发C8→secondary+8 slot2的718420→AA6FE0。AA6FE0是构造／释放／替换及notify，不是纯getter；未执行刷新、账户、缓存链或新的host库存查询。旧ProductRegistry观测PID30584不代表当前39716。下一直接读已存在global14191CD28（不经lazy accessor703B10），核vtable141592E80，GUI内读取products+A8和catalogue+B8两个16B头并即时重读，不解引用data。没有独立registry锁证明，manager+30锁不保护registry，不作并发一致保证。两count皆0才说明该时点合并无输入；任一非零仅说明原始产品记录存在，仍需kind Voice Database过滤，不能直接断言声库版本过滤失败。不再轮询manager就绪或重做AAB6F0 producer。

## 2026-10-21 当前接续：选择回调真实解除已完成

owner仍`retake-core/fixed-deployment-v1/report.json`：PID39716／FILETIME134369901460255548／start2026-10-20T17:15:46.0255540Z，产品DLL SHA256 `320c1034524e37fb289760e173d9b6dc452756e79aa7c4ae70aa46a675f4215e`；源样例与deployment副本SHA256均`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。仅新编`selection-callback/helpers-v1`（automation／timeaxis／selection-callbacks-read），build report SHA256 `9db337d3e7688fca5ba7ed80405972bbfe62521e0a704eeb645adb4db2504c4d`。header SHA256 `a3ace98c27f1f71c4624a785ff74b376f64afc4b379bcfef49554129ee732683`新增独立SV_PROBE_SELECTION_CALLBACKS guard；Retake1LF／Ref2LF／selection1LF三块剔除后精确等于原产品完整头，正常C／C++预处理相同，未用于产品源。产品四产物及其它源保持，无部署／重启／工程重开，仅Sol代理。

最新closed native reference `captures/revalidation-20261020/selection-callback/live-v1/report.json` SHA256 `d76c1a6f7567dff752961716da0e1acadc3e9f8e3524cca854d692e77575dd58`，status=passed_selection_callbacks、restored=true、pending=false、selection_callback_restoration.restored=true；独立`replay-v2` status=passed_selection_callbacks_raw_evidence_replay，SHA256 `8d3930d65a1cde6237caed531c1fc277523c60d39c3301ead4cca6a2d407f1d4`。replay-v1因root把report文件传给要求目录的--live而FileNotFound，原样保留；纠正CLI参数后离线v2通过，未改verifier或重跑宿主。

实际普通bridge在ArrangementSelectionState注册旧／fresh两代collector，选择Ctrack0/ref1（target56a3c470-ed6b-4797-aa5c-ae21aa352877）各收到一条argc2/group/true。初始及恢复选集为空，MainEditor Track0／Ref1保持；完整捕获模型／TimeAxis／current／history0/0/clean及两份文件保持，所有owner释放。GUI当前集合旧登记为selection1289108648／function1756128480／env1754396064；finish后同登记仍在且finished=true，期间无Lua求值；C end即时envNULL、旧env全部登记删除。fresh env1879727200／function1751097152再触发及最后end通过；数值仅实际身份，不要求后续分配地址不同。`host-after.json` UTC2026-10-21T04:47:35.643140+00:00，SHA256 `ff65625a5356b4be380062e50b6b07dad137f747a5b3ae33019fb67597b6372a`核同身份／DLL／文件、inactive／commits25、无probe与10秒存活。

静态index SHA256 `e38f23cd1bc04278d34540aebdd9e530ca025b65c372fdf80c5cf9e2e21d42e6`，checkpoint SHA256 `57db3028470a985c729688e64b7b0c1a0a6f705695978353ad8b51f29a235689`；root-review SHA256 `c8da37d05c73a8f36130c43f89fe8af32b074fa5bb0af869234100fe797650e6`独核36完整函数／6表／3RTTI数据，实际42段loaded。注册仅function／VOID、重复追加；finish不移除，slot10会清暂停位。B856B0为Lua close→retained wrapper state失效→BD03B0／BD6710按env删除，不得写反顺序。三条IDA注释保存并exact读回，最新IDB SHA256 `630d315d874a18369c6a781f7d4e22aeca9d18ffdb9408c40ca186f92488a26e`，root之后仅只读。bridge.free只关闭collector，不能当detach；无session.end RPC，C end或verified reload才结束环境。

producer SHA256 `a6922f74d07474597e389644b96c9679cf3278453cafe49f1c19b8c247af1601`，controller SHA256 `0d4f5e51cd5f99aced0799819ab4d06cd383ff877bd2c1f95df72630e1e7529d`，verifier SHA256 `b590b814b36659f184cc20597e55e3634c27181fa5ebb2e8e5f0041609f71f7f`。helper/main/layout/builder及这三者继续冻结，复用前核当前来源。下一只读准备registerClearCallback真实触发／参数，复用本轮寿命，不按clearGroups名称猜；尚无新host动作。三库descriptor正向／合成、离线有界收尾及其它UI继续开放；总目标active。下方历史时点不作为当前进程状态。

clear callback下一最小流程已有只读线索：既有BFDA40完整clear核心构造event vtable14159D488；其原PE COL141617920指向TD1418B8B60，与本轮完整BD5E50分类器的对应cast吻合，设pending.flags[5]；BD5920该分支调用BD54E0于flag1数组，实际构造argc1字符串groups。下一先独立核适用的事件表／RTTI／完整字节，再fresh注册clear一次→select样例extra后clear collector无事件→clean clearGroups→实际收到groups→恢复原空选集及C end清clear-kind登记。无需修改模型或undo，也不重复finish/fresh寿命矩阵；不将仅原PE只读定位冒称已验clear业务。

## 2026-10-21 当前接续：编排片段多选已完成；库存当前空表已定位

owner保持`retake-core/fixed-deployment-v1/report.json`：PID39716／FILETIME134369901460255548／start2026-10-20T17:15:46.0255540Z，产品DLL SHA256 `320c1034524e37fb289760e173d9b6dc452756e79aa7c4ae70aa46a675f4215e`。源样例与deployment副本SHA256均`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。继续复用`point-clone/helpers-v1`，全部冻结／当前source与outputs相同；没有C／layout修改、产品或helper构建、部署／重启，仅Sol代理。

最新closed native reference为`captures/revalidation-20261020/arrangement-selection/live-v2/report.json`，SHA256 `6cf506d4d37b724b737d2b3d9afbe21459538a9fba3bf0d324e52e99bee6d7a3`，status=passed_arrangement_selection、restored=true、pending=false、arrangement_restoration.restored=true；独立`replay-v1` status=passed_arrangement_selection_raw_evidence_replay，SHA256 `5ddd31c9e8c9d4501e092b0883049e76fb7406f03f6a64c86df8738f41452a45`。初始选集为空；实际选择Ctrack0/ref1（target56a3c470-ed6b-4797-aa5c-ae21aa352877）与Ctrack6/ref1（targetf414bf62-a074-4a67-9d48-041c6cb08bd0），取消前者、清空并恢复。嵌套结果只有__handle__，以qualified Ref父Track／索引／目标UUID核身份；干净unselect／clear false表示未提交pending，成员仍改变。歌声main拒绝、context Track0／Group Ref1和完整捕获模型／TimeAxis／current／history0/0/clean保持，所有本轮owner释放，无undo或重开。`host-after.json` UTC2026-10-21T04:23:45核同身份／DLL／文件、inactive／commits22、无probe及10秒存活。

失败保留：`arrangement-selection/live-v1`因测试误要求嵌套__type__而失败，UI／模型恢复及terminal卸载已完成；raw call82发布但漏登记的4106／2059由`failure-cleanup-v1`显式free，SHA256 `b4c6ad0b589ceac28f551e619716e07f6189d77f368d4797eeb036dab7415a41`。修测试先登记整个数组再验证且允许handle-only，产品不改；随后v2通过。静态index SHA256 `0f05ed5b192797da2dc7c60465c9e0b7d77d223f8614fd9ecd725346ecbbaade`，root-review SHA256 `6ac556d445273f99cf8612e5a577f9cb10a9cdac174eccfe396bb74a95587e9a`：33完整函数／12表／2COL，实际45段loaded。manifest fixture.official_ref_index=1错标已明确否定；完整Track导航及Ref getter均证明Lua1 main／2首extra，不能据该错字段改工具。最新IDA保存读回SHA256 `7873b6051eaf0e9e4d4604f85b34efc05ce5d798b145491ae4340e2af6f9989f`，root之后仅只读核对，无新注释／保存。

安装前置已重新核当前owner：`installed-database-readiness/current-v1/report.json` SHA256 `c9e601a7881b593ecc80b42a9dffe0d75e90ea9f4fe52358c37763617f216663` 单次RPC仍-5；`header-v1`一次GUI持锁完整头count0／全零16B，锁有效且已释放。该原始诊断terminal成功，随后currentTrack误名KeyError保留；`header-replay-v1/report.json` SHA256 `7ef506f8bf1c92a59337b85dc1b8ca5e5c294fd529f89f726147bc80c4197b73` 按actual current离线通过，host-after-header终态通过，无业务重跑。SDK在header.count<=0于版本选择／descriptor producer之前返回NOT_READY，当前sv_voice.c与已部署冻结构建同SHA `fff69aebd3a6decd96b66d9b7d59fdb27fab18e636d6def27eab0cc535dd9f2d`；不推断上游为空、物理安装或授权原因，不再轮询／刷新／重启或操作账户cache以追正向。

下一最小问题：已有完整`SelectionStateBase.registerSelectionCallback` BODY B9E3E0仅接受function、返回VOID，nil不解除且没有取消token；它转调BD6CB0(7633C0(),selectionState,function,env,flag0)。核该核心及tracker cleanup的listener／env持有和finish／end解除，再决定实机注册→选择触发→明确解除→再次选择无旧回调。bridge.free只关闭collector，finish使epoch失效但保留env，不能将poll过期或既有timer重载证据当作listener已脱离。尚未开始新IDA提取或注册。三库descriptor正向／合成、离线有界收尾及其它UI／回调仍开放；总目标active。下方为历史时点。

## 2026-10-21 当前接续：非空Curve复制与独立改点已完成

owner仍为`retake-core/fixed-deployment-v1/report.json`：PID39716／FILETIME134369901460255548／start2026-10-20T17:15:46.0255540Z，产品DLL SHA256 `320c1034524e37fb289760e173d9b6dc452756e79aa7c4ae70aa46a675f4215e`。原样例与deployment副本SHA256均`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。复用`point-clone/helpers-v1`，全部冻结source／output及当前source hash相同；没有C／layout修改、产品或helper构建、部署／重启，仅Sol代理。

最新closed native reference为`captures/revalidation-20261020/curve-clone/live-v1/report.json`，SHA256 `947de3659c244dcc353ee22908a7b785372cd0175ff3e50529a04fabc8a4d90c`：`passed_curve_clone`、restored=true、pending_remote_completion=false；独立`replay-v1`为`passed_curve_clone_raw_evidence_replay`，SHA256 `e58dc658d69a875d34a9cc419820da7bb392bacd3e5977db5002718d78b0d500`。source C9/ref1/control1（Group6c9b52ac-793e-41c3-91f3-65841d485a9f）→destination C0/ref1/control0（Group56a3c470-ed6b-4797-aa5c-ae21aa352877），position120715483122、pitch55.8701171875保持；208点复制后，仅副本改为原索引0／5／207的三个float32点。add返回INT32 Lua1，setPoints为VOID；实际typed Curve owner释放／重取、全部原Control地址／数据保持及两笔六步C history通过。完整208点仅native raw／owned官方getter，bridge只读三点，不声称ID或tree-node地址实机读数。

原生重开后模型／TimeAxis／current／history0/0/clean、所有owner／session及两份文件恢复；`host-after.json`于UTC2026-10-21T03:55:35核同身份／DLL、inactive／commits22、无probe及10秒存活。静态index SHA256 `9e5df5623fddaf35826c4971192208ac05c6368ab136e5d17020e98dd42c6138`，`root-review.json` SHA256 `024c9491634b4a49601954d1dfa82d49c58f25ab56600bd5d33ac0192cde8054`，44完整函数／8表原字节、当前IDA单chunk与PE runtime overlap分别记录，实际62段loaded门禁。最新IDA保存并读回SHA256 `b700e162d4d7498c2776f6cff6de28a29866107616651bc5c8c9c6016ea9e358`，root仅只读核对，无新注释／保存。

下一定位已实现安装descriptor producer正向仍NOT_READY的具体来源，先复用现有静态／隔离证据和当前适用性，确认能否解除真实C／RPC正向绑定阻塞；不为就绪反复轮询、重启或操作账户／cache。若确属未满足宿主前置，保留明确依赖并切换独立可完成项。三库正向／合成、离线有界收尾及UI／复杂回调继续开放；总目标保持active。下方均为历史时点，后续先核当前身份，不重跑已验业务。

## 2026-10-21 当前接续：Point复制与独立修改已完成

owner仍为`retake-core/fixed-deployment-v1/report.json`：PID39716／FILETIME134369901460255548／start2026-10-20T17:15:46.0255540Z，产品DLL SHA256 `320c1034524e37fb289760e173d9b6dc452756e79aa7c4ae70aa46a675f4215e`。原样例及deployment副本SHA256均`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。仅新编`point-clone/helpers-v1`（automation／timeaxis／pitch-controls-read），严格构建report SHA256 `b127c40a24992d8d3d0492573c500a57c6e49b9f305034c016a904fe2fef827d`；没有C／layout修改、产品构建、部署或重启，仅Sol代理。旧retake-core/helpers-v3的header早于当前guard／旁注，未冒称当前header hash相同。

最新closed native reference为`captures/revalidation-20261020/point-clone/live-v1/report.json`，SHA256 `278d8f3065445f22752770bd1258e9f9f8c7b1f71b1c0c524135548bbcae1f3e`：`passed_point_clone`、restored=true、pending_remote_completion=false；独立`replay-v1`为`passed_point_clone_raw_evidence_replay`，SHA256 `a352b20ca4ce6996a4c7c551145e5ef895325ff77f2c565b2aeef978ae94cfad`。source C6/ref9/control0（Group ea2a218e-b607-4f40-857c-70dcacbce934）→destination C0/ref1/control0（Group56a3c470-ed6b-4797-aa5c-ae21aa352877），position3369238934，pitch56.05696487426758→57.05696487426758，Lua插入索引1。clone普通bridge结果typed PitchControlPoint，按冻结catalogue ret和native RTTI，不套SV.create Unknown类。原attached Point add拒绝、释放初始clone owner后重取、全部原Control地址／数据保持及两笔六步C history通过；副本临时owner均在history前释放。Control IDs没有runtime读数，不声称实机核新ID或redo地址必须不同。

最终原生重开后完整模型／TimeAxis／current／history0/0/clean、源／副本、所有owner／session恢复；`host-after.json`于UTC2026-10-21T03:40:41核同身份／DLL／两份fixture、inactive／commits21、无probe及10秒存活。静态index SHA256 `89f8a4905750bade5b088f7ff7faad152b8dec9bcdb583478d01118b40efe5e8`，`root-review.json`核46完整函数／8表原字节、全部当前IDA单chunk与PE runtime overlap分别记录；加十个reader body／closure实际64 loaded门禁。最新IDA保存并读回SHA256 `b4936170f905ff3e55ba273d9eabb92fbf5c01742fe1616c8146de35683676c4`，root之后仅只读核对，无新注释／保存。

下一为样例唯一非空208点`PitchControlCurve.clone`→空Group0→副本替换为3点，同时源Curve保持；两笔history需复用Point共用挂接／定位链与既有nested setPoints合同，不重复附着拒绝／数组异常／排序矩阵。现有Point没有嵌套点树，旧Group clone实机也未覆盖非空Control，因此该复制独立性仍未闭合；只读选题，未开始新调查／host。可复用本轮helper，前提是当前源／header和feature保持。三库descriptor正向／合成、离线有界收尾及UI／复杂回调继续开放。下方为历史时点；后续仍先核身份，不重跑已验业务或为registry就绪轮询／重启。

## 2026-10-21 当前接续：空Ref首次绑定与挂接已完成

owner仍为`retake-core/fixed-deployment-v1/report.json`的PID39716／FILETIME134369901460255548／start2026-10-20T17:15:46.0255540Z，产品DLL SHA256 `320c1034524e37fb289760e173d9b6dc452756e79aa7c4ae70aa46a675f4215e`。源样例及该deployment副本SHA256均`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。复用`ref-clone/helpers-v1`，没有C／layout修改、产品或helper重编、部署／重启；仅Sol代理。

最新closed native reference为`captures/revalidation-20261020/ref-target/live-v1/report.json`，SHA256 `9a4fc402a14c064f74e4e247454d6f7e70d515e2ba772e1b90263e5ac8b468d2`：`passed_ref_target`、restored=true、pending_remote_completion=false；独立`replay-v2`为`passed_ref_target_raw_evidence_replay`，SHA256 `4652ac737a20c4d81e8ff040126882d3e5d5936f65c2cb9be8cf52ea451c9dab`。generic Unknown factory token首次绑定库组0（UUID56a3c470-ed6b-4797-aa5c-ae21aa352877／23Note），初始target wrapper立即释放；detached native之后同token继续可用且Project/history保持。默认raw[0,-1]、offset／pitch0、localDB六空／version-2和local voice按构造复算，effective end22579200000。Track0首extra C1／Lua2挂接、释放初始Ref owner后重取，向另一真实库组第二次setTarget原生-32005且旧binding保持；仅挂接一笔C undo／redo／undo、fresh读取、原28库全部Note地址及完整恢复通过。

`replay-v1`仅验证器误要求显式session.finish失败，原记录status inactive／commits19；修为cursor前后实际inactive与同token读回后离线v2通过，没有重跑host。g_sessionActive=false不等于g_sessionEnv销毁，本轮不声称env teardown。`host-after.json`于UTC2026-10-21T03:22:50核同owner／DLL／两份fixture、inactive／commits20、无probe及10秒存活；无pending job。实机后仅清理producer末尾多余空行，`source-format-check.json`核与实际冻结源码只差末尾换行且Python AST相同，不把当前整文件hash称为实机原hash。

静态index SHA256 `d2b7193b5cdeac7b49a8754ade613caa6e7c978f9e0c3b3957f824d36b73663c`，`root-review.json`核50个完整函数／8表原字节、全部当前IDA单chunk及PE runtime overlap分别记录。最新IDA保存并读回SHA256 `e8dbed7afc5502f658992d2cfa0c1a89941ae9740f7547ee3840c9687e9a6b63`，root之后仅只读核对，无新注释／保存。下一建议`PitchControlPoint.clone`→另一库组add→副本pitch独立修改，利用样例track6/ref9既有Point和track0/ref1无Control目标、已有完整clone／增删／setter证据及修复后pitchControlsRead helper；仅只读选题，未启动调查／host。三库descriptor正向／合成、其它Control目录业务、离线有界取消／完成消息寿命及UI／复杂回调继续开放。后续先核当前身份，不重复已验装配或为registry就绪轮询／重启。下方均为历史时点。

## 2026-10-21 当前接续：Track复制与两笔历史已完成

owner保持`retake-core/fixed-deployment-v1/report.json`：PID39716／FILETIME134369901460255548／start2026-10-20T17:15:46.0255540Z，DLL SHA256仍为`320c1034524e37fb289760e173d9b6dc452756e79aa7c4ae70aa46a675f4215e`。原样例及deployment副本SHA仍为`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。复用`ref-clone/helpers-v1`，没有C／layout修改、产品或helper重编、部署／重启；仅Sol代理。

最新closed native reference为`captures/revalidation-20261020/track-clone/live-v1/report.json`，SHA256 `7b9c3e41a3205f8322ebd66fe9199e38039a4301be4409f04131fc2bec549095`：`passed_track_clone`、restored=true、pending_remote_completion=false；独立`replay-v1`为`passed_track_clone_raw_evidence_replay`，SHA256 `6a62824352454bbd88f19d7e7e67ed48cc62b1335ac0d3dbf7d923179beef671`。source C6→clone C11／Lua12，空main组与10个extra Ref，pan0→0.375仅副本；原11轨captured fields、28库组及全部原Note模型保持。两笔C history、fresh owner重取、原attached add拒绝、官方displayOrder推移／恢复与current一致均通过。首次main UUID为e297e01a-37b7-4ecd-a561-375c3356868f，redo为7e2c50f4-9ba7-4a3d-894c-0916c1c5c323；不要求跨构造相同。实际current0→11→6，最终重开回0。最终完整模型／TimeAxis／current／history0/0/clean与文件恢复、全部owner释放及session inactive／commits19通过；没有pending job。

静态index SHA256 `96fbb64d1919ca489e9426dcf7e1ed081072625f1b2aa3ea4f85aa4946f07a8f`，`root-review.json`独核48函数及8表原字节、全部当前IDA singlechunk与PE runtime overlap分别记录。Track copy／redo均保持新生main UUID；pan history通过轨索引及Mixer子对象分类重新解析。最新IDA保存并读回SHA256 `08627cef42714f6ab408e6a58bb5fae537a53055f1f0a4aa8cb2ba56edcff454`。root之后仅只读核对，无新注释／保存。

`track-clone/host-after.json`于UTC2026-10-21T03:10:55核同owner／DLL／两份fixture、inactive／commits19、无probe及10秒存活。下一项为`SV.create('NoteGroupReference')→setTarget(既有库组)→Track.addGroupReference`首次绑定业务；既有BODY只允许空target，第二次绑定应拒绝，不对setTarget虚构undo。静态setTarget／factory与当前Ref add/history证据可复用，仍未开始该实机。三库descriptor正向／合成、离线有界取消与完成消息寿命、UI／复杂回调继续开放。后续先读本节并核当前身份，不重复已验clone或为registry就绪轮询／重启。下方均为历史时点。

## 2026-10-20 当前接续：引用复制、跨轨道挂接与两笔历史已完成

owner仍为`retake-core/fixed-deployment-v1/report.json`：PID39716／FILETIME134369901460255548／start2026-10-20T17:15:46.0255540Z，产品DLL SHA256 `320c1034524e37fb289760e173d9b6dc452756e79aa7c4ae70aa46a675f4215e`。原样例及该deployment测试副本SHA仍为`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。仅构建`ref-clone/helpers-v1`（timeaxis／library-read／ref-ranges-read），无C／layout／产品修改、部署或重启；仅Sol子代理。

最新closed native reference为`captures/revalidation-20261020/ref-clone/live-v1/report.json`，SHA256 `78312b581c48a158897b54d06acd8c240a91c49e2b013c7c25bcadc1e781440f`：`passed_ref_clone`、restored=true、pending_remote_completion=false；独立`replay-v1`为`passed_ref_clone_raw_evidence_replay`。Csource track6/ref5→destination track0/ref3，Lua返回4；target UUID6824f696-94cf-4647-8f48-b811a7935241的9Note共享，timeOffset126302400000及raw bounds124185600000／132652800000保持。复制local descriptor后有效声库按目的Track由Hayden 2变为Natalie 2、保留spanish/xsampa覆盖；副本pitchOffset0→1，原Ref／28库组及全部原Note模型保持。attached原Ref重复add原生-32005，正常getter继续；两笔C undo／undo／redo／redo／undo／undo、fresh Ref读回及每次history前临时owner释放均由实际raw RPC cursor复算。原生重开后捕获模型／TimeAxis／current／history0/0/clean及文件恢复通过。`host-after.json`于UTC2026-10-21T02:52:21核同身份／DLL／两份fixture，inactive／commits18，无probe且10秒存活；下一实机仍先核身份。

`ref-clone/static-v1/index.json` SHA256 `f51cabd9130947c02e069cbce34d9f91eb879bf021d9eee38ebe5d0e0e26f30e`；完整新／复用函数及表原字节独核，当前IDA完整chunk与PE runtime overlap分别记录。Ref UUID新生，add redo用String copyassign恢复saved UUID并按target UUID绑定当前库组；offset动作按Track路径／Ref索引解析，非持有旧Ref raw。本次没有Ref UUID的runtime getter，不签核任意路径失效或metadata／Retake全部复制。最新IDA保存并读回SHA256 `5a630ecc12a02fcce0b50d6efda73abbd3d8a5213930823bec7e0624aa20297e`；root之后仅只读核String赋值，无新注释／保存。

验收表更新Ref.clone／Track.addGroupReference的限定业务结论。下一继续Track.clone；三库descriptor正向／合成、离线有界取消／完成消息寿命、UI／复杂回调保持开放，不重复已验引用重建机制。下方均为历史时点。

## 2026-10-20 当前接续：非空Group复制与重建后的Note历史已完成

owner仍为`retake-core/fixed-deployment-v1/report.json`：PID39716／FILETIME134369901460255548／start2026-10-20T17:15:46.0255540Z，产品DLL SHA256 `320c1034524e37fb289760e173d9b6dc452756e79aa7c4ae70aa46a675f4215e`。原样例及deployment测试副本SHA仍为`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。仅构建`group-clone/helpers-v1`独立library reader，未改产品或layout、未部署／重启；仅Sol子代理。

最新closed native reference为`captures/revalidation-20261020/group-clone/live-v1/report.json`，SHA256 `eb705e1531df159e0d5d8540605a0d3e91e1c09fe48fc6cc39ea4f89adeb06b0`：`passed_group_clone`、restored=true、pending_remote_completion=false；独立`replay-v1`为`passed_group_clone_raw_evidence_replay`。源为库index0／UUID56a3c470-ed6b-4797-aa5c-ae21aa352877的23Note组；副本UUID c3d636b7-2f56-46a7-85df-fd98a0a50ad7、Lua追加index29。完整七字段与文件一致，所有原Group／Note地址保持，副本地址独立；释放最初wrapper后raw状态及地址保持，重取后首Note pitch59→60且原组不变。attached原组add原生-32005保持；两笔C undo／undo／redo／redo／undo／undo、fresh对象读回及全部owner／通知／原生重开后的完整捕获模型、TimeAxis、current和history0/0/clean恢复通过。`host-after.json`于UTC2026-10-21T02:32:16核同身份／DLL／两份fixture，inactive／commits17，无probe且10秒存活；下一实机仍核身份。

静态`group-clone/static-v1`的index SHA256 `8c1fd9d07c83f609e83f6772072bebd70a6e716df754219cebe1cedb7bca7b4b`，`history-link-static-v1`为`6fc7a53552102d4cd92e23b7b720dfcf39a34c37fe136abaf4d10794ee7d21b0`；root另核原字节、当前IDA完整单chunk及PE runtime overlap。Group UUID新生，Note UUID保留，Automation仅base tree，任意metadata payload递归独立未证明；正常释放不等于OOM／unwind。Note action按root ID和index/type路径重新解析当前模型，非旧raw或Group UUID查找；仅本次同索引重建顺序，不提供失效路径安全。最新IDA已保存并逐字读回，SHA256 `b582b566baaf8dea04ec77a73c7c4ad7ae37c09d3f0f2a928bad6f2faeada03d`。

验收表更新四条clone／库方法的限定业务结论；未新增公开C接口或私有运行时ABI。下一继续其它模型复制／引用的业务缺口；三库descriptor正向／合成、离线有界取消／完成消息寿命、UI／复杂回调保持开放，不重复本次已验同索引机制。下方均为历史时点。

## 2026-10-20 当前接续：Ref裁剪区间也已完成

owner仍为`retake-core/fixed-deployment-v1/report.json`：PID39716／FILETIME134369901460255548／start2026-10-20T17:15:46.0255540Z，产品DLL SHA256 `320c1034524e37fb289760e173d9b6dc452756e79aa7c4ae70aa46a675f4215e`，源／副本SHA均`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。仅构建`ref-time-range/helpers-v1`独立诊断，产品无重编／部署／重启；仅Sol子代理。

最新closed native reference为`captures/revalidation-20261020/ref-time-range/live-v1/report.json`，SHA256 `23d1b16b3aa08c3b27ce44fd9ef940b20c6f07b6e3102df095f6c864605c422a`：`passed_ref_time_range`、restored=true、pending_remote_completion=false；独立`replay-v1`为`passed_ref_time_range_raw_evidence_replay`。16个完整original／loaded gates，全部42ref raw pair匹配文件、20负end保留；track6／ref5（reference UUID a1a06425-5202-4113-89b5-f1d83a405743）正区间两界实际改变，offset126302400000及所有Note／其它引用保持。duration0不同onset拒绝保持，单笔undo／redo／undo、四次新Ref的onset／duration／end／timeOffset与完整恢复通过。`host-after.json`于UTC2026-10-21T02:04:51核同身份／DLL／fixture，inactive／commits16、无probe和10秒存活；下一实机仍核身份。

当前layout较产品冻结头多两个独立诊断块：原`SV_PROBE_RETAKES`和新`SV_PROBE_REF_RANGES`。实际helper冻结头按两块精确剔除及正常C／C++预处理等于产品；`diagnostic_layout.additional_blocks`只允许这一额外Ref块，产品源码与预处理参数不启用任一guard。验收后仅在Ref guard内补旁注，`comment-applicability.json`核启用Ref guard的C／C++预处理与实际helper冻结头完全相同。不要误称全header hash保持，也无需为注释重编产品。

Note复合时间与Ref裁剪分别关闭；下一从模型clone的真实复制独立性推进目录余项。离线取消／join及完成消息寿命仍按下方`audio-acquisition/static-v3`具体阻塞保留，不直接start；三库descriptor正向／合成和UI／复杂回调仍开放。最新IDA保存仍为`079c9e7731e958f1784cb83b982e50a4b04ac5d5d897b6c201a355fdb8f1dc18`，本Ref批次复用已有静态证据、无新IDA修改。以下为历史时点。

## 2026-10-20 当前接续：Note复合时间写入通过；离线任务保留具体阻塞

owner仍为`retake-core/fixed-deployment-v1/report.json`的PID39716／FILETIME134369901460255548／start2026-10-20T17:15:46.0255540Z；产品DLL SHA256仍为`320c1034524e37fb289760e173d9b6dc452756e79aa7c4ae70aa46a675f4215e`。原样例及该deployment副本SHA均`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。本轮无产品构建／部署／重启；子代理均Sol。

最新closed native reference为`captures/revalidation-20261020/note-time-range/live-v1/report.json`，SHA256 `c1e31d0e7580cdcc1c0f687651e02d711fd5c908ea021a2e40375bcb0b51ee11`：`passed_note_time_range`、restored=true、pending_remote_completion=false；独立`replay-v1`为`passed_note_time_range_raw_evidence_replay`。沿用`audio-acquisition/native-helpers-v1`及同产品，7段完整original／loaded gates。实际普通bridge改变track0／ref1／note0的onset／duration（+1／-2），duration0在不同onset输入下原生-32005且完整状态不变；一笔事务undo／redo／undo，四次新Note句柄读回及所有owner释放，原生重开恢复完整模型／TimeAxis／current／history0/0/clean。`host-before.json`和`host-after.json`核同owner／DLL／两份fixture及无probe，最后inactive／commits15，UTC2026-10-21T01:53:38；下一实机仍核身份。

`audio-acquisition/static-v3/{index,checkpoint,root-review}.json`关闭离线任务的静态寿命问题：owner+448实时stream与+456离线task不同；task+18嵌同步source。自然完成要后续callback析构writer、release source后signal event，随后仍排借用task指针的restore-speed GUI消息。取消仅nominal200ms timed wait，非join；析构unregister等callback锁可被无取消／deadline的B53360同步pull阻塞，writer失败结果还被忽略。未执行离线start，未新增导出功能；下一最小前提为有界readiness／取消及完成消息寿命／文件错误结果，不重做已核等待链。

25函数／5表／200.0常量原字节已独立核；3叶函数无PE runtime entry，4处PE结束含额外CC或NOP，明确记录而非宣称全部exact边界。6条IDA注释保存读回，最新IDB SHA256 `079c9e7731e958f1784cb83b982e50a4b04ac5d5d897b6c201a355fdb8f1dc18`。下一实际业务为Ref.setTimeRange的原始clip bounds观测与修改／拒绝／history，静态已有且区别于timeOffset；推荐track6／ref5的正区间，避免负end默认值误回写。三库descriptor正向／合成、其它目录及UI／复杂回调继续开放。下方均为历史时点。

## 2026-10-20 当前接续：exact-PID真实伴奏音频已验收

当前owner仍是`retake-core/fixed-deployment-v1/report.json`的PID39716／FILETIME134369901460255548／start2026-10-20T17:15:46.0255540Z，DLL SHA256仍为`320c1034524e37fb289760e173d9b6dc452756e79aa7c4ae70aa46a675f4215e`。原副本仍在该deployment的`fixture/Sample Project.svp`，源／副本SHA均`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。本轮没有产品重编、部署或重启；仅Sol代理。后续执行仍先核当前身份。

最新closed native reference为`audio-acquisition/process-live-v4/report.json`：`passed_host_process_audio`、restored=true、pending_remote_completion=false；独立`process-replay-v1`为`passed_host_process_audio_raw_evidence_replay`。`native-helpers-v1`（playback／timeaxis）严格编译，worker实际C seek0／play／pause／seek0及8个native终态正常；初末原样例及中间已知伴奏fixture均按独立文件核完整模型和clean history。新fixture保留一个无Note主组的原vocal轨、去掉其library引用，数据库字段不改；避免only-instrumental时宿主自动补轨。原样例及副本不变。

`tools/process_audio_capture.cpp`为独立Windows进程loopback程序，当前冻结构建`process-capture-build-v2`；exact PID／FILETIME及include-target-process-tree，activation／capture限时，采集完成Stop及全部本地资源收尾；没有宿主注入、回调hook或借用队列调用。`audio-playing.wav`实际286560帧／48000Hz／stereo16，独立最强一秒峰997／1499Hz、对应频带比0.99999579／0.99999634。paused对照47040帧及playing尾部50ms仅1LSB；不把该尾部观察扩称绝对pause延迟、回调quiescence或设备格式。`process-identity-rejection-v1`核FILETIME+1在音频激活和输出文件创建前拒绝。

保留未通过实验：`process-live-v1`仅加载后wrong trackCount预期，`v2`仅本地fixture准备StopIteration，`v3`C seek因未请求playbackRead而取得NULL、合法-2；三次都完整恢复、pending=false且未启动采集。v4修正探针后同DLL成功，没有为工具错误重启。`host-after-process-audio.json`为终态只读通过：同FILETIME／DLL／两份fixture、session inactive／commits14，无probe或pending。最新IDA保存仍是下方audio callback静态checkpoint，本轮没有新IDA修改。

已关闭已知伴奏的实际输出观察；三库descriptor正向／直接绑定／声学合成、第5批目录余项、离线render完成／取消／释放及第7批保持开放。下一实质问题为B55230→B54F90→B54D60之后的任务执行／完成／cancel／join／writer析构；复用`audio-acquisition/static-v2`，不重做pull或无界readiness等待。下方章节均为历史采集时点。

## 2026-10-20 当前接续：Retake及修复后Curve验收已完成

当前owner为`captures/revalidation-20261020/retake-core/fixed-deployment-v1/report.json`：PID39716／FILETIME134369901460255548／start2026-10-20T17:15:46.0255540Z；DLL SHA256仍为`320c1034524e37fb289760e173d9b6dc452756e79aa7c4ae70aa46a675f4215e`。测试副本在该deployment的`fixture/Sample Project.svp`，源／副本SHA均`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。宿主因诊断损坏作必要替换，产品未重编；原PID50164及恢复对照PID35772均为历史owner，不能再使用。仅用Sol子代理，不恢复Astra。

最新closed native reference为`retake-core/live-v2/report.json`：`passed_retake`、restored=true、pending_remote_completion=false；独立`replay-v2`为`passed_retake_raw_evidence_replay`。样例track0／ref1／note0（C零基；UUID56a3c470-ed6b-4797-aa5c-ae21aa352877）经getNumNotes确认后取Note／Retakes。生成ID1的三seed为1／0／1，liked=false、aux1；保留base0，激活及删除ID1，各一笔事务，九步undo／redo／undo及逐阶段完整模型一致。不存在的active ID为VOID无变化。静态两个直接动作不等于实机action节点计数；未验音频、删除base0、其它flag组合或失效Retake wrapper。

诊断helper旧组合终态重复释放同一`s_ptrId`：String release不清输入槽，automation和pitch清理先后消费了同一owner。修为`probe_thunk_cache.h`的单次GUI清理，先清缓存／env再释放局部owner；实际header离线回归及严格automation／FX／attribute构建通过。`fixed-curve-live-v1`与`fixed-curve-replay-v1`通过真实改点、history、完整重载和清理，替代下方旧curve-wire记录的cleanup验收；旧raw业务证据保留。`cached-id-static-v1`保留完整intern／release及旧DLL反汇编，IDA保存并读回，checkpoint SHA `5e5e46009264a0c19e1c6528cef6df7f7835e121e1414ba672e3f83480fd79a3`。

失败证据仍在：`live-v1`于getNote、所有Retake写入前连接中断；`failure-observation-v1`核exact PID50164已不存在和同PID C0000374 VEH，原控制器未保存exit code。恢复宿主上的`read-control-v1`及独立复算通过；旧组合helper的`curve-predecessor-control-v1`随后失败，未把聚合读取-5冒充FX C返回。发现的重复释放是明确诊断缺陷，但不能由检测栈直接归因PID50164的具体损坏写入。`mixer-failure-v1`仅本地准备时误读Process.pid，未启动native job；对应旧宿主已由exact-owner部署替换，没有遗留远程操作。

`helpers-v3`是当前严格Retake／Curve helper；`offline-v1`完整原生回归exit0。`compiled-sources-current/report.json`证明产品源码及四产物保持：layout唯一新增块仅在SV_PROBE_RETAKES启用，未定义时C／C++预处理与冻结产品完全相同。实机后只更新了块内证据旁注，当前与helper的诊断代码／类型／常量及启用guard的预处理也相同，不能声称整个header hash未变。

`host-after.json`为只读终态通过：同FILETIME／DLL／fixture、session inactive／commits3，无probe、无pending；native重开后的完整模型／TimeAxis／current／history0/0/clean及文件恢复已由live/replay核定。执行下一实机前仍重新核身份。第5批Retake代表性范围完成，下一推进音频真实pull限量采集与自动停止／释放前提；第3批正向、目录余项、第6、7批保持开放。以下章节均保留其历史时点。

随后只做音频静态调查，无新宿主操作：`audio-acquisition/static-v2`闭合producer B52430→B52290→B53360、代次／active发布门、ready／retired队列所有权与销毁。B53360等待B437A0就绪无取消／deadline，外层过期检查仅在返回后执行，不要在GUI直接调用它来强制计算。离线B55230→B54F90→B54D60只保留启动／writer线索，cancel／join／最终销毁未闭合。`callback-static-v1`完整ED93E0与PE runtime-function边界相符，核外层self+18h及processor+48h锁；未证明它与实际sample／stream的连接或所有调用者，因此不授权采集hook卸载。最新IDA已保存并读回，SHA `5801f8bf3fe3c196a8be094233ce3533f68008ab994cbed63469cfe175c5c39c`。下一最小路径为查清真实callback fence，或实现exact-PID的系统音频采集；Windows版本26100仅是系统前提观察，尚未实现／执行process loopback。不能用现有全系统loopback脚本归因宿主输出。

## 2026-10-20 当前接续：普通bridge曲线点集已验收

当前owner仍为`installed-database-descriptor/deployment-v1/report.json`：PID50164／FILETIME134369844551881100／start2026-10-20T15:40:55.1881100Z，DLL SHA256 `320c1034524e37fb289760e173d9b6dc452756e79aa7c4ae70aa46a675f4215e`。副本位于该deployment的`fixture/Sample Project.svp`，源／副本SHA均`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。本轮无产品重编、部署或重启；子代理仅用Sol，不恢复Astra。

最新closed native reference为`captures/revalidation-20261020/curve-wire/live-v1/report.json`：`passed_curve_wire`、restored=true、pending_remote_completion=false；独立`replay-v1`为`passed_curve_wire_raw_evidence_replay`。普通bridge将四个无序／重复嵌套点对规范为三点，文件／完整native官方getter／原始树核原208点及undo／redo／undo，小结果实际wire读回。拒绝非法嵌套token后正常调用可用，redo后重新取得Curve；所有owner释放，原生重开后完整捕获模型／TimeAxis／current／history0/0/clean及文件恢复。复用既有14个完整静态函数，不重跑原有Control矩阵。

`curve-wire/helpers-v1`严格构建通过；`compiled-sources-current.json`核产品源及四产物保持、诊断源码单列。`host-after.json`确认同owner／DLL／两份fixture，session inactive／commits31，无probe或pending操作。后续执行仍须重新核身份。

后续静态前置：`audio-acquisition/static-v1`保存5个完整pull／mix／clear／release函数及两表，确认实际E5E4B0→AB70E0→B52770链、16B借用block和planar float32 buffer；缺队列可静音，不能充当ready/completion。后续限量被动观察宿主真实pull，不直接调用／释放借用stream。离线任务构造、完成／取消和queue producer仍未核。`retake-core/static-v1,v2`核三core及9个插入／动作函数，独立entry和action内副本、active与增删undo/redo已静态闭合，注释保存读回；latest IDB SHA `580b72a410f31264d419bfae1d7f8ec3d9203cac6ae243ba3294d518d66d8c4d`。下一实机仅操作新生last ID1，保留base0，独立核count／active／seed记录及三事务history；不能把seed改值叫波形生成。

第3批descriptor正向／三库绑定、第5批Retake等目录余项及第6、7批仍开放，不重复空manager／启动实验。以下章节保留历史采集时点。

## 2026-10-20 当前接续：回调寿命及bridge结构化真实写入已验收

当前owner保持`installed-database-descriptor/deployment-v1/report.json`的PID50164／FILETIME134369844551881100／start2026-10-20T15:40:55.1881100Z，DLL SHA256 `320c1034524e37fb289760e173d9b6dc452756e79aa7c4ae70aa46a675f4215e`。副本仍为该deployment的`fixture/Sample Project.svp`，源／副本SHA均`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。本轮未重编或更换产品、未重启。

最新closed native reference为`captures/revalidation-20261020/callback-lifetime/live-v2/report.json`，status=`passed_callback_lifetime`、restored=true、pending_remote_completion=false。嵌套事件模型的独立owner、两Note按index／parent UUID核身份、collector释放后可用、非空队列与2500ms timer同GUI原生重载、新session单次timer及旧deadline后无污染已核；78ms内完成reload，host ticks差5797ms。`live-v1`错误假设same model必须same token的失败与完整恢复保留；新完整B83310证据及saved-and-readback IDA注释在`static-v1`，说明Lua table每次转换可生成独立外wrapper。

独立`callback-lifetime/replay-v2`为`passed_callback_lifetime_raw_evidence_replay`。`replay-v1`仅工具误要求finish响应恰为ok字段而忽略真实commits附加字段，失败保留；修正后只离线复算，没有新增host操作。

`structured-writes/live-v1`为`passed_structured_writes`，独立`replay-v2`为`passed_structured_writes_raw_evidence_replay`。真实bridge稀疏FX改值与一笔撤销事务、scale非undo保持与显式恢复、非法嵌套token前置拒绝及完整模型／history／文件恢复通过。`replay-v1`仅验证器未记其自身来源角色而失败，修后仅离线复算，无额外host调用。

`callback-lifetime/helpers-v2`严格编译；helper v1只完成编译，补宿主时钟观察后才用v2验收。`compiled-sources-current.json`核产品源及四产物与既有完整构建保持，诊断probe输入单列。`host-after.json`只读终态通过：同owner／DLL／两份fixture，session inactive／commits30，无probe或pending操作。后续操作仍须重新核对进程身份。

第4批代表性范围及第5批FX／scale首组完成，不能外推任意对象／异步／并发寿命。下一步推进余下目录业务族与音频取得／渲染自动完成和释放前提；第3批producer正向／三库绑定、第6、7批保持开放，不重查空注册表、不操作授权cache或为就绪反复重启；子代理只用非Astra模型。下方章节保留其历史时点。

## 2026-10-20 当前接续：Track／嵌入子对象及跨入口session已验收

继续沿用`installed-database-descriptor/deployment-v1/report.json`的PID50164，creation FILETIME134369844551881100，start2026-10-20T15:40:55.1881100Z，DLL SHA256 `320c1034524e37fb289760e173d9b6dc452756e79aa7c4ae70aa46a675f4215e`。副本仍为该deployment下`fixture/Sample Project.svp`，源／副本SHA均`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。本轮无产品构建、部署或重启；后续执行前重验身份。

最新closed native reference为`captures/revalidation-20261020/mixed-session/live-v2/report.json`：`passed_mixed_session`、restored=true、pending_remote_completion=false；独立`replay-v1`为`passed_mixed_session_raw_evidence_replay`。C轨名／bridge音高／legacy轨名混用、两事务六步history、原生错误恢复、finish／C end的callback epoch和新timer已核。此前`live-v1`因probe未准入end而run terminal20，未执行该动作；完整恢复后修helper，`track-weak-lifetime/helpers-v2`严格编译并完成v2，无产品变化。

`track-weak-lifetime/live-v1`及`replay-v1`首轮通过Track／嵌入Mixer／mainRef weak场景，含五次原生拒绝、正常调用继续、三代对象及两次undo／一次redo；undo新主组UUID仅按官方getter核对，不强造原UUID。全部owner释放，最终原生重开后完整模型、TimeAxis、current、history0/0/clean及源／副本恢复。新析构函数完整原字节证据与已保存IDA注释在`track-weak-lifetime/static-v1`；产品源及四产物适用性在`compiled-sources-current.json`，probe输入与产品源分开记录。

第4批其余callback持有／非空队列／待执行timer重载继续开放，随后第5批bridge FX／scale真实改值。第3批descriptor正向及三库绑定仍未验，不能把旧登录会话库存外推当前就绪；不重复刷新／重启／操作账户缓存。仅用非Astra子代理，不恢复原Astra代理。下列章节按历史采集时点理解。

`mixed-session/host-after.json`只读终态为`read_only_transport_passed`：同FILETIME／DLL／两份fixture，session inactive／commits24，无probe或pending操作。下一次实机仍须重新核对身份；不必为已有通过场景重启或重复验收。

## 2026-10-20 当前接续：安装版本入口已实现，Note weak组合已验收

当前owner为`captures/revalidation-20261020/installed-database-descriptor/deployment-v1/report.json`：PID50164，creation FILETIME134369844551881100，start2026-10-20T15:40:55.1881100Z，DLL SHA256 `320c1034524e37fb289760e173d9b6dc452756e79aa7c4ae70aa46a675f4215e`。本批一次必要部署替换旧30584；新进程自然观察30秒后原生打开该deployment下`fixture/Sample Project.svp`。源／副本SHA均`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。执行前仍需重验可变进程身份。

`installed-database-descriptor/build-v1`完整SDK／adapter及原生回归退出0，`compiled-sources-current.json`核当前全部SDK／adapter产品源和四项产物逐字节匹配。新增C `sv_singers_get_installed_database`及两个shared RPC已实现，锁内七String producer路径只静态／隔离验证；`live-v1`真实worker C和raw C dispatcher观察NOT_READY，输出及guard完整保持、冷态／caller即时环境保持、绑定未尝试、模型/history不变。`replay-v1`独立重放通过，但两者明确`positive_completed=false`，不能标成安装descriptor正向或三库绑定完成。旧进程的`current-registry-v1.json`和`host-before-build.json`保留原时点；本批不操作账户／授权cache或循环刷新。

最新closed native reference为`captures/revalidation-20261020/note-weak-lifetime/live-v1/report.json`，status=`passed_note_weak_lifetime`、restored=true、pending_remote_completion=false；独立`replay-v1`为`passed_note_weak_lifetime_raw_evidence_replay`。真实删除后旧Note token receiver／参数拒绝、undo重新取得新Note而旧token不复活、redo使替代token失效、再次undo重新取得及完整恢复通过。全部owner释放，原生重开样例副本后history0/0/clean，模型／TimeAxis／current和文件字节恢复。`host-after.json`为只读终态通过，inactive／commits10、无probe、同FILETIME/DLL/fixture，无pending操作。

下一步为第4批其它模型／嵌入子对象与跨入口session组合，随后第5批bridge FX／scale真实改值；第3批producer正向、三库直接绑定／合成及第6、7批仍开放。用户明确禁止Astra子代理，原三个已停止；后续子代理只用非Astra模型，不恢复它们。

## 2026-10-20 当前接续：第2批列明的RPC收尾缺口已关闭

当前owner为`captures/revalidation-20261020/rpc-session-cleanup/deployment-v1/report.json`：PID30584，creation FILETIME134369820022914219，start2026-10-20T15:00:02.2914210Z，DLL SHA256 `66888428ec4d0d9de6dc595e3cf581c97a2364b935218c2e5c72ec795124c8ed`。只部署一次；此前PID29952为历史归属。当前测试副本为该deployment下`fixture/Sample Project.svp`，源／副本SHA均`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。下次操作前仍须重新核验身份。

本批`build-v2`完整SDK／adapter及离线回归通过，`compiled-sources-current.json`确认171份SDK／adapter源码及4项产物精确匹配。最新closed native reference为`rpc-session-cleanup/live-v2/report.json`：`passed_rpc_session_cleanup`、restored=true、pending_remote_completion=false；独立`replay-v1`为`passed_rpc_session_cleanup_raw_evidence_replay`。批量插入在root前捕获归属并统一早退收尾；工程声库列表统一count／scan／zero／error收尾，caller保留，installed不额外激活或回退；建轨直接name／singer重复在操作前拒绝。

实际导出C覆盖冷态／caller导航拒绝、五项工程绑定列表、容量／长id和重复参数；冷态两个音符与Unicode新轨的C／官方读回、undo／redo／undo通过。新轨add／redo选中本轨，undo选中合法存续轨，每阶段官方索引读回与C一致；redo新主组UUID重新获取并与官方一致，其余完整模型保持。最终原生重开副本，采集模型、TimeAxis、current、history0/0/clean和文件字节恢复。`host-after.json`终态`read_only_transport_passed`、inactive／commits37、无probe、同owner/DLL/fixture保持，无pending操作。

保留失败：`build-v1`因新增分派测试漏带建轨要求的jsonrpc版本而失败，修正测试后build-v2通过；`live-v1`因工具错误要求建轨后current保持0而失败，已完整恢复且无pending。历史原始记录同样显示建轨／撤销会改变当前选择；修正工具后沿用同一DLL完成live-v2。预检另复用了已有redo重建主组UUID证据。两次执行工具快照分别保留，工具修正未改变产物或额外部署；建轨仍要求显式jsonrpc版本，见wire合同。列表分配失败仅静态收尾检查，installed共享wire的新增边界仅隔离证据，不扩称新库存就绪、音频或任意对象寿命保证。

下一步进入第3批：基于已有`installed-database-descriptor/static-v1`的producer，落实准确name／opaque version选择、锁内七String初始化／复制／释放和锁外复用数据库setter，完成三库直接绑定验收。第4批已有Note weak-target完整静态链可复用，下一必要场景为删除后旧token的receiver／参数拒绝及undo／redo重新查询；尚未实机。第3至7批继续开放，下方状态均保留原时点含义。

## 2026-10-20 当前接续：scalar／轨名边界与库组引用组合已验收

当前owner为[`scalar-boundaries/deployment-v1/report.json`](../captures/revalidation-20261020/scalar-boundaries/deployment-v1/report.json)：PID29952，creation FILETIME134369799702693814，start2026-10-20T14:26:10.2693810Z，DLL SHA256 `20207d2ea63d1239e8c1f06f86c0659fbc47ebb2166dccdb90948cb4fb31358e`。当前副本为该deployment下`fixture/Sample Project.svp`；源／副本SHA均`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。此前PID45160的记录为历史归属，后续操作仍须重新核验当前身份。

证据根`captures/revalidation-20261020/scalar-boundaries/`。`build-v1`完整SDK／adapter及离线回归通过；最新closed native reference为`live-v1/report.json`，status=`passed_scalar_name_boundaries`、restored=true、pending_remote_completion=false。15项实际导出C边界覆盖冷导航、重复参数、响应容量／长id、caller保持及main-ref拒绝；五笔真实写入为Ref pitch、轨名、caller Ref pitch／轨名及lyrics，实际读回和历史恢复通过。现有bridge另完成正常library Ref创建／挂接，先释放临时token，再undo／redo／undo验证完整采集模型。旧`sv_track_add_main_ref`仍真实拒绝attached Track；主引用已存在于embedded索引0，没有新增普通成功入口或放宽detached-only C合同。

`replay-v1`独立复算原始请求、响应、C快照、fixture及原／loaded bytes通过；live和replay均首轮完成，无工具假设修正或失败重跑。最终采集模型、TimeAxis、current、history0/0/clean及文件字节恢复。`compiled-sources-current.json`确认171份SDK／adapter源码与4项产物精确匹配冻结构建；`host-after.json`为`read_only_transport_passed`，同owner、session inactive／commits16、无probe，DLL及两份fixture哈希保持，无pending操作。

本批不证明波形／可听输出、任意对象生命周期或新建共享引用后的多引用编辑传播。mock及shared `sv_get_voice`新增边界的隔离回归不作为新live voice验证；不能推定PID29952的三库已ready。第2批余下batch-notes／singers冷session收尾及`sv_add_track`重复参数准入，阶段3–7仍开放；descriptor producer沿已有静态证据继续，不重做已核问题。下方owner、未完成项与结论均保留其历史采集时点。

## 2026-10-20 当前接续：读取、混音及控制RPC已验收

当前owner：`captures/revalidation-20261020/product-controls/deployment-v1/report.json`，PID45160，creation FILETIME134369778914480578，start2026-10-20T13:51:31.4480570Z，DLL SHA256 `db1d9577432958ebe78fbd8ebda412da6ac19bb3133929a764adc8d13b66638b`。旧PID44572已exact-owner替换，本批一次部署、启动观察30秒，再native open字节一致副本；源/副本SHA仍`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。没有账户、授权或cache操作，不推定重启后的声库就绪。

证据根`product-controls/`：`build-v1`完整SDK/adapter与离线回归exit0；`live-v2/report.json`为最新closed native reference，status=passed_strict_product_reads_and_controls、restored=true、pending_remote_completion=false。六读取、九控制和mixer的实际字段/状态、非零offset26107200000、Unicode轨名、三字段FX保持及原生三记录undo/redo/undo、caller session、seek/play/pause通过；最终native重开history0/0/clean。`replay-v1`独立核raw请求/响应、C快照、独立fixture、原/loaded bytes、owner及冻结构建通过。`live-v1`只读准备阶段因测试无条件要求inactive session.finish成功而失败，完整收尾保留；修工具后同DLL v2，没有额外部署。执行工具两份快照分开核hash。

`compiled-sources-current.json`核当前166份SDK/adapter源和四产物逐字节保持；`host-after.json`核同FILETIME、inactive/commits14、无probe、DLL和两份fixture保持，无pending操作。helper未采集automation，不外推曲线/音频波形或任意生命周期。本批只复用既有C owner，无新地址、签名或IDA待保存修改。

下一步：第2批余下scalar/name在root getter前捕获session归属、统一失败收尾、重复字段拒绝与写入前完整响应门禁；main_ref的project Track始终attached而C只接受detached，需要修真实拒绝/清理并明确可用产品合同，不能假称新增成功。随后第3批继续既有`installed-database-descriptor/static-v1`的AAB6F0 producer；不要重做已核静态问题，也不要零初始化七个native String。第4至7批仍开放。以下owner及“下一项”均为历史采集时点。

## 2026-10-20 当前接续：publication清理与tune/pitch已验收

当前owner：`captures/revalidation-20261020/owner-publication/deployment-v1/report.json`，PID44572，creation FILETIME134369754980796189，start2026-10-20T13:11:38.0796180Z，DLL SHA256 `84d1d83892d2454da596ad1a66a3eeaf3c5aac65748f51b3a60bd608bffc4b78`。旧PID17108已exact-owner替换，只部署一次，启动观察30秒后native open字节一致样例副本。源/副本SHA仍`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。未操作账户/授权/cache，不把重启后的库存就绪视为已验收。

证据根`owner-publication/`。`build-v1`完整SDK/adapter及离线回归均exit0，产品源冻结；`helpers-v1`严格编译。`live-v1/report.json`为最新closed native reference：status=passed_owner_publication_and_real_tune_pitch、restored=true、pending_remote_completion=false。实机C小容量/长id创建失败后同槽代际增长、collector无遗留、既有Project句柄保持；原caller/inactive/cold环境分别保留或收尾。tune两个别名真实masked位值、稀疏/no-op及undo/redo/undo；pitch请求61.9实际存储/返回61，既有首个非空组的完整模型/history恢复通过。该组仅一个现有引用，不宣称多引用传播。

`replay-v1`独立核原始请求/响应、native终态、完整原/loaded bytes、文件投影、实际DLL与冻结产品。工厂按现有合同返回Unknown类型，验收使用全限定Note.getPitch；构建后仅修正测试假设并保留两份执行工具快照，没有重建产品。`compiled-sources-current.json`核当前全部SDK/adapter源及四产物与build-v1逐字节一致。`host-after.json`确认同FILETIME、inactive/commits13、无probe及fixture/DLL保持；最终native重开history0/0/clean。无pending操作，无需重复重启或重跑已完成业务。

下一批：第2批剩余mixer、选区/选轨、history、播放与旧读取参数。第1批完成，tune/pitch子包完成，vibrato/pitchShift明确未定义而整单拒绝。第3批静态已找到`0x140AAB6F0`官方descriptor producer，证据在`installed-database-descriptor/static-v1`和`ida-v1/checkpoint.json`；有效ABI为void(borrowed version*, initialized owned String[7])，不是反向lookup70AFD0。尚未调用，不要直接把零初始化内存当七个String。先沿现有持锁installed筛选与owned version pair核只读生成/释放，再接新绑定入口；不得调用授权恢复/refresh。以下旧owner和“下一项tune”等文字仅为历史采集时点。

## 2026-10-20 当前接续：回调交付、声库别名与TimeAxis写RPC已修复并实机验收

当前owner为`captures/revalidation-20261020/rpc-followup/deployment-v1/report.json`：PID17108，creation FILETIME134369724477373197，start2026-10-20T12:20:47.7373190Z，DLL SHA256 `c7d72af42d22950c3881250a21fb5c5219c0cacc610abce31a299477ba395cc6`。旧PID34840经exact-owner替换，本轮只重启一次；启动观察30秒后native open字节一致样例副本。源/副本SHA仍`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。未操作账户、授权或缓存；本批声库测试为工程内已有主轨descriptor复制，不是新进程的installed inventory验收。

`build-v1`冻结665份源，SDK/adapter完整构建及全量离线回归均exit0。`native-build-v2`为strict helper；`old-live-v2`在旧DLL复现小缓冲/长id分别丢前8回调，以及未知singer假成功。`old-live-v1`末尾因helper未启用TimeAxis快照而KeyError的失败保留；该次没有模型写入，修正后才完成v2。`live-v1/report.json`是最新closed native reference，status=passed_rpc_followup_mutations_and_delivery、restored=true、pending_remote_completion=false：30 native终态、95 RPC，回调32事件/dropped8完整交付，两个singer别名真实绑定/no-op/history，四个TimeAxis写RPC真实增删、非法参数不改状态及undo/redo恢复均通过。

`replay-v1`独立复算3160检查通过；核实际C response、序列、完整模型、源工程投影、原/loaded bytes和冻结构建/实际DLL。`host-after.json`核同一FILETIME、inactive/commits15、无probe、两份fixture与安装/本地DLL保持。`compiled-sources-current.json`核当前158份SDK/adapter源及4个产物与build-v1逐字节一致；随后仅更新文档/总表生成器与独立复算脚本。最终native重开后history0/0/clean。当前没有pending操作，不需要为此再次重启或重跑既有场景。本批复用已有host ABI，未新增地址/声明或IDA命名。

下一项明确缺口：`sv_tune`／`sv_tune_track`仍只回显。维护源码没有客户端调用；tension/breathiness可复用masked voice setter，vibrato/pitchShift尚无目标与单位合同，应在任何写入前明确UNSUPPORTED，不能猜映射或忽略后部分成功。接通时须在root getter前捕获session所有权，并新增实际稀疏写入/拒绝/history证据。modal/任意callback返回/yield、设备波形、任意安装声库名称解析仍按原边界；下方旧owner与待办按采集时点理解。

## 2026-10-20 当前接续：用户登录后，声库描述字段实际C/RPC已通过

继续沿用`voice-properties-acceptance/deployment-v1/report.json`：PID34840，creation FILETIME134369631393333307，start2026-10-20T09:45:39.3333300Z，DLL73657fdaf83ffe56d5b09a4b2fd4ed5506742700ec5ff2e9a8252b9f02b25296。本轮没有重启、重开工程或授权/cache操作。用户提供当前产品页截图并明确已登录；此前等待用户确认的疑点已结束。新持锁库存`voice-registry-publish-v1/signed-in-20261020`读到100 manager/3 local versions/4 products/177 catalogue，RPC返回恰好三库。

`voice-properties-acceptance/signed-in-live-v1/report.json`为最新closed native reference：status=passed_installed_singers_c_and_rpc、voice_properties=true、restored=true、pending_remote_completion=false。真实worker C和RPC三项匹配独立冻结描述：Kasane Teto AI 2/201、AVER AI 2/200、Mai 2/201，均japanese；Mai音域B3 - B4，其余空。容量1拒绝-7并保持输出，8/16/64成功3项且尾部不变；完整model/history0/0/clean、源/副本SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098保持。`signed-in-replay-v1`独立复算实际raw/loaded bytes及匹配build-v1成功。`signed-in-after-v1.json`核inactive/commits1、无probe、同owner和文件/DLL保持。SDK仅更新注释；无产品token/产物变化，不必重新构建或部署。

语言/音域正向缺口已关闭，四项扩展代表性范围均通过。`signed-in-production-applicability.json`核当前全部SDK及adapter产品源与build-v1逐字节一致，唯一layout旁注变更核非注释token完全相同；四个当前/冻结产物哈希全部保持。IDA两处补记新实机结论并保存exact读回，checkpoint在`signed-in-ida-final`。仍不外推离线冷启动自动恢复、硬音域/有效phoneme、任意callback返回逻辑/yield、modal/clipboard、设备或所有宿主方法的高层业务；原NOT_READY/在线401/离线false观察保留为历史，不再作为当前阻塞。下面全部旧owner/待验收结论按采集时点理解。

## 2026-10-20 当前接续：用户确认离线授权；当前进程尚未观察到离线标记

当前owner为`captures/revalidation-20261020/voice-properties-acceptance/deployment-v1/report.json`：PID34840，creation FILETIME134369631393333307，start2026-10-20T09:45:39.3333300Z，DLL SHA256 `73657fdaf83ffe56d5b09a4b2fd4ed5506742700ec5ff2e9a8252b9f02b25296`。旧35784已exact-owner替换。build-v1完整SDK/adapter与回归通过，启动后30秒内无SDK/RPC业务调用，再native open字节一致fixture；源/副本SHA仍577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。

live-v1为真实正向验收失败，不能改标通过：实际C count及4种容量scan均-5且buffer保持、模型未变；`voice-registry-publish-v1/cold-start-20261020`的真实RPC返回sdkCode=-5、phase0和三个空表。`inventory-source/response-observer-cold-live-20261020`正常请求响应103B有效JSON/API401、hasSessionCredential=false；完成callback/refs0/barrier及原slot恢复后卸载。API状态不等于HTTP状态或授权无效，也不能解释离线授权。`voice-properties-acceptance/failure-replay-v1.json`重算失败原件，并从exact-owned进程独立ReadProcessMemory核响应slot仍为原735FD0。`compiled-sources-current.json`核当前全部SDK及adapter产品源/输出与build-v1完全相同；`host-final-v2.json`核同一FILETIME、inactive/commits1、无probe、两份fixture及安装/本地DLL哈希保持，最新closed native reference为上述cold catalogue report。

用户已回答：在线/离线两者都用，目前离线授权，因频繁重启而采用。不要再以等待这个回答为阻塞。沿用同一进程，本轮未重启/请求网络/调用授权或缓存函数。`offline-source-static-v1/v2`保存完整原字节：A61F50 telemetry读registry+58的offline_license；AFCA20 -> AF55F0(+68,+30,+A8)的离线恢复会填同一产品数组并置+58=1，AFBE10/AA6FE0消费它，未发现SDK只支持在线来源。manager+20由009690填CPU/GPU设备，与离线声库无关。`offline-flags-live-v1.json`精确owner的两次只读RPM标量观察均+58=false、phase0、products/catalogue/managerEntries=0；不证明授权无效或恢复失败原因，也不是原子容器快照。`offline-before-v1.json`确认同进程、inactive/commits1、无probe、文件/产物保持。IDA A61F50旁注已保存并exact读回，见`offline-ida-final`。正向语言/音域仍未验收；已询问当前客户端是否明确显示离线已激活，以区分当前窗口状态与此前记录。无答复时保留此疑点，不能自行启停离线授权或操作缓存。下方均为上批历史状态。

## 2026-10-20 当前接续：结构化桥接与原生回调已验收，声库新字段仍阻塞

当前专用owner为`captures/revalidation-20261020/expanded-capabilities/bridge-deployment-v4/report.json`：PID35784，creation FILETIME134369583751350950，start2026-10-20T08:26:15.1350950Z，DLL SHA256 `fcf3e72add7b7edfdf1a2d58e910508caa8e00f1a04f05be2ac6ca4425fe332a`。这个PID曾被旧宿主使用，必须核对本次FILETIME，不能复用bridge-open-resumed中的同PID身份。旧PID35524已exact-owner替换；更早15300已由OpenProcess错误87证明终止，没有退出原因结论。

完整构建/回归为`expanded-capabilities/bridge-build-v6`；当前strict helper为`bridge-helpers-v6`。完整实机`bridge-live-v4`及独立`bridge-replay-v1`通过；最新closed native reference是随后只读库存前提观察`voice-header-v3/report.json`，restored=true、pending_remote_completion=false，manager_count=0。源/当前部署fixture副本SHA均`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`，完整捕获模型恢复、history0/0且clean；session已finish，无遗留helper远程操作。 `host-final.json`随后确认inactive/commits22、无probe、精确FILETIME和安装/本地DLL及两份fixture哈希保持。`compiled-sources-current.json`核当前全部SDK及adapter产品源/产物与build-v6冻结一致；之后只有helper/workflow/docs调整，最终helper-v6另经严格编译。

metadata/真实简化已由writes-live-v1/replay-v1完成；独立audio及root/TimeAxis/detached add由cores-live-v1/replay-v2完成。递归JSON和固定callback collector已完成代表性实机：timer、混合参数、overflow、C undo boundary保持、finish失效，以及在同一GUI callback内排timer再真实C end的weak-owner清理。原生slot10函数结果双重弹栈导致cannot resume dead coroutine；修正后同路径返回argc0事件。库缺失推测撤回。session.end没有RPC路由，测试已改为C sv_session_end；不为旧测试添加接口。

唯一仍未实机完成的新增项目是语言/音域描述字段。完整原函数已核、C实现/离线测试已通过；新宿主manager0，不能把旧三库name/vendor/version实机结论升级给新字段。等待正常注册本地版本前提变化；不要再空表循环、刷新/读取账户缓存或从catalogue填造SDK库存。UI/modal/clipboard、任意callback返回逻辑/yield、设备/波形及其它生命周期仍只有原有限静态/分域证据。下方旧owner/待核数仅为采集历史。

## 2026-10-20 当前收尾：原待核清单已核定，无待复用行

最后116项私有声明已完成限定核定；验收总表待核／待复用行清零，不等于全部宿主高层业务实机可用。`captures/revalidation-20261020/layout-remainder/static-v1`保存完整原函数／字节及旧分域语义证据，`replay-complete/report.json`独立复算通过。静态函数有效输入／返回消费、COL六uint32/24B、BODY别名、闭包表、可变全局与导入槽分别记录。旧Track+10索引、registry+B4 voice数、tag+0A字符串身份解释明确否定；地址上下界仅诊断策略。

空JUCE String header前16B为QWORD(0,1)，text在1418AD780；错误的三个DWORD checker保留原失败后修正。旧import实机报告只覆盖RtlEnter/Leave，Initialize另有其原证据，不混写。sv_layout.h本批仅旁注，代码／声明tokens与remaining-catalogue/build-v1相同，原产物哈希全部保持，无重建部署或新业务调用。两个早期catalogue verifier已按原冻结整体／当前消费投影核通过，见各批current-compatibility-final。IDA本批三条旁注保存exact读回，checkpoint在layout-remainder。

当前owner仍`captures/revalidation-20261020/remaining-catalogue/deployment/report.json`：PID74496，FILETIME134369486906112823，start2026-10-20T05:44:50.6112820Z，DLL5e01059a0bc52d16ae3858fd097c94968d113f3d33515069adddf07f61bc8114；最新closed native reference仍remaining-catalogue/live-after/report.json，源／副本SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。最终只读观察记录layout-remainder/host-final.json，未留pending操作。modal/widget/callback/clipboard/async、独立音频init与未调用core不新增实机支持结论；不用重复已经闭环的产品业务。以下旧记录保留采集时点，以本节为准。


## 2026-10-20 当前继续：目录已核，私有声明剩116项

当前owner为`captures/revalidation-20261020/remaining-catalogue/deployment/report.json`：PID74496，FILETIME134369486906112823，start2026-10-20T05:44:50.6112820Z，DLL5e01059a0bc52d16ae3858fd097c94968d113f3d33515069adddf07f61bc8114。源／本批fixture副本SHA仍577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098；最新closed native reference为`remaining-catalogue/live-after/report.json`。全捕获轨道、library UUID次序及undo/redo/undo正确，native重开后history0/0且clean，未留pending操作。旧PID52176已exact-owner替换，不再管理。

六处生成argc修复、两个音阶读取增项和错误SV.pitch2freq移除完成。音阶15／12与独立官方Lua一致；detached simplify三参FALSE/四点不变为合法正常无变化场景，不称发生简化；二参library first-index真实写入/history/恢复通过。235完整原函数／106表与selection继承、独立raw guard解码及当前编译源均核。replay-final通过；八条IDA旁注已保存读回。目录其余项仅静态注册／closure ABI签核，非全部高层业务或UI/callback/clipboard/async支持。

当前待核116：55字段／常量、50私有地址、10函数声明、1聚合。它们多有已有分域原证据，尚需明确当前适用性和地址角色。优先复用完整原函数／消费者，区分BODY别名、真实core、导入槽、可变全局、策略常量；SV_TRACK_FIELD_INDEX已否定为索引，SV_APP_FIELD_NUM_USED_VOICES实际product计数，不把历史名当ABI。不要调用license/session恢复或refresh，不读授权缓存。新范围没有必要重复已通过业务。

## 2026-10-20 当前继续：继承目录修正已部署，剩余238项

新owner `captures/revalidation-20261020/nested-bindings/deployment/report.json`：PID52176，FILETIME134369477077743778，start2026-10-20T05:28:27.7743770Z，DLL SHA21ab59b9355a57c621d52c9efaee4d1dcea133113692f56aa6c3423e77cf9919。fixture沿本批deployment/fixture，源／副本SHA仍577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。最新closed native reference为`nested-bindings/live-after/report.json`；`host-final.json`确认inactive/commits2、无probe、同进程存活及无pending操作。旧PID42260已exact-owner终止，不再管理。

48完整函数／10组表、11具体scriptable类／78段RTTI核原字节。原getIndexInParent shared-impl传播11项错误：Mixer/RetakeList/抽象ScriptableNestedObject用通用A210；八个view/controller/project/time-axis方法不注册，已由生成器移除，并在总表独立保留阴性结论。旧DLL真实两个拒绝、官方Lua缺失8/索引1和新DLL实机一致，完整模型/history0/0／文件字节保持。build-v1完整SDK/adapter与回归通过；replay-final600检查全过。IDA最终旁注已保存exact读回；首次1024字符前缀问题保留，缩短后通过。当前待核238项：122目录＋55字段＋50地址＋10函数声明＋1聚合。

ScriptData共用闭包仅静态机制签核，不扩称新metadata写入/history；Point/Curve scriptable基类+8，Project变体metadata+40、其它+30。后续不用重复本批只读业务。正在继续SV/WidgetValue/selection及诊断ABI：全局registrar静态提取在refreshSidePanel间接虚调用上将call [rax+40]误当BODY0x40，保留两个失败输出在`remaining-catalogue/global-registrations*`；先修现有extractor的direct-call识别再继续，无新宿主调用。以下旧时点按原样保留。

## 2026-10-20 当前继续：未核逆向范围已重新进入工作队列

用户要求继续全部未签核范围。Automation诊断首批已核：四树/header/key-array/模式定义及输入声明、BODY与closure区别；标量working优先和base空时列表为空的不同语义、original-relative shift及真实history旧证据按当前消费者复用。`revalidation-20261020/automation-diagnostics/{ida-final,reuse-verified}`为当前完整静态与适用性结论；三项旧vector字段解释已否定。clone static verifier从whole-catalogue hash改为完整消费投影，保留原失败。没有新业务调用、部署或宿主观察；当前PID42260只是上批owner记录，接续live前必须重新核实。

当前总表待核366项；下一批优先共用ScriptData／parent闭包及有维护诊断消费者的ABI。不能将先前产品范围交付解释为整个逆向目录完成。以下旧接续按采集时点保留。

## 2026-10-20 当前接续：真实三库 C/RPC 与 F0 已验收

当前owner `captures/revalidation-20261020/installed-singers/deployment/report.json`：PID42260，FILETIME134369444805827934，start2026-10-20T04:34:40.5827930Z；DLL SHA256 `f253f49175ddf6739563631ea61f3ced2550a51ebb6fa73010eb34199a508729`。源／本批fixture副本SHA仍577adfb…56098。最新closed reference为`installed-singers/live-v1/report.json`，postflight为`host-after.json`，inactive/commits1、无probe、无pending远程操作。旧PID32068已exact-owner替换，不能再管理。

用户确认三库均正当购买且可用。旧宿主稍后的原生持锁快照已见100记录／3本地版本／4permanent产品／177catalogue；状态为何从空表转为非空未建立因果，不推断授权故障。新产品真实C count/scan和RPC恰好返回 Kasane Teto AI 2 /201、Mai2 /201、AVER AI2 /200，与独立m元数据一致。工程五名仍是独立project查询。产品只查询已有初始化版本，非fresh license validation；无需也不得操作授权缓存或刷新来制造结果。

旧DLL f7a50…238d2下已通过Mai2真实F0：C descriptor临时绑定、17发声/3 VOID样本与官方一致、undo/redo/undo及native重开完整恢复。冻结旧DLL保存在新build-v1/installed-before.dll，独立复算为f0-replay-v1；当前sampler/owner源未变。库存actual C/RPC独立复算为replay-v1。完整SDK/adapter/native回归build-v1通过。IDA假manager名/版本formatter旁注已保存读回，checkpoint在本批；collector后续仅旁注，完整预处理结果核实际冻结构建源相同。

当前公开C及产品实际消费私有ABI已有逐项限定结论，重点缺口已关闭；最终构建／实机／边界守卫与总表漂移检查通过。诊断／无消费者与未调用生成目录项仍未签核，不能当作支持能力；无需为这些条目重复已通过业务。后续变更按PROGRESS.md／SDK_ACCEPTANCE.md所列限制验收。下面旧接续保持采集时点，以本节为准。

## 2026-10-20 当前接续：用户确认三库，安装元数据已对应

用户确认实际安装的是 Kasane Teto AI 2（重音テト）/201、Mai 2 /201、AVER AI 2 /200。独立预期现已明确，不能再以“用户未补充声库”作为阻塞。`inventory-source/physical-metadata-final-20261020.json`保存各目录ID／catalogue ID及原 `m` 哈希；`local-metadata-static-20261020`为完整原生读写／101-hash／8-byte Blowfish／LE block字节证据。工具只在本Python进程用现有Git OpenSSL解码安装元信息，不读取／操作license/session缓存或DNNI。

`physical-memory-search-20261020`完整private/mapped搜索无失败读取，Teto和非NUL的AVER名称命中；Mai完整名及三目录ID／三产品ID无命中。`physical-memory-references-20261020`包括image范围，Teto引用槽随后读回零，所属容器及生命周期未明，manager及registry对应原全局槽。无新版本对象或有效安装／激活容器，字符串命中不能填入SDK枚举。旧全目录reference扫描是超时部分结果；其UUID搜索修正为不要求NUL，当前source也修正follow对非NUL文本的复核，保留旧报告限制。

当前owner仍binding-wrapper/deployment/report.json，PID32068/FILETIME134369394861891159、DLL f7a50ab4…238d2及fixture SHA577adfb…56098不变。最新closed native reference仍`inventory-source/blocker-current-20261020/report.json`；`json-memory-postflight-20261020.json`确认inactive/commits1、无probe及同进程存活，未注入／执行新的native helper或改变模型。IDA三条新算法注释exact读回并保存；checkpoint记录IDB哈希。产品未重建部署。真实inventory与非空F0仍未完成；下一步调查本地注册生产路径，避免再扫描同一空表、重新发目录请求或用物理目录伪造激活。

> **恢复入口：[PROGRESS.md](PROGRESS.md)，逐项范围：[SDK_ACCEPTANCE.md](SDK_ACCEPTANCE.md)。** 2026-10-19：Project历史/GUI派发及Note属性/组音阶字典消费者当前适用性已签核；Session/Lua、Automation清空、Voice/DB、模型导航、Ref偏移、Playback等已闭环。F0真实样本、安装/激活inventory与其它域仍未完成。


当前接续已无pending远程操作：owner仍为binding-wrapper/deployment/report.json、PID32068/FILETIME134369394861891159、DLL/fixture保持。最新closed native reference为`captures/revalidation-20261019/inventory-source/blocker-current-20261020/report.json`；headerOnly持锁当前count0、原/后快照完整相同、history0/0，driver run0/unload1。最终存活/模块观察为同批blocker-postflight-20261020.json。仅重核当前前提，没有新F0业务/目录/认证/缓存操作；IDB未修改，无需新保存。

剩余共同阻塞为缺宿主正常注册且可解析的非空声库参考；当前manager0不等于零安装，旧物理DNNI与工程绑定不能替代。官方JSON/trial/note-limit状态复核没有缩小权威来源问题。已询问用户可用声库环境，未收到补充；其它实际消费者已按现总表限定签核。后续先检查外部前提是否变化；不要继续空表/目录循环或将枚举UNSUPPORTED、F0未就绪称作完成。

## 2026-10-20 当前接续：SDK准入与实际根方法已签核

接续审计：总表补入共享派发器实际route `sv_list_installed_singers`（Required wire capability，当前缺口）；旧生成器的同名状态条件没有对应提取行，已修正。没有新宿主操作、产品重建或IDA修改；上批owner／closed reference保持。当前已向用户询问可通过官方流程正常使用的声库名称，尚未取得非空宿主注册参考；inventory实现和F0正常结果都仍未完成。不能把本次范围修复或旧空快照称为功能通过。

owner仍为binding-wrapper/deployment/report.json，PID32068/FILETIME134369394861891159、DLL f7a50ab4…238d2与fixture SHA577adfb…56098保持。最新closed native reference改为`captures/revalidation-20261019/sdk-admission/live/report.json`，本批transport-final确认inactive/commits1、无probe、同一进程存活；无pending操作或新部署。

完整native functions/表前缀与当前PE/IDA核同；code/table窗口仅SDK准入，VEH范围仅候选，四span仅所需读取前缀。七owned descriptor字段和Track618 Ref事务计数复用原完整函数；`track-removal-v1/admission-current-reuse-20261020`核当前消费者并重放原实际C删除/拒绝/history/恢复。当前正常root读取得ArrangementView/ArrangementSelectionState及mainRef instrumental，全部wrapper释放，实际C/file/完整history保持。isInstrumental native只写低byte，当前sv_thunk_invoke先清整个value，未建立产品缺陷。

IDA七有效Win64类型和地址旁注exact读回并保存；layout仅旁注，执行tokens/所有产品输出与binding-wrapper/build-v1保持。证据/IDB hash见本批checkpoint；目标仍active。下一步集中真实installed/activated inventory权威来源与非空F0，不能用目录、project binding、DNNI或空Manager替代。其余默认未签核目录项先按实际消费者审计，不扩张无消费者调查。

## 2026-10-20 当前接续：legacy wrapper链修复已部署

当前owner为`binding-wrapper/deployment/report.json`：PID32068，FILETIME134369394861891159，start2026-10-20T03:11:26.1891150Z；安装／本地DLL SHAf7a50ab4f60550517cf8d7da63db4a999c99bac25d4a95a0438b0b55750238d2，exe沿报告。原PID42100已exact-owner终止，不再管理。新fixture位于本批deployment/fixture，源／副本SHA577adfb…56098。`live-v1`最新closed native reference，`transport-final.json`确认inactive／commits1、两DWM无probe及存活。

`before-rpc`保留旧probe工程指针错误，`before-duration`旧C时长249182796800对legacy74693632；old源冻结表明未释放结果，before-rpc状态中的leak字样是静态结论，非动态释放观测。现回调用直接Document+2718及entry.value weak handle，查key／tag／span／table；结果按真实owner保存／替换／清理，复制字符串及共享JSON限长，INT64不再截断。`offline`首次缺shared JSON路由stub链接失败保留，`offline-v2`及完整`build-v1`通过；初次transport父目录缺失未写出报告，建目录后重验通过，非host故障。

`static`完整树／Project／unwrap／env ctor和表核PE/IDA；method-table证明三slot prefix与closure/context区别，树root不是active多文档选择。`live-v1/replay-v1`实际C文件模型、pointer/weak/native unwrap、字符串／完整时长／超限恢复与history保持通过；释放次数仅生产回调隔离，不扩称任意raw、borrowed copy/escape、stale／ABA或全生命周期。IDA追加地址注释／类型保存exact读回；layout/cores/thunk最后仅补旁注，执行tokens保持实编产品。无pending操作，IDB hash／commit见checkpoint.json。目标active；真实inventory、非空F0及剩余实际私有消费者未完，下一步核SDK准入策略／跨度及未签核方法。

## 2026-10-20 当时接续：播放控制依赖已限定签核

`playback-dependencies/static`复核原完整函数／表与当前IDA／PE；AB6D9E将document+22F8 selector载入EDX，经不改EDX的声道分支于AB6E21交slot9，746770保存至stream+28／+741A0。补正IDA有效Win64 TimeAxis double返回及init三输入；ignored return不解释为成功。地址注释exact读回并保存，保留原function comments。

`dependencies-current-reuse`核当前完整C播放准入／session／callback布局／used ABI与原实编producer，复算原actual C控制raw／loaded字节／file与全模型history恢复。仅loop0／pauseBehavior0／mode0、native wrapper创建／复用间接证据；非独立音频调用／全生命周期／波形。静态采集首次在IDA import capstone失败、尚未建输出或调用host；改用IDA原生指令完成有界寄存器流检查。

本轮无host操作、产品重建／部署，layout只有旁注；执行tokens与note-pitch-conversion/build-v1保持。当前owner／最新closed reference／最后存活观察仍为下段note-pitch-conversion PID42100，继续实机前必须重验；本轮不声称新存活。IDB hash／commit见本批checkpoint.json。目标active；inventory／非空F0与剩余实际私有消费者未完成，下一步核document tree及binding wrapper。

## 2026-10-20 当时接续：Note pitch转换修复已部署

当前owner为`note-pitch-conversion/deployment/report.json`：PID42100，FILETIME134369381578041382，start2026-10-20T02:49:17.8041380Z；exe沿报告。安装／本地DLL SHAaed9942ae14210b2061fd6240b4738e44a1580f5ece2b255dffbd3d2fe3cc5f7。原PID84560已exact-owner终止，不再管理。fixture位于本批deployment/fixture，源／副本仍SHA577adfb…56098；`live-v1`为最新closed native reference，`transport-final.json`确认inactive／commits8、两DWM无probe及存活。

`static`完整BODY和DOUBLE／整数槽转换已核：setPitch先转int32再unsigned<=127。`before-live/before-replay`旧C -0.5／127.5拒绝与官方成功为缺陷证据；现共享纯规则接纳(-1,128)内有限double。mock generic bridge复用int64转换，接受signed／fractional onset与截断后正duration；便捷RPC原bounds独立，wire大数经double不等同typed C exact int64。`build-v1`SDK／adapter完整回归通过，`live-v1/replay-v1`两个实际C边界／官方／128拒绝、session／单事务history及全模型／文件／源副本恢复通过。mock工厂及time wire仅离线，signed-onset旧raw replay回归通过；不外推其它tag、detached、stale或渲染。

IDA四有效Win64类型／注释保存读回；初次过长注释被IDA截短，已保留旧注释并缩短本批追加，exact读回后重新保存。layout后补live旁注，执行tokens保持build-v1；IDB hash／本批commit见checkpoint.json。无pending远程操作。目标active；真实inventory、非空F0和其它实际私有ABI未完成。下一步继续剩余数字setter消费者，已闭环的Note边界不再重跑。

## 2026-10-20 当时接续：signed Note onset修复已部署

当前owner为`note-onset-signed/deployment/report.json`：PID84560，FILETIME134369370393124310，start2026-10-20T02:30:39.3124310Z，exe路径沿该报告；安装／本地DLL SHA4d49ae63d2eb60f14a5ee408c67ec33138089c749353e691e79afb3184c94bd2。原PID50584已由exact-owner工具终止，不能继续管理。新fixture为本批deployment/fixture/Sample Project.svp，源／副本仍SHA577adfb…56098。`live-v1`为最新closed native reference，`transport-final.json`确认相同身份、inactive／commits8（非模型history）、两DWM无probe及存活。

`static`完整官方setOnset／duration／INT64转换证明onset无sign guard；`before-live/before-replay`保留旧C bare/group -3对照官方-16成功及恢复，不算当前实现通过。现C／mock接受signed local onset，duration正值要求保持；公开头／mock工厂说明／native-parity表同步。`build-v2`完整SDK/adapter及回归通过，`live-v1/replay-v1`两真实C setter、正Ref下-16、官方/C读回、单事务history、session归属与duration0拒绝／完整clean恢复通过。极值只测隔离位宽；legacy便捷RPC仍保留自身非负／结尾限制。

build-v1因旧mock工厂拒绝负值断言失败，修正合同与所有权/reset后通过；失败原件保留。IDA类型／注释保存读回，layout最后仅加live旁注，当前执行tokens与build-v2一致。所有native run/unload终态，无pending远程操作。IDB hash／本批commit见note-onset-signed/checkpoint.json。目标active，inventory／非空F0和其它实际私有消费者未完成；下一步核其它数字setter的官方转换／C bounds。

## 2026-10-20 当时接续：selection导航／弱Ref／grid已限定签核

`selection-grid-current/ida-final`核selection完整closure／BODY／固定argc、ctor／lookup／弱Ref绑定、grid／偏好、RTTI／原描述符；`reuse-final`核当前整个原生helper和used ABI、原编译source／binary及独立oracle全输入。原选择CRUD、file／official／C读数、snapshot／history／完整恢复及fixed8／snap1 signed snap可复用；pending clear／全UI／expired／stale／任意设置未验收。clear BOOL是提交编辑，Ref180是弱句柄，getter可建set；派生／base grid不同，偏好getter可能lazy init，当前helper要求已初始化。

IDA类型／旁注保存读回，layout执行tokens与7b48a5c相同，无产品构建部署或host操作。比较器局部变量误用曾覆盖automation-transient原commit.json；从6733e5e归档原字节恢复SHA99e09535…017d7，见input-restoration.json；reuse-complete失败、错误输出与不完整ida-complete保留，只有ida-final／reuse-final为本轮通过入口。PID50584仍仅null-result最后观察，操作前重验。IDB／提交见selection-grid-current/checkpoint.json。目标active；下一步核Note onset负值拒绝与官方BODY，inventory／非空F0及其它私有消费者仍未完成。

## 2026-10-20 当时接续：Note selection直接ABI已签核

`note-selection-current/ida-complete`对当前IDA／PE核完整prepare／commit／move／resize及相关保留函数；`reuse-verified`核当前原生helper和used常量／签名、三C getter、原编译产物与独立oracle全输入。`note-selection-transient-v1/current-replay-20261020`重新复算原快照分歧／提交／history／恢复；其余resize、flag1、Ref与移动边界复用未变oracle。旧resize后来增加alias／flag／move模式，按原请求不可达分支及native参数检查兼容，没有宣称整个旧文件相同。

IDA四条有效Win64 ignored-return类型已保存读回；move第四占位／第五Ref、originals值副本／非pending含义及flag1顺序写入layout旁注。layout执行tokens与dc9fe99相同，本轮只有静态／原始数据操作，没有host调用、产品构建／部署。PID50584仍仅为null-result最后观察，操作前重验该owner。初次IDA缺capstone及新增checker误按目录名寻找limit controller的失败保留本地，均非宿主失败。IDB hash／提交见note-selection-current/checkpoint.json。目标active，inventory／非空F0仍开放；下一步核selection导航／Ref弱句柄与剩余grid消费者。

## 2026-10-20 当时接续：Note commit返回类型补正

集合C仍用官方closure；新修正为直接pending诊断使用的`SvHostNoteUndoCommitFn`返回int32排序索引，原void声明遗漏返回合同。C104F0/C10985完整尾部及两输入C109B0 prepare已核；现有三个诊断继续丢弃返回，prepare无返回合同。`note-attributes-v1/current-bracket-static-20261020`与`note-bracket-current/static-replay`核完整原字节/IDA及快照、计数、释放、通知；IDA有效Win64类型/注释保存读回。

`note-bracket-current/assembly`对null-result基线和当前layout编译全部生产模块及两种完整pending诊断配置，逐字节汇编相同。原pending caller与原编译源保持；`bracket-{reads,rejections}-replay-20261020`复算原有效index0/target-1/record1的读取/拒绝、无变化history中性和恢复。原empty-object案例是Lua空表的invalid-input拒绝；不外推nested、任意target/record、异常/分配或新读取返回索引的live证明。

本轮无host调用/重建部署。执行代码除一个诊断typedef返回类型外保持，编译机器代码未变；沿用null-result产品构建，PID50584仍仅是最后观察，操作前必须重验。事务skill的parent接口表述及Note/Control参数/返回区别已同步，不改变名称/语言/触发。IDB hash和本批commit见本地note-bracket-current/checkpoint.json。目标active；真实inventory、非空F0及剩余私有ABI未完成，接着核Note selection瞬态直接ABI。

## 2026-10-20 当时接续：库挂接与parent调用接线已签核

`library-parent-current/static`完整两条库closure/BODY、四构造器/parent/detached leaf及所用主vtable前缀核PE/IDA。Note/Auto/Ref slot3→709A80返回借用+28接口，D9B110的AL bool为detached；有效Win64类型/注释已保存读回。`navigation-replay`复算原固定C导航；`object-creation-v1/current-library-parent-reuse-final-20261020`补签原C库校验/Project挂接的当前适用性，整函数/owner/used常量保持，arity lookup只有已审known-range升级。旧factory矩阵未一并扩称当前通过。

完整scalar owner与thunk-errors实编/实际C Note/history来源相同；独立oracle的verifier和全输入hash保持，共享thunk只有上批NULL分类分支差异。当前产品仅旁注，执行tokens匹配null-result/build-v1，无重建/部署/新宿主业务。下段PID50584是上批最后观察，不是本轮存活声明，操作前按owner重验。IDB保存后hash及本批commit见本地library-parent-current/checkpoint.json。

总目标active；真实inventory及非空F0阻塞不变，其余实际私有消费者继续。下一步检查Track/Group集合变更的剩余事务接线，不重复已验收库正常查询/挂接。

## 2026-10-19 当时接续：UUID空结果修复已部署

Project.getNoteGroup按UUID未命中返回独立NULL tag，旧SDK误报INTERNAL；现已识别并在bridge/legacy输出JSON null。完整closure/BODY/UUID lookup/官方Lua转换/copy/cleanup与PE、IDA及loaded字节一致。`null-result/build-v1`完整SDK/adapter及回归通过，后补legacy-test通过；`live-v1`缺失/命中、owner释放、finish及两次真实C文件模型/history保持通过，`replay-final`独立复算通过。没有模型写入或公共C ABI变化；其余八tag读取证据在原范围保持，新分类分支另补本批证据。

**最新owned host PID50584，FILETIME134369336074372824，started2026-10-20T01:33:27.4372820Z。** owner为`captures/revalidation-20261019/null-result/deployment/report.json`，旧PID12168已按exact-owner替换。installed/local DLL SHA **095b4e460b9e98cf68b258710fa2dad22cee76729a4678df3be3bd4aea9446e9**。fixture为该deployment/fixture/Sample Project.svp，source/copy SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。模型保持证据来自live，transport-final仅重新观察归属/inactive/无probe；操作前仍须重验mutable状态。IDA注释/有效签名已保存读回；当前IDB SHA及本批提交见本地checkpoint。

完整目标仍active。真实installed/activated inventory与F0非空来源阻塞不变；下一步核Project library/parent当前C消费者适用性，本批不补签其全部路径，不再重复已完成UUID查询。

## 2026-10-19 当时接续：Automation读取及Var所有权已签核

`automation-read-current/ida-final-v2`匹配完整原函数/当前IDA边界、三closure表及八tag表至copy+60的104B前缀。getType/getAllPoints/getDefinition固定0参，分别返回owned STRING、ARRAY(INT64 blick/DOUBLE float32 pairs)、OBJECT(range ARRAY2 DOUBLE)。Var16B/entry24B/container32B、value-slot copy60/cleanup58、native int32 refs+8与嵌套child/key清理已核；不把tag或可读内存当borrowed生命周期保证。IDA纠正所选BODY/slot2及copy/cleanup有效Win64类型，追加证据保存/读回见checkpoint。

`reuse-final-v2`证明当前完整Automation模块仅数组view等价迁移、所选thunk叶helper与原producer一致；关联190210f实际编译源、原SDK正常/600点/definition/range独立raw oracle及所有输入hash。旧curve verifier新增historical模式只重放原记录，不联系旧PID或断言旧IDB hash当前仍相同。验收表前缀误匹配已修正，Automation.get没有生产C直接引用。产品仅旁注，无重建/部署/新宿主调用；下段PID12168是最后验证owner，本轮没有新的运行状态观察。真实inventory及非空F0继续开放；接着核Project library/parent导航。

## 2026-10-19 当前接续：diag.chain修复及Note时间/容器签核

`diag-chain/static-complete.json`把Note时间/clone/构造/括号及集合17个完整原函数与当前IDA/PE匹配。时间参数是Note+38h，slot1/2 signed int64按118 flag选择120/128或70/78；pitch另选130 clone的64。Group58集合锁定array30/count3C=>Group88/94。跨度Note138/Group2C4只是SDK准入策略。旧time/pitch原始证据重放通过，当前读取实现保持。

已修复`diag.chain` RPC线程raw数组/clone读取：一次GUI派发，复用公开typed导航，clone有类型/跨度拒绝，原canonical/snapshot字段保持。`build-v1`SDK/adapter及全部回归exit0；`live-v1`passed_deployed_diag_chain_and_batch_notes/restored=true/pending=false，9native步骤run0/unload1、7诊断快照，空/三音符/undo-redo/显式session/clean重载与完整model/history恢复通过。`replay-final`独立核编译源/旧模块差分、原始请求/C模型/loaded字节和终态；除diagnostic helper/route外私有执行代码保持。活动clone只旧原生与离线覆盖，无新live pending/任意stale保证。新测试最初const stub类型编译失败已修正，专项及完整构建通过，非host失败。

**最新owned host PID12168，FILETIME134369314898056470，started2026-10-20T00:58:09.8056470Z。** owner `captures/revalidation-20261019/diag-chain/deployment/report.json`；旧PID52564已exact-owner终止，不再操作。installed/local DLL SHA **6bf28d91832d41a7334821d8a1abe8db11f2e9f0bfe7af45c6f105a845fa6957**。fixture为本次deployment/fixture/Sample Project.svp，source/copy SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。操作前重验mutable状态；模型恢复证明来自live，transport-final只证明归属/inactive/无probe。IDA追加并保存读回见本批checkpoint。真实installed/activated inventory、非空F0及其余私有消费者未完成；接着核生产Automation闭包。

## 2026-10-19 当前接续：共享binding/String消费者已签核

`binding-string-current/ida-final`核unwrap、UTF8 ctor/String retain-release、pool get/prune/intern完整函数原字节/IDA边界；`reuse-final-v2`证明当前完整实编私有源tokens和thunk-errors独立raw oracle/所有输入保持，原IAT/system export/own-process锁证据重算。模型borrow与owned String/key分开，release不清slot，prune有副作用且caller外锁保持。IDA修正7个有效Win64签名，忽略返回不新增status合同；旧有用注释保留，最终保存读回见本批checkpoint。

当前header仅旁注；没有部署或新宿主调用，沿用671868e模型恢复和构建。下段PID/FILETIME是最后已验证owner，操作前重新确认，本轮不宣称新运行状态。早期reuse-final缺失IDA输出源于IDA嵌入Python无pefile；依赖移至CLI后通过，非host失败。继续核Note time-interface/容器消费者；installed/activated inventory与非空F0仍开放。

## 2026-10-19 当前接续：Control消费者当前适用性已签核

`pitch-control-current/ida-complete`核四域完整保留函数字节/IDA边界/表，补Group+180→7747B0→775690→769650→73FEA0容量链；1B8为int32容量，不只样例推断。`reuse-v4`已passed_current_control_consumers_and_retained_crud，按编译producer/source/binary、原flags预处理、used ABI/签名/所选生成目录及原始file/owned清理/history恢复关联当前Control消费者。原四诊断头与最新transient producer相同，旧版本的完整函数仅已核arity准入或原模式不可达的新transform分支；新增解析exports在当前DLL存在。thunk只intern可见性加671868e已验共享保护。

已签核原范围：Point/Curve默认工厂/挂接转移/集合增删/history，五setter及float32/排序/点集，Note/Control pending区分/克隆/拒绝，以及两次有限snapshot平移的canonical/clone不同读数与恢复。deferred只空前置；未新增公开Control C API、bridge array支持、malformed原子/rollback、任意matrix/nested/stale/per-destructor/observer/audio结论。reuse-v2为工具字符串token不一致，原失败保留，非宿主失败。

产品只有header旁注更新，执行token与671868e保持，无重建/部署/新模型调用；继续复用其实际C恢复和build证据。当前owner仍PID52564/FILETIME134369292904408796，详见下段，操作前重验。事务/native-parity skills纠正Note管线泛化/owner/历史边界顺序；元数据/触发/语言保持，模型路由未测。IDA新证据追加/保存读回见本批checkpoint。下一步按总表继续其它实际消费者；真实installed/activated inventory及F0非空来源仍开放。

## 2026-10-19 当前接续：共享thunk错误保护通过

已实现`sv_thunk_invoke`两层真实Lua C帧+host pcall；context为同步借用，checkStack/getTop/setTop及NULL continuation API位于layout。拒绝failed Lua status/容量不足；错误后原native String参数释放、recognized partial result caller清理，caller session保持，无raw模型写/rollback。完整静态API/core/CallInfo/FH4见`thunk-errors-static/ida-api-v2`。`thunk-errors/build-v1`SDK/adapter exit0，离线真实invoker拒绝/后续正常/嵌套与所有权通过。

`thunk-errors/live-v1`已终态passed_deployed_thunk_errors_and_note_rpc/restored=true/pending=false：Point-on-Curve错self、索引0/非数UTF8 String均返回-32005/rc=-99/tag0，之后正常Curve读取与文件float32值相符；真实worker C Note五字段写入/长Unicode/逐字段history、显式session和删除undo/redo，最终完整model/history恢复、source/copy bytes保持。全部native run0/unload1，无遗留job。`replay-v2`独立证实原thunk全模块仅增加保护及替换fn调用/错误返回，编译源token/部署DLL/loaded原字节、原始终态/恢复和RPC错误重放通过。verification-incomplete.json只记工具KeyError(hex)，非SDK/host失败。

**当前owned host** PID52564，FILETIME134369292904408796，started2026-10-20T00:21:30.4408790Z；owner为`thunk-errors/deployment/report.json`。fixture为其`fixture/Sample Project.svp`，source/copy SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098；installed/local DLL SHA018f8394a50f9e8ab19b80a0e34efebe1027e74cac7e2d2b2e3607170e58faae。旧PID77636已由exact-owner部署确认退出，不再操作。transport-final.json确认inactive/无probe/精确owner存活，模型/history证明来自已关闭live报告；下次动作前重验可变身份。

ABI/current总表与Lua skill已更新；IDA静态/API及新live范围追加保存/hash见本批checkpoint。正常领域叶证据保留并按共享保护替换复用，不宣称任意stale/SEH/OOM/async/yield或rollback。下一步继续总表其它未签核私有消费者；真实installed/activated inventory与F0非空来源仍开放。

## 2026-10-19 当时接续：direct thunk错误帧/异常边界

PitchControl正常读复用已提交92c2724。新`thunk-errors-static/ida-v1`完整原字节/IDA及PE FH4表证明错误self进入B84D30(slot7)，先调用B84760查上一Lua帧。B84760仅在previous ci非base时赋debug.i_ci；E55F00随后解引用。当前sv_thunk_invoke直接调用closure，无Lua CallInfo帧、无MSVC错误边界。不要直接wrong-self探险，也不要将observer记录器当捕获边界；本轮无实际崩溃/host错误调用。

E4D760(raw protected)的Win64三参是L/callback(L,opaque)/opaque，返回status；FH4 catch-all funclet1411D7E00把尚0状态设-1，恢复errorJmp/调用计数。E4C120外层五参含旧top相对stack字节偏移和errfunc，失败恢复frame/hook/errfunc并close/errorobject/shrink。但这些调用自身不创建Lua帧，单包raw protected不安全。下一步核Lua公开C API pushCclosure/pushLightUserdata/toUserdata/call/pcall等入口，用两层真实C帧满足traceback，是待核候选，不是可直接执行的ABI。getTop E56BE0、setTop E56E80完整已捕获；不新增产品常量直至调用链完成。

产品源码与92c2724保持，没有新部署/业务模型调用；owned host仍为PID77636/FILETIME134369264478235199，使用前再验证。native job无pending。IDA追加新事实后保存/hash见本批checkpoint，旧保存hash仅代表原时点。总表共享slot/signature已显式开放错误路径；installed/activated与F0非空样本继续开放。

## 2026-10-19 当前接续：PitchControl正常读取接线已签核

`pitch-controls-current/replay-closed/report.json`为passed_raw_pitch_control_reads_fixed_current_consumers。原pitch-controls-v1/fixed-live-v2 compiled producer/部署/native终态/原始RPC/完整文件预期重新关联和复算；原Point/Curve误标签失败保留，修复后普通getters分派/owned释放和完整模型/history保持复用。Curve完整native点集与float32文件相同，wire仍按原512元素/2048字节拒绝大结果，不冒充完整bridge曲线成功。

当前整段bridge_result_value、encode_result、handle owners/free、参数解析/派发及context保持；bridge_call_main_cb完整差异仅flat FX排除与inclusive-arity/错误格式，实际helper和getter表固定0/1已核等价。整模块sv_thunk执行token只去掉intern helper的static，正文未变。原normal diagnostic仅添加empty array允许NULL，所有源Curve非空故旧路径相同；Var/borrowed array/context/native signatures/used ABI及wire保持。原BODY/closure/descriptor完整原字节和当前IDA边界匹配，ABI/current旁注与总表签核严格限定正常读取；capacity/ID/clone/transient等项仍需各自证据。static-current原验证器通过，current source归属与最终结果见replay-closed。早期replay-final只是工具期待遗漏完整arity helper条件，非native失败。

IDA追加保持旧文，最终保存读回/hash在ida-checkpoint.json。static-binding skill澄清五参RTTI不是unwrap、self Var.tag getObject、slot2转BODY时+8及inclusive arity；未重新认证其其它历史叙述或做模型路由试验。C header仅注释变动，执行token保持，无产品重建/部署/模型调用；严格头文件检查、公共层守卫通过。transport.json只读确认PID77636/FILETIME134369264478235199、原DLL/source副本哈希、inactive/无probe/存活；当前无遗留远程job。

下一步明确核bridge qualified方法的错误self类型分支：当前qualified名称直接选表，handle类型只用于bare名称拼接；返回对象的Point/Curve RTTI分类不等于调用前self验证。先静态追对应BODY到environment错误回调，判明是否安全、错误如何返回，再决定必要修复/拒绝验收；不要直接向Curve调用Point native getter探险。本项仅有源码缺口，尚不推定host会崩溃。inventory/F0非空来源阻塞仍保留。

## 2026-10-19 当前接续：共用RTTI静态签核

`rtti-current/replay.json`为passed_selected_rtti_and_current_consumers；选定模型/绑定TD原字节及编码类型名、官方BODY actual R8 source/R9 target/caller stack+20h reference0与中央SvHostDynamicCastFn吻合。原JEFUHNTJ source→MIDUYS target调用正确，旧宏方向注释相反，已修正；MIN_GW调用者不提供MSVC异常边界，flag0不是失效RTTI/stale指针安全保证，sv_thunk.c原泛化说明已缩限。头文件及thunk全部执行token与b6ac222保持，C实现未改。

权威IDA原dynamicCast函数A0B4F0..A0B710合并了两个PE runtime records。按原PE unwind改为主函数..A0B655，增加独立邻函数A0B658..A0B706；主函数设已核Win64签名/host_rtti_dynamic_cast名，TD及主函数保留旧有效注释追加新证据。两次早期静态解析失败为工具未处理nonvolatile零值及不会到达cast的arity失败分支，报告保留。最终按整函数字节和路径复算通过，损坏正常路径零定义的对照拒绝。IDA保存读回与最终hash在ida-checkpoint.json；原过宽static不覆盖，当前static-v2+ref-static。

未新做业务实机矩阵，复用edit-note-json已完成C模型/history及适用实现；仅rtti-current/transport.json重新确认PID77636/FILETIME134369264478235199、同path/DLL/source副本、inactive、无probe与存活。没有模型调用/修改或产品重建/部署；既有DLL c048440d…9f75d9仍适用，当前无遗留远程操作。C/C++严格头文件检查、公共层守卫通过。相关RE skill同步修正RVA公式、IDA优先入口、五参dynamicCast及独立unwrap、ProductRegistry非安装清单；skill-validation.json记录结构/链接/有界命令和未做model routing试验的限制。下一步核PitchControlCurve/Point等其余类型/私有实际消费者；inventory/F0缺口继续保留。

## 2026-10-19 当前接续：单音符编辑/删除RPC已修复

**最新owner：`edit-note-json/deployment/report.json`，PID77636，启动2026-10-19T23:34:07.8235190Z，FILETIME134369264478235199。** 本地/安装DLL SHA256 **c048440d3154f89c84ac772e46be1f2d6f47479d557f8f1752e2b76c809f75d9**。副本`edit-note-json/deployment/fixture/Sample Project.svp`，源/副本577adf…6098保持；旧PID83408已按owned流程终止。`live/report.json`为passed_deployed_edit_remove_note_rpc、restored=true、pending=false，native全部run0/unload1终态。`postflight.json`确认同owner/FILETIME、inactive、无probe、双DLL/fixture哈希一致及有界存活；当前无遗留build/native remote job。

`sv_edit_note`/`sv_remove_note`改用params直接成员、精确int32索引（默认0，ref只额外允许主组-1）和无NUL JSON文本；edit先完整验证全部五字段，错误duration等不再被忽略并应用其余字段。时间为JSON int64 blick整数，正duration、非负onset，提供时间字段时与当前另一值组合检查end溢出。文本不再128/192截断，整个JSON文档保持到同步GUI完成。GUI内目标/bounds检查和原公开C setter，保留进入时已有session，只finish本次隐式session；成功remaining是真实数，noteIndex仍为请求索引。保留原逐字段事务，五字段edit产生五个undo记录；没有引入新host ABI或改C setter。late SDK/finish错误保留sdkCode/cleanupCode、成功setter计数及可能已修改标志，不伪报原子回滚。

`baseline/report.json`保留旧代码对lyrics合法+duration0假成功的独立C断言失败，非宿主崩溃；`targeted/report.json`和最终完整SDK回归覆盖错误字段/索引/重复/NUL、长文本、精确大整数、时间组合溢出、lazy-read错误收尾、中途setter及finish/派发失败。`build.json`记录SDK/adapter exit0，batch/voice/binding完整入口回归也通过。生产C++/factory/access/layout/internal与上一批实际验收源码SHA保持；复用Note数字/文本/集合完整静态函数及原PE字节，并在当前宿主核对加载代码。没有重复旧端点/极值矩阵。

实际C完整模型核对共享组全部occurrence的五字段修改、长Unicode/音素及五次undo/redo/undo组，显式session编辑和删除/真实remaining、删除undo/redo/undo再回到原始值；最终内部重新载入后全模型/history恢复，源/副本不变并10秒存活。source snapshot/C getter按官方整数pitch读回60（输入60.25），无微分音承诺。

下一步按总表处理仍未关闭的inventory安装/激活来源和F0非空样本及其它实际私有消费者；本次没有将其升级为通过。其它legacy endpoint也不由这两组RPC修复自动获得完整payload保证。

## 2026-10-19 当前接续：批量音符插入已修复

**最新owner：`batch-notes-json/deployment/report.json`，PID83408，启动2026-10-19T23:24:45.4007120Z，FILETIME134369258854007128。** 本地/安装DLL SHA256 **35164b3eb82f03b0ea81e0ec2041793ad1255b432dfd26f0f5d5e8c46bb5744a**。副本`batch-notes-json/deployment/fixture/Sample Project.svp`，源/副本577adf…6098保持；旧PID17620已按owned流程终止。`live/report.json`为passed_deployed_batch_notes_rpc、restored=true、pending=false，native全部run0/unload1终态。`postflight.json`确认同owner/FILETIME、inactive、无probe、双DLL/fixture哈希一致及有界存活；当前无遗留build/native remote job。

`sv_add_notes`与历史别名`sv_batch_edit_notes`均为插入：先完整解析params/全部notes再GUI派发；移除64个和31字节截断，JSON解码文本、NUL/type/重复known字段拒绝、pitch原double范围、时间精确int64及溢出保护。显式timeUnit blick使用整数，省略时保留旧数值量级转换。先独立工厂准备全部音符，再由新私有host_add_notes复用原addNote setter，在本次session内仅第一个附加开启新事务。隐式session完成通知；caller已有session保留。晚native/清理失败报告实际前缀及错误，不做不可靠回滚。

`baseline/report.json`保留旧代码对pitch127.5截断并假成功的独立C断言失败，非宿主崩溃。`targeted/report.json`及完整SDK回归覆盖数组/类型/时间/Unicode/65音符和受控失败；`targeted/ownership.json`直接编译当前工厂owner，验证选择性释放保留另一调用者及跳过已转移wrapper。完整C++原owner测试覆盖单boundary和native前/后失败的added语义。`owner-preservation.json`核对除新增私有批量helper、默认true尾字段和唯一边界条件外，整个旧C++源码执行token不变；普通公开C setter默认仍开启各自事务。原Note collection/factory/thunk ABI证据复用并核对原PE与当前加载字节，无新host ABI。

`build.json`记录SDK/adapter exit0；首个构建因独立Playback完整TU测试新增count getter缺失链接桩失败，原日志保留failed-v1，补fail-on-use桩后通过。工厂补充测试在该完整构建已跑过原版本后另行严格编译运行，通过17模型/17删除。真实宿主覆盖无效尾项不创建/history不变，三音符长Unicode/小blick完整C读回，单次undo/redo/undo，alias显式session保留/finish/undo，最终内部重新载入并全模型/history恢复。官方pitch getter为整数，60.25写入按官方转换读60，未承诺微分音。

下一步修复独立的`sv_edit_note`/`sv_remove_note`参数路径：旧实现会忽略无效字段而应用其余字段，歌词/音素截断，索引仍由全文数字扫描；先验证明确合同再复用已有C setter与事务证据。真实安装/激活inventory与F0非空样本仍开放，不能以本次音符插入验收代替。

## 2026-10-19 当前接续：声学参数RPC严格解析/所有权已修复

**最新owner：`set-voice-json/deployment/report.json`，PID17620，启动2026-10-19T23:02:35.0910130Z，FILETIME134369245550910130。** 本地/安装DLL SHA256 **cdc6392ff4308a36c8c2bda668b15a0e96989541ff2a5de6272435740185122e**。副本`set-voice-json/deployment/fixture/Sample Project.svp`，源/副本577adf…6098保持；旧PID36072已按owned流程终止。`live/report.json`为passed_deployed_acoustic_voice_rpc、restored=true、pending=false，所有native run0/unload1终态；`postflight.json`同owner/FILETIME、inactive、无probe、双DLL/fixture相同且10秒存活。无遗留编译/native remote job。

live`sv_set_voice`先按params对象解析全部字段，重复known keys／错误类型／NUL／超长文本／非int32索引／小数singers／float32溢出整单拒绝；singers为JSON整数1..16，consonantStrength0..2、spacing0.5..2按原double范围检查，第一组五float参数不加UI-slider范围。补loudness。vdbUri非空为原C绑定断言，vocalMode只断言当前存储标签，不选preset。GUI callback完成可选标签检查/原C masked setter/实际读回；进入时已有session保留，只有本次隐式session负责finish。成功schema保持status/trackIndex/vdbUri，文本编码；错误保留sdkCode、UNSUPPORTED映射-32006，其它SDK失败不再全报参数错误。没有新host ABI或公共C合同，mock未新增此live方法。

`baseline.json`保留旧代码对singers2.75假成功的独立C断言失败；`targeted/report.json`核初版声学与绑定endpoint生产代码，新增全字段／嵌套诱饵／末尾finish失败用最终完整SDK回归覆盖。`build.json`保留SDK/adapter实际exit0和日志。新增test_rpc_set_voice.c控制SDK读写/finish失败，编译实际parser/GUI callback验证mask、转换、文本、完整拒绝、错误及session所有权；public C分发入口另验非法声音参数不进入GUI。原绑定endpoint复用私有rpc_track_index，与原逻辑一致且其专项通过。未改变 typed C setter/native ABI，原voice-current证据继续适用。

`probe_sdk_product.py --voice-rpc`重用未变的`bind-database-json/helpers`（当前源码/产物hash检查通过），完成正常八字段写入、wire拒绝与通知、完整C模型及history、显式session no-op与caller finish、undo/redo/undo、原副本native重载恢复；两个assert文本强制JSON Unicode escape。preset仍为原标签，未推断声源可用或合成效果。下一步核其它legacy模型写入的全文参数提取与部分写入，原inventory/F0阻塞保持，不重复空注册或已验收CRUD。

## 2026-10-19 前轮：数据库绑定RPC参数/GUI读回已修复

**最新owner：`bind-database-json/deployment/report.json`，PID36072，启动2026-10-19T22:50:55.6000790Z，FILETIME134369238556000797。** 本地/安装DLL SHA256 **eb1cec249b1f4a9ed2060dda2eae8f11dee86f8a60710d8942f1d0c197ae9dcc**。副本`bind-database-json/deployment/fixture/Sample Project.svp`，源/副本577adf…6098保持。旧PID9248已按exact-owned流程终止。`live/report.json`状态passed_deployed_database_binding_rpc、restored=true、pending=false，全部native run0/unload1终态；`postflight.json`同owner/FILETIME、inactive、无probe、双DLL/fixture相同及10秒存活。无遗留编译/native remote job。

live两个别名`sv_bind_singer`／`sv_set_database`改为yyjson解析params，复用bridge_copy_string与rpc_json_result；name为解码后非空、无NUL、<64 UTF8字节，trackIndex缺省0，显式须非负int32整数，known key重复拒绝。只从工程主轨读取donor，全部七字段通过原C setter绑定；同一GUI回调完成查找/finish旧session/绑定/读回/finish读session。读回或收尾错误返回失败，动作已完成时不回滚。没有新增host ABI、公共C合同或mock方法，inventory/F0仍开放。

`baseline.json`保留旧代码产生非法JSON的独立C测试断言失败；不是host crash。`targeted/report.json`为修复初版专项，新增超长名称及显式session保留检查由最终完整SDK回归覆盖；`build.json`保留SDK/adapter真实exit0与日志。`test_rpc_bind_database.c`编译实际生产endpoint/GUI callback，控制SDK结果验证JSON/完整描述复制/调用顺序/拒绝和失败传播；完整public C入口另验两别名拒绝在GUI之前。实机新`probe_sdk_product.py --database-rpc`以完整C模型/独立文件预期核escaped名称绑定、alias no-op、wire拒绝及undo/redo/undo；最后native加载恢复原副本，模型/history完整相同。

本批为progress，goal active。下一步核`sv_set_voice`旧JSON数字／文本解析及错误传播，复用原C声学参数setter及ABI证据；不重复空registry/目录请求或已经签核的绑定矩阵。

## 2026-10-19 前轮：Automation 暂存计数消费者已核

`automation-private-current/report.json`核三个生产uint64暂存计数及90h最小读跨度；四个原函数的IDA bounds／原字节一致。当前add的完整可达GUI owner／定义验证／getter／thunk及used ABI保持；`consumer.json`复用现有specialization检查，不以整份sv_live.c哈希不同判已验收add失效。旧overlay partial/all、C读数／释放／提交history和源恢复已从原始资料复算通过，输出`automation-overlay-v1/verification-private-fields-20261019.json`。无新host调用；pending setter仍仅现有隔离测试，非新实机覆盖或官方pending分支。IDA两处追加保存读回，layout及总表同步。产品和最后owned host未动，实际使用前仍重新核身份。

本批为progress，goal仍active。真实inventory／F0来源缺口保持；下一步核其它实际C消费者与剩余不可靠legacy payload，避免重复已签核增删改或空注册观察。

## 2026-10-19 前轮：声库安装分类仍依赖空注册来源

新增 `inventory-source/installed-status-static` 和 `installed-status-producer` 为完整静态证据，原函数与权威 IDA 字节一致。A6B030 的 versionLatestInstalled 取 preferred 或备用键，不能据字段名判安装；D8AF60 从同一 manager 复制列表，D70370 从 ProductRecord 获取 license_type／试用天数，D8A9E0 通过授权显示门禁后才按 entry fallback 分 NOT INSTALLED。AFC730 返回 borrowed 本地／目录／默认产品记录；不是新清单或通用激活谓词。IDA 五处追加注释、保存并读回；layout 现有字段旁注与总表同步。未调用版本构造器或重复空表请求，产品 DLL 与宿主未改。

现有证据无法提供宿主正常注册的非空数据库版本。下一步需要该版本与可解析的有效 descriptor，才能完成真实 inventory 和 F0 DOUBLE／VOID 样本。物理文件、工程 singer 绑定、目录请求 completion 都不足以替代。其它 legacy payload／diagnostic 尚未整体签核，不能由公共 RPC 信封通过外推。先转总表中仍待签核的 Automation 私有字段／消费者适用性；现有通过的业务不重跑，不继续空注册来源调查。

## 2026-10-19 前轮：公共RPC入口/完整响应/C导出已修复

**最新owner：`rpc-dispatch/deployment-export/report.json`，PID9248，启动2026-10-19T22:27:47.1981420Z，FILETIME134369224671981424。** 本地/安装DLL SHA256 **53f976cfbb6ed6be2d28f969820b2102b0b635e89df7ad757655db3196ab57bf**。副本`rpc-dispatch/deployment-export/fixture/Sample Project.svp`，源/副本hash仍577adf…6098。最新closed native reference为`rpc-dispatch/live-native-v2/report.json`，restored=true、pending=false，driver run0/unload1已terminal；`postflight.json`确认exact owner、inactive/commits1、无probe、双DLL及fixture一致且10秒存活。旧PID80132/35712已由各自owned部署流程终止，不再使用。无遗留compiler/native remote session。

`sv_rpc_dispatch`的live/mock入口共用`SvRpcEnvelope` begin/end owner：yyjson顶层解析、95B method/合法id/optional2.0/params对象及重复envelope key拒绝；ID动态编码并保留到同步路由结束。协议错误返回完整JSON/0；NULL/容量<64及无法表示响应为-1，可写输出清空；后端动作不因编码/容量失败回滚。响应验证id、version及result/error形状，截断优先-32006、非法编码-32603，仍放不下则清空/-1。缺省id回复null为兼容行为，非notification；未实现batch。没有改C模型ABI、GUI/事务owner或新增host地址。

legacy`sv_get_track_info`与`sv_get_notes`改yyjson并用strcpy复制各个借用getter结果；取消8192B拼接中间缓冲，max0..256越界拒绝。其它legacy payload helpers仍未整体改写/签核。先前native DLL缺`sv_rpc_dispatch` named export（exports-before.json），已在dwmapi.def补齐，exports-after.json及真正C GetProcAddress调用通过。共享response guard不能代替endpoint业务校验，也不能据此称所有legacy diagnostics可靠。

`rpc-dispatch/build.json`记录完整SDK/adapter实际exit0；新增维护`test_rpc_dispatch.c`分别链接两端完整C入口，live GUI callback拒绝以保证独立进程不调用host；`test_rpc_legacy_reads.c`用实际编码片段和mock C模型验长列表/转义/容量。`targeted-v2.json`保留旧mock独立进程NULL访问违规（非宿主崩溃）、旧live路由/ID问题及当前通过。`targeted-first.json`是64B长度错误假设和native测试缺diag stub，不是产品缺陷。`read-encoders.json`通过。

第一次部署至owned35712后，`live/report.json`在active startup read session检查处停止（pending=false）；此前读取建立的session需要finish，`live_check_v2.py`复用该完整捕获并显式完成通知，`live-v2`通过host wire/id/拒绝及文件Track/Note、模型保持。补导出仅重链adapter（export-build.json exit0），按相同生命周期替换为当前9248。`helpers-v2`冻结C helper/loader；`live-native-v2`实际worker C导出包含escaped/NUL/uint64 id、无效信封不执行session.begin、NULL/out guards、tools/list截断错误及两条音符文件读回，完整样例C模型/history0/0与前后一致。`live-native`旧探针把tools/list误写tools.list导致预期错误，run/unload均terminal且模型相同，保留原报告；controller现在异常明确status=failed，旧incomplete+failure不算通过。无Frida、桌面输入、voice/cache/recovery修改或audio证明。

下一步：真实installed/activated inventory和F0可用实样仍开放；不要再重复空registry探测。公共RPC信封及C导出已闭环，其它legacy payload/diagnostic、剩余private consumers不外推。先看PROGRESS，再选现有证据和新的来源路径。

## 2026-10-19 前轮：mock 工厂所有权与失败路径已修复

`mock-lifecycle/targeted.json`用实际mock实现和仅包裹calloc/free的allocator计数重现旧源码的满表未登记Track/Ref、Automation漏回收、无效文本/Note数值、借用工程文件名UAF、部分main-ref创建残留及invalid tick；原失败保留，当前同一C调用通过。新维护测试`test_mock_lifecycle.c`已接入native runner；mock注册表仍是单一reset owner，Automation用私有侵入链纳管，无新增公开free。Track/Group/Ref/Note保持原32/64/64/1024容量；Automation不人为新增容量。Note便利工厂调用已有create/setter，失败remove registry+free，detached不产生history。GroupRef允许NULL或当前Group，文本均先UTF8及实际存储长度验证，拒绝而不截断。

create_project在teardown前验证并复制输入name，允许借用旧file_name；有效替换仍先销毁旧世界再alloc，失败not-ready，可由init重试。reset去掉重复teardown，单次generation变化并清session/commits/history；main-ref第二次分配失败释放fresh Group及其注册位置。所有factory结果含Automation必须由reset管理，`test_automation_contract.c`移除caller free；mock header补所有权、默认值、错误/capacity及clock适用性。Tick仅忽略负数/NaN/Infinity，其余保持固定120BPM duration/end行为，非audio/tempo-map。

`defaults.json`比较live/mock当前`sv_fx_params_init_defaults`完整tokens、NULL no-op及sizeof全清零，二者相同无native调用；public header明确legacy SDK兼容初始化，不等于host默认FX或legacy live get/set支持。下一步共享RPC入口及其它未核私有消费者，inventory真实installed/activated和F0实样未关闭。没有宿主部署、探针或native业务调用；宿主owner须下次使用前重新核对，前次identity不当作本轮活性证明。

`build.json`记录cmd build_sdk.bat实际exit0；`sdk-build.log`含新factory测试、原Note/Automation/bridge/server及全部native边界回归通过。重建libsv_live.a整体hash由d9889e…734f4变为34493e…d9e，ar -tv显示非零成员时间戳；`live-objects/complete-v2.json`逐对象核对当前代码与已有签核对象或本轮baseline，均相同。第一次`complete.json`给Automation选了过早的20261018对象而失败，已保留；当前sv_automation.c与02be1da字节相同，其baseline源码重编对象hash bd4e60…d4df与当前归档相同，不是SDK故障。`sources.json`保存旧失败/当前测试及产品源码hash；无新的host ABI调查或audio/voice inventory证明。

## 2026-10-19 前轮：FX v2 getter 当前适用性已核

原FX getter的完整native BODY/trampoline/builder/filter及closure141599090，与权威IDA函数边界、loaded字节和原始PE保持。当前7个读取/解码函数仅`fx_read_main`单arity→exact0 guard有语法变化；固定目录min=max0和helper语义已核，其它tokens/used ABI相同。`tools/verify_fx_sdk_evidence.py --reuse-current`明确限定原sdk-live-v4，核frozen来源hash、当前消费者及used ABI、目录、helper与当前实编public descriptor，再复算原始文件/官方/raw200B C结果。保留默认完整header hash严格模式，未以忽略header变化代替布局检查。

`captures/revalidation-20261019/fx-getter-current/replay.json`通过：当前200B及26字段offset/enum与原描述器一致，原样例+FX变体cold env/GUI owned release/NULL及wrong-type/output guards/跨调用保留均有效。`objects.json`从当前archive用ar x提取；`source-objects.json`重编sv_fx.c、sv_thunk.c，三方hash与已验收fx-public C读写对象相同：FX 9a4b79…a437、thunk80a5b5…001。没有重跑旧Frida探针，没有产品重链/部署或新增模型/native业务调用。最新完整真实C读写仍fx-public/live，最新部署和closed native reference仍initialization/deployment及initialization/live。

IDA追加一处当前复用旁注、保留旧文并save/readback；`ida-notes.json`、`ida-checkpoint.json`，IDB SHA256 **68bde8ca54714eb49aaf9e66486a800ba59f7421964188ca38bd7af0e9bb819b**。只读`postflight.json`确认原PID80132/FILETIME、inactive/commits1、fixture/DLL不变、无残留probe且10秒存活。原生FX setter另有通过证据；getter不声称可听DSP、任意stale/deleted或pending overlay。mock无完整schema而UNSUPPORTED，仅是mock能力限制。下一步剩余mock/共享公开接口与legacy默认值helper；真实inventory和F0实样继续开放。

## 2026-10-19 前轮：工程打开合同与当前适用性已核

本轮没有产品编译、部署或新native打开；最新owner仍为initialization/deployment/report.json，PID80132／启动2026-10-19T21:48:04.8825800Z／FILETIME134369200848825802／DLLdcf077…6d9f0，最新closed native reference仍initialization/live。project-open-current/postflight.json重新确认exact owner、inactive/commits1、无probe、源/副本/DLL及10s存活。没有pending remote/compiler任务，goal active。

C open完整validation/dispatch与root-reads已验源码保持；open_main的两处raw cast已集中为现有layout typedef，参数/owned path/忽略返回不变。完整C片段编译/assembly只出现constructor前四条独立mov调度次序改变，剩余全部相同。初次COFF全等失败保留replay.json；第二次因shared header多一个无关sv_rpc_singers声明而全文件不等，保留replay-v2.json。final_replay.py/replay-final.json显式限定两个差异，并独立核raw/source/完整静态bytes，不掩盖改动。

完整open caller/normalizer/parse/install链与原PE、权威IDA bounds一致（ida-bounds）。native函数消费路径+1引用，返回无可用加载结果；196格式样例为已验正常路径，legacy<180转换/损坏或race文件可能触发UI，不宣称通过。原read-fixes/reload-v1 active session后open/commits+1、旧token在重分配前拒绝及path/count读回复算；project-open-json-v1的escaped Unicode/emoji加载/ASCII恢复和JSON/path拒绝raw复算。本轮不运行旧Frida工具；沿用其时点观察，不当成新trace。当前shared session消费者/used ABI、project_open_rpc、shared JSON .c/test、bridge reset/free-slot入口与已验源码保持。裸C与bridge混合生命周期及任意stale/ABA不外推。

initialization最近部署通过当前产品RPC→sv_open_project，原始完整样例C snapshot再次file projection匹配，并已有模型/history及fixture恢复；它为当前正常证据，非重新调用。公开头文件错误的active refusal改为先end/finish/release，补NUL/空、UTF8/511B边界、suffix/files、GUI与cleanup错误、path借用、pointer失效和SV_OK/readback合同。产品函数/ABI/符号不改。layout旁注与IDA追加当前结论，保存/readback/diskhash见ida-notes/checkpoint；其它旧注释保留。

下一步FX v2公开读取getter及剩余mock/共享接口；installed/activated inventory与计算F0实样继续开放，现有阻塞不因新状态记录而关闭。

## 2026-10-19 此前接续：初始化／ready缺陷已修复

当前owner为`initialization/deployment/report.json`：PID **80132**，启动 **2026-10-19T21:48:04.8825800Z**，FILETIME **134369200848825802**，DLL SHA **dcf077d56528797c85e9e1ed762f2ba356490c6e517a88e6bee513f3f7f6d9f0**。fixture=`initialization/deployment/fixture/Sample Project.svp`，原件/副本仍577adf…6098。仅在identity/ownership/文件核对后终止前一数学测试PID81460；新host使用两个detached flags且内部open/readback通过。最新closed native reference=`initialization/live/report.json`；postflight同owner/FILETIME、inactive/commits1、无probe、文件/DLL及10s存活通过。没有pending remote或compiler任务，goal active。

真实旧C在普通进程仍init=OK/ready=true，见foreign-before（DLL与本轮installed-before相同）；新DLL foreign-after为-6/false。live init改为私有Interlocked状态和固定main image、readable/executable、MEM_IMAGE allocation owner与完整B94D60..B94F73指纹（531B/FNV1a64 7ce86f833329a87e）；所有运行时定义集中layout。失败不置成功，NOT_READY可重试，错误base/owner为UNSUPPORTED。指纹为启动代码准入，不认证所有ABI/任意版本；不调用Playback方法。ready迁到同owner，只有成功初始化和实际GUI callback完成才true，不产生session/model调用。adapter复用sv_init有界重试，失败不启动RPC，去掉另一个首字节判断。

mock ready按工程存在性；init分配失败返回INTERNAL，lazy Editor/Playback失败返回NULL，session begin失败不假激活。三个维护测试执行实际live初始化片段、adapter启动函数和完整mock源，覆盖权限/guard/末字节错、retry、GUI不可用、allocation fail/root/reset及adapter拒绝。regressions-first.log和最终sdk-build.log均工具实际exit0；adapter-build.log实际exit0。sdk-objects重编三C对象与当前两个归档相同；header后来只有注释精确化，无ABI变化。

initialization/live新真实C worker81160/GUI7320均init0/readytrue，生产ping readytrue，full captured before/after模型/history相同，源/副本不变。replay.json独立核对raw hashes/driver terminal unload、冻结helper及当前语义、original/loaded完整gate、FNV、前后foreign实际C及对应部署DLL、对象与postflight。runtime-admission-before只读旧owned映像确认MEM_IMAGE/owner/完整字节，无native业务调用。IDA追加当前指纹用途，保留原Playback注释并保存/readback/diskhash见ida-notes/ida-checkpoint.json。没有新可听/dirty-pixel/通用busy状态或F0/installed证明。

生命周期skill按当前维护工具、实际派发和新初始化合同更新；名字/描述/语言/触发范围保持。旧按进程名kill、inline fallback、void返回与重复fence已去掉；host_ctl只launch不记录PID/ownership，不能据launch/RPC认领宿主。当前工具路径/结构/边界作静态核对，实际部署/拒绝/派发证据如上；不声明模型路由行为已实测。

下一步复核`sv_open_project`当前适用性及其余mock/共享接口（验收总表仍有待核证项）；真实inventory、计算F0实样继续开放，不因新PID重复旧空registry路线。

## 2026-10-19 此前接续：数学缺陷与错误闭包表已修复

当前真实owner为`math/deployment-signed/report.json`：PID **81460**，启动 **2026-10-19T21:38:28.7138980Z**，FILETIME **134369195087138984**，本地/安装DLL SHA **9b4456b940206bae7a87233edfe4e3f024eca6c83d1884baa2f99c2bd3ff1f98**。fixture=`math/deployment-signed/fixture/Sample Project.svp`，源/副本hash仍577adf…6098。前一数学部署PID63928在identity/ownership/fixture核对后终止；最初PID78672的替换见math/deployment。新host DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP，内部open/readback通过。最新closed native reference为`math/after-signed/report.json`；`postflight-signed.json`确认同owner/FILETIME、inactive、无probe模块、DLL/fixture及10s存活。没有pending remote/compiler任务，goal active。

`math/before-corrected`实际旧导出C与官方数学闭包比较：15/10旧20/官方2；负数/极值也不同；0.3秒93.234BPM旧328929551/官方328929552；pitch/frequency需输入/输出float32；BPM0/负值没有官方fallback120。新增host-free `sv_math_contract.h`统一live/mock，修复这些语义及CVTTSD2SI整数结果（非有限/越界INT64_MIN，无C UB）。所有非零有符号unit的roundDiv按原ADD/SUB wrap、negative-minus-half+1和IDIV实现；零unit保留SDK旧input-return fallback，不进native整数除零分支。当前公开合同说明常数BPM、IEEE值/转换及精度；不证明FP状态/errno或全部CRT舍入边界。

实际BCF0B0注册证明`SV.blick2Quarter`表为14159B930/slot2 B88680/arity1，旧14159B370→B88520→BC4C40不是真getter。正确`pitch2Freq`表141599F00/arity1，小写兼容项仍保留。维护extractor新增可选include以只取已审方法（全SV旧遍历遇到无function候选的失败保留）；generator新增显式replace-table门禁、修复缺失arity的unknown默认处理，按实际提取更新两份维护输入和生成C。static旧blick2Quarter与static-extra只是被否定的候选；static-corrected才是当前真实方法。static标签fastExp2实际是CRT pow(double,double)，不能从旧标签发明一参ABI；SDK无需直调它。

`after-live`先验证通常数学场景；补审负unit后，最终`after-signed`包含相同场景及17/-2→-8、INT64_MIN/-1→INT64_MAX，新导出C与官方结果一致，原始整数/DOUBLE bits和完整模型/history保持。`replay-signed-final`核对旧失败/新结果、冻结helper/输出、原始/loaded完整gate及注册接线。诊断`--math`仅调用已审纯数字closure，INT64/DOUBLE和VOID self，无对象借用或模型setter；结果正常release，当前API export通过GetProcAddress取自已部署adapter。最初before-live因unknown arity在方法前status-6且run/unload均终态，无crash；修正目录后before-corrected保留业务失败，不重制造fatal输入。

最终`sdk-signed.log`/`adapter-signed.log`均有工具实际exit0，`sdk-objects-signed`两C对象与当前归档一致（包含共享数学头快照）；前一SDK完整构建为sdk-complete.log。新public数学回归分别链接mock实际对象与live实际片段。先前sdk-final失败是Bridge测试把unknown总数固定为5，已改为保留未知门禁行为覆盖；旧失败保留。最初sdk-build-report中退出码是生成器填值而非观察值，不采用；最终使用捕获到的真实exit0及success日志。五IDA注释保存/readback/diskhash见math/ida-checkpoint.json；signed补审修正旧nonpositive fallback断言，追加结论并保存读回见ida-signed-notes/checkpoint.json。其它历史域未因数学修复重复整套实机。

下一步明确并修正`sv_init`失败仍置initialized=true、`sv_is_ready`仅读标志/Mock恒true的合同与代表性启动/拒绝。真实installed/activated inventory、计算F0实样及其它未签核项保持开放；不因host换代重新重复空registry探测。

## 2026-10-19 此前接续：Automation.add／Note能力合同

`automation-add/replay-final/report.json`为原actual C矩阵独立重放与当前add准入：public wrapper/set_values/host_set_values、动态definition bounds及float拒绝合同保持。`set_main`仅按此fixed Automation receiver/HostSetter默认值移除不可达Track/Mixer/Playback/TimeAxis/Note分支，剩余整个callback相同；新增Note参数/返回值、bounced和arity guard变换均逐段检查，不忽略任意插入代码。ARRAY decoder从局部提取至internal后的完整body保持，definition0/add2表和guard函数已核；SessionFinish/默认owner、used旧ABI和定义aggregate保持。旧六COFF成员及冻结compiled source digest匹配，实际旧DLL保留于note-collection-setters-v1/deployment-v1/installed-before.dll，SHA c82e2c…94fb。共享thunk源码仍匹配editor-current签核，不重验同一机制。

原新键/覆盖/BOOL false成功/no-op/负及宽blick、范围拒绝/history/恢复复算；其它raw操作保留采集时点范围，删除/clear已有另批验收。`automation-add/ida-bounds.json`完整static-v1..v3原字节/权威bounds相符；`boundaries`现有生产定义/ARRAY/释放回归通过。开发中的wrong artifact/源码不等报告保留，不是host业务失败。

`note-capabilities`新static及Note/nested-registration完整捕获：BC0060的25个own方法与BC2C90继承3方法无setPitchAutoMode/isDetached，BBF2E0合法typed Note直接BOOL1，没有mode字段读取；原PE无narrow/wide setter literal。`replay-complete`将当前GUI callback文本新增case排除于MODE/DETACHED，核对其余所有执行token、callback布局/标量enum/指定初始化、公开签名及used宏，复用原actual C/official scalar/worker记录。detached-capabilities-replay2-20261019重新复算旧SDK factory provider0/C true→attached provider非零/C false及按新Group重新解析redo；不是当前factory任意生命周期的新证明。现有生产layout/拒绝回归通过。public仅补本版固定AUTO/失败中性值与无setter说明；实现未变。

两IDA新增repeatable注释保留旧内容，保存并读回/diskhash见note-capabilities/ida-checkpoint.json。无本轮host调用、产品DLL重建或部署，最新真实身份/终态仍是catalogue-postflight采集时点；没有pending remote/compiler任务。真实installed/activated inventory和F0样本、未签核其它C/ABI继续，goal active；下一步核对初始化/数学/mock剩余项，不扩展平行台账。

## 2026-10-19 此前接续：编辑器选择证据复用

`editor-current/reuse-final.json`为当前消费者准入与原始证据重放：五selection函数（仅fixed1 guard等价变换）、完整公开签名/回调aggregate、used旧宏、固定两个closure接线，以及旧setter与现object_method+setter的wrapper/invoke/alias/cleanup组合相符。`__ptr__`固定specialization及invoke typed aliases逐项比较，当前完整thunk/aggregate/签名准入复用note-attributes-v1/pending-native-build-v1已编译源；未引用可变当前archive冒充旧build。原build-source-check-v3冻结源/三个COFF成员digest与保留DLL note-numeric-setters-v1/deployment-v1/installed-before.dll的4dc40e…7fb61相符。root/navigation/session已签核共用owner仍适用。

原live-v2全部raw C/GUI事件、官方/file UUID+offset和restored-content-v1完整恢复独立重放；两现有生产代码隔离回归通过。`ida-readback.json`原body/trampoline/注册/focus及下层document/editor全函数原bytes与权威bounds相符，已有选择注释保留，无新IDA变更需保存。本批脚本开发失败reuse-v1/v2/v3保留，均无host操作；reuse-final为完成结果。没有新增业务或将旧controller静态路径升级。

本轮没有host调用、编译产品或部署；最新真实owner/native reference仍是下节catalogue-postflight时点，不能宣称本轮重查PID。无本轮remote/compiler未完成任务。保留instrumental/no-op与focus限制，foreign/stale仅隔离，pending编辑终结未验。下一步按总表处理尚未签核公开C，含Automation add接线、detached/pitch-mode限制、math/init/mock等；真实inventory/F0继续开放，goal active。

## 2026-10-19 此前接续：正常目录请求完成／仍无非空参考

`inventory-source/catalogue-live-v2`实际AECA40 normal catalogue请求完成：GUI85336，copies1/moves2/destroys4/invokes1，sourceConsumed、refs0、后续GUI barrier后run0/unload1；records0，basic project/session before==after/inactive。只用private typed inline callable64 owner，不用跨编译器C++库对象。host native pipeline网络线程→96B CallbackMessage→731C80 response→7317E0发布/完成/释放；`.pdata`原项恢复权威IDB缺失run72F680..72FF9D，仅分析定义无字节修改。完整13body/tables及IDA bounds、五注释保存读回见catalogue-callback-{static,ida-bounds.json,ida-notes.json,ida-checkpoint.json}。不是HTTP成功、授权失效或零installed结论。

首次catalogue-live因诊断入口漏action白名单，在host/API前terminal20/unload1；旧pending=true标记错误，原件不改，catalogue-request-replay-final按旧raw终态及冻结入口源判为closed rejection。白名单/控制器pending判定已修复。catalogue-helpers-v2为实际live构建；最初catalogue-helpers的completion-test.json验证源销毁后copy/move context仍活、最终destroy才signal，owner header/layout保持所以复用。builder --catalogue现自动编译执行该测试，catalogue-helpers-auto-test通过；没有为builder改动重复实机请求。

最新closed native reference改为catalogue-live-v2/report.json；catalogue-postflight.json同PID78672／FILETIME134369063356404978／DLL2fed43…ea0b0、inactive/commits52、无probe、源/副本hash及10s存活。ownership仍timeaxis-final/deployment/report.json。所有本批remote/compiler终态，无授权cache/认证操作、无产品重建部署。正常请求records0未提供可解析声库参考，inventory/F0保持开放，不重复相同空结果；下一步复核sv_editor_set_current_track/current_group的当前ABI、选择与恢复，余下公开C/math/mock/初始化等仍按总表处理，goal active。

## 2026-10-19 此前接续：目录发布链／会话凭据存在性

`inventory-source/catalogue-publication-static`八完整函数及IDA bounds核对通过：AECA40克隆/消费64B type-erased completion并启动112B请求job；7318B0分页page/page_size100，以AF3FA0的Authorization Bearer+registry30 String请求；response731C80→AF6900解析，7317E0 deep-copy到registryB8，再mandatory job+68 completion slot2与C8 listeners，释放job。NULL completion到9E6A08错误分支，不可用空std::function试填表。入口完整异步/异常/取消ABI未核验，没调用任何请求/refresh/init。四处追加IDA注释save/readback+diskhash见catalogue-publication-ida-{notes,checkpoint}.json，不能把新目录链当安装/激活证明。

新`probe_voice_inventory.py --session-presence`、strict `session-presence-helpers`及actual-helper privacy/refusal隔离回归后，`session-presence-live`只读GUI85336获得hasSessionCredential=false、phase0/gate0，无token内容/地址、cache/HTTP/manager/文件重扫。before==after/inactive、driver run0/unload1、restored=true/pending=false。`verify_voice_registry_source.py --catalogue-publication --live <run> --out <newcaptures>`独立重放为catalogue-publication-replay-final通过。presence不是validity；匿名服务器是否接收仍未知，不唯一归因旧空表。

最新closed native reference改为`inventory-source/session-presence-live/report.json`；postflight同目录session-presence-postflight.json确认sameowner PID78672／FILETIME134369063356404978／DLL2fed43…ea0b0、inactive/commits52，无probe，源/副本hash不变与10s存活。ownership仍timeaxis-final/deployment/report.json。没有产品重建/部署、无未完成remote/compiler调用。下一步核对目录load completion复制/释放/终态安全，以决定能否正常发起目录请求；不触碰授权cache、伪造记录或重测空manager。真实inventory/F0及其余总表项继续，goal active。

## 2026-10-19 此前接续：Project 历史／GUI 派发

`history-current/reuse-complete`经`verify_notification_chain.py --historical --artifact captures/revalidation-20261018/fx-sdk-v1/deployment-v1/installed-before.dll --dispatch-run captures/revalidation-20261019/automation-clear/live --out <new-captures>`复算通过。完整history/finish函数、签名/状态/observer和used ABI保持notification-chain-v1 compiled来源；原worker C边界/拒绝/空false及undo/redo/undo保持，原Note listener观察仍限原build/action。factory-arity-v1/build-v2整段生产派发、固定测试及提取/编译/执行方式保持，原完成/取消回归有效；dispatch-completion-v2退出0是旧bug复现，不是fixed通过。现产品clear原实际C GUI完成/worker及terminal释放亦复算；不新增任意宿主繁忙、paint、音频或业务成功保证。三条完整原函数/IDA bounds与保存读回见`history-current/ida-{bytes,notes,checkpoint}.json`。仅注释和证据复用工具变化，无新宿主操作/产品重建。

最新live/ownership仍沿用下批记录，不能把历史重放当成当前进程新观察；真实操作前重核PID/FILETIME和DLL。下一步回到installed/activated inventory与F0 DOUBLE/VOID共同缺口，查非空宿主注册来源和就绪条件；不重走空manager、license_type、catalogue flags或D7CA30路线。goal active。

## 2026-10-19 此前接续：Note 属性／组音阶字典消费者

`{attributes-current,scale-current}/consumers-complete`核对当前字典/owned-result headers与各自pending-native-build-v1/scale-coercions-native-build-v2；只有等价exact0/1 arity guard。完整sv_thunk.c仅intern从static变外部可见，其余代码保持；原闭包table、used布局/签名/aggregate保持。`verify_attribute_input_admission.py --current-build <retained-build> --out <new-captures-dir>`复用同owner核对；负向控制拒绝arity改变和相邻可达语句变化。`attributes-current/helpers`当前strict --write --scale构建和既有输入图清理测试通过。

独立重放`note-attributes-v1/current-{read,basic,clear,coercions,bounds}-replay-20261019`、`group-scale-setters-v1/current-replay-20261019`、`scale-coercions-v1/current-replay-20261019`的原始请求/响应/loaded bytes/文件/值/history及恢复，均通过。音阶setter官方非undo，Note undo/redo不回退音阶。`current-{pending,detached}-replay-20261019`保留原采集C factory/scalar owner范围，不把本批字典接线检查当作整条旧C链的新通过。没有public typed属性/音阶C API、generated setScale项或nested JSON输入保证。完整原函数/IDA bounds再核见`attributes-current/ida-{bytes,bounds}.json`；四处追加注释保存读回/磁盘hash见`ida-{notes,checkpoint}.json`。

本批无宿主调用/产品重建。最新live reference仍`automation-clear/live/report.json`，restored=true/pending=false、完整捕获模型/history0/0恢复；ownership仍`timeaxis-final/deployment/report.json`，PID78672／FILETIME134369063356404978／DLL2fed43…ea0b0。上次`automation-clear/postflight.json`为inactive/commits52、无probe、源/副本/DLL哈希保持与10s存活，不能冒充本批新观察；继续live前重核。下一步Project undo/redo与GUI派发消费者。真实installed/activated inventory与F0 DOUBLE/VOID继续阻塞于非空有效宿主参考；已排除license_type/catalogue flags/D7CA30/空表作为安装激活证明，不重走这些路线。goal active。

## 2026-10-19 此前接续：Voice／database 当前产品

`voice-c-v1/current-read-reuse-complete-20261019`复算四typed C getter文件/官方/worker/refusal-canary，reader/public布局/声明/used ABI保持；`project-singers-v1/current-reuse-v2-20261019`复用五个工程名字/42 effective Ref、容量/输出保持和exact membership，aggregation/wire owner保持。归档DLL和SDK按原hash核对。早期复算的mutable archive/proof键错误保留失败原件，非宿主失败。

当前共享setter owner不同于旧matrix，故本次`captures/revalidation-20261019/voice-current/live`实机：worker C Track full / extra Ref sparse voice与Track/Ref database donor binds，实际C spacing/UTF8拒绝、官方声学/C descriptor读回、history、caller descriptor覆盖、完整捕获模型和history0/0恢复。`replay-final`独立复算请求/输出、完整加载字节、模型/继承/历史/官方字典/句柄/恢复，并重编译sv_voice/sv_live/sv_cores/sv_ref_offsets四owner匹配SDK。public/private wrapper/validation/别名保持；旧完整14-write或equal/atomic/pending矩阵未自动升级。replay-v1误找Track wrapper在sv_live而异常，真实owner为sv_cores，工具原件保留；最终通过。

静态门禁和IDA追加保存读回见`voice-current/ida-{gate,notes,checkpoint}.json`；旁注与voice skill占位表错误已修正。产品DLL不变，最新reference改为`voice-current/live/report.json`，restored=true/pending=false；final native history0/0。ownership仍`timeaxis-final/deployment/report.json`，PID78672／FILETIME134369063356404978／DLL2fed43…ea0b0；`voice-current/postflight.json`确认inactive/commits51、无probe、源/副本/DLL哈希保持和同进程10s存活。继续live前重核。

下一步真正installed/activated来源与F0已完成参考；前次manager count0/缓存A8=2/AC=0只证明捕获时状态，不重复空registry探测，也不操作授权缓存。其余公开接口以总表继续。goal active。

## 2026-10-19 当前接续：模型导航签核

`parent-navigation-v1/current-reuse-complete-20261019`复用原Project→Track/Ref/target/mainGroup/Mixer/Axis实际C指针、文件/官方leaf、worker GUI/child RTTI、索引/NULL/错receiver拒绝和句柄释放。wrapper/helper/struct/public声明/used ABI/guard保持；仅排除追加Editor arm，对固定六种模型操作不可达，enum原序号保持；新负向控制保留相邻可达语句与receiver条件变化。固定arity与返回对象类也核对。新verifier初版把对象返回类误要求NULL的失败保留在`current-reuse-final-20261019`，v2按实际类修正通过，非产品失败。

`navigation-v1/current-reuse-final-20261019`复用Project/Track/Group数量及Track真实index，当前callback/enum/struct/consumer/所用ABI完全一致，provider int32(provider*,indexedParent*)两参不变。指针borrow与原调用者保活条件保持，未新增stale/并发删除/巨大工程/直接BODY ABI证明。IDA完整原字节再核、旁注保存读回见`navigation-v1/current-ida-{bytes,notes,checkpoint}-20261019.json`。只有诊断/旁注/文档，无新宿主业务/产品构建。

最新owned/reference仍TimeAxis部署和`ref-offsets/live/report.json`。`parent-navigation-v1/current-host-20261019.json`确认PID78672／FILETIME134369063356404978／DLL2fed43…ea0b0、inactive/commits42、无probe、源/副本hash保持及10s存活。继续live前重核。下一步Voice/database消费者有效证据复用；真实F0与installed/activated inventory仍开放，goal active。

## 2026-10-19 当前接续：Ref 时间／音高偏移

`captures/revalidation-20261019/ref-offsets/static`保存两个BODY/invoker及Ref index/prepare/dirty/commit完整字节，均匹配原始镜像；Track/Ref事务有别于Note。`live`为当前产品scalar RPC→公开C setter，非空extra Ref（track0/ref1，23音符）时间4294967297与pitch2.75→2，官方/C读回、undo-redo-undo通过；两个wire拒绝前置，直接C边界为离线，不混称。完整捕获模型保持其余内容，观察句柄释放，原生重开同一副本后history0/0/clean且模型恢复。`replay-final`独立复算原始调用、GUI、加载字节、模型/history及fixture hash，并重新编译wrapper和共享owner对象匹配当前SDK archive。无需重跑读取矩阵，不新增equal/reorder/detached/worker setter证明。

IDA分行追加4处证据，保存读回和磁盘hash见`ref-offsets/ida-{notes,checkpoint}.json`。只改诊断/旁注/文档，产品DLL不变。ownership仍`timeaxis-final/deployment/report.json`，PID78672／FILETIME134369063356404978／DLL2fed43…ea0b0；最新恢复参考为`ref-offsets/live/report.json`（status为passed_production_C_reference_offsets_and_history，restored=true，pending=false，ref-final原生结果history0/0）。`ref-offsets/postflight.json`已用此参考确认同一FILETIME、inactive、无probe、源/副本和DLL哈希保持及10s存活。继续live前仍须重核mutable状态。下一步Ref/Group生命周期历史证据适用性；真实F0与installed/activated inventory仍阻塞，goal active。

## 2026-10-19 当前接续：Playback 当前适用性签核

`playback-v1/current-control-reuse-final-v2-20261019`核对当前五public C wrapper、完整read/control/dependency/session函数、Playback/HostSetter/RAII布局、所用常量/签名及五条生成目录；fixed0读/play/pause和fixed1 seek保持。共用seek owner仅新增TimeAxis guard不可达、旧exact与inclusive1/1等价。旧`seek-live-final-sources-v1`的read helper迁至header/重命名并增加active concrete-sample span；paused前缀与其顺序保持，active依赖采用后续control编译来源/原实机head bracket。不是简单忽略整个helper差异。

原实机数据重算：`current-read-replay-v3-20261019`暂停三round/文件预期；`current-seek-replay-v2-20261019`真实C seek/精确caches及四sample position/拒绝/隐显式和cold/history保持及恢复；`current-head-replay-20261019`活动C head在native sample counter区间内；`current-control-reuse-final-v2-20261019`play创建/复用wrapper、pause/no-op及模型/seeded history保持；`current-observer-replay-20261019`document/display消费4.25/8.5/equal/reject并恢复。都是旧原始请求/输出/loaded bytes/ownership重放，不是新运行或每callback/painting/audio证明；范围loop0/pauseBehavior0/常规receiver生命周期。

read/seek/observer verifier新增--artifact，显式归档DLL必须在captures下并等于原owner安装hash，历史数据不再错误要求当前新版产品磁盘hash。旧默认检查失败和read首次漏传--stream-state的范围失败保留，均为离线验证器调用/时点问题，未重跑宿主。共用guard token裁剪从model verifier内部提取给seek复用；保留Playback条件，仅裁剪不可达TimeAxis，原负向门禁仍通过。共享invoker类型迁移复用Note签核。ABI旁注/总表、工具/守卫及IDA保存读回完成，见`playback-v1/current-ida-notes-v2-20261019.json`与`current-ida-checkpoint-v2-20261019.json`；v1新增单行后缀被IDA截去22字符，v2只将新后缀按160列分行，旧注释保持，全部内容已读回。

本批无宿主模型/控制写入和产品构建。ownership/reference仍TimeAxis部署PID78672／FILETIME134369063356404978／DLL2fed43…ea0b0，reference为`note-collection-setters-v1/scalar-live-v2-20261019/report.json`；`playback-v1/current-host-reuse-20261019.json`确认inactive/commits37、无probe、原文件hash和同进程存活。继续live前重核。

下一步Ref偏移写入：`rg --files --no-ignore captures`可找到原`sdk-offsets-live-76348-20261018T091344616957Z.json`（11轨样例，passed、RPC/history保留）及20956空项目版本，另有`captures/ref-offset-abi.json`指令线索；旧报告缺FILETIME/byte-exact fixture hash/编译来源/完整model-history恢复，尚不够当前签核。当前两个public wrapper在sv_access.c，经host_set_ref_offset→共用GUI owner；实际生产RPC为sv_set_group_ref_{time,pitch}_offset。可扩展已维护`tools/probe_sdk_product.py`（支持生产RPC与全C快照/安全恢复），补少量代表性实际C路径，勿执行旧Frida工具或只用旧suite名称认定通过。static BODY线索BAD450/BAD150见ref-offset-abi.json，须IDA独立核对完整函数/参数/事务后准入。F0真实数据与installed/activated inventory仍开放，完整goal active。

## 2026-10-19 上一批：模型标量与名称签核

`model-scalars-v1/current-reuse-final-20261019`复用Ref time/pitch、Mixer gain/pan、Track bounced/mute/solo七C读取的正常/GUI-worker/NULL/错类型结果与文件预期；bounced没有序列化预期，仅官方/C一致。当前读取函数、回调enum-union-struct、所用ABI和公开声明精确保持。`mixer-setters-v1/current-reuse-final-20261019`与`current-boolean-reuse-final-20261019`重算旧实际C changed/equal/拒绝/history/26FX保持及显式bool正反向；bounced不记录官方undo，以C恢复，不能套用四Mixer setter的history合同。

`name-setters-v1/current-reuse-final-20261019`与`current-shared-reuse-final-20261019`重算Track/main/library/shared Group Unicode/空/NULL/equal/长文本、caller释放后C/官方读回、history及全捕获模型恢复。wrapper/读取/FLS/session/HostSetter默认值不变；新Playback/TimeAxis guard对固定Track/Group/Mixer输入不可达，Mixer另排除Group span，剩余owner token精确相同。旧固定arity1与当前inclusive1/1等价，目录表和slot2保持。共享String/self机制沿用Note当前签核，不声称旧invoker typedef完全相同，也不重复宿主业务。

验证器复用`verify_model_scalars.py`的bounded consumer/owner比较，name/mixer输出记录其工具hash；model旧原始C结果与构建源码hash保持。新增负向测试证明可达修改/receiver条件变化会使门禁拒绝，只有无关guard内部修改能忽略。工具/public-core/总表检查通过；仅诊断/旁注/文档，产品行为/DLL未改。IDA对应完整字节及注释保存读回见`model-scalars-v1/current-ida-notes-20261019.json`和`current-ida-checkpoint-20261019.json`。未新增pending/stale/直接core/atomic/observer painting或音频保证。

ownership/reference不变：TimeAxis部署PID78672／FILETIME134369063356404978／DLL2fed43…ea0b0，reference仍`note-collection-setters-v1/scalar-live-v2-20261019/report.json`。本批没有宿主写入；`model-scalars-v1/current-host-20261019.json`确认inactive/commits37、无probe、源及副本hash保持和同进程10s存活。继续live前重核。下一步Ref偏移写入/Playback等未签核域，真实F0和installed/activated inventory阻塞仍开放，完整goal active。

## 2026-10-19 上一批：Note 标量与读取签核

`note-collection-setters-v1/scalar-live-v2-20261019`实际导出C裸小数pitch及组内Unicode lyrics、官方/C读回、隐式finish/显式保持、undo/redo/undo和非法pitch拒绝通过；内部重开未改字节副本后完整捕获模型及history0/0 clean。`scalar-replay-v2-20261019`独立重算原请求/输出/RPC/文件，18个完整native范围原始/loaded字节保持。源/副本原hash，所有remote已终态且probe卸载。

`note-{numeric,text}-setters-v1/current-reuse-final-v2-20261019`重算原实际C矩阵并核对冻结源码hash、当前wrapper、读取callback/enum/struct、常量/签名/FLS和目录→slot2。common owner新增其它域分支，对默认Note不可达；invoker改为typed指针签名、wrapper改常量intern调用，仅这两处明确归一后其余token相同。新shared owner/intern由当前C代表补齐，不冒充整owner未变。旧pending/notify/atomic引用证据保持原时点；没有新hooks，也不外推任意detached/stale/reorder/极值/渲染。七字段当前完整文件/C读取通过，旧读取细节重算见`note-read-boundary-v1/current-replay-20261019`、`note-time-v1/current-replay-v2-20261019`、`note-text-v1/current-replay-20261019`。

诊断复用原Notes helper/controller，新增set动作及scalar-setters模式；strict helper构建通过。首次helper把_in_group参数写反而编译失败；首次controller因旧证据无label在preflight退出、steps0/pendingfalse；修正后新目录运行通过，旧失败保留。首次text/time历史验证器的全局旧consumer/导出/macro门禁不适用，已改为限定消费者/原始历史范围；没有改变产品来满足旧全文件比较。工具语法、公共层guard和总表检查通过；产品行为/DLL保持。五个setter BODY追加注释保存读回，见scalar-ida-notes-20261019与scalar-ida-checkpoint-20261019。

ownership仍`captures/revalidation-20261019/timeaxis-final/deployment/report.json`，PID78672／FILETIME134369063356404978／DLL2fed43…ea0b0；最新reference为`captures/revalidation-20261018/note-collection-setters-v1/scalar-live-v2-20261019/report.json`。`scalar-host-after-20261019.json`：inactive/commits37，无probe，同进程及源/副本hash保持、10s存活；下一次live前重核。下一步模型标量/名称等域按相同适用性复用，只为实现差异补必要实机；真实F0/installed-activated inventory及其它未签核项仍开放，完整goal active。

## 2026-10-19 上一批：Track 泛化工厂与挂接签核

当前产品`object-creation-v1/current-product-live-20261019`通过：生产sv_add_track的GUI owner直接调用公开sv_track_create/sv_project_add_track；Unicode名称的新Track具有一条main Ref、零offset和空main group，C快照与官方getter一致；undo/redo/undo、原11轨全部捕获内容保持、内部reopen后model及history0/0 clean通过。name为数字的输入在C工厂前拒绝。`current-product-replay-final-20261019`独立核对源文件预期、原始请求/响应、实际C快照、全部完整loaded ABI字节、观察handle释放与恢复。该范围是生产RPC括号内C路径，不是新直接worker工厂或单原子owner跟踪。

main-ref不重复实机：`current-main-ref-reuse-20261019`重算原c-live-v4实际C正向/拒绝/恢复，核对旧编译源及DLL归属；当前factory/main-target/getter/session/helpers相同，attachment仅track_owner_remove改名created_owner_remove，该调用在main_ref分支跳过；owner aggregate/body在明确改名后保持。四条使用的closure地址与固定参数仍被当前inclusive目录准入。旧全矩阵的其它案例仍是历史材料，不能据此外推当前全工厂/拓扑/pending/stale/atomic覆盖。当前泛化Track创建/Project所有权转移由上段新产品验收补齐。

未改产品行为或重建部署。当前sv_track已由Note批次current-object-20261019与同一SDK archive逐字节核对，RPC owner与原已编译观察入口tokens一致；工具语法/public-core/总表及差异检查通过。当前执行controller从与执行时digest相同的源码留存，未来运行自动保存单一tool.py；不保存整套新产品源码。IDA四处追加注释保存读回，见current-ida-notes-20261019/current-ida-checkpoint-20261019。layout和总表区分当前生产C与历史main-ref范围。

ownership仍TimeAxis部署PID78672／FILETIME134369063356404978／DLL2fed43…ea0b0；最新reference为`captures/revalidation-20261018/object-creation-v1/current-product-live-20261019/report.json`，只读current-host-after-20261019：inactive/commits32，无probe，源/副本原hash、确切进程存活。继续live前重核。下一步按Note数值/文本与模型标量域复用当前消费者的旧有效读取/写入/history证据，只有实现差异才补实机。真实F0/installed-activated inventory及其余未签核项仍开放，完整goal active。

## 2026-10-19 上一批：当前产品 Note 工厂与集合 CRUD 验收

共用setter较旧Note批次已新增组跨度检查、mixer/playback/TimeAxis分支及范围arity准入；不能用旧整文件签核当前路径。本批复用原始完整ABI字节链，扩展现Note controller的representative模式，在TimeAxis已部署产品上实际调用C工厂、排序add、index0 remove、官方/C读回及undo/redo/undo；覆盖隐式finish、显式session保持、attached Note和index==count拒绝、detached discard。样例全部Note读取仍按独立文件比较；共用getNumNotes/getNote BODY/invoker/locked helper原字节重新核对。直接getter别名委托同一已验函数，不重复矩阵。

`note-collection-setters-v1/current-live-20261019`通过，`current-replay-complete-20261019`从原始请求、输出和官方RPC独立重算通过。首次代表运行恢复model且history cursor0，但仍留一条redo；没有将其宣称clean history。已用同owner的`current-cleanup-20261019`通过内部open字节一致副本，完整model及history0/0 clean通过独立重放，最终inactive，无pending。controller新增cleanup-only --reset-history，并让未来representative成功后在最终读前重开清history；不重跑已过业务来掩盖原状态。

`current-object-20261019`重编译sv_track和C++ shared owner，与实际SDK archive逐字节相同；access/cores沿用上一批root-reuse/current-object对应同archive。产品源码未改行为、DLL未重建部署。helper严格编译、工具语法/public-core/总表检查通过。构造与集合核心签名仍是静态加间接C证据，没有直接ctor/atomic lifetime追踪；旧空组/sole-child矩阵保留原时点，未新增任意pending/stale/equal-key证明。IDA三处追加注释保存读回，见current-ida-notes-20261019/current-ida-checkpoint-20261019。

ownership仍`captures/revalidation-20261019/timeaxis-final/deployment/report.json`，PID78672／FILETIME134369063356404978／DLL2fed43…ea0b0。最新reference改为`captures/revalidation-20261018/note-collection-setters-v1/current-cleanup-20261019/report.json`；最新只读状态current-host-after-20261019.json：inactive/commits28，无probe、源及副本hash保持、精确进程存活。继续live前重核。下一步核对Track工厂泛化后的创建/挂接分支；旧Track实机对应track-only owner，不直接外推当前泛化owner。F0真实数据和installed/activated inventory阻塞仍开放，完整goal active。

## 2026-10-19 上一批：Project/editor 七个读取签核

`root-reuse/reads-v5/report.json`复用原始root-reads-v1实际C GUI/worker结果与官方RPC、样例独立时长预期、NULL/wrong-type拒绝及ASCII/Unicode文件名保留：工程/编辑器/Playback根、当前Track/Ref、fileName、duration七个公开读取已限定通过。时长取42个Ref实际clip/last-note/audio结束，音频转换容差1blick；不把朴素最大note end当工程总时长。

验证器扩展现owner的--historical模式：核对旧冻结源码hash，当前相关函数tokens、回调struct/enum、常量/host签名、FLS owner、公开声明及七条闭包地址/0参目录；重核完整原始函数字节和表。root_read_main后来有cold wiring修复，不能直接复用旧版；本次采用session-foundation-v1后续编译源码与两次GUI环境重建事件，明确区分。未重放旧Frida探针，也未新增实机业务或复制整套源码。历史PID/IDB hash不要求等于当前值；当前宿主由独立只读观察`root-reuse/host-after.json`核实；`root-reuse/current-object/report.json`重编译当前sv_access/sv_cores并与实际SDK archive对象逐字节一致，产品DLL保持。

范围不包括宿主启动、多窗口、已删除model/view的生命周期、任意errored session或discard、选择setter及其它Project增删改。布局旁注/验收总表同步，七个读取无需再跑相同样例。F0真实DOUBLE/VOID与installed/activated inventory仍保持前一批阻塞；下一步进入Project/Track/Note正常CRUD和共用session/history边界的当前适用证据复用。ownership/reference仍TimeAxis部署/cause-live；没有模型修改或新部署，目标active。

## 2026-10-19 上一批：F0 前置失败与当前声库注册阻塞

`computed-pitch/cause-live/report.json`只读GUI采集：42个Ref缓存均存在，518个记录+A8=2、+AC=0；同一宿主数据库manager在已核WinAPI锁内读取count=0，前后header一致。完整捕获模型/history、源及副本hash保持，session inactive、remote pending=false，最新进程观察`cause-host-after.json`通过。它证明当前官方descriptor lookup不能解析样例声库；**不是安装数量0、激活失效结论，也不能唯一解释每次历史state2转移。** 真实DOUBLE/VOID数据仍未验收。

静态完整函数字节链：`scheduler-context-static`的ACD7A0要求每个record+A8==1，2进入terminal分支；AD18F0是656B构造器而非refresh接口。`prerequisite-job-static`的B37460以effective descriptor的7 owned Strings调用70AFD0，只有解析到相应backend才可能取得job+264 engine。`prerequisite-run-static`的B359F0在engine缺失且database name非空时置A8=2，其它错误也可置2；`prerequisite-copy-static`的B32BD0复制A8/AC。旧manager完整原始字节及当前loaded bytes核对：AB0C50遍历manager+10/+1C，count0使普通与fallback lookup都无结果。仅静态分析与持锁只读，没有调用计算/构造/descriptor setter或操作授权缓存。

新增诊断复用现inventory reader的header-only模式，跳过条目/registry/文件扫描。helper严格编译、实际采集及现有positive/malformed inventory隔离回归通过。layout只增未被产品使用的A8定义；`cause-product-equivalence.json`证明其余定义保持、当前C++ shared owner与实际SDK archive对象逐字节相同；产品DLL未重建部署。IDA追加注释保存并读回，见`cause-ida-notes.json`／`cause-ida-checkpoint.json`。当前ownership仍`timeaxis-final/deployment/report.json` PID78672／FILETIME134369063356404978，DLL2fed43…ea0b0，继续live前重新核实。

下一步转向公开Project/editor读取与共用session边界的有效证据复用；不重复空manager实验。真实installed/activated inventory和F0数据保留阻塞，目标active。

## 2026-10-19 上一批：计算音高未就绪已定位到缓存状态

TimeAxis里程碑已提交5808450。产品DLL和ownership保持PID78672／FILETIME134369063356404978／DLL2fed43…ea0b0，本轮未重建部署产品、未改模型。

`computed-pitch/readiness-static`核B33570/BC7670完整字节：document+28E0为track→Ref嵌套数组，main0/extra provider+1，borrowed缓存+20数组/+2C计数，每个记录+AC必须==1，否则官方提前返回[]。`readiness-live/report.json`passed_f0_readiness_observation／restored=true／pending=false：42Ref缓存均非空、518记录state均0；逐Ref数量与文件note实例独立比较相符。完整捕获tracks/history保持、session finish、文件hash与survival通过。它定位旧代表组NOT_READY的直接门禁；不说明state0的原因，不能归因安装/激活，也不代替真实DOUBLE/VOID数据验收。

`readiness-callers`四完整函数字节一致。728C90/7299D0仅为按cache+50排序的helpers；ACB010消费结果且匹配时置record+AC=1（还有空/disabled分支），ACBDB0根据任务上下文byte+38写状态并复制72B操作入队。调用签名／完整调度未核，不得直接当recompute调用；没有实机执行它们。下一问题是正常计算任务如何产生／为何现state0，沿这两个caller和实际调度前置条件查；不得raw置1、复演fatal或动授权缓存。

诊断复用现native exact-owner transport，新增--f0-readiness和GUI只读字段，偏移集中layout；无产品消费者。helper冻结源码编译／实机通过，新增字段之外原layout值保持。IDA四追加注释保存读回；最新只读状态`captures/revalidation-20261019/computed-pitch/readiness-host-after.json`，reference为readiness-live/report.json。真实installed/activated仍有旧空registry阻塞，不重跑同样空表；其它总表域继续适用证据复用。完整goal active。

## 2026-10-19 上一批：TimeAxis 最后标记保护

HEADbb61a65之后，静态`timeaxis-final/static`独立确认删除核心可删空，但官方getTempoMarkAt/getMeasureMarkAt的lookup返回NULL后被descriptor builder直接解引用；UI菜单禁删原点。C shared GUI owner新增sole-existing-key保护，session/history前返回NOT_READY；absent key仍成功no-op，无模型raw写或默认标记补造。generic bridge维持native语义，不提供安全删空保证。layout／公开合同和IDA追加注释、保存读回完成。

`reads-reuse`及`timeaxis-crud-v1/reuse-live-20261019`、`reuse-extension-20261019`复核冻结来源、当前相关函数tokens／布局与目录等价后，复用原读取、正常增删、重复键、原点重插和history。历史PID不当作当前身份，无关域变化不作误拒绝；shared owner新增边界另由当前实机验收。

SDK `sdk-v2.log`完整mock/native与adapter构建通过；首个`sdk.log`汇总stub最后标记成功预期已过时，修成双标记夹具，保留失败。`timeaxis-final/live/report.json`状态passed_timeaxis_final_mark_and_history、restored=true、pending=false；两域真实C隐式/显式最后键拒绝、absent成功、普通删除/history通过。新增tempo137.25/2822400000及meter measure3/7:8/blick8467200000与文件独立预期相符。内部重开后完整捕获tracks/TimeAxis及history0/0 clean恢复；源／副本原SHA577adfb…56098不变。

**当前可变状态须重核：** ownership `captures/revalidation-20261019/timeaxis-final/deployment/report.json`，自有PID78672／FILETIME134369063356404978，启动2026-10-19T17:58:55.6404970Z；DLL SHA2fed43cda2f821440e05a361033705161739bc2c4feed6ca2b424602765ea0b0。fixture为该deployment/fixture/Sample Project.svp。最新reference为本批live/report.json，最新只读观察host-after.json。旧FX PID71656已经精确停止替换，不能再用旧ownership操作新宿主。

下一步：真实计算F0的DOUBLE/VOID和真实installed/activated inventory仍未验收；从宿主实际计算／声库来源缩小缺口，禁止重放旧fatal、Frida、授权缓存或项目singer文件补丁。其它总表域继续按消费者复用适用证据；目标active。

## 2026-10-19 上一批：最后歌声轨删除合同定案

HEAD07ebac1之后，仅静态／旧证据复用与合同旁注，没有模型修改、产品重建部署或新删轨。`track-final-contract/static`完整函数／table字节核对确认官方轨道header菜单C7C100在目标vocal时只允许vocalCount>1，instrumental分支另论，mode/header-state还有额外门禁；C7C507把availability传10BAFC0并写144B item+84，C7A040 callback直接调用BEF3E0(history1)。没有补轨分支；不从此推断所有UI事件路径。

这与先前Lua单轨remove/finish的真实fatal边界一致。现有C `NOT_READY` guard是containment，保留其限制：不提供删至零歌声轨，不会因等待变得ready。没有为消除保护而raw改current slot、补假轨或重放旧fatal参考。原失败没有最终exit code／验证展开，仍不扩大归因。

原native完整文件投影、普通删除/history与single／mixed fatal-before-mutation拒绝由`track-removal-v1/boundary-reuse-20261019-v5`独立重放通过。九个当前删除消费者tokens等价；两条目录table及固定arity1/0等价，当前known inclusive owner已核；这不是新实机调用或所有factory通用证明。`current-object`重编译当前sv_track并经ar x对比当前SDK archive逐字节相同，后者是已部署FX产品来源。

验证器`verify_track_removal_native.py`修正helper source provenance：记录原始source路径时应核对build report冻结的实际执行副本，而非维护后的现文件。v1因旧设计失败；v2重放通过；v3新增arity owner检查错误假设变量名entry/argc而失败；v4改为实际e/count通过，v5在最终旁注后记录适用性。均保留原件。没有宿主故障或pending remote。

ownership仍为`fx-public/deployment/report.json` PID71656／FILETIME134369048436366803，DLL SHA ae98d982…e8bf6，源副本SHA577adfb…56098。本批`track-final-contract/host-before.json`确认身份、inactive／commits8、无probe和10秒存活，之后只有静态工作；继续live前重查mutable状态。IDA补注已保存读回，见本批checkpoint。

下一项：计算音高真实样本、installed/activated inventory仍缺可用host参考；总表其它接口按域核实已有证据并补缺。此项只将宿主限制及SDK保护合同定案，完整goal保持active。

## 2026-10-19 当前接续：完整公开 FX v2 写入闭环

本轮在HEAD456eea3基础上补`sv_mixer_set_fx_params_v2`，保留不兼容legacy ABI。完整getter结构直接回写，内部转换官方不对称schema，拒绝非法值并精确接受stored float32端点。复用现有host_set_values的GUI／pending／session／undo／finish，以及原诊断输入树和Identifier owner；完整树移至私有`sv_fx_input.h`供产品和诊断共用。目录由生成器补arity1，flat bridge／legacy显式拒绝，未开放任意嵌套JSON。

`fx-public/static`新BODY／slot2／table原始字节相符，旧完整native树／事务／边界证据按未变机制复用。`sdk-v3.log`全量SDK／mock／native回归和`adapter-v2.log`通过；`sdk.log`是错误cwd的编译前失败，`sdk-v2.log`是未开放内部intern符号的编译失败，原件保留。修正后仅部署最终构建。`flat-rejection/test.exe`对当前实际legacy回调补拒绝分支回归通过。

`fx-public/live/report.json`终态passed_exported_fx_v2_setter、restored=true、pending=false：真实C worker完整修改／stored端点／equal回写，官方与C getter、undo-redo-undo、显式保留／隐式finish、range／端点邻值／NaN／NULL／错类型及两条flat RPC拒绝通过。内部重开恢复全捕获模型和clean history，源和副本均未改。没有新增pending远程操作或宿主故障；可听DSP、任意stale／pending生命周期不在本批证明内。

当前ownership是`captures/revalidation-20261019/fx-public/deployment/report.json`：PID71656，FILETIME134369048436366803，启动2026-10-19T17:34:03.6366800Z，产品DLL `ae98d982cb7ec5ec1eca65ca0ff3776ad008feba88d79c8bceb440cba3ae8bf6`。副本位于该deployment/fixture/Sample Project.svp，源／副本SHA577adfb…56098。最新只读收尾为`fx-public/host-after.json`。旧PID51732已按exact ownership替换，不能再附着。继续前仍重新确认mutable状态。

收尾`source-equivalence-v2`确认当前sv_fx／sv_thunk对象与已部署来源SDK archive逐字节相同，晚加旁注未改变执行代码。首个`source-equivalence`失败来自Windows `ar p` stdout把二进制LF扩为CRLF（对象无法由objdump解析），不是产品不一致；改用`ar x`文件提取后通过，失败原件保留。

下一项唯一轨删除。真实音高数据和安装／激活inventory仍阻塞于可用宿主参考；旧空注册表／物理文件／工程绑定不是安装激活证明。本轮核对旧声库调查后切换可完成的FX合同，没有重跑同一空表或改授权缓存。总表其它待核项继续，不标全目标完成。

## 2026-10-19 当前接续：产品删除闭环，计算音高C未就绪边界通过

`captures/revalidation-20261019/automation-remove/product-live/report.json` 在新产品 PID64244 上完成C索引删除／undo-redo-undo、bridge及legacy双参半开区间删除和0/3参拒绝、接收者释放、finish通知、样例副本重开后完整模型/history恢复。相关旧clone矩阵复用，没有重跑。`product-host-after.json` 是该部署的终态记录；后续已被下面的新F0部署替换，不能再按PID64244附着。

当前产品为 `computed-pitch/deployment/report.json` 的自有 PID51732、creation FILETIME134369038407350656，源/副本SHA577adfb…56098。`sdk-v2.log`／`adapter-v2.log` 构建通过，包含完整native回归及新增采样C边界；初版`sdk.log`为core词法守卫将无符号整数距离算术误识为指针转换的失败记录，只改表达式，没有放宽guard。实际C实现复用GUI typed/membership检查、官方四参入口、borrowed ARRAY视图和outer owner cleanup；core无溢出计数与mock同步，失败保持输出。

`computed-pitch/live-v3/report.json` 终态restored=true、pending=false：文件模型基线、真实C NOT_READY、零容量、逆序、step0、NULL/ref错类型及完整模型/history保持通过。该组官方返回[]，**没有真实发声DOUBLE／无声VOID数据的通过证据**；离线映射和静态半音／工程坐标证明不能替代它。下一步只查宿主计算状态／真实有效声库来源，取得已完成计算的参考再补这一项，不重复已通过的C拒绝或Automation矩阵。

失败原件保持：`live`把旧clone gates和9个F0函数并入后超过诊断64范围上限，GUI前拒绝；`live-v2`新f0动作未接诊断allowlist，driver记录run terminal20／unload terminal1，未执行C采样。该旧控制器pending=true是标记错误，原始线程终态及随后的完整baseline证明无待完成操作；不是宿主崩溃，不需要重启。helper-v2补allowlist后实际用于live-v3；产品实现没有因此重建。最终身份／模块／文件／会话读回见 `computed-pitch/host-after.json`。IDA对BC7670/B38FD0/B390A0追加限定实机结论、保存并读回；layout旁注同步。唯一轨删除、FX合同、installed/activated inventory及总表其它未决项仍开放。

## 上一里程碑：Automation.remove 修正与代表性 clone CRUD

当前总表为 docs/SDK_ACCEPTANCE.md，由 tools/generate_sdk_acceptance.py 自动提取；没有把未核适用性的历史结果当作完成。IDA MCP 权威 IDB 对 BB7470..BB770F、slot2 B8B8E0、表141599058 字节核对一致，signed argc1..2；提取器支持观察到的双分支范围，生成器显式 --replace 修正 Automation.remove。共享 scalar C owner 从 exact 改为 known inclusive bounds，否则新的目录会错误拒绝 C 单点删除；bridge／legacy 的实际离线门禁1/2准入、0/3拒绝通过。layout 与 IDA 注释同步，save_database 成功并读回。

先确认原自有 PID64984／FILETIME134368819959163195 和 DLL／fixture 身份，再以完整文件投影核对旧失败后的基线。automation-clone-crud-v1/first-live-v2（空源）与 representative-live-v1（非空源）及各自独立 replay 通过；新增／覆盖／单点／半开区间／空逆序／清空、两代 owned clone 隔离、native释放、完整模型/history保持，末次 clean history0/0。旧first-live-v1失败未覆盖。host-after 为 captures/revalidation-20261019/automation-remove/host-after.json：inactive、commits220、无probe、源/副本哈希保持、同一身份10秒存活。

完整离线 native 回归、sdk/build_sdk.bat、adapter/build.bat 均 exit0；adapter 原始日志在 automation-remove/adapter.log。新 adapter 尚未部署；本轮 clone helper 链接的是修正目录，已加载产品仍为旧目录。后续部署须用原 factory-arity-v1/deployment-v1 的自有身份链，不能以新本地DLL哈希代替已加载哈希。接着限定核对 C 单点删除/history 和 bridge／legacy 参数门禁，再实现计算音高 C 路径。

计算音高下一条静态线索（未实现／未作为通过）：SV.getComputedPitchForGroup 表14159BFC0 slot2 B87600→BC7670；四参为 groupRef、int64 start、int64 step、int32 count，**第四参是数量，不是 end**。BODY 空/不可用计算状态返回空数组；可用返回 DOUBLE 或 VOID 元素。需复核 sampler B3A5C0/B38FD0/B390A0 的坐标／单位、已完成计算的独立预期和结果所有权，再复用 thunk owned-array 机制实现 sv_acoustics_sample_f0，不能把 note pitch 或空数组当作计算音高完成证明。

**2026-10-19 当前接续：Automation.clone普通及临时态通过。** 前一HEADae4f9c4。automation-clone-v1经IDA fresh registration/table/closure/BODY及copy/ownership静态77检查、56唯一loaded gates，确认arity0的owned Automation OBJECT合同，不是raw pointer clone。普通样例7条非空曲线84点加1条空主组曲线，独立2530检查：16operation/32个两代clone、336实际C clone点、704源/clone标量匹配file/精度oracle，provider0、typed raw/树头/root独立，逆序native cleanup返回0且SDK slot清零，sourceBefore/After相同。真实partial2/all4选择、两次原值相对shift、commit/undo/redo/undo的16phase，原有源状态独立4099检查，clone独立19250检查：20operation/40clone、124clone点/136source点/8960标量。clone只深复制base，selected/original/working为空；6个clone为空而source working4，1206项clone标量区别于source但符合base-only oracle。2commit/4undo/2redo及两次原生样例重载恢复完整已采集model/current/history/file投影，history0/0 clean，源/副本字节不变。first-live-v2为297独立检查，首轮误比较clone地址的失败保留并以289检查确认原生读取/释放和源状态；普通32加临时40共72clone，首轮及首例重试另有8个。layout旁注，无新运行时定义/签名、无公共C clone API或重复mapping。8IDA追加旧文后保存读回，IDB SHA96b354277d7ec334734d1a3f1a399d50a1dc9188fbbc3ad69f81012b7eb65428。helper-v2冻结15依赖编译并用于全部实机，默认legacy14依赖另编译通过。product-v1/compare54检查复用13产品消费者完整汇编/native/guard，源字节/layout tokens/全部产品哈希保持；本批无产品重建部署或新跑完整产品回归。inventory17源/523定义/182VA/71指针词法命中、owner外数字地址0/字节不符0，不等于全部ABI通过。最终PID64984/FILETIME134368819959163195 inactive/commits215（起始179，失败后181、首例重试后183、普通矩阵后199；bookkeeping不是undo action数），无probe/10s存活、source/copy/adapter保持。owner factory-arity-v1/deployment-v1/report.json，最新reference本批transient-live-v1/report.json。static-v1范围重复、helper-v1 Werror、生成器过宽替换、first-live-v1控制器地址比较、transient-replay-v1错误history断言均留存，修正后独立复算，不改写失败或重跑已完成实机。mode0/1、非空suffix/metadata、任意树/大点集、clone后增删改/附着、bridge.clone、无效self/arity/OOM、逐atomic/free/完整lifetime/observer/audio未覆盖。继续剩余读取与真实CRUD，完整goal active。详见docs/AUTOMATION_CLONE_REVALIDATION.md。

**2026-10-19 当前接续：move边界八场景通过。** 前一HEADab106e2。note-move-boundaries-v1重新捕获moveBFA7F0/callerBF71F0/pitchBEA770/saved-end766650/collection70EA10；static-replay-v2为25检查/64loaded gates，原始指令确认delta=max(request,-(min saved onset+Ref offset))，312B originals相对time/pitch写入且无pitch clamp；仅准入结果0..127。原样例track6/ref1零偏移12Note与track8/ref2 offset22546009892共享13Note/ref1别名，不改偏好/grid/Ref/fixture。helper-v1只读准入四native终态/21RPC/446检查、独立640；helper-v2加调用前placement1门禁，18依赖编译后用于修改。首例四终态/25RPC/603、独立1806后执行八场景完整矩阵。完整live18native终态/109RPC/2020检查、独立14328：64phase/16move/2698方法/776Note，2328official+2328实际C标量及880alias记录/2640C值匹配file/整数位移/区间oracle。35active clones隐藏20onset/12pitch/8duration差异；4origin clamp、2offset-sensitive times、4negative canonical/2visible local onset、7合法pitch0/127记录。左右floor只剩16/32blick仍保留44100000，共8canonical记录，允许残留重叠而非公共setter clamp。8commit/16undo/8redo每case一事务，邻居与所选一起恢复；8native样例重载后完整已采集model/current/history/文件投影恢复、history0/0 clean。layout旁注，无新运行时定义/签名；8IDA保留旧文追加并保存读回，IDB SHAfd63c520a70d3ffabfecd86ca6669e91a6f19cd1edf8c59347065fb256f15016。product-v1/compare54检查复用13消费者完整汇编/native/guard，源字节/layout tokens/全部产品哈希保持，本批无产品重建部署或新跑完整产品回归。PID64984/FILETIME134368819959163195 inactive/commits150→152→155→179（模型history已清）、无probe/10s存活、source/copy保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。inventory17源/523定义/182VA/71指针词法命中、owner外数字地址0/字节不符0不等于全ABI通过。static-v1复算器floor hex/指令形态错误、generator文案重复断言、过早admission-replay-v1读未终态报告三工具失败原件保留；后者未保存当时可变报告完整字节，不能声称失败输入可逐字重放，终态后离线v2通过且未重跑实机。invalid resulting pitch/disabled placement/方向反转/任意重叠拓扑重排/完整UI/逐free/observer/重绘/audio未覆盖；完整CRUD与ABI goal active，继续剩余读取及真实路径。详见docs/NOTE_MOVE_BOUNDARIES_REVALIDATION.md。

**2026-10-19 当前接续：flag1八场景通过。** 前一HEAD82119e8。note-prepare-clear-v1继续真实flag1 prepare/resize；IDA fresh prepareBFAE90/UI callerD08860/controllerBF7150，static20检查/64loaded gates确认先undo快照再清canonical duration0，之后312B originals复制。两组原样例（track6/ref1零偏移12Note，track8/ref2非对齐22546009892共享13Note及ref1别名），真实grid8/snap1，无Ref/grid/settings setter或文件补丁。只读admission四native终态/21RPC/444检查、独立640；首案例四终态/25RPC/601、独立1797后进八场景矩阵。完整live18终态/109RPC/2018检查，独立15424：64phase/2774方法/16resize/800Note，2400official+2400实际C标量，1216alias记录/3648C值匹配file/清零/整数snap oracle。10prepared canonical duration0、70originals记录0而38active typed clones/saved time仍文件正值；8onset/38duration差异符合getter读取快照。右resize由0开始，左保留清零后原始end即onset；18time区别offset0。8commit/16undo/8redo每case一事务，所选及邻居一起恢复；8native样例重载后完整已采集model/current/history/文件投影恢复、history0/0 clean。originals缓存只跟踪至重载前undo/redo/restored，未证明跨重载缓存寿命。layout旁注，无新运行时定义/签名；11IDA追加保存读回，v1一处缓存范围措辞过宽，v2仅修正本批后缀并保留原记录，最终IDB SHAda346c6d64b369530781cb348ce40cf08ab50b61d18d15b461c90b6efb032a3e。helper18冻结依赖重新编译并实机通过；product-v1/compare54检查复用13消费者完整汇编/native/guard，源字节/layout tokens/所有产品哈希保持，本批无产品重建部署或新跑完整产品回归。PID64984/FILETIME134368819959163195 inactive/commits121→123→126→150（模型history已清）、无probe/10s存活、source/copy保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。inventory-v2为17源/523定义/182VA/71指针词法命中、owner外数字地址0/字节不符0不等于全ABI通过。failure-only原生零像素resize清理分支未触发/未核验，所有正常case normalizedCleanup=false。UI caller仅静态right flag1，两left为直接core组合；公共零时值setter/完整UI新建/其它grid和settings/任意offset极值/逐free/observer/重绘/audio未覆盖。继续剩余分支与读取缺口，完整goal active。详见docs/NOTE_PREPARE_CLEAR_REVALIDATION.md。

**2026-10-19 当前接续：非零Ref resize与共享组通过。** 前一HEAD914d37d。note-resize-reference-v1直接使用原样例track8/ref2非对齐offset22546009892的13Note共享组与track0/ref2 offset26107200000首音符local0的23Note组；无Ref/grid setter、源/副本补丁或新fixture。IDA fresh getTimeOffset BODY BAE990/closureB8D3B0/table14159C378，static-replay-v1为15检查/64loaded gates。先admission-live-v1四native终态/21RPC/443检查，独立794：36Note/108official+108实际C值、49alias记录/147C值、3真实Ref偏移匹配文件且resize0/history clean。live-v1八场景18native终态/109RPC/1982检查，独立17650：64phase/16resize/3113方法/912Note，2736official+2736实际C标量、1640alias记录/4920C值匹配独立file/pixel/global snap oracle。36time区别强制offset0；先加offset全局吸附再减回，非对齐minimum左右为55009892/121390108而非一个local网格单位。工程起点0允许local负值，4canonical负记录/2commit-redo可见，快照前仍原值。12onset/24duration差异、34active typed clones与pending相符，8commit/16undo/8redo单事务恢复所选及邻居；每场景native样例重载后完整已采集model/current/history和文件投影恢复、history0/0 clean。layout旁注，无新运行时定义/签名；9IDA追加保存读回，IDB SHA9118cd667737bf0ec2334a74cbd194bd658e0f96ee1922b0d64f216b0dbc582f。helper冻结18依赖构建及实机通过；product-v1为54检查确认13产品源字节/layout tokens与上一里程碑一致，复用其完整汇编/native/guards，全部产品哈希保持，本轮无产品重建部署或新跑完整回归。PID64984/FILETIME134368819959163195 inactive/commits121（初始95，准入后97；模型history已清）无probe/10s存活，source/copy保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。首轮只读审计输出父目录缺失未产生v1 JSON，目录建立后host-before-v2通过，失败说明保留。inventory17源/523定义/182VA/71指针词法命中，owner外数字地址0/字节不符0不等于全ABI通过。flag1/其它grid与settings/任意offset极值/完整GUI/逐free/observer/重绘/audio未覆盖；完整goal active，继续剩余分支与读取缺口。详见docs/NOTE_RESIZE_REFERENCE_REVALIDATION.md。

**2026-10-19 当前接续：resize十场景通过。** 前一HEADa13a4b4。note-selection-resize-v1在已通过真实grid/snap读取上核验实际resize。edge-static-v1捕获snapshot-aware end槽3及32B time表，独立v2为17检查/64loaded gates；v1误manifest键、helper-write-v1 Werror排版失败均保留且未调用宿主，唯一修改helper为v2。首轮write-first-v1独立1555/v2加强1556检查通过后进入主矩阵；write-live-v1八场景17native终态/105RPC/1822检查，独立12195；左右adjacent-limit各3native终态/21RPC/423检查，独立各1557。十个不同场景合计80phase/20resize/3332官方方法/960Note记录，2880official+2880实际C标量匹配独立file/pixel/signed snap oracle。真实grid8/snap1、enabled overlapless、flag0/实际Ref(offset0)；左右邻居裁剪、空隙、所选最小时值、绝对起点0、邻居端点限制、单/双选分支均通过，第二delta基于originals而不累加。16onset/32duration canonical差异在commit前由snapshot隐藏，44active typed clones/8adjacent阶段与pending选择N+邻居1匹配，commit清零。10commit/20undo/10redo每场景单事务，邻居与所选一起恢复；每场景原生样例重开后完整已采集model/current/history及文件投影恢复、history0/0 clean。layout集中3新定义并旁注；13IDA注释最终v2保存读回，SHA b9b03ae724db7375ce44d53a4f0dea11fd5abc3b8166581a7de8c023e1da6f79。v1三新增注释截短失败留存，v2保留全部旧注释并分行/精简数据注释。13产品消费者旧新layout完整汇编一致，本批完整native regressions/guards通过，无产品重建部署。PID64984/FILETIME134368819959163195 inactive/commits95（初始62，含首轮session完成，模型history已清），无probe/10s存活，source/copy/全部product保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批write-right-limit-v1/report.json。inventory17源/523定义/182VA/71指针词法命中，owner外数字地址0/字节不符0不等于全ABI通过。flag1/其它grid与settings/非零Ref偏移/固定floor以下比较/完整UI/逐free/observer/重绘/audio未覆盖；私有UI clamp不等于公共C setter可静默clamp。下一项非零引用偏移等输入范围和剩余读取缺口，完整goal active。详见docs/NOTE_RESIZE_REVALIDATION.md。

**2026-10-19 当前接续：resize只读输入准入通过。** 前一HEAD73d2330。note-selection-resize-v1完成真实grid/两项Editor设置/snap只读准入；resize和adjacent修改仍STATIC ONLY。static-v1为13完整函数/2原始描述符，static-replay-v2为85检查；grid-static-v1另2构造函数/14RTTI范围，grid-static-replay-v1为48检查。read-live-v1/v2正常terminal/unload但status−5，v2定位探针误要求editor+B8为base vptr14158DD58；实际派生vptr1415A23C0，真实owner构造与RTTI偏移零基类独立确认，失败证据保留且无snap/resize调用。helper-read-v4下read-live-v3四native终态/23RPC/405检查，read-replay-v1独立213检查：实际scale1.3307823129251702e-7/division8/snap1/automatic8/minimum44100000；42snap结果与独立divmod算法一致，6负输入、18左/15右minimum调整、24结果区别输入。只查原始overlaplessPlacement/Resizing描述符均AL1，singleton指针一致；无设置写入，行为含义仍待真实模型印证。正常UI edge准备flag0，另一分支flag1先清canonical duration再复制originals，不能视为通用resize准备。完整model/current/history/file投影保持，history0/0 clean，session inactive/commits62不变。layout集中16新定义及5有效签名并旁注；15IDA追加保存读回，IDB SHA3d3756dd9937b65ab7fedf759eca8fe50032ee909fb300ba7924cce6587e101a。13产品消费者旧新layout完整汇编一致，本批完整native regressions/guards通过，无产品重建部署。PID64984/FILETIME134368819959163195无残留probe/10s存活，source/copy/全部product哈希保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批read-live-v3/report.json。inventory17源/520定义/181VA/71指针词法命中，owner外数字地址0/字节不符0不等于全ABI通过。disabled/FF01/其它zoom与division/odd quantum及resize差异duration/adjacent trim/undo-redo/完整UI/逐free/重绘/audio未覆盖。下一项真实Ref/grid+flag0左右resize及恢复，完整goal active。详见docs/NOTE_RESIZE_READS_REVALIDATION.md。

**2026-10-19 当前接续：Note选择暂存与差异读取通过。** 前一HEADe782884。note-selection-transient-v1静态39完整函数/11表、84检查/50immutable ranges；live-v1五native终态/33RPC/622控制器检查，replay-v2独立3088：原样例12Note组中source-defined单Note3/双Note3,11，16GUI phase/667方法调用/192Note记录，576official+576实际C值。2原生flag0 prepare/4move(+16/+1再+32/+2)/2commit/4undo/2redo，第二move相对原值不累加。6canonical onset/pitch与C/official snapshot可见值不同，commit才露新值，真实history0/0->1/1 dirty->1/0 clean->1/1->1/0；两Note一次undo一起恢复。9active typed clone/保存time记录、Note pending0/N/N/0、6official unfinishedtrue；child/track counters与adjacent指针始终0，Automation保持。独立originals数组312B stride与rawNote/clone分离，commit/undo及native样例重载后缓存count仍可1/2，不能据count推pending；pair selected实证保留上一场景1副本。helper1/2只构建未实机，v3移除cache必须空的过强guard再调用；静态v1误ADD/LEA及寄存器期望失败原件保留无错误ABI调用。replay-v1/v2均3088，v2允许合法初始inactive cache。两次native样例重开后完整model/current/history恢复，history0/0。layout集中新签名/5字段定义并旁注，39IDA追加保存读回，IDB SHA3b5f0ec943c2d616b7db45e06f07e86a0eb8ecc22f579358edcd628f1a0dbd41。13产品消费者旧新layout完整汇编一致，本批完整native regressions/guards通过，无产品构建部署。PID64984/FILETIME134368819959163195 inactive/commits62（初始56），无probe/10s存活，source/copy/全部product保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。inventory17源/504定义/173VA/66指针词法命中，owner外数字地址0/字节不符0不等于全ABI通过。flag1 resize/差异duration/负clamp/adjacent trim/完整GUI controller/逐free/observer/重绘/audio未覆盖，完整goal active。详见docs/NOTE_SELECTION_TRANSIENT_REVALIDATION.md。

**2026-10-19 当前接续：选择状态读取里程碑通过。** 前一HEAD236ea2a。selection-reads-v1静态35完整函数/13表、115检查/57immutable ranges；live-v2三native终态/21RPC/434控制器检查，replay-v2独立618检查：15GUI phase、89selection调用、30真实ARRAY getter，Note0/2/重复/取消/clear及point2/4→3/mixed通过。官方OBJECT raw=editor+C8/主表14159D2A8，Note wrapper/原生数组/实际C值与样例12Note文件一致，point ParamID8/空suffix键与原样例4点一致，weak Ref实际解析通过。unselectNote/clearNotes/clearAll为BOOL，表示是否提交编辑；本批false但选择实际改变。no-shift Automation stage使official unfinished=true，commit清pending并记录history1/1 dirty，实际undo1/0 clean；commit通知还清空点选择，不能假设保留。live-v1/replay-v1(618)保留为部分通过：旧points4/3标签实际2→2；helper-v3显式重选4后live-v2实际4→3。helper-v1 Werror缩进失败未调用宿主，原件保留。两轮共6native终态/42RPC、178selection调用；各自导航恢复、owner清理、session finish和native样例重开，完整model/current/history恢复，history0/0。layout相关ABI旁注及35IDA追加保存读回，IDB SHA93c9b793b0b1e8f585e8e5c47654903cee1c92acbd8661df0ecf4c6e81f9c1f7。13产品消费者+layout与236ea2a代码tokens一致，复用其汇编等价，本批完整native regressions/guards见checks-v1，无产品构建部署。PID64984/FILETIME134368819959163195 inactive/commits56（初始50），无probe/10s存活，source/copy/全部product保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v2/report.json。inventory17源/499定义/173VA/63指针词法命中，owner外数字地址0/字节不符0不等于全ABI通过。任意拒绝/Note与pitch pending/其它选择内容/缺失set分配/完整GUI controller/逐free/重绘/audio未覆盖；完整goal active。详见docs/SELECTION_READS_REVALIDATION.md。

**2026-10-19 当前接续：Automation差异临时态读取通过。** 前一HEAD00e912c。automation-transient-v1静态43检查/14完整函数/37immutable ranges，live-v1六native终态/39RPC/3584控制器检查，replay-v1独立4098检查。新native无hook诊断在GUI上对原样例4点mouthOpening做partial2/all4键、+16/+0.125及+32/+0.25两次shift；16phase四树完全匹配纯文件预期，第二次相对original不累加。1792标量IEEE值/48范围/16实际C点集及mode String owner通过。全选base0的3临时阶段getAllPoints/getPoints返回空，working4仍被标量优先读取，保留官方区别。2stage/4shift/2commit、实际4undo/2redo，history0/0->1/1 dirty->1/0 clean->1/1->1/0；两次native sample reload后完整model/current/history等于baseline、history0/0。key借用buffer/header逐字节保持，签名集中layout(stage curve*,borrowed16B header*;shift curve*,int64 RDX,float XMM2;commit curve*,returns ignored)。14IDA追加保存读回，IDB SHA 5158f9741e7965f1950508c794b4cbb05b7f63a6f639b84572e3aee7c6693233。13产品消费者旧新layout汇编一致，本批完整native regressions/guards通过，无产品部署。PID64984/FILETIME134368819959163195 inactive/commits50（初始44；session完成计数与模型history区分），无probe/10s存活，source/copy/全部product保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。非完整GUI controller/parent pending路径，碰撞/clamp/坏键/working vector/巨大值/逐free/observer/audio未测；下一项剩余消费者与读取矩阵，完整goal active。

**2026-10-19 当前接续：Automation实际mode0／1读取通过。** 前一HEAD0e90e15。automation-modes-v1静态30检查/28immutable ranges，live-v1十二native终态/912RPC/7552控制器检查，replay-v2独立10135检查。样例只有cubic，本批新建缩小linear/cosine读取fixture，保留43原音符/30点/原ref及voice，各测4/25/1/0点曲线；362查询、1448native/724bridge scalar与纯文件SS/SD oracle逐位一致含零符号，57cosine位置区别forcedlinear。原始pi字节为3.1415926535，非math.pi；float32 ratio后double cosine/weight再float32 lerp。实际field0/1及16native mode String/8bridge mode、40handle释放通过。v1独立10129有效初版保留，v2补每个加载composition独立文件投影/clean history。两测试文件只改组成范围和mode，Notes/points/ref/voice及项目metadata源字段独立验证不变；native project-open最后恢复原字节一致副本，完整model/current/history与baseline相同。PID64984/FILETIME134368819959163195 inactive/commits44（初始41；读取session完成增加3，模型history0/0、stamp不变）无probe/10s存活，source/copy/全部product保持；owner仍factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。5条IDA追加保存读回，IDB SHA 37ee6cd85448b7f8c8f099cc8030ba4f7f63cfc9680a8330d14b389ceeeb8fe7。产品仅旁注，13消费者+layout与0e90e15 tokens一致并复用原汇编与0e90e15完整native/guards通过日志，本批无新产品编译部署。无运行时mode setter/undo、mode1 vector、working/selected差异态、巨大值/逐free/observer/audio证明，下一项临时编辑读取与剩余消费者；完整goal active。

**2026-10-19 当前接续：Automation数组读取及所有权限定核验通过。** 前一HEADd9ebdde。automation-vectors-v1静态37检查/32immutable ranges，live-v1十native终态/191RPC/43980控制器检查，replay-v2独立64237检查。全8curve/84源点，empty/one/all/reverse/duplicates/513六批，192native vector/20648值及192官方Lua table/20648值逐位匹配纯文件oracle和留存scalar响应；96真实RTTI admission，借用INT64输入清理后字节保持，真正返回owner/storage分离并释放。32bridge ARRAY输入-32602归类wire限制，40handle释放。static-replay-v1误要求直接call[tag60]、helper-v1无效错误枚举编译失败原件保留，未误试宿主ABI。7条IDA追加保存读回，IDB SHA 8e7562a556ece541165a19fb3173fddac06bfa6e1dd10dc1b4373dc77b442ae0。完整native regressions/guards通过，13产品消费者+layout与d9ebdde代码tokens相同并复用其汇编证据，产品未重建部署。模型/history/source/copy/全部product保持；PID64984/FILETIME134368819959163195 inactive/commits41（8个owned Lua session完成回调从33递增；实际model history始终0/0、stamp不变）无probe/10s存活，owner仍factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。cosine/working/混合嵌套owner/逃逸/巨大值/逐free/observer/audio未覆盖，完整ABI目标active。

**2026-10-19 当前接续：Automation标量cubic/linear插值通过。** 前一HEAD2d5ff6c。automation-interpolation-v1/static-v4为9完整函数/3闭包表+首条56B定义DATA/11浮点常量；static-replay-v2为53检查/23immutable ranges。BE4CD0实际float32(Automation*,int64,int32 mode/R8D)，旧IDA2参__rust漏mode；ida-type-v1已改fastcall三参并按8/8/4、return4读回保存。get加载mode38/getLinear强制0，field2/file cubic；base50/count58、working80/count88采样0，空type0默认0。static-v2缺IDA Capstone，改DataRefsFrom后外部复算，原件保留；live-v1误把14191D7F0定义DATA的runtime String指针整段与dump比较，code_match=false、GUI/business未调用、status−5、terminal0/unload1，v2分mutable DATA和immutable代码常量。

helper-v2是当前automation诊断，含probe_automation_interpolation.h；v1成功构建，v2先验DOUBLE tag再解码。live-v2十native终态/1169RPC/9951控制器检查，replay-v1独立10656：8curve/84sourcepoints、501时间，1002native get+1002linear、501bridge get+501linear、16native mode String/8bridge mode、16C full snapshots（168输出点），逐位匹配纯文件SS/SD oracle，216位置区分非线性。40bridge owner释放，模型/history保持clean，无mutation/reopen。最新reference automation-interpolation-v1/live-v2/report.json，owner仍factory-arity-v1/deployment-v1/report.json；PID64984/FILETIME134368819959163195 inactive/commits33无probe/10s存活，source/copy/adapter/archive及全部product outputs保持。9注释及1类型修正MCP保存读回，IDB SHA eecdc43f8666271a0443f580eb968e62c109058f763008f47fade68ffdcb8a2a；13消费者旧新layout汇编一致，完整native regressions/guards通过，无产品构建部署。下一项get/getLinear vector ARRAY读取及所有权，cosine/working/任意numeric/巨大值/逐free/observer/audio未测，完整goal active。

**2026-10-19 当前接续：Automation闭区间读取通过。** 前一HEAD428f8c5。automation-ranges-v1/static-v1为6完整函数/3table；static-replay-v1误把结果cleanup call rdx计入参数转换，v2限定参数区域后25检查通过。getPoints BODY140BB8110/表14159B258/闭包140B8B620，arity2，tag+18 signed int64；end=max(begin,end)、begin不变，140BE48C0在base tree50/count58做inclusive lower/upper_bound，flag1仅静态支持后续selected merge。getAllPoints140BB7C80和INT64 converter140701470分别捕获；无新手写mapping。helper-v1两处misleading-indentation/Werror失败保留，helper-v2通过。复用automationWrite字段为读取容器，action始终read；adapter/tests/probe_automation_ranges.h持有真实native outer ARRAY至子项解码结束后一次释放，全部调用GUI且不raw写。live-v1十native终态/263RPC/2000控制器检查，replay-v1独立1732：全7不同非空曲线/84源点及1空main curve，每条13范围，208native/104bridge、8bridge full、16实际C完整点集（168输出点），端点/空隙/反向/负/零与文件精确一致，40bridge owner释放，全模型/history保持clean。host-after-v1 inactive/commits33，无probe/10s存活，未重载/重启。PID64984/FILETIME134368819959163195、ownership factory-arity-v1/deployment-v1/report.json不变；最新reference automation-ranges-v1/live-v1/report.json。source/copy/adapter/archive与build产物保持；产品仅注释变化，product-source-v1验证13消费者+layout与428f8c5 code tokens相同，复用其汇编等价证据；完整回归/guards见checks-v1。6条IDA追加保存读回，IDB SHA 86053eb746d61dd545d4507216e63b4836ef228e4bd53075e1c2b3efbfb03ac1。下一项Automation.get点间插值和剩余layout消费者；selected overlay/任意Var/巨大端点/逐free/observer/audio未测，完整goal active。

**2026-10-19 当前接续：Control差异临时态及history通过。** 前一HEAD a45a7c9。control-transient-v1/static-v1经IDA捕获Point140BEC420、Curve140BEBB80、UI caller140D25290及主表各13槽；完整receiver槽12/byte60、有效ignored-return(complete*,const float[6])集中layout。static-replay-v1误传str给Path-only sha、无host调用；v2为58检查。helper-v1为read/write/notes/setters/pending冻结构建，live-v1为10native终态/53RPC/684控制器检查，replay-v1为331独立检查/16getter记录：2prepare/4transform/2commit/4undo/2redo，原值+16/+1再+32/+2不累加，canonical/official与同一保存clone数值不同，Curve208相对点精确不变，实际history/action和全部捕获模型恢复。PID64984/FILETIME134368819959163195，ownership仍factory-arity-v1/deployment-v1/report.json；最新reference为control-transient-v1/live-v1/report.json。host-after-v1 inactive/commits33、无probe及10s存活，source/copy和产品保持。9条IDA追加保存读回，IDB SHA 733741fbdca08522e0eb316dc0861f5ea4903fe3670699c4501d93260d2efa07。13产品消费者旧新layout汇编一致；完整回归/guards见checks-v1，无产品部署。inventory-v1更新17源码/492定义/170VA/56指针命中，owner外2个为自有GUI callback typedef/函数参数，仅词法分类；下一批从剩余消费者证据矩阵继续。任意矩阵/full selection、多Control/nested/deferred非空/observer/audio仍未测，完整goal active。

**2026-10-19 当前接续：Control／Note pending读取和五setter拒绝通过。** 前一HEAD709a1b4。pending-edit-v1/static-v2为26完整函数/14table，static-replay-v3为73；Control prepare C0E180(group,index,uint8 flag1)，return ignored；commit C0DE30(group,index,target-1,uint8 record1)→int32 EAX newindex。集中layout新增签名/地址和deferred2B0/2B8/2BC，仅count0准入。Curve complete主表14159CF00、Nested次表14159CE40；static-v1错误clone候选140A0ACC4已静态排除（disproved-candidate.json），v2正确clone140BEB970；static-replay-v1错Note counter基址RBX、v2误把rsp+58当clone，v3修正，所有原件保留且无错误ABI host调用。

native-build-v1 features[read,write,notes,setters,pending]，reads-live-v1六终态/37RPC、reads-replay-v1为359：Control Point/Curve两个bracket 2C4=0/1/0、有独立typed clone/newID/provider0，Note两bracket 2C0=0/1/0、timeActive/clone真实存在；14份Control getter与文件及208点一致。2C9所有采样点0，静态只在commit区间置1，不是has-pending。准入后live-v1四终态/29RPC、replay-v1为270：2Note bracket/8Control getter记录/5官方Lua pcall InvocationError，准确methodName/中文unfinished消息，source继续，原始TSV/source/请求响应保留。所有空事务模型/history和SDK bookkeeping保持，commit一次后finish。当前SDK eval有效2参source入口已有独立证据，与Lua skill旧3参示例冲突，实际只复用SDK，不手建env。

两批native reopen clean恢复；owner仍factory-arity-v1/deployment-v1/report.json，PID64984/FILETIME134368819959163195；最新native参考pending-edit-v1/live-v1/report.json，host-after-v1.json inactive/commits28、无probe及10s存活。source/copy SHA577adfb2…、adapter SHA9f0448ed…和live archive保持，无产品构建部署；product-assembly-v1对13个现有产品消费者预包含旧新layout生成汇编逐字一致，完整native regressions/self-guard/guard通过。20条IDA保存读回，IDB SHAc965287ec44992eff9daec1d614df6a776340d94fd9f840e28c26104aec6448b。接续先核对mutable状态，差异Control临时值/多Control/nested/deferred非空仍未测；下一项合法差异临时值入口及全layout消费者剩余清单，observer/audio和完整goal继续active。

**2026-10-19 当前接续：PitchControl五setter、点集与排序历史通过。** 前一HEAD1349133。pitch-control-setters-v1/static-v1为16完整函数/7table，static-replay-v1为59检查；setter BODY(env-cell,Var*out,CallContext*)→out/arity1/VOID，pos int64+40、pitch double→float32+48，parent2C0 guard，C0E180/C0DE30是child2C4/2C9路径。setPoints先clear再逐pair验证，733020/tag60复制child，ARRAY cleanup旧refs1销毁；本批只借用outer视图，child pairs来自保留到调用结束的native getPoints owner，绝不对借用壳cleanup。

native-build-v1为features[pitch-controls-read,pitch-controls-write,pitch-controls-setters]，legacy-helper-build-v1旧模式也通过。reads-live-v1六终态/31RPC、reads-replay-v1为271；live-v1二十六终态/117RPC、replay-v1为731：Point track6/ref9/index0 pos21000000000→index4、pitch-3.125，Curve track9/ref1/index1 pos119000000000→index0、pitch137.123456789→float32；Curve source208点选[207,0,5,0]→3排序unique及[]→空，各undo/redo/undo（12undo/6redo）。每次从cursor0新写替换redo支，count1/cursor1,0,1,0与dirty对应，savedStamp保持。完整捕获其它字段/原生getPoints/raw tree一致；native reopen clean恢复count/cursor0。source/copy SHA577adfb2…、adapter SHA9f0448ed…及live archive均保持，无产品部署。owner仍factory-arity-v1/deployment-v1/report.json，PID64984/FILETIME134368819959163195；最新native参考为pitch-control-setters-v1/live-v1/report.json，host-after-v1.json为inactive/commits20，无probe、哈希保持/10秒存活。11条IDA保存读回，IDB SHAa93009c5b2476a6ee194bc0ee368a1ee94d1d9e6df5329633a36a65a77cd7d8b。首个audit证据目录缺失及未落盘response限制保留；其它本批live/static/replay无失败。下一项回到layout及消费者剩余清单，优先真实pending/拒绝路径；任意Var/owner、逐free、observer/audio和全ABI goal仍active。

**2026-10-19 当前接续：SV.create范围合同修复已完成。** 前一HEAD011a372。factory-arity-v1/baseline-v1精确冻结旧generator/三JSON/C，generated-v1为380检查；私有entry arity_min/max，SV.create1..2，其余exact/unknown保留。实际bridge/legacy、C factory和fixed getter/setter消费者均更新，generated C不手改。boundaries-v2通过，build-v2冻结463源码完整SDK/native/mock/guard/adapter终态0，public symbol surface129无缺失；原有DEF重复及警告保留。部署owner为factory-arity-v1/deployment-v1/report.json，新PID64984/FILETIME134368819959163195，adapter SHA9f0448ed38f018358718082300f1534b4c82bc432c1801744e962a8bd6da4bb0，byte-exact copy在其fixture/Sample Project.svp，source/copy SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。

live-v2/report.json是最新native参考：3终态、54RPC、742控制器检查，replay-v1为161独立检查；4个global Point/Curve factory argc1/2(false optional)、2bridge和2legacy安全拒绝、1实际导出C Note argc2/default/discard。native-build-v1为features[pitch-controls-read,notes]。live-v1唯一比较失败是C Note session_end后SDK root快照重建session，模型/history完全保持；v2按精确身份/请求/结果哈希与终态接续，未重跑已完成factory。finally finish后inactive/commits3，host-after-v1.json无probe且哈希保持/10秒存活。build-v1旧diagnostic unused编译失败、boundaries-v1误用null、live-v1失败都保留。IDA ida-v1保存读回1条，IDB SHA55ec3721762f5404254ba301184bdd75a48066a1f9d50e19217ff0175be6656b。后续先重新确认mutable身份；五个Point/Curve setter仍仅静态，下一项非空点集/排序及官方undo，legacy成功只offline、任意optional/pending/observer/audio未验证，完整goal active。

**2026-10-19 当前接续：音高控制工厂与增删历史已核验。** 前一HEAD194e203。pitch-control-mutations-v1/static-v1为28完整函数/11table，static-replay-v2为89检查；factory默认Point96B/Curve112B、pos/pitch0、flag4C0、id50、clone580、Nested+8/provider0，owning native Var释放。SV.create实际argc1..2，optional arg执行owning copy；不传borrowed合成OBJECT给可选arg。读数reads-live-v2三native终态，reads-replay-v3为266检查；native-build-v2正式helper（v1早期成功read），空Curve count0/dataNULL诊断修复且源208点保持。live-v1十四native终态/69RPC，replay-v1为402检查：2factory/2add/2remove/4undo/4redo，target track0/ref1 UUID56a3c470-ed6b-4797-aa5c-ae21aa352877，provider0->非零同object/id、释放wrapper后父读取、四transaction和history/dirty、native reopen clean恢复。setter五条仅静态；C0E180/C0DE30是Control child2C4/flag2C9 owner，不是Note bracket；只观察完成状态零，未证实真实pending。

同一自有PID64904/FILETIME134368799652264756/GUI50556，owner仍pitch-controls-v1/deployment-v1/report.json，最新native reference改为pitch-control-mutations-v1/live-v1/report.json。host-after-v1 inactive/commits14、无probe、哈希与10秒存活；source/copy SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098；adapter349fbaa1f0175e5744ad9b6d747f343529d83f2044de72c16d15aeedca509d12、live archive dd34e5dffe33ea7dd8193d756aaa6120160866fc3cf3194166ab198dafe4bce2未变，本轮没有产品部署。checks-v1完整native regressions/guard-self/guard均0。IDA b6ef92dde3d1，ida-v2追加17条保存17/17读回，IDB SHAcba06e57130c6fbea2b2d1b78898bc05716a1211018c2501f8d6bcd21a68f664。ida-v1首个新注释单行1158被截1024，已记录原始actual并精确恢复旧注，其余16未改，最终800分行解决；static-v1错误寄存器、reads-replay-v1精度/v2 type遮蔽等工具失败原件保留，没有重跑已完成写矩阵。

明确下一项：arity-gap-v1安全RPC确认SV.create("PitchControlPoint")在bridge exact-only gate返回-32002 wants2/got1，active/commits不变；这是目录/桥接合同错误，原生argc1已通过，尚未修正。先实现并验证可变参数桥接准入，再验证Point/Curve position/pitch及setPoints非空输入、排序重排、边界与官方undo。不要再重复factory默认/相同增删来替代该进展。完整goal active，细节docs/PITCH_CONTROL_REVALIDATION.md。

**2026-10-19 当前接续：音高控制读取和桥接类型修正通过。** HEAD前一4b9511f。样例17个控制对象（16point+1curve），曲线208点。pitch-controls-v1/static-v2捕获15完整函数/3类注册，static-replay-v2为57检查；legacy-live-v2两native终态/508RPC，1335回放确认70组读取/38返回及两次curve错误标签。fixed-live-v2两native终态/508RPC，1329回放具体类型与bare位置/音高正确；full getPoints原生4次getter/cleanup每轮全208点匹配float32文件，bridge仍按512元素/2048B合同-32006。catalogue-v1重生成仅一个family marker，bridge用owned结果解包后RTTI选择，unit替身覆盖无效/矛盾类；完整build-v1全部终态0。失败static-v1/legacy-live-v1/legacy-replay-v1/fixed-live-v1保留，详见docs/PITCH_CONTROL_REVALIDATION.md。

已部署新自有PID64904/FILETIME134368799652264756，GUI以fixed-live-v2实际记录为准；owner pitch-controls-v1/deployment-v1/report.json，最新native reference pitch-controls-v1/fixed-live-v2/report.json。源与副本SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098；adapter349fbaa1f0175e5744ad9b6d747f343529d83f2044de72c16d15aeedca509d12；live archive dd34e5dffe33ea7dd8193d756aaa6120160866fc3cf3194166ab198dafe4bce2。host-after-v1同一实例inactive/commits1、无probe、哈希和10秒存活。IDA b6ef92dde3d1的7条追加保存7/7读回，IDB SHA555bc4a0f3237063dfe209ad4a12870605d7cdb6e9740f915a974b55af6b125c。公共129导出齐全仅符号清单；layout17源/480定义/166VA，144入口22数据，53Fn词法命中，无地址中部/字节错误。下一项沿已可靠控制对象读取，先查factory/add/remove/setter有效ABI与所有权/事务，再进入增删改；不再把scale的任意细分case当作全量ABI推进。完整goal保持active。

**2026-10-19 当前接续：音阶field类型转换通过。** 前一HEAD c99b40e规范pair矩阵。本轮scale-coercions-v1/static-v1捕获13函数/8tag112B前缀，72检查确认String槽及source宽度；SvHostVarStringFn仍共用out/value-slot，VOID/ARRAY忽略后参。metadata0A为opaque byte，8tag均0不是String身份。新增固定scale_coercion_input.h，复用AttributeInput和统一scale_apply_built，预转换必须保持图，每个seed/case有order。实际helper native-build-v2；v1成功但未用于实机，v2补order和输入保持门槛。

reads-live-v1四终态步骤/643检查：36有效图、72直接转换、4owned getter，无setter且全快照保持。live-v1四终态步骤/1938检查：库组和主引用目标组各22typed+10文本case，各自先写不同的Dorian/F#，共130setter/134getter/128写前转换。INT64±4294967297输出完整；BOOL1/0、VOID空、OBJECT Object0x低32hex、ARRAY[Array]，所有nonString落未知/空文本后枚举0，String锚正确。OBJECT实际pointee低于4GiB，高位截断仅静态证据。类型mixed case有效，空格/CJK和root小写/flat/Unicode sharp/空格形式回落0。所有自有refs释放/输入poison、事务/Note/完整快照保持，native reopen恢复源样例，源副本产品不变，无公共writer或catalogue推广。

唯一错误ida-tool-failure-v1为sha收到str而非Path，写注释前失败；原代码/trace保留，annotation目录当时不存在，无宿主业务调用。修正后ida-v1的13条追加保存13/13读回，IDB SHA43e3b030dc95d6f93ac31721bd829070ba7dd7be959423c85d86aca2eaf29e9c。最新reference scale-coercions-v1/live-v1/report.json；host-after-v1为同一PID66412/FILETIME134368673029754368/GUI86872，inactive/commits96，无probe、哈希及10秒存活。完整native regressions/旧NOTES构建/RE-free自测guard全部终态通过，checks-v1原始日志，冻结checkpoint-v1。独立fixture投影复用原verifier函数，旧raw读/写340/3180在previous-*-replay-v2通过，文案和label明确transaction不伪报action数量，无旧写矩阵重跑。

下一步回全量sv_layout/消费者与公共ABI/导出清单，优先找仍无证据或错误的实际读取/调用路径。保留本批未测的任意语法/alias/nonfinite/OOM/异常/refcount/observer/audio边界；完整原始读取→增→删→改目标active。继续前重验可变宿主身份；用户要求按里程碑提交，其它历史dirty改动仍不可混入。

**2026-10-19 当前接续：音阶setter实机矩阵通过。** 前一HEAD266c24f完成属性pending。本轮group-scale-setters-v1/static-v1捕获8完整函数/2表，68检查补核；SV_VA_GROUP_SET_SCALE_TABLE是诊断24B closure表而非入口，slot2=B8CB70→closure+8→BB1460。原语复用AttributeInput的own String/Identifier；build --write --scale，实际使用native-build-v2，v1成功但未用于实机。reads-live-v1三步骤完成库组，随后主动扩展主组为reads-live-v2四步骤，reads-replay-v1的340检查确认10图/12String转换、4owned getter及fixture/完整快照保持。

live-v1在PID66412/FILETIME134368673029754368/GUI86872完成12load/run/unload终态步骤，replay-v1独立3180检查。库组及内嵌主组各180规范pair；共379arity1/VOID setter、394owned getter，refs释放/poison后值正确。缺key跳过所有写；固定not-a-scale→type0、not-a-root→root0、empty→Major/C。真实Note pending1/clone/flag允许HarmonicMinor/A，commit清Note状态后scale保持，再official restore。C Note pitch seed59→60的undo/redo/undo仅动Note，Dorian/F#保持；history.count/cursor是事务而非逐action计数，旧label action不能据此扩大覆盖。最终native sample reopen恢复完整模型/Note attrs和clean事务，源副本产品保持。

最新reference为group-scale-setters-v1/live-v1/report.json；host-after-v1.json确认同一精确owner inactive/commits91、无probe、哈希及10秒存活。IDA4条追加保存4/4读回，IDB SHA c4fbefab086fcb66674ca092f4b36265606a918d30b72517b1ac88b729b4b8f6。完整native regressions、旧NOTES构建、RE-free自测/guard终态通过，原始日志checks-v1，冻结checkpoint-v1。未新增public C scale writer或维护目录setter，无产品部署重启；后续仍先重验身份。其它tag/coercion、alias／异常／OOM／stale、逐observer/audio及其余ABI/CRUD继续active。

**2026-10-19 当前接续：真实pending属性核验通过。** 前一HEAD fb49538为detached属性。当前pending-static-v1七完整函数经50字节检查，SvHostNoteUndoPrepareFn/CommitFn集中layout。pending-native-build-v1实际使用，11模式124失败清理通过。pending-reads-live-v1三终态步骤/reads-replay-v1的245检查先证明真实Group+2C0和Note flag/owned clone0/1/0期间C/raw/owned getter与fixture相同，+2C4保持0；空commit没有留下真实history/dirty，nextTransaction保持1。

pending-live-v1因控制器错误预期Lua空表也应unfinished-edit失败，原始三错误、GUI状态和清理终态全部保留，模型/history无变化、没有pending远程请求。Lua空表{}不是已证明的native空DynamicObject，其InvocationError/setAttributes消息为无效的输入类型；sparse和phoneme-array有效对象消息为目标音符组有未完成的编辑操作。修正逐case预期后pending-live-v2三终态步骤/276独立检查完成，2pending拒绝+1先行类型拒绝、1 C pitch NOT_READY、4native getter、counter/flag/clone关闭和native clean reopen恢复。两次括号canonical与clone属性始终相同，未覆盖二者属性不同的临时态。

精确自有PID66412/FILETIME134368673029754368/GUI86872不变；最新host-after-pending-v1.json为inactive/commits79、无probe、源副本SHA577adfb…、产品DLL4f7c1a…保持及10秒存活，最新已完成reference是pending-live-v2/report.json。无新部署或重启。ida-pending-v1四条追加注释经MCP保存读回，IDB SHA425299b0271ab72ae625e4bb9995b7a3b8fc9696c3b5d5d3fd7c0c1880567c2e。完整native regressions/旧notes构建/RE-free检查通过；提交冻结依pending-checkpoint-v1和commit-pending-v1。后续先重验身份与pending状态；不同属性的临时态、其它读取缺口及完整CRUD目标继续active，不调用旧Frida/raw写或模拟输入。

**2026-10-19 当前接续：Detached属性／转交历史通过。** HEAD此前9bd9608完成字段转换。本轮detached-static-v1捕获12函数/3数据，54检查确认ctor默认、getter canonical、无parent跳过prepare/commit但notify释放missing-root描述符。detached-native-build-v3实际使用；v1未用于实机，v2编译被缩进Werror挡住，reads-live-v1门禁失败且0native步骤/无pending。detached-reads-live-v2三终态步骤的factory默认值经reads-replay-v3独立228检查，先证明C/raw/official getter与原始构造一致再进入写入。

detached-live-v1在同一精确自有PID66412/FILETIME134368673029754368完成10个load/run/unload终态步骤；detached-replay-v2的679检查验证2factory/2full属性setter/6native getter/1实际C add/3 C undo-redo-undo。配置pitch64/onset0/duration705600000/lyrics detached-ABI/phones a，detached属性和own refs释放/poison后读数正确，provider0及记录的project/history/dirty保持。附着样例track0/ref0空main group，provider非零；undo移除、redo按Group index0重新取得Note保持全部full属性、undo再移除，native reopen恢复源基线/clean history，未跨undo复用旧指针。

两个复算器误判已保留：reads-replay-v1要求sessionActive不变，实际SDK end清env后快照冷root读取重建session，控制器随后finish；detached-replay-v1把SDK commits视作finish数，实际5scalar newUndoRecord边界+finish=6，附加add=7，真实action只有add的1条。修正后只离线重放同一原件。layout旁注和7条IDA已保存7/7读回，最新IDB SHAb8ba4c666c7650618b05d454f6d5b0a23bc1dceb9d2f8a8abcf7008b086b0ee3。host-after-detached-v1确认原deployment归属、inactive/commits75、无probe、源/副本/DLL保持及10秒存活；恢复后仍须重查可变状态。离线/最终冻结依detached-checks-v1/detached-checkpoint-v1实际report，无产品构建部署重启，无未知native终态。下一项调查合法宿主入口的真实pending/临时态、进入/退出与读取协议，再做setter拒绝；其余ABI/完整CRUD及goal继续active。

**2026-10-19 当前接续：固定字段转换／phoneme过滤通过。** HEAD此前22832b8完成真实根输入拒绝。本轮coercions-static-v2捕获14函数/8数据，static-replay-v3的75检查确认转换签名、String分配trampoline与singleton和过滤分支。新增typed-coercions/nonarray-phonemes/mixed-phonemes/filtered-phonemes，最多5owned String，11模式/124 acquisition失败清理。coercions-native-build-v1冻结helper，admission-live-v1六终态步骤经376独立检查，17numeric/3bool/2String/3array准入且输入/model/history/session保持。

coercions-live-v1在同一精确自有PID66412/FILETIME134368673029754368完成17终态步骤、5setter/10 C history/16official getter，coercions-replay-v1独立958检查。固定NUMBER/BOOL/STRING/VOID输入转换top8为[-7,1,-.625,0,9,0,2.75,.5]，String yes→muted1，NUMBER0→even0，NUMBER42→language42，VOID→空phoneset；两phoneme转换并按已有clamp。nonarray BOOL phonemes保留2和完整history；mixed NUMBER+object产1条[NaN,NaN,NaN,1,word4=0]，NUMBER+VOID数组清2→0；undo/redo/undo、seed undo和native clean reopen恢复基线。释放input refs/poison后String有效，其它捕获业务字段保持。无未知native终态；唯一新失败是静态工具将9E5C38 trampoline误当直接9E5710，原件保留并捕获jmp纠正。

新版common verifier离线复算旧basic/clear/bounds/rejections原件868/526/507/281检查。layout旁注和10条IDA保存10/10读回，最新IDB SHAd828d48c2c4c0f8148c3cb9101e9ee281687cff696113db911d83835f09a7e7b。host-after-coercions-v1确认原group-scale-v1/deployment-v1归属、inactive/commits51、无probe、源/副本/DLL保持及10秒存活；下次恢复仍须重查。离线/最终冻结依coercions-checks-v1/coercions-checkpoint-v1实际report，无产品构建部署重启。下一项先核验合法factory拥有的detached Note属性，再继续真实parent/pending/临时读取、其它ABI和完整CRUD，goal active。

**2026-10-19 当前接续：属性arity／根类型拒绝通过。** HEAD此前9ac77ea完成有限越界/qNaN。本批rejections-static-v3/replay-v4的39原字节检查确认guard早于prepare、Lua env1415974A0 slot7=B84D30与observer14159C420不同、原始ThrowInfo/catchable/type descriptor .PEAUlua_longjmp@@链。不要直接从MinGW调用无效输入的closure；采用已验证两参数sv_session_eval和官方Lua pcall。rejections-native-build-v1冻结helper，rejections-live-v2四个load/run/unload终态步骤完成capability、七个真实拒绝及final native reopen，281独立检查。arity0/2、nil/false/true/42/String均InvocationError/setAttributes，精确中文错误及七次之后继续标记保留。整批前后raw attrs/完整captured model/current/history相同，无新增undo；不是逐条错误后的独立模型快照。

rejections-live-v1保留failed/restored=false：七条错误均已捕获且模型不变，控制器随后英文文案断言失败；独立46检查确认，无pending/cleanup failure。另保留static-replay-v1的间接调用预期错误及static-v2/replay-v3的截断类型字符串；后续修正通过。新版common verifier对旧basic/clear/bounds原件868/526/507检查通过。layout旁注和2条IDA保存2/2读回，最新IDB SHA594452d64b24990ec8906d51943432bb1ae2b400c5a50dc6493e1e330e2921ac。host-after-rejections-v1确认精确自有PID66412/FILETIME134368673029754368、group-scale-v1/deployment-v1归属保持、inactive/commits40、无probe、源/副本/DLL保持及10秒存活；下次仍须重查可变状态。离线/最终冻结依rejections-checks-v1/rejections-checkpoint-v1实际终态。无产品构建部署重启；下一项固定字段转换、非array phonemes/非object元素的准入及官方setter/undo恢复，随后其余ABI/临时态/CRUD，goal active。

**2026-10-19 当前接续：属性有限越界／quiet NaN实机通过。** 本轮先提交dadbe29非空数组clear闭环（3setter/4 history/8getter，独立525检查）。随后bounds-static-v1捕获2函数/3纯算术片段/3常量，bounds-static-replay-v1的50检查执行自身进程30真实字节算术例。新增finite-bounds/quiet-nan固定输入，7模式/94 acquisition失败清理；bounds-admission-live-v1的4终态步骤经248独立检查，GUI记录invalid exception mask开启但不改变宿主FP模式。

bounds-native-build-v2增加attribute_result_bits.h，在输入释放/poison后捕获官方owned getter的字典/数组/type/double bits并清理；输入/准入/thunk三源码与已准入build-v1同哈希。bounds-live-v1同一精确自有PID66412／FILETIME134368673029754368完成8终态步骤、2setter/4实际C history/7桥接getter另2native getter位记录，bounds-replay-v1独立507检查。top8固定finite值[-2.25,2.5,-3.75,3.5,-4.25,4.5,-5.75,5.5]原样，leftOffset±2.5原样，position/activity -2/+2→0/1、strength→-1/1；再canonical qNaN重置8override+两条4float为7fc00000，undo/redo及native clean reopen通过。getter前3 phoneme NaN字段省略但strength始终输出，native bits7ff8000000000000；setter后/redo后两次bridge -32603/result encoding failed明确是JSON线限制，原始错误和native证据保留，无合同改写。

host-after-bounds-v1 inactive/commits35、无probe、源/副本/DLL哈希及10秒存活；5条IDA注释保存5/5读回，最新IDB SHA23b82b4bec11b297f7e8883ec98f2a1a2ed73a6900b74ee56b491836acc02a2c。旧raw输入/basic/clear经新版工具311/868/526检查。离线regression/旧notes构建/guard依bounds-checks-v1，最终冻结bounds-checkpoint-v1以实际终态为准。无未知native终态、无产品部署，详情docs/NOTE_ATTRIBUTES_REVALIDATION.md。下一项先静态复核固定invalid tag/错误/转换路径，再安全实机验证；sNaN/其它payload/live infinity/rounding/subnormal、detached/pending/临时态/其余ABI及完整CRUD继续，goal active。

**2026-10-19 当前接续：非空phoneme清空及undo通过。** 上轮4993702已提交普通属性setter，fe0b159已提交输入准入。本轮clear-live-v1沿用write-native-build-v2（绝对helper路径），9个load/run/unload终态步骤，3setter/4 C history/8official getter；clear-replay-v1独立525检查确认full seed2条、缺省数组保留/完整历史不变、显式空数组2→0、undo恢复2/redo清0/undo恢复2、seed undo回文件基线，最后native reopen恢复clean history。其它属性和完整捕获业务模型保持；无未知native终态。新版verifier离线重放旧write-live-v2原件867检查，C有效token与冻结helper一致，无产品/诊断重建部署，沿用旧native regressions和notes feature构建/guard。

精确自有PID66412／FILETIME134368673029754368、group-scale-v1/deployment-v1归属保持；host-after-clear-v1 inactive/commits30、无probe、源/副本/DLL哈希及10秒存活通过。2条IDA注释追加保存读回依ida-clear-v1/checkpoint.json，最新IDB哈希依该文件；最终冻结clear-checkpoint-v1以实际report为准。layout已补限定旁注，详情docs/NOTE_ATTRIBUTES_REVALIDATION.md。下一项先从IDA指令细化finite clamp/NaN预期，再新增固定数值输入并做独立准入/官方setter/undo。无效tag/转换、detached/pending/临时态/完整CRUD及其它ABI仍待复核，完整goal active。

**2026-10-19 当前接续：官方Note属性setter限定实机通过。** fe0b159已提交固定输入准入。本轮新增layout的72B属性/20Bphoneme诊断类型及可选ATTRIBUTE_WRITE helper（write-native-build-v2）；raw/official/file基线write-reads-live-v2/replay-v1独立93检查。write-live-v2完成16个load/run/unload终态步骤：5setter（sparse/full/empty-object/已空array/explicit sparse）、9实际C undo/redo、15official getter，write-replay-v1独立866检查。无变化输入不新增undo；三次变化均undo/redo/undo恢复，refs释放/poison后字段仍正确，session retention/finish与dirty/history匹配。最终native reopen恢复原生属性/完整捕获业务模型及clean history；Group地址只作为身份保留，跨重载业务比较去model/typed两字段。

精确自有PID66412／FILETIME134368673029754368和group-scale-v1/deployment-v1归属不变；host-after-write-v1 inactive/commits23、无probe、源/副本/DLL哈希保持及10秒存活。2条IDA注释保存2/2读回，IDB SHA2f473810d1d5959febb43ea94cdc9b48480a42c458812ae1fa04192426f191f3。首次empty-object历史预期和重载指针比较错误保留write-live-v1，独立write-failure-replay-v1的42检查确认已恢复；不能改写failed原件。离线回归/旧notes feature构建与guard依write-checks-v1实际终态，最终冻结write-checkpoint-v1。详情docs/NOTE_ATTRIBUTES_REVALIDATION.md及write-tool-failures.md。无未知终态native操作，产品未重建部署，无公共typed属性API。下一项优先非空phoneme→空及undo/redo，再finite clamp/顶层数值/NaN/转换、detached/pending/临时态与完整CRUD；不要把本批已空→空称为清空非空通过。完整goal active。

**2026-10-19 当前接续：固定Note属性输入实机准入。** 上轮6050eec静态setter之后，本轮input-static-v2/64独立检查补齐ARRAY专用vtable1415C6048、TD1418C2258、slot40(value-slot*)→header及selected DOUBLE/BOOL/STRING签名。新增固定3字典/2phoneme借用输入、2owned String，48 acquisition失败点离线清理通过；input-native-build-v1仅诊断helper，无产品构建部署。

input-admission-live-v1同一精确自有PID66412／FILETIME134368673029754368完成7次load/run/unload，五种full/unicode/sparse/empty-array/empty-object输入。raw replay-v3独立311检查，9typed字典/3数组/33double/4bool/4String，模型/history/current/session保持，未调用属性setter、开启session、重载或模型修改。实机所有步骤终态，无pending；host-after-input-v1 inactive/commits5、无probe、源/副本/DLL哈希和10秒存活。4条IDA注释保存4/4读回，IDB SHA6acb242b8d0c4302c97136f206e03ce1a83eeeff89d7be982fe124f0581e5049。回归旧handle丢失的终态不算通过，input-checks-v1重跑保存完整日志，最终冻结input-checkpoint-v1以实际report为准。详情docs/NOTE_ATTRIBUTES_REVALIDATION.md及input-tool-failures.md。下一项审查并扩展诊断为官方属性setter矩阵，先可靠属性读回，再完整/稀疏/空输入、错误/转换、通知/undo和恢复。任意schema、数组owning copy/escape和完整目标仍未完成，goal active。

**2026-10-19 当前接续：Note属性setter静态复核。** 上轮d1af622为实质进展。本轮核对已有451/12属性读取范围后转入未旁注的setAttributes；note-attributes-v1/static-replay-v2独立106检查确认getter/setter绑定、八个顶层数值直接float32、两bool/两String字段、phoneme20B元素及有限值范围、parent/pending/prepare→BEA700→commit调用点。tag+0A为存在/转换门槛，不是严格类型身份。layout已标STATIC ONLY；尚未固定树/Array/String实机准入或调用setter，不宣称通知完成/undo通过。目录原已有两方法，未修改。

同一精确自有PID66412／FILETIME134368673029754368，group-scale-v1/deployment-v1归属不变；host-after-static-v1审计inactive/commits5、无probe、源/副本/DLL哈希及10秒存活通过。无模型写、native probe、加载、构建部署重启。2条IDA旁注保存2/2读回，最新IDB SHA700e7f54df95c7c9c1aff19d82aeac5bd5ab3165acaa605fb4d6fa37c26bd20a。最终冻结note-attributes-v1/static-checkpoint-v1以实际report为准，详情docs/NOTE_ATTRIBUTES_REVALIDATION.md。所有已知工具终态，无pending。下一项固定属性输入树/Array/String准入，然后官方setter稀疏/完整/空值/错误/undo和恢复；FX固定输入的已验证范围不能直接当任意字典安全。其它读取/临时态/CRUD及完整goal继续active。

**2026-10-19 当前接续：音阶12根音补核。** 上轮90157fe为实质进展。group-roots-v1静态194检查从初始化栈写入独立解出C,C#,D,D#,E,F,F#,G,G#,A,A#,B及同vector索引。沿用同一已部署DLL/SDK和native helper，另140次official读取/5个native终态步骤，独立100790检查覆盖12root、15type混合及11个非零root内嵌主组，文件/私有诊断字段/official一致，捕获模型/历史保持并恢复字节一致样例。未覆盖180组合、异名/非法root、临时态、setter/undo；没有新增公共typed C scale getter。

精确自有PID66412／FILETIME134368673029754368与group-scale-v1/deployment-v1归属保持；DLL SHA4f7c1aebb6805492b8f0f0de55a3acad92e1c08a9d0fb56a4439bda877d9d2e1、源/副本577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098保持。postlive-host-v1 inactive/commits5、无probe、10秒存活通过。4条IDA旁注保存4/4读回，最新IDB SHA214cf5b660835c641cf0ed385145b9784516b43fc288ecb148cc90306ca4a6de。layout/诊断仅注释变更，需与编译snapshot有效token一致；工具已加入roots矩阵和独立root解码/回放。最终冻结group-roots-v1/final-checkpoint-v1实际report；详情docs/GROUP_SCALE_REVALIDATION.md。全部已知宿主操作终态，无pending。下一项继续其它读取/属性与临时状态、再推进有可靠读取支持的CRUD，完整goal active。

**2026-10-19 当前接续：NoteGroup 音阶读取里程碑。** `group-scale-v1`静态97检查证明getter BODY/closure/owned字典和两个int32字段+298/+29C，15个type enum独立解出；只将getScale加入维护目录372项。setter String-only推断已用四种tag原字节反证纠正，仍静态部分确认，不能将其视作已验证writer。完整SDK/adapter/native regressions、489产物检查通过，仅sv_thunk_tables.o改变。后续注释改动须保持构建snapshot token等价。

最新精确自有宿主 **PID66412／FILETIME134368673029754368**；ownership `group-scale-v1/deployment-v1/report.json`，DLL SHA `4f7c1aebb6805492b8f0f0de55a3acad92e1c08a9d0fb56a4439bda877d9d2e1`，源/副本SHA仍577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。read-live-v2两份fixture、140次official getter、5个native终态步骤，read-replay-v1独立100622检查确认15type/root C、文件/私有C诊断字段/official一致及完整捕获模型/历史保持。样例字节副本已内部重载，handles释放、session结束；postlive-host-v1审计inactive/commits3、无probe、哈希及10秒存活通过。没有新的公共typed C scale getter。

实机v1为相对helper DLL路径导致LoadLibrary终态0／未run；旧报告pending保留，load-failure-resolution-v2只读12检查确认无probe、终态、身份、哈希和存活后解除。其它静态movsxd、returns-map和失败工具session.finish遗漏均保留原件并纠正。5条IDA旁注保存5/5读回，最新IDB SHA `912f9e889f48693729144e01aaae918ec65e47c5e1af3f5c8d98c96b694e22af`。最终冻结见group-scale-v1/final-checkpoint-v1实际report；详情 `docs/GROUP_SCALE_REVALIDATION.md`。本轮已知工具均终态，没有悬挂宿主调用。完整goal继续active：下一项非零root及其它读取／临时态缺口；Note attributes静态捕获仅线索，setter／undo未准入，不宣告全部ABI/CRUD完成。

**2026-10-19 当前接续：7处宿主/import调用签名已归位并完成限定构建部署回归。** 前置产品基线提交 `e7c28d4`，隔离重建385检查证明10个SDK对象及完整旧adapter（除3个链接字段）相同。本批5种类型集中layout；unwrap有效单参数／借用返回，project-open消耗路径String／忽略返回，pool辅助状态有副作用，lock按真实函数指针类型读槽位。`static-replay-v3`43检查、`build-v2`完整SDK/adapter/native regressions、`build-replay-v1`473检查均通过，仅sv_thunk.o相对旧归档改变。build-v1严格别名错误和static-replay-v1工具RIP位移错误均保留原件。

新精确自有宿主 **PID21328／FILETIME134368656666765123**，ownership为 `playback-v1/inline-signatures-deployment-v1/report.json`；DLL SHA `72143455f7538d343e7697ff2de7ed4948d46238e6d952e8c9e5d5489575f564`。原生打开字节一致样例副本，3轮文件/official/actual-C读数独立41694检查通过（42引用/518音符引用实例）；cold C Note工厂实际经过产品unwrap，默认值和NULL→连接→NULL释放闭环，独立1111检查证明捕获工程/历史保持。两批各3个native步骤已终态，无pending。

`layout-inventory-v3`修正调用约定漏检后51个词法命中=46layout+5adapter（3系统DWM类型、2自有callback）；已扫描范围无遗留宿主inline签名或裸VA，163个SV_VA分类/字节保持。不是全部偏移／所有权／ABI证明。4条IDA函数旁注追加保留旧注，保存4/4读回；最新IDB SHA `ebef2f1396180ab77f060ff6a07b25bf7a02f36997479ca228a002973bac40cb`。`postlive-host-v1.json`已终态，inactive/commits5、无probe、源副本/DLL哈希及10秒存活通过。签名最终冻结以 `inline-signatures-v1/final-checkpoint-v1/report.json` 实际终态为准，详见 `docs/INLINE_SIGNATURE_REVALIDATION.md`。

完整目标active；未覆盖legacy diagnostic实机、Track工厂专项、强制pruning/竞争/异常、任意stale/pending和所有临时态/读取/CRUD。下方“未构建/未部署/无commit”等为历史阶段；当前没有待完成的宿主业务调用。

**2026-10-19 接续：开始按用户要求分里程碑提交。** `7e963fb` 仅包含 Mixer 静态 arity 提取器、三份原始记录、独立回放工具及 67 检查报告。`inline-signatures-v1/import-abi-v3` 新通过 25 检查：独立进程 ntdll 锁状态0/0/0/0、递归1/2/1/0；只读核对自有宿主 PID60736 / FILETIME134368610581586621 两个 IAT 槽位为实际 ntdll 导出，文件身份保持且另存活10秒。无宿主代码调用、RPC、注入、写内存、构建产品或部署。v1 导入目录假设错误、v2 printf 编译失败均保留原件；重建 PE 导入目录不能单独命名这些原槽位。

两个 IDA 数据地址旁注已追加、保存并2/2读回；`ida-imports-v1/checkpoint.json` 的 IDB SHA 为 `b2a67d54f4af7a8d4e5ce11d1af04ae019ba0b43b8f01323c943512e5f5f15f8`。第二个提交 `b0ee304` 范围为独立锁测试、证据工具、限定运行时证据和提交记录；详见 `docs/MILESTONE_COMMITS.md`。旧台账中的“无commit”仅描述历史阶段。

7处签名对应的5种layout类型和消费者修改仍为未提交／未构建产品候选，移除unwrap第二个NULL会改变机器码；不能沿用旧对象相同结论，下一产品里程碑须完整构建、精确归属部署、文件/C/official读取及实际C factory unwrap路径回归。其它历史改动、删除fixture、README和skills没有混入上述提交；完整ABI／CRUD目标继续。所有本轮exec已终态，没有待完成的宿主远程调用。

**当前接续：闭包签名归位、FX 注册工具修正与剩余签名清单（2026-10-19）**。上一目标轮为progress，本轮继续实质推进，完整goal active，无commit／子代理。`fx-setters-v1/registrations-v2` 修正旧提取器只看前20指令的限制，改为有界直线入口、遇call／branch即停，并要求argc load／compare／相邻相等分支；原始BA42EF／F3／F6独立解码确认arity1，其余9个Mixer方法的arity及全部绑定身份保留。`catalogue-candidate-v1` 仅生成1项静态补充（共372项），未替换维护中的371项目录，未据此开放公共写入。

私有slot2调用类型 **SvHostClosureInvokeFn** 已由sv_thunk.c移至layout，明确closure／out／独立CallContext三个参数，区别于BODY的env-cell。RAX返回原out属于静态事实，旧实机批没有直接观察RAX。`contract-gap-replay-v1` **337检查／terminal0**独立复算十个arity、真实长序言回归及错误识别边界；当前源码的全部10个SDK对象重编译与已部署archive逐字节一致，完整native regressions与public/core guard通过。产品执行行为／archive／DLL未变，不为类型归位和旁注重启部署。

公共头现明确legacy FX字段标签／单位／范围不是宿主合同；v2是完整读取快照。重放旧实机原始边界值发现q／decay的0.1读为0.10000000149011612，preDelay的0.2读为0.20000000298023224。未来完整C写入需要明确stored endpoint／拒绝与roundtrip合同；不能把十进制上界直接套到getter输出，不能将postRoomEq／dryWetRatio／filter ARRAY直接回写为eq／dryWet／canonical1/2/3 DynamicObject。旧C setter仍明确UNSUPPORTED，本轮未新增公共setter或假定单位。

`layout-inventory-v2` 对当前17个源文件刷新词法清单：458个layout宏、163个SV_VA定义（144函数入口／19数据或未分类，无函数中部地址），已有函数字节检查均匹配；在所扫描源范围，排除layout和生成目录后无裸宿主VA。**这不等于签名全部集中或全部ABI通过**：50处函数指针词法命中中41处在layout，2处为adapter自身回调，另 **7处宿主／import调用签名仍在消费者**：sv_live.c的project open、sv_thunk.c／sv_rpc_legacy.c的unwrap两处、pool getter／entry及两个lock import。实际调用点已标出问题。下一项逐个静态核验其有效参数／返回／所有权，再完成签名归位；词法清单不覆盖全部十进制偏移或语义调用图。

3条新IDA注释保存读回，此前34条保留；`ida-contract-gap-v1/checkpoint.json` IDB SHA **9213088e6397f6371d7e12ed6b9ace328161490d23302330e0b1c8907b8c4d97**。`contract-gap-host-v1.json`已结束，只读transport／ownership复核确认PID60736／FILETIME134368610581586621、inactive／commits35、无遗留probe、源副本／DLL哈希保持及10秒存活；本轮没有新增宿主业务ABI执行或模型修改。所有已知本轮exec均terminal。最终冻结见 `contract-gap-checkpoint-v1`，以实际report终态为准。其它读取缺口、临时态、完整CRUD及实际inventory仍在原目标内，未宣告全部完成。

**当前接续：FX 官方闭包的固定输入实机闭环完成（2026-10-19）**。本轮 progress，完整 goal active，无commit／子代理。`fx-setters-v1/tree-admission-live-v1` 的7个native步骤及 `tree-admission-replay-v1` **97,345检查**完成full／sparse／empty输入树准入。`tree-setter-live-v2` 的 **27个native load/run/unload步骤／339次RPC**均终态0；`tree-setter-replay-v1` **378,752项独立raw检查**核对6次官方arity1／VOID调用：26字段改值、全部上下界、全等值、显式session稀疏room.size／filter2.gain／reverb.type、空根。实际exported C v2和官方FX getter符合独立float32投影；18次实际C undo/redo/undo恢复捕获11轨／42引用／518音符引用实例及完整捕获mix／FX／DB／voice字段和history／dirty stamps。equal与empty也产生undo action。调用内caller tree保持、独立key释放后poison、pending前后0；内部reopen后完整捕获模型与空history恢复。

**保留失败**：tree-setter-live-v1已终态1并内部reopen恢复；工具误把SDK counter当finish-only1／0，实际newUndoRecord bookkeeping也加1，所以调用内delta应implicit2／explicit1。源码与已部署sv_cores.o来源一致，`tree-setter-failure-replay-v2` **67,019检查**独立确认原full-change的值、VOID、counter来源与恢复。修正工具后使用新v2目录，没有覆写失败或将其算作宿主崩溃。公开legacy sv_mixer_set_fx_params实测-6且无模型／history变化，仍UNSUPPORTED；本轮没有新增公开setter合同或产品执行行为。

layout及stub／诊断调用点已加限定旁注；2条admission和4条LIVE IDA注释已保存读回，旧注保留。最新 `ida-fixed-live-v1/checkpoint.json` IDB SHA **cafc95589e58438809e6cf37088eb902b792c6b33893062ffd7c575bedb3baea**。`host-after-tree-v1.json`已结束，精确自有 **PID60736／FILETIME134368610581586621**仍与playback-v1/control-deployment-v1一致，inactive／commits35，无遗留probe模块并另存活10秒；local／installed DLL SHA **7f26a025631d3ce902b36ffd0103444b79068c00d6f70c69c9d68f7c2df070ad**，源／副本SHA **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**保持。所有已知本轮exec句柄均terminal，无pending remote。最后来源冻结见 `tree-final-checkpoint-v1`；读取该report实际终态后才能引用其结果。

**限制与下一项**：这是受限诊断native闭包与捕获模型／历史范围，不是public legacy映射、任意字典copy／escape／global精确refcount、非法ARRAY、pending／stale／临时编辑态、逐observer callback／绘制或可听DSP证明。新常量仅供诊断，生成目录未改；产品未重建部署。继续核实FX公开合同／schema缺口和其它layout消费者、未完成读取／CRUD／实际inventory；不得把本批通过当作完整目标完成。下面“仅静态／尚未实机”等均属历史阶段。

**本轮过程记录（以下为已关闭阶段）**。上一轮仅交付goal prompt属no-progress，本轮已实质推进；原审计71999和构建15947均terminal0。

`tree-admission-live-v1` 的7个native load/run/unload全部终态0；`tree-admission-replay-v1` **97,345项独立检查**从raw复算10节点／26叶／35独立key完整树、room/filter/reverb稀疏树和空根。实际DynamicObject RTTI返回自身，32B header／24B entry解释、canonical字符串filter1/2/3、子指针和标量位模式均对应请求。源／副本哈希保持；新full C读取匹配此前文件门槛和11轨26FX独立float32预期，捕获模型／history保持。此批**不调用setter**，不证明任意输入escape或global精确refcount。layout定义旁注和2条IDA注释已保存读回，`ida-tree-admission-v1/checkpoint.json` IDB SHA `c2e6378b4fa58f39b188a38c07cf465e7b9a1559d9b44209c751889474d5ea64`。

当前精确自有PID60736／FILETIME134368610581586621，ownership仍是playback-v1/control-deployment-v1；产品未重建部署，旧公开FX setter仍UNSUPPORTED。`tree-setter-live-v1` 在full-change后的工具计数断言失败，已终态1／内部reopen恢复，无pending。源码与已部署archive重编译证据确认SDK counter同时计newUndoRecord bookkeeping和finish，因此应为implicit2／explicit1；原断言误按finish次数1／0。`tree-setter-failure-replay-v2` **67,019检查**独立确认全字段实际写值、VOID、树保持、counter来源及完整恢复；失败原件保留。修正工具后`tree-setter-live-v2`由exec **6187**运行，须查询同句柄；尚不可宣称整个矩阵闭环。调用官方闭包并逐项C undo/redo/undo，结束内部reopen并核实恢复。下方无宿主调用／未准入等文字属于历史阶段。其它ABI、读取缺口、临时态、真实inventory及完整CRUD继续。


**当前接续：FX 嵌套输入和原始算术片段复核（2026-10-19）**。本轮 progress，完整 goal active；没有新宿主请求、部署或公开C API变更。详见 `captures/revalidation-20261018/fx-setters-v1/review.md`。

新增7个helper／2个tag前缀取证。`input-replay-v3` **418检查**：F3D2F0(Var*)经tag+38h和RTTI取DynamicObject；ARRAY槽709A90返回NULL，保留的RTTI原字节确认NULL入参返回NULL。filters分支在prepare之后将该结果存RBX，BA4EAA未检查便读+10h。**getter ARRAY作为setter filters输入在静态上不安全**，未在宿主执行错误表或宣称实机崩溃。A287D0有效RCX窄文本／EAX int32，内部radix10／signed1；BODY过滤转换结果1..3。F396C0返回借用entry+8，F2DE90为借用singleton；任意字典所有权仍未准入。

`numeric-fragments-v2` **15个原始算术片段／343用例／745检查／终态0**，独立子进程、合成frame和常量、追加RET，没有调用DAW／完整setter。覆盖全部filter索引、边界邻接double、越界、Inf、quietNaN、signed zero和float溢出。已核对13类有界路径的常量和实际结果；位置X/Y片段只转float。记录MXCSR1F80，有界Inf截到对应边界，quietNaN保留；其它浮点模式／signalingNaN、单位、完整输入和实机事务未覆盖。原始case和native输出留存；v1夹具有符号比较编译失败与input-replay-v1的RTTI预期错误均保留，修正工具后通过，未改产品实现。

layout旁注已更新，新增8条IDA注释保存／8次读回；`ida-input-checkpoint-v1.json` IDB SHA **b775e89d32f98090c084877d3f64d0d0141c384889fd62e315ba6206f067551e**。此前Playback实机矩阵保持闭合，最新宿主观察仍为已结束的control-host-final-v1；本阶段没有重跑或新pending请求。下一项仍是输入树borrow/copy/escape准入及session／pending／observer／history正常路径，不能将离线算术证明标为实机setter通过。旧公开FX setter仍UNSUPPORTED；其它读取缺口、临时态、真实inventory和完整CRUD继续。

后续补核 `input-scalar-static-v1` 三个标量叶函数及tag前缀；`input-replay-v4` **459检查／终态0**。BOOL+30h只读低字节，NUMBER+10h只读int32，DOUBLE+20h只读double；主体23个register-indirect转换槽为10h×1、20h×15、30h×4、38h×3，与两个env错误callback区分，没有输入Var copy+60h／cleanup+58h派发。仍不将此扩展为整个输入树copy/escape已获准。另4条IDA旁注保存读回，合计本阶段12条；`ida-input-final-readback-v1.json`从当前IDA确认本轮及此前28条Playback/FX注释全部保留。最新 `ida-input-checkpoint-v2.json` IDB SHA **0dcb2721074939dc98170a7d43e4907443314535307ebca37dace377bc92a5dc**。`input-product-equivalence-v1.json` **96检查**确认产品执行token、既有archive／DLL及源工程哈希保持；新C／assembly夹具只用于独立子进程。未因旁注重建部署或重复已关闭的宿主矩阵。

**当前接续：FX setter 原生入口和输入差异仅静态部分确认（2026-10-19）**。完整 goal active，本轮 progress。Playback实机闭环见紧接下段；本阶段没有新宿主请求、部署或模型修改。

`captures/revalidation-20261018/fx-setters-v1/`：before-v1保留53份来源／产物，static-v1/v2捕获5整函数与14159B5D8三槽前缀。原始注册BA8345/table、BA837E/setFxParams、BA83AF/F360E0建立绑定；slot2 B8ED20将RCX+8传BA42A0。有效 **BODY(env-cell,Var*out,CallContext*)->out，arity1**，不是(Mixer*,legacy FX C struct*)。旧通用提取器只搜前20条指令，故本次较长prologue的arity:null是工具覆盖限制；BA42EF从R8+10h读取、BA42F3比较1已从指令独立确认，不放宽generator，也未添加目录项。

`static-replay-v2`55检查，后续 `static-replay-v3` **69检查／终态0** 复算原字节和数值目标，包含保留getter C56AA0全函数原字节。typed Mixer目标1418B6660／输入DynamicObject之后，C11CF0 prepare先于稀疏字典写入，C11B30(DL1) commit，返回VOID1415C0CC0；写字段到+C0h，owned snapshot+C8h。尚无完整nested参数／pending／session准入和实机undo证明。

新发现getter和setter输入不对称：getter `postRoomEq` 对setter `eq`；getter `dryWetRatio` 对setter `dryWet`；getter reverb.type为clean/hall/room字符串，setter取Var整数转换slot+10h后写EAX到+B0h。**不能把getter JSON原样回写。** room.size有限值原生夹到5..30，与旧C结构的0..1说明冲突；不据此臆造单位或旧字段转换。旧公开FX setter仍UNSUPPORTED，full v2 getter的读取通过不代表写入支持。

layout的SV_VA_MIXER_SET_FX_PARAMS旁及实际C stub旁已注明PARTIAL STATIC／签名／证据／未覆盖。IDA新增3条绑定与2条schema注释，均保存读回；最新 `fx-setters-v1/ida-checkpoint-v2.json` IDB SHA **de097a0a04169930a87b93a21a3191c29276c5266be7c207af372f465ff6307d**。static-replay-v1因复算脚本写错Mixer RTTI预期而失败，原报告和tool.py保留；按实际RIP目标1418B6660纠正后v2通过，非宿主失败。

收尾核对：`playback-v1/control-live-final-sources-v2`冻结351份来源（含本批新工具与review），`control-live-implementation-replay-v2` **444检查／终态0**，全部10个SDK对象仍与已部署archive逐字节相同，public头／PE合同／源工程哈希保持。`fx-setters-v1/final-closure-v1.json` **112检查**核对旧注保留、原始证据哈希、最终已保存IDB及所有产品输入执行token不变。`ida-final-readback-v1.json`再从当前IDA读回，16条本轮Playback／FX注释均保留。源码变更为旁注／同义命名修正，未为这些内容重启或重复实机矩阵。最后宿主审计仍为 `playback-v1/control-host-final-v1.json` 的已结束只读观察；后续实机动作前重核mutable身份。

下一项：复核全部nested字典转换／filter-key helper／边界与非有限行为，及owned参数构建、pending／session／observer／history路径，再决定实现可用消费者。详见该批review.md；未将静态部分确认升级为实机通过。其它ABI、读取缺口、临时态、真实inventory及完整查→增→删→改继续，无commit／子代理或已知pending远程请求。

**当前接续：play/pause 已部署并完成限定范围实机核验（2026-10-19）**。完整 goal active。本轮恢复先收取原只读审计 session82770 的终态0，再检查原始输出与复算输入哈希；没有重复跑已关闭的实机矩阵。下方“尚未部署／无实机控制证据”是历史阶段，当前结论以本段为准。

证据根目录 `captures/revalidation-20261018/playback-v1/`：`init-read-live-v1` 的3个native步骤／35个加载范围与 `init-read-replay-v1` **502检查**确认sample.source==stream、AB71C0/B52C20及两个embedded slot1、context+1D8和可读跨度。context source保持opaque，不作为inventory、activation或license身份。修正Project+CC错误命名：实际是既有TRACK_COUNT，raw0b000000与文件11轨一致；selector20000011选择固定2声道，删除错误AUDIO_CHANNELS别名并复用canonical常量。`init-implementation-v1` **438检查**证明全部10个SDK对象仍与候选构建字节相同；不是新产品行为。

`control-deployment-v1/report.json`记录精确自有宿主 **PID60736 / FILETIME134368610581586621**，替换旧自有PID70640，使用DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP。fixture是该目录内字节一致样例副本；源／副本SHA **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**。local／installed DLL SHA **7f26a025631d3ce902b36ffd0103444b79068c00d6f70c69c9d68f7c2df070ad**，SDK archive SHA **8269690a744935bb093eac9601c5ce0e83d893ea511038622faaa656a186b217**。新宿主 `control-read-live-v1` 三轮／`control-read-replay-v1` **41,694检查**重新建立文件／official／C读取基础，覆盖42引用、518音符引用实例。

`control-live-v1` **18个native步骤全部终态**，`control-live-replay-v1` **1,252独立检查**：11次actual exported C control（4play／7pause；4拒绝／3no-op／4改变），包括NULL-2、wrong Project-3、cold拒绝无env、paused no-op、cold新wrapper、显式session复用、活动head推进、flag95h0 stop-to-start及显式session保留。预置一个已验证Note pitch action，controls保持完整捕获工程和history/nextTransaction0，actual undo/redo/undo证明原动作仍有效。原生reopen恢复完整捕获模型、空history、raw4/head0，源／副本未变。

实际wrapper table1415B7E70、source==sample、channels2；ratio bits **4607580696318084187**严格等于binary64(48000/44100)。embedded source+20h init-rate bits **4676829883349860353**严格等于binary64(48000/44100)*44100，即 **48000.00000000001**；保留原生一ULP结果，不硬编码48000。这是actual C play经原生路径产生的**间接**构造／ratio／init效果证据，未单独调用audio setup函数或记录其entry/exit。

某次原始counter0与稍后C head0.01发生在不同读取时刻。为此增加GUI只读前后采样计数诊断，而未放宽容差：`head-bracket-live-v1` **7个终态步骤**／`head-bracket-replay-v1` **579检查**，8个活动观察均满足samplesBefore/48000 <= C head <= samplesAfter/48000；AB7200方法前缀匹配权威字节。该聚焦矩阵增加1play/1pause，完整捕获模型和history再次恢复。两个矩阵合计13个C control、25个native步骤。最终 `control-host-final-v1.json` 核对精确身份、inactive、adapter/System32转发、无遗留probe和源／副本／DLL哈希；它只证明相应时点的transport与文件状态，不冒充加载内存全映像哈希。

对应layout类型／字段、公开C入口和C++ owner旁注已更新；11条SCOPED LIVE／INDIRECT LIVE IDA注释追加保留旧阶段、保存后11/11读回。`control-live-ida-checkpoint-v1.json` 的IDB SHA **bb7f60031e8054a6f7ce8021e17740ff2a5d59de6319c04351522db9b37516db**。失败原件继续保留：init helper v1 yyjson签名编译失败、已存在build输出拒绝、旧v7 override red；本轮一处旁注patch context不匹配在应用前拒绝，随后以正确上下文完成，没有修改失败证据。

`control-live-final-sources-v1`已冻结348份来源；`control-live-implementation-replay-v1` **441检查／终态0**，全部10个SDK对象从当前冻结源码重编译逐字节等于已部署archive，仅相对旧seek部署的sv_live.o／sv_ref_offsets.o不同，public头和PE合同保持。无需为命名／旁注重新部署。

**剩余与下一项**：继续复核尚无结论的FX setter ABI（先静态，不直接调用）、其它读取缺口和完整查→增→删→改。playback仍无loop1、pauseBehavior1、非零start下活动pause、wrapper replacement/dtor精确计数、可听波形、逐callback／像素绘制或通用音频对象生命周期证明。真实installed/activated inventory、未覆盖临时态／边界及其它ABI仍属于完整目标；本阶段通过不代表全部ABI完成。没有commit／子代理／hooks／raw宿主模型写，没有已知pending远程业务请求。

**最新：play/pause 生产修复、完整构建与离线来源核对完成，尚未部署（2026-10-19）**。完整 goal active，本轮 progress；详见 [control repair review](../captures/revalidation-20261018/playback-v1/control-repair-review.md)。C 入口共用 C++ GUI transport owner：typed/adjusted span、无任意深度上限的根链循环检查、分支依赖和 SessionFinish，直接调用官方 core，不插模型 undo boundary。v7保留2个失败：活动play在AB6FAC先清override，AB6FF5才调用head；v8已按实际后续分支准入，**479断言/0失败**，21 play/5 pause stub调用、3个原始机器码no-op。第一轮产物已作废并保留；SDK/adapter v2均终态0，required/HTTP6通过。implementation-replay-v2 **435检查**：全部10个对象与冻结源码重编译逐字节相同，仅sv_live.o/sv_ref_offsets.o改变，公共C头和PE导入导出保持。adapter-provenance-v1 **349检查**：仅排除COFF/export时间戳和PE checksum三个链接字段，其余完整DLL逐字节一致。当前本地DLL SHA `7f26a025631d3ce902b36ffd0103444b79068c00d6f70c69c9d68f7c2df070ad`；安装磁盘文件仍为 `4894723f680e8b41e62548792bab6f819351d18cf51b964dcbaf06329e363b8b`，这不是当前进程/加载工程核验。IDA6条原注+2条纠正保存/保留读回，最新IDB SHA `cc6c94e2f20d1ef981f1e9c9c47ea041cd824715e7cba1583dec7815685c7c89`。所有已知本批构建/测试句柄均终态，无新宿主调用或pending远程请求。下一项：只读补核sample/stream init context及embedded slot1依赖，重核精确owned身份后部署，实际C play/pause/readback/session/history/通知/恢复验证；不重跑已关闭离线矩阵。不得把隔离通过算实机活动播放/暂停、wrapper创建/复用/释放或audio证明。其它ABI、读取缺口、临时态、inventory和完整CRUD继续；下方UNFIXED按历史时点理解。

**最新：play/pause 静态依赖与只读准入输入已核实，生产入口仍为失败状态（2026-10-19）**。本轮 progress，完整 goal active；没有 commit/子代理，没有实机 play/pause，也没有新的实机seek/模型修改。此前seek消费状态实机闭环保持，下方旧“下一项”以本段为当前接续。

`playback-v1/transport-dependencies-static-v1/v3` 新取证nativeRootLookup D9A920、audio wrapper ctor E6BCA0、ratio setter E6BC20及141595D00 slots9/10/11、wrapper表1415B7E70 slot1 E5EE60。联合已有play/pause BODY/core/fallback共12整函数，transport-static-replay-v1 **98检查**从原字节和数值指令目标复算。play有效RCX/DL，官方DL0，接收对象字段范围至少到int32+B8h；pause有效RCX，+95h0尾调AB7260，活动分支需要stream/sample-position依赖。D9A920是跟随+28h直至NULL的无界walk，返回borrowed root；原生play对root做ParentObject→document RTTI，然后从**document_root+2718h取Project***、+22F8h取selector。

关键签名修正：E6BC20使用**XMM1 double ratio**；wrapper初始化槽E5EE60实际保存并使用**XMM2 double rate**，旧伪代码只列两个参数不完整。play计算ratio=source rate/输出rate，再以EDX=Playback+B0h、XMM2=double(Playback+B4h)调用初始化槽；callee将ratio×第三参数放入下游source.slot1的XMM2。Ctor alloc488B、RCX/RDX/R8B/R9D，支持新建/旧wrapper释放与复用分支。slot9 746770确实消费EDX写+28h/+741A0h，**调用方EDX语义仍未证明**，不因历史streamSuspend标签把它当作可单独调用的一参数函数。这些函数均有副作用，没有拿来当只读探针。

在已有native helper中增加可选playbackTransportRead，所有地址/字段/槽位/签名放layout。transport-native-build-v1 **terminal0**；transport-read-live-v1 **3 native步骤均terminal0，29加载范围匹配**；transport-read-replay-v1 **427独立检查**。当前输入：source48000、output44100、block441、channels2、selector0x20000011、wrapperNULL、loop/pauseBehavior0、raw state4；root chain恰为Playback→SDK document。仍完整保留已捕获工程/history/dirty、listener与56B显示cache，读取/恢复/源副本hash/10秒存活通过。**首个play会使用未实机执行过的新wrapper重采样分支，不能把48000当作输出rate，也不能声称已验证创建/复用/音频启动。**

control-boundaries-before-v2 对真实生产play/pause片段进行独立子进程映射stub测试，保留 **9 failures / 0 RTTI casts / 3 play+2 pause calls / 5 bad receivers / 7 caller pointer-check proxy calls**：已读的错误对象未拒绝，alias未调整，GUI内类型/跨度未验证。测试没有触及DAW；pointer-check由proxy计数，不是对真实VirtualQuery内部的动态trace。before-v1是夹具宏别名冲突导致的编译失败、没有运行测试；原件保留，v2只修fixture的#undef，不改生产代码来制造通过。静态提取v2曾错误请求构造函数内部的E6BCD0，提取器拒绝；v3先读实际slot1=E5EE60后捕获，旧部分目录保留。详见transport-tool-failures.md。

新签名/字段旁注和实际未修消费者的local cast问题均已标注。IDA新增9条STATIC+READONLY IDENTITY注释保存读回，随后另1条明确字段归属；当前checkpoint-v11 IDB SHA **6d7c98ec814ca2f7d602182fb9d781f371ddce96eec5ab3a9d0f8e91086d9ba6**，v10只代表之前保存时点。transport-implementation-v1 **1516检查**明确仅准入35个unused诊断常量、COL类型和6个unused私有函数类型，所有10个archive成员重编译逐字节等于既有构建；这是产物来源证明，**不是play/pause回归通过**。产品行为未改，未重新部署。最终来源见 `transport-final-sources-v1/manifest.json`。

transport-host-final-v1 再核精确自有 PID70640 / FILETIME、DLL **4894723f680e8b41e62548792bab6f819351d18cf51b964dcbaf06329e363b8b**、adapter/System32转发、无probe模块、inactive及源/副本 **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**；没有pending native请求。后续宿主动作仍重核mutable身份。

下一项必须实际修复并使现有red通过：nonnull公共入口不先检查模型；GUI RTTI调整、play至少BC/分支相关pause跨度、branch-specific stream/sample/wrapper和root依赖准入；保留官方NULL-stream play/no-op与paused pause/no-op语义，不能以统一拒绝掩盖分支。不能把诊断32跳限制搬成生产root深度限制；需正确处理不可读/cyclic链。新wrapper比例必须覆盖48000/44100和441帧，初始化有效第三参数不得漏；不要单独试探slot9。选择现有GUI/官方closure owner时明确transport不额外插model undo boundary、implicit/explicit session适用性和finish所有权；先隔离验证再完整SDK/adapter构建、精确owned部署、实机控制与恢复。其余ABI、读取缺口、临时态、完整CRUD、installed/activated inventory及seek逐callback/绘制未覆盖仍属于原完整目标。


**最新：seek 通知消费状态实机闭环（2026-10-19）**。本轮 progress，完整 goal active，无 commit/子代理。下方静态待补证为历史阶段；当前新增的是**实际消费状态**证据，仍没有逐callback入口/出口或像素绘制完成观察。

`captures/revalidation-20261018/playback-v1/`：先重新读取完整目标并核对自有 PID70640 / 2026-10-19T04:17:40.2654720Z、DLL **4894723f680e8b41e62548792bab6f819351d18cf51b964dcbaf06329e363b8b**、inactive。新增诊断字段集中在layout，均先有权威IDA/原字节证据；notification-observation-static-v1 保存main/UI listener表与COL，以及三组registry地址/消费字段。没有直接调用有副作用的UI更新函数，没有hook/Frida/输入模拟或raw宿主模型写。

notification-native-build-v1 **terminal0**，在现有native helper上增加可选GUI只读观察，不改产品DLL。notification-read-live-v1 **3个native步骤全部terminal0**；notification-read-replay-v1 **391检查**独立重算：26个整函数/表/COL加载范围匹配权威输入，实际listener列表为1/2/1，main receiver的COL offset40h完成到SDK document，late UI receiver offset278h。其+50h时间显示组件的+138h指向同一个Playback；raw56B cache中的tempo160BPM、meter4/4与源文件独立相符。三轮读数、完整捕获工程/history和原始cache保持。

以该独立只读门槛进入 notification-seek-live-v1：**7个native步骤，5次实际exported C seek，全terminal0**。ordinary4.25使document+2778h=**7,996,800,000 blick**、显示clock增加**4,250ms**；equal保持；explicit8.5使该字段=**15,993,600,000 blick**、clock增加**8,500ms**；negative-1返回-3并保持；restore0回到完整原始消费状态。blick由文件160BPM用有理数独立计算，clock比较相对差值，不假设绝对epoch。显式session的after快照已经看到消费结果而session仍active，证明该观察不依赖之后的finish。完整11轨/42引用/518音符引用实例、mix/26FX/local-effective DB/voice与history/dirty保留，final-read确认head/消费状态及完整56B cache恢复。

notification-seek-replay-v1 **746检查**从raw请求/输出/journal重算，包括actual C worker/GUI、输入与返回、session/finish计数、文件tempo/meter预期、COL/registry身份、实际clock字节、严格main UUID、history和完整恢复；所有失败路径旧证据保留，没有重复跑既有16-seek矩阵。这是seek通知下游状态已更新的实机证据，不能扩写成每个listener均进入/返回、通用observer或绘制/audio parity。

layout/实际C入口旁注已更新，新增6条SCOPED INDIRECT LIVE IDA注释，保存并6/6读回。ida-checkpoint-v9 当前 IDB SHA **03847905b6dac485aeca46044f47f3e1014bfe161631d657a5ab056b5d3328ae**；此前v8仅代表静态纠错保存时点。observer-implementation-v1 **911检查**，明确仅准入4个既有+13个新诊断常量及6×uint32 COL类型，并检查无生产引用；当前冻结源码的10个archive成员重编译全部逐字节等于已部署构建，public/PE合同保持。未重新部署。

复用并扩展 tools/revalidate_live_readonly.py 的可选exact-owner模式完成 observer-host-final-v1：精确PID/path/FILETIME、local/installed DLL、adapter与System32转发模块、无遗留probe、source/copy hash、inactive及10秒存活通过。最终源工程/副本SHA **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**，没有剩余native请求。最终来源冻结见 `observer-final-sources-v1/manifest.json`；本段之后无新宿主调用，后续动作仍重核mutable身份。

下一项：play/pause仍是已知未准入消费者，先完善有效签名/类型/跨度/依赖对象/session/通知的静态准入与离线失败门槛，再构建、精确部署和实机证明；不得直接在现进程试探。seek仍保留非单tempo/极值/活动播放/pending/stale/foreign handle、逐callback与绘制未覆盖。其它ABI、读取缺口、临时态、完整查→增→删→改和installed/activated inventory仍在原完整目标范围内，本阶段通过不代表全部ABI完成。


**最新接续：seek 通知静态链与 IDA 边界纠错（2026-10-19）**。完整 goal active，本轮 progress，无 commit/子代理。下方 seek 实机闭环仍有效；本段后续仅静态/记录工作，没有新增宿主调用。最后实机状态是 host-after-seek-v2.json 的精确自有 PID70640，继续实机动作前重核身份。

`playback-v1/notification-static-v3` 从实际40B事件表14158F898的 COL1415F7A78 找到 TD1418AEA90，捕获9个R9目标引用/7个consumer。与 notification-static-v2、notification-event-fields-v1 合计17个整函数；notification-replay-v2 **185检查**独立复算原字节、RTTI、数值指令目标、runtime/unwind与三组同步listener列表。seek BODY明确R8D=0调用D9B120；该函数构造owned path，无效路径销毁event，有效路径交D99CE0遍历列表14191DB58/14191DB40/14191DB88，每个slot1收到独立path副本和同一borrowed event，回调后统一销毁event。**这仍是静态路径证据，不是当前实机回调已执行的证明。**

发现并修复权威IDA中一处分析边界错误：原CCDC30..CCDF75合并五个独立函数，导致伪代码漏掉seek consumer。原始PE runtime-function与非CHAININFO unwind roots支持CCDC30..CCDC7B、CCDC90..CCDCF1、CCDD10..CCDD9A、CCDDA0..CCDED2、CCDEE0..CCDF75。原分析、comments/type/原字节保留在 notification-boundaries-v1；修正后CCDDA0(component*,borrowed event*) 的类型命中分支尾调CCDA90清晰可见。其它ABAD40/C67040/C68120等的分段确为CHAININFO，未错误拆分。没有改任何机器码。

纠正历史“op256”语义：现证明的是event double+18h秒值、WORD+20h=0100h。A7AE30保存输入eventRDX后独立测试BYTE+21h作为flag；不能把数值256说成已证明的opcode。byte+20h完整含义仍待证。CCDA90读取head后更新time/tempo/meter显示缓存并请求repaint；C67040/CFAEF0改变cursor component可见性/边界。这些是**有副作用的更新函数，不可当作只读探针直接调用**。当前未观察实际callback入口/出口、UI消费和绘制完成，也没有新的音频/播放状态证据。

对应layout与消费者旁注已更正；IDA新增8条STATIC注释，保存并8/8读回，5个分析边界亦保存读回。当前 ida-checkpoint-v8 / notification-boundaries-checkpoint-v1 的 IDB SHA **879b50b5e96facc19f1569730c7fa9704222afbfba77f69a1ff253aab27584ff**；v7是先前实机旁注保存时点。seek-live-final-provenance-v1 **556检查通过**；notification-summary-v1 另外验证全部冻结产品源码tokens不变、构建文件/产物字节不变，因此本轮只有注释/分析/工具/台账变更，无需重新部署。最终来源冻结见 `notification-final-sources-v1/manifest.json`。

失败原件保留：notification-replay-v1把pseudocode的list误按string作成员匹配，已在v2按完整行拼接检查，未放松指令/字节门槛；host-after-seek-v1的双dwmapi模块计数工具错误亦保留。接下来为seek通知建立无需hook的实际消费状态观测（先验证GUI对象定位和字段/调用所有权，不能直接运行更新函数），同时保留play/pause未准入及其它ABI、读取缺口、临时态、完整CRUD和installed/activated inventory的全部剩余范围。不把静态通知路径或本次seek范围当作完整目标完成。


**最新：Playback seek 已部署，限定范围实机核验完成，通知观察仍待补证（2026-10-19）**。完整目标 active，本轮 progress，无 commit/子代理。下方“仅离线/尚未部署”均为历史阶段；当前接续以本段及 playback-v1 原始报告为准。

`captures/revalidation-20261018/playback-v1/`：seek-deployment-v1 确认仅替换旧自有进程，新自有 **PID 70640 / 2026-10-19T04:17:40.2654720Z**，DLL **4894723f680e8b41e62548792bab6f819351d18cf51b964dcbaf06329e363b8b**。样例源/字节一致副本 SHA **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**，当前加载该 deployment/fixture 的副本。seek-read-live-v1 三轮普通/显式/冷读取均 native terminal0，seek-read-replay-v1 **41,694** 独立检查建立文件/读取基准。

seek-live-v2 **22 个 native load/run/unload 步骤全部完成**，原始请求、响应、RPC journal 和来源保留；seek-live-replay-v1 **270,781** 检查独立重算：16 次实际 exported C seek，6 次改变、2 次相等值、8 次拒绝。覆盖普通4.25、分数0.123456789、显式8.5、冷环境3.125、signed-zero、负值/NaN/±Inf/样本溢出/NULL/known-wrong Project/显式无效输入。C/官方getter与+60h/+68h缓存逐bit一致，wrapper/stream/两个embedded int64位置均等于独立计算的 trunc(seconds×48000)。32个实机加载函数/表前缀匹配权威输入字节。

显式 session 保留；成功的隐式调用完成一次finish，冷成功建环境、冷拒绝不建环境。一个实际 C Note pitch setter 建立 nextTransaction=0 与单条可撤销action；后续seek保持该字节、history/count/cursor/stamps/dirty和捕获工程数据。native undo/redo/undo证明该Note仍是同一action；内部reopen后11轨/42引用/518音符引用实例、mix/26FX/local-effective DB/voice及原始head恢复，临时history清除。main UUID 与原文件严格相同，未采用未经证明的UUID归一化。

seek-live-v1失败保留：helper v3的动作白名单遗漏seek/seed，run terminal20在输入校验阶段返回，尚未load_api/调用setter；driver退出9、unload terminal1。这是核验工具失败，不能写成宿主崩溃或已执行ABI失败；经过内部reopen和只读快照验证恢复。修白名单后使用独立seek-native-build-v4与新输出v2，未覆盖旧失败。

ABI定义与实际消费者旁已补SCOPED LIVE注释。IDA新增6条限定LIVE注释，保存并6/6读回；ida-checkpoint-v7 SHA **8eb1a88f577936961277ecb7d0584bbb81437de5e16ac2657b047ca536c5e667**，较早checkpoint仅代表当时保存时点。`host-after-seek-v2.json`重新核对精确PID/path/FILETIME、已加载adapter/系统forwarder路径、local/installed DLL与fixture哈希、inactive、无遗留probe模块及10秒存活；没有调用root getter或新的setter。首次host-after-seek-v1错误假设只能加载一个dwmapi，实际adapter按main.c加载System32同名forwarder；失败报告/工具保留，修正为精确核对两个完整路径。最终冻结和来源核对分别见 `seek-live-final-sources-v1/manifest.json` 与 `seek-live-final-provenance-v1/report.json`，终态以实际报告为准。

**限制与下一项**：当前只是暂停态seek及已捕获数据/事务保持通过。实际通知callback entry/exit、observer消费与绘制完成未观察，不能宣告通知/UI parity。尚无真实播放/loop/audio/pending/stale/foreign handle或极值实机证明；play/pause仍未修，不得直接调用。继续通过允许的内部方法和静态证据调查通知链，再推进未完成的其它ABI、查→增→删→改、临时态和installed/activated inventory；没有缩小完整目标或宣告完成。


**最新：Playback seek 已修，离线/构建通过，尚未部署（2026-10-19）**。本轮 progress，完整goal active，无commit/子代理。读取目标原文后复核上批实际终态 read-implementation-replay-v3（315checks），并重新审计旧专用PID79620。下方读取/静态阶段是历史适用，当前接续见本段和playback-v1/review.md。

新只读 control-source-live-v1/control-stream-live-v1 各3轮ordinary/explicit/cold，总6个native步骤，load/run/unload均terminal0；两次独立重放 **41,613+41,687** 检查从raw重算。实机 sample.source==stream，sample table14158F778/slot5 AB7200，stream table141595D00/slot4 B52DD0；嵌入+74190h table141595860/slot4 B3F120，+E8490h table141595A48/slot4 B455B0；blockSize24000/rate48000，positions0、raw状态4。第二矩阵31个整函数/表有界前缀加载字节一致；11轨/42引用/518音符引用实例、捕获FX/DB/voice/history保持。没有新的实机setter、播放、暂停或定位调用。

control-position-replay-v1 **67检查**：12whole functions/表前缀逐字节验证。关键纠正：AB7210和B52DD0在首个slot4调用前均保留输入RDX，B3F120以XCHG RDX,[this+18h]消费它；旧伪代码首调用的“一参数”类型不完整。B52DD0先设两个内部音频源的位置，再按changed分支锁+78h/除blockSize/清队列B51F90；不能裸写计数替代。8条STATIC/只读identity IDA注释已保存8/8读回，checkpoint-v5为当时保存时点。

旧seek实际production隔离 red **17失败/9stub invocations**，seek-boundaries-before-v1及完整seek-red-inputs-v1保留。修复共用HostSetter：GUI RTTI后检查adjusted A8h/stream/rate/slot4 executable，已知wrapper/stream分支进一步核对source、span、positive blockSize和两个embedded槽；拒绝非有限/负秒数及>=2^63的sample conversion，所有失败在session前；依旧走官方arity1/VOID closure与既有session/finish owner，seek跳过额外model undo boundary，未新增raw模型写。mock同步拒绝非有限；public纯C合同已注释。

首轮after-v1新增seek0失败/3调用，但旧test_layout_semantics的无stream/interface fixture导致2失败；原件与seek-implementation-inputs-v1保留，补齐fixture后重跑，未放松guard。新增已知wrapper/stream依赖与转换边界case。完整SDK **seek-sdk-build-v1 / 74566 terminal0**，production seek **0失败/5调用**，原有read45casts/11real-byte cases、其它native回归/dispatch/HTTP6均通过；adapter **seek-adapter-build-v1 terminal0**。这些是隔离stub/编译证据，不能写作实机seek通过。

seek-implementation-replay-v1 **430检查**：公开声明/export/import保持，archive恰好sv_live.o与sv_ref_offsets.o变化，全部10成员由冻结源重编译精确一致。seek-adapter-rebuild-v1 **120检查**：完整私有重建除三项链接元数据外全部字节相同。旁注/公开合同/失败说明已更新；新增OFFLINE IDA注释已保存读回，最新IDB **73d396e46825207ae6b6cba53718fb6c6dc26066e794db3dfb2b594acb000003**（checkpoint-v6）。最终来源/复算见seek-final-sources-v1与seek-implementation-replay-v2实际终态；后续仅旁注/台账不重复部署。

**当前仍是旧读取DLL的宿主**：PID79620 / 2026-10-19T03:48:07.8557150Z，ownership=`playback-v1/read-deployment-v1/report.json`，安装SHA **1175393d3692569ff4bd9fbefa196d3a78063e7a9b5a4f83fd4b7218fd5367b8**；新本地DLL **4894723f680e8b41e62548792bab6f819351d18cf51b964dcbaf06329e363b8b**，尚未部署。最近seek-host-before-deploy-v1.json确认原身份/inactive及生存；原样样例源/副本SHA 577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098保持。旧helpers control-native-build-v1/v2只调用getter，别用它们冒充新C setter探针。没有pending native completion；本轮已知构建/测试句柄均terminal。

下一动作：扩展既有native helper记录实际C seek、当前undo nextTransaction字段、worker/session与源计数；建立有限/拒绝/equal/explicit/cold/恢复矩阵，冻结来源后精确部署新DLL，再用独立raw预期验证通知、history/dirty保持和完整恢复。不要先调用未修play/pause，尚未证明真实播放sample-counter分支；其它ABI/CRUD/临时态与installed-activated inventory等完整目标继续。

**后续控制准入静态检查（2026-10-19）**：读取阶段仍以 read-live-v2/read-live-replay-v1 为准；最终读取实现重放 read-implementation-replay-v2 **314检查**。新增 control-sample-static-v1 两个 whole functions 与 table14158F778 的六槽有界前缀，control-sample-replay-v1.json **15检查**逐字节/指令复算。AB7200 slot5 为 int64(interface*)，仅 MOV [this+10h]；AB7210 slot4 为有效 ignored-return(interface*,int64)，先调用 source=[this+8] 的 slot4，再 XCHG this+10h。不能以裸写计数替代，也不能据表前缀推断整个class/vtable大小。原样暂停态 live 仅观察到表/方法，未执行该样本分支或任何控制。

layout 的 slot5 旁已补证；2条STATIC IDA注释已保存并2/2读回，当前 IDB **af10bd22804a65ef53ceae0dfa13d98cd538e9a978824115d66fe98a6059699a**（ida-checkpoint-v4.json），v3是此前暂停态读取注释保存时点。下一步先只读定位 source 对象、slot4有效签名/语义和通知链，再修 seek typed/span/session-history/有限域及 play/pause 准入；完整goal active，不直接执行未修控制。当前宿主仍以 host-after-read-v1.json 的 PID79620/FILETIME记录为最近实机观察，此后仅静态/文档工作，没有新的host调用。最终冻结 read-final-sources-v2 与 read-implementation-replay-v3 保存旁注/台账更新后的来源；继续时检查实际终态。

**最新：Playback 读取修复已部署，暂停态实机读取闭环（2026-10-19）**。本轮 progress，完整 goal active，无 commit/子代理。上一轮只交付 prompt 属 no-progress；本轮重新读取目标原文、核对源码/任务/进程后执行。下方“SDK运行中/尚未部署/IDA待更正”等是历史阶段；本段及 playback-v1/review.md 为当前接续。

`captures/revalidation-20261018/playback-v1/`：SDK read-sdk-build-v1（73693）、adapter read-adapter-build-v1（54464）、native helper read-native-build-v2（52507）均已核对 terminal0，不重复启动。read-implementation-replay-v1 **274检查**：十个 archive 成员全重编译精确一致，只有 sv_live.o 相对旧版变化，公开合同及 PE 导入导出保持；read-adapter-rebuild-v1 **112检查**：完整私有重建仅排除三处链接元数据，其余字节完全一致。初次输入冻结后新增的未使用诊断宏不改变产物；后续源码旁注/工具更新不需要再部署。

新自有宿主 **PID 79620 / 2026-10-19T03:48:07.8557150Z**，ownership=`playback-v1/read-deployment-v1/report.json`，DLL **1175393d3692569ff4bd9fbefa196d3a78063e7a9b5a4f83fd4b7218fd5367b8**，原样11轨样例副本位于该 deployment/fixture。源/副本 SHA **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**。read-live-v1 仅一次 native 读取后因 bridge 短方法名 Unknown handle/-32606 失败，原件/失败工具/释放/清理保存；改用完整类名后 read-live-v2 **3 native rounds terminal0**，普通/显式/冷无环境；两getter NULL/known wrong Project返回0，显式session保留，冷读取 envBefore/envAfter均0。read-live-replay-v1 **41,557 独立检查**从原始响应重算，覆盖11轨/42引用/518音符引用实例、26FX/本地-有效DB、捕获voice/history保持，15整函数加载字节一致。

实机实际分支仅 **raw state4 / 非空stream / rate48000 / paused cache bits0**，C与官方getter和raw cache精确一致；不能据此声称播放中/循环/sample-counter/override/NULL-stream/zero-rate/pending/stale/lifetime通过。相关边界仍只在隔离子进程。after-v2原始机器码测试的 **0xC0000005**与失败完整源码保留：AB7944先读stream+14h、AB794D后分支，state4只能跳过sample interface，不能跳过stream；after-v3 11 real-byte cases/45casts/5stub heads通过。IDA纠正2条已于v2保存；新增3条限定LIVE注释于ida-notes-v3保存并3/3回读，最新IDB **a0f793ce7bfdc7ffd4cce72f360e9736c5593254634becc7462159a734d32db0**，旧checkpoint为历史时点。

`host-after-read-v1.json` 确认精确PID/FILETIME/路径、DLL与源副本hash、inactive、无probe模块及额外10秒生存。所有已知本轮build/deploy/native句柄均terminal，无pending remote。后续实机动作仍须重核mutable身份。

下一项：Playback play/pause/seek **尚未修复、未执行**；先完成GUI typed/adjusted-span/依赖准入和有效签名集中，核实seek非有限域与generic setter额外undo边界/session/通知适用性；相关读取已在暂停态建立可信基准，再按准入顺序验证控制效果并恢复。真实播放sample-counter独立oracle、其它ABI/CRUD/临时态/installed-activated inventory仍未完成，不能把本阶段关闭当作完整goal完成。

**实时接续：Playback 读取修复，SDK回归运行中（2026-10-19）**。本轮progress，完整goal active。read-boundaries-before-v1旧实际getter在隔离进程 **50失败/0 GUI casts**；typed GUI status/head owner已修，字段/签名集中layout，状态94h/head A8h及分支依赖检查。after-v1仅stub通过不能证明真实native分支；after-v2在独立子进程执行unmodified native head bytes时 **0xC0000005 terminal**：此前把state4当成不读stream是错误的伪代码结论。实际AB7944先读stream+14h，AB794D才分支；已撤回旧结论、修检查顺序。failed完整源在read-guard-failed-inputs-v1，原异常结果保留；after-v3 **0 failures/45 GUI casts/5 stub heads/11 real-byte cases**，含override/NULL/paused/正负大int64 samples/零rate IEEE结果。它们在自己的测试子进程，未调用/改写宿主。

static-replay-v3加强指令顺序后 **85 checks terminal0**，IDA和review旧state4描述尚需追加更正并保存读回。SDK原句柄 **73693仍运行，应查询同句柄**；尚未adapter build/部署/新实机读取。host-before-read-deploy-v1已重新确认旧专用 **44984/2026-10-19T03:01:36.2720250Z**、idle、安装/本地3d47cc630394352cfe510ae89ebde109d97eac1d7c5bae913a33e418819e7189及生存；不要把移交PID当实时身份。先完成read构建/归档/精确部署与独立读数，再处理play/pause/seek；下方Name及Playback早期静态状态按历史适用。

**当前：名称 C ABI 实机闭环完成；接续 Playback 读取/控制 ABI（2026-10-19）**。本轮 progress，完整 goal active，无 commit/子代理。历史 skills/摘要/名称均作为线索，结论以本批原始证据为准。[名称批次 review](../captures/revalidation-20261018/name-setters-v1/review.md)记录适用范围；下面旧“运行中”“UNFIXED”和旧 PID 按历史阶段理解。

Name legacy direct-core owner已移除，两 public wrappers共用既有 typed GUI HostSetter/官方 arity1/VOID closure：adjusted Track/Group span、UTF8/native String、wire/undo边界、implicit finish/explicit retention及首错cleanup。旧production测试23失败/0 thunk调用保留；SDK-build-v1/adapter-build-v1终态0，新名称18次隔离production调用0失败。boundary-extension-v1另补两个类型调整后跨guard页、begin/wire/undo/wrap失败与首错清理，完整required回归/HTTP6终态0。它是隔离证据，不是实机坏指针或pending制造。

live-v1 **71 native/26,012 RPC：12变化/3 equal/45 history/9拒绝**；shared-live-v1 **25 native/13,907 RPC：4变化/1 equal/15 history/3拒绝**，均terminal0。覆盖Track6、空音符主组（名称`main`）、非空库组；补测文件UUID`90e7a0c8-0012-4eb1-948a-4c3eb5168e86`由Track7 refs2/3/4共享。Unicode/引号斜杠换行/empty/NULL-as-empty/equal/1536B、implicit/explicit/cold、caller poison/free、NULL/wrong/invalid UTF8及undo/redo/undo通过；equal仍产生历史。C全捕获Note/ref/26FX/local-effective DB/voiceState保持，所有引用名称与11轨颜色回验；四次full official各451属性/351曲线/11FX/42voices。独立raw重放 **55,245 + 29,310 checks**通过，不依赖controller的passed标志。

implementation-replay-v2 185检查：三预期archive成员与冻结重编译相同，公共合同/宏/PE导入导出保持。发现旧freezer未收adapter/src/main.c后，在adapter-provenance-inputs-v1补齐；adapter-provenance-v1私有完整重建 **114检查通过**，只排除COFF/export时间戳与PE checksum三个link字段，其余整份DLL逐字节一致。没有重部署该重建产物。最终源码/IDA/归档收尾见final-implementation-v1及implementation-replay-v3实际report；纯注释/工具变化不重复部署。

最新已审计专用宿主 **44984 / 2026-10-19T03:01:36.2720250Z**，DLL **3d47cc630394352cfe510ae89ebde109d97eac1d7c5bae913a33e418819e7189**，加载本批deployment-v1/fixture/Sample Project.svp。两个矩阵末尾均恢复内容/保存cursor0并在最后读取后finish；host-after-matrix-v1/host-after-shared-v1确认精确身份/FILETIME、inactive、无probe及额外10秒生存。source/copy SHA **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**保持。每次后续宿主动作仍重核mutable身份。

layout/实际入口旁注已更新；Name新增9条INDIRECT LIVE与Playback9条STATIC注释经MCP保存并各9/9读回。最新IDB **355853630a661efb1a8c604a7c2740ec89939f1eee96de2a19c4325ba8c8cb36**；Name checkpoint-v2、Playback checkpoint-v1为同次保存，旧checkpoint哈希按历史适用。

**下一项 Playback 仍未修复**：playback-v1/static-v1..v2实际15 whole functions/5表、B956F0注册及static-replay-v2 **83 checks**。getStatus官方返回String，raw0 playing/3 looping/else stopped；现C仍caller直接读字段。head有效double(typed Playback*)，override/stream NULL/state4/stream samples-rate分支需要至少A8h及依赖对象准入，原status94h范围不足。play有效RCX/DL、pause有效RCX且有AB7260 tail fallback；seek是double→MAXSD0→sample int64/40B op256，当前C接受+Inf且generic owner增undo边界，适用性待验。v1核验器把tail JMP误当CALL的失败保留，v2修工具后通过；没有新的实机play/pause/seek调用。先修读取GUI类型/调整/范围并建独立预期，再验证控制路径。真实pending/stale/foreign/lifetime/atomic/audio、安装激活inventory及其余ABI/CRUD仍未完成。

Mixer显式布尔补证也已落账：18native/4changes/12history、两个方向及中间undo/redo状态恢复；历史适用性重放boolean-replay-v3 16,494/full live-replay-v3 35,921检查通过。boolean-replay-v2误选补证前controller的工具失败保留，boolean-final-v1保留三个适用来源，旧证据不要求等于后来的names DLL/helper。


**当前接续：Mixer/Track setter实现与live-v1完成**。完整goal active，本轮progress；前轮仅goal prompt无实际核验。本轮已重读attachment、源码/AGENTS/skills并重新核实旧进程，不把移交当证明。HostSetter共用GUI owner完成adjusted Track span／同callback嵌入Mixer／adjusted Mixer D0和pending+C8准入，五public入口无caller模型读；bounced跳过generic root/newUndoRecord，仍走官方closure与session finish。implementation-before99项；red34失败断言保留。sdk-build-v1缺独立reader私有stub链接失败，补stub后sdk-build-v2 **35189 terminal0**，完整required回归/HTTP6通过，新增39次production调用0失败；adapter-build-v1 **77112 terminal0**。

implementation-replay-v1核验器错误要求SDK冻结前的可选helper源码当前也相同；helper单独冻结，v2 **215checks terminal0**，实际三个变化archive成员与frozen重编译一致，其它七成员／376宏／public声明和adapter/mock PE导入导出保持。IDA MCP static-v6重新10whole/5表匹配输入；初次传None的提取器错误无修改，改实际db成功。live后五项旁注/IDA追加完成；v2新长单行在1024字符截断，readback failure保留，仅移除本批截断片段恢复旧文后分行到v3，MCP保存5/5读回。checkpoint-v2最新IDB **3cd134dab7969f00fc6f3e91ff0e8660e5fc9bb9097b457331f87732f3202568**，input仍a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3。

deployment-v1 **91991 terminal0**，严格ownership终止旧77388、部署并启动专用 **36352/2026-10-19T02:28:51.5892940Z**，内部打开本批字节一致sample copy，安装DLL **bf108bf0e3ef40d30c7630b665ec5af655995fc992129de971630350afd09fd1**。native-build-v2 **52677 terminal0**、feature mixer；native-build-v1也是成功旧helper，后来仅把query字段名与file/native的mute统一。**76572已terminal0**：live-v1 94native/16,160RPC/15changes/5equal/51history/20refusals；样本及FX-only派生完整恢复通过。四次full official各451attrs/351curves/11FX/42visible voices；C完整26FX/descriptor/voiceState/Note保持。equal Mixer前进cursor；bounced change/equal不增history，gain undo/redo不回滚bounced，C恢复false。非finite是C拒绝，没有试官方NaN。

live-replay-v1 **35,791checks terminal0**；v2加强source/copy/FX-only关系/full history identity/main UUID/typed domain后 **35,918checks terminal0**，从raw请求重建Mixer历史/bounced独立性/official handles/file attrs/曲线/FX/descriptor及会话。prefix-v2并行保存时case baseline尚未发布而KeyError，失败保留；v3改只复算最后完整case，27,310前缀通过，不影响host/controller。host-audit-v1 **26139 terminal0**：同exact process、inactive、无probe、额外10秒存活。最终原样sample副本、source/copy SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098保持。所有已知build/native/driver句柄终态，无pending远程调用。

误选已存在静态final-sources-v1时freezer拒绝覆盖；implementation-replay-v3误指旧快照，在adapter hash项失败，旧文件未改、失败保留。最终来源及frozen/actual对象/IDA收尾另用 **final-implementation-v1 / implementation-replay-v4**，查实际report终态；之后仅有检查产物，不因纯旁注/docs重复build/deploy。接续：补direct changed-false/explicit changed mute/solo；再从Track/NoteGroup public setName共用host_set_name的caller预检、GUI RTTI/adjustment、owned String/session/history/finish准入。源码已见旧owner调用前is_valid_ptr、GUI callback无typed cast，仅由旧name core值选择对象；不能在host试错或从旧getter retention/isolated tests推导setter通过。真实pending/stale/foreign、audio/atomic、真实installed/activated和其它ABI/CRUD继续；不缩减goal。无commit/子代理/Frida/debugger/hook/输入模拟/raw模型写。

**当前进展：mock Note合同修正＋Mixer/bounced STATIC admission**。本轮progress，完整goal active，无commit/子代理。目标attachment已重新读。mock-note-contract-v1/before-v1 21项；build-inputs-v2 86项。mock public factory现pitch60/time0/empty text，parent成员关系与reset所有权分开；typed registry、detached配置不记history、integer pitch、actual-parent、signed排序、保存原位置及全值的集合history。内存仍reset-owned，不冒充native删除/重建或session/observer/dirty/tie语义。test_mock_note_contract编译真实mock并加入required runner；public header/test_mock输出同步范围。

contract-before-v1旧duration断言terminal3221226505，after-v1/v2 terminal0；sdk-build-v1 **39156 terminal1**因旧HTTPfixture期望60.5原样读回，和既有official/C整数转换相悖。修fixture期望及新note_index initializer警告后，sdk-build-v2 **85509 terminal0**，完整required回归/HTTP6测试通过；unused registry_remove_note旧警告仍在。verification-v1工具错误用ar p，当前Windows stdout把LF转CRLF，COFF损坏；原件保留，ar x文件提取的verification-v2 **174检查**terminal0，actual mock archive member与frozen源码重编译逐字节一致。十个raw live members未变，整个.a仅header时间字段39字节变更；adapter DLL不变，public声明/mock PE exports-import集合保持。无新部署、重启或host API调用。

新mixer-setters-v1/before-v1 18项；IDA static-v1..v5 **20whole函数/7段表**，注册BA7DD0/BAA920 literal/table/F360E0连回五个arity1/VOID BODY。四Mixer setter使用C11CF0 snapshot208B到+C8，C11B30(history1)分发gain/pan/FX、mute/solo、metadata变化事件并构造488B14159DE38 action，new+48/old+118；C14760 undo old/C14670 redo new，commit0。C0BE50复制标量/FX并管理String+50。static-v3九word范围含两邻接word，不是九个action slots；static-v4精确七槽。bounced只changed byte+48通知，无Mixer action。NaN按COMISD/JA/MINSD指令分析，不能用decompiler比较推断；本批不试host NaN。

共享GUI HostSetter仍缺adjusted Mixer full-span/pending+C8 guard；mute/solo Track→Mixer跨dispatch；bounced的通用undo boundary与nonundoable官方行为待裁决。**这些路径未修，不执行来试错**。layout/consumers旁注STATIC，新增unused SV_MIXER_FIELD_UNDO_STATE=C8，375原宏保持、现376，consumer/public execution tokens未改。static-replay-v1 **88检查**terminal0；10IDA notes追加后MCP保存10/10回读，checkpoint-v1，最新IDB **6d748844979e98c7c08d0a3845f83894770f9ed0163ad1d6bc95a40e01d16511**，input仍a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3。两个batch review.md保留完整证据链；最终final-sources-v1及mock verification-v3/mixer static-replay-v2见实际终态。

本轮未新核实live PID/fixture/loaded DLL；最后owned77388及77760808…身份在下方Note batch，只可作线索，下一次live需重核。所有已知build/mock测试句柄终态，未启动native helper。**下一动作**：修Mixer/Track共同GUI setter owner、span/pending和typed拒绝/session/首错，再production回归、build/owned deploy、actual C gain/pan/mute/solo和nonundoable bounced/equal/refusal/history/FX及全内容恢复。cold Note后直接add、真实pending/stale/foreign、全部边界/atomic/audio、真实installed/activated和其它ABI/CRUD继续，全goal不收缩。

**当前补证终态：Note cold factory已实机通过**。native-build-v3 **88527 terminal0**，cold-live-v1 **70332 terminal0**，3native/7RPC/192checks、0集合修改；通过现有controller新增 `--cold-factory-only` 和仅SV_PROBE_NOTES helper分支：initial snapshot之后session_end，再GUI54176观env=NULL，worker直接sv_note_create，不经root/model getter；观env非NULL且+8等于原history document、implicit inactive，默认Note正确，discard返回0/NULL env。完整captured content/history保持，最后root读可重新begin，之后明确finish/inactive、10秒存活。cold-module-audit-v1记录同 **77388/2026-10-19T01:38:20.0226120Z**、无probe模块。未重建／部署产品DLL，仍77760808…。

live-replay-v2 terminal0 **37491检查**独立重放live-v2矩阵和cold；旧matrix tool以final-implementation-v1的manifest冻结hash核对，cold tool与当前扩展版本一致。未重复集合修改矩阵。3cold IDA notes追加、保存3/3回读，checkpoint-v4，最新IDB **0cc74950163b79e62e045cb83f65aa0e46e3f656be9a4bc494961c7cda6ca8dc**，input SHA仍a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3。旧checkpoint-v3为历史。第一次扩展helper的apply_patch因空行上下文不符被拒绝，无文件/宿主变更，修正patch后build通过。

final-implementation-v1／implementation-replay-v2已经terminal0（125来源/189检查），为cold之前成功检查点；当前最终来源和检查为 **final-implementation-v2／implementation-replay-v3**，看实际report终态。后续不因纯注释再build/deploy。没有已知pending build/native/driver句柄；完整goal active。**下一动作改为mock Note合同复核**（defaults/detached/sort/delete/history），先看实际实现及public contract／既有测试，再决定修复；cold factory后直接add、真实pending/foreign/stale/同key/极值/atomic/audio、真实inventory和其它ABI/CRUD继续。下文“下一步cold”是本补证前历史，不再重复。

最新 **note-collection-setters-v1 / C implementation + LIVE closeout**：本轮progress，完整goal active，无commit／子代理。前轮仅整理prompt属no-progress，本轮重新读attachment和实际来源，核实旧failure、清理宿主、修控制器、重跑矩阵与独立回放，并完成全读取恢复。下面STATIC/UNFIXED记录仅为历史，不能据此执行旧消费者。

Note factory已移至sv_track.c共享Note/Track owner，GUI官方factory／typed owned wrapper／隐式finish后publish，finish保留、成功add转交、end/open/error在env release前清理。add/remove由sv_access.c委托共享GUI HostSetter，同callback typed/adjusted Group/Note、pending/count/detached/bounds、call-local双shell、NUMBER index/VOID及INT64(index+1)，复用session/history/首错。before59／build-input117，regressions-v2 **99561 terminal0**，SDK build-v1 **63122 terminal0**，adapter build-v1 **22454 terminal0**，10 frozen objects/archive一致；375宏/public/PE exports-import集合保持。mock Note简化语义仍缺，不能称parity。

当前最近核实自有 **PID77388**，创建 **2026-10-19T01:38:20.0226120Z**，EXE `C:\Program Files\Synthesizer V Studio 2 Pro\synthv-studio.exe`；ownership=`captures/revalidation-20261018/note-collection-setters-v1/deployment-v1/report.json`，部署session54654 terminal0，旧69868已退出，DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP。DLL **77760808db0a5b7c99ab955ddc75be84c365a151629c19aa1249929506053c2f**；加载同deployment目录fixture/Sample Project.svp，source/copy SHA **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**。继续前重核mutable身份，勿沿用下方旧69868/DLLc82e。

live-v1 session27718 terminal1／cleanup_failed原件保留，pending_remote_completion=false；discard返回0且activeAfterCall=false，after snapshot先root getter lazy begin/wire而active=true；FX也可cold begin但不是首触发。现控制器最后读后观察／finish／inactive，未修改Note产品凑断言。cleanup-live-v1 **91799 terminal0**，2native读/finish、0模型变更，全部内容／inactive／存活通过。本轮identity-readonly-v2 **33670 terminal0**亦核对同PID/DLL。缺link-only stubs、冻结工具SyntaxError及小型工具查询错误均见implementation-v1.md，不覆盖失败。

live-v2 **36235 terminal0**：**33native／3490RPC／6changes／16history／8refusals**，非空组首中末删除、非空／空main排序add、sole-child删除后历史和撤销add，Unicode文本及其它捕获Note/voice/descriptor/Mixer-FX保持，typed/index拒绝、显隐session/cursor/dirty、32whole loaded ranges正确。live-replay-v1 terminal0 **35185检查**独立file/raw/C/official handle/历史重建，工具不导入控制器expected。

restored-content-v1 **52386 terminal0**（4907RPC/3770）；restored-curves-v1 **60325 terminal0**（2006RPC/1318，351type/mode/列表84点，pure bridge，无native definition表重证）；restored-voices-v1 **27317 terminal0**（3native/176RPC/513，42full voices/modes）。最终inactive、10秒存活、无probe、source/copy保持；没有已知pending remote/build/driver句柄。

6live IDA notes checkpoint-v3保存6/6读回，最新IDB **1c15d180ff7892fcd253b099d20e6e8f94206f5fb8f0a78ff99df94d1adf952c**，input仍a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3；旧17static＋4implementation notes保留。layout／实际消费者与public session读副作用说明已同步。最终final-implementation-v1／implementation-replay-v2查看实际终态；其后仅comment/docs/tools，不重复重建部署。

本段原下一动作cold factory已由页首补证关闭；cold之后直接add未覆盖。继续裁决mock Note defaults/detached/sort/delete/history合同与其它ABI。真实pending/foreign/stale、同sort key、极值/失败分配/atomic/audio、真实installed/activated及剩余ABI/CRUD仍未完成。全goal active。

最新 **note-collection-setters-v1 / STATIC admission, public create/add/remove UNFIXED**：progress，完整goal active，无commit／子代理。已读目标attachment及current来源，before-v1保留55份。static-v1..v7 **33whole函数／7段表范围**匹配input，注册函数BB2B40的literal／table／F360E0与closure独立连回：add14159C0A0→B8CCD0→BB0CE0／NUMBER，remove14159A7A0→B8CD80→BB0A40／VOID，arity1。static-replay-v3 terminal0 **194检查**，含direct-call/RIP注册目标／375宏和public产品tokens保持；v1仅table count工具预期8而实际7失败保留。

新事实：add要求typed detached Note（primary slot1 D9B110：+28NULL），core C12840有效int32(Group*,Note** consumed,int32 insertion,uint8 history)，清holder，负index排序onset／duration而非append。remove core C12660 ignored-return(Group*,int32 index,uint8 history)，先记录392B773750动作，移除／事件后Note deleting-dtor flags1；action14159DAF0 first-skip，undo／redo以snapshot新建138B Note重插／删除、history0。**旧Note pointer不能跨移除／undo沿用**。文件标签pointCollectionActionCtor实际Note动作；noteGetIndex实际BE93F0 nested-child查询0/-1，非Group成员index；原件保留，IDA明确纠正。详见batch review-v1.md。

17IDA函数注释保留旧文追加／MCP保存17/17读回，ida-checkpoint-v1，当前IDB **f39ede6520ae9b7769759a59796e9876e6241bb559d1b9dd9e13091911c0c4b7**，input仍a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3。layout两core／ctor／size／provider和实际消费者旁注标STATIC/UNFIXED，增加3unused有效typedef；无产品行为修复、重建／部署／重载／native探针／宿主修改。

本轮identity-readonly-v1已terminal0：仍owned **PID69868**，CIM **2026-10-19T01:02:00.3439350Z**，local／installed DLL **c82e2cbd28d006eeaaaeb0398f8224412c5508bc97112c15966535425c8b94fb**；session inactive commits53，10秒listener保持。ownership仍automation-setters-v1/deployment-v1/report.json。只status/ping，**没有重证loaded fixture／model／loaded code**；后续实机仍重核这些mutable状态。native-regressions-v1 **session5941 terminal0**，完整离线回归通过，原mock警告保留。公共/core guard及定向whitespace通过。没有pending build/native/driver句柄。

**下一动作**：实现Note factory owner＋GUI official add/remove。sv_access.c create仍caller线程raw new/ctor，无wrapper owner/discard；add/remove仍caller直接core，缺typed detached、同GUI bounds／pending／session owner。不得执行旧路径。应扩展已有factory生命周期和GUI setter／双对象call-local wrapper，处理NUMBER index／VOID、所有权转移与失败首错；补production边界测试／required build／冻结archive来源，再exact-owned部署、真正C样本排序新增／首中末-last删除／拒绝／显隐session／undo-redo-undo／独立完整恢复。真实inventory、其它ABI/CRUD、pending/overlay/arbitrary stale/foreign/detached、audio仍未完成。

最新 **automation-setters-v1 / IMPLEMENTED + C LIVE / restore closeout**：progress，完整goal active，无commit/子代理。上一turn是STATIC+read progress；本轮before140/build-inputs146。add/remove已修复到共享GUI HostSetter：adjusted Automation/actual parent+pending/三staging guard、owned official definition动态范围原double先验、同callback public index→signed blick、BOOL false accepted、session/history/首错。mock signed排序/float/upsert/typed删除。374原宏保持＋SV_AUTO_ACCESS_BYTES90h，总375；public头tokens、实际PE exports/import集合保持。旧unfixed说明均为历史。

regressions-v1因新alias测试漏初始化vtable导致2失败，原件留存，修fixture。regressions-v2 **72499 terminal0**，SDK build-v1 **11167 terminal0**（含required regressions），adapter build-v1 **20333 terminal0**；六frozen编译对象与actual archive一致。native-build-v1 **87453 terminal0**，可选Automation helper复用production thunk/table解析owned raw curve，实际C exports写/读，GUI释放本DLL key cache后卸载；synthetic-transport-v1通过，不是宿主ABI证明。

deployment-v1 **82657 terminal0** exact owned15036→新 **PID69868**，CIM **2026-10-19T01:02:00.3439350Z**；本地/安装DLL **c82e2cbd28d006eeaaaeb0398f8224412c5508bc97112c15966535425c8b94fb**，ownership=`captures/revalidation-20261018/automation-setters-v1/deployment-v1/report.json`。当前加载同目录fixture/Sample Project.svp，11轨42Ref；source/copy SHA **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**。继续实机仍重核mutable身份。

live-v1 **9799 terminal0**，**65native/10 changes/14 no-op/30 history/9 refuses**：非空库组mouth新负key/upsert/首中末删除，空main pitch>2^53/loudness与mouth端点；actual C目标点集＋40official列表/独立file-float、cursor/dirty/显隐session、其它捕获Note/voice/Mixer-FX正确；29whole loaded native ranges一致。9拒绝含NULL/wrong type/NaN/Inf/原double刚越界/负-atcount-INTMAX。独立sdk-replay-v1 **4462检查**terminal0。

restored-curves-v1 **15807 terminal0**（1951RPC，351 definitions/351列表84点）；restored-content-v1 **90970 terminal0**（4907RPC/3770）；restored-voices-v1 **40042 terminal0**（3native/176RPC/518，42full voices/modes），均原样fixture、inactive、10秒存活，无probe。restoration-replay-v1 **21462检查**独立重建曲线/voice，重算existing content比较/raw envelopes，不扩大为所有content字段新oracle。无pending native/driver/build句柄。

7实现notes checkpoint-v2/3live notes checkpoint-v3均MCP保存读回；最新IDB **94c54077806b3c9eabb214f3861c31732851ddf0e986805e07deb7284ebf8c3c**，input仍a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3。旁注同步，sdk-replay-v2 **4506**包含current-vs-compiled tokens/public PE/375宏/saved checkpoint/restore。最终final-implementation-v1／sdk-replay-v3须看实际终态；后续只是comment/docs/tools，无需重build/deploy。

**下一动作**：`sv_access.c`的sv_note_group_add_note/remove_note仍caller线程直接core（add caller读指针/签名、remove先direct count），先核对官方NoteGroup.add/removeNote closure/core、接收对象/actual membership/ownership/unfinished guard/GUI/session/action通知，修复准入后才实机试验；不得执行旧路径。Automation真实pending/overlay/refusal、cold/all domains/INT64极值、range/removeAll、arbitrary stale/foreign/detached、live atomic/audio；真实installed/activated和其它ABI/CRUD全目标仍未完成。

最新 **automation-setters-v1 / STATIC admission + LIVE read closeout**：progress，完整goal active，无commit／子代理。上一turn只交goal prompt属no-progress；本轮读attachment、current源码/skills/IDA，沿用before128，静态累计20whole函数＋4closure/1action表匹配unpacked字节。public add caller-thread direct core、remove UNSUPPORTED、shared HostSetter Automation BOOL分类仍未修；未在host执行旧路径。

新事实：BB7730 add经INT64/DOUBLE→float XMM2/R9B1进BE40C0，返回BOOL；BE1900回新增key数，existing update可改值/记历史但false。signed blick、native definition钳位、NaN不拒绝、equal no-op无event/action。BB7470 remove单参INT64 blick→BE2F30→BE1540，不是point object；双参 `[begin,max(begin,end))`→BE3D80。104B C17830 action new+48/old+58，14159DEE8 slot1 D9A530 skip-first→slot6 C13750 redo，slot2 C139D0 undo。clear仅base，official removeAll返回VOID。详见本批review-v1.md，STATIC不等于C setter实机通过。

definitions-live-v1 **session60918 terminal0**：1951raw RPC／351 definition与独立RPM11行table一致（9种sample类型各39）／351点列表84点与文件一致，20whole loaded ranges匹配。重核owned **PID15036**，CIM2026-10-19T00:34:18.282378Z，DLL **9bc0a6a1cd2b9ff7eaf4980f097789f750b8a41ffbc730fa69798e073fbfd103**，ownership仍database-setters-v1/deployment-v1/report.json；加载同目录fixture，source/copy SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。inactive commits25前后保持、handles释放、10秒存活；未helper注入/hook/模型写/Lua eval/重载。没有pending native/driver/build句柄。

static-replay-v2 terminal0 **8814 assertions**独立raw/file/table/路由和静态bytes；v1仅macro replacement尾空白误判工具失败，原件保持。374宏值／公共ABI和实际执行tokens保持，产品只旁注＋unused effective add typedef。12IDA注释保存12/12读回，ida-checkpoint-v1 当前IDB **08a4b86e2bb0c70077575f77576cc9d6233e0f38f9cfb590cd39015f24d8fa22**，input SHA仍a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3。最终final-static-v1／static-replay-v3查实际终态；C/C++ header/guard/工具检查为comment/typedef阶段，不冒充构建部署或setter证明。

**下一动作**：核对Automation actual parent/pending/overlay静态ABI；freeze实现输入后repair add/remove至共享GUI/session owner。官方getDefinition四字段及ownership读取已证9 sample类型，应用finite/dynamic range拒绝；public remove(index)必须在同一callback经official get_point解析blick。补BOOL分类false-not-failure、owned结果清理/首错；production-owner/mock tests、SDK/adapter build、exact-owned部署、真正C新增/改值/no-op/排序index删除/拒绝/显隐session/undo redo/完整恢复。ID9/10 getter、临时态／极值／任意lifetime、真实installed/activated及其它ABI/CRUD继续，全目标不收缩。

最新 **database-setters-v1 / implementation + C live closeout**：progress，完整goal active，无commit／子代理。旧STATIC/unfixed段落为历史，不执行旧消费者来试错。public Ref/Track数据库setter现委托同一GUI HostSetter，caller copy／boundedNUL／UTF8先验，GUI内Track→mainRef／typed Ref／实际parent-pending、cold env wiring、session owner和history；七owned native Strings在所有SDK可失败步骤后构造并交C0F490消费。mock保留全部caller字段。layout有效ignored-return签名集中，373旧宏保留＋SV_REF_FIELD_DATABASE=80h至374；公共函数／结构tokens和PE exports/import集合保持。

implementation-before-v1 **118份**／build-inputs-v1 **121份**，regressions-v2(session21484)、SDK build-v1(31606)、adapter build-v1(55711)均terminal0；五个冻结源码对象与actual archive一致。regressions-v1误以-Werror编译整个legacy mock被既有警告阻止，原失败留存，mock对象用生产flags、新测试仍strict。native-build-v1为实际helper。deployment-v1 session86012 terminal0只替换owned79636，新自有 **PID15036**，启动 **2026-10-19T00:34:18.282378Z**，DLL **9bc0a6a1cd2b9ff7eaf4980f097789f750b8a41ffbc730fa69798e073fbfd103**。ownership=`captures/revalidation-20261018/database-setters-v1/deployment-v1/report.json`；当前内部加载同目录fixture/Sample Project.svp，11轨42Ref，源副本SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。继续实机先重核身份。

live-v1 session33568 **terminal0**，797checks／45native：4实际C Track/main/extra1/2绑定、8equal no-op、12undo/redo/undo、20NULL/type／七字段unterminated-invalidUTF8拒绝；raw local/effective与其它捕获Note／voice／Mixer-FX保持，caller256B返回后覆写dd，11loaded whole ranges。sdk-replay-v1 terminal0 **2480项**按raw/file独立重建。restored-voices-v1 session48815 terminal0，3native／176RPC／513checks，全部42官方voice含mode字典与文件正确，inactive／10秒存活／无probe／源copy不变；sdk-replay-v2 terminal0 **3001检查**。没有pending native／driver／build句柄。

3实现／live IDA注释保存3/3读回，ida-notes-v2／ida-checkpoint-v2，当前IDB **9dedb16730e0ad9cbea9e6648c4cc1443c27ce3aee19cf1326a8eb059fdd56ed**，input仍a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3。旁注／公合同／失败记录／三台账已更新；后续只有注释／工具收尾，无需重建部署。最终final-implementation-v1／sdk-replay-v3包含当前来源和saved checkpoint，以实际report终态为准。

下一项：Automation增删改的静态准入。sv_live.c的sv_automation_add_point当前直接在caller线程调用SV_VA_AUTO_ADD_NATIVE，remove_point仍UNSUPPORTED；先核对官方closure／core签名／index-vs-blick／GUI／owned args／transaction与已证读取，再修复，不运行旧可疑路径。数据库full native empty-name／override-only、forward mode树、全UTF8／arbitrary pending/stale/foreign/detached／逐atomic refs／可听合成、真实installed/activated inventory和其它ABI/CRUD仍未完成，完整goal保持active。

最新 **database-setters-v1 / STATIC ownership-history, consumer defects unfixed**：progress，完整goal active，无commit／子代理。前批voice-setters final-sources-v2 **72份**／sdk-replay-v3 terminal0 **3140检查**（raw matrix＋restored42 voice＋5saved IDA＋来源）；本轮后续只静态／旁注／台账，旧报告IDB hash是其历史时点，不强制当前IDB等于旧值。

新batch `captures/revalidation-20261018/database-setters-v1/`，before-v1 **76份**。IDA static-v1 8whole bodies／表4槽，static-v2 D9A530／表7槽。C0F490输入Ref*／7owned String slots／R8B byte；四UI call前mov r8b,1，旧pointer mode注释被否定。equal分支也tail-consume7。changed构造184B独立action（old+48/new+80/skip-first byte+40），assign Ref+80／136B event／D9B120／release。action slot1 D9A530首次skip后slot6 C144E0 NEW为redo；slot2 C145B0 OLD为undo。static-v1 Undo/Perform文件名倒置，原wrapper.py与JSON保存、旁注明确纠正。setter返回ignored，继承double未证。

**待修源码**：sv_live.c public Ref setter caller线程读模型且七固定字符串无bounded terminator，bind_main不做GUI RTTI／parent／pending，Track先callback取mainRef再另bind；mock只按name选donor后覆盖其它六field，合同待裁决。没有新数据库绑定／host操作／构建／部署／重启；产品仅comment变更、373宏值／tokens／DLL/archive保持。static-replay-v1 lock dec vs实际xadd断言错误、v2去注释后找namespace导致截取过宽，原失败留存；v3 terminal0 **177检查**，state passed_static_with_unfixed_consumer_defects。7IDA注释保存7/7读回：ida-notes-v1／ida-checkpoint-v1，当前IDB **bc429ad766c8e14c2a8c075af516718592e68c311df869f163bde4c4e3d268e9**。input仍a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3。

final-sources-v1 **83份**／static-replay-v4 terminal0 **261检查**，含来源＋保存checkpoint；本段终态记录后再冻结final-sources-v2／static-replay-v5，以实际report终态为准。没有已知pending build/native/driver句柄；最近真正native操作restored-voices-v1 session9011已terminal0。宿主最后核实79636（下方voice部署身份），inactive、源副本保持；继续前重核实时ownership。下一步优先修复绑定caller-data有界UTF8、GUI typed Track/Ref同callback及parent/pending/session owner，集中layout有效ignored-return签名；补isolated错误清理，再build/deploy/实际C donor main/extra／no-op／拒绝／undo/redo／完整恢复。不要直接执行旧缺陷路径。全goal的inventory／其它ABI/CRUD依旧未完成。

最新 **voice-setters-v1 / independent implementation closeout**：progress，完整goal active，无commit／子代理。已移除声学raw写，复用GUI setter owner和官方setVoice closure，输入为固定scalar稀疏字典；共享range合同、caller copy、Track/Ref RTTI/identity/pending/session。regressions-v4(session37004)、SDK build-v1(17171)、adapter build-v1(28390)均terminal0，五个冻结源码/archive对象一致。build-inputs-v1保存60份；随后只有旁注／文档／工具修改，不因这些重建。

当前新自有 **PID79636**，CIM开始 **2026-10-19T00:07:33.6290810Z**，DLL **8940e60f16336e28d573870f5c3393d9b4b25239cf551b85186244080c8e158d**；ownership=`captures/revalidation-20261018/voice-setters-v1/deployment-v1/report.json`，原样11轨副本/源SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。旧55992已由精确ownership工具终止，新deployment session30325 terminal0。native-build-v2是实际helper。

live-v1/session24465 terminal1为**工具mask预期错误**：0x20是Singers，工具错当Consonant。产品始终用命名常量；实际only Singers1→2，afterSdk相符，8项独立mask-oracle-failure-v1通过；失败原件/完整内部恢复/inactive/存活/无probe保持。controller/verifier已修映射，未重建部署。**live-v2 session37388已terminal0**，本轮检查原始report为passed／1124checks／70native steps；无pending remote，不重跑。14成功写／42history／13拒绝／14 official sparse读。静态input新增4函数whole bytes，701470 load对象、7FD550 loadint、7FD810 loaddouble，EEE270 intern两分支独立owner。

本轮sdk-replay-v1 terminal0 **2561项**。然后以同PID／DLL／fixture运行只读restored-voices-v1（未传sdk-voice或exercise-retention），session9011 terminal0：3native／176RPC／513checks，完整42官方voice含mode dictionaries与文件一致，最后inactive、10秒存活、无probe，源副本SHA保持。sdk-replay-v2 terminal0 **3067项**，独立重算raw mask transitions／拒绝／history，完整final reader路由及8setter／5reader whole loaded ranges、build来源／373宏／实际exports。没有新部署／重启或写入矩阵。

5条IDA实现注释保存并5/5读回，ida-notes-v2／ida-checkpoint-v2，当前IDB SHA **0f45293ce6c210ea0105b31ec8d37798be88fbfa084fd151f7602acbcebd2f26**，input仍a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3。旁注／public合同／失败说明／三台账已更新；旧UNFIXED描述仅为历史。最终final-sources-v2／sdk-replay-v3为收尾输出，须看实际终态。本轮没有已知pending native／driver句柄。

下一步数据库绑定setter准入复核：从sv_scalar_setters.cpp的bind_main／sv_live.c及layout SV_VA_REF_SET_DB_DESC入手，先核对typed receiver／parent／pending／七String ownership与官方setDatabase路径、事务通知；不直接调用未证ABI。真实installed／activated非空items、其它CRUD／临时态／stale／foreign和generic输入仍未完成。完整goal保持active。

最新检查点 **voice-setters-v1 / STATIC legacy acoustic path failed, unfixed**（2026-10-18）：progress，完整goal active，无commit／子代理。前半轮project-singers最终final-sources-v1 **111份**／fixed-replay-v4 terminal0 **574项/0缺陷**。随后开始声学写入准入静态复核，before22项，IDA MCP4whole-body函数+closure3槽，static-replay-v1 **67项通过**。没有新host调用/构建/部署/重启或业务修改；最后实机仍本轮fixed-live-v2 **PID55992/GUI55628**、inactive、10秒存活/无probe、11轨原样副本，DLL9e48894458914eb3284e10a63950b59a6f3cc6aead7bbc584db4df96b6377fc1。继续前重核身份，下面project-singers ownership仍适用。

141599AC0 slot2实际B8DB40→RCX+=8→BAB510 BODY；初次提取文件名refSetVoiceInvoker错误标签保留，不修改生成证据。BAB510 typed Track parent、+618 pending guard、C118F0实际Ref索引、C10350准备、按存在键更新、**C0CD60(Ref,byte1) BEFORE C0F780(track,index,-1,1)**。C118F0：main byte+50非零为0，否则+28 index-provider slot4+1，NULL为0；+28不是Track。C0CD60创建32B事件/比较Ref+210 snapshot/发布D9B120，return ignored，旧double反编译类型不可信。

当前host_set_voice_params **FAILED/未修复**：Ref-3F0、固定0、8raw字段写、提交后把Group传给Note dirty；public模型验证在GUI前。不要执行此旧算法来“验证”。官方spacing有限路径0.5..2与旧public/SDK0..1矛盾，consonant0..2，first-five直接float写；NaN/Inf需按COMISS/MINSS证据裁决。singers分支有manager/forced1逻辑，不能裸写替代。已在layout、public注释、live/CPP实际消费点标注，**没有行为修复**。

373宏值/产品非注释tokens/DLL/archive保持。4条IDA注释MCP保存4/4读回，checkpoint-v1 IDB **d172511871d29f23605f47d293c555458e0827452082b9be609693d40c06735f**。前批84d6...为历史成功时点，不用旧current-IDB等值检查推翻旧证据。最终本批final-sources-v1/static-replay-v2，继续前查真实终态；review-v1.md记完整证据及未覆盖。没有已知pending tool/native handle。

下一动作：先核验scalar-only call-local普通DynamicObject稀疏输入的完整借用/retain/escape路径，再复用host_set_values及生成NoteGroupReference.setVoice closure，替换旧raw算法。输入shell可能可复用SvThunkRawWrapper/SvThunkEntry与intern owner，但**尚未证明**，不能直接实机试探；不要全量getVoice回填丢NaN/metadata，不要改文件或用unsupported冒充完成。之后离线/构建/部署/真正C setter含extraRef、拒绝、session、undo/redo/恢复。真实inventory/activation与其它ABI/CRUD/ownership目标继续。

最新检查点 **project-singers-v1 / deployed public C queries + wire**（2026-10-18）：progress，完整goal active，无commit／子代理。上一goal turn只交付prompt属no-progress；本轮读取attachment及当前worktree/进程，继续已构建但未部署批次，未重复构建。旧PID49876及旧DLL a319...以下仅历史。

当前自有 **PID55992**，CIM开始 **2026-10-18T23:44:39.8960270Z**，EXE C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe；ownership=`captures/revalidation-20261018/project-singers-v1/deployment-v1/report.json`。本地/安装DLL **9e48894458914eb3284e10a63950b59a6f3cc6aead7bbc584db4df96b6377fc1**，内部加载该deployment/fixture/Sample Project.svp，11轨；source/copy SHA **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**。继续实机前仍重核mutable身份。deployment session11110、fixed-live-v1 session79433、fixed-live-v2 session25125均terminal；v2退出0/末尾inactive/10秒存活/无probe。没有已知pending remote步骤。

本批before86，build-inputs99，部署前99全匹配。baseline实机/独立重放复现5个decorated误接受和installed伪列表，共6缺陷。新shared collector通过公共SDK扫所有main/extra Refs、精确去重/首项保留/动态容量；live单GUI snapshot，count/scan typed负错误、scan失败不写，validity仅exact工程名；mock共享聚合并保留显式模拟catalogue。shared yyjson list无fixed16，installed alias现-32006/sdkCode-6，而真实installed/activated仍未实现。公开签名/record布局/PE159 adapter与137 mock导出集合保持。

完整regressions-v3/session93666、SDK build-v2/session40508、adapter build-v1/session7616已terminal0；build-equivalence-v2两对象与archive一致，v1 ar stdout LF→CRLF误差保留。fixed-live-v1因为cold root getter建active而前置失败，steps空；v2显式单独C finish并验证后开始read。native-build-v2为实际helper；78控制器checks/6RPC/1native只读、worker==GUI，42个256B有效描述/5名称与文件一致，容量1:-7且canary，8/16/64:5且unused不变，invalid:-2/-3/-3，exact/decorated正确；源副本不改。独立fixed-replay-v3 **462项通过**，包括捕获的11轨/42Ref/七Note字段保持、15loaded范围、raw/wire/来源/清理。20 extra-only/增长失败/转义等为isolated，不冒充实机>16覆盖。

373宏保持，resolver及public/live旁注已补；live AGENTS旧static installed表/fallback主张修正，操作约束保留。新增1IDA注释MCP保存/1读回，IDB **84d6b44b410d54bdd921091c6e018099bc35fa79165010585222125c73c1ecc7**。ida-notes-v1长行被截断，已精确恢复旧comment后以v2短注释重写；失败和其他工具错误见failures-v1.md。最终来源/完整重放为final-sources-v1/fixed-replay-v4，继续前查其真实终态。之后只改注释/文档/核验工具，不为此重建部署。

下一项继续真实inventory/activation来源/非空元素与声学setter/其它ABI读取CRUD/临时态/ownership，不能把unsupported当实现。当前空manager/products不等于零安装，不能读解密授权cache或调用refresh/initializer制造非空；禁止Frida/debugger/hook、输入模拟、raw模型写、singer/recovery文件patch。

最新检查点 **voice-registry-publish-v1 / publication STATIC + raw-state LIVE**（2026-10-18）：progress，完整goal active，无commit／子代理。前一goal turn为progress（77 final sources／static-replay-v2 243项），本轮读取目标及报告后保留新before77份。当前所有build/test/native sessions terminal，无pending handle。

同自有PID49876／GUI38396，CIM2026-10-18T22:46:40.80915Z，ownership仍voice-c-v1/deployment-v1/report.json。DLL本地／安装a3195a5dd459fdaa3d45d94459cfbc7b00c91243b4d2dad51576f72babb881e5，11轨原样副本、source/copy SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098不变，inactive、10秒存活、无probe模块。host-check-v1 15项；最终live-v2（session50599 terminal0）重新检查身份／cleanup。没有产品构建部署重启／模型写。

新静态7函数、5response key literal：AF7290解析status/data/product/license_type/valid_to并构造280B产品记录；AF7070 context输入仍部分核验。AEDBA0 parsed status200后把records交732E80 deep-copy replacement到registry+A8（提取标签ArraySwap错误，不交换source header），再经registry+C8 listener list/7269F0/736AC0 slot+10，与前批manager+8/718420减8接AA6FE0链相连。AE1210 reset会写phase+60=0、写session cache且通知，未调用。没有读／解密实际授权内容或发请求。

layout只新增2诊断字段phase+60／timerGate+90，371→373旧值保持，无production消费者；产品tokens/DLL/archive不变。native helper扩展可选registryState，仅RPM字段；raw signed phase不臆造enum，byte只canonical0/1。新range上限32段，每段仍<65536。native-build-v1只构建未实机；预检range15限制后v2用于live-v1。live-v1把gate误名requestInFlight，纠正为timerGate后native-build-v3／synthetic-test-v2通过，live-v2重采集：75检查／1native只读两快照／3RPC／24loaded code/string ranges一致。phase0/raw00000000，gatefalse/raw00，空headers保持。AE1570 phase0跳过其phase请求分支，不能反推账户／激活／启动历史／空因。失败与纠正记录failures-v1.md；隔离transport用v2，v3实际load/run/unload终态通过。

replay-v1 **10818项** passed_with_unresolved_inventory，complete_inventory_verified=false，反例217项/6DNNI/3版本目录/5绑定保持。最终sources/replay为final-sources-v2／replay-v2，查终态报告（v1保留为收尾token检查细化前来源）。共享verifier新增--registry-publish，复用原文件oracle／native／provenance核对，publication-specific checks在tools/verify_voice_registry_publish.py。synthetic归档SHA保留，当前源码用去注释tokens比较，不能因补LIVE旁注误报构建来源变化。7IDA追加MCP保存7/7读回，IDB **977dc9d1e0f571d01e9fdc4a497b629a06d504929629a894501fca105cf24a37**；旧checkpoint哈希仅历史，不回滚当前IDB。

下一项已核对当前源码：sv_singers_get_project_count→scratch16；scan_project只扫Track mainRef并按name去重，max后截断；is_voice_valid只扫8且substring可接受非exact名称。这些是project绑定API，当前没有skill声称的固定installed表／count fallback，旧文档主张不能覆盖源码。先以示例全Ref文件oracle对实际C查询取证，再修正已证明错误；不得把project枚举当真实installed/activated。inventory非空item／activation与其它ABI/CRUD/临时态/ownership缺口继续，不缩小完整目标。

最新检查点 **voice-registry-source-v1 / STATIC source boundaries**（2026-10-18）：progress，完整goal active，无commit／子代理。前半轮完成inventory-live失败记录／三台账／71 final sources，replay-v4 **10764项**终态passed_with_unresolved_inventory。随后保存新batch before71份、10函数whole bytes，新4个无production消费者的STATIC宏367→371，产品tokens／DLL/archive保持，无产品构建部署重启／native调用。

新证据：source-static-v1（7函数），callbacks-static-v1（timer1），state-static-v1（2），独立static-replay-v1 **166项通过**。AFCA20传registry+68,+30,+A8给AF55F0；restore可经AF5E80/717550解析追加280B product records，只有第三参数非NULL。AE6C80 timer第三参数为NULL，不会经该optional输出重建products；timer可分配+100对象并进AE1570状态机／AE5E00 token-refresh请求。AF2640=String+30非空且now_ms>int64(+40)-60000，仅session时间状态，不是per-voice activation。A8CCD0 path可能创建目录，没有调用或读取／解密session文件。AE9020/B033C0是dialogs/owned参数cleanup的download completion，不能当readonly。

AB1360在manager+8安装secondary14158F160并注册至registry+C8，其slot2(14158F170)=718420，RCX减8后跳AA6FE0。layout旁注已写effective this及未覆盖return/ownership。探索性raw表窗口不等于slot数；limited windows及secondary3项另留，见limits-v1.md。10条IDA注释MCP保存10/10读回，checkpoint-v1 IDB **dab17d245cc5a3dc3a0efc0cff3ae07e94c6c907dfda94d12e947f1d38af525b**。之前checkpoint的IDB hash只是历史时点，不要让旧verifier当前IDB等值失败推翻已完成重放。

最终来源／重放为本批final-sources-v1／static-replay-v2，查report终态；当前无pending process/tool session。最后实机观察仍本轮前段inventory-live/host-check-v1 15项（同自有49876／11轨／inactive／无probe／源副本hash不变）；之后仅静态，继续实机前重新核对身份。

下一步：沿正常host products数组写入／异步通知发布追踪真正来源，不调用已证明会刷新／分配／发请求的timer或session restore去制造非空。当前空registry的实际原因未证明，不能报告安装数0，也不读／解密授权缓存。真实非空item、物理有效readiness与activation独立来源未闭环；其它ABI读取／CRUD／临时态／ownership目标不变。

最新检查点 **voice-inventory-live-v1 / ROOT-ONLY LIVE + unresolved inventory**（2026-10-18）：progress，完整goal active，无commit／子代理。前一goal turn仅交付prompt，no-progress；本轮重新读取attachment并核对报告／源码／当前宿主，完成上批失败记录与最终来源收尾。旧段落保留为历史；所有已知probe/build/deploy会话terminal，无pending handle。

本轮`voice-inventory-live-v1/host-check-v1.json`只读15项全通过：自有PID49876／GUI38396（GUI为live-v3时点），CIM开始2026-10-18T22:46:40.80915Z，EXE C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe，ownership仍voice-c-v1/deployment-v1/report.json。DLL本地／安装SHA a3195a5dd459fdaa3d45d94459cfbc7b00c91243b4d2dad51576f72babb881e5，加载同deployment/fixture/Sample Project.svp，11轨、inactive、无probe。source/copy SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098不变。没有新宿主重启／产品构建／部署。继续前仍重新检查mutable状态，CIM与native创建时间精度不要跨来源直接比较。

批次before-v1 58份；21新静态函数whole bytes核对。重要纠正：versionReady718330=+34!=0 && +90==0，AAAE70可变metadata初始化缓存+34；AA83F0设置load-failure+90，不能当activation。Native/legacy version vtable为14158F210/14158F420；7182F0是+50 owned String getter（提取标签backendTag误名已注释纠正），实际backend718350返回SVR3。entry+129/+12A是trialable/downloadAvailable。AFC730返回borrowed ProductRecord；productRegistry vtable141592E80。宿主A8E0A0/A8DCF0 path helpers可能建目录，没有调用。

最终native-build-v4／live-v3：1native只读、两GUI38396快照、3readonly RPC、66控制器checks，15loaded完整函数／字面串字节一致；实际WinAPI import确认，manager锁取得并释放。manager/versions/products/catalogue全0，三份Array raw16B全零。按相同OS folder API(create=FALSE)＋native三字面串推导目录，bounded stat217项、3version folders/6非空DNNI（不解析m／授权缓存）。工程5种命名绑定。**空registry不是零安装证明，文件存在不是有效加载或激活证明；entry/version/product非空分支仅STATIC/isolated**。没有lazy accessor/refresh/initializer/license调用或模型写。

live-v2控制器绿但replay-v1因productsHeaderHex缺失失败：helper临时key未own，catalogue调用覆盖。key/value双own修复＋actual-helper两次header序列回归后live-v3重采集，失败保留，非宿主故障。replay-v2 10590项、v3 10693项，状态passed_with_unresolved_inventory、complete_inventory_verified=false。`failures-v1.md`补齐；最终`final-sources-v1`／`replay-v4`以实际终态为准。原333宏保留＋34诊断宏到367，无production消费者；3 C/archive对象等价。18IDA注释MCP保存18/18读回，checkpoint-v1 IDB dbe9e9af1fb96e73fd4292e99e75e8f3012aece4fc437122e063684deac6a5f3，input仍a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3。

下一步：追踪正常host注册／product loader／通知初始化为何当前registry空而物理资源存在。先静态核对callers与同步/副作用，不直接调用refresh或initializer制造非空；真实非空item读取、有效物理readiness与activation独立来源仍待完成。其它ABI／CRUD／临时态／ownership完整goal继续。禁止Frida/debugger/hook、输入模拟、raw模型写或歌手／恢复文件patch；不要因工具连接失败推断host crash。

最新检查点 **voice-inventory-v1 / STATIC source investigation**（2026-10-18）：progress，完整goal active，无commit／子代理。前半轮voice-c getter修复部署／实机已收尾：sdk-replay-v2 **60,589项通过**（含64 final sources／2IDA）；随后继续真实音源“查”，保存inventory before-v1 55份。本批只改注释／7个unused STATIC宏，**没有新ABI实机调用、产品重建部署重启**。下方旧“下一步声学setter”已由本段真实inventory读取调查续接。

当前仍自有 **PID49876／GUI38396**，启动CIM **2026-10-18T22:46:40.80915Z**（native StartTime为22:46:40.8091503Z），EXE C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe。ownership仍voice-c-v1/deployment-v1/report.json，DLL本地／安装 **a3195a5dd459fdaa3d45d94459cfbc7b00c91243b4d2dad51576f72babb881e5**；当前该deployment/fixture/Sample Project.svp，source/copy SHA **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**。inventory/host-check-v2.json只读7项全通过，11轨、inactive、无probe。v1失败只是启动时间精度来源和同时加载System32转发模块的错误断言，原件保留，未重启／写模型。

通过IDA MCP提取19函数whole-byte证据，picker-static-v1／manager-static-v1,v2／records-static-v1。**D7CA30不是DB list，而是当前／选中Ref集合**：owner+8B8→array+138/count+144，fallback owner+8B0→currentRef+268；D746D0/C840将其交C13070，D74860按Ref声学字段修改。旧skill／文档“current/default DB”混淆对象层次。managerAccessor7069B0→global **14191CC38**、lazy136B AB1360，可初始化甚至递归NULL。AB0C50锁manager+30，16B shared pairs data+10/count+1C，name+10、preferred version+44/+4C、version pairs+130/+138；输入name/version owners consumed，输出owned pair。70AFD0(manager,out pair,owned desc7,R9b fallback)最后无条件709AF0消费全部7String，不可传borrowed。

AA6FE0是**可变refresh**，AFBE10合并App+A8/B4连续280B产品记录（按kind+20 Voice Database筛选）与App+B8/C4 catalogue；path目录存在用AAF620，否则AAF210 fallback记录，锁内发布manager+10列表。AAF620首选版本缺失也可entry+128=1；AACCD0 fallback仅name/vendor非空即true，否则查版本接口vt+8。因此manager count／product count／entryUsable都不能当installed/activated证明。不要调用refresh／lazy init作为readonly probe。manager-static-v1/pickerPopulate.json标签误猜，实际是含释放序列的析构路径，保留原件，不按populate使用。

layout原326宏值保留＋7STATIC地址／data-slot宏到333，无runtime消费者。Application历史NUM_USED_VOICES宏B4旁注改product count；sv_live.c/public错误注释纠正；原工程枚举16／8容量／substring仍缺陷未修，不冒充inventory。3 C对象与当前archive仍逐字节相同（build-equivalence-v1），独立static-replay-v1 **136项通过**；final-sources-v1／static-replay-v2为最终来源重放。annotate_voice_inventory_ida.py写7条repeatable，MCP保存7/7读回，ida-checkpoint-v1.json，当前IDB **1f87545b1730cdba08720fbf507a231e7f790a4596a6045d8d394987ee312e91**，input仍a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3。旧voice-c的IDB hash仅是其时点，新checkpoint保留旧comment。

下一步：继续manager物理版本的interface/可用性和activation状态来源，追踪refresh路径及product flags，先静态证明意义／同步锁／owned pair释放，再设计native C/WinAPI只读快照与缺失音源反例。不能把fallback、catalog或工程引用当installation。19静态函数不等于19实机ABI；真实inventory／activation、其它CRUD、pending/stale/foreign和完整goal仍未完成。Frida禁用，禁止输入模拟／raw模型写／歌手或恢复文件patch。所有已知build／deploy／probe会话均terminal，无待poll；继续前重核mutable身份。

最新检查点 **voice-c-v1 / corrected public C reads**（2026-10-18）：progress，完整goal active，无commit／子代理。上一goal turn仅交付prompt属no-progress；本轮重读attachment目标、轮询SDK27477 terminal0，完成adapter构建30012 terminal0、实际部署／实机C读取／独立重放和IDA保存。下方旧“尚未修／尚未实机C getter”只代表前批。

当前自有 **PID49876／GUI38396**，启动 **2026-10-18T22:46:40.80915Z**，EXE C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe。ownership=`captures/revalidation-20261018/voice-c-v1/deployment-v1/report.json`，新 DLL本地／安装 SHA **a3195a5dd459fdaa3d45d94459cfbc7b00c91243b4d2dad51576f72babb881e5**。旧72464经exact ownership工具终止后detached启动；仅操作该测试宿主。当前原样副本 deployment-v1/fixture/Sample Project.svp，源／副本SHA **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**，11轨、session inactive、10秒存活、无probe module。继续操作仍须实时复核。

产品新增sv_voice.c，四getter统一GUI RTTI／typed span，局部float memcpy保NaN／负零，真实preset、effective descriptor、有界UTF-8／typed errors／失败输出不变。C13070 typed returns out[7]；每slot owned String用709960逆序释放，709AF0无NULL检查不能用于partial。旧sv_live.c／sv_cores.c重复getter删除，public结构／导出名不变，326 layout宏值保留。共享sv_rpc_scalar.c接管sv_get_voice：NaN键省略／显式零保留、yyjson/id/escaping、index typed errors与首错传播；sv_set_voice先检查get_voice失败，本批没有setter执行／parity证明。mock NaN defaults／空preset匹配local表示。

test_voice_reads＋test_rpc_voice与完整regressions-v3通过，SDK／adapter成功；build-source-check-v1对象等价3/3，built-sources-v1保存63份。native helper sdkVoice仅baseline打开，106正常C调用（11Track＋42Ref×voice/DB）、12 typed拒绝完整canary；SDK entry来自worker22672，host读在GUI38396。sdk-live-v1 session77214 **terminal0**，3 native步骤／193RPC／754检查，42 official voice＋11 JSON＋6wire拒绝；独立sdk-replay-v1 **60,522项通过**，raw/native字节／file／ownership／build全检查。所有已知build/deploy/probe handle均terminal，无待轮询任务。

失败保留failures-v1.md及regressions-v1/v2：链接清单遗漏新owner、错误mock singer预期，工具修正未放宽产品。新annotate_voice_c_ida.py追加2函数注释，MCP保存后2/2读回，ida-checkpoint-v1.json，IDB **ce586e163bea68175f49662f1e067ef31f4f396e1232188a24e9af5c73ed029d**，input仍a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3。public/core guard通过，consumer／ABI／public旁注与BRIDGE_JSON及owner表同步。最终来源／独立收尾使用final-sources-v1／sdk-replay-v2；以其实际报告为准。构建后产品变化仅注释，由verifier token对照，不需为注释重部署。

下一步继续其它ABI／CRUD及真实installed/activated inventory；优先调查声学setter／database绑定依赖，先静态核对签名／GUI事务／observer／ownership后才实机，不直接运行遗留声学setter。当前只覆盖样本局部scalar/preset与effective描述，不证明最终audible继承、完整mode参数修改、所有合唱值或任意pending/stale/foreign。Frida禁用，只用native C/WinAPI；不得模拟输入、raw模型写、patch恢复／歌手文件。不要把本批getter通过当作goal全部完成。

最新检查点 **voice-reads-v1 / canonical voice与隐藏preset保留**（2026-10-18）：progress，完整goal active，无commit／子代理。上一goal turn实际完成track-retention收尾是progress；本轮重读目标、实时核对宿主，保留before-v1共55份来源／产物，再完成静态、只读先验、受控C history和独立重放。下方“隐藏metadata未live读取”只适用于旧批次。

当前自有 **PID72464/GUI75516**，启动 **2026-10-18T21:50:39.8054600Z**，EXE C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe。ownership仍`captures/revalidation-20261018/track-removal-v1/boundary-deployment-v1/report.json`，DLL安装／本地 **d820d3557e6eeedc95c0de72b78bbe4d5c7455e036f35a6904c4749a1b3e1339**。最终内部恢复该deployment/fixture/Sample Project.svp，源／副本SHA **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**，11轨／原生metadata／附带C内容恢复，session inactive、10秒存活、无probe module。继续操作仍须核对实时身份。

IDA MCP8函数字节确认：Ref ctor C11930传+C0给C18EE0；6项getter scalar默认7FC00000 NaN、inherited block+60=true、preset+68=empty、singers+B0=1、spacing+CC=3F333333。Ref file reader C3A2A0→C41CD0、writer C500B0→C55350同样传+C0；official BADC30→BCBF20返回局部稀疏voice，不返回preset/inherited、不作最终发声值解析。file-loader choir clamp不等同SDK setter合同。layout新增Ref+120 inherited、+128 preset，旧324宏保留至326。

现有native C helper增加可选voiceState，仅GUI ReadProcessMemory复制字段和UTF-8 preset，float输出bits保留NaN。native-build-v1冻结源／headers／yyjson／命令／产物，synthetic native-transport-test-v1验证错误creation拒绝、load/run/unload。没有Frida／debugger／host hook／输入模拟／raw模型写／voice文件patch／新增产品RPC；未调用已知错误C scalar voice getter。

baseline-live-v1 session85014 terminal1、cleanup_failed：已通过42引用raw/file/official对照，随后工具误要求inactive session finish返回0；实际NOT_INITIALIZED(-1)，before/after inactive、11轨／snapshotValid保持，无删除。原失败保留。控制器改为记录session.status、active才finish否则read确认。baseline-live-v2 session27210 terminal0，3native步／176RPC／512检查；baseline-replay-v2独立 **58,564项**通过后才进入修改。样例42Ref中2份Customized（track0 Soft／track8 Aggressive）、9 inherited true／33false、204项NaN缺省，singers仅1／spacing仅0.699999988079071，不能声称全参数／长Unicode preset／全部合唱／pending覆盖。

retention-live-v1 session12344 **terminal0**，**27native步骤／1,512RPC／3,862检查**：实际C删除track0和8（都含非空preset），各undo→redo→最终undo，9完整official voice快照＋每步前后raw bits/preset/inherited/singers；C Track/Ref/7 Note内容同验。retention-replay-v1 **541,568项**、加IDA的v2 **541,570项通过**，570Track／2,184Ref／27,024Note是重复快照，364 official voice读取。独立检查请求／raw／driver／loaded完整字节／动作状态转换／typed桥接owner索引释放与源文件预期，不靠probe通过标签。末尾内部reload并实际C finish；所有已知probe／baseline句柄terminal，无待轮询任务。

8条静态及后续LIVE IDA注释已保存并8/8读回，ida-notes-v2／ida-checkpoint-v2，IDB **011b5196bfd60caf10823cd085c7471231a3005e194c8d222fd967c1ed6f0224**，input仍a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3。产品非注释tokens与before-v1一致（仅排除2新增诊断宏），DLL/archive未变，未重建／部署／重启产品。ABI／实际消费者旁注同步；public/core guard和工具语法通过。final-sources-v1／retention-replay-v3为最终来源收尾，须检查实际报告终态。

下一项应修正公开voice/database getter及wire消费者：Ref/Track在GUI完成实际RTTI／字段与resolved descriptor读取，保留NaN缺省和实际preset，处理有界UTF-8／输出不变／首次错误／所有权；现有C scalar仍NaN→0、Default、忽略DB错误，Track wrapper caller读，DB getter仅span无Ref RTTI。RPC sv_get_voice固定%.2f不能承接NaN，应同时明确缺省JSON表示并传播descriptor错误；不只换标签，不把typed导航输入成功当作wrong-type边界通过。当前只是验证并旁注这些缺陷，**没有产品实现修复或新公开C getter实机证据**。其它CRUD、pending/stale/foreign、所有权、真实installed/activated声库继续，goal不能完成。

最新检查点 **track-retention-v1 / dirty、内容保留与voice投影**（2026-10-18）：progress，完整goal active，无commit／子代理。上一turn交付goal prompt是no-progress；本轮重读attachment目标，轮询既有session26381确认terminal0，完成静态取证、严格raw重放、清理及旁注／IDA／台账；没有重跑已完成的删除或重启宿主。以下旧“dirty/FX/database未覆盖”等只代表旧批次。

当前专用 **PID72464/GUI75516**，启动 **2026-10-18T21:50:39.8054600Z**；EXE C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe，ownership=`captures/revalidation-20261018/track-removal-v1/boundary-deployment-v1/report.json`。安装／本地DLL **d820d3557e6eeedc95c0de72b78bbe4d5c7455e036f35a6904c4749a1b3e1339** 未变。已内部恢复该deployment/fixture/Sample Project.svp，源／原样副本SHA **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**，FX副本也未改。最终C finish后session inactive，11轨／history保持，无probe模块；继续前仍重核实时身份。

`track-retention-v1/live-v3` terminal0，22native步骤／15,418检查／35,559RPC。原样示例和FX-only派生各baseline→count拒绝→C删除6（Hayden10 extra refs）→undo→redo→最终undo，10完整official snapshots。C读取mixer/26FX值/effective database/Ref/7 Note字段；official读取完整库组／主组attributes／9类曲线点集类型模式／FX／可见voice。GUI只读history token与WinAPI标题随delete/redo变dirty、undo回saved无星；未直接调用新dirty predicates/title updater。无Frida／debugger／host hook／输入模拟／raw模型写／新增产品RPC。

静态纠正document+A8/B4/DC不是Track数组／count/current，而是document+58内嵌UndoManager transactions/count/cursor。F48F30生成transaction+18毫秒timestamp，与document+2770保存标记比较，A8B9B0前置另有限制；非唯一serial，pending/多窗口未证。C13070 effective数据库要应用main继承、local两个override及version规则。live-v1该oracle错误、live-v2漏attributes固定输出的失败均保留（各2步，无删除且恢复）。

`replay-v1` failed at765,504检查：错误假设所有preset空。样例track0/8 mainRef有Customized，官方getVoice不输出preset/inherited。IDA141599938→B8D7D0→BADC30→BCBF20：Ref+C0构建owned sparse字典，6个非NaN scalar、vocalModeParams、singers、spacing。C41CD0/C55350声学reader/writer在block+60/+68处理隐藏metadata，C18D60复制；不要混同C1F240/C29670其它attributes布局。**本批没有实机读取隐藏metadata，其retention仍未证明**。旧C scalar voice getter无typedGUI、NaN→0、硬编码Default，未调用／未修复；只补旁注。

`replay-v2`979,589、`replay-v3`979,591项严格重放通过；468Track／20,712Note快照、4,510attributes、3,474曲线840点、376voice、106FX，均是状态重复计数而非ABI数。维护probe整数比较改精确、float有限值容差，comparator-test-v1 11项通过（>2^53/2^60差1等）。冻结live源码hash **054d8f059e4d54c909a647cf0665874186d671b851ec3ba58822924fb89f559e**；verifier `--executed-runner-sha256` 检查历史执行来源，未修改旧输出或声称它用了新比较器。

`restored-content-v1` session26381 terminal0，4907RPC／3770比较；`final-session-v1`工具首检前str/Path误用失败，未查询／操作宿主，原件保留。修正后`final-session-v2` session44515 terminal0，23检查：实际C finish、GUI身份、loaded bytes、原样状态、10秒进程存活及无probe module。`replay-v4`包含恢复raw、final session、IDA、build来源，**988,420检查通过**。目前无已知pending probe／build／内容检查句柄。

14条IDA注释保存并14/14读回，`ida-notes-v2/annotations.json`／`ida-checkpoint-v2.json`，IDB SHA **e41b5b9bf1da76609d1ea5d673ab4a88f58d4b16ed8ca3ba2f134fa3c72247bd**。input仍a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3。318旧layout宏保留，仅加6个GUI诊断宏至324；扣除新增未消费诊断定义后，产品非注释tokens与上次实际构建来源等价，generated／DLL/archive保持，因此没有重建／部署／重启。public/core guard通过。

下一步先核验隐藏preset/inherited的原生只读来源及scalar voice getter类型／GUI／缺省合同，再继续其它CRUD和读取清单。任意pending/stale/foreign、多窗口／clone／render、全字段所有权、真实installed/activated声库仍未完成，不能把本批保留通过称为整个goal完成。最终58份来源快照final-sources-v1／replay-v5已terminal0、988,479检查通过；补本行后再冻结final-sources-v2／replay-v6，核对当前文档和源码身份，后续仍须检查该产物实际终态。

最新检查点 **track-removal-v1 / fatal-boundary guard + native C live**（2026-10-18）：progress，完整 goal active，无commit／子代理。本轮补齐下方单轨失败原件，核实listener／activateTrack／官方instrumental getter，修正SDK并完成离线、构建、原生实机及独立重放。下方“PID52188／尚未修复／not yet live”均保留其历史时点，不覆盖本段。

当前专用 **PID72464/GUI75516**，启动 **2026-10-18T21:50:39.8054600Z**；EXE C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe。ownership=`captures/revalidation-20261018/track-removal-v1/boundary-deployment-v1/report.json`，DLL安装／本地 **d820d3557e6eeedc95c0de72b78bbe4d5c7455e036f35a6904c4749a1b3e1339**。旧PID52188已用原ownership＋OpenProcess87／空端口／旧DLL与fixture哈希证明terminal后替换，没有终止其它进程。当前内部恢复boundary-deployment-v1/fixture/Sample Project.svp，源／原样副本SHA **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**；最终native finish读回11轨、session true→false，无遗留probe模块。继续操作仍须重核实时身份，不能只凭本段。

修复：`sv_track.c`在GUItyped selected Track／current Project后，通过C current Track读取和官方`NoteGroupReference.isInstrumental`getter预检。仅当删除current且无剩余vocal时返回NOT_READY（包括多轨只剩伴奏），先于undo boundary／删除；不改选择、不补轨、不raw写模型。这是与官方Lua fatal边界的明确差异，不是声称零轨成功。单轨官方失败仍为restore_failed，原PID无最终exit code／原始CONTEXT展开；禁止重放已知fatal参考。旧Frida工具只修finally的句柄保留，未重跑；本批改用native C/WinAPI helper，不装hook／不附加debugger／不增产品RPC。

`last-track-regressions-v1.log`、SDK build／adapter build均exit0，`last-track-build-source-check-v1`生产sv_track重编译与archive成员相同。`last-track-before-v1`53份／`last-track-built-sources-v1`56份保留来源。原生helper冻结构建为native-build-v2；native-transport-test-v3在独立synthetic进程验证错误启动时间拒绝及load/run/unload，未触及宿主。`boundary-native-live-v1`仅read即因工具错误假设session=false失败（实际true），未删轨；源于cold root getter lazy begin，宿主存活且副本恢复。v2增加显式C finish步骤，原失败保留。

`boundary-native-live-v2` **34步骤／3379检查**通过，实际C删除4次（完整样本0/6/10及mixed非current伴奏）、9次拒绝（5参数／typed及4single/mixed implicit/explicit fatal前置）、12 C undo/redo。`boundary-native-replay-v1`独立 **32921项／68快照／508轨道／23332音符快照**通过，直接从fixture推导内容与动作语义；6函数loaded全字节匹配，worker与GUI回调不同，官方instrumental flags符合文件。无native-entry hook trace，不能继承旧Frida事件为本批事件。`boundary-restored-content-v1` **4907RPC／3770比较**恢复全内容通过，所有新build/deploy/native/read句柄terminal。

6条IDA边界+LIVE注释保存并读回6/6，`boundary-ida-checkpoint-v2.json`，IDB **df6ed064a2e5d91468016869747601f86cae0e22289a0a5372ab5df9e06ac127**。ABI旁注已更新；最终注释差异不需重复构建，但须在收尾证据核对产品非注释tokens与构建快照相同。下一步继续删除路径的dirty／FX/database/完整曲线保留及其它CRUD、读取缺口、真实安装激活声库。pending/stale/foreign、所有listener/UI enable条件、任意多窗口／渲染均未证明，不能标记整体goal完成。

最新续接 **track-removal-v1 / last-track failure**（2026-10-18）：完整 goal active。上一 turn 仅交付 goal prompt，没有改变工程或新增证据，归为 no-progress；本轮已重读目标原文、核对失败原件、保存 `last-track-before-v1` 53份来源／产物。下方“当前PID52188／已恢复”只适用于普通删除批次完成时，**不代表当前宿主状态**。

`last-track-live-v1/report.json` 状态 `restore_failed`，7个已记录步骤；pending 是官方 Lua `SV:getProject():removeTrack(1); SV:finish()`，实际 C 最后一轨删除尚未执行。`last-track-failure-v1/report.json` 记录精确PID52188 OpenProcess error87、RPC listener0；本轮只读进程／监听查询同样没有结果。该测试宿主已不存在，未取得最终退出码，不能声称恢复成功。VEH code C0000005、GUI TID24564、RIP140A853D4、RDX0、read@441；handler_frame与原始异常寄存器分别记录，stack_candidate不作展开栈。失败采集时源工程／原样副本哈希577adfb...6098，单轨派生fixture哈希1e9568...e013，均未改；继续前仍须重查。

下一步核实 document listener→activateTrack 的空候选条件，不能仅凭count1加guard：删除当前最后一条vocal、剩余全instrumental也可能无候选。`last-track-fault-static-v1`及`empty-static-v1`是已有静态线索，须核对指令；不要再次执行已证实会崩的官方单轨参考。当前故障定位skill明确禁止Frida，后续工具不得沿用旧Frida运行路径。其它读取、CRUD、dirty、FX/database、真实安装激活声库缺口继续保留。

最新检查点 **track-removal-v1 / C live**（2026-10-18）：progress，完整goal active，无commit／子代理。上一turn完成创建收尾并新增删除静态事实，是progress；本轮已重读attachment目标，继续修复／部署／实机验证删除。下方静态阶段“FAILED/PENDING／未修复”保留历史语境，不覆盖此段。

当前专用 **PID52188/GUI24564**，启动 **2026-10-18T21:30:49.2619440Z**；EXE C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe，ownership=`captures/revalidation-20261018/track-removal-v1/deployment-v1/report.json`。安装／本地DLL **22348dfe12ef77e14dae35a9ce32d46c7f4d39a8df1d57b9e6b785c1eccabb20**。内部恢复该deployment-v1/fixture/Sample Project.svp，源／副本SHA **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**；旧专用PID7896已按精确ownership替换。继续前重核监听／启动时间／DLL／加载路径，不能只凭此段操作进程。

产品：从sv_cores.c移除旧worker raw remove，将sv_project_remove_track迁入sv_track.c，复用track_typed／session_begin/finish／invoke／release。GUI内Project RTTI、count上界、selected Track及current Project前置，C index int64+1送official closure，VOID校验，implicit finish／explicit retained，first error保留。无raw字段写或direct core调用，原NULL/negative INVALID_ARG不变。test_track_creation.c扩展生产边界，隔离覆盖foreign／selected不可用／无法派发／INT_MAX／boundary及结果错误。SDK regressions-v1（session12739 terminal0）、SDK build-v1（93216 terminal0）、adapter build-v1（32120 terminal0）均通过；源码/archive两C单元2/2等同。before-v1保留50份／built-sources-v1保留52份，源码最终仅补注释不重建。

live-v1（session36022 terminal0）29步骤／8624检查／4208RPC／116events：官方首轨参考＋实际C首0/中6/末10删除；5类拒绝在BODY/core前返回，actual C入口8次（3成功5拒绝）、C history12次（8undo4redo）。完整轨道／Ref／7字段Note读数、shifted indices、重建主UUID正确。native remove history1／redo0、undo reinsert slot/holderNULL，D9B120同步通知receiver/index/oldTrack正确且在flags1删除前返回；所有native GUI，C entry worker。14159D010也用于插入通知，undo oldTrackNULL，不凭tag单独分类。

verification-live-v1独立42564项通过，612轨道／28368Note快照，从请求／文件推导，非probe期望标签。全部28library／451Note另在最终reload前official逐项对照源文件。content-v1（session64778 terminal0）恢复后4907RPC／3770文件比较通过；verification-v1完整raw／build snapshot／archive／129public exports核对51329项通过，最终verification-v2加入final-sources-v1及IDA checkpoint。所有现有build/deploy/probe/read句柄terminal，没有待轮询任务。

4条IDA函数追加LIVE证据并保留旧STATIC失败描述，经MCP保存4/4读回，ida-notes-v2／ida-checkpoint-v2，当前IDB **16ede4212d53008c6070de73d221e6a32baacc6e1a35d1df82adb8c22b2615fc**，input仍a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3。原318layout宏／非注释layout及public ABI／generated catalogue保持。ABI旁注及三台账同步，本批未覆盖失败证据。

下一项：最后剩余Track／零轨边界与独立dirty指示、FX/database/属性曲线undo保存仍缺，pending／foreign/stale／clone也未实机覆盖；不能从正常删除／native通知推出这些结论。其它Note/Ref/group创建删除入口仍待核验，先找可靠读取／typed父级／GUI／事务／ownership前提，禁止live调用遗留已判错代码。全goal还包括读取缺口、真实installed/activated声库、其它controller／ownership。新tools/probe_track_removal.py复用创建JS并严格校验替换；verify_track_removal.py独立原始重放；audit_object_creation_ida.py新增可选--batch/--include保存其它批次来源。继续使用新输出目录，不提交、不启动子代理。

续接检查点 **track-removal-v1 / static-v1**（2026-10-18）：progress，完整goal active。已完成下方实际C创建批次最终 `c-verification-v2` **20488项通过**，最终49份来源为 `object-creation-v1/c-final-sources-v1`；该报告记录其完成时点，不要求以后批次文档继续与旧快照相同。

随后通过IDA MCP提取4函数／1表，全字节匹配输入：closure141599358 slot2 B8FE50→BODY B9F060；BODY typed Project、index减env base、校验0<=idx<count后调用BEF3E0(history1)，VOID返回。core记录1648B76DF60 action，移除owning数组项，post14159D010→D9B120，BECBB0更新，然后Track deleting dtor flags1；返回是logging cleanup，不作bool/void ABI推断。越界路径Track=NULL后读+44h，必须在调用前拦截。C17520是action remove重放core/history0，C175D0才是reinsert。

当前sv_project_remove_track仍是FAILED/PENDING的遗留实现：caller线程host读／调用、无Project RTTI／上界／current-project／session／boundary；只补注释，**没有在实机调用**。ABI定义旁和消费点已立即标注。下一步优先用sv_track.c现成track_typed／track_session_begin/finish／track_invoke等机制接管删除，在GUI验证对象、索引、实际当前Project，调用官方closure并处理VOID／cleanup，覆盖typed拒绝、first/middle/last Track、显式／隐式session和populated Track undo重建／fresh主UUID。shared scalar owner已检查，但容器删除涉及特定索引与寿命验证，使用现有Track模块更贴合；不要直接复用会进入host报错分支的通用setter。相关离线边界和实机探针尚未编写／执行，不可说删除已修复。

4条static IDA注释追加保存读回4/4，`track-removal-v1/ida-notes-v1`／`ida-checkpoint-v1.json`，当前IDB **e5f8dd1be9f76d7195bf5affe7d8a7519ec64ce82ec7c7980af651ef79340e31**。这在创建批次20b9...保存之后，只增加删除静态事实；旧创建checkpoint hash是历史时点。此段后没有产品行为修改／构建／部署／重启，宿主仍以c-deployment-v2的PID7896 ownership为线索，继续前重核实时身份。新工具annotate_track_removal_ida.py。其它完整goal缺口保留。

最新检查点 **object-creation-v1 / C implementation**（2026-10-18）：progress，完整goal active，无commit／子代理。上一goal turn仅输出goal prompt为no-progress；本轮重新读取attachment目标并完成修复后部署、实际C探针、独立重放与全内容恢复验证。以下旧“最新／当前／stub”不覆盖本段。

当前专用 **PID7896/GUI17356**，启动 **2026-10-18T21:14:49.9211090Z**；EXE C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe。ownership=`captures/revalidation-20261018/object-creation-v1/c-deployment-v2/report.json`，DLL本地／安装 **a4bd167808c55169d848c4dcde076469a938de664b5a440a3dc1440625ae44c9**。当前内部恢复同deployment-v2/fixture/Sample Project.svp，源／副本SHA **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**。旧83240 OpenProcess87，安全工具只有证明terminal／空端口／原ownership及hash仍匹配后才替换；本轮未终止其它进程。恢复时重新核对身份／加载路径／DLL，不凭本段操作。

产品：新sv_track.c实现sv_track_create/project_add_track/add_main_group_ref，删除旧NULL／UNSUPPORTED／raw构造错误路径；真实owned native wrapper持有detached Track，finish保留，end／eval error／open统一discard释放，挂接移交Project。sv_thunk_invoke_object_method交出owned result，旧setter helper保留VOID校验／清理；C addTrack接受NUMBER，caller session／首错保留。factory可选对象不能synthetic borrowed，修为主Ref getter→owned Group getter→SV.create真实OBJECT。新增唯一layout宏TARGET_UUID48h，原317宏值／public非注释ABI／generated catalogue保留。adapter补create与main-ref导出，当前129公共声明全部导出；mock只缺明示排除的GUI trampoline。RPC sv_add_track用yyjson真实解码／编码／错误传播，非空singer拒绝，不冒充声库绑定。

build日志c-sdk-build-v4／c-adapter-build-v2成功，c-build-source-check-v1四C单元与archive成员字节4/4相同，c-built-sources-v2保存修复后48份来源／产物。后续仅产品注释／工具／文档变化，最终verifier核对产品tokens与构建快照，最终来源c-final-sources-v1。所有build／deploy／probe／content工具均terminal，不能因历史超时重启。

c-live-v4（session52048 terminal0）40步骤／2948检查／8RPC，18次实际C入口／483原生事件。七组case含NULL／长UTF8，显式／隐式session，finish/end/error/reload owner，空Track／官方library-populated Track挂接，detached main-ref C1成功后Project拒绝OUT_OF_PROJECT，NULL/wrongtype/attached拒绝，真实RPC创建。三组undo/redo/undo，redo fresh主组UUID符合官方／C175D0构造复制链。native全GUI，API入口可worker；同地址复用有非factory构造代次，逐代最多一次析构。

c-replay-v1 6723项独立验证，880轨道／3360引用快照；c-restored-content-v1（session28167 terminal0）4907RPC／3770独立文件内容比较通过。c-verification-v1 20386项包含raw全内容重放／build快照／实际PE导出；最终c-verification-v2加入最终来源及IDA checkpoint。16处IDA追加注释经MCP保存16/16读回，c-ida-checkpoint-v1，IDB **20b9a95f8df56e632c7df1ce14d54d6d2b157ce5a932369ca26c30bdc63f9919**，input仍a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3。

保留失败c-failures-v1.md：c-live-v1 redoUUID错误预期；c-live-v2 PID83240终止，无exitcode／RIP，finally unload失败导致incomplete，不能声称恢复通过。SV.create owning optional参数错误独立查明修复，但终止完整因果不明。c-live-v3按raw地址计数误报两次析构；宿主存活和finally恢复通过；v4证明reload原第3代delete→第4代construct/delete→第5代construct，故修探针／独立verifier按观测生命周期计数，不删除重复析构检查。

下一项：检查余下C删除／创建／修改ABI及消费者，优先从相关可靠读数、typed父级／GUI／事务／ownership前提入手，不能直接实机运行遗留未验证路径。Track非零unfinished／跨project／任意clone／重复排序键／重入／分配失败／stale raw pointer仍缺，诊断代次不等于公共generation防护。完整读取、真实installed/activated声库、其它controller和所有ABI清点继续，不能标记goal complete。新增工具annotate_track_creation_c_ida.py；probe_object_factory.py --c-sdk需明确ownership，verify_track_creation_c.py支持--content／--built-sources／--sources／--checkpoint，只用新输出路径。

最新检查点 **object-creation-v1**（2026-10-18）：progress，完整goal active，无commit/子代理。上一goal turn只产出prompt是no-progress，本轮已读取实际attachment目标并完成新静态／实机／回放证据。以下旧“最新”不覆盖本段。

当前专用 **PID81164/GUI63960**，启动2026-10-18T20:26:19.8679510Z；EXE C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe。ownership=`captures/revalidation-20261018/timeaxis-crud-v1/deployment-v1/report.json`；DLL本地/安装 **b561a572022583b355a188d05ed03f1cc8ecb12f1345a82c90861a382733cd1e**。本轮identity-resume-v1重核身份/监听/ping和hash，后续探针同身份。已内部恢复该deployment-v1/fixture/Sample Project.svp，source/copy SHA **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**。无构建、部署或重启，恢复工作仍须重新核实mutable状态。

batch=`captures/revalidation-20261018/object-creation-v1/`。延续已有factory/ctor/handle静态提取，新增sorted-ref-static-v2..v5：C08320 search、767770 comparator、Ref+38h vtable14159CAF8 slots1/2=C0C770/C0C710、fallback C0A8A0，完整输入字节相同。两个signed int64排序键是range begin/duration，普通raw+68h和end+70h（负end求fallback）相减，非offset+58h。snapshot及instrumental分支静态而已。完全同键时search当前low返回low+1，不能套lower/upper_bound。样本新Ref begin0先于old2822400000，extras0/C1；之前摘要“相等时间”只指offset，不是排序键相等。

factory-live-v2（前turn完成）588checks/11steps/6RPC：官方Lua经实际C eval创建2Track/3Ref，detach最后native handle释放内部各一次flags1删除；main target构造成功但官方attached addRef在core前拒绝。独立factory-replay-v2现889项通过；老报告无refs逐项投影，明确保留此限制。native handle dtor比较handle+28h控制块strong(+8)==1、handle+18h strong(+8)==2；旧摘要十进制40不应写成40h。Track主组parent为Track而非Project。

attachment-live-v2 terminal0（session93781）555checks/13steps/6RPC：合法library Ref、Unicode命名empty Track官方挂接；core Ref C1/Lua2、Track C11/Lua12，holderNULL，end释放wrapper后模型仍存活，分别公开C undo/redo/undo恢复。attachment-replay-v2 2710checks/286C轨道快照/1098C引用快照/175events通过。不是sv_track_create/project_add_track实现证明。restored-content-v1 session84636 terminal0，4907RPC/3770文件内容比较；verification-v1 16297项含raw完整内容重放通过。源/副本hash不变，原进程10秒存活。

保留失败：factory-live-v1 finally Path不能JSON序列化；attachment-live-v1 append及index==count工具假设导致eval断言失败，恢复成功；factory-replay-v1仅新增6静态宏触发非注释不变检查，attachment-replay-v1六项是Frida bool序列化整数1而验证器用is True。修工具后v2通过，没有产品行为修改。13/11steps包括初始end；两domain各boundary/eval/end/undo/redo/undo。所有当前probe/read-only/content handles已terminal。

原311 layout宏保持/新增6未生产使用的静态VA宏，源码只旁注变更；sv_cores历史append/count+offset说明已纠正，实际错误函数仍FAILED/PENDING且未执行。28IDA函数repeatable注释保留旧文追加，工具annotate_object_creation_ida.py，notes=ida-notes-v1；MCP save成功后28/28逐字读回，ida-checkpoint-v1，IDB **ac81ddc91fe5138c251b8ab0cb6c01cd64f12a7db99e29a6a337188ece1ba6d5**，input仍a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3。

下一项：实际C创建/挂接。sv_track_create仍NULL；sv_project_add_track仍UNSUPPORTED；sv_track_add_main_group_ref仍错误raw路径，两个adapter导出缺口未补。现有C合同没有destroy/free；mock用reset registry，native wrapper最后detached owner会删除模型。先决定明确可清理的C持有合同，不能wrapper release后返回raw，也不能泄漏。可复用sv_thunk_native_copy/release、GUI/session/invoker；bridge registry拥有wire tokens不能直接混为C裸模型owner。现session finish保留env；session_discard_gui负责end及eval error销毁，project open先session_end。必须覆盖这些清理入口和失败回滚。已有object-setter helper仅接受VOID，而addTrack返回NUMBER；不得直接误用。SV.create generated目录arity2但BODY1..2，可调用显式第二VOID，不能手改generated表。legacy sv_add_track还忽略create/add失败并返回末轨，后续实现必须核对该消费者而非以假成功通过。

最终来源 `final-sources-v2/`30份，`verification-v2/`补充归档与当前哈希及实际attachment tool.py版本。guard/self-test、4工具语法、定向diff空白检查通过。前述28IDA注释保存后未再变动；新宏没有生产消费者。final-sources-v1是较早的来源快照，保留不覆盖。

继续整个goal：相关读取缺口、真实installed/activated声库、其它ownership/stale安全、增删改、导出和完整ABI清点未完成。本轮是官方参考/排序修正/证据进展，无新C生产支持。不得标记全goal complete。

最新检查点 **timeaxis-crud-v1**（2026-10-18），progress，完整goal active，无commit/子代理。已重读attachment目标并独立推进四TimeAxis C增删入口。当前专用PID **81164**/GUI **63960**，启动 **2026-10-18T20:26:19.867951Z**，EXE C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe。ownership=`captures/revalidation-20261018/timeaxis-crud-v1/deployment-v1/report.json`；DLL **b561a572022583b355a188d05ed03f1cc8ecb12f1345a82c90861a382733cd1e**，当前内部恢复同目录fixture/Sample Project.svp。源/副本SHA **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**。旧PID65364已按ownership停止，以下旧“当前”不覆盖此段。恢复仍须实时核查身份/监听/DLL/加载路径。

修复四wrapper caller模型读，复用set_main GUI/RTTI/session/official owner，新增60h mutation access span保护tempo重算origin+58h（58h getter不变）。308旧宏值保持，新增3宏（两个meter BODY与span），补meter-remove adapter导出。regressions-v1、SDK build-v1、adapter build-v1均退出0；26份build源码/3输出在built-sources-v1。四生产wrapper/精确double packing/共享C++ owner隔离9invocations/0fail，含>2^53 int64、类型/dispatch/guard-page/results/错误优先级。最后只追加注释/台账，没有再部署。

18函数/4表完整字节匹配权威输入。C07610/C07070为INSERT(index/-1)，C074A0/C06EF0为UPDATE(bool AL)，BODY仅insert返回0时update，duplicate -1跳过；cores-static-v1原insert/update文件标签相反，保留，按地址解读。meter+Ch padding未初始化，旧flags=1不成立。live-v2（823checks/115RPC/140steps）20变化/7no-op/18拒绝/36history，独立verification-live-v1 2857项；extension-v1（822checks/89RPC/115steps）18变化/7no-op/18拒绝/26history，独立verification-extension-v2 2935项。负tempo/index0、meter origin重插3/4/index0两native action一次public undo、17/3等正分母、duplicate no-op、existing/absent/原点保留其它标记删除、冷与显式session均经C/official/独立时间积分验证。显式两个setter保留每调用独立undo边界，不是单undo组。主axis undo1与通知同步mirror axis undo0必须分开，不能要求整进程只有一份core事件。

live-v1因未区分mirror事件在负tempo断言失败，数据/恢复正确；verification-extension-v1因在probe finally前读取缺messages退出1，原incomplete报告保留。新工具passed已推迟到cleanup完成，无产品调整。工具：probe_timeaxis_mutations.py（--extension只跳过重复独立insert-history，增加origin cycles/two-op session）、verify_timeaxis_mutations.py、annotate_timeaxis_mutations_ida.py。所有构建/部署/probe/content handles均terminal，无需重启或重复任务。

最终restored-content-v2完整4907RPC/3770文件比较通过；verification-v1包含raw全内容重放、扩展/构建/当前身份/IDA checkpoint共 **16548**项通过。18条IDA注释保存后18/18逐字回读，ida-checkpoint-v1，IDB **3d22f95cbc6e4ffd8d5fe8e24bb33661605b204fced0f59002de73fd5e74f9f0**。源/copy未改，10秒存活；全内容读可重新激活session，下一轮按实测处理，不从session counter推导模型状态。

下一项：剩两缺失adapter公共导出 **sv_track_add_main_group_ref / sv_track_create**。现有create是NULL stub，add_ref含未验证裸构造/插入，Project.addTrack仍UNSUPPORTED，不直接live试调用。先查official SV.create(表14159A9A8,目录arity2)、Track.addGroupReference(14159AB78,arity1)、Project.addTrack(14159AF08,arity1)的factory默认参数、detached所有权/attach/delete/history，再设计可还原C支持。last-mark时轴删除、非整blick分母/溢出/极端值/悬空对象、真实安装激活声库、其它读取/ownership/generation/controller及完整CRUD仍未解决。不要把本批通过称为全goal完成。

最新检查点 **note-text-setters-v1**（2026-10-18）：progress，完整goal active，无commit/子代理。当前ownership测试PID65364/GUI6980，启动2026-10-18T20:11:55.2253740Z，DLL **c3508bdefcf3c0c26efc9e940c58b7157a1a170f90dd43d768a3d66f6ecde2a2**，报告`captures/revalidation-20261018/note-text-setters-v1/deployment-v2/report.json`。已通过内部loader恢复其fixture/Sample Project.svp，source/copy SHA256 **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**。恢复仍须实时重查身份/DLL/工程路径。旧PID79216与旧DLL ef466...为前一构建，以下numeric批次PID也已替换。

四个text setter共用host_set_note_value，修复旧grouped丢弃父组和caller读Note：真实typed父组/GUI/pending/session/官方closures，bare NULL继续清空，grouped NULL group/text=-2、wrong type/parent/invalid UTF8=-3、pending=-5。补齐两个grouped遗漏adapter导出；public签名与308个layout宏值不变。String constructor真实返回out*、release为void(slot*)且不清slot，两类型集中layout，四消费者迁移、两个fixture同步return类型。signatures-equivalent-v1两文件汇编不等价正确保留；随后SDK build-v3/adapter build-v2重建及deployment-v2部署，不能称仅推断等价。regressions-v3与最终两build均退出0，19份build源码留存。

最终live-v4为784检查/4067RPC/168步骤：19实际C写/24拒绝/51history，四入口两索引3/11，Unicode/emoji/长文本/empty/NULL clear、冷及显式session、真实Note selection pending通过。caller的Frida自有buffer在返回后清空（不是模型写），12Notes×5字段C/official/file delta与history仍正确；空值先seed再clear并额外undo seed。String ctor与convert实测RAX=out，owned copy+1；SDK释放在709978 LOCK XADD后70997C观察原子旧EAX，非空每次一次，empty singleton例外。BODY后全局refs=5与函数前后6->4均已保留为工具错误前提，不假定其它owner分解完成。文本descriptor14159CC60从实际目标Note发出，四listener进入/返回，不声称绘制/合成完成。

verification-live-v2独立6697项通过，计入12,096 C scalar/8,064 C text读与3908事件。content-live-v2恢复后另4907RPC/3770文件比较通过；最终verification-v1包含raw content重放、当前identity/DLL/19build源码/宏/导出及保存checkpoint。7条IDA函数注释追加、MCP保存后逐字回读，ida-checkpoint-v1.json，IDB SHA256 **c9c081ecb58516c38fa46f4e5a482181597326cdbff507a844a22e08f2802e92**。失败sdk-build-v1的12个计数断言、live-v1/v2、早期IDA语法及汇编比较见failures-v1.md，原报告不覆盖。最终只补旁注/文档，需以verification-v1的source快照和final-checks-v1核对收尾。

下一项：余下三个公开adapter导出 **sv_timeaxis_remove_meter_mark / sv_track_add_main_group_ref / sv_track_create** 与对应ABI/行为。已有源码中meter走official closure但caller类型/GUI前置尚待本批之外复核；add_main_group_ref有裸host构造/插入，track_create仍NULL stub，不直接在宿主试探。继续读取/事务/创建删除前提、真实installed/activated声库、其它ownership/generation、detached/重排/碰撞/极端值/显式多操作undo分组及全controller等。整体goal未完成。工具：probe_note_text_setters.py（复用numeric JS并校验替换），verify_note_text_setters.py，annotate_note_text_ida.py；只能在实时ownership证明的副本宿主复现，输出目录必须新建。没有遗留构建/探针任务需要因观察超时重启。

最新检查点 **note-numeric-setters-v1**（2026-10-18）：progress，完整goal active，无commit/子代理。以下历史“当前/最新”不覆盖本段。

当前专用PID58176/GUI68828，启动2026-10-18T19:49:23.276816Z；ownership=`captures/revalidation-20261018/note-numeric-setters-v1/deployment-v2/report.json`，EXE C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe。本地/安装DLL SHA256 **6b4811f7d8df07b4d3375734f63aacdda8035a1c38320a527b18872f271d6e54**。已恢复该deployment-v2/fixture/Sample Project.svp字节一致副本，source/copy SHA256 **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**。恢复工作仍须重查身份、加载路径和DLL，不能仅凭本段操作进程。

本批删除host_note_mutate_bare/in_group及numeric raw callbacks，六个numeric setter/direct别名经sv_access→host_set_note_value→共享scalar GUI owner→generated official closures。optional group断言typed真实父组，非零2C0在session/history/BODY前返回NOT_READY；冷env+8接线，保留显式session，清理owned结果并保留首错。父查询签名集中layout，原308宏值保持。SDK build-v1/v2、adapter build-v1/v2均退出0；新增生产切片边界0失败/15calls+cleanups，>2^53/调整接收对象等只隔离覆盖。

live-v1保留失败：DLL原缺三个numeric _in_group导出，初始化尚未进入setter；工具又尝试未初始化的step清理。已修正initialized检查，补三个adapter def导出、重建/ownership部署至本PID。剩余5项公开导出缺口：sv_note_set_lyrics_in_group、sv_note_set_phonemes_in_group、sv_timeaxis_remove_meter_mark、sv_track_add_main_group_ref、sv_track_create。不能将补导出等同这些行为已验证。

live-v2完成1,074检查/2,495RPC/187步骤：17次真实C写入/44拒绝/51history，target仍库组f414bf62-a074-4a67-9d48-041c6cb08bd0、track6/ref1、indices3/11。两枚不同索引、pitch fractional/0/127、onset+16/duration-16；整组12Notes C/official/file delta正确，counter0/1/1/0/actual index和四listener进入返回正确。冷调用先保留模型owners、C end清空env；观察ctor documentNULL后setter真实接线。注意sv_get_current_project会lazy begin/wire，不能在cold或拒绝观测间重新调用它来污染前提。真实selectNote→BFAE90 flag0构造pending，七C入口均NOT_READY且没有begin/BODY/newUndo，再BFAD20清理。没有伪造controller、原始模型写入或输入模拟。

verification-live-v1独立重放5,447项通过，计入13,464 C scalar读/3,062调用事件；content-live-v1恢复后另4,907RPC/3,770文件内容比较通过。verification-v2保留19,059项中1项工具误报：行尾注释移位后宏值尾随空白不同；宏解析strip修正，最终verification-v3重放raw content并保存最终source快照；所有失败证据保持原样。8处IDA函数注释追加并MCP保存后逐字回读，ida-checkpoint-v1.json，IDB SHA256 **9c9c2233dda8a67767b5e55b84119b41bf9cbb7e7520715a8cf37688849cd77d**。最终产品改动只追加旁注，与实机验证源码非注释语义相同。

下一项：核验text _in_group父组合同/导出与其它剩余接口；继续查清创建/删除路径的对象/参数/事务和可靠读数前提，不能裸调用已有未验证入口。完整读取缺口、真实installed/activated声库、其它ownership/generation、全controller/第二类计数正分支及全面查→增→删→改仍未完成。非重叠attached Note的局部通过不代表detached/重排/碰撞/极端time/render或reentrant wrapper安全。可用工具：tools/probe_note_numeric_setters.py、tools/verify_note_numeric_setters.py、tools/annotate_note_numeric_ida.py；只能对实时核对ownership的测试副本宿主运行，输出目录必须新建。

最新检查点 **selection-parent-counters-v1**（2026-10-18）：progress，完成真实Note选区快照/Note父级计数，完整goal active，无commit/子代理。下方历史“最新”不覆盖本段。

当前专用PID23516/GUI50972，启动2026-10-18T19:04:54.9090190Z；ownership=`selection-controller-v1/deployment-v1/report.json`，EXE C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe。本地/安装DLL仍4dc40e12bb1d27b5d2b1776dcac07acb7744cf50d569fcd3ab3ab808c0b7fb61；恢复为该deployment-v1/fixture/Sample Project.svp，source/copy SHA256 577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。无构建/部署/重启，恢复时重核实际身份和工程。

新batch=`captures/revalidation-20261018/selection-parent-counters-v1/`，static-v1/v3/v4/v5共18函数；重复引用既有Note prepare/commit及selection getter证据，不靠旧类型。NoteSelection嵌入selection+38h，Note* data+8/count14h，另有连续312B原始副本数组+38h。BFAE90(self,flag)调用每个Note的C109B0；flag1还将duration清零，不可作无副作用prepare。BFAD20(self)对selected及optional邻居走C104F0(group,index,-1,1)。BFA7F0(self,int64 dt,int32 pitchDelta,unused R9 placeholder,optional Ref第五stack参)使用selection原始副本更新canonical/通知，可能按偏好修改重叠邻居。BF5920完整跨域update未调用，本批只Note subcontroller。

BF7380另处理选中子对象mapF8h/weak列表188h及child+58h快照，增加Group+2C4；C09650释放并减2C4，最后清2C9。不是NoteGroup+2C0；子对象kind尚未完整证明，本批没有直接调用。Track C10350/C0F780则inc/dec Track+618并操作Ref+1E8。live只观察2C4/618=0，不冒充正分支证明。

transport-v1 session47372 terminal0。static-v2误加非函数entry B9D400导致提取停止，partial四文件无index，保留不用；v3重提四个实际函数，selectNote/unselectNote BODY由真实closure slot2的B90740->B9BC40、B907F0->B9B7D0得到。live-v1 session96710 terminal1工具宏拼写和export错误（无Frida/修改）；live-v2 session83403 terminal1 nested getSelectedNotes返回Unknown handles，bare getter -32606（无prepare/move/commit）；live-v3 session5492 terminal1 public C pitch错误声明int得到1，实际public为double、内部native才int32，before读即拦下（无native编辑）。全部恢复/源copyhash/10s存活通过，失败留failures-v1.md及raw。

live-v4 session89055 terminal0：219checks/607RPC/1008实际C scalar读/6实际C history/84nativeevents。样本12-note库组f414bf62-a074-4a67-9d48-041c6cb08bd0，C track6/ref1，official selectNote选index3和index3/11两场景；official选区读取/成功cast/GUI实际C raw对象身份一致。准备/移动(+16局部blick,+1半音)/提交，Group计数0/N/N/0，active/clone寿命正确；canonical在move已新值，public C及official直到commit才从旧快照切到新值。12Notes全部字段验证，duration/非选Notes不改；同步Note通知与native每次prepare+1/commit-1、group/index/-1/1通过。每场景undo/redo/undo C及official读回正确。

`verify_note_selection_counters.py` verification-live-v1独立3890项通过，从607raw响应及before/after每Note字段、nativeevents重算，1008C读/6history；check-live新owners确认恢复后全部12Notes与源文件一致。最终verification-v2及sources为收尾入口（v1原样保留，v2补快照中的实际consumer源码），3915项通过。原301layout宏值保持/新增7项，sv_cores.c只有legacy已判错函数旁注变更，实际生产代码未变，不重建部署。`annotate_note_selection_ida.py`追加12函数注释并save/readback12/12，ida-checkpoint-v1：当前IDB **8fca5c89e2d1d26ae176ee3125bda774dade0409c995e26755758038343d4a31**；input仍a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3。没有遗留probe handle/hook。

下一项优先修复已判错Note公共数值bare/_in_group：目前host_note_mutate_in_group无GUI/type/reachability、可能idx=-1且用raw callback，bare没有prepare/commit；旧stale-provider解释仍未独立核验。现在可靠读取及Note pending guard有真实选区证据，应迁移到官方setter/session/GUI路径后再跑合法值、拒绝、通知、undo。禁止live试探现有错误版本。完整GUI event/BF5920跨域/2C4子对象kind/Track正计数、真实安装声库、其它ownership/导出及全CRUD继续未完，禁止BF7110或伪造mouse/controller事件。

最新检查点 **selected-points-controller-v1**（2026-10-18）：本轮progress，曲线选区prepare/commit实机及独立回放完成，完整goal仍active，无commit/子代理，保留脏工作区。以下旧“最新”均为历史批次。

当前仍专用 **PID23516 / GUI50972**，启动2026-10-18T19:04:54.9090190Z，ownership=`selection-controller-v1/deployment-v1/report.json`；EXE C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe。安装/本地DLL SHA256 **4dc40e12bb1d27b5d2b1776dcac07acb7744cf50d569fcd3ab3ab808c0b7fb61**。恢复到该deployment-v1/fixture/Sample Project.svp，source/copy SHA256 **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**。本批无构建/部署/重启；下一轮仍重核身份/监听/加载路径。

新证据路径`captures/revalidation-20261018/selected-points-controller-v1/`。selection-static-v2/v3、argument-static-v1新增13函数逐字节匹配输入（v2六/v3四/arg三）。primary COL141617960 offset0，ctorC04600 installs14159D2A8；slots9/10/11=BF93A0/BF9410/BF5460。BF9310从bound Ref group的曲线数组检查selected count68h。clearAll BOOL且会提交pending Note/pitch/curve编辑；本批没有用它清理。763550 lookup可创建32B set，因此getSelectedPoints非无分配读。set指针/总数量会因commit替换，不跨commit缓存。

inspection-live-v1 session5526 terminal0：34checks，official B9B230成功cast的selection raw=editor+C8h，GUI50972 weak handle180h/cell10h/token28h/alive8解析Ref与C选择的track6/ref1一致，official UUID/offset匹配样本f414bf62-a074-4a67-9d48-041c6cb08bd0。所有初始key lists空、无unfinished；源/副本/恢复通过。

live-v1 session82755 terminal1：bridge.call selectPoints数组参数被decoder以-32602拒绝，未进入native/stage，恢复通过。静态B9AE60证明BFE400(self,ParamID*,JUCE keys*)接管suffix及buffer；新探针用703490空header分配宿主buffer，临时参数写入后交native，精确buffer free一次/count归0，官方getSelectedPoints核对。不是official selectPoints BODY实机通过，不修改bridge合同。

live-v2 session79725 terminal0原passed标签不充分：广泛host free hook混入后台事件，两段history trace丢1689/4264，独立verification-live-v1失败。修observer仅跟踪本次buffer/特定native调用/GUI，history新增dropped及非空getter gates。live-v3 session41709 terminal0：133checks/49RPC/100实际C曲线读/6实际C history/2456events。partial2/all4 keys，BF89A0(selection) -> BE0E70(curve,+16,0) -> BF8410(selection)，four trees/file/C一致；keys列表准备后空、提交后+16；bool unfinished0/1/1/0，official前后false。两组undo/redo/undo恢复文件点。all transient count0/selected4官方限制不隐藏。工具`probe_selected_points_controller.py`，v3工具与依赖源码快照在run目录。

独立`verify_selected_points_controller.py` verification-live-v4 **1584checks通过**，100 C读/6 history从raw event重算；新owner读回恢复后的原curve/空选点/无unfinished，原始请求在verification-live-v4/。复算v2因无关后台array destructor插入GUI清理序列而误判一项；v3误用snapshot caller worker投影导致6项失败。v4要求actual getter GUI单线程并在其线程匹配cleanup；这些分析器修正未重做实机修改。所有失败保留failures-v1.md及原文件。

layout原285宏值保持/新增16常量且无生产消费者，非宏代码/公共header/curve reader未改；每个ABI定义块已加限定旁注。13条IDA函数注释追加、save_database成功后13/13回读；ida-notes-v1、ida-checkpoint-v1，当前IDB **faac9015159513d82113550326dea4335eebb0f3b0bb872d9488015231f839ce**；input仍a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3。public/core guard/self-test和三个新工具语法通过。

下一步继续真实GUI controller/parent unfinished counter静态链，不能把本批curve-only BF89A0/BF8410当全事件流程。禁止调用无xref/函数指针证据的BF7110，禁止模拟或生造mouse event/controller结构。选点native无invalid/nonempty-suffix/boundary/碰撞/valueDelta覆盖；clearAll仍static。Note数值bare/_in_group的GUI/type/official route已判错，先修复不能live试探。真实安装激活声库、其它读取/ownership/导出和全面查增删改仍未完成。所有新probe handles已terminal，没有遗留hook。

最新检查点 **selection-controller-v1**（2026-10-18）：本轮progress，修复完整临时controller实测所需的两个C view选择接口，构建/部署/实机/独立回放通过。controller自身仅静态，完整goal仍active，无commit/子代理，保留脏工作区。

当前专用 **PID23516**，GUI **50972**，启动 **2026-10-18T19:04:54.9090190Z**，EXE C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe。ownership=`captures/revalidation-20261018/selection-controller-v1/deployment-v1/report.json`。仅停止归属/实时身份明确的旧PID44108，新进程DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP。安装/本地DLL SHA256 **4dc40e12bb1d27b5d2b1776dcac07acb7744cf50d569fcd3ab3ab808c0b7fb61**。当前已内部恢复本批deployment-v1/fixture/Sample Project.svp；源/副本SHA256 **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**。下一轮仍重查实际身份/监听/部署/工程，下面PID44108是历史。

原sv_editor_set_current_track的Project*二参A853B0调用及set_current_group的flag/ref反序直调已删除。当前在同步GUI内验证Editor/Track/Ref、遍历当前Project可达性、begin/wire env后走官方单对象参数闭包；NULL editor取active，NULL target=-2，错类型=-3，outside-project=-4仅隔离。两closure14159BB60/14159A650来自B972F0实际注册、arity1；扩展维护extractor的bounded入口及cmp识别、经generator复制四文件，仅新增2条到371；原285 layout宏值/公共签名/导出不变。

公共setter需要self/arg同时存在，旧sv_thunk_wrap_object连续两次会别名。sv_thunk.c共享initializer，新增object setter内部两份调用内wrapper/links/cell/token，原生调用结束后退出，borrowed wrappers不走native refcount；只接受VOID，错误owned结果清理、借用参数别名拒绝。旧single-static consumers未全迁移。新editor生产切片0失败/5调用，object wrapper切片0失败/4native/3cleanups，含nested和legacy wrap后两对象不变。SDK build-v1 session45432、adapter build-v1 session32668均terminal0；3个当前C单元按原flags重编译与libsv_live.a实际成员逐字节相同，build-source-check-v3。最终产品仅补注释，没有重复部署。

live-v2 session8452 terminal0：**59实际C setter、437checks、484读取RPC、4 lifecycle RPC、549native事件**，11轨/42refs，逆序跨轨组选择、main0/extras1..N、NULL editor默认、两个cold setup和6NULL/类型拒绝。official/SDK/file name、targetUUID、timeOffset比较，原生body的self/arg wrapper与cell不同，输入raw对象正确；Doc(document,track,0,NULL)、focus(editor,index,0)、editor lower-core参数都在GUI50972。独立verification-live-v1.json从raw复算2273项通过。官方限制：instrumental轨activation被忽略，其group请求会focus当前vocal main，虽然VOID/SV_OK；状态passed_with_official_navigation_limit，不合成假选择。

内部恢复样本副本/10s存活/源copyhash通过。live-v1 session52459 terminal0为59/384checks，但没比official group targetUUID/offset，原版本保持，v2补齐该覆盖；restored-content-v1 session84857 terminal0在首轮恢复后另4907RPC/3770比较通过。原native-regressions-v1/v2编译桩重名/初始化、v3 offset-only link缺桩、static非函数入口和build-source-check-v1/v2错误均保持；ar p在Windows stdout改变binary，v3用ar x提取才相等。deployment-v1 session7958 terminal0，无遗留probe/build/deploy handle。

14处IDA注释保留旧文后追加，ida-notes-v1及v2澄清“无额外SDK undo boundary，不代表host不结束已有编辑”；save后14/14逐字回读，ida-checkpoint-v1。当前IDB SHA256 **9b3eb89e556df7b7a578258e5beb6f9ed3d8bddfc052b81e68f5f1cb5437a599**。最终verification-v1.json及verification-v1-sources核对raw内容、三对象源码等价、generated catalogue、285宏/public ABI/export、当前身份/文件/IDA与guard。新公开合同说明只适用于live，mock仍历史简化实现，不作宿主等价证据。

下一步继续完整临时controller：优先正确选择样本f414bf62-a074-4a67-9d48-041c6cb08bd0所在Ref，再用官方getSelection/selectPoints读取/设置blick keys建立预期，调查BF89A0准备/BF8410提交的receiver+180h weak binding、selected列表+E8h及生命周期。**不要调用BF7110**：旧label selection_prepare_virtual无xref/指针证据。实际D18400内联BF89A0/BFAE90/BFD180/BF7380，曲线controller CDE680 mode2只BF89A0，CDE130 mode2调用BF8410；Note/curve及unfinished counter不是同一条链。不得模拟mouse event或生造event/controller结构。已修复的是view setter，完整TrackInnerSelection/controller仍未验证；Note数值C bare/_in_group仍有GUI/type/official route缺陷不能试探。真实声库、其它读取所有权/generation/未验导出及完整查增删改仍待完成。

最新检查点 **automation-overlay-v1**（2026-10-18）：本轮 progress，完成core selected-point临时树实机批次和官方getter限制取证；完整goal仍active，无commit/子代理。下方fx/session等为历史检查点。

当前ownership测试宿主仍 **PID44108**，GUI **14388**，启动 **2026-10-18T18:31:49.9211240Z**，EXE C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe。ownership=`captures/revalidation-20261018/fx-sdk-v1/deployment-v2/report.json`。安装/本地adapter SHA256 **811d5814f5e7990f807b8357d490348b5bd0b99038163c7ffdfe800c645af9e8**；已内部恢复该deployment-v2/fixture/Sample Project.svp，源/副本SHA256 **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**。本批无重启/部署；下一轮仍须重查进程/监听/实际加载路径/哈希。

静态指令及输入字节确认Automation四树50h当前未选、60h选中暂存、70h选中原始快照、80h完整working map，counts在各head+8。节点48B，links0/8/10h、nil19h、int64 blick20h、float value28h。BE1220 stage借用16B JUCE blick-key数组（data0/capacity8/count0Ch），BE0E70 shift输入int64时间/XMM2 float值差，BE09F0 commit构造C17830点action、virtual perform、assign working回current并清三暂存树/通知；返回均ignored。标签tree_restore/tree_move误导，分别是shift/commit。layout新增13宏保留原272值，旁注及sv_automation/public合同同步；本批产品只注释/未被生产使用的宏，不重建部署。

关键修正：BE55B0的R8B不是overlay inclusion flag，只传sort占位并被比较路径忽略；base count0时直接空返回，不管selected count。BE48C0的第四flag才有include-selected语义，但同样base0早退；range/selection/sort助手仅静态，没有新direct call。SDK继续官方getAllPoints，不合成隐藏点。

`live-v3`：库组f414bf62-a074-4a67-9d48-041c6cb08bd0有12notes/4 mouthOpening点。partial选中间2keys、all选4keys，原生+16blick/zero float delta。四阶段四树符合独立文件/+16预期；partial C点数4/4/4/4，all4/0/0/4，但中间selected仍4点。记录passed_with_official_read_limit，不能称完整临时态支持。NativeCallback经sv_run_on_main_thread同步GUI运行，修改前先证明before只读事件非空；每个stage/shift/commit入口及同步curve通知均观测，owned结果有唯一adapter-origin清理及同owner原生release。76 C count/point读、6 C history、20读RPC/4 lifecycle RPC、892事件，`verification-live-v2.json`独立复算2870项通过。两组undo/redo/undo读回文件/+16正确；内部恢复样本/10s存活/源副本hash通过。`restored-content-v1`另4907RPC/3770文件比较通过。

保留live-v1两个events空集覆盖缺口、live-v2 traps:all仍空并明确失败；其partial已commit后finally恢复/存活通过，未继续history/all。首个transport-v1没建目录导致首响应未落盘，是证据缺口；transport-v2完整保存。复算器v1因下一getter复用已释放outer为pair而14项误判；v2按adapter来源/紧邻owner匹配核对通过，没有重复live或改DLL。失败详情在本批failures-v1.md。

10处IDA函数注释追加、保留旧文，save_database成功后10/10逐字回读；ida-notes-v1和ida-checkpoint-v1.json。当前IDB SHA256 **40107a877d0204462766d3e6eb8609b4372bb2d81913b0457ebf9478a0127321**。最终静态宏/评论等价、raw数据回放、restored全内容、guard、当前身份和源码快照入口verification-v1.json及verification-v1-sources。live-v3 session95158、restored-content session45079均terminal0；旧live-v2 session50507 terminal1，无遗留探针handle。

下一项继续读取前提及临时状态：完整GUI selection/drag/controller与parent unfinished计数尚未调用验证，本批只证明core stage/shift/commit，碰撞、非零valueDelta/越界、并发生命周期未覆盖。可沿selection-static-v1..v4的官方selectPoints(B9AE60，输入参数名和blick keys)、BF89A0准备及BF7110/BF7380链继续静态调查，但不得试调用已判错SDK selection签名。Note数值bare/_in_group消费者的GUI/type/official route缺陷、真实安装激活声库、其它所有权/generation和未验证导出及完整增删改仍待完成，不能因本批恢复/undo通过宣称全目标完成。

最新检查点 **fx-sdk-v1**（2026-10-18）：本轮 progress，补齐完整 FX 公开 C 读取合同并完成构建/部署/实机验证；完整goal仍active，无commit/子代理。下方 notification/session 等是历史检查点。

当前 ownership 测试宿主 **PID44108**，GUI **14388**，启动 **2026-10-18T18:31:49.9211240Z**，EXE C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe。ownership=`captures/revalidation-20261018/fx-sdk-v1/deployment-v2/report.json`；安装/本地 DLL SHA256 **811d5814f5e7990f807b8357d490348b5bd0b99038163c7ffdfe800c645af9e8**。内部恢复本批 deployment-v2/fixture/Sample Project.svp，源/副本 SHA256 **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**。每轮恢复仍要重查进程、监听、DLL、实际项目。

新 `sv_mixer_get_fx_params_v2`/`sv_fx_params_v2_t` 是独立固定版本，旧公共结构/函数签名保留。指针无关200B snapshot含全部26个标量：room、三个有序 freq/gain/q filters、独立lowShelf、compressor attack/ratio/threshold、reverb type/preDelay/decay/dryWetRatio；double保留官方数值，不套旧结构单位/范围或添加不存在字段。生产私有C模块sv_fx.c复用GUI/session/catalogue/wrap/invoke/release owners，严格验证完整schema并在GUI内清理外层native owner，输出失败不改；旧live FX函数仍UNSUPPORTED，mock v2明确UNSUPPORTED，无假投影或猜DSP偏移。两套export/build更新，mock def由工具重生成。

新 static-v1/v2/v3 共6函数和closure表完整字节匹配flat RVA，builder固定3 filter及freq/gain/q再次确认。11条原始FX基线61RPC通过。隔离生产reader23调用/23释放/0失败，含错类型、调整后this、畸形/额外/重复键、错误数组长度、错误tag、未知type、分派/session/wrap/invoke/cleanup失败及输出保留。完整SDK build-v1、adapter build-v1和规定离线回归均terminal0，compiled inputs见built-sources-v1/manifest.json。后续产品仅旁注。

deployment-v1终止旧PID46284后5秒未退出，未复制/重启；原失败保留。后续用真实OpenProcess WinError87和零监听确认其已消失，通过新增受限resume恢复部署；6项离线guard测试通过。没有因超时直接认定退出，也没有再次终止/管理其它宿主。新进程DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP。

`sdk-live-v4` 示例及FX-only变体各72RPC/56实际C/2857检查，合计112实际C、144RPC、22配置。正常/重复、NULL/错Track拒绝、两个cold SDK环境重建、原生GUI类型检查/零参数getter/唯一外层清理和caller snapshot跨调用/GC保留全部通过；变体覆盖全部effect开关、非零参数/正负EQ gain以及clean/hall/room。独立verification-live-v1从raw RPC、raw200B C bytes、host事件和文件复算 **6519项通过**。6条lifecycle RPC在外层report另存。内部恢复/10s存活、原文件和副本哈希通过；content-live-v1另4907RPC/3770文件比较通过。

保留sdk-live-v1辅助printf格式编译失败、v2缺attributes证据导致JS初始化失败、v3的11项探针分配owner失效导致retention失败。v4仅修正工具，没有改DLL/预期值。详情failures-v1.md。4处IDA函数注释保存/逐字回读4/4，ida-checkpoint-v1.json；当前IDB SHA256 **aa097bf1d2d2a323f7411ef733d11159ea421ee53d030999f5eb34a27bec5944**。ABI定义及consumer旁注已更新。最终复算、guard和源码快照入口为本批verification-v1.json及verification-v1-sources/。

下一项仍先查：临时编辑态、真实安装/激活声库、其它读取/所有权/generation和未验证导出。数值Note C bare/_in_group消费者缺完整GUI/type/官方setter路由及selection已判错，禁止直接live试探；相关读取前提具备后修复再验证增删改。FX本批不证明setter、undo、有效音频、被删除模型或edit-overlay；全目标未完成。

最新检查点 notification-chain-v1（2026-10-18）：本轮 progress，已修复public history的GUI/type/错误边界，取得官方通知链与真实C worker历史操作的实机证据。完整goal仍active，无commit/子代理。下方session-foundation等为旧检查点，不沿用旧PID。

当前专用 **PID46284**，GUI **40392**，启动2026-10-18T18:11:21.4556890Z，EXE C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe；ownership=本批deployment-v1/report.json。仅停止已实时确认ownership的旧PID21844，DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP启动。安装/本地DLL SHA256 **7c17db237935ec02c440c80e871f3fbf6546f8c38324594402edbbc5031fb4de**。内部恢复本批deployment-v1/fixture/Sample Project.svp，源/副本SHA256 **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**。恢复工作仍须重查实际身份、部署及加载路径。

本轮已重读目标，transport-v1实时确认旧PID21844/安装DLL/10s存活。静态提取13个函数、实际三组四个listener及表，字节匹配输入。140BD0CD0不是engine/document接线：读取General/interfaceLanguage后调用getTranslations并写env+20h翻译缓存。14159CC90原始邻域包含非代码标识及相邻表，不当成6个方法。BEAB20 helper本身仅静态确认；onset BODY内联同样descriptor/post模式，不能将后者实机结果冒充helper入口调用。

readonly-v1为6RPC/23检查，GUI枚举4个callback，finish同步后代无post/dispatch；mutation-v1为23RPC/70检查，官方已验证Note.setOnset +16在finish前就通知全部4listener，undo/redo/undo正确读回并重复通知，源/副本/恢复/10s存活通过。mutation-v1历史status标签误沿用notification_readonly_passed，必须同时看mutation=true及4个phases，不能据标签称其只读。当前工具已区分结果。

已发现并修复公开C history操作在caller线程解Project/调用宿主且newUndo缺slot仍OK：现在同步GUI、Project RTTI调整、manager最小span、typed签名集中layout，缺manager/slot/dispatch返回NOT_READY；wrong receiver INVALID_ARG。undo/redo保留真实bool语义，成功后仅结束已有active session。隔离新history切片0失败/2native boundaries/4steps；旧fixtures补足真实Project需要的managerspan。首次宏替身重名编译失败、第二次测试缺固定基址12断言失败均保留（无host调用）。完整SDK build-v1 session44746、adapter build-v1 session67251已terminal0。

deployment-v1 handle18316已terminal0。history-worker-v1 handle76636为19RPC/115检查/8history C；v2 handle18404增加空历史native false与active成功finish分支，**19RPC/140检查/10history C通过**：NULL new=-2、wrong Track new=-3，非法/空undo/redo false，无错误native进入；合法newRecord/Project RTTI/manager/undo/redo/undo全部GUI40392，cursor-1/+1/-1，onset与独立文件原值/+16往返；active成功仅finish一次，inactive/empty无finish。所有3组共4listener同步进入/返回，已知Note descriptor路径匹配active Project；其它root通知可被Document过滤。异步async1先入队无同步callback、之后async0分发，原始观测保留，不证明任意排队绘制已完成。

content-live-v1 handle76663为4907RPC/3770文件比较通过。初次独立verification-live-v1 handle81129共645项中10失败：复算器误要求async1立即4callback且其它root也必须匹配active Project；原工具/报告保留，按静态分支修正，不改产品/不重跑实机掩盖差异。完整verification-v1=14253项全过（raw RPC、完整同步调用栈/路径、三组四listener、native C/RTTI/manager/cursor、file读数、构建/PE导出/272宏及当前部署）；最终verification-v2补数值consumer仅注释的等价检查，共**14254项全通过**。final-guards-v1记录public/core guard及self-test、Python语法和diff空白检查均0；最终源码/文档哈希见final-checks-v1.json及final-sources-v1，不因仅更新旁注/文档重建或重跑实机。

IDA15函数注释保存并15/15逐字读回；ida-notes-v1/v2与ida-checkpoint-v1保留，当前IDB SHA256 **944a4b5553bd6e2782be226b46551d0f4e4b0cb013d8ef044114fb711343acf4**。历史session批次的IDB哈希只对应其保存时点。8个build源码及manifest在built-sources-v1；后续产品仅旁注。无遗留build/deploy/probe handle。

下一步仍先查：FX公共schema、临时编辑态、真实安装/激活声库与其它读取缺口。源码确认数值Note的bare/_in_group公开C消费者缺完整GUI/type/官方setter路由（sv_access旁注RV FAILED）；禁止用这些未修正接口做live修改，官方bridge.setOnset的通过不等于它们通过。selection setter已判错、所有权/8导出及完整增删改仍未完成。同步通知链与一个onset历史不能证明全部dirty、异步UI、合成或所有动作undo语义。

最新检查点 session-foundation-v1（2026-10-18）：本轮 progress，修复源码错误后重用 dead coroutine，完成构建/部署/实机/内容回归和证据复算。完整goal仍active，无commit/子代理，脏工作区保持。下方 PID71416/52124 等为旧进程。

当前专用 **PID21844**，GUI **35004**，启动2026-10-18T17:54:32.8773740Z，EXE C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe；ownership=本批 deployment-v2/report.json。只停止已核对ownership的旧PID71416，DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP启动。安装/本地DLL SHA256 **ad7ad1ccf5a3379f1290dbbc6c0b28bbc4477cc48362acbe3ad1029bb17cffe5**。已内部恢复本批deployment-v2/fixture/Sample Project.svp，源/副本SHA256 **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**。恢复工作必须再查实时身份/部署/加载路径。

session 静态证据否定 Lua skill 的 observer 未初始化和第三参数说法：baseCtor 清零 observer+78h，source slot9 是 void(env*,const char* const*)，observer 借用且环境析构不删除它。此前基线发现真实 env+8 未接线，document() fallback 掩盖了它，已修正。新 observer 五槽及同步 GUI 生命周期在源码中，RPC session.eval 仍禁用。

本轮 sdk-live-v4 在第13个 C 操作复现运行时错误后的 dead coroutine：height0→-1，status0→2，baseFrame true→false；原报告失败保留。依据官方 runner 的错误销毁路径，已修复 SDK 在 source 返回后 discard，无 fake finish，下一次 eval 重建，释放失败时不得重用。不会回滚错误前模型修改。隔离生产切片0失败，7/7环境释放、11源码调用；完整离线runner61079、SDK build-v3 session32667、adapter build-v2 session41837均terminal0。部署2479、实机14503、内容70396、复算58314/79398均terminal0；无遗留build/deploy/probe handle。built-sources-v2及manifest保留实际编译输入，后续产品仅改注释。

sdk-live-v5：9RPC/260checks/**26实际C操作**通过；两次重建、cold eval、worker begin/finish/end/wire/document、nested begin、成功返回值、compile/runtime/invocation错误及恢复、>17KB尾部、文件独立期望的11轨/duration、SV:finish、NULL/empty/invalidUTF8均通过。错误后只在source.leave之后release/dtor，无finish计数；连续成功eval保留Lua全局，报错销毁后新环境不保留。原副本恢复/10s存活/源副本哈希通过。content-live-v1另4907RPC/3770文件比较通过；verification-live-v2复算291项、完整verification-v1复算13880项通过。最终verification-v2加入旧基线/完整C序列/IDA记录重放，共**13895项全通过**；最终文档及源码哈希另存final-checks-v1.json和final-sources-v1，不因仅更新注释/文档重建或重跑实机。

IDA15个函数保留旧注释追加本批静态证据，并为4处追加sdk-live-v5实机结论。notes-v1/v2与原抽取保存；MCP save成功，15/15逐字回读，ida-checkpoint-v1.json。当前IDB SHA256 **96f197a37658b6ff90f464de5eed90eaab486ac759eeb6078eb81be55e686f78**。Python语法/规定public-core guard及self-test/相关diff空白检查通过。verification-live-v1因引用不存在的before导出快照而工具失败，原工具及failure.md保留，后续改比较实际PE导出；所有sdk-live-v1..v4失败保持不变。

范围限制及下一步：本批验证同步只读source/基础生命周期及错误分支，不证明异步/挂起脚本、全局重绘、dirty/通知或完整observer/undo语义。SDK observer的finish仍只计数/deactivate；旧RPC session.eval保持禁用，历史poisoned wording不作为当前C证据。继续先查；追踪官方runner/observer实际模型通知，解决适用的session前提，再进入增删改。selection setter已判错、临时编辑状态、FX公共schema、真实安装/激活声库、其它所有权/8导出及完整CRUD仍待核验。禁止调用已判错ABI试探。详见该批failures-v1.md。

最终project-open-json-v1/verification-v2已14,671检查通过；v1唯一失败为验证器没有忽略注释增加的5个空行，diff已证实仅空行，原失败和快照保留。比较修正后未改产品／DLL；末次文档／源码检查点verification-v3。当前PID52124，所有本回合build/probe handles已terminal，整体goal仍active。

最新检查点（2026-10-18）：captures/revalidation-20261018/project-open-json-v1/。本回合progress：收尾root读取批次（原最终verification-v2=14561检查／15IDA注释保存回读）后，继续修复其Unicode escape失败；完整goal active，无commit／子代理，脏工作区保持。

只改ui.open_project路径handler：yyjson解码＋复用bridge_copy_string/ok/err；params.path非空／类型／NUL／解码后<512B校验在SDK前，filename/id用JSON序列化。共享core owner不变，公共代码／exports／271宏值不变。其它legacy helper和method-name escape路由仍有范围限制。新增生产handler切片测试接SDK stubs，8SDK calls／7reset／0失败，含UTF-8/surrogate/escape、512B/NUL、JSON结构、返回容量和拒绝顺序；不能用stubs证明host加载。

SDK build-v1因从repo root调用batch导致相对guard路径失败，无编译部署，原log保持；build-v2从sdk工作目录执行完整build／规定回归成功（session76236 terminal0），adapter build-v1成功（session89222 terminal0）。两次apply_patch context拒绝无修改，failures-v1.md留存。before-v1保存9文件及manifest；built-sources-v1保存5个changed编译输入和hash，最终检查去注释后与当前一致。

deployment-v1 session88076 terminal0，只停止ownership及实时身份匹配的旧PID31016。当前专用 **PID52124**，启动2026-10-18T17:25:20.3111490Z，GUI **36360**，EXE C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe；DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP。ownership=本批deployment-v1/report.json，安装／本地DLL SHA256 **c197366bc53523e31c5397ba2582cef1d44e05aab2afd6eb3825b369149556b8**。已加载并恢复本批deployment-v1/fixture/Sample Project.svp，源／copy仍SHA256577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。下次恢复重核实时身份／DLL／loaded path，不沿用旧root PID31016。

escaped-retention-v1 session89174 terminal0：28RPC／204检查／28真实C，默认ensure_ascii=True Unicode中文/emoji surrogate路径成功加载／读取，ASCII caller filename copy跨重载、Unicode copy跨恢复保留。12normal worker casts全GUI36360／84Ref ends对file，结束恢复原副本路径11tracks、10s存活。root旧retention-live-v1失败及literal-v2成功保持原始状态，后续成功来自已重建新DLL。rejections-live-v1 session20156 terminal0：20RPC／60检查／13拒绝，12JSON invalid params无SDK进入，missing.svp仅SDK一次，全部无native open；旧Project handle filename可读不变。探针只观察SDK/native入口，不NativeFunction，不Lua／setter／UI输入。

content-live-v1 session57937 terminal0：4907RPC／3770文件内容比较通过。verification-live-v1复算1040项通过；最终使用tools/verify_root_reads.py --live --checkpoint --retention-run 本批/escaped-retention-v1 --current-deployment 本批/deployment-v1/report.json --content-run 本批/content-live-v1 --rejections 本批/rejections-live-v1 --out 新captures目录。核对raw内容、source/build／共享owner／导出／宏／实时身份／IDA和23sources。当前无遗留build/probe session；最后产品仅旁注，无重复构建部署。IDA沿用root已保存15注释，hash05c8fcb4a66949a52ab574f68bc4489deeb24cd4c8d13c9e5535e2a78bcd1a44，wire变更不新增native ABI结论。

下一项冷session/environment construction／observer／GUI同步完成合同及其它读取前提，检查已有foundation等证据后续接，避免重复调查。不要直接试探已判错selection setter receiver／参数顺序。FX公共schema、真实安装激活声库、其它消费者所有权／generation ABA、8剩余public exports及完整增删改未完成；goal继续active。下文旧“当前／最新”仅为历史。

---

最新检查点（2026-10-18）：captures/revalidation-20261018/root-reads-v1/。本回合progress：重读目标原文并核对实时进程／ownership／DLL，隔离Unicode加载失败，完成root批次retention、完整内容回归、ABI旁注及IDA持久化。前一goal turn只给prompt，无新增核验证据，属no progress；本回合已采取安全实机行动。完整goal active，无Git提交或子代理，保留脏工作区。

七getter已构建部署：当前Project／Editor／Playback、Editor当前Track／Ref、Project filename／duration。共享同步GUI callback检查RTTI和完整span，根清缓存不fallback；Project lazy begin/wire移入GUI但冷session／observer尚未证明。filename为GUI copy→原caller FLS，duration为typed GUI int64(Project*)。layout原269宏／public代码／exports保持，新增Editor TD与270h span，host两typedef集中。隔离root／选择／失败及7种文字getter测试通过，57/57文字copy释放、85GUI casts；SDK v1嵌套dispatch stub／Project fixture失败保留，sdk-build-v2和adapter-build-v1 terminal0。

当前专用PID31016，启动2026-10-18T17:11:44.5086910Z，GUI34760，EXE C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe；DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP。ownership为本批deployment-v1/report.json；本地／安装DLL SHA256 ef47f65fe244e955646e9993a29439e11e1c6563a3ac433787371cc90e891170。加载并恢复本批deployment-v1/fixture/Sample Project.svp，源／copy SHA256仍577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。恢复工作需重新核对身份／loaded path／DLL，不沿用旧PID状态。

baseline-v3：21RPC／52检查／14C正常值一致，旧Editor helper在worker、filename为host借用。sdk-live-v1：21RPC／176检查／22C含8拒绝，9normal worker casts全GUI34760。三个root slot2为inline完整invoker，其它四项closure+8 trampoline。duration native max42 Ref ends，每项匹配文件clip／last sorted note／audio+tempo oracle；249182796800由132.43133333333333秒伴奏决定，naive note max242726400000错误；音频有理数oracle249182796799，明确1blick容差。根／selection没有序列化选择oracle，不能声称完整选择／删除寿命。

retention-live-v1：Unicode路径第22条open请求sdkCode-3失败，原始证据保持，finally恢复原副本。旧Audit json.dumps默认ensure_ascii=True，legacy json_get_string不unescape。仅给探针增加--literal-utf8及保存request_json，未修改产品：retention-live-v2同DLL／PID下28RPC／204检查／28C通过，ASCII caller buffer跨Unicode重载保留，Unicode caller buffer跨恢复保留；确认源／copy、恢复11轨和10s存活。v1的retained_unicode实际是ASCII，不能把它当成功。生产wire编码限制仍待修复；未用native Frida调用／Lua／输入模拟兜底。

content-live-v1 session32625已terminal0，4907RPC／3770完整文件比较通过。verification-live-v1复算954项全过；最终checkpoint补raw content replay、实机identity／DLL、269旧宏+2新宏、public/header／exports／IDA及16source快照。当前没有遗留build/probe session。15处IDA注释保存并逐字回读15/15，ida-checkpoint-v1.json，IDB SHA25605c8fcb4a66949a52ab574f68bc4489deeb24cd4c8d13c9e5535e2a78bcd1a44；本回合重新核对保存证据和当前IDA字节，ida-static-readback-v1.json。末尾产品仅注释，不重复构建部署。

下一项：先修ui.open_project JSON escape解码（保留失败、覆盖反斜杠／Unicode／surrogate／长度／错误类型／嵌入NUL及不触及宿主的拒绝语义），再继续冷session／env／observer和其它读取前提。不要试探已判错selection setter receiver／参数。FX公共schema、真实安装激活声库、其它结果所有权／generation ABA、8剩余public exports及全增删改仍未完成。下文旧“当前／最新”保持历史语境。

---

最新检查点（2026-10-18）：captures/revalidation-20261018/timeaxis-reads-v1/。本回合progress：四个TimeAxis getter修正／构建／部署／实机／恢复及证据整理；完整goal active。重读目标原文和当前source，核对旧PID73884／hash／ownership／工程后开始，无Git提交或子代理，保留脏工作区。

sv_access共用TimeAxisRead同步GUI callback、nav_typed和nav_array_entry，校验Axis及typed span；signed int32 counts不再>=100000归零，entry检查完整所选8B slot／溢出和24B私有descriptor，再把snapshot复制到caller out。失败out不变；null/negative/wrong type INVALID_ARG、valid count越界 OUT_OF_RANGE、dispatch/storage/negative count NOT_READY。空count无需有效array即可按越界返回。四实现从sv_live迁入，公共签名／exports／269宏保持。before-v1留5份source和manifest。原有静态证据复用；IDA本次逐字核对allTempos/allMeters/两个builder及既有注释，ida-static-readback-v1.json。

baseline-v1（session30494 terminal0）：10RPC／91检查／20C=8normal+12bounds，sample值正常但worker0cast。SDK build91825／adapter40816都terminal0，logs各*-build-v1.log；原mock和legacy warnings保留。新增生产隔离测试100000/100001/INT_MAX count、100001st selected slot、int64>2^53、NULL数组／descriptor／空/负count、wrong receiver、cast/dispatch失败、adjusted Axis、slot／descriptor保护页与slot溢出，全过。巨大count／guard page等不是实机大工程证明。

deployment-v1 session51551 terminal0，只停止实时ownership旧PID73884。当前专用PID38668，启动2026-10-18T16:54:26.0479070Z，GUI8852，EXE C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe；DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP。安装／本地DLL SHA2561f0b58852558712b2799beb21c3affcc86ec0cb86abb7e8fa05c67c0c4e56ac1。内部加载本批deployment-v1/fixture/Sample Project.svp，源／copy仍SHA256577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。恢复工作仍须重查身份／部署／loaded path。

sdk-live-v1 session75366 terminal0，10RPC／104检查／24C，sample tempo/meter各1，12worker casts全GUI8852。markers-live-v1 session85383 terminal0，21RPC／271检查／64C，包含sample和time-only derivative五tempo／五mixed-meter及非零blick；32worker casts全GUI8852。与file/official完整列表一致，meter blick由此前拍号独立积分；每case16 NULL/wrong type/negative/one-past/INT_MAX拒绝，entry失败out unchanged，成功tail guard不变。只修改生成副本time，非time含voice完整相等。已经内部恢复本批byte-exact sample，handles清理、10s survival和hash通过；没执行setter、Lua或输入模拟。

scalar-regression-v1 session31686 terminal0：272RPC／1285检查／139位置／292C通过；content-live-v1 session18666 terminal0：4907RPC／3770独立file比较通过。verification-baseline-v1复算156项，verification-live-v1复算886项全通过；最终verification-v2再重放raw content／scalar并核对current identity/DLL、269宏／public code／exports／IDA和10source快照。IDA四处保留旧注释追加，MCP保存、逐字读回4/4；ida-checkpoint-v1.json，当前IDB SHA25691f0784feee6c5886047b0e195ab11a425ddae5521f000a9718a4a0234310308。最后产品仅注释，没再次重建部署；无遗留build/probe session。本批无工具或构建失败，先前失败记录不变。

下一项root/editor及Project fileName／duration：sv_get_current_project仍在caller解document/project并可能隐式wire；sv_get_main_editor在caller取active window/field且fallback到缓存；editor currentTrack/currentGroup仍caller直接读；Project fileName返回host借用String，duration虽GUI调用却缺callback内Project RTTI。先静态重核对应receiver／ownership和现有证据再做baseline，尤其不能因旧命名就调用selection setter（已判错receiver/参数）。selection／observer／eval／finish、FX公共schema、真实安装声库、8导出及完整CRUD等goal缺口继续未完成。

---

最新检查点（2026-10-18）：captures/revalidation-20261018/model-scalars-v1/。本回合为progress：修正七个标量读取的GUI／type边界并构建、部署和实机验证。前一回复仅提供goal prompt，无新增核验证据；本回合已重读目标原文并实时核对旧PID62772／部署／ownership后继续。完整goal active，无Git提交／子代理，保留脏工作区。

sv_access新增共享ModelScalarRead：Ref time/pitch、Mixer gain/pan、Track bounced/mute/solo在同步GUI callback内检查receiver RTTI／span并读字段；mute/solo同时验证embedded Mixer。Mixer两实现从sv_live迁入；269宏值、公共header代码及导出保持。static-v1经IDA MCP提取37函数／16闭包表并匹配固定输入；bounced VA是三参BODY，不是bool(Track*)。五份before源码和manifest保留。

baseline-v1失败13RPC／58checks／4读取位置，只tracks[0].mute.GUI.targets：Frida不记录同线程NativeFunction的嵌套hook，错误要求GUI events必须出现。原始tool.py、JS、RPC和failure保留。v2只对worker触发GUI的cast作完整断言，272RPC／1257检查／139位置／278C通过，但仅mute/solo导航44casts；源代码仍证明字段在caller读。failures-v1.md解释范围，不改写失败。

SDK构建session33541、adapter85395均terminal0，日志sdk-build-v1.log、adapter-build-v1.log；原mock/legacy warnings保留。生产隔离测试新增int64／int32极值、time超过2^53、bool组合、double分数、wrong receiver/embedded Mixer/NULL、adjusted Ref、dispatch/cast失败，全过。它们不证明实机极值和bounced true。

deployment-v1 session71120 terminal0；只停止已实时确认ownership的旧专用PID62772。当前专用测试宿主PID73884，启动2026-10-18T16:44:27.6995690Z，GUI70168，EXE仍C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe；DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP。本地/安装DLL SHA256 b470a68797835c2167d79f58c8fe72e3349983bd53ded4a5b3811a10e59f75bf，内部加载本批deployment-v1/fixture/Sample Project.svp。源/副本SHA256仍577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。恢复时必须重查身份／加载工程／部署。

sdk-live-v1 session69787 terminal0：272RPC／1285检查／139正常位置／292实际C（278normal+14拒绝），42Refs的time/pitch、11Mixers gain/pan和11Tracks bounced/mute/solo。GUI和worker C均与official一致；bounced11项无序列化file oracle，其余128处匹配独立file。161normal+7reject worker casts全GUI70168，五参／typed返回均留证；7getter各NULL及known wrong type拒绝、handles清理／10s存活／fixture哈希通过。源码和ABI旁注同步，不宣称临时状态／删除／并发／audio／setter undo。

content-live-v1 session61665 terminal0，4907RPC／3770完整文件比较通过。初版复算verification-baseline-v1=1745、verification-live-v1=3951全部通过；最终verification-v2还重放完整raw内容并核对当前进程/DLL、公共header／exports／269宏／IDA及11源码快照。IDA7处函数注释保留旧文追加、MCP保存、逐字回读7/7；ida-checkpoint-v1.json，当前IDB SHA2563cff061d805c23625d8eb9da0630ccaaffb2f514f8d6eb0eec0de99bfca3c976。最终产品仅注释，未重复构建部署；未遗留构建／probe session。

下一项TimeAxis counts/entries：sv_live.c的ta_mark_count仍caller读且有<100000人为上限；tempo/meter entry只检查array起点，未完整selected8B slot与entry span／GUI RTTI，错误应保持输出不变。已有scalar-boundary-v1静态与非零fixture值证据可复用，本批static-v1也提取相关函数，但不是线程安全认证。随后root/editor及其它读取缺口、selection／observer／eval／finish、FX公共schema／真实声库／8导出和完整CRUD仍未完成。不要调用已判错ABI或把阶段通过当goal完成。

---

最新检查点（2026-10-18，父子模型导航）：captures/revalidation-20261018/parent-navigation-v1/。完整goal active；上一目标回合是progress（Note导航修复／部署／实机与47778证据检查）。本回合读取目标、核对旧PID79432／hash／工作区后继续。无Git提交／子代理，保留脏工作区。

六公共C路径Project.track、Track.ref/mainGroup/mixer、Ref.target、Project.axis共用sv_access.c的NavPointerRead同步GUI回调，校验receiver/child RTTI、count/index、选定8B slot与算术溢出；mainGroup在一次callback检查Track→主Ref→Group。Project.track由sv_cores迁入，Project.axis由sv_live迁入。内部mainRef仍委托规范ref0，无公共导出。全部269宏值和公开签名／export集合保持；public明确借用寿命及NULL失败。before-v1留8改前源码。

baseline-v1（52086退出1）setup误请求内部sv_track_get_main_ref导出，Frida错误／tool.py／JS／3RPC／15检查保留，无目标C调用。v2移除内部别名的export请求，只测六public入口，baseline-v2（7723退出0）433RPC／1414检查／236C、118上下文正常值一致但worker只有64次count-related cast，caller-thread array/embedded读取和child缺check源证据确认。private mainRef在生产隔离测试验证；不新增导出迎合工具。

test_layout_semantics.c扩展六路径、internal alias、NULL／负／one-past／INT_MAX、错误receiver/child、NULL target、无效mainRef、count状态、dispatch/cast失败、独立adjusted Project；guard页选定slot拒绝／array地址溢出／有效4097Track与4096extra均过。SDK33929、adapter26738均退出0，日志sdk-build-v1.log／adapter-build-v1.log；compiler版本build-tools-v1.json。没有以隔离fixtures证明实机并发／大工程。

deployment-v1（54493退出0）按ownership及实时身份只停止旧专用PID79432，DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP新建专用PID62772，启动2026-10-18T16:31:07.6048300Z，GUI32696，EXE仍C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe。DLL本地／安装SHA2569f3e6008f0c7a2ea335260b8c4c5100150cb09f65076b0572148a6e33a32f718。内部加载本批deployment-v1/fixture/Sample Project.svp，源／副本SHA256仍577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。恢复时必须重查。

sdk-live-v1（25330退出0）433RPC／1676检查／284实际C，118导航位置：11Tracks/42Refs/42targets/11Mixers/11mainGroups/1Axis。GUI C与worker C都等于official typed leaf raw，轨道名/引用offset/目标UUID name count/mixer gain/tempo列表vs独立文件；247 worker casts完整args/target/typed链全GUI32696。48index/NULL/已知错误type拒绝，handles清理/确切10s survival/fixture hash过，无模型mutation/reload。verification-v2从rawRPC/native/file重算5469检查通过。

note-navigation-live-v1（59575退出0）3351RPC／10786检查／451Notes／1998实际C回归通过。复用verify_note_collection_evidence.py允许读取captures下兄弟批次live report，首次note-verification-v1 failed34172项只scalar identity：旧scalar本来属于PID79432，错误与新Note PID62772混比。已留failed报告及准确tool.py，修改为各份证据对自身ownership，live report单列路径/hash并注明旧build/scalar历史身份；note-verification-v2为34173检查通过。没有新host重试或产品修改。content-live-v1（72422退出0）4907RPC／3770完整文件比较通过。

ABI字段和actual C旁注更新；IDA五处函数注释保留旧文追加、MCP保存并逐字读回5/5，ida-checkpoint-v1.json；最新IDB SHA25647a1d18eeae388c5e0dbf2397b52502490c547ea3e8396e89244ad155487d4f9。最终verification-v3聚合parent、Note复算、完整content原始响应及3770字段、实时身份／DLL／PE导出／269宏／IDA和13源码快照。末尾产品仅注释，未重复构建部署；没有遗留build/probe session。

下一项其它raw标量读：Mixer gain/pan、Ref time/pitch offsets、Track bounced/mute/solo、TimeAxis entries/counts，及root/editor读取的GUI/RTTI边界。pointer getter派发后caller再直接读字段仍在caller线程，不能宣告整条路径安全。Note/parent返回皆borrow，caller保持模型有效，删除/并发图修改未证明。selection/observer/eval/finish、FX schema、真实安装激活声库、8剩余公开导出/支持和完整CRUD仍未完成。下文“其它父子指针待做”按旧时点适用。

---

最新检查点（2026-10-18，Note指针导航修复）：captures/revalidation-20261018/navigation-pointers-v1/。完整goal active；上一目标回合是progress，已部署数量/index并取得451Note集合锁基线。本回合读取goal原文、重查旧PID33380／DLL／工作区后修复并实机复验。无Git提交／子代理，保留原脏工作区。

sv_access.c两个Note导航getter共用NoteAtRead/note_at_main：同步GUI、Group RTTI／span、count边界、官方70EB40(collection=group+58h,int32 index)、返回Note RTTI／span。没有SDK直接数组读取。layout新增实际消费的SV_VA_NOTE_COLLECTION_GET／SV_GROUP_FIELD_NOTE_COLLECTION与SvHostNoteCollectionAtFn；旧267宏值保留现269。public只补borrow／zero-based／NULL失败合同，无签名／导出变化。before-fix-v1保留7份改前源码。原baseline-v1/v2及其失败不变。

test_layout_semantics.c执行真实完整62B helper，IAT指向检查顺序并使用Win32 critical section的wrapper；9次locked lookup，包括NULL／wrong child／child cast失败、adjusted Group接收者、lock内count改变后native重查、nativeunsigned负／one-past；SDK另测NULL／类型／派发／负index／one-past／INT_MAX／空／负count。SDK build52325已退出0（含规定回归），adapter68150已退出0；日志sdk-build-v1.log／adapter-build-v1.log。build-tools-v1.json记录gcc/g++13.2.0。没有把隔离测试称作实机并发／删除保证。

deployment-v1（13847已退出0）按ownership与实时身份仅停止测试PID33380，DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP 新建专用PID79432，启动2026-10-18T16:17:11.1789890Z，GUI85468，EXE C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe。DLL本地／安装SHA256c69cfe818b67717f426fddb00754dddb7a3a99ae67451f5d9e44613d160ea715；内部加载本批deployment-v1/fixture/Sample Project.svp，源／副本仍577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。恢复时重查身份，不直接沿用PID。

sdk-live-v1（64511已退出0）3351RPC／10786检查／1998实际C。451Notes两个alias GUI／worker读数均匹配官方helper／typed Note、官方五字段与独立文件；worker46704逐条902次C query记录4510事件，Group cast→helper args/result→collection enter/leave→Note cast全GUI85468且无drop。86边界／无效输入case和11实际空主组返回NULL；错误类型已知Note被Group RTTI拒绝，NULL／负index早拒绝无需宿主调用。handles释放、确切10s存活、源／副本不变。scalars-live-v1（61071已退出0）217RPC／287检查，六数量/index入口回归通过。content-live-v1（82426已退出0）4907RPC／3770完整内容文件比较通过；没有遗留build／probe session。

verify_note_collection_evidence.py扩展--live，以原始RPC／native／文件重算verification-v3为34056检查通过、fixed_C_calls1998；最终verification-v4的--checkpoint重放content完整原始响应及3770字段，核对实时／DLL／PE导出／267->269宏／改前快照／test helper真实字节／IDA／10最终源码。ABI旁注同步fixed范围，IDA70EB40和BB21B0两处函数注释保留旧文追加并save后读回2/2，ida-checkpoint-v2.json；当前IDB SHA25695dd1bfdfe75045300dc00a4f4df028b2ad385d083f8b7af7e2ef7050722e4ea。最后产品仅注释，没有重复构建部署。

下一项明确为Project.getTrack、Track.getGroupReference/mainGroup/mixer、Ref.getTarget、Project.getTimeAxis的GUI／RTTI／数组span／返回模型寿命；现仍caller-thread路径，不因为Note通过而自动认证。Note返回borrow，无retain，调用方仍须维持group和child有效，删除后安全／并发变更未证明。selection／observer／eval／finish、FX schema、真实安装激活声库、剩余8导出与完整查→增→删→改未完成；不能宣告整体goal完成。下文“Note修复待做”仅为基线阶段。

---

最新进展（2026-10-18，Note指针集合锁基线）：captures/revalidation-20261018/navigation-pointers-v1/。此前navigation-v1数量／index已最终verification-v2为15,657检查通过、12源码快照；下面该批“final checkpoint”现已实际完成。完整goal active，指针getter尚未修复，无Git提交／子代理。

helper-static-v1独立提取14070EB40完整62B与固定输入一致。官方BB21B0调用其RCX=group+58h集合、EDX=int32 index；helper IAT1411FB4B0 lock，unsigned index检查collection+3Ch count，collection+30h取Note*，IAT1411FB4F8 unlock，RAX借用指针／NULL。实机slot地址按所属ntdll导出确认RtlEnterCriticalSection／RtlLeaveCriticalSection，不能从旧Pool命名或IDA导入目录猜；后者对slot返回None。

note-baseline-v1（57048已退出1）11RPC／22检查／0完成Note：断言期望目标helper一次lock/unlock，但工具armed窗口把其它host helper调用也收集，原失败和tool.py／JS／raw RPC保留；初版未在断言前存完整Note capture，v2修正。v2限定目标getNote BODY调用的helper activation、限制事件数并检查dropped=0。note-baseline-v2（68489已退出0）3,274RPC／5,518检查／904实际C，28库组451Notes；官方helper每条同collection enter/leave在GUI67368，返回指针等于后续official pitch RTTI Note及两个actual C getter，pitch/onset/duration/lyrics/phonemes五字段与独立文件一致。worker21860两次C指针一致，两个count casts在GUI67368；源码仍在count之后caller线程直接读数组，无helper锁／child RTTI。probe worker事件不穷举所有锁／内存访问，不以缺失事件单独判无锁；没有race／损坏复现。

handles清理、精确10s存活、source/copy hash不变。仍专用PID33380，启动2026-10-18T16:03:02.0698910Z，GUI67368；本地／安装DLL b9cc25b1f1c926800d5a1d4845061f30b404d1e1c3c80bb715084c7a8833f832，加载navigation-v1/deployment-v1/fixture/Sample Project.svp，ownership沿用该report。恢复需重查。无遗留probe／build session，无业务写入／reload／新部署。

新工具probe_note_collection_reads.py和verify_note_collection_evidence.py；verification-v1从raw RPC／native／文件重算13,908检查通过。layout Note数组／共享IAT、两个Note C getter和Project.track／Track.ref／Ref.target旁注标明PARTIAL。未新增产品宏／签名／行为。IDA70EB40及BB21B0两处函数注释保留旧文追加，MCP save后逐字回读2/2，ida-checkpoint-v1.json；最新IDB SHA256ff956d46fa5c6fef60024cd673a45498e0f640fa0b1784d6657907662c40e1ae。旧navigation checkpoint hash仅代表它保存时点，不应与新注释后IDB强行相等。

下一动作明确：集中实际消费的helper VA14070EB40、group collection+58h和Note*(collection*,int32)typedef；两Note导航alias改为共享GUI／Group RTTI／官方锁helper／返回Note RTTI读取，公共借用寿命保持调用方维持owner有效，补隔离边界／dispatch／类型测试，再SDK／adapter构建、ownership部署及实机fixed复验。然后继续Project.track、Track.ref/mainGroup/mixer、Ref.target、Project.TimeAxis的GUI／RTTI／span／返回寿命。不要把正常baseline当成修复通过；selection／observer／eval／finish、FX／声库／8导出与完整CRUD继续在goal中。

---

最新检查点（2026-10-18，导航数量／Track索引）：captures/revalidation-20261018/navigation-v1/。完整goal active，本批只闭环数量及index，未认证指针导航／删除寿命。无Git提交／子代理，保留原脏工作区。上一目标回合仅提供goal prompt、未改变核验状态；本回合读取目标原文及实时工作区后恢复实机工作。

static-v2含21完整函数／10闭包表，provider-static-v1另含BF0530，全部字节对固定解包输入一致。官方三count为Project+CC signed int32、Track+614 extras加主ref、Group+94 signed int32，没有旧C阈值。index BODY BC25C0 cast ParentObject后+28取provider；RCX=provider、RDX=typed ParentObject、vt[4]返回EAX int32，Lua加环境base。BF0530 scans Project C0/CC tracks。baseline-v1：217 RPC／281检查／118实际C，全部11旧C index等于raw+10大整数，官方1..11、C预期0..10，worker零cast。

sv_access.c新增共享同步GUI／RTTI标量reader；project count由sv_cores.c移入，count aliases复用规范getter。index先Track RTTI再ParentObject cast、正确两参provider调用；NULL provider=-1，中性失败0。移除4096／100000阈值，负count及不可表示Track total返回0。layout旧266宏保留，仅新增SV_INDEX_PROVIDER_SLOT_INDEX4和两参SvHostIndexProviderFn；+10 index保留FAILED诊断。test_layout_semantics.c生产隔离测试覆盖旧阈值、INT_MAX／溢出、独立adjusted Parent对象与provider参数、旧字段decoy、detached及失败分支；这些不证明实机大工程／detached。SDK build84794和adapter70862已退出0，日志在本批。

deployment-v1（session23770已退出0）依据ownership及实时身份仅停止旧测试PID31524，新专用PID33380，启动2026-10-18T16:03:02.0698910Z，GUI67368。EXE C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe，本地／安装DLL b9cc25b1f1c926800d5a1d4845061f30b404d1e1c3c80bb715084c7a8833f832。DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP，内部加载navigation-v1/deployment-v1/fixture/Sample Project.svp；源／副本仍577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。恢复时重查，不直接沿用身份。

sdk-live-v1（93407已退出0）217 RPC／287检查／122实际C，1Project／11Tracks／39主组库组，数量／alias及所有index0..10匹配文件／官方。worker8860的一次Project cast、四次Track/Parent cast、两次Group cast及一次provider查询全GUI67368，捕获RCX/RDX/EAX；四次错误类型拒绝中性0且GUI。handles清理、精确10秒存活、源副本不变。content-live-v1（3095已退出0）4,907 RPC／3,770文件比较通过。

static-v1函数label=index覆盖自身JSON，失败保留于failures-v1.md，工具改trackIndex并写入前拒绝保留label；static-v2重采完整；LEA提取限制映像范围排除栈位移。IDA5处函数注释保留旧文追加，save后逐字回读5/5，ida-checkpoint-v1.json，IDB SHA2564785459fca2049f8e0759ebf1b68d2045f4ef02d16ed36ad9f50f3013ebccb36。API旁注同步完成。verification-v1重算2,048项通过；final checkpoint新增完整content raw replay、实时身份／DLL、旧宏保持＋slot4、PE导出不变与12源码快照。最后产品仅注释，没有重复构建／部署；以后续verification记录为最终收尾依据。

下一项：指针导航Project.getTrack、Track.getGroupReference/mainGroup/mixer、Ref.getTarget、Group.getNote/direct、Project.getTimeAxis的GUI／RTTI／返回对象／span／寿命。静态主BODY已在static-v2，但getNote helper14070EB40尚需跟进。不要把count修正当成pointer getter通过。selection／observer／eval／finish、FX schema、真实安装激活声库、剩余8导出与完整CRUD仍未完成。旧段落“当前／最新”仅对应历史时点。

---

最新检查点（2026-10-18，Track／NoteGroup文本）：captures/revalidation-20261018/model-text-v1/。完整goal active；本段覆盖下文“这三个raw文本getter待核验／还缺9导出”的状态。保留原脏工作区，无Git提交／子代理。

extract_model_text_reads_ida.py经IDA MCP捕获static-v1：11完整函数／5闭包表。Track.getName BODY BAA490、NoteGroup.getName BB26B0、getUUID BB2470均返回owned STRING，分别读规范+38/+38/+40并retain，empty singleton除外。两setName BODY BA96F0／BB1230仅作为官方有效改名调用参考，不冒充公共SDK setter通过；完整字节与固定解包输入一致。cast-operands-v1.json记录实际LEA的NestedObject→Track TD1418AF0D8／NoteGroup TD1418AFDF0，验证器再按原始RIP指令重算目标，未信任旧类型／名称。

baseline-v1/v2初始化失败：adapter缺公开sv_note_group_get_uuid导出；mock已有该符号。v1未保存JS错误，只留下RPC identity方法不存在，属于诊断缺失；v2保存明确缺失导出错误。两轮无目标getter／setter探针执行、精确进程存活和source hash不变。baseline-v3（session84434）14 RPC／47检查，两个已导出名称getter确实native别名且worker0 cast；UUID只读官方，不称旧C通过。失败记录与tool.py原文保留。

生产修正sv_access.c：三getter共用model_text_read_main，在GUI正确RTTI／可读span后复制规范String，由原caller thread/fiber独立FLS缓存接纳。与Note共用copy_host_text_field；Automation所有权helper未改。公开借用UTF-8合同扩展到Track／组名／UUID，仍要求调用期间模型有效；不承诺mock跨修改／删除稳定。adapter/dwmapi.def及旧镜像version.def补UUID一项，mock无需改。layout原266宏值不变，无新增宿主地址／offset／typedef。

扩展实际生产隔离测试为Note3＋模型3：独立真实GUI线程，73次cast，>11KB UTF-8、6返回视图、源毒化、错误类型／NULL／派发／malloc／FLS失败、线程及fiber隔离／退出，49/49副本释放。test_native_names.c补对应RTTI stub；SDK完整build session12564与adapter28166退出0（sdk-build-v1.log／adapter-build-v1.log），public/core guard通过。最后产品只补注释，不重复部署。

当前专用 **PID31524**，启动 **2026-10-18T15:45:34.967879Z**，GUI **22852**，可执行路径C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe。本地／安装DLL SHA256 **97b518142b4ad67f4c17f13e74852b1079d1cb2529f4d778ec4013111dcfddcd**。deployment-v1/report.json按旧ownership及实时身份只停止测试PID70848，以DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP启动新宿主，加载本批deployment-v1/fixture/Sample Project.svp。源／副本保持 **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**。恢复前重查PID／start／DLL／loaded工程，不沿用数字直接操作。

所有probe已结束：sdk-live-v1（99435）218 RPC／615检查／95真实C调用，11轨＋39主组／库组的三个文本getter匹配独立文件和官方，返回指针均独立于native；worker的3正向cast及3错误类型cast拒绝均在GUI22852。retention-v1（54456）34 RPC／83检查，原caller文本跨官方改名／undo／redo／undo保留；扩展retention-v2（88356）34 RPC／91检查／21次C，还在每一阶段执行GUI新C getter：新C值等于受控修改／历史值，同时worker49432的旧文本保持原值，UUID不变。两轮都内部重载副本、10秒存活，原记录保留。它们不是公共SDK setter的完整验证、observer通知或UI重绘证明。

note-text-live-v1（33508）2,371 RPC／9,071检查／451 Notes／1,356次实际C，验证共用字段复制改动后的Note文本；content-live-v1（25018）4,907 RPC／3,770文件比较通过，随后为fresh-C扩展再次改名／恢复，最终content-live-v2（20330）同样4,907 RPC／3,770比较通过。源／副本未变。无遗留构建／probe／exec session。

verify_model_text_evidence.py从raw RPC／native观测及文件／受控history重算verification-v1为1,624检查；加入retention-v2／字节LEA重算后v2为1,810检查。最终verification-v3/report.json还重放content的全部原始请求／响应和3,770字段、逐项Note C回归、实时身份／DLL、全部266宏值保持、PE仅新增UUID／mock已有UUID、剩余8公开导出及16份最终源码snapshot。3处IDA函数注释保留旧文追加、save和读回3/3；ida-checkpoint-v1.json，IDB SHA256 **dd89a2eabd2ce389978ddf9f34b96dcaead261a1cfd609a44c38638e63933349**。ABI定义和实际C旁注已同步。

下一项继续对象导航／数量／索引的GUI、RTTI和返回对象所有权／寿命（数量截断、父子对象失效边界仍待核验）。adapter仍缺五个Note *_in_group、timeaxis_remove_meter_mark、track_add_main_group_ref、track_create，共8公开符号；实现支持也要核验，不能直接补导出冒充支持。selection／observer／eval／finish、FX公开schema、真实安装激活声库和完整查→增→删→改仍未完成；不要宣告goal完成。下文“当前／最新”保持历史时点。

---

最新检查点（2026-10-18，Note文本线程／所有权）：captures/revalidation-20261018/note-text-v1/。本段覆盖下文“Note文本线程／寿命未解决”的状态；完整goal active且不缩小为本批。无Git提交／子代理，保留原脏工作区。

已重采IDA static-v1四完整函数：lyrics BBFBD0、phonemes BBF990、language BBF090、dynamic_cast A0B4F0，完整bytes对固定解包输入一致。官方文本BODY读规范Note+48/50/B8，返回owned STRING并retain，空singleton除外，不走pitch snapshot。baseline-v1为13 RPC／34检查，原C三返回指针直接等于native字段，worker零次cast；不涉及释放后解引用，未复现UAF。

生产修正：sv_access.c扩展共享Note回调，三个文本getter在GUI／Note RTTI后malloc复制，再于原caller thread/fiber接纳。新增私有sv_caller_text.h统一FLS策略，Note三getter及Automation各独立槽，失败不替换旧副本，线程／fiber退出释放。公开合同仍为借用UTF-8，不free；调用期间Note必须有效，mock模型内文本不承诺跨修改／删除稳定。scalar RPC本就会在GUI回调结束前复制，已补旁注；legacy同表达式三getter由独立槽保证共存，未声称该legacy编码器转义／容量整体安全。

test_note_text_reads.c执行真实生产文件，以独立GUI测试线程验证34次cast、>11KB UTF-8、同时3返回值、GUI复制后源毒化、错误类型／NULL／派发和malloc／FlsAlloc／FlsSetValue失败、线程与fiber隔离／退出，25/25副本释放。Automation原隔离测试保持6/6释放。初次MinGW链接缺少无关边界stub，未跑宿主，修后通过；最终runner不用gc-sections。SDK完整构建／规定回归session93365与adapter25587均退出0，日志sdk-build-v1.log／adapter-build-v1.log。最后产品修改仅旁注，没有重复部署。

专用宿主当前 **PID70848**，启动 **2026-10-18T15:30:18.6135280Z**，GUI **15520**，可执行路径C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe。本地／安装adapter SHA256 **9a0abb2c39219b74a26359d0ce28bed033630e7ce44efdf3aaeeb01544b81729**。deployment-v1/report.json按旧ownership和实时身份只停止测试PID16028，新进程仍DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP。加载本批deployment-v1/fixture/Sample Project.svp字节一致副本，源／副本仍 **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**。每次恢复仍须核对实时身份／DLL／工程。

所有构建／probe均已结束：sdk-live-v2（session69577）2,371 RPC／9,071检查、451 Notes／1,356实际C文本调用，与文件／官方一致，3返回值先全部读取再解码，SDK指针均不同于native；非GUI14840调用三导出，3次cast在GUI15520且同一held Note。sdk-live-v1（12573）原failed保留：工具错误要求在Interceptor.onLeave内嵌套调用也观察到cast，实际0但值／指针／10秒存活正确；v2改为worker正对照，不从嵌套hook缺失判断产品缺cast。

retention-v1（49835）24 RPC／61检查：一次官方setLyrics追加“ RV 验证 🎵”，官方读回新值，undo→redo→undo返回正确；caller57224保持原三份文本四阶段不变，期间不再调用caller同getter。最后内部重载本批副本／10秒存活，源hash不变。只证明一次文本保留场景，不替代全部setter／通知／UI重绘／删除寿命核验。automation-live-v1（41785）1,570 RPC／8,536比较，351曲线／84点／2,190实际C调用，类型缓存跨其它getter稳定；scalars-live-v1（39451）3,273 RPC／5,005检查，451 Notes／2,706次六标量C调用；最后content-live-v1（52398）4,907 RPC／3,770文件比较通过。

tools/verify_note_text_evidence.py重放raw请求／响应、native观测、受控history及独立文件；verification-v5为37,012项通过，含完整content的4,907条原始RPC重放／3,770字段比较及Automation351条SDK记录。verification-v4遗漏replay.save覆盖，AttributeError(methods)是工具失败，无host调用；原版本／日志保留。最终checkpoint见verification-v6/report.json，另核对实时PID／DLL、layout全部266宏值与PE导出不变及19份最终源码快照。

3处IDA函数注释保留旧文追加，save及回读3/3；ida-checkpoint-v1.json，权威IDB SHA256 **cc1c4a7607e5528009692678c68c51d9d4eaa4bc6449989555229c026ef60692**。没有新增VA／offset／typedef。public/core guard与self-test通过。当前没有遗留构建／探针或exec session。

下一项先核验Track／NoteGroup name／UUID等raw文本getter，及导航对象返回的线程／RTTI／所有权；已有源码仍直接借用字段，不能套用Note通过结论。之后继续selection／observer／eval／finish已知前提，FX公开schema、安装激活声库真实来源、剩余9导出及完整查→增→删→改。不要宣告整个goal完成。下文各“最新／当前”只保留历史时点。

---

最新批次（2026-10-18，Note标量／pitch快照）：captures/revalidation-20261018/note-read-boundary-v1/。完整goal active；本段覆盖旧PID41352以及pitch正常态可直接读64h的覆盖限制。未提交Git、未启用子代理。

新工具extract_note_read_boundaries_ida.py通过当前IDA0994f54bbf56捕获static-v2：22完整函数／6闭包表，bytes_equal_flat_rva；pitch BODY BBEE50、纯native BEA770均先选Note+130h clone再读64h。C109B0除time flag／saved times外分配312B clone到Note+130h，C104F0在C1066D/74取走并清空。detune canonical+68h、AUTO constant true，三个文本BODY canonical+48/+50/+B8并retain String；公开C字符串寿命仍未解决。static-v1和pitch-source-static-v1初步采集保留。

probe_note_read_boundaries.py baseline-v1（session33840已结束）40 RPC／74检查，基于真实官方setPitch59→60，commit入口clone59、canonical60、native59、旧SDK60。undo→redo→undo和内部恢复原副本、10秒存活通过。源／副本保持577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098，原DLL867257c...。baseline tool.py保留原4个C getter版本；之后工具增加onset/duration，后续总6个getter，版本hash不同属于工具扩展，不改写旧证据。

生产修正sv_access.c六个Note scalar getter共用GUI／Note RTTI；pitch调用新layout的SvHostNotePitchFn和VA，time保留secondary snapshot方法，detune canonical，mode1，detached是SDK便利谓词而非官方注册。layout新增SV_NOTE_FIELD_PITCH_SNAPSHOT0x130和SV_VA_NOTE_PITCH_NATIVE140BEA770，旧264值保持，现266；公开头只补调用／失败合同。before-sources保存改前5文件。test_layout_semantics.c执行完整真实20B getter并覆盖clone/canonical不同、detune独立、time flag无关、错误类型／NULL／dispatch失败。一次本地编译命令被PowerShell对逗号参数的解析拒绝，命令未执行；加引号后实际编译／测试退出0，没有归因于ABI。

SDK构建session63795、adapter构建5862均退出0，含完整规定离线回归；日志sdk-build-v1.log／adapter-build-v1.log。新本地DLL SHA256 **0aeada82d7e272a1e38dfde38908623af78c51d531d5a975f4a82e30b99904cd**。10处IDA函数注释保留旧文追加，BEA770由sub_改名Note_readPitchSnapshotOrCanonical；save并读回10/10，ida-checkpoint-v1.json，IDB SHA256 f6d3119dcce99cbfff23e1282aef91d695acac4c7009743a4530c13f6693e3c4。

部署session30457已成功退出，工具按ownership及实时身份仅停止旧测试PID41352。当前新专用 **PID16028**，启动`2026-10-18T15:14:43.9827630Z`，GUI **56636**；本地／安装DLL仍 **0aeada82d7e272a1e38dfde38908623af78c51d531d5a975f4a82e30b99904cd**。新ownership是本批deployment-v1/report.json，工程是本批deployment-v1/fixture/Sample Project.svp，源／副本SHA256仍577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。恢复前重新核对身份，不直接沿用PID。

所有probe已完成，无遗留运行任务：transactions-v1（session6781）50 RPC／85检查／48次C，fixedC/native在commit入口59、出口60，undo→redo→undo和内部恢复／存活通过；all-notes-v1（38714）3,273 RPC／5,005检查，451 Notes／2,706真实C调用，六scalar全部与独立文件／官方匹配；worker-v1（73366）15 RPC／34检查，GUI先读6次，再非GUI **55884**调用六导出，记录六次Note RTTI+一次native pitch在 **GUI56636**且raw接收者一致；restored-content-v1（26256）4,907 RPC／3,770文件比较通过。只读模式无setter／reload；唯一合法pitch事务只构造读取状态，不代表全面CRUD／通知。

tools/verify_note_read_boundaries.py已从raw RPC／phase／独立文件及受控history重算verification-v1，12,058检查通过。最终verification-v3为12,081检查：加实时身份／DLL、PE导出集合、旧264宏值+仅2新宏、11份源码和IDA最终checkpoint；v2保留文本ABI旁注追加前的snapshot。最终ABI／消费者旁注同步，三文本字段及实际C函数旁明确记录官方owned STRING与当前C borrow的寿命／线程缺口。10处IDA函数注释追加scope，save并回读10/10，ida-checkpoint-v2.json的IDB SHA256 **ee8e774142e1cf97bb2a549e028013cef48b992efa0b4673767d8b768d2d39e5**。最后产品变动仅注释，没有重复构建／部署。

本批fixed live证据已完成（原句“仍需”与上文通过结果冲突，已更正）；当时其它类raw getter、Note文本寿命、selection／observer／eval／finish、FX公共schema、真实安装激活声库、剩余9导出和完整增删改仍未完成。Note文本的后续结论见上方新批次，其余历史检查点按原时点适用。

---

最新批次（2026-10-18，桥接句柄身份）：captures/revalidation-20261018/handle-identity-v1/。完整goal仍active；本段覆盖旧PID51772及wire generation/ABA待验证的状态，底层deleted-model weak target仍未解决。无Git提交／子代理／用户工程修改。

基线探针session81589已poll完成，baseline-v1为baseline_handle_alias_confirmed，20 RPC／20检查，旧句柄在free/reuse后读到track2而非track1，过期free使新登记项失效；同副本重载也复现project编号ABA。未构建前的7份源码在before-sources。修正core的数字解析／slot解码／代际推进，live/mock保留每槽最后token；查找核对完整ID，reset/free/编码回滚不归零，int32用尽退役。stale bare／qualified接收者-32004，stale对象参数-32602，stale free幂等无副作用。wire编号1..2147483647、同时容量512；累计分配不限512。实现旁注及docs/BRIDGE_JSON.md已更新。

SDK构建session23588、adapter构建55381均退出0，日志sdk-build-v1.log／adapter-build-v1.log。SDK包含完整规定回归；live bridge.c隔离测试还验520轮复用、512同时容量、所有槽位最后int32代际及退役后reset，mock dispatcher另验520轮／3次reset后新分配。没有为此运行不适用样例的历史setter套件。

部署session91936已完成：按ownership及实时身份只停止测试PID51772，新专用 **PID41352**，启动`2026-10-18T14:58:43.7334220Z`。本地／安装DLL SHA256 **867257c15fb5d2c21d246b7be42b856a15d009406f368084d090f222bd5cedec**；当前工程为本批deployment-v1/fixture/Sample Project.svp，源／副本SHA256仍577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。新ownership为本批deployment-v1/report.json。首次session.status timeout保留，同一宿主后续就绪，没有因timeout重启。

live-v1探针session38416已完成，identity_and_restore_passed：3,143 RPC／2,105检查、520轮生命周期、旧ID在替代分配后拒绝、stale free保留新对象、同副本重载bare／qualified旧project和旧参数拒绝。结束内部恢复同一副本并10秒存活。tools/verify_bridge_handle_identity.py按原始请求／响应重放登记、释放和重载，从文件比较名称／计数；verification-v1为9,021检查通过。normal探针相较baseline新增逐轮替代分配后的旧qualified调用／stale free，baseline原tool.py保留，不改写。

所有构建／probe已完成，无遗留运行任务：content-live-v1（session99025）4,907 RPC／3,770比较；curves-live-v1（57497）2,006 RPC／1,318比较，351曲线／84点，无blocked；lifetime-live-v1（35439）26 RPC／110检查／164事件、root／selection／currentTrack及原生retain/release/destructor通过，GUI **61328**；structured-live-v1（76454）1,526 RPC／6,901检查、451属性／11 FX通过，107个保存alt:0仍按官方省略保留差异。各probe精确进程／副本／源hash保持；structured结束另10秒存活。

tools/verify_structured_reads_evidence.py已重算本批structured-verification-v1.json，13,919检查通过。tools/verify_bridge_handle_identity.py checkpoint的verification-v2为27,454检查通过，含以上全部raw句柄生命周期重放、实时身份／DLL、PE导出集合及264个layout值不变；最终verification-v4为27,455检查，补存revalidate_live_readonly.py后共21份最终源码／台账snapshot，v2／v3保留原时点证据。最后产品变动仅注释，不重复构建部署。没有新的宿主VA／offset／签名或IDA注释／数据库保存；上一批IDB checkpoint继续按其时点适用。

下一项仍是raw C getter线程／类型／生命周期前提及其它复杂读取，之后选择／observer／eval／finish、FX公共schema、真实安装激活声库、其它所有权、9项导出和完整增删改。每次恢复重新核对PID／启动／DLL／工程，不沿用本段数字直接操作。下文各“当前／最新”保留历史时点。

---

最新检查点（2026-10-18，非零时间轴／reference pitch／mixer）：captures/revalidation-20261018/scalar-boundary-v1/。本段覆盖下文“这三个非零场景待验证／只有初始tempo-meter”的状态。完整目标active，仍按查→增→删→改；没有把load/read视作setter／undo／通知验证。

当前专用宿主仍 **PID51772**（启动2026-10-18T14:30:23.3002870Z），GUI63520，本地／安装DLL SHA256 **82656f9bb06e04b293f8448d0cbf32c2adc24f2f143ed833a33c02a452984e40**。本批实时核对了note-time-v1/deployment-v1/report.json的ownership、PID/start/path、DLL和当前工程。没有构建、部署、停止或重启宿主；结束恢复note-time-v1/deployment-v1/fixture/Sample Project.svp，源／副本仍577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。每次恢复仍须重查。

tools/extract_scalar_boundaries_ida.py经IDA MCP提取static-v1：35完整函数／15闭包表，对每表slot2 trampoline加closure+8并直调BODY的指令核对；conversion-v1另采C07D00／C07E30两核心，所有字节与flat-RVA原始输入一致。旧IDA类型和名称不作证据。

tools/probe_scalar_boundaries.py从当前原样例起读，再生成／内部加载三份派生fixture：timing-markers只增tempo／meter；time-origin仅在相同时间轴上把startTimeSeconds改为17.25；reference-mixer只改mainRef／groups的pitchOffset/mute及mixer gain/pan/mute/solo。所有JSON差异按路径限制，不改voice／database／音符／曲线／FX／引用目标。无setter、raw模型写入、输入模拟或音频播放。

matrix-v1保留failed：样例官方meter输出keys含position，探针错误期望SVP的index。静态BCE160和原始响应确认只是字段映射不同；首轮未加载派生文件、已释放自己的handles。matrix-v2纠正文件投影后完整通过：1,552 RPC／3,717检查，688次公开C调用。matrix-v3同进程／同DLL／相同fixture字节另补160次直接native转换，1,552 RPC／4,359检查通过。

具体覆盖：5个tempo（120/90/137.5/180/60 BPM，含3Q+12345非整拍位置）；5个meter，小节0/1/4/7/11、4/4→3/4→5/8→7/8→6/8，独立累计blick 0/4Q/13Q/20.5Q/34.5Q，Q=705600000；origin0和17.25。所有tempo缓存seconds、C entry读数、官方lookup／conversion符合独立文件数学。mark前后1blick、负查询／最后标记后均覆盖；秒数转回blick显式允许1blick浮点截断差。tempo／meter C negative/NULL ->-3、one-past ->-7，32B输出哨兵不变。

42个main／extra refs，实际C double读取signed int32 pitch覆盖-24/-12/-7/-1/0/1/7/12/24，时间C int64和官方均匹配文件；11个mixer覆盖mute/solo四组合、gain +/-24、pan +/-1及正负小数，C embedded指针／数值与官方／文件一致。模型值不是有效音频，直接read accessor的跨线程／RTTI／生命周期安全未证明。meter24B记录第四int32加载值全0，旧flags名称语义仍未解。

每轮最终内部恢复原副本、旧project handle在新分配前拒绝、10秒精确进程存活。随后restored-content-v1再有4,907 RPC／3,770原样例比较通过。目标仍active。

layout新增SV_TD_PROJECT、SV_TA_FIELD_START_SECONDS及C07D00/C07E30两个VA，共4宏，原260值保留，现264；有效MS x64签名double(axis*,int64)／int64(axis*,double)及两个typedef集中layout，实测直接NativeFunction调用在GUI typed receiver完成。实际C accessors／host structs／字段旁注更新。产品sv_access.c／sv_live.c只有注释改动，去注释token比较通过，没有行为或PE导出变化，不重复构建部署。

19函数／15表共34条IDA注释保留旧文追加，已save并readback34/34；ida-checkpoint-v1的IDB SHA256 **c2dc9dad8491d44df323a883ddc10544edaa2868092fb9a643aad0874773b9fc**。tools/verify_scalar_boundary_evidence.py重算原始RPC、事件、C结果及独立数学，verification-v1为10,488项通过；最终verification-v2另保存14份源码、实时身份／DLL／IDB及C/C++头编译和public/core guard结果。

当前没有遗留构建／探针。下一项应处理读取的线程／类型／生命期前提及其它复杂／范围读取，再解决选择／observer／eval／finish的已知错误；公开FX schema、真实安装激活声库、其它所有权、generation/ABA、9项导出及完整增删改仍待完成。没有Git提交、子代理或用户工程修改。下文旧“当前／最新”保持历史语境。

---

最新检查点（2026-10-18，Note时间getter修复与事务快照）：`captures/revalidation-20261018/note-time-v1/`。本段覆盖下文“SDK跳过临时分支／临时态未核验／PID54232”的状态。完整目标仍active，按查→增→删→改，不把两条构造读取状态的官方setter测试当成完成CRUD。

已确认Note+0x38 secondary vtable14159CCA8，slot1 BE9350 onset／slot2 BE9330 duration，有效`int64(void* secondary_this)`；22字节方法读取Note+0x118非零时选快照+0x120／+0x128，否则选规范+0x70／+0x78。C109B0 prepareUndo保存旧值／置flag／增加group+0x2C0；C104F0 commit清flag，继续通知／history，减少未完成计数。官方getter BODY(&env,result,CallContext*)先RTTI再调整this。`static-v1`保存函数完整字节／指令及文件比较，未单独调用flag辅助函数或raw写入实机。

旧DLL下`baseline-v3`75 RPC／174检查，onset及duration各+16，在commit入口官方返回旧快照而旧SDK返回新值，两个equal=false。新实现`sv_access.c`两个getter在GUI线程完成对象／RTTI／secondary表及函数地址校验后调用官方native getter；9项常量和函数签名集中layout，原251项值保留，现260项，无PE导出或公共合同变化。

SDK构建session30928退出0，adapter构建49489退出0；日志在本批sdk-build-v1.log／adapter-build-v1.log。完整native回归及public/core guard通过。`test_layout_semantics.c`在隔离进程映射真实22字节方法，覆盖规范／不同快照、flag0x80、int64 9007199254740995、RTTI拒绝、NULL及派发失败；不写DAW内存。

基于ownership及实时身份仅停止旧测试PID54232，部署新专用 **PID51772**（`2026-10-18T14:30:23.3002870Z`），GUI **63520**。本地／安装DLL SHA256 **82656f9bb06e04b293f8448d0cbf32c2adc24f2f143ed833a33c02a452984e40**；加载`note-time-v1/deployment-v1/fixture/Sample Project.svp`字节一致副本。源工程SHA256仍577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。恢复前重新查询身份／工程／DLL，不直接沿用这些值。

`sdk-snapshots-v1`75 RPC／176检查：两条官方setter的prepare／commit入口／出口，C与official secondary均按快照／规范分支一致；各undo→redo→undo按新取得Note handle读回正确。最终内部重载原副本、旧project handle在新分配前拒绝、10秒精确进程存活。`all-notes-v1`1,924 RPC／3,687检查，28库组451音符／902真实C读取匹配文件、官方BODY及secondary。`worker-read-v2`12 RPC／36检查：C调用者37496，两个native读取发生在GUI63520，接收者Note+38h、返回地址在adapter；单个存活且持有的Note，不是任意指针安全证明。`restored-content-v1`4,907 RPC／3,770工程比较通过，源／副本不变。

失败证据保留：baseline-v1错钩同字节但非实际slot15的B82010，onset undo finish断言失败；baseline-v2改为实际B852E0后，错误期望inactive session的redo仍finish。两轮均恢复／存活通过，v3按真实session状态重测通过。实际finish有效void(env*)，设置env+90h并尾调observer.slot1(observer,env)，返回寄存器不作结果。一次active finish后history仍可成功但session inactive时不进入native finish；两槽observer的error路径和完整重绘仍未解决。worker-read-v1值正确但hook混入宿主UI全局时间读取，v2过滤目标receiver及adapter返回地址后通过；原失败没有改写。

每项相关ABI及消费者旁注已更新；8处IDA注释保留旧文追加，save成功、回读8/8，见ida-checkpoint-v2.json。最后产品改动仅注释，未重复构建部署。证据重算工具`tools/verify_note_time_evidence.py`；verification-v1为5,851项通过，最终checkpoint另存源码及实时身份。没有Git提交或子代理。

当前没有遗留构建／探针运行。下一项非零时间轴／reference pitch／mixer mute-solo读取及其它读缺口，之后继续相关增删改前提。公开FX完整schema、选择／observer／eval／finish、声库真实安装激活、其它所有权、generation/ABA、9个剩余adapter导出及完整CRUD都未完成。下文各旧“当前／最新”保持历史语境。

---

最新检查点（2026-10-18，变化FX／属性与公开Note读取）：`captures/revalidation-20261018/structured-boundary-v1/`。本段覆盖下文旧“样例全disabled／未覆盖变化组合／缺11导出／当前PID69640”的状态；旧报告保持历史语境。目标继续active，仍按查→增→删→改推进。

已生成两份完整示例派生fixture，JSON差异严格限于FX或12个音符的attributes；SDK轮额外改变这12个音符的detune。原示例和恢复副本保持逐字节一致，不改voice／引用／其它子树。FX有11种不同配置，20个enabled效果器，覆盖每类效果器与all-on组合、正负EQ gain、不同非零room／compressor／reverb参数及clean/hall/room三类。属性12音符包含8个数值override、两种布尔组合、english/arpabet和phoneme strength/leftOffset/position/activity。完整451份属性／11份FX与native owned结果／bridge JSON／文件投影比较；alt:0仍逐条列明，不补造。

`matrix-v1`在旧专用PID69640上两例通过：FX61 RPC／795检查，属性1,526 RPC／7,211检查；内部恢复原示例副本并10秒存活。工具为 `tools/probe_structured_boundaries.py`，复用上一批Structured解码和比较，Frida在此模式只观察getter／cleanup。

发现公开声明已有 `sv_note_get_language_override` 与 `sv_note_get_detune`，但adapter没有导出；本批只在dwmapi.def补这2项。SDK及adapter构建成功、完整规定离线回归通过。按ownership及实时身份停止旧测试PID69640，部署新专用 **PID54232**，启动 `2026-10-18T14:10:56.3928330Z`，GUI线程85608。DLL本地／安装SHA256 **0a3f6b406e7581dcc644a746bc00ddca37cbd6911a71dcf88371de84640a9646**，加载本批 `deployment-v1/fixture/Sample Project.svp` 字节一致副本。恢复工作前仍需重新核对，不沿用旧PID或哈希。

SDK模式从官方getAttributes内经过RTTI确认的Note cast捕获接收者，在同一GUI线程、wrapper仍持有时调用真正的DLL导出；再与文件及官方getLanguageOverride/getDetune独立比较。`matrix-sdk-v1`保留失败：Frida的InvocationReturnValue被直接保存到外层onLeave，回调对象被复用，导致传错指针；535项SDK检查失败，官方标量检查0失败。已恢复示例副本、存活通过。修正为复制数值地址 `ptr(result.toString())`，额外记录cast地址、调用地址与同一对象现场字段；没有修改SDK读取实现来迎合错误探针。

`matrix-sdk-v2`全部通过：FX61 RPC／795检查；属性2,428 RPC／11,270检查，包含451个真实Note上的902次公开C getter调用及902次官方标量getter。12个显式English override、signed detune -18..15及原样本Mandarin／空语言／-25值均匹配文件。新增C导出可调用性和正常GUI读取路径得到证明，借用语言字符串只在Note存活期间消费，未证明跨编辑长期寿命、任意输入类型、stale指针或其它线程语义。最后内部恢复示例副本、旧handle在新分配前拒绝、10秒存活。`restored-content-v1`又有4,907 RPC／3,770完整内容比较通过。源工程SHA256仍为577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。

`tools/extract_structured_boundaries_ida.py`通过IDA MCP重新采集static-v2：6个完整函数／4个闭包表与原始flat-RVA字节一致；Note cast源／目标TD及返回站点确认；reverb getter enum0/1/2→clean/hall/room的分支／literal证据见static-v1/enum-evidence.json，不推断setter校验。layout字段／getter及两个公开C定义旁已补范围注释。六处IDA函数注释保留旧文追加、保存／回读，ida-checkpoint-v1记录IDB SHA256 `8cb8e7e38a87b64a60988efb6215fd0c055d851e2cfeeb9f91319baee1d7a3ea`。

`tools/verify_structured_boundary_evidence.py`重算原始RPC、native、C返回值、文件投影及受控差异：verification-v1共13,683检查通过，并确认PE只新增这2个导出、无删项。剩余adapter公开导出9项，mock仍另有历史缺口；公共/core guard通过。最后只有源码旁注变动，未重复构建／部署。没有Git提交、子代理、模型setter、输入模拟或声库绑定修改。

最终收尾 `verification-v2.json`增加当前监听者／安装DLL／IDA保存哈希、19份源码快照、旧layout宏值和SDK读取实现去注释后等价核对；显式确认matrix-sdk-v1/v2的DLL及两份fixture哈希完全相同，原失败探针源码保存。v1验证器源码也独立留存。快照在verification-v2-sources；这是证据／源码检查点，不增加宿主行为覆盖。原SDK失败的责任归属以同DLL、同输入、正确cast拷贝和原始C返回值为依据。

下一项继续未覆盖的非零时间轴标记／reference pitch与mixer mute/solo及Note临时编辑分支；保持读取证据作为后续增删改前提。公开FX完整schema仍UNSUPPORTED，setter／undo／通知、选择receiver/参数、observer/eval／finish、声库真实安装激活、其它结果所有权和generation/ABA仍未完成。不能从本批load/read实验推断setter拒绝边界、音频效果或完整ABI通过。

---

最新检查点（2026-10-18，结构化读取修复／部署）：`captures/revalidation-20261018/structured-reads-v1/`。本段覆盖下文旧“仅静态／目录缺项／bridge仍返回opaque handle／未部署”的状态；历史报告不改写。目标继续active，仍处于查阶段。

实际修改：`bridge.c`为未标注返回类的原生DynamicObject增加递归字典编码。模型wrapper共享vtable，使用`__ptr__` OBJECT中的weak-handle vtable区分；已知模型类继续返回handle。顶层ret_class实际为字符串Unknown，原新增分支仅判断NULL，导致首轮14个失败；修正后剩4个是前一个测试reset基础handles的工具顺序错误，调整后全部离线回归退出0。失败日志native-regressions-v1/v2保留，成功v3；另有最终定向bridge检查。字典与数组共用512项、混合深度8层，原2048字节上限保留；离线覆盖嵌套模型retain/失败回滚、空／重复键、混合预算和循环。不能据此宣称任意嵌套模型实机生命期已通过。

IDA MCP提取工具 `tools/extract_structured_bindings_ida.py` 从BA7DD0提取10个mixer注册；只给已识别零参getter推断arity，setter保持未知。`tools/generate_thunk_catalogue.py`先证明原368项C目录可精确重生成，再仅添加TrackMixer.getFxParams，总369项，三个JSON和C表一起替换；catalogue-recheck-v1再次精确重生成，未手改产物。原目录其它项不因此新获验证。已在live/AGENTS注明维护工具。

SDK与adapter构建退出0，日志sdk-build-v1/adapter-build-v1。按curve-sdk-v2/deployment-v1的ownership及实时身份停止旧测试PID46860，部署后专用宿主 **PID69640**，启动 `2026-10-18T13:58:01.8356960Z`，GUI线程54768。本地／安装adapter SHA256 **1ff855b541326c9aec8a1b42378d622ed2bb3d264c3a19af544a24e57dcc825f**。加载本批 `deployment-v1/fixture/Sample Project.svp` 字节一致副本，DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP，模块路径核对通过。恢复时仍需重查实时身份；无输入模拟或无关宿主操作。

`bridge-live-v1`：1,526 RPC／6,901检查通过，451属性／11完整FX经bridge.call返回JSON；Frida只观察官方body结果和cleanup，不调用额外native函数。JSON逐项等于owned原生结果；GUI线程观察到462个外层结果分别cleanup。属性文件预期补官方固定输出的三个缺省键，并明确记录107个保存phoneme alt:0在官方builder中缺失；不补造输出，原native-v1的107项全文件比较失败保留。该原探针另因使用Frida保留成员this.context在调用FX前失败；fx-native-v1改为callContext后11对象／400比较通过。新bridge模式的FX走生成目录，无借用gain回调调用。公开SDK FX仍UNSUPPORTED，sv_fx_params_t无法表达完整EQ filters/q、reverb type等字段；bridge可读不等于该公开C结构已实现。

样例11份FX完全相同，效果器enabled均false，虽读取了非零默认参数和嵌套schema，仍未覆盖启用状态／不同参数组合。属性也是正常保存状态，非零override及临时编辑状态、完整默认／错误／overlay合同待补。

部署后 `deployed-content-v1` 4,907 RPC／3,770比较，`deployed-curves-v1` 2,006 RPC／1,318比较全部通过。源样本与副本保持SHA256 `577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`；结构化workflow验证同一进程10秒存活并释放所取handles。6处IDA注释保留旧文追加、保存并回读，ida-checkpoint-v1记录IDB SHA256 `89e69d878acc21c16a8437701b8dbd58ddd4e5a4d13ead208b9106d157030955`。layout及实际公开FX未实现调用点已补状态／范围旁注；最后只有注释更新，未重复部署。

`tools/verify_structured_reads_evidence.py`重算原始RPC／native／文件投影，verification-v1共13,919检查通过；这是保存证据的一致性核查，不是新增实机覆盖。wire变更和限制已更新BRIDGE_JSON.md。没有Git提交、子代理或模型setter。

收尾工具 `tools/checkpoint_structured_reads.py`核对当前进程／DLL／源副本／原始请求数／IDA／目录及layout宏，并保存22份源码快照。checkpoint-v1唯一失败是工具把移除行末注释后残留的空格当成宏值变化；已按值strip修正，原失败与工具快照保留，最终checkpoint-v2。样例FX覆盖实数为1种配置／0个enabled效果器。公共/core guard与工具语法检查通过，未因此重复部署。

下一步：补FX启用／变化参数及属性非零边界的受控读取fixture（源工程及voice子树不改，内部加载并恢复原示例副本）；继续其它读取缺口／临时状态。随后解决选择receiver/参数、observer/eval、finish通知等所需前提，再按增→删→改验证。公开FX schema／导出、安装激活声库真实来源、其它消费者所有权、generation/ABA及完整ABI清单仍未完成，不以本批通过代替全目标。

---

此前检查点（2026-10-18，曲线加载差异定位）：`captures/revalidation-20261018/curve-load-v1/`。本段覆盖下文旧“原因未隔离／下一项先调查”的状态，历史失败证据保持原文。

原 `curve-sdk-v2/boundary-v1` 的 mainGroup.pitchDelta 文件600点→getter0已解释：曲线反序列化 `0x140C39440` 和组反序列化 `0x140C3CC80` 返回时，同一曲线确有600个base点；随后 reader `0x140C35950` 对每轨调用 `0x140C33C60`，将主组内容复制到临时库组、清空原主组并按引用边界转换。原主组曲线经 `0x140BE3B60`，调用点 `0x140C33F85`、DL=1，600→0。临时组没有音符时被移除，原失败文件转换后库组数0。此处是宿主加载转换行为，不能在SDK中从文件补造点；没有给getter打补丁。

`matrix-v5`：8种“主组/库组×空/12音符×mouthOpening/pitchDelta”实机对照，118 RPC，112项探针/一致性检查通过。各文件输入4点；库组全部保留4点，主组getter均0。`normalization-v1`：3例（有音符主组pitchDelta、空库组pitchDelta、原600点失败文件），86 RPC／64检查通过，完整加载函数字节核对后观察GUI线程67572的parse→normalize→getter。同一raw curve指针贯穿前后。12音符主组转换后新增库组，保留12音符／4点，主组变空；空库组4点不受影响。准确范围和原始响应在报告里，不推断任意工程或undo语义。

专用测试宿主仍为PID46860、启动 `2026-10-18T12:46:48.0050070Z`，本地/安装B44 DLL未变。每个workflow核对实时ownership后才加载fixture，结束内部恢复原字节一致示例副本、拒绝旧handle并10秒存活。最终 `restored-content-v1` 4,907请求／3,770内容比较通过；源工程、副本、原失败文件均保持字节不变。

工具为 `tools/probe_curve_load_matrix.py`，读取/加载观测，不执行setter或Lua eval。保留失败：matrix-v1错误假设主组音符数不经转换；matrix-v3/v4探针固定长度UTF-8解码包含NUL后的数据，v3还在持久化事件前断言，故该轮失败事件明细缺失；v4保留错误事件，v5修正；migration-v1误用不存在的getNumNoteGroups，v2改用已有目录的getNumNoteGroupsInLibrary。均已恢复，不改写旧失败为通过。success状态是观测/还原检查通过，不是所有输入点均留在主组。

layout新增6个正确的Automation ID/tree offset和2个仅观察输入合同的宿主VA；原243宏值不变。normalizer和clear的返回/undo合同未证明，不新增可调用typedef。相关getter/字段/消费者旁注已补证据范围。5处IDA函数注释保留旧文追加、保存及逐字回读，`ida-checkpoint.json`；仅注释和未消费宏变更，无重建/部署。

下一项继续属性/FX读取、非零边界和临时状态，及选择/observer/eval等增删改前提。原getter正常保存态证据继续有效；overlay flag、完整ABI清点、其它结果消费者所有权、generation/ABA、导出、声库安装来源和增删改仍未完成。目标active。

收尾 `curve-load-v1/verification-v2.json` 核对628项证据一致性并留存12份最终源码快照；v1仅宏计数正则跨行误计header guard的工具失败保留。公共/core边界guard、空白和工具语法检查通过；没有新增产品行为修改。

其后已接续属性/FX静态工作，证据 `curve-load-v1/properties-static-v1/`：Note.getAttributes闭包14159B770→B8A910→BBE350，Note+0x80经BCCCE0构造native OBJECT并retain；TrackMixer.getFxParams闭包141599090→B8E850→BA7750，mixer+0x58交C56AA0构造结构化结果。BA7DD0静态路径以getFxParams名字调用Lua userdata factory绑定该闭包，但当前生成目录没有此方法，公开SDK FX仍UNSUPPORTED。两个body/两个trampoline/注册函数完整字节与输入一致；这些是STATIC结论，没有实机执行结构化getter或修改生成目录。layout两处旁注及IDA两处函数注释已追加，保存/回读checkpoint在该目录；它是晚于上述628检查的最新IDB保存，旧验证哈希仅代表其采集时点。下一步检查两个结果builder及动态字典representation/所有权，修复可复现目录提取，再以文件预期核验实际属性和FX内容。

---

最新检查点（2026-10-18，公开SDK曲线批次）：`captures/revalidation-20261018/curve-sdk-v2/`。以下旧检查点保留历史语境，不覆盖本段。

公开SDK的 `sv_automation_get_type/get_points_count/get_point` 已从错误的直接String/vector读取改为独立私有C模块 `sv_automation.c`：GUI线程内按Automation RTTI检查类型，调用生成目录的官方getType/getAllPoints，解码后清理owned结果；self和数组元素仅借用。类型名复制到SDK存储，FLS在调用线程／fiber退出清理上次副本，不固定截断长度。公开头只补寿命／错误合同，mock的越界错误码改为OUT_OF_RANGE并测试失败不改输出。SDK和adapter构建退出0，新增生产代码隔离测试覆盖600点、>2^53 blick、长UTF-8、线程隔离／退出清理6/6、畸形结果和错误分支。原错误字段宏保留FAILED旁注，但已无读取消费者；test_memory不再把相同字节数称为host storage证明。

最新专用测试宿主 **PID46860**，启动 `2026-10-18T12:46:48.0050070Z`。本地／安装adapter SHA256 `b44bae9f6a3efee12e4149a0833e152d5ea45a966414a055cfc55ebc15d62edc`，模块路径核对通过。已按ownership报告及实时身份停止旧测试PID36520，使用DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP启动新宿主，加载本批 `deployment-v1/fixture/Sample Project.svp` 字节一致副本。恢复时仍要重查身份。源工程保持原SHA256，未提交Git、未使用子代理。

`sdk-live-v1`：Frida从官方getType的成功cast获取raw对象，bridge handle保持wrapper存活，再通过DLL导出的三个公开C函数读取。351曲线／84点，2,190次SDK C调用、1,570次RPC、8,536项比较、2,274条原生body/cleanup事件全部通过；唯一窗口线程67572。逐条原始RPC、分组SDK请求／响应、native事件和探针源码都保留。比较基于独立文件，不以bridge一致替代SDK证明；探针先核对5个函数的完整加载字节，NativeFunction exceptions=propagate。现有wired session／正常保存状态覆盖，不证明SDK单独首次创建环境或编辑overlay状态。

`boundary-v2`：生成一个缩小工程，只保留样本中已实证能加载的12音符库组和一个原有引用／轨道，mainRef和extraRef／voice数据逐字段不变；仅将mouthOpening曲线在原控制点时间范围内扩为600点。18曲线／600点的708次SDK C调用、687次RPC、2,819项比较和1,308原生事件通过。bridge getAllPoints的-32006是预期编码上限，原响应保留，官方逐点get的600个值与文件／SDK相符。测试结束内部恢复示例副本，旧handle在新分配前拒绝并10秒存活；`restored-content-v1`又有4,907请求／3,770内容比较通过，源文件与示例副本字节未改。

保留失败 `boundary-v1`：构造的空mainGroup.pitchDelta文件中600点，官方、SDK、native返回数组均为0点；6项失败，没有改写成通过。恢复与存活通过。原因尚未隔离，不能断言只因空组，也不能直接归咎getter ABI：还需区分pitchDelta／pitchControls格式语义、主组／库组和实际树状态。后续不要用未解释的这份fixture证明600点SDK支持，成功证据是mouthOpening的boundary-v2。

3处IDA注释已追加静态／实机范围并保存回读，`checkpoint.json`。data comment追加首次被IDA截到1024字符，回读断言发现；保留完整旧注释，缩短新增摘要后再次保存并回读一致，函数注释保留详细链。新Automation TD在layout旁标明证据，原242宏值不变，新增1项；另把dynamic_cast和Var cleanup/copy三种已核验函数指针类型集中到layout，4个消费者迁移。`signatures-equivalent-v2`证明迁移前后四个文件的O2汇编逐字节相同；此纯类型整理与末尾旁注未重建／部署，实机DLL仍是上面的B44构建。

本批证据检查见 `verification-v2.json`（保留之前的v1）；记录当前进程／DLL／fixture／SDK原始响应与独立文件／native事件／IDA／静态库符号及最终源码快照。下一项先调查boundary-v1的pitchDelta差异，再继续属性／FX、其它非零边界／临时状态读取和选择／observer／eval前提，之后按查→增→删→改推进。生成C ABI目录仍不是完整行为证明；导出、安装声库、其它消费者所有权和generation/ABA等缺口未因此解决。目标active，本轮是实际修复、部署和实机进展。

---

最新检查点（2026-10-18，Var所有权批次）：`captures/revalidation-20261018/curve-sdk-v1/ownership-v1/`。下面旧段落中的“当前／最新”仅指历史批次，不覆盖本段。

已独立核对八个Var tag表和官方调用点：cleanup在+0x58、owning copy在+0x60，传入value slot地址。layout新增2宏、保留原240宏值；ABI和消费者旁注已同步。生产helper拒绝未知tag、NULL native String和SDK静态合成wrapper。pool getter的历史两参cast改为已确认的无有效输入签名。bridge为registry单独retain，编码后释放结果，嵌套对象先retain；free/reset释放、失败编码回滚新增handles，root/free/参数查找统一GUI线程。SDK和adapter构建通过，生产helper及bridge所有权离线测试通过。

最新专用测试宿主 **PID36520**，启动 `2026-10-18T12:23:13.6228310Z`。安装／本地adapter SHA256均为 `0385ea589b17da69275d818416e8ad6d272a9bd585e3f7d7597d6686f1804128`。加载本批 `deployment-v1/fixture/Sample Project.svp` 字节一致副本。旧PID18228已按确切身份停止；部署工具现在支持 `--owned-report`，以既有报告和实时PID／启动时间／路径／工程／安装哈希识别副本宿主。每次恢复仍须重查身份。

`content-live-v1` 4,907请求／3,770比较，`curves-live-v1` 2,006请求／1,318比较全部通过。Frida只观察已核对完整函数字节的copy/cleanup/destructor，不发起宿主调用或模型写入。`lifetime-live-v2` 13请求／94事件：OBJECT 1->2->1、free后析构、String cleanup、非空曲线嵌套数组析构均符合；线程76576经只读窗口归属查询确认。扩展 `lifetime-live-v4` 26请求／164事件还覆盖root四类对象及bare方法分派，全部通过。v3保留failed：工具误把wire类型预期写成Arrangement/MainEditor，实际目录与消费者使用ArrangementView/MainEditorView；修正工具后验证，未改产品来迎合它。

`reload-live-v1` 在active session及未释放project handle下重载副本通过，旧handle在新分配前拒绝，10秒确切进程存活。源工程未改。本批19处IDA注释追加并保存回读，见 `checkpoint.json`；65项证据检查 `verification-v1.json` 通过，10份源码快照见 `verification-v1-sources/manifest.json`。最终仅补注释后未重复构建／部署。没有Git提交或子代理。

下一项：公开SDK直接曲线getter，`sv_live.c`开头3个getter仍使用已判错字段，应走官方thunk及新的结果释放helper，必须另验公开SDK调用。不要把 `0x140BE55B0` 猜成两参，它保存输入R8B。`invoke.chain`等其它消费者结果泄漏、generation/ABA、reset派发失败恢复、全进程泄漏、STRING/scalar copy实机证据仍未覆盖。继续属性／FX／边界／临时状态和选择／observer／eval前提，再进入增删改。目标active；本轮是实际修复、部署和实机证据进展，不是全目标完成。

---

2026-10-18。用户要求将其它 AI 留下的工作记录全部归档，独立验证整理，并将 `.pi/mcp.json` 中的 IDA 服务配置到当前工作区。

当前事实入口为 [REVALIDATION.md](REVALIDATION.md) 与 [C ABI 专项](C_ABI_REVALIDATION.md)。历史会话原文见[归档](archive/2026-10-18-inherited-records/originals/docs/SESSION_STATE.md)，不作为当前进度证明。

最新工作批次 `captures/revalidation-20261018/read-fixes-v1/`：已按用户 goal 文件授权修正 GUI 派发提前返回及迟到消息参数生命期、bridge 嵌套数组编码，并把工程打开前的 session 清理移入 GUI 回调。SDK v2 与 adapter 构建通过；隔离测试覆盖超过1秒／30秒的运行回调、30秒前未启动取消、迟到／重复 token、重入和 hook receiver。旧 PID61272 已按确切身份停止；新建专用测试宿主 **PID18228**（启动 `2026-10-18T11:52:37.0893020Z`），DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP。每次恢复仍需重新确认。

当前加载的是 `captures/revalidation-20261018/read-fixes-v1/deployment-v1/fixture/Sample Project.svp` 字节一致副本，不是源文件。本地／安装 DLL SHA256 同为 `9bce31011179dc0c1f1bb81fa92b113ab123b94af4d8436068b2b668c41a52cd`，新进程模块路径核对通过；没有比较加载内存字节。部署与内部打开证据 `deployment-v1/report.json`，启动首次 status 超时保留，确认同一进程存活后正常就绪，没有再次启动。

新 DLL 下 `deployed-content-v1` 4,907 请求／3,770 比较通过；`deployed-curves-v1` 2,006 请求／1,318 比较通过，351曲线完整点集及84点均与文件相符，原7项编码阻断已消除。`reload-v1` 在 active session 和未释放 project handle 下内部重载同一副本，旧 handle 在新分配前返回-32004，文件名／11轨及10秒生存通过；不证明 handle 编号重用后的 generation/ABA 安全。

目标继续 active。SDK 直接曲线 getter、result/handle 所有权、属性／FX／边界，以及选择／observer／eval 等 ABI 缺口仍未解决，尚未进入增删改。IDA 本批另追加3条注释并保存回读，checkpoint `read-fixes-v1/ida-notes-v1/`（累计47条）。本批有产品行为修改、构建、部署和重启；下文的“未修改／未部署”描述仅适用于早期批次。

最新收尾 `read-fixes-v1/verification-v2.json`：当前监听者仍PID18228，240个layout宏值保留；嵌套结果深度8/9、累计元素512/513、循环及转义边界的定向编译测试通过；13份源码快照与实机工具哈希匹配，位于 `verified-sources/`。只改测试补边界后未重复部署。不要把 `copy_all_points_core` 猜成两参：入口保存R8B，overlay分支flag语义未解；修SDK直接getter前先确认完整签名或官方thunk结果回收ABI。部署工具当前仅接管根目录样本宿主；后续若重启已建立的副本测试宿主，需让工具基于既有deployment证据与实时身份识别专用宿主，不能为满足工具前提去覆盖用户状态。

已完成：42 份记录留存原文和 SHA256，24 个旧入口替换；归档完整性 42/42、源码/输入基线 118 项一致。SDK、adapter 重新构建及离线检查通过。IDA 数据库身份、5 个函数抽查和 368 个闭包槽位/函数字节核对完成。MCP 工作区配置及实际调用成功。

已发现：adapter 缺 11 个公共导出；mock 缺 3 个应复核的公共导出，另一个缺失符号是明确的 adapter-only 例外。旧 installed RPC 名称仍映射到工程绑定；声库 count/validity 有容量和语义限制。详见台账，不得将构建通过视作这些缺口已解决。

用户要求按查→增→删→改验证，且每核验一项就在 ABI 定义旁写注释；skills 技术断言也需复核。用户已加载根目录示例，允许以后通过内部方法重载它；不代表可任意丢弃当前宿主。

最新读取观察为宿主 PID61272，启动 `2026-10-18T10:31:58.1429000Z`。下一次操作前重新核实身份。已对当前示例完成 4,907 次请求、3,770 项比较全部通过：11 轨、42 引用、28 库组、451 音符的七个字段，以及 mixer 和初始 tempo/meter。全部主组为空，音符在库组中。证据为 `captures/revalidation-20261018/sample-read-content-v2/`。v1 的 8 项语言差异是核验工具文件层级错误，已修正后重测，原始失败保留。没有业务修改、保存、加载、播放、部署、重启或注入宿主探针。

bridge 创建了 SDK 环境，末尾 session active；自己取得的 registry handles 已释放。不要直接调用 eval/finish 来“清理”：前者 observer/status ABI 已发现错误，后者通知语义尚未核验。

本地与安装 DLL 的哈希不同，详见本轮证据。不得沿用旧记录中的 PID、部署哈希或“全部 live 通过”。源工程 SHA256 与本轮基线一致。

工具问题：首轮总 runner 因 Windows `codex` shim 解析失败返回 1；已修正工具并单独复查 MCP 成功。原始日志保留，不重写为全绿。

已在 `sv_layout.h` 的对应 VA／offset／结构及错误消费点旁补 RV 注释；未带 RV 的旧 verified 仍待复核。地址基本集中，函数指针签名尚未全部集中。静态确认选择轨道 receiver/参数错误、选择组参数反序、eval statusOut 无效、observer 两槽不足；dispatcher 在独立 message-only window 探针中复现回调未完成即返回 true。官方 onset/duration 有临时值分支，SDK 直接读取未覆盖。不要用这些已判错 ABI 对用户宿主试探。

追加曲线读取：`sample-curves-v1` 2,006 次请求、1,143 项比较无差异，351 条曲线类型／模式和84控制点取值符合文件；7 条非空曲线的 getAllPoints 因嵌套数组编码失败未覆盖，总状态 partial、退出1。344条空曲线完整点集通过。直接 SDK 曲线 getter 的 +0x10 String／+0x18,+0x20 vector 解释与官方 ID／tree 路径不符，见 layout 旁注；桥接成功不验证这些 SDK 直接读取。

IDA MCP 恢复后连接实例 `0994f54bbf56`（将来仍需重新发现），权威 `.i64` 分两批追加44条 repeatable 注释并保存，checkpoint 在 `captures/revalidation-20261018/ida-abi-notes-v1/` 和 `ida-curve-notes-v1/`。旧注释保留，未改名称／类型／机器码；保存成功并回读，未关闭重开 DB。静态提取输入仍是同一 SHA256 的 unpacked PE。

下一项：继续非空点集编码／直接 SDK 曲线读取、属性、FX、样本缺少的非零偏移／静音／时间标记边界和临时状态语义；再准备可还原 fixture 进入增删改，先解决所用路径的派发／签名／observer 前提。真实安装／激活声库来源仍未确认。其余历史断言在[逐文件队列](VALIDATION_QUEUE.md)中待核验。

本轮未提交 Git，只为产品源码加核验注释，未改变行为／导出／既有测试，保留接手前未提交改动。新工具另有 `tools/audit_c_abi_ida.py`、`tools/revalidate_sample_reads.py`、`tools/revalidate_sample_curves.py`、`tools/probe_dispatch_completion.ps1` 与 `adapter/tests/probe_dispatch_completion.c`。工具均须先看副作用，不执行旧 legacy 测试的 run 来做只读审计。

收尾证据：`captures/revalidation-20261018/abi-read-final-checks-v1.json`，42 归档原文／240宏值／fixture和静态输入／日志与比较数／最新 IDB 哈希／工具语法／文档链接均符合。公共/core guard通过；注释变更未重复构建／部署。检查器初版跨行 regex 误捕获空 include guard，已修正按行解析；无宏值变更。

最终 verification-v1.json 已通过14,561项检查，包含完整内容raw重放；其后仅补探针说明及本行，最终源码快照见verification-v2。
