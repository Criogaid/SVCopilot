# 当前验证台账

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
