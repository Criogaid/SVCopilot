# C ABI 独立复核：先读

## 2026-10-21 ProductRegistry的两个输入头

`registry-headers/static-v1/checkpoint.json`复用并核完整AFBE10／732E80／703B10原PE和当前IDA单chunk，分别确定合并products+A8／catalogue+B8、16B Array的data0／capacity8／countC与mutable全局根。registry表旧144B记录跨相邻RTTI，只核前16B作为已有tag来源，不称完整vtable；不调用任何新函数ABI，不改IDB。新GUI诊断先于manager分支，直接读取global和tag，两个头先读后即时复读，根／tag再核；不解引用数组data，不使用manager锁冒充registry保护。

`registry-headers/{live-v1,replay-v2}`当前39716两次GUI快照的两个完整头都全零，只证明该时点合并无输入，不归因账户／购买／授权。严格helper、完整原／loaded代码及raw解码独立复算通过，捕获模型／markers／current／inactive、RPC commits和文件保持、driver终态卸载、同owner终检通过。非extended没有native history字段；`replay-v1`误取该字段失败保留，修验证器后仅离线v2通过，无宿主重跑。当前SDK／adapter源和四产物保持，三guard完整头／C与C++预处理共用证明直接复用。ready-installed producer及三库正向仍未验，停止重复状态观测，进入现有交付证据最终审计。

## 2026-10-21 清空回调的独立数组与实际事件

`clear-callback/static-v1`复用共用注册／env／AsyncUpdater完整函数及Arrangement清空路径，只补完整16B清空event表和最小RTTI。BFDA40构造vtable14159D488事件，其COL／type与BD5E50目标cast一致，分类设置pending.flags[5]；BD5920转调flag1数组的BD54E0，构造单String参数groups。root独核原PE／当前IDA完整函数边界、表与RTTI，原函数和生命周期证据保持；无新IDB改动或保存，未把新数据表当新调用ABI。

`clear-callback/{live-v1,replay-v1}`普通bridge同env注册clear和selection witness；实际选择样例首extra后，witness收到group,true并ack，再读clear为空，排除仅因事件尚未处理产生的空队列。官方干净clearGroups返回false而选集清空，clear实际交付argc1/groups并ack一次。真实GUI表前后证明两种登记及C end移除，原空选集／MainEditor当前上下文、完整捕获模型／TimeAxis／history0/0/clean和文件保持，所有owner释放。沿用既有helper／header／产品，无编译、部署、重启、重开或模型undo；共用finish／fresh寿命不重复，未外推TrackInner、pending或空选集重复clear。

本轮同时按sv_sdk.h公开头、实际dwmapi.def／构建与产品消费者复核交付范围。未发现新的常态空实现方法族；legacy FX由v2替代，pitch_auto_mode无官方setter，已有Mai2的实际C／官方计算F0证据可复用。主要交付阻塞仍是ready-installed descriptor正向与无donor三库绑定／计算；当前manager空只证明共享准入尚未满足。离线render保持private未实现实验状态，不作为既有公开C缺项；其它未签核项继续保留原状态。下一最小读观测为当前registry的两个数组头，不调用发布／账户／缓存链。

## 2026-10-21 持久选择回调与环境解除

`selection-callback/static-v1`闭合BD6CB0的注册、manager按selection键保存的两种函数数组、异步分类／派发和环境析构解除链。每条登记为owned函数Var加borrowed env，重复注册追加，function之外拒绝且无取消token。finish仅设env暂停位，slot10求值会清该位；Lua析构先关闭state、使保留LuaValue wrapper失效，base析构再由BD6710按env删除登记和空entry。root独核完整原字节、当前IDA单chunk与PE runtime overlap，mutable singleton不作immutable gate，RTTI独立作数据核对；注释保存读回。旧Arrangement选择／导航和getter机制按同产品证据复用。

`selection-callback/{live-v1,replay-v2}`由普通bridge注册collector，实际选择track0/ref1，原生触发`argc2/group/true`；GUI同步读取全部当前注册集合，finish保留同一函数／env登记，且finish至end没有Lua求值。实际C end返回后即时env为NULL，当前集合中旧env登记全部消失；新collector再次触发，最后end及全部owner释放通过。外来登记按集合保留，不解引用旧env／函数；外层C模型getter可重建环境，不能用其后非NULL否定即时end结果。原空选集／MainEditor上下文、完整捕获模型／TimeAxis／history0/0/clean与文件保持，无undo或工程重开。新增guard及helper仅作诊断，三guard剔除后产品完整头、正常C／C++预处理、四产物和其它产品源不变；未重编／部署产品或重启。

`bridge.free`不是native解除，finish也不是；当前没有end RPC，完整解除使用公开C `sv_session_end`或已验证重载。只签核Arrangement实际接收者，不扩称clear callback、TrackInner、重复注册实测、任意回调返回或并发。离线replay-v1保留CLI目录参数错误，v2仅纠正参数后通过，没有宿主重跑。

## 2026-10-21 Arrangement片段选集与当前库存空表准入

`arrangement-selection/static-v1`核ArrangementView+F8的选集与MainEditor内另一对象分离，GroupSelectable管理借用Ref的数组及成员hash，正常增删／清空只改选集并通知。clear／unselect的BOOL是所选Ref pending提交结果，干净false仍会改变成员；hasUnfinishedEdits只扫描当前选集，故新增选择后也须核。歌声main在core前拒绝。33个完整函数、12个QWORD表及两个非调用COL记录原字节与当前IDA边界独核；45段loaded门禁相符，注释保存读回。冻结manifest的fixture.official_ref_index=1错标由root-review明确否定：完整BA8F30导航及BAF020 Ref index证明Lua1 main／2首extra，业务以独立文件UUID和实际父／索引为oracle。

`arrangement-selection/{live-v2,replay-v1}`普通bridge实际跨两轨选extra Ref、取消一个、清空并恢复原空选集，官方数组每项仅含__handle__，qualified Ref导航核文件身份和逐个owner释放。main Ref拒绝后原成员及正常getter保持，当前Track0／Group Ref1、完整捕获模型／TimeAxis／current／history0/0/clean及文件保持，无undo或重开。v1误要求嵌套__type__而在两项实际选择后失败；UI／模型恢复但两owner漏登记，已按raw call82在failure-cleanup-v1显式释放。只修测试后v2全部本轮owner／session清理和独立raw复算通过；产品／helper／进程保持。未覆盖非空原选集恢复、pending提交、所有listener、持久回调或像素刷新。

`installed-database-readiness/{current-v1,header-v1,header-replay-v1}`新核当前owner，而非复用旧PID的未就绪状态：单次RPC-5，GUI持锁manager头count0且16B全零。sv_voice.c的header.count<=0在分配／版本选择／AAB6F0 producer前保留初始NOT_READY并解锁；该产品源与冻结构建SHA相同。header-v1原始C读数及terminal卸载成功，后续currentTrack字段误名导致工具KeyError；未改原失败，离线按actual current复算模型／TimeAxis／history与文件通过，终态同owner／inactive／无probe。此项关闭拒绝的当前直接分支，不解释上游发布、账户或物理安装，也不补签descriptor正向；停止重复查询，三库正向仍开放。

## 2026-10-21 非空Curve点树复制与跨重建赋值

`curve-clone/static-v1`复用已验公共Control挂接／wrapper释放和普通setPoints路径，补全BEC2F0内容赋值。public clone分配112B Curve和独立48B sentinel，769070／7698B0逐节点分配并复制key／float值；slot11 snapshot／redo同样独立复制。slot4赋值经76A290清目的树后深复制，保留当前ID／parent；任意metadata递归独立不在结论内。44完整函数／8表原字节及当前IDA单chunk分别独核，PE runtime overlap另记；含十个reader body／closure共62段loaded相符，IDA注释保存读回。

`curve-clone/{live-v1,replay-v1}`实际将样例208点Curve复制到另一空库组，释放最初owner后重新取得，只将副本替换为原索引0／5／207的三个点。原始树／owned官方getter与文件float32预期一致，源及全部原Control地址／数据保持；普通bridge只读三点，预算未扩大。添加／改点两笔C history完成undo／undo／redo／redo／undo／undo，每次前释放副本和临时reader owners，重建后fresh读回。完整原生重开恢复模型／TimeAxis／current／history0/0/clean、文件及所有owner／session，独立raw复算与同owner终态通过；同产品同helper同进程，无构建或重启。ID新生仅静态，未添加ID或tree-node reader，不扩称多Ref、任意metadata或声学输出，也未新增公开Curve C接口。

## 2026-10-21 Point复制及跨重建的Control内容动作

`point-clone/static-v1`核BB6B80→BEC6B0复制96B Point，保留position／pitch／temporary及类型化metadata内容，新建Control ID、清parent／pending；不据此保证任意metadata递归deepcopy。add BODY保留attached拒绝，成功将core索引加env base1并返回INT32，不能把它误记为VOID。add redo经slot11重新复制snapshot，重新产生ID；pitch动作按Group valuepath和Control index取得当前对象，再以slot4复制内容而不覆盖当前ID／parent。46个完整新／复用函数及8表原字节、当前IDA单chunk与PE runtime overlap分别独核；再含十个Point／Curve reader函数共64段loaded相符，IDA注释保存读回。ID行为仅静态，没有新增原始字段或reader。

`point-clone/{live-v1,replay-v1}`普通bridge实际复制样例既有Point到另一空库组，释放最初owner后重取并单独将副本pitch增加1.0，结果可由float32精确表示。源及全部原Control object／数据保持，副本初始存储独立；attached原Point再add拒绝保持。添加与修改两笔C history逐级undo／redo／undo，实际RPC cursor核副本／临时reader owners在每次history前已释放，随后fresh读回；不要求redo地址数值新生。文件、所有Control raw读数和唯一208点Curve的完整owned官方getter相符，完整原生重开恢复模型／TimeAxis／current／history0/0/clean、文件及所有owner／session通过。为当前header严格构建最小诊断helper，避免旧Retake helper冻结header与当前SHA不符的适用性误述；产品四产物、实现和宿主保持。没有新增公开Point clone C接口，不将单Ref样例扩大为多alias或Curve点树复制证明。

## 2026-10-21 空Ref首次target绑定与附着

`ref-target/static-v1`复用完整factory／默认Ref／声学构造、setTarget、binding、排序和add历史链，仅补完整临时path容器释放函数。BAD750在现target非NULL时先拒绝再解包参数；首次只做NoteGroup RTTI及C11830绑定，没有prepare／commit／history。默认raw[0,-1]、offset／pitch0、local descriptor六空String／version-2及voice六NaN／choir1／inheritedtrue／空preset／spacing0.7由原构造独立核定。负raw end经目标组最后Note.end求有效end22579200000，begin仍0，不取首Note onset；按Track0原键唯一插入首extra，C1／Lua2。附着准入验证目标组属于同Project。50个完整函数及8表原字节、当前IDA单chunk与PE runtime overlap分别独核；含四库getter共62段loaded相符，IDA注释保存读回。

`ref-target/{live-v1,replay-v2}`通过generic factory Unknown owner的qualified首次setTarget、初始Group wrapper释放、detached native快照后同token读回、实际挂接和初始Ref owner释放后重取。独立文件及构造预期核23Note共享、42／43对raw bounds、local／effective database、local voice和原28库全部Note模型；向另一真实库组再次绑定原生拒绝且原binding／全状态保持。仅挂接记录一笔undo，实际C undo／redo／undo及fresh重取、完整原生重开恢复通过。replay-v1误要求存在显式session.finish；实际g_sessionActive始终false，env指针可保留，不能由inactive推断环境销毁。修验证器后仅离线v2复算，同一实机证据通过；没有新增环境teardown寿命保证、公开C绑定接口或产品／helper构建。

## 2026-10-21 Track复制与跨重建的Mixer动作

`track-clone/static-v1`补齐Track复制构造及Track子对象路径，复用适用的clone／add／copy／history证据。C12250先C12050再C08820；新main组UUID由构造生成，mainRef保留指向新组，extra Ref复制后按当前Project库UUID重新绑定。C08820保留源dispOrder，BEFBD0默认物理追加仍推移其它displayOrder；官方getter返回raw序号加env base1。pan动作通过Project轨索引和Track(type3,index0)路径取得当前embedded Mixer，不持有旧Mixer raw，且不依赖main组UUID。48个完整新／复用函数与8表原字节独核，root另核当前IDA单chunk及PE runtime overlap；关键路径及库getter共60段loaded字节相符。两处IDA注释保存并读回。

`track-clone/{live-v1,replay-v1}`实际复制样例track6的空main组与10个extra Ref、默认尾append、释放初始owner后重新取得并修改副本pan0→0.375。全部捕获Mixer／FX、local／effective database、voice及42／53对raw bounds按独立文件预期复算，28库组和全部原Note地址保持。原attached Track再次add在写入前原生拒绝；两笔C history逐级撤销重做，每次前由实际RPC cursor核副本及观察wrapper已释放。redo添加的main UUID再次新生，由官方getTarget/getUUID与C独立对应；redo pan命中当前副本。显示顺序推移／恢复及官方/C current一致通过，不把移除后的current固定为0。原生重开、最终官方读取和finish后完整模型／TimeAxis／current／history0/0/clean、文件及owner／session恢复通过。同产品、同helper、同进程；仅维护诊断Python及验收记录，未新增公开Track clone C接口，不扩称非空main Notes或任意metadata递归复制。

## 2026-10-20 引用跨Track复制与重建后的偏移动作

`ref-clone/static-v1`核`NoteGroupReference.clone`入口、536B复制构造、target绑定、排序和add／offset动作。新Ref UUID与detached parent初始化后复制local字段、target UUID与Group指针；它共享Group，不复制Note。add按begin／duration排序，本次源区间严格处于目的轨道两既有键之间；重复添加attached Ref在消费、setParent及history之前拒绝。add redo重建Ref、从当前Project按target UUID重新绑定库组并恢复原插入位置；offset redo按保存Track路径和Ref索引重新取得当前对象。`root-review.json`另独核完整原字节、当前IDA单chunk与PE runtime overlap；`root-uuid-string-assign.json`核F42AE0为保留源String的赋值而非swap／move，支持saved Ref UUID恢复的静态结论。IDA注释保存读回。

`ref-clone/{live-v1,replay-v1}`通过普通bridge跨轨道复制、sorted add、owner释放后重取及副本pitchOffset0→1；源引用和共享9Note、全部库对象及原Note地址保持。独立预期由原文件在内存插入source Ref构造，local descriptor与voice按持久化值核，effective database按目标Track继承Natalie 2且保留spanish/xsampa；没有改写磁盘fixture或借用新Ref读数构造预期。原生拒绝、两笔C history和fresh读取通过，实际RPC cursor证明每次history前已释放所有副本／getTarget wrappers。42／43对raw bounds、全部捕获模型、TimeAxis、current及最终history0/0/clean和文件恢复经独立复算与postflight通过。只重编组合诊断helper，产品、layout及宿主进程保持；不新增公开Ref clone C接口，不扩称主／instrumental引用、等键、任意metadata或失效路径安全。

## 2026-10-20 非空Group复制及库重建后的Note历史

`group-clone/{static-v1,history-link-static-v1}`核完整复制、正常释放及动作路径。Group copy constructor生成新Group UUID，Note另行分配但保留原Note UUID；Automation复制base tree、Control复制其可变存储，metadata map独立不等于任意payload递归独立。库add动作保存副本UUID，redo重新copyconstruct后恢复该UUID。Note动作保存index/type路径和root ID，每次重新解析当前Group／Note；同尾部库索引重新插入后能够命中新实例，不能据此推断失效索引安全。完整原字节、当前IDA单chunk及PE runtime overlap分别独立核对，注释保存读回。

`group-clone/{live-v1,replay-v1}`实际普通bridge复制样例23Note组、默认尾append、释放初始owner后重新取得并修改副本首Note pitch59→60。新增GUI诊断使用已有官方count／getNoteGroup closures保留owned result，再通过真实C getter读取Group／Note，未增加容器偏移、产品地址或公开clone C接口。独立文件核全部28原库组的名称、七Note字段及次序；实机核原对象地址稳定、副本存储独立、已附着原组add拒绝和两笔真实C history。每次history前释放副本wrapper、随后重取；redo添加／redo音高及最终恢复通过。严格helper、37段关键loaded门禁、完整raw复算及原生重开后的捕获模型／TimeAxis／current／history0/0/clean、所有owner／session与文件保持通过。同产品同进程，无部署或重启；实机不扩称attributes、Automation／Control／metadata全部复制语义或任意历史拓扑。

## 2026-10-20 Ref裁剪区间实际写入及raw范围观测

`ref-time-range/{live-v1,replay-v1}`验收普通bridge的Ref.setTimeRange／getOnset／getDuration／getEnd。输入是onset、duration，写原始begin和onset+duration；样例非零offset的extra Ref两界实际收窄，所有Note、offset及其它完整捕获字段保持。另一onset配duration0在写入前拒绝，后续getter正常且history保持；Track的独立Ref事务一笔undo／redo／undo通过，四次重新取得Ref读回。42对raw bounds与独立文件核对，负end默认值以原始值保留；原生重开后完整模型、TimeAxis、current、history0/0/clean、文件与同owner终态通过。

新增的两字段定义及GUI raw reader仅在独立诊断guard启用。剔除两诊断块及正常C／C++预处理与冻结产品头相同；实际helper严格构建、原／loaded16整函数、独立复算通过。验收后仅补旁注，启用Ref guard的C／C++预处理亦与实际冻结helper相同；产品未重编或重启。不外推negative end作为setter输入、overflow／coercion、pending、detached或任意裸指针寿命，也未新增公开裁剪C接口。

## 2026-10-20 Note复合时间写入及离线任务收尾限制

`note-time-range/{live-v1,replay-v1}`验收普通bridge的`Note.setTimeRange`与`Note.getEnd`：原样例既有Note的两个INT64同时写入，实际C读回及同UUID全部引用匹配独立文件预期；另一onset配duration0在prepare／写入前原生拒绝，完整模型/history保持。合法修改仅一笔事务，实际C undo／redo／undo与四次重新取得的Note三个时间getter均通过。全部owner释放、通知及原生重开恢复完整模型、TimeAxis、current、history0/0/clean、文件和同进程终态通过。没有新增公开C复合时间接口，不外推overflow、coercion、pending／detached／stale或Ref裁剪业务。

`audio-acquisition/static-v3`及独立`root-review.json`核离线task与实时stream各自owner、调度callback、writer／source释放、event及取消／注销。取消仅nominal200ms timed wait；unregister等callback锁，没有有限超时，内层pull的readiness亦不检查取消／deadline。event发出后仍有借用task的GUI消息；EC3F30返回的写入失败未被renderer检查。直接离线start尚缺有界收尾、消息寿命及独立文件结果，不进行未知合同的实机调用。完整原字节已核，PE runtime的无entry叶函数与单字节padding差异保留，6条IDA注释保存读回；没有新增音频导出结论。

## 2026-10-20 批量插入／声库列表session收尾及新增轨道准入

证据根[`captures/revalidation-20261020/rpc-session-cleanup/`](../captures/revalidation-20261020/rpc-session-cleanup/)。batch与共享singers回调在首次root／count读取前捕获session归属，零结果和失败均收尾自有session，已有caller保持；batch的refreshed仅在本次自有finish成功时为true。singers保留查询首错与cleanupCode，复用完整ID／响应容量检查；installed不回退到工程绑定或主动激活session。add-track的直接name／singer重复（含转义同名键）在操作前拒绝，未知扩展兼容。写后响应失败不撤销宿主模型。

`build-v2`完整SDK／adapter均exit0；`live-v2`为`passed_rpc_session_cleanup`、restored=true、pending_remote_completion=false，独立`replay-v1`为`passed_rpc_session_cleanup_raw_evidence_replay`。九项真实导出C边界核batch冷／caller导航拒绝、工程列表冷／caller与容量／长id响应、add-track重复拒绝无操作。冷session实际插入两个音符，C和官方getter及undo／redo／undo吻合。Unicode新轨add／redo选择index11；undo选择的合法survivor由官方getCurrentTrack／getIndexInParent核对，redo新主组UUID按合法格式与官方读回核定。其余完整采集模型／TimeAxis保持，最终current、history0/0/clean及源／副本字节恢复。

保留`build-v1`测试请求遗漏jsonrpc的失败与`live-v1`工具误要求add-track后current不变的失败；live-v1完整恢复、无pending，修工具后同DLL完成v2，只有一次部署。`compiled-sources-current.json`核171份SDK／adapter源及四项产物精确匹配build-v2。owner为`deployment-v1/report.json`：PID30584／FILETIME134369820022914219，start2026-10-20T15:00:02.2914210Z，DLL SHA256 `66888428ec4d0d9de6dc595e3cf581c97a2364b935218c2e5c72ec795124c8ed`。`host-after.json`为read_only_transport_passed，inactive／commits37、同owner／DLL／两份fixture哈希且无probe；源／副本SHA均`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。

限定：installed共享wire本批仅隔离覆盖，不构成新live库存／就绪验证，不推定新host三库ready；列表malloc失败仅静态核查，没有实机故障注入。未证明音频、任意对象生命周期；阶段3–7仍开放。下方历史未完成项按原时点保留，本批仅关闭上述限定范围。

## 2026-10-20 scalar／轨名边界与现有bridge库组引用

证据根[`captures/revalidation-20261020/scalar-boundaries/`](../captures/revalidation-20261020/scalar-boundaries/)。共享scalar／voice读取及live轨名入口在根getter之前记录session归属，所有早退收尾本次隐式session，保留已有caller；直接已知字段重复（含转义同名）拒绝，未知字段维持兼容。写入前检查完整成功信封容量，轨名保留255 UTF-8字节合同，借用文本在GUI回调内复制。可见SDK和cleanup错误保留各入口的typed字段；小容量／长id无法完整回复时，公共C入口返回-1并清空out。沿用既有C setter与history，不增加运行时地址、公开C接口或raw模型写入。

`build-v1`完整SDK／adapter与离线回归通过。`live-v1`的15项实际导出C边界核冷导航失败、已知重复字段、容量／长id、caller保留及旧main-ref的attached拒绝；五笔真实写入为隐式Ref pitch／轨名、caller Ref pitch／轨名和lyrics，实际C／官方getter、通知收尾及历史恢复通过。`sv_track_add_main_ref`从Project取得的Track始终attached，其主引用已在embedded索引0；底层detached-only C合同和真实INVALID_ARG保持，不能将该兼容RPC记为正常新增成功。

正常库组挂接通过现有`getProject`、`Project.getTrack/getNoteGroup`、`create("NoteGroupReference",groupHandle)`和`Track.addGroupReference`完成，无新API。实际Lua返回索引转换为零基后核对插入位置、donor UUID、独立文件notes、默认offset、继承数据库及全部原有模型；临时token在undo前全部释放，随后undo／redo／undo核对完整采集模型、TimeAxis及历史。最终原生重开字节一致副本，模型、current、history0/0/clean恢复，源／副本SHA均`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。

`live-v1`为`passed_scalar_name_boundaries`、restored=true、pending_remote_completion=false；`replay-v1`为`passed_scalar_boundaries_raw_evidence_replay`，均首轮通过，无工具假设修正或失败重跑。`compiled-sources-current.json`核171份SDK／adapter源及4项产物与冻结构建精确一致。owner为`deployment-v1/report.json`，PID29952／FILETIME134369799702693814，start2026-10-20T14:26:10.2693810Z，DLL SHA256 `20207d2ea63d1239e8c1f06f86c0659fbc47ebb2166dccdb90948cb4fb31358e`；`host-after.json`只读收尾通过、inactive／commits16、同owner及文件哈希保持。当前接续见SESSION_STATE.md。

限定：本轮shared voice新增边界及mock分支仍是隔离证据，不构成新live声库验证；不推定新host三库就绪，不证明波形／可听输出、任意生命周期或新Ref的多引用编辑传播。batch-notes／singers冷session收尾、`sv_add_track`重复准入及阶段3–7保持开放。下方旧章节按原时点保留。

## 2026-10-20 产品读取、混音和控制边界

六条读取在一个GUI callback内使用既有public C getter，直接params校验、精确int64与即时借用文本复制；九条控制复用既有选择/播放/history owner，保留实际setter错误、当前选择及读取结果。mixer先取得完整FX v2并校验，wire reverbMix明确为0..1 dryWetRatio且保持enabled/其余字段，再按gain→pan→FX调用原C setter；没有新增undo分组或晚失败原子回滚。三个私有wire header不拥有运行时ABI。

`captures/revalidation-20261020/product-controls/build-v1`完整SDK/adapter和针对性边界通过。`live-v2`与独立`replay-v1`核实际C、独立样例内容和完整原/loaded函数及表：六读取，非零groupTimeOffset，完整编码轨名，真实三混音改值/三记录undo-redo-undo、显式session稀疏pan、seek2.5/非法请求保持、实际PLAYING→STOPPED和归零均通过。最终模型/timeaxis/current及history0/0/clean恢复；源/副本字节不变，owner/inactive/无probe/DLL经postflight确认。166份SDK/adapter源及四产物与实编冻结版本逐字节相同。

`live-v1`失败是读取准备后session本来inactive，测试却无条件要求finish oktrue；尚未写模型，收尾/restoredtrue且无pending。只修测试helper为先查active再finish并核inactive，同DLL完成v2；原失败和两个执行快照均保留。独立verifier按原始请求/实际快照和fixture复算，不采用producer检查数组作oracle；未采集automation，未证明可听输出、设备初始化或波形。history bool false的歧义保留，不伪造更强错误合同。

仍有独立RPC缺口：shared scalar/name的cold-session收尾、重复字段与响应容量，以及main_ref产品入口只取得attached Track而C合同detached-only。它们没有包含在本批成功结论；第3至7批亦保持开放。未新增host地址、布局或调用签名，原C domain证据按当前源码适用性复用。

## 2026-10-20 未发布owner与真实调音/音高RPC

`captures/revalidation-20261020/owner-publication/`关闭完整bridge响应失败的owner缺口：call/root/create/poll共用checkpoint，仅释放本次新增registry引用，并恢复复用句柄原type；不回退代际或撤销宿主操作。callback.create另清Lua collector并按调用前env/session归属收尾，求值错误已销毁环境时不重建环境只为清理。隔离回归覆盖嵌套对象、旧类型、根/普通调用容量、重复失败及原caller保持；`old-offline-v1`保留旧production运行同新增测试的失败输出与相关源码。

实机`live-v1`通过真实导出C在短容量/长id下分别拒绝工厂与collector响应，后续正常创建复用空槽且保留既有Project句柄，Lua断言只剩一个已发布collector。inactive/cold环境即时状态由helper直接观察。tune共享既有masked voice owner，实际C floatBits仅改提供的tension/breathiness，第二别名的显式session/no-op及undo/redo/undo通过；未知目标/单位的vibrato/pitchShift在GUI前整单拒绝。set_voice/bind_database失败归属在lazy root前记录，导航、setter、readback和finish失败专项为隔离范围。

pitch别名共享既有单音符编辑owner，拒绝bool/string/嵌套诱饵/小数索引，移除额外手工undo并读取setter后的真实C值；61.9→61及undo/redo/undo、完整模型/timeaxis/history恢复通过。实测目标为样例首个非空组，现有引用仅1，不扩大为多引用传播或任意unfinished snapshot证明。新别名成功容量预检在GUI前完成；晚失败仍诚实报告已尝试/完成字段，不承诺模型原子回滚。

`build-v1`完整SDK/adapter与离线回归、一次exact-owner部署、`replay-v1`原始证据独立复算及`host-after.json`均通过。产品源与四产物逐字节匹配冻结构建；构建后工具修正Unknown工厂类型假设，按独立执行快照/hash核定。最终native重开字节一致样例副本，history0/0/clean，inactive、无probe、文件字节保持。未新增运行时ABI地址或声明。当前owner见SESSION_STATE.md；mixer/选择/history/播放等剩余RPC不纳入本批结论。

## 2026-10-20 RPC交付与写入边界修复

证据根`captures/revalidation-20261020/rpc-followup/`。`old-live-v2`通过当前已导出的`sv_rpc_dispatch`真实C调用，用128B短id和64B长id两种响应边界复现队列提前ack：40次固定Lua回调保留32、溢出8，失败响应后只剩9..32且dropped被清零。两个singer别名对无donor名称回报ok且模型不变，确认是假成功。`old-live-v1`仅在末尾遗漏TimeAxis采集而KeyError；原件保留，没有模型写入。

`bridge_ok`现返回完整响应是否写入成功；poll在此之后才ack，未发布的新对象handle释放，原有handle保留。离线另覆盖对象owner回滚、ack失败和顺序消费；`live-v1`两种真实C容量失败后均完整取回1..32、dropped8仅一次，C guard保持。没有扩大32事件队列或承诺并发/OOM/任意回调逻辑。

两个singer别名保留singer参数/响应，复用现有主轨donor查找及C descriptor setter。实机临时将track0从Natalie 2绑定到工程已有Mo Xu，七字段及继承Ref的C读回匹配独立样例投影，第二别名no-op不新增记录；undo/redo/undo恢复。未知名称/小数/超范围/嵌套诱饵拒绝且全模型/history保持；这不证明任意安装声库名称解析或合成可用性。

四个Tempo/Meter写RPC由无host细节的core owner验证直接params，使用精确int64/int32、错误映射和GUI session所有权，完整success放不进buffer时不派发。实机705600000blick处173.5BPM及measure3处7/8的增删/C位置读回和undo/redo/undo/undo通过；两个tempo存在时，缺失位置及错误/嵌套/溢出位置拒绝，不删除0处原tempo。大整数极值、非2幂拍号、受控SDK/finish失败及容量门禁为离线范围。

`build-v1`完整SDK/adapter与离线回归exit0；exact-owner一次部署后`live-v1`30 native终态/95 RPC通过，`replay-v1`独立3160检查核原始响应、完整模型、历史游标、文件投影、原/loaded bytes、冻结输入/产物及身份。最终native open恢复样例history0/0/clean，source/copy SHA保持；`host-after.json`核inactive/commits15和无probe。公共C ABI与host地址/声明未改，仅复用已验证调用链；当前owner见SESSION_STATE.md。`sv_tune`两个别名仍为未接通回显，单独排队，不纳入本批成功范围。

## 2026-10-20 四项扩展的当前证据与边界

`expanded-capabilities/writes-live-v1`、`writes-replay-v1`已闭环Project/NoteGroup两种metadata布局的字符串插入、Group remove/clear、实际C undo/redo/undo及独立官方Lua读回；五点常量0.5曲线的simplify返回true并真实减为两点，history及准备阶段撤销均恢复。最终native重开字节一致样例副本，完整捕获模型/history0/0/clean和文件字节保持。此项已提交3c038af。

`audio-static-v2`完整函数和四槽表前缀与原PE/IDA一致；`cores-live-v1`独立GUI调用真实wrapper ctor/ratio/init/release/deleting dtor1，mode0/channels2、SDK-owned AudioSource。负ratio到0；441帧/44100Hz经48000/44100倍率传入source480帧/48000.00000000001Hz，init1/release1/sourceDestroy0，未使用设备或播放流。同时实际调用raw nested-root得到typed C Project、TimeAxis1.25秒得2352000000blick、owned detached clone add(record0)后单点完全读回并释放。`cores-replay-v2`另按样例独立160BPM推导时间值，复算原始字节/GUI/终态和完整恢复；不扩称音频设备、可听波形、其它mode/任意core输入或生命周期。

`bridge-static-v1`及`callback-error-static-v1`、`callback-resume-static-v2`、`callback-stack-static-v2`保存完整原函数/表，最新实机逐字节核loaded image。新增NoteGroup.setScale与PitchControlPoint.isTemporary，当前369目录覆盖已复核的全部直接注册，旧项映射/arity/return无其它改动。递归参数支持null/BOOL/有限数/UTF8/数组/普通字典及嵌套opaque handle；8参数、512值、8层、字符串<256B、键<96B、累计文本8192B，不接受重复/空/NUL键或__ptr__。纯值owner按原B839D0初始化，native insert复制子Var/Identifier，错误和正常路径均释放；不直接修改模型字段。

callback.create/poll提供固定Lua collector的原生Function wrapper，非任意Lua RPC。每collector32事件，poll1..8，显式argc保留nil参数位置，overflow计数随成功ack消耗；finish/disposal epoch与通用commit计数分开。slot10 B855A0会相对pop结果，B839D0函数转换的E562D0 registryRef已先消费栈顶，首次实现造成栈下溢，后续timer报cannot resume dead coroutine。`callback-diagnostics-v2`保存真实错误；math库推测被否定。现用已核GetTop/SetTop仅在成功status0时恢复原top；真正脚本错误仍在返回后销毁env，borrowed错误String在observer回调内复制成有界UTF8诊断，不改官方observer或模型语义。

`bridge-build-v6`完整SDK/adapter/离线回归通过；`bridge-live-v4`及`bridge-replay-v1`通过嵌套metadata真实C history与独立Lua、空容器/null/Unicode/BOOL、scale/FX无变化字典往返、Point.isTemporary=false、真实定时回调、混合参数、32保留+8丢弃、poll只消费一次、C newUndoRecord不误使callback失效、finish拒绝、同一GUI回调排150ms timer后真实C sv_session_end并立即观察env已销毁。旧session.end RPC测试的-32601保留；没有新增该RPC。最终完整native重开、history0/0/clean、文件哈希和10秒存活通过，所有helper已终态卸载。它不证明取消原生job、modal/widget/clipboard、任意callback返回逻辑/yield或所有方法高层实机支持。

声库附加字段：SV_DB_ENTRY_FIELD_LANGUAGES(+118h Array<String>)与SV_DB_ENTRY_FIELD_PITCH_RANGE(+70h String)经`voice-properties-static-v1/v2`完整serializer/parser/merge核原字节。只在已有首选initialized1/loadFailed0本地版本过滤之后持锁读取；语言顺序逗号连接，容量/非法header拒绝且输出保持。描述可以来自catalogue，不是安装/激活证据、有效phoneme语言或硬合成音域。离线边界通过。历史`voice-properties-acceptance/live-v1`真实C/RPC为NOT_READY(-5)；正常目录请求观测103B有效JSON/API401，`failure-replay-v1.json`核raw拒绝及原slot恢复，均保留原失败，不推断授权无效。

用户在同一PID34840/FILETIME134369631393333307客户端登录后，`signed-in-live-v1`与独立`signed-in-replay-v1`已闭环新增字段：实际worker C/RPC恰好三本地版本，三个language=japanese、Mai2 pitchRange=B3 - B4、Teto/AVER空，与冻结独立描述oracle一致；不是磁盘/catalogue库存回填。容量1拒绝且输出不变，8/16/64成功3项且尾部保持，完整model/history0/0/clean及source/copy字节保持。匹配build-v1冻结源/实际DLL与完整原/loaded bytes均经复算。`signed-in-after-v1.json`核inactive、无probe、同owner及产物/文件保持。SDK仅旁注变化，无重新构建/部署或重启；不外推自动离线冷启动、其它声库或任意语言/生命周期。

当前owner、FILETIME/DLL/fixture及latest closed reference见SESSION_STATE.md；IDA本批改正了把resume称pcall、把slot10 pop称绝对恢复的旧旁注，保存/读回checkpoint在expanded-capabilities。下方旧批次按原时点和范围保留。

## 本轮收尾：剩余私有声明已逐项限定核定

原待核范围现已有明确结论；最后116项不靠名称或窄窗口签核。`revalidation-20261020/layout-remainder/static-v1`重核完整原callee/caller、表／COL及分域旧证据，`replay-complete/report.json`复算当前header、全部相关构建消费者和原产物一致。151个函数标签含同址别名，不用于统计独立已支持功能。十个有效Win64声明只签当前调用输入／返回消费；audio ratio/init的void表示丢弃未证明返回，不是native无返回断言，也不授权独立初始化。

五个历史C式地址是script BODY，不能传raw model指针；APPLICATION旧名实际ProductRegistry指针槽。导入槽与listener headers是可变数据，闭包别名是表，不能作为函数或immutable loaded gate。Track+10并非索引、registry+B4并非声库数、tag+0A不是String身份；诊断地址阈值只保留策略意义。空JUCE String为16B header QWORD(0,1)后接NUL，非三DWORD；首次错误checker保留。RtlEnter/Leave旧实机import观察不包含Initialize，其证据范围分开。

本批只改布局旁注，代码／宏值／类型与remaining-catalogue/build-v1保持，无新产品部署或宿主业务调用。两个catalogue verifier保留原冻结整体核验，并以当前完整消费投影允许后续无关目录修正；各批current-compatibility-final通过。三条IDA旁注保存exact读回，见本批ida-checkpoint.json。当前PID74496、DLL5e01059a…c8114的最后只读观察在本批host-final.json；latest closed native reference仍remaining-catalogue/live-after/report.json。

总表待核／待复用行清零代表本次有限清单已核定。未调用目录、modal/widget/callback/clipboard/async、独立音频init及无消费者core保留静态限定，不扩称全部高层行为／任意生命周期／事务验收。以下旧章节的剩余数与owner按采集时点理解。


## 继续核定：其余生成目录与可选参数修正

`revalidation-20261020/remaining-catalogue/static-v1`保存235完整函数／106组闭包表及所有对应注册；原字节、当前IDA边界和selection继承调用一致。此前剩余122个目录项现已给出明确的静态绑定结论；这不等于对话框、widget、clipboard、async或全部模型功能做过新的实机验收。两类inline invoker与closure+8→BODY分开记录。修复原extractor把refreshSidePanel唯一间接call [rax+40h]误判为BODY0x40的问题；另外支持argc前一条不改argc的LEA，以及MOVSXD到RBX后比较EBX的真实入口。保留两个原静态提取失败。原字节独立解码与parser的拒绝／clobber回归一致。

通过生成器修正六处argc：Project.addNoteGroup1..2、Automation.simplify2..3、showMessageBoxAsync2..3、showInputBox2..3、showInputBoxAsync3..4、getComputedAttributesForGroup固定1。新增scaleTypes／scaleNotes两个真实只读入口；移除未注册的错误大小写pitch2freq，正确名字为pitch2Freq。移除项在总表独立保留。NoteGroup.setScale和Point.isTemporary虽在本次完整注册中可见，未借此扩大生成目录范围；setScale的公开C专用字典路径已有独立验收。

`live-before-verified`保存旧桥接的缺失音阶／错误大小写别名／simplify三参和library插入二参拒绝。`build-v1`完整SDK／adapter与离线回归通过；exact-owner新PID74496/FILETIME134369486906112823，DLL5e01059a0bc52d16ae3858fd097c94968d113f3d33515069adddf07f61bc8114。`live-after`两只读枚举与独立C eval官方Lua恰好一致：15调式名、12半音名；旧档案9调式／7音名不适用于本次运行状态。三参数simplify在detached样例克隆上正常返回FALSE，四点保持，与独立Lua克隆结果一致；这是合法无变化场景，未伪作发生了简化或新增attached history。二参library first-index插入真实新建空group，完整UUID次序读回、实际C undo/redo/undo、wrapper转交/释放、全捕获轨道与原文件预期保持；最后native重开字节一致副本，history0/0且clean。

`replay-final`独立复算目录变更投影、原机器码、继承边、真实调用／终态、已编译源和完整恢复通过。首次实机控制器用未标类factory handle调用短getUUID而被bridge拒绝；改用合同要求的限定NoteGroup.getUUID，保留原失败。没有打开modal、写剪贴板、注册回调或执行async试探。IDA八条精确旁注已保存／读回。当前只剩116个私有地址／布局／声明待核；本批只签closure调用ABI，不宣称每项高层业务已通过。

## 继续核定：NestedObject 继承与错误目录修正

`revalidation-20261020/nested-bindings/static-v1`保存48完整函数／10组闭包表，当前IDA边界及原PE字节一致。BC2C90总是注册getParent/isMemoryManaged，仅includeIndex非零注册A210通用索引。Ref注册关闭该开关，再显式安装BF88专用闭包；其BODY BAF020必须cast到Ref、处理main和extra索引，不是通用实现。旧shared-impl传播据此产生11个错误别名：Mixer、RetakeList和抽象ScriptableNestedObject改为A210；ArrangementSelectionState、ArrangementView、CoordinateSystem、MainEditorView、PlaybackControl、Project、TimeAxis、TrackInnerSelectionState的getIndexInParent从生成目录移除。八个阴性结论在总表独立保留，不伪作支持能力或悄然删除审计范围。

`types-v1`的78段原始RTTI证明11个具体类均满足ScriptData注册谓词：Project属于第二个scriptable基类，metadata相对该基类+40；其余为第一类+30。Point/Curve的scriptable基类需相对完整对象调整+8。六个metadata BODY的argc、String转换／set空key拒绝、native Var owning copy/release、keys的owned数组已核。set/remove/clear以recordFlag1进入官方action路径；本批只签静态机制，不宣称新增实机metadata写入、undo或任意生命周期验收。Parent经虚调用返回raw parent并由env包装为owned对象或NULL；managed返回BOOL；通用index从provider虚槽取得索引、缺provider取-1，再加env index base。

真实旧DLL `live-before-verified`保留两个错误闭包拒绝；独立官方Lua证实八类无该成员、Mixer/RetakeList均返回1。`build-v1`完整SDK／adapter及离线边界回归通过。按exact-owner替换旧PID42260后，新PID52176/FILETIME134369477077743778，DLL21ab59b9355a57c621d52c9efaee4d1dcea133113692f56aa6c3423e77cf9919。`live-after`实际桥接与官方Lua返回一致，八个缺失成员在native之前拒绝；完整捕获模型、history0/0、源／副本字节保持，所有wrapper释放、finish及helper卸载完成。`replay-final`独立复算600检查通过；`host-final.json`确认inactive/commits2、无probe、同进程存活。

保留失败：最初Lua oracle错误要求宿主闭包为function类型，实际为可调用userdata；受限结果文件定位该断言，改为检查存在并实际调用。独立verifier首次误要求run/unload终态行相邻，忽略中间thread行，修正后复算原记录。均非宿主崩溃或业务失败。IDA最终live注释初次读回仅1024字符前缀，保留原段并缩短新注释，重新保存／exact读回；最终checkpoint在本批。原失败产物不改写。JSON仍由生成器产生，保持原换行；C生成文件LF，未手改映射。当前待核238项，下一批继续剩余注册／ABI。

## 继续核定：Automation 诊断树、暂存与模式

`revalidation-20261020/automation-diagnostics/ida-final`核56个完整函数／表与当前IDA边界及原PE一致；`reuse-verified`核维护诊断函数、所用常量和五声明对原compiled helper的适用性，重放原scalar/vector、模式0/1/2及两次shift的文件／native／history与恢复oracle。没有新宿主调用；不扩称碰撞、clamp、完整GUI拖动或任意生命周期。

base50/selected60/original70/working80为四个16B树header；48B node的三指针、nil19、int64 blick20及float28由完整生产者／消费者相符。标量优先working；copyAll/range的base-count guard使全选状态列表为空。shift重建工作树且相对original，不累积。定义table11×56B/default34含可变String指针，不能整个用作immutable loaded gate。临时point stride16不等于node/public double布局；旧TYPE_NAME/POINTS_BEGIN/END解释明确否定。

`SV_VA_AUTO_*`读取／clone地址是env-cell/result/context BODY，不是raw curve调用。clone构造90B owned对象并深复制base；原static verifier因无关catalogue增项失败，现核所有消费table/arity并保留注册→closure→BODY和owner断言。本次未构建或部署产品。IDA注释保存读回见本批checkpoint。

## 当前关闭：installed-singers 真实注册本地版本与非空 F0

build131585：`voice-inventory-live-v1/registered-live-20261020`的GUI持锁原生快照显示100个manager条目，其中97条无本地版本；三个非空向量的首选版本均initialized1/loadFailed0，路径／元数据／产品ID与独立预期一致。用户确认三库均购买且可用。四个license_type2产品记录包含应用和三库；该字段是permanent，不是通用激活枚举。旧空表和内存未命中只保留原时点，不构成购买或激活失败结论。

`sv_voice.c`新增两个public C入口，读取已有singleton而不调用lazy accessor或refresh。GUI回调TryEnterCriticalSection持锁，核header／shared-pair／版本向量及首选key、类型和ready，复制SDK-owned名称／厂商／版本后解锁。catalogue-only条目跳过；不完整、未初始化或缺首选版本返回NOT_READY，失败不改输出。无固定16条上限，无目录／硬编码回退。版本字符串复刻完整706810 formatter；language/pitchRange刻意留空。共享RPC复用实际C，无额外宿主字段进入public/core。mock只返回明确模拟清单。

`revalidation-20261020/installed-singers/{live-v1,replay-final}`核新部署DLL真实worker导出C和RPC恰好返回三个独立元数据记录；容量不足、NULL／非正容量、完整480B值及unused tail保持通过。工程RPC仍返回原五个缺失绑定名；全捕获模型/history、源及副本保持、native terminal/unload、inactive与无probe通过。完整SDK、adapter、native回归build-v1通过。collector仅旁注后的完整预处理输出与冻结构建源相同；COFF不相同尝试保留，原因未定，不因此声称对象逐字节相同。

`computed-pitch/installed-voice-live-20261020`在旧f7a50…238d2产品通过实际C descriptor setter暂绑Mai2，17发声float32半音及3无声VOID与官方值／坐标/count一致；C绑定undo/redo/undo、官方receiver释放、native重开和完整captured模型/history恢复通过。`installed-singers/f0-replay-final`核旧DLL及未改当前sampler/结果owner和原始响应，不把新部署当成重跑证据。它不证明其它全部声库、音频质量或任意计算竞态。

1418AD770旧g_DatabaseManager名已由完整String函数/header字节推翻：它是空JUCE String header，text在1418AD780。未用SDK别名移除，IDA改名及706810旁注保存读回见`ida-{notes,checkpoint}.json`。当前ownership／hash和恢复入口见SESSION_STATE，已关闭功能不重复采样。

## 此前发现：三个安装目录的元数据与内存文本（后续非空证据见上）

用户已确认实际安装下表三个声库。`inventory-source/physical-metadata-final-20261020.json`从已观察的宿主data root下版本目录读取 `m`；名称／版本／厂商与目录、catalogue分别匹配。`meta/*.json`仍是在线目录，不能以其全部100条当安装清单；目录ID也不是catalogue产品ID。

| 名称 | 版本目录 | 安装目录ID | catalogue产品ID |
| --- | --- | --- | --- |
| Kasane Teto AI 2（重音テト） | 201 | 38db604e-47ab-4ed5-8d03-4f118e76a15e | 7618226c-3784-43f1-a36e-2c522359a75b |
| Mai 2 | 201 | 6c1d297c-3aca-4659-be0a-a164d3cb501d | 55ef9a37-efa5-4fcf-98d6-834903e20937 |
| AVER AI 2 | 200 | a91ce63c-2e84-46cc-9661-d3daf9d7342c | e8db1dd3-31bc-4077-95ea-3c52517f4e2f |

build131585完整原生证据在`inventory-source/local-metadata-static-20261020`。AA9890读 `m` 并对精确全路径调用805D10：按Unicode codepoint迭代 `h=101*h+c mod 2^64`，64bit LE为8-byte key。F45210固定循环8 key bytes，第三寄存器不是key length。F44310/F446B0使用两个LE uint32 block；与标准Blowfish ECB互操作需输入／输出各反转每个4-byte word。F44F70解密、按尾byte去padding；AA9890解析整数键的UTF-8 `key=value`，0/1/2为名称／版本／厂商，AA8910为对应写入生产路径。离线读取器额外验证完整padding、UTF-8、键和目录版本，三文件哈希前后保持。该链是声库元信息，未触碰授权／session缓存；不证明激活、引擎可用或新的runtime ABI。三条算法地址注释已exact读回并保存IDA。

只读WinAPI搜索核exact PID／FILETIME／路径／DLL及closed reference。`physical-memory-search-20261020`完成private/mapped可读范围，无失败读取：Teto在0x03E5BAA0，AVER在0x005DADA5（非NUL结尾）；Mai完整名、六个UUID及两个version vptr未命中。`physical-memory-references-20261020`再含image范围，Teto引用位于0x03E85D48，随后该区域读回为零，不能解释为持有有效版本的容器。manager及registry引用分别回到原全局14191CC38/14191CD28；第二个manager vptr字节命中不满足完整布局，不当作另一manager。所有扫描是时间片观察，非原子内存快照；没有调用刷新／初始化／认证／目录请求，未找到SDK可用的注册／激活来源。

原全目录搜索只匹配NUL UUID，阴性结果不充分；后续全目录reference扫描超时，为部分结果。针对三库的完整搜索改为raw UUID及raw名称；其reference旧producer仍按NUL复核，故AVER被跳过，不据其缺引用作结论。当前工具已修正复核并保存每次producer。`json-memory-postflight-20261020.json`确认同host、inactive、无probe、产品及源副本保持；真实`sv_list_installed_singers`和非空F0缺口不变。


## 当前关闭：SDK准入策略、读取前缀与剩余实际根方法

`captures/revalidation-20261019/sdk-admission/{static,live,replay}`核完整SV.getArrangement/isInstrumental/getSelection slot2/BODY/三slot前缀及loaded字节。getArrangement使用active window+160，按生成返回类型为ArrangementView；当前typed getSelection得到ArrangementSelectionState。instrumental typed Ref+51仅写BOOL低byte，当前SDK结果槽全量清零后消费。GUI调用、全部owner释放、完整实际C/file/history/源副本保持；非多窗口或任意view lifetime证明。

code/table半开窗口为SDK plausibility policy，VEH范围只产生stack_candidate，不是PE节界、执行权限或unwind证明。四ACCESS_BYTES是当前读取前缀：Track61C覆盖Ref及618 DWORD、Project180到filename指针、MixerD0到undo owner、Ref218非分配断言。fixed image base核权威PE/IDA；C13070七owned String/709AF0逆序释放、C10350/C0F780 Track计数完整原字节重核。原有效descriptor C读取、Ref事务、单/混合Track删除/history/恢复证据核源码与producer后复用，不重复模型修改。

IDA有效Win64类型/旁注保存读回；无产品执行token变动，沿用binding-wrapper/build-v1完整构建/输出，未重建部署。PID32068最终同身份inactive无probe，最新closed reference为sdk-admission/live。真实installed/activated inventory与非空F0仍是未完功能，不能以已审查策略或只读根调用宣布总体完成。

## 当前关闭：document／weak wrapper实际消费者与legacy结果owner

`binding-wrapper/static`完整native树／Document迭代、SV.getProject、BC2FA0和env ctor与PE／IDA一致；Project为Document+2718，树node payload+28，env namespace+88借用。entry是{id,tag,value}，OBJECT value直接为weak handle；token+28／alive int32+8／cell+10，不再将handle重解释为Var。`method-table.json`核SV.getProject三slot prefix及直接slot2的16B closure／24B context；不是vtable总长或多窗口active选择。IDA有效Win64签名／追加地址旁注保存读回，保留旧function comments。

旧实际产品probe返回代码地址而typed C Project为模型指针；duration249182796800被截为74693632，raw原件与旧源保留。回调漏清理为旧源码证据，不冒充实机refcount轨迹。现legacy callback保留最后真实OBJECT供后续步骤，替换／正常／失败／超限均按native owner清理；借用synthetic cast shell不进入cleanup。复用已有ARRAY view与JSON writer，字符串复制转义、INT64完整编码、超限-32001，停止手工长度累加；未改通用raw参数／nested输入合同。

`build-v1`完整SDK／adapter／回归通过，新部署`live-v1/replay-v1`核实际C／file／loaded字节、pointer/cell/native unwrap、字符串、完整时长、超限后恢复和全模型／history／源副本保持；正常／失败／替换／超限释放次数是生产片段隔离回归。首次链接缺stub失败保留后修正。最终PID32068／FILETIME134369394861891159、DLL／fixture／inactive无probe见transport-final；不是host析构次数、任意raw／stale／ABA、borrowed-input copy或完整生命周期证明。inventory、非空F0与其它实际私有消费者仍开放。

## 当前关闭：播放控制音频依赖的实际接线

`playback-dependencies/static`复用原完整函数／所用表前缀，逐字节核当前IDA边界与原PE。AB6D9E载入document+22F8的EDX经过channel switch不变，AB6E21 slot9接收selector，EBX另存衍生声道数；746770写+28／+741A0。原“EDX意义未定”已解明。sample／stream init保留EDX frames和第三参XMM2 rate，wrapper ratio后传递原binary64结果；32 padding／4 alignment及1E8 allocation来自完整caller。TimeAxis signed64输入／double返回有效Win64类型同步IDA，SDK声明无需改变。

`dependencies-current-reuse`核当前播放C wrapper／GUI准入／session／callback布局与原compiled source及used ABI，并以原raw oracle复算实际play／pause、wrapper创建／复用、source rate、官方／C／file读数及全模型／history恢复；不重复宿主调用。只签loop0／pauseBehavior0／mode0间接路径，非独立init、wrapper replacement／free计数、波形、逐callback或完整queue/lifetime证明。ACCESS_BYTES是SDK准入跨度，不能推广为分配尺寸或任意虚表实现保证。

产品只有旁注，保持fd77612实编执行tokens／输出，无新构建部署或mutable host观察。IDA地址注释与类型保存并exact读回；最初IDA缺capstone的采集在建立输出前失败，改用原生IDA指令后通过。inventory、非空F0及其它实际私有消费者继续开放。

## 当前关闭：Note pitch先转换合同与mock time wire

`note-pitch-conversion/static`完整BBC310及7FD7F0／7FD800／7FD550与当前IDA／PE一致。setPitch先消费tag+10 int32，再unsigned<=127；DOUBLE的CVTTSD2SI EAX向零截断，合法有限输入为(-1,128)。旧C按原double的[0,127]拒绝过严，两个入口已实机复现；现live／mock共用host-free规则，并保留typed parent／pending／GUI／通知／undo路径。整数tag low32包装不属于公开double合同。mock bridge的额外onset非负／time整数限制亦移除，复用既有int64转换；JSON数经double，typed C时间为exact int64，便捷add/edit RPC独立bounds不变。

旧产品`before-live/before-replay`状态明确为差异，完整恢复；`build-v1`完整SDK／adapter／回归通过。新`live-v1/replay-v1`在字节一致样例track0/ref1的56a3c470-ed6b-4797-aa5c-ae21aa352877首Note，实际C bare -0.5→0与group127.5→127成功，官方-.5读0，各单事务undo／redo／undo及implicit／explicit session通过；128拒绝前后完整状态相同，native重开后全模型／history0／file／源副本恢复。独立raw复算核GUI／PID、原始请求／输出、loaded完整字节和producer。相邻double与mock工厂／signed fractional time仅离线；非detached／stale／渲染或任意coercion证明。

IDA有效BODY及三转换函数Win64签名／旁注保存并exact读回；过长初次追加已缩短纠正，原注释保持。最终PID42100／FILETIME134369381578041382、DLL／fixture／inactive无probe见transport-final；layout最后只补旁注。真实inventory、非空F0与剩余私有消费者继续开放。

## 当前关闭：Note onset额外非负限制与官方不一致

`note-onset-signed/static`核完整BBCE80 setOnset、BBCAD0 duration和INT64 tag+18的701470，与当前IDA／PE字节一致。onset经typed receiver／parent／pending／index后直接消费signed64并存70；701470仅mov rax,[rcx];ret，不经double或sign guard。duration另有严格正值分支。旧C／mock的onset>=0是SDK额外限制，不能用旧文档／skill当官方合同；已移除，并同步两个公开setter说明及mock工厂。group断言、GUI setter owner、通知／undo和typed错误未绕开。

旧已部署产品095b4e…46e9在`before-live`真实返回bare/group -3，官方闭包接受-16并读回；`before-replay`独立核原始C/官方/文件/history与恢复，状态明确为旧差异。`build-v2`完整SDK／adapter／回归通过；build-v1的旧mock工厂拒绝断言失败保留，新的接受／所有权/reset期望通过。隔离两个C入口的negative／wide／int64端点位传递与原拒绝/session路径通过，不冒充极值宿主验收。

新产品`deployment/live-v1`使用字节一致样例，track0/ref2 offset26107200000、group884549b4-7c39-4886-8b56-99909759b8ef首Note从0到-16；bare implicit和group explicit均成功，官方／实际C及完整模型／共享别名一致。每次一个事务，undo／redo／undo恢复，duration0拒绝不改完整history；最后native重开后file模型／current／clean history及源副本保持。`replay-v1`独立按源文件和raw request/output/RPC、loaded bytes、run0/unload1及编译source／binary／安装hash复算通过。便捷add/edit RPC仍按独立wire合同拒绝负onset，BRIDGE_JSON已明示；不是任意overflow／stale／detached／reorder／render证明。

IDA有效Win64 BODY／INT64槽类型与追加注释保存读回。最终owner PID84560／FILETIME134369370393124310、模块／fixture／inactive及无probe见transport-final；当前编译执行代码保持build-v2，layout只后补live旁注。真实inventory、非空F0及剩余实际私有ABI继续开放。

## 当前关闭：selection导航、弱Ref、point-set与grid消费者

`selection-grid-current/ida-final`复用既有完整函数比较器，补selection closure／BODY／固定argc、ctor／lookup、70AEE0弱绑定及曲线stage／commit，核当前IDA／PE完整字节，并核grid RTTI、原偏好描述符／字符串和selection primary COL。getSelection交owned wrapper指向editor+C8；selection+180持有refcounted弱句柄，经token28／alive8才解cell10及typed Ref，替换时释放旧handle，不强持模型。clearAll／clearNotes／unselectNote的BOOL是是否提交编辑，不是选择变化；point getter可创建32B set，E8 pointer array与suffix／int64 keys布局不提供固定count或指针寿命保证。

`reuse-final`核当前整个维护原生helper／used常量与类型及原编译producer，原selection和grid独立oracle源码／全输入hash保持；选择CRUD、官方／实际C与文件、no-shift stage／commit history、快照分歧／完整恢复及signed snap直接复用。grid派生primary1415A23C0与UI局部base14158DD58不同，RTTI base位于nonvirtual offset0；automatic按EAX有符号division消费，snap用signed64参数／返回；偏好getter可初始化，当前helper先要求已初始化slot并核指针。只签fixed8／snap1及两项原Editor偏好、正向Note／INT64 keys，非pending clear／全UI／任意模式、通用wire数组、expired／stale／异常或全局配置／授权来源。

IDA有效Win64类型追加保存读回；layout仅改旁注，执行tokens保持7b48a5c，无新host业务或产品重部署。新增比较器输出变量与输入循环变量冲突，曾覆盖一个历史commit.json；原Git6733e5e blob逐字节恢复后与原报告SHA一致，修正输出目标并完成复算。失败／错误输出／恢复证据均留本地，旧输入没有改哈希。真实inventory、非空F0及剩余实际私有消费者仍开放。

## 当前关闭：Note selection直接调用与瞬态证据适用性

`note-selection-current/ida-complete`将原transient／resize／grid／edge／move-boundary／flag1保留完整函数与当前权威IDA边界及PE字节匹配。prepare为selection、uint8 flag；commit单selection；move为selection、signed64 delta、signed32 pitch、第四占位、第五实际Ref；resize为selection、uint8 left、signed32 pixels、实际grid、第五Ref。SDK四声明原已正确，IDA遗留double／Rust类型改为有效Win64忽略返回合同并保存读回，不推断原生成功值。prepare先保存undo，再按flag1清canonical duration，再复制originals；后者是独立Array<Note>的312B值副本，缓存可跨commit／history保留。commit处理selected及另行prepared的邻居并清48／50。

`reuse-verified`核最新完整原生helper／used ABI、三C getter和producer二进制来源；原独立file／official／actual C／history oracles的verifier和全输入hash保持。原resize helper后续增加alias读取、可选prepareFlag及move mode，逐段核原请求下的默认分支与native参数保持；没有以最新helper相等替代旧分支核对。保留的resize左右／最小值／邻居／Ref与alias、flag1、move全局原点／合法pitch端点／固定邻居floor证据有效；瞬态原始数据另重算current-replay-20261020。canonical写入被getter快照隐藏到commit，undo／redo／undo及完整model／history／源副本恢复均按原范围复用。

layout仅重写旁注，执行tokens与dc9fe99完全相同；无新host操作、产品重建部署或公开C接口。签核限维护的adapter/tests原生消费者，不扩称历史Python探针、完整UI、任意grid／preference／非法pitch、stale／异常或audio行为。原失败保留；新增checker的IDA依赖导入与limit目录识别错误已修正，均发生在只读复算阶段。inventory／非空F0和其余实际私有消费者仍开放。

## 当前关闭：Note commit返回索引声明

集合C写入仍走官方closure及既有C++ owner；检查直接pending诊断时发现`SvHostNoteUndoCommitFn`只声明void，遗漏宿主的真实返回合同。完整C104F0在C10985把结果排序索引R12D送入EAX后走公共返回尾部；现补为int32返回，不解释成成功或history状态。输入仍是Group*/int32 index/int32 target/uint8 record。C109B0 prepare只有Group*/int32 index，当前调用无返回合同；与三输入Control prepare分开。

`note-attributes-v1/current-bracket-static-20261020`按当前IDA边界提取完整prepare/commit、Note ctor/assign、time-changed及attributes getter/setter，与原PE相同。`note-bracket-current/static-replay`核快照118/120/128/130、Group pending2C0、clone转移/清理、通知和返回尾部；IDA有效Win64类型/注释另已保存读回。原直接调用严格限有效attached index0、target-1、record1，不以底层核心的无bounds保护为一般调用许可。

`note-bracket-current/assembly`使用null-result实编来源作为基线，对全部生产模块及attribute/scale、pitch pending两种完整诊断配置分别预包含旧/新layout，保存固定编译flags及完整汇编；所有输出逐字节相同。当前三个诊断调用者继续丢弃返回值，header其余执行tokens保持；因此沿用已部署产品和原pending运行证据，没有重建、部署或新增宿主业务，也没有新消费返回索引的live测试。

`bracket-reads-replay-20261020`与`bracket-rejections-replay-20261020`独立复算原文件/native/official/C错误、history中性和完整恢复；原pending caller与当时冻结编译源相同。原失败保留；历史empty-object是Lua空表，在根类型校验即拒绝，不能冒充pending guard。无变化commit的history中性仅限这两条原括号，不外推任意no-op、嵌套、target/record组合、分配/异常或observer/audio。事务skill同步区分借用parent接口及两类括号，名称、语言和触发边界保持。真实inventory、非空F0及其余私有ABI继续开放。

## 当前关闭：Project库挂接与parent私有接线

`library-parent-current/static`核两条library closure/BODY、Note/Automation/Ref完整构造器、Ref目标构造器、parent/detached leaf和所用表前缀，与原PE/权威IDA完整字节一致。count argc0从Project+BC返回NUMBER；getNoteGroup argc1的numeric分支扣env base1，按count查Project+B0并交owned Group wrapper。C11930从Group+40复制保有的UUID String到Ref+48，raw target另在+200。当前C在wrapper释放前比较UUID，不把target指针相等当库成员证明；UUID String/null分支仍用上批产品证据。

Note primary14159CCD0、Automation14159CA50、Ref14159CB38的slot3均为709A80，RCX为raw模型，返回借用ParentObject/index-provider+28；slot1的D9B110检查该字段NULL并返回AL bool。构造器完整指令确认主vptr而非+38 secondary接口。当前scalar owner先用ParentObject RTTI转Group/Track，再检查required parent及pending；不能直接把+28当raw Group。IDA两条旧Rust类型已改为有效Win64签名，注释保存读回；不声称任意子类、对象存活、并发或新的Ref/Automation live覆盖。

`object-creation-v1/current-library-parent-reuse-final-20261020`独立重放原c-live-v4的实际C populated/empty Track挂接、缺库/attached/错类型拒绝及history/恢复。整条track_validate_library、sv_project_add_track、挂接/owner函数和used常量与原编译producer保持；track_method只将原固定arity字段比较升级为known-range，所选固定实参/表地址保持兼容。当前适用性从原main-ref限定扩展到Project库校验/挂接，未补签所有旧factory场景。`library-parent-current/navigation-replay`复算原C/官方/文件导航并核当前固定消费者。

完整scalar owner与`thunk-errors/build-v1`实际C Note/history producer执行tokens一致；原独立oracle verifier及所有输入hash保持。共享invoke/wrap/release叶接线相同，result_kind只新增上批已验收NULL分支。当前私有生产源码仅旁注改动，未重建/部署或新增宿主业务；沿用null-result产品构建/恢复，运行身份仅为上次观察，后续操作需重验。真实installed/activated inventory、非空F0来源及其余私有消费者仍开放。

## 当前关闭：UUID未命中的原生空结果误报

`null-result/static`核完整getNoteGroup closure/BODY、BF0760 UUID lookup、官方Lua回调/Var转换和scalar copy/cleanup，与权威IDA及原PE字节一致。BA0280数值分支保留env索引基和bounds；String未命中返回独立tag1415C0ED0且不必初始化value。tag flag1=1；B835D0检查flags0/1，直接写Lua nil并推进stack top，不解引用value。NULL的58/60指向7067D0 no-op与7FD4C0 QWORD copy，和VOID相同，但类型身份不同。

原`sv_thunk_result_kind`不认识NULL，使正常查询返回INTERNAL；现在新增私有NULL kind，bridge根值/递归子值输出JSON null，legacy根值/数组元素同步。未知tag仍拒绝，setter原VOID期望保持。旧八tag的分类分支、native copy/release和其它读取接线未改；上批Automation证据按原tag范围继续适用，当前差异限定为这一新分类分支。没有公共C ABI或模型事务变化。

`build-v1`完整SDK/adapter及离线回归通过；NULL值槽含非零垃圾位的分类、owning copy/release和带返回类的bridge编码通过。构建后新增legacy根NULL专项，`legacy-test/report.json`通过；该测试源码与构建冻结中的旧版明确区分，不要求为测试改动重建产品。`live-v1`在新产品和字节一致样例副本上通过缺失UUID→JSON null、随后正常UUID→owned handle→UUID、释放和finish；两次真实worker C完整文件模型/history保持，两个原生驱动run0/unload1，无pending。`replay-final`独立核原始请求/输出、完整静态/loaded字节、编译产品输入及归属；源和副本哈希保持。

IDA追加注释、有效Win64 Var-to-Lua签名已保存并读回。此项不补签整个Project library C路径、其它NULL producer、任意stale/并发或安装/激活inventory；后者及F0非空来源仍开放。当前owner见SESSION_STATE。

## 当前关闭：Automation三读取及共用Var所有权

`automation-read-current/ida-final-v2`核getType/getAllPoints/getDefinition slot2→BODY、copy-all core、definition ctor/dtor、Var操作及容器析构的完整原函数和八tag表至copy+60的104B前缀，与当前IDA边界/PE相同。固定argc0；slot2的closure与BODY的env-cell分开。getType交owned String；getAllPoints交owned ARRAY，子pair为INT64 blick/提升float32的DOUBLE；getDefinition交普通owned DynamicObject，range为两个DOUBLE的ARRAY。原正常/600点SDK读取及definition/range原始记录独立复算或按verifier/全部输入hash保持复用。

八tag的58 cleanup/60 copy均指向已核函数：scalar/VOID no-op cleanup与QWORD copy，String text-16加减引用，ARRAY/OBJECT int32 refs+8；old refs1时进入deleting vt slot0(flags1)。Array32B(data16/cap24/count28)、Var16B、dictionary32B/entry24B的child与owned key清理完整，native cleanup不清slot，SDK wrapper另清自身Var。caller必须区分owned与borrowed，不能把结构/标签当任意copy/释放许可；没有新增cold/pending/SEH/生命周期或audio结论。

`reuse-final-v2`核当前整个sv_automation模块仅automation_array→shared sv_thunk_array_view等价迁移；共享view完整body和result-kind/native operation/copy/release/wrap叶helper保持。当前private源码执行tokens匹配190210f实编源，宿主保护调用另有既有验收，不重复实机。原curve verifier新增historical早退，只重放immutable文件/C/native/清理数据，不把旧PID/IDB hash/源码当当前状态。验收表按完整方法token匹配，纠正Automation.get等短名前缀的虚假直接消费者；未知目录项仍未知。ABI/当前表和IDA有效Win64类型已更新保存；无产品执行代码变化。

## 当前关闭：Note时间/容器布局与诊断GUI快照

`diag-chain/static-complete.json`核17个完整原函数、当前IDA边界及Note time vtable prefix。onset/duration以Note+38h为secondary-this，slot1/2返回signed int64；secondary+E0 flag=>Note118，saved E8/F0=>120/128，canonical38/40=>70/78。pitch独立选130处owned clone的int32+64。C109B0/C104F0、ctor及官方getter的完整原字节相同。BB21B0传Group58到锁定70EB40，array30/count3C=>Group88/94。Note138/Group2C4为SDK跨度，不是allocation size；旧UNDO_STATE只是130别名，无当前消费者。旧time/pitch原始记录已重算，未新造pending状态。

发现并修复的是静态调用缺陷：旧`diag.chain`返回到RPC线程后直接读取数组/clone，用地址下限当clone准入，无崩溃复现。本次单GUI快照调用现有typed C导航，不再绕过集合getter；原canonical pitch与snapshot pitch分别保留，clone读前检查host/RTTI/范围，未完成/无派发返回-32005。没有raw模型写、session/history变更或新的公共C接口。

`diag-chain/build-v1`完整SDK/adapter及回归exit0；新专项覆盖GUI owner、空集合、canonical/clone分歧、坏clone/错类型/派发拒绝。`live-v1`当前构建/自有副本上通过真实C三音符插入、完整model读回、undo/redo/undo、显式session和clean reopen；诊断7个空/非空快照与C读数一致，诊断保持active/inactive。9native步骤run0/unload1，最终完整model/history/source-copy恢复。clone-active live没有新增覆盖；沿用完整原生证据，隔离测试不冒充host ABI/SEH证明。

`replay-final`独立从原始request/output/RPC与样例复算，检查loaded原字节、owner/DLL/build/helper输入与终态，不仅检查controller状态。整个legacy模块只新增diagnostic helper并替换该route，其它私有C/C++/header执行tokens与671868e实编源一致；旧Note/共享String等领域按原范围复用。IDA修正4个有效Win64 getter/helper类型并追加证据保存。真实installed/activated inventory、F0非空来源及其它未签核项保持开放。

## 当前关闭：Control原生增删改、pending与有限snapshot编辑的当前适用性

`pitch-control-current/ida-complete`将pitch-control-mutations-v1、pitch-control-setters-v1、pending-edit-v1、control-transient-v1的全部保留函数/表与当前权威IDA边界、原PE完整字节匹配。原Control prepare/commit是C0E180/C0DE30，使用child snapshots 2C4；Note pending 2C0的setter拒绝和commit内2C9 flag不能混成同一括号/has-pending位。当前原生声明、Var/借用array/context、类型及used宏保持。

补齐容量静态链：C124E0将Group+180传到7747B0→775690→769650，后者读data+30/int32 count+3C，对比int32 capacity+38并增长；73FEA0以8*capacity分配且保存int32 capacity。因此Group的data1B0/capacity1B8/count1BC有完整生产者链，不只依赖样例中capacity>=count。Curve count68的uint64及deferred data2B0/int32 cap2B8/count2BC保留完整ctor/清理静态证据；deferred实际仅空前置，不推非空释放签核。

`reuse-v4`验证所有实际原native producer的编译命令exit0、冻结source/binary hash。用各自原feature flags预处理旧/当前helper，全部原Control函数及snapshot_main保持，差异严格限定：collections的pc_invoke增加known-arity准入（原getter0/setter1/factory2有效）；旧pending增加transform flag/guard/循环，原note/child/reject模式不可达；transform本身另有原实机证据。load_api只新增解析且当前DLL提供的exports。最新四个Control头逐token完全相同；全部原thunk执行代码仅intern的static移除，再由671868e共享保护替换证明接到当前。不是拿新名称或checkpoint旧哈希代替ABI证据。

原有独立static/file/native/history oracles按源/输入哈希复用与重放，保留原范围：默认Point/Curve、detached包装器释放与挂接所有权、增删及history；五setter的float32负/高pitch、位置排序、unsorted/duplicate点集到唯一排序、非空/清空；Note/Control真实pending克隆和Lua pcall拒绝；两次从同一snapshot的有限平移、canonical/clone不同读数和history。各原run/unload终态、owned参数/result清理、其它完整捕获字段与最终model/history/source-copy恢复均检查。原失败保持；reuse-v2是验证器字符串token切分不一致，后统一与function_tokens的字符串规则通过，无host/SDK失败。

本次没有运行宿主模型业务或改产品执行代码；旧范围经当前叶路径和已验收共享保护接线复用，不宣称新增公开Control C API、bridge结构化setPoints、malformed输入原子/rollback、任意矩阵、nested、非空deferred、per-destructor、stale或observer/audio行为。事务/native-parity skills纠正全模型套Note管线、错误历史边界顺序/过时owner和通用输入表；只认证此次核实内容，未做模型路由试验。当前header仅注释变化，编译/实机基线保持671868e；IDA追加新证据保存读回，当前运行身份另transport只读复核。

## 当前关闭：共享binding/String及pool消费者

`captures/revalidation-20261019/binding-string-current/ida-final/report.json`把unwrap BC2FA0、UTF8 ctor 8059A0、String retain 7FDA00/release 709960及pool F08AF0/F08C80/EEE270完整原字节和当前IDA边界关联。解包遍历24B属性，用__ptr__的Var getObject/RTTI取得weak handle，检查token+28h指向的alive+8再读cell+10h；返回borrowed模型，不延长生命周期。Identifier临时引用在函数内释放。构造复制NUL UTF8、返回out；header refcount int32+0/capacity uint64+8/text+10h。retain复制并加一，release除singleton外原子减一，存值到-1时释放header；不清slot，其返回被SDK忽略，不解释为status。

pool getter无有效输入但可TLS初始化；prune取pool、可递归锁/清String/收缩；intern取out/pool/const char**，found/new均交caller独立owned String，调用者持外锁并释放key。`reuse-final-v2`核全部当前实编私有C/C++/header tokens与671868e冻结源一致、输出hash不变；thunk-errors独立raw oracle源码及所有输入不变，原C长Unicode文本、protected错误后的正常调用和完整model/history恢复可复用。IAT旧PID观测另核owner/FILETIME、原输入/system文件hash/export RVA、原own-process试验输出/二进制；这是历史有效证据，不是重新探测当前进程。

IDA旧Rust convention、解包多余RDX/错误String release返回已改为有效Win64调用类型；保留旧注释并追加范围、保存。忽略返回的void只是SDK调用合同，不推断原函数有可用成功值。header仅旁注，无新宿主调用或产品行为变化；不外推stale/weak token并发、强制lazy init/pruning、OOM、异常清理或普遍无泄漏。早期reuse-final因IDA嵌入Python无pefile导致未生成输入，移为CLI依赖后通过，失败保留。

## 当前关闭：共享thunk错误保护与代表性C消费者

`thunk-errors-static/ida-api-v2`补齐Lua pushCClosure/light userdata/toUserdata、checkStack/getTop/setTop、callK/pcallK及CallInfo创建/返回链完整原PE和IDA字节。零upvalue C函数与light userdata入栈不分配GC owner；checkStack扩展容量/拒绝返回0。pcall使用NULL continuation、nargs1/nresults0/errfunc0，内部原生C++ catch-all与失败帧/hook/errorfunc/close/errorobject/shrink恢复有完整静态链。两层C回调真实创建current/previous ci，满足B84760的上一非base帧前提。

生产`sv_thunk.c`复用原owner，局部context借给同步Lua参数，不写全局registry或Lua/模型字段；拒绝非零Lua status/容量不足，pcall后setTop移除错误对象。复制的native String仍在原调用owner释放，recognized partial result仍由caller清理；不丢弃环境或伪造finish/rollback。新地址/偏移/签名集中layout，NULL continuation以opaque pointer建模，其它continuation ABI未认证。

`thunk-errors/build-v1`SDK/adapter真实exit0，包含扩展的实际invoker离线测试：两层回调、错误栈恢复、参数释放、后续正常/嵌套与容量/failed-state拒绝。`live-v1`在新owned PID52564上完成三次真实host rejection(rc=-99/tag0)：Curve接收Point getter、Group索引0、非数UTF8 String；各次之后原Curve pitch均匹配文件float32值。错误前后完整C模型/history相同。随后真实C编辑五字段长Unicode文本、逐字段五记录undo/redo/undo、显式caller session与删除history均通过，最后原样副本重载后完整model/history等于baseline，源/副本哈希不变，所有native run0/unload1且无pending。

`replay-v2`不只读取controller绿色状态：逐token证明9c3267e原thunk模块仅增加保护helpers，并将原fn调用/返回替换为共享保护；原字符串转换/cleanup/结果/参数及其它模块代码保持。当前SDK/adapter C源与实际冻结编译源token一致，后加LIVE旁注不改变代码。部署DLL与构建输出相同，原始request/output hash、loaded函数/元数据字节、GUI/worker、完整恢复和三类RPC错误重放通过。早期`verification-incomplete.json`是工具错误KeyError(hex)：expected bytes在request中而非output row；原实机通过，不重新制造拒绝或重跑同一业务。

现有领域证据按原叶路径与新共享边界复用；不把这次Curve/Note代表验收泛化为所有未核领域、生命周期、任意SEH/stale/OOM/async/yield或错误前模型写入的回滚。当前source-eval失败后的环境丢弃规则保持，直接pcall恢复与失败coroutine处置分开。ABI/总表/Lua skill同步，IDA保留旧注释追加静态/实机范围并保存读回。

## 当时开放：direct thunk错误边界与Lua调用帧

`thunk-errors-static/ida-v1/report.json`通过完整函数原PE字节/权威IDA核对。bridge_call_main_cb只对bare方法拼接handle类；qualified方法可向Curve选择Point getter。BB6720在RTTI不匹配后调用env slot7 B84D30；其先经B84760获取上一Lua帧，再构造InvocationError并走E56A80→E4DC80→E4D820。SDK observer三类错误处理适用于官方source runner，不能捕获direct thunk的这一分支。未执行错误self或制造崩溃。

B84760读取L+20h当前ci，跳过一层；仅前一ci不是L+60h base时才给debug结构i_ci赋值。base/sole-C-frame路径保留未初始化栈值，E55F00的非`>`分支会读取ar+80h并解引用。现有直接C thunk不创建CallInfo帧，所以仅给现调用外面加catch仍不满足错误构造器前提。此结论来自完整控制流和原字节，不把IDA旧名称或旧pcall拒绝证据当作direct安全证明。

E4D760的PE unwind、FH4压缩FuncInfo/try/handler表和1411D7E00 funclet独立解码：一个C++ catch-all，正常status0；catch把仍为0的status改成-1，已由luaThrow设置的status保留。恢复旧errorJmp及调用计数，但不创建ci；不代表捕获任意SEH或失效对象。E4C120在其外保存/恢复ci、allowhook、errorfunc，并经close/errorobject/shrink整理失败栈。两者没有新产品调用者，不先加入运行常量或声称可调用。

下一修复方向为经已核Lua公开C API建立真实嵌套C调用帧，再在统一sv_thunk_invoke owner进入宿主保护调用并回收错误栈/参数/result；需先核callback、pcall、push和context读取ABI。两层C帧目前只是候选，不是已经安全的实现。normal领域证据保留限定结论，总表共享slot/signature明确标记错误路径未修复；没有产品代码、部署或新模型调用。

## 当前关闭：PitchControl正常读取的当前消费者

`pitch-controls-current/replay-closed`复用已修复家族标签的真实原始RPC/native/file数据。原compiled source冻结哈希、SDK/adapter build→部署DLL→exact live producer相连；Point/Curve BODY、slot2 closure、descriptor完整字节及IDA边界在当前权威库重新匹配。正常组计数、完整对象到Nested的+8调整、位置int64/pitch float32及Curve tree读取保持。Point/Curve RTTI必须恰好命中一个，再保留结果handle；相同DynamicObject的wrapper引用不等于持有raw model生命周期。

完整bridge encoder/handle owners/参数解析/派发、thunk代码执行token保持。thunk只由static→对内共享intern helper，不改正文；bridge callback只增加排除flat FX输入及inclusive-arity门禁，两处完整语句/错误分支与实际helper逐token核对，七个选定getter仍为原固定0/1参。原normal diagnostic仅增加count0允许dataNULL分支，本次源文件所有Curve均非空，原非空路径等价；context/Var/borrowed-array结构、native签名及used ABI/wire值保持。闭环正常读数和owned释放，不重跑同一业务实机矩阵。

正常Curve完整native点集仍与文件float32预期精确一致；bridge因512元素/2048字节的既有合同返回resultTooLarge，不能说完整曲线已经wire传回。未新增Control mutation/pending/插值、未知子类、失效model或错误qualified-self拒绝的证明。`replay-final`停于验证器过度简化当前arity helper的期待，修正完整helper条件后通过；这是工具失败，不是host或SDK失败，原报告保留。

IDA保留旧有效注释追加当前证据并保存读回，见ida-checkpoint.json。只改C header旁注，无执行代码/产品重建部署；严格C/C++头文件及公共边界检查通过，transport只读复核同owner/inactive/无probe。静态绑定skill同步澄清Var.tag的getObject操作、五参RTTI与独立unwrap、slot2到BODY的+8调整及arity范围，未认证其其它历史案例或模型路由行为。

## 当前关闭：共用RTTI身份、签名及wrapper方向

`revalidation-20261019/rtti-current`按原PE和权威IDA核对选定模型类型描述符、官方BODY的实际cast机器码及当前C接线。Win64参数为RCX对象、EDX signed vf_delta、R8 sourceTD、R9 targetTD、caller栈+20h的int reference标志，RAX返回调整指针。wrapper cast原代码的JEFUHNTJ→MIDUYS方向正确，头文件旧注释写反，现已修正；MIDUYS是模型wrapper与普通字典共用DynamicObject，不能据此认定model/弱句柄。`PARENT_OBJECT`是历史宏名，官方getIndexInParent把自身cast到该key后读自身index provider，key不表示返回的父对象指针。

PE异常目录将dynamicCast界定为A0B4F0..A0B655，相邻函数为A0B658..A0B706；IDA旧函数错误延伸到A0B710并继承Rust类型。已按unwind边界拆分、仅为已核cast函数设Win64签名，保留旧有效注释并追加事实，保存读回；最终IDB SHA见`ida-checkpoint.json`。`static`保留修正前过宽捕获，`static-v2`及`ref-static`为当前完整函数证据，不手工改原报告。

`verify_rtti_consumers.py`从整函数机器码复算source/target/flag0，包括非易失寄存器中零值和不会到达cast的arity失败分支；破坏可达零定义的对照会拒绝。descriptor原字节/编码名、当前C来源及header/thunk全部执行token保持通过；初版解析器不认识寄存器零值/失败分支，工具失败报告保留，不是SDK或host失败。flag0只对有效对象的类型不匹配返回NULL，不保证失效RTTI/任意指针安全，原“probe不会raise”泛化注释已缩限。无产品执行代码变化或重新部署；复用既有C模型/history范围，只有只读transport复核。

同步修正现有sv2-reverse-engineering skill：file offset/RVA公式、IDA权威入口、五参dynamicCast与独立unwrap、ProductRegistry非安装清单；不改变触发条件或权限。结构/相对链接及文档中的有界反汇编命令通过；未做模型路由试验。

## 当前关闭：Automation 暂存计数的生产消费者

`revalidation-20261019/automation-private-current`核当前共享GUI setter所用 `SV_AUTO_FIELD_OVERLAY_COUNT`／`SELECTED_ORIGINAL_COUNT`／`WORKING_COUNT` 的 uint64 宽度与 `SV_AUTO_ACCESS_BYTES` 最小读跨度。完整BE39D0／BE1220／BE0E70／BE09F0原字节及IDA函数边界一致；既有overlay partial/all阶段、实际C读数、owned释放及history按原始证据重新复算，来源文件保持。当前add完整可达owner、定义验证、getter和thunk代码及used ABI与既有验收保持；`sv_live.c`其它函数变化不通过整文件相等冒充未变。

这三个计数的SDK拒绝发生在session／history和官方闭包之前；不声明官方add/remove有同一pending拒绝分支。真实pending setter未新增实机覆盖，仍限定为现有隔离测试；90h不是分配大小、并发／stale安全或完整GUI controller证明。IDA两处保留旧注释追加后保存读回。无产品实现变化、重新部署或宿主操作。

## 当前排除：安装版本 JSON 与界面清单不是独立证据

build131585，`inventory-source/installed-status-static` 的 A6B030 在 entry preferred major<=0 时把备用键格式化成 `versionLatestInstalled`；因此该 JSON 字段不能独立证明本地安装。`installed-status-producer` 的 D8AF60 在锁内复制同一 manager，D70370 生成192B显示记录，借 AFC730 查产品记录并由717550复制；显示记录+44h来自 ProductRecord+30h license_type，+48h为试用剩余天数（expired 强制-1，其余类型0）。D8A9E0 仅在 license_type!=0 且 remainingDays>=0 后按 entry fallback 进入 NOT INSTALLED 分类，未通过门禁的记录不由此路径渲染。AFC730 先按 entry key 查本地记录，再按 productId 查目录，最终可返回静态默认记录；它不是独立授权权威。

完整原函数与权威 IDA 字节一致，生产者、消费者及 owned 清理已核；注释保存读回。AA6FE0 仍先枚举 AFBE10 产品记录再检查目录，不能把物理文件扫描当作它的替代。无新的实机调用、授权缓存或认证操作；真实非空 inventory／F0 仍未验收。版本初始化还涉及本地文件／元数据路径，不作为无副作用 getter 调用。

## 当前关闭：属性／音阶原生字典消费者

`revalidation-20261019/{attributes-current,scale-current}/consumers-complete`核当前字典/owned结果headers、完整thunk、used ABI及原compiled closure指针。fixed0/1 arity guard等价、intern仅可见性改变。原属性读取/full-sparse/清空/转换/有限边界/history与音阶规范pair/有效field转换/历史关系/释放和恢复，已从原始请求/输出复算通过，位置见两域专页。音阶官方setter不新增undo、不随Note undo/redo回退。pending/detached旧C factory/scalar owner保留采集范围，不因本批接线核对升级全链。无新增public typed API/generated setScale/nested wire合同；完整原字节/bounds再核IDA、旁注保存读回和当前strict helper构建完成，没有新宿主操作或产品DLL变化。

## 当前关闭：Session／Lua 消费者适用性

`revalidation-20261019/session-current/reuse-complete`复用原`session-foundation-v1/sdk-live-v5`的实际worker C冷创建、document接线/嵌套begin、只读source/长源码、编译/运行/调用错误与释放后重建、拒绝和Lua finish。当前wrapper、guard、dispatch/observer类型/初始化、公有声明和所用ABI保持；discard仅新增精确C factory owner cleanup，在本固定无factory序列中为空表无调用。非空owner释放独立按工厂域验收，不扩称模型脚本/rollback、async/yield/并发或通用UI/undo。历史DLL以`notification-chain-v1/deployment-v1/installed-before.dll`的原owner SHA ad7ad1…7cffe5核对；没有新Frida或宿主调用。

完整原函数再次与IDA核对；`tables`核env前16槽/official observer前5槽的原始字节，不认定全表长。旁注保存读回、Lua/native-parity/transaction技能纠错及session隔离/trim负向门禁完成。复用首版误将private callback当作public声明而异常，失败保留后按真实分类修正。finish计数仅证明SDK bookkeeping；slot9两个输入、base ctor初始化observer=NULL等事实不再沿用旧skill错误。最新live reference与剩余项见PROGRESS/SESSION_STATE。

## 当前关闭：附着 Automation.removeAll

`revalidation-20261019/automation-clear/live`经当前产品bridge清空样例非空BASE，官方VOID/实际C空点集、重复空清空不新增完整history、undo/redo/undo及完整捕获模型/history0/0恢复通过；`replay-v2`独立重算原始请求/响应、GUI/加载字节、文件点集/C、历史和句柄释放。原BODY/closure/core完整字节又与IDA核对，旁注保存读回；没有新增公开C clear入口、产品DLL修改或overlay/pending保证。区间删除沿用已通过的automation-remove/product-live。最新owned参考与postflight见SESSION_STATE。

## 当前关闭：ProductRecord 授权类型字段

`SV_PRODUCT_FIELD_STATE`保留历史名字，语义修正为signed int32 `license_type`：trial1、permanent2、其它0。`revalidation-20261019/inventory-state/static`的完整消费者/文本字节，以及`replay-v1`复用完整AF7290解析器并独立核对RBP+90赋值、RBP+60复制，闭合+30位移。AFD180的Editor产品分类和AB0AF0的note-limit/CF9470的warning分类不能作为安装或激活谓词；非trial已有记录也会归入Editor class2。没有非空真实产品验收、授权缓存/网络读取或宿主调用。旁注、总表和IDA保存读回完成，执行代码保持；真实inventory及F0仍开放。

本批`inventory-source/catalogue-static`完整原AF8A70进一步排除catalogue flags：+110/+111/+112为is_trialable/show_download_button_in_editor/nonempty upgrade_to_version，非安装/激活。AFBE10以trialable且非upgrade准入catalogue-only元素，也不能作为安装目录。IDA注释与保存读回留存；voice skill的D7CA30 inventory候选残留已移除，它是selected/current Ref数组。缺真实非空宿主注册参考，故切换其它域，不重复空表、缓存或网络调查。

## 此前关闭：Voice／database 读取复用和当前写入

四typed C读取的当前实现、callback/public布局、public声明、字符串容量与所用ABI匹配原编译来源，见`voice-c-v1/current-read-reuse-complete-20261019`。原始样例文件/官方/C106读取与12个typed refusal/canary，以及legacy稀疏读取/拒绝已复算。`project-singers-v1/current-reuse-v2-20261019`核工程绑定聚合/wire owner，复用GUI-worker、容量不足输出保持和exact name membership；五个工程名字不代表安装/激活。原SDK/DLL从归档按原ownership/hash核对。

改变过的共享setter owner没有直接按旧矩阵签核。本次`revalidation-20261019/voice-current/live`通过当前worker C Track full与extra Ref sparse声学写入、两种database setter、mask选中spacing/无效UTF8的实际C拒绝、官方完整acoustic/mode字典及C descriptor读回、四轮undo-redo-undo。完整捕获模型的其它字段保持，调用者descriptor被覆盖后数据仍正确，最终释放观察句柄并原生重开字节一致副本，模型与history0/0恢复。`replay-final`独立复算原始请求/响应、GUI/加载字节、全模型/继承/history/句柄及caller覆盖；四个当前owner对象重编译与SDK archive相同。public/private wrappers、full/fields别名、mask值和validation保持；不扩大到旧完整matrix、equal、任意pending/stale/detached、原子引用或可听结果。

静态门禁完整函数再次与权威IDA/原镜像核对，追加旁注保存读回见`voice-current/ida-{gate,notes,checkpoint}.json`。读取replay前两版分别误比mutable archive、误用proof的built键；project query首版也误比mutable archive；current replay-v1误将Track wrapper归到sv_live（实在sv_cores）。失败/异常工具目录保留，最终按真实归档/argv输出/函数owner校正；未发生宿主失败或重跑业务。更新voice skill的旧placeholder描述与归档/精确ownership流程。下一步真实inventory/F0缺口，详见PROGRESS。

## 当前关闭：模型导航的当前适用性

`parent-navigation-v1/current-reuse-complete-20261019`独立重放原实际C/官方/文件指针导航：Project→Track、Track→主/额外Ref、Ref→Group、mainGroup、Mixer及Axis；正常返回指针、子对象RTTI、worker完整GUI链、索引/NULL/错误receiver拒绝和观察句柄释放保持。当前wrapper、helpers、callback struct、public声明和所用字段/签名/guard与原测试源码相同；完整callback只移除追加的Editor arm，该分支对六个固定模型操作不可达，原enum序号保持。目录固定arity、返回对象类及slot2完整字节已核。新增负向控制保证相邻可达改动和receiver条件变化不能被忽略。

`navigation-v1/current-reuse-final-20261019`复算数量/index原始结果：Project11 tracks、Track主+额外Ref、main/library Group count、C index0..10及官方Lua index1..11，GUI/worker provider两参和typed receiver保持。当前scalar callback/enum/struct/wrapper/ABI完全相同。getter返回borrow，巨大数组/guard-page/adjusted Parent和无provider边界仍仅离线，不扩称删除、任意stale或并发图变更。Note/Axis/root读取已有签核，不重复实机业务。

IDA再次核对原完整函数/表字节并保存追加旁注，见`navigation-v1/current-ida-{bytes,notes,checkpoint}-20261019.json`。初版新目录检查误把对象getter返回类要求为NULL（`parent-navigation-v1/current-reuse-final-20261019`），已按真实五类修正，失败原件保留；产品无缺陷、无重建/写入。当前只读`parent-navigation-v1/current-host-20261019.json`确认同PID/FILETIME、inactive/commits42、无probe和文件hash保持。下一步Voice/database消费者证据适用性；真实F0与installed/activated inventory仍开放。

## 当前关闭：Ref 偏移写入

`captures/revalidation-20261019/ref-offsets/static`完整核对官方两个setter BODY、slot2 invoker和Track Ref准备/提交、索引/dirty函数与原始平面镜像字节。BODY参数数目固定1，Ref RTTI后查询真实Track父对象，拒绝+618h未完成编辑；C118F0取主/额外引用索引，C10350快照，时间写signed64 +58h／音高写signed32 +60h，C0D1D0通知先于C0F780提交。提交可对额外Ref重排并把快照交给undo action；它不是Note事务链。

`ref-offsets/live`使用当前部署产品RPC→公开C setter，样例track0/ref1含23音符，时间4294967297、小数pitch2.75→2，两项各经官方/C读回和undo-redo-undo。仅目标字段改变，完整捕获模型的其它Ref/Note/名称/声库/混音/FX保持；释放观察句柄，原生重开同一副本后模型和history0/0恢复，源/副本hash不变，进程继续存活。`replay-final`独立复算原始RPC、请求/结果、GUI线程、加载字节、全捕获模型和history；重新编译wrapper及共享owner对象与当前SDK archive逐字节相同。直接C拒绝沿用离线边界；本次两个实机拒绝在wire准入，不扩称worker setter/detached/equal/reorder。

ABI旁注在`sv_layout.h`；IDA追加注释分行保存并读回，见`ref-offsets/ida-{notes,checkpoint}.json`。产品行为和DLL未修改，读取沿用已签核标量证据。下一步核Ref/Group等余下生命周期消费者的有效历史证据；真实F0与installed/activated inventory仍开放。

## 当前关闭：Playback 当前适用性

`playback-v1/current-control-reuse-final-v2-20261019`核对五个public C wrapper、read/control/依赖/session函数、callback/default布局、实际使用的ABI和五条目录；完整seek owner仅新增不可达TimeAxis删除guard及等价fixed1准入。此前暂停getter guard迁至header并重命名，其paused前缀不变，新增concrete-sample跨度只在active分支；此差异明确由后续control/head-bracket覆盖，未声称整旧helper未变。

`current-read-replay-v3-20261019`、`current-seek-replay-v2-20261019`、`current-head-replay-20261019`、`current-observer-replay-20261019`复算原实际C停止/活动读取、seek精确cache/四position/拒绝/history保持、loop0/pauseBehavior0的play/pause、document/display消费和完整恢复。归档DLL按原ownership哈希核对；当前source应用范围另由上述consumer/ABI检查限定。旧consumer状态证明不升级为逐listener entry/exit、painting或音频证明，无新live控制/构建。IDA原始完整函数及注释保存读回见`playback-v1/current-ida-{notes,checkpoint}-v2-20261019.json`；初次长单行后缀被截断的记录保留，v2分行并核对全部内容。

Ref偏移历史`sdk-offsets-live-76348-20261018T091344616957Z.json`等保留成功RPC/history轨迹，但缺对应编译来源和完整恢复证据；当前产品闭环已在上节另补，未追认旧日志为完整验收。F0真实样本与真实installed/activated inventory仍开放。

## 当前关闭：模型标量与名称

`model-scalars-v1/current-reuse-final-20261019`复用七个C标量读取的文件/官方/GUI-worker/NULL-错类型原始结果；当前函数、回调enum-union-struct、所用字段/跨度/RTTI签名和公开声明保持。bounced未序列化，仅官方/C一致。`mixer-setters-v1/current-{boolean-}reuse-final-20261019`复用五个setter：gain/pan/mute/solo的changed/equal、history、拒绝及26FX保持，bounced按官方非undo证明history不变并C恢复。

`name-setters-v1/current-{shared-}reuse-final-20261019`复用Track/main/library/shared Group名称、Unicode/空/NULL/equal/长文本、caller释放后读取、history及全部捕获内容恢复；库UUID有文件预期，main UUID按加载后的官方/C状态。当前wrapper/读取/FLS/session/defaults保持，common owner只删除对固定receiver不可达的Playback/TimeAxis分支及Mixer的Group跨度分支后完全一致；旧exact arity与当前fixed1 inclusive准入等价，表/slot2不变。新增负向控制保证临近无关分支的可达修改不会被归一丢弃，receiver条件改变会拒绝。

共享String/self机制复用当前Note签核，无新模型写入/新hooks/新产品构建；本批不宣称直接core/原子/任意pending-stale/音频。原始完整函数字节与对应IDA字节再次核对，保存读回见`model-scalars-v1/current-ida-{notes,checkpoint}-20261019.json`。下一步Ref偏移写入/Playback等域；F0真实样本与真实installed/activated inventory仍开放。

## 当前关闭：Note 标量与读取

实际当前C裸小数pitch和组内Unicode lyrics、官方/C读回、session、undo/redo/undo、非法pitch及全部捕获模型/history0/0恢复通过，见`note-collection-setters-v1/scalar-live-v2-20261019`与`scalar-replay-v2-20261019`。七字段读取按完整样例文件核对；旧effective pitch/time快照、worker/类型拒绝及文本读取分别由`note-read-boundary-v1/current-replay-20261019`、`note-time-v1/current-replay-v2-20261019`、`note-text-v1/current-replay-20261019`重算。

`note-{numeric,text}-setters-v1/current-reuse-final-v2-20261019`签核当前相关wrapper、读取回调/enum/struct、常量、签名、FLS和固定1参目录→已核slot2；旧编译源码hash及原始数值/文本C矩阵重算通过。shared owner新增的其它域分支对默认Note输入不可达；invoker仅迁移至同寄存器指针ABI，未使用返回值，wrapper常量intern调用的变化单列并由当前C代表验证。旧pending/notify/String atomic观察保留原构建时点，不宣称整owner未变、当前新原子追踪或任意detached/stale/reorder/极值/渲染保证。

原始与loaded完整ABI范围重新核对；layout/总表同步，IDA五个setter BODY追加注释保存读回见`scalar-ida-notes-20261019.json`与`scalar-ida-checkpoint-20261019.json`。产品行为及DLL未改。当前接续以SESSION_STATE.md首节为准；模型标量/名称等域未签核项、真实F0及inventory继续开放。

## 当前关闭：Track 创建与挂接

当前生产RPC→公开C的Track创建/Project挂接、Unicode名称、C及官方读回、undo/redo/undo、完整model/history0/0恢复通过；输入类型拒绝在C工厂前生效。`object-creation-v1/current-product-replay-final-20261019`独立重放，未作新直接worker工厂或单原子ownership追踪。main-ref按`current-main-ref-reuse-20261019`复用旧实际C：相关helpers/常量/固定参数保持，attachment仅owner函数改名且main_ref分支跳过该清理；不把旧其它案例扩称当前全类型/拓扑。

ABI旁注、总表与IDA已同步并保存读回，产品DLL保持。当前reference为本批current-product-live报告，ownership仍TimeAxis部署PID78672；具体恢复状态见SESSION_STATE.md当前接续。下一步处理Note数值/文本和模型标量的有效证据适用性；F0真实数据、真实installed/activated inventory仍阻塞。


## 当前关闭：Note 工厂与集合 CRUD

当前部署产品的实际C Note创建/配置/排序增删、读回、undo/redo/undo、隐式/显式session及attached/index==count拒绝通过；完整样例读取与文件预期相符。`note-collection-setters-v1/current-replay-complete-20261019`独立重算原始输出/RPC，并验收单独的`current-cleanup-20261019`内部reopen后完整模型与history0/0 clean。第一次代表运行留下redo的事实保留；未来representative清理自动重开副本。直接读取别名共用已验owner；构造/集合核心仅静态加间接C，不冒充直接ABI追踪或任意pending/stale/equal-key证明。

当前sv_track/C++ owner与实际SDK archive对象相同，产品DLL保持；IDA注释保存读回、工具/边界检查通过。当前ownership仍TimeAxis部署PID78672，最新reference为本批current-cleanup报告，最新只读状态current-host-after-20261019。详细链见SESSION_STATE.md当前接续。下一步核对Track泛化工厂的创建/挂接；F0真实数据和真实inventory阻塞仍开放。


## 2026-10-19 当前接续：Project/editor 七个读取签核

`root-reuse/reads-v5/report.json`复用原始root-reads-v1实际C GUI/worker结果与官方RPC、样例独立时长预期、NULL/wrong-type拒绝及ASCII/Unicode文件名保留：工程/编辑器/Playback根、当前Track/Ref、fileName、duration七个公开读取已限定通过。时长取42个Ref实际clip/last-note/audio结束，音频转换容差1blick；不把朴素最大note end当工程总时长。

验证器扩展现owner的--historical模式：核对旧冻结源码hash，当前相关函数tokens、回调struct/enum、常量/host签名、FLS owner、公开声明及七条闭包地址/0参目录；重核完整原始函数字节和表。root_read_main后来有cold wiring修复，不能直接复用旧版；本次采用session-foundation-v1后续编译源码与两次GUI环境重建事件，明确区分。未重放旧Frida探针，也未新增实机业务或复制整套源码。历史PID/IDB hash不要求等于当前值；当前宿主由独立只读观察`root-reuse/host-after.json`核实；`root-reuse/current-object/report.json`重编译当前sv_access/sv_cores并与实际SDK archive对象逐字节一致，产品DLL保持。

范围不包括宿主启动、多窗口、已删除model/view的生命周期、任意errored session或discard、选择setter及其它Project增删改。布局旁注/验收总表同步，七个读取无需再跑相同样例。F0真实DOUBLE/VOID与installed/activated inventory仍保持前一批阻塞；下一步进入Project/Track/Note正常CRUD和共用session/history边界的当前适用证据复用。ownership/reference仍TimeAxis部署/cause-live；没有模型修改或新部署，目标active。


## 2026-10-19 当前接续：F0 前置失败与当前声库注册阻塞

`computed-pitch/cause-live/report.json`只读GUI采集：42个Ref缓存均存在，518个记录+A8=2、+AC=0；同一宿主数据库manager在已核WinAPI锁内读取count=0，前后header一致。完整捕获模型/history、源及副本hash保持，session inactive、remote pending=false，最新进程观察`cause-host-after.json`通过。它证明当前官方descriptor lookup不能解析样例声库；**不是安装数量0、激活失效结论，也不能唯一解释每次历史state2转移。** 真实DOUBLE/VOID数据仍未验收。

静态完整函数字节链：`scheduler-context-static`的ACD7A0要求每个record+A8==1，2进入terminal分支；AD18F0是656B构造器而非refresh接口。`prerequisite-job-static`的B37460以effective descriptor的7 owned Strings调用70AFD0，只有解析到相应backend才可能取得job+264 engine。`prerequisite-run-static`的B359F0在engine缺失且database name非空时置A8=2，其它错误也可置2；`prerequisite-copy-static`的B32BD0复制A8/AC。旧manager完整原始字节及当前loaded bytes核对：AB0C50遍历manager+10/+1C，count0使普通与fallback lookup都无结果。仅静态分析与持锁只读，没有调用计算/构造/descriptor setter或操作授权缓存。

新增诊断复用现inventory reader的header-only模式，跳过条目/registry/文件扫描。helper严格编译、实际采集及现有positive/malformed inventory隔离回归通过。layout只增未被产品使用的A8定义；`cause-product-equivalence.json`证明其余定义保持、当前C++ shared owner与实际SDK archive对象逐字节相同；产品DLL未重建部署。IDA追加注释保存并读回，见`cause-ida-notes.json`／`cause-ida-checkpoint.json`。当前ownership仍`timeaxis-final/deployment/report.json` PID78672／FILETIME134369063356404978，DLL2fed43…ea0b0，继续live前重新核实。

下一步转向公开Project/editor读取与共用session边界的有效证据复用；不重复空manager实验。真实installed/activated inventory和F0数据保留阻塞，目标active。


**2026-10-19：计算音高未就绪缩小到state门禁，数据验收仍开放。** `computed-pitch/readiness-static`完整字节确认B33570按track/main0/extra+1查document+28E0嵌套borrowed缓存；BC7670在cache缺失或+20数组/+2C计数中任一record+AC!=1时返回[]。`readiness-live`只读GUI观察42Ref缓存都存在，518记录全state0，逐Ref数量匹配独立文件note实例；完整捕获模型/history与文件保持。因此排除当前采集的cache缺失，定位官方NOT_READY直接分支，但没有state0根因或声库安装/激活结论。`readiness-callers`静态ACB010匹配结果后置1，ACBDB0从操作上下文写state并复制72B操作入队；不当作可直接调用的公共recompute接口。产品DLL保持，诊断构建／实机通过、IDA保存读回；真实DOUBLE/VOID数据和inventory继续开放。

**2026-10-19：TimeAxis最后标记保护与当前产品验收完成。** `timeaxis-final/static`完整原始字节确认C07380/C06DD0无最后项保护；C072D0/C07A10空列表返回NULL，官方BA3080/BA3550直接传给BCDE00/BCE160解引用。C714B0/C6D980菜单禁删原点；C07D00/C07E30空tempo转换的120BPM回退不适用于mark-at。新增C shared GUI保护在session/history之前拒绝唯一存在键，NOT_READY且不补假标记；absent key仍官方成功no-op。generic Lua bridge保留原生风险，未故意重放删空。

`timeaxis-final/reads-reuse`和`timeaxis-crud-v1/reuse-{live,extension}-20261019`核对冻结来源、当前读写消费者tokens、相关布局及等价目录后，独立复用旧正常读取／CRUD／原点重插／重复键和history。历史身份与当前构建分开，不要求无关源码或当前PID等于旧采集；shared owner改变由当前live补验。`timeaxis-final/live/report.json`真实导出C两域最后键隐式/显式拒绝、absent no-op、普通新增删除与undo/redo通过；新增值与文件独立预期相符，重开后捕获tracks/axis和clean history恢复，文件不变、pending=false。SDK完整构建/native及adapter通过，首轮过时stub预期失败保留，IDA注释保存读回。当前ownership PID78672/FILETIME134369063356404978，见本批deployment/host-after。范围不含任意整数极值／非整除分母／视觉或音频证明。

**2026-10-19：最后歌声轨删除定案为宿主限制，保护合同已核。** `track-final-contract/static`通过完整原始字节确认官方Delete Track菜单对vocal目标要求vocalCount>1，C7A040回调直接调用原BEF3E0，无补轨分支。先前Lua的fatal失败保留；SDK既有NOT_READY保护不宣称零歌声轨成功，等待也不会改变结构性条件。`boundary-reuse-20261019-v5`核对当前九个删除函数tokens、等价目录入口与固定arity，独立复算旧native普通删除/history及single/mixed保护拒绝；当前Track对象与已部署来源SDK archive相同。不重跑已完成业务，不修改宿主二进制；所有UI命令或零轨成功未证明。验证器helper来源改为当时冻结副本，避免维护后哈希误拒绝旧证据，旧失败保留。完整目标仍有真实F0、安装激活inventory及总表未签核域。


**2026-10-19：公开完整 FX v2 写入完成。** 新增`sv_mixer_set_fx_params_v2`，以完整getter结构替代无法无损映射的legacy合同；官方arity1／VOID、借用树和事务证据复用并新核对BODY／slot2／table字节。私有输入树由产品／诊断共用，C范围拒绝与精确float32端点回写、shared GUI/type/pending/session/history owner接线完成。`captures/revalidation-20261019/fx-public/live/report.json`真实导出C完整改值／stored端点／equal回写、官方/C读回、undo/redo/undo、显式／隐式session和拒绝通过，样例内部重开恢复完整捕获模型／clean history；源／副本未改。SDK全量／mock／native与adapter构建通过，IDA注释保存读回，最新ownership PID71656／FILETIME134369048436366803，见deployment及host-after。旧结构保留ABI但live拒绝；mock不建模v2，flat RPC不支持该嵌套输入并明确拒绝。可听DSP、任意stale/pending未证明。唯一轨删除、真实F0数据、真实installed/activated inventory及其余总表项仍未完成。


> **当前进度与待办：[PROGRESS.md](PROGRESS.md)，逐项范围：[SDK_ACCEPTANCE.md](SDK_ACCEPTANCE.md)。** 2026-10-19：Automation.remove 修正已部署，C／bridge／legacy 产品删除及history／恢复通过。计算音高C已接入官方路径，静态、离线和实际C未就绪／拒绝通过；真实发声数据验收未完成。下文按各批采集时点保留。

**2026-10-19：Automation.clone所有权与base-only语义核验通过。** 前一HEADae4f9c4。automation-clone-v1经IDA fresh registration/table/closure/BODY及copy/ownership静态77检查、56唯一loaded gates，确认arity0的owned Automation OBJECT合同，不是raw pointer clone。普通样例7条非空曲线84点加1条空主组曲线，独立2530检查：16operation/32个两代clone、336实际C clone点、704源/clone标量匹配file/精度oracle，provider0、typed raw/树头/root独立，逆序native cleanup返回0且SDK slot清零，sourceBefore/After相同。真实partial2/all4选择、两次原值相对shift、commit/undo/redo/undo的16phase，原有源状态独立4099检查，clone独立19250检查：20operation/40clone、124clone点/136source点/8960标量。clone只深复制base，selected/original/working为空；6个clone为空而source working4，1206项clone标量区别于source但符合base-only oracle。2commit/4undo/2redo及两次原生样例重载恢复完整已采集model/current/history/file投影，history0/0 clean，源/副本字节不变。first-live-v2为297独立检查，首轮误比较clone地址的失败保留并以289检查确认原生读取/释放和源状态；普通32加临时40共72clone，首轮及首例重试另有8个。layout旁注，无新运行时定义/签名、无公共C clone API或重复mapping。8IDA追加旧文后保存读回，IDB SHA96b354277d7ec334734d1a3f1a399d50a1dc9188fbbc3ad69f81012b7eb65428。helper-v2冻结15依赖编译并用于全部实机，默认legacy14依赖另编译通过。product-v1/compare54检查复用13产品消费者完整汇编/native/guard，源字节/layout tokens/全部产品哈希保持；本批无产品重建部署或新跑完整产品回归。inventory17源/523定义/182VA/71指针词法命中、owner外数字地址0/字节不符0，不等于全部ABI通过。最终PID64984/FILETIME134368819959163195 inactive/commits215（起始179，失败后181、首例重试后183、普通矩阵后199；bookkeeping不是undo action数），无probe/10s存活、source/copy/adapter保持。owner factory-arity-v1/deployment-v1/report.json，最新reference本批transient-live-v1/report.json。static-v1范围重复、helper-v1 Werror、生成器过宽替换、first-live-v1控制器地址比较、transient-replay-v1错误history断言均留存，修正后独立复算，不改写失败或重跑已完成实机。mode0/1、非空suffix/metadata、任意树/大点集、clone后增删改/附着、bridge.clone、无效self/arity/OOM、逐atomic/free/完整lifetime/observer/audio未覆盖。继续剩余读取与真实CRUD，完整goal active。详见docs/AUTOMATION_CLONE_REVALIDATION.md。

**2026-10-19：move边界与邻接处理核验通过。** 前一HEADab106e2。note-move-boundaries-v1重新捕获moveBFA7F0/callerBF71F0/pitchBEA770/saved-end766650/collection70EA10；static-replay-v2为25检查/64loaded gates，原始指令确认delta=max(request,-(min saved onset+Ref offset))，312B originals相对time/pitch写入且无pitch clamp；仅准入结果0..127。原样例track6/ref1零偏移12Note与track8/ref2 offset22546009892共享13Note/ref1别名，不改偏好/grid/Ref/fixture。helper-v1只读准入四native终态/21RPC/446检查、独立640；helper-v2加调用前placement1门禁，18依赖编译后用于修改。首例四终态/25RPC/603、独立1806后执行八场景完整矩阵。完整live18native终态/109RPC/2020检查、独立14328：64phase/16move/2698方法/776Note，2328official+2328实际C标量及880alias记录/2640C值匹配file/整数位移/区间oracle。35active clones隐藏20onset/12pitch/8duration差异；4origin clamp、2offset-sensitive times、4negative canonical/2visible local onset、7合法pitch0/127记录。左右floor只剩16/32blick仍保留44100000，共8canonical记录，允许残留重叠而非公共setter clamp。8commit/16undo/8redo每case一事务，邻居与所选一起恢复；8native样例重载后完整已采集model/current/history/文件投影恢复、history0/0 clean。layout旁注，无新运行时定义/签名；8IDA保留旧文追加并保存读回，IDB SHAfd63c520a70d3ffabfecd86ca6669e91a6f19cd1edf8c59347065fb256f15016。product-v1/compare54检查复用13消费者完整汇编/native/guard，源字节/layout tokens/全部产品哈希保持，本批无产品重建部署或新跑完整产品回归。PID64984/FILETIME134368819959163195 inactive/commits150→152→155→179（模型history已清）、无probe/10s存活、source/copy保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。inventory17源/523定义/182VA/71指针词法命中、owner外数字地址0/字节不符0不等于全ABI通过。static-v1复算器floor hex/指令形态错误、generator文案重复断言、过早admission-replay-v1读未终态报告三工具失败原件保留；后者未保存当时可变报告完整字节，不能声称失败输入可逐字重放，终态后离线v2通过且未重跑实机。invalid resulting pitch/disabled placement/方向反转/任意重叠拓扑重排/完整UI/逐free/observer/重绘/audio未覆盖；完整CRUD与ABI goal active，继续剩余读取及真实路径。详见docs/NOTE_MOVE_BOUNDARIES_REVALIDATION.md。

**2026-10-19：flag1 prepare与零时值originals核验通过。** 前一HEAD82119e8。note-prepare-clear-v1继续真实flag1 prepare/resize；IDA fresh prepareBFAE90/UI callerD08860/controllerBF7150，static20检查/64loaded gates确认先undo快照再清canonical duration0，之后312B originals复制。两组原样例（track6/ref1零偏移12Note，track8/ref2非对齐22546009892共享13Note及ref1别名），真实grid8/snap1，无Ref/grid/settings setter或文件补丁。只读admission四native终态/21RPC/444检查、独立640；首案例四终态/25RPC/601、独立1797后进八场景矩阵。完整live18终态/109RPC/2018检查，独立15424：64phase/2774方法/16resize/800Note，2400official+2400实际C标量，1216alias记录/3648C值匹配file/清零/整数snap oracle。10prepared canonical duration0、70originals记录0而38active typed clones/saved time仍文件正值；8onset/38duration差异符合getter读取快照。右resize由0开始，左保留清零后原始end即onset；18time区别offset0。8commit/16undo/8redo每case一事务，所选及邻居一起恢复；8native样例重载后完整已采集model/current/history/文件投影恢复、history0/0 clean。originals缓存只跟踪至重载前undo/redo/restored，未证明跨重载缓存寿命。layout旁注，无新运行时定义/签名；11IDA追加保存读回，v1一处缓存范围措辞过宽，v2仅修正本批后缀并保留原记录，最终IDB SHAda346c6d64b369530781cb348ce40cf08ab50b61d18d15b461c90b6efb032a3e。helper18冻结依赖重新编译并实机通过；product-v1/compare54检查复用13消费者完整汇编/native/guard，源字节/layout tokens/所有产品哈希保持，本批无产品重建部署或新跑完整产品回归。PID64984/FILETIME134368819959163195 inactive/commits121→123→126→150（模型history已清）、无probe/10s存活、source/copy保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。inventory-v2为17源/523定义/182VA/71指针词法命中、owner外数字地址0/字节不符0不等于全ABI通过。failure-only原生零像素resize清理分支未触发/未核验，所有正常case normalizedCleanup=false。UI caller仅静态right flag1，两left为直接core组合；公共零时值setter/完整UI新建/其它grid和settings/任意offset极值/逐free/observer/重绘/audio未覆盖。继续剩余分支与读取缺口，完整goal active。详见docs/NOTE_PREPARE_CLEAR_REVALIDATION.md。

**2026-10-19：非零引用偏移resize核验通过。** 前一HEAD914d37d。note-resize-reference-v1直接使用原样例track8/ref2非对齐offset22546009892的13Note共享组与track0/ref2 offset26107200000首音符local0的23Note组；无Ref/grid setter、源/副本补丁或新fixture。IDA fresh getTimeOffset BODY BAE990/closureB8D3B0/table14159C378，static-replay-v1为15检查/64loaded gates。先admission-live-v1四native终态/21RPC/443检查，独立794：36Note/108official+108实际C值、49alias记录/147C值、3真实Ref偏移匹配文件且resize0/history clean。live-v1八场景18native终态/109RPC/1982检查，独立17650：64phase/16resize/3113方法/912Note，2736official+2736实际C标量、1640alias记录/4920C值匹配独立file/pixel/global snap oracle。36time区别强制offset0；先加offset全局吸附再减回，非对齐minimum左右为55009892/121390108而非一个local网格单位。工程起点0允许local负值，4canonical负记录/2commit-redo可见，快照前仍原值。12onset/24duration差异、34active typed clones与pending相符，8commit/16undo/8redo单事务恢复所选及邻居；每场景native样例重载后完整已采集model/current/history和文件投影恢复、history0/0 clean。layout旁注，无新运行时定义/签名；9IDA追加保存读回，IDB SHA9118cd667737bf0ec2334a74cbd194bd658e0f96ee1922b0d64f216b0dbc582f。helper冻结18依赖构建及实机通过；product-v1为54检查确认13产品源字节/layout tokens与上一里程碑一致，复用其完整汇编/native/guards，全部产品哈希保持，本轮无产品重建部署或新跑完整回归。PID64984/FILETIME134368819959163195 inactive/commits121（初始95，准入后97；模型history已清）无probe/10s存活，source/copy保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。首轮只读审计输出父目录缺失未产生v1 JSON，目录建立后host-before-v2通过，失败说明保留。inventory17源/523定义/182VA/71指针词法命中，owner外数字地址0/字节不符0不等于全ABI通过。flag1/其它grid与settings/任意offset极值/完整GUI/逐free/observer/重绘/audio未覆盖；完整goal active，继续剩余分支与读取缺口。详见docs/NOTE_RESIZE_REFERENCE_REVALIDATION.md。

**2026-10-19：resize与相邻音符实机核验通过。** 前一HEADa13a4b4。note-selection-resize-v1在已通过真实grid/snap读取上核验实际resize。edge-static-v1捕获snapshot-aware end槽3及32B time表，独立v2为17检查/64loaded gates；v1误manifest键、helper-write-v1 Werror排版失败均保留且未调用宿主，唯一修改helper为v2。首轮write-first-v1独立1555/v2加强1556检查通过后进入主矩阵；write-live-v1八场景17native终态/105RPC/1822检查，独立12195；左右adjacent-limit各3native终态/21RPC/423检查，独立各1557。十个不同场景合计80phase/20resize/3332官方方法/960Note记录，2880official+2880实际C标量匹配独立file/pixel/signed snap oracle。真实grid8/snap1、enabled overlapless、flag0/实际Ref(offset0)；左右邻居裁剪、空隙、所选最小时值、绝对起点0、邻居端点限制、单/双选分支均通过，第二delta基于originals而不累加。16onset/32duration canonical差异在commit前由snapshot隐藏，44active typed clones/8adjacent阶段与pending选择N+邻居1匹配，commit清零。10commit/20undo/10redo每场景单事务，邻居与所选一起恢复；每场景原生样例重开后完整已采集model/current/history及文件投影恢复、history0/0 clean。layout集中3新定义并旁注；13IDA注释最终v2保存读回，SHA b9b03ae724db7375ce44d53a4f0dea11fd5abc3b8166581a7de8c023e1da6f79。v1三新增注释截短失败留存，v2保留全部旧注释并分行/精简数据注释。13产品消费者旧新layout完整汇编一致，本批完整native regressions/guards通过，无产品重建部署。PID64984/FILETIME134368819959163195 inactive/commits95（初始62，含首轮session完成，模型history已清），无probe/10s存活，source/copy/全部product保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批write-right-limit-v1/report.json。inventory17源/523定义/182VA/71指针词法命中，owner外数字地址0/字节不符0不等于全ABI通过。flag1/其它grid与settings/非零Ref偏移/固定floor以下比较/完整UI/逐free/observer/重绘/audio未覆盖；私有UI clamp不等于公共C setter可静默clamp。下一项非零引用偏移等输入范围和剩余读取缺口，完整goal active。详见docs/NOTE_RESIZE_REVALIDATION.md。

**2026-10-19：resize真实输入与snap读取通过。** 前一HEAD73d2330。note-selection-resize-v1完成真实grid/两项Editor设置/snap只读准入；resize和adjacent修改仍STATIC ONLY。static-v1为13完整函数/2原始描述符，static-replay-v2为85检查；grid-static-v1另2构造函数/14RTTI范围，grid-static-replay-v1为48检查。read-live-v1/v2正常terminal/unload但status−5，v2定位探针误要求editor+B8为base vptr14158DD58；实际派生vptr1415A23C0，真实owner构造与RTTI偏移零基类独立确认，失败证据保留且无snap/resize调用。helper-read-v4下read-live-v3四native终态/23RPC/405检查，read-replay-v1独立213检查：实际scale1.3307823129251702e-7/division8/snap1/automatic8/minimum44100000；42snap结果与独立divmod算法一致，6负输入、18左/15右minimum调整、24结果区别输入。只查原始overlaplessPlacement/Resizing描述符均AL1，singleton指针一致；无设置写入，行为含义仍待真实模型印证。正常UI edge准备flag0，另一分支flag1先清canonical duration再复制originals，不能视为通用resize准备。完整model/current/history/file投影保持，history0/0 clean，session inactive/commits62不变。layout集中16新定义及5有效签名并旁注；15IDA追加保存读回，IDB SHA3d3756dd9937b65ab7fedf759eca8fe50032ee909fb300ba7924cce6587e101a。13产品消费者旧新layout完整汇编一致，本批完整native regressions/guards通过，无产品重建部署。PID64984/FILETIME134368819959163195无残留probe/10s存活，source/copy/全部product哈希保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批read-live-v3/report.json。inventory17源/520定义/181VA/71指针词法命中，owner外数字地址0/字节不符0不等于全ABI通过。disabled/FF01/其它zoom与division/odd quantum及resize差异duration/adjacent trim/undo-redo/完整UI/逐free/重绘/audio未覆盖。下一项真实Ref/grid+flag0左右resize及恢复，完整goal active。详见docs/NOTE_RESIZE_READS_REVALIDATION.md。

**2026-10-19：Note选择差异临时态与原生事务通过。** 前一HEADe782884。note-selection-transient-v1静态39完整函数/11表、84检查/50immutable ranges；live-v1五native终态/33RPC/622控制器检查，replay-v2独立3088：原样例12Note组中source-defined单Note3/双Note3,11，16GUI phase/667方法调用/192Note记录，576official+576实际C值。2原生flag0 prepare/4move(+16/+1再+32/+2)/2commit/4undo/2redo，第二move相对原值不累加。6canonical onset/pitch与C/official snapshot可见值不同，commit才露新值，真实history0/0->1/1 dirty->1/0 clean->1/1->1/0；两Note一次undo一起恢复。9active typed clone/保存time记录、Note pending0/N/N/0、6official unfinishedtrue；child/track counters与adjacent指针始终0，Automation保持。独立originals数组312B stride与rawNote/clone分离，commit/undo及native样例重载后缓存count仍可1/2，不能据count推pending；pair selected实证保留上一场景1副本。helper1/2只构建未实机，v3移除cache必须空的过强guard再调用；静态v1误ADD/LEA及寄存器期望失败原件保留无错误ABI调用。replay-v1/v2均3088，v2允许合法初始inactive cache。两次native样例重开后完整model/current/history恢复，history0/0。layout集中新签名/5字段定义并旁注，39IDA追加保存读回，IDB SHA3b5f0ec943c2d616b7db45e06f07e86a0eb8ecc22f579358edcd628f1a0dbd41。13产品消费者旧新layout完整汇编一致，本批完整native regressions/guards通过，无产品构建部署。PID64984/FILETIME134368819959163195 inactive/commits62（初始56），无probe/10s存活，source/copy/全部product保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。inventory17源/504定义/173VA/66指针词法命中，owner外数字地址0/字节不符0不等于全ABI通过。flag1 resize/差异duration/负clamp/adjacent trim/完整GUI controller/逐free/observer/重绘/audio未覆盖，完整goal active。详见docs/NOTE_SELECTION_TRANSIENT_REVALIDATION.md。

**2026-10-19：选择状态原生读取与BOOL语义通过。** 前一HEAD236ea2a。selection-reads-v1静态35完整函数/13表、115检查/57immutable ranges；live-v2三native终态/21RPC/434控制器检查，replay-v2独立618检查：15GUI phase、89selection调用、30真实ARRAY getter，Note0/2/重复/取消/clear及point2/4→3/mixed通过。官方OBJECT raw=editor+C8/主表14159D2A8，Note wrapper/原生数组/实际C值与样例12Note文件一致，point ParamID8/空suffix键与原样例4点一致，weak Ref实际解析通过。unselectNote/clearNotes/clearAll为BOOL，表示是否提交编辑；本批false但选择实际改变。no-shift Automation stage使official unfinished=true，commit清pending并记录history1/1 dirty，实际undo1/0 clean；commit通知还清空点选择，不能假设保留。live-v1/replay-v1(618)保留为部分通过：旧points4/3标签实际2→2；helper-v3显式重选4后live-v2实际4→3。helper-v1 Werror缩进失败未调用宿主，原件保留。两轮共6native终态/42RPC、178selection调用；各自导航恢复、owner清理、session finish和native样例重开，完整model/current/history恢复，history0/0。layout相关ABI旁注及35IDA追加保存读回，IDB SHA93c9b793b0b1e8f585e8e5c47654903cee1c92acbd8661df0ecf4c6e81f9c1f7。13产品消费者+layout与236ea2a代码tokens一致，复用其汇编等价，本批完整native regressions/guards见checks-v1，无产品构建部署。PID64984/FILETIME134368819959163195 inactive/commits56（初始50），无probe/10s存活，source/copy/全部product保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v2/report.json。inventory17源/499定义/173VA/63指针词法命中，owner外数字地址0/字节不符0不等于全ABI通过。任意拒绝/Note与pitch pending/其它选择内容/缺失set分配/完整GUI controller/逐free/重绘/audio未覆盖；完整goal active。详见docs/SELECTION_READS_REVALIDATION.md。

**2026-10-19：Automation差异working读取与真实history通过。** 前一HEAD00e912c。automation-transient-v1静态43检查/14完整函数/37immutable ranges，live-v1六native终态/39RPC/3584控制器检查，replay-v1独立4098检查。新native无hook诊断在GUI上对原样例4点mouthOpening做partial2/all4键、+16/+0.125及+32/+0.25两次shift；16phase四树完全匹配纯文件预期，第二次相对original不累加。1792标量IEEE值/48范围/16实际C点集及mode String owner通过。全选base0的3临时阶段getAllPoints/getPoints返回空，working4仍被标量优先读取，保留官方区别。2stage/4shift/2commit、实际4undo/2redo，history0/0->1/1 dirty->1/0 clean->1/1->1/0；两次native sample reload后完整model/current/history等于baseline、history0/0。key借用buffer/header逐字节保持，签名集中layout(stage curve*,borrowed16B header*;shift curve*,int64 RDX,float XMM2;commit curve*,returns ignored)。14IDA追加保存读回，IDB SHA 5158f9741e7965f1950508c794b4cbb05b7f63a6f639b84572e3aee7c6693233。13产品消费者旧新layout汇编一致，本批完整native regressions/guards通过，无产品部署。PID64984/FILETIME134368819959163195 inactive/commits50（初始44；session完成计数与模型history区分），无probe/10s存活，source/copy/全部product保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。非完整GUI controller/parent pending路径，碰撞/clamp/坏键/working vector/巨大值/逐free/observer/audio未测；下一项剩余消费者与读取矩阵，完整goal active。

**2026-10-19：Automation实际linear／cosine读取通过。** 前一HEAD0e90e15。automation-modes-v1静态30检查/28immutable ranges，live-v1十二native终态/912RPC/7552控制器检查，replay-v2独立10135检查。样例只有cubic，本批新建缩小linear/cosine读取fixture，保留43原音符/30点/原ref及voice，各测4/25/1/0点曲线；362查询、1448native/724bridge scalar与纯文件SS/SD oracle逐位一致含零符号，57cosine位置区别forcedlinear。原始pi字节为3.1415926535，非math.pi；float32 ratio后double cosine/weight再float32 lerp。实际field0/1及16native mode String/8bridge mode、40handle释放通过。v1独立10129有效初版保留，v2补每个加载composition独立文件投影/clean history。两测试文件只改组成范围和mode，Notes/points/ref/voice及项目metadata源字段独立验证不变；native project-open最后恢复原字节一致副本，完整model/current/history与baseline相同。PID64984/FILETIME134368819959163195 inactive/commits44（初始41；读取session完成增加3，模型history0/0、stamp不变）无probe/10s存活，source/copy/全部product保持；owner仍factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。5条IDA追加保存读回，IDB SHA 37ee6cd85448b7f8c8f099cc8030ba4f7f63cfc9680a8330d14b389ceeeb8fe7。产品仅旁注，13消费者+layout与0e90e15 tokens一致并复用原汇编与0e90e15完整native/guards通过日志，本批无新产品编译部署。无运行时mode setter/undo、mode1 vector、working/selected差异态、巨大值/逐free/observer/audio证明，下一项临时编辑读取与剩余消费者；完整goal active。

**2026-10-19：Automation数组读取及整数借用输入通过。** 前一HEADd9ebdde。automation-vectors-v1静态37检查/32immutable ranges，live-v1十native终态/191RPC/43980控制器检查，replay-v2独立64237检查。全8curve/84源点，empty/one/all/reverse/duplicates/513六批，192native vector/20648值及192官方Lua table/20648值逐位匹配纯文件oracle和留存scalar响应；96真实RTTI admission，借用INT64输入清理后字节保持，真正返回owner/storage分离并释放。32bridge ARRAY输入-32602归类wire限制，40handle释放。static-replay-v1误要求直接call[tag60]、helper-v1无效错误枚举编译失败原件保留，未误试宿主ABI。7条IDA追加保存读回，IDB SHA 8e7562a556ece541165a19fb3173fddac06bfa6e1dd10dc1b4373dc77b442ae0。完整native regressions/guards通过，13产品消费者+layout与d9ebdde代码tokens相同并复用其汇编证据，产品未重建部署。模型/history/source/copy/全部product保持；PID64984/FILETIME134368819959163195 inactive/commits41（8个owned Lua session完成回调从33递增；实际model history始终0/0、stamp不变）无probe/10s存活，owner仍factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。cosine/working/混合嵌套owner/逃逸/巨大值/逐free/observer/audio未覆盖，完整ABI目标active。

**2026-10-19：Automation标量点间插值逐位通过。** automation-interpolation-v1/static-v4为9完整函数/3闭包表+定义DATA/11常量，static-replay-v2为53；纠正BE4CD0实际float32(Automation*,int64,int32 mode/R8D)，IDA旧2参__rust改三参保存读回。501位置/8曲线/84源点，10native终态/1169RPC，独立10656检查：2004native及1002bridge scalar与文件/SS-SD舍入oracle逐位相同，216位置区分cubic/linear，端点/单点/空默认0/16mode String通过，40handle释放。模型/history保持clean，PID64984 inactive/commits33无probe/10s存活，source/copy/product不变。9注释保存读回、13消费者汇编一致、完整回归/guard通过。IDA缺Capstone及首轮错误准入mutable String记录失败保留，未执行业务；v2为23immutable范围，DATA独立按key读。ARRAY/cosine/working/巨大值/observer/audio未测，下一项vector读取，完整goal active。详见docs/AUTOMATION_INTERPOLATION_REVALIDATION.md。

**2026-10-19：Automation闭区间读取已实机核验。** automation-ranges-v1/static-v1为6完整函数/3表、static-replay-v2为25检查；BODY BB8110/表14159B258/闭包B8B620，2参数tag+18转signed int64，end=max(begin,end)，BE48C0闭区间。8曲线含全部7非空/84源点和1空，13case/curve，10native终态/263RPC，独立1732检查：208native/104bridge ranges、8bridge full、16实际C完整点集（168点）精确匹配文件。40handle释放，模型/history保持clean，source/copy/product保持，PID64984 inactive/commits33无probe/10s存活。6条IDA保存读回；产品14文件token与428f8c5相同，完整回归/guard见checks-v1。v1复算误计cleanup call及helper缩进Werror失败保留；未测selected overlay/任意tag/巨大值/插值/observer/audio。下一项Automation.get点间插值及剩余消费者，完整goal active；详见docs/AUTOMATION_RANGES_REVALIDATION.md。

**2026-10-19：Control差异临时态与实际历史已核验。** control-transient-v1静态3完整函数/2主表，58检查；10native终态/53RPC，独立331检查及16getter记录。Point/Curve完整槽12接收6float，先prepare，再矩阵+16/+1和+32/+2，canonical/official读取新值、同一clone保持文件原值，第二次不累加；208相对点精确保持。2prepare/4transform/2commit/4undo/2redo，完整模型/history及native reopen clean恢复。源副本产品保持，PID64984 inactive/commits33无probe/10s存活；9条IDA保存读回，13产品消费者汇编一致。静态v1的str/Path工具错误保留，v2通过。更新词法清单492定义/170VA/56指针命中，不等于支持覆盖；下一项剩余消费者证据整理，任意矩阵/多Control/nested/deferred非空/observer/audio未测，完整goal active。详见docs/PITCH_CONTROL_REVALIDATION.md。

**2026-10-19：Control／Note真实pending读取及五setter拒绝已核验。** pending-edit-v1/static-v2捕获26完整函数/14table，static-replay-v3为73检查；主／次虚表初始错误候选及RBX/RBP、栈槽误判原件保留。读数6native终态/359独立检查证明Control2C4=0/1/0的真实typed clone、Note2C0=0/1/0及14份官方Control记录/完整208点与文件一致；2C9只在commit内部，不代表has-pending。准入后4终态/270检查确认Point2+Curve3个官方setter在真实Note bracket里被Lua pcall捕获InvocationError且脚本继续、数据/history无变化，括号恰好闭合。源副本/产品保持，native reopen clean；PID64984 inactive/commits28无probe/10s存活，20条IDA保存读回，13现有产品消费者旧新layout汇编一致，完整native regressions/guards通过。未测数值不同的Control clone、nested、多Control、deferred非空、observer/audio；下一项合法差异临时值及剩余layout消费者，完整goal active。详见docs/PITCH_CONTROL_REVALIDATION.md。

**2026-10-19：PitchControl五个setter及点集／排序历史已核验。** pitch-control-setters-v1/static-v1捕获16完整函数/7table，59检查确认转换、child事务、array owning copy/cleanup。先读6终态/271独立检查，native-owned child pairs与borrowed outer4/0准入；再写26终态/117RPC/731检查：五setter六调用、12undo/6redo、Point0→4/Curve1→0、有限负值/高pitch的float32、非空乱序重复4→排序唯一3及208→空，通过完整raw/官方getter、其它捕获字段保持、history count/cursor/dirty及native clean reopen。源副本/产品保持，无部署；PID64984/FILETIME134368819959163195 inactive/commits20，无probe及10秒存活。11条IDA保存读回，首次审计目录缺失和原始响应未落盘的限制保留。未验证真实pending/拒绝、任意owner/转换、逐free/observer/audio；下一项回到layout消费者剩余清单及临时编辑状态，完整goal active。详见docs/PITCH_CONTROL_REVALIDATION.md。

**2026-10-19：SV.create可选参数合同已修正并实机核验。** factory-arity-v1冻结精确旧目录后由generator生成inclusive min/max，只有SV.create从2变为1..2，更新实际C/C++及诊断消费者，保留fixed/unknown政策。完整SDK/native/mock/guard/adapter构建部署通过。live-v2为54RPC/3native终态，replay-v1为161独立raw检查：Point/Curve各argc1/2工厂、typed getter/空Curve/owned handle释放，bridge及legacy各0/3安全拒绝，实际C Note argc2/default/discard通过。旧callback警告、测试null和session重建误判失败原件保留；最后一项按精确终态/哈希接续，没有重跑已完成factory。全捕获模型/history、原208点曲线和source/copy保持，PID64984/FILETIME134368819959163195，inactive/commits3无probe/10秒存活；IDA1条追加保存读回。legacy合法调用仅offline，任意optional转换、setter/pending/observer/audio仍未验证。下一项五个Control setter/非空点集/排序与history，完整goal active；详见docs/PITCH_CONTROL_REVALIDATION.md。

**2026-10-19：音高控制工厂与增删历史通过。** pitch-control-mutations-v1/static-v1捕获28完整函数/11table，89检查确认argc1..2工厂、Point96B/Curve112B默认值、native wrapper所有权，以及独立于Note的C0E180/C0DE30、child2C4/2C9事务。reads-live-v2三终态步骤/266独立检查先验证2个detached factory和owned getters/releases，空Curve为count0/dataNULL；诊断修复空数组指针门槛，同时保留样例208点验证。live-v1十四终态步骤/69RPC，经402检查验证2factory/2add/2remove/4undo/4redo，同对象/id provider0->非零及wrapper释放后父Group读取，四个真实transaction与dirty/cursor，最后native reopen clean恢复完整捕获模型。源副本及产品保持，PID64904 inactive/commits14，无probe/10s存活。完整native regressions/self-guard/guard通过；17条IDA最终保存读回，第一次注释单行被1024截断已恢复原注并分行，所有工具失败原件保留。arity-gap-v1复现仍未修正的桥接SV.create有效argc1被目录2误拒绝；原生通过不等同桥接通过。下一项先修正可变参数工厂桥接合同，再验证Point/Curve setter/非空点集/排序及undo；完整goal active，详见docs/PITCH_CONTROL_REVALIDATION.md。

**2026-10-19：音高控制读取与返回类型修正。** pitch-controls-v1/static-v2的15完整函数/3类注册/57检查确认Point与Curve为不同RTTI类；旧getPitchControl固定Point标签被实机复现。legacy-live-v2的70组/38返回/508RPC/2native终态经1335检查；完整208曲线点由typed raw树和owned官方getter读出并与文件float32精确比较。桥接624总元素超过512/2048B合同，resultTooLarge单列wire限制。目录经generator只改一个PitchControl家族标记，桥接解包并RTTI选择具体类，未知/矛盾类型拒绝编码。完整SDK/native/mock/guard/adapter构建通过后部署自有PID64904，fixed-live-v2经1329检查，70组/38返回的普通方法分派正确、完整捕获状态保持。7条IDA注释保存读回，source/copy保持。失败原件、float32和active-session门槛修正详见docs/PITCH_CONTROL_REVALIDATION.md；当前公共129函数导出齐全但不等同支持。下一项先静态确认控制对象factory/add/remove/setter，再用本批读数推进CRUD；完整goal active。

**2026-10-19：音阶field转换／8种String槽。** scale-coercions-v1静态72、先读643、实机1938独立检查，8有效field tag均metadata0A=0并可转换，非严格String判别。INT64±4294967297完整；BOOL1/0、VOID空、ARRAY[Array]、OBJECT低32 hex（高位反例未实机）。两上下文64 typed/alias case均先seed8/6，130setter/134getter和200直接转换后事务、Note、整模型保持，native样例恢复。固定case类型大小写可归一、空格/CJK和root小写/flat/Unicode sharp回落0。layout/13条IDA保存读回、host inactive/commits96无probe/源副本产品保持，离线通过；Path错误在注释写前失败且保留原件。依checkpoint-v1；没有公共writer或部署。下一项回全量layout/消费者清单，异常/任意语法和完整goal继续。

**2026-10-19：音阶setter／真实历史与pending。** group-scale-setters-v1以68原字节检查和4终态步骤/340独立先读准入后，12native终态步骤的379 setter／394owned getter经3180检查：库组、内嵌主组各15×12规范组合，缺key保持、固定未知名／空String回落，真实Note pending1可改scale。scale不随Note pitch59/60的C undo/redo/undo回退，捕获transaction count/cursor/stamps保持；未将事务数称作已观察action计数，也未额外伪造scale undo。official restore及native样例重载完整恢复，源副本/产品保持；layout旁注、4条IDA保存读回、host inactive/commits91无probe、离线检查通过，依checkpoint-v1。无公共C writer或catalogue promotion，任意coercion/alias/异常与完整goal继续。

**2026-10-19：真实pending属性读取与拒绝。** 7完整函数/50原字节检查后，先读真实prepare/commit括号的0/1/0计数、时间flag、owned Note clone，经245独立检查；随后pending-live-v2三终态步骤经276检查，2有效属性对象pending拒绝、1Lua空表先行root类型拒绝和1合法C pitch NOT_READY。7个owned getter跨两括号与文件/raw/C读数一致，克隆与canonical属性相等；commit闭合后finish，history/dirty/nextTransaction保持，native reopen恢复clean样例。首轮误将Lua空表当native空object的控制器失败原件保留。layout签名和字段旁注、4条IDA保存读回、host inactive/commits79/无probe/源副本DLL不变、离线检查完成，依pending-checkpoint-v1。不同canonical/clone属性、nested/OOM/异常、逐observer/audio仍未覆盖；完整CRUD目标继续。

**2026-10-19：Detached属性读取、owner范围及附着历史。** detached-static-v1/replay-v1的54检查确认构造默认、canonical getter、缺parent跳过undo但notify处置missing-root。只读factory三终态步骤/228独立检查后，detached-live-v1十终态步骤/679检查验证2factory、2full属性setter、6native official getter、1实际C add、3 C undo/redo。输入refs释放/poison后属性有效，detached不变工程/记录的history/dirty；转交样例空main group及redo后重新取得Note保持所有属性，undo和native clean reopen恢复。layout旁注、7条IDA保存读回，host inactive/commits75/无probe/源副本DLL保持；SDK commits包含newUndoRecord边界，与真实action区分。编译警告、0native门禁失败和两个工具断言错误原件保留，修正后离线复放，无产品部署。离线/冻结依detached-checks-v1/detached-checkpoint-v1，详情docs/NOTE_ATTRIBUTES_REVALIDATION.md。真实pending/临时态及其余ABI/CRUD继续，goal active。

**2026-10-19：属性固定字段转换与phoneme过滤。** coercions-static-v2/replay-v3的75原字节检查、11模式/124 acquisition失败清理，coercions-admission-live-v1/replay-v1六终态步骤/376检查确认NUMBER/BOOL/STRING/VOID转换准入。coercions-live-v1的17native终态步骤、5setter/10 C history/16official读取经958独立检查：top8[-7,1,-.625,0,9,0,2.75,.5]、String yes→bool1、NUMBER42→owned String42、VOID→空String；nonarray phonemes保留2及历史，mixed跳过NUMBER生成1条默认记录，NUMBER+VOID过滤清2→0。undo/redo及clean reopen恢复，输入refs释放/poison后值有效。layout旁注/10条IDA保存读回；host inactive/commits51、无probe、源副本DLL保持/10秒存活。原静态trampoline预期错误保留，旧basic/clear/bounds/rejections原件868/526/507/281回放通过。离线/最终冻结依coercions-checks-v1/coercions-checkpoint-v1，详情docs/NOTE_ATTRIBUTES_REVALIDATION.md。无产品部署，任意转换/异常pointer、detached/pending/临时态及完整目标继续，goal active。

**2026-10-19：Note属性参数个数和根类型拒绝。** rejections-static-v3/replay-v4的39检查确认arity/根类型guard先于prepare、Lua env slot7与observer区分、原始ThrowInfo→lua_longjmp*类型链。通过已验证sv_session_eval在官方Lua pcall内运行七个真实拒绝（arity0/2、nil/false/true/42/String），均InvocationError/setAttributes，精确中文错误和继续标记保留。rejections-live-v2四个终态步骤经281独立检查，整批前后raw attrs/完整captured model/current/history相同，finish及native clean reopen通过；不是逐错误独立快照。首轮英文文案误判保持failed，独立46检查确认工具问题。layout旁注/2条IDA保存读回，host inactive/commits40、无probe、源/副本/DLL保持。旧basic/clear/bounds离线868/526/507通过；离线/最终冻结依rejections-checks-v1/rejections-checkpoint-v1，详情docs/NOTE_ATTRIBUTES_REVALIDATION.md。无产品部署；字段转换、detached/pending/临时态及其余ABI/完整CRUD继续，goal active。

**2026-10-19：属性finite bounds／quiet NaN及线编码限制。** bounds-static-v1/own replay50检查执行3段真实SSE算术字节的30例（仅自身进程）；新增固定输入7模式/94 acquisition失败清理通过，GUI只读准入248检查。bounds-live-v1的8终态步骤、2setter/4 C history/7桥接getter及2native getter位记录，独立507检查确认top8有限越界值原样、leftOffset±2.5原样，position/activity-2/+2→0/1和strength→-1/1，再canonical quiet NaN重置8override+两条phoneme4float，undo/redo及clean reopen通过。getter省略top8和phoneme前3 NaN字段但strength始终输出NaN DOUBLE；两次桥接-32603/result encoding failed是已定位JSON限制，未伪造读取通过。layout旁注/5条IDA保存读回；host inactive/commits35、无probe、源/副本/DLL保持/10秒存活。旧raw输入/basic/clear回放311/868/526；产品未部署，详情 `docs/NOTE_ATTRIBUTES_REVALIDATION.md` 和bounds-checks-v1/bounds-checkpoint-v1实际report。sNaN/其它payload/live infinity/rounding/subnormal/invalid tags/pending/临时态继续，完整goal active。

**2026-10-19：非空phoneme数组清空与缺省字段。** clear-live-v1沿用已冻结write helper完成9终态步骤、3setter/4 C history/8official getter；clear-replay-v1独立525检查确认缺省数组保留2条及完整历史，显式空数组2→0，undo恢复2/redo清0/undo恢复2/seed undo恢复文件基线。其它原生属性及完整捕获业务模型保持，native reopen恢复clean history。2条IDA注释保存读回、layout旁注已更新；host inactive/commits30、无probe、源/副本/DLL哈希保持及10秒存活。仅controller/verifier扩展，C有效token与冻结helper保持，沿用4993702的离线/构建证据；旧raw矩阵在新版verifier下867检查通过。详情 `docs/NOTE_ATTRIBUTES_REVALIDATION.md`；最终冻结clear-checkpoint-v1以实际report为准。finite bounds/NaN/转换及临时态继续，完整目标active。

**2026-10-19：所选Note属性setter实机与undo。** fe0b159准入后，新增layout集中72B属性/20Bphoneme诊断类型。raw/official/file基线独立93检查；write-live-v2的16个native终态步骤覆盖5次官方setter（sparse/full/empty-object/已空array/explicit sparse）、9次实际C undo/redo及15次official getter，独立866检查。无变化输入不新增undo；原先工具预期错误和重载地址比较错误均保留，独立42检查确认首次失败恢复。自有输入refs释放/poison后值保持、session ownership/finish、dirty及最终native reopen clean history通过。无公共typed属性API，产品未重建部署；2条IDA旁注保存读回，host inactive/commits23、无probe及源/副本/DLL哈希保持/10秒存活。详情 `docs/NOTE_ATTRIBUTES_REVALIDATION.md`；write-checks-v1/write-checkpoint-v1以实际report为准。下一项非空phoneme清空/undo、finite bounds/NaN/转换和临时态，完整目标active。

**2026-10-19：固定Note属性输入实机准入。** `note-attributes-v1/input-static-replay-v1`64检查确认32B原生Array专用vtable/RTTI、slot40及selected String/double/bool签名，常量/类型与限定旁注已集中layout。`input-admission-live-v1`精确自有PID66412完成7次加载/运行/卸载，五种固定full/Unicode/sparse/empty-array/empty-object输入；独立raw replay-v3的311检查确认9 typed字典、3数组、33数值/4bool/4String转换及调用方借用输入保持和自有引用清理。完整捕获模型/history/current/session保持，未调用属性setter或修改模型；不证明任意schema/native数组copy/escape/通知/undo。4条IDA注释保存4/4读回；收尾inactive/commits5、无probe、源/副本/DLL哈希及10秒存活。失败原件保留；详情 `docs/NOTE_ATTRIBUTES_REVALIDATION.md`，完整离线回归及最终冻结以input-checks-v1/input-checkpoint-v1实际report为准。下一项官方属性setter/读回/undo与恢复，完整目标active。

**2026-10-19：Note属性setter静态复核。** `note-attributes-v1/static-replay-v2`106检查重新确认get/setAttributes绑定、12个scalar/String字段及phoneme数组布局和事务调用点。八个顶层数值直接slot+20→float32，不混同phoneme有限值position/activity0..1、strength-1..1的BODY范围处理；tag+0A不是严格类型身份。attached路径有parent/pending检查、prepare、BEA700通知及commit，不能据此宣称通知完成或undo通过。layout定义旁已补STATIC ONLY，2条IDA旁注保存读回。仅只读host审计inactive/commits5、无probe、哈希及10秒存活；无setter调用、模型修改、产品构建部署。已有451/12正常读取范围沿用，下一步固定输入准入再setter/undo；详见 `docs/NOTE_ATTRIBUTES_REVALIDATION.md`。完整目标继续，最终冻结依note-attributes-v1/static-checkpoint-v1实际report。

**2026-10-19：音阶非零根音扩展。** `group-roots-v1`静态194检查从IDA原字节解出12个根音名称及顺序索引，同一vector被parser/getter使用。沿用90157fe已部署产物，在PID66412／FILETIME134368673029754368上另完成140次official读取、5个native终态步骤，独立100790检查确认root0..11与文件一致、15type混合及11个非零root主组、完整捕获模型/历史保持与样例恢复。4条IDA旁注保存读回；postlive inactive/commits5、无probe、哈希及10秒存活通过。只有注释／核验工具变化，无产品构建部署或新增C getter。未覆盖全部180组合、异名/非法root、临时态及setter/undo；详见 `docs/GROUP_SCALE_REVALIDATION.md` 非零根音扩展，最终冻结以group-roots-v1/final-checkpoint-v1实际report为准。完整ABI/CRUD目标继续。

**2026-10-19：NoteGroup 音阶读取限定闭环。** `group-scale-v1` 独立静态97检查确认 getScale 返回 `{type,root}` 拥有引用的字典、typed Group 两个 int32 字段+298/+29C，以及15个type枚举。只把 getter 加入生成目录（372项）；setter 的tag+0A检查不能证明String-only，四个不同tag反证已留存并纠正layout旁注，接受类型细节／通知／undo仍仅静态部分确认。

完整SDK/adapter/native regressions及489项产物检查通过，仅sv_thunk_tables.o改变，公共头及imports/exports保持。新精确自有PID66412／FILETIME134368673029754368，deployment-v1原生加载样例字节副本；read-live-v2两份fixture共140次官方getScale、5个native终态步骤，独立raw重放100622检查确认15类/root C与文件一致、捕获模型/历史保持并恢复字节一致样例。无公共typed C scale getter。5条IDA旁注保存5/5读回；host审计inactive/commits3、无probe、哈希及10秒存活通过。全部失败原件保留，实机v1是相对DLL路径加载失败，静态工具、returns-map和失败解读工具错误已分别修正验证，不能归因宿主崩溃。详细证据和未覆盖范围见 `docs/GROUP_SCALE_REVALIDATION.md`；最终冻结依 `group-scale-v1/final-checkpoint-v1/report.json` 实际终态。非零root、临时态、setter及其它ABI/CRUD继续，不代表目标完成。

**2026-10-19：七处调用签名的限定闭环完成。** 前置基线 `e7c28d4` 可重建为原部署产物（385检查）。5种layout类型/7处消费者已完成静态43检查、完整SDK/adapter/native回归；产物473检查只见sv_thunk.o改变。新宿主PID21328／FILETIME134368656666765123上原生加载样例副本，3轮actual C/official/file读取独立41694检查通过，cold实际C Note工厂单参数unwrap/默认值/session_end释放独立1111检查通过，完整捕获工程/历史保持。

新词法清单51命中=46layout+3系统DWM类型+2adapter自有callback，7处宿主签名归位；旧扫描漏识别NTAPI/WINAPI已修正。四条IDA函数注释保存4/4读回；最终host审计inactive/commits5、无probe、哈希保持及10秒存活通过。状态/证据/失败/边界见 `docs/INLINE_SIGNATURE_REVALIDATION.md`；最终冻结见 `inline-signatures-v1/final-checkpoint-v1` 实际report。未将普通factory间接执行扩展为入口寄存器、精确析构计数、强制pruning或全部ABI证明。完整读取/临时态/CRUD目标继续；以下待部署文字为旧阶段。

**2026-10-19 里程碑提交接续。** Mixer 静态提取已独立67检查并提交 `7e963fb`，限于10个所选方法。两个锁IAT槽位新增限定实机只读证据及独立进程调用证据：`inline-signatures-v1/import-abi-v3/report.json` 25检查通过，`LONG (NTAPI *)(LPCRITICAL_SECTION)` 的本进程正常递归路径符合状态0/0/0/0、计数1/2/1/0。两个宿主槽位匹配实际映射ntdll导出RVA；不证明pool生命周期／并发／异常，未调用宿主锁。

v1 PE目录映射假设错误与v2独立测试printf编译错误均保留。ABI定义旁已更正为runtime身份来源，重建PE导入目录不能独立命名这些原槽位。IDA两条数据旁注保存并2/2读回，checkpoint见 `inline-signatures-v1/ida-imports-v1/`。独立锁证据提交为 `b0ee304`。产品签名候选尚未构建／部署；不将当前静态归位算作消费者实机通过。提交边界见 `docs/MILESTONE_COMMITS.md`，早期“无commit”为历史叙述。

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

## Playback read 修复进行中：更正 state4 依赖（2026-10-19）

旧C getter隔离50失败/0casts；typed GUI/adjusted status94h/head A8h和分支依赖owner已修，live gate未过。after-v2原始native指令子进程因测试stream=1/state4触发0xC0000005，保留失败；这纠正了上一轮受伪代码影响的错误分支结论：AB7944实际先读stream+14h，再AB794D按state4返回缓存。stream非空时该字段必须可读，暂停只能跳过sample interface，不能跳过stream。after-v3 0失败、11 real-byte cases；static-replay-v3 85检查。完整SDK句柄73693仍运行，未部署/未新实机调用；IDA及review需追加更正后save/readback。源码失败冻结和原始终态见playback-v1/read-guard-failed-inputs-v1/read-boundaries-after-v2。完整goal active。

**当前：名称 C ABI 实机闭环完成；接续 Playback 读取/控制 ABI（2026-10-19）**。本轮 progress，完整 goal active，无 commit/子代理。历史 skills/摘要/名称均作为线索，结论以本批原始证据为准。[名称批次 review](../captures/revalidation-20261018/name-setters-v1/review.md)记录适用范围；下面旧“运行中”“UNFIXED”和旧 PID 按历史阶段理解。

Name legacy direct-core owner已移除，两 public wrappers共用既有 typed GUI HostSetter/官方 arity1/VOID closure：adjusted Track/Group span、UTF8/native String、wire/undo边界、implicit finish/explicit retention及首错cleanup。旧production测试23失败/0 thunk调用保留；SDK-build-v1/adapter-build-v1终态0，新名称18次隔离production调用0失败。boundary-extension-v1另补两个类型调整后跨guard页、begin/wire/undo/wrap失败与首错清理，完整required回归/HTTP6终态0。它是隔离证据，不是实机坏指针或pending制造。

live-v1 **71 native/26,012 RPC：12变化/3 equal/45 history/9拒绝**；shared-live-v1 **25 native/13,907 RPC：4变化/1 equal/15 history/3拒绝**，均terminal0。覆盖Track6、空音符主组（名称`main`）、非空库组；补测文件UUID`90e7a0c8-0012-4eb1-948a-4c3eb5168e86`由Track7 refs2/3/4共享。Unicode/引号斜杠换行/empty/NULL-as-empty/equal/1536B、implicit/explicit/cold、caller poison/free、NULL/wrong/invalid UTF8及undo/redo/undo通过；equal仍产生历史。C全捕获Note/ref/26FX/local-effective DB/voiceState保持，所有引用名称与11轨颜色回验；四次full official各451属性/351曲线/11FX/42voices。独立raw重放 **55,245 + 29,310 checks**通过，不依赖controller的passed标志。

implementation-replay-v2 185检查：三预期archive成员与冻结重编译相同，公共合同/宏/PE导入导出保持。发现旧freezer未收adapter/src/main.c后，在adapter-provenance-inputs-v1补齐；adapter-provenance-v1私有完整重建 **114检查通过**，只排除COFF/export时间戳与PE checksum三个link字段，其余整份DLL逐字节一致。没有重部署该重建产物。最终源码/IDA/归档收尾见final-implementation-v1及implementation-replay-v3实际report；纯注释/工具变化不重复部署。

最新已审计专用宿主 **44984 / 2026-10-19T03:01:36.2720250Z**，DLL **3d47cc630394352cfe510ae89ebde109d97eac1d7c5bae913a33e418819e7189**，加载本批deployment-v1/fixture/Sample Project.svp。两个矩阵末尾均恢复内容/保存cursor0并在最后读取后finish；host-after-matrix-v1/host-after-shared-v1确认精确身份/FILETIME、inactive、无probe及额外10秒生存。source/copy SHA **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**保持。每次后续宿主动作仍重核mutable身份。

layout/实际入口旁注已更新；Name新增9条INDIRECT LIVE与Playback9条STATIC注释经MCP保存并各9/9读回。最新IDB **355853630a661efb1a8c604a7c2740ec89939f1eee96de2a19c4325ba8c8cb36**；Name checkpoint-v2、Playback checkpoint-v1为同次保存，旧checkpoint哈希按历史适用。

**下一项 Playback 仍未修复**：playback-v1/static-v1..v2实际15 whole functions/5表、B956F0注册及static-replay-v2 **83 checks**。getStatus官方返回String，raw0 playing/3 looping/else stopped；现C仍caller直接读字段。head有效double(typed Playback*)，override/stream NULL/state4/stream samples-rate分支需要至少A8h及依赖对象准入，原status94h范围不足。play有效RCX/DL、pause有效RCX且有AB7260 tail fallback；seek是double→MAXSD0→sample int64/40B op256，当前C接受+Inf且generic owner增undo边界，适用性待验。v1核验器把tail JMP误当CALL的失败保留，v2修工具后通过；没有新的实机play/pause/seek调用。先修读取GUI类型/调整/范围并建独立预期，再验证控制路径。真实pending/stale/foreign/lifetime/atomic/audio、安装激活inventory及其余ABI/CRUD仍未完成。

Mixer显式布尔补证也已落账：18native/4changes/12history、两个方向及中间undo/redo状态恢复；历史适用性重放boolean-replay-v3 16,494/full live-replay-v3 35,921检查通过。boolean-replay-v2误选补证前controller的工具失败保留，boolean-final-v1保留三个适用来源，旧证据不要求等于后来的names DLL/helper。


## 当前接续：Mixer/Track setter实现与实机矩阵（2026-10-19）

完整goal active。本轮读取原目标并核对实际源码，前轮仅交付goal prompt属no-progress。现已修共享GUI HostSetter：adjusted Track完整span、同callback Track→Mixer、adjusted Mixer D0/pending+C8准入；五public入口移除caller模型检查；bounced跳过generic root/newUndoRecord，保留官方closure和session收尾。没有raw模型写／新公共ABI／产品RPC。[批次review](../captures/revalidation-20261018/mixer-setters-v1/review.md)包含旧失败、来源及限制。

boundaries-before-v1保留34条失败断言；sdk-build-v1缺private stub链接失败保留，v2 terminal0、完整required回归／HTTP6 tests通过，Mixer/bounced39次production调用0失败。adapter-build-v1 terminal0。implementation-replay-v2 **215checks**：实际归档恰好三个预期对象变化，frozen重编译逐字节一致，其它七成员／376宏／public声明和adapter/mock PE导入导出集合保持。可选helper单独冻结；v1 verifier误将其纳入SDK源码一致范围的失败保留。

IDA MCP static-v6重新提取10whole函数/5表与unpacked一致。deployment-v1专用 **36352/2026-10-19T02:28:51.5892940Z**已核实归属、部署、内部打开原样本副本，安装DLL **bf108bf0e3ef40d30c7630b665ec5af655995fc992129de971630350afd09fd1**。`live-v1` **76572 terminal0**：94native／16,160RPC／15changes／5equal／51history／20refusals；样本及FX-only派生的gain/pan端点/小数、mute/solo、equal Mixer cursor前进、显隐session/cold wiring、undo/redo/undo和全捕获内容保持通过。bounced changed/equal不增history，已知gain action的undo/redo不恢复bounced，C恢复false；不发明撤销。

四次full official各451属性／351曲线全列表/类型/模式／11FX／42可见voices保持，26FX数值及raw local/effective descriptor／voiceState／Note字段由C全快照保留。`live-replay-v1` 35,791checks；加强source/copy、derived关系、full history identity及main UUID/typed domain独立复算后，`live-replay-v2` **35,918checks terminal0**，不依赖控制器check flags。host-audit-v1终态通过：最终原样本副本、source/copy SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098保持、最后读取之后inactive、无helper模块、额外10秒存活。所有已知native/build/driver句柄终态。

五项ABI／字段／调用点已旁注。IDA v2首条新增长单行被1024字符截断，失败／旧文／实际读回保留；只撤掉本批截断片段、恢复旧文后分行追加，v3五条MCP保存5/5回读。checkpoint-v2最新IDB **3cd134dab7969f00fc6f3e91ff0e8660e5fc9bb9097b457331f87732f3202568**。误选已有静态final-sources-v1时freezer拒绝覆盖，replay-v3误指旧快照adapter hash失败，原件保留；最终来源及frozen/actual对象/IDA检查另用本批 **final-implementation-v1／implementation-replay-v4**，查实际report终态。live后只有旁注/docs/tools，未重复部署。真实pending/任意stale-foreign/atomic/audio、direct changed-false/显式changed bool等仍不全；接续补边界及Track/NoteGroup public setName共享owner的GUI RTTI／owned String/session/history核验。完整goal继续，下节“消费者未修”属于此前静态阶段。

## 最新：mock Note修正、Mixer/bounced静态准入（2026-10-19）

本轮 **progress，完整goal active**。mock-note-contract-v1修正canonical factory time0/empty text、membership/detached、integer pitch、detached配置无history、typed/actual-parent拒绝、signed onset/duration排序、remove错误码及saved-index/full-value history。复用既有registry／集合helpers／inverse ops；mock内存仍reset-owned，不冒充native delete/reconstruction、session/observer/dirty或tie-order。公开头与test_mock输出已明确子集。[mock review](../captures/revalidation-20261018/mock-note-contract-v1/review.md)。

before21项／build-inputs-v2 86项；contract-before旧duration断言失败保留，contract-after-v1/v2 terminal0。sdk-build-v1 terminal1：HTTP fixture旧预期setPitch(60.5)保持小数，与既有C/official整数转换不符；只修预期，产品不退回错误行为。sdk-build-v2 **85509 terminal0**，完整required regressions及HTTP六测试通过。verification-v1工具误用Windows ar p，stdout将0A扩成0D0A造成二进制失配；v2改ar x文件提取后 **174检查**通过，actual mock object与冻结来源重编译逐字节一致。旧失败均保留。live archive十个原始成员不变，容器仅timestamp字段变化；adapter DLL／public声明／mock PE exports-import集合保持，未部署或操作宿主。

新批 [mixer-setters-v1](../captures/revalidation-20261018/mixer-setters-v1/review.md)：**STATIC，消费者缺口未修，不准新live试调用**。20whole函数／7段表与unpacked一致，实际BA7DD0／BAA920注册连回五个arity1/VOID BODY。Mixer四setter先C11CF0分配208B snapshot到+C8，再写gain+38/pan+40/mute+48/solo+49，C11B30(history1)发布事件并构造488B action，新+48/旧+118；C14760 undo旧、C14670 redo新，commit0。仅finite clamp范围确认，SDK按合同拒绝越界/nonfinite；NaN不信反编译if伪代码。bounced仅changed byte+48通知，无Mixer历史动作。详见review及原始full instructions。

当前问题：共享GUI owner缺adjusted Mixer span/pending snapshot guard，Track mute/solo跨两次dispatch，bounced通用undo boundary需与nonundoable行为分别裁决。layout／消费者旁注STATIC，新增unused `SV_MIXER_FIELD_UNDO_STATE=C8`，375旧宏保持，总376；执行tokens未改。10IDA注释保存10/10回读，checkpoint-v1，最新IDB **6d748844979e98c7c08d0a3845f83894770f9ed0163ad1d6bc95a40e01d16511**。static-replay-v1 88项通过；当前最终来源／回放以各batch final-sources-v1及后续verification-v3/static-replay-v2终态为准。下一步修GUI owner后production边界／build/deploy／actual C写入、equal/refusal/undo、bounced通知与完整恢复。真实inventory及其余ABI/CRUD继续。

## 最新：note-collection-setters-v1，C 实现与实机增删／恢复（2026-10-19）

**后续cold补证已完成**：native-build-v3 terminal0，仅扩展诊断helper，未重建／部署产品。cold-live-v1 terminal0，3native／7RPC／192checks、0集合变更：probe-owned session_end后GUI54176先证env=NULL，再由worker直接sv_note_create，任何root/model getter之前观察新env+8等于原history document，implicit finish为inactive；默认游离Note字段正确，end后env再次NULL。完整内容／history保持，最后读后finish、10秒存活，cold-module-audit-v1证同PID及无probe。live-replay-v2 **37491检查**独立重放旧矩阵＋cold；旧矩阵控制器按final-implementation-v1冻结版本核对，不要求历史工具等于后来扩展版本。3条cold IDA注释保存3/3读回，checkpoint-v4，最新IDB **0cc74950163b79e62e045cb83f65aa0e46e3f656be9a4bc494961c7cda6ca8dc**。layout/实际factory旁注已同步；不扩大为constructor/atomic trace、cold factory后直接add或所有失败路径。final-implementation-v1／implementation-replay-v2（125来源／189检查）是本补证前的成功检查点；当前收尾为final-implementation-v2／implementation-replay-v3，检查实际终态。

本批 **progress，完整goal active**，无commit／子代理。下方STATIC／UNFIXED描述保留为历史，已被本段实现状态取代。[implementation-v1](../captures/revalidation-20261018/note-collection-setters-v1/implementation-v1.md)记录来源、修改、失败及范围。既有Track factory owner扩展为Note/Track共用，官方SV.create在GUI上begin/wire、解析typed owned result、隐式finish后公布；finish保留游离owner，成功add转交后释放，end/open/error在env销毁前清理。公开NoteGroup add/remove委托共享GUI HostSetter，同callback执行typed／adjusted／pending／count／detached／bounds，再用官方closure；add接收NUMBER索引，remove用INT64(index+1)并接收VOID。无raw模型写、无direct core消费者。

implementation-before-v1冻结59份、build-inputs-v1冻结117份；完整离线回归v2、SDK build-v1、adapter build-v1均terminal0，10个冻结对象与actual live archive一致。实际factory owner测试15models/15deletions，公开集合入口与GUI owner为7object calls/3transfers；这些是isolated边界。375个layout宏值、公开C声明及actual PE exports/import符号集合保持。mock Note defaults/detached/sort/delete/history仍是遗留简化，不称mock/live Note完整一致。

deployment-v1仅替换exact-owned旧69868，新 **PID77388**，创建 **2026-10-19T01:38:20.0226120Z**，DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP。DLL **77760808db0a5b7c99ab955ddc75be84c365a151629c19aa1249929506053c2f**；加载本批deployment-v1/fixture/Sample Project.svp。源／副本SHA **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**，实机继续前重核mutable身份。

**live-v1 terminal1 cleanup_failed原件保留**：最后游离Note discard已返回0且activeAfterCall=false，随后snapshot的root getter因env=NULL重新begin/wire，after记录active=true。FX读也有cold begin行为，但不是这次active记录的首个触发点。修的是控制器“最后内容读之后再finish／观察inactive”，未为过断言改Note产品实现。cleanup-live-v1 terminal0、2个native读／finish步骤、0模型修改，证明旧session独立清理；不回写失败。早期回归缺link-only stubs及冻结工具SyntaxError也保留说明。

**live-v2 terminal0：33native／3490RPC／6变更／16history／8拒绝**。非空组首中末删除、非空组／空main排序新增、删除唯一新Note及完整回滚；UTF8 lyrics/phonemes在helper卸载及history后正确。typed NULL/wrong/attached及负／at-count／INT_MAX拒绝，history不改；显隐session、cursor/dirty、其它捕获Track/Ref/Note/声学/数据库/Mixer-FX保持。32whole loaded native ranges一致。live-replay-v1 **35185检查**独立由SVP和raw请求重建Note状态、undo/redo栈及official handle路由，不使用控制器expected数组作oracle。

恢复后restored-content-v1 terminal0（4907RPC／3770文件比较）；restored-curves-v1 terminal0（2006RPC／1318比较，351type/mode/列表、84control points），为pure bridge read，不称重证native definition表；restored-voices-v1 terminal0（3native／176RPC／513检查，42full voices含mode字典）。最后inactive、10秒存活、无probe模块，源副本保持。6条新IDA live注释保存6/6读回，checkpoint-v3，IDB **1c15d180ff7892fcd253b099d20e6e8f94206f5fb8f0a78ff99df94d1adf952c**。layout和实际调用点已补STATIC与INDIRECT LIVE旁注；core签名仍为指令推导，不冒充register/atomic trace。最终来源冻结和implementation-replay以本批实际终态报告为准。

**下一项**：复核mock Note defaults/detached/sort/delete/history合同及剩余ABI；cold factory后直接add仍非本补证范围。真实pending、任意foreign/stale、同排序键、极值与失败分配、逐atomic lifetime、audio，以及真实installed/activated inventory和其它ABI/CRUD均未由本批完成。不会把该sample矩阵称为全目标完成。

## 最新：note-collection-setters-v1，音符集合静态准入与未修复缺陷（2026-10-19）

完整goal active，本批progress，无commit／子代理。before-v1保留55份当前来源／构建；[review-v1](../captures/revalidation-20261018/note-collection-setters-v1/review-v1.md)记录33个whole函数字节范围／7段表范围，全部匹配unpacked input。BB2B40实际注册literal／closure独立核对：add表14159C0A0→B8CCD0→BB0CE0，remove表14159A7A0→B8CD80→BB0A40，均arity1。add输出NUMBER(native零基index＋env base)，remove输出VOID；不能复用仅接受VOID的object-setter helper。

C12840有效int32(Group*,Note** consumed,int32 insertion,uint8 history)，RCX/RDX/R8D/R9B；设置Note provider后清holder，-1为signed int64 onset／duration排序，非append。BODY要求typed detached Note（slot1 D9B110测试+28 NULL）。C12660有效ignored-return(Group*,int32 index,uint8 history)，BODY先换base／bounds；history动作在移除前记录，事件后Note deleting-dtor flags1。392B773750动作／14159DAF0保存Note快照，first-perform skip；undo／redo通过C15E80新分配138B Note重插／C15DD0删除，history0。删除／历史后必须重新取得Note，旧raw pointer不再有效。

**公开实现仍未修复，不准试调用**：sv_access.c create仍caller线程raw new／ctor、无factory owner／discard；add/remove仍caller-thread direct core，缺typed／detached／pending／GUI／session boundary／finish。layout的两core／ctor／provider／size旁注及实际消费者已标UNFIXED，新增3个unused有效typedef，375宏及产品执行／public tokens和旧build产物保持。下一步冻结实现输入，复用已有native factory owner、GUI setter和双对象call-local wrapper，通过官方closure修复；production边界测试／build／exact-owned部署后才做真正C排序增删／拒绝／history／完整恢复。

static-replay-v3 **194检查通过**；v1仅错误预期表数8（实际7）失败保留。提取标签noteGetIndex实为Note自身nested-child查询0/-1，不能用于Group成员索引；原件和明确纠正均保留。17条IDA注释保存17/17回读，checkpoint-v1 IDB **f39ede6520ae9b7769759a59796e9876e6241bb559d1b9dd9e13091911c0c4b7**。完整native-regressions-v1 **session5941 terminal0**、公共/core guard及定向whitespace通过，旧mock警告保留。readonly identity terminal0：仍owned **69868**／2026-10-19T01:02:00.3439350Z／DLL **c82e2cbd28d006eeaaaeb0398f8224412c5508bc97112c15966535425c8b94fb**，session inactive commits53，10秒listener保持；只查status/ping，不证明当前loaded fixture／model或新C mutation。本批无重载／部署／宿主写入。全目标的inventory、其它ABI／CRUD／临时状态／lifetime／audio继续，不以STATIC结论替代实机准入。

## 最新：automation-setters-v1，公开 C 增删修复、实机矩阵与完整恢复（2026-10-19）

完整goal active，本批progress；下方STATIC/unfixed是历史。implementation-before-v1保留140份、build-inputs-v1冻结146份。公开add/remove已统一到共享GUI HostSetter：Automation RTTI使用adjusted receiver，父对象slot3查询并typed NoteGroup/pending检查，三种暂存树非空拒绝；owned官方getDefinition读取实际范围，先验证原double，再建undo boundary；remove按公开零基index在同一callback读取官方点并调用remove(blick)。BOOL false可为成功upsert，不视为失败。implicit finish/explicit retention和首错清理复用原owner；没有raw模型写或直接core试错。core新增host-free范围合同，mock改排序/float/upsert/typed删除错误，512 mock容量不代表host限额。原374宏值不变，仅新增90h最小访问span，共375；public声明/结构和实际PE exports/import集合保持。

regressions-v1有2项alias测试失败：新fixture漏初始化alias vtable；只修fixture，失败原件保留。regressions-v2(session72499)、SDK build-v1(11167)、adapter build-v1(20333)均terminal0。实际production reader/CPP owner/public入口测试覆盖范围原double超界、NaN/Inf、owned结果坏形状/释放/首错、3种暂存状态/parent pending、typed/adjusted、同GUI index、BOOL错误分类、显隐session；actual mock覆盖11类型domain、排序/upsert、>2^53、float及满容量更新。这些不冒充实机未覆盖边界。build-equivalence-v1六个冻结对象与实际SDK archive逐字节一致。

native-build-v1(87453)冻结编译可选Automation原生探针；它复用production thunk/table在GUI解析曲线并持有owned wrapper，实际修改/点读调用DLL C exports，GUI释放自身Identifier cache后卸载。synthetic-transport-v1确切创建时间拒绝、缺SDK20及卸载/存活通过。deployment-v1(82657)仅替换owned15036，新owned **PID69868**，启动 **2026-10-19T01:02:00.3439350Z**；本地/安装DLL **c82e2cbd28d006eeaaaeb0398f8224412c5508bc97112c15966535425c8b94fb**。内部加载本批deployment/fixture/Sample Project.svp，source/copy SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。

**live-v1 session9799 terminal0，65 native steps：10变更/14no-op/30history/9拒绝**。非空库组mouthOpening新负key/已有点改值、首中末index删除；空main pitchDelta >2^53 blick/loudness两端/mouthOpening两端。各变更undo→redo→undo，C目标完整点集、40份official点列表与独立文件/float预期一致；其它已捕获Track/Ref/Note/voice/Mixer-FX保持，history cursor/dirty与显隐session正确。9拒绝包括NULL/wrong type、NaN/Inf、double刚超过mouth范围、负/at-count/INT_MAX索引；history及数据不改。29个whole loaded native ranges逐步匹配unpacked；无hook/逐指令或atomic trace。

独立sdk-replay-v1 terminal0 **4462检查**，由raw请求/C响应/文件/独立undo栈/official handle路由重算矩阵。恢复后restored-curves-v1(15807)351 definitions/351列表84点、1951RPC；restored-content-v1(90970)4907RPC/3770比较；restored-voices-v1(40042)3native/176RPC/518checks、全部42官方voice含mode字典，均terminal0。restoration-replay-v1 terminal0 **21462检查**独立重建351曲线/84点及42完整voice，同时重算既有content-reader比较和raw envelope；不称该reader所有字段的新独立oracle。最终inactive、10秒存活、无probe模块、源副本保持。

7条实现IDA注释checkpoint-v2及3条live checkpoint-v3均保存回读；最新IDB **94c54077806b3c9eabb214f3861c31732851ddf0e986805e07deb7284ebf8c3c**。layout/实际消费点旁注已注明实机与isolated边界。sdk-replay-v2 terminal0 **4506检查**加入当前代码与已编译冻结tokens、public PE/宏值和saved checkpoint/完整恢复；最终final-implementation-v1/sdk-replay-v3见实际终态。之后仅注释/文档/工具收尾，不重复build/deploy。

边界：真实pending/overlay拒绝、arbitrary stale/foreign/detached、cold新env/所有分配失败、所有11类型domain/INT64极值、native range-remove/removeAll、逐atomic ownership、可听合成仍未证；normal/getter成功不扩大为这些能力。下一项从NoteGroup add/removeNote当前caller线程direct core入手，先官方closure/接收者/所属关系/所有权/事务准入，不执行旧算法。真实installed/activated及其它ABI/CRUD仍属完整目标。详见本批implementation-v1.md与原始报告；无commit/子代理/Frida/debugger/hooks/输入模拟/源工程或歌手恢复文件patch。

## 最新：automation-setters-v1，静态准入与定义读取实机核验（2026-10-19）

完整goal active，本批progress；上一goal turn只交付prompt为no-progress。本轮读取目标原文和当前源码，沿用已保留before-v1的128份输入，追加IDA static-v2/v3，合计20个whole函数、4个closure三槽表和1个action七槽表，全部字节与unpacked输入一致。没有commit／子代理、构建／部署／重启或模型变更；旧Automation setter未执行。详见 `captures/revalidation-20261018/automation-setters-v1/review-v1.md`。

纠正旧ABI：BB7730 add输出BOOL，DOUBLE经CVTSD2SS转XMM2，BE40C0有效 `(Automation*,int64,float,uint8)->uint8`。BE1900返回新增key数，因此已有点改值即使产生event/action也可false，不能按失败处理；base tree signed blick，按native definition范围COMISS/MINSS钳位，NaN不拒绝，equal no-op跳过通知/记录。BB7470 remove接受1..2参，单参是INT64 blick→BE2F30→BE1540，不是point object；双参半开 `[begin,max(begin,end))`→BE3D80。生成目录arity1只是支持子集，不手改生成表。public remove(index)须在同一GUI callback读取官方点列表并解析blick。

104B point action由C17830构建并消费new/old临时数组，树+48h/+58h；14159DEE8 slot1 D9A530首次skip后slot6 C13750 redo，slot2 C139D0 undo，按new/old树反向remove+add且record0。非空base add/remove发布64B event和可选action；removeAll BODY返回VOID，clear只清base，overlay树不在此清除。以上为STATIC链，不能冒充新C setter/history实机通过。

`definitions-live-v1` terminal0（session60918）：exact owned **PID15036**／启动2026-10-19T00:34:18.282378Z／DLL9bc0a6a1cd2b9ff7eaf4980f097789f750b8a41ffbc730fa69798e073fbfd103，内部当前工程路径重核为database批次字节一致副本。**1951 RPC／351 definition／351完整点列表／84点**：9种sample曲线各39条，getDefinition四字段与独立RPM定义表逐项一致，点集与文件float预期一致；20个完整loaded函数字节匹配。session inactive／commits25保持、handles全部释放、10秒存活、source/copy SHA保持。未注入helper、未hook、未Lua eval或重载。定义表11行，ID9 vocalMode与ID10 rapIntonation没有实际getter样例，不扩大覆盖。

独立 `static-replay-v2` terminal0 **8814 assertions**，按raw响应、handle路由、文件、live table重新解码，含静态指令边界／envelope等检查，并非8814种ABI行为。v1因macro replacement尾空格误判失败保留，v2归一化空白后验证374宏值未变。产品仅ABI/consumer旁注＋layout未消费有效typedef，public合同及其它执行tokens保持；没有行为修复。12条IDA注释保存12/12回读，checkpoint-v1 IDB SHA08a4b86e2bb0c70077575f77576cc9d6233e0f38f9cfb590cd39015f24d8fa22，input SHA保持。最终来源/含checkpoint重放看本批final-static-v1、static-replay-v3实际终态。

**仍待修**：public add caller线程direct core缺GUI RTTI/domain/session/history；remove UNSUPPORTED；HostSetter BOOL分类未含Automation。下一步freeze实现输入，核实Automation parent/pending/overlay，使用official definition做finite/range拒绝、同GUI index→blick和owned读取cleanup，再修复、离线、构建部署与真实C CRUD/history/恢复。其它ABI、真实installed/activated inventory、arbitrary lifetime／pending／stale／foreign／detached等继续，不能以本批只读成功收缩目标。

## 最新：database-setters-v1，GUI 绑定修复与 C 实机／独立重放（2026-10-19）

完整 goal active，本批 progress；下方 STATIC/unfixed 是修复前历史。本轮 `implementation-before-v1` 保存118份，`build-inputs-v1` 保存121份；既有脏工作区、失败证据和旧IDB注释保持。没有commit／子代理、Frida／debugger／hooks、输入模拟、raw model writes或歌手／恢复／源工程文件修改。

修复后的两个公开 C database setter 直接委托 `sv_scalar_setters.cpp` 的共享 GUI HostSetter owner。先复制caller descriptor，再由共享 `sv_database_contract.h` 检查七个字段各自容量内的NUL及非空name，由backend检查UTF8；不在caller线程读模型。GUI内完成Track RTTI→嵌入mainRef RTTI或直接Ref RTTI、真实parent/pending、cold环境接线、session ownership和history boundary；所有可失败SDK步骤之后才构造七owned native Strings，交C0F490消费，返回不读取。没有增加Note／声学事务或raw字段写。有效ignored-return签名 `SvHostDatabaseSetterFn` 集中在layout；旧373宏值保持，仅新增STATIC+LIVE诊断 `SV_REF_FIELD_DATABASE=80h`，总374。公开函数／结构tokens未变。

mock修复同名donor替换导致其它六字段丢失的问题，改为验证并赋值完整caller copy；这不证明任意名字安装／激活。离线实际mock测试覆盖同名version／overrides变化及七字段坏输入不改原值。regressions-v1因首次-Werror编译整个legacy mock的既有initializer／unused警告失败，保留；mock对象回归使用与生产相同flags，新测试仍-Werror。regressions-v2 session21484 terminal0：实际CPP owner＋公开入口12次七owner移交，7字段最大有效终止／未终止／坏UTF8、adjusted receivers、dispatch前caller覆写、pending／type／NULL、cold／explicit、begin/wire/project/history/finish失败及首错；既有512声学调用和其它回归通过。这些边界不冒充实机覆盖。

SDK build-v1 session31606、adapter build-v1 session55711均terminal0；build-equivalence-v1五个冻结源码对象与实际archive成员逐字节相同。deployment-v1 session86012 terminal0，仅替换exact owned79636，新 **PID15036**，开始 **2026-10-19T00:34:18.282378Z**；安装／本地DLL **9bc0a6a1cd2b9ff7eaf4980f097789f750b8a41ffbc730fa69798e073fbfd103**。内部加载示例原样副本11轨，source/copy SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。继续实机须重核身份，不凭静态PID行操作。

`live-v1` session33568 terminal0，**797控制器检查／45 native steps**：Track main、Ref main、extra Ref1/2共4次实际C绑定到样例已有Mo Xu完整descriptor；各两种session的equal-descriptor调用共8次不增native历史；每组undo→redo→undo共12 history。20拒绝含两个入口NULL／wrong type、NULL descriptor、空name及七字段各自unterminated／invalid UTF8。caller256B返回后覆写dd，C readback正确；每步完整42 raw local＋effective descriptor、声学scalar／preset／inherited、Note／导航／Mixer／FX快照按预期保持或变化。主绑定更换引起extra继承变化独立计算；undo还原空local name及version sentinel，不能只比较effective名称。11个setter／copy/assign／action／resolver/release／UTF8 ctor完整loaded ranges匹配unpacked输入。

独立 `sdk-replay-v1` terminal0 **2480检查**：按原始caller bytes、请求／C响应、文件local数据和独立继承规则重建4／8／12／20矩阵；核对native history cursor／dirty token、no-op、全部捕获内容、source/build/helper来源、374宏及实际PE exports/import集合。非“控制器绿灯即通过”。随后 `restored-voices-v1` session48815 terminal0：3native／176RPC／513checks，完整42官方voice含vocalModeParams与文件正确，末尾inactive／10秒存活／无probe／source-copy不变。加入最终reader的 `sdk-replay-v2` terminal0 **3001检查**，包括全部getter句柄路由和五个whole loaded ranges。

3条实现／live IDA注释保存3/3读回，`ida-notes-v2/annotations.json`／`ida-checkpoint-v2.json`；IDB SHA **9dedb16730e0ad9cbea9e6648c4cc1443c27ce3aee19cf1326a8eb059fdd56ed**。旧7条STATIC和bc429...为历史保存时点，不抹除。layout VA／offset／签名、实际消费点和public合同已旁注。最终实现来源 `final-implementation-v1` 与含保存checkpoint／来源的 `sdk-replay-v3` 以实际report为准；注释／工具收尾不重建部署。细节与失败见本批implementation-failures-v1.md。

边界：已证普通attached样例与nonempty known descriptor合同；empty-name／override-only native输入、所有UTF8容量、arbitrary pending/stale/foreign/detached、并发／分配失败、live逐atomic refs、forward完整mode树和可听合成、真实installed／activated仍未证。最终完整mode读回证明的是恢复状态。其它ABI／CRUD继续；下一项从Automation add/remove当前caller线程直接core／UNSUPPORTED入口做静态准入复核，不能直接在host执行旧路径。

## 最新：database-setters-v1，绑定所有权／history 静态准入复核（2026-10-19）

完整goal active，progress；前批voice-setters最终72份来源／sdk-replay-v3 terminal0 **3140项通过**，包括完整恢复读回及保存IDA。当前batch before-v1保留76份；新IDA MCP提取8 whole-body＋补1 perform bridge，action表4槽／7槽均与权威unpacked输入相同。没有调用数据库setter，没有新host操作／构建／部署／重启或产品行为修改。

C0F490有效输入RCX=Ref*、RDX=七owned String slots、**R8B=byte recordUndo**。四个UI site明确mov r8b,1，旧IDA“mode是pointer”推断被否定；返回ignored，继承double未证。C187D0七字段等值分支跳过action／assign／event，但仍tail-call709AF0消费全部输入。改变时按byte构造184B action（old+48/new+80/首次perform跳过byte+40=1），交Ref vt+38；767DB0对Ref+80逐slot retain／xchg／release；构造136B old/new event，经D9B120发布；释放old snapshot和所有输入。copy70A830每slotretain，不消费source。

action14159D7C0 slot1=D9A530：首次清+40即成功，之后跳slot6(+30)=C144E0应用**new+80**；slot2=C145B0应用**old+48**，才是undo。两条实际应用路径typed Ref、copy七owners、r8d=0进入setter。static-v1最初Undo／Perform两个文件名写反，原JSON与wrapper.py保留并明确纠正，不让名字决定结论。

**现消费者缺陷尚未修复**：public Ref setter在caller线程检查模型可读性，GUI bind_main无Ref RTTI／parent／pending准入；七固定字符串字段用UTF8 -1扫描且无逐字段memchr，未证安全边界；Track分开回调解析mainRef再bind，生命期需收束。mock按name找donor后拷整份descriptor，可能忽略调用者其它六字段，待合同裁决。static source缺口不冒充已观察crash；不得直接在host试bad receiver／unterminated输入。此core与声学／Note transaction不同，不另加raw写或Note dirty。

`static-replay-v3` terminal0 **177检查**：9whole bytes、table slot／low byte／no-op消费／copy-assign所有权／action方向、保留来源／产品tokens与binary不变、三个source缺口。v1锁指令断言错把lock xadd(-1)叫lock dec，v2函数截取在去注释后仍找namespace注释；原失败及工具保留，v3按实际范围修正。7条IDA注释保存7/7读回，checkpoint-v1 IDB SHA **bc429ad766c8e14c2a8c075af516718592e68c311df869f163bde4c4e3d268e9**。layout macro／实际调用点已立即旁注，373宏值与公共ABI保持。细节见本批review-v1.md；final-sources-v1 **83份**／static-replay-v4 terminal0 **261检查通过**。本段终态记录后再冻结final-sources-v2／static-replay-v5，实际report为准。下一步单GUI typed owner＋bounded caller strings后，补实际C main/extra donor绑定／no-op／拒绝／session／history和完整恢复；真实库存／其它CRUD缺口保持。

## 最新：voice-setters-v1，官方稀疏声学写入与恢复核验（2026-10-18／19）

完整 goal active，本批 progress。下方“FAILED／未修复”是修复前历史，原件不覆盖。本轮复核现有 raw 证据后完成独立重放、完整恢复读取、IDA 保存及旁注收尾；没有重新运行写入矩阵或重建部署。证据根目录为 `captures/revalidation-20261018/voice-setters-v1/`。

已修复：`sv_scalar_setters.cpp` 删除 Ref-3F0／index0／8 raw writes／错误 Note dirty 路径，四个公开 Track/Ref full/masked setter 共用 GUI typed owner、实际 parent/pending 检查、session/history/result cleanup，并调用生成目录的真实 `NoteGroupReference.setVoice` closure。Track→mainRef 在同一 GUI 回调解析；extraRef 索引由官方 BODY 自行取得。`sv_thunk.c` 只构造固定八个 scalar 键的 call-local 32B dictionary／24B entries；每个 interned Identifier 独立持有到同步调用返回，反序释放，部分失败也清理。不暴露通用字典 API，不以全量 getVoice 回填代替稀疏调用。

静态证据 `input-static-v1..v3`：EEE270 两分支返回 out* 且提供独立 String owner；layout 新类型 `SvHostIdentifierInternFn` 替换错误返回声明。Object tag+38→701470 仅 load pointer；NUMBER+10→7FD550 load int；DOUBLE+20→7FD810 load double。BODY 的 scalar-only 路径同步读取，不留 dictionary/key。未以这条路径的结论推广到嵌套字典、其它消费者或运行时每次原子 retain/release。

共享 caller-data 合同 `sdk/core/sv_voice_contract.h`：mask 0／未知位、NULL、未终止 URI 拒绝；仅验证选中的数字。singers 1..16；spacing 0.5..2、consonant 0..2，ordered 越界及 ±Inf 拒绝，不静默 clamp。NaN 交官方转换，可能 quiet／改变 payload；前五 float 无旧 UI-slider 人工范围，NaN／Inf 直接转交。vdbUri 非空仅为有效数据库名称的 exact assertion（live 覆盖 mismatch／坏 UTF-8／未终止拒绝），不是换库；vocalMode 不写。native singers 的 manager-dependent forced-one 分支保留在官方 BODY，本批样本不是所有 manager 状态证明。

构建与来源：regressions-v4／SDK build-v1／adapter build-v1 均 terminal0；`build-inputs-v1` 60份，`build-equivalence-v1` 五个冻结源码对象与实际 archive 成员逐字节相同。公开函数／结构 tokens、373个 layout 宏值保留；实际 PE exports 保留 live159／mock137，DLL import 集合不增。部署 `deployment-v1` 仅替换 exact owned55992，新 PID79636、启动2026-10-19T00:07:33.6290810Z、DLL `8940e60f16336e28d573870f5c3393d9b4b25239cf551b85186244080c8e158d`；此身份仅为本批时点，继续实机须重核。

`live-v2` 原始 report passed／1124控制器检查／70 native steps，交接 session37388 已 terminal0。14次成功 C 写：extraRef 七 float（含 breathiness finite→NaN）、spacing 两端点、singers2、Track masked-all／full、Ref full、忽略未选非法字段；每项 actual C readback＋official sparse read＋undo→redo→undo，共42 history。显式／隐式 session、history cursor、dirty stamp／title、未选字段、preset／inherited、捕获的其余 Track／Ref／Note／Mixer／FX／database 均核对。13拒绝涵盖 mask、singers、spacing／consonant、NULL／wrong type 与 URI；无抓取钩子、debugger 或 raw model writes。每个步骤加载代码8个完整范围与静态／unpacked 输入相同。

独立 `sdk-replay-v1` terminal0：2561检查，从原始请求／响应、文件 oracle 和独立 mask mapping 重算状态，14成功／13拒绝／42 history／14 official reads。随后 `restored-voices-v1` session9011 terminal0：3 native read/lifecycle步骤、176RPC、513检查；完整11轨／42Ref official voice 包括 vocalModeParams 与文件一致，五个完整 getter／file-reader/writer／ctor 范围加载字节相同。最终 inactive、10秒存活、无 probe module、源和副本 SHA `577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098` 保持。加入此 final reader 的 `sdk-replay-v2` terminal0 **3067检查**，核实42个 owner 的 RPC 路由、完整字典及清理，不靠两条宿主读取路径互相证明。

失败保留于 `implementation-failures-v1.md`：三轮隔离构建／fixture错误，及 live-v1 mask oracle 错误（0x20实际 Singers，工具曾当 Consonant）；实际产品用命名常量无误，原失败经过内部恢复且没有 pending remote。没有为工具修复重新部署，也没有改写旧 static verifier 让已改变实现伪装未变。

新增5条 IDA 实现注释保存并5/5读回：`ida-notes-v2/annotations.json`／`ida-checkpoint-v2.json`，IDB SHA `0f45293ce6c210ea0105b31ec8d37798be88fbfa084fd151f7602acbcebd2f26`；旧4条 static 注释和 d172... 哈希保留为历史时点。ABI 定义／interner 类型／实际调用点已注明覆盖范围。最终源码与含 checkpoint 的重放见 `final-sources-v2`／`sdk-replay-v3`，以实际 report 终态为准。

未完成：arbitrary pending／stale／foreign／detached、并发／分配失败、通用或 nested input 字典、全部 Inf／NaN payload 实机、完整 preset／mode 写入、可听合成、真实 installed／activated inventory 及其它 ABI／CRUD。所有255 masks／key failure cleanup／adjusted receiver 和 pending 是隔离测试范围；不冒充本批宿主覆盖。下一步复核数据库绑定 setter 的类型／所有权／事务，再依清单继续。

## 最新：voice-setters-v1，声学写入前提静态复核（2026-10-18）

完整goal active，progress；project-singers最终fixed-replay-v4已terminal0，**574项/0缺陷、111份final sources**。本批before-v1保留22项，IDA MCP新提取4whole-body函数及141599AC0三槽表，独立static-replay-v1 **67项通过**。本批只有STATIC与旧实现缺陷结论，没有实机执行声学setter、产品构建/部署/重启；旧runtime对象与DLL未因此改变。

重要区分：141599AC0 slot2是 **B8DB40**（RCX+=8，调用BAB510并返回RDX结果）；**BAB510是BODY**，static-v1文件名Invoker是沿用的误标签。有效BODY(env-cell,Var*out,CallContext*)，argc1，Ref和普通DynamicObject输入。通过虚拟parent与RTTI得到Track，检查+618h pending，再 **C118F0(Ref)实际索引→C10350准备→按键更新→C0CD60(Ref,byte1)通知→C0F780(track,index,-1,1)提交**。C118F0的+28是index-provider，其slot4结果+1；main flag+50返回0，不能用Ref-3F0推parent。C0CD60分配32B事件并比较Ref+210快照，经D9B120发布；返回被忽略，继承double类型不作为事实。

当前 `host_set_voice_params` **FAILED/未修复**：mainRef地址减法、固定index0、8个raw字段写、commit后对Group调用Note dirty，与上面官方链不同；public边界在GUI前检查模型，也未证明类型/临时态合同。没有调用这条已判错路径。spacing有限值路径边界0.5/2.0，consonant0/2.0；旧public/validation spacing0..1矛盾已旁注。NaN/Inf和first-five float直接写的语义必须按COMISS/MINSS及转换指令继续核验，不能照搬decompiler fmin或UI范围。singers分支另有manager lookup/强制1规则，裸写不保持该语义。

layout与实际消费点补STATIC/FAILED旁注，373宏、产品非注释tokens/DLL/archive保持。4条IDA注释保存4/4读回，IDB **d172511871d29f23605f47d293c555458e0827452082b9be609693d40c06735f**；此前84d6...只表示project-singers成功的历史时点。见本批review-v1.md，最终来源/重放为final-sources-v1/static-replay-v2，查实际终态。

下一步复用已验证的host_set_values GUI/RTTI/parent-pending/session/history owner与生成closure目录，先核验scalar-only稀疏DynamicObject输入借用/retain/escape，再替换旧算法并完成离线/构建/部署/C实机读回、隐式/显式session、extraRef、拒绝及undo/redo/恢复。不能靠unsupported、全量getVoice回填或raw写替代目标。真实inventory/activation和其余ABI/CRUD仍未完成。

## 最新：project-singers-v1，工程绑定 C 查询与错误库存别名（2026-10-18）

完整goal active，本批progress，无commit／子代理。`captures/revalidation-20261018/project-singers-v1/`先保存86份before与99份build inputs；baseline-live-v1的70控制器检查虽绿，独立baseline-replay-v1仍复现 **6个旧缺陷**：五个带前后缀名称被substring误接受，installed列表冒充5个工程绑定。只扫mainRef、count16与validity8限制由源码确认；样例main/all名称集合相同，未声称实机复现extra-only或>16漏项。

新 `sdk/core/sv_project_singers.h` 是无宿主地址的共享聚合owner，通过公共导航和有效数据库getter遍历所有轨main/extra Refs、精确名称去重、首描述保留、动态增长；错误清理并传播。live三个公开函数在单个GUI回调内收集；count完整返回，scan的NULL/非正容量/不足容量为 **-2/-3/-7**，失败不写输出，成功只写返回记录；validity仅精确工程名称。mock复用聚合，同时保留明确模拟catalogue的精确匹配。`sdk/core/sv_rpc_singers.c`为mock/live共享yyjson列表编码，不再fixed16/snprint；`sv_list_installed_singers`明确 **-32006/sdkCode-6**，真实installed/activated查询仍未实现。公共签名、结构及PE导出集合保持，旧截断/substring/错误installed别名的行为变化已写BRIDGE_JSON。

完整regressions-v3退出0；SDK build-v2（session40508）、adapter build-v1（7616）已terminal0。两个冻结源码重编译对象与实际live/mock archive member逐字节相等，见build-equivalence-v2；v1 ar stdout文本转换误差保留。新增隔离测试覆盖20个distinct extra-only名称、去重首项、容量canary、getter/增长失败、未终止字符串，以及JSON20项／转义／id／错误／dispatch／空列表／小输出；这些不是实机ABI证明。

99份build inputs部署前全部仍一致。只终止ownership已核实的49876，部署新DLL **9e48894458914eb3284e10a63950b59a6f3cc6aead7bbc584db4df96b6377fc1**，新自有 **PID55992**，CIM开始 **2026-10-18T23:44:39.8960270Z**，ownership=`project-singers-v1/deployment-v1/report.json`，DETACHED_PROCESS|CREATE_NEW_PROCESS_GROUP。内部打开字节一致测试副本11轨；source/copy SHA **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**。

fixed-live-v1仅在cold getter建立active session的前置检查失败，未加载探针；v2显式单独真实C finish并验证active→inactive、完整捕获内容保持，然后1次native只读查询、GUI/worker一致、78控制器检查、6RPC，session25125 terminal0。独立fixed-replay-v3 **462项通过／0缺陷**：42个effective256B描述七字段vs独立文件继承oracle；5名称；capacity1:-7/完整canary不变，8/16/64:5/未用记录不变；NULL/zero/negative:-2/-3/-3；精确与decorated反例；wire完整；11轨/42Ref/七Note字段保持；15 loaded ranges；native卸载/10秒存活/末尾inactive/源副本不变。manager/products仍空，不能推出安装数0。

layout宏 **373原值全部保持**，resolver和公开/实际调用点补LIVE旁注，未新增宿主VA或声称逐次refcount跟踪。IDA原注释保留，新增1条在MCP保存1/1读回，IDB **84d6b44b410d54bdd921091c6e018099bc35fa79165010585222125c73c1ecc7**；长行截断失败及恢复见failures-v1.md。只有后续工具/注释/文档修改，产品tokens与构建来源一致，不为这些修改重复部署。

最终checkpoint使用本批final-sources-v1及fixed-replay-v4，必须查实际终态；失败原件保留。下一项继续真实安装/激活来源及未覆盖非空元素、声学setter事务与其它ABI/CRUD/临时态/ownership，不能把“拒绝伪库存”称为真实枚举完成。

## 最新：voice-registry-publish-v1，正常发布链与实机原始状态（2026-10-18）

完整goal active，上一轮为progress。本轮before-v1保留77份，host-check-v1只读15项通过；typed同owned PID49876、原样11轨副本／inactive／无probe／源副本hash不变。独立SDK脚本session与下述product session不是同一对象，不由inactive推断账户状态。

IDA MCP新提取7函数whole bytes及5个RIP-relative响应键：AF7290解析status/data/product/license_type/valid_to并构造280B产品记录；AF7070是带context输入仍部分核验的解析wrapper。AEDBA0在parsed status200分支把records交732E80替换registry+A8，再通过registry+C8 listener list／7269F0／736AC0通知。736AC0尾跳listener vtable+10，与前批manager+8→718420→RCX减8→AA6FE0链相接。**732E80实际是deep-copy replacement，提取标签ArraySwap误名不代表交换source header。**所有这些publication ABI只静态／部分核验，没有直接调用。

扩展已有native只读helper和控制器：可选registryState只读取int32+60／byte+90，集中layout两新字段宏 **371→373**；原371值及产品tokens／DLL/archive保持。raw phase不发明enum范围；byte仅接受canonical0/1。isolated实际helper新增signed phase／bad bool／NOACCESS拒绝，synthetic-test-v2两条编译／执行命令均0。new range协议最多32段，每段仍<65536B；transport隔离拒绝错误creation、setup20且unload1/合成宿主存活通过。

最终native-build-v3／live-v2（session50599 terminal0）：**75控制器检查、1native只读/前后两GUI38396快照、3只读RPC、24整段loaded code/string范围一致**。原始状态两次均phase **0/raw00000000**、timerGate **false/raw00**；manager/versions/products/catalogue仍0，三份Array16B header全零。AE1570中phase0跳过其phase请求分支，但AE1210 reset等路径也会写0，**不能反推账户、激活、启动历史或空registry根因**。没有调用timer/reset/refresh/session parser、没有读解密实际授权缓存或发送请求。

live-v1曾误名+90为requestInFlight，纠正为仅已证timerGate后重建重采集；旧raw保留。早期native-build-v1只构建、未进实机；详见failures-v1.md。独立replay-v1 **10,818项通过**，从raw重新核对24 loaded contracts、字段解码、publication分支／literal anchors、文件oracle、provenance；状态仍passed_with_unresolved_inventory。217目录项、3version folders/6非空DNNI、5工程命名绑定反例保持，真实非空元素分支不曾覆盖。最终sources/replay为final-sources-v2／replay-v2，以report终态为准；v1保留为收尾token检查细化前的checkpoint。

7条IDA repeatable注释保存7/7读回，checkpoint-v1 IDB **977dc9d1e0f571d01e9fdc4a497b629a06d504929629a894501fca105cf24a37**。当前sv_live.c/public确实声明project-referenced枚举，无旧skill声称的固定installed表／count fallback；尚有16/8容量、只扫mainRef、substring匹配等独立读取缺口。下一步复核这三个公开C函数与全Ref文件oracle，保留真实inventory/activation缺口，避免把工程绑定当安装。其它ABI／CRUD／临时态／ownership目标继续。

## 最新：voice-registry-source-v1，正常来源及副作用边界（2026-10-18）

完整goal active，本批 **STATIC／部分核验**，没有新实机函数调用或产品构建／部署／重启。上一批voice-inventory-live-v1已冻结71份final sources，最终replay-v4 **10,764项通过**、状态passed_with_unresolved_inventory；该时点IDB与sources哈希留存在原报告，不因后来追加注释推翻历史证据。

`captures/revalidation-20261018/voice-registry-source-v1/`先保留71份before来源，IDA MCP提取10个独立函数whole bytes（source7／callback1／state2）。AFCA20把registry+68、+30、+A8传给AF55F0；其第三参数非NULL时可经AF5E80解析／717550追加280B产品记录。AE6C80定时回调传第三参数NULL，不能假定它每次重建产品列表。AF55F0依赖session路径并改写状态，A8CCD0有路径创建分支；没有调用这些函数或读取／解密实际session缓存。

AF2640是**session时间谓词**：String+30为空则false，否则now_ms > int64(+40)-60000，不是每音源激活／安装谓词。AE6C80可分配registry+100的对象，进入AE1570状态机或AE5E00令牌刷新请求；不是只读枚举，不能为“填满”registry而执行。AE9020/B033C0是带对话框、owned参数清理的下载完成消费者，成功分支才调用7069B0／AA6FE0；完整callback ABI仍部分核验。

manager构造器AB1360在manager+8安装secondary table14158F160并把该指针注册到registry+C8；其slot2（14158F170）指向718420，函数先**RCX减8**再尾跳AA6FE0。不能把complete manager*直接传入该通知回调。layout紧邻新增4个STATIC地址旁注，原367宏保留到371，无production消费者；不声称返回类型／完整ownership已实机证明。

`static-replay-v1` **166项通过**：10whole-body字节、独立编码的this-adjust、ctor三参数／timer NULL、direct-call目标、session时间谓词及原367宏／产品tokens／DLL/archive不变。探索性18/8 qword raw窗口包含相邻表，不当槽数；限定窗口与secondary3项另存，详见`limits-v1.md`。最终sources／重放为`final-sources-v1`／`static-replay-v2`，结果以report终态为准。

10条IDA repeatable注释追加，MCP保存10/10读回；checkpoint-v1 IDB **dab17d245cc5a3dc3a0efc0cff3ae07e94c6c907dfda94d12e947f1d38af525b**。本轮最后宿主观察仍为前段host-check-v1的同PID49876／inactive／11轨原样副本；之后只做静态分析，当前运行状态需操作前重核。下一步沿正常host产品列表写入／通知路径追踪；空registry的实机原因、非空元素读取和真实installed/activated结论仍未闭环，其余ABI／CRUD缺口不变。

## 最新：voice-inventory-live-v1，根对象实机读取与物理文件反例（2026-10-18）

完整goal active。本批只读native GUI快照与独立重放取得进展；**真实installed/activated inventory仍未完成**。历史记录只作线索，下面旧“最新”是各批次历史时点。原有333宏不变，新增34个诊断常量到367；entry/version/product字段旁注标明STATIC，LIVE仅限roots/import/lock/空headers。新增结构为16B Array、16B shared pair、24B vector和12B version key，无新增production消费者。

`captures/revalidation-20261018/voice-inventory-live-v1/`保存before-v1 58份。IDA MCP新提取21函数whole-body字节与unpacked输入相同；718330谓词为version+34非零且+90为零，AAAE70会初始化并缓存结果，AA83F0设置load-failed，均非activation证明。AAF620的fallback／entry+129 trialable和+12A downloadAvailable、AFC730 borrowed ProductRecord及trial UI消费分别留证；不得调用可变初始化来制造非空数据。

最终native-build-v4用于live-v3：1次native read、前后两快照、3条只读RPC、66项控制器检查；15段loaded完整函数／字符串字节一致，在GUI38396核对实际WinAPI import identity并成功取得／释放manager锁。manager、versions、product、catalogue计数均0，三份16B Array header raw全零。这只证明本次空容器状态，**不验证真实非空元素分支**。

同一宿主用户上下文，通过已核对import的SHGetSpecialFolderPathW(create=FALSE)及IDA提取的3个路径字面串推导数据库目录；未调用可能创建目录的宿主path helpers，未硬编码用户数据目录。三层bounded目录观察217项，发现3个version目录、6个非空DNNI文件；只读size/mtime，不解析声学文件／m缓存／授权内容。工程还有5种命名绑定。**空registry不等于无物理文件，项目绑定与文件存在均不证明安装有效或激活**。

`replay-v1`暴露live-v2的临时JSON key生命周期错误；改为同时own key/value并增加actual-helper回归，再用live-v3重新采集。失败原件及界限见本批`failures-v1.md`。isolated positive/malformed version/vector/UTF8/vtable/bool/protected-page测试仅为隔离证据。replay-v2 **10,590项**、replay-v3 **10,693项**，状态均`passed_with_unresolved_inventory`、complete_inventory_verified=false。最终来源`final-sources-v1`及收尾`replay-v4`结果以原始report终态为准。

产品SDK/adapter没有重建、部署或重启，三份C/archive对象逐字节等价；public/core guard与scoped diff检查通过。18条IDA repeatable注释追加，MCP保存18/18读回；`ida-checkpoint-v1.json`的IDB SHA为 **dbe9e9af1fb96e73fd4292e99e75e8f3012aece4fc437122e063684deac6a5f3**，旧checkpoint哈希仅代表历史时点。

本轮恢复只读`host-check-v1.json`15项通过：同owned PID49876、CIM启动22:46:40.80915Z、同安装路径DLL a3195a5d...babb881e5、11轨原样副本、inactive、无probe、源／副本SHA不变。前一goal turn仅交付prompt，属no-progress；本轮已重新核对权威文件及当前进程，补齐本批失败与来源收尾。下一步追踪正常host注册／loader／通知为何未产生registry条目；不猜测原因，不调用未核验refresh；真实非空inventory、其余读取／ownership／CRUD缺口继续。

## 最新：真实音源 inventory 的静态来源复核（2026-10-18）

`captures/revalidation-20261018/voice-inventory-v1/`：继续“查”，完整goal active；本批为 **STATIC／部分核验**，不是installed／activated实机枚举通过。before-v1保存55份来源／产物，包含两份待复核skill。上一voice-c批最终 sdk-replay-v2 已 **60,589项通过**；随后本批仅注释与7个无runtime消费者的静态宏变化，没有构建／部署／重启或新宿主ABI调用。

IDA MCP提取19个独立函数，全部完整字节等于权威unpacked输入。最关键的纠正：**D7CA30返回选中／当前Ref指针集合，不是数据库对象**。它复制owner+8B8所指对象的data+138/count+144；空集合则取owner+8B0→currentRef+268。D746D0和D7C840把元素送入C13070，D74860用Ref声学字段和Track事务，直接限定其对象语义。旧“只返回当前／默认数据库”把返回对象层次混淆了；本批不直接调用该函数。

另一路7069B0从全局 **14191CC38**取得manager，缺省会锁定并分配136B／构造AB1360，递归初始化可能NULL，因此不是无条件纯读取。AB0C50在manager+30加锁，遍历data+10/count+1C的16B object/control pairs，按对象name+10及版本键查找version vector+130/+138。输出为owned shared pair；name/version的String输入会被消费。70AFD0进一步按descriptor name/version调用它，R9b允许fallback，最后**无条件消费传入7个descriptor String owner**；不能传borrowed数组。所有这些签名仅静态确认，无新增实机调用或cleanup ABI证明。

AA6FE0会刷新manager，不得当只读getter执行：先调用AFBE10合并product/catalogue记录，再依据宿主解析路径检查目录，走AAF620物理路径构造或AAF210记录fallback；最后在manager+30锁内发布列表。AAF620在首选版本未找到时也可设entry+128 fallback；AACCD0在fallback分支只要求name/vendor非空，否则才查版本对象并调其接口。因此 **manager列表总数／entryUsable=true均不足以证明安装或激活**。

AFBE10对703B10返回的Application读取+A8/B4为**连续280B product记录／数量**，按record+20的kind筛选“Voice Database”，再合并+B8/C4 catalogue。旧`SV_APP_FIELD_NUM_USED_VOICES`名称保留但旁注明确不是音源安装数；目前无runtime消费者。新增7宏集中layout，区分global DATA slot、惰性getter、owned lookup、可变refresh及选中Ref集合，**326→333**，旧值不变。修正sv_live.c／public注释中的错误归因；未改变工程引用枚举本身的16／8项和substring缺陷，也没有新增冒充真实inventory的公共API。

独立static-replay-v1 **136项通过**：19个whole-body字节、三处独立编码x64 source anchors、before来源保留、产品tokens（仅移除7新增unused定义）、旧宏／无新消费者、3对象archive逐字节相同、IDA证据身份。7条repeatable注释追加，MCP保存并7/7读回；ida-checkpoint-v1.json，当前IDB **1f87545b1730cdba08720fbf507a231e7f790a4596a6045d8d394987ee312e91**。最终来源／重放使用final-sources-v1／static-replay-v2；以实际报告终态为准。

工具问题保留在failures-v1.md：domain XrefInfo参考示例frm字段不适用于当前API；pickerPopulate输出标签实际是析构路径；首次readonly身份脚本混淆CIM与native100ns启动精度、把System32转发DLL也计为adapter，host-check-v1保留两项失败。修正为同CIM来源和精确安装路径后host-check-v2全7项通过，当前仍自有 **PID49876**、DLL **a3195a5d...babb881e5**、11轨原样副本、session inactive，无probe module、源／副本哈希不变。没有以失败断言推定宿主退出或重启。

下一步从已定位manager／product记录来源追踪**物理版本是否加载**与**激活状态**的独立宿主谓词／字段，核对同步锁、版本接口和owned pair释放，设计native只读快照及缺失音源反例。不能仅数manager／product／project条目，也不能以catalog文件或名字匹配补齐；skills中安装数组／硬编码表等旧断言仍仅是历史线索。其它C ABI／CRUD／临时态／ownership缺口继续保留。

## 最新：公开 voice/database C getter 与 JSON 修复（2026-10-18）

`captures/revalidation-20261018/voice-c-v1/`：progress，完整 goal active，无 commit／子代理。上一 goal turn 只交付 prompt 属于 no-progress；本轮重读目标并轮询原 SDK session27477，确认 terminal0 后才继续。遗留记录与 skills 的技术内容仍以实际证据裁决；before-v1 保存58份开始时来源，未覆盖既有脏工作树。

新增唯一读取 owner `sdk/backend/live/sv_voice.c`，移除 sv_live.c／sv_cores.c 的重复实现。四个公开 getter 在同步 GUI callback 内完成 RTTI（含 adjusted receiver）、Track→embedded mainRef、局部 float 位模式／preset 和有效数据库描述读取。六个 unset float 保持 NaN，显式负零保持；preset 不硬编码 Default，singers／spacing 不擅自 clamp。固定字段有界复制 UTF-8；不可读 NOT_READY、无效 UTF-8 INTERNAL、容量不足 UNSUPPORTED；成功才整体赋值，失败输出字节不变。不修改 session 或模型。

IDA static-v1 全字节确认 C13070 为 `(Ref*, out[7]) -> out`，每个 slot 为独立 String owner。709AF0 逆序释放全部7槽、不清空、没有 NULL 检查，旧 double 返回类型不是语义证据。因此新 owner 使用已验证的709960逐槽逆序清理，处理 partial／解码失败；不把 partial 交给 aggregate destructor。layout 宏仍326且旧值全部不变，仅补 typed signature 与旁注。

`sdk/core/sv_rpc_scalar.c` 统一 mock/live 的 sv_get_voice：同一 GUI callback 内 lookup→voice→database，传播首错；yyjson 保留 id／转义，NaN 键省略、显式零保留，非有限可见数拒绝。删除 legacy snprintf 分支；sv_set_voice 消费者现在先检查 getter 失败，不以未初始化值继续 mutation。本批未验证或调用声学 setter。公共结构／字段大小和导出名不变，mock 六 scalar 默认改为 NaN、preset为空；安装／激活清单仍不成立。

离线 test_voice_reads 实际包含新 owner，覆盖 GUI、adjusted receiver、NaN／负零、UTF-8／超长／protected page、partial／RAX异常、每槽清理及失败输出不变。test_rpc_voice 覆盖稀疏／零、escaping／id、首错／index／infinity／容量／parse。regressions-v3、sdk-build-v1、adapter-build-v1 均 terminal0；build-source-check-v1 三个实际 C object 与 archive member 3/3逐字节相同；built-sources-v1 冻结63份构建来源／产物。

deployment-v1 在 ownership／PID／启动时间／路径／监听／旧 DLL／工程原样哈希匹配后，仅停止旧自有72464，detached启动 **PID49876／GUI38396**，启动 **2026-10-18T22:46:40.80915Z**。新 DLL本地／安装 SHA **a3195a5dd459fdaa3d45d94459cfbc7b00c91243b4d2dad51576f72babb881e5**，已加载该安装模块。内部打开 deployment-v1/fixture/Sample Project.svp，源／副本 SHA **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**。

sdk-live-v1 session77214 terminal0：**3 native步骤／193 RPC／754探针检查**；worker22672调用真实四公开 getter，11 Tracks＋42 Refs共 **106正常C读取**，4 APIs×NULL对象／真实wrong type／NULL输出共 **12拒绝**，非NULL输出完整canary不变。42 official sparse voice读取、11轨 JSON读取及6种精确index错误。独立 sdk-replay-v1 **60,522项通过**，核对 raw请求／响应、native loaded字节、位模式、完整canary、文件预期与构建来源；重复66 Track／252 Ref／3108 Note快照不计作额外ABI。清理后inactive、10秒存活、无probe module、source/copy未变。

失败保留见 failures-v1.md：早期缺新 owner 链接、RPC隔离测试错误要求未知mock singer、编译警告及其修复；未通过放宽产品语义解决。2条 IDA repeatable 追加注释保存并2/2读回，ida-checkpoint-v1.json；IDB **ce586e163bea68175f49662f1e067ef31f4f396e1232188a24e9af5c73ed029d**。ABI／consumer／public旁注和 BRIDGE_JSON.md 已同步。最终来源与独立收尾使用 final-sources-v1／sdk-replay-v2，实际终态以该报告为准。

覆盖限于样本普通 attached对象、局部声学 subset及有效descriptor；adjusted receiver／超长UTF-8／部分失败在隔离测试覆盖，不冒充宿主实测。有效发声继承、preset switching／完整mode参数修改、任意pending／stale／foreign、分配失败和真实installed／activated声库仍未完成。继续其它ABI／CRUD前先核实相应读取、GUI／事务／ownership依赖，不能宣称整个goal完成。

## 最新：局部 voice 原生读取与非空 preset 删除保留（2026-10-18）

本批 `captures/revalidation-20261018/voice-reads-v1/` 有实际进展，完整goal active。上一轮track-retention收尾属于progress；本轮重读目标原文并重新核对PID／启动时间／监听／DLL。保留55份开始时源码／产物于before-v1，无commit／子代理。下方上一批“隐藏metadata尚未实机读取”是历史时点；本段补齐的是普通示例局部存储的证据，仍不证明C scalar getter正确或所有继承语义。

静态IDA MCP提取8函数、完整字节匹配权威unpacked输入。Ref C11930在Ref+C0调用C18EE0；后者初始化6项getter float为 **7FC00000（unset NaN）**，inherited byte+60=1、preset String+68=empty、singers int+B0=1、spacing float+CC=3F333333。Reference file reader C3A2A0将+C0传给C41CD0，writer C500B0将+C0传给C55350。声学JSON reader/writer处理preset/inherited；官方BADC30→BCBF20返回局部6项非NaN scalar／mode params／singers／spacing，不返回preset/inherited，也不在这里解析最终发声参数。文件loader对choirNumStems作1..16转换／clamp，不可拿它授权SDK setter静默clamp。新layout `SV_REF_VOICE_INHERITED=120h`、`SV_REF_VOICE_PRESET=128h`，都由该owner链推导。

扩展现有 native C helper 的可选 `voiceState`，仅在已有typed Ref的GUI快照内用ReadProcessMemory复制7个float位模式、singers、inherited和UTF-8 preset（诊断上限4095字节）。不调用已知有问题的C voice getter、不写模型字段。native-build-v1冻结实际源／headers／yyjson／命令／产物，编译通过；独立synthetic native-transport-test-v1验证错误启动时间拒绝及load/run/unload，未触及宿主。实机仍无Frida／debugger／host hook／输入模拟／新产品RPC。

初次baseline-live-v1失败原件保留：42引用raw字段和official投影均已符合文件，但工具错误要求对**已inactive session**调用finish也返回0。原生返回NOT_INITIALIZED(-1)，snapshotValid=true、11轨和字段保持、before/after inactive；随后同一错误使cleanup_failed。无删除／重启。修正控制器：先记录session.status，active才调用finish，否则原生read确认inactive，不能把跳过finish说成实际C finish。baseline-live-v2 **3 native步骤／176RPC／512检查**通过；独立baseline-replay-v2 **58,564项**通过后，才开始修改。

样例独立覆盖：42 Ref中2个非空标签均为Customized（track0 mainRef Soft、track8 mainRef Aggressive），9 inherited=true／33=false。6项scalar总共204个文件缺省，经原生读取确认为NaN；缺省分别loudness18、tension37、breathiness31、gender36、toneShift40、consonant42。singers只有1，spacing只有0.699999988079071。空／Customized两种标签及这组缺省得到验证，不扩张为任意preset、Unicode长标签、所有声学值／合唱配置或pending状态。

`retention-live-v1` session12344 **terminal0**，**27 native步骤／1,512RPC／3,862探针检查**。原样示例上实际C依次删除track0与track8，每项undo→redo→最终undo；两轨都含非空preset。9份完整official voice快照，加每步前后raw canonical快照；preset／inherited／6项scalar+spacing位模式／singers／完整可见mode params均按源文件推导，在删除后剩余轨及undo重建对象中保持。主组UUID按官方行为再生，其它C Track／Ref／7 Note字段也逐项核对。不是从旧bridge缺省标签推断隐藏字段，也未修改fixture voice子树。

独立 `retention-replay-v1` **541,568项**通过；加入IDA检查点的 `retention-replay-v2` **541,570项**通过。直接核对原始C请求／输出／driver日志／loaded完整字节、模型转移、typed bridge owner／索引／释放及文件预期。570 Track／2,184 Ref／27,024 Note是重复快照计数，364次official voice读取，不是独立ABI数量。最终内部重载原样副本、实际C finish后session inactive，11轨原始内容／raw voice恢复，精确进程再存活10秒、无probe module。源／原样副本SHA保持577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。

发现但**尚未修复／未实机调用**的C边界：`sv_group_ref_get_voice`仍将NaN变0、preset硬编码Default、忽略database读取失败；Track wrapper在caller线程做host span检查并拆开mainRef lookup/read。`sv_group_ref_get_database`只有span检查，db_get_main没有Ref RTTI；本批给它的对象来自已验证的typed GUI导航，不能据此宣称其wrong-type拒绝正确，skills旧“typed”措辞不能作为证明。`sv_get_voice`固定数值formatter在保留NaN后会产生非法JSON风险，因此修C读时须同时处理wire的缺省表示及descriptor错误；不能只改默认标签。定义／消费者旁注已立即更新，public头仅注明现有限制，未改变合同布局。

8条static及后续LIVE IDA注释保存／8条读回，`ida-checkpoint-v2.json`，IDB SHA **011b5196bfd60caf10823cd085c7471231a3005e194c8d222fd967c1ed6f0224**，输入仍a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3。324旧layout宏保持，新增2个只读诊断字段至326；排除新增定义后产品非注释tokens与before-v1一致，DLL/archive未变，无产品行为修改／build／deploy／restart。public/core guard与工具语法检查通过。收尾来源快照为final-sources-v1，扩展重放retention-replay-v3，须以实际产物终态为准。

当前自有PID72464/GUI75516，启动2026-10-18T21:50:39.8054600Z，ownership仍track-removal-v1/boundary-deployment-v1；安装／本地DLLd820d3557e6eeedc95c0de72b78bbe4d5c7455e036f35a6904c4749a1b3e1339。下一步修正typed GUI voice/database读取和NaN／preset／错误／wire合同，补实际公开C调用证据，再继续其它CRUD、pending/stale/foreign、所有权和真实installed/activated inventory。普通sample保留通过不代表整体goal完成。

## 最新：Track 删除内容保留、dirty 指示与 voice 投影（2026-10-18）

本批 `captures/revalidation-20261018/track-retention-v1/` 有实际静态／实机／独立重放进展，完整 goal active，无 commit／子代理。上一 turn 仅交付 goal prompt 属 no-progress；本轮已重新读取目标原文、复查工作树与原始证据，并轮询既有 session26381 确认恢复检查 terminal0，没有因观察间隔重复启动。下文旧“dirty／FX/database/完整曲线undo未验证”只适用于此前检查点；本段的具体覆盖仍有限制。

静态：IDA MCP 对 Track action76DF60、undo C175D0、copy C08820／Mixer C0BE50／Group C09E90／Ref C092B0 及 acoustic C18D60 完整函数字节与权威 unpacked 输入核对。删除快照在 action+50；undo 构造1568B新 Track 后复制／插入，主组 UUID 再生，不能期待 raw pointer／主 UUID 不变。C18D60 静态复制 inherited byte+60、retain/swap/release preset String+68 和 mode tree；对应 Ref+C0。但这两项隐藏元数据没有在本批实机读取，静态复制不等于它们的 live retention 证明。

纠正旧 dirty 注释：A865D0／A8B9B0／DA96A0 中 document+A8／B4／DC 是内嵌于 document+58 的 UndoManager transaction array／count／cursor，**不是 Track array/count/current**。当前 transaction[cursor−1]+18 的64位 timestamp token 与 document+2770 的保存标记比较，且受 A8B9B0 前置约束。F48F30→A28A28→A28880 从 FILETIME 生成 Unix秒×1000＋毫秒；不是对象指针或唯一 serial，同毫秒唯一性未证明。新增6个 layout 常量仅供 GUI 上只读诊断；未直接调用新 dirty predicate／title updater，未写历史字段。

数据库 C13070：有效输入 `(Ref*, out[7] owned Strings)`，RAX=out。空 name／非main／typed Track parent 时继承整份 main descriptor；非空 local languageOverride 同时覆盖两份 override String；version `-2` 继承，最终 `-2`→`-1`。`live-v1` 的 Natalie2/Hayden2 差异是把 effective descriptor 和文件 raw local 比较的 oracle 错误，保留失败。`live-v2` 因工具漏掉 attributes getter 固定输出的 phonemes空数组及两个 override空串失败；两轮各2 native步骤，没有删除，均存活恢复。数据库读取不证明安装／激活 inventory，也不覆盖所有 override/version 组合。

`live-v3/report.json` terminal0：**22 native步骤／15,418探针检查／35,559 RPC**。原样示例副本和仅 FX 子树变化的副本各执行 baseline、index=count拒绝、实际 C 删除 index6（Hayden，10 extra refs）、undo、redo、最终undo；合计2次删除、4 undo、2 redo、2拒绝，10份完整 official snapshots。C读取包括 mixer／26 FX scalars／effective database／Track／Ref／7 Note字段；official读取包括全部库组／主组属性、9类曲线完整点集／类型／模式、全部 Ref.getVoice 及完整 FX。删除／redo 时 timestamp mismatch 与标题星号一致，undo 返回 saved token／无星。读标题仅用 WinAPI EnumWindows/GetWindowText，无输入或焦点操作。本批使用冻结 native C/WinAPI driver/helper，无 Frida／debugger／host hook／新增产品RPC；synthetic transport preflight 为 native-transport-test-v1。

独立 `replay-v1` 保留 failed：到765,504检查时工具错误要求所有 vocalModePreset为空。样例有两份 Customized（track0 Soft、track8 Aggressive，均mainRef），不能删除文件字段来宣称全量保留。IDA 的141599938→B8D7D0→BADC30→BCBF20证明官方 getVoice 仅输出6项非NaN scalar、vocalModeParams、singers、spacing，**不输出 preset／inherited**。C41CD0／C55350 声学JSON reader/writer另外处理 +60／+68；不要混同 C1F240／C29670 的另一 attributes layout（+84／+88）。因此 verifier 明确保留 file-only metadata inventory 与未覆盖限制。现有 `sv_group_ref_get_voice` 仍缺 typed GUI边界、NaN缺省语义且硬编码Default，本批只旁注，未调用或宣称修复它。

`replay-v2`独立979,589项通过；加强 provenance／补声学copy字节后 `replay-v3` **979,591项**通过：468 Track／20,712 Note快照、4,510 attributes、3,474曲线／840点、376 voice、106 FX（是重复状态快照数量，不是独立ABI数量）。probe旧整数容差可能放过大时间值差异，维护源码已改为 expected int精确比较、float才用有限数容差；11项离线 comparator-test-v1 覆盖2^53／2^60相差1、舍入、bool和非有限值。live-v3冻结执行源码SHA **054d8f059e4d54c909a647cf0665874186d671b851ec3ba58822924fb89f559e** 保留，verifier用显式历史hash检查，未伪称旧运行采用新比较器；全部原始数据已用严格 verifier 重放，无须重复 mutation。

`restored-content-v1` terminal0，**4,907RPC／3,770比较**恢复全内容通过。最终工具 `final-session-v1` 在首个检查前因 sha() 收到str而失败，尚未查询／操作宿主；原失败与源码保留，修正后 `final-session-v2` **23检查**通过：实际C finish、11轨和历史保持、session true→false、GUI75516／worker分离、完整loaded byte ranges、10秒精确进程存活、无probe module。`replay-v4`将恢复raw重放、final session、IDA与build source等加入，**988,420项**通过。SDK public/core guard通过。

14条IDA注释保存并读回14/14，`ida-checkpoint-v2.json`，IDB SHA **e41b5b9bf1da76609d1ea5d673ab4a88f58d4b16ed8ca3ba2f134fa3c72247bd**，输入仍a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3。layout／消费者旁注同步。318个旧layout宏保留、仅增加6个诊断宏至324；排除这6个新增定义后产品非注释tokens与上次实际构建快照等价，generated目录和DLL/archive保持。没有产品行为修改／重建／部署／重启。

收尾 `final-sources-v1`58份来源／`replay-v5` **988,479检查terminal0通过**，包括当前源码快照身份；补台账后用final-sources-v2／replay-v6再核对，保留此前报告的历史时点。工具语法／相关diff空白检查退出0。

当前专用PID72464/GUI75516，启动2026-10-18T21:50:39.8054600Z，ownership仍track-removal-v1/boundary-deployment-v1/report.json；安装／本地DLL d820d3557e6eeedc95c0de72b78bbe4d5c7455e036f35a6904c4749a1b3e1339。源／恢复副本SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098，FX派生也保持；继续前重查实时身份。后续重点：隐藏preset/inherited元数据读取与保留、scalar voice getter的GUI／类型／缺省合同、其它CRUD、pending/stale/foreign、任意多窗口／克隆／渲染拓扑及真实安装激活声库，不能标记整体完成。

## 最新：Track 删除危险通知边界修正与原生实机验证（2026-10-18）

完整goal active，本批progress，无commit／子代理。下方单轨官方失败及普通多轨旧通过均保留。静态经IDA MCP重新核对完整函数字节：listener A80CB6比较oldTrack与current；A80CE7..D13从剩余Track选择非instrumental候选，候选初始NULL。activateTrack的current slot非NULL时，A853D4直接读newTrack+441h；这与旧PID52188的VEH RDX0/read441一致。Track+441h来自embedded主Ref+3F0h的Ref+51h；官方getter闭包141599DE8→B8D300→BAEBC0要求argc0／Ref RTTI、返回BOOL。`fallback-static-v1/v2/v3`、`last-track-fault-static-v1`和`remove-ui-static-v1`保留字节；几个直接UI dispatch自身没有该候选前置，但外层command enable尚未完整追溯，不能断言全部UI行为。BECBB0在count0跳过两循环，不能归为已观察NULL读的原因。

`sv_track.c`复用typed／GUI／session／official thunk／首错cleanup，通过官方instrumental getter预检current删除。无vocal survivor时返回 **NOT_READY**，先于undo boundary与模型删除；包括count1以及vocal+instrumental count2。非current伴奏删除照常进入官方路径。不自动造轨、不改current、不raw写模型、不patch宿主；这是明确记载的SDK安全拒绝与官方fatal Lua边界差异，不能说零轨行为已支持。原NULL／negative／wrong type INVALID_ARG与上界OUT_OF_RANGE保留。ABI定义旁、实际getter调用处、冷root getter消费点均补注释。

离线生产模块新增single／all-instrumental survivors、当前选择不可用、候选缺失、getter错误／错误tag、explicit retained边界。`last-track-regressions-v1.log`、`last-track-sdk-build-v1.log`、`last-track-adapter-build-v1.log`退出0，`last-track-build-source-check-v1`实际sv_track重编译与archive相同。先保留53份来源与产物，构建后56份；helper另在`native-build-v2`冻结源、头文件、yyjson、编译命令与产物。测试使用native C/WinAPI远程加载仅调用已导出的C API，没有Frida／debugger／host hook／新产品RPC。driver每请求核对PID／path／creation FILETIME，记录有界thread终态并卸载；synthetic `native-transport-test-v3`先验证transport和身份拒绝。这不证明所有进程注入环境兼容性。

新ownership `boundary-deployment-v1/report.json`：PID72464/GUI75516、启动2026-10-18T21:50:39.8054600Z，安装／本地DLL **d820d3557e6eeedc95c0de72b78bbe4d5c7455e036f35a6904c4749a1b3e1339**。替代已terminal的自有PID52188，未终止其它进程。内部加载该deployment的字节一致示例副本，源／副本SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。

首个`boundary-native-live-v1`仅read即失败：工具假设SDKsession inactive，实测cold getter lazy begin使active=true；没有实际删除。宿主保持存活／恢复副本，失败原件保留。v2把cold session finish记为显式C步骤，未改产品来迎合测试。旧`probe_track_removal.py`finally另修为恢复尝试及最终identity后才关闭原process handle，单独保留initial与final状态；只做语法检查，未运行其Frida路径。

`boundary-native-live-v2/report.json` **34步／3379检查**：完整样本C0／6 explicit／10删除，以及mixed vocal+instrumental中删除非current伴奏，共4次实际C删除；9次拒绝包括5参数／type和4危险前置（single/mixed × implicit/explicit）；12次C undo/redo。官方instrumental flags与源／派生文件一致；每步前后GUI75516读完整Track／Ref／7字段Note，操作从native worker调用；6函数完整loaded bytes与static一致，无native-entry hook trace。`boundary-native-replay-v1`独立 **32921项／68快照／508轨道／23332音符快照**通过，直接由file＋请求推导拒绝条件、删除／重建／UUID与连续状态，没有把probe的通过标签当oracle。

恢复后`boundary-restored-content-v1` **4907RPC／3770比较**全内容通过；`boundary-final-session-v1/finish.json`实际C finish、11轨保留、SDKsession true→false。原始示例、原样副本及两个仅选取源轨道的派生fixture均未被宿主修改；没有残留probe模块。6条IDA边界／LIVE注释保存并读回，checkpoint-v2 IDB **df6ed064a2e5d91468016869747601f86cae0e22289a0a5372ab5df9e06ac127**。最后只补注释／台账，收尾须核对与build snapshot的非注释token等价。

本批不证明dirty指示、FX/database或完整自动化曲线undo、pending/stale/foreign Project、任意listener／多窗口／克隆拓扑、声学／渲染或真实安装激活声库。未重放官方fatal调用，原失败依旧没有最终exit code或原始CONTEXT展开；不能把边界拒绝通过说成官方零轨成功。其余读取与CRUD清单继续。

## 最新边界失败：唯一轨道删除（2026-10-18，尚未修复）

普通删除下方通过记录只覆盖当时的多轨样本。后续 `track-removal-v1/last-track-live-v1/report.json` 在单轨派生fixture的官方 Lua `SV:getProject():removeTrack(1); SV:finish()` 中失败，状态 `restore_failed`；尚未执行实际 C 最后一轨删除。7步已记录，最后native事件为删除通知进入，无返回。原始失败不改写为通过。

`last-track-failure-v1/report.json`：精确PID52188 OpenProcess error87，监听0，最终退出码缺失；VEH记录GUI24564、C0000005、RIP140A853D4、RDX0、read@441。只读复查进程／监听均无结果，当前没有已确认可用的测试宿主，不能沿用下面“已恢复”的时点结论。handler_frame不是原始CONTEXT展开结果，stack_candidate更不是已验证调用栈。失败采集时源／原样副本／DLL哈希与普通批次相同，单轨fixture保留原件。

静态线索 `last-track-fault-static-v1`：A853D4检查新Track+441h；删除当前Track时listener寻找剩余非instrumental候选，可能传NULL。需继续确认完整条件，不能将危险状态仅归为count1。`empty-static-v1`显示BECBB0的count0循环跳过，不应归因为该函数解引用最后轨道。待补本轮指令核对、ABI旁注、IDA保存及精确修复；不得重复执行已知会崩的官方单轨参考。probe finally尚需保留原process handle至恢复尝试后，再观察退出状态。所有其它ABI复核范围保持不变。

## 最新：C Track 删除修复与实机核验（track-removal-v1，2026-10-18）

本轮 progress，完整 goal active，无 commit／子代理。上一轮已完成创建批次并指出删除缺陷；本轮移除 `sv_cores.c` 的 caller-thread raw core 调用，将 `sv_project_remove_track` 归入 `sv_track.c`，复用已有 typed／GUI／session／official closure／owned-result cleanup。所有模型检查在 GUI；typed Project、count上界、selected Track及current Project校验先于官方BODY，参数扩为int64后加Lua base1，结果必须VOID。保持原NULL／负索引INVALID_ARG合同；count以上OUT_OF_RANGE；派发或选中对象不可用NOT_READY；仅结束隐式session，保留首错及已有显式session。没有原始模型字段写入或直接删除ABI调用。

`sdk/tests/test_track_creation.c` 扩展实际生产模块边界，覆盖NULL／负值／INT_MAX／错误对象／缺失selected／无法派发／foreign Project、三个有效位置、显式session、错误结果tag、boundary失败和首错保留。隔离用例不代表实机所有权或foreign-project证明。`regressions-v1.log`、完整 `sdk-build-v1.log`、`adapter-build-v1.log` 均返回0；`build-source-check-v1` 两C单元与SDK archive成员2/2字节相同。`before-v1`保留50份既有来源／产物，`built-sources-v1`保留52份本批构建时来源／产物；最终产品仅增旁注，收尾verifier核对非注释tokens，没有不必要的重复构建。

ownership部署替换旧专用PID7896，新的 **PID52188/GUI24564**，启动 **2026-10-18T21:30:49.2619440Z**，EXE C:/Program Files/Synthesizer V Studio 2 Pro/synthv-studio.exe。本地／安装DLL **22348dfe12ef77e14dae35a9ce32d46c7f4d39a8df1d57b9e6b785c1eccabb20**，ownership=`track-removal-v1/deployment-v1/report.json`；当前内部恢复同目录fixture/Sample Project.svp，源／副本SHA **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**。只能在重新确认实时ownership后操作此宿主。

[live-v1](../captures/revalidation-20261018/track-removal-v1/live-v1/report.json) **29步骤／8624检查／4208RPC／116原生事件**通过，包含官方Lua首轨删除参考和三个实际C删除：首轨0、中间轨6（10个额外Ref）、末轨10；C implicit／explicit session正确，NULL／负值／count／INT_MAX／wrong Track类型5类拒绝均未进入BODY／core。共8次C入口（3成功＋5拒绝）、12次公开C history（8 undo／4 redo）。每步实际C读取轨道、引用、7项Note字段与独立文件／请求预期相符；非选轨道内容和shifted indices正确。undo重建模型和主组UUID，fresh UUID有静态构造复制链支持，不把旧raw地址作为持续身份。

官方BODY返回VOID、core index／history1、redo history0、holderNULL及插槽正确；D9B120通知的receiver／index／oldTrack／async0准确，进入／返回都在GUI，通知返回后才发生旧Track flags1析构。**14159D010描述符也用于插入通知**，undo时oldTrack=NULL，不能仅凭该tag称为删除事件。观察到该native通知不等于单独证明dirty指示、异步绘制或音频完成。

[verification-live-v1](../captures/revalidation-20261018/track-removal-v1/verification-live-v1/report.json) **42564项**独立重放，重新由请求与SVP推导612份轨道／28368份Note读数及所有C返回／通知／析构和重建状态。全部28个库组及451 Note另在 **最终重载前** 通过官方getter逐项读取，原始RPC保留，避免重载掩盖undo损失。[content-v1](../captures/revalidation-20261018/track-removal-v1/content-v1/report.json) 恢复后 **4907RPC／3770比较**通过；`verification-v1` **51329项**含完整raw内容重放、构建来源／archive／导出核对通过。最终带来源和IDA保存检查的收尾为 `verification-v2`／`final-sources-v1`。当前129个公共函数声明均在adapter导出，导出齐全不等于全部行为通过。本批无失败报告被覆盖。

原318个layout宏／非注释layout tokens、公共C ABI tokens及生成目录均保持。ABI定义与消费点已立即补STATIC＋LIVE限定旁注。4条IDA函数证据追加保留旧STATIC失败语境，MCP保存并4/4回读，`ida-notes-v2`／`ida-checkpoint-v2.json`，当前IDB **16ede4212d53008c6070de73d221e6a32baacc6e1a35d1df82adb8c22b2615fc**，input仍 **a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3**。

未覆盖：最后剩余轨道／零轨、pending编辑、任意stale／foreign Project／clone、独立dirty指示、FX／database及完整属性／曲线的undo保存、渲染／音频。上述限制不能被“正常删除通过”消除。继续复核其它创建／删除／修改入口、余下读取和真实installed／activated声库；本批不是所有C ABI完成。

## 续接：Track 删除静态核验（track-removal-v1，2026-10-18）

创建批次最终 `c-verification-v2` **20488项通过**。随后开始删除核验，当前只完成静态分析／旁注，没有执行旧C删除入口。`track-removal-v1/static-v1` 的4函数／1表由IDA MCP提取并完整匹配输入；继承名字／类型不作为签名依据。

closure141599358 slot2 B8FE50→B9F060 BODY，签名形态为(env-cell,Var*out,CallContext*)；argc1，typed Project、参数toInt减env indexBase，要求0<=index<Project+CC count，BEF3E0(project,index,history1)后返回VOID。core有效输入(Project*,int32 index,u8 history)，其返回值是日志清理结果、官方忽略；history1创建1648B action76DF60／Project.perform，移除owning pointer slot，post14159D010经D9B120、调用BECBB0并删除旧Track flags1。越界分支会从NULL+44h读数据，不能调用后再判错。C17520 actionRemove调用同core/history0；C175D0才重建插入。

`sv_project_remove_track` 消费者 **FAILED/PENDING**：没有GUI dispatch／Project RTTI／上界／session与正确boundary owner，仅凭MEM_IMAGE样式检查就caller线程调用core。ABI与消费点旁注已更新，行为尚未改；不在实机试探这个版本。下一步复用Track模块既有GUI/session/typed/invoker机制，先在官方BODY前完成索引及current-project验证，再覆盖错误拒绝、多个位置的populated Track删除／undo重建／redo／清理。group/note删除是其它路径，不能由此推断已核验。

新4条IDA注释保存并4/4读回，`track-removal-v1/ida-checkpoint-v1.json`，当前IDB **e5f8dd1be9f76d7195bf5affe7d8a7519ec64ce82ec7c7980af651ef79340e31**；只新增静态注释，创建批次20b9...IDB与20488报告均保留其历史时点。此静态阶段无部署／重启／模型变更。完整goal继续active。

## 最新：实际 C Track 创建／挂接（object-creation-v1，2026-10-18）

本批为 progress，完整 goal active，无 commit／子代理。以下旧批次的“未实现／当前”保留历史语境，以本段和可复现证据为准。

`sv_track_create`、`sv_project_add_track`、`sv_track_add_main_group_ref` 现由新 `sdk/backend/live/sv_track.c` 实现，取代 NULL／UNSUPPORTED stub 和旧 raw 构造／错误索引路径。C 工厂持有真实 native OBJECT owner；finish 保留，end／eval error discard／project open 清理，成功挂接后转交 Project 并释放 SDK wrapper。所有宿主读取、调用和释放在 GUI。使用官方 closures，addTrack 的 NUMBER 结果与 VOID setter 分开处理，未添加 raw 模型写入或猜测 free ABI。生成目录未变，原317宏值保留，仅新增 `SV_REF_FIELD_TARGET_UUID=0x48`，ABI 和消费点已补限定旁注；公共头非注释 ABI 不变。

静态 `c-getters-static-v1/v2` 复核四条 closure／BODY：Track.getGroupReference(1) 返回真实 owned 主Ref wrapper，getTarget 返回 owned Group；Project.getNumNoteGroupsInLibrary 返回 NUMBER，getNoteGroup 用 Lua-base1 numeric index 返回 owned Group。SV.create BODY BCA680 会 owning-copy 可选参数，synthetic borrowed shell 不适用于该位置。实际 C main-ref 创建保留 getter 结果跨调用，再释放中间 owner；library 校验依据存储 UUID 与官方 library getters，不凭 raw target 指针相等判断。

修复后的 `c-deployment-v2` 用已终止 ownership PID83240／空端口／安装DLL与源副本hash gates，未终止其它进程。新测试 **PID7896/GUI17356**，启动 **2026-10-18T21:14:49.9211090Z**；本地／安装DLL **a4bd167808c55169d848c4dcde076469a938de664b5a440a3dc1440625ae44c9**。当前加载 `captures/revalidation-20261018/object-creation-v1/c-deployment-v2/fixture/Sample Project.svp`，源／副本SHA **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**。恢复工作必须重新核实进程／加载路径／部署身份。

[c-live-v4](../captures/revalidation-20261018/object-creation-v1/c-live-v4/report.json) **40步骤／2948检查／8RPC／18次实际C创建挂接入口／483原生事件**通过。覆盖 NULL name、长Unicode／emoji／转义文本、显式与隐式session、finish保留、end删除、空Track与官方library-populated Track挂接、attached／NULL／wrong-type拒绝、detached main Ref成功返回C1后Project因UUID不在library返回OUT_OF_PROJECT、error／reload清理，以及真实RPC解码调用C创建挂接。三条成功挂接路径均公开C undo／redo／undo；redo确实重建主组UUID，不能要求原UUID保持不变。原生事件均GUI，C API入口允许caller worker；不声称视觉渲染或所有notification分支通过。

[c-replay-v1](../captures/revalidation-20261018/object-creation-v1/c-replay-v1/report.json) **6723项**独立重放，从请求与源SVP重新推导880轨道／3360Ref快照，核对C入口返回、consumed holder、Lua/C索引、所有权及逐代析构。[c-restored-content-v1](../captures/revalidation-20261018/object-creation-v1/c-restored-content-v1/report.json) 结束后 **4907RPC／3770文件内容比较**通过。`c-verification-v1` **20386项**进一步完整raw重放、核对build快照和产品tokens、实际PE导出；最终带来源与IDA checkpoint的收尾见 `c-verification-v2`。adapter当前129公共声明全部有导出；mock仅缺明确排除的 sv_run_on_main_thread。导出完整性不是全部行为验收。

SDK `c-sdk-build-v4.log`、adapter `c-adapter-build-v2.log` 成功；`c-build-source-check-v1` 四个改变的C单元与SDK archive成员4/4字节相同，`c-built-sources-v2`保留修复后build来源及产物。最终仅注释／证据工具／文档变化，不重做业务变更；收尾verifier核对产品非注释tokens与build快照。`sv_add_track` legacy RPC现在使用yyjson解析／编码、传播真实C失败和清理未移交owner，非空singer明确拒绝；没有假称绑定声库。

所有失败见 [c-failures-v1.md](../captures/revalidation-20261018/object-creation-v1/c-failures-v1.md)：v1为redo UUID工具假设错误；v2宿主消失，OpenProcess87但无退出码／异常RIP，报告incomplete，恢复未证明；owning optional wrapper错误单独确认并修复，终止因果仍未知；v3重载按地址计数误报，v4观察到原第3代析构→同地址第4代构造／析构→第5代构造，独立逐代检查通过。诊断代次不能推广为公共裸指针generation安全。

16处新的IDA函数注释追加保留旧文，经MCP save后16/16读回：`c-ida-notes-v1/annotations.json`、`c-ida-checkpoint-v1.json`；IDB **20b9a95f8df56e632c7df1ce14d54d6d2b157ce5a932369ca26c30bdc63f9919**，input仍 **a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3**。

局限／下一项：继续删除及剩余创建／修改接口的合法对象、父级、GUI、事务与所有权核验；Track非零unfinished、其它project／克隆／重复排序键、重入／分配失败／任意stale raw pointers仍未实机覆盖。完整读取缺口、真实installed／activated声库和其它controller／ownership问题继续保留，不能宣布整个goal完成。

## 最新：对象创建／挂接参考链（object-creation-v1，尚未实现 C 创建）

2026-10-18，本轮 progress，完整 goal active。证据根 `captures/revalidation-20261018/object-creation-v1/`。没有产品行为修改、构建、部署或重启；只修正定义旁注、增加六个静态 ABI 常量及维护核验工具。旧311个宏值保持。实际 C `sv_track_create` 仍为 NULL stub，`sv_project_add_track` 仍 UNSUPPORTED；旧 `sv_track_add_main_group_ref` 仍为 FAILED/PENDING，禁止实机试探。参考链通过不等于这些接口已经实现。

静态重新核对 SV.create 的 closure／BODY／factory、Track/Ref 构造、native handle 所有权及官方挂接。BODY 接受1..2参数，生成目录 arity2 不能表达这个可选参数，不手改生成表。Track分配620h，内嵌主组+120h属于Track，内嵌主引用+3F0h；目标Ref分配218h，构造(this,NoteGroup*,u8 isMain)返回this。native48B handle 最后持有者检查的是 handle+28h 控制块 strong(+8)==1、handle+18h 控制块 strong(+8)==2，以及模型detached；十进制40不能写成40h。裸指针不能在销毁其native wrapper后继续返回。

`factory-live-v2` 588检查／11步骤／6RPC，通过实际公开 C `sv_session_eval` 执行官方 Lua：Track一／二参数、default Ref、库组Ref和embedded主组target拒绝。两Track／三Ref均观察到最后handle release内部恰好一次flags1删除；主组target可构造，但官方attached Track.addGroupReference在core前拒绝。独立 `factory-replay-v2` 889项通过；原报告无逐Ref字段，不声称该次已覆盖它们。

`attachment-live-v2` 555检查／13步骤／6RPC：官方合法库组Ref和Unicode命名空Track挂接，C core分别返回1／11，BODY按Lua base1返回2／12；两holder清NULL，env释放不删除已挂接模型。每种路径公开C undo／redo／undo后，11轨和逐Ref投影分别符合独立源文件。独立 `attachment-replay-v2` 2,710项，286份C轨道快照／1,098份C引用快照／175原生事件通过。未覆盖populated Track、重复键、多工程或普遍过期指针安全。

插入并非追加：7742F0→C08320，Ref+38h次级接口slot1/2给出有符号int64范围起点／时长；普通字段raw+68h／raw+70h，非blickOffset+58h。时长=end-begin，负end经C0A8A0求effective end；snapshot及instrumental等分支只有静态证据。搜索在当前low完全同键时返回low+1，不能笼统替换lower/upper_bound。样本旧首extra范围begin2822400000，新Ref默认begin0，故插extras0／C1；同timeOffset不等于同排序键。`sorted-ref-static-v1..v5`完整字节匹配输入；同键未实机验证。

保留 `factory-live-v1` finally的Path JSON序列化工具失败、`attachment-live-v1` 探针错误追加／总数预期失败、`factory-replay-v1` 新增宏被不变检查误报、`attachment-replay-v1` 把Frida整数1要求为Python True身份的六项误报。修正只发生在工具／注释，没有改宿主或产品迎合预期。两失败live尝试恢复均有记录，v1不改成通过。

最后 `restored-content-v1` 4,907RPC／3,770文件内容比较通过，`verification-v1` 16,297项从原始RPC重新独立回放通过；源工程与测试副本哈希不变，10秒原进程存活。28条IDA函数注释追加、MCP保存、28/28逐字回读，checkpoint `ida-checkpoint-v1.json`，IDB SHA256 `ac81ddc91fe5138c251b8ab0cb6c01cd64f12a7db99e29a6a337188ece1ba6d5`。

最终来源留存 `final-sources-v2/`（30份），`verification-v2/`在上述raw回放之外核对每份归档／当前源码哈希及实际执行的attachment探针源码。公共/core guard及self-test、4工具语法、定向diff空白检查通过；六宏只有静态定义，没有生产消费者，不因本批重建部署。

下一项落实 C detached 创建对象的持有／清理合同，复用已验证的 native Var copy/release 和 session/GUI owner，不能泄漏持有者或返回已释放裸指针。现有bridge registry拥有wire token，不能不经合同分析就将它当C模型寿命注册表；现有session finish保留env，end／失败discard／project open销毁env，需覆盖全部清理入口。随后实现实际C创建／挂接，修复旧main-ref语义及导出，做相应边界、拒绝、通知和undo实测。其余读取／声库／删除／修改及完整ABI清点缺口继续保留。

## 最新：TimeAxis 四个 C 增删入口（timeaxis-crud-v1）

2026-10-18，progress，完整goal active，无commit/子代理。[本批证据](../captures/revalidation-20261018/timeaxis-crud-v1/)。四wrapper不再在caller检查模型；复用set_main GUI/RTTI/session/official owner，以新60h mutation span覆盖tempo重算读取的origin+58h。原58h getter span保持，两个meter BODY宏集中layout，补缺失adapter sv_timeaxis_remove_meter_mark导出。原308个宏值保持，仅新增3宏；公共C签名保持，参数规则沿用既有合同，未从旧skill表编造限制。生产边界新增四个实际wrapper及真实double packing，9次stub invocation/0失败，包括精确int64>2^53、dispatch拒绝、类型、短58h跨保护页、BOOL/VOID及清理错误优先级；仅隔离证据，不代替实机。regressions-v1、SDK build-v1和adapter build-v1均退出0，26份build源码及3个输出哈希留存在built-sources-v1。

static-v1四BODY/四表、cores-static-v1四slot2 invoker/六core、recompute-static-v1四函数完整字节匹配权威输入。BA22D0/BA1DC0分别转换int64 blick+double BPM与三个int32 measure/num/den，BODY没有数值范围检查。C07610/C07070是INSERT(index/-1)，C074A0/C06EF0是UPDATE(bool AL)，BODY仅在INSERT返回0时调用UPDATE；duplicate -1跳过，因此旧“通用upsert”断言被静态及实机推翻。原cores-static-v1文件标签insert/update相反，原始证据保留，新工具按地址解释。meter descriptor+Ch没有初始化，是padding，旧flags=1没有依据；两类24B descriptor的有效字段已与实际C调用的native参数逐项核对。

最终live-v2：823检查/115RPC/140步骤，20次实际变化、7次no-op、18次拒绝、36次history；verification-live-v1独立2857项通过，2256次C count/entry读、1210事件、987 official字段比较。新增前后/中间/负tempo索引0；mixed3/4、5/8、7/8、17/3 meter；duplicate返回VOID而内容不变；existing/origin(with others)删除返回BOOL true，absent含negative tempo返回false且无目标action/通知，C均SV_OK。C/official完整列表、秒数与独立SVP/Fraction/measure积分一致。官方范围与C拒绝合同分开记录；不向host传NaN/零分母试错。

extension-v1另822检查/89RPC/115步骤：18次变化、7no-op、18拒绝、26history；verification-extension-v2独立2935项通过。tempo与meter原点删除后以新值重新插入、全部下游秒数/blick及undo/redo正确；meter origin reinsert3/4走index0 INSERT+UPDATE，一次公开undo回到原点已删除状态，第二次undo恢复删除前。显式session连续两个不同setter保持active、不隐式finish，但各自仍newUndo边界；finish之后undo逐项撤销，不能把显式session等同单一undo事务。负tempo与meter原点均覆盖index0分支。

所有native模型调用和通知事件在GUI63960，primary axis与通知同步更新的mirror axis明确区分，primary记录undo=1，mirror观察undo=0。只证明post/dispatch相应14159D6A8/14159D6C0 descriptor及函数返回，未宣称绘制/合成完成。live-v1错误把不同axis的两份事件合计，负tempoindex0断言失败；宿主读数正确、恢复/10秒存活通过。verification-extension-v1在运行probe尚未完成finally时读取，缺messages字段退出1；原incomplete报告保留。工具已把新运行的passed推迟到清理完成，未改SDK迎合断言。详见failures-v1.md。

ownership deployment-v1验证旧PID65364后仅停止该测试进程，新PID81164（启动2026-10-18T20:26:19.867951Z），DLL b561a572022583b355a188d05ed03f1cc8ecb12f1345a82c90861a382733cd1e；DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP。两成功轮次均内部恢复字节一致的deployment-v1/fixture/Sample Project.svp；源/副本SHA577adfb...保持。最终restored-content-v2另外4907RPC/3770比较通过，verification-v1重新播放raw全内容并合并扩展/构建/当前身份/保存IDA共16548项通过。18条IDA函数注释保存后18/18回读，ida-checkpoint-v1，IDB SHA3d22f95cbc6e4ffd8d5fe8e24bb33661605b204fced0f59002de73fd5e74f9f0。ABI/descriptor/span/实际调用点旁注已同步，最后只改注释和记录，没有再次部署。

仍未覆盖最后一枚tempo/meter删除、非整blick分母的整数截断/溢出、任意极端BPM/int64、并发/悬空/detached TimeAxis或render完成；不因当前四入口通过宣称完整TimeAxis合同或完整goal完成。余下adapter缺失公开导出sv_track_add_main_group_ref与sv_track_create，对应实现仍是未验证裸host构造/插入与NULL stub，不直接试调用。继续官方SV.create/Track.addGroupReference/Project.addTrack的factory、离体所有权、附着、删除与undo链调查，以及其余读取/真实声库/ownership/controller缺口。

## 最新：歌词/音素 C 写入与 String ABI（note-text-setters-v1）

本批progress，完整goal active，无commit/子代理。[证据目录](../captures/revalidation-20261018/note-text-setters-v1/)。以已验证的文件/official/C文本读取和真实Note选区计数为前提，修复四个文本写入入口。原_in_group只检查可读后丢弃group参数，bare还在caller读Note；现在全部经host_set_note_value的共享GUI/type/actual-parent/pending/session owner，避免另造事务。bare NULL文本继续清空，grouped NULL group/text返回NULL_PTR；wrong type/parent及无效UTF8返回INVALID_ARG，真实pending返回NOT_READY。两个grouped遗漏adapter导出补齐；公共C签名未变，mock group简化仍单列。

静态提取BBDFF0/BBD1B0、两个slot2 invoker和String构造/转换/释放，共7函数完整字节及3表匹配固定输入。两个BODY(&env,result,CallContext*)接受一个string-convertible Var，真实父组/2C0/实际index，C109B0/C104F0(group,index,-1,1)；Var+28h将owned String转入Note+48h/+50h，释放旧文本，post descriptor14159CC60同步交付。BODY未验证音素词表，不能将文本存储正确等同发音正确。

String ctor 8059A0有效签名返回out-slot指针(RAX)，release709960为void(String*slot)，不清slot；String Var转换7FDA00复制并retain，空singleton除外。两个类型集中layout，四消费者迁移，两个隔离fixture同步真实返回类型，原308个宏值保持。签名整理令sv_thunk.c/sv_live.c优化汇编变化，signatures-equivalent-v1正确保留failed，没有换成不准确void返回或归一化指令来强行通过；因此用SDK build-v3/adapter build-v2重新构建、ownership deployment-v2重新部署，并执行live-v4。19份产品build源码留存，最终只追加旁注与文档。

最终live-v4：784检查/4,067RPC/168步骤，19次实际C写入/24次拒绝/51次history。四入口、两枚index3/11、Unicode/emoji/引号反斜线、长lyrics905字节/phonemes600字节、empty/NULL-as-empty bare、冷及显式session；空字段先seed再清空，逐步undo/redo/undo并额外undo seed。每阶段全组12Notes的5字段与独立SVP/唯一目标delta及actual C/official一致。Frida自有caller输入buffer在C返回后清空（不是写模型），新值/历史仍正确；constructor与String-convert实测RAX=out slot、原生文本指针不同于caller、owned copy+1。

SDK文本参数release只执行一次原子减引用：从静态确认709978 LOCK XADD [RCX],EAX(-1)后的70997C观测原子旧EAX。不能用函数前后全局refs相减：live-v1错误要求BODY后refs=1，实测5；live-v2又错误要求entry/exit差-1，实测6->4，背景所有者交错。两轮failed与恢复/原始事件均保留，未改SDK迎合断言，也未据此宣称额外引用全部分解或无任何泄漏。String release exact-operation证据与保留值/历史共同支持本批参数所有权结论。

每次C写入观察真实group/index、counter0/1/1/0、commit -1/1和目标Note的14159CC60通知，四个已注册listener进入并返回；不声称异步绘制/AI完成。24拒绝包括UTF8/NULL/type/parent和四入口在真实selectNote→BFAE90(flag0)产生的pending下拒绝；无begin/BODY/newUndo或模型/session/history改变，再BFAD20清理。

verification-live-v2独立重放6,697项通过，覆盖12,096 C scalar读/8,064 C text读及3,908事件。content-live-v2在内部恢复副本后另4,907请求/3,770文件比较通过；最终verification-v1重放raw content、current identity/DLL、19份build源码、宏/签名/导出和IDA保存证据。SDK首轮12个fixture计数误断言、早期IDA字面量语法拒绝及汇编不等价见failures-v1.md，全部保留。源码工程与副本SHA256保持577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098，10秒存活/清理通过。

7处IDA函数注释追加并MCP保存后逐字回读，ida-checkpoint-v1.json，IDB SHA256 c9c081ecb58516c38fa46f4e5a482181597326cdbff507a844a22e08f2802e92。layout、实际消费者及live AGENTS旁注同步。当前ownership/PID见SESSION_STATE.md；旧构建的live-v3不能替代最终机器码的live-v4。

下一项：剩余公开adapter导出sv_timeaxis_remove_meter_mark、sv_track_add_main_group_ref、sv_track_create及其真实行为/创建删除前提。后两者当前分别有未经本批核验的裸调用路径/NULL stub，不直接试探。全面读取/真实声库/其它ownership/generation、detached与重排碰撞、显式多操作事务分组、全controller等仍未完成；这批文本存储和单次撤销通过不替代那些范围。

## 最新：公开 C Note 数值写入修复（note-numeric-setters-v1）

本批progress，完整goal active，无commit/子代理。[证据目录](../captures/revalidation-20261018/note-numeric-setters-v1/)。已先沿用并重新核对Note读取/真实选区计数证据，再修复已判错的数值写入；不把本批当作所有读取、增删改或全部ABI完成。

IDA静态重新提取BBC310/BBCE80/BBCAD0及三个closure slot2 invoker，完整字节与固定输入一致。它们是BODY(&env,result,CallContext*)，不是直接scalar函数；pitch转int32再检unsigned<=127，duration要求positive int64，onset BODY没有负值拒绝，SDK继续履行显式onset>=0合同。父对象来自vt[3]/ParentObject RTTI，实际index来自provider；group+2C0非零走脚本错误分支。正常attached路径走C109B0/notify/C104F0(group,index,-1,1)。

六个bare/_in_group数值入口及direct pitch别名现在共用已有scalar owner的官方closure调用，删除旧raw callbacks/手搭Note事务。父组/类型/identity/pending检查和全部模型读取在GUI内；_in_group要求实际typed父组。冷环境在begin后检查并接线真实env+8，显式session保留，隐式session完成；结果Var按owned结果清理并保留首错。父查询typedef集中layout；原308个宏值不变。既有静态self wrapper仍非通用可重入实现，没有据此声明其它scalar路径全部通过。

SDK build-v1/v2及adapter build-v1/v2退出0，生产切片边界测试0失败/15invocations/15cleanups，覆盖>2^53 int64、调整后的RTTI、dispatch/session/cleanup错误等。live-v1保留失败：探针初始化发现DLL缺少三个numeric _in_group导出，尚未调用setter，宿主存活；另有清理调用未初始化script的工具错误。修正工具初始化标志并在active adapter def补齐这三个已修复入口，重建部署。剩余五个公开adapter导出缺口：lyrics_in_group、phonemes_in_group、timeaxis_remove_meter_mark、track_add_main_group_ref、track_create，未标通过。

live-v2为1,074检查/2,495RPC/187步骤：实际C七入口、两枚索引3/11、fractional pitch及0/127、onset+16/duration-16、冷隐式和显式session。17次成功写入/51次undo-redo-undo，全组12Notes的实际C与official读数对应独立SVP值及唯一目标delta；prepare/commit的实际index与group正确、counter0/1/1/0、commit -1/1，同步Note通知到四个listener进入并返回。37个NULL/类型/父组/bounds拒绝及7个真实Note选择prepare(flag0)期间的NOT_READY拒绝，模型/session/history不变且不进入BODY/begin/newUndo。真实prepare/commit后清理，不写模型字段或伪造controller。

独立verification-live-v1重放5,447项全过，覆盖13,464次C scalar读取、3,062条调用/通知事件。content-live-v1另4,907请求/3,770比较，内部恢复后的完整示例与文件匹配；源码工程与副本SHA256保持577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098，10秒存活/清理通过。verification-v2保留19,059项中的1项工具失败：移走行尾注释后宏值尾随空白不同，被误报为值变化；修正strip后最终verification-v3重放完整content原始请求，并核对最终旁注与实测源码语义、导出、部署和保存后的IDA。

八处IDA函数旁注保留旧文追加，MCP保存后8/8逐字回读；ida-checkpoint-v1.json，IDB SHA256 9c9c2233dda8a67767b5e55b84119b41bf9cbb7e7520715a8cf37688849cd77d。layout及实际消费者旁注已同步；末尾只改注释/记录，没有无理由重建。当前宿主/ownership见SESSION_STATE.md。

限制：仅非重叠attached sample Notes；detached实机、跨索引重排/碰撞、极端时值、render/AI异步完成、任意stale指针和嵌套回调未证明。下一项继续清点并处理余下公开接口/宿主ABI，包括text _in_group父组合同及导出、创建/删除路径的读取/事务前提；真实声库、其它读取/ownership/generation和完整controller缺口继续保留。

## 最新：Note 选区快照与父级计数（selection-parent-counters-v1）

本轮progress，完整goal active，无commit/子代理。[证据目录](../captures/revalidation-20261018/selection-parent-counters-v1/)。静态确认三种不同字段：NoteGroup+2C0是Note快照计数；BF7380/C09650的另一类子对象快照操作+2C4；Track引用事务C10350/C0F780操作Track+618。后两种正计数没有在本批实测，不能把三者合并成全局锁，也不能把BF7380称为Note prepare。

`live-v4` 使用原示例库组f414bf62-a074-4a67-9d48-041c6cb08bd0、track6/ref1。official selectNote/getSelectedNotes取得真实单Note（index3）与双Note（index3/11）选区；GUI50972核对selection=editor+C8h、NoteSelection=selection+38h及实际C get_note对象。BFAE90(NoteSelection*,flag0)准备；BFA7F0(NoteSelection*,int64 dt,int32 pitchDelta,unused placeholder,actual Ref*第五参)移动；BFAD20提交。没有伪造selection/event，没有调用已判错数值SDK setters或写模型字段。

非重叠+16局部blick/+1半音，整组12Notes的规范字段、公有C pitch(double)/onset/duration、official getters逐阶段与文件比较。move后canonical是新值，C/official仍是旧快照；commit清除active118h和clone130h后才返回新值。group+2C0分别0/1/1/0、0/2/2/0，每个C109B0/C104F0入口/返回+1/-1；commit输入group/index/-1/1，移动每个Note有同步通知。未选Notes及全部duration保持文件值，2C4/Track618始终0。flag1会额外清零duration，仅静态，未调用。

219检查/607RPC/1008实际C标量读取/6实际C history/84native事件；两组undo/redo/undo通过。独立verification-live-v1从raw重算3890项通过，恢复后重新取得owners读取全部12Notes与文件一致。源码/副本哈希及10秒存活通过，source不保存。失败static-v2非函数地址、live-v1工具宏/export、v2嵌套Unknown handle要求qualified getter、v3把公共double返回误声明为int均保留；前三个live失败均未进入native prepare/move/commit，没有据工具错误改SDK。

新增7个无生产消费者的layout常量，原301值保持，旁注同步；sv_cores.c仅给已知错误legacy bare/in_group消费者补FAILED/PENDING旁注，解释现有原始写入、缺GUI/RTTI/idx=-1路径不可实测，行为未变。12条IDA函数注释保存后逐字回读；IDB SHA256 8fca5c89e2d1d26ae176ee3125bda774dade0409c995e26755758038343d4a31。没有构建/部署/重启。完整BF5920跨域/GUI event、子对象2C4、Track引用counter、碰撞/resize/负值边界仍未因此证明。

下一步应优先利用这些读取/guard前提修复已判错的公开Note数值bare/_in_group官方路由，再验证合法值、拒绝、通知和undo；完整controller静态调查可继续，但不能要求先伪造UI事件。真实声库、其它ownership/导出及全面查增删改继续未完成。

## 最新：曲线选区 prepare/commit（selected-points-controller-v1）

本轮progress，完整goal active，无commit/子代理。[证据目录](../captures/revalidation-20261018/selected-points-controller-v1/)。补提取构造、未完成编辑判断和clear helpers，逐函数IDA字节匹配flat-RVA。primary COL141617960/offset0及constructor确认vtable14159D2A8，slots9/10/11为has-content/has-unfinished/clear(commitFlag)。clearAll返回BOOL且可提交未完成Note/pitch/curve编辑，不能当无副作用清理；本批未调用clearAll。

`inspection-live-v1` 34项检查：官方getSelectedPoints成功cast取得selection*，GUI50972核对editor+C8h，weak handle180h解析的Ref与C选择的track6/ref1一致，official UUID/offset与文件相符。E8h/countF4h为选点set指针数组；32B set为ParamID0/suffix8/key-array10h/count1Ch。getter可创建缺失set，commit替换set对象和数量（首次12变9），不能缓存这些子指针。

`live-v3` 在样本f414bf62-a074-4a67-9d48-041c6cb08bd0的4个mouthOpening点上，partial2/all4已有blick keys，经BF89A0(selection)、BE0E70(curve,+16,0)、BF8410(selection)。四树／公开C getter／独立文件+16预期一致；选点列表准备后清空、提交后填入移动keys；BF9410 bool依次0/1/1/0，official hasUnfinishedEdits前后false。curve-only方法和目标core入口均在GUI观测，shift/commit有同步曲线通知。完整GUI事件、Note drag、parent unfinished counter仍未实测。

bridge不支持数组参数，`live-v1` selectPoints以-32602拒绝，保留原响应。因此成功选点只验证底层BFE400，不宣称official selectPoints BODY通过。B9AE60静态调用链证明BFE400接管ParamID suffix及JUCE key buffer；探针用宿主703490分配临时参数、type8/empty singleton suffix，native内精确buffer释放一次、header count归零，选点本身不改曲线值。没有写模型字段或修改桥接合同。

`live-v3`：133检查、49 RPC、100实际C曲线读取、6实际C history、2456事件，两组undo/redo/undo读回文件/+16正确。all暂存时C count0而selected有4点，保留official base0早退限制。[verification-live-v4.json](../captures/revalidation-20261018/selected-points-controller-v1/verification-live-v4.json)独立1584项通过，新取bridge owners复查恢复后曲线、空选点、无未完成编辑；source/copy哈希和10秒存活通过。

失败保留于failures-v1.md：vtable发现v1误读selfRVA、v2过严过滤；live-v1参数拒绝；live-v2全局free观测使两段history trace溢出，原passed标签不足。live-v3无丢失；复算v2/v3修正跨线程cleanup相邻假设及把worker caller当getter线程的问题，没有为复算器修正重做实机修改。

layout原285宏值保留，新增16个无生产消费者的常量和定义旁注；非宏代码/public header/curve reader未改，不重建部署。13处IDA函数注释追加保留旧文，保存后13/13回读；ida-checkpoint-v1.json，IDB SHA256 faac9015159513d82113550326dea4335eebb0f3b0bb872d9488015231f839ce。完整controller/parent计数、真实安装声库、Note错误setter、其它ownership/导出及全面CRUD仍待完成。

## 最新：修复 editor 选择前提（selection-controller-v1）

本轮 progress，完整 goal active，无commit/子代理。证据 [selection-controller-v1](../captures/revalidation-20261018/selection-controller-v1/)。继续临时编辑控制链时，确认旧 `sv_editor_set_current_track` 把Project当Document并遗漏两个参数；`sv_editor_set_current_group` 将flag/ref反序且绕过官方聚焦行为。已删除这两个错误直接调用，改为同步GUI验证Editor/Track/Ref、当前工程可达性、env begin/wire及官方单参数MainEditorView setter闭包。NULL editor取active view，NULL target -2、错类型 -3、工程外对象 -4；后者仅隔离测试。调用方需保持view/model存活，不声明悬空指针安全。

通过IDA MCP提取B972F0真实注册和两body/两trampoline，按字节核对单参数closure `14159BB60`/`14159A650`。扩展维护中的bounded extractor识别显式load/cmp arity，默认FX提取入口保留；原生成输入能逐字复现原C表后，仅新增两条MainEditorView.setCurrentTrack/setCurrentGroup，371项目录。公共签名/导出/layout285宏值均保持。旧宏名PROJECT_SET_CURRENT_TRACK实际receiver=Document，旁注明确历史误用。

新setter需要同时持有self/argument包装器；复用旧single-static shell两次会别名。`sv_thunk.c`共享初始化器支持两份调用内links/weak token/wrapper，官方setter同步结束前有效，不交宿主refcount；只接受VOID结果、清理异常owned结果并拒绝借用参数别名。旧单壳消费者未整体迁移。新增editor生产切片0失败/5official invocations；生产wrapper切片0失败/4native calls/3result cleanups，含嵌套调用及legacy wrap后原self/target不变、错误tag/借用结果/NULL。SDK build-v1、adapter build-v1和规定离线回归通过，三处改动编译单元当前源码重编译与实际libsv_live.a成员逐字节一致（build-source-check-v3），不因之后仅注释修改重复部署。

ownership确认后仅停止旧PID44108，部署新专用 **PID23516/GUI50972**，启动2026-10-18T19:04:54.9090190Z；DLL SHA256 `4dc40e12bb1d27b5d2b1776dcac07acb7744cf50d569fcd3ab3ab808c0b7fb61`。native内部加载byte-exact副本。`live-v2` **59真实C setter/437checks/484读RPC/4 lifecycle RPC/549事件**：覆盖11轨及42引用（main0、extra1..N、逆序跨轨组切换）、NULL editor默认、两个cold env setup、6NULL/错类型拒绝。每个正常setter的body看到独立wrapper/cell/raw self/target；Doc(doc,track,flag0,NULL)及focus(editor,refIndex,flag0)在GUI实测，官方name/UUID/offset、SDK和文件预期一致。independent verification-live-v1从原始数据复算2273项通过。view通知含同步及async1分支，不推断全局paint/音频/完成排队。

官方限制已实证并在public合同及layout旁注：instrumental轨activation被忽略；其group请求仍focus当前vocal轨main，虽然返回VOID/SV_OK。状态 `passed_with_official_navigation_limit`，不伪造requested target读数。SDK不额外建立undo boundary/finish，但原生navigation可结束已有临时编辑；本批normal-state不证明该路径或“所有选择无undo”。mock保留其历史简化选择行为，不作宿主等价证据。

live-v1通过384checks但未比较官方group target UUID/offset，原记录保留，v2补齐后再跑；static非函数入口、两次新测试编译/一次旧测试link桩、build source extraction失败均保留，见failures-v1.md。内部恢复副本/10s存活/源及copy SHA256577adfb2…6098通过；首轮恢复后的restored-content-v1另4907RPC/3770文件比较通过。14处IDA注释保留旧文并保存14/14回读，IDB SHA256 `9b3eb89e556df7b7a578258e5beb6f9ed3d8bddfc052b81e68f5f1cb5437a599`；ida-notes-v2澄清undo措辞，v1不覆盖。最终verification-v1及其sources保存raw回放、构建/宏/目录/导出/当前身份/guard和源码证据。

控制链新静态结论：BF7110的旧label selection_prepare_virtual未获xref/指针引用证明，禁止据名调用。D18400实际按BF89A0/BFAE90/BFD180/BF7380准备；参数曲线CDE680的mode2只BF89A0，CDE130在mode2调用BF8410，不能混用Note/curve/parent unfinished路径。controller本身尚未实机调用；本批先修复其必需的view选择前提。下一步在新宿主、正确样本引用上继续选择点/prepare/finish的接收对象及生命周期核验。Note数值C setters仍有GUI/type/官方路由缺陷；真实声库、其它所有权/generation/未验导出及完整CRUD仍待完成。

## 最新：Automation 临时 selected 树（automation-overlay-v1）

证据 [automation-overlay-v1](../captures/revalidation-20261018/automation-overlay-v1/)。本轮 progress，完整 goal 仍 active。静态指令和 flat-RVA 输入字节确认四棵树：50h/58h=current未选点，60h/68h=临时selected点，70h/78h=selected原始快照，80h/88h=完整working map；48B节点为三链接、nil19h、int64 blick20h、float value28h。BE1220有效输入是 `(Automation*, borrowed JUCE array<int64>*)`，数组16B/data0/capacity8/count0Ch；选择项是已有blick keys。BE0E70是shift，输入int64时间和XMM2 float值差；BE09F0是commit，通过C17830点action和虚函数perform记录undo，拷贝working回current并清理三棵临时树。三函数返回均由调用方忽略，不把反编译返回类型当合同。旧提取标签tree_restore/tree_move含义有误，保留原证据并在注释纠正。

BE55B0的R8B不是overlay开关：仅传给sort76A400，其partition/heap/three-point路径忽略该comparator占位字节。base count为0直接返回空，即使selected有点；非零才合并并按blick排序。range BE48C0第四byte则确是include-selected，官方getPoints传1，但有同样base=0早退；本批未直接调用copy/sort/range/selection helper。当前SDK继续调用官方getAllPoints，不为“读全”而合成隐藏点。

`live-v3` 在ownership PID44108/GUI14388、原DLL811d5814…af9e8下测试样本库组 `f414bf62-a074-4a67-9d48-041c6cb08bd0` 的4个mouthOpening点，partial选中间2个、all选4个，原生shift均为+16blick/零值差。使用独立文件预期，GUI中before/staged/shifted/committed四树及公开C读数一致。partial getter计数4/4/4/4；all计数4/0/0/4，中间仍有4个selected点。明确状态 `passed_with_official_read_limit`，不称完整临时态读取支持。每个原生stage/shift/commit入口、同步curve通知、owned官方结果和adapter-origin清理都有实际GUI事件；两组公开C undo/redo/undo及官方读数往返符合文件/+16算术。76次C count/point读取、6次C history、20读取RPC、4外层lifecycle RPC、892事件；independent `verification-live-v2.json` 复算2870项通过。

保留transport首轮落盘失败、live-v1空events覆盖缺口、live-v2启用traps:all后仍无嵌套事件的明确失败。live-v3改为同步SDK dispatch的NativeCallback，并在修改前先要求只读事件齐全。复算器v1的14项失败是跨getter地址复用被错算为重复释放；v2按adapter调用来源及紧邻owner清理核对，原数据/产品不改、不重跑实机。细节见failures-v1.md。

内部重载byte-exact副本、源/副本哈希577adfb2…6098和10秒同进程存活通过；`restored-content-v1`另4907RPC/3770文件比较通过。layout原272宏值保留，新增13宏，对应旁注、sv_automation.c和public header合同同步；产品只有注释及未被生产调用的新宏，无重建/部署。10处IDA函数注释保留旧文后追加，保存并10/10逐字回读，IDB SHA256 `40107a877d0204462766d3e6eb8609b4372bb2d81913b0457ebf9478a0127321`。最终原始数据回放、guard、身份及来源快照入口为verification-v1.json及verification-v1-sources。

范围限于curve core staging，不包含完整GUI拖拽/选择controller或父级unfinished计数，不证明碰撞、非零valueDelta/越界、并发生命周期或public setter。selectPoints/blick keys的controller链仅静态线索；已判错SDK selection setter和Note数值setter不得直接live试探。真实安装/激活声库、其它所有权/generation/未验证导出及完整查增删改仍待完成。

## 最新：完整 FX 公开 C 读取（fx-sdk-v1）

旧 `sv_fx_params_t` 缺少3 filters/q、独立lowShelf和reverb type，且包含官方getter没有的compressor release/gain、reverb damping，不能作为完整读取合同。保留旧ABI，新增 `sv_mixer_get_fx_params_v2`/`sv_fx_params_v2_t`，完整200B caller-owned snapshot，26标量及全部filter顺序；数值直接保留官方double输出，不推断单位/合法写入范围。旧live API仍UNSUPPORTED，mock v2明确UNSUPPORTED。新增模块 `sv_fx.c` 在同步GUI内做Mixer RTTI（使用调整后指针）、env begin/wire、生成目录官方零参数closure、严格schema解码和外层owned结果释放；不调用猜测DSP字段、不经JSON、不finish既有session、失败不改输出。公共旧结构/签名不变，adapter/mock导出及两套构建已更新，mock def工具重生成。

`static-v1/v2/v3` 6函数及closure表再次核对IDA/输入字节；C56AA0对source+36..72步长12生成恰好3filters，C4FD10写freq/gain/q。定义旁注已列签名、证据和限制。隔离生产reader23调用/23owned releases/0失败，含错类型/调整this、缺失/额外/重复键、不可读子结构、错误tag/filter数量/未知type、派发/session/wrap/invoke/cleanup错误和失败保留。完整SDK/adapter build-v1及离线回归成功；built-sources-v1保存11个实际compiled inputs，之后产品仅旁注。

`sdk-live-v4`：实机PID44108/GUI14388，示例及FX-only变体各11轨，112真实C worker调用、144读取RPC及外层6条lifecycle RPC。正常/重复完整snapshot与独立项目文件及官方结果相符；NULL/错误Track拒绝，两个cold env重建，所有宿主type/getter/cleanup位于GUI；输出guard及caller-owned allocation跨后续调用/GC保留。变体覆盖全部effect开关、非零room/compressor/reverb、正负EQ gains和三种reverb type。原始请求/响应、raw C输出、native事件、工具快照均保留，verification-live-v1独立复算6519项通过。恢复字节一致示例副本、10s存活、源工程未改；content-live-v1另4907RPC/3770文件比较通过。不能由此证明FX setter/undo/音频或临时编辑态。

旧PID46284终止后超出5秒观察窗的deployment-v1失败保留；安装DLL未被替换。受限resume核对旧ownership/全部哈希并取得OpenProcess WinError87、零监听后，才完成deployment-v2，不从超时推断退出。6项离线resume guards通过。sdk-live-v1printf辅助程序编译失败、v2遗漏shared probe evidence初始化失败、v3原11项分配owner失效retention失败均保持；v4只改探针base owner，不改产品来迎合检查。见本批failures-v1.md。

4处IDA函数注释已保存并逐字回读，ida-checkpoint-v1.json；IDB aa097bf1d2d2a323f7411ef733d11159ea421ee53d030999f5eb34a27bec5944。最终当前状态/构建/导出/原始content复算及源码快照见verification-v1.json和verification-v1-sources。全部goal仍active；后续读取缺口、数值C setters/selection错误、真实声库/所有权/其它导出及完整增删改未因此完成。

最新notification-chain-v1已修复public history的GUI/type边界，实机worker调用、同步模型通知及undo/redo/undo通过；具体范围和新宿主见SESSION_STATE.md。下方各批为范围受限的独立证据，不代表完整goal完成。

最新为文末 session-foundation-v1：同步只读source/生命周期和错误恢复的实机批次已通过；完整goal未完成。当前宿主和复现命令见SESSION_STATE.md，不沿用下文历史PID。

2026-10-18，Synthesizer V Studio 2 Pro 2.2.1 / build 131585。按用户指示，旧记录、skills、源码注释和 IDA 名称／类型仅作线索；先以已加载的根目录示例工程验证读取，每个已复核定义旁补上结论和证据。

## 最新：项目路径 JSON 解码修复（project-open-json-v1）

最终 verification-v2 已通过14,671项检查；v1唯一失败为验证器把新增注释保留的5个空行当功能修改，原失败／source snapshot保持。修正比较后产品代码／DLL未变；最终文档与源码检查点见verification-v3。

证据 [project-open-json-v1](../captures/revalidation-20261018/project-open-json-v1/)。根批次原 Unicode escape 失败已定位为旧 json_get_string 原样复制 escape；SDK／native loader 的 Unicode 路径能力由同 DLL 的字面 UTF-8 成功隔离。本批在 sv_rpc_legacy.c 增加该 endpoint 的生产 handler，复用 yyjson 和既有 bridge_copy_string／bridge_ok／bridge_err；共享 owner 本身不改，不自行实现 Unicode 解码。只从顶层 params 取 path，验证 envelope／id、路径非空／类型／NUL／解码后 <512 UTF-8 bytes；全部在调用 SDK 前完成。返回文件名／id 交 JSON 序列化器，去掉旧600B手工转义截断。其它 legacy helper 和 method-name escape 路由仍未整体修复，mock 与 bridge.* 支持集不变。

新增 test_rpc_project.c 在隔离进程编译真实生产 handler 切片，链接 SDK stubs，覆盖字面／escaped Unicode、emoji代理对、反斜杠／引号／控制字符、错误／嵌套 params、空／NUL／非法 UTF-8／非法 surrogate／escape、511／512解码字节及171中文字符=513B、id／version／method校验、SDK错误、输出转义和容量。8次 SDK 调用／7次 handles reset／0失败；验证拒绝前无 SDK 调用，SDK失败不reset，但不证明 native加载。该测试纳入规定 native runner；完整 SDK build-v2、adapter build-v1和离线回归通过。build-v1仅因从repo root调用batch造成相对guard路径错误，原log保留，未编译或部署；两个editing context拒绝无文件变化，亦记录于failures-v1.md。

deployment-v1只停止实时ownership匹配的旧PID31016，新专用PID52124、启动2026-10-18T17:25:20.3111490Z，GUI36360，DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP。安装／本地DLL SHA256 c197366bc53523e31c5397ba2582cef1d44e05aab2afd6eb3825b369149556b8；内部加载本批deployment-v1/fixture/Sample Project.svp，源／copy仍577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。before-v1保存9份来源及manifest，built-sources-v1保存5份变动编译输入和hash；末尾产品仅旁注，不重新构建。

escaped-retention-v1使用默认ensure_ascii=True，保存逐字request_json，含中文与emoji surrogate pair，28RPC／204检查／28实际C通过。7项root/Editor/Project正常读取及8拒绝重新通过，12个normal worker casts全GUI36360、84个Ref end匹配独立file；新Unicode路径与官方／C一致，ASCII caller copy跨重载和Unicode copy跨恢复保留，最后恢复原副本11轨／路径／10s存活。没有把root-reads-v1/retention-live-v1旧失败改写为成功。

rejections-live-v1为20RPC／60检查／13拒绝：12个JSON无效params（含数组params、错误path类型、空、NUL、512ASCII及513B中文、嵌套冒名path）均-32602且没有进入sv_open_project；缺失.svp进入SDK一次并-32000。Frida只观察已核对入口字节的native loader与SDK导出，13项全无native进入，无NativeFunction调用；原Project handle仍可读同filename，说明这组拒绝未reset。content-live-v1另4907RPC／3770独立文件比较通过；无源工程写入、模型setter、Lua或输入模拟。

verification-live-v1从raw复算1040项通过；最终checkpoint扩展原root验证器以接受当前部署／retention／content及rejection证据，不复制另一套ABI判定。它还核对旧失败、原269+新增2宏、公共代码／导出、changed-source编译manifest与无功能post-build修改、共享JSON owner不变、build／全内容raw重放和23份源码快照。私有宿主ABI未变，无新增IDA命名；复用root批次15条保存注释及IDB SHA25605c8fcb4a66949a52ab574f68bc4489deeb24cd4c8d13c9e5535e2a78bcd1a44，当前磁盘hash在最终checkpoint重核。C读取／open consumer与layout入口旁注补本批范围。

下一项冷session／env／observer及同步完成合同，随后继续未覆盖读取和CRUD前提；已判错selection setter不得直接试探。FX公共schema、真实安装激活声库、其它所有权／generation ABA、8项剩余public exports与完整增删改仍未完成，完整goal active。

## 此前：根对象、编辑器选择与 Project 读取边界（root-reads-v1）

证据目录 [root-reads-v1](../captures/revalidation-20261018/root-reads-v1/)。七个公共 C getter：当前 Project／Editor／Playback、Editor 当前 Track／Ref、Project 文件名／时长。之前已完成的读取证据保持其适用范围；本批不代表冷启动 session、选择 setter 或全部读取完成。

静态通过 IDA MCP 提取 14 个完整函数和 7 个闭包表，另追查 Ref end／onset／duration／defaultEnd／lastNote 和 Playback RTTI；本回合又逐项核对当前 IDA 函数字节与保存证据，ida-static-readback-v1.json。三个 SV 根 getter 的 slot2 本身是完整内联 invoker，不能按其它对象方法一律拆成 closure+8 trampoline。Project 经 env→document→+2718h 指针，Playback 是 document+E8h 内嵌对象；activeWindow 有效 void*(void)，暂时提升的共享所有权在返回前已释放，window+168h 才是借用 Editor*。两个当前选择先解 wrapper、RTTI 到 MainEditorView，再读 canonical +260h Track*／+268h Ref*，不是 selection setter 的签名证据。

七项实现归入 sv_access 的同步 GUI／类型边界，回调内检查调整后的完整 receiver／child span；无效根清缓存并返回 NULL，不回退旧 Project／Editor／Playback。现存 Project lazy begin／wire 也移入 GUI，但冷构造和 observer 语义仍需单独核验。Project filename 在 GUI 内复制 UTF-8，然后在原 caller 的 FLS 接管 SDK 内存，宿主 String 指针不再逃逸；duration 先检查 Project，再调用有效 int64(Project*) native core。document helper 补完整 env／header／node pointer span。原 269 个宏值、公共签名和 DLL 导出不变，只新增 Editor TD 与 270h 可读 span，两条宿主函数签名集中 layout。

时长并非“所有音符最大结束位置”：BF0690 对 main／extra Ref secondary vt[3] 的 end 取最大值，766650 是 onset+duration。默认 vocal end 取最后一个排序音符的 end 加 offset 并与 0 比较；explicit clip bounds 优先，instrumental end 把 blick offset 转秒、加音频 metadata seconds 后转回。样例 naive note max=242726400000，伴奏 duration=132.43133333333333 秒，官方／C Project duration=249182796800。独立有理数 tempo 积分得到音频 end=249182796799，明确容差 1 blick；42 个 Ref end 逐项核对，其余无容差。不能据此宣称任意 overlapping Notes、transient snapshot 或溢出范围通过。

baseline-v3 为 21 RPC／52 检查／14 实际 C，保存值一致但旧 Editor helper 在 worker 运行、filename 为 host 借用指针。SDK build-v1 的 17 个失败来自隔离 dispatch stub 不保留嵌套 GUI 状态，以及 name fixture 未接受 Project RTTI；修正 stub 与 fixture span，保留原失败和源码。sdk-build-v2／adapter-build-v1 通过，规定离线回归通过。根／选择测试覆盖无窗口／document、错误 receiver／child、NULL、cast／dispatch 失败和旧缓存拒绝；Project 字符串加入长／空／UTF-8、malloc/FLS 失败和 thread/fiber 清理，57/57 copies freed、85 GUI casts。上述异常环境和冷状态是隔离测试，不能冒充实机冷初始化证据。

deployment-v1 只停止 ownership／实时身份匹配的旧测试 PID38668；新专用 PID31016，启动 2026-10-18T17:11:44.5086910Z，GUI34760，DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP。本地／安装 DLL SHA256 ef47f65fe244e955646e9993a29439e11e1c6563a3ac433787371cc90e891170。加载本批 deployment-v1/fixture/Sample Project.svp；源／副本 SHA256 仍为 577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。本回合重查进程、监听者、模块路径和 DLL 哈希后才接续。

sdk-live-v1 为 21 RPC／176 检查／22 实际 C（14 正常+8 NULL／已知错误类型拒绝），9 次正常 worker casts 全在 GUI34760，42 个 Ref native ends 与独立文件预期一致。根／当前选择指针与官方一致，选中 Track 名称和 Ref target UUID 可读回；文件没有保存当前选择，不能把一致性声称为独立 selection oracle。

retention-live-v1 在第 22 条请求加载 Unicode 路径失败，sdkCode -3；finally 已恢复原副本，原失败工具／JS／RPC／报告保持。源码 json_get_string 只复制引号内字节，不解 JSON escape，而原客户端默认 ensure_ascii=True。retention-live-v2 保持相同 DLL／PID，字节一致副本路径含“工程 🎵”，显式发送字面 UTF-8 JSON 并保存实际 request_json：28 RPC／204 检查／28 C 全通过。旧 filename worker 副本跨重载保留、新 Unicode filename worker 副本跨恢复保留，至同 caller 下次成功 getter；源文件、副本、进程存活及恢复路径／11 轨核对通过。该结果定位为桥接编码限制，未修复生产旧解析器，也未抹去失败；v1 的 retained_unicode 实际是 ASCII，不能作为 Unicode 通过证据。

恢复后的 content-live-v1 又有 4,907 RPC／3,770 独立文件比较通过。verification-live-v1 从原始 RPC／C／RTTI／静态字节复算 954 项通过；最终 checkpoint 继续核对完整内容 raw replay、当前身份／DLL／宏／公共 header／导出／IDA 及源码快照。七项消费者及相关 ABI 旁注同步。15 处 IDA 函数注释保留旧文追加，特别纠正旧“仅 note extent”概括；保存后逐字回读 15/15，ida-checkpoint-v1.json，IDB SHA256 05c8fcb4a66949a52ab574f68bc4489deeb24cd4c8d13c9e5535e2a78bcd1a44。最后产品只更新注释，未重复部署，无 commit／子代理／输入模拟。

下一项先修 ui.open_project 的已复现 JSON escape 边界，并独立核验冷 session／observer／同步 GUI 完成合同等读取及 CRUD 前提。选择 setter 的 receiver／参数次序已判错，禁止直接试探。FX 公共 schema、真实安装激活声库、其它结果所有权、8 项公开导出及全部增删改仍未完成，完整 goal active。

## 此前：TimeAxis 计数／条目读取边界（timeaxis-reads-v1）

证据目录 [timeaxis-reads-v1](../captures/revalidation-20261018/timeaxis-reads-v1/)。四个公共getter：tempo/meter的count与按零基索引读取条目。本批沿用scalar-boundary-v1及model-scalars-v1/static-v1的已提取指令，另在当前权威IDA逐字核对两list BODY与两builder及已有注释，ida-static-readback-v1.json；不因命名或历史类型重新赋予ABI。官方allTempos/allMeters给出完整列表，SDK的index指向这个列表；没有把getTempoMarkAt的blick查询参数误当索引。

baseline-v1为10 RPC／91检查／20 C（8正常+12拒绝）；保存的sample值正确，worker无任何TimeAxis cast。旧ta_mark_count在caller读signed int32并将>=100000归零，entry只检查array起点及host指针起点，随后直接索引和写out。before-v1保留5份旧source及manifest，失败问题来自源代码边界，不把正常返回当线程安全证明。

四个读取实现从sv_live归入sv_access，共用TimeAxisRead同步GUI回调及nav_typed／nav_array_entry。校验TimeAxis RTTI和调整后的58h span，读signed count，无任意容量上限；条目先检查index，再检查完整所选8B slot、地址溢出和完整24B descriptor。Tempo私有{int64 blick,double bpm,double seconds}投影为公共16B；Meter私有{int32 measure,num,den,opaque,int64 blick}重排为公共结构。未知第四word不赋新语义。回调只写私有snapshot，成功后caller才复制out；失败不改out。NULL／负index／错误receiver=INVALID_ARG，合法count下越界=OUT_OF_RANGE，派发或存储不可用／负count=NOT_READY。空count即使array为NULL也按越界处理；count getter失败返回0。公共签名／exports和269宏值不变。

SDK和adapter构建、规定离线回归通过，原mock/legacy warnings保留。生产隔离测试覆盖signed计数100000/100001/INT_MAX、100001st selected entry、time超过2^53、空/负count、NULL数组/descriptor、错误receiver、cast/dispatch失败、adjusted Axis、跨不可读页的slot和完整descriptor，以及slot算术溢出；各错误核对out逐字节不变。大计数／受保护页／调整后的对象均非实机大工程或并发保证。

deployment-v1只停止实时identity／ownership一致的旧专用PID73884，新PID38668，启动2026-10-18T16:54:26.0479070Z，GUI8852，DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP。本地／安装DLL SHA256 1f0b58852558712b2799beb21c3affcc86ec0cb86abb7e8fa05c67c0c4e56ac1，内部加载本批deployment-v1/fixture/Sample Project.svp。源／副本仍SHA256 577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。

sdk-live-v1：10 RPC／104检查／24 C，原示例tempo/meter各1项；12 worker casts（含错误／越界）全GUI8852。markers-live-v1：21 RPC／271检查／64 C，重读sample并加载只改time的副本，5 tempo及5 mixed meter（4/4、3/4、5/8、7/8、6/8），非零blick及fractional BPM与独立文件和官方列表一致；32 worker casts全GUI8852。节拍位置以先前拍号独立积分，未用SDK结果作为预期。每case有16拒绝调用，含NULL count、NULL轴／out、负index、one-past、INT_MAX和已知错误Project receiver；entry失败out不变，成功没有越过公共结构大小。加载前后非time子树逐项相同，不改voice或恢复文件；结束内部恢复原byte-exact sample、清理handles、确切存活10s。

上一批七标量scalar-regression-v1仍272 RPC／1,285检查／292 C通过。恢复后的content-live-v1又4,907 RPC／3,770独立file比较通过。verification-live-v1从raw官方序列／实际C／file／RTTI重算886项通过；最终verification-v2加入完整内容raw重放、标量回归重算、当前identity/DLL／269宏／公共header／exports／IDA及10源码快照。未发生本批probe或构建失败。

四项消费者、字段及两个私有descriptor旁注已同步；IDA四处保留旧文追加、保存并逐字回读4/4，ida-checkpoint-v1.json，当前IDB SHA256 91f0784feee6c5886047b0e195ab11a425ddae5521f000a9718a4a0234310308。最后产品仅补注释，无重复构建／部署、无Git提交或子代理。下一项root/editor及Project fileName／duration的线程、type和生命周期边界；已判错selection setter不实机试探。完整目标／CRUD及其余缺口仍active。

## 此前：Ref／Mixer／Track 标量读取边界（model-scalars-v1）

证据目录 [model-scalars-v1](../captures/revalidation-20261018/model-scalars-v1/)。本批修正7个公共getter：Ref time/pitch、Mixer gain/pan、Track bounced/mute/solo；完整goal仍active。原实现前5项直接在caller读字段，mute/solo通过已派发的指针getter后仍在caller读bool。正常值一致不能证明线程边界。baseline-v2为272 RPC／1,257检查／139位置／278 C，worker只有44次cast，全部来自22个mute/solo导航；旧源码5份与manifest留在before-v1。

共享ModelScalarRead回调在GUI完成receiver RTTI、调整后的对象span检查及字段读取；mute/solo在同一callback验证Track→嵌入Mixer。Mixer gain/pan实现由sv_live迁入sv_access，无公共签名或导出变化，269个layout宏值保持。Ref time是signed int64 blick，pitch是signed int32 semitones转C double；Mixer gain/pan为double，三个布尔字段为byte。Track.isBounced VA是三参BODY，不是bool(Track*)原生函数。static-v1经IDA MCP提取37函数／16闭包表，指令字节与固定输入一致；已有标量非零矩阵证据保留原适用范围。

SDK／adapter构建与规定离线回归通过，保留原mock和legacy warnings。test_layout_semantics.c新增真实生产路径的signed int64／int32极值、超过2^53的time、四种mute/solo组合、bounced true/false、double分数、NULL／错误receiver／embedded Mixer拒绝／adjusted Ref／dispatch与cast失败。极值和bounced true没有本批实机覆盖，不能把隔离测试称为宿主行为证据。

部署只停止ownership及实时身份一致的旧PID62772；新专用PID73884，启动2026-10-18T16:44:27.6995690Z，GUI70168，DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP。安装／本地DLL SHA256 b470a68797835c2167d79f58c8fe72e3349983bd53ded4a5b3811a10e59f75bf，内部加载deployment-v1/fixture/Sample Project.svp。源／副本SHA256保持577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。

[sdk-live-v1](../captures/revalidation-20261018/model-scalars-v1/sdk-live-v1/report.json)：272 RPC／1,285检查／139正常位置／292实际C调用（含14拒绝调用）。42个main/extra Ref、11个Track和Mixer；GUI及worker C都匹配官方getter，除bounced外128处亦与独立文件预期相符。161次normal worker casts与7次错误type拒绝cast全在GUI70168，完整五参和typed返回有记录。每个getter的NULL／已知错误对象拒绝，handles清理、确切10s存活和fixture哈希通过。bounced未在样本文件序列化，11个值仅证明官方／C一致；未构造文件预期。仍不证明删除／并发图修改／临时编辑／DSP或本批setter与undo。

原始失败baseline-v1保留：13 RPC／58检查／4读取位置，唯一失败是探针误要求Frida同线程嵌套NativeFunction回调必须记录cast；worker已有对应记录。v2只要求worker派发的cast证据，未修改产品迎合基线，详见failures-v1.md。基线独立复算1,745项、修正后初版复算3,951项通过。content-live-v1又完成4,907 RPC／3,770独立文件比较；最终verification-v2包含raw内容重放、当前进程／DLL／宏／公共header／导出／IDA及11份源码快照。

每项ABI及实际C入口旁注已更新，IDA7处保留旧文追加、保存并逐字回读；ida-checkpoint-v1.json的IDB SHA256为3cff061d805c23625d8eb9da0630ccaaffb2f514f8d6eb0eec0de99bfca3c976。末尾产品仅补注释，没有再次构建／部署；没有Git提交、子代理或模型写入。下一项TimeAxis count／entry的完整GUI／type／selected-slot边界，再继续root/editor及其余读缺口；其余完整目标缺口不因此关闭。

## 此前：父子模型指针导航（parent-navigation-v1）

证据目录 [parent-navigation-v1](../captures/revalidation-20261018/parent-navigation-v1/)。六个公共C入口已闭环本批的正常样本、类型／线程及边界；不代表全部读取或完整目标完成。包含 Project.getTrack、Track.getGroupReference、Ref.getTarget、Track.mainGroup便利接口、Track.getMixer、Project.getTimeAxis。内部sv_track_get_main_ref只委托公共引用getter，未新增公共合同／导出。

[baseline-v2](../captures/revalidation-20261018/parent-navigation-v1/baseline-v2/report.json) 为433 RPC／1,414检查／236实际C，118导航上下文：11 Track、42 Ref、42 target、11 Mixer、11 mainGroup、1 Axis。C指针与后续官方leaf的真实RTTI对象相同，轨道名／引用offset／目标UUID、name、count／mixer gain／tempo列表与独立文件一致。但worker仅有64次count相关cast；旧source其余数组或嵌入对象读取在caller线程且缺child RTTI，不能因正常值一致认证该边界。

修正sv_access.c的共享NavPointerRead：完整操作在一个同步GUI回调中检查receiver、count/index和child RTTI／span。Project Track数组C0／CC，Track extras数组608／614，主Ref嵌入3F0，Mixer嵌入50，Project Axis嵌入48，Ref target指针200；所有常量继续由layout管理，原269宏值不变。数组读取检查完整选定8B slot并拒绝地址算术溢出。mainGroup在同一callback完成Track→主Ref→Group三次cast。Project.track与Project.axis实现从sv_cores／sv_live归入sv_access，无公共签名／导出变化。返回borrow，不retain；caller维持receiver与child有效，移除／项目替换可使其失效。

生产隔离测试扩展test_layout_semantics.c：六路径和内部mainRef别名，NULL／负／one-past／INT_MAX／错误receiver和child、空target、mainRef无效、负count／不可表示total、派发和cast失败、独立adjusted Project接收对象；guard page验证选定slot跨不可读页时拒绝，并验证地址溢出、4097th Track／4096th extra的有效数组。它们不是实机巨大工程或并发删除证明。完整SDK／规定回归和adapter构建退出0，保留既有mock／legacy格式警告；8份改前源码见before-v1，编译器版本见build-tools-v1.json。

[deployment-v1](../captures/revalidation-20261018/parent-navigation-v1/deployment-v1/report.json) 按ownership及实时身份只停止测试PID79432，新专用PID62772，启动2026-10-18T16:31:07.6048300Z，GUI32696，以DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP启动；内部加载本批deployment-v1/fixture/Sample Project.svp字节一致副本。DLL本地／安装SHA256 9f3e6008f0c7a2ea335260b8c4c5100150cb09f65076b0572148a6e33a32f718，源／副本仍577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。恢复时重查实时身份。

[sdk-live-v1](../captures/revalidation-20261018/parent-navigation-v1/sdk-live-v1/report.json) 433 RPC／1,676检查／284实际C，118正常上下文、48负／one-past／INT_MAX／NULL／已知错误receiver调用通过。每个正常位置均在官方GUI hook内调用C并从worker再调用C；247 worker cast按正确receiver、TD及typed返回组成完整链，全GUI32696。借用返回等于官方typed leaf；文件验证不以两宿主路径一致代替。所有handles清理、精确10秒存活、fixture hash通过，无模型写入／探针reload。

[note-navigation-live-v1](../captures/revalidation-20261018/parent-navigation-v1/note-navigation-live-v1/report.json) 回归451Notes／1,998实际C、3,351 RPC／10,786检查通过；旧Note证据reader复用后从raw响应／锁／RTTI／文件重算[note-verification-v2](../captures/revalidation-20261018/parent-navigation-v1/note-verification-v2/report.json)34,173项通过，其中旧build／scalar保留自己的历史ownership，不冒充本宿主新回归。[content-live-v1](../captures/revalidation-20261018/parent-navigation-v1/content-live-v1/report.json) 4,907 RPC／3,770完整文件比较通过。Parent verification-v2先重算5,469项，最终verification-v3另聚合Note原始复算、完整内容raw replay、实时身份／DLL、PE导出、269宏、IDA及13源码快照。

保留两类工具失败：baseline-v1误要求内部mainRef导出，setup即失败、没有目标C调用；note-verification-v1把旧scalar PID与新Note回归PID混比，只scalar identity失败，修为每份证据核对自己的ownership。原报告／RPC／工具版本留存，详见failures-v1.md。没有为过测试新增导出或改产品合同。ABI字段／实际C旁注已同步；IDA五处函数注释保留旧文追加、保存并回读5/5，ida-checkpoint-v1.json。最后产品仅注释，无重复构建部署，无Git提交／子代理。

下一项继续尚直接读取的Mixer gain/pan、Ref offsets、Track bounced/mute/solo、TimeAxis entries/counts及root/editor读取的GUI／RTTI／线程边界；一个pointer getter派发后，其调用者再读字段仍可能回到caller线程，不能视为整条标量路径已修复。selection／observer／eval／finish、FX schema、真实安装激活声库、剩余8公开导出／支持及完整查→增→删→改继续在目标内。

## 前一批：Note 指针导航修复与实机复验（navigation-pointers-v1）

本段覆盖下文“Note GUI／集合锁／child RTTI修复待做”的基线状态；其它指针导航和完整目标仍未完成。修正两个实际 C 入口 sv_note_group_get_note／direct，共用 sv_access.c 的 NoteAtRead／note_at_main：同步 GUI，验证 Group RTTI、读取官方 count 并拒绝边界，调用官方集合 helper，再验证返回 Note RTTI。没有 SDK 直接数组下标读取，也没有 retain／分配模型；返回借用 Note*，调用方仍须保持组及音符有效，移除／项目替换后失效，GUI 派发不构成删除后的寿命保证。

layout新增被实际消费的 SV_VA_NOTE_COLLECTION_GET=14070EB40、SV_GROUP_FIELD_NOTE_COLLECTION=58h 及私有两参 SvHostNoteCollectionAtFn；旧267宏值保持，现269。公共签名／导出不变，头文件补零基索引、NULL失败和借用寿命合同。修改前7源码快照见 before-fix-v1。旧 baseline v1/v2 与失败不改写。

扩展 test_layout_semantics.c，隔离进程执行 IDA 提取的完整62B helper指令，两个IAT重定向到检查参数／顺序并调用真实 Win32 critical section 的wrapper。9次加锁lookup通过：正常两alias、NULL／错误child、child RTTI拒绝、Group RTTI独立adjustment、预检查后在lock内count改为0、native unsigned负数／one-past拒绝，均解锁；SDK另覆盖NULL／错误receiver／派发失败／负index／one-past／INT_MAX／负count／空count。stub／隔离指令测试不冒充实机并发或删除场景。完整SDK／规定回归及adapter构建退出0，保留既有mock／legacy snprintf警告，编译器版本留于build-tools-v1.json。

[deployment-v1](../captures/revalidation-20261018/navigation-pointers-v1/deployment-v1/report.json) 基于旧ownership和实时身份只停止测试PID33380，DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP 启动新专用PID79432，启动2026-10-18T16:17:11.1789890Z，GUI85468。DLL本地／安装SHA256 c69cfe818b67717f426fddb00754dddb7a3a99ae67451f5d9e44613d160ea715，内部加载本批deployment-v1/fixture/Sample Project.svp字节一致副本。源／副本仍577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098，恢复时重查身份。

[sdk-live-v1](../captures/revalidation-20261018/navigation-pointers-v1/sdk-live-v1/report.json)：3,351 RPC／10,786检查／1,998实际C调用。28库组451Notes，两个C alias在GUI和worker都与官方helper／typed Note相同，官方五字段与独立文件匹配；worker46704逐条触发902次C查询，每次Group cast→helper RCX/RDX/RAX→同collection lock/unlock→Note cast均GUI85468，4,510条worker事件有界保存且无drop。86组边界／无效输入检查（28组各负／one-past／INT_MAX，加已知Note错误类型和NULL）及11个真实空主组返回NULL；计数与类型检查在GUI，负index／NULL早拒绝无需宿主调用。没有模型写入／reload；handles清理、确切10秒存活和fixture hash通过。

[scalars-live-v1](../captures/revalidation-20261018/navigation-pointers-v1/scalars-live-v1/report.json) 另217 RPC／287检查，原六个数量／index C入口回归通过；[content-live-v1](../captures/revalidation-20261018/navigation-pointers-v1/content-live-v1/report.json) 4,907 RPC／3,770完整文件比较通过。verification-v3从baseline-v2及fixed原始RPC／helper／casts／文件重算34,056项，并核对v1失败保留；最终[verification-v4](../captures/revalidation-20261018/navigation-pointers-v1/verification-v4/report.json)另重放完整工程内容并核对实时身份、DLL、导出、宏值、隔离helper字节、IDA和10份源码快照。ABI及消费者旁注已同步实际范围，IDA helper／官方BODY两处保留旧文追加修复证据，save并回读2/2，ida-checkpoint-v2.json。最终仅补注释，不重复构建／部署。无Git提交／子代理，保留原脏工作区。

下一项继续Project.track、Track.ref/mainGroup/mixer、Ref.target、Project.TimeAxis的GUI／RTTI／数组span及返回借用寿命；这些入口仍有caller-thread读取，不能套用Note修复通过结论。selection／observer／eval／finish、FX公共schema、真实安装激活声库、剩余8导出／支持及完整查→增→删→改仍在目标内。

## 基线阶段：Note 指针导航的集合锁（navigation-pointers-v1）

证据目录 [navigation-pointers-v1](../captures/revalidation-20261018/navigation-pointers-v1/)。本批是下一阶段的静态／实机基线，尚未修正指针 getter。前一批数量／index的最终 [verification-v2](../captures/revalidation-20261018/navigation-v1/verification-v2/report.json) 已完成15,657检查及12源码快照；其中IDB hash对应当时保存，不要求后来新增注释后的数据库继续保持同一hash。

新提取 helper14070EB40 的完整字节与固定输入一致。官方 NoteGroup.getNote BODY BB21B0 先验证 NoteGroup／脚本索引，再以 RCX=group+58h 集合、EDX=int32零基索引调用 helper。helper先经IAT1411FB4B0锁集合，按unsigned范围检查collection+3Ch count，再从collection+30h数组取指针，最后经IAT1411FB4F8解锁，RAX返回借用Note*或NULL，没有retain。collection+30h／3Ch恰好对应group+88h／94h。实机读取IAT指针后按所属模块导出地址匹配，确认分别为ntdll!RtlEnterCriticalSection与RtlLeaveCriticalSection；IDA导入目录无法直接解析这两个slot，未凭旧名称猜测。

[note-baseline-v2](../captures/revalidation-20261018/navigation-pointers-v1/note-baseline-v2/report.json)：3,274 RPC／5,518检查／904次实际C调用，28库组451音符。每条目标官方helper调用均有GUI67368上同collection的一次enter／leave，实际返回指针等于后续官方getPitch的Note RTTI对象，也等于sv_note_group_get_note及direct的返回值；五个官方字段与独立文件匹配。worker21860的两次C读取返回相同Note，记录两次count的Group RTTI在GUI67368。源码证明两C路径之后直接在caller线程读array、绕过官方集合锁／子对象RTTI；正常值一致不能认证这个边界，也没有复现race或数据损坏。探针worker事件不覆盖任意内存访问／所有锁路径，不用事件缺失单独证明无锁。

首次[note-baseline-v1](../captures/revalidation-20261018/navigation-pointers-v1/note-baseline-v1/report.json)保留failed：11RPC／22检查，工具把armed时间窗内其它helper调用也计入锁事件，一次目标调用预期两事件却收集多对。v2按目标helper activation限定，并在断言前保存完整capture、限制事件数且检查dropped=0；没有修改产品来迎合测试。失败工具／JS／原始RPC保留，详见failures-v1.md。

末尾handles清理、精确10秒进程存活、源／测试副本hash不变，宿主仍PID33380／启动2026-10-18T16:03:02.0698910Z，DLL仍b9cc25b1f1c926800d5a1d4845061f30b404d1e1c3c80bb715084c7a8833f832。没有业务mutation／reload／重建／部署。layout字段／IAT与两个C消费者旁注已补PARTIAL；Project.getTrack、Track.ref、Ref.target也注明尚未闭环的GUI／RTTI／span。IDA helper和官方getNote两处函数注释保留旧文追加，保存回读2/2；ida-checkpoint-v1.json。verification-v1从raw RPC／native／文件重算13,908项通过，后续checkpoint另核对实时身份／DLL、IDA和源码快照。

下一动作：用已证明的Note*(collection*,int32)宿主helper替代两条直接数组读取，在GUI内验证接收对象、返回Note及借用寿命合同；集中新增被实际消费的VA／collection offset／typedef，补有意义的边界／派发测试，再构建部署复验。Project Track／引用／target／mixer／TimeAxis其它指针路径继续在范围内；不得将本基线称为导航修复通过或完整目标完成。

## 前一批：导航数量与 Track 索引（navigation-v1）

证据目录 [navigation-v1](../captures/revalidation-20261018/navigation-v1/)。本批只闭环数量和轨道索引，不认证返回子对象的指针导航／寿命。完整目标继续 active，保持原脏工作区，无 Git 提交或子代理。

IDA `static-v2` 重采 21 个完整函数／10 个闭包表，另 `provider-static-v1` 重采 BF0530，均核对固定解包输入完整字节。Project.getNumTracks 读 signed int32 +CC；Track.getNumGroups 读 extras +614 再加主引用；NoteGroup.getNumNotes 读 +94。官方没有原 C 的 4096／100000 人为阈值。generic getIndexInParent BODY BC25C0 将 NestedObject 转为 ParentObject，保持 typed 对象在 RDX，读取 +28 provider，调用其 vt[4](provider, indexed_object)，使用 EAX int32；NULL provider 得 -1，Lua 再加环境索引基数。项目 provider BF0530 消费 RCX／RDX、扫描 Track 数组 C0／CC，不能信任原 Rust 类型。

[baseline-v1](../captures/revalidation-20261018/navigation-v1/baseline-v1/report.json)：217 RPC／281 检查／118 次实际 C，11 条轨道旧 sv_track_get_index 全部等于 raw +10 的大整数，均不等于文件顺序 0～10；官方结果为 1～11。旧 worker 调用零 cast，无 GUI 派发。数量正常值一致不掩盖这些索引错误。

修正 sv_access.c 的六个实际 C 标量入口：GUI 内对应 Project／Track／NoteGroup RTTI，数量按 signed int32 读取、移除人为阈值；两个 alias 共用规范 getter。Track index 先确认 Track，再做官方 ParentObject 调整并以 layout 集中的 SvHostIndexProviderFn 两参签名查询 provider slot4。NULL／派发／错误类型失败保持中性 0，合法 detached=-1；负数量／不可表示的 Track total 返回 0，避免有符号溢出。调用期间仍需保持模型有效。layout 旧 266 宏值保留，仅新增 slot4 宏；旧 +10 index 标为 FAILED、仅诊断，无产品索引读取。没有公开签名或导出变化。

隔离生产测试覆盖 Project4097／INT_MAX、Track total4096／INT_MAX、Note100000／INT_MAX、extras INT_MAX 溢出拒绝、旧字段123456与 provider7 的分离、独立 adjusted Parent 接收对象、NULL provider=-1、错误类型／cast／GUI 失败。它们不证明实机巨大工程或 detached Track 已覆盖。完整 SDK／规定离线回归和 adapter 构建退出0；adapter 保留既有 legacy snprintf 警告。

[deployment-v1](../captures/revalidation-20261018/navigation-v1/deployment-v1/report.json) 依据原 ownership 与实时身份仅停止测试 PID31524，新专用 PID33380，启动 2026-10-18T16:03:02.0698910Z，GUI67368。DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP；本地／安装 DLL SHA256 b9cc25b1f1c926800d5a1d4845061f30b404d1e1c3c80bb715084c7a8833f832。加载本批 deployment-v1/fixture/Sample Project.svp 字节一致副本，源／副本保持 577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。恢复时重查身份，不直接沿用 PID。

[sdk-live-v1](../captures/revalidation-20261018/navigation-v1/sdk-live-v1/report.json)：217 RPC／287 检查／122 次实际 C，51 接收上下文（1 项目、11 轨道、39 主组／库组）。全部数量／alias 与独立文件和官方一致，11 个 C 索引均为0～10；worker8860 调用的1／4／2次 RTTI及一次 provider 查询均 GUI67368，记录实际 RCX／RDX／EAX。四个交叉错误类型调用中性0且 GUI cast 拒绝。完整加载函数字节先核对；handles清理、10秒确切进程存活、源副本不变。[content-live-v1](../captures/revalidation-20261018/navigation-v1/content-live-v1/report.json) 另有4,907 RPC／3,770文件比较通过。

提取失败保留：static-v1 的函数 label=index 与 index.json manifest 冲突；改为 trackIndex，通用捕获器写入前拒绝保留名称，重新提取完整 static-v2。failures-v1.md 与原文件保留，不伪称 v1 完整。辅助 LEA 提取排除非映像栈位移。IDA5处函数注释保留旧文追加，保存及回读5/5，ida-checkpoint-v1.json。ABI及实际C旁注同步。verification-v1 从原始 RPC／native／文件重算2,048项通过；最终 checkpoint 另外重放完整内容、核对实时身份／DLL、导出／宏值／IDA和12份源码，见本目录后续 verification 记录。末尾产品仅注释，未重复构建部署。

下一项：指针导航 Project.getTrack、Track.getGroupReference／mainGroup／mixer、Ref.getTarget、NoteGroup.getNote及direct alias、Project.getTimeAxis 的 GUI／类型／返回对象／数组 span／寿命。getNote 的 helper 14070EB40 尚需跟进。selection／observer／eval／finish、FX公共schema、真实安装激活声库、剩余8项公开导出／支持和完整增删改继续未完成。

## 前一批：Track／NoteGroup 文本与 UUID 导出（model-text-v1）

证据目录 [model-text-v1](../captures/revalidation-20261018/model-text-v1/)。本段覆盖下文“Track／NoteGroup文本getter待核验”的状态，完整目标继续active。IDA按闭包slot2→closure+8 BODY重采三个getter、两个官方setName及dynamic_cast，共11完整函数／5闭包表，全部与固定输入字节一致。另从实际LEA操作数提取raw NestedObject→Track／NoteGroup RTTI目标，核对RIP相对指令字节，不能以旧IDA名称／类型代替签名证明。

三个官方getter分别读取Track+38h、NoteGroup+38h／40h的规范String文本指针，返回owned STRING并retain，空singleton除外。[baseline-v3](../captures/revalidation-20261018/model-text-v1/baseline-v3/report.json)14 RPC／47检查：原两个名称C getter直接别名native文本，工作线程无cast／GUI派发；公开UUID getter在adapter未导出，基线没有调用该C函数，不能算其ABI通过。baseline-v1/v2初始化失败原文与工具版本保留，v1缺少JS错误持久化，v2明确捕获缺失导出；均不是getter执行失败。

已修正：模型文本在GUI线程检查对应RTTI并复制，分别在调用线程／fiber的独立FLS槽接纳，复用sv_caller_text.h。Note／模型文本的规范字段复制由私有copy_host_text_field统一处理，Automation缓存策略保持原样。公共UTF-8借用合同扩展到三个getter，调用期间必须保持模型有效。补齐adapter的sv_note_group_get_uuid导出；mock原本已导出。没有新增宿主VA／offset／typedef，layout原266宏值保持。

| 实机／隔离证据 | 结论与限制 |
| --- | --- |
| [sdk-live-v1](../captures/revalidation-20261018/model-text-v1/sdk-live-v1/report.json) | 218 RPC／615检查，11 Tracks和39个主组／库组，共95次实际C调用。名称／UUID匹配独立文件和官方getter，groupName与UUID先同时读取后解码且指针均独立于native。工作线程的3次正向cast和3次交叉错误类型拒绝均在GUI22852。正常保存态，不证明导航返回值或删除后指针安全 |
| [retention-v2](../captures/revalidation-20261018/model-text-v1/retention-v2/report.json) | 34 RPC／91检查／21次实际C调用。分别通过官方Track／NoteGroup.setName追加UTF-8，再undo→redo→undo；每阶段GUI的**新C读取**返回新值／历史值，worker49432持有的旧文本保持原值，组UUID不变。最后内部重载副本、精确进程存活／源hash通过。v1的34 RPC／83检查仅覆盖旧副本保留，原始记录保留；本场景不证明公共SDK setter的通知／重绘或全部拒绝语义 |
| 扩展隔离生产代码 | 同一个test_note_text_reads.c覆盖Note3＋模型3 getter，73次GUI cast；>11KB UTF-8、空值、6视图共存、源毒化、错误类型／NULL／派发／malloc／FLS失败、thread／fiber隔离与退出，49/49副本释放。test_native_names.c补正确类型stub，完整SDK回归通过。stub不证明实机ABI |
| [note-text-live-v1](../captures/revalidation-20261018/model-text-v1/note-text-live-v1/report.json) | 抽取共用字段复制后，451 Notes／1,356次实际C文本调用再次匹配文件／官方，2,371 RPC／9,071检查 |
| [content-live-v2](../captures/revalidation-20261018/model-text-v1/content-live-v2/report.json) | 最后一次改名／恢复后的4,907 RPC／3,770完整文件比较通过；v1在新增fresh-C场景前亦通过。源工程与两批测试副本字节保持不变 |

完整SDK／规定回归、adapter构建和public/core guard通过。部署仅管理ownership确认的旧测试PID70848；新专用PID31524，启动2026-10-18T15:45:34.967879Z，GUI22852；本地／安装DLL SHA256为97b518142b4ad67f4c17f13e74852b1079d1cb2529f4d778ec4013111dcfddcd，加载本批deployment-v1/fixture/Sample Project.svp。源／副本仍577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。恢复工作前重查身份。

三个ABI／消费者旁注已补；IDA3处函数注释保留旧文追加，save及读回3/3，ida-checkpoint-v1.json。verification-v2从raw RPC、native观测、独立文件／受控history重算1,810项通过；最终[verification-v3](../captures/revalidation-20261018/model-text-v1/verification-v3/report.json)另重放完整content请求及3,770字段比较、Note实际C观测，核对实时身份、全部layout值、PE仅新增UUID导出、mock已有UUID、剩余公开导出清单、IDA保存及16份源码。最后产品变动仅注释，未重复部署。未提交Git，未用子代理。

adapter尚缺8个公开符号：五个Note *_in_group、sv_timeaxis_remove_meter_mark、sv_track_add_main_group_ref、sv_track_create；其中实现支持本身也待核验，不能直接补导出冒充支持。下一项是对象导航／数量／索引等raw getter线程、RTTI和返回模型寿命；selection／observer／eval／finish、FX公开schema、真实安装激活声库及完整查→增→删→改仍未完成。

## 前一批：Note 文本读取、线程与返回存储（note-text-v1）

证据目录 [note-text-v1](../captures/revalidation-20261018/note-text-v1/)。本段覆盖下文“Note文本线程／寿命未解决”的状态，不扩大到其它类的raw getter或整个CRUD。完整目标仍active。IDA重新提取三个官方BODY及dynamic_cast完整字节，与固定解包输入一致：歌词／音素／语言分别读规范Note+48h／50h／B8h，并保留native STRING结果，空singleton除外；不走pitch clone。

旧C getter直接返回宿主String指针，未GUI派发或做Note RTTI。[baseline-v1](../captures/revalidation-20261018/note-text-v1/baseline-v1/report.json)13 RPC／34检查确认三者指针别名和非GUI调用零次cast；没有释放后解引用，不声称复现UAF。修正后在共享Note回调内GUI／RTTI检查并复制完整UTF-8，在原调用线程／fiber接纳malloc副本。三个getter独立FLS槽，不互相覆盖；与Automation共用私有sv_caller_text.h策略，失败保留旧副本，线程／fiber退出清理。公开合同保持借用SDK视图，live要求Note在复制期间存活；mock仍是模型内文本，不承诺跨修改／删除稳定。

| 核验 | 结果与限制 |
| --- | --- |
| [sdk-live-v2](../captures/revalidation-20261018/note-text-v1/sdk-live-v2/report.json) | 2,371 RPC／9,071检查，451 Notes／1,356次实际C文本调用，与独立文件／官方一致。先连续调用三个getter再解码，所有返回指针均独立于宿主。非GUI14840调用三导出，3次Note RTTI均在GUI15520且接收者一致。正常保存态，不证明任意悬空Note安全 |
| [retention-v1](../captures/revalidation-20261018/note-text-v1/retention-v1/report.json) | 24 RPC／61检查。一次官方setLyrics追加UTF-8，官方读回新值；undo→redo→undo读回预期历史。原调用线程57224所持三份旧文本四阶段保持原值，未再调用同线程同getter覆盖缓存。末尾内部重载字节一致副本、存活与源hash通过。这是文本保留场景，不是全面setter／observer／重绘证明 |
| 隔离生产代码 | test_note_text_reads.c使用独立真实派发线程：34次GUI cast，长于11KB UTF-8、三个返回值共存、GUI复制后毒化源、错误类型／NULL／派发／malloc／FlsAlloc／FlsSetValue失败、线程隔离与fiber切换／删除，25/25分配释放。Automation原测试6/6释放通过；隔离stub不证明宿主ABI |
| [automation-live-v1](../captures/revalidation-20261018/note-text-v1/automation-live-v1/report.json) | 共用缓存迁移后的1,570 RPC／8,536比较，351曲线／84点／2,190次实际C调用通过；类型文本在其它曲线读取后保持不变，错误返回不改输出。仅已wired环境和正常保存态 |
| [scalars-live-v1](../captures/revalidation-20261018/note-text-v1/scalars-live-v1/report.json) | 共享Note回调修改后，451 Notes上的2,706次六标量实际C调用通过，3,273 RPC／5,005检查。正常保存态；先前事务快照证据继续按原批次适用 |
| [content-live-v1](../captures/revalidation-20261018/note-text-v1/content-live-v1/report.json) | 所有操作完成后的4,907 RPC／3,770文件比较通过，含legacy同表达式三个文本getter消费者。源文件／副本未变 |

失败均保留：[failures-v1.md](../captures/revalidation-20261018/note-text-v1/failures-v1.md)。首次隔离测试是MinGW链接缺少无关边界stub，未执行宿主；sdk-live-v1错误要求嵌套Interceptor回调内观察3次cast，实际0，但值／指针和存活均正确；v2改用工作线程正对照。verification-v4是离线replay子类遗漏save覆盖的工具异常，失败版本和日志保留，v5修正后从原始RPC／native观测／独立文件重算37,012项通过。不将工具失败包装为ABI失败或成功。

完整SDK／规定回归和adapter构建通过。仅按ownership实时身份替换旧测试PID16028；新专用PID70848，启动2026-10-18T15:30:18.6135280Z，GUI15520；DLL SHA256为9a0abb2c39219b74a26359d0ce28bed033630e7ce44efdf3aaeeb01544b81729。加载本批deployment-v1/fixture/Sample Project.svp。源／副本仍577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。恢复工作前重查身份，不直接沿用这些数字。

layout全部266个既有宏值不变，无新增宿主VA／签名或导出。ABI／实际调用点旁注更新；scalar RPC已在GUI回调结束前复制借用文本，legacy三个getter有独立缓存；该legacy编码器的转义／容量安全仍属另项。3处IDA函数注释保留旧文追加、save及读回3/3，见ida-checkpoint-v1.json。最终证据／实时身份／PE导出／layout／19份源码快照见[verification-v6](../captures/revalidation-20261018/note-text-v1/verification-v6/report.json)。最后产品修改仅注释，不重复部署。无Git提交或子代理。

下一项继续Track／NoteGroup的name／UUID等raw getter线程、RTTI和文本寿命，以及导航返回对象寿命；其余selection／observer／eval／finish、FX公开schema、安装激活声库真实来源、剩余9导出及完整增删改仍未完成。

## 前一批：Note 标量读取与音高事务快照（note-read-boundary-v1）

证据目录 [note-read-boundary-v1](../captures/revalidation-20261018/note-read-boundary-v1/)。独立静态重采22个完整函数／6个闭包表，输入字节一致，closure slot2与closure+8 BODY链重新核对。官方getPitch BODY和20B native BEA770均先选择Note+130h非空clone，再读取+64h；prepareUndo分配312B Note clone并写入+130h，commit在C1066D/C10674取走／清零。detune BODY始终读规范+68h；getPitchAutoMode对合法Note返回BOOL1。三个文本BODY分别读取规范+48h／+50h／+B8h并retain String；其公开C借用字符串寿命／线程问题未解决。

[baseline-v1](../captures/revalidation-20261018/note-read-boundary-v1/baseline-v1/report.json)已实机复现，40 RPC／74检查：合法官方setPitch59→60的commit入口，规范值60，clone59，official/native59而旧SDK60。prepare／commit阶段均记录；undo→redo→undo读回，最后内部恢复字节一致副本、10秒存活与源hash不变。成功状态表示缺陷复现，不是parity通过。

已实现修正：六个Note标量读取共用同步GUI回调和Note RTTI；pitch调用已核对的native int32(Note*) accessor，detune读规范signed int32，AUTO仍为1。onset/duration保留原secondary snapshot逻辑，detached仍是SDK的index-provider-null便利谓词，不冒充不存在的Note.isDetached注册方法。NULL／派发／类型失败返回原neutral值；调用方仍需保证raw Note在调用期间存活。

新增两个layout宏SV_NOTE_FIELD_PITCH_SNAPSHOT／SV_VA_NOTE_PITCH_NATIVE及函数指针类型；旧264值未改。实际native20B指令在隔离进程执行，覆盖snapshot60与canonical59不同、detune不随clone改变、pitch指针与time flag独立、错误类型／NULL／派发失败。SDK完整构建／规定回归、adapter构建均退出0，日志在本批目录。IDA10处注释追加、pure accessor命名、保存／读回成功，见ida-checkpoint-v1.json。

| 修正后实机 | 结果 | 覆盖限制 |
| --- | --- | --- |
| [transactions-v1](../captures/revalidation-20261018/note-read-boundary-v1/transactions-v1/report.json) | 50 RPC／85检查，48次实际C调用。prepare／commit入口的pitch snapshot59与规范60分离时，fixedC/native均59；commit出口60，undo→redo→undo及内部恢复／10秒存活通过 | 一次合法官方pitch事务构造读取状态，不是完整setter／observer／UI重绘证明 |
| [all-notes-v1](../captures/revalidation-20261018/note-read-boundary-v1/all-notes-v1/report.json) | 3,273 RPC／5,005检查，451 Notes上的2,706次实际C读取：pitch、detune、onset、duration、AUTO、detached。与独立文件及官方getter一致，时间用int64字符串保留精度 | 全部为正常保存态；grouped Note的detached=false，true只由隔离fixture覆盖 |
| [worker-v1](../captures/revalidation-20261018/note-read-boundary-v1/worker-v1/report.json) | 15 RPC／34检查，先GUI读6次，再由非GUI55884调用六个真实C导出；观察六次Note RTTI和native pitch均在GUI56636，接收者是同一held Note，值匹配文件 | 单个仍存活的Note；不证明任意悬空指针、并发删除或跨项目持有 |
| [restored-content-v1](../captures/revalidation-20261018/note-read-boundary-v1/restored-content-v1/report.json) | 4,907 RPC／3,770完整示例文件比较通过；源与副本hash不变 | 主要是内容／读取回归，未扩大文本寿命证明 |
| [verification-v3](../captures/revalidation-20261018/note-read-boundary-v1/verification-v3/report.json) | 原始RPC／phase重放、独立文件／受控history比较；初版verification-v1重算12,058检查通过。最终checkpoint共12,081检查，另核对实时身份、DLL、PE导出集合、旧264宏值及仅2项新增、11份源码snapshot和最终IDA保存；v2保留末尾文本ABI旁注追加前的snapshot | 证据重算不产生新的宿主执行覆盖 |

部署工具已按ownership及实时身份仅停止旧测试PID41352。当前新专用 **PID16028**，启动`2026-10-18T15:14:43.9827630Z`，GUI **56636**；本地／安装DLL SHA256 **0aeada82d7e272a1e38dfde38908623af78c51d531d5a975f4a82e30b99904cd**，加载本批deployment-v1/fixture/Sample Project.svp字节一致副本。源／副本SHA256仍577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。公共C导出集合不变。

最终各ABI／消费者旁注已同步；IDA10处注释保留旧文追加本批LIVE／STATIC边界，保存／读回10/10，ida-checkpoint-v2.json。最后产品变动仅注释，没有重复构建／部署。完整目标active，下一项是Note三个字符串getter的返回寿命／线程，及其它类raw C getter；选择／observer／eval／finish、FX公共schema、真实安装激活声库、剩余导出和完整增删改仍在范围内。

## 前一批：桥接句柄复用与重载身份（handle-identity-v1）

证据根目录 [handle-identity-v1](../captures/revalidation-20261018/handle-identity-v1/)。本段覆盖下文仍待核验的wire generation/ABA状态，底层模型删除后的native weak target安全仍未解决。完整目标继续active，按查→增→删→改。

| 项目 | 证据与结论 | 范围限制 |
| --- | --- | --- |
| 旧实现缺陷 | [baseline-v1](../captures/revalidation-20261018/handle-identity-v1/baseline-v1/report.json)，20 RPC／20检查确认：track1释放后编号复用给track2，旧编号的裸／完整类名getName读到track2；过期free使新登记项失效。工程重载后project编号同样复用，旧ID能读新project并释放其引用 | 这是缺陷复现成功，不是ABI parity通过；原始请求／响应及源文件hash保留 |
| 修正 | 共享core统一正int32编号解析、slot解码和不回绕的代际推进；live/mock每槽保留最后编号，free/reset/编码失败回滚不清除它。每次查找核对完整token，内部清理按slot。stale接收者-32004、stale对象参数-32602，合法stale free幂等成功 | 最多512同时存活，累计可超过512；槽位编号耗尽后退役；仅当前服务进程内有效，不改变公共C函数签名／导出 |
| 离线 | sdk-build-v1.log完整SDK／规定回归通过；实际live bridge.c隔离测试覆盖旧bare／qualified接收者、旧参数、free/reload、520轮复用、512同时容量、全部槽位最后int32代际及退役后reset。mock实际dispatcher另验证520轮与reset后新分配，已有retain/release、编码回滚、派发失败测试保留 | 上限和耗尽是隔离证据；mock不证明宿主行为 |
| 实机 | [live-v1](../captures/revalidation-20261018/handle-identity-v1/live-v1/report.json)：3,143 RPC／2,105检查，520轮逐次获取／按独立文件读名称／释放，重用后旧qualified调用拒绝且旧free不影响当前对象；同副本重载的旧project bare／qualified拒绝，旧对象参数在invoker前拒绝 | 没有模型setter、raw写入、输入模拟；不证明任意raw C指针、跨线程、deleted-model target或undo |
| 原始证据重算 | [verification-v1](../captures/revalidation-20261018/handle-identity-v1/verification-v1/report.json)，9,021检查通过。工具按raw RPC重放登记／释放／重载，从独立文件比较名称／计数，并核对token退役、cycles及ownership／工具snapshot | 不仅信任probe的passed摘要；最终checkpoint与回归读回见下行 |
| 新DLL读取回归 | [content-live-v1](../captures/revalidation-20261018/handle-identity-v1/content-live-v1/report.json)：4,907 RPC／3,770文件比较；[curves-live-v1](../captures/revalidation-20261018/handle-identity-v1/curves-live-v1/report.json)：2,006 RPC／1,318比较、351曲线／84点；[structured-live-v1](../captures/revalidation-20261018/handle-identity-v1/structured-live-v1/report.json)：1,526 RPC／6,901检查、451属性／11 FX均通过 | 没有新增setter覆盖；107个保存alt:0仍按官方builder省略逐条保留；样例无编码blocked项 |
| 原生所有权／线程回归 | [lifetime-live-v1](../captures/revalidation-20261018/handle-identity-v1/lifetime-live-v1/report.json)：26 RPC／110检查／164原生事件通过，GUI61328；包括root／selection／current track、OBJECT retain/cleanup/free、String及非空ARRAY析构 | 完整函数加载字节先比对；Frida只观察，不执行native方法。不是整个进程无泄漏或模型删除后存活证明 |
| 最终一致性 | [verification-v4](../captures/revalidation-20261018/handle-identity-v1/verification-v4/report.json) checkpoint：27,455检查，21份源码snapshot；除基线与live身份重放外，重放全部读取回归的raw句柄生命周期、核对实时宿主／DLL、PE导出集合及全部264个layout宏值不变。另[structured-verification-v1](../captures/revalidation-20261018/handle-identity-v1/structured-verification-v1.json)重算13,919检查通过 | 本批未产生新的IDA二进制事实，无需重做已有静态调查或改写IDB；最后产品变动仅注释，未重复构建／部署 |

SDK及adapter构建退出0；按ownership及实时身份仅停止旧测试PID51772，部署专用 **PID41352**，启动`2026-10-18T14:58:43.7334220Z`；本地／安装DLL SHA256 **867257c15fb5d2c21d246b7be42b856a15d009406f368084d090f222bd5cedec**。加载本批deployment-v1/fixture/Sample Project.svp字节一致副本。首次session.status观察超时保留，确认同一进程存活后继续等待，没有重启第二个宿主。live-v1结束内部恢复同一副本、10秒存活；源／副本SHA256仍577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。

wire合同更新为不透明1..2147483647；仓库可见调用者保存返回整数，没有发现其它512句柄编号上限；源码引用的外部host-session.ts不在本仓库，未宣称外部客户端已经实测。每个registry/实际消费者及native weak handle定义旁已注明证据边界；没有新增宿主VA、offset或签名，没有本批IDA二进制事实变动。

本批各probe／构建均已完成，当前PID41352／GUI61328，副本和源文件未改。下一项继续其它读取的线程／类型／生命周期前提、选择／observer／eval／finish、FX公共schema、真实安装激活声库、剩余导出和完整增删改。历史批次中的“当前／最新”保持原时点语境。

## 前一批：非零时间轴、引用音高与混音读取

证据根目录 [scalar-boundary-v1](../captures/revalidation-20261018/scalar-boundary-v1/)。在同一个ownership确认的测试宿主上，先读原样例，再内部加载三份派生fixture：仅改变tempo／meter、另加17.25秒起点、或只改变reference pitch/mute与mixer标量。源／恢复文件逐字节不变；未改变声库、voice、音符、曲线、FX、引用数量或目标。没有模型setter、raw写入、输入模拟、构建、部署或重启；当前仍PID51772／GUI63520／原note-time DLL。

| 核验项 | 原始证据与结果 | 限制 |
| --- | --- | --- |
| 时间轴描述符 | [matrix-v3](../captures/revalidation-20261018/scalar-boundary-v1/matrix-v3/report.json)读到5个tempo／5个meter；真实C count/entry、官方字典、宿主存储和独立文件预期一致 | 指针数组的8B项分别指向24B记录，不是内联公共SDK结构；活对象GUI读取 |
| 非零meter | 小节0/1/4/7/11，4/4、3/4、5/8、7/8、6/8；累计blick为0、4Q、13Q、20.5Q、34.5Q | Q=705600000；小节序号与blick不同，静态builder＋独立前序拍号积分核对 |
| tempo与时间起点 | 120/90/137.5/180/60 BPM，含非整拍3Q+12345位置；起点0与17.25秒；缓存seconds、官方转换和独立分段计算一致 | 空tempo列表、任意NaN／无穷及全int64范围未覆盖 |
| 两个直接native C签名 | double(axis*,int64 blick) @C07D00；int64(axis*,double seconds) @C07E30；160次真实GUI直接调用与官方及文件数学一致 | 标记前后1blick、负位置及末标记之后；逆转换明确允许1blick浮点截断差，不称全精度无损 |
| 引用pitch/time | 42个main／extra refs，C double(Ref*)读signed int32音高，包含-24/-12/-7/-1/0/1/7/12/24；C int64时间与官方／文件一致 | 正常加载状态；不证明setter、跨线程或失效对象安全 |
| mixer | 11轨C embedded指针、gain/pan、track-muted/solo与官方／文件一致；gain含±24、pan含±1及正负小数，覆盖四种mute/solo组合 | 模型值，不证明有效音频、DSP、自动互斥或修改／undo语义 |
| C入口边界 | tempo／meter负索引、NULL axis/out返回INVALID_ARG，one-past返回OUT_OF_RANGE，失败时32B输出哨兵不变 | 无效官方thunk／observer路径未调用；没有拿任意无效地址冒充NULL测试 |
| 恢复 | [restored-content-v1](../captures/revalidation-20261018/scalar-boundary-v1/restored-content-v1/report.json)4,907 RPC／3,770原样例比较通过；内部重载、旧handle拒绝及10秒存活 | 旧handle只在新分配前检测，不证明generation/ABA |

[matrix-v2](../captures/revalidation-20261018/scalar-boundary-v1/matrix-v2/report.json)1,552 RPC／3,717检查通过，688次实际公开C调用；v3在同一DLL／进程、相同fixture字节上补160次直接native换算，仍1,552 RPC、检查增至4,359。两轮各覆盖原样例及三份派生文件；不把重复轮次累加称为更多独立场景。

[matrix-v1](../captures/revalidation-20261018/scalar-boundary-v1/matrix-v1/report.json)保留failed：探针把SVP meter的index原样当成官方输出字段，实际builder BCE160输出position；原始响应与静态指令确认字段映射后另存v2/v3。首轮未加载派生文件，已释放自己取得的handles；不是宿主读取失败。meter描述符第四int32旧名flags只观察到加载值0，未认定其语义，layout已删掉“1 on insert”无充分支持的旁注。

[静态证据](../captures/revalidation-20261018/scalar-boundary-v1/static-v1/index.json)通过IDA MCP提取35完整函数／15闭包表，另[conversion-v1](../captures/revalidation-20261018/scalar-boundary-v1/conversion-v1/index.json)核对两转换核心；输入与加载函数字节核对，旧名称／类型不作签名证据。19函数和15表共34条IDA注释保留旧文追加、save／readback34/34，[checkpoint](../captures/revalidation-20261018/scalar-boundary-v1/ida-checkpoint-v1.json)。

相关ABI与消费者旁已注释；Project RTTI、seconds origin及两转换VA新增4宏、两个签名typedef集中layout，原260宏值保留，现264。产品C源码仅注释改动，去注释token比较确认；没有行为或导出变化。[最终证据／源码checkpoint](../captures/revalidation-20261018/scalar-boundary-v1/verification-v2/report.json)重算原始RPC／C事件与文件数学、复查进程／DLL／IDB并保存源码，另记录C/C++头编译与公共/core guard；其检查数不代表新增宿主覆盖。

目标继续active。正常加载态的这三个非零缺口已补；读取的线程／类型／失效对象前提、其它复杂结果和范围语义、选择／observer／eval／finish全语义、公开FX schema、声库安装／激活来源、9项导出、完整增删改及undo／通知仍未完成。

## 此前：Note时间读取与真实事务快照

证据根目录 [note-time-v1](../captures/revalidation-20261018/note-time-v1/)。本批修正公开C onset／duration读取；此前的“临时值分支”已落实为官方prepareUndo／commitUndo之间的事务快照。完整查→增→删→改目标继续active，以下只证明列出的范围。

静态指令及文件字节确认：Note+0x38是三槽secondary interface，slot1 `0x140BE9350` 返回onset，slot2 `0x140BE9330` 返回duration，有效签名均为 `int64_t(void* secondary_this)`。它们检查Note+0x118：零时读规范字段+0x70／+0x78，非零时读快照+0x120／+0x128。官方getter BODY接收`(&env,result,CallContext*)`，先RTTI转换再调整this，不可当成标量C函数。prepareUndo `0x140C109B0`保存旧时间并激活快照；commitUndo `0x140C104F0`清flag，再继续通知／history处理并减少group+0x2C0计数。详见[static-v1](../captures/revalidation-20261018/note-time-v1/static-v1/)；没有单独调用孤立的flag辅助函数。

| 核验项 | 原始证据与结果 | 限制 |
| --- | --- | --- |
| 旧SDK差异 | [baseline-v3](../captures/revalidation-20261018/note-time-v1/baseline-v3/report.json)：75 RPC／174检查；onset和duration各一次+16，commit入口官方读旧快照、SDK读新规范值，两项`equal=false` | 状态明确是baseline mismatch confirmed，不能当ABI parity |
| 修复后事务态 | [sdk-snapshots-v1](../captures/revalidation-20261018/note-time-v1/sdk-snapshots-v1/report.json)：75 RPC／176检查；prepared／commit入口／出口均符合快照语义，两项`equal=true` | 两个有效官方bridge setter建立测试状态；不证明其它SDK setter或非法输入 |
| history及恢复 | 两条时间修改各undo→redo→undo，重新取得Note handle后读数符合预期；随后内部重载字节一致样例，旧project handle在新分配前拒绝，10秒存活 | 只证明当前操作结果及所记录事件，不证明任意通知、GUI重绘或generation/ABA |
| 普通读取 | [all-notes-v1](../captures/revalidation-20261018/note-time-v1/all-notes-v1/report.json)：28库组451音符，1,924 RPC／3,687检查；902次真实C读取与文件／官方BODY／secondary getter一致 | GUI线程63520、wrapper持有，正常加载态；int64以字符串记录 |
| 非GUI调用 | [worker-read-v2](../captures/revalidation-20261018/note-time-v1/worker-read-v2/report.json)：12 RPC／36检查；C调用者37496，两个native getter在GUI63520，接收者均为Note+0x38，返回地址在adapter模块内 | 一个存活且持有的Note；不证明任意指针／并发销毁安全 |
| 工程完整性 | [restored-content-v1](../captures/revalidation-20261018/note-time-v1/restored-content-v1/report.json)：4,907 RPC／3,770比较通过；源与测试副本哈希不变 | 不涉及保存、音频或其它fixture边界 |

产品实现仅将两个时间getter改为GUI派发、RTTI及secondary表／槽地址校验后调用官方native getter。签名及新增9项常量集中在layout，原251项值保留，现260项；无公共合同或PE导出变化。回归在隔离进程映射实际22字节getter指令，使用不同规范值／快照、非零flag0x80及超过double精确范围的9007199254740995，覆盖RTTI拒绝、NULL和派发失败；完整native回归、SDK／adapter构建及public/core guard通过。离线数据不是DAW内存，没有用raw写入制造实机快照。

失败保留：[baseline-v1](../captures/revalidation-20261018/note-time-v1/baseline-v1/report.json)钩住同字节但非实际slot15的`0x140B82010`，在onset undo缺finish事件处停止；实际slot15是`0x140B852E0`。[baseline-v2](../captures/revalidation-20261018/note-time-v1/baseline-v2/report.json)又错误假设每次history都会finish，redo时session已inactive。两次均恢复／存活通过；v3按真实session状态核对，只观察到一次active finish。该函数有效`void(env*)`，设env+0x90并尾调`observer.slot1(observer,env)`，不能把偶然RAX当结果。SDK两槽observer仍不覆盖已知error路径。

[worker-read-v1](../captures/revalidation-20261018/note-time-v1/worker-read-v1/report.json)返回值正确但全局leaf hook也计入宿主自身UI读取，唯一事件断言失败；v2在同一DLL、工程和进程中按目标secondary接收者及adapter返回地址过滤通过。失败未改写；这些是探针问题，不是宿主ABI失败。

当前专用宿主 **PID51772**，启动`2026-10-18T14:30:23.3002870Z`，GUI63520；本地／安装DLL SHA256 `82656f9bb06e04b293f8448d0cbf32c2adc24f2f143ed833a33c02a452984e40`。[部署](../captures/revalidation-20261018/note-time-v1/deployment-v1/report.json)基于ownership及实时身份仅停止旧测试PID54232，DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP启动并内部打开本批字节一致副本。恢复前仍须重查。

ABI定义及实际C getter旁已注释；8处IDA注释保留旧文追加、保存／读回，[checkpoint-v2](../captures/revalidation-20261018/note-time-v1/ida-checkpoint-v2.json)。最后更新仅注释，未重复部署。证据检查工具`tools/verify_note_time_evidence.py`从原始RPC／事件和源工程重算，不把baseline mismatch当通过；[最终证据及源码checkpoint](../captures/revalidation-20261018/note-time-v1/verification-v2/report.json)另核对当前进程、DLL、IDB和源码快照。

下一项继续非零时间轴／reference pitch／mixer mute-solo与其它读取缺口；公开FX完整schema、选择／observer／eval／finish全语义、声库安装／激活来源、其它所有权、generation/ABA、剩余导出及完整增删改仍未完成。

## 此前：变化FX／属性和两个公开C读取导出

证据根目录 [structured-boundary-v1](../captures/revalidation-20261018/structured-boundary-v1/)。补样例中未覆盖的场景，fixture只改变FX或12个Note的attributes，SDK轮额外改变这些Note的detune；源／恢复文件逐字节不变，voice及reference子树不变。完整目标继续active。

| 核验项 | 结果 | 范围 |
| --- | --- | --- |
| FX启用／参数 | 11个不同配置，20个enabled效果器，各类与all-on、正负EQ gain、非零参数和clean/hall/room均通过 | 每轮61 RPC／795比较；getter owned值＝bridge JSON＝文件；不证明DSP音频或setter拒绝边界 |
| 属性非零 | 12个音符8种数值override、布尔组合、english/arpabet、四个phoneme字段，通过全部451份字典读取 | [matrix-v1](../captures/revalidation-20261018/structured-boundary-v1/matrix-v1/report.json)属性1,526 RPC／7,211检查；正常加载态，原alt:0差异仍留存 |
| 公开C language | 补齐原缺失导出；451次真正C调用匹配文件及官方标量getter | 同GUI线程85608，RTTI确认Note且wrapper持有；只证明当次借用字符串读取 |
| 公开C detune | 补齐原缺失导出；451次int(Note*)调用匹配文件及官方标量getter，含-18..15及原-25 | [matrix-sdk-v2](../captures/revalidation-20261018/structured-boundary-v1/matrix-sdk-v2/report.json)属性轮2,428 RPC／11,270检查，902次C调用／902次官方标量调用 |
| 失败保留 | matrix-sdk-v1有535项SDK检查失败，官方标量0失败；恢复／存活通过 | 探针保存可复用Frida retval对象，外层调用时接收者变了；复制数值地址后v2通过，未改SDK读取逻辑 |
| 恢复后内容 | [restored-content-v1](../captures/revalidation-20261018/structured-boundary-v1/restored-content-v1/report.json)4,907 RPC／3,770比较通过 | 内部恢复字节一致副本，旧handle在新分配前拒绝，10秒精确进程存活 |

SDK／adapter构建及规定离线检查通过，只新增两个现有C getter的PE导出，无删项，公开适配器导出缺口从11减至9；其余缺项见[verification-v1](../captures/revalidation-20261018/structured-boundary-v1/verification-v1.json)，13,683项保存证据重算通过。该检查不替代新的宿主行为覆盖。

当前专用宿主PID54232，启动2026-10-18T14:10:56.3928330Z，GUI85608；安装／本地DLL SHA256 `0a3f6b406e7581dcc644a746bc00ddca37cbd6911a71dcf88371de84640a9646`，加载本批deployment-v1中的示例副本。按ownership及实时身份替换旧测试PID69640；恢复工作仍须重查。[部署](../captures/revalidation-20261018/structured-boundary-v1/deployment-v1/report.json)保留完整身份／哈希与内部加载结果。

[static-v2](../captures/revalidation-20261018/structured-boundary-v1/static-v2/index.json)通过维护工具／IDA MCP核对6函数／4闭包表，Note+0x68 int32、Note+0xB8 String和实际RTTI cast；reverb enum分支证据在static-v1。layout及实际C getter定义旁已注释；六处IDA注释保留旧文追加、保存／回读，[checkpoint](../captures/revalidation-20261018/structured-boundary-v1/ida-checkpoint-v1.json)。只读已持有对象上的C调用不证明任意类型、失效指针、跨线程或长期String寿命；load/read不证明setter／undo／音频行为。最后仅注释更新未重复部署。

下一项继续非零时间轴标记、reference pitch、mixer mute/solo及临时编辑态读取，再解决选择／observer／eval／finish等增删改前提。公开C FX完整schema、声库来源、其它消费者所有权、generation/ABA、剩余导出与增删改仍待完成。

## 此前：属性／FX结构化读取

证据目录 [structured-reads-v1](../captures/revalidation-20261018/structured-reads-v1/)。本节覆盖下文旧“仅静态／生成目录缺项／未实测字典”的状态。完整目标仍active，尚未进入增删改。

| 项目 | 当前证据与结论 | 限制 |
| --- | --- | --- |
| 官方属性 | 451个owned字典；[原native-v1](../captures/revalidation-20261018/structured-reads-v1/native-v1/report.json)保存107个文件alt:0缺失的失败 | BCCCE0不输出alt；不补造字段，不把全文件schema一致称为通过 |
| 官方FX | [fx-native-v1](../captures/revalidation-20261018/structured-reads-v1/fx-native-v1/report.json)：11完整对象／400比较通过 | 当时是借用有效GUI getter context的探针调用，不是公开SDK支持 |
| 生成目录 | [registration-v1](../captures/revalidation-20261018/structured-reads-v1/registration-v1/registrations.json)从BA7DD0提取10注册；[catalogue-v1](../captures/revalidation-20261018/structured-reads-v1/catalogue-v1/report.json)精确还原原368项后仅加getFxParams，现369项 | setter arity未猜；原其它项未重新证明行为 |
| live字典编码 | [bridge-live-v1](../captures/revalidation-20261018/structured-reads-v1/bridge-live-v1/report.json)：451属性／11 FX，1,526 RPC／6,901检查通过，逐项JSON＝owned native；属性按官方文件投影比较 | 文件差异逐条留存；11轨FX相同且全部disabled，不涵盖启用／变化组合 |
| 所有权／类型 | 普通字典与模型共享1415C55F0；__ptr__ OBJECT weak handle区分模型；462个外层结果cleanup均在GUI线程54768观察到 | 嵌套模型retain／失败回滚新增离线测试通过；不是任意实机生命期／全进程无泄漏证明 |
| 公开C FX | `sv_mixer_get_fx_params`仍UNSUPPORTED，实际声明／定义旁有范围说明 | `sv_fx_params_t`缺少EQ filters/q、reverb type等，禁止静默投影后称完整支持 |
| 部署后回归 | [内容](../captures/revalidation-20261018/structured-reads-v1/deployed-content-v1/report.json)4,907 RPC／3,770比较；[曲线](../captures/revalidation-20261018/structured-reads-v1/deployed-curves-v1/report.json)2,006 RPC／1,318比较均通过 | 正常保存样例状态；不证明全部读取／修改 |

产品修复在bridge.c：未标注类型的DynamicObject递归编码为JSON字典，已知模型类保留handle；数组与字典共用512项／8层预算，2048字节上限不变。首轮14失败来自顶层ret_class为Unknown而非NULL；修正后4失败来自测试reset基础handle的执行顺序；日志v1/v2保留，v3完整离线回归及最终bridge定向测试通过。旧native探针使用Frida保留this.context在执行FX前出错，已改callContext；失败没有转写成ABI崩溃或成功。

SDK／adapter构建成功并按确切ownership替换旧测试宿主。当前专用PID69640、启动2026-10-18T13:58:01.8356960Z；DLL SHA256 `1ff855b541326c9aec8a1b42378d622ed2bb3d264c3a19af544a24e57dcc825f`，加载本批deployment-v1中的字节一致副本。[部署报告](../captures/revalidation-20261018/structured-reads-v1/deployment-v1/report.json)记录进程／模块／文件哈希；源工程未改，实测10秒存活。恢复时重查身份。

layout相关VA、wrapper/entry布局及实际未实现的公开getter旁已补证据范围；IDA七处函数／数据字节重新核对，其中六处注释追加后保存／回读，[checkpoint](../captures/revalidation-20261018/structured-reads-v1/ida-checkpoint-v1.json)。[verification-v1](../captures/revalidation-20261018/structured-reads-v1/verification-v1.json)13,919项重算原始RPC/native/文件投影的一致性，不扩展行为覆盖。最后仅注释更新未重建。wire兼容变化详见[BRIDGE_JSON](BRIDGE_JSON.md)。

下一项补FX enabled／变化参数和属性非零边界，再继续临时态及其它读取。选择、observer/eval、finish、公开schema／导出、安装激活声库、其它结果消费者、generation/ABA和增删改均仍在范围内。

## 此前：主组曲线加载转换

证据根目录为 [curve-load-v1](../captures/revalidation-20261018/curve-load-v1/)。本节覆盖旧批次“boundary-v1原因未隔离”的状态；原失败报告保持不变。主组输入的点与音符先被正确反序列化，随后宿主转换主组内容。原600点失败来自核验工具假设加载后的主组仍等于文件主组，不是本例getter漏读已有点。

| 对照/阶段 | 实测结果 | 证据与范围 |
| --- | --- | --- |
| 完整8例矩阵 | 主组/库组 × 0/12音符 × mouthOpening/pitchDelta；库组全部4点，主组最终全部0点 | [matrix-v5](../captures/revalidation-20261018/curve-load-v1/matrix-v5/report.json)，118 RPC/112检查；各组UUID和getter时raw曲线指针留存 |
| 反序列化 | `C39440`返回时base树已有4或600点，`C3CC80`返回时主组已有0/12音符和正确曲线点数 | 同报告load_events；[静态字节/指令](../captures/revalidation-20261018/curve-load-v1/static-v1/index.json)核对。格式pitchControls为空不妨碍pitchDelta基树加载 |
| reader转换 | `C35950`逐轨调用`C33C60`；其`C33F85`调用`BE3B60(curve, DL=1)`，同一曲线baseCount4/600→0 | [normalization-v1](../captures/revalidation-20261018/curve-load-v1/normalization-v1/report.json)，3例/86 RPC/64检查，已核对新增探针函数的完整加载字节，线程67572 |
| 12音符主组 | 新增库组保留12音符和4点，原主组变空；library2、含main引用3 | 同报告loaded_groups及normalizer前后快照；未证明任意重叠引用/裁剪边界的转换语义 |
| 原600点失败 | parse及normalizer入口600；clear后0；转换后library0、含main引用1 | 原失败fixture字节未变，临时组没有音符而被移除。getter和SDK都读当前空模型；不从文件补造SDK结果 |
| 清理/恢复 | 每轮恢复原示例副本，旧handle拒绝、10秒存活；最终内容3,770比较通过 | [restored-content-v1](../captures/revalidation-20261018/curve-load-v1/restored-content-v1/report.json)，4,907 RPC。源工程/副本/测试文件哈希检查 |

静态证据显示`C33C60`先把主组复制到名为`@SYV_CVT_TMP_GRP`的临时库组，清空主组音符和曲线，按引用边界切分；后续按临时名称及零音符条件删除组。空库组本身不会仅因零音符而丢失4个pitchDelta点。不能把“空组就忽略自动化”或“pitchDelta必须用pitchControls”当作本例原因。

已在layout对应字段旁、正常曲线getter消费者旁补注释，并集中6个已观察的ID/tree offset及2个新识别VA。normalizer只证明有效输入为RCX指向project-slot指针的地址、RDX为Track*；clear只证明RCX=Automation*、DL=flag以及官方加载路径flag1。返回、通用校验、overlay与undo合同未完成，不新增可调用typedef、不直接调用这些入口。原243宏值保留。5处IDA函数注释追加后保存/逐字回读：[checkpoint](../captures/revalidation-20261018/curve-load-v1/ida-checkpoint.json)，未关闭重开IDB。

工具 [probe_curve_load_matrix.py](../tools/probe_curve_load_matrix.py) 的探索失败均保留：matrix-v1假设主组音符数不经转换；v3/v4固定长度UTF-8观测解码错误，v3失败前未保存事件明细，v4保留；migration-v1方法名错误，v2采用已有目录的getNumNoteGroupsInLibrary。每轮恢复成功。它们不作为ABI失败或通过证据。成功报告的status表示观测断言与恢复完成，文件输入未保留在主组的差异仍逐例记录。

本批没有修改产品行为或部署DLL。专用宿主PID46860和B44构建均重新核对；后续仍需再次确认实时身份。读取、增删改及剩余ABI目标继续active。

证据收尾见 [verification-v2](../captures/revalidation-20261018/curve-load-v1/verification-v2.json)：628项检查核对完整矩阵、原600点转换、逐条RPC关联、文件/部署/IDB哈希、旧宏保留和最终源码快照。v1仅“旧宏数量”检查失败：验证器的`\s+`跨行把无值header guard计入有值宏，已改为仅空格/tab；原失败报告保留。公共/core边界guard、修改文件空白检查和两个工具语法检查通过。没有将证据一致性检查当作新增实机行为覆盖。

随后开始属性/FX的静态核验：[properties-static-v1](../captures/revalidation-20261018/curve-load-v1/properties-static-v1/)。Note.getAttributes的零参body BBE350经BCCCE0把Note+0x80转换为native OBJECT并retain；closure14159B770的slot2 B8A910加8后进入body。TrackMixer.getFxParams的零参body BA7750把mixer+0x58交给C56AA0构造结果；closure141599090的slot2 B8E850同样加8。注册函数BA7DD0静态路径以getFxParams名称构造该闭包，但当前生成目录缺少此项。layout对应两个VA旁注明STATIC和未覆盖范围；未手改生成目录、未实机调用结构化getter。两处IDA函数注释保存/回读见同目录checkpoint，它晚于verification-v2的采集哈希。下一项核对builder、动态字典representation和所有权，并通过提取工具补齐目录后实测；现有SDK FX返回UNSUPPORTED不被描述为已支持。

## 当前结论

示例中的 11 轨、42 个组引用、28 个库组及 451 个音符已完成正常值读取比较。早期第二轮共 4,907 次 RPC、3,770 项比较通过；后续已修复／部署派发和嵌套数组读取，在独立测试宿主上完整内容及351曲线点集也通过，见下一节。它证明本样本上的读取结果，不代表全部 C ABI、错误分支、修改、撤销或字符串所有权已验证。

证据：[报告](../captures/revalidation-20261018/sample-read-content-v2/report.json)、[逐条请求和原始响应](../captures/revalidation-20261018/sample-read-content-v2/rpc.jsonl)。工具：[revalidate_sample_reads.py](../tools/revalidate_sample_reads.py)。工具仅允许列明的 getter、只读 legacy RPC 和 bridge handle 释放；没有 Lua 执行、部署、重启或业务修改。

## 最新修正和实机验证

最新为公开SDK曲线批次 `curve-sdk-v2`，下面Var所有权／read-fixes是先前批次。3个SDK getter迁至 [sv_automation.c](../sdk/backend/live/sv_automation.c)，使用已核对的Automation类型检查与官方getType/getAllPoints；GUI线程内解码并释放结果，不再使用已判错的+0x10 String／+0x18,+0x20 vector。类型名复制到SDK存储且无固定截断，通过调用线程／fiber的FLS清理。公开合同明确借用寿命、零基索引、OUT_OF_RANGE和失败不改输出；mock对齐越界码。build131585适用，现有wired session和正常保存状态，未证明编辑overlay／SDK独立首次环境创建。

| SDK曲线批次证据 | 结果和范围 |
| --- | --- |
| [SDK构建](../captures/revalidation-20261018/curve-sdk-v2/sdk-build-v1.log)／[adapter构建](../captures/revalidation-20261018/curve-sdk-v2/adapter-build-v1.log) | 均退出0；生产代码隔离测试包含600点、>2^53 blick、长UTF-8、线程隔离及线程退出清理6/6、畸形结果、错误输出不变；既有警告仍保留 |
| [实机SDK](../captures/revalidation-20261018/curve-sdk-v2/sdk-live-v1/report.json) | 351曲线／84点，2,190次C导出调用、1,570RPC、8,536比较通过。文件独立预期、官方getter、SDK三方比较；不是以bridge测试代替SDK |
| [SDK原始请求响应](../captures/revalidation-20261018/curve-sdk-v2/sdk-live-v1/sdk.jsonl)／[原生事件](../captures/revalidation-20261018/curve-sdk-v2/sdk-live-v1/native-events.json) | 从官方成功cast取得raw对象，保持bridge handle直至SDK读取结束。2,274 body／结果cleanup事件在窗口线程67572；先比对5函数完整内存字节，再挂钩，异常继续传播 |
| [600点边界](../captures/revalidation-20261018/curve-sdk-v2/boundary-v2/report.json) | 缩小的单轨／单库组fixture，保留原12音符及引用／voice，mouthOpening扩为600点。18曲线、708次C调用、2,819比较、1,308原生事件通过。bridge collection -32006按编码限制记录，官方逐点get的600值与独立文件／SDK一致 |
| [恢复后完整内容](../captures/revalidation-20261018/curve-sdk-v2/restored-content-v1/report.json) | 内部恢复字节一致示例副本后4,907请求／3,770比较通过。旧handle在新分配前拒绝，10秒存活。源文件未改，不证明generation/ABA |
| [IDA检查点](../captures/revalidation-20261018/curve-sdk-v2/checkpoint.json) | 3处静态／实机注释追加并保存回读。数据注释1024字符截断被断言发现，保留完整旧文并缩短新增摘要后保存回读一致；未改名称／类型／机器码，未关闭重开DB |
| [签名统一](../captures/revalidation-20261018/curve-sdk-v2/signatures-equivalent-v2/report.json) | dynamic_cast、Var cleanup/copy函数指针统一到layout，4个消费者迁移；编译汇编逐字节一致，未因此重启／部署。原242宏值不变，新增Automation TD |

[部署报告](../captures/revalidation-20261018/curve-sdk-v2/deployment-v1/report.json)：按确切ownership身份停止测试PID36520，新PID46860启动于 `2026-10-18T12:46:48.0050070Z`；本地／安装SHA256为 `b44bae9f6a3efee12e4149a0833e152d5ea45a966414a055cfc55ebc15d62edc`，模块路径核对。只对被观察的5函数比较了加载字节，不宣称整个加载DLL与磁盘字节相同。源码和证据收尾见 [verification-v2](../captures/revalidation-20261018/curve-sdk-v2/verification-v2.json)。

[首个边界失败](../captures/revalidation-20261018/curve-sdk-v2/boundary-v1/sdk-live/report.json)保留：空mainGroup.pitchDelta的文件600点在官方、SDK及native返回数组中均为0点，6项失败，未当作通过。测试自动恢复成功。尚未隔离是pitchDelta／pitchControls格式语义、主组／空组处理，还是实际树状态；不能凭双方都为0宣称ABI或fixture正确。成功的600点证据来自已知能加载非空mouthOpening的库组，不能抹去这一缺口。内部copy core的R8B语义、临时状态、属性／FX以及其余ABI和增删改前提继续待查。

最新为 Var 所有权批次 [ownership-v1](../captures/revalidation-20261018/curve-sdk-v1/ownership-v1/verification-v1.json)。以下 `read-fixes-v1` 是前一批。Var的cleanup/copy槽和八种tag表、官方value-slot调用、数组／wrapper析构链已核对指令与输入字节；layout保留240宏值，新增+0x58／+0x60两项旁注。新helper只处理原生owned值，拒绝borrowed合成wrapper；pool getter消费点的错误两参解释已修正。

bridge给registry独立持有引用，编码后释放结果，数组内对象先retain；重复映射不重复retain，free/reset释放，编码失败回滚新增handles。root/free及registry访问改为GUI线程。离线生产helper测试覆盖String、空单例、标量、父子释放顺序与误释放拒绝；bridge覆盖去重、重复free、失败编码回滚和派发失败保留状态。构建：[SDK](../captures/revalidation-20261018/curve-sdk-v1/ownership-v1/sdk-build-v1.log)、[adapter](../captures/revalidation-20261018/curve-sdk-v1/ownership-v1/adapter-build-v1.log)，均退出0；既有警告仍在日志，不代表全部已处理。

[部署](../captures/revalidation-20261018/curve-sdk-v1/ownership-v1/deployment-v1/report.json)接管确切旧测试宿主PID18228，核对先前ownership报告与实时身份后停止；新PID36520启动于 `2026-10-18T12:23:13.6228310Z`，本地／安装DLL为 `0385ea589b17da69275d818416e8ad6d272a9bd585e3f7d7597d6686f1804128`，模块路径一致。仍未比较整个加载镜像的字节；探针只比较5个被观察函数的完整字节，再挂钩。加载本批字节一致示例副本，源文件不变。

| 本批证据 | 结果及边界 |
| --- | --- |
| [完整内容](../captures/revalidation-20261018/curve-sdk-v1/ownership-v1/content-live-v1/report.json) | 4,907请求、3,770比较通过，正常状态11轨／42引用／28库组／451音符等 |
| [完整曲线](../captures/revalidation-20261018/curve-sdk-v1/ownership-v1/curves-live-v1/report.json) | 2,006请求、1,318比较通过，351点集含7非空、84点；仍是bridge，非SDK直接getter |
| [原生生命周期跟踪v2](../captures/revalidation-20261018/curve-sdk-v1/ownership-v1/lifetime-live-v2/report.json) | 13请求、94事件；copy1->2、结果cleanup2->1、free1->析构，嵌套ARRAY析构和String cleanup可见。窗口线程76576，完整[trace](../captures/revalidation-20261018/curve-sdk-v1/ownership-v1/lifetime-live-v2/trace.json) |
| [扩展跟踪v4](../captures/revalidation-20261018/curve-sdk-v1/ownership-v1/lifetime-live-v4/report.json) | 26请求、164事件，另验root四类对象、getSelection和getCurrentTrack的bare方法解析及释放 |
| [重载](../captures/revalidation-20261018/curve-sdk-v1/ownership-v1/reload-live-v1/report.json) | active session／未释放handle下重载成功，旧handle在新分配前拒绝，10秒进程存活；不证明generation/ABA |
| [IDA检查点](../captures/revalidation-20261018/curve-sdk-v1/ownership-v1/checkpoint.json) | 19处追加注释保存并回读，原注释保留；未改名称、类型或机器码，未关闭重开数据库 |

失败原文保留：[跟踪v3](../captures/revalidation-20261018/curve-sdk-v1/ownership-v1/lifetime-live-v3/report.json)仅两项wire类型名预期错误，工具把ArrangementView/MainEditorView写成Arrangement/MainEditor。核对目录命名和裸方法消费后修正工具，v4通过；产品未因该失败改动。第一次静态补采集误选0x140BB7BF0，工具拒绝非函数入口；部分输出保留在static-confirmation，重新定位0x140BB7C80后另建static-confirmation-v2，未覆盖旧结果。v2探针进程与曲线runner曾同时存在，但原始RPC时间区间不重叠，见verification-v1，避免将其它请求的事件归入探针。

本批只解决列明的结果／registry路径。STRING/scalar copy仍只有静态和隔离证据；`invoke.chain`等消费者泄漏、SDK直接曲线getter、generation/ABA、reset派发失败恢复及全进程泄漏尚未解决。下一项是SDK曲线读取，之后继续读取缺口及增删改前提。下面保留前一批的独立证据。

用户的 goal 文件明确要求修正已判错路径后继续实机验证。本批证据位于 `captures/revalidation-20261018/read-fixes-v1/`；修改前8个源码文件逐字节留存在 [before manifest](../captures/revalidation-20261018/read-fixes-v1/before/manifest.json)，没有覆盖接手前其它改动。

| 路径 | 修正／实测结果 | 证据与边界 |
| --- | --- | --- |
| GUI 派发 | 单次消息传 token，经受锁保护的登记表查找；回调结束后才发完成事件。30秒内未开始可取消并注销，迟到消息找不到旧栈；已经开始则同步等待到完成，不重试回调 | 实际生产代码提取到 message-only window 测试：超过1秒和超过30秒的回调、重入、hook receiver重复消息、取消及迟到 token 均通过。没有在实机故意挂起 GUI；多调用者并发 setup 尚未单独验证 |
| bridge 点集 | 支持嵌套数组，累计数组元素512、深度8、结果2048字节；循环／超限返回 `-32006` | SDK native 回归及真实非空点集通过；没有把字典结果或 result 所有权一并宣称解决 |
| native open | session finish/release 与 document 解析移到 GUI 回调；静态核对路径 String 消费、调用方引用克隆和最终 document+0x2718 替换 | [静态输入](../captures/revalidation-20261018/read-fixes-v1/project-open-static/index.json)、[依赖](../captures/revalidation-20261018/read-fixes-v1/project-open-dependencies/index.json)、[安装链](../captures/revalidation-20261018/read-fixes-v1/project-install-chain/index.json)；只测有效同版本样本，不证明错误／转换 UI 路径 |
| 部署身份 | 旧 PID61272 按实时监听者、路径、创建时间再次识别后停止，DLL备份保留；新建专用 PID18228，DETACHED_PROCESS \| CREATE_NEW_PROCESS_GROUP。模块路径和安装／构建哈希一致 | [deployment report](../captures/revalidation-20261018/read-fixes-v1/deployment-v1/report.json)。新进程启动 `2026-10-18T11:52:37.0893020Z`；第一次就绪读取超时保留，确认同一进程存活后继续等候，未再次启动。未比较加载内存字节 |
| 样本内容 | 新 DLL 上4,907次请求、3,770项比较通过 | [deployed-content](../captures/revalidation-20261018/read-fixes-v1/deployed-content-v1/report.json)，仍是正常值覆盖 |
| 完整曲线 | 2,006次请求、1,318项比较通过，351个完整点集（344空／7非空）、84点 blick 和 value 与文件一致，零阻断 | [deployed-curves](../captures/revalidation-20261018/read-fixes-v1/deployed-curves-v1/report.json)。value容差1e-6，blick和点数精确；点间插值和 SDK 直接曲线 getter 未验证 |
| active session重载 | 活跃环境和一个旧 project handle 存在时，内部重载同一副本成功；旧 handle 在新分配前返回-32004；文件名／11轨和10秒精确进程存活通过 | [reload](../captures/revalidation-20261018/read-fixes-v1/reload-v1/report.json)。不证明编号重新分配后的 generation/ABA 安全、通知或 undo |

本批 DLL SHA256 为 `9bce31011179dc0c1f1bb81fa92b113ab123b94af4d8436068b2b668c41a52cd`。当前加载 `read-fixes-v1/deployment-v1/fixture/Sample Project.svp`，是根目录示例的字节一致副本，源文件未改。SDK [v2构建日志](../captures/revalidation-20261018/read-fixes-v1/sdk-build-v2.log) 和 [adapter日志](../captures/revalidation-20261018/read-fixes-v1/adapter-build-v1.log) 均成功；首轮 native 回归、SDK v1构建也保留。v1之后因新增工程加载线程修正而重建v2，未删改旧日志。

部署工具为 [deploy_abi_read_fixes.py](../tools/deploy_abi_read_fixes.py)，强制确切PID及样本前提，备份后部署并记录新PID；重载工具为 [verify_project_reload.py](../tools/verify_project_reload.py)，仅允许 captures 内的字节一致副本。只读工具现支持 `--fixture` 与 `--require-adapter-match`，用于将实机结果绑定到测试副本和安装构建。

本批新增3条 IDA 注释并保存回读，见 [checkpoint](../captures/revalidation-20261018/read-fixes-v1/ida-notes-v1/checkpoint.json)，累计47条。下面的 PID61272／DLL不一致／未修正描述是早期证据，不是当前部署状态。

本批收尾证据：[verification-v1](../captures/revalidation-20261018/read-fixes-v1/verification-v1.json) 核对部署／两组读取／重载／归档和保存结果；[verification-v2](../captures/revalidation-20261018/read-fixes-v1/verification-v2.json) 另核对深度8通过／9拒绝、累计元素512通过／513拒绝、循环与转义边界的实际编译测试，并保存13份[实测版本源码快照](../captures/revalidation-20261018/read-fixes-v1/verified-sources/manifest.json)。工具快照与各实机报告的采集哈希相符。240个layout宏值保留，公共/core guard和diff空白检查通过；仍不是全部目标完成证明。

## 身份和适用范围

- 宿主 PID61272，启动时间 `2026-10-18T10:31:58.1429000Z`；读前／读后监听者身份相同。将来的操作必须重新识别进程。
- 加载路径由 `sv_get_project_info` 和 bridge getter 读取，均为 `E:\Github\SV2\Synthesizer V Studio 2 Pro - Sample Project.svp`。
- 源工程前后 SHA256 均为 `577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。未重新加载、保存或写入源工程；本轮只读，不需要还原业务修改。
- 本地 adapter 磁盘 SHA256 `9e02429799dcd4f416c222867ff6f585619b737494aae4cf399cbff64e5d3504`；安装目录磁盘 DLL 为 `70c6572107bf28bafecc895a087c0208a24292fa02d79aebaa7e0af9343453d6`。两者不同，也没有测量已加载 DLL 内存镜像哈希。因此实机结果归属于被观察进程，不能说当前源码构建已部署通过。
- 静态输入 SHA256 `a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3`，固定基址 `0x140000000`；使用权威 `.i64` 的 IDA MCP，提取指令与镜像字节比较相同。未将该静态镜像等同于已加载进程代码。
- bridge 首次 `getProject` 创建并连接 SDK script environment。末尾 `session.status` 为 active；未调用 eval、finish 或释放环境，以免把未核验的通知路径混入读取试验。工具释放了自己取得的 586 个 registry handles；这不是销毁宿主对象或环境。

## 已覆盖的读取

| 对象 | 独立预期与实际检查 | 仍未覆盖 |
| --- | --- | --- |
| Project | 文件路径、11 轨、28 库组；轨道顺序与文件一致 | 空文件名、多个文档、非法索引 |
| Track | 11 个名称、每轨组数，含主组共 42 引用；legacy 与 bridge 分别比较文件 | 轨道构造、删除和选择 |
| NoteGroupReference | 42 个目标组 UUID／名称／音符数、时间偏移、音高偏移、主组／伴奏／静音标记 | pitchOffset 全为 0；不能证明非零音高偏移或转换边界 |
| NoteGroup | 按 UUID 关联全部 28 库组，不依赖库顺序；11 主组都是空组 | 删除后的生命期、并发编辑、越界读取 |
| Note | 全部 451 个音符的 pitch、onset、duration、lyrics、phonemes、detune、languageOverride；逐字段与文件比较 | 极值、非法值、撤销中／未完成编辑状态 |
| 文本 | 歌词覆盖拉丁字符和中日韩文字；音素 450 空、1 非空；语言覆盖与文件 `attributes.languageOverride` 比较 | 所有权、长期泄漏、嵌入 NUL、任意长度 |
| Mixer | 11 组 gainDecibel／pan，容差 `1e-6`；mute／solo 均与文件一致 | mute／solo 样本均 false；FX 未核验 |
| TimeAxis | SDK direct 路径：1 个 tempo（blick0，160 BPM）和 1 个 meter（measure0、4/4、blick0） | 非零标记、结构 stride、flags、seconds 字段及换算边界 |
| Duration | bridge 与 SDK 均返回 `249182796800` | 仅为两条宿主路径一致；音频／裁剪等时长语义未独立证明 |

legacy `sv_get_notes` 每个引用只读最多前 8 个音符，共 42 次请求，以限制旧手工 JSON／缓冲区路径。全部音符覆盖来自 bridge 对 28 个库组的逐音符读取，不能将 legacy 前缀检查写成 legacy 全量覆盖。

第一轮 [content-v1](../captures/revalidation-20261018/sample-read-content-v1/report.json) 保留 8 项比较失败。失败源于本轮工具把语言覆盖当作音符顶层字段；文件实际放在 `attributes` 中。修正预期层级并增加全部 451 个官方语言 getter 后，第二轮全部通过。原始失败未删改，不归因于宿主 ABI。

自动化曲线另有[只读报告](../captures/revalidation-20261018/sample-curves-v1/report.json)和[请求／响应](../captures/revalidation-20261018/sample-curves-v1/rpc.jsonl)：39 个组中的 351 条曲线类型／插值模式（350 cubic、1 cosine）、344 条空曲线的完整点集，以及非空曲线全部 84 个已保存控制点处的 `get(blick)` 值均符合文件。2,006 次请求、1,143 项比较无差异，但 7 条非空曲线的 `getAllPoints` 均报 `-32603 result encoding failed`，所以总体记为 **partial**，退出码1。控制点取值一致不能证明完整点集没有额外点，也未覆盖点间插值、linear 模式或 SDK 直接字段读取。

[曲线静态证据](../captures/revalidation-20261018/curve-getters-static-v1/index.json)确认 `getAllPoints` 生成点数组组成的外层数组；当前 bridge 对数组元素递归时禁用了数组编码，故缺少嵌套数组的读取通道。未把 RPC 编码错误算成宿主 ABI 错误；也未修复编码器。工具为 [revalidate_sample_curves.py](../tools/revalidate_sample_curves.py)，复用只读客户端，只有这两类编码错误可作为明确的未覆盖项继续记录，其余异常仍停止。

## ABI 的位置和入口区别

[源码 inventory](../captures/revalidation-20261018/c-abi-layout-v2/inventory.json) 对 live 和 adapter/src 的 12 个 C/C++ 文件做 lexical 检查：layout 有 240 个宏，102 个 `SV_VA_*`，其中 95 个函数入口、7 个数据／表地址；95 个函数字节与静态输入相同。排除注释、字符串和生成目录后，这 12 文件未发现 layout 外的裸宿主 VA。

**地址集中不等于签名集中。** 仍有 57 个函数指针 lexical 候选位置散落消费者，包含普通 callback，不能称为 57 个宿主 ABI。`NativeDbDesc` 等私有 representation 也仍在消费者中。公共 C 合同继续由 `sdk/include/sv_sdk.h` 拥有，不能并入私有 layout。

[26 个 getter 闭包槽位和 trampoline](../captures/revalidation-20261018/sample-getter-static-v1/index.json)、[26 个被调用 body](../captures/revalidation-20261018/sample-getter-bodies-v1/index.json) 的字节均匹配。slot2 trampoline 将 RCX 加 8，再调用 body：前者收 closure，后者收 env pointer cell；另外两参是 result 和 context。`SV_VA_NOTE_GET_PITCH` 等宏是 body 地址，不能按 `int (*)(Note*)` 调用，也不能把 body 与闭包 slot2 地址互换。

音符时间字段另有 [secondary-vtable 证据](../captures/revalidation-20261018/note-time-secondary-v1/index.json)：构造函数把表 `0x14159CCA8` 放到 note+0x38；slot1→`0x140BE9350`，slot2→`0x140BE9330`。正常分支读取 note+0x70/+0x78；当 note+0x118 非零时，官方 getter 改读 note+0x120/+0x128。SDK 直接字段读取绕过此分支，故只标记正常状态部分核验，未声称完全等价。

## 本轮静态发现的错配

以下原始发现均有 [官方调用方／被调函数指令](../captures/revalidation-20261018/c-abi-callers-v2/index.json) 支持。未在用户宿主故意触发错误；选择／eval／observer等问题仍未修正，派发／编码／工程加载修正进展见最新批次。

| ABI | 结论 | 证据定位 |
| --- | --- | --- |
| `SV_VA_PROJECT_SET_CURRENT_TRACK` / `0x140A853B0` | 实际接收 document、track、uint8 flag、optional ref。SDK 传 project 且只传两参，消费者 ABI 核验失败 | `editor_track_invoker` 的 `0x140B9683C..84C`；`track_activate_core` 读取 document+0x2720、R8B、R9 |
| `SV_VA_MAIN_EDITOR_SET_TG` / `0x140AA2170` | 实际第三／四参是 flag、ref；SDK 传 ref、0，位置反了 | `editor_select_core` 的 `0x140AA218C/19C`；`editor_update_caller` 的 `0x140AC3E8C..EA4` |
| env slot9 / `0x140B85660` | 入口覆盖传入 R8，给 helper 传自己的局部变量。SDK 的 `runStatus` 不是调用者输出参数，其初始 0 不能证明执行成功 | `lua_source_slot9` 的 `0x140B85666` 及 helper 调用 |
| 两槽 SDK observer | 编译错误访问 slot3，运行错误访问 slot2／4；两槽表不能覆盖这些路径 | `lua_source_helper`、`lua_runtime_error_helper`，官方 observer 表 `0x14159C420` 至少五槽 |
| env finish slot15 | 实际是 `0x140B852E0`，设置 env+0x90 并调用 observer slot1。旧 skill 的 `0x140B82010` 不适用于此槽 | `lua_finish_slot15`；SDK observer 只加计数，不能证明 UI 重绘；undo-record 也递增同一计数 |
| pool getter / `0x140F08AF0` | 无需输入参数，TLS 初始化后返回全局 singleton `0x1419307C8`。旧 wrapper/aux 必需参数的解释不成立 | `pool_get`；SDK 传冗余参数不等于已证明实机故障 |
| UTF-8 String 构造／释放 | 有效参数是 `(out String*, NUL-terminated UTF8 bytes)`；text-16 为 int32 refcount（初始化0），text-8 为 uint64 capacity；释放减至 -1 释放 header | `utf8_string_ctor`、`string_release`；旧 memory-layout skill 把 header 字段次序写反。生命周期仍未 live 验证 |
| Automation 直接字段 getter | 官方 getType 将 +0x40/+0x48 的 ID 转成字符串；SDK 的 +0x10 String 解释没有该证据。官方点集合来自 +0x50/+0x58 和 +0x60/+0x68 的树，SDK 的 +0x18/+0x20 连续 vector 解释不符合此路径 | [storage 证据](../captures/revalidation-20261018/curve-storage-static-v1/index.json)的 `copy_all_points_core`；临时16字节记录的值为 float，不是 SDK 假定的 double。未实机调用这些直接 SDK getter |

GUI 派发另有独立复现：[observation](../captures/revalidation-20261018/dispatch-completion-v2/observation.json)、[提取／编译元数据](../captures/revalidation-20261018/dispatch-completion-v2/metadata.json)。真实 dispatcher 源码在独立进程的 message-only window 中运行，1000ms 返回 true 时 callback 尚未完成；`done` 是执行前的 claim，不能证明 completion。回调最终排空、线程退出，无 UI 输入模拟、无宿主调用，也未故意制造悬空参数崩溃。生产实现未修复。

## 注释与后续工作

本轮结论已写在 [sv_layout.h](../sdk/backend/live/sv_layout.h) 对应 VA／offset／结构旁，使用 `RV`、`PARTIAL`、`STATIC`、`LIVE-READ`、`FAILED` 区分状态。消费者的错误 typedef／调用点及 dispatcher 旁也加了对应说明。未带本轮标记的旧“verified”文字仍是遗留断言。

权威 IDA 数据库分两批追加了 44 条 repeatable function comments，保留旧注释，未修改名称／类型／机器码。[首批37条 checkpoint](../captures/revalidation-20261018/ida-abi-notes-v1/checkpoint.json) 和[曲线7条 checkpoint](../captures/revalidation-20261018/ida-curve-notes-v1/checkpoint.json) 记录旧值、新值、回读、保存路径和各批保存后哈希；两次 `save_database` 成功，目标 `.i64` 存在且非空。当前连接回读一致，未通过关闭并重新打开数据库验证持久性。

下一步继续直接 SDK 曲线读取、result／handle所有权、属性、FX、非零 pitchOffset／mute／solo、非初始时间标记及官方临时状态语义。原非空点集编码缺口已在本批解决。曲线 copy helper `0x140BE55B0` 在入口保存R8B，overlay分支使用该flag；不能因官方调用方未显式设置R8就猜为两参函数。SDK修正应先核验完整签名／清理路径，或通过已验证官方thunk读取，不能继续直接读旧vector字段。

样本缺少的边界再用字节一致的测试副本或小型补充 fixture 验证。新增、删除、修改须先处理所用路径的签名和 observer 等前提；不能用当前错误原型试探实机。安装／激活声库仍需独立宿主来源。

复现正常读取（宿主需已加载同一样本；只接受新输出目录）：

```powershell
python -X utf8 tools/revalidate_sample_reads.py --out captures/revalidation-NEW-sample --content
```

捕获早期第二轮数据之后给客户端补了失败状态的非零退出码，并区分 RPC 错误类供曲线审计使用；后续还加入副本路径／部署哈希校验和嵌套点集数值容差。每份报告中的 `tool_sha256` 对应其采集版本，不冒充当前文件哈希。本轮没有提交 Git；早期批次未部署或修复，最新批次已完成上述修正、部署和重启。

[收尾检查](../captures/revalidation-20261018/abi-read-final-checks-v1.json)确认：42 份归档原文完整、240 个 layout 宏值不变、源工程和静态输入哈希不变、工具语法与文档链接有效、两组 RPC 日志／比较数／partial 状态一致，最新 IDB 磁盘哈希符合保存 checkpoint。公共/core RE-free guard 通过。产品源码只补注释，未因此重复构建或部署。

最终 verification-v1.json 已通过14,561项检查，包含完整内容raw重放；其后仅补探针说明及本行，最终源码快照见verification-v2。
# session-foundation-v1：基础生命周期与源码错误分支（2026-10-18）

本批证据位于 captures/revalidation-20261018/session-foundation-v1/。static-v1、dependencies-static-v1、completion-static-v1 确认 ctor 返回 self、base ctor 初始化 observer=NULL、observer 借用、source slot9 两参数及五个 observer 回调槽。官方 finish 安排异步环境销毁，不是全局 UI 重绘证明。dependencies-static-v1/observerSetter.json 的文件标签错误：140BCE860 是对象包装入口，不能作为 observer setter 调用。

baseline-v1 证明构造后真实 env+8 为 NULL，document() 的树 fallback 曾掩盖未接线。代码已改为检查真实槽位，并同步派发 session 操作、借用完整 UTF-8 源码、通过 observer 返回错误。sdk-live-v1/v2 是工具初始化失败；v3 的 runtime 错误栈顶断言失败。v4 补采证明 dead coroutine：相对height0→-1、status0→2、CallInfo离开基础帧，非栈搬迁。全部失败及恢复证据保留，见 failures-v1.md。

依据官方 runner1 BD3341..BD335F 的报错销毁路径，新增 source 返回后的 SDK discard；不调用 finish，不伪造通知/撤销，不回滚错误前模型修改。下次 eval 重建；释放失败则后续 begin/eval 不得重用。生产切片隔离测试0失败、7/7环境释放、11源码调用。SDK build-v3/adapter build-v2和完整离线回归通过；deployment-v2只替换ownership旧PID71416，新PID21844/GUI35004/DLL ad7ad1ccf5a3379f1290dbbc6c0b28bbc4477cc48362acbe3ad1029bb17cffe5。

sdk-live-v5：9RPC/260检查/26真实C通过，覆盖cold与worker生命周期、nested begin、真实文档槽接线、成功source、compile/runtime/invocation错误后的销毁和恢复、>17KB源码尾部、独立文件轨道/时长读取、SV:finish和三种非法源码拒绝。失败env仅在source.leave之后release，无fake finish；连续成功保留Lua全局，错误后重建清除旧全局。源/副本字节未变、恢复副本与10s存活通过。content-live-v1另4907RPC/3770独立文件比较通过。

verification-live-v2独立复算291项；完整verification-v1重放raw内容/线程/源码/回调/错误清理、PE导出、public代码/271宏（仅observer槽数2→5）、实际build输入和当前部署等13880项通过。初次verification-live-v1为复算器引用不存在的导出快照失败，工具/failure.md保留；修正为比较实际新旧DLL导出，不改产品。最终verification-v2补旧基线/完整C序列/IDA记录复算，共13895项全通过。最终文档及源码记录于final-checks-v1.json/final-sources-v1。

对应layout和消费点已注释。IDA15处静态注释、其中4处另补实机结论，MCP保存后15/15回读；ida-checkpoint-v1记录IDB SHA25696f197a37658b6ff90f464de5eed90eaab486ac759eeb6078eb81be55e686f78。skill的错误ABI示例仍属待修订遗留，不能执行。RPC session.eval继续禁用；C入口通过不能证明旧JSON源码解码正确，历史禁用响应文本保留。

本批不证明异步/挂起脚本、模型修改/通知/dirty/完整observer或undo语义。finish计数不是UI刷新证据。selection/FX公共schema/真实声库/临时状态/8导出/完整CRUD等仍未完成，完整goal active。

复现需先实时核对SESSION_STATE.md中的ownership/进程/部署/加载副本，输出目录必须是新路径。实机probe会重建SDK环境并通过内部方法恢复指定副本，只能用于本任务拥有的测试宿主：

```powershell
python -X utf8 tools/probe_session_lifecycle.py --pid 21844 --owned-report captures/revalidation-20261018/session-foundation-v1/deployment-v2/report.json --fixed --out captures/revalidation-NEW-session
python -X utf8 tools/verify_session_abi_evidence.py --live --checkpoint --content captures/revalidation-20261018/session-foundation-v1/content-live-v1 --out captures/revalidation-NEW-session-replay
```

## notification-chain-v1：模型通知与公开C历史操作

适用2.2.1 build131585。static-v1/dispatch-static-v1/listeners-static-v1提取13函数和实际listener表，均匹配固定输入；既有session/note-time静态证据按适用范围复用。新查明BD0CD0为翻译缓存初始化，B85310为getTranslations查询；均不作为engine/document接线调用。BEAB20的void(source*) helper仅静态核验，onset BODY内联相同24B descriptor14159CC90/post模式；不能将内联观察算作helper入口通过。

D9B120接source object、owned descriptor、async byte，建立双int32 vector路径，未root则删除descriptor；D99CE0的async0复制owned path给三组listener的slot1，随后销毁operation/path。当前sample GUI中三组共4个callback为A80B10/AC39D0/BD6070/DAB1F0。Document listener根据path root ID过滤其它root，脚本listener只有匹配已注册脚本时才排队；进入callback不等于执行所有Lua用户回调。async1只入队，后续async0才同步分发。

readonly-v1 6RPC/23检查观察finish无同步post/dispatch后代；mutation-v1 23RPC/70检查用已验证official Note.setOnset +16，修改在finish之前已触发4listener进入/返回，undo/redo/undo读数正确。原mutation-v1 status沿用readonly标签，必须结合mutation=true/phases判断；原报告不重写。

公开sv_project_new_undo_record/undo/redo原来在caller读模型/调用宿主、无Project RTTI，newUndo缺slot仍OK。修正完整GUI派发、Project类型调整、manager最小span及typed函数声明集中layout；NULL new=-2、wrong receiver=-3、缺manager/slot/dispatch=-5，undo/redo拒绝/空历史false，保留native bool。newUndo只标记下一动作新事务/清label，不记录动作或flush；成功undo只结束已active SDK session，无代替模型通知。新增history生产切片隔离测试0失败/2native boundaries/4steps；保护页、adjusted receiver、native false、dispatch/slot等边界覆盖。旧3个setter测试fixture补足manager storage，保留typed/span检查。

完整SDK build-v1/adapter build-v1通过；deployment-v1只替换ownership旧PID21844，新PID46284/GUI40392/DLL7c17db237935ec02c440c80e871f3fbf6546f8c38324594402edbbc5031fb4de。history-worker-v1为8C/115检查，v2扩展为**10history C/140检查/19RPC**，所有native/RTTI在GUI，manager receiver一致，cursor-1/+1/-1与独立file onset往返。空历史native false无finish，active成功一次finish，inactive无finish。源/副本未变、内部恢复和10s存活通过；content-live-v1另4907RPC/3770文件比较通过。

独立verification-live-v1保留645项/10失败，原因是异步/其它root误断言；完整verification-v1纠正后重放14253项全过，涵盖所有同步调用栈而非指针地址猜生命周期。首次测试宏同名编译失败和第二次固定基址遗漏12断言失败也保留，见failures-v1.md。最终verification-v2补consumer注释等价，共14254项通过；final-guards-v1与最终final-checks-v1.json/final-sources-v1保存收尾结果和源码/文档。仅文档/旁注不重复构建部署。271旧宏保留，只增加manager最小span0x8A；public代码/PE exports保持。

layout和消费点旁注、15个IDA函数注释已更新；MCP保存后15/15回读，IDB SHA256944a4b5553bd6e2782be226b46551d0f4e4b0cb013d8ef044114fb711343acf4。本批不证明任意动作、dirty标记、合成/异步绘制完成或对象删除后的安全。

仍待处理：直接数值Note C setter的GUI/类型/事务路由（源码已标FAILED，不执行试探）、selection错误ABI、FX公共schema/临时读取状态/真实声库/所有权/8导出/完整CRUD。完整goal active。

```powershell
python -X utf8 tools/probe_notification_chain.py --pid 46284 --owned-report captures/revalidation-20261018/notification-chain-v1/deployment-v1/report.json --history-worker --out captures/revalidation-NEW-notifications
python -X utf8 tools/verify_notification_chain.py --live --checkpoint --content captures/revalidation-20261018/notification-chain-v1/content-live-v1 --out captures/revalidation-NEW-notifications-replay
```

只在重新核对ownership、部署、加载副本的本任务测试宿主复现，输出必须是新目录。


## 2026-10-19 Project history／GUI 派发当前适用性

`captures/revalidation-20261019/history-current/reuse-complete/report.json`独立复算notification-chain-v1原始RPC/文件onset、实际worker C记录与native事件。当前五个history消费者及可达session finish/observer、完整签名/私有状态和used ABI与原compiled sources保持；保留原newRecord不产生动作/通知、空历史false、active-only finish和三次cursor方向/模型恢复。归档DLL按原deployment SHA验证，未拿当前DLL代替历史构建。原四同步监听记录只证明该build/Note action，不升级为所有当前setter/async/paint。

生产派发完整section、completion/cancellation测试、生产切片提取及编译/执行方式与factory-arity-v1/build-v2保持，冻结源和原构建日志SHA均核；复用其中修复后回归。dispatch-completion-v2仅捕获早期提前返回bug，退出0不算fixed验收。另对当前automation-clear/live保留的实际C output/request/输入SHA、GUI前后与worker线程、terminal卸载及restored/pending标记复算；业务history与完整模型恢复沿用该域独立验收，不为派发重复修改样例。公开注释明确true只表示cb返回，借用param保留到return，30s只取消未开始回调，已运行必须等待。

`ida-bytes.json`三条完整new-boundary/undo/redo函数原字节及IDA bounds一致；三处旁注追加保留原文并保存读回，`ida-checkpoint.json`留磁盘hash。无本批新宿主调用/产品DLL变化；不证明任意host busy、stale Project、模型回滚、音频或像素完成。


## 2026-10-19 目录发布链与只读会话凭据存在性

`inventory-source/catalogue-publication-static`及`catalogue-publication-ida-bounds.json`保存AECA40、7318B0、731C80、AF6900、7317E0、AF3FA0、7310F0、735FD0的完整原函数/IDA边界。目录请求分页page/page_size100，AF3FA0以registry+30 String构造Authorization Bearer；解析结果最终经7317E0 deep-copy至registry+B8并通知C8 listener，不是physical installed扫描。完成target为job+68，调用slot2后释放；NULL跳错误分支。AECA40克隆/消费输入completion；异步/异常/取消生命周期未核验，禁止凭函数名或清零callback调用。静态表141592FA8为保存的五槽prefix，不凭它宣称完整调用ABI已通过。

`session-presence-live`在exact owned PID78672/FILETIME134369063356404978上运行严格冻结helper：两次GUI85336只读snapshot得到hasSessionCredential=false、phase0/raw00000000、gatefalse/raw00；只读取String首字节以生成boolean，不输出credential字节/地址。前后模型/session snapshot相同、inactive、run0/unload1、源/副本不变；未扫描manager/文件、未调用网络/refresh/init或授权cache。actual-helper回归覆盖nonempty/empty/坏指针及不序列化private fixture，独立catalogue-publication-replay-final按原请求/原字节/loaded完整范围/原输出复算通过。postflight确认同owner/DLL、commits52、无probe、10s存活。产品DLL未改。

此观测不能唯一解释旧空registry，也不证明account/license无效或匿名请求失败；下一条可区分路径是先核正常目录加载completion的复制/释放/完成，再判定是否能正常请求非空参考。真实installed/activated与F0 DOUBLE/VOID仍未验收。四条IDA追加保存读回及磁盘hash在catalogue-publication-ida-checkpoint.json。memory-layout skill已删除与既有原字节证据冲突的inventory/TimeAxis/String/unwrap断言及本任务禁用的Frida工作流，未更名/迁移或新增skill。


## 2026-10-19 正常目录请求 inline completion 验收

`inventory-source/catalogue-callback-static`保存13完整函数/三个table prefix，IDA bounds与原字节一致。权威IDB原缺72F680，按原PE exception directory runtime-function 72F680..72FF9D恢复分析定义；没有字节patch。710CB0 inline move通过local callable再交destination并销毁moved-from；请求线程run将response callable和String置96B message经F50920入宿主队列，732710执行response再删除744B request thread；7317E0最终完成/释放112B catalogue job。公开布局与shared core未混入host callable；私有layout集中VA、计数字段、storage与typed input。RTTI slot3不调用，不宣称通用MSVC std::function支持。

`catalogue-live-v2`用严格catalogue-helpers-v2发起一次正常AECA40请求，native/consumer完整loaded bytes匹配：GUI85336 copy1/move2/destroy4、sourceConsumed、invoke1、refs0、后续GUI barrier，driver run0/unload1；published records0，basic project/session snapshot保持/inactive。ctx由worker持有至最后destroy与GUI barrier，超时不能释放代码/重发。最初helper内的completion-test验证原target覆盖销毁后clone/move仍持有借用ctx、invoke不等于可释放、final destroy才signal；当前owner header及layout保持，独立重放复用该隔离证据。builder --catalogue现自动运行测试，auto-test新构建通过但没有重跑host请求。非任意heap/取消/shutdown或HTTP成功证明。

首次catalogue-live在diagnostic action gate拒绝，terminal20/unload1，无native snapshot或host调用；old report pending=true是控制器错误，原件保留，catalogue-request-replay-final按冻结入口和真实终态明确关闭。source whitelist及终态标记已修正。独立最终重放检查当前编译消费者、原始loaded范围/文件/终态、callback balance和旧拒绝归属；postflight同owner/DLL/FILETIME、commits52、无probe/10s存活。五条IDA追加注释保存读回及hash在catalogue-callback-ida-checkpoint.json。正常目录完成仍0，没有提供真实installed/activated或F0参考；不猜HTTP/account原因，不重做同一空表/请求。转向编辑器选择等剩余公开接口，完整goal未完成。
