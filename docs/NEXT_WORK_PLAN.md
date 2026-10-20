# 后续工作计划

规划基线：2026-10-20，提交`21ab153`。第1批及第2批的tune／pitch、六个读取、九个导航／控制和mixer子包已完成，证据分别见`captures/revalidation-20261020/owner-publication/`及`product-controls/`的冻结构建、实机与独立复算。最新`scalar-boundaries/{build-v1,live-v1,replay-v1}`及首轮部署后只读复核通过，完成shared scalar／voice read、track name和legacy main_ref边界，并验证已有普通bridge的library Ref创建、挂接及撤销恢复工作流。第2批仍有下列三个具体后续，第3至7批继续开放；具体进程身份在执行前按[SESSION_STATE.md](SESSION_STATE.md)重新核实。

目标：补齐现有产品接口的正确性和对象生命周期，打通已安装声库到实际使用的流程，再扩大宿主方法和音频的实机覆盖。每批交付代码、合同、针对性回归和可复算的实机证据。

已完成基线包括：共用metadata的代表性真实写入与撤销、五点到两点的实际曲线简化、受控AudioSource的原生初始化/释放、递归JSON与固定事件回调、三库语言/音域描述，以及最近的poll容量、singer别名和TimeAxis四写修复。已有证明按原范围复用，新增工作只验证变化及未覆盖分支。三库描述字段的正向证据来自此前登录会话，不能自动外推当前进程的就绪状态。

| 批次 | 优先级与目标 | 主要交付 | 进入下一步的条件 |
| --- | --- | --- | --- |
| 1 | 已完成：响应失败后的资源与session正确性 | 未发布句柄清理；冷环境及调用者session归属 | 本批代表性实机及隔离边界通过，资源清理不等于模型回滚 |
| 2 | P0：已完成上述产品子包，关闭剩余明确边界 | batch notes／工程singers列表冷session；add_track已知字段重复准入 | 隐式session正确收尾；重复已知参数在操作前拒绝；保留既有setter/history合同 |
| 3 | P1：已安装声库直接绑定 | 从宿主注册版本取得有效descriptor，新增明确绑定入口 | 无同名工程donor时，三库分别绑定、读回、撤销恢复并核计算就绪 |
| 4 | P1：模型删除、撤销与混合调用生命周期 | weak对象、子对象、callback和跨入口session的组合验收 | 旧token不误指替代对象；失败后仍可正常调用；完整清理 |
| 5 | P1：结构化真实写入和目录业务覆盖 | FX/scale改值；其余方法按业务族补场景 | 每项有具体输入、独立预期和明确支持范围，不以注册地址代替实机证明 |
| 6 | P2：三库实际计算、音频与客户端流程 | 最小业务流程；渲染/音频取得路径调查与验收 | 真实结果、未就绪状态、资源释放和恢复可验证 |
| 7 | P2：UI、复杂回调与独立core余项 | 逐项核可自动完成的调用及关闭路径 | 可支持项有实机证据；无法满足当前合同的项明确原因和依赖 |

1. **响应失败后的资源与session正确性：已完成。**

   create、通用call及root现检查完整成功信封，复用结果编码的句柄检查点，回收本次未发布引用并恢复已有句柄类型。poll沿用同一机制。实际C工厂／callback的容量失败、槽位后续复用、已有对象可用性及active／inactive／冷环境归属已验收；模型及history保持，测试工程恢复。

   隔离回归另覆盖小buffer、长id、已有对象复用及类型恢复、嵌套对象结果和连续失败不耗尽槽位。引用回收不等于回滚已经执行的模型写入；没有把普通方法变成自动回滚事务，也不扩称所有失效对象和并发场景安全。

   `set_voice_main`现于Project导航之前确定session归属，getter隐式建session后的正常与拒绝路径按该归属收尾。tune实机覆盖隐式通知完成及调用者显式session保持，导航／setter等受控失败由隔离测试覆盖。数据库绑定RPC仍保留已有独立提交合同；跨入口混合生命周期留在第4批。

2. **修复剩余产品RPC。**

   已完成tune／pitch子包：两个tune别名执行tension／breathiness稀疏写入并返回实际C值，未定义的vibrato／pitchShift整单拒绝；`sv_set_pitch`严格解析并返回实际存储pitch，不额外建立undo记录。`owner-publication/live-v1`及`replay-v1`覆盖拒绝、字段保持、实际写入、no-op／session和撤销恢复。pitch场景为一个已有组中的单音符，样例中该组只有一个引用，不宣称多共享引用覆盖。

   已完成六个读取、九个导航／控制及mixer入口，复用已经验证的C owner，没有新增宿主ABI。`product-controls/live-v2`记录`passed_strict_product_reads_and_controls`、`restored=true`、无未完成远程操作，独立`replay-v1`已复算通过：

   - 写入：`sv_set_mixer_params`严格验证全部字段，gain/pan通过现有setter写入并返回实际读回。`reverbMix`现明确定义为normalized `0..1`，映射完整FX v2的`reverb.dryWetRatio`；先读取完整快照，只改该字段，保持`enabled`、类型及其它FX参数。返回宿主float32投影后的实际值；多字段请求保留各setter的history，后续字段失败时报告已完成字段，不宣称整单原子回滚。旧FX结构继续按原合同UNSUPPORTED。
   - 导航／控制：选轨检查setter结果并返回实际选中轨道及编码后的名称，宿主忽略instrumental目标时不回显请求索引；选区读取实际`groupTimeOffset`。seek的seconds必填、有限且非负；play/pause传播真实SDK错误，状态和位置来自实际getter，不假定play后立即为PLAYING。
   - history：GUI派发失败、无Project和newUndoRecord的typed错误真实传播。现有C undo/redo仅返回bool，`false`既可能是无历史，也可能是C内部拒绝，RPC无法进一步区分；不把它伪造成typed错误。实际应用history可按现C合同结束已有session，newUndoRecord不强行结束调用者session；其余仅收尾本次隐式session。
   - 读取：track_info、get_notes、project_info、TimeAxis info及两个get使用直接params／整数校验，保留合法缺省值。文本在下一getter或session收尾前复制，输出保留Unicode和精确数值，容量不足返回完整错误。读取路由保留忽略未知字段的兼容行为，只拒绝已识别字段重复；不把嵌套字段当直接参数。

   最新完成shared scalar／voice read与track name边界：首个Project getter前记录session归属，冷环境成功和早失败按归属收尾，显式caller保留；已识别参数重复拒绝，未知扩展字段兼容。标量／名称写入前检查完整成功响应及id容量，读回文本在finish前复制，真实SDK／cleanup错误保留。名称维持255 UTF-8字节合同，官方非undo的`Track.setBounced`不额外建立事务。`scalar-boundaries/live-v1`覆盖15个raw C边界场景和5项真实写入，包括冷态、重复字段、容量拒绝、调用者session及文本；`replay-v1`已独立复算，完整模型、history和工程文件恢复。`host-after.json`及`compiled-sources-current.json`分别记录首轮只读复核和当前产物与冻结构建保持。

   `sv_track_add_main_ref`已改为严格参数、请求局部状态、真实typed错误及隐式session收尾，删除多余undo记录；按trackIndex取得的attached Track仍由现C合同返回INVALID_ARG，没有新增该legacy入口的成功能力。正常需求已通过已有普通bridge完成：以library组为参数创建Ref、挂接到Track并验证undo／redo／undo及完整恢复。embedded main ref本已存在于索引0；不放宽detached-only C合同，也不再把正常引用工作流列为待实现。shared voice read新增边界仅由本批隔离回归核验，不扩称新实机读取证明。

   **第2批仍需合并处理的明确后续：**

   - `add_notes_main`及两个批量插入别名：将session归属捕获移到首个root getter之前，让无group／分配失败等早返回也完成本次隐式session。保持既有本批工厂owner清理、实际added及单次插入事务合同。
   - `sv_list_singers`：shared列表callback在调用项目count／scan前记录归属，对成功、零项和错误统一收尾，避免项目根查询在冷环境留下session。安装列表使用同一wrapper时按真实active状态处理，不假称其无root的库存owner也存在同一泄漏。
   - `sv_add_track`：补直接params中已知name／singer字段重复拒绝，避免只处理首个值而忽略重复中的非法名称或非空singer；不改已验证创建／挂接C owner和history。

   列表完整编码错误处理、其它写路由的可预知响应容量预检是可选一致性增强。现公共合同已明确响应失败不回滚宿主操作、不能盲目重试；仅因编码在写后不能判定所有路由违约，也不将这批目标扩大成全路由原子事务或通用重写。

   后续针对变化验证重复键、嵌套诱饵、错误类型、边界、Unicode和实际状态；写入验证未提供字段保持及宿主本来支持的history。样例主组可能为空，音符场景通过实际计数选择有内容的Ref。更新tools/list及文档，使工具说明与真实能力一致。诊断raw入口和JSON-RPC batch/notification规范不混入这批产品修复。

3. **打通已安装声库到实际绑定。**

   当前库存查询有效，但四个便捷绑定RPC只在当前工程主轨寻找donor；这是能力边界，不是未知名称拒绝的实现错误。静态调查已定位宿主从注册版本生成descriptor的producer，尚未实际调用；继续核可调用前置、完整七字段和所有权，再用受控原生观察验证。已有descriptor lookup接收descriptor，不能当生成器使用；静态发现不表示安装条目绑定入口已实现。

   待实现方案为按现安装列表的准确name与opaque version字符串唯一选择当前preferred已初始化本地版本，不按SemVer猜测或静默选首项。沿现有manager锁和筛选owner，在锁内为七槽分别构造有效空String，调用已核producer，复制完整SDK descriptor并释放全部String，再解锁；借用version不逃逸，可避免新增shared-reference retain ABI。绑定在锁外复用现有`sv_track_set_database`／`sv_group_ref_set_database`，不重复实现setter。无匹配或歧义拒绝，未就绪保留NOT_READY，失败不改输出。该查询／新选择入口和锁内producer调用尚未实现、尚未实机。

   设计明确的安装条目/版本选择入口及同名歧义规则，复用已验证数据库setter；保持现有donor入口含义。对Teto、AVER、Mai分别在没有同名donor的测试工程验证绑定、七字段及继承读回、no-op、undo/redo、正常计算就绪和恢复。不存在或未就绪返回真实错误，不从在线目录补造库存，不修改授权状态。此批静态调查可与第2批剩余实现并行，宿主验证仍串行执行。

4. **验证模型与回调生命周期。**

   token代际、free及正常工程重载已有证据；新增重点是底层对象删除后的weak wrapper。先核官方weak-target处理，再覆盖Note、Track及嵌入Mixer/Ref的删除→旧token接收者/参数→undo→redo→重新获取。旧token不得误指替代对象；C裸指针仍遵守删除后重新查询的合同。

   增加显式session中C、bridge和legacy混合写入/拒绝/finish/end，核通知、undo分组、异常后的环境重建和callback epoch。回调补嵌套容器及模型参数的持有/释放、非空队列和待执行timer时的工程重载、新session再次使用。保留原固定nil返回合同；同步返回逻辑与yield另在第7批定义。

5. **扩大结构化写入与宿主目录的实际覆盖。**

   第一组做bridge的FX嵌套改值和有效scale改值。完整FX C v2已经实测，不重复当作未实现功能；新证据应覆盖bridge输入到实际变化的链路、无关字段保持和非法字典。FX验证undo/redo；scale遵守官方非undo行为，验证不随无关undo回退并显式恢复，不能人为要求新增撤销。

   随后从369项目录按业务族选择尚无适用动态证据的方法，先处理模型读写及SVCopilot实际需要的方法，再处理UI。更新现有验收总表，逐项记录静态结论、实际可调用输入、有效副作用、所有权、错误和缺口。共用闭包证据复用，消费者仍须核接线与特有语义；不按方法数堆重复测试，也不把整个目录改标“已实机通过”。

6. **完成三库实际计算、音频与客户端业务链。**

   先基于第3批做最小闭环：查询注册条目→绑定→写入少量音符/歌词→计算就绪→读取真实F0→调整声学参数→读回及撤销恢复。三库分别验证；未就绪与无声样本按真实合同表达。

   同时调查宿主的渲染或音频取得入口，再确定自动化音频验收路径。当前受控AudioSource初始化和真实F0不等于波形导出已实现。取得验证过的路径后，检查短片段的采样率、时长、有限样本、非静音及停止/释放，不以“函数返回成功”判定有音频。设备初始化、可听播放与离线渲染分别记录范围。正常启动就绪的观察与必要部署合并，避免为账户前提反复重启。

7. **处理UI、复杂回调和其它独立core。**

   对modal/widget/clipboard、需要业务返回值的callback、yield及未实际调用core列出具体消费者和前置条件。先核调用、完成、取消/关闭和owner释放路径，证明可零人工收尾后才执行。全程使用已验证宿主方法，不使用模拟点击/键盘。没有可验证自动化路径的项保留明确未支持结论；若需要协议扩展，先定义返回值、取消、错误和寿命，再实现与实机验收。

执行安排：第1批和上述第2批产品子包已完成，下一步合并处理批量插入／工程声库列表的冷session及add_track已知字段重复准入，随后继续第3批descriptor producer的受控验证；第4批的纯验证可复用当前已验证产物。第3、4批形成稳定基础后做第5、6批，第7批按业务需求和可自动完成的条件推进。所有宿主修改测试串行执行，同一进程同一时刻只有一个操作owner。

剩余工期估算为40～80个有效工作小时，约5～10个8小时工作日：下一批RPC收尾4～8小时，声库直接绑定8～16小时，生命周期／结构化写入12～24小时，三库计算／音频／复杂回调余项16～32小时。这是按当前已知范围的预算，不是固定交期；尚未核定的音频或回调ABI可能使工期超出。已通过证据按适用范围复用，不为增加覆盖数量重复测试。

每批完成条件统一为：目标源码/合同可审查；相关离线边界和构建通过；部署匹配产物；实际C或官方独立读回与预期一致；宿主支持的撤销/重做完成；测试副本与源文件保持、模型恢复、session与临时owner收尾；原始记录独立复算；现有总表与会话记录更新。部署前合并已就绪改动，通常每个产品交付批次一次必要重启；纯文档、静态调查和适用性复核不触发重启。

当前下一交付是第2批剩余产品RPC，第3批继续从已定位producer推进实际调用。第4至7批及其它未完成项目保持开放；已完成范围以对应实机与独立复算记录为准。
