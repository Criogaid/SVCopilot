# 后续工作计划

用户明确要求：声库可用性已结项，不再安排安装／注册／授权／离线冷启动、重复绑定或 F0 矩阵来重新证明可用性，不为此轮询或重启客户端。后续渲染工作直接复用已有声库证据，只验证渲染功能本身。

2026-10-21 交付更新：既定公开 C 与实际产品私有 ABI 的最后三库正向阻塞已由 `installed-database-ready/{live-v1,replay-v1}` 关闭。七字段查询、无 donor 绑定、no-op、三库实际 C／官方 F0、history及完整恢复通过。下文目录覆盖扩展、未用离线 render／core 等继续保留为后续候选工作，不能据此宣称全部宿主能力已完成，也不自动扩大原 SDK 交付范围。

规划基线：2026-10-20，提交`21ab153`，持续更新至`6d87d2a`后的Retake验收与诊断缓存修复。第1批及第2批的tune／pitch、六个读取、九个导航／控制和mixer子包已完成，证据分别见`captures/revalidation-20261020/owner-publication/`及`product-controls/`的冻结构建、实机与独立复算。`scalar-boundaries/{build-v1,live-v1,replay-v1}`完成shared scalar／voice read、track name和legacy main_ref边界，并验证已有普通bridge的library Ref创建、挂接及撤销恢复工作流。`rpc-session-cleanup/{build-v2,live-v2,replay-v1}`关闭第2批已列的批量音符、工程singers列表冷session及add_track重复字段三个缺口；不据此宣称所有legacy／SDK接口全面完成。第3批已实现安装版本descriptor查询与直接绑定入口，实际C／RPC的NOT_READY拒绝和独立复算通过，正向producer／三库绑定及实际F0现已实机通过。第4批Note、Track／嵌入对象、混合session及回调持有／重载的代表性组合已完成，第5批FX／scale、Curve和Retake代表性业务完成；目录余下业务族及第6、7批继续开放；具体进程身份在执行前按[SESSION_STATE.md](SESSION_STATE.md)重新核实。

目标：补齐现有产品接口的正确性和对象生命周期，打通已安装声库到实际使用的流程，再扩大宿主方法和音频的实机覆盖。每批交付代码、合同、针对性回归和可复算的实机证据。

已完成基线包括：共用metadata的代表性真实写入与撤销、五点到两点的实际曲线简化、受控AudioSource的原生初始化/释放、递归JSON与固定事件回调、三库语言/音域描述，以及最近的poll容量、singer别名和TimeAxis四写修复。已有证明按原范围复用，新增工作只验证变化及未覆盖分支。三库库存、绑定与真实 F0 的实机证据直接复用，声库可用性不再列为后续待办。

| 批次 | 优先级与目标 | 主要交付 | 进入下一步的条件 |
| --- | --- | --- | --- |
| 1 | 已完成：响应失败后的资源与session正确性 | 未发布句柄清理；冷环境及调用者session归属 | 本批代表性实机及隔离边界通过，资源清理不等于模型回滚 |
| 2 | 已完成本计划所列产品RPC修复 | batch notes／工程singers列表冷session；add_track已知字段重复准入已收尾 | 针对性实机、独立复算与恢复通过；保留既有setter/history合同，不扩大为所有legacy／SDK已验收 |
| 3 | 已完成：已安装声库直接绑定 | C准确版本查询及两个shared RPC；三库正向和历史NOT_READY拒绝分开核定 | 无donor三库七字段、绑定／no-op、F0与撤销恢复及独立复算通过 |
| 4 | 已完成本计划代表性生命周期范围 | Note／Track／嵌入对象、混合session及callback持有／pending reload | 独立复算和完整清理通过，不外推任意对象／异步／并发寿命 |
| 5 | P1：FX／scale、Curve嵌套点集及Retake代表性业务已完成，目录覆盖继续 | 按消费者选择其余尚无适用业务证据的方法族 | 每项有具体输入、独立预期和明确支持范围，不以注册地址代替实机证明 |
| 6 | P2扩展：已知伴奏及三库真实F0已验；PCM／离线render未完 | exact-PID音频观察已实现；下一核离线任务完整寿命 | 真实结果、未就绪状态、资源释放和恢复可验证 |
| 7 | P2：UI、复杂回调与独立core余项 | 逐项核可自动完成的调用及关闭路径 | 可支持项有实机证据；无法满足当前合同的项明确原因和依赖 |

1. **响应失败后的资源与session正确性：已完成。**

   create、通用call及root现检查完整成功信封，复用结果编码的句柄检查点，回收本次未发布引用并恢复已有句柄类型。poll沿用同一机制。实际C工厂／callback的容量失败、槽位后续复用、已有对象可用性及active／inactive／冷环境归属已验收；模型及history保持，测试工程恢复。

   隔离回归另覆盖小buffer、长id、已有对象复用及类型恢复、嵌套对象结果和连续失败不耗尽槽位。引用回收不等于回滚已经执行的模型写入；没有把普通方法变成自动回滚事务，也不扩称所有失效对象和并发场景安全。

   `set_voice_main`现于Project导航之前确定session归属，getter隐式建session后的正常与拒绝路径按该归属收尾。tune实机覆盖隐式通知完成及调用者显式session保持，导航／setter等受控失败由隔离测试覆盖。数据库绑定RPC仍保留已有独立提交合同；跨入口混合生命周期留在第4批。

2. **本计划所列产品RPC修复：已完成。**

   已完成tune／pitch子包：两个tune别名执行tension／breathiness稀疏写入并返回实际C值，未定义的vibrato／pitchShift整单拒绝；`sv_set_pitch`严格解析并返回实际存储pitch，不额外建立undo记录。`owner-publication/live-v1`及`replay-v1`覆盖拒绝、字段保持、实际写入、no-op／session和撤销恢复。pitch场景为一个已有组中的单音符，样例中该组只有一个引用，不宣称多共享引用覆盖。

   已完成六个读取、九个导航／控制及mixer入口，复用已经验证的C owner，没有新增宿主ABI。`product-controls/live-v2`记录`passed_strict_product_reads_and_controls`、`restored=true`、无未完成远程操作，独立`replay-v1`已复算通过：

   - 写入：`sv_set_mixer_params`严格验证全部字段，gain/pan通过现有setter写入并返回实际读回。`reverbMix`现明确定义为normalized `0..1`，映射完整FX v2的`reverb.dryWetRatio`；先读取完整快照，只改该字段，保持`enabled`、类型及其它FX参数。返回宿主float32投影后的实际值；多字段请求保留各setter的history，后续字段失败时报告已完成字段，不宣称整单原子回滚。旧FX结构继续按原合同UNSUPPORTED。
   - 导航／控制：选轨检查setter结果并返回实际选中轨道及编码后的名称，宿主忽略instrumental目标时不回显请求索引；选区读取实际`groupTimeOffset`。seek的seconds必填、有限且非负；play/pause传播真实SDK错误，状态和位置来自实际getter，不假定play后立即为PLAYING。
   - history：GUI派发失败、无Project和newUndoRecord的typed错误真实传播。现有C undo/redo仅返回bool，`false`既可能是无历史，也可能是C内部拒绝，RPC无法进一步区分；不把它伪造成typed错误。实际应用history可按现C合同结束已有session，newUndoRecord不强行结束调用者session；其余仅收尾本次隐式session。
   - 读取：track_info、get_notes、project_info、TimeAxis info及两个get使用直接params／整数校验，保留合法缺省值。文本在下一getter或session收尾前复制，输出保留Unicode和精确数值，容量不足返回完整错误。读取路由保留忽略未知字段的兼容行为，只拒绝已识别字段重复；不把嵌套字段当直接参数。

   最新完成shared scalar／voice read与track name边界：首个Project getter前记录session归属，冷环境成功和早失败按归属收尾，显式caller保留；已识别参数重复拒绝，未知扩展字段兼容。标量／名称写入前检查完整成功响应及id容量，读回文本在finish前复制，真实SDK／cleanup错误保留。名称维持255 UTF-8字节合同，官方非undo的`Track.setBounced`不额外建立事务。`scalar-boundaries/live-v1`覆盖15个raw C边界场景和5项真实写入，包括冷态、重复字段、容量拒绝、调用者session及文本；`replay-v1`已独立复算，完整模型、history和工程文件恢复。`host-after.json`及`compiled-sources-current.json`分别记录首轮只读复核和当前产物与冻结构建保持。

   `sv_track_add_main_ref`已改为严格参数、请求局部状态、真实typed错误及隐式session收尾，删除多余undo记录；按trackIndex取得的attached Track仍由现C合同返回INVALID_ARG，没有新增该legacy入口的成功能力。正常需求已通过已有普通bridge完成：以library组为参数创建Ref、挂接到Track并验证undo／redo／undo及完整恢复。embedded main ref本已存在于索引0；不放宽detached-only C合同，也不再把正常引用工作流列为待实现。shared voice read新增边界仅由本批隔离回归核验，不扩称新实机读取证明。

   **第2批最后三个已列缺口已关闭：**

   - `add_notes_main`及两个批量插入别名：session归属现于首个root getter之前捕获，无group／分配失败等早退出统一收尾；保留本批工厂owner清理、实际added及单次插入事务合同。实机覆盖冷态及caller导航拒绝，一次冷态批量插入两个音符，由官方与C读回并完成undo／redo／undo；分配等受控失败由隔离回归证明。
   - `sv_list_singers`：shared列表callback在项目count／scan前记录归属，成功、零项和错误统一收尾，显式caller保留；安装列表使用同一wrapper时按真实active状态收尾，不引入库存fallback。共享JSON信封现完整编码成功／错误和id，实机覆盖工程列表冷态／caller及小容量／长id，零项和SDK／cleanup失败等分支由隔离回归核验；不扩称新增安装列表实机覆盖。
   - `sv_add_track`：直接params中已知name／singer重复拒绝，包含转义后同名的键；沿用既有创建／挂接C owner和history。实机拒绝直接／转义重复字段，正常Unicode轨名创建成功，selected current由官方读回；redo重建主组UUID后重新查询，不要求旧UUID或旧指针复活。

   证据根`captures/revalidation-20261020/rpc-session-cleanup/`：`build-v2`的SDK及adapter构建均退出0，`live-v2`记录`passed_rpc_session_cleanup`、`restored=true`、`pending_remote_completion=false`，`replay-v1`独立复算通过。9个raw C场景覆盖上述边界；实际写入后完整模型、TimeAxis、current、history及工程文件恢复。`compiled-sources-current.json`确认171份SDK／adapter源及4项产物与冻结构建完全匹配，`host-after.json`只读终态复核通过，session为inactive／commits37。

   保留失败证据：`build-v1`因新增离线测试请求漏写`jsonrpc:"2.0"`失败，补正测试后通过，未为此修改产品；`live-v1`因工具错误假设新建轨道不改变current而失败，但已恢复且无未完成远程操作。修正工具后沿用同一DLL完成`live-v2`，没有额外部署。

   其它写路由的可预知响应容量预检仍是可选一致性增强。现公共合同明确响应失败不回滚宿主操作、不能盲目重试；仅因编码在写后不能判定所有路由违约，也不将这批目标扩大成全路由原子事务或通用重写。诊断raw入口和JSON-RPC batch/notification规范不混入这批产品修复。

3. **已安装声库查询、绑定与实际 F0：已完成。**

   新公开C `sv_singers_get_installed_database(name,version,out)` 与 shared RPC `sv_get_installed_database`／`sv_bind_installed_singer` 已实现。按现安装列表准确name与opaque version唯一选择当前preferred已初始化本地版本；manager锁内逐槽构造七个空String、调用已核producer、完整复制及释放，再解锁复用原数据库setter。无匹配／歧义拒绝，未就绪保留NOT_READY，失败不改输出；不建立查询session、不刷新／初始化账户或从目录回退，旧donor入口保持原合同。

   `installed-database-descriptor/{build-v1,deployment-v1,live-v1,replay-v1}`完成完整冻结构建及真实worker C／raw C拒绝验收：当时注册表NOT_READY，输出和guards保持、冷态及caller即时环境保持，绑定在导航／setter前拒绝，完整模型/history和文件保持。独立重放同样标记 `observed_installed_database_registry_not_ready`、`positive_completed=false`；该历史拒绝不替代随后完成的锁内producer与三库正向查询／绑定。隔离回归覆盖准确选择、部分String清理及wire／容量／读回／session边界，不替代阳性。

   正向验收现已完成：用户登录注册后的同一客户端，Teto201／AVER200／Mai201 由锁内原始版本及实际 C scan 准入，七字段 C／RPC 查询一致；无同名 donor 的 Track6 各自绑定，Ref 局部覆盖保持，交叉入口 no-op、每库17 voiced／3 VOID 的实际 C／官方对照和一事务 undo／redo／undo通过。最终原生重开、完整模型／TimeAxis／current／history0/0/clean和文件恢复，独立 raw 复算首次通过。

   控制器为 `probe_sdk_product.py --installed-database-ready`，配套锁内原始版本 oracle 及独立 `verify_installed_database_ready.py`；证据 `installed-database-ready/{live-v1,replay-v1,host-after-live-v1.json}`。已有正常会话不需重启或重新部署。原 `--installed-database` 保持 NOT_READY 拒绝流程；历史上游空输入不用于推断账户原因。当前正向范围不包含 fresh license validation、自动离线冷启动或 PCM／render质量。

4. **验证模型与回调生命周期：本计划代表性范围已完成。**

   token代际、free及正常工程重载已有证据；新增重点是底层对象删除后的weak wrapper。Note最小场景的静态前置已核：`object-creation-v1/handles-static-v1,v3`的wrapper／control所有权、`note-collection-setters-v1/static-v1,v3,v4,v6`的删除／析构及undo新建Note、`note-read-boundary-v1/static-v2/pitch.json`和`binding-wrapper/static/bindingUnwrap.json`的解包拒绝可复用；前述路径分别位于`captures/revalidation-20261018/`，最后的`binding-wrapper`位于`revalidation-20261019/`。旧wrapper持有weak control，删除后官方解包检查失效状态；undo创建替代Note，当前bridge沿用真实wrapper和受保护官方调用。

   Note最小组合已由 `note-weak-lifetime/{live-v1,replay-v1}` 首轮实机及独立重放完成：官方delete后旧token作为getPitch receiver和addNote参数均-32005；undo重新取得替代Note并核字段，旧token仍拒绝；redo后替代token失效，再undo／重新取得。每次拒绝后正常getter可用，无额外模型/history变化；全部owner释放、原生重开后完整模型／TimeAxis／current／history0/0/clean及源／副本恢复。该结论不使删除后的C裸指针有效，不扩称Track／嵌入子对象／callback或并发寿命。

   Track及嵌入Mixer／mainRef已由`track-weak-lifetime/{live-v1,replay-v1}`首轮完成：删除后三种旧receiver拒绝，undo重建不使旧Track复活，redo使替代Mixer失效，拒绝后正常Project getter可用且模型/history保持。新主组UUID由官方getter与C独立匹配，其余捕获内容保持；三代wrapper释放和原生重开恢复通过。C裸指针仍须删除后重新查询，不扩称populated Track、其它子对象或并发寿命，不重做free／reload代次矩阵。

   显式session中实际C轨名、bridge音高及legacy轨名混用已由`mixed-session/{live-v2,replay-v1}`完成：caller与callback保持、两事务六步native history、原生非法索引后正常调用、finish／C end使旧collector失效、普通模型token跨end及新环境timer单次交付均通过。`live-v1`的probe准入遗漏及完整恢复保留；修helper后同产品DLL通过，没有额外部署。回调容器／模型参数持有、非空队列与pending timer重载现由`callback-lifetime/{live-v2,replay-v2}`完成：poll确认并free collector后分别按Note索引／父组UUID核模型owner；同一Lua模型两出现可独立包装，逐token释放。原子重载前队列非空，2500ms timer尚未到期；旧token失效，新环境timer一次交付，host时钟确认旧期限过后新队列仍为空。旧timer weak-owner只证明不调用旧环境，不证明物理取消；不外推任意并发寿命。保留原固定nil返回合同，同步返回逻辑与yield仍在第7批定义。

5. **扩大结构化写入与宿主目录的实际覆盖。**

   第一组已由`structured-writes/{live-v1,replay-v2}`完成：普通bridge真实嵌套FX改值，独立file／C／官方getter核无关字段保持；嵌套无效token前置拒绝；FX一笔native事务undo／redo／undo期间有效Dorian/F# scale不回退，再显式恢复。完整模型／TimeAxis／current／history／文件恢复。setter用eq／编号filter／integer reverb type／dryWet，getter的postRoomEq／filters数组／typename／dryWetRatio不构成通用setter模板；完整FX C v2旧验收保持，不宣称本组合新增独立C调用。

   Curve嵌套点集由`retake-core/fixed-curve-{live-v1,replay-v1}`完成：实际普通bridge输入四个无序／重复点对，208点既有Curve改为三点，完整native官方／原始树与file预期一致；undo／redo／undo恢复，非法嵌套token前置拒绝、重新取得Curve和完整clean恢复通过。旧`curve-wire/{live-v1,replay-v1}`功能raw保留，其组合诊断helper重复释放cached Identifier的cleanup验收已撤回；修复为单一共享GUI清理并完成本次复验，产品未改。不扩展wire预算或重做既有Control矩阵。

   Retake已由`retake-core/{live-v2,replay-v2}`完成既有Note的代表性业务：生成ID1（三seed 1／0／1、liked=false）、激活并删除新生ID1，保留base0；缺失active ID为VOID无变化。三笔事务逐级undo／redo／undo及完整恢复通过，删除active的切0和移除在同一事务恢复。静态证明两个直接动作，实机未计数内部节点；seed记录操作不代表音频生成。`static-v1,v2,v3`及Note.getRetakes完整证据核指针链、独立24B记录、动作副本和序列化字段；新布局只在诊断guard启用，正常产品C／C++预处理保持。

   Note复合时间写入由`note-time-range/{live-v1,replay-v1}`完成：两个实际INT64一次改变onset／duration，duration0拒绝不改变任一字段；一笔事务undo／redo／undo及四次新Note读回通过，完整恢复。独立Ref.setTimeRange亦由`ref-time-range/{live-v1,replay-v1}`完成：raw begin／end实际变化，timeOffset／Note保持；42对原始值核文件，duration0拒绝和单笔history／新Ref读回／完整恢复通过。下一选择模型clone的实际复制独立性。

   随后从369项目录按业务族选择尚无适用动态证据的方法，先处理模型读写及SVCopilot实际需要的方法，再处理UI。更新现有验收总表，逐项记录静态结论、实际可调用输入、有效副作用、所有权、错误和缺口。共用闭包证据复用，消费者仍须核接线与特有语义；不按方法数堆重复测试，也不把整个目录改标“已实机通过”。

6. **完成三库实际计算、音频与客户端业务链。**

   第3批已用原样例现有音符／歌词关闭三库查询→绑定→计算就绪→真实 F0→读回与撤销恢复；声学参数读写沿用既有独立证据，不重复拼接矩阵。若后续产品需要声库 PCM／渲染业务，再为该消费者定义输出和有界资源寿命，不把真实 F0 当波形证据。

   同时调查宿主的渲染或音频取得入口，再确定自动化音频验收路径。当前受控AudioSource初始化和真实F0不等于波形导出已实现。取得验证过的路径后，检查短片段的采样率、时长、有限样本、非静音及停止/释放，不以“函数返回成功”判定有音频。设备初始化、可听播放与离线渲染分别记录范围。正常启动就绪的观察与必要部署合并，避免为账户前提反复重启。

   `audio-acquisition/static-v1`已核宿主实际wrapper→sample→stream pull、借用16B block／planar float32 buffer与静音／underrun分支，完整原字节和IDA保存读回通过。其原建议为在真实pull返回时限量复制输出，再用既有C pause／seek恢复；不独立render／init／release借用stream。后续采用下述系统进程采集路径取得波形，离线任务构造、完成／取消仍未核，不以静音或函数返回替代完成证据。

   `static-v2`已补齐实时队列producer与ready→retired→析构的所有权；其readiness等待没有取消或deadline，发布前的代次／active检查不能使等待有界，因此不直接在GUI调用producer。离线start／writer构造仍只是线索，任务完成／cancel／join／销毁继续开放。`callback-static-v1`核上游processor callback的锁，但未证明它与实际sample／stream相连；采集hook必须先证明所有调用者的同步和卸载边界。该hook未实施；已改用针对exact PID的系统采集，结果见下段。

   exact-PID系统采集现由`process-live-v4`及独立`process-replay-v1`完成已知伴奏验证。`tools/process_audio_capture.cpp`通过Windows进程loopback获取目标进程树输出，错误FILETIME在激活前拒绝；独立双声道997／1499Hz WAV、实际worker C play／pause／seek、采集Stop和资源释放、原样例完整恢复均通过。48000Hz／stereo16是采集格式，已知伴奏不替代声库合成或离线render。无需继续为这一观察需求安装宿主callback hook；回调quiescence仍是未验证的独立合同。下一沿B55230→B54F90→B54D60核任务执行、完成／取消／join及writer销毁，建立可自动收尾的离线渲染调用。

   `static-v3`已核task／source与实时stream的对象区别、调度、writer析构、event、取消和unregister。最小阻塞现明确：nominal200ms取消等待不是join，callback内同步readiness没有取消／deadline，析构等锁可能无界；event后仍有借用task的GUI消息，且writer写入失败结果被忽略。直接离线调用保持未执行，需有界收尾和消息寿命／独立文件结果后再验；不重复已核等待链，当前切回第5批模型clone等目录业务。

7. **处理UI、复杂回调和其它独立core。**

   对modal/widget/clipboard、需要业务返回值的callback、yield及未实际调用core列出具体消费者和前置条件。先核调用、完成、取消/关闭和owner释放路径，证明可零人工收尾后才执行。全程使用已验证宿主方法，不使用模拟点击/键盘。没有可验证自动化路径的项保留明确未支持结论；若需要协议扩展，先定义返回值、取消、错误和寿命，再实现与实机验收。

执行安排：第1、2批已列缺口完成；第3批入口、历史拒绝及就绪三库正向均已验收。第4批代表性寿命组合及第5批FX／scale、Curve、Retake业务已完成，第6批已知伴奏输出观察亦完成；原SDK既定交付范围已闭合。后续若选定离线render消费者，再推进有界完成／取消／释放，并按实际消费者选择第5批目录余项。第7批按业务需求和可自动完成的条件推进。所有宿主修改测试串行执行，同一进程同一时刻只有一个操作owner。

原36～72个有效工作小时的后续预算包含现已完成的第4批及FX／scale首组，保留为原规划记录，不再作为当前剩余工时。声库正向现已完成；PCM／离线render及复杂回调扩展仍有未核前提，待这些前提收敛后再估余量。已通过证据按适用范围复用，不为增加覆盖数量重复测试。

每批完成条件统一为：目标源码/合同可审查；相关离线边界和构建通过；部署匹配产物；实际C或官方独立读回与预期一致；宿主支持的撤销/重做完成；测试副本与源文件保持、模型恢复、session与临时owner收尾；原始记录独立复算；现有总表与会话记录更新。部署前合并已就绪改动，通常每个产品交付批次一次必要重启；纯文档、静态调查和适用性复核不触发重启。

既定 SDK 验收与第3批 descriptor 正向／三库实际绑定已完成。其余宿主方法、三库 PCM 输出、离线 render、复杂回调与未接入 core 仍保留为后续工作；完成状态分别按对应实机与独立复算记录核定，不把本轮 SDK 交付完成解释为整个逆向项目结束。
