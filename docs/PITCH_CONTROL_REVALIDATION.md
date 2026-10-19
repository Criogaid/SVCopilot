# 音高控制对象读取与桥接类型复核

适用 Synthesizer V Studio 2 Pro 2.2.1 / build131585。证据根目录 `captures/revalidation-20261018/pitch-controls-v1/`。本批完成正常样例的读取和桥接返回类型修正；未执行音高控制对象的增删改。

样例包含17个控制对象（16个point、1个curve），曲线有208个点。旧目录将 `NoteGroup.getPitchControl` 固定标成 `PitchControlPoint`，导致实际curve的普通 `getPoints` 在分派阶段返回unknown method。新目录使用 `PitchControl` 家族标记，桥接先解包仍由结果拥有的模型，再通过两个已核对的RTTI目标选择具体类；未知或矛盾类型使编码失败，不生成猜测类型的handle。

| 读取 | closure table | BODY | 有效合同 |
| --- | --- | --- | --- |
| NoteGroup.getNumPitchControls | 14159C308 | 140BB0550 | arity0，Group+1BC的int32，NUMBER |
| NoteGroup.getPitchControl | 14159AA18 | 140BB0780 | arity1，按环境index base转换；Group+180容器返回完整对象，包装其+8的NestedObject，owned OBJECT |
| PitchControlPoint.getPosition / getPitch | 141599DB0 / 14159B488 | 140BB6950 / 140BB6720 | arity0，TD1418ADFD8；int64 local blick+40 / float32 semitones+48 |
| PitchControlCurve.getPosition / getPitch | 14159BA80 / 14159A890 | 140BB5470 / 140BB5240 | arity0，TD1418AE000；同宽度字段，不同RTTI类 |
| PitchControlCurve.getPoints | 14159A018 | 140BB4790 | arity0，tree+60；owned ARRAY内含owned [int64 blick,double-from-float32]数组 |

以上BODY均为 `(env-cell, Var*out, CallContext*) -> out`；closure先将receiver调整+8，不能当作普通标量C函数调用。`static-v2` 经IDA MCP捕获3类注册、15个完整函数、7张表和2个RTTI描述块，`static-replay-v2`57检查与原始解包image逐字节核对。layout集中新增RTTI、字段和诊断所需table，并写明范围。曲线tree节点的key/value与已核对的Automation节点布局相同；GUI诊断按实际树遍历、检测重复节点并与count和独立文件预期比较，没有模型写入。

`legacy-live-v2`在PID66412 / FILETIME134368673029754368执行2个native load/run/unload终态步骤和508条RPC。`legacy-replay-v2`1335独立检查覆盖28个库组+42个引用目标组、38次控制对象返回；其中2次curve返回（同一库对象经library/reference两条路径）被错误标成Point。只对错误标签测试安全的普通 `getPoints` 查表失败，随后调用已确认正确的qualified Curve getter，没有将curve传给Point原生getter。原生诊断同时读取typed字段和完整官方getPoints结果，所有自有结果在GUI释放、缓存清理后卸载。

曲线完整桥接读取返回 `-32006 resultTooLarge`：208个外层元素加416个pair元素，共624，超过共享512元素上限，编码文本也超过2048字节。这是既有wire限制，本批保持该合同。完整208点在原生诊断中均可读取；文件保存的小数先转换到已静态确认的float32，再与原生字段和getter输出精确比较。每轮2次native步骤的before/after合计4次完整官方曲线getter；84次raw控制对象快照读取包括curve，并非84个不同对象。没有新增公共typed C音高控制接口。

`catalogue-v1`先证明旧3份JSON能精确生成原C表，再只改一个返回家族标记并重新生成4文件；没有手改生成C。原始JSON随后从HEAD恢复并逐一匹配生成时SHA，保存在baseline子目录。`test_bridge_json.c`以真实产品编码分支和替身RTTI覆盖point、curve、解包失败、无匹配和双匹配。`build-v1`完整SDK/mock/native regressions/guard和adapter构建均终态0；449份构建输入冻结。构建后产品C/H变化仅为旁注，checkpoint核对有效tokens。

精确旧测试宿主退出后，`deployment-v1`用detached flags启动PID64904，通过内部GUI open载入字节一致样例副本。`fixed-live-v2`2个native终态步骤、508条RPC；`fixed-replay-v1`1329独立检查再次覆盖相同70组/38返回，具体类型均正确，普通position/pitch getter通过，2次普通curve getPoints明确返回容量错误。全部捕获的轨道、引用、音符、混音、FX、数据库、声学、历史和当前轨道保持；源/副本SHA仍为 `577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。

当前宿主PID64904，FILETIME `134368799652264756`。adapter SHA `349fbaa1f0175e5744ad9b6d747f343529d83f2044de72c16d15aeedca509d12`；live archive SHA `dd34e5dffe33ea7dd8193d756aaa6120160866fc3cf3194166ab198dafe4bce2`。`host-after-v1.json`确认inactive/commits1、无遗留probe、源副本和产品哈希一致，额外存活10秒。7条IDA函数注释保留旧注后追加、保存和7/7读回；IDB SHA `555bc4a0f3237063dfe209ad4a12870605d7cdb6e9740f915a974b55af6b125c`。

失败和早期材料保留：static-replay-v1将实际MOVSS/CVTPS2PD写成CVTSS2SD的工具断言错误；legacy-live-v1没有预期到curve wire overflow而停止，已完成原生读且清理了handles/session；legacy-replay-v1错误要求保存的double小数与float32精确相等，v2按存储宽度离线重放原件，无宿主重跑；fixed-live-v1在active session门槛停止，0个native步骤，随后只完成部署自有session并进行fixed-live-v2。native-build-v1是仅raw字段的早期成功版本；实际legacy/fixed分别使用v2/v3。初始layout快照恢复首次未考虑Git LF/工作区CRLF，未改变证据；最终17个源快照逐一匹配原inventory SHA。

`public-surface-v1`重新确认公共头129个函数都在adapter DEF和实际PE导出中；live archive定义128个，dispatcher由adapter拥有；mock按合同排除dispatcher。DEF有一个重复remove_note行但无缺失导出。此清单只证明符号存在，`sv_acoustics_sample_f0`等UNSUPPORTED路径不因导出存在而成为已支持。最终 `layout-inventory-v2`为17源/480定义/166个SV_VA，144函数入口、22数据或未分类，53个词法函数指针命中；没有中部入口、字节不符或owner外裸宿主VA，仍不证明全部十进制偏移、签名或语义。

下一项沿本批可靠读数，静态核验音高控制对象工厂、add/remove/setter的接收对象、所有权和事务，再进入增删改。非空曲线的公共C读取、桥接大结果方案、getValueAt插值、ID/script metadata、真实pending、stale/reentrancy和音频均未覆盖。完整ABI复核goal保持active。

复放命令（输出须为新目录）：

```powershell
python -X utf8 tools/verify_pitch_control_reads_static.py --out captures/revalidation-20261018/pitch-controls-v1/static-replay-new
python -X utf8 tools/verify_pitch_control_reads_live.py --live captures/revalidation-20261018/pitch-controls-v1/fixed-live-v2/report.json --out captures/revalidation-20261018/pitch-controls-v1/fixed-replay-new
```

## 工厂、附着与删除历史

证据根目录 `captures/revalidation-20261018/pitch-control-mutations-v1/`。`static-v1` 经IDA MCP捕获28个完整函数/11处table；`static-replay-v2`89检查核对原image字节、closure到BODY、工厂默认值、wrapper所有权和独立的PitchControl事务路径。`SV.create` BODY `140BCA680`接受1..2参数，参数1经String槽，缺省参数2是VOID；存在参数2时执行owning copy，不允许传入借用的合成OBJECT。Point分配96B并内联构造，Curve分配112B后调用BEC860；默认position/pitch=0、transient+4C=0、uint64 id+50递增、clone+58=NULL、NestedObject在complete+8且provider为0。env slot1 BCE860注册具体Point/Curve wrapper；75F4D0在适当strong/weak计数与managed条件下删除detached模型。本批只调用官方factory及native Var cleanup，不自行调用ctor/destructor，不读取释放后的模型。

`NoteGroup.addPitchControl` BODY `140BB0000`调用 `C124E0(Group,completeObject**,index=-1,record1)`，核心消耗指针、附着provider、发送通知并记录undo，返回index+env index base。`removePitchControl` BODY `140BAFD60`校验index后调用C0E240，记录动作、移除及删除原对象，返回VOID。undo/redo之后重新从Group读取，不持有旧child。静态setter路径另使用C0E180/C0DE30：创建child+58克隆、增减Group+2C4及flag2C9；与Note的C109B0/C104F0、counter2C0不同。Point position/pitch、Curve position/pitch/points的setter本批均只做静态检查；setPoints先清树再逐元素验证，不能假定非法输入原子拒绝，也没有直接用会抛错的MinGW调用试探。

`native-build-v1`先完成成功的工厂读取；v2增加附着前后记录和操作完成时counter观察，是正式准入及写入使用的helper。`reads-live-v2`在同一PID64904/FILETIME134368799652264756/GUI50556执行3个load/run/unload终态步骤，`reads-replay-v3`266独立检查通过：2个factory默认值与静态构造和official scalar getters一致；Point/Curve均provider0、clone0、transient0，连续新ID只是该GUI调用内观察，不假定全局counter起点。Curve的native getPoints返回count0/dataNULL，诊断原先对NULL零长度内存作了不必要的准入要求，本批改为count0时跳过data指针检查。原样例208点非空曲线也在每次全量快照中继续读取和比较。所有自有result释放成功，finish/end后envNULL；后续C root快照按既有行为重建session，控制器明确finish，不将该重建误报为模型变化。

读数独立准入后，`live-v1`14个native终态步骤/69条RPC：以文件确定track0/ref1、library UUID `56a3c470-ed6b-4797-aa5c-ae21aa352877` 无控制对象，分别执行Point和Curve的add→undo→redo→remove→undo→redo。`replay-v1`402独立检查确认2factory/2add/2remove/4undo/4redo。add返回Lua index1；before/attached的complete对象与id相同，provider从0变为非零，释放工厂wrapper后父Group仍可读取。Curve新增为空点集，所有位置/音高默认0；每次事务后2C0/2C4/2C9均0，此处仅是操作完成状态，不是prepare窗口观察。history实际count/cursor逐次形成1/2/3/4四个transaction，undo/redo只移动cursor；不把SDK commits当成action计数。最后用内部GUI open重载字节一致副本，完整捕获模型恢复、history count/cursor0且clean。没有保存源或测试副本。

`host-after-v1.json`确认同一宿主inactive/commits14、无probe、源副本及产品哈希保持并额外存活10秒。adapter/live archive维持上批 `349fbaa1…` / `dd34e5df…`，本批没有产品构建或部署。`checks-v1`完整native regressions、RE-free self-test及guard均终态0，保留stdout/stderr；可选write helper用GCC C11/O2/Wall/Wextra/Werror构建。17条IDA注释在`ida-v2`保留旧注后追加、保存并17/17读回，IDB SHA `cba06e57130c6fbea2b2d1b78898bc05716a1211018c2501f8d6bcd21a68f664`。

保留失败：static-replay-v1把实际RDI/清零RBP的consume store误写为RSI/立即数0；reads-replay-v1对FX保存小数要求double精确相等，v2修正float32投影时遇到局部变量type遮蔽内置type，v3修正工具后离线重放同一raw结果通过，没有宿主重跑。reads-live-v1成功但属于v1 helper；v2因新增attached记录重新准入。首批IDA注释有一行1158字符，IDA只保存1024字符，读回门槛立即失败；`ida-first-attempt-failure-v1`保留代码/错误/实际截断内容，检查其为预期前缀并恢复原注，另外16函数当时未改；新工具按800字符分行，最终保存读回通过。任何失败均未改写为通过。

`arity-gap-v1`单独复现当前桥接缺陷：有效的 `SV.create("PitchControlPoint")` 在查表参数门槛返回 `-32002 wants 2 args, got 1`，session active/commits保持不变。原生argc1已在上述factory中通过；目录及bridge exact-only gate的消费者旁注明问题，未把原生成功冒充桥接通过。下一项修正并验证可变参数工厂的桥接合同，然后验证Point/Curve字段setter、非空点集、排序重排与官方支持的undo/redo。无效输入、真实pending、逐free/observer追踪、音频及完整CRUD/ABI目标均未完成。

复放：

```powershell
python -X utf8 tools/verify_pitch_control_mutations_static.py --out captures/revalidation-20261018/pitch-control-mutations-v1/static-replay-new
python -X utf8 tools/verify_pitch_control_collections.py --live captures/revalidation-20261018/pitch-control-mutations-v1/reads-live-v2/report.json --out captures/revalidation-20261018/pitch-control-mutations-v1/reads-replay-new
python -X utf8 tools/verify_pitch_control_collections.py --live captures/revalidation-20261018/pitch-control-mutations-v1/live-v1/report.json --out captures/revalidation-20261018/pitch-control-mutations-v1/replay-new
```

## SV.create 可选参数合同修正

证据根目录 `captures/revalidation-20261018/factory-arity-v1/`。承接 `011a372`，修正上一节已复现的“原生接受1参数、bridge只接受2参数”缺陷；没有重复调用此前的add/remove/history。`baseline-v1`冻结旧generator、三JSON和C目录，确认精确再生；`generated-v1`380检查生成私有inclusive min/max字段，只有SV.create由2改为1..2，其余366条已记录数量及5条unknown保留。运行时372行全部由generator生成，没有手改C目录或增加平行method map。所有C/C++实际消费者更新；固定getter/setter要求exact，C factory要求known range，通用bridge/legacy保留原有unknown政策。公共C头、core、mock合同及导出定义不变。

`boundaries-v2`对实际bridge.c及提取的实际legacy callback使用stub native边界，覆盖bridge argc0..8、legacy0..4，只有1/2可进入factory invocation；其它固定数量及unknown处理也有检查。修复legacy arity错误文本内未转义的method引号，使现有JSON封装返回合法范围错误。首轮`build-v1`因旧callback两处unused局部变量触发严格测试编译失败，测试包含处仅屏蔽该既有警告；`boundaries-v1`错误使用wire不支持的null，改为合法false后通过。失败原件保留，未修改wire支持范围。`build-v2`冻结463份源码，完整SDK/native/mock/RE-free/adapter构建终态0；已有mock unused和legacy snprintf警告保留。`surface-v1`129公共声明在DEF/PE/archive无缺失，既有DEF重复项仍记录，不作本批修复。

按精确部署所有权替换原专用PID64904，新建detached PID64984/FILETIME134368819959163195，通过native GUI open加载新的字节一致sample副本。`live-v2`54条RPC、3个native load/run/unload终态、742控制器检查；`replay-v1`161独立raw检查确认4个全局SV.create调用：Point/Curve分别argc1及argc2(false optional)，明确限定可选值场景。返回handle为通用Unknown，通过具名typed official getter核验position/pitch0及空Curve getPoints，随后bridge.free。bridge argc0/3在session/native入口前返回-32002且session完全不变；legacy argc0/3返回合法JSON -32001且session不变，legacy合法argc1/2仅有offline admission证据，不宣称其实机成功或拥有完整legacy ownership语义。

另通过实际导出C sv_note_create（内部仍argc2）创建并检查默认pitch60/onset0/duration0/空文本/未附着，session_end释放owner。`live-v1`在此后的完整快照比较停止：唯一差异为sessionActive false→true；factory返回时inactive且cleanup0，后续SDK root getter快照重新建立session。失败报告和raw结果保留。`live-v2 --resume-report`先验证精确PID/FILETIME、原始请求/结果哈希、驱动终态及差异只在session字段，再显式finish并接续剩余legacy拒绝和final快照；没有重新执行4个factory或C Note创建，也没有把旧失败状态改成通过。模型、完整捕获history、voices/FX和原208点曲线保持，独立工程文件投影通过。最终inactive/commits3、source/copy SHA仍577adfb2…，无probe加载，额外10秒存活；adapter SHA9f0448ed…，具体产物和请求哈希见报告。

factory BODY字节经IDA再次对原image核对，追加1条有范围的修正结论，MCP保存并读回；IDB SHA `55ec3721762f5404254ba301184bdd75a48066a1f9d50e19217ff0175be6656b`。ABI定义及实际入口旁已标明状态、范围和证据；build后仅注释变化通过code-token比较。未覆盖任意factory/optional转换、逐free、真实pending、observer/audio或五个Point/Curve setter。下一项验证这些setter、非空点集、排序和官方history；完整goal仍active。

```powershell
python -X utf8 tools/verify_factory_arities.py --live captures/revalidation-20261018/factory-arity-v1/live-v2/report.json --out captures/revalidation-20261018/factory-arity-v1/replay-new
```

## 五个 setter、非空点集与排序历史

证据根目录 `captures/revalidation-20261018/pitch-control-setters-v1/`，承接 `1349133`。`static-v1`经IDA MCP捕获16完整函数/7table，`static-replay-v1`59独立检查核对image、closure/BODY/argc、实际转换与child事务。Point/Curve setPosition转换int64后写+40；setPitch转换double为float32写+48，不能套用Note的0..127语义。setPoints先清tree再逐pair验证；错误输入可能留下部分状态，未作直接throwing C调用。确认733020按16B Var通过tag+60复制元素，ARRAY copy加refs+8、cleanup在旧refs1时调用析构，因此测试只借用外层4/0元素视图，所有子数组来自仍存活的官方getPoints原生owner；调用结束才释放该owner，绝不对借用外壳或其别名调用native cleanup。

`native-build-v1`以GCC C11/O2/Wall/Wextra/Werror冻结并构建read/write/setters helper；`legacy-helper-build-v1`证明未开启setters的旧write模式仍可构建。先做`reads-live-v1`6个native终态步骤/31RPC：track6/ref9第0Point，track9/ref1第1Curve，完整208点，按文件取indices[207,0,5,0]和空视图准入；所有typed官方position/pitch及原始字段、slot40 RTTI、inputPairs、借用存储不变及四种owned结果cleanup均通过。`reads-replay-v1`271独立检查确认完整工程文件投影、全部捕获模型/history保持及12次完整curve owned getter。只有此报告/独立gate、相同helper哈希和精确PID/FILETIME全部满足后才进入写入。

`live-v1`26个native终态/117RPC，经`replay-v1`731独立检查：Point位置改为21000000000后index0→4；Point pitch=-3.125；Curve位置119000000000后index1→0；Curve pitch=137.123456789实际float32；Curve点集取上述4个原生pair，排序并按time去重为3点；Curve点集为空时清除原208点。每个写入之前有native newUndoRecord，原生返回VOID，before/after同model/object/id/type/provider/transient，typed官方getter与raw字段一致，目标外完整捕获字段不变。全部6次写入各执行undo→redo→undo，共12undo/6redo；每次cursor0处的新写入替换上一redo分支，实际history count1、cursor1/0/1/0、dirty true/false/true/false、savedStamp保持。每步完整raw tree与native owned getPoints一致，写入批总计52次完整curve getter；未把SDK commits当事务数量。

最后native GUI open重载同一字节一致sample副本，完整捕获模型恢复、history count/cursor0且clean；source/copy仍SHA577adfb2…，PID64984/FILETIME134368819959163195，inactive/commits20，无probe及额外10秒存活。产品adapter/live archive保持上批产物，没有重新部署产品；本批仅新增诊断和ABI注释。11条IDA注释保留旧文后追加，MCP保存并逐条读回，IDB SHA `a93009c5b2476a6ee194bc0ee368a1ee94d1d9e6df5329633a36a65a77cd7d8b`。首次只读审计因证据目录缺失在persist失败，错误信息留在host-first-attempt-failure.json；该次session.status原始响应未能落盘，后续完整独立审计通过，不用其缺失数据支持结论。其余本批live/static/replay无失败。完整native regressions、guard self-test和guard终态及源码快照见checks-v1/checkpoint-v1。

只证明所列finite场景和官方支持的历史；没有公共typed C PitchControl setter、新的bridge数组编码、真实pending窗口/拒绝、任意Var转换/数组owner、逐free/observer追踪或音频证明。下一项回到layout及消费者剩余项，优先真实临时编辑状态与拒绝路径；完整ABI目标仍active。

```powershell
python -X utf8 tools/verify_pitch_control_setters_live.py --live captures/revalidation-20261018/pitch-control-setters-v1/reads-live-v1/report.json --out captures/revalidation-20261018/pitch-control-setters-v1/reads-replay-new
python -X utf8 tools/verify_pitch_control_setters_live.py --live captures/revalidation-20261018/pitch-control-setters-v1/live-v1/report.json --out captures/revalidation-20261018/pitch-control-setters-v1/replay-new
```

## Control 快照与 Note pending 拒绝

证据根目录 `captures/revalidation-20261018/pending-edit-v1/`，承接 `709a1b4`。现有Note属性pending证据沿用，本批专门覆盖Control自己的快照，以及Note编辑时五个Control setter的拒绝。`static-v2`经IDA MCP捕获26完整函数/14table，`static-replay-v3`73检查确认Group/index/uint8 flush的C0E180（返回忽略），Group/index/target/uint8 record的C0DE30（EAX返回int32新index）。flag1会先C09650清deferred Control集合2B0/2B8/2BC，本批只允许其count0；从不直接调用此清理函数或以未核验索引试探。Control clone+58由Group拥有，prepare增2C4，commit清clone/重排/通知/action并减2C4。clone共享copy ctor写新的ID+50/provider0，Curve另复制tree。Curve complete主表是14159CF00、Nested次表14159CE40；不能互换。

保留静态失败：首个static-v1错将Curve次表+58当作clone，捕获到140A0ACC4后用构造函数字节排除，disproved-candidate.json明确禁止把该候选用于host调用；改为主表+58的140BEB970并重新捕获static-v2。static-replay-v1把Note prepare的counter基址写成RBX，实为RBP；v2又将getter错误处理的rsp+58栈槽当成Control clone字段。v3改用明确的typed canonical+40/+48读取指令确认，所有失败原件保留，没有执行任何被排除ABI。

`native-build-v1`冻结read/write/notes/setters/pending诊断，GCC C11/O2/Wall/Wextra/Werror终态0。layout集中新增两个函数签名及deferred字段；运行时脚本只走SDK sv_session_eval。Lua skill旧例的三参调用与已经独立复核的layout/SDK有效两参source入口有冲突，该旧例不作ABI证据、不复制其手写环境流程。read/reject每个prepare/read/commit在同一GUI回调完成，强制初始2C0/2C4/deferred0，并在关闭括号后finish；无raw模型写、hook或输入模拟。

先做`reads-live-v1`6个native终态/37RPC，`reads-replay-v1`359独立检查：在track6/ref9第0Point和track9/ref1第1Curve分别执行Control bracket与Note index0 bracket，共4prepare/4commit、14份typed Control getter记录。Control bracket使2C4为0/1/0、2C0全程0；snapshot complete对象和ID与canonical不同，provider0、own clone0，其pos/pitch及Curve全部208点与源文件一致。Note bracket使2C0为0/1/0，Note timeActive/clone由0/NULL到1/非NULL再清零，Control2C4全程0；Control getter仍正确。所有阶段history和SDK bookkeeping保持；本样例这四个空事务没有真实undo或dirty变化，不泛化所有空事务。

2C9的重要修正：它在commit入口置1、最后一个child关闭时归零。prepare后已有真实clone且2C4=1时，它仍是0；所有本次采样点均0。保留历史宏名CHILD_SNAPSHOT_ACTIVE，但旁注明确其为commit内部区间标志，不能把它当作has-pending。

读数独立准入后，`live-v1`4个native终态/29RPC，`replay-v1`270检查：两个真实Note bracket中，官方Lua分别调用Point setPosition/setPitch及Curve setPosition/setPitch/setPoints。5例都由pcall捕获table/InvocationError、准确methodName及当前中文消息“目标音符组有未完成的编辑操作。”；Lua继续执行并关闭文件。raw TSV、完整source、请求和结果均留存。afterRejection仍保持相同Note pending状态，Control数据和history不变；commit恰好一次、finish成功，未把异常跨C边界或未捕获throw当测试方式。没有新增公共typed Control C writer。

两批均native GUI open重载字节一致副本，恢复完整捕获模型与clean count/cursor0。source/copy SHA577adfb2…和产品adapter SHA9f0448ed…/live archive保持；PID64984/FILETIME134368819959163195，最终inactive/commits28、无probe、额外10秒存活。`product-assembly-v1`对13个现有产品消费者分别预包含旧／新layout，以记录的相同-O2参数生成汇编，逐字一致；现有产品源码code tokens与上次product build相同，本批没有产品重编译或部署。完整native regressions、guard self-test及guard终态0。20条IDA注释追加保留旧文、MCP保存并读回，IDB SHA `c965287ec44992eff9daec1d614df6a776340d94fd9f840e28c26104aec6448b`。

尚未验证canonical与clone数值不同的Control临时态、nested/多Control编辑、非空deferred集合、任意无效输入/分配失败、逐free/observer和音频。下一项回到layout及消费者剩余清单，并追查合法入口产生的差异临时值；完整ABI目标仍active。

```powershell
python -X utf8 tools/verify_control_pending_live.py --live captures/revalidation-20261018/pending-edit-v1/reads-live-v1/report.json --out captures/revalidation-20261018/pending-edit-v1/reads-replay-new
python -X utf8 tools/verify_control_pending_live.py --live captures/revalidation-20261018/pending-edit-v1/live-v1/report.json --out captures/revalidation-20261018/pending-edit-v1/replay-new
```


## 数值不同的 Control 临时态及事务

承接 `a45a7c9`，证据根目录 `captures/revalidation-20261018/control-transient-v1/`。本批解决此前 canonical／clone 相同数值无法区分 getter 来源的问题。IDA MCP `static-v1`重新捕获3个完整函数和2张主虚表：Point `140BEC420`、Curve `140BEBB80` 是完整对象 vtable 第12槽／字节60，实际调用 `(complete Control*, const float[6])`，返回忽略。UI caller `140D25290`在prepare后通过完整对象槽60传矩阵指针；此控制器本身未实机调用。两个实现读取拥有的 clone+58，以旧位置／pitch计算新 canonical 值并发送宿主通知；Curve重建相对点集。六个float32系数顺序为 `[xx,xy,tx,yx,yy,ty]`，位置截断为int64、pitch存float32。地址、槽位及签名集中于layout并有相邻证据／限制旁注。

`static-replay-v2`58检查逐字核对原始image和调用指令；v1在读取既有证据哈希时把str交给Path-only sha工具，未调用宿主即失败，原tool/report和说明保留。这是验证工具错误，不是ABI失败；v2修正输入类型后通过。

沿用先前独立验证的正常读数、真实child bracket和setter／history证据后，`helper-v1`冻结诊断源码并以GCC C11/O2/Wall/Wextra/Werror构建。每个GUI callback先要求Note／Control／deferred计数全0，建立独立undo边界，prepare flag1，检查真实typed clone，调用固定矩阵 `[1,0,16,0,1,1]` 再 `[1,0,32,0,1,2]`，每步读取canonical和clone，commit一次并finish。矩阵只借用同步调用局部数组，native wrapper结果有独立owner并释放；没有模型raw写、hook、输入模拟或嵌套脚本setter。

`live-v1`为10个native load/run/unload终态、53RPC、684控制器检查；`replay-v1`独立331检查、16份getter记录、2prepare／4transform／2commit／4undo／2redo。track6/ref9第0Point和track9/ref1第1Curve在pending时的canonical／official scalar依次为原值+16/+1、+32/+2；相同clone一直保留工程文件原值。第二次结果不是累计+48/+3，确认从快照计算。Curve全部208个相对点与float32归一化的源文件逐项精确相同。Group2C4为0/1/1/1/0，Note2C0、deferred和采样2C9全0。每个commit实际生成一个历史action，undo／redo／undo以完整捕获模型、实际history count/cursor/dirty判定，最后通过已核验native GUI open重载字节一致副本，恢复clean count/cursor0；source和copy哈希均保持577adfb2…。

产品没有重建或部署；13个现有产品消费者显式预包含原build layout和当前layout，以相同-O2参数生成的完整汇编逐字一致，当前代码tokens与已部署build一致。宿主PID64984/FILETIME134368819959163195，最终inactive/commits33、无probe、额外10秒存活；产品adapter9f0448ed…及所有原build输出哈希保持。完整native regressions和guard见checks-v1。9条IDA注释追加保留旧文，MCP保存后读回，IDB SHA `733741fbdca08522e0eb316dc0861f5ea4903fe3670699c4501d93260d2efa07`。

重新生成的 `inventory-v1`是词法／地址分类清单：17源码、492layout定义、170个SV_VA（148函数入口、22数据或未分类）、56函数指针声明命中，未发现owner外的宿主数值地址；未宣称这些定义全部核验。当前2个owner外词法命中是adapter自有GUI callback typedef／函数参数；词法计数不能覆盖所有声明形式。下一批按现有清单审查剩余消费者的证据状态。任意affine矩阵、完整选择控制器、多Control／nested、非空deferred、分配失败、逐free、observer与audio仍未覆盖；完整ABI目标active。

```powershell
python -X utf8 tools/verify_control_transient_live.py --live captures/revalidation-20261018/control-transient-v1/live-v1/report.json --out captures/revalidation-20261018/control-transient-v1/replay-new
```
