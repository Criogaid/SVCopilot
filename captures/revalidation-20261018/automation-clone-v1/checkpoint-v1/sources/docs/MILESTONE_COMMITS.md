# ABI 复核里程碑提交

按用户要求，以已验证的独立里程碑提交。工作区中的历史改动和后续未验证修改继续保留；每次只暂存本里程碑列出的文件。

## Automation.clone所有权与base-only复制

前一HEADae4f9c4。automation-clone-v1经IDA fresh registration/table/closure/BODY及copy/ownership静态77检查、56唯一loaded gates，确认arity0的owned Automation OBJECT合同，不是raw pointer clone。普通样例7条非空曲线84点加1条空主组曲线，独立2530检查：16operation/32个两代clone、336实际C clone点、704源/clone标量匹配file/精度oracle，provider0、typed raw/树头/root独立，逆序native cleanup返回0且SDK slot清零，sourceBefore/After相同。真实partial2/all4选择、两次原值相对shift、commit/undo/redo/undo的16phase，原有源状态独立4099检查，clone独立19250检查：20operation/40clone、124clone点/136source点/8960标量。clone只深复制base，selected/original/working为空；6个clone为空而source working4，1206项clone标量区别于source但符合base-only oracle。2commit/4undo/2redo及两次原生样例重载恢复完整已采集model/current/history/file投影，history0/0 clean，源/副本字节不变。first-live-v2为297独立检查，首轮误比较clone地址的失败保留并以289检查确认原生读取/释放和源状态；普通32加临时40共72clone，首轮及首例重试另有8个。layout旁注，无新运行时定义/签名、无公共C clone API或重复mapping。8IDA追加旧文后保存读回，IDB SHA96b354277d7ec334734d1a3f1a399d50a1dc9188fbbc3ad69f81012b7eb65428。helper-v2冻结15依赖编译并用于全部实机，默认legacy14依赖另编译通过。product-v1/compare54检查复用13产品消费者完整汇编/native/guard，源字节/layout tokens/全部产品哈希保持；本批无产品重建部署或新跑完整产品回归。inventory17源/523定义/182VA/71指针词法命中、owner外数字地址0/字节不符0，不等于全部ABI通过。最终PID64984/FILETIME134368819959163195 inactive/commits215（起始179，失败后181、首例重试后183、普通矩阵后199；bookkeeping不是undo action数），无probe/10s存活、source/copy/adapter保持。owner factory-arity-v1/deployment-v1/report.json，最新reference本批transient-live-v1/report.json。static-v1范围重复、helper-v1 Werror、生成器过宽替换、first-live-v1控制器地址比较、transient-replay-v1错误history断言均留存，修正后独立复算，不改写失败或重跑已完成实机。mode0/1、非空suffix/metadata、任意树/大点集、clone后增删改/附着、bridge.clone、无效self/arity/OOM、逐atomic/free/完整lifetime/observer/audio未覆盖。继续剩余读取与真实CRUD，完整goal active。详见docs/AUTOMATION_CLONE_REVALIDATION.md。 仅暂存本批checkpoint源码/证据及三台账新增前缀。

## Note move时间边界与邻接处理

前一HEADab106e2。note-move-boundaries-v1重新捕获moveBFA7F0/callerBF71F0/pitchBEA770/saved-end766650/collection70EA10；static-replay-v2为25检查/64loaded gates，原始指令确认delta=max(request,-(min saved onset+Ref offset))，312B originals相对time/pitch写入且无pitch clamp；仅准入结果0..127。原样例track6/ref1零偏移12Note与track8/ref2 offset22546009892共享13Note/ref1别名，不改偏好/grid/Ref/fixture。helper-v1只读准入四native终态/21RPC/446检查、独立640；helper-v2加调用前placement1门禁，18依赖编译后用于修改。首例四终态/25RPC/603、独立1806后执行八场景完整矩阵。完整live18native终态/109RPC/2020检查、独立14328：64phase/16move/2698方法/776Note，2328official+2328实际C标量及880alias记录/2640C值匹配file/整数位移/区间oracle。35active clones隐藏20onset/12pitch/8duration差异；4origin clamp、2offset-sensitive times、4negative canonical/2visible local onset、7合法pitch0/127记录。左右floor只剩16/32blick仍保留44100000，共8canonical记录，允许残留重叠而非公共setter clamp。8commit/16undo/8redo每case一事务，邻居与所选一起恢复；8native样例重载后完整已采集model/current/history/文件投影恢复、history0/0 clean。layout旁注，无新运行时定义/签名；8IDA保留旧文追加并保存读回，IDB SHAfd63c520a70d3ffabfecd86ca6669e91a6f19cd1edf8c59347065fb256f15016。product-v1/compare54检查复用13消费者完整汇编/native/guard，源字节/layout tokens/全部产品哈希保持，本批无产品重建部署或新跑完整产品回归。PID64984/FILETIME134368819959163195 inactive/commits150→152→155→179（模型history已清）、无probe/10s存活、source/copy保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。inventory17源/523定义/182VA/71指针词法命中、owner外数字地址0/字节不符0不等于全ABI通过。static-v1复算器floor hex/指令形态错误、generator文案重复断言、过早admission-replay-v1读未终态报告三工具失败原件保留；后者未保存当时可变报告完整字节，不能声称失败输入可逐字重放，终态后离线v2通过且未重跑实机。invalid resulting pitch/disabled placement/方向反转/任意重叠拓扑重排/完整UI/逐free/observer/重绘/audio未覆盖；完整CRUD与ABI goal active，继续剩余读取及真实路径。详见docs/NOTE_MOVE_BOUNDARIES_REVALIDATION.md。 仅暂存本批checkpoint源码/证据及三台账新增前缀。

## Note prepare flag1与零时值originals

前一HEAD82119e8。note-prepare-clear-v1继续真实flag1 prepare/resize；IDA fresh prepareBFAE90/UI callerD08860/controllerBF7150，static20检查/64loaded gates确认先undo快照再清canonical duration0，之后312B originals复制。两组原样例（track6/ref1零偏移12Note，track8/ref2非对齐22546009892共享13Note及ref1别名），真实grid8/snap1，无Ref/grid/settings setter或文件补丁。只读admission四native终态/21RPC/444检查、独立640；首案例四终态/25RPC/601、独立1797后进八场景矩阵。完整live18终态/109RPC/2018检查，独立15424：64phase/2774方法/16resize/800Note，2400official+2400实际C标量，1216alias记录/3648C值匹配file/清零/整数snap oracle。10prepared canonical duration0、70originals记录0而38active typed clones/saved time仍文件正值；8onset/38duration差异符合getter读取快照。右resize由0开始，左保留清零后原始end即onset；18time区别offset0。8commit/16undo/8redo每case一事务，所选及邻居一起恢复；8native样例重载后完整已采集model/current/history/文件投影恢复、history0/0 clean。originals缓存只跟踪至重载前undo/redo/restored，未证明跨重载缓存寿命。layout旁注，无新运行时定义/签名；11IDA追加保存读回，v1一处缓存范围措辞过宽，v2仅修正本批后缀并保留原记录，最终IDB SHAda346c6d64b369530781cb348ce40cf08ab50b61d18d15b461c90b6efb032a3e。helper18冻结依赖重新编译并实机通过；product-v1/compare54检查复用13消费者完整汇编/native/guard，源字节/layout tokens/所有产品哈希保持，本批无产品重建部署或新跑完整产品回归。PID64984/FILETIME134368819959163195 inactive/commits121→123→126→150（模型history已清）、无probe/10s存活、source/copy保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。inventory-v2为17源/523定义/182VA/71指针词法命中、owner外数字地址0/字节不符0不等于全ABI通过。failure-only原生零像素resize清理分支未触发/未核验，所有正常case normalizedCleanup=false。UI caller仅静态right flag1，两left为直接core组合；公共零时值setter/完整UI新建/其它grid和settings/任意offset极值/逐free/observer/重绘/audio未覆盖。继续剩余分支与读取缺口，完整goal active。详见docs/NOTE_PREPARE_CLEAR_REVALIDATION.md。 仅暂存本批checkpoint源码/证据及三台账新增前缀。

## 非零引用偏移resize与共享组

前一HEAD914d37d。note-resize-reference-v1直接使用原样例track8/ref2非对齐offset22546009892的13Note共享组与track0/ref2 offset26107200000首音符local0的23Note组；无Ref/grid setter、源/副本补丁或新fixture。IDA fresh getTimeOffset BODY BAE990/closureB8D3B0/table14159C378，static-replay-v1为15检查/64loaded gates。先admission-live-v1四native终态/21RPC/443检查，独立794：36Note/108official+108实际C值、49alias记录/147C值、3真实Ref偏移匹配文件且resize0/history clean。live-v1八场景18native终态/109RPC/1982检查，独立17650：64phase/16resize/3113方法/912Note，2736official+2736实际C标量、1640alias记录/4920C值匹配独立file/pixel/global snap oracle。36time区别强制offset0；先加offset全局吸附再减回，非对齐minimum左右为55009892/121390108而非一个local网格单位。工程起点0允许local负值，4canonical负记录/2commit-redo可见，快照前仍原值。12onset/24duration差异、34active typed clones与pending相符，8commit/16undo/8redo单事务恢复所选及邻居；每场景native样例重载后完整已采集model/current/history和文件投影恢复、history0/0 clean。layout旁注，无新运行时定义/签名；9IDA追加保存读回，IDB SHA9118cd667737bf0ec2334a74cbd194bd658e0f96ee1922b0d64f216b0dbc582f。helper冻结18依赖构建及实机通过；product-v1为54检查确认13产品源字节/layout tokens与上一里程碑一致，复用其完整汇编/native/guards，全部产品哈希保持，本轮无产品重建部署或新跑完整回归。PID64984/FILETIME134368819959163195 inactive/commits121（初始95，准入后97；模型history已清）无probe/10s存活，source/copy保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。首轮只读审计输出父目录缺失未产生v1 JSON，目录建立后host-before-v2通过，失败说明保留。inventory17源/523定义/182VA/71指针词法命中，owner外数字地址0/字节不符0不等于全ABI通过。flag1/其它grid与settings/任意offset极值/完整GUI/逐free/observer/重绘/audio未覆盖；完整goal active，继续剩余分支与读取缺口。详见docs/NOTE_RESIZE_REFERENCE_REVALIDATION.md。 仅暂存本批checkpoint源码/证据及三台账新增前缀。

## Note resize与相邻音符实机核验

前一HEADa13a4b4。note-selection-resize-v1在已通过真实grid/snap读取上核验实际resize。edge-static-v1捕获snapshot-aware end槽3及32B time表，独立v2为17检查/64loaded gates；v1误manifest键、helper-write-v1 Werror排版失败均保留且未调用宿主，唯一修改helper为v2。首轮write-first-v1独立1555/v2加强1556检查通过后进入主矩阵；write-live-v1八场景17native终态/105RPC/1822检查，独立12195；左右adjacent-limit各3native终态/21RPC/423检查，独立各1557。十个不同场景合计80phase/20resize/3332官方方法/960Note记录，2880official+2880实际C标量匹配独立file/pixel/signed snap oracle。真实grid8/snap1、enabled overlapless、flag0/实际Ref(offset0)；左右邻居裁剪、空隙、所选最小时值、绝对起点0、邻居端点限制、单/双选分支均通过，第二delta基于originals而不累加。16onset/32duration canonical差异在commit前由snapshot隐藏，44active typed clones/8adjacent阶段与pending选择N+邻居1匹配，commit清零。10commit/20undo/10redo每场景单事务，邻居与所选一起恢复；每场景原生样例重开后完整已采集model/current/history及文件投影恢复、history0/0 clean。layout集中3新定义并旁注；13IDA注释最终v2保存读回，SHA b9b03ae724db7375ce44d53a4f0dea11fd5abc3b8166581a7de8c023e1da6f79。v1三新增注释截短失败留存，v2保留全部旧注释并分行/精简数据注释。13产品消费者旧新layout完整汇编一致，本批完整native regressions/guards通过，无产品重建部署。PID64984/FILETIME134368819959163195 inactive/commits95（初始62，含首轮session完成，模型history已清），无probe/10s存活，source/copy/全部product保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批write-right-limit-v1/report.json。inventory17源/523定义/182VA/71指针词法命中，owner外数字地址0/字节不符0不等于全ABI通过。flag1/其它grid与settings/非零Ref偏移/固定floor以下比较/完整UI/逐free/observer/重绘/audio未覆盖；私有UI clamp不等于公共C setter可静默clamp。下一项非零引用偏移等输入范围和剩余读取缺口，完整goal active。详见docs/NOTE_RESIZE_REVALIDATION.md。 仅暂存本批checkpoint源码/新增证据及三台账新增前缀。

## Note resize真实输入与snap只读准入

前一HEAD73d2330。note-selection-resize-v1完成真实grid/两项Editor设置/snap只读准入；resize和adjacent修改仍STATIC ONLY。static-v1为13完整函数/2原始描述符，static-replay-v2为85检查；grid-static-v1另2构造函数/14RTTI范围，grid-static-replay-v1为48检查。read-live-v1/v2正常terminal/unload但status−5，v2定位探针误要求editor+B8为base vptr14158DD58；实际派生vptr1415A23C0，真实owner构造与RTTI偏移零基类独立确认，失败证据保留且无snap/resize调用。helper-read-v4下read-live-v3四native终态/23RPC/405检查，read-replay-v1独立213检查：实际scale1.3307823129251702e-7/division8/snap1/automatic8/minimum44100000；42snap结果与独立divmod算法一致，6负输入、18左/15右minimum调整、24结果区别输入。只查原始overlaplessPlacement/Resizing描述符均AL1，singleton指针一致；无设置写入，行为含义仍待真实模型印证。正常UI edge准备flag0，另一分支flag1先清canonical duration再复制originals，不能视为通用resize准备。完整model/current/history/file投影保持，history0/0 clean，session inactive/commits62不变。layout集中16新定义及5有效签名并旁注；15IDA追加保存读回，IDB SHA3d3756dd9937b65ab7fedf759eca8fe50032ee909fb300ba7924cce6587e101a。13产品消费者旧新layout完整汇编一致，本批完整native regressions/guards通过，无产品重建部署。PID64984/FILETIME134368819959163195无残留probe/10s存活，source/copy/全部product哈希保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批read-live-v3/report.json。inventory17源/520定义/181VA/71指针词法命中，owner外数字地址0/字节不符0不等于全ABI通过。disabled/FF01/其它zoom与division/odd quantum及resize差异duration/adjacent trim/undo-redo/完整UI/逐free/重绘/audio未覆盖。下一项真实Ref/grid+flag0左右resize及恢复，完整goal active。详见docs/NOTE_RESIZE_READS_REVALIDATION.md。 仅暂存本批checkpoint源码/证据及三台账新增前缀。

## Note选择差异临时态与原生事务

前一HEADe782884。note-selection-transient-v1静态39完整函数/11表、84检查/50immutable ranges；live-v1五native终态/33RPC/622控制器检查，replay-v2独立3088：原样例12Note组中source-defined单Note3/双Note3,11，16GUI phase/667方法调用/192Note记录，576official+576实际C值。2原生flag0 prepare/4move(+16/+1再+32/+2)/2commit/4undo/2redo，第二move相对原值不累加。6canonical onset/pitch与C/official snapshot可见值不同，commit才露新值，真实history0/0->1/1 dirty->1/0 clean->1/1->1/0；两Note一次undo一起恢复。9active typed clone/保存time记录、Note pending0/N/N/0、6official unfinishedtrue；child/track counters与adjacent指针始终0，Automation保持。独立originals数组312B stride与rawNote/clone分离，commit/undo及native样例重载后缓存count仍可1/2，不能据count推pending；pair selected实证保留上一场景1副本。helper1/2只构建未实机，v3移除cache必须空的过强guard再调用；静态v1误ADD/LEA及寄存器期望失败原件保留无错误ABI调用。replay-v1/v2均3088，v2允许合法初始inactive cache。两次native样例重开后完整model/current/history恢复，history0/0。layout集中新签名/5字段定义并旁注，39IDA追加保存读回，IDB SHA3b5f0ec943c2d616b7db45e06f07e86a0eb8ecc22f579358edcd628f1a0dbd41。13产品消费者旧新layout完整汇编一致，本批完整native regressions/guards通过，无产品构建部署。PID64984/FILETIME134368819959163195 inactive/commits62（初始56），无probe/10s存活，source/copy/全部product保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。inventory17源/504定义/173VA/66指针词法命中，owner外数字地址0/字节不符0不等于全ABI通过。flag1 resize/差异duration/负clamp/adjacent trim/完整GUI controller/逐free/observer/重绘/audio未覆盖，完整goal active。详见docs/NOTE_SELECTION_TRANSIENT_REVALIDATION.md。 只暂存本批checkpoint源码/证据及三台账新前缀。

## 选择状态原生读取与BOOL语义

前一HEAD236ea2a。selection-reads-v1静态35完整函数/13表、115检查/57immutable ranges；live-v2三native终态/21RPC/434控制器检查，replay-v2独立618检查：15GUI phase、89selection调用、30真实ARRAY getter，Note0/2/重复/取消/clear及point2/4→3/mixed通过。官方OBJECT raw=editor+C8/主表14159D2A8，Note wrapper/原生数组/实际C值与样例12Note文件一致，point ParamID8/空suffix键与原样例4点一致，weak Ref实际解析通过。unselectNote/clearNotes/clearAll为BOOL，表示是否提交编辑；本批false但选择实际改变。no-shift Automation stage使official unfinished=true，commit清pending并记录history1/1 dirty，实际undo1/0 clean；commit通知还清空点选择，不能假设保留。live-v1/replay-v1(618)保留为部分通过：旧points4/3标签实际2→2；helper-v3显式重选4后live-v2实际4→3。helper-v1 Werror缩进失败未调用宿主，原件保留。两轮共6native终态/42RPC、178selection调用；各自导航恢复、owner清理、session finish和native样例重开，完整model/current/history恢复，history0/0。layout相关ABI旁注及35IDA追加保存读回，IDB SHA93c9b793b0b1e8f585e8e5c47654903cee1c92acbd8661df0ecf4c6e81f9c1f7。13产品消费者+layout与236ea2a代码tokens一致，复用其汇编等价，本批完整native regressions/guards见checks-v1，无产品构建部署。PID64984/FILETIME134368819959163195 inactive/commits56（初始50），无probe/10s存活，source/copy/全部product保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v2/report.json。inventory17源/499定义/173VA/63指针词法命中，owner外数字地址0/字节不符0不等于全ABI通过。任意拒绝/Note与pitch pending/其它选择内容/缺失set分配/完整GUI controller/逐free/重绘/audio未覆盖；完整goal active。详见docs/SELECTION_READS_REVALIDATION.md。 仅暂存本批checkpoint源码、证据及三台账新前缀。

## Automation 差异临时态与原生事务读取

automation-transient-v1静态43检查/14完整函数/37immutable ranges，live-v1六native终态/39RPC/3584控制器检查，replay-v1独立4098检查。新native无hook诊断在GUI上对原样例4点mouthOpening做partial2/all4键、+16/+0.125及+32/+0.25两次shift；16phase四树完全匹配纯文件预期，第二次相对original不累加。1792标量IEEE值/48范围/16实际C点集及mode String owner通过。全选base0的3临时阶段getAllPoints/getPoints返回空，working4仍被标量优先读取，保留官方区别。2stage/4shift/2commit、实际4undo/2redo，history0/0->1/1 dirty->1/0 clean->1/1->1/0；两次native sample reload后完整model/current/history等于baseline、history0/0。key借用buffer/header逐字节保持，签名集中layout(stage curve*,borrowed16B header*;shift curve*,int64 RDX,float XMM2;commit curve*,returns ignored)。14IDA追加保存读回，IDB SHA 5158f9741e7965f1950508c794b4cbb05b7f63a6f639b84572e3aee7c6693233。13产品消费者旧新layout汇编一致，本批完整native regressions/guards通过，无产品部署。PID64984/FILETIME134368819959163195 inactive/commits50（初始44；session完成计数与模型history区分），无probe/10s存活，source/copy/全部product保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。非完整GUI controller/parent pending路径，碰撞/clamp/坏键/working vector/巨大值/逐free/observer/audio未测；下一项剩余消费者与读取矩阵，完整goal active。 只提交本批checkpoint源码/证据及三台账新前缀。

## Automation 实际linear／cosine模式读取

automation-modes-v1静态30检查/28immutable ranges，live-v1十二native终态/912RPC/7552控制器检查，replay-v2独立10135检查。样例只有cubic，本批新建缩小linear/cosine读取fixture，保留43原音符/30点/原ref及voice，各测4/25/1/0点曲线；362查询、1448native/724bridge scalar与纯文件SS/SD oracle逐位一致含零符号，57cosine位置区别forcedlinear。原始pi字节为3.1415926535，非math.pi；float32 ratio后double cosine/weight再float32 lerp。实际field0/1及16native mode String/8bridge mode、40handle释放通过。v1独立10129有效初版保留，v2补每个加载composition独立文件投影/clean history。两测试文件只改组成范围和mode，Notes/points/ref/voice及项目metadata源字段独立验证不变；native project-open最后恢复原字节一致副本，完整model/current/history与baseline相同。PID64984/FILETIME134368819959163195 inactive/commits44（初始41；读取session完成增加3，模型history0/0、stamp不变）无probe/10s存活，source/copy/全部product保持；owner仍factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。5条IDA追加保存读回，IDB SHA 37ee6cd85448b7f8c8f099cc8030ba4f7f63cfc9680a8330d14b389ceeeb8fe7。产品仅旁注，13消费者+layout与0e90e15 tokens一致并复用原汇编与0e90e15完整native/guards通过日志，本批无新产品编译部署。无运行时mode setter/undo、mode1 vector、working/selected差异态、巨大值/逐free/observer/audio证明，下一项临时编辑读取与剩余消费者；完整goal active。 只提交本批checkpoint源码/证据及三台账新前缀。

## Automation 数组读取与官方Lua table

automation-vectors-v1静态37检查/32immutable ranges，live-v1十native终态/191RPC/43980控制器检查，replay-v2独立64237检查。全8curve/84源点，empty/one/all/reverse/duplicates/513六批，192native vector/20648值及192官方Lua table/20648值逐位匹配纯文件oracle和留存scalar响应；96真实RTTI admission，借用INT64输入清理后字节保持，真正返回owner/storage分离并释放。32bridge ARRAY输入-32602归类wire限制，40handle释放。static-replay-v1误要求直接call[tag60]、helper-v1无效错误枚举编译失败原件保留，未误试宿主ABI。7条IDA追加保存读回，IDB SHA 8e7562a556ece541165a19fb3173fddac06bfa6e1dd10dc1b4373dc77b442ae0。完整native regressions/guards通过，13产品消费者+layout与d9ebdde代码tokens相同并复用其汇编证据，产品未重建部署。模型/history/source/copy/全部product保持；PID64984/FILETIME134368819959163195 inactive/commits41（8个owned Lua session完成回调从33递增；实际model history始终0/0、stamp不变）无probe/10s存活，owner仍factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。cosine/working/混合嵌套owner/逃逸/巨大值/逐free/observer/audio未覆盖，完整ABI目标active。 只提交本批checkpoint源码/证据及三台账新前缀。

## Automation 标量cubic/linear插值

2d5ff6c之后，automation-interpolation-v1静态53、10native终态/1169RPC及独立10656检查，501文件位置/8curve/84源点，2004native及1002bridge scalar逐位匹配SS/SD oracle，216位置区分cubic/linear，单点/外延/空默认0通过。IDA漏mode的旧2参类型改三参保存读回，9注释保存，13消费者汇编一致、完整回归/guards通过。模型/history/source/copy/product保持，PID64984 inactive/commits33无probe/10s存活。缺IDA依赖和mutable String整段准入错误原件保留，未误试错误业务ABI。只提交本批checkpoint源码/证据及三台账新前缀；vector/cosine/working/任意numeric/巨大值/observer/audio及完整ABI目标继续active。

## Automation 闭区间读取

428f8c5之后，automation-ranges-v1静态25、10native终态/263RPC和独立1732检查，8曲线/84源点，208native/104bridge范围及16实际C完整点集通过闭端点/空隙/单点/空/负/反向终点。40handle释放，模型/history保持clean；PID64984 inactive/commits33无probe/10s存活，source/copy/产品保持。6条IDA保存读回，产品仅注释/14文件tokens与前一里程碑一致。静态工具误计cleanup call和helper缩进Werror失败原件保留。完整回归/guards通过；只暂存本批checkpoint源码/原始证据及三台账新前缀。点间插值/selected overlay/任意tag/巨大端点/observer/audio及全ABI目标继续active。

## Control 差异临时态及实际历史

a45a7c9之后，control-transient-v1静态58、10native终态/53RPC及独立331检查，16份getter记录确认canonical/official随两次相对同一clone的平移变化、clone保持原值，全部208相对点保持。2prepare/4transform/2commit/4undo/2redo及完整模型/history/native clean reopen恢复；layout集中有效签名和实机旁注。静态工具str/Path失败原件保留，9条IDA保存读回；13产品消费者汇编一致，完整回归/guard通过。PID64984 inactive/commits33无probe/10s存活，source/copy/产品保持。只提交checkpoint列出的本批源码/证据及三台账新前缀；完整ABI目标继续active。

## Control／Note 真实 pending 读取与拒绝

709a1b4之后，pending-edit-v1静态73检查、先读6native终态/359独立检查，再拒绝4终态/270检查；4个真实read bracket、2个拒绝bracket、2个独立Control clone和5个官方Lua pcall InvocationError，完整模型/history保持并native reopen clean恢复。确认2C4的positive ownership、2C0的setter guard及2C9是commit区间而非has-pending；类型/字段/签名集中layout旁注。Curve主／次虚表初始错误候选及两次静态复算失败保留，未对错误ABI作host调用。13现有产品消费者旧／新layout汇编一致，完整native regressions/guards通过；无产品部署，源副本产品保持，PID64984 inactive/commits28无probe/10秒存活，20条IDA保存读回。仅checkpoint源码/证据及三台账新前缀；差异临时值、deferred非空、observer/audio及全ABI goal仍active。

## PitchControl 五个 setter、点集与排序历史

1349133之后，pitch-control-setters-v1静态59检查、先读6native终态/271独立检查，再写26终态/117RPC/731检查；Point/Curve位置、pitch及Curve setPoints共6次调用，乱序重复4→排序唯一3、208→空、float32、native index重排均通过，每次undo/redo/undo，共12undo/6redo，完整模型/history和clean native reopen恢复。仅借用outer，child pairs保持官方getPoints owner存活；所有权静态与实机证据明确。无产品部署，源副本/产品保持，PID64984 inactive/commits20无probe/10秒存活。11条IDA保存读回；首次审计目录缺失及其原始响应未落盘的限制保留。完整native regressions和guard检查、旧helper构建见证据。仅checkpoint源码/证据及三个台账新前缀提交；真实pending/拒绝、observer/audio及完整ABI goal仍active。

## SV.create 可选参数合同与消费者

011a372之后，factory-arity-v1从精确旧目录基线生成inclusive min/max，只改变SV.create为1..2，更新实际C/C++消费者及固定参数检查。实际bridge/legacy offline gate、完整SDK/native/mock/guard/adapter构建部署通过；实机4个全局factory、2bridge拒绝、2legacy拒绝和1实际C Note创建/discard，经3native终态/54RPC/161独立raw检查。源副本及完整模型/history保持，PID64984 inactive/commits3无probe/10秒存活；IDA保存读回。首轮编译、null测试及session重建误判原件保留，最后一项凭精确终态/哈希接续而未重跑已完成factory。公共ABI不变、legacy成功仅offline、五个Control setter未验证，完整goal active。只暂存本批checkpoint源码、证据与三个台账新前缀。

## 音高控制工厂、附着与删除历史

194e203之后，pitch-control-mutations-v1静态89检查、先读3终态/266独立检查，再写14终态/402检查。Point/Curve各factory/add/remove及4undo/4redo、provider转交和owner cleanup、四transaction、全捕获保持和native clean reopen通过；空Curve诊断与源208点均覆盖。无产品部署，source/copy/adapter/archive保持，同一PID64904 inactive/commits14无probe存活10秒。完整native regressions与guard通过，17条IDA最终保存读回；注释超长截断恢复和复算失败原件保留。已复现桥接SV.create可选参数被误拒绝，尚待修正；下一项先补该合同再做Control字段setter，未声称全CRUD。只提交checkpoint列出的源码、证据及三台账新增前缀。

## 音高控制读取与桥接返回类型修正

4b9511f之后，pitch-controls-v1以静态57、旧版1335与修正版1329独立检查覆盖70库组/引用目标读取、38控制对象返回和完整208点原生曲线。修正getPitchControl固定Point标签，generator重生成一个PitchControl家族标记，bridge在owned结果上按RTTI选择Point/Curve；不扩大wire限制，不把容量错误算ABI失败。完整SDK/native/mock/guard/adapter通过并部署自有PID64904，7条IDA注释保存读回，源副本保持、无probe/10秒存活。失败、浮点宽度、session准入和范围见docs/PITCH_CONTROL_REVALIDATION.md；本里程碑明确未执行控制对象增删改，下一项先查其工厂/事务ABI。仅checkpoint列出的源码证据及三台账新增前缀提交，完整goal active。

## 音阶字段8类Var转换与固定文本语法

c99b40e之后，13完整函数/8tag前缀经72检查，先读4终态步骤/643独立检查后才写入。两种Group上下文的64个typed/alias case各有distinct Dorian/F#种子，共130setter/134owned getter经1938检查；nonString经String转换后fallback、INT64全64位、10文本case语法、全部记录的事务/Note/全模型保持和native clean reopen通过。200直接转换、13条IDA保存读回、host inactive/commits96无probe、源副本产品保持；IDA工具Path错误写前失败原件保留。旧340/3180材料离线复放及完整native regressions/旧NOTES构建/guard通过。仅本批源码证据及新增台账前缀，依scale-coercions-v1/checkpoint-v1；无公共C writer/部署。下一步回到全量layout/消费者清单的剩余路径，完整goal active。

## 音阶 setter、库组／主组全规范组合及历史

266c24f之后，8完整函数/2表/68检查，复用已准入字典/String原语；先读4终态步骤/340检查后才调用setter。live-v1十二终态步骤、379官方setter/394owned getter经3180独立检查，库组与内嵌主组各180规范组合、缺key保持、固定未知名回落、真实Note pending1允许、与Note undo/redo独立及native clean reopen通过。history.count是事务数而非action数，未伪造scale undo；源副本和产品不变。layout旁注、4条IDA保存读回、host inactive/commits91无probe、完整native regressions/旧NOTES构建/guard通过。仅本批源码、证据和新台账前缀提交，依group-scale-setters-v1/checkpoint-v1；未新增公共scale writer或产品部署，字段coercion／异常输入及完整目标继续。

## 真实 pending 事务内属性读取与拒绝

fb49538之后，7完整函数/50原字节检查确认prepare/commit有效签名，新增layout-owned类型。pending-native-build-v1完成11模式124失败清理，真实无raw写GUI括号0/1/0经先读3终态步骤/245检查准入。pending-live-v2三终态步骤经276检查，2有效对象pending拒绝、1Lua空表先行类型拒绝、1 C pitch NOT_READY、4owned getter、clone/flag/counter关闭和history/dirty保持、native clean reopen通过。首轮控制器错误地将Lua空表当作native空object，错误消息预期失败和完整原始终态保留。layout旁注、4条IDA追加保存读回、host inactive/commits79无probe、源副本DLL不变；native regressions/旧notes构建/guard通过。仅本批源码、证据和新增台账前缀提交，依pending-checkpoint-v1实际冻结；不同canonical/clone属性的临时态及完整目标继续。

## Detached Note 属性、owner 范围与转交历史

9bd9608之后，54原字节检查确认factory默认、getter canonical和无parent通知处置；只读3终态步骤经228检查才进入写入。10终态步骤、2factory/2属性setter/6native getter/1 C add/3 C history经679检查，detached值保持、discard不改变工程，附着及redo新解析Note保留全部full属性，undo及native clean reopen恢复。layout旁注/7条IDA保存读回、host inactive/commits75/无probe/源副本DLL保持；native regressions/旧notes构建/guard通过。保留编译警告、0native门禁失败、sessionActive与SDK bookkeeping两项错误预期，修正后复放原件，无写矩阵重跑、产品部署或重启。仅本轮源码、证据、冻结与新增台账段落提交，最终冻结依detached-checkpoint-v1实际report；真实pending/临时态及完整目标继续。

## 固定属性字段转换与 phoneme 过滤

22832b8之后，75项原字节检查、11模式/124 acquisition失败清理及376独立输入准入检查建立前提；17个native终态步骤完成5setter/10实际C history/16official getter，独立958检查。NUMBER/BOOL/STRING/VOID固定字段转换、输入释放后的owned String、nonarray保留和mixed/filtered phonemes的1条/0条结果及undo/redo/clean reopen通过。layout旁注和10条IDA保存读回，host inactive/commits51、无probe/源副本DLL保持。旧basic/clear/bounds/rejections原件868/526/507/281回放通过；原始trampoline预期错误保留。仅本轮源码、证据、冻结与新增台账段落提交，无产品部署，离线/最终冻结依coercions-checks-v1/coercions-checkpoint-v1实际report。detached/parent/pending/临时态与其余ABI/完整CRUD继续。

## Note 属性参数个数与根类型拒绝

9ac77ea之后，39项原字节检查确认验证顺序、Lua错误slot7及真实ThrowInfo类型链。专用C诊断通过已验证sv_session_eval和官方Lua pcall，4个终态步骤完成7种真实拒绝/继续执行及clean reopen，独立281检查；整批前后属性/完整捕获模型/history保持。首轮英文文案误判保留failed原件，独立46检查确认工具问题；两次静态工具预期错误也保留。layout旁注、2条IDA保存读回、host inactive/commits40、无probe及源/副本/DLL保持。旧basic/clear/bounds原件868/526/507回放通过，离线/最终冻结依rejections-checks-v1/rejections-checkpoint-v1实际report。只提交本批源码、证据和新增台账段落，无产品部署；字段转换/临时态/其它ABI和完整目标继续。

## 属性有限越界值、quiet NaN 与 getter 编码边界

dadbe29完成非空清空后，50原字节/自身进程算术检查、94 acquisition失败清理和248输入准入检查为前提；8native终态步骤完成2setter/4实际C history/7桥接getter另2native getter位记录，独立507检查。有限top8/leftOffset原样、其它phoneme clamp、canonical qNaN重置、undo/redo/clean reopen通过。NaN strength仍为官方native DOUBLE，现有JSON两次编码失败明确保留为wire限制，无假成功。layout旁注/5条IDA保存读回、host inactive/commits35、无probe及源/副本/DLL保持。旧raw回放311/868/526通过；仅本批源码/原件/冻结和新增台账段落提交，无产品部署，离线/最终冻结以bounds-checks-v1/bounds-checkpoint-v1实际report为准。其它NaN/类型/临时态和完整目标继续，详情 `NOTE_ATTRIBUTES_REVALIDATION.md`。

## 非空 phoneme 数组清空与缺省字段

沿用4993702的冻结helper，新增clear矩阵：9终态步骤，3setter/4实际C history/8official读取，独立525检查。缺省数组保留2条和历史，显式空数组清2→0并可undo/redo，撤销seed及native reopen恢复文件基线/clean history。layout旁注、2条IDA保存读回；host inactive/commits30、无probe/哈希保持。新版verifier回放旧原件867检查；运行时C有效token未变，沿用已通过的native regressions、notes构建和guard，无产品部署。仅本轮源码、原始证据/冻结和新增台账段落提交。bounds/NaN/type/pending/临时态继续，完整goal active；详情 `NOTE_ATTRIBUTES_REVALIDATION.md` 与clear-checkpoint-v1实际report。

## 所选 Note 属性 setter、无变化输入与 undo

准入提交fe0b159之后，raw/official/file93检查建立诊断属性基线；16个native终态步骤覆盖5官方setter/9 C history/15official getter，独立866检查。输入释放/poison后的持久值、sparse/full/empty/explicit session、dirty/history和native reload clean恢复通过。无变化输入不新增undo，失败预期和恢复地址比较错误原件保留，独立42检查确认恢复。layout类型/旁注与2条IDA保存读回，样例源/副本/DLL保持且无probe。只提交本轮诊断、证据和新增台账段落；无公共typed属性API或产品部署。非空数组清除、bounds/NaN/error/pending/临时态继续，完整goal active。详情 `NOTE_ATTRIBUTES_REVALIDATION.md`，离线/最终冻结以write-checks-v1/write-checkpoint-v1实际report为准。

## 固定 Note 属性输入准入

在6050eec静态setter结论之上，新增ARRAY专用类型/RTTI及转换槽的静态64检查、固定输入诊断和48 acquisition失败清理测试。精确自有PID66412实机7次终态步骤覆盖五种输入；独立311检查确认9 typed字典、3数组、33数值、4bool和4String转换，输入/完整捕获模型/历史/session保持。4条IDA旁注保存读回、host无probe及哈希保持。产品未重建部署，未调用属性setter；下一项setter/undo/恢复，完整目标继续。原始失败、构建/准入请求响应、独立回放和最终冻结一并提交；三个历史台账只暂存本轮新增接续段落。详情 `NOTE_ATTRIBUTES_REVALIDATION.md`，离线回归及最终冻结以input-checks-v1和input-checkpoint-v1实际report为准。

## 静态 Mixer arity 提取

宿主版本：Synthesizer V Studio 2 Pro 2.2.1 / build 131585。

`tools/extract_structured_bindings_ida.py` 从权威 IDA 数据库提取所选注册及带地址的入口指令。入口识别窗口为 256 字节 / 96 条指令，遇到调用或控制流转移结束；识别 argc load、相邻比较和相等分支。它修复了旧工具只看前 20 条指令、漏掉 `TrackMixer.setFxParams` arity 1 的问题。

复核命令（`--out` 必须是新目录）：

```powershell
python -X utf8 tools/verify_structured_binding_arity.py --out captures/revalidation-20261018/milestone-commits-v1/arity-replay-v2
```

已留存的 `arity-replay-v1/report.json` 通过 67 项检查。独立 Capstone 解码与权威映像 SHA256 核对确认 10 个所选 Mixer 方法的闭包 slot2、主体字节和 argc guard；其余 9 个 arity 保持。真实长序言及提前调用、跳转、返回、破损比较等拒绝用例均通过。原有 v1、v2 提取记录和完整 FX 主体指令保留，未改写原始证据。

本里程碑仅提交提取器、独立回放工具、上述三份原始记录及本次回放报告。不更新生成目录，不新增公共 FX writer，不证明任意寄存器数据流、全部注册、宿主 ABI 或实机行为。仍待验证的 7 处签名修正不属于本提交。

提交：`7e963fb`。

## ntdll 锁导入目标与独立进程 ABI

`tools/verify_ntdll_lock_imports.py` 构建并运行 `sdk/tests/test_ntdll_critical_section.c`，只操作测试进程自己的锁。`LONG (NTAPI *)(LPCRITICAL_SECTION)` 调用得到四个状态 0，递归计数 `1→2→1→0`，线程所有者和最终释放状态正确；使用 Windows SDK 的 40 字节结构和 4 字节 LONG。

随后以仅 query/read/synchronize 权限打开已建立归属的测试宿主，核对精确 PID 60736 / FILETIME 134368610581586621、路径、源/副本和已安装 DLL 哈希。只读两个 8 字节槽位，确认 `0x1411FB4B0` / `0x1411FB4F8` 等于该宿主映射的 System32 ntdll 基址加 `RtlEnterCriticalSection` / `RtlLeaveCriticalSection` 导出 RVA。观察另存活 10 秒，文件哈希保持。没有执行宿主锁、RPC、注入、内存写或部署。

`inline-signatures-v1/import-abi-v3/report.json` 通过 25 项检查。运行示例（PID、创建时间及归属报告必须对应实际测试宿主，输出目录必须新建）：

```powershell
python -X utf8 tools/verify_ntdll_lock_imports.py --out captures/revalidation-20261018/inline-signatures-v1/import-abi-v4 --pid 60736 --creation-filetime 134368610581586621 --owned-report captures/revalidation-20261018/playback-v1/control-deployment-v1/report.json
```

两次失败保留：v1 错误假设重建 PE 导入目录能命名原 IAT 槽位；v2 的 MinGW printf `%zu` 编译错误。修正的是证据工具和独立测试打印格式。这些失败不归因于 SDK 或宿主。旁注明确原槽位身份来自限定运行时证据；两个 IDA 数据地址的 repeatable comment 追加保留旧注，保存与读回结果见 `ida-imports-v1/checkpoint.json`。

本里程碑只提交独立测试、工具和证据。消费者中的签名归位和单参数 unwrap 修改仍需产品构建、部署及相关实机回归，继续留在工作区；尚未证明宿主 pool 生命周期、并发竞争、异常路径或全部 ABI。

提交：`b0ee304`。三个台账仅将本轮新增接续段落单独暂存提交，既往未提交细项继续保留在工作区，按后续里程碑审查。

## 前置产品基线与七处签名修正

`e7c28d4` 单独保存签名修改前的可重建产品前置基线。隔离重建385检查：10个SDK对象逐字节等于旧归档，完整旧adapter排除3处链接字段后相同。详见 `VERIFIED_PRODUCT_BASELINE.md`；收录源码不表示全部ABI通过。

随后的独立签名里程碑将7处调用集中为layout的5种类型，保留静态/限定实机/间接实机边界。43静态检查、完整SDK/adapter/native regressions、473产物检查通过；只改变sv_thunk.o。新自有PID21328上原生打开样例副本，3轮文件/official/C读取独立41694检查；cold实际C Note工厂经过产品unwrap并释放，独立1111检查。四条IDA注释已保存读回，最终checkpoint1761检查通过。

本次词法工具修正NTAPI/WINAPI漏检后，51命中中46在layout，另外5个是adapter的系统转发和自有callback声明。失败原件、原始请求/响应和未覆盖范围一起留存；详见 `INLINE_SIGNATURE_REVALIDATION.md`。完整读取、临时状态、其它ABI与CRUD工作继续。

原始 objdump/构建日志保留其输出空白。`captures/** -text` 固定捕获文件的 Git 字节语义，避免换行转换破坏报告中的 SHA256；暂存捕获内容逐文件与磁盘原始字节核对，源码和文档另外通过 whitespace 检查。

## NoteGroup 音阶读取

只将静态及实机确认的 `NoteGroup.getScale` 加入维护目录（372项）。97项静态检查、完整SDK/adapter/native regressions、489项产物检查通过；SDK仅sv_thunk_tables.o改变，公共头和adapter imports/exports保持。两份fixture共140次official getter和5个native步骤全部终态，独立100622检查确认15种type/root C的文件/私有诊断字段/official一致、捕获模型/历史保持及样例恢复。新自有宿主PID66412已完成只读收尾；5条IDA旁注保存读回。

提交范围为getter生成目录、layout字段及限定旁注、可选GUI诊断读取、证据与复算工具和本次文档。setter保持静态/部分、未加入目录；无新公共typed C scale getter。失败原件与修正一起留存，三份大台账仅暂存本次新接续段，其余dirty修改保留。详见 `GROUP_SCALE_REVALIDATION.md`。非零root、临时编辑态、setter/undo及完整ABI/CRUD继续。

提交：`90157fe`。

## 音阶非零根音

沿用已部署产物，无重建部署重启。IDA初始化栈数据独立194检查解出12root；两份fixture另140次官方读取／5个native终态步骤，独立100790检查确认文件/typed pair/official一致，15type混合、11个非零root主组和样例恢复。4条IDA注释保存读回，host审计完成。只提交本批旁注、矩阵工具扩展、静态提取/复算、证据及新台账段；不夹带其它历史dirty内容，不宣告全部180组合、异名/非法root、临时态或setter/undo已通过。详见 `GROUP_SCALE_REVALIDATION.md` 非零根音扩展。

提交：`d1af622`。

## Note属性setter静态复核

独立106检查重新核对绑定、字段转换、phoneme数组及prepare/通知/commit调用点，补layout限定旁注和两条IDA注释保存读回。仅静态与transport只读审计，没有setter实机准入、模型修改、构建部署或新公共writer。提交静态提取/复算工具、原始证据和本次新台账段；详见 `NOTE_ATTRIBUTES_REVALIDATION.md`。下一批继续固定输入准入、官方写入及undo验证，完整ABI/CRUD目标保持。
