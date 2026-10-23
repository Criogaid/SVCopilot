# 当前进度与待办

## 2026-10-23 当前：修复版Python／TypeScript完整275项实机通过

[双客户端验收表](CLIENT_HOST_ACCEPTANCE.md)记录本轮最终结果：两端各275项正例、275项选定反例、5964次真实RPC和556条返回／效果断言；同一PID67712全程保持，未重启、未崩溃。已部署SV命名空间所有权修复，timer实际回调及finish通过；原退出第一处破坏写入仍未确认，不能宣称历史唯一原因已经证明。

最终原生四域和会话状态恢复，源工程／副本未改，owner／result清空、无pending。循环播放已通过原生setter关闭；保留不生效的一拍区间，未声称全局配置完全复原。完整证据位于`captures/revalidation-20261023/client-host-acceptance`，精确身份、失败保留及恢复边界见[会话首节](SESSION_STATE.md)。独立复核483697项、0失败。

本次实机请求已完成。Mock仍只有32/275方法名、243项未支持及3项实际差异；选定反例是274项过量参数及SV.print内嵌NUL，不是所有非法输入穷举。模型静态范围交付保持，不重新开展声库可用性、UI／剪贴板或调用者Lua路线。

## 2026-10-23 历史阶段：275项所用数据模型静态提取与逐项审查已收口

交付[数据模型清单](NATIVE_DATA_MODELS.md)、机器可读JSON及[收口审查](NATIVE_DATA_MODELS_REVIEW.md)：369模型／2107字段，精确275项方法均有参数、结果、实际主体、接收者转换和相关生命周期证据。四份逐方法肯定性台账合并去重恰为275；最终关系图367项可达，2项为单独保留的Lua前端记录，无未解释孤立模型。仍有52条内部语义未定和明确的最小接口／外部实现边界，逐模型保留。静态范围收口来自逐要求实质审查，不由数量或空缺口列表推出。

生成器将已审查主体与报告链接写入`reviewed_native_binding`，核各报告适用源码SHA和每项参数／结果，保留原始候选记录。独立验证器覆盖十六进制偏移、固定数组、明确嵌套尺寸、原PE字节及报告／实际主体关联，自测含旧检查曾漏掉的越界负对照。最终结果见`captures/model-inventory-20261023/independent-model-audit.json`；不把该结构检查视作语义或实机证明。

当前轮补齐音频请求／控制块、会话锁／定时器、实际缓存后端数组、引用字段及临时DB迭代器。延迟销毁队列与真正回调队列分别建模，旧错误角色已在台账明确纠正。174张闭包操作表／870个辅助函数、原生设置树／路径／环境寿命等已有专项证据继续适用；没有为收口重跑声库或宿主。

模型维护源已冻结，产品代码中的SV悬空接收者修复保留，仍未部署或实机验证。Python／TypeScript完整275项正反例、Mock对齐和原崩溃第一处破坏写入继续按下节记录，不随本阶段模型交付而变为通过。

工具的`completion_proven`／`semantic_completion_proven=false`继续表示不提供完整二进制语义或运行正确性证明；当前静态范围收口依据及52条限制的处理见收口审查。

## 2026-10-23 历史阶段：悬空指针仅本地修复，尚未实机验收

最新状态见[两客户端实机状态](CLIENT_HOST_ACCEPTANCE.md)及[会话首节](SESSION_STATE.md)。Python本轮273项业务场景／274项指定反例已观察通过，但原宿主PID56664在最后timer阶段以0xC0000374退出，整轮失败；TS本轮逐项275尚未启动。没有重启或假造最终恢复。旧275及TS代表性实机／codec证据仅保留原范围，不能用来填补本轮失败。

生产Mock仅覆盖32个目录方法名，243项未支持；实际复现结果游标、工厂与宽整数三处差异。两端逐项正反例完整验收、堆损坏原始写入定位、Mock全量对齐均未完成。已确认并修复 SV getter 借用构造时已释放的`env+88`对象，改用原生工厂及明确引用所有权；本地回归与构建记录见[验证台账](ARTIFACT_VERIFICATION.md)。修复尚未部署或实机验证，不能据此把失败批次改为通过。用户禁止重启的限制继续有效，失败证据与真实TS驱动已保留。

## 2026-10-21 275项业务预期对照及TypeScript／Python客户端已交付

最新结论见[逐项业务验收](BRIDGE_BUSINESS_ACCEPTANCE.md)：275/275项选定业务场景的返回值及必要写入效果通过，7,131条真实响应经交付TS编解码器往返并由Python精确对照。最终离线证据38,985项检查、0失败；TS实机308次RPC／89条断言，客户端离线Python14／TS28项测试通过。使用说明见[TypeScript](../sdk/clients/typescript/README.md)和[Python](../sdk/clients/python/README.md)，TS宽整数使用bigint。

同一宿主PID56664保持，产品未编译／部署／重启；最终`native-business-contracts/native-final-v2/report.json`确认四域恢复、inactive／commits43、无pending／probe，源与副本不变。本轮目标无剩余工作，不再追加宿主或声库可用性验收。历史失败与修正证据保留；选定正常场景不等于穷举全部输入、undo或寿命。精确owner、证据哈希及适用范围见[会话首节](SESSION_STATE.md)。下方为历史阶段。

## 2026-10-21 275项非UI方法全部正常请求成功，原宿主保持

用户要求对275项逐项实际请求，明确禁止重启宿主。本轮未编译／部署产品、未终止／重启进程、未使用桌面输入或调用者Lua代码；只在原owned PID56664上执行，FILETIME134370513462293157和DLL f2230d67117519f98fcdb398f6c04adf1bd5a78e70e11ed6f734297ebd3e9a85保持。

`captures/revalidation-20261021/native-275-sweep/live-v1/report.json`首次完整运行通过：275/275方法至少一条合法请求得到成功result，1248总RPC／496次bridge.call、六域均completed、847项读回／状态检查全通过、零错误响应。新增独立sweep runner及三个域模块；正常setter优先owned clones，Project增删和Retake只操作临时成员／scratch Note；原有源对象读回保持，全部模型owner／result cursor释放，无pending。计算接口可返回空数组，不据此声称已获得非空声学数据；本轮是逐方法正常请求及代表性读回，不扩称所有参数边界、拒绝、通知、undo或并发寿命均已验。

`finalize-v1`复用冻结native helper，真实C undo/redo/undo使history cursor2→1→2→1，redo恢复完整捕获tracks／TimeAxis／current／history。随后只通过native ui.open_project在同PID重开原字节一致测试副本；`native-after-v1`与本轮`native-before-v1`四域完全相同，history0/0／stamps0／clean、实际C end即时env及active为false，最终inactive／commits10、无probe、10秒存活、源／副本SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098保持。旧275仅路由核对的说明已由本轮正常请求证据补足，其余更强历史分域结论和限制分别保留。

独立`native-275-sweep/replay-v1`以15,786项检查复算全部原始请求、79个保留结果、模型／cursor owner记录、三次native history动作及最终四域／文件／进程身份，通过并restored=true；SHA8deb037b6352a89a58da7aee1c478504a4d954105fee2ee89bcd3e3879538ade。没有额外宿主调用。

当前exact owner仍为`native-bridge-coverage/open-resumed-v1/report.json`，最新closed native reference为`native-275-sweep/native-after-v1/report.json`。没有未完成远端调用或需要重启的后续步骤；下文为保留的历史状态。

## 2026-10-21 非UI Lua宿主能力按直接原生接口交付

用户取消外部Lua执行与coroutine路线，UI／剪贴板不扩展。目录审计369→275项非UI／15类均有生成通用原生路由，94项排除；方法存在与参数／返回类型可承载不等于275项逐业务实测。唯一允许范围内函数consumer为SV.setTimeout，复用既有固定事件collector。

新增signed64整数精确传参及retainResult／result.read／free：原生调用一次、完整owned结果按path／array分页，容量前置检查、独立模型owner、session失效及错误回滚明确。`captures/revalidation-20261021/native-bridge-coverage/{build-v1,nonui-live-v2,paging-live-v2}`完整构建和实机通过；208对Curve点与文件float32逐点一致，宽整数、TimeAxis、dict／scalar、cursor释放后模型可用、拒绝／过期／清理均有raw记录。两computed本次合法空数组仅证明相应调用与传输，不声称非空声学oracle。

独立`native-bridge-coverage/replay-v1`从原始74RPC、文件点集、owner记录及native快照复算1174项通过，SHA5fd4f36899a9f8fefcd88965fffda4f28fac2ab78503b23887fe9fe892103a27；没有额外宿主调用。

`native-before-v1`／`native-after-v1`确认已捕获模型／TimeAxis／current／history保持0/0 clean，实际C end、最终inactive、无probe、10秒存活和源／副本字节不变。当前PID56664／FILETIME134370513462293157，DLL f2230d67117519f98fcdb398f6c04adf1bd5a78e70e11ed6f734297ebd3e9a85；exact owner与失败保留见SESSION_STATE。未重验声库，未保留已取消Lua转译待办。

## 2026-10-21 三库 installed descriptor 正向链已实机验收

用户正常登录后，`installed-database-ready/live-v1/report.json` 首次执行即通过，29个原生步骤，`restored=true`、无 pending；独立 `replay-v1/report.json` 从原始版本、C 缓冲区、RPC、官方响应与 history 复算通过。真实 manager 锁内版本快照及导出 C scan 确认 Teto201／AVER200／Mai201：japanese／romaji、空 override、SVR3；未用工程 donor 或目录代替库存。

每库真实 worker C／raw RPC query 七字段一致，完整256B零填充与两侧 guard 保持。首库 C 真绑定／RPC no-op，后两库 RPC 真绑定／C no-op；Track6 Ref1 的 local mandarin／xsampa、version-1保持，effective database 按继承规则变化。各库17个真实 C voiced 和3个 VOID 样本与官方闭包逐点一致；一笔绑定事务 undo／redo／undo前释放临时 owner，等值回写不增加 history。最后原生重开样例，完整捕获 tracks／TimeAxis／current、history0/0/clean与文件字节恢复。

`host-after-live-v1.json`（UTC2026-10-21T06:18:50.835665+00:00）确认同 PID39716／原 FILETIME／原 DLL，inactive／commits46、无 probe、10秒存活，源与副本原 hash 保持。无产品构建、部署或重启。本次证据对应冻结 helpers-v1 源码；诊断 guard 内后续旁注不算新编译 helper或新 ABI 验证。

原必做公开 C 的最后正向缺口已闭合，可按既定范围结束目标。旧空状态原始证据保留，不倒推其账户原因；未使用的 native core、离线 PCM/render及全部 Lua 目录仍保留各自合同与历史限制，不据此新增交付范围。

## 2026-10-21 就绪声库正向验收已接线，尚未实机运行

新增独立的 `probe_sdk_product.py --installed-database-ready`，保留原 `--installed-database` 的 NOT_READY 拒绝语义。新流程先取得 GUI 持 manager 锁的原始版本快照和真实导出 C scan；七字段预期来自首选版本的原始 key、name／language／phoneset 及已核 producer，描述性 entry language 不参与替代。只有实际三库稳定、就绪且与独立名称清单相符才允许写入，不轮询库存、刷新账户或借工程 donor。

每库已接好 C／RPC 查询、Track6 绑定、另一入口的等值 no-op、Ref 继承与局部覆盖保持、17 voiced／3 VOID 的真实 C 与官方 F0 对照，以及释放 owner 后的 undo／redo／undo；最后原生重开字节一致副本并核恢复。独立 `verify_installed_database_ready.py` 从 raw 版本、请求、缓冲区、history 和实际 bridge 响应复算，不导入控制器 oracle 或采信通过标记。

`installed-database-ready/{helpers-v1,preparation-v1}`完成辅助 DLL 严格编译、完整静态字节及独立 gate 对照、四个诊断 guard 的完整头投影与 C／C++ 预处理等价、oracle 正例／拒绝测试和控制器准入检查。审查修正了测试 oracle 的容量错误码 -4→真实 -7，并要求六个输出字段完整零填充。这些全部是离线准备，`positive_completed=false`，没有三库正向实机结果。产品四产物及其生产源码保持，无产品重建、部署、重启或工程重开。

本轮最终范围审计核实际 PE 导出及既有 raw 写入、F0、native core 证据，未发现另一个现有公开 C 必做功能缺口。`final-audit-v1`以当前 runner 源码哈希完成离线回归及交付 guard；其后诊断 header 增量由上述四 guard 等价证明衔接，不把旧日志当新诊断代码的测试。终态仅做 ownership／ping／session 检查：同 PID39716、同 DLL、inactive／commits27、无 probe、源与副本不变。未再次查询注册表。剩余阻塞仍是正常客户端产生就绪版本后执行三库正向链；准备完成不升级为实机通过。

## 2026-10-21 声库列表的上游空输入已实机定位

`registry-headers/{live-v1,replay-v2}`直接读取当前PID39716既有ProductRegistry，products和catalogue两个16B头均为全零；同一GUI callback内先读两头再完整复读，并核根指针／vtable即时保持。结合已核AFBE10合并链，确认该时点没有上游原始记录可供manager发布；普通本地刷新无法从空输入补出版本。没有再次查询manager或调用refresh／lazy accessor、读取records／凭据／账户／缓存／目录，也未把空头解释为未安装、购买或授权失败。没有独立registry锁，仅读头不解引用data，不外推并发一致性。

新最小诊断helper严格编译通过，产品源／四产物及三guard完整header等价证明复用；原完整函数／loaded字节及raw头由独立复算核对。首轮复算误要求非extended快照未采集的history，失败保留，修验证器后仅离线v2通过，无宿主重跑。本次仅核捕获模型／TimeAxis markers／current／inactive及RPC commits保持，不声称新增native history采样；终态同owner／DLL、inactive／commits27、无probe及两份文件保持，无产品构建、部署、重启或工程重开。

公开C和实际产品私有消费者的范围审计未发现另一必做缺口。ready-installed七字段producer正向、无donor三库绑定／读回／no-op／history及计算仍开放；现有NOT_READY准入／输出保持已验。停止库存状态轮询；下一做最终交付范围与构建／集成证据的适用性审计，只有客户端通过正常产品流程产生就绪注册版本后才补该正向链，不再扩展未用native或Lua目录实验。

## 2026-10-21 清空回调与选择事件分离已实机验收

`clear-callback/{live-v1,replay-v1}`关闭Arrangement的`registerClearCallback`业务缺口。同选集注册clear collector和已验selection collector；选择样例track0/ref1后，实际selection事件`group,true`确认AsyncUpdater已推进，此时clear队列仍为空。随后干净clearGroups返回false而成员清空，clear collector实际收到单参数`groups`并确认取走一次。GUI表分别读到clear和selection登记，最后真实C end同时移除；全部owner、原空选集／MainEditor上下文、完整捕获模型／TimeAxis／history0/0/clean和两份文件恢复，独立raw复算通过。同PID39716、同产品和既有selection helper，无构建、部署、重启、工程重开或undo；终态inactive／commits27、无probe。

完整清空事件表／RTTI与分类器flags[5]、flag1数组和单String调用链原字节核定，共用注册／函数／env寿命直接复用。没有重复finish／fresh矩阵，不扩称空选集再次clear、TrackInner或pending提交。并行只读重核库存发布链，确认普通accessor及UI库存读取不会补填既有空manager；发布由产品记录通知／构造等路径触发，未执行账户／缓存／刷新操作。

按现有公开C与实际产品消费者重新审计：sv_sdk.h声明名均包含于实际使用的dwmapi.def（mock另属离线合同），legacy FX已有完整v2替代，本版官方没有pitch_auto_mode setter，未发现其它常态空实现族。主要交付阻塞保留ready-installed七字段descriptor正向C／RPC、无donor绑定／读回／no-op／history与三库计算恢复；已有Mai2真实C／官方F0对照直接复用。离线render是未实现的private新业务，保留已知寿命限制；未测Lua目录或未用native core各自状态不变，不继续自动扩张为现有公开C必做范围。下一只读核当前ProductRegistry的products／catalogue两个16B头，判断是否有上游原始记录；没有独立registry锁证明，只作GUI内即时读回，不使用manager锁冒充保护，也不将非零原始记录当已安装声库。

## 2026-10-21 选择回调注册、触发与真实解除已实机验收

`selection-callback/{live-v1,replay-v2}`关闭Arrangement持久选择回调的代表性业务缺口。普通bridge传入真实collector后，选择样例track0/ref1收到`group,true`两个参数；实际GUI登记表核一条函数／env登记。显式finish后同env及原登记保留、native finished位为true，期间没有Lua求值；真实C end即时环境为NULL，旧登记从宿主集合消失。新collector再次注册及选择触发正常，最后再次end；全部owner、原空选集、MainEditor Track0／Ref1、完整捕获模型／TimeAxis／history0/0/clean与源／副本字节恢复。同PID39716、原产品DLL，无部署、重启或工程重开；终态inactive／commits25、无probe。

静态同时核明：注册只接受function、返回VOID，重复注册会追加；free只关collector，finish也不解除，后续Lua求值还会清暂停位。C end的析构顺序为Lua close→保留wrapper失效→base按env解除，不声称先解除再关闭Lua。新GUI只读诊断受独立guard限制，产品完整头投影及C／C++预处理、四产物和其它产品源保持；严格helper构建及独立raw复算通过。`replay-v1`仅因root误把report文件当--live目录而失败，保留该CLI错误，纠正参数后离线v2通过，没有重跑宿主。

本轮未验clear callback、TrackInner接收者、重复注册排列或任意异步返回。下一复用共用寿命证据，确认`registerClearCallback`的实际触发与参数，再选必要业务；三库descriptor正向／合成、离线有界收尾及其余UI能力仍开放，总目标active。

## 2026-10-21 编排片段多选已实机验收；安装descriptor当前前置已定位

`arrangement-selection/{live-v2,replay-v1}`关闭Arrangement片段选集的代表性业务缺口：选择样例track0/ref1与track6/ref1，取消前者后保留后者，再清空并恢复初始空选集。返回数组中的每个模型仅含`__handle__`，以qualified Ref父Track／索引／目标UUID按文件独立核身份并释放；当前Track0／Group Ref1始终保持。干净`unselectGroup`和`clearGroups`实际返回false但选集确实改变，BOOL表示是否提交暂存编辑。歌声main Ref原生-32005且成员保持；全部捕获模型／TimeAxis／current／history0/0/clean及两份文件保持，无undo或工程重开。同PID39716、产品DLL及Point helper，无构建、部署或重启，终态inactive／commits22、无probe。

保留`live-v1`测试误要求嵌套`__type__`的失败：UI／模型恢复后，两个未登记返回owner由`failure-cleanup-v1`按raw响应显式释放；修工具后v2与独立复算通过。静态清单的`official_ref_index`错标已由`root-review.json`否定，完整原函数及既有实机均证明Lua1 main／2首extra，未把错标作为oracle。选择、通知与pending分支静态闭合；本次不扩称非空原选集恢复、暂存提交、全部listener或像素刷新。

`installed-database-readiness`对当前39716单次RPC仍-5，随后一次GUI持锁完整头观测确认manager count0／全零16B，定位共享准入在版本选择和descriptor producer之前退出；当前`sv_voice.c`与已部署冻结构建相同。header脚本收尾误用`currentTrack`的KeyError保留，原始读取／卸载成功，按actual `current`离线补验及同owner终态通过，未重跑宿主业务。不推断上游发布原因、物理安装或授权状态，停止该分支重复查询。三库descriptor正向／合成、离线有界收尾仍开放；下一核`registerSelectionCallback`核心BD6CB0的listener持有／解除及env清理链，闭合前不注册持久回调。

## 2026-10-21 非空Curve复制、独立点树与两笔历史已实机验收

`curve-clone/{live-v1,replay-v1}`关闭`PitchControlCurve.clone`代表性业务缺口。样例track9/ref1/control1的208点Curve复制到track0/ref1空库组，position120715483122、pitch55.8701171875及全部点保持，add实际返回一基索引1。释放初始clone owner后raw快照保持；重新取得副本，以原索引0／5／207的三个float32点替换其点集，源Curve及全部原Control地址／数据保持。完整208点由文件、原始树及owned官方getter核对，普通bridge仅读取改后的三点。

添加与改点各一笔事务，实际C undo／undo／redo／redo／undo／undo通过；每次history前释放副本／临时reader owners，再取得当前Curve。完整捕获模型／TimeAxis／current／history0/0/clean、所有owner／session和源／副本字节在原生重开后恢复，独立raw复算通过。同PID39716／原DLL／Point helper，无构建、部署或重启；终态inactive／commits22、无probe。

完整静态证据核独立sentinel及逐节点复制，history赋值先清目的树、复制后保留当前ID／parent；原字节、当前IDA边界及注释保存读回通过。共用挂接拒绝／数组边界沿用适用的Point和fixed-curve证据。Control ID仍仅静态、两个组各单Ref，不扩称任意metadata递归独立、tree地址实测或音频。下一定位安装descriptor正向仍为NOT_READY的具体来源，复用已验选择／七String所有权链，不做就绪轮询或账户操作；三库正向／合成、离线有界收尾及UI／复杂回调仍开放。

## 2026-10-21 Point复制、独立pitch与跨重建历史已实机验收

`point-clone/{live-v1,replay-v1}`关闭`PitchControlPoint.clone`代表性业务缺口。样例track6/ref9首Point的position3369238934、pitch56.05696487426758复制到track0/ref1的空库组，`addPitchControl`实际返回一基索引1。副本raw object与全部存活原Control不同；释放最初clone owner后原始快照保持，重新取得副本将pitch改为57.05696487426758，源Point和全部原Control地址／数据保持。attached原Point再add原生-32005且模型/history保持，正常getter继续。

添加与修改各一笔事务，实际C undo／undo／redo／redo／undo／undo通过；每次前释放副本及临时reader owner，再取当前Point读回。redo可复用已释放地址，不据此要求数值新地址。全部Point／Curve、原208曲线点的raw／owned官方读数及其它捕获字段按文件独立复算；原生重开后模型／TimeAxis／current／history0/0/clean、全部owner／session及源／副本字节恢复通过。同PID39716及原产品DLL；仅新编最小timeaxis／pitch-controls helper，产品无构建、部署或重启，终态inactive／commits21、无probe。

完整复制／释放及Group路径＋Control索引重解析链、原／loaded关键字节与IDA保存读回已核。Control ID在clone及redo构造新生仅静态结论，reader未采集ID；两个样例组各只有一个Ref，不扩称多Ref实测、任意metadata递归独立或Curve复制。下一补非空208点Curve clone后替换副本点集、源树保持的独立业务；复用既有数组能力及共用挂接／history证据。三库descriptor正向／合成、离线有界收尾和UI／复杂回调仍开放。

## 2026-10-21 空Ref首次绑定、默认字段与挂接历史已实机验收

`ref-target/{live-v1,replay-v2}`关闭`SV.create('NoteGroupReference')→setTarget→Track.addGroupReference`首次装配缺口。工厂返回generic Unknown owner，qualified Ref方法绑定样例库组0的23个Note；原target wrapper立即释放，native detached快照后同factory token仍可读目标UUID／Note数和有效区间。Project模型及history保持0/0。默认offset／pitch0、raw clip[0,-1]、local database六空String／version-2和local voice由完整构造独立推导；附着到Track0后effective database继承Natalie 2，唯一首extra插入C1／Lua2，共享原组及Note。

释放最初Ref owner后重新取得；尝试改绑另一真实库组原生-32005，旧binding及全部模型/history保持。一笔实际挂接事务undo／redo／undo通过，每次前释放Ref／临时Group owners，redo后fresh读回；28库和全部原Note模型、42／43对raw bounds及其它捕获字段保持。原生重开后模型／TimeAxis／current／history0/0/clean、源／副本字节及全部owner／session恢复通过。同产品、同helper、同PID39716，无构建、部署或重启；终态inactive／commits20且无probe。

独立`replay-v1`保留验证器错误要求显式session.finish的失败：实际public session一直inactive，控制器无需finish。修为原始inactive状态与同token跨native快照后，离线v2复算通过，未重跑宿主；本轮不声称脚本环境结束或销毁。完整原／loaded关键字节、当前IDA单chunk及注释保存读回已核。下一推进既有PitchControlPoint复制、挂入另一组及副本独立修改pitch；静态目录与既有Control增删／setter证据可复用，尚未开始该实机。三库descriptor正向／合成、离线有界收尾和UI／复杂回调仍开放。

## 2026-10-21 Track复制、独立Mixer与两笔历史已实机验收

`track-clone/{live-v1,replay-v1}`关闭`Track.clone`的代表性业务缺口。样例track6（空main组、10个extra Ref）复制后默认追加到C11／Lua12；captured Mixer／FX、local database／voice及全部raw bounds按文件保持，extra Ref共享原库组。释放最初clone owner后重新取得副本，pan0→0.375只改变副本；原11轨捕获字段、28库组及所有原Note模型保持。已附着原Track重复add原生-32005且模型/history保持，正常getter继续。

添加与pan各一笔事务，实际C undo／undo／redo／redo／undo／undo通过；每次history前副本及临时观察owner全部释放，随后重新取得对象。redo添加生成另一main组UUID，官方getTarget／getUUID与C一致，后续pan动作命中重建Mixer。官方getDisplayOrder按文件序号及base1核添加时推移、撤销时恢复；current实际0→11→6，重开后回0。全部raw内容／RPC独立复算、原生重开后的模型／TimeAxis／current／history0/0/clean及源／副本字节恢复通过。同PID39716／同DLL，无产品或helper重编、部署、重启；终态inactive／commits19、无残留probe。

完整静态复制／挂接／显示顺序和pan重解析链、原／loaded关键字节及IDA保存读回已核。实机不外推非空main Notes、任意metadata递归独立、外库目标或失效路径。下一推进新建空Ref首次`setTarget`后挂接的业务；该方法禁止重设已有target，不规划attached重绑。三库descriptor正向／合成、离线有界收尾和UI／复杂回调仍开放。

## 2026-10-20 引用复制、跨轨道挂接与独立音高偏移已实机验收

`ref-clone/{live-v1,replay-v1}`关闭`NoteGroupReference.clone`的代表性业务缺口。样例track6/ref5复制到track0，按裁剪区间排序插入C索引3／Lua索引4，共享原库组及9个Note；非零timeOffset、原始正区间、local database及捕获voice字段保持。源local descriptor的空name使副本有效声库按目的轨道继承Natalie 2，同时保留spanish/xsampa覆盖；没有把源effective Hayden 2误当复制后的预期。释放初始wrapper后重新取得副本，pitchOffset0→1只改变新引用，原引用、全部28库组及所有原Note模型保持。

已附着原Ref再次add在写入前原生-32005，正常getter继续且完整状态/history保持；添加与音高各一笔事务，实际C undo／undo／redo／redo／undo／undo通过。native步骤记录实际RPC cursor，独立确认每次history前副本及临时getTarget owners已释放，随后重新取得当前Ref。全部42／43对raw bounds、local voice和完整捕获内容按独立文件预期核对；原生重开后模型／TimeAxis／current／history0/0/clean及源／副本字节恢复。严格组合helper构建、独立raw复算与同owner终态通过；原PID39716及产品DLL保持，inactive／commits18、无残留probe。

静态复制、排序及两类动作的重解析链已核，IDA注释保存读回；Ref UUID新生和redo恢复saved UUID仅静态，不声称实机读取了该UUID。限定唯一中间排序键、非main歌声引用及捕获字段，不扩称等键、任意metadata／Retake复制、失效索引或声学合成。下一推进Track复制的实际业务；三库descriptor正向／合成、离线有界收尾和UI／复杂回调仍开放。

## 2026-10-20 非空音符组复制、库所有权与两笔事务已实机验收

`group-clone/{live-v1,replay-v1}`关闭`NoteGroup.clone`的代表性业务缺口。样例含23个Note的库组被复制后默认追加到第29项；新Group UUID及全部Note模型地址与源独立，名称和七个Note字段匹配原文件。释放初始clone wrapper后，库中完整raw数据及地址保持；重新取得副本，将首Note音高59改60，原28组、所有原Note地址及捕获字段保持。直接添加已附着的原组返回原生-32005且模型/history不变。

添加与音高修改分两笔事务，实际C依次undo／undo／redo／redo／undo／undo通过。每次历史操作前释放副本句柄、操作后重新取得当前对象；redo添加保留副本Group UUID，后续Note动作按宿主保存的index/type路径找到重建组，不依赖旧指针。全部owner及通知收尾、原生重开恢复完整捕获模型／TimeAxis／current／history0/0/clean，源／副本字节保持。严格helper构建、原／loaded关键路径及独立raw复算通过；同PID39716与原产品DLL，未重编或重启产品，最终inactive／commits17且无残留probe。

复制与正常释放链已由完整静态证据核定，IDA注释保存读回；Note UUID保留、Automation只复制base tree等结论保持静态范围。实机仅覆盖无Ref副本的名称、七个Note字段和一个音高修改，不签核全部attributes、Automation暂态、任意metadata递归复制或失效历史路径。下一推进其它模型复制／引用的实际业务；三库descriptor正向／合成、离线有界收尾和UI／复杂回调仍开放。

## 2026-10-20 Ref裁剪区间已实机验收

`ref-time-range/{live-v1,replay-v1}`关闭独立于timeOffset的`NoteGroupReference.setTimeRange(onset,duration)`业务。样例track6／ref5原始begin／end从`124185600000／132652800000`变为`124273800000／132564600000`，非零offset `126302400000`、全部Note和其它引用保持。duration0配另一onset原生-32005，完整模型/history不变；一笔事务undo／redo／undo及四次重新取得Ref读回通过。新增GUI只读raw观测将42对begin／end与文件独立核对，包含20个负end默认值；不以effective getter覆盖负原值。全部owner、通知及原生重开恢复通过，源／副本保持。

仅重编独立诊断helper，产品四产物、宿主PID39716与DLL均保持。新布局仅在`SV_PROBE_REF_RANGES`启用；两诊断块剔除后精确等于冻结产品头，正常C／C++预处理相同，guard未用于产品源码。验收后补充的证据旁注亦核启用guard的C／C++预处理与实际冻结helper相同。`host-after.json`核同身份、inactive／commits16、无probe与文件保持。`Note.setTimeRange`和Ref裁剪两条不同事务路径现均完成；其它模型目录业务、三库正向／合成、离线收尾和UI／复杂回调仍开放，下一选择模型clone的实际复制独立性。

## 2026-10-20 Note复合时间写入已实机验收；离线渲染取消限制已核清

`note-time-range/{live-v1,replay-v1}`关闭普通bridge的`Note.setTimeRange(onset,duration)`业务缺口。样例track0／ref1／note0从`(3528000000,705600000)`实际变为`(3528000001,705599998)`；C快照核两个字段及同UUID所有引用，官方getEnd与文件独立求和一致。另一onset配duration0返回原生-32005，两个字段、完整模型与history均保持，后续getter正常。一笔事务undo／redo／undo通过，每阶段重新取得Note读回；全部owner、通知与原生重开恢复通过，源／副本保持。沿用PID39716与同产品DLL，无重编或重启；`host-after.json`核inactive／commits15、无probe及同身份。

离线`audio-acquisition/static-v3`已区分owner的实时stream与offline task，并核调度、自然结束、writer析构、取消及注销屏障：取消只是nominal 200ms event等待，超时不等于join；析构等待callback锁，而同步pull内的readiness没有取消／deadline检查。event在writer析构后发出，之后仍排入借用task指针的GUI消息；writer写入失败返回被忽略。因此尚不具备可自动有界收尾的直接导出合同，不执行start。25个完整函数／5表及常量原字节独立核对；3个叶函数无PE runtime entry，4处单字节padding差异明确记录；IDA注释保存读回。

下一推进独立的`NoteGroupReference.setTimeRange`裁剪业务：它修改begin／end，区别于已验timeOffset；先补最小原始区间观测，再做实际修改、拒绝与撤销恢复。三库descriptor正向／合成、其它目录业务及UI／复杂回调仍开放。

## 2026-10-20 已知伴奏的真实音频采集与C播放控制已验收

`audio-acquisition/{process-live-v4,process-replay-v1}`关闭已知伴奏输出的自动化验收缺口。新增`tools/process_audio_capture.cpp`通过Windows进程loopback按exact PID／creation FILETIME采集目标进程树，独立于全系统混音，不注入或hook宿主。新诊断工程含6秒已知997Hz左声道／1499Hz右声道WAV；实际worker C play／pause／seek后采得非静音，独立频谱分别为997／1499Hz，对应频带能量占比超过99.999%。paused对照及实际录音末尾50ms仅1 LSB量化底噪。实际采集为286560帧／5.97秒；48000Hz／stereo16是Windows采集格式，不能当作宿主设备格式。

原样例所引用的伴奏FLAC不在仓库，故保留其字节一致副本，在它前后采完整native模型，另建已知音频fixture覆盖输出场景。诊断工程复制原instrumental结构并清除另一歌声轨的library引用，没有歌声Note，原数据库字段保持；不以此替代三库绑定或声学合成。全部采集器Stop、COM、文件及进程handle清理通过；错误FILETIME在输出文件创建及音频激活前拒绝。原生重开后原样例模型、TimeAxis、current、history0/0/clean、文件与inactive／无探针通过，沿用PID39716及同产品DLL，无重编或重启。

保留`process-live-v1`的only-instrumental加载自动补歌声轨假设失败、`v2`准备阶段错误假设存在无引用空轨的StopIteration，以及`v3`未请求Playback快照而使C seek收到NULL并合法返回-2的探针接线失败；三次均完整恢复且没有启动音频采集。修正工具后v4完成。严格C++采集器与C native helper编译、独立raw复算、`host-after-process-audio.json`终态核对均通过。

第6批已有可实际使用的exact-PID音频观察路径；三库正向绑定／合成、离线render的任务完成／取消／释放仍开放。第5批目录余项及第7批UI／复杂回调也未完成。下一步沿已定位的offline writer／start调查完整任务寿命，不直接调用无取消边界的实时producer。

## 2026-10-20 Retake实机验收通过；诊断缓存重复释放已修复

`retake-core/{live-v2,replay-v2}`关闭既有Note的Retake业务缺口：普通bridge的`generateTake(true,false,true)`返回ID1，实际记录为duration／pitch／timbre seeds 1／0／1、liked=false；保留base0，随后激活并删除ID1。不存在的active ID按官方VOID无变化。生成、激活、删除各一笔事务，逐级undo／redo／undo与完整原始记录一致；删除active时回到0并移除ID1的两项变化同属一笔事务。两个直接动作来自完整静态core，实机未计数action节点。最终模型、TimeAxis、current、history0/0/clean、文件及owner／session恢复通过。这是seed记录业务，音频生成仍待验收。

本轮发现并修复诊断探针的共用Identifier重复释放：组合automation与pitch-controls时，两处清理释放同一`s_ptrId`，而宿主String release不清空输入槽。现在由单一GUI清理先清空缓存和借用env，再释放局部owner；实际header回归覆盖宿主不清槽及重复清理。修复后`retake-core/fixed-curve-{live-v1,replay-v1}`重新通过曲线实际改点、history、完整重载和释放。旧`curve-wire/{live-v1,replay-v1}`的raw功能证据保留，cleanup验收由本次结果替代；独立Control历史构建不受该组合缺陷影响。

`retake-core/live-v1`在`getNote`、任何Retake写入之前连接中断，exact PID50164已退出，VEH记录C0000374堆损坏；原控制器未保留退出码。`failure-observation-v1`保留证据，`read-control-{v1,replay-v1}`只读对照通过，旧组合helper在恢复宿主上的曲线对照失败也保留。缓存重复释放有静态及旧编译产物证据，但不能从堆损坏检测位置推定那次退出的具体破坏写入。产品SDK未改。

严格Retake／Curve、FX和attribute helper构建、完整离线原生回归通过。`retake-core/compiled-sources-current/report.json`核产品源及四产物保持；`sv_layout.h`仅新增guarded诊断布局，正常C／C++预处理与冻结产品相同，验收后的旁注改动也核为仅注释。`host-after.json`核新owner PID39716、同DLL、inactive／commits3、无探针及两份fixture保持。必要的exact-owner替换使用原产品DLL，没有产品重编或账户／cache操作。

第5批Retake代表性业务关闭，目录余下业务族、第3批安装descriptor正向／三库绑定及第6、7批仍开放。下一步推进已收敛的真实音频pull被动采集及完成／停止／释放前提，不重复已通过的记录业务。

音频后续调查已关闭一个静态问题：`audio-acquisition/static-v2`核B52430→B52290→B53360的队列生产链，计算后仅在代次一致且active时转移owned block到ready队列，消费后转到retired队列再统一析构。B53360的readiness等待未检查取消／active／代次或deadline，不能作为GUI上的有界调用入口；离线start只证明启动，不证明完成。`callback-static-v1`核上游设备callback的两把锁及processor虚调用，但与实际sample／stream的连接尚未证明，不能据此保证采集hook可安全卸载。完整原字节／函数边界及IDA保存读回已核；没有新增宿主调用或波形结论。下一最小工作是建立实际音频callback的同步／卸载边界，或实现针对exact PID的系统音频采集；不直接驱动宿主借用队列。

## 2026-10-20 bridge曲线点集真实写入已验收；Retake与音频后续路径已收敛

`curve-wire/{live-v1,replay-v1}`关闭普通bridge的`PitchControlCurve.setPoints`嵌套数组接线缺口：样例唯一Curve的208个原点由文件、原始树和完整owned官方getter独立核对；四个无序／重复点对经实际setter变为三个排序唯一点，小结果由普通bridge读回。一笔事务的undo／redo／undo完整恢复208点，非法嵌套模型token在native前拒绝，后续正常getter可用。redo后重新取得Curve，不假设旧wrapper跨撤销存活；没有扩展既有wire预算或新增公开Control C接口。

严格helper构建通过，全部owner／session收尾，原生重开恢复完整捕获模型、TimeAxis、current及history0/0/clean，源／副本字节保持。`compiled-sources-current.json`确认产品源及四产物保持；`host-after.json`核同PID50164／DLL、inactive／commits31、无probe。沿用客户端，没有产品重编、部署或重启。

静态调查亦已给出下一步：`audio-acquisition/static-v1`核实际wrapper→sample→stream取样链、借用planar float32缓冲及静音／underrun分支。下一诊断应在宿主真实pull返回时限量复制输出，再通过既有C pause／seek恢复；不能直接render／release借用stream，也不能由静音推断完成。离线任务的构造、完成／取消与队列生产者仍未核，无新增波形验收。

`retake-core/static-v1,v2`闭合三core、独立24B记录复制及增删／active动作的undo／redo链，完整原字节相符、IDA注释保存读回。下一实机只对新生成的末尾ID1操作，保留base0；删除active会先切0再删除，两动作是否归入预期事务仍待实测。它是seed记录业务，不能当作已完成音频生成。第3批descriptor正向／三库绑定、第5批目录余项及第6、7批仍开放。

## 2026-10-20 回调持有／重载与bridge FX／scale真实改值已验收

`callback-lifetime/live-v2`完成嵌套字典／数组、两处同一Note及Track参数的实际poll：消费事件并free collector后，独立模型owner仍可用；两个Note按pitch、索引1及父组UUID与样例核对。相同Lua模型表可能转换成不同外层包装器，不能用token相等判断模型身份。该链由新增完整B83310与既有逆转换证据闭合，IDA注释已保存并读回。`live-v1`保留错误token别名假设导致的工具失败，已完整恢复，修工具后同DLL通过v2。

同一GUI操作先排入非空事件和2500ms timer，再通过实际C dispatcher原生重开副本；加载于78ms内完成。旧模型和callback token均拒绝，新collector的timer恰好交付一次；宿主时钟确认旧timer期限已过后，新队列仍为空。静态weak-owner分支说明旧环境调用被跳过，不宣称物理取消任务或任意异步安全。

独立`callback-lifetime/replay-v2`核原始source／RPC／C快照／完整原和loaded bytes通过；`replay-v1`保留验证器误要求finish结果无额外commits字段的失败，修正真实schema后仅离线复算，没有重跑宿主。

`structured-writes/{live-v1,replay-v2}`关闭普通bridge的FX／scale真实改值缺口：稀疏嵌套FX输入改变EQ gain及reverb的enabled／type／dryWet，其余字段保持；一笔FX事务的undo／redo／undo期间Dorian/F# scale保持，随后显式恢复。非法嵌套模型token在native前拒绝。`replay-v1`保留验证器漏记自身snapshot角色的失败，修后离线复算通过，未重复宿主操作。

两项均完整恢复模型、TimeAxis、current、history0/0/clean及源／副本；沿用PID50164／同DLL，无产品重编或重启。第4批本计划的代表性寿命组合已完成，第5批第一组完成；目录余下业务族、第3批安装descriptor正向及三库绑定、第6批计算／音频和第7批UI／复杂回调仍开放。下一步从尚无适用业务证据的方法族推进，并核音频取得／渲染的自动完成与释放路径。

## 2026-10-20 Track／嵌入子对象与混合session实机验收通过

沿用PID50164和已部署DLL，无产品重编或重启。`track-weak-lifetime/{live-v1,replay-v1}`首轮通过：删除样例最后一个非current空Track后，旧Track、Mixer及mainRef均原生拒绝；undo重建的对象可读、旧Track不复活；redo使替代Mixer失效。拒绝后正常调用和模型/history保持。undo重建主组的UUID由官方getter独立核对，其余捕获字段保持；三代wrapper均释放，最终原生重开恢复完整模型、TimeAxis、current、history0/0/clean及文件字节。

`mixed-session/{live-v2,replay-v1}`通过：显式caller内实际worker C轨名、bridge音高和legacy轨名写入保持同一callback可用，形成两笔事务，六步native undo/redo恢复与预期一致；原生非法索引后正常getter及callback继续可用。finish及实际C end分别使旧collector失效，普通模型token跨end可用，新环境timer恰好交付一次。`live-v1`保留测试helper漏加end准入的失败和完整恢复；修helper并严格编译后同DLL通过v2，未改产品。

`track-weak-lifetime/compiled-sources-current.json`确认产品源与四项产物匹配既有冻结构建；变化仅在独立probe及工具。`mixed-session/host-after.json`确认同owner／DLL、session inactive／commits24、无probe及文件保持。第4批尚余callback容器／模型参数持有、非空队列及pending timer重载等寿命场景；第3批descriptor正向／三库直接绑定与第5至7批仍开放，下一步继续callback必要组合，再做bridge FX／scale真实改值。

## 2026-10-20 安装版本入口已实现；Note失效句柄实机验收通过

新增公开C `sv_singers_get_installed_database(name,version,out)`，以及shared RPC `sv_get_installed_database`／`sv_bind_installed_singer`。按准确name与opaque version唯一选择当前preferred已初始化本地版本，沿既有manager锁完成七String初始化、官方producer、完整复制及释放；绑定于锁外复用原数据库setter。参数、歧义、输出保持、部分String清理、容量门禁、实际读回与caller session保留由隔离回归验证。原donor绑定别名保持原合同。

完整SDK／adapter冻结构建、一次必要部署及真实C拒绝路径已完成，证据在`captures/revalidation-20261020/installed-database-descriptor/{build-v1,deployment-v1,live-v1,replay-v1}`。当前注册表仍返回NOT_READY；合法查询的完整输出／guard保持，冷态及caller环境保持，RPC在导航和setter之前拒绝，模型/history及文件不变。live和独立复算均明确`observed_installed_database_registry_not_ready`、`positive_completed=false`。这只关闭入口实现与拒绝路径，producer正向、三库直接绑定／no-op／撤销及计算仍开放；没有刷新账户、操作cache、补造库存或为就绪反复重启。

沿用同一DLL和进程，`note-weak-lifetime/{live-v1,replay-v1}`首轮通过。样例中现有Note由官方removeNote删除后，旧token作为getPitch接收者和addNote参数均返回原生调用错误-32005，正常getter继续可用，拒绝未额外改变模型/history；undo重新取得替代Note并逐字段读回，旧token仍失效；redo使替代token失效，再undo重新取得并核全部捕获内容。wire owner全部释放，原生重开恢复完整模型、TimeAxis、current、history0/0/clean，源／副本字节保持。此结论限该Note weak wrapper组合，不使删除后的C裸指针有效，也不关闭其它对象／子对象／callback寿命。

当前owner及终态见SESSION_STATE.md。`note-weak-lifetime/host-after.json`确认inactive／commits10、无probe、同owner/DLL和两份fixture保持。下一步继续第4批Track／嵌入子对象及跨入口session组合；第3批正向前提和第5至7批保持开放。

后续执行顺序、依赖与逐批完成条件见[后续工作计划](NEXT_WORK_PLAN.md)（规划基线`21ab153`，执行状态持续更新）。下列历史章节保留采集时点的范围与进程身份。

## 2026-10-20 第2批已列RPC收尾缺口已实机验收

批量音符插入现于首个root getter前捕获session归属，导航／分配早失败统一收尾并保留工厂owner清理；工程singers列表对成功、零项和错误统一收尾，显式caller保持，成功／错误／id由共享JSON层完整编码。`sv_add_track`拒绝直接及转义后的已知重复字段，沿用既有创建与history owner。实机9个raw C场景覆盖batch冷态／caller导航拒绝、工程列表冷态／caller及小容量／长id、add_track直接／转义重复；一次冷态批量插入两个音符，由官方与C读回并完成undo／redo／undo。Unicode轨名正常创建，selected current由官方核对，redo重建主组UUID后重新查询；完整模型、TimeAxis、current、history及工程文件恢复。

证据根`captures/revalidation-20261020/rpc-session-cleanup/`：`build-v2`的SDK／adapter构建均退出0，`live-v2`为`passed_rpc_session_cleanup`、`restored=true`、`pending_remote_completion=false`，独立`replay-v1`通过。`compiled-sources-current.json`核171份SDK／adapter源及4项产物与冻结构建完全匹配，`host-after.json`只读终态复核通过，session为inactive／commits37。保留`build-v1`新增测试漏写`jsonrpc:"2.0"`的失败，修测试未改产品；`live-v1`因工具错误假设创建后current不变而失败，但已完整恢复。修工具后沿用同一DLL通过`live-v2`，没有额外部署。

第2批此前列出的三个缺口关闭，不扩大为所有legacy／SDK全面完成；零项、批量分配及SDK／cleanup失败等受控边界按隔离证据范围记录，列表malloc失败仅静态核查。第3至7批开放，下一步为已静态核定producer的安装版本descriptor实际查询与绑定。Note删除后旧token接收者／参数及undo／redo／重新获取的最小生命周期场景已具备可复用静态前置，尚未实机；不重做已有free／reload代次验收，也不推定音频或其它生命周期已通过。

## 2026-10-20 scalar／名称边界及正常库引用工作流已实机验收

shared scalar／voice read和track name现于首个root getter前确定session归属，冷环境及早失败统一收尾，显式调用者session保持；重复已识别参数在操作前拒绝，未知扩展字段兼容。标量／名称写入先检查完整成功响应和id容量，文本在finish前复制，SDK及cleanup错误真实返回。实机覆盖15个raw C边界场景和5项实际写入，包括冷态、重复字段、短容量／长id、调用者session及文本保持；正常可撤销写入完成实际读回和撤销恢复。

legacy `sv_track_add_main_ref`已完成严格解析、请求局部状态、typed错误和隐式session收尾；对按trackIndex取得的attached Track继续返回INVALID_ARG，未声称新增成功能力。正常库引用需求使用已有普通bridge，以library组为参数创建Ref再挂接Track，完成undo／redo／undo和完整恢复。embedded main ref已存在于索引0，detached-only C合同保持。shared voice read新增边界仅由本批隔离回归核验，不扩称新实机读取证明。

证据根`captures/revalidation-20261020/scalar-boundaries/`：冻结`build-v1`、`live-v1`及独立`replay-v1`通过，实机结论`passed_scalar_name_boundaries`、`restored=true`、无未完成远程操作；模型/history与工程文件完整恢复。`host-after.json`首轮部署后只读复核通过，`compiled-sources-current.json`确认当前产品源及产物匹配冻结构建。本批复用既有host ABI，不扩称任意对象寿命、并发或音频输出。

第2批明确剩余为批量音符插入的冷session归属／早返回、工程singers列表的冷session收尾，以及add_track已知name／singer重复准入。列表完整编码和其它写路由容量预检属于可选增强；既有公共合同仍是响应失败不回滚已执行动作、不可盲目重试，不新增全路由原子承诺。第3至7批保持开放；安装版本descriptor的name／opaque version选择、锁内七String生成／复制／释放及锁外复用现setter仍只是待实现、待实机方案。

## 2026-10-20 读取、混音、选择和播放RPC已实机验收

六条读取与九条选择/history/播放路由已改用直接JSON参数、实际C结果及统一隐式session收尾。错误类型不再当缺省，借用文本在后续getter/finish前复制；选轨返回实际选中索引与完整编码名称，选区返回真实int64偏移。混音支持gainDb、pan及明确的normalized reverbMix→完整FX v2 dryWetRatio映射，保持enabled和其余FX；全部字段先校验、响应容量先门禁，晚失败如实报告已完成前缀。

`captures/revalidation-20261020/product-controls/`的冻结`build-v1`、一次exact-owner部署、`live-v2`和独立`replay-v1`通过。实际C/独立文件核对非零引用偏移26107200000、引号/换行/Unicode轨名、三字段混音改值及三次undo/redo/undo、显式session稀疏pan、seek2.5且非法输入不归零、PLAYING→STOPPED及位置恢复。最终模型/timeaxis/current/history0/0/clean和文件字节恢复；`host-after.json`确认inactive/commits14、无probe、同owner/DLL。`live-v1`保留只读准备阶段的测试finish假设失败，修工具后沿用同DLL完成v2；166份SDK/adapter源及四产物与冻结构建完全相同。

此批没有新增host ABI，也不证明波形/可听音频、曲线或任意并发生命周期。C undo/redo的false仍无法区分空历史与内部拒绝。第2批尚余scalar/name的冷session、重复字段和响应预检，以及只能取得attached Track却调用detached-only C owner的main_ref产品入口；不将该入口简单标不支持结案。第3至7批继续开放，下一步先关闭这些已定位的RPC边界，再推进已静态核定的安装版本descriptor producer。

## 2026-10-20 未发布owner清理与真实tune/pitch已实机验收

通用bridge.call、root及callback.create在完整响应写入失败时释放本次新增句柄，恢复既有句柄的类型；callback失败按调用前的活动会话、inactive环境或冷环境分别收尾。set_voice与数据库绑定的失败归属改在root getter前捕获，避免导航隐式开启会话后漏finish。仅回收未发布owner，不撤销已执行的宿主模型操作。

`sv_tune`／`sv_tune_track`现真实稀疏写入tension/breathiness并返回实际C读回；显式vibrato/pitchShift因目标和单位未定义，在任何写入前整单拒绝。`sv_set_pitch`复用单音符编辑owner，严格解析参数并返回实际存储音高，不额外插入undo记录。

证据根`captures/revalidation-20261020/owner-publication/`：完整冻结构建、一次exact-owner部署、`live-v1`与独立`replay-v1`通过。实机覆盖工厂/collector的短容量与长id失败、后续正常创建及既有句柄保持、冷/inactive/caller会话、调音的C位值/稀疏/no-op/history，以及既有组单音符61.9→61的完整模型读回与undo/redo/undo。该音符组只有一个现有引用，不宣称多引用传播。最终native重开恢复model/timeaxis/history0/0/clean，源/副本字节保持；`host-after.json`核inactive、无probe及同owner/DLL。嵌套新owner/既有类型恢复、重复失败不耗尽槽位和受控SDK失败是隔离回归范围。

计划第1批已完成，第2批仅tune/pitch子包完成；mixer、选择/history/播放及旧读取参数仍待修。第3批已静态找到官方version→七字段descriptor producer，完整字节与IDA旁注已保存于`installed-database-descriptor/static-v1`，尚未实际调用或接通新绑定入口。三库描述的旧登录会话证据仍按原范围复用，本批不修改账户或授权状态。

## 2026-10-20 三处RPC正确性修复已完成实机验收

回调poll现在等完整JSON-RPC响应（含id）写入成功后才消费队列；旧DLL小缓冲/长id各丢8事件的缺陷已复现，新DLL保留32事件和dropped8并仅交付一次。`sv_set_singer`／`sv_set_track_singer`移除假成功，复用当前工程主轨donor的真实数据库绑定、读回和撤销。四个Tempo/Meter写RPC改为严格直接params、精确整数及真实SDK错误，缺失位置不再默认0。

`captures/revalidation-20261020/rpc-followup/`保留旧版复现、完整build-v1、一次部署、live-v1及独立replay-v1。实际C读回覆盖两个别名绑定/no-op、速度与拍号增删、非法输入下完整状态保持及undo/redo；30 native终态、95 RPC，独立复算3160检查通过，工程/history0/0/clean恢复。host-after确认会话inactive、无probe、同owner/DLL及文件字节保持。精确当前PID17108和FILETIME见SESSION_STATE.md。

下一批优先修复`sv_tune`／`sv_tune_track`只回显的问题：接通已定义的tension/breathiness；未定义目标/单位的vibrato/pitchShift在写入前明确拒绝，并验证实际读回/稀疏写入/撤销。所有宿主方法高层业务、modal、任意callback返回/yield和硬件音频仍不作全覆盖承诺。此前三库描述字段实机结论保留原登录会话范围，本批没有重新查询或修改授权状态。

## 2026-10-20 登录后实机验收通过：语言、音域缺口关闭

用户在同一客户端登录后，`voice-registry-publish-v1/signed-in-20261020`持锁快照得到100条manager记录、3个本地版本、4个产品和177条catalogue；真实RPC恰好返回Teto201、AVER200、Mai201。沿用PID34840/FILETIME134369631393333307及原DLL，本轮未重启、重开工程或操作授权缓存。

`voice-properties-acceptance/signed-in-live-v1`的真实worker C及RPC通过，与独立冻结描述逐字段一致：三个language均japanese；Mai 2音域`B3 - B4`，Teto/AVER未提供音域而保持空串。容量1返回-7且全部输出保持；8/16/64返回3项且未用尾部保持，NULL/非正容量拒绝也通过。`signed-in-replay-v1`独立核raw请求/结果、完整loaded bytes、真实部署DLL和匹配build-v1冻结构建。完整模型/撤销history0/0/clean、源/副本字节均保持；`signed-in-after-v1.json`核inactive/commits1、无probe、同owner存活及DLL/文件哈希保持。仅修改ABI旁注和维护记录，产品代码/产物不变，无需为此重启或重编译。

此前四项扩展的代表性验收现均已闭环，原失败保留。语言/音域是描述，不是实际phoneme能力或硬合成边界；本次证明登录后的当前会话可用，不证明自动恢复离线冷启动。未验收的任意callback返回逻辑/yield、modal/clipboard/设备及所有高层方法仍沿用既有边界，下方旧“阻塞”记录只代表采集时点。

## 2026-10-20 离线状态追查：在线401不能作为离线阻塞原因

已执行完整SDK/adapter构建与回归、启动新专用客户端，并在首次SDK/RPC前保留30秒自然启动时间。`voice-properties-acceptance/live-v1`实际worker C count/scan返回NOT_READY(-5)，输出保持；真实RPC同样sdkCode=-5，模型未变。正常目录请求的响应探针在旧/新进程均观测103B有效JSON、API status401；新进程会话凭据不存在、phase0，产品/目录/manager均空。401是响应JSON的API状态，不是已观测HTTP状态，也不能解释为声库购买/激活无效。

用户已明确当前采用离线授权，因为此前频繁重启。沿用PID34840/FILETIME134369631393333307，本轮没有重启、在线请求或授权缓存操作。`offline-source-static-v1/v2`核完整原函数和字节：A61F50读取ProductRegistry+58输出offline_license；AFCA20调用AF55F0时传入产品数组+A8，离线恢复分支会同时恢复产品记录并设置+58。AFBE10再合并这些记录与catalogue给AA6FE0，故不能称SDK来源只支持在线列表；manager+20是CPU/GPU设备，不是另一套离线声库表。`offline-flags-live-v1.json`在精确owner上仅RPM读取两次标量，两次均offlineLicense=false、phase0、products/catalogue/managerEntries=0；这是当前进程状态，不否定用户离线授权，也未确定未载入原因。未调用restore/activation/reset或读取凭据/缓存内容。IDA旁注已保存并exact读回。

语言/音域正向实机仍未关闭。原`live-v1`失败和`failure-replay-v1.json`保持原结论，当前`offline-before-v1.json`确认同进程、inactive/commits1、无probe及fixture/DLL哈希保持。下一步区分当前窗口的离线激活显示与当前registry标记为何不一致，继续正常宿主初始化链路调查；无需在线登录，不重复空表查询或重启。下方记录保留原采集时点。

## 2026-10-20 四项扩展：写入、独立core与桥接通过；声库描述字段仍有实机阻塞

- 共用metadata：Project/NoteGroup两种布局的实际字符串写入、Group remove/clear与C undo/redo/undo通过；五点常量曲线simplify真实减为两端点并可撤销恢复。证据`expanded-capabilities/writes-live-v1`、`writes-replay-v1`，已提交`3c038af`。
- 独立调用：GUI上真实audio ctor/ratio/init/release/deleting dtor使用受控AudioSource，观测480帧、48000.00000000001Hz、init1/release1/sourceDestroy0；raw root、TimeAxis与detached Automation add也通过。`cores-live-v1`、`cores-replay-v2`另以样例160BPM独立推导时间值。不代表设备、波形或任意mode/生命周期。
- 桥接：递归字典/数组/null/BOOL、原生事件collector已实现并验收；目录补入NoteGroup.setScale与PitchControlPoint.isTemporary，当前369项包含全部已复核直接注册。`bridge-live-v4`、`bridge-replay-v1`覆盖嵌套metadata真实history、scale/FX字典无变化往返、真实timer/混合参数、32事件/8条poll/溢出计数、C undo边界保持callback、finish及待执行timer前真实C end后的拒绝与清理。UI/modal/clipboard、任意callback返回逻辑/yield及全部方法高层实机仍不在该结论内。
- 声库：SV_DB_ENTRY_FIELD_LANGUAGES/+118h与SV_DB_ENTRY_FIELD_PITCH_RANGE/+70h的原始serializer/parser/merge已核，持锁读取与容量/输出保持已实现、离线通过。这是可来自catalogue的描述信息，不是实际phoneme能力/硬音高边界。`voice-live-v2`返回NOT_READY；最新`voice-header-v3`仍见manager0，新增字段C/RPC实机未完成。旧三库库存验收保留原字段范围，不用JSON伪造库存，不操作账户/cache。

`bridge-build-v6`完整SDK/adapter及离线原生回归通过，当前部署`bridge-deployment-v4`；`host-final.json`确认session inactive、无probe、精确身份与文件保持，当前产品源/产物与冻结构建匹配。原生函数返回转成registry owner会消费Lua栈值，slot10又相对弹栈；已修正私有值求值器仅在成功status0时恢复调用前绝对top，错误状态仍销毁环境。先前math库推测已撤回；旧失败和未开放session.end RPC的测试错误保留，end验收改用已有真实C接口。详细范围见C_ABI_REVALIDATION.md，总表以SDK_ACCEPTANCE.md为准。captures证据均在`captures/revalidation-20261020/expanded-capabilities/`，以下旧记录保留各自采集时点。

## 2026-10-20 本轮收尾：原待核清单已逐项核定

验收总表中的待核／待复用行已清零。最后116项（55字段／常量、50私有地址、10函数声明、1聚合）通过完整原函数、原始字节及当前消费者核定；静态通过、已否定解释和策略常量分别保留，不能据此宣称全部宿主功能可用。未实机调用的modal/widget/callback/clipboard/async、独立音频初始化及无消费者core仍只有相应静态范围，不新增产品支持承诺。

`revalidation-20261020/layout-remainder/{static-v1,replay-complete}`保存本批原证据与独立复算；151个函数标签包含同址别名，不作为独立功能计数。五个旧C式名称实际是script BODY，导入槽／可变全局／闭包表与函数入口分开；Track+10索引解释、registry+B4声库计数解释已否定。空JUCE String前缀是16B（两个QWORD为0、1），不是三个32位字段；原错误checker报告保留。历史实机只证明Enter/Leave两个Rtl import，不能扩称Initialize也经同批验证。

本批仅补`sv_layout.h`旁注，所有代码／宏值／类型与已验收build-v1一致，产物哈希未变，无新构建或部署。继承目录及可选参数两个verifier现核原冻结整体和当前完整消费投影，`current-compatibility-final`均通过。当前owner仍remaining-catalogue/deployment的PID74496、FILETIME134369486906112823、DLL5e01059a…c8114；latest closed native reference仍live-after/report.json。最后只读观察见layout-remainder/host-final.json；IDA三条本批旁注保存并exact读回，checkpoint在同批。以下记录保留采集时点的待核数与旧owner，不代表当前待办。

## 2026-10-20 继续逆向：生成目录剩余绑定已核，可选参数已修复

六处argc和一处大小写错误经完整原注册／BODY及独立机器码解码修复，新增两个真实音阶读取入口。新实机返回15调式／12半音，与独立官方Lua一致。detached curve simplify三参正常无变化FALSE，与Lua同四点；library二参first-index实际插入、UUID次序与C undo/redo/undo和完整恢复通过。其余未调用目录项仅签静态closure ABI，modal/widget/clipboard/async不扩称实机支持。原extractor间接call0x40误认BODY与两种真实argc形态已修正。

当前owner `revalidation-20261020/remaining-catalogue/deployment/report.json`：PID74496／FILETIME134369486906112823，DLL5e01059a…c8114；latest closed reference为`live-after/report.json`，源／副本SHA仍577adfb…56098、history0/0、无pending操作。完整构建、离线回归与replay-final通过；IDA八条旁注保存exact读回。待核降为116项：55字段／常量、50私有地址、10函数声明、1聚合布局；继续核这些声明，不重新运行已完成业务。

## 2026-10-20 继续逆向：继承目录错误已修复并验收

共用NestedObject／ScriptData批次完成：48完整函数／10组表及11具体类的78段RTTI核原字节；Point/Curve基类调整+8，Project与其它类的metadata布局不同。完整BODY验证转换／固定argc及owning结果；未将静态metadata action机制升级为新的写入/history实机结论。

修正3个错误通用索引映射，删除8个宿主未注册的索引方法并在总表单列阴性结论。旧实机错误、独立官方Lua lookup、修正版bridge结果和全捕获模型／history0/0保持均有记录，replay-final600检查通过。完整SDK／adapter构建和离线回归通过；当前owner为`revalidation-20261020/nested-bindings/deployment/report.json`，PID52176／FILETIME134369477077743778，DLL21ab59b9…cf9919；最新closed reference为`live-after/report.json`，host-final确认inactive/commits2、无probe及同进程存活。fixture源／副本SHA仍577adfb…56098。IDA旁注已保存exact读回。

当前待核238项：122生成目录项、55字段／常量、50私有地址、10函数声明、1聚合布局。以下366数目是上一批采集时点。下一步继续SV／WidgetValue及selection剩余闭包和维护诊断ABI；全球注册提取先遇到refreshSidePanel的间接虚调用被旧extractor误当地址0x40，需修正静态提取器，不向宿主试调未知ABI。

## 2026-10-20 继续逆向：Automation 诊断布局与调用语义

已核定四棵点树、16B树header及借用key-array、模式／定义记录和stage/shift/commit声明；标量求值优先working，而列表在base为空时提前返回，两者不是同一视图。连续shift相对original快照，不累积。原文件／真实native／owned结果／history与恢复记录已重放；当前维护诊断函数、常量和五声明与原compiled helper匹配。证据在`revalidation-20261020/automation-diagnostics/{ida-final,reuse-verified}`；完整原函数与当前IDA/PE一致，没有新宿主调用或产品改动。

旧TYPE_NAME/POINTS_BEGIN/POINTS_END的类型名／连续vector解释已否定，保留数值仅供审计。copyAll临时record16B与树node48B分开；BODY地址不是raw Automation*函数。clone静态验证器原先因整份catalogue增项误拒绝，现在逐一核所有实际消费table/arity，完整注册／closure／owner检查保留；原失败报告保留。重放适用性另区分后加NULL result分类，不要求无关整文件hash相同。

用户已要求继续其余逆向范围；当前待核366项，后续优先共用元数据／parent闭包和仍有诊断消费者的私有ABI。生成目录仅静态核定不扩称实机支持；不重复已完成的产品正常业务。当前owner沿installed-singers/deployment，未重新观察或操作进程。

## 2026-10-20：真实安装声库 C/RPC 与 F0 验收通过

- 新增 `sv_singers_get_installed_count` / `sv_singers_scan_installed`，共享 `sv_list_installed_singers` 改用真实 C 查询。GUI 持锁读取已有 manager，筛选首选 key 对应、initialized1/loadFailed0 的本地版本；动态容量、失败输出保持，未就绪返回 NOT_READY。无初始化、刷新、授权缓存操作或目录回退。language/pitchRange 无已核来源，保持空值。
- `voice-inventory-live-v1/registered-live-20261020` 原生快照中100个manager记录只有三条本地版本；三库名称／厂商／版本与独立 `physical-metadata-final-20261020.json` 一致。四条permanent产品记录包含应用和三库；license_type2不是通用激活谓词。用户确认三库均可用。
- `revalidation-20261020/installed-singers/{live-v1,replay-final}`：新产品真实worker导出C、容量拒绝／输出完整性及RPC均恰好返回 Teto201、Mai201、AVER200；样例工程原五个绑定仍由独立project查询返回。全捕获模型/history、源／副本字节保持，通知完成、helper卸载、无pending操作。mock保留明确模拟四条，不能代替实机。
- `computed-pitch/installed-voice-live-20261020` 暂用真实C descriptor setter把样例track6/ref1绑定Mai2，得到17个发声float32半音样本及3个真实VOID无声样本，与官方入口一致；实际undo/redo/undo、native重开和完整捕获模型/history恢复通过。`installed-singers/f0-replay-final`独立复算原始响应、坐标、history及旧DLL hash；当前采样/结果owner未改，不重复整套业务。
- `installed-singers/build-v1`完整SDK／adapter和native回归通过；新owner为本批`deployment/report.json`，PID42260／FILETIME134369444805827934，DLL `f253f49175ddf6739563631ea61f3ced2550a51ebb6fa73010eb34199a508729`，源／副本SHA仍577adfb…56098。最新closed native reference为`live-v1/report.json`，最终`host-after.json`确认inactive/commits1、无probe并存活；旧PID32068已按exact-owner替换。
- 纠正未使用的假manager别名1418AD770：实际是空JUCE String header；移除SDK别名，IDA旧名改正并保存／读回。版本formatter706810完整原字节已核。旁注后collector的完整预处理结果与实际构建源逐字节相同；COFF比较不相同的尝试原样保留，不推断编译器原因。适用性以冻结产品源／build日志、真实导出C和预处理结果为准。

以下历史记录保留其采集时点，当前结论以本节为准。

## 2026-10-20：确认三个本地声库及内存搜索边界

`inventory-source/local-metadata-static-20261020`完整读写／path hash／Blowfish函数与原PE、IDA字节一致。新增 `inspect_voice_metadata.py` 只读取已观察安装版本目录的 `m`，得到 Kasane Teto AI 2 /201、Mai 2 /201、AVER AI 2 /200；名称／厂商匹配各自catalogue记录，文件哈希保持。用户确认就是这三库。没有读取授权／session缓存、DNNI模型内容或更改宿主／磁盘声库。

`probe_voice_json_memory.py`使用exact-owner和只读WinAPI，按三库目录ID、产品ID、完整名及派生名搜索。`physical-memory-search-20261020`完成private/mapped范围搜索且无失败读取：Teto完整名命中、AVER完整名在较长文本内命中，Mai完整名和六个UUID未命中；这些结果不证明不存在安装。`physical-memory-references-20261020`加入image范围，Teto引用槽后来读回零，所属容器及生命周期未明，manager／registry引用回到原全局槽；未取得新的版本对象。旧全目录reference搜索超时只记部分扫描，原NUL UUID搜索及非NUL AVER引用遗漏也保留限制，不当作阴性证据。

IDA三条算法注释exact读回后保存。`json-memory-postflight-20261020.json`确认PID32068/FILETIME134369394861891159、DLL／源副本保持、inactive/commits1、无probe并存活；最新closed native reference仍为`blocker-current-20261020/report.json`。产品未重建部署，真实inventory／F0仍开放。

## 2026-10-20：SDK准入策略与剩余根方法签核

接续审计修正：`sv_list_installed_singers`实际为共享RPC route，先前生成器没有收录它，相关状态分支不可达。现从派发器提取并单列Required wire capability，明确当前固定UNSUPPORTED、权威非空宿主状态／安装激活语义及真实结果验收缺口；不混入公开C计数。此修改只补齐范围，不代表枚举功能完成。已询问当前环境是否存在官方可用声库；缺少该信息时不重复空manager／目录请求或调用元数据初始化来制造非空条目。

`scope sdk-admission/static+live+replay`核定剩余实际消费者：code/table半开窗口与VEH stack_candidate范围是SDK策略；四ACCESS_BYTES是读取前缀，非PE节界、unwind或分配尺寸。fixed base、七owned String及Track618 DWORD由完整原函数字节核定；原descriptor读取、Ref事务和单/混合Track删除的实际C证据核当前producer后复用。

Arrangement root以ArrangementView取得typed selection，instrumental BOOL与源工程一致；全部wrapper释放，完整实际C模型/history及源副本保持。BOOL仅写低byte，但当前调用边界先清零整个value，无需产品修复。IDA有效Win64类型/旁注保存；产品只有旁注，沿用d0b9ab9完整构建与DLL，不重建部署。当前PID32068身份/inactive/no-probe已复核，最新closed reference为sdk-admission/live/report.json。真实installed/activated inventory和非空F0仍未完成；下一步回到这两个实际功能阻塞，避免继续扩展未使用目录项。

## 2026-10-20：修复legacy链指针、所有权与编码

旧产品`probe.p2718`多解引用document、`cast`把直接weak handle当Var、工程时长INT64截成int32已复现／静态定位；原回调还不释放native结果。现用GUI有界wrapper快照、直接Document Project槽、真实结果owner与共享JSON writer，保留末个OBJECT到后续调用，正常／错误／超限均清理，字符串复制转义后释放，INT64完整编码。回归覆盖原arity、部分失败、owner替换、引号／转义字符、宽整数和超限恢复。

`binding-wrapper/build-v1`完整SDK／adapter及回归通过；`live-v1/replay-v1`实际C／probe／native unwrap一致、duration249182796800、路径字符串及超限后恢复、完整model／history／源副本保持。释放次数仅隔离，非实机析构轨迹。完整原函数／表、IDA类型／旁注保存，最终PID32068／FILETIME134369394861891159，inactive且无probe；工作产物留本地。inventory／非空F0与剩余私有消费者继续；下一步核剩余SDK准入策略／跨度和未签核方法。

## 2026-10-20：播放控制私有依赖签核

`playback-dependencies/static`将原完整播放／暂停、TimeAxis转换、sample／stream／embedded reset／音频初始化与所用表前缀核当前IDA和PE。新解明slot9：EDX为document音频布局selector，分支只在EBX计算声道数；原“参数意义未定”旁注纠正。IDA遗漏的init第三参XMM2及有效Win64类型已补正保存，SDK现有声明／执行代码正确。

`dependencies-current-reuse`核当前GUI准入／SessionFinish／所用ABI与原compiled producer，独立重放原实际C play/pause、wrapper创建／复用、速率和全模型／history恢复；不重跑宿主业务。只签loop0／pauseBehavior0／mode0间接依赖，不扩称独立音频调用、replacement／free计数、波形或任意队列寿命。ACCESS_BYTES仅SDK跨度。产品仅旁注，沿用fd77612构建；真实inventory、非空F0及其它私有消费者仍开放。下一步核文档树根与binding wrapper实际消费者。

## 2026-10-20：修复Note音高转换边界与mock时间wire

完整setPitch BODY先把Var转int32再校验0..127；DOUBLE转换向零截断，故-0.5／127.5合法。旧C两入口按原double边界拒绝，已实机复现并保留。现live／mock共用纯转换规则；mock通用bridge另去除额外非负／整数time限制，复用现有int64转换。typed C时间仍为exact int64，便捷RPC独立bounds保持。

`note-pitch-conversion/build-v1`完整SDK／adapter及回归通过；新产品`live-v1/replay-v1`实际C bare -0.5→0、group127.5→127、官方对照、128拒绝、session／单事务undo／redo／undo和完整模型／history／源副本恢复通过。mock工厂所有权/reset及fractional signed time只计离线。IDA类型／完整字节／注释保存读回；最终PID42100／FILETIME134369381578041382，inactive且无probe。验收表同步，inventory／非空F0及其它私有消费者仍开放；下一步继续数字setter的实际转换／bounds消费者。

## 2026-10-20：修复C Note onset额外拒绝负值

官方setOnset完整BODY直接存signed int64组内时间，INT64槽转换保留全部位，没有sign guard。旧产品真实复现两C入口拒绝-16而官方成功；现移除bare／group setter与mock的额外非负限制，公开头和mock工厂合同同步，duration仍要求正值。便捷RPC原有非负／结尾校验独立保留，BRIDGE_JSON已说明区别。

`note-onset-signed/build-v2` SDK／adapter完整构建回归通过，新产品`live-v1/replay-v1`验收正offset样例Ref下两C写入、官方／C读回、单事务undo／redo／undo、implicit／explicit session及duration0拒绝；完整模型／history／源副本恢复。位宽极值仅隔离回归，不称实机极值通过。build-v1的旧mock工厂负值拒绝断言失败保留；同步后工厂所有权／reset通过。IDA保存读回，最终PID84560／FILETIME134369370393124310、模块与fixture核定，inactive且无probe。inventory／非空F0／剩余实际私有ABI仍开放；下一步核其它数字setter的官方转换与C bounds是否一致。

## 2026-10-20：selection导航、弱Ref与grid合同复用

`selection-grid-current/ida-final`核完整selection closure／BODY及固定argc、ctor／lookup／弱绑定、grid／偏好函数、RTTI和原描述符。当前原生helper／used ABI与编译来源保持；`reuse-final`复用原选择CRUD、file／official／C读回、快照／history／恢复及signed snap证据。BOOL clear表示提交编辑；Ref180为弱句柄；point getter可创建set；editor派生grid不同于UI局部base grid。固定8／snap1及两项已初始化偏好之外仅有静态结论。

IDA有效Win64类型保存读回，layout仅旁注，无产品行为／构建／部署或宿主操作。新增比较器曾误覆写一个历史提取JSON，已从原Git blob恢复并核原哈希，失败保留且输出路径变量已修正；不并入通过证据。验收表与边界检查同步。真实inventory、非空F0和剩余实际私有消费者仍开放；下一步核Note onset负值拒绝与官方BODY是否一致。

## 2026-10-20：Note selection直接ABI与瞬态证据复用

prepare／commit／move／resize完整原函数字节已核当前IDA。四条有效Win64调用均忽略返回；move必须保留第四占位和第五Ref。SDK声明正确，补正了IDA遗留的double／Rust类型。originals为独立312B值副本，commit后可保留，不能用count判断pending；flag1先清duration再复制，getter仍读undo快照。

`note-selection-current/reuse-verified`核当前原生helper、used ABI和C getter与原编译来源，保留旧resize新增alias／flag／move分支的兼容性区别；复用原文件／官方／实际C、移动边界／resize／邻居／Ref、undo／redo及完整恢复证据。layout执行tokens未变，无新宿主操作或重建部署。IDA保存读回、总表与边界检查通过。真实inventory、非空F0和其余私有消费者仍开放；下一步核selection导航／Ref弱句柄与剩余grid消费者，已闭环的直接编辑核心不再重跑。

## 2026-10-20：Note提交返回类型补正

直接pending诊断的commit typedef原丢失实际返回类型；完整C104F0尾部确认EAX为新排序int32索引，现已补正，调用者仍忽略返回值。两输入Note prepare、四输入commit与Control括号分开；快照/计数/清理/通知及原有效index0直接场景已核。

`note-bracket-current`完整静态/旧新header下所有生产模块及两种完整诊断配置汇编相同；原pending读取/拒绝、history中性和完整恢复重放通过。无新宿主业务或产品重部署；IDA类型/旁注/总表及事务skill同步。真实installed/activated inventory、非空F0和其余私有消费者仍开放；下一步核剩余Note selection瞬态操作的直接ABI，已完成集合/普通setter场景不再重复。

## 2026-10-20：Project库挂接与parent接线复用签核

两条库查询的完整closure/BODY、UUID String复制及Note/Automation/Ref主vtable→parent/detached leaf已按原字节核定。当前C库校验/Project挂接、owner与used常量保持；补充重放原populated挂接/缺库拒绝/history及恢复，使此前仅签main-ref的适用范围覆盖库挂接。parent是借用接口，经RTTI取得Group/Track；完整scalar owner与原实际C Note/history producer保持，未新造Ref/Automation或pending实机覆盖。

`library-parent-current/static`、`navigation-replay`及`object-creation-v1/current-library-parent-reuse-final-20261020`通过；ABI旁注/表和IDA有效Win64类型保存同步。产品仅旁注，执行tokens与null-result实编来源相同，无重建/部署/新宿主业务。真实installed/activated inventory、非空F0及其余未签核消费者仍开放；下一步检查当前Track/Group集合变更的剩余私有事务接线，原库查询/挂接正常场景不再重复。

## 2026-10-19：UUID未命中空结果修复

Project library复核发现共享返回类型缺口：UUID查询未命中返回原生NULL tag1415C0ED0，SDK此前误报INTERNAL。完整原函数/表及官方Var→Lua链确认对应nil；现补私有NULL分类、bridge/legacy JSON null，值槽不解引用，未知tag和setter VOID校验保持。

`null-result/build-v1` SDK/adapter与完整离线回归通过；后补legacy NULL专项通过。新部署`live-v1`缺失/正常UUID及owner释放通过，真实C文件模型/history与源/副本保持；`replay-final`独立重放通过，原生驱动均终态。ABI旁注、总表及IDA保存同步。真实installed/activated inventory、非空F0和其余私有消费者仍未完成；下一步继续Project library/parent当前C消费者适用性，不重复这两条已完成查询。

## 2026-10-19：Automation读取及Var所有权签核

验收表已纠正方法名前缀误匹配：`Automation.get`不再被`getAllPoints/getType/getDefinition`误算为生产C消费者。三条真实闭包的0参、STRING/ARRAY/OBJECT返回及完整原函数/当前IDA、八tag表至copy+60的前缀和copy/cleanup/析构接线已核。当前Automation模块仅将原数组查看函数等价迁入共用头；返回child借用到outer cleanup前，文本为caller副本。

`automation-read-current/reuse-final-v2`复用原样例/600点C读取、definition及range原始oracle，核verifier与完整输入hash、当前实编private源码/叶helper保持；旧SDK curve verifier新增只读historical模式，区分旧证据与当前PID/IDB/源码。未重部署或新增宿主业务；当前构建沿用190210f。ABI旁注/表与IDA类型/证据保存同步。真实installed/activated inventory、F0非空来源及其余私有消费者仍开放；下一步核Project library/parent导航消费者。

## 2026-10-19：诊断跨线程读取修复及Note布局签核

`diag.chain`原在RPC线程直接解引用Ref/Note数组和undo clone，仅按地址下限判断clone。现用一次GUI快照、公开typed导航及clone类型/跨度检查；canonical与snapshot pitch及旧JSON字段保持，拒绝失败快照，不把缺失派发当成功。静态缺陷已修复，没有新崩溃复现。Note secondary-this/slot、canonical/saved/clone与集合布局的完整原函数/当前IDA已核；ACCESS_BYTES明确为SDK准入跨度。

`diag-chain`SDK/adapter构建及完整离线回归通过，新部署实际C验证空/三音符/undo-redo/显式session及clean重载，诊断读数吻合，完整model/history与源/副本恢复。独立`replay-final`核原始终态、loaded字节、C模型/请求及编译源；全部其它私有产品执行tokens保持。活动clone分支为旧原生证据加离线拒绝，无新增实机pending覆盖。当前owner见SESSION_STATE；真实installed/activated inventory、F0非空来源及其它未签核消费者仍开放，下一步核剩余生产Automation闭包读取。

## 2026-10-19：共享binding/String消费者签核

解包、UTF-8 String构造/retain/release和Identifier pool的完整原函数字节、IDA边界与当前消费者已核。明确raw模型为borrowed、intern key为owned；构造复制且返回out，release消费一引用而不清slot；prune有副作用，外层锁不可省略。IDA原Rust convention/错误返回类型改为已核有效Win64签名，忽略返回不解释为成功状态。

`binding-string-current/ida-final`与`reuse-final-v2`核当前完整实编私有源码、原独立raw C文本/错误恢复/history oracle及其所有输入保持；另复算原IAT export身份与own-process递归锁证据，不重新调用旧PID。产品只有旁注，无重建/部署/新模型业务；原失败保持。剩余真实installed/activated inventory、F0非空来源及其它私有消费者继续开放；下一步核生产Note读取的time-interface/容器接线。

## 2026-10-19：Control增删改与pending消费者复用签核

Point/Curve原生工厂、集合增删、五setter、pending拒绝和两次有限snapshot平移的证据已关联到当前消费者。`pitch-control-current/ida-complete`核完整原函数/表与当前IDA；另补Group容量的indexed/sorted/pointer insert→resize链，确认1B8为int32容量。`reuse-v4`核各编译producer/source/binary、原flags预处理的完整Control函数、used ABI/签名/目录项和原始file/owned清理/history恢复；不重复宿主业务。

当前四个Control诊断头与原transient producer相同；旧collections只新增准入门禁，旧pending仅新增在原模式下为false的transform分支；新增exports均在当前DLL中。原thunk只改intern可见性和另已验收的共享保护。IDB/ABI旁注/总表更新，deferred非空、malformed setPoints原子性、nested/任意matrix/stale/observer/audio仍明确未验；没有新增公开Control C接口或bridge array支持。

事务及native-parity skills已纠正Note/Control管线混用、过时owner名称及finish后追加newUndoRecord的误导，保留名称/触发/语言；未做模型路由试验。产品仅旁注，无重建部署/新模型调用；沿用671868e实际模型恢复与构建，运行状态另只读复验。下一步继续其余未签核实际消费者；installed/activated inventory与F0非空来源仍开放。

## 2026-10-19：直接thunk错误保护修复通过

`sv_thunk_invoke`现在用两层真实Lua C回调进入宿主pcall。错误构造器有合法上一调用帧，宿主捕获InvocationError并恢复frame/hook/errorfunc/栈；SDK释放复制参数并返回INTERNAL，caller session保持。正常调用仍使用原closure/Var/context与结果owner，没有raw模型写或新事务边界。

`thunk-errors`完整SDK/adapter构建、离线边界及实机通过：Point-on-Curve错误self、非法int/String索引之后均可继续正常Curve读取；真实worker C五字段Note编辑、删除、显式session、undo/redo/undo及完整模型/history/source-copy恢复通过。`replay-v2`独立核原thunk模块仅加入共享保护并改变错误返回、编译源token/部署归属/loaded原字节和run/unload终态。早期重放脚本误从output读取expected hex的KeyError保留，为工具失败，无宿主失败。

当前owned host为PID52564/FILETIME134369292904408796，DLL018f8394…；实际模型恢复后transport-final确认inactive/无probe。ABI旁注、总表、Lua skill和IDA保存记录更新；旧正常读取证据按叶路径加共享保护适用性复用。不承诺任意stale/SEH/OOM/async/yield或错误前写入回滚。真实installed/activated inventory、F0非空样本及其它未签核私有消费者仍开放，下一步继续按总表关闭剩余消费者。

## 2026-10-19：直接thunk错误路径已定位，修复开放

`thunk-errors-static/ida-v1`完整原字节/权威IDA及PE异常元数据确认：qualified方法绕过handle类名拼接，Point getter错误self进入Lua env slot7；错误构造器B84760要求当前帧的上一帧不是base，随后E55F00解引用该debug帧。当前direct thunk没有建立Lua CallInfo帧；既有observer错误记录不保护这条直接调用。此为静态缺陷，不是新崩溃复现。

宿主raw protected E4D760有真实C++ catch-all并恢复errorJmp/调用计数，E4C120另恢复frame/hook/errorfunc并整理错误栈；但raw protected自身不建立Lua帧，单独包裹仍不足。下一步核Lua公开C调用入口，以真实嵌套C帧满足traceback，再统一保护sv_thunk_invoke并验错误清理/正常后续调用。两层C帧只是候选，尚无ABI/运行签核；不执行裸wrong-self探针。正常PitchControl读取在92c2724签核，产品未改；inventory/F0非空来源仍开放。

## 2026-10-19：PitchControl正常读取的接线复用

Point/Curve家族标签、RTTI分类和选定读取的当前实现已签核。完整encoder、handle所有权/释放、解析/派发、thunk代码与实际原验收producer保持；callback新增门禁对固定读取arity等价。完整原BODY/slot2/descriptor与当前IDA和PE一致，原始RPC/native读数按样例重新复算并保持恢复证明。Curve大结果仍受原wire合同限制，完整native读数与wire溢出分开。

证据`pitch-controls-current/replay-closed`，对应ABI旁注、总表和IDA已更新保存；静态绑定skill纠正self Var、dynamicCast/unwrap、slot2/BODY和arity说明。无产品行为变化或新模型调用，仅transport只读复核。下一步优先核qualified方法绕过handle类型名解析时的宿主错误分支；此拒绝路径未在正常读取证据中关闭。真实installed/activated inventory、F0非空样本和其它私有消费者继续开放。

## 2026-10-19：共用RTTI签名与身份闭环

已核选定模型/绑定类型描述符及官方cast实际实参，修正JEFUHNTJ/MIDUYS source/target写反的注释，并移除“flag0使RTTI无异常”的泛化；C调用代码原方向正确。PE unwind独立证明IDA把dynamicCast与邻函数合并，现已拆分、设已核Win64签名、追加注释并保存读回。证据及复算见`rtti-current`与C_ABI_REVALIDATION；总表对应私有项更新为静态通过，未泛化到其它类型/所有native业务。

当前C执行token及所用来源保持，原模型/history验收复用；无重建部署或模型修改，C/C++头文件检查与公共边界守卫通过，仅复核精确owner的transport/session状态。现有RE skill的RVA公式、dynamicCast/unwrap混淆及registry安装清单误导已同步修正，未变更触发和权限。剩余PitchControlCurve/Point等RTTI key、其它私有消费者、真实installed/activated inventory及F0非空样本仍开放；接着核前述具体类型消费者。

## 2026-10-19：单音符编辑/删除RPC修复

`sv_edit_note` / `sv_remove_note`已去掉全文扫描索引与文本截断；edit整单验证，不再忽略无效字段而应用其余字段。精确int32索引、int64 blick时间及组合结尾溢出、JSON文本/重复字段均检查；GUI目标范围验证后复用原公开C setter。保留逐字段undo边界和caller已有session，仅finish隐式session；实际remaining读回，late SDK错误诚实报告可能已修改。

`edit-note-json`保留旧假成功断言失败、严格专项和SDK/adapter exit0；当前真实C核对共享音符五字段长文本、原五记录undo/redo/undo、显式编辑/删除及删除history，最终完整模型/工程history恢复并保持源/副本。底层C实现/ABI未改，复用适用Note集合/数字/文本静态及运行时字节证据。当前owner见SESSION_STATE。

inventory安装/激活、F0真实非空样本与其它未签核私有消费者仍开放；其它legacy payload未作普遍保证。

## 2026-10-19：批量插入RPC修复

`sv_add_notes` / `sv_batch_edit_notes`已移除64音符和31字节文本截断，先验证完整数组再GUI派发；非法尾项、类型/重复字段、pitch与时间溢出不再部分应用或假成功。显式`timeUnit:"blick"`保留int64精度，省略时保留旧量级转换。全部独立工厂准备后通过原官方addNote路径一次事务附加，只释放本批wrapper；保留caller已有session，晚native/清理失败诚实报告实际前缀。

`batch-notes-json`保留旧假成功断言失败、默认true共享owner执行token保持证明、严格离线失败/65音符/选择性所有权测试、SDK/adapter构建exit0。新部署实际C完整模型验证三音符小blick/长Unicode、单次undo/redo/undo、alias插入与显式session保留，工程/history/source副本最终恢复。当前owner见SESSION_STATE；原Note factory/collection ABI和普通C setter证据按限定变换复用。

下一项为`sv_edit_note`/`sv_remove_note`旧解析与错误处理；inventory安装/激活及F0真实非空样本仍未完成。此次未将这些缺口升级为通过。

## 目标与执行状态

目标是独立核实并修正现有 SDK／宿主 ABI，交付可实际使用、结论可追溯的接口。范围以现有 layout、公开 C 合同及实际消费者为依据，按读取、增加、删除、修改验证；每项记录 ABI 旁注、证据、拒绝语义和官方支持的事务／通知／undo 行为。

**ABI 复核已恢复。** 自动提取的逐项范围见 [验收总表](SDK_ACCEPTANCE.md)，公开接口、私有地址／签名、布局和生成目录独立列项。未逐项核对适用性的历史证据明确标为待复用，不能据此宣称全 SDK 通过。总表建成后已直接修正 Automation.remove 并完成代表性克隆 CRUD，见下节。

目前不报告逐 ABI 完成百分比。总表以当前维护源码和调用者为准；后续按功能域复用适用证据及关闭具体缺口，不扩展平行台账。

## 本轮：修复声学参数 RPC 的截断与静默忽略

`sv_set_voice` 改为先验证完整params，再在GUI执行masked C setter和实际读回。小数singers、错误类型、重复已知字段、非法索引、float32溢出及原double越界不再截断或忽略后继续写入；补loudness键。可选vdbUri／vocalMode分别断言当前绑定／preset标签，不伪装为身份或preset写入。成功响应JSON编码，SDK错误保留sdkCode；本次隐式session完成通知，已有session留给caller finish。

`set-voice-json/baseline.json`复现旧代码把singers2.75返回成功（独立测试进程断言，非host crash）。专项、最终完整SDK／adapter构建与离线回归通过；数据库绑定的可选index提取复用同一私有函数，其专项也通过。`live/report.json`验证整单拒绝与隐式session、八字段真实C位值、已有session保留、no-op/history、undo／redo／undo及完整工程恢复；postflight同owner、inactive、无probe、双DLL／fixture哈希及存活通过。当前owned PID17620，详情见SESSION_STATE。

真实installed/activated inventory、F0 DOUBLE／VOID样本及剩余未签核消费者仍开放。下一步核其余legacy模型写入的旧全文参数提取，优先检查多音符修改是否忽略错误字段或发生部分写入。

## 此前：修复数据库绑定 RPC 的参数与响应

`sv_bind_singer`／`sv_set_database` 不再用全文字符串搜索提取参数。JSON转义名称正确解码；显式非法索引、重复成员、NUL及过长名称在GUI调用前拒绝，缺省轨道0兼容保持。返回的名称／language／phoneset使用JSON编码。donor查找、完整七字段绑定、读回和session收尾在同一GUI回调；读回或finish失败不再返回假成功。这仍只复制工程主轨绑定，不是安装／激活枚举。

旧代码在专项测试首个正常返回中产生非法JSON，保留于`bind-database-json/baseline.json`（独立测试进程断言，非宿主崩溃）。修复后的专项及完整SDK／adapter构建、离线回归通过。`live/report.json`实际验证转义名称绑定、别名no-op、拒绝不改模型/history、undo／redo／undo及完整工程恢复；`postflight.json`确认精确owner、inactive、无probe、双DLL和源／副本哈希及存活。当前owned PID36072；详情见SESSION_STATE。

剩余真实inventory／F0及其它未签核消费者保持开放。下一步核`sv_set_voice`的旧JSON数字／文本解析及错误传播，复用已验收的C声学setter。

## 此前：Automation 暂存状态检查的当前适用性

已核 setter 实际读取的三个 uint64 暂存计数及90h最小读跨度。ctor／stage／shift／commit完整字节与权威IDA一致，部分／全选、提交与history的旧证据按原始请求／结果和未变样例独立复算；当前GUI setter、getter、thunk及所用ABI与已验收add消费者保持。任一暂存计数非零在session／history／官方增删闭包前返回SDK NOT_READY；这是SDK拒绝合同，不能推成官方闭包的pending分支。真实pending setter仍仅有隔离测试证据，不新增实机覆盖。

验收表不再把这些已核生产字段列为未知，IDA追加注释已保存读回。本轮无产品行为变化或宿主操作；真实声库inventory／F0仍受下面的来源缺口阻塞。继续核其余实际C消费者，已通过的Automation增删改不重跑。

## 此前：排除声库安装状态的两个误判来源

`inventory-source/installed-status-{static,producer}`核对完整原函数字节：A6B030 的 `versionLatestInstalled` 在本地 preferred major 无效时取备用版本键，不能单独证明安装；D8AF60 的界面列表仍复制同一个 manager。D70370 从 ProductRecord 取得 license_type 和剩余试用天数，D8A9E0 通过该门禁后才按 entry fallback 分到 NOT INSTALLED。界面不是第二份安装／激活清单。

AA6FE0 的目录检查以 AFBE10 产品记录为入口。现有空记录、物理文件、目录请求完成及工程绑定均不足以提供有效的声库参考；真实 inventory 与 F0 DOUBLE／VOID 样本仍阻塞。下一条必要证据是宿主正常注册的非空数据库版本及其有效 descriptor，再补实际 C inventory／F0；不调用未核版本构造器来制造参考，不重复空表请求。新增 ABI 旁注与 IDA 注释已保存读回；本轮无产品代码变化或宿主操作。此来源调查到此暂停，接着核总表中仍待签核的 Automation 私有字段／消费者适用性，复用已通过的读写路径。

## 已核实的规模

| 清单 | 数量 | 含义 |
| --- | ---: | --- |
| 公开 C 函数声明 | 130 | 当前头文件的函数数；已有符号检查证明 adapter 全部导出，不能据此认定行为全部通过 |
| layout 定义 | 536 | 最近清单包含地址、字段、槽位、尺寸等，不能全部当成独立函数 |
| 其中 VA 项 | 183 | 待与函数、数据、闭包和消费者逐项对应 |
| 生成的闭包目录 | 374 | 登记数量；不等于 374 项都已实机验证 |
| 原样例 | 11 轨／42 引用／28 库组／451 音符 | 已建立主要内容的文件预期和实际读取比较 |
| 样例自动化 | 351 条曲线／84 个控制点 | 正常点集及多批区间、插值、临时态证据 |

上述清单有交叉，数量不能相加作为 ABI 总数。符号清单见 `captures/revalidation-20261018/factory-arity-v1/surface-v1/report.json`；layout 清单见 `captures/revalidation-20261018/automation-clone-v1/inventory-v1/inventory.json`。

## 功能进度

“通过”均限定于已有报告覆盖的场景，未表示任意输入和生命周期全部通过。

| 领域 | 已完成 | 当前结论／剩余 |
| --- | --- | --- |
| 历史材料与 MCP | 42 份历史材料归档；IDA MCP 配置及调用 | 归档与连接完成；旧材料和 skills 的技术断言仍需按证据处理 |
| 布局与调用边界 | layout 集中管理；已修正多项签名、线程、文本和 owned 结果处理 | 已建立逐项总表；Project/editor七读取已签核复用，其它域继续 |
| 工程与模型读取 | Project/editor、Note七字段、Ref/Mixer/Track七标量、名称以及Project/Track/Ref/Group指针/数量/index证据已核当前适用性 | 文件/官方/C、GUI-worker与拒绝已复用；指针borrow，不证明移除/换工程后的stale安全；bounced没有文件序列化值 |
| Note 基础增删改 | 当前产品工厂/排序增删，以及裸小数pitch/组内Unicode lyrics与history实机通过；七字段文件/C读取和数值/文本旧矩阵已核复用 | 完整捕获模型/history0/0恢复；旧pending/原子引用观察保留其时点范围，不扩称任意stale/detached/reorder |
| Note detached／auto-mode | 当前读取/GUI/RTTI保持，原grouped与detached→attached C/provider证据已核；完整Note及继承注册和官方恒true getter已核 | AUTO为本版官方固定结果；MANUAL/false也表示读取失败。官方无mode setter，live有效输入返回UNSUPPORTED；非stale安全 |
| 数学换算 | 修复roundDiv返回对齐blick、负值与溢出、float32舍入、BPM fallback和秒数运算顺序；live/mock共用纯C规则，新版真实C与官方闭包代表结果一致 | 零unit保留SDK特有fallback；不宣称穷举CRT末位/FP状态/Lua解析，常数BPM不代替工程tempo map |
| 工程打开 | 当前C入口、完整parse/install链、session/UTF8所有权和路径拒绝已核；复用active reload、Unicode/restoration及当前样例C读回 | 先结束session；SV_OK需内容读回。有效当前格式样例限定通过，legacy/corrupt UI与任意stale/direct-C混合bridge生命周期未验 |
| 初始化／ready | 修复live无条件成功、mock恒true及分配失败；adapter失败后不启动RPC；真实C foreign拒绝、worker/GUI和ping通过 | ready为初始化成功及当前GUI barrier完成；工程、声库和计算结果各自检查，不把启动指纹当全部ABI或任意版本认证 |
| Mock工厂／生命周期 | 修复满表Track/Ref未登记分配、Automation未释放、失败组合残留、文本截断及借用工程名悬空读取；Note便利工厂复用setter | reset统一持有并释放；新C容量/拒绝/回滚与重置验收通过；tick拒绝无效增量，固定120BPM模拟非tempo-map/音频证明；legacy默认值只初始化旧SDK结构 |
| 公共RPC入口 | live/mock共用信封/ID/完整响应检查，修复NULL、转义/嵌套误路由、重复成员及截断假成功；补live C导出；Track/Note legacy读取编码修复 | 宿主实际C正常/拒绝/guard及全样例模型/history保持通过；其它legacy payload与diagnostic语义未整体改写，非完整batch/notification规范 |
| Ref 时间／音高偏移 | 当前产品RPC→公开C，非空额外Ref的宽int64时间、小数音高截断、官方/C读回及undo／redo通过 | 完整捕获模型和history0/0恢复，源/副本不变；直接C拒绝为离线，实机拒绝在wire；不新增detached/worker setter/equal/reorder证明 |
| Note 属性与组音阶 | 字典/owned结果及thunk当前适用性已核；原属性读写/清空/转换/history和音阶pair/转换/非undo关系已复算 | 原生诊断路径通过，非新增public typed C或nested JSON输入合同；pending/detached旧C-owner范围不自动升级；见 [属性](NOTE_ATTRIBUTES_REVALIDATION.md) 与 [音阶](GROUP_SCALE_REVALIDATION.md) |
| Note 选择、移动与缩放 | 暂存快照、邻接处理、非零引用偏移、共享组、合法音高端点、undo／redo | 主要场景通过，见 [移动](NOTE_MOVE_BOUNDARIES_REVALIDATION.md)、[缩放](NOTE_RESIZE_REVALIDATION.md) |
| PitchControl | 读取、工厂、集合增删、五个 setter、排序及差异临时态 | 主要场景通过，见 [音高控制](PITCH_CONTROL_REVALIDATION.md) |
| TimeAxis | 文件／官方／C读取、四个增删入口、原点重插、重复键与 history；最后标记保护 | 旧正常路径已核对复用；新产品最后存在键返回NOT_READY、absent成功no-op、普通删除/history及恢复通过；不扩大到任意极值和非整除分母 |
| Track | 当前泛化工厂/Project挂接及history通过；main-ref已核复用；多轨删除及最后歌声轨保护 | 最后一条歌声轨删除定案为build131585宿主限制：官方菜单禁用、Lua已有fatal证据；SDK返回NOT_READY，不宣称删至零成功 |
| Automation 读取与基本写入 | 点集、闭区间、标量／数组求值、linear／cosine／cubic、临时态；公开 C 新增／覆盖／按索引删除、bridge/legacy区间删除及附着曲线清空/history | 代表性非空BASE清空及空清空不新增历史通过；overlay/pending不外推 |
| Automation.clone | 普通及临时状态的 owned 两代结果、独立树及 base-only 复制；空／非空源代表性克隆 CRUD | 克隆CRUD及源／sibling隔离、释放、恢复通过；新产品C／bridge／legacy删除门禁与history也已通过 |
| Mixer 与 FX | 混音五setter的当前wrapper/可达owner与旧实机/history/拒绝证据已核；完整FX v2 C读写通过 | bounced按官方非undo验收；四Mixer setter保持26FX；旧FX合同迁移v2；不声明可听DSP证明 |
| Playback | 五C读取/seek/play/pause的当前适用性已签核；原实际C、活动head区间、拒绝/history保持及恢复已复用 | loop0/pauseBehavior0；seek消费至document/display已证，非逐callback/像素/音频波形或其它模式证明 |
| Project history／GUI派发 | 当前完整history/finish及used ABI、修复后生产派发/测试适用性已核；原实际worker C和当前产品正常GUI完成复算 | 边界不等于action/flush；空false、active-only finish保持；不扩大旧Note监听到所有setter或任意host busy/paint |
| Editor Track／Group 选择 | 当前入口、类型/工程归属、固定arity及双wrapper/VOID清理已核；原实际C、官方/文件读回与完整恢复已复用 | 保留instrumental激活忽略及聚焦当前歌声主引用的官方限制；foreign/stale仅隔离，不扩大到pending编辑终结/全局绘制 |
| Session／Lua | 原worker C生命周期、只读eval、三类错误后释放/重建、长源码/拒绝与finish已核当前适用性 | 当前wrapper/dispatch/observer与所用ABI保持；新增discard cleanup仅按空C工厂owner表准入；非async/并发/模型回滚或通用UI证明 |
| Voice／database | 四typed C读取及工程绑定查询已核当前适用性；当前worker C声学参数与数据库绑定、C拒绝、history及完整恢复通过 | full/fields别名和validation保持；改变的共享owner已补代表性验收，旧完整matrix不自动升级；工程绑定不证明安装／激活，真实inventory未解决 |
| 计算音高 | C路径、静态签名／单位／坐标、离线映射与所有权、实际C未就绪／拒绝通过；已定位所捕获的未就绪分支 | 前次只读捕获全样例A8=2/AC=0、持锁manager无注册条目，无法解析descriptor；真实DOUBLE/VOID阻塞，不等于安装/激活结论，本批未重复空registry探测 |

## 当前关闭：公共 RPC 信封、响应及缺失 C 导出

两端`sv_rpc_dispatch`现在共用顶层JSON解析、完整id序列化、重复成员/版本/params检查及响应完整性校验。live不再用全字符串搜索选择method/id，mock补NULL检查；非法或无法容纳的响应不再返回成功的残缺JSON。公开合同明确0表示完整响应（可包含协议错误）、-1表示C参数/无法表示响应，缺省id回复null及缺省version兼容，且响应失败不撤销已经执行的动作。

legacy Track名称与Note列表使用JSON编码并立即复制借用文本，替代未转义拼接及8192B中间缓冲；`max`越界明确拒绝。还发现live DLL未导出已公开声明的`sv_rpc_dispatch`，现已补齐，mock已有的导出保持。完整SDK/adapter构建与离线回归通过；`rpc-dispatch/live-native-v2`经GetProcAddress调用真实C导出，正常/转义与大整数id、拒绝、NULL、容量/canary、截断错误及文件音符读回通过。完整示例C模型/history前后相同；postflight确认inactive、无probe、fixture/DLL及存活。

旧mock空指针失败、初轮64B长度假设/测试link stub不足、启动读取session前提及tools.list拼写错误均保留，未冒充宿主崩溃或产品缺陷。启动只读session已完成finish；最终owned host为PID9248，后续使用前按SESSION_STATE重新核身份。其它legacy payload helpers/诊断语义并未全部签核；下一步回到真实installed/activated inventory与F0实样的未解来源，以及剩余私有ABI接线。

## 此前关闭：mock 工厂所有权与失败路径

Track/Ref注册表满后不再返回未登记分配；Automation归入reset释放链，组合main-ref创建失败会回滚未交出的Group。工厂UTF8/容量检查替代静默截断，GroupRef拒绝非当前Group，Note便利工厂复用现有setter验证数值并保持detach无history。工程替换先复制借用文件名，修复从自身文件名重建时的use-after-free；无效工程名先拒绝，分配失败仍按既有替换语义进入not-ready。reset仅替换一次并清空session/history。负数/NaN/Infinity tick不再污染播放头。

`mock-lifecycle/targeted.json`保留旧源码失败和修复后实际C通过结果，覆盖UTF8/数值/容量拒绝、allocation失败、部分创建回滚、reset回收及正常tick/end。公开mock头文件明确registry/reset所有权、默认值、容量及固定120BPM限制；Automation测试迁移为reset释放，不再跨ABI直接free。legacy `sv_fx_params_init_defaults`两实现为相同纯C函数、NULL no-op、整结构清零及固定兼容值，公开注释明确不代表宿主完整FX模板。

SDK完整构建及离线回归通过（`mock-lifecycle/build.json`、`sdk-build.log`）。重建live archive的非零成员时间戳改变整体hash；解包后的代码对象与已有对象／本轮起点源码重编一致，见`live-objects/complete-v2.json`，无需宿主重部署。误用较早Automation对象的比较失败保留，未据此判定产品回归。

该批仅改离线mock及合同，不升级为宿主行为证明；后续RPC结果见上节，inventory与F0实样继续开放。

## 此前关闭：FX v2 getter 的当前适用性

已核完整getter BODY、trampoline、builder、filter及闭包表与权威IDA/原始PE一致；当前读取/解码函数及used ABI保持，单arity改min/max后固定0参准入等价。公开C描述器重编确认200B、全部字段offset及枚举值保持；原样例/FX变体的文件、官方结果与原始C输出，以及cold env、GUI owned释放、typed拒绝和调用者保留副本均复算通过。当前源码重编FX/thunk对象，与当前SDK归档及已验收`fx-public`真实C读写对象逐字节相同。

证据为`fx-getter-current/{replay,source-objects,ida-checkpoint}.json`；原始实机输入输出沿用`fx-sdk-v1/sdk-live-v4`及`fx-public/live`。只重编公开布局描述器与两个对象，没有产品部署或新增native业务调用；IDA旁注保存读回。范围不扩展为可听DSP、stale/deleted Mixer或pending overlay保证；mock仍无完整v2 schema，不将其拒绝当成宿主限制。

FX读取范围保持上述限制；真实installed/activated inventory、F0实样继续开放，不重复旧空registry路线。

## 此前关闭：工程打开的会话／返回合同

已核当前`sv_open_project`与完整native parse/install链：GUI先end SDK session（active则finish），再构造并转交owned UTF8路径；非空／UTF8／长度／suffix／文件检查先于GUI。原公开头文件“active session时拒绝”与实际实现和重载调用者矛盾，现已改正；`SV_OK`只表明原生调用完成，需读回文件名/内容确认。公开合同补明借用路径、错误、失效指针及legacy/corrupt-file UI限制。

`project-open-current/replay-final.json`复算旧active reload、Unicode/emoji路径及恢复、typed/path拒绝；当前session/JSON owner/reset接线与完整IDA/PE字节保持，最近initialization部署的样例完整C读回可复用。函数指针类型集中化仅改变四条独立mov的调度；无关singer函数声明不影响路径。原两个过宽比对失败保留，不当作SDK失败；IDA旁注保存读回。本轮只改合同/旁注和验收表，无新native加载或产品重建。只读postflight确认当前owner、inactive、无probe、fixture/DLL与存活保持。

工程打开的后续边界与原有使用限制保持，见上述合同及逐项总表。

## 此前关闭：初始化失败及真实就绪判断

旧真实DLL在普通进程中`sv_init`返回OK并令ready为true，已保留`initialization/foreign-before`。live现由一个owner检查固定main image、readable/executable与MEM_IMAGE归属及已核完整函数指纹；失败保持未初始化并返回typed错误，支持启动重试。`sv_is_ready`实际等待GUI barrier，不创建session。adapter只在SDK准入成功后启动业务RPC，保留有界启动重试；普通进程的新真实C返回UNSUPPORTED/ready=false。

mock不再恒true，按工程是否存在返回ready；分配失败的init返回INTERNAL，lazy Editor/Playback返回NULL，session begin不假激活。生产代码的权限/guard/字节/GUI/分配失败及重试回归、SDK完整构建和adapter构建通过。新版实际worker/GUI init、ready及生产ping通过，完整捕获模型/history、源/副本保持；独立raw/编译产物重放见`initialization/replay.json`，IDA指纹旁注已保存读回，`postflight.json`确认最终owner/inactive/无probe/文件及存活。生命周期skill同步当前owner部署、初始化和派发合同，去掉进程名终止与worker inline旧说法。

下一步签核公开工程打开C入口及其余mock/共享接口；真实inventory和F0仍开放，继续保留现有阻塞，不重复空registry探测。

## 此前关闭：数学结果及错误闭包目录

`math/before-corrected`保留真实旧C差异：roundDiv(15,10)返回20而官方为2；seconds2Blick(0.3,93.234)少一blick；pitch/frequency缺少官方float32舍入，非正BPM擅自回退120。`sv_math_contract.h`现在统一两后端规则，保持原生运算顺序与明确的整数转换结果。修复quotient同时保留宿主负值分支/64位wrap；零unit的SDK原有安全fallback单独写入合同。产品数学实现使用纯C算式；诊断调用官方数字闭包，没有模型写入。

独立实际注册还修正`SV.blick2Quarter`错误表14159B370→14159B930并补正确大小写`SV.pitch2Freq`，经生成器更新目录；旧小写兼容项保留。`after-signed`最终部署后的真实C/官方闭包结果一致（含负unit及INT64_MIN/-1），完整捕获模型/history保持，源/副本不变，`replay-signed-final`独立复算通过。SDK完整构建/回归、adapter构建与当前对象一致性通过，旧未知arity总数断言改为验证实际门禁策略。IDA旁注保存读回，`postflight-signed.json`确认最终新owner/FILETIME、inactive、无probe及存活；captures实验产物不提交，维护的目录输入随生成C更新。

下一步处理初始化/ready无条件成功问题；真实inventory/F0及其余未签核项继续开放。

## 此前关闭：Automation.add 与 Note detached／mode 合同

`automation-add/replay-final`核实公开新增入口、完整可达共用owner、定义范围/ARRAY解码、BOOL及session首错/finish。后来添加的其它模型/传输分支对固定Automation.add不可达；原冻结源、COFF成员和实际部署DLL相符，原C新键/覆盖/no-op/拒绝/history及完整恢复已复算。新private ARRAY decoder与旧局部helper等价，共享thunk沿用上一批签核，现有生产定义/所有权边界回归通过。相关完整原字节与权威IDA bounds保持；未重跑同一实机矩阵，不把其它旧操作自动升级。

`note-capabilities/replay-complete`核实当前标量读取对原正常/worker与detached→attached证据的适用性；文本扩展不影响mode/detached分支。独立完整Note注册（含继承）、官方getter及ctor字节证明本版getter合法输入恒true，且没有`setPitchAutoMode`注册；支持live setter的条件不成立，保留明确UNSUPPORTED合同。公开头文件说明AUTO固定与失败中性值，未虚构字段或undo。现有完整布局/拒绝回归通过，IDA两处结论保存读回。真实inventory/F0与其它未签核接口继续开放；下一步处理总表剩余初始化、数学和mock合同。

## 此前关闭：编辑器选择的当前适用性

`editor-current/reuse-final.json`复用原`selection-controller-v1/live-v2`：入口与类型/当前工程成员校验不变，精确arity1目录等价；提取后的共用对象方法保留独立self/argument wrapper、borrowed alias拒绝与VOID结果释放。早退新增清理只作用于零值本地Var，不调用宿主。固定`__ptr__` interner和三指针closure调用的类型集中化已逐项核对，并重用当前共享thunk/session/导航域证据。

原实际C选择、文件/官方名称UUID/offset、native GUI事件与完整模型恢复独立重放通过；相关完整原字节、权威IDA bounds及已有注释仍一致。现有生产片段选择回归与完整thunk nested/alias/owner回归通过。本轮没有新host调用或产品重建；不把离线stub当成新的实机验收。instrumental、foreign/stale和pending-edit限制如表；下一步核对总表剩余公开C项。

## 此前关闭：正常目录请求的 inline callback 生命周期

`inventory-source/catalogue-live-v2`实际GUI85336调用正常AECA40目录请求：completion copy1/move2/destroy4、源被消费、invoke1在GUI、refs0及后续GUI barrier后卸载通过。发布记录数仍为0，basic project/session snapshot相同、inactive，源/副本及产品DLL不变。`catalogue-postflight.json`同owner/FILETIME、commits52、无probe与10s存活；没有授权cache、认证操作或凭据内容读取。请求完成不等于HTTP成功，零目录也不是零安装/激活，真实inventory/F0继续开放；不重复同一请求。

`catalogue-callback-static`与IDA完整bounds核对复制/移动/释放、网络线程→宿主消息队列→response callback→线程销毁。权威IDB缺失的72F680由原PE .pdata的72F680..72FF9D恢复，未改字节；旁注保存读回。严格helper和inline borrowed-context隔离回归通过，`build_track_removal_probe.py --catalogue`现自动冻结并运行该回归。`catalogue-request-replay-final`独立复算原始loaded bytes、当前编译消费者、callback balance/终态、文件与拒绝记录；不扩大至heap target/RTTI slot3/取消/shutdown。

首次`catalogue-live`漏入口action白名单，返回20后卸载1，未进入宿主请求；旧report的pending=true是控制器标记错误，原件保留，最终重放按terminal20/unload1明确判为已结束。白名单及此标记已修正。

缺少可解析声库参考仍影响真实inventory/F0。本轮已判定正常目录请求也未提供参考；下一步转向总表尚待核的编辑器Track/Group选择C接口，不以已签核域代替完整SDK完成。

## 此前推进：目录发布路径与会话凭据存在性

`inventory-source/catalogue-publication-static`确定AECA40→7318B0分页请求→731C80/AF6900→7317E0将目录写入registry+B8并通知listener。header构造AF3FA0使用“Bearer ”+registry+30 String；publication必须有completion target，NULL走错误分支。完整原函数字节/IDA bounds一致，旁注已保存读回。此路径是网络与registry修改，不是独立本地安装枚举；callback完整异步所有权仍未核验，未调用它。

`session-presence-live`仅在GUI读取凭据存在性布尔和phase/gate：false、0/false，两快照一致，inactive且terminal卸载；没有凭据内容/地址、cache、网络或manager/文件重扫。严格helper与privacy/refusal回归、独立`catalogue-publication-replay-final`通过；`session-presence-postflight.json`同PID/FILETIME、commits52、无probe、源/副本/DLL保持。凭据空不等于授权失效，也不能唯一解释旧空registry；未验证匿名服务器响应。产品DLL未改。

memory-layout skill中错误的InstalledVoiceArray、TimeAxis+10、String header、通用unwrap断言及旧Frida入口已纠正；保留原触发范围。下一步核对正常目录加载completion的复制/释放/完成路径，再决定是否能以正常请求取得有效非空参考。真实installed/activated与F0 DOUBLE/VOID仍开放。

## 此前关闭：Project 历史与 GUI 派发消费者

`history-current/reuse-complete`复算原worker C的边界记录、NULL/错类型、空历史false及undo/redo/undo；完整当前history/finish消费者、私有状态/签名和used ABI与原compiled sources保持。newUndo只标记下一动作边界，不新增action或flush。三条完整原函数及IDA bounds一致，注释保存读回；原Note四同步监听观察保持原build/action范围。

生产GUI派发整段、修复后的completion/cancellation测试与提取/编译/执行方式均保持，复用`factory-arity-v1/build-v2`原通过结果；早期`dispatch-completion-v2`退出0仅是bug复现，明确排除。另复算`automation-clear/live`实际C的GUI完成、worker区分、terminal卸载和恢复标记，不重做业务。公开注释补清回调完成与业务结果、借用参数及30s只取消未开始请求；不是任意宿主繁忙/paint/audio保证。本批无新宿主操作或产品DLL修改。

下一步返回真实inventory／F0的共同阻塞，寻找非空宿主注册来源及其就绪条件；不重复空manager、license_type或catalogue flag路线。

## 此前关闭：Note 属性／组音阶字典消费者

`revalidation-20261019/{attributes-current,scale-current}/consumers-complete`核对当前字典/owned结果消费者、完整thunk代码、used ABI和原compiled closure指针。只有等价exact0/1 guard与intern可见性变化。原始请求/输出复算通过：Note 属性读取、full/sparse、非空清空、转换/有限边界和history/恢复；音阶规范pair、有效field转换、owned释放/input poison、历史关系及恢复。音阶官方setter不新增undo，Note undo/redo也不回退它，不补造记录。

pending/detached原件复算后仍保留旧C factory/scalar owner的采集范围；本批不是整条旧C链的新验收，也不新增public typed属性/音阶C API、generated setter或nested wire合同。当前strict helper构建、原始完整函数/边界的IDA再核、旁注保存读回和门禁通过；没有产品DLL修改或新宿主操作。下一步Project undo/redo与GUI派发消费者；真实inventory及F0 DOUBLE/VOID继续开放。

## 此前关闭：附着 Automation 清空／history

`captures/revalidation-20261019/automation-clear/live`经当前产品bridge官方闭包清空样例mouthOpening的四个BASE点：VOID、实际C空读回、undo/redo/undo及重复空清空不新增历史通过。`replay-v2`独立重算原请求/响应、文件点集、完整加载字节、C读数、GUI/句柄释放与history；BODY/closure/core完整原字节又与IDA核对。原生重开同一副本后完整捕获模型/history0/0恢复；`postflight.json`确认同owner、inactive、无probe与文件hash保持。产品DLL未改；不扩大为overlay/pending或通用生命周期验收。区间删除已由此前产品批验收，本批没有重跑。

声库来源仍阻塞：前批已确定Product+30是license_type；本批完整AF8A70解析器进一步确定+110/+111/+112分别是trialable、显示下载按钮、非空upgrade target，均非安装/激活。证据`inventory-source/catalogue-static`及IDA保存读回；没有新registry/缓存/网络探测。缺少真实非空宿主注册参考，不能用物理文件、目录flag或工程绑定代替。voice skill中仍将D7CA30称为待验inventory的残留已纠正：它已被证明是selected/current Ref集合。下一步转向会话执行／通知消费者的适用性，真实inventory/F0继续保留阻塞。

## 此前关闭：Voice／database 当前产品

`voice-c-v1/current-read-reuse-complete-20261019`复用四typed C getter的文件/官方/GUI-worker及typed refusal/输出canary证据，当前reader、callback/public布局、声明和所用ABI保持。`project-singers-v1/current-reuse-v2-20261019`复用五个工程名字、42 effective Ref、容量/输出保持和exact membership；聚合/wire owner保持。归档DLL/SDK按原build哈希核对，未拿当前产品覆盖旧时点。

共享setter owner后来改变，故用`revalidation-20261019/voice-current/live`补当前worker C：Track full、额外Ref sparse声学参数和Track/Ref两种数据库绑定，实际C拒绝、官方声学/C descriptor读回、undo-redo-undo、调用者descriptor覆盖及完整捕获模型恢复通过。`replay-final`独立复算原始请求/响应、加载完整函数字节、全模型/history和观察句柄释放，并重编译四owner对象匹配当前SDK。源/副本不变，最终history0/0、inactive；没有新equal/atomic/detached/pending或音频保证。读取和别名/validation保持的证据可复用，旧写入完整矩阵不自动认定适用。

ABI旁注、IDA保存读回及声库skill过期占位表描述已同步；产品DLL未改。下一步真正installed/activated来源与F0已完成参考，避免重复空registry观察；其它公开接口按总表继续。

## 此前关闭：Playback 当前适用性

`playback-v1/current-control-reuse-final-v2-20261019`核对五public wrapper、完整read/control/dependency/session函数、callback/default布局、所用ABI和五条目录；seek共用owner仅TimeAxis删除guard不可达、fixed1准入等价。旧getter guard后来迁移/重命名并增加active concrete-sample跨度检查：paused前缀保持，active路径采用后续control/head证据，未假称整旧helper完全相同。

`current-read-replay-v3-20261019`、`current-seek-replay-v2-20261019`、`current-head-replay-20261019`与`current-observer-replay-20261019`独立重算原始C停止/活动读取、seek/拒绝/history保持、loop0 play/pause、document/display消费及完整恢复；历史DLL与当时ownership哈希匹配，不要求等于当前新产品。各报告均在playback-v1内。没有新宿主控制或新产品构建；不扩称其它mode、逐callback、像素/波形或通用生命周期。

ABI旁注/总表及IDA保存读回完成，工具/负向门禁和公共层检查通过；`current-host-reuse-20261019.json`确认同owner、inactive/commits37、无probe及源/副本hash保持。Ref偏移旧SDK记录已找到，但缺构建归属与完整模型/history恢复证明，尚未签核；下一步补当前产品代表性偏移写入验收。真实F0与installed/activated inventory继续开放。

## 上一批关闭：模型标量与名称

`model-scalars-v1/current-reuse-final-20261019`签核Ref time/pitch、Mixer gain/pan、Track bounced/mute/solo七个读取：当前函数/回调布局/ABI/声明保持，原GUI/worker、NULL/错类型和文件预期重算通过；bounced仅官方/C一致，没有虚构文件值。`mixer-setters-v1/current-{boolean-}reuse-final-20261019`复用实际C changed/equal/拒绝/history和完整26FX保持；bounced保持官方非undo行为，以C恢复。

`name-setters-v1/current-{shared-}reuse-final-20261019`复用Track、main/library/shared Group名称的Unicode/空/NULL/equal/长文本、caller释放后读回、history和全部捕获模型恢复。当前wrapper/读取/FLS/session及HostSetter默认值保持；仅排除对固定接收者不可达的Playback/TimeAxis条件分支（Mixer另排除Group跨度检查），其余owner代码完全相同，固定1参目录/slot2相同。共享String机制沿用已签核Note路径，不重跑同一实机机制；直接核心/原子/任意pending-stale和音频不外推。

本批无产品修改/重建/宿主写入；ABI旁注、总表和IDA保存读回同步，验证器负向门禁及适用检查通过。当前只读`model-scalars-v1/current-host-20261019.json`确认同owner、inactive/commits37、无probe和文件hash保持。下一步Ref偏移写入/Playback等未签核域；真实F0与installed/activated inventory阻塞仍开放。

## 上一批关闭：Note 标量写入与读取证据签核

当前产品`note-collection-setters-v1/scalar-live-v2-20261019`通过实际导出C的裸小数pitch、组内Unicode lyrics、官方/C读回、隐式finish/显式保持、undo/redo/undo及非法pitch拒绝；内部重开字节一致样例后，全部捕获模型及history0/0 clean恢复。`scalar-replay-v2-20261019`按原始请求/响应和独立文件预期重算；完整原始及loaded函数范围核对。七字段读取覆盖完整样例，非任意编辑态的新观测。

`note-{numeric,text}-setters-v1/current-reuse-final-v2-20261019`核对旧编译源码hash、当前wrapper/读取回调及布局/所用常量/签名/FLS、固定1参目录→slot2，重算原数值/文本实际C边界、history与通知数据。共用owner新增其它域分支、invoker类型迁移和intern调用变化已单独检查，由当前代表性C路径补齐；不宣称整个旧owner未变。旧pending和String原子观察仍属原时点，没有新hooks或任意生命周期证明。`note-read-boundary-v1/current-replay-20261019`、`note-time-v1/current-replay-v2-20261019`、`note-text-v1/current-replay-20261019`重算有效快照/worker/文本读取，失败历史保留。

本批仅诊断与证据接线，无产品行为修改/重建部署。严格helper构建、工具/边界/总表检查通过；IDA五处追加注释已保存读回。首次helper参数顺序编译失败、首次controller旧产物缺label预检退出及旧全文件历史门禁失败均保留，未执行不明原生重试。当前reference为scalar-live-v2，ownership仍TimeAxis部署PID78672；`scalar-host-after-20261019.json`确认inactive、无probe、源/副本hash保持与同一进程存活。下一步复用模型标量/名称等域的适用证据；真实F0、installed/activated inventory及总表未签核项仍开放。

## 上一批关闭：Track 创建与挂接

当前生产RPC→公开C的Track创建/Project挂接、Unicode名称、C及官方读回、undo/redo/undo、完整model/history0/0恢复通过；输入类型拒绝在C工厂前生效。`object-creation-v1/current-product-replay-final-20261019`独立重放，未作新直接worker工厂或单原子ownership追踪。main-ref按`current-main-ref-reuse-20261019`复用旧实际C：相关helpers/常量/固定参数保持，attachment仅owner函数改名且main_ref分支跳过该清理；不把旧其它案例扩称当前全类型/拓扑。

ABI旁注、总表与IDA已同步并保存读回，产品DLL保持。当前reference为本批current-product-live报告，ownership仍TimeAxis部署PID78672；具体恢复状态见SESSION_STATE.md当前接续。下一步处理Note数值/文本和模型标量的有效证据适用性；F0真实数据、真实installed/activated inventory仍阻塞。

## 当前关闭：Note 工厂与集合 CRUD

当前部署产品的实际C Note创建/配置/排序增删、读回、undo/redo/undo、隐式/显式session及attached/index==count拒绝通过；完整样例读取与文件预期相符。`note-collection-setters-v1/current-replay-complete-20261019`独立重算原始输出/RPC，并验收单独的`current-cleanup-20261019`内部reopen后完整模型与history0/0 clean。第一次代表运行留下redo的事实保留；未来representative清理自动重开副本。直接读取别名共用已验owner；构造/集合核心仅静态加间接C，不冒充直接ABI追踪或任意pending/stale/equal-key证明。

当前sv_track/C++ owner与实际SDK archive对象相同，产品DLL保持；IDA注释保存读回、工具/边界检查通过。当前ownership仍TimeAxis部署PID78672，最新reference为本批current-cleanup报告，最新只读状态current-host-after-20261019。详细链见SESSION_STATE.md当前接续。下一步核对Track泛化工厂的创建/挂接；F0真实数据和真实inventory阻塞仍开放。

## 已关闭：Project/editor 七个读取的当前适用性

`root-reuse/reads-v5/report.json`复用原始root-reads-v1实际C GUI/worker结果与官方RPC、样例独立时长预期、NULL/wrong-type拒绝及ASCII/Unicode文件名保留：工程/编辑器/Playback根、当前Track/Ref、fileName、duration七个公开读取已限定通过。时长取42个Ref实际clip/last-note/audio结束，音频转换容差1blick；不把朴素最大note end当工程总时长。

验证器扩展现owner的--historical模式：核对旧冻结源码hash，当前相关函数tokens、回调struct/enum、常量/host签名、FLS owner、公开声明及七条闭包地址/0参目录；重核完整原始函数字节和表。root_read_main后来有cold wiring修复，不能直接复用旧版；本次采用session-foundation-v1后续编译源码与两次GUI环境重建事件，明确区分。未重放旧Frida探针，也未新增实机业务或复制整套源码。历史PID/IDB hash不要求等于当前值；当前宿主由独立只读观察`root-reuse/host-after.json`核实；`root-reuse/current-object/report.json`重编译当前sv_access/sv_cores并与实际SDK archive对象逐字节一致，产品DLL保持。

范围不包括宿主启动、多窗口、已删除model/view的生命周期、任意errored session或discard、选择setter及其它Project增删改。布局旁注/验收总表同步，七个读取无需再跑相同样例。F0真实DOUBLE/VOID与installed/activated inventory仍保持前一批阻塞；下一步进入Project/Track/Note正常CRUD和共用session/history边界的当前适用证据复用。ownership/reference仍TimeAxis部署/cause-live；没有模型修改或新部署，目标active。

## 当前阻塞：计算音高缺少可解析的声库参考

`computed-pitch/cause-live/report.json`只读GUI采集：42个Ref缓存均存在，518个记录+A8=2、+AC=0；同一宿主数据库manager在已核WinAPI锁内读取count=0，前后header一致。完整捕获模型/history、源及副本hash保持，session inactive、remote pending=false，最新进程观察`cause-host-after.json`通过。它证明当前官方descriptor lookup不能解析样例声库；**不是安装数量0、激活失效结论，也不能唯一解释每次历史state2转移。** 真实DOUBLE/VOID数据仍未验收。

静态完整函数字节链：`scheduler-context-static`的ACD7A0要求每个record+A8==1，2进入terminal分支；AD18F0是656B构造器而非refresh接口。`prerequisite-job-static`的B37460以effective descriptor的7 owned Strings调用70AFD0，只有解析到相应backend才可能取得job+264 engine。`prerequisite-run-static`的B359F0在engine缺失且database name非空时置A8=2，其它错误也可置2；`prerequisite-copy-static`的B32BD0复制A8/AC。旧manager完整原始字节及当前loaded bytes核对：AB0C50遍历manager+10/+1C，count0使普通与fallback lookup都无结果。仅静态分析与持锁只读，没有调用计算/构造/descriptor setter或操作授权缓存。

新增诊断复用现inventory reader的header-only模式，跳过条目/registry/文件扫描。helper严格编译、实际采集及现有positive/malformed inventory隔离回归通过。layout只增未被产品使用的A8定义；`cause-product-equivalence.json`证明其余定义保持、当前C++ shared owner与实际SDK archive对象逐字节相同；产品DLL未重建部署。IDA追加注释保存并读回，见`cause-ida-notes.json`／`cause-ida-checkpoint.json`。当前ownership仍`timeaxis-final/deployment/report.json` PID78672／FILETIME134369063356404978，DLL2fed43…ea0b0，继续live前重新核实。

下一步转向公开Project/editor读取与共用session边界的有效证据复用；不重复空manager实验。真实installed/activated inventory和F0数据保留阻塞，目标active。

## 已关闭：TimeAxis 最后标记保护与证据复用

- `timeaxis-final/static`经权威IDA完整函数／表与原始字节核对：tempo核心C07380和meter核心C06DD0允许删空；get*MarkAt的C072D0/C07A10随后返回NULL，官方BODY将其直接交给解引用源指针的BCDE00/BCE160。相关UI菜单禁删原点。空tempo转换另有120BPM回退，不能据此认定mark-at安全；未故意重现删空故障。
- C shared GUI owner在session／history之前保护唯一存在键，返回NOT_READY；删除不存在键仍走官方成功no-op，不补默认标记。公开合同和layout旁注同步。generic Lua bridge仍保留宿主原生行为，不能当作安全删空入口。
- `reads-reuse`核对当前读函数tokens和相关布局，独立重放旧文件／官方／C正常读取及拒绝。`timeaxis-crud-v1/reuse-{live,extension}-20261019`核对冻结构建来源、当前四wrapper／reader及等价目录，复用普通增删、重复键、原点重插与history；不把历史PID当成当前进程，也不要求无关域整文件相同。
- `timeaxis-final/live/report.json`为新部署产品真实C验收：tempo／meter最后键隐式与显式拒绝、session／history保持、单标记absent no-op、正常新增和删除、undo/redo/undo及撤销新增通过。新增值分别为blick2822400000/BPM137.25及measure3/7:8/blick8467200000，与文件独立预期一致。样例重开后捕获内容及clean history0/0恢复，源／副本保持原哈希；没有pending remote。旧正常业务矩阵未重跑。
- SDK `sdk-v2.log`完整构建／native回归及adapter构建通过；首轮`sdk.log`因旧汇总stub仅一标记仍期待删除成功而失败，修正双标记夹具后通过，原件保留。IDA注释保存读回。当前ownership为`timeaxis-final/deployment/report.json`，PID78672／FILETIME134369063356404978，DLL `2fed43cda2f821440e05a361033705161739bc2c4feed6ca2b424602765ea0b0`；最新只读状态见`host-after.json`，旧PID71656已按精确ownership替换。
- 剩余：计算音高真实发声／VOID数据、真实安装／激活inventory及总表其余未签核域。下一步从宿主实际计算／声库状态推进两项相连缺口，不重复空表或已有正常读取矩阵。

## 上一批定案：最后歌声轨删除合同

- 新静态证据`captures/revalidation-20261019/track-final-contract/static`：官方轨道菜单C7C100遍历Project轨道，目标为歌声轨时要求歌声轨总数>1，另有mode gate；Delete Track回调C7A040直接调用原BEF3E0核心，没有补轨分支。完整函数、action表与原始镜像字节相符。该菜单明确不提供最后歌声轨删除；不推断所有UI路径。
- SDK既有`NOT_READY`是对宿主fault边界的保护，不是零歌声轨删除成功。保留原Lua单轨失败／VEH和终止观察的限制，不再制造同一故障。公开合同补充结构性限制，等待不会使该删除变为有效。
- `boundary-reuse-20261019-v5`复用原native实机基线／普通删除／undo-redo和single／mixed无vocal survivor拒绝。当前九个删除相关函数去注释tokens相同，两条固定目录入口／arity语义相同；完整原始文件投影和history重放通过，没有重跑业务。`current-object`确认当前Track对象与已部署来源SDK archive逐字节相同，不为旁注重建部署。
- 复用验证器改为核对当时冻结的实际helper源码，避免维护后的当前源码哈希误拒绝旧证据。原reuse-v1失败、v3中验证器变量名假设错误均保留；v5为最终适用性结果。IDA补注保存读回；当前进程仍归`fx-public/deployment`所有，见本批`host-before.json`，无新模型修改。
- 此项以**宿主限制和已验收保护合同**收口，未修复宿主二进制或提供零轨结果。剩余真实计算音高样本、真实安装／激活inventory和总表待签核域；继续按未完成接口复用有效域证据，补实际缺失功能。

## 上一里程碑：公开 FX v2 写入

- `sv_mixer_set_fx_params_v2` 已通过官方 arity1闭包和现有GUI／C++事务owner实现，与完整getter共用公开结构；内部转换eq／dryWet／filter1..3对象及整数reverb.type。固定输入树移至私有backend并由诊断复用，Identifier intern／release复用原有owner。旧结构缺少滤波器、带有宿主无对应字段，不能无损映射；保留旧ABI和mock兼容，完整live操作使用v2。
- C合同拒绝非法范围、NaN／Inf，精确接受getter的float32端点投影以支持回写；不接受端点外相邻double。共享setter完成pending/type校验、undo和隐式finish，显式session保留。mock未建模完整schema，valid输入仍明确UNSUPPORTED，不作为live证明。生成目录增加setFxParams，但flat bridge／legacy不具备嵌套输入合同，拒绝进入该闭包。
- `captures/revalidation-20261019/fx-public/live/report.json` 已完成实际导出C worker的完整字段修改、stored端点、equal getter回写、官方／C读回、undo/redo/undo、session所有权及range／端点邻值／NaN／NULL／错类型拒绝。内部重开恢复完整捕获模型、history0/0 clean，源／副本字节保持。此前诊断矩阵的借用树／native准备提交机制证据直接复用。
- SDK全量构建／mock／native回归 `sdk-v3.log`、adapter `adapter-v2.log`通过；新增C输入树／部分key失败释放／端点拒绝测试、实际legacy拒绝回归通过。`sdk.log`为错误工作目录在编译前失败，`sdk-v2.log`为intern仍static时的编译失败，均保留；产品修正后部署，无宿主故障。
- 当前宿主来自`fx-public/deployment/report.json`：自有PID71656／FILETIME134369048436366803，部署DLL SHA256 `ae98d982cb7ec5ec1eca65ca0ff3776ad008feba88d79c8bceb440cba3ae8bf6`。最终身份／模块／session和源副本哈希见`host-after.json`；先前PID51732已被替换。IDA补注保存读回，layout旁注同步。
- 剩余：唯一轨道删除、计算音高真实发声／VOID样本、真实安装／激活inventory，以及总表中未签核项。声库旧证据是空注册表与物理文件存在，不能推断有效安装或激活；本轮不重复空表调查。下一步处理唯一轨删除的失败路径。

## 当前关闭与剩余：产品删除验收、计算音高接入

- `automation-remove/deployment` 已将修正产品部署到自有测试宿主；`product-live/report.json` 完成真实导出 C 索引删除、undo／redo／undo，bridge 和 legacy 双参数半开区间删除、0／3 参拒绝。接收者释放、通知完成、样例副本重开后完整模型及 clean history 恢复通过。旧克隆矩阵直接复用，没有重跑。
- `sv_acoustics_sample_f0` 已通过官方 `SV.getComputedPitchForGroup` 入口实现；四参为组引用、int64工程起点、int64步长、int32数量。IDA 完整函数、表及100.0常量字节核对确认半音单位和工程坐标。C层共享 native owned-array 解码／释放，保护输出，在容量内返回闭区间采样；空数组映射NOT_READY，不合成note pitch或虚构数据。mock保留明确的合成波形并同步输入／容量合同。
- `computed-pitch/sdk-v2.log` 与 `adapter-v2.log` 为通过的最终构建，含完整native回归及新增C采样边界测试；初版core整数算术触发词法守卫误报，失败`sdk.log`保留，已调整表达式且没有放宽守卫。`computed-pitch/deployment` 部署到自有 PID51732／FILETIME134369038407350656。
- `computed-pitch/live-v3/report.json`：真实C NOT_READY、零容量、逆序、零步长、NULL／错类型引用、失败输出保持及完整模型/history保持通过。**该组官方也返回空数组，因此真实发声DOUBLE／无声VOID的C映射尚未实机通过。** 不能由空数组判定声库缺失或仅为后台计算未完成；下一步查宿主计算状态／有效声库来源，取得可用参考后仅补这个缺口。
- 保留的诊断失败：`live` 因误并入克隆门禁超过驱动64范围限制而在GUI前拒绝；`live-v2` 的新f0动作漏接诊断allowlist，原生run terminal20、unload1已终态，未调用C采样，不是宿主崩溃。修正helper与控制器后 `live-v3` 通过，未更改产品实现或重试不明远程操作。
- 最新宿主／模块／样例哈希与通知后状态见 `computed-pitch/host-after.json`；接续以此新ownership链为准。IDA 注释追加、保存和读回已完成。唯一轨删除、FX公开合同、真实installed／activated inventory及其余总表项保持未完成。

## 上一里程碑：Automation.remove 参数范围与代表性克隆 CRUD

- 当前总表由 `tools/generate_sdk_acceptance.py` 提取全部维护中的公开 C 头文件、layout 和实际消费者；`--check` 检查范围漂移。主 SDK 129 个声明与其它公开头文件的接口分别保留来源，不和私有 ABI／闭包数量相加。
- IDA MCP 权威 IDB 重新核对 `0x140BB7470..0x140BB770F` 完整 BODY、`0x140B8B8E0` slot2 和 `0x141599058` 表，全部与原始镜像字节一致。实际 signed argc guard 接受 1～2 参；注册提取器识别该双分支，并由生成器显式替换旧 arity 1。当前 C 表及三份生成输入保持一致。
- 修正共享 scalar owner 的固定 exact 门禁，使公开 C 单点删除仍能通过已验证的 1～2 参目录。实际 bridge／legacy 离线入口覆盖 1／2 参准入和 0／3 参拒绝；未知目录仍不能授权固定 C 调用。
- 先重新确认自有 PID 64984、creation FILETIME 134368819959163195、旧部署 DLL 与样例源／副本哈希，再以完整文件投影和 clean history 核对旧失败后的基线。`first-live-v2` 验收空源，`representative-live-v1` 验收非空源；两代 owned clone 的新增／覆盖／单键删除／半开区间／空与逆序区间／清空通过。源与 sibling 每阶段保持隔离，结果逆序释放，工程模型／history 完整保持；detached 写入没有工程 undo，不虚构 undo。
- 独立复算为 `first-replay-v1`、`representative-replay-v1`。上述四目录位于 `captures/revalidation-20261018/automation-clone-crud-v1/`，旧 `first-live-v1` 失败原样保留。静态新提取和门禁结果位于 `captures/revalidation-20261019/automation-remove/`。没有重复跑原有全部曲线矩阵。
- layout 旁注和 IDA 函数注释已同步，IDB 保存成功并读回。完整 native 离线回归、SDK 和 adapter 构建通过，adapter 原始日志在 `automation-remove/adapter.log`。**当前实机 clone 证据来自链接新目录的诊断 DLL，尚不能声称宿主已加载新产品目录。**
- `host-after.json`：同一自有 PID／FILETIME，session inactive、commits 220（会话计数，不是模型 history），无残留 probe，10 秒存活；源与副本 SHA256 仍为 `577adfb…56098`。当前模型／history 恢复以本轮新 native 报告为依据。

本节为 `3a4801d` 采集时点；后续产品部署与计算音高当前结论以上一节为准。

## 保留的旧失败：Automation 克隆增删改

以下为恢复前的暂停记录；当前通过范围、进程身份及恢复证明以上一节的新证据为准。

目录：`captures/revalidation-20261018/automation-clone-crud-v1/`。以下工作**未完成，诊断源码已单独保存于 `69301fd`**，不能并入已经通过的 clone 读取里程碑。

- `static-v2` 和 `static-replay-v3`：16 个完整函数及相关表重新提取，84 项静态检查通过，61 段合并后的不可变加载门禁。
- `helper-v1`：诊断 DLL 构建通过。`first-live-v1` 有 baseline 和首例两个原生步骤，均 run 终态 0、卸载终态 1，没有待完成的远程操作。
- 首例仅执行 6 次调用和 7 个阶段；`snapshotValid=false`，控制器状态为 `incomplete/restored=false`，失败为 `AssertionError('curve-0 GUI')`。这条断言没有证明 GUI 线程错误：记录中的 GUI 为 10580，实际失败来自快照内部返回错误。
- 根因：诊断层按生成目录检查参数个数；目录将 `Automation.remove` 声明为固定 1 参，BODY 静态证据接受 1～2 参。进入第一个双参数调用前返回 UNSUPPORTED（clone status -6），随后外层报告 status -5。两个 owned clone 的 cleanup 均返回 0。
- 未执行后续完整矩阵，没有生成通过的独立 CRUD 重放报告，也没有完整的首例最终源状态证明。下一次调用前必须先只读核对原工程和 history，不能把旧成功报告当作失败后的恢复证明。
- 本组诊断包括 `adapter/tests/probe_automation_clone.h`、`tools/build_automation_probe.py`、`probe_automation_clone_crud.h` 和相关提取／复算／控制器工具，已单独提交。现有失败证据保持原状态；此次只重新编译，没有重跑实机矩阵。

最后一次完整成功的实机参考为 `automation-clone-v1/transient-live-v1/report.json`。其 ownership 来自 `factory-arity-v1/deployment-v1/report.json`，当时 PID 64984、creation FILETIME 134368819959163195。**这些是历史身份，当前没有重新确认进程、工程、session 或模块状态。** 源／副本记录哈希为 `577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。

## 仓库整理结果

- 最近连续 25 条英文裸标题已恢复为 `type(scope): 中文标题`，补充正文并保留里程碑划分。
- `git filter-repo` 核对 134 个历史提交，从各分支移除 2,908 个可重建／暂存用途文件。captures 在整理提交时从 6,673 个降为 3,766 个，检出内容约减少 105 MiB。
- 2,618 份源码／工具副本可从 589 个维护源码 Git blob 恢复，全部原字节哈希已核对；不能重建的候选快照继续保留。恢复方法见 [证据存储说明](CAPTURE_STORAGE.md)。
- 上一次 Git 对象回收及重新打包后约 7.9 MiB。原始实机证据、失败记录及 2,908 个移出历史的本地文件保持；该数字不包含本次后续提交。
- 过滤前完整历史备份：`E:\Github\SV2-history-backup-20261019-131257\before-filter.bundle`。旧／新提交映射位于 `.git/filter-repo/commit-map`；旧报告中的 commit ID 保留历史语境。
- 本次工作树整理解除其余 3,762 个 captures 产物的跟踪，逐文件核对本地字节未变；当前仅跟踪三份目录生成输入和恢复索引。此前 251 份换行差异随产物退出跟踪，不再作为源码变更显示，没有通过改写原始证据消除差异。
- 整理前 291 个已跟踪变更、246 个未跟踪文件均已盘点，并在仓库外逐字节备份：`E:\Github\SV2-worktree-backup-20261019-133412\uncommitted.zip`。历史原文与归档清单保留本地；两份未经核验的操作指引增量保存在备份内，活动文件恢复原提交版本，技术断言仍待复核。
- 维护工具、原生辅助测试与 MCP 配置归入 `f761704`；旧测试合同及废弃夹具整理归入 `714f7f1`；未完成克隆实验单独归入 `69301fd`。目录存储规则见 [CAPTURE_STORAGE.md](CAPTURE_STORAGE.md)。
- 本次完整离线 native 回归、公共层边界守卫及其自测、11 项部署恢复保护测试通过；FX 固定输入树自测与诊断构建、克隆诊断构建、声库快照的合成数据序列化测试通过。42 份归档原文及首选示例工程哈希未变。离线成功不改变上述实机缺口和暂停状态。

## 待办顺序与完成条件

下面是已明确的队列，**不是全部 ABI 的剩余项数**。完整提取范围与逐项状态以 SDK_ACCEPTANCE.md 为准。

| 优先级 | 待办 | 完成条件 |
| --- | --- | --- |
| 已交付 | 总表与当前产品消费者结论 | 141个维护中公开C声明（含mock专用）及产品实际消费私有ABI已有限定结论；未用／诊断／生成目录待核项保留，不自动升级 |
| 已闭环 | Automation 目录修正、代表性 clone CRUD及产品删除 | 新部署产品的C单点删除/history、bridge／legacy双参范围与拒绝通过；复用既有clone矩阵 |
| 已闭环 | 最后歌声轨删除合同 | 普通删除/history及无survivor拒绝有效证据已复用；官方菜单与Lua失败确定宿主限制，SDK NOT_READY保护不等于零歌声轨成功 |
| 已闭环 | 公开 FX v2 写入合同 | 完整公开C读写、端点/equal回写、拒绝、通知、undo／redo 和恢复通过；legacy ABI保留但无法无损映射 |
| 已闭环 | TimeAxis 最后标记保护 | 读取及正常CRUD旧证据已复用；新产品拒绝、absent no-op、普通删除/history和恢复通过 |
| 已闭环 | 计算音高真实数据 | Mai2下17发声／3 VOID真实C与官方值、坐标/count一致；绑定history、完整恢复及独立复算通过，旧拒绝证据保留 |
| 已闭环 | 真实注册本地声库清单 | 三个实际C/RPC结果与独立元数据及用户可用确认一致；catalogue-only排除，未就绪/无效版本拒绝，不把license_type当激活标志或提供fresh license validation |
| 已交付 | 相关 skills 与历史入口 | voice管理、生命周期、native parity及RE相关已证结论与源码／证据对应；历史记录保留采集范围，以当前入口为准 |
| 已交付 | 当前构建与最终实机验收 | installed-singers/build-v1完整SDK/adapter/native回归，最终真实C/RPC及readonly postflight通过；未改域按冻结源码／原DLL及独立复算复用，不扩称所有宿主状态 |

每个实现里程碑仍按“修复—限定验收—ABI 旁注—IDA 保存读回—更新总表—提交”交付。追加场景应由具体合同分支或观察到的矛盾驱动，不再用不断增加检查次数代替总目标推进。

当前交付限制：仅宿主2.2.1/build131585固定映像；不能删除最后歌声轨／最后tempo或meter，旧FX合同使用完整v2替代，pitchMode本版无官方setter。本地枚举不执行新的授权验证，mock不证明实机；诊断和未用目录项保持未签核。捕获产物留本地，维护源码、测试、合同与适用证据入口随本轮提交。
