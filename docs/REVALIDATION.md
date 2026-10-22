# 当前验证台账

> **当前状态入口：[PROGRESS.md](PROGRESS.md)。** 已整理功能进度、克隆 CRUD 失败现场、仓库清理结果和按优先级排列的待办。历史“当前／下一步”以该入口与SESSION_STATE接续。

**2026-10-21：275个非UI方法逐项正常请求、无宿主重启。** `native-275-sweep/live-v1`在原PID56664／FILETIME134370513462293157执行1248RPC／496个bridge.call，精确275个目录名每项至少一条成功result，所有HTTP和RPC帧成功、847检查／六阶段完成、owner及cursor清零，无pending。写入隔离于clone和临时Project／Retake成员，Playback最终stopped／head0。`finalize-v1`实际C undo/redo/undo的cursor2→1→2→1、redo四域回到初态；同PID原生重开测试副本后，native-after与native-before的tracks／TimeAxis／current／history完全一致，history0/0 clean，Cend即时清环境，最终inactive10／无probe／10s存活和源／副本／DLL保持。本轮未构建／部署产品、未重启、无UI输入／剪贴板／调用者Lua或声库可用性重验。范围为正常请求和代表性读回；全边界／undo／通知／并发生命周期不扩称全验。独立replay-v1从raw全量复算15,786项通过／restored=true，未新增宿主调用。

**2026-10-21：非UI宿主API原生桥接及owned结果分页。** `native-bridge-coverage`保留完整build-v1、静态六函数6403B及loaded逐字节、369→275非UI目录审计、nonui-live-v2的70RPC和paging-live-v2的74RPC。宽整数／TimeAxis、208对Curve文件f32全值、dict／scalar／独立模型owner、参数拒绝与session到期通过；两个computed仅观察官方允许的空ARRAY，不宣称非空声学内容。native-before／after四字段tracks／TimeAxis／current／history完全相同，C end即时清环境，最终inactive7／无probe／10秒存活、源与副本SHA保持。首轮computed测试误把Note数当计算结果数，原失败和静态空数组分支保留在nonui-live-v1／computed-contract-v1；改测试后同PID继续，未改产品或重验声库。外部Lua函数体／callback.invoke／coroutine已按用户要求撤回，不保留为待办；275路由可达不冒充275方法业务实测。当前owner见SESSION_STATE。

**2026-10-19：Automation两代克隆与真实临时态独立核验。** 前一HEADae4f9c4。automation-clone-v1经IDA fresh registration/table/closure/BODY及copy/ownership静态77检查、56唯一loaded gates，确认arity0的owned Automation OBJECT合同，不是raw pointer clone。普通样例7条非空曲线84点加1条空主组曲线，独立2530检查：16operation/32个两代clone、336实际C clone点、704源/clone标量匹配file/精度oracle，provider0、typed raw/树头/root独立，逆序native cleanup返回0且SDK slot清零，sourceBefore/After相同。真实partial2/all4选择、两次原值相对shift、commit/undo/redo/undo的16phase，原有源状态独立4099检查，clone独立19250检查：20operation/40clone、124clone点/136source点/8960标量。clone只深复制base，selected/original/working为空；6个clone为空而source working4，1206项clone标量区别于source但符合base-only oracle。2commit/4undo/2redo及两次原生样例重载恢复完整已采集model/current/history/file投影，history0/0 clean，源/副本字节不变。first-live-v2为297独立检查，首轮误比较clone地址的失败保留并以289检查确认原生读取/释放和源状态；普通32加临时40共72clone，首轮及首例重试另有8个。layout旁注，无新运行时定义/签名、无公共C clone API或重复mapping。8IDA追加旧文后保存读回，IDB SHA96b354277d7ec334734d1a3f1a399d50a1dc9188fbbc3ad69f81012b7eb65428。helper-v2冻结15依赖编译并用于全部实机，默认legacy14依赖另编译通过。product-v1/compare54检查复用13产品消费者完整汇编/native/guard，源字节/layout tokens/全部产品哈希保持；本批无产品重建部署或新跑完整产品回归。inventory17源/523定义/182VA/71指针词法命中、owner外数字地址0/字节不符0，不等于全部ABI通过。最终PID64984/FILETIME134368819959163195 inactive/commits215（起始179，失败后181、首例重试后183、普通矩阵后199；bookkeeping不是undo action数），无probe/10s存活、source/copy/adapter保持。owner factory-arity-v1/deployment-v1/report.json，最新reference本批transient-live-v1/report.json。static-v1范围重复、helper-v1 Werror、生成器过宽替换、first-live-v1控制器地址比较、transient-replay-v1错误history断言均留存，修正后独立复算，不改写失败或重跑已完成实机。mode0/1、非空suffix/metadata、任意树/大点集、clone后增删改/附着、bridge.clone、无效self/arity/OOM、逐atomic/free/完整lifetime/observer/audio未覆盖。继续剩余读取与真实CRUD，完整goal active。详见docs/AUTOMATION_CLONE_REVALIDATION.md。

**2026-10-19：move时间边界及合法音高端点独立核验。** 前一HEADab106e2。note-move-boundaries-v1重新捕获moveBFA7F0/callerBF71F0/pitchBEA770/saved-end766650/collection70EA10；static-replay-v2为25检查/64loaded gates，原始指令确认delta=max(request,-(min saved onset+Ref offset))，312B originals相对time/pitch写入且无pitch clamp；仅准入结果0..127。原样例track6/ref1零偏移12Note与track8/ref2 offset22546009892共享13Note/ref1别名，不改偏好/grid/Ref/fixture。helper-v1只读准入四native终态/21RPC/446检查、独立640；helper-v2加调用前placement1门禁，18依赖编译后用于修改。首例四终态/25RPC/603、独立1806后执行八场景完整矩阵。完整live18native终态/109RPC/2020检查、独立14328：64phase/16move/2698方法/776Note，2328official+2328实际C标量及880alias记录/2640C值匹配file/整数位移/区间oracle。35active clones隐藏20onset/12pitch/8duration差异；4origin clamp、2offset-sensitive times、4negative canonical/2visible local onset、7合法pitch0/127记录。左右floor只剩16/32blick仍保留44100000，共8canonical记录，允许残留重叠而非公共setter clamp。8commit/16undo/8redo每case一事务，邻居与所选一起恢复；8native样例重载后完整已采集model/current/history/文件投影恢复、history0/0 clean。layout旁注，无新运行时定义/签名；8IDA保留旧文追加并保存读回，IDB SHAfd63c520a70d3ffabfecd86ca6669e91a6f19cd1edf8c59347065fb256f15016。product-v1/compare54检查复用13消费者完整汇编/native/guard，源字节/layout tokens/全部产品哈希保持，本批无产品重建部署或新跑完整产品回归。PID64984/FILETIME134368819959163195 inactive/commits150→152→155→179（模型history已清）、无probe/10s存活、source/copy保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。inventory17源/523定义/182VA/71指针词法命中、owner外数字地址0/字节不符0不等于全ABI通过。static-v1复算器floor hex/指令形态错误、generator文案重复断言、过早admission-replay-v1读未终态报告三工具失败原件保留；后者未保存当时可变报告完整字节，不能声称失败输入可逐字重放，终态后离线v2通过且未重跑实机。invalid resulting pitch/disabled placement/方向反转/任意重叠拓扑重排/完整UI/逐free/observer/重绘/audio未覆盖；完整CRUD与ABI goal active，继续剩余读取及真实路径。详见docs/NOTE_MOVE_BOUNDARIES_REVALIDATION.md。

**2026-10-19：清零基线与undo快照独立核验。** 前一HEAD82119e8。note-prepare-clear-v1继续真实flag1 prepare/resize；IDA fresh prepareBFAE90/UI callerD08860/controllerBF7150，static20检查/64loaded gates确认先undo快照再清canonical duration0，之后312B originals复制。两组原样例（track6/ref1零偏移12Note，track8/ref2非对齐22546009892共享13Note及ref1别名），真实grid8/snap1，无Ref/grid/settings setter或文件补丁。只读admission四native终态/21RPC/444检查、独立640；首案例四终态/25RPC/601、独立1797后进八场景矩阵。完整live18终态/109RPC/2018检查，独立15424：64phase/2774方法/16resize/800Note，2400official+2400实际C标量，1216alias记录/3648C值匹配file/清零/整数snap oracle。10prepared canonical duration0、70originals记录0而38active typed clones/saved time仍文件正值；8onset/38duration差异符合getter读取快照。右resize由0开始，左保留清零后原始end即onset；18time区别offset0。8commit/16undo/8redo每case一事务，所选及邻居一起恢复；8native样例重载后完整已采集model/current/history/文件投影恢复、history0/0 clean。originals缓存只跟踪至重载前undo/redo/restored，未证明跨重载缓存寿命。layout旁注，无新运行时定义/签名；11IDA追加保存读回，v1一处缓存范围措辞过宽，v2仅修正本批后缀并保留原记录，最终IDB SHAda346c6d64b369530781cb348ce40cf08ab50b61d18d15b461c90b6efb032a3e。helper18冻结依赖重新编译并实机通过；product-v1/compare54检查复用13消费者完整汇编/native/guard，源字节/layout tokens/所有产品哈希保持，本批无产品重建部署或新跑完整产品回归。PID64984/FILETIME134368819959163195 inactive/commits121→123→126→150（模型history已清）、无probe/10s存活、source/copy保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。inventory-v2为17源/523定义/182VA/71指针词法命中、owner外数字地址0/字节不符0不等于全ABI通过。failure-only原生零像素resize清理分支未触发/未核验，所有正常case normalizedCleanup=false。UI caller仅静态right flag1，两left为直接core组合；公共零时值setter/完整UI新建/其它grid和settings/任意offset极值/逐free/observer/重绘/audio未覆盖。继续剩余分支与读取缺口，完整goal active。详见docs/NOTE_PREPARE_CLEAR_REVALIDATION.md。

**2026-10-19：工程时间吸附及共享组读取独立核验。** 前一HEAD914d37d。note-resize-reference-v1直接使用原样例track8/ref2非对齐offset22546009892的13Note共享组与track0/ref2 offset26107200000首音符local0的23Note组；无Ref/grid setter、源/副本补丁或新fixture。IDA fresh getTimeOffset BODY BAE990/closureB8D3B0/table14159C378，static-replay-v1为15检查/64loaded gates。先admission-live-v1四native终态/21RPC/443检查，独立794：36Note/108official+108实际C值、49alias记录/147C值、3真实Ref偏移匹配文件且resize0/history clean。live-v1八场景18native终态/109RPC/1982检查，独立17650：64phase/16resize/3113方法/912Note，2736official+2736实际C标量、1640alias记录/4920C值匹配独立file/pixel/global snap oracle。36time区别强制offset0；先加offset全局吸附再减回，非对齐minimum左右为55009892/121390108而非一个local网格单位。工程起点0允许local负值，4canonical负记录/2commit-redo可见，快照前仍原值。12onset/24duration差异、34active typed clones与pending相符，8commit/16undo/8redo单事务恢复所选及邻居；每场景native样例重载后完整已采集model/current/history和文件投影恢复、history0/0 clean。layout旁注，无新运行时定义/签名；9IDA追加保存读回，IDB SHA9118cd667737bf0ec2334a74cbd194bd658e0f96ee1922b0d64f216b0dbc582f。helper冻结18依赖构建及实机通过；product-v1为54检查确认13产品源字节/layout tokens与上一里程碑一致，复用其完整汇编/native/guards，全部产品哈希保持，本轮无产品重建部署或新跑完整回归。PID64984/FILETIME134368819959163195 inactive/commits121（初始95，准入后97；模型history已清）无probe/10s存活，source/copy保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。首轮只读审计输出父目录缺失未产生v1 JSON，目录建立后host-before-v2通过，失败说明保留。inventory17源/523定义/182VA/71指针词法命中，owner外数字地址0/字节不符0不等于全ABI通过。flag1/其它grid与settings/任意offset极值/完整GUI/逐free/observer/重绘/audio未覆盖；完整goal active，继续剩余分支与读取缺口。详见docs/NOTE_RESIZE_REFERENCE_REVALIDATION.md。

**2026-10-19：resize差异读取及undo独立核验。** 前一HEADa13a4b4。note-selection-resize-v1在已通过真实grid/snap读取上核验实际resize。edge-static-v1捕获snapshot-aware end槽3及32B time表，独立v2为17检查/64loaded gates；v1误manifest键、helper-write-v1 Werror排版失败均保留且未调用宿主，唯一修改helper为v2。首轮write-first-v1独立1555/v2加强1556检查通过后进入主矩阵；write-live-v1八场景17native终态/105RPC/1822检查，独立12195；左右adjacent-limit各3native终态/21RPC/423检查，独立各1557。十个不同场景合计80phase/20resize/3332官方方法/960Note记录，2880official+2880实际C标量匹配独立file/pixel/signed snap oracle。真实grid8/snap1、enabled overlapless、flag0/实际Ref(offset0)；左右邻居裁剪、空隙、所选最小时值、绝对起点0、邻居端点限制、单/双选分支均通过，第二delta基于originals而不累加。16onset/32duration canonical差异在commit前由snapshot隐藏，44active typed clones/8adjacent阶段与pending选择N+邻居1匹配，commit清零。10commit/20undo/10redo每场景单事务，邻居与所选一起恢复；每场景原生样例重开后完整已采集model/current/history及文件投影恢复、history0/0 clean。layout集中3新定义并旁注；13IDA注释最终v2保存读回，SHA b9b03ae724db7375ce44d53a4f0dea11fd5abc3b8166581a7de8c023e1da6f79。v1三新增注释截短失败留存，v2保留全部旧注释并分行/精简数据注释。13产品消费者旧新layout完整汇编一致，本批完整native regressions/guards通过，无产品重建部署。PID64984/FILETIME134368819959163195 inactive/commits95（初始62，含首轮session完成，模型history已清），无probe/10s存活，source/copy/全部product保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批write-right-limit-v1/report.json。inventory17源/523定义/182VA/71指针词法命中，owner外数字地址0/字节不符0不等于全ABI通过。flag1/其它grid与settings/非零Ref偏移/固定floor以下比较/完整UI/逐free/observer/重绘/audio未覆盖；私有UI clamp不等于公共C setter可静默clamp。下一项非零引用偏移等输入范围和剩余读取缺口，完整goal active。详见docs/NOTE_RESIZE_REVALIDATION.md。

**2026-10-19：resize网格读取独立核验。** 前一HEAD73d2330。note-selection-resize-v1完成真实grid/两项Editor设置/snap只读准入；resize和adjacent修改仍STATIC ONLY。static-v1为13完整函数/2原始描述符，static-replay-v2为85检查；grid-static-v1另2构造函数/14RTTI范围，grid-static-replay-v1为48检查。read-live-v1/v2正常terminal/unload但status−5，v2定位探针误要求editor+B8为base vptr14158DD58；实际派生vptr1415A23C0，真实owner构造与RTTI偏移零基类独立确认，失败证据保留且无snap/resize调用。helper-read-v4下read-live-v3四native终态/23RPC/405检查，read-replay-v1独立213检查：实际scale1.3307823129251702e-7/division8/snap1/automatic8/minimum44100000；42snap结果与独立divmod算法一致，6负输入、18左/15右minimum调整、24结果区别输入。只查原始overlaplessPlacement/Resizing描述符均AL1，singleton指针一致；无设置写入，行为含义仍待真实模型印证。正常UI edge准备flag0，另一分支flag1先清canonical duration再复制originals，不能视为通用resize准备。完整model/current/history/file投影保持，history0/0 clean，session inactive/commits62不变。layout集中16新定义及5有效签名并旁注；15IDA追加保存读回，IDB SHA3d3756dd9937b65ab7fedf759eca8fe50032ee909fb300ba7924cce6587e101a。13产品消费者旧新layout完整汇编一致，本批完整native regressions/guards通过，无产品重建部署。PID64984/FILETIME134368819959163195无残留probe/10s存活，source/copy/全部product哈希保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批read-live-v3/report.json。inventory17源/520定义/181VA/71指针词法命中，owner外数字地址0/字节不符0不等于全ABI通过。disabled/FF01/其它zoom与division/odd quantum及resize差异duration/adjacent trim/undo-redo/完整UI/逐free/重绘/audio未覆盖。下一项真实Ref/grid+flag0左右resize及恢复，完整goal active。详见docs/NOTE_RESIZE_READS_REVALIDATION.md。

**2026-10-19：Note选择snapshot读取独立核验。** 前一HEADe782884。note-selection-transient-v1静态39完整函数/11表、84检查/50immutable ranges；live-v1五native终态/33RPC/622控制器检查，replay-v2独立3088：原样例12Note组中source-defined单Note3/双Note3,11，16GUI phase/667方法调用/192Note记录，576official+576实际C值。2原生flag0 prepare/4move(+16/+1再+32/+2)/2commit/4undo/2redo，第二move相对原值不累加。6canonical onset/pitch与C/official snapshot可见值不同，commit才露新值，真实history0/0->1/1 dirty->1/0 clean->1/1->1/0；两Note一次undo一起恢复。9active typed clone/保存time记录、Note pending0/N/N/0、6official unfinishedtrue；child/track counters与adjacent指针始终0，Automation保持。独立originals数组312B stride与rawNote/clone分离，commit/undo及native样例重载后缓存count仍可1/2，不能据count推pending；pair selected实证保留上一场景1副本。helper1/2只构建未实机，v3移除cache必须空的过强guard再调用；静态v1误ADD/LEA及寄存器期望失败原件保留无错误ABI调用。replay-v1/v2均3088，v2允许合法初始inactive cache。两次native样例重开后完整model/current/history恢复，history0/0。layout集中新签名/5字段定义并旁注，39IDA追加保存读回，IDB SHA3b5f0ec943c2d616b7db45e06f07e86a0eb8ecc22f579358edcd628f1a0dbd41。13产品消费者旧新layout完整汇编一致，本批完整native regressions/guards通过，无产品构建部署。PID64984/FILETIME134368819959163195 inactive/commits62（初始56），无probe/10s存活，source/copy/全部product保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。inventory17源/504定义/173VA/66指针词法命中，owner外数字地址0/字节不符0不等于全ABI通过。flag1 resize/差异duration/负clamp/adjacent trim/完整GUI controller/逐free/observer/重绘/audio未覆盖，完整goal active。详见docs/NOTE_SELECTION_TRANSIENT_REVALIDATION.md。

**2026-10-19：选择对象和Note／point数组独立核验。** 前一HEAD236ea2a。selection-reads-v1静态35完整函数/13表、115检查/57immutable ranges；live-v2三native终态/21RPC/434控制器检查，replay-v2独立618检查：15GUI phase、89selection调用、30真实ARRAY getter，Note0/2/重复/取消/clear及point2/4→3/mixed通过。官方OBJECT raw=editor+C8/主表14159D2A8，Note wrapper/原生数组/实际C值与样例12Note文件一致，point ParamID8/空suffix键与原样例4点一致，weak Ref实际解析通过。unselectNote/clearNotes/clearAll为BOOL，表示是否提交编辑；本批false但选择实际改变。no-shift Automation stage使official unfinished=true，commit清pending并记录history1/1 dirty，实际undo1/0 clean；commit通知还清空点选择，不能假设保留。live-v1/replay-v1(618)保留为部分通过：旧points4/3标签实际2→2；helper-v3显式重选4后live-v2实际4→3。helper-v1 Werror缩进失败未调用宿主，原件保留。两轮共6native终态/42RPC、178selection调用；各自导航恢复、owner清理、session finish和native样例重开，完整model/current/history恢复，history0/0。layout相关ABI旁注及35IDA追加保存读回，IDB SHA93c9b793b0b1e8f585e8e5c47654903cee1c92acbd8661df0ecf4c6e81f9c1f7。13产品消费者+layout与236ea2a代码tokens一致，复用其汇编等价，本批完整native regressions/guards见checks-v1，无产品构建部署。PID64984/FILETIME134368819959163195 inactive/commits56（初始50），无probe/10s存活，source/copy/全部product保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v2/report.json。inventory17源/499定义/173VA/63指针词法命中，owner外数字地址0/字节不符0不等于全ABI通过。任意拒绝/Note与pitch pending/其它选择内容/缺失set分配/完整GUI controller/逐free/重绘/audio未覆盖；完整goal active。详见docs/SELECTION_READS_REVALIDATION.md。

**2026-10-19：Automation临时四树读取独立核验。** 前一HEAD00e912c。automation-transient-v1静态43检查/14完整函数/37immutable ranges，live-v1六native终态/39RPC/3584控制器检查，replay-v1独立4098检查。新native无hook诊断在GUI上对原样例4点mouthOpening做partial2/all4键、+16/+0.125及+32/+0.25两次shift；16phase四树完全匹配纯文件预期，第二次相对original不累加。1792标量IEEE值/48范围/16实际C点集及mode String owner通过。全选base0的3临时阶段getAllPoints/getPoints返回空，working4仍被标量优先读取，保留官方区别。2stage/4shift/2commit、实际4undo/2redo，history0/0->1/1 dirty->1/0 clean->1/1->1/0；两次native sample reload后完整model/current/history等于baseline、history0/0。key借用buffer/header逐字节保持，签名集中layout(stage curve*,borrowed16B header*;shift curve*,int64 RDX,float XMM2;commit curve*,returns ignored)。14IDA追加保存读回，IDB SHA 5158f9741e7965f1950508c794b4cbb05b7f63a6f639b84572e3aee7c6693233。13产品消费者旧新layout汇编一致，本批完整native regressions/guards通过，无产品部署。PID64984/FILETIME134368819959163195 inactive/commits50（初始44；session完成计数与模型history区分），无probe/10s存活，source/copy/全部product保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。非完整GUI controller/parent pending路径，碰撞/clamp/坏键/working vector/巨大值/逐free/observer/audio未测；下一项剩余消费者与读取矩阵，完整goal active。

**2026-10-19：Automation mode0／1与cosine精度核验。** 前一HEAD0e90e15。automation-modes-v1静态30检查/28immutable ranges，live-v1十二native终态/912RPC/7552控制器检查，replay-v2独立10135检查。样例只有cubic，本批新建缩小linear/cosine读取fixture，保留43原音符/30点/原ref及voice，各测4/25/1/0点曲线；362查询、1448native/724bridge scalar与纯文件SS/SD oracle逐位一致含零符号，57cosine位置区别forcedlinear。原始pi字节为3.1415926535，非math.pi；float32 ratio后double cosine/weight再float32 lerp。实际field0/1及16native mode String/8bridge mode、40handle释放通过。v1独立10129有效初版保留，v2补每个加载composition独立文件投影/clean history。两测试文件只改组成范围和mode，Notes/points/ref/voice及项目metadata源字段独立验证不变；native project-open最后恢复原字节一致副本，完整model/current/history与baseline相同。PID64984/FILETIME134368819959163195 inactive/commits44（初始41；读取session完成增加3，模型history0/0、stamp不变）无probe/10s存活，source/copy/全部product保持；owner仍factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。5条IDA追加保存读回，IDB SHA 37ee6cd85448b7f8c8f099cc8030ba4f7f63cfc9680a8330d14b389ceeeb8fe7。产品仅旁注，13消费者+layout与0e90e15 tokens一致并复用原汇编与0e90e15完整native/guards通过日志，本批无新产品编译部署。无运行时mode setter/undo、mode1 vector、working/selected差异态、巨大值/逐free/observer/audio证明，下一项临时编辑读取与剩余消费者；完整goal active。

**2026-10-19：Automation native数组与官方Lua table核验。** 前一HEADd9ebdde。automation-vectors-v1静态37检查/32immutable ranges，live-v1十native终态/191RPC/43980控制器检查，replay-v2独立64237检查。全8curve/84源点，empty/one/all/reverse/duplicates/513六批，192native vector/20648值及192官方Lua table/20648值逐位匹配纯文件oracle和留存scalar响应；96真实RTTI admission，借用INT64输入清理后字节保持，真正返回owner/storage分离并释放。32bridge ARRAY输入-32602归类wire限制，40handle释放。static-replay-v1误要求直接call[tag60]、helper-v1无效错误枚举编译失败原件保留，未误试宿主ABI。7条IDA追加保存读回，IDB SHA 8e7562a556ece541165a19fb3173fddac06bfa6e1dd10dc1b4373dc77b442ae0。完整native regressions/guards通过，13产品消费者+layout与d9ebdde代码tokens相同并复用其汇编证据，产品未重建部署。模型/history/source/copy/全部product保持；PID64984/FILETIME134368819959163195 inactive/commits41（8个owned Lua session完成回调从33递增；实际model history始终0/0、stamp不变）无probe/10s存活，owner仍factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。cosine/working/混合嵌套owner/逃逸/巨大值/逐free/observer/audio未覆盖，完整ABI目标active。

**2026-10-19：Automation cubic及forced-linear逐位核验。** 静态53、raw独立10656检查；501位置、2004native scalar及1002bridge scalar，文件与混合精度oracle完全一致，216位置非线性差异，8曲线/84源点/空默认0覆盖。IDA漏第三mode参数已改正保存，9条追加注释保存读回。模型/history、source/copy/product保持，PID64984 inactive/commits33无probe/10s存活；13产品消费者汇编一致，完整回归/guard通过。静态缺依赖及live-v1 mutable数据准入错误原件保留，v2正常；cosine/vector/working/巨大值/observer/audio未测，完整goal active。

**2026-10-19：Automation区间getter与文件一致。** automation-ranges-v1静态25、raw独立1732检查；8曲线/84源点、208native范围+104bridge范围+8bridge full和16实际C完整读数，闭端点/间隙/单点/空/负/反向终点通过。10终态/263RPC，40handle释放，全模型/history保持clean。PID64984 inactive/commits33，无probe/10秒存活，源副本产品不变。6条IDA保存读回，产品14源码token保持；静态工具误计cleanup与diagnostic缩进构建失败原件保留。插值/selected overlay/任意tag/巨大端点/observer/audio仍未测，完整goal active。

**2026-10-19：数值不同的Control临时态通过。** control-transient-v1静态58、raw独立331检查，10native终态/53RPC。2child bracket内4变换，canonical与官方getter返回保存值+16/+1再+32/+2，clone不变，208相对点精确保持；4undo/2redo、完整模型/history和clean reopen恢复。源副本/产品保持，PID64984 inactive/commits33无probe/10秒存活。9条IDA保存读回，13产品消费者汇编一致、完整回归与guard见checks-v1；静态工具str/Path失败保留。当前词法清单492layout定义/170VA/56指针命中只作待审查入口，完整goal active。

**2026-10-19：真实Control快照与Note pending拒绝。** pending-edit-v1静态73、先读359、再拒绝270独立检查；4read bracket/2reject bracket、2个Control clone/14+8份getter记录及5个Lua pcall拒绝通过。Control2C4和Note2C0分开，2C9是commit内部标志；canonical与clone数值始终相同，未声称差异临时态已覆盖。整个模型/history、source/copy和产品保持，native reopen clean，PID64984 inactive/commits28无probe/10秒存活。静态错误候选/两次复算失败保留，20条IDA保存读回；完整native regressions/guard及13消费者汇编比较通过，无部署。差异临时值及剩余ABI继续active。

**2026-10-19：PitchControl字段和非空点集修改／历史。** 静态59、先读271、再写731独立检查；6个setter调用覆盖位置重排、float32、4个乱序重复native pair→3个排序点及清空208点，各undo/redo/undo，共12undo/6redo。原生owned getPoints与raw tree、完整捕获模型/history、源副本和产品保持，native reopen clean；PID64984 inactive/commits20，无probe/10s存活。11条IDA保存读回；初次只读审计因目录缺失未落盘已记录并另做完整审计。未新增public C setter，真实pending/拒绝、任意数组owner、observer/audio仍待核验，完整goal active。

**2026-10-19：SV.create参数范围与入口修复。** factory-arity-v1保留旧目录精确基线并生成1..2，实际bridge/legacy/C factory消费者更新，固定数量及unknown门槛未放宽。完整构建部署后4个全局factory、4次两入口安全拒绝、1个实际C Note创建/discard经161独立检查通过；3native终态/54RPC，完整捕获模型和history及源副本保持。旧编译/测试null/session重建比较失败均保留，session-only失败按精确终态接续，不重做factory。PID64984 inactive/commits3，无probe及10秒存活；IDA保存读回，公共C合同不变。legacy成功仅offline，五个Control setter与完整ABI目标继续active。

**2026-10-19：Point／Curve factory、add/remove与history。** 静态89、factory读数266和collection402独立检查通过；默认Point/Curve先读准入后执行2add/2remove/8 history步骤、provider转交、owned wrapper清理和native clean reopen。无raw模型写、源副本修改或产品部署；样例其余完整捕获字段保持。PID64904/FILETIME134368799652264756，inactive/commits14，无probe及10秒存活。17条IDA分行追加保存读回，所有静态/复算/注释工具失败保留。当前SV.create目录2与原生1..2的桥接合同缺陷已用安全拒绝RPC复现，尚待修正；本批未调用五个字段setter或声称完整CRUD。台账/证据及未覆盖项见docs/PITCH_CONTROL_REVALIDATION.md，完整goal active。

**2026-10-19：音高控制对象与桥接具体类型。** 正常样例17控制对象/208点曲线新增独立读取证据。静态57、旧版回放1335、新版回放1329通过，分别70库组/引用目标读取与38返回；owned原生getPoints完整结果通过，桥接完整曲线按既有容量合同返回-32006。旧版两次curve被错标Point，新版统一PitchControl家族标记+RTTI分派修正。build-v1完整SDK/native/mock/guard/adapter终态0，部署自有PID64904/FILETIME134368799652264756；源副本SHA不变，host inactive/commits1无probe并存活10秒。7条IDA保存读回，失败原件及未覆盖项见docs/PITCH_CONTROL_REVALIDATION.md。仅本里程碑源码、证据和新增台账前缀提交；音高控制增删改/插值/临时态及完整goal继续。

**2026-10-19：音阶field与String槽扩展。** 72静态、643先读、1938写入独立检查，8类tag的metadata0A均0；INT64 full64、NUMBER/DOUBLE/BOOL/VOID/OBJECT/ARRAY固定转换文本和parser fallback确认。64case各seedDorian/F#，130setter/134owned getter后事务/Note/全快照保持和native sample restore通过。200直接转换，13IDA保存读回，host inactive/commits96无probe、源副本产品不变；IDA Path错误写前失败保留，修正后完成，无额外宿主重试。旧材料340/3180及离线检查通过。详见GROUP_SCALE_REVALIDATION和scale-coercions-v1/checkpoint-v1；下一项回全量layout/消费者剩余缺口，完整goal active。

**2026-10-19：音阶setter完整规范矩阵。** 68静态、340先读准入、3180独立实机检查；12native终态步骤，库组与内嵌主组共360规范组合、379setter/394owned getter。缺key保持、固定未知名回落，真实Note pending1可写，Note undo/redo不回退音阶；捕获transaction count/cursor/stamps保持，不据此虚报action数量或给scale补undo。最终native clean reopen、源副本产品保持，layout旁注/4条IDA保存读回，host inactive/commits91无probe、完整离线回归/旧NOTES构建/guard通过。详见GROUP_SCALE_REVALIDATION及group-scale-setters-v1/checkpoint-v1；无公共C writer或部署，任意coercion/异常/alias和其它ABI/CRUD继续。

**2026-10-19：真实pending内属性读取及拒绝。** 50静态、先读245、拒绝276独立检查，实际verified prepare/commit在GUI创建并闭合计数/flag/owned clone，无raw模型写。两个有效属性对象拒绝为unfinished edit，Lua空表先因input type拒绝，合法C pitch返回NOT_READY且无boundary；4native getter保持，空事务真实history/dirty不变，native clean reopen恢复。首轮same-message错误预期及所有原件保留；layout旁注、4条IDA保存读回、host inactive/commits79无probe/源副本DLL保持，完整离线回归、旧notes构建、guard通过。详情NOTE_ATTRIBUTES_REVALIDATION及pending-checkpoint-v1；不同canonical/clone属性的临时态及完整goal继续。

**2026-10-19：SDK-owned detached Note属性与转交历史。** 54静态检查、3终态步骤/228只读检查后，10终态步骤/679独立检查覆盖2factory/2full属性setter/6native getter/1 C add/3 C history。默认值、detached写入与discard保持、附着及redo新解析Note的完整属性和最终clean native reopen通过；旧裸指针未跨undo使用。layout旁注/7条IDA保存读回，host inactive/commits75/无probe/源副本DLL保持。原编译/门禁和sessionActive、SDK bookkeeping错误预期保留，业务状态与session重建分开；修正后离线复放而无写矩阵重跑。无产品部署，详见docs/NOTE_ATTRIBUTES_REVALIDATION.md及detached-checks-v1/detached-checkpoint-v1实际report。真实pending/临时态及完整goal继续。

**2026-10-19：Note属性字段转换与数组元素过滤。** 75静态/376独立准入检查后，17native终态步骤的5setter/10实际C history/16official getter经958检查。NUMBER/BOOL/STRING/VOID的固定数值、bool和String转换、own refs释放后的String持久值，以及nonarray保留2、mixed一条默认记录、全非object数组清2→0和undo/redo/clean reopen均通过。11模式124失败清理；layout旁注/10条IDA保存读回，host inactive/commits51/无probe/源副本DLL保持。旧basic/clear/bounds/rejections原件868/526/507/281回放通过，静态工具trampoline预期失败原件保留。无产品部署，详见docs/NOTE_ATTRIBUTES_REVALIDATION.md、coercions-checks-v1/coercions-checkpoint-v1实际report；detached/parent/pending/临时态及完整goal继续。

**2026-10-19：Note属性真实拒绝及Lua错误边界。** 原始指令/ThrowInfo39检查；专用C诊断通过verified eval调用官方Lua pcall，七种arity/根输入错误被真实捕获，中文原文及继续标记保留。四个native终态步骤与281独立检查确认整批前后attrs/model/current/history保持、source/finish及clean native reopen完成。首次English-only文案预期失败未改写，46检查确认实际七个拒绝均执行且模型保持。layout旁注、2条IDA保存读回、host inactive/commits40/无probe/源副本DLL保持；旧basic/clear/bounds原件868/526/507回放通过。无产品部署，详情docs/NOTE_ATTRIBUTES_REVALIDATION.md与rejections-checks-v1/rejections-checkpoint-v1实际report。字段转换、临时态及其余ABI继续，完整goal active。

**2026-10-19：Note属性数值边界与quiet NaN。** 50静态/自身进程原字节算术检查、248原生只读准入后，8个native终态步骤完成2setter/4 C history/7 bridge getter另加2native getter位记录，独立507检查。有限top8和leftOffset无BODY clamp，phoneme其它3字段按预期clamp；canonical qNaN重置与undo/redo恢复通过。strength NaN仍为native DOUBLE，现有JSON两次明确编码失败，记录为wire限制而非setter失败。最终模型/clean history恢复，host inactive/commits35、无probe、哈希和10秒存活；5条IDA保存读回及layout旁注。无产品部署，离线/最终冻结依bounds-checks-v1/bounds-checkpoint-v1；其它NaN/payload/live infinity、invalid tags/转换和临时态继续，详情 `docs/NOTE_ATTRIBUTES_REVALIDATION.md`，完整goal active。

**2026-10-19：Note属性非空数组清空补核。** 9个native终态步骤覆盖3setter/4 C history/8official getter，独立525检查；缺少phonemes保留2条且无undo新增，显式空数组清2→0并可undo/redo，撤销seed和native reopen恢复文件/clean history。其它属性及捕获业务模型保持。2条IDA保存读回与layout旁注，host inactive/commits30、无probe、哈希和10秒存活。无C运行时代码变动或重建部署，旧raw矩阵经新版verifier867检查；clear-checkpoint-v1实际report为最终冻结。finite bounds/NaN/type/pending/临时态尚未完成，详情 `docs/NOTE_ATTRIBUTES_REVALIDATION.md`，完整goal active。

**2026-10-19：Note属性setter限定实机里程碑。** raw/official/file只读基线93独立检查后，16个native终态步骤完成5次官方setter、9次C history和15次official getter，独立866检查。8float/2bool/2String/2phoneme及sparse/empty/explicit session通过；无变化输入无undo新增，实际修改按undo/redo/undo恢复，最终native reload恢复clean history。工具首次错误预期和地址比较失败原件保留、恢复独立42检查。layout类型/旁注、2条IDA保存读回；收尾inactive/commits23、无probe、源/副本/DLL保持和10秒存活。无产品部署或公共typed属性API。已空→空不能证明非空清除；bounds/NaN/error/pending等继续，详情 `docs/NOTE_ATTRIBUTES_REVALIDATION.md` 和write-checks-v1/write-checkpoint-v1实际report，完整goal active。

**2026-10-19：Note属性固定输入准入里程碑。** 静态64检查确认ARRAY专用32B类型及slot40 RTTI返回header+10、String retained-copy和double/bool转换签名；实机7次终态步骤覆盖五种固定模式，独立311检查。9字典/3数组/33数值/4bool/4String转换通过，调用方输入不变、自有引用释放；官方setter尚未调用。完整捕获模型/历史/session保持，host收尾inactive/commits5、无probe、源/副本/DLL保持与10秒存活。4条IDA注释保存读回，layout旁注明确限定范围。工具错误和失败原件均保留；详情 `docs/NOTE_ATTRIBUTES_REVALIDATION.md`，input-checks-v1和input-checkpoint-v1以实际report终态为准。未证明native数组owning copy/escape、setter/通知/undo，下一项继续实际属性setter和恢复验证，完整goal active。

**2026-10-19：Note.setAttributes静态里程碑。** 新IDA捕获与106项独立检查确认BODY/env/result/context、arity1/VOID、12个scalar/String字段和phonemesArray转换。八个顶层float32无转换后BODY边界，与phoneme有限值clamp不同；metadata+0A不能当严格类型验证。parent/pending/prepare→BEA700→commit只是静态调用点，输入准入、实际写值、通知完成和undo仍未验证。已有getAttributes正常/非零读取范围不重复声称新增覆盖。layout旁注和2条IDA注释已保存，host仅只读审计通过，无产品构建部署／模型操作。详细范围与下一步见 `docs/NOTE_ATTRIBUTES_REVALIDATION.md`；static-checkpoint-v1以实际终态为准，完整goal active。

**2026-10-19：音阶根音读取补核。** group-roots-v1/static-replay-v1独立194检查确认12个名称的初始化顺序及parser/getter共同vector。read-live-v1另140次官方getter、5个native终态步骤；read-replay-v1独立100790检查覆盖root0..11、15type混合、11个非零root内嵌主组，文件/typed字段/official一致，捕获模型/历史保持、源/字节副本恢复。4条IDA注释保存读回，收尾inactive/commits5、无probe、哈希和10秒存活。沿用90157fe产物，无重建部署重启；layout/诊断处仅更新旁注。全部180组合、异名/非法root、临时态和setter/undo未覆盖，完整目标active。详情 `docs/GROUP_SCALE_REVALIDATION.md`，最终冻结依group-roots-v1/final-checkpoint-v1实际report。

**2026-10-19：音阶 getter 里程碑。** `group-scale-v1/static-replay-v3`97检查、完整SDK/adapter/native regressions与build-replay-v2的489检查通过，仅目录member改变。只新增NoteGroup.getScale目录，372项；layout和诊断调用点标明BODY签名／owned字典／typed int32 pair。setter的String-only旧推断已被tag原字节反证纠正，仍只静态部分确认，未开放writer。

PID66412／FILETIME134368673029754368的自有宿主完成样例与补充15type/root C副本：140次官方getter、5个native终态步骤、独立100622检查，文件/C私有诊断字段/official一致，捕获模型/历史保持且源/字节副本恢复。无新增公共typed C getter；非零root／错误／临时态／setter和undo未覆盖。5条IDA注释保存读回；postlive inactive/commits3、无probe、哈希和10秒存活通过。保留4类工具失败及修正证据，详见 `docs/GROUP_SCALE_REVALIDATION.md`；最终冻结见group-scale-v1/final-checkpoint-v1实际report。完整读取及CRUD目标active，按里程碑提交，历史未提交内容继续保留。

**2026-10-19：七处签名归位、重新构建部署与限定实机回归闭环。** 前置基线已提交 `e7c28d4`，385检查与旧产物一致。新签名43静态检查，完整SDK/adapter/native回归通过；473产物检查仅sv_thunk.o改变。PID21328／FILETIME134368656666765123原生打开字节一致样例副本后，3轮文件/official/C读数独立41694检查（42引用/518音符引用实例），cold实际C Note工厂/unwrap/默认值/释放独立1111检查通过。捕获工程和历史保持，无未完成native调用。

四条IDA函数旁注保存并4/4读回，51项词法清单区分46layout与5个adapter系统/自有声明；不是完整ABI或偏移语义证明。最终host审计确认inactive/commits5、无probe、哈希保持和10秒存活。失败原件与限定覆盖见 `docs/INLINE_SIGNATURE_REVALIDATION.md`；最终冻结依 `inline-signatures-v1/final-checkpoint-v1/report.json` 实际终态。完整读取缺口/临时态/全部CRUD仍待推进，以下待部署/未提交叙述只适用于旧阶段。

**2026-10-19 里程碑提交接续。** 已按用户要求开始逐里程碑提交：`7e963fb` 为10项Mixer注册的静态提取／原始证据／独立67检查；下一独立证据批为ntdll锁导入，`inline-signatures-v1/import-abi-v3` 25检查通过。只读精确自有宿主的两个槽位等于实际ntdll导出RVA；独立进程用Windows SDK结构完成正常递归锁闭环。v1重建PE导入目录映射失败和v2printf编译失败保留，不归因宿主ABI。无宿主锁调用、RPC、注入或产品部署。

IDA两个数据旁注已保存并2/2读回，最新SHA见 `inline-signatures-v1/ida-imports-v1/checkpoint.json`，独立锁证据已提交 `b0ee304`。7处签名产品候选仍待新构建／部署／实际factory unwrap回归；旧代码相同的证据不适用于移除参数后的候选。已有大批未提交内容继续逐里程碑审查，不整仓暂存。详细提交范围见 `docs/MILESTONE_COMMITS.md`；完整读／CRUD复核未完成，旧“无commit”说明只属于原阶段。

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

最新Playback读取修复仍在构建准入，完整goal active。旧getter隔离50失败/0 GUI casts，typed GUI/span owner现已修。原始native-byte子进程after-v2异常暴露之前state4分支结论错误：实际stream rate读取AB7944早于条件分支AB794D，state4也必须检查非空stream+14h。保留0xC0000005失败及完整源，改检查顺序后after-v3 0失败/11 original-byte cases，static-replay-v3 85检查。SDK句柄73693仍运行，未adapter build/部署/新实机Playback调用；旧44984身份/idle/DLL/生存刚经只读transport重新确认。IDA与review旧结论需追加更正、保存回读。下方Name与Playback静态阶段记录按历史适用。

**当前：名称 C ABI 实机闭环完成；接续 Playback 读取/控制 ABI（2026-10-19）**。本轮 progress，完整 goal active，无 commit/子代理。历史 skills/摘要/名称均作为线索，结论以本批原始证据为准。[名称批次 review](../captures/revalidation-20261018/name-setters-v1/review.md)记录适用范围；下面旧“运行中”“UNFIXED”和旧 PID 按历史阶段理解。

Name legacy direct-core owner已移除，两 public wrappers共用既有 typed GUI HostSetter/官方 arity1/VOID closure：adjusted Track/Group span、UTF8/native String、wire/undo边界、implicit finish/explicit retention及首错cleanup。旧production测试23失败/0 thunk调用保留；SDK-build-v1/adapter-build-v1终态0，新名称18次隔离production调用0失败。boundary-extension-v1另补两个类型调整后跨guard页、begin/wire/undo/wrap失败与首错清理，完整required回归/HTTP6终态0。它是隔离证据，不是实机坏指针或pending制造。

live-v1 **71 native/26,012 RPC：12变化/3 equal/45 history/9拒绝**；shared-live-v1 **25 native/13,907 RPC：4变化/1 equal/15 history/3拒绝**，均terminal0。覆盖Track6、空音符主组（名称`main`）、非空库组；补测文件UUID`90e7a0c8-0012-4eb1-948a-4c3eb5168e86`由Track7 refs2/3/4共享。Unicode/引号斜杠换行/empty/NULL-as-empty/equal/1536B、implicit/explicit/cold、caller poison/free、NULL/wrong/invalid UTF8及undo/redo/undo通过；equal仍产生历史。C全捕获Note/ref/26FX/local-effective DB/voiceState保持，所有引用名称与11轨颜色回验；四次full official各451属性/351曲线/11FX/42voices。独立raw重放 **55,245 + 29,310 checks**通过，不依赖controller的passed标志。

implementation-replay-v2 185检查：三预期archive成员与冻结重编译相同，公共合同/宏/PE导入导出保持。发现旧freezer未收adapter/src/main.c后，在adapter-provenance-inputs-v1补齐；adapter-provenance-v1私有完整重建 **114检查通过**，只排除COFF/export时间戳与PE checksum三个link字段，其余整份DLL逐字节一致。没有重部署该重建产物。最终源码/IDA/归档收尾见final-implementation-v1及implementation-replay-v3实际report；纯注释/工具变化不重复部署。

最新已审计专用宿主 **44984 / 2026-10-19T03:01:36.2720250Z**，DLL **3d47cc630394352cfe510ae89ebde109d97eac1d7c5bae913a33e418819e7189**，加载本批deployment-v1/fixture/Sample Project.svp。两个矩阵末尾均恢复内容/保存cursor0并在最后读取后finish；host-after-matrix-v1/host-after-shared-v1确认精确身份/FILETIME、inactive、无probe及额外10秒生存。source/copy SHA **577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098**保持。每次后续宿主动作仍重核mutable身份。

layout/实际入口旁注已更新；Name新增9条INDIRECT LIVE与Playback9条STATIC注释经MCP保存并各9/9读回。最新IDB **355853630a661efb1a8c604a7c2740ec89939f1eee96de2a19c4325ba8c8cb36**；Name checkpoint-v2、Playback checkpoint-v1为同次保存，旧checkpoint哈希按历史适用。

**下一项 Playback 仍未修复**：playback-v1/static-v1..v2实际15 whole functions/5表、B956F0注册及static-replay-v2 **83 checks**。getStatus官方返回String，raw0 playing/3 looping/else stopped；现C仍caller直接读字段。head有效double(typed Playback*)，override/stream NULL/state4/stream samples-rate分支需要至少A8h及依赖对象准入，原status94h范围不足。play有效RCX/DL、pause有效RCX且有AB7260 tail fallback；seek是double→MAXSD0→sample int64/40B op256，当前C接受+Inf且generic owner增undo边界，适用性待验。v1核验器把tail JMP误当CALL的失败保留，v2修工具后通过；没有新的实机play/pause/seek调用。先修读取GUI类型/调整/范围并建独立预期，再验证控制路径。真实pending/stale/foreign/lifetime/atomic/audio、安装激活inventory及其余ABI/CRUD仍未完成。

Mixer显式布尔补证也已落账：18native/4changes/12history、两个方向及中间undo/redo状态恢复；历史适用性重放boolean-replay-v3 16,494/full live-replay-v3 35,921检查通过。boolean-replay-v2误选补证前controller的工具失败保留，boolean-final-v1保留三个适用来源，旧证据不要求等于后来的names DLL/helper。


当前接续 **mixer-setters-v1 implementation + LIVE终态通过**，完整goal active。GUI owner已修typed adjusted Track→Mixer单callback／full span／pending+C8，bounced不再执行generic root/newUndoRecord；五入口无caller模型读取。production旧实现34失败断言、SDK首轮缺独立getter测试stub链接失败保留，v2完整required回归／HTTP6 tests终态0，39次新增production setter调用0失败；adapter-build-v1终态0。implementation-replay-v2 215checks验证三变化成员与frozen重编译一致，其它七成员／376宏／public声明和PE导入导出保持。native helper单独冻结，IDA static-v6 10whole/5表重新核对。

专用36352/2026-10-19T02:28:51.5892940Z，DLL **bf108bf0e3ef40d30c7630b665ec5af655995fc992129de971630350afd09fd1**。live-v1 **76572 terminal0**：94native/16,160RPC/15changes/5equal/51history/20refusals，样本和非零FX-only派生的全捕获内容/历史/恢复通过。Mixer equal仍增cursor；bounced changed/equal不增history，gain的undo/redo保持bounced，C可恢复。四次完整official各451属性/351曲线/11FX/42visible voices；26FX值和C descriptor/voiceState/Note保持。独立live-replay-v1 35,791项，v2加强完整history/source/fixture关系后 **35,918项终态0**。最终原示例副本恢复，读取后inactive/source-copy hash保持；host-audit-v1无probe/身份及额外10秒存活。

五项旁注/IDA追加已完成，IDA长单行截断失败保留并恢复旧文后分行，v3保存5/5读回，checkpoint-v2 IDB **3cd134dab7969f00fc6f3e91ff0e8660e5fc9bb9097b457331f87732f3202568**。误选旧静态快照时freezer拒绝覆盖／replay-v3旧adapter hash失败留存；另用 **final-implementation-v1/implementation-replay-v4** 保存本批最终来源及对象/IDA检查，终态看report。direct false/explicit changed bool、真实pending/stale/foreign/atomic/audio/installed-activated及其它ABI/CRUD继续；下一可补bool场景和Track/NoteGroup public setName owner准入。详见review，下面“消费者未修”是旧阶段记录。

最新 **mock-note-contract-v1 + mixer-setters-v1 STATIC**：progress，完整goal active。mock修canonical defaults/detached/整数pitch／detached无history、actual-parent/type、signed排序／typed bounds／saved-index/full-value history，继续明确reset-owned／非native lifetime/session/observer/dirty/tie-order。before21、build86；旧默认断言contract-before失败、after-v1/v2 terminal0。SDK build-v1失败是HTTP旧fixture误期60.5不截断；修期望后 **sdk-build-v2 session85509 terminal0**，完整required回归／HTTP六测试通过。verification-v1 ar p stdout CRLF转换损坏二进制，改ar x后v2 **174检查**，实际mock object等于冻结重编译。十个live objects保持，archive只有header时间字段改变；adapter/public/PE集合保持。未操作宿主或新部署。

Mixer静态20whole／7表、五个actual registrations arity1 VOID：gain/pan/mute/solo共用C11CF0 snapshot208B→Mixer+C8，C11B30(history1)事件＋488Baction(new+48/old+118)，undo/redo恢复old/new后commit0。bounced changed byte+48只通知、无该history action。当前GUI owner缺adjusted span/pending guard，mute/solo跨dispatch，未修，不执行旧路径。375旧宏保持＋unused C8宏，总376；当前consumer/public execution tokens保持。static-replay-v1 **88项**，10IDA notes保存回读，IDB **6d748844979e98c7c08d0a3845f83894770f9ed0163ad1d6bc95a40e01d16511**。final-sources-v1／mock verification-v3／mixer static-replay-v2查终态；下一动作先修Mixer GUI owner并完成生产边界/build/live写入恢复。没有新宿主／register/atomic/audio证明，真实inventory与其它ABI/CRUD保持未完成。两batch review.md保留失败和范围。

追加 **note-collection cold continuation**：native-build-v3 session88527 terminal0；cold-live-v1 session70332 terminal0，3native/7RPC/192checks、0集合修改，GUI54176观察NULL env→actual worker C factory创建／document+8正确／implicit inactive→discard NULL。默认Note、full captured content/history保持，最后读后finish、10秒存活；cold-module-audit-v1确切同77388创建身份且无probe。live-replay-v2独立 **37491检查**重放原矩阵＋cold，matrix source按既有final-implementation-v1冻结版本校验；原live-v2不重跑、不改写。3cold IDA notes保存3/3读回，checkpoint-v4，最新IDB **0cc74950163b79e62e045cb83f65aa0e46e3f656be9a4bc494961c7cda6ca8dc**。只改helper/controller/注释，无产品执行tokens变化或新部署。早先125来源/189检查为final-implementation-v1/implementation-replay-v2历史检查点；当前final-implementation-v2/implementation-replay-v3查终态。下一步mock Note合同／其余ABI；不把cold discard扩大为cold add、逐atomic或所有失败路径。

最新 **note-collection-setters-v1 / implemented + C LIVE + restored**（2026-10-19）：本轮progress，完整goal active，无commit／子代理。下方STATIC/UNFIXED段落为历史。Note factory复用Track native owner，GUI官方SV.create、finish保留／transfer释放／end-open-error先清owner再销毁env；公开add/remove进入共享GUI HostSetter，typed/adjusted/pending/count/detached/bounds与官方NUMBER／VOID返回合同正确。无raw模型写或direct core试错。before59/build-input117，完整regressions-v2／SDK build-v1／adapter build-v1 terminal0，10冻结对象/archive一致，375宏／public ABI／PE exports-import集合保持。mock Note遗留defaults/detached/sort/delete/history尚缺，不称完整mock/live一致。

部署仅exact-owned旧69868→新 **77388**，CIM **2026-10-19T01:38:20.0226120Z**，DLL **77760808db0a5b7c99ab955ddc75be84c365a151629c19aa1249929506053c2f**，原样sample副本。live-v1 terminal1 cleanup_failed原件保留：游离discard后snapshot root getter重建env/session；FX也可cold begin，但首个触发在root getter。只修控制器最后读后的finish，不改Note实现凑通过。cleanup-live-v1 terminal0、0变更、完整读取／inactive／存活；implementation-regressions-v1缺fixture link stubs和冻结工具SyntaxError留存说明。

live-v2 terminal0 **33native／3490RPC／6changes／16history／8refusals**：非空组首中末删除、已有／空main排序新增、sole-child删除及完整回滚，UTF8文本、显隐session、cursor/dirty和其它捕获内容保持；32whole loaded范围一致。独立live-replay-v1 **35185检查**从file/raw请求重建Note内容和历史及official handle路由。restored-content-v1（4907RPC/3770）、restored-curves-v1（2006RPC/1318，351type/mode/列表84点，pure bridge）、restored-voices-v1（3native/176RPC/513，42full voices/modes）terminal0。最终inactive／10秒存活／无probe／source-copy SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098保持。

6live IDA notes追加、MCP保存6/6读回，checkpoint-v3，IDB **1c15d180ff7892fcd253b099d20e6e8f94206f5fb8f0a78ff99df94d1adf952c**为cold补证前检查点；旁注分STATIC/INDIRECT LIVE。当前批次收尾仅comment/docs/tools，不因此重复产品build/deploy；最终来源及implementation-replay查看终态报告。cold后续结果见上段，mock Note合同、真实pending/foreign/stale/同key/极值/atomic/audio、真实inventory及其它ABI/CRUD继续。详见本批implementation-v1.md，不缩减全目标。

最新 **note-collection-setters-v1 / STATIC admission, C paths UNFIXED**（2026-10-19）：progress，完整goal active。新before55份；33whole函数／7段表逐字节一致，实际注册literal／table／closure连回add BB0CE0和remove BB0A40，arity1。add要求typed detached Note，输出NUMBER index+env base；C12840消费holder，负index按onset／duration排序。remove输出VOID，C12660记录392B快照动作后移除／事件／Note deleting-dtor；undo新建Note，旧raw指针不能沿用。详见本批review-v1.md。

create仍caller-thread raw new／ctor无native owner，add/remove仍direct core无GUI／typed／pending／session，均未修复且未实机执行。已在layout／消费者旁标明，补3unused有效typedef，375宏／public和产品execution tokens／旧构建保持。static-replay-v3 **194检查**通过；v1核验器错写表数8，实际7，失败保持。历史标签noteGetIndex实际是Note内部child查询，已纠正。17IDA保存17/17读回，IDB f39ede6520ae9b7769759a59796e9876e6241bb559d1b9dd9e13091911c0c4b7。

完整native-regressions-v1 session5941已terminal0，公共/core guard及定向whitespace通过，原mock警告保留。readonly identity terminal0仍owned69868，CIM2026-10-19T01:02:00.3439350Z，DLLc82e2cbd28d006eeaaaeb0398f8224412c5508bc97112c15966535425c8b94fb，inactive commits53／10秒listener保持；只status/ping，无工程重载或修改，未新证loaded fixture。下一步先扩展现有factory native owner和GUI setter，官方closure／双对象wrapper／NUMBER与VOID／pending／首错／所有权转移，再production边界测试和build/deploy/C增删history/全恢复。其它完整goal缺口保留，无commit／子代理，无pending句柄。

最新 **automation-setters-v1 / corrected C add/remove + LIVE/independent restore**（2026-10-19）：progress，完整goal active。before140/build-input146；公开add/remove共享GUI typed Automation/parent/pending/overlay owner，getDefinition owned范围原double拒绝，同callback index→official blick，BOOL false不当失败，session/history/首错复用。mock改signed排序/float/upsert和typed删除界限。374旧宏保持＋最小span90h，总375，public ABI及实际PE export/import集合保持。

regressions-v2 session72499、SDK build-v1 11167、adapter build-v1 20333 terminal0，六冻结对象/archive一致；v1新alias fixture漏vtable造成2失败已保留并只修测试。native-build-v1 87453、synthetic transport通过。部署82657旧owned15036→新 **69868**（2026-10-19T01:02:00.3439350Z），DLL **c82e2cbd28d006eeaaaeb0398f8224412c5508bc97112c15966535425c8b94fb**，原样sample副本。live-v1 session9799 terminal0 **65native／10变更14no-op30history9拒绝**：负/>2^53 key、upsert/float、3类型端点、首中末删除、原double超界/NaN/Inf/type/index，C/40official/文件与cursor/dirty、session和其它捕获内容正确，29whole loaded范围。

sdk-replay-v1独立4462项；restored-curves-v1 15807（351/84）、restored-content-v1 90970（4907RPC/3770）、restored-voices-v1 40042（3native/176RPC/518checks、42full voices/modes）terminal0。restoration-replay-v1独立21462项重建曲线/voice并重算既有content比较，inactive/10秒/无probe/源副本不变。7实现＋3live IDA保存读回，最新IDB94c54077806b3c9eabb214f3861c31732851ddf0e986805e07deb7284ebf8c3c。sdk-replay-v2 4506项加入compiled-token/public/宏/checkpoint/恢复；最终final-implementation-v1/sdk-replay-v3查实际报告。旁注已分STATIC/LIVE/isolated，无commit/子代理。

下一步NoteGroup.add/removeNote仍是caller线程direct native，先静态准入和owner/lifetime/事务再修，不运行旧消费者。真实编辑pending/overlay、arbitrary lifetime/cold/all domains、range/removeAll、atomic/audio、真实inventory和其它ABI/CRUD继续，不把本批视为全目标完成。

最新 **automation-setters-v1 / STATIC contracts + LIVE definition reads**（2026-10-19）：progress，完整goal active。上一prompt-only turn为no-progress，本轮从128份before继续取证，20whole函数／4closure表／1action表bytes与input一致。add是BOOL，BE40C0有效signed INT64/XMM2 float/R9B；false也可表示已有点实际改值，因为BE1900返回新增key数。remove单参是INT64 blick，旧point-object说法被否定；双参半开range。native clamp/NaN/no-op／event/action／new-old undo静态链见review-v1.md。public setter仍未修，不执行caller-thread可疑路径。

definitions-live-v1 session60918 terminal0：重核owned15036／DLL9bc0a6a1…／原样示例copy，1951raw RPC，351 definitions/9类型与独立RPM11行定义表一致，351点列表/84点与文件一致，20whole loaded ranges匹配；inactive commits25保持、全部handles释放、10秒存活、source/copy不改。没有helper/hook/模型写/重载。ID9/10 getter未覆盖，不称全域definition验证。独立static-replay-v2 terminal0 8814 assertions重建raw handle/definition/file；v1尾空白macro比较工具失败保留。374宏／执行tokens保持，产品仅旁注与layout有效unused typedef。12IDA保存回读，IDB08a4b86e2bb0c70077575f77576cc9d6233e0f38f9cfb590cd39015f24d8fa22；最终final-static-v1/static-replay-v3见实际report。无构建部署commit/子代理。

下一步：核实Automation parent/pending/overlay后repair共享GUI/session/history owner，finite动态range拒绝，同callback public index→官方blick，BOOL分类和owned结果首错清理；production边界回归、build/deploy、真正C增删改/no-op/session/undo恢复。其它ABI/inventory/lifetime目标保持。

最新 **database-setters-v1 / corrected GUI C bindings + independent live replay**（2026-10-19）：progress，完整goal active。before118／build inputs121；public Ref/Track setters统一GUI HostSetter，caller copy／七字段boundedNUL与UTF8／typed Track→mainRef／Ref／real parent-pending／cold wiring／session/history；layout集中ignored-return类型，373旧宏值保留＋1 local descriptor诊断宏。native七String owners在所有SDK可失败步骤后构造并一次转交，no-op也消费，不另加Note／声学事务。mock改为保留全部caller字段，不再同名donor覆盖其它六字段。

regressions-v2 session21484、SDK build-v1 31606、adapter build-v1 55711 terminal0，五个冻结对象与archive逐字节相同；regressions-v1 legacy mock已有警告被-Werror阻止，原件保持。新owner隔离含12描述转交、七字段边界／错误、adjusted／pending／caller覆写／explicit／首错；实机范围另算。ownership部署session86012 terminal0：旧79636→新15036，DLL9bc0a6a1cd2b9ff7eaf4980f097789f750b8a41ffbc730fa69798e073fbfd103，内部原样11轨副本。live-v1 session33568 terminal0 **797checks／45native**：4绑定／8no-op／12history／20拒绝，42raw local/effective descriptors及捕获声学／Note／Mixer-FX正确，caller覆写，11whole loaded ranges。

sdk-replay-v1独立 **2480检查**；restored-voices-v1 session48815 terminal0，3native／176RPC／513checks，完整42官方voice/mode字典与文件一致，inactive／10秒存活／无probe／源copy不变；sdk-replay-v2加入final reader **3001项通过**。3IDA实现注释保存3/3读回，IDB9dedb16730e0ad9cbea9e6648c4cc1443c27ce3aee19cf1326a8eb059fdd56ed；旁注、公合同和失败记录更新，最终final-implementation-v1／sdk-replay-v3看实际终态。全UTF8、arbitrary pending/stale/foreign/detached、逐atomic refs／forward mode树／音频和真实inventory仍未证。后续Automation add/remove静态准入及其它ABI/CRUD；下方unfixed为历史。无commit／子代理／hooks／模型raw写或歌手文件patch。

最新 **database-setters-v1 / STATIC bind ownership/history and unfixed consumer gaps**（2026-10-19）：progress，完整goal active。前批voice-setters final72来源／sdk-replay-v3 terminal0 **3140项**。新before76份，IDA9whole bodies／action表4和7槽，static-replay-v3 **177检查通过**。C0F490 mode仅R8B，四UI sites给1，否定旧pointer-mode注释；equal七fields仍consume7 inputs。changed路径184B action／Ref+80 assign／136B event／D9B120／old及input release；copy retains，assign retain+xchg+xadd(-1)。action slot1首次skip后slot6 NEW+80为redo，slot2 OLD+48为undo；初次两个提取标签反了，原件保留并纠正。

public caller线程模型检查、GUI未typed、七UTF8 -1扫描无有界终止、Track跨callback及mock整份donor替换仍待修／合同核验；未在宿主试错。只补ABI/consumer旁注，373宏／公共ABI／产品tokens和DLL/archive保持，没有new host call/build/deploy/restart。两个verifier错误原件保留，review-v1.md记录。7IDA保存7/7读回，当前IDBbc429ad766c8e14c2a8c075af516718592e68c311df869f163bde4c4e3d268e9；final-sources-v1 **83份**／static-replay-v4 terminal0 **261检查**，终态文档收尾输出final-sources-v2/static-replay-v5以实际report为准。下一步修typed单GUI owner和bounded text后补真正C绑定／no-op/history/恢复，不将STATIC认作实机完成。真实installed/activated、其它ABI/CRUD继续。

最新 **voice-setters-v1 / corrected acoustic C setters + independent closeout**（2026-10-18／19）：progress，完整 goal active，无commit／子代理。已移除mainRef减法／index0／raw写／错误dirty，四个公开C full/masked Track/Ref setter 复用GUI typed parent/pending/session owner并走官方closure；固定scalar稀疏字典持有全部interned keys至同步返回，部分失败反序清理。新增layout-owned interner返回out*类型；373宏值／公共签名结构／实际PE159 live及137 mock exports／import集合保持。共享合同拒绝selected spacing outside0.5..2／consonant outside0..2（含Inf）与singers outside1..16；前五float不套UI范围，NaN按native转换，URI仅exact有效名assertion。

regressions-v4／SDK build-v1／adapter build-v1 terminal0，60 build inputs／5 archive对象逐字节相同。deployment-v1 owned PID79636，DLL8940e60f16336e28d573870f5c3393d9b4b25239cf551b85186244080c8e158d；live-v2 session37388 terminal0，1124 checks／70 native steps：14实际C写、13拒绝、42history、14 official读；main/extra、四入口、显式/隐式、NaN一例／spacing两端／旧UI域外值、dirty/cursor/title及捕获内容保持。live-v1是工具mask0x20误读，原失败和恢复完整保留，产品命名常量正确，不为此重建部署。

本轮独立sdk-replay-v1 **2561项**；再restored-voices-v1 session9011 terminal0，3native／176RPC／513checks，完整42个official voice/mode dictionaries 对文件一致，inactive／10秒存活／无probe／source-copy hash不变。sdk-replay-v2含独立最终读回 **3067项通过**，含raw路由、8setter／5reader whole ranges、来源／exports／373宏。5新IDA注释保存5/5回读，IDB0f45293ce6c210ea0105b31ec8d37798be88fbfa084fd151f7602acbcebd2f26；已补ABI旁注和合同说明。最终final-sources-v2／sdk-replay-v3查实际终态。无需为旁注／工具收尾重建产品。arbitrary pending/stale/foreign、generic dictionary／逐atomic refcount、Inf／NaN payload全部实机、真实inventory／activation和其它CRUD仍未证；下一项数据库绑定setter类型／所有权／事务。下方unfixed／running均为历史时点。

最新 **voice-setters-v1 / STATIC acoustic setter defects, unfixed**（2026-10-18）：progress，完整goal active。前批project-singers fixed-replay-v4已terminal0 **574项/0缺陷/111 final sources**。新before22项，IDA4whole bodies+closure表；static-replay-v1 **67项通过**。141599AC0 slot2=B8DB40→RCX+8→BAB510 BODY；后者typed Track parent/pending+618、C118F0实际索引、C10350准备、稀疏字典、C0CD60(Ref,1)通知在C0F780提交之前。index-provider+28不是Track。现SDK声学写入仍Ref-3F0/index0/8raw写/commit后Group作Note dirty，**FAILED且未修复，未执行**。spacing有限0.5..2与旧0..1合同矛盾；NaN/Inf及singers manager规则仍需准确实现。

373宏和产品非注释tokens/DLL/archive保持，仅旁注与静态工具，无host mutation/构建/部署/重启。4IDA注释保存4/4读回，IDB **d172511871d29f23605f47d293c555458e0827452082b9be609693d40c06735f**。最终本批final-sources-v1/static-replay-v2查实际终态。下一步先证明scalar-only稀疏字典输入所有权，再复用GUI setter owner及官方closure替换，做真实C/session/history/extraRef/恢复矩阵。真实库存与其它完整goal缺口保持，不把静态定位当修复。

最新 **project-singers-v1 / public C project bindings + shared wire**（2026-10-18）：progress，完整goal active，无commit／子代理。before86／build-inputs99；baseline独立重放复现5个substring误接受+installed假列表，共6反例。新共享公共SDK聚合owner扫所有main/extra Refs、精确去重/首项保留、动态容量/错误清理；live单GUI callback，count完整，scan NULL/非正/不足容量-2/-3/-7且失败输出不变；validity精确工程名。共享yyjson列表取消fixed16，installed alias明确unsupported **-32006/sdkCode-6**，真实installed/activated查询仍未实现。

完整regressions-v3、SDK build-v2、adapter build-v1都terminal0；冻结live/mock两对象与archive逐字节一致。只替换owned49876，新 **PID55992**，DLL **9e48894458914eb3284e10a63950b59a6f3cc6aead7bbc584db4df96b6377fc1**，deployment-v1副本内部加载11轨，源/副本SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。fixed-live-v1 cold active前置失败保留、无native步骤；v2明确单独完成C finish，再1native只读/两GUI快照/worker、78检查/6RPC，末尾inactive、10秒存活、无probe。session25125 terminal0。

独立fixed-replay-v3 **462项／0缺陷**：全42 effective descriptors文件oracle、5名称、1/8/16/64容量/unused canary、-2/-3/-3拒绝、exact/decorated、wire、11轨42Ref及七Note字段保持、15loaded范围、构建/清理来源；20 extra-only、增长/getter失败和转义等仅isolated。373layout宏/公共签名结构/实际PE exports保持；旁注已补。1条IDA保存1/1读回，IDB84d6b44b410d54bdd921091c6e018099bc35fa79165010585222125c73c1ecc7；长行截断已恢复重写。全部失败见本批failures-v1.md。最终final-sources-v1/fixed-replay-v4以实际终态为准。真实inventory/activation、非空item、其它CRUD/临时态/ownership继续。

最新 **voice-registry-publish-v1 / publication STATIC + raw-state LIVE**（2026-10-18）：progress，完整goal active，无commit／子代理。before77／host-check15通过；新增7静态函数／5 RIP-relative响应键whole bytes。AEDBA0 parsed status200后732E80 deep-copy replace registry+A8，再通过+C8 listeners/7269F0/736AC0通知；连接manager+8 secondary718420。提取标签ArraySwap不是交换源header；回调签名／ownership仍部分核验，未实机调用。

layout仅加phase+60／timerGate+90两诊断宏，371→373、旧值／产品tokens／产物不变。实际helper signed raw phase、canonical bool/NOACCESS隔离测试通过；native-build-v3用于live-v2（50599 terminal0）：75检查／1native只读两GUI38396快照／3readonly RPC／24 loaded整段一致。phase0/raw00000000，gatefalse/raw00，空容器及217目录项/6DNNI/3版本目录/5绑定保持。phase0跳过该state-step请求分支；不反推账户／activation／空registry原因。live-v1错误inFlight命名纠正，原件保留；无host故障／模型写／新产品构建部署重启／缓存或请求操作。

独立replay-v1 **10,818项** passed_with_unresolved_inventory；7IDA注释保存7/7回读，IDB **977dc9d1e0f571d01e9fdc4a497b629a06d504929629a894501fca105cf24a37**。final-sources-v2／replay-v2为最终收尾（v1保留）。当前公开枚举是project bindings，无旧skills所称固定installed表／count fallback；16/8容量、mainRef-only、substring缺口待实际C证据。下一步全Ref文件oracle与这三个公开C查询对照。真实非空inventory/activation及完整ABI/CRUD目标保持未完成。

最新 **voice-registry-source-v1 / STATIC来源与副作用边界**（2026-10-18）：progress，完整goal active，无commit／子代理／新宿主调用。先完成上一批71 final sources／replay-v4 **10,764项**，仍inventory unresolved；随后before71份＋IDA提取10新whole-body函数。AFCA20将registry+68,+30,+A8交AF55F0，只有非NULL第三参数恢复products；timerAE6C80传NULL。AF2640是session String／到期时间谓词，不是voice activation。AE6C80可分配对象并进AE1570／AE5E00令牌刷新流程，不是readonly query。AE9020/B033C0带dialogs及owned cleanup，不可当查询调用。

manager+8 secondary14158F160 slot2=718420，先RCX减8再尾跳refresh；complete manager*接收对象不适用。layout新增4个无production消费者的STATIC宏，367→371、旧值及产品tokens／DLL/archive保持。独立static-replay-v1 **166项通过**；10条IDA保存10/10读回，IDB **dab17d245cc5a3dc3a0efc0cff3ae07e94c6c907dfda94d12e947f1d38af525b**。探索性raw窗口非真实slot数，界限见limits-v1.md。final-sources-v1／static-replay-v2为最终收尾，以实际report为准。

未调用path/cache/refresh/timer／许可方法，未读解密session内容、未发请求。真实empty原因、非空inventory项、物理有效加载／activation仍待证明；当前结论仅限制下一步安全调查方法。上次live身份同49876，后续只静态；继续实机前重核。其它读取／ownership／CRUD缺口保持。

最新 **voice-inventory-live-v1 / root-only LIVE，inventory unresolved**（2026-10-18）：progress，完整goal active，无commit／子代理。原333宏保留，34诊断宏到367，无新增production消费者；旁注区分roots/lock/import/空headers LIVE与entry/version/product STATIC。IDA新21函数字节吻合；初始化结果+34、加载失败+90、trialable/downloadAvailable及产品记录都不等于activation。

live-v3使用native-build-v4，66控制器检查／1native read／两快照／3只读RPC／15loaded字节范围；GUI38396验证import并锁住manager，三份raw16B header全零，当前entries/versions/products/catalogue均0。宿主OS用户目录＋3个已核验native字面串推导数据库路径，217目录项／3版本目录／6非空DNNI；只stat，不解析m或授权内容。工程5种命名绑定另列。明确反例：空registry不能推出无安装文件，文件／工程描述不证明有效安装或激活。真实非空item仍无实机覆盖。

replay-v1在4610项暴露临时JSON key被覆盖；原始live-v2保留。helper同时own key/value，actual include隔离回归后live-v3重新采集；replay-v2 **10,590项**、v3 **10,693项**均`passed_with_unresolved_inventory`，complete_inventory_verified=false。失败记录`failures-v1.md`，最终sources/replay采用`final-sources-v1`／`replay-v4`，以report终态为准。产品无重建部署重启，3对象archive相同。18IDA注释保存读回，IDB **dbe9e9af1fb96e73fd4292e99e75e8f3012aece4fc437122e063684deac6a5f3**。

本轮恢复host-check-v1 15项通过：同PID49876／同CIM启动与listener，DLL a3195a5d...babb881e5，11轨原样副本／inactive／无probe／源副本hash不变。前一prompt-only turn属no-progress，本轮核对后完成证据收尾；继续正常host注册与数据来源调查，不调用lazy/refresh/initializer填充。其它ABI／读取／CRUD／stale/foreign/pending仍未完成。

最新 **voice-inventory-v1 / 静态来源纠正**（2026-10-18）：progress，完整goal active，本批STATIC／部分核验。19独立函数字节与权威输入相同：D7CA30是selected/current **Ref指针集合**，不是DB对象；7069B0惰性manager accessor可初始化；70AFD0消费7个descriptor String owner，输出owned shared pair；AB0C50消费name/version并在manager+30锁内查列表。AA6FE0合并物理path加载和record fallback；entry+128 fallback的AACCD0只检查name/vendor，故manager总数／usable不是安装／激活证明。AFBE10读取Application+A8/B4连续280B product records并合并+B8/C4 catalogue，B4不是voice安装数。

layout新增7个STATIC宏，326→333且旧值保留，无runtime消费者；sv_live/public错误注释修正，无产品行为改变／部署／重启／新ABI实机调用。before-v1 55份，3实际对象archive等价；独立static-replay-v1 **136项通过**。7条IDA注释保存7/7读回，IDB **1f87545b1730cdba08720fbf507a231e7f790a4596a6045d8d394987ee312e91**。final-sources-v1／static-replay-v2作为最终来源收尾。host-check-v1有工具精度／模块筛选失败且保留；v2精确CIM／安装路径全7项通过，仍PID49876、DLL a3195a5d...babb881e5、原样示例／inactive／无probe、source/copy未变。voice-c最终sdk-replay-v2 **60,589项通过**，本批不撤销其先前实机结论。

真实installed/activated枚举仍未完成；下一步追踪物理版本接口／激活状态与锁／ownership，再设计native只读证据及缺失音源反例。工程引用枚举16／8容量和substring问题保留，未伪造支持。skills技术断言继续独立裁决。详见C ABI专项与failures-v1.md。

最新 **voice-c-v1 / 公开读取与wire修复**（2026-10-18）：progress，完整goal active，无commit／子代理。新增sv_voice.c唯一owner，四公开getter全GUI RTTI／adjusted receiver／局部NaN位模式和preset／effective数据库读取，失败输出不变，逐slot逆序释放owned Strings。IDA确认C13070返回out，709AF0不接受NULL；partial走709960而非aggregate。326 layout宏值保持。sv_get_voice改共享yyjson稀疏编码，NaN键省略、零保留、typed错误／id／escaping；旧set_voice先检查读取错误，本批未执行setter。

regressions-v3、SDK session27477、adapter session30012均terminal0；3 C/archive object等价，built-sources-v1保存63份来源／产物。只替换有ownership的72464，新 **PID49876／GUI38396**，DLL **a3195a5dd459fdaa3d45d94459cfbc7b00c91243b4d2dad51576f72babb881e5**，deployment-v1加载原样副本。sdk-live-v1 session77214 terminal0：3native步／193RPC／754检查，106公开C读取、12 canary拒绝、42 official voice／11 wire读取／6index拒绝。独立sdk-replay-v1 **60,522项通过**，含文件oracle、raw RPC／native／build来源。末尾inactive、10秒存活、无probe module，源／副本SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098未变。

失败记录failures-v1.md保留链接遗漏／错误mock预期／编译警告，均未削弱产品。2条IDA追加保存2/2读回，checkpoint-v1的IDB **ce586e163bea68175f49662f1e067ef31f4f396e1232188a24e9af5c73ed029d**。旁注／公共合同／BRIDGE_JSON／live owner表已更新，public/core guard通过。最终来源及重放采用final-sources-v1／sdk-replay-v2。样本不证明effective audible inheritance、任意stale/foreign/pending或installed/activated inventory；其余ABI／CRUD继续，整个goal未完成。下方旧“未修／未调用”仅描述历史时点。

最新 **voice-reads-v1 / canonical voice及preset保留**（2026-10-18）：progress，完整goal active，无commit／子代理。IDA字节确认Ref+C0声学构造／reader／writer：unset float=7FC00000，preset空、inherited=true、singers1、spacing3F333333。GUI原生只读diagnostic核对42 Ref，含2份Customized、9 true／33 false inherited及204项unset scalar；official getter是局部稀疏字典，不返回隐藏metadata。首次baseline-v1错误要求inactive finish成功，返回-1且无修改，失败保留；v2修正状态判断后3步／176RPC通过，独立58,564检查后才进入修改。

retention-live-v1 **27native步骤／1,512RPC／3,862检查terminal0**：实际C删除preset-bearing track0／8，各undo→redo→final undo。9个完整official voice快照＋raw float bits/preset/inherited/singers，及C附带全部Track/Ref/7 Note字段均按文件推导。独立retention-replay-v2 **541,570项**通过；重复快照数不是ABI数。内部恢复原样副本，C finish后11轨／session inactive，精确宿主再存活10秒，无probe模块；源／副本SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098未变。

旧C scalar voice getter仍NaN→0、硬编码Default、忽略DB错误，Track wrapper的caller host读及database getter缺Ref RTTI均未修／未新实机调用。typed导航对象读成功不证明公开错误边界；skills技术断言仍须独立核对。改C NaN合同还必须改RPC固定numeric formatter，避免nan JSON。定义／调用旁注同步，产品非注释tokens保持，仅layout新增2诊断字段（324→326），native helper单独冻结构建并synthetic preflight通过；无Frida／debugger／hook／raw模型写／产品重建部署重启。8条IDA注释保存8读回，IDB011b5196bfd60caf10823cd085c7471231a3005e194c8d222fd967c1ed6f0224。当前仍自有PID72464、DLLd820d355...b3e1339，下一轮重核身份。详细范围及下一项见另两台账；final-sources-v1／retention-replay-v3是本批收尾产物。

最新 **track-retention-v1 / dirty与删除保留**（2026-10-18）：progress，完整goal active，无commit／子代理。原样示例／FX-only副本各C删除index6→undo→redo→final undo及count拒绝，`live-v3`22 native步骤／15,418检查／35,559RPC／10完整official快照。独立`replay-v3`979,591项，加入恢复raw／final session／IDA／build来源后`replay-v4` **988,420项通过**；重复快照计数不当作ABI覆盖数。C mixer／26FX值／effective database／7 Note字段、official属性／完整曲线／FX／可见voice投影保留。无Frida／debugger／hook／输入控制，产品行为／DLL未变。

纠正旧dirty注释：document+A8/B4/DC是document+58内嵌UndoManager的transactions/count/cursor；transaction+18的毫秒timestamp与document+2770 saved token比较，受A8B9B0前置限制。本批GUI只读诊断与WinAPI标题观察验证delete/redo mismatch＋星号、undo saved token＋无星。不是Track指针或唯一serial；pending／多窗口不覆盖。数据库读取须应用main继承与override/version规则，不能当installed/activated inventory。

失败原件保留：live-v1 raw/effective数据库oracle错误；v2漏attributes固定输出，均无删除。replay-v1错误要求preset空；样例两份Customized，官方BCBF20 getter根本不输出preset/inherited。静态C41CD0/C55350读写、C18D60复制这两项已确认，但**未实机读取隐藏metadata，不能声称其保留**。现有C scalar voice getter的GUI/type/NaN/Default问题尚未修复。维护probe改整数精确比较，11 comparator回归通过；旧执行源码SHA054d8f059e4d54c909a647cf0665874186d671b851ec3ba58822924fb89f559e冻结并显式重放，不覆盖旧证据。

当前自有PID72464/GUI75516、ownership=track-removal-v1/boundary-deployment-v1；DLLd820d3557e6eeedc95c0de72b78bbe4d5c7455e036f35a6904c4749a1b3e1339。restored-content-v1 **4907RPC／3770比较**；final-session-v2 **23检查**，C finish后11轨／history保持、session inactive、10秒存活、无probe module。final-session-v1只在首检前sha参数类型错误，未查询／操作宿主；失败保留。源／原样副本SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098及FX副本保持。14条IDA追加保存读回，IDB e41b5b9bf1da76609d1ea5d673ab4a88f58d4b16ed8ca3ba2f134fa3c72247bd。318旧宏保留＋6诊断宏；产品非注释token与构建来源等价，public/core guard通过。其它CRUD／读取／metadata／真实声库任务继续，详见另两台账。

本批最终58份来源final-sources-v1／replay-v5 **988,479检查terminal0通过**，补台账后final-sources-v2／replay-v6再检查当前身份；历史失败与报告保留。详细续接仍以SESSION_STATE最新段及实际产物为准。

最新 **track-removal-v1 / 危险边界修正＋native C live**（2026-10-18）：progress，完整goal active，无commit／子代理。IDA字节确认current删除且无剩余vocal时listener传NULL，activateTrack读NULL+441；官方Ref.isInstrumental getter读取Ref+51、返回BOOL。SDK在GUI用官方getter作精确前置拒绝NOT_READY，覆盖single及mixed多轨无vocal survivor；与官方fatal Lua行为差异明确保留。不补轨／改选择／raw写模型。下方PID52188／尚未修复等为旧时点。

离线回归、SDK／adapter build exit0，生产sv_track与SDK archive一致。native-build-v2冻结C helper和编译来源；synthetic native-transport-test-v3先验证身份拒绝和load/run/unload。实机不使用Frida或host hook，不增加产品RPC。当前自有PID72464/GUI75516，启动2026-10-18T21:50:39.8054600Z；ownership=boundary-deployment-v1，安装／本地DLLd820d3557e6eeedc95c0de72b78bbe4d5c7455e036f35a6904c4749a1b3e1339，源／原样副本SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。旧PID终止后按ownership安全替换，未杀其它进程。

boundary-native-live-v1在read阶段因工具错误假设session=false失败，无删除；v2显式记录cold getter session finish后 **34步3379检查**通过。4实际C删除、9拒绝、12 C undo/redo；single/mixed implicit/explicit危险拒绝、普通0/6/10和非current伴奏删除，6函数loaded bytes一致。独立boundary-native-replay-v1 **32921项／68快照／508轨道23332音符快照**通过。恢复全内容boundary-restored-content-v1 **4907RPC／3770比较**，最终C finish后11轨、session inactive、无probe模块；源／副本／派生fixture保留。失败原件未覆盖。

6条IDA注释保存读回6/6，boundary-ida-checkpoint-v2 IDBdf6ed064a2e5d91468016869747601f86cae0e22289a0a5372ab5df9e06ac127。ABI旁注同步；最后只有注释／台账变更，收尾检查非注释token等价。dirty／FX/database/完整曲线undo、pending/stale/foreign、其它CRUD与读取缺口、真实安装激活声库仍未完成；本批没有native-entry hook或原始异常CONTEXT展开证明，不能标记整体完成。续接详情见SESSION_STATE与C_ABI_REVALIDATION。

最新 **track-removal-v1 / 单轨官方删除失败**（2026-10-18）：完整goal active。`last-track-live-v1/report.json` 状态restore_failed，pending为官方Lua removeTrack(1)/finish，实际C最后轨道删除未执行。`last-track-failure-v1/report.json`确认精确PID52188不存在（OpenProcess87）且监听0；本轮只读复查同样无结果。没有最终退出码或恢复成功证据。GUI24564的VEH AV：RIP140A853D4、RDX0、read@441；不能仅凭handler_frame或stack_candidate声称原始CONTEXT已展开。下方多轨通过及“当前PID／已恢复”均是此前时点记录。

下一步核对listener的current Track／noninstrumental fallback条件及getter，再修正SDK危险状态处理和探针finally。不能只禁止count1便声称解决，也不能重复已知会崩的官方参考。原始失败、源工程及派生fixture均保留；完整范围及其它缺口不变。新起点来源快照last-track-before-v1共53份，不提交／不启动子代理。

最新 **track-removal-v1 / 实际C删除**（2026-10-18）：progress，完整goal active，无commit／子代理。旧caller-thread raw remove已移除，sv_track.c复用现有GUI／typed／session／official closure／result cleanup，校验count／selected／current Project，保留原NULL/negative错误与first error。regressions-v1／SDK build-v1／adapter build-v1退出0，两C source/archive 2/2字节相同；没有raw模型写或手工free。原318layout宏／layout/public非注释tokens／generated目录保持，当前129公共声明全部有adapter导出。

ownership部署新PID52188/GUI24564、DLL22348dfe12ef77e14dae35a9ce32d46c7f4d39a8df1d57b9e6b785c1eccabb20，已内部恢复track-removal-v1/deployment-v1/fixture原样示例副本，source/copy SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。live-v1 29步骤／8624检查／4208RPC／116events：官方首轨参考及C首0/中6/末10删除、5拒绝、12 history；所有native GUI，显式session保留。独立verification-live-v1 42564项／612轨道28368Note快照通过，最终reload前全部28库组451Note保持；content-v1恢复后4907RPC／3770比较，verification-v1完整raw／build／exports核对51329项通过，最终收尾verification-v2／final-sources-v1。

14159D010通知在删除与插入共用，结合oldTrack／调用路径判断；D9B120通知先于删除，undo重建模型／主UUID。4条IDA追加LIVE证据保存并4/4读回，当前IDB16ede4212d53008c6070de73d221e6a32baacc6e1a35d1df82adb8c22b2615fc。最后剩余Track／零轨、dirty指示、FX/database/属性曲线undo、pending／stale／foreign／clone等仍未证明；其它读取／增删改及真实声库任务继续。详细证据／命令／续接见另两台账，下方“未修复／只静态”是历史时点。

续接 **track-removal-v1 / static-v1**：创建批次最终 `object-creation-v1/c-verification-v2` **20488项通过**，随后开始删除ABI。IDA MCP提取4函数／1表完整字节匹配：Project.removeTrack closure141599358→B8FE50→B9F060 BODY，先typed Project／index校验再BEF3E0(history1)，VOID结果；core越界分支会NULL+44h解引用，不能未经上界检查调用。现有C消费者缺GUI／RTTI／上界／session，已在layout和调用点标为FAILED/PENDING，尚未实机调用或修复。4条static IDA注释保存并4/4回读，当前IDB e5f8dd1be9f76d7195bf5affe7d8a7519ec64ce82ec7c7980af651ef79340e31；新保存只添加静态事实。下一步以Track模块现有GUI/session/invoker机制修正删除并验证populated Track/history。此阶段无重启／部署／业务修改，完整goal active。

最新 **object-creation-v1 / 实际C实现**（2026-10-18）：progress，完整goal active，无commit／子代理。C Track三个原有API现由sv_track.c提供，真实factory owner持有detached模型，finish保留、end/error/open清理、成功挂接移交Project；所有native操作GUI，替换旧NULL/UNSUPPORTED/raw错误路径。SV.create会owning-copy可选OBJECT，修为真实owned getter结果。RPC实际解码调用C、传播失败并拒绝非空singer；公共非注释ABI／原317layout宏／generated catalogue保留，新增targetUUID48h旁注。adapter当前129公共声明均有导出，mock只缺其明示排除的GUI trampoline；不是全部行为通过。

修复后DLL a4bd167808c55169d848c4dcde076469a938de664b5a440a3dc1440625ae44c9，经exited-owned流程部署新PID7896/GUI17356，ownership=`object-creation-v1/c-deployment-v2/report.json`，源／副本SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。已内部恢复该deployment-v2/fixture/Sample Project.svp。c-live-v4 40步骤／2948检查／18次实际C入口／483events通过，覆盖session ownership／空与库组populated Track／main-target拒绝／typed错误／UnicodeRPC，三组C undo-redo-undo；c-replay-v1独立6723项／880轨道3360引用快照。c-restored-content-v1 4907RPC／3770文件比较；c-verification-v1完整raw及build／exports核对20386项通过，最终含来源／IDA收尾见c-verification-v2。

失败原样保留见object-creation-v1/c-failures-v1.md：v1 redo UUID错误预期；v2 PID83240消失但无最终异常因果／恢复证明；v3 reload把地址复用计为重复删除；v4构造代次明确证明不同生命周期，独立verifier继续检查每代至多一次析构。16条IDA追加注释保存并读回16/16，IDB20b9a95f8df56e632c7df1ce14d54d6d2b157ce5a932369ca26c30bdc63f9919。删除及其它读写、stale/lifetime、真实安装激活声库等全goal缺口继续；下方旧“最新／未实现”是历史时点。详细合同、证据与续接状态见C_ABI_REVALIDATION.md／SESSION_STATE.md。

最新 **object-creation-v1**（2026-10-18）：progress，完整goal active，无commit/子代理。官方factory／native handle／挂接参考链已独立取证；不是C创建实现通过。factory-live-v2 588检查/11步骤、独立factory-replay-v2 889项；两Track三Ref最后detached owner恰好删除一次，embedded主组target被官方addRef在core前拒绝。attachment-live-v2 555检查/13步骤，合法库组Ref C1/Lua2、空Unicode Track C11/Lua12，holder消费/env存活/C undo-redo-undo正确；attachment-replay-v2 2710项、286轨道快照/1098引用快照/175events通过。

纠正“append／count+coreIndex”错误：extras按Ref范围begin/duration的signed int64排序，不是blickOffset；同键插入由C08320特定二分规则决定，仅静态，不能叫lower_bound。样本新begin0在旧2822400000之前，插C1。原311宏值保持/新增6静态宏，ABI旁注同步；旧add_main_group_ref FAILED路径未执行，track_create仍NULL、project_add_track仍UNSUPPORTED。工具追加假设、Path序列化、新宏不变检查和bool身份误报的失败证据全部保留。

原测试PID81164/GUI63960、DLL b561a572022583b355a188d05ed03f1cc8ecb12f1345a82c90861a382733cd1e实时身份/归属重核，未构建部署重启。内部恢复timeaxis-crud-v1/deployment-v1/fixture副本，source/copy SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098，10秒存活。restored-content-v1 4907RPC/3770比较，verification-v1 16297检查含raw完整重放。28IDA注释保存28/28回读，IDB ac81ddc91fe5138c251b8ab0cb6c01cd64f12a7db99e29a6a337188ece1ba6d5。下一项C detached寿命/清理合同及实际创建挂接实现，覆盖session end/error discard/project open，不泄漏、不释放wrapper后返回raw；所有其它goal缺口仍继续。细节见C_ABI_REVALIDATION.md及SESSION_STATE.md，下方“最新”保留历史语境。

本批最终来源 `object-creation-v1/final-sources-v2/`30份，`verification-v2/`补全源码哈希／实际attachment探针版本核对；guard/self-test、4工具语法、定向空白检查通过。没有新增产品行为支持或重建部署。

最新 **timeaxis-crud-v1**：本轮progress，完整goal active，无commit/子代理。四C增删wrapper移除caller模型读，共享GUI owner增加60h mutation span保护origin+58h，保留58h getter span；原308宏值不变/新增3宏，补meter-remove adapter导出。18函数/4表字节匹配输入；实际INSERT(index/-1)只有index0接UPDATE(bool)，duplicate -1跳过，旧upsert/descriptor flags=1断言被静态及实机推翻。regressions-v1/SDK build-v1/adapter build-v1退出0，26份build来源及3个输出留存，ownership deployment-v1新PID81164/DLL b561a572022583b355a188d05ed03f1cc8ecb12f1345a82c90861a382733cd1e。

live-v2为823检查/115RPC/140步骤：20变化/7no-op/18拒绝/36history，独立2857项；extension-v1为822检查/89RPC/115步骤：18变化/7no-op/18拒绝/26history，独立2935项。C/official/独立时间积分、负tempo及meter原点index0、duplicate no-op、existing/absent/原点保留其它标记删除、原点新值重插及history通过。显式session的两个setter各自保留独立undo边界。primary与mirror axis事件区分，GUI调用/通知返回有证据，render未证。live-v1合计mirror事件断言失败、verification-extension-v1过早读取未完成报告均保留；工具已纠正，不修改产品迎合断言。最终内部恢复后restored-content-v2另4907RPC/3770比较通过；verification-v1含raw全内容重放、扩展、build provenance及保存IDA共16548项通过。18IDA注释保存18/18回读，IDB3d22f95cbc6e4ffd8d5fe8e24bb33661605b204fced0f59002de73fd5e74f9f0。源copy未改，10秒存活；last-mark/极端值/悬空对象未覆盖，剩2创建导出和全goal其它缺口继续。身份/工具/下一步见SESSION_STATE.md；下方“最新”为历史批次。

最新 **note-text-setters-v1**：progress，完整goal active，无commit/子代理。四个Note text bare/_in_group统一GUI/type/真实父组/pending官方事务，修复旧grouped丢弃父组及caller读模型；保留bare NULL清空，补两个grouped导出，公共签名和308宏值保持。String ctor(out*,UTF8*)真实返回out*、release(slot*)为void且不清slot；两个类型集中layout并迁移四消费者。真实返回类型导致两文件优化汇编不相同，比较failed保留，遂重建SDK build-v3/adapter build-v2并ownership部署新DLL，再完整live-v4实测，未强行宣称汇编等价。

live-v4：784检查/4,067RPC/168步骤，19实际C写/24拒绝/51history；四入口两索引、Unicode/long/empty/NULL clearing、冷及显式session、真实pending通过。C返回后清空探针自己的输入buffer，整组12Notes C/official/file delta及history正确；native返回槽/owned copy+1/SDK一次原子release确认，通知到四listener进入返回。函数前后总refs不代表单次释放，前两轮失败(5与6->4)原样保留；早期fixture12断言错误亦保留。独立重放6,697项，12,096 C scalar/8,064 C text读/3,908事件；恢复后完整content另4,907请求/3,770比较通过，最终verification-v1包含raw重放与19份build源码核对。7条IDA注释保存回读，IDB c9c081ecb58516c38fa46f4e5a482181597326cdbff507a844a22e08f2802e92。源/副本未改，10秒存活；余3导出、全CRUD/其它读取/ownership等缺口仍未解决，当前身份见SESSION_STATE.md。下方“最新”为历史批次。

最新 **note-numeric-setters-v1**：progress，完整goal active，无commit/子代理。六个Note numeric bare/_in_group及direct pitch别名已从raw callback路径迁至共享GUI scalar owner的官方closures；typed真实父组/索引/pending检查、冷env+8接线、显式/隐式session及owned结果清理已核验。三项遗漏numeric _in_group导出补齐，余五项导出缺口保留。SDK两轮/adapter两轮构建退出0，新增生产边界测试0失败。原308 layout宏值不变，父查询签名集中并补逐项ABI旁注。

live-v2：1,074检查/2,495RPC/187步骤，17次实际C写入、44次拒绝、51次history；两枚不同索引、fractional/0/127 pitch、有效time delta、冷/显式session、真实选区pending NOT_READY通过。全组12Notes的C/official与独立文件一致，native实际index/counter/四listener交付通过。独立重放5,447项，覆盖13,464 C scalar读/3,062调用事件；恢复后完整content另4,907请求/3,770比较通过，最终verification-v3包含raw content重放。verification-v2仅宏尾随空白比较误报的1项工具失败，已保留；live-v1缺导出初始化失败及工具清理错误原样保留，没有进入setter。8条IDA注释保存回读，IDB9c9c2233dda8a67767b5e55b84119b41bf9cbb7e7520715a8cf37688849cd77d。源/副本未改，10秒存活；当前进程身份和下一项见SESSION_STATE.md，下方“最新”均属历史批次。

最新 **selection-parent-counters-v1**：progress，goal active，无commit/子代理。区分NoteGroup+2C0 Note快照计数、+2C4另一类子对象快照、Track+618引用事务计数。实机只验证第一种正计数；后两种始终0。live-v4 official单/双Note选区，BFAE90 flag0/BFA7F0(+16局部blick,+1半音,actual Ref第五参)/BFAD20，整组12Notes canonical与public C/official快照差异及commit后切换符合文件；每个native prepare/commit观察计数+1/-1、move同步通知。两组公开C undo/redo/undo正确。219checks/607RPC/1008 C scalar读/6 C history/84events；独立raw复算3890项通过，原样本已恢复并新owner读回全部12Notes。失败工具版本及原始证据保留，没有用mock或原始模型写入替代实机。

原301宏值保持/新增7个常量与限定旁注，sv_cores.c仅给已判错legacy数值路径补失败标记，无生产行为修改/构建/部署。12条IDA注释保存回读，IDB8fca5c89e2d1d26ae176ee3125bda774dade0409c995e26755758038343d4a31。完整controller、其它计数正分支/碰撞/resize/负值不因本批通过。下一项优先修复公开Note数值bare/_in_group的GUI/type/官方路由再实测，真实声库/其它读取ownership/导出和全面CRUD仍未完成。当前身份/证据见SESSION_STATE.md。

最新 **selected-points-controller-v1**：本轮progress，完整goal active，无commit/子代理。静态补齐selection构造/primary vtable、unfinished及clear helpers；clearAll可提交pending编辑，未直接调用。inspection-live-v1核对official typed selection=editor+C8h、weak Ref180h对应实际C选择的样本track6/ref1。live-v3对mouthOpening partial2/all4已有keys调用BF89A0/BE0E70(+16,0)/BF8410，四树及selected列表、bool unfinished0/1/1/0与文件预期一致，两组公开C undo/redo/undo通过；full GUI event/Note/parent计数仍未覆盖。

成功选点使用静态official调用链确认的BFE400及宿主分配临时key buffer，确认接管/释放一次/count0及选点不改模型；official selectPoints BODY没有成功调用，bridge数组参数-32602限制保留。live-v3共133检查/49RPC/100公开C曲线读/6公开C history/2456事件，all transient getter仍空但selected有4点。独立verification-live-v4共1584检查通过并重新确认恢复的原曲线/空选点/无unfinished。live-v2事件溢出及两版复算器错误均保留failures-v1.md，不采用其早期passed标签。16新layout常量、原285值/非宏代码保持，旁注同步；13条IDA注释保存回读，IDB faac9015159513d82113550326dea4335eebb0f3b0bb872d9488015231f839ce。本批没有生产行为修改/构建/部署，源copy哈希/10s存活通过；当前身份和下一项见SESSION_STATE.md。

最新 **selection-controller-v1**：已修复 `sv_editor_set_current_track/group` 的已判错接收对象/参数及官方聚焦路由。复用生成目录/GUI/session/invoker；单参数official closure从IDA真实注册提取，目录仅新增2项到371；285 layout值/公共ABI/export不变。新object setter使用两份调用内self/arg链，共享原initializer，防止旧single-static wrapper连续两次包装别名；不会因此声称旧消费者全已迁移。生产切片editor5次/0失败、wrapper4次/3清理/0失败；完整SDK/adapter build-v1及规定回归通过，三处当前源码重编译与archive成员逐字节相等。

新ownership **PID23516/GUI50972**，DLL **4dc40e12bb1d27b5d2b1776dcac07acb7744cf50d569fcd3ab3ab808c0b7fb61**。live-v2为59真实C/437checks/484读RPC/4 lifecycle RPC/549事件，11轨/42refs、main/extras/跨轨、默认editor、两个cold setup及6NULL/类型拒绝；official/SDK/file name-UUID-offset及原生GUI参数/独立包装器通过。raw独立回放2273项通过，状态passed_with_official_navigation_limit。instrumental activation被忽略，instrumental group focus当前vocal main，已在合同旁注；VOID/SV_OK不等于requested对象current。原生view可完成已有编辑，未加SDK undo boundary不代表所有选择无undo。通知包含async1，不宣称全局绘制完成。

内部恢复样本副本/10s存活/源copyhash通过；restored-content-v1另4907RPC/3770比较通过。live-v1未比较official group UUID/offset的覆盖缺口及编译/提取工具失败保持。14IDA注释保存14/14回读，IDB9b3eb89e556df7b7a578258e5beb6f9ed3d8bddfc052b81e68f5f1cb5437a599；最终verification-v1及sources。完整goal active，无commit/子代理。完整TrackInnerSelection临时controller仅静态，BF7110的virtual旧标签无证据，真实curve-only与Note路径不同；下一步基于正确view选择继续核验。Note数值C setters/真实安装激活声库/其它所有权generation/未验导出及完整CRUD仍待完成。下方“最新”为历史批次。

最新 **automation-overlay-v1**：独立核对Automation四棵树及core stage/shift/commit输入ABI，纠正BE55B0的R8B“overlay flag”旧假设，它仅是被sort链忽略的comparator占位。官方getAllPoints在base count=0时早退，即使selected有4点；SDK保留官方行为，public合同及实现旁注明确“零计数不证明模型为空”。range getPoints的第四flag有独立语义，仅静态确认，未直接调用它或选择controller。

`live-v3` 专用PID44108/GUI14388、DLL仍811d5814f5e7990f807b8357d490348b5bd0b99038163c7ffdfe800c645af9e8。样本12-note库组4个mouthOpening点，部分2点/全4点分别+16blick、零值差；文件独立预期与四阶段四树一致，C getter计数分别4/4/4/4和4/0/0/4。实际GUI原生入口/同步通知/owned getter清理、两组undo/redo/undo通过。76次C count/point、6次C history、20读取RPC/4 lifecycle RPC、892事件，独立回放2870项通过；状态明确passed_with_official_read_limit。内部恢复byte-exact副本/10s存活/源副本哈希通过；restored-content-v1另4907RPC/3770比较通过。

live-v1事件空集覆盖缺口、live-v2 traps:all无效失败、首轮transport落盘失败、复算器跨getter地址复用导致14项错误失败均保留。v3改同步dispatch NativeCallback且只读前置要求事件，复算器改按adapter-origin和紧邻owner清理；未改产品迎合工具。layout原272值保留/新增13宏，定义/消费者/公共合同旁注已补；仅注释及未生产调用的常量，不重建部署。10处IDA注释保存回读，IDB40107a877d0204462766d3e6eb8609b4372bb2d81913b0457ebf9478a0127321；最终verification-v1.json及sources。完整goal active，无commit/子代理。core实验不证明完整GUI拖拽/selection/unfinished计数、非零valueDelta/碰撞/越界或public setters；真实声库/其它读取所有权/未验导出及完整CRUD仍待完成。当前身份和下一项详见SESSION_STATE.md。下方“最新”均是历史批次。

最新 **fx-sdk-v1**：完成完整FX公开C读取v2，旧ABI保留且live旧结构仍UNSUPPORTED；新pointer-free200B snapshot包含全部26标量、3有序filters/q、独立lowShelf和reverb type，严格schema/GUI/type/env/owned-cleanup，失败不改输出。mock v2明确UNSUPPORTED，不用legacy mock假投影。6函数/closure表重新核对字节，旁注更新；隔离生产reader23调用/23释放/0失败，完整SDK/adapter构建及规定离线回归成功。

专用PID44108/GUI14388，ownership=fx-sdk-v1/deployment-v2/report.json，DLL811d5814f5e7990f807b8357d490348b5bd0b99038163c7ffdfe800c645af9e8。sdk-live-v4为示例/FX-only变体各11轨，共112真实C/144RPC/5714读取检查；外层6条lifecycle RPC另存。完整字段/原始C字节/独立文件、非零值/开关/clean-hall-room、冷环境重建、NULL/错误Track、GUI/清理/输出保留通过，独立raw复算6519项通过。内部恢复byte-exact示例副本/10s存活/源副本hash通过；content-live-v1另4907RPC/3770比较通过。

deployment-v1保留5秒退出观察超时且未替换DLL/重启；实际确认旧PID46284消失、OpenProcess87及零监听后，受限resume才继续，6项离线guard通过。sdk-live-v1辅助编译、v2JS证据初始化、v3探针失去Memory.alloc base owner的11项retention失败均保留。v4仅修正工具，DLL未变。4处IDA注释保存回读/IDB aa097bf1d2d2a323f7411ef733d11159ea421ee53d030999f5eb34a27bec5944，最终复算/guard/来源快照入口verification-v1.json和verification-v1-sources。完整goal active，无commit/子代理；FX setter/undo/音频/临时状态、真实声库、其它读取/所有权/导出及完整CRUD仍待完成。数值Note C setters及selection已标错误，不得直接live试探。当前身份/复现细节见SESSION_STATE.md。

最新notification-chain-v1：13个静态函数及实际三组4监听器核对输入；BD0CD0实为语言翻译缓存，非engine接线。readonly-v1 6RPC/23检查、官方修改/undo/redo/undo 23RPC/70检查，已知Note同步通知在finish之前到达4listener。async1排队、async0分发，Document过滤其它root；不假称全局paint/dirty/合成完成。

公开newUndoRecord/undo/redo的完整GUI、Project RTTI/manager/type签名及错误边界修正，缺slot不再假OK。完整SDK/adapter构建通过，新history切片0失败/2boundary/4step；仅替换ownership旧进程，新PID46284/GUI40392/DLL7c17db237935ec02c440c80e871f3fbf6546f8c38324594402edbbc5031fb4de。history-worker-v2 **10history C/140检查/19RPC**，拒绝/空历史/active/inactive分支通过，cursor与file onset往返，4listener同步返回；源/副本未变、内部恢复及10s存活。content-live-v1另4907RPC/3770比较通过。

独立复算verification-v1=14253项全过；初次645项/10失败因验证器误断言async及其它root，报告/工具保留。两次测试工具/fixture失败也保留，未放宽生产guard。ABI旁注与15个IDA函数注释保存/回读通过，当前IDB944a4b5553bd6e2782be226b46551d0f4e4b0cb013d8ef044114fb711343acf4。最终verification-v2补数值consumer仅注释检查，共14254项通过；guard/self-test/语法/diff空白通过，最终快照见final-checks-v1.json/final-sources-v1。无运行操作handle；完整goal active，后续继续读取缺口，数值Note C setters/selection已标问题不得直接试探，FX/临时态/真实声库/所有权/8导出/完整增删改待完成。

最新 session-foundation-v1：已修复真实env文档槽未接线、source第三参数错误、observer不完整及错误后重用dead coroutine。sdk-live-v4证明runtime错误status=2/非基础CallInfo，相对栈高0→-1；原失败保留。SDK按官方runner在source返回后销毁失败env，不计finish/不回滚模型，下次eval重建；释放失败不得重用。

完整SDK build-v3/adapter build-v2及离线回归通过，隔离切片7/7环境释放/0失败。新ownership PID21844/GUI35004，deployment-v2副本已恢复；源/副本SHA256仍577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。sdk-live-v5为26实际C/260检查/9RPC通过，三类错误恢复、长source、只读project、finish及非法输入均通过；content-live-v1另4907RPC/3770文件比较。独立复算verification-live-v2=291项、完整verification-v1=13880项；最终verification-v2补旧基线/序列/IDA等，共13895项通过，最终源码和文档快照见final-checks-v1.json/final-sources-v1。复算器首次不存在快照路径失败保留，修正后未改产品。

ABI旁注与消费点已更新；IDA15处注释保存/回读15项，IDB SHA25696f197a37658b6ff90f464de5eed90eaab486ac759eeb6078eb81be55e686f78。当前无遗留进程操作handle。生命周期的错误/同步只读通过不证明异步脚本、全局通知/dirty/observer/undo；下一步继续查阶段相关前提，selection/临时状态/FX公共schema/真实声库/8导出/完整CRUD仍未完成。完整goal active；当前进程细节见SESSION_STATE.md，下方PID52124为旧记录。

project-open-json-v1最终verification-v2为14,671项通过；v1仅注释空行比较错误，原报告保留，产品／DLL未改。最后文档及源码快照见verification-v3。完整goal仍active。

最新 [project-open-json-v1](../captures/revalidation-20261018/project-open-json-v1/) 修复已复现的项目路径JSON解码：ui.open_project独立handler复用yyjson和共享copy／response owner，解码后验证非空／无NUL／<512 UTF-8 bytes，只取params.path。返回filename/id使用JSON序列化；其它legacy helpers和method escape路由不在本次范围。root旧Unicode失败保留，未改写状态。

完整SDK build-v2／adapter build-v1／规定离线回归通过。真实生产handler隔离测试含UTF-8、surrogate、escape、长度、拒绝无SDK调用、SDK失败不reset及响应容量，0失败（8SDK/7reset）；不冒充native测试。build-v1仅cwd错误，原log和编辑context拒绝保留。新专用ownership PID52124、启动2026-10-18T17:25:20.3111490Z，GUI36360，DLL c197366bc53523e31c5397ba2582cef1d44e05aab2afd6eb3825b369149556b8。源／本批deployment-v1副本SHA256仍577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098，内部恢复11轨原副本，10s存活。

默认escaped-retention-v1为28RPC／204检查／28C，Unicode/emoji路径与caller buffer跨重载／恢复保留通过；12normal worker casts全GUI，84Ref end与独立文件oracle一致。rejections-live-v1为20RPC／60检查／13拒绝：12未进SDK，missing file仅进SDK一次，全部无native loader进入，原handle仍可读。content-live-v1另4907RPC／3770独立file比较通过。live复算1040项通过，最终checkpoint复算raw内容、ABI／exports／构建source／共享owner／IDA／当前身份和23源码快照；无commit、子代理、Lua或输入模拟。IDA沿用root批次15条持久注释，不因wire修复虚构新native签名。

下一项冷session／env／observer／同步完成及其它读取前提。selection已判错、FX公共schema、真实声库／其它所有权／8导出／完整CRUD仍未完成，goal active。下文“当前／最新”为历史批次。

---

最新 [root-reads-v1](../captures/revalidation-20261018/root-reads-v1/) 修正七项根／Editor 当前选择／Project filename 与 duration 读取的 GUI／类型边界；Project lazy begin/wire 进入 GUI，冷构造／observer 语义尚未核验。根无旧缓存 fallback，选择及根为 borrowed，filename 改 typed GUI copy→原 caller FLS。layout 原269宏／public代码／exports保持，新增 Editor TD／270h span和集中 host typedef。

静态 IDA MCP 确认三根 slot2 是完整 inline invoker，其它四项经 closure+8 trampoline；当前 IDA 字节回核保留。duration 对42 Ref end取最大，包含 clip和132.43133333333333秒伴奏，官方／C249182796800，独立音频oracle仅差1blick；不是naive note max242726400000。sdk-live-v1为21RPC／176检查／22C，9个正常worker casts全GUI34760，8个NULL/wrong type拒绝；selection只有官方一致性和leaf内容，缺独立保存选择预期。

Unicode retention-v1加载失败sdkCode-3保留；旧json_get_string不解JSON escape，retention-live-v2同DLL／PID发送字面UTF-8后28RPC／204检查／28C全通过。ASCII与Unicode caller filename副本分别跨重载／恢复保留，结束恢复11轨原副本且10s存活。生产桥接escape缺陷仍未修；已区别SDK/native支持与wire限制。SDK v1 stub嵌套派发失败原日志保留，修正fixture后build-v2和adapter-build-v1／规定离线回归通过。

当前ownership测试PID31016、启动2026-10-18T17:11:44.5086910Z，GUI34760，DLL ef47f65fe244e955646e9993a29439e11e1c6563a3ac433787371cc90e891170。内部恢复本批deployment-v1字节一致副本，源／copy SHA256仍577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098。content-live-v1又4907RPC／3770文件比较通过；raw复算954项全过，最终checkpoint加入内容重放与实机／源码核对。15处IDA注释追加／保存／逐字回读，IDB05c8fcb4a66949a52ab574f68bc4489deeb24cd4c8d13c9e5535e2a78bcd1a44。ABI旁注同步，末尾仅注释，不重部署。

下一项修已复现的ui.open_project escape解码边界，再继续冷session／observer及其它读取前提；已判错selection setter不直接执行。FX／真实声库／其它所有权／8导出／完整CRUD继续未完成，goal active。无commit、子代理或输入模拟。下文“当前／最新”保留历史批次语境。

---

最新[timeaxis-reads-v1](../captures/revalidation-20261018/timeaxis-reads-v1/)修正四个TimeAxis count／entry getter：共用GUI／RTTI／调整后的span，去掉>=100000归零，检查所选完整8B slot和完整24B descriptor、算术溢出；成功才复制public out，失败out不变。实现归入sv_access；public签名／exports／269宏保持，空数组越界和错误状态有明确typed error。SDK／adapter及规定回归通过。边界页、INT_MAX count和adjusted Axis仅隔离测试，不称实机覆盖。

原sample sdk-live-v1为10RPC／104检查／24C；sample+time-only五tempo／五mixed meter的markers-live-v1为21RPC／271检查／64C，12+32 worker casts全GUI8852。C／官方完整列表与独立file及拍号积分位置一致；每case16拒绝调用，错误out逐字节不改。结束已内部恢复byte-exact sample，源工程／voice子树保持；没有setter、输入模拟、提交或子代理。

当前ownership测试PID38668、启动2026-10-18T16:54:26.0479070Z，DLL1f0b58852558712b2799beb21c3affcc86ec0cb86abb7e8fa05c67c0c4e56ac1。七标量回归292C、完整content4907RPC／3770比较通过。live证据独立复算886项；最终verification-v2补raw内容和标量重放、当前部署／宏／header／exports／IDA及10source快照。4处IDA追加注释保存回读，字段／descriptor／C旁注同步。下一项root/editor及Project fileName／duration的thread/type/lifetime，整体goal与其余CRUD缺口仍active。下文“当前／最新”均为历史批次。

---

最新[model-scalars-v1](../captures/revalidation-20261018/model-scalars-v1/)完成Ref time/pitch、Mixer gain/pan、Track bounced/mute/solo七个公共getter的本批线程／类型边界修正。共享GUI callback包括类型调整／span及字段读取，mute/solo一次callback检查Track和embedded Mixer；正常取得指针后再caller读字段的问题已移除。Mixer读取归入sv_access，269宏值／公共header代码／exports不变。

旧基线272RPC／1257检查／139位置／278C，只44次mute/solo导航cast。新sdk-live-v1为272RPC／1285检查／292C（含14 NULL／wrong-type拒绝），139位置中的128处有独立文件预期；bounced11处仅官方/C一致，样例未序列化该字段。正常161与拒绝7次worker casts全GUI70168。int64／int32极值、四种mute/solo组合、bounced true/false、adjusted Ref和失败分支生产隔离测试通过；极值／bounced true不是实机覆盖。

SDK／adapter构建及规定回归通过，保留既有warnings。只停止已证明归属的旧PID62772，新专用PID73884、启动2026-10-18T16:44:27.6995690Z；DLL b470a68797835c2167d79f58c8fe72e3349983bd53ded4a5b3811a10e59f75bf，加载本批字节一致副本，源工程不变。baseline-v1同线程Frida嵌套hook断言失败保留；不是宿主cast错误。完整内容4907RPC／3770独立比较再次通过；最终verification-v2重放raw并核对实机／源码／导出／IDA。7处IDA注释追加、保存、逐字回读，字段和C旁注同步。末尾仅注释，无重复部署，无提交／子代理。

下一项TimeAxis计数／条目和root/editor读取的GUI／type边界。全部读取／完整CRUD、selection／observer／eval／finish、FX公共schema、真实安装声库来源、8导出等继续未完成，goal active。下文“当前／最新”只指历史批次。

---

最新[parent-navigation-v1](../captures/revalidation-20261018/parent-navigation-v1/)修正六个公共父子指针getter：共享完整同步GUI／receiver+child RTTI，数组检查完整选定slot和地址溢出，mainGroup一次callback完成三段类型链。Project Track／Axis导航归入sv_access。原269宏／公共签名／导出保持，返回borrow，不能延长删除后寿命。内部mainRef别名仅离线验证，不是缺失公共导出。

基线433RPC／1414检查／236C正常指针一致但worker仅count相关casts；修正后433RPC／1676检查／284C、118上下文和48拒绝case，247 worker casts全GUI32696。11Tracks、42Refs、42targets、11Mixers、11mainGroups、1Axis与官方typed receiver及独立文件一致。guard页、溢出、adjusted Project、大数组和类型／边界生产隔离测试、SDK／adapter构建通过。

当前ownership测试PID62772，启动2026-10-18T16:31:07.6048300Z，DLL9f3e6008f0c7a2ea335260b8c4c5100150cb09f65076b0572148a6e33a32f718，字节一致样例副本，源文件不变。Note导航451／1998C回归和4907RPC／3770完整内容比较通过。Parent verification-v2重算5469项，Note回归复算34173项；最终verification-v3还核对完整raw内容、身份／DLL／导出／269宏／IDA及13源码快照。字段和C旁注同步，IDA5处追加注释保存回读。两个工具scope失败保留，未改产品去满足它们。

下一项其它标量getter／root/editor的线程与类型边界；pointer派发并不保护caller随后直接读字段。selection／observer／eval／finish、FX／真实声库／8导出和完整CRUD继续未完成，完整goal active。旧段落“父子指针待做”保持当时范围。

---

最新[navigation-pointers-v1](../captures/revalidation-20261018/navigation-pointers-v1/)已修正两个Note导航C getter：共用同步GUI／Group RTTI、官方加锁helper70EB40(group+58h,int32)、返回Note RTTI；direct alias不再复制直接数组读取。layout旧267宏保留，新增helperVA／collection共2宏及集中两参typedef；公共签名／导出不变，明确借用指针在移除／项目替换后失效。

完整SDK／adapter构建和规定离线回归通过；隔离测试执行真实62B helper，9次加锁查找及边界／错误类型／Group adjustment／count在lock内改变通过。只管理ownership测试宿主，当前PID79432，启动2026-10-18T16:17:11.1789890Z，GUI85468；DLL c69cfe818b67717f426fddb00754dddb7a3a99ae67451f5d9e44613d160ea715，加载本批字节一致样例副本，源／副本不变。

实机3351RPC／10786检查／1998实际C：451Notes两个alias匹配官方／文件，902次worker查询均在GUI逐项记录Group cast／helper参数与返回／锁／Note cast；86组边界／无效输入及11空主组拒绝通过。数量／index另217RPC／287检查通过。verification-v3从原始证据重算34056项，最终checkpoint还核对完整内容raw replay、身份／DLL／导出／宏／IDA及源码。ABI旁注、IDA两处追加注释已保存回读。旧基线工具失败保留；本批没有模型写入或探针reload。

完整工程content-live-v1另4907RPC／3770文件比较通过；最终verification-v4重放全部内容原始RPC并核对实时身份／DLL／导出／宏／IDA及10源码快照。下一项其它父子指针导航及返回寿命；selection／observer／eval／finish、FX／声库／8导出／完整CRUD继续未完成，完整goal active。下文基线“修复待做”只保留当时状态。

---

当前推进到[navigation-pointers-v1](../captures/revalidation-20261018/navigation-pointers-v1/)的Note指针基线：官方getNote调用70EB40(group+58h collection,int32 index)，内部经实际解析为ntdll!RtlEnter/LeaveCriticalSection的两个IAT slot取借用Note*。完整静态字节核对；28库组451Notes、3,274RPC／5,518检查／904实际C，官方helper加解锁／返回typed Note及文件五字段一致，两旧C alias正常指针一致。源码仍绕过helper，在caller线程读数组，GUI／集合锁／child RTTI修复待做；没有复现数据损坏或证明删除寿命。

v1工具误采其它helper锁调用导致失败，原证据保留；v2按目标activation限定，保存capture并检查事件上限。原始证据复算verification-v1共13,908检查通过。helper／官方getNote两处IDA注释追加并保存回读，ABI字段及实际消费者旁注同步。宿主仍ownership PID33380，DLL仍b9cc25b1f1c926800d5a1d4845061f30b404d1e1c3c80bb715084c7a8833f832，源／副本不变，无新业务修改／重启／部署。

前一navigation-v1数量／index最终verification-v2已15,657检查通过；后续IDB新hash来自本批两处注释，旧checkpoint保留历史时点。下一项先修Note导航的同步GUI／官方helper及边界，再继续其它指针路径与完整读取／CRUD目标，目标active。

---

最新批次：[navigation-v1](../captures/revalidation-20261018/navigation-v1/)。旧 Track C index 读 +10，在样本11轨全部返回错误大整数，基线217 RPC／281检查。静态21完整函数／10闭包表加项目provider确认：官方ParentObject的+28 provider、两参vt[4]返回zero-based index；三个官方数量字段没有旧C的4096／100000上限。

六个C标量入口改为同步GUI／对应RTTI；index使用真实provider及adjusted Parent receiver，alias复用规范getter，移除人为截断、拒绝数量溢出。SDK／adapter构建和规定离线回归通过；大数量／detached／独立Parent调整仅隔离生产测试，不冒充实机场景。新ownership测试PID33380／GUI67368，启动2026-10-18T16:03:02.0698910Z，DLL b9cc25b1f1c926800d5a1d4845061f30b404d1e1c3c80bb715084c7a8833f832，内部加载本批字节一致样例副本；恢复时重查身份。

实机217 RPC／287检查／122实际C调用覆盖1项目、11轨、39组，数量／alias及全部索引0～10匹配文件和官方；worker casts/provider查询在GUI、错误类型拒绝通过。完整内容另4,907 RPC／3,770比较通过，源／副本不变。ABI旁注及IDA5处追加注释保存回读；verification-v1重算2,048检查，最终checkpoint还重放内容及核对源码／导出／宏／实时身份。static-v1的index文件名冲突失败保留，修工具后static-v2重采。

本批仅数量／索引；指针导航／返回对象寿命尚未闭环。下一项继续Project.getTrack、Track引用／mixer、Ref.target、Group.note、TimeAxis，尤其getNote helper14070EB40。selection／observer／eval／finish、FX、真实声库、剩余8导出和完整CRUD仍在目标内，完整goal active。详见[C ABI专项](C_ABI_REVALIDATION.md)。

---

最新批次：[model-text-v1](../captures/revalidation-20261018/model-text-v1/)。Track名／NoteGroup名与UUID的三个C getter已完成GUI／RTTI／独立调用方文本缓存修正，补齐adapter的公开UUID导出。静态11完整函数／5闭包表及raw RTTI的RIP相对指令核对；基线14 RPC／47检查证实原名称getter的native别名／worker无cast，UUID基线仅确认缺失导出，未执行其C函数。

修正后11轨／39组，218 RPC／615检查／95次实际C调用与文件／官方一致，并通过GUI中的错误类型拒绝。两类官方改名及undo／redo／undo，34 RPC／91检查／21次C调用：GUI新C读数正确，worker旧副本保持原值。六个文本getter隔离生产测试49/49释放；共享复制helper后的451 Notes／1,356 C读取回归通过，最后完整工程4,907 RPC／3,770文件比较通过。SDK／adapter构建、public/core guard通过，源工程未变。

新ownership测试PID31524／GUI22852，DLL97b518142b4ad67f4c17f13e74852b1079d1cb2529f4d778ec4013111dcfddcd；恢复时重新核对。ABI旁注及IDA3处追加注释保存读回；verification-v2重算1,810项，最终verification-v3还检查原始content／Note记录、PE仅新增UUID、266宏值保持、IDA和16份源码快照。初始化缺失导出导致的两次探针失败保留，并明确v1未持久化JS错误的限制。

下一项是导航／数量／索引的类型、线程、返回对象寿命；剩余8项公开导出／支持、selection／observer／eval／finish、FX公开schema、声库真实来源及完整CRUD仍在目标内。完整目标active。详见[C ABI专项](C_ABI_REVALIDATION.md)。

---

最新批次：[note-text-v1](../captures/revalidation-20261018/note-text-v1/)。三个Note文本C getter已从宿主指针借用改为GUI／Note RTTI检查后复制、原调用线程／fiber保存；每个getter独立缓存，与Automation共用私有所有权策略。基线13 RPC／34检查确认旧指针别名和无worker cast，没有声称UAF。修正后451 Notes／1,356实际C调用与文件／官方一致，2,371 RPC／9,071检查；worker3次cast均GUI。一次官方UTF-8歌词修改及undo／redo／undo后，原调用方三份文本保持原值，24 RPC／61检查通过，末尾重载副本。

隔离生产代码验证>11KB UTF-8、源毒化、失败保留及线程／fiber退出清理25/25；Automation原6/6释放通过。共用缓存后的实机Automation351曲线／84点／2,190实际C调用通过；共享Note回调六标量451 Notes／2,706次C回归通过。最终完整内容4,907 RPC／3,770文件比较通过。SDK／adapter构建通过，新ownership测试PID70848／GUI15520，DLL9a0abb2c39219b74a26359d0ce28bed033630e7ce44efdf3aaeeb01544b81729，源／副本hash未变。恢复时重查实时身份。

首次链接、嵌套hook观测和离线replay工具失败均保留；verification-v5从原始响应、native观测与独立文件重算37,012项通过，最终verification-v6另核对实时身份、既有266宏值／导出不变、IDA3处追加注释保存读回及19份源码快照。ABI和消费者旁注已更新。全文见[C ABI专项](C_ABI_REVALIDATION.md)。其它类raw getter、导航／删除寿命、selection／observer／eval／finish、FX公开schema、真实声库、剩余9导出及完整CRUD仍在范围内，完整目标active。

---

最新批次：[note-read-boundary-v1](../captures/revalidation-20261018/note-read-boundary-v1/)。官方Note.getPitch先读prepareUndo建立在Note+130h的clone；旧C直接规范字段。baseline-v1已用合法官方setPitch59→60复现commit入口official/native59而旧C60，undo／redo／undo和副本恢复通过。22函数／6闭包表静态字节核对；修正六个Note标量getter共用GUI／RTTI，pitch调用native快照accessor，保持detune规范字段和原时间secondary语义。新增2宏，旧264值保持，现266；完整SDK／adapter构建通过。

修正后transactions-v1为50 RPC／85检查，fixedC/native在commit入口同为59、出口60，undo→redo→undo通过。all-notes-v1为3,273 RPC／5,005检查，451 Notes上2,706次实际C读取与文件／官方一致。worker-v1从55884调用六个导出，记录Note RTTI及native pitch均在GUI56636；完整内容恢复另4,907 RPC／3,770比较通过。新专用PID16028（启动2026-10-18T15:14:43.9827630Z），DLL0aeada82d7e272a1e38dfde38908623af78c51d531d5a975f4a82e30b99904cd，加载本批字节一致副本，源hash不变。

原始RPC／事件重算verification-v1为12,058检查通过；最终verification-v3为12,081检查，补实时／源码／PE导出／layout及IDA checkpoint，11份源码留存（v2保留文本ABI末尾旁注前的snapshot）。最终IDA10处注释追加保存／读回成功。Note字符串寿命、其它类raw getter和完整目标仍未完成；单次合法pitch事务只用于读取状态构造，不是全部CRUD／通知证明。详情见[C ABI专项](C_ABI_REVALIDATION.md)。

---

最新批次为 [handle-identity-v1](../captures/revalidation-20261018/handle-identity-v1/)，覆盖下文wire generation/ABA仍未验证的状态。旧DLL的20 RPC确实复现旧ID读到另一轨道、旧free释放替代登记项，工程重载也复现。修正共享core及live/mock为每槽持久代际的正int32 token，free/reset/回滚不重置，耗尽退役；512为同时容量。公共C导出／函数签名不变，wire合法编号改为1..2147483647。native weak target在模型删除后的生命周期另属未完成范围。

完整SDK回归／adapter构建通过；只替换ownership确认的旧测试PID51772，新专用PID41352（2026-10-18T14:58:43.7334220Z）加载本批字节一致示例副本，DLL SHA256为867257c15fb5d2c21d246b7be42b856a15d009406f368084d090f222bd5cedec。live-v1共3,143 RPC／2,105检查通过，含520轮复用、旧bare／qualified接收者、对象参数和stale free／工程重载。内部恢复副本、10秒存活与源hash不变。离线另验512同时槽位和全槽int32最后代际／退役；不冒充实机最大容量证明。

verification-v1按raw RPC重放并比较独立文件，9,021检查通过。新DLL完整内容4,907 RPC／3,770比较、曲线2,006 RPC／1,318比较、字典1,526 RPC／6,901检查均通过；原生所有权回归26 RPC／110检查／164事件，GUI61328。字典原始wire/native/file重算13,919检查通过。最终verification-v4 checkpoint为27,455检查／21份源码，另核对全部回归raw句柄生命周期、实时身份、PE导出集合及264项layout值不变。完整记录见[C ABI专项](C_ABI_REVALIDATION.md)。全目标active，未把本批身份修复视为全部生命周期或CRUD完成。以下各“最新”均保留历史语境。

---

最新检查点为 [scalar-boundary-v1](../captures/revalidation-20261018/scalar-boundary-v1/)。在原样例及三份严格限制差异的派生工程中，补齐非零tempo／meter、17.25秒时间起点、42个引用的正负pitch offset及11个mixer的mute/solo组合、gain/pan端点读取。两轮各688次真实公开C调用与文件／官方一致；v3另外160次直接native时间转换通过独立分段数学比较。5个混合拍号累计blick明确独立计算，秒数逆转换允许1blick浮点截断差。v3共1,552 RPC／4,359检查通过。

本批无产品行为／导出修改，无构建部署重启；PID51772／GUI63520及note-time DLL不变，结束内部恢复字节一致样例、旧handle拒绝、10秒存活，另4,907 RPC／3,770完整内容比较通过。声库／voice、音符／曲线／FX及引用目标不改。首轮meter字段名预期错误保留failed：SVP index对应官方position；未将其归因于宿主。meter第四word语义仍未知。

layout新增4项已核验地址／offset／TD和两个native函数签名，原260宏值保留，现264；相关ABI及实际C调用点旁注已更新。34处IDA注释保存／读回。证据检查器从原始RPC、事件、fixture及独立数学重算，源码／实时身份checkpoint见[专项台账](C_ABI_REVALIDATION.md)。

完整目标继续active。读取线程／类型／生命期、其它结果／范围读取、选择／observer／eval／finish前提、公开FX schema、声库真实来源、9个剩余导出和完整增删改仍在范围内。下面各旧“最新”保持历史语境。

---

最新检查点为 [note-time-v1](../captures/revalidation-20261018/note-time-v1/)。已修复真实C onset／duration getter忽略事务快照的问题：官方prepareUndo保存旧时间、置Note+0x118，commit清除前官方secondary getter仍返回旧快照，旧SDK直接读取返回新规范值。baseline-v3明确保留两项不一致；新SDK在GUI线程RTTI及表／槽校验后调用Note+0x38接口，两项官方setter的prepared／commit前后及各undo→redo→undo通过，最终内部重载样例并验证清理。

[all-notes-v1](../captures/revalidation-20261018/note-time-v1/all-notes-v1/report.json)28库组451音符、902次C时间读取与文件／官方读数一致（1,924 RPC／3,687检查）；[worker-read-v2](../captures/revalidation-20261018/note-time-v1/worker-read-v2/report.json)证明非GUI调用者到GUI63520的实际派发。恢复后4,907 RPC／3,770工程内容比较通过，源／副本字节不变。隔离回归使用实际getter指令覆盖0x80 snapshot flag及大于double精度的int64，完整回归、SDK／adapter构建及公共/core guard通过。9项时间ABI常量及有效函数签名集中layout；原251宏值保留，PE导出不变。

本批探针的错误finish入口、重复finish假设及未过滤宿主UI读取均以failed原文保留，纠正后另存重测，详见[C ABI专项](C_ABI_REVALIDATION.md)。正向finish实测不证明完整observer／重绘语义。8处IDA注释已保存读回；每个相关ABI旁标注适用范围。当前专用PID51772，启动2026-10-18T14:30:23.3002870Z，DLL SHA256 `82656f9bb06e04b293f8448d0cbf32c2adc24f2f143ed833a33c02a452984e40`，加载本批deployment-v1字节一致副本；每次恢复重查身份。

完整目标继续active；本批两条修改仅用于构造读取状态，不等于完成增删改。非零时间轴／reference pitch／mixer mute-solo、公开FX schema、选择／observer／eval／finish、声库真实来源、其它所有权、generation/ABA、9项导出缺口和完整CRUD仍在范围内。以下“最新”按历史批次理解。

---

最新检查点为 [structured-boundary-v1](../captures/revalidation-20261018/structured-boundary-v1/)，覆盖下文旧PID／“FX仅disabled”／“缺11个导出”的状态。11种变化FX配置（20个enabled效果器、正负EQ gain、三种reverb类型）及12个显式Note属性override已核验。源／恢复副本字节不变，voice和reference不改；内部加载与恢复，无模型setter或输入模拟。

新增两个原有公开C getter的adapter导出：language_override、detune。真正451个Note上的902次GUI线程C调用与文件／官方标量getter一致，含English、原Mandarin／空串和signed -18..15／原-25 detune。[matrix-sdk-v2](../captures/revalidation-20261018/structured-boundary-v1/matrix-sdk-v2/report.json)属性轮2,428 RPC／11,270检查、FX轮61 RPC／795检查均通过。首轮535项失败来自探针保存可复用Frida retval对象，官方读取无差异；复制数值地址后复测，原失败及恢复证据保留。详见[C ABI专项](C_ABI_REVALIDATION.md)。

当前专用PID54232，启动2026-10-18T14:10:56.3928330Z，GUI85608，DLL SHA256 `0a3f6b406e7581dcc644a746bc00ddca37cbd6911a71dcf88371de84640a9646`；加载本批字节一致示例副本。SDK／adapter构建及规定离线回归通过，恢复后4,907 RPC／3,770内容比较通过，旧handle拒绝、10秒存活。IDA六处注释保存回读，定义旁注与会话已更新；13,683项原始证据一致性检查通过。PE仅新增2导出，其余9项仍待处理。每次恢复先重查实时身份，不沿用下文旧宿主。

目标继续active。下一项非零时间轴／reference pitch／mixer mute-solo及Note临时态；公开FX schema仍UNSUPPORTED，setter／undo／通知、选择／observer／eval／finish、声库真实安装激活、其它所有权、generation/ABA和剩余导出仍未完成。以下“最新”仅指各历史批次。

---

最新检查点为 [structured-reads-v1](../captures/revalidation-20261018/structured-reads-v1/)。live bridge现返回普通属性／FX JSON字典，并通过模型__ptr__ weak handle区分共享vtable的模型wrapper；字典／数组共用512项、8层及原2048字节预算。经IDA受控提取与精确重生成，只新增TrackMixer.getFxParams，目录现369项。完整离线回归及SDK／adapter构建通过；原14失败和测试reset顺序导致的4失败日志保留，实际原因／修正见[C ABI专项](C_ABI_REVALIDATION.md)。

[bridge-live-v1](../captures/revalidation-20261018/structured-reads-v1/bridge-live-v1/report.json)451属性／11 FX、1,526 RPC／6,901检查通过，每份JSON与owned native值一致并观察外层cleanup。属性107个保存alt:0是官方getter未输出的字段，明确记录，原native-v1全文件比较失败不改写；11份FX虽完整匹配文件但全部相同／disabled，非零默认值和schema不等于启用状态覆盖。公开C FX仍UNSUPPORTED，现有结构不足以表达完整schema。

当前专用测试宿主PID69640、启动2026-10-18T13:58:01.8356960Z，GUI线程54768；本地／安装DLL SHA256 `1ff855b541326c9aec8a1b42378d622ed2bb3d264c3a19af544a24e57dcc825f`。已基于ownership及实时身份替换旧PID46860，并内部加载本批字节一致示例副本。部署后内容3,770比较及曲线1,318比较通过；源文件不变、10秒存活、handles释放。六处IDA注释保存回读；13,919项原始证据一致性检查通过。最新源码旁注、wire合同和会话记录已更新。恢复时重查进程／工程／部署，不能复用下文旧PID。

下一项补FX enabled／变化组合、属性非零边界和临时态；选择／observer／eval／finish等增删改前提、公开schema／导出、声库真实安装激活、其它所有权及generation/ABA仍待验证。目标继续active，不把此批正常读取通过称为完整ABI支持。以下“最新”仅指各历史批次。

---

最新检查点为 `curve-load-v1`，以下旧“最新/原因未隔离”均保留历史语境。原600点mainGroup.pitchDelta失败已通过受控矩阵、加载函数探针和IDA指令定位：输入先进入base树，reader随后将主组内容转换为临时库组并清空主组；零音符临时组被移除，getter正确读到当前0点。12音符主组转换后新增库组仍保留12音符/4点，空库组pitchDelta同样保留4点。[完整8例矩阵](../captures/revalidation-20261018/curve-load-v1/matrix-v5/report.json)及[原600点转换追踪](../captures/revalidation-20261018/curve-load-v1/normalization-v1/report.json)保留原始请求/返回、同对象前后树状态、加载字节核对和GUI线程身份。未用另一个成功样本覆盖原失败，也未在SDK中补造点。

各轮已内部恢复原示例副本、拒绝旧handle并验证10秒存活；最终[4,907请求/3,770内容比较](../captures/revalidation-20261018/curve-load-v1/restored-content-v1/report.json)通过，源工程及副本字节不变。layout和消费者旁注已补，6个正确ID/tree offset和2个仅观察输入合同的VA集中到layout；未完成的返回/undo/overlay合同明确标注。5条IDA注释追加、保存/回读；原243宏值不变，没有重建/部署。工具自身的预期、解码和方法名失败保持failed并记录限制。详见[C ABI专项](C_ABI_REVALIDATION.md)和[会话检查点](SESSION_STATE.md)。属性/FX、边界/临时状态、其它ABI与增删改仍在目标内。

最新检查点为 `curve-sdk-v2`，下文其它“最新”均为历史批次。[公开SDK曲线实测](../captures/revalidation-20261018/curve-sdk-v2/sdk-live-v1/report.json)通过351曲线／84点、2,190次C调用及8,536比较；新私有C模块改用官方thunk，GUI解码／释放结果，类型名复制与线程／fiber退出清理。SDK／adapter构建通过，mock越界码同步。有效600点mouthOpening补充fixture通过708次C调用和2,819比较，桥接集合编码上限明确单列，原有引用／voice未改；已恢复示例副本并重跑3,770内容比较通过。

当前专用测试宿主PID46860，启动 `2026-10-18T12:46:48.0050070Z`，本地／安装DLL SHA256 `b44bae9f6a3efee12e4149a0833e152d5ea45a966414a055cfc55ebc15d62edc`。3处IDA注释保存回读，3种已核验函数指针签名集中到layout、4消费者汇编等价；[证据收尾](../captures/revalidation-20261018/curve-sdk-v2/verification-v2.json)及[专项范围](C_ABI_REVALIDATION.md)单列。首份补充fixture mainGroup.pitchDelta文件600->官方／SDK／native数组0的失败保留、原因未隔离；不证明所有读取已完成。observer／eval／选择、属性／FX／临时状态、其它ABI与导出、声库和增删改仍在目标内。源工程未改，没有Git提交。

2026-10-18，按用户要求重新建立证据基线。先前 AI 的报告、注释、命名、技能中的技术断言及旧测试日志，统一视为待复核线索。只有下面逐项列出的结论获得本轮证据支持；相邻内容不会因此自动获得认可。

本轮完成历史材料归档、源码与构建基线检查、IDA 字节核对，并按用户要求先验证示例工程读取。[C ABI 专项台账](C_ABI_REVALIDATION.md)记录初轮证据与最新修正：新构建已部署到独立测试宿主，11轨／42引用／451音符的3,770项比较通过，351条曲线完整点集的1,318项比较通过，原7个编码阻断已消除。**仍未完成全部读取、修改／撤销、观察者通知、声库安装／激活与音频行为验收。**

最新批次为 `captures/revalidation-20261018/read-fixes-v1/`。派发提前成功／迟到消息问题已修正并通过真实代码隔离测试；嵌套数组编码已修正并实机验证；工程打开前的环境清理已移入GUI回调，内部打开／active session重载及旧handle失效检查通过。SDK v2和adapter构建成功。旧PID61272已按确切身份停止，新专用宿主PID18228，当前加载字节一致示例副本；本地／安装SHA256均为 `9bce31011179dc0c1f1bb81fa92b113ab123b94af4d8436068b2b668c41a52cd`，模块路径核对通过。源工程未改。以下旧部署哈希／未修正描述保留为历史发现，当前状态以专项最新章节为准。

## Var 所有权批次

最新Var所有权批次为 `captures/revalidation-20261018/curve-sdk-v1/ownership-v1/`，上面的read-fixes-v1是前一批。原生Var cleanup/copy槽、值字段参数及析构链已独立核对并在layout旁注；bridge不再把结果留到进程退出，registry单独retain，编码后cleanup，free/reset在GUI线程释放。源码隔离测试、SDK／adapter构建通过。新测试宿主PID36520，启动 `2026-10-18T12:23:13.6228310Z`，本地／安装DLL为 `0385ea589b17da69275d818416e8ad6d272a9bd585e3f7d7597d6686f1804128`；源工程未改。

新DLL上完整内容3,770比较和完整曲线1,318比较通过；原生引用计数跟踪及root扩展26请求／164事件通过，观察到retain／cleanup／last-reference析构且均在窗口线程。active-session重载、旧handle拒绝及10秒生存通过。19处IDA注释追加、保存回读；[65项证据收尾](../captures/revalidation-20261018/curve-sdk-v1/ownership-v1/verification-v1.json)通过。[专项台账](C_ABI_REVALIDATION.md)区分static/live范围与保留失败：v3工具类型名预期错误已查明并在v4修正，不归因于宿主ABI。仍未验证STRING/scalar copy实机语义、所有消费者无泄漏、generation/ABA；SDK直接曲线getter及其它已列读取／增删改缺口仍在。

## 历史材料的处置

- [归档索引](archive/2026-10-18-inherited-records/README.md)：42 份原文逐字节保存，包括已有未提交的修改；[manifest.json](archive/2026-10-18-inherited-records/manifest.json) 记录路径、大小、SHA256 和处置方式。本轮复查 42/42 一致。
- 23 份旧 `docs/*.md` 和旧 README 已退出当前事实入口。原路径保留归档指引；本页、会话记录和桥接说明由本轮证据重新编写。
- 18 份操作约束、技能及合规说明保留原位并留存快照。用户约束继续生效；其中的地址、ABI、成功记录和技术结论不因保留文件而得到验证。
- 420 个历史采集文件保留原位，[清单](archive/2026-10-18-inherited-records/capture-inventory.json) 只记录大小及时间，不证明内容真实性。原始 PE、数据库和工程没有搬移或改写。
- [归档前补丁](archive/2026-10-18-inherited-records/working-tree-before.patch) 保存原有 tracked 改动；另有工作区状态和 118 个源码/输入文件的哈希基线。旧代码改动未被覆盖。
- [逐文件复核队列](VALIDATION_QUEUE.md) 覆盖 42 份材料、611 个章节入口，区分材料归档与具体断言的验证状态。

## 本轮确认的事实

| 项目 | 结论和证据 | 适用范围 |
| --- | --- | --- |
| 归档完整性 | 42 份 SHA256 全部符合 manifest | 字节完整性，不是内容正确性 |
| 源码与输入保留 | 基线中 118 个文件校验一致 | 记录时点；构建产物会被重建 |
| 工具链 | Python 3.14.8；MinGW GCC 13.2.0；C 与 C++ 分开编译 | [本轮结果](../captures/revalidation-20261018/results.json)、[编译器日志](../captures/revalidation-20261018/toolchain.log) |
| SDK 构建与离线检查 | `sdk/build_sdk.bat` 返回 0；公共/core lexical guard 及自测、mock 示例、native boundary、harness 3 项、socket 6 项通过 | [SDK 日志](../captures/revalidation-20261018/sdk-build.log)；native 用例用伪造宿主布局/函数，不能证明宿主 ABI |
| Adapter 构建 | `adapter/build.bat` 返回 0，有编译警告 | [Adapter 日志](../captures/revalidation-20261018/adapter-build.log)；不代表部署或所有导出可调用 |
| 公共函数与 DLL 导出 | 从 `sv_sdk.h` 提取 128 个函数名；adapter 缺 11 个，mock 缺 4 个，其中 1 个有 adapter-only 排除规则 | [结果](../captures/revalidation-20261018/results.json)；下节列出缺口 |
| 分析输入身份 | unpacked PE 为 x86-64，98,197,504 字节，image base `0x140000000`，DynamicBase 未设置；IDA 输入 SHA256 与文件一致 | PE/IDA 元数据，不证明它与当前进程代码相同 |
| IDA 数据库 | 实际路径为 `captures/synthv-unpacked-fixed.exe.i64` | [静态抽查](../captures/revalidation-20261018/ida/spot-checks.json) |
| 方法目录一致性 | 当前 368 条目录的闭包 slot 2 均对应 IDA 函数，槽位和函数字节与输入镜像 368/368 一致 | [全目录检查](../captures/revalidation-20261018/ida/catalogue-consistency.json)；不证明注册名、arity、返回类型或调用 ABI |
| TimeAxis 地址计算 | `0x140BA0CD0` 经对象转换后用 `lea rdx,[rax+48h]` 传给包装器 | 静态确认嵌入对象；后续 SDK direct 读初始 tempo/meter 与示例一致，未调用该 bridge getter或验证写入 |
| Playback 状态映射 | `0x140B95260` 读取 `+0x90`，0→playing、3→looping、其余→stopped | 指令/字符串引用；未实机播放验证 |
| Pitch auto getter | `0x140BBF2E0` 成功类型路径直接写布尔值 1 | 仅此 getter；不等于验证 setter 是否存在 |
| 工程时长读取 | `0x140BF0690` 遍历轨道及引用并取查询结果最大值；示例 SDK/bridge 均读出 `249182796800` | 两条宿主路径一致；音频／裁剪等时长语义未独立证明 |
| Seek 入口 | `0x140B94F90` 校验一个参数，经数值读取、与 0 的 max 运算，再构造/投递操作对象 | 不能据此声称 SDK 拒绝负数与官方完全一致；实机边界待测 |
| 拍号闭包候选 | `0x14159BBD0` slot 2→`0x140B8F560`→`0x140BA1DC0`；删除候选 slot 2→`0x140B8F610`→`0x140BA1B70` | [槽位检查](../captures/revalidation-20261018/ida/closure-slot-checks.json)；参数打包与 undo 未独立验证 |
| 样本文件 | 当前文件为 11 轨，非空数据库名称集合有 5 个，SHA256 与本轮基线相同 | 工程文件引用，不是安装、激活或可合成证明 |
| 现有宿主传输 | 28765 端口拥有者为 PID61272；`session.status`、`bridge.ping` 成功，十秒后进程身份一致 | [只读观察](../captures/revalidation-20261018/live-readonly.json)；无业务 API 验收含义 |
| IDA MCP | 工作区配置、CLI 读取、stdio 握手和数据库读取成功；恢复后本会话可直接调用工具 | [配置复查](../captures/revalidation-20261018/mcp-config-recheck.json)、[MCP 读取记录](../captures/revalidation-20261018/ida/transcript.json) |

分析输入 SHA256：`a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3`。
样本工程 SHA256：`577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。

## 已确认的缺口与矛盾

1. **动态导出不完整。** 当前新构建的 adapter DLL 缺少公共头文件中的 `sv_note_get_detune`、`sv_note_get_language_override`、`sv_note_group_get_uuid`、5 个 `sv_note_set_*_in_group`、`sv_timeaxis_remove_meter_mark`、`sv_track_add_main_group_ref`、`sv_track_create`。mock DLL 缺少 `sv_group_ref_set_voice_fields`、`sv_track_set_voice_fields`、`sv_timeaxis_remove_meter_mark`；另一个缺失的 `sv_run_on_main_thread` 在 `sdk/gen_mock_def.py` 中明确排除。这里只确认 DLL 导出缺口，不推断静态库缺少实现。构建通过不能消除这些缺口。
2. **“installed”名称仍在 RPC 中。** `sv_rpc_legacy.c` 的 `sv_list_installed_singers` 与 `sv_list_singers` 分支都调用 `sv_singers_scan_project`，因此旧记录中“没有任何接口再声称安装”的表述不准确。真实安装/激活状态尚无本轮证据。
3. **项目声库 count 不是完整计数。** `sv_singers_get_project_count` 使用 16 项 scratch 并返回受容量限制的扫描结果；`sv_is_voice_valid` 只扫描 8 项并包含子串匹配。源码能证明这些限制，不能解释为宿主数据库有效性验证。大工程边界尚未运行。
4. **历史拍号地址不是函数入口。** `0x140BA24B0` 位于 IDA 识别的 `0x140BA22D0` 函数内部，与当前候选拍号闭包链不同。旧地址必须逐条重新绑定，不能直接作为调用入口。
5. **本地与安装 DLL 不一致。** 本轮本地 SHA256 为 `9e02429799dcd4f416c222867ff6f585619b737494aae4cf399cbff64e5d3504`，安装文件为 `70c6572107bf28bafecc895a087c0208a24292fa02d79aebaa7e0af9343453d6`。磁盘文件哈希不是已加载内存镜像哈希。现有进程未被确认为可丢弃测试宿主；本轮没有部署、重启、加载工程或执行业务修改。
6. **旧测试输出含过度结论。** mock 示例打印“100% SUCCESS / complete”等文字，实际只执行该程序和离线覆盖子集。本轮记录命令、断言结果和覆盖边界，不继承这些完成率口号。
7. **私有 ABI／通知路径存在静态错配。** 轨道选择接收对象错误并漏参、组选择参数次序反了、eval 的 statusOut 合同不成立、两槽 observer 无法覆盖错误路径。另有独立 dispatcher 探针复现“回调未结束即返回成功”。地址集中基本成立，函数签名仍散落消费者。证据和 ABI 旁注见 [C ABI 台账](C_ABI_REVALIDATION.md)。
8. **正常读取不等于编辑中等价。** Note onset/duration 的官方 getter 有临时值分支，SDK 直接读字段绕过；当前 451 音符的正常状态通过只覆盖正常分支。

以上问题已留档，早期只补核验注释；最新批次另修复了派发、编码和工程加载线程路径，未修复选择／observer／eval或导出缺口。构建警告包括未使用项、隐式函数声明、可能截断，以及一个诊断分支的越界警告；日志保留原文，尚未逐一判定运行风险。

## 待验证顺序

| 优先级 | 工作 | 验收证据 |
| --- | --- | --- |
| 1 | 继续“查”：SDK直接曲线读取／结果所有权、属性、FX、样本缺少的非零／边界，以及临时编辑状态 | 文件独立预期、官方 getter、SDK 读数；逐项标注 ABI 状态 |
| 2 | 确认剩余读取 ABI，并处理后续增删改所需的派发、session、字符串和签名缺口 | 静态签名／所有权／失败路径，再在可还原 fixture 验证；不能直接调用已判错 ABI |
| 3 | 对照公共 ABI、两种 DLL 与静态库；建立部署身份明确的测试宿主 | 声明／实现／导出及 backend 例外；确切 PID、哈希、还原结果 |
| 4 | 官方入口与 SDK 比较 tempo/meter、seek、note/reference setter、声库绑定 | 正常值/边界/拒绝语义、通知、适用的 undo/redo；三种证据分列 |
| 5 | 重新定位安装/激活声库状态 | 独立于工程引用和在线 catalog 的宿主来源，覆盖缺失声库反例 |
| 6 | 审核其它架构、声学、FX、音频、隐藏 API 和旧技能断言 | 每项说明输入版本、源码/指令/实机证据与未覆盖范围 |

旧资料中的“全量能力”“所有 ABI 已验证”“声库数量”等结论不在本轮已验证集合中。用户禁止鼠标键盘接管、原始字段绕过事务和修改源工程的约束继续适用。

## 复现与工具问题

```powershell
python -X utf8 tools/revalidate_workspace.py --out captures/revalidation-NEW --archive docs/archive/2026-10-18-inherited-records
python -X utf8 tools/revalidate_ida.py --out captures/revalidation-NEW-ida
python -X utf8 tools/revalidate_live_readonly.py --out captures/revalidation-NEW-readonly.json
```

输出路径必须尚不存在。第一个命令重建本地 SDK/adapter；第二个读取现有 IDA GUI 数据库并抽查候选函数；第三个只读取监听者、两个磁盘 DLL 和 ping/session.status。这三个初始工具未改 IDB。后续 C ABI 复核分三批累计追加47条注释并保存，见[专项台账](C_ABI_REVALIDATION.md)的 checkpoint；样本业务读取使用独立的 `tools/revalidate_sample_reads.py` 和 `tools/revalidate_sample_curves.py`，最新测试副本须传 `--fixture` 和 `--require-adapter-match`。

首轮总 runner 退出码为 1：SDK/adapter 均返回 0，但 Python 直接启动 `codex` 未解析 Windows `.cmd` shim。已修正工具，仅重跑失败的 MCP 配置检查并成功；原始失败保留，不将总 runner 描述为全绿。新发现的导出缺口另列，不混入构建成功结论。

后续 runner 也会在导出缺口未解决时返回 1（mock 的线程派发例外单列），不会将它计作验收通过。此处工具改进没有触发重复构建。本轮[收尾检查](../captures/revalidation-20261018/final-checks.json)记录归档、原有源码/输入、当前文件链接及工具语法检查结果。

最终 verification-v1.json 已通过14,561项检查，包含完整内容raw重放；其后仅补探针说明及本行，最终源码快照见verification-v2。

## 2026-10-22 双客户端真实宿主补测失败及Mock缺口

新验收范围是Python和TypeScript分别执行同套275项真实宿主业务，并附选定拒绝场景；离线HTTP模拟与codec回放不能替代。最新[逐项状态](CLIENT_HOST_ACCEPTANCE.md)及`client-host-acceptance/replay-failed-v2/report.json`明确保留整轮失败：Python273业务／274指定反例已观察通过，TS本轮未执行，没有最终原生恢复。

owned PID56664的进程句柄确认exit0xC0000374，精确PID VEH同码时间2026-10-22T01:35:47.616340Z，位于5907 SV.setTimeout成功响应与5908 cursor读连接拒绝之间。原始日志、首个失败、IDA提取见`host-exit-v1/`；权威i64的A39580／B86F60追加保留旧注释的两条repeatable事实注释并保存成功。handler_frame不作为原始异常unwind；未定位原始损坏写入，没有本PID dump，不作猜测性生产修复。源工程与副本字节不变，按用户禁止重启约束停止后续宿主调用。

实际生产Mock DLL独立重现了32目录方法名／243未支持及三项差异：retainResult返回普通模型而非cursor；SV.create(NoteGroup)拒绝；wide onset9007199254740993变为9007199254740992。见`mock-gap-audit-v1/report.json`。这不构成Mock一致性通过，也不能把32名字交集当32完整签名／语义parity。
