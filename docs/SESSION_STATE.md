# Session state — host layout consolidation

> **恢复入口：[PROGRESS.md](PROGRESS.md)。** 2026-10-19：ABI 实机工作保持暂停。Git 清理已提交；最后一次克隆 CRUD 首例失败且未完整恢复验收。下一次实机操作前先重核 ownership／工程／session，只读比较原工程与 history；先完成 P0 总账。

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

## Objective and constraints

Complete layout-consolidation Tasks8–10 as a behavior-preserving refactor. Keep
handwritten live SDK/adapter host VAs, offsets, ABI sizes and slots in
`sdk/backend/live/sv_layout.h`; retain the generated thunk catalogue exception.
Preserve the public C ABI, RPC/diagnostic contracts and MinGW C/C++20 split.
No automatic commits. No Frida, debugger attach, recovery-file edits or blind
baseline replays. Do not report unexecuted checks as passed.
The user explicitly prohibits mouse/keyboard takeover: no SendInput, simulated
clicks/keystrokes, foreground-window manipulation or UI automation fallback.
Project loading must use a verified native method on the GUI thread.

## Layout consolidation checkpoint — 2026-10-18

Tasks8–10 completed in the working tree; no commit was created. Earlier AGENTS.md
hierarchy edits are preserved. Build applicability remains Studio 2 Pro 2.2.1,
build 131585, fixed image base.

- `sv_layout.h` now owns handwritten host addresses, fields, vtable slots,
  allocation/readability sizes, synthetic thunk layouts, IAT slots and diagnostic
  address windows. Wrapper offsets/strides derive from `offsetof`/`sizeof`.
  Existing handwritten consumers, including adapter VEH/readiness checks, use
  it. Win32 DROPFILES uses the platform type instead of copied numeric offsets.
- Diagnostic JSON keys and evidence comments remain snapshots. Generated
  `sv_thunk_tables.c` and its three capture inputs are unchanged. Public/core
  interfaces and export definitions are unchanged. Legacy field interpretations,
  heuristic ranges, singer-count fallback and unsupported behavior were not
  fixed or newly validated by naming their constants.
- Behavior-preservation check: all nine live/adapter translation units produce
  byte-identical optimized assembly against `f16bedf774fb736ca0fae140d8d52509b8f8de0e`.
  Evidence: `captures/layout-final-equivalence/result.json` and paired `.s` files.
  Reproducer: `.agent-tools/compare_layout_assembly.py --baseline <commit> --out
  <new-directory>` with `python -X utf8`. This is not a claim that PE file hashes
  remain stable across builds.
- SDK build, adapter build, final native regressions and public/core RE-free gate
  (including its two self-tests) passed. Added static assertions pin host struct
  sizes/offsets and the SDK automation-point stride; C11/C++20 header checks and
  extracted VEH compilation include the central layout header. Logs:
  `captures/layout-sdk-build.log`, `layout-adapter-build.log`, `layout-native-final.log`.
- Fresh deployed test host PID82632 used local/installed DLL SHA256
  `7c712bac31cd863ab7769f9eaa9a31ee2d5f610bd5b87e2dd7a2f588eab504b8`.
  Scalar 98 and bridge 36 requests passed on the empty single-track fixture;
  conformance 340, voices 53, names 39 and offsets 61 passed on the byte-exact
  sample copy loaded through `ui.open_project`. Each dedicated runner observed
  ten-second survival; all seven recorded VEH deltas (including the rejected
  sample-bridge attempt below) are empty. Reports: `captures/*live-82632-*.json`.
  Names/offsets assert restoration but do not set the report's cleanup boolean.
- Expected legacy failure: `verify_parity.py` gates 1–5 and 7 passed (88 required
  exports, 147 total); gate 6 failed. Its singer-URI `sv_set_voice` request returned
  `-32602`, `Invalid voice parameters or unknown singer`. HEAD already explicitly
  rejects identity changes in `sv_group_ref_set_voice_fields`; the aggregate and
  rejection path are unchanged. See `captures/layout-parity.log` and
  `captures/layout-parity-rejection.json`. Do not change production semantics to
  satisfy this obsolete caller; the dedicated bind/voice suite passed.
- Additional fixture mismatch, not a runtime regression: running the standalone
  bridge suite on the sample stopped before creation/mutation after 14 requests:
  `An empty fixture can only be added to the single main group`. The inventory
  shows track 0 refs `[0, 23, 23, 7]`; this suite always chooses the first main
  group. Its empty-fixture run above passed. Record the prerequisite in SDK
  guidance rather than patching the sample or broadening this refactor.
- The aggregate's note edits were discarded by reloading the unchanged test
  copy. Before/restored note responses compare byte-for-byte (`layout-notes-*.json`).
  Original sample SHA256 stayed
  `577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`;
  source/copy equality and local/deployed hashes passed again after teardown.
  `captures/layout-deployed-sha256.txt` records the hashes. Finished the remaining
  session, stopped only the disposable PID82632 and removed the test copy, DLL
  rename backup and intermediate comparison files. The tested DLL remains deployed.
- Not run: Frida/raw-bit NaN probe, debugger attachment, destructive fault injection
  or mouse/keyboard automation. No formatter is configured. Unknown voicebank
  enumeration ABI, vocalModeParams modeling and external fatal-unwind closure
  remain outside this layout-only task.

## Earlier scalar transaction checkpoint

- Previous milestones: string ownership `e06d34e`, validated non-attach startup
  VEH stack capture `1324108`, native UTF-8 name transactions `f97ba94`, reference
  offset transactions and mixed C/C++ ABI `ffaa645`.
- Tasks26/27 were committed as `63ac02c`. Mixer mute/solo/gain/pan, bounced, and note
  lyrics/phonemes to the same GUI-thread thunk transaction owner. Mixer is embedded
  at track+0x50; note strings are +0x48/+0x50. Old raw writes targeted other state.
- Official `Track.setBounced` notifies observers but creates no undo action. SDK
  preserves that behavior; it must not be described as undoable. Other scalar
  setters passed change/undo/redo/undo with official readback and session commits.
- Unverified legacy DSP offsets were removed. Live structured FX get/set explicitly
  return `SV_ERR_UNSUPPORTED`; the mock simulation is not evidence of host support.
- Pointer guards now use VirtualQuery for complete readable spans and require
  object vtables in the host image. No cache. This does not prove type, ownership
  or protection against concurrent deletion. Known thunk tags are classified by
  value without dereferencing their addresses.
- SDK/mock/native/guard tests and adapter build pass. PID6184 passed98 scalar,
  39 name,61 offset and36 bridge requests. Values restored, note fixtures removed,
  ten-second survival per suite; all VEH deltas empty. Evidence prefixes under
  `captures/`: `sdk-scalars-live-6184`, `sdk-names-live-6184`,
  `sdk-offsets-live-6184`, `bridge-live-6184`. Static: `scalar-setter-abi.json`.
- Post-review PID77336 repeated98 scalar and36 bridge calls with the same checks.
  Deployed/local SHA256:
  `d418c7181e1dd61a9da1a8d61621063bb7fe6e59ddc31f8d5c22aa012aaed4f4`.
  Subsequent source edits must be rebuilt/redeployed before claiming live coverage.

## Post-report addendum

- Post-report addendum 3 (official UI voice-switch trace, user-driven Frida
  capture `captures/voice-tx-final.json`, PID38852, tool `tools/voice_tx_probe.py`):
  the official UI per-track voice switch calls THE SAME host setter we bind -
  host_ref_set_database_desc 0x140C0F490 - proving sv_bind_singer parity at the
  host-function level. Observed pair pattern per user op: Project_newUndoRecord
  + set(new desc, mode!=0); Ctrl+Z replays set(old desc, mode=0). mode (r8) is NOT
  a plain bool in official calls (singleton-pointer-like values, e.g. 0x141895801
  truncated to 1099618049); SDK's mode=1 registers undo correctly. Descriptor slot
  strings decode directly as C strings; empty slots share static 0x1418ad780.
  UI also bulk-repushes every group's language/phoneset override on panel commit
  (name slot empty) - UI-layer persistence, SDK does not need to replicate it.
  After the user's ops + Ctrl+Z, all 11 tracks read back original .svp voices.
  JUCE strings here: slot value points at UTF-8 text; Frida readUtf8String throws
  on embedded NUL - scan bytes to the terminator (see probe readStr).
- Post-report addendum 6 (final voice-params closure, PID30688, DLL be7389ce):
  consonantStrength added end-to-end (sv_voice_info_t field, SV_VOICE_F_CONSONANT
  0x80 / ALL 0xFF, ref+0x10C read normalized NaN->0, masked write, RPC key
  + response field, verify_parity export list). Voices suite 53 calls pass
  (incl. consonant round-trip+undo), conformance 340 pass, NaN fidelity
  re-proven, source hash unchanged. tools/AGENTS.md indexes the two new
  probes; skills sv2-native-api-parity (voice bracket/partial-write/identity
  separation) and sv2-re-dynamic-probing (Frida traps) updated.
  REMAINING (explicitly deferred, needs a contract decision): vocalModeParams
  (per-mode {pitch,timbre,pronunciation} map) is NOT modeled in sv_voice_info_t;
  get hardcodes vocalMode="Default". Official layout known (.svp
  mainRef.voice.vocalModeParams); adding it is a struct/contract design choice,
  not a defect.
- Post-report addendum 5 (masked writes, PID60936): user challenged "did
  everything really match?" - honest gaps closed: (1) official setVoice applies
  only params PRESENT in the request; our first fix wrote all seven fields and
  turned NaN defaults into explicit 0.0/0.7/1 (proven by raw-bit probe
  tools/voice_bits_probe.py: loudness slot 0x7fc00000 -> 0x0 on a tension-only
  set). Added sv_group_ref_set_voice_fields/sv_track_set_voice_fields with a
  public SV_VOICE_F_* mask; RPC sv_set_voice builds the mask from provided
  keys (now incl. toneShift/singers/spacing) and rejects field-less requests;
  C ABI set_voice keeps full-write semantics. After the fix the probe shows
  loudness stays 0x7fc00000. (2) suite extended to 49 calls: redo parity,
  chained LIFO undos, singers/spacing round-trip, per-track independence,
  no-field/-32602 rejection - all pass; conformance 340 pass; hash unchanged.
- Post-report addendum 4 (sv_set_voice acoustic done properly, PID78696):
  true acoustic layout extracted from the official setVoice thunk 0x140bab510:
  loudness ref+0xF0, tension +0xF4, breathiness +0xF8, gender +0xFC, toneShift
  +0x100, consonantStrength +0x10C, singers int +0x170, spacing float +0x18C
  (NaN = host default; our old +0x104/+0x108 singers/spacing reads were wrong).
  Official UI voice-panel undo bracket identified and bound: prepare
  0x140C10350(track, 0) -> write -> commit 0x140C0F780(track, 0, -1, 1) on the
  track's inline mainRef (track+0x3F0); prepare snapshots a 536-byte undo entry
  onto ref+0x210. host_set_voice_params in the C++ slice (RAII session +
  newUndoRecord + bracket + markDirty) replaces the SV_ERR_UNSUPPORTED gate;
  RPC -32001 branch removed. Live proof: tension set/readback/undo/restore +
  invalid 2.5 rejection all pass (suite now 29 calls), conformance 340 pass,
  VEH zero, source hash unchanged.
- Crash lesson (2026-10-17, host PID38852 lost): a Frida HARDWARE watchpoint
  test armed on the tension slot had a swallow-all exception handler (returned
  true for ANY exception); an unrelated system exception during a UI voicebank
  change was swallowed and the process died. On crash the host wrote its
  in-memory state back to the source .svp (recovered byte-exact from git;
  crash copy archived as captures/svp-crash-autosave-74156-predecessor.svp).
  Rule recorded: exception handlers must only handle their own breakpoint+address
  and pass everything else through; the tool was deleted. Frida software hooks
  (Interceptor) remain the safe instrument; HW watchpoints need typed filters.
- Post-report addendum 2 (interface audit): the ref+0xC0 acoustic writes had NO
  undo action (verified live: tension survived sv_undo), so sv_set_voice now
  returns SV_ERR_UNSUPPORTED / RPC -32001 until the official setVoice
  parameter-object ABI is bound; identity binding stays sv_bind_singer.
  Also observed: the FIRST main-thread dispatch right after ui.open_project can
  fail while later ones succeed (same warm-up family as the fresh-host case);
  sv_get_voice now backfills vdbUri from the same-request descriptor read so the
  response stays consistent. Adapter-dispatch re-latch after project open is a
  known gap, recorded here, not silently buried.
  Full audit re-run on PID38852 (DLL 4f2b0860...): conformance 340 passed,
  voices 23 passed, gated set_voice verified, source hash unchanged.
- C++/C boundary sharpened and enforced by migration: host mutation transaction
  brackets now have a single owner. `host_bind_database` in sv_scalar_setters.cpp
  (RAII SessionFinish, strings built only after all fallible steps) replaced the
  hand-written C bracket in sv_live.c; sv_live.c keeps validation + dispatch.
  Rule recorded in sdk/AGENTS.md: RAII-worthy cleanup invariants -> C++ slice;
  contracts/FFI/reads -> C. Runtime-verified PID72096 (DLL b0447e2f...): voices
  suite passed (23 requests, cleanup verified, empty VEH delta, source hash
  unchanged): `captures/sdk-voices-live-72096-*.json`.

## Remaining work

- Task28: migration completed to `sdk/include`, `sdk/core`, `sdk/backend/live` and
  `sdk/backend/mock`; no compatibility copy in `sdk/src`. Build/native regressions
  and the tested public/core RE-free gate pass. PID45868 passes scalar and bridge
  integration (98+36 requests, cleanup, ten-second survival, empty VEH deltas).
  Deployed SHA256:
  `b8b7cdad82b8d945b5b9e05133581e8f18d06b3c435ac0cab71974d4de7b6f1e`.
  All86 required exports /140 total and13 system imports verified.
- Tasks29/30: shared bridge JSON and mock HTTP server implemented. SDK batch build,
  native text/reset regressions and six socket tests (including shared conformance)
  passed: `captures/mock-shared-sdk-final.log`. Adapter build passed.
- Current live PID34596, deployed/local SHA256
  `9d6a138bc4d95d378c92164a79261998c9a975fb76c924a66a0587a53dcba7a9`.
  Two early conformance attempts stopped before mutations: first incorrectly
  required equal handles for separately created host wrappers (test corrected to
  compare data); second found the empty project because command-line loading
  did not work.
- Final live conformance PASSED on PID34596 with the 11-track sample loaded:
  340 requests, invalid-input rejection, official readback, value restoration,
  handle free, ten-second survival, empty VEH delta; report
  `captures/conformance-live-34596-20261017T164113882047Z.json`.
  The suite asserts only its supported subset, never mock/live undo or FX
  equivalence. Source `.svp` hash re-verified unchanged.
- `ui.drop_file` returned ok without loading. A subsequent UI-input script loaded
  the 11-track sample, but the user has now explicitly prohibited that approach.
  Do not invoke `tools/ui_open_project.py` or any input simulation again.
  Source hash verified unchanged using `captures/sample-source-sha256.txt`.
- Native loader investigation: IDA `host_open_project_path` at 0x140A84EB0 takes
  the document (verified +0x2718 anchor object) plus a consumed native path
  String; `host_parse_and_install_project` 0x140A84CE0 -> parser 0x140C35950
  -> 0x140A848F0 -> `host_install_project` 0x140A856F0, which installs the new
  project into the SAME document object (env+8/doc anchor stays valid).
  Unsaved-changes prompt predicate documented as `host_views_clean` 0x140A8B9B0
  plus the doc+10096 track check (title-star semantics, 0x140DA96A0).
- Task7 RESOLVED: `sv_open_project` (sv_sdk.h) calls 0x140A84EB0(document,
  owned UTF-8 String built by 0x1408059A0) on the GUI thread, ending any
  implicit session first (sv_get_current_project leaves one open). RPC
  `ui.open_project` {path} loads, resets bridge handles and returns
  trackCount+fileName; bad paths fail -3 without touching the host. It
  intentionally skips the unsaved-changes prompt and must only target disposable
  host state. Mock returns SV_ERR_UNSUPPORTED (no disk I/O).
  Runtime-verified PID79436 (DLL ab425264...): fresh host -> ui.open_project ->
  11-track sample loaded, then the full shared conformance suite passed (340
  requests, cleanup verified, empty VEH delta, source .svp hash unchanged):
  `captures/conformance-live-79436-20261017T165210232515Z.json`.
- Task25 COMPLETE (commit 7b90eac): sv_group_ref/track_get/set_database via
  0x140C13070/0x140C0F490; PID45180 run matched all 11 track descriptors to the
  .svp fields, bind/undo/redo/restore + commits passed, VEH delta empty.
  Machine-wide installed enumeration stays open (see FINAL_REPORT).
- Task32 CLOSED (ledger 18.23): historical exit + verified fix stand; fatal unwind
  unobtainable under standing constraints; external closure actions recorded.
  No further blind replay.
- Task31 COMPLETE: docs/FINAL_REPORT.md is the single closing report; AGENTS
  structure section reconciled; disposable intermediates removed, retained
  evidence archived under captures/.
